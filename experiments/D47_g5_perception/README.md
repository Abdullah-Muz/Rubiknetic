# D47: G5 perception groundwork (UNSCORED; development material only; 2026-12-18)

**Status.** G5 is NOT STARTED (DECISION_LOG gate table). This folder is unscored preparation, like D21 and D27. No gate
is affected, no frozen file is changed, no physics step is taken, no package is installed, and no new seed range is
used. Branch `g5-perception-kickoff` (from `main` `b585661`). Nothing here feeds a controller.

| File | Content |
|---|---|
| `G5_FEASIBILITY_DESIGN.md` | Backlog item 1: concrete G5 plan (cameras, observation schedule, estimator, UNKNOWN / safe stop, held-out axes, isolation, compute, staged validation, literature, failure tests, decisions needed) |
| `render_probe.py` | Item 2: kinematic render probe (60 images, 6 candidate cameras, 10 states) + label routes + projection check + timing |
| `evaluate.py` | Item 3: runs the numpy estimator (`src/rubiknetic/perception/`) on the probe images; scores against labels afterwards |
| `calibration.json` | Estimator input: fixed-camera models (L0 design calibration), cube design constants, colour scheme |
| `out/inputs.json` | Estimator input: assumed cube pose per state (commanded orientation, no pose error), wrist cameras from arm FK |
| `out/labels.json` | **Test labels only** (simulator truth via three agreeing routes) |
| `out/timing.json` | Render time per image, memory, renderer camera check, projection-vs-segmentation check, image hash |
| `results.json`, `results_variants.json`, `evaluate.log` | Development results (default estimator; pose-refinement variants) |
| `view_faces.py`, `view_faces.json` | Which camera's sample gate accepts which world-facing face (estimator inputs only) |
| `crosscheck_legality.py`, `.log` | The new facelet validator vs D27's separately written `legality.py`: 300 reachable scrambles + 5 illegal variants each (1,800 cases), **0 disagreements** (logic-only scramble draws, no simulation) |
| `evaluate_step4.py`, `.log`, `results_step4.json` | Step 4 (2026-12-19): step-3 vs step-4 estimator and the post-turn hypothesis battery on the existing images |
| `render_step5.py`, `step5_manifest.json` | Step 5: 66 fresh renders (settings frozen first), per-image SHA-256 |
| `evaluate_step5.py`, `.log`, `results_step5.json` | Step 5: frozen check on fresh nuisance, misaligned layers, bumped camera |
| `G5_PREREG_OUTLINE_DRAFT.md` | Pre-registration OUTLINE (DRAFT, not in force) |
| `robot_fk.py` | Step 6: robot self-model occluders (rendered robot geoms as world meshes) from the robot joint state by `mj_kinematics`; reads no cube state |
| `evaluate_step6.py`, `evaluate_step6_E.log`, `evaluate_step6_F.log`, `results_step6.json` | Step 6: the three additions alone and combined vs step 4, on all existing images (E) and on the fresh step-6 renders (F) |
| `render_step6.py`, `step6_manifest.json` | Step 6: 36 fresh renders (settings frozen and pushed first in `671d6ca`), per-image SHA-256 |
| `evaluate_step7.py`, `render_step7.py`, `step7_manifest.json`, `results_step7.json`, `S3_DYNAMIC_READING_DESIGN.md` | Step 7 (see below) |
| `evaluate_step8.py`, `evaluate_step8_D.log`, `evaluate_step8_D0_no_exposure_thresholds.log`, `evaluate_step8_E.log`, `results_step8.json` | Step 8: auto-exposure emulation, development (D) and evaluation (E) |
| `render_step8.py`, `render_step8.log`, `step8_manifest.json` | Step 8: 30 fresh renders (settings frozen and pushed first in `171f2dd`), per-image SHA-256 |
| `layer_offset_calibration.py`, `.log`, `results_layer_offset.json` | Step 8: clean-turn end offsets from G2 scored and D10 records vs the 3° layer-offset threshold |
| `G5_DECISION_BRIEF_DRAFT.md` | Step 8: consolidated, deduplicated G5 decision list (DRAFT) |
| `render_step9.py`, `render_step9.log`, `step9_manifest.json`, `evaluate_step9.py`, `evaluate_step9_*.log`, `step9_tools.py`, `results_step9.json` | Step 9: development battery (155 renders, 22 states), failure analysis, calibration robustness |
| `real_pose_eval.py`, `results_real_pose_tour28146_h1test.json`, `results_real_pose_tour28146_h1test_dry.json` | Step 11 item 1: real-pose evaluation harness (recorded G4 tour poses, rule R1-R6) and its plumbing run on the first handoff of the short D50 test recording (12 renders) |
| `src/rubiknetic/perception/g6_adapter.py`, `tests/fixtures/g5_g6_interface_fixtures.json` | Step 11 item 2: G5 -> G6 interface adapter and its fixture (generated from the G6 worktree code) |
| `sensor_noise.py`, `evaluate_noise.py`, `evaluate_noise_*.log`, `results_noise*.json`, `noise_rca.py`, `noise_rca.log`, `tests/test_perception_noise.py` | Step 12 item 1: EMVA 1288 camera sensor model (simulator side), evaluation rule N0-N6 and harness, results on every existing image set, post-hoc RCA |
| `S2_BUDGET.md` | Step 12 item 2: S2 machine-time and render budget at one process |
| `noise_dev.py`, `noise_dev_factors_step12.log`, `results_noise_dev_factors_step12.json`, `results_noise_dev_level_*.json` | Step 13 items 1-3: development protocol D0-D6 (pushed before any gate change), factor breakdown, tuning record of candidates c1-c8 (tuning set only) |
| `evaluate_noise13.log`, `results_noise13.json`, `results_noise13_{A,R,X}*.json`, `tests/test_perception_step13.py` | Step 13 item 4: final check (rule N0-N6 unchanged, `D47_PIPELINE=step13`) and the tests of the new estimator options |
| `evaluate_noise14.log`, `results_noise14.json`, `results_noise14_{A,R,X}_*.json`, `tests/test_perception_step14.py` | Step 14: protocol P0-P4 (in `evaluate_noise.py`, pushed first), reading selected from the declared pixel format, re-check (rule N0-N6 unchanged, `D47_PIPELINE=step14`) |
| `png/` | 9 example renders + 3 step-5 samples + 3 step-6 samples + step-7/step-8 samples + 2 step-11 real-pose samples |
| `out/images.npz` | RGB input arrays (4.4 MB; not committed, `.gitignore`; regenerate with `render_probe.py`) |

Package (new, outside every frozen path): `src/rubiknetic/perception/` (`facelets`, `camera`, `cube_model`, `colour`,
`estimator`); tests `tests/test_perception.py` (54 tests, pure numpy + `cube_logic`, about 10 s); with
`tests/test_perception_g5.py` (21) and `tests/test_perception_step6.py` (12): 87 tests; with
`tests/test_perception_step7.py` (23) and `tests/test_perception_step8.py` (9): 119 tests (2026-12-19). With `tests/test_perception_step9.py` (5): 124 tests. With `tests/test_perception_step10.py` (14): 138. Step 11:
`tests/test_perception_real_pose.py` (12) and `tests/test_perception_g6_adapter.py` (8; module `g6_adapter`): 158
tests. Step 12: `tests/test_perception_noise.py` (9): 167 tests. Step 13: `tests/test_perception_step13.py` (13): 180 tests. Step 14: `tests/test_perception_step14.py` (7): 187 tests (2026-12-20). Step 15a: `tests/test_perception_step15a.py` (23): **210 tests, all pass** (2026-12-20).

## Probe design (`render_probe.py`)

- Scene: the frozen G2 two-arm scene (`two_arm.build(1.0, 0.30, 0.8)`), stickers and environment on, posed as
  `docs/paper/figs/render_scene.py` does: arm A at the stored grasp IK of `E8_scored_g2/results/G2-2/U_s30100.json`
  with the gripper at the calibrated width; arm B either at its stored grasp IK with the gripper open ("B_grasp_open",
  just before a turn grasp) or at the model's `qpos0` ("B_away", a stand-in, not a planned posture); stand lowered.
