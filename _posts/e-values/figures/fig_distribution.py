"""Figure: what an e-value looks like under the null and under an alternative.

Run:  python3 fig_distribution.py
Tabulates the exact distribution of the uniform-mixture e-value of n = 400 coin flips,
E = 2^n / ((n + 1) C(n, h)) for h heads, in rational arithmetic: h ~ Binomial(400, 1/2) under the
null and h ~ Binomial(400, 3/5) under the alternative. One bar holds one tenfold range of E, so the
40-odd head counts that carry the mass do not fall unevenly into narrow bins. The quoted numbers are
checked against data/distribution.json (written by sim.py). Writes
_includes/blog/e-values/fig-distribution.svg (desktop) and fig-distribution-narrow.svg (phone).
"""
from fractions import Fraction
from math import comb, log10

from figlib import Axes, Fig, load, num

N = 400
THRESHOLD = 20                          # reject at E >= 1/alpha, alpha = 0.05
LO, HI = -2, 10                         # the axis runs from 10^-2 to 10^10, one bar per decade


def tabulate():
    """Exact shares per decade of E, and the numbers the figure quotes."""
    two_n = 2 ** N
    atoms = []                          # (E, P under the null, P under 60% heads), one per head count
    for h in range(N + 1):
        c = comb(N, h)
        atoms.append((Fraction(two_n, (N + 1) * c), Fraction(c, two_n),
                      c * Fraction(3, 5) ** h * Fraction(2, 5) ** (N - h)))
    atoms.sort(key=lambda a: a[0])
    ten = Fraction(10)

    def share(i, lo=None, hi=None):
        return float(sum(a[i] for a in atoms if (lo is None or a[0] >= lo) and (hi is None or a[0] < hi)))

    def median(i):
        acc = Fraction(0)
        for a in atoms:
            acc += a[i]
            if acc >= Fraction(1, 2):
                return float(a[0])

    assert sum(a[0] * a[1] for a in atoms) == 1                  # the mean under the null is exactly 1
    return dict(
        bins_null=[share(1, ten ** k, ten ** (k + 1)) for k in range(LO, HI)],
        bins_alt=[share(2, ten ** k, ten ** (k + 1)) for k in range(LO, HI)],
        null_below_1=share(1, hi=1), null_ge_t=share(1, lo=THRESHOLD), alt_ge_t=share(2, lo=THRESHOLD),
        median_null=median(1), median_alt=median(2),
        off_axis=max(share(1, hi=ten ** LO) + share(1, lo=ten ** HI), share(2, hi=ten ** LO) + share(2, lo=ten ** HI)))


S = tabulate()
Q = load("distribution")                # the same numbers as sim.py quotes them in the post
for mine, theirs in ((S["null_below_1"], Q["p_null_le_1"]), (S["null_ge_t"], Q["p_null_ge_20"]),
                     (S["alt_ge_t"], Q["p_alt_ge_20"]), (S["median_null"], Q["median_null"]),
                     (S["median_alt"], Q["median_alt"])):
    assert abs(mine - theirs) < 1e-9 * max(1.0, theirs), (mine, theirs)
assert S["off_axis"] < 1e-3             # what the axis leaves out is far below one pixel


def tw(s, size=14.5, bold=False):
    """Rough text width in SVG units for the page font (Source Sans Pro)."""
    return len(s) * size * (0.5 if bold else 0.465)


def wrap(s, width, size, bold=False):
    rows, cur = [], ""
    for word in s.split():
        trial = (cur + " " + word).strip()
        if cur and tw(trial, size, bold) > width:
            rows.append(cur)
            cur = word
        else:
            cur = trial
    return rows + [cur]


