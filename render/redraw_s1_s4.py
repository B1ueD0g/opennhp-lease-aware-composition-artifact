"""Render IEEE TSC Supplementary Figs. S1–S4 from archived numeric inputs."""
import argparse
import json
from math import ceil
from pathlib import Path
from statistics import mean, median
from collections import Counter

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch, Rectangle, Patch
from matplotlib.ticker import PercentFormatter
from matplotlib.colors import to_rgb
from matplotlib.text import Text

INK, SLATE = "#13243A", "#4D5D74"
BLUE, TEAL, AMBER, CORAL, VIOLET = "#2455B8", "#007F73", "#B86A13", "#D44E45", "#7453A6"
GRID, BOUND, WHITE, WASH = "#E4EBF4", "#CFDBEA", "#FFFFFF", "#F7F9FC"
WIDTH = 7.05
HEIGHTS = {"load-retest": 2.32, "retirement": 2.58, "budget-sweep": 2.47, "composition-replay": 2.79}
RC = {
    "font.family": "DejaVu Sans", "font.size": 7.1, "text.color": INK,
    "axes.labelcolor": INK, "axes.edgecolor": BOUND, "axes.linewidth": .65,
    "axes.axisbelow": True, "axes.unicode_minus": True, "figure.facecolor": "white",
    "pdf.fonttype": 42, "svg.fonttype": "none", "svg.hashsalt": "tsc-scientific-s1-s4",
    "hatch.linewidth": .68,
}


def mix(color, level):
    return tuple(v * level + (1-level) for v in to_rgb(color))


def text(fig, x, y, label, *, color=INK, size=7, bold=False, ha="left"):
    return fig.text(x, y, label, va="center", ha=ha, fontsize=size, color=color,
                    weight="bold" if bold else "normal")


def rect(fig, x, y, w, h, face, *, line="none", radius=0, zorder=-5):
    if radius:
        artist = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={radius}",
                                transform=fig.transFigure, facecolor=face, edgecolor=line,
                                linewidth=.65, mutation_aspect=2.8, zorder=zorder)
    else:
        artist = Rectangle((x, y), w, h, transform=fig.transFigure, facecolor=face,
                           edgecolor=line, linewidth=.65, zorder=zorder)
    fig.add_artist(artist)


def figline(fig, xs, ys, color=BOUND, lw=.68, ls="-"):
    fig.add_artist(Line2D(xs, ys, transform=fig.transFigure, color=color, lw=lw, ls=ls))


def panel(fig, x, end, letter, title, summary, step, *, color=BLUE, head=.948, bottom=.045):
    w = end-x
    if step >= 3:
        rect(fig, x, bottom, w, head-bottom+.025, WHITE, line=BOUND, radius=.012)
    if step >= 4:
        rect(fig, x+.002, head-.108, w-.004, .108, mix(color, .072), radius=.009)
    rect(fig, x+.012, head-.081, .030, .062, color if step >= 4 else INK, radius=.005, zorder=0)
    text(fig, x+.027, head-.050, letter, color=WHITE, size=7.05, bold=True, ha="center")
    text(fig, x+.051, head-.035, title, size=9.35, bold=True)
    text(fig, x+.051, head-.078, summary, size=6.7, color=SLATE)


def footer(fig, x, end, y, label, *, color=BLUE, step=11):
    if step >= 8:
        rect(fig, x, y-.035, end-x, .07, mix(color, .082), radius=.006)
    text(fig, x+.008, y, label, color=color, size=7.0, bold=True)


def axes(fig, bounds, step, *, grid="y", left=True, bottom=True):
    a = fig.add_axes(bounds, facecolor="none")
    for name, spine in a.spines.items():
        spine.set_visible((name == "left" and left) or (name == "bottom" and bottom))
    a.tick_params(labelsize=7, labelcolor=INK, color=SLATE, length=2.2, pad=2.5)
    if step >= 6 and grid:
        a.grid(axis=grid, color=GRID, lw=.65)
    return a


