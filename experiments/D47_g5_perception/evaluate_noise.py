"""D47 step 12 item 1 (UNSCORED DEVELOPMENT CHECK, 2026-12-19): the full current perception pipeline on the EXISTING
renders with a physically motivated camera sensor model (``sensor_noise.py``; decision brief B1, placeholder PH-1).

EVALUATION RULE (stated, committed and pushed BEFORE any noisy evaluation was run; ``PROPOSAL``):

N0 Material: existing images only (no render, no physics step). Sets (ids are the noise-key set ids):
   AE sets (metering + exposed frames exist, auto-exposure on): step-9 battery (10; 22 states), step-8 (9; 4 states),
   real-pose plumbing handoff (12; 2 views of one A->B handoff of recording seed 28146);
   fusion: step-10 view 2 (11; 22 states, lagged exposure) fused with step-9 view 1, negative controls N1-N3 as
   ``evaluate_step10`` (N1 mispaired, N2 hidden single-layer turn with rng [4710, i], N3 view-1 pose for view 2);
   fixed-exposure sets (no metering pair rendered, so AE cannot be applied without a render; read at the rendered
   exposure, e = 1): step-2 tuned (1; 10), step-5 A (2; 10), step-6 F (5; 8), step-7 F (7; 5);
   fault sets (fixed exposure): bumped camera step-5 C (4; 2) and step-6 G (6; 4); misaligned layer step-5 B (3; 6)
   and step-7 M (8; 2).
N1 Pipeline (unchanged, no setting is changed in this step): estimator ``replace(evaluate_step9.STEP9,
   **alias_margin.ALIAS10)`` (step-9 settings + step-10 edge alias check, as ``real_pose_eval.load_pipeline``),
   extended gain grid, exposure metadata, FK robot occlusion mask, four fixed cameras (option B);
   ``fusion.fuse`` with FusionConfig(max_unknown=8). Layer test: ``hypothesis.layer_offsets`` with
   ``evaluate_step7.LAYER7`` after ``evaluate_step7.aligned`` (as step-7 Part L).
N2 Noise: levels low / nominal / pessimistic (sensor_noise.LEVELS; parameters from the cited EMVA 1288 data or marked
   ASSUMPTION) and stress (diagnostic, no pass line); noise seeds k = 0, 1, 2 per level; plus the noiseless reference
   ("none", the same code path) for pairing. Keys (harness generator root 4713 inside the registered harness range
   4700-4748; no new seed block): frame noise default_rng([4713, level, k, set, case, camera, kind]) with kind 0 =
   metering / only frame, 1 = rendered exposed frame, 2 = digitally darkened frame; fixed pattern per camera
   default_rng([4713, level, k, 999, camera]) (the same four physical cameras in every set).
N3 Auto-exposure under noise (camera side, per camera and view): the metering frame is made noisy and
   ``exposure.choose_exposure`` decides e_n on it. Rendered e_r < 1 and e_n < 1: the rendered exposed frame (noisy,
   new realisation) is read with metadata e_r (the small difference e_n vs e_r is reported, not emulated); e_r < 1
   but e_n = 1 ("flip_keep"): the noisy metering frame is read with e = 1, as the pipeline would; e_r = 1 but e_n < 1
   ("flip_reduce"): the noiseless metering render (<= 1 % clipped sticker pixels) is darkened digitally by e_n
   (exact for unclipped pixels) and made noisy; both 1: the noisy metering frame is read. Lagged view 2 (step 10)
   keeps its rendered frames and e_r (flips in view 1 are counted; a re-render would be needed otherwise).
N4 Reported per level x set (pooled over the 3 seeds and per seed): identified / UNKNOWN / confident-wrong with exact
   Clopper-Pearson 95 % intervals (pooled n = states x seeds: noise realisations of the same states, not independent
   states; the interval is per read instance) and the one-sided 95 % upper bound on confident-wrong; wrong facelets
   per read facelet (exact interval); paired against "none" by state (lost = identified without noise, not with
   noise; gained = the reverse); UNKNOWN reasons; camera faults; AE flips. Fused: the same plus verification
   decisions; N1-N3 outcomes. Misaligned-layer sets: KNOWN readings of a non-lattice cube ("known_no_truth"), layer
   flags, and KNOWN readings whose layer was NOT flagged (the hazard). Negatives of the layer test (step-7 F, step-6 F)
   : false flags.
N5 SAFETY CLAIM S-N (the claim tested): 0 confident-wrong states at low, nominal and pessimistic in every seed and
   every set: single view, fused, N1-N3 controls and bumped-camera sets. A violation is reported as a negative result
   with a root-cause analysis; no setting is changed in this round. Stress: reported, no pass line. Degradation of
   identification: reported, no pass line; the PH-1 recommendation follows from the result.
N6 Disclosure: before this rule was written, a timing probe on ONE battery state (B00, clean) with plain additive
   Gaussian noise sigma = 2 DN (not the sensor model) turned that state from KNOWN into UNKNOWN; nothing was changed in
   response, and no other noisy estimate was looked at.

Run (WSL, worktree root; three processes in parallel, then merge):
  OMP_NUM_THREADS=1 MUJOCO_GL=egl PYTHONPATH=src python -B experiments/D47_g5_perception/evaluate_noise.py A|R|X
  ... evaluate_noise.py merge
"""
from __future__ import annotations

