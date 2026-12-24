"""PR3 independent look, part 2: contact, support, continuity, freezes, orientation bookkeeping. Records, traces and
plans only; no scorer or executor import. Trace columns as in D26 handoff.Handoff.step (200 Hz)."""
import json, re, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
ROOT = Path("/mnt/c/dev/Rubiknetic"); R = ROOT / "experiments/E9_scored_g4/pilot_r3/run/results/PR3"
bad = []
def chk(ok, m):
    if not ok: bad.append(m)
ang = lambda A, B: float(np.degrees(np.arccos(np.clip((np.trace(A.T @ B) - 1) / 2, -1, 1))))
axes_seen, gripA, gripB = defaultdict(list), defaultdict(list), defaultdict(list)
torque = []
tot = defaultdict(int)
for sd in range(28163, 28173):
    tid = f"s{sd}"; r = json.loads((R / f"{tid}.json").read_bytes())
    z = np.load(R / f"{tid}.trace.npz", allow_pickle=False); tr, ph = z["tr"], [str(x) for x in z["phases"]]
    sg = np.load(R / f"{tid}.signals.npz", allow_pickle=False)
    plan = json.loads((ROOT / r["spec"]["plan"]).read_bytes())["steps"]
    t, sup, f = tr[:, 0], tr[:, 2], tr[:, 3:7]
    pA, pB, core = tr[:, 7:10], tr[:, 10:13], tr[:, 25:28]
    chk(np.isfinite(tr).all(), tid + " non-finite"); dt = np.diff(t)
    chk(np.abs(dt - 0.005).max() < 1e-7, f"{tid} dt {dt.min()} {dt.max()}")
    chk(abs(t[-1] - r["sim_time_s"]) < 0.006, f"{tid} trace end {t[-1]} vs {r['sim_time_s']}")
    names = [ph[int(i)] for i in tr[:, 1]]
    runs = []
    for i, n in enumerate(names):
        if not runs or runs[-1][0] != n: runs.append([n, i, i])
        runs[-1][2] = i
    span = {n: (a, b) for n, a, b in runs}
    chk(len(span) == len(runs), tid + " a phase is re-entered"); chk(set(span) == set(r["phases"]), f"{tid} phase set")
    chk([n for n, _, _ in runs] == list(r["phases"]), tid + " phase order")
    # support recomputed from the four fingertip forces
    gA, gB = f[:, :2].min(1), f[:, 2:].min(1); best = np.maximum(gA, gB)
    s2 = (gA > .5).astype(int) + (gB > .5).astype(int)
    chk((s2 == sup).all(), tid + " support column != own"); chk((sup >= 1).all(), tid + " unsupported sample")
    i0 = int(best.argmin())
    # continuity
    v = np.linalg.norm(np.diff(core, axis=0), axis=1); ia = int(v.argmax())
    aHold = (gA > .5)[1:] & (gA > .5)[:-1]; bHold = (gB > .5)[1:] & (gB > .5)[:-1]
    dA = np.where(aHold, np.linalg.norm(np.diff(pA, axis=0), axis=1), 0); dB = np.where(bHold, np.linalg.norm(np.diff(pB, axis=0), axis=1), 0)
    same = (np.diff(tr[:, 2:], axis=0) == 0).all(1)
    fmax = np.unravel_index(f.argmax(), f.shape); df = np.abs(np.diff(f, axis=0)); jm = np.unravel_index(df.argmax(), df.shape)
    print(f"{tid} n={len(tr)} t {t[0]:.3f}-{t[-1]:.3f} | min holding force {best[i0]:.2f} N @{t[i0]:.2f} {names[i0]} | core step max {v[ia]:.3f} mm/5ms @{t[ia]:.2f} {names[ia]}"
          f" | in-holder step A {dA.max():.3f}@{t[dA.argmax()]:.2f} {names[dA.argmax()]} B {dB.max():.3f}@{t[dB.argmax()]:.2f} {names[dB.argmax()]} | identical rows {same.sum()}"
          f" | core z {core[:,2].min():.1f}..{core[:,2].max():.1f} start {core[0,2]:.1f} | Fmax {f.max():.1f} N @{t[fmax[0]]:.2f} {names[fmax[0]]} col{fmax[1]}"
          f" | dF {df.max():.1f} N/5ms @{t[jm[0]]:.2f} {names[jm[0]]}")
    chk((same.sum() == 0), f"{tid} {same.sum()} identical consecutive rows")
    # operations, from the plan
    Rw = None
    for s in plan:
        if s["kind"] == "reorient": Rw = np.array(s["R_before"]); break
    pe = r["phase_end_core_pose"]; k = c = 0; turn_tags = [n[5:] for n, _, _ in runs if n.startswith("TURN_")]
    carry_groups = []
    for n, _, _ in runs:
        if n.startswith("C1_"): carry_groups.append([n])
        elif n.startswith(("C2_", "C3_")): carry_groups[-1].append(n)
    chk(len(carry_groups) == sum(s["kind"] == "reorient" for s in plan), tid + " carry count")
    lastA = lastB = None
    for op, s in enumerate(plan):
        if s["kind"] == "handoff":
            k += 1; toB = s["edge"][3] == "B"; x = "H" if toB else "R"
            giv, rec = (gA, gB) if toB else (gB, gA)
            fg, fr = (f[:, :2], f[:, 2:]) if toB else (f[:, 2:], f[:, :2])
            a1 = span[f"{x}1_{k}"][0]; a3, b3 = span[f"{x}3_{k}"]; a6, b6 = span[f"{x}6_{k}"]; b4 = span[f"{x}4_{k}"][1]
            both = (gA > .5) & (gB > .5)
            ov = both[a1:b6 + 1].sum() * .005
            chk(giv[a1] > .5 and fr[a1].max() < .5, f"{tid} k{k} start grips"); chk(both[a3:b3 + 1].all(), f"{tid} k{k} no double grip in phase 3")
            chk((rec[a6:b6 + 1] > .5).all() and fg[a6:b6 + 1].max() == 0, f"{tid} k{k} end grips (giver {fg[a6:b6+1].max():.2f} N)")
            tot["handoff"] += 1; tot["overlap_min_ms"] = min(tot.get("overlap_min_ms") or 10**9, int(ov * 1000))
            q = pe[f"{x}6_{k}"]; g = s["edge"][4 if toB else 4]
            (gripB if toB else gripA)[g].append((tid, k, Rw, np.array(q["B" if toB else "A"]["R"])))
        elif s["kind"] == "reorient":
            c += 1; nm = carry_groups[c - 1]          # C1_park and the C2/C3 phases that follow it
            a, b = min(span[n][0] for n in nm), max(span[n][1] for n in nm)
            chk((gA[a:b + 1] > .5).all(), f"{tid} carry {c} A lost grip"); chk(f[a:b + 1, 2:].max() == 0, f"{tid} carry {c} B touches")
            tot["carry"] += 1
            chk(np.allclose(Rw, s["R_before"]), f"{tid} carry {c} plan chain"); Rw = np.array(s["R_after"])
        else:
            mv = s["move"]; tag = turn_tags.pop(0)
            a, b = span[f"TURN_{tag}"]
            chk((gA[a:b + 1] > .5).all(), f"{tid} {tag} A lost grip"); d = (gB[a:b + 1] > .5)
            chk(d.sum() * .005 > .5, f"{tid} {tag} B grips {d.sum()*.005:.2f} s"); chk(f[b, 2:].max() == 0, f"{tid} {tag} B still touching")
            tot["turn"] += 1
            RB = np.array(pe[f"TA_{tag}"]["B"]["R"]); axc = RB[2]          # B's approach axis in the core frame
            axes_seen[mv[0]].append(axc)
            tau = sg[f"TURN_{tag}|tau"] - sg[f"TA_{tag}|tau"][-100:].mean(0); ap = sg[f"TURN_{tag}|apB"]; closed = ap < 57
            m = r["turn_logs"][tag]["move"]
            torque.append((tid, op, mv, (b - a) * .005, d.sum() * .005, tau[closed].sum(0) * .005, m["drive_impulse_Nms"], s["face_dir"]))
