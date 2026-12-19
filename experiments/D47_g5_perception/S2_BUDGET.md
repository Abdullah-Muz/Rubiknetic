# S2 budget plan (DRAFT; UNSCORED; D47 step 12 item 2; 2026-12-19)

Machine time, render counts and memory for the G5 S2 stage as sized in `PHASE_5_G5_PREREGISTRATION_DRAFT_v0.md`
§3.1 (≥ 100 non-bright + ≥ 30 bright posed states, ≥ 20 one-camera bumps of 1-3°), the paired fused cell (brief E3-4)
and the real-pose (recorded tour) evaluation (brief E3-7), at **one process** (the memory rule of the machine: one
MuJoCo process at a time, wait while `MemAvailable` < 5 GB). Nothing here is run; no render was made for this plan.
Labels: `FACT` = measured in D47 (source given), `INFERENCE` = arithmetic from facts, `ASSUMPTION` = stated input.

## 1. Measured inputs (`FACT`)

| Quantity | Value | Source |
|---|---|---|
| Render time, 640 x 480 RGB, one core (`LP_NUM_THREADS=1`, Mesa llvmpipe via EGL) | median 0.94-1.21 s per image across runs (probe 1.01, step 5 0.94, step 6 1.21, step 7 1.08, step 8 1.08, step 9 0.94; real-pose 0.80) | README steps 2, 5-9, 11 |
| Whole-run render throughput | step 9: 155 renders in 155 s wall; step 10: 88 renders in 91 s; real-pose: 12 renders in 37 s wall (includes loading the 68 MB recording model) | README steps 9-11 |
| Scene build per process | 5.0-8.2 s (8.2 s measured 2026-12-19 incl. imports) | README step 2; this step |
| Renders per posed state, auto-exposure on (4 metering + exposed frames where e < 1) | non-bright 6.94 (step 9, n = 17: 118 renders); bright 7.5 (steps 8 + 9, n = 8: 60 renders) | `step9_inputs.json`, `step8_inputs.json` |
| Renders per state, second view with lagged exposure (step 10) | 4.0 | README step 10 |
| Renders per real handoff (2 views x 4 cameras, metering + exposed where e < 1) | 12 (plumbing run); cap 16 (rule R6) | `results_real_pose_tour28146_h1test.json` |
| Peak RSS, render process | 0.73-1.0 GB (step 9: 1.0 GB holding 155 images) | README steps 5-11 |
| Estimate per view, full pipeline (STEP9 + ALIAS10 + FK occlusion mask), cold occlusion cache | 12.6-13.3 s (n = 5; 93 % of it in the occlusion test `occlusion._in_polys`; machine load 3.5-7 of 16 cores) | this step (profile) |
| Estimate per view, same robot posture, warm occlusion cache | 0.5 s (same image) to 1.7 s (noisy image); 7.2 s mean over the 36 noisy estimates of one battery state in `evaluate_noise.py A` (alignment shifts that change under noise miss the cache) | this step |
| Peak RSS, estimation process | 0.92 GB (one state); 1.5-1.6 GB in `evaluate_noise.py A` (holds 22 x 13 x 3 estimates and the occlusion cache) | this step |
| Sensor model (`sensor_noise.apply`) per frame | 0.18-0.26 s | this step |
| Image size on disk (compressed npz) | ≈ 84 KB per image (step 9: 13.0 MB for 155); in memory 0.92 MB per image | `out/step9_images.npz` |

`ASSUMPTION`s: the per-state render counts of steps 8-9 carry over to the 24-orientation, planner-posture S2 mix
(orientation changes which cameras need an exposed frame; ±1 render per state); renders stay single-threaded; the
cold-cache estimate time (13 s) is used for every new robot posture or cube pose (each S2 state has its own).

## 2. Budget at one process (`INFERENCE`)

