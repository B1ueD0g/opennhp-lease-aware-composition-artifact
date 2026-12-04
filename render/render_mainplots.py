"""Render the quantitative OpenNHP main-text plates from the frozen plot table."""
from __future__ import annotations

from argparse import ArgumentParser
from pathlib import Path
import json

import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch, Rectangle
from matplotlib.ticker import FixedLocator, FuncFormatter, PercentFormatter


THEME = {
    "ink": "#13243A", "muted": "#465C74", "faint": "#607386", "white": "#FFFFFF",
    "line": "#CCD9E6", "grid": "#E4EBF2", "canvas": "#F7FAFC",
    "blue": "#2455B8", "blue_bg": "#E7EFFD",
    "teal": "#007F73", "teal_bg": "#E3F4EF",
    "amber": "#A05D10", "amber_bg": "#F8EDDC",
    "coral": "#C74740", "coral_bg": "#F9E9E7",
    "violet": "#7453A6", "violet_bg": "#F0EAF9",
    "slate": "#51667F", "slate_bg": "#EAF0F5",
}
GRAY = dict(THEME, **{
    "ink": "#242424", "muted": "#454545", "faint": "#666666",
    "line": "#D4D4D4", "grid": "#E5E5E5", "canvas": "#F9F9F9",
    "blue": "#333333", "blue_bg": "#EEEEEE",
    "teal": "#656565", "teal_bg": "#F0F0F0",
    "amber": "#454545", "amber_bg": "#F6F6F6",
    "coral": "#414141", "coral_bg": "#EEEEEE",
    "violet": "#626262", "violet_bg": "#F2F2F2",
    "slate": "#737373", "slate_bg": "#F2F2F2",
})
STYLE = {
    "font.family": "DejaVu Sans", "font.size": 7.15, "axes.unicode_minus": True,
    "axes.linewidth": .55, "hatch.linewidth": .55, "pdf.fonttype": 42,
    "svg.fonttype": "none", "svg.hashsalt": "opennhp-tsc-20261204-editorial", "figure.facecolor": "white",
}
HEIGHTS = {"catalog-cost": 2.42, "native-binding": 2.61, "p2-workflows": 2.48, "anytime": 2.52}
FIG_WIDTH = 7.05

CATALOG = (
    ("singleton_objects", "Per-group singleton", "blue", "o", "-"),
    ("groups_of_eight", "Eight-member group", "amber", "s", (0, (3.7, 1.9))),
    ("singleton_shared", "Shared-set singleton", "teal", "D", (0, (4.5, 1.45, 1.0, 1.45))),
)
ARMS = (
    ("gated_static", "Gated + fixed", "slate", "s", "None"),
    ("gated", "Gated + lease-aware", "blue", "D", "None"),
    ("bundle", "Direct bundle", "violet", "^", "None"),
)
SOLVERS = (
    ("common_suffix", "Common-suffix", "blue", "o", "-"),
    ("separable", "Separable", "slate", "s", (0, (3.7, 1.9))),
)


def note(fig, x, y, label, theme, *, role="ink", size=7.0, weight="normal", ha="left"):
    return fig.text(x, y, label, ha=ha, va="center", color=theme[role],
                    fontsize=size, fontweight=weight, zorder=7)


def box(fig, left, bottom, width, height, theme, *, face="canvas", edge="line", radius=0.011):
    # Stretch is compensated so corners are physically round in the wide figure.
    patch = FancyBboxPatch(
        (left, bottom), width, height, boxstyle=f"round,pad=0,rounding_size={radius}",
        fc=theme[face], ec=theme[edge] if edge else "none", lw=.56,
        mutation_aspect=fig.get_figwidth() / fig.get_figheight(),
        transform=fig.transFigure, zorder=-4,
    )
    fig.add_artist(patch)
    return patch


def tile(fig, x, y, w, h, theme, *, face, edge=None, lw=.45):
    p = Rectangle((x, y), w, h, facecolor=theme[face], edgecolor=theme[edge] if edge else "none",
                  linewidth=lw, transform=fig.transFigure, zorder=-2)
    fig.add_artist(p)
    return p


