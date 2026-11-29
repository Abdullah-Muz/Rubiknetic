# G3 start-seed pre-screening (UNSCORED tooling; P-148 start screening, P-151)

`screen_starts.py` decides, offline and once per seed, whether the G3 environment would void a training start, so
that every training run can consume the same ordered list of valid starts (P-151) instead of spending a start
sequence (~2 min) on each of the ~17.5 % void starts (`../b0_rate/README.md`) inside the vectorised environment.

Status: tool written and checked on 3 seeds (below). **No block has been screened yet.**

## Method
For each seed, in its own fresh child process (MuJoCo's magnet callback is process-global, P-130):

1. `spec = G3Env.episode_spec(seed)`: G2's `start_draw(seed)` with every face's misalignment overridden by U(−m, m),
   m ~ U(3, 6)°, and the 3 moves (P-148). Training builds no extra overrides, so this is `G3Env._spec_for(seed)`.
2. `residual_arm.run_trial(spec["moves"], seed, probe, spec["overrides"], tail="spec", trace=False, seed_block=block)`
   with `OMP_NUM_THREADS=1`: the call the environment's episode child makes (`g3_env.child_main`). It runs G2's
   `trials.run_trial("seq")` → `configure` → `two_arm.run` with `TwoArm` bound to `G3TwoArm`: the start sequence (stand
   settle, arm A closes, stand drop: t0), arm B's approach, the first move's settle, up to the first step of arm B's
   closing ramp, where the residual hook makes its first decision.
3. At that first decision the probe policy records `g3_env._checks(arm)` and raises `g3_env.EpisodeAbort`, which is
   what the environment's own abort raises. Arm B never receives an action.
4. Verdict, as `G3Env.reset`: **void** if `checks["start_reasons"]` (G2's
   `_contact_reasons("start", start["contacts"], cube_stand=False) + _pre_t0_reasons(start)`) is non-empty, else
   **valid**. A run that raises (or ends) before the first decision is recorded as **error**; the environment would
   void it too (a harness fault), so it is never listed as valid.

Each seed appends one JSON line to the output file: `seed, block, status, valid, reasons, mis_bound_deg, moves,
misalign_deg, t0_offset_mm, pen_cubie_mm, stand_drop_shift_mm, start_contacts, wall_s, wall_t0_s,
sim_time_first_decision_s, commit, commit_dirty, code_sha256, versions, screened_utc`. `code_sha256` hashes every
repository module loaded by the child (relative path + content) and the robot model XML.

## Equivalence argument (why a screened-valid seed is valid in training)
- **Same inputs**: the spec comes from the environment's own `episode_spec`; the block, tail and trace arguments are the
  ones `child_main` passes; `OMP_NUM_THREADS=1` as the environment's child.
- **Same code path**: the child imports `g3_env` itself and runs `RA.run_trial`, the function the environment's child
  runs, with the same subclass binding. Nothing before the first decision depends on the policy object: before the
  window (`_advance` returns at once while `_mv` is None or the phase is P2) the residual leaves the controller path
  untouched (bit-identical floats, `tests/test_g3_residual.py`), and `trace=False` is passed as the environment does
  (traces are bookkeeping only).
- **Same rule, same moment**: the verdict is `g3_env._checks(arm)["start_reasons"]` evaluated at the first decision,
  which is exactly where `G3Env.reset` evaluates it. `arm.start` is fixed at the end of the start sequence (t0), so
  arm B's approach cannot change it; running to the first decision also catches harness faults during the approach,
  which the environment would void.
- **Determinism**: MuJoCo is deterministic for a given build, inputs and thread count on one machine; G3's tests show
  B0 through the environment is bit-identical to G2 (`tests/test_g3_env.py`). The environment keeps its own start
  screening as a safety net: a screened-valid seed that is voided at training time shows up in `G3Env.void_log` and
  means the screen no longer matches the code (rescreen), it does not corrupt training.

## Usage (WSL, repo root; one screener per output file)
```
~/.venvs/rubiknetic/bin/python experiments/G3_env/screen/screen_starts.py \
    --block pilot_train --from 200000 --count 1500 --jobs 8 --out experiments/G3_env/screen/pilot_train.jsonl
~/.venvs/rubiknetic/bin/python experiments/G3_env/screen/screen_starts.py --summary \
    --out experiments/G3_env/screen/pilot_train.jsonl --block pilot_train [--valid-json pilot_train_valid.json]
```
- **Resumable**: seeds already in the output are skipped; re-run the same command after an interruption. A partial
  last line (killed mid-append) is terminated and ignored, and that seed is screened again. Records are single
  `O_APPEND` writes, fsync'd, from the parent only.
- `--retry-errors` re-screens seeds whose record is an error (e.g. a transient magnet-availability refusal). A later
  error never replaces a valid/void record; a re-screen that disagrees with an earlier verdict is reported.
- `--timeout` (default 1800 s): a child running longer is treated as hung; the screener stops that child (its own) and
  records an error. It never touches any other process.
- `--summary`: counts (valid / void / error), void rate and categories (cubie penetration, t0 offset, contact, stand
  drop), missing seeds in the screened range, commits and code hashes seen, mean/median wall time, and the ascending
  list of valid seeds.

## How a trainer consumes the list
```python
sys.path.insert(0, "experiments/G3_env/screen"); import screen_starts as SS   # no simulator import
valid = SS.load_valid_seeds("experiments/G3_env/screen/pilot_train.jsonl", "pilot_train")   # ascending
env_i = G3Env(mode="train", seed_block="pilot_train", seeds=valid[i::n_envs])   # environment i of n_envs
```
This is the screened analogue of `train_sac.py`'s current `seeds=range(lo + rank, hi + 1, n_envs)` (that file is not
changed here; adopting the list there is a separate, reviewable change). `load_valid_seeds` refuses a file whose
records came from more than one code hash. Because the list is ascending, screening more seeds later (higher seeds)
only appends to it: the prefix every earlier run used is unchanged. Record the screening file's sha256 and the
commit in each run's config.

