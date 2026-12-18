"""D47 step 3 (UNSCORED development result): run the numpy estimator prototype on the probe images and score it.

Estimator inputs: out/images.npz (RGB), calibration.json (fixed cameras, cube design, colour scheme), out/inputs.json
(assumed cube pose from the commanded orientation; wrist-camera extrinsics from arm FK). The estimator imports no
MuJoCo and never opens out/labels.json; only the scoring below reads the labels, after estimation.

Camera sets compared: rig3 (D21/D27 three fixed cameras), rig3+low, rig3+wrist (A and B), wrist only, all six.
These probe images were looked at while the estimator was written; every number is a DEVELOPMENT result on 10
correlated kinematic states, not a held-out or scored result.
Run (WSL): OMP_NUM_THREADS=1 PYTHONPATH=src python -B experiments/D47_g5_perception/evaluate.py
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
from rubiknetic.perception.camera import Camera, load_calibration  # noqa: E402
from rubiknetic.perception.colour import ColourModel  # noqa: E402
from rubiknetic.perception.cube_model import CubeDesign  # noqa: E402
from rubiknetic.perception.estimator import EstimatorConfig, estimate  # noqa: E402
from rubiknetic.perception.facelets import UNKNOWN  # noqa: E402

SETS = {"rig3": ["rig_az60_el-30", "rig_az270_el15", "rig_az240_el-60"],
        "rig3+low": ["rig_az60_el-30", "rig_az270_el15", "rig_az240_el-60", "low_az30_el15"],
        "rig3+wrist": ["rig_az60_el-30", "rig_az270_el15", "rig_az240_el-60", "wristA", "wristB"],
        "wrist_only": ["wristA", "wristB"],
        "all6": ["rig_az60_el-30", "rig_az270_el15", "rig_az240_el-60", "low_az30_el15", "wristA", "wristB"]}


def run(cfg: EstimatorConfig = EstimatorConfig(), out_name: str = "results.json") -> dict:
    rgb = np.load(HERE / "out" / "images.npz")["rgb"]
    names = list(np.load(HERE / "out" / "images.npz")["cameras"])
    cal = json.loads((HERE / "calibration.json").read_text())
    fixed = {c.name: c for c in load_calibration(HERE / "calibration.json")}
    design = CubeDesign(**cal["meta"]["design"])
    scheme = cal["meta"]["colour_scheme"]
    model = ColourModel(tuple(scheme), np.array([scheme[k] for k in scheme], float))
    inputs = json.loads((HERE / "out" / "inputs.json").read_text())["states"]
    est_out = {}
    for sname, cams_wanted in SETS.items():
        rows = []
        for st in inputs:
            si = st["index"]
            wrist = {c["name"]: Camera.from_dict(c) for c in st["wrist_cameras_fk"]}
            cams = [fixed[n] if n in fixed else wrist[n] for n in cams_wanted]
            imgs = [rgb[si, names.index(n)] for n in cams_wanted]
            t0 = time.perf_counter()
            e = estimate(imgs, cams, design, np.array(st["assumed_cube_pose"]["R"]),
                         np.array(st["assumed_cube_pose"]["t"]), model, cfg)
            rows.append({"index": si, "estimate_s": time.perf_counter() - t0, **e.summary()})
        est_out[sname] = rows

    # ---- scoring (labels read only here) ----
    labels = json.loads((HERE / "out" / "labels.json").read_text())["states"]
    score = {}
    for sname, rows in est_out.items():
        per = []
        for r, lab in zip(rows, labels):
            truth = lab["truth_facelets"]
            f = r["facelets"]
            known = [i for i in range(54) if f[i] != UNKNOWN]
            wrong = [i for i in known if f[i] != truth[i]]
            st_ok = r["state"] == truth if r["label"] == "KNOWN" else None
            per.append({"index": r["index"], "condition": lab["condition"], "orientation": lab["orientation"],
                        "arm_B": lab["arm_B"], "facelets_known": len(known), "facelets_wrong": len(wrong),
                        "wrong_facelets": [(i, f[i], truth[i], r["margin"][i]) for i in wrong],
                        "state_label": r["label"], "state_reason": r["state_reason"], "state_correct": st_ok,
                        "estimate_s": round(r["estimate_s"], 3)})
        nk = sum(p["facelets_known"] for p in per)
        nw = sum(p["facelets_wrong"] for p in per)
        rep = [p for p in per if p["state_label"] == "KNOWN"]
        score[sname] = {"cameras": SETS[sname], "n_states": len(per),
                        "facelet_coverage": round(nk / (54 * len(per)), 4),
                        "facelet_accuracy_on_known": round(1 - nw / nk, 4) if nk else None,
                        "facelets_known_wrong": nw,
                        "states_reported": len(rep), "states_correct": sum(bool(p["state_correct"]) for p in rep),
                        "states_confident_wrong": sum(p["state_correct"] is False for p in rep),
                        "estimate_s_median": float(np.median([p["estimate_s"] for p in per])),
                        "per_state": per}
    res = {"status": "UNSCORED DEVELOPMENT RESULT (probe images seen during development; 10 correlated states)",
           "config": cfg.__dict__, "score": score, "estimates": est_out}
    (HERE / out_name).write_text(json.dumps(res, indent=1))
    return res


VARIANTS = {"refine_pose_6dof": EstimatorConfig(refine_pose=True),
            "refine_pose_translation_only": EstimatorConfig(refine_pose=True, refine_max_deg=0.0)}


def main() -> None:
    var = {}
    for name, cfg in VARIANTS.items():
        r = run(cfg, out_name=f"_tmp_{name}.json")
        var[name] = {"config": r["config"], "score": {k: {kk: vv for kk, vv in s.items() if kk != "per_state"} | {
            "wrong_facelets_by_state": {p["index"]: p["wrong_facelets"] for p in s["per_state"] if p["wrong_facelets"]},
            "refined_pose_by_state": {e["index"]: e["pose_refinement"] for e in r["estimates"][k]}}
            for k, s in r["score"].items()}}
        (HERE / f"_tmp_{name}.json").unlink()
    (HERE / "results_variants.json").write_text(json.dumps({"status": "UNSCORED DEVELOPMENT RESULT", **var}, indent=1))
    for name, v in var.items():
        for k, s in v["score"].items():
            print(f"variant {name:30s} {k:12s} cover {s['facelet_coverage']:.3f} acc {s['facelet_accuracy_on_known']} "
                  f"wrong {s['facelets_known_wrong']} reported {s['states_reported']} correct {s['states_correct']} "
                  f"confident-wrong {s['states_confident_wrong']}")
    res = run()
    print(f"{'set':12s} {'cover':>6s} {'acc':>7s} {'fw':>3s} {'rep':>4s} {'ok':>3s} {'wrong':>5s} {'t_s':>5s}")
    for k, s in res["score"].items():
        print(f"{k:12s} {s['facelet_coverage']:6.3f} {s['facelet_accuracy_on_known'] or 0:7.4f} "
              f"{s['facelets_known_wrong']:3d} {s['states_reported']:4d} {s['states_correct']:3d} "
              f"{s['states_confident_wrong']:5d} {s['estimate_s_median']:5.2f}")
        for p in s["per_state"]:
            print("   ", p["index"], p["condition"], p["orientation"], p["arm_B"], p["facelets_known"],
                  p["facelets_wrong"], p["state_label"], p["state_reason"], p["state_correct"], p["wrong_facelets"][:3])


if __name__ == "__main__":
    sys.exit(main())
