"""Render IEEE TSC Supplementary Figs. S1–S4 from archived numeric inputs."""

import argparse
import json
from math import ceil
from pathlib import Path
from statistics import mean, median

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
from matplotlib.text import Text
from matplotlib.ticker import PercentFormatter

INK, NEUTRAL, RULE, LIGHT = "#182535", "#586674", "#CBD4DC", "#F3F6F8"
BLUE, TEAL, COPPER = "#235A73", "#17665E", "#A64B34"
WHITE = "#FFFFFF"
WIDTH = 7.05
HEIGHTS = {
    "load-retest": 2.32,
    "retirement": 2.58,
    "budget-sweep": 2.47,
    "composition-replay": 2.79,
}
SMALL = 8.0
RC = {
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"],
    "font.size": SMALL,
    "text.color": INK,
    "axes.labelcolor": INK,
    "axes.edgecolor": NEUTRAL,
    "axes.linewidth": .62,
    "axes.axisbelow": True,
    "figure.facecolor": WHITE,
    "pdf.fonttype": 42,
    "svg.fonttype": "none",
    "svg.hashsalt": "tsc-scientific-s1-s4",
    "hatch.linewidth": .53,
    "legend.labelcolor": INK,
}


def tint(color, strength):
    return tuple(channel * strength + 1 - strength for channel in to_rgb(color))


def text(fig, x, y, label, *, color=INK, size=SMALL, bold=False, ha="left"):
    return fig.text(x, y, label, va="center", ha=ha, fontsize=size, color=color,
                    weight="bold" if bold else "normal")


def rule(fig, x0, x1, y, *, color=RULE):
    fig.add_artist(Line2D([x0, x1], [y, y], transform=fig.transFigure,
                          color=color, lw=.60))


def panel(fig, x, letter, title, subtitle=None, *, y=.939):
    text(fig, x, y, letter, size=10.8, bold=True)
    text(fig, x+.024, y, title, size=9.8, bold=True)
    if subtitle:
        text(fig, x+.024, y-.067, subtitle, color=NEUTRAL)


def axes(fig, bounds, *, grid=None, left=True, bottom=True):
    ax = fig.add_axes(bounds, facecolor="none")
    for name, spine in ax.spines.items():
        spine.set_visible((name == "left" and left) or (name == "bottom" and bottom))
    ax.tick_params(labelsize=SMALL, labelcolor=INK, color=NEUTRAL, length=2.25, pad=2.7)
    if grid:
        ax.grid(axis=grid, color=RULE, lw=.45)
    return ax


def keyline(fig, x, y, *, color, linestyle="-", marker=None, filled=True):
    fig.add_artist(Line2D([x, x+.025], [y, y], transform=fig.transFigure, color=color,
                          lw=1.32, ls=linestyle))
    if marker:
        fig.add_artist(Line2D([x+.0125], [y], transform=fig.transFigure, color=color,
                              marker=marker, ms=4.25, mew=.85, mfc=color if filled else WHITE))


def swatch(fig, x, y, style):
    fig.add_artist(Rectangle((x, y-.018), .020, .036, transform=fig.transFigure,
                             lw=.62, **style))


OUTCOMES = (
    ("ACK + read", {"fc": TEAL, "ec": TEAL}),
    ("Initial rejection", {"fc": tint(COPPER, .48), "ec": COPPER}),
    ("Later rejection", {"fc": WHITE, "ec": COPPER, "hatch": "////"}),
)


def stroke_bar(ax, y, counts, styles, *, height, normalizer=1):
    left = 0
    for count, style in zip(counts, styles, strict=True):
        if count:
            width = count / normalizer
            ax.barh(y, width, left=left, height=height, lw=.57, **style)
            left += width


