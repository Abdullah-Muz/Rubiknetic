# G3 SAC pilot analysis (UNSCORED tooling; P-151)

`analyze_pilot.py` turns the 50k-step SAC pilot's logs into (a) the learning curve and (b) a paired comparison of the
pilot policy with B0 on pilot seeds 50000–50039, so the user can choose the per-seed training budget (1e5 or 2e5
steps, P-151). It is analysis only: it runs no simulation, reads its inputs read-only, refuses an `--out` inside
`--run` or `--eval`, and uses the standard library only (the project venv has no matplotlib or pandas; nothing was
added). Charts are hand-written SVG with light and dark styles.

Tests: `tests/test_g3_pilot_analysis.py` (synthetic data, about 2 s; also checks that the committed B0 results read as
P-150 states: 33 scored, 24 pass, 7 void).

## Usage (WSL, repo root)

```
# training curve only (works on a partial, live run; numbers are then marked partial)
nice -n 19 ~/.venvs/rubiknetic/bin/python experiments/G3_env/pilot_analysis/analyze_pilot.py \
    --run /home/fwdev/g3pilot_sac --out ~/g3pilot_analysis

# after the pilot evaluation
#   eval_policy.py --model /home/fwdev/g3pilot_sac/final_model.zip --seeds 50000 50039 --block pilot --n-par 8 --out EVALDIR
nice -n 19 ~/.venvs/rubiknetic/bin/python experiments/G3_env/pilot_analysis/analyze_pilot.py \
    --run /home/fwdev/g3pilot_sac --eval EVALDIR --b0 experiments/G3_env/b0_rate/results --out ~/g3pilot_analysis
```

train_sac.py writes `"finished"` into `config.json` as its last step (after `final_model.zip`), so a wait-then-analyse
command is `until grep -q '"finished"' /home/fwdev/g3pilot_sac/config.json; do sleep 600; done; <command above>`.

Options: `--seeds LO HI` (evaluation range, default 50000 50039), `--window` (rolling window in scored episodes,
default 50), `--ts-bin` (timestep bin, default 5000), `--wall-bin` (seconds, default 3600), `--seed-lo` / `--n-envs`
(override the values taken from `config.json` and `residual_arm.SEED_BLOCKS`, which is parsed with `ast`, not
imported).

## Outputs (in `--out`)

| File | Content |
|---|---|
| `summary.md` | Numbers and plain statements labelled `FACT` / `INFERENCE`; run status (partial or finished) |
| `summary.json` | Everything in `summary.md`, machine-readable |
| `rolling_by_episode.csv`, `rolling_pass_by_episode.svg`, `rolling_return_by_episode.svg` | Trailing window over scored episodes in completion order: G2 pass rate (Wilson), mean return, early-terminal rate per reason |
| `bins_by_timesteps.csv`, `learning_curve.svg` | Pre-fill as one bin, then train-phase timestep bins: pass rate (Wilson), return, early terminals per reason, mid-episode voids, void starts, decisions |
| `by_mis_bin_training.csv` | Pre-fill and train pass rate per misalignment bound bin (3–4, 4–5, 5–6°) |
| `throughput.csv`, `throughput.svg` | Decisions of completed episodes per wall-clock bin, and train transitions/s from the `timesteps` column |
| `void_starts.csv` | Every inferred void start (env, seed, phase) and every seed counted as abandoned |
| `sac_progress.csv`, `sac_ent_coef.svg`, `sac_actor_loss.svg`, `sac_critic_loss.svg` | SB3's log (`sb3_log/progress.csv`, or `sb3_log/seg_*/progress.csv` for train.py runs); a "no data yet" chart before learning starts |
| `paired_per_seed.csv`, `paired_by_mis_bin.csv`, `paired_rates.svg` | With `--eval`: per-seed B0 vs pilot outcomes, fail reasons, returns |
| `episodes_parsed.csv` | The parsed and classified episode rows |

## Definitions

- **Training episode outcome:** pass = `g2_pass` True; fail = `g2_pass` False, or an early terminal (train mode ends
  an episode early only when G2 failure is certain, ENV_SPEC T3–T7); a non-empty `void` column (T8, harness fault) is
  an unscored mid-episode void. A row with neither a G2 result nor an early terminal is also unscored.
- **Void starts** leave no row. Environment *i* takes seeds `lo+i, lo+i+n, ...` (`train_sac.make_env`), so a
  missing seed in that sequence, below the environment's last logged seed, is a void start, with two exceptions:
  - at the pre-fill → train boundary, SB3's `learn()` resets the vector environment, and each environment abandons
    exactly one episode (its current one; `G3Env.reset` stops it and takes the prefetched next seed). One seed of each
    environment's boundary gap is therefore counted as abandoned; the rest of that gap counts as void starts with
    phase `boundary` (which seed was abandoned is not identifiable). An environment with no seed skipped at the
    boundary is reported as an anomaly;
  - seeds listed in train.py's `resume_log.jsonl` (`resume.skipped_in_progress`, `ppo_rollout_discarded`,
    `discarded_rows`) count as abandoned.
  Seeds out of an environment's stride, repeated, or not increasing in completion order are reported as anomalies.
- **Paired comparison:** only seeds scored in both arms with the same start specification (misalignment bound and
  moves) are paired. Void starts are excluded (ENV_SPEC §2.1). A void start in one arm only is flagged, because the
  start screening runs with the residual exactly 0 and should not depend on the policy. Truncated (T8), missing or
  unreadable pilot episodes are excluded and listed; a sensitivity line counts them as pilot failures (the G3
  pre-registration draft proposes that for a non-finite action). If the evaluation's `summary.json` disagrees with
  its per-episode files, that is flagged too.
- **Statistics:** Wilson 95 % intervals (z = 1.959964); exact two-sided McNemar on the discordant pairs,
  p = min(1, 2·P(X ≤ min(b, c))), X ~ Bin(b + c, ½), p = 1 if b + c = 0 (pre-registration draft §4.4); a crude
  least-squares slope of pass (0/1) on timesteps with a normal interval, for the whole train phase and its second half.
  At least 6 discordant pairs, all in one direction, are needed for p < 0.05.

## Limits

- **A pilot, not a result.** One learner seed, 40 evaluation starts (33 scored for B0). The comparison and the
  learning curve inform the budget choice; they are not G3 evidence, and the script recommends no budget.
- **Train-phase pass rates use SAC's stochastic policy** (exploration noise) on training seeds (block `pilot_train`);
  they are not the deterministic policy's success rate and are not paired with B0. The pre-fill rate (zero residual)
  is B0 on the same training-seed stream, but on different seeds than the pilot-seed B0 reference.
- The void-start count rests on the seed-stride inference above; a run with a different seed assignment needs
  `--seed-lo` / `--n-envs` or a code change. The in-progress episode of each environment at the end of the log is
  not counted.
- Throughput from completed episodes attributes all of an episode's decisions to its completion time (lumpy at short
  bins) and misses unfinished and abandoned episodes; the train-phase `timesteps` slope counts every transition.
- The slope interval treats correlated episodes as independent and 0/1 outcomes with a normal approximation.
- SB3's `time/*` entries in the log are not interpreted.
