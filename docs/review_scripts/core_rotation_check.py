"""Independent check of experiments/D61_g6_long_plans/CORE_ROTATION_RISK_2026-12-24.md. DEVELOPMENT; UNSCORED; records read only; no MuJoCo.

  python -B core_rotation_check.py ROOT PART      ROOT: checkout with the records; PART: fits | boot | mech | press | split | joint | seeds

Shares no code with the reviewed study. Seeds of scored draws are never printed.
"""
import sys

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import glob  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402

import numpy as np  # noqa: E402
from scipy import optimize, stats  # noqa: E402
from scipy.spatial.transform import Rotation as Ro  # noqa: E402

E9 = "experiments/E9_scored_g4/"
SETS = {"D10": E9 + "pilot_d10/run/results/D10/s*.json", "PR2": E9 + "pilot_r2/run/results/PR2/s*.json", "PR3": E9 + "pilot_r3/run/results/PR3/s*.json"}
FACE = {"U": (0, 0, 1), "D": (0, 0, -1), "R": (1, 0, 0), "L": (-1, 0, 0), "F": (0, -1, 0), "B": (0, 1, 0)}
N_HALF, N_QUART, LIM = 32, 88, 2.0


def load(root):
    out = []
    for name, pat in SETS.items():
        for f in sorted(glob.glob(os.path.join(root, pat))):
            r = json.load(open(f))
            if "turn_logs" not in r:
                continue
            pe = r["phase_end_core_pose"]
            ops = [o if isinstance(o, str) else o.get("op", "") for o in r.get("ops", [])]
            iturn = [i for i, o in enumerate(ops) if o.startswith("turn")]
            for n, (tag, t) in enumerate(r["turn_logs"].items()):
                m = t.get("move") or {}
                if "core_rot_deg" not in m or t.get("fault"):
                    continue
                q = dict(set=name, tour=r["trial_id"], hold=r["hold"], tag=tag, half="2" in t["face"], val=m["core_rot_deg"], n=n, k=int(tag[1:].rstrip("+")))
                i = iturn[n] if n < len(iturn) else None
                q["after_carry"] = bool(i and ops[i - 1].startswith("carry"))
                a0, b0, a1 = (Ro.from_matrix(np.array(pe[p][s]["R"])) for p, s in ((f"TA_{tag}", "A"), (f"TA_{tag}", "B"), (f"TURN_{tag}", "A")))
                q["vec"] = np.degrees((a1 * a0.inv()).as_rotvec())
                sq = min((a0 * g.inv() for g in Ro.create_group("O")), key=lambda x: x.magnitude())
                q["crook"] = np.degrees(sq.as_rotvec())
                c = a0.apply(np.array(FACE[t["face"][0]], float))
                roll = -(a0 * b0.inv()).as_matrix()[:, 2]
                ang = np.radians({"": -90, "2": 180, "'": 90}[t["face"][1:]])
                q["forced"] = np.degrees((Ro.from_rotvec(ang * roll) * Ro.from_rotvec(-ang * c)).as_rotvec())
                z = np.array([0, 0, 1.0])
                q["unit"] = np.array([np.degrees((Ro.from_rotvec(ang * Ro.from_rotvec(np.radians(1) * e).apply(z)) * Ro.from_rotvec(-ang * z)).as_rotvec()) for e in np.eye(3)[:2]])
                out.append(q)
    return out


# --- shapes ---------------------------------------------------------------------------------------------------------------------------------
def ray(x):
    s2 = (x ** 2).mean() / 2
    return stats.rayleigh.logpdf(x, scale=s2 ** .5).sum(), lambda u: np.exp(-u * u / 2 / s2)


def wei(x):
    lx = np.log(x)
    c = optimize.brentq(lambda c: (x ** c * lx).sum() / (x ** c).sum() - 1 / c - lx.mean(), .2, 30)
    s = (x ** c).mean() ** (1 / c)
    return stats.weibull_min.logpdf(x, c, scale=s).sum(), lambda u: np.exp(-(u / s) ** c)