def draw_calibration(fig, report):
    styles = [style for _, style in OUTCOMES]
    panel(fig, .014, "a", "Historical trace", "900 requests across 90 windows")
    panel(fig, .289, "b", "Credential retest", "432 requests across 36 windows")
    panel(fig, .655, "c", "Matched four-source retest", "ACK + read per block and group size")

    history = axes(fig, [.037, .663, .221, .081], left=False, bottom=False)
    history.set(xlim=(0, 1), ylim=(-.5, .5))
    history.set_axis_off()
    n_historical = sum(report["historical_counts"])
    stroke_bar(history, 0, report["historical_counts"], styles, height=.85,
               normalizer=n_historical)
    for i, ((label, style), count) in enumerate(zip(OUTCOMES, report["historical_counts"], strict=True)):
        y = .569 - .110 * i
        swatch(fig, .037, y, style)
        text(fig, .066, y, label)
        text(fig, .258, y, f"{count}", bold=True, ha="right")
    rule(fig, .037, .259, .281)
    text(fig, .037, .209, f"{sum(report['historical_counts'][1:])}/900 rejected on timestamps",
         color=COPPER)

    retest = axes(fig, [.312, .248, .306, .501], grid="x", left=False)
    retest.set(xlim=(0, 1), ylim=(2.50, -.52), xticks=(0, .5, 1), yticks=[])
    retest.xaxis.set_major_formatter(PercentFormatter(1, 0))
    retest.set_xlabel("Share of requests", labelpad=3.2)
    for row, (label, counts) in enumerate(zip(
        ("1 source", "4 sources · shared credential", "4 sources · distinct credentials"),
        report["retest_counts"], strict=True,
    )):
        row_total = sum(counts)
        retest.text(0, row-.29, label, va="center", fontsize=SMALL)
        retest.text(1, row-.29, f"{counts[0]}/{row_total}", va="center", ha="right",
                    color=TEAL, weight="bold")
        stroke_bar(retest, row+.09, counts, styles, height=.28, normalizer=row_total)
        if counts[1]:
            retest.text(counts[0]/row_total-.019, row+.09, str(counts[0]), va="center",
                        ha="right", color=WHITE, weight="bold")
            for offset, count in zip((counts[0], sum(counts[:2])), counts[1:], strict=True):
                retest.text((offset+count/2)/row_total, row+.09, str(count),
                            va="center", ha="center", weight="bold",
                            bbox={"facecolor": WHITE, "edgecolor": "none", "pad": .42})
    shared_rejections = sum(report["retest_counts"][1][1:])
    text(fig, .312, .078, f"{shared_rejections} shared-credential timestamp rejections", color=COPPER)

    matrix = axes(fig, [.755, .280, .205, .440], left=False, bottom=False)
    matrix.set(xlim=(0, 3), ylim=(4, 0), xticks=(.5, 1.5, 2.5), yticks=(.5, 1.5, 2.5, 3.5),
               xticklabels=("1", "4", "8"), yticklabels=("1", "2", "3", "4"))
    matrix.tick_params(axis="x", labeltop=True, labelbottom=False, top=False, bottom=False)
    matrix.tick_params(axis="both", length=0, pad=4)
    matrix.set_ylabel("Matched block", labelpad=6.2)
    text(fig, .857, .805, "Resource-group members", ha="center")
    for row, group_size, completed in report["cells"]:
        column = (1, 4, 8).index(group_size)
        matrix.add_patch(Rectangle((column+.035, row-.970), .93, .94,
                                   facecolor=LIGHT, edgecolor=RULE, lw=.56))
        matrix.hlines(row-.23, column+.12, column+.88, color=RULE, lw=1.6)
        matrix.hlines(row-.23, column+.12, column+.12+.76*completed/16,
                      color=BLUE, lw=1.6)
        matrix.text(column+.5, row-.58, f"{completed}/16", ha="center", va="center",
                    weight="bold")
    text(fig, .678, .207, "Shared credentials shown", color=BLUE, bold=True)
    text(fig, .678, .144, "Distinct credentials reached 16/16 per cell", color=TEAL)


