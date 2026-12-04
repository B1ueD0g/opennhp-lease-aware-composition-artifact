"""Render four TSC main-text figures from the original frozen evidence.

Run beside the de-identified plotting table:
    codex-py -B render_mainplots.py --data mainplots-data.json --output output-figures
"""
from __future__ import annotations

from argparse import ArgumentParser
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
from matplotlib.ticker import FixedLocator, FuncFormatter, PercentFormatter


COLOR = {
    "white": "#FFFFFF",
    "ink": "#14283F",
    "slate": "#506178",
    "grid": "#DAE4EE",
    "cobalt": "#214FA3",
    "teal": "#007E76",
    "terracotta": "#BE4F3D",
    "violet": "#6D52A2",
    "ochre": "#956116",
    "light": "#F5F8FC",
    "blue_wash": "#EDF3FC",
    "teal_wash": "#E9F6F2",
    "red_wash": "#FBEDE9",
    "violet_wash": "#F1EDF8",
}
GRAY = {
    "white": "#FFFFFF",
    "ink": "#202020",
    "slate": "#555555",
    "grid": "#DADADA",
    "cobalt": "#383838",
    "teal": "#5F5F5F",
    "terracotta": "#777777",
    "violet": "#555555",
    "ochre": "#4F4F4F",
    "light": "#F6F6F6",
    "blue_wash": "#EDEDED",
    "teal_wash": "#ECECEC",
    "red_wash": "#F2F2F2",
    "violet_wash": "#F1F1F1",
}
STYLE = {
    "font.family": "DejaVu Sans",
    "font.size": 7.2,
    "axes.linewidth": .55,
    "axes.unicode_minus": True,
    "pdf.fonttype": 42,
    "svg.fonttype": "none",
    "svg.hashsalt": "opennhp-tsc-mainplots",
    "hatch.linewidth": .6,
    "figure.facecolor": "#FFFFFF",
    "savefig.facecolor": "#FFFFFF",
}
HEIGHTS = {
    "catalog-cost": 2.42,
    "native-binding": 2.61,
    "p2-workflows": 2.48,
    "anytime": 2.52,
}
CATALOG = (
    ("singleton_objects", "Per-group singleton", "cobalt", "o", "-"),
    ("groups_of_eight", "Eight-member group", "terracotta", "s", (0, (4, 2))),
    ("singleton_shared", "Shared-set singleton", "teal", "D", (0, (5, 1.6, 1.1, 1.6))),
)
ARMS = (
    ("gated_static", "Gated + fixed", "slate", "s"),
    ("gated", "Gated + lease-aware", "cobalt", "D"),
    ("bundle", "Direct bundle", "violet", "^"),
)
NATIVE = (
    ("kubernetes16", "Kubernetes", 16, (61, 42, 80)),
    ("istio48", "Istio", 48, (413, 368, 240)),
)
METHODS = (
    ("common_suffix", "Common-suffix", "cobalt", "o", "-"),
    ("separable", "Separable", "slate", "s", (0, (4, 2.1))),
)
BUDGETS = (5, 10, 25)
def load_plot_data(path):
    package = json.loads(path.read_bytes())
    assert package["schema_version"] == 1
    catalog = package["catalog-cost"]
    assert (catalog["traces"], catalog["jobs"], len(catalog["rows"])) == (90, 3600, 9)
    native = package["native-binding"]
    assert (native["primary_alignment_ms"], native["resamples"]) == (500, 50000)
    lifecycle = package["p2-workflows"]
    application = {
        (row["backend"], row["family"]): row["receipts"] for row in lifecycle["application"]
    }
    probes = {
        (row["backend"], row["slot_ms"]): (row["connected"], row["linked_denial"], row["unmatched"])
        for row in lifecycle["network"]
    }
    anytime = package["anytime"]
    attempt_counts = {
        (row["budget_ms"], row["method"]): row for row in anytime["budget_stats"]
    }
    return {
        "catalog-cost": catalog,
        "native-binding": native,
        "p2-workflows": (
            application,
            probes,
            lifecycle["late_matched_pairs"],
            lifecycle["families"],
            lifecycle["backends"],
            lifecycle["nominal_slots_ms"],
        ),
        "anytime": (attempt_counts, anytime["scale_counts_25ms"]),
    }


