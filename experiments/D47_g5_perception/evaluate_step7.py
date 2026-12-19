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
from dataclasses import replace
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
from rubiknetic.perception.hypothesis import layer_alignment, layer_offsets, post_turn_test  # noqa: E402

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
    if (HERE / "out" / "step7_images.npz").exists():
        g.update(step7_cases(fk, design, model, fixed))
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


# ---- Part S (backlog 2): saturation-rule options on DEVELOPMENT images only ----------------------------------------
# All variants keep the step-6 occlusion mask and alias check; they differ only in the saturated orange/yellow rule.
SAT_VARIANTS = {
    "sat_off": replace(S6.STEP6, sat_level=1.01),                         # rely on state-level checks only
    "current": S6.STEP6,                                                  # (a) step-6 rule as frozen
    "tol0.5": replace(S6.STEP6, sat_gain_tol=0.5),                        # (a') weaker trigger (row 20 option)
    "pair_domain": replace(S6.STEP6, sat_resolve="pair_domain"),          # (b) legality resolves within the pair
    "pair_domain_hue": replace(S6.STEP6, sat_resolve="pair_domain_hue"),  # (b') ... only toward the hue reading
    "pair_domain_tol2": replace(S6.STEP6, sat_gain_tol=2.0, sat_resolve="pair_domain"),  # stronger trigger + (b)
}
DEV_SETS = ("tuned_step2", "step5_A", "step5_C")
EVAL_SETS = ("fresh_F", "fresh_G_bump", "step7_F", "step7_G")
# Selection rule, written before Part S was run: (1) 0 confident-wrong states and 0 wrong facelets over the dev sets
# (tuned + step-5 fresh-nuisance + step-5 bumped); (2) most identified states on tuned + step-5 fresh-nuisance;
# (3) tie -> the more conservative variant (order: current, tol0.5, pair_domain_hue, pair_domain, pair_domain_tol2,
# sat_off). The chosen variant is frozen in ``STEP7`` and committed before any evaluation-set run.
TIE_ORDER = ("current", "tol0.5", "pair_domain_hue", "pair_domain", "pair_domain_tol2", "sat_off")
# FROZEN 2026-12-19 from Part S on the development sets (results_step7.json "S_choice"; pair_domain, pair_domain_hue
# and pair_domain_tol2 tied at 16 identified, the tie rule picked pair_domain_hue), committed and pushed before any
# Part E run and before render_step7.py was run. Do not change after the step-7 renders exist.
CHOSEN = "pair_domain_hue"
STEP7 = SAT_VARIANTS[CHOSEN]
# FROZEN 2026-12-19 from Part L on the development sets (step-5 misaligned layers, tuned and step-5 fresh states;
# decision statistic: negatives max 0.88 deg, positives min 5.06 deg) and Part Y (synthetic); the 3 deg / 0.01
# defaults were set from scale before Part L ran; the "both references agree" rule was added after the first
# Part L run (a step-5 camera-jitter state reached 2.85 deg against the middle layer alone).
LAYER7 = dict(max_deg=12.0, step_deg=0.5, min_rel_deg=3.0, min_rel_gain=0.01)


def score_sets(groups, set_names, variants, res_key, res):
    res[res_key] = {}
    for gname in set_names:
        if gname not in groups:
            continue
        for vname, cfg in variants.items():
            per = []
            for c, e in zip(groups[gname], run_estimates(groups[gname], cfg, True)):
                per.append({"tag": c["tag"], **S6.score(e, c["truth"])})
            t = {**S6.tally(per), "n_saturated_pair": sum(p["n_saturated_pair"] for p in per), "per_state": per}
            res[res_key][f"{gname}/{vname}"] = t
            print(f"{res_key} {gname:12s} {vname:17s} id {t['identified']:2d}/{t['n']} unk {t['unknown']:2d} "
                  f"cw {t['confident_wrong']} fw {t['facelets_wrong']:2d} cov {t['facelet_coverage']:.3f} "
                  f"satpair {t['n_saturated_pair']}", flush=True)
            for p in per:
                if p["facelets_wrong"] or p["correct"] is False:
                    print("      ", p["tag"], p["label"], p["reason"], p["wrong_facelets"], flush=True)