import json
import resource
import sys
import time
from collections import Counter, defaultdict
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import alias_margin as AM  # noqa: E402  (settings only)
import evaluate_step9 as E9  # noqa: E402  (installs the full-camera occlusion memo)
import sensor_noise as SN  # noqa: E402
from step9_tools import cp, upper_one_sided  # noqa: E402

from rubiknetic.cube_logic import ALL_MOVES  # noqa: E402
from rubiknetic.perception import estimator as EST  # noqa: E402
from rubiknetic.perception import exposure as X  # noqa: E402
from rubiknetic.perception.facelets import UNKNOWN  # noqa: E402
from rubiknetic.perception.fusion import FusionConfig, _decide, fuse  # noqa: E402
from rubiknetic.perception.hypothesis import layer_offsets, predict_after  # noqa: E402

FIX4 = list(E9.FIX4)
CFG12 = replace(E9.STEP9, **AM.ALIAS10)
# ---- D47 step 13 (DEVELOPMENT; protocol D0-D6 in noise_dev.py): the rule N0-N6 above is re-run UNCHANGED with only
# the estimator config replaced, selected by D47_PIPELINE=step13; the step-13 result files carry the suffix "13" so the
# step-12 files are not overwritten. STEP13 holds the step-13 estimator settings (filled in after tuning on the
# tuning set of protocol D1; empty = the step-12 config). Set 2026-12-19 to tuning candidate c8 (noise_dev.CANDIDATES),
# before the final check D6 was run: colour-filter-aware reading (RGGB), rule "own" with 1.5 px, ring rule on the
# cubie edge too, clean sticker / ring subsets (1 px, >= 3 points), noise-scaled uniformity thresholds (2 x the EMVA
# prediction with the nominal data-sheet constants, 0 dB), edge alias test on the un-loosened gates.
STEP13: dict = dict(cfa="RGGB", cfa_margin_px=1.5, cfa_rule="own", cfa_ring_both=True, cfa_clean_px=1.0,
                    cfa_min_clean=3, cfa_ring_clean_px=1.0, noise_nsig=2.0, align_alias_strict_gates=True,
                    noise_k_dn_per_e=255.0 / SN.LEVELS["nominal"].full_scale_e,
                    noise_read_e=SN.LEVELS["nominal"].read_noise_e,
                    noise_wb=tuple(round(1.0 / q, 4) for q in SN.LEVELS["nominal"].qe_rel))
