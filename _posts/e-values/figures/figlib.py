"""Small SVG helper shared by the fig_*.py scripts of the e-values post.

It writes inline SVG to _includes/blog/e-values/fig-<name>.svg. The SVG carries
no colors or fonts of its own: every mark and label wears a class from
_sass/layout/_blog_ev_base.scss, so figures follow the page font and the
light/dark theme, and one series keeps one color across the post.

    fig = Fig("peeking", 760, 400, title="...", desc="...")
    ax = Axes(fig, x=64, y=56, w=560, h=280, xlim=(10, 10000), ylim=(0, 0.7), xlog=True)
    ax.grid_y([0, .1, .2]); ax.ticks_x([10, 100], ["10", "100"]); ax.baseline()
    ax.line(xs, ys, "ev-line ev-s-p")
    fig.save()

Design size: 760 units wide for a column figure, 960 for a wide one; one unit
is about one CSS pixel on a desktop screen.

Charts ship in two layouts so that nobody has to scroll sideways on a phone:
    Fig("peeking", 760, 400, ...)                 -> fig-peeking.svg         (shown above 600px)
    Fig("peeking", 380, 470, ..., narrow=True)    -> fig-peeking-narrow.svg  (shown at 600px and below)
Both go inside one <figure class="post-figure post-figure--chart">; CSS shows one of them.
Write the drawing code once as a function of the layout and call it twice.
"""
import json
from html import escape
from math import log10
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
OUT = HERE.parents[2] / "_includes" / "blog" / "e-values"


def load(name):
    """Read data/<name>.json (written by sim.py)."""
    return json.loads((DATA / (name + ".json")).read_text())


def num(v, nd=1):
    """Compact coordinate: at most nd decimals, no trailing zeros."""
    s = ("%." + str(nd) + "f") % v
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def attrs(**kw):
    out = []
    for k, v in kw.items():
        if v is None:
            continue
        k = k.rstrip("_").replace("_", "-")
        out.append(' %s="%s"' % (k, escape(str(v), quote=True)))
    return "".join(out)


def simplify(points, tol=0.35):
    """Ramer-Douglas-Peucker in pixel space; keeps a path visually identical with far fewer points."""
    n = len(points)
    if n < 3:
        return list(points)
    keep = [False] * n
    keep[0] = keep[-1] = True
    stack = [(0, n - 1)]
    while stack:
        a, b = stack.pop()
        (x1, y1), (x2, y2) = points[a], points[b]
        dx, dy = x2 - x1, y2 - y1
        norm = (dx * dx + dy * dy) ** 0.5 or 1.0
        worst, idx = 0.0, -1
        for i in range(a + 1, b):
            px, py = points[i]
            d = abs(dy * (px - x1) - dx * (py - y1)) / norm
            if d > worst:
                worst, idx = d, i
        if worst > tol:
            keep[idx] = True
            stack.append((a, idx))
            stack.append((idx, b))
    return [p for p, k in zip(points, keep) if k]


def path_d(points, close=False):
    d = "M" + " L".join("%s %s" % (num(x), num(y)) for x, y in points)
    return d + (" Z" if close else "")


