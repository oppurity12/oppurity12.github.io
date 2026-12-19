"""Overview figure of the e-values post: one run of 40 flips read in two currencies.

Run:  python3 fig_overview.py      (after sim.py has written data/overview_run.json)

Writes _includes/blog/e-values/fig-overview.html. It is HTML, not one big SVG:
two cards that sit side by side on a desktop and stack on a phone, each with a
small inline SVG plot drawn with figlib. Each plot ships in two layouts, one per
card width, and CSS shows one of them. Styles: _sass/layout/_blog_ev_schematics.scss.
"""
from math import comb

from figlib import OUT, Axes, Fig, load

d = load("overview_run")
flips, n, heads = d["flips"], d["n"], d["heads"]
wealth = d["wealth"]

# A plot is drawn at the inner width of its card and never scaled up (see
# .ev-s1__plot), so its labels stay the size of the card text.
#   wide:   the two cards side by side in the 792px column -> 355px inside a card
#   narrow: one card across a phone screen -> 316px (also used where the column is narrower than 792px)
# W, TOP and PH are the canvas width, the top of the plot area and its height.
# E_LEFT and E_RIGHT are the margins of the wealth plot: tick labels on the left,
# room for the end dot on the right (its label sits above it, in the band over the plot).
WIDE = dict(narrow=False, W=355, TOP=26, PH=114, E_LEFT=34, E_RIGHT=10)
NARROW = dict(narrow=True, W=316, TOP=24, PH=62, E_LEFT=36, E_RIGHT=10)

assert n == 40 and heads == 30 and len(flips) == 40
assert round(d["p_final"], 3) == 0.002 and round(d["z_final"], 2) == 3.16
assert round(d["wealth_final"], 1) == 31.6 and d["first_hit_20"] == 37


def plot_p(L):
    """Head count of a fair coin (exact binomial) and where this run fell."""
    W, TOP, BOTTOM = L["W"], L["TOP"], L["TOP"] + L["PH"]
    lo, hi = 8, 32
    pmf = {h: comb(n, h) / 2 ** n for h in range(lo, hi + 1)}
    fig = Fig("overview-p", W, BOTTOM + 40, narrow=L["narrow"],
              title="If the coin were fair, 40 flips would usually give between 14 and 26 heads; this run gave 30.",
              desc="Bars: probability of each head count for a fair coin. A marker shows the observed count, 30, far in the right tail.")
    ax = Axes(fig, 4, TOP, W - 8, BOTTOM - TOP, (lo - 0.5, hi + 0.5), (0, max(pmf.values())))
    # outcomes at least as far from 20 as the observed 30: the two tails the p-value adds up
    fig.rect(ax.px(heads - 0.5), TOP, ax.right - ax.px(heads - 0.5), BOTTOM - TOP, "ev-area ev-f-p")
    fig.rect(ax.x, TOP, ax.px(n - heads + 0.5) - ax.x, BOTTOM - TOP, "ev-area ev-f-p")
    bw = ax.w / (hi - lo + 1) - 2
    for h, ph in pmf.items():
        top = ax.py(ph)
        if BOTTOM - top < 0.4:
            continue
        extreme = abs(h - n / 2) >= abs(heads - n / 2)
        fig.rect(ax.px(h) - bw / 2, top, bw, BOTTOM - top, "ev-bar ev-f-" + ("p" if extreme else "mute"),
                 rx=round(min(2, (BOTTOM - top) / 2), 1))
    ax.baseline()
    ax.ticks_x([10, 20, 30], ["10", "20", "30"], dy=18, mark=4)
    fig.text(ax.x + ax.w / 2, BOTTOM + 36, "heads in 40 flips of a fair coin", "ev-t-axis", "middle")
    # the observation: a pin on the axis, labeled above the bars
    x = ax.px(heads)
    fig.line(x, TOP + 4, x, BOTTOM, "ev-line ev-s-p")
    fig.circle(x, TOP + 4, 5, "ev-dot ev-f-p")
    fig.text(ax.right, 13, "this run: 30 heads", "ev-t-label", "end")
    return fig.svg().strip()