def draw_withdrawal(fig, dataset):
    shelves = (
        ("opennhp", "OpenNHP", "Interval-censored", BLUE, (5.90, 6.155),
         (5.90, 5.95, 6.00, 6.05, 6.10, 6.15), "s", .941, .671),
        ("nftables", "nftables", "Left-censored", TEAL, (0, 151),
         (0, 30, 60, 90, 120, 150), "ms", .507, .216),
    )
    for i, (backend, title, censoring, color, limits, ticks, unit, header_y, bottom) in enumerate(shelves):
        rows = dataset[backend]["rows"]
        panel(fig, .018, "ac"[i], f"{title} probes", y=header_y)
        panel(fig, .528, "bd"[i], f"{title} empirical CDF bounds", y=header_y)
        text(fig, .462, header_y, f"{len(rows)} {censoring.lower()} pairs", color=NEUTRAL, ha="right")
        run = axes(fig, [.103, bottom, .358, .223], grid="x", left=False)
        run.set(xlim=limits, ylim=(5.5, .5), xticks=ticks, yticks=(1, 2, 3, 4, 5),
                ylabel="Matched pair")
        run.tick_params(axis="y", length=0, pad=5)
        run.yaxis.labelpad = 3.8
        for row, lo, hi in rows:
            if lo is None:
                run.annotate("", xy=(limits[0], row), xytext=(hi, row),
                             arrowprops=dict(arrowstyle="->", mutation_scale=8, linewidth=1.17,
                                             color=color, ls=(0, (3, 2)), shrinkA=0, shrinkB=0),
                             annotation_clip=False)
            else:
                run.hlines(row, lo, hi, color=color, lw=1.35)
                run.plot(lo, row, marker="o", mfc=WHITE, mec=color, mew=1.02, ms=4.05)
            run.plot(hi, row, marker="|", color=color, mew=1.38, ms=5.4)
            label = f"{hi:.3f}" if unit == "s" else f"{hi:.1f}"
            run.annotate(label, (hi, row), xytext=(5, 0), textcoords="offset points",
                         va="center", color=INK)

        cdf = axes(fig, [.613, bottom, .350, .223], grid="both")
        cdf.set(xlim=limits, ylim=(-.035, 1.06), xticks=ticks, yticks=(0, .5, 1),
                ylabel="Share of pairs")
        cdf.yaxis.set_major_formatter(PercentFormatter(1, 0))
        cdf.yaxis.labelpad = 2.8
        knots = sorted({*limits, *[a for _, lo, hi in rows for a in (lo, hi) if a is not None]})
        lower = [sum(hi <= t for _, _, hi in rows)/len(rows) for t in knots]
        upper = [sum(lo is None or lo <= t for _, lo, _ in rows)/len(rows) for t in knots]
        assert all(lo <= hi for lo, hi in zip(lower, upper, strict=True))
        cdf.fill_between(knots, lower, upper, step="post", facecolor=tint(color, .125),
                         edgecolor="none")
        cdf.step(knots, lower, where="post", color=color, lw=1.34)
        # The upper line uses right limits. An open endpoint at a last successful
        # probe constrains the event to occur strictly after that probe.
        cdf.step(knots, upper, where="post", color=color, lw=1.24, ls=(0, (3.3, 2)))
        for ax in (run, cdf):
            ax.set_xticklabels([f"{t:.2f}" if unit == "s" else str(t) for t in ticks])
            ax.set_xlabel(f"Time since submission ({unit})", labelpad=2.5)
    rule(fig, .019, .974, .541)
    handles = (
        Line2D([], [], label="Last success", marker="o", mfc=WHITE, mec=INK, ls="none", ms=4.4),
        Line2D([], [], label="First confirmed denial", marker="|", color=INK, ls="none", mew=1.3, ms=6.5),
        Line2D([], [], label="Left-censored", marker="<", color=INK, ls=(0, (3, 2)), ms=4.1, lw=1.0),
        Line2D([], [], label="Lower CDF", color=INK, lw=1.35),
        Line2D([], [], label="Upper CDF", color=INK, ls=(0, (3.3, 2)), lw=1.25),
    )
    fig.legend(handles=handles, ncol=5, loc="center", bbox_to_anchor=(.50, .053),
               frameon=False, fontsize=SMALL, handlelength=1.5, handletextpad=.43,
               columnspacing=1.3)


BUDGETS = (10, 50, 100, 200)
METHODS = (
    ("common_suffix", "Suffix", BLUE, "o", "-"),
    ("separable", "Separable", NEUTRAL, "s", (0, (5, 2.6))),
    ("highs", "HiGHS", COPPER, "^", (0, (1.25, 1.75))),
)