def legend_line(colors, titles, *, hatches=None):
    if hatches is None:
        hatches = ("",) * len(titles)
    return [Patch(facecolor=c, edgecolor=c if not pattern else INK, hatch=pattern,
                  linewidth=.5, label=t) for c,t,pattern in zip(colors,titles,hatches)]


def report_checks(data):
    r = data["load-retest"]
    assert sum(r["historical_counts"]) == 900
    assert [sum(values) for values in r["retest_counts"]] == [48,192,192]
    assert sum(row[2] for row in r["cells"]) == r["retest_counts"][1][0]
    rr = data["retirement"]
    assert [len(rr[v]["rows"]) for v in ("opennhp","nftables")] == [5,5]
    assert all(lo < hi for _,lo,hi in rr["opennhp"]["rows"])
    assert all(lo is None for _,lo,_ in rr["nftables"]["rows"])
    br = data["budget-sweep"]
    assert all(row["attempts"] == 384 for budget in br["by_budget_ms"].values() for row in budget.values())
    assert all(sum(r["highs"]["all_return_lower_equal_higher"]) == 384 for r in br["paired_return_costs"].values())
    assert all(r["highs"]["both_within_lower_equal_higher"][::2] == [0,0] for r in br["paired_return_costs"].values())
    cr = data["composition-replay"]
    assert all(sum(n for _,n in f)==1152 for f in cr["exposure_frequency"].values())
    p = dict(cr["paired_frequency"])
    assert sum(p.values()) == 1112 and p[0] == 1003
    assert [sum(n for v,n in p.items() if v<0),p[0],sum(n for v,n in p.items() if v>0)] == cr["lower_tie_higher"]


def draw_calibration(fig, report, step):
    panel(fig,.012,.305,"a","Historical outcomes","900 requests",step,color=TEAL)
    panel(fig,.313,.660,"b","Credential retest","432 requests across 3 arms",step,color=BLUE)
    panel(fig,.668,.988,"c","Shared-credential grid","16 requests per cell",step,color=BLUE)

    outcome = (("ACK + read",TEAL,"o"),("Initial reject",CORAL,"s"),("Later reject",AMBER,"^"))
    a = axes(fig,[.153,.277,.125,.495],step,grid="x",left=False)
    a.set(xlim=(0,790),ylim=(2.64,-.62),xticks=(0,350,700),yticks=[])
    a.set_xlabel("Requests",labelpad=2.6)
    for i,(value,(label,color,marker)) in enumerate(zip(report["historical_counts"],outcome)):
        a.hlines(i,0,value,color=mix(color,.5),lw=2.4,zorder=2)
        a.plot(value,i,marker=marker,mec=color,mfc=color if i==0 else WHITE,ms=5.4,ls="none",mew=1.05,zorder=4)
        if step>=7:
            a.text(value+49,i,str(value),va="center",color=color,ha="left",fontsize=7.25,
                   weight="bold",clip_on=False)
        a.text(-39,i,label,color=INK,fontsize=7,ha="right",va="center",clip_on=False)
    footer(fig,.025,.294,.103,f"{sum(report['historical_counts'][1:])} timestamp rejections",color=CORAL,step=step)

    b = axes(fig,[.333,.277,.303,.493],step,grid="x",left=False)
    b.set(xlim=(0,100),ylim=(2.5,-.66),xticks=(0,50,100),yticks=[])
    b.set_xlabel("Share of requests (%)",labelpad=2.6)
    colors = (TEAL,CORAL,AMBER)
    hues = (TEAL,mix(CORAL,.22),mix(AMBER,.22))
    patterns = ("","///","...") if step>=5 else ("","","")
    for i,(row,title) in enumerate(zip(report["retest_counts"],("Single source","Four sources · shared","Four sources · distinct"))):
        n=sum(row)
        b.text(0,i-.25,title,va="center",fontsize=7.07)
        b.text(100,i-.25,f"{row[0]}/{n}",ha="right",va="center",fontsize=7.3,color=TEAL,weight="bold")
        anchor=0
        for j,val in enumerate(row):
            if val:
                span=100*val/n
                b.barh(i+.086,span,left=anchor,height=.23,color=hues[j],ec=colors[j],hatch=patterns[j],
                       linewidth=.62,zorder=2)
                if j and step>=10:
                    b.text(anchor+span/2,i+.086,str(val),ha="center",va="center",
                           weight="bold",fontsize=6.75,zorder=4,
                           bbox=dict(facecolor=WHITE,edgecolor="none",pad=.18))
                anchor+=span
    fig.legend(handles=legend_line(hues,[x[0] for x in outcome],hatches=patterns),ncol=3,
               frameon=False,loc="center",bbox_to_anchor=(.487,.098),
               handlelength=.96,handletextpad=.34,columnspacing=.77,fontsize=6.45)

    c = axes(fig,[.746,.277,.216,.498],step,grid=None,left=False,bottom=False)
    c.set(xlim=(0,3),ylim=(4,0),xticks=(.5,1.5,2.5),xticklabels=(1,4,8),
          yticks=(.5,1.5,2.5,3.5),yticklabels=(1,2,3,4))
    c.tick_params(length=0,pad=3)
    c.set(xlabel="Resource-group members",ylabel="Matched block")
    c.xaxis.labelpad=1.8
    c.yaxis.labelpad=3
    for i,j,value in report["cells"]:
        col=(1,4,8).index(j)
        shade=(.12+.93*value/16) if step>=9 else (.14+.48*value/16)
        c.add_patch(Rectangle((col+.034,i-.96),.932,.918,fc=mix(BLUE,shade),ec="none"))
        c.text(col+.5,i-.495,f"{value}",ha="center",va="center",weight="bold",fontsize=8.55 if step>=11 else 8.8,
               color=WHITE if shade>=.75 else INK)
    footer(fig,.680,.972,.103,"Distinct: 16/16 in all 12 cells",color=TEAL,step=step)