class Fig:
    """An SVG canvas. `name` becomes the file name and the prefix of every id inside it."""

    def __init__(self, name, w, h, title, desc="", cls="", narrow=None):
        """narrow=None: a single layout. narrow=False / True: the desktop / phone layout of a chart pair."""
        self.name, self.w, self.h = name, w, h
        self.title, self.desc, self.narrow = title, desc, narrow
        self.key_ = name + ("-narrow" if narrow else "")          # file name and id prefix
        variant = {None: "", False: "ev-fig--wide", True: "ev-fig--narrow"}[narrow]
        self.cls = " ".join(c for c in (variant, cls) if c)
        self.parts = []
        self.defs = []
        self._n = 0

    def uid(self, kind="id"):
        self._n += 1
        return "ev-%s-%s%d" % (self.key_, kind, self._n)

    def add(self, markup):
        self.parts.append(markup)
        return self

    # -- primitives -----------------------------------------------------------
    def text(self, x, y, s, cls="ev-t-note", anchor=None, raw=False, **kw):
        """One line of text. Set raw=True to pass <tspan> markup through unescaped."""
        body = s if raw else escape(str(s))
        return self.add('<text x="%s" y="%s"%s>%s</text>' % (
            num(x), num(y), attrs(class_=cls, text_anchor=anchor, **kw), body))

    def lines(self, x, y, rows, cls="ev-t-note", anchor=None, lh=18, raw=False):
        """Several lines of text, top line at y, line height lh."""
        for i, row in enumerate(rows):
            self.text(x, y + i * lh, row, cls, anchor, raw=raw)
        return self

    def line(self, x1, y1, x2, y2, cls="ev-grid", **kw):
        return self.add('<line x1="%s" y1="%s" x2="%s" y2="%s"%s/>' % (
            num(x1), num(y1), num(x2), num(y2), attrs(class_=cls, **kw)))

    def path(self, d, cls="ev-line", **kw):
        return self.add('<path d="%s"%s/>' % (d, attrs(class_=cls, **kw)))

    def rect(self, x, y, w, h, cls="ev-box", rx=None, **kw):
        return self.add('<rect x="%s" y="%s" width="%s" height="%s"%s/>' % (
            num(x), num(y), num(w), num(h), attrs(class_=cls, rx=rx, **kw)))

    def circle(self, x, y, r=5, cls="ev-dot", **kw):
        return self.add('<circle cx="%s" cy="%s" r="%s"%s/>' % (num(x), num(y), num(r), attrs(class_=cls, **kw)))

    def open(self, cls=None, **kw):
        return self.add("<g%s>" % attrs(class_=cls, **kw))

    def close(self):
        return self.add("</g>")

    def key(self, x, y, color, kind="line", w=20):
        """A small colored mark that sits left of a label: kind = line | dot | swatch | dash.
        `color` is a series name: e | p | alt | mute | ink. y is the text baseline. Returns its width."""
        cy = y - 4.5
        if kind == "dot":
            self.circle(x + 5, cy, 5, "ev-dot ev-f-" + color)
            return 16
        if kind == "swatch":
            self.rect(x, cy - 5.5, 11, 11, "ev-bar ev-f-" + color, rx=2)
            return 17
        extra = " ev-line--dash" if kind == "dash" else ""
        self.line(x, cy, x + w, cy, "ev-line ev-s-" + color + extra)
        return w + 7

    def arrow(self, x1, y1, x2, y2, cls="ev-arrow", head=7):
        """A straight arrow with a small filled head at (x2, y2)."""
        dx, dy = x2 - x1, y2 - y1
        n = (dx * dx + dy * dy) ** 0.5 or 1.0
        ux, uy = dx / n, dy / n
        bx, by = x2 - ux * head, y2 - uy * head
        self.line(x1, y1, bx, by, cls)
        pts = [(x2, y2), (bx - uy * head * 0.5, by + ux * head * 0.5), (bx + uy * head * 0.5, by - ux * head * 0.5)]
        return self.add('<path d="%s" class="ev-arrowhead"/>' % path_d(pts, close=True))

    # -- output ---------------------------------------------------------------
    def svg(self):
        tid, did = "ev-%s-title" % self.key_, "ev-%s-desc" % self.key_
        head = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %s %s" width="100%%" role="img" aria-labelledby="%s%s" class="ev-fig ev-fig--%s%s">' % (
            num(self.w), num(self.h), tid, (" " + did) if self.desc else "", self.name,
            (" " + self.cls) if self.cls else "")
        out = [head, '<title id="%s">%s</title>' % (tid, escape(self.title))]
        if self.desc:
            out.append('<desc id="%s">%s</desc>' % (did, escape(self.desc)))
        if self.defs:
            out.append("<defs>%s</defs>" % "".join(self.defs))
        out.extend(self.parts)
        out.append("</svg>")
        return "\n".join(out) + "\n"

    def save(self, name=None):
        OUT.mkdir(parents=True, exist_ok=True)
        path = OUT / ("fig-%s.svg" % (name or self.key_))
        text = self.svg()
        assert "{{" not in text and "{%" not in text, "Liquid would choke on {{ or {% inside an include"
        path.write_text(text, encoding="utf-8")
        print("wrote %s (%.1f kB)" % (path.relative_to(HERE.parents[2]), len(text.encode()) / 1e3))
        return path


