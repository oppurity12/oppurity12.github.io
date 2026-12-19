"""Figure: the e-BH procedure on one simulated run of 20 coins.

Run:  python3 fig_ebh.py
Reads data/ebh.json (one simulated run, written by sim.py) and writes
_includes/blog/e-values/fig-ebh.svg (desktop) and fig-ebh-narrow.svg (phone).
"""
from figlib import Axes, Fig, load

D = load("ebh")
E = D["sorted_e"]
BIASED = D["sorted_is_biased"]
NEED = D["required"]                    # m / (alpha k)
M, ALPHA, KSTAR = D["m"], D["alpha"], D["k_star"]
YLIM = (0.03, 3000.0)                   # the largest e-value is far above this and is drawn with a break

IT = '<tspan class="ev-t-it">%s</tspan>'
PLAIN = '<tspan class="ev-b-plain">%s</tspan>'
KS = (IT % "k") + "*"


def tw(s, size=14.5, bold=False):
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


def header(fig, title, sub):
    y = 18
    for row in wrap(title, fig.w, 16.5, True):
        fig.text(0, y, row, "ev-t-title")
        y += 21
    y += 1
    for row in wrap(sub, fig.w, 13.5):
        fig.text(0, y, row, "ev-t-sub")
        y += 18
    return y - 18


def short(v):
    """93.2 -> 93, 7.56 -> 7.6, 50.0 -> 50"""
    s = ("%.0f" % v) if v >= 20 else ("%.1f" % v)
    return s[:-2] if s.endswith(".0") else s


def millions(v):
    """22764591.9 -> 23 million"""
    return "%.0f million" % (v / 1e6)


