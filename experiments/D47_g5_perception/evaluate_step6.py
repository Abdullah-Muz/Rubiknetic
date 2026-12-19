"""D47 step 6 (UNSCORED development check, 2026-12-19): the three step-6 additions to the estimator
  (1) robot occlusion mask from the robot's own forward kinematics (``robot_fk`` -> ``perception.occlusion``),
  (2) camera-alignment alias check (``align_alias_check``),
  (3) saturated orange/yellow rule (``sat_level``),
each alone and combined (``STEP6``), against the frozen step-4 estimator (``STEP4``).

Part E ("existing"): every image already on disk: the step-2 probe (10 states, tuned on in steps 3-4, and also used
to choose the step-6 settings) and the step-5 renders (A: 10 fresh-nuisance states, B: 6 misaligned-layer sets,
C: 2 bumped-camera sets). The step-5 images were the "fresh" test of step 4; for step 6 they are DEVELOPMENT images
(the two step-5 confident wrong facelets and the 2 deg bump motivated the three additions).
Part F ("fresh"): the step-6 renders (``render_step6.py``) with ``STEP6`` frozen and committed before they were made.
Part F runs only if out/step6_images.npz exists.

Robot parts come from the ROBOT joint state of each image set (arm A grasp IK + calibrated gripper, arm B posture,
stand drop), never from the cube's state. Labels are used only to score.
Run (WSL): OMP_NUM_THREADS=1 MUJOCO_GL=egl PYTHONPATH=src python -B experiments/D47_g5_perception/evaluate_step6.py [E|F|EF]
"""
from __future__ import annotations

import json
import sys
import time
from dataclasses import replace
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evaluate_step4 as S4  # noqa: E402
import render_probe as RP  # noqa: E402
import render_step5 as R5  # noqa: E402  (PLAN5 only; its main() is not run)
import robot_fk as FK  # noqa: E402

from rubiknetic.perception.camera import Camera  # noqa: E402
from rubiknetic.perception.estimator import estimate  # noqa: E402

STEP4 = S4.STEP4
# FROZEN 2026-12-19 before any step-6 render: settings chosen on the existing images (Part E), committed and pushed
# before render_step6.py was run. Do not change after the renders exist.
OCC = dict(occlusion_margin_px=2.0, occlusion_max_frac=0.7, occlusion_min_ring=3, occlusion_in_alignment=False)
ALIAS = dict(align_alias_check=True, align_alias_gap=0.0, align_alias_max_px=32)
SAT = dict(sat_level=0.97, sat_gain_tol=1.0, sat_profile="full", sat_pairs=(("L", "D"),))
STEP6 = replace(STEP4, **OCC, **ALIAS, **SAT)
VARIANTS = {"step4": (STEP4, False), "occ": (replace(STEP4, **OCC), True), "alias": (replace(STEP4, **ALIAS), False),
            "sat": (replace(STEP4, **SAT), False), "step6": (STEP6, True)}
FIX4 = list(RP.FIXED)
SETS = {"rig3": FIX4[:3], "rig3+low": FIX4, "all6": FIX4 + ["wristA", "wristB"]}
PLAN5 = R5.PLAN5


def score(e, T):
    known = [i for i in range(54) if e.facelets[i] != "?"]
    wrong = [i for i in known if T is not None and e.facelets[i] != T[i]]
    return {"label": e.label, "reason": e.state_reason,
            "correct": (e.state == T) if (e.label == "KNOWN" and T is not None) else None,
            "facelets_known": len(known), "facelets_wrong": len(wrong),
            "wrong_facelets": [(i, e.facelets[i], T[i], round(float(e.margin[i]), 1)) for i in wrong],
            "n_robot_occluded": sum(r == "robot_occluded" for r in e.reason),
            "n_saturated_pair": sum(r == "saturated_pair" for r in e.reason),
            "camera_faults": e.camera_faults}