def draw_withdrawal(fig, dataset, step):
    columns=(
        ("opennhp","OpenNHP exit","Five interval-censored pairs · seconds",BLUE,(5.90,6.18),
         (5.90,5.95,6.00,6.05,6.10,6.15),"s"),
        ("nftables","nftables cancellation","Five left-censored pairs · milliseconds",TEAL,(0,153),
         (0,30,60,90,120,150),"ms"),
    )
    for i,(backend,title,description,color,limits,ticks,unit) in enumerate(columns):
        x=.012+i*.490
        end=x+.478
        axleft=x+.087
        width=.354
        rows=dataset[backend]["rows"]
        panel(fig,x,end,"ab"[i],title,description,step,color=color,head=.951,bottom=.105)
        run=axes(fig,[axleft,.535,width,.279],step,grid="x",left=False,bottom=False)
        run.set(xlim=limits,ylim=(5.5,.5),xticks=ticks,yticks=(1,2,3,4,5))
        run.tick_params(axis="x",labelbottom=False,bottom=False)
        run.tick_params(axis="y",length=0,pad=6)
        run.set_ylabel("Paired run",labelpad=6)
        for row,lo,hi in rows:
            if step>=9 and row%2==1:
                run.axhspan(row-.424,row+.424,fc=mix(color,.048),ec="none",zorder=0)
            origin=limits[0] if lo is None else lo
            run.hlines(row,origin,hi,color=color,lw=1.6,ls="-" if lo is not None else (0,(3,2)),zorder=3)
            run.plot(origin,row,marker="o" if lo is not None else "<",mec=color,mew=1.12,
                     color=color,mfc=WHITE,ms=5.1,ls="none",clip_on=False,zorder=4)
            run.plot(hi,row,marker="|",mew=1.5,ms=7,color=color,ls="none",zorder=4)
            if step>=7:
                label=f"{hi:.3f}" if unit=="s" else f"{hi:.1f}"
                run.text(hi+(limits[1]-limits[0])*.028,row,label,va="center",color=INK,
                         fontsize=6.68,weight="bold",clip_on=False)
        if step>=8:
            figline(fig,[x+.019,end-.019],[.498]*2,GRID,.67)
        text(fig,x+.025,.460,f"({'cd'[i]})  Empirical CDF bounds",color=color,bold=True,size=8.1)
        c=axes(fig,[axleft,.228,width,.178],step,grid="both")
        c.set(xlim=limits,ylim=(-.045,1.06),yticks=(0,.5,1),xticks=ticks)
        c.set_xticklabels([f"{t:.2f}" if unit=="s" else str(t) for t in ticks])
        c.yaxis.set_major_formatter(PercentFormatter(1,0))
        c.set(xlabel=f"Time since submission ({unit})",ylabel="Pairs")
        c.xaxis.labelpad=2.4
        c.yaxis.labelpad=2
        knots=sorted({*limits,*[a for _,lo,hi in rows for a in (lo,hi) if a is not None]})
        lower=[sum(hi<=t for _,lo,hi in rows)/len(rows) for t in knots]
        upper=[sum(lo is None or lo<=t for _,lo,hi in rows)/len(rows) for t in knots]
        assert all(l<=u for l,u in zip(lower,upper))
        if step>=5:
            c.fill_between(knots,lower,upper,step="post",facecolor=mix(color,.14),edgecolor="none",zorder=1)
        c.step(knots,lower,where="post",color=color,lw=1.55,zorder=4)
        c.step(knots,upper,where="post",color=color,lw=1.30,ls=(0,(3,2)),zorder=5)
        if step>=10:
            c.tick_params(axis="x", pad=3.0 if step>=11 else 4.2)
            c.yaxis.set_label_coords(-.147,.50)
    handles=(
        Line2D([],[],label="Last success",marker="o",mfc=WHITE,mec=INK,ls="none",ms=4.7),
        Line2D([],[],label="First confirmed denial",marker="|",color=INK,ls="none",mew=1.4,ms=6.8),
        Line2D([],[],label="Left-censored",marker="<",mfc=WHITE,mec=INK,ls="none",ms=4.7),
        Line2D([],[],label="Lower CDF",color=INK,lw=1.3),
        Line2D([],[],label="Upper CDF",color=INK,ls=(0,(3,2)),lw=1.3),
    )
    fig.legend(handles=handles,ncol=5,loc="center",bbox_to_anchor=(.5,.052),frameon=False,
               fontsize=6.95,handlelength=1.22,handletextpad=.47,columnspacing=1.55)


