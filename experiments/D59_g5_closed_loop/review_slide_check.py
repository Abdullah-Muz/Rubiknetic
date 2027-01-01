"""Review of D59 revision 8: slide per kind of carry, own code (2026-12-24; DEVELOPMENT; UNSCORED). Reads the records of D10, PR2 and PR3, writes nothing. No simulator."""
import json
from pathlib import Path
import numpy as np
E = Path("/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4"); DIRS = {"D10": E / "pilot_d10/run/results/D10", "PR2": E / "pilot_r2/run/results/PR2", "PR3": E / "pilot_r3/run/results/PR3"}
START = np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]], float)
def ax(v): i = int(np.argmax(abs(v))); return ("+" if v[i] > 0 else "-") + "xyz"[i]
def rv(R): s = np.array([R[2,1]-R[1,2], R[0,2]-R[2,0], R[1,0]-R[0,1]]) / 2; n = np.linalg.norm(s); return np.degrees(np.arctan2(n, (np.trace(R)-1)/2)) * s / max(n, 1e-12)
rows, grasps = [], []
for part, d in DIRS.items():
    for f in sorted(d.glob("s*.json")):
        r = json.loads(f.read_bytes()); pose = r["phase_end_core_pose"]; steps = json.loads(Path(r["plan"]).read_bytes())["steps"]; hold, tid = r["hold"], r["trial_id"]; del r
        names = list(pose); Rc, n = START, 0; path = []
        for i, s in enumerate(steps):
            if s["kind"] == "handoff": path = []
            if s["kind"] != "reorient": continue
            n += 1; tag = "" if n == 1 else f"#{n}"; a, b = f"C1_park{tag}", f"C2_carry{tag}"
            if a not in pose or b not in pose: break
            qa, qb = pose[a]["A"], pose[b]["A"]; Ra, Rb, ta, tb = np.array(qa["R"]), np.array(qb["R"]), np.array(qa["p_mm"]), np.array(qb["p_mm"])
            Ga = Rc @ Ra.T; Rc = np.array(s["R_after"], float); Gb = Rc @ Rb.T
            if np.linalg.norm(tb) > 500: print("lost", tid, b); break
            kind = f"{ax(Ga[:,2])}{ax(Ga[:,1])}>{ax(Gb[:,2])}{ax(Gb[:,1])}"; rows.append(dict(part=part, tid=tid, hold=hold, kind=kind, d=tb-ta, w=rv(Rb@Ra.T), T=Gb.T@Ga, n=n)); path.append(rows[-1])
            if len(path) == 2: grasps.append((tid, np.linalg.norm(path[0]["d"] + path[1]["d"]), path[0]["kind"], path[1]["kind"]))
D = np.array([r["d"] for r in rows]); L = np.linalg.norm(D, axis=1); print("carries", len(rows), "slide", L.min().round(2), L.max().round(2), "outward", int((D[:,2] > 0).sum()))
print("two carries in one grasp:", len(grasps), "total mm", sorted(round(float(g[1]), 2) for g in grasps))
kinds = sorted({r["kind"] for r in rows})
for k in kinds:
    for p in DIRS:
        a = np.array([r["d"] for r in rows if r["kind"] == k and r["part"] == p])
        if len(a): print(f"{k} {p} n {len(a):2d} mean {a.mean(0).round(2).tolist()} min {a.min(0).round(2).tolist()} max {a.max(0).round(2).tolist()}")
def fit(rs): return {k: (np.mean([r["d"] for r in rs if r["kind"] == k], 0), np.mean([r["w"] for r in rs if r["kind"] == k], 0)) for k in kinds if sum(r["kind"] == k for r in rs) >= 5}
t = fit([r for r in rows if r["part"] != "PR3"]); te = [r for r in rows if r["part"] == "PR3"]
off = [np.linalg.norm(r["d"] - t[r["kind"]][0]) for r in te if r["kind"] in t]; print("PR3 against D10+PR2:", len(off), "of", len(te), np.percentile(off, [50, 95, 100]).round(2), "deg", round(max(np.linalg.norm(r["w"] - t[r["kind"]][1]) for r in te if r["kind"] in t), 2))
t1 = {k: np.mean([r["d"] for r in rows if r["part"] != "PR3" and r["kind"][:2] + r["kind"][5:7] == k], 0) for k in {r["kind"][:2] + r["kind"][5:7] for r in te}}
print("the same without the roll:", round(max(np.linalg.norm(r["d"] - t1[r["kind"][:2] + r["kind"][5:7]]) for r in te), 2)); one = np.mean([r["d"] for r in rows if r["part"] != "PR3"], 0); print("one mean for all:", round(max(np.linalg.norm(r["d"] - one) for r in te), 2))
sd = np.array(json.loads(Path("/mnt/c/dev/Rubiknetic_wt_d59_review2/experiments/D47_g5_perception/results_step18_slip.json").read_text())["noise"]["sd_mm"]); rng = np.random.default_rng(4242); N = 400
def meas(r, e, extra, tab, tw=1): return r["d"] - tab[r["kind"]][0] + extra + (r["T"] @ np.eye(3) - np.eye(3)) @ e * 1.0 + rng.normal(size=3) * sd * np.sqrt(2) * tw
good = [r for r in te if r["kind"] in t]
for Emm in (0, .1, .35):
    fa = [np.linalg.norm(meas(r, Emm * (u := rng.normal(size=3)) / np.linalg.norm(u), 0, t)) > 1.5 for r in good for _ in range(N)]
    line = [f"E {Emm} false per carry {np.mean(fa):.5f}"]
    for s in (1.8, 2.0, 2.2, 2.5, 3.0):
        g = [[np.linalg.norm(meas(r, Emm * (u := rng.normal(size=3)) / np.linalg.norm(u), s * v, t)) > 1.5 for r in good for _ in range(40)] for v in np.vstack([np.eye(3), -np.eye(3)])]
        w = 9.0
        for r in good:
            M = r["T"] - np.eye(3); q = np.linalg.svd(M)[0][:, 0]; big = np.linalg.svd(M)[1][0]
            for v in (q, -q): w = min(w, np.linalg.norm(r["d"] - t[r["kind"]][0] + s * v) - Emm * big)
        line.append(f"{s}: found {100*min(np.mean(x) for x in g):.1f}-{100*max(np.mean(x) for x in g):.1f}%, worst direction reads {w:.2f}")
    print("; ".join(line))
# old check, whole tours: stop if the summed slide since the reference passes 1.5 mm
for p in DIRS:
    bad = {g[0] for g in grasps if g[1] > 1.5} | {r["tid"] for r in rows if np.linalg.norm(r["d"]) > 1.5}
    ts = {r["tid"] for r in rows if r["part"] == p}; print(p, "old check stops", len(bad & ts), "of", len(ts))
# a table made for other conditions: constant change of the slide that the check lets pass
print("in-grasp absolute slide let pass today: usual up to", round(L.max(), 2), "+ 1.5 =", round(L.max() + 1.5, 2))
# table move: harmful slip opposite to the usual slide gives which absolute slide
for r0 in kinds:
    if r0 in t: print(r0, "usual", np.linalg.norm(t[r0][0]).round(2), "absolute slide at a 2 mm slip beyond it: along", round(np.linalg.norm(t[r0][0]) + 2, 2), "against", round(abs(np.linalg.norm(t[r0][0]) - 2), 2))
from math import comb
for q in (.45, .586, .77): print("P(10 of 12) at", q, round(sum(comb(12, k) * q**k * (1-q)**(12-k) for k in (10, 11, 12)), 3))
