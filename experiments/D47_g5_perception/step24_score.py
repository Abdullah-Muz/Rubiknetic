"""D47 step 24 (DEVELOPMENT; UNSCORED), SCORING SIDE, one rig, in a process of its own: the calibration that d5 judged against the labels, and the outcome of the rig. Opens labels only after the verdict exists. No MuJoCo.
The measuring functions, lines and outcomes are those of R5 (step20_score_r1.py, step23_score.py), unchanged. The truth is the cameras of the last part.
  python step24_score.py R6 RIG       started by step24_run.py; writes out/R6/rig<n>/score.json once"""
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
import step23_score as S23  # noqa: E402
import step24_plan as PL  # noqa: E402
import step24_verdict as V  # noqa: E402

CAMERA = S23.PLAN_CAMERA
AGAIN_DIFFER = "NOT the same pictures although nothing moved: name it in the report"


def measure(cams: list[dict], labels: list[dict], shapes: list[Path], edge_residual: float) -> tuple[dict, list]:
    """All lines of step 20 and the place of the cube within 120 mm. ``labels``: of all parts; ``shapes``: robot shapes of the parts that were fitted."""
    est, true = ([SC.Camera.from_dict(c) for c in x] for x in (cams, labels[-1]["cameras"]))
    per = np.array([SC.camera_errors(a, b) for a, b in zip(est, true)])
    v = dict(zip(CAMERA, per.max(0).tolist()))
    fitted = [s for d in labels[:-1] for s in d["states"]]
    poses = [(np.array(s["cube_pose"]["R"]), np.array(s["cube_pose"]["t"])) for s in fitted]
    v["cube_120_mm"] = S23.cube_error(cams, labels[-1]["cameras"], labels[:-1])
    v["edge_residual_px"] = edge_residual
    sh = np.array([[SC.sticker_shift(a, b, *p) for p in poses] for a, b in zip(est, true)])
    v.update(sticker_mean_shift_px=float(sh[..., 0].max()), sticker_residual_px=float(sh[..., 1].max()))
    acc, first = [([], []) for _ in true], 0
    for d, f in zip(labels, shapes):
        shape, pos, mat = SC.load_shapes(f)
        for k in range(len(pos)):
            Rc, tc = poses[first + k]
            for i, (a, b) in enumerate(zip(est, true)):
                mid = b.project(tc[None])[0][0]
                reach = SC.NEAR * float(np.linalg.norm(b.project(SC.EP.cube_corners(SC.DESIGN, Rc, tc))[0] - mid, axis=1).max())
                for s, ps, ms in zip(shape, pos[k], mat[k]):
                    x, w = SC.outline_shift(s, ms, ps, a, b, mid, reach)
                    acc[i][0].append(x)
                    acc[i][1].append(w)
        first += len(d["states"])
    sil = [SC.percentile(np.concatenate(x), np.concatenate(w), 99) for x, w in acc]
    v["silhouette_p99_px"] = None if None in sil else max(sil)
    return v, per.tolist()


def score(folder: Path, stems: list[str], verdict: Path, may_move: bool = False) -> dict:
    """``may_move``: only for the rehearsal, whose second rig has a camera moved on purpose."""
    if not verdict.exists():
        raise SystemExit("labels stay closed: this rig has no verdict")
    raw = verdict.read_bytes()
    d = json.loads(raw)
    lab = [json.loads((folder / f"{s}_labels.json").read_text(encoding="utf-8")) for s in stems]
    grip = [(np.array(s["cube_in_gripper"]["R"]), np.array(s["cube_in_gripper"]["t"])) for x in lab for s in x["states"]]
    if any(np.abs(R - grip[0][0]).max() > 1e-6 or np.abs(t - grip[0][1]).max() > 1e-6 for R, t in grip):
        raise SystemExit("the cube is not at one place in the gripper")
    moved = [max(1e3 * float(np.linalg.norm(np.subtract(x["cameras"][i]["pos"], lab[-1]["cameras"][i]["pos"]))) for x in lab) for i in range(4)]
    if max(moved) > 0 and not may_move:
        raise SystemExit(f"the cameras are not the same in all parts (mm: {np.round(moved, 4).tolist()})")
    a = d["pictures_shown_again"]
    v, per = measure(d["cams_judged"], lab, [folder / f"{s}_robot_labels.npz" for s in stems[:-1]], d["diagnostics"].get("rms_px_unrounded")) if d["cams_judged"] else ({}, [])
    inside, good = S23.judge(v)
    name, words = S23.OUTCOMES[(d["status"], good)]
    plan = {k: None if v.get(k) is None else bool(v[k] <= SC.LINES[k]) for k in CAMERA}
    return {"status": "UNSCORED DEVELOPMENT (D47 step 24)", "outcome": name, "words": words, "good": good, "d5": {k: d[k] for k in ("status", "reasons", "values")}, "values": {k: None if x is None else round(x, 4) for k, x in v.items()},
            "lines": S23.LINES, "inside": inside, "d3_decides_nothing": d["d3"], "plan_camera_lines_decide_nothing": {"all_met": None if None in plan.values() else all(plan.values()), **plan},
            "camera_errors": {"columns": list(CAMERA), "per_camera": np.round(per, 4).tolist()}, "camera_moves_deg_deg_rel": lab[0].get("rig_move_deg_deg_rel"), "cameras_moved_during_the_rig_mm": np.round(moved, 4).tolist(),
            "poses_replaced_for_contact": sum(s["attempt"] > 0 for x in lab[:-1] for s in x["states"]), "pictures_shown_again": {**a, "meaning": "the same pictures: this test of d5 had nothing to find" if a["same_bit_for_bit"] == a["of"] else AGAIN_DIFFER}, "verdict_sha256": SC.hashlib.sha256(raw).hexdigest(), "seconds_of_the_verdict": d["seconds"]}