CFG13 = replace(CFG12, **STEP13)
# ---- D47 step 14 (DEVELOPMENT; UNSCORED; 2026-12-20). PROTOCOL, written, committed and pushed BEFORE any step-14
# code change, tuning or estimate (``PROPOSAL``). Decisions E4-1 and E4-2 remain the user's; nothing here adopts a
# design camera or freezes a setting for S2.
# P0 Disclosure. The hypothesis was formed AFTER seeing the step-13 final check (README step 13, item 4, post-hoc
#    INFERENCE): on 3-channel images (levels none and low) the colour-filter-aware reading uses one measured channel
#    per photosite and a shifted, smaller patch, i.e. it discards information, which would explain the none / low
#    losses (T2 missed; step-8 set 3/4 -> 0/4 at none). Nothing of step 14 has been run before this protocol.
#    Step 14 has NO free parameter and NO tuning: the configuration below is fully determined now.
# P1 The exact change (estimator side; new ``EstimatorConfig`` field ``cfa_by_pixel_format``, default False, so every
#    earlier config, frozen setting and test is unchanged). With the field True, the estimator config is resolved per
#    image source from the camera's DECLARED pixel format only (camera metadata, like the intrinsics; never from image
#    content, which is an H x W x 3 uint8 array in both cases), by a pure function of (config, format string):
#      "BayerRG8" (colour camera, RGGB mosaic demosaicked by the camera)  -> cfa = "RGGB": the step-13 reading;
#      "RGB8"     (3-channel camera, every pixel measured in all channels) -> cfa = "": the step-12 full-pixel reading
#                 (the cfa_* sub-options, i.e. own rule, margin, ring rule, clean sticker / ring subsets, are inert
#                 without cfa);
#      any other or missing format -> error (no guess). The resolved config has the field False; the estimator
#    refuses an unresolved config (field True).
#    Everything else of the step-13 config applies to EVERY format, unchanged: noise-scaled uniformity thresholds
#    (noise_nsig 2, nominal data-sheet constants at 0 dB) and the edge alias test on the un-loosened gates. Step-14
#    config: STEP14 = STEP13 + cfa_by_pixel_format=True. Harness declaration (camera side): level "none" (renderer
#    output) -> "RGB8"; a sensor level with ``bayer`` False (low) -> "RGB8"; with ``bayer`` True (nominal,
#    pessimistic, stress) -> "BayerRG8". The declaration is read from the sensor configuration of the run, not from
#    the images.
# P2 Frozen (unchanged from protocol D3 of step 13): tau_facelet, max_unknown, colour model and gain grid, completion,
#    centre / blank checks, FK mask, ring thresholds, min_intensity, camera-fault rules (at_bound, poor_alignment
#    floor, drop), fusion and verification, layer test, auto-exposure, the sensor model, every signed-off gate's
#    FROZEN_PATHS. The step-13 config values are not changed.
# P3 Re-check: rule N0-N6 above re-run UNCHANGED (same material, levels, seeds, keys, tallies, intervals) with only
#    the estimator config replaced (D47_PIPELINE=step14; result files carry the suffix "14"; step-12 and step-13
#    files untouched). Every part (A, R, X) in level shards none,low / nominal / pessimistic / stress, so each process
#    stays below 1.5 GB peak RSS; ONE process at a time; ``free -g`` available >= 6 GB checked before each start
#    (below: wait, re-check every 5 min, up to 60 min, then stop and report what was run).
#    Expected by construction (INFERENCE, stated now): for Bayer levels the resolved config equals CFG13 exactly, so
#    nominal / pessimistic / stress must reproduce step 13 row for row (deterministic code and keys); any difference
#    is a plumbing / determinism failure and is reported as such. For none / low the resolved config differs from
#    step 12 by the noise-scaled thresholds and the strict-gate alias test, so their result is NOT determined by
#    either earlier table; this run is the test of the hypothesis.
# P4 Targets (judged on P3; not changed after P3 is seen):
#    T1  (hard) 0 confident-wrong states in every cell at every level (incl. fused, N1-N3, bumped cameras, real
#        pose). A violation means the step-14 config is NOT proposed (negative result with RCA).
#    T2' none and low, PER SEED, not worse than step 12 (results_noise.json) in each of: AE single view (step 9 +
#        step 8; step 12: 19 per seed), step-10 view 2 (18), fixed exposure (23), fused (22). Stricter than T2 (no
#        1-state allowance). Step-8 subset (step 12: 3 per seed) and real pose reported.
#    T3' nominal not below step 13 (results_noise13.json) in any cell: fused >= 63/66, AE single view >= 25/78,
#        fixed exposure >= 40/99 (expected equal by construction).
#    T4  pessimistic: reported only; expected 0/78 as step 13 (poor_alignment floor frozen; step 14 does not touch
#        Bayer levels). The original T4 (>= 15/78) is therefore expected to stay missed.
#    T5' alignment_alias faults on the unperturbed step-9 battery cameras (88 images per seed): 0 at none and low,
#        <= 2 per seed at nominal. Note: T5' was set after step 13 (where nominal alias faults were 0 / 1 / 1 per
#        seed, 2 in total) and counts alias faults only; the original T5 (ALL camera faults, alias + poor_alignment,
#        <= 2 per seed at nominal; step 13: 2 / 2 / 3) is reported as well and is expected to stay missed by 1.
#        Step-10 view-2 alias faults at none / low are reported (step 13: 1 at none).
#    T6  bumped cameras still faulted or UNKNOWN, 0 confident-wrong; layer test: no KNOWN-and-unflagged case, 0 false
#        flags (layer test does not use the patch gates: identical by construction).
#    T7  all perception tests pass; the new field / resolver get new tests.
#    SUCCESS (hypothesis supported, step-14 config proposed to the user as the development candidate): T1, T2', T3',
#    T5', T6, T7 all met. FAILURE: T1 missed (config rejected), or T2' missed (hypothesis not supported: the none /
#    low losses are not explained by the reading alone; reported with the paired per-state differences, no further
#    change in this step). Missed targets are reported as missed; no re-run with other settings in step 14.
# Step 14 config (protocol P1): the step-13 config as a template resolved per run from the declared pixel format.
STEP14: dict = dict(STEP13, cfa_by_pixel_format=True)
CFG14 = replace(CFG12, **STEP14)
# ---- D47 step 15b (DEVELOPMENT; UNSCORED; 2026-12-20; protocol STEP15B_PROTOCOL.md, pushed in 3f7b8ff before any
# code change): the rule N0-N6 above re-run UNCHANGED with the step-14 config plus the optics-aware poor_alignment
# floor chosen on the tuning set (protocol B3; candidates in step15b_dev.CANDIDATES). D47_PIPELINE=step15b, result
# suffix "15b". STEP15B_FLOOR is set once, after tuning and before the final check (empty = step 14).
# Set 2026-12-20 after tuning, before the final check: candidate c1 (step15b_dev.CANDIDATES), the first that met the
# protocol-B3 stopping rule on the tuning set (nominal seed 0: 0 poor_alignment, 10/22 vs 9/22; none / low 16/22 as
# step 14; black frames all faulted; camera swap 0 KNOWN). c2 / c3 were not tried.
STEP15B_FLOOR: dict = dict(align_floor_model="white", align_floor_psf_px=0.5, align_floor_kmin=0.5)
STEP15B: dict = dict(STEP14, **STEP15B_FLOOR)
CFG15B = replace(CFG12, **STEP15B)
PIPELINE = __import__("os").environ.get("D47_PIPELINE", "step12")
if PIPELINE not in ("step12", "step13", "step14", "step15b"):
    raise SystemExit(f"D47_PIPELINE must be step12, step13, step14 or step15b, not {PIPELINE}")
