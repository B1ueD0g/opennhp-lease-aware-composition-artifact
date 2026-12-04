"""Draw the IEEE TSC motivation and method panels from editable SVG geometry."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess

import cairosvg

from diagram_primitives import Art, Bound

W = 507.6
NAVY, SLATE, GRID, WHITE = "#13243A", "#495C72", "#D3DEEA", "#FFFFFF"
BLUE, TEAL, AMBER, CORAL, VIOLET = "#2455B8", "#007F73", "#9A570C", "#BF443B", "#7453A6"
BLUE_L, TEAL_L, AMBER_L, CORAL_L, VIOLET_L = "#EDF3FF", "#E5F5EF", "#FFF2DD", "#FFF0EB", "#F3EEFA"
CONTROL, EDGE, AUDIT = "#F5F8FE", "#F8F9FC", "#F1F9F6"
HERE = Path(__file__).resolve().parent


def panel_title(a, x, y, letter, title, color, span):
    a.rect(x, y, 13, 13, color, radius=2.8)
    a.text(x+6.5, y+9.1, letter, 9.2, WHITE, True, "middle")
    a.text(x+18.4, y+10.1, title, 10.1, NAVY, True, fit=Bound(x+17, y, x+span, y+14))


def square_icon(a, icon, x, y, fill, color):
    a.rect(x, y, 15, 15, fill, radius=3.0)
    a.icon(icon, x+2.15, y+2.15, color, 10.7)


def option(a, x, y, w, name, value, icon, color, fill):
    a.rect(x, y+1.25, w, 43.5, GRID, radius=3.7)
    a.rect(x, y, w, 43.5, fill, radius=3.7)
    a.line(x+4, y+1.1, x+w-4, y+1.1, color, 0.75)
    a.icon(icon, x+5, y+6, color, 12.5)
    a.text(x+22, y+15.7, name, 8.3, color, True,
           fit=Bound(x+20, y+6, x+w-2, y+18))
    a.text(x+w/2, y+35, value, 13, NAVY, True, "middle")


def state(a, x, y, kind):
    if kind == "both":
        a.circle(x, y, 5.3, TEAL)
        a.path(f"M {x-2.65} {y} l 1.6 1.75 l 3.35 -3.65", WHITE, 1.25)
    elif kind == "new":
        a.rect(x-5.1, y-5.1, 10.2, 10.2, CORAL, radius=1.75)
        a.path(f"M {x-2.65} {y} l 1.6 1.75 l 3.35 -3.65", WHITE, 1.25)
    else:
        a.circle(x, y, 5.15, WHITE, SLATE, 1.05)
        a.path(f"M {x-2.05} {y-2.05} l 4.1 4.1 m 0 -4.1 l -4.1 4.1", SLATE, 1.04)


def paired():
    a = Art(W, 183, "Matched probes reveal newly reachable positions",
            "Two eligible bindings return the same total. A paired omission distinguishes prior from new access. "
            "When the prior auxiliary lease is switched, the measured ranking reverses in the representative pair.")
    with a.group("equivalent-bindings"):
        a.rect(3.5, 4, 132, 174, EDGE, GRID, .65, 6)
        panel_title(a, 10, 10, "a", "Same verified result", BLUE, 119)
        a.text(11, 38, "Task: total for cohort B", 8.2, SLATE, True)
        option(a, 10, 46, 55, "Report", "7", "report", BLUE, BLUE_L)
        option(a, 74, 46, 55, "Detail", "3 + 4", "detail", AMBER, AMBER_L)
        a.line(37.5, 91.3, 37.5, 98.5, BLUE, 1.0)
        a.line(101.5, 91.3, 101.5, 98.5, AMBER, 1.0)
        a.line(37.5, 98.5, 101.5, 98.5, SLATE, 1.0)
        a.arrow([(69.5, 98.5), (69.5, 107.8)], SLATE, 1.02, head=3.7)
        a.rect(21, 109, 97, 23.5, WHITE, GRID, .6, 3)
        a.icon("receipt", 29, 114.4, TEAL, 12.5)
        a.text(45, 123.4, "Verified total = 7", 8.6, NAVY, True)
        a.rect(10, 140, 119, 30.5, BLUE_L, radius=3.2)
        a.line(11, 143.5, 11, 167.0, BLUE, 1.65)
        a.text(16, 152, "ACK + connection success", 7.45, NAVY, True)
        a.text(16, 164, "Which request opened access?", 7.5, SLATE)

    with a.group("matched-position-attribution"):
        a.rect(141.5, 4, 173, 174, WHITE, GRID, .65, 6)
        panel_title(a, 148, 10, "b", "Pair endpoint and time", TEAL, 158)
        a.text(148.5, 38, "Illustration: two matched positions", 8.05, SLATE)
        a.rect(148, 46, 159.5, 85.5, EDGE, GRID, .6, 4)
        a.rect(212, 47, 46, 83.6, TEAL_L, radius=2)
        a.rect(258.6, 47, 48, 83.6, CORAL_L, radius=2)
        a.text(235, 58.8, "Position 1", 7.65, TEAL, True, "middle")
        a.text(282.5, 58.8, "Position 2", 7.65, CORAL, True, "middle")
        for y in (64.6, 86.1, 107.6):
            a.line(148.5, y, 307.0, y, GRID, .64)
        a.text(154, 78.5, "Execution", 8.2, NAVY, True)
        a.text(154, 100, "Omission", 8.2, NAVY, True)
        a.text(154, 122, "Attribution", 7.9, SLATE, True)
        state(a, 235, 75.3, "both")
        state(a, 282.5, 75.3, "new")
        state(a, 235, 96.8, "both")
        state(a, 282.5, 96.8, "fail")
        a.text(235, 121.5, "0 added", 8.1, TEAL, True, "middle")
        a.text(282.5, 121.5, "1 added", 8.1, CORAL, True, "middle")
        a.icon("windows", 149, 141.6, SLATE, 11.5)
        a.text(164, 150, "Same prior lease and intake", 7.75, NAVY)
        a.icon("retire", 149, 154.5, SLATE, 11.5)
        a.text(164, 163, "Omit tested admission + read", 7.65, NAVY)

    with a.group("native-reversal"):
        a.rect(320.5, 4, 183.6, 174, CONTROL, GRID, .65, 6)
        panel_title(a, 327, 10, "c", "Preferred binding reverses", BLUE, 170)
        data = json.loads((HERE/"figure1-native-counts.json").read_text())["cases"]
        cases = ("P06", "P04")
        route_names = ("Report", "Detail")
        force_names = ("force_report", "force_detail")
        counts = tuple(tuple(len(data[c]["added_by_arm"][arm]) for arm in force_names) for c in cases)
        assert counts == ((3,9),(9,3))
        assert all(data[c]["matched_positions_per_route"] == 44 for c in cases)
        a.text(327.4, 38, "Native OpenNHP: added positions", 8.05, SLATE)
        a.rect(345, 47, 150.5, 76, WHITE, GRID, .6, 4)
        xvals = 369, 473
        y_of = lambda v: 121 - 7.15*v
        for v in (0, 3, 6, 9):
            y = y_of(v)
            a.line(345.4, y, 495, y, GRID, 0.7, None if v == 0 else "2 2")
            a.text(340.7, y+2.55, str(v), 7.25, SLATE, anchor="end")
        for index, (color, dash) in enumerate(((BLUE, None), (AMBER, "4.7 2.5"))):
            y0, y1 = [y_of(count[index]) for count in counts]
            a.line(xvals[0], y0, xvals[1], y1, color, 2.15, dash)
            for i, (x, y) in enumerate(zip(xvals, (y0,y1), strict=True)):
                if index:
                    a.diamond(x, y, 4.5, color)
                else:
                    a.circle(x, y, 4.45, color, WHITE, 0.78)
                inset = 8
                a.text(x+(-inset if i==0 else inset), y+3.2, str(counts[i][index]), 9.3, color, True,
                       "end" if i==0 else "start")
        for x, title, condition in [(369, "Report auxiliary", "Pre-opened · P06"),
                                    (473, "Detail auxiliary", "Pre-opened · P04")]:
            a.text(x, 135.3, title, 7.65, NAVY, True, "middle")
            a.text(x, 145.3, condition, 7.25, SLATE, anchor="middle")
        a.line(332, 155.7, 351, 155.7, BLUE, 1.6)
        a.circle(341.5, 155.7, 2.7, BLUE)
        a.text(355, 158.5, route_names[0], 7.45, NAVY, True)
        a.line(410, 155.7, 429, 155.7, AMBER, 1.5, "3 2")
        a.diamond(419.5, 155.7, 2.95, AMBER)
        a.text(433, 158.5, route_names[1], 7.45, NAVY, True)
        a.text(412, 171, "44 matched positions per route and condition", 7.2, SLATE, anchor="middle")
    return a


def block(a, x, y, w, title, note, icon, color, pale, *, hero=False, height=33):
    a.rect(x, y+1.1, w, height, GRID, radius=3.6)
    a.rect(x, y, w, height, WHITE, color if hero else GRID, 0.88 if hero else .68, 3.6)
    a.line(x+3.0, y+2.3, x+3.0, y+height-2.3, color, 1.45 if hero else .88)
    square_icon(a, icon, x+7, y+6, pale, color)
    a.text(x+25.5, y+16.2, title, 8.45, NAVY, True,
           fit=Bound(x+24.5, y+3.0, x+w-3, y+19))
    a.text(x+w/2, y+height-4.7, note, 7.38, SLATE, anchor="middle",
           fit=Bound(x+4, y+18, x+w-2.2, y+height-2.4))


def management():
    a = Art(W, 224, "Receipt-gated routing and independent boundary evidence",
            "Online authorization and the lease planner feed the native OpenNHP admission path. "
            "Application cancellation and network retirement are distinct. The paired audit is independent.")
    a.rect(3.5, 4, 500.6, 75, CONTROL, GRID, .68, 5.6)
    a.rect(3.5, 91, 500.6, 70.1, EDGE, GRID, .68, 5.6)
    a.rect(3.5, 165.4, 500.6, 18.2, AMBER_L, "#E5C898", .66, 4)
    a.rect(3.5, 188, 500.6, 32.8, AUDIT, TEAL, .75, 5.6, "3.1 2.4")

    with a.group("control-plane"):
        panel_title(a, 10, 8, "a", "Receipt-gated routing", BLUE, 255)
        top_defs = [
            (11, 88, "Task input", "Contract + receipt", "receipt", BLUE, BLUE_L),
            (112, 101, "Propose tool", "Text or gated LLM", "selector", VIOLET, VIOLET_L),
            (226, 95, "Check policy", "Scope + generation", "dispatch", BLUE, BLUE_L),
            (334, 89, "Bind group", "Route + cost bounds", "route", BLUE, BLUE_L),
            (436, 61, "", "Live [L, H]", "clock", TEAL, TEAL_L),
        ]
        for left,right in [(99,112),(213,226),(321,334)]:
            a.arrow([(left,44),(right,44)], BLUE, 1.24, head=3.8)
        a.arrow([(436,44),(423,44)], TEAL, 1.16, head=3.8)
        for x,w,title,note,icon,color,pale in top_defs[:-1]:
            block(a, x, 26, w, title, note, icon, color, pale, hero=(x==334))
        a.rect(436, 27, 61, 32, TEAL_L, "#B5DAD0", .68, 4)
        a.icon("clock", 440, 31, TEAL, 10.3)
        a.text(452.4, 39.1, "Lease state", 7.7, TEAL, True)
        a.text(466.5, 53.1, "Live [L, H]", 8.3, NAVY, True, "middle")

        # The dependent read and the verified receipt use distinct corridors.
        a.arrow([(12,127),(7,127),(7,72),(273.5,72),(273.5,59.8)], BLUE, .99, "3.3 2.2", head=3.8)
        a.rect(70, 66.8, 108, 10, CONTROL, radius=2.45)
        a.text(124, 74.55, "Verify business receipt", 7.55, BLUE, True, "middle")
        a.arrow([(378.5,60.1),(378.5,83.4),(448,83.4),(448,114)], BLUE, 1.22, head=4.25)
        a.rect(383.4, 76.0, 58, 9.6, WHITE, radius=2.3)
        a.text(412.4, 83.3, "Approved group", 7.2, BLUE, True, "middle")
        a.arrow([(490,113.4),(490,60.3)], TEAL, 1.13, "3 2", head=3.8)
        a.text(485, 73, "Trusted grant records", 7.4, TEAL, True, "end")

    with a.group("native-execution"):
        panel_title(a, 10, 94.1, "b", "Native OpenNHP execution", NAVY, 260)
        bottom_defs = [
            (12,88,"Evidence API","Protected service","service"),
            (145,86,"NHP-AC","Member rules","firewall"),
            (278,86,"NHP-Server","Group policy","server"),
            (409,88,"NHP-Agent","Admission client","client")
        ]
        for left,right,top,bottom in [(231,278,"AOP","ART"),(364,409,"KNK","ACK")]:
            a.arrow([(right,126),(left,126)], NAVY, 1.15, head=4)
            a.arrow([(left,139.5),(right,139.5)], SLATE, .98, head=3.65)
            a.text((left+right)/2, 122.8, top, 7.65, NAVY, True, "middle")
            a.text((left+right)/2, 136.5, bottom, 7.65, SLATE, True, "middle")
        a.arrow([(145,131),(100,131)], NAVY, 1.1, head=4)
        a.text(122.5, 127.8, "Gates", 7.5, NAVY, anchor="middle")
        for x,w,title,note,icon in bottom_defs:
            block(a, x, 114, w, title, note, icon, NAVY, "#F0F3FA", height=30.5)
        a.arrow([(459,146),(459,154),(57,154),(57,145.5)], VIOLET, 1.1, "4 2.4", head=3.7)
        a.rect(164.3, 149.05, 178, 10, EDGE, radius=2.3)
        a.text(253.3, 156.75, "Dependent HTTP read after admission", 7.55, VIOLET, True, "middle")

    with a.group("cancellation-and-retirement"):
        a.icon("retire", 11.1, 168.9, AMBER, 11)
        a.text(26.5, 177.2, "Trusted cancellation", 8.0, NAVY, True)
        a.arrow([(108.5,174.4),(128,174.4)], AMBER, 1.1, head=4.0)
        a.text(134.5, 177.2, "Invalidate dispatch", 8.0, NAVY, True)
        a.arrow([(211,174.4),(233,174.4)], AMBER, 1.1, head=4.0)
        a.text(241, 177.2, "Request retirement of bound context", 8.0, NAVY, True)

    with a.group("independent-audit"):
        panel_title(a, 10, 190.5, "c", "Independent paired audit", TEAL, 260)
        a.text(496, 200.2, "Evidence only", 7.35, TEAL, True, "end")
        for x, text, ico in [(13,"Execution + omission","windows"),
                             (175,"Matched fresh connections","probe"),
                             (351,"Added access / retirement","measure")]:
            a.icon(ico, x, 205.7, TEAL, 10.9)
            a.text(x+14.4, 214.2, text, 8.0, NAVY, True)
        for left,right in [(115,168),(308,344)]:
            a.arrow([(left,211.1),(right,211.1)], TEAL, 1.08, "3 2", head=4)
    return a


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
