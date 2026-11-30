# G3 SAC pilot analysis (UNSCORED pilot; P-151)

Generated 2026-11-30 14:39:45 by `experiments/G3_env/pilot_analysis/analyze_pilot.py`. Labels: `FACT` = counted from the files; `INFERENCE` = a reading of those counts. This is a single-seed pilot on 40 evaluation starts: it informs the choice of the per-seed budget (1e5 vs 2e5, P-151, the user's decision) and is not a G3 result.

## Inputs and run status (`FACT`)
- Run: `/home/fwdev/g3pilot2_sac`; evaluation: `/home/fwdev/g3pilot2_eval_ck30000`; B0: `/mnt/c/dev/Rubiknetic/experiments/G3_env/b0_rate/results`.
- Configuration: steps 50000, pre-fill 10000, n_envs 8, seed 0, block pilot_train (seed_lo 200000, from config block), gamma 0.995, log_std -2.0.
- Finished: config 'finished' = True, final_model.zip present = True; checkpoints: sac_10000_steps.zip, sac_20000_steps.zip, sac_30000_steps.zip, sac_40000_steps.zip, sac_50000_steps.zip; episodes.csv modified 2026-11-30 11:15:57.
- episodes.csv: 317 rows (47 pre-fill, 270 train).
- SB3 progress log: 67 rows from 1 file(s).

## Training episodes (`FACT`)
Pass = G2 pass. Fail = G2 fail at the natural end, or an early terminal (train mode ends an episode only when G2 failure is certain). Voids are unscored. Train-phase episodes use SAC's **stochastic** policy (exploration noise) on training seeds, so they do not measure the deterministic policy.

| Phase | Scored | G2 pass, Wilson 95 % | Early terminal | Natural-end fail | Mid-episode void | Mean return |
|---|---|---|---|---|---|---|
| pre-fill (B0, zero residual) | 47 | 37/47 = 78.7 % [65.1, 88.0] | 9 | 1 | 0 | 4.68 |
| train | 270 | 149/270 = 55.2 % [49.2, 61.0] | 110 | 11 | 0 | 1.34 |

Early-terminal reasons (an episode can have several; all phases): magnet_missing 0, contact 0, pen 0, guard 0, magnet_validity 0, move_fail 119.

**Void starts (seed gaps):** 37 (pre-fill 5, at the pre-fill/train boundary 1, train 31); 8 seed(s) counted as abandoned, not void (one per environment at the pre-fill/train reset, plus any from a resume log). `INFERENCE` on method: a gap is attributed to a void start because each environment takes its seeds in a fixed stride and logs every finished episode; the in-progress episode at the end of the log leaves no gap.

### Train phase by quarter of the timestep budget

| Quarter | Timesteps | Scored | G2 pass, Wilson 95 % | Early terminal | Mean return |
|---|---|---|---|---|---|
| 1 | 0-12500 | 58 | 37/58 = 63.8 % [50.9, 74.9] | 18 | 2.78 |
| 2 | 12500-25000 | 72 | 41/72 = 56.9 % [45.4, 67.7] | 29 | 1.37 |
| 3 | 25000-37500 | 73 | 31/73 = 42.5 % [31.8, 53.9] | 38 | -0.324 |
| 4 | 37500-50000 | 67 | 40/67 = 59.7 % [47.7, 70.6] | 25 | 1.87 |

### By misalignment bound m

| Phase | m (deg) | Scored | G2 pass, Wilson 95 % |
|---|---|---|---|
| prefill | 3-4 | 21 | 16/21 = 76.2 % [54.9, 89.4] |
| prefill | 4-5 | 15 | 12/15 = 80.0 % [54.8, 93.0] |
| prefill | 5-6 | 11 | 9/11 = 81.8 % [52.3, 94.9] |
| train | 3-4 | 104 | 61/104 = 58.7 % [49.0, 67.6] |
| train | 4-5 | 98 | 52/98 = 53.1 % [43.3, 62.6] |
| train | 5-6 | 68 | 36/68 = 52.9 % [41.2, 64.3] |

### Throughput
- Train phase, least-squares slope of timesteps on wall time: 0.829 transitions/s (includes learner time and void starts). P-150 measured 2.65 decisions/s for B0 alone at 8 environments.
- Pre-fill: 8945 decisions in completed episodes by 3.58e+03 s = 2.5 /s (a lower bound: unfinished episodes are not counted).
- Last logged episode at 4.63e+04 s wall time. Per-bin values: `throughput.csv`, `throughput.svg`.

### SAC statistics (SB3 log)
- `train/ent_coef`: first 0.05 (at 1.72e+03 steps), last 0.000715 (at 4.88e+04), range 0.000715 to 0.05, 67 rows.
- `train/actor_loss`: first 3.01 (at 3.28e+03 steps), last -3.54 (at 4.88e+04), range -3.58 to 3.68, 65 rows.
- `train/critic_loss`: first 0.0235 (at 1.72e+03 steps), last 0.0319 (at 4.88e+04), range 0.00956 to 0.0592, 67 rows.
- `train/ent_coef_loss`: first -6.84 (at 3.28e+03 steps), last 0.236 (at 4.88e+04), range -7.09 to 4.29, 65 rows.

## B0 reference on the pilot seeds (`FACT`, `b0_rate/results`)
- Seeds 50000-50039: 33 scored, 7 void starts, 0 missing; G2 pass 24/33 = 72.7 % [55.8, 84.9].

## Pilot evaluation vs B0, paired by start seed (`FACT`)
Only seeds scored in both arms with the same start specification are paired. Void starts are excluded (ENV_SPEC §2.1). Truncated (T8) or missing pilot episodes are unscored and listed; a sensitivity line counts them as pilot failures (the pre-registration draft proposes this for a non-finite action).

- Pairs: 33 of 40 seeds. Both pass 11, B0 fail / pilot pass (b) 0, B0 pass / pilot fail (c) 13, both fail 9.
- B0 on the pairs: 24/33 = 72.7 % [55.8, 84.9]; pilot: 11/33 = 33.3 % [19.8, 50.4].
- Exact two-sided McNemar on the 13 discordant pairs: p = 0.0002441.
- Each arm on all its scored seeds in the range: B0 24/33 = 72.7 % [55.8, 84.9] (status {'scored': 33, 'void_start': 7}); pilot 11/33 = 33.3 % [19.8, 50.4] (status {'scored': 33, 'void_start': 7}).
- Excluded seeds: 50004 (B0 void_start, pilot void_start), 50005 (B0 void_start, pilot void_start), 50006 (B0 void_start, pilot void_start), 50020 (B0 void_start, pilot void_start), 50024 (B0 void_start, pilot void_start), 50036 (B0 void_start, pilot void_start), 50038 (B0 void_start, pilot void_start).
- Sensitivity, unscored pilot episodes counted as failures (seeds none): b 0, c 13, p = 0.0002441.
- Episode return, pilot minus B0, on 33 pairs: mean -4.73; pilot higher on 6.

| m (deg) | Pairs | B0 pass | Pilot pass | b | c | McNemar p |
|---|---|---|---|---|---|---|
| 3-4 | 6 | 6 | 4 | 0 | 2 | 0.5 |
| 4-5 | 14 | 9 | 2 | 0 | 7 | 0.0156 |
| 5-6 | 13 | 9 | 5 | 0 | 4 | 0.125 |

Discordant seeds:

| Seed | m (deg) | Moves | Pair | B0 fail reasons | Pilot fail reasons |
|---|---|---|---|---|---|
| 50007 | 5.05 | U' U2 U' | b0_pass_pilot_fail | - | move 2 U2: ok_core_rot |
| 50011 | 4.93 | U U U' | b0_pass_pilot_fail | - | move 2 U: ok_core_rot |
| 50012 | 4.33 | U U2 U | b0_pass_pilot_fail | - | move 2 U2: ok_core_rot |
| 50013 | 4.19 | U2 U2 U2 | b0_pass_pilot_fail | - | move 3 U2: ok_core_rot; total core rotation 2.57 deg |
| 50014 | 5.11 | U U2 U' | b0_pass_pilot_fail | - | move 2 U2: ok_core_rot |
| 50016 | 4.75 | U' U2 U' | b0_pass_pilot_fail | - | total core rotation 2.08 deg |
| 50017 | 4.37 | U2 U2 U2 | b0_pass_pilot_fail | - | move 3 U2: ok_core_rot; total core rotation 2.27 deg |
| 50018 | 4.38 | U U U' | b0_pass_pilot_fail | - | move 1 U: ok_core_rot; move 2 U: ok_core_rot; total core rotation 2.28 deg |
| 50021 | 4.26 | U2 U2 U2 | b0_pass_pilot_fail | - | total core rotation 2.09 deg |
| 50022 | 3.76 | U U U | b0_pass_pilot_fail | - | move 2 U: ok_core_rot |
| 50023 | 5.06 | U2 U' U2 | b0_pass_pilot_fail | - | move 3 U2: ok_core_rot |
| 50025 | 5.58 | U2 U2 U2 | b0_pass_pilot_fail | - | total core rotation 2.03 deg |
| 50026 | 3.86 | U U2 U2 | b0_pass_pilot_fail | - | move 2 U2: ok_core_rot; move 3 U2: ok_core_rot |

## Statements

- `FACT`: pre-fill (B0) G2 pass rate 37/47 = 78.7 % [65.1, 88.0]; train-phase 149/270 = 55.2 % [49.2, 61.0].
- `INFERENCE`: the pre-fill B0 rate on training seeds and B0 on the pilot seeds (73 %) have overlapping Wilson intervals; these small samples do not show a difficulty difference between the seed blocks.
- `INFERENCE`: the last train quarter with data (Q4, 40/67 = 59.7 % [47.7, 70.6]) and the pre-fill rate have overlapping Wilson intervals; the training curve alone does not show a change in G2 pass rate.
- `INFERENCE` (crude: least squares on 0/1 outcomes, normal interval, correlated episodes): pass-rate slope over all train episodes = -2.2 percentage points per 10k steps [-6.5, +2.1], n = 270. The interval includes 0.
- `INFERENCE` (crude: least squares on 0/1 outcomes, normal interval, correlated episodes): pass-rate slope over second half of the budget = +13.0 percentage points per 10k steps [+1.0, +25.0], n = 140. The interval excludes 0.
- `FACT`: on 33 paired seeds the pilot policy passed 11 and B0 24; discordant b = 0, c = 13, exact McNemar p = 0.000244.
- `INFERENCE`: an exact two-sided p < 0.05 needs at least 6 discordant pairs all in one direction; with 13 discordant pair(s) this pilot can, in principle. A p >= 0.05 here does not show that the policy equals B0, and a p < 0.05 on one seed and 40 starts is not a pre-registered result.
- `INFERENCE`: the per-seed budget choice (1e5 vs 2e5) rests with the user (P-151). This report gives the curve and the pilot comparison only; it does not recommend a budget.

## Files
`summary.json`, `episodes_parsed.csv`, `rolling_by_episode.csv`, `bins_by_timesteps.csv`, `by_mis_bin_training.csv`, `throughput.csv`, `void_starts.csv`, `sac_progress.csv` (if logged), `paired_per_seed.csv` / `paired_by_mis_bin.csv` (with --eval); charts `learning_curve.svg`, `rolling_pass_by_episode.svg`, `rolling_return_by_episode.svg`, `throughput.svg`, `sac_*.svg`, `paired_rates.svg` (with --eval).