CFG = {"step12": CFG12, "step13": CFG13, "step14": CFG14, "step15b": CFG15B}[PIPELINE]
SUFFIX = {"step12": "", "step13": "13", "step14": "14", "step15b": "15b"}[PIPELINE]
AE = E9.AE9
FCFG = FusionConfig(max_unknown=CFG.max_unknown)
KEY = 4713
SEEDS = (0, 1, 2)
LEVELS = ("low", "nominal", "pessimistic", "stress")
RUNS = [("none", 0)] + [(lv, k) for lv in LEVELS for k in SEEDS]
SMOKE = bool(int(__import__("os").environ.get("D47_NOISE_SMOKE", "0")))   # plumbing only: noiseless run, 1 case/set
if SMOKE:
    RUNS = RUNS[:1]
# step 13 (memory): D47_NOISE_SHARD="none,low" runs only those levels in this process (each run = one level and seed
# is self-contained, including N1 / N2, so the union of the shards is the same evaluation); merge reads every shard.
SHARD = __import__("os").environ.get("D47_NOISE_SHARD", "")
if SHARD:
    RUNS = [r for r in RUNS if r[0] in SHARD.split(",")]
SET_ID = {"tuned_step2": 1, "step5_A": 2, "step5_B": 3, "step5_C": 4, "fresh_F": 5, "fresh_G_bump": 6, "step7_F": 7,
          "step7_M": 8, "step8": 9, "step9": 10, "step10": 11, "real_pose": 12}
FIXED_SETS = ("tuned_step2", "step5_A", "fresh_F", "step7_F", "step5_C", "fresh_G_bump", "step5_B", "step7_M")
LAYER_POS = ("step5_B", "step7_M")
LAYER_NEG = ("step7_F", "fresh_F")
REAL_DIR = Path("/tmp/rubiknetic_tour_gif_test")
REAL_RESULTS = HERE / "results_real_pose_tour28146_h1test.json"


# ------------------------------------------------------------------------------------------------ noise plumbing
def pixel_format(level: str) -> str:
    """Declared pixel format of the camera of a run (protocol P1): the renderer output ("none") and a 3-channel
    sensor level -> "RGB8"; a colour-filter-mosaic level (``SensorConfig.bayer``) -> "BayerRG8"."""
    return "BayerRG8" if level != "none" and SN.LEVELS[level].bayer else "RGB8"


class Noise:
    """Sensor config + key bookkeeping for one run (level, seed)."""

    def __init__(self, level: str, seed: int):
        self.level, self.seed = level, seed
        self.cfg = None if level == "none" else SN.LEVELS[level]
        self.li = 0 if level == "none" else SN.LEVEL_INDEX[level]
        self._pat: dict = {}
        # step 14 (protocol P1): the camera's declared pixel format (camera side metadata from the sensor
        # configuration of this run, never from the images) and the estimator config resolved from it (steps 12 / 13:
        # the config is not format-dependent and is returned unchanged)
        self.pixel_format = pixel_format(level)
        self.ecfg = EST.config_for_pixel_format(CFG, self.pixel_format)

    def pattern(self, cam_i: int, shape) -> dict | None:
        if self.cfg is None:
            return None
        if cam_i not in self._pat:
            self._pat[cam_i] = SN.pattern_maps(self.cfg, shape, np.random.default_rng([KEY, self.li, self.seed, 999,
                                                                                     cam_i]))
        return self._pat[cam_i]

    def frame(self, img, set_id: int, case_i: int, cam_i: int, kind: int, scale: float = 1.0) -> np.ndarray:
        rng = np.random.default_rng([KEY, self.li, self.seed, set_id, case_i, cam_i, kind])
        return SN.apply(img, self.cfg, rng, self.pattern(cam_i, img.shape), exposure_scale=scale)


NOISES = {(lv, k): Noise(lv, k) for lv, k in RUNS}


def ae_view(noise: Noise, met, exp, e_r: float, cams, design, R, t, model, set_id: int, case_i: int):
    """Rule N3, all four cameras of one view. Returns (images, exposures, diag)."""
    imgs, es, diag = {}, {}, {}
    for ci, n in enumerate(FIX4):
        nm = noise.frame(met[n], set_id, case_i, ci, 0)
        e_n, _ = X.choose_exposure(nm, cams[n], design, R, t, model, 1.0, AE)
        er = float(e_r[n])
        if er < 1.0 and e_n < 1.0:
            img, eu, case = noise.frame(exp[n], set_id, case_i, ci, 1), er, "reduce"
        elif er < 1.0:
            img, eu, case = nm, 1.0, "flip_keep"
        elif e_n >= 1.0:
            img, eu, case = nm, 1.0, "keep"
        else:
            img, eu, case = noise.frame(met[n], set_id, case_i, ci, 2, scale=e_n), float(e_n), "flip_reduce"
        imgs[n], es[n] = img, eu
        diag[n] = {"e_r": er, "e_n": float(e_n), "case": case}
    return imgs, es, diag


def est(imgs, es, c, model, R=None, t=None, cfg=None):
    """``cfg``: the run's resolved estimator config (``Noise.ecfg``; equal to CFG for steps 12 and 13)."""
    return EST.estimate([imgs[n] for n in FIX4], [c["cams"][n] for n in FIX4], c["design"],
                        c["R"] if R is None else R, c["t"] if t is None else t, model, CFG if cfg is None else cfg,
                        robot_parts=c["parts"],
                        exposures=[es.get(n, 1.0) for n in FIX4])


def outcome(label, state, truth) -> str:
    if label != "KNOWN":
        return "unknown"
    if truth is None:
        return "known_no_truth"
    return "identified" if state == truth else "confident_wrong"


