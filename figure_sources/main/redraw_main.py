"""Draw the four result figures from the frozen OpenNHP plot inputs."""
from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle
from matplotlib.ticker import FuncFormatter


PALETTE = {
    "ink": "#182535", "neutral": "#586674", "rule": "#CBD4DC",
    "light": "#F3F6F8", "blue": "#235A73", "teal": "#17665E",
    "copper": "#A64B34", "plum": "#61557F", "white": "#FFFFFF",
}
SIZES = {"catalog-cost": 2.42, "native-binding": 2.61, "p2-workflows": 2.48, "anytime": 2.52}
WIDTH = 7.05
STYLE = {
    "font.family": "sans-serif", "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"],
    "font.size": 8.2, "axes.linewidth": .60, "axes.labelcolor": PALETTE["ink"],
    "hatch.linewidth": .55, "pdf.fonttype": 42, "svg.fonttype": "none",
    "svg.hashsalt": "tsc-main-result-figures-20261205", "figure.facecolor": "white",
}
POLICIES = (
    ("singleton_objects", "Per-scope singleton", "neutral", "s"),
    ("groups_of_eight", "Eight-member group", "copper", "^"),
    ("singleton_shared", "Shared-set singleton", "blue", "D"),
)
ARMS = (
    ("gated_static", "Gated + fixed", "neutral", "s"),
    ("gated", "Gated + lease-aware", "blue", "D"),
    ("bundle", "Direct + lease-aware", "plum", "^"),
)
SOLVERS = (
    ("common_suffix", "Common-suffix", "blue", "o"),
    ("separable", "Separable", "neutral", "s"),
)
FONT_SUB = 8.0
FONT_VALUE = 8.4


def fig_text(fig, x, y, value, *, size=8.35, role="ink", weight="normal", ha="left"):
    return fig.text(x, y, value, fontsize=size, color=PALETTE[role], fontweight=weight,
                    ha=ha, va="center")


def figure_rule(fig, x0, x1, y):
    fig.add_artist(Line2D((x0, x1), (y, y), transform=fig.transFigure, lw=.64,
                          color=PALETTE["rule"]))


def panel(fig, left, right, letter, title, subtitle):
    fig_text(fig, left, .952, letter, size=11, role="blue", weight="bold")
    fig_text(fig, left+.025, .952, title, size=10.15, weight="bold")
    fig_text(fig, left, .875, subtitle, size=FONT_SUB, role="neutral")
    figure_rule(fig, left, right, .827)


def text_at(ax, x, y, value, *, size=8.35, role="ink", weight="normal", ha="left", **kwargs):
    return ax.text(x, y, value, fontsize=size, color=PALETTE[role], fontweight=weight,
                   ha=ha, va="center", **kwargs)


def axes(fig, rect, **kwargs):
    ax = fig.add_axes(rect, **kwargs)
    for name, spine in ax.spines.items():
        spine.set_visible(name == "bottom")
        spine.set_color(PALETTE["neutral"])
        spine.set_linewidth(.52)
    ax.tick_params(length=2.6, width=.54, pad=2.0, labelsize=8.0, colors=PALETTE["ink"])
    ax.tick_params(axis="y", length=0)
    ax.tick_params(which="minor", length=0)
    ax.grid(axis="x", color=PALETTE["rule"], lw=.48)
    ax.set_axisbelow(True)
    return ax


def bare_axes(fig, rect, **kwargs):
    ax = fig.add_axes(rect, **kwargs)
    ax.set_axis_off()
    return ax


def marker_options(role, marker, size=4.75):
    return {
        "marker": marker, "markersize": size, "color": PALETTE[role],
        "markeredgecolor": PALETTE[role], "markeredgewidth": .82,
        "markerfacecolor": "white" if role == "neutral" else PALETTE[role],
        "linestyle": "None",
    }