def header(fig, title, sub_rows):
    """Headline, wrapped to the figure width, and the subtitle rows as given (the width estimate of wrap()
    runs wide and would leave a one-word last row). Returns the baseline of the last row."""
    y = 18
    for row in wrap(title, fig.w, 16.5, True):
        fig.text(0, y, row, "ev-t-title")
        y += 21
    y += 1
    for row in sub_rows:
        fig.text(0, y, row, "ev-t-sub")
        y += 18
    return y - 18


def p10(k):
    """Tick label for 10^k with a raised exponent (tspan, so the page font is used)."""
    return '10<tspan dy="-5.5" class="ev-b-sup">%s</tspan>' % str(k).replace("-", "\u2212")


def bar(fig, x, w, y_base, h, cls, r=3.5):
    """A bar with a rounded data end and a square foot on the baseline."""
    r = min(r, h, w / 2)
    top = y_base - h
    d = "M%s %s L%s %s Q%s %s %s %s L%s %s Q%s %s %s %s L%s %s Z" % (
        num(x), num(y_base), num(x), num(top + r), num(x), num(top), num(x + r), num(top),
        num(x + w - r), num(top), num(x + w), num(top), num(x + w), num(top + r), num(x + w), num(y_base))
    fig.path(d, cls)


def pin(fig, x, y):
    """A small upward marker under the axis at x: where a quoted value (a median, a mean) sits."""
    fig.path("M%s %s L%s %s L%s %s Z" % (num(x), num(y + 1.5), num(x - 4.5), num(y + 9), num(x + 4.5), num(y + 9)),
             "ev-b-mark")


def pct(v, nd=0):
    return ("%." + str(nd) + "f%%") % (100 * v)


def short(v):
    """0.0799 -> 0.08, 192.9 -> 193"""
    return ("%.2f" % v) if v < 1 else ("%.0f" % v)


NAMES = {-2: "0.01", -1: "0.1", 0: "1", 1: "10", 2: "100"}
E = '<tspan class="ev-t-it">E</tspan>'
B = '<tspan class="ev-t-strong">%s</tspan>'