def draw(narrow):
    W = 380 if narrow else 760
    n_biased = sum(BIASED)
    found = sum(1 for k in range(KSTAR) if BIASED[k])
    false_hits = KSTAR - found
    assert false_hits == 0
    title = "e-BH finds %d of the %d biased coins and rejects no fair coin" % (found, n_biased)
    sub = ("One simulated run: %d coins, %d flips each, %d of them biased (60%% heads). "
           "E-values sorted from largest; \u03b1 = %g." % (M, D["flips_per_coin"], n_biased, ALPHA))
    fig = Fig("ebh", W, 10, narrow=narrow, title=title,
              desc="Dot plot of 20 e-values sorted from largest to smallest on a logarithmic scale, with the dashed "
                   "curve 200 divided by k that the k-th largest e-value must reach. The four largest, 23 million, 585, "
                   "399 and 93, all clear the curve and are rejected; the fifth, 7.6, falls short of the 40 it needs. "
                   "All four rejected coins are biased. Two biased coins and all 14 fair coins are not rejected.")
    y = header(fig, title, sub)

    # key: color says what the coin really is, fill says what the procedure decided
    y += 30
    r = 4.5 if narrow else 5.0              # hollow markers; filled ones are drawn one unit larger, so both look the same size
    items = (("ev-dot ev-f-e", "biased coin, rejected"),
             ("ev-b-hollow ev-s-e", "biased coin, not rejected"),
             ("ev-b-hollow ev-s-mute", "fair coin, not rejected"))
    kx = 0
    for cls, name in items:
        fig.circle(kx + 6, y - 4.5, r + (1 if cls.startswith("ev-dot") else 0), cls)
        fig.text(kx + 18, y, name, "ev-t-body")
        if narrow:
            y += 21
        else:
            kx += 18 + tw(name, 14.5) + 34
    if narrow:
        y -= 21

    left, right_pad, ph = (42, 10, 310) if narrow else (52, 14, 310)
    top = y + 50
    pw = W - left - right_pad
    ax = Axes(fig, left, top, pw, ph, (0.3, M + 0.7), YLIM, ylog=True)
    y1 = ax.py(1)

    # the rejected ranks, as a quiet wash with its name inside
    wx0, wx1 = ax.px(0.5), ax.px(KSTAR + 0.5)
    fig.rect(wx0, top, wx1 - wx0, ph, "ev-b-zone")
    fig.text((wx0 + wx1) / 2, y1 + 30, "rejected", "ev-t-label", "middle")
    fig.text((wx0 + wx1) / 2, y1 + 49, KS + " = %d" % KSTAR, "ev-t-label", "middle", raw=True)

    # scale
    for t, name in ((0.1, "0.1"), (10, "10"), (100, "100"), (1000, "1,000")):
        fig.line(left, ax.py(t), ax.right, ax.py(t), "ev-grid")
        fig.text(left - 8, ax.py(t) + 4.5, name, "ev-t-tick", "end")
    fig.line(left, ax.bottom, ax.right, ax.bottom, "ev-grid")
    fig.line(left, y1, ax.right, y1, "ev-axis")                      # E = 1: no evidence either way
    fig.text(left - 8, y1 + 4.5, "1", "ev-t-tick", "end")
    ax.ytitle("e-value (log scale)", dy=-18)
    ticks = [1, 5, 10, 15, 20] if narrow else list(range(1, M + 1))
    for k in ticks:
        fig.text(ax.px(k), ax.bottom + 20, str(k), "ev-t-tick", "middle")
    ax.xtitle("rank " + (IT % "k") + " (largest e-value first)", raw=True)

    # what the k-th largest e-value needs: m / (alpha k), drawn from the first rank to the last
    ks = [1 + 0.1 * i for i in range(10 * (M - 1) + 1)]
    ax.line(ks, [M / (ALPHA * k) for k in ks], "ev-ref", tol=0.2)
    need_name = "needed to reject " + (IT % "k") + " coins: "
    need_name += ("%g/" % (M / ALPHA)) + (IT % "k") if narrow else \
        (IT % "m") + "/(\u03b1" + (IT % "k") + ") = %g/" % (M / ALPHA) + (IT % "k")
    ny = ax.py(NEED[-1]) - (34 if narrow else 26)      # above the curve, clear of it along the whole label
    fig.text(ax.right - 2, ny, need_name, "ev-t-note", "end", raw=True)

    # lollipops: stem from E = 1, filled if rejected, hollow if not
    for i, (e, biased) in enumerate(zip(E, BIASED)):
        k = i + 1
        color = "e" if biased else "mute"
        cx = ax.px(k)
        off_scale = e > YLIM[1]
        cy = top if off_scale else ax.py(e)
        if off_scale:
            # an honest break: the stem is interrupted and the value is written out
            fig.line(cx, y1, cx, top + 30, "ev-b-stem ev-s-" + color)
            fig.line(cx, top + 21, cx, top + r, "ev-b-stem ev-s-" + color)
            for yy in (top + 30, top + 21):
                fig.line(cx - 5, yy + 2.5, cx + 5, yy - 2.5, "ev-b-stem ev-s-" + color)
        else:
            end = cy + r if e > 1 else cy - r
            fig.line(cx, y1, cx, end, "ev-b-stem ev-s-" + color)
        rejected = k <= KSTAR
        if rejected:
            fig.circle(cx, cy, r + 1, "ev-dot ev-f-" + color)
        else:
            fig.circle(cx, cy, r, "ev-b-hollow ev-s-" + color)
        if off_scale:
            fig.text(cx + r + 8, cy + 4.5, millions(e) + (PLAIN % ", off the scale"), "ev-t-label", raw=True)

    # the comparison that fixes k*: the last e-value that clears the curve and the first that does not,
    # each labelled at its own marker, with the value it needs marked on the curve above or below it
    for k, verdict in ((KSTAR, "above"), (KSTAR + 1, "below")):
        cx, cy, cn = ax.px(k), ax.py(E[k - 1]), ax.py(NEED[k - 1])
        if cy > cn:                         # short of the curve: a dotted line spans the gap
            fig.line(cx, cy - r - 2, cx, cn + 4, "ev-b-drop")
        fig.circle(cx, cn, 3.4, "ev-b-mark")
        # the label sits beside its marker, moved off the nearest gridline so that no gridline strikes it through
        by = cy + 4.5
        for t in (10, 100):
            g = ax.py(t)
            if g - 2 <= by <= g + 9:        # a gridline through the lower half of the text: set the text on the line
                by = g - 5
            elif by - 13 <= g < by - 9:     # a gridline grazing the top of the text: hang the text clear below it
                by = g + 15
        fig.text(cx + r + 8, by, short(E[k - 1]) + (PLAIN % (": %s the %s it needs" % (verdict, short(NEED[k - 1])))),
                 "ev-t-label", raw=True)

    fig.h = ax.bottom + 54
    fig.save()


if __name__ == "__main__":
    draw(False)
    draw(True)