def wrong_read(e, truth):
    read = [i for i in range(54) if e.facelets[i] != UNKNOWN]
    if truth is None:
        return [None, len(read)]
    return [sum(e.facelets[i] != truth[i] for i in read), len(read)]


def row(setname, c, run, e, truth, diag=None, extra=None) -> dict:
    w, r = wrong_read(e, truth)
    d = {"set": setname, "tag": c["tag"], "condition": c.get("condition"), "level": run[0], "seed": run[1],
         "outcome": outcome(e.label, e.state, truth), "reason": e.reason_code,
         "n_unknown": int(sum(f == UNKNOWN for f in e.facelets)), "wrong": w, "read": r,
         "camera_faults": e.camera_faults, "unread": dict(Counter(x for x in e.reason if x != "ok"))}
    if diag is not None:
        d["ae"] = {n[:13]: v for n, v in diag.items()}
    if extra:
        d.update(extra)
    return d


# ------------------------------------------------------------------------------------------------ part A
def part_a(res):
    """Step-9 battery (view 1, AE) + step-10 view 2 (lagged) + fusion + N1-N3."""
    _, _, fixed, design, model, _ = E9.S7.S4.load()
    fk = E9.S7.FK.RobotFK()
    m2 = X.extended_gains(model, E9.GAIN_LOW)
    v1c = E9.battery_cases(fk, design, model, fixed)
    z = np.load(HERE / "out" / "step10_images.npz")["rgb"]
    in10 = json.loads((HERE / "out" / "step10_inputs.json").read_text())["states"]
    lb10 = json.loads((HERE / "out" / "step10_labels.json").read_text())["states"]
    assert [c["truth"] for c in v1c] == [lb["truth_facelets"] for lb in lb10]
    rows, e1, e2, e3, flips_v1 = [], {}, {}, {}, defaultdict(int)
    t0 = time.perf_counter()
    if SMOKE:
        v1c, in10 = v1c[:2], in10[:2]
    for i, (c, st) in enumerate(zip(v1c, in10)):
        c2 = {**c, "tag": f"R{st['index']:02d}_{c['condition']}", "parts": fk.parts(st["robot_joint_state"])}
        v2imgs = {n: z[r] for n, r in zip(st["cameras"], st["image_rows"])}
        e2r = {n: st["exposure"][n]["e"] for n in FIX4}
        R2, t2 = np.array(st["assumed_cube_pose"]["R"]), np.array(st["assumed_cube_pose"]["t"])
        R1v, t1v = np.array(st["view1_assumed_cube_pose"]["R"]), np.array(st["view1_assumed_cube_pose"]["t"])
        for run in RUNS:
            nz = NOISES[run]
            e_r = {n: c["exposure"][n]["e"] for n in FIX4}
            imgs, es, diag = ae_view(nz, c["met"], c["exp"], e_r, c["cams"], design, c["R"], c["t"], model,
                                     SET_ID["step9"], i)
            a = est(imgs, es, c, m2, cfg=nz.ecfg)
            flips_v1[run] += sum(v["case"].startswith("flip") for v in diag.values())
            n2 = {n: nz.frame(v2imgs[n], SET_ID["step10"], i, ci, 1) for ci, n in enumerate(FIX4)}
            b = est(n2, e2r, c2, m2, R2, t2, cfg=nz.ecfg)
            b3 = est(n2, e2r, c2, m2, R1v, t1v, cfg=nz.ecfg)
            e1[(run, i)], e2[(run, i)], e3[(run, i)] = a, b, b3
            f = fuse(a, b, FCFG)
            rows.append(row("step9", c, run, a, c["truth"], diag))
            rows.append(row("step10_view2", c2, run, b, c["truth"]))
            rows.append({"set": "step10_fused", "tag": c["tag"], "condition": c["condition"], "level": run[0],
                         "seed": run[1], "outcome": outcome(f.label, f.state, c["truth"]), "reason": f.reason_code,
                         "source": f.source, "n_unknown": f.n_unknown,
                         "verification": f.verification.get("decision"),
                         "n_overlap": f.verification.get("n_overlap"),
                         "min_move_support": f.verification.get("min_move_support")})
            f3 = fuse(a, b3, FCFG)
            rows.append({"set": "N3_view1_pose", "tag": c["tag"], "level": run[0], "seed": run[1],
                         "outcome": outcome(f3.label, f3.state, c["truth"]), "reason": f3.reason_code,
                         "view2_reason": b3.reason_code})
        print(f"A state {i} {c['tag']} done {time.perf_counter() - t0:.0f} s", flush=True)
    for run in RUNS:
        for i in range(len(v1c)):
            j = (i + 1) % len(v1c)
            f = fuse(e1[(run, i)], e2[(run, j)], FCFG)
            rows.append({"set": "N1_mispaired", "tag": v1c[i]["tag"], "level": run[0], "seed": run[1],
                         "outcome": outcome(f.label, f.state, v1c[j]["truth"]), "reason": f.reason_code})
            b = e2[(run, i)]
            m = ALL_MOVES[int(np.random.default_rng([4710, i]).integers(len(ALL_MOVES)))]
            T2 = predict_after(v1c[i]["truth"], m)
            fac = [T2[k] if b.reason[k] == "ok" else UNKNOWN for k in range(54)]
            stt, why, _ = _decide(list(fac), CFG.max_unknown)
            b2 = SimpleNamespace(facelets=fac, reason=list(b.reason), label="KNOWN" if stt else "UNKNOWN", state=stt,
                                 reason_code=why)
            f2 = fuse(e1[(run, i)], b2, FCFG)
            rows.append({"set": "N2_hidden_turn", "tag": v1c[i]["tag"], "level": run[0], "seed": run[1],
                         "outcome": outcome(f2.label, f2.state, T2), "reason": f2.reason_code,
                         "verification": f2.verification.get("decision")})
    res["rows"] = rows
    res["ae_flips_view1"] = {f"{k[0]}/{k[1]}": v for k, v in flips_v1.items()}
    res["n_estimates"] = 3 * len(v1c) * len(RUNS)