def gam(x):
    a, _, s = stats.gamma.fit(x, floc=0)
    return stats.gamma.logpdf(x, a, scale=s).sum(), lambda u: stats.gamma.sf(u, a, scale=s)


SHAPE = {"Rayleigh": (ray, 1), "Weibull": (wei, 2), "gamma": (gam, 2)}


def common(xh, xq, kind):
    """Same shape parameter, two scales."""
    def nll(p):
        c, sh, sq = np.exp(p)
        d = (lambda x, s: stats.weibull_min.logpdf(x, c, scale=s)) if kind == "Weibull" else (lambda x, s: stats.gamma.logpdf(x, c, scale=s))
        return -(d(xh, sh).sum() + d(xq, sq).sum())
    r = optimize.minimize(nll, np.log([2, .9, .7]), method="Nelder-Mead", options=dict(maxiter=4000, xatol=1e-8, fatol=1e-8))
    c, sh, sq = np.exp(r.x)
    D = stats.weibull_min if kind == "Weibull" else stats.gamma
    return -r.fun, D.sf(LIM, c, scale=sh), D.sf(LIM, c, scale=sq)


def risk(ph, pq, nh=N_HALF, nq=N_QUART):
    return float(1 - (1 - ph) ** nh * (1 - pq) ** nq)


def models(xh, xq, nh=N_HALF, nq=N_QUART):
    x, out = np.concatenate([xh, xq]), {}
    for s, (f, k) in SHAPE.items():
        l, sf = f(x)
        out[s + " together"] = (l, k, risk(sf(LIM), sf(LIM), nh, nq))
        (lh, a), (lq, b) = f(xh), f(xq)
        out[s + " apart"] = (lh + lq, 2 * k, risk(a(LIM), b(LIM), nh, nq))
        if s != "Rayleigh":
            l, ph, pq = common(xh, xq, s)
            out[s + " one shape, two sizes"] = (l, k + 1, risk(ph, pq, nh, nq))
    return out


def arr(T, half):
    return np.array([t["val"] for t in T if t["half"] == half])


