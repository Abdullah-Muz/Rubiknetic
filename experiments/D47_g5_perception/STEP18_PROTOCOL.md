# D47 step 18 protocol: stage S1 fit on edges, slip monitor, render scripts (DEVELOPMENT; UNSCORED)

Written, committed and pushed on 2026-12-22 **before any step-18 code or number**. Work items W-2, W-3 (slip part) and W-16
(scripts for R1-R4) of `PHASE_5_G5_PREREGISTRATION_DRAFT_v2_1.md`. No render, no MuJoCo: every process blocks the import.

## 0. Seen before this protocol

- All of `STEP17_RESULTS.md` and the summary lines of the step-17 score files for sets K and T.
- Error of the change of pose, nominal sensor: T 0.24 mm median, 0.48 mm at 95 %, 0.77 mm largest; K 0.24, 0.43, 0.51 mm.
- The synthetic S1 **point** fit of step 17 (0.1 px point noise). No synthetic edge fit with a moving target has been run.

## 1. Data

| Part | Data |
|---|---|
| A, S1 fit | **synthetic images only**: a numpy ray caster in this repository. Not simulator images |
| B, slip monitor | **synthetic pose sequences only**; noise shape from set K, size from the figures of §0 |
| C, colour detector on real renders | saved images of set K (27 scenes), labels allowed |
| D, camera subsets | saved step-17 calibrations and saved images of **set K**. See §5 |

Set T is not opened: the step-17 protocol allows a second run on T only for a programming error.

## 2. Part A: which piece is built, and why

**Edge version of the fit** (`PROPOSAL`), in `experiments/D47_g5_perception/step18_rig_fit.py`. Reasons:

- The edge measurement of step 17 already works on rendered images to about 0.2 px, and covered edges drop out one by one.
- A corner or centre detector would have to name every point, and loses a whole point when a part of it is covered.
- An edge fit needs a start within about 4 px. So a small **colour detector** is built as well: it finds coloured
  stickers of the solved cube and feeds the existing point fit `fit_rig_points`. The edges then give the final result.

Steps: (1) coloured sticker regions per image; (2) per camera, a linear camera from centres of fully seen faces, with random
sampling against outliers; (3) stickers matched by colour and the point fit; (4) joint edge fit of all cameras (rotation, position,
focal length, principal point) and the target's place in the gripper; (5) the acceptance test below.
Assumed known: gripper poses (joint angles), nominal place of the cube in the gripper, cube sizes, six colours. Not used: any
camera value.

It stays in the experiment folder, because a step-17 test forbids that any package module imports `edge_pose`. That test is
not edited.

**Acceptance test.** The result is `CALIBRATED` or `NOT_CALIBRATED` with reasons; cameras are handed out only in the
first case. All must hold:

- at least 12 usable poses for every camera; tilts spread by at least 5° (s.d.) about a second axis; positions spread by at least
  10 mm (s.d.) on the weakest axis;
- edge residual ≤ 0.5 px; a minimum share of explained edge points; few images that disagree with the rest; the target within 5 mm
  and 5° of its nominal place;
- uncertainty from leaving out one pose at a time (not from the assumed pixel noise): twice the s.d. must be inside the plan's S1
  lines and 0.35 mm at the cube.

**Synthetic truth:** four cameras near the design rig, each moved by a random draw, focal length 579 px ± 3 %, principal point up to
5 px off centre, target offset ±1.5 mm and 0.5-2°, 20 poses (±60 mm, tilts ±25°), fingers and palm that cover part of the
cube, shading per face, nominal sensor of `sensor_noise.py`.

**Tuning seeds 0-4; at most six configurations, all listed. Final seeds 100-109, run once with the chosen one.** For
failure cases: tuning seeds 0-1, final seeds 100-104.

**Failure cases:** F1 half of every face covered in every image; F2 cube started 90° wrong in the gripper; F3 started
15° wrong; F4 6 poses; F5 tilts ≤ 2°; F6 gripper stands still; F7 positions within ±3 mm; F8 the target slips 2 mm
half way; F9 one camera sees no cube; F10 five gripper poses wrongly recorded by 5 mm.

