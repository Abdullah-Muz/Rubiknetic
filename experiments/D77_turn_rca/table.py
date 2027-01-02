"""D77: one row per recorded turn with the cube's place before and after it, both hands, and the time series of the roll (UNSCORED; records only; no MuJoCo).

  python -B table.py --aim-records DIR [--root ROOT]      writes results/turns.json

Axes: arm A's hand; x across the pads, y the pads' normal, z the approach = the axis of the turn, pointing out of the turned face. A clockwise and a half turn go about -z, a counter-clockwise turn about +z.
  c0, c1      crookedness of the cube in arm A's hand before (end of TA) and after the turn (arm B has opened and rolled back), rotation vector, degrees; third number = roll
  b0, b1      arm B's hand against arm A's at the same moments (square = 0), degrees
  drift, twist, slip, grasp_err, pen, tauz, err, crooked0, crooked1     as in the record (D73's extract.py says what they are)
  before      what arm A did last: a_receive, carry, turn, start; k = number of the turn in the tour; dirA = where arm A's hand comes from (room axis of its approach)
  fA0, fA     force in arm A's fingers before the grip and the smallest during the roll (sum of both, N); dapA = change of its opening over the turn, mm
  fB, fBxy, tB   arm B: finger force (sum, mean over the roll), side force and bending torque at the wrist, largest over the roll, tare taken off
  tz          torque about the tool's axis, positive in the direction of the turn, at 21 points of the roll (Nm)
  phiTP       b0's third number at the end of TP, before the last 40 mm
  axis        only round 4: where the cube would lie if it were square to arm B's axis, x and y as in c0
  left        what the turn before left: its tag, the axes of the old grip in the new one (3 x 3), and its crookedness told in the axes of arm A's present grip
  path        only round 4 (log P-277): crookedness at each logged moment, [name, degrees rolled, x, y, z]
  was         crookedness in the hand that held the cube at the end of every phase since the turn before, [phase, hand, x, y, z]
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "D73_drift_margin"))
from extract import ROUNDS, around, last_before, rotvec  # noqa: E402

r4 = lambda v: [round(float(x), 4) for x in v]  # noqa: E731


def crooked(R) -> np.ndarray:
    """Rotation vector from the nearest square place, in the axes of the hand."""
    R = np.asarray(R, float)
    return rotvec(R @ np.round(R).T)


def hands(p: dict) -> np.ndarray:
    """Arm B's hand in arm A's, from the cube's place in both."""
    return np.asarray(p["A"]["R"], float) @ np.asarray(p["B"]["R"], float).T


def series(sig, tr, names, tag: str, face: str) -> dict:
    k = f"TURN_{tag}"
    if f"{k}|t" not in sig.files or k not in names:
        return {}
    t, apA, apB = sig[f"{k}|t"], sig[f"{k}|apA"], sig[f"{k}|apB"]
    T = 2.0 if face.endswith("2") else 1.0
    opened = np.flatnonzero(apB > 70.0)
    opened = opened[t[opened] > t[0] + 1.5]
    if not len(opened):
        return {}
    # before arm B opens: 0.3 s of rest, before that the roll
    shut = np.flatnonzero((t < t[opened[0]]) & (apB < np.median(apB[(t > t[opened[0]] - 1.0) & (t < t[opened[0]] - 0.3)]) + 0.3))
    end = t[shut[-1]] - 0.3
    roll = (t >= end - T) & (t <= end)
    rest = t < t[0] + 0.1
    f, tau = sig[f"{k}|f"] - sig[f"{k}|f"][rest].mean(0), sig[f"{k}|tau"] - sig[f"{k}|tau"][rest].mean(0)
    sign = 1.0 if face.endswith("'") else -1.0
    q = tr[tr[:, 1] == list(names).index(k)]
    a, b = q[:, 3] + q[:, 4], q[:, 5] + q[:, 6]
    inroll, first = (q[:, 0] >= end - T) & (q[:, 0] <= end), q[:, 0] < q[0, 0] + 0.1
    grid = np.linspace(end - T, end, 21)
    return {"fA0": float(a[first].mean()), "fA": float(a[inroll].min()), "fB": float(b[inroll].mean()), "dapA": float(apA[-50:].mean() - apA[:20].mean()), "apA0": float(apA[:20].mean()),
            "apB": float(np.median(apB[roll])), "fBxy": float(np.linalg.norm(f[roll], axis=1).max()), "tB": float(np.linalg.norm(tau[roll][:, :2], axis=1).max()),
            "tz": [round(float(np.interp(g, t, tau[:, 2])) * sign, 4) for g in grid], "t_roll": [round(float(end - T), 3), round(float(end), 3)]}


def row(rec: dict, tag: str, log: dict, poses: dict) -> dict | None:
    m, a, b = log.get("move"), poses.get("TA_" + tag), poses.get("TURN_" + tag)
    if not (isinstance(m, dict) and m.get("nontarget_drift_deg") is not None and a and b):
        return None
    face = log.get("face") or m["move"]
    c0, c1 = crooked(a["A"]["R"]), crooked(b["A"]["R"])
    out = {"tag": tag, "face": face, "drift": m["nontarget_drift_deg"], "twist": m["core_rot_deg"], "slip": m["core_slip_mm"], "grasp_err": m["grasp_err_mm"], "pen": m["pen_pad_mm"], "tauz": m["ft_tau_z_max_Nm"], "err": m["turn_error_deg"],
           "faulted": bool(log.get("fault")) or m.get("jam_stop") is not None, "c0": r4(c0), "c1": r4(c1), "b0": r4(crooked(hands(a))), "b1": r4(crooked(hands(b))), "phiTP": round(float(crooked(hands(poses["TP_" + tag]))[2]), 4) if "TP_" + tag in poses else None, "pB": r4(a["B"]["p_mm"]), "pA": r4(a["A"]["p_mm"])}
    return out