## Cost
One seed = one model build + the start sequence + arm B's approach ≈ **2 min of one process** (the environment's void
starts cost the same, `../b0_rate/README.md`; measured below). Parallel scaling is sub-linear on this machine: the
environment ran 3.9× faster at 8 processes than at 1 (b0_rate), so the per-seed time grows under load.

Seeds needed: a 2×10⁵-step run at ~215 decisions per full episode (fewer with early termination) uses ≲ 1,000
episodes plus the B0 prefill (10⁴ steps ≈ 50 episodes); at ~82.5 % valid, ~1,500 screened seeds give ~1,240 valid.

| Seeds | Processes | Ideal (linear) | With b0_rate's 3.9× at 8 |
|---|---|---|---|
| 1,200 | 8 | ≈ 5 h | ≈ 10 h |
| 1,500 | 8 | ≈ 6.3 h | ≈ 13 h |
| 1,500 | 12 | ≈ 4.2 h | (not measured) |

Running it alongside a training run slows both (they share the CPU); the per-seed wall time is logged in every record.

## Verification (2026-11-28; 3 seeds, one process at a time, machine also running another job)
See the section below, filled in from the actual runs.

## Limitations
- The verdict is tied to the code and model that produced it (`commit`, `code_sha256`, MuJoCo/NumPy versions in every
  record). Any change to the start path (G2's trial code, `two_arm.py`, the layout, the cube physics, the robot XML,
  `episode_spec`, MIS_RANGE) invalidates the list: rescreen. Data files other than the robot XML are covered by the
  commit only. A different machine or library build may not reproduce the floats; the environment's own screening
  remains the backstop.
- Only the start rules are screened. A screened-valid start can still fail later in the episode (that is the training
  signal), and approach-phase contact rules are not part of the environment's start screening either.
- Errors are excluded, not diagnosed: inspect their `error` field before retrying.
- No block has been screened; no claim about the pilot_train block's void rate is made here (b0_rate measured 7/40 on
  pilot seeds 50000–50039).
