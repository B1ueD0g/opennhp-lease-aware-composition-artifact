"""Render the motivation and system diagrams as editable, print-style SVGs."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess

import cairosvg

from diagram_primitives import Art, Bound

W = 507.6
INK, AXIS, RULE, WHITE = "#172635", "#485A6B", "#DDE5ED", "#FFFFFF"
BLUE, TEAL, CLAY, VIOLET = "#25466A", "#28796E", "#B75D3F", "#766593"
SLATE = "#68778B"
ICE, MINT, SAND, MIST = "#E9F0F6", "#E8F3EF", "#F8EEEA", "#F2F6F9"
HERE = Path(__file__).resolve().parent


def heading(art, x, y, letter, title, color=BLUE, tint=ICE, width=None):
    if width:
        art.line(x, y + 18, x + width - 7, y + 18, RULE, .74)
    art.rect(x, y+1, 3, 11, color, radius=1.3)
    art.text(x + 8, y + 10.3, letter, 10, color, True)
    art.text(x + 20.5, y + 10, title, 9.57, INK, True)


def paired():
    art = Art(
        W, 183, "Matched probes attribute added reachability",
        "Two equivalent bindings return the same result. Paired fresh connections distinguish "
        "prior access from the increment due to a tested admission. Switching the prior "
        "auxiliary lease reverses the measured ranking in the representative pair.",
    )

    art.line(143.7, 31, 143.7, 173, RULE, .60)
    art.line(316, 31, 316, 173, RULE, .60)
    with art.group("equivalent-bindings"):
        heading(art, 8, 8, "a", "Two equivalent bindings", width=136)
        art.text(9, 36, "Task: total for cohort B", 8.25, AXIS)

        for x, route, value, auxiliary, color, tint, icon in [
            (10, "Report", "7", "Auxiliary x", BLUE, ICE, "report"),
            (77, "Detail", "3 + 4", "Auxiliary y", CLAY, SAND, "detail"),
        ]:
            art.rect(x + 3, 48.5, 57, 39, tint, color, .44, radius=3)
            art.path(f"M {x+55} 46 l 4 3 v 35.5 l -4 -2 z",color,.27,fill=tint)
            art.rect(x, 45.5, 57, 39, WHITE, color, .72, radius=3)
            art.icon(icon, x + 5.3, 50.7, color, size=11.3)
            art.text(x + 20, 60, route, 8.5, INK, True,
                     fit=Bound(x + 20, 49, x + 55, 63))
            art.text(x + 28.5, 72, value, 10.7, color, True, "middle")
            art.text(x + 28.5, 81.5, auxiliary, 7.55, AXIS, anchor="middle")
            art.line(x + 28.5, 87.5, x + 28.5, 94.5, SLATE, .77)
        art.line(38.5, 94.5, 105.5, 94.5, SLATE, .77)
        art.arrow([(72, 94.5), (72, 106)], TEAL, .94, head=4)
        art.rect(18, 106, 108, 23, MINT, TEAL, .67, radius=4)
        art.icon("receipt", 24, 111.5, TEAL, size=11)
        art.text(39, 120.8, "Verified total = 7", 8.65, INK, True)

        art.rect(8, 142, 127, 34, SAND, radius=4)
        art.circle(14.8, 151.9, 3.5, WHITE, CLAY, .85)
        art.line(14.8, 150.2, 14.8, 152.2, CLAY, .80)
        art.circle(14.8, 153.35, .43, CLAY)
        art.text(22, 155, "ACK + connection succeeds", 8.1, INK)
        art.text(22, 168, "Which admission opened it?", 7.65, AXIS)

    with art.group("matched-position-attribution"):
        heading(art, 150, 8, "b", "Match endpoint and time", width=165)
        art.text(151, 36, "Illustration: two matched positions", 8.25, AXIS)
        art.rect(150, 46, 161, 82, WHITE, RULE, .73, radius=3)
        art.rect(151, 47, 159, 17, MIST, radius=2)
        art.rect(204, 65, 53, 62, MINT)
        art.rect(257, 65, 53, 62, SAND)
        art.rect(204, 105, 53, 23, "#D2E6DF")
        art.rect(257, 105, 53, 23, "#F2DED6")
        for x in (204, 257):
            art.line(x, 47, x, 128, RULE, .58)
        for y in (64, 84.5, 105):
            art.line(150, y, 311, y, RULE, .63)
        for x, label in ((230.5, "Position 1"), (283.5, "Position 2")):
            art.text(x, 58.1, label, 8.1, INK, True, "middle")
        for text, y in (("Execution", 77), ("Omission", 98), ("Attribution", 119)):
            art.text(155, y, text, 8.3, INK, text == "Attribution")

        def observation(x, y, denies=False):
            color = CLAY if denies else TEAL
            art.circle(x, y-2.6, 3.5, WHITE, color, .8)
            if denies:
                art.line(x-1.55, y-2.6, x+1.55, y-2.6, color, .9)
            else:
                art.path(f"M {x-1.6} {y-2.7} l 1 1.1 l 2.1 -2.2", color, .85)
            art.text(x + 6.9, y, "Denial" if denies else "Success", 8.0, INK)

        for x in (211.8, 264.8):
            observation(x, 77)
            observation(x, 98, x == 264.8)
        art.text(230.5, 119.4, "0 added", 8.65, TEAL, True, "middle")
        art.text(283.5, 119.4, "1 added", 8.65, CLAY, True, "middle")
        art.line(151, 140, 310, 140, RULE, .65)
        art.text(151, 155, "Same prior lease and intake", 8.1, INK, True)
        art.text(151, 168, "Omit tested admission and read", 7.85, AXIS)

    with art.group("native-reversal"):
        heading(art, 324, 8, "c", "Preferred binding reverses", width=180)
        art.text(324, 36, "Native OpenNHP: added probe slots", 8.25, AXIS)
        data = json.loads((HERE / "figure1-native-counts.json").read_text())["cases"]
        cases = ("P06", "P04")
        counts = tuple(tuple(len(data[case]["added_by_arm"][arm])
                             for arm in ("force_report", "force_detail"))
                       for case in cases)
        denom = data[cases[0]]["matched_positions_per_route"]
        assert counts == ((3, 9), (9, 3))
        assert denom == 44 and all(data[case]["matched_positions_per_route"] == denom for case in cases)
        plot_left, plot_right, floor = 342, 496, 113
        x_values = (376, 462)

        def y_of(value):
            return floor - value * 6.85

        for tick in (0, 3, 6, 9):
            y = y_of(tick)
            if tick:
                art.line(plot_left, y, plot_right, y, RULE, .50)
            art.line(plot_left - 3, y, plot_left, y, AXIS, .60)
            art.text(plot_left - 6, y + 2.7, str(tick), 8.0, AXIS, anchor="end")
        art.rect(plot_left, y_of(3)-5.2, plot_right-plot_left, 10.4, ICE, radius=1.2)
        art.line(plot_left, 45, plot_left, floor, AXIS, .70)
        art.line(plot_left, floor, plot_right, floor, AXIS, .70)
        for i, (label, color, dash) in enumerate((("Report", BLUE, None), ("Detail", CLAY, "3.7 2.6"))):
            y_values = tuple(y_of(values[i]) for values in counts)
            art.line(x_values[0], y_values[0], x_values[1], y_values[1], color, 1.65, dash)
            for j, (x, y) in enumerate(zip(x_values, y_values, strict=True)):
                if i:
                    art.diamond(x, y, 3.25, color)
                else:
                    art.circle(x, y, 3.2, WHITE, color, 1.18)
                art.text(x + (8 if j else -8), y + 3, str(counts[j][i]), 9.0, INK, True,
                         "start" if j else "end")
            leg_x = 359 + i * 72
            art.line(leg_x, 153, leg_x + 18, 153, color, 1.5, dash)
            if i:
                art.diamond(leg_x + 9, 153, 3.0, color)
            else:
                art.circle(leg_x + 9, 153, 2.75, WHITE, color, 1.08)
            art.text(leg_x + 23, 156, label, 8.25, INK)
        for x, case, name in zip(x_values, cases, ("Report", "Detail"), strict=True):
            art.rect(x - 37.5, 115.5, 75, 27, MINT, radius=2.5)
            art.line(x, floor, x, floor + 3, AXIS, .6)
            art.text(x, 128, f"{name} auxiliary", 8.0, INK, anchor="middle")
            art.text(x, 139, f"Pre-opened ({case})", 7.8, AXIS, anchor="middle")
        art.text(414, 173, f"{denom} matched positions per route and condition",
                 7.95, AXIS, anchor="middle")
    return art


def node(art, x, y, width, height, title, note, icon=None, accent=SLATE, layered=False):
    if layered:
        art.rect(x + 1.65, y + 1.65, width, height, ICE, accent, .5, radius=3.5)
    art.rect(x, y, width, height, WHITE, accent if layered else RULE,
             .75, radius=3.5)
    center = x + width / 2
    if layered:
        art.line(x+5, y+height-2.1, x+width-5, y+height-2.1, accent, .82)
    if icon:
        art.rect(x+3.5, y+3.0, 13.6, 13.6, ICE if accent==BLUE else MIST, radius=2.6)
    if icon:
        art.icon(icon, x + 5.2, y + 4.8, accent, size=10)
        art.text(x + 19, y + 13, title, 8.45, INK, True,
                 fit=Bound(x+19,y+1,x+width-2,y+height-1))
    else:
        art.text(center, y + 13, title, 8.45, INK, True, "middle",
                 fit=Bound(x+2,y+1,x+width-2,y+height-1))
    art.text(center, y + height - 5.1, note, 7.8, AXIS, anchor="middle",
             fit=Bound(x+2,y+1,x+width-2,y+height-1))


def management():
    art = Art(
        W, 224, "Receipt-gated routing and independent boundary evidence",
        "A contract and a verified receipt gate each tool call. The planner binds it using live "
        "lease bounds. Native admission, trusted cancellation, and independent paired audit "
        "have separate lanes.",
    )
    with art.group("lanes"):
        art.rect(7, 3, 494, 63, ICE, RULE, .52, radius=5)
        art.rect(7, 95, 494, 66, MIST, RULE, .52, radius=5)
        art.rect(7, 166, 494, 17.5, SAND, RULE, .52, radius=4)
        art.rect(7, 188, 494, 32, MINT, RULE, .52, radius=5)
        art.rect(7.7, 189.3, 1.7, 29.4, TEAL, radius=1.1)

    with art.group("online-routing"):
        heading(art, 12, 8, "a", "Receipt-gated routing", color=BLUE)
        art.text(496, 17.8, "Scope and task generation checked", 7.8, BLUE, anchor="end")
        for x, width, title, note, icon in [
            (12, 88, "Task input", "Contract + receipt", "receipt"),
            (112, 99, "Propose tool", "Text or gated LLM", "selector"),
            (223, 91, "Check policy", "Scope + generation", "dispatch"),
            (328, 90, "Bind group", "Route + cost bounds", "route"),
            (431, 65, "Lease state", "Live [L, H]", None),
        ]:
            node(art, x, 26, width, 33, title, note, icon, BLUE,
                 layered=title in {"Bind group", "Lease state"})
        for left, right in [(100, 112), (211, 223), (314, 328)]:
            art.arrow([(left, 42), (right, 42)], BLUE, 1.0, head=3.65)
        art.arrow([(431, 42), (418, 42)], BLUE, 1.0, head=3.65)
        art.arrow([(12, 127), (4, 127), (4, 79), (267.5, 79), (267.5, 59)],
                  TEAL, .91, "3.5 2.3", head=3.75)
        art.text(13, 75.3, "Verified business receipt", 8.15, TEAL)
        art.arrow([(373, 59), (373, 92), (449, 92), (449, 114)],
                  BLUE, 1.0, head=4)
        art.text(413, 88, "Approved group", 8.15, INK, anchor="middle")
        art.arrow([(486, 114), (486, 59)], TEAL, .91, "3.5 2.3", head=3.75)
        art.text(477, 74, "Trusted grant records", 8, TEAL, anchor="end")

    with art.group("native-admission"):
        heading(art, 12, 99, "b", "Native OpenNHP execution", color=SLATE)
        art.text(405, 108.5, "Group admission and dependent read", 7.7, AXIS, anchor="end")
        for x, width, title, note, icon in [
            (12, 88, "Evidence API", "Protected service", "service"),
            (145, 86, "NHP-AC", "Member rules", "firewall"),
            (278, 86, "NHP-Server", "Group policy", "server"),
            (409, 87, "NHP-Agent", "Admission client", "client"),
        ]:
            node(art, x, 114, width, 30.5, title, note, icon)
        for left, right, request, reply in [(231, 278, "AOP", "ART"), (364, 409, "KNK", "ACK")]:
            art.arrow([(right, 124.8), (left, 124.8)], INK, 1.0, head=3.8)
            art.arrow([(left, 138.6), (right, 138.6)], SLATE, .84, head=3.65)
            art.text((left + right) / 2, 120.7, request, 8.0, INK, True, "middle")
            art.text((left + right) / 2, 134.6, reply, 8.0, AXIS, anchor="middle")
        art.arrow([(145, 130), (100, 130)], INK, .98, head=3.8)
        art.text(122.5, 126.2, "Gates", 7.9, INK, anchor="middle")
        art.arrow([(454, 144.5), (454, 157), (57, 157), (57, 144.5)],
                  VIOLET, .98, "4 2.6", head=3.75)
        art.text(253, 153.1, "Dependent HTTP read after admission", 8.05,
                 VIOLET, anchor="middle")

    with art.group("cancellation-and-retirement"):
        art.icon("retire", 12, 169.4, CLAY, size=10)
        art.text(26, 178, "Trusted cancellation", 8.65, INK, True)
        art.arrow([(111, 175), (131, 175)], CLAY, .93, head=3.75)
        art.text(139, 178, "Invalidate dispatch", 8.2, INK)
        art.arrow([(217, 175), (242, 175)], CLAY, .93, head=3.75)
        art.text(251, 178, "Request retirement of bound context", 8.35, INK)

    with art.group("independent-audit"):
        heading(art, 12, 191, "c", "Independent paired audit", color=TEAL)
        art.text(495, 200.9, "Audit evidence only", 8.05, TEAL, True, "end")
        for x, label, icon in [
            (12, "Execution and omission", "windows"),
            (172, "Matched fresh connections", "probe"),
            (347, "Added access / retirement", "measure"),
        ]:
            art.rect(x-1.7, 204.8, 126, 14.7, WHITE, RULE, .55, radius=3)
            art.icon(icon, x+2, 207.0, TEAL, size=9.5)
            art.text(x+15.2, 215.35, label, 8.18, INK)
        for left, right in [(137, 169), (297, 344)]:
            art.arrow([(left, 212.8), (right, 212.8)], TEAL, .95, "3.4 2", head=3.55)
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
    page_update = target.with_suffix(".tmp.json")
    page.pop("/Group", None)
    page_update.write_text(json.dumps(describe))
    subprocess.run(["qpdf", "--remove-info", "--deterministic-id", str(temporary),
                    f"--update-from-json={page_update}", str(target.with_suffix(".pdf"))], check=True)
    page_update.unlink()
    temporary.unlink()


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
