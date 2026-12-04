"""Render the motivation and system diagrams as editable, print-style SVGs."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess

import cairosvg

from diagram_primitives import Art, Bound

W = 507.6
INK, AXIS, GRID, WHITE = "#202830", "#515A61", "#C9CDD1", "#FFFFFF"
BLUE, AMBER = "#21658E", "#934816"
HERE = Path(__file__).resolve().parent


def heading(art, x, y, letter, title):
    art.text(x, y, f"({letter})", 8.6, INK, True)
    art.text(x + 16, y, title, 9.2, INK, True)


def paired():
    art = Art(
        W, 183, "Matched probes attribute added reachability",
        "Two routes deliver an equivalent result. Matching execution to omission distinguishes "
        "prior access from new reachability. Switching the prior auxiliary lease reverses "
        "the measured ranking in the representative pair.",
    )
    for x in (143, 316):
        art.line(x, 5, x, 177, GRID, .55)

    with art.group("equivalent-bindings"):
        heading(art, 5, 13, "a", "Two eligible bindings")
        art.text(5, 29, "Task: total for cohort B", 8, AXIS)
        for x, route, value, color in [(33, "Report", "7", BLUE), (108, "Detail", "3 + 4", AMBER)]:
            art.text(x, 53, route, 8.5, color, True, "middle")
            art.text(x, 69, value, 11.3, INK, True, "middle")
            art.line(x, 75, x, 88, AXIS, .75)
        art.line(33, 88, 108, 88, AXIS, .75)
        art.arrow([(70.5, 88), (70.5, 101)], AXIS, .76, head=4)
        art.text(70.5, 115, "Verified total = 7", 9, INK, True, "middle")
        art.line(5, 130, 134, 130, GRID, .55)
        art.text(5, 146, "ACK + connection success", 7.85, INK)
        art.text(5, 158, "Which request opened access?", 7.8, AXIS)

    with art.group("matched-position-attribution"):
        heading(art, 152, 13, "b", "Match endpoint and time")
        art.text(152, 29, "Illustration: two matched positions", 8, AXIS)
        for y, color, width in [(45, AXIS, .65), (64, GRID, .56), (109, AXIS, .60), (130, AXIS, .65)]:
            art.line(152, y, 306, y, color, width)
        for x, label in [(229, "Position 1"), (285, "Position 2")]:
            art.text(x, 57, label, 8, INK, True, "middle")
        for y, name, first, second in [(80, "Execution", "Success", "Success"), (100, "Omission", "Success", "Denial")]:
            art.text(153, y, name, 8.1, INK)
            art.text(229, y, first, 8, INK, anchor="middle")
            art.text(285, y, second, 8, INK, anchor="middle")
        art.text(153, 123, "Attribution", 8.1, INK, True)
        art.text(229, 123, "0 added", 8.1, INK, True, "middle")
        art.text(285, 123, "1 added", 8.1, BLUE, True, "middle")
        art.text(152, 146, "Same prior lease and intake", 7.9, AXIS)
        art.text(152, 158, "Omit tested admission and read", 7.9, AXIS)

    with art.group("native-reversal"):
        heading(art, 325, 13, "c", "Preferred binding reverses")
        art.text(325, 29, "Native OpenNHP: added positions", 8, AXIS)
        data = json.loads((HERE / "figure1-native-counts.json").read_text())["cases"]
        cases = ("P06", "P04")
        counts = tuple(tuple(len(data[case]["added_by_arm"][arm]) for arm in ("force_report", "force_detail"))
                       for case in cases)
        assert counts == ((3, 9), (9, 3))
        assert all(data[case]["matched_positions_per_route"] == 44 for case in cases)
        plot_left, plot_right, floor = 345, 502, 115
        x_values = (380, 466)

        def y_of(value):
            return floor - value * 7.4

        for tick in (0, 3, 6, 9):
            y = y_of(tick)
            if tick:
                art.line(plot_left, y, plot_right, y, GRID, .50)
            art.line(plot_left - 3, y, plot_left, y, AXIS, .60)
            art.text(plot_left - 6, y + 2.5, str(tick), 7.6, AXIS, anchor="end")
        art.line(plot_left, 44, plot_left, floor, AXIS, .68)
        art.line(plot_left, floor, plot_right, floor, AXIS, .68)
        for i, (label, color, dash) in enumerate((("Report", BLUE, None), ("Detail", AMBER, "4 2.6"))):
            y_values = tuple(y_of(values[i]) for values in counts)
            art.line(x_values[0], y_values[0], x_values[1], y_values[1], color, 1.3, dash)
            for j, (x, y) in enumerate(zip(x_values, y_values, strict=True)):
                if i:
                    art.diamond(x, y, 3.1, color)
                else:
                    art.circle(x, y, 3.15, WHITE, color, 1)
                art.text(x + (7 if j else -7), y + 2.8, str(counts[j][i]), 8.35, color, True,
                         "start" if j else "end")
            leg_x = 365 + i * 68
            art.line(leg_x, 151, leg_x + 18, 151, color, 1.3, dash)
            if i:
                art.diamond(leg_x + 9, 151, 2.75, color)
            else:
                art.circle(leg_x + 9, 151, 2.55, WHITE, color, .95)
            art.text(leg_x + 23, 154, label, 8, INK)
        for x, case, name in zip(x_values, cases, ("Report", "Detail"), strict=True):
            art.line(x, floor, x, floor + 3, AXIS, .60)
            art.text(x, 129, f"{name} auxiliary", 7.8, INK, anchor="middle")
            art.text(x, 140, f"Pre-opened ({case})", 7.35, AXIS, anchor="middle")
        art.text(422, 169, "44 matched positions per route and condition", 7.6, AXIS, anchor="middle")
    return art


def node(art, x, y, width, height, title, note, stroke=AXIS):
    art.rect(x, y, width, height, WHITE, stroke, .7)
    area = Bound(x + 2, y + 1, x + width - 2, y + height - 1)
    center = x + width / 2
    art.text(center, y + 12.5, title, 8.3, INK, True, "middle", fit=area)
    art.text(center, y + height - 5.5, note, 7.45, AXIS, anchor="middle", fit=area)


def management():
    art = Art(
        W, 224, "Receipt-gated routing and independent boundary evidence",
        "A contract and a verified receipt gate each tool call. The planner binds it using live "
        "lease bounds. Native admission, trusted cancellation, and the independent paired audit "
        "remain distinct.",
    )
    with art.group("online-routing"):
        heading(art, 11, 15, "a", "Receipt-gated routing")
        for x, width, title, note in [
            (11, 88, "Task input", "Contract + receipt"),
            (112, 101, "Propose tool", "Text or gated LLM"),
            (226, 95, "Check policy", "Scope + generation"),
            (334, 89, "Bind group", "Route + cost bounds"),
            (436, 61, "Lease state", "Live [L, H]"),
        ]:
            node(art, x, 28, width, 33, title, note, BLUE if x in (334, 436) else AXIS)
        for left, right in [(99, 112), (213, 226), (321, 334)]:
            art.arrow([(left, 44.5), (right, 44.5)], INK, .85, head=3.65)
        art.arrow([(436, 44.5), (423, 44.5)], BLUE, .90, head=3.65)
        art.arrow([(12, 127), (6, 127), (6, 77.5), (273.5, 77.5), (273.5, 61)], BLUE, .85,
                  "3.2 2.0", head=3.65)
        art.text(18, 74, "Verify business receipt", 7.75, BLUE)
        art.arrow([(378.5, 61), (378.5, 92), (448, 92), (448, 114)], INK, .9, head=4)
        art.text(414, 88.7, "Approved group", 7.65, INK, anchor="middle")
        art.arrow([(490, 114), (490, 61)], BLUE, .85, "3.2 2.0", head=3.65)
        art.text(483, 74, "Trusted grant records", 7.7, BLUE, anchor="end")

    with art.group("native-admission"):
        art.line(11, 94, 369, 94, GRID, .58)
        heading(art, 11, 105, "b", "Native OpenNHP execution")
        for x, width, title, note in [
            (12, 88, "Evidence API", "Protected service"),
            (145, 86, "NHP-AC", "Member rules"),
            (278, 86, "NHP-Server", "Group policy"),
            (409, 88, "NHP-Agent", "Admission client"),
        ]:
            node(art, x, 114, width, 30.5, title, note)
        for left, right, request, reply in [(231, 278, "AOP", "ART"), (364, 409, "KNK", "ACK")]:
            art.arrow([(right, 124.5), (left, 124.5)], INK, .90, head=3.8)
            art.arrow([(left, 138.3), (right, 138.3)], INK, .75, head=3.65)
            art.text((left + right) / 2, 121.2, request, 7.65, INK, anchor="middle")
            art.text((left + right) / 2, 135.1, reply, 7.65, INK, anchor="middle")
        art.arrow([(145, 130), (100, 130)], INK, .87, head=3.8)
        art.text(122.5, 126.7, "Gates", 7.5, INK, anchor="middle")
        art.arrow([(459, 144.5), (459, 157), (57, 157), (57, 144.5)], BLUE, .85, "3.2 2.0", head=3.65)
        art.text(253, 153.3, "Dependent HTTP read after admission", 7.75, BLUE, anchor="middle")

    with art.group("cancellation-and-retirement"):
        art.line(11, 164, 497, 164, GRID, .60)
        art.text(12, 178, "Trusted cancellation", 8.2, INK, True)
        art.arrow([(97, 175), (116, 175)], INK, .85, head=3.65)
        art.text(124, 178, "Invalidate dispatch", 8.1, INK)
        art.arrow([(201, 175), (229, 175)], INK, .85, head=3.65)
        art.text(238, 178, "Request retirement of bound context", 8.1, INK)

    with art.group("independent-audit"):
        art.line(11, 186, 497, 186, AXIS, .65)
        heading(art, 11, 198, "c", "Independent paired audit")
        art.text(497, 198, "Evidence only", 7.65, AXIS, anchor="end")
        for x, label in [
            (12, "Execution and omission"),
            (174, "Matched fresh connections"),
            (353, "Added access / retirement"),
        ]:
            art.text(x, 217, label, 8.1, INK)
        for left, right in [(108, 165), (285, 344)]:
            art.arrow([(left, 214), (right, 214)], AXIS, .8, dash="3.2 2.0", head=3.65)
    return art


def export(art, target):
    svg = art.svg()
    target.with_suffix(".svg").write_text(svg)
    cairosvg.svg2png(bytestring=svg.encode(), write_to=str(target.with_suffix(".png")), scale=2.7)
    temporary = target.with_suffix(".tmp.pdf")
    cairosvg.svg2pdf(bytestring=svg.encode(), write_to=str(temporary))
    # Cairo adds an unnecessary isolated page group to opaque SVGs.
    # Removing it avoids duplicate /Group dictionaries after embedding with pdfTeX.
    page_ref = subprocess.check_output(["qpdf", "--show-pages", str(temporary)], text=True).splitlines()[0].split(": ")[1]
    object_number = page_ref.split()[0]
    describe = json.loads(subprocess.check_output(["qpdf", "--json-output=2", "--json-key=qpdf",
                                                  f"--json-object={object_number}", "--json-stream-data=none",
                                                  str(temporary)], text=True))
    page = describe["qpdf"][1][f"obj:{page_ref}"]["value"]
    if "/Group" in page:
        del page["/Group"]
        page_update = target.with_suffix(".tmp.json")
        page_update.write_text(json.dumps(describe))
        subprocess.run(["qpdf", str(temporary), f"--update-from-json={page_update}",
                        str(target.with_suffix(".pdf"))], check=True)
        page_update.unlink()
        temporary.unlink()
    else:
        temporary.replace(target.with_suffix(".pdf"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE)
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    report = {}
    for stem, build in [("paired-audit", paired), ("management", management)]:
        art = build()
        report[stem] = art.validate()
        export(art, args.out/stem)
    (args.out/"hero-layout-checks.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__ == "__main__":
    main()
