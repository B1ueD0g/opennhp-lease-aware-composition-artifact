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
from matplotlib.patches import Rectangle, Patch
from matplotlib.ticker import PercentFormatter
from matplotlib.colors import to_rgb
from matplotlib.text import Text

INK, SLATE = "#172635", "#68778B"
BLUE, TEAL, AMBER, CORAL, VIOLET = "#25466A", "#28796E", "#A27A37", "#B75D3F", "#766593"
GRID, BOUND, WHITE, WASH = "#DDE5ED", "#8A99A8", "#FFFFFF", "#F2F6F9"
BLUE_WASH, TEAL_WASH, CORAL_WASH = "#EDF2F5", "#EDF4F1", "#F8EFEB"
WIDTH = 7.05
HEIGHTS = {"load-retest": 2.32, "retirement": 2.58, "budget-sweep": 2.47, "composition-replay": 2.79}
SMALL_LABEL = 8.2
RC = {
    "font.family": "sans-serif", "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"],
    "font.size": 7.45, "text.color": INK,
    "axes.labelcolor": INK, "axes.edgecolor": BOUND, "axes.linewidth": .65,
    "axes.axisbelow": True, "axes.unicode_minus": True, "figure.facecolor": "white",
    "pdf.fonttype": 42, "svg.fonttype": "none", "svg.hashsalt": "tsc-scientific-s1-s4",
    "hatch.linewidth": .48, "legend.labelcolor": INK,
}


def mix(color, level):
    return tuple(v * level + (1-level) for v in to_rgb(color))


def text(fig, x, y, label, *, color=INK, size=7, bold=False, ha="left"):
    return fig.text(x, y, label, va="center", ha=ha, fontsize=size, color=color,
                    weight="bold" if bold else "normal")


def figline(fig, xs, ys, color=BOUND, lw=.68, ls="-"):
    fig.add_artist(Line2D(xs, ys, transform=fig.transFigure, color=color, lw=lw, ls=ls))


def panel(fig, x, end, letter, title, summary, step, *, color=BLUE, head=.948, bottom=.045, summary_size=7.85):
    text(fig, x+.007, head-.034, letter, color=BLUE, size=10.1, bold=True)
    text(fig, x+.030, head-.034, title, size=9.65, bold=True)
    text(fig, x+.007, head-.098, summary, size=summary_size, color=SLATE)
    figline(fig,(x+.007,end-.006),(head-.134,head-.134),GRID,.62)


def footer(fig, x, end, y, label, *, color=BLUE, step=11, size=7.0):
    text(fig, x+.008, y, label, color=color, size=size, bold=True)


