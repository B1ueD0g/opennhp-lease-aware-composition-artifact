"""Editable SVG primitives from the project figure implementation."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from subprocess import run
from xml.sax.saxutils import escape, quoteattr
import math

from PIL import ImageFont

INK = "#13243A"
SLATE = "#495C72"
WHITE = "#FFFFFF"
COBALT = "#2455B8"
TEAL = "#007F73"
RED = "#BF443B"
RULE = "#D3DEEA"

def value_str(value):
    return f"{value:.4f}".rstrip("0").rstrip(".") if isinstance(value, float) else str(value)


def attrs(**kwargs):
    return "".join(
        f" {key.replace('_', '-')}={quoteattr(value_str(value))}"
        for key, value in kwargs.items() if value is not None
    )


@lru_cache(maxsize=100)
def font(size, bold=False):
    names = ("Arial:style=Bold", "Liberation Sans:style=Bold") if bold else ("Arial", "Liberation Sans")
    for name in names:
        match = run(["fc-match", "-f", "%{file}", name], check=True,
                    text=True, capture_output=True).stdout
        if match and Path(match).exists():
            return ImageFont.truetype(match, size=round(size * 56))
    raise ValueError("An Arial or Liberation Sans metric-compatible font is required")


@dataclass(frozen=True)
class Bound:
    left: float
    top: float
    right: float
    bottom: float

    def contains(self, b, tol=0.05):
        return (self.left-tol <= b.left <= b.right <= self.right+tol
                and self.top-tol <= b.top <= b.bottom <= self.bottom+tol)

    def overlap(self, other):
        return (min(self.right, other.right) - max(self.left, other.left),
                min(self.bottom, other.bottom) - max(self.top, other.top))


class Art:
    def __init__(self, width, height, label, desc):
        self.width, self.height = width, height
        self.rectangles = []
        self.parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}pt" '
                      f'height="{height}pt" viewBox="0 0 {width} {height}" '
                      'font-family="Arial, Liberation Sans, sans-serif" role="img">',
                      f"<title>{escape(label)}</title><desc>{escape(desc)}</desc>"]
        self.texts = []
        self.tags = []
        self.arrows = []
        self.rect(0, 0, width, height, WHITE)

    @contextmanager
    def group(self, name):
        self.tags.append(name)
        self.parts.append(f'<g id="{name}">')
        yield
        self.parts.append("</g>")

    def rect(self, x, y, w, h, fill, stroke=None, sw=0.75, radius=0, dash=None):
        self.rectangles.append((x,y,w,h,fill))
        self.parts.append("<rect" + attrs(x=x, y=y, width=w, height=h, fill=fill,
                                         stroke=stroke, stroke_width=sw, rx=radius,
                                         stroke_dasharray=dash) + "/>")

    def path(self, d, color, width=1.05, fill="none", dash=None):
        self.parts.append("<path" + attrs(d=d, stroke=color, stroke_width=width, fill=fill,
                                         stroke_linecap="round", stroke_linejoin="round",
                                         stroke_dasharray=dash) + "/>")

    def line(self, x1, y1, x2, y2, color, width=1.05, dash=None):
        self.path(f"M {x1} {y1} L {x2} {y2}", color, width, dash=dash)

    def poly(self, points, color, stroke=None, width=0.8):
        coords = " ".join(f"{value_str(x)},{value_str(y)}" for x, y in points)
        self.parts.append("<polygon" + attrs(points=coords, fill=color, stroke=stroke,
                                             stroke_width=width) + "/>")

    def circle(self, x, y, r, fill, stroke=None, width=0.8):
        self.parts.append("<circle" + attrs(cx=x, cy=y, r=r, fill=fill, stroke=stroke,
                                            stroke_width=width) + "/>")

    def text(self, x, y, text, size=8.0, color=INK, bold=False, anchor="start", fit=None):
        fm = font(size, bold)
        a, b, c, d = fm.getbbox(text, anchor="ls")
        length = fm.getlength(text) / 56
        shift = {"start": 0, "middle": length / 2, "end": length}[anchor]
        bound = Bound(x + a/56 - shift, y + b/56, x + c/56 - shift, y + d/56)
        if fit is not None:
            assert fit.contains(bound), (text, bound, fit)
        self.texts.append((text, bound, size))
        self.parts.append("<text" + attrs(x=x, y=y, font_size=size, font_weight=700 if bold else 400,
                                          fill=color, text_anchor=anchor) + f">{escape(text)}</text>")

    def arrow(self, pts, color, width=1.12, dash=None, head=4.6):
        """Paint the head into the drawing so editors retain the entire connector."""
        (sx, sy), (x, y) = pts[-2:]
        d = math.hypot(x-sx, y-sy)
        assert d > head, (pts, head)
        ux, uy = (x-sx)/d, (y-sy)/d
        bx, by = x-ux*(head-0.4), y-uy*(head-0.4)
        side = head * 0.44
        shaft = pts[:-1] + [(bx, by)]
        self.path("M " + " L ".join(f"{value_str(a)} {value_str(b)}" for a, b in shaft),
                  color, width, dash=dash)
        if dash:
            # Dash phase may leave the last gap directly before the arrowhead.
            # A short solid terminal segment makes their connection explicit.
            link = min(2.8, d - head)
            self.line(bx-ux*link, by-uy*link, bx, by, color, width)
        self.poly([(x,y),(x-ux*head-uy*side,y-uy*head+ux*side),
                   (x-ux*head+uy*side,y-uy*head-ux*side)], color)
        self.arrows.append({"start": pts[0], "tip": pts[-1], "head_length": head,
                            "shaft_to_head_overlap": 0.4, "color": color, "dashed": bool(dash)})

    def icon(self, name, x, y, color, size=13.0):
        d = {
            "report": "M3 1.8h7l3 3v9.4H3z M10 1.8v3h3 M5.1 7.1h5.5 M5.1 9.3h5.5 M5.1 11.5h3.5",
            "detail": "M2.4 2.3h11.2v11.4H2.4z M2.4 5.8h11.2 M2.4 9.2h11.2 M6.3 5.8v7.9",
            "receipt": "M3 2h10v12l-2.6-1.6L8 14l-2.4-1.6L3 14z M5.4 7.7l1.6 1.6 3.6-3.6",
            "clock": "M13.7 8a5.7 5.7 0 1 1-11.4 0 5.7 5.7 0 1 1 11.4 0 M8 4.6v3.5l2.1 1.6",
            "knock": "M2.6 13.4h2.2l1.8-3.1 1.6 1.6 4.9-5.3 M10.6 5.9h3.1V9 M1.8 4.2v5.6 M3.8 5.4v3.2",
            "chain": "M6.4 5.7l1.8-1.8a2.7 2.7 0 0 1 3.8 3.8L10 9.4 M9.6 10.3l-1.8 1.8A2.7 2.7 0 0 1 4 8.3L6 6.6 M6.7 9.3l2.6-2.6",
            "selector": "M3.2 3.2h9.6v9.6H3.2z M5.7 5.7h4.6v4.6H5.7z M5.4 1.4v1.8 M10.6 1.4v1.8 M5.4 12.8v1.8 M10.6 12.8v1.8 M1.4 5.4h1.8 M1.4 10.6h1.8 M12.8 5.4h1.8 M12.8 10.6h1.8",
            "dispatch": "M8 1.7l5 2v3.1c0 3.3-2.2 5.7-5 7.5-2.8-1.8-5-4.2-5-7.5V3.7z M5.5 7.9l1.7 1.7 3.3-3.4",
            "route": "M5 8h3l4-3 M8 8l4 3 M3 6.2a1.8 1.8 0 1 1 0 3.6 1.8 1.8 0 1 1 0-3.6 M13 3.1a1.4 1.4 0 1 1 0 2.8 1.4 1.4 0 1 1 0-2.8 M13 10.1a1.4 1.4 0 1 1 0 2.8 1.4 1.4 0 1 1 0-2.8",
            "client": "M2 3h12v8H2z M5.3 13.3h5.4 M8 11v2.2 M4.9 5.2l1.8 1.7-1.8 1.7 M8.3 8.6h2.5",
            "server": "M2.3 2.8h11.4v4H2.3z M2.3 9.2h11.4v4H2.3z M4.5 4.8h.8 M4.5 11.2h.8 M7 4.8h4.6 M7 11.2h4.6",
            "firewall": "M2 3h12v10H2z M2 6.3h12 M2 9.7h12 M8 3v3.3 M5 6.3v3.4 M10.6 9.7V13",
            "service": "M2.2 3h11.6v10H2.2z M2.2 6.3h11.6 M4.7 8.6h2 M4.7 10.8h5.6",
            "retire": "M3 3h10v10H3z M6 6l4 4 M10 6l-4 4",
            "windows": "M2.4 2.5h11.2v4.2H2.4z M2.4 9.3h11.2v4.2H2.4z M5.1 4.6h5.8 M5.1 11.4h5.8",
            "probe": "M1.7 9.4h3.4l1.7-4.4 2.1 7 1.9-4.4h3.6",
            "measure": "M2.6 2.7v10.6h10.9 M5.2 10.4V8 M8.2 10.4V5.8 M11.2 10.4V3.9",
        }[name]
        self.parts.append(f'<g transform="translate({value_str(x)} {value_str(y)}) scale({size/16})" '
                          f'data-icon="{name}">')
        self.path(d, color, 1.35)
        self.parts.append("</g>")

    def header(self, label, title, x, y, color, width, rule=True, title_size=10.1):
        self.rect(x, y, 13, 13, color, radius=3.1)
        self.text(x+6.5, y+9.1, label, 8.6, WHITE, True, "middle")
        self.text(x+18, y+9.9, title, title_size, INK, True,
                  fit=Bound(x+18,y,x+width,y+15))
        if rule:
            self.line(x, y+17.3, x+width, y+17.3, color, 1.0)

    def box(self, x, y, w, h, name, note, font_size=8.3, note_size=7.3, fill=WHITE,
            stroke=RULE, accent=COBALT, icon=None, centered=False):
        self.rect(x, y, w, h, fill, stroke, 0.75, 4)
        left = x + 6.0
        if icon:
            self.icon(icon, x+5.1, y+(2.1 if h < 24 else 3.8), accent, 9.5)
            left = x+21
        if centered:
            self.text(x+w/2, y+(10.4 if h < 24 else 12.2), name, font_size, INK, True, "middle",
                      fit=Bound(x+3,y+1,x+w-3,y+h))
        else:
            self.text(left, y+(10.4 if h < 24 else 12.2), name, font_size, INK, True,
                      fit=Bound(left,y+1,x+w-3,y+h))
        self.text(x+w/2, y+h-4.4, note, note_size, SLATE, False, "middle",
                  fit=Bound(x+3,y+1,x+w-3,y+h))

    def mark(self, x, y, kind, radius=4.1):
        if kind == "failure":
            self.circle(x, y, radius, WHITE, SLATE, 0.95)
            self.line(x-1.5, y-1.5, x+1.5, y+1.5, SLATE, 0.95)
            self.line(x-1.5, y+1.5, x+1.5, y-1.5, SLATE, 0.95)
        elif kind == "added":
            self.rect(x-radius, y-radius, radius*2, radius*2, RED, radius=1.35)
            self.path(f"M {x-2} {y} l 1.4 1.35 l 2.35 -2.65", WHITE, 1.02)
        else:
            self.circle(x, y, radius, TEAL)
            self.path(f"M {x-2} {y} l 1.4 1.35 l 2.35 -2.65", WHITE, 1.02)

    def diamond(self, x, y, half, color):
        self.poly([(x-half,y),(x,y-half),(x+half,y),(x,y+half)], color)

    def svg(self):
        return "\n".join(self.parts + ["</svg>"]) + "\n"

    def validate(self):
        whole = Bound(0,0,self.width,self.height)
        for text, bound, size in self.texts:
            assert whole.contains(bound), (text,bound)
            assert size >= 7.05, (text,size)
        for i,(label, box, _) in enumerate(self.texts):
            for label_other, box_other, _ in self.texts[i+1:]:
                x, y = box.overlap(box_other)
                assert x < 0.3 or y < 0.25, (label,label_other,round(x,2),round(y,2))
        return {"labels":len(self.texts),"min_pt":min(s for _,_,s in self.texts),
                "arrows":len(self.arrows),"text_collisions":0}

