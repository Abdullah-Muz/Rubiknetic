"""D47 step 23 (DEVELOPMENT; UNSCORED): the whole chain of R5 before any render. Each step is its own call, in this order; FOLDER is new and lies outside the experiment folder:
  python step23_rehearsal.py render FOLDER     the render script for T5, parts 0 and 2 of R5 and the moved camera (R5M) to its end, MuJoCo replaced by the stand-ins of step 20
  python step23_rehearsal.py verdict FOLDER    the verdict program on real files of full size: the 80 rendered poses of R1 and their first 8 again, under R5's names. Gives the time from pictures to verdict
  python step23_rehearsal.py moved FOLDER      the second verdict, with the same 8 poses under the name of the moved camera (no picture of a moved camera exists)
  python step23_rehearsal.py score FOLDER      the scoring of both, saving included; then FOLDER is deleted
**R1's pictures are spent and no part of R5.** They serve as real files only. Verdict and errors are neither printed nor kept: they are no reading, neither of R1 nor of R5. Result: results_step23_rehearsal.json (tests, seconds,
memory); "ok" only when all steps passed with the same, committed code."""
from __future__ import annotations

import contextlib
import io
import json
import resource
import shutil
import sys
import time
from pathlib import Path

if __name__ == "__main__":                                               # as a program only: an import must not switch MuJoCo off for others
    sys.modules["mujoco"] = None
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402

WHAT, AGAIN = ("render", "verdict", "moved", "score"), 8


def render(home: Path) -> dict:
    import step20_rehearsal as RH
    home = home / "stand_in"
    out = home / "out"
    out.mkdir(parents=True)
    shutil.copy(HERE / "results_step19_reach.json", home)
    for x in ("step23_trial_ok.json", "step18_s1_R5_p0+1_nominal.json"):   # the script asks whether they are there; here they say nothing
        (out / x).write_text("{}")
    for k, v in RH.stand_ins(False).items():
        sys.modules[k] = v
    RH.RS.HERE, RH.P.refusals = home, lambda: []
    RH.RS.CS.code_state = lambda: {"commit": "0" * 40, "clean": True, "differs": [], "files": 0}
    with contextlib.redirect_stdout(io.StringIO()):
        for run, part in (("T5", 0), ("R5", 0), ("R5", 2), ("R5M", 0)):
            RH.RS.render(run, part, None)
    get = lambda s: json.loads((out / s).read_text(encoding="utf-8"))  # noqa: E731
    a, b, m = (get(f"step18_{x}_inputs.json") for x in ("R5_p0", "R5_p2", "R5M_p0"))
    la, lb, lm, t = (get(f"step18_{x}_labels.json") for x in ("R5_p0", "R5_p2", "R5M_p0", "T5_p0"))
    rgb = [np.load(out / f"step18_{x}_images.npz")["rgb"] for x in ("R5_p0", "R5_p2", "R5M_p0")]
    want, arm = [x for x in RH.P.plan("R5") if x["part"] == 0], RH.A.Arm()
    off = max(np.linalg.norm(np.array(s["gripper_pose"]["t"]) - arm.fk(x["q"])[0][1]) for s, x in zip(a["states"], want))
    grip = [np.array(s["cube_in_gripper"]["t"]) for x in (la, lb, lm) for s in x["states"]]
    i, mm = RH.P.MOVED
    gone = [np.subtract(p["pos"], q["pos"]) for p, q in zip(lm["cameras"], la["cameras"])]
    changed = [int((rgb[0][k] != rgb[2][k]).any()) for k in range(4 * AGAIN)]
    return {"160, 32 and 32 pictures": [len(x) for x in rgb] == [160, 32, 32], "poses in order": [[s["pose"] for s in x["states"]] for x in (a, b, m)] == [list(range(40)), list(range(AGAIN)), list(range(AGAIN))],
            "the planned poses are rendered (0.02 mm)": off < 2e-5, "one grasp in all parts": max(np.linalg.norm(g - grip[0]) for g in grip) < 1e-9,
            "the first poses again: same gripper, same cube": all(p["gripper_pose"] == q["gripper_pose"] for x in (b, m) for p, q in zip(a["states"], x["states"]))
            and all(p["cube_pose"] == q["cube_pose"] for x in (lb, lm) for p, q in zip(la["states"], x["states"])),
            "nothing moved: same pictures": (rgb[0][:32] == rgb[1]).all(),
            "only the named camera is moved, by the named way": abs(np.linalg.norm(gone[i]) - 1e-3 * mm) < 1e-9 and abs(gone[i] @ np.array(la["cameras"][i]["forward"])) < 1e-9 and all(not np.any(g) for j, g in enumerate(gone) if j != i),
            "and only its pictures change": all(sum(changed[j::4]) == (AGAIN if j == i else 0) for j in range(4)), "T5 is the state of the trial": t["states"][0]["seed"] == RH.P.TRIAL_SEED and len(t["cameras"]) == 4}