| Cell | States / cases | Renders | Render time (0.94-1.21 s) | Estimates (13 s cold) | Estimation time | Notes |
|---|---|---|---|---|---|---|
| A. single view, non-bright | 100 | 694 | 10.9-14.0 min | 100 | 21.7 min | AE metering per observation (E3-3) |
| B. single view, bright | 30 | 225 | 3.5-4.5 min | 30 | 6.5 min | reported separately |
| C. one-camera bumps 1-3° | 20 | ≤ 40 (bumped camera: metering + exposed) | ≤ 0.8 min | 20 | 4.3 min | other cameras reuse the base state's frames (step-6 method) |
| D. paired fused cell (E3-4), view 2 metered | 130 | 910 (7.0 per state) | 14.3-18.4 min | 130 view 2 + 130 N3 (view-1 pose) | 56.3 min | N1 / N2 controls cost no estimate |
| D'. same, view 2 lagged exposure (step-10 variant) | 130 | 520 | 8.1-10.5 min | 260 | 56.3 min | replaces D if lagged exposure is chosen |
| E. real-pose tour (R1-R6), one six-move development tour | ≈ 14.6 handoffs (G4 mean, S3 note §3) | 175-234 | 2.3-3.1 min at 0.80 s + 4-5 model loads | 29 | 6.3 min | needs the full D50 recording; 4-5 sequential processes of ≤ 60 renders |
| F. failure analysis (gate codes, step-9 Part F) | UNKNOWN states only | 0 | 0 | ≈ 40 (warm cache) | ≈ 1 min | |
| **Total (A-F, D metered)** | | **≈ 2,100** | **≈ 32-42 min** | **≈ 470** | **≈ 97 min** | **≈ 2.2-2.4 h wall at one process** |
| Optional: one sensor-noise level x 3 seeds (PH-1, if adopted as an S2 cell) | cells A-D | 0 (no render) | sensor model ≈ 0.25 s x 2,100 frames x 3 ≈ 26 min | 3 x 410 at ≈ 7 s (warm) | ≈ 2.4 h | **≈ 2.8 h**; the occlusion cache must stay warm (run all noise seeds of a state in the same process) |

- Process layout: renders in sequential processes of ≤ 160 renders each (the step-9 budget; 160 images ≈ 150 MB in
  memory, peak RSS ≈ 1.0 GB), ≈ 13 render processes for cells A-D; images written per process (≈ 180 MB compressed
  in total); estimation in one process per render shard (≤ 1.6 GB). With the 5 GB `MemAvailable` gate between
  processes, waiting time is not included above.
- Stopping rule (step-9 method): a state is started only if its worst-case render count (8 single view + 8 view 2)
  still fits the process budget; the first state that does not fit ends the shard; depends on render counts only.
- H1 sample size: at the measured single-view identification 0.73, cells A + B give ≈ 95 reported states, so the H1
  line (0 confident-wrong in ≥ 300 reported states, PH-6) is not reached by S2 alone. Reaching 300 reported states in
  S2 single view would need ≈ 411 states: ≈ 2,900 single-view renders (≈ 45-58 min) and ≈ 411 estimates (≈ 89 min),
  ≈ 2.3 h for cells A-B alone. With the fused cell (22/22 in step 10), 300 fused reports need ≈ 300 states (≈ 4,200
  renders, ≈ 1.1-1.4 h rendering + ≈ 3.3 h estimation with the N3 control (2.2 h without), ≈ 3.3-4.7 h).
- The estimation, not the rendering, dominates (≈ 70 % of the total): the FK occlusion test is a numpy prototype
  (`occlusion._in_polys`, 93 % of a cold estimate). Vectorising it or caching per robot posture is an engineering
  item that would cut the total to ≈ 1 h; not done here.

## 3. Sensitivity to the sensor-noise result (step 12 item 1)

`FACT` (README step 12 item 1, development images): with the current estimator, the nominal sensor level (colour
Bayer camera) gives **0/78** single-view identifications and 35/66 fused; the low level (3-channel, no mosaic) gives
the noiseless rate (57/78, 66/66); 0 confident-wrong at every level.

`INFERENCE` for S2:
- With the nominal level as an S2 condition and the current estimator, cells A-B would report ≈ 0 states: the H2 line
  cannot be met and the H1 count gains nothing. S2 sizing therefore depends on the PH-1 decision and, if a colour
  camera is modelled, on an estimator revision first (brief B1 / E4-1). The render count does not change with the
  noise decision (noise is applied after rendering); n for a fixed number of reported states scales with 1 / rate.
- The revision loop costs no renders: the step-12 rule re-evaluated on all existing images took 3.7 h at one process
  (`FACT`: part A 96 min for 858 estimates (6.7 s each, occlusion cache warm after the first run of each state),
  part R 16 min, part X 87 min for 611 estimates (8.5 s each), RCA 24 min; peak RSS 1.56-1.73 GB per process).
  A reduced loop (low + nominal, one seed, battery + fused only) would take ≈ 35 min.
- If PH-1 adopts the nominal level, S2 should carry two paired cells per state (noiseless reference and nominal noise,
  one seed): + ≈ 410 warm estimates (≈ 50 min) and ≈ 9 min of sensor-model time, no extra render.

## 4. Limits

- Render and estimate times are from this machine (WSL Ubuntu 24.04, MuJoCo 4.0.1, software EGL) under shared load
  (the G4 pilot and other work); a quiet machine is faster, a loaded one slower (step 9 recorded 17 s per estimate
  under contention).
- The real-pose cell assumes a six-move development tour with the G4 mean handoff count; the D50 full recording does
  not exist yet (`/tmp/rubiknetic_tour_gif` absent on 2026-12-19).
- O2 / O4 observation points (post-turn and carry, S3 note §2) are not in the real-pose harness; adding them would add
  ≈ (6 + 5.9) x 8 ≈ 95 renders and ≈ 12 estimates per tour.
