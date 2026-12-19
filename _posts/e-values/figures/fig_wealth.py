"""Figure "wealth": the bettor's wealth along 40 simulated runs, on a fair coin and on a 60%-heads coin.

Run:  python3 fig_wealth.py     (draws data/wealth_paths.json, written by sim.py)
Writes _includes/blog/e-values/fig-wealth.svg (desktop, two panels side by side; embed with
post-figure--wide) and fig-wealth-narrow.svg (phone, panels stacked).
"""
from figlib import Axes, Fig, load, num, simplify

D = load("wealth_paths")
NULL, ALT = D["panels"]["null"], D["panels"]["alt"]
NFLIP = D["n"]
THR = D["threshold"]
LOG_THR = 1.30103                      # log10(20)
YLIM = (-2, 6)                         # log10 dollars: $0.01 to $1M
TOP = YLIM[1]

RUNS = len(NULL["log10_wealth"])
NULL_HITS = NULL["n_hit"]
ALT_HITS = ALT["n_hit"]
LARGE = D["null_false_alarm_within_1000_large_sim"]
HIT_FLIP = ALT["highlight_hit"]
NULL_END = 10 ** NULL["log10_wealth"][NULL["highlight"]][-1]
ALT_OFF = sum(1 for run in ALT["log10_wealth"] if max(run) > TOP)      # runs that leave the top of the chart
assert NULL_HITS == sum(1 for h in NULL["first_hit"] if h) and ALT_HITS == RUNS

TITLE = "Wealth shrinks when the coin is fair and compounds when it is not"
SUB = ("Wealth of a $1 bet against \u201cthe coin is fair\u201d after each flip: %d simulated runs per coin, "
       "one typical run highlighted" % RUNS)
SUB_NARROW = ["Wealth of a $1 bet against \u201cthe coin is fair\u201d after",
              "each flip: %d simulated runs per coin" % RUNS]
SHOWN = [-2, 0, 2, 4, 6]               # labeled decades; the grid is drawn only there
DESC = ("Two panels of wealth paths on a logarithmic dollar scale from $0.01 to $1M over %s flips. On a fair coin "
        "the %d runs drift down, to a few cents; %d of them touch the $20 rejection line, and across 20,000 "
        "simulated fair runs %.1f%% do. On a coin with 60%% heads all %d runs pass $20, the highlighted run at "
        "flip %d, and %d of them climb past $1M." % ("{:,}".format(NFLIP), RUNS, NULL_HITS, 100 * LARGE, RUNS, HIT_FLIP, ALT_OFF))


def wrap(text, width):
    rows, row = [], ""
    for word in text.split():
        if row and len(row) + 1 + len(word) > width:
            rows.append(row)
            row = word
        else:
            row = (row + " " + word).strip()
    return rows + [row]


def cnum(v):
    s = num(v, 1)
    if s.startswith("0."):
        return s[1:]
    if s.startswith("-0."):
        return "-" + s[2:]
    return s


def compact(points):
    """A polyline as one absolute move and relative steps, one decimal: about half the bytes of figlib.path_d."""
    x0, y0 = round(points[0][0], 1), round(points[0][1], 1)
    out = "M%s %s" % (num(x0), num(y0)) + "l"
    first = True
    for x, y in points[1:]:
        x, y = round(x, 1), round(y, 1)
        for t in (cnum(x - x0), cnum(y - y0)):
            out += t if (first or t.startswith("-")) else " " + t
            first = False
        x0, y0 = x, y
    return out


def run_d(ax, run, tol):
    """Path data for one run, starting from $1 before the first flip. Stretches above the chart are dropped
    (one point is kept on either side, so the line still leaves and re-enters at the right slope)."""
    seq = [(0, 0.0)] + [(i + 1, v) for i, v in enumerate(run)]
    segs, cur = [], []
    for i, (n, v) in enumerate(seq):
        if v <= TOP:
            if not cur and i:
                cur.append(seq[i - 1])
            cur.append((n, v))
        elif cur:
            cur.append((n, v))
            segs.append(cur)
            cur = []
    if cur:
        segs.append(cur)
    d = ""
    for seg in segs:
        pts = simplify([(ax.px(n), ax.py(max(v, YLIM[0]))) for n, v in seg], tol)
        if len(pts) > 1:
            d += compact(pts)
    return d


