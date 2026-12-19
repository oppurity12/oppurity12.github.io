"""Simulations behind the e-values post.

Run:  python3 sim.py        (numpy + scipy)

Writes one JSON file per figure to ./data/ and prints every number quoted in
the post. The figure scripts (fig_*.py) only draw what is in ./data/, so the
text and the figures cannot disagree.
"""
import json
from math import comb, lgamma, log, log10, sqrt
from pathlib import Path

import numpy as np
from scipy import special, stats

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
DATA.mkdir(exist_ok=True)

ALPHA, THRESH = 0.05, 20.0
LOG_T = log(THRESH)
MIN_P_FLIPS = 10          # the z-test's normal approximation is used from flip 10 on
SEED = 2026


def dump(name, obj):
    path = DATA / (name + ".json")
    path.write_text(json.dumps(obj, separators=(",", ":")))
    print("  wrote data/%s.json (%.0f kB)" % (name, path.stat().st_size / 1e3))


def r(a, nd=4):
    """Round an array (or scalar) for compact JSON."""
    return np.round(np.asarray(a, dtype=float), nd).tolist()


def flips(rng, p, reps, n):
    return (rng.random((reps, n)) < p).astype(np.int8)


def mixture_log_e(x):
    """Uniform-mixture e-process = Laplace plug-in betting wealth, natural log, at every n."""
    t = np.arange(1, x.shape[1] + 1)
    s = np.cumsum(x, axis=1)
    heads_prev = np.concatenate([np.zeros((x.shape[0], 1)), s[:, :-1]], axis=1)
    phat = (heads_prev + 1) / (t + 1)            # predictable: flips before t only
    lam = 2 * (2 * phat - 1)
    return np.cumsum(np.log1p(lam * (x - 0.5)), axis=1)


def lr_log_e(x, q):
    return np.cumsum(np.where(x == 1, log(q / 0.5), log((1 - q) / 0.5)), axis=1)


def z_stat(x):
    t = np.arange(1, x.shape[1] + 1)
    return (np.cumsum(x, axis=1) - 0.5 * t) / np.sqrt(0.25 * t)


def log_p_two_sided(z):
    """log of the two-sided normal p-value, stable for large |z|."""
    return np.log(2.0) + special.log_ndtr(-np.abs(z))


def first_hit(mask):
    """1-based index of the first True per row, inf if none."""
    return np.where(mask.any(1), mask.argmax(1) + 1, np.inf)


def mixture_closed_form_log(n, h):
    return lgamma(h + 1) + lgamma(n - h + 1) - lgamma(n + 2) + n * log(2)


# ---------------------------------------------------------------------------
# sanity: betting product == closed-form mixture
# ---------------------------------------------------------------------------
rng = np.random.default_rng(SEED)
x = flips(rng, 0.6, 5, 300)
closed = np.array([mixture_closed_form_log(300, int(k)) for k in x.sum(1)])
print("max |closed form - betting| (log):", np.abs(closed - mixture_log_e(x)[:, -1]).max())

# worked numbers quoted in the text
print("\nWorked coin numbers")
print("  LR(0.6) at 7/10 heads: %.3f" % (1.2 ** 7 * 0.8 ** 3))
print("  LR(0.6) at 65/100 heads: %.2f" % (1.2 ** 65 * 0.8 ** 35))
print("  mixture at 65/100 heads: %.2f" % np.exp(mixture_closed_form_log(100, 65)))
print("  best LR in hindsight at 65/100: %.1f" % (2 ** 100 * 0.65 ** 65 * 0.35 ** 35))
kl = lambda a, b: a * log(a / b) + (1 - a) * log((1 - a) / (1 - b))
print("  KL(0.6||0.5) = %.5f nats/flip;  KL(0.6||0.8) = %.5f;  KL(0.6||0.4) = %.5f"
      % (kl(0.6, 0.5), kl(0.6, 0.8), kl(0.6, 0.4)))
print("  growth of LR(0.8) on a 60%% coin: %.5f; of LR(0.4): %.5f"
      % (kl(0.6, 0.5) - kl(0.6, 0.8), kl(0.6, 0.5) - kl(0.6, 0.4)))
for p in (0.05, 0.01, 0.005, 0.001):
    print("  calibrators at p=%g: 1/(2 sqrt p)=%.2f | 1/sqrt p - 1=%.2f | sup over kappa=%.2f | 1/p=%.0f"
          % (p, 1 / (2 * sqrt(p)), 1 / sqrt(p) - 1, 1 / (-np.e * p * log(p)), 1 / p))

