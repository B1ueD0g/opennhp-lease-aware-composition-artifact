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

INK, SLATE, GRID = "#172635", "#68778B", "#DDE5ED"
COBALT, TEAL, TERRA, VIOLET, OCHRE = "#25466A", "#28796E", "#B75D3F", "#766593", "#A27A37"
WHITE, SOFT, BLUE_BG, TEAL_BG, TERRA_BG = "#FFFFFF", "#F2F6F9", "#E9F0F6", "#E8F3EF", "#F8EEEA"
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
    ("First read", INK, INK, None),
    ("Bundle", BLUE_BG, INK, "///"),
    ("Incomplete", TERRA_BG, TERRA, "xx"),
    ("Unresolved", WHITE, SLATE, ".."),
)
PROBES = (
    ("Timeout", "x", "#85919C", "Timeout"),
    ("Success in omission", "o", TEAL, "Reached in omission"),
    ("Added success", "s", TERRA, "Added reachability"),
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


def write(fig, x, y, text, *, size=7.3, color=INK, weight="normal", ha="left", va="center"):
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
    heading(fig,.031,.336,.930,"a","Verified outcomes","58 planned native tickets per policy")
    heading(fig,.363,.646,.930,"b","Paired exposure change","Hybrid minus calibrated text")
    heading(fig,.697,.977,.930,"c","Verified completion","Elapsed time includes inference")

    a = fig.add_axes((.031,.238,.292,.531))
    a.set(xlim=(0,58), ylim=(2.52,-.58))
    a.axis("off")
    for i,(key,name,color,mark,_) in enumerate(NATIVE_METHODS):
        counts = outcomes[key]["parts"]
        a.plot(.80,i-.324,ls="",marker=mark,color=color,ms=4.6)
        a.text(3.0,i-.324,name,va="center",size=8.1,color=INK,weight="bold")
        a.text(58,i-.324,f"{sum(counts[:2])}/58",va="center",ha="right",size=8.4,weight="bold")
        x = 0
        for j,n in enumerate(counts):
            if not n:
                continue
            _,fill,edge,hatch = READS[j]
            bar_piece(a,x,i-.115,n,.315,color if not j else fill,WHITE if not j else edge,hatch)
            if n>=5:
                a.text(x+n/2,i+.044,str(n),ha="center",va="center",weight="bold",
                       color=WHITE if not j else INK,size=7.2)
            x += n
        label = f"{outcomes[key]['calls']} model calls"
        if counts[3]:
            label += f" · {counts[3]} unresolved"
        a.text(0,i+.342,label,va="center",size=7.4,color=INK)
    for (label,fill,edge,hatch),(x,y) in zip(
        READS,((.031,.161),(.171,.161),(.031,.101),(.171,.101)),strict=True
    ):
        fig.add_artist(Rectangle((x,y-.011),.013,.022,transform=fig.transFigure,
                                 facecolor=fill,edgecolor=edge,linewidth=.55,hatch=hatch))
        write(fig,x+.020,y,label,size=7.5)

    b = fig.add_axes((.399,.278,.240,.332))
    b.set(xlim=(-11.5,3.5),ylim=(.65,2.46),xticks=(-10,-5,0,1,2),yticks=(1,2))
    clean_axis(b,left=False)
    b.axvspan(-11.5,0,color=TEAL_BG,lw=0,alpha=.88,zorder=0)
    b.axvspan(0,3.48,color=TERRA_BG,lw=0,zorder=0)
    b.axvline(0,color=SLATE,lw=.98,ls=(0,(3,2)))
    b.set_xlabel("Added positions per ticket")
    b.set_ylabel("Tickets (stacked)",labelpad=3)
    for value,count in sorted(deltas.items()):
        if value:
            hue = TEAL if value<0 else TERRA
            b.scatter([value]*count,range(1,count+1),color=hue,s=32,marker="o" if value<0 else "^",
                      edgecolors=WHITE,linewidths=.66,zorder=5,clip_on=False)
    direction=(sum(count for delta,count in deltas.items() if delta<0),deltas[0],
               sum(count for delta,count in deltas.items() if delta>0))
    for i,(label,n,hue) in enumerate(zip(("Fewer","Tied","More"),direction,(TEAL,SLATE,TERRA),strict=True)):
        x=.386+.107*i
        write(fig,x,.741,str(n),weight="bold",size=10.4,color=hue,ha="center")
        write(fig,x,.686,label,size=7.5,color=INK,ha="center")
    write(fig,.367,.142,f"Added: hybrid {totals[0]} · text {totals[1]}",weight="bold",size=8)
    write(fig,.367,.084,f"{matched:,} matched positions per policy",size=7.45)

    c = fig.add_axes((.749,.281,.223,.400))
    clean_axis(c)
    c.set(xlim=(0,8),ylim=(0,1.045),xticks=(0,2,4,6,8),yticks=(0,.25,.5,.75,1))
    c.yaxis.set_major_formatter(PercentFormatter(1,decimals=0))
    c.set_xlabel("Elapsed time (s)")
    c.set_ylabel("Verified ticket share",labelpad=4)
    for key,_,color,mark,dash in reversed(NATIVE_METHODS):
        samples = outcomes[key]["times"]
        assert samples[-1]<8
        empirical_step(c,samples,58,8,color=color,ls=dash,lw=1.55,zorder=3)
        c.plot(samples[-1],len(samples)/58,ls="",marker=mark,color=color,mec=WHITE,mew=.5,ms=4.8,zorder=4)
    write(fig,.698,.736,f"{mean_delta:+.3f} s",weight="bold",size=8.8,color=COBALT)
    write(fig,.973,.736,"Hybrid mean vs text",ha="right",size=7.6)
    write(fig,.697,.142,"58/58 hybrid and text · 52/58 8B",weight="bold",size=7.65)
    write(fig,.697,.086,"All planned tickets · 20 s deadline",size=7.45)


def plot_scale(fig, evidence):
    summary, setup, widths = evidence
    heading(fig,.031,.344,.934,"a","Timely exact and late returns","384 attempts per method and budget")
    heading(fig,.371,.656,.934,"b","Empirical setup p95","10 ms allocation")
    heading(fig,.693,.976,.934,"c","Certified gap at 200 × 20","50 ms · 48 attempts per pruning method")

    a = fig.add_axes((.043,.222,.237,.525))
    clean_axis(a,"x",left=False)
    a.set(xlim=(0,22),ylim=(.44,7.06),xticks=(0,5,10,15,20),yticks=())
    a.xaxis.set_major_formatter(PercentFormatter(100,decimals=0))
    a.set_xlabel("On-time exact share of attempts",labelpad=3.5)
    for group,budget in enumerate((10,50)):
        base_y = 6.05-group*3.15
        a.axhspan(base_y-2.06,base_y+.35,color=BLUE_BG if group==0 else SOFT,lw=0,zorder=0)
        a.text(2,base_y+.62,f"{budget} ms",weight="bold",va="center",size=8.35)
        for i,(key,_,color,mark,dash) in enumerate(TIMING_METHODS):
            row = summary["by_budget_ms"][str(budget)][key]
            exact,late = row["exact_within"],row["late"]
            assert exact+late==384 and row["feasible_within"]==exact
            y = base_y-i*.82
            pct=100*exact/384
            a.barh(y,pct,height=.40,color=color if key=="common_suffix" else SOFT,
                   edgecolor=color,linewidth=.65,hatch={"common_suffix":"","separable":"//","highs":"..."}[key],zorder=3)
            a.plot(pct,y,marker=mark,mfc=WHITE if key=="separable" else color,
                   mec=color,mew=.82,ms=4.75,linestyle="",zorder=4,clip_on=False)
            a.text(22.6,y,f"{exact} / {late}",ha="left",va="center",color=INK,weight="bold",size=7.55,clip_on=False)
    write(fig,.294,.785,"Exact / late",ha="left",size=7.5)

    b = fig.add_axes((.423,.255,.232,.482))
    clean_axis(b)
    b.set(xlim=(20,221),ylim=(-.10,14.5),xticks=(32,64,128,200),yticks=(0,2,6,10,14))
    b.set_xlabel("Candidates per stage")
    b.set_ylabel("Setup time (ms)")
    b.axhspan(10,14.5,color=TERRA_BG,lw=0,zorder=0)
    b.axvspan(192,208,color=BLUE_BG,lw=0,zorder=0)
    b.axhline(10,color=TERRA,ls=(0,(3,2)),lw=.88,zorder=2)
    b.text(30,10.37,"10 ms budget",color=INK,size=7.65,va="bottom")
    for key,_,color,mark,dash in TIMING_METHODS:
        b.plot((32,64,128,200),setup[key],color=color,marker=mark,ls=dash,lw=1.55,
               mfc="none" if key=="separable" else color,mew=.82,ms=5.8 if key=="separable" else 4.6,zorder=3)
    b.annotate(f"{setup['highs'][-1]:.2f}",(200,setup["highs"][-1]),xytext=(-7,2),textcoords="offset points",
               ha="right",color=INK,weight="bold",size=7.8)
    write(fig,.375,.105,"HiGHS setup includes MILP construction",size=7.45)

    c = fig.add_axes((.745,.255,.220,.482))
    clean_axis(c)
    c.set(xlim=(0,102),ylim=(0,1.045),xticks=(0,25,50,75,100),yticks=(0,.25,.5,.75,1))
    c.yaxis.set_major_formatter(PercentFormatter(1,decimals=0))
    c.set_xlabel("Certified gap (cells)")
    c.set_ylabel("Attempt share")
    c.axhline(.5,color=SLATE,ls=(0,(2.3,2)),lw=.78)
    for key,_,color,mark,dash in TIMING_METHODS[:2]:
        observed = sorted(widths[key])
        assert len(observed)==48 and max(observed)<=102
        empirical_step(c,observed,48,102,color=color,ls=dash,lw=1.55,zorder=4)
        m = median(observed)
        c.vlines(m,0,.5,color=color,ls=dash,lw=.9,zorder=3)
        c.plot(m,.5,marker=mark,mfc=WHITE,mec=color,mew=.72,ms=3.2,zorder=5)
    mid = [median(widths[key]) for key,*_ in TIMING_METHODS[:2]]
    write(fig,.700,.104,f"Medians: {mid[0]:g} / {mid[1]:g} cells",size=7.45)
    method_legend(fig,.270,.046,TIMING_METHODS)


def plot_queue(fig, evidence):
    heading(fig,.031,.547,.934,"a","Exact results by deadline","64 offered jobs per method and condition")
    heading(fig,.582,.977,.934,"b","Tail queue wait at 80 jobs/s","Release to worker entry · empirical p95")

    a = fig.add_axes((.026,.129,.527,.627))
    a.set(xlim=(-2.02,6.24),ylim=(4.17,-.71))
    a.axis("off")
    for deadline,offset in ((50,0),(200,3.21)):
        a.text(offset+1,-.48,f"{deadline} ms deadline",ha="center",weight="bold",size=8.15)
        for j,(_,label,color,_,_) in enumerate(TIMING_METHODS):
            title = "Suffix" if label=="Common-suffix" else label
            a.text(offset+j,-.005,title,ha="center",va="center",size=7.4,color=color,weight="bold")
        if not offset:
            a.text(-1.76,-.005,"Jobs/s",ha="center",va="center",size=7.1)
            a.text(-.87,-.005,"Workers",ha="center",va="center",size=7.1)
        for row,(rate,workers) in enumerate(((20,1),(20,4),(80,1),(80,4))):
            y = .63+row*.99
            if not offset:
                a.text(-1.76,y-.075,str(rate),ha="center",va="center",size=7.7)
                a.text(-.87,y-.075,str(workers),ha="center",va="center",size=7.7)
            for j,(key,_,color,_,_) in enumerate(TIMING_METHODS):
                x = offset+j
                record = evidence[deadline,rate,workers,key]
                n = record["exact_at_parent_by_deadline"]
                assert 0 <= n <= 64
                bar_piece(a,x-.455,y-.398,.91,.760,BLUE_BG if row%2==0 else SOFT)
                a.text(x,y-.075,str(n),va="center",ha="center",size=8.66,weight="bold")
                a.hlines(y+.177,x-.354,x+.354,color=GRID,lw=1.35)
                a.hlines(y+.177,x-.354,x-.354+.708*n/64,color=color,lw=1.2)
                a.plot(x-.354+.708*n/64,y+.177,marker=TIMING_METHODS[j][3],ls="none",
                       color=color,mfc=WHITE if key=="separable" else color,mew=.55,ms=2.52)
    write(fig,.032,.064,"Filled length = exact returns / 64",size=7.6)

    for col,deadline in enumerate((50,200)):
        b = fig.add_axes((.641+col*.172,.263,.137,.458))
        clean_axis(b,left=col==0)
        b.set(xlim=(-.34,1.34),ylim=(0,220),xticks=(0,1),
              xticklabels=("1 worker","4 workers"),yticks=(0,50,100,150,200))
        b.tick_params(axis="y",labelleft=col==0,left=col==0)
        b.axhspan(deadline,220,color=TERRA_BG,lw=0,alpha=.74,zorder=0)
        b.axhline(deadline,color=TERRA,lw=.78,ls=(0,(2,2)),zorder=1)
        if col==0:
            b.set_ylabel("Queue wait (ms)")
        write(fig,.710+col*.172,.769,f"{deadline} ms deadline",weight="bold",size=8,ha="center")
        for j,(key,_,color,mark,dash) in enumerate(TIMING_METHODS):
            vals = [evidence[deadline,80,n,key]["queue_p95_ms"] for n in (1,4)]
            dx = (j-1)*.077
            b.plot([0+dx,1+dx],vals,ls=dash,color=color,lw=1.50,marker=mark,ms=4.55,
                   mec=color,mfc=WHITE if key=="separable" else color,mew=.74,zorder=3)
    methods = tuple((key,"Suffix" if key=="common_suffix" else label,color,mark,dash)
                    for key,label,color,mark,dash in TIMING_METHODS)
    method_legend(fig,.584,.064,methods)


def plot_reversal(fig, evidence):
    write(fig,.029,.971,"Six paired-probe windows in native OpenNHP",size=8.0,weight="bold")
    write(fig,.976,.971,"Tint: prior endpoint (8 s nominal lease)",size=7.6,ha="right")
    rule(fig,.029,.976,.945,lw=.65)
    for index,panel in enumerate(evidence):
        case,title,warm,marks,events,sums = panel
        top = .908 if index==0 else .512
        heading(fig,.029,.667,top,chr(97+index),title)
        write(fig,.665,top,case,color=INK,weight="bold",size=8.0,ha="right")
        bottom = .568 if index==0 else .172
        a = fig.add_axes((.175,bottom,.467,.273))
        clean_axis(a,"x",left=False)
        a.set(xlim=(0,22.5),ylim=(-.5,6.05),yticks=(),xticks=(0,4,8,12,16,20,22))
        a.tick_params(axis="x",bottom=index==1,labelbottom=index==1)
        a.spines["bottom"].set_visible(index==1)
        if index==1:
            a.set_xlabel("Probe start from window origin (s)",labelpad=3.2)
        for i,(key,name,color) in enumerate(ARMS):
            y = 5.0-2.05*i
            a.axhspan(y-.85,y+.85,facecolor=SOFT,edgecolor="none",lw=0,zorder=0)
            a.hlines([y-.85,y+.85],0,22.5,color=GRID,lw=.40,zorder=1)
            a.text(-.315,y,name,color=color,fontsize=7.85,fontweight="bold",
                   va="center",transform=a.get_yaxis_transform())
            for endpoint,offset in (("shared",.39),("extra",-.39)):
                row_y = y+offset
                if endpoint==warm:
                    a.axhspan(row_y-.32,row_y+.32,color=TEAL_BG,lw=0,zorder=0)
                    a.vlines(-.013,row_y-.27,row_y+.27,transform=a.get_yaxis_transform(),
                             color=TEAL,lw=1.15,clip_on=False)
                a.text(-.035,row_y,endpoint,color=INK,fontsize=7.45,
                       fontweight="bold" if endpoint==warm else "normal",
                       ha="right",va="center",transform=a.get_yaxis_transform())
                for status,shape,hue,_ in PROBES:
                    times = [record[1]/1e9 for pos,record in marks[key].items()
                             if pos[1]==endpoint and record[3]==status]
                    if times:
                        area = 7.3 if shape=="x" else 23.8 if status=="Added success" else 16.9
                        a.scatter(times,[row_y]*len(times),s=area,marker=shape,color=hue,
                                  alpha=.54 if shape=="x" else 1.,
                                  linewidths=.56 if shape=="x" else .54,
                                  edgecolors=None if shape=="x" else WHITE,zorder=3)
            row = events[key]
            a.scatter(row["first_result_ns_from_origin"]/1e9,y,marker="D",color=COBALT,
                      s=16.5,edgecolors=WHITE,linewidths=.52,zorder=6)
            request = row["second_request_ns_from_origin"]
            if request is not None:
                a.scatter(request/1e9,y,marker="v",color=OCHRE,s=20,edgecolors=WHITE,linewidths=.52,zorder=6)
            if key!="blank":
                a.text(1.027,y,f"+{sums[key]['Added success']}",ha="left",va="center",
                       transform=a.get_yaxis_transform(),color=TERRA,fontsize=8.32,weight="bold")

    heading(fig,.706,.975,.908,"c","Binding rank reversal","Same groups · 44 matched per route")
    s = fig.add_axes((.744,.322,.222,.428))
    clean_axis(s,left=False)
    s.set(xlim=(-.29,1.29),ylim=(-.13,10.1),xticks=(0,1),yticks=(0,3,6,9))
    s.set_xticks((0,1),["P06\nReport prior","P04\nDetail prior"])
    s.set_ylabel("Added positions",labelpad=3)
    s.axhspan(2.52,3.48,color=BLUE_BG,lw=0,zorder=1)
    s.axhspan(8.54,9.46,color=TERRA_BG,lw=0,zorder=1)
    styles = (
        ("force_report","Report",COBALT,"o","-"),
        ("force_detail","Detail",OCHRE,"D",(0,(4.1,1.85))),
    )
    for key,_,color,mark,dash in styles:
        v = [panel[-1][key]["Added success"] for panel in evidence]
        s.plot((0,1),v,color=WHITE,lw=3.55,zorder=3)
        s.plot((0,1),v,color=color,ls=dash,lw=1.80,marker=mark,ms=5.7,mec=WHITE,mew=.60,zorder=4)
        for x,count in enumerate(v):
            s.annotate(str(count),(x,count),xytext=(-8 if x==0 else 8,0),textcoords="offset points",
                       ha="right" if x==0 else "left",va="center",color=INK,weight="bold",size=8.25)
    method_legend(fig,.737,.174,styles)
    used = {r[3] for panel in evidence for arm in panel[3].values() for r in arm.values()}
    keys = [(label,shape,color) for status,shape,color,label in PROBES if status in used]
    keys.extend((("First receipt","D",COBALT),("Second request","v",OCHRE)))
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