def fits(T):
    c1 = [t for t in T if t["hold"] == "c1"]
    v = np.array([t["val"] for t in c1])
    print("turns", len(T), "c1", len(c1), "tours", len({(t["set"], t["tour"]) for t in c1}), "above 1/1.5/2", [(v > u).sum() for u in (1, 1.5, 2)], "max", v.max().round(4), "half", sum(t["half"] for t in c1))
    print("stored value against own angle, largest difference", max(abs(np.linalg.norm(t["vec"]) - t["val"]) for t in T))
    print("mean half/quarter", arr(c1, True).mean().round(3), arr(c1, False).mean().round(3), "Mann-Whitney p", round(stats.mannwhitneyu(arr(c1, True), arr(c1, False)).pvalue, 3))
    M = models(arr(c1, True), arr(c1, False))
    n = len(c1)
    A = {k: 2 * p - 2 * l for k, (l, p, _) in M.items()}
    B = {k: p * np.log(n) - 2 * l for k, (l, p, _) in M.items()}
    wa, wb = ({k: np.exp(-(x - min(D.values())) / 2) for k, x in D.items()} for D in (A, B))
    for k in M:
        print(f"{k:32s} logL {M[k][0]:7.2f} k {M[k][1]} AIC {A[k]:6.1f} w {wa[k]/sum(wa.values()):.2f} BIC {B[k]:6.1f} w {wb[k]/sum(wb.values()):.2f} risk20 {M[k][2]:.3f}")
    for w, nme in ((wa, "AIC"), (wb, "BIC")):
        print("averaged with", nme, "weights", round(sum(w[k] * M[k][2] for k in M) / sum(w.values()), 3))
    for s in SHAPE:
        lr = 2 * (M[s + " apart"][0] - M[s + " together"][0])
        print("likelihood ratio apart/together", s, round(lr, 2), "p", round(stats.chi2.sf(lr, SHAPE[s][1]), 3))
    # prediction of a tour that was left out
    tours = sorted({(t["set"], t["tour"]) for t in c1})
    sc = {}
    for t0 in tours:
        tr, te = [t for t in c1 if (t["set"], t["tour"]) != t0], [t for t in c1 if (t["set"], t["tour"]) == t0]
        for s, (f, _) in SHAPE.items():
            for ap in (0, 1):
                for h in (True, False):
                    x = arr(te, h)
                    if len(x):
                        y = arr(tr, h) if ap else np.array([t["val"] for t in tr])
                        D = {"Rayleigh": lambda: stats.rayleigh.logpdf(x, scale=((y ** 2).mean() / 2) ** .5), "Weibull": lambda: stats.weibull_min.logpdf(x, *stats.weibull_min.fit(y, floc=0)),
                             "gamma": lambda: stats.gamma.logpdf(x, *stats.gamma.fit(y, floc=0))}[s]()
                        sc[s, ap] = sc.get((s, ap), 0) + D.sum()
    print("left-out tours, log score:", {f"{s} {'apart' if a else 'together'}": round(float(v), 2) for (s, a), v in sc.items()})
    # how well does each shape describe the top end: expected number above 1.5 and 1.75 in the 105 turns
    for s, (f, _) in SHAPE.items():
        (a, b) = (f(arr(c1, h))[1] for h in (True, False))
        nh, nq = arr(c1, True).size, arr(c1, False).size
        print("expected above 1.0/1.5/1.8/2.0", s, [round(float(nh * a(u) + nq * b(u)), 2) for u in (1, 1.5, 1.8, 2)], "chance of none above 2 in these 105:", round(1 - risk(a(LIM), b(LIM), nh, nq), 2))
    old, new = [t for t in c1 if t["set"] != "PR3"], [t for t in c1 if t["set"] == "PR3"]
    for k, m in models(arr(old, True), arr(old, False), arr(new, True).size, arr(new, False).size).items():
        print("from D10+PR2, chance of one above 2 in PR3:", k, round(m[2], 2))
    # tour effect
    r = np.array([t["val"] - (arr(c1, t["half"]).mean()) for t in c1])
    g = [r[[i for i, t in enumerate(c1) if (t["set"], t["tour"]) == u]] for u in tours]
    print("tour effect, F test p", round(stats.f_oneway(*g).pvalue, 3))


