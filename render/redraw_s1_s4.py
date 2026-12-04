"""Regenerate supplementary figures S1–S4 from public numeric evidence."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
from statistics import mean, median

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle
from matplotlib.text import Text
from matplotlib.ticker import PercentFormatter

INK, SLATE, GRID = "#14283F", "#506178", "#DAE4EE"
COBALT, TEAL, RISK, OCHRE = "#214FA3", "#007E76", "#BE4F3D", "#956116"
WHITE = "#FFFFFF"
WIDTH = 7.05
HEIGHTS = {"load-retest": 2.32, "retirement": 2.58, "budget-sweep": 2.47, "composition-replay": 2.79}
RC = {
    "font.family": "DejaVu Sans", "font.size": 7.25, "text.color": INK,
    "axes.labelcolor": INK, "axes.edgecolor": GRID, "axes.linewidth": .65,
    "axes.axisbelow": True, "axes.unicode_minus": True, "figure.facecolor": WHITE,
    "pdf.fonttype": 42, "svg.fonttype": "none", "svg.hashsalt": "tsc-current-s1-s4",
    "hatch.linewidth": .65,
}


def blend(color, amount):
    return tuple(c * amount + 1 - amount for c in to_rgb(color))

def rule(fig, xs, ys, color=GRID, width=.8, ls="-"):
    fig.add_artist(Line2D(xs, ys, transform=fig.transFigure, color=color,
                          lw=width, ls=ls, solid_capstyle="butt"))

def head(fig, left, right, code, title, subtitle, step):
    if step >= 4:
        rule(fig, [left, right], [.809]*2)
        rule(fig, [left, left + .082], [.809]*2, COBALT, 1.22)
    fig.text(left, .962, f"({code})", va="top", color=COBALT, weight="bold", size=8.85)
    fig.text(left+.037, .962, title, va="top", weight="bold", size=9.3 if step>=6 else 8.7)
    fig.text(left, .884, subtitle, va="top", size=7.0, color=SLATE)

def axis(ax, which="y", spines=("bottom", "left"), step=12):
    for name, spine in ax.spines.items():
        spine.set_visible(name in spines)
    ax.tick_params(axis="both", labelcolor=INK, labelsize=7.1, length=2.25, pad=2.2, color=SLATE)
    if step >= 5 and which:
        ax.grid(axis=which, color=GRID, lw=.62)
    ax.set_axisbelow(True)

def foot(fig, x, y, value, *, color=SLATE, size=7.0, weight="normal", ha="left"):
    fig.text(x, y, value, color=color, fontsize=size, weight=weight, va="center", ha=ha)

def badge(fig, x, y, value, color=COBALT, size=7.15):
    fig.text(x, y, value, color=color, fontsize=size, weight="bold", va="center",
             bbox={"boxstyle": "round,pad=.32,rounding_size=.25", "fc": blend(color,.09), "ec":"none"})

def hbar(ax, y, val, left, stage, step, height):
    color = (TEAL, RISK, OCHRE)[stage]
    ax.barh(y,val,left=left,height=height,color=color if stage==0 else blend(color,.20),
            edgecolor=color,lw=.5,hatch=("", "////", "...")[stage] if step>=3 else None,zorder=3)

def draw_calibration(fig, data, step):
    report, by_cell = data
    for spec in (
        (.030,.307,"a","Admission outcomes","Historical cohort · 900 requests"),
        (.352,.645,"b","Credential retest","Three arms · 432 requests"),
        (.690,.977,"c","Shared-credential counts","Four matched blocks · 16 requests per cell"),
    ):
        head(fig,*spec,step)
    a = fig.add_axes([.082,.295,.218,.487])
    counts = report["historical_counts"]
    for x,(val,color) in enumerate(zip(counts,(TEAL,RISK,OCHRE))):
        a.bar(x,val,width=.59,color=color if x==0 else blend(color,.20),edgecolor=color,lw=.73,
              hatch=("", "////", "...")[x] if step>=3 else None,zorder=3)
        if step>=2:
            a.text(x,val+29,str(val),weight="bold",color=color,fontsize=8.1,ha="center")
    a.set(xlim=(-.56,2.56),ylim=(0,818),xticks=range(3),xticklabels=("ACK +\nread","Initial\nreject","Later\nreject"),
          yticks=(0,200,400,600,800),ylabel="Requests")
    a.yaxis.labelpad=4
    axis(a,step=step)
    a.tick_params(axis="x",length=0)
    if step>=7:
        badge(fig,.036,.087,f"{sum(counts[1:])} linked timestamp rejections",RISK)

    b=fig.add_axes([.354,.282,.288,.50])
    b.set(xlim=(0,100),ylim=(2.54,-.55),yticks=[],xticks=(0,50,100))
    axis(b,"x",("bottom",),step)
    labels=("Single source","Four sources, shared","Four sources, distinct")
    for i,(values,name) in enumerate(zip(report["retest_counts"],labels)):
        n=sum(values)
        b.text(0,i-.20,name,va="center",fontsize=7.2,zorder=4)
        if step>=2:
            b.text(100,i-.20,f"{values[0]}/{n}",fontsize=7.3,va="center",ha="right",
                   color=TEAL,weight="bold",zorder=4)
        pos=0
        for stage,val in enumerate(values):
            if val:
                width=100*val/n
                hbar(b,i+.08,width,pos,stage,step,.22)
                if stage and step>=8:
                    b.text(pos+width/2,i+.08,str(val),ha="center",va="center",fontsize=6.7,
                           weight="bold",zorder=5,bbox={"pad":.28,"facecolor":WHITE,"edgecolor":"none"})
                pos+=width
    b.set_xlabel("Requests per arm (%)",labelpad=2)
    if step>=6:
        handles=[Patch(fc=TEAL),Patch(fc=blend(RISK,.20),ec=RISK,hatch="////",lw=.5),
                 Patch(fc=blend(OCHRE,.20),ec=OCHRE,hatch="...",lw=.5)]
        fig.legend(handles,("ACK + read","Initial reject","Later reject"),ncol=3,loc="center",
                   bbox_to_anchor=(.504,.093),frameon=False,fontsize=6.65,
                   handlelength=1.1,columnspacing=.63,handletextpad=.37)

    c=fig.add_axes([.736,.27,.227,.49])
    c.set(xlim=(0,3),ylim=(4,0),xticks=[.5,1.5,2.5],xticklabels=[1,4,8],
          yticks=[.5,1.5,2.5,3.5],yticklabels=[1,2,3,4])
    axis(c,None,(),step)
    c.tick_params(axis="both",length=0,pad=3)
    c.set_xlabel("Resource-group members",labelpad=2)
    c.set_ylabel("Matched block",labelpad=4)
    for i,block in enumerate((1,2,3,4)):
        for j,size in enumerate((1,4,8)):
            value=by_cell[block,size]
            c.add_patch(Rectangle((j+.045,i+.052),.91,.896,fc=blend(COBALT,.18+.58*value/16),ec="none"))
            if step>=2:
                c.text(j+.5,i+.5,f"{value}",ha="center",va="center",fontsize=8.6,weight="bold",color=INK)
    if step>=7:
        badge(fig,.705,.087,"Distinct credentials: 16/16 in all cells",TEAL,6.75 if step>=12 else 7.0)
    if step>=11:
        for x in (.329,.672):
            rule(fig,[x,x],[.18,.957])

def draw_retirement(fig, cohorts, step):
    methods=(
        ("opennhp","OpenNHP exit","Five interval-censored pairs",.079,.385,
         (5.90,6.14),(5.90,5.95,6.00,6.05,6.10),"s",COBALT),
        ("nftables","nftables cancellation","Five left-censored pairs",.552,.385,
         (0,136),(0,30,60,90,120),"ms",TEAL),
    )
    for i,(backend,title,subtitle,x,w,limits,ticks,unit,color) in enumerate(methods):
        rows=cohorts[backend]["rows"]
        head(fig,x-.012,x+w+.025,"ab"[i],title,subtitle,step)
        ax=fig.add_axes([x,.530,w,.25])
        cdf=fig.add_axes([x,.224,w,.197])
        ax.set(xlim=limits,ylim=(5.55,.37),xticks=ticks,yticks=range(1,6))
        axis(ax,"x",(),step)
        ax.tick_params(axis="x",labelbottom=False,bottom=False)
        ax.tick_params(axis="y",length=0,pad=7 if i and step>=12 else 2)
        if i==0:
            ax.set_ylabel("Paired run",labelpad=5)
        if step>=8:
            for y in (1,3,5):
                ax.axhspan(y-.385,y+.385,fc="#F2F6FA",ec="none",zorder=0)
        for row,lo,hi in rows:
            censored=lo is None
            origin=limits[0] if censored else lo
            ax.hlines(row,origin,hi,color=color,ls=(0,(3,2.7)) if censored else "-",lw=1.75,zorder=4)
            ax.plot(origin,row,marker="<" if censored else "o",color=color,ls="none",mfc=WHITE,
                    mec=color,mew=1.07,ms=4.8,zorder=5,clip_on=False)
            ax.plot(hi,row,marker="|",color=color,ls="none",mec=color,mew=1.5,ms=6.6,zorder=5)
            if step>=2:
                value=f"{hi:.3f}" if unit=="s" else f"{hi:.1f}"
                ax.text(hi+(limits[1]-limits[0])*.022,row,value,ha="left",va="center",
                        fontsize=6.6,zorder=6,color=INK,clip_on=False)
        foot(fig,x-.010,.475,f"({'cd'[i]})  Empirical CDF bounds",color=INK,weight="bold",size=7.7)
        axis(cdf,"both",step=step)
        cdf.set(xlim=limits,xticks=ticks,ylim=(-.048,1.06),yticks=(0,.5,1),
                xlabel=f"Time since withdrawal submission ({unit})")
        cdf.set_xticklabels([f"{t:.2f}" if unit=="s" else str(t) for t in ticks])
        cdf.yaxis.set_major_formatter(PercentFormatter(1,0))
        if i==0:
            cdf.set_ylabel("Pairs",labelpad=3)
        elif step>=12:
            cdf.tick_params(axis="y",labelleft=False,left=False)
        knots=sorted({*limits,*[x for _,lo,hi in rows for x in (lo,hi) if x is not None]})
        lower=[sum(hi<=t for _,lo,hi in rows)/len(rows) for t in knots]
        upper=[sum(lo is None or lo<=t for _,lo,hi in rows)/len(rows) for t in knots]
        assert all(a<=b for a,b in zip(lower,upper))
        if step>=4:
            cdf.fill_between(knots,lower,upper,step="post",fc=color,alpha=.14,ec="none",zorder=1)
        cdf.step(knots,lower,where="post",color=color,lw=1.35,zorder=3)
        cdf.step(knots,upper,where="post",color=color,lw=1.25,ls=(0,(3,2.0)),zorder=3)
        if step>=7:
            message="Withdrawal may precede the first probe" if i else "Observed successes extend beyond 5.9 s"
            cdf.text(.43,.55,message,ha="center",va="center",transform=cdf.transAxes,fontsize=6.5,
                     color=SLATE,bbox={"fc":WHITE,"ec":"none","pad":1})
    if step>=6:
        handles=[Line2D([],[],marker="o",mfc=WHITE,mec=INK,ls="none",ms=4.6),
                 Line2D([],[],marker="|",color=INK,ls="none",mew=1.4,ms=6.8),
                 Line2D([],[],marker="<",mfc=WHITE,mec=INK,ls="none",ms=4.6),
                 Line2D([],[],color=INK,lw=1.25),
                 Line2D([],[],color=INK,ls=(0,(3,2)),lw=1.25)]
        labels=("Last success","First confirmed denial","Left-censored","Lower CDF","Upper CDF")
        fig.legend(handles,labels,ncol=5,loc="center",bbox_to_anchor=(.505,.053),frameon=False,
                   fontsize=6.9,handlelength=1.2,handletextpad=.48,columnspacing=1.16)
    if step>=11:
        rule(fig,[.507,.507],[.191,.969])

BUDGETS=(10,50,100,200)
BUDGET_ARMS=(
    ("common_suffix","Common-suffix",COBALT,"o","-"),
    ("separable","Separable",SLATE,"s",(0,(3.8,2.05))),
    ("highs","HiGHS",OCHRE,"^",(0,(1.15,1.65))),
)

def mark(ax,xs,ys,color,marker,dash,major=False):
    ax.plot(xs,ys,color=color,ls=dash,lw=1.68 if major else 1.36,marker=marker,
            markersize=4.55,mec=color,mew=.8,mfc=color if major else WHITE,zorder=3)

def draw_budget(fig, summary, step):
    for spec in (
        (.030,.312,"a","Timely exact outcomes","384 attempts per method and budget"),
        (.356,.648,"b","Tail return latency","Empirical p95 · includes late returns"),
        (.689,.978,"c","Lower returned cost","384 matched pairs at each budget"),
    ):
        head(fig,*spec,step)
    a=fig.add_axes([.084,.25,.225,.527])
    b=fig.add_axes([.408,.25,.234,.527])
    for ax,yticks,limits,label in (
        (a,[0,25,50,75,100],(-5,114),"Exact returns within budget"),
        (b,[0,50,100,150,200,250],(-5,279),"p95 wall time (ms)"),
    ):
        ax.set(xlim=(0,209),xticks=BUDGETS,ylim=limits,yticks=yticks,
               xlabel="Wall budget (ms)",ylabel=label)
        ax.xaxis.labelpad=2.3
        ax.yaxis.labelpad=3 if step<12 else 2.5
        axis(ax,step=step)
    if step>=4:
        b.plot((0,209),(0,209),color="#91A1B2",ls=(0,(2,2.6)),lw=.92,zorder=1)
        if step>=8:
            b.text(109,97,"Budget equality",rotation=32,size=6.65,color=SLATE,ha="center",va="top")
    for key,name,color,marker,dash in BUDGET_ARMS:
        reports=[summary["by_budget_ms"][str(b)][key] for b in BUDGETS]
        assert all(row["attempts"]==384 for row in reports)
        mark(a,BUDGETS,[r["exact_within"] for r in reports],color,marker,dash,key=="common_suffix")
        mark(b,BUDGETS,[r["p95_wall_ms"] for r in reports],color,marker,dash,key=="common_suffix")
    c=fig.add_axes([.733,.253,.132,.464])
    c.set(xlim=(-185,185),ylim=(3.49,-.57),xticks=(-180,0,180),xticklabels=("180","0","180"),
          yticks=range(4),yticklabels=BUDGETS)
    axis(c,"x",("bottom",),step)
    c.tick_params(axis="y",length=0)
    c.tick_params(axis="x",labelsize=6.5)
    c.set_xlabel("Pairs with lower cost",labelpad=2,fontsize=6.65)
    c.axvline(0,lw=.85,color=INK,alpha=.52,zorder=2)
    pairs=summary["paired_return_costs"]
    for i,budget in enumerate(BUDGETS):
        values=pairs[str(budget)]["highs"]
        low,tie,high=values["all_return_lower_equal_higher"]
        timely=values["both_within_lower_equal_higher"]
        assert sum((low,tie,high))==384 and timely[0]==timely[2]==0
        c.barh(i,-low,height=.48,color=COBALT,zorder=3)
        c.barh(i,high,height=.48,color=blend(OCHRE,.24),edgecolor=OCHRE,lw=.65,
               hatch="///" if step>=3 else None,zorder=3)
        if step>=2:
            c.text(-low-8,i,str(low),color=COBALT,ha="right",va="center",fontsize=6.95,weight="bold")
            if high>=70:
                c.text(high-9,i,str(high),color=OCHRE,ha="right",va="center",fontsize=7.0,weight="bold",
                       bbox={"fc":WHITE,"ec":"none","pad":.2})
            else:
                c.text(high+8,i,str(high),color=OCHRE,ha="left",va="center",fontsize=6.95,weight="bold")
        row_y=fig.transFigure.inverted().transform(c.transData.transform((0,i)))[1]
        foot(fig,.896,row_y,str(tie),color=INK,ha="center",size=7.1)
        foot(fig,.957,row_y,str(timely[1]),color=TEAL,ha="center",size=7.1,weight="bold")
    foot(fig,.706,.754,"ms",ha="center",size=6.9)
    foot(fig,.896,.754,"Ties",ha="center",size=6.95)
    foot(fig,.957,.754,"Both timely",ha="center",size=6.65)
    if step>=6:
        handles=[Line2D([],[],color=color,marker=marker,ls=dash,ms=4.15,
                        mfc=color if key=="common_suffix" else WHITE,mew=.8,lw=1.4)
                 for key,_,color,marker,dash in BUDGET_ARMS]
        fig.legend(handles,[name for _,name,_,_,_ in BUDGET_ARMS],ncol=3,
                   bbox_to_anchor=(.330,.092),loc="center",frameon=False,fontsize=7.0,
                   handlelength=1.6,handletextpad=.4,columnspacing=1.3)
        fig.legend(handles=[Patch(fc=COBALT,label="Suffix lower"),
                            Patch(fc=blend(OCHRE,.24),ec=OCHRE,lw=.65,hatch="///",label="HiGHS lower")],
                   ncol=2,bbox_to_anchor=(.833,.091),loc="center",frameon=False,fontsize=6.65,
                   handlelength=1.0,handletextpad=.35,columnspacing=.75)
    if step>=9:
        foot(fig,.831,.040,"All jointly timely costs tied",ha="center",size=6.65,color=TEAL)
    if step>=11:
        for x in (.334,.670):
            rule(fig,[x,x],[.17,.957])

ARM_STYLE=(
    ("local-union","Local greedy",SLATE,"s",(0,(4,2))),
    ("two-call-union","Two-call",OCHRE,"o",(0,(1,1.65))),
    ("contingent-union","Contingent",COBALT,"D","-"),
)

def draw_composition(fig, data, step):
    costs,work,paired,wins_ties_losses=data
    for spec in (
        (.032,.318,"a","Total exposure","1,152 attempts per policy"),
        (.353,.656,"b","Paired exposure change","Contingent − two-call · 1,112 completions"),
        (.690,.976,"c","Decision search effort","Outcome edges per dispatch decision"),
    ):
        head(fig,*spec,step)
    a=fig.add_axes([.092,.359,.223,.424])
    for i,(arm,name,color,marker,dash) in enumerate(ARM_STYLE):
        counts=Counter(costs[arm])
        values=sorted(counts)
        assert max(values)<=50
        cumulative=[0]
        for v in values:
            cumulative.append(cumulative[-1]+counts[v]/len(costs[arm]))
        a.step([0,*values,50],[*cumulative,cumulative[-1]],where="post",color=color,
               ls=dash,lw=1.72 if arm=="contingent-union" else 1.45,zorder=2+i)
        y=.170-.049*i
        rule(fig,[.041,.062],[y,y],color,1.55,dash if step>=12 else "-")
        foot(fig,.071,y,name,color=INK,size=7.0)
        if step>=2:
            foot(fig,.244,y,f"{mean(costs[arm]):.3f}",ha="right",color=color,weight="bold",size=7.1)
            foot(fig,.311,y,str(costs[arm][ceil(.95*len(costs[arm]))-1]),ha="right",color=INK,size=7.1)
    a.set(xlim=(0,50),ylim=(-.025,1.04),xticks=(0,10,20,30,40,50),yticks=(0,.25,.5,.75,1),
          xlabel="Added endpoint–time cells",ylabel="Cumulative share")
    a.yaxis.set_major_formatter(PercentFormatter(1,0))
    axis(a,step=step)
    a.xaxis.labelpad=2.2
    a.yaxis.labelpad=2.5
    if step>=2:
        foot(fig,.244,.217,"Mean",ha="right",size=6.8)
        foot(fig,.311,.217,"p95",ha="right",size=6.8)

    win,tie,loss=wins_ties_losses
    if step>=4:
        badge(fig,.359,.749,f"{tie:,} exact ties",SLATE,8)
        foot(fig,.650,.747,f"{win+loss} nonzero",ha="right",size=7)
    b=fig.add_axes([.412,.359,.238,.309])
    axis(b,step=step)
    b.set(xlim=(-12.75,9.7),ylim=(0,32),yticks=(0,10,20,30),xticks=(-12,-8,-4,0,4,8),
          xlabel="Difference in added cells",ylabel="Trajectories")
    b.xaxis.labelpad=2.2
    b.yaxis.labelpad=2.5
    if step>=8:
        b.axvspan(-12.75,0,color=blend(TEAL,.08),zorder=0)
        b.axvspan(0,9.7,color=blend(RISK,.07),zorder=0)
    b.axvline(0,ls=(0,(2,2)),color=SLATE,lw=.80,zorder=1)
    for value,n in sorted(paired.items()):
        if value==0:
            continue
        color=TEAL if value<0 else RISK
        b.bar(value,n,width=.71,fc=color if value<0 else blend(color,.16),
              ec=color,lw=.64,hatch="///" if value>0 and step>=3 else None,zorder=3)
    if step>=6:
        foot(fig,.356,.217,f"{win} lower",color=TEAL,weight="bold")
        foot(fig,.651,.217,f"{loss} higher",color=RISK,weight="bold",ha="right")
        rule(fig,[.356,.651],[.186,.186])
        foot(fig,.356,.150,f"{win+tie+loss:,}/{len(costs['contingent-union']):,} complete per policy",size=7.1)
        avg=sum(v*n for v,n in paired.items())/sum(paired.values())
        foot(fig,.356,.096,f"Paired mean {avg:+.3f} cells · median 0".replace("-","−"),size=6.9)

    c=fig.add_axes([.700,.359,.270,.422])
    c.set_xscale("symlog",linthresh=1,linscale=.68)
    c.set(xlim=(-.20,1260),ylim=(-.20,2.76),yticks=[],xticks=(0,1,10,100,1000),
          xticklabels=("0","1","10","100","1,000"),xlabel="Expanded outcome edges")
    c.xaxis.labelpad=2.2
    axis(c,"x",("bottom",),step)
    if step>=7:
        c.axvline(1000,color=SLATE,lw=.96,ls=(0,(2,2.2)),zorder=1)
    for i,(arm,name,color,marker,dash) in enumerate(ARM_STYLE):
        y=2-i
        vals=work[arm]
        av,lo,hi=mean(vals),median(vals),vals[ceil(.95*len(vals))-1]
        c.hlines(y,lo,hi,color=color,lw=1.78,zorder=2)
        c.vlines((lo,hi),y-.11,y+.11,color=color,lw=.88,zorder=3)
        c.plot(av,y,marker=marker,mfc=color if i==2 else WHITE,mec=color,
               mew=.88,ms=4.6,ls="none",zorder=4)
        c.text(.010,y+.25,name,color=INK,transform=c.get_yaxis_transform(),weight="bold",fontsize=7.2)
        if step>=2:
            c.text(.937 if step>=12 else .985,y+.25,"0" if av==0 else f"{av:.2f}",ha="right",color=color,
                   transform=c.get_yaxis_transform(),weight="bold",fontsize=7.2)
    if step>=6:
        foot(fig,.698,.217,"Marker: mean · line: median to p95",size=6.8)
    if step>=9:
        foot(fig,.698,.161,"No decision reached the 1,000-edge cap",size=6.7)
    if step>=10:
        gain=mean(work["contingent-union"])/mean(work["two-call-union"])
        badge(fig,.698,.088,f"{gain:.1f}× mean search work vs two-call",COBALT,7.0)
    if step>=11:
        for x in (.335,.673):
            rule(fig,[x,x],[.18,.957])


def distribution(frequencies):
    return {arm:[value for value,count in entries for _ in range(count)]
            for arm,entries in frequencies.items()}

def check_canvas(fig):
    fig.canvas.draw()
    renderer=fig.canvas.get_renderer()
    canvas=fig.get_window_extent(renderer)
    for obj in fig.findobj(Text):
        if not obj.get_visible() or not obj.get_text():
            continue
        box=obj.get_window_extent(renderer)
        assert min(box.x0,box.y0,canvas.x1-box.x1,canvas.y1-box.y1)>=-.7,obj.get_text()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--plot-data",type=Path,required=True,help="anonymous numeric summary JSON")
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--history",action="store_true")
    args=p.parse_args()
    numeric = json.loads(args.plot_data.read_bytes())
    report=numeric["load-retest"]
    composition=numeric["composition-replay"]
    datasets={
        "load-retest": (draw_calibration,(report,{(b,s):n for b,s,n in report["cells"]})),
        "retirement": (draw_retirement,numeric["retirement"]),
        "budget-sweep": (draw_budget,numeric["budget-sweep"]),
        "composition-replay": (draw_composition,(
            distribution(composition["exposure_frequency"]),
            distribution(composition["expanded_edge_frequency"]),
            dict(composition["paired_frequency"]),composition["lower_tie_higher"],
        )),
    }
    args.output.mkdir(parents=True,exist_ok=True)
    for name,(draw,data) in datasets.items():
        history=args.output/"history"/name
        if args.history:
            history.mkdir(parents=True,exist_ok=True)
        for step in range(1,13) if args.history else (12,):
            with plt.rc_context(RC):
                fig=plt.figure(figsize=(WIDTH,HEIGHTS[name]))
                draw(fig,data,step)
                check_canvas(fig)
                if args.history:
                    fig.savefig(history/f"{step:02}.png",dpi=170)
                if step==12:
                    stem=args.output/name
                    fig.savefig(stem.with_suffix(".svg"),metadata={"Date":None})
                    fig.savefig(stem.with_suffix(".pdf"),metadata={"CreationDate":None,"ModDate":None})
                    fig.savefig(stem.with_suffix(".png"),dpi=270)
                plt.close(fig)
    compact = args.output/"supp-s1-s4-plot-data.json"
    compact.write_text(json.dumps(numeric,indent=2,sort_keys=True)+"\n")
    print("Plot-data SHA-256",sha256(compact.read_bytes()).hexdigest())

if __name__=="__main__":
    main()