def text(fig, x, y, value, theme, *, role="ink", size=7.05, bold=False, ha="left"):
    return fig.text(
        x, y, value, color=theme[role], fontsize=size, ha=ha, va="center",
        weight="bold" if bold else "normal",
    )


def rule(fig, x, y, theme, width=.65, role="grid"):
    artist = Line2D(x, y, transform=fig.transFigure, color=theme[role], lw=width)
    fig.add_artist(artist)


def panel(fig, left, right, letter, title, detail, theme, *, top=.857):
    text(fig, left, top, f"({letter})", theme, role="cobalt", size=8.85, bold=True)
    text(fig, left + .043, top, title, theme, size=9.1, bold=True)
    text(fig, left, top - .071, detail, theme, role="slate", size=7.0)
    rule(fig, [left, right], [top - .107] * 2, theme)


def style_axes(ax, theme, *, grids="y", left=True):
    for which in ("right", "top"):
        ax.spines[which].set_visible(False)
    ax.spines["left"].set_visible(left)
    for which in ("left", "bottom"):
        ax.spines[which].set_color(theme["slate"])
        ax.spines[which].set_alpha(.6)
    ax.tick_params(
        colors=theme["ink"], labelsize=7.1, length=2.5, width=.55, pad=2.4,
    )
    ax.xaxis.label.set_color(theme["ink"])
    ax.yaxis.label.set_color(theme["ink"])
    ax.set_axisbelow(True)
    if grids:
        ax.grid(axis=grids, color=theme["grid"], lw=.62)


def show_key(fig, entries, theme, x=.025, y=.959, *, ncol=None, gap=1.35):
    handles = []
    for label, role, marker, dash in entries:
        handles.append(
            Line2D([], [], label=label, color=theme[role], marker=marker, ls=dash, lw=1.4,
                   mfc="white" if role == "slate" else theme[role],
                   mec=theme[role], mew=.65, ms=4.6)
        )
    fig.legend(
        handles=handles, loc="center left", bbox_to_anchor=(x, y), borderaxespad=0,
        frameon=False, ncol=ncol or len(handles), fontsize=7.15, labelcolor=theme["ink"],
        handletextpad=.45, handlelength=1.66, columnspacing=gap,
    )


def series(ax, xs, ys, theme, role, marker, dash, *, linewidth=1.6):
    ax.plot(xs, ys, color=theme[role], marker=marker, ls=dash, lw=linewidth,
            ms=4.6, mfc="white" if role == "slate" else theme[role],
            mec=theme[role] if role == "slate" else "white", mew=.65, zorder=4)


def rect(ax, x, y, width, height, **kwargs):
    ax.add_patch(Rectangle((x, y), width, height, **kwargs))


