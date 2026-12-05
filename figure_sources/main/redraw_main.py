"""Draw the four result figures from the frozen OpenNHP plot inputs."""
from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.colors import to_rgb
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
from matplotlib.ticker import FuncFormatter, PercentFormatter


PALETTE = {
    "ink": "#172635", "muted": "#485A6B", "slate": "#68778B", "blue": "#25466A",
    "teal": "#28796E", "copper": "#B75D3F", "orchid": "#766593", "amber": "#A27A37",
    "grid": "#DDE5ED", "axis": "#8A99A8", "panel": "#F2F6F9", "white": "#FFFFFF",
}
SIZES = {"catalog-cost": 2.42, "native-binding": 2.61, "p2-workflows": 2.48, "anytime": 2.52}
WIDTH = 7.05
FONTS = ["Arial", "Liberation Sans", "DejaVu Sans"]
STYLE = {
    "font.family": "sans-serif", "font.sans-serif": FONTS, "font.size": 8.2,
    "axes.linewidth": .58, "hatch.linewidth": .58, "pdf.fonttype": 42,
    "svg.fonttype": "none", "svg.hashsalt": "tsc-main-evidence-plates-20261204",
    "figure.facecolor": "white", "axes.unicode_minus": True,
}
POLICIES = (
    ("singleton_objects", "Per-group singleton", "slate", "o", (0, (3.0, 2.0))),
    ("groups_of_eight", "Eight-member group", "amber", "s", (0, (4.3, 1.4, 1.1, 1.4))),
    ("singleton_shared", "Shared-set singleton", "teal", "D", "-"),
)
ARMS = (
    ("gated_static", "Gated + fixed", "slate", "s", "None"),
    ("gated", "Gated + lease-aware", "blue", "D", "None"),
    ("bundle", "Direct bundle", "orchid", "^", "None"),
)
SOLVERS = (
    ("common_suffix", "Common-suffix", "blue", "o", "-"),
    ("separable", "Separable", "slate", "s", (0, (4, 2.3))),
)


def paper_tint(role, strength=.085):
    return tuple(1 - (1 - c) * strength for c in to_rgb(PALETTE[role]))


def caption(fig, x, y, s, *, size=8.35, weight="normal", ha="left", role="ink"):
    return fig.text(x, y, s, fontsize=size, fontweight=weight, ha=ha, va="center", color=PALETTE[role])


def panel(fig, l, r, tag, title, sub):
    caption(fig, l, .948, tag, size=11, role="blue", weight="bold")
    caption(fig, l+.026, .948, title, size=10.15, weight="bold")
    caption(fig, l, .869, sub, role="muted", size=8.3)
    rule(fig, l, r, .819)


def rule(fig, l, r, y):
    fig.add_artist(Line2D((l,r),(y,y), transform=fig.transFigure, color=PALETTE["grid"], lw=.7))


def plot_axes(ax, *, grid="y", show=("left", "bottom")):
    for side, spine in ax.spines.items():
        spine.set_visible(side in show)
        spine.set_color(PALETTE["axis"])
    ax.tick_params(axis="both", labelsize=8.25, length=2.6, width=.55, pad=2.3, colors=PALETTE["ink"])
    ax.tick_params(which="minor", length=0)
    if grid:
        ax.set_axisbelow(True)
        ax.grid(axis=grid, color=PALETTE["grid"], lw=.52)


def method_mark(ax, x, y, role, marker, linestyle="None"):
    ax.plot(x, y, marker=marker, linestyle=linestyle, lw=1.55, ms=5.45, color=PALETTE[role],
            mfc="white" if role=="slate" else PALETTE[role], mec=PALETTE[role] if role=="slate" else "white",
            mew=.72, zorder=4)


def value_label(ax, xy, text, offset=(0, 7), *, align="center", size=8.1):
    return ax.annotate(text, xy, xytext=offset, textcoords="offset points", ha=align, va="center",
                       color=PALETTE["ink"], fontsize=size, weight="bold", zorder=7)


def legend(fig, methods, y=.067):
    handles=[Line2D([],[],marker=m,ls=ls,color=PALETTE[role],label=name,lw=1.55,ms=5.0,
                    mfc="white" if role=="slate" else PALETTE[role],
                    mec=PALETTE[role] if role=="slate" else "white",mew=.65)
             for _,name,role,m,ls in methods]
    fig.legend(handles=handles,ncols=len(handles),loc="center",bbox_to_anchor=(.5,y),
               fontsize=8.4,frameon=False,handlelength=2.05,handletextpad=.48,columnspacing=1.75)