BUDGETS = (10,50,100,200)
METHODS = (
    ("common_suffix","Common-suffix",BLUE,"o","-"),
    ("separable","Separable",SLATE,"s",(0,(5,2.6))),
    ("highs","HiGHS",AMBER,"^",(0,(1.25,1.75))),
)


def draw_budgets(fig, summary, step):
    panel(fig,.012,.309,"a","Timely exact returns","384 attempts per arm and budget",step,color=BLUE,bottom=.128)
    panel(fig,.317,.606,"b","Tail return latency","p95 · includes late returns",step,color=BLUE,bottom=.128)
    panel(fig,.614,.988,"c","Returned cost","384 matched pairs at each budget",step,color=TEAL)
    a=axes(fig,[.081,.260,.201,.545],step)
    b=axes(fig,[.387,.260,.193,.545],step)
    for ax,ticks,label,ymax in (
        (a,(0,25,50,75,100),"On-time exact returns",115),
        (b,(0,50,100,150,200,250),"Wall time p95 (ms)",281),
    ):
        ax.set(xlim=(0,211),ylim=(-4 if ax is a else 0,ymax),xticks=BUDGETS,yticks=ticks,xlabel="Wall budget (ms)",ylabel=label)
        ax.xaxis.labelpad=2.2
        ax.yaxis.labelpad=2.5
    if step>=5:
        b.plot((0,211),(0,211),ls=(0,(2.4,2.5)),color="#8192AA",lw=1.13,zorder=1)
        b.text(172,147,"Nominal cutoff",color=SLATE,ha="right",va="top",fontsize=6.6,rotation=35)
    for key,label,color,marker,dash in METHODS:
        vals=[summary["by_budget_ms"][str(budget)][key] for budget in BUDGETS]
        kw=dict(label=label,color=color,marker=marker,ls=dash,mew=.95,
                ms=3.4 if key=="common_suffix" else 4.5,mfc=color if key=="common_suffix" else WHITE,mec=color,
                zorder=5 if key=="common_suffix" else 3,
                lw=1.85 if key=="common_suffix" else 1.5)
        a.plot(BUDGETS,[v["exact_within"] for v in vals],**kw)
        b.plot(BUDGETS,[v["p95_wall_ms"] for v in vals],**kw)
        if step>=7:
            first=vals[0]["exact_within"]
            yoff={"common_suffix":2,"separable":1,"highs":-2}[key]
            a.annotate(str(first),(10,first),xytext=(7 if key!="highs" else 14,yoff),textcoords="offset points",
                       color=color,fontsize=6.65,weight="bold")
    if step>=10:
        # Make the near-overlap at the cutoff readable using original markers and a true data-space axis.
        b.text(.052,.835,"Pruning curves align",transform=b.transAxes,
               fontsize=6.5,color=SLATE,va="top")
    handles,labels=a.get_legend_handles_labels()
    fig.legend(handles,labels,ncol=3,loc="center",bbox_to_anchor=(.306,.082 if step>=11 else .096),
               frameon=False,fontsize=6.9,handlelength=1.6,handletextpad=.52,columnspacing=1.36)

    c=axes(fig,[.667,.282,.213,.442],step,grid="x",left=False)
    c.set(xlim=(0,384),ylim=(3.51,-.59),xticks=(0,192,384),yticks=range(4),
          yticklabels=BUDGETS)
    c.tick_params(axis="y",length=0,pad=6)
    c.set_xlabel("Pairs (all returns)",labelpad=2.5)
    hatches=("","","///") if step>=5 else ("","","")
    hues=(BLUE,"#E1E9F4",mix(AMBER,.47))
    for i,budget in enumerate(BUDGETS):
        values=summary["paired_return_costs"][str(budget)]["highs"]
        if step>=9 and i%2==0:
            c.axhspan(i-.44,i+.44,fc=WASH,ec="none",zorder=0)
        anchor=0
        for j,count in enumerate(values["all_return_lower_equal_higher"]):
            c.barh(i,count,left=anchor,height=.28,fc=hues[j],ec=(hues[j] if j!=2 else AMBER),
                   lw=.62,hatch=hatches[j],zorder=2)
            if count>=85:
                c.text(anchor+count/2,i,str(count),ha="center",va="center",weight="bold",fontsize=6.7,zorder=4)
            anchor+=count
        if step>=7:
            low,tie,high=values["all_return_lower_equal_higher"]
            c.text(0,i-.25,str(low),ha="left",va="center",color=BLUE,weight="bold",fontsize=6.55)
            if high<85:
                c.text(384,i-.25,str(high),ha="right",va="center",color=AMBER,weight="bold",fontsize=6.55)
        y=fig.transFigure.inverted().transform(c.transData.transform((0,i)))[1]
        text(fig,.931,y,str(values["both_within_lower_equal_higher"][1]),ha="center",
             color=TEAL,bold=True,size=7.4)
    text(fig,.638,.764,"ms",ha="center",size=6.65,color=SLATE)
    if step>=8:
        text(fig,.931,.762,"Both timely",ha="center",size=7,bold=True,color=TEAL)
    if step>=10:
        figline(fig,[.890,.890],[.276,.743],BOUND,.75)
    fig.legend(handles=legend_line(hues,("Suffix lower","Equal","HiGHS lower"),hatches=hatches),
               loc="center",bbox_to_anchor=(.802,.103),frameon=False,ncol=3,
               fontsize=6.75,handlelength=1.18,columnspacing=.80,handletextpad=.35)


