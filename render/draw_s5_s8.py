"""Rebuild TSC supplement figures S5–S8 from the unpacked archive's frozen evidence."""

from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
from matplotlib.ticker import MultipleLocator, PercentFormatter

INK, SLATE, GRID = "#14283F", "#506178", "#DAE4EE"
COBALT, TEAL, TERRA, VIOLET, OCHRE = "#214FA3", "#007E76", "#BE4F3D", "#6D52A2", "#956116"
WHITE, SOFT, BLUE_BG, TEAL_BG, TERRA_BG = "#FFFFFF", "#F4F7FB", "#EAF0FB", "#E8F5F1", "#FAEFEC"
WIDTH = 7.05
HEIGHTS = {
    "hybrid-native-tradeoff": 2.90,
    "binding-scale": 2.70,
    "queue-budget": 2.48,
    "lease-reversal": 3.25,
}
STYLE = {
    "font.family": "DejaVu Sans", "font.size": 7.5, "text.color": INK,
    "axes.labelcolor": INK, "xtick.color": SLATE, "ytick.color": SLATE,
    "axes.edgecolor": GRID, "axes.unicode_minus": True, "pdf.fonttype": 42,
    "svg.fonttype": "none", "svg.hashsalt": "opennhp-tsc-supplement-s5s8",
    "savefig.facecolor": WHITE, "figure.facecolor": WHITE, "hatch.linewidth": .48,
}
TIMING_METHODS = (
    ("common_suffix", "Common-suffix", COBALT, "o", "-"),
    ("separable", "Separable", SLATE, "s", (0, (4, 2))),
    ("highs", "HiGHS", OCHRE, "^", (0, (1.4, 1.8))),
)
NATIVE_METHODS = (
    ("hybrid", "Hybrid", COBALT, "D", "-"),
    ("supervised", "Calibrated text", SLATE, "o", (0, (4, 2))),
    ("llm", "Qwen3-8B only", VIOLET, "^", (0, (1.4, 1.7))),
)
ARMS = (
    ("blank", "Omission", SLATE), ("force_report", "Report", COBALT),
    ("force_detail", "Detail", OCHRE),
)
READS = (
    ("First verified read", INK, INK, None),
    ("Bundle completion", BLUE_BG, INK, "///"),
    ("Verified incomplete", TERRA_BG, TERRA, "xx"),
    ("Unresolved", WHITE, SLATE, ".."),
)
PROBES = (
    ("Timeout", "x", "#8796A8", "Timeout"),
    ("Success in omission", "o", TEAL, "Also reached in omission"),
    ("Added success", "s", TERRA, "Added reachability"),
    ("Omission-only success", "^", SLATE, "Omission-only success"),
)




def write(fig, x, y, text, *, size=7.3, color=INK, weight="normal", ha="left", va="center"):
    return fig.text(x, y, text, size=size, color=color, weight=weight, ha=ha, va=va)


def rule(fig, x0, x1, y, color=GRID, lw=.65):
    fig.add_artist(Line2D([x0, x1], [y, y], transform=fig.transFigure, color=color, lw=lw))


def v_rule(fig, x, lo, hi):
    fig.add_artist(Line2D([x, x], [lo, hi], transform=fig.transFigure, color=GRID, lw=.62))


def heading(fig, left, right, top, letter, title, context=""):
    write(fig, left, top, letter.upper(), size=7.3, color=WHITE, weight="bold").set_bbox(
        {"boxstyle": "round,pad=.25,rounding_size=.18", "facecolor": COBALT, "edgecolor": "none"})
    write(fig, left+.029, top, title, size=8.9, weight="bold")
    if context:
        write(fig, left-.005, top-.080, context, size=6.9, color=SLATE)
    rule(fig, left-.005, right, top-(.124 if context else .064))


