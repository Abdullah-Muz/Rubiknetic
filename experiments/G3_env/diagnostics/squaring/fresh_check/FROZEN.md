# FROZEN: fresh-seed check of the cage start (UNSCORED; P-159)

Written **before any fresh seed was run** (2026-11-30, repository HEAD `a6a538d48a4c7d709504884c99410fe3cb9fd7b7`).
After this file is written, neither `sq_run.py` nor the cage parameters nor any file hashed below is changed. If a bug
is found, the run stops and the bug is reported instead of being fixed and re-run.

## 1. Pre-freeze validation (old pilot seeds only, `validation_runs/`)

| Check | Result | Reference |
|---|---|---|
| B0 via `fresh_run.py --mode full --arm base`, seed 50033, move 1: core rotation | 2.8017° | B0 record 2.80° |
| B0, seed 50033: δ0 | 3.34° | RCA t0 probe 3.34° |
| B0, seed 50004 (a B0 void start) | void, "cube 3.03 mm from nominal at t0" | `b0_rate` void, same reason |
| Cage, seed 50001, move 1 | core rotation 0.1176°, δ0 0.240°, t0 offset 2.851 mm | squaring screen: identical |
| Cage, seed 50033 (start only): δ0 | 0.277° | squaring screen: identical |

`fresh_analyze.py` was dry-run on synthetic copies of these records. Its verdict logic, McNemar test and void
counting behaved as intended.

## 2. Arms

**B0 ("base").** The G2/B0 controller exactly as in `experiments/G3_env/b0_rate`:
- `residual_arm.run_trial(moves, seed, ZeroResidual(), overrides=episode_spec(seed)["overrides"], trace=False,
  seed_block="pilot")`, with the default fast magnet callback, through the read-only instrumented subclass
  `sq_run.SquareArm` with candidate `"base"`.
- That candidate issues no command of its own. The start sequence is B0's own: 0.3 s settle on the stand, a 2 s arm A
  close ramp at `H.CLOSE_RATE` 0.5 rad/s to `DRIVE_RANGE[1]` 0.85 rad, a 0.3 s hold, the stand drop over 0.5 s, and a
  0.5 s settle.

