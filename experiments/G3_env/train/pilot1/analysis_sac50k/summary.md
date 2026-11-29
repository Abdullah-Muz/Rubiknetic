# G3 SAC pilot analysis (UNSCORED pilot; P-151)

Generated 2026-11-29 11:35:42 by `experiments/G3_env/pilot_analysis/analyze_pilot.py`. Labels: `FACT` = counted from the files; `INFERENCE` = a reading of those counts. This is a single-seed pilot on 40 evaluation starts: it informs the choice of the per-seed budget (1e5 vs 2e5, P-151, the user's decision) and is not a G3 result.

## Inputs and run status (`FACT`)
- Run: `/home/fwdev/g3pilot_sac`; evaluation: `/home/fwdev/g3pilot_eval_sac50k`; B0: `experiments/G3_env/b0_rate/results`.
- Configuration: steps 50000, pre-fill 10000, n_envs 8, seed 0, block pilot_train (seed_lo 200000, from config block), gamma 0.995, log_std -1.0.
- Finished: config 'finished' = True, final_model.zip present = True; checkpoints: sac_10000_steps.zip, sac_20000_steps.zip, sac_30000_steps.zip, sac_40000_steps.zip, sac_50000_steps.zip; episodes.csv modified 2026-11-29 07:11:46.
- episodes.csv: 277 rows (41 pre-fill, 236 train).
- SB3 progress log: 59 rows from 1 file(s).

## Training episodes (`FACT`)
Pass = G2 pass. Fail = G2 fail at the natural end, or an early terminal (train mode ends an episode only when G2 failure is certain). Voids are unscored. Train-phase episodes use SAC's **stochastic** policy (exploration noise) on training seeds, so they do not measure the deterministic policy.

| Phase | Scored | G2 pass, Wilson 95 % | Early terminal | Natural-end fail | Mid-episode void | Mean return |
|---|---|---|---|---|---|---|
| pre-fill (B0, zero residual) | 41 | 32/41 = 78.0 % [63.3, 88.0] | 0 | 9 | 0 | 4.26 |
| train | 236 | 75/236 = 31.8 % [26.2, 38.0] | 1 | 160 | 0 | -2.3 |

Early-terminal reasons (an episode can have several; all phases): magnet_missing 0, contact 0, pen 0, guard 1, magnet_validity 0.

**Void starts (seed gaps):** 33 (pre-fill 4, at the pre-fill/train boundary 2, train 27); 8 seed(s) counted as abandoned, not void (one per environment at the pre-fill/train reset, plus any from a resume log). `INFERENCE` on method: a gap is attributed to a void start because each environment takes its seeds in a fixed stride and logs every finished episode; the in-progress episode at the end of the log leaves no gap.

### Train phase by quarter of the timestep budget

| Quarter | Timesteps | Scored | G2 pass, Wilson 95 % | Early terminal | Mean return |
|---|---|---|---|---|---|
| 1 | 0-12500 | 55 | 16/55 = 29.1 % [18.8, 42.1] | 0 | -2.7 |
| 2 | 12500-25000 | 60 | 13/60 = 21.7 % [13.1, 33.6] | 0 | -3.51 |
| 3 | 25000-37500 | 62 | 21/62 = 33.9 % [23.3, 46.3] | 0 | -2 |
| 4 | 37500-50000 | 59 | 25/59 = 42.4 % [30.6, 55.1] | 1 | -1.02 |

### By misalignment bound m

| Phase | m (deg) | Scored | G2 pass, Wilson 95 % |
|---|---|---|---|
| prefill | 3-4 | 19 | 14/19 = 73.7 % [51.2, 88.2] |
| prefill | 4-5 | 14 | 12/14 = 85.7 % [60.1, 96.0] |
| prefill | 5-6 | 8 | 6/8 = 75.0 % [40.9, 92.9] |
| train | 3-4 | 91 | 31/91 = 34.1 % [25.2, 44.3] |
| train | 4-5 | 83 | 22/83 = 26.5 % [18.2, 36.9] |
| train | 5-6 | 62 | 22/62 = 35.5 % [24.7, 47.9] |

### Throughput
- Train phase, least-squares slope of timesteps on wall time: 2.21 transitions/s (includes learner time and void starts). P-150 measured 2.65 decisions/s for B0 alone at 8 environments.
- Pre-fill: 8795 decisions in completed episodes by 5.9e+03 s = 1.49 /s (a lower bound: unfinished episodes are not counted).
- Last logged episode at 2.91e+04 s wall time. Per-bin values: `throughput.csv`, `throughput.svg`.

### SAC statistics (SB3 log)
- `train/ent_coef`: first 0.596 (at 1.72e+03 steps), last 0.00175 (at 4.97e+04), range 0.00135 to 0.596, 59 rows.
- `train/actor_loss`: first -29.9 (at 1.72e+03 steps), last -22.5 (at 4.97e+04), range -50.1 to -22.5, 59 rows.
- `train/critic_loss`: first 1 (at 1.72e+03 steps), last 0.598 (at 4.97e+04), range 0.238 to 6.06, 59 rows.
- `train/ent_coef_loss`: first -5.19 (at 1.72e+03 steps), last -0.322 (at 4.97e+04), range -31.2 to 6.27, 59 rows.

## B0 reference on the pilot seeds (`FACT`, `b0_rate/results`)
- Seeds 50000-50039: 33 scored, 7 void starts, 0 missing; G2 pass 24/33 = 72.7 % [55.8, 84.9].

## Pilot evaluation vs B0, paired by start seed (`FACT`)
Only seeds scored in both arms with the same start specification are paired. Void starts are excluded (ENV_SPEC §2.1). Truncated (T8) or missing pilot episodes are unscored and listed; a sensitivity line counts them as pilot failures (the pre-registration draft proposes this for a non-finite action).

- Pairs: 33 of 40 seeds. Both pass 7, B0 fail / pilot pass (b) 0, B0 pass / pilot fail (c) 17, both fail 9.
- B0 on the pairs: 24/33 = 72.7 % [55.8, 84.9]; pilot: 7/33 = 21.2 % [10.7, 37.8].
- Exact two-sided McNemar on the 17 discordant pairs: p = 1.526e-05.
- Each arm on all its scored seeds in the range: B0 24/33 = 72.7 % [55.8, 84.9] (status {'scored': 33, 'void_start': 7}); pilot 7/33 = 21.2 % [10.7, 37.8] (status {'scored': 33, 'void_start': 7}).
- Excluded seeds: 50004 (B0 void_start, pilot void_start), 50005 (B0 void_start, pilot void_start), 50006 (B0 void_start, pilot void_start), 50020 (B0 void_start, pilot void_start), 50024 (B0 void_start, pilot void_start), 50036 (B0 void_start, pilot void_start), 50038 (B0 void_start, pilot void_start).
- Sensitivity, unscored pilot episodes counted as failures (seeds none): b 0, c 17, p = 1.526e-05.
- Episode return, pilot minus B0, on 33 pairs: mean -6.56; pilot higher on 0.

| m (deg) | Pairs | B0 pass | Pilot pass | b | c | McNemar p |
|---|---|---|---|---|---|---|
| 3-4 | 6 | 6 | 2 | 0 | 4 | 0.125 |
| 4-5 | 14 | 9 | 3 | 0 | 6 | 0.0312 |
| 5-6 | 13 | 9 | 2 | 0 | 7 | 0.0156 |

Discordant seeds:

| Seed | m (deg) | Moves | Pair | B0 fail reasons | Pilot fail reasons |
|---|---|---|---|---|---|
| 50000 | 4.57 | U U' U2 | b0_pass_pilot_fail | - | move 3 U2: ok_rollback; final state does not match the oracle |
| 50008 | 5.02 | U2 U' U2 | b0_pass_pilot_fail | - | 2/3 moves recorded; move 1 U2: ok_rollback; move 2 U': ok_oracle, ok_rollback; final state does not match the oracle; a cubie is misaligned by 43.33 deg at the end |
| 50009 | 3.05 | U' U U2 | b0_pass_pilot_fail | - | move 3 U2: ok_core_rot; total core rotation 2.06 deg |
| 50013 | 4.19 | U2 U2 U2 | b0_pass_pilot_fail | - | 2/3 moves recorded; move 1 U2: ok_rollback; move 2 U2: ok_oracle, ok_turn_error, ok_drift, ok_core_rot, guard stop; total core rotation 2.94 deg |
| 50014 | 5.11 | U U2 U' | b0_pass_pilot_fail | - | move 2 U2: ok_core_rot |
| 50016 | 4.75 | U' U2 U' | b0_pass_pilot_fail | - | move 2 U2: ok_core_rot |
| 50017 | 4.37 | U2 U2 U2 | b0_pass_pilot_fail | - | 2/3 moves recorded; move 1 U2: ok_rollback; move 2 U2: ok_oracle, ok_turn_error, ok_rollback, ok_core_rot, guard stop; final state does not match the oracle; a cubie is misaligned by 13.67 deg at the end |
| 50018 | 4.38 | U U U' | b0_pass_pilot_fail | - | move 1 U: ok_drift, ok_core_rot; move 2 U: ok_core_rot |
| 50019 | 3.95 | U2 U2 U' | b0_pass_pilot_fail | - | move 2 U2: ok_core_rot |
| 50021 | 4.26 | U2 U2 U2 | b0_pass_pilot_fail | - | 2/3 moves recorded; move 1 U2: ok_rollback; move 2 U2: ok_oracle, ok_turn_error, ok_rollback, ok_core_rot; final state does not match the oracle; total core rotation 2.10 deg; a cubie is misaligned by 35.50 deg at the end |
| 50023 | 5.06 | U2 U' U2 | b0_pass_pilot_fail | - | 2/3 moves recorded; move 1 U2: ok_rollback; move 2 U': ok_oracle, ok_rollback; final state does not match the oracle; a cubie is misaligned by 41.98 deg at the end |
| 50025 | 5.58 | U2 U2 U2 | b0_pass_pilot_fail | - | move 2 U2: ok_core_rot |
| 50026 | 3.86 | U U2 U2 | b0_pass_pilot_fail | - | move 2 U2: ok_core_rot |
| 50028 | 5.51 | U2 U' U' | b0_pass_pilot_fail | - | 2/3 moves recorded; move 1 U2: ok_rollback; move 2 U': ok_oracle, ok_rollback; final state does not match the oracle; a cubie is misaligned by 33.99 deg at the end |
| 50035 | 5.63 | U2 U U | b0_pass_pilot_fail | - | 2/3 moves recorded; move 1 U2: ok_rollback; move 2 U: ok_oracle, ok_rollback; final state does not match the oracle; a cubie is misaligned by 39.82 deg at the end |
| 50037 | 3.43 | U2 U2 U' | b0_pass_pilot_fail | - | 2/3 moves recorded; move 1 U2: ok_rollback; move 2 U2: ok_oracle, ok_turn_error, ok_rollback, ok_core_rot, guard stop; final state does not match the oracle; a cubie is misaligned by 13.12 deg at the end |
| 50039 | 5.69 | U2 U2 U' | b0_pass_pilot_fail | - | 2/3 moves recorded; move 1 U2: ok_rollback; move 2 U2: ok_oracle, ok_drift, ok_rollback, ok_core_rot; final state does not match the oracle; total core rotation 2.34 deg; a cubie is misaligned by 41.06 deg at the end |

## Statements

- `FACT`: pre-fill (B0) G2 pass rate 32/41 = 78.0 % [63.3, 88.0]; train-phase 75/236 = 31.8 % [26.2, 38.0].
- `INFERENCE`: the pre-fill B0 rate on training seeds and B0 on the pilot seeds (73 %) have overlapping Wilson intervals; these small samples do not show a difficulty difference between the seed blocks.
- `INFERENCE`: the last train quarter with data (Q4, 25/59 = 42.4 % [30.6, 55.1]) and the pre-fill rate have non-overlapping Wilson intervals; this suggests a change during training, measured under exploration noise on training seeds.
- `INFERENCE` (crude: least squares on 0/1 outcomes, normal interval, correlated episodes): pass-rate slope over all train episodes = +4.0 percentage points per 10k steps [-0.2, +8.2], n = 236. The interval includes 0.
- `INFERENCE` (crude: least squares on 0/1 outcomes, normal interval, correlated episodes): pass-rate slope over second half of the budget = +6.7 percentage points per 10k steps [-5.4, +18.7], n = 121. The interval includes 0.
- `FACT`: on 33 paired seeds the pilot policy passed 7 and B0 24; discordant b = 0, c = 17, exact McNemar p = 1.53e-05.
- `INFERENCE`: an exact two-sided p < 0.05 needs at least 6 discordant pairs all in one direction; with 17 discordant pair(s) this pilot can, in principle. A p >= 0.05 here does not show that the policy equals B0, and a p < 0.05 on one seed and 40 starts is not a pre-registered result.
- `INFERENCE`: the per-seed budget choice (1e5 vs 2e5) rests with the user (P-151). This report gives the curve and the pilot comparison only; it does not recommend a budget.

## Files
`summary.json`, `episodes_parsed.csv`, `rolling_by_episode.csv`, `bins_by_timesteps.csv`, `by_mis_bin_training.csv`, `throughput.csv`, `void_starts.csv`, `sac_progress.csv` (if logged), `paired_per_seed.csv` / `paired_by_mis_bin.csv` (with --eval); charts `learning_curve.svg`, `rolling_pass_by_episode.svg`, `rolling_return_by_episode.svg`, `throughput.svg`, `sac_*.svg`, `paired_rates.svg` (with --eval).