def axes(fig, bounds, step, *, grid="y", left=True, bottom=True, label_size=None):
    a = fig.add_axes(bounds, facecolor="none")
    for name, spine in a.spines.items():
        spine.set_visible((name == "left" and left) or (name == "bottom" and bottom))
    a.tick_params(labelsize=label_size or 7.35, labelcolor=INK, color=SLATE, length=2.1, pad=2.5)
    if label_size is not None:
        a.xaxis.label.set_fontsize(label_size)
        a.yaxis.label.set_fontsize(label_size)
    if step >= 6 and grid:
        a.grid(axis=grid, color=GRID, lw=.52)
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
    panel(fig,.012,.305,"a","Historical outcomes","900 requests",step,color=TEAL,summary_size=SMALL_LABEL)
    panel(fig,.313,.660,"b","Credential retest","432 requests across 3 arms",step,color=BLUE,summary_size=SMALL_LABEL)
    panel(fig,.668,.988,"c","Shared-credential retest","ACK + read, out of 16 per cell",step,color=BLUE,summary_size=SMALL_LABEL)

    outcome = (("ACK + read",TEAL,"o"),("Initial reject",CORAL,"s"),("Later reject",AMBER,"^"))
    a=axes(fig,[.063,.315,.224,.443],step,grid="y",left=True,label_size=SMALL_LABEL)
    a.set(xlim=(-.55,2.55),ylim=(0,800),xticks=range(3),yticks=(0,200,400,600,800),
          xticklabels=("ACK + read","Initial\nreject","Later\nreject"))
    a.tick_params(axis="x",length=0,pad=3.3)
    a.set_ylabel("Requests",labelpad=2.6)
    n=sum(report["historical_counts"])
    for i,(v,(_,color,_)) in enumerate(zip(report["historical_counts"],outcome,strict=True)):
        pattern=("", "///", "...")[i]
        a.bar(i,v,width=.57,color=color if i==0 else mix(color,.23),edgecolor=color,hatch=pattern,lw=.78,zorder=2)
        a.text(i,v+32,str(v),va="bottom",ha="center",color=INK,fontsize=8.9,weight="bold")
    footer(fig,.012,.305,.111,f"{n-report['historical_counts'][0]}/900 rejected on timestamps",
           color=CORAL,step=step,size=SMALL_LABEL)

    b = axes(fig,[.334,.277,.300,.493],step,grid="x",left=False,label_size=SMALL_LABEL)
    b.set(xlim=(0,100),ylim=(2.5,-.66),xticks=(0,50,100),yticks=[])
    b.set_xlabel("Share of requests (%)",labelpad=2.6)
    colors = (TEAL,CORAL,AMBER)
    hues = (TEAL,CORAL_WASH,mix(AMBER,.25))
    patterns = ("","///","...") if step>=5 else ("","","")
    b.axhspan(.55,1.37,fc=BLUE_WASH,ec="none",zorder=0)
    for i,(row,title) in enumerate(zip(report["retest_counts"],("Single source","Four sources · shared","Four sources · distinct"))):
        n=sum(row)
        b.text(0,i-.25,title,va="center",fontsize=SMALL_LABEL)
        b.text(100,i-.25,f"{row[0]}/{n}",ha="right",va="center",fontsize=SMALL_LABEL,color=TEAL,weight="bold")
        anchor=0
        for j,val in enumerate(row):
            if val:
                span=100*val/n
                b.barh(i+.086,span,left=anchor,height=.23,color=hues[j],ec=colors[j],hatch=patterns[j],
                       linewidth=.62,zorder=2)
                if j and step>=10:
                    b.text(anchor+span/2,i+.086,str(val),ha="center",va="center",
                           weight="bold",fontsize=SMALL_LABEL,zorder=4,
                           bbox=dict(facecolor=WHITE,edgecolor="none",pad=.12))
                anchor+=span
    fig.legend(handles=legend_line(hues,[x[0] for x in outcome],hatches=patterns),ncol=3,
               frameon=False,loc="center",bbox_to_anchor=(.487,.098),
               handlelength=1.0,handletextpad=.3,columnspacing=.55,fontsize=SMALL_LABEL)

    c = axes(fig,[.746,.277,.216,.498],step,grid=None,left=False,bottom=False,label_size=SMALL_LABEL)
    c.set(xlim=(0,3),ylim=(4,0),xticks=(.5,1.5,2.5),xticklabels=(1,4,8),
          yticks=(.5,1.5,2.5,3.5),yticklabels=(1,2,3,4))
    c.tick_params(length=0,pad=3)
    c.set(xlabel="Resource-group members",ylabel="Matched block")
    c.xaxis.labelpad=1.8
    c.yaxis.labelpad=3
    for i,j,value in report["cells"]:
        col=(1,4,8).index(j)
        shade=.05+.37*value/16
        c.add_patch(Rectangle((col+.035,i-.965),.93,.929,fc=mix(BLUE,shade),ec=WHITE,lw=.45))
        for position in range(16):
            c.plot(col+.111+position*.052,i-.209,marker="o",ms=1.74,ls="none",
                   mfc=BLUE if position<value else WHITE,mec=BLUE,mew=.38,solid_capstyle="round")
        c.text(col+.5,i-.55,f"{value}/16",ha="center",va="center",weight="bold",fontsize=SMALL_LABEL,color=INK)
    footer(fig,.674,.972,.108,"Distinct credentials · 16/16 per cell",color=TEAL,step=step,size=SMALL_LABEL)