# ---------------------------------------------------------------------------
# D1  peeking: false-alarm rate on a fair coin
# ---------------------------------------------------------------------------
print("\nD1 peeking")
N, R, CH = 10_000, 20_000, 1_000
rng = np.random.default_rng(SEED + 1)
first_z = np.full(R, np.inf)       # p < 0.05, checked after every flip from flip 10
first_z100 = np.full(R, np.inf)    # p < 0.05, checked every 100 flips
first_e = np.full(R, np.inf)       # mixture e-process >= 20, checked after every flip
t_all = np.arange(1, N + 1)
for c in range(R // CH):
    x = flips(rng, 0.5, CH, N)
    rej = np.abs(z_stat(x)) >= stats.norm.isf(ALPHA / 2)
    sl = slice(c * CH, (c + 1) * CH)
    first_z[sl] = first_hit(rej & (t_all >= MIN_P_FLIPS))
    first_z100[sl] = first_hit(rej & (t_all % 100 == 0))
    first_e[sl] = first_hit(mixture_log_e(x) >= LOG_T)
grid = np.unique(np.round(np.logspace(1, 4, 90)).astype(int))
d1 = {
    "note": "fair coin, %d simulated runs of %d flips; share of runs that have raised a false alarm by flip n" % (R, N),
    "n": grid.tolist(),
    "p_every_flip": r([(first_z <= n).mean() for n in grid]),
    "p_every_100": r([(first_z100 <= n).mean() for n in grid]),
    "e_every_flip": r([(first_e <= n).mean() for n in grid]),
    "alpha": ALPHA,
    "quoted": {},
}
for n in (10, 100, 1000, 10_000):
    q = {"p_every_flip": float((first_z <= n).mean()),
         "p_every_100": float((first_z100 <= n).mean()),
         "e_every_flip": float((first_e <= n).mean())}
    d1["quoted"][str(n)] = q
    print("  by n=%6d: p every flip %.3f | p every 100 flips %.3f | e-process %.4f"
          % (n, q["p_every_flip"], q["p_every_100"], q["e_every_flip"]))
dump("peeking", d1)
E_FALSE_1000 = float((first_e <= 1000).mean())

# ---------------------------------------------------------------------------
# D2  what an e-value looks like under the null and under an alternative (exact)
# ---------------------------------------------------------------------------
print("\nD2 distribution of the mixture e-value at a fixed n (exact binomial)")


def exact_distribution(n):
    hs = np.arange(0, n + 1)
    loge = np.array([mixture_closed_form_log(n, int(h)) for h in hs])    # natural log
    pm0 = stats.binom.pmf(hs, n, 0.5)
    pm1 = stats.binom.pmf(hs, n, 0.6)
    o = np.argsort(loge)

    def median(pm):
        return float(np.exp(loge[o][np.searchsorted(np.cumsum(pm[o]), 0.5)]))

    out = {
        "n": n,
        "min_log10_e": float(loge.min() / np.log(10)),
        "mean_under_null": float((np.exp(loge) * pm0).sum()),
        "p_null_ge_20": float(pm0[loge >= LOG_T].sum()),
        "p_alt_ge_20": float(pm1[loge >= LOG_T].sum()),
        "p_null_le_1": float(pm0[loge <= 0].sum()),
        "p_alt_le_1": float(pm1[loge <= 0].sum()),
        "median_null": median(pm0),
        "median_alt": median(pm1),
    }
    return out, loge / np.log(10), pm0, pm1


for n_ in (200, 400):
    q, _, _, _ = exact_distribution(n_)
    print("  n=%d: " % n_ + " | ".join("%s %.4g" % (k, v) for k, v in q.items() if k != "n"))
n2 = 400
q2, l10, pm0, pm1 = exact_distribution(n2)
edges = np.arange(-1.5, 14.0001, 0.5)                                     # log10 bins
idx = np.clip(np.digitize(l10, edges) - 1, 0, len(edges) - 2)
d2 = {
    "note": "exact distribution of the uniform-mixture e-value after n=400 flips; null = fair coin, alternative = 60% heads. Probabilities per bin of log10(E).",
    "bin_edges_log10": r(edges, 2),
    "prob_null": r(np.bincount(idx, weights=pm0, minlength=len(edges) - 1), 6),
    "prob_alt": r(np.bincount(idx, weights=pm1, minlength=len(edges) - 1), 6),
    "threshold": THRESH,
}
d2.update(q2)
dump("distribution", d2)

# ---------------------------------------------------------------------------
# D3  calibration curves (analytic; values only for the table in the text)
# ---------------------------------------------------------------------------
ps = np.logspace(-4, 0, 161)
with np.errstate(divide="ignore", invalid="ignore"):
    mix_cal = np.where(ps < 1, (1 - ps + ps * np.log(ps)) / (ps * np.log(ps) ** 2), 0.5)
    sup_cal = np.where(ps < np.exp(-1), 1 / (-np.e * ps * np.log(ps)), 1.0)
d3 = {
    "note": "p-to-e calibrators f(p): decreasing, integrate to 1 on [0,1]. 'sup' is the pointwise upper envelope of the family kappa*p^(kappa-1); it is NOT itself a calibrator. 'inverse' is 1/p, the e-to-p direction read backwards.",
    "p": r(ps, 6),
    "kappa_half": r(1 / (2 * np.sqrt(ps)), 4),          # f(p) = 1/(2 sqrt p)
    "shafer": r(1 / np.sqrt(ps) - 1, 4),                 # f(p) = p^(-1/2) - 1
    "mixture": r(mix_cal, 4),                            # integral of kappa p^(kappa-1) d kappa
    "sup": r(sup_cal, 4),
    "inverse": r(1 / ps, 4),
    "marks": [{"p": p, "kappa_half": 1 / (2 * sqrt(p)), "sup": 1 / (-np.e * p * log(p)), "inverse": 1 / p}
              for p in (0.05, 0.01, 0.005, 0.001)],
}
dump("calibration", d3)

# ---------------------------------------------------------------------------
# D4  wealth paths under the null and under an alternative
# ---------------------------------------------------------------------------
print("\nD4 wealth paths")
n4, k4 = 1000, 40
# 40 runs cannot show a 3.7% rate exactly. Take the first seed whose fair-coin panel has 2 of 40 runs
# reaching 20 (the long-run rate predicts 1.5), so the picture does not over- or understate the rate.
for seed4 in range(SEED + 4, SEED + 400):
    rng = np.random.default_rng(seed4)
    if np.isfinite(first_hit(mixture_log_e(flips(rng, 0.5, k4, n4)) >= LOG_T)).sum() == 2:
        break
rng = np.random.default_rng(seed4)
print("  seed", seed4)
d4 = {"note": "uniform-mixture e-process (= Laplace plug-in betting), %d simulated runs per coin, log10 of wealth after each flip. Seed chosen so that 2 of the 40 fair-coin runs reach 20, close to the long-run rate." % k4,
      "n": n4, "threshold": THRESH, "panels": {}}
for key, p in (("null", 0.5), ("alt", 0.6)):
    lw = mixture_log_e(flips(rng, p, k4, n4)) / np.log(10)
    hit = first_hit(lw >= log10(THRESH))
    if key == "alt":
        pick = int(np.argmin(np.abs(hit - np.median(hit))))          # a run that stops at a typical time
    else:
        pick = int(np.argsort(lw[:, -1])[k4 // 2])                    # a typical fair-coin run
    d4["panels"][key] = {
        "heads_prob": p,
        "log10_wealth": r(lw, 3),
        "highlight": pick,
        "first_hit": [None if np.isinf(h) else int(h) for h in hit],
        "n_hit": int(np.isfinite(hit).sum()),
        "highlight_hit": None if np.isinf(hit[pick]) else int(hit[pick]),
        "final_median_log10": float(np.median(lw[:, -1])),
    }
    print("  %-4s: %d of %d runs reach 20 within %d flips; highlighted run hits at %s; median final wealth %.3g"
          % (key, d4["panels"][key]["n_hit"], k4, n4, d4["panels"][key]["highlight_hit"], 10 ** d4["panels"][key]["final_median_log10"]))
d4["null_false_alarm_within_1000_large_sim"] = E_FALSE_1000
print("  large simulation: fair coins that reach 20 within 1,000 flips: %.4f" % E_FALSE_1000)
dump("wealth_paths", d4)

# ---------------------------------------------------------------------------
# D5  constructions compared on a 60%-heads coin
# ---------------------------------------------------------------------------
print("\nD5 constructions on a 60%-heads coin")
n5, R5 = 600, 4000
rng = np.random.default_rng(SEED + 5)
x = flips(rng, 0.6, R5, n5)
t5 = np.arange(1, n5 + 1)
logp = log_p_two_sided(z_stat(x))
cal = -0.5 * logp - log(2)                      # log of 1/(2 sqrt p_n): an e-value at ONE fixed n only
series = {
    "lr_right": lr_log_e(x, 0.6),
    "lr_overconfident": lr_log_e(x, 0.8),
    "lr_wrong_side": lr_log_e(x, 0.4),
    "mixture": mixture_log_e(x),
    "calibrated_p": cal,
}
d5 = {"note": "coin with 60%% heads, %d simulated runs; geometric mean of each e-value after n flips, as log10. 'calibrated_p' is 1/(2 sqrt p_n) for the two-sided z-test p-value: a valid e-value only at one pre-planned n, not a process." % R5,
      "n": t5.tolist(), "threshold": THRESH, "series": {}, "quoted": {}}
for name, le in series.items():
    geo = le.mean(0) / np.log(10)
    d5["series"][name] = r(geo, 4)
    stop = first_hit(le >= LOG_T)
    q = {"geo_at_200": float(10 ** geo[199]), "geo_at_600": float(10 ** geo[-1]),
         "reached_20_by_600": float(np.mean(stop <= n5)), "median_stop": float(np.median(stop))}
    d5["quoted"][name] = q
    print("  %-18s typical E@200=%10.3g  E@600=%10.3g  reached 20 by 600: %.3f  median stop %s"
          % (name, q["geo_at_200"], q["geo_at_600"], q["reached_20_by_600"], q["median_stop"]))
dump("constructions", d5)

# ---------------------------------------------------------------------------
# D6  the price of flexibility: share of runs that have rejected by flip n
# ---------------------------------------------------------------------------
print("\nD6 price of flexibility (60%-heads coin)")
n6, R6 = 1000, 20_000
rng = np.random.default_rng(SEED + 6)
x = flips(rng, 0.6, R6, n6)
stop_mix = first_hit(mixture_log_e(x) >= LOG_T)
stop_lr = first_hit(lr_log_e(x, 0.6) >= LOG_T)
t6 = np.arange(1, n6 + 1)
zc = stats.norm.isf(ALPHA / 2)
power = np.empty(n6)
for i, n in enumerate(t6):                       # exact power of ONE two-sided z-test at a pre-planned n
    h = np.arange(0, n + 1)
    rej = np.abs((h - n / 2) / sqrt(n / 4)) >= zc
    power[i] = stats.binom.pmf(h, n, 0.6)[rej].sum()
cdf_mix = np.array([(stop_mix <= n).mean() for n in t6])
cdf_lr = np.array([(stop_lr <= n).mean() for n in t6])
smooth = np.array([power[max(0, i - 5): i + 6].mean() for i in range(n6)])   # 11-flip average removes binomial sawtooth


def first_n(curve, level):
    k = np.argmax(curve >= level)
    return int(t6[k]) if curve[k] >= level else None


d6 = {"note": "coin with 60%% heads. 'z_power' is the exact power of one two-sided z-test run at a pre-planned n (no peeking); 'z_power_smooth' averages it over an 11-flip window to remove the binomial sawtooth. 'mixture' and 'lr_right' are the share of %d simulated runs whose e-process has reached 20 by flip n, checking after every flip." % R6,
      "n": t6.tolist(), "z_power": r(power, 4), "z_power_smooth": r(smooth, 4),
      "mixture": r(cdf_mix, 4), "lr_right": r(cdf_lr, 4), "quoted": {}}
d6["quoted"] = {
    "z_power_at_100": float(power[99]), "z_power_at_200": float(power[199]), "z_power_at_300": float(power[299]),
    "z_n_for_80": first_n(smooth, 0.8), "z_n_for_90": first_n(smooth, 0.9),
    "mixture_median_stop": float(np.median(stop_mix)), "lr_median_stop": float(np.median(stop_lr)),
    "mixture_n_for_80": first_n(cdf_mix, 0.8), "lr_n_for_80": first_n(cdf_lr, 0.8),
    "mixture_n_for_90": first_n(cdf_mix, 0.9), "lr_n_for_90": first_n(cdf_lr, 0.9),
    "mixture_rejected_by_200": float(cdf_mix[199]), "lr_rejected_by_200": float(cdf_lr[199]),
    "mixture_mean_stop_given_1000": float(np.mean(np.minimum(stop_mix, n6))),
    "mixture_rejected_by_1000": float(cdf_mix[-1]),
    "mixture_stop_quartiles": [float(v) for v in np.quantile(stop_mix[np.isfinite(stop_mix)], [0.1, 0.25, 0.5, 0.75, 0.9])],
}
for k, v in d6["quoted"].items():
    print("  %-30s %s" % (k, v))
dump("price", d6)

# ---------------------------------------------------------------------------
# D7  e-BH on 20 coins
# ---------------------------------------------------------------------------
print("\nD7 e-BH: 20 coins, 6 biased (60% heads), 500 flips each, FDR level 0.1")
m7, n7, a7, n_alt = 20, 500, 0.10, 6
rng = np.random.default_rng(SEED + 7)
truth = np.array([True] * n_alt + [False] * (m7 - n_alt))
x = np.concatenate([flips(rng, 0.6, n_alt, n7), flips(rng, 0.5, m7 - n_alt, n7)])
e = np.exp(mixture_log_e(x)[:, -1])
order = np.argsort(-e)
ks = np.arange(1, m7 + 1)
need = m7 / (a7 * ks)                          # the k-th largest e-value must reach m/(alpha k)
ok = e[order] >= need
kstar = int(ks[ok].max()) if ok.any() else 0
d7 = {"note": "one simulated run: %d coins, %d flips each, %d of them biased (60%% heads). e-BH at level %.2f rejects the k* largest e-values, where k* is the largest k with e_(k) >= m/(alpha k)." % (m7, n7, n_alt, a7),
      "m": m7, "alpha": a7, "flips_per_coin": n7,
      "sorted_e": r(e[order], 4), "sorted_is_biased": truth[order].tolist(),
      "heads": x.sum(1)[order].tolist(),
      "required": r(need, 3), "k_star": kstar,
      "rejected_biased": int(truth[order][:kstar].sum()), "rejected_fair": int((~truth[order][:kstar]).sum())}
print("  sorted e-values:", ", ".join("%.3g%s" % (v, "*" if b else "") for v, b in zip(e[order], truth[order])))
print("  k* = %d  (biased rejected %d, fair rejected %d); thresholds m/(alpha k): %s"
      % (kstar, d7["rejected_biased"], d7["rejected_fair"], ", ".join("%.0f" % v for v in need[:8])))
# long-run check of the FDR guarantee, also with all coins sharing half of their flips (dependence)
rng = np.random.default_rng(SEED + 70)
fdp_ind, fdp_dep, pow_ind, pow_dep, bh_fdp, bh_pow = [], [], [], [], [], []
for _ in range(4000):
    xi = np.concatenate([flips(rng, 0.6, n_alt, n7), flips(rng, 0.5, m7 - n_alt, n7)])
    ei = np.exp(mixture_log_e(xi)[:, -1])
    shared = flips(rng, 0.5, 1, n7 // 2)                      # fair coins that reuse the same flips for half the run
    xd = xi.copy()
    xd[n_alt:, : n7 // 2] = shared
    ed = np.exp(mixture_log_e(xd)[:, -1])
    for arr, fd, pw in ((ei, fdp_ind, pow_ind), (ed, fdp_dep, pow_dep)):
        o = np.argsort(-arr)
        okk = arr[o] >= need
        kk = int(ks[okk].max()) if okk.any() else 0
        fd.append((~truth[o][:kk]).sum() / max(kk, 1))
        pw.append(truth[o][:kk].sum() / n_alt)
    pv = np.exp(log_p_two_sided(z_stat(xi)[:, -1]))           # Benjamini-Hochberg on z-test p-values, same data
    o = np.argsort(pv)
    okk = pv[o] <= a7 * ks / m7
    kk = int(ks[okk].max()) if okk.any() else 0
    bh_fdp.append((~truth[o][:kk]).sum() / max(kk, 1))
    bh_pow.append(truth[o][:kk].sum() / n_alt)
d7["long_run"] = {"runs": 4000, "bound": a7 * (m7 - n_alt) / m7,
                  "ebh_fdr_independent": float(np.mean(fdp_ind)), "ebh_fdr_shared_flips": float(np.mean(fdp_dep)),
                  "ebh_power_independent": float(np.mean(pow_ind)), "ebh_power_shared_flips": float(np.mean(pow_dep)),
                  "bh_fdr_independent": float(np.mean(bh_fdp)), "bh_power_independent": float(np.mean(bh_pow))}
print("  long run (4000 repeats), guarantee alpha*m0/m = %.3f" % d7["long_run"]["bound"])
for k, v in d7["long_run"].items():
    if k not in ("runs", "bound"):
        print("    %-26s %.4f" % (k, v))
dump("ebh", d7)

# ---------------------------------------------------------------------------
# S1  one concrete run for the overview schematic
# ---------------------------------------------------------------------------
print("\nS1 overview run: 40 planned flips of a coin with 75% heads")
n8 = 40
best = None
for seed in range(1, 20000):
    rr = np.random.default_rng(seed)
    xs = flips(rr, 0.75, 1, n8)
    lw = mixture_log_e(xs)[0]
    hit = first_hit((lw >= LOG_T)[None, :])[0]
    # exactly 30 heads (75%), an early dip, and wealth that crosses 20 late and stays above it
    if int(xs.sum()) == 30 and np.isfinite(hit) and 35 <= hit <= 38 and lw[int(hit) - 1:].min() >= LOG_T \
            and lw[:12].min() < log(0.7) and lw[:25].max() < log(8):
        best = (seed, xs[0], lw, int(hit))
        break
seed8, xs8, lw8, hit8 = best
z8 = z_stat(xs8[None, :])[0]
p8 = np.exp(log_p_two_sided(z8))
d8 = {"note": "one simulated run used by the overview figure: 40 flips of a coin with 75% heads. The seed was chosen for a clear picture: exactly 30 heads, and wealth that first reaches 20 late and stays above it.",
      "flips": xs8.tolist(), "heads": int(xs8.sum()), "n": n8,
      "wealth": r(np.exp(lw8), 4), "p_running": r(p8, 5),
      "p_final": float(p8[-1]), "z_final": float(z8[-1]),
      "wealth_final": float(np.exp(lw8[-1])), "first_hit_20": hit8, "wealth_at_hit": float(np.exp(lw8[hit8 - 1]))}
print("  seed %d: %d heads of %d, z=%.3f, p=%.5f, final wealth %.1f, wealth first >= 20 at flip %d (%.1f)"
      % (seed8, d8["heads"], n8, d8["z_final"], d8["p_final"], d8["wealth_final"], hit8, d8["wealth_at_hit"]))
dump("overview_run", d8)

# ---------------------------------------------------------------------------
# betting on bounded scores (no likelihood): numbers quoted in the text
# ---------------------------------------------------------------------------
print("\nBounded scores in [0,1], one-sided betting test of mean <= 0.5")


def bet_bounded(xs, m=0.5, c=0.5, hoeffding=False):
    reps, n = xs.shape
    logw = np.zeros(reps)
    first = np.full(reps, np.inf)
    s1 = np.zeros(reps)
    s2 = np.zeros(reps)
    for t in range(n):
        k = t + 1
        mu = (s1 + 0.5) / k                         # shrunk running mean (predictable)
        var = (s2 + 0.25) / k - mu ** 2
        if hoeffding:                               # exp(lam (x - m) - lam^2 / 8), lam = 4 (mu - m) clipped at 0
            lam = np.clip(4 * (mu - m), 0, None)
            logw += lam * (xs[:, t] - m) - lam ** 2 / 8
        else:
            lam = np.clip((mu - m) / (np.maximum(var, 1e-6) + (mu - m) ** 2), 0, c / m)
            logw += np.log1p(lam * (xs[:, t] - m))
        first = np.where((logw >= LOG_T) & np.isinf(first), k, first)
        s1 += xs[:, t]
        s2 += xs[:, t] ** 2
    return first


n9 = 2000
rng = np.random.default_rng(SEED + 9)
null_scores = rng.beta(2, 2, (20_000, n9))            # mean exactly 0.5
alt_scores = rng.beta(2.4, 2.0, (4000, n9))           # mean 2.4/4.4 = 0.545
for label, hoeff in (("betting (Kelly-style stake)", False), ("exponential (Hoeffding) e-process", True)):
    f0, f1 = bet_bounded(null_scores, hoeffding=hoeff), bet_bounded(alt_scores, hoeffding=hoeff)
    print("  %-34s false alarms within %d: %.4f | alt mean %.3f: rejected %.3f, median stop %s"
          % (label, n9, np.mean(f0 <= n9), 2.4 / 4.4, np.mean(f1 <= n9), np.median(f1)))

print("\ndone")