def minimal_stripe(ax, x, y, w, h, role, *, hatch=None, background=None, edge=None):
    rect=Rectangle((x,y),w,h,fc=background or PALETTE[role],ec=edge or PALETTE[role],
                   lw=.55,hatch=hatch,zorder=2)
    ax.add_patch(rect)


def bare_axes(fig, rect, xlim=(0,1), ylim=(0,1)):
    ax=fig.add_axes(rect,xlim=xlim,ylim=ylim)
    ax.axis("off")
    return ax


def catalog_figure(fig, data):
    matrix={(row["representation"],row["catalog_size"]):row for row in data["rows"]}
    sizes=sorted({row["catalog_size"] for row in data["rows"]})
    assert (sizes,len(matrix),data["traces"],data["jobs"])==([128,1024,4096],9,90,3600)
    assert all(v["install_ms"]["n"]==10 and v["rates"]["250"]["p95_per_trace_ms"]["n"]==5 for v in matrix.values())
    panel(fig,.025,.321,"a","Policy footprint","Installed rules by catalog size")
    panel(fig,.355,.648,"b","Installation cost","Median and observed range (ms)")
    panel(fig,.682,.975,"c","Tail grant latency","Median trace p95 (ms) · 250 jobs/s")
    a=fig.add_axes((.110,.296,.204,.473))
    b=fig.add_axes((.386,.295,.229,.478))
    c=fig.add_axes((.718,.295,.235,.478))
    plot_axes(a,grid="x",show=("bottom",))
    a.set(xscale="log",xlim=(.61,14000),xticks=(1,10,100,1000),ylim=(-.52,2.52),
          yticks=(2,1,0),yticklabels=("128","1,024","4,096"))
    a.xaxis.set_major_formatter(FuncFormatter(lambda x,_:f"{x:g}"))
    a.tick_params(axis="y",length=0)
    a.axhspan(-.28,.30,fc=PALETTE["panel"],lw=0,zorder=0)
    a.set_ylabel("Catalog endpoints",fontsize=8.35,labelpad=3.2)
    a.set_xlabel("Allow rules (log)",fontsize=8.3,labelpad=3.5)
    b.set(yscale="log",ylim=(.72,610),yticks=(1,10,100),xscale="log",xlim=(94,6600),xticks=sizes,xticklabels=[f"{x:,}" for x in sizes])
    b.yaxis.set_major_formatter(FuncFormatter(lambda x,_:f"{x:g}"))
    c.set(ylim=(0,470),yticks=(0,100,200,300,400),xscale="log",xlim=(95,6600),xticks=sizes,xticklabels=[f"{x:,}" for x in sizes])
    for ax in (b,c):
        plot_axes(ax)
        ax.axvline(4096,color=PALETTE["grid"],lw=.75,zorder=0)
        ax.set_xlabel("Catalog endpoints (log)",fontsize=8.3,labelpad=3.5)
    c.axhspan(0,15,fc=paper_tint("copper",.115),zorder=1)
    c.axhline(15,color=PALETTE["copper"],ls=(0,(2,2)),lw=.87,zorder=3)
    c.text(118,38,"15 ms reference",fontsize=8.0,color=PALETTE["ink"])
    count_rows=[[matrix[k,n]["allow_rules"] for k, *_ in POLICIES] for n in sizes]
    for y, counts in zip((2, 1, 0), count_rows, strict=True):
        a.hlines(y,min(counts),max(counts),lw=.92,color=PALETTE["axis"],zorder=2)
        for mark_count, (_, _, role, marker, _) in zip(counts,POLICIES,strict=True):
            method_mark(a,mark_count,y,role,marker)
            if y == 0:
                offset=(-1,8) if role=="amber" else (0,8)
                value_label(a,(mark_count,y),f"{mark_count:,}",offset,size=8.2)
    for key, _, role, marker, ls in POLICIES:
        records=[matrix[key,n] for n in sizes]
        ranges=[row["install_ms"] for row in records]
        medians=[m["p50"] for m in ranges]
        b.errorbar(sizes,medians,yerr=[[m["p50"]-m["min"] for m in ranges],
                                      [m["max"]-m["p50"] for m in ranges]],fmt="none",ecolor=PALETTE[role],
                   capsize=2.05,elinewidth=.89,zorder=3)
        method_mark(b,sizes,medians,role,marker,ls)
        value_label(b,(sizes[-1],medians[-1]),f"{medians[-1]:.2f}",(0,8))
        tails=[row["rates"]["250"]["p95_per_trace_ms"]["p50"] for row in records]
        method_mark(c,sizes,tails,role,marker,ls)
        value_label(c,(sizes[-1],tails[-1]),f"{tails[-1]:.0f}",(0,-9 if role=="amber" else 8))
    rule(fig,.025,.975,.132)
    legend(fig,POLICIES,y=.064)