def draw_budgets(fig, summary):
    panel(fig, .016, "a", "Timely exact returns", "384 attempts per method and budget")
    panel(fig, .324, "b", "Tail beyond deadline", "Empirical p95 over all attempts")
    panel(fig, .603, "c", "Paired returned costs", "Suffix vs HiGHS · 384 pairs per budget")

    count_x = (.102, .183, .266)
    headings_y = .730
    row_y = (.635, .524, .413, .302)
    text(fig, .042, headings_y, "ms", color=NEUTRAL, ha="center")
    for (_, label, color, _, _), x in zip(METHODS, count_x, strict=True):
        text(fig, x, headings_y, label, color=color, bold=True, ha="center")
    rule(fig, .022, .301, .687)
    for budget, y in zip(BUDGETS, row_y, strict=True):
        text(fig, .042, y, str(budget), ha="center")
        for (key, _, color, _, _), x in zip(METHODS, count_x, strict=True):
            row = summary["by_budget_ms"][str(budget)][key]
            completed = row["exact_within"]
            text(fig, x, y, str(completed), bold=True, ha="center")
            rule(fig, x-.024, x+.024, y-.032)
            if completed:
                rule(fig, x-.024, x-.024+.048*completed/row["attempts"], y-.032, color=color)
    text(fig, .022, .203, "Marks span 0 to 384 attempts.", color=NEUTRAL)
    text(fig, .022, .143, "128 layouts × 3 repeats per budget", color=NEUTRAL)

    tail = axes(fig, [.390, .285, .181, .466], grid="y")
    tail.set(xlim=(-.16, 3.16), ylim=(.129, 128), xticks=range(4), xticklabels=BUDGETS,
             xlabel="Wall budget (ms)", ylabel="p95 return − budget (ms)")
    tail.set_yscale("log")
    tail.set_yticks((.2, 1, 10, 100), ("0.2", "1", "10", "100"))
    tail.minorticks_off()
    tail.xaxis.labelpad = 2.8
    tail.yaxis.labelpad = 3.1
    for key, label, color, marker, dash in METHODS:
        slack = [summary["by_budget_ms"][str(budget)][key]["p95_wall_ms"] - budget
                 for budget in BUDGETS]
        tail.plot(range(4), slack, label=label, color=color, marker=marker, ls=dash,
                  mfc=color if key == "common_suffix" else WHITE, mew=.89, ms=4.55, lw=1.27)
    fig.legend(*tail.get_legend_handles_labels(), ncol=3, frameon=False, loc="center",
               bbox_to_anchor=(.456, .076), fontsize=SMALL, handlelength=1.15,
               handletextpad=.30, columnspacing=.52)

    cost = axes(fig, [.665, .252, .233, .440], left=False, bottom=False)
    cost.set(xlim=(0, 384), ylim=(3.52, -.53), yticks=range(4), yticklabels=BUDGETS, xticks=[])
    cost.tick_params(axis="y", length=0, pad=7)
    headers = (
        (.694, "Suffix lower", BLUE),
        (.766, "Equal", NEUTRAL),
        (.849, "HiGHS lower", COPPER),
        (.954, "Both timely\n(all ties)", TEAL),
    )
    text(fig, .633, headings_y, "ms", color=NEUTRAL, ha="center")
    for x, label, color in headers:
        text(fig, x, headings_y, label, color=color, bold=True, ha="center")
    rule(fig, .616, .984, .688)
    fig.add_artist(Line2D([.906, .906], [.252, .785], transform=fig.transFigure, color=RULE, lw=.60))
    styles = (
        {"fc": BLUE, "ec": BLUE},
        {"fc": LIGHT, "ec": RULE},
        {"fc": tint(COPPER, .22), "ec": COPPER, "hatch": "////"},
    )
    for row, budget in enumerate(BUDGETS):
        values = summary["paired_return_costs"][str(budget)]["highs"]
        intervals = values["all_return_lower_equal_higher"]
        # Stack beneath a separate count row so thin segments still have legible counts.
        stroke_bar(cost, row+.24, intervals, styles, height=.20)
        y = fig.transFigure.inverted().transform(cost.transData.transform((0, row-.12)))[1]
        for (x, _, color), count in zip(headers, [*intervals, values["both_within_lower_equal_higher"][1]],
                                        strict=True):
            text(fig, x, y, str(count), color=color, bold=True, ha="center")
    text(fig, .616, .175, "Bars include all returns, including late routes.", color=NEUTRAL)


ARMS = (
    ("local-union", "Local greedy", NEUTRAL, "s", (0, (5, 2.3))),
    ("two-call-union", "Two-call", TEAL, "o", (0, (1.2, 1.65))),
    ("contingent-union", "Contingent", BLUE, "D", "-"),
)


def values_from_frequency(frequencies):
    return [value for value, count in sorted(frequencies) for _ in range(count)]


def p95(values):
    return values[ceil(.95 * len(values))-1]