def tally(per):
    rep = [p for p in per if p["label"] == "KNOWN"]
    return {"n": len(per), "identified": sum(bool(p["correct"]) for p in rep), "unknown": len(per) - len(rep),
            "confident_wrong": sum(p["correct"] is False for p in rep),
            "facelets_wrong": sum(p["facelets_wrong"] for p in per),
            "facelet_coverage": round(sum(p["facelets_known"] for p in per) / (54 * max(len(per), 1)), 4)}


def run_cases(cases, variants, sets, fk, out_key, res):
    """cases: list of dicts with imgs (name -> array), cams (name -> Camera), R, t, joint_state, truth, tag."""
    res[out_key] = {}
    for vname, (cfg, use_occ) in variants.items():
        for sname, wanted in sets.items():
            per = []
            for c in cases:
                names = [n for n in wanted if n in c["imgs"]]
                if len(names) < len(wanted):
                    continue
                parts = c["parts"] if use_occ else None
                e = estimate([c["imgs"][n] for n in names], [c["cams"][n] for n in names], c["design"], c["R"],
                             c["t"], c["model"], cfg, robot_parts=parts)
                per.append({"tag": c["tag"], **score(e, c["truth"])})
            if not per:
                continue
            res[out_key][f"{vname}/{sname}"] = {**tally(per), "per_state": per}
            t = res[out_key][f"{vname}/{sname}"]
            print(f"{out_key:10s} {vname:6s} {sname:9s} id {t['identified']:2d}/{t['n']} unk {t['unknown']:2d} "
                  f"cw {t['confident_wrong']} fw {t['facelets_wrong']:2d} cov {t['facelet_coverage']:.3f}", flush=True)
            for p in per:
                if p["facelets_wrong"] or p["correct"] is False or p["camera_faults"]:
                    print("      ", p["tag"], p["label"], p["reason"], "fw", p["facelets_wrong"], p["wrong_facelets"],
                          p["camera_faults"], flush=True)


def existing_cases(fk, ik, th, design, model, fixed):
    rgb2, names2, _, _, _, inputs2 = S4.load()
    lab2 = json.loads((HERE / "out" / "labels.json").read_text())["states"]
    rgb5 = np.load(HERE / "out" / "step5_images.npz")["rgb"]
    in5 = json.loads((HERE / "out" / "step5_inputs.json").read_text())["states"]
    lab5 = json.loads((HERE / "out" / "step5_labels.json").read_text())["states"]
    groups = {"tuned_step2": [], "step5_A": [], "step5_B": [], "step5_C": []}
    for st, lb in zip(inputs2, lab2):
        si = st["index"]
        wrist = {c["name"]: Camera.from_dict(c) for c in st["wrist_cameras_fk"]}
        js = FK.robot_joint_state(RP.PLAN[si][1], ik, th)
        groups["tuned_step2"].append({"tag": f"s{si}_{RP.PLAN[si][2]}", "imgs": {n: rgb2[si, names2.index(n)]
                                                                                for n in names2},
                                      "cams": {**fixed, **wrist}, "R": np.array(st["assumed_cube_pose"]["R"]),
                                      "t": np.array(st["assumed_cube_pose"]["t"]), "parts": fk.parts(js),
                                      "truth": lb["truth_facelets"], "design": design, "model": model})
    for st, lb in zip(in5, lab5):
        R, t = np.array(st["assumed_cube_pose"]["R"]), np.array(st["assumed_cube_pose"]["t"])
        if st["set"] == "A":
            imgs = {n: rgb5[r] for n, r in zip(st["cameras"], st["image_rows"])}
            bm, tag, truth = PLAN5[st["index"]][1], f"A{st['index']}_{lb['condition']}", lb["truth_facelets"]
        elif st["set"] == "B":
            imgs = {n: rgb5[r] for n, r in zip(st["cameras"], st["image_rows"])}
            bm, tag, truth = RP.PLAN[0][1], f"B{st['index']}_{lb['layer_world']}_{lb['layer_deg']}deg", None
        else:
            imgs = {n: (rgb5[st["image_rows"][0]] if n == lb["camera"] else rgb2[0, names2.index(n)]) for n in FIX4}
            bm, tag, truth = RP.PLAN[0][1], f"C{st['index']}_{lb['camera']}_{lb['bump_deg']}deg", lb["truth_facelets"]
        groups["step5_" + st["set"]].append({"tag": tag, "imgs": imgs, "cams": fixed, "R": R, "t": t,
                                             "parts": fk.parts(FK.robot_joint_state(bm, ik, th)), "truth": truth,
                                             "design": design, "model": model})
    return groups


