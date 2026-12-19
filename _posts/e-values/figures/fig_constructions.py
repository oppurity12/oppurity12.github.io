"""Figure: three ways to build an e-value for the same coin, and how each one grows.

Run:  python3 fig_constructions.py
Reads data/constructions.json (geometric means of simulated runs, written by sim.py) and writes
_includes/blog/e-values/fig-constructions.svg (desktop, 960 wide: use .post-figure--wide) and
fig-constructions-narrow.svg (phone, the two panels stacked).
"""
from math import log10

from figlib import Axes, Fig, load

D = load("constructions")
N = D["n"]
S = D["series"]                         # log10 of the geometric mean after n flips
Q = D["quoted"]
YLIM = (-4.0, 6.0)                      # 10^-4 .. 10^6, shared by both panels
T20 = log10(D["threshold"])

IT = '<tspan class="ev-t-it">%s</tspan>'
PLAIN = '<tspan class="ev-b-plain">%s</tspan>'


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


def p10(k, cls="ev-b-sup"):
    return '10<tspan dy="-5.5" class="%s">%s</tspan>' % (cls, str(k).replace("-", "\u2212"))


def p10_inline(k):
    """10^k followed by more text on the same baseline."""
    return p10(k) + '<tspan dy="5.5">%s</tspan>'


def power_of_ten(v):
    """9.95e-23 -> -22 (nearest power of ten)."""
    return int(round(log10(v)))


def visible(ys, floor):
    """Cut a falling series a little below the plot floor: the rest would only be clipped away."""
    for i, v in enumerate(ys):
        if v < floor:
            return N[:i + 1], ys[:i + 1]
    return N, ys


TICKS = [-4, -2, 0, 2, 4, 6]
TICK_NAMES = {-2: "0.01", 0: "1", 2: "100"}


def frame(fig, x, y, w, h, title, title_x=None, tick_labels=True, ytitle=True):
    """Plot rectangle with the shared log scale, the rule at E = 1 and the named line at E = 20.
    The panel heading sits one row above the y-axis title."""
    ax = Axes(fig, x, y, w, h, (0, 600), YLIM)
    if title:
        fig.text(x if title_x is None else title_x, y - 38, title, "ev-b-panel")
    if ytitle:
        ax.ytitle("typical e-value (log scale)")
    for t in TICKS:
        if t != 0:
            fig.line(x, ax.py(t), ax.right, ax.py(t), "ev-grid")
        if tick_labels:
            fig.text(x - 8, ax.py(t) + 4.5, TICK_NAMES.get(t, p10(t)), "ev-t-tick", "end", raw=True)
    fig.line(x, ax.py(0), ax.right, ax.py(0), "ev-axis")              # E = 1: no evidence either way
    ax.hline(T20)
    ax.ticks_x([0, 200, 400, 600], ["0", "200", "400", "600"])
    ax.xtitle("flips so far")
    return ax


