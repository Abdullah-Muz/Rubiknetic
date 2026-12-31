"""Independent recomputation for REVIEW_DRAFT_v2_INDEPENDENT.md (UNSCORED; arithmetic only; no simulation).

Imports nothing from D49, E9 or rubiknetic. Inputs, all committed:
  --pr2 DIR    the ten PR2 records  (main: experiments/E9_scored_g4/pilot_r2/run/results/PR2/s*.json)
  --d10 DIR    the six D10 records  (experiments/E9_scored_g4/pilot_d10/run/results/D10/s*.json)
  --study F    results/cost_aware_solve_study_2026-12-20.json (planner op counts, development draws)
Everything about a solve is INFERENCE; independent operations with one rate is an ASSUMPTION.
"""
import argparse, glob, json, math, os, sys
sys.modules["mujoco"] = None
from scipy import integrate, stats as st
from scipy.special import betaln

ap = argparse.ArgumentParser()
for a in ("--pr2", "--d10", "--study"):
    ap.add_argument(a, required=True)
A = ap.parse_args()
load = lambda d: [json.load(open(f)) for f in sorted(glob.glob(os.path.join(d, "s*.json")))]
PR2, D10 = load(A.pr2), load(A.d10)

# ---- 1. exposure and failing operations, own thresholds (G4 5.2 / 5.3 / safe stop; not the project's code)
def turn_bad(m):
    return (abs(m["turn_error_deg"]) > 2 or m["nontarget_drift_deg"] > 1 or m["pen_cubie_mm"] > .5
            or m["core_rot_deg"] > 2 or m["core_slip_mm"] > 1 or m["rollback_rot_deg"] > 1
            or m["observed_move"] != m["move"] or m["jam_stop"] is not None or not m["ok_causal"])
def phase_bad(p):
    return bool(p["unsupported_steps"] or p["pen_cubie"] > .5
                or any(p[k] for k in ("robot_cube_nonpad", "arm_arm", "robot_table", "robot_stand", "robot_block")))
def tour(r):
    n = 1 + r["ops_completed"] + (1 if r["safe_stop"] else 0)                      # + 1 = t0
    bad_t = sum(turn_bad(v["move"]) for v in r["turn_logs"].values())
    bad_p = [k for k, p in r["phases"].items() if phase_bad(p) and k not in ("SAFE_STOP", "HOLD_end")]
    return n, bad_t, len(bad_p), int(bool(r["safe_stop"]))
print("== 1 counts (n ops incl t0, failing turns, phases with a contact/support/penetration breach, safe stops, retries)")
tot = {}
for lab, rs in (("D10", D10), ("PR2", PR2)):
    for r in rs:
        n, t, p, s = tour(r)
        for key in ((lab, r["hold"]), (lab, "all")):
            x = tot.setdefault(key, [0] * 6)
            for i, v in enumerate((n, t, p, s, r["retries"], len(r["turn_logs"]))):
                x[i] += v
for k, v in sorted(tot.items()):
    print(k, dict(zip(("ops", "bad_turns", "bad_phases", "safe_stops", "retries", "turns"), v)))

# ---- 2. rates and per-solve success
S = json.load(open(A.study))["stages"]
OPS = {k: [x["first"]["ops_incl_t0"] for x in S[k]["records"]] for k in ("L10", "uniform")}
cp = lambda k, n: (0. if k == 0 else st.beta.ppf(.025, k, n - k + 1), st.beta.ppf(.975, k + 1, n - k))
up = lambda k, n: st.beta.ppf(.95, k + 1, n - k)
suc = lambda p, ops: sum((1 - p) ** m for m in ops) / len(ops)
mom = lambda a, b, m: math.exp(betaln(a, b + m) - betaln(a, b))
def ex(f, a, b):
    g = lambda t: 2 * f(t * t) * math.exp((2 * a - 1) * math.log(t) + (b - 1) * math.log1p(-t * t) - betaln(a, b))
    return integrate.quad(g, 1e-12, min(1, 1.5 * math.sqrt(st.beta.ppf(1 - 1e-14, a, b))), limit=400)[0]