def choose(res_s) -> dict:
    rows = {}
    for v in SAT_VARIANTS:
        sets = [res_s.get(f"{g}/{v}") for g in DEV_SETS if f"{g}/{v}" in res_s]
        rows[v] = {"confident_wrong": sum(x["confident_wrong"] for x in sets),
                   "facelets_wrong": sum(x["facelets_wrong"] for x in sets),
                   "identified_tuned_plus_step5A": sum(res_s[f"{g}/{v}"]["identified"] for g in ("tuned_step2",
                                                                                                "step5_A"))}
    safe = [v for v in TIE_ORDER if rows[v]["confident_wrong"] == 0 and rows[v]["facelets_wrong"] == 0]
    best = max(safe, key=lambda v: (rows[v]["identified_tuned_plus_step5A"], -TIE_ORDER.index(v))) if safe else None
    return {"rule": "0 cw and 0 wrong facelets on dev; max identified (tuned + step5 A); tie -> TIE_ORDER",
            "rows": rows, "chosen": best}


# ---- Part L (backlog 3): relative layer-offset test (``hypothesis.layer_offsets``) ---------------------------------
def aligned(c, cfg=None):
    cfg = cfg or S6.STEP6
    imgs = [c["imgs"][n] for n in FIX4]
    cams = [c["cams"][n] for n in FIX4]
    ac, info = align_cameras(imgs, cams, c["design"], c["R"], c["t"], cfg)
    keep = [i for i, a in enumerate(info) if not a["fault"]]
    return [imgs[i] for i in keep], [ac[i] for i in keep]


def decision_stat(v: dict) -> float | None:
    """The quantity ``layer_offsets`` thresholds: the smallest |offset| over the references if they agree in sign,
    else 0."""
    rels = [x for x in (v.get("rel_deg"), v.get("rel_opp_deg")) if x is not None]
    if not rels:
        return None
    return round(min(abs(x) for x in rels), 2) if len({np.sign(x) for x in rels}) == 1 else 0.0


def part_l(groups, set_names, res_key, res, lo_kwargs=None):
    lo_kwargs = lo_kwargs or {}
    res[res_key] = {"layer_offsets_kwargs": lo_kwargs, "rows": []}
    for gname in set_names:
        for c in groups.get(gname, []):
            imgs, cams = aligned(c)
            lo = layer_offsets(imgs, cams, c["design"], c["R"], c["t"], **lo_kwargs)
            la = layer_alignment(imgs, cams, c["design"], c["R"], c["t"])
            lab = c.get("label_B")
            row = {"set": gname, "tag": c["tag"], "true_layer": lab["face"] if lab else None,
                   "true_deg": lab["deg"] if lab else 0.0, "flagged_rel": lo["misaligned"],
                   "unmeasured": lo["unmeasured"], "flagged_abs_step4": la["misaligned"],
                   "rel_deg": {f: v.get("rel_deg") for f, v in lo["layers"].items()},
                   "rel_opp_deg": {f: v.get("rel_opp_deg") for f, v in lo["layers"].items()},
                   "stat_deg": {f: decision_stat(v) for f, v in lo["layers"].items()},
                   "abs_deg": {f: v.get("angle_deg") for f, v in lo["layers"].items()},
                   "gain": {f: v.get("gain") for f, v in lo["layers"].items()}}
            res[res_key]["rows"].append(row)
            print(res_key, gname, c["tag"], "true", row["true_layer"], row["true_deg"], "rel-flag", lo["misaligned"],
                  "abs-flag", la["misaligned"], "stat", row["stat_deg"], flush=True)
    rows = res[res_key]["rows"]
    neg = [r for r in rows if r["true_layer"] is None]
    pos = [r for r in rows if r["true_layer"] is not None]
    res[res_key]["summary"] = {
        "negatives": len(neg), "false_flags_rel": sum(bool(r["flagged_rel"]) for r in neg),
        "max_abs_rel_deg_negatives": max((abs(v) for r in neg for v in r["rel_deg"].values() if v is not None),
                                         default=None),
        "max_stat_deg_negatives": max((v for r in neg for v in r["stat_deg"].values() if v is not None), default=None),
        "min_stat_deg_true_layer_positives": min((r["stat_deg"].get(r["true_layer"]) or 0.0 for r in pos),
                                                 default=None),
        "positives": [(r["tag"], r["true_layer"] in r["flagged_rel"], r["rel_deg"].get(r["true_layer"]),
                       r["flagged_rel"]) for r in pos]}
    print(res_key, "summary", res[res_key]["summary"], flush=True)