ARMS = (
    ("local-union","Local greedy",SLATE,"s",(0,(4,2.3))),
    ("two-call-union","Two-call",AMBER,"o",(0,(1.25,1.65))),
    ("contingent-union","Contingent",BLUE,"D","-"),
)


def draw_composition(fig, data, step):
    panel(fig,.012,.328,"a","Exposure distribution","1,152 attempts per policy",step,color=BLUE)
    panel(fig,.336,.653,"b","Paired exposure change","1,112 jointly completed trajectories",step,color=TEAL)
    panel(fig,.661,.988,"c","Decision search effort","Expanded outcome edges per decision",step,color=VIOLET)
    a=axes(fig,[.080,.380,.225,.428],step)
    b=axes(fig,[.405,.380,.225,.327],step)
    c=axes(fig,[.685,.380,.272,.399],step,grid="x",left=False)
    a.set(xlim=(0,50),ylim=(-.015,1.047),yticks=(0,.25,.5,.75,1),xticks=(0,10,20,30,40,50),
          xlabel="Added endpoint–time cells",ylabel="Cumulative share")
    a.yaxis.set_major_formatter(PercentFormatter(1,0))
    a.xaxis.labelpad=2.5
    a.yaxis.labelpad=2.4
    for i,(key,label,color,marker,dash) in enumerate(ARMS):
        exposure=data["exposure_frequency"][key]
        total=sum(n for _,n in exposure)
        values=sorted(Counter(dict(exposure)).elements())
        xs,ys=[],[]
        sofar=0
        for value,n in exposure:
            xs.append(value)
            sofar+=n
            ys.append(sofar/total)
        assert max(xs)<=50
        a.step([0,*xs,50],[0,*ys,1],where="post",color=color,ls=dash,
               lw=1.85 if i==2 else 1.48,zorder=3+i)
        y=.182-.047*i
        figline(fig,[.030,.056],[y,y],color,1.51,dash)
        text(fig,.065,y,label,size=7.15,bold=i==2,color=color)
        text(fig,.245,y,f"{mean(values):.3f}",ha="right",size=7.05,bold=step>=7)
        text(fig,.309,y,f"{values[ceil(.95*total)-1]}",ha="right",size=7.05,bold=step>=7)
    if step>=9:
        figline(fig,[.028,.313],[.207]*2,BOUND,.62)
    text(fig,.245,.235,"Mean",ha="right",size=6.7,color=SLATE)
    text(fig,.309,.235,"p95",ha="right",size=6.7,color=SLATE)

    b.set(xlim=(-12.8,9.65),ylim=(0,31),xticks=(-12,-8,-4,0,4,8),yticks=(0,10,20,30),
          xlabel="Contingent − two-call (cells)",ylabel="Trajectories")
    b.xaxis.labelpad=2.45
    b.yaxis.labelpad=2.45
    if step>=5:
        b.axvspan(-12.8,0,fc=mix(TEAL,.085),ec="none",zorder=0)
        b.axvspan(0,9.65,fc=mix(CORAL,.080),ec="none",zorder=0)
    b.axvline(0,color=SLATE,lw=.85,ls=(0,(2.4,2.4)),zorder=2)
    p=dict(data["paired_frequency"])
    for value,n in sorted(p.items()):
        if value:
            color=TEAL if value<0 else CORAL
            b.bar(value,n,width=.72,fc=color if value<0 else mix(color,.22),ec=color,lw=.66,
                  hatch="///" if value>0 and step>=5 else None,zorder=4)
    lower,tied,higher=data["lower_tie_higher"]
    if step>=7:
        footer(fig,.351,.490,.769,f"{tied:,} exact ties",color=BLUE,step=step)
        text(fig,.631,.769,f"{lower+higher} nonzero",color=SLATE,ha="right",size=7)
    text(fig,.352,.233,f"{lower} lower",color=TEAL,bold=True,size=7.45)
    text(fig,.634,.233,f"{higher} higher",color=CORAL,bold=True,size=7.45,ha="right")
    if step>=9:
        figline(fig,[.350,.636],[.207]*2,BOUND,.62)
    text(fig,.351,.167,f"{sum(p.values()):,}/1,152 joint completions",size=7.05,color=SLATE)
    if step>=10:
        avg=sum(v*n for v,n in p.items())/sum(p.values())
        text(fig,.351,.106,f"Paired mean {avg:+.3f} cells · median 0".replace("-","−"),size=7.05,color=SLATE)

    c.set_xscale("symlog",linthresh=1,linscale=.68)
    c.set(xlim=(-.20,1300),ylim=(-.30,2.72),yticks=[],xticks=(0,1,10,100,1000),
          xticklabels=("0","1","10","100","1,000"),xlabel="Expanded edges per decision")
    c.xaxis.labelpad=2.5
    if step>=5:
        c.axvline(1000,color=SLATE,lw=.85,ls=(0,(2.4,2.4)),zorder=1)
    means={}
    for i,(key,label,color,marker,_) in enumerate(ARMS):
        arr=sorted(Counter(dict(data["expanded_edge_frequency"][key])).elements())
        y=2-i
        av,lo,hi=mean(arr),median(arr),arr[ceil(.95*len(arr))-1]
        means[key]=av
        c.hlines(y,lo,hi,color=color,lw=1.85,zorder=3)
        c.vlines((lo,hi),y-.085,y+.085,color=color,lw=.84,zorder=3)
        c.plot(av,y,marker=marker,mec=color,mew=1.06,mfc=color if i==2 else WHITE,ms=4.8,
               ls="none",zorder=4)
        c.text(.014,y+.25,label,transform=c.get_yaxis_transform(),color=INK,fontsize=7.1,
               weight="bold")
        if step>=7:
            c.text(.943 if step>=11 else .970,y+.25,"0" if av==0 else f"{av:.2f}",transform=c.get_yaxis_transform(),
                   color=color,ha="right",fontsize=7.1,weight="bold")
    text(fig,.678,.233,"Marker: mean · range: median to p95",size=6.85,color=SLATE)
    if step>=8:
        figline(fig,[.677,.967],[.207]*2,BOUND,.62)
    text(fig,.678,.165,"No decision reached the 1,000-edge cap",size=6.8,color=SLATE)
    if step>=10:
        footer(fig,.674,.974,.101,f"{means['contingent-union']/means['two-call-union']:.1f}× mean work vs two-call",
               color=VIOLET,step=step)