# ------------------------------------------------------------------------------------------------ part R
def part_r(res):
    """Step-8 AE set + the real-pose handoff."""
    import mujoco
    import real_pose_eval as RPE
    _, _, fixed, design, model, _ = E9.S7.S4.load()
    fk = E9.S7.FK.RobotFK()
    m2 = X.extended_gains(model, E9.GAIN_LOW)
    rows = []
    for i, c in enumerate(E9.E8.step8_cases(fk, design, model, fixed)):
        if not c["ae_complete"]:
            continue
        for run in RUNS:
            imgs, es, diag = ae_view(NOISES[run], c["met"], c["exp"], {n: c["exposure"][n]["e"] for n in FIX4},
                                     c["cams"], design, c["R"], c["t"], model, SET_ID["step8"], i)
            rows.append(row("step8", c, run, est(imgs, es, c, m2, cfg=NOISES[run].ecfg), c["truth"], diag))
        print("R step8", c["tag"], flush=True)
    # ---- real pose: runtime inputs rebuilt exactly as real_pose_eval.run (robot joint state + phase only) ----
    rr = json.loads(REAL_RESULTS.read_text())
    m = mujoco.MjModel.from_binary_path(str(REAL_DIR / "model.mjb"))
    poses = np.load(REAL_DIR / "qpos.npy")
    lab = json.loads((REAL_DIR / "labels.json").read_text())
    import hashlib
    assert hashlib.sha256(poses.tobytes()).hexdigest() == rr["recording"]["qpos_sha256"]
    layout = RPE.qpos_layout(m)
    robot_states = [RPE.split_qpos(layout, q)[0] for q in poses]
    gfk = RPE.GripperFK(m)
    beliefs = RPE.track_beliefs([gfk.poses(js) for js in robot_states], list(lab["phase"]), *RPE.setup_prior(m))
    pipe = RPE.load_pipeline(m)
    assert pipe.cfg == CFG12
    if PIPELINE in ("step13", "step14", "step15b"):
        pipe = replace(pipe, cfg=CFG)
    assert pipe.cfg == CFG
    pipe0 = pipe
    rgb = np.load(HERE / "out" / "real_pose_tour28146_h1test_images.npz")["rgb"]
    kinds = rr["manifest"]["kinds"]
    ho = [h for h in rr["handoffs"] if "view1" in h][0]
    real = {"handoff": ho["handoff"], "rows": []}
    for run in RUNS:
        pipe = replace(pipe0, cfg=NOISES[run].ecfg)                  # step 14: resolved per declared pixel format
        ests = []
        for vi, v in enumerate(("view1", "view2")):
            rec = ho[v]
            idx, b = rec["index"], beliefs[rec["index"]]
            assert np.allclose(np.array(rec["belief"]["R"]), b.R, atol=1e-6)
            pre = f"h{ho['handoff']}_{v}:"
            met = {n: rgb[kinds.index(f"{pre}{n}:e1.0")] for n in FIX4}
            exp = {n: next((rgb[k] for k, s in enumerate(kinds) if s.startswith(pre + n + ":") and s != f"{pre}{n}:e1.0"),
                           None) for n in FIX4}
            imgs, es, diag = ae_view(NOISES[run], met, exp, rec["exposure"], pipe.cams, pipe.design, b.R, b.t,
                                     pipe.model, SET_ID["real_pose"], vi)
            e = RPE.runtime_estimate(RPE.RuntimeInputs(imgs, es, robot_states[idx], b), pipe)
            ests.append(e)
            c = {"tag": f"real_h{ho['handoff']}_{v}"}
            rows.append(row("real_" + v, c, run, e, rec["truth_facelets"], diag))
        f = RPE.runtime_fuse(ests[0], ests[1], pipe)
        rows.append({"set": "real_fused", "tag": f"real_h{ho['handoff']}", "level": run[0], "seed": run[1],
                     "outcome": outcome(f.label, f.state, ho["view2"]["truth_facelets"]), "reason": f.reason_code,
                     "verification": f.verification.get("decision"), "n_overlap": f.verification.get("n_overlap"),
                     "min_move_support": f.verification.get("min_move_support")})
        print("R real", run, [r["outcome"] for r in rows[-3:]], flush=True)
    res["rows"] = rows