def summary(trial: PL.Trial, per_rig: list[dict | None], more: dict) -> dict:
    """The trial as a whole (protocol section 5). ``per_rig``: score of every rig, None if it has none."""
    o = [None if r is None else r["outcome"] for r in per_rig]
    n, fails, passes = len(o), sum(x == "FAIL" for x in o), sum(x == "PASS" for x in o)
    if "FAIL, SERIOUS" in o:
        name, words = "SERIOUS", "a bad setup was accepted: d5 is not used any more, all tests that need a calibration stop, cause first"
    elif fails >= 2:
        name, words = "NOT THIS WAY", "two or more setups were refused: S8a is not planned with d5 as it is"
    elif passes == n:
        name, words = "ALL ACCEPTED AND GOOD", "planning of S8a goes on; no rate follows from so few"
    elif passes + fails == n:
        name, words = "MIXED", ("one setup was refused: its cause is explained in writing, from the files of this trial, and read before S8a is planned further; if the cause is not found, S8a is planned further only with the user's word; "
                                "the setup is not repeated and d5 is not changed")
    else:
        name, words = "NOT FINISHED", "at least one setup has no reading"
    broken = [i for i, r in enumerate(per_rig) if r and r["d5"]["status"] == "CALIBRATED" and r["plan_camera_lines_decide_nothing"]["all_met"] is False]
    differ = [i for i, r in enumerate(per_rig) if r and (a := r.get("pictures_shown_again")) and a["same_bit_for_bit"] != a["of"]]
    lone = [i for i, r in enumerate(per_rig) if r and r.get("not_scored")]
    return {"status": "UNSCORED DEVELOPMENT (D47 step 24)", "trial": trial.name, "outcome": name, "words": words, "outcomes": o, "accepted_rigs_that_break_the_plans_camera_lines": broken,
            "verdict_but_no_score": {str(i): per_rig[i]["words"] for i in lone}, "poses_shown_again_were_other_pictures": {str(i): AGAIN_DIFFER for i in differ},
            "beside": [S23.BESIDE, "R5 (2026-12-25): accepted and good once, for the unmoved cameras; a camera moved on purpose was noticed. The size of the cube came out 0.24 % too small there and 0.25 % in R1, cause unknown.",
                       f"{n} setups give no rate. The cameras were moved by at most 1.5 degrees and 1.5 %; the 2 to 5 of S8a were not tried.",
                       "After the user's yes (P-254, page 65008682) and before the first picture the second reader asked for changes; they are listed in STEP24_R6_PROTOCOL.md section 10 and have to be named in the report."], "rigs": per_rig, **more}


if __name__ == "__main__":
    t, rig = PL.TRIALS[sys.argv[1]], int(sys.argv[2])
    home = t.rig(rig)
    if (home / PL.SCORE).exists():
        raise SystemExit("scored already; a finished score is final")
    res = score(home, [PL.stem(p) for p in range(len(PL.PARTS))], home / PL.VERDICT)
    V.write_once(home / PL.SCORE, res)
    print("rig", rig, "OUTCOME:", res["outcome"], "-", res["words"])