def divider(fig, x1, x2, y, theme):
    line = Line2D([x1, x2], [y, y], transform=fig.transFigure, color=theme["line"], lw=.55)
    fig.add_artist(line)


def panel(fig, start, end, key, title, subtitle, theme, *, top=.885, bottom=.09, role="blue"):
    box(fig, start, bottom, end-start, top-bottom, theme, face="white")
    badge_y = top - .097
    tile(fig, start+.014, badge_y, .031, .079, theme, face=role)
    note(fig, start+.030, badge_y+.0395, key, theme, role="white", size=8.25,
         weight="bold", ha="center")
    note(fig, start+.054, badge_y+.038, title, theme, size=9.35, weight="bold")
    note(fig, start+.014, top-.141, subtitle, theme, role="muted", size=6.8)
    divider(fig, start+.014, end-.014, top-.181, theme)


def top_strip(fig, keys, info, theme):
    box(fig, .015, .905, .97, .086, theme)
    items = [
        Line2D([], [], label=label, color=theme[role], marker=marker, linestyle=dash,
               lw=1.65, ms=5.25, mfc="white" if role=="slate" else theme[role],
               mec=theme[role] if role=="slate" else "white", mew=.62)
        for _, label, role, marker, dash in keys
    ]
    fig.legend(handles=items, loc="center left", bbox_to_anchor=(.031, .949),
               frameon=False, fontsize=7.0, labelcolor=theme["ink"], ncols=len(items),
               handlelength=1.7, handletextpad=.42, columnspacing=1.12, borderaxespad=0)
    note(fig, .972, .949, info, theme, role="muted", size=6.75, ha="right")


def bottom_note(fig, x, label, theme, *, ha="left", role="muted"):
    note(fig, x, .035, label, theme, size=6.7, role=role, ha=ha)


def axes_style(ax, theme, *, grid="y", left=True):
    ax.set_facecolor("none")
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines["left"].set_visible(left)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color(theme["line"])
        ax.spines[spine].set_linewidth(.75)
    ax.tick_params(colors=theme["ink"], labelsize=7.0, length=2.5, width=.55, pad=2.3)
    ax.tick_params(axis="both", which="minor", length=0)
    ax.set_axisbelow(True)
    if grid:
        ax.grid(axis=grid, color=theme["grid"], lw=.64)


def curve(ax, x, y, role, dot, dash, theme):
    ax.plot(x,y, color=theme[role], marker=dot, ls=dash, lw=1.72, ms=5.15,
            mfc="white" if role=="slate" else theme[role],
            mec=theme[role] if role=="slate" else "white", mew=.65, zorder=4)


def data_label(ax, text, pos, offset, theme, *, role="ink", size=7.2, ha="center"):
    ax.annotate(text, pos, xytext=offset, textcoords="offset points", ha=ha, va="center",
                fontsize=size, color=theme[role], zorder=8, weight="bold")


