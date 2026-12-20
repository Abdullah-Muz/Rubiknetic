"""D47 step 13 (DEVELOPMENT; UNSCORED; 2026-12-19): estimator revision for realistic camera sensors.

This is decision-brief item E4-2 carried out as a DEVELOPMENT step only. The user's decisions E4-1 (where the sensor
model is used / which design camera) and E4-2 (whether the gates are revised before S2) stay OPEN; nothing here
adopts a design camera, freezes a setting for S2, or counts as held-out evidence.

DEVELOPMENT PROTOCOL (written, committed and pushed BEFORE any gate was changed or tuned; ``PROPOSAL``)

D0 Disclosure. Before this protocol: the step-12 results and RCA (README step 12) and one diagnostic on the tuning set
   below (battery states, nominal, seed 0, step-12 estimator): of the stickers read with the noiseless image and
   rejected under nominal noise, about 90 % have a projected thin dimension of 2-4 px (grazing faces), where the
   bilinear demosaic mixes the neighbouring border / sticker into the 5 x 5 patch (365 of 472 such stickers lost to
   "nonuniform"); a further ~100 stickers of every size are lost to the ring gate. No gate was changed in response.
D1 Material. Existing images only; no render, no physics step, no compile, no new seed or seed block. The noise keys
   are the step-12 keys (``evaluate_noise.Noise``, root 4713).
   TUNING SET (the only material looked at while choosing a change): the 22 step-9 battery states, view 1 with
   auto-exposure as rule N3, noise seed 0, levels none / low / nominal / pessimistic (stress looked at as a
   diagnostic only), plus the factor variants of D2 (nominal keys, seed 0).
   Everything else (noise seeds 1 and 2, the step-8, step-10, fixed-exposure, fault, misaligned-layer and real-pose
   sets, N1-N3) is NOT looked at during tuning; it is used only in the final check D6. It is still development
   material (images and states from development seed blocks), so D6 is a development check, not held-out evidence.
D2 Factor breakdown (step-12 estimator, before any change): on the tuning set, the nominal level with ONE component
   removed (Bayer mosaic + demosaic, blur, dark offset, fixed pattern PRNU + DSNU, per-channel QE + white balance,
   temporal noise) and the temporal-noise-only level with ONE component added (the same five). Reported: identified
   / UNKNOWN / confident-wrong and the per-camera sticker gate codes. The six variants already in
   ``results_noise_rca.json`` (same keys, same code) are reused, the others are run here.
D3 What may change (estimator side only; new ``EstimatorConfig`` fields, default OFF so every earlier config, frozen
   setting and test is unchanged):
   (a) patch extraction: how the RGB value of each sticker sample point and each border-ring point is taken from the
       image (e.g. colour-filter-aware reading of measured photosite values, sampling inside the footprint eroded by
       the point-spread / demosaic support);
   (b) the patch-uniformity thresholds (max_chroma_mad, max_logi_mad): may be scaled by the per-pixel noise the EMVA
       1288 model predicts from the patch's own DN (camera data-sheet constants in the config; no level-specific
       information: ONE estimator config for every level, the estimator is never told the noise level);
   (c) the alignment alias check (edge mode): its margin may be scaled by the noise / feature density, and the
       alignment score may use the same extraction as (a);
   (d) a numpy-only demosaic or binning step inside the estimator, if (a) is not enough.
   NOT changed: tau_facelet, max_unknown, the colour model and gain grid, legality completion, the centre check, the
   blank-image check, the FK occlusion mask, the ring gate's thresholds (ring_ratio, ring_abs), min_intensity, the
   camera-fault rules (at_bound, poor_alignment floor, drop of faulted cameras), fusion and its verification, the
   layer test, the auto-exposure rule. The sensor model (``sensor_noise.py``, simulator side) is not changed.
D4 Acceptance targets (stated now; judged on the final check D6, pooled over seeds as in rule N4):
   T1 (hard) 0 confident-wrong states in every cell at every level, including fused, N1-N3, bumped cameras, real
      pose; a violation means the revision is NOT proposed (reported as a negative result with RCA).
   T2 none and low: identified per cell not below step 12 by more than 1 state per seed (paired loss reported).
   T3 nominal: AE single view identified >= 0.5 x the low-level count (step 12: low 57/78 -> >= 29/78); fixed
      exposure >= 0.5 x low (69/99 -> >= 35/99); fused >= 55/66.
   T4 pessimistic: AE single view identified >= 0.25 x low (>= 15/78); reported either way. Stress: no target.
   T5 camera faults on unperturbed cameras (step-9 battery, 88 camera images per seed): 0 at none and low; <= 2 per
      seed at nominal (step 12: 17 alignment_alias + 5 poor_alignment in 264).
   T6 bumped-camera sets: still 0 confident-wrong; the bumped camera still faulted or the state UNKNOWN. Layer test:
      no KNOWN-and-unflagged misaligned case; 0 false flags on the negatives.
   T7 all existing perception tests pass; every gate change gets new tests.
   Targets not met are reported as not met; no target is changed after D6 has been seen.
D5 Tuning record: every configuration tried on the tuning set is listed in README step 13 with its tuning-set
   result (no unreported variants). Tuning stops when T3 / T5 are met on the tuning set or after the variants listed.
D6 Final check: ``evaluate_noise.py`` rule N0-N6 re-run UNCHANGED (same material, levels, seeds, keys, tallies,
   intervals) with only the estimator config replaced by the step-13 config (selected by an environment variable;
   step-12 result files are not overwritten), one process at a time, ``free -g`` >= 4 GB before each start, peak RSS
   per process < 1.5 GB (run the parts in smaller batches if needed). Reported side by side with step 12.

Run (WSL, worktree root): OMP_NUM_THREADS=1 PYTHONPATH=src python -B experiments/D47_g5_perception/noise_dev.py
  factors [step12|step13]   # D2 factor variants on the tuning set
  levels  [step12|step13|candidate]   # tuning set at none / low / nominal / pessimistic / stress, seed 0
  level   <pipeline> <lv[,lv]>        # the same for the listed levels only
"""
from __future__ import annotations

