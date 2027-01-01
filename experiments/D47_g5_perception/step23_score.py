"""D47 step 23, R5 (DEVELOPMENT; UNSCORED), SCORING SIDE: the calibration against its labels, and the outcome. STEP23_R5_PROTOCOL.md sections 3 and 4. No MuJoCo. Opens labels only after the verdict of d5 exists.
Measuring is that of step 20 (step20_score_r1.score); the place of the cube is added at the 29 places within 120 mm that d5 vouches for.
  python step23_score.py            writes results_step23_r5_score.json once
  python step23_score.py moved      afterwards: was the camera moved on purpose noticed? writes results_step23_r5_moved.json once; it cannot change the first outcome"""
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
import step20_score_r1 as SC  # noqa: E402
import step22_d5 as D5  # noqa: E402
import step23_verdict as V  # noqa: E402

FILES = {"R5": "results_step23_r5_score.json", "R5M": "results_step23_r5_moved.json"}
LINES = {"cube_120_mm": 0.35, "sticker_mean_shift_px": 3.0, "sticker_residual_px": 0.5, "silhouette_p99_px": 2.0}               # the lines of d5's counted test
PLAN_CAMERA = ("across_axis_deg", "roll_deg", "position_mm", "principal_point_px", "focal_pct")
OUTCOMES = {("CALIBRATED", True): ("PASS", "accepted and good"), ("CALIBRATED", False): ("FAIL, SERIOUS", "accepted and bad: d5 is not safe on rendered pictures"),
            ("CALIBRATED", None): ("NO READING", "accepted, but a line could not be measured"), ("NOT_CALIBRATED", True): ("FAIL", "refused and good"),
            ("NOT_CALIBRATED", False): ("FAIL", "refused and bad"), ("NOT_CALIBRATED", None): ("FAIL", "refused, not completely measured")}
BESIDE = ("R1 (80 random poses, checker d3) was not passed on 2026-12-24 (P-237). d5 is the third development after that result was seen; it drops the 1 mm line of the plan for each camera's place. "
          "The pose list was checked beforehand (every camera must see the cube). Arms: not measured, exact in the simulation. One run, one camera placement, simulation: no rate follows.")
ONE_CASE = "One case of a bad setup on rendered pictures: one camera, one direction, moved by us, after the last pose. No rate follows, and nothing about movements during the poses."


def judge(values: dict) -> tuple[dict, bool | None]:
    """(inside each line, good). A missed line decides also when another one is missing."""
    inside = {k: None if values.get(k) is None or not np.isfinite(values[k]) else bool(values[k] <= v) for k, v in LINES.items()}
    return inside, False if False in inside.values() else None if None in inside.values() else True


def read(out: Path, name: str) -> dict:
    return json.loads((out / name).read_text(encoding="utf-8"))


def cube_error(cams: list, true: list, labels: list[dict]) -> float:
    """Largest error (mm) of the place of the cube at d5's 29 places round the middle of the 80 poses."""
    est, lab = ([SC.Camera.from_dict(c) for c in x] for x in (cams, true))
    S = [s for x in labels for s in x["states"]]
    mid, R = np.mean([s["cube_pose"]["t"] for s in S], 0), np.array(S[0]["cube_pose"]["R"])
    return max(1e3 * float(SC.R.S17.cube_shift_by_calibration(est, lab, R, mid + p)[0]) for p in D5.PLACES)