def draw_withdrawal(fig, dataset, step):
    columns=(
        ("opennhp","OpenNHP exit","Five interval-censored runs · seconds",BLUE,(5.90,6.18),
         (5.90,5.95,6.00,6.05,6.10,6.15),"s"),
        ("nftables","nftables cancellation","Five left-censored runs · milliseconds",TEAL,(0,153),
         (0,30,60,90,120,150),"ms"),
    )
    for i,(backend,title,description,color,limits,ticks,unit) in enumerate(columns):
        x=.012+i*.490
        end=x+.478
        axleft=x+.090
        width=.354
        rows=dataset[backend]["rows"]
        panel(fig,x,end,"ab"[i],title,description,step,color=color,head=.951,bottom=.105)
        run=axes(fig,[axleft,.535,width,.279],step,grid="x",left=False,bottom=False)
        run.set(xlim=limits,ylim=(5.5,.5),xticks=ticks,yticks=(1,2,3,4,5))
        run.tick_params(axis="x",labelbottom=False,bottom=False)
        run.tick_params(axis="y",length=0,pad=6)
        run.set_ylabel("Paired run",labelpad=5.4)
        for row,lo,hi in rows:
            if step>=9 and row%2==1:
                run.axhspan(row-.424,row+.424,fc=mix(color,.048),ec="none",zorder=0)
            origin=limits[0] if lo is None else lo
            if lo is not None:
                run.add_patch(Rectangle((lo,row-.25),hi-lo,.50,fc=mix(color,.16),ec="none",zorder=2))
            run.hlines(row,origin,hi,color=color,lw=1.43,ls="-" if lo is not None else (0,(3,2)),zorder=3)
            run.plot(origin,row,marker="o" if lo is not None else "<",mec=color,mew=1.12,
                     color=color,mfc=WHITE,ms=5.1,ls="none",clip_on=False,zorder=4)
            run.plot(hi,row,marker="|",mew=1.6,ms=7,color=color,ls="none",zorder=4)
            if step>=7:
                label=f"{hi:.3f}" if unit=="s" else f"{hi:.1f}"
                run.text(hi+(limits[1]-limits[0])*.032,row,label,va="center",color=INK,
                         fontsize=7.55,weight="bold",clip_on=False)
        if step>=8:
            figline(fig,[x+.019,end-.018],[.498]*2,GRID,.76)
        text(fig,x+.019,.460,"cd"[i],color=BLUE,bold=True,size=10.1)
        text(fig,x+.042,.460,"Empirical CDF bounds",color=INK,bold=True,size=9.65)
        c=axes(fig,[axleft,.227,width,.177],step,grid="both")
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
            c.fill_between(knots,lower,upper,step="post",facecolor=BLUE_WASH if i==0 else TEAL_WASH,edgecolor="none",zorder=1)
        selected=sorted(hi for _,_,hi in rows)
        c.scatter(selected,[(q+1)/len(rows) for q in range(len(rows))],marker="|",color=color,
                  s=22,linewidths=.86,zorder=6)
        c.step(knots,lower,where="post",color=color,lw=1.55,zorder=4)
        c.step(knots,upper,where="post",color=color,lw=1.26,ls=(0,(3.5,2.3)),zorder=5)
        if step>=10:
            c.tick_params(axis="x", pad=3.0 if step>=11 else 4.2)
            c.yaxis.set_label_coords(-.147,.50)
    handles=(
        Line2D([],[],label="Last success",marker="o",mfc=WHITE,mec=INK,ls="none",ms=4.7),
        Line2D([],[],label="First confirmed denial",marker="|",color=INK,ls="none",mew=1.35,ms=6.8),
        Line2D([],[],label="Left-censored",marker="<",mfc=WHITE,mec=INK,ls="none",ms=4.7),
        Line2D([],[],label="Lower CDF",color=INK,lw=1.3),
        Line2D([],[],label="Upper CDF",color=INK,ls=(0,(3,2)),lw=1.3),
    )
    fig.legend(handles=handles,ncol=5,loc="center",bbox_to_anchor=(.5,.056),frameon=False,
               fontsize=7.25,handlelength=1.32,handletextpad=.46,columnspacing=1.60)