import json
import resource
import sys
import time
from collections import Counter
from dataclasses import replace
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evaluate_noise as EN  # noqa: E402
import sensor_noise as SN  # noqa: E402

E9, X = EN.E9, EN.X
NOM = SN.LEVELS["nominal"]
TEMPORAL = replace(NOM, bayer=False, blur_px=0.0, dark_offset_dn=0.0, prnu=0.0, dsnu_e=0.0, qe_rel=(1.0, 1.0, 1.0))
FACTORS = {"bayer": {"bayer": True}, "blur": {"blur_px": NOM.blur_px}, "offset": {"dark_offset_dn": NOM.dark_offset_dn},
           "fixed_pattern": {"prnu": NOM.prnu, "dsnu_e": NOM.dsnu_e}, "qe_wb": {"qe_rel": NOM.qe_rel}}
OFF = {"bayer": {"bayer": False}, "blur": {"blur_px": 0.0}, "offset": {"dark_offset_dn": 0.0},
       "fixed_pattern": {"prnu": 0.0, "dsnu_e": 0.0}, "qe_wb": {"qe_rel": (1.0, 1.0, 1.0)},
       "temporal": {"full_scale_e": 1e12, "read_noise_e": 0.0}}
VARIANTS = {"nominal": NOM, "temporal_only": TEMPORAL,
            **{f"nominal-{k}": replace(NOM, **v) for k, v in OFF.items()},
            **{f"temporal+{k}": replace(TEMPORAL, **v) for k, v in FACTORS.items()}}
# step-12 RCA names of the variants that are identical (same parameters, keys and code)
RCA_SAME = {"nominal": "nominal", "temporal_only": "temporal_only", "nominal-bayer": "no_bayer",
            "nominal-blur": "no_blur", "nominal-offset": "no_offset", "nominal-temporal": "optics_only"}
GEOM = ("backfacing", "behind", "outside", "robot")


# Protocol D5: every estimator configuration tried on the tuning set (overrides of the step-12 config), in order.
EMVA_NOMINAL = dict(noise_k_dn_per_e=255.0 / NOM.full_scale_e, noise_read_e=NOM.read_noise_e,
                    noise_wb=tuple(round(1.0 / q, 4) for q in NOM.qe_rel))
