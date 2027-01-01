"""D47 step 23, R5 (DEVELOPMENT; UNSCORED; no render): the 80 poses, by the rule of STEP23_R5_PROTOCOL.md section 2, from planned geometry only.

One seed after the other from SEEDS. Its draws k = 0, 1, 2, ... of R5's own stream (attempt 0) are solved for arm A; the first 80 that arm A reaches are the list, in that order. The list is taken if every
camera is expected to find at least 0.18 of a picture's edges (median over the 80 poses, the rule d5 was tested with); otherwise the next seed is tried. No picture, no unknown grip offset, no choice of single poses.
  python step23_poses.py       under 4 minutes a seed; writes results_step23_poses.json once"""
from __future__ import annotations

import json
import sys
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

SEEDS = (34732, 34733, 34734, 34735)                                     # development block, never used as pose seeds before
N, AGAIN, MOST_DRAWS, PLANNED = 80, 8, 160, 0.18
OUT = HERE / "results_step23_poses.json"


def planned_share(cams, shapes, fr, Rgt, tgt, cfg) -> list[float]:
    """Expected share of found edges per camera for one pose of arm A (``fr``: its frames)."""
    Rg, tg = fr[-1]
    return [0.0 if x is None else float(np.mean(x[0])) for x in FC.one_pose(cams, shapes, fr, Rg @ Rgt, Rg @ tgt + tg, cfg)]


def takes(share: np.ndarray) -> bool:
    """The rule for the list: (poses, cameras) planned shares."""
    return bool(np.median(share, axis=0).min() >= PLANNED)


def reached(arm, seed: int, qA, home, b_points):
    """(k, joint angles) of the draws that arm A reaches, in order."""
    (R0, p0), _ = arm.fk(qA)
    C0 = p0 + A.HOLD_M * R0[:, 2]
    for k in range(MOST_DRAWS):
        dc, dR = P.arm_target(seed, "R5", k, 0)
        sol, _ = A.solve(arm, dR @ R0, C0 + dc + dR @ (p0 - C0), home, b_points)
        if sol is not None:
            yield k, sol[0]                                               # (joint angles, gaps)


def main() -> None:
    if OUT.exists():
        raise SystemExit("the list exists already; it is made once")
    arm, cams, shapes, Rgt, tgt = PO.setting()
    cfg, qA = AC.config("d3"), np.array(A.stored()["A"]["q"])
    home, tried = [qA, qA + 0.3, qA - 0.3], []
    for seed in SEEDS:
        poses, share = [], []
        for k, q in reached(arm, seed, qA, home, A.b_away_points(arm)):
            poses.append({"k": k, "q": np.round(q, 7).tolist()})
            share.append(planned_share(cams, shapes, FC.frames(arm, q), Rgt, tgt, cfg))
            if len(poses) == N:
                break
        med = np.median(np.array(share), axis=0).round(4).tolist()
        tried.append({"seed": seed, "reached": len(poses), "last_draw": poses[-1]["k"], "median_planned_share": med})
        print(tried[-1], flush=True)
        if len(poses) == N and takes(np.array(share)):
            OUT.write_text(json.dumps({"status": "UNSCORED DEVELOPMENT (D47 step 23): poses of R5 by the rule of the protocol, from planned geometry; no picture exists", "seed": seed, "again": AGAIN,
                                       "limit_share": PLANNED, "tried": tried, "poses": poses}), encoding="utf-8")
            return
    raise SystemExit("no list of these seeds is good enough: report, choose nothing by hand")


if __name__ == "__main__":
    main()