def value_mark(ax, x, y, role, marker, *, size=4.75):
    ax.plot(x, y, **marker_options(role, marker, size), zorder=4)


def observed_span(ax, x, y, lower, upper, role, marker):
    ax.hlines(y, lower, upper, color=PALETTE[role], lw=.91, zorder=3)
    ax.vlines((lower, upper), y-.15, y+.15, color=PALETTE[role], lw=.77, zorder=3)
    value_mark(ax, x, y, role, marker)


def point_legend(fig, methods, y, *, x=.5, spacing=1.4):
    handles = [Line2D([], [], label=label, **marker_options(role, marker))
               for _, label, role, marker in methods]
    fig.legend(handles=handles, ncols=len(handles), loc="center", bbox_to_anchor=(x, y),
               fontsize=8.2, frameon=False, handlelength=.96, handletextpad=.43,
               columnspacing=spacing)


def catalog_figure(fig, data, traces):
    matrix = {(row["representation"], row["catalog_size"]): row for row in data["rows"]}
    trace_matrix = {(row["representation"], row["catalog_size"]): row for row in traces}
    sizes = sorted({row["catalog_size"] for row in data["rows"]})
    assert (sizes, len(matrix), data["traces"], data["jobs"]) == ([128, 1024, 4096], 9, 90, 3600)
    assert trace_matrix.keys() == matrix.keys()
    panel(fig, .026, .317, "a", "Installed allow rules", "Catalog endpoints at left")
    panel(fig, .346, .619, "b", "Atomic installation", "Median and range · 10 installs")
    panel(fig, .648, .975, "c", "Grant response at 250 jobs/s", "Median and range of 5 trace p95s")
    body_top, body_height = .785, .534
    row_limits = (-1.35, 8.73)
    a = axes(fig, (.098, body_top-body_height, .213, body_height), xscale="log",
             xlim=(.69, 18000), ylim=row_limits, xticks=(1, 10, 100, 1000, 10000), yticks=())
    b = axes(fig, (.347, body_top-body_height, .262, body_height), xscale="log",
             xlim=(.65, 720), ylim=row_limits, xticks=(1, 10, 100), yticks=())
    c = axes(fig, (.649, body_top-body_height, .236, body_height),
             xlim=(0, 477), ylim=row_limits, xticks=(0, 100, 200, 300, 400), yticks=())
    a.xaxis.set_major_formatter(FuncFormatter(lambda n, _: f"{n:,.0f}"))
    b.xaxis.set_major_formatter(FuncFormatter(lambda n, _: f"{n:,.0f}"))
    for ax in (a, b, c):
        ax.axhspan(-1.35, 2.0, facecolor=PALETTE["light"], edgecolor="none", zorder=0)
        ax.axhline(5.42, color=PALETTE["rule"], lw=.61, zorder=1)
        ax.axhline(2.00, color=PALETTE["rule"], lw=.61, zorder=1)
    c.axvline(15, color=PALETTE["copper"], ls=(0, (2.2, 2)), lw=.85, zorder=2)
    a.set_xlabel("Rules (log scale)", labelpad=3, fontsize=8.15)
    b.set_xlabel("Installation time (ms, log scale)", labelpad=3, fontsize=8.15)
    c.set_xlabel("Response time incl. queueing (ms)", labelpad=3, fontsize=8.15)
    count_ax = bare_axes(fig, (.896, body_top-body_height, .078, body_height),
                         xlim=(0, 1), ylim=row_limits)
    count_ax.axhspan(-1.35, 2.0, facecolor=PALETTE["light"], edgecolor="none")
    count_ax.hlines((2.0, 5.42), 0, 1, color=PALETTE["rule"], lw=.61)
    fig_text(fig, .935, .795, "≤15 ms", role="copper", weight="bold", size=7.9, ha="center")
    for catalog_size, base in zip(sizes, (8.0, 4.58, 1.16), strict=True):
        a.text(-.335, base-1, f"{catalog_size:,}", transform=a.get_yaxis_transform(),
               fontsize=8.3, weight="bold", color=PALETTE["ink"], va="center")
        largest = catalog_size == sizes[-1]
        for offset, (key, _, role, marker) in enumerate(POLICIES):
            y = base-offset
            record = matrix[key, catalog_size]
            extra = trace_matrix[key, catalog_size]
            install = record["install_ms"]
            tail = record["rates"]["250"]["p95_per_trace_ms"]
            assert (install["n"], tail["n"]) == (10, 5)
            assert extra["lo"] <= tail["p50"] <= extra["hi"]
            rules = record["allow_rules"]
            value_mark(a, rules, y, role, marker)
            text_at(a, rules*1.46, y, f"{rules:,}", size=8.0, weight="bold" if largest else "normal")
            observed_span(b, install["p50"], y, install["min"], install["max"], role, marker)
            observed_span(c, tail["p50"], y, extra["lo"], extra["hi"], role, marker)
            text_at(count_ax, .5, y, f"{extra['within_15_ms']}/200", ha="center",
                    size=7.85, weight="bold" if largest else "normal")
            if largest:
                text_at(b, install["max"]*1.16, y, f"{install['p50']:.2f}", size=8.0, weight="bold")
                text_at(c, extra["hi"]+12, y, f"{tail['p50']:.0f}", size=8.0, weight="bold")
    figure_rule(fig, .026, .975, .106)
    point_legend(fig, POLICIES, .051, x=.352)
    fig.add_artist(Line2D([.688, .714], [.051, .051], transform=fig.transFigure,
                          color=PALETTE["copper"], lw=.88, ls=(0, (2.2, 2))))
    fig_text(fig, .725, .051, "15 ms response reference", size=8.15)