**Cage ("cage").** Identical to B0 except arm A's commands in the start sequence, `sq_run.SQ = {"cand": "cage",
"qcage": 0.30, "shift": 0.006}`:
1. The 0.3 s settle on the stand is unchanged.
2. During B0's 2 s close ramp, arm A's gripper driver target is capped at **QCAGE = 0.30 rad**. From the gripper
   calibration (0.338 rad = 57 mm, 0.1029 m/rad) this is an aperture of about 60.9 mm, about 2 mm clear of the cube on
   each side.
3. B0's 0.3 s hold is unchanged, still at the cage.
4. **Push.** Arm A's 7 joint-position targets move by dq = pinv(J₆) · [0, **+0.006 m world y**, 0, 0, 0, 0]. J₆ is
   the 6×7 Jacobian of arm A's gripper base at that moment. The move follows a cosine profile over **0.5 s**, then
   holds for **0.2 s**. Measured shift: about 4.5 mm.
5. **Return.** Over **0.5 s** (cosine), arm A goes back to its **exact original joint targets** (the targets before
   step 4), then holds for **0.2 s**.
6. **Close.** The gripper target ramps linearly from 0.30 rad to **0.85 rad at 0.5 rad/s** (B0's `CLOSE_RATE`), then
   holds for **0.3 s**.
7. B0's stand drop (0.5 s) and 0.5 s settle are unchanged. t0 is the end of the start sequence; B0 runs unchanged
   from there.

Code path: `sq_run.SquareArm._post_close` (branch `"cage"`), `_shiftA_ramp`, `_ramp_gripA`, and the `"cage"` cap in
`step`. Robot commands only, with no cube state or target used (P-16).

## 3. Runs and void rule

- **Set A, paired full episodes.** For each seed: `fresh_run.py --mode full --arm base|cage --seed S`. That is the
  P-148 episode: the seed's 3 moves and misalignment draw, `episode_spec(seed)`, the G3 streams [5, seed] and
  [6, seed].
- **Set B, start only.** For each seed: `fresh_run.py --mode start --arm base|cage --seed S`.
- **Void (both arms, both sets).** G3's P-148 screening, as `g3_env._checks` and `G3Env.reset`:
  `trials._contact_reasons("start", start["contacts"], cube_stand=False) + trials._pre_t0_reasons(start)` is
  non-empty, or a harness exception occurs.
  - A void full episode is stopped at t0, before arm B acts.
- **Jobs.** All 280 are in `jobs.txt`, run by `queue.sh 7 jobs.txt`: at most 7 sim processes, OMP_NUM_THREADS=1.
- **Analysis.** `fresh_analyze.py` → `starts.csv`, `paired_A.csv`, `verdict.json`.
- **Operational definitions used by `fresh_analyze.py`** (fixed here):
  - "fixes": B0 fails and the cage passes.
  - "breaks": B0 passes and the cage fails. Pass means G2's per-trial `pass`.
  - "at least half": fixed ≥ 0.5 × (number of B0 failures among the paired seeds).
  - Void rate: void starts / all 140 starts per arm, in percentage points.
  - "New failure mode": a cage failure reason whose category (G2's reason text with move labels and numbers removed)
    does not appear among B0's failure reasons on the paired seeds. Also any cage harness error, abort, audit
    violation or numerical failure in a non-void episode.
  - Guard stops: any `jam_stop` in any cage full episode.
  - McNemar: exact two-sided binomial test on the discordant pairs.
  - If any job is missing, the verdict is "INCOMPLETE".

## 4. Seeds (verbatim from the request)

> 2) SEEDS (from the pilot block, never used by any evaluation so far; do NOT use 40000-43099, which are reserved
> for scored G3, or 30000-30999):
> - A (paired full episodes): 50100-50139, 40 seeds. For each, run B0 (normal start) AND cage, full 3-move P-148
> episodes, same seed, same move sequence and misalignment draw. Apply the same void-start screening to both arms and
> report void per arm.
> - B (start-only void and tilt check): 50200-50299, 100 seeds. Run the start sequence only, for both B0 and cage.
> Record delta0 at t0, the pad load split, the axial and other t0 offsets, and the void status under the G2/G3 void
> rules.

## 5. Decision rule (verbatim from the request)

> 3) DECISION RULE (fixed now; report the verdict mechanically):
> - Paired set: only seeds valid (non-void) in BOTH arms.
> - "HOLDS" requires all of:
>   (i) cage breaks 0 B0 passes;
>   (ii) cage fixes at least half of the B0 failures among the paired seeds;
>   (iii) the cage void rate over all 140 starts (A+B) is no more than 5 percentage points above B0's;
>   (iv) no guard stops or new failure modes in cage episodes.
> - Otherwise "DOES NOT HOLD", stating which condition failed. Also report:
>   - the exact McNemar p;
>   - per-move max core rotation for both arms;
>   - the fraction of B starts with delta0 > 1.5 deg for B0 vs cage (this also tests the post-hoc delta0 predictor on
>   fresh starts);
>   - the t0 axial offset distribution with margin to 3 mm.

## 6. sha256 of the code run (`sha256_frozen.txt`)

```
3748e253908ceb9fcf05b6c4e4d79e304fd80c6540b4cbb14203238840e1c3bd  experiments/G3_env/diagnostics/squaring/sq_run.py
c3454c21fdf3643623db28f025f9b682eb2c39093b48a5e062339bbc25ae319e  experiments/G3_env/diagnostics/rca_core_physics/rca_run.py
318212db87a4abeb57a12edb9b376ecda8cb297503a6a83feee5d9fbb6e74ca3  experiments/G3_env/diagnostics/squaring/fresh_check/fresh_run.py
00e32897b8c0ea26dc5c3bb46f07982214210f75401aca6187fa0344f64d26f2  experiments/G3_env/diagnostics/squaring/fresh_check/fresh_analyze.py
3866748d3a6f3fc4649b3059035484b451becd776759981ca47be89e74165d42  experiments/G3_env/diagnostics/squaring/fresh_check/run_job.sh
269a1d3132d79f0d1bc0778572a9f7136cd9baabaacfd7f32f381b14fb26fcd1  experiments/G3_env/diagnostics/squaring/fresh_check/queue.sh
ddaf6d45e4261ca972e04767caf874dd5dff9f4b014e668fd409dec2e5b16750  experiments/G3_env/diagnostics/squaring/fresh_check/jobs.txt
76481adf7338fb70eb45367d20c09c1881959a53e8b46f87e525d432b1421527  experiments/G3_env/residual/residual_arm.py
4d4467fbf7aca03d5a42bb580da6223c9a480e74efeebe557b9937a5c2d28244  experiments/G3_env/residual/g3_magnets.py
a5a97c8a9f24f4a6247e6ac84bdf50ccaa9db4ef85d0a6998e1c5b3a8ad46d6c  experiments/D18_two_arm_m7/two_arm.py
66e3891791669fd11b1ed9fc0c467c6751aefa0298bd3851830342809e492f0c  experiments/D18_two_arm_m7/layout.py
a6192dc73a23743076eb7780317b5026caa3bae48bbf8f4f66055206ae69d8be  experiments/E8_scored_g2/trials.py
eb486e13d64999edac5fc13f7d6cb9176f4257cc047a01f465d9c7ede7554b6a  experiments/D17_real_holder_m7/hold.py
5eaa76d1b030d43295a0197d7687387a831462f034cec2a9339a05a8ff14fde5  experiments/D17_real_holder_m7/turn.py
191b35b38464d8683ff657c57fbc392a36abb2c1200a8eedb7840a4cc91a2988  src/rubiknetic/cube_physics/magnets.py
e66671b9dfcf3adf4c5a90d6a7e1589534539a0c1d90d80cd2e5e362556159da  src/rubiknetic/cube_physics/m1_model.py
```

Library versions are those of the WSL venv `~/.venvs/rubiknetic`: MuJoCo 4.0.1, numpy 2.5.4.