def draw(narrow):
    W = 380 if narrow else 760
    title = "An e-value stays small when the null is true and grows when it is false"
    sub = ["Exact distribution of the mixture e-value after 400 coin flips,",
           "one bar per tenfold range (binomial arithmetic, not a simulation)"]
    if not narrow:
        sub = [" ".join(sub)]
    fig = Fig("distribution", W, 10, narrow=narrow, title=title,
              desc="Two histograms on one logarithmic e-value axis from 0.01 to 10 to the power 10, one bar per "
                   "tenfold range, with the same percentage scale. For a fair coin, 66 percent of outcomes give an "
                   "e-value between 0.01 and 0.1 and 32 percent between 0.1 and 1, so 98 percent are below 1 and the "
                   "median is 0.08; the mean is exactly 1, and only 0.08 percent of outcomes reach 20, far below the "
                   "5 percent that Markov's inequality allows. For a coin with 60 percent heads the bars spread from "
                   "0.1 to 10 million, 75 percent of outcomes reach 20, and the median is 193.")
    y = header(fig, title, sub)

    left = 40 if narrow else 46
    pw = W - left - 16
    unit = 2.6                             # SVG units per percentage point, the same in both panels
    step = pw / (HI - LO)
    xt = lambda v: left + pw * (v - LO) / (HI - LO)              # log10(E) -> x
    x_t = xt(log10(THRESHOLD))
    labeled = [-1, 1, 3, 5, 7, 9] if narrow else list(range(LO, HI + 1))

    panels = [
        dict(name="Fair coin: the null is true", color="mute", bins=S["bins_null"], ymax=70,
             median=S["median_null"],
             stat=(B % pct(S["null_ge_t"], 2)) + " of outcomes reach 20",
             stat_note="Markov\u2019s inequality allows up to 5%"),
        dict(name="Coin with 60% heads: the null is false", color="e", bins=S["bins_alt"], ymax=40,
             median=S["median_alt"],
             stat=(B % pct(S["alt_ge_t"])) + " of outcomes reach 20", stat_note=None),
    ]
    ref_name = "reject at " + E + " \u2265 20" + ("" if narrow else " (1/\u03b1 for \u03b1 = 0.05)")

    for i, p in enumerate(panels):
        # panel heading, with the swatch of its bars
        y += 34 if i else 32
        kw = fig.key(0, y, p["color"], "swatch")
        fig.text(kw + 2, y, p["name"], "ev-b-panel")
        if i == 0:
            y += 24
            fig.text(left, y, "share of outcomes (same scale in both panels)", "ev-t-axis")
        top = y + 14
        ph = unit * p["ymax"]
        ax = Axes(fig, left, top, pw, ph, (LO, HI), (0, p["ymax"]))
        bottom = ax.bottom

        fig.rect(x_t, top, ax.right - x_t, ph, "ev-b-zone")      # where the test rejects: a quiet wash
        ticks = [t for t in (20, 40, 60) if t <= p["ymax"]]
        ax.grid_y(ticks, ["%d%%" % t for t in ticks], dx=-8)
        for j, share in enumerate(p["bins"]):
            h = unit * 100 * share
            if share >= 1e-3:
                h = max(h, 1.0)               # keep a hairline for a decade that holds at least 0.1%
            if h >= 0.5:
                bar(fig, left + j * step + 1, step - 2, bottom, h, "ev-bar ev-f-" + p["color"])
        fig.line(x_t, top, x_t, bottom, "ev-ref")
        # where the rejection line crosses a bar, its dashes turn to the page color so that they stay visible
        h_cross = unit * 100 * p["bins"][int(log10(THRESHOLD)) - LO]
        knock = fig.uid("clip")
        fig.defs.append('<clipPath id="%s"><rect x="%s" y="%s" width="8" height="%s"/></clipPath>' % (
            knock, num(x_t - 4), num(bottom - h_cross), num(h_cross)))
        fig.line(x_t, top, x_t, bottom, "ev-b-cut", clip_path="url(#%s)" % knock)
        ax.baseline()
        for k in range(LO, HI + 1):
            fig.line(xt(k), bottom, xt(k), bottom + 5, "ev-tickmark")

        # what lands in the rejection zone, written at the same place in both panels
        ty = top + 19
        if i == 0:
            fig.text(x_t + 9, ty, ref_name, "ev-t-note", raw=True)
            ty = top + unit * 10 + 22         # below the 60% gridline
        fig.text(x_t + 9, ty, p["stat"], "ev-t-body", raw=True)
        if p["stat_note"]:
            fig.text(x_t + 9, ty + 18, p["stat_note"], "ev-t-note")

        # under the axis: the mean and the median as markers, and the decades under the last panel
        row_a, row_b = bottom + 21, bottom + 40
        if i == 0:
            pin(fig, xt(0), bottom)
            fig.text(xt(0) + 9, row_a, "mean exactly " + (B % "1") + "; " + (B % pct(S["null_below_1"])) +
                     " of outcomes are below it", "ev-t-note", raw=True)
        else:
            for k in labeled:
                fig.text(xt(k), row_a, NAMES.get(k, p10(k)), "ev-t-tick", "middle", raw=True)
        xm = xt(log10(p["median"]))
        pin(fig, xm, bottom)
        fig.path("M%s %s L%s %s L%s %s" % (num(xm), num(bottom + 9), num(xm), num(row_b - 4.5),
                                           num(xm + 6), num(row_b - 4.5)), "ev-leader")
        fig.text(xm + 10, row_b, "median " + (B % short(p["median"])), "ev-t-note", raw=True)
        y = row_b

    fig.text(left + pw / 2, y + 24, "e-value " + E + " after 400 flips (log scale)", "ev-t-axis", "middle", raw=True)
    fig.h = y + 33
    fig.save()


if __name__ == "__main__":
    draw(False)
    draw(True)