def catalog_figure(fig, data, theme):
    sizes = (128, 1024, 4096)
    rows = {(entry["representation"], entry["catalog_size"]): entry for entry in data["rows"]}
    assert all(rows[key, size]["install_ms"]["n"] == 10 for key, *_ in CATALOG for size in sizes)
    assert all(
        rows[key, size]["rates"]["250"]["p95_per_trace_ms"]["n"] == 5
        for key, *_ in CATALOG for size in sizes
    )
    show_key(fig, [entry[1:] for entry in CATALOG], theme, x=.027)
    text(fig, .977, .959, "90 installs · 3,600 update jobs", theme, role="slate", ha="right")
    columns = ((.025, .326), (.355, .655), (.684, .973))
    labels = (
        ("a", "Authorization rules", "Installed allow rules · log scale", "Allow rules"),
        ("b", "Catalog installation", "Median and observed range · log scale", "Wall time (ms)"),
        ("c", "Grant response", "250 jobs/s · five traces per point", "Trace p95 (ms)"),
    )
    axes = []
    for (left, right), (letter, title, description, ylabel) in zip(columns, labels, strict=True):
        panel(fig, left, right, letter, title, description, theme)
        ax = fig.add_axes((left + .064, .185, right - left - .08, .52))
        axes.append(ax)
        style_axes(ax, theme)
        ax.axvspan(1.76, 2.24, fc=theme["light"], ec="none", zorder=0)
        ax.set(xlim=(-.17, 2.34), xticks=range(3), xticklabels=[f"{n:,}" for n in sizes],
               xlabel="Catalog endpoints", ylabel=ylabel)
        ax.set_xlabel("Catalog endpoints", labelpad=3.1)
        ax.yaxis.labelpad = 3
    for ax, ticks, bounds in (
        (axes[0], (1, 10, 100, 1000), (.71, 8500)),
        (axes[1], (1, 10, 100), (.68, 480)),
    ):
        ax.set(yscale="log", ylim=bounds)
        ax.yaxis.set_major_locator(FixedLocator(ticks))
        ax.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:,.0f}"))
        ax.tick_params(which="minor", length=0)
    axes[2].set(ylim=(0, 447), yticks=(0, 100, 200, 300, 400))
    axes[2].axhline(15, ls=(0, (2, 2)), color=theme["slate"], lw=.85)
    axes[2].text(.02, 25, "15 ms", color=theme["slate"], fontsize=6.7, va="bottom")
    for key, label, role, marker, dash in CATALOG:
        entries = [rows[key, size] for size in sizes]
        rule_counts = [entry["allow_rules"] for entry in entries]
        install = [entry["install_ms"] for entry in entries]
        response = [entry["rates"]["250"]["p95_per_trace_ms"]["p50"] for entry in entries]
        series(axes[0], range(3), rule_counts, theme, role, marker, dash)
        series(axes[1], range(3), [v["p50"] for v in install], theme, role, marker, dash)
        series(axes[2], range(3), response, theme, role, marker, dash)
        for x, v in enumerate(install):
            axes[1].vlines(x, v["min"], v["max"], color=theme[role], linewidth=.95, alpha=.75)
            axes[1].hlines((v["min"], v["max"]), x - .033, x + .033,
                           color=theme[role], linewidth=.8, alpha=.75)
        axes[0].annotate(
            f"{rule_counts[-1]:,}", (2, rule_counts[-1]), xytext=(0, 5), textcoords="offset points",
            ha="center", color=theme[role], fontsize=7, weight="bold",
        )
        axes[1].annotate(
            f"{install[-1]['p50']:.2f}", (2, install[-1]["p50"]),
            xytext=(0, 6), textcoords="offset points", ha="center",
            color=theme[role], fontsize=6.9, weight="bold",
        )
        shifts = {"cobalt": (0, 5), "terracotta": (-4, -11), "teal": (3, 5)}
        axes[2].annotate(
            f"{response[-1]:.0f}", (2, response[-1]), xytext=shifts[role], textcoords="offset points",
            ha="center", color=theme[role], fontsize=6.9, weight="bold",
        )


