"""D78: where arm B's first six joints really stood, from the torques stored in the copies of P-233 (UNSCORED; records and reckoning only).

  python -B posture_from_torque.py --model xarm7_g2_1305+.xml --copies DIR      DIR: experiments/D51_pr2_rca/out of the checkout in which P-233 was flown; writes results/posture_from_torque.json

No record holds arm B's joint angles. But P-233's unchanged copies hold the torques that the program sent to its joints (ctrlB). At rest the program's law says: torque = (forces that hold place and axis) + 2 Nm per radian x (planned approach posture - posture).
Six joints hold five things, so one motion is left that moves neither: the elbow's swing. Along it only the last term is left, and it gives the posture. Nothing is fitted. The roll of the hand that follows is compared with the measured one.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import roll_check as R  # noqa: E402

E = HERE.parent


def hold(arm, q, pg, axis):
    """The nearest posture to q with the hand at its place and axis."""
    q = q.copy()
    for _ in range(40):
        p, Rm, Jp, Jr = arm(q)
        P = np.eye(3) - np.outer(Rm[:, 2], Rm[:, 2])
        q[:6] += np.linalg.pinv(np.r_[Jp, 0.3 * P @ Jr], rcond=1e-4) @ np.r_[pg - p, 0.3 * np.cross(Rm[:, 2], axis)]
    return q


def swing(arm, q):
    """The one motion of the six joints that moves neither place nor axis."""
    _, Rm, Jp, Jr = arm(q)
    return np.linalg.svd(np.r_[Jp, 0.3 * (np.eye(3) - np.outer(Rm[:, 2], Rm[:, 2])) @ Jr])[2][-1]


def points(arm, q) -> np.ndarray:
    Rm, p, i, out = np.eye(3), np.zeros(3), 0, []
    for pos, t, joint in arm.links:
        p, Rm = p + Rm @ pos, Rm @ t
        out.append(p.copy())
        if joint:
            c, s = np.cos(q[i]), np.sin(q[i])
            Rm, i = Rm @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]]), i + 1
    return np.array(out)


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--model", required=True)
    a.add_argument("--copies", required=True, type=Path)
    a = a.parse_args()
    arm, out, Y = R.Arm(a.model), {}, np.diag([-1.0, -1.0, 1.0])
    T = {(t["tour"], t["tag"]): t for t in json.loads((E / "D77_turn_rca/results/turns.json").read_bytes())["turns"]}
    for tour, tag in (("s28154", "t4"), ("s28154", "t6"), ("s28156", "t4")):
        rec, t = json.loads((E / f"E9_scored_g4/pilot_r2/run/results/PR2/{tour}.json").read_bytes()), T[tour, tag]
        c = [o for o in json.loads((E / rec["plan"].split("experiments/")[-1]).read_bytes())["ops"] if o["op"] == "turn"][t["n"] - 1]["plan"]["chosen"]
        qa, qg, Rg = np.array(c["q_app"]), np.array(c["q_grasp"]), Y @ np.array(c["R_grasp"], float)
        pg = Y @ (np.array(c["p_grasp"]) + np.array(rec["turn_logs"][tag]["B_target_offset_mm"]) * 1e-3 - [1.0, 0, 0])
        z = np.load(a.copies / f"D62_{tour}_{tag}/control/rows.npz")
        names = [str(x) for x in z["phase_names"]]
        rest = np.flatnonzero(z["phase"][:, 0].astype(int) == names.index(f"TA_{tag}"))[-400:]                  # the last 0.2 s before the fingers close
        tau = z["ctrlB"][rest, :6].mean(0)
        q, grid = hold(arm, qa, pg, Rg[:, 2]), []
        for way in (1, -1):                                                                                 # along the swing in both directions, half a degree a step
            x, n = q.copy(), swing(arm, q)
            for k in range(160):
                v = swing(arm, x)
                n = v if v @ n > 0 else -v
                grid.append([way * k * 0.5, float(n @ (tau - R.K_Q * (qa[:6] - x[:6]))), x.copy()])
                x[:6] += way * np.radians(0.5) * n
                x = hold(arm, x, pg, Rg[:, 2])
        grid.sort(key=lambda g: g[0])
        f = np.array([g[1] for g in grid])
        roots = [i for i in range(len(grid) - 1) if f[i] * f[i + 1] < 0 and abs(f[i] - f[i + 1]) < 0.5]
        found = []
        for i in roots:
            w = f[i] / (f[i] - f[i + 1])
            x = grid[i][2] * (1 - w) + grid[i + 1][2] * w
            found.append({"joints": np.degrees(x).round(1).tolist(), "hand rolled, from the torques": round(R.roll(arm(x)[1], Rg), 2), "elbow away from the plan, mm": round(float(np.linalg.norm(points(arm, x) - points(arm, qg), axis=1).max() * 1e3), 1)})
        out[f"{tour} {tag}"] = {"side": t["side"], "hand rolled, measured with the cube in both hands": round(-t["b0"][2], 2), "joints, plan": np.degrees(qg).round(1).tolist(), "postures that fit the torques": found, "torques, Nm": tau.round(3).tolist()}
    (HERE / "results/posture_from_torque.json").write_bytes((json.dumps({"what": "D78 posture_from_torque.py, UNSCORED", **out}, indent=1) + "\n").encode())
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
