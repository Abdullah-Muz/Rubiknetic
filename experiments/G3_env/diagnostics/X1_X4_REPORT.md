# P-154 diagnostics X1 and X4, from existing records only (UNSCORED; 2026-11-29)

Scope: DECISION_LOG P-154 step 1, diagnostics X1 and X4 of `docs/research/G3_PILOT_DECISION_MATRIX_2026-11-29.md` §5.
No simulation was run and MuJoCo was not imported. Nothing here is a G3 result: one training seed, 33 scored pilot
starts per arm, deterministic policies, unscored.

Labels: `FACT` = counted from the records or read in the code; `INFERENCE` = a reading of those counts;
`PROPOSAL` = a suggested next step that needs the user's approval.

**Reproduce** (WSL, repo root; prints every table below and a few more, writes nothing):
`~/.venvs/rubiknetic/bin/python experiments/G3_env/diagnostics/x1_x4_records.py`

**Inputs (read-only):** `experiments/G3_env/b0_rate/results/ep_*.json` (B0), `experiments/G3_env/train/pilot1/eval_sac30k/ep_*.json`,
`.../eval_sac50k/ep_*.json`, `.../pilot1/episodes.csv`. Code read to interpret fields: `env/g3_env.py`,
`residual/residual_arm.py`, `train/eval_policy.py`, `E8_scored_g2/trials.py` (`_seq_reasons`), `D18_two_arm_m7/two_arm.py`
(`TwoArm.move`, `run`), `src/rubiknetic/cube_physics/readout.py` (`rotation_about_deg`). No file other than the two in
this folder was created or changed.

## 0. What the records contain, and what they do not (`FACT`)

| Available per episode | Not available |
|---|---|
| G2's `fail_reasons`: for every recorded move, all failed `ok_*` keys (plus "guard stop", per-move slip); "k/3 moves recorded"; final-state mismatch; trial totals only when over the limit (total core rotation > 2 deg, cubie misalignment > 4 deg) | G2's numeric per-move values (core_rot_deg, core_slip_mm, turn_error_deg, rollback_rot_deg, jam_stop); `g3_env.step` forwards only pass, fail_reasons and the final qpos hash, although the child process computes the full G2 record |
| one reward per decision (20 Hz, window P3-P6), move sequence, misalignment bound m, decision count | actions (including the last P6 action), actor/critic observations, phase-level traces; `eval_policy.py` stores neither |
| B0 only: the critic vector at the first decision (`critic_first`: t0 offset, m) | per-move detail in `episodes.csv` (one row per training episode, no fail reasons) |

Record layout checks (`FACT`): every episode's decision count equals 65 per U/U' move and 85 per U2 move over the
recorded moves; the 4 shorter last windows (SAC50k) are exactly the 4 guard-stopped moves; every fail reason parsed.
This fixes the move boundaries in the reward series.

Where each G2 check is measured (`FACT`, `two_arm.py` 750-892): `ok_rollback` = P8 only (r1 -> r2: any cubie turns
> 1 deg about the face axis, or the observed state changes); `ok_turn_error`, `ok_oracle`, `ok_drift` = at r1 (open
command + 0.3 s, end of P7); `ok_core_rot` = move start -> after the roll-back (all phases, not localisable); guard stop
= P5. If `ok_oracle` fails G2 stops the sequence, so later moves are not executed ("2/3 moves recorded").

## 1. Finding outside the planned scope: the G3 layer angle wraps for U2 (`FACT` in code; effect `INFERENCE`, strong)

`residual_arm.privileged_observation` sets `layer_angle_deg = np.mean(rotation_about_deg(...))` over the 8 non-centre
layer cubies, and `rotation_about_deg` returns each cubie's angle from `atan2`, in (-180, 180]. At the U2 target
(-180 deg) a cubie that passes -180 reads about +180, which shifts the **mean** by 360/8 = 45 deg; `g3_env._unwrap`
only corrects jumps of the mean larger than 180 deg. With P = 1 - |-180 - phi|/180, each such cubie moves the U2
progress potential by 0.25. G2's own checks wrap the per-cubie **error** before averaging (`two_arm.py:828`) and are
not affected; the G2 verdicts in this report are sound.

Evidence in the records (release-step reward = the step after the last P6 decision, terminal ±5 removed; it is the
potential change over the end of P6, P7 and P8, ±0.02 for the action penalty):