def real_files(to: Path) -> None:
    """R1's parts 0 and 1 as parts 0 and 1 of R5; the first 8 poses of part 0 as part 2 and as R5M."""
    to.mkdir(parents=True)
    o = HERE / "out"
    for new, src, run, part in (("R5_p0", 0, "R5", 0), ("R5_p1", 1, "R5", 1), ("R5_p2", 0, "R5", 2), ("R5M_p0", 0, "R5M", 0)):
        a, b, short = f"step18_R1_p{src}", f"step18_{new}", new in ("R5_p2", "R5M_p0")
        for kind in ("inputs", "labels"):
            d = json.loads((o / f"{a}_{kind}.json").read_text(encoding="utf-8"))
            (to / f"{b}_{kind}.json").write_text(json.dumps({**d, "run": run, "part": part, "states": d["states"][:AGAIN if short else 40]}), encoding="utf-8")
        if short:
            np.savez_compressed(to / f"{b}_images.npz", rgb=np.load(o / f"{a}_images.npz")["rgb"][:4 * AGAIN])
        else:
            for kind in ("images", "robot_labels"):
                shutil.copy(o / f"{a}_{kind}.npz", to / f"{b}_{kind}.npz")


def one_verdict(f: Path, run: str) -> tuple[dict, dict]:
    import step23_verdict as V
    t0 = time.time()
    with contextlib.redirect_stdout(io.StringIO()):
        V.main(f, run)
    sec = round(time.time() - t0)
    d = json.loads((f / V.NAMES[run]).read_text(encoding="utf-8"))
    try:
        V.allowed(f, run)
        again = True
    except SystemExit:
        again = False
    v = d["d5"]["values"]
    return ({"it ends with a verdict and saves it": d["d5"]["status"] in ("CALIBRATED", "NOT_CALIBRATED"),
             "every test of d5 gave a number": all(k in v for k in ("quarters_px", "again_px", "two_sd_cube_mm", "size_pct")) and max(v["quarters_px"] + v["again_px"]) < 99,
             "arms are called not measured": v["arms"] == "not measured, exact in the simulation", "d3 stands beside it": d["status"] in ("CALIBRATED", "NOT_CALIBRATED"),
             "the pictures shown again are compared": d["pictures_shown_again"]["same_bit_for_bit"] == d["pictures_shown_again"]["of"] == 4 * AGAIN, "no second verdict": not again,
             "the second verdict has the calibration of the first": d.get("same_calibration_as_R5", run == "R5")}, {"pictures_to_verdict_seconds": sec, "parts_seconds": d["seconds"]})


def verdict(home: Path) -> tuple[dict, dict]:
    real_files(home / "real")
    return one_verdict(home / "real", "R5")


def moved(home: Path) -> tuple[dict, dict]:
    return one_verdict(home / "real", "R5M")


def score(home: Path) -> dict:
    import step20_score_r1 as SC
    import step23_score as S
    f = home / "real"
    SC.save(S.score(f), f / "report.json")
    SC.save(S.moved(f), f / "report_moved.json")
    r, m = (json.loads((f / x).read_text(encoding="utf-8")) for x in ("report.json", "report_moved.json"))
    out = {"the four lines are measured": None not in r["inside"].values() and set(r["inside"]) == set(S.LINES), "an outcome is named": r["outcome"] in {x for x, _ in S.OUTCOMES.values()},
           "the plan's camera lines stand beside it": r["plan_camera_lines_decide_nothing"]["all_met"] is not None and len(r["camera_place_errors_mm"]) == 4, "R1 is named": "R1" in r["beside"],
           "the moved camera: a camera that did not move is not called noticed": m["outcome"] != "NOTICED" and max(m["moved_mm_per_camera"]) == 0 and m["cube_120_mm_against_the_moved_cameras"] is not None}
    shutil.rmtree(home)                                                  # verdict and errors on R1's pictures are not kept
    return {**out, "the folder is deleted": not home.exists()}


def main() -> int:
    import step20_code_state as CS
    state = CS.code_state                                                # the stand-ins replace it for the render script
    what, home, f = sys.argv[1], Path(sys.argv[2]).resolve(), HERE / "results_step23_rehearsal.json"
    if what not in WHAT or HERE in (home, *home.parents) or home in HERE.parents or home.name != "g5_r5_rehearsal":
        raise SystemExit("one step, and a folder named g5_r5_rehearsal outside the experiment folder")
    d = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"status": "REHEARSAL (D47 step 23): no render, no reading of R1 or R5", "steps": {}}
    t0, more = time.time(), {}
    r = {"render": render, "verdict": verdict, "moved": moved, "score": score}[what](home)
    if isinstance(r, tuple):
        r, more = r
    code = state()                                                       # now all programs of this step are loaded
    if not code["clean"]:
        raise SystemExit(f"a rehearsal with uncommitted code does not count: {code['differs']}")
    tests = {k: bool(v) for k, v in r.items()}
    d["steps"][what] = {"tests": tests, "seconds": round(time.time() - t0), "rss_mb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024, "commit": code["commit"], **more}
    d["ok"] = all(k in d["steps"] and all(d["steps"][k]["tests"].values()) for k in WHAT) and len({x["commit"] for x in d["steps"].values()}) == 1
    f.write_text(json.dumps(d, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(what, json.dumps(d["steps"][what]), "| all steps ok:", d["ok"])
    return 0 if all(tests.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