def history(poses: dict, tag: str) -> list:
    names = list(poses)
    i = names.index("TA_" + tag)
    out = []
    for n in names[i::-1]:
        if n.startswith("TURN_"):
            out.append([n, "A", *r4(crooked(poses[n]["A"]["R"]))])
            break
        p = poses[n]
        for hand in "AB":
            if abs(p[hand]["p_mm"][0]) < 15 and abs(p[hand]["p_mm"][1]) < 15 and 150 < p[hand]["p_mm"][2] < 200:
                out.append([n, hand, *r4(crooked(p[hand]["R"]))])
    return out[::-1]


def left(poses: dict, tag: str) -> dict | None:
    """What the turn before left: its crookedness, told in the axes of the hand that holds the cube now (it is fixed to the cube on the way, so a tilt in the old grip can be a roll in the new one)."""
    names = list(poses)
    before = [n for n in names[:names.index("TA_" + tag)] if n.startswith("TURN_")]
    if not before:
        return None
    A, B = (np.asarray(poses[n]["A"]["R"], float) for n in (before[-1], "TA_" + tag))
    M = np.round(B) @ np.round(A).T
    return {"turn": before[-1][5:], "axes": M.astype(int).tolist(), "c": r4(M @ crooked(A))}


def path(rec: dict, tag: str) -> list:
    return [[n, round(m["rolled_deg"], 1), *r4(crooked(m["cube_R"]))] for n, m in (rec.get("turn_places") or {}).get("TURN_" + tag, {}).items()]


def axis_b(rec: dict, tag: str) -> list:
    """Arm B's axis in arm A's hand when arm B has gripped, as a crookedness across the turn axis (a cube that lay square to arm B would have it), degrees."""
    m = (rec.get("turn_places") or {}).get("TURN_" + tag, {}).get("gripped")
    return r4(np.degrees([m["axis_B"][1], -m["axis_B"][0]])) if m else []


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=HERE.parents[1])
    ap.add_argument("--aim-records", type=Path, required=True)
    a = ap.parse_args()
    E, rows, files = a.root / "experiments", [], {}

    def load(p, name):
        b = Path(p).read_bytes()
        files[name] = hashlib.sha256(b).hexdigest()
        return json.loads(b)

    todo = [(s, Path(f), f"{s}/{Path(f).name}") for s, d in ROUNDS.items() for f in sorted(glob.glob(f"{E}/E9_scored_g4/{d}/run/results/{s}/s*.json"))]
    todo += [("AIM3", Path(f), f"aim3/{Path(f).parent.name}/SEALED_tour.json") for f in sorted(glob.glob(f"{a.aim_records}/aim3/d??????/SEALED_tour.json"))]
    for s, f, name in todo:
        r = load(f, name)
        tour = f.parent.name if s == "AIM3" else f.stem
        pl = f"{a.aim_records}/../aim3_plans/seq_{tour[1:]}.json" if s == "AIM3" else f"{E}/" + r["plan"].split("experiments/")[-1]
        ops = json.loads(Path(pl).read_bytes())["ops"]
        sides = [o["side"] for o in ops if o["op"] == "turn"]
        base = f.with_suffix("")
        sz, tz = Path(f"{base}.signals.npz"), Path(f"{base}.trace.npz")
        sig, tr = np.load(sz), np.load(tz)
        for n, (tag, log) in enumerate(r["turn_logs"].items()):
            x = row(r, tag, log, r["phase_end_core_pose"])
            if not x:
                continue
            before = last_before(r["ops"], tag)
            aimed = tag in r["aimed_at"] if s == "AIM3" else s == "PR4" and x["face"].endswith("2") and before == "a_receive"
            rows.append({"set": s, "tour": tour, "hold": r["hold"], "n": n + 1, "side": sides[n], "before": before, "aimed": bool(aimed), **x, **around(r, tag),
                         **series(sig, tr["tr"], [str(q) for q in tr["phases"]], tag, x["face"]), "left": left(r["phase_end_core_pose"], tag), "path": path(r, tag), "axis": axis_b(r, tag), "was": history(r["phase_end_core_pose"], tag)})
        print(name, len(r["turn_logs"]), flush=True)
    copies = []
    for g in sorted(glob.glob(f"{a.aim_records}/aim3/d??????/SEALED_*__without.json")) + sorted(glob.glob(f"{a.aim_records}/aim/step?_s?????/SEALED_*__aimed.json")):
        c = load(g, "/".join(Path(g).parts[-3:]))
        x = row(c, c["tag"], c["turn"], c["poses"])
        if x:
            tour = Path(g).parent.name if "aim3" in g else c["tour"]
            copies.append({"tour": tour, "cell": Path(g).stem.split("__")[-1], **x})
    (HERE / "results").mkdir(exist_ok=True)
    with open(HERE / "results/turns.json", "w", encoding="utf-8", newline="\n") as o:
        o.write('{"what": "D77, every recorded turn with poses; fields: table.py; UNSCORED",\n"files": ' + json.dumps(files, indent=0) + ',\n"turns": [\n' + ",\n".join(json.dumps(r) for r in rows) + '\n],\n"copies": [\n' + ",\n".join(json.dumps(r) for r in copies) + "\n]}\n")
    print(len(rows), "turns,", len(copies), "copies")


if __name__ == "__main__":
    main()