| arm | U2 moves | release-step reward within 0.05 of -0.25 k | k=0 | k=1 | k=2 | k=3 | k=4 |
|---|---|---|---|---|---|---|---|
| B0 | 43 | **43** | 10 | 9 | 8 | 12 | 4 |
| SAC30k | 43 | 31 | 5 | 5 | 5 | 10 | 2 |
| SAC50k | 38 | 23 | 13 | 5 | 0 | 4 | 1 |

- `FACT`: the 34 B0 U2 moves that pass every G2 per-move check (roll-back <= 1 deg) have release-step reward median
  -0.497 (min -0.997); B0 U/U' clean moves: median +0.016 (range -0.010..+0.082). Values quantised at 0.25 cannot come
  from physical motion; the 45-deg wrap explains them.
- `FACT`: SAC50k's 20 U2 moves with a G2 roll-back failure have release-step reward median **-0.130** (min -0.327),
  i.e. **higher** than B0's clean U2 finishes (-0.497). SAC30k's 5 roll-back U2 moves: median -0.039.
- `INFERENCE`: per U2 move the shaping telescopes to the potential at the move end. A clean finish at or just past
  -180 deg is charged 0 to -1.0 (B0: about -0.47 on average); a layer that ends **short** of -180 (rolled back by theta
  in P8, or under-rotated) is charged only theta/180 (0.07-0.24 for the observed 12-43 deg). The reward therefore
  favours a U2 roll-back over a clean U2 finish in most starts, apart from the terminal -5, which the critic has to
  credit across about 100-200 decisions. The same mean angle feeds the critic inputs `phi_frac` and
  `remaining_frac`, and produces ±0.25 k reward spikes inside the window at the end of U2 rolls (in-window steps with
  |r| > 0.15, U2 vs U/U': B0 4 vs 0, SAC30k 31 vs 3, SAC50k 39 vs 19; of the U2 ones 4/4, 30/31 and 24/39 are at the
  end of the roll, j >= 76, typically ±0.25 k pairs; the U/U' ones are physical, see §2.4).
- This is a candidate cause of the U2-specific roll-backs below; the records cannot separate it from the
  release-exposure mechanism (residual held in P7 and ramped over the 180-deg J7 roll-back in P8). X3 tests release.

## 2. X1: which move and check first fails

### 2.1 First failing move per episode (`FACT`)

"First" = lowest move index with any failed per-move check; all checks failed at that move are listed (G2 does not
record their order within a move).

| arm | pass | fail | first failure: move position and type | first failure: checks |
|---|---|---|---|---|
| B0 | 24/33 | 9 | move 1 in 8 (U2 4, U 3, U' 1); trial total only in 1 (50010, 2.09 deg) | core_rot 8; trial-level total core rotation 1 |
| SAC30k | 12/33 | 21 | move 1: 8 (U2 4, U 3, U' 1); move 2 U2: 9; move 3 U2: 4 | core_rot 18 (2 with causal); rollback 3 (1 with causal) |
| SAC50k | 7/33 | 26 | move 1: 19 (U2 13, U 5, U' 1); move 2 U2: 5; move 3 U2: 2 | rollback 14 (U2: move 1 13, move 3 1); core_rot 12 (4 with drift) |

Exact SAC30k breakdown: move 2 U2 core_rot 7, move 1 U2 core_rot 4, move 1 U core_rot 3, move 3 U2 rollback 2,
move 2 U2 causal+core_rot 2, move 3 U2 causal+rollback 1, move 3 U2 core_rot 1, move 1 U' core_rot 1.
SAC50k: move 1 U2 rollback 10 (+2 rollback+core_rot, +1 drift+rollback+core_rot), move 2 U2 core_rot 5, move 1 U
drift+core_rot 4, move 3 U2 rollback 1, move 3 U2 core_rot 1, move 1 U core_rot 1, move 1 U' core_rot 1.

### 2.2 Move-level failure rates (`FACT`; every recorded move counts)

| arm | U2: n / any fail / rollback / core_rot | U or U': n / any fail / rollback / core_rot | U2 at position 1: n / fail / rollback |
|---|---|---|---|
| B0 | 43 / 9 / 0 / 9 | 56 / 7 / 0 / 7 | 15 / 4 / 0 |
| SAC30k | 43 / **24** / 5 / 20 | 56 / 6 / 0 / 6 | 15 / 4 / 0 |
| SAC50k | 38 / **30** / 20 / 18 | 49 / 16 / 5 / 10 | 15 / **13 / 13** |

Primary roll-backs (no earlier roll-back or oracle failure in the episode): B0 0; SAC30k 5, all U2 at move 3; SAC50k
15, **all U2** (13 at move 1, 2 at move 3). All 10 other SAC50k roll-backs (5 U2, 5 U/U', all at move 2) follow a
move-1 U2 roll-back, start from a wrong state and fail `ok_oracle`; G2 then stops (the "2/3 moves recorded" episodes).
The 4 guard stops (SAC50k) are all in such a downstream move 2 U2.

### 2.3 Paired per seed (`FACT`)

| seed | moves | B0 | SAC30k | SAC50k |
|---|---|---|---|---|
| 50000 | U U' U2 | PASS | m3 U2: causal+rollback | m3 U2: rollback |
| 50001 | U U' U | m1 U: core_rot | m1 U: core_rot | m1 U: drift+core_rot |
| 50002 | U2 U2 U' | m1 U2: core_rot | m1 U2: core_rot | m1 U2: drift+rollback+core_rot |
| 50003 | U2 U' U' | m1 U2: core_rot | m1 U2: core_rot | m1 U2: rollback |
| 50007 | U' U2 U' | PASS | m2 U2: core_rot | PASS |
| 50008 | U2 U' U2 | PASS | m3 U2: rollback | m1 U2: rollback |
| 50009 | U' U U2 | PASS | m3 U2: core_rot | m3 U2: core_rot |
| 50010 | U U2 U2 | total core rot 2.09 | m2 U2: core_rot | m1 U: core_rot |
| 50011 | U U U' | PASS | PASS | PASS |
| 50012 | U U2 U | PASS | PASS | PASS |
| 50013 | U2 U2 U2 | PASS | m2 U2: core_rot | m1 U2: rollback |
| 50014 | U U2 U' | PASS | PASS | m2 U2: core_rot |
| 50015 | U U' U | PASS | PASS | PASS |
| 50016 | U' U2 U' | PASS | PASS | m2 U2: core_rot |
| 50017 | U2 U2 U2 | PASS | m2 U2: core_rot | m1 U2: rollback |
| 50018 | U U U' | PASS | PASS | m1 U: drift+core_rot |
| 50019 | U2 U2 U' | PASS | m2 U2: causal+core_rot | m2 U2: core_rot |
| 50021 | U2 U2 U2 | PASS | m2 U2: core_rot | m1 U2: rollback |
| 50022 | U U U | PASS | PASS | PASS |
| 50023 | U2 U' U2 | PASS | PASS | m1 U2: rollback |
| 50025 | U2 U2 U2 | PASS | m2 U2: causal+core_rot | m2 U2: core_rot |
| 50026 | U U2 U2 | PASS | m3 U2: rollback | m2 U2: core_rot |
| 50027 | U' U U2 | m1 U': core_rot | m1 U': core_rot | m1 U': core_rot |
| 50028 | U2 U' U' | PASS | PASS | m1 U2: rollback |
| 50029 | U' U' U | PASS | PASS | PASS |
| 50030 | U2 U U | m1 U2: core_rot | m1 U2: core_rot | m1 U2: rollback+core_rot |
| 50031 | U' U U | PASS | PASS | PASS |
| 50032 | U2 U2 U | m1 U2: core_rot | m1 U2: core_rot | m1 U2: rollback+core_rot |
| 50033 | U U2 U2 | m1 U: core_rot | m1 U: core_rot | m1 U: drift+core_rot |
| 50034 | U U U | m1 U: core_rot | m1 U: core_rot | m1 U: drift+core_rot |
| 50035 | U2 U U | PASS | PASS | m1 U2: rollback |
| 50037 | U2 U2 U' | PASS | m2 U2: core_rot | m1 U2: rollback |
| 50039 | U2 U2 U' | PASS | m2 U2: core_rot | m1 U2: rollback |

On the B0-pass seeds the policies broke (`FACT`):

| policy | broken | first failing check | first failing move |
|---|---|---|---|
| SAC30k | 12 | core_rot 7, causal+core_rot 2, rollback 3 | **U2 in all 12** (move 2: 8, move 3: 4) |
| SAC50k | 17 | rollback 10, core_rot 6, drift+core_rot 1 | **U2 in 16** (move 1: 9, move 2: 5, move 3: 2); move 1 U: 1 (50018) |

- Fixed B0 failures: 0 for both. On the 9 B0-fail seeds the policies fail at the same first move with the same core
  rotation check (SAC50k adds drift on the 4 move-1 U failures and roll-back on 3 of the move-1 U2 ones).
- Sequence effect on B0-pass seeds (`FACT`): SAC50k keeps 0/11 seeds whose move 1 is U2 vs 7/13 otherwise (Fisher exact
  p = 0.006); SAC30k 3/11 vs 9/13 (p = 0.10). Across all pilot seeds SAC50k passes 0/14 sequences with two or three U2
  moves (B0 10/14).

### 2.4 Phase localisation that the rewards allow (`INFERENCE`)

- **Roll-back failures are release failures by definition** (P8; `FACT`). For SAC50k they are the first failure in
  10 of the 17 broken seeds, all on U2. Whether the residual held through P7/P8 drags the layer back, or the layer
  was left in a state that P8 undoes, cannot be decided from the records (no actions, no P7/P8 traces); X3 does.
  `ok_turn_error` and `ok_oracle` at r1 (end of P7) pass in all 15 primary roll-back moves, so the layer was within
  2 deg of the target after the open command and moved back during P8 (`FACT` from the fail reasons).
- **Core-rotation failures start before release.** In-window rewards < -0.1 (larger than any action or F/T penalty,
  so a potential loss; U2 steps j >= 73 excluded because of the wrap) for moves that fail `ok_core_rot`:
  B0 U/U' 5 drops, all at P5 j = 40-41 (the first 0.1 s of the roll; 2 more in 49 clean moves); SAC50k U/U' 14 drops,
  9 at P5 j = 39-41 and 4 in P3/P4; SAC50k U2 11 drops, all in P5 (6 at j = 39-40); SAC30k U/U' 6 drops, all in P3/P4
  (closing and pre-roll hold), U2 4 drops, all in P3. No drop in any clean U2 move. B0's U2 core-rotation failures
  show no in-window drop (their rotation is gradual, late in the roll, or in the release; not resolvable).
- Last P6 action: **not recorded**. Indirect estimate (`INFERENCE`): in the first 10 decisions of move 1 (gripper
  closing, before contact) the policies' reward is lower than B0's by 0.0050/step (30k) and 0.0034/step (50k), which,
  if all of it is the action penalty, bounds |a|^2 <= 3.0 and <= 2.1 of a maximum 6: the deterministic policies
  output sizeable residuals from the first decision on, not only late in the window.

### 2.5 X1 answer (`INFERENCE`)

- The new failures concentrate on **U2**: 16 of 17 (50k) and 12 of 12 (30k) broken B0-pass seeds first fail on a U2
  move; U/U' moves are no worse than B0 except four SAC50k move-1 U failures with drift + core rotation.
- For SAC50k the dominant first failure is a **P8 roll-back of a U2 at move 1** (10/17 broken seeds); everything
  after it (wrong state, oracle failure, guard stops, 12-43 deg cubie misalignment) is downstream. For SAC30k the
  dominant first failure is **core rotation on move 2 U2** (9/12), which the rewards place at or before the roll
  start, not in release.
- So release is where most SAC50k failures start, but not most SAC30k failures; and the U2 specificity matches the
  U2 layer-angle wrap (§1) at least as well as it matches release exposure.

## 3. X4: do critic-missing episode quantities predict the outcome?

### 3.1 The outcome is often already decided while the critic sees a live-looking state (`FACT`)

| arm | fail decided at move 1 / 2 / 3 / only at the end | decisions after the fail was decided | share of all decisions |
|---|---|---|---|
| B0 | 8 / 0 / 0 / 1 | 1140 | 15.6 % |
| SAC30k | 8 / 9 / 4 / 0 | 1825 | 25.0 % |
| SAC50k | 19 / 5 / 2 / 0 | 2250 | 35.3 % |

### 3.2 The failure probability depends on the move index (`FACT` counts)

P(episode fails | all earlier moves clean), at the start of move k:

| arm | k = 1 | k = 2 | k = 3 |
|---|---|---|---|
| B0 | 9/33 = 27 % [15, 44] | 1/25 = 4 % [1, 20] | 1/25 = 4 % [1, 20] |
| SAC30k | 21/33 = 64 % [47, 78] | 13/25 = 52 % [33, 70] | 4/16 = 25 % [10, 49] |
| SAC50k | 26/33 = 79 % [62, 89] | 7/14 = 50 % [27, 73] | 2/9 = 22 % [6, 55] |

(Wilson 95 % intervals.) `INFERENCE`: identical per-move critic inputs (the critic sees the current move's type and
phase through the actor vector, not its index) map to different returns depending on move index and earlier-move
results; for B0 the value at the start of a clean move 2 or 3 is very different from that at move 1 or after a
failed move 1. This is state aliasing that D1 (critic context) addresses.

### 3.3 Cumulative quantities vs. what the critic sees (B0 only, `INFERENCE`)

Per-move reward sums are the only per-move quantities available. For B0 (no action penalty), the sum over move k is
a potential composite Phi = P - 0.5 slip_mm - 0.25 core_rot_deg - 0.5 drift_deg (minus F/T penalties); its parts
cannot be separated. C* = the same sum without the steps affected by the U2 wrap (U2 steps j >= 73 and the U2
release step). AUC = probability that a passing episode scores higher than a failing one (24 pass, 9 fail).

| feature (critic-missing unless marked) | AUC | Mann-Whitney p |
|---|---|---|
| C*_1 (after move 1, wrap-free) | 0.99 | < 0.001 |
| C*_1 + C*_2 (after move 2, wrap-free) | 0.99 | < 0.001 |
| C_1 + C_2 (after move 2, raw, incl. the wrap) | 0.90 | < 0.001 |
| t0 offset (critic sees) | 0.58 | 0.51 |
| misalignment bound m (critic sees) | 0.66 | 0.16 |
| number of U2 moves in the sequence | 0.48 | 0.88 |

Logistic fits (standardised features; leave-one-out AUC): t0 offset + m 0.42; C_1 + C_2 0.88; C*_1 + C*_2 0.92 (coef
+5.8, SE 3.2); all three together 1.00 with unstable coefficients (near-complete separation).

Caveats (`INFERENCE`): the composite contains core rotation, the quantity that defines 8 of the 9 B0 failures, so a
high AUC is close to built in; what it shows is that the deciding information exists in the potentials but is reset
at every move start in the critic input (the critic sees `rot_vec` during a move, not after it). n = 33 with 9
failures; one training seed; B0 only (the policies' sums include unknown action penalties).
**Not answerable from the records**: "does cumulative core rotation after move 2 predict a final fail" as asked,
because per-move core rotation is not stored and the total is printed only when it exceeds 2 deg. Only one episode
in all three arms fails on a trial total alone (B0 50010, 2.09 deg, every move within 2 deg); in every other episode
the trial-level total coincides with a per-move failure.

### 3.4 Training log (`episodes.csv`; `FACT` counts, fits `INFERENCE`)

| phase | 0 U2 | 1 U2 | 2-3 U2 | move 1 = U2 | move 1 != U2 |
|---|---|---|---|---|---|
| pre-fill (B0), pass | 10/13 (77 %) | 15/17 (88 %) | 7/11 (64 %) | 12/16 (75 %) | 20/25 (80 %) |
| train (stochastic SAC), pass | 38/70 (54 %) | 32/103 (31 %) | **5/63 (8 %)** | 15/85 (18 %) | 60/151 (40 %) |

Logistic on standardised features: train phase (n = 236) number of U2 -1.02 (SE 0.19), m -0.17 (0.15), timesteps
+0.33 (0.16), leave-one-out AUC 0.73; pre-fill (n = 41) no usable signal (LOO AUC 0.23). `INFERENCE`: the training-phase
degradation was U2-specific throughout training, not something that appeared only in the deterministic evaluation;
B0 has no comparable U2 penalty.

## 4. What the records cannot answer

- The last P6 action and any action or observation (not stored by `eval_policy.py`).
- Numeric per-move G2 measurements (core rotation, slip, turn error, roll-back angle, guard-stop roll angle): computed
  in the child, dropped by `g3_env.step`.
- Whether a U2 roll-back is caused by the residual during release (P7/P8) or by the layer state at the open command;
  and how much of the U2 degradation is due to the wrap artifact vs. release exposure vs. exploration (X2/X3).
- Separating layer progress, slip, core rotation and drift inside any reward value.
- Anything about other training seeds.

## 5. Proposals (`PROPOSAL`; each needs the user's approval; no file was changed)

1. **Fix the U2 layer angle before pilot 2** and before using `phi_frac`/`remaining_frac` as critic inputs: average
   the per-cubie angles relative to the target (wrap each cubie's error as `two_arm.py:828` does), or unwrap each
   cubie separately. A test: a synthetic layer at -179.5 / -180.5 deg per cubie must give P within 0.01 of 1. Report
   the change as a reward/critic correction in the decision log (env spec §5).
2. Keep X3 as planned; with the wrap fixed, a pilot-2 result can separate the two U2 mechanisms. A cheap extra check
   once X3's records exist: whether `tail="zero"` / `"p6ramp"` removes the U2 roll-backs of the 50k policy with the
   reward unchanged (the deterministic policy does not see the reward, so X3 tests release alone).
3. In future evaluations, store G2's `per_move` block and the actions (about 1.5 k floats per episode) in each
   `ep_*.json`, so that X1/X4 can be answered numerically without re-simulation.