## 3. Part B: slip monitor (`src/rubiknetic/perception/slip.py`)

- **Input per check point:** grasp number, image-based cube pose or none, commanded gripper pose, image identity.
- **Measure (plan §2.4):** change of the cube pose in the gripper since the first valid check point of the same grasp. Flag
  above 1.5 mm (cube centre) **or** 3°. The limits come from the plan and are not tuned.
- **Output:** OK, SLIP or UNKNOWN, whether a handoff is allowed, and SAFE_STOP.
- First flag: UNKNOWN with a pending warning. Second flag in the same grasp from different images: SLIP. A new grasp while a
  warning is pending: SAFE_STOP, for good; the warning stays. A missing pose never clears anything.
- **Plan text is unclear in one case:** the second check point is below the limit. The plan says "confirmed within the same
  grasp or ends in SAFE_STOP". Built as read: the warning stays. Clearing it is an option, off by default; both are reported.
- **Synthetic rates:** false-alarm rate and missed-slip rate against slip size (0-4 mm, 0-8°), at measured noise, twice that,
  and with 2 % gross errors and 10 % missing poses.
- **Also computed:** false slip when the gripper moves between two check points and the calibration is the poor one of step 17
  (C-off). Step 17 compared scenes with an unmoved gripper only.

## 4. Part E: render scripts for R1-R4 (written, not run)

- `step18_render_plan.py` (lists; no MuJoCo) and `render_step18.py` (guard, dry run, rendering).
- Refuses to render if PR3 is unfinished, if another Rubiknetic process has MuJoCo loaded, or with under 5 GB available.
- Seeds only from 34722-34739; random stream `[47, s, 18, ...]`, unused so far. One process renders at most 160 images.
- Inputs and labels go to separate files; cameras are `cam0`-`cam3` in the inputs.
- **Additions to step 17 §7:** (a) R1/R2 take two fixed exposures (1.0 and 0.6) instead of metering, because the metering rule
  needs a calibration and S1 is what makes it; (b) in half of the R4 pairs the gripper also moves between the two check points;
  (c) R3 and R4 need the calibration file made by S1 for metering and refuse the design file.

## 5. Part D: camera subsets (late addition to step 17)

The saved estimates hold one pose per scene from all four cameras, so subsets need new pose fits. They are run on set K with the
saved calibrations and unchanged settings, for all 15 subsets. K was used for tuning, so this is a description, not a test.

## 6. Targets (not changed later)

| Target | Line |
|---|---|
| V1 S1 fit, final seeds | 10 of 10 rigs CALIBRATED; every camera inside 0.25° across the axis, 0.5° roll, 1 mm, 2 px, 0.5 %; cube displaced ≤ 0.35 mm at the centre and at 8 places 40 mm away on every axis |
| V2 no silent bad result | in F1-F10, final seeds: 0 results that are CALIBRATED and outside a line of V1 |
| V3 cases that must be refused | F2, F4, F5, F6, F7, F9: 100 % NOT_CALIBRATED |
| V4 colour detector on set K, noiseless and nominal | ≥ 95 % of the regions found lie on a sticker of that colour (within 3 px) |
| V5 slip, false alarms at measured noise | ≤ 0.58 % of allowed slips flagged (uniform to 1 mm and 2°); at that rate 0 of 120 has probability 0.5 |
| V6 slip, misses at measured noise | ≤ 5 % of harmful slips not flagged (uniform 2-4 mm or 4-8°) |
| V7 slip rules | every rule of §3 has a test, including a handoff with a pending warning |
| V8 dry run | R1 160, R2 480, R3 ≤ 288, R4 ≤ 640, total ≤ 1,568; all seeds in 34722-34739; MuJoCo not imported; the refusals are tested |
| V9 nothing else changes | no existing file under `src/rubiknetic/perception/` and no existing test is edited |

V1-V3, V5 and V6 are synthetic. A pass shows that the code works on its own assumptions. It is **not** evidence that calibration
or slip detection works on rendered images; R1 and R4 test that.

## 7. Reporting

`STEP18_RESULTS.md` with every missed target and configuration, small `results_step18_*.json` files, and tests in
`tests/test_perception_step18_*.py`.
