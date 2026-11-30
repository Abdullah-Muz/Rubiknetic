# G3 training scripts (UNSCORED tooling; P-146 D4/D5, P-151)

| File | Role |
| --- | --- |
| `train_sac.py` | The **pilot's** SAC trainer (P-151). Pilot-2 options added (defaults = pilot 1); it builds its model with `sac_variants.build_sac`. |
| `sac_variants.py` | Shared SAC construction and the pilot-2 SAC options (P-154 C1/C3): `--ent-coef-init`, `--target-entropy`, `--actor-delay`, `--critic-burnin` (`CriticFirstSAC`, SB3 2.9.2's update loop with the actor/entropy updates gated; bit-identical to stock SAC at K = 1, N = 0, tested) and `--prefill-sigma` (`prefill_actions`). See `../PILOT2_CHANGES.md`. |
| `eval_policy.py` | Evaluates a saved SAC or PPO model on given start seeds (eval mode, critic input = NaN). |
| `train.py` | One trainer for `--algo sac` (B2) and `--algo ppo` (B3), with **pause/resume**. |
| `train_envs.py` | Environment factories for `train.py`: `build_g3_env` (= train_sac's `make_env`, plus a start seed per environment for resuming) and `ToyG3Env`, a CPU stand-in with the G3 interface used by the tests. The toy env does not model the cube task. |

Tests: `tests/test_g3_train.py` (toy environment only, about 30 s; skipped when gymnasium / stable_baselines3 / torch
are missing, as in CI's default install). Run in WSL:
`OMP_NUM_THREADS=1 ~/.venvs/rubiknetic/bin/python -m pytest -q tests/test_g3_train.py`.

## train.py

```
# new run (WSL, repo root)
OMP_NUM_THREADS=1 ~/.venvs/rubiknetic/bin/python experiments/G3_env/train/train.py --algo sac --out DIR \
    --steps 50000 --prefill 10000 --n-envs 8 --seed 0 [--block pilot_train] [--save-every 5000]
OMP_NUM_THREADS=1 ~/.venvs/rubiknetic/bin/python experiments/G3_env/train/train.py --algo ppo --out DIR2 \
    --steps 50000 --prefill 10000 --n-envs 8 --seed 0          # PPO budget: see "Matching rule"
# --prefetch K (default 1): G3 episodes kept launched ahead per environment (`../env/README.md`; timing only, each
#   one more ~0.5 GB MuJoCo process per environment; K = 2 at 8 environments does not fit WSL's ~15 GB)
# pause: Ctrl-C or `kill -TERM <learner pid>` (once; a second signal aborts without saving), or --pause-at N
# continue
OMP_NUM_THREADS=1 ~/.venvs/rubiknetic/bin/python experiments/G3_env/train/train.py --resume DIR [--steps N] [--pause-at N]
```

**SAC (B2)** uses train_sac.py's settings: `AsymmetricSACPolicy` (`../deps_probe/asym_ac.py`), net 256x256, critic
LayerNorm, zero-init actor mean, log-std bias `--log-std` (-1), lr 3e-4, buffer 300k, batch 256, gamma `--gamma`
(0.995, train_sac's default since c819ba6), tau 0.005, one vector step per update with `gradient_steps = n_envs`
(update-to-data ratio 1), `learning_starts = 0`, automatic entropy, `--prefill` zero-residual (B0) transitions in the
buffer first. The pre-fill loop stores exactly what `asym_ac.prefill_replay_buffer` stores (tested), but in resumable
steps. After the pre-fill, learning starts with an environment reset, as in train_sac (the pre-fill's unfinished
episodes are abandoned; their partial transitions stay in the buffer).

**PPO (B3)**: `AsymmetricActorCriticPolicy`, pi/vf 256x256, value-branch LayerNorm (`--ppo-vf-ln`, default on, to
mirror SAC's critic), `action_net` zero-initialised (mean residual exactly 0), **`log_std_init = --log-std`** (-1: the
same initial sigma = 0.37 in normalised action units as SAC's log-std bias; SAC squashes with tanh, PPO clips to the
box), lr 3e-4, gamma as SAC, GAE 0.95, clip 0.2, 10 epochs, minibatch 256, `n_steps` 256 per environment
(2048 transitions per update at 8 environments), no entropy bonus, SB3 defaults otherwise (Tanh, orthogonal init).
These are standard PPO settings, not tuned; they are `PROPOSAL`s for the B3 pre-registration.

**Matching rule (environment transitions).** PPO's budget = SAC's `--steps` + `--prefill` (`--ppo-match total`,
default), because SAC's B0 pre-fill also costs simulator time; `--ppo-match learn` uses `--steps` only. The budget is
rounded up to whole rollouts and written to `config.json` (`ppo_total_timesteps`; 61 440 for 50k + 10k at 8
environments). Gradient updates are not matched (inherent to SAC vs PPO). **B0 data and PPO:** PPO is on-policy and
has no replay buffer, so no B0 pre-fill is collected or used; its zero-init mean makes its deterministic policy equal
to B0 at the start, and its first rollouts are B0 plus Gaussian exploration.

**Outputs in DIR:** `config.json` (arguments, versions, torch threads, one entry per segment), `episodes.csv` (same
columns as train_sac; `wall_s` continues across resumes), `sb3_log/seg_NNN/progress.csv` (SB3's log, one folder per
segment), `checkpoints/{algo}_{N}_steps.zip` every `--ckpt` learning timesteps, `final_model.zip`, `resume/`
(resume points) and `resume_log.jsonl` (saves, resumes, abandoned episodes, truncations).

## Pause / resume semantics

How it works: the learner calls SB3's `learn()` one chunk at a time (SAC: one vector step, i.e. collect + its
`n_envs` gradient steps; PPO: one rollout + its update) with `reset_num_timesteps=False`, so between chunks the model
is in a clean state. A resume point is written every `--save-every` transitions (pre-fill and learning counted
separately), at `--pause-at`, on the first SIGINT/SIGTERM, and at the end. Each one is a new folder
`resume/ckpt_<timesteps>_<prefill>_<seq>/` with

- `model.zip` (SB3: parameters, Adam states, SAC's entropy coefficient and its optimizer, `num_timesteps`,
  `_n_updates`), `replay_buffer.pkl` (SAC; the whole buffer including position),
- `rng.pkl`: Python, NumPy (global) and torch (CPU) RNG states and the action space's generator,
- `state.json`: phase (prefill/train), timesteps, pre-fill steps done, buffer size, the byte length and row count of
  `episodes.csv`, and **each environment's next unused start seed**,

written to `*.tmp`, fsynced, renamed, and only then `resume/LATEST` is replaced (atomic rename). A crash at any
moment leaves `LATEST` naming a complete resume point. The last `--keep` (2) points are kept; a SAC point holds the
full 300k buffer (about 0.2 GB).

`--resume DIR` reads `config.json` and `LATEST`, rebuilds the environments starting at the saved seeds, loads the
model and buffer, restores the RNG states (after SB3's `load`, which re-seeds), truncates `episodes.csv` to the saved
length (rows written after the save are dropped, so nothing is duplicated; logged as `truncated_episode_log`), and
continues. Only `--steps`, `--pause-at`, `--save-every` and `--prefetch` may be given with `--resume` (an earlier
`--pause-at` is not inherited); `n_envs` and everything else come from the saved run.

**Seeds.** Environment *i* takes seeds `first, first + n_envs, ...` of its block (`first = lo + i` on a new run). The
learner tracks each environment's current start seed (from the reset info) and the steps taken in that episode. The
next unused seed is the current one if the episode has not stepped yet, otherwise the following one. Void starts are
skipped inside the environment's reset, as before.

### Limitations

- **An episode in progress at the pause is abandoned and its seed skipped**, if it has already produced transitions.
  Its transitions stay in SAC's replay buffer (non-terminal, bootstrapped as usual), it gets no `episodes.csv` row, and
  it is listed under `in_progress_discarded_on_resume` (state.json) and in the `resume` event. With 8 G3 environments
  this costs at most 8 partial episodes per pause. The G3 environment's prefetched next episode has not stepped, so
  its seed is reused.
- **PPO paused by a signal mid-rollout** discards the partial rollout: its timesteps are subtracted again, the
  episodes it finished are listed in `resume_log.jsonl` (`ppo_rollout_discarded`) instead of `episodes.csv`, and their
  seeds are skipped. `--pause-at` and periodic saves always fall on rollout boundaries.
- **A signal waits for the current vector step** (SAC) or leaves the rollout at the next step (PPO). The SubprocVecEnv
  workers ignore SIGINT (set in the worker, inherited by the G3 episode subprocesses), so a terminal Ctrl-C reaches
  the learner only. A second signal raises KeyboardInterrupt at once: no save, the previous resume point stays valid.
  SIGKILL or a power loss also falls back to the previous resume point.
- **Exactness.** A resumed run is bit-identical to an uninterrupted one (same arguments) when the pause falls where
  every environment's episode has just ended; this is tested on the toy environment for SAC (pause in the pre-fill,
  then twice in learning, DummyVecEnv; and a SIGINT pause with SubprocVecEnv) and for PPO. Otherwise the resumed run
  differs from that point on, because the abandoned episodes are replaced by new ones. Further caveats: the
  environment's own `np_random` is re-seeded on load (G3Env and the toy env never use it); SB3's own `time/fps` and
  `time/time_elapsed` log entries refer to one chunk, not the run; SB3 does not promise reproducibility across
  PyTorch versions, platforms or thread counts, so resume with the same venv and `--torch-threads`.
- The environments' reset-time void logs (`G3Env.void_log`) are not saved (train_sac does not log them either).
- Exhausting a seed block or 21 void starts in a row stops the run with an error, as in train_sac; the last resume
  point remains.

## Relation to train_sac.py

The SAC model, environment factory, seed assignment and `episodes.csv` columns are the same; train_sac's model
snapshots (`checkpoints/sac_<N>_steps.zip`) have the same names. Differences: `learn()` runs in one-vector-step chunks
(identical updates; only SB3's fps/elapsed-time entries change), the SB3 log is per segment
(`sb3_log/seg_000/progress.csv` instead of `sb3_log/progress.csv`), and `config.json` holds the arguments under
`"args"`. A run started with train_sac.py cannot be resumed by train.py (train_sac writes no replay buffer, RNG states
or seed positions).

## Pilot-2 options (P-154)

Both trainers accept `--tail`, `--per-move-verdict`, `--critic-context` (environment) and `--ent-coef-init`,
`--target-entropy`, `--actor-delay`, `--critic-burnin`, `--prefill-sigma` (SAC). Every default reproduces pilot 1;
all are written to `config.json`. `eval_policy.py` now stores the actions per decision and G2's full per-move
list, and detects a critic-context model from its critic size. Details: `../PILOT2_CHANGES.md`.
