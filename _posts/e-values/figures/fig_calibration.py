"""Figure: the exchange rate between p-values and e-values.

Run:  python3 fig_calibration.py
Reads data/calibration.json (closed-form curves, written by sim.py) and writes
_includes/blog/e-values/fig-calibration.svg (desktop) and fig-calibration-narrow.svg (phone).

Color follows the source of a number, as everywhere in the post: the calibrator is computed from a
p-value, so it is orange; p = 1/E is computed from an e-value, so it is blue.
"""
from math import log10

from figlib import Axes, Fig, load

D = load("calibration")
P = D["p"]
MARKS = D["marks"]                      # p = 0.05, 0.01, 0.005, 0.001

IT = '<tspan class="ev-t-it">%s</tspan>'
PLAIN = '<tspan class="ev-b-plain"%s>%s</tspan>'
KAPPA_SUP = '\u03ba' + (IT % "p") + '<tspan dy="-5" class="ev-b-sup">\u03ba\u22121</tspan>'
KAPPA_FAMILY = KAPPA_SUP + '<tspan dy="5">%s</tspan>'
CAL_NAME = "Calibrator " + (IT % "E") + " = 1/(2\u200a\u221a" + (IT % "p") + ")"
INV_NAME = (IT % "p") + " = 1/" + (IT % "E")
CAL_NOTE = "from a p-value to an e-value"
INV_NOTE = "from an e-value to a p-value"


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


def header(fig, title, sub_rows):
    """Headline, wrapped to the figure width, and the subtitle rows as given (so that no row ends on "p =").
    Returns the baseline of the last row."""
    y = 18
    for row in wrap(title, fig.w, 16.5, True):
        fig.text(0, y, row, "ev-t-title")
        y += 21
    y += 1
    for row in sub_rows:
        fig.text(0, y, row, "ev-t-sub")
        y += 18
    return y - 18


def fmt(v):
    """2.236 -> 2.2, 5.0 -> 5, 15.81 -> 15.8"""
    s = "%.1f" % v
    return s[:-2] if s.endswith(".0") else s