def direction_counts(aggregate, rows):
    assert len(rows) == aggregate["tickets"]
    assert sum(row[0] for row in rows) == aggregate["coverage_by_relative_alignment_bound_ms"]["500"]
    for i, (arm, *_) in enumerate(ARMS, start=1):
        assert sum(row[i] for row in rows) == aggregate["arm_summary"][arm]["added_total"]
    signs = Counter((lease > fixed) - (lease < fixed) for _, fixed, lease, _ in rows)
    return tuple(signs[k] for k in (-1, 0, 1))


def native_figure(fig, data, tickets):
    cohorts = data["cohorts"]
    labels = (("kubernetes16", "Kubernetes"), ("istio48", "Istio"))
    assert (data["primary_alignment_ms"], data["resamples"]) == (500, 50_000)
    panel(fig, .026, .524, "a", "Native routing outcomes", "Added positions and median task time · 500 ms alignment")
    panel(fig, .553, .975, "b", "Paired exposure contrasts", "Mean and 95% percentile interval")
    a = bare_axes(fig, (.026, .198, .498, .598), xlim=(0, 1), ylim=(0, 1))
    a.add_patch(Rectangle((0, .31), 1, .402, fc=PALETTE["light"], ec="none"))
    a.hlines((.713, .310, .09), 0, 1, color=PALETTE["rule"], lw=.62)
    col_centers = (.488, .797)
    row_centers = (.610, .410, .200)
    for x, (cohort, label) in zip(col_centers, labels, strict=True):
        d = cohorts[cohort]
        denom = d["coverage_by_relative_alignment_bound_ms"]["500"]
        assert denom == 60*d["tickets"]
        text_at(a, x, .940, label, ha="center", size=8.8, weight="bold")
        text_at(a, x, .810, f"{d['tickets']} tickets\n{denom:,} matched",
                ha="center", size=FONT_SUB, role="neutral", linespacing=1.04)
        arms = d["arm_summary"]
        for y, (arm, *_) in zip(row_centers, ARMS, strict=True):
            assert arms[arm]["completed"] == d["tickets"]
            n = arms[arm]["added_total"]
            text_at(a, x, y+.047, f"{n}  ({n/denom:.1%})", ha="center", size=8.7, weight="bold")
            text_at(a, x, y-.043, f"{arms[arm]['p50_s']:.3f} s", ha="center", size=7.9, role="neutral")
        fixed, planned = (arms[k]["added_total"] for k in ("gated_static", "gated"))
        text_at(a, x, .018, f"{(fixed-planned)/fixed:.1%} fewer", ha="center",
                size=8.35, weight="bold", role="blue")
        counts = direction_counts(d, tickets[cohort])
        assert counts == {"kubernetes16": (8, 5, 3), "istio48": (20, 21, 7)}[cohort]
        x_fraction = .026+.498*x
        fig_text(fig, x_fraction, .122, " / ".join(map(str, counts)), ha="center", weight="bold")
    for y, (_, label, role, marker) in zip(row_centers, ARMS, strict=True):
        value_mark(a, .028, y, role, marker, size=5.0)
        text_at(a, .057, y, label, size=8.15, weight="bold" if role == "blue" else "normal")
    text_at(a, .026, .018, "Same-gate change", size=7.9, role="neutral")
    fig_text(fig, .040, .122, "Fewer / same / more tickets", size=7.9, role="neutral")
    figure_rule(fig, .026, .524, .078)
    fig_text(fig, .028, .035, "Every arm completed every task.", size=7.95)
    forest = axes(fig, (.694, .216, .279, .576), xlim=(-4.45, 4.45), ylim=(.1, 5.12),
                  xticks=(-4, -2, 0, 2, 4), yticks=())
    forest.axhspan(2.64, 5.08, fc=PALETTE["light"], ec="none", zorder=0)
    forest.axhline(2.63, color=PALETTE["rule"], lw=.62)
    forest.axvline(0, color=PALETTE["neutral"], lw=.81, ls=(0, (2.4, 2.1)), zorder=2)
    forest.set_xlabel("Added positions per ticket", fontsize=8.25, labelpad=3.4)
    for label, level in (("Lease-aware − fixed (same gate)", 4.81),
                         ("Direct bundle − gated lease-aware", 2.30)):
        forest.text(-.497, level, label, transform=forest.get_yaxis_transform(),
                    fontsize=8.4, weight="bold", va="center", color=PALETTE["ink"],
                    bbox={"fc": "white", "ec": "none", "pad": 1.05})
    for y, (cohort, label), contrast, role, marker in (
        (4.00, labels[0], "gated_minus_fixed", "blue", "D"),
        (3.25, labels[1], "gated_minus_fixed", "blue", "D"),
        (1.50, labels[0], "direct_minus_gated", "plum", "^"),
        (.75, labels[1], "direct_minus_gated", "plum", "^"),
    ):
        q = cohorts[cohort][contrast]
        x = q["mean_added_delta"]
        lower, upper = q["added_mean_ticket_pooled_bootstrap95"]
        observed_span(forest, x, y, lower, upper, role, marker)
        forest.text(-.489, y, label, transform=forest.get_yaxis_transform(), fontsize=8.0,
                    color=PALETTE["neutral"], va="center")
    figure_rule(fig, .553, .975, .078)
    fig_text(fig, .556, .035, "50,000 paired ticket resamples per cohort", size=8.0)


