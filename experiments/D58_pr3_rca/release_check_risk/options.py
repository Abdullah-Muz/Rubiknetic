"""Release-check risk, step 5: options for the rule, from recorded releases and recorded drops only. Argument: cache.
Groups: 'choose' = development + D10 (the data C2c came from); 'test' = PR2; PR3 is shown apart, because it raised the
question. Drops: the six recorded early releases (D26 F5 x3, TF5 x3)."""
import sys
from collections import defaultdict
import numpy as np
from rc import *
C = sys.argv[1]
G = {"choose c1 (dev + D10)": load(C, "dev") + load(C, "d10"), "test c1 (PR2)": load(C, "pr2"), "PR3 (raised the question)": load(C, "pr3")}
st = load(C, "straddle"); G["choose, two-layer (D10)"] = [r for r in st if r["src"] == "D10s"]; G["test, two-layer (PR2)"] = [r for r in st if r["src"] == "PR2s"]
D = load(C, "drops")
def dist(r, S=2.5, start="57/58.5", flats=1, apb=False, rule="C2c"):
    """(chance of a stop at window w, chance of ok at window w), averaged over the tare error; seconds from t(57/58.5) to the window start"""
    i0, ws = windows(r, start); n = len(ws); P, K = np.zeros(max(n, 1)), np.zeros(max(n, 1))
    if not n: P[0] = 1; return P, K, np.nan, []
    s = {0: np.ones_like(EN)}
    for w, (a, b) in enumerate(ws):
        ok, rev, up, fl = pwin(r["f0"][a:b], r["t"][a:b], S, EN); last = w == n - 1; new = {}
        inb = BAND[0] <= r["apB"][min(b, len(r["apB"]) - 1)] <= BAND[1]
        for c, q in s.items():
            K[w] += (EW * q * ok).sum(); re = rev + up
            if rule == "V0": P[w] += (EW * q * (1 - ok)).sum(); continue
            if apb and inb: re, fl_ = re + fl, 0 * fl
            else: fl_ = fl
            if last: P[w] += (EW * q * (re + fl_)).sum(); continue
            new[c] = new.get(c, 0) + q * re
            if c + 1 >= flats: P[w] += (EW * q * fl_).sum()
            else: new[c + 1] = new.get(c + 1, 0) + q * fl_
        s = new
        if rule == "V0": break
    return P, K, (i0 - first(r, r["sep"])) * .005, [r["t"][b] for a, b in ws]
O = [("(ref) rule before C2c", dict(rule="V0")), ("(a) C2c, S = 2.5", {})] + [(f"(b) S = {s}", dict(S=s)) for s in (0., 1., 1.5, 2., 3.)] + \
    [("(c1) wait for aperture 58.5 mm", dict(start="58.5")), ("(c2) wait until A is clear (audit truth, not online)", dict(start="clear")), ("(d) one more window before a stop", dict(flats=2)),
     ("(e) B's aperture in band: re-check", dict(apb=True)), ("(d)+(e)", dict(flats=2, apb=True))]
def last(r):                                     # last instant any fingertip carries 0.05 N or more before a 0.1 s gap
    f = r["tips"].max(1) < .05; run = 0
    for i, x in enumerate(f):
        run = run + 1 if x else 0
        if run * .005 >= .1: return r["t"][i - run + 1] - .005
    return None
print("expected false stops (sum over releases) | chance per tour (mean over G4-type tours) | clean decisions later than 0.15 s, latest")
for n, o in O:
    print(n)
    for g, L in G.items():
        q = [dist(r, **o) for r in L]; p = np.array([x[0].sum() for x in q]); t = defaultdict(list)
        for r, x in zip(L, p): t[r["rec"]].append(x)
        tt = [1 - np.prod(1 - np.array(v)) for k, v in t.items() if "/s28" in k]
        late = [x[2] + .15 * (1 + np.flatnonzero(x[1] > .001).max()) if (x[1] > .001).any() else np.nan for x in q]
        w = max(zip(p, L), key=lambda z: z[0])[1]
        print(f"    {g:27} n={len(L):3}: {abs(p.sum()):.4f} | {np.mean(tt) if tt else np.nan:.5f} | {sum(x > .151 for x in late)}, {np.nanmax(late):.2f} s | worst {w['rec'].split('/')[-1][-22:-5]} k{w['k']} {p.max():.4f}")
print("\nrecorded drops: chance of a miss ('ok') | chance that the stop comes more than 0.2 s after the last fingertip contact | first possible decision after last contact, s")
for r in D: r["last"] = last(r); print("  ", r["rec"].split("/")[-1], "k", r["k"], "last contact", r["last"], "separation point", r["t"][first(r, r["sep"])], "aperture B", round(float(r["apB"][first(r, r["sep"])]), 1), "sep", r["sep"], "| noise-free first window mean, slope", [round(float(v), 3) for v in (lambda a, b: (r["f0"][a:b].mean(), np.polyfit(r["t"][a:b], r["f0"][a:b], 1)[0]))(*windows(r, "57/58.5")[1][0])])
for n, o in O:
    s = []
    for r in D:
        P, K, dl, tb = dist(r, **o); lat = [t - r["last"] for t in tb] if r["last"] else [np.nan]
        s.append(f"{r['rec'].split('_')[-3 if 'TF5' in r['rec'] else -1 if False else -2][-5:]}: {K.sum():.1e} | {sum(p for p, l in zip(P, lat) if l > .2):.3f} | {lat[0]:.3f}")
    print(f"{n:52}", " ; ".join(s))
print("\nsmoothed estimate (sensitivity only): first-window mean and slope of every c1 release of the G4-type tours with A's pads horizontal, Gaussian kernel; expected C2c stop in the first window")
import json
M = [r for r in json.load(open(C + ".mech.json"))]; pts = np.array([(r["m"], r["s"]) for r in M if r["g"] in ("n+z:y-y", "n-x:y+y")]); held = np.array([(r["m"], r["s"]) for r in M if r["g"] in ("n+z:y-y", "n-x:y+y") and r["set"] != "D10"])
rng = np.random.default_rng(3)
for nm, X, nt in (("PR2+PR3", held, 15), ("with D10", pts, 18)):
    for f in (.25, .5, 1.):
        h = X.std(0) * len(X) ** (-1 / 6) * f; k = rng.integers(0, len(X), 400000); c = np.corrcoef(X.T); Lc = np.linalg.cholesky(c); y = X[k] + (rng.normal(size=(400000, 2)) @ Lc.T) * h
        sm, ss = np.hypot(SD / np.sqrt(30), SD / np.sqrt(60)), .4218
        mm = y[:, 0] + rng.normal(0, sm, len(y)); sl = y[:, 1] + rng.normal(0, ss, len(y)); p = ((mm < .11) & (mm >= -.11) & (sl <= 2.5)).mean()
        print(f"  {nm}, bandwidth x{f}: n={len(X)} releases with horizontal pads, {p:.4f} per release -> {1-(1-p)**(len(X)/nt):.3f} per tour ({len(X)/nt:.1f} such releases), {1-(1-p)**(20*len(X)/nt):.2f} for 20 tours, {1-(1-p)**(30*len(X)/nt):.2f} for 30")