CANDIDATES = {
    # Tuning-set results (22 battery states, seed 0): identified none / nominal / pessimistic; nominal sticker gate codes
    # ok / nonuniform / ring; nominal camera faults (88 camera images). Step 12: 16 / 0 / 0; 1,031 / 436 / 161.
    # c1: first cfa_read (sticker: deepest photosite; ring: farthest from every sticker inside the cubie face, inside-
    #     sticker photosites allowed): 9 / 2 / -; 1,313 / 105 / 210; alias 1, poor 2. Replaced (cannot be re-run with
    #     the current code: the ring rule changed).
    "c1_cfa": dict(cfa="RGGB"),
    # c2: nearest photosite >= 0.75 px inside / outside: 15 / 2 / -; 1,308 / 126 / 194; alias 1, poor 2.
    "c2_cfa_near": dict(cfa="RGGB", cfa_margin_px=0.75, cfa_rule="margin"),
    # c3: rule "own", margin 1.5: 15 / 1 / 0; 1,308 / 133 / 187; alias 2, poor 2.
    "c3_cfa_own": dict(cfa="RGGB", cfa_margin_px=1.5, cfa_rule="own"),
    # c4: c3 + noise-scaled uniformity (nsig 2, nominal EMVA constants): 15 / 4 / 0; 1,344 / 91 / 193; alias 2, poor 2.
    "c4_cfa_own_noise": dict(cfa="RGGB", cfa_margin_px=1.5, cfa_rule="own", noise_nsig=2.0, **EMVA_NOMINAL),
    # c5: c3 + clean sticker subset (>= 1 px, >= 3 points): 15 / 5 / 0; 1,350 / 88 / 190; alias 2, poor 2.
    "c5_cfa_own_clean": dict(cfa="RGGB", cfa_margin_px=1.5, cfa_rule="own", cfa_clean_px=1.0, cfa_min_clean=3),
    # c6: c5 + ring rule on the cubie edge too: 15 / 9 / -; 1,330 / 89 / 209; poor 2 (none: ring 100, no fault).
    "c6_ring_both_clean": dict(cfa="RGGB", cfa_margin_px=1.5, cfa_rule="own", cfa_ring_both=True, cfa_clean_px=1.0,
                               cfa_min_clean=3),
    # c7: c6 + noise-scaled uniformity + clean ring subset: 16 / 8 / 0; 1,367 / 73 / 188; alias 4, poor 2 (none: one
    #     alias fault); pessimistic 1,135 / 176 / 317, poor 17, alias 12.
    "c7_c6_noise_ringclean": dict(cfa="RGGB", cfa_margin_px=1.5, cfa_rule="own", cfa_ring_both=True,
                                  cfa_clean_px=1.0, cfa_min_clean=3, cfa_ring_clean_px=1.0, noise_nsig=2.0,
                                  **EMVA_NOMINAL),
    # c8: c7 with the edge alias test on the un-loosened gates: 16 / 9 / -; 1,367 / 72 / 189; poor 2, no alias fault
    #     (none: no fault); 0 wrong facelets in 1,915 read. Tuning stopped here (protocol D5: tuning-set T3 / T5 met);
    #     c8 = STEP13 (evaluate_noise.py).
    "c8_c7_strict_alias": dict(cfa="RGGB", cfa_margin_px=1.5, cfa_rule="own", cfa_ring_both=True,
                               cfa_clean_px=1.0, cfa_min_clean=3, cfa_ring_clean_px=1.0, noise_nsig=2.0,
                               align_alias_strict_gates=True, **EMVA_NOMINAL),
}


def pipeline_cfg(name: str):
    if name == "step12":
        return EN.CFG12
    if name == "step13":
        return EN.CFG13
    if name in CANDIDATES:
        return replace(EN.CFG12, **CANDIDATES[name])
    raise SystemExit(f"unknown pipeline {name}")