def clean_axis(ax, which="y", *, left=True):
    for name in ("top", "right"):
        ax.spines[name].set_visible(False)
    ax.spines["left"].set_visible(left)
    ax.set_axisbelow(True)
    ax.grid(axis=which, color=GRID, linewidth=.58)
    ax.tick_params(axis="both", length=2.4, width=.55, color=GRID, pad=2.5, labelsize=6.95)
    ax.xaxis.label.set_size(7.25)
    ax.yaxis.label.set_size(7.25)


def bar_piece(ax, x, y, width, height, fill, edge="none", hatch=None, z=2):
    ax.add_patch(Rectangle((x, y), width, height, facecolor=fill, edgecolor=edge,
                           linewidth=.55, hatch=hatch, zorder=z))


def method_legend(fig, x, y, methods, *, ncol=None):
    handles = [
        Line2D([], [], color=color, marker=mark, linestyle=dash,
               markerfacecolor=WHITE if key == "separable" else color,
               markeredgewidth=.7, lw=1.2, ms=4.1, label=name)
        for key, name, color, mark, dash in methods
    ]
    fig.legend(handles=handles, ncol=ncol or len(handles), frameon=False,
               loc="center left", bbox_to_anchor=(x, y), bbox_transform=fig.transFigure,
               fontsize=7.1, handlelength=1.6, handletextpad=.4,
               columnspacing=1.1, borderaxespad=0)


def empirical_step(ax, values, n, right, **style):
    samples = Counter(values)
    taken, xs, ys = 0, [0], [0]
    for sample, count in sorted(samples.items()):
        taken += count
        xs.append(sample)
        ys.append(taken/n)
    xs.append(right)
    ys.append(taken/n)
    ax.step(xs, ys, where="post", **style)