# ------------------------------------------------------------------------------------------------ part X
def part_x(res):
    """Fixed-exposure sets, fault sets, layer-offset test."""
    groups, fixed, design, model = E9.S7.load_all()
    E9.S7.attach_b_labels(groups)
    m2 = X.extended_gains(model, E9.GAIN_LOW)
    rows, lrows = [], []
    for g in FIXED_SETS:
        for i, c in enumerate(groups[g][:1] if SMOKE else groups[g]):
            for run in RUNS:
                nz = NOISES[run]
                imgs = {n: nz.frame(c["imgs"][n], SET_ID[g], i, ci, 0) for ci, n in enumerate(FIX4)}
                would = {n[:13]: X.choose_exposure(imgs[n], c["cams"][n], design, c["R"], c["t"], model, 1.0, AE)[0]
                         for n in FIX4}
                e = est(imgs, {}, c, m2, cfg=nz.ecfg)
                extra = {"ae_would_reduce": sum(v < 1.0 for v in would.values())}
                lab = c.get("label_B")
                if g in LAYER_POS or g in LAYER_NEG:
                    ai, ac = E9.S7.aligned({**c, "imgs": imgs})
                    lo = layer_offsets(ai, ac, design, c["R"], c["t"], **E9.S7.LAYER7)
                    lr = {"set": g, "tag": c["tag"], "level": run[0], "seed": run[1],
                          "true_layer": lab["face"] if lab else None, "true_deg": lab["deg"] if lab else 0.0,
                          "flagged": lo["misaligned"],
                          "true_flagged": (lab["face"] in lo["misaligned"]) if lab else None,
                          "estimate_label": e.label}
                    lrows.append(lr)
                    extra["layer_flagged"] = lo["misaligned"]
                rows.append(row(g, c, run, e, c["truth"], None, extra))
            print("X", g, c["tag"], [r["outcome"] for r in rows[-len(RUNS):]].count("identified"), "identified of",
                  len(RUNS), flush=True)
    res["rows"] = rows
    res["layer_rows"] = lrows


# ------------------------------------------------------------------------------------------------ merge
def tally(rows) -> dict:
    n = len(rows)
    c = Counter(r["outcome"] for r in rows)
    k_id, k_unk, k_cw, k_nt = c["identified"], c["unknown"], c["confident_wrong"], c["known_no_truth"]
    out = {"n": n, "identified": k_id, "identified_ci95": cp(k_id, n) if n else None, "unknown": k_unk,
           "unknown_ci95": cp(k_unk, n) if n else None, "confident_wrong": k_cw,
           "confident_wrong_upper95_one_sided": upper_one_sided(k_cw, n) if n else None}
    if k_nt:
        out["known_no_truth"] = k_nt
    w = [r for r in rows if r.get("wrong") is not None]
    if w:
        fw, fr = sum(r["wrong"] for r in w), sum(r["read"] for r in w)
        out.update({"wrong_facelets": fw, "read_facelets": fr, "wrong_per_read_ci95": cp(fw, fr) if fr else None})
    out["reasons"] = dict(Counter(r["reason"] for r in rows if r["outcome"] != "identified"))
    faults = Counter(f for r in rows for f in (r.get("camera_faults") or {}).values())
    if faults:
        out["camera_faults"] = dict(faults)
    return out


