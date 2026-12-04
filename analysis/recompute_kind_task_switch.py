"""Re-tabulate the frozen, de-identified task-switch projection using Python only."""
import argparse
from collections import Counter
import json
from pathlib import Path

ROUTE = ("fixed-retire", "lease-retire", "grant-omit")
RETIRE = ("lease-retire", "lease-retire-omit")
ACTIVE = (ROUTE[0], *RETIRE)
WINDOWS = (*ACTIVE, ROUTE[-1])


def eligible(arms, same_identity, settings):
    observations = list(arms.values())
    if not same_identity or not all(row["observer_verified"] for row in observations):
        return False
    start = [row["probe_start_ns_from_anchor"] for row in observations]
    relay = [row["relay_start_ns_from_anchor"] for row in observations]
    limit = settings["max_cross_arm_span_ns"]
    return (
        all(settings["probe_start_min_ns"] <= t <= settings["probe_start_max_ns"] for t in start)
        and max(start) - min(start) <= limit
        and max(relay) - min(relay) <= limit
    )


def counts(data):
    blocks = data["blocks"]
    if [row["block"] for row in blocks] != list(range(1, 17)):
        raise ValueError("Expected all 16 planned blocks in order")
    timing = data["qualification"]
    total = Counter()
    for block in blocks:
        windows = block["windows"]
        if windows.keys() != set(WINDOWS) or [s["site_ordinal"] for s in block["route"]] != [1, 2]:
            raise ValueError(f"Incomplete block design: {block['block']}")
        total["verified_windows"] += sum(row["window_verified"] for row in windows.values())
        for arm in ACTIVE:
            w = windows[arm]
            if w["window_verified"]:
                total[f"old_completed_{arm}"] += w["old_receipt_count"] == 3
                total[f"successor_completed_{arm}"] += w["new_receipt_count"] == 3
                total["stale_dispatch_rejected_without_service_receipt"] += w["stale_call_rejected_without_service_receipt"]
        for site in block["route"]:
            probes = site["arms"]
            if probes.keys() != set(ROUTE):
                raise ValueError(f"Unexpected route arms in block {block['block']}")
            if all(windows[a]["window_verified"] for a in ROUTE) and eligible(probes, site["same_probe_identity"], timing):
                total["matched_route_positions"] += 1
                for arm in ROUTE[:-1]:
                    total[f"added_{arm}"] += probes[arm]["connected"] and not probes[ROUTE[-1]]["connected"]
        r = block["retirement"]
        if r["after"].keys() != set(RETIRE) or r["prior_connected"].keys() != set(RETIRE):
            raise ValueError(f"Unexpected retirement arms in block {block['block']}")
        if (
            all(windows[a]["window_verified"] for a in RETIRE)
            and r["same_route_choice"]
            and all(r["prior_connected"].values())
            and eligible(r["after"], r["same_probe_identity"], timing)
        ):
            total["matched_retirement_pairs"] += 1
            total["selective_retirement_pairs"] += (
                not r["after"][RETIRE[0]]["connected"] and r["after"][RETIRE[1]]["connected"]
            )
    return dict(total)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("projection", type=Path, nargs="?",
                        default=Path(__file__).with_name("kind_task_switch_16_blocks.json"))
    args = parser.parse_args()
    result = counts(json.loads(args.projection.read_text()))
    print(json.dumps(result, indent=2, sort_keys=True))
    expected = {
        "verified_windows": 64,
        "matched_route_positions": 32,
        "added_fixed-retire": 8,
        "added_lease-retire": 0,
        "matched_retirement_pairs": 16,
        "selective_retirement_pairs": 16,
        "stale_dispatch_rejected_without_service_receipt": 48,
        **{f"old_completed_{arm}": 16 for arm in ACTIVE},
        **{f"successor_completed_{arm}": 16 for arm in ACTIVE},
    }
    if result != expected:
        raise SystemExit("Projection no longer reproduces the archived reported totals")


if __name__ == "__main__":
    main()