def draw(narrow):
    W = 380 if narrow else 960
    title = "A wrong guess sinks a likelihood ratio; a mixture grows without guessing"
    sub = ("Typical e-value (geometric mean of 4,000 simulated runs) after each flip of a coin "
           "that lands heads 60% of the time")
    fig = Fig("constructions", W, 10, narrow=narrow, title=title,
              desc="Two line charts of the typical e-value against the number of coin flips so far, up to 600, on one "
                   "logarithmic scale. First panel: a likelihood ratio that guesses 60 percent heads, the truth, "
                   "grows steadily past 20, while guesses of 80 percent and 40 percent collapse towards zero. Second "
                   "panel: the mixture, which needs no guess, grows almost as fast as the right guess; a calibrated "
                   "p-value grows more slowly and is valid at one pre-planned sample size only.")
    y = header(fig, title, sub)

    if narrow:
        left, pw, ph = 44, W - 44 - 12, 250
        ax1_xy = (left, y + 72)
        ax2_xy = (left, y + 72 + ph + 54)       # the second panel starts under the first one's x-axis title
    else:
        left, gap, margin, ph = 50, 62, 178, 330
        pw = (W - left - gap - margin) / 2
        ax1_xy = (left, y + 72)
        ax2_xy = (left + pw + gap, y + 72)

    # ---- left panel: likelihood ratios with a fixed guess --------------------------------------
    ax = frame(fig, ax1_xy[0], ax1_xy[1], pw, ph, "A likelihood ratio is only as good as its guess",
               title_x=0 if narrow else None)
    xs, ys = visible(S["lr_overconfident"], YLIM[0] - 0.4)
    ax.line(xs, ys, "ev-line ev-s-mute")
    xs, ys = visible(S["lr_wrong_side"], YLIM[0] - 0.4)
    ax.line(xs, ys, "ev-line ev-s-mute ev-b-dashed")
    ax.line(N, S["lr_right"], "ev-line ev-line--bold ev-s-alt")
    fig.text(ax.right - 4, ax.py(T20) - 7, "reject at " + (IT % "E") + " \u2265 20", "ev-t-note", "end", raw=True)
    # every guess gets a key with a swatch of its line, set in a band between two gridlines so that no
    # gridline crosses text. The right guess: in the free corner above its line.
    band = ax.py(-2) - ax.py(0)
    kx, ky = ax.x + 12, ax.py(6) + (band - 32) / 2 + 9
    fig.line(kx, ky - 4.5, kx + 20, ky - 4.5, "ev-line ev-line--bold ev-s-alt")
    fig.text(kx + 27, ky, "Guess 60% heads: exactly right", "ev-t-label")
    fig.text(kx + 27, ky + 17, "rises to " + (p10_inline(power_of_ten(Q["lr_right"]["geo_at_600"])) % " by flip 600"),
             "ev-t-note", raw=True)
    # the two wrong guesses leave the plot: their keys sit beside them
    bx = ax.px(178)
    for k, (cls_extra, name, fall) in enumerate((
            ("", "Guess 80%: overconfident", power_of_ten(Q["lr_overconfident"]["geo_at_600"])),
            (" ev-b-dashed", "Guess 40%: wrong side", power_of_ten(Q["lr_wrong_side"]["geo_at_600"])))):
        by = ax.py(-2 * k) + (band - 32) / 2 + 11
        fig.line(bx, by - 4.5, bx + 20, by - 4.5, "ev-line ev-s-mute" + cls_extra)
        fig.text(bx + 27, by, name, "ev-t-label")
        fig.text(bx + 27, by + 17, "falls to " + (p10_inline(fall) % " by flip 600"), "ev-t-note", raw=True)

    # ---- right panel: constructions that need no guess ------------------------------------------
    if narrow:
        # phone: a rule closes the first panel; then the panel heading, a key that names the three lines, the plot
        fig.line(0, ax2_xy[1] + 16, W, ax2_xy[1] + 16, "ev-grid")
        ty = ax2_xy[1] + 46
        fig.text(0, ty, "No guess needed", "ev-b-panel")
        ky = ty + 26
        for color, extra, name, note in (           # in the order of the lines from top to bottom
                ("alt", " ev-b-thin", "Likelihood ratio, right guess", ": for reference"),
                ("e", " ev-line--bold", "Mixture = plug-in", ": no guess, valid at every " + (IT % "n")),
                ("p", "", "Calibrated p-value", ": one pre-planned " + (IT % "n") + " only")):
            fig.line(0, ky - 4.5, 18, ky - 4.5, "ev-line ev-s-" + color + extra)
            fig.text(25, ky, name + (PLAIN % note), "ev-b-key", raw=True)
            ky += 21
        ax = frame(fig, ax2_xy[0], ky + 28, pw, ph, None)
    else:
        ax = frame(fig, ax2_xy[0], ax2_xy[1], pw, ph, "No guess needed", ytitle=False)
    ax.line(N, S["lr_right"], "ev-line ev-s-alt ev-b-thin")
    ax.line(N, S["calibrated_p"], "ev-line ev-s-p")
    ax.line(N, S["mixture"], "ev-line ev-line--bold ev-s-e")
    fig.text(ax.x + 6, ax.py(T20) - 7, "reject at " + (IT % "E") + " \u2265 20", "ev-t-note", raw=True)
    if narrow:
        fig.h = ax.bottom + 54
    else:
        # desktop: direct labels at the right ends of the three lines
        lx = ax.right + 12
        ey = ax.py(S["lr_right"][-1])
        fig.text(lx, ey + 4.5, "the right guess, for reference", "ev-t-note")
        ey = ax.py(S["mixture"][-1])
        fig.text(lx, ey + 5, "Mixture = plug-in", "ev-t-label")
        fig.text(lx, ey + 23, "no guess; valid at every " + (IT % "n"), "ev-t-note", raw=True)
        ey = ax.py(S["calibrated_p"][-1])
        fig.text(lx, ey + 5, "Calibrated p-value", "ev-t-label")
        fig.text(lx, ey + 23, "valid only at one", "ev-t-note")
        fig.text(lx, ey + 40, "pre-planned " + (IT % "n"), "ev-t-note", raw=True)
        fig.h = ax.bottom + 54
    fig.save()


if __name__ == "__main__":
    draw(False)
    draw(True)