def panel(fig, ax, P, color, narrow, keep, tol):
    """Grid, reference lines, background runs and the highlighted run of one panel."""
    for v in SHOWN:
        if v != 0:
            fig.line(ax.x, ax.py(v), ax.right, ax.py(v), "ev-grid")
    ax.baseline(at=0)                                   # the $1 start is the baseline of a wealth chart
    ax.ticks_x([0, 250, 500, 750, 1000], ["0", "250", "500", "750", None if narrow else "1,000"], mark=0)
    if narrow:
        fig.text(ax.right + 6, ax.bottom + 21, "1,000", "ev-t-tick", "end")
    ax.xtitle("flips so far")

    runs = [r for i, r in enumerate(P["log10_wealth"]) if i != P["highlight"]]
    hits = [h for i, h in enumerate(P["first_hit"]) if i != P["highlight"]]
    if keep < len(runs):                                # phone: fewer background runs; keep every run that hits
        order = [i for i, h in enumerate(hits) if h and color == "mute"]
        order += [i for i in range(len(runs)) if i not in order]
        chosen = sorted(order[:keep])
        runs = [runs[i] for i in chosen]
    fig.open("ev-s-" + color, clip_path="url(#%s)" % ax.clip)
    for r in runs:
        fig.add('<path class="ev-line ev-line--thin ev-a-run" d="%s"/>' % run_d(ax, r, tol))
    fig.close()
    ax.hline(LOG_THR)
    # the highlighted run, drawn twice from one path: a wider stroke in the page color under the colored stroke,
    # so that it stays one traceable line where it crosses the other runs
    hl = P["log10_wealth"][P["highlight"]]
    hid = fig.uid("run")
    fig.defs.append('<path id="%s" d="%s"/>' % (hid, run_d(ax, hl, 0.3)))
    fig.open(clip_path="url(#%s)" % ax.clip)
    fig.add('<use href="#%s" class="ev-line ev-a-halo"/>' % hid)
    fig.add('<use href="#%s" class="ev-line %s"/>' % (hid, "ev-a-s-ink2" if color == "mute" else "ev-s-" + color))
    fig.close()
    return len(runs) + 1


def money(v):
    return "$%.2f" % v