def plot_native(fig, evidence):
    outcomes, deltas, totals, matched, mean_delta = evidence
    heading(fig, .038, .331, .929, "a", "Verified task outcomes", "Same 58 native OpenNHP tickets per policy")
    heading(fig, .367, .655, .929, "b", "Paired exposure change", "Hybrid − calibrated text · matched omission")
    heading(fig, .692, .976, .929, "c", "Time to verified receipt", "End-to-end · model inference included")
    v_rule(fig, .349, .047, .958)
    v_rule(fig, .675, .047, .958)
    a = fig.add_axes((.034, .233, .298, .54))
    a.set(xlim=(0, 58), ylim=(2.6, -.51))
    a.axis("off")
    for i, (key, name, color, mark, _) in enumerate(NATIVE_METHODS):
        row = outcomes[key]
        counts = row["parts"]
        a.plot(.65, i-.34, color=color, marker=mark, ms=3.1)
        a.text(2.25, i-.34, name, va="center", color=color, weight="bold", size=7.2)
        a.text(58, i-.34, f"{sum(counts[:2])}/58", va="center", ha="right", weight="bold", size=7.8)
        cumulative = 0
        for j, (count, (_, fill, edge, hatch)) in enumerate(zip(counts, READS, strict=True)):
            if count:
                bar_piece(a, cumulative, i-.115, count, .29, color if j == 0 else fill,
                          color if j < 2 else edge, hatch)
            if count >= 5:
                a.text(cumulative+count/2, i+.03, str(count), ha="center", va="center",
                       fontsize=7.05, weight="bold", color=WHITE if j == 0 else INK,
                       bbox={"facecolor": fill if j else color, "edgecolor": "none", "pad": .17}, zorder=4)
            cumulative += count
        unknown = " · 1 unresolved" if counts[3] else ""
        a.text(0, i+.39, f"{row['calls']} model calls{unknown}", color=SLATE, va="center", size=6.9)

    key_ax = fig.add_axes((.034, .044, .300, .140))
    key_ax.set(xlim=(0, 1), ylim=(0, 1))
    key_ax.axis("off")
    for (label, fill, edge, hatch), (x, y) in zip(
            READS, ((.0,.76),(.54,.76),(.0,.24),(.54,.24)), strict=True):
        bar_piece(key_ax, x, y-.095, .039, .19, fill, edge, hatch)
        key_ax.text(x+.050, y, label, fontsize=6.64, va="center")

    write(fig, .361, .748, f"{deltas[0]}/58 tied", size=9.6, weight="bold", color=COBALT)
    write(fig, .655, .748, "Four nonzero changes", size=6.65, color=SLATE, ha="right")
    b = fig.add_axes((.402, .310, .253, .362))
    clean_axis(b, left=False)
    b.set(xlim=(-11.5, 3.5), ylim=(0, 2.56), xticks=(-10,-5,0,1,2), yticks=(0,1,2))
    b.axvspan(-11.5, 0, color=TEAL_BG, lw=0, alpha=.78, zorder=0)
    b.axvspan(0, 3.5, color=TERRA_BG, lw=0, alpha=.78, zorder=0)
    b.axvline(0,color=SLATE,lw=.75,ls=(0,(2,2)))
    b.set_xlabel("Change in added positions per ticket", labelpad=2.2)
    b.set_ylabel("Tickets", labelpad=2)
    for value, amount in sorted(deltas.items()):
        if value:
            color = TEAL if value < 0 else TERRA
            b.vlines(value, 0, amount, color=color, lw=1.45, zorder=3)
            b.plot(value, amount, marker="o" if value < 0 else "^", color=color,
                   mfc=color if value < 0 else WHITE, ms=4.8, mew=.85, zorder=4)
            b.annotate(str(amount), (value,amount), xytext=(0,5), textcoords="offset points",
                       ha="center", va="bottom", size=7.05, color=color, weight="bold")
    write(fig, .362, .132, f"{totals[0]} vs {totals[1]} added positions", weight="bold")
    write(fig, .362, .069, f"{matched:,}/{matched:,} planned positions matched", color=SLATE, size=6.85)

    c = fig.add_axes((.736,.310,.239,.380))
    clean_axis(c)
    c.set(xlim=(0,8),ylim=(0,1.045),xticks=(0,2,4,6,8),yticks=(0,.25,.5,.75,1))
    c.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    c.set_xlabel("Elapsed time (s)", labelpad=2.2)
    for j, (key, _, color, mark, dash) in enumerate(reversed(NATIVE_METHODS)):
        samples=outcomes[key]["times"]
        assert samples[-1] < 8
        empirical_step(c,samples,58,8,color=color,ls=dash,lw=1.45 if key == "hybrid" else 1.25,zorder=3+j)
        c.plot(samples[-1],len(samples)/58,marker=mark,color=color,mec=WHITE,mew=.45,ms=4.25,zorder=5+j)
    write(fig,.692,.746,"58/58 · hybrid/text",color=COBALT,weight="bold",size=6.85)
    write(fig,.976,.746,"52/58 · model",color=VIOLET,weight="bold",size=6.85,ha="right")
    write(fig,.692,.132,f"Hybrid mean {mean_delta:+.3f} s vs text",weight="bold")
    write(fig,.692,.069,"All tickets counted · 20 s deadline",color=SLATE,size=6.85)


