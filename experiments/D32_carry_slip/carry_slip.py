"""D32: the core's displacement in arm A's grip during carries (reorients). Offline, records only, numpy only.

No simulation: no MuJoCo import, no model build, no physics step. Reads committed records (tour_*.json, trace_*.npz,
compiled plans) and two text sources: the robot MJCF (for a numpy forward kinematics of arm A's chain to
xarm_gripper_base_link) and nothing else. Writes one JSON under experiments/D32_carry_slip/results/.

Definitions (as D31 ledger.py, finding 5):
  p_A(t)  = trace columns 7-9, the core position in A's gripper-base frame (mm), sampled every 10 physics steps.
  D31 metric = max over the carry's phases (C1_park, C2_carry, C3_unpark if present) of |p_A(t) - p_A(first sample of
  C1_park)|. Reproduced here and cross-checked against ledger.py's own value for the D31 rate set (import of ledger.py
  is read-only and used only to obtain the deduplicated set and its values).

Gravity in A's frame: A's commanded joint path during C2_carry is known exactly from the plan (seq_tour.carry /
tour.carry: move_A over the plan's waypoints, CARRY_T = 6 s split evenly, cosine profile per segment, then 1.0 s
hold). R_g(t) = FK(q_cmd(t)); g_A(t) = R_g(t)^T (0, 0, -1). Checked against the trace: FK position vs trace columns
19-21 (gripper-base world position), and independently by the fingertip force balance along the pad normal
(F_A1 - F_A2 against g_A,y, whose slope must be +-(cube weight) if R_g is right).

Usage (WSL, repo root): python -B experiments/D32_carry_slip/carry_slip.py --out experiments/D32_carry_slip/results/carry_slip_2026-12-10.json
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
EXP = REPO / "experiments"
D26, D28 = EXP / "D26_handoff_pilot", EXP / "D28_g4_planner"
ROBOT_XML = REPO / "third_party_cad" / "robot" / "generated" / "xarm7_g2_1305+.xml"

# ---- own copies of executor constants (FACT, read from the code text; cited) -----------------------------------------
CARRY_T = 6.0          # s; D26 tour.py line 58, D28 seq_tour.py line 76
CARRY_HOLD = 1.0       # s; h.step(arm.secs(1.0)) after the waypoints (seq_tour.carry.turn, tour.carry.turn)
TIMESTEP = 0.0005      # s; M1Params.timestep (src/rubiknetic/cube_physics/m1_model.py), copied by two_arm.build
G = 9.81
CUBE_MASS_KG = 26 * 0.0034 + 0.0017   # ASSUMPTION check value: M1Params.cubie_mass x 26 + core inertial (two_arm.build)
G2_MOVE_SLIP_MM = 1.0  # G2 per-move core slip limit (G2 prereg §4.1), for reference only
G2_TOTAL_SLIP_MM = 2.0  # G2 trial total relative to arm A (draft §5.4 says it does not carry over)

# Record folders with carries; roles as D31 ledger.py CATALOG (cited there). 'p185' was not read by D31.
FOLDERS = [
    ("D26_handoff_pilot/pilot_tour", "rate", "D26_pilot"),
    ("D26_handoff_pilot/turn_pilot", "rate", "D26_pilot"),
    ("D26_handoff_pilot/tour_dev", "rate", "D26_dev"),
    ("D26_handoff_pilot/tour_dev3", "rate", "D26_dev"),
    ("D26_handoff_pilot/tour_dev5", "rate", "D26_dev"),
    ("D26_handoff_pilot/tour_dev6", "rate", "D26_dev"),
    ("D26_handoff_pilot/turn_dev3", "rate", "D26_dev"),
    ("D26_handoff_pilot/turn_dev4", "rate", "D26_dev"),
    ("D26_handoff_pilot/tour_dev2", "defect", "D26_dev"),
    ("D26_handoff_pilot/tour_dev4", "defect", "D26_dev"),
    ("D26_handoff_pilot/turn_dev1", "defect", "D26_dev"),
    ("D28_g4_planner/seq_dev/c3", "rate", "D28_dev"),
    ("D28_g4_planner/seq_dev/regress", "rerun", "D28_dev"),
    ("D28_g4_planner/seq_dev/s4_regress", "rerun", "D28_dev"),
    ("D28_g4_planner/seq_dev/p184/regress", "rerun", "D28_dev"),
    ("D28_g4_planner/seq_dev/faults", "fault", "D28_dev"),
    ("D28_g4_planner/seq_dev/faultpilot", "fault", "D28_dev"),
    ("D28_g4_planner/seq_dev/p184_v1", "fault", "D28_dev"),
    ("D28_g4_planner/seq_dev/p184/faults", "fault", "D28_dev"),
    ("D28_g4_planner/seq_dev/p185/regress", "p185_rerun", "D28_p185"),
    ("D28_g4_planner/seq_dev/p185/faults", "p185_fault", "D28_p185"),
]


# ---------------------------------------------------------------------------------------------------------------------
# forward kinematics of arm A (numpy; chain read from the MJCF text)
# ---------------------------------------------------------------------------------------------------------------------
def _quat_mat(q) -> np.ndarray:
    w, x, y, z = np.asarray(q, float) / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                     [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                     [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])


def _axis_angle(axis, a) -> np.ndarray:
    k = np.asarray(axis, float) / np.linalg.norm(axis)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K


def load_chain(path: Path = ROBOT_XML) -> list[dict]:
    """link_base ... link7 -> xarm_gripper_base_link: per body pos, quat and its hinge axis (or None)."""
    root = ET.parse(path).getroot()
    default_axis = "0 0 1"                       # <default class="xarm7"><joint axis="0 0 1" .../>
    for d in root.iter("default"):
        if d.get("class") == "xarm7":
            j = d.find("joint")
            if j is not None and j.get("axis"):
                default_axis = j.get("axis")
    body = next(b for b in root.iter("body") if b.get("name") == "link_base")
    chain = []
    while True:
        j = body.find("joint")
        chain.append({"name": body.get("name"),
                      "pos": np.array([float(v) for v in (body.get("pos") or "0 0 0").split()]),
                      "quat": np.array([float(v) for v in (body.get("quat") or "1 0 0 0").split()]),
                      "axis": None if j is None else np.array([float(v) for v in (j.get("axis") or default_axis).split()]),
                      "jpos": None if j is None else np.array([float(v) for v in (j.get("pos") or "0 0 0").split()])})
        if body.get("name") == "xarm_gripper_base_link":
            break
        nxt = [b for b in body.findall("body") if b.get("name", "").startswith(("link", "xarm_gripper_base_link"))]
        assert len(nxt) == 1, body.get("name")
        body = nxt[0]
    assert sum(c["axis"] is not None for c in chain) == 7
    assert all(c["jpos"] is None or not np.any(c["jpos"]) for c in chain)
    return chain


def fk(chain, q) -> tuple[np.ndarray, np.ndarray]:
    """World pose of xarm_gripper_base_link (arm A's base is the world origin: reach.to_base('A') is the identity)."""
    p, R, k = np.zeros(3), np.eye(3), 0
    for c in chain:
        p = p + R @ c["pos"]
        R = R @ _quat_mat(c["quat"])
        if c["axis"] is not None:
            R = R @ _axis_angle(c["axis"], q[k])
            k += 1
    return p, R


def rot_angle_deg(R) -> float:
    return float(np.degrees(math.acos(max(-1.0, min(1.0, (np.trace(R) - 1) / 2)))))


def rotvec(R) -> np.ndarray:
    a = math.acos(max(-1.0, min(1.0, (np.trace(R) - 1) / 2)))
    if a < 1e-12:
        return np.zeros(3)
    v = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / (2 * math.sin(a))
    return v * a


# ---------------------------------------------------------------------------------------------------------------------
# records
# ---------------------------------------------------------------------------------------------------------------------
def _base(n: str) -> str:
    return n.split("#", 1)[0]


def load_trace(path: Path):
    with np.load(path, allow_pickle=False) as z:
        tr, names = z["tr"].copy(), [str(x) for x in z["phases"]]
    idx = tr[:, 1].astype(int)
    order, span = [], {}
    # phase order by first sample (the trace's phase list is in order of first use as well)
    change = np.nonzero(np.diff(idx))[0] + 1
    starts = np.concatenate([[0], change])
    ends = np.concatenate([change - 1, [len(idx) - 1]])
    for a, b in zip(starts, ends):
        nm = names[idx[a]]
        if nm in span:                                   # a phase name re-entered (should not happen)
            span[nm] = (span[nm][0], int(b))
        else:
            span[nm] = (int(a), int(b))
            order.append(nm)
    return tr, order, span


def carry_waypoints(rec: dict, folder: Path, n_carry: int) -> tuple[list | None, str]:
    """The n-th (1-based) carry's joint waypoints from the record's plan."""
    if rec.get("plan"):
        for cand in (D28 / rec["plan"], folder / rec["plan"], REPO / rec["plan"]):
            if cand.exists():
                plan = json.loads(cand.read_text(encoding="utf-8"))
                cs = [o for o in plan.get("ops", []) if o.get("op") == "carry"]
                if len(cs) >= n_carry and (cs[n_carry - 1].get("plan") or {}).get("chosen"):
                    o = cs[n_carry - 1]
                    return o["plan"]["chosen"]["waypoints"], (f"{cand.relative_to(REPO)} carry op {n_carry}: "
                                                              f"{o['plan']['from']} -> {o['plan']['to']}, "
                                                              f"{o['plan']['chosen']['angle_deg']:.0f} deg")
        return None, f"plan {rec['plan']} not found"
    p = D26 / "results" / "tour_plan.json"           # D26 tour.py: plan['carry'][0] (one carry per tour)
    c = json.loads(p.read_text(encoding="utf-8"))["carry"][0]
    return c["chosen"]["waypoints"], (f"{p.relative_to(REPO)} carry[0]: {c['from']} -> {c['to']}, "
                                      f"{c['chosen']['angle_deg']:.0f} deg")


def q_cmd_path(wps: list, t_rel: np.ndarray) -> np.ndarray:
    """Commanded joints at times t_rel (s) after the start of C2_carry (handoff.Handoff.move_A per segment)."""
    W = np.asarray(wps, float)
    nseg = len(W) - 1
    nstep = int(round((CARRY_T / nseg) / TIMESTEP))
    k = np.clip(np.round(t_rel / TIMESTEP).astype(int), 0, nseg * nstep)
    seg = np.minimum(k // nstep, nseg - 1)
    frac = (k - seg * nstep) / nstep
    frac[k >= nseg * nstep] = 1.0
    s = 0.5 - 0.5 * np.cos(np.pi * frac)
    return W[seg] + s[:, None] * (W[seg + 1] - W[seg])


def spearman(a, b) -> float | None:
    a, b = np.asarray(a, float), np.asarray(b, float)
    ok = np.isfinite(a) & np.isfinite(b)
    if ok.sum() < 4:
        return None
    ra = np.argsort(np.argsort(a[ok])).astype(float)
    rb = np.argsort(np.argsort(b[ok])).astype(float)
    return float(np.corrcoef(ra, rb)[0, 1])


def pearson(a, b) -> float | None:
    a, b = np.asarray(a, float), np.asarray(b, float)
    ok = np.isfinite(a) & np.isfinite(b)
    if ok.sum() < 4 or np.std(a[ok]) == 0 or np.std(b[ok]) == 0:
        return None
    return float(np.corrcoef(a[ok], b[ok])[0, 1])


def _r(x, n=4):
    if x is None:
        return None
    if isinstance(x, (list, tuple, np.ndarray)):
        return [_r(v, n) for v in x]
    return round(float(x), n)


# ---------------------------------------------------------------------------------------------------------------------
# per-carry analysis
# ---------------------------------------------------------------------------------------------------------------------
def analyse_record(chain, folder: Path, role: str, source: str, f: Path) -> list[dict]:
    rec = json.loads(f.read_text(encoding="utf-8"))
    tag = f.stem[len("tour_"):]
    tpath = folder / f"trace_{tag}.npz"
    if not tpath.exists():
        return []
    tr, order, span = load_trace(tpath)
    t = tr[:, 0]
    P = tr[:, 7:10]
    F = tr[:, 3:7]
    pose = rec.get("phase_end_core_pose")
    fault = rec.get("fault")
    fault_op = fault.get("op") if isinstance(fault, dict) else None

    # carries: C1_park occurrences; C2/C3 attach to the current one (as ledger._tour_ops_from_phases)
    carries, cur = [], None
    for nm in order:
        b = _base(nm)
        if b == "C1_park":
            cur = {"phases": [nm]}
            carries.append(cur)
        elif b in ("C2_carry", "C3_unpark") and cur is not None:
            cur["phases"].append(nm)
        elif cur is not None:
            cur = None
    # executed op index of each carry (for fault prefix): count op starts in phase order
    op_starts = []
    seen = set()
    for nm in order:
        b = _base(nm)
        m = re.match(r"^(Z|P1|H[1-6]|BACK|T1|R[1-6])_(\d+)$", b)
        if m:
            key = ("h", m.group(2))
        elif re.match(r"^(Z|TP|TA|TURN|TR)_t\d+\+*$", b):
            key = ("t", b.split("_", 1)[1])
        elif b == "C1_park":
            key = ("c", nm)
        elif b in ("C2_carry", "C3_unpark"):
            continue
        else:
            continue
        if key not in seen:
            seen.add(key)
            op_starts.append((nm, key))
    op_index_of = {}
    for i, (nm, key) in enumerate(op_starts):
        if key[0] == "c":
            op_index_of[nm] = i

    out = []
    for n_carry, c in enumerate(carries, start=1):
        phs = c["phases"]
        c1 = phs[0]
        c2s = [p for p in phs if _base(p) == "C2_carry"]
        c3s = [p for p in phs if _base(p) == "C3_unpark"]
        a0 = span[c1][0]
        p0 = P[a0]
        last = span[phs[-1]][1]
        seg = np.concatenate([np.arange(span[p][0], span[p][1] + 1) for p in phs])
        dn = np.linalg.norm(P[seg] - p0, axis=1)
        row = {"file": str(f.relative_to(REPO)), "role": role, "source": source, "seed": rec.get("seed"),
               "hold": rec.get("hold"), "carry": n_carry, "phases": phs,
               "op_index": op_index_of.get(c1), "fault": None if not fault else fault.get("id", str(fault)),
               "pre_fault": fault_op is None or (op_index_of.get(c1) is not None and op_index_of[c1] < fault_op),
               "complete": bool(c2s) and (span[c2s[-1]][1] - span[c2s[-1]][0]) * 0.005 >= CARRY_T + CARRY_HOLD - 0.05,
               "d31_mm": float(dn.max()),
               "d31_argmax_phase": next(p for p in phs if span[p][0] <= seg[int(dn.argmax())] <= span[p][1]),
               "end_vec_mm": (P[last] - p0).tolist(), "end_mm": float(np.linalg.norm(P[last] - p0))}
        row["c1_vec_mm"] = (P[span[c1][1]] - p0).tolist()
        if c2s:
            c2 = c2s[0]
            b0, b1 = span[c2]
            row["c2_vec_mm"] = (P[b1] - P[b0]).tolist()
            tc2 = t[b0] - 0.0025                      # C2 begins between the last C1 sample and the first C2 sample
            tm = t[b0:b1 + 1] - tc2
            mot = tm <= CARRY_T
            row["c2_motion_vec_mm"] = (P[b0:b1 + 1][mot][-1] - P[b0]).tolist()
            row["c2_hold_vec_mm"] = (P[b1] - P[b0:b1 + 1][mot][-1]).tolist()
            # monotonicity: how much the displacement norm falls back from its maximum within the carry
            row["fallback_from_max_mm"] = float(dn.max() - dn[-1])
            wps, wsrc = carry_waypoints(rec, folder, n_carry)
            row["plan_source"] = wsrc
            if wps is not None:
                # tracking lag of A's impedance controller: the constant delay that best aligns FK(q_cmd(t - lag))
                # with the recorded gripper-base position (grid 0-0.40 s, every 10th sample)
                gp = tr[b0:b1 + 1, 19:22]
                best = (0.0, float("inf"), float("inf"))
                for lag in np.arange(0.0, 0.401, 0.01):
                    qq = q_cmd_path(wps, np.maximum(tm[::10] - lag, 0.0))
                    e = np.linalg.norm(np.array([fk(chain, q)[0] for q in qq]) * 1e3 - gp[::10], axis=1)
                    if e.max() < best[1]:
                        best = (float(lag), float(e.max()), float(np.sqrt(np.mean(e ** 2))))
                lag = best[0]
                qc = q_cmd_path(wps, np.maximum(tm - lag, 0.0))
                ps, Rs = zip(*(fk(chain, q) for q in qc))
                Rs, ps = np.array(Rs), np.array(ps) * 1e3
                gA = np.einsum("nji,j->ni", Rs, np.array([0.0, 0.0, -1.0]))   # R^T (0,0,-1)
                trk = np.linalg.norm(ps - gp, axis=1)
                qc0 = q_cmd_path(wps, tm)
                trk0 = np.linalg.norm(np.array([fk(chain, q)[0] for q in qc0[::10]]) * 1e3 - gp[::10], axis=1)
                row["fk_check"] = {"lag_s": lag, "pos_err_start_mm": float(trk[0]), "pos_err_end_mm": float(trk[-1]),
                                   "pos_err_max_mm": float(trk.max()), "pos_err_rms_mm": float(np.sqrt(np.mean(trk ** 2))),
                                   "pos_err_max_no_lag_mm": float(trk0.max()),
                                   "wp0_vs_trace_mm": float(np.linalg.norm(fk(chain, wps[0])[0] * 1e3 - tr[span[c1][1], 19:22])),
                                   "end_R_vs_wp_last_deg": rot_angle_deg(Rs[-1].T @ fk(chain, wps[-1])[1])}
                # work of gravity on the core's displacement in A's frame: W = sum dp . g (mm, per unit weight).
                # A passive, gravity-driven settling can only lower the cube in the gripper's frame: W >= 0.
                dpi = np.diff(P[b0:b1 + 1], axis=0)
                gm = 0.5 * (gA[1:] + gA[:-1])
                row["gravity_work_mm"] = {"total": float((dpi * gm).sum()), "x": float((dpi[:, 0] * gm[:, 0]).sum()),
                                          "y": float((dpi[:, 1] * gm[:, 1]).sum()),
                                          "z": float((dpi[:, 2] * gm[:, 2]).sum()),
                                          "path_mm": float(np.linalg.norm(dpi, axis=1).sum())}
                # z (approach axis) during the motion: linear in time?
                zz = P[b0:b1 + 1, 2][mot] - P[b0, 2]
                A_ = np.column_stack([tm[mot], np.ones(mot.sum())])
                cz, *_ = np.linalg.lstsq(A_, zz, rcond=None)
                rz = zz - A_ @ cz
                row["z_motion"] = {"rate_mm_per_s": float(cz[0]),
                                   "r2_linear_in_time": float(1 - (rz @ rz) / max(((zz - zz.mean()) ** 2).sum(), 1e-12)),
                                   "gz_min": float(gA[:, 2].min()), "gz_max": float(gA[:, 2].max())}
                g0, g1 = gA[0], gA[-1]
                row["gA_start"], row["gA_end"] = g0.tolist(), g1.tolist()
                row["gravity_turn_in_A_deg"] = float(np.degrees(math.acos(np.clip(g0 @ g1, -1, 1))))
                row["approach_vs_down_deg_start"] = float(np.degrees(math.acos(np.clip(g0[2], -1, 1))))
                row["approach_vs_down_deg_end"] = float(np.degrees(math.acos(np.clip(g1[2], -1, 1))))
                row["carry_rotation_deg"] = rot_angle_deg(Rs[-1] @ Rs[0].T)
                dt = np.diff(tm, prepend=tm[0])
                # time integral of the gravity load during the motion and over the whole C2 (creep model input)
                row["int_gA_motion_s"] = (gA[mot] * dt[mot, None]).sum(axis=0).tolist()
                row["int_gA_c2_s"] = (gA * dt[:, None]).sum(axis=0).tolist()
                # tangential (pad-plane x,z) load path length: integral |d g_xz|
                row["gxz_path"] = float(np.linalg.norm(np.diff(gA[:, [0, 2]], axis=0), axis=1).sum())
                # force balance along the pad normal (A alone holds; B's tip forces zero)
                dF = F[b0:b1 + 1, 0] - F[b0:b1 + 1, 1]
                A_ = np.column_stack([gA[:, 1], np.ones(len(dF))])
                coef, *_ = np.linalg.lstsq(A_, dF, rcond=None)
                res = dF - A_ @ coef
                row["force_balance"] = {"slope_N": float(coef[0]), "offset_N": float(coef[1]),
                                        "r": pearson(gA[:, 1], dF), "resid_rms_N": float(np.sqrt(np.mean(res ** 2))),
                                        "B_tip_force_max_N": float(np.abs(F[b0:b1 + 1, 2:4]).max())}
                # time-resolved: p(t) - p(C2 start) vs elastic (g - g0) and creep (cumulative integral) models
                dp = P[b0:b1 + 1] - P[b0]
                dg = gA - g0
                ig = np.cumsum(gA * dt[:, None], axis=0)
                tv = {}
                for ax, k in (("x", 0), ("y", 1), ("z", 2)):
                    tv[ax] = {"r_elastic": pearson(dg[:, k], dp[:, k]), "r_creep": pearson(ig[:, k], dp[:, k])}
                row["time_resolved"] = tv
                row["_series"] = {"dp": dp, "dg": dg, "ig": ig, "g": gA, "t": tm}
            row["forces_N"] = {"A1_A2_c1_start": F[a0, :2].tolist(), "A1_A2_c2_end": F[b1, :2].tolist(),
                               "sum_min_c2": float((F[b0:b1 + 1, 0] + F[b0:b1 + 1, 1]).min()),
                               "sum_max_c2": float((F[b0:b1 + 1, 0] + F[b0:b1 + 1, 1]).max())}
            row["apA_rad"] = {"c1_start": float(tr[a0, 17]), "c2_end": float(tr[b1, 17]),
                              "change": float(tr[b1, 17] - tr[a0, 17])}
        if c3s:
            row["c3_vec_mm"] = (P[span[c3s[-1]][1]] - P[span[c3s[0]][0]]).tolist()
        # static drift rates where A does not move (C1 and C3; and the last 0.5 s of C2's hold)
        row["c1_drift_mm"] = float(np.linalg.norm(P[span[c1][1]] - P[span[c1][0]]))
        # ---- after the carry: persistence while A still holds -------------------------------------------------
        k_last = order.index(phs[-1])
        nxt = order[k_last + 1:]
        after = {"next_phases": nxt[:3]}
        # first sample at which B touches the cube (B tip forces > 0.5 N) or the next carry starts
        rest = np.arange(last + 1, len(t))
        if len(rest):
            bt = np.nonzero(np.abs(F[rest, 2:4]).max(axis=1) > 0.5)[0]
            nc = [span[p][0] for p in nxt if _base(p) == "C1_park"]
            stop = min([rest[bt[0]] if len(bt) else len(t)] + nc)
            if stop > last + 1:
                after["before_B_touch_or_next_carry_vec_mm"] = (P[stop - 1] - P[last]).tolist()
                after["window_s"] = float(t[stop - 1] - t[last])
                after["ended_by"] = ("next carry" if nc and stop == nc[0] else "B touch" if len(bt) else "record end")
            # A's release of this holding segment: first H4_k after the carry
            h4 = [p for p in nxt if re.match(r"^H4_\d+$", _base(p))]
            if h4:
                e = span[h4[0]][0] - 1
                after["before_A_release_vec_mm"] = (P[e] - P[last]).tolist()
                after["A_release_phase"] = h4[0]
        row["after"] = after
        # ---- P-185 rotation of the core in A's frame across the carry ----------------------------------------
        if isinstance(pose, dict):
            prev = order[order.index(c1) - 1] if order.index(c1) > 0 else None
            if prev in pose and phs[-1] in pose:
                Ra, Rb = np.array(pose[prev]["A"]["R"]), np.array(pose[phs[-1]]["A"]["R"])
                pa, pb = np.array(pose[prev]["A"]["p_mm"]), np.array(pose[phs[-1]]["A"]["p_mm"])
                dR = Rb @ Ra.T                          # rotation of the core expressed in A's frame
                w = rotvec(dR)
                row["p185"] = {"from_phase_end": prev, "to_phase_end": phs[-1],
                               "rot_deg": float(np.degrees(np.linalg.norm(w))),
                               "rotvec_A_deg": np.degrees(w).tolist(), "trans_vec_mm": (pb - pa).tolist(),
                               "trans_mm": float(np.linalg.norm(pb - pa))}
                per = []
                for p in phs:
                    if p in pose:
                        per.append({"phase_end": p, "rot_deg_from_start":
                                    rot_angle_deg(np.array(pose[p]["A"]["R"]) @ Ra.T),
                                    "trans_mm_from_start": float(np.linalg.norm(np.array(pose[p]["A"]["p_mm"]) - pa))})
                row["p185"]["per_phase"] = per
        # ---- consequences: next b_receive and next turn ------------------------------------------------------
        cons = {}
        hk = next((int(m.group(1)) for p in nxt for m in [re.match(r"^(?:P1|H1)_(\d+)$", _base(p))] if m), None)
        if hk is not None:
            hl = (rec.get("handoff_logs") or {}).get(str(hk)) or {}
            cons["handoff_k"] = hk
            cons["B_target_offset_mm"] = hl.get("B_target_offset_mm")
            cons["fuse"] = hl.get("fuse")
            od = [o for o in rec.get("online_decisions") or [] if _base(o.get("phase", "")) == f"H2_{hk}"
                  and o.get("rule") == "A2"]
            if od:
                o = od[-1]
                lo, hi = o["band"]
                cons["A2_aperture_end_mm"] = o["aperture_end_mm"]
                cons["A2_margin_mm"] = float(min(o["aperture_end_mm"] - lo, hi - o["aperture_end_mm"]))
                cons["A2_attempts"] = len(od)
            # handoff pose change vs the receiver (B), trace translation (HD §6.4 instants, as handoff_pose.py)
            h2 = [p for p in order if re.match(rf"^H2_{hk}(#\d+)?$", p)]
            h6 = [p for p in order if p == f"H6_{hk}"]
            if h2 and h6:
                cons["handoff_B_frame_mm"] = float(np.linalg.norm(tr[span[h6[0]][1], 10:13] - tr[span[h2[-1]][1], 10:13]))
        # the stage logs (seq_tour/tour mark_stage): robot's cube estimate error after the carry and after recentre
        st = rec.get("stages") or []
        tc_end = float(t[last])
        post = [s for s in st if s.get("k") == "carry" and abs(s.get("t", -1) - tc_end) < 0.05]
        if post:
            cons["stage_after_carry"] = {k: post[0].get(k) for k in ("estimate_minus_core_mm",
                                                                       "core_in_holder_minus_nominal_mm",
                                                                       "core_world_minus_C_mm")}
        if hk is not None:
            zs = [s for s in st if s.get("k") == f"z{hk}"]
            if zs:
                cons["stage_after_recentre"] = {k: zs[0].get(k) for k in ("estimate_minus_core_mm",
                                                                            "core_world_minus_C_mm")}
        nt = next((p for p in nxt if _base(p).startswith("TURN_")), None)
        if nt:
            ttag = _base(nt).split("_", 1)[1]
            tl = (rec.get("turn_logs") or {})
            mv = (tl.get(ttag) or tl.get(ttag[1:]) or {}).get("move") or {}
            cons["next_turn"] = {"tag": ttag, **{k: mv.get(k) for k in ("move", "grasp_err_mm", "core_slip_mm",
                                                                         "core_rot_deg", "turn_error_deg")}}
            # ops between the carry and that turn
            cons["next_turn"]["handoffs_between"] = len({_base(p).split("_")[-1] for p in nxt[:nxt.index(nt)]
                                                         if re.match(r"^(P1|H\d|T1|R\d)_\d+$", _base(p))})
        row["consequences"] = cons
        out.append(row)

    # ---- A's holding segments that contain carries (D8 reporting unit): from the end of A's close (R2_k) or the
    # first trace sample, to the last sample before A's release (H4_k) or the record end ---------------------------
    segs = []
    bounds = [0] + [span[p][1] for p in order if re.match(r"^R2_\d+(#\d+)?$", p)]
    rel = [span[p][0] for p in order if re.match(r"^H4_\d+$", _base(p))]
    for s0 in sorted(set(bounds)):
        ends = [r for r in rel if r > s0]
        e = (ends[0] - 1) if ends else len(t) - 1
        cs = [r for r in out if s0 <= span[r["phases"][0]][0] <= e]
        if not cs:
            continue
        d = np.linalg.norm(P[s0:e + 1] - P[s0], axis=1)
        segs.append({"file": str(f.relative_to(REPO)), "start_t": float(t[s0]), "end_t": float(t[e]),
                     "carries": [r["carry"] for r in cs], "net_mm": float(d[-1]), "max_mm": float(d.max()),
                     "net_vec_mm": (P[e] - P[s0]).tolist(),
                     "sum_carry_end_vec_mm": np.sum([r["end_vec_mm"] for r in cs], axis=0).tolist()})
    for r in out:
        r["_segments"] = segs
    return out


# ---------------------------------------------------------------------------------------------------------------------
# D31 reproduction (ledger.py imported read-only for its deduplicated set and values)
# ---------------------------------------------------------------------------------------------------------------------
def d31_set() -> list[tuple[str, float, str]]:
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("d31_ledger", EXP / "D31_rl_qualification" / "ledger.py")
    L = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L)
    items = []
    for ent in L.CATALOG:
        if ent["kind"] == "tour" and ent["role"] in ("rate", "rerun"):
            items += L.read_entry(ent)
    pairs, _ = L.dedup(items)
    out = []
    for item, o in pairs:
        if o["skill"] == "reorient" and item["role"] == "rate" and item["source"] in ("D26_pilot", "D26_dev", "D28_dev"):
            out.append((item["file"].replace("\\", "/"), o.get("slip_mm"), item["source"], bool(o.get("excluded_edge"))))
    return out


# ---------------------------------------------------------------------------------------------------------------------
# hypothesis fits
# ---------------------------------------------------------------------------------------------------------------------
def fit_through_origin(X: np.ndarray, Y: np.ndarray) -> dict:
    """Y (n x k) ~ c * X (scalar c, shared over axes). R^2 relative to zero (no intercept)."""
    x, y = X.ravel(), Y.ravel()
    c = float(x @ y / (x @ x)) if x @ x > 0 else float("nan")
    res = y - c * x
    return {"c": c, "r2_vs_zero": float(1 - (res @ res) / (y @ y)), "rms_resid": float(np.sqrt(np.mean(res ** 2)))}


def cosines(A: np.ndarray, B: np.ndarray) -> list[float]:
    out = []
    for a, b in zip(A, B):
        na, nb = np.linalg.norm(a), np.linalg.norm(b)
        out.append(float(a @ b / (na * nb)) if na > 0 and nb > 0 else float("nan"))
    return out


def hypothesis_block(rows: list[dict], label: str) -> dict:
    rs = [r for r in rows if "gA_start" in r]
    if len(rs) < 3:
        return {"label": label, "n": len(rs)}
    dp = np.array([r["c2_vec_mm"] for r in rs])
    g0 = np.array([r["gA_start"] for r in rs])
    g1 = np.array([r["gA_end"] for r in rs])
    igm = np.array([r["int_gA_motion_s"] for r in rs])
    xz = [0, 2]
    blk = {"label": label, "n": len(rs)}
    models = {"elastic: dp ~ c (g_end - g_start)": g1 - g0,
              "end load: dp ~ c g_end": g1,
              "creep: dp ~ c * integral of g over the motion": igm}
    for name, X in models.items():
        f = fit_through_origin(X[:, xz], dp[:, xz])
        cs = cosines(dp[:, xz], X[:, xz])
        f["cos_dp_model_xz"] = {"median": float(np.nanmedian(cs)), "min": float(np.nanmin(cs)),
                                "n_positive": int(np.sum(np.array(cs) > 0))}
        if "elastic" in name:
            f["implied_tangential_stiffness_N_per_mm"] = (CUBE_MASS_KG * G / f["c"]) if f["c"] else None
        blk[name] = f
    # magnitude vs sin of the gravity turn (sign-free)
    mag = np.linalg.norm(dp[:, xz], axis=1)
    blk["spearman_mag_vs_|dg_xz|"] = spearman(mag, np.linalg.norm((g1 - g0)[:, xz], axis=1))
    blk["spearman_mag_vs_gravity_turn_deg"] = spearman(mag, [r["gravity_turn_in_A_deg"] for r in rs])
    blk["spearman_mag_vs_gxz_path"] = spearman(mag, [r["gxz_path"] for r in rs])
    blk["spearman_mag_vs_|int_g_xz|"] = spearman(mag, np.linalg.norm(igm[:, xz], axis=1))
    # pad-normal axis y: elastic (normal pad compliance) check
    blk["y_axis"] = {"dp_y_abs_max_mm": float(np.abs(dp[:, 1]).max()),
                     "pearson_dp_y_vs_dg_y": pearson(dp[:, 1], (g1 - g0)[:, 1])}
    # time-resolved: pooled within-carry correlations
    tvx = {ax: {"r_elastic_median": float(np.nanmedian([r["time_resolved"][ax]["r_elastic"] or np.nan for r in rs])),
                "r_creep_median": float(np.nanmedian([r["time_resolved"][ax]["r_creep"] or np.nan for r in rs]))}
           for ax in ("x", "z")}
    blk["time_resolved"] = tvx
    return blk


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    chain = load_chain()
    rows = []
    for rel, role, source in FOLDERS:
        d = EXP / rel
        if not d.exists():
            continue
        for f in sorted(d.glob("tour_*.json")):
            if f.name == "tour_summary.json":
                continue
            rows += analyse_record(chain, d, role, source, f)

    # ---- D31 reproduction ---------------------------------------------------------------------------------------
    d31 = d31_set()
    by_file = {}
    for r in rows:
        by_file.setdefault(r["file"].replace("\\", "/"), []).append(r)
    repro = []
    for fpath, slip, src, x6 in d31:
        cands = by_file.get(fpath, [])
        hit = [r for r in cands if slip is not None and abs(r["d31_mm"] - slip) < 1e-9]
        for r in hit:
            r["d31_rate_set"] = True
            r["d31_source"] = src
            r["excluded_edge6"] = x6
        repro.append({"file": fpath, "ledger_slip_mm": slip, "matched": bool(hit),
                      "carry": hit[0]["carry"] if hit else None})
    rate = [r for r in rows if r.get("d31_rate_set")]
    d31_vals = np.array([r["d31_mm"] for r in rate])
    reproduction = {"n_ledger": len(d31), "n_matched": int(sum(x["matched"] for x in repro)),
                    "min_mm": float(d31_vals.min()), "max_mm": float(d31_vals.max()),
                    "n_over_1mm": int((d31_vals > 1.0).sum()),
                    "by_source": {s: {"n": int(sum(r["d31_source"] == s for r in rate)),
                                      "min": float(min(r["d31_mm"] for r in rate if r["d31_source"] == s)),
                                      "max": float(max(r["d31_mm"] for r in rate if r["d31_source"] == s))}
                                  for s in ("D26_pilot", "D26_dev", "D28_dev")},
                    "unmatched": [x for x in repro if not x["matched"]]}

    # ---- decomposition summaries (rate set) ------------------------------------------------------------------------
    def stat(vals):
        v = np.array([x for x in vals if x is not None and np.isfinite(x)], float)
        return None if not len(v) else {"n": int(len(v)), "min": float(v.min()), "median": float(np.median(v)),
                                         "max": float(v.max())}
    comp = {}
    for lab, sel in (("rate_set", rate), ("rate_set_allowed_edges", [r for r in rate if not r.get("excluded_edge6")])):
        comp[lab] = {
            "d31_mm": stat([r["d31_mm"] for r in sel]),
            "end_of_carry_mm": stat([r["end_mm"] for r in sel]),
            "d31_minus_end_mm (fallback from the maximum)": stat([r["d31_mm"] - r["end_mm"] for r in sel]),
            "c1_mm (A static, B parks)": stat([np.linalg.norm(r["c1_vec_mm"]) for r in sel]),
            "c2_motion_mm": stat([np.linalg.norm(r["c2_motion_vec_mm"]) for r in sel if "c2_motion_vec_mm" in r]),
            "c2_hold_1s_mm": stat([np.linalg.norm(r["c2_hold_vec_mm"]) for r in sel if "c2_hold_vec_mm" in r]),
            "c3_mm (A static, B unparks)": stat([np.linalg.norm(r["c3_vec_mm"]) for r in sel if "c3_vec_mm" in r]),
            "abs_x_mm": stat([abs(r["end_vec_mm"][0]) for r in sel]),
            "abs_y_mm": stat([abs(r["end_vec_mm"][1]) for r in sel]),
            "abs_z_mm": stat([abs(r["end_vec_mm"][2]) for r in sel]),
            "after_carry_until_B_touch_mm": stat([np.linalg.norm(r["after"]["before_B_touch_or_next_carry_vec_mm"])
                                                  for r in sel if "before_B_touch_or_next_carry_vec_mm" in r["after"]]),
            "after_carry_until_A_release_mm": stat([np.linalg.norm(r["after"]["before_A_release_vec_mm"])
                                                    for r in sel if "before_A_release_vec_mm" in r["after"]]),
            "gravity_turn_in_A_deg": stat([r.get("gravity_turn_in_A_deg") for r in sel]),
            "apA_change_rad": stat([r["apA_rad"]["change"] for r in sel if "apA_rad" in r]),
            "grip_sum_min_c2_N": stat([r["forces_N"]["sum_min_c2"] for r in sel if "forces_N" in r]),
            "fk_pos_err_max_mm": stat([r["fk_check"]["pos_err_max_mm"] for r in sel if "fk_check" in r]),
            "fk_pos_err_end_mm": stat([r["fk_check"]["pos_err_end_mm"] for r in sel if "fk_check" in r]),
            "fk_wp0_vs_trace_mm": stat([r["fk_check"]["wp0_vs_trace_mm"] for r in sel if "fk_check" in r]),
            "force_balance_slope_N": stat([r["force_balance"]["slope_N"] for r in sel if "force_balance" in r]),
            "force_balance_r": stat([r["force_balance"]["r"] for r in sel if "force_balance" in r]),
        }
        comp[lab].update({
            "fk_lag_s": stat([r["fk_check"]["lag_s"] for r in sel if "fk_check" in r]),
            "fk_pos_err_max_lagged_mm": stat([r["fk_check"]["pos_err_max_mm"] for r in sel if "fk_check" in r]),
            "fk_pos_err_max_no_lag_mm": stat([r["fk_check"]["pos_err_max_no_lag_mm"] for r in sel if "fk_check" in r]),
            "gravity_work_total_mm": stat([r["gravity_work_mm"]["total"] for r in sel if "gravity_work_mm" in r]),
            "n_gravity_work_negative": int(sum(r["gravity_work_mm"]["total"] < 0 for r in sel if "gravity_work_mm" in r)),
            "gravity_work_x_mm": stat([r["gravity_work_mm"]["x"] for r in sel if "gravity_work_mm" in r]),
            "gravity_work_z_mm": stat([r["gravity_work_mm"]["z"] for r in sel if "gravity_work_mm" in r]),
            "n_end_z_positive": int(sum(r["end_vec_mm"][2] > 0 for r in sel)),
            "end_z_mm": stat([r["end_vec_mm"][2] for r in sel]),
            "z_rate_mm_per_s": stat([r["z_motion"]["rate_mm_per_s"] for r in sel if "z_motion" in r]),
            "z_r2_linear_in_time": stat([r["z_motion"]["r2_linear_in_time"] for r in sel if "z_motion" in r]),
            "n_z_grew_while_gz_never_positive": int(sum(r["end_vec_mm"][2] > 0.3 and r["z_motion"]["gz_max"] <= 0.01
                                                        for r in sel if "z_motion" in r)),
        })
    comp["cube_weight_N_assumed"] = CUBE_MASS_KG * G
    allc_ = [r for r in rows if r.get("complete") and r["role"] != "defect" and r.get("pre_fault", True)]
    comp["all_complete_prefault"] = {
        "n": len(allc_), "d31_mm": stat([r["d31_mm"] for r in allc_]),
        "n_end_z_positive": int(sum(r["end_vec_mm"][2] > 0 for r in allc_)),
        "n_gravity_work_negative": int(sum(r["gravity_work_mm"]["total"] < 0 for r in allc_ if "gravity_work_mm" in r)),
        "force_balance_slope_N": stat([r["force_balance"]["slope_N"] for r in allc_ if "force_balance" in r]),
        "c1_mm": stat([np.linalg.norm(r["c1_vec_mm"]) for r in allc_]),
        # fault records excluded here: in TF5 the injected fault acts in the handoff right after the carry
        "after_carry_until_B_touch_mm_nonfault": stat([np.linalg.norm(r["after"]["before_B_touch_or_next_carry_vec_mm"])
                                                       for r in allc_ if "before_B_touch_or_next_carry_vec_mm" in r["after"]
                                                       and "fault" not in r["role"]]),
        "n_nonfault": int(sum("fault" not in r["role"] for r in allc_))}

    # ---- hypotheses -----------------------------------------------------------------------------------------------
    ok = [r for r in rows if r.get("complete") and r["role"] not in ("defect",) and r.get("pre_fault", True)]
    uniq, seenk = [], set()
    for r in sorted(ok, key=lambda r: (r["role"] != "rate", r["file"])):
        k = (r["seed"], r["hold"], r.get("plan_source"), r["carry"])
        if k not in seenk:
            seenk.add(k)
            uniq.append(r)
    hyp = {"rate_set": hypothesis_block([r for r in rate if r.get("complete")], "D31 rate set (23)"),
           "rate_D28_only": hypothesis_block([r for r in rate if r["source"] == "D28_dev"], "D31 rate set, D28 only"),
           "all_unique_complete_prefault": hypothesis_block(uniq, "all records, complete carries before any fault, "
                                                                  "one per (seed, hold, plan carry)")}

    # ---- consequences --------------------------------------------------------------------------------------------
    def cons_tab(sel):
        tab = []
        for r in sel:
            c = r["consequences"]
            tab.append({"file": r["file"], "carry": r["carry"], "d31_mm": r["d31_mm"], "end_mm": r["end_mm"],
                        "end_vec_mm": r["end_vec_mm"], "handoff_k": c.get("handoff_k"),
                        "B_target_offset_mm": c.get("B_target_offset_mm"),
                        "fuse_new_minus_old_mm": (c.get("fuse") or {}).get("new_minus_old_mm"),
                        "fuse_pad_nominal_minus_giver_mm": (c.get("fuse") or {}).get("pad_nominal_minus_giver_mm"),
                        "A2_margin_mm": c.get("A2_margin_mm"), "A2_attempts": c.get("A2_attempts"),
                        "handoff_B_frame_mm": c.get("handoff_B_frame_mm"),
                        "estimate_minus_core_after_carry_mm": (c.get("stage_after_carry") or {}).get("estimate_minus_core_mm"),
                        "estimate_minus_core_after_recentre_mm": (c.get("stage_after_recentre") or {}).get("estimate_minus_core_mm"),
                        "core_world_minus_C_after_recentre_mm": (c.get("stage_after_recentre") or {}).get("core_world_minus_C_mm"),
                        "next_turn": c.get("next_turn")})
        return tab
    ctab = cons_tab(rate)
    nrm = lambda v: float(np.linalg.norm(v)) if v is not None else np.nan  # noqa: E731
    ends = [x["end_mm"] for x in ctab]
    corr = {
        "spearman_end_vs_|estimate_minus_core_after_carry|": spearman(ends, [nrm(x["estimate_minus_core_after_carry_mm"]) for x in ctab]),
        "spearman_end_vs_|estimate_minus_core_after_recentre|": spearman(ends, [nrm(x["estimate_minus_core_after_recentre_mm"]) for x in ctab]),
        "spearman_end_vs_|B_target_offset|": spearman(ends, [nrm(x["B_target_offset_mm"]) for x in ctab]),
        "spearman_end_vs_|fuse_update|": spearman(ends, [nrm(x["fuse_new_minus_old_mm"]) for x in ctab]),
        "spearman_end_vs_A2_margin": spearman(ends, [x["A2_margin_mm"] if x["A2_margin_mm"] is not None else np.nan for x in ctab]),
        "spearman_end_vs_handoff_B_frame": spearman(ends, [x["handoff_B_frame_mm"] if x["handoff_B_frame_mm"] is not None else np.nan for x in ctab]),
        "spearman_end_vs_next_turn_core_rot": spearman(ends, [(x["next_turn"] or {}).get("core_rot_deg") or np.nan for x in ctab]),
        "spearman_end_vs_next_turn_grasp_err": spearman(ends, [(x["next_turn"] or {}).get("grasp_err_mm") or np.nan for x in ctab]),
        "spearman_end_vs_next_turn_core_slip": spearman(ends, [(x["next_turn"] or {}).get("core_slip_mm") or np.nan for x in ctab]),
        "n_with_next_turn": int(sum(1 for x in ctab if (x["next_turn"] or {}).get("core_rot_deg") is not None)),
        "n_with_estimate": int(sum(1 for x in ctab if x["estimate_minus_core_after_carry_mm"] is not None)),
    }
    d28t = [x for x in ctab if "D28" in x["file"]]
    e28 = [x["end_mm"] for x in d28t]
    corr["within_D28_only"] = {
        "n": len(d28t),
        "spearman_end_vs_next_turn_core_rot": spearman(e28, [(x["next_turn"] or {}).get("core_rot_deg") or np.nan for x in d28t]),
        "spearman_end_vs_next_turn_grasp_err": spearman(e28, [(x["next_turn"] or {}).get("grasp_err_mm") or np.nan for x in d28t]),
        "spearman_end_vs_A2_margin": spearman(e28, [x["A2_margin_mm"] if x["A2_margin_mm"] is not None else np.nan for x in d28t]),
        "spearman_end_vs_|fuse_update|": spearman(e28, [nrm(x["fuse_new_minus_old_mm"]) for x in d28t])}
    d26t = [x for x in ctab if "D26" in x["file"]]
    corr["within_D26_only"] = {
        "n": len(d26t),
        "spearman_end_vs_next_turn_core_rot": spearman([x["end_mm"] for x in d26t], [(x["next_turn"] or {}).get("core_rot_deg") or np.nan for x in d26t]),
        "spearman_end_vs_A2_margin": spearman([x["end_mm"] for x in d26t], [x["A2_margin_mm"] if x["A2_margin_mm"] is not None else np.nan for x in d26t])}
    corr["A2_margin_mm_all"] = stat([x["A2_margin_mm"] for x in ctab if x["A2_margin_mm"] is not None])
    corr["A2_attempts_max"] = max((x["A2_attempts"] or 0) for x in ctab)
    corr["handoff_B_frame_mm_all"] = stat([x["handoff_B_frame_mm"] for x in ctab if x["handoff_B_frame_mm"] is not None])
    # largest turn core rotations in the D28 rate records and their preceding carry
    big = []
    for fpath in sorted({r["file"] for r in rate if r["source"] == "D28_dev"}):
        rec = json.loads((REPO / fpath).read_text(encoding="utf-8"))
        for ttag, tl in (rec.get("turn_logs") or {}).items():
            mv = tl.get("move") or {}
            prev = [r for r in rate if r["file"] == fpath and (r["consequences"].get("next_turn") or {}).get("tag") == ttag]
            big.append({"file": fpath, "turn": ttag, "move": mv.get("move"), "core_rot_deg": mv.get("core_rot_deg"),
                        "core_slip_mm": mv.get("core_slip_mm"), "grasp_err_mm": mv.get("grasp_err_mm"),
                        "preceded_by_carry": [p["carry"] for p in prev],
                        "preceding_carry_end_mm": [p["end_mm"] for p in prev]})
    big.sort(key=lambda x: -(x["core_rot_deg"] or 0))
    corr["D28_turns_core_rot_after_carry"] = stat([x["core_rot_deg"] for x in big if x["preceded_by_carry"]])
    corr["D28_turns_core_rot_not_after_carry"] = stat([x["core_rot_deg"] for x in big if not x["preceded_by_carry"]])

    # ---- holding segments (D8 unit) -----------------------------------------------------------------------------
    segs, seen_s = [], set()
    for r in rate:
        for s in r["_segments"]:
            k = (s["file"], s["start_t"])
            if k not in seen_s:
                seen_s.add(k)
                segs.append(s)
    seg_stat = {"n": len(segs), "max_mm": stat([s["max_mm"] for s in segs]), "net_mm": stat([s["net_mm"] for s in segs]),
                "over_G2_total_2mm": [s for s in segs if s["max_mm"] > G2_TOTAL_SLIP_MM]}

    # ---- P-185 rotation ----------------------------------------------------------------------------------------------
    p185 = [{"file": r["file"], "carry": r["carry"], "d31_mm": r["d31_mm"], "end_vec_mm": r["end_vec_mm"],
             **r["p185"]} for r in rows if "p185" in r]

    # ---- limit candidates (PROPOSAL inputs) --------------------------------------------------------------------------
    allowed = [r for r in rate if not r.get("excluded_edge6")]
    allc = [r for r in ok]
    lim = {"rate_allowed_max_d31_mm": float(max(r["d31_mm"] for r in allowed)),
           "rate_all_max_d31_mm": float(max(r["d31_mm"] for r in rate)),
           "all_complete_prefault_max_d31_mm": float(max(r["d31_mm"] for r in allc)),
           "all_complete_prefault_n": len(allc),
           "rate_allowed_max_segment_mm": float(max(s["max_mm"] for s in segs)),
           "per_axis_max_abs_end_mm": {ax: float(max(abs(r["end_vec_mm"][k]) for r in allc))
                                       for ax, k in (("x", 0), ("y", 1), ("z", 2))}}

    for r in rows:
        r.pop("_series", None)
        r.pop("_segments", None)
    out = {"meta": {"script": "experiments/D32_carry_slip/carry_slip.py", "robot_xml": str(ROBOT_XML.relative_to(REPO)),
                    "folders": FOLDERS, "constants": {"CARRY_T": CARRY_T, "CARRY_HOLD": CARRY_HOLD,
                                                      "TIMESTEP": TIMESTEP, "cube_mass_kg_assumed": CUBE_MASS_KG},
                    "n_carries_all_records": len(rows)},
           "d31_reproduction": reproduction, "decomposition": comp, "hypotheses": hyp,
           "consequences": {"table_rate_set": ctab, "correlations": corr, "turns_by_core_rotation_D28_rate": big},
           "holding_segments_rate_set": {"stats": seg_stat, "segments": segs},
           "p185_rotation": p185, "limit_inputs": lim, "carries": rows}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)),
                           encoding="utf-8")
    print(json.dumps({"d31_reproduction": reproduction, "limit_inputs": lim}, indent=1))


if __name__ == "__main__":
    main()
