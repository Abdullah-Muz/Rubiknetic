"""D47 step 24 (DEVELOPMENT; UNSCORED), ESTIMATION SIDE, one rig, in a process of its own: one fit of its 80 poses, one verdict of d5 (step22_d5.py as in 585c3edc). The guard of step 17 blocks labels, robot shapes, the
design calibration and MuJoCo. d3's own verdict is written beside it and decides nothing.
  python step24_verdict.py R6 RIG       started by step24_run.py; writes out/R6/rig<n>/verdict_d5.json once. A verdict is never made a second time.

Other than step23_verdict.py: ``cams_judged`` always holds the four cameras that d5 has judged, also after a refusal; ``cams`` holds them only if d5 has accepted. ``same_calibration`` compares the judged ones."""
from __future__ import annotations

import json
import os
import resource
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
ARMS = "exact in the simulation"


def same_calibration(a: dict, b: dict) -> bool | None:
    """Do two verdict files rest on the same calibration? Compares the cameras that d5 judged and everything the fit reported. None: a file has no fit, so there is nothing to compare."""
    if not a.get("cams_judged") or not b.get("cams_judged"):
        return None
    return all(a[k] == b[k] for k in ("cams_judged", "d3", "diagnostics"))


def write_once(path: Path, d: dict) -> None:
    """The whole file or no file, and never over an existing one."""
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(json.dumps(d, allow_nan=False))
        f.flush()
        os.fsync(f.fileno())
    from step24_plan import patient
    patient(lambda: os.link(tmp, path))                                  # fails if there is a verdict
    tmp.unlink()


def verdict(folder: Path, parts: list[dict], out: Path, real: bool = True) -> dict:
    """``parts``: arguments of step24_pictures.load for the three parts, the last one with the first poses shown again."""
    if out.exists():
        raise SystemExit("this rig has its verdict; there is no second one, whatever the reason")
    import step17_estimate as S
    S.install_guard()
    import step18_rig_fit as RF
    import step18_s1_from_renders as S1
    import step19_accept as AC
    import step20_code_state as CS
    import step22_d5 as D5
    import step24_pictures as PI
    from rubiknetic.perception.cube_model import CubeDesign
    code = CS.code_state()
    if real and not code["clean"]:
        raise SystemExit(f"no verdict with uncommitted code: {code['differs']}")
    t0 = time.time()
    p = [PI.load(folder, exposure=AC.R.GAIN, **x) for x in parts]
    late, n = p[-1], len(p[-1]["images"])
    problems = {i: x["problems"][:5] for i, x in enumerate(p) if x["problems"]}
    if any(abs(x["R_gt0"] - p[0]["R_gt0"]).max() > 1e-9 or abs(x["t_gt0"] - p[0]["t_gt0"]).max() > 1e-9 for x in p):
        problems["grasp"] = "the parts do not have the same grasp"
    if n != D5.REPEAT or any(abs(a - b).max() > 1e-9 for x, y in zip(p[0]["grippers"], late["grippers"]) for a, b in zip(x, y)):
        problems["again"] = "the poses shown again are not the first ones"
    if problems:
        raise SystemExit(f"NO VALID PICTURES, this is not a verdict: {problems}")
    inp = {"images": [r for x in p[:-1] for r in x["images"]], "grippers": [g for x in p[:-1] for g in x["grippers"]], **{k: p[0][k] for k in ("R_gt0", "t_gt0", "size")}}
    same = [a == b for a, b in zip(p[0]["raw"], late["raw"])]
    t1, cfg, design = time.time(), AC.config("d3"), CubeDesign(**S.SIZES)
    d3 = RF.calibrate(inp, design, S.COLOURS, cfg)
    t2 = time.time()
    r = D5.judge(inp, {"images": late["images"], "grippers": late["grippers"]}, d3, design, cfg.edges, ARMS)
    judged = [c.to_dict() for c in d3["cams"]] if d3["cams"] else d3["diagnostics"].get("rejected_cams")          # what d5 has looked at, whatever d3 said
    d = S1.plain({"made_by": "step24_verdict", "settings": "d5 of 585c3edc", "code": code, "pictures_sha256": [x["sha256"] for x in p],
                  "status": r["status"], "reasons": r["reasons"], "values": r["values"], "cams": judged if r["status"] == "CALIBRATED" else None, "cams_judged": judged,
                  "pictures_shown_again": {"same_bit_for_bit": sum(same), "of": len(same), "same_per_camera": [sum(same[i::4]) for i in range(4)]},
                  "d3": {"status": d3["status"], "reasons": d3["reasons"], "note": "decides nothing"}, "diagnostics": d3["diagnostics"],
                  "seconds": {"load": round(t1 - t0), "fit": round(t2 - t1), "d5": round(time.time() - t2)}, "rss_mb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024})
    write_once(out, d)
    print("d5:", d["status"], d["reasons"], "| seconds", d["seconds"], "| MB", d["rss_mb"])
    return d


def as_step(f) -> None:
    """Runs ``f`` as a program of its own. Pictures that are not valid are no error of the program: exit 6, and the trial ends (protocol section 6)."""
    try:
        f()
    except SystemExit as e:
        if isinstance(e.code, str) and e.code.startswith("NO VALID PICTURES"):
            print(e.code)
            raise SystemExit(6) from None
        raise


def parts_of(trial, n: int) -> list[dict]:
    import step24_plan as PL
    return [{"run": PL.RUN, "part": p, "stem": PL.stem(p), "n_poses": k, "noise": trial.noise(n, p), "pattern": trial.pattern(n)} for p, k in enumerate(PL.PARTS)]


if __name__ == "__main__":
    import step24_plan as PL
    t, rig = PL.TRIALS[sys.argv[1]], int(sys.argv[2])
    as_step(lambda: verdict(t.rig(rig), parts_of(t, rig), t.rig(rig) / PL.VERDICT))