BUDGETS = (10,50,100,200)
METHODS = (
    ("common_suffix","Common-suffix",BLUE,"o","-"),
    ("separable","Separable",SLATE,"s",(0,(5,2.6))),
    ("highs","HiGHS",AMBER,"^",(0,(1.25,1.75))),
)


def draw_budgets(fig, summary, step):
    panel(fig,.012,.309,"a","Timely exact returns","384 attempts per arm and budget",step,color=BLUE,bottom=.128)
    panel(fig,.317,.606,"b","Tail versus cutoff","Empirical p95 minus budget",step,color=BLUE,bottom=.128)
    panel(fig,.614,.988,"c","Paired returned costs","384 matched pairs, including late returns",step,color=TEAL)
    a=axes(fig,[.081,.260,.201,.545],step)
    b=axes(fig,[.387,.260,.193,.539],step)
    for ax,ticks,label,ymax in (
        (a,(0,25,50,75,100),"On-time exact returns",115),
        (b,(0,1,10,50),"p95 minus budget (ms)",85),
    ):
        ax.set(xlim=(0,211),ylim=(-4 if ax is a else 0,ymax),xticks=BUDGETS,yticks=ticks,xlabel="Wall budget (ms)",ylabel=label)
        ax.xaxis.labelpad=2.2
        ax.yaxis.labelpad=2.5
    b.set_yscale("symlog",linthresh=1)
    b.set_yticks((0,1,10,50),("0","1","10","50"))
    b.minorticks_off()
    b.tick_params(axis="y",pad=3.25)
    b.axhline(0,color=SLATE,lw=.95,ls=(0,(2.5,2.3)),zorder=2)
    b.axhspan(0,1,color=BLUE_WASH,lw=0,zorder=0)
    for key,label,color,marker,dash in METHODS:
        vals=[summary["by_budget_ms"][str(budget)][key] for budget in BUDGETS]
        kw=dict(label=label,color=color,marker=marker,ls=dash,mew=.95,
                ms=4.0 if key=="common_suffix" else 4.5,mfc=color if key=="common_suffix" else WHITE,mec=color,
                zorder=5 if key=="common_suffix" else 3,
                lw=1.85 if key=="common_suffix" else 1.5)
        a.plot(BUDGETS,[v["exact_within"] for v in vals],**kw)
        b.plot(BUDGETS,[v["p95_wall_ms"]-t for t,v in zip(BUDGETS,vals,strict=True)],**kw)
        if step>=7:
            first=vals[0]["exact_within"]
            yoff={"common_suffix":2,"separable":1,"highs":-2}[key]
            a.annotate(str(first),(10,first),xytext=(7 if key!="highs" else 14,yoff),textcoords="offset points",
                       color=color,fontsize=6.65,weight="bold")
    handles,labels=a.get_legend_handles_labels()
    fig.legend(handles,labels,ncol=3,loc="center",bbox_to_anchor=(.306,.077 if step>=11 else .096),
               frameon=False,fontsize=7.25,handlelength=1.6,handletextpad=.48,columnspacing=1.28)

    c=axes(fig,[.667,.276,.212,.436],step,grid="x",left=False)
    c.set(xlim=(0,384),ylim=(3.51,-.59),xticks=(0,192,384),yticks=range(4),
          yticklabels=BUDGETS)
    c.tick_params(axis="y",length=0,pad=6)
    c.set_xlabel("Pairs (all returns)",labelpad=2.8)
    hatches=("","","//") if step>=5 else ("","","")
    hues=(BLUE,BLUE_WASH,mix(AMBER,.25))
    for i,budget in enumerate(BUDGETS):
        values=summary["paired_return_costs"][str(budget)]["highs"]
        if step>=9:
            y=fig.transFigure.inverted().transform(c.transData.transform((0,i)))[1]
            figline(fig,[.656,.968],[y-.041]*2,GRID,.48)
        anchor=0
        for j,count in enumerate(values["all_return_lower_equal_higher"]):
            c.barh(i,count,left=anchor,height=.28,fc=hues[j],ec=(hues[j] if j!=2 else AMBER),
                   lw=.62,hatch=hatches[j],zorder=2)
            if count>=85:
                c.text(anchor+count/2,i,str(count),ha="center",va="center",weight="bold",fontsize=7.25,zorder=4,
                       bbox=dict(fc=hues[j],ec="none",pad=.12))
            anchor+=count
        if step>=7:
            low,tie,high=values["all_return_lower_equal_higher"]
            c.text(0,i-.25,str(low),ha="left",va="center",color=BLUE,weight="bold",fontsize=6.55)
            if high<85:
                c.text(384,i-.25,str(high),ha="right",va="center",color=AMBER,weight="bold",fontsize=6.55)
        y=fig.transFigure.inverted().transform(c.transData.transform((0,i)))[1]
        text(fig,.942,y,str(values["both_within_lower_equal_higher"][1]),ha="center",
             color=TEAL,bold=True,size=8.0)
    text(fig,.638,.764,"ms",ha="center",size=6.65,color=SLATE)
    if step>=8:
        text(fig,.942,.759,"Both timely",ha="center",size=7.45,bold=True)
    if step>=10:
        figline(fig,[.890,.890],[.276,.743],BOUND,.75)
    fig.legend(handles=legend_line(hues,("Suffix lower","Equal","HiGHS lower"),hatches=hatches),
               loc="center",bbox_to_anchor=(.802,.103),frameon=False,ncol=3,
               fontsize=7.15,handlelength=1.18,columnspacing=.80,handletextpad=.36)