def catalog_figure(fig, data, theme):
    entries = {(r["representation"],r["catalog_size"]):r for r in data["rows"]}
    sizes = sorted({r["catalog_size"] for r in data["rows"]})
    assert (sizes,len(entries),data["traces"],data["jobs"]) == ([128,1024,4096],9,90,3600)
    assert all(v["install_ms"]["n"]==10 and v["rates"]["250"]["p95_per_trace_ms"]["n"]==5 for v in entries.values())
    top_strip(fig, CATALOG, "90 installs  ·  3,600 scheduled grant jobs", theme)
    axis_specs = (
        (.015,.332,"a","Installed policy","Allow rules · log scale",(1,10,100,1000),(.72,9300)),
        (.342,.658,"b","Atomic installation","Milliseconds · log scale",(1,10,100),(.71,530)),
        (.668,.985,"c","Grant response","Median trace p95 (ms) · 250 jobs/s",(0,100,200,300,400),(0,470)),
    )
    axes = []
    for l,r,p,title,desc,ticks,extent in axis_specs:
        panel(fig,l,r,p,title,desc,theme)
        ax=fig.add_axes((l+.055,.227,r-l-.079,.453))
        axes_style(ax,theme)
        if p in "ab":
            ax.set_yscale("log")
        ax.set(xlim=(-.16,2.35),ylim=extent,xticks=range(3),
               xticklabels=[f"{v:,}" for v in sizes])
        ax.yaxis.set_major_locator(FixedLocator(ticks))
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v,_:f"{v:,.0f}"))
        ax.axvspan(1.79,2.27,color=theme["blue_bg"],alpha=.48,lw=0)
        x_ticks = ax.get_xticklabels()
        x_ticks[-1].set_color(theme["blue"])
        x_ticks[-1].set_fontweight("bold")
        note(fig,(l+r)/2,.135,"Catalog endpoints",theme,size=6.8,ha="center")
        axes.append(ax)
    a,b,c=axes
    c.axhline(15,color=theme["coral"],ls=(0,(2,2)),lw=.9,zorder=3)
    c.annotate("15 ms",(-.105,15),xytext=(1,4.7),textcoords="offset points",ha="left",
               color=theme["coral"],fontsize=6.60,zorder=4)
    for key, _, role, mark, dash in CATALOG:
        records = [entries[key,n] for n in sizes]
        rules = [r["allow_rules"] for r in records]
        installs = [r["install_ms"] for r in records]
        grants = [r["rates"]["250"]["p95_per_trace_ms"]["p50"] for r in records]
        curve(a,range(3),rules,role,mark,dash,theme)
        a_shift = (0,7) if role != "amber" else (0,-8)
        data_label(a,f"{rules[-1]:,}",(2,rules[-1]),a_shift,theme,role=role)
        times=[r["p50"] for r in installs]
        curve(b,range(3),times,role,mark,dash,theme)
        b.errorbar(range(3),times,yerr=[[t-v["min"] for t,v in zip(times,installs,strict=True)],
                                      [v["max"]-t for t,v in zip(times,installs,strict=True)]],
                   fmt="none",ecolor=theme[role],elinewidth=.92,capthick=.82,capsize=2.3,zorder=3)
        data_label(b,f"{times[-1]:.2f}",(2,times[-1]),(0,7 if role!="amber" else 9),theme,role=role)
        curve(c,range(3),grants,role,mark,dash,theme)
        c_shift = {"blue":(0,8),"amber":(1,-9.7),"teal":(1,8)}
        data_label(c,f"{grants[-1]:.0f}",(2,grants[-1]),c_shift[role],theme,role=role)
    bottom_note(fig,.022,"Installation: median and range over 10 installs per point.",theme)
    bottom_note(fig,.980,"Grant response includes queueing; five traces per point.",theme,ha="right")


