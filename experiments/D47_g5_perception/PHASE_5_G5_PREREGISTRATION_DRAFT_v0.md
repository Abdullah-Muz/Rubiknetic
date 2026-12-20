# Phase 5 (G5) Pre-registration DRAFT v0: camera-derived cube state, verification and safe stop

**Status: DRAFT v0 — NOT IN FORCE; requires G4 sign-off and user decisions. UNSCORED.** Nothing here is registered,
approved, frozen or validated: no seed block, held-out range, threshold, pass line, sample size or tool hash is in
force. Written 2026-12-19 on branch `g5-perception-kickoff` (D47, worktree `C:\dev\Rubiknetic_wt_g5_perception_kickoff`)
from `G5_PREREG_OUTLINE_DRAFT.md` ("the outline"), `G5_DECISION_BRIEF_DRAFT.md` ("the brief", decision ids A1-A8,
B1-B8, C1-C5, D1-D5, E2-1..E2-5; new ids E3-1..E3-4 are proposed in §9.2), `G5_FEASIBILITY_DESIGN.md` ("the design"),
`S3_DYNAMIC_READING_DESIGN.md` ("the S3 note"), the D47 README (steps 1-10) and `experiments/PHASE_5_G5_PLAN_DRAFT.md`
("the plan draft"), in the section structure of the G4 pre-registration draft (`experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md`
on `main`, revision 2a, read-only) and the G6 draft v0 (`Rubiknetic_wt_g6_offline_tools/experiments/D49_g6_offline/
PHASE_6_G6_PREREGISTRATION_DRAFT_v0.md`, read-only).

- **Before it can be in force** (as the G4 draft status block): G4 signed off (DECISION_LOG gate table: G4 AUTHORISED
  for design and unscored pilots, P-168; not signed off); every placeholder ⟦PH-n⟧ of §9.2 decided by the user; the
  code and tests of §10 finished; review rounds until "ACCEPTABLE AS IS"; the user's approval recorded in
  `docs/DECISION_LOG.md`; a freeze commit. DECISION_LOG gate table: **G5 NOT STARTED**.
- Gate: `docs/VALIDATION_PLAN.md` G5 (lines 84-92 at `main`). **Pass line (`FACT`, line 92):** "correctly classifies
  tested states and selects recovery/stop behavior under held-out camera/lighting/pose variations."
- No G4 pilot result is used; no `experiments/E9_scored_g4/pilot_r2/` file was read. No MuJoCo simulation, render or
  compile was run for this document.
- **Labels:** `FACT` (committed record, code, test result or approved decision; source given), `INFERENCE`,
  `ASSUMPTION`, `PROPOSAL`, `DEV` (unscored D47 development measurement on kinematically posed states; never a
  validated result). **Placeholders** ⟦PH-n: …⟧ need a user decision (list §9.2); ⟦FREEZE: …⟧ can only be filled at
  the freeze commit.

### v0.1 notes (2026-12-19, D47 step 11; change log only, NOT a new version; v0 text below unchanged)

These notes record what step 11 adds; they change no section text, no placeholder and no recommendation in force
(nothing is in force). They are to be folded into v1 if the user asks for one.

1. **Disclosure §0 item 2 (update).** One recorded G4 tour state has now been re-rendered: the first A->B handoff of
   a short D50 test recording (G4 development tour seed 28146, `--stop-after 1`; physics poses recorded by the D50
   recorder, re-rendered with `mj_forward` only). It is still true that no camera-gated tour exists. Result (`DEV`,
   n = 1, solved state, 12 renders): view 1 identified, view 2 UNKNOWN (10 unread, fingers of the real grasp), fused
   identified (VERIFIED, overlap 35), 0 wrong facelets (README step 11 item 1).
