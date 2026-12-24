"""Release-check risk, step 4: why the first window reads low, and what a plan could predict. Argument: cache prefix."""
import sys
from collections import defaultdict, Counter
import numpy as np
from rc import *
C = sys.argv[1]
print("pad orientation by handoff in development tours that recorded it:", dict(Counter((r["k"], round(r["padA_z"])) for r in load(C, "dev") if r["src"] == "dev_tour" and r["padA_z"] is not None)))
R = [dict(r, set=n) for n, g in (("D10", "d10"), ("PR2", "pr2"), ("PR3", "pr3")) for r in load(C, g)]
def tilt(M):                                   # cube rotation in A's grip away from the nearest square pose, deg about (x, y = pad normal, z = approach)
    from scipy.spatial.transform import Rotation as Q
    M = np.array(M); N = np.zeros((3, 3)); A = np.abs(M).copy()
    for _ in range(3):
        i, j = np.unravel_index(A.argmax(), A.shape); N[i, j] = np.sign(M[i, j]); A[i, :] = -1; A[:, j] = -1
    return np.degrees(Q.from_matrix(M @ N.T).as_rotvec())
for r in R:
    i0, ws = windows(r, "57/58.5"); a, b = ws[0]; y = r["f0"][a:b]; x = r["t"][a:b] - r["t"][a]
    r["m"], r["s"] = y.mean(), np.polyfit(x, y, 1)[0]; r["wait"] = max(0, (r["clear"] - i0) * .005); r["apclear"] = r["apA"][min(r["clear"], len(r["apA"]) - 1)]
    r["NA"] = r["tips"][a, :2].sum(); r["end"] = r["f0"][-40:].mean(); r["lift"] = r["end"] - r["m"]; r["tl"] = tilt(r["R_A"]); r["g"] = r["edge"][2].split(":")[1] + ":" + r["edge"][2].split(":")[2]
    r["p"] = float((stop(r)[0] * EW).sum()); r["Bmin"] = r["tips"][:, 2:].min(); r["shift"] = np.linalg.norm(r["pB"] - r["pB"][0], axis=1).max()
    r["gap"] = 57 * (abs(np.cos(np.radians(r["tl"][2]))) + abs(np.sin(np.radians(r["tl"][2])))) - 57
print("\nA's grasp (n = approach side, y = pad axis) | set: releases, low first window (<0.216), re-check or stop zone (<0.11), median contact time after the separation point s, largest | median aperture where A is clear mm")
for g in sorted({r["g"] for r in R}):
    for s in ("D10", "PR2", "PR3"):
        L = [r for r in R if r["g"] == g and r["set"] == s]
        if L: print(f"  {g:10} {s}: {len(L):2}, {sum(r['m']<.216 for r in L)}, {sum(r['m']<.11 for r in L)} | {np.median([r['wait'] for r in L]):.3f}, {max(r['wait'] for r in L):.3f} | {np.median([r['apclear'] for r in L]):.2f} | sep {L[0]['sep']}")
print("\nlow first windows (noise-free mean < 0.216 N), all sets:")
print("  set tour k grasp before | mean N, slope N/s | load at end N | A normal force at window start N | contact after separation s | A clear at mm | cube rotation in A deg (x, y, z) | B min finger N, cube shift in B mm | false stop")
for r in sorted(R, key=lambda r: r["m"]):
    if r["m"] < .216: print(f"  {r['set']} {r['rec'][-10:-5]} k{r['k']:2} {r['g']} {'>'.join(r['prev'] or [])} | {r['m']:6.3f} {r['s']:5.2f} | {r['end']:.3f} | {r['NA']:.2f} | {r['wait']:.3f} | {r['apclear']:.2f} | {r['tl'].round(2)} | {r['Bmin']:.1f} {r['shift']:.3f} | {r['p']:.4f}")