print("\n== 2 rates; per-solve success S (L10 mean %.1f ops, uniform mean %.1f ops)" % tuple(sum(o) / len(o) for o in OPS.values()))
c1n = tot[("PR2", "c1")][0]
for lab, k, n in (("PR2 all", 4, tot[("PR2", "all")][0]), ("PR2 straddle", 4, tot[("PR2", "straddle")][0]), ("PR2 c1", 0, c1n),
                  ("D10 all", 6, tot[("D10", "all")][0])):
    lo, hi = cp(k, n)
    print(f"{lab}: {k}/{n} = {100*k/n:.2f}% CP95 [{100*lo:.2f},{100*hi:.2f}] one-sided95 {100*up(k,n):.2f}%",
          {s: f"S point {100*suc(k/n,o):.1f} CP [{100*suc(hi,o):.1f},{100*suc(lo,o):.1f}] one-sided {100*suc(up(k,n),o):.1f}" for s, o in OPS.items()})

# ---- 3. conditional exposure when G6 can really start, and the unconditional chain
T = c1n / 5
print(f"\n== 3 zero-failure exposure when G6 may start; mean c1 tour {T:.1f} ops; scored G4 = 20 clean c1 tours")
for lab, n in (("now PR2 c1", c1n), ("PR3 pass alone", 10 * T), ("PR3 + scored G4 pass (sign-off)", 30 * T)):
    print(f"{lab}: 0/{n:.0f}, one-sided95 {100*up(0,n):.3f}%", {s: f"S >= {100*suc(up(0,n),o):.1f}" for s, o in OPS.items()},
          {pr: {s: f"mean {100*sum(mom(a, a2+n, m) for m in o)/len(o):.0f}" for s, o in OPS.items()} for pr, a, a2 in (("unif", 1, 1), ("jeff", .5, .5))})
for pr, a, b0 in (("uniform", 1, 1), ("jeffreys", .5, .5)):
    b = b0 + c1n
    q = lambda p, t: (1 - p) ** (t * T)
    p3 = ex(lambda p: q(p, 10), a, b); p30 = ex(lambda p: q(p, 30), a, b)
    r = {}
    for NR in (10, 30, 100):
        f = lambda p: q(p, 30) * (1 - (1 - suc(p, OPS["L10"])) ** 10) * (1 - (1 - suc(p, OPS["uniform"])) ** NR)
        r[NR] = ex(f, a, b)
    f14 = ex(lambda p: q(p, 30) * suc(p, OPS["uniform"]) ** 14, a, b)
    print(f"{pr}: P(PR3 10/10) {p3:.3f}; P(PR3 and 20 clean scored) {p30:.3f}; P(all that and >=1 stage-S and >=1 of NR stage-R)",
          {k: round(v, 3) for k, v in r.items()}, f"; ditto with 14/14 stage R {f14:.3f}; given sign-off, >=1 of 30:", round(r[30] / p30, 3))

# ---- 4. which rate / length makes the plan pointless (30 and 100 stage-R solves)
print("\n== 4 chance of >= 1 pass and expected passes at a given rate, uniform states")
for p in (.0025, .0050, up(0, c1n), 4 / 265, .0382, 6 / 116, .08):
    s, sl = suc(p, OPS["uniform"]), suc(p, OPS["L10"])
    print(f"p {100*p:.2f}%: S10 {100*sl:.1f} S_R {100*s:.2f}; E passes 30: {30*s:.1f}; P>=1 of 3 at L10 {1-(1-sl)**3:.2f}, of 10 at L10 {1-(1-sl)**10:.2f}, of 30 R {1-(1-s)**30:.2f}, of 100 R {1-(1-s)**100:.2f}")
for p in (up(0, c1n), 4 / 265, 6 / 116):
    print(f"p {100*p:.2f}%: ops at which S = 50/10/5 %:", [round(math.log(x) / math.log(1 - p)) for x in (.5, .1, .05)],
          "; ops at which P(>=1 of 30) = 50 %:", round(math.log(1 - .5 ** (1 / 30)) / math.log(1 - p)))

# ---- 5. how close clean c1 turns come to the 2.0 deg core-rotation limit
print("\n== 5 core rotation per turn, deg (limit 2.0)")
for lab, rs in (("PR2 c1", [r for r in PR2 if r["hold"] == "c1"]), ("D10 c1", [r for r in D10 if r["hold"] == "c1"]), ("PR2 straddle", [r for r in PR2 if r["hold"] != "c1"])):
    x = sorted(v["move"]["core_rot_deg"] for r in rs for v in r["turn_logs"].values())
    m = sum(x) / len(x); sd = (sum((v - m) ** 2 for v in x) / (len(x) - 1)) ** .5
    al = (m / sd) ** 2; pg = st.gamma.sf(2, al, scale=m / al); pn = st.norm.sf((2 - m) / sd)
    print(f"{lab}: n {len(x)} mean {m:.2f} sd {sd:.2f} max {x[-1]:.2f}; tail > 2: normal {100*pn:.2f}% gamma {100*pg:.2f}%; exact one-sided95 {100*up(sum(v>2 for v in x),len(x)):.1f}%;"
          f" 20 turns all inside: normal {100*(1-pn)**20:.0f}% gamma {100*(1-pg)**20:.0f}%; 10 turns gamma {100*(1-pg)**10:.0f}%")

