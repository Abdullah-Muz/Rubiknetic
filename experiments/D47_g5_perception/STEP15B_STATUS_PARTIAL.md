# D47 step 15b: PARTIAL status (DEVELOPMENT; UNSCORED; final check NOT run)

Written 2026-12-22. Protocol `STEP15B_PROTOCOL.md` (pushed in `3f7b8ff` before any code change). **Step 15b is
stopped before its final check B6.** The coordinator set a hard rule while the G4 round-3 plan compile and the
following ~25 h pilot run on this machine: no process that loads MuJoCo or renders may start until the user says
the pilot is done. Every remaining run of step 15b loads the MuJoCo scene model (the D47 scene loader compiles it for
the FK occlusion mask and the robot parts, `step15b_diag.log` shows the compile; part R also loads the recorded tour model), so none of them may run
now. Nothing below is a final result. Every number is `DEV` on the tuning set (battery view 1, noise seed 0).

## Done (`FACT`: files in this folder)

1. **B2 diagnostic** (`step15b_dev.py diag`, `results_step15b_diag.json`, `step15b_diag.log`; step-14 estimator,
   alignment only). Battery cameras faulted:
   - none 0, low 0, nominal 2 `poor_alignment`, pessimistic 17 `poor_alignment` + 5 alias;
   - nominal without Bayer 0; nominal without blur 1; temporal noise only 0.
   Every faulted camera is `low_az30_el15`. Its score at nominal is about 0.63-0.70 of the noiseless score, and
   about 0.50-0.55 at pessimistic. Without the Bayer mosaic it is about 0.88-0.90 of noiseless.
   Rule B2: temporal noise alone faults no camera, so family F-NOISE (c4, c5) was not tried. The INFERENCE in
   protocol B0 holds on the tuning set: the colour-filter mosaic is the driver, not temporal noise.
2. **Implementation** (default OFF; no earlier config changes):
   - `EstimatorConfig.align_floor_model / align_floor_psf_px / align_floor_kmin`.
   - `estimator.floor_kappa` computes the predicted contrast transfer of the frozen alignment score through the
     declared optics: a Gaussian PSF, plus RGGB sampling and bilinear demosaic when the resolved config declares a
     mosaic. It uses only the projected sticker geometry and never reads the image.
   - `align_cameras` raises `poor_alignment` when best < 0.08 e x kappa. The score surface, shift, at_bound and the
     alias test are unchanged.
   - Harness: `evaluate_noise.py` pipeline `step15b` (suffix `15b`).
   - Check harnesses: `step15b_dev.py` (diag, levels) and `step15b_checks.py` (battery B5, bumps T6).
   - Runner: `step15b_run.sh`.
3. **Tests (T8):** `tests/test_perception_step15b.py`, 12 tests.
   - Default OFF is inert.
   - kappa = 1 with no PSF and no mosaic.
   - kappa is bounded and monotone in the PSF, and the clip works.
   - kappa agrees with the measured score ratio of a painted cube under scipy blur (within 0.06) and under the
     simulator-side `sensor_noise` mosaic and demosaic (within 0.07, white and red-only).
   - mosaic alone < 1, and red-only <= white.
   - kappa is geometry only: the same for two different images.
   - The fault rule uses the effective floor, and black frames stay faulted.
   - Unknown model or phase is refused.
   - The harness config differs from step 14 only in the floor fields.
   Whole perception suite: **222 passed**, 0 failed (6 min 7 s, peak RSS 0.59 GB). The run was started on
   2026-12-20, before the new rule.
4. **Tuning (protocol B3), candidate c1 = F-OPT "white", PSF 0.5 px, kmin 0.5**
   (`results_step15b_dev_levels_c1_opt_white.json`, `results_step15b_battery_tune_c1_opt_white_*.json`,
   `step15b_tune.log`).
   - Full estimates, identified / 22:

     | Level | step 14 | c1 |
     |---|---|---|
     | none | 16 | 16 |
     | low | 16 | 16 |
     | nominal | 9 (2 `poor_alignment`) | **10 (0 camera faults)** |
     | pessimistic | 0 (17 poor + 5 alias) | 0 (**1 poor** + 5 alias) |

     0 wrong facelets at every level.
   - kappa: none and low 0.87-0.94 (PSF only); nominal and pessimistic 0.70-0.85 (PSF + demosaic).
   - Floor battery B5, seed 0:
     - M1 black: 88/88 faulted at every level under both configs.
     - M4 camera swap: 22/22 UNKNOWN at every level under both configs (0 confident-wrong).
     - M2 undeclared x0.1 under-exposure: c1 no longer faults 1, 2, 4 and 0 of 88 cameras at none, low, nominal
       and pessimistic (all upper rig cameras in bright states; listed in the file). Reported only; no line.
     - M3 x4 over-exposure: identical.
   - c1 met the stopping rule, so c2 and c3 were not tried. `STEP15B_FLOOR` in `evaluate_noise.py` = c1, set before
     any final-check run.

## Remaining (all load MuJoCo; one process at a time; estimated from measured step-15a / tuning times)

| # | Run | Command (WSL, worktree root, via `step15b_run.sh`) | Estimated machine time |
|---|---|---|---|
| 1 | B6 final check, 12 level shards (A, R, X × none,low / nominal / pessimistic / stress) | `D47_PIPELINE=step15b D47_NOISE_SHARD=<shard> python -B experiments/D47_g5_perception/evaluate_noise.py A\|R\|X` | about 1 h (step-15a re-check took 56.5 min; kappa adds milliseconds per camera) |
| 2 | merge | `D47_PIPELINE=step15b ... evaluate_noise.py merge` | seconds (needs run 1) |
| 3 | B5 floor battery, final | `step15b_checks.py battery none,low,nominal,pessimistic 0,1,2 final` | about 17 min (10 level-seed runs; tuning took 100 s each) |
| 4 | T6 (i) bumps at level none, all 7,043 `alias_margin` cases | `step15b_checks.py bumps none 0` | about 15-30 min (not measured) |
| 5 | T6 (ii) bumps at nominal seed 0 (nominal, other, ladder) | `step15b_checks.py bumps nominal 0 nominal,other,ladder` | about 10-20 min (not measured) |

Total: about 1.7-2.2 h of one process, peak RSS about 1.1-1.25 GB per process, as in step 14.

Until these runs are done:
- targets T1-T7 are **not judged**;
- the step-15b floor is **not proposed**;
- R10 stays as in the register.

Every targets judgement waits for runs 1-5. The tuning-set numbers above are not the final check. They come from
the same material the candidate was chosen on.
