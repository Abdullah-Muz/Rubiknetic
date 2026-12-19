"""D47 step 7 (UNSCORED development checks, 2026-12-19). Offline on images already on disk unless stated.

Part H (backlog 1): the post-turn hypothesis battery of ``evaluate_step4.hypothesis_battery`` re-run with the frozen
  step-6 estimator (``evaluate_step6.STEP6``, FK occlusion mask on) next to the frozen step-4 estimator, on the
  option-B camera set (rig3+low) for: the step-2 tuned set (10 states), the step-5 fresh-nuisance set (10) and the
  step-6 fresh set (8); plus the bumped-camera sets (step-5 C, step-6 G) and the misaligned-layer set (step-5 B, with
  and without the layer-alignment input). Beliefs for the battery are built by the harness from the test labels
  (labels used ONLY to build beliefs and to score, as in step 4). Each (config, set) pair uses its own wrong-belief
  random stream [4747, set number], so step 4 and step 6 see identical cases.

The estimator reads images, calibration, the assumed cube pose and the robot joint state (FK occlusion mask), never
the cube's simulated state. Robot occlusion results are memoised in-process (same camera, same points -> same
answer); this changes run time only.
Run (WSL, worktree root): OMP_NUM_THREADS=1 MUJOCO_GL=egl PYTHONPATH=src python -B \\
    experiments/D47_g5_perception/evaluate_step7.py H
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evaluate_step4 as S4  # noqa: E402
import evaluate_step6 as S6  # noqa: E402
import render_probe as RP  # noqa: E402
import robot_fk as FK  # noqa: E402

from rubiknetic.perception import estimator as EST  # noqa: E402
from rubiknetic.perception.estimator import align_cameras, estimate  # noqa: E402
from rubiknetic.perception.hypothesis import layer_alignment, post_turn_test  # noqa: E402

FIX4 = S6.FIX4
OUT = HERE / "results_step7.json"

# ---- in-process memo of the robot occlusion test (pure function of camera, points, depths, margin, parts) ----
_occ_orig = EST.OC.occluded
_occ_cache: dict = {}


def _occ_memo(cam, parts, pts, z, margin):
    key = (cam.name, round(float(cam.cx), 6), round(float(cam.cy), 6), id(parts), float(margin),
           hashlib.sha1(np.ascontiguousarray(pts).tobytes() + np.ascontiguousarray(z).tobytes()).hexdigest())
    if key not in _occ_cache:
        _occ_cache[key] = _occ_orig(cam, parts, pts, z, margin)
    return _occ_cache[key]


EST.OC.occluded = _occ_memo


def load_all():
    _, _, fixed, design, model, _ = S4.load()
    rec = json.loads(RP.RECORD.read_text())
    ik = rec["scene"]["ik"]
    th = float(RP.TA.LY.calib()["theta_at_calib_width_rad"])
    fk = FK.RobotFK()
    g = S6.existing_cases(fk, ik, th, design, model, fixed)
    if (HERE / "out" / "step6_images.npz").exists():
        g.update(S6.fresh_cases(fk, design, model, fixed))
    return g, fixed, design, model


def run_estimates(cases, cfg, use_occ=True, cams_wanted=FIX4):
    out = []
    for c in cases:
        names = [n for n in cams_wanted if n in c["imgs"]]
        out.append(estimate([c["imgs"][n] for n in names], [c["cams"][n] for n in names], c["design"], c["R"], c["t"],
                            c["model"], cfg, robot_parts=c["parts"] if use_occ else None))
    return out


def part_h(groups, res):
    res["H"] = {"note": "post-turn hypothesis battery (evaluate_step4.hypothesis_battery), option B cameras "
                        "(rig3+low); per set: 19 actual outcomes x 18 commanded moves per state (consistent belief) "
                        "+ up to 30 wrong-belief cases per state",
                "sets": {}}
    configs = {"step4": (S6.STEP4, False), "step6": (S6.STEP6, True)}
    for set_no, gname in enumerate(["tuned_step2", "step5_A", "fresh_F", "step5_C", "fresh_G_bump"]):
        if gname not in groups:
            continue
        cases = groups[gname]
        truths = [c["truth"] for c in cases]
        for cname, (cfg, occ) in configs.items():
            t0 = time.perf_counter()
            ests = run_estimates(cases, cfg, occ)
            b = S4.hypothesis_battery(ests, truths, np.random.default_rng([4747, set_no]))
            per_state = []
            for c, e in zip(cases, ests):
                per_state.append({"tag": c["tag"], "estimate": e.label + " " + e.state_reason})
            tl = b["tally"]
            res["H"]["sets"][f"{gname}/{cname}"] = {**b, "per_state": per_state, "wall_s": round(time.perf_counter()
                                                                                                 - t0, 1)}
            print(f"H {gname:12s} {cname}: {tl} decisions {b['decisions']} accept_margin_min "
                  f"{b['accept_margin_min']} ({time.perf_counter() - t0:.0f} s)", flush=True)
    # misaligned layer (step-5 B): post-turn test with / without the layer-alignment input, step-4 vs step-6
    res["H"]["misaligned_B"] = []
    for c in groups.get("step5_B", []):
        tag = c["tag"]
        imgs = [c["imgs"][n] for n in FIX4]
        cams = [c["cams"][n] for n in FIX4]
        lab = c["label_B"]
        row = {"tag": tag}
        for cname, (cfg, occ) in configs.items():
            e = estimate(imgs, cams, c["design"], c["R"], c["t"], c["model"], cfg,
                         robot_parts=c["parts"] if occ else None)
            ac, info = align_cameras(imgs, cams, c["design"], c["R"], c["t"], cfg)
            keep = [i for i, a in enumerate(info) if not a["fault"]]
            la = layer_alignment([imgs[i] for i in keep], [ac[i] for i in keep], c["design"], c["R"], c["t"])
            wa = post_turn_test(lab["belief"], lab["face"], e, alignment=la)
            co = post_turn_test(lab["belief"], lab["face"], e)
            row[cname] = {"estimate": e.label + " " + e.state_reason, "flagged": la["misaligned"],
                          "with_alignment": wa.decision + (" " + str(wa.winner) if wa.label == "KNOWN" else ""),
                          "colour_only": co.decision + (" " + str(co.winner) if co.label == "KNOWN" else "")}
        res["H"]["misaligned_B"].append(row)
        print("H-B", tag, {k: row[k] for k in configs}, flush=True)


def attach_b_labels(groups):
    """The step-5 B cases need the lattice belief and the turned face (labels; harness only)."""
    lab5 = [s for s in json.loads((HERE / "out" / "step5_labels.json").read_text())["states"] if s["set"] == "B"]
    for c, lb in zip(groups.get("step5_B", []), lab5):
        c["label_B"] = {"belief": lb["truth_facelets_lattice_before_misalignment"], "face": lb["layer_face"],
                        "deg": lb["layer_deg"], "world": lb["layer_world"]}


def main() -> None:
    which = sys.argv[1] if len(sys.argv) > 1 else "H"
    t0 = time.perf_counter()
    groups, fixed, design, model = load_all()
    attach_b_labels(groups)
    res = json.loads(OUT.read_text()) if OUT.exists() else {}
    res["status"] = "UNSCORED DEVELOPMENT CHECK (D47 step 7)"
    res["configs"] = {"step4": S6.STEP4.__dict__, "step6": S6.STEP6.__dict__}
    if "H" in which:
        part_h(groups, res)
    res[f"wall_s_last_run_{which}"] = round(time.perf_counter() - t0, 1)
    merged = json.loads(OUT.read_text()) if OUT.exists() else {}      # another part may have written meanwhile
    merged.update({k: v for k, v in res.items() if k not in merged or k in new_keys(which)})
    OUT.write_text(json.dumps(merged, indent=1, default=str))


def new_keys(which: str) -> set:
    keys = {"status", "configs", f"wall_s_last_run_{which}"}
    for part, ks in {"H": ("H",)}.items():
        if part in which:
            keys.update(ks)
    return keys


if __name__ == "__main__":
    main()
