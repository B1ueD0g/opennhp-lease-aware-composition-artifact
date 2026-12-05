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

INK = "#182535"
WHITE = "#FFFFFF"

def value_str(value):
    return f"{value:.4f}".rstrip("0").rstrip(".") if isinstance(value, float) else str(value)


def attrs(**kwargs):
    return "".join(
        f" {key.replace('_', '-')}={quoteattr(value_str(value))}"
        for key, value in kwargs.items() if value is not None
    )


@lru_cache(maxsize=100)
def font(size, bold=False, mono=False):
    names = ("Courier New", "Liberation Mono") if mono else ("Arial", "Liberation Sans")
    for name in names:
        pattern = f"{name}:style=Bold" if bold else name
        match = run(["fc-match", "-f", "%{file}", pattern], check=True,
                    text=True, capture_output=True).stdout
        if match and Path(match).exists():
            return ImageFont.truetype(match, size=round(size * 56))
    raise ValueError("Arial-compatible and Courier New-compatible fonts are required")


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
        self.parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}pt" '
                      f'height="{height}pt" viewBox="0 0 {width} {height}" '
                      'font-family="Arial, Liberation Sans, sans-serif" role="img">',
                      f"<title>{escape(label)}</title><desc>{escape(desc)}</desc>"]
        self.texts = []
        self.arrows = []
        self.rect(0, 0, width, height, WHITE)

    @contextmanager
    def group(self, name):
        self.parts.append(f'<g id="{name}">')
        yield
        self.parts.append("</g>")

    def rect(self, x, y, w, h, fill, stroke=None, sw=0.75, radius=0, dash=None):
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

    def text(self, x, y, text, size=8.0, color=INK, bold=False, anchor="start", fit=None, mono=False):
        fm = font(size, bold, mono)
        a, b, c, d = fm.getbbox(text, anchor="ls")
        length = fm.getlength(text) / 56
        shift = {"start": 0, "middle": length / 2, "end": length}[anchor]
        bound = Bound(x + a/56 - shift, y + b/56, x + c/56 - shift, y + d/56)
        if fit is not None:
            assert fit.contains(bound), (text, bound, fit)
        self.texts.append((text, bound, size))
        family = "Courier New, Liberation Mono, monospace" if mono else None
        self.parts.append("<text" + attrs(x=x, y=y, font_size=size, font_weight=700 if bold else 400,
                                          font_family=family,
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

    def svg(self):
        return "\n".join(self.parts + ["</svg>"]) + "\n"

    def validate(self):
        whole = Bound(0,0,self.width,self.height)
        for text, bound, size in self.texts:
            assert whole.contains(bound), (text,bound)
            assert size >= 8, (text,size)
        for i,(label, box, _) in enumerate(self.texts):
            for label_other, box_other, _ in self.texts[i+1:]:
                x, y = box.overlap(box_other)
                assert x < 0.3 or y < 0.25, (label,label_other,round(x,2),round(y,2))
        return {"labels":len(self.texts),"min_pt":min(s for _,_,s in self.texts),
                "arrows":len(self.arrows),"text_collisions":0}