def native_figure(fig, data, theme):
    assert (data["primary_alignment_ms"],data["resamples"]) == (500,50_000)
    top_strip(fig, ARMS, "All three routing arms completed every task",theme)
    fields=((.015,.291,"a","Kubernetes titles","kubernetes16",16),
            (.301,.576,"b","Istio titles","istio48",48))
    for l,r,p,title,key,n in fields:
        cohort=data["cohorts"][key]
        joined=cohort["coverage_by_relative_alignment_bound_ms"]["500"]
        assert (cohort["tickets"],joined)==(n,60*n)
        panel(fig,l,r,p,title,f"{n} tickets  ·  {joined:,} matched positions",theme)
        ax=fig.add_axes((l+.068,.255,r-l-.087,.419))
        axes_style(ax,theme,grid="both")
        ax.set(xlim=(2.093,2.418),ylim=(0,16.45),xticks=(2.1,2.2,2.3,2.4),yticks=(0,4,8,12,16))
        ax.yaxis.set_major_formatter(PercentFormatter(100,decimals=0))
        if p=="a":
            ax.set_ylabel("Added positions",fontsize=6.8,labelpad=2.7,color=theme["ink"])
        summary=cohort["arm_summary"]
        pts={key:(summary[key]["p50_s"],100*summary[key]["added_total"]/joined) for key,*_ in ARMS}
        start, end=pts["gated_static"],pts["gated"]
        ax.annotate("",end,start,arrowprops={"arrowstyle":"-|>","mutation_scale":8,
                                          "color":theme["blue"],"lw":1.0,"shrinkA":5,"shrinkB":4},
                    zorder=4)
        for key, _, role, mark, _ in ARMS:
            assert summary[key]["completed"]==n
            x,y=pts[key]
            ax.scatter(x,y,s=34,marker=mark,c=theme[role] if key!="gated_static" else "white",
                       edgecolor=theme[role],linewidth=.95,zorder=5)
            offsets={"gated_static":(-7,8),"gated":(7,-9),"bundle":(0,8)}
            data_label(ax,str(summary[key]["added_total"]),(x,y),offsets[key],theme,role=role)
        note(fig,(l+r)/2+.014,.163,"Median task time (s)",theme,size=6.8,ha="center")
        fixed=summary["gated_static"]["added_total"]
        lease=summary["gated"]["added_total"]
        tile(fig,l+.028,.101,r-l-.052,.045,theme,face="blue_bg")
        note(fig,(l+r)/2+.010,.124,f"{100*(fixed-lease)/fixed:.1f}% fewer added positions",theme,
             size=6.60,ha="center",role="blue",weight="bold")
    panel(fig,.586,.985,"c","Paired reachability change","Mean and descriptive 95% bootstrap interval",theme)
    ax=fig.add_axes((.733,.255,.233,.419))
    axes_style(ax,theme,grid="x",left=False)
    ax.set(xlim=(-4.35,4.35),ylim=(.47,4.55),xticks=(-4,-2,0,2,4),yticks=())
    ax.axvspan(-4.35,0,fc=theme["blue_bg"],lw=0,alpha=.64,zorder=0)
    ax.axvline(0,color=theme["slate"],ls=(0,(2.1,1.7)),lw=1.0,zorder=3)
    ax.axhline(2.5,color=theme["line"],lw=.65)
    ax.text(-2.18,4.38,"Fewer",ha="center",va="center",color=theme["blue"],
            fontsize=6.60,weight="bold")
    ax.text(2.18,4.38,"More",ha="center",va="center",color=theme["muted"],
            fontsize=6.60)
    for y,key,desc,contrast,role,mark in (
        (4,"kubernetes16","K8s lease − fixed","gated_minus_fixed","blue","D"),
        (3,"istio48","Istio lease − fixed","gated_minus_fixed","blue","D"),
        (2,"kubernetes16","K8s direct − lease","direct_minus_gated","violet","^"),
        (1,"istio48","Istio direct − lease","direct_minus_gated","violet","^"),
    ):
        delta=data["cohorts"][key][contrast]
        mean=delta["mean_added_delta"]
        lo,hi=delta["added_mean_ticket_pooled_bootstrap95"]
        ax.errorbar(mean,y,xerr=[[mean-lo],[hi-mean]],fmt=mark,color=theme[role],
                    ms=5.55,lw=1.22,capsize=2.6,capthick=.96,mec="white",mew=.55,zorder=5)
        ax.text(-4.42,y,desc,ha="right",va="center",fontsize=6.8,color=theme["ink"],clip_on=False)
    note(fig,.850,.163,"Difference per ticket",theme,size=6.8,ha="center")
    bottom_note(fig,.023,"Labels show counts; arrows and badges compare lease-aware with fixed.",theme)
    bottom_note(fig,.977,"Negative values mean fewer added positions.",theme,ha="right")


def anchored_segment(ax,x,y,width,height,theme,*,role,fill,hatch=None):
    p=Rectangle((x,y),width,height,fc=theme[fill],ec=theme[role],lw=.48,hatch=hatch,zorder=4)
    ax.add_patch(p)