def native_figure(fig, data, theme):
    show_key(fig, [(label, role, marker, "none") for _, label, role, marker in ARMS], theme, x=.025)
    text(fig, .982, .959, "All routing arms completed every task", theme, role="slate", ha="right")
    columns = ((.025, .318, .080), (.343, .628, .370))
    for index, ((key, label, n, expected_counts), (left, right, x0)) in enumerate(
        zip(NATIVE, columns, strict=True)
    ):
        stat = data["cohorts"][key]
        denom = stat["coverage_by_relative_alignment_bound_ms"]["500"]
        assert (stat["tickets"], denom) == (n, 60 * n)
        panel(fig, left, right, "ab"[index], f"{label} titles",
              f"{n} tickets · {denom:,} matched positions", theme)
        ax = fig.add_axes((x0, .225, right - x0 - .008, .49))
        style_axes(ax, theme, grids="both")
        ax.set(xlim=(2.08, 2.42), ylim=(0, 16), xticks=(2.10, 2.20, 2.30, 2.40),
               yticks=(0, 4, 8, 12, 16))
        ax.yaxis.set_major_formatter(PercentFormatter(100, decimals=0))
        if index:
            ax.tick_params(labelleft=False)
        else:
            ax.set_ylabel("Added positions", labelpad=2.5)
        ax.set_xlabel("Median task time (s)", labelpad=3.2)
        summaries = stat["arm_summary"]
        points = {
            k: (summaries[k]["p50_s"], 100 * summaries[k]["added_total"] / denom)
            for k, *_ in ARMS
        }
        ax.annotate("", xy=points["gated"], xytext=points["gated_static"],
                    arrowprops={"arrowstyle": "-|>", "color": theme["cobalt"],
                                "lw": .82, "alpha": .62, "shrinkA": 5, "shrinkB": 5})
        shifts = (
            ((-6, 7), (7, -11), (0, 8)) if not index else ((-5, 7), (7, -10), (0, 8))
        )
        for j, ((name, _, role, marker), offset) in enumerate(zip(ARMS, shifts, strict=True)):
            vals = summaries[name]
            assert (vals["completed"], vals["added_total"]) == (n, expected_counts[j])
            xp, yp = points[name]
            ax.scatter(
                xp, yp, marker=marker, s=36, zorder=5, fc=theme[role],
                ec=theme["white"], linewidth=.7,
            )
            ax.annotate(str(vals["added_total"]), (xp, yp), xytext=offset,
                        textcoords="offset points", color=theme[role], ha="center",
                        fontsize=7.35, weight="bold")
    panel(fig, .650, .982, "c", "Paired exposure change",
          "Mean difference · 95% ticket bootstrap", theme)
    ax = fig.add_axes((.819, .225, .158, .49))
    style_axes(ax, theme, grids="x", left=False)
    ax.set(xlim=(-4.4, 4.3), ylim=(.44, 4.56), xticks=(-4, -2, 0, 2, 4),
           yticks=(4, 3, 2, 1))
    ax.set_yticklabels(("K8s lease − fixed", "Istio lease − fixed",
                        "K8s direct − lease", "Istio direct − lease"))
    ax.tick_params(axis="y", length=0, pad=4, labelsize=6.75)
    ax.axhspan(2.5, 4.56, fc=theme["blue_wash"], lw=0, zorder=0)
    ax.axhspan(.44, 2.5, fc=theme["violet_wash"], lw=0, zorder=0)
    ax.axvline(0, color=theme["slate"], lw=.9, ls=(0, (2.5, 2.0)))
    for y, study, contrast, role, marker in (
        (4, "kubernetes16", "gated_minus_fixed", "cobalt", "D"),
        (3, "istio48", "gated_minus_fixed", "cobalt", "D"),
        (2, "kubernetes16", "direct_minus_gated", "violet", "^"),
        (1, "istio48", "direct_minus_gated", "violet", "^"),
    ):
        estimate = data["cohorts"][study][contrast]
        mean = estimate["mean_added_delta"]
        lo, hi = estimate["added_mean_ticket_pooled_bootstrap95"]
        ax.errorbar(mean, y, xerr=[[mean-lo], [hi-mean]], color=theme[role], marker=marker,
                    lw=1.16, ms=5.0, capsize=2.1, mec="white", mew=.55, zorder=4)
    ax.set_xlabel("Added positions per ticket", labelpad=3.2)
    text(fig, .026, .043, "Point labels give added counts. Arrows pair the same semantic gate.",
         theme, role="slate", size=6.77)
    text(fig, .982, .043, "Negative means fewer positions.", theme, role="slate", ha="right", size=6.77)


