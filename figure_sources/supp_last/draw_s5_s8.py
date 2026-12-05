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

INK, SLATE, GRID = "#182535", "#586674", "#CBD4DC"
COBALT, TEAL, TERRA, VIOLET = "#235A73", "#17665E", "#A64B34", "#61557F"
WHITE, SOFT, BLUE_BG, TEAL_BG, TERRA_BG = "#FFFFFF", "#F3F6F8", "#EAF2F6", "#EAF3EF", "#F8EEEA"
WIDTH = 7.05
HEIGHTS = {
    "hybrid-native-tradeoff": 2.90,
    "binding-scale": 2.70,
    "queue-budget": 2.48,
    "lease-reversal": 3.25,
}
STYLE = {
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"], "font.size": 8, "text.color": INK,
    "axes.labelcolor": INK, "xtick.color": SLATE, "ytick.color": SLATE,
    "axes.edgecolor": GRID, "axes.unicode_minus": True, "pdf.fonttype": 42,
    "svg.fonttype": "none", "svg.hashsalt": "opennhp-tsc-supplement-s5s8-print",
    "savefig.facecolor": WHITE, "figure.facecolor": WHITE, "hatch.linewidth": .48,
}
TIMING_METHODS = (
    ("common_suffix", "Common-suffix", COBALT, "o", "-"),
    ("separable", "Separable", SLATE, "s", (0, (4, 2))),
    ("highs", "HiGHS", VIOLET, "^", (0, (1.4, 1.8))),
)
NATIVE_METHODS = (
    ("hybrid", "Hybrid", COBALT, "D", "-"),
    ("supervised", "Calibrated text", SLATE, "o", (0, (4, 2))),
    ("llm", "Qwen3-8B only", VIOLET, "^", (0, (1.4, 1.7))),
)
ARMS = (
    ("blank", "Omission", SLATE), ("force_report", "Report", COBALT),
    ("force_detail", "Detail", VIOLET),
)
PROBES = (
    ("Timeout", "x", "#85919C", "Timeout"),
    ("Success in omission", "o", TEAL, "Reached in omission"),
    ("Added success", "s", TERRA, "Execution-only success"),
    ("Omission-only success", "^", SLATE, "Omission only"),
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


def write(fig, x, y, text, *, size=7.6, color=INK, weight="normal", ha="left", va="center"):
    return fig.text(x, y, text, size=size, color=color, weight=weight, ha=ha, va=va)


def rule(fig, x0, x1, y, color=GRID, lw=.65):
    fig.add_artist(Line2D([x0, x1], [y, y], transform=fig.transFigure, color=color, lw=lw))


def heading(fig, left, right, top, letter, title, context=""):
    write(fig, left, top, letter, size=9, weight="bold", color=COBALT)
    write(fig, left+.027, top, title, size=9.2, weight="bold")
    if context:
        write(fig, left, top-.069, context, size=7.75, color=SLATE)
        rule(fig,left,right,top-.115)


def clean_axis(ax, which="y", *, left=True):
    for name in ("top", "right"):
        ax.spines[name].set_visible(False)
    ax.spines["left"].set_visible(left)
    for name in ("left", "bottom"):
        ax.spines[name].set_color(SLATE)
        ax.spines[name].set_linewidth(.55)
    ax.set_axisbelow(True)
    ax.grid(axis=which, color=GRID, linewidth=.52)
    ax.tick_params(axis="both", length=2.4, width=.55, color=SLATE,
                   labelcolor=INK, pad=2.2, labelsize=7.7)
    ax.xaxis.label.set_size(7.8)
    ax.yaxis.label.set_size(7.8)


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
               fontsize=7.6, handlelength=1.7, handletextpad=.4,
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


def write_probe_key(fig, marks):
    handles = [
        Line2D([], [], label=label, marker=mark, linestyle="none", color=color,
               markersize=4.3, markeredgewidth=.75)
        for label, mark, color in marks
    ]
    fig.legend(handles=handles, ncol=len(handles), frameon=False,
               loc="lower center", bbox_to_anchor=(.50,.005), fontsize=7.6,
               handlelength=.75, handletextpad=.36, columnspacing=1.03)


def plot_native(fig, evidence):
    outcomes, deltas, totals, matched, mean_delta = evidence
    heading(fig,.024,.344,.946,"a","Receipt outcome by policy","58 planned tickets per policy")
    heading(fig,.373,.661,.946,"b","Paired added reachability","Hybrid minus calibrated text")
    heading(fig,.705,.976,.946,"c","Receipt completion over time","Includes model inference")

    a = fig.add_axes((.021,.165,.329,.605))
    a.set(xlim=(0,1),ylim=(0,1))
    a.axis("off")
    fields = (("First\nread",.395),("Bundle\nread",.542),("No\nreceipt",.691),
              ("Unres.",.837),("8B\ncalls",.962))
    for label,x in fields:
        a.text(x,.946,label,ha="center",va="center",size=7.7,color=SLATE)
    a.hlines(.847,.015,.99,color=GRID,lw=.72)
    for i,(key,_,color,mark,_) in enumerate(NATIVE_METHODS):
        counts = outcomes[key]["parts"]
        assert sum(counts)==58
        y=.724-i*.24
        completed=sum(counts[:2])
        a.hlines(y-.127,.015,.99,color=GRID,lw=.55)
        a.plot(.029,y+.039,marker=mark,mfc=color,mec=color,ls="none",ms=4.0)
        a.text(.069,y+.039,{"hybrid":"Hybrid","supervised":"Text","llm":"8B only"}[key],
               size=8.0,weight="bold",va="center")
        a.text(.069,y-.051,f"{completed}/58 done",color=SLATE,size=7.65,va="center")
        values=(*counts,outcomes[key]["calls"])
        for j,(value,(_,x)) in enumerate(zip(values,fields,strict=True)):
            color_cell = BLUE_BG if j==0 else TEAL_BG if j==1 else TERRA_BG if j==2 else SOFT
            face = color_cell if value and j<4 else WHITE
            if face != WHITE:
                bar_piece(a,x-.056,y-.077,.112,.154,face,GRID,hatch="///" if j==3 else None)
            a.text(x,y,str(value),ha="center",va="center",size=8.4,
                   weight="bold" if value else "normal",color=INK if value else SLATE)
    write(fig,.024,.080,"Done = first read + bundle",size=7.6,color=SLATE)

    direction=(sum(n for d,n in deltas.items() if d<0),deltas[0],
               sum(n for d,n in deltas.items() if d>0))
    for i,(label,n,hue) in enumerate(zip(("Fewer","Tied","More"),direction,(TEAL,SLATE,TERRA),strict=True)):
        x=.417+.102*i
        write(fig,x,.758,str(n),weight="bold",size=10.0,color=hue,ha="center")
        write(fig,x,.703,label,size=7.6,color=INK,ha="center")
    b=fig.add_axes((.416,.295,.228,.332))
    clean_axis(b,which="y",left=True)
    b.set(xlim=(-11.1,3.27),ylim=(.54,2.45),xticks=(-10,-5,0,2),yticks=(1,2))
    b.axvspan(-11.1,0,color=TEAL_BG,lw=0,zorder=0)
    b.axvspan(0,3.27,color=TERRA_BG,lw=0,zorder=0)
    b.axvline(0,color=SLATE,lw=.73,ls=(0,(3,2)))
    b.set_xlabel("Added positions per ticket",labelpad=2.5)
    b.set_ylabel("Tickets",labelpad=2)
    for value,count in sorted(deltas.items()):
        if value:
            hue=TEAL if value<0 else TERRA
            b.scatter([value]*count,range(1,count+1),color=hue,s=29,
                      marker="o" if value<0 else "^",edgecolors=WHITE,linewidths=.6,zorder=4)
    write(fig,.372,.153,f"{totals[0]} hybrid vs {totals[1]} text",weight="bold",size=8.1)
    write(fig,.372,.098,f"{matched:,} matched positions per policy",size=7.6,color=SLATE)

    c=fig.add_axes((.752,.295,.217,.433))
    clean_axis(c)
    c.set(xlim=(0,8),ylim=(0,1.045),xticks=(0,2,4,6,8),yticks=(0,.25,.5,.75,1))
    c.yaxis.set_major_formatter(PercentFormatter(1,decimals=0))
    c.set_xlabel("End-to-end time (s)",labelpad=2.5)
    c.set_ylabel("All planned tickets",labelpad=3)
    for key,_,color,mark,dash in reversed(NATIVE_METHODS):
        samples=outcomes[key]["times"]
        assert max(samples)<8 and len(samples)==sum(outcomes[key]["parts"][:2])
        empirical_step(c,samples,58,8,color=color,ls=dash,lw=1.55,zorder=3)
        c.plot(max(samples),len(samples)/58,ls="",marker=mark,color=color,mec=WHITE,mew=.5,ms=4.7,zorder=4)
    write(fig,.705,.154,f"Hybrid mean {mean_delta:+.3f} s vs text",size=7.7,weight="bold")
    write(fig,.705,.098,"20 s task deadline",size=7.6,color=SLATE)
    method_legend(fig,.229,.025,NATIVE_METHODS)


def plot_scale(fig, evidence):
    summary, setup, widths = evidence
    heading(fig,.024,.350,.950,"a","Exact returns by deadline","384 attempts per method and budget")
    heading(fig,.391,.665,.950,"b","Setup time by width","Empirical p95 at 10 ms")
    heading(fig,.705,.976,.950,"c","Certified gap distribution","200 candidates × 20 stages · 50 ms")

    a=fig.add_axes((.123,.241,.161,.478))
    clean_axis(a,"x",left=False)
    a.set(xlim=(0,79),ylim=(5.64,-.61),xticks=(0,20,40,60),yticks=())
    a.set_xlabel("On-time exact count",labelpad=3.5)
    for row,budget in enumerate((10,50)):
        a.axhspan(row*3-.44,row*3+2.42,color=SOFT if row else BLUE_BG,lw=0,zorder=0)
        a.text(-.36,row*3+1,f"{budget} ms",ha="right",va="center",
               transform=a.get_yaxis_transform(),weight="bold",size=8.0)
        for i,(key,_,color,mark,dash) in enumerate(TIMING_METHODS):
            n=summary["by_budget_ms"][str(budget)][key]["exact_within"]
            late=summary["by_budget_ms"][str(budget)][key]["late"]
            assert n+late==384 and summary["by_budget_ms"][str(budget)][key]["feasible_within"]==n
            y=row*3+i
            a.hlines(y,0,n,color=color,linewidth=1.45,ls=dash,zorder=2)
            a.plot(n,y,marker=mark,mfc=WHITE if key=="separable" else color,mec=color,mew=.74,
                   ms=4.8,ls="none",clip_on=False,zorder=4)
            a.text(1.08,y,f"{n:>2} / {late}",transform=a.get_yaxis_transform(),
                   size=7.8,va="center",ha="left")
    write(fig,.300,.773,"Exact / late",size=7.6,color=SLATE)
    a.axhline(2.52,color=GRID,lw=.62)

    b=fig.add_axes((.439,.242,.220,.469))
    clean_axis(b)
    b.set(xlim=(22,222),xticks=(32,64,128,200),ylim=(.12,20))
    b.set_yscale("log")
    b.set_yticks((.2,.5,1,2,5,10),["0.2","0.5","1","2","5","10"])
    b.set_xlabel("Candidates per stage",labelpad=3.5)
    b.set_ylabel("Setup time (ms)",labelpad=3)
    b.axhspan(10,20,color=TERRA_BG,lw=0,zorder=0)
    b.axhline(10,color=TERRA,ls=(0,(3,2)),lw=.84,zorder=2)
    b.text(27,10.4,"10 ms budget",color=TERRA,size=7.6,va="bottom")
    # Retain both marker shapes when the paired p95 values almost coincide.
    for key,_,color,mark,dash in reversed(TIMING_METHODS):
        assert all(v>0 for v in setup[key])
        b.plot((32,64,128,200),setup[key],color=color,marker=mark,ls=dash,lw=1.12,
               mfc=WHITE if key=="separable" else color,mew=.78,ms=6.1 if key=="separable" else 4.2,zorder=3)
    write(fig,.391,.086,"HiGHS includes model construction",size=7.65,color=SLATE)

    c=fig.add_axes((.757,.242,.211,.469))
    clean_axis(c)
    c.set(xlim=(0,101),ylim=(0,1.045),xticks=(0,25,50,75,100),yticks=(0,.25,.5,.75,1))
    c.yaxis.set_major_formatter(PercentFormatter(1,decimals=0))
    c.set_xlabel("Certified gap (cells)",labelpad=3.5)
    c.set_ylabel("Attempt share",labelpad=3)
    c.axhline(.5,color=SLATE,ls=(0,(2,2)),lw=.7)
    medians=[]
    for key,_,color,mark,dash in TIMING_METHODS[:2]:
        observed=sorted(widths[key])
        assert len(observed)==48 and max(observed)<=101
        empirical_step(c,observed,48,101,color=color,ls=dash,lw=1.55,zorder=3)
        m=median(observed)
        medians.append(m)
        c.vlines(m,0,.5,color=color,ls=dash,lw=.85,zorder=2)
        c.plot(m,.5,marker=mark,mfc=WHITE,mec=color,mew=.73,ms=4.2,zorder=5)
    write(fig,.706,.086,f"Medians {medians[0]:g} / {medians[1]:g} cells · n = 48 each",size=7.65,color=SLATE)
    method_legend(fig,.226,.023,TIMING_METHODS)


def plot_queue(fig, evidence):
    heading(fig,.023,.538,.945,"a","Exact results delivered on time","Same 64 offered jobs per method and condition")
    heading(fig,.571,.977,.945,"b","p95 queue wait at 80 jobs/s","Scheduled release to worker entry")

    a=fig.add_axes((.024,.126,.522,.648))
    a.set(xlim=(-2.12,6.1),ylim=(4.1,-.77))
    a.axis("off")
    methods=tuple((key,{"common_suffix":"Suffix","separable":"Separable","highs":"HiGHS"}[key],hue,mark,dash)
                  for key,_,hue,mark,dash in TIMING_METHODS)
    for deadline,offset in ((50,0),(200,3.17)):
        a.add_patch(Rectangle((offset-.47,-.66),2.94,.41,fc=SOFT,ec=GRID,lw=.6))
        a.text(offset+1,-.456,f"{deadline} ms deadline",ha="center",weight="bold",size=8.2,va="center")
        for j,(_,label,color,_,_) in enumerate(methods):
            a.text(offset+j,-.01,label,ha="center",va="center",size=7.65,color=color,weight="bold")
    a.text(-1.76,-.015,"Jobs/s",ha="center",va="center",size=7.6,color=SLATE)
    a.text(-.87,-.015,"Workers",ha="center",va="center",size=7.6,color=SLATE)
    a.hlines([.262,2.15],-2.07,5.66,color=GRID,lw=.73)
    for i,(rate,workers) in enumerate(((20,1),(20,4),(80,1),(80,4))):
        y=.65+i*.936
        a.text(-1.76,y,str(rate),ha="center",va="center",size=8.1,
               weight="bold" if i in (0,2) else "normal")
        a.text(-.87,y,str(workers),ha="center",va="center",size=8.1)
        for deadline,offset in ((50,0),(200,3.17)):
            for j,(key,_,color,_,_) in enumerate(methods):
                n=evidence[deadline,rate,workers,key]["exact_at_parent_by_deadline"]
                assert 0<=n<=64
                x=offset+j
                bar_piece(a,x-.437,y-.30,.874,.61,SOFT,GRID)
                if n:
                    bar_piece(a,x-.437,y+.204,.874*n/64,.104,color)
                a.text(x,y-.025,str(n),va="center",ha="center",size=8.35,weight="bold")
    write(fig,.024,.067,"Cell counts and bar lengths use denominator 64",size=7.655,color=SLATE)

    for i,deadline in enumerate((50,200)):
        b=fig.add_axes((.644,.500-i*.288,.310,.206))
        clean_axis(b,"x",left=False)
        b.set(xlim=(0,217),ylim=(-.25,1.26),xticks=(0,50,100,150,200))
        b.set_yticks((0,1),["1 worker","4 workers"])
        b.tick_params(axis="y",length=0,pad=3.7)
        b.tick_params(axis="x",labelbottom=i==1,bottom=i==1)
        b.spines["bottom"].set_visible(i==1)
        b.axvspan(deadline,217,color=TERRA_BG,lw=0,zorder=0)
        b.axvline(deadline,color=TERRA,lw=.81,ls=(0,(3,2)),zorder=1)
        if i==1:
            b.set_xlabel("Queue wait (ms)",labelpad=2.8)
        write(fig,.644,.736-i*.286,f"{deadline} ms deadline",weight="bold",size=8.0)
        for j,(key,_,color,mark,_) in enumerate(methods):
            vals=[evidence[deadline,80,n,key]["queue_p95_ms"] for n in (1,4)]
            b.plot(vals,[0+(j-1)*.17,1+(j-1)*.17],ls="none",color=color,marker=mark,
                   ms=4.6,mec=color,mfc=WHITE if key=="separable" else color,mew=.76,zorder=3)
    method_legend(fig,.570,.057,methods)


def plot_reversal(fig, evidence):
    write(fig,.024,.972,"Probe records by route and endpoint",size=8.0,weight="bold")
    write(fig,.976,.972,"Shaded row: endpoint with the prior lease (8 s nominal)",size=7.65,ha="right",color=SLATE)
    rule(fig,.024,.976,.946,lw=.70)
    for index,(case,title,warm,marks,events,sums) in enumerate(evidence):
        top=.908 if index==0 else .517
        heading(fig,.024,.700,top,chr(97+index),title)
        write(fig,.693,top,case,size=8.0,ha="right",weight="bold",color=SLATE)
        bottom=.582 if index==0 else .191
        a=fig.add_axes((.197,bottom,.446,.276))
        clean_axis(a,"x",left=False)
        a.set(xlim=(0,22.5),ylim=(-.48,6.13),yticks=(),xticks=(0,4,8,12,16,20,22))
        a.tick_params(axis="x",bottom=index==1,labelbottom=index==1)
        a.spines["bottom"].set_visible(index==1)
        if index==1:
            a.set_xlabel("Actual probe start from window origin (s)",labelpad=3)
        for i,(key,name,color) in enumerate(ARMS):
            y=5.0-2.06*i
            a.hlines([y-.89,y+.89],0,22.5,color=GRID,lw=.44,zorder=1)
            a.text(-.382,y,name,color=color,fontsize=7.8,fontweight="bold",
                   va="center",transform=a.get_yaxis_transform())
            for endpoint,offset in (("shared",.43),("extra",-.43)):
                row_y=y+offset
                if endpoint==warm:
                    a.axhspan(row_y-.35,row_y+.35,color=TEAL_BG,lw=0,zorder=0)
                    a.vlines(0,row_y-.35,row_y+.35,color=TEAL,lw=1.22)
                label={"shared":"Report aux.","extra":"Detail aux."}[endpoint]
                a.text(-.027,row_y,label,color=INK,fontsize=7.652,
                       fontweight="bold" if endpoint==warm else "normal",
                       ha="right",va="center",transform=a.get_yaxis_transform())
                for status,shape,hue,_ in PROBES:
                    times = [record[1]/1e9 for pos,record in marks[key].items()
                             if pos[1]==endpoint and record[3]==status]
                    if times:
                        area=6.2 if shape=="x" else 20 if status=="Added success" else 16.2
                        a.scatter(times,[row_y]*len(times),s=area,marker=shape,color=hue,
                                  alpha=.62 if shape=="x" else 1.,
                                  linewidths=.50 if shape=="x" else .46,
                                  edgecolors=None if shape=="x" else WHITE,zorder=3)
            row=events[key]
            a.scatter(row["first_result_ns_from_origin"]/1e9,y,marker="D",color=COBALT,
                      s=13,edgecolors=WHITE,linewidths=.50,zorder=6)
            request = row["second_request_ns_from_origin"]
            if request is not None:
                a.scatter(request/1e9,y,marker="v",color=VIOLET,s=16,edgecolors=WHITE,linewidths=.49,zorder=6)
            a.text(1.042,y,f"+{sums[key]['Added success']}" if key!="blank" else "—",ha="left",va="center",
                   transform=a.get_yaxis_transform(),color=TERRA if key!="blank" else SLATE,
                   fontsize=8.1,weight="bold" if key!="blank" else "normal")
        write(fig,.670,top-.045,"Added",size=7.65,color=SLATE)

    heading(fig,.729,.976,.908,"c","Binding rank reverses","44 matched slots per route")
    s=fig.add_axes((.782,.298,.177,.445))
    clean_axis(s)
    s.set(xlim=(-.38,1.38),ylim=(-.18,10.1),yticks=(0,3,6,9))
    s.set_xticks((0,1),["P06\nReport prior","P04\nDetail prior"])
    s.set_ylabel("Added positions",labelpad=3)
    s.axhspan(2.62,3.38,color=SOFT,lw=0,zorder=0)
    styles=(
        ("force_report","Report",COBALT,"o","-"),
        ("force_detail","Detail",VIOLET,"D",(0,(3.4,1.8))),
    )
    for key,_,color,mark,dash in styles:
        counts=[case[-1][key]["Added success"] for case in evidence]
        s.plot((0,1),counts,color=color,ls=dash,lw=1.4,marker=mark,ms=5.1,
               mec=WHITE,mew=.6,zorder=4)
        for x,n in enumerate(counts):
            s.annotate(str(n),(x,n),xytext=(-8 if x==0 else 8,0),textcoords="offset points",
                       ha="right" if x==0 else "left",va="center",color=INK,weight="bold",size=8.0)
    method_legend(fig,.753,.133,styles)
    used={r[3] for case in evidence for arm in case[3].values() for r in arm.values()}
    keys=[(label,shape,color) for status,shape,color,label in PROBES if status in used]
    keys.extend((("First read ends","D",COBALT),("Second action starts","v",VIOLET)))
    write_probe_key(fig,keys)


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