def draw_composition(fig, data):
    panel(fig, .015, "a", "Exposure distribution", "1,152 attempts per policy")
    panel(fig, .343, "b", "Paired exposure change", "1,112 jointly completed trajectories")
    panel(fig, .680, "c", "Search work", "Expanded outcome edges per decision")

    exposure = axes(fig, [.088, .432, .225, .369], grid="y")
    exposure.set(xlim=(0, 50), ylim=(-.02, 1.04), xticks=(0, 10, 20, 30, 40, 50),
                 yticks=(0, .25, .5, .75, 1), xlabel="Added endpoint–time cells",
                 ylabel="Share with cost > x")
    exposure.yaxis.set_major_formatter(PercentFormatter(1, 0))
    exposure.xaxis.labelpad = 3
    exposure.yaxis.labelpad = 3.4
    exposure.axhline(.05, color=NEUTRAL, lw=.65, ls=(0, (2, 2)))
    for row, (key, label, color, _, dash) in enumerate(ARMS):
        frequency = sorted(data["exposure_frequency"][key])
        values = values_from_frequency(frequency)
        remaining = len(values)
        xs, ys = [0], [1]
        for value, count in frequency:
            remaining -= count
            xs.append(value)
            ys.append(remaining/len(values))
        exposure.step([*xs, 50], [*ys, 0], where="post", color=color, ls=dash,
                      lw=1.6 if key == "contingent-union" else 1.36, zorder=3+row)
        y = .221-.058*row
        keyline(fig, .032, y, color=color, linestyle=dash)
        text(fig, .067, y, label)
        text(fig, .244, y, f"{mean(values):.3f}", ha="right", bold=True)
        text(fig, .315, y, f"{p95(values)}", ha="right", bold=True)
    text(fig, .244, .281, "Mean", color=NEUTRAL, ha="right")
    text(fig, .315, .281, "p95", color=NEUTRAL, ha="right")
    rule(fig, .032, .316, .253)
    text(fig, .032, .043, "Includes 40 common noncompletions", color=NEUTRAL)

    delta = axes(fig, [.421, .432, .226, .369], grid="y")
    delta.set(xlim=(-13.1, 10.0), ylim=(0, 2600), xticks=(-12, -8, -4, 0, 4, 8),
              xlabel="Contingent − two-call (cells)", ylabel="Trajectories")
    delta.set_yscale("symlog", linthresh=1)
    delta.set_yticks((0, 1, 10, 100, 1000), ("0", "1", "10", "100", "1,000"))
    delta.xaxis.labelpad = 3
    delta.yaxis.labelpad = 3.2
    delta.axvline(0, color=NEUTRAL, lw=.69, ls=(0, (2, 2)), zorder=2)
    for value, count in data["paired_frequency"]:
        color = TEAL if value < 0 else COPPER if value > 0 else NEUTRAL
        delta.bar(value, count, width=.76, color=color if value <= 0 else tint(color, .20),
                  edgecolor=color, hatch="////" if value > 0 else None, lw=.67, zorder=3)
    parts = (
        (.379, "Lower", TEAL),
        (.511, "Equal", NEUTRAL),
        (.644, "Higher", COPPER),
    )
    for (x, label, color), count in zip(parts, data["lower_tie_higher"], strict=True):
        text(fig, x, .276, label, color=color, ha="center")
        text(fig, x, .216, f"{count:,}", size=9.7, color=color, ha="center", bold=True)
    rule(fig, .363, .662, .178)
    frequency = data["paired_frequency"]
    average = sum(value*count for value, count in frequency) / sum(count for _, count in frequency)
    text(fig, .363, .116, f"Paired mean {average:+.3f} cells · median 0".replace("-", "−"),
         color=NEUTRAL)

    work = axes(fig, [.712, .432, .251, .369], grid="x", left=False)
    work.set_xscale("symlog", linthresh=1, linscale=.71)
    work.set(xlim=(-.12, 1120), ylim=(2.48, -.51), yticks=[],
             xticks=(0, 1, 10, 100, 1000), xlabel="Edges per decision")
    work.set_xticklabels(("0", "1", "10", "100", "1,000"))
    work.xaxis.labelpad = 3
    work.axvline(1000, color=NEUTRAL, lw=.81, ls=(0, (2.3, 2.3)), zorder=1)
    means = {}
    for row, (key, label, color, marker, _) in enumerate(ARMS):
        values = values_from_frequency(data["expanded_edge_frequency"][key])
        lo, hi, av = median(values), p95(values), mean(values)
        means[key] = av
        work.hlines(row+.13, lo, hi, color=color, lw=1.56, zorder=3)
        work.vlines((lo, hi), row+.04, row+.22, color=color, lw=.91, zorder=3)
        work.plot(av, row+.13, marker=marker, mfc=color if row == 2 else WHITE, mec=color,
                  mew=1.08, ms=4.70, ls="none", clip_on=False, zorder=4)
        work.text(0, row-.25, f"{label} · n = {len(values):,}", transform=work.get_yaxis_transform(),
                  ha="left", va="center")
        work.text(.969, row-.25, f"{av:.2f}" if av else "0", transform=work.get_yaxis_transform(),
                  ha="right", va="center", color=color, weight="bold")
    text(fig, .704, .281, "Mean marker · median–p95 range", color=NEUTRAL)
    rule(fig, .704, .968, .253)
    text(fig, .704, .204, "No decision hit the 1,000-edge cap", color=NEUTRAL)
    ratio = means["contingent-union"]/means["two-call-union"]
    text(fig, .704, .141, f"{ratio:.1f}× mean work vs two-call", color=BLUE, bold=True)