def direction_counts(aggregate, rows):
    names=("gated_static","gated","bundle")
    assert len(rows)==aggregate["tickets"]
    assert sum(row[0] for row in rows)==aggregate["coverage_by_relative_alignment_bound_ms"]["500"]
    for i,arm in enumerate(names,start=1):
        assert sum(row[i] for row in rows)==aggregate["arm_summary"][arm]["added_total"]
    signs=Counter((lease>fixed)-(lease<fixed) for _,fixed,lease,_ in rows)
    return [signs[k] for k in (-1,0,1)]


def native_figure(fig, data, tickets):
    cohorts=data["cohorts"]
    assert (data["primary_alignment_ms"],data["resamples"])==(500,50_000)
    panel(fig,.025,.282,"a","Kubernetes titles","16 tickets · 960 matched slots")
    panel(fig,.307,.570,"b","Istio titles","48 tickets · 2,880 matched slots")
    panel(fig,.595,.975,"c","Paired exposure contrast","Mean and 95% bootstrap interval")
    for start,width,key in ((.090,.177,"kubernetes16"),(.367,.177,"istio48")):
        ax=fig.add_axes((start,.341,width,.430))
        plot_axes(ax)
        d=cohorts[key]
        denom=d["coverage_by_relative_alignment_bound_ms"]["500"]
        assert (d["tickets"],denom)==(len(tickets[key]),60*len(tickets[key]))
        arms=d["arm_summary"]
        pts={k:(arms[k]["p50_s"],100*arms[k]["added_total"]/denom) for k,*_ in ARMS}
        ax.set(xlim=(2.085,2.421),ylim=(0,17.0),xticks=(2.1,2.2,2.3,2.4),yticks=(0,4,8,12,16))
        ax.yaxis.set_major_formatter(PercentFormatter(100,decimals=0))
        if key=="kubernetes16":
            ax.set_ylabel("Added probe positions",fontsize=8.45,labelpad=1.9)
        ax.annotate("",pts["gated"],pts["gated_static"],
                    arrowprops={"arrowstyle":"-|>","mutation_scale":9,"color":PALETTE["blue"],
                                "lw":1.05,"shrinkA":5,"shrinkB":4},zorder=3)
        for arm,_,role,marker,_ in ARMS:
            assert arms[arm]["completed"]==d["tickets"]
            x,y=pts[arm]
            method_mark(ax,x,y,role,marker)
            offsets={"gated_static":(-5,8.1),"gated":(8.2,-7.3),"bundle":(0,8.3)}
            value_label(ax,(x,y),str(arms[arm]["added_total"]),offsets[arm])
        fixed,planned=(arms[k]["added_total"] for k in ("gated_static","gated"))
        diff=f"{(fixed-planned)/fixed:.1%} fewer"
        caption(fig,start+width/2,.247,"Task time p50 (s)",size=8.2,ha="center")
        tracks=bare_axes(fig,(start-.021,.118,width+.042,.10),xlim=(0,d["tickets"]))
        counts=direction_counts(d,tickets[key])
        assert counts==({"kubernetes16":[8,5,3],"istio48":[20,21,7]}[key])
        acc=0
        for val,role in zip(counts,("blue","slate","copper"),strict=True):
            if val==0:
                continue
            minimal_stripe(tracks,acc,.09,val,.38,role,
                           hatch="/" if role=="copper" else None,background=paper_tint(role,.35 if role=="blue" else .18),
                           edge=PALETTE["white"])
            tracks.text(acc+val/2,.255,str(val),ha="center",va="center",fontsize=7.6,color=PALETTE["ink"])
            acc+=val
        caption(fig,start+width/2,.199,diff,weight="bold",role="blue",size=8.45,ha="center")
    ax=fig.add_axes((.754,.266,.207,.500),xlim=(-4.6,4.6),ylim=(.55,4.94),xticks=(-4,-2,0,2,4),yticks=())
    plot_axes(ax,grid="x",show=("bottom",))
    ax.axvspan(-4.6,0,color=paper_tint("blue",.075),zorder=0)
    ax.axvline(0,lw=1.03,color=PALETTE["axis"],ls=(0,(3,2)),zorder=2)
    ax.axhline(2.5,lw=.64,color=PALETTE["axis"],zorder=1)
    ax.text(-2.3,4.70,"Fewer",fontsize=8.15,ha="center",va="center",color=PALETTE["ink"])
    ax.text(2.3,4.70,"More",fontsize=8.15,ha="center",va="center",color=PALETTE["ink"])
    for y,key,desc,contrast,role,marker in (
        (4,"kubernetes16","K8s lease − fixed","gated_minus_fixed","blue","D"),
        (3,"istio48","Istio lease − fixed","gated_minus_fixed","blue","D"),
        (2,"kubernetes16","K8s bundle − lease","direct_minus_gated","orchid","^"),
        (1,"istio48","Istio bundle − lease","direct_minus_gated","orchid","^"),
    ):
        q=cohorts[key][contrast]
        mean=q["mean_added_delta"]
        lo,hi=q["added_mean_ticket_pooled_bootstrap95"]
        ax.errorbar(mean,y,xerr=[[mean-lo],[hi-mean]],fmt=marker,color=PALETTE[role],
                    ms=5.65,lw=1.26,capsize=2.36,capthick=.9,mec="white",mew=.54,zorder=4)
        ax.text(-4.69,y,desc,ha="right",va="center",fontsize=8.1,color=PALETTE["ink"],clip_on=False)
    ax.set_xlabel("Added positions per ticket",fontsize=8.25,labelpad=3)
    caption(fig,.314,.101,"Tickets by added positions: fewer / same / more",ha="center",size=7.8,role="muted")
    rule(fig,.615,.975,.125)
    legend(fig,ARMS,y=.049)