def plot_scale(fig, evidence):
    summary, setup, widths = evidence
    method_legend(fig,.033,.953,TIMING_METHODS)
    write(fig,.975,.953,"128 layouts · three timing repeats",ha="right",color=SLATE,size=7.05)
    heading(fig,.040,.342,.839,"a","Outcomes by deadline","384 attempts per method and budget")
    heading(fig,.379,.658,.839,"b","Setup cost","Empirical p95 · 10-ms allocation")
    heading(fig,.697,.976,.839,"c","Gap at largest scale","200 candidates × 20 stages · 50 ms")
    v_rule(fig,.359,.057,.873)
    v_rule(fig,.677,.057,.873)

    a=fig.add_axes((.033,.092,.311,.596))
    a.set(xlim=(0,1),ylim=(-.31,7.42))
    a.axis("off")
    for x,label in ((.0,"Method"),(.751,"Exact"),(.973,"Late")):
        a.text(x,7.19,label,ha="right" if x else "left",va="center",weight="bold",fontsize=7.12)
    for budget,y_head in ((10,6.47),(50,3.11)):
        bar_piece(a,0,y_head-.215,.995,.47,BLUE_BG)
        a.text(.024,y_head,f"{budget} ms",va="center",weight="bold",color=COBALT,fontsize=7.1)
        for index,(key,name,color,mark,_) in enumerate(TIMING_METHODS):
            y=y_head-.70-index*.70
            outcome=summary["by_budget_ms"][str(budget)][key]
            exact,late=outcome["exact_within"],outcome["late"]
            assert exact+late==384 and outcome["feasible_within"]==exact
            a.plot(.026,y,marker=mark,ls="",color=color,mfc=WHITE if key=="separable" else color,ms=3.4,mew=.72)
            a.text(.061,y,name,va="center",fontsize=7.1)
            a.plot((.471,.638),(y,y),color=GRID,lw=1.15)
            if exact:
                a.plot((.471,.471+exact/80*.167),(y,y),color=color,lw=1.85)
            a.text(.751,y,str(exact),va="center",ha="right",fontsize=7.45,weight="bold",color=color)
            a.text(.973,y,str(late),va="center",ha="right",fontsize=7.07,color=SLATE)
    write(fig,.033,.071,"All returned routes were feasible",color=SLATE,size=6.82)
    write(fig,.033,.028,"Bars use a common 0–80 exact-count scale",color=SLATE,size=6.75)

    b=fig.add_axes((.436,.237,.217,.447))
    clean_axis(b)
    b.set(xlim=(18,224),ylim=(-.10,15),xticks=(32,64,128,200),yticks=(0,2,6,10,14))
    b.set_xlabel("Candidates per stage", labelpad=2.6)
    b.set_ylabel("Setup time (ms)",labelpad=2.3)
    b.axhspan(10,15,color=TERRA_BG,lw=0,zorder=0)
    b.axhline(10,color=TERRA,ls=(0,(2.7,1.9)),lw=.87,zorder=2)
    b.text(27,10.37,"Budget",color=TERRA,size=6.75,va="bottom")
    for key,_,color,mark,dash in reversed(TIMING_METHODS):
        b.plot((32,64,128,200),setup[key],color=color,marker=mark,ls=dash,
               lw=1.40,mfc=WHITE if key=="separable" else color,mew=.75,ms=4.6)
    b.annotate(f"{setup['highs'][-1]:.2f}",(200,setup["highs"][-1]),
               xytext=(-7,5),textcoords="offset points",ha="right",color=OCHRE,weight="bold",size=7.15)
    write(fig,.374,.062,"HiGHS includes MILP construction",color=SLATE,size=6.89)

    c=fig.add_axes((.756,.237,.219,.447))
    clean_axis(c)
    c.set(xlim=(0,102),ylim=(0,1.045),xticks=(0,25,50,75,100),yticks=(0,.25,.5,.75,1))
    c.yaxis.set_major_formatter(PercentFormatter(1,decimals=0))
    c.set_xlabel("Replay-checkable cost gap (cells)", labelpad=2.6)
    c.set_ylabel("Attempt share",labelpad=2.3)
    c.axhline(.5,color=SLATE,ls=(0,(2.3,2)),lw=.7)
    for i,(key,_,color,_,dash) in enumerate(TIMING_METHODS[:2]):
        observed=sorted(widths[key])
        assert len(observed)==48 and max(observed) <= 102
        mid=median(observed)
        empirical_step(c,observed,48,102,color=color,ls=dash,lw=1.55 if i==0 else 1.21,zorder=4+i)
        c.vlines(mid,0,.5,color=color,ls=dash,lw=.86,zorder=3)
    median_a,median_b=[median(widths[k]) for k,*_ in TIMING_METHODS[:2]]
    c.text(.06,.88,f"Median: {median_a:g} / {median_b:g}",va="center",transform=c.transAxes,
           size=6.87,bbox={"facecolor":WHITE,"edgecolor":"none","pad":.3})
    write(fig,.693,.062,"48 attempts per pruning method",size=6.9,color=SLATE)


