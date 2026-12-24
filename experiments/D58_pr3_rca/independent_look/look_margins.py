"""PR3 independent look, part 3: distance to every numeric limit; own recomputation from signals / traces / poses where
the raw data allow it ('raw'), otherwise the value stored by the executor ('stored'). Limits typed in from the G4 plan.
use = value / limit (upper limits), limit / value (lower limits) or |x - mid| / half-width (bands); 1 = at the limit."""
import json, re
from collections import defaultdict
from pathlib import Path
import numpy as np
R = Path("/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r3/run/results/PR3")
rows, info, bad = [], defaultdict(list), []
ang = lambda A, B: float(np.degrees(np.arccos(np.clip((np.trace(np.array(A).T @ np.array(B)) - 1) / 2, -1, 1))))
up = lambda q, src, v, lim, tid, wh, t: rows.append((v / lim, q, src, v, f"<= {lim}", tid, wh, t))
def band(q, src, v, lo, hi, tid, wh, t): rows.append((abs(v - (lo + hi) / 2) / ((hi - lo) / 2), q, src, v, f"{lo}..{hi}", tid, wh, t))
a7 = []
for sd in range(28163, 28173):
    tid = f"s{sd}"; r = json.loads((R / f"{tid}.json").read_bytes()); P, E = r["phases"], r["phase_end_core_pose"]
    sg = np.load(R / f"{tid}.signals.npz", allow_pickle=False); z = np.load(R / f"{tid}.trace.npz", allow_pickle=False)
    tr, ph = z["tr"], np.array([str(x) for x in z["phases"]]); names = ph[tr[:, 1].astype(int)]
    span = {}
    for i, n in enumerate(names): span[n] = (span[n][0] if n in span else i, i)
    order = list(span)
    s0 = r["t0"]["start"]
    up("start offset mm", "stored", s0["core_offset_from_nominal_mm"], 3.0, tid, "t0", 6.9); up("stand drop shift mm", "stored", s0["stand_drop_shift_mm"], 1.0, tid, "t0", 6.9)
    up("magnet tilt deg", "stored", r["magnets"]["max_near_tilt_deg"], 5.0, tid, "tour", None); up("end residual deg", "stored", r["residual_end_max_deg"], 4.0, tid, "end", r["sim_time_s"])
    for n, p in P.items():
        up("cubie penetration mm (phase)", "stored", p["pen_cubie"], .5, tid, n, E[n]["t"]) if "pen_cubie" in p else None
        if "pen_pad" in p: info["pen_pad"].append((p["pen_pad"], tid, n, E[n]["t"]))
        info["track"].append((p.get("track_err_mm", 0), tid, n, E[n]["t"]))
    for tag, tl in r["turn_logs"].items():
        m = tl["move"]; te = E[f"TURN_{tag}"]["t"]; w = f"{tag} {m['move']} {tl.get('side','+x')}"
        for q, k, lim in (("core rotation in a turn deg", "core_rot_deg", 2.), ("non-target drift deg", "nontarget_drift_deg", 1.), ("turn error deg", "turn_error_deg", 2.),
                          ("rollback deg", "rollback_rot_deg", 1.), ("core slip in a turn mm", "core_slip_mm", 1.), ("cubie penetration mm (turn)", "pen_cubie_mm", .5),
                          ("tool torque tau_z N m (jam)", "ft_tau_z_max_Nm", 1.), ("J7 lag deg", "j7_lag_max_deg", 2.)):
            up(q, "stored", abs(m[k]), lim, tid, w, te)
        # raw cross-check of core slip/rotation in A's frame: end of TA -> end of TURN
        e0, e1 = E[f"TA_{tag}"]["A"], E[f"TURN_{tag}"]["A"]
        info["core_rot_raw_minus_stored"].append(abs(ang(e0["R"], e1["R"]) - m["core_rot_deg"]))
        info["pen_pad"].append((m["pen_pad_mm"], tid, "TURN_" + tag, te)); info["saturated"].append(m["saturated_steps"])
        up("R2 aperture in roll mm above 54.6", "stored", tl["R2"]["roll_apB_max_mm"] - 54.6, 58.5 - 54.6, tid, w, te)
        info["causal_ms"].append(((m["t_layer_motion_rel_core_s"] - m["t_tip_force_s"]) * 1e3, tid, tag))
    k = 0
    for op in r["ops"]:
        if not op.endswith("_receive"): continue
        k += 1; B = op[0] == "b"; x, g, ap, lo, hi = ("H", "B", "apB", 54.68, 56.18) if B else ("R", "A", "apA", 55.01, 56.51)
        e0, e1 = E[f"{x}2_{k}"], E[f"{x}6_{k}"]
        up("handoff pose mm", "raw", float(np.linalg.norm(np.subtract(e1[g]["p_mm"], e0[g]["p_mm"]))), 1., tid, f"k{k} {op}", e1["t"]); up("handoff pose deg", "raw", ang(e0[g]["R"], e1[g]["R"]), 2., tid, f"k{k} {op}", e1["t"])
        a = float(sg[f"{x}2_{k}|{ap}"][-8:].mean()); (band("A2 closing aperture B mm", "raw", a, lo, hi, tid, f"k{k}", e0["t"]) if B else info["apA_close"].append((a, tid, k)))
        if B:
            d = [q for q in r["online_decisions"] if q["phase"] == f"H2_{k}" and q["rule"] == "A2"][0]
            if abs(d["aperture_end_mm"] - a) > 1e-9: bad.append(f"{tid} k{k} aperture differs")
            f = sg[f"H2_{k}|f"]; w = float(np.linalg.norm(f - f[:8].mean(0), axis=1).max()); rows.append((.3 / w, "I1 witness N", "raw", w, "> 0.3", tid, f"k{k}", e0["t"]))
            # A7d: own re-computation of the release windows
            tare = sg["H0|f"][-60:].mean(0)[2]; T = np.concatenate([sg[f"{n}|t"] for n in order if f"{n}|t" in sg]) if not k else None
            t, aA, fz, pz = (sg[f"H4_{k}|{q}"] for q in ("t", "apA", "f", "padA_z")); fz = fz[:, 2] - tare
            sep = 58.5 if pz[0] > .7 else 57.; i = int(np.argmax(aA > sep)); L = [q for q in r["A7d_log"] if q["k"] == k][0]
            wi, w0 = [], t[i]
            for w_ in L["windows"]:
                s = (t >= w0 - 1e-9) & (t < w0 + .15 - 1e-9)
                if wi: s[np.argmax(s)] = False      # the sample that closes a window is not used in the next one
                wi.append((float(fz[s].mean()), float(np.polyfit(t[s] - t[s][0], fz[s], 1)[0]))); w0 = w0 + .15
            if max(abs(a_[0] - b_["mean_N"]) for a_, b_ in zip(wi, L["windows"])) > 1e-3: bad.append(f"{tid} k{k} A7d windows differ {wi} {[(b_['mean_N'], b_['slope_N_s']) for b_ in L['windows']]}")
            rows.append((.11 / wi[-1][0], "A7d load of the deciding window N", "raw", wi[-1][0], ">= 0.11", tid, f"k{k}", L["t_decision"]))
            j0, j1 = span[f"H4_{k}"][0], span[f"H6_{k}"][1]; q0 = tr[j0, 10:13]
            sel = (tr[:, 0] >= t[i]) & (tr[:, 0] <= t[i] + .6); fA = tr[sel][:, 3:5].max(1); gone = np.nonzero(fA > 0)[0]
            a7.append((tid, k, len(wi), wi, sep, t[i], tr[j0:j1 + 1, 5:7].min(), np.linalg.norm(tr[j0:j1 + 1, 10:13] - q0, axis=1).max(), (gone[-1] * .005 if len(gone) else 0.), fA.max()))
    # carries, own grouping by consecutive phases; A2 band of A, B force change and B tracking of the carry-loss rule
    G = []
    for n in order:
        if n.startswith("C1_"): G.append([n])
        elif n.startswith(("C2_", "C3_")): G[-1].append(n)
    for c, g in enumerate(G, 1):
        a, b = span[g[0]][0], span[g[-1]][1]; D = np.linalg.norm(tr[a:b + 1, 7:10] - tr[a, 7:10], axis=1); j = int(D.argmax())
        info["carry_max"].append((D[j], tid, c, tr[a + j, 0])); info["carry_end"].append((D[-1], tid, c, tr[b, 0]))
        q = next((i for i in range(b + 1, len(tr)) if max(tr[i, 5:7]) > .5 or names[i].startswith("C1_")), len(tr)) - 1
        info["carry_static"].append((np.linalg.norm(tr[q, 7:10] - tr[b, 7:10]), tid, c, tr[q, 0]))
        g = [n for n in g if n.startswith("C2_")]     # the carry-loss rule watches C2_carry only (not B's park / unpark)
        A = np.concatenate([sg[f"{n}|apA"] for n in g]); F = np.concatenate([sg[f"{n}|f"] for n in g]); K = np.concatenate([sg[f"{n}|track_mm"] for n in g]); tc = np.concatenate([sg[f"{n}|t"] for n in g])
        for v in (A.min(), A.max()): band("A aperture in a carry mm", "raw", float(v), 55.01, 56.51, tid, f"carry {c}", float(tc[np.argmin(abs(A - v))]))
        dF = np.linalg.norm(F - F[:20].mean(0), axis=1); up("B force change in a carry N", "raw", float(dF.max()), 5., tid, f"carry {c}", float(tc[dF.argmax()])); up("B tracking in a carry mm", "raw", float(K.max()), 10., tid, f"carry {c}", float(tc[K.argmax()]))
    # A's whole holding segments: start of the trace / end of A's close -> A's release
    st = [0] + [span[n][1] for n in order if re.match(r"R2_", n)]; rel = [span[n][0] for n in order if re.match(r"H4_", n)]
    for a in st:
        b = min([x for x in rel if x > a], default=len(tr)) - 1; D = np.linalg.norm(tr[a:b + 1, 7:10] - tr[a, 7:10], axis=1)
        hc = any(n.startswith("C1_") for n in set(names[a:b + 1])); info["segment_with_carry" if hc else "segment_no_carry"].append((D.max(), tid, names[a], tr[a + int(D.argmax()), 0]))
    # same for B holding between its close and its release
    for n in [n for n in order if n.startswith("H2_")]:
        a = span[n][1]; b = min([span[m][0] for m in order if m.startswith("R4_") and span[m][0] > a], default=len(tr)) - 1
        D = np.linalg.norm(tr[a:b + 1, 10:13] - tr[a, 10:13], axis=1); info["segment_B"].append((D.max(), tid, n, tr[a + int(D.argmax()), 0]))