def boot(T):
    c1 = [t for t in T if t["hold"] == "c1"]
    tours = sorted({(t["set"], t["tour"]) for t in c1})
    G = [([t["val"] for t in c1 if (t["set"], t["tour"]) == u and t["half"]], [t["val"] for t in c1 if (t["set"], t["tour"]) == u and not t["half"]]) for u in tours]
    rng, R, pick = np.random.default_rng(20261224), {}, []
    for _ in range(1500):
        b = [G[i] for i in rng.integers(0, len(G), len(G))]
        xh, xq = (np.array([v for g in b for v in g[j]]) for j in (0, 1))
        x, M = np.concatenate([xh, xq]), {}
        for s in ("Rayleigh", "Weibull"):
            f, k = SHAPE[s]
            l, sf = f(x)
            (lh, a), (lq, c) = f(xh), f(xq)
            M[s + " together"], M[s + " apart"] = (2 * k - 2 * l, risk(sf(LIM), sf(LIM))), (4 * k - 2 * (lh + lq), risk(a(LIM), c(LIM)))
        for k, m in M.items():
            R.setdefault(k, []).append(m[1])
        best = min(M, key=lambda k: M[k][0])
        pick.append(best)
        R.setdefault("whichever has the best AIC in this draw", []).append(M[best][1])
    for k, v in R.items():
        print(f"{k:42s} 2.5/50/97.5 %: {np.percentile(v, [2.5, 50, 97.5]).round(2)}")
    print("best AIC in how many draws:", {k: round(pick.count(k) / len(pick), 2) for k in set(pick)})
    # Rayleigh and Weibull with vague priors, per size: chance averaged over what the data leave open
    c1h, c1q = arr(c1, True), arr(c1, False)
    s = 1 / rng.gamma(len(c1h), 1 / (c1h ** 2 / 2).sum(), 40000), 1 / rng.gamma(len(c1q), 1 / (c1q ** 2 / 2).sum(), 40000)
    p = 1 - (1 - np.exp(-2 / s[0])) ** N_HALF * (1 - np.exp(-2 / s[1])) ** N_QUART
    print("Rayleigh apart, posterior: mean, 95 %", p.mean().round(2), np.percentile(p, [2.5, 97.5]).round(2))
    gr = np.array(np.meshgrid(np.linspace(1, 5, 161), np.linspace(.4, 1.6, 241), indexing="ij")).reshape(2, -1)
    S = []
    for x in (c1h, c1q):
        L = sum(stats.weibull_min.logpdf(v, gr[0], scale=gr[1]) for v in x) - np.log(gr[1])
        w = np.exp(L - L.max())
        i = rng.choice(gr.shape[1], 40000, p=w / w.sum())
        S.append(np.exp(-(2 / gr[1][i]) ** gr[0][i]))
    p = 1 - (1 - S[0]) ** N_HALF * (1 - S[1]) ** N_QUART
    print("Weibull apart, posterior: mean, 95 %", p.mean().round(2), np.percentile(p, [2.5, 97.5]).round(2), "share below 25 % / above 75 %", (p < .25).mean().round(2), (p > .75).mean().round(2))


# --- mechanism ------------------------------------------------------------------------------------------------------------------------------
def design(S, ax, rule):
    return np.array([[*([t["forced"][ax]] if "t" in rule else []), *([-t["crook"][ax]] if "c" in rule else []), *(t["unit"][:, ax] if "k" in rule else [])] for t in S])


def fitax(tr, rule):
    return [np.linalg.lstsq(design(tr, ax, rule), np.array([t["vec"][ax] for t in tr]), rcond=None)[0] for ax in (0, 1)]


def score(te, B, rule):
    O = np.array([t["vec"][:2] for t in te])
    P = np.array([design(te, ax, rule) @ B[ax] for ax in (0, 1)]).T
    sse = ((O - P) ** 2).sum()
    return 1 - sse / (O ** 2).sum(), 1 - sse / ((O - O.mean(0)) ** 2).sum(), 1 - sse / (np.array([t["val"] for t in te]) ** 2).sum(), np.corrcoef(np.linalg.norm(P, axis=1), [t["val"] for t in te])[0, 1] ** 2


