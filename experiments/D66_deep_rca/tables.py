"""D66: one table of every recorded turn of the G4 tours, from stored records only (UNSCORED; offline; no MuJoCo).

Sources: D10, PR2, PR3 (experiments/E9_scored_g4), the ten aiming tours with their copies and the aimed copies of steps 1 and 2 (experiments/D62_g4_repairs/out of the aiming worktree).

Axes: arm A's hand while it holds the cube, x across the pads, y the pads' normal, z the approach. In every turn A holds the cube from the side opposite to the turned face, so z is also the axis of the turn.
Vectors are small turning vectors in degrees:
  c0, c1  how far the cube lies from straight in A's hand before the grip of arm B closes (end of TA) and after the turn (end of TURN)
  b0, b1  how far arm B's roll axis (its last joint) lies beside the axis of A's hand, at the same two moments; only x and y mean something
  w       the turn of the cube in A's hand between the two moments; its length is what G4 judges (core_rot_deg)
"""
from __future__ import annotations

import itertools
import json
import os
from pathlib import Path

import numpy as np

ROOT = Path(os.environ.get("RUBIKNETIC_ROOT", "/mnt/c/dev/Rubiknetic"))
AIM = Path(os.environ.get("RUBIKNETIC_AIM", "/mnt/c/dev/Rubiknetic_wt_d62_design")) / "experiments/D62_g4_repairs"
E9 = ROOT / "experiments/E9_scored_g4"
SETS = {"D10": "pilot_d10", "PR2": "pilot_r2", "PR3": "pilot_r3"}
Q24 = [np.array(m) for m in (np.array([[s[i] * (p[i] == j) for j in range(3)] for i in range(3)], float) for p in itertools.permutations(range(3)) for s in itertools.product((1, -1), repeat=3)) if np.linalg.det(m) > 0]


def vec(R) -> np.ndarray:
    R = np.asarray(R, float)
    w = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / 2
    n = np.linalg.norm(w)
    return np.degrees(np.arctan2(n, (np.trace(R) - 1) / 2)) * w / max(n, 1e-15)


def straight(R) -> np.ndarray:
    return max(Q24, key=lambda q: np.trace(R @ q.T))


def crooked(R) -> np.ndarray:
    return vec(np.asarray(R, float) @ straight(np.asarray(R, float)).T)


def axis_of_b(pose: dict) -> np.ndarray:
    """Arm B's approach axis in A's hand, as a tilt from the opposite of A's approach axis (degrees). The cube's own pose cancels."""
    z = (np.array(pose["A"]["R"], float) @ np.array(pose["B"]["R"], float).T)[:, 2]
    return np.degrees(np.cross([0.0, 0.0, -1.0], z))


def hands(rec: dict, plan: dict) -> dict:
    """Half turn or quarter turn -> arm A's planned hand axes in the room (columns x, y, z of the hand), from the plan alone and the same start of every tour."""
    W = np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]], float) @ straight(np.array(rec["phase_end_core_pose"]["H0"]["A"]["R"], float)).T
    out, tags = {}, list(rec["turn_logs"])
    for o in plan["ops"]:
        if o["op"] == "a_receive":
            W = np.round(np.array(o["plan"]["chosen"]["R_grasp"], float))
        elif o["op"] == "carry":
            W = np.round(np.array(o["plan"]["Qc"], float)) @ W
        elif o["op"] == "turn" and len(out) < len(tags):
            out[tags[len(out)]] = W
    return out