def merge(res_all):
    rows = [r for p in ("A", "R", "X") for r in res_all.get(p, {}).get("rows", [])]
    sets = sorted({r["set"] for r in rows})
    summ = {}
    base = {(r["set"], r["tag"]): r["outcome"] for r in rows if r["level"] == "none"}
    for s in sets:
        for lv in ("none",) + LEVELS:
            rr = [r for r in rows if r["set"] == s and r["level"] == lv]
            if not rr:
                continue
            t = tally(rr)
            t["per_seed_identified"] = [sum(r["outcome"] == "identified" for r in rr if r["seed"] == k)
                                        for k in (SEEDS if lv != "none" else (0,))]
            t["per_seed_confident_wrong"] = [sum(r["outcome"] == "confident_wrong" for r in rr if r["seed"] == k)
                                             for k in (SEEDS if lv != "none" else (0,))]
            if lv != "none":
                t["paired_lost"] = sum(base.get((s, r["tag"])) == "identified" and r["outcome"] != "identified"
                                       for r in rr)
                t["paired_gained"] = sum(base.get((s, r["tag"])) != "identified" and r["outcome"] == "identified"
                                         for r in rr)
            ae = [v for r in rr for v in (r.get("ae") or {}).values()]
            if ae:
                t["ae_cases"] = dict(Counter(v["case"] for v in ae))
                red = [abs(v["e_n"] / v["e_r"] - 1) for v in ae if v["case"] == "reduce"]
                if red:
                    t["ae_rel_diff_reduce_median_max"] = [round(float(np.median(red)), 4), round(float(max(red)), 4)]
            if any("ae_would_reduce" in r for r in rr):
                t["ae_would_reduce_cameras"] = sum(r.get("ae_would_reduce", 0) for r in rr)
            if any("verification" in r for r in rr):
                t["verification"] = dict(Counter(str(r.get("verification")) for r in rr))
            summ[f"{s}/{lv}"] = t
    # grouped cells
    groups = {"AE_single_view (step9+step8)": ("step9", "step8"), "fused (step10)": ("step10_fused",),
              "fixed_exposure (tuned, 5A, 6F, 7F)": ("tuned_step2", "step5_A", "fresh_F", "step7_F"),
              "bumped_camera (5C, 6G)": ("step5_C", "fresh_G_bump"),
              "controls N1-N3": ("N1_mispaired", "N2_hidden_turn", "N3_view1_pose"),
              "real_pose (views + fused)": ("real_view1", "real_view2", "real_fused")}
    gsum = {}
    for gname, members in groups.items():
        for lv in ("none",) + LEVELS:
            rr = [r for r in rows if r["set"] in members and r["level"] == lv]
            if rr:
                gsum[f"{gname}/{lv}"] = tally(rr)
    # all confident-wrong rows anywhere
    cw = [r for r in rows if r["outcome"] == "confident_wrong"]
    lrows = res_all.get("X", {}).get("layer_rows", [])
    lay = {}
    for lv in ("none",) + LEVELS:
        lr = [r for r in lrows if r["level"] == lv]
        pos = [r for r in lr if r["true_layer"] is not None]
        neg = [r for r in lr if r["true_layer"] is None]
        if lr:
            lay[lv] = {"positives": len(pos), "true_layer_flagged": sum(bool(r["true_flagged"]) for r in pos),
                       "positives_known_and_not_flagged": [(r["tag"], r["seed"]) for r in pos
                                                           if r["estimate_label"] == "KNOWN" and not r["true_flagged"]],
                       "negatives": len(neg), "false_flags": sum(bool(r["flagged"]) for r in neg),
                       "per_tag_flagged": {t: sum(bool(r["true_flagged"]) for r in pos if r["tag"] == t)
                                           for t in sorted({r["tag"] for r in pos})}}
    safety = {lv: sum(r["outcome"] == "confident_wrong" for r in rows if r["level"] == lv) for lv in ("none",) + LEVELS}
    return {"status": "UNSCORED DEVELOPMENT CHECK (D47 step 12 item 1): sensor noise on existing renders; rule in "
                      "evaluate_noise.py docstring N0-N6; not held-out evidence",
            "levels": {k: v.__dict__ for k, v in SN.LEVELS.items()}, "seeds": SEEDS, "sets": summ, "groups": gsum,
            "layer": lay, "confident_wrong_rows": cw, "confident_wrong_by_level": safety,
            "safety_claim_S_N_holds": all(safety[lv] == 0 for lv in ("low", "nominal", "pessimistic")),
            "wall_s": {p: res_all.get(p, {}).get("wall_s") for p in ("A", "R", "X")},
            "rss_mb_max": {p: res_all.get(p, {}).get("rss_mb_max") for p in ("A", "R", "X")}}


def main() -> None:
    part = sys.argv[1]
    if part == "merge":
        res_all = {}
        for p in ("A", "R", "X"):
            files = sorted(HERE.glob(f"results_noise{SUFFIX}_{p}.json")) + sorted(HERE.glob(f"results_noise{SUFFIX}_{p}_*.json"))
            for f in files:                                           # shards (step 13): concatenate rows
                d = json.loads(f.read_text())
                if p not in res_all:
                    res_all[p] = {"rows": [], "layer_rows": [], "wall_s": 0.0, "rss_mb_max": 0.0, "files": []}
                res_all[p]["rows"] += d.get("rows", [])
                res_all[p]["layer_rows"] += d.get("layer_rows", [])
                res_all[p]["wall_s"] += d.get("wall_s", 0.0)
                res_all[p]["rss_mb_max"] = max(res_all[p]["rss_mb_max"], d.get("rss_mb_max", 0.0))
                res_all[p]["files"].append(f.name)
        out = merge(res_all)
        out["pipeline"] = PIPELINE
        (HERE / f"results_noise{SUFFIX}.json").write_text(json.dumps(out, indent=1, default=str))
        for k, t in out["groups"].items():
            print(f"{k:45s} n {t['n']:4d} id {t['identified']:4d} {t['identified_ci95']} unk {t['unknown']:4d} "
                  f"cw {t['confident_wrong']} (up {t['confident_wrong_upper95_one_sided']}) "
                  f"fw {t.get('wrong_facelets')}/{t.get('read_facelets')}", flush=True)
        print("layer", json.dumps(out["layer"]), flush=True)
        print("confident-wrong by level", out["confident_wrong_by_level"], "S-N holds", out["safety_claim_S_N_holds"])
        return
    t0 = time.perf_counter()
    res = {"part": part, "rule": "evaluate_noise.py docstring N0-N6", "runs": RUNS, "pipeline": PIPELINE,
           "cfg": CFG.__dict__, "pixel_formats": {f"{lv}/{k}": NOISES[(lv, k)].pixel_format for lv, k in RUNS},
           "resolved_cfa": {f"{lv}/{k}": NOISES[(lv, k)].ecfg.cfa for lv, k in RUNS}}
    {"A": part_a, "R": part_r, "X": part_x}[part](res)
    res["wall_s"] = round(time.perf_counter() - t0, 1)
    res["rss_mb_max"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    if SMOKE:
        print(json.dumps(res, default=str)[:3000])
        return
    shard = ("_" + SHARD.replace(",", "-")) if SHARD else ""
    (HERE / f"results_noise{SUFFIX}_{part}{shard}.json").write_text(json.dumps(res, indent=1, default=str))
    print("done", part, res["wall_s"], "s", flush=True)


if __name__ == "__main__":
    main()