def lifecycle_figure(fig, data):
    application={(r["backend"],r["family"]):r["receipts"] for r in data["application"]}
    observations={(r["backend"],r["slot_ms"]):r for r in data["network"]}
    slots=data["nominal_slots_ms"]
    backends=data["backends"]
    families=data["families"]
    panel(fig,.025,.466,"a","Application evidence","Retained, canceled and verified writes")
    panel(fig,.506,.975,"b","New connections after cancellation","Fresh TCP connections at three scheduled slots")
    a=bare_axes(fig,(.025,.172,.444,.597))
    b=bare_axes(fig,(.510,.172,.462,.609))
    centers=((.282,.398,.514),(.674,.790,.906))
    for i,(_,name) in enumerate(backends):
        x=centers[i][0]-.055
        width=centers[i][-1]-x+.055
        a.add_patch(Rectangle((x,.823),width,.145,ec="none",fc=paper_tint(("blue","teal")[i],.105)))
        a.text(x+width/2,.894,name,color=PALETTE["ink"],fontsize=8.65,weight="bold",ha="center",va="center")
        for col,label in zip(centers[i],("Timely","Denied","Writes"),strict=True):
            a.text(col,.765,label,fontsize=7.9,color=PALETTE["muted"],ha="center",va="center")
    a.hlines((.702,.078),.012,.963,color=PALETTE["axis"],lw=.62)
    a.vlines(.590,.080,.703,color=PALETTE["grid"],lw=.7)
    for j,(family,label) in enumerate(families):
        y=.621-j*.151
        if j%2==1:
            a.add_patch(Rectangle((.012,y-.068),.951,.136,ec="none",fc=PALETTE["panel"]))
        a.text(.021,y,label,color=PALETTE["ink"],fontsize=8.15,va="center")
        for i,(backend,_) in enumerate(backends):
            for x,(n,d) in zip(centers[i],application[backend,family],strict=True):
                a.text(x,y,f"{n}/{d}",ha="center",va="center",fontsize=8.45,weight="bold",color=PALETTE["ink"])
    total=[sum(scores[i][0] for scores in application.values()) for i in range(3)]
    assert total==[64,64,32]
    caption(fig,.025,.090,"64 timely calls · 64 denials · 32 verified appends",size=8.1,role="muted")
    for x,s in zip((.301,.546,.791),slots,strict=True):
        b.add_patch(Rectangle((x-.018,.905),.187,.094,ec="none",fc=PALETTE["panel"]))
        b.text(x+.076,.952,f"{s/1000:.2f} s",ha="center",va="center",fontsize=8.8,weight="bold",color=PALETTE["ink"])
    status_keys=("connected","linked_denial","unmatched")
    status_colors=("copper","teal","slate")
    for index,(backend,name) in enumerate(backends):
        y=.57-index*.425
        b.hlines(y-.108,0,.972,color=PALETTE["grid"],lw=.65)
        b.text(.005,y+.086,name,fontsize=8.6,weight="bold",color=PALETTE["ink"],va="center")
        for x,s in zip((.301,.546,.791),slots,strict=True):
            row=observations[backend,s]
            counts=[row[k] for k in status_keys]
            assert sum(counts)==40
            b.text(x+.076,y+.270,f"{counts[0]}/{sum(counts[:2])}",fontsize=9.4,
                   ha="center",va="center",weight="bold",color=PALETTE["ink"])
            cells=[idx for idx,count in enumerate(counts) for _ in range(count)]
            for cell,category in enumerate(cells):
                col,line=cell%8,cell//8
                role=status_colors[category]
                # Circles, square tiles, and outlines make all statuses distinguishable in print.
                xx,yy=x+col*.0215,y+.167-line*.048
                if category==0:
                    b.scatter(xx,yy,s=8.5,marker="o",c=PALETTE[role],lw=.2,zorder=2)
                else:
                    b.scatter(xx,yy,s=9.3,marker="s",facecolors=PALETTE[role] if category==1 else "white",
                              edgecolors=PALETTE[role],lw=.49,zorder=2)
    captions=("Connected","Linked denial","Unmatched")
    for x,key,color,marker in zip((.523,.677,.843),captions,status_colors,("o","s","s"),strict=True):
        fig.add_artist(Line2D([x],[.073],marker=marker,ls="None",ms=4.6,mew=.6,
                              mfc="white" if key=="Unmatched" else PALETTE[color],mec=PALETTE[color],
                              transform=fig.transFigure))
        caption(fig,x+.014,.073,key,size=8.15)
    assert sum(data["late_matched_pairs"].values())==44
    caption(fig,.973,.135,"Connected / matched · 40 planned",size=7.8,role="muted",ha="right")


