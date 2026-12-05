"""Render the motivation and system diagrams as editable, print-style SVGs."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess

import cairosvg

from diagram_primitives import Art, Bound

W = 507.6
INK, SLATE, RULE, WHITE = "#182535", "#586674", "#CBD4DC", "#FFFFFF"
BLUE, TEAL, COPPER, PLUM = "#235A73", "#17665E", "#A64B34", "#61557F"
LIGHT, ICE, MINT, SAND = "#F3F6F8", "#EAF2F5", "#EBF4F1", "#F8EFEB"
HERE = Path(__file__).resolve().parent


def heading(art, x, y, letter, title):
    art.text(x, y, letter, 10.5, INK, True)
    art.text(x + 14, y, title, 9.65, INK, True)


def record(art, x, y, width, height, title, lines=(), *, fill=WHITE, stroke=RULE, accent=INK):
    """Draw a record with a label and one or two short fields."""
    art.rect(x, y, width, height, fill, stroke, .65, radius=1.6)
    fit = Bound(x + 5.5, y + 2, x + width - 3.5, y + height - 1)
    art.text(x + 6, y + 10.5, title, 8.7, accent, True, fit=fit)
    for index, (line, mono) in enumerate(lines):
        art.text(x + 6, y + 20.4 + 9.6 * index, line, 8.1, SLATE, fit=fit, mono=mono)


def centered(art, x, y, label, size=8.2, color=INK, bold=False, mono=False):
    art.text(x, y, label, size, color, bold, "middle", mono=mono)


def outcome(art, x, y, success=True):
    color = TEAL if success else COPPER
    art.circle(x, y - 2.7, 3.7, WHITE, color, .85)
    if success:
        art.path(f"M {x - 1.7} {y - 2.7} l 1.1 1.1 l 2.1 -2.4", color, .92)
    else:
        art.line(x - 1.65, y - 2.7, x + 1.65, y - 2.7, color, .92)
    art.text(x + 6.5, y, "Success" if success else "Denial", 8.2, INK)


def paired():
    art = Art(
        W, 183, "Matched probes attribute added reachability",
        "Report and detail produce the same verified total. Execution and omission compare "
        "fresh connections at matched endpoints and times. The added positions for report "
        "and detail reverse when the prior auxiliary lease changes.",
    )
    for x, right in ((8, 136), (149, 330), (343, 499)):
        art.line(x, 22, right, 22, RULE, .75)
    for x in (142.5, 336.5):
        art.line(x, 27, x, 176, RULE, .6)

    with art.group("equivalent-bindings"):
        heading(art, 8, 16, "a", "Equivalent task bindings")
        art.rect(8, 31, 128, 20, LIGHT, RULE, .65, radius=1.6)
        centered(art, 72, 44, "Task · cohort B total", 8.8, INK, True)
        for x in (38, 106):
            art.arrow([(72, 51), (72, 57), (x, 57), (x, 64)], SLATE, .87, head=3.7)

        for x, title, field, auxiliary in (
            (8, "Report", "7", "Auxiliary x"),
            (76, "Detail", "3 + 4", "Auxiliary y"),
        ):
            art.rect(x, 64, 60, 44, WHITE, RULE, .7, radius=1.6)
            art.rect(x + .4, 64.5, 59.2, 14, ICE)
            centered(art, x + 30, 74.7, title, 8.65, BLUE, True)
            centered(art, x + 30, 91.7, field, 11.3, INK, True, mono=True)
            centered(art, x + 30, 103.6, auxiliary, 8.1, SLATE)
            art.line(x + 30, 108, x + 30, 116, SLATE, .87)
        art.line(38, 116, 106, 116, SLATE, .87)
        art.arrow([(72, 116), (72, 124)], TEAL, .95, head=4)
        art.rect(8, 124, 128, 20, MINT, TEAL, .7, radius=1.6)
        centered(art, 72, 137.4, "Verified total = 7", 9.05, TEAL, True)
        art.line(8, 152, 136, 152, RULE, .65)
        art.text(8, 163, "ACK + successful connection", 8.4, INK)
        art.text(8, 174, "Which grant opened access?", 8.25, COPPER, True)

    with art.group("matched-position-attribution"):
        heading(art, 149, 16, "b", "Matched probe observations")
        art.text(149, 37, "Illustration · same endpoint and probe slot", 8.3, SLATE)
        art.rect(149, 44, 181, 98, WHITE, RULE, .7, radius=1.6)
        art.rect(149.4, 44.5, 180.2, 15.5, LIGHT)
        centered(art, 239.5, 55, "Same prior lease and intake", 8.45, TEAL, True)
        art.rect(204, 116, 62, 25.5, MINT)
        art.rect(266, 116, 63.6, 25.5, SAND)
        for x in (204, 266):
            art.line(x, 60, x, 142, RULE, .65)
        for y in (60, 77, 97, 116):
            art.line(149, y, 330, y, RULE, .65)
        art.text(155, 71.5, "Arm", 8.2, SLATE, True)
        centered(art, 235, 71.5, "Position 1", 8.2, SLATE, True)
        centered(art, 298, 71.5, "Position 2", 8.2, SLATE, True)
        art.text(155, 90.5, "Execution", 8.45, INK, True)
        art.text(155, 110, "Omission", 8.45, INK, True)
        art.text(155, 131.6, "Attribution", 8.35, INK, True)
        for x in (216, 278):
            outcome(art, x, 90.5)
            outcome(art, x, 110, success=(x == 216))
        centered(art, 235, 126.4, "Prior access", 8.3, TEAL, True)
        centered(art, 298, 126.4, "Added access", 8.3, COPPER, True)
        centered(art, 235, 137, "0 added", 8.2, TEAL, mono=True)
        centered(art, 298, 137, "1 added", 8.2, COPPER, mono=True)
        art.text(149, 157, "Omission skips the tested admission and read.", 8.3, SLATE)
        art.text(149, 170, "Denial requires enforcement evidence.", 8.3, SLATE)

    with art.group("native-reversal"):
        heading(art, 343, 16, "c", "Exposure ranking reverses")
        art.text(343, 37, "Execution-only successes", 8.3, SLATE)
        data = json.loads((HERE / "figure1-native-counts.json").read_text())["cases"]
        for case, endpoint, expected, y in (
            ("P06", "x", (3, 9), 45),
            ("P04", "y", (9, 3), 101),
        ):
            evidence = data[case]
            counts = tuple(len(evidence["added_by_arm"][arm])
                           for arm in ("force_report", "force_detail"))
            assert counts == expected == tuple(evidence["measured_counts_report_detail"])
            assert evidence["matched_positions_per_route"] == 44
            art.rect(343, y, 156, 49, WHITE, RULE, .65, radius=1.6)
            art.rect(343.4, y + .45, 155.2, 14.5, LIGHT)
            art.text(349, y + 10.5, f"Prior lease covers {endpoint}", 8.45, TEAL, True)
            art.text(493, y + 10.5, case, 8.1, SLATE, anchor="end", mono=True)
            x_orig = 383
            art.line(x_orig, y + 19, x_orig, y + 45, RULE, .65)
            for index, (route, count) in enumerate(zip(("Report", "Detail"), counts, strict=True)):
                y_bar = y + 21 + 14 * index
                art.text(349, y_bar + 6.5, route, 8.3, INK)
                width = count * 10.35
                art.rect(x_orig, y_bar, width, 7, SAND, COPPER, .65)
                art.text(x_orig + width + 5.5, y_bar + 6.5, str(count), 8.4,
                         COPPER, True, mono=True)
        art.text(343, 164, "44 matched positions", 8.3, SLATE)
        art.text(343, 175, "per route and condition", 8.3, SLATE)
    return art


def management():
    art = Art(
        W, 224, "Receipt-gated routing and independent boundary evidence",
        "A verified receipt and contract constrain a typed capability before the planner "
        "selects an approved binding under trusted lease bounds. The native agent, server "
        "and access controller exchange admission messages. Trusted cancellation invalidates "
        "dispatch and issues a retirement request. The paired audit is independent.",
    )

    with art.group("online-routing"):
        heading(art, 8, 15, "a", "Receipt-gated authorization and planning")
        art.line(8, 20, 499, 20, RULE, .7)
        art.rect(138, 23.5, 361, 55, LIGHT, RULE, .7, radius=2)
        art.text(493, 34, "Trusted dispatch boundary", 8.15, BLUE, True, "end")

        art.rect(147, 25.5, 106, 12, WHITE, RULE, .65, radius=1.15)
        centered(art, 200, 34.15, "Contract + verified receipt", 8.15, TEAL, True)
        art.arrow([(200, 37.5), (200, 42.5)], TEAL, .86, head=3.3)

        record(art, 8, 42.5, 112, 33, "Typed capability",
               (("operation / object", True), ("Text or gated LLM", False)))
        record(art, 147, 42.5, 106, 33, "Authorize call",
               (("Principal + scope", False), ("Active generation", False)), stroke=BLUE, accent=BLUE)
        record(art, 271, 42.5, 117, 33, "Deterministic planner",
               (("Select approved group", False), ("Bound exposure cost", False)), stroke=BLUE, accent=BLUE)
        record(art, 410, 42.5, 82, 33, "Lease bounds",
               (("Trusted grants", False), ("[L, H]", True)), stroke=TEAL, accent=TEAL)
        for left, right in ((120, 147), (253, 271)):
            art.arrow([(left, 58.5), (right, 58.5)], BLUE, .97, head=4)
        art.arrow([(410, 58.5), (388, 58.5)], TEAL, .94, "3.2 2", head=3.95)

        art.arrow([(329.5, 75.5), (329.5, 88), (3, 88), (3, 128), (8, 128)],
                  BLUE, 1.0, head=3.7)
        centered(art, 183, 85.1, "Dispatch selected binding", 8.15, BLUE, True)

    with art.group("native-admission"):
        heading(art, 8, 101.4, "b", "Native OpenNHP execution")
        art.line(8, 106.5, 499, 106.5, RULE, .7)
        for x, width, title, field in (
            (8, 82, "NHP-Agent", "Admission client"),
            (152, 75, "NHP-Server", "Group policy"),
            (289, 75, "NHP-AC", "Member rules"),
            (417, 82, "Evidence API", "Protected service"),
        ):
            record(art, x, 112, width, 27, title, ((field, False),))

        for left, right, request, reply in ((90, 152, "KNK", "ACK"), (227, 289, "AOP", "ART")):
            art.arrow([(left, 121.5), (right, 121.5)], INK, .97, head=4)
            art.arrow([(right, 135.5), (left, 135.5)], SLATE, .84, head=3.75)
            centered(art, (left + right) / 2, 118.65, request, 8.35, INK, True, mono=True)
            centered(art, (left + right) / 2, 132.65, reply, 8.35, SLATE, True, mono=True)
        art.arrow([(364, 127), (417, 127)], INK, .92, head=3.8)
        centered(art, 390.5, 123.25, "Gates", 8.1, INK)

        art.arrow([(49, 139), (49, 156), (458, 156), (458, 139)],
                  PLUM, .94, "4 2.6", head=3.9)
        centered(art, 253.5, 152.2, "Dependent HTTP read after admission", 8.3, PLUM, True)

    with art.group("cancellation-and-retirement"):
        record(art, 8, 162, 220, 25, "Commit application cancellation",
               (("Invalidate dispatch for the canceled generation", False),), fill=LIGHT)
        art.arrow([(228, 174.5), (280, 174.5)], COPPER, .97, head=4)
        record(art, 280, 162, 219, 25, "Request retirement of the bound context",
               (("OpenNHP group exit (EXT)", False),), fill=SAND, accent=COPPER)

    with art.group("independent-audit"):
        art.line(8, 192, 499, 192, RULE, .7)
        heading(art, 8, 203.2, "c", "Independent paired audit")
        for x, width, title, fill in (
            (8, 125, "Execution and omission", WHITE),
            (158, 152, "Matched fresh connections", WHITE),
            (335, 164, "Added access and retirement evidence", MINT),
        ):
            art.rect(x, 207.7, width, 13.6, fill, RULE, .65, radius=1.5)
            centered(art, x + width / 2, 217.25, title, 8.55, INK)
        for left, right in ((133, 158), (310, 335)):
            art.arrow([(left, 214.5), (right, 214.5)], TEAL, .93, "3.2 2", head=3.9)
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
