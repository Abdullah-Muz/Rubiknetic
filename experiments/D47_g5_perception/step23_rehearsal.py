"""D47 step 23 (DEVELOPMENT; UNSCORED): the whole chain of R5 before any render. Each step is its own call; FOLDER lies outside the experiment folder:
  python step23_rehearsal.py render FOLDER     the render script for T5 and for parts 0 and 2 of R5 to its end, MuJoCo replaced by the stand-ins of step 20
  python step23_rehearsal.py verdict FOLDER    the verdict program on real files of full size: the 80 rendered poses of R1 and their first 8 again, under R5's names. Gives the time from pictures to verdict
  python step23_rehearsal.py score FOLDER      the scoring of that, saving included
**R1's pictures are spent and no part of R5.** They serve as real files only. Verdict and errors are neither printed nor kept: they are no reading, neither of R1 nor of R5. Result: results_step23_rehearsal.json (tests, seconds,
memory); "ok" only when all three steps passed with the same code."""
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

WHAT, AGAIN = ("render", "verdict", "score"), 8


def render(home: Path) -> dict:
    import step20_rehearsal as RH
    out = home / "out"
    out.mkdir(parents=True)
    shutil.copy(HERE / "results_step19_reach.json", home)
    (out / "step23_trial_ok.json").write_text("{}")                       # the script asks for it; here it says nothing
    for k, v in RH.stand_ins(False).items():
        sys.modules[k] = v
    RH.RS.HERE, RH.P.refusals = home, lambda: []
    RH.RS.CS.code_state = lambda: {"commit": "0" * 40, "clean": True, "differs": [], "files": 0}
    with contextlib.redirect_stdout(io.StringIO()):
        for run, part in (("T5", 0), ("R5", 0), ("R5", 2)):
            RH.RS.render(run, part, None)
    get = lambda s: json.loads((out / s).read_text(encoding="utf-8"))  # noqa: E731
    a, b, t = get("step18_R5_p0_inputs.json"), get("step18_R5_p2_inputs.json"), get("step18_T5_p0_labels.json")
    la, lb = get("step18_R5_p0_labels.json"), get("step18_R5_p2_labels.json")
    rgb = [np.load(out / f"step18_R5_p{p}_images.npz")["rgb"] for p in (0, 2)]
    want, arm = [x for x in RH.P.plan("R5") if x["part"] == 0], RH.A.Arm()
    off = max(np.linalg.norm(np.array(s["gripper_pose"]["t"]) - arm.fk(x["q"])[0][1]) for s, x in zip(a["states"], want))
    grip = [np.array(s["cube_in_gripper"]["t"]) for x in (la, lb) for s in x["states"]]
    return {"160 and 32 pictures": [len(x) for x in rgb] == [160, 32], "poses in order": [[s["pose"] for s in x["states"]] for x in (a, b)] == [list(range(40)), list(range(AGAIN))],
            "the planned poses are rendered (0.02 mm)": bool(off < 2e-5), "one grasp in all parts": max(np.linalg.norm(g - grip[0]) for g in grip) < 1e-9,
            "the first poses again: same gripper, same cube, same pictures": all(p["gripper_pose"] == q["gripper_pose"] for p, q in zip(a["states"], b["states"]))
            and all(p["cube_pose"] == q["cube_pose"] for p, q in zip(la["states"], lb["states"])) and bool((rgb[0][:32] == rgb[1]).all()),
            "T5 is the state of the trial": t["states"][0]["seed"] == RH.P.TRIAL_SEED and len(t["cameras"]) == 4}


def real_files(to: Path) -> None:
    """R1's parts 0 and 1 as parts 0 and 1 of R5, and the first 8 poses of part 0 as part 2."""
    to.mkdir(parents=True)
    o = HERE / "out"
    for i, src in enumerate((0, 1, 0)):
        a, b, n = f"step18_R1_p{src}", f"step18_R5_p{i}", 40 if i < 2 else AGAIN
        for kind in ("inputs", "labels"):
            d = json.loads((o / f"{a}_{kind}.json").read_text(encoding="utf-8"))
            (to / f"{b}_{kind}.json").write_text(json.dumps({**d, "run": "R5", "part": i, "states": d["states"][:n]}), encoding="utf-8")
        if i < 2:
            for kind in ("images", "robot_labels"):
                shutil.copy(o / f"{a}_{kind}.npz", to / f"{b}_{kind}.npz")
        else:
            np.savez_compressed(to / f"{b}_images.npz", rgb=np.load(o / f"{a}_images.npz")["rgb"][:4 * n])


def verdict(home: Path) -> tuple[dict, dict]:
    import step23_verdict as V
    f = home / "real"
    real_files(f)
    t0 = time.time()
    with contextlib.redirect_stdout(io.StringIO()):
        V.main(f)
    sec = round(time.time() - t0)
    d = json.loads((f / V.NAME).read_text(encoding="utf-8"))
    try:
        V.allowed(f)
        again = True
    except SystemExit:
        again = False
    v = d["d5"]["values"]
    return ({"it ends with a verdict and saves it": d["d5"]["status"] in ("CALIBRATED", "NOT_CALIBRATED"), "every test of d5 gave a number": all(k in v for k in ("quarters_px", "again_px", "two_sd_cube_mm", "size_pct"))
             and max(v["quarters_px"] + v["again_px"]) < 99, "arms are called not measured": v["arms"] == "not measured, exact in the simulation", "d3 stands beside it": d["status"] in ("CALIBRATED", "NOT_CALIBRATED"),
             "no second verdict": not again}, {"pictures_to_verdict_seconds": sec, "parts_seconds": d["seconds"]})


def score(home: Path) -> dict:
    import step20_score_r1 as SC
    import step23_score as S
    f = home / "real"
    r = S.score(f)
    SC.save(r, f / "report.json")
    r = json.loads((f / "report.json").read_text(encoding="utf-8"))
    return {"the four lines are measured": None not in r["inside"].values() and set(r["inside"]) == set(S.LINES), "an outcome is named": r["outcome"] in {x for x, _ in S.OUTCOMES.values()},
            "the plan's camera lines stand beside it": r["plan_camera_lines_decide_nothing"]["all_met"] is not None and len(r["camera_place_errors_mm"]) == 4, "R1 is named": "R1" in r["beside"]}


def main() -> int:
    import step20_code_state as CS
    what, home, f = sys.argv[1], Path(sys.argv[2]).resolve(), HERE / "results_step23_rehearsal.json"
    if HERE in (home, *home.parents) or what not in WHAT:
        raise SystemExit("one step and a folder outside the experiment folder")
    t0, more, commit = time.time(), {}, CS.code_state()["commit"]
    r = {"render": render, "verdict": verdict, "score": score}[what](home / "stand_in" if what == "render" else home)
    if what == "verdict":
        r, more = r
    tests = {k: bool(v) for k, v in r.items()}
    d = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"status": "REHEARSAL (D47 step 23): no render, no reading of R1 or R5", "steps": {}}
    d["steps"][what] = {"tests": tests, "seconds": round(time.time() - t0), "rss_mb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024, "commit": commit, **more}
    d["ok"] = all(k in d["steps"] and all(d["steps"][k]["tests"].values()) for k in WHAT) and len({d["steps"][k]["commit"] for k in d["steps"]}) == 1
    f.write_text(json.dumps(d, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(what, json.dumps(d["steps"][what]), "| all steps ok:", d["ok"])
    return 0 if all(tests.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