def mech(T):
    rng = np.random.default_rng(1)
    for name, S in (("all turns", T), ("c1 only", [t for t in T if t["hold"] == "c1"])):
        old, new = [t for t in S if t["set"] != "PR3"], [t for t in S if t["set"] == "PR3"]
        print(name, len(old), len(new))
        for rule in ("t", "c", "tc", "tk", "tck"):
            a = score(new, fitax(old, rule), rule)
            tours = sorted({(t["set"], t["tour"]) for t in old})
            cv, tot = 0, 0
            for u in tours:
                tr, te = [t for t in old if (t["set"], t["tour"]) != u], [t for t in old if (t["set"], t["tour"]) == u]
                o = (np.array([t["vec"][:2] for t in te]) ** 2).sum()
                cv, tot = cv + (1 - score(te, fitax(tr, rule), rule)[0]) * o, tot + o
            bs = []
            nt = sorted({t["tour"] for t in new})
            for _ in range(400):
                te = [t for u in rng.choice(nt, len(nt)) for t in new if t["tour"] == u]
                bs.append(score(te, fitax(old, rule), rule)[0])
            print(f"  rule {rule:4s} left-out tours inside D10+PR2 {1-cv/tot:5.2f} | PR3: raw {a[0]:5.2f} [{np.percentile(bs,2.5):.2f},{np.percentile(bs,97.5):.2f}] centred {a[1]:5.2f}, of the whole rotation {a[2]:5.2f}, size only r^2 {a[3]:5.2f}")
    c1 = [t for t in T if t["hold"] == "c1"]
    cr, v = np.array([np.linalg.norm(t["crook"]) for t in c1]), np.array([t["val"] for t in c1])
    print("size against crookedness, c1: r", np.corrcoef(cr, v)[0, 1].round(2), "Spearman", np.round(stats.spearmanr(cr, v), 4))
    lm = [t for t in c1 if t["k"] >= 1]
    print("  only after a handoff: r", np.corrcoef([np.linalg.norm(t["crook"]) for t in lm], [t["val"] for t in lm])[0, 1].round(2), len(lm))
    for lo, hi in ((0, .4), (.4, .7), (.7, 1), (1, 9)):
        i = (cr >= lo) & (cr < hi)
        print(f"  crooked {lo}-{hi}: n {i.sum()} mean {v[i].mean():.2f} above 1.0 {(v[i] > 1).sum()} max {v[i].max():.2f}")
    b = np.polyfit(cr, v, 1)
    print("  line: turn at zero crookedness", b[1].round(2), "slope", b[0].round(2), "| spread left", (v - np.polyval(b, cr)).std(ddof=2).round(2), "of", v.std(ddof=1).round(2))
    # does the turn move the cube towards straight?
    al = np.array([t["vec"] @ -t["crook"] / max(np.linalg.norm(t["crook"]), 1e-9) for t in c1])
    print("  part of the turn towards straight, share of squares", (al ** 2).sum() / (v ** 2).sum(), "mean", al.mean().round(2), "after/before crookedness", (np.mean([np.linalg.norm(t["crook"] + t["vec"]) for t in c1])).round(2), cr.mean().round(2))
    for t in sorted(c1, key=lambda t: -t["val"])[:10]:
        a = t["vec"] @ -t["crook"] / np.linalg.norm(t["crook"])
        print("  top", t["set"], t["tour"], t["tag"], "half" if t["half"] else "quarter", "val %.2f crook %.2f forced %.2f | towards straight %.2f rest %.2f" % (t["val"], np.linalg.norm(t["crook"]), np.linalg.norm(t["forced"]), a, (t["val"] ** 2 - a * a) ** .5))


# --- one half turn against two quarter turns ------------------------------------------------------------------------------------------------
def split(T):
    c1 = [t for t in T if t["hold"] == "c1"]
    print("small-angle rule, compliance k: size of [one half turn; first quarter; second quarter; both quarters together], per degree of tilt")
    for k in (.3, .4, .5, .67, 1.0):
        i = 1j
        v1 = k * (i - 1)
        v2 = k * (i - 1) * (1 + v1)
        print("  k", k, np.round([2 * k, abs(v1), abs(v2), abs(v1 + v2), abs(v1 + v2) / (2 * k)], 2))
    q = np.array([t["vec"] for t in c1 if not t["half"]])
    h = arr(c1, True)
    rng = np.random.default_rng(2)
    a, b = q[rng.integers(0, len(q), 40000)], q[rng.integers(0, len(q), 40000)]
    s = {"directions unrelated (as drawn, own frames)": np.linalg.norm(a + b, axis=1)}
    na, nb = np.linalg.norm(a, axis=1), np.linalg.norm(b, axis=1)
    for d in (0, 45, 90):
        s[f"second quarter at {d} degrees to the first"] = np.sqrt(na ** 2 + nb ** 2 + 2 * na * nb * np.cos(np.radians(d)))
    print("half turns seen: mean %.2f, above 1.5 %.3f" % (h.mean(), (h > 1.5).mean()))
    for k, x in s.items():
        print(f"  both quarters, {k}: mean {x.mean():.2f} above 1.5 {(x > 1.5).mean():.3f} above 2.0 {(x > 2).mean():.4f}; 32 of them: {1 - (1 - (x > 2).mean()) ** 32:.2f}")
    for nme in ("Rayleigh", "Weibull"):
        (_, sh), (_, sq) = SHAPE[nme][0](h), SHAPE[nme][0](arr(c1, False))
        print(nme, "judged apart", round(risk(0, sq(LIM), 0, N_QUART + 2 * N_HALF), 3), "| quarter turns only", round(risk(0, sq(LIM), 0, N_QUART), 3), "| half turns only", round(risk(sh(LIM), 0, N_HALF, 0), 3))
        z = SHAPE[nme][0](s["second quarter at 90 degrees to the first"])[1](LIM)
        print("   whole half turn judged too, sizes as for unrelated halves at right angles:", round(risk(z, sq(LIM)), 3))


