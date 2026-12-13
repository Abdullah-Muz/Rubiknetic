"""D45 (OFFLINE, read-only; design support only, no simulation): list candidate A->B handoffs (b_receive) for the
drop-injection test set.

Part 1 (records): every b_receive release (phase H4_k) in the repository's DEVELOPMENT records (D10 pilot s28145-28150,
D28 seq_dev tours incl. fault tours, D26 tour/turn folders), with
  - geometry from the compiled plan op (A_gid / B_gid / pad_axis; A_gid "n+z" = A grips from above = edge E_z) and,
    independently, from the trace (unit vector from A's gripper base to the core at the H4 start; z < -0.9 = from above);
  - times: handoff start (first monitor sample of the k-th handoff's phases), H4 start, A7d separation t_sep, handoff end;
  - robot-signal detector values recomputed from the recorded noisy samples: V0 (current A7d: 0.15 s mean >= 0.11 N)
    and C2c (D43 recommendation: re-check while mean < -0.11 N or slope > S = 2.5 N/s, fail-safe 0.6 s);
  - AUDIT-ONLY ground truth (trace columns; never a controller input): support count, unsupported samples, A's last
    pad contact (> 0.5 N on either A tip), B's tip forces, core displacement in B's gripper frame.
Part 2 (plans): every b_receive op of every compiled plan (results/compiled/{batch,batch_greedy,dev,pilot_d10},
d22_tour.json), with its geometry, its handoff index k, whether a turn precedes it (P-181 condition of the TF faults),
an ESTIMATED simulated start time (median op durations measured on the D10 records; error reported on the recorded
tours), and whether the D42 P1 scan (branch g4-carry-fixes e4dfa46, inputs/) flags a J3-wrap carry before the op.

Outputs (this folder): handoffs_recorded.json, plan_b_receives.json, list_handoffs_out.txt (printed summary).
Run (WSL): OMP_NUM_THREADS=1 /home/fwdev/.venvs/rubiknetic/bin/python -B list_handoffs.py
Seeds: nothing here selects or touches any seed in 28151-28199 (reserved for the round-2 pilot, P-193 (b)); the script
asserts that no record it reads carries such a seed.

Trace columns (D26 handoff.py Handoff.step): 0 t, 1 phase index, 2 support count, 3-6 tip normal forces A0 A1 B0 B1,
7-9 core in A's gripper frame (mm), 10-12 core in B's gripper frame (mm), 13 core z (mm), 14-16 B F/T world (noise-free),
17 qgA, 18 qgB, 19-21 A gripper base (mm), 22-24 B gripper body (mm), 25-27 core (mm). Every 10th step (5 ms).
"""
from __future__ import annotations

import glob
import json
import os
import re
import sys
from collections import defaultdict

import numpy as np

R = "/mnt/c/dev/Rubiknetic/experiments/"
D28 = R + "D28_g4_planner/"
HERE = R + "D45_drop_injection/"
THR, REV, WIN, MAXRE, S_SLOPE = 0.11, 0.11, 0.15, 0.6, 2.5
SUPPORT_N = 0.5
RESERVED = range(28151, 28200)            # round-2 pilot range: never used here (P-193 (b))
RATE_QUIET, RATE_LOAD, WALL_FIXED = 12.0, 30.0, 70.0   # s wall per simulated s (D10 / D41 smoke), fixed overhead (D41)


# ------------------------------------------------------------------------------------------------ loading
def load_pair(j):
    d, b = os.path.dirname(j), os.path.basename(j)
    if b.startswith("s") and b[1:6].isdigit():
        return np.load(j[:-5] + ".trace.npz"), np.load(j[:-5] + ".signals.npz")
    tag = b.split("_", 1)[1][:-5]
    return np.load(f"{d}/trace_{tag}.npz"), np.load(f"{d}/signals_{tag}.npz")


def plan_of(rec):
    p = rec.get("plan")
    if not p:
        return None, None
    if not p.startswith("/"):
        p = D28 + p
    p = p.replace("\\", "/")
    if not os.path.exists(p):
        return p, None
    return p, json.load(open(p))


def gid_normal(gid):
    m = re.search(r":n([+-][xyz]):", gid or "")
    return m.group(1) if m else None