print("operations seen in the traces:", dict(tot))
print("\nB approach axis in the core frame at each turn's grip, per face (mean, max angle from the nearest axis):")
for F, L in sorted(axes_seen.items()):
    m = np.mean(L, 0); e = np.round(m); print(" ", F, len(L), m.round(3), "max off", round(max(np.degrees(np.arccos(np.clip(np.dot(x, e), -1, 1))) for x in L), 2), "deg")
print("\nGripper world orientation implied by plan cube orientation and recorded core pose, spread per grasp label:")
for lab, G in (("A", gripA), ("B", gripB)):
    for g, L in sorted(G.items()):
        W = [Rw @ q.T for _, _, Rw, q in L]
        # a parallel gripper grips the same after half a roll about its approach axis (z): split into the two rolls
        H = np.diag([-1., -1., 1.]); fl = [ang(W[0], w) > 90 for w in W]
        a = max(ang(W[0], w @ H if x else w) for w, x in zip(W, fl))
        print(f"  {lab} {g:22} n={len(L):3} ({sum(fl)} rolled by 180 deg) max spread {a:.2f} deg"); chk(a < 5, f"orientation chain {lab} {g}: {a:.1f} deg")
print("\nTurn torque about B's roll axis (F/T, integral while B is closed) by move type:")
by = defaultdict(list)
for x in torque: by[(x[2][1:] or "1", x[7])].append(x)
for k_, L in sorted(by.items()):
    print(" ", k_, "n", len(L), "TURN s", sorted({round(x[3], 1) for x in L}), "imp z", [round(float(x[5][2]), 3) for x in L][:14])
print("\nPROBLEMS:", len(bad)); [print("  ", b) for b in bad[:40]]
