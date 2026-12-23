"""D51 (UNSCORED, diagnostic): pre-stated checks on the PR2 replays (replay_pr2.py presets Q2, Q2c, Q1, Q1c, Q4).

Written BEFORE any PR2 replay ran (2026-12-19, while the pilot was still running); the predictions below are fixed
here so that the replays can falsify them. Reads out/<tag>/{summary.json, audit.npz} (D41 audit format: per-step
rows, column slices in summary.json["columns"]; contact table; per-layer yaw along A's approach axis) and the PR2
record of the same trial (read only), and writes out/<tag>/d51_checks.json.

Checks common to every preset (validity; any failure voids the replay's conclusions):
  V1  trace and monitor signals bit-identical to the pilot record over the replayed prefix; no module differs from
      2276c24; no exception; AuditedSim violations empty.
  V2  the core's residual rotation in A's gripper frame at the end of each phase in the window agrees with the
      record's phase_end_core_pose to 0.05 deg (both are exact; A frame = gripper base in both).

Q2 / Q2c (B receive, straddle; aperture at A2):
  P2a (diagonal contact; REPORTED, not a falsifier): over the last 0.2 s of H2, the fn-weighted contact centroid of
      pad B0 and of pad B1 along B's x axis relative to the core centre; a = (x_B0 - x_B1) / 2. The smoke test on a
      copy of D41's R1 (s28148 k7, after the close, misalignment 1.17 deg) gave x = +8.8 / -9.2 mm, a = 9.0 mm: a
      pad-geometry offset dominates a, so no threshold was fixable in advance. Reported: a(Q2), a(Q2c) and
      (a(Q2) - a(Q2c)) / (3.40 - 2.27 deg).
  P2b (rigid vs twisted layers): the two layers B straddles (layers 0 and +1 along A's approach axis; A's approach
      axis is antiparallel to B's at these receives) have mean yaw within 0.5 deg of each other at the end of H1_7 and
      of H2_7 -> "rigid" (whole-cube misalignment relative to B). |yaw(+1) - yaw(0)| >= 0.5 deg -> "twist" between
      the straddled layers. Reported, either outcome kept.
  P2c (retry): Q2's misalignment about B's approach axis at the end of H1_7#2 is within 0.3 deg of H1_7's (the
      record says 3.39 vs 3.40), i.e. B's retreat and re-approach did not re-seat the cube.
Q1 / Q1c (turn by B on the +y face while A holds):
  P1a (timing): split move() into pre-roll (from TA end to the first J7 command change of the roll), roll (to the
      end of the J7 roll profile), post (hold, open, roll-back, to TURN end). Prediction for Q1: >= 50 % of the core's
      rotation about A's approach axis (the face axis) happens during the roll ("drag"); < 50 % -> grasp/release
      induced. Reported for Q1c as well.
  P1b (what moves): over the move, the A-side layer (layer -1 along A's approach axis) changes its mean yaw in A's
      frame by < 0.3 deg while the core changes by >= 1.5 deg about the same axis (core moves relative to the
      A-held layer: drift = core re-seat). Falsified if layer -1 follows the core within 0.3 deg (A's grip slipped
      with the whole cube).
  P1c (contrast): in Q1c (pre-turn offset -1.70 deg, record) the core's rotation about A's approach axis during the
      roll is < 0.3 deg in magnitude.
Q4 (added 2026-12-20 after PR2 ended and its records were read; stated before any Q4 replay ran): s28157 turn t8
(L2, +x side, half turn, op 15; B turns, A holds; the same A and B grasps as s28153 t2). FACT (tables/turn_pose.csv of
D51_pr2_rca_t10, record): the core's residual in A's axes went (+0.346, +1.014, -0.015) -> (+0.137, -1.231, -0.204)
deg over the move, i.e. the rotation (2.263 deg) is about A's PAD NORMAL (A's y), not about the face axis (z) that
P1a/P1b use; so Q4's checks are taken about A's y.
  V1, V2  as above (a failure voids Q4; V2 also covers the TA_t8 / TURN_t8 phase-end poses that give dy = -2.245 deg).
  P4a (timing, about A's y): the move split as P1a (pre-roll / roll / post by B's J7 command ramps); roll fraction =
      |dy during the roll| / |dy over the move|. >= 50 % -> "drag (>= 50 % in roll)": the pad-normal rotation is made
      while the face turns (the turn-type push of the addendum's section 2.2 acts in the roll); < 50 % ->
      "grasp/release induced": it is made when B's grip closes or opens (a re-seat at grasp). Prediction (INFERENCE,
      weak; docs/G4_SCOPE_BRIEF_ADDENDUM_T10.md section 2.2): "drag". Either outcome is kept.
  P4b (what moves; REPORTED, not judged): P1b's test about the face axis (layer -1's mean yaw vs the core's dz). It
      cannot decide t8: the audit stores per-layer rotation about A's z only (D41 layer_yawA_deg) and t8's dz is
      -0.19 deg. The pad-normal layer test would need replay_pr2_t2.py's read-only audit extension (layer_rotA_y_deg),
      which Q4 does not use (Q4 is a plain replay_pr2.py preset, like Q1).
  Also reported: dx, dy, dz over the move and dy per segment.

Usage (WSL): python -B analyse_replay.py Q2 Q2c Q1 Q1c Q4     (or any subset; also accepts a D41 out folder path)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PR2 = Path("/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/run/results/PR2")
sys.path.insert(0, str(HERE))
from closure_pose import residual  # noqa: E402

EXPECT = {"Q2": {"tid": "s28153", "close": ["H2_7", "H2_7#2"], "approach": ["H1_7", "H1_7#2"]},
          "Q2c": {"tid": "s28155", "close": ["H2_7"], "approach": ["H1_7"]},
          "Q1": {"tid": "s28151", "turn": "t18"},
          "Q1c": {"tid": "s28156", "turn": "t14"},
          "Q4": {"tid": "s28157", "turn": "t8", "axis": "y"}}


def load(folder: Path):
    S = json.loads((folder / "summary.json").read_text())
    Z = np.load(folder / "audit.npz")
    rows, cols = Z["rows"], S["columns"]

    def c(name):
        a, b = cols[name]
        x = rows[:, a:b]
        return x[:, 0] if b - a == 1 else x
    return S, Z, rows, c


def phase_last_rows(S, c) -> dict:
    """Index of the last audit row of each phase present in the window."""
    names = S["phase_names"]
    ph = c("phase").astype(int)
    out = {}
    for i, p in enumerate(ph):
        out[names[p] if 0 <= p < len(names) else str(p)] = i
    return out


def R_of(c, key, i):
    return c(key)[i].reshape(3, 3)


def core_res_A(c, i):
    return residual(R_of(c, "baseA_R", i).T @ R_of(c, "core_R", i))


def core_res_B(c, i):
    return residual(R_of(c, "bodyB_R", i).T @ R_of(c, "core_R", i))


def validity(S, c, rec) -> dict:
    bi = S.get("bit_identity", {})
    out = {"V1": {"trace_identical": bi.get("trace_identical"), "signals_identical": bi.get("signals_identical"),
                  "modules_differ": S.get("modules", {}).get("differs"), "exception": S.get("exception"),
                  "audited_sim_violations": S.get("audited_sim_violations")}}
    out["V1"]["ok"] = bool(bi.get("trace_identical") and bi.get("signals_identical")
                           and not S.get("modules", {}).get("differs") and not S.get("exception")
                           and not S.get("audited_sim_violations"))
    last = phase_last_rows(S, c)
    pe = (rec or {}).get("phase_end_core_pose", {})
    v2 = {}
    for p, i in last.items():
        if p in pe:
            mine = core_res_A(c, i)
            ref = residual(np.array(pe[p]["A"]["R"]))
            v2[p] = {"audit_deg": np.round(mine, 3).tolist(), "record_deg": np.round(ref, 3).tolist(),
                     "max_abs_diff_deg": float(np.abs(mine - ref).max())}
    out["V2"] = {"phases": v2, "ok": bool(v2) and all(x["max_abs_diff_deg"] <= 0.05 for x in v2.values()),
                 "note": "the last audit row of a phase is the last step of that phase; the record's pose is "
                         "taken at the phase end (same step if the phase ends on a stepped row)"}
    return out


def pad_centroids_x(S, Z, c, i_lo, i_hi, side_axis="x"):
    """fn-weighted centroid of pad B0 / B1 contact points along B's x axis, relative to the core centre,
    over audit rows i_lo..i_hi (inclusive)."""
    con = Z["contacts"]
    pads = S["pad_geoms"]["B"]
    ws = c("ctrl_step") if "ctrl_step" in S["columns"] else None
    out = {}
    if len(con) == 0:
        return out
    step = con[:, 0].astype(int)
    for j, g in enumerate(pads):
        sel = ((con[:, 2] == g) | (con[:, 3] == g)) & (step >= i_lo) & (step <= i_hi)
        if not sel.any():
            out[f"B{j}"] = None
            continue
        rows_i = step[sel]
        pts = con[sel][:, 10:13]
        fn = con[sel][:, 5]
        xs = []
        for r_i, p, f in zip(rows_i, pts, fn):
            RB = R_of(c, "bodyB_R", r_i)
            cen = c("core_p")[r_i]                     # relative to the core centre (see P2a)
            xs.append(((p - cen) @ RB[:, 0], f))
        xs = np.array(xs)
        out[f"B{j}"] = float((xs[:, 0] * xs[:, 1]).sum() / max(xs[:, 1].sum(), 1e-12) * 1e3)   # mm
    _ = ws
    return out


def receive_checks(tag, S, Z, c, cfg) -> dict:
    last = phase_last_rows(S, c)
    out = {}
    for ap, cl in zip(cfg["approach"], cfg["close"]):
        if ap not in last or cl not in last:
            out[cl] = "phase not in window"
            continue
        i1, i2 = last[ap], last[cl]
        yaw = c("layer_yawA_deg")
        resB1, resB2 = core_res_B(c, i1), core_res_B(c, i2)
        out[cl] = {"core_res_B_end_H1_deg": np.round(resB1, 3).tolist(),
                   "core_res_B_end_H2_deg": np.round(resB2, 3).tolist(),
                   "layer_yaw_A_end_H1_deg": np.round(yaw[i1], 3).tolist(),
                   "layer_yaw_A_end_H2_deg": np.round(yaw[i2], 3).tolist(),
                   "P2b_twist_end_H1_deg": float(abs(yaw[i1][2] - yaw[i1][1])),
                   "P2b_twist_end_H2_deg": float(abs(yaw[i2][2] - yaw[i2][1])),
                   "P2b": "rigid" if max(abs(yaw[i1][2] - yaw[i1][1]), abs(yaw[i2][2] - yaw[i2][1])) < 0.5
                   else "twist",
                   "apB_end_mm": float(c("apB_mm")[i2]),
                   "pad_centroid_x_mm_last_0p2s": pad_centroids_x(S, Z, c, max(i1, i2 - 400), i2)}
        cx = out[cl]["pad_centroid_x_mm_last_0p2s"]
        if cx.get("B0") is not None and cx.get("B1") is not None:
            out[cl]["P2a_antisym_mm"] = float((cx["B0"] - cx["B1"]) / 2)
    if len(cfg["approach"]) == 2 and all(isinstance(out.get(x), dict) for x in cfg["close"]):
        a = out[cfg["close"][0]]["core_res_B_end_H1_deg"][2]
        b = out[cfg["close"][1]]["core_res_B_end_H1_deg"][2]
        out["P2c_retry_same_misalignment"] = {"z1_deg": a, "z2_deg": b, "ok": abs(a - b) <= 0.3}
    return out


def roll_bounds(c, i0, i1):
    """First and last row in [i0, i1] where B's J7 command changes (the roll and the roll-back are the only J7
    command ramps in move()); returns (roll_start, roll_end, rollback_start) indices or None."""
    q7 = c("ctrlB")[:, 6]
    d = np.abs(np.diff(q7[i0:i1 + 1]))
    moving = np.flatnonzero(d > 1e-7) + i0
    if len(moving) == 0:
        return None
    gaps = np.flatnonzero(np.diff(moving) > 50)            # > 25 ms without command change separates the ramps
    seg = np.split(moving, gaps + 1)
    return [(int(s[0]), int(s[-1])) for s in seg]


def turn_checks(tag, S, Z, c, cfg) -> dict:
    last = phase_last_rows(S, c)
    t = cfg["turn"]
    ta, tu = f"TA_{t}", f"TURN_{t}"
    if ta not in last or tu not in last:
        return {"error": "phases not in window"}
    i0, i1 = last[ta], last[tu]
    segs = roll_bounds(c, i0, i1)
    zA = np.array([core_res_A(c, i)[2] for i in range(i0, i1 + 1)])
    yA = np.array([core_res_A(c, i)[1] for i in range(i0, i1 + 1)])
    yaw = c("layer_yawA_deg")[i0:i1 + 1]
    out = {"J7_command_ramps_rows": segs, "core_resA_z_start_end": [float(zA[0]), float(zA[-1])],
           "core_resA_y_start_end": [float(yA[0]), float(yA[-1])],
           "layer_yaw_minus1_start_end": [float(yaw[0, 0]), float(yaw[-1, 0])],
           "layer_yaw_0_start_end": [float(yaw[0, 1]), float(yaw[-1, 1])]}
    if segs:
        rs, re_ = segs[0][0] - i0, segs[0][1] - i0
        dz = zA[-1] - zA[0]
        out["dz_pre_roll"] = float(zA[rs] - zA[0])
        out["dz_roll"] = float(zA[re_] - zA[rs])
        out["dz_post"] = float(zA[-1] - zA[re_])
        out["P1a_roll_fraction"] = float(abs(zA[re_] - zA[rs]) / max(abs(dz), 1e-9))
        out["P1a"] = "drag (>= 50 % in roll)" if out["P1a_roll_fraction"] >= 0.5 else "grasp/release induced"
        if tag == "Q1c":
            out["P1c_roll_dz_below_0p3"] = bool(abs(out["dz_roll"]) < 0.3)
    dl = float(yaw[-1, 0] - yaw[0, 0])
    out["P1b_layer_minus1_dyaw"] = dl
    out["P1b_core_dz"] = float(zA[-1] - zA[0])
    out["P1b"] = ("core re-seat relative to A-held layer" if abs(dl) < 0.3 and abs(zA[-1] - zA[0]) >= 1.5
                  else ("A grip slip (layer -1 follows core)" if abs(dl - (zA[-1] - zA[0])) < 0.3 else "mixed"))
    return out


def p4a_verdict(roll_fraction: float) -> str:
    return "drag (>= 50 % in roll)" if roll_fraction >= 0.5 else "grasp/release induced"


def turn_checks_padnormal(tag, S, Z, c, cfg) -> dict:
    """Q4: P4a about A's y (pad normal), P4b reported (see the docstring)."""
    last = phase_last_rows(S, c)
    t = cfg["turn"]
    ta, tu = f"TA_{t}", f"TURN_{t}"
    if ta not in last or tu not in last:
        return {"error": "phases not in window"}
    i0, i1 = last[ta], last[tu]
    core = np.array([core_res_A(c, i) for i in range(i0, i1 + 1)])
    yaw = c("layer_yawA_deg")[i0:i1 + 1]
    d = core[-1] - core[0]
    out = {"axis": "A's y (pad normal)", "core_resA_start_deg": np.round(core[0], 4).tolist(),
           "core_resA_end_deg": np.round(core[-1], 4).tolist(), "d_xyz_deg": [float(x) for x in d]}
    segs = roll_bounds(c, i0, i1)
    out["J7_command_ramps_rows"] = segs
    if segs:
        rs, re_ = segs[0][0] - i0, segs[0][1] - i0
        out["dy_pre_roll"] = float(core[rs, 1] - core[0, 1])
        out["dy_roll"] = float(core[re_, 1] - core[rs, 1])
        out["dy_post"] = float(core[-1, 1] - core[re_, 1])
        out["P4a_roll_fraction"] = float(abs(out["dy_roll"]) / max(abs(d[1]), 1e-9))
        out["P4a"] = p4a_verdict(out["P4a_roll_fraction"])
    else:
        out["P4a"] = "UNDECIDABLE (no J7 command ramp in the window)"
    dl = float(yaw[-1, 0] - yaw[0, 0])
    out["P4b_reported_layer_minus1_dyaw_z"] = dl
    out["P4b_reported_core_dz"] = float(d[2])
    out["P4b"] = "reported only (t8 rotates about A's y; the audit has per-layer yaw about A's z only)"
    return out


