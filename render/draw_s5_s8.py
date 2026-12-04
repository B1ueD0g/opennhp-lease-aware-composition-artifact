"""Rebuild TSC supplement figures S5–S8 from the unpacked archive's frozen evidence."""

from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
from statistics import median
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
from matplotlib.ticker import MultipleLocator, PercentFormatter

INK, SLATE, GRID = "#13243A", "#516078", "#D8E2EF"
COBALT, TEAL, TERRA, VIOLET, OCHRE = "#2455B8", "#007F73", "#D44E45", "#7453A6", "#A75E12"
WHITE, SOFT, BLUE_BG, TEAL_BG, TERRA_BG = "#FFFFFF", "#F4F7FB", "#E9F0FF", "#E4F3EF", "#FCEBE8"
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


def load_module(path):
    spec = spec_from_file_location(path.stem, path)
    mod = module_from_spec(spec)
    sys.path.insert(0, str(path.parent))
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.path.pop(0)
    return mod


def write(fig, x, y, text, *, size=7.3, color=INK, weight="normal", ha="left", va="center"):
    return fig.text(x, y, text, size=size, color=color, weight=weight, ha=ha, va=va)


def rule(fig, x0, x1, y, color=GRID, lw=.65):
    fig.add_artist(Line2D([x0, x1], [y, y], transform=fig.transFigure, color=color, lw=lw))


def v_rule(fig, x, lo, hi):
    fig.add_artist(Line2D([x, x], [lo, hi], transform=fig.transFigure, color=GRID, lw=.62))


def heading(fig, left, right, top, letter, title, context=""):
    write(fig, left, top, f"({letter})", size=7.8, weight="bold")
    write(fig, left+.034, top, title, size=8.75, weight="bold")
    if context:
        write(fig, left+.035, top-.069, context, size=6.75, color=SLATE)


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


def comparison_note(fig, x, y, lead, label, *, color=COBALT, width=.29):
    write(fig, x, y, lead, size=7.55, weight="bold", color=color)
    write(fig, x+width, y, label, size=6.75, color=INK, ha="right")