def retirement_symbols(fig, x, y):
    handles = [
        Line2D([], [], label="Connected", **marker_options("copper", "o")),
        Patch(facecolor=PALETTE["teal"], edgecolor=PALETTE["teal"], label="Linked denial"),
        Patch(facecolor="white", edgecolor=PALETTE["neutral"], hatch="///", label="Unmatched"),
    ]
    fig.legend(handles=handles, ncols=3, loc="center", bbox_to_anchor=(x, y),
               fontsize=8.0, frameon=False, handlelength=1.1, handletextpad=.42,
               columnspacing=1.0)


def lifecycle_figure(fig, data):
    application = {(r["backend"], r["family"]): r["receipts"] for r in data["application"]}
    observations = {(r["backend"], r["slot_ms"]): r for r in data["network"]}
    slots = data["nominal_slots_ms"]
    backends = data["backends"]
    families = data["families"]
    panel(fig, .026, .435, "a", "Application outcomes", "Same counts in OpenNHP and nftables")
    panel(fig, .465, .975, "b", "Reachability after cancellation", "Fresh TCP at scheduled slots · connected / matched")
    a = bare_axes(fig, (.026, .185, .409, .611), xlim=(0, 1), ylim=(0, 1))
    centers = (.435, .662, .883)
    for x, header in zip(centers, ("Timely\nretained", "Canceled\ndenied", "Verified\nappends"), strict=True):
        text_at(a, x, .887, header, size=8.1, ha="center", weight="bold", linespacing=1.03)
    text_at(a, .015, .887, "Workflow", size=8.1, weight="bold")
    a.hlines((.762, .15), 0, 1, color=PALETTE["rule"], lw=.66)
    for i, (family, label) in enumerate(families):
        y = .685-.153*i
        identifier, _ = backends[0]
        values = application[identifier, family]
        assert all(application[backend, family] == values for backend, _ in backends)
        if i % 2 == 0:
            a.add_patch(Rectangle((0, y-.076), 1, .152, facecolor=PALETTE["light"], edgecolor="none"))
        text_at(a, .015, y, label, size=8.2)
        for x, (n, d) in zip(centers, values, strict=True):
            text_at(a, x, y, f"{n}/{d}", size=8.7, weight="bold", ha="center")
    totals = [tuple(sum(scores[i][j] for scores in application.values()) for j in range(2))
              for i in range(3)]
    assert totals == [(64, 64), (64, 64), (32, 32)]
    text_at(a, .015, .066, "Both backends", weight="bold", size=7.95)
    for x, (n, d) in zip(centers, totals, strict=True):
        text_at(a, x, .066, f"{n}/{d}", size=8.5, weight="bold", ha="center", role="teal")
    figure_rule(fig, .026, .435, .129)
    fig_text(fig, .028, .078, "64 workflow windows across both backends", size=8.0, role="neutral")

    b = bare_axes(fig, (.465, .221, .510, .570), xlim=(0, 1), ylim=(0, 1))
    columns = (.215, .489, .763)
    text_at(b, .319, .940, "Earlier", size=8.0, weight="bold", ha="center")
    text_at(b, .745, .940, "Later", size=8.0, weight="bold", ha="center")
    b.hlines(.861, .215, .424, color=PALETTE["rule"], lw=.7)
    b.hlines(.861, .489, .972, color=PALETTE["rule"], lw=.7)
    b.vlines(.456, .02, .985, color=PALETTE["rule"], lw=.62)
    for x, slot in zip(columns, slots, strict=True):
        text_at(b, x+.1045, .771, f"{slot/1000:.2f} s", size=8.75, weight="bold", ha="center")
    width = .209
    for y, (backend, name) in zip((.507, .210), backends, strict=True):
        text_at(b, .008, y+.016, name, size=8.55, weight="bold")
        for x, slot in zip(columns, slots, strict=True):
            status = observations[backend, slot]
            connected, denied, unmatched = (status[key] for key in ("connected", "linked_denial", "unmatched"))
            assert connected + denied + unmatched == 40
            text_at(b, x+width/2, y+.062, f"{connected}/{connected+denied}",
                    size=9.3, weight="bold", ha="center", role="copper" if connected else "ink")
            edge = x
            for n, role, hatch in ((connected, "copper", None), (denied, "teal", None), (unmatched, "neutral", "///")):
                if n:
                    span = width*n/40
                    b.add_patch(Rectangle((edge, y-.080), span, .088,
                                          fc=PALETTE[role] if role == "teal" else "white",
                                          ec=PALETTE[role], lw=.68, hatch=hatch))
                    if role == "copper":
                        value_mark(b, edge+span/2, y-.036, role, "o", size=3.45)
                    edge += span
            if unmatched:
                text_at(b, x+width/2, y-.142, f"{unmatched} unmatched", size=7.85, ha="center", role="neutral")
    assert sum(data["late_matched_pairs"].values()) == 44
    fig_text(fig, .467, .178, "Omission connected in each match · 40 planned per cell", size=7.95)
    figure_rule(fig, .465, .975, .129)
    retirement_symbols(fig, .720, .077)


