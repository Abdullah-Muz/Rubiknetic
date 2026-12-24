"""Check of a claim, not a recommendation: with "look once more only where the present rule would stop", would PR2's and
PR3's tours have run exactly the same? Replays the check on the recorded (noisy) signals, sample by sample as
seq_tour.on_sample does, under the present rule and two forms of the variant, and compares every window with the
recorded log. Then the same on the six recorded drops. Read-only; no argument."""
import glob, json, os, re
import numpy as np
R = "/mnt/c/dev/Rubiknetic/experiments/"
def replay(t, fz, ap, sep, extra=0, failsafe_too=False):
    """[(window end, mean, slope, decision)], result, time. extra: looks granted where the present rule says drop."""
    ts = w0 = None; wt, wf, log = [], [], []
    for x, f, a in zip(t, fz, ap):
        if ts is None:
            if not a > sep: continue
            ts = w0 = x
        if x < w0 + .15 - 1e-9: wt.append(x); wf.append(f); continue
        m = float(np.mean(wf)); s = float(np.polyfit(np.array(wt) - wt[0], wf, 1)[0]); fs = False
        d = "ok" if m >= .11 else "recheck" if (m < -.11 or s > 2.5) else "drop"
        if d == "recheck" and x >= ts + .6 - 1e-9: d, fs = "drop", True
        if d == "drop" and extra > 0 and (failsafe_too or not fs) and (failsafe_too or x < ts + .6 - 1e-9): d = "recheck"; extra -= 1
        log.append((float(x), m, s, d))
        if d != "recheck": return log, d, float(x)
        w0, wt, wf = x, [], []
    return log, ("drop" if log else None), (log[-1][0] if log else None)
def arrays(S, ph): return S[ph + "|t"], S[ph + "|f"][:, 2] - S["tare"][2], S[ph + "|apA"], (58.5 if float(S[ph + "|padA_z"][0]) > .7 else 57.) if ph + "|padA_z" in S.files else 57.
print("set hold | tours | releases with a decision | all 'ok' | re-checks | log equals replay | variant = present (every window) | safe stops by this check | watch entries")
tot = {}
for j in sorted(glob.glob(R + "E9_scored_g4/pilot_r2/run/results/PR2/s*.json") + glob.glob(R + "E9_scored_g4/pilot_r3/run/results/PR3/s*.json")):
    r = json.load(open(j)); S = np.load(j[:-5] + ".signals.npz"); q = tot.setdefault((j.split("/")[-2], r["hold"]), [0] * 9); q[0] += 1
    rel = sorted(p for p in r["phases"] if re.fullmatch(r"H4_\d+", p)); logs = {f"H4_{a['k']}": a for a in r["A7d_log"] if a.get("mode") != "watch"}
    q[8] += sum(a.get("mode") == "watch" for a in r["A7d_log"]); q[7] += "A7d" in str((r["safe_stop"] or {}).get("reason")); assert set(rel) == set(logs), j
    for p in rel:
        a = arrays(S, p); P, res, tm = replay(*a); L = logs[p]
        same = len(P) == len(L["windows"]) and res == L["result"] and abs(tm - L["t_decision"]) < 1e-9 and all(abs(x[1] - w["mean_N"]) < 1e-9 and abs(x[2] - w["slope_N_s"]) < 1e-9 and x[3] == w["decision"] for x, w in zip(P, L["windows"]))
        q[1] += 1; q[2] += L["result"] == "ok"; q[3] += len(P) > 1; q[4] += same
        q[5] += replay(*a, extra=1) == (P, res, tm) and replay(*a, extra=1, failsafe_too=True) == (P, res, tm)
for k, q in tot.items(): print(*k, "|", q[0], "|", q[1], "|", q[2], "|", q[3], "|", q[4], "|", q[5], "|", q[7], "|", q[8])
print("\nrecorded drops: present decision | variant | delay s | release phase ends (the robot acts only then) s after the present decision")
for j in ("D26_handoff_pilot/dev_runs3/handoff_29887_F5", "D26_handoff_pilot/pilot_runs/handoff_29873_F5_F5", "D26_handoff_pilot/pilot_runs/handoff_29874_F5_F5", "D28_g4_planner/seq_dev/p184/faults/tour_28134_c1_TF5", "D28_g4_planner/seq_dev/p184/faults/tour_28143_c1_TF5", "D28_g4_planner/seq_dev/p184/faults/tour_28144_straddle_TF5"):
    d, b = os.path.split(R + j); S = np.load(f"{d}/signals_{b.split('_', 1)[1]}.npz"); r = json.load(open(R + j + ".json")); T = np.load(f"{d}/trace_{b.split('_', 1)[1]}.npz")["tr"]
    p = [x for x in r["phases"] if re.fullmatch(r"H4(_\d+)?", x)][-1]; a = arrays(S, p); P, v = replay(*a), replay(*a, extra=1)
    f = T[:, 3:7].max(1) < .05; lc = next(T[i, 0] for i in range(len(T)) if T[i, 0] >= r["first_unsupported_t"] and f[i] and f[(T[:, 0] >= T[i, 0]) & (T[:, 0] <= T[i, 0] + .1)].all())
    w = [x for x in r.get("A7d_log", []) if x.get("mode") == "watch"]
    print(" ", b, "|", P[1], f"{P[2]:.3f} ({P[2]-lc:+.3f} s from last contact) |", v[1], f"{v[2]:.3f} ({v[2]-lc:+.3f}) | {v[2]-P[2]:.3f} | {a[0][-1]-P[2]:.2f}", "| watch", [(x["result"], round(x.get("t_decision", 0), 3), round(x.get("t_decision", 0) - lc, 3)) for x in w])
