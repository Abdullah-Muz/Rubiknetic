"""D47 step 5 (UNSCORED development check, 2026-12-19): the step-4 estimator, hypothesis test and layer-alignment check
with settings FROZEN before the renders (``evaluate_step4.STEP4``, ``HypothesisConfig()``, ``layer_alignment``
defaults), run on the fresh step-5 renders (``render_step5.py``). Written before the renders existed.

  A. fresh nuisance set (10 states x 4 fixed cameras): step-3 vs step-4 estimator on rig3 and rig3+low; the
     hypothesis battery of ``evaluate_step4`` (labels used only to build the harness's beliefs and to score).
  B. misaligned layer (6 renders sets): the layer-alignment check (cameras after image-shift alignment) must flag the
     rotated layer; the post-turn test with the alignment result must output UNKNOWN (MISALIGNED), never a confident
     lattice state. Reported also: what the colour-only test (no alignment input) would have said.
     Negatives: the check on the 10 fresh states and the 10 step-2 states (false misaligned flags).
  C. bumped camera (rig_az60_el-30 rotated 1 and 2 deg; other three cameras from step 2): the camera must be flagged
     and dropped, and no confident-wrong state may result.
Run (WSL): OMP_NUM_THREADS=1 PYTHONPATH=src python -B experiments/D47_g5_perception/evaluate_step5.py
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evaluate_step4 as S4  # noqa: E402

from rubiknetic.perception.estimator import align_cameras, estimate  # noqa: E402
from rubiknetic.perception.hypothesis import layer_alignment, post_turn_test  # noqa: E402

SETS = {"rig3": ["rig_az60_el-30", "rig_az270_el15", "rig_az240_el-60"],
        "rig3+low": ["rig_az60_el-30", "rig_az270_el15", "rig_az240_el-60", "low_az30_el15"]}
FIXED4 = SETS["rig3+low"]


def score_state(e, T):
    known = [i for i in range(54) if e.facelets[i] != "?"]
    wrong = [i for i in known if e.facelets[i] != T[i]]
    return {"label": e.label, "reason": e.state_reason, "correct": (e.state == T) if e.label == "KNOWN" else None,
            "facelets_known": len(known), "facelets_wrong": len(wrong),
            "wrong_facelets": [(i, e.facelets[i], T[i], round(float(e.margin[i]), 1)) for i in wrong],
            "camera_faults": e.camera_faults,
            "shifts_px": {pc["camera"]: (pc.get("alignment") or {}).get("shift_px") for pc in e.per_camera}}


def aligned_cams(imgs, cams, design, R, t):
    out, info = align_cameras(imgs, cams, design, R, t, S4.STEP4)
    keep = [i for i, a in enumerate(info) if not a["fault"]]
    return [imgs[i] for i in keep], [out[i] for i in keep]


def main() -> None:
    t_start = time.perf_counter()
    rgb2, names2, fixed, design, model, inputs2 = S4.load()
    rgb = np.load(HERE / "out" / "step5_images.npz")["rgb"]
    inputs = json.loads((HERE / "out" / "step5_inputs.json").read_text())["states"]
    labels = json.loads((HERE / "out" / "step5_labels.json").read_text())["states"]
    res = {"status": "UNSCORED DEVELOPMENT CHECK (fresh renders; settings frozen before rendering)",
           "configs": {"step3": S4.STEP3.__dict__, "step4": S4.STEP4.__dict__}, "A": {}, "B": [], "C": []}

    # ---- A ----
    A_in = [s for s in inputs if s["set"] == "A"]
    A_lab = [s for s in labels if s["set"] == "A"]
    truths = [s["truth_facelets"] for s in A_lab]
    est_cache = {}
    for cname, cfg in (("step3", S4.STEP3), ("step4", S4.STEP4)):
        res["A"][cname] = {}
        for sname, cams_wanted in SETS.items():
            ests, per = [], []
            for st, lab in zip(A_in, A_lab):
                rows = dict(zip(st["cameras"], st["image_rows"]))
                e = estimate([rgb[rows[n]] for n in cams_wanted], [fixed[n] for n in cams_wanted], design,
                             np.array(st["assumed_cube_pose"]["R"]), np.array(st["assumed_cube_pose"]["t"]), model, cfg)
                ests.append(e)
                per.append({"index": st["index"], "condition": lab["condition"], **score_state(e, lab["truth_facelets"])})
            est_cache[(cname, sname)] = ests
            rep = [p for p in per if p["label"] == "KNOWN"]
            res["A"][cname][sname] = {"facelet_coverage": round(sum(p["facelets_known"] for p in per) / 540, 4),
                                      "facelets_wrong": sum(p["facelets_wrong"] for p in per),
                                      "states_reported": len(rep), "states_correct": sum(bool(p["correct"]) for p in rep),
                                      "states_confident_wrong": sum(p["correct"] is False for p in rep),
                                      "per_state": per}
            s = res["A"][cname][sname]
            print(f"A {cname} {sname:9s} cover {s['facelet_coverage']:.3f} fw {s['facelets_wrong']} rep "
                  f"{s['states_reported']} ok {s['states_correct']} cw {s['states_confident_wrong']}", flush=True)
            for p in per:
                print("    ", p["index"], p["condition"], p["label"], p["reason"], p["correct"], p["facelets_wrong"],
                      p["camera_faults"], flush=True)
    rng = np.random.default_rng(4748)
    res["A"]["hypothesis_battery"] = {}
    for cname in ("step3", "step4"):
        for sname in SETS:
            b = S4.hypothesis_battery(est_cache[(cname, sname)], truths, rng)
            res["A"]["hypothesis_battery"][f"{cname}/{sname}"] = b
            print(f"A-hyp {cname} {sname:9s} {b['tally']} accept_margin_min {b['accept_margin_min']}", flush=True)

    # ---- B: misaligned layer; negatives ----
    for st, lab in zip([s for s in inputs if s["set"] == "B"], [s for s in labels if s["set"] == "B"]):
        rows = dict(zip(st["cameras"], st["image_rows"]))
        R, t = np.array(st["assumed_cube_pose"]["R"]), np.array(st["assumed_cube_pose"]["t"])
        imgs = [rgb[rows[n]] for n in FIXED4]
        cams = [fixed[n] for n in FIXED4]
        e = estimate(imgs, cams, design, R, t, model, S4.STEP4)
        ai, ac = aligned_cams(imgs, cams, design, R, t)
        la = layer_alignment(ai, ac, design, R, t)
        belief = lab["truth_facelets_lattice_before_misalignment"]
        cmd = lab["layer_face"]
        with_al = post_turn_test(belief, cmd, e, alignment=la)
        colour_only = post_turn_test(belief, cmd, e)
        row = {"index": st["index"], "layer_face": lab["layer_face"], "layer_world": lab["layer_world"],
               "layer_deg": lab["layer_deg"], "flagged": la["misaligned"],
               "angle_est_deg": (la["faces"].get(lab["layer_face"]) or {}).get("angle_deg"),
               "layer_result": la["faces"].get(lab["layer_face"]), "estimate": e.label + " " + e.state_reason,
               "turn_check_with_alignment": with_al.summary(), "turn_check_colour_only": colour_only.summary()}
        res["B"].append(row)
        print("B", row["layer_world"], row["layer_face"], row["layer_deg"], "flagged", row["flagged"], "angle",
              row["angle_est_deg"], "| with alignment:", with_al.decision, "| colour only:", colour_only.decision,
              colour_only.winner, flush=True)
    negatives = []
    for st in A_in:
        rows = dict(zip(st["cameras"], st["image_rows"]))
        R, t = np.array(st["assumed_cube_pose"]["R"]), np.array(st["assumed_cube_pose"]["t"])
        ai, ac = aligned_cams([rgb[rows[n]] for n in FIXED4], [fixed[n] for n in FIXED4], design, R, t)
        la = layer_alignment(ai, ac, design, R, t)
        negatives.append({"set": "step5_A", "index": st["index"], "flagged": la["misaligned"],
                          "max_abs_angle": max(abs(v["angle_deg"]) for v in la["faces"].values()
                                               if v.get("angle_deg") is not None)})
    for st in inputs2:
        R, t = np.array(st["assumed_cube_pose"]["R"]), np.array(st["assumed_cube_pose"]["t"])
        si = st["index"]
        ai, ac = aligned_cams([rgb2[si, names2.index(n)] for n in FIXED4], [fixed[n] for n in FIXED4], design, R, t)
        la = layer_alignment(ai, ac, design, R, t)
        negatives.append({"set": "step2", "index": si, "flagged": la["misaligned"],
                          "max_abs_angle": max(abs(v["angle_deg"]) for v in la["faces"].values()
                                               if v.get("angle_deg") is not None)})
    res["B_negatives"] = negatives
    print("B negatives: false flags", sum(bool(n["flagged"]) for n in negatives), "/", len(negatives),
          [(n["set"], n["index"], n["flagged"], n["max_abs_angle"]) for n in negatives], flush=True)

    # ---- C: bumped camera ----
    for st, lab in zip([s for s in inputs if s["set"] == "C"], [s for s in labels if s["set"] == "C"]):
        R, t = np.array(st["assumed_cube_pose"]["R"]), np.array(st["assumed_cube_pose"]["t"])
        imgs = [rgb[st["image_rows"][0]] if n == lab["camera"] else rgb2[0, names2.index(n)] for n in FIXED4]
        cams = [fixed[n] for n in FIXED4]
        row = {"index": st["index"], "camera": lab["camera"], "bump_deg": lab["bump_deg"]}
        for cname, cfg in (("step3", S4.STEP3), ("step4", S4.STEP4)):
            row[cname] = score_state(estimate(imgs, cams, design, R, t, model, cfg), lab["truth_facelets"])
        res["C"].append(row)
        print("C", lab["camera"], lab["bump_deg"], {k: (row[k]["label"], row[k]["correct"], row[k]["facelets_wrong"],
                                                        row[k]["camera_faults"]) for k in ("step3", "step4")}, flush=True)
    res["wall_s"] = round(time.perf_counter() - t_start, 1)
    (HERE / "results_step5.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
