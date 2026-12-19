"""Figure "peeking": false alarms on a fair coin when a rule is checked as the data arrive.

Run:  python3 fig_peeking.py     (draws data/peeking.json, written by sim.py)
Writes _includes/blog/e-values/fig-peeking.svg (desktop) and fig-peeking-narrow.svg (phone).
"""
from math import log10

from figlib import Axes, Fig, load

D = load("peeking")
Q = D["quoted"]
N = D["n"]
ALPHA = D["alpha"]

TITLE = "Peeking breaks the p-value\u2019s 5% guarantee"
SUB = "Share of 20,000 simulated fair coins called biased by flip n, when the rule is checked as the flips arrive"
DESC = ("Line chart on a logarithmic flip axis from 10 to 10,000 flips. Stopping at the first p-value below 0.05, "
        "checked after every flip, has called %s of fair coins biased by 100 flips, %s by 1,000 and %s by 10,000. "
        "Checking the p-value only every 100 flips still reaches %s. Stopping when the e-process reaches 20, checked "
        "after every flip, stays at %s, below the promised 5%%.")


def pct(v, nd=0):
    return ("%." + str(nd) + "f%%") % (100 * v)


SERIES = [  # key, color, name, value at 10,000 flips
    ("p_every_flip", "p", "p-value, checked every flip", pct(Q["10000"]["p_every_flip"])),
    ("p_every_100", "p", "p-value, checked every 100 flips", pct(Q["10000"]["p_every_100"])),
    ("e_every_flip", "e", "e-process, checked every flip", pct(Q["10000"]["e_every_flip"])),
]