# --- both risks -----------------------------------------------------------------------------------------------------------------------------
def crook_of(pe, phase):
    a = Ro.from_matrix(np.array(pe[phase]["A"]["R"]))
    return min((a * g.inv() for g in Ro.create_group("O")), key=lambda x: x.magnitude()).as_rotvec(degrees=True)


def joint(root):
    """Release load (first window of the record's own A7d log) against the turn before it and the crookedness after the carry; c1 tours."""
    rows, tours = [], []
    for name, pat in SETS.items():
        for f in sorted(glob.glob(os.path.join(root, pat))):
            r = json.load(open(f))
            if r.get("hold") != "c1":
                continue
            pe, ops = r["phase_end_core_pose"], [o if isinstance(o, str) else o.get("op", "") for o in r["ops"]]
            log, k, turns, last = {a["k"]: a for a in r["A7d_log"]}, 0, list(r["turn_logs"].values()), None
            it, mine = 0, []
            for i, o in enumerate(ops):
                if o.startswith("turn"):
                    last = turns[it]["move"]["core_rot_deg"] if it < len(turns) and "move" in turns[it] else None
                    it += 1
                if o in ("a_receive", "b_receive"):
                    k += 1
                if o == "b_receive" and k in log and f"H1_{k}" in pe:
                    e = log[k]
                    first = (e.get("windows") or [{}])[0].get("mean_N") if isinstance(e.get("windows"), list) else e.get("mean_N")
                    first = e["mean_N"] if first is None else first
                    c = crook_of(pe, f"H1_{k}")
                    prev_turn = last if i > 1 and ops[i - 1] == "carry" and ops[i - 2].startswith("turn") else None
                    row = dict(tour=(name, r["trial_id"]), k=k, load=first, crook=np.linalg.norm(c), carry=ops[i - 1] == "carry", prev=prev_turn, keys=sorted(e))
                    rows.append(row), mine.append(row)
            v = [t["move"]["core_rot_deg"] for t in turns if "move" in t]
            tours.append((name, r["trial_id"], max(v), np.mean(v), min(m["load"] for m in mine), max(m["crook"] for m in mine)))
    print("log fields", rows[0]["keys"], "| most fields", max((x["keys"] for x in rows), key=len))
    for t in tours:
        print(*t[:2], "largest turn %.2f mean %.2f | lowest first load %.3f largest crookedness at a release %.2f" % t[2:])
    M = np.array([t[2:] for t in tours], float)
    print("tour level, Spearman largest turn / lowest load", np.round(stats.spearmanr(M[:, 0], M[:, 2]), 2), "| mean turn / lowest load", np.round(stats.spearmanr(M[:, 1], M[:, 2]), 2))
    C = [x for x in rows if x["carry"]]
    print("releases after a carry", len(C), "of", len(rows), "| load against crookedness, Spearman", np.round(stats.spearmanr([x["crook"] for x in C], [x["load"] for x in C]), 4))
    D = [x for x in C if x["prev"] is not None]
    print("turn, carry, release:", len(D), "| turn size against load", np.round(stats.spearmanr([x["prev"] for x in D], [x["load"] for x in D]), 4), "| turn size against crookedness at the release", np.round(stats.spearmanr([x["prev"] for x in D], [x["crook"] for x in D]), 4))
    for x in sorted(C, key=lambda x: x["load"])[:10]:
        print("  low", *x["tour"], "k", x["k"], "load %.3f crook %.2f turn before %s" % (x["load"], x["crook"], None if x["prev"] is None else round(x["prev"], 2)))
    for c in (.38, .58):
        print("core rotation", c, "drop check .23: independent", round(1 - (1 - c) * .77, 2), "strongest link", max(c, .23), "strongest avoidance", round(c + .23, 2))