def geom_class(a_gid):
    n = gid_normal(a_gid)
    return {"+z": "E_z (A from above)", "-x": "A from -x face (horizontal; D26 single geometry)",
            "+y": "A from +y face", "-y": "A from -y face"}.get(n, f"A n{n}")


# ------------------------------------------------------------------------------------------------ detectors
def window(t, fz, t0):
    w = (t >= t0 - 1e-9) & (t < t0 + WIN - 1e-9)
    if w.sum() < int(WIN * 200) - 1:
        return None
    return {"m": float(np.mean(fz[w])), "slope": float(np.polyfit(t[w] - t0, fz[w], 1)[0]), "t_dec": float(t0 + WIN)}


def v0(t, fz, ts):
    w = window(t, fz, ts)
    if w is None:
        return None
    return {"result": "ok" if w["m"] >= THR else "drop", "t_dec": w["t_dec"], "mean_N": w["m"], "slope_Nps": w["slope"]}


def c2c(t, fz, ts):
    j, t0, w = 0, ts, None
    while True:
        w = window(t, fz, t0)
        if w is None:
            return {"result": "none", "t_dec": None, "n_windows": j}
        j += 1
        if w["m"] >= THR:
            return {"result": "ok", "t_dec": w["t_dec"], "n_windows": j, "mean_N": w["m"]}
        if not (w["m"] < -REV or w["slope"] > S_SLOPE):
            return {"result": "drop", "t_dec": w["t_dec"], "n_windows": j, "mean_N": w["m"]}
        t0 += WIN
        if t0 > ts + MAXRE - 1e-9:
            return {"result": "drop (fail-safe)", "t_dec": w["t_dec"], "n_windows": j, "mean_N": w["m"]}


# ------------------------------------------------------------------------------------------------ part 1: records
def phase_groups(Z):
    """{phase name: (t_first, t_last)} from the monitor's sample arrays."""
    out = {}
    for f in Z.files:
        if f.endswith("|t"):
            ph = f[:-2]
            a = Z[f]
            if len(a):
                out[ph] = (float(a[0]), float(a[-1]))
    return out


def handoff_span(groups, k):
    sfx = re.compile(rf"^[A-Z][A-Z0-9]*_{k}(#\d+)?$")
    ts = [v for ph, v in groups.items() if sfx.match(ph)]
    return (min(v[0] for v in ts), max(v[1] for v in ts)) if ts else (None, None)