ARMS = (
    ("local-union","Local greedy",SLATE,"s",(0,(4,2.3))),
    ("two-call-union","Two-call",AMBER,"o",(0,(1.25,1.65))),
    ("contingent-union","Contingent",BLUE,"D","-"),
)


def draw_composition(fig, data, step):
    panel(fig,.012,.328,"a","Exposure distribution","1,152 attempts per policy",step,color=BLUE,summary_size=SMALL_LABEL)
    panel(fig,.336,.653,"b","Paired exposure change","1,112 jointly completed trajectories",step,color=TEAL,summary_size=SMALL_LABEL)
    panel(fig,.661,.988,"c","Decision search effort","Expanded edges per dispatch decision",step,color=VIOLET,summary_size=SMALL_LABEL)
    a=axes(fig,[.080,.380,.225,.428],step,label_size=SMALL_LABEL)
    b=axes(fig,[.405,.380,.225,.327],step,label_size=SMALL_LABEL)
    c=axes(fig,[.689,.380,.266,.399],step,grid="x",left=False,label_size=SMALL_LABEL)
    a.set(xlim=(0,50),ylim=(-.015,1.047),yticks=(0,.25,.5,.75,1),xticks=(0,10,20,30,40,50),
          xlabel="Added endpoint–time cells",ylabel="Share with higher cost")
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
        a.step([0,*xs,50],[1,*[1-y for y in ys],0],where="post",color=color,ls=dash,
               lw=1.85 if i==2 else 1.48,zorder=3+i)
        y=.182-.047*i
        figline(fig,[.030,.056],[y,y],color,1.51,dash)
        text(fig,.065,y,label,size=SMALL_LABEL,bold=i==2,color=color)
        text(fig,.245,y,f"{mean(values):.3f}",ha="right",size=SMALL_LABEL,bold=step>=7)
        text(fig,.309,y,f"{values[ceil(.95*total)-1]}",ha="right",size=SMALL_LABEL,bold=step>=7)
    a.axhline(.05,color=SLATE,lw=.72,ls=(0,(2,2)),zorder=1)
    a.text(3,.081,"5% tail",fontsize=SMALL_LABEL,color=SLATE,va="bottom")
    if step>=9:
        figline(fig,[.028,.313],[.207]*2,BOUND,.62)
    text(fig,.245,.235,"Mean",ha="right",size=SMALL_LABEL,color=SLATE)
    text(fig,.309,.235,"p95",ha="right",size=SMALL_LABEL,color=SLATE)

    b.set(xlim=(-12.8,9.65),ylim=(0,31),xticks=(-12,-8,-4,0,4,8),yticks=(0,10,20,30),
          xlabel="Contingent − two-call (cells)",ylabel="Trajectories")
    b.xaxis.labelpad=2.45
    b.yaxis.labelpad=2.45
    if step>=5:
        b.axvspan(-12.8,0,fc=TEAL_WASH,ec="none",zorder=0)
        b.axvspan(0,9.65,fc=CORAL_WASH,ec="none",zorder=0)
    b.axvline(0,color=SLATE,lw=.92,ls=(0,(2.8,2.1)),zorder=2)
    p=dict(data["paired_frequency"])
    for value,n in sorted(p.items()):
        if value:
            color=TEAL if value<0 else CORAL
            b.bar(value,n,width=.72,fc=color if value<0 else mix(color,.22),ec=color,lw=.66,
                  hatch="//" if value>0 and step>=5 else None,zorder=4)
    lower,tied,higher=data["lower_tie_higher"]
    if step>=7:
        text(fig,.351,.769,f"Nonzero pairs (n = {lower+higher})",color=SLATE,size=SMALL_LABEL)
    text(fig,.351,.237,f"{lower} lower",color=TEAL,bold=True,size=SMALL_LABEL)
    text(fig,.493,.237,f"{tied:,} ties",ha="center",color=INK,bold=True,size=SMALL_LABEL)
    text(fig,.635,.237,f"{higher} higher",color=CORAL,bold=True,size=SMALL_LABEL,ha="right")
    if step>=9:
        anchor=.350
        for number,face,edge,hatch in ((lower,TEAL,TEAL,None),(tied,BLUE_WASH,SLATE,None),(higher,CORAL_WASH,CORAL,"///")):
            width=.286*number/sum(p.values())
            fig.add_artist(Rectangle((anchor,.193),width,.023,transform=fig.transFigure,
                                     fc=face,ec=edge,hatch=hatch,lw=.5))
            anchor+=width
    if step>=10:
        avg=sum(v*n for v,n in p.items())/sum(p.values())
        text(fig,.351,.117,f"Paired mean {avg:+.3f} cells · median 0".replace("-","−"),size=SMALL_LABEL,color=SLATE)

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
        c.hlines(y,lo,hi,color=color,lw=1.68,zorder=3)
        c.vlines((lo,hi),y-.085,y+.085,color=color,lw=.84,zorder=3)
        c.plot(av,y,marker=marker,mec=color,mew=1.06,mfc=color if i==2 else WHITE,ms=4.8,
               ls="none",zorder=4)
        c.text(.014,y+.25,label,transform=c.get_yaxis_transform(),color=INK,fontsize=SMALL_LABEL,
               weight="bold")
        if step>=7:
            c.text(.943 if step>=11 else .970,y+.25,"0" if av==0 else f"{av:.2f}",transform=c.get_yaxis_transform(),
                   color=color,ha="right",fontsize=SMALL_LABEL,weight="bold")
    text(fig,.678,.232,"Point: mean · range: median to p95",size=SMALL_LABEL,color=SLATE)
    if step>=8:
        figline(fig,[.677,.967],[.207]*2,BOUND,.62)
    text(fig,.678,.165,"No decision hit the 1,000-edge cap",size=SMALL_LABEL,color=SLATE)
    if step>=10:
        footer(fig,.674,.974,.101,f"{means['contingent-union']/means['two-call-union']:.1f}× mean work vs two-call",
               color=VIOLET,step=step,size=SMALL_LABEL)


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
    cli.add_argument("--input",type=Path,default=Path(__file__).with_name("data.json"))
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
