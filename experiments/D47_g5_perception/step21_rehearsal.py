"""D47 step 21 (DEVELOPMENT; UNSCORED): the chain of R1b before any render. Steps, each its own call, FOLDER outside the experiment folder:
  python step21_rehearsal.py render FOLDER    render script for one whole part of R1b to its end, MuJoCo replaced by the stand-ins of step 20 (ray-cast pictures)
  python step21_rehearsal.py load FOLDER      the 320 real pictures of R1, twice, as the four parts of R1b: time and memory of 160 poses
  python step21_rehearsal.py fit FOLDER       fit program on real pictures of R1 in four parts of 12 poses, saving included
  python step21_rehearsal.py score FOLDER     scoring of that, saving included
**R1's pictures are spent and never part of R1b.** They are used here because they are real files. Verdict and errors are not printed and not kept: they would be neither a
new reading of R1 nor one of R1b. Result: results_step21_rehearsal.json (tests, seconds, memory); "ok" is true only when all four steps passed."""
from __future__ import annotations

import contextlib
import functools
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

FEW, WHAT = 12, ("render", "load", "fit", "score")


def render(home: Path, part: int = 1) -> dict:
    import step20_rehearsal as RH
    out = home / "out"
    out.mkdir(parents=True)
    shutil.copy(HERE / "results_step19_reach.json", home)
    for k, v in RH.stand_ins(False).items():
        sys.modules[k] = v
    RH.RS.HERE, RH.P.refusals = home, lambda: []
    RH.RS.CS.code_state = lambda: {"commit": "0" * 40, "clean": True, "differs": [], "files": 0}
    with contextlib.redirect_stdout(io.StringIO()):
        RH.RS.render("R1b", part, None)
    d, lab = (json.loads((out / f"step18_R1b_p{part}_{x}.json").read_text()) for x in ("inputs", "labels"))
    want = [x for x in RH.P.plan("R1b") if x["part"] == part]
    arm = RH.A.Arm()
    off = max(np.linalg.norm(np.array(s["gripper_pose"]["t"]) - arm.fk(x["q"])[0][1]) for s, x in zip(d["states"], want))
    grip = [np.array(s["cube_in_gripper"]["t"]) for s in lab["states"]]
    return {"160 pictures": np.load(out / f"step18_R1b_p{part}_images.npz")["rgb"].shape[0] == 160, "poses 0 to 39 in order": [s["pose"] for s in d["states"]] == list(range(40)),
            "the chosen poses are the ones rendered (0.02 mm)": bool(off < 2e-5), "one grasp": max(np.linalg.norm(g - grip[0]) for g in grip) < 1e-9,
            "no draw replaced (stand-ins know no contact)": all(s["attempt"] == 0 for s in lab["states"])}


def real_files(to: Path, parts, first: int, n: int) -> None:
    """Part i of R1b: poses first .. first+n-1 of part src of R1, numbered from 0."""
    to.mkdir(parents=True)
    for i, (src, a) in enumerate(parts):
        s0, s1 = f"step18_R1_p{src}", f"step18_R1b_p{i}"
        d = json.loads((HERE / "out" / f"{s0}_inputs.json").read_text())
        st = d["states"][a + first:a + first + n]
        k0 = min(k for v in st[0]["rows"].values() for k in v.values())
        for j, s in enumerate(st):
            s["pose"], s["rows"] = j, {c: {e: k - k0 for e, k in v.items()} for c, v in s["rows"].items()}
        (to / f"{s1}_inputs.json").write_text(json.dumps({**d, "run": "R1b", "part": i, "states": st}))
        if n == 40:
            shutil.copy(HERE / "out" / f"{s0}_images.npz", to / f"{s1}_images.npz")
            continue
        import step20_pictures as PI
        rgb = [im for k, im in enumerate(PI.stream(HERE / "out" / f"{s0}_images.npz")) if k0 <= k < k0 + 4 * n]
        np.savez_compressed(to / f"{s1}_images.npz", rgb=np.stack(rgb))
        lab = json.loads((HERE / "out" / f"{s0}_labels.json").read_text())
        (to / f"{s1}_labels.json").write_text(json.dumps({**lab, "run": "R1b", "part": i, "states": lab["states"][a:a + n]}))
        z = np.load(HERE / "out" / f"{s0}_robot_labels.npz")
        np.savez_compressed(to / f"{s1}_robot_labels.npz", **{k: z[k][a:a + n] if k in ("pos", "mat") else z[k] for k in z.files})


def load(home: Path) -> dict:
    import step19_rigs as R
    import step20_pictures as PI
    real_files(home / "load", ((0, 0), (1, 0), (0, 0), (1, 0)), 0, 40)
    inp = PI.load("R1b", [0, 1, 2, 3], "nominal", R.GAIN, home / "load")
    a, b = (inp["images"][k][0].im for k in (0, 80))
    return {"160 poses, 640 pictures": len(inp["images"]) == 160 and all(len(r) == 4 for r in inp["images"]), "no problem named": not any(f["problems"] for f in inp["facts"].values()),
            "every part has its own noise": bool((a != b).any()) and float(np.abs(a.astype(int) - b).mean()) < 10}


def few(module) -> None:
    module.load, module.N_POSES = functools.partial(module.load, n_poses=FEW), FEW


def fit(home: Path) -> dict:
    real_files(home / "fit", ((0, 0), (0, 20), (1, 0), (1, 20)), 0, FEW)
    import step18_s1_from_renders as S1
    import step20_pictures as PI
    few(PI)
    with contextlib.redirect_stdout(io.StringIO()):
        S1.main(["R1b", "0+1+2+3", "nominal"], home / "fit")
    f = S1.result_path(home / "fit", "R1b", [0, 1, 2, 3], "nominal")
    try:
        S1.allowed(home / "fit", "R1b", [0, 1, 2, 3], "nominal")
        again = True
    except SystemExit:
        again = False
    d = json.loads(f.read_text())
    return {"it ends with a verdict and saves it": d["status"] in ("CALIBRATED", "NOT_CALIBRATED") and d["parts"] == [0, 1, 2, 3] and "sd_per_camera" in d["diagnostics"], "no second fit": not again}


def score(home: Path) -> dict:
    import step20_pictures as PI
    import step20_score_r1 as SC
    few(PI)
    r = SC.score("nominal", home / "fit", run="R1b")
    SC.save(r, home / "fit" / "report.json")
    r = json.loads((home / "fit" / "report.json").read_text())
    return {"all ten lines are measured": set(r["values"]) == set(SC.LINES) and None not in r["values"].values(), "edges at the true cameras are reported": len(r["edges_at_true_cameras"]) == 4}


def main() -> int:
    what, home, f = sys.argv[1], Path(sys.argv[2]).resolve(), HERE / "results_step21_rehearsal.json"
    if HERE in (home, *home.parents) or what not in WHAT:
        raise SystemExit("one step and a folder outside the experiment folder")
    t0 = time.time()
    tests = {k: bool(v) for k, v in {"render": render, "load": load, "fit": fit, "score": score}[what](home / "stand_in" if what == "render" else home).items()}
    d = json.loads(f.read_text()) if f.exists() else {"status": "REHEARSAL (D47 step 21): no render, no reading of R1 or R1b", "steps": {}}
    d["steps"][what] = {"tests": tests, "seconds": round(time.time() - t0), "rss_mb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024}
    d["ok"] = all(k in d["steps"] and all(d["steps"][k]["tests"].values()) for k in WHAT)
    f.write_text(json.dumps(d, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(what, json.dumps(d["steps"][what]), "| all steps ok:", d["ok"])
    return 0 if all(tests.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
