"""Figure "price": how many flips each test needs on a 60%-heads coin, one planned look vs. checking every flip.

Run:  python3 fig_price.py     (draws data/price.json, written by sim.py)
Writes _includes/blog/e-values/fig-price.svg (desktop) and fig-price-narrow.svg (phone).
"""
from figlib import Axes, Fig, load

D = load("price")
Q = D["quoted"]
N = D["n"]
XMAX = 600
LEVEL = 0.8

# key, color, name, flips needed for 80%
SERIES = [
    ("z_power_smooth", "p", "z-test", Q["z_n_for_80"]),
    ("lr_right", "alt", "likelihood-ratio e-process, right guess", Q["lr_n_for_80"]),
    ("mixture", "e", "mixture e-process", Q["mixture_n_for_80"]),
]
# the key is grouped by regime; each group says in two words where its curves come from (the caption has the detail)
GROUPS = [("one look at a planned n (exact power)", SERIES[:1]), ("checked after every flip (simulated)", SERIES[1:])]
for key, _, _, n80 in SERIES:                      # every marked crossing sits on its drawn curve
    assert D[key][n80 - 1] >= LEVEL > D[key][n80 - 2], key

TITLE = "Flexibility has a price: more flips for the same power"
TITLE_NARROW = ["Flexibility has a price:", "more flips for the same power"]
SUB = ["Share of experiments on a coin with 60% heads that have rejected \u201cthe coin is fair\u201d by flip n"]
SUB_NARROW = ["Share of experiments on a coin with 60% heads that",
              "have rejected \u201cthe coin is fair\u201d by flip n"]
DESC = ("Three rising curves over 0 to %d flips. A z-test run once at a planned sample size reaches 80%% power at "
        "%d flips. Checked after every flip, the likelihood-ratio e-process with the right guess reaches 80%% "
        "rejections at %d flips and the mixture e-process at %d flips." % (XMAX, SERIES[0][3], SERIES[1][3], SERIES[2][3]))


def table(fig, x0, x1, y, lh):
    """The key, grouped by regime, with the flips each test needs. Returns the y below the last row."""
    fig.text(x0, y, "flips needed to reach 80%", "ev-t-note ev-t-strong")
    y += lh + 3
    for group, rows in GROUPS:
        fig.text(x0, y, group, "ev-t-note")
        y += lh
        for key, color, name, n80 in rows:
            fig.line(x0, y - 4.5, x0 + 20, y - 4.5, "ev-line ev-s-" + color)
            fig.text(x0 + 28, y, name, "ev-t-body")
            fig.text(x1, y, str(n80), "ev-t-body ev-t-num", "end")
            y += lh
        y += 5
    return y - 5


def draw(narrow):
    W = 380 if narrow else 760
    title_rows = TITLE_NARROW if narrow else [TITLE]
    sub_rows = SUB_NARROW if narrow else SUB
    sub_y = 18 + 22 * (len(title_rows) - 1) + 20
    y = sub_y + 18 * (len(sub_rows) - 1)

    lh = 21
    if narrow:
        table_y = y + 30
        table_h = (lh + 3) + 2 * lh + 3 * lh + 5
        plot_y = table_y + table_h + 34
        px0, pw, ph = 40, 380 - 40 - 12, 236
    else:
        plot_y = y + 48
        px0, pw, ph = 46, 760 - 46 - 16, 300
    H = plot_y + ph + 54

    fig = Fig("price", W, H, title=TITLE + ".", desc=DESC, narrow=narrow)
    for i, row in enumerate(title_rows):
        fig.text(0, 18 + 22 * i, row, "ev-t-title")
    for i, row in enumerate(sub_rows):
        fig.text(0, sub_y + 18 * i, row, "ev-t-sub")

    ax = Axes(fig, px0, plot_y, pw, ph, (0, XMAX), (0, 1.03))
    ax.grid_y([0.2, 0.4, 0.6, 1.0], ["20%", "40%", "60%", "100%"])
    fig.text(px0 - 10, ax.py(0) + 4.5, "0%", "ev-t-tick", "end")
    fig.text(px0 - 10, ax.py(LEVEL) + 4.5, "80%", "ev-t-tick", "end")
    xt = list(range(0, XMAX + 1, 200 if narrow else 100))
    ax.ticks_x(xt, [str(t) for t in xt])
    ax.ytitle("share that have rejected \u201cthe coin is fair\u201d")
    ax.xtitle("number of flips, n")
    ax.baseline()

    # the 80% level: a named reference line
    ax.hline(LEVEL)
    fig.text(ax.right - 4, ax.py(LEVEL) + 19, "80% have rejected", "ev-t-note", "end")

    xs = [n for n in N if n <= XMAX]
    for key, color, name, n80 in reversed(SERIES):
        ax.line(xs, D[key][:len(xs)], "ev-line ev-s-" + color, tol=0.25)

    # where each curve reaches 80%: a dot on the line; the flip counts are printed once, in the key
    r = 4.5 if narrow else 5
    for key, color, name, n80 in SERIES:
        ax.dot(n80, LEVEL, "ev-dot ev-f-" + color, r=r)

    if narrow:
        table(fig, 0, W, table_y, lh)
    else:
        tx0, tx1, ty = ax.right - 308, ax.right - 6, ax.py(0.6) + 26
        th = (lh + 3) + 2 * lh + 3 * lh + 5
        fig.rect(tx0 - 12, ty - 17, tx1 - tx0 + 19, th + 6, "ev-f-surface")     # the grid stops behind the key
        table(fig, tx0, tx1, ty, lh)
    fig.save()


draw(False)
draw(True)
print("numbers shown:", {name: n80 for _, _, name, n80 in SERIES})
