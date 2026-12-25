"""D47 step 24 (DEVELOPMENT; UNSCORED; no render): the pose lists of the three rigs, by the rule of STEP24_R6_PROTOCOL.md section 3, from planned geometry only.

For every rig: the draws k = 0, 1, 2, ... of its own seed; the first 80 that arm A reaches are its list. The list is taken if every camera, AT ITS PLANNED PLACE, is expected to find at least 0.18 of a picture's edges
(median over the 80 poses); otherwise the next 80 reached draws are tried, at most three lists. The movement of the cameras is not looked at: a real system would not know it.
  python step24_poses.py SECONDS             goes on where it stopped; writes results_step24_r6_poses.json once all lists are good
  python step24_poses.py SECONDS rehearsal   one list of a seed outside the trial, for step24_rehearsal.py"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

if __name__ == "__main__":                                               # as a program only: an import must not switch MuJoCo off for others
    sys.modules["mujoco"] = None
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402

import step18_render_plan as P  # noqa: E402
import step19_accept as AC  # noqa: E402
import step19_arm as A  # noqa: E402
import step20_forecast as FC  # noqa: E402
import step21_poses as PO  # noqa: E402
import step23_poses as P23  # noqa: E402
import step24_plan as PL  # noqa: E402

STATE, MOST_LISTS = HERE / "out" / "step24_poses_state.json", 3
N = sum(PL.PARTS[:-1])
SPARE = PL.Trial("SPARE", (34739,), HERE / "results_step24_rehearsal_poses.json", HERE / "none", HERE / "none", 0.0)


def draw(arm, seed: int, k: int, qA, home, b_points):
    """Joint angles of arm A for draw ``k``, or None if it is not reached."""
    (R0, p0), _ = arm.fk(qA)
    C0 = p0 + A.HOLD_M * R0[:, 2]
    dc, dR = P.arm_target(seed, PL.RUN, k, 0)
    sol, _ = A.solve(arm, dR @ R0, C0 + dc + dR @ (p0 - C0), home, b_points)
    return None if sol is None else sol[0]


def choose(rows: list[dict]) -> tuple[list[dict] | None, list[dict], bool]:
    """(the list or None, what was tried, more draws needed) from the draws looked at so far, in order."""
    good, tried = [r for r in rows if r["q"] is not None], []
    for i in range(MOST_LISTS):
        x = good[i * N:(i + 1) * N]
        if len(x) < N:
            return None, tried, True
        med = np.median(np.array([r["share"] for r in x]), axis=0)
        tried.append({"draws": [x[0]["k"], x[-1]["k"]], "median_planned_share": med.round(4).tolist()})
        if P23.takes(np.array([r["share"] for r in x])):
            return x, tried, False
    raise SystemExit("three lists of this seed show the cube too little to a camera: report, choose nothing by hand")


def main(trial: PL.Trial) -> None:
    if trial.poses.exists():
        raise SystemExit("the lists exist already; they are made once")
    t0, limit = time.time(), float(sys.argv[1])
    arm, cams, shapes, Rgt, tgt = PO.setting()
    cfg, qA, b = AC.config("d3"), np.array(A.stored()["A"]["q"]), A.b_away_points(arm)
    home = [qA, qA + 0.3, qA - 0.3]
    state = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {}
    out = []
    for seed in trial.seeds:
        rows = state.setdefault(str(seed), [])
        while (r := choose(rows))[2]:
            if time.time() - t0 > limit:
                print("not finished:", {s: [len(v), sum(x["q"] is not None for x in v)] for s, v in state.items()}, "(draws, reached)")
                return
            k = len(rows)
            q = draw(arm, seed, k, qA, home, b)
            rows.append({"k": k, "q": None if q is None else np.round(q, 7).tolist(), "share": None if q is None else P23.planned_share(cams, shapes, FC.frames(arm, q), Rgt, tgt, cfg)})
            tmp = STATE.with_suffix(".tmp")
            tmp.write_text(json.dumps(state), encoding="utf-8")
            os.replace(tmp, STATE)
        out.append({"seed": seed, "tried": r[1], "poses": [{"k": x["k"], "q": x["q"]} for x in r[0]]})
        print(seed, r[1], flush=True)
    trial.poses.write_text(json.dumps({"status": "UNSCORED DEVELOPMENT (D47 step 24): pose lists by the rule of the protocol, from the PLANNED place of the cameras; no picture exists", "limit_share": P23.PLANNED,
                                       "rigs": out}), encoding="utf-8")
    print("written")


if __name__ == "__main__":
    main(SPARE if sys.argv[2:] == ["rehearsal"] else PL.R6)