def fresh_cases(fk, design, model, fixed):
    rgb = np.load(HERE / "out" / "step6_images.npz")["rgb"]
    inputs = json.loads((HERE / "out" / "step6_inputs.json").read_text())["states"]
    labels = json.loads((HERE / "out" / "step6_labels.json").read_text())["states"]
    by_index = {s["index"]: s for s in inputs if s["set"] == "F"}
    groups = {"fresh_F": [], "fresh_G_bump": []}
    for st, lb in zip(inputs, labels):
        R, t = np.array(st["assumed_cube_pose"]["R"]), np.array(st["assumed_cube_pose"]["t"])
        if st["set"] == "F":
            imgs = {n: rgb[r] for n, r in zip(st["cameras"], st["image_rows"])}
            tag = f"F{st['index']}_{lb['arm_B']}_{lb['condition']}"
        else:
            base = by_index[st["base_index"]]
            imgs = {n: rgb[r] for n, r in zip(base["cameras"], base["image_rows"])}
            imgs[lb["camera"]] = rgb[st["image_rows"][0]]
            tag = f"G{st['index']}_{lb['camera']}_{lb['bump_deg']}deg_onF{st['base_index']}"
        groups["fresh_F" if st["set"] == "F" else "fresh_G_bump"].append(
            {"tag": tag, "imgs": imgs, "cams": fixed, "R": R, "t": t, "parts": fk.parts(st["robot_joint_state"]),
             "truth": lb["truth_facelets"], "design": design, "model": model})
    return groups


def main() -> None:
    which = sys.argv[1] if len(sys.argv) > 1 else "EF"
    t0 = time.perf_counter()
    _, _, fixed, design, model, _ = S4.load()
    rec = json.loads(RP.RECORD.read_text())
    ik = rec["scene"]["ik"]
    th = float(RP.TA.LY.calib()["theta_at_calib_width_rad"])
    fk = FK.RobotFK()
    out_path = HERE / "results_step6.json"
    res = json.loads(out_path.read_text()) if out_path.exists() else {}
    res.update({"status": "UNSCORED DEVELOPMENT CHECK", "configs": {"step4": STEP4.__dict__, "step6": STEP6.__dict__},
                "robot_parts": {"n_parts": len(fk.geoms), "names": fk.part_names}})
    if "E" in which:
        g = existing_cases(fk, ik, th, design, model, fixed)
        res["E"] = {}
        run_cases(g["tuned_step2"], VARIANTS, SETS, fk, "tuned_step2", res["E"])
        run_cases(g["step5_A"], VARIANTS, {k: SETS[k] for k in ("rig3", "rig3+low")}, fk, "step5_A", res["E"])
        run_cases(g["step5_B"], {k: VARIANTS[k] for k in ("step4", "step6")}, {"rig3+low": FIX4}, fk, "step5_B",
                  res["E"])
        run_cases(g["step5_C"], VARIANTS, {"rig3+low": FIX4}, fk, "step5_C", res["E"])
    if "F" in which and (HERE / "out" / "step6_images.npz").exists():
        g = fresh_cases(fk, design, model, fixed)
        res["F"] = {}
        run_cases(g["fresh_F"], VARIANTS, {k: SETS[k] for k in ("rig3", "rig3+low")}, fk, "fresh_F", res["F"])
        run_cases(g["fresh_G_bump"], VARIANTS, {"rig3+low": FIX4}, fk, "fresh_G", res["F"])
    res["wall_s_last_run"] = round(time.perf_counter() - t0, 1)
    out_path.write_text(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
