"""Edge-5 core-rotation analysis (G4 step 3c follow-up; OFFLINE, records only, no simulation; UNSCORED).

Question: in the 3c development tour 28129 (straddle) the two turns on new grasp-graph edge 5
    ['turn', 'COAX-p97:n-y:y+z', 'COAX-c1:n+y:y+x', '3']   (A holds entering -y, B turns the +y face, prime)
had per-move core rotation in arm A's grip of 1.973 and 1.975 deg against G2's CORE_ROT_MOVE_DEG = 2.0 deg.
What drives this, and how robust is the margin?

Inputs (read only):
  D26_handoff_pilot/turn_dev3, turn_dev4, turn_pilot   tour.py records (fixed D22 tour; 38 clean turns)
  D28_g4_planner/seq_dev/c3                             seq_tour.py records (3c; 12 turns)
  D28_g4_planner/seq_dev/regress, s4_regress            prefix reruns (checked to be duplicates, then excluded)
  D26_handoff_pilot/results/tour_plan.json              A's grasp postures for the D22 tour
  D28_g4_planner/results/compiled/dev/seq_*.json        plans of the 3c tours (A grasp + posture per turn)
  E8_scored_g2/results/G2-2, G2-3, G2-4                 G2's 360 scored moves (all +x side, U / U' / U2)
  trace_*.npz  (D26 handoff.py: 28 columns every 5 ms, see TRACE_COLS)  and  signals_*.npz (B's wrist F/T etc.)

What the records contain and do not contain (FACT, from the code):
  core_rot_deg = |rotvec(R1 R0^T)| of the core orientation in arm A's GRIPPER-BASE frame (two_arm.py rel(); baseA =
  'xarm_gripper_base_link'), between move() start (before B's settle and grasp) and the end of B's roll-back.
  The trace stores the core POSITION in A's gripper frame (cols 7-9) but no core orientation, so the rotation axis
  cannot be recovered from the records. Displacement of the core centre in A's frame is used as indirect evidence.

Usage:  python edge5_core_rot.py    (numpy only; writes results/edge5/edge5_core_rot.json)
"""
from __future__ import annotations

import glob
import json
import os
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
OUT = HERE / "results" / "edge5"
CORE_ROT_MOVE_DEG = 2.0           # experiments/D18_two_arm_m7/two_arm.py (G2 revision 2)
EDGE5 = ("COAX-p97:n-y:y+z", "COAX-c1:n+y:y+x", 3)

# D26 handoff.py Handoff.step(): trace row layout (TRACE_EVERY = 10 steps = 5 ms)
TRACE_COLS = {"t": 0, "phase": 1, "sup": 2, "fA": [3, 4], "fB": [5, 6], "pA_mm": [7, 8, 9], "pB_mm": [10, 11, 12],
              "core_z_mm": 13, "ft_world": [14, 15, 16], "qgA": 17, "qgB": 18, "gripA_w_mm": [19, 20, 21],
              "bodyB_w_mm": [22, 23, 24], "core_w_mm": [25, 26, 27]}

# D26 tour.py: fixed D22 tour; turn tag -> side; A's grasp at each turn from tour_plan.json transits (turn_plan.py doc)
D26_SIDE = {0: "+x", 2: "-y", 4: "+y", 6: "+x", 8: "-y", 10: "+y"}
D26_A_GRASP = {0: "COAX-p97:n-x:y+y", 2: "COAX-p97:n+y:y+z", 4: "COAX-p97:n-y:y+z", 6: "COAX-p97:n-x:y+y",
               8: "COAX-p97:n+y:y+z", 10: "COAX-p97:n-y:y+z"}
D26_TRANSIT_FOR_TURN = {2: 0, 4: 1, 6: 2, 8: 3, 10: 4}      # tour_plan transits index ending at that turn's A grasp
B_TURN_GRASP = {"+x": "COAX-c1:n+x:y+y", "+y": "COAX-c1:n+y:y+x", "-y": "COAX-c1:n-y:y+x"}
G2_Q_START = [-2.3219995936469733, -0.012247031744805436, 2.3250030982663814, 0.3126366142832329,
              3.1447798656630073, 1.2665193751433776, 0.00797082326863915]      # compile.py t0 'fk' posture