def run_variant(cases, design, model, m2, cfg_est, name: str, sensor, level_key: str = "nominal", seed: int = 0):
    nz = EN.Noise(level_key, seed)
    nz.cfg = sensor
    nz._pat = {}
    rows = []
    for i, c in enumerate(cases):
        imgs, es, diag = EN.ae_view(nz, c["met"], c["exp"], {n: c["exposure"][n]["e"] for n in EN.FIX4}, c["cams"],
                                    design, c["R"], c["t"], model, EN.SET_ID["step9"], i)
        e = EN.EST.estimate([imgs[n] for n in EN.FIX4], [c["cams"][n] for n in EN.FIX4], design, c["R"], c["t"], m2,
                            cfg_est, robot_parts=c["parts"], exposures=[es[n] for n in EN.FIX4])
        codes = E9.gate_codes({**c, "imgs": imgs, "e": es, "model": m2}, cfg_est)
        gc = Counter(x for n in EN.FIX4 for x in codes[n][0] if x not in GEOM)
        w, r = EN.wrong_read(e, c["truth"])
        al = {pc["camera"][:13]: {k: (pc.get("alignment") or {}).get(k) for k in ("fault", "score_best", "n_stickers")}
              | {"alias_m": ((pc.get("alignment") or {}).get("alias") or {}).get("m"),
                 "alias_cands": ((pc.get("alignment") or {}).get("alias") or {}).get("candidates")}
              for pc in e.per_camera if pc.get("alignment")}
        rows.append({"variant": name, "tag": c["tag"], "outcome": EN.outcome(e.label, e.state, c["truth"]),
                     "reason": e.reason_code, "n_unknown": int(sum(f == EN.UNKNOWN for f in e.facelets)),
                     "wrong": w, "read": r, "gate_codes": dict(gc), "camera_faults": e.camera_faults,
                     "alignment": al})
    oc = Counter(r["outcome"] for r in rows)
    gc = sum((Counter(r["gate_codes"]) for r in rows), Counter())
    faults = Counter(f for r in rows for f in r["camera_faults"].values())
    summ = {"outcomes": dict(oc), "gate_codes": dict(gc), "camera_faults": dict(faults),
            "wrong_facelets": sum(r["wrong"] for r in rows), "read_facelets": sum(r["read"] for r in rows),
            "mean_unknown_facelets": round(sum(r["n_unknown"] for r in rows) / len(rows), 2)}
    print(f"{name:24s} {dict(oc)} gates {dict(gc)} faults {dict(faults)} wrong {summ['wrong_facelets']}/"
          f"{summ['read_facelets']} rss {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024:.0f} MB", flush=True)
    return rows, summ


def main() -> None:
    mode, pipe = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "step12")
    cfg_est = pipeline_cfg(pipe)
    _, _, fixed, design, model, _ = E9.S7.S4.load()
    fk = E9.S7.FK.RobotFK()
    m2 = X.extended_gains(model, E9.GAIN_LOW)
    cases = E9.battery_cases(fk, design, model, fixed)
    t0 = time.perf_counter()
    res = {"status": "DEVELOPMENT (D47 step 13, protocol D0-D6 in noise_dev.py); tuning set only", "mode": mode,
           "pipeline": pipe, "cfg": cfg_est.__dict__, "rows": [], "summary": {}}
    if mode == "factors":
        rca = json.loads((HERE / "results_noise_rca.json").read_text())["summary"] if pipe == "step12" else {}
        for name, sensor in VARIANTS.items():
            if name in RCA_SAME and RCA_SAME[name] in rca:
                s = rca[RCA_SAME[name]]
                res["summary"][name] = {"outcomes": s["outcomes"], "gate_codes": s["gate_codes"],
                                        "reused_from": f"results_noise_rca.json:{RCA_SAME[name]}"}
                print(f"{name:24s} (reused RCA {RCA_SAME[name]}) {s['outcomes']} gates {s['gate_codes']}", flush=True)
                continue
            rows, summ = run_variant(cases, design, model, m2, cfg_est, name, sensor)
            res["rows"] += rows
            res["summary"][name] = summ
    elif mode in ("levels", "level"):
        for lv in (("none", "low", "nominal", "pessimistic", "stress") if mode == "levels" else sys.argv[3].split(",")):
            sensor = None if lv == "none" else SN.LEVELS[lv]
            rows, summ = run_variant(cases, design, model, m2, cfg_est, lv, sensor, level_key=lv)
            res["rows"] += rows
            res["summary"][lv] = summ
    else:
        raise SystemExit("mode: factors | levels")
    res["wall_s"] = round(time.perf_counter() - t0, 1)
    res["rss_mb_max"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    out = HERE / (f"results_noise_dev_{mode}_{pipe}.json" if mode != "level" else
                  f"results_noise_dev_level_{sys.argv[3].replace(',', '_')}_{pipe}.json")
    out.write_text(json.dumps(res, indent=1, default=str))
    print("wrote", out.name, res["wall_s"], "s", flush=True)


if __name__ == "__main__":
    main()