def plot_native(fig, evidence):
    outcomes, deltas, totals, matched, mean_delta = evidence
    heading(fig,.036,.346,.908,"a","Verified outcomes","58 native OpenNHP tickets per policy")
    heading(fig,.377,.654,.908,"b","Exposure difference","Hybrid minus calibrated text")
    heading(fig,.686,.979,.908,"c","Time to verified completion","End-to-end, including inference")
    v_rule(fig,.360,.079,.934)
    v_rule(fig,.669,.079,.934)
    a=fig.add_axes((.036,.244,.307,.492))
    a.set(xlim=(0,58),ylim=(2.51,-.59))
    a.axis("off")
    for i,(key,name,color,mark,_) in enumerate(NATIVE_METHODS):
        counts=outcomes[key]["parts"]
        a.plot(.64,i-.334,ls="",marker=mark,color=color,ms=4.35,mec=WHITE,mew=.48)
        a.text(2.3,i-.334,name,va="center",size=7.25,color=color,weight="bold")
        a.text(58,i-.334,f"{sum(counts[:2])}/58",va="center",ha="right",size=8.0,weight="bold")
        x=0
        for j,n in enumerate(counts):
            if not n:
                continue
            _,fill,edge,hatch=READS[j]
            bar_piece(a,x,i-.108,n,.32,color if not j else fill,WHITE if not j else edge,hatch)
            if n>=5:
                a.text(x+n/2,i+.05,str(n),ha="center",va="center",weight="bold",
                       color=WHITE if not j else INK,size=6.9)
            x+=n
        label=f"{outcomes[key]['calls']} model calls"
        if counts[3]:
            label+=f" · {counts[3]} unresolved"
        a.text(0,i+.344,label,va="center",size=6.9,color=SLATE)
    for (label,fill,edge,hatch),(x,y) in zip(READS,((.035,.160),(.188,.160),(.035,.096),(.188,.096)),strict=True):
        fig.add_artist(Rectangle((x,y-.012),.012,.024,transform=fig.transFigure,facecolor=fill,
                                 edgecolor=edge,linewidth=.55,hatch=hatch))
        write(fig,x+.017,y,label,size=6.45)
    b=fig.add_axes((.427,.299,.225,.325))
    b.set(xlim=(-11.5,3.5),ylim=(0,2.45),xticks=(-10,-5,0,1,2),yticks=(0,1,2))
    clean_axis(b,left=False)
    b.axvspan(-11.5,0,color=TEAL_BG,lw=0,zorder=0)
    b.axvspan(0,3.5,color=TERRA_BG,lw=0,zorder=0)
    b.axvline(0,color=SLATE,lw=.8,ls="--")
    b.set_xlabel("Added positions per ticket")
    b.set_ylabel("Tickets")
    for value,n in sorted(deltas.items()):
        if value:
            hue=TEAL if value<0 else TERRA
            b.vlines(value,0,n,color=hue,lw=1.45)
            b.plot(value,n,marker="o" if value<0 else "^",ms=5.05,color=hue,mec=WHITE,mew=.55)
            b.annotate(str(n),(value,n),xytext=(0,5),textcoords="offset points",
                       ha="center",color=hue,size=7.05,weight="bold")
    comparison_note(fig,.378,.706,f"{deltas[0]}/58 ties","4 changed",width=.275)
    write(fig,.378,.137,f"{totals[0]} vs {totals[1]} added positions",weight="bold")
    write(fig,.378,.078,f"{matched:,} matched positions per policy",color=SLATE,size=6.65)

    c=fig.add_axes((.750,.299,.222,.339))
    clean_axis(c)
    c.set(xlim=(0,8),ylim=(0,1.045),xticks=(0,2,4,6,8),yticks=(0,.25,.5,.75,1))
    c.yaxis.set_major_formatter(PercentFormatter(1,decimals=0))
    c.set_xlabel("Elapsed time (s)")
    c.set_ylabel("Verified completion")
    for key,_,color,mark,dash in reversed(NATIVE_METHODS):
        samples=outcomes[key]["times"]
        assert samples[-1]<8
        empirical_step(c,samples,58,8,color=color,ls=dash,lw=1.42,zorder=3)
        c.plot(samples[-1],len(samples)/58,ls="",marker=mark,color=color,mec=WHITE,mew=.5,ms=4.7,zorder=4)
    comparison_note(fig,.687,.706,f"{mean_delta:+.3f} s","Hybrid mean vs text",width=.283)
    write(fig,.691,.137,"58/58 hybrid and text · 52/58 8B",weight="bold",size=6.95)
    write(fig,.691,.078,"All tickets counted · 20 s deadline",color=SLATE,size=6.65)


