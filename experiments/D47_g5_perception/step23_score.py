"""D47 step 23, R5 (DEVELOPMENT; UNSCORED), SCORING SIDE: the calibration against its labels, and the outcome. STEP23_R5_PROTOCOL.md sections 3 and 4. No MuJoCo. Opens labels only after the verdict of d5 exists.
Measuring is that of step 20 (step20_score_r1.score); the place of the cube is added at the 29 places within 120 mm that d5 vouches for.
  python step23_score.py       writes results_step23_r5_score.json once"""
from __future__ import annotations

import json
import sys
from pathlib import Path

if __name__ == "__main__":                                               # as a program only: an import must not switch MuJoCo off for others
    sys.modules["mujoco"] = None
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402

import step20_score_r1 as SC  # noqa: E402
import step22_d5 as D5  # noqa: E402
import step23_verdict as V  # noqa: E402

LINES = {"cube_120_mm": 0.35, "sticker_mean_shift_px": 3.0, "sticker_residual_px": 0.5, "silhouette_p99_px": 2.0}               # the lines of d5's counted test
PLAN_CAMERA = ("across_axis_deg", "roll_deg", "position_mm", "principal_point_px", "focal_pct")
OUTCOMES = {("CALIBRATED", True): ("PASS", "accepted and good"), ("CALIBRATED", False): ("FAIL, SERIOUS", "accepted and bad: d5 is not safe on rendered pictures"),
            ("CALIBRATED", None): ("NO READING", "accepted, but a line could not be measured"), ("NOT_CALIBRATED", True): ("FAIL", "refused and good"),
            ("NOT_CALIBRATED", False): ("FAIL", "refused and bad"), ("NOT_CALIBRATED", None): ("FAIL", "refused, not completely measured")}
BESIDE = ("R1 (80 random poses, checker d3) was not passed on 2026-12-24 (P-237). d5 is the third development after that result was seen; it drops the 1 mm line of the plan for each camera's place. "
          "The pose list was checked beforehand (every camera must see the cube). Arms: not measured, exact in the simulation. One run, one camera placement, simulation: no rate follows.")


def judge(values: dict) -> tuple[dict, bool | None]:
    """(inside each line, good). A missed line decides also when another one is missing."""
    inside = {k: None if values.get(k) is None or not np.isfinite(values[k]) else bool(values[k] <= v) for k, v in LINES.items()}
    return inside, False if False in inside.values() else None if None in inside.values() else True


def score(out: Path = HERE / "out") -> dict:
    d = json.loads((out / V.NAME).read_text(encoding="utf-8")) if (out / V.NAME).exists() else None
    if d is None:
        raise SystemExit("labels stay closed: R5 has no verdict")
    r = SC.score("nominal", out, run="R5")
    lab = [json.loads((out / f"step18_R5_p{p}_labels.json").read_text(encoding="utf-8")) for p in (0, 1, 2)]
    if any(x["cameras"] != lab[0]["cameras"] for x in lab):
        raise SystemExit("the cameras are not the same in all parts")
    v = dict(r.get("values") or {})
    cams = d["cams"] or d["diagnostics"].get("rejected_cams")
    if cams:
        est, true = ([SC.Camera.from_dict(c) for c in x] for x in (cams, lab[0]["cameras"]))
        S = [s for x in lab[:2] for s in x["states"]]
        mid, R = np.mean([s["cube_pose"]["t"] for s in S], 0), np.array(S[0]["cube_pose"]["R"])
        v["cube_120_mm"] = max(1e3 * SC.R.S17.cube_shift_by_calibration(est, true, R, mid + p)[0] for p in D5.PLACES)
    inside, good = judge(v)
    name, words = OUTCOMES[(d["d5"]["status"], good)]
    plan = {k: None if v.get(k) is None else bool(v[k] <= SC.LINES[k]) for k in PLAN_CAMERA}
    return {"status": "UNSCORED DEVELOPMENT (D47 step 23)", "outcome": name, "words": words, "d5": d["d5"], "good": good, "values": {k: None if x is None else round(x, 4) for k, x in v.items()}, "lines": LINES,
            "inside": inside, "beside": BESIDE, "d3_decides_nothing": {"status": d["status"], "reasons": d["reasons"]}, "plan_camera_lines_decide_nothing": {"all_met": None if None in plan.values() else all(plan.values()), **plan},
            "camera_place_errors_mm": [x[2] for x in r.get("per_camera", [])], "pictures_sha256": d["pictures_sha256"], "seconds": d["seconds"], "more": {k: r[k] for k in r if k not in ("values", "inside", "good", "meaning", "lines", "d3", "reasons", "status")}}


def main() -> None:
    f = HERE / "results_step23_r5_score.json"
    if f.exists():
        raise SystemExit("scored already; a finished score is final")
    r = score()
    SC.save(r, f)
    print(json.dumps({k: v for k, v in r.items() if k != "more"}, indent=1))
    print("OUTCOME:", r["outcome"], "-", r["words"])


if __name__ == "__main__":
    main()
