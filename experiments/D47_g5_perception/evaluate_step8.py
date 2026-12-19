"""D47 step 8 (UNSCORED development checks, 2026-12-19): per-camera auto-exposure emulation (design §10 row 24, Q-T).

``perception.exposure.choose_exposure`` picks each camera's exposure factor from one metering frame (image +
calibration + assumed pose only); the renderer re-takes the frame at that exposure (all lights scaled; see
``render_step8.py``); the step-7 estimator (``evaluate_step7.STEP7``, unchanged) reads it with the colour model's gain
grid continued downward (``exposure.extended_gains``).

Part D (development, images on disk only: the step-2 tuned set and step-5 fresh-nuisance / bumped sets):
  D1 the exposure each camera would get (metering on the existing frames, which were all taken at e = 1);
  D2 regression: STEP7 with the extended gain grid vs STEP7 on the same frames (must be identical);
  D3 dark tolerance: cameras whose metering region is not clipped (f_clip <= max_clip_frac) are darkened digitally
     (round(e * img); exact for unclipped pixels up to 8-bit rounding) to e = 0.6 / 0.4 / 0.25 and read with STEP8.
     Clipped cameras are left as they are (their darkened frame cannot be made without a render).
Part E (evaluation; settings frozen and pushed before ``render_step8.py`` ran): the step-8 renders. Per state the
  metering frames (taken at e = 1, i.e. the fixed-exposure frames) are read with STEP7 (AE off) and the exposed frames
  (metering frame where e = 1) with STEP8 (AE on); same states, paired. Plus a linearity check of the exposure
  emulation: on pixels unclipped in the metering frame, exposed = round(e * metering) within a few DN.

Run (WSL, worktree root): OMP_NUM_THREADS=1 MUJOCO_GL=egl PYTHONPATH=src python -B \\
    experiments/D47_g5_perception/evaluate_step8.py D|E
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evaluate_step6 as S6  # noqa: E402
import evaluate_step7 as S7  # noqa: E402  (also installs the in-process occlusion memo)

from rubiknetic.perception import exposure as X  # noqa: E402
from rubiknetic.perception.estimator import estimate  # noqa: E402

FIX4 = S7.FIX4
OUT = HERE / "results_step8.json"
# FROZEN 2026-12-19 before render_step8.py ran: exposure rule defaults (exposure.ExposureConfig()); the step-7
# estimator config unchanged; for exposed frames the colour model's gain grid is continued down to 0.06 and the
# estimator receives each frame's exposure factor (absolute brightness thresholds scaled: estimator.exposure_cfg;
# added after the first D3 run showed darkened cameras faulted as "poor_alignment", log
# evaluate_step8_D0_no_exposure_thresholds.log).
AE8 = X.ExposureConfig()
STEP8 = S7.STEP7
GAIN_LOW = 0.06
DEV_SETS = ("tuned_step2", "step5_A", "step5_C")


def exposures(c, cfg=AE8):
    out = {}
    for n in FIX4:
        e, info = X.choose_exposure(c["imgs"][n], c["cams"][n], c["design"], c["R"], c["t"], c["model"], 1.0, cfg)
        out[n] = info
    return out


def run_exposed(cases, cfg):
    """As evaluate_step7.run_estimates, passing each case's per-camera exposure factors (camera metadata) so the
    estimator scales its absolute brightness thresholds (``estimator.exposure_cfg``)."""
    out = []
    for c in cases:
        ex = c.get("e", {})
        out.append(estimate([c["imgs"][n] for n in FIX4], [c["cams"][n] for n in FIX4], c["design"], c["R"], c["t"],
                            c["model"], cfg, robot_parts=c["parts"], exposures=[ex.get(n, 1.0) for n in FIX4]))
    return out


def with_model(cases, model):
    return [{**c, "model": model} for c in cases]


def part_d(groups, res):
    res["D1_exposure"] = {}
    for g in DEV_SETS:
        rows = []
        for c in groups[g]:
            ex = exposures(c)
            rows.append({"tag": c["tag"], **{n[:13]: {"e": v["e"], "f_clip": v["f_clip"], "peak": v.get("peak")}
                                             for n, v in ex.items()}})
            print("D1", g, c["tag"], {n[:9]: (v["e"], v["f_clip"], v.get("peak")) for n, v in ex.items()}, flush=True)
        res["D1_exposure"][g] = rows
    res["D2_regression"] = {}
    res["D3_dark"] = {}
    for g in DEV_SETS:
        cases = groups[g]
        m2 = X.extended_gains(cases[0]["model"], GAIN_LOW)
        a = S7.run_estimates(cases, S7.STEP7, True)
        b = run_exposed(with_model(cases, m2), STEP8)
        diff = [c["tag"] for c, x, y in zip(cases, a, b) if (x.facelets, x.label, x.state) != (y.facelets, y.label,
                                                                                               y.state)]
        res["D2_regression"][g] = {"n": len(cases), "different": diff}
        print("D2", g, "different:", diff, flush=True)
        for e in (1.0, 0.6, 0.4, 0.25):
            dk = []
            n_dark = 0
            for c in cases:
                ex = exposures(c)
                imgs, es = dict(c["imgs"]), {}
                for n in FIX4:
                    if ex[n]["f_clip"] is not None and ex[n]["f_clip"] <= AE8.max_clip_frac:
                        imgs[n] = np.clip(np.rint(imgs[n].astype(float) * e), 0, 255).astype(np.uint8)
                        es[n] = e
                        n_dark += 1
                dk.append({**c, "imgs": imgs, "model": m2, "e": es})
            per = [{"tag": c["tag"], **S6.score(est, c["truth"])} for c, est in zip(dk, run_exposed(dk, STEP8))]
            t = {**S6.tally(per), "cameras_darkened": n_dark, "per_state": per}
            res["D3_dark"][f"{g}/e{e}"] = t
            print(f"D3 {g:12s} e {e:4.2f} darkened cams {n_dark:2d} id {t['identified']}/{t['n']} cw "
                  f"{t['confident_wrong']} fw {t['facelets_wrong']} cov {t['facelet_coverage']:.3f}", flush=True)


def step8_cases(fk, design, model, fixed):
    z = np.load(HERE / "out" / "step8_images.npz")
    rgb = z["rgb"]
    inputs = json.loads((HERE / "out" / "step8_inputs.json").read_text())["states"]
    labels = json.loads((HERE / "out" / "step8_labels.json").read_text())["states"]
    cases = []
    for st, lb in zip(inputs, labels):
        R, t = np.array(st["assumed_cube_pose"]["R"]), np.array(st["assumed_cube_pose"]["t"])
        met = {n: rgb[r] for n, r in zip(st["cameras"], st["metering_rows"])}
        exp_rows = st["exposed_rows"]
        complete = all(n in exp_rows for n in st["cameras"])
        expd = {n: (rgb[exp_rows[n]] if exp_rows.get(n) is not None else met[n]) for n in st["cameras"]}
        cases.append({"tag": f"N{st['index']}_{lb['arm_B']}_{lb['condition']}", "condition": lb["condition"],
                      "met": met, "exp": expd, "exposure": st["exposure"], "ae_complete": complete,
                      "cams": fixed, "R": R, "t": t, "parts": fk.parts(st["robot_joint_state"]),
                      "truth": lb["truth_facelets"], "design": design, "model": model})
    return cases


def linearity(c):
    out = {}
    for n in FIX4:
        e = c["exposure"][n]["e"]
        if e >= 1.0:
            continue
        a, b = c["met"][n].astype(float), c["exp"][n].astype(float)
        unclipped = a.max(-1) < 250
        d = np.abs(b - np.rint(a * e))[unclipped]
        # sticker region only (lit surfaces; the whole image includes the unlit skybox, which the exposure emulation
        # does not scale; region check added after the first E run, a diagnostic only)
        uv, _ = X.metering_points(c["cams"][n], c["design"], c["R"], c["t"], AE8)
        ra, rb = a[uv[..., 1], uv[..., 0]].reshape(-1, 3), b[uv[..., 1], uv[..., 0]].reshape(-1, 3)
        ok = ra.max(-1) < 250
        dr = np.abs(rb - np.rint(ra * e))[ok]
        out[n] = {"e": e, "image_n_px": int(unclipped.sum()), "image_mean_abs_dn": round(float(d.mean()), 3),
                  "image_max_abs_dn": float(d.max()), "sticker_n_px": int(ok.sum()),
                  "sticker_mean_abs_dn": round(float(dr.mean()), 3) if ok.any() else None,
                  "sticker_p99_abs_dn": float(np.percentile(dr, 99)) if ok.any() else None,
                  "sticker_max_abs_dn": float(dr.max()) if ok.any() else None,
                  "sticker_clipped_frac_exposed": round(float((rb.max(-1) >= 250).mean()), 4)}
    return out


def part_e(fk, design, model, fixed, res):
    cases = step8_cases(fk, design, model, fixed)
    m2 = X.extended_gains(model, GAIN_LOW)
    off = [{**c, "imgs": c["met"]} for c in cases]
    on = [{**c, "imgs": c["exp"], "model": m2, "e": {n: (c["exposure"][n]["e"] if c["ae_complete"] else 1.0)
                                                      for n in FIX4}} for c in cases]
    per_off = [{"tag": c["tag"], "condition": c["condition"], "ae_complete": c["ae_complete"],
                **S6.score(e, c["truth"])} for c, e in zip(off, S7.run_estimates(off, S7.STEP7, True))]
    per_on = [{"tag": c["tag"], "condition": c["condition"], "ae_complete": c["ae_complete"],
               **S6.score(e, c["truth"])} for c, e in zip(on, run_exposed(on, STEP8))]
    res["E"] = {"note": "step-8 renders; AE off = STEP7 on the metering frames (fixed exposure e = 1); AE on = STEP8 "
                        "(STEP7 + extended gain grid) on the exposed frames; paired sets use only AE-complete states "
                        "(every needed exposed frame rendered within the budget)", "sets": {}}
    for sub, keep in (("paired_all", lambda p: p["ae_complete"]),
                      ("paired_bright", lambda p: p["ae_complete"] and p["condition"] == "bright"),
                      ("paired_not_bright", lambda p: p["ae_complete"] and p["condition"] != "bright"),
                      ("AE_incomplete", lambda p: not p["ae_complete"])):
        for name, per in (("AE_off_STEP7", per_off), ("AE_on_STEP8", per_on)):
            pp = [p for p in per if keep(p)]
            if not pp:
                continue
            t = {**S6.tally(pp), "n_saturated_pair": sum(p["n_saturated_pair"] for p in pp), "per_state": pp}
            res["E"]["sets"][f"{sub}/{name}"] = t
            print(f"E {sub:10s} {name:13s} id {t['identified']}/{t['n']} unk {t['unknown']} cw {t['confident_wrong']} "
                  f"fw {t['facelets_wrong']} cov {t['facelet_coverage']:.3f} satpair {t['n_saturated_pair']}",
                  flush=True)
            for p in pp:
                print("      ", p["tag"], p["label"], p["reason"], p["wrong_facelets"], p["camera_faults"], flush=True)
    res["E"]["exposure"] = {c["tag"]: {n[:13]: {k: c["exposure"][n].get(k) for k in ("e", "f_clip", "peak")}
                                       for n in FIX4} for c in cases}
    res["E"]["linearity"] = {c["tag"]: linearity(c) for c in cases}
    for c in cases:
        print("E exposure", c["tag"], {n[:9]: c["exposure"][n]["e"] for n in FIX4}, "AE complete", c["ae_complete"],
              flush=True)
        print("E linearity", c["tag"], res["E"]["linearity"][c["tag"]], flush=True)
    # AE decisions re-computed from the stored metering frames must equal those the render process used
    res["E"]["exposure_recomputed_equal"] = all(
        exposures({**c, "imgs": c["met"]})[n]["e"] == c["exposure"][n]["e"] for c in cases for n in FIX4)
    print("E exposure recomputed equal:", res["E"]["exposure_recomputed_equal"], flush=True)


def main() -> None:
    which = sys.argv[1] if len(sys.argv) > 1 else "D"
    t0 = time.perf_counter()
    res = json.loads(OUT.read_text()) if OUT.exists() else {}
    res["status"] = "UNSCORED DEVELOPMENT CHECK (D47 step 8)"
    res["exposure_config"] = AE8.__dict__
    res["gain_low"] = GAIN_LOW
    if "D" in which:
        groups, fixed, design, model = S7.load_all()
        part_d(groups, res)
    if "E" in which:
        _, _, fixed, design, model, _ = S7.S4.load()
        part_e(S7.FK.RobotFK(), design, model, fixed, res)
    res[f"wall_s_last_run_{which}"] = round(time.perf_counter() - t0, 1)
    OUT.write_text(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