def release_row(src, j, rec, T, Z, ph, plan, d22):
    k = int(ph.split("_")[1].split("#")[0])
    if f"{ph}|t" not in Z.files or np.isnan(Z["tare"]).any():
        return None
    tare = Z["tare"]
    groups = phase_groups(Z)
    keys = ("t", "f", "apA", "apB")
    S = {q: Z[f"{ph}|{q}"] for q in keys}
    for p in (ph.replace("H4", "H5"), ph.replace("H4", "H1") + "#2", ph.replace("H4", "H2"),
              ph.replace("H4", "BACK"), "SAFE_STOP"):
        if f"{p}|t" in Z.files and groups[p][0] >= S["t"][-1]:
            S = {q: np.concatenate([S[q], Z[f"{p}|{q}"]]) for q in keys}
            break
    pz = float(Z[f"{ph}|padA_z"][0]) if f"{ph}|padA_z" in Z.files else None
    vert = pz is not None and pz > 0.7
    i = np.flatnonzero(S["apA"] > (58.5 if vert else 57.0))
    ts = float(S["t"][i[0]]) if len(i) else None
    fz = S["f"][:, 2] - tare[2]
    t_h4 = float(S["t"][0])
    # plan op for handoff k
    ops = (plan or d22 or {}).get("ops") or []
    hidx = [n for n, o in enumerate(ops) if o["op"] in ("b_receive", "a_receive")]
    op_i = hidx[k - 1] if len(hidx) >= k else None
    op = ops[op_i] if op_i is not None else {}
    tr = T["tr"]
    i0 = int(np.argmin(np.abs(tr[:, 0] - t_h4)))
    ax = tr[i0, 25:28] - tr[i0, 19:22] if tr.shape[1] >= 28 else np.full(3, np.nan)
    axu = ax / np.linalg.norm(ax) if np.isfinite(ax).all() else ax
    t_start, t_end = handoff_span(groups, k)
    # audit-only ground truth over the release and the rest of the handoff (or to the record's end)
    t_lo, t_hi = t_h4, (t_end if t_end is not None else t_h4 + 6.0) + 1.0
    sel = (tr[:, 0] >= t_lo) & (tr[:, 0] <= t_hi)
    w = tr[sel]
    a_on = (w[:, 3] > SUPPORT_N) | (w[:, 4] > SUPPORT_N)
    unsup = np.flatnonzero(w[:, 2] == 0)
    i3 = int(np.searchsorted(tr[:, 0], t_h4)) - 1
    pB0 = tr[max(i3, 0), 10:13]
    gt = {"A_last_contact_t": float(w[np.flatnonzero(a_on)[-1], 0]) if a_on.any() else None,
          "first_unsupported_t": float(w[unsup[0], 0]) if len(unsup) else None,
          "unsupported_samples": int(len(unsup)),
          "min_support": int(w[:, 2].min()) if len(w) else None,
          "B_tip_min_N_after_sep": (float(w[w[:, 0] >= ts][:, 5:7].min()) if ts is not None and (w[:, 0] >= ts).any()
                                    else None),
          "core_in_B_max_shift_mm": float(np.max(np.linalg.norm(w[:, 10:13] - pB0, axis=1))) if len(w) else None,
          "core_z_drop_mm": float(tr[max(i3, 0), 13] - w[:, 13].min()) if len(w) else None}
    lab = "held"
    if gt["unsupported_samples"] > 0 and gt["core_z_drop_mm"] is not None and gt["core_z_drop_mm"] > 5.0:
        lab = "dropped"
    elif gt["unsupported_samples"] > 0:
        lab = "unsupported, cube not fallen (partial load, 28143 type)"
    elif gt["core_in_B_max_shift_mm"] is not None and gt["core_in_B_max_shift_mm"] > 1.0:
        lab = "slip in B (> 1 mm)"
    row = {"src": src, "rec": os.path.relpath(j, R), "seed": int(rec["seed"]), "hold": rec.get("hold"),
           "plan": (rec.get("plan") or "d22 fixed tour (D26 tour.py)").replace("/mnt/c/dev/Rubiknetic/", ""),
           "fault": rec.get("fault"), "k": k, "phase": ph, "op_index": op_i,
           "A_gid": op.get("A_gid"), "B_gid": op.get("B_gid"), "pad_axis": op.get("pad_axis"),
           "geometry": geom_class(op.get("A_gid")) if op.get("A_gid") else None,
           "A_from_above_trace": None if not np.isfinite(axu).all() else bool(axu[2] < -0.9),
           "A_approach_unit_trace": None if not np.isfinite(axu).all() else [round(float(x), 3) for x in axu],
           "padA_z": pz, "preceded_by_turn": bool(op_i is not None and any(o["op"] == "turn" for o in ops[:op_i])),
           "t_handoff_start": t_start, "t_H4": t_h4, "t_sep": ts, "t_handoff_end": t_end,
           "V0": v0(S["t"], fz, ts) if ts is not None else None,
           "C2c": c2c(S["t"], fz, ts) if ts is not None else None,
           "truth": gt, "truth_label": lab,
           "wall_s_prefix_to_end_quiet": None if t_end is None else WALL_FIXED + RATE_QUIET * (t_end + 1.0),
           "wall_s_prefix_to_end_load": None if t_end is None else WALL_FIXED + RATE_LOAD * (t_end + 1.0)}
    return row