def draw(narrow):
    W = 380 if narrow else 960
    title_rows = wrap(TITLE, 44) if narrow else [TITLE]
    sub_rows = SUB_NARROW if narrow else [SUB]
    y = 18 + 22 * (len(title_rows) - 1)
    sub_y = y + 20
    y = sub_y + 18 * (len(sub_rows) - 1)

    if narrow:
        left, pw, ph = 44, 380 - 44 - 8, 236
        legend_y = y + 28
        tops = [legend_y + 68]
        tops.append(tops[0] + ph + 60 + 58)
        xs = [left, left]
        H = tops[1] + ph + 52
        keep, tol = RUNS - 1, 1.0
    else:
        left, pw, ph, gap = 50, 377, 330, 44
        tops = [y + 70, y + 70]
        xs = [left, left + pw + gap]
        H = tops[0] + ph + 54
        keep, tol = RUNS - 1, 0.8

    fig = Fig("wealth", W, H, title=TITLE + ".", desc=DESC, narrow=narrow)
    for i, row in enumerate(title_rows):
        fig.text(0, 18 + 22 * i, row, "ev-t-title")
    for i, row in enumerate(sub_rows):
        fig.text(0, sub_y + 18 * i, row, "ev-t-sub")

    axn = Axes(fig, xs[0], tops[0], pw, ph, (0, NFLIP), YLIM)
    axa = Axes(fig, xs[1], tops[1], pw, ph, (0, NFLIP), YLIM)
    names = {-2: "$0.01", -1: "$0.1", 0: "$1", 1: "$10", 2: "$100", 3: "$1k", 4: "$10k", 5: "$100k", 6: "$1M"}

    # panel headers, the y-axis title, tick labels
    for ax, head in ((axn, "Fair coin: the null is true"), (axa, "Coin with 60% heads")):
        fig.text(ax.x, ax.y - 34, head, "ev-t-label")
        if narrow or ax is axn:
            for v in SHOWN:
                fig.text(ax.x - 9, ax.py(v) + 4.5, names[v], "ev-t-tick", "end")
            ax.ytitle("wealth (log scale)", dy=-13)
            if narrow:
                fig.text(ax.x - 9, ax.py(LOG_THR) + 4.5, "$20", "ev-t-tick ev-t-strong", "end")

    n_null = panel(fig, axn, NULL, "mute", narrow, keep, tol)
    n_alt = panel(fig, axa, ALT, "e", narrow, keep, tol)

    # reference lines, named: at the right of the row on desktop, in a small key above the panels on the phone
    if narrow:
        ky = legend_y
        fig.line(0, ky - 4.5, 26, ky - 4.5, "ev-ref")
        fig.text(33, ky, "reject at $20 (= 1/\u03b1)", "ev-t-note")
        fig.line(196, ky - 4.5, 222, ky - 4.5, "ev-axis")
        fig.text(229, ky, "start: $1", "ev-t-note")
    else:
        lx = axa.right + 12
        fig.text(lx, axa.py(LOG_THR) + 4.5, "reject at $20", "ev-t-note")
        fig.text(lx, axa.py(LOG_THR) + 21.5, "(= 1/\u03b1)", "ev-t-note")
        fig.text(lx, axa.py(0) + 4.5, "start: $1", "ev-t-note")

    # fair coin: the runs that touch $20, and the honest long-run rate
    for i, h in enumerate(NULL["first_hit"]):
        if h:
            axn.dot(h, LOG_THR, "ev-dot ev-a-f-ink2", r=3.5)
    rate = "%.1f%%" % (100 * LARGE)
    if narrow:
        rows = ["%d of these %d runs touch $20. Across 20,000" % (NULL_HITS, RUNS),
                "simulated fair runs, %s do within %s flips." % (rate, "{:,}".format(NFLIP))]
        assert n_null == RUNS
        fig.lines(axn.x + 12, axn.py(4) + 23, rows, "ev-t-note", lh=18)
    else:
        rows = ["%d of these %d runs touch $20." % (NULL_HITS, RUNS),
                "Across 20,000 simulated fair runs,",
                "%s do within %s flips." % (rate, "{:,}".format(NFLIP))]
        fig.lines(axn.x + 14, axn.py(4) + 25, rows, "ev-t-note", lh=18)
    endv = NULL["log10_wealth"][NULL["highlight"]][-1]
    axn.dot(NFLIP, endv, "ev-dot ev-a-f-ink2", r=4.5)
    fig.text(axn.right - 9, axn.py(endv) + (17 if narrow else 21), "typical run: %s left after %s flips" % (money(NULL_END), "{:,}".format(NFLIP)),
             "ev-t-note ev-t-strong ev-halo", "end")

    # biased coin: where the highlighted run first reaches $20, and what the top edge cuts off
    axa.dot(HIT_FLIP, LOG_THR, "ev-dot ev-f-e", r=5)
    lab = "typical run: reaches $20 at flip %d" % HIT_FLIP
    fig.text(axa.px(HIT_FLIP) + 12, axa.py(LOG_THR) + 24, lab, "ev-t-note ev-t-strong ev-halo")
    assert n_alt == RUNS
    # said at the top edge, where the runs leave: right of the axis title, with an arrow out of the chart on the phone
    if narrow:
        fig.text(axa.right - 13, axa.y - 13, "%d of %d runs climb past $1M" % (ALT_OFF, RUNS), "ev-t-note", "end")
        fig.arrow(axa.right - 4, axa.y - 11, axa.right - 4, axa.y - 25, head=6)
    else:
        fig.text(axa.right, axa.y - 13, "%d of %d runs climb past $1M, off the chart" % (ALT_OFF, RUNS), "ev-t-note", "end")
    fig.save()
    return n_null, n_alt


for narrow in (False, True):
    shown_runs = draw(narrow)
    print("  runs drawn per panel:", shown_runs)
print("numbers shown: %d of %d touch $20; %.1f%% of 20,000; typical fair run ends at %s; flip %d; %d of %d past $1M" % (
    NULL_HITS, RUNS, 100 * LARGE, money(NULL_END), HIT_FLIP, ALT_OFF, RUNS))