def main():
    tags = sys.argv[1:] or list(EXPECT)
    results = {}
    for tag in tags:
        folder = Path(tag) if Path(tag).is_dir() else HERE / "out" / tag
        S, Z, rows, c = load(folder)
        tid = S["trial"]["tid"]
        rec = None
        if (PR2 / f"{tid}.json").exists() and tag in EXPECT:
            with open(PR2 / f"{tid}.json", "r", encoding="utf-8") as f:
                rec = json.load(f)
        res = {"tag": tag, "tid": tid, "rows": int(len(rows)), **validity(S, c, rec)}
        cfg = EXPECT.get(tag)
        if cfg and "close" in cfg:
            res["receive"] = receive_checks(tag, S, Z, c, cfg)
        if cfg and "turn" in cfg:
            res["turn"] = (turn_checks_padnormal if cfg.get("axis") == "y" else turn_checks)(tag, S, Z, c, cfg)
        (folder / "d51_checks.json").write_text(json.dumps(res, indent=1, default=float))
        print(json.dumps(res, indent=1, default=float)[:6000])
        results[tag] = res
    if "Q2" in results and "Q2c" in results:                  # P2a across presets
        try:
            a = results["Q2"]["receive"]["H2_7"]["P2a_antisym_mm"]
            b = results["Q2c"]["receive"]["H2_7"]["P2a_antisym_mm"]
            verdict = {"a_Q2_mm": a, "a_Q2c_mm": b, "da_per_deg_mm": (a - b) / (3.40 - 2.27),
                       "note": "reported only (see P2a in the docstring)"}
        except (KeyError, TypeError) as e:
            verdict = {"error": repr(e)}
        print("P2a:", verdict)
        (HERE / "out" / "P2a.json").write_text(json.dumps(verdict, indent=1, default=float))


if __name__ == "__main__":
    main()