def scan_records():
    d22 = json.load(open(D28 + "results/compiled/d22_tour.json"))
    files = []
    files += [("D10", j) for j in sorted(glob.glob(R + "E9_scored_g4/pilot_d10/run/results/D10/s*.json"))]
    for sub in ("c3", "faults", "faultpilot", "p184/faults", "p184/regress", "p185/faults", "p185/regress",
                "regress", "s4_regress"):
        files += [("D28/" + sub, j) for j in sorted(glob.glob(D28 + f"seq_dev/{sub}/tour_*.json"))]
    for sub in ("tour_dev", "tour_dev2", "tour_dev3", "tour_dev4", "tour_dev5", "tour_dev6", "pilot_tour",
                "turn_smoke", "turn_dev1", "turn_dev2", "turn_dev3", "turn_dev4", "turn_pilot"):
        files += [("D26/" + sub, j) for j in sorted(glob.glob(R + f"D26_handoff_pilot/{sub}/tour_*.json"))
                  if not j.endswith("tour_summary.json")]
    rows, seen = [], set()
    for src, j in files:
        rec = json.load(open(j))
        if "seed" not in rec or "phases" not in rec:
            continue
        assert int(rec["seed"]) not in RESERVED, ("reserved round-2 seed in a record", j)
        try:
            T, Z = load_pair(j)
        except FileNotFoundError:
            continue
        _, plan = plan_of(rec)
        use_d22 = plan is None and src.startswith("D26/")
        for ph in rec["phases"]:
            if not re.match(r"^H4_\d+(#\d+)?$", ph):
                continue
            r = release_row(src, j, rec, T, Z, ph, plan, d22 if use_d22 else None)
            if r is None:
                continue
            key = (r["seed"], r["hold"], r["plan"], json.dumps(r["fault"]), r["phase"],
                   None if r["V0"] is None else round(r["V0"]["mean_N"], 6))
            r["duplicate_of_earlier"] = key in seen
            seen.add(key)
            rows.append(r)
    return rows


# ------------------------------------------------------------------------------------------------ part 2: plans
def op_durations_from_d10():
    """Median simulated duration per op kind from the D10 records (op start = first monitor sample of its phases)."""
    dur = defaultdict(list)
    first_handoff = []
    for j in sorted(glob.glob(R + "E9_scored_g4/pilot_d10/run/results/D10/s*.json")):
        rec = json.load(open(j))
        _, Z = load_pair(j)
        g = phase_groups(Z)
        ops = [{"op": o.split(":")[0]} for o in rec["ops"]]   # record ops are strings ("turn:L")
        starts, k, tcount = [], 0, defaultdict(int)
        order = sorted(g.items(), key=lambda kv: kv[1][0])
        names = [n for n, _ in order]
        # op start times, in plan order: handoffs by _k suffix, turns by _t{k}, carries by C1_park(#n)
        carry_n = 0
        for o in ops:
            if o["op"] in ("b_receive", "a_receive"):
                k += 1
                s, _ = handoff_span(g, k)
            elif o["op"] == "turn":
                pat = re.compile(rf"^[A-Z]+_t{k}\+*$")
                c = [g[n][0] for n in names if pat.match(n)]
                tcount[k] += 1
                c = sorted(c)
                s = c[0] if c else None
            else:
                carry_n += 1
                nm = "C1_park" if carry_n == 1 else f"C1_park#{carry_n}"
                s = g[nm][0] if nm in g else None
            starts.append(s)
        tend = max(v[1] for v in g.values())
        for n, o in enumerate(ops):
            if starts[n] is None:
                break
            nxt = next((x for x in starts[n + 1:] if x is not None), None)
            if nxt is None:
                if rec.get("safe_stop") is None:
                    dur[o["op"]].append(tend - starts[n])
                break
            dur[o["op"]].append(nxt - starts[n])
        if starts and starts[0] is not None:
            first_handoff.append(starts[0])
    med = {kk: float(np.median(v)) for kk, v in dur.items()}
    med["setup_to_first_handoff"] = float(np.median(first_handoff))
    return med, {kk: [round(min(v), 1), round(max(v), 1), len(v)] for kk, v in dur.items()}