def plot_scale(fig, evidence):
    summary, setup, widths=evidence
    heading(fig,.036,.340,.934,"a","Timely exact / late","128 layouts × 3 repeats per method")
    heading(fig,.375,.653,.934,"b","Empirical p95 setup","10 ms allocation")
    heading(fig,.685,.977,.934,"c","Certified gap at 200 × 20","50 ms · 48 attempts per method")

    a=fig.add_axes((.036,.204,.299,.553))
    a.set(xlim=(0,1),ylim=(-.42,6.88))
    a.axis("off")
    for group,budget in enumerate((10,50)):
        y0=6.36-group*3.49
        bar_piece(a,0,y0-.25,1,.50,BLUE_BG)
        a.text(.026,y0,f"{budget} ms",weight="bold",va="center",size=7.2,color=COBALT)
        a.text(.97,y0,"Exact / late",ha="right",va="center",size=6.8,weight="bold")
        for i,(key,label,color,mark,_) in enumerate(TIMING_METHODS):
            row=summary["by_budget_ms"][str(budget)][key]
            exact,late=row["exact_within"],row["late"]
            assert exact+late==384 and row["feasible_within"]==exact
            y=y0-.65-i*.75
            if i%2==0:
                bar_piece(a,0,y-.29,1,.58,SOFT)
            a.plot(.033,y,marker=mark,mfc=WHITE if key=="separable" else color,
                   mec=color,mew=.7,ms=3.8,linestyle="")
            a.text(.071,y,label,va="center",size=7.05)
            a.hlines(y,.522,.710,color=GRID,lw=1.35)
            a.hlines(y,.522,.522+.188*exact/80,color=color,lw=1.75,zorder=2)
            a.text(.972,y,f"{exact} / {late}",ha="right",va="center",color=color,weight="bold",size=7.1)
    write(fig,.037,.110,"Bar scale: 0–80 timely exact outcomes",size=6.5,color=SLATE)

    b=fig.add_axes((.440,.275,.211,.470))
    clean_axis(b)
    b.set(xlim=(20,219),ylim=(-.10,15),xticks=(32,64,128,200),yticks=(0,2,6,10,14))
    b.set_xlabel("Candidates per stage")
    b.set_ylabel("Setup time (ms)")
    b.axhspan(10,15,color=TERRA_BG,lw=0,zorder=0)
    b.axhline(10,color=TERRA,ls=(0,(3,2)),lw=.88,zorder=2)
    b.text(29,10.32,"Budget",color=TERRA,size=6.7,va="bottom")
    for key,_,color,mark,dash in TIMING_METHODS:
        b.plot((32,64,128,200),setup[key],color=color,marker=mark,ls=dash,lw=1.40,
               mfc="none" if key=="separable" else color,mew=.83,ms=6.2 if key=="separable" else 4.35,zorder=3)
    b.annotate(f"{setup['highs'][-1]:.2f}",(200,setup["highs"][-1]),xytext=(-7,4),textcoords="offset points",
               ha="right",color=OCHRE,weight="bold",size=7.1)
    write(fig,.377,.110,"HiGHS includes MILP construction",size=6.65,color=SLATE)

    c=fig.add_axes((.752,.275,.223,.470))
    clean_axis(c)
    c.set(xlim=(0,102),ylim=(0,1.045),xticks=(0,25,50,75,100),yticks=(0,.25,.5,.75,1))
    c.yaxis.set_major_formatter(PercentFormatter(1,decimals=0))
    c.set_xlabel("Replay-checkable gap (cells)")
    c.set_ylabel("Attempt share")
    c.axhline(.5,color=SLATE,ls=(0,(2.3,2)),lw=.65)
    for key,_,color,_,dash in TIMING_METHODS[:2]:
        observed=sorted(widths[key])
        assert len(observed)==48 and max(observed)<=102
        empirical_step(c,observed,48,102,color=color,ls=dash,lw=1.45,zorder=4)
        c.vlines(median(observed),0,.5,color=color,ls=dash,lw=.92,zorder=3)
    mid=[median(widths[key]) for key,*_ in TIMING_METHODS[:2]]
    write(fig,.689,.110,f"Medians: {mid[0]:g} / {mid[1]:g} cells",size=6.65,color=SLATE)
    method_legend(fig,.255,.035,TIMING_METHODS)