SIDE_VEC = {"+x": np.array([1.0, 0, 0]), "+y": np.array([0, 1.0, 0]), "-y": np.array([0, -1.0, 0])}


def quarter_turns(face: str) -> int:
    return 3 if face.endswith("'") else 2 if face.endswith("2") else 1


def layer_rot_world(side: str, q: int) -> np.ndarray:
    """Nominal layer rotation vector (deg) in the world: G2 move() nominal = -90*{1:1,2:2,3:-1}[q] about the face's
    outward normal, which is the world direction of B's side."""
    return -90.0 * {1: 1, 2: 2, 3: -1}[q] * SIDE_VEC[side]


# ----------------------------------------------------------------------------------------------------------------------
# A postures (labels by joint configuration, angles wrapped to (-pi, pi]; unwound +-2pi variants share a label)
POSTURES: list[tuple[str, np.ndarray]] = []


def wrap(q):
    q = np.asarray(q, float)
    return (q + np.pi) % (2 * np.pi) - np.pi


def posture_label(grasp: str, q) -> str:
    if q is None:
        return "?"
    w = wrap(q)
    for name, ref in POSTURES:
        if name.split("#")[0] == grasp and np.max(np.abs(wrap(w - ref))) < 0.15:
            return name
    name = f"{grasp}#{sum(1 for n, _ in POSTURES if n.split('#')[0] == grasp) + 1}"
    POSTURES.append((name, w))
    return name


# ----------------------------------------------------------------------------------------------------------------------
def turn_windows(sig: dict, tag: str, q: int) -> dict | None:
    """Sub-windows of G2's move() from B's aperture (robot signal): settle 0.3 s, grip ramp, 0.3 s, roll (1 s per
    quarter turn), 0.3 s hold, open (0.3 s), roll-back 1 s (two_arm.py move())."""
    k = f"TURN_{tag}|"
    if k + "t" not in sig:
        return None
    t, ap = sig[k + "t"], sig[k + "apB"]
    ap0 = float(np.median(ap[: max(5, int(0.25 * 200))]))
    i_close = int(np.argmax(ap < ap0 - 1.0))
    i_min = int(np.argmax(ap < 58.0))
    after = np.where((t > t[i_min] + 0.5) & (ap > 58.0))[0]
    if len(after) == 0:
        return None
    i_open = int(after[0])
    nq = 2 if q == 2 else 1
    t_open = float(t[i_open])
    roll_end = t_open - 0.3
    roll_start = roll_end - 1.0 * nq
    return {"t_start": float(t[0]), "t_close": float(t[i_close]), "t_roll0": roll_start, "t_roll1": roll_end,
            "t_open": t_open, "t_rb0": t_open + 0.3, "t_end": float(t[-1])}


def trace_turn(tr: np.ndarray, phases: list, tag: str, win: dict | None) -> dict:
    ph = f"TURN_{tag}"
    if ph not in phases:
        return {}
    rows = tr[tr[:, 1] == phases.index(ph)]
    t = rows[:, 0]
    pA = rows[:, TRACE_COLS["pA_mm"]]
    fA = rows[:, TRACE_COLS["fA"]]
    out = {"n": int(len(rows)), "pA_start_mm": pA[0].round(4).tolist(),
           "dpA_end_mm": (pA[-1] - pA[0]).round(4).tolist(), "dpA_end_norm_mm": float(np.linalg.norm(pA[-1] - pA[0])),
           "fA_start_N": fA[0].round(3).tolist()}
    if win:
        def at(tt):
            return pA[int(np.argmin(np.abs(t - tt)))] - pA[0]
        b = {"close": win["t_close"], "roll0": win["t_roll0"], "roll1": win["t_roll1"], "open": win["t_open"],
             "rb0": win["t_rb0"], "end": t[-1]}
        seg, prev = {}, np.zeros(3)
        for name in ("close", "roll0", "roll1", "open", "rb0", "end"):
            cur = at(b[name])
            seg[name] = {"dpA_cum_mm": cur.round(4).tolist(), "step_norm_mm": float(np.linalg.norm(cur - prev))}
            prev = cur
        out["segments"] = seg      # cumulative core displacement in A's gripper frame at the end of each window
        m = (t >= win["t_roll0"]) & (t <= win["t_roll1"])
        if m.any():
            out["fA_roll_min_N"] = fA[m].min(axis=0).round(3).tolist()
            out["fA_roll_max_N"] = fA[m].max(axis=0).round(3).tolist()
            out["fA_roll_imbalance_max_N"] = float(np.max(np.abs(fA[m, 0] - fA[m, 1])))
        m0 = t <= win["t_close"]
        out["fA_pre_mean_N"] = fA[m0].mean(axis=0).round(3).tolist() if m0.any() else None
    return out