def anytime_figure(fig, data):
    stats = {(r["budget_ms"], r["method"]): r for r in data["budget_stats"]}
    budgets = sorted({r["budget_ms"] for r in data["budget_stats"]})
    matrix = data["scale_counts_25ms"]
    assert len(stats) == 6 and all(r["attempts"] == 576 for r in stats.values())
    panel(fig, .026, .300, "a", "Exact on time", "Verified offline · 576 attempts per bar")
    panel(fig, .328, .607, "b", "Certified gap width", "Endpoint–time cells · all attempts")
    panel(fig, .635, .975, "c", "Scale at 25 ms", "On-time exact · 48 attempts per method and cell")
    a = axes(fig, (.090, .256, .203, .489), xlim=(0, 576), ylim=(.47, 3.49),
             xticks=(0, 288, 576), yticks=(3, 2, 1),
             yticklabels=[f"{budget} ms" for budget in budgets])
    b = axes(fig, (.331, .256, .193, .489), xlim=(-1.15, 22), ylim=(.47, 3.49),
             xticks=(0, 5, 10, 15, 20), yticks=())
    p95 = bare_axes(fig, (.540, .256, .067, .489), xlim=(0, 1), ylim=(.47, 3.49))
    p95.axvline(.00, color=PALETTE["rule"], lw=.60)
    fig_text(fig, .333, .782, "Median", weight="bold", size=8.05)
    fig_text(fig, .574, .782, "Emp. p95", weight="bold", size=8.05, ha="center")
    a.set_xlabel("Exact checkpoints", fontsize=8.15, labelpad=3.7)
    b.set_xlabel("Median gap (cells)", fontsize=8.15, labelpad=3.7)
    for ax in (a, b, p95):
        ax.axhspan(1.55, 2.45, color=PALETTE["light"], ec="none", zorder=0)
    for center, budget in zip((3, 2, 1), budgets, strict=True):
        for offset, (method, _, role, marker) in zip((.162, -.162), SOLVERS, strict=True):
            row = stats[budget, method]
            n, median, upper = row["exact_within"], row["median_gap"], row["p95_gap"]
            y = center+offset
            outline = role == "neutral"
            a.barh(y, n, height=.196, color="white" if outline else PALETTE[role],
                   edgecolor=PALETTE[role], lw=.66, hatch="///" if outline else None, zorder=3)
            text_at(a, n+16, y, str(n), size=8.2, weight="bold")
            value_mark(b, median, y, role, marker)
            text_at(b, median+1.27, y, f"{median:g}", size=8.2, weight="bold")
            text_at(p95, .55, y, str(upper), size=8.2, ha="center", role=role,
                    weight="bold" if role == "blue" else "normal")

    c = bare_axes(fig, (.635, .194, .340, .604), xlim=(0, 4), ylim=(4.28, -.82))
    text_at(c, .07, -.475, "Stages", size=8.1, weight="bold")
    for x, stages in zip((1.43, 2.42, 3.41), data["stages"], strict=True):
        text_at(c, x, -.475, str(stages), size=8.4, weight="bold", ha="center")
    for y in range(5):
        c.hlines(y-.10, .04, 3.90, color=PALETTE["rule"], lw=.60)
    c.add_patch(Rectangle((.04, -.10), .77, 4.0, fc=PALETTE["light"], ec="none", zorder=0))
    c.vlines(.81, -.1, 3.9, color=PALETTE["rule"], lw=.60)
    attempts = data["attempts_per_cell_and_method"]
    assert attempts == 48
    for row_i, (row, candidates) in enumerate(zip(matrix, data["candidates_per_stage"], strict=True)):
        text_at(c, .425, row_i+.335, str(candidates), ha="center", weight="bold")
        for x, (common, separable) in zip((1.43, 2.42, 3.41), row, strict=True):
            assert 0 <= separable <= common <= attempts
            if common != separable:
                c.add_patch(Rectangle((x-.456, row_i-.10), .912, 1.0, fc=PALETTE["light"], ec="none", zorder=-.5))
            text_at(c, x, row_i+.255, f"{common} / {separable}", ha="center",
                    weight="bold" if common != separable else "normal", size=8.65)
            for n, role, offset in ((common, "blue", .570), (separable, "neutral", .690)):
                c.hlines(row_i+offset, x-.324, x+.324, color=PALETTE["rule"], lw=.49, zorder=2)
                if n:
                    c.hlines(row_i+offset, x-.324, x-.324+.648*n/attempts, color=PALETTE[role],
                             lw=1.38, linestyles="-" if role == "blue" else (0, (2.0, 1.2)), zorder=3)
    for i, (method, *_) in enumerate(SOLVERS):
        assert sum(cell[i] for row in matrix for cell in row) == stats[25, method]["exact_within"]
    fig_text(fig, .637, .171, "Rows show candidates per stage", size=7.9, role="neutral")
    figure_rule(fig, .026, .975, .115)
    handles = [
        Patch(fc=PALETTE["blue"], ec=PALETTE["blue"], label="Common-suffix"),
        Patch(fc="white", ec=PALETTE["neutral"], hatch="///", label="Separable"),
    ]
    fig.legend(handles=handles, ncols=2, loc="center", bbox_to_anchor=(.28, .056),
               fontsize=8.25, frameon=False, handlelength=1.31, handletextpad=.47, columnspacing=1.16)
    fig_text(fig, .975, .056, "Scale counts shown as common-suffix / separable", ha="right", size=8.0)