def plot_queue(fig, evidence):
    values=evidence
    heading(fig,.039,.530,.925,"a","Exact results received by deadline","Counts out of 64 offered jobs per method and condition")
    heading(fig,.570,.978,.925,"b","p95 queue wait at 80 jobs/s","Scheduled release to worker start · includes expired jobs")
    v_rule(fig,.549,.060,.956)
    a=fig.add_axes((.033,.139,.499,.614))
    a.set(xlim=(0,1),ylim=(-.45,9.4))
    a.axis("off")
    a.text(.015,9.12,"Offered rate",va="center",fontsize=7.05,weight="bold")
    a.text(.325,9.12,"Workers",va="center",ha="center",fontsize=7.05,weight="bold")
    columns=(.525,.713,.900)
    for x, (_, label, color, _, _) in zip(columns,TIMING_METHODS,strict=True):
        label = label.replace("Common-suffix","Suffix")
        a.text(x,9.12,label,color=color,va="center",ha="center",size=7.2,weight="bold")
    for block,deadline in enumerate((50,200)):
        head=8.28-4.59*block
        bar_piece(a,0,head-.223,1,.446,BLUE_BG)
        a.text(.014,head,f"{deadline} ms deadline",color=COBALT,weight="bold",size=7.05,va="center")
        for i,(rate,workers) in enumerate(((20,1),(20,4),(80,1),(80,4))):
            y=head-.60-i*.79
            a.text(.015,y,f"{rate} jobs/s",va="center",size=7.1)
            a.text(.325,y,str(workers),ha="center",va="center",size=7.1)
            cts=[values[deadline,rate,workers,key]["exact_at_parent_by_deadline"] for key,*_ in TIMING_METHODS]
            for j,(x,count) in enumerate(zip(columns,cts,strict=True)):
                is_best=count==max(cts)
                bar_piece(a,x-.084,y-.30,.168,.599,BLUE_BG if is_best else SOFT,
                          COBALT if is_best else "none")
                a.text(x,y,str(count),ha="center",va="center",color=TIMING_METHODS[j][2],
                       weight="bold" if is_best else "normal",fontsize=7.75)
    write(fig,.036,.059,"In this capture, every on-time route was checked exact.",color=SLATE,size=6.7)

    b=fig.add_axes((.664,.251,.303,.490))
    clean_axis(b,"x",left=False)
    cohorts=((50,80,1),(50,80,4),(200,80,1),(200,80,4))
    largest=max(values[cohort+(key,)]["queue_p95_ms"] for cohort in cohorts for key,*_ in TIMING_METHODS)
    b.set(xlim=(-6,largest*1.11),ylim=(3.57,-.57),
          yticks=(0,1,2,3),yticklabels=("50 ms, 1w","50 ms, 4w","200 ms, 1w","200 ms, 4w"))
    b.xaxis.set_major_locator(MultipleLocator(60))
    b.set_xlabel("Queue wait (ms)", labelpad=2.1)
    for i,cohort in enumerate(cohorts):
        if i % 2 == 1:
            b.axhspan(i-.43,i+.43,color=SOFT,lw=0,zorder=0)
        cell=[values[cohort+(key,)]["queue_p95_ms"] for key,*_ in TIMING_METHODS]
        b.hlines(i,min(cell),max(cell),color="#ACC1D9",lw=1.15,zorder=1)
        for j,(x,(key,_,color,mark,_)) in enumerate(zip(cell,TIMING_METHODS,strict=True)):
            y=i+(.18 if j==1 else -.18 if j==0 else 0)
            b.vlines(x,min(i,y),max(i,y),color=color,lw=.65,zorder=2)
            b.plot(x,y,marker=mark,mfc=WHITE if key=="separable" else color,
                   mec=color,mew=.8,ms=4.7,linestyle="",zorder=4)
    methods=tuple((key,"Suffix" if key=="common_suffix" else label,color,mark,"")
                  for key,label,color,mark,_ in TIMING_METHODS)
    method_legend(fig,.628,.061,methods)