def signals_turn(sig: dict, tag: str, win: dict | None) -> dict:
    k = f"TURN_{tag}|"
    if win is None or k + "t" not in sig:
        return {}
    t, f, tau = sig[k + "t"], sig[k + "f"], sig[k + "tau"]
    pre = t <= win["t_close"] - 0.02
    f0, tau0 = f[pre].mean(axis=0), tau[pre].mean(axis=0)     # tare at B's open approach pose (gripper weight)
    m = (t >= win["t_roll0"]) & (t <= win["t_roll1"])
    g = (t >= win["t_close"]) & (t < win["t_roll0"])
    df, dtau = f - f0, tau - tau0
    return {
        "roll_tau_z_mean_Nm": float(dtau[m, 2].mean()), "roll_tau_z_absmax_Nm": float(np.abs(dtau[m, 2]).max()),
        "roll_tau_xy_absmax_Nm": float(np.linalg.norm(dtau[m, :2], axis=1).max()),
        "roll_tau_xy_mean_Nm": dtau[m, :2].mean(axis=0).round(4).tolist(),
        "roll_f_world_mean_N": df[m].mean(axis=0).round(3).tolist(),
        "roll_f_lat_absmax_N": float(np.linalg.norm(df[m], axis=1).max()),
        "grip_f_world_mean_N": df[g].mean(axis=0).round(3).tolist() if g.any() else None,
        "grip_tau_xy_absmax_Nm": float(np.linalg.norm(dtau[g, :2], axis=1).max()) if g.any() else None,
    }


def last_stage_before(stages: list, t: float) -> dict | None:
    c = [s for s in stages if s.get("t") is not None and s["t"] <= t and s.get("holder") == "A"]
    return max(c, key=lambda s: s["t"]) if c else None


# ----------------------------------------------------------------------------------------------------------------------
def d26_turns() -> list[dict]:
    tp = json.load(open(EXP / "D26_handoff_pilot" / "results" / "tour_plan.json"))
    qpost = {k: tp["transits"][i]["chosen"]["q_grasp"] for k, i in D26_TRANSIT_FOR_TURN.items()}
    qpost[0] = G2_Q_START
    rows = []
    for sub in ("turn_dev3", "turn_dev4", "turn_pilot"):
        for f in sorted(glob.glob(str(EXP / "D26_handoff_pilot" / sub / "tour_*_*.json"))):
            d = json.load(open(f))
            tag_ = os.path.basename(f)[5:-5]
            tr = np.load(EXP / "D26_handoff_pilot" / sub / f"trace_{tag_}.npz")
            sg = np.load(EXP / "D26_handoff_pilot" / sub / f"signals_{tag_}.npz")
            sig = {k: sg[k] for k in sg.files}
            phases = [str(p) for p in tr["phases"]]
            for k, v in d["turn_logs"].items():
                kk = int(k)
                side = D26_SIDE[kk]
                q = quarter_turns(v["face"])
                rows.append(dict(src=f"D26/{sub}", file=os.path.relpath(f, EXP), seed=d["seed"], hold=d["hold"],
                                 tag=f"t{kk}", pos=kk // 2, face=v["face"], q=q, side=side,
                                 A_grasp=D26_A_GRASP[kk], A_q=qpost.get(kk), B_grasp=B_TURN_GRASP[side],
                                 move=v["move"], B_target_offset_mm=v.get("B_target_offset_mm"),
                                 stages=d.get("stages", []), phases_rec=d.get("phases", {}),
                                 _tr=tr["tr"], _ph=phases, _sig=sig))
    return rows