def draw(narrow):
    W = 380 if narrow else 760
    title = "A p-value of 0.05 is worth an e-value of about 2, not 20"
    if narrow:
        subs = ["The two conversions between p-values and e-values, on",
                "logarithmic scales. Arrow: an e-value of 20 becomes",
                "p = 0.05, which converts back to an e-value of only 2.2."]
    else:
        subs = ["The two conversions between p-values and e-values, on logarithmic scales.",
                "Arrow: an e-value of 20 becomes p = 0.05, which converts back to an e-value of only 2.2."]
    fig = Fig("calibration", W, 10, narrow=narrow, title=title,
              desc="Log-log chart of e-value against p-value, with smaller p-values to the right. A blue line shows "
                   "p = 1/E, the conversion from an e-value to a p-value. An orange line shows the calibrator "
                   "E = 1/(2 sqrt p), the conversion from a p-value to an e-value: it turns p = 0.05 into 2.2, "
                   "p = 0.01 into 5, p = 0.005 into 7.1 and p = 0.001 into 15.8. A gray curve shows the ceiling of "
                   "the whole calibrator family, which is not itself a calibrator. An arrow traces a round trip: "
                   "an e-value of 20 becomes p = 0.05 on the blue line, and p = 0.05 becomes an e-value of 2.2 on "
                   "the orange line.")
    y = header(fig, title, subs)

    marks = [m for m in MARKS if not (narrow and m["p"] == 0.005)]   # the phone axis has no room to name 0.005
    if narrow:
        y += 30                               # three key rows, in the order of the lines from top to bottom
        for color, extra, name in (
                ("e", "", INV_NAME + PLAIN % ("", ", from e-value to p-value")),
                ("mute", "", "Ceiling of all " + KAPPA_SUP + PLAIN % (' dy="5"', ", not a calibrator")),
                ("p", " ev-line--bold", CAL_NAME + PLAIN % ("", ", from p-value to e-value"))):
            fig.line(0, y - 4.5, 18, y - 4.5, "ev-line ev-s-" + color + extra)
            fig.text(25, y, name, "ev-b-key", raw=True)
            y += 21
        left, right_pad, ph = 44, 24, 290
        y += 26
    else:
        left, right_pad, ph = 52, 196, 310
        y += 46
    top = y
    pw = W - left - right_pad
    ax = Axes(fig, left, top, pw, ph, (1.0, 1e-4), (0.5, 1000.0), xlog=True, ylog=True)

    ax.grid_y([1, 10, 100, 1000], ["1", "10", "100", "1,000"], dx=-8)
    ax.baseline()
    ax.ytitle("e-value (log scale)")

    # x axis: decades and the marked p-values; 0.05, where the arrow lands, is set strong.
    # On the phone 0.1 keeps its tick but gives its label to 0.05, which sits too close to share the row.
    xt = [(1, "1"), (0.1, None if narrow else "0.1"), (0.01, "0.01"), (0.001, "0.001"), (1e-4, "0.0001")]
    if not narrow:
        xt.append((0.005, "0.005"))
    ax.ticks_x([t for t, _ in xt], [s for _, s in xt])
    ax.ticks_x([0.05], ["0.05"], label_cls="ev-t-tick ev-t-strong")
    ax.xtitle("p-value, smaller to the right (log scale)")

    # droplines from the marked points to the p axis
    for m in marks:
        fig.line(ax.px(m["p"]), ax.py(m["kappa_half"]), ax.px(m["p"]), ax.bottom, "ev-b-drop")

    # curves: ceiling (gray), e to p (blue), calibrator (orange, the lead)
    ax.line(P, D["sup"], "ev-line ev-s-mute")
    ax.line(P, D["inverse"], "ev-line ev-s-e")
    ax.line(P, D["kappa_half"], "ev-line ev-line--bold ev-s-p")

    # the round trip: E = 20 across to the blue line (p = 0.05), then down that p-value to the orange line (2.2)
    m0 = MARKS[0]
    x0, y20, y_back = ax.px(m0["p"]), ax.py(m0["inverse"]), ax.py(m0["kappa_half"])
    fig.line(left, y20, x0, y20, "ev-arrow")
    fig.arrow(x0, y20, x0, y_back - 10.5, "ev-arrow")
    fig.text(left + 8, y20 - 8, (IT % "E") + " = 20", "ev-t-label", raw=True)
    # the name of the vertical leg, in the pocket between the blue line and the gray curve
    fig.text(x0 + 9, y20 + (y_back - y20) * 0.27 + 4.5, (IT % "p") + " = 0.05", "ev-t-label", raw=True)
    fig.circle(x0, y20, 5, "ev-dot ev-f-e")

    # the marked p-values on the calibrator
    for m in marks:
        cx, cy = ax.px(m["p"]), ax.py(m["kappa_half"])
        fig.circle(cx, cy, 5, "ev-dot ev-f-p")
        fig.text(cx + 9, cy + 17, fmt(m["kappa_half"]), "ev-t-label ev-halo")

    if not narrow:
        # direct labels at the right ends of the gray and orange curves
        lx = ax.right + 12
        gy = ax.py(D["sup"][0])
        fig.text(lx, gy + 5, "Ceiling, not a calibrator", "ev-t-label")
        fig.text(lx, gy + 24, "the largest " + (KAPPA_FAMILY % " at each"), "ev-t-note", raw=True)
        fig.text(lx, gy + 42, (IT % "p") + ", over all 0 &lt; \u03ba &lt; 1", "ev-t-note", raw=True)
        by = ax.py(D["kappa_half"][0])
        fig.text(lx, by + 5, CAL_NAME, "ev-t-label", raw=True)
        fig.text(lx, by + 24, CAL_NOTE, "ev-t-note")
        # the blue line leaves through the top: its label sits in the empty corner beside it,
        # right-aligned to where the line passes the bottom of the lower row
        oy = ax.py(420)
        e_low = 10 ** (log10(0.5) + (1 - (oy + 24 - top) / ph) * (log10(1000.0) - log10(0.5)))
        ox = ax.px(1 / e_low) - 14
        fig.text(ox, oy, INV_NAME, "ev-t-label", "end", raw=True)
        fig.text(ox, oy + 19, INV_NOTE, "ev-t-note", "end")
    fig.h = ax.bottom + 54
    fig.save()


if __name__ == "__main__":
    draw(False)
    draw(True)