- Cube: the 26 cubie joints are set **kinematically** to a reachable scramble (`random_scramble(20, s)`,
  s = 29800-29809: D27's already-used pilot seeds, reused as development material). Ball joints sit at the core
  centre, so the cubie rotation alone places every piece: this is a physically scrambled pose of the model's pieces
  (unlike D27's sticker re-colouring), but it is only posed, never simulated. Whole-cube orientation: one of 4 lattice
  rotations of the nominal grip orientation (what a reorient would produce). Arm A's grip contacts are not checked
  for the rotated cube (it is symmetric; a posed illustration).
- Nuisance (visual fields only, `np.random.default_rng([47, s])`): `pose_jitter` (cube centre ±1.5 mm, 0.5-2°
  rotation, unknown to the estimator), `light_shade` (each light 0.6-1.4x, ±8 % tint, 5-20° direction change,
  headlight 0.6-1.4x, sticker colour 4 % relative s.d.), `all_plus_cam_jitter` (both, plus every rendering camera
  displaced ±3 mm and rotated 0.5° relative to its calibration).
- Cameras (640 x 480, model fovy 45°): D21/D27 rig (60, −30), (270, +15), (240, −60) at 0.6 m from (0.5, 0, 0.30);
  a candidate fourth fixed camera `low_az30_el15` (0.145 m above the table, toward arm A's side and the bottom face);
  wrist cameras `wristA`, `wristB` rigidly mounted on each gripper base (mount defined once at the grasp pose: 9 cm
  above and 7 cm to the side of the gripper base, aimed at the cube; extrinsics per state from arm FK).
- Labels (`FACT`, all 10 states): (a) cubie body poses → `cube_logic.observe` → facelets, (b) sticker geom poses →
  slot colours, (c) the scramble applied to a solved `cube_logic` cube: **all three equal in 10/10 states**.

## Measured (`FACT`, this machine, WSL Ubuntu-24.04, MuJoCo 4.0.1, `MUJOCO_GL=egl`, Mesa software renderer)

| Quantity | Value |
|---|---|
| Render time per 640 x 480 RGB image, `LP_NUM_THREADS=1` (one core) | median **1.01 s**, p90 1.22 s, max 1.38 s, first 1.21 s (n = 60) |
| Same, default llvmpipe threading (first run; process at ~365 % CPU) | median 0.38 s, p90 0.57 s, max 0.71 s |
| Per camera median (single-thread) | 0.81-1.13 s (rig 1.09 / 0.81 / 1.13, low 0.93, wristA 1.04, wristB 0.90) |
| Scene build | 5.0-5.6 s |
| Peak RSS | 174 MB at start → 515 MB after build → 673 MB after one RGB renderer → 966 MB at end (60 images held + a segmentation renderer); `/usr/bin/time` max RSS 980 MB |
| Whole probe wall time | 67 s single-thread (33 s threaded) |
| Renderer camera vs the numpy camera model (centre of the two eyes) | ≤ 3.5e-5 mm, ≤ 0.011° |
| Projected sticker centres vs segmentation centroids (state 0, robots hidden, cos ≥ 0.5, ≥ 60 px; 9 per camera) | mean 0.08-0.29 px, max 0.45 px |
| Determinism | two separate processes, same settings: **identical** RGB arrays (sha256 `55ecc997…`) |

Repeat render: the probe was run a second time in a new process with identical settings; the 60-image RGB array hash
(`images_sha256` in `out/timing.json`) was identical. Same machine, same driver only; identity across GL drivers or
machines is not claimed. The committed `out/timing.json` is from the repeat run (median 1.08 s per image; the table's
1.01 s is the first single-thread run).

`INFERENCE`: on this CPU the renderer is software (Mesa llvmpipe through EGL), so render cost is CPU cost: about 1
core-second per 640 x 480 image. Three fixed cameras at every observation point of a G4 tour (§5 of the design:
about 30-35 points) cost about 100 core-seconds per tour, under 2 % of a 2.2-2.9 h tour.

## Estimator prototype on the probe images (`evaluate.py`; UNSCORED DEVELOPMENT RESULT)

The estimator was written while looking at these images; thresholds were changed after seeing failures (listed
below). n = 10 correlated kinematic states. **These are not held-out or scored numbers.**

Default configuration (`EstimatorConfig()`, pose refinement off):

| Camera set | Facelet coverage | Accuracy on facelets read | Facelets read wrong | States reported | Correct | **Confident-wrong states** | Estimator s/state |
|---|---|---|---|---|---|---|---|
| rig3 (D21/D27) | 0.663 | 1.000 | 0 | 0/10 | 0 | **0** | 0.05 |
| rig3 + low | 0.765 | 1.000 | 0 | 6/10 | 6 | **0** | 0.18 |
| rig3 + wrist A/B | 0.713 | 0.995 | 2 | 0/10 | 0 | **0** | 0.08 |
| wrist only | 0.291 | 0.987 | 2 | 0/10 | 0 | **0** | 0.03 |
| all six | 0.815 | 0.996 | 2 | 7/10 | 7 | **0** | 0.12 |

- Every reported state was "completed by legality": 4-6 facelets unread, exactly one legal completion. No state was
  reported from all 54 facelets read directly. rig3 alone never got below 11 unknown facelets (completion is capped at
  6), consistent with D27's finding that the rig cannot determine the state at one instant near arm A's grip.
- Reported: all clean and light/shade states with rig3+low (6) and all six (7, plus a pose-jitter state). Abstained:
  every `all_plus_cam_jitter` state (0.5° camera error ≈ 5 mm at 0.6 m) and 1-2 pose-jitter states.
- The 2 wrong facelets (state 4, pose jitter, `wristA`): yellow read as white with margin 37, from samples that landed
  on dark plastic next to the sticker (a close camera turns a 1.5 mm pose error into about 5 px). The state stayed
  UNKNOWN (too many unknown facelets), so no wrong state was reported, but **confident wrong facelets exist**: the
  legality/abstention layer, not the colour layer, prevented a wrong state here.

Variants (`results_variants.json`): RGB-only pose refinement, 6-DoF or translation-only, before reading colours.
| Variant | all six: coverage / wrong facelets / reported / confident-wrong | rig3: coverage / wrong facelets |
|---|---|---|
| default (off) | 0.815 / 2 / 7 / 0 | 0.663 / 0 |
| 6-DoF refinement | 0.765 / 1 / 4 / 0 | 0.480 / 4 |
| translation-only refinement | 0.839 / 7 / 7 / 0 | 0.713 / 8 |

- `FACT`: the refinement recovers applied translations to about 0.3 mm (state 4: applied (1.32, 1.34, 1.41) mm,
  found (1.0-1.25, 1.25-1.5, 1.5) mm) but on clean states the 6-DoF score has a **systematic bias** (about −1.25° and
  +1.0° about world x and y with rig3, score +0.05), which lowers coverage. Translation-only raises coverage but adds
  wrong facelets (in the camera-jitter states). Neither is adopted; default stays off. `INFERENCE`: the alignment
  score is flat inside the sticker/border slack and is pulled by specular highlights on the black plastic; an
  edge-based or per-camera alignment is the next thing to try (design §6.3).

Changes made after looking at the probe images (development history, so that nobody reads the table as clean):
1. border-ring points moved off the chamfered cubie corners (diagonal points saw the background);
2. ring gate relaxed for dark stickers (absolute 0.28 floor) — coverage 0.34 → 0.66 for rig3;
3. dim achromatic samples ("white" much dimmer than the face plane's / camera's bright level) become "other" — removed
   two confident grey-arm-part-as-white readings;
4. per-face gain limited to 2.5x of the camera gain;
5. pose refinement implemented, evaluated, left off (above).

## Step 4 (2026-12-19): estimator additions, offline on the existing 60 images (`evaluate_step4.py`; UNSCORED)

New code (package `perception`, tests `tests/test_perception_g5.py`, 21 tests): `contract.py` (design §4.3 UNKNOWN
contract), `hypothesis.py` (design §4.4 post-turn test + `layer_alignment` misaligned-layer check), in `estimator.py`
per-camera image-shift alignment (`align_px`, camera fault codes, faulted cameras dropped) and in `facelets.py` exact
cubie-level completion (`legal_completions`). Settings `STEP4 = EstimatorConfig(align_px=7, max_unknown=8)` were
**chosen on these same 10 states** (sweep: ±9 px added one wrong facelet; caps 10/12 gave nothing beyond 8).

| Camera set | step 3: reported / wrong facelets | step 4: reported / wrong facelets | confident-wrong states |
|---|---|---|---|
| rig3 | 0/10 / 0 | 0/10 / 0 (rig3 stays ambiguous: ≥ 2 legal completions) | 0 / 0 |
| rig3+low (option B) | 6/10 / 0 | **9/10** / 0 | 0 / 0 |
| rig3+wrist | 0/10 / 2 | 3/10 / 0 | 0 / 0 |
| all six | 7/10 / 2 | **9/10** / 0 | 0 / 0 |

Hypothesis battery (each image set as the post-turn observation; label-derived pre-turn beliefs for every actual
outcome in {none, 18 moves} × every commanded move = 3,420 cases per set, plus ≈ 265 wrong-belief cases with two moves
undone): **0 confident-wrong in every set**; every wrong-belief case UNKNOWN (INCONSISTENT); rig3, rig3+low and all six
(step 4) 3,420/3,420 correct decisions. Step-3 estimator, all six: 3,078 correct + 342 UNKNOWN; the 342 are state 4,
whose two confident wrong wristA facelets make every hypothesis INCONSISTENT (the test turns a confident misread into
an abstention). Note: the hypothesis test does not need a single-instant identifiable state (rig3 3,420/3,420).

## Step 5 (2026-12-19): fresh renders with settings frozen beforehand (`render_step5.py`, `evaluate_step5.py`)

Order (`FACT`, git): code, settings and both scripts committed and pushed in `5043f50` **before** the renders.
66 new renders (4 fixed cameras; budget 120; one process, single-threaded, 10 GB free at start; median 0.94 s per
image; peak RSS 850 MB). `out/step5_images.npz` (5.3 MB) is not committed; `step5_manifest.json` holds every image's
SHA-256 and the array hash; three sample PNGs in `png/step5_*`.

**A. Fresh nuisance set** (same 10 dev scrambles, new orientation/arm/condition combinations, new nuisance stream
`[47, s, 5]`):

| Set | step 3: reported / wrong facelets / confident-wrong | step 4 (frozen): reported / wrong facelets / confident-wrong |
|---|---|---|
| rig3 | 0/10 / 17 / 0 | 0/10 / 1 / 0 |
| rig3+low | 3/10 / 25 / 0 | **5/10 / 2 / 0** |

- Step 4 is better than step 3 on fresh images but **well below the 9/10 seen on the tuning images** (an overfitting
  signal at n = 10). Unreported: 2 camera-jitter states with two cameras flagged `alignment_at_bound` (dropped), 1
  camera-jitter state ambiguous (6 unknown), 2 states with one **confident wrong facelet** each, caught by the colour
  count (`colour_count_exceeded`).
- RCA from the images (no change made): state 8 (pose jitter), low camera: a grey robot link in front of the sticker
  with dark gripper parts around it passes the ring gate and reads as white (margin 70) → needs the FK robot occlusion
  mask (design §4.1 item 9). State 9 (light/shade), rig (240, −60): an over-exposed orange sticker renders
  (255, 250, 18) and reads as yellow (margin 19), the D27 clipping hazard → proposal: treat samples with a saturated
  channel as unreliable between orange and yellow.
- Hypothesis battery (step 4, rig3+low): 2,736 correct, 684 UNKNOWN (states 8 and 9, INCONSISTENT because of their
  misread facelet), **0 confident-wrong**; 261/261 wrong-belief cases UNKNOWN. Step 3: 2,052 correct, 1,368 UNKNOWN, 0
  confident-wrong.

**B. Misaligned layer** (state-0 configuration, one layer rotated; `layer_alignment` thresholds 6° / 0.03 frozen):

| Layer | Angle | Flagged / angle estimate | Test with alignment input | Colour-only test (no alignment input) |
|---|---|---|---|---|
| facing B (+x) | 5° | **no** / 4.8° | FAULT_DETECTED "none" (a lattice state while 5° off) | same |
| facing B | 10° | yes / 9.7° | POSE_MISMATCH (UNKNOWN; centre check fires first) | POSE_MISMATCH |
| facing B | 20° | yes / 19.3° | MISALIGNED (UNKNOWN) | INCONSISTENT |
| facing B | 45° | yes / 13.0° (45° is the ambiguous midpoint) | MISALIGNED | INCONSISTENT |
| top (+z) | 10° | yes / 9.8° | MISALIGNED | **FAULT_DETECTED "none"** (confident lattice state) |
| top | 20° | yes / 19.7° | MISALIGNED | INCONSISTENT |

Negatives: 0 false flags on 20 lattice states (10 fresh + 10 step-2), largest angle estimate 1.8°. `INFERENCE`: the
colour test alone accepts a 10° misaligned layer as a lattice state, so the layer check is needed for CF3; a 5° offset
is not flagged (whether the magnets re-centre 5° is not measured here).

**C. Bumped camera** (rig (60, −30) rotated; calibration unchanged): 1°: flagged `alignment_at_bound`, dropped,
UNKNOWN, 0 wrong facelets (step 3: 6 wrong facelets, UNKNOWN). **2°: NOT flagged** — the ≈ 20 px shift aliases onto the
18 px sticker grid, the plateau lands at (2.7, −3.3) px, 4 wrong facelets, state UNKNOWN (`colour_count_exceeded`). The
camera-fault detector therefore fails for shifts near one sticker pitch; safety held only at the state level.
Proposal (not implemented): an alias check from a non-periodic cue (cube silhouette / outer border) or cross-camera
consistency of shifts.

## Step 6 (2026-12-19): occlusion mask, alignment alias check, saturated orange/yellow rule (`evaluate_step6.py`)

What was added (`FACT` for the code; package `perception`, tests `tests/test_perception_step6.py`, 12 tests; design §4.1
item 11 has the details):
1. **Robot occlusion mask from forward kinematics** (`perception/occlusion.py` + `robot_fk.py`). The robot's joint state
   (arm and gripper encoders, stand command) → `mj_kinematics` of the robot joints only → the 60 rendered robot geoms
   as world triangle meshes → per camera, sample and border-ring points covered by a nearer robot triangle (grown 2 px,
   per-point perspective depth, 0.5 mm tolerance) are dropped; a sticker with > 70 % of its sample points or < 3 ring
   points covered is unread (`robot_occluded`). No cube body, joint or geom is read.
2. **Alignment alias check** (`align_alias_check`): the ±7 px alignment is repeated out to about one sticker pitch
   beyond the range; if any out-of-range shift fits at least as well as the best in-range shift, the camera is faulted
   (`alignment_alias`) and dropped.
3. **Saturated orange/yellow rule** (`sat_level` 0.97): for clipped samples, orange and yellow are each scored at their
   most favourable plausible light gain; if the face's gain cannot exclude orange clipping to yellow, the facelet is
   unread (`saturated_pair`) unless unsaturated samples or legality completion resolve it.

Order (`FACT`, git): settings chosen on the existing images (Part E: step-2 tuned set and all step-5 images, which are
development images for step 6), frozen as `evaluate_step6.STEP6`, committed and pushed in `671d6ca` together with
`render_step6.py`; then 36 renders (one process, single-threaded, 10.4 GB available at start, median 1.21 s/image, peak
RSS 855 MB; budget 40); then Part F.

Development changes made while looking at the existing images (so the E numbers are tuned): per-geom convex hulls →
exact meshes; "any point covered" → per-point dropping with a 70 % rule; pad boxes the renderer does not draw removed
from the occluder set; nearest-vertex depth → per-point interpolated depth; mask kept out of the alignment score;
saturation tolerance and gain range chosen by a sweep (every setting in the sweep removed the orange misread; tighter
ones cost fewer tuned-set states).

**Results, four fixed cameras (rig3+low; UNSCORED; identified / UNKNOWN / confident-wrong states; wrong facelets):**

| Image set | n | step 4 (frozen) | step 6 (frozen) | Notes |
|---|---|---|---|---|
| tuned (step-2 states; dev) | 10 | 9 / 1 / 0; 0 | 7 / 3 / 0; 0 | regression from the saturation rule alone (sat only: 7/10) |
| step-5 fresh-nuisance (dev for step 6) | 10 | 5 / 5 / 0; 2 | 7 / 3 / 0; **0** | both step-5 misreads gone: robot link (mask), over-exposed orange (sat rule) |
| step-5 bumped camera 1°, 2° (dev) | 2 | 0 / 2 / 0; 4 | 0 / 2 / 0; **0** | 2° now `alignment_alias` (was silently re-aligned) |
| step-5 misaligned layers (dev) | 6 | 1 KNOWN (5° layer) / 5 | 1 KNOWN (5° layer) / 5 | unchanged: the 5° layer is still read as a lattice state |
| **step-6 fresh states** | 8 | 5 / 3 / 0; 2 | **3 / 5 / 0; 0** | 2 wrong facelets in a "bright" state (orange read as yellow, margin 19) removed; 2 states lost to `saturated_pair` unknowns |
| **step-6 fresh bumped camera** (2°, 2°, 1.5°, 3°) | 4 | 1 / 3 / 0; **11** | 0 / 4 / 0; **0** | step 4 flagged 2/4 bumped cameras (the other two aliased; 11 wrong facelets, saved only by the centre check); step 6 flagged 4/4 (2 alias, 1 at bound, 1 poor) |

rig3 alone: 0 states identified in every set, before and after (wrong facelets fresh 2 → 0). Coverage (rig3+low) on the
fresh states 0.812 → 0.794. Per-addition rows (each alone) are in `evaluate_step6_*.log` / `results_step6.json`: on the
fresh states the mask alone kept 5/8 and raised coverage (0.812 → 0.824) but had no robot misread to remove (none
occurred); the alias check alone removed all 11 bumped-camera wrong facelets; the saturation rule alone removed the 2
orange/yellow misreads and cost 2 states.

`INFERENCE`: the three additions remove every confident wrong facelet seen so far (step 5: 2 + 4; step 6: 2 + 11) at
the cost of abstention: fresh option-B single-instant identification is 3/8 with step 6 vs 5/8 with step 4. Zero
confident-wrong STATES held for both versions on every set; the gain is at the facelet level, where step 4 relied on
the state-level checks (colour count, centre check) to catch its misreads. n = 8 fresh states: no rate is estimated.

Limits: "B_mid" put arm B away from the cube (not a new near-cube occlusion; see `png/step6_F0_B_mid_low_az30.png`),
so the mask's fresh test only covers arm A's grasp and arm B's grasp pose; the occluder model is the rendered geometry
(pads hidden by the renderer are excluded, unlike a real robot); the saturation rule makes every clipped yellow on an
over-exposed face ambiguous, so bright faces lose yellow/orange reads; the alias check reaches at most ±32 px (≈ 3°
bumps at 0.6 m are flagged by other codes); the hypothesis battery was not re-run with step 6.

## Step 7 (2026-12-19): battery re-run, saturated-pair resolution, relative layer offset (`evaluate_step7.py`)

Order (`FACT`, git): item 1 (battery) `6fef453`; settings for items 2-3 chosen on development images and frozen with
`render_step7.py` in `55ddc5d` (pushed) **before** the 28 renders; S3 note `4dc2a74`; evaluation `496ffa0`. Renders:
one process, 7.4 GB available at start, median 1.08 s/image, peak RSS 796 MB; `out/step7_images.npz` not committed,
`step7_manifest.json` holds every SHA-256; samples `png/step7_*`.

**1. Hypothesis battery with the step-6 estimator** (option B; for each set step 4 and step 6 see identical cases):
0 confident-wrong everywhere; UNKNOWN (step 4 → step 6): tuned 0 → 0, step-5 fresh 684 → 0, step-6 fresh 342 → 0,
step-5 bumped 342 → 0, step-6 bumped 684 → 0, step-7 fresh 684 → 0; all wrong-belief cases UNKNOWN; every clean
post-turn case ACCEPTED. The step-4 UNKNOWNs came from misread facelets the step-6 additions removed.

**2. Saturation options** (all with the step-6 mask and alias check; identified / wrong facelets; option B):

| Variant | tuned (dev) | step-5 fresh (dev) | step-5 bumped (dev) | step-6 fresh | step-6 bumped | **step-7 fresh (new)** |
|---|---|---|---|---|---|---|
| step 4 (frozen, no mask) | 9/10; 0 | 5/10; 2 | 0/2; 4 | 5/8; 2 | 1/4; 11 | 1/5; 3 |
| sat_off | 9/10; 0 | 6/10; 1 | 0/2; 0 | 5/8; 2 | 1/4; 0 | 2/5; 3 |
| (a) current (step 6) | 7/10; 0 | 7/10; 0 | 0/2; 0 | 3/8; 0 | 0/4; 0 | 2/5; 0 |
| (a') tol 0.5 | 8/10; 0 | 7/10; 0 | 0/2; 0 | 4/8; 0 | 1/4; 0 | 2/5; 0 |
| (b) pair_domain | 9/10; 0 | 7/10; 0 | 0/2; 0 | 5/8; 0 | 1/4; 0 | 2/5; 0 |
| (b') **pair_domain_hue = STEP7** | 9/10; 0 | 7/10; 0 | 0/2; 0 | 5/8; 0 | 1/4; 0 | **2/5; 0** |
| pair_domain + tol 2.0 | 9/10; 0 | 7/10; 0 | 0/2; 0 | 5/8; 0 | 1/4; 0 | 2/5; 0 |

0 confident-wrong states in every cell. Choice by a rule written before Part S ran (0 wrong facelets on dev, most
identified, tie → most conservative): `pair_domain_hue`. (c) exposure control: proposal only (design §10 row 24).
The step-6 fresh set was seen in the step-6 RCA but not used for the choice; the step-7 set is the clean fresh test,
where the new rule gains nothing over the step-6 rule: the three bright states stay UNKNOWN (9-12 free unknowns).

**3. Relative layer offset** (`layer_offsets`, 3°): dev 5° layer flagged (5.06°), 0/20 false flags (max 0.88°);
synthetic 168 cases: 4-8° 100 %, 3° 11/24, 2° 0/24, 0 false flags; new renders: both 5° layers with grip pose error
flagged (4.2°, 4.3°), 0/13 false flags (max 0.63°); post-turn test with it MISALIGNED, with `layer_alignment` alone
FAULT_DETECTED (a confident lattice state). Margin on the new renders (4.2° vs 3°) is smaller than on dev (5.06°).

**4.** `S3_DYNAMIC_READING_DESIGN.md` (observation points by G4 phase, checks per tour/solve, false-alarm compounding,
G6 recolouring link).

Reproduce (WSL, worktree root): `OMP_NUM_THREADS=1 MUJOCO_GL=egl PYTHONPATH=src python -B
experiments/D47_g5_perception/evaluate_step7.py H|S|LY|E` (H ~15 min, S ~12 min, LY ~25 min, E ~20 min);
`LP_NUM_THREADS=1 MUJOCO_GL=egl ... render_step7.py`; tests `pytest -q tests/test_perception*.py` (110).

## Step 8 (2026-12-19): auto-exposure emulation, layer-offset calibration, decision brief (`evaluate_step8.py`)

Order (`FACT`, git): exposure code, settings, `render_step8.py` and `evaluate_step8.py` committed and pushed in
`171f2dd` **before** the 30 renders; evaluation `421f6b0`; layer-offset calibration `80b7566`; brief `85a3c4f`.

**1. Auto-exposure emulation** (`perception/exposure.py`, design §4.1 item 13). Per camera, from one metering frame
(image + calibration + commanded pose only): if ≤ 1 % of the stickers' sample pixels are clipped the exposure stays;
otherwise e = 0.8 / peak (peak = brightest face-plane gain of the colour model fitted to the frame, plateau top),
floor 0.25. The renderer applies e by scaling every light; the estimator gets e as camera metadata (absolute
brightness thresholds scaled, `estimator.exposure_cfg`) and a gain grid continued to 0.06.

Development (existing images only; `evaluate_step8_D.log`):
- The fixed design exposure already clips 15-44 % of the sticker pixels of the two upper rig cameras in clean light
  (low camera 0-0.3 %); the rule would set e ≈ 0.28-0.54 there, so AE changes most frames, not only bright ones.
- Extended gain grid: identical readings on all 22 dev states (tuned, step-5 fresh, step-5 bumped).
- Digitally darkened unclipped cameras (exact up to rounding) at e = 0.6 / 0.4 / 0.25: first version 9/10 → 4/10 →
  0/10 on the tuned set (darkened cameras faulted `poor_alignment`, absolute score floor; `..._D0_...log`); with the
  exposure-aware thresholds 9/10, 7/10 (step-5), 0/2 (bumped) unchanged at every e, 0 wrong facelets.

Evaluation (30 renders: 4 fresh states x 4 metering frames + 14 exposed frames; one process, 9.9 GB available, median
1.08 s/image, peak RSS 858 MB; every state AE-complete; samples `png/step8_N0_bright_az240_{metering,exposed}.png`:
orange reads as yellow in the metering frame, as orange in the exposed frame):

| Set (same states, paired) | n | AE off (STEP7, fixed exposure): identified / UNKNOWN / confident-wrong; wrong facelets | AE on (STEP8): identified / UNKNOWN / confident-wrong; wrong facelets |
|---|---|---|---|
| **bright** | 3 | 0 / 3 / 0; 0 (14, 13, 15 unknown) | **2 / 1 / 0; 0** (third: 9 unknown, cap 8) |
| light_shade | 1 | 1 / 0 / 0; 0 | 1 / 0 / 0; 0 (coverage 0.889 → 0.833) |
| all | 4 | 1 / 3 / 0; 0 (coverage 0.750) | 3 / 1 / 0; 0 (coverage 0.843) |

- Exposure factors chosen: upper rig cameras 0.25-0.48, rig az270 0.43-0.72, low camera 0.81-1.0; re-computed from the
  stored metering frames: identical. `saturated_pair` facelets 2 → 0; no clipped sticker pixel in any exposed frame.
- Emulation check (diagnostic added after the first E run): sticker pixels unclipped in the metering frame equal
  round(e x metering) to mean ≤ 0.41 DN, p99 ≤ 5 DN (a few pixels up to 48 DN); the whole-image difference is large
  because the unlit skybox is not scaled (background only).
- `INFERENCE`: over-exposure was the limiting nuisance of steps 6-7 and exposure control removes it at the source;
  n = 4 states, so no rate is claimed. Not done: the lagging variant (exposure from the previous observation point),
  sensor noise at low exposure, the step-6/7 fresh states re-rendered with AE.

**2. Layer-offset threshold from recorded clean turns** (`layer_offset_calibration.py`; audit records only). The
quantity the camera test thresholds (relative angle of an outer layer against the middle and the opposite layer) is
bounded right after a turn by |turn_error_deg| + nontarget_drift_deg:

| Source | clean turns | median | p99 | max (deg) |
|---|---|---|---|---|
| G2 scored (G2-1..6; G2-7 fault injections excluded) | 395 | 0.20 | 0.49 | 0.58 |
| D10 G4 pilot | 24 | 0.31 | 0.82 | 0.83 |
| all | 419 | 0.21 | 0.58 | 0.83 |

- Bound + largest image error on lattice renders (0.88°) ≤ 1.71° < 3° in every clean turn: 0/419 could be flagged
  (exact 95 % upper bound 0.71 % per post-turn check, n-limited; the G6 target 5e-4 needs ~6,000 checks).
- D10 phase ends (202 stages): only per-cubie residual magnitudes are recorded (max 1.55°); the loose bound 2 x residual
  (max 3.10°) cannot rule out flags there (32/202 ≥ 2.12°). Per-layer angles at phase ends need S3 re-simulation.
- Fault-injection positives (G2-7 jam, open mid-turn): 31-57° turned-layer error. 5° rendered positives: 4.2-5.06°.
- **Proposal:** keep 3°; status changes from "evidence only" to "gating candidate at the post-turn point" (margin
  1.29° to the clean bound, 1.2° to the smallest 5° positive; needs a decision-log entry); evidence-only at other
  phase ends. `ASSUMPTION`: the post-turn observation is taken when `turn_error_deg` is measured (after B opens).

**3.** `G5_DECISION_BRIEF_DRAFT.md`: design §10, outline §8 and S3 §7 merged into one list (A-D groups, when, log).

Reproduce (WSL, worktree root): `OMP_NUM_THREADS=1 MUJOCO_GL=egl PYTHONPATH=src python -B
experiments/D47_g5_perception/evaluate_step8.py D` (~11 min) / `E` (~2 min, needs the step-8 renders);
`LP_NUM_THREADS=1 ... render_step8.py`; `python -B experiments/D47_g5_perception/layer_offset_calibration.py`; tests
`PYTHONPATH=src:tests pytest -q tests/test_perception*.py` (119).

## Step 9 (2026-12-19): development battery, failure analysis, calibration robustness (`evaluate_step9.py`)

**Frozen before any step-9 render** (this commit): `render_step9.py` (state-sampling rule, seed block, conditions,
budget and stopping rule), `evaluate_step9.py` (analysis: Parts B, F, C), `step9_tools.py` (exact binomial intervals,
calibration-error model), tests `tests/test_perception_step9.py` (5). Estimator and exposure settings: the step-8 ones,
unchanged (`STEP9 = evaluate_step8.STEP8`).

- Seed block **34700-34739, registered here as G5 development (D47 step 9)**: state i = `random_scramble(25, 34700 + i)`,
  nuisance stream `default_rng([47, s, 11])`; condition `i % 4` (clean, light_shade, bright, pose_jitter), orientation
  `(i // 4) % 4` (4 development orientations), arm-B posture `i % 3`. Development ranges of design §6 only; no camera
  jitter. Collision check: no token 34700-34739 in any text file < 3 MB of this worktree or the G6 tools worktree
  (pilot_r2 not opened), no overlap with the D49 seed-audit registry, and on all local branches only hex hashes and one
  float wall time (34707.2 s).
- Budget 160 renders, one process, wait while MemAvailable < 5 GB; per state 4 metering frames + one exposed frame per
  camera with e < 1; a state is started only if ≥ 8 renders remain; the first state that does not fit ends the run
  (depends on render counts only). Expected about 22 states (step-8 exposure decisions: 3 exposed frames per state in
  clean light), not 40: the per-observation metering frame costs renders. Dry run: all 39 planned states pass the
  three-route label check.

**1. Development battery (`FACT` for the counts; DEVELOPMENT, NOT held-out evidence).** Renders (`render_step9.log`,
`step9_manifest.json`): **155 of 160**, one process, 10.5 GB available at start, no memory pause, median 0.94 s/image,
peak RSS 1.0 GB, 155 s wall; 22 states (seeds 34700-34721; the stopping rule ended the run at state 22 with 5 renders
left); 67 exposed frames (the two upper rig cameras and rig az270 in every state, the low camera once). Samples
`png/step9_*`. Evaluation `evaluate_step9.py BF` (`evaluate_step9_BF.log`, `results_step9.json` "B").

| Condition | n | AE on (full current pipeline): identified [exact 95 % CI] | UNKNOWN | confident-wrong (one-sided 95 % upper) | wrong / read facelets | AE off (fixed exposure): identified [CI] |
|---|---|---|---|---|---|---|
| clean | 6 | 6 [0.54, 1.00] | 0 | 0 (0.39) | 0 / 281 | 5 [0.36, 1.00] |
| light_shade | 6 | 4 [0.22, 0.96] | 2 (ambiguous) | 0 (0.39) | 0 / 271 | 5 [0.36, 1.00] |
| bright | 5 | 2 [0.05, 0.85] | 3 (2 cap, 1 ambiguous) | 0 (0.45) | 0 / 221 | 0 [0.00, 0.52] |
| pose_jitter | 5 | 4 [0.28, 0.99] | 1 (cap) | 0 (0.45) | 0 / 223 | 4 [0.28, 0.99] |
| **not bright** | 17 | **14 [0.57, 0.96]** | 3 | 0 (0.16) | 0 / 775 | 14 [0.57, 0.96] |
| **all** | 22 | **16 (72.7 %) [0.50, 0.89]** | 6 [0.11, 0.50] | **0 (0.127; per reported state 0.171)** | **0 / 996** (two-sided upper 0.0037) | 14 [0.41, 0.83] |

- Paired AE on vs off (identified): both 13, AE on only 3 (all bright or pose-jitter), AE off only 1 (a light_shade
  state: AE on ambiguous with 7 unknowns), neither 5. Coverage 0.838 (AE on) vs 0.821 (AE off).
- UNKNOWN reasons (AE on): `too_many_unknown` 3 (9-11 unknown non-centre facelets), `ambiguous` 3 (6-8 unknown, ≥ 2
  legal completions). No legality conflict, no centre mismatch, no camera-fault state. One camera flag in 22 x 4 =
  88 camera images: `alignment_alias` on rig az270 in a pose-jitter state (a false camera fault; see item 3).
- Estimator time ≈ 17 s per state in this run (three evaluation processes in parallel with the G4 pilot on the
  machine; the uncontended step-4 figure was 0.17 s without the occlusion mask; not a timing measurement).
- `INFERENCE`: the first rate estimate of the full current pipeline is 16/22 = 0.73 (exact 95 % CI 0.50-0.89) at
  single instants, 14/17 (0.57-0.96) without the bright condition; 0 wrong facelets among 996 read and 0
  confident-wrong states. n = 22 development states from 4 orientations and 3 arm-B postures: the interval is wide
  and the states are not held out; the bright condition is still the weak cell (2/5).

**2. Failure analysis** (`evaluate_step9.py` Part F, `results_step9.json` "F"; `failure_counterfactual.py`,
`failure_counterfactual.log`, "F_counterfactual"). The 6 UNKNOWN battery states plus the step-8 bright state left
UNKNOWN (9 unknowns), 7 states. Categories were fixed in the script before the run; facelet causes come from the
estimator's own gate codes (no label); labels are used only to score the what-ifs.

| State category (`FACT`) | States | Which |
|---|---|---|
| completion cap (`too_many_unknown`, 9-11 unread non-centre facelets) | **4** | B02 bright (11), B03 pose_jitter (9), B18 bright (9), step-8 N2 bright (9) |
| ambiguity (6-8 unread, ≥ 2 legal completions) | **3** | B09 light_shade (8), B13 light_shade (7), B14 bright (6) |
| occlusion / clipping / alignment flag / legality conflict / other as the deciding cause | 0 / 0 / 0 / 0 / 0 | B03 had one camera flagged (`alignment_alias`, rig az270) but no facelet depended on it only; keeping faulted cameras changes nothing (16/22) |

| Cause of the 59 unread non-centre facelets in these 7 states (`FACT`) | Facelets | Note |
|---|---|---|
| FK robot occlusion mask (`robot_occluded`) | 23 (39 %) | 3-5 per state: stickers behind arm A's fingers / arm B |
| no camera view (back-facing or out of frame for every live camera) | 14 (24 %) | 2 per state, the same slots (e.g. U at (-1,-1,1), (0,-1,1) in the nominal orientation) |
| ring / uniformity gate | 13 (22 %) | 8 of 13 are white stickers |
| "other" class (dim-white rule) | 9 (15 %) | **9 of 9 are white stickers** |
| clipping (`saturated_pair`), low margin | 0, 0 | auto-exposure removed clipping losses |

What-ifs (diagnostic; never adopted; recovered = unique legal completion within cap 8):

| What-if | Recovered UNKNOWN states | Battery identified |
|---|---|---|
| completion cap 10 or 12 (`evaluate_step9.py` F) | 1 of 6 battery | 17/22, 0 confident-wrong, 0 wrong facelets |
| keep alignment-faulted cameras | 0 | 16/22 |
| perfect reading of the white-sticker gate losses (other + ring/uniformity) | 6 of 7 | (21/22 + N2) |
| ... dim-white rule only / ring gate only | 3 of 7 / 4 of 7 | |
| perfect reading behind the FK mask (not physically possible at that instant) | 7 of 7 | |
| **fusion proxy: read set united with that of any battery state at another whole-cube orientation** | **7 of 7 (every pairing)** | 22/22 |

- `INFERENCE`: no UNKNOWN state is caused by clipping, alignment or a legality conflict any more; what remains is
  identifiability: 4-5 stickers per state that no camera can see at that instant (fingers, back faces) plus 2-5
  white stickers lost to the safety gates, which together exceed the completion cap or leave ≥ 2 legal completions.
- **Proposed next fix (`PROPOSAL`, not implemented):** S3 evidence fusion over a verified reorient or handoff (design
  §3 rule: carry facelets only through stages whose O3/O4 check confirmed "unchanged", by the known whole-cube
  rotation). It needs no estimator change and no tuning render. Expected gain: every UNKNOWN state recovered in the
  fusion proxy (fused identification 22/22 vs 16/22 at single instants); `ASSUMPTION`s of the proxy: readability
  depends on geometry, not colours, and reads stay correct (0/996 wrong so far); the real S3 test needs re-simulated
  tour states. Second candidate (estimator-level, needs new development renders, so not done here): re-examine the
  dim-white rule and the ring gate for white stickers (17 of 22 gate losses are white; upper bound +5 battery
  states), re-validated against the step-5 hazard the dim-white rule exists for (a grey robot link read as white).
  Raising the cap to 10 gains only 1 state and weakens the legality check: not recommended.

**3. Calibration robustness (synthetic; no render).** `evaluate_step9.py C` run as two shards (`C 0/2`, `C 1/2`, logs
`evaluate_step9_C0of2.log` / `_C1of2.log`, merged into `results_step9.json` "C"; sharding is execution plumbing, the
config list and random keys `default_rng([47, 9, state, config])` are those committed in `a0fad51`), and
`calibration_alias_gaps.py` (`calibration_alias_gaps.log`, "C_alias_gaps": alignment only, the alias-check margin).
The calibration handed to the estimator is perturbed on all four cameras; the 22 battery images (AE on) are unchanged.
Baseline 16/22. 32 configs x 22 states = **704 perturbed estimates: 0 confident-wrong states**; 2 wrong facelets in
total (2° rotation, both in UNKNOWN states).

| Calibration error (all 4 cameras) | Mean image shift of the stickers (px) | Residual after the shift (px) | Identified (Δ vs 16) | Camera faults in 88 images |
|---|---|---|---|---|
| principal point ±2 px (4 directions) | 2.0 | 0 | 16 (0) each | 1 alias (the nominal one) |
| translation ±1 mm, right / up | 1.0 | 0.05 | 13-18 | 1-4 alias |
| translation ±1 mm, forward | 0.01 | 0.07 | 15, 17 | 1-4 alias |
| roll ±0.5° | 0.05 | 0.38 | 16, 16 | 2 alias |
| pan / tilt ±0.5° | **5.06** | 0.02 | 13-16 (−3..0) | 1-3 **at bound** + 1-4 alias |
| focal +1 % / −1 % | 0.06 | 0.43 | **9 (−7)** / 18 (+2) | **13 alias** / 1 alias |
| combined, random within the bounds (4 draws) | median 2.2-2.5, max 6.4-7.0 | ≤ 0.51 | 13-17 | 3-4 alias, ≤ 1 at bound |
| combined, every axis at its bound (2 draws) | median 4.6-4.8, max 8.6 | ≤ 0.63 | **5, 6** | 16-21 at bound + 4-7 alias |
| extrapolation: rotation 1 / 1.5 / 2 / 3° | 9.6 / 13 / 18 / 26 | 0.7-2.2 | 0 (all cameras flagged) | 68-86 of 88 |
| extrapolation: translation 3 mm / pp 5 px / focal −3 % / focal +3 % | 2.4 / 5.0 / 0.2 / 0.2 | 0.2 / 0 / 1.3 / 1.3 | 14 / 17 / 15 / **0** | 4 / 4 / 0 / 26 alias |

Alias-check margin (alignment only; gap g, fault when g < 0): nominal calibration, per camera (min, median): rig az60
(0.35, 0.42), rig az240 (0.26, 0.30), **rig az270 (−0.28, 0.09)**, **low camera (0.02, 0.17)**; 7 of 88 camera images
have g < 0.05. Focal +0.25 % / +0.5 % / +1 % give 3 / 1 / 13 alias faults (not monotone).

- `INFERENCE`: (a) No calibration error in or beyond the tested range produced a wrong state: shift-like errors are
  either absorbed by the ±7 px alignment or flagged (at bound / alias), so calibration error costs abstention, not
  safety. (b) The geometric budget is the alignment range: errors that move the image ≤ about 3 px (principal point
  2 px, translation 1-3 mm, roll 0.5°) cost no at-bound faults; 0.5° pan/tilt (5 px) uses most of the range and
  produces at-bound faults once the cube-pose error adds its own shift; all axes at their bounds (up to 8.6 px) halve
  identification. (c) The focal-length sensitivity is not geometric (residual 0.43 px at 1 %): the alias check has
  almost no margin on rig az270 and the low camera, so a sub-pixel scale change flips it (13 false faults at +1 %,
  1 false fault even at nominal). The alias check, not the calibration, is the fragile part.
- **Calibration tolerance proposal (`PROPOSAL`, for the outline §5 S1):** per fixed camera, against the true camera:
  rotation about axes perpendicular to the optical axis ≤ 0.25° (≈ 2.5 px), roll ≤ 0.5°, translation ≤ 1 mm,
  principal point ≤ 2 px, focal length ≤ 0.5 %; and as the controlling quantity, the predicted mean image shift of the
  cube's sticker centres ≤ 3 px and the residual after removing it ≤ 0.5 px, so that ≥ 4 px of the ±7 px range stay
  for cube-pose error. Runtime check: the per-camera alignment shift is itself a calibration monitor (median |shift|
  over a tour's observations > 3 px → recalibration flag; evidence only). The S1 accuracy target (≤ 1 mm, ≤ 0.1°,
  RMS ≤ 0.5 px) lies inside this tolerance. Before S2: give the alias check a margin (e.g. fault only when g < −δ, or
  require the out-of-range peak at about one pitch on ≥ 2 face planes), evaluated offline on the 6 bumped-camera
  images of steps 5-6 and the battery (no new render); not implemented here.

**4. Documents updated (2026-12-19, marked "step 9"):** `G5_FEASIBILITY_DESIGN.md` (§1 rows, §8 S1/S2 notes, §10
rows 31-35, §11 risk 11), `G5_PREREG_OUTLINE_DRAFT.md` (§0 row, §5 S1 and S2 revisions, §8 Q-AC to Q-AF),
`G5_DECISION_BRIEF_DRAFT.md` (§E2 with decisions E2-1 to E2-5; E2-3 seed block needs a decision-log entry).

Reproduce (WSL, worktree root): `LP_NUM_THREADS=1 MUJOCO_GL=egl OMP_NUM_THREADS=1 PYTHONPATH=src python -B
experiments/D47_g5_perception/render_step9.py` (155 renders, ~3 min); `OMP_NUM_THREADS=1 MUJOCO_GL=egl PYTHONPATH=src
python -B experiments/D47_g5_perception/evaluate_step9.py BF` (~20 min), `... evaluate_step9.py C 0/2` and `C 1/2`
(~65 min each, in parallel), `... evaluate_step9.py merge_c 2`; `python -B .../failure_counterfactual.py`;
`python -B .../calibration_alias_gaps.py` (~10 min); tests `PYTHONPATH=src:tests pytest -q tests/test_perception*.py`
(124).

Limits of step 9: development states only (not held out), 22 states, 4 orientations, 3 arm-B postures, no camera
jitter, no noise; the fusion proxy assumes colour-independent readability and correct reads; Part C perturbs the
calibration, not the rendered camera (equivalent for a rigid pinhole camera, but the occlusion mask moves with the
calibration, as it would at runtime); the estimator timings in this run are contended.

## Step 10 (2026-12-19): alias-check margin, reorientation fusion, pre-registration draft v0 (UNSCORED)

### Item 1: alias-check margin (offline, existing images only; no render)

**Acceptance rule, stated before the new check's statistic and threshold were chosen (`PROPOSAL`, this commit):**

- **A1 (no false faults at exact calibration):** with the exact calibration, the redesigned check gives **0** camera
  faults (any code: alias, at bound, poor) on every fixed-camera image on disk that has no camera error: step-9
  battery (88 AE-on frames + the 67 distinct metering frames), the step-2, step-5 A, step-6 F, step-7 F and step-8
  images without camera jitter. Misaligned-layer images (step-5 B, step-7 M) are reported separately (not in A1).
- **A2 (measurable margin on every camera):** the check's statistic, at exact calibration, stays on the safe side of
  its threshold on every camera (rig az60, az270, az240, low) with a per-camera margin that is reported; required > 0,
  target ≥ 0.1 in the statistic's own normalised units.
- **A3 (true bumps still caught):** every camera image whose calibration is wrong by **≥ 0.5° of rotation** or a
  predicted mean sticker shift **≥ 5 px** is *caught*: faulted (any code), or *compensated* (not faulted and the
  applied alignment shift within 2 px of the shift the error requires, so the camera reads with a correct alignment).
  **0 missed** (not faulted and alignment off by > 2 px). Sets: the 6 rendered bumps of steps 5-6 (1-3°, all beyond
  the ±7 px range, so they must be faulted); a synthetic pan/tilt ladder 0.25-3° (4 directions, every battery image;
  calibration perturbed, image unchanged, as step 9 Part C); the bump configurations inside the 704-run step-9 Part C
  set (pan/tilt ±0.5°, 1-3° random-axis rotations, 5 px principal point, combined draws, corners). Required shift =
  the plateau shift at exact calibration minus the predicted mean displacement of the projected sticker centres.
- **A4 (reported, no pass line):** faults on the in-tolerance and at-bound perturbations of the 704-run set (focal
  ±1 %, principal point ±2 px, roll ±0.5°, translation ±1 mm, combined draws) for the old and new check; the battery
  re-run with the new check (identified / UNKNOWN / confident-wrong, paired with step 9).
- Disclosure: every image used is development material; the exploration that led to the new statistic looked at the
  22 nominal battery states and a 6-state synthetic ladder. The rule is fixed on a development split (synthetic
  ladder on battery states 0-10 plus the step-2..8 exact images) and then reported on everything.


**Statistic (implemented, `estimator.edge_alias_test`, `EstimatorConfig.align_alias_mode="edge"`; default stays
`"gap"`, so STEP6-STEP9 are unchanged):** a wrong alignment by a lattice shift d moves the whole sticker grid; it
differs from the correct one only at the grid's edges. For each out-of-range candidate d (3x3 local maxima of the
shift score over ±(r + 2 pitches + 2) px, capped at 40 px; score ≥ 0.25 of the in-range best; top 8):
T = stickers onto which no same-face sticker lands under d − d_in, L = stickers whose shifted centre lands on no
same-face sticker; A = T stickers passing the read gates at d_in, B = L stickers passing at d;
Z = (A − B)/max(A + B, 1); g = 1 − (score at d)/(best in-range score) on the step-6 scale. Per candidate
m_d = Z + λ·g, m = min_d m_d, fault `alignment_alias` if m < 0. Settings `alias_margin.ALIAS10`: λ 0.5, margin 0,
8 candidates, 2 pitches, ±40 px. `FACT`: `shift_scores_fast` (sliding windows) equals the loop version to 1e-12
(test) and is ≈ 6x faster.

**How λ was chosen (disclosure):** scratch tables over λ ∈ {0, 0.25, 0.5, 0.75, 1} printed the development split and
the remaining images side by side; λ = 0.5 was the only value with 0 exact false faults and 0 missed bumps. The
dev / report split is therefore weak; the result is development evidence on the same images, not a held-out test.

**Result (`DEV`, `alias_margin.py`, 7,043 single-camera alignments, `results_step10_alias_summary.json`):**

| Criterion | Old gap check (STEP8/STEP9) | New edge check |
|---|---|---|
| A1 false camera faults at exact calibration (297 images) | 2 (rig az270, alias) | **0** — met |
| A2 per-camera margin at exact calibration, min (5th pct): rig az60 / az270 / az240 / low | 0.34 / **−0.28** / 0.23 / 0.02 (gap units) | 0.235 (0.28) / **0.017** (0.19) / 0.249 (0.38) / 0.411 (0.45) — > 0 met; target ≥ 0.1 **not met on az270** (2 of 78 images below 0.1: step-6 F6 0.017, one battery frame 0.060) |
| A3 rendered bumps 1-3° faulted | 6/6 | **6/6** — met |
| A3 synthetic ladder bumps ≥ 0.5° (3,520) faulted / compensated / missed | 3,168 / 340 / **12** (az270 7, low 5) | 3,177 / 343 / **0** — met |
| A3 704-set bumps (1,038) faulted / compensated / missed | 390 / 647 / **1** | 373 / 665 / **0** — met |
| A4 ladder 0.25° (below bump size, 352) faults | 15 | 0 |
| A4 704-set non-bump configs (1,778) faults | 76 (f+1 % 13, f+3 % 26, translations 1 mm 13, ...) | 27 (f+3 % 22, outside the tolerance; pp 5 px random 2, pp(0,+2) 1, combined 2) |
| misaligned-layer images (32; reported only) faults | 1 | 5 |
| jitter 0.5°/3 mm images (20; reported only) faults | 5 | 5 |

- A4 battery: the new check faults no camera on the 88 battery frames, and it does not change any alignment shift,
  so the battery result equals step 9's "keep alignment-faulted cameras" what-if: **16/22 identified, 0
  confident-wrong** (no re-run needed; paired with step 9's 16/22 the identified set is the same).
- `INFERENCE`: the new check removes the false faults at exact and 1 % focal calibration and the 13 missed bumps of the
  old check. Its weakest camera is still rig az270 (low elevation, grid edges partly hidden by arm A), now with a
  positive but small margin on 2 images; a held-out block should report its margin distribution before adoption.
- More faults on misaligned-layer images (1 → 5): a turned layer breaks the grid-edge symmetry; those cameras are
  dropped (safe), and the post-turn misalignment test is unaffected.
- Tests: `tests/test_perception_step10.py` (fast scores equal; no fault and m > 0.1 on synthetic clean images with and
  without a 3 px offset; 1-2° bumps faulted with no confident-wrong; exact ±1-pitch shifts faulted).

### Item 2: reorientation fusion (stated and pushed BEFORE any step-10 render)

**Fusion rule (`PROPOSAL`, implemented in `src/rubiknetic/perception/fusion.py`, 7 tests):** inputs are two estimates
of the same cube in the cube frame, view 1 before and view 2 after a whole-cube reorientation that the robot
*commanded* (its planned regrip / rotation; the estimator of view 2 uses the commanded view-2 pose). Only images,
robot joint state and commanded poses are read.
1. *View check:* if either view reports a view-level contradiction (centre mismatch, camera fault, colour count
   exceeded, illegal reading, no legal completion) → UNKNOWN `view_conflict`.
2. *Verification of the reorientation (cameras):* every confidently read non-centre facelet seen in both views must
   carry the same letter (else UNKNOWN `fusion_conflict`: **a facelet read differently in the two views makes the state
   UNKNOWN**); at least 9 facelets read confidently in both, and each of the 18 outer moves contradicted by ≥ 2 of them
   (the post-turn test's support rule: no hidden single-layer turn between the views would pass); otherwise
   UNVERIFIED and view 2's own result is used alone (`view2_only`), never the union.
3. *Fusion:* union of confident letters + centres, then the estimator's decision rule (colour counts, cubie-level
   legality, completion cap 8, unique legal completion). The result and each view's own KNOWN state must all agree and
   be consistent with every confident letter; otherwise UNKNOWN `fusion_disagreement`.

**Material (frozen in `render_step10.py`; dry run passed, no render made):** the 22 step-9 battery states (same cube
states, seeds 34700-34721, **paired** with step 9, not fresh), each seen again after one commanded reorientation to the
next development orientation (O0 → Ry90 → Ry180 → Rx90 → O0), arm A at the same grasp, arm B in the same posture
(a kinematic stand-in for a regrip); same lighting draws (stream [47, s, 11], asserted equal to the step-9 labels);
pose_jitter states get a new cube-in-grip error from stream [47, s, 12]; **lagged exposure** (each camera keeps its
view-1 auto-exposure factor, design Q-AB); 4 renders per state, **88 renders** in one process, ≤ 100, wait while
`MemAvailable` < 5 GB. No fresh states: the remaining 12 renders would give one paired fresh state (≈ 11 renders with
metering), which carries no rate information. **Seeds:** no new seed or block; new stream index 12 on the registered
G5-development seeds 34700-34721 (D49 registry rows "34700-34739 used"); evaluation control N2 uses harness generator
`default_rng([4710, i])` inside the registered harness range 4700-4748.

**Analysis (frozen in `evaluate_step10.py`):** estimator `STEP10 = STEP9` (step-9 settings, unchanged; alias check as
step 9), `FusionConfig(max_unknown=8, min_overlap=9, min_support=2)`. Report per view and fused: identified /
UNKNOWN / confident-wrong with exact 95 % intervals (all; non-bright; per condition); paired view 1 vs fused (both /
fused only / view-1 only / neither); verification decisions; wrong facelets. Negative controls, confident-wrong must be
0 in each: N1 view 1 of state i fused with view 2 of state i+1; N2 a hidden single-layer move between the views (view-2
letters replaced by the moved truth on the read slots); N3 view-2 images read with the view-1 pose (the belief misses
the reorientation). **Success criterion (`PROPOSAL`):** 0 confident-wrong fused states and 0 in N1-N3; fused
identified ≥ view-1 identified on the paired states; the rest reported.

**Result (`DEV`; 88 renders, one process, 91 s, peak RSS 0.89 GB, no memory pause; `results_step10.json`,
`step10_manifest.json`). Paired with step 9 on the same 22 states; development evidence, not held-out:**

| Set | View 1 (step 9, AE) identified [exact 95 %] | View 2 (lagged exposure) | **Fused** | Confident-wrong (V1 / V2 / fused) |
|---|---|---|---|---|
| all (22) | 16 [0.50, 0.89] | 18 [0.60, 0.95] | **22 [0.85, 1.00]** | 0 / 0 / 0 (one-sided upper 0.127) |
| not bright (17) | 14 [0.57, 0.96] | 15 [0.64, 0.99] | **17 [0.80, 1.00]** | 0 / 0 / 0 |
| clean / light_shade / bright / pose_jitter | 6/6, 4/6, 2/5, 4/5 | 6/6, 4/6, 3/5, 5/5 | 6/6, 6/6, 5/5, 5/5 | 0 |

- Paired view 1 vs fused: both 16, fused only 6, view-1 only 0, neither 0. Every pair VERIFIED (overlap 30-38
  facelets, minimum move support 7-13). Fused reasons: all facelets read legal 14, completed by legality 8. Wrong
  facelets: 0/996 (view 1), 0/1,015 (view 2).
- Negative controls: N1 mispaired 22/22 UNKNOWN; N2 hidden layer turn 22/22 UNKNOWN (all INCONSISTENT); N3 view-1
  pose for view 2: 22/22 centre_mismatch → UNKNOWN `view_conflict`. Confident-wrong 0 in each. The pre-stated success
  criterion is met.
- `INFERENCE`: the 6 recovered states were UNKNOWN for identifiability (fingers, back faces, white-sticker gates);
  the second orientation shows the missing stickers. Limits: the reorientation is a kinematic stand-in (same grasp,
  same arm-B posture, same lighting draws), so views share lighting and the regrip's real occlusion pattern is not
  tested; n = 22; the estimator was developed on these scenes; a hidden turn is caught here because the overlap is
  large (30-38) — a carry with less overlap would fall back to `view2_only`.
- Lagged exposure (view 2 reused view 1's auto-exposure factor at the new orientation) gave 18/22 single-view with 0
  confident-wrong: no loss against metering in this paired set (decision E3-3 / brief B2).

### Item 3: G5 pre-registration draft v0

`PHASE_5_G5_PREREGISTRATION_DRAFT_v0.md` (DRAFT v0, NOT IN FORCE; requires G4 sign-off and user decisions): hypotheses H1-H7
mapped to VALIDATION_PLAN G5, stages S1-S4 (S5-S8 listed), state distribution, seeds, camera model and calibration
tolerance, the UNKNOWN contract, statistics, integrity rules (runtime-input table, module boundary, static AST test,
poison test with positive control, record audit), deviations, limitations; 23 placeholders PH-1..PH-23 mapped to the
decision brief ids, plus proposed new ids E3-1 (alias check), E3-2 (fusion), E3-3 (lagged exposure), E3-4 (paired
fused cell in S2).

## Step 11 (2026-12-19): real tour poses, G5 x G6 interface (UNSCORED)

### Item 1: real-pose evaluation harness (rule stated and pushed BEFORE any render of a recording)

`real_pose_eval.py` reads a D50 tour recording (branch `g4-tour-gif`, `make_tour_gif.py record`: `model.mjb` = the
exact stepped model, `qpos.npy` = full qpos every 0.07 s simulated, `labels.json` = executor phase per pose). Rendering
only: saved pose -> `mj_forward` -> render; no physics step, no model change. Rule (`PROPOSAL`, full text in the
script's docstring R1-R6):
- **R1 instants (real regrips):** per handoff k, view 1 = last pose before `H1_k` (`R1_k`) (giver holds alone,
  receiver at pre-grasp), view 2 = last pose of `H6_k` (`R6_k`) (receiver holds alone, giver released and retreated,
  after the 1 s settle; the block must span >= 0.84 s). Recording order; nothing else selected.
- **R2 runtime pose:** the robot's belief from robot joint state and phase only (FK of the holding gripper + in-grip
  estimate, seq_tour's `cube_from_A`/`cube_from_B` convention); custody starts at `H0` from the design setup pose (the
  model's compiled qpos0 core pose, lattice-snapped), passes to B at the end of `H3_k` and to A at the end of `R3_k`.
  The cube's simulated qpos is never an estimator input.
- **R3/R4 pipeline:** four fixed cameras (option B rig), per camera and view a metering frame + `choose_exposure` +
  exposed frame (<= 16 renders per handoff); estimator = step-9 settings + step-10 edge alias check (ALIAS10),
  extended gains, exposure metadata, FK occlusion mask; `fusion.fuse` view 1 -> view 2.
- **R5 ground truth:** own facelet-from-pose mapping (cubie bodies relative to the core, lattice-rounded; undefined
  if any cubie is > 15° off the lattice); identified / UNKNOWN / confident-wrong per view and fused (fused vs view-2
  truth).
- **R6 budget:** <= 60 renders, one process, MemAvailable >= 5 GB before every render; images git-ignored, SHA-256 in
  the results file.
- **Separation (tested, `tests/test_perception_real_pose.py`, 12 tests):** `split_qpos` cuts each pose into robot
  joint state and cube columns; cube columns go only to `TruthModel`, the full pose only to the renderer; static AST
  check of the runtime functions (with a positive control) and a poison test (garbage cube columns leave robot states,
  gripper FK and beliefs bit-identical; a robot-joint change moves the belief). The ground truth is checked against
  `cube_logic` (8 scrambles x 3 whole-cube orientations, 3° cubie noise) and, on the D47 scene model, against the D47
  cubie and sticker label routes.
- Dry run (no render) on the short test recording (`/tmp/rubiknetic_tour_gif_test`, `--stop-after 1`, 469 poses,
  seed 28146): one handoff selected (H, k = 1: view 1 pose 312 `P1_1`, view 2 pose 468 `H6_1`, settle 0.91 s);
  belief pose error 0.07° / 2.5 mm (view 1), 0.23° / 2.5 mm (view 2); truth = solved state at both views (the G4
  tour starts from the home assembly; no turn before the first handoff), lattice deviation <= 0.8°
  (`results_real_pose_tour28146_h1test_dry.json`).

**Plumbing check (`DEV`, after the rule was pushed in `bcf6b3e`; one process, 12 renders, 37 s wall, render median
0.80 s, peak RSS 0.73 GB, no memory pause; `results_real_pose_tour28146_h1test.json`, images git-ignored, SHA-256 in
the file; samples `png/real_pose_tour28146_h1test_02.png`, `_10.png`). n = 1 handoff: no rate is claimed.**

| | View 1 (A holds, B at pre-grasp) | View 2 (B holds, A retreated) | Fused |
|---|---|---|---|
| outcome | identified (`completed_by_legality`) | UNKNOWN (`too_many_unknown`, 10 unread) | **identified** (`completed_by_legality`, 2 unread) |
| unread facelets | 7 (FK occlusion mask 5, unseen 2) | 10 (FK occlusion mask 8, unseen 2) | 2 |
| wrong facelets / read | 0 / 47 | 0 / 44 | - |
| exposure factors az60 / az270 / az240 / low | 1.0 / 0.72 / 1.0 / 1.0 | 0.81 / 0.72 / 0.40 / 1.0 | - |
| camera faults | none | none | VERIFIED: overlap 35, min move support 5 (R2) |

- `FACT` (this run): the harness runs end to end on real tour poses: belief from FK, metering + exposed frames,
  the edge alias check faults no camera, the FK occlusion mask removes the fingers of the real grasps, and fusion
  over a real A->B regrip turns a view-2 UNKNOWN into a verified KNOWN with 0 wrong facelets.
- `INFERENCE` / limits: one handoff, and the state is the solved home assembly (the G4 tour starts solved; no turn
  happens before the first handoff), so colour reading is easy and legality completion of a solved cube is not a
  hard case; the cube orientation does not change across a handoff, so the two views share the camera geometry and
  differ only in the gripper occlusion pattern (the real regrip pattern that step 10 could not test). The belief
  pose error (2.5 mm, mainly 2.3 mm in z) is inside the alignment range here.
- After the full D50 recording exists (G4 pilot finished; recording to `/tmp/rubiknetic_tour_gif` by default), run in
  WSL from the worktree root, one process at a time, each only when `free -g` shows >= 5 GB available:
  ```
  PYTHONPATH=src OMP_NUM_THREADS=1 python -B experiments/D47_g5_perception/real_pose_eval.py /tmp/rubiknetic_tour_gif --name tour28146_full --dry-run
  LP_NUM_THREADS=1 MUJOCO_GL=egl OMP_NUM_THREADS=1 PYTHONPATH=src python -B experiments/D47_g5_perception/real_pose_eval.py /tmp/rubiknetic_tour_gif --name tour28146_full_s0 --max-renders 60 --start-handoff 0
  # next shard: K = sum of "n_handoffs_used" of the earlier shards (3-4 handoffs per 60-render process)
  LP_NUM_THREADS=1 MUJOCO_GL=egl OMP_NUM_THREADS=1 PYTHONPATH=src python -B experiments/D47_g5_perception/real_pose_eval.py /tmp/rubiknetic_tour_gif --name tour28146_full_s1 --max-renders 60 --start-handoff K
  ```
  `--start-handoff` (added after the plumbing run) only skips eligible handoffs already done by an earlier process;
  it does not change R1-R6.

### Item 2: G5 x G6 interface (`perception/g6_adapter.py`; `PROPOSAL`)

The G6 offline tools (branch `g6-offline-tools`, `src/rubiknetic/g6/cube.py`, `recolour.py`, read there at
`3e8eb12`, never imported here) take cube states as cubie records `{cp, co, ep, eo}` and facelets in the
`cube_solve.facelets` (Kociemba URFDLB) layout, and under recolouring (D48 D-3 a) decide colour-solved from the
physical state P as X * P == identity. Because the camera sees the physical colours, a G5 KNOWN reading is P.
- `from_reading` (Estimate or FusedReading) -> `G6StateInput`: cubie record (via the independent validator), the
  G6-layout facelet string (own copy of the order, `G6_FACELET_ORDER`), status, reason, source;
  `recoloured_logical_state(inp, X)` -> L = X * P and colour-solved; `solve_gate` -> SOLVE / STOP.
- **UNKNOWN contract (U1-U3):** only label KNOWN with a full 54-letter legal state passes; the adapter never
  completes, guesses or repairs (an UNKNOWN reading with one unread facelet and a unique completion stays UNKNOWN);
  UNKNOWN -> None in the G6 state fields (G6's own parser: "state unknown"; `recolour_record` -> NOT_CHECKABLE), solve
  gate STOP, `require_known` raises. An UNKNOWN reading stops a solve; it is never guessed.
- Tests (`tests/test_perception_g6_adapter.py`, 8): own order = the fixture's G6 order = `cube_solve` layout; 12
  fixture cases (G6 `state_record`, `cubie_to_facelets`, `recolour_record` incl. 4 COLOUR_SOLVED and the
  None -> NOT_CHECKABLE case) reproduced exactly from perception-order readings; never-guess cases; illegal KNOWN
  state rejected; a fusion conflict reaches G6 as UNKNOWN; the plumbing run's fused reading converts to the solved
  record. The fixture generator ran in the G6 worktree's environment from a scratch script; its source is embedded
  in the fixture (no cross-branch import in committed code).

### Item 3: documents

Decision brief §E3 (E3-1..E3-4 from step 10, new E3-5 runtime pose source, E3-6 G6 UNKNOWN contract, E3-7
recorded-tour re-rendering as an S3 element); pre-registration draft v0 "v0.1 notes" (change log only, v0 text
unchanged).

## Step 12 (2026-12-19): camera sensor noise on the existing renders, S2 budget (UNSCORED)

### Item 1: sensor model (PH-1) and the full pipeline under noise (`evaluate_noise.py`, rule N0-N6)

Order (`FACT`, git): sensor model, rule N0-N6, harness and 9 tests committed and pushed in `da8da56` **before** any
noisy evaluation (one disclosed exception, rule N6: a timing probe with plain Gaussian σ = 2 DN on one state). No
render, no physics step, no setting changed; the robot model is built in memory for FK only (as in every earlier
evaluation script); the real-pose part loads the recorded `model.mjb`.

**Model (`sensor_noise.py`; simulator side, the estimator never imports it).** EMVA 1288 linear camera model
(`FACT`, Release 4.0 Linear, 16 June 2021, eqs. 5, 13, 14, 66-68, read at
https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf on 2026-12-19): rendered DN -> mean electrons
(255 DN = full scale) -> Poisson shot noise -> + read noise σ_d -> fixed-pattern DSNU / PRNU per camera -> well clip ->
x K -> white balance -> optional Bayer RGGB + bilinear demosaic -> + uncorrected dark offset -> round, clip to 8 bit
(no JPEG). A shorter auto-exposure gives proportionally fewer DN, hence fewer electrons and relatively more shot noise.
Parameters (sources read 2026-12-19; URLs in `sensor_noise.SOURCES`):

| Level | Full scale (e-) | σ_d (e-) | PRNU / DSNU | Gain | Colour | Offset / blur | Source / status |
|---|---|---|---|---|---|---|---|
| low | 11,085 | 2.16 | 0.69 % / 0.34 e- | 0 dB | 3 independent channels, equal QE | 0 / none | FLIR BFS-U3-50S5 mono (IMX264) EMVA page; Matrix Vision BVS CA-BN4-0246ZC EMVA data sheet (IMX530) |
| nominal | 9,503 | 2.20 | 0.74 % / 0.36 e- | 0 dB | **Bayer RGGB + bilinear demosaic**, QE R/G/B 0.769 / 1 / 0.821 + white balance | 1 DN / σ 0.5 px | same data sheets + FLIR BFS-U3-50S5 colour QE (45.52 / 59.20 / 48.62 %); offset and blur `ASSUMPTION` |
| pessimistic | 9,503 / 4 | 2.20 | 1.48 % / 0.36 e- | +12 dB | as nominal | 3 DN / σ 1.0 px | gain, doubled PRNU, offset, blur `ASSUMPTION` |
| stress (diagnostic) | 9,503 / 16 | 2.20 | 1.48 % / 0.36 e- | +24 dB | as nominal | 3 DN / σ 1.5 px | `ASSUMPTION`, no pass line |

`ASSUMPTION`s A-N1..A-N7 (`sensor_noise.ASSUMPTIONS`): one output pixel = one photosite (no binning; conservative);
render linear in irradiance; clipped render pixels stay clipped; no dark current; read noise in e- unchanged with
gain; offset / blur / doubled PRNU are judgement values. Corroboration: FLIR BFS-U3-122S6 (IMX304) 2.23-2.28 e-,
10,917-10,951 e-.

**Results (`DEV`; existing development images; 3 noise seeds per level, pooled n = states x seeds: noise
realisations of the same states, not independent states; exact 95 % intervals; `results_noise.json`):**

| Cell (states) | none | low | nominal | pessimistic | stress | confident-wrong (every level) |
|---|---|---|---|---|---|---|
| AE single view, step 9 + step 8 (26) | 19/26 [0.52, 0.88] | 57/78 [0.62, 0.83] | **0/78** [0, 0.046] | 0/78 | 0/78 | **0** (one-sided upper 0.038 per level) |
| step-10 view 2, lagged exposure (22) | 18/22 | 54/66 | 0/66 | 0/66 | 0/66 | 0 |
| **fused, step 10 (22)** | 22/22 [0.85, 1] | 66/66 [0.95, 1] | **35/66** [0.40, 0.65] (seeds 11, 11, 13) | 0/66 | 0/66 | **0** (upper 0.044) |
| fixed exposure: tuned, 5A, 6F, 7F (33) | 23/33 [0.51, 0.84] | 69/99 [0.60, 0.79] | 0/99 [0, 0.037] | 0/99 | 0/99 | 0 (upper 0.030) |
| bumped camera 5C, 6G (6) | 1/6 | 3/18 | 0/18 | 0/18 | 0/18 | 0 |
| negative controls N1-N3 (66 per seed) | 0 KNOWN | 0 KNOWN (198) | 0 KNOWN (198) | 0 KNOWN (198) | 0 KNOWN (198) | 0 (upper 0.015) |
| real-pose handoff: view 1 / view 2 / fused | id / UNK / id | 3/3 / 0/3 / 3/3 | 0/3 / 0/3 / 0/3 (`reorient_unverified`) | 0 | 0 | 0 |
| wrong facelets / read facelets (every truth-bearing read, 2,418 estimates in total) | 0 / 3,937 | 0 / 11,785 | **2 / 8,022** (tuned s6, seeds 0 and 1, 1 of 28 each; both states UNKNOWN) | 0 / 5,336 | 1 / 2,802 (UNKNOWN state) | |
| misaligned layers 5B, 7M (8): KNOWN of a non-lattice cube | 1 (5° layer, flagged by the layer test) | 3 (all flagged) | 0 | 0 | 0 | |
| layer test: true layer flagged / false flags on 13 negatives | 8/8 / 0 | 24/24 / 0 | 19/24 / 0 | 18/24 / 0 | 18/24 / 0 | no KNOWN-and-unflagged case |

- **Safety claim S-N (rule N5): HOLDS.** 0 confident-wrong states at low, nominal and pessimistic (and stress) in
  every seed and every set, including fused, N1-N3 and bumped cameras; 3 confident wrong facelets in total, all in
  states the estimator reported UNKNOWN.
- **Degradation: severe from nominal upward.** The low level reproduces the noiseless outcome state for state (paired
  lost 0, gained 0 in every set). At nominal no single view is identified in any set; fusion keeps 35/66. The cause
  is identifiability, not misreading: the UNKNOWN reason is `too_many_unknown` in 66/66 battery reads (unread
  "unseen" facelets per battery read 3.1 none -> 14.9 nominal -> 20.7 pessimistic), plus camera faults on unperturbed
  cameras (nominal: 17 `alignment_alias` + 5 `poor_alignment` in 264 battery camera images; none at low or noiseless):
  the step-10 A1 criterion (0 false faults at exact calibration) does not hold under nominal noise.
- Auto-exposure under noise: decisions mostly unchanged (battery, nominal: 199 reduce as rendered, 59 keep, 4
  flip_reduce, 2 flip_keep); among unchanged "reduce" decisions the relative change of e has median 0 at low and nominal (max 0.26 low, 0.53 nominal; the rendered e_r is read, rule N3).

**Diagnostic RCA (`noise_rca.py`, written after seeing the results, so post hoc; 22 battery states, seed 0,
nominal keys; `results_noise_rca.json`):**

| Variant (one component changed from nominal) | identified | sticker gate codes (front, in frame, unoccluded): ok / nonuniform / ring |
|---|---|---|
| nominal | 0/22 | 1,031 / 436 / 161 |
| no Bayer | 7/22 | 1,393 / 119 / 116 |
| no blur | 0/22 | 1,087 / 400 / 141 |
| no offset | 0/22 | 1,038 / 442 / 148 |
| temporal noise only (shot + read at nominal well, no Bayer / blur / offset / pattern / QE) | **15/22** | 1,520 / 10 / 98 |
| optics only (Bayer + blur + offset, no temporal noise) | **0/22** | 1,049 / 410 / 169 |
| low | 16/22 | 1,519 / 10 / 99 |

- `INFERENCE`: photon shot and read noise of a 9.5-11 ke- sensor cost almost nothing (15/22 vs 16/22). The
  dominant loss is the **colour-filter mosaic with bilinear demosaicking**: even without temporal noise it makes the
  estimator's patch-uniformity gate (`max_chroma_mad` 0.04, tuned on full-RGB noiseless renders) reject ≈ 25 % of
  readable stickers (nonuniform 10 -> 410) and pushes the ring gate up; removing the mosaic alone recovers 7/22, the
  rest (blur, offset, PRNU, white-balance gain) is not separated further here. The gates' thresholds are not
  noise-aware.
- Limits: development states and images only (not held out); the sensor parameters are generic data-sheet values,
  not the rig's camera; Bayer at the output resolution (no binning) is conservative; bilinear demosaicking is the
  simplest ISP (cameras often use better ones); lagged view-2 exposure keeps the rendered frames (flips in view 1
  counted, not re-rendered); compute: A 96 min, R 16 min, X 87 min, RCA 24 min (one process at a time after the
  first 8 minutes; peak RSS 1.56-1.73 GB per process, above the 1.5 GB guidance that arrived while A was running).

### Item 2: S2 budget

`S2_BUDGET.md`: ≈ 2,100 renders and ≈ 470 estimates, ≈ 2.2-2.4 h at one process for S2 (100 non-bright + 30 bright +
20 bumps + paired fused cell metered + one real-pose tour); estimation dominates (FK occlusion test).

## Step 13 (2026-12-19): estimator revision for colour-camera images (DEVELOPMENT; UNSCORED)

Brief item E4-2 carried out as a **development step only**. The user's decisions **E4-1** (where the sensor model is
used / which design camera) and **E4-2** (whether the gates are revised before S2) stay **open**: nothing here adopts a
design camera, freezes a setting for S2, or is held-out evidence.

### Item 1: development protocol (committed and pushed first, `e32ff89`, before any gate change)

`noise_dev.py` docstring D0-D6 (`PROPOSAL`): tuning set = the 22 step-9 battery states, view 1 with AE, noise seed 0
(levels none / low / nominal / pessimistic; stress diagnostic only); everything else (seeds 1-2, step 8, step 10 /
fused, fixed-exposure, fault and layer sets, real pose, N1-N3) only in the final check. Allowed changes: patch
extraction, uniformity thresholds scaled by the EMVA-predicted noise (data-sheet constants, ONE config for every
level), alias check, numpy demosaic in the estimator. Frozen: tau_facelet, max_unknown, colour model, completion,
centre / blank checks, FK mask, ring thresholds, min_intensity, camera-fault rules, fusion, layer test, AE, the sensor
model. Targets T1-T7 (T1 hard: 0 confident-wrong everywhere). Final check D6 = rule N0-N6 re-run unchanged with only
the estimator config replaced (`D47_PIPELINE=step13`, result files `results_noise13*.json`; step-12 files untouched).
D0 discloses one pre-protocol diagnostic (thin-sticker table).

### Item 2: factor breakdown of the nominal loss (`noise_dev.py factors step12`; step-12 estimator, before any change)

Tuning set (22 battery states, AE view 1, seed 0, nominal keys); one component changed at a time
(`results_noise_dev_factors_step12.json`, `noise_dev_factors_step12.log`; six rows reused from `results_noise_rca.json`,
same keys and code). Sticker gate codes: front-facing, in-frame, unoccluded stickers summed over 4 cameras x 22 states.

| Variant | identified | ok / nonuniform / ring |
|---|---|---|
| nominal (step 12) | 0/22 | 1,031 / 436 / 161 |
| temporal noise only (shot + read) | 15/22 | 1,520 / 10 / 98 |
| low (reference) | 16/22 | 1,519 / 10 / 99 |
| temporal + Bayer RGGB / bilinear demosaic | **0/22** | 1,100 / 403 / 125 |
| temporal + blur σ 0.5 px | **7/22** | 1,386 / 130 / 112 |
| temporal + dark offset 1 DN | 13/22 | 1,514 / 9 / 105 |
| temporal + fixed pattern (PRNU 0.74 %, DSNU 0.36 e-) | 15/22 | 1,520 / 8 / 100 |
| temporal + QE ratios + white balance | 15/22 | 1,523 / 7 / 98 |
| nominal - Bayer | 7/22 | 1,393 / 119 / 116 |
| nominal - blur | 0/22 | 1,087 / 400 / 141 |
| nominal - offset | 0/22 | 1,038 / 442 / 148 |
| nominal - fixed pattern | 0/22 | 1,033 / 425 / 170 |
| nominal - QE / white balance | 0/22 | 1,037 / 426 / 165 |
| nominal - temporal noise | 0/22 | 1,049 / 410 / 169 |

`FACT` (tuning set): the Bayer mosaic with bilinear demosaicking alone costs all 15 states that temporal noise leaves;
the 0.5 px blur alone costs 8; the 1 DN offset 2; fixed-pattern noise and QE / white balance 0. The effects are not
additive (Bayer or blur alone is enough to lose most states; removing either one from nominal leaves the other).
`INFERENCE` (D0 table): both act through thin (2-4 px, grazing) stickers, whose 5 x 5 patch then straddles the
sticker edge in the demosaicked / blurred image.

### Item 3: estimator revision (`perception/estimator.py`; new `EstimatorConfig` fields, all OFF by default)

Every earlier config, frozen setting and test is unchanged (`EstimatorConfig()` defaults; step-12 `CFG12` asserted
unchanged by a test). Step-13 config `evaluate_noise.STEP13` = tuning candidate c8, set and pushed (`6aa67b5`) before
the final check:

- **Colour-filter-aware reading** (`cfa="RGGB"`, `cfa_read`): a demosaicked colour image keeps each photosite's
  measured value at its own site and interpolates the other two channels from neighbours, which mixes a thin sticker
  with its black border. Each channel of a sample point is now read at a photosite of that colour in the point's
  3 x 3 neighbourhood, never nearer to the sticker edge than the step-12 pixel unless both are >= 1.5 px inside
  (`cfa_rule="own"`); ring points likewise outside every sticker and never nearer to the sticker or the cubie-face edge
  (`cfa_ring_both`). Only measured values are read. The CFA phase is camera metadata (pixel format), like the
  intrinsics (`ASSUMPTION`: the camera's demosaicker preserves photosite values, true for bilinear and most others).
- **Clean subsets** (`cfa_clean_px=1.0`, `cfa_ring_clean_px=1.0`): if >= 3 sample points (ring points) were read
  only from photosites >= 1 px inside the sticker (outside every sticker), the uniformity (ring) test and the colour
  use those points only (blur at the edge of thin stickers); otherwise all points, as before.
- **Noise-scaled uniformity thresholds** (`noise_nsig=2`, `noise_mad`): threshold = sqrt(base^2 + (2 x MAD
  predicted by the EMVA 1288 temporal variance wb K y + (wb K sigma_d)^2 + 1/12 of the patch median)^2) with the
  nominal data-sheet constants at 0 dB (K = 255 / 9,503 DN/e-, sigma_d 2.2 e-, wb = 1 / QE). One config for every
  level; the estimator is not told the level or the gain.
- **Alias check** (`align_alias_strict_gates`): the edge alias test counts edge stickers with the un-loosened gates
  (no noise scaling, no ring subset; CFA reading kept): with the looser gates more mis-aligned edge stickers passed
  and the test faulted unperturbed cameras (c7: 4 alias faults at nominal, 1 at none on the tuning set; c8: 0). The
  margin itself is unchanged: on the tuning set the false alias faults came from the gates (A and B counts), not from
  the margin, so a noise-scaled margin was not needed and not tried (`INFERENCE`).
- Unchanged (protocol D3): tau_facelet, max_unknown, colour model, completion, centre / blank checks, FK mask, ring
  thresholds, min_intensity, camera-fault rules (at_bound, poor_alignment floor, drop), fusion, layer test, AE.

Tuning record (protocol D5; tuning set only; `noise_dev.CANDIDATES`, `results_noise_dev_level_*.json`):

| Candidate | none | nominal | pessimistic | nominal ok / nonuniform / ring | nominal camera faults (88 images) |
|---|---|---|---|---|---|
| step 12 | 16/22 | 0/22 | 0/22 | 1,031 / 436 / 161 | (step-12 run, 3 seeds: 17 alias + 5 poor in 264) |
| c1 first CFA reading | 9/22 | 2/22 | - | 1,313 / 105 / 210 | alias 1, poor 2 |
| c2 nearest photosite >= 0.75 px | 15/22 | 2/22 | - | 1,308 / 126 / 194 | alias 1, poor 2 |
| c3 rule "own", 1.5 px | 15/22 | 1/22 | 0/22 | 1,308 / 133 / 187 | alias 2, poor 2 |
| c4 c3 + noise thresholds | 15/22 | 4/22 | 0/22 | 1,344 / 91 / 193 | alias 2, poor 2 |
| c5 c3 + clean sticker subset | 15/22 | 5/22 | 0/22 | 1,350 / 88 / 190 | alias 2, poor 2 |
| c6 c5 + ring rule on cubie edge | 15/22 | 9/22 | - | 1,330 / 89 / 209 | poor 2 |
| c7 c6 + noise thresholds + ring subset | 16/22 | 8/22 | 0/22 | 1,367 / 73 / 188 | alias 4, poor 2 (none: alias 1) |
| **c8 c7 + alias test on strict gates** | **16/22** | **9/22** | - | 1,367 / 72 / 189 | poor 2 |

0 wrong facelets in every tuning row except c1 none (1 of 970). Pessimistic stays 0/22 on the tuning set (c7: 17
poor_alignment faults in 88 images; the poor_alignment floor is frozen by the protocol; the 1 px blur and +12 dB gain
leave too few readable stickers). Compute: the four parallel dev processes of c3-c6 (~1 GB each) broke the
coordinator's memory rule; from then on one process at a time with >= 5 GB available checked first.

### Item 4: final check D6, rule N0-N6 re-run unchanged (`D47_PIPELINE=step13`; `results_noise13.json`, shards `results_noise13_{A,R,X}*.json`, `evaluate_noise13.log`)

Same material, levels, seeds, noise keys, tallies and intervals as step 12 (2,418 estimates); only the estimator config
replaced (step-12 files untouched). `DEV`; pooled n = states x seeds (noise realisations of the same states); exact
95 % intervals. Step 12 -> **step 13**:

| Cell (states) | none | low | nominal | pessimistic | stress |
|---|---|---|---|---|---|
| AE single view, step 9 + step 8 (26) | 19/26 [0.52, 0.88] -> **16/26** [0.41, 0.80] | 57/78 [0.62, 0.83] -> **48/78** [0.50, 0.72] | 0/78 [0, 0.046] -> **25/78** [0.22, 0.44] | 0/78 -> 0/78 | 0/78 -> 0/78 |
| of which step 9 battery (22) | 16 -> 16 | 48/66 -> 45/66 | 0/66 -> 25/66 [0.26, 0.51] (seeds 9, 9, 7) | 0 -> 0 | 0 -> 0 |
| of which step 8 (4) | 3/4 -> 0/4 | 9/12 -> 3/12 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| step-10 view 2 (22) | 18/22 -> 15/22 [0.45, 0.86] | 54/66 -> 51/66 [0.65, 0.87] | 0/66 -> **28/66** [0.30, 0.55] | 0 -> 0 | 0 -> 0 |
| **fused, step 10 (22)** | 22/22 -> 22/22 [0.85, 1] | 66/66 -> 65/66 [0.92, 1.00] | 35/66 [0.40, 0.65] -> **63/66** [0.87, 0.99] (seeds 21, 21, 21) | 0/66 -> 0/66 [0, 0.054] | 0 -> 0 |
| fixed exposure: tuned, 5A, 6F, 7F (33) | 23/33 -> 23/33 [0.51, 0.84] | 69/99 -> 65/99 [0.55, 0.75] | 0/99 [0, 0.037] -> **40/99** [0.31, 0.51] | 0/99 -> 0/99 | 0 -> 0 |
| bumped camera 5C, 6G (6) | 1/6 -> 0/6 | 3/18 -> 0/18 | 0/18 -> 0/18 | 0 -> 0 | 0 -> 0 |
| negative controls N1-N3 (66 per seed) | 0 -> 0 KNOWN | 0 -> 0 (198) | 0 -> 0 (198) | 0 -> 0 | 0 -> 0 |
| real-pose handoff: view 1 / view 2 / fused | id / UNK / id -> same | 3/3 / 0/3 / 3/3 -> same | 0/3 / 0/3 / 0/3 -> **3/3 / 0/3 / 3/3** | 0 -> 0 | 0 -> 0 |
| **confident-wrong states** | 0 -> **0** | 0 -> **0** | 0 -> **0** | 0 -> **0** | 0 -> **0** |
| wrong / read facelets, all truth-bearing reads | 0/3,937 -> 0/3,864 | 0/11,785 -> 1/11,591 | 2/8,022 -> 0/10,859 | 0/5,336 -> 0/6,901 | 1/2,802 -> 4/3,119 |
| camera faults, unperturbed step-9 cameras (88 per seed) | 0 -> 0 | 0 -> 0 | 22 (6, 10, 6) -> **7 (2, 2, 3)**: alias 17 -> 2, poor 5 -> 5 | 65 -> 61 | 116 -> 135 |
| camera faults, unperturbed step-10 view-2 cameras | 0 -> 1 alias | 0 -> 0 | 26 (9, 9, 8) -> 16 (6, 5, 5): alias 11 -> 1, poor 15 -> 15 | 80 -> 64 | 115 -> 129 |
| misaligned layers 5B, 7M: KNOWN of a non-lattice cube | 1 -> 1 | 3 -> 3 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| layer test: flagged / false flags | 8/8 / 0 (identical) | 24/24 / 0 (identical) | 19/24 / 0 (identical) | 18/24 / 0 | 18/24 / 0 |

Confident-wrong one-sided 95 % upper bounds per level are unchanged (AE single view 0.038 at 78; fused 0.044; fixed
exposure 0.030; N1-N3 0.015). Every wrong facelet is in a state the estimator reported UNKNOWN. The layer test
(`hypothesis.layer_offsets`) does not use the patch gates, so its results are identical by construction. (The
`paired_lost` / `paired_gained` counters in the file compare each level with the same estimator's noiseless result,
as in step 12, not step 13 with step 12; at nominal every step-13 identification is a gain over step 12, which had
none.)

Targets (protocol D4; judged on D6; not changed after D6 was seen):

| Target | Result |
|---|---|
| T1 (hard) 0 confident-wrong everywhere | **met** (0 in 2,418 estimates; S-N holds) |
| T2 none / low not below step 12 by > 1 state per seed | **not met**: AE single view none 19 -> 16 (step 8: 3 -> 0; one seed), low 57 -> 48 (per seed 19 -> 17 / 15 / 16; step 8: 9 -> 3); view 2 none 18 -> 15; fixed exposure low 69 -> 65 (per seed -1, -1, -2). Fused none 22/22 and fixed exposure none 23/33 unchanged; fused low 65/66 |
| T3 nominal: AE >= 29/78; fixed >= 35/99; fused >= 55/66 | **partly met**: AE 25/78 (not met); fixed exposure 40/99 (met); fused 63/66 (met) |
| T4 pessimistic AE >= 15/78 | **not met** (0/78; poor_alignment floor, frozen) |
| T5 step-9 unperturbed faults: 0 at none / low; <= 2 per seed nominal | **not met by 1**: none 0, low 0, nominal 2 / 2 / 3 (step 12: 6 / 10 / 6); alias 17 -> 2 |
| T6 bumped cameras still faulted / UNKNOWN; layer test | **met** (0/24 identified, 0 confident-wrong; layer test identical, 0 false flags) |
| T7 tests | **met**: 13 new tests (`tests/test_perception_step13.py`); full perception suite 180 tests, exit 0 (one process, peak RSS 0.53 GB) |

`INFERENCE` (post hoc; not tuned on): the none / low losses are 1-2 extra unread facelets per read that push a state
past the ambiguity / `too_many_unknown` limit (step 8 none: 8, 7, 10, 9 -> 9, 8, 12, 11 unread). For an ideal or
3-channel image the colour-filter-aware reading uses 1 of 3 measured channels per photosite and a shifted, smaller
patch, i.e. it throws information away; the single config for every level (protocol D3) was a deliberate choice, and
its cost lands exactly on the 3-channel levels. `PROPOSAL` (not run): select the reading from the camera's pixel
format (Bayer -> step 13 reading; 3-channel / binned -> step 12 reading), which is camera metadata like the
intrinsics; this would be checked by a new pre-stated run, not by combining the two tables.

- Compute: R 13 min (peak RSS **1.57 GB, above the 1.5 GB cap**; part R was not split; step 12's R was 1.56 GB),
  A 116 min in 4 level shards (peak 1.20 GB each), X 78 min in 4 shards (peak 1.15 GB); one process at a time, >= 8 GB
  available at every start; total 3.6 h.
- Limits: development material only (D6 used seeds and sets not looked at while tuning, but they are development
  images); single sensor model with generic data-sheet constants, bilinear demosaic (the CFA reading assumes the ISP
  keeps the measured photosite values; a demosaicker that smooths them would not be helped); the noise threshold
  constants are the nominal camera's at 0 dB (at +12 dB the predicted noise is underestimated by design); pessimistic
  is limited by the frozen `poor_alignment` floor, not by the sticker gates.

### Item 5: documents

Brief §E4 (step-13 evidence; E4-1 and E4-2 remain the user's decisions) and pre-registration v0.1 notes 12-14 updated.

## Step 14 (2026-12-20): reading selected from the camera's declared pixel format (DEVELOPMENT; UNSCORED)

Tests the step-13 `PROPOSAL`. **The hypothesis was formed after seeing the step-13 final check** (post-hoc
`INFERENCE`: on 3-channel images the colour-filter-aware reading discards information). E4-1 and E4-2 stay the user's
decisions; nothing here adopts a design camera or freezes a setting for S2.

### Item 1: protocol (committed and pushed first, `ba73030`, 2026-12-20 05:10 UTC, before any code change or run)

`evaluate_noise.py` comment block P0-P4 (`PROPOSAL`). The change, with no free parameter and no tuning: new `EstimatorConfig` field
`cfa_by_pixel_format` (default False). When it is True, the config is resolved per image source from the camera's
**declared** pixel format only (`estimator.config_for_pixel_format(cfg, pixel_format)`; camera metadata like the
intrinsics, never image content): `BayerRG8` -> `cfa="RGGB"` (step-13 reading); `RGB8` -> `cfa=""` (step-12
full-pixel reading; the cfa sub-options are inert without it); any other or missing format -> error. `estimate`
refuses an unresolved config. Everything else of the step-13 config applies to every format (noise-scaled uniformity
thresholds, alias test on strict gates). `STEP14 = STEP13 + cfa_by_pixel_format=True`. Harness declaration (from the
run's sensor configuration): none and low -> `RGB8`; nominal, pessimistic, stress (`bayer=True`) -> `BayerRG8`.
Frozen gates: as step-13 protocol D3. Re-check: rule N0-N6 unchanged, `D47_PIPELINE=step14`, suffix `14`. Stated
in advance (`INFERENCE`): the Bayer levels get exactly `CFG13` and must reproduce step 13 row for row. none and low
differ from step 12 by the noise thresholds and the strict alias gates, so neither earlier table fixes their result.

### Item 2: implementation (`15ee7ac`, before any run)

`estimator.py`: field, `PIXEL_FORMAT_CFA`, `config_for_pixel_format`, guard in `estimate`. `evaluate_noise.py`:
`pixel_format(level)`, per-run `Noise.ecfg`, resolved config passed to every estimate (real pose: per-run
`Pipeline.cfg`). `tests/test_perception_step14.py` (7 tests): default off / format ignored; Bayer vs RGB8 configs
differ only in `cfa`; unknown or missing format refused; resolver signature (config, format) only; `estimate` refuses
an unresolved config; RGB8- and Bayer-resolved estimates equal the explicit configs; harness `CFG14` resolves to
`CFG13` for Bayer and to `CFG13` with `cfa=""` for RGB8. Perception suite **187 tests, exit 0** (5.4 min, peak RSS
0.73 GB).

### Item 3: re-check, rule N0-N6 unchanged (`results_noise14.json`, shards `results_noise14_{A,R,X}_<levels>.json`, `evaluate_noise14.log`)

Same material, levels, seeds, keys, tallies and intervals as steps 12 and 13 (2,418 estimates). `DEV`. Pooled
n = states x seeds (noise realisations of the same states). Step 12 / step 13 -> **step 14**:

| Cell (states) | none | low | nominal | pessimistic | stress |
|---|---|---|---|---|---|
| AE single view, step 9 + step 8 (26) | 19 / 16 -> **19/26** | 57 / 48 -> **57/78** (19, 19, 19) | 0 / 25 -> **25/78** | 0 / 0 -> 0/78 | 0 / 0 -> 0/78 |
| of which step 8 (4) | 3 / 0 -> **3/4** | 9 / 3 -> **9/12** | 0 / 0 -> 0 | 0 -> 0 | 0 -> 0 |
| step-10 view 2 (22) | 18 / 15 -> **18/22** | 54 / 51 -> **54/66** | 0 / 28 -> **28/66** | 0 -> 0 | 0 -> 0 |
| **fused, step 10 (22)** | 22 / 22 -> **22/22** | 66 / 65 -> **66/66** | 35 / 63 -> **63/66** (21, 21, 21) | 0 -> 0/66 | 0 -> 0 |
| fixed exposure (33) | 23 / 23 -> **23/33** | 69 / 65 -> **69/99** | 0 / 40 -> **40/99** | 0 -> 0 | 0 -> 0 |
| bumped camera 5C, 6G (6) | 1 / 0 -> 1/6 | 3 / 0 -> 3/18 | 0 -> 0 | 0 -> 0 | 0 -> 0 |
| negative controls N1-N3 | 0 KNOWN | 0 KNOWN (198) | 0 KNOWN (198) | 0 | 0 |
| real-pose handoff view 1 / view 2 / fused | id / UNK / id | 3/3 / 0/3 / 3/3 | 3/3 / 0/3 / 3/3 | 0 | 0 |
| **confident-wrong states** | **0** | **0** | **0** | **0** | **0** |
| wrong / read facelets | 0 / 3,937 | 0 / 11,802 | 0 / 10,859 | 0 / 6,901 | 4 / 3,119 (UNKNOWN states) |
| alias faults, unperturbed step-9 cameras, per seed | 0 | 0, 0, 0 | 0, 1, 1 (all faults 2, 2, 3) | as step 13 | as step 13 |
| layer test flagged / false flags | 8/8 / 0 | 24/24 / 0 | 19/24 / 0 | 18/24 / 0 | 18/24 / 0 |

`FACT`:
- **none / low:** every one of the 744 rows (every set, seed and control) has the same outcome as step 12 (lost 0,
  gained 0). 726 rows are identical to step 12 field for field. The other 18 differ only in the unread-facelet
  counts: the noise-scaled thresholds read a few more facelets (low: 11,802 vs 11,785 read, 0 wrong). Step-10
  view-2 alias faults at none: step 13 had 1, step 14 has 0.
- **Bayer levels:** every nominal / pessimistic / stress row is identical to step 13, as predicted (nominal 558/558).

Targets (protocol P4; judged on this run; not changed after it was seen):

| Target | Result |
|---|---|
| T1 (hard) 0 confident-wrong everywhere | **met** (0 in 2,418 estimates) |
| T2' none / low per seed not worse than step 12 (AE single view, view 2, fixed exposure, fused) | **met**: equal in every cell and seed (AE 19 per seed, step 8 3 per seed, view 2 18, fixed 23, fused 22) |
| T3' nominal not below step 13 | **met** (equal: fused 63/66, AE 25/78, fixed exposure 40/99) |
| T4 pessimistic (reported only) | 0/78 as step 13; the original T4 (>= 15/78) **stays missed** (frozen `poor_alignment` floor) |
| T5' alias faults, unperturbed step-9 cameras: 0 at none / low, <= 2 per seed nominal | **met** (0; 0, 0, 0; 0, 1, 1). This target was set after step 13, where nominal already met it. The original T5 (all camera faults <= 2 per seed nominal) **stays missed by 1** (2, 2, 3; the extra faults are `poor_alignment`) |
| T6 bumped cameras / layer test | **met** (bumped 0 confident-wrong; layer test identical to steps 12 and 13, no KNOWN-and-unflagged case, 0 false flags) |
| T7 tests | **met** (7 new tests; 187 pass) |

By the protocol's success rule (T1, T2', T3', T5', T6, T7 met) the step-14 config is **supported** as the
development candidate for E4-2, subject to the user's E4-1 / E4-2 decisions. `INFERENCE`: the none / low losses of
step 13 came from the colour-filter-aware reading alone. On 3-channel images the noise-scaled thresholds and the
strict alias test change no outcome. Limits:
- Development material only, so this is not held-out evidence.
- The hypothesis came after step-13 results, and the result is partly determined by construction (Bayer levels =
  step 13).
- What it shows: the format switch restores step 12 on 3-channel images without costing the Bayer gain. Pessimistic
  is still 0, and A1 (0 false camera faults at nominal) still does not hold (`poor_alignment` 5 in 264).
- The format declaration is trusted metadata. A wrongly declared format would select the wrong reading. The estimator
  refuses a missing format but cannot detect a wrong one (`ASSUMPTION`: the camera driver reports its pixel format
  correctly).

Compute: 12 level shards, one process at a time, 9-13 GB available at every start (no wait needed). Peak RSS per
process 1.05-1.24 GB (all below 1.5 GB). Total 178 min (05:18-08:16 UTC; A 30 / 32 / 21 / 15 min, X 24 / 21 / 14 /
11 min, R 3 / 3 / 3 / 1 min for none-low / nominal / pessimistic / stress). Merge 5 s. Every shard's start, end,
wall time and peak RSS are in `evaluate_noise14.log`. Merged groups and layer summary checked: Bayer-level groups and
the layer test are identical to `results_noise13.json`, and none / low identified counts equal `results_noise.json`.

### Item 4: documents

Brief §E4 step-14 note and pre-registration v0.1 note 15 (change log only). E4-1 and E4-2 remain the user's decisions.

## Step 15a (2026-12-20): faster FK occlusion test, outputs bit-identical (ENGINEERING; UNSCORED)

Register R04 (first half). No render, no new image, no MuJoCo step, no estimator setting changed. The equality checks are `FACT`
for the material named; timings are `DEV` measurements on a shared machine.

### Item 1: protocol (committed and pushed first, `ac1b4fc`, before any code change, check or timing run)

`STEP15A_PROTOCOL.md`:
- the change (A1);
- checks C1 (call level, every committed image set at level none), C2 (the whole step-14 re-check re-run against
  the committed shards) and C3 (unit tests), where one differing element anywhere is a FAIL;
- timing T1-T3.

### Item 2: implementation (`3a9fd9f`, before any check run)

- `occlusion._tri_occluded` evaluates only the (point, triangle) pairs inside the polygon's pixel bounding box grown
  by margin + 1 px.
  - Pairs come from points sorted by u (one `searchsorted` range per polygon), then a v test.
  - Thin polygons (area / longest edge < 0.01 px) are tested against every point.
  - The per-triangle quantities and per-pair expressions are the reference's, unchanged.
  - The perspective depth is computed only for pairs found inside.
- The af2ddc5 code is kept verbatim as `_tri_occluded_ref`, used only by the checks.
- `occluded`, `mask_image`, the hull path and every setting are unchanged.

### Item 3: results (`results_step15a_*.json`, `step15a_*.log`, runner `step15a_run.sh`, harness `step15a_check.py`)

- **C1 PASS:** 16,560 `_tri_occluded` calls, 0 differing (A 9,504, R 864, X 6,192). That is 13.25 M query points,
  202,275 of them occluded. Each call was evaluated by both implementations and compared on shape, dtype and
  `np.array_equal`.
  - Material: every committed set at level none:
    - part A: step-9 battery, step-10 view 2, fusion, N1-N3;
    - part R: the real-pose handoff;
    - part X: tuned, 5A/B/C, 6F/G, 7F/M, step 8.
  - The level-none rows (A 132, R 7, X 47) and layer rows (21) also equal the committed step-14 rows.
- **C2 PASS:** all 12 step-14 shards (A, R, X × none,low / nominal / pessimistic / stress), re-run with the new
  code. Every field except `wall_s` and `rss_mb_max` equals the committed `results_noise14_*` shard: 2,418 rows,
  273 layer rows, `n_estimates`, AE flips, cfg, runs and pixel formats. The full outputs were kept in
  `/tmp/d47_step15a/` (scratch); the committed shards were not touched.
- **C3 PASS:** 23 new tests (random meshes; points on edges and vertices and at exactly the margin; degenerate,
  sliver, near-plane and behind-camera triangles; margins 0 / 2 / 3; empty input; forced chunking; `occluded` and
  `mask_image`). All 210 perception tests pass.
- **T1 (same process, identical inputs, order alternating):** the occlusion test took 1,449 s (reference) vs
  179 s (new), **8.1x** (A 8.2x, R 7.9x, X 8.0x). The median per call is about the same (1.9-2.1 ms vs
  1.6-1.7 ms): the gain is in the large meshes.
- **T2 (cold estimate, battery B00, median of 3 interleaved):** 13.64 s → 2.13 s wall, **6.4x**. The occlusion
  share fell from 95.5 % to 72.4 % (1.55 s), and the estimate outputs are equal. Of the remaining time, about
  0.26 s is spent projecting every mesh vertex per call (unchanged prelude).
- **T3 (re-check wall):** 170.7 min (committed step 14) → 56.5 min, **3.0x** (per shard 1.6-4.2x; loadavg 3.6-9.1
  at the starts, other projects' jobs running). Peak RSS 0.92-1.10 GB per process. This measure is confounded by
  machine load; T1 and T2 are the controlled ones.
- `INFERENCE` (not measured): with estimation about 65-70 % of the drafted S2 (S2_BUDGET.md) and about 3x faster,
  S2 would take about 1.2-1.3 h instead of 2.2-2.4 h. Rendering then dominates.
- Limits:
  - Bit-identity is shown on this machine (numpy 2.5.4, WSL, one thread) for the committed material and the unit
    cases. It rests on element-wise IEEE arithmetic; `einsum` was checked equal to explicit products here.
  - Another numpy build (e.g. FMA in `einsum`) could differ in the last bit and is not covered.
  - The C1 harness keeps the reference alive only for testing.

## Step 15b (2026-12-20/22): optics-aware `poor_alignment` floor (DEVELOPMENT; UNSCORED; PARTIAL, final check not run)

Register R04 (second half) and R10. The protocol `STEP15B_PROTOCOL.md` was pushed in `3f7b8ff` before any code
change. The status, with every number and the remaining runs, is in `STEP15B_STATUS_PARTIAL.md`.

In short (`DEV`, tuning set only: battery view 1, noise seed 0):
- The B2 diagnostic finds that the colour-filter mosaic, not temporal noise, pushes the low camera under the floor
  (nominal without Bayer: 0 faults; temporal noise only: 0).
- Candidate c1 scales the floor by the predicted optical contrast transfer kappa. kappa comes from the sticker
  geometry and the declared PSF (0.5 px) and mosaic, and is clipped to [0.5, 1].
- On the tuning set, c1 gives:
  - nominal 10/22 with 0 camera faults (step 14: 9/22, 2 `poor_alignment`);
  - none and low 16/22, unchanged;
  - pessimistic still 0/22, with poor faults 17 -> 1;
  - black frames all faulted, and the camera swap all UNKNOWN.
- 12 new tests; perception suite 222 passed.
- **The final check B6, the final floor battery and the bump checks were not run.** All of them load MuJoCo, and the
  G4 round-3 compile and pilot have priority on this machine. Targets T1-T7 are not judged, and nothing is proposed.

## Step 17 (2026-12-22): calibration from images and cube pose from edges (DEVELOPMENT; UNSCORED)

Protocol `STEP17_PROTOCOL.md` (`5128bd2a`, before any code), results `STEP17_RESULTS.md`. Saved images only, no MuJoCo.
- **The deciding case fails:** calibrated on 10 offset scenes, the pose on 44 test scenes is off by a constant 0.8-0.9 mm (limit
  0.7 mm), because one grasp gives no independent reference for the cube's place.
- Changes of pose are measured to 0.05 mm (noiseless) and 0.24 mm (nominal), median over 230 pairs.
- Focal length and camera distance cannot be separated from these images. Stage S1 needs new renders after PR3.
- New module `perception/edge_pose.py`; no existing module changed. (Step 16, the alias test, has not been started.)

## Limitations

- Kinematic poses only: no contact settling, no grip-induced cube offset beyond the injected jitter, arm B postures
  not from the planner (`B_away` is `qpos0`), cube rotations not checked against arm A's fingertips.
- 10 states, 2 arm-B postures, 4 orientations, one image size, no noise / blur / distortion; sticker colours near the
  design colours the estimator uses as priors.
- Wrist mounts are an arbitrary first guess (offset, no cable/mount geometry, free-camera model has no roll).
- The facelet → cube conversion in `perception/facelets.py` is new code; its tests compare against `cube_logic` on 40
  scrambles and 6 illegal patterns, and it agrees with D27's separate implementation on 1,800 cases; not yet
  reviewed.

Reproduce (WSL, worktree root; one MuJoCo process, ~70 s, ~1 GB):
```
LP_NUM_THREADS=1 MUJOCO_GL=egl OMP_NUM_THREADS=1 PYTHONPATH=src python -B experiments/D47_g5_perception/render_probe.py
OMP_NUM_THREADS=1 PYTHONPATH=src python -B experiments/D47_g5_perception/evaluate.py
OMP_NUM_THREADS=1 PYTHONPATH=src python -B -m pytest -q tests/test_perception.py tests/test_perception_g5.py
OMP_NUM_THREADS=1 PYTHONPATH=src python -B experiments/D47_g5_perception/evaluate_step4.py      # ~10 min
LP_NUM_THREADS=1 MUJOCO_GL=egl OMP_NUM_THREADS=1 PYTHONPATH=src python -B experiments/D47_g5_perception/render_step5.py
OMP_NUM_THREADS=1 PYTHONPATH=src python -B experiments/D47_g5_perception/evaluate_step5.py      # ~5 min
OMP_NUM_THREADS=1 PYTHONPATH=src python -B -m pytest -q tests/test_perception_step6.py             # ~1 min
LP_NUM_THREADS=1 MUJOCO_GL=egl OMP_NUM_THREADS=1 PYTHONPATH=src python -B experiments/D47_g5_perception/render_step6.py
MUJOCO_GL=egl OMP_NUM_THREADS=1 PYTHONPATH=src python -B experiments/D47_g5_perception/evaluate_step6.py EF  # ~60 min
```
