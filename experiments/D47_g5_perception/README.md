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
| `png/` | 9 example renders |
| `out/images.npz` | RGB input arrays (4.4 MB; not committed, `.gitignore`; regenerate with `render_probe.py`) |

Package (new, outside every frozen path): `src/rubiknetic/perception/` (`facelets`, `camera`, `cube_model`, `colour`,
`estimator`); tests `tests/test_perception.py` (54 tests, pure numpy + `cube_logic`, about 10 s).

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
OMP_NUM_THREADS=1 PYTHONPATH=src python -B -m pytest -q tests/test_perception.py
```