def plot_reversal(fig, evidence):
    write(fig,.032,.967,"Native OpenNHP · six windows",size=7.05,weight="bold")
    write(fig,.974,.967,"Shaded rows: pre-opened endpoint · 8 s nominal lease",size=7.05,color=SLATE,ha="right")
    rule(fig,.027,.978,.932)
    for index,panel in enumerate(evidence):
        case,title,warm,marks,events,sums=panel
        top=.884 if index==0 else .509
        heading(fig,.035,.663,top,chr(97+index),title)
        write(fig,.653,top,case,color=SLATE,weight="bold",size=7.12,ha="right")
        bottom=.558 if index==0 else .183
        a=fig.add_axes((.175,bottom,.487,.252))
        clean_axis(a,"x",left=False)
        a.set(xlim=(0,22.5),ylim=(-.5,6.05),yticks=(),xticks=(0,4,8,12,16,20,22))
        a.tick_params(axis="x",bottom=index==1,labelbottom=index==1)
        a.spines["bottom"].set_visible(index==1)
        if index==1:
            a.set_xlabel("Probe start relative to window start (s)",labelpad=2.7)
        for i,(key,name,color) in enumerate(ARMS):
            y=5.0-2.05*i
            a.axhspan(y-.83,y+.83,facecolor=SOFT if i%2==0 else WHITE,
                      edgecolor=GRID,lw=.38,zorder=0)
            a.text(-.295,y,name,color=color,fontsize=7.25,fontweight="bold",
                   va="center",transform=a.get_yaxis_transform())
            for endpoint,offset in (("shared",.39),("extra",-.39)):
                row_y=y+offset
                if endpoint==warm:
                    a.axhspan(row_y-.26,row_y+.26,color=TEAL_BG,lw=0,zorder=0)
                    a.vlines(-.005,row_y-.26,row_y+.26,transform=a.get_yaxis_transform(),
                             color=TEAL,lw=1.18,clip_on=False)
                a.text(-.035,row_y,endpoint,color=TEAL if endpoint==warm else SLATE,fontsize=6.7,
                       fontweight="bold" if endpoint==warm else "normal",
                       ha="right",va="center",transform=a.get_yaxis_transform())
                for status,shape,hue,_ in PROBES:
                    times=[record[1]/1e9 for pos,record in marks[key].items()
                           if pos[1]==endpoint and record[3]==status]
                    if times:
                        area=7.6 if shape=="x" else 21.2 if status=="Added success" else 15.8
                        a.scatter(times,[row_y]*len(times),s=area,marker=shape,color=hue,
                                  linewidths=.59 if shape=="x" else .49,
                                  edgecolors=None if shape=="x" else WHITE,zorder=3)
            row=events[key]
            a.scatter(row["first_result_ns_from_origin"]/1e9,y,marker="D",color=COBALT,
                      s=15.3,edgecolors=WHITE,linewidths=.48,zorder=6)
            request=row["second_request_ns_from_origin"]
            if request is not None:
                a.scatter(request/1e9,y,marker="v",color=OCHRE,s=19,edgecolors=WHITE,linewidths=.48,zorder=6)
            if key!="blank":
                a.text(.992,y,f"+{sums[key]['Added success']}",ha="right",va="center",
                       transform=a.get_yaxis_transform(),color=TERRA,fontsize=7.13,weight="bold",
                       bbox={"facecolor":WHITE,"edgecolor":"none","pad":.25})
    heading(fig,.710,.975,.884,"c","Binding rank reversal","Fewer added positions is better")
    v_rule(fig,.687,.132,.915)
    s=fig.add_axes((.758,.287,.207,.428))
    clean_axis(s,left=False)
    s.set(xlim=(-.30,1.30),ylim=(-.13,10.1),xticks=(0,1),yticks=(0,3,6,9))
    s.set_xticks((0,1),[entry[0] for entry in evidence])
    s.set_ylabel("Added positions",labelpad=3)
    for key,label,color,mark,dash in (
        ("force_report","Report",COBALT,"o","-"),
        ("force_detail","Detail",OCHRE,"D",(0,(4.1,1.85))),
    ):
        v=[panel[-1][key]["Added success"] for panel in evidence]
        s.plot((0,1),v,color=WHITE,lw=3.55,zorder=3)
        s.plot((0,1),v,color=color,ls=dash,lw=1.75,marker=mark,ms=5,mec=WHITE,mew=.48,zorder=4)
        for x,count in enumerate(v):
            s.annotate(str(count),(x,count),xytext=(-8 if x==0 else 8,0),textcoords="offset points",
                       ha="right" if x==0 else "left",va="center",color=color,weight="bold",size=8.05)
    method_legend(fig,.729,.140,(
        ("report","Report",COBALT,"o","-"),("detail","Detail",OCHRE,"D",(0,(4.1,1.85))),
    ))
    used={r[3] for panel in evidence for arm in panel[3].values() for r in arm.values()}
    markers=[(status,label,color,shape,"") for status,shape,color,label in PROBES if status in used]
    markers.extend((("receipt","First receipt",COBALT,"D",""),("request","Second request",OCHRE,"v","")))
    method_legend(fig,.027,.053,markers)