DRAWERS={"load-retest":draw_calibration,"retirement":draw_withdrawal,
         "budget-sweep":draw_budgets,"composition-replay":draw_composition}


def check_extent(fig):
    fig.canvas.draw()
    renderer=fig.canvas.get_renderer()
    canvas=fig.get_window_extent(renderer)
    for artist in fig.findobj(Text):
        if not artist.get_visible() or not artist.get_text():
            continue
        box=artist.get_window_extent(renderer)
        if min(box.x0,box.y0,canvas.x1-box.x1,canvas.y1-box.y1)<-1:
            raise ValueError(f"Text beyond canvas: {artist.get_text()!r} ({box.bounds})")


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--input", "--plot-data", type=Path,
                     default=Path(__file__).with_name("supp-s1-s4-plot-data.json"))
    cli.add_argument("--output",type=Path,required=True)
    cli.add_argument("--history",action="store_true")
    args=cli.parse_args()
    data=json.loads(args.input.read_bytes())
    report_checks(data)
    args.output.mkdir(exist_ok=True,parents=True)
    for name,drawer in DRAWERS.items():
        rounds=args.output/"rounds"/name
        if args.history:
            rounds.mkdir(exist_ok=True,parents=True)
        for step in range(2,12) if args.history else (11,):
            with plt.rc_context(RC):
                fig=plt.figure(figsize=(WIDTH,HEIGHTS[name]),dpi=120)
                drawer(fig,data[name],step)
                check_extent(fig)
                if args.history:
                    fig.savefig(rounds/f"{step:02}.png",dpi=140)
                if step==11:
                    fig.savefig(args.output/f"{name}.pdf",metadata={"CreationDate":None,"ModDate":None})
                    fig.savefig(args.output/f"{name}.svg",metadata={"Date":None})
                    fig.savefig(args.output/f"{name}.png",dpi=215)
                plt.close(fig)


if __name__=="__main__":
    main()