def part_l_synthetic(res, n_states=12, lo_kwargs=None, seed=4750):
    """Synthetic flat-shaded renders (tests' painter): layer offsets 0-8 deg on a random outer layer, with and without
    a whole-cube rotation error of 0.5-2 deg unknown to the test (the grip pose error the relative test cancels)."""
    sys.path.insert(0, str(HERE.parents[1] / "tests"))
    import test_perception_g5 as TG  # noqa: E402
    lo_kwargs = lo_kwargs or {}
    rng = np.random.default_rng(seed)
    cams = TG._cams()
    rows = []
    for k in range(n_states):
        f = TG._state(9000 + k)
        layer = "URFDLB"[int(rng.integers(6))]
        for deg in (0.0, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0):
            for jit in (0.0, float(rng.uniform(0.5, 2.0))):
                ax = rng.normal(size=3)
                Rj = TG._rot(ax / np.linalg.norm(ax), jit)
                sgn = float(rng.choice([-1.0, 1.0]))
                imgs = TG._paint(f, cams, R=Rj, layer=layer if deg else None, layer_deg=sgn * deg)
                ac, info = align_cameras(imgs, cams, TG.DESIGN, TG.R0, TG.T0, replace(S6.STEP4, min_area_px=4.0))
                lo = layer_offsets(imgs, ac, TG.DESIGN, TG.R0, TG.T0, **lo_kwargs)
                la = layer_alignment(imgs, ac, TG.DESIGN, TG.R0, TG.T0)
                rows.append({"state": k, "layer": layer, "deg": sgn * deg, "cube_rot_err_deg": round(jit, 2),
                             "flagged_rel": lo["misaligned"], "flagged_abs": la["misaligned"],
                             "rel_deg_true_layer": lo["layers"].get(layer, {}).get("rel_deg"),
                             "max_rel_other": max((abs(v.get("rel_deg")) for f2, v in lo["layers"].items()
                                                   if f2 != layer and v.get("rel_deg") is not None), default=None)})
        print("Lsyn state", k, layer, flush=True)
    summ = {}
    for deg in (0.0, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0):
        for jit0 in (True, False):
            rr = [r for r in rows if abs(r["deg"]) == deg and (r["cube_rot_err_deg"] == 0.0) == jit0]
            key = f"{deg:g}deg/{'no_rot_err' if jit0 else 'rot_err_0.5-2deg'}"
            summ[key] = {"n": len(rr),
                         "true_layer_flagged_rel": sum(r["layer"] in r["flagged_rel"] for r in rr) if deg else None,
                         "any_false_flag_rel": sum(any(f2 != r["layer"] or not deg for f2 in r["flagged_rel"])
                                                   for r in rr),
                         "true_layer_flagged_abs": sum(r["layer"] in r["flagged_abs"] for r in rr) if deg else None,
                         "any_false_flag_abs": sum(any(f2 != r["layer"] or not deg for f2 in r["flagged_abs"])
                                                   for r in rr)}
    res["L_synthetic"] = {"lo_kwargs": lo_kwargs, "summary": summ, "rows": rows}
    for k, v in summ.items():
        print("Lsyn", k, v, flush=True)


# ---- Part E: evaluation sets (step-6 fresh renders and the NEW step-7 renders) under the frozen STEP7 / LAYER7 ----
def step7_cases(fk, design, model, fixed):
    rgb = np.load(HERE / "out" / "step7_images.npz")["rgb"]
    inputs = json.loads((HERE / "out" / "step7_inputs.json").read_text())["states"]
    labels = json.loads((HERE / "out" / "step7_labels.json").read_text())["states"]
    groups = {"step7_F": [], "step7_M": []}
    for st, lb in zip(inputs, labels):
        R, t = np.array(st["assumed_cube_pose"]["R"]), np.array(st["assumed_cube_pose"]["t"])
        imgs = {n: rgb[r] for n, r in zip(st["cameras"], st["image_rows"])}
        c = {"imgs": imgs, "cams": fixed, "R": R, "t": t, "parts": fk.parts(st["robot_joint_state"]),
             "design": design, "model": model}
        if st["set"] == "F":
            groups["step7_F"].append({**c, "tag": f"F{st['index']}_{lb['arm_B']}_{lb['condition']}",
                                      "truth": lb["truth_facelets"]})
        else:
            groups["step7_M"].append({**c, "tag": f"M{st['index']}_{lb['layer_world']}_{lb['layer_deg']}deg",
                                      "truth": None, "label_B": {"belief": lb["truth_facelets_lattice_before_"
                                                                              "misalignment"],
                                                                 "face": lb["layer_face"], "deg": lb["layer_deg"],
                                                                 "world": lb["layer_world"]}})
    return groups