def press(T):
    """What is left if the cube lay straight before every turn, read in two ways; and whether crookedness is a cause."""
    c1 = [t for t in T if t["hold"] == "c1"]
    for t in c1:
        a = t["vec"] @ -t["crook"] / np.linalg.norm(t["crook"])
        t["rest"] = (t["val"] ** 2 - a * a) ** .5
    B = [np.linalg.lstsq(design(c1, ax, "tck"), np.array([t["vec"][ax] for t in c1]), rcond=None)[0] for ax in (0, 1)]
    for t in c1:
        # straight cube: crooked term gone, and the layer axis is A's approach axis, so only the arms' part of the tilt is left
        d = np.array([design([t], ax, "c")[0, 0] * B[ax][1] for ax in (0, 1)])
        z = np.array([0, 0, 1.0])
        t["model"] = np.linalg.norm(t["vec"] - np.array([*d, 0]))
    for k in ("val", "rest", "model"):
        h, q = (np.array([t[k] for t in c1 if t["half"] == x]) for x in (True, False))
        print(k, "mean half %.2f quarter %.2f max %.2f" % (h.mean(), q.mean(), max(h.max(), q.max())), {s: round(risk(SHAPE[s][0](h)[1](LIM), SHAPE[s][0](q)[1](LIM)), 2) for s in ("Rayleigh", "Weibull")})
    y = [t for t in c1 if t["half"] and t["val"] > 1.3]
    print("half turns above 1.3, part not towards straight:", [(t["tour"], t["tag"], round(t["val"], 2), round(t["rest"], 2)) for t in y])
    # crookedness before and after the turn: does the turn choose a new position?
    b, a = np.array([t["crook"][:2] for t in c1]), np.array([(t["crook"] + t["vec"])[:2] for t in c1])
    for ax in (0, 1):
        print("axis", "xy"[ax], "crookedness after against before: r", np.corrcoef(b[:, ax], a[:, ax])[0, 1].round(2), "slope", np.polyfit(b[:, ax], a[:, ax], 1)[0].round(2), "spread before/after", b[:, ax].std().round(2), a[:, ax].std().round(2))
    # third reading: position after the turn = slope x position before + something new; a straight cube leaves only the new part
    now = sum((((a - b)[:, ax]) ** 2).mean() for ax in (0, 1))
    left = sum(((a[:, ax] - np.polyfit(b[:, ax], a[:, ax], 1)[0] * b[:, ax]) ** 2).mean() for ax in (0, 1))
    f = (left / now) ** .5
    print("position drawn anew: size of a turn from straight, times", f.round(2), {s: round(risk(*[SHAPE[s][0](np.array([t["val"] for t in c1 if t["half"] == x]) * f)[1](LIM) for x in (True, False)]), 2) for s in ("Rayleigh", "Weibull")})
    v, cr = np.array([t["val"] for t in c1]), np.array([np.linalg.norm(t["crook"]) for t in c1])
    X = np.array([[1, t["half"], t["n"], t["after_carry"], t["k"] > 0] for t in c1], float)
    res = lambda y: y - X @ np.linalg.lstsq(X, y, rcond=None)[0]  # noqa: E731
    r0 = np.corrcoef(res(v), res(cr))[0, 1]
    rng, g = np.random.default_rng(3), np.array([t["half"] for t in c1])
    cnt = 0
    for _ in range(5000):
        p = np.arange(len(v))
        for x in (True, False):
            i = np.where(g == x)[0]
            p[i] = rng.permutation(i)
        cnt += np.corrcoef(res(v), res(cr[p]))[0, 1] >= r0
    print("size/crookedness with half turn, turn number, carry, handoff held fixed: r", r0.round(2), "p", (cnt + 1) / 5001)
    n, x = len(c1), int((v > 1.5).sum())
    lo, hi = stats.beta.ppf(.025, x, n - x + 1), stats.beta.ppf(.975, x + 1, n - x)
    p = stats.beta.rvs(x + .5, n - x + .5, size=200000, random_state=4)
    print("72 turns without one above 1.5 by luck: at", round(x / n, 3), round((1 - x / n) ** 72, 2), "| rate", round(lo, 3), "to", round(hi, 3), "->", round((1 - hi) ** 72, 3), "to", round((1 - lo) ** 72, 2), "| averaged", round(((1 - p) ** 72).mean(), 2), "| quarter turns only", round((1 - (arr(c1, False) > 1.5).mean()) ** 72, 2))
    q = arr(c1, False)
    for k in (.3, .45, .67, 1.0):
        f = abs(2 + k * (1j - 1))
        print(f"both halves together by the tilt rule, k {k}: {f:.2f} times the first quarter; 32 half turns above 2.0:", {s: round(1 - (1 - SHAPE[s][0](q)[1](LIM / f)) ** 32, 2) for s in ("Rayleigh", "Weibull")}, "above 1.5 per half turn", round(SHAPE["Rayleigh"][0](q)[1](1.5 / f), 2))


