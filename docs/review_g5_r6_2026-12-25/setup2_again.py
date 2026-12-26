"""Reviewer: does the chain find moved cameras at all? The third setup of the R6 rehearsal (stand-in pictures, moved cameras, seed 34739 outside the trial) once more, with its first 40 poses and the 8 shown again. The
rehearsal's result does not say what came out there. No MuJoCo, no render; the author's own functions; everything in a scratch folder.   python -B setup2_again.py TREE SCRATCH pictures|verdict|score"""
import json
import sys
import time
from pathlib import Path

if sys.argv[3] != "pictures":
    sys.modules["mujoco"] = None
TREE, HOME = Path(sys.argv[1]), Path(sys.argv[2]) / "g5_r6_rehearsal"
D47 = TREE / "experiments/D47_g5_perception"
sys.path[:0] = [str(D47), str(TREE / "src")]
import step24_plan as PL  # noqa: E402
import step24_rehearsal as RH  # noqa: E402

t, t0 = RH.trial(HOME), time.time()
home = t.rig(2)
if sys.argv[3] == "pictures":
    HOME.mkdir(parents=True, exist_ok=True)
    x = json.loads((D47 / "results_step24_rehearsal_poses.json").read_text(encoding="utf-8"))
    (HOME / "poses.json").write_text(json.dumps({**x, "rigs": x["rigs"] * 3}), encoding="utf-8")
    home.mkdir(parents=True, exist_ok=True)
    for p in (0, 2):
        RH.pictures(t, 2, p)
    assert sys.modules["mujoco"].__version__ == "stand-in"
elif sys.argv[3] == "verdict":
    import step24_verdict as V
    p = RH.parts(t, 2)
    V.verdict(home, [p[0], p[2]], home / PL.VERDICT)
else:
    import step24_score as SC
    r = SC.score(home, [PL.stem(0), PL.stem(2)], home / PL.VERDICT)
    print(json.dumps({"outcome": r["outcome"], "d5": r["d5"]["status"], "reasons": r["d5"]["reasons"], "values": r["values"], "largest movement (deg, deg, %)": [round(max(abs(x[i]) for x in r["camera_moves_deg_deg_rel"]) * (100 if i == 2 else 1), 2) for i in range(3)],
                      "camera places off, mm": [x[2] for x in r["camera_errors"]["per_camera"]], "moved during": r["cameras_moved_during_the_rig_mm"]}, indent=1))
print(sys.argv[3], round(time.time() - t0), "s")