def plot_e(L):
    """Wealth of a $1 bet against "fair" after each flip, log scale."""
    W, TOP, BOTTOM = L["W"], L["TOP"], L["TOP"] + L["PH"]
    fig = Fig("overview-e", W, BOTTOM + 40, narrow=L["narrow"],
              title="A one-dollar bet against a fair coin first shrinks to 37 cents, then grows to 31.6 dollars by flip 40.",
              desc="Line: wealth after each of the 40 flips on a log scale, with a line at one dollar and a dashed line at twenty dollars, which the wealth passes at flip 37.")
    ax = Axes(fig, L["E_LEFT"], TOP, W - L["E_LEFT"] - L["E_RIGHT"], BOTTOM - TOP, (1, n), (0.25, 64), ylog=True)
    ax.grid_y([1], ["$1"], dx=-8)
    ax.hline(20)
    fig.text(ax.x - 8, ax.py(20) + 4.5, "$20", "ev-t-tick", "end")
    fig.text(ax.x + 4, ax.py(20) - 7, "1/\u03b1 = 20", "ev-t-note")
    ax.baseline()
    ax.ticks_x([1, 10, 20, 30, 40], ["1", "10", "20", "30", "40"], dy=18, mark=4)
    fig.text(ax.x + ax.w / 2, BOTTOM + 36, "wealth after each flip (log scale)", "ev-t-axis", "middle")
    ts = list(range(1, n + 1))
    ax.line(ts, wealth, "ev-line ev-s-e", clip=False, tol=0)
    ax.dot(n, wealth[-1], "ev-dot ev-f-e")
    # same place as "this run: 30 heads" in the other card: top right, above the mark it names
    fig.text(W - 4, 13, "after 40 flips: $31.6", "ev-t-label", "end")
    return fig.svg().strip()


def plots(draw):
    """Both layouts of one plot; CSS shows the one that fits the card."""
    return "\n".join([draw(WIDE), draw(NARROW)])


def coins():
    return "".join('<i class="ev-s1__coin%s"></i>' % (" ev-s1__coin--h" if x else "") for x in flips)


def lane(kind, name, scale, question, plot, answer, note, rows):
    """One card. Its children are rows of a grid shared by both cards (subgrid), so the two cards stay level line by line."""
    out = ['<div class="ev-s1__lane ev-s1__lane--%s">' % kind,
           '<div class="ev-s1__name"><i class="ev-sfig__key ev-sfig__key--%s"></i>%s<span class="ev-s1__scale">%s</span></div>' % (kind, name, scale),
           '<div class="ev-s1__q">%s</div>' % question,
           '<div class="ev-s1__plot">', plot, '</div>',
           '<div class="ev-s1__answer"><b>%s</b><span class="ev-s1__note">%s</span></div>' % (answer, note)]
    out += ['<div class="ev-s1__row"><span class="ev-s1__key">%s</span><b>%s</b></div>' % r for r in rows]
    out += ['</div>']
    return "\n".join(out)


seq = " ".join("H" if x else "T" for x in flips)
html = "\n".join([
    '<div class="ev-sfig ev-s1">',
    '<div class="ev-sfig__title">One run of 40 coin flips, read in two currencies of evidence</div>',
    '<div class="ev-sfig__sub">One simulated run. The null hypothesis: the coin is fair.</div>',
    '<div class="ev-s1__data">',
    '<div class="ev-s1__datahead"><span class="ev-s1__datatitle">The data: <b>30 heads</b> in 40 flips</span>'
    '<span class="ev-s1__legend"><span><i class="ev-s1__coin ev-s1__coin--h"></i>heads</span>'
    '<span><i class="ev-s1__coin"></i>tails</span></span></div>',
    '<div class="ev-s1__flips" role="img" aria-label="The 40 flips in order: %s">%s</div>' % (seq, coins()),
    '</div>',
    '<div class="ev-s1__lanes">',
    lane("p", "p-value", "a probability, from 0 to 1",
         "If the coin were fair, how surprising is this run?",
         plots(plot_p), "p = 0.002", "the shaded tails; z = 3.16",
         [("Evidence when", "p is small"),
          ("Reject at 5% when", "p \u2264 \u03b1 = 0.05"),
          ("What you may do", "analyze once, at the sample size planned in advance")]),
    lane("e", "e-value", "a payout, from 0 upward",
         "How much has a $1 bet against \u201cfair\u201d grown?",
         plots(plot_e), "E = 31.6", "passed $20 at flip 37",
         [("Evidence when", "E is large"),
          ("Reject at 5% when", "E \u2265 1/\u03b1 = 20"),
          ("What you may do", "keep collecting, stop when ready, multiply it with the next study")]),
    '</div>',
    '</div>',
]) + "\n"

assert "{{" not in html and "{%" not in html and "\n\n" not in html
path = OUT / "fig-overview.html"
path.write_text(html, encoding="utf-8")
print("wrote %s (%.1f kB)" % (path.name, len(html.encode()) / 1e3))