def prepare_plot_data(path):
    payload = json.loads(path.read_bytes())
    assert payload["schema"] == "tsc-s5-s8-plot-data-v1"
    hybrid = payload["hybrid"]
    native_data = (
        hybrid["outcomes"], Counter(dict(hybrid["paired_counts"])),
        hybrid["added_totals"], hybrid["matched"], hybrid["mean_elapsed_difference_s"],
    )
    assert sum(native_data[1].values())==58
    assert sum(d*n for d,n in native_data[1].items())==hybrid["added_totals"][0]-hybrid["added_totals"][1]
    scale = payload["scale"]
    queue = {
        (r["deadline_ms"],r["jobs_per_s"],r["workers"],r["method"]):
        {"exact_at_parent_by_deadline":r["exact_by_deadline"], "queue_p95_ms":r["queue_p95_ms"]}
        for r in payload["queue"]
    }
    assert len(queue)==24
    reversal = []
    for case in payload["reversal"]:
        marks = {
            arm: {
                (i,endpoint):(None,start,None,status)
                for i,(endpoint,start,status) in enumerate(rows)
            } for arm,rows in case["probes"].items()
        }
        assert sum(map(len,marks.values()))==132
        counts = {arm:Counter(row[3] for row in probes.values()) for arm,probes in marks.items()}
        reversal.append((
            case["condition"],case["label"],case["prior_endpoint"],marks,case["events"],counts,
        ))
    return {
        "hybrid-native-tradeoff": (plot_native,native_data,(path,)),
        "binding-scale": (plot_scale,(scale,scale["empirical_setup_p95_ms"],scale["replay_checkable_gaps"]),(path,)),
        "queue-budget": (plot_queue,queue,(path,)),
        "lease-reversal": (plot_reversal,reversal,(path,)),
    }

def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--plot-data", type=Path, required=True, help="De-identified plot-ready JSON")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--preview", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    if args.preview:
        args.preview.mkdir(parents=True,exist_ok=True)
    evidence = prepare_plot_data(args.plot_data)
    with plt.rc_context(STYLE):
        for stem,(plot,data,files) in evidence.items():
            fig=plt.figure(figsize=(WIDTH,HEIGHTS[stem]),facecolor=WHITE)
            plot(fig,data)
            digest = "Plotted input SHA-256: " + ", ".join(sha256(f.read_bytes()).hexdigest() for f in files)
            fig.savefig(args.output/(stem+".pdf"),metadata={"Title":stem,"Subject":digest,"CreationDate":None,"ModDate":None})
            fig.savefig(args.output/(stem+".svg"),metadata={"Title":stem,"Description":digest,"Date":None})
            if args.preview:
                fig.savefig(args.preview/(stem+".png"),dpi=140)
            plt.close(fig)


if __name__ == "__main__":
    main()