best = {}
for x in sorted(rows, reverse=True): best.setdefault(x[1], []).append(x)
f = lambda x: f"{x[0]:5.2f}  {x[3]:8.3f} {x[4]:12} {x[2]:6} {x[5]} {x[6]} t={'-' if x[7] is None else round(x[7], 1)}"
print("LIMITED QUANTITIES: worst three each (use, value, limit, source, where)")
for q, L in best.items():
    print(f"{q}  [n={len(L)}, median use {np.median([x[0] for x in L]):.2f}]"); [print("    ", f(x)) for x in L[:3]]
print("\nFIVE LARGEST, one per quantity:"); [print("  ", L[0][1], "|", f(L[0])) for L in list(best.values())[:5]]
print("\nPER TOUR: largest use of any limit")
for sd in range(28163, 28173):
    x = max(y for y in rows if y[5] == f"s{sd}"); print("  ", x[1], "|", f(x))
print("\nNO LIMIT (reported only): five largest")
for q in ("pen_pad", "track", "carry_max", "carry_end", "carry_static", "segment_with_carry", "segment_no_carry", "segment_B"):
    L = sorted(info[q], reverse=True); print(" ", q, "n", len(L), "median", round(float(np.median([x[0] for x in L])), 3), [(round(float(x[0]), 3), *x[1:3], round(float(x[3]), 2)) for x in L[:5]])
print("  core rotation raw vs stored, max difference deg", round(max(info["core_rot_raw_minus_stored"]), 4), "| saturated steps", sum(info["saturated"]), "| force to motion ms min", min(info["causal_ms"])[0])
print("\nRELEASES re-checked (tour, k, windows, [(mean N, slope N/s)], separation mm, t_sep, min B finger N, max cube shift in B mm, A pad contact after separation s, A force N)")
for x in a7:
    if x[2] > 1: print("  ", x[0], x[1], x[2], [(round(a, 3), round(b, 2)) for a, b in x[3]], x[4], round(x[5], 3), *(round(float(y), 3) for y in x[6:]))
one = [x for x in a7 if x[2] == 1]
print("   others, n", len(one), ": min mean N", round(min(x[3][0][0] for x in one), 3), "min B finger N", round(float(min(x[6] for x in one)), 2), "max cube shift in B mm", round(float(max(x[7] for x in one)), 3), "A contact after separation max s", round(max(x[8] for x in one), 3))
print("PROBLEMS:", len(bad), *bad[:10], sep="\n  ")