def scan_plans(med, p1):
    out = []
    p1_plans = {}
    for folder, v in (p1 or {}).get("folders", {}).items():
        for name, info in v.get("plans", {}).items():
            p1_plans[(folder, name)] = info
    for folder in ("pilot_d10", "dev", "batch", "batch_greedy"):
        for p in sorted(glob.glob(D28 + f"results/compiled/{folder}/*.json")):
            plan = json.load(open(p))
            if plan.get("fail") is not None or not plan.get("ops"):
                continue
            ops = plan["ops"]
            if not all(o["plan"]["chosen"] is not None for o in ops if o["op"] != "b_receive"):
                continue
            info = p1_plans.get((folder, os.path.basename(p)), {})
            viol_ops = sorted({v_["op"] for v_ in info.get("violations", [])})
            t, k = med["setup_to_first_handoff"], 0
            for n, o in enumerate(ops):
                if o["op"] in ("b_receive", "a_receive"):
                    k += 1
                if o["op"] == "b_receive":
                    out.append({"plan": f"results/compiled/{folder}/{os.path.basename(p)}", "folder": folder,
                                "moves": plan["meta"].get("moves"), "op_index": n, "k": k,
                                "A_gid": o.get("A_gid"), "B_gid": o.get("B_gid"), "pad_axis": o.get("pad_axis"),
                                "geometry": geom_class(o.get("A_gid")),
                                "preceded_by_turn": any(x["op"] == "turn" for x in ops[:n]),
                                "est_t_start_s": round(t, 1),
                                "est_t_end_s": round(t + med["b_receive"], 1),
                                "p1_carry_violation_before_op": any(v_ < n for v_ in viol_ops),
                                "p1_scanned": (folder, os.path.basename(p)) in p1_plans or folder in (p1 or {}).get(
                                    "folders", {})})
                t += med.get(o["op"], 0.0)
    return out


