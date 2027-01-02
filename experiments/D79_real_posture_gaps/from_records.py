"""D79: arm B's posture at every recorded grip at a side, and how sure it is (UNSCORED; records and geometry only).

  python -B from_records.py --model xarm7_g2_1305+.xml [--joints DIR]      writes results/from_records.json
--joints: experiments/D41_rca_replay/out of the checkout in which it was flown; the only stored joint angles of arm B.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import swing as W

HERE = Path(__file__).resolve().parent
E = HERE.parent
import roll_check as R  # noqa: E402

ROUND = {"D10": "pilot_d10", "PR2": "pilot_r2", "PR3": "pilot_r3", "PR4": "pilot_r4"}
Y = np.diag([-1.0, -1.0, 1.0])


def grasp(c: dict) -> tuple:
    return Y @ (np.array(c["p_grasp"]) - [1.0, 0, 0]), Y @ np.array(c["R_grasp"], float)


def turns(rec: dict):
    """(tag, operation) of every turn of a record at a side."""
    ops = [o for o in json.loads((E / rec["plan"].split("experiments/")[-1]).read_bytes())["ops"] if o["op"] == "turn"]
    return [(tag, ops[i]) for i, tag in enumerate(rec["turn_logs"]) if ops[i]["side"] != "+x"]


def posture(arm, c: dict, pose: dict, back: float) -> tuple | None:
    """(swing, joints) of arm B with its hand ``back`` metres before the planned grasp, rolled as recorded; the last joint where the program left it: at the angle of the approach place."""
    pg, Rg = grasp(c)
    q = W.put(arm, np.array(c["q_app"], float), pg - back * Rg[:, 2], Rg[:, 2], 12)
    return W.find(arm, q, Rg, W.roll_of_B(pose))


def waiting(arm, c: dict, pose: dict) -> tuple | None:
    """(swing, joints) of arm B at its waiting place (the beginning of the planned way), from the pose recorded there. The last joint stands where the way begins."""
    q = np.array(c["waypoints"][0], float)
    return W.find(arm, q, np.round(arm(q)[1]), W.roll_of_B(pose))


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--model", required=True)
    a.add_argument("--joints", type=Path)
    a = a.parse_args()
    arm, rows = R.Arm(a.model), []
    for rd, d in ROUND.items():
        for f in sorted((E / f"E9_scored_g4/{d}/run/results/{rd}").glob("s*.json")):
            rec = json.loads(f.read_bytes())
            for tag, o in turns(rec):
                pe, c = rec["phase_end_core_pose"], o["plan"]["chosen"]
                if f"TA_{tag}" not in pe:
                    continue
                row = {"set": rd, "tour": f.stem, "tag": tag, "side": o["side"]}
                for when, phase, back, plan in (("before the last 40 mm", "TP", R.APPROACH, c["q_app"]), ("at the grip", "TA", 0.0, c["q_grasp"])):
                    got = posture(arm, c, pe[f"{phase}_{tag}"], back)
                    far = W.points(arm, got[1]) - W.points(arm, np.array(plan, float))
                    i = int(np.linalg.norm(far, axis=1).argmax())
                    row[when] = {"roll": round(W.roll_of_B(pe[f"{phase}_{tag}"]), 3), "joints": np.round(got[1], 5).tolist(), "elbow off the plan, mm": round(float(np.linalg.norm(far[i])), 1), "room x, y, z": far[i].round(1).tolist()}
                for when, phase in (("waiting before", "Z"), ("waiting after", "TR")):
                    got = waiting(arm, c, pe[f"{phase}_{tag}"])
                    q0 = np.array(c["waypoints"][0], float)
                    row[when] = None if got is None else {"roll": round(W.roll_of_B(pe[f"{phase}_{tag}"]), 3), "swing, deg": round(float(np.degrees(got[0])), 2), "joints off the plan, deg": np.degrees(got[1] - q0)[:6].round(1).tolist(),
                                                          "elbow off the plan, mm": round(float(np.linalg.norm(W.points(arm, got[1]) - W.points(arm, q0), axis=1).max()), 1)}
                rows.append(row)
        print(rd, len(rows), flush=True)
    out = {"what": "D79 from_records.py; joints in radians, the rest in mm and degrees; UNSCORED", "turns": rows}
    if a.joints:
        out["arm A's hand, own kinematics (D41)"] = {}
        for p in sorted(a.joints.glob("*/summary.json")):
            s, z = json.loads(p.read_bytes()), np.load(p.with_name("audit.npz"))["rows"][0]
            g = lambda k: z[slice(*s["columns"][k])]  # noqa: B023, E731
            off = lambda M_: float(np.degrees(np.linalg.norm(W.M.rotvec(M_ @ np.round(M_).T))))  # noqa: E731
            pB, RB, *_ = arm(g("qB"))
            out["arm A's hand, own kinematics (D41)"][f"{s['trial']['tid']} {s['phase_names'][0]}"] = {"arm A's hand off square, deg": round(off(g("baseA_R").reshape(3, 3)), 3), "arm B's hand from its joints against the stored hand, deg and mm": [round(float(np.degrees(np.linalg.norm(W.M.rotvec(Y @ RB @ g("bodyB_R").reshape(3, 3).T)))), 4), round(float(1e3 * np.linalg.norm(Y @ pB + [1, 0, 0] - g("bodyB_p"))), 4)],
                                                                                                                 "arm B's joints, deg": np.degrees(g("qB")).round(1).tolist()}
    (HERE / "results/from_records.json").write_bytes((json.dumps(out) + "\n").encode())
    for s in ("+y", "-y"):
        for w in ("before the last 40 mm", "at the grip"):
            v = [r[w]["elbow off the plan, mm"] for r in rows if r["side"] == s]
            print(s, w, len(v), "elbow off the plan: mean %.1f, %.1f to %.1f mm" % (np.mean(v), min(v), max(v)), "mean direction", np.mean([r[w]["room x, y, z"] for r in rows if r["side"] == s], 0).round(0))
    for w in ("waiting before", "waiting after"):
        v = [r[w] for r in rows]
        print(w, "none:", sum(x is None for x in v), "swing %.1f to %.1f deg, elbow up to %.1f mm" % (min(x["swing, deg"] for x in v if x), max(x["swing, deg"] for x in v if x), max(x["elbow off the plan, mm"] for x in v if x)))
        for s_ in ("+y", "-y"):
            x = [r[w]["joints off the plan, deg"] for r in rows if r["side"] == s_ and r[w]]
            print("   ", s_, len(x), "joints off the plan, mean", np.mean(x, 0).round(1), "joint 1 from", min(y[0] for y in x), "to", max(y[0] for y in x))
    t = next(r for r in rows if (r["tour"], r["tag"]) == ("s28154", "t6"))["at the grip"]
    print("s28154 t6", np.degrees(t["joints"]).round(1), t["elbow off the plan, mm"])


if __name__ == "__main__":
    main()