def plot_queue(fig, evidence):
    heading(fig,.036,.548,.920,"a","Exact results received by deadline","Out of 64 offered jobs per method and condition")
    heading(fig,.579,.977,.920,"b","Tail queueing at 80 jobs/s","Empirical p95, including expired jobs")
    v_rule(fig,.563,.061,.940)
    color_max=max(row["exact_at_parent_by_deadline"] for row in evidence.values()) + 2
    a=fig.add_axes((.030,.157,.528,.555))
    a.set(xlim=(-1.55,6.18),ylim=(4.17,-.63))
    a.axis("off")
    for j,(deadline,offset) in enumerate(((50,0),(200,3.24))):
        a.text(offset+1,-.44,f"{deadline} ms deadline",ha="center",color=COBALT,weight="bold",size=7.14)
        for i,(_,label,color,_,_) in enumerate(TIMING_METHODS):
            a.text(offset+i,.00,label.replace("Common-suffix","Suffix"),ha="center",color=color,weight="bold",size=6.95)
        for row,(rate,workers) in enumerate(((20,1),(20,4),(80,1),(80,4))):
            y=.66+row*.94
            if not j:
                a.text(-1.47,y,f"{rate}/s · {workers}w",va="center",size=7.05)
            for col,(key,_,_,_,_) in enumerate(TIMING_METHODS):
                x=offset+col
                n=evidence[deadline,rate,workers,key]["exact_at_parent_by_deadline"]
                clr=mpl.colors.to_hex(mpl.colormaps["Blues"](.10+.76*n/color_max))
                bar_piece(a,x-.456,y-.392,.912,.784,clr,"#CBD9EC")
                a.text(x,y,str(n),va="center",ha="center",size=7.4,weight="bold",
                       color=WHITE if n>=color_max*.83 else "#000000" if n>=color_max*.67 else INK)
    cax=fig.add_axes((.075,.091,.152,.024))
    colorbar=mpl.colorbar.ColorbarBase(cax,cmap=mpl.colors.LinearSegmentedColormap.from_list(
        "exact",mpl.colormaps["Blues"]([.10,.48,.86])),norm=mpl.colors.Normalize(0,color_max),
        orientation="horizontal",ticks=[0,color_max//2,color_max])
    colorbar.solids.set_rasterized(False)
    cax.tick_params(labelsize=6.65,length=1.9,pad=1)
    write(fig,.250,.103,"Exact / 64",size=6.75,color=SLATE)

    b=fig.add_axes((.647,.198,.302,.525))
    clean_axis(b)
    b.set(xlim=(-.38,3.38),ylim=(-7,222),xticks=(0,1,2,3),
          xticklabels=["1 worker","4 workers","1 worker","4 workers"],yticks=(0,50,100,150,200))
    b.set_ylabel("Queue wait (ms)")
    b.axvline(1.5,color=GRID,lw=.60,zorder=0)
    for start,deadline in ((0,50),(2,200)):
        b.text(start+.50,213,f"{deadline} ms",ha="center",color=INK,weight="bold",size=7.1)
        # Small horizontal method offsets separate nearly identical values.
        for j,(key,_,color,mark,dash) in enumerate(TIMING_METHODS):
            vals=[evidence[deadline,80,n,key]["queue_p95_ms"] for n in (1,4)]
            xs=[start+(j-1)*.085,start+1+(j-1)*.085]
            b.plot(xs,vals,ls=dash,color=color,lw=1.25,marker=mark,ms=4.3,mec=color,
                   mfc=WHITE if key=="separable" else color,mew=.7)
    methods=tuple((key,"Suffix" if key=="common_suffix" else label,color,mark,dash)
                  for key,label,color,mark,dash in TIMING_METHODS)
    method_legend(fig,.577,.059,methods)


def plot_reversal(fig, evidence):
    write(fig,.032,.962,"Six native OpenNHP windows",size=7.25,weight="bold")
    write(fig,.974,.962,"Shaded rows: endpoint with the 8 s nominal prior lease",size=6.96,color=TEAL,ha="right")
    rule(fig,.027,.978,.932)
    for index,panel in enumerate(evidence):
        case,title,warm,marks,events,sums=panel
        top=.884 if index==0 else .509
        heading(fig,.035,.663,top,chr(97+index),title)
        write(fig,.671,top,case,color=SLATE,weight="bold",size=7.12,ha="right")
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
            a.axhspan(y-.85,y+.85,facecolor=SOFT if i%2==0 else WHITE,
                      edgecolor=GRID,lw=.44,zorder=0)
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
                        area=6.2 if shape=="x" else 24.1 if status=="Added success" else 16.1
                        a.scatter(times,[row_y]*len(times),s=area,marker=shape,color=hue,
                                  alpha=.70 if shape=="x" else 1.,
                                  linewidths=.56 if shape=="x" else .52,
                                  edgecolors=None if shape=="x" else WHITE,zorder=3)
            row=events[key]
            a.scatter(row["first_result_ns_from_origin"]/1e9,y,marker="D",color=COBALT,
                      s=15.3,edgecolors=WHITE,linewidths=.48,zorder=6)
            request=row["second_request_ns_from_origin"]
            if request is not None:
                a.scatter(request/1e9,y,marker="v",color=OCHRE,s=19,edgecolors=WHITE,linewidths=.48,zorder=6)
            if key!="blank":
                a.text(1.012,y,f"+{sums[key]['Added success']}",ha="left",va="center",
                       transform=a.get_yaxis_transform(),color=TERRA,fontsize=7.13,weight="bold",
                       bbox={"facecolor":WHITE,"edgecolor":"none","pad":.25})
    heading(fig,.710,.975,.884,"c","Binding rank reversal","Same candidate groups")
    v_rule(fig,.698,.132,.915)
    s=fig.add_axes((.758,.310,.207,.405))
    clean_axis(s,left=False)
    s.set(xlim=(-.30,1.30),ylim=(-.13,10.1),xticks=(0,1),yticks=(0,3,6,9))
    s.set_xticks((0,1),["P06\nReport prior","P04\nDetail prior"])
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


def prepare(root):
    rq12 = root / "figure_design/tools/rq12"
    scale = root / "evidence/tsc/scale"
    queue = root / "evidence/tsc/queue_panel"
    native = root / "research/lease_revocation_upgrade/native_hybrid_transfer/runs/20261203T061542Z-7387f12c/verified.json"
    routing = load_module(root / "figure_design/tsc_polish/routing/receipts.py")
    hybrid = routing.hyb_data(json.loads(native.read_bytes()))
    scaling = load_module(scale / "draw_scale.py").figure_data(scale / "receipts.json",scale / "summary.json")
    load_module(queue / "check_queue_grid.py").replay(queue / "receipts.json",queue / "summary.json")
    qcells=json.loads((queue / "summary.json").read_bytes())["cells"]
    queue_data={(r["deadline_ms"],r["rate"],r["workers"],r["method"]):r for r in qcells}
    reversal = load_module(rq12 / "draw_lease_reversal.py").load(rq12 / "data")
    assert hybrid[1][0]==54 and hybrid[2]==(435,440) and hybrid[3]==5410
    assert [sum(hybrid[0][key]["parts"][:2]) for key,*_ in NATIVE_METHODS]==[58,58,52]
    assert len(queue_data)==24 and all(r["offered"]==64 and r["feasible_at_parent_by_deadline"]==
                                       r["exact_at_parent_by_deadline"] for r in queue_data.values())
    assert sum(len(marks) for panel in reversal for marks in panel[3].values()) == 264
    return {
        "hybrid-native-tradeoff": (plot_native, hybrid, (native,)),
        "binding-scale": (plot_scale, scaling, (scale/"receipts.json", scale/"summary.json")),
        "queue-budget": (plot_queue, queue_data, (queue/"receipts.json", queue/"summary.json")),
        "lease-reversal": (plot_reversal, reversal, (rq12/"data/native_lease_windows.jsonl",rq12/"data/lease-reversal-events.json")),
    }

def plot_ready(evidence):
    """Select the plotted measurements without raw receipts or identifiers."""
    outcomes, deltas, totals, matched, delta = evidence["hybrid-native-tradeoff"][1]
    scale, setup, widths = evidence["binding-scale"][1]
    queue = evidence["queue-budget"][1]
    trace = evidence["lease-reversal"][1]
    return {
        "schema": "tsc-s5-s8-plot-data-v1",
        "hybrid": {
            "outcomes": {
                key: {field: row[field] for field in ("parts", "calls", "times")}
                for key, row in outcomes.items()
            },
            "paired_counts": sorted(deltas.items()), "added_totals": totals,
            "matched": matched, "mean_elapsed_difference_s": delta,
        },
        "scale": {
            "by_budget_ms": {
                str(b): {
                    key: {field: scale["by_budget_ms"][str(b)][key][field]
                          for field in ("exact_within", "late", "feasible_within")}
                    for key,*_ in TIMING_METHODS
                }
                for b in (10, 50)
            },
            "empirical_setup_p95_ms": setup,
            "replay_checkable_gaps": widths,
        },
        "queue": [
            {
                "deadline_ms": deadline, "jobs_per_s": rate, "workers": worker,
                "method": key, "exact_by_deadline": r["exact_at_parent_by_deadline"],
                "queue_p95_ms": r["queue_p95_ms"],
            } for (deadline,rate,worker,key),r in sorted(queue.items())
        ],
        "reversal": [
            {
                "condition": condition, "label": label, "prior_endpoint": prior,
                "probes": {
                    arm: [[endpoint, row[1], row[3]] for (_,endpoint),row in group.items()]
                    for arm,group in marks.items()
                },
                "events": {
                    arm: {field: data[field] for field in
                          ("first_result_ns_from_origin", "second_request_ns_from_origin")}
                    for arm,data in events.items()
                },
            } for condition,label,prior,marks,events,_ in trace
        ],
    }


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
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--archive", type=Path, help="Unpacked editable manuscript root")
    source.add_argument("--plot-data", type=Path, help="De-identified plot-ready JSON")
    parser.add_argument("--write-plot-data", type=Path, help="Export plot-only measurements from --archive")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--preview", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    if args.preview:
        args.preview.mkdir(parents=True,exist_ok=True)
    evidence = prepare(args.archive) if args.archive else prepare_plot_data(args.plot_data)
    if args.write_plot_data:
        if not args.archive:
            parser.error("--write-plot-data requires --archive")
        args.write_plot_data.write_text(json.dumps(plot_ready(evidence),indent=2)+"\n")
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