def anytime_figure(fig, data):
    stats={(r["budget_ms"],r["method"]):r for r in data["budget_stats"]}
    budgets=sorted({r["budget_ms"] for r in data["budget_stats"]})
    matrix=data["scale_counts_25ms"]
    assert len(stats)==6 and all(r["attempts"]==576 for r in stats.values())
    panel(fig,.025,.319,"a","Exact checkpoints returned","By cutoff · 576 attempts per point")
    panel(fig,.346,.646,"b","Certified gap width","Marker: median · cap: empirical p95")
    panel(fig,.672,.975,"c","Scale at 25 ms","On-time exact / 48 per cell and method")
    a=fig.add_axes((.076,.295,.224,.466))
    b=fig.add_axes((.416,.295,.216,.466))
    c=fig.add_axes((.744,.302,.220,.454))
    plot_axes(a)
    plot_axes(b,grid="x",show=("bottom",))
    a.set(xlim=(2.0,29),ylim=(0,355),xticks=budgets,yticks=(0,100,200,300))
    a.set_xlabel("Budget (ms)",fontsize=8.3)
    a.set_ylabel("On-time exact count",fontsize=8.45,labelpad=2.0)
    suffix=[stats[x,"common_suffix"]["exact_within"] for x in budgets]
    separable=[stats[x,"separable"]["exact_within"] for x in budgets]
    a.fill_between(budgets,separable,suffix,color=paper_tint("blue",.095),lw=0,zorder=1)
    a.axvline(10,lw=.77,color=PALETTE["axis"],ls=(0,(2,2)),zorder=2)
    b.set(xlim=(-2.9,86.5),ylim=(.45,3.55),xticks=(0,20,40,60,80),yticks=(3,2,1),
          yticklabels=tuple(f"{x} ms" for x in budgets))
    b.axhspan(1.57,2.42,color=paper_tint("blue"),zorder=0)
    b.set_xlabel("Gap (endpoint–time cells)",fontsize=8.25)
    b.tick_params(axis="y",length=0)
    for i,(key,_,role,marker,ls) in enumerate(SOLVERS):
        points=[stats[x,key]["exact_within"] for x in budgets]
        method_mark(a,budgets,points,role,marker,ls)
        for budget,n in zip(budgets,points,strict=True):
            value_label(a,(budget,n),str(n),(1,8 if i==0 else -8))
        for j,budget in enumerate(budgets):
            row=stats[budget,key]
            lo,hi=row["median_gap"],row["p95_gap"]
            y=3-j+(.185 if i==0 else -.185)
            b.hlines(y,lo,hi,color=PALETTE[role],ls=ls,lw=1.3)
            b.vlines(hi,y-.089,y+.089,color=PALETTE[role],lw=1.13)
            method_mark(b,lo,y,role,marker)
            if budget==10:
                value_label(b,(lo,y),f"{lo:g}",(4,6 if i==0 else -7),align="left")
    c.set(xlim=(-.53,2.53),ylim=(3.55,-.55),xticks=range(3),yticks=range(4),
          xticklabels=data["stages"],yticklabels=data["candidates_per_stage"])
    c.tick_params(length=0,labelsize=8.25,colors=PALETTE["ink"],pad=2.2)
    c.spines[:].set_visible(False)
    c.set_ylabel("Candidates / stage",fontsize=8.25,labelpad=1.8)
    c.set_xlabel("Stages",fontsize=8.35,labelpad=3)
    assert data["attempts_per_cell_and_method"]==48
    top_gain=max(x-y for row in matrix for x,y in row)
    assert top_gain==15
    for j,row in enumerate(matrix):
        for i,(x,y) in enumerate(row):
            gain=x-y
            assert 0<=gain<=15 and max(x,y)<=48
            c.add_patch(Rectangle((i-.448,j-.431),.896,.860,fc=paper_tint("blue",.045+.195*gain/top_gain),
                                  ec=PALETTE["grid"],lw=.44))
            c.text(i,j-.085,f"{x} / {y}",ha="center",va="center",fontsize=8.35,
                   weight="bold" if gain else "normal",color=PALETTE["ink"],zorder=3)
            for n,role,offset in ((x,"blue",.205),(y,"slate",.316)):
                c.hlines(j+offset,i-.361,i+.361,colors=paper_tint("slate",.20),lw=.5,zorder=1.5)
                if n:
                    c.hlines(j+offset,i-.361,i-.361+.722*n/48,colors=PALETTE[role],lw=1.2,
                             linestyle=(0,(2,1.15)) if role=="slate" else "-",zorder=2)
    assert suffix[1]-separable[1]==52
    caption(fig,.190,.139,"+52 at 10 ms",size=8.2,weight="bold",ha="center",role="blue")
    caption(fig,.507,.139,"Replay checks run offline, outside the timed budget",size=8.15,ha="center",role="muted")
    caption(fig,.853,.139,"Common-suffix / separable",size=7.7,ha="center",role="muted")
    rule(fig,.025,.975,.111)
    legend(fig,SOLVERS,y=.057)