def part_e(groups, res):
    variants = {"step4_frozen": (S6.STEP4, False), **{k: (v, True) for k, v in SAT_VARIANTS.items()},
                "STEP7": (STEP7, True)}
    res["S_eval"] = {"note": "evaluation sets; STEP7 (= the variant chosen on dev) frozen before these runs; every "
                             "variant reported", "chosen": CHOSEN, "sets": {}}
    for gname in ("fresh_F", "fresh_G_bump", "step7_F"):
        if gname not in groups:
            continue
        for vname, (cfg, occ) in variants.items():
            per = [{"tag": c["tag"], **S6.score(e, c["truth"])} for c, e in zip(groups[gname],
                                                                                 run_estimates(groups[gname], cfg, occ))]
            t = {**S6.tally(per), "n_saturated_pair": sum(p["n_saturated_pair"] for p in per), "per_state": per}
            res["S_eval"]["sets"][f"{gname}/{vname}"] = t
            print(f"E {gname:12s} {vname:17s} id {t['identified']:2d}/{t['n']} unk {t['unknown']:2d} "
                  f"cw {t['confident_wrong']} fw {t['facelets_wrong']:2d} cov {t['facelet_coverage']:.3f} "
                  f"satpair {t['n_saturated_pair']}", flush=True)
            for p in per:
                if p["facelets_wrong"] or p["correct"] is False or vname == "STEP7":
                    print("      ", p["tag"], p["label"], p["reason"], p["wrong_facelets"], p["camera_faults"],
                          flush=True)
    # hypothesis battery on the new fresh states
    res["H7"] = {}
    for cname, (cfg, occ) in (("step4", (S6.STEP4, False)), ("step6", (S6.STEP6, True)), ("STEP7", (STEP7, True))):
        if "step7_F" not in groups:
            break
        cases = groups["step7_F"]
        b = S4.hypothesis_battery(run_estimates(cases, cfg, occ), [c["truth"] for c in cases],
                                  np.random.default_rng([4747, 7]))
        res["H7"][cname] = b
        print("E-H step7_F", cname, b["tally"], b["decisions"], flush=True)
    # layer offsets: positives (step-7 M), negatives (step-7 F, step-6 F, step-6 bumped G), frozen LAYER7
    part_l(groups, ("step7_M", "step7_F", "fresh_F"), "L_eval", res, LAYER7)
    res["L_eval"]["turn_checks"] = []
    for c in groups.get("step7_M", []):
        imgs, cams = aligned(c)
        lo = layer_offsets(imgs, cams, c["design"], c["R"], c["t"], **LAYER7)
        la = layer_alignment(imgs, cams, c["design"], c["R"], c["t"])
        e = run_estimates([c], STEP7, True)[0]
        lab = c["label_B"]
        both = {"misaligned": sorted(set(la["misaligned"]) | set(lo["misaligned"]))}
        row = {"tag": c["tag"], "estimate": e.label + " " + e.state_reason,
               "with_step4_alignment": post_turn_test(lab["belief"], lab["face"], e, alignment=la).decision,
               "with_both_alignment_checks": post_turn_test(lab["belief"], lab["face"], e, alignment=both).decision,
               "colour_only": post_turn_test(lab["belief"], lab["face"], e).decision}
        res["L_eval"]["turn_checks"].append(row)
        print("E-L turn", row, flush=True)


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
    if "S" in which:
        score_sets(groups, DEV_SETS, SAT_VARIANTS, "S_dev", res)
        res["S_choice"] = choose(res["S_dev"])
        print("S choice", json.dumps(res["S_choice"], indent=1), flush=True)
    if "L" in which:
        part_l(groups, ("step5_B", "tuned_step2", "step5_A"), "L_dev", res)
    if "Y" in which:
        part_l_synthetic(res)
    if "E" in which:
        part_e(groups, res)
    res[f"wall_s_last_run_{which}"] = round(time.perf_counter() - t0, 1)
    merged = json.loads(OUT.read_text()) if OUT.exists() else {}      # another part may have written meanwhile
    merged.update({k: v for k, v in res.items() if k not in merged or k in new_keys(which)})
    OUT.write_text(json.dumps(merged, indent=1, default=str))


def new_keys(which: str) -> set:
    keys = {"status", "configs", f"wall_s_last_run_{which}"}
    for part, ks in {"H": ("H",), "S": ("S_dev", "S_choice"), "L": ("L_dev",), "Y": ("L_synthetic",),
                     "E": ("S_eval", "L_eval", "H7")}.items():
        if part in which:
            keys.update(ks)
    return keys


if __name__ == "__main__":
    main()