def lifecycle_figure(fig, data, theme):
    app, network, pair_count, families, backends, slots = data
    panel(fig, .025, .489, "a", "Application receipts",
          "64 verified windows · 256 MCP calls", theme, top=.947)
    panel(fig, .519, .978, "b", "Fresh TCP after cancellation",
          "Previously permitted, canceled roles · 40 planned per cell", theme, top=.947)
    rule(fig, [.503, .503], [.048, .953], theme)
    a = fig.add_axes((.026, .190, .457, .610))
    b = fig.add_axes((.520, .200, .459, .628))
    for ax in (a, b):
        ax.set(xlim=(0, 1), ylim=(0, 1))
        ax.axis("off")
    # The three numerators and denominators differ by receipt type, even when all are exact.
    centers = (.274, .391, .511, .663, .780, .900)
    headings = ("On-time", "Denied", "Append")
    for group, (backend, label) in enumerate(backends):
        lo = centers[group * 3] - .057
        hi = centers[group * 3 + 2] + .057
        rect(a, lo, .835, hi-lo, .145, fc=theme["blue_wash"] if not group else theme["light"])
        a.text((lo+hi)/2, .909, label, color=theme["cobalt" if not group else "ink"],
               ha="center", va="center", weight="bold", fontsize=7.65)
        for alt, name in enumerate(headings):
            a.text(centers[group * 3 + alt], .755, name, color=theme["slate"],
                   ha="center", va="center", fontsize=6.2)
    for row, (key, label) in enumerate(families):
        y = .610 - .162 * row
        a.hlines(y-.078, 0, .956, color=theme["grid"], lw=.65)
        if row % 2 == 0:
            rect(a, 0, y-.074, .956, .147, fc=theme["light"], zorder=0)
        a.text(.005, y, label, color=theme["ink"], va="center", fontsize=7.2)
        for group, (backend, _) in enumerate(backends):
            for i, (num, den) in enumerate(app[backend, key]):
                x = centers[group * 3 + i]
                role = "cobalt" if i == 0 else "teal" if num == den else "terracotta"
                a.text(x, y, f"{num}/{den}", color=theme[role], ha="center", va="center",
                       fontsize=7.45, weight="bold")
    totals = tuple(sum(vals[j][0] for vals in app.values()) for j in range(3))
    assert totals == (64, 64, 32)
    for left, label, role, tint in (
        (.026, "64 on time", "cobalt", "blue_wash"),
        (.153, "64 denied", "teal", "teal_wash"),
        (.280, "32 appends verified", "teal", "teal_wash"),
    ):
        fig.add_artist(Rectangle((left, .133), .118 if left < .25 else .190, .063,
                                 transform=fig.transFigure, fc=theme[tint], ec="none"))
        text(fig, left+.008, .163, label, theme, role=role, size=7.35, bold=True)
    text(fig, .030, .075, "Kept calls completed on time. Canceled calls were denied.",
         theme, role="slate", size=6.74)
    x_starts = (.245, .493, .741)
    slot_width = .216
    for x, slot in zip(x_starts, slots, strict=True):
        b.text(x+slot_width/2, .92, f"{slot/1000:.2f} s", color=theme["ink"], weight="bold",
               ha="center", va="center", fontsize=7.5)
    for i, (backend, label) in enumerate(backends):
        y = .650 - .403*i
        b.text(.007, y+.027, label, color=theme["ink"], va="center",
               fontsize=7.8, weight="bold")
        for x, slot in zip(x_starts, slots, strict=True):
            connected, denied, unmatched = network[backend, slot]
            matched = connected + denied
            assert matched + unmatched == 40
            role = "terracotta" if connected else "teal"
            rect(b, x, y-.129, slot_width, .318,
                 fc=theme["red_wash" if connected else "teal_wash"],
                 ec=theme["grid"], lw=.55)
            b.text(x+slot_width/2, y+.078, f"{connected}/{matched}",
                   color=theme[role], weight="bold", ha="center", va="center", fontsize=9.0)
            tile_x, tile_w = x+.009, slot_width-.018
            cumulative = 0
            for n, channel, hatch, fill in (
                (connected, "terracotta", "xx", theme["red_wash"]),
                (denied, "teal", None, theme["teal"]),
                (unmatched, "slate", "////", theme["white"]),
            ):
                if n:
                    rect(b, tile_x+tile_w*cumulative/40, y-.069, tile_w*n/40, .051,
                         fc=fill, ec=theme[channel], lw=.42, hatch=hatch)
                cumulative += n
            if unmatched:
                b.text(x+slot_width/2, y-.192, f"{unmatched} unmatched", color=theme["slate"],
                       ha="center", va="center", fontsize=6.7)
    text(fig, .521, .164, "Connected / matched", theme, role="slate", size=6.9)
    for fx, label, role, color, hatch in (
        (.523, "Connected", "terracotta", "red_wash", "xx"),
        (.658, "Linked denial", "teal", "teal", None),
        (.806, "Unmatched", "slate", "white", "////"),
    ):
        patch = Rectangle((fx, .101), .016, .025, transform=fig.transFigure,
                          fc=theme[color], ec=theme[role], lw=.47, hatch=hatch)
        fig.add_artist(patch)
        text(fig, fx+.022, .113, label, theme, size=6.68)
    assert sum(pair_count.values()) == 44
    text(fig, .521, .052, "44/48 late window pairs matched · 22/24 per backend",
         theme, size=7.04, bold=True)