BUILDERS = {
    "catalog-cost": catalog_figure, "native-binding": native_figure,
    "p2-workflows": lifecycle_figure, "anytime": anytime_figure,
}


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("--data",type=Path,default=Path(__file__).with_name("mainplots-data.json"))
    p.add_argument("--tickets",type=Path,default=Path(__file__).with_name("native-ticket-pairs.json"))
    p.add_argument("--output",type=Path,default=Path("output"))
    p.add_argument("--figure",choices=BUILDERS,action="append")
    args=p.parse_args()
    data=json.loads(args.data.read_bytes())
    assert data["schema_version"]==1
    tickets=json.loads(args.tickets.read_bytes())["cohorts"]
    args.output.mkdir(parents=True,exist_ok=True)
    with plt.rc_context(STYLE):
        for name in args.figure or BUILDERS:
            fig=plt.figure(figsize=(WIDTH,SIZES[name]))
            extra=(tickets,) if name=="native-binding" else ()
            BUILDERS[name](fig,data[name],*extra)
            out=args.output/name
            fig.savefig(out.with_suffix(".pdf"),metadata={"CreationDate":None,"ModDate":None})
            fig.savefig(out.with_suffix(".svg"),metadata={"Date":None})
            fig.savefig(out.with_suffix(".png"),dpi=190)
            plt.close(fig)


if __name__=="__main__":
    main()