def d28_turns(sub: str) -> list[dict]:
    rows = []
    for f in sorted(glob.glob(str(HERE / "seq_dev" / sub / "tour_*.json"))):
        d = json.load(open(f))
        tag_ = os.path.basename(f)[5:-5]
        plan = json.load(open(HERE / d["plan"])) if isinstance(d["plan"], str) else d["plan"]
        steps = [s for s in plan["steps"] if s["kind"] == "turn"]
        ops = plan["ops"]
        qA = {}
        last_recv_q = G2_Q_START
        ti = 0
        for o in ops:
            if o["op"] == "a_receive":
                last_recv_q = o["plan"]["chosen"]["q_grasp"]
            if o["op"] == "turn":
                qA[f"t{2 * ti}"] = last_recv_q if ti > 0 else G2_Q_START
                ti += 1
        tr = np.load(HERE / "seq_dev" / sub / f"trace_{tag_}.npz")
        sg = np.load(HERE / "seq_dev" / sub / f"signals_{tag_}.npz")
        sig = {k: sg[k] for k in sg.files}
        phases = [str(p) for p in tr["phases"]]
        for i, (k, v) in enumerate(d["turn_logs"].items()):
            st = steps[i]
            e = st["edge"]
            side = st["face_dir"]
            rows.append(dict(src=f"D28/{sub}", file=os.path.relpath(f, EXP), seed=d["seed"], hold=d["hold"], tag=k,
                             pos=i, face=v["face"], q=int(e[3]), side=side, A_grasp=e[1], A_q=qA.get(k),
                             B_grasp=e[2], move=v["move"], B_target_offset_mm=v.get("B_target_offset_mm"),
                             stages=d.get("stages", []), phases_rec=d.get("phases", {}),
                             _tr=tr["tr"], _ph=phases, _sig=sig, edge=e))
    return rows


def dup_check(main: list[dict], other: list[dict]) -> list[dict]:
    res = []
    for r in other:
        m = [x for x in main if x["seed"] == r["seed"] and x["hold"] == r["hold"] and x["tag"] == r["tag"]]
        same = bool(m) and all(m[0]["move"].get(k) == r["move"].get(k) for k in r["move"] if k != "obs")
        res.append({"src": r["src"], "seed": r["seed"], "tag": r["tag"], "face": r["face"],
                    "matched": m[0]["src"] if m else None, "identical_move_record": same})
    return res


def g2_moves() -> dict:
    out = {}
    for sub in ("G2-2", "G2-3", "G2-4"):
        for f in glob.glob(str(EXP / "E8_scored_g2" / "results" / sub / "*.json")):
            d = json.load(open(f))
            if not d.get("scored") or d.get("reported_only"):
                continue
            for pm in d.get("per_move") or []:
                out.setdefault(pm["move"], []).append(pm["core_rot_deg"])
    summ = {}
    allv = []
    for k, v in sorted(out.items()):
        a = np.array(v)
        allv += v
        summ[k] = {"n": len(a), "mean": float(a.mean()), "sd": float(a.std(ddof=1)), "p95": float(np.percentile(a, 95)),
                   "max": float(a.max()), "n_over_1deg": int((a > 1).sum())}
    a = np.array(allv)
    summ["all"] = {"n": len(a), "mean": float(a.mean()), "sd": float(a.std(ddof=1)), "p95": float(np.percentile(a, 95)),
                   "max": float(a.max()), "n_over_1deg": int((a > 1).sum())}
    return summ