def lifecycle_figure(fig,data,theme):
    app={(r["backend"],r["family"]):r["receipts"] for r in data["application"]}
    probes={(r["backend"],r["slot_ms"]):r for r in data["network"]}
    slots=data["nominal_slots_ms"]
    backends=data["backends"]
    families=data["families"]
    panel(fig,.015,.495,"a","Application receipts","64 verified windows  ·  256 MCP calls",theme,top=.986,bottom=.090)
    panel(fig,.505,.985,"b","Fresh TCP after cancellation",
          "Previously permitted, canceled roles  ·  40 planned per cell",theme,top=.986,bottom=.090)
    a=fig.add_axes((.031,.224,.444,.565))
    b=fig.add_axes((.522,.253,.445,.521))
    for ax in (a,b):
        ax.set(xlim=(0,1),ylim=(0,1))
        ax.axis("off")
    centers=(.274,.390,.504,.670,.788,.904)
    for i,(_,label) in enumerate(backends):
        x=centers[i*3]-.053
        w=centers[i*3+2]-x+.053
        a.add_patch(Rectangle((x,.817),w,.150,fc=theme["blue_bg" if i==0 else "slate_bg"],lw=0))
        a.text(x+w/2,.892,label,ha="center",va="center",fontsize=8,weight="bold",
               color=theme["blue" if i==0 else "ink"])
        for j,short in enumerate(("On time","Denial","Append")):
            a.text(centers[i*3+j],.727,short,ha="center",va="center",
                   fontsize=6.60,color=theme["muted"])
    totals=[sum(v[k][0] for v in app.values()) for k in range(3)]
    assert totals==[64,64,32]
    for row,(family,label) in enumerate(families):
        y=.592-row*.162
        if row%2==0:
            a.add_patch(Rectangle((0,y-.078),.985,.156,fc=theme["canvas"],lw=0))
        a.hlines(y-.080,0,.985,lw=.49,color=theme["line"])
        a.text(.008,y,label,va="center",fontsize=7.05,color=theme["ink"])
        for i,(backend,_) in enumerate(backends):
            for j,(num,den) in enumerate(app[backend,family]):
                role = "blue" if j==0 else "teal"
                x = centers[i*3+j]
                a.add_patch(Rectangle((x-.045,y-.053),.090,.106,fc=theme[f"{role}_bg"],
                                      ec=theme["line"],lw=.34))
                a.text(x,y,f"{num}/{den}",ha="center",va="center",
                       fontsize=7.15,color=theme[role],weight="bold")
    starts=(.231,.482,.733)
    width=.236
    for x,s in zip(starts,slots,strict=True):
        b.text(x+width/2,.932,f"{s/1000:.2f} s",ha="center",va="center",fontsize=7.85,
               color=theme["ink"],weight="bold")
    for i,(backend,label) in enumerate(backends):
        y=.59-i*.42
        b.text(.004,y+.025,label,va="center",fontsize=7.9,color=theme["ink"],weight="bold")
        for x,s in zip(starts,slots,strict=True):
            results=probes[backend,s]
            conn,deny,unknown=(results[q] for q in ("connected","linked_denial","unmatched"))
            matched=conn+deny
            assert matched+unknown==40
            b.add_patch(Rectangle((x,y-.150),width,.365,
                                  fc=theme["coral_bg" if conn else "teal_bg"],ec=theme["line"],lw=.65))
            b.add_patch(Rectangle((x,y-.150),.010,.365,
                                  fc=theme["coral" if conn else "teal"],lw=0))
            b.text(x+width/2,y+.101,f"{conn}/{matched}",ha="center",va="center",
                   fontsize=9.55,weight="bold",color=theme["coral" if conn else "teal"])
            offset=.010
            for val,role,fill,hatch in ((conn,"coral","coral_bg","xx"),
                                        (deny,"teal","teal",None),
                                        (unknown,"slate","white","////")):
                if val:
                    seg=(width-.020)*val/40
                    anchored_segment(b,x+offset,y-.034,seg,.054,theme,role=role,fill=fill,hatch=hatch)
                    offset+=seg
            if unknown:
                b.text(x+width/2,y-.105,f"{unknown} unmatched",ha="center",va="center",
                       fontsize=6.55,color=theme["muted"])
    for x,w,label,role in ((.032,.138,f"{totals[0]} on time","blue"),
                            (.174,.138,f"{totals[1]} denied","teal"),
                            (.316,.160,f"{totals[2]} verified appends","teal")):
        tile(fig,x,.117,w,.101,theme,face=f"{role}_bg")
        note(fig,x+w/2,.168,label,theme,size=7.05,role=role,weight="bold",ha="center")
    note(fig,.525,.214,"Connected ÷ matched",theme,role="muted",size=6.65)
    for x,label,role,fill,hatch in ((.526,"Connected","coral","coral_bg","xx"),
                                    (.662,"Linked denial","teal","teal",None),
                                    (.805,"Unmatched","slate","white","////")):
        anchored_segment(fig.add_axes((x,.131,.018,.045),frameon=False,xticks=[],yticks=[]),
                         0,0,1,1,theme,role=role,fill=fill,hatch=hatch)
        note(fig,x+.024,.154,label,theme,size=6.75)
    assert sum(data["late_matched_pairs"].values())==44
    bottom_note(fig,.022,"Denominators are per backend, workload family and receipt type.",theme)
    bottom_note(fig,.977,"44/48 late window pairs matched (22/24 per backend).",theme,ha="right")