def anytime_figure(fig, data, theme):
    stats, matrix = data
    show_key(fig, [entry[1:] for entry in METHODS], theme, x=.026)
    text(fig, .979, .959, "192 fixed layouts · three repeats", theme, role="slate", ha="right")
    panel(fig, .026, .324, "a", "Exact on time",
          "576 attempts per method and budget", theme)
    panel(fig, .354, .655, "b", "Certified gap width",
          "Median to empirical p95 · all attempts", theme)
    panel(fig, .688, .979, "c", "Scale at 25 ms",
          "Suffix / separable · 48 attempts each", theme)
    a = fig.add_axes((.084, .215, .231, .492))
    b = fig.add_axes((.418, .215, .230, .492))
    c = fig.add_axes((.746, .21, .227, .502))
    style_axes(a, theme)
    style_axes(b, theme, grids="x", left=False)
    a.set(xlim=(2.3, 28.8), ylim=(0, 376), xticks=BUDGETS, yticks=(0, 100, 200, 300),
          ylabel="Exact on-time attempts")
    a.set_xlabel("Budget (ms)", labelpad=3)
    a.yaxis.labelpad = 3
    a.axvspan(8.4, 11.6, fc=theme["blue_wash"], ec="none", zorder=0)
    b.set(xlim=(-2.4, 86), ylim=(0, 3.22), xticks=(0, 20, 40, 60, 80),
          yticks=(2.62, 1.59, .55), yticklabels=[f"{t} ms" for t in BUDGETS])
    b.set_xlabel("Gap (endpoint–time cells)", labelpad=3)
    b.tick_params(axis="y", length=0, labelsize=6.85)
    b.axhspan(1.19, 1.99, fc=theme["blue_wash"], ec="none", zorder=0)
    for i, (method, _, role, mark, dash) in enumerate(METHODS):
        values = [stats[budget, method]["exact_within"] for budget in BUDGETS]
        series(a, BUDGETS, values, theme, role, mark, dash)
        for budget, n in zip(BUDGETS, values, strict=True):
            a.annotate(str(n), (budget, n), textcoords="offset points",
                       xytext=(0, -8.1 if i else 6.5), color=theme[role], ha="center",
                       va="top" if i else "bottom", weight="bold", fontsize=7.15)
        for j, budget in enumerate(BUDGETS):
            vals = stats[budget, method]
            lo, hi = vals["median_gap"], vals["p95_gap"]
            y = (2.62, 1.59, .55)[j] + (.155 if not i else -.155)
            b.hlines(y, lo, hi, color=theme[role], ls=dash, lw=1.22, zorder=3)
            b.vlines(hi, y-.082, y+.082, color=theme[role], lw=.8, zorder=4)
            b.scatter(lo, y, marker=mark, ec=theme[role], linewidth=.75, s=19,
                      fc="white" if i else theme[role], zorder=5)
            if budget == 10:
                b.annotate(f"{lo:g}", (lo, y), xytext=(3, -3.7 if i else 4.0),
                           textcoords="offset points", color=theme[role], fontsize=7.0,
                           weight="bold", va="top" if i else "bottom")
    c.set(xlim=(-.51, 2.51), ylim=(3.51, -.51), xticks=(0, 1, 2), yticks=(0, 1, 2, 3),
          xticklabels=(4, 8, 16), yticklabels=(4, 16, 64, 128), ylabel="Candidates per stage")
    c.set_xlabel("Stages", labelpad=3)
    c.yaxis.labelpad = 3
    c.tick_params(length=0, labelsize=7.15, colors=theme["ink"], pad=3.2)
    c.spines[:].set_visible(False)
    cmap = LinearSegmentedColormap.from_list(
        "suffix-gain", [theme["light"], theme["blue_wash"], theme["grid"], "#C6D8F3"]
        if theme is COLOR else ["#F6F6F6", "#ECECEC", "#DFDFDF", "#D0D0D0"],
    )
    for i, row in enumerate(matrix):
        for j, (suffix, separable) in enumerate(row):
            delta = suffix - separable
            assert 0 <= delta <= 15
            rect(c, j-.468, i-.441, .936, .882, fc=cmap(delta/15), ec=theme["white"], lw=.45)
            if delta:
                rect(c, j-.468, i+.337, .936*delta/15, .104, fc=theme["cobalt"], ec="none")
            c.text(j, i-.074 if delta else i-.021, f"{suffix} / {separable}", color=theme["ink"], fontsize=7.6,
                   weight="bold" if delta else "normal", ha="center", va="center")
            if delta:
                c.text(j, i+.171, f"+{delta}", color=theme["cobalt"], fontsize=6.0,
                       ha="center", va="center")
    rect(c, 1.532, 2.559, .936, .882, fc="none", ec=theme["ochre"], lw=.77, ls=(0, (2.6, 1.7)))
    diff = stats[10, "common_suffix"]["exact_within"] - stats[10, "separable"]["exact_within"]
    assert diff == 52
    text(fig, .176, .056, f"10 ms: {diff} more exact returns", theme, role="cobalt", size=6.85, bold=True, ha="center")
    text(fig, .524, .056, "Point: median   |: empirical p95", theme, role="slate", size=6.75, ha="center")
    text(fig, .828, .056, "Strip length shows the gain", theme, role="slate", size=6.75, ha="center")


RENDERERS = {
    "catalog-cost": catalog_figure,
    "native-binding": native_figure,
    "p2-workflows": lifecycle_figure,
    "anytime": anytime_figure,
}


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("--data", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--figure", choices=RENDERERS, action="append")
    args = p.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    data = load_plot_data(args.data)
    for stem in args.figure or RENDERERS:
        for theme, suffix in ((COLOR, ""), (GRAY, "-gray")):
            with plt.rc_context(STYLE):
                fig = plt.figure(figsize=(7.05, HEIGHTS[stem]))
                RENDERERS[stem](fig, data[stem], theme)
                dst = args.output / (stem + suffix)
                fig.savefig(dst.with_suffix(".png"), dpi=190)
                if theme is COLOR:
                    fig.savefig(dst.with_suffix(".pdf"), metadata={"CreationDate": None, "ModDate": None})
                    fig.savefig(dst.with_suffix(".svg"), metadata={"Date": None})
                plt.close(fig)


if __name__ == "__main__":
    main()