BUILDERS = {
    "catalog-cost": catalog_figure, "native-binding": native_figure,
    "p2-workflows": lifecycle_figure, "anytime": anytime_figure,
}


def main():
    p = ArgumentParser(description=__doc__)
    work = Path(__file__).parent
    p.add_argument("--data", type=Path, default=work/"mainplots-data.json")
    p.add_argument("--tickets", type=Path, default=work/"native-ticket-pairs.json")
    p.add_argument("--catalog-traces", type=Path, default=work/"catalog-trace-extrema.json")
    p.add_argument("--output", type=Path, default=Path("output"))
    p.add_argument("--figure", choices=BUILDERS, action="append")
    args = p.parse_args()
    data = json.loads(args.data.read_bytes())
    assert data["schema_version"] == 1
    args.output.mkdir(parents=True, exist_ok=True)
    with plt.rc_context(STYLE):
        for name in args.figure or BUILDERS:
            fig = plt.figure(figsize=(WIDTH, SIZES[name]))
            extra = []
            if name == "native-binding":
                extra.append(json.loads(args.tickets.read_bytes())["cohorts"])
            if name == "catalog-cost":
                extra.append(json.loads(args.catalog_traces.read_bytes())["rows"])
            BUILDERS[name](fig, data[name], *extra)
            out = args.output/name
            fig.savefig(out.with_suffix(".pdf"), metadata={"CreationDate": None, "ModDate": None})
            fig.savefig(out.with_suffix(".svg"), metadata={"Date": None})
            fig.savefig(out.with_suffix(".png"), dpi=190)
            plt.close(fig)


if __name__ == "__main__":
    main()