def row(poses: dict, log: dict, tag: str, **about) -> dict:
    a, b, mv = poses[f"TA_{tag}"], poses[f"TURN_{tag}"], log["move"]
    face = log["face"]
    q = 2 if face.endswith("2") else -1 if face.endswith("'") else 1                            # quarter turns, clockwise seen from outside
    A0, A1 = np.array(a["A"]["R"], float), np.array(b["A"]["R"], float)
    w = vec(A1 @ A0.T)
    return {**about, "tag": tag, "face": face, "side": log.get("side", "+x"), "q": q, "rot": mv["core_rot_deg"], "drift": mv["nontarget_drift_deg"], "error": mv["turn_error_deg"], "slip": mv["core_slip_mm"], "torque": mv["max_tool_torque_on_layer_Nm"], "tau_z": mv["ft_tau_z_max_Nm"],
            "pen_pad": mv["pen_pad_mm"], "pen_cubie": mv["pen_cubie_mm"], "track": mv["armB_track_err_mm"], "impulse": mv["drive_impulse_Nms"], "grasp_err": mv["grasp_err_mm"], "lag": mv["j7_lag_max_deg"], "rolled": (log.get("pads") or {}).get("rolled_deg", 0.0),
            "c0": crooked(A0).tolist(), "c1": crooked(A1).tolist(), "b0": axis_of_b(a).tolist(), "b1": axis_of_b(b).tolist(), "w": w.tolist(), "t": a["t"],
            "p0": a["A"]["p_mm"], "p1": b["A"]["p_mm"]}


def tour_rows(rec: dict, **about) -> list:
    out, n = [], 0
    for tag, log in rec["turn_logs"].items():
        n += 1
        if f"TURN_{tag}" in rec["phase_end_core_pose"] and "move" in log and "core_rot_deg" in log["move"]:
            out.append(row(rec["phase_end_core_pose"], log, tag, n=n, **about))
    return out


def all_turns() -> list:
    R = []
    for s, folder in SETS.items():
        for f in sorted((E9 / folder / "run/results" / s).glob("s*.json")):
            rec = json.loads(f.read_bytes())
            W = hands(rec, json.loads((ROOT / "experiments" / rec["plan"].split("experiments/")[-1]).read_bytes()))
            R += [{**r, "W": W[r["tag"]].tolist()} for r in tour_rows(rec, set=s, tour=f.stem, hold=rec["hold"], cell="record")]
    for d in sorted((AIM / "out/aim3").glob("d??????")):
        rec = json.loads((d / "SEALED_tour.json").read_bytes())
        aimed, W = rec["aimed_at"], hands(rec, json.loads((AIM / f"aim3_plans/seq_{d.name[1:]}.json").read_bytes()))
        for r in tour_rows(rec, set="AIM3", tour=d.name, hold="c1", cell="record"):
            R.append({**r, "cell": "aimed" if r["tag"] in aimed else "record", "hand": aimed.get(r["tag"]), "W": W[r["tag"]].tolist()})
        for f in sorted(d.glob("SEALED_*__without.json")):
            c = json.loads(f.read_bytes())
            R.append(row(c["poses"], c["turn"], c["tag"], n=None, set="AIM3", tour=d.name, hold="c1", cell="without", hand=[0, 0, 0], W=W[c["tag"]].tolist()))
    for d in sorted((AIM / "out/aim").glob("step?_s?????")):
        for f in sorted(d.glob("SEALED_*__aimed.json")):
            c = json.loads(f.read_bytes())
            R.append(row(c["poses"], c["turn"], c["tag"], n=None, set="AIM12", tour=c["tour"], hold="c1", cell="aimed", hand=c["hand_deg"], W=next(r["W"] for r in R if r["tour"] == c["tour"] and r["tag"] == c["tag"])))
    return R


if __name__ == "__main__":
    R = all_turns()
    out = Path(__file__).resolve().parent / "results"
    out.mkdir(exist_ok=True)
    (out / "turns.json").write_text("[\n" + ",\n".join(json.dumps({k: (v if k == "W" else [round(x, 5) for x in v] if isinstance(v, list) else round(v, 6) if isinstance(v, float) else v) for k, v in r.items()}) for r in R) + "\n]\n", encoding="utf-8")
    print(len(R), {(s, c): sum(r["set"] == s and r["cell"] == c for r in R) for s in ("D10", "PR2", "PR3", "AIM3", "AIM12") for c in ("record", "aimed", "without")})
    print("largest difference |w| to core_rot_deg:", max(abs(np.linalg.norm(r["w"]) - r["rot"]) for r in R))