def staircase():
    """The every-100-flips rule only changes at multiples of 100: draw it as the step function it is."""
    xs, ys = [100], [Q["100"]["p_every_100"]]                      # the rule first looks at flip 100
    for n, v in zip(N, D["p_every_100"]):
        if n <= 100:
            continue
        looks = [m for m in range(100 * (xs[-1] // 100 + 1), n + 1, 100)]
        if v > ys[-1] and len(looks) == 1:          # one look between two grid points: a clean riser
            xs += [looks[0], looks[0]]
            ys += [ys[-1], v]
        xs.append(n)
        ys.append(v)
    return xs, ys


def excess(lead):
    """The lead curve from the point where it first crosses the promised rate (found on the log flip axis)."""
    i = next(k for k, v in enumerate(lead) if v >= ALPHA)
    assert all(v >= ALPHA for v in lead[i:])                 # a cumulative share never comes back down
    xs, ys = list(N[i:]), list(lead[i:])
    if i and lead[i] > ALPHA:
        t = (ALPHA - lead[i - 1]) / (lead[i] - lead[i - 1])
        xs.insert(0, 10 ** (log10(N[i - 1]) + t * (log10(N[i]) - log10(N[i - 1]))))
        ys.insert(0, ALPHA)
    return xs, ys


def wrap(text, width):
    rows, row = [], ""
    for word in text.split():
        if row and len(row) + 1 + len(word) > width:
            rows.append(row)
            row = word
        else:
            row = (row + " " + word).strip()
    return rows + [row]


def draw(narrow):
    if narrow:
        W = 380
        title_rows, sub_rows = wrap(TITLE, 44), wrap(SUB, 56)
    else:
        W = 760
        title_rows, sub_rows = [TITLE], [SUB]
    y = 18
    parts = []                                           # (kind, y, payload) collected before the height is known
    for row in title_rows:
        parts.append(("title", y, row))
        y += 22
    y += -2
    for row in sub_rows:
        parts.append(("sub", y, row))
        y += 18

    if narrow:
        legend_y = y + 14                                # legend rows sit between the subtitle and the plot
        plot_y = legend_y + 22 * len(SERIES) + 42
        px0, pw, ph = 40, W - 40 - 12, 232
    else:
        plot_y = y + 32
        px0, pw, ph = 46, 458, 272
    H = plot_y + ph + 54

    q = Q["10000"]
    fig = Fig("peeking", W, H, title=TITLE + ".",
              desc=DESC % (pct(Q["100"]["p_every_flip"]), pct(Q["1000"]["p_every_flip"]), pct(q["p_every_flip"]),
                           pct(q["p_every_100"]), pct(q["e_every_flip"])),
              narrow=narrow)
    for kind, yy, row in parts:
        fig.text(0, yy, row, "ev-t-title" if kind == "title" else "ev-t-sub")

    ax = Axes(fig, px0, plot_y, pw, ph, (10, 10000), (0, 0.65), xlog=True)
    ax.grid_y([0.2, 0.4, 0.6], ["20%", "40%", "60%"])
    fig.text(px0 - 10, ax.py(0) + 4.5, "0%", "ev-t-tick", "end")
    ax.ticks_x([10, 100, 1000, 10000], ["10", "100", "1,000", None if narrow else "10,000"])
    if narrow:                                           # the last tick label would run off the phone's edge
        fig.text(ax.right + 8, ax.bottom + 21, "10,000", "ev-t-tick", "end")
    ax.ytitle("fair coins called biased so far")
    ax.xtitle("flips so far (log scale)")

    # the excess over the promised rate, as a quiet wash: only the band between the 5% line and the lead curve,
    # starting at the exact point where the curve crosses the line (nothing is tinted in the allowed zone below)
    lead = D["p_every_flip"]
    ex, ey = excess(lead)
    ax.area(ex, ey, ALPHA, "ev-area ev-f-p", tol=0.2)
    ax.baseline()

    # promised rate: a named reference line
    ax.hline(ALPHA)
    sx, sy = staircase()
    ax.line(sx, sy, "ev-line ev-s-p ev-a-second", tol=0.2)
    ax.line(N, D["e_every_flip"], "ev-line ev-s-e")
    ax.line(N, lead, "ev-line ev-line--bold ev-s-p")
    fig.text(ax.right - 10, ax.py(ALPHA) - 8, "promised rate 5%", "ev-t-note", "end")

    # the lead curve at 100 and 1,000 flips: the two numbers the text quotes
    for n in (100, 1000):
        v = Q[str(n)]["p_every_flip"]
        ax.dot(n, v, "ev-dot ev-f-p", r=4)
        ax.label(n, v, pct(v), "ev-t-note ev-t-strong ev-halo", "end", dx=-9, dy=-8)

    # end dots, then the labels: beside the line ends on desktop, a small legend table on the phone
    ends = [(k, c, name, val, q[k]) for k, c, name, val in SERIES]
    for k, c, name, val, v in ends:
        ax.dot(10000, v, "ev-dot ev-f-" + c + ("" if k == "p_every_100" else ""), r=4 if k == "p_every_100" else 5)

    if narrow:
        fig.text(W, legend_y - 6, "by 10,000 flips", "ev-t-note", "end")
        for i, (k, c, name, val, v) in enumerate(ends):
            yy = legend_y + 18 + 22 * i
            cy = yy - 4.5
            fig.line(0, cy, 20, cy, "ev-line ev-s-" + c + (" ev-a-second" if k == "p_every_100" else " ev-line--bold" if k == "p_every_flip" else ""))
            fig.text(28, yy, name, "ev-t-body")
            fig.text(W, yy, val, "ev-t-body ev-t-num", "end")
    else:
        lx = ax.right + 15
        for k, c, name, val, v in ends:
            yy = ax.py(v) + 5
            if k == "e_every_flip":
                yy += 2                                   # clear of the dashed 5% line
            fig.text(lx + 28, yy, val, "ev-t-body ev-t-num", "end")       # one right-aligned column of values,
            fig.text(lx + 35, yy, name, "ev-t-body")                      # so the three names start on one edge
    fig.save()


draw(False)
draw(True)
print("numbers shown:", {k: v for k, _, _, v in SERIES}, "| lead at 100:", pct(Q["100"]["p_every_flip"]), "at 1,000:", pct(Q["1000"]["p_every_flip"]))