# ---- 6. wall time
print("\n== 6 wall time")
pred = {"b_receive": 15.05, "a_receive": 25.36, "carry": 9.04, "turn": 28.0}
simt = wallt = 0; ratio = []
for r in D10 + PR2:
    if r["safe_stop"] is None:
        ratio.append(r["sim_time_s"] / (7.4 + sum(pred[o.split(":")[0]] for o in r["ops"])))
for r in PR2:
    simt += r["sim_time_s"]; wallt += r["wall_s"]
rt = [r["sim_time_s"] / r["wall_s"] for r in PR2]
print(f"budget model: recorded / predicted simulated s over {len(ratio)} complete tours: {min(ratio):.3f}..{max(ratio):.3f}; PR2 {wallt/3600:.1f} h for {simt:.0f} s, RTF pooled {simt/wallt:.4f}, range {min(rt):.4f}-{max(rt):.4f}")
sim = {k: sum(7.4 + 15.05 * x["first"]["a_to_b"] + 25.36 * x["first"]["b_to_a"] + 9.04 * x["first"]["reorients"] + 28 * x["first"]["length"] for x in S[k]["records"]) / len(S[k]["records"]) for k in OPS}
Q = .0837
RT = {"quiet .0837": Q, "PR2 pooled": simt / wallt, "draft busy .057": .057, "x1.3": Q / 1.3, "x1.9": Q / 1.9}
h = {n: {k: sim[k] / v / 3600 for k in sim} for n, v in RT.items()}
cpu = {k: [sum(OPS[k]) / len(OPS[k]) * c / 3600 for c in (24.2, 32.2)] for k in OPS}
print("simulated s per solve", {k: round(v) for k, v in sim.items()}, "; compile CPU-h per plan", {k: [round(x, 2) for x in v] for k, v in cpu.items()})
for n, x in h.items():
    s, u = x["L10"], x["uniform"]
    print(f"{n:16s} solve S {s:.1f} h, R {u:.1f} h | S2 (12 of 50 ops) {s*12/50:.1f} | S1 part 2 (3+1) {4*s:.0f} | S3b (1 R) {u:.0f} | block P 3-5 S {3*s:.0f}-{5*s:.0f}, R {3*u:.0f}-{5*u:.0f} | stage S 10-20 +1 {11*s:.0f}-{21*s:.0f} | stage R 30+1 {31*u:.0f} h = {31*u/24:.1f} d | R 100+1 {101*u/24:.1f} d"
          f" | total S1p2+S2+S3b+P(3 S)+S(10+1)+R(30+1) = {(4*s+s*12/50+u+3*s+11*s+31*u)/24:.1f} d")
print("compile CPU-h: " + "; ".join(f"{lab} {a*cpu[k][0]:.1f}-{b*cpu[k][1]:.1f}" for lab, a, b, k in (("10 S0", 10, 10, "L10"), ("stage S 10-20", 10, 20, "L10"), ("stage R 30", 30, 30, "uniform"), ("stage R 100", 100, 100, "uniform"))))
for N in (30,):
    cap = N * h["draft busy .057"]["uniform"]
    done = 0
    while done * h["x1.9"]["uniform"] + h["draft busy .057"]["uniform"] <= cap and done < N: done += 1
    print(f"cap sized for {N} stage-R solves at the busy estimate ({cap:.0f} h), host at x1.9: {done} start, {N-done} never start and count as failures (G-27)")

# ---- 7. stop lines
print("\n== 7 stop lines: S1-3 (above 4.53 %, i.e. >= 7 failures at 150 ops), G-29 (0 of 10 stage S), 0 of the first 10 stage R")
for p in (4 / 265, up(0, c1n), .0382, .0453, 6 / 116):
    s, sl = suc(p, OPS["uniform"]), suc(p, OPS["L10"])
    print(f"p {100*p:.2f}%: S1-3 stops {st.binom.sf(6, 150, p):.2f}; G-29 stops {(1-sl)**10:.2f}; 0 of first 10 R {(1-s)**10:.2f}; E passes in 30 R {30*s:.1f}")
for n in (30, 100):
    print(f"N {n}: exact 95 % half-width at k = N/2: {100*(st.beta.ppf(.975, n//2+1, n-n//2)-.5):.0f} points")