def score(out: Path = HERE / "out") -> dict:
    if not (out / V.NAMES["R5"]).exists():
        raise SystemExit("labels stay closed: R5 has no verdict")
    d = read(out, V.NAMES["R5"])
    r = SC.score("nominal", out, run="R5")
    lab = [read(out, f"step18_R5_p{p}_labels.json") for p in (0, 1, 2)]
    if any(x["cameras"] != lab[0]["cameras"] for x in lab):
        raise SystemExit("the cameras are not the same in all parts")
    v = dict(r.get("values") or {})
    cams = d["cams"] or d["diagnostics"].get("rejected_cams")
    if cams:
        v["cube_120_mm"] = cube_error(cams, lab[0]["cameras"], lab[:2])
    inside, good = judge(v)
    name, words = OUTCOMES[(d["d5"]["status"], good)]
    plan = {k: None if v.get(k) is None else bool(v[k] <= SC.LINES[k]) for k in PLAN_CAMERA}
    a = d["pictures_shown_again"]
    return {"status": "UNSCORED DEVELOPMENT (D47 step 23)", "outcome": name, "words": words, "d5": d["d5"], "good": good, "values": {k: None if x is None else round(x, 4) for k, x in v.items()}, "lines": LINES,
            "inside": inside, "beside": BESIDE, "poses_shown_again": {**a, "meaning": "the same pictures: this test of d5 had nothing to find" if a["same_bit_for_bit"] == a["of"] else "NOT the same pictures although nothing moved: name it in the report"},
            "poses_replaced_for_contact": sum(s["attempt"] > 0 for x in lab[:2] for s in x["states"]), "d3_decides_nothing": {"status": d["status"], "reasons": d["reasons"]},
            "plan_camera_lines_decide_nothing": {"all_met": None if None in plan.values() else all(plan.values()), **plan}, "camera_place_errors_mm": [x[2] for x in r.get("per_camera", [])],
            "pictures_sha256": d["pictures_sha256"], "seconds": d["seconds"], "more": {k: r[k] for k in r if k not in ("values", "inside", "good", "meaning", "lines", "d3", "reasons", "status")}}


def noticed(status: str, before: list | None, after: list | None, limit: float, i: int = P.MOVED[0]) -> tuple[str, str]:
    """Outcome of the moved camera: d5's status with the moved pictures, its values of the repeated poses per camera before and after, its limit, the number of the moved camera."""
    if not before or not after or None in (before[i], after[i]):
        return "NO READING", "d5 has no value for the repeated poses, because there is no fit"
    if before[i] > limit:
        return "NO READING", "d5 named this camera already when nothing had moved"
    if after[i] > limit and status == "NOT_CALIBRATED":
        return "NOTICED", "refused, with a value for the moved camera above the limit" if after[i] < 99 else "refused, but without a size: the pictures do not agree with one movement"
    return "NOT NOTICED, SERIOUS", "the moved camera stays below the limit: d5 is not safe on rendered pictures"


def moved(out: Path = HERE / "out") -> dict:
    if not all((out / x).exists() for x in V.NAMES.values()):
        raise SystemExit("both verdicts are needed first")
    a, b = (read(out, V.NAMES[r]) for r in ("R5", "R5M"))
    lab = [read(out, f"step18_R5_p{p}_labels.json") for p in (0, 1)]
    late = read(out, "step18_R5M_p0_labels.json")
    gone = [1e3 * float(np.linalg.norm(np.subtract(x["pos"], y["pos"]))) for x, y in zip(late["cameras"], lab[0]["cameras"])]
    va, vb = (x["d5"]["values"].get("again_px") for x in (a, b))
    name, words = noticed(b["d5"]["status"], va, vb, b["d5"]["limit_again_px"])
    cams = b["cams"] or b["diagnostics"].get("rejected_cams")
    e = cube_error(cams, late["cameras"], lab) if cams else None
    return {"status": "UNSCORED DEVELOPMENT (D47 step 23)", "outcome": name, "words": words, "camera_moved": P.MOVED[0], "moved_mm_per_camera": np.round(gone, 4).tolist(), "again_px_nothing_moved": va, "again_px_moved": vb,
            "limit_px": b["d5"]["limit_again_px"], "d5": b["d5"], "first_verdict": a["d5"]["status"], "same_calibration_as_R5": b["same_calibration_as_R5"], "pictures_shown_again": b["pictures_shown_again"],
            "cube_120_mm_against_the_moved_cameras": None if e is None else round(e, 4), "setup_is_bad": None if e is None else bool(e > LINES["cube_120_mm"]), "note": ONE_CASE}


def main() -> None:
    if sys.argv[1:] not in ([], ["moved"]):
        raise SystemExit("step23_score.py [moved]")
    run = "R5M" if sys.argv[1:] else "R5"
    f = HERE / FILES[run]
    if f.exists():
        raise SystemExit("scored already; a finished score is final")
    r = moved() if run == "R5M" else score()
    SC.save(r, f)
    print(json.dumps({k: v for k, v in r.items() if k != "more"}, indent=1))
    print("OUTCOME:", r["outcome"], "-", r["words"])


if __name__ == "__main__":
    main()