DRAWERS = {
    "load-retest": draw_calibration,
    "retirement": draw_withdrawal,
    "budget-sweep": draw_budgets,
    "composition-replay": draw_composition,
}


def check_inputs(data):
    admission = data["load-retest"]
    assert sum(admission["historical_counts"]) == 900
    assert [sum(counts) for counts in admission["retest_counts"]] == [48, 192, 192]
    expected_cells = {(block, members) for block in range(1, 5) for members in (1, 4, 8)}
    cells = admission["cells"]
    assert len(cells) == len(expected_cells)
    assert {(block, members) for block, members, _ in cells} == expected_cells
    assert sum(count for _, _, count in cells) == admission["retest_counts"][1][0]

    retirement = data["retirement"]
    assert len(retirement["opennhp"]["rows"]) == len(retirement["nftables"]["rows"]) == 5
    assert all(5.90 <= lo < hi <= 6.155 for _, lo, hi in retirement["opennhp"]["rows"])
    assert all(lo is None and 0 <= hi <= 151 for _, lo, hi in retirement["nftables"]["rows"])

    budgets = data["budget-sweep"]
    assert all(row["attempts"] == 384 and row["p95_wall_ms"] > int(budget)
               for budget, rows in budgets["by_budget_ms"].items() for row in rows.values())
    for result in budgets["paired_return_costs"].values():
        assert sum(result["highs"]["all_return_lower_equal_higher"]) == 384
        assert result["highs"]["both_within_lower_equal_higher"][::2] == [0, 0]

    replay = data["composition-replay"]
    for frequency in replay["exposure_frequency"].values():
        assert all(0 < value <= 50 for value, _ in frequency)
        assert sum(count for _, count in frequency) == 1152
    pairs = dict(replay["paired_frequency"])
    assert sum(pairs.values()) == 1112
    assert [sum(n for v, n in pairs.items() if v < 0), pairs[0],
            sum(n for v, n in pairs.items() if v > 0)] == replay["lower_tie_higher"]
    assert all(0 <= v < 1000 for freq in replay["expanded_edge_frequency"].values() for v, _ in freq)


def check_extent(fig):
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    canvas = fig.get_window_extent(renderer)
    for artist in fig.findobj(Text):
        if not artist.get_visible() or not artist.get_text():
            continue
        box = artist.get_window_extent(renderer)
        if min(box.x0, box.y0, canvas.x1-box.x1, canvas.y1-box.y1) < -1:
            raise ValueError(f"Text beyond canvas: {artist.get_text()!r} ({box.bounds})")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--input", type=Path, default=Path(__file__).with_name("data.json"))
    cli.add_argument("--output", type=Path, required=True)
    args = cli.parse_args()
    data = json.loads(args.input.read_bytes())
    check_inputs(data)
    args.output.mkdir(exist_ok=True, parents=True)
    for name, drawer in DRAWERS.items():
        with plt.rc_context(RC):
            fig = plt.figure(figsize=(WIDTH, HEIGHTS[name]), dpi=120)
            drawer(fig, data[name])
            check_extent(fig)
            fig.savefig(args.output/f"{name}.pdf", metadata={"CreationDate": None, "ModDate": None})
            fig.savefig(args.output/f"{name}.svg", metadata={"Date": None})
            fig.savefig(args.output/f"{name}.png", dpi=215)
            plt.close(fig)


if __name__ == "__main__":
    main()
