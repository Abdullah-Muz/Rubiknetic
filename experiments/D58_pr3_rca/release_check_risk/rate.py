"""Release-check risk, step 3: false-stop chance per release, per tour, for 20 and 30 tours. Argument: cache prefix."""
import sys
from collections import defaultdict
import numpy as np
from rc import *
C = sys.argv[1]; G = {g: load(C, g) for g in ("dev", "d10", "pr2", "pr3")}
P2 = ("dev_tour",)
sets = {"dev singles": [r for r in G["dev"] if r["src"] == "dev_single"], "dev tours": [r for r in G["dev"] if r["src"] == "dev_tour"], "dev fault tours (before the fault)": [r for r in G["dev"] if r["src"] == "dev_fault"],
        "D10 c1": G["d10"], "PR2 c1": G["pr2"], "PR3": G["pr3"]}
low = lambda r: r["f0"][slice(*windows(r, "57/58.5")[1][0])].mean()
tours = {}
print("group | releases (used to choose C2c) | records | recorded C2c: stop, re-check | low first window (<0.216 N) | expected false stops C2c | V0 rule | worst release")
allr = []
for n, L in sets.items():
    for r in L: r["p"], r["dly"] = stop(r); r["pm"] = float((r["p"] * EW).sum()); r["v0"] = float((stop(r, rule="V0")[0] * EW).sum()); r["set"] = n; allr.append(r)
    d = [recorded(r) for r in L]; w = max(L, key=lambda r: r["pm"]); t = defaultdict(list)
    for r in L: t[r["rec"]].append(r)
    tours[n] = {k: tour([r["p"] for r in v]) for k, v in t.items()}
    print(f"{n} | {len(L)} ({sum(r['used_D43'] for r in L)}) | {len(t)} | {sum(x[0]=='stop' for x in d)}, {sum(x[1]>1 for x in d)} | {sum(low(r)<.216 for r in L)} | {sum(r['pm'] for r in L):.4f} | {sum(r['v0'] for r in L):.3f} | {w['pm']:.4f} {w['rec'].split('/')[-1]} k{w['k']}")
print("\nreleases with a chance above 1e-6 (all groups):")
for r in sorted(allr, key=lambda r: -r["pm"]):
    if r["pm"] < 1e-6: break
    a, b = windows(r, "57/58.5")[1][0]; y, x = r["f0"][a:b], r["t"][a:b]
    print(f"  {r['pm']:.6f} (V0 {r['v0']:.3f}) {r['set']:12} {r['rec'].split('/')[-1]} k{r['k']} edge {r['edge'][2] if r['edge'] else '-'} noise-free mean {y.mean():.3f} N slope {np.polyfit(x, y, 1)[0]:.2f} N/s used {r['used_D43']}")
print("\nper tour, G4-type tours:")
for n in ("D10 c1", "PR2 c1", "PR3"): print(" ", n, {k.split("/")[-1][:-5]: float(f"{v:.2g}") for k, v in tours[n].items()})
rng = np.random.default_rng(1)
def line(name, q):
    q = np.array(q); n = len(q); m = q.mean(); b = q[rng.integers(0, n, (200000, n))].mean(1); lo, hi = np.quantile(b, [.025, .975]); u = kl_upper(m, n); f = lambda p, k: 1 - (1 - p) ** k
    print(f"{name}: n={n} tours, per tour {m:.4f} [bootstrap {lo:.5f}, {hi:.4f}; distribution-free upper {u:.3f}] | 20 tours {f(m,20):.3f} [{f(lo,20):.4f}, {f(hi,20):.3f}; {f(u,20):.3f}] | 30 tours {f(m,30):.3f} [{f(lo,30):.4f}, {f(hi,30):.3f}; {f(u,30):.3f}]")
v = lambda *a: [x for n in a for x in tours[n].values()]
print()
line("PR3", v("PR3")); line("PR2 c1", v("PR2 c1")); line("PR2 c1 + PR3 (not used to choose C2c)", v("PR2 c1", "PR3")); line("D10 + PR2 + PR3 c1", v("D10 c1", "PR2 c1", "PR3")); line("all c1 tours incl. development", v("dev tours", "dev fault tours (before the fault)", "D10 c1", "PR2 c1", "PR3"))
q = tours["PR3"]; k13 = [r for r in G["pr3"] if r["rec"].endswith("s28166.json")]; q2 = dict(q); q2[k13[0]["rec"]] = tour([r["p"] for r in k13 if r["k"] != 13])
line("PR2 c1 + PR3 without s28166 k13", list(tours["PR2 c1"].values()) + list(q2.values()))
print("PR3's own ten tours, new noise:", round(1 - np.prod([1 - x for x in q.values()]), 4), "| PR2 c1:", round(1 - np.prod([1 - x for x in tours['PR2 c1'].values()]), 6))
print("mean releases per G4 tour:", {n: round(len(sets[n]) / len(tours[n]), 1) for n in ("D10 c1", "PR2 c1", "PR3")})
