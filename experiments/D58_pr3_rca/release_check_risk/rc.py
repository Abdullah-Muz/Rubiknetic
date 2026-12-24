"""Shared code: exact chance that the release check stops, given the noise-free load of a release.
Noise (noise_model.py): independent N(0, 0.1 N) per 200 Hz sample; tare = mean of 60 samples, one error e per tour.
For a window of n samples the noisy mean and the noisy least-squares slope are independent normals, so every window has
exact chances of ok / re-check / stop given e; e is integrated with 41 Gauss-Hermite nodes."""
import json
import numpy as np
from scipy.stats import norm
SD, THR, WIN, HOR = .1, .11, 30, 4
X, W = np.polynomial.hermite_e.hermegauss(41); EN, EW = X * SD / np.sqrt(60), W / W.sum()
BAND = (54.68, 56.18)
def load(cache, grp):
    rows = json.load(open(f"{cache}.{grp}.json")); z = np.load(f"{cache}.{grp}.npz")
    for r in rows:
        for q in ("t", "f0", "fs", "apA", "apB", "tips", "pB", "pA", "cz", "qgA", "fxy"): r[q] = z[f"{r['i']}|{q}"]
        # two development tours (28120, 28121) did not record A's pad orientation; in that fixed tour it is vertical at k = 3 and 9
        pz = r["padA_z"] if r["padA_z"] is not None else float(r["src"] == "dev_tour" and r["k"] in (3, 9))
        r["sep"] = 58.5 if pz > .7 else 57.
        r["clear"] = int(np.flatnonzero(r["tips"][:, :2].max(1) > 0)[-1] + 1) if (r["tips"][:, :2] > 0).any() else 0
    return rows
def first(r, ap): i = np.flatnonzero(r["apA"] > ap); return int(i[0]) if len(i) else None
START = {"57/58.5": lambda r: first(r, r["sep"]), "58.5": lambda r: first(r, 58.5), "clear": lambda r: max(r["clear"], first(r, r["sep"]) or 0)}
def windows(r, start, n=HOR):
    i0 = START[start](r); out = []
    if i0 is None: return None, []
    for w in range(n):                          # the sample that closes a window is not used in the next one
        a, b = i0 + WIN * w + (w > 0), i0 + WIN * (w + 1)
        if b >= len(r["t"]): break
        out.append((a, b))
    return i0, out
def pwin(y, x, S, e):
    """chances (ok, reversed, low and rising, low and flat) of one window for tare errors e"""
    n = len(y); x = x - x.mean(); m, s = y.mean() - e, (x * y).sum() / (x * x).sum(); sm, ss = SD / np.sqrt(n), SD / np.sqrt((x * x).sum())
    ok, rev = norm.sf((THR - m) / sm), norm.cdf((-THR - m) / sm); low = 1 - ok - rev; up = norm.sf((S - s) / ss)
    return ok, rev, low * up, low * (1 - up)
def stop(r, S=2.5, start="57/58.5", flats=1, apb=False, rule="C2c", e=EN):
    """chance of a stop per tare node, and the chance-weighted decision delay (s) after the window start.
    flats: number of low-and-flat windows needed; apb: a low-and-flat window re-checks while B's aperture is in its band."""
    i0, ws = windows(r, start); e = np.asarray(e)
    if not ws: return np.ones_like(e), np.nan
    st = {0: np.ones_like(e)}; P = np.zeros_like(e); D = np.zeros_like(e)
    for w, (a, b) in enumerate(ws):
        ok, rev, up, fl = pwin(r["f0"][a:b], r["t"][a:b], S, e); last = w == len(ws) - 1; new = {}
        inb = BAND[0] <= r["apB"][min(b, len(r["apB"]) - 1)] <= BAND[1]
        if rule == "V0": q = st.pop(0); return q * (1 - ok), .15
        for c, q in st.items():
            D += q * (ok + (0 if not last else rev + up + fl)) * .15 * (w + 1)
            rec = rev + up
            if apb and inb: rec, fl2 = rec + fl, 0 * fl
            else: fl2 = fl
            if last: P += q * (rec + fl2); continue
            new[c] = new.get(c, 0) + q * rec
            if c + 1 >= flats: P += q * fl2; D += q * fl2 * .15 * (w + 1)
            else: new[c + 1] = new.get(c + 1, 0) + q * fl2
        st = new
    return P, float((D * EW).sum()) if len(e) == len(EW) else np.nan
def tour(ps): return float(1 - (EW * np.prod(1 - np.array(ps), axis=0)).sum())     # shared tare error
def kl_upper(q, n, a=.05):
    """distribution-free one-sided upper bound on the mean of n independent values in [0, 1] (Chernoff-Hoeffding)."""
    k = lambda p: (q * np.log(q / p) if q > 0 else 0) + (1 - q) * np.log((1 - q) / (1 - p)); lo, hi = q, 1 - 1e-12
    for _ in range(100):
        m = (lo + hi) / 2; lo, hi = (m, hi) if k(m) < np.log(1 / a) / n else (lo, m)
    return hi
def recorded(r, S=2.5):
    i0, ws = windows(r, "57/58.5")
    for w, (a, b) in enumerate(ws):
        y, x = r["fs"][a:b], r["t"][a:b]; m, s = y.mean(), np.polyfit(x - x[0], y, 1)[0]
        if m >= THR: return "ok", w + 1
        if not (m < -THR or s > S): return "stop", w + 1
    return "stop", len(ws)