print("\ncorrelations over all", len(R), "releases, and within the two grasps with horizontal pads")
def cc(L, a, b): return round(float(np.corrcoef([a(r) for r in L], [b(r) for r in L])[0, 1]), 2)
for n, L in (("all", R), ("n+z:y-y", [r for r in R if r["g"] == "n+z:y-y"]), ("n-x:y+y", [r for r in R if r["g"] == "n-x:y+y"])):
    print(f"  {n}: contact time vs |cube yaw about A's approach| {cc(L, lambda r: abs(r['tl'][2]), lambda r: r['wait'])}, aperture at clear vs |yaw| {cc(L, lambda r: abs(r['tl'][2]), lambda r: r['apclear'])}, mean load vs contact time {cc(L, lambda r: r['wait'], lambda r: r['m'])}, vs A force at the window start {cc(L, lambda r: r['NA'], lambda r: r['m'])}, vs |yaw| {cc(L, lambda r: abs(r['tl'][2]), lambda r: r['m'])}")
print("\nplan features before A->B releases: share of low first windows (<0.216 N)")
def tab(name, f, L):
    d = defaultdict(list); [d[str(f(r))].append(r["m"] < .216) for r in L]; print("  " + name, {str(k): f"{sum(v)}/{len(v)}" for k, v in sorted(d.items(), key=str)})
for nm, L in (("D10+PR2", [r for r in R if r["set"] != "PR3"]), ("PR3", [r for r in R if r["set"] == "PR3"])):
    print(nm); tab("operation before", lambda r: (r["prev"] or ["start"])[-1], L); tab("E_z, operation before", lambda r: (r["prev"] or ["start"])[-1], [r for r in L if r["g"] == "n+z:y-y"]); tab("after a carry: last two operations", lambda r: r["prev"][-2:], [r for r in L if r["prev"] and r["prev"][-1] == "reorient"]); tab("after a carry: grasp", lambda r: r["g"], [r for r in L if r["prev"] and r["prev"][-1] == "reorient"]); tab("E_z, handoff number", lambda r: "k<=5" if r["k"] <= 5 else "k>5", [r for r in L if r["g"] == "n+z:y-y"])
import json; json.dump([{k: (v if not isinstance(v, np.ndarray) else None) for k, v in r.items() if k in ("set", "rec", "k", "g", "m", "s", "wait", "p")} for r in R], open(C + ".mech.json", "w"), default=float)
print("\nfriction check, 5 ms samples with A in contact in the first window: (load at end - load now) / (sum of A's normal forces); pad friction coefficient in the model 0.8")
q = [np.median((r["end"] - r["f0"][a:b]) / np.maximum(r["tips"][a:b, :2].sum(1), 1e-9)) for r in R if r["m"] < .216 for a, b in [windows(r, "57/58.5")[1][0]]]; print("  medians for the ten low releases:", np.round(q, 2))
aft = lambda r: bool(r["prev"]) and r["prev"][-1] == "reorient"
for n, L in (("after a carry", [r for r in R if aft(r)]), ("not after a carry", [r for r in R if not aft(r)])):
    print(f"  {n}: {len(L)} releases, |yaw| median {np.median([abs(r['tl'][2]) for r in L]):.2f} deg, A force at window start median {np.median([r['NA'] for r in L]):.2f} N, smallest mean load {min(r['m'] for r in L):.3f} N, false stops expected {sum(r['p'] for r in L):.4f}")
P = [r for r in R if r["set"] == "PR3"]
print("\nrule 'release directly after a carry, A's pads horizontal' (from D10+PR2) on PR3: flags", sum(aft(r) and r["sep"] == 57 for r in P), "of", len(P), "releases in", len({r["rec"] for r in P if aft(r) and r["sep"] == 57}), "of 10 tours; low windows flagged", sum(aft(r) and r["sep"] == 57 and r["m"] < .216 for r in P), "of", sum(r["m"] < .216 for r in P), "; flagged per tour", [sum(aft(r) and r["sep"] == 57 for r in P if r["rec"] == q) for q in sorted({r["rec"] for r in P})])
q = [r for r in R if aft(r) and r["sep"] == 57]; print("cause split of the low ones: A force at window start against the other releases after a carry (median N):", round(float(np.median([r["NA"] for r in q if r["m"] < .216])), 2), round(float(np.median([r["NA"] for r in q if r["m"] >= .216])), 2), "| |yaw| deg", round(float(np.median([abs(r["tl"][2]) for r in q if r["m"] < .216])), 2), round(float(np.median([abs(r["tl"][2]) for r in q if r["m"] >= .216])), 2))