def anytime_figure(fig,data,theme):
    stats={(r["budget_ms"],r["method"]):r for r in data["budget_stats"]}
    budgets=sorted({r["budget_ms"] for r in data["budget_stats"]})
    matrix=data["scale_counts_25ms"]
    assert len(stats)==6 and all(r["attempts"]==576 for r in stats.values())
    top_strip(fig,SOLVERS,"192 fixed layouts  ·  three repeats per layout",theme)
    panel(fig,.015,.320,"a","Exact certificates","On time  ·  576 attempts per point",theme)
    panel(fig,.330,.663,"b","Certified gap width","Median to empirical p95  ·  all attempts",theme)
    panel(fig,.673,.985,"c","Scale at 25 ms","Suffix / separable  ·  48 attempts each",theme)
    a=fig.add_axes((.072,.220,.226,.452))
    b=fig.add_axes((.399,.220,.242,.452))
    c=fig.add_axes((.745,.225,.219,.454))
    axes_style(a,theme)
    axes_style(b,theme,grid="x",left=False)
    a.set(xlim=(2.3,28.5),ylim=(0,376),xticks=budgets,yticks=(0,100,200,300))
    a.set_ylabel("Exact on time",color=theme["ink"],fontsize=6.75,labelpad=2)
    a.axvspan(8.2,11.8,fc=theme["blue_bg"],lw=0,alpha=.64)
    suffix=[stats[x,"common_suffix"]["exact_within"] for x in budgets]
    separable=[stats[x,"separable"]["exact_within"] for x in budgets]
    a.fill_between(budgets,separable,suffix,color=theme["blue_bg"],alpha=.6,lw=0,zorder=1)
    y_values=(2.65,1.60,.55)
    b.set(xlim=(-3.2,86),ylim=(0,3.2),xticks=(0,20,40,60,80),yticks=y_values,
          yticklabels=[f"{v} ms" for v in budgets])
    b.tick_params(axis="y",length=0,pad=2)
    b.axhspan(1.19,2.01,fc=theme["blue_bg"],lw=0,alpha=.64)
    for idx,(key,_,role,mark,dash) in enumerate(SOLVERS):
        counts=[stats[x,key]["exact_within"] for x in budgets]
        curve(a,budgets,counts,role,mark,dash,theme)
        for budget,n in zip(budgets,counts,strict=True):
            data_label(a,str(n),(budget,n),(0,8 if idx==0 else -9),theme,role=role)
        for j,budget in enumerate(budgets):
            t=stats[budget,key]
            lo,hi=t["median_gap"],t["p95_gap"]
            y=y_values[j]+(.16 if idx==0 else -.16)
            b.hlines(y,lo,hi,ls=dash,lw=1.36,color=theme[role],zorder=4)
            b.vlines(hi,y-.074,y+.074,lw=1.04,color=theme[role],zorder=4)
            b.scatter(lo,y,s=23,marker=mark,fc=theme[role] if idx==0 else "white",
                      ec=theme[role],linewidth=.73,zorder=5)
            if budget==10:
                data_label(b,f"{lo:g}",(lo,y),(3,5.8 if idx==0 else -7.0),theme,role=role,ha="left")
    note(fig,.176,.144,"Budget (ms)",theme,size=6.8,ha="center")
    note(fig,.522,.144,"Gap (endpoint–time cells)",theme,size=6.8,ha="center")
    c.set(xlim=(-.51,2.51),ylim=(3.51,-.51),xticks=range(3),yticks=range(4),
          xticklabels=data["stages"],yticklabels=data["candidates_per_stage"])
    c.tick_params(length=0,labelsize=7.0,colors=theme["ink"],pad=2.2)
    c.spines[:].set_visible(False)
    neutral=theme["canvas"]
    cmap=LinearSegmentedColormap.from_list("gain",(neutral,theme["blue_bg"],"#C2D6FC" if theme is THEME else "#CECECE"))
    max_gain=max(s-p for row in matrix for s,p in row)
    assert data["attempts_per_cell_and_method"]==48 and max_gain==15
    for i,row in enumerate(matrix):
        for j,(suffix,separable) in enumerate(row):
            gain=suffix-separable
            assert 0<=gain<=15 and suffix<=48
            c.add_patch(Rectangle((j-.455,i-.439),.91,.878,fc=cmap(gain/max_gain),ec=theme["line"],lw=.49))
            c.text(j,i-.08 if gain else i,f"{suffix} / {separable}",ha="center",va="center",
                   color=theme["ink"],fontsize=7.3,weight="bold" if gain else "normal")
            if gain:
                c.add_patch(Rectangle((j-.455,i+.345),.91*gain/max_gain,.093,fc=theme["blue"],lw=0))
                c.text(j,i+.19,f"+{gain}",ha="center",va="center",color=theme["blue"],fontsize=6.60,
                       weight="bold")
    c.set_ylabel("Candidates / stage",labelpad=2.2,fontsize=6.8,color=theme["ink"])
    note(fig,.860,.144,"Stages",theme,size=6.8,ha="center")
    gain=stats[10,"common_suffix"]["exact_within"]-stats[10,"separable"]["exact_within"]
    assert gain==52
    tile(fig,.015,.012,.304,.048,theme,face="blue_bg")
    note(fig,.027,.035,f"+{gain} exact returns at 10 ms",theme,role="blue",size=6.9,weight="bold")
    bottom_note(fig,.495,"Markers: medians   |: empirical p95",theme,ha="center")
    bottom_note(fig,.976,"Strip length encodes additional exact returns.",theme,ha="right")


BUILDERS = {
    "catalog-cost": catalog_figure, "native-binding": native_figure,
    "p2-workflows": lifecycle_figure, "anytime": anytime_figure,
}


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--data",type=Path,default=Path(__file__).with_name("mainplots-data.json"))
    cli.add_argument("--output",type=Path,default=Path("output"))
    cli.add_argument("--figure",choices=BUILDERS,action="append")
    args=cli.parse_args()
    data=json.loads(args.data.read_bytes())
    assert data["schema_version"]==1
    args.output.mkdir(parents=True,exist_ok=True)
    for name in args.figure or BUILDERS:
        for theme,suffix in ((THEME,""),(GRAY,"-gray")):
            with plt.rc_context(STYLE):
                figure=plt.figure(figsize=(FIG_WIDTH,HEIGHTS[name]))
                BUILDERS[name](figure,data[name],theme)
                base=args.output/(name+suffix)
                figure.savefig(base.with_suffix(".png"),dpi=190)
                if theme is THEME:
                    figure.savefig(base.with_suffix(".pdf"),metadata={"CreationDate":None,"ModDate":None})
                    figure.savefig(base.with_suffix(".svg"),metadata={"Date":None})
                plt.close(figure)


if __name__ == "__main__":
    main()