class Axes:
    """A plot rectangle with linear or log10 scales. Data in, pixels out."""

    def __init__(self, fig, x, y, w, h, xlim, ylim, xlog=False, ylog=False):
        self.fig, self.x, self.y, self.w, self.h = fig, x, y, w, h
        self.xlim, self.ylim, self.xlog, self.ylog = xlim, ylim, xlog, ylog
        self.clip = fig.uid("clip")
        fig.defs.append('<clipPath id="%s"><rect x="%s" y="%s" width="%s" height="%s"/></clipPath>' % (
            self.clip, num(x), num(y - 1), num(w), num(h + 2)))

    @staticmethod
    def _t(v, lim, log):
        a, b = lim
        if log:
            return (log10(v) - log10(a)) / (log10(b) - log10(a))
        return (v - a) / (b - a)

    def px(self, v):
        return self.x + self.w * self._t(v, self.xlim, self.xlog)

    def py(self, v):
        return self.y + self.h * (1 - self._t(v, self.ylim, self.ylog))

    @property
    def right(self):
        return self.x + self.w

    @property
    def bottom(self):
        return self.y + self.h

    # -- chrome ---------------------------------------------------------------
    def grid_y(self, ticks, labels=None, cls="ev-grid", label_cls="ev-t-tick", dx=-10):
        """Horizontal hairlines with tick labels at the left."""
        for i, t in enumerate(ticks):
            yy = self.py(t)
            self.fig.line(self.x, yy, self.right, yy, cls)
            if labels is not None and labels[i] is not None:
                self.fig.text(self.x + dx, yy + 4.5, labels[i], label_cls, "end")
        return self

    def grid_x(self, ticks, cls="ev-grid"):
        for t in ticks:
            xx = self.px(t)
            self.fig.line(xx, self.y, xx, self.bottom, cls)
        return self

    def ticks_x(self, ticks, labels=None, dy=21, mark=5, label_cls="ev-t-tick"):
        """Tick marks and labels under the baseline."""
        for i, t in enumerate(ticks):
            xx = self.px(t)
            if mark:
                self.fig.line(xx, self.bottom, xx, self.bottom + mark, "ev-tickmark")
            if labels is not None and labels[i] is not None:
                self.fig.text(xx, self.bottom + dy, labels[i], label_cls, "middle")
        return self

    def baseline(self, at=None):
        """The x-axis line; `at` is a y data value (default: bottom of the plot)."""
        yy = self.bottom if at is None else self.py(at)
        self.fig.line(self.x, yy, self.right, yy, "ev-axis")
        return self

    def xtitle(self, s, dy=45, anchor="middle", raw=False):
        x = {"start": self.x, "middle": self.x + self.w / 2, "end": self.right}[anchor]
        self.fig.text(x, self.bottom + dy, s, "ev-t-axis", anchor, raw=raw)
        return self

    def ytitle(self, s, dy=-14, dx=0, raw=False):
        """Axis title set horizontally above the top-left corner (never rotated)."""
        self.fig.text(self.x + dx, self.y + dy, s, "ev-t-axis", "start", raw=raw)
        return self

    # -- marks ----------------------------------------------------------------
    def points(self, xs, ys, tol=0.35):
        pts = [(self.px(a), self.py(b)) for a, b in zip(xs, ys)]
        return simplify(pts, tol) if tol else pts

    def line(self, xs, ys, cls="ev-line ev-s-e", clip=True, tol=0.35, **kw):
        d = path_d(self.points(xs, ys, tol))
        return self.fig.path(d, cls, clip_path=("url(#%s)" % self.clip) if clip else None, **kw)

    def area(self, xs, ys, base, cls="ev-area ev-f-e", tol=0.35):
        """Fill between a curve and a constant (number) or a second curve (list)."""
        top = self.points(xs, ys, tol)
        if isinstance(base, (int, float)):
            yb = self.py(base)
            bottom = [(top[-1][0], yb), (top[0][0], yb)]
        else:
            bottom = list(reversed(self.points(xs, base, tol)))
        return self.fig.path(path_d(top + bottom, close=True), cls, clip_path="url(#%s)" % self.clip)

    def hline(self, v, cls="ev-ref", x0=None, x1=None):
        yy = self.py(v)
        return self.fig.line(self.x if x0 is None else self.px(x0), yy, self.right if x1 is None else self.px(x1), yy, cls)

    def vline(self, v, cls="ev-ref", y0=None, y1=None):
        xx = self.px(v)
        return self.fig.line(xx, self.bottom if y0 is None else self.py(y0), xx, self.y if y1 is None else self.py(y1), cls)

    def dot(self, xv, yv, cls="ev-dot ev-f-e", r=5):
        return self.fig.circle(self.px(xv), self.py(yv), r, cls)

    def label(self, xv, yv, s, cls="ev-t-label", anchor=None, dx=0, dy=0, raw=False):
        return self.fig.text(self.px(xv) + dx, self.py(yv) + dy, s, cls, anchor, raw=raw)