def seeds(root):
    """Every c1 development tour with turns; repeats of one plan with other seeds. Turns that carry a fault are marked."""
    seen, plan = {}, {}
    for f in sorted(glob.glob(os.path.join(root, "experiments/D26_handoff_pilot/turn_*/tour_*_c1.json")) + glob.glob(os.path.join(root, "experiments/D28_g4_planner/seq_dev/*/tour_*_c1*.json"))):
        r = json.load(open(f))
        fl = r.get("fault") or {}
        nt, ops = 0, [o if isinstance(o, str) else o.get("op", "") for o in (r.get("ops") or [])]
        iturn = [i for i, o in enumerate(ops) if o.startswith("turn")]
        L = []
        for n, (tag, t) in enumerate(r["turn_logs"].items()):
            if "core_rot_deg" not in (t.get("move") or {}):
                continue
            i = iturn[n] if n < len(iturn) else None
            L.append((tag, t.get("face") or t["move"]["move"], round(t["move"]["core_rot_deg"], 3), "FAULT " + str(t["fault"]) if t.get("fault") else ("after a fault" if fl and i is not None and i > fl["op"] else "")))
        if len(L) > len(seen.get(r["seed"], [])) or r["seed"] not in seen:
            seen[r["seed"]], plan[r["seed"]] = L, os.path.basename(str(r.get("plan")))
    for s in seen:
        print(s, plan[s], seen[s])
    half = [x for L in seen.values() for x in L if "2" in x[1] and not x[3].startswith("FAULT")]
    print("half turns in development, no fault:", half)


if __name__ == "__main__":
    np.set_printoptions(suppress=True)
    part = sys.argv[2]
    globals()[part](sys.argv[1] if part in ("joint", "seeds") else load(sys.argv[1]))