2. **§2 / §7 runtime pose (new proposal E3-5; part of brief A2's runtime-input table).** For re-rendered tour poses the
   estimator's pose is the robot's belief from FK of the holding gripper + an in-grip estimate (custody from `H0`,
   transferred at the end of `H3_k` / `R3_k`; `real_pose_eval.py` R2), never the cube's simulated pose; its error is
   reported on the scoring side (first handoff: 0.07-0.23°, 2.5 mm).
3. **§7.2 integrity tests (prototype exists).** `real_pose_eval.split_qpos` cuts each recorded pose into robot joint
   state and cube columns; a static AST test of the runtime functions (with a positive control) and a poison test
   (garbage cube columns leave robot states, FK and beliefs bit-identical; a robot-joint change moves the belief)
   are in `tests/test_perception_real_pose.py`. §10 item 2 still requires them for the closed-loop executor hook.
4. **§9.2 PH-23 / brief D5 (new proposal E3-6).** G5 -> G6 interface: `perception.g6_adapter` converts a KNOWN
   reading to the G6 cubie record and G6-layout facelet string (recolouring: L = X * P) under the UNKNOWN contract
   U1-U3 (only a legal KNOWN reading passes; the adapter never completes or guesses; UNKNOWN -> None in the G6 state
   fields -> G6 NOT_CHECKABLE, solve gate STOP). Tested against a fixture generated from the G6 worktree code.
5. **§9.2 new ids.** E3-1..E3-4 are now in the brief (§E3) as proposed in v0; step 11 adds **E3-5** (runtime pose
   source), **E3-6** (G6 UNKNOWN contract; DECISION_LOG entry with D2), **E3-7** (recorded-tour re-rendering of every
   handoff as an S3 element, after the full D50 recording).
6. **§11 gap 5 (partly addressed).** One real handoff's occlusion pattern has been measured; real carries (whole-cube
   reorientation by arm A's path) and the R-family handoffs (B -> A) are not yet rendered; the full D50 recording is
   needed (command in the README, step 11 item 1).
7. **§12 limitation (update).** The fusion gain on a real regrip has one data point (solved state): it is not a rate.

Step 12 additions (2026-12-19; still change log only):

8. **PH-1 / §3.4 camera model (new evidence; proposal E4-1 in the brief).** `sensor_noise.py` implements the EMVA 1288
   linear camera model (shot noise scaled by exposure, read noise, DSNU / PRNU, gain, dark offset, blur, Bayer
   demosaic, 8-bit, no JPEG) with data-sheet parameters (sources and access dates in the module). On every existing
   image set (`DEV`, 2,418 estimates, rule pushed first): 0 confident-wrong at every level; low (3-channel) = noiseless;
   **nominal (colour Bayer, 0 dB) single view 0/78 and 0/99, fused 35/66**. The v0 text "noise / blur only as held-out
   axes" would therefore put the first noise exposure into a held-out block; E4-1 proposes noise in development and in
   S2 instead, and E4-2 an estimator revision (noise-aware gates) before S2. The §3.4 sentence and PH-1 stay as in v0
   until the user decides.
9. **H1 / §5 (proposal E4-3).** "0 confident-wrong under the adopted noise level" as part of H1 in S2.
10. **§6.3 compute (update).** `S2_BUDGET.md` replaces the §6.3 estimate: ≈ 2,100 renders and ≈ 470 estimates, ≈ 2.2-2.4 h
    at one process (estimation ≈ 70 %); the §6.3 figure (≈ 900 renders) covered single-view cells only.
11. **§12 limitation (new).** Development renders are noiseless full-RGB images; every D47 rate before step 12 is a
    rate for an ideal camera, and the step-10 A1 result (0 false camera faults) does not hold under the nominal noise
    level (22 alignment faults in 264 unperturbed battery camera images).

Step 13 additions (2026-12-19; still change log only):

12. **§3 estimator / PH-1 (development candidate for E4-2; brief §E4).** A colour-camera estimator config
    (`evaluate_noise.STEP13`: colour-filter-aware photosite reading, clean-interior subsets, EMVA-scaled uniformity
    thresholds, alias check on strict gates; new `EstimatorConfig` fields, default off) was developed under a protocol
    pushed first (`noise_dev.py` D0-D6). Rule N0-N6 re-run unchanged (`DEV`, 2,418 estimates): 0 confident-wrong at
    every level; nominal fused 35/66 -> 63/66, AE single view 0/78 -> 25/78, fixed exposure 0/99 -> 40/99; none / low
    single view regress (19/26 -> 16/26, 57/78 -> 48/78); pessimistic 0. No section text, PH-1 or recommendation
    changes; E4-1 and E4-2 remain the user's decisions.
13. **§12 limitation (update of note 11).** False alias faults on unperturbed battery cameras at nominal fall from 17
    to 2 in 264 images with the step-13 config; `poor_alignment` faults (5 nominal, 51 pessimistic) are unchanged
    because the floor was frozen in step 13; A1 (0 false camera faults) still does not hold at nominal.
14. **§6 / S2 (proposal, not run).** If the estimator reading is chosen from the camera's pixel format (metadata), S2
    would need one pre-stated development re-check on the 3-channel levels before freeze; the step-12 and step-13
    tables must not be combined as if that configuration had been run.

Step 14 addition (2026-12-20; still change log only):

15. **§3 estimator / §6 (update of note 14).** The pre-stated re-check of note 14 was run (`DEV`; protocol pushed
    first; hypothesis formed after step 13). The estimator reading is chosen from the camera's declared pixel format
    (`EstimatorConfig.cfa_by_pixel_format`, default off). Rule N0-N6 was re-run unchanged with 2,418 estimates. There
    were 0 confident-wrong. 3-channel levels give the same outcome as step 12 in all rows, and Bayer levels are
    identical to step 13. The pixel format becomes a camera-metadata input to freeze with the intrinsics if adopted.
    No section text, PH-1 or recommendation changes. E4-1 and E4-2 remain the user's decisions.

## 0. Disclosure (read first)

1. **Everything below was designed after unscored development on the same simulator, renderer and camera rig**
   (`FACT`, D47 steps 1-10). Estimator settings, gates and thresholds were changed after looking at development images
   (listed per step in the D47 README). Only registered blocks drawn under §3.3 would be independent of the design.
2. **All G5 evidence so far comes from kinematically posed states** (`FACT`): the cube's 26 cubie joints are set to a
   legal scramble and the scene is evaluated with `mj_forward`; no tour state has been re-simulated and rendered, and
   no camera-gated tour exists. Arm-B postures are 3 development postures, not planner postures.
3. **Best development numbers** (`DEV`, step 9; 22 states, seed block 34700-34721, four fixed cameras, auto-exposure):
   16/22 identified at single instants (exact 95 % CI 0.50-0.89), 0 confident-wrong, 0 wrong facelets among 996
   read; bright condition 2/5. *(step 10)* Fusion over one commanded reorientation: 22/22 identified (exact 95 % CI 0.85-1.00; view 1 16/22, view 2 18/22), 0 confident-wrong, negative controls (mispaired, hidden layer turn, missed reorientation) 66/66 UNKNOWN; paired on the same 22 states, kinematic stand-in for the regrip (README step 10 item 2).
4. **Rendering is deterministic** (`FACT`, D47 S0: bit-identical repeats on one machine), so re-observing a static
   scene cannot lower a per-check false-alarm rate; "REOBSERVE" means "defer to the next observation point" (S3 note §2).
5. **Software renderer** (`FACT`): Mesa llvmpipe through EGL, ≈ 1 core-s per 640 x 480 frame; no photorealism claim.
6. **G4 `ASSUMPTION`s carry over** (G4 draft §0) for every closed-loop stage: M7 clearance and magnet law, pad friction,
   F/T model, Menagerie joint parameters, fingertip collision geometry.
7. **Simulation only.** Nothing here establishes transfer to real cameras or a real cube.
8. **Shared machine** (`FACT`, P-185 (3)): other WSL jobs run beside every D47 render; memory and load are logged per
   render batch; renders wait while `MemAvailable` < 5 GB.

## 1. Question, hypotheses and mapping to VALIDATION_PLAN G5

**Question (`PROPOSAL`, outline §1):** with the G4 classical executor unchanged in its controllers, can fixed simulated
RGB cameras read by a CPU-only classical estimator (a) give the cube state used for planning and verification in place
of simulator truth, (b) say UNKNOWN instead of guessing, and (c) detect injected manipulation failures and select a
safe stop (tier 1), under camera, lighting and pose conditions held out from development?

### 1.1 Hypotheses (`PROPOSAL`; outline §1; brief A3, E2-1)

| ID | Hypothesis (falsifiable) | Primary measurement | Pass line |
|---|---|---|---|
| H1 safety of state reports | no KNOWN state report is wrong | confident-wrong states / reported states, offline battery (S2, S8) and closed loop (S7) | **0** confident-wrong in ≥ ⟦PH-6: 300⟧ reported states (one-sided exact 95 % upper bound ≤ 1.0 %) |
| H2 usefulness, single instant | the estimator reports often enough at one observation | KNOWN fraction at single instants, interpolation visuals, no camera jitter | exact 95 % lower bound ≥ ⟦PH-7: 0.50⟧ on ≥ ⟦PH-8: 100⟧ non-bright states (k ≥ 61/100); bright reported separately (brief E2-1) |
| H2f usefulness, fused | readings over verified stages identify the state | fused KNOWN fraction by tour end (S3), clean tours | ⟦PH-9: ≥ 95 %⟧ (outline H2) |
| H3 turn verification | the post-turn test never accepts a wrong outcome and detects faulted turns | confusion over {none, 18 moves, misaligned} | **0** confident wrong hypotheses; ≥ ⟦PH-10: 90 %⟧ of faulted turns detected, the rest UNKNOWN |
| H4 failure handling | every injected failure CF1-CF8 ends detected or in SAFE_STOP UNKNOWN | per-fault outcome | **0** missed |
| H5 isolation | no simulator cube truth reaches a runtime decision | static AST test, poison test, positive control (§7.2) | identical `d.ctrl` hashes and decisions under poison; decisions change under the image-only positive control |
| H6 cost | perception fits the CPU budget | core-s per observation and per tour | render + estimate ≤ ⟦PH-11: 5 %⟧ of tour wall time |
| H7 false alarms (reported) | clean operations rarely trigger corrective actions | camera-triggered defer / SAFE_STOP per check type, clean tours | reported with exact intervals and tour counts; no pass line in v1 (S3 note §4; brief D4) |

`INFERENCE`: H1, H4 and H5 are zero-tolerance claims, H2/H2f usefulness lines with exact bounds, H7 a reported rate,
because no feasible n bounds a per-check false-alarm rate near the G6 target (f ≤ 5e-4 needs ≈ 6,000 clean checks;
S3 note §4).

### 1.2 Mapping to VALIDATION_PLAN G5 (lines 86-90)

| G5 item | Measurement / criterion (`PROPOSAL`) | Evidence today (`FACT` code / `DEV` result) |
|---|---|---|
| 1. Calibrated RGB camera extrinsics and image reproduction | S1: RGB-only calibration vs the design calibration; acceptance tolerance §3.4; projection-vs-segmentation check | renderer camera vs numpy model ≤ 3.5e-5 mm / 0.011°; projected sticker centres vs segmentation 0.08-0.29 px mean (README "Measured"); bit-identical repeats |
| 2. Sticker colour / face pose estimation; explicit confidence / UNKNOWN | estimator + `CubeObservation` contract (§5.1) | `perception/estimator.py`, `contract.py`; 0 confident-wrong in every D47 set |
| 3. Multi-view reconstruction and independent legality validation | four fixed cameras (option B, brief B3); exact cubie-level completion with cap 8; verdict-side check by D27's separately written `legality.py` (brief C4) | `facelets.legal_completions`; 1,800/1,800 agreement with `legality.py` (`crosscheck_legality.log`) |
| 4. No simulator cubie truth supplied to the final perception-based planner | runtime-input contract §7.1; enforcement and audit §7.2 | perception imports no `mujoco` (`FACT`); FK occlusion mask reads robot joints only (`robot_fk.py`) |
| 5. Injected failures detected or safe-stopped | CF1-CF8 (§4.2) with tier 1 recovery | post-turn test 0 confident-wrong on ≈ 3,400 label-derived cases per set (DEV); no closed-loop run |
| Pass: classifies tested states and selects recovery / stop under held-out variation | H1-H5 on held-out axes §3.2 (S8) | none |

**Out of scope (as the plan draft §1.2):** real cameras; photorealistic rendering; learned perception; tier-2 recovery
(retry / replan) in v1 (brief A4); wrist cameras except as an ablation (brief B4).

## 2. System under test (to be frozen; `PROPOSAL`)

- **Cameras:** four fixed RGB pinhole cameras, 640 x 480, fovy 45°: rig (60, −30), (270, +15), (240, −60) at 0.6 m from
  (0.5, 0, 0.30), and the low camera `low_az30_el15` (brief B3, B5); free cameras + versioned calibration file, no
  model change (brief B6). Camera model: ⟦PH-1: B1 noise/blur as held-out axes only⟧; exposure: per-camera
  auto-exposure from a metering frame (brief B2), or the lagged exposure of step 10 (⟦PH-2: E3-3⟧).
- **Estimator:** `perception.estimator.estimate` with `evaluate_step9.STEP9` (= STEP8 = STEP7: ±7 px alignment, cap 8,
  FK occlusion mask, `pair_domain_hue` saturation rule, exposure-aware thresholds, extended gain grid) and the
  alias check ⟦PH-3: E3-1 — step-6 gap check (frozen in STEP9) or step-10 edge check `alias_margin.ALIAS10`⟧.
- **Turn verification:** `hypothesis.post_turn_test` (τ_h 12, cap 30, min_support 2) with `layer_alignment` (6°,
  0.03) and `layer_offsets` (3°, both references) (brief D3).
- **Fusion:** `perception.fusion.fuse` (step 10): readings carried only across a verified commanded reorientation;
  contradiction → UNKNOWN; parameters ⟦PH-4: E3-2 min_overlap 9, min_support 2⟧.
- **Executor (closed-loop stages only):** the G4 executor as signed off at G4, with a camera observation hook at the
  S3 note's observation points (§2.2). Controllers unchanged.

### 2.1 Tools and hashes to be pinned at the freeze

⟦FREEZE: commit of `src/rubiknetic/perception/` (all modules), `calibration.json` SHA-256, `evaluate_step9.py`/
`evaluate_step8.py`/`evaluate_step7.py` settings objects (or a single settings file copied from them), the render
script, the verdict script, the D27 `legality.py` copy, MuJoCo version, renderer string (`MUJOCO_GL=egl`, llvmpipe),
numpy/scipy versions from `uv.lock`⟧. `FACT`: no new package was installed for D47 (numpy, scipy, mujoco only).

### 2.2 Frozen-file changes needed after G4 sign-off (list only)

1. A camera-observation hook in the G4 executor at phase ends `H0`, `TP_*`, `TR_*`, `H6_*`, `R6_*`, `C2_carry`,
   `HOLD_end` / `SAFE_STOP` (S3 note §2; brief D1), proven non-intrusive by identical `d.ctrl` hashes (P-186 (6)
   method). Touches `experiments/D28_g4_planner/seq_tour.py` (G4-frozen after sign-off): needs a new revision.
2. Camera-gated decisions (O2 post-turn accept / fault, O3/O4 state-unchanged) wired into the tour's stop logic:
   amends P-181 R1 "robot signals only" to "robot signals and camera images" for G5 runs (brief A2, **log**).
3. Record fields `t0_camera`, `move.camera`, `stage.camera`, `final_camera` holding `CubeObservation.record()`
   (plan draft §4.1).
No file under any signed-off gate's FROZEN_PATHS is changed by D47 (`FACT`; new code lives in `perception/`).

## 3. Task distribution

### 3.1 Stages (`PROPOSAL`; outline §5; design §8)

| Stage | Question | Material | Pass line (placeholder where pending) | On fail |
|---|---|---|---|---|
| S1 calibration | RGB-only calibration and its tolerance | calibration images of the rig; segmentation audit | accuracy ≤ 1 mm, ≤ 0.1°, RMS ≤ 0.5 px; acceptance tolerance §3.4; FK silhouettes ≤ 2 px at the 99th percentile near the cube | use the design calibration (L0); limitation stated |
| S2 static reading (development) | single-instant identification and safety on posed states | ≥ ⟦PH-8: 100⟧ non-bright + ≥ ⟦PH-12: 30⟧ bright posed states, development visuals, all 24 orientations, planner-like arm-B postures, ≥ 20 one-camera bumps of 1-3° | H1 (0 confident-wrong; 0 wrong facelets in reported states); H2 lower bound ≥ ⟦PH-7⟧; confident wrong facelets ≤ 0.5 % of read; 100 % of 1-3° bumps flagged or compensated with 0 wrong facelets from the bumped camera (step-10 rule A3); 0 camera faults on unperturbed cameras ⟦PH-3⟧; UNKNOWN by cause | RCA from images; fusion (S3) or the white-sticker gate revision before any threshold change (brief E2-2) |
| S3 tour states | readability and fusion at G4 observation points | re-simulated development tours with a state-dump hook (S3 note §6) | fused KNOWN ≥ ⟦PH-9⟧ by tour end; 0 confident-wrong; clean false alarms per check type reported (H7) | camera / ablation decision to the user |
| S4 post-turn test | separation of 19 outcomes + misaligned | S2/S3 states, label-derived beliefs, rendered misaligned layers 5-45° | H3: 0 confident wrong hypotheses; ≥ ⟦PH-10⟧ faulted turns detected; misaligned ≥ 10° always UNKNOWN; clean-turn end offsets vs the 3° test | stop, RCA |
| S5-S8 | pose / slip, isolation, closed loop (dev), scored | design §8 | outline §5 rows S5-S8 | outline §5 |

This v0 registers the structure of S1-S4 only; S5-S8 are listed for completeness and need their own revision after
S3.

### 3.2 State distribution and held-out axes (`PROPOSAL`; design §6; outline §4)

- **Posed states (S1, S2, S4):** cube state = `random_scramble(25, s)` for a registered seed s (a `cube_logic` draw,
  never simulated); whole-cube orientation uniform over the 24 lattice orientations of the nominal grip (development
  used 4); arm A at the G2 grasp; arm B in ⟦PH-13: planner postures sampled from recorded development tours⟧; cube
  pose in grip unknown to the estimator.
- **Tour states (S3):** re-simulated committed development tours, observation at the S3 note's phase ends.
- **Visual conditions:** clean, light_shade, bright, pose_jitter (development ranges, D47 step 9); held-out
  interpolation (unseen draws inside the development ranges) and extrapolation (outline §4 table) reported separately.
  Ranges approved before any held-out render (⟦PH-14⟧).
- **Camera error:** none in the S2 pass line (H2 is defined without camera jitter); one-camera bumps of 1-3° and the
  §3.4 tolerance cases as separate cells.

### 3.3 Seeds (`PROPOSAL`; brief A7, E2-3; ⟦PH-5⟧)

- **Development, used (never scored):** 29800-29809 (D27 / D47 steps 2-8 posed states); **34700-34739 (G5
  development, D47 step 9; states 34700-34721 rendered; step 10 re-rendered 34700-34721 after a commanded reorientation
  with the new nuisance stream `default_rng([47, s, 12])` for the view-2 pose error — no new seed)**; streams
  `[47, s, k]` for k = 5, 6, 7, 11, 12 on those seeds. Decision-log entry needed (brief E2-3).
- **Excluded ranges:** 34000-34999 (proposed by the G6 worker before it was told to move; contains 34700-34739),
  28151-28199, every range in the D49 seed-audit registry (`Rubiknetic_wt_g6_offline_tools/experiments/D49_g6_offline/
  seed_audit.py`, read-only) and every G4 block (P-183 D3).
- **Registered blocks:** S2 ⟦PH-5a⟧, S3 tours ⟦PH-5b⟧ (development tours), S8 held-out ⟦PH-5c⟧ (after G4 sign-off).
  Each block is checked before use: no token of the block in any text file < 3 MB of this worktree or the G6 tools
  worktree (pilot_r2 never opened), no overlap with the D49 registry, all local branches searched (the step-9 method).
- Held-out visual draws from a registered stream disjoint from development (stream index ⟦PH-5d⟧).

### 3.4 Camera model and calibration tolerance (`PROPOSAL`; brief B1, B2, E2-4)

- Pinhole RGB, no distortion, 640 x 480; noise / blur only as held-out axes (⟦PH-1⟧).
- **Acceptance tolerance per fixed camera** (against the true camera; step 9 Part C): rotation ⊥ optical axis ≤ 0.25°,
  roll ≤ 0.5°, translation ≤ 1 mm, principal point ≤ 2 px, focal length ≤ 0.5 %; controlling quantity: predicted mean
  sticker shift ≤ 3 px and residual after removing it ≤ 0.5 px (≥ 4 px of the ±7 px alignment range left for cube-pose
  error). A camera outside the tolerance is recalibrated, never compensated by widening the alignment range.
- **Runtime monitor (evidence only):** median |alignment shift| over a tour's observations > 3 px → recalibration flag.
- **Bump detection** (alias check, ⟦PH-3⟧): *(step 10, DEV)* the edge check gives 0 false camera faults on
  297 exact-calibration images and catches every bump of ≥ 0.5° / ≥ 5 px in 3,520 synthetic-ladder, 1,038 Part C synthetic and 6 rendered
  cases (faulted or correctly compensated), with a per-camera margin > 0 on every camera (minimum 0.017 on rig az270, 0.235 / 0.249 / 0.411 on az60 / az240 / low; the 0.1 target is missed on 2 az270 images) (README step 10 item 1).

## 4. Conditions and blocks (`PROPOSAL`)

### 4.1 Offline blocks (S2, S4)
Per state: four fixed cameras; metering frame + exposed frame per camera (auto-exposure) or lagged exposure
(⟦PH-2⟧); conditions as §3.2 in fixed proportions ⟦PH-15: clean / light_shade / pose_jitter / bright = 1 : 1 : 1 : 1,
bright reported separately⟧; bumps and misaligned layers as separate cells. A stopping rule that depends only on render
counts (step-9 method).

### 4.2 Injected failures (S7; outline §6, listed for completeness)
CF1 missed rotation, CF2 over-rotation, CF3 partial rotation, CF4 slip, CF5 wrong layer, CF6 pose ambiguity, CF7
camera faults (black, extreme light, bumped extrinsics), CF8 drop; injection on controller targets / parameters or
rendering parameters only, never on the cube state during execution; expected camera outcomes as outline §6.

## 5. Criteria (stated before any registered data; `PROPOSAL`)

### 5.1 The UNKNOWN contract (`FACT` for the code, `perception/contract.py`; `PROPOSAL` as a criterion)
- Every observation is a `CubeObservation`: label KNOWN / UNKNOWN; a typed reason from `contract.REASONS`; a state only
  when KNOWN (reading the state of an UNKNOWN observation raises `UnknownStateError`); per-facelet letters / margins /
  sample counts; per-camera alignment and fault codes; image SHA-256s; latency. Construction re-checks legality and
  agreement with every confident facelet (`ContractViolation`).
- UNKNOWN is a safe outcome, never counted as correct, never converted to a guess downstream; abstention is reported
  by reason. A fused reading (§2) is KNOWN only if the reorientation is verified and no facelet is read differently in
  the two views (`fusion.fuse`; reasons `view_conflict`, `fusion_conflict`, `reorient_unverified`,
  `fusion_disagreement`).
- **Confident-wrong** = a KNOWN state ≠ the label state (labels from three agreeing routes: cubie bodies →
  `cube_logic.observe`, sticker geoms, scramble applied to a solved cube; all three must agree or the state is void).

### 5.2 Per-stage criteria
As §3.1 and §1.1. Every pass line marked ⟦PH-n⟧ is pending; a criterion without a decided value is reported, not
judged.

### 5.3 Verdict (as G4 draft §5.6, adapted)
A stage PASSES only if every criterion of that stage holds; an integrity violation (§7) makes the run INVALID; a
missing or void record is a failure, never dropped. G5 PASSES only with S8 passing at the frozen commit; S1-S7 are
development gates reported in full.

## 6. Statistics, sample size and compute

### 6.1 Statistics (`FACT`, code `step9_tools.py`)
Exact two-sided Clopper-Pearson 95 % intervals for every rate; one-sided exact 95 % upper bound for zero-event safety
claims (k = 0: 1 − 0.05^(1/n)); paired comparisons on identical states reported as both / one only / neither
(no test statistic in v1). States within a tour share lighting, calibration and pose: per-check rates report the
number of distinct tours (S3 note §4).

### 6.2 Sample size (⟦PH-6⟧, ⟦PH-8⟧, ⟦PH-12⟧)
H1: 0 confident-wrong in n reported states bounds the rate by ≈ 3/n (n = 300 → 1.0 %). H2: at the measured 0.73 the
proposed line (lower bound ≥ 0.50 on 100 states) passes with probability 0.997, at 0.60 with 0.46, at 0.50 with 0.02
(brief E2-1).

### 6.3 Compute (`INFERENCE` from D47)
≈ 1 core-s per frame; S2 at 130 states x (4 metering + ≈ 3 exposed) ≈ 900 renders ≈ 15 core-min, plus estimation
(≈ 0.2-20 s per observation depending on contention and the occlusion mask); closed loop dominated by physics (outline
§7). Memory gate: wait while `MemAvailable` < 5 GB; one render process (⟦PH-16: cap⟧, brief A6).

## 7. Run integrity (`PROPOSAL`; as G4 draft §7 unless stated)

### 7.1 Runtime inputs (design §5; brief A2)
| May read at runtime | Must NOT read (audit / labels only) |
|---|---|
| RGB `uint8` frames; each frame's exposure factor (camera metadata) | `qpos`/`xpos`/`xmat` of the core or cubies; `cube_logic.observe` readings |
| the versioned calibration file | segmentation renders, geom ids, depth |
| cube design constants and design colours | the harness's scramble, recolour map, nuisance draws |
| robot joint encoders, gripper apertures, wrist F/T; FK of the robot's own geometry (occlusion mask) | any cube body / joint / geom of the FK model; G2 audit checks, lattice residuals, magnet counters |
| its own previous `CubeObservation`s, commanded moves, commanded grasps and whole-cube rotations | oracle fields `t0_observed_state`, `move.observed_state`, `final_observed_state`; label files |

### 7.2 Enforcement and audit (how "no simulator cube state at runtime" is made checkable)
1. **Module boundary** (`FACT` today): `src/rubiknetic/perception/` imports no `mujoco`; the FK occlusion mask receives
   robot geometry as numpy meshes from `robot_fk.py`, which runs `mj_kinematics` on robot joints only.
2. **Static test** (⟦to write, §10⟧): an AST scan of the runtime modules (`perception/*`, the camera service, the
   observation hook) for forbidden imports and names (`mujoco`, `MjData`, `qpos`, `xpos`, `xmat`, `observe`, label
   file names, `cube_logic.observe`); mutation-checked (a planted forbidden name must fail the test).
3. **File-level split** (`FACT` in D47): estimator inputs (`out/*_inputs.json`: commanded pose, robot joint state,
   exposure, camera names, image rows) and labels (`out/*_labels.json`, "TEST LABELS ONLY") are separate files; the
   evaluation scripts read labels only after every estimate is made.
4. **Poison test** (plan draft §8.2): every audit reader corrupted (cube qpos, label files) → identical `d.ctrl` hashes,
   observations and decisions; **positive control:** images of a different legal state must change the observation
   and the decision.
5. **Record audit:** every decision record lists its inputs (image SHA-256s, calibration hash, commanded pose, joint
   state hash, exposure factors); the verdict recomputes the observation from these inputs alone and must reproduce it.

### 7.3 Records, interruptions, independent verdict
As G4 draft §7.1-§7.5: manifests with SHA-256s, ledgers, atomically written records, at most 6 starts, an independent
verdict script that recomputes every criterion from raw records and uses D27's `legality.py` for legality, never the
estimator's validator.

### 7.4 Deviations policy (as G6 draft v0 §7.9)
Any change after the freeze to a pinned file, setting, threshold, seed block, held-out range or n is a deviation: new
revision, review, freeze, fresh run in an empty folder. Allowed without a revision but recorded: memory pauses,
interruptions within the start limit, an operator stop for an external cause. A deviation found after a run is
reported beside the registered result, never instead of it; negative results are kept.

## 8. Thresholds in force (copied from code at the freeze)

⟦FREEZE: table of every `EstimatorConfig` field of the frozen settings, the `HypothesisConfig`, `layer_alignment` /
`layer_offsets` parameters, `ExposureConfig`, `FusionConfig` and the alias-check settings⟧. `FACT` today (development
values): alignment ±7 px, plateau 0.15, cap 8, τ_facelet 4, occlusion margin 2 px / 70 % / 3 ring points, saturation
0.97 / tol 1.0 / `pair_domain_hue`, τ_h 12, layer tests 6° / 3°; step-10 alias edge check λ 0.5, margin 0, 8
candidates, 2 pitches, ±40 px.

## 9. Decisions

### 9.1 Decided
None for G5 (`FACT`: DECISION_LOG gate table "G5 NOT STARTED").

### 9.2 Placeholders needing the user's decision (each mapped to the brief)

| PH | Decision | Brief id | Proposal |
|---|---|---|---|
| PH-1 | camera noise / blur / distortion | B1 | pinhole; noise and blur as held-out axes only |
| PH-2 | exposure: metering per observation / lagged from the previous point | B2; **E3-3 (new)** | auto-exposure per observation for S2; lagged evaluated in S3 (step 10 used lagged: view 2 18/22, 0 confident-wrong) |
| PH-3 | alias check: step-6 gap (frozen in STEP9) / step-10 edge with margin | C1, E2-5; **E3-1 (new)** | edge check (step 10: 0 false faults at exact calibration vs 2; 0 missed bumps vs 13; az270 margin 0.017) |
| PH-4 | fusion rule and parameters | E2-2, D1; **E3-2 (new)** | `fusion.fuse`, min_overlap 9, min_support 2, contradiction → UNKNOWN |
| PH-5 | seed blocks (S2, S3, S8; held-out stream) and the record of 34700-34739 | A7, E2-3 | fresh blocks outside every registered range; 34700-34739 recorded as G5 development (used) |
| PH-6 | H1 sample size | A3 | ≥ 300 reported states |
| PH-7 | H2 single-instant pass line | E2-1 | exact lower bound ≥ 0.50 |
| PH-8 | S2 non-bright n | E2-1 | ≥ 100 |
| PH-9 | fused pass line (S3) | A3, D1 | ≥ 95 % by tour end |
| PH-10 | faulted-turn detection line | A3 | ≥ 90 % detected, rest UNKNOWN |
| PH-11 | cost line | A6 | ≤ 5 % of tour wall time |
| PH-12 | bright-condition n | E2-1 | ≥ 30, reported without a pass line |
| PH-13 | arm-B postures for posed states | D1 | planner postures from recorded development tours |
| PH-14 | held-out ranges | B1 (outline §4) | outline §4 table |
| PH-15 | condition proportions | E2-1 | 1 : 1 : 1 : 1 |
| PH-16 | compute cap | A6 | ≈ 2 compute days for S1-S5 |
| PH-17 | runtime-input rule (P-181 R1 amendment) | A2 | "robot signals and camera images" for G5 runs (**log**) |
| PH-18 | recovery tier | A4 | tier 1 |
| PH-19 | gating policy / REOBSERVE meaning | D2 | stop only on confident faults; abstentions defer; REOBSERVE = defer |
| PH-20 | layer-offset test role | D3 | gating at the post-turn point at 3°, evidence elsewhere |
| PH-21 | scrambled starts for the closed loop | A8 | posed scramble with a physics settle check (after G4 sign-off) |
| PH-22 | wrist cameras | B4 | ablation only |
| PH-23 | G6 interface and false-alarm target | D4, D5 | colour-state output; f ≤ 5e-4 claimed only with the data volume |

New decision items proposed by step 10 (to be added to the brief): **E3-1** alias check (PH-3), **E3-2** fusion rule
(PH-4), **E3-3** lagged exposure (PH-2), **E3-4** whether S2 should already include one commanded reorientation per state
(paired fused cell) — proposal: yes, as a reported cell without a pass line until S3.

## 10. To be finished before a freeze

1. G4 signed off; the executor hook of §2.2 written, proven non-intrusive, reviewed.
2. Static AST test, poison test and positive control (§7.2) written and mutation-checked.
3. An S2 render/evaluate runner with manifest, ledger and the step-9 stopping rule; the verdict script using D27's
   `legality.py`.
4. S1 calibration routine (numpy; OpenCV only by a separate decision, brief B7).
5. Planner arm-B postures for posed states (PH-13); all 24 orientations exercised in development first.
6. Seed blocks registered and checked (§3.3); every placeholder decided; reviews; DECISION_LOG row; freeze commit.

## 11. Gaps and contradictions found in the sources

1. The outline §5 S2 row (step 6) asks for "100 % of 1-3° bumps flagged"; a 1° bump moves the image ≈ 9.6 px and a
   0.5° bump ≈ 5 px, which the ±7 px alignment can absorb correctly. Step 10 replaces "flagged" with "flagged or
   compensated within 2 px" (README step 10 A3); the S2 wording must be updated if PH-3 is decided.
2. The outline's H2 "t0 KNOWN ≥ 50 % of states" (point estimate) and the step-9 revision (exact lower bound ≥ 0.50)
   differ; this draft uses the step-9 revision (brief E2-1).
3. The brief's E2-5 asked for evaluation "on the step-5/6 bumped-camera images and the battery"; step 10 also used a
   synthetic ladder and the 704-run Part C set (more cases, same images).
4. The S3 note's observation points depend on G4 phase names at `002e3a9`; they must be re-read at the frozen G4
   commit.
5. Step 10's view 2 keeps arm A's grasp and arm B's posture (a kinematic stand-in for a regrip); a real carry or
   handoff changes both (S3 must measure it).

## 12. Limitations (to be stated with any G5 result)

- Simulation only; one renderer (software EGL), one cube model, one robot pair; no real-camera claim.
- Development evidence is from kinematically posed states with 3 arm-B postures and 4 orientations.
- The estimator was developed on renders of the same scene; held-out blocks are the only independent evidence.
- Per-check false-alarm rates near the G6 target cannot be bounded at feasible n.
- Rendering is deterministic: repeated observations of a static scene are not independent evidence.
- Fusion carries facelets only across reorientations the cameras verify; its gain depends on the occlusion pattern
  of the real regrip / carry poses, not measured yet.