def coverage_edge5() -> dict:
    """Share of the 100 step-3b compiled sequences (k = 8 edges) whose plan uses edge 5; plus the planner's
    'unrun_edges' lists. Exclusion of edge 5 would force a replan; whether those sequences stay plannable without it is
    NOT computed here (needs planner.py without edge 5, offline)."""
    res = {}
    for name in ("compile_batch_k8_L6.json", "compile_batch_k8_L6_greedy.json"):
        p = HERE / "results" / name
        if not p.exists():
            continue
        d = json.load(open(p))
        res[name] = d if not isinstance(d, dict) else {k: (v if not isinstance(v, (list, dict)) else type(v).__name__)
                                                      for k, v in d.items()}
    return res


# ----------------------------------------------------------------------------------------------------------------------
def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = d26_turns() + d28_turns("c3")
    dups = dup_check(rows, d28_turns("regress") + d28_turns("s4_regress"))

    table = []
    for r in rows:
        m = r["move"]
        win = turn_windows(r["_sig"], r["tag"], r["q"])
        trd = trace_turn(r["_tr"], r["_ph"], r["tag"], win)
        sgd = signals_turn(r["_sig"], r["tag"], win)
        st = last_stage_before(r["stages"], win["t_start"] if win else 1e9)
        lr = layer_rot_world(r["side"], r["q"])
        a_post = posture_label(r["A_grasp"], r["A_q"])
        is_e5 = (r["A_grasp"], r["B_grasp"], r["q"]) == EDGE5
        table.append({
            "src": r["src"], "seed": r["seed"], "hold": r["hold"], "tag": r["tag"], "pos": r["pos"], "face": r["face"],
            "q": r["q"], "side": r["side"], "A_grasp": r["A_grasp"], "A_posture": a_post, "B_grasp": r["B_grasp"],
            "edge5": is_e5,
            "layer_rot_world_deg": lr.round(1).tolist(),
            "core_rot_deg": m["core_rot_deg"], "core_slip_mm": m["core_slip_mm"],
            "ft_tau_z_max_Nm": m.get("ft_tau_z_max_Nm"), "max_tool_torque_on_layer_Nm": m["max_tool_torque_on_layer_Nm"],
            "max_roll_torque_Nm": m["max_roll_torque_Nm"], "drive_impulse_Nms": m.get("drive_impulse_Nms"),
            "turn_error_deg": m["turn_error_deg"], "nontarget_drift_deg": m["nontarget_drift_deg"],
            "j7_lag_max_deg": m["j7_lag_max_deg"], "pen_pad_mm": m.get("pen_pad_mm"),
            "B_target_offset_norm_mm": (float(np.linalg.norm(r["B_target_offset_mm"]))
                                        if r["B_target_offset_mm"] is not None else None),
            "core_in_A_minus_nominal_mm": st["core_in_holder_minus_nominal_mm"] if st else None,
            "residual_before_deg": st["residual_max_deg"] if st else None,
            "windows": win, "trace": trd, "signals": sgd})

    # ---- group summaries ----
    def grp(key):
        g = {}
        for t in table:
            g.setdefault(key(t), []).append(t["core_rot_deg"])
        return {str(k): {"n": len(v), "min": min(v), "max": max(v), "mean": float(np.mean(v))} for k, v in g.items()}

    groups = {
        "by_side": grp(lambda t: t["side"]),
        "by_side_q": grp(lambda t: (t["side"], t["q"])),
        "by_A_posture_q": grp(lambda t: (t["A_posture"], t["q"])),
        "by_hold": grp(lambda t: t["hold"]),
        "by_hold_side": grp(lambda t: (t["hold"], t["side"])),
        "by_world_layer_sense_y": grp(lambda t: ("y", int(np.sign(t["layer_rot_world_deg"][1])))
                                      if t["side"] != "+x" else ("x", int(np.sign(t["layer_rot_world_deg"][0])))),
        "by_tour_position": grp(lambda t: t["pos"]),
    }
    same_pose = [t for t in table if t["A_posture"] == next(x["A_posture"] for x in table if x["edge5"])
                 and t["B_grasp"] == EDGE5[1]]
    e5 = [t["core_rot_deg"] for t in table if t["edge5"]]
    others = sorted((t["core_rot_deg"] for t in table if not t["edge5"]), reverse=True)
    ref = np.array([t["core_rot_deg"] for t in same_pose if not t["edge5"]])
    summary = {
        "n_turns": len(table), "n_edge5": len(e5), "edge5_core_rot_deg": e5,
        "edge5_margin_deg": [CORE_ROT_MOVE_DEG - x for x in e5],
        "next_highest_deg": others[:3],
        "same_A_posture_and_B_grasp": [{k: t[k] for k in ("src", "seed", "hold", "tag", "face", "q", "core_rot_deg")}
                                       for t in same_pose],
        "same_pose_non_edge5_stats": {"n": int(len(ref)), "mean": float(ref.mean()), "sd": float(ref.std(ddof=1)),
                                      "max": float(ref.max())},
        "edge5_z_vs_same_pose": [(x - ref.mean()) / ref.std(ddof=1) for x in e5],
    }
    # drive torque / B load / core translation, same A posture + B grasp, by direction (per quarter turn for impulse)
    def per_dir(sel):
        o = {}
        for t in sel:
            k = "edge5 (q=3)" if t["edge5"] else f"q={t['q']}"
            nq = 2 if t["q"] == 2 else 1
            s, tr_ = t["signals"], t["trace"].get("segments", {})
            roll_dx = (np.array(tr_["roll1"]["dpA_cum_mm"]) - np.array(tr_["roll0"]["dpA_cum_mm"])) if tr_ else None
            o.setdefault(k, []).append({
                "seed": t["seed"], "tag": t["tag"], "face": t["face"], "core_rot_deg": round(t["core_rot_deg"], 3),
                "drive_impulse_per_quarter_Nms": round(t["drive_impulse_Nms"] / nq, 4),
                "roll_tau_z_mean_abs_Nm": round(abs(s.get("roll_tau_z_mean_Nm", np.nan)), 3),
                "roll_tau_xy_absmax_Nm": round(s.get("roll_tau_xy_absmax_Nm", np.nan), 3),
                "roll_f_world_mean_N": s.get("roll_f_world_mean_N"),
                "core_disp_total_mm": round(t["trace"]["dpA_end_norm_mm"], 3),
                "core_disp_grip_window_mm": round(tr_["roll0"]["step_norm_mm"], 3) if tr_ else None,
                "core_disp_roll_window_mm": round(float(np.linalg.norm(roll_dx)), 3) if roll_dx is not None else None,
                "fA_pre_N": t["trace"].get("fA_pre_mean_N"), "fA_roll_min_N": t["trace"].get("fA_roll_min_N")})
        return o

    drive = per_dir(same_pose)
    xs = np.array([x["drive_impulse_per_quarter_Nms"] for k, v in drive.items() if "edge5" not in k for x in v])
    ys = np.array([x["core_rot_deg"] for k, v in drive.items() if "edge5" not in k for x in v])
    xe = [x["drive_impulse_per_quarter_Nms"] for x in drive.get("edge5 (q=3)", [])]
    fit = np.polyfit(xs, ys, 1)
    summary["drive_vs_rot_non_edge5_same_pose"] = {
        "n": int(len(xs)), "pearson_r": float(np.corrcoef(xs, ys)[0, 1]), "slope_deg_per_Nms": float(fit[0]),
        "intercept_deg": float(fit[1]), "edge5_impulse": xe, "linear_prediction_at_edge5_deg": np.polyval(fit, xe).tolist(),
        "note": "INFERENCE aid only: extrapolation beyond the fitted range, n = 8"}
    # usage of edge 5 in the step-3b compiled batch (k = 8) and the step-3a coverage data
    cb = json.load(open(HERE / "results" / "compile_batch_k8_L6.json"))
    e5l = [str(x) for x in EDGE5[:2]] + [str(EDGE5[2])]
    uses = [sum(1 for e in r["unrun_edges"] if [str(x) for x in e[1:]] == e5l and e[0] == "turn") for r in cb["records"]]
    cov = json.load(open(HERE / "results" / "coverage_coax_L6.json"))
    usage = {"compiled_k8_sequences": len(uses), "sequences_using_edge5": int(sum(u > 0 for u in uses)),
             "edge5_uses_histogram": {str(u): uses.count(u) for u in sorted(set(uses))},
             "edge5_turns_total": int(sum(uses)), "turns_total": 6 * len(uses),
             "coverage_greedy_order": cov["greedy_order"], "coverage_exact_k2": cov["exact"]["2"],
             "coverage_exact_k8": cov["exact"]["8"]}
    g2 = g2_moves()
    res = {"label": "FACT (computed from existing records; no simulation); UNSCORED", "trace_cols": TRACE_COLS,
           "postures": {n: q.round(3).tolist() for n, q in POSTURES}, "duplicates_excluded": dups,
           "summary": summary, "groups": groups, "same_pose_by_direction": drive, "edge5_usage": usage,
           "g2_scored_per_move": g2, "turns": table}
    with open(OUT / "edge5_core_rot.json", "w") as fh:
        json.dump(res, fh, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))

    # ---- print ----
    print(f"{len(table)} turns; duplicates excluded: {sum(1 for d in dups if d['identical_move_record'])}/{len(dups)} "
          f"identical")
    hdr = ("src", "seed", "hold", "tag", "face", "q", "side", "A_posture", "rot", "slip", "tauz", "tlay", "terr",
           "|off|")
    print(" | ".join(hdr))
    for t in sorted(table, key=lambda t: -t["core_rot_deg"]):
        print(" | ".join(str(x) for x in (
            t["src"], t["seed"], t["hold"], t["tag"], t["face"], t["q"], t["side"], t["A_posture"],
            f"{t['core_rot_deg']:.3f}", f"{t['core_slip_mm']:.3f}", f"{t['ft_tau_z_max_Nm']:.3f}",
            f"{t['max_tool_torque_on_layer_Nm']:.3f}", f"{t['turn_error_deg']:+.3f}",
            f"{t['B_target_offset_norm_mm']:.2f}" if t["B_target_offset_norm_mm"] is not None else "-")))
    print(json.dumps(summary, indent=1))
    for k, v in groups.items():
        print(k, json.dumps(v))
    print("G2", json.dumps(g2))
    print("postures", {n: q.round(2).tolist() for n, q in POSTURES})
    print("\nSame A posture + B grasp, by direction:")
    for k, v in drive.items():
        for x in v:
            print(k, json.dumps(x))
    print("\nEdge-5 usage:", json.dumps({k: v for k, v in usage.items() if not k.startswith("coverage_greedy")}))
    print("\nTime-resolved core displacement in A's frame (mm, cumulative) and B F/T (tared), same-pose turns:")
    for t in sorted(same_pose, key=lambda t: -t["core_rot_deg"]):
        s = t["trace"].get("segments", {})
        sg = t["signals"]
        print(f"{t['seed']} {t['tag']} {t['face']:3s} rot {t['core_rot_deg']:.3f} | "
              + " ".join(f"{k}:{np.round(v['dpA_cum_mm'], 3).tolist()}" for k, v in s.items()))
        print(f"      fA_pre {t['trace'].get('fA_pre_mean_N')} fA_roll_min {t['trace'].get('fA_roll_min_N')} "
              f"imb {t['trace'].get('fA_roll_imbalance_max_N', 0):.2f} | tau_z mean {sg.get('roll_tau_z_mean_Nm', 0):+.3f}"
              f" tau_xy max {sg.get('roll_tau_xy_absmax_Nm', 0):.3f} mean {sg.get('roll_tau_xy_mean_Nm')} "
              f"f_roll {sg.get('roll_f_world_mean_N')} f_grip {sg.get('grip_f_world_mean_N')}")


if __name__ == "__main__":
    main()
