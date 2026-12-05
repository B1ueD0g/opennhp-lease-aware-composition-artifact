"""Check the four quantitative figures and, when supplied, their offline evidence."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
import re
from statistics import mean, median
import subprocess
from xml.etree import ElementTree

from PIL import Image, ImageOps

from redraw_main import ARMS, BUILDERS, SOLVERS, SIZES


GUARDS = {
    "catalog-cost": (
        "4,096", "512", "236.18", "8.47", "1.15", "390", "153", "162",
        "7/200", "11/200", "15/200", "15 ms",
    ),
    "native-binding": (
        "960 matched", "2,880 matched", "31.1%", "10.9%", "61 (6.4%)", "42 (4.4%)",
        "80 (8.3%)", "413 (14.3%)", "368 (12.8%)", "240 (8.3%)", "95%",
        "8 / 5 / 3", "20 / 21 / 7", "50,000",
    ),
    "p2-workflows": (
        "1.05 s", "6.25 s", "7.25 s", "40/40", "0/39", "0/37", "0/40",
        "connected / matched", "64/64", "32/32", "3 unmatched", "Unmatched",
    ),
    "anytime": (
        "239", "177", "267", "215", "318", "261", "Exact on time",
        "Emp. p95", "48 / 33", "24 / 9", "3 / 0",
    ),
}
HERE = Path(__file__).parent


def command(*args):
    return subprocess.check_output(args, text=True)


def read(path):
    return json.loads(path.read_bytes())


def exact_bootstrap_limits(deltas):
    """Compute percentile endpoints under ticket resampling, using integer multiplicities."""
    alternatives = Counter(deltas)
    sums = Counter({0: 1})
    n = len(deltas)
    for _ in deltas:
        counts = Counter()
        for subtotal, old_count in sums.items():
            for delta, new_count in alternatives.items():
                counts[subtotal + delta] += old_count * new_count
        sums = counts
    targets = [n**n, 39*n**n]
    seen = 0
    limits = []
    for total, count in sorted(sums.items()):
        seen += count
        while targets and 40*seen >= targets[0]:
            limits.append(total/n)
            targets.pop(0)
    return limits


def verify_catalog(data, replay):
    primary = read(replay/"data/catalog-policy.json")["primary"]
    rows = {(r["catalog_size"], r["representation"]): r for r in primary}
    traces = read(HERE/"catalog-trace-extrema.json")
    assert traces["source_sha256"] == sha256((replay/"data/catalog-policy.json").read_bytes()).hexdigest()
    assert len(rows) == len(data["rows"]) == len(traces["rows"]) == 9
    for row in data["rows"]:
        key = (row["catalog_size"], row["representation"])
        external = rows[key]
        assert external["allow_rules"] == row["allow_rules"]
        assert all(external["install_ms"][k] == v for k, v in row["install_ms"].items())
        load = external["rates"]["250"]
        response = load["p95_per_trace_ms"]
        assert all(response[k] == v for k, v in row["rates"]["250"]["p95_per_trace_ms"].items())
        trace = next(r for r in traces["rows"] if (r["catalog_size"], r["representation"]) == key)
        assert [trace["lo"], trace["hi"], trace["within_15_ms"]] == [
            response["min"], response["max"], load["within_budget"],
        ]
        assert load["response_ms"]["n"] == 200
    assert sum(r["install_ms"]["n"] for r in rows.values()) == 90
    assert sum(rate["response_ms"]["n"] for r in rows.values() for rate in r["rates"].values()) == 3_600
    return "Nine primary rule counts, installation summaries, trace p95 ranges and timely-grant counts"


def verify_native(data, replay):
    records = read(replay/"data/native-binding.json")
    tickets = read(HERE/"native-ticket-pairs.json")["cohorts"]
    for key, rows in records.items():
        arms = data["cohorts"][key]["arm_summary"]
        projected = [[r["eligible_positions"], *(r["arms"][arm]["added"] for arm, *_ in ARMS)] for r in rows]
        assert projected == tickets[key]
        for arm, *_ in ARMS:
            assert median(r["arms"][arm]["elapsed_ns"] for r in rows)/1e9 == arms[arm]["p50_s"]
            assert sum(r["arms"][arm]["completed"] for r in rows) == arms[arm]["completed"] == len(rows)
        for contrast, first, second in (("gated_minus_fixed", 2, 1), ("direct_minus_gated", 3, 2)):
            deltas = [r[first]-r[second] for r in projected]
            reference = data["cohorts"][key][contrast]
            assert mean(deltas) == reference["mean_added_delta"]
            assert exact_bootstrap_limits(deltas) == reference["added_mean_ticket_pooled_bootstrap95"]
    return "Ticket rows, arm medians and completion, paired deltas and exact empirical bootstrap endpoints"


def verify_lifecycle(data, replay):
    assert data == read(replay/"figure_sources/main/mainplots-data.json")["p2-workflows"]
    native = read(replay/"data/retirement.json")["workflow"]
    rows = sorted((r for r in data["network"] if r["backend"] == "opennhp"), key=lambda r: r["slot_ms"])
    pairs = [[r["connected"], r["connected"]+r["linked_denial"]] for r in rows]
    assert pairs == native["matched_A_or_B_positions_connected_total"]
    assert data["late_matched_pairs"]["opennhp"] == native["late_contrasts"]["VERIFIED_CONTRAST"]
    return "All receipt and network cells match the frozen plot table; native match counts agree with retirement.json"


def verify_anytime(data, replay):
    records = read(replay/"data/pruning-sweep.json")
    for summary in data["budget_stats"]:
        rows = [r for r in records if (r["method"], r["budget_ns"]) ==
                (summary["method"], summary["budget_ms"]*10**6)]
        gap_widths = sorted(r["gap"] for r in rows)
        assert summary["attempts"] == len(rows)
        assert summary["exact_within"] == sum(r["exact"] and r["within_time_budget"] for r in rows)
        assert summary["median_gap"] == median(gap_widths)
        assert summary["p95_gap"] == gap_widths[ceil(.95*len(rows))-1]
    for i, candidates in enumerate(data["candidates_per_stage"]):
        for j, stages in enumerate(data["stages"]):
            for k, (method, *_) in enumerate(SOLVERS):
                rows = [r for r in records if r["condition"][:2] == [candidates, stages] and
                        r["budget_ns"] == 25*10**6 and r["method"] == method]
                assert data["attempts_per_cell_and_method"] == len(rows)
                count = sum(r["exact"] and r["within_time_budget"] for r in rows)
                assert data["scale_counts_25ms"][i][j][k] == count
    return "All 3,456 checkpoint rows re-tabulated for deadlines, gap quantiles and 25-ms scale counts"


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, default=Path("output"))
    p.add_argument("--previous", type=Path)
    p.add_argument("--preview", type=Path, default=Path("print-width"))
    p.add_argument("--replay", type=Path)
    opts = p.parse_args()
    opts.preview.mkdir(parents=True, exist_ok=True)
    results = {}
    verify = {
        "catalog-cost": verify_catalog, "native-binding": verify_native,
        "p2-workflows": verify_lifecycle, "anytime": verify_anytime,
    }
    data = read(HERE/"mainplots-data.json")
    for stem in BUILDERS:
        pdf = opts.output/(stem+".pdf")
        svg = opts.output/(stem+".svg")
        info = command("pdfinfo", pdf)
        media_box = re.search(r"Page size:\s+(\d+(?:\.\d+)?) x (\d+(?:\.\d+)?)", info)
        width, height = map(float, media_box.groups())
        assert abs(width-507.6) < .01 and abs(height-72*SIZES[stem]) < .01, (stem, width, height)
        if opts.previous:
            reference = command("pdfinfo", opts.previous/pdf.name)
            assert re.search(r"Page size:[^\n]*", reference)[0] == re.search(r"Page size:[^\n]*", info)[0]
        content = " ".join(command("pdftotext", "-layout", pdf, "-").split())
        content = re.sub(r"\s*/\s*", "/", content)
        missing = [s for s in GUARDS[stem] if re.sub(r"\s*/\s*", "/", s) not in content]
        assert not missing, (stem, missing)
        svg_tags = {x.tag for x in ElementTree.parse(svg).getroot().iter()}
        assert "{http://www.w3.org/2000/svg}text" in svg_tags
        assert "{http://www.w3.org/2000/svg}image" not in svg_tags
        fonts = [row.split() for row in command("pdffonts", pdf).splitlines()[2:]]
        assert fonts and all(font[-5:-2] == ["yes", "yes", "yes"] for font in fonts), fonts
        command("qpdf", "--check", pdf)
        prefix = opts.preview/stem
        command("pdftoppm", "-r", "115", "-png", "-singlefile", pdf, prefix)
        with Image.open(prefix.with_suffix(".png")) as image:
            ImageOps.grayscale(image).save(opts.preview/(stem+"-gray.png"))
        results[stem] = {
            "media_box_pt": [width, height], "embedded_fonts": len(fonts),
            "editable_svg_text": True, "values_checked": list(GUARDS[stem]),
        }
        if opts.replay:
            results[stem]["evidence_checked"] = verify[stem](data[stem], opts.replay)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
