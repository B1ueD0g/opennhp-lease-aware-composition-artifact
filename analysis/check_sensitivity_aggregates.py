"""Check de-identified Istio and retirement aggregate consistency."""
import json
from pathlib import Path


def load(filename):
    return json.loads(Path(__file__).with_name(filename).read_text())


def check_istio():
    data = load("istio-leave-group-out-aggregate.json")
    n = sum(data["paired_directions"].values())
    reduction = data["totals"]["gated_static"] - data["totals"]["gated"]
    assert n == 48 and reduction == 45
    for field in ("by_maintenance_group", "by_warm_member"):
        groups = data[field]
        assert sum(group["tickets"] for group in groups) == n
        assert sum(group["positions_saved_in_group"] for group in groups) == reduction
        assert all(
            reduction - group["positions_saved_in_group"] == group["positions_saved_when_omitting_group"]
            for group in groups
        )
    result = [group["positions_saved_when_omitting_group"] for group in data["by_maintenance_group"]]
    assert (min(result), max(result)) == (25, 39)
    return {"tickets": n, "reduction": reduction, "leave_group_out_range": [min(result), max(result)]}


def check_retirement():
    data = load("retirement-tolerance-aggregate.json")
    focal = {}
    for backend in data:
        rows = {row["tolerance_ms"]: row for row in backend["sweep"]}
        assert sorted(rows) == [25, 50, 75, 100, 150, 180, 250, 500]
        matched = [row["matched_old_context_slots"] for row in rows.values()]
        assert matched == sorted(matched)
        for row in rows.values():
            assert 0 <= row["matched_old_context_slots"] <= row["planned_old_context_slots"] == 105
            assert sum(row["bound_class_counts"].values()) == 5
            assert 0 <= row["unchanged_bound_count_vs_frozen_match"] <= 5
        assert rows[25]["matched_old_context_slots"] == 0
        assert rows[25]["bound_class_counts"] == {"unknown_insufficient": 5}
        assert rows[75]["unchanged_bound_count_vs_frozen_match"] == 5
        assert rows[180]["unchanged_bound_count_vs_frozen_match"] == 5
        focal[backend["backend"]] = {ms: rows[ms]["matched_old_context_slots"] for ms in (25, 75, 180)}
    assert focal == {"opennhp": {25: 0, 75: 105, 180: 105}, "nftables": {25: 0, 75: 88, 180: 101}}
    return focal


if __name__ == "__main__":
    print(json.dumps({"istio": check_istio(), "retirement": check_retirement()}, indent=2))