def main():
    lines = []
    pr = lambda *a: lines.append(" ".join(str(x) for x in a))
    rows = scan_records()
    json.dump(rows, open(HERE + "handoffs_recorded.json", "w"), indent=1, default=float)
    uniq = [r for r in rows if not r["duplicate_of_earlier"]]
    pr(f"# Part 1: recorded b_receive releases: {len(rows)} rows, {len(uniq)} after removing bit-identical reruns")
    by = defaultdict(list)
    for r in uniq:
        by[r["geometry"] or ("trace: from above" if r["A_from_above_trace"] else "trace: not from above")].append(r)
    for g_, v in sorted(by.items(), key=lambda kv: -len(kv[1])):
        pr(f"  {g_}: {len(v)}  (faulted handoffs: {sum(1 for r in v if r['fault'] and r['fault'].get('op') == r['op_index'])})")
    mism = [r for r in uniq if r["geometry"] and r["A_from_above_trace"] is not None and
            (r["geometry"].startswith("E_z") != r["A_from_above_trace"])]
    pr(f"  plan-vs-trace geometry mismatches: {len(mism)}")
    pr("")
    pr("## Faulted (TF5 / other) releases and every recorded drop or partial load")
    for r in uniq:
        f = r["fault"]
        if (f and f.get("op") == r["op_index"]) or r["truth_label"] != "held":
            pr(f"  {r['rec']:<62} k={r['k']:<2} {r['phase']:<7} fault={None if not f else f['id']} pad={r['pad_axis']} "
               f"{(r['geometry'] or '')[:22]:<22} label={r['truth_label']} V0={r['V0'] and (r['V0']['result'], round(r['V0']['mean_N'], 3), round(r['V0']['slope_Nps'], 2))} "
               f"C2c={r['C2c'] and (r['C2c']['result'], r['C2c']['n_windows'])}")
    pr("")
    pr("## E_z (A from above) releases, sorted by handoff start time (development records; reruns removed)")
    pr(f"  {'record':<58} {'seed':>5} {'hold':<8} k  op  pad turn  t_start  t_end  V0 mean  slope  C2c          label   wall_q(min)")
    ez = sorted([r for r in uniq if r["geometry"] and r["geometry"].startswith("E_z")],
                key=lambda r: (r["t_handoff_start"] or 1e9))
    for r in ez:
        pr(f"  {r['rec'][:58]:<58} {r['seed']:>5} {str(r['hold']):<8} {r['k']:<2} {str(r['op_index']):<3} {r['pad_axis']}   "
           f"{'y' if r['preceded_by_turn'] else 'n'}   {r['t_handoff_start'] or float('nan'):7.1f} {r['t_handoff_end'] or float('nan'):6.1f}  "
           f"{(r['V0'] or {}).get('mean_N', float('nan')):+.3f}  {(r['V0'] or {}).get('slope_Nps', float('nan')):+5.2f}  "
           f"{str((r['C2c'] or {}).get('result')):<6}/{(r['C2c'] or {}).get('n_windows')}  {r['truth_label'][:7]:<7} "
           f"{(r['wall_s_prefix_to_end_quiet'] or 0) / 60:6.1f}")
    pr(f"  E_z releases: {len(ez)}; distinct (seed, plan, k): {len({(r['seed'], r['plan'], r['k']) for r in ez})}; "
       f"V0 fires: {sum(1 for r in ez if r['V0'] and r['V0']['result'] == 'drop')}; "
       f"C2c fires: {sum(1 for r in ez if r['C2c'] and r['C2c']['result'].startswith('drop'))}")
    sl = [r["V0"]["slope_Nps"] for r in ez if r["V0"]]
    if sl:
        pr(f"  E_z first-window slopes (N/s): min {min(sl):+.2f}, median {np.median(sl):+.2f}, max {max(sl):+.2f}; "
           f"> S={S_SLOPE}: {sum(1 for s in sl if s > S_SLOPE)}")
    # part 2
    med, rng_ = op_durations_from_d10()
    pr("")
    pr(f"# Part 2: compiled plans. Median op durations from D10 (s): "
       f"{ {k: round(v, 1) for k, v in med.items()} }; ranges [min, max, n]: {rng_}")
    p1p = HERE + "inputs/p1_scan_g4-carry-fixes_e4dfa46.json"
    p1 = json.load(open(p1p)) if os.path.exists(p1p) else None
    pl = scan_plans(med, p1)
    json.dump(pl, open(HERE + "plan_b_receives.json", "w"), indent=1)
    # estimate check on recorded tours with plans
    errs = []
    for r in uniq:
        if r["src"].startswith(("D10", "D28")) and r["t_handoff_start"] is not None:
            m = [p for p in pl if r["plan"].endswith(p["plan"].split("compiled/")[1]) and p["op_index"] == r["op_index"]]
            if m:
                errs.append(m[0]["est_t_start_s"] - r["t_handoff_start"])
    if errs:
        e = np.array(errs)
        pr(f"  start-time estimate minus recorded, {len(e)} recorded b_receives: median {np.median(e):+.1f} s, "
           f"abs max {np.max(np.abs(e)):.1f} s, abs 90th pct {np.percentile(np.abs(e), 90):.1f} s")
    cnt = defaultdict(int)
    for p in pl:
        cnt[(p["folder"], p["geometry"][:4], p["pad_axis"])] += 1
    pr("  b_receive ops by (folder, geometry, B pad axis): " + ", ".join(f"{k}: {v}" for k, v in sorted(cnt.items())))
    ezp = [p for p in pl if p["geometry"].startswith("E_z")]
    pr(f"  E_z b_receive ops in compiled plans: {len(ezp)} in {len({p['plan'] for p in ezp})} plans; "
       f"pad axis z: {sum(1 for p in ezp if p['pad_axis'] == 'z')}, y: {sum(1 for p in ezp if p['pad_axis'] == 'y')}; "
       f"with a P1 carry violation before the op: {sum(1 for p in ezp if p['p1_carry_violation_before_op'])}")
    first = {}
    for p in sorted(ezp, key=lambda p: p["est_t_start_s"]):
        if p["p1_carry_violation_before_op"]:
            continue
        first.setdefault(p["plan"], p)
    pr("  Earliest P1-clean E_z receive per plan, 25 shortest prefixes (est. start / end, s; wall at 12 s/s, min):")
    for p in sorted(first.values(), key=lambda p: p["est_t_start_s"])[:25]:
        pr(f"    {p['plan']:<44} op {p['op_index']:>2} k {p['k']:>2} pad {p['pad_axis']} turn-before {'y' if p['preceded_by_turn'] else 'n'} "
           f"est {p['est_t_start_s']:6.1f} / {p['est_t_end_s']:6.1f}  wall {(WALL_FIXED + RATE_QUIET * (p['est_t_end_s'] + 1)) / 60:5.1f}")
    ts_ = sorted(p["est_t_end_s"] for p in first.values())
    if ts_:
        pr(f"  per-plan earliest E_z receive end (est.): n={len(ts_)}, median {np.median(ts_):.1f} s, "
           f"10th pct {np.percentile(ts_, 10):.1f} s, 90th pct {np.percentile(ts_, 90):.1f} s")
    txt = "\n".join(lines)
    open(HERE + "list_handoffs_out.txt", "w").write(txt + "\n")
    print(txt)


if __name__ == "__main__":
    sys.exit(main())
