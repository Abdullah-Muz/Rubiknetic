# G3 environment (UNSCORED building block; P-146, P-148)

`g3_env.py`: a Gymnasium environment around the residual hook (`../residual/residual_arm.py`).
- **One episode = one G2 trial of 3 U-family moves** (P-148). G2's own trial code runs in its own child process (one trial per process);
  at every 20 Hz decision inside the residual window it blocks and sends the actor observation to `step()`.
- **Prefetch (train mode, `prefetch=K`, default 1; `--prefetch K` in `../train/train.py` and `train_sac.py`):** the
  next K episodes' children are kept launched ahead in seed order (their start sequences run in the background), so
  resets do not stall SB3's lockstep SubprocVecEnv. A queued start found void (~17.5 %) while the current episode
  runs is aborted at once and the next seed launched in its place, so with K = 1 a void next start is normally
  replaced in the background and reset falls through to a warm (or partly warm) start; only a queued start whose
  start sequence ends after the current episode is screened at reset (K = 2 also covers that case). Its `void_log`
  entry is written when reset reaches it, so seeds, seed order, `void_log`, `void_before` and episode content are as
  with `prefetch=0`. `close()` stops every child (a queued one still in its start sequence is killed). Memory: each
  child is a MuJoCo process of ~0.5 GB resident, so an environment holds up to K + 1 of them (8 environments: K = 1
  ~8 GB, K = 2 ~12 GB of children, plus the SubprocVecEnv workers and the learner; WSL has ~15 GB, hence default 1).
  An aborted void child exits at once (only briefly overlapping its replacement). Eval mode never prefetches. Pause/resume (`../train/train.py`): a prefetched,
  unused episode never reaches the ledger, so its seed is still "next unused" and it is re-run on resume.
- **Starts:** G2's start draw with every face's misalignment overridden by U(−m, m), m ~ U(3, 6)° (P-148), from the
  episode seed. Starts that already fail G2's start rules before arm B acts are void and redrawn (P-148).
- **Observation:** `Dict(actor = 57-D robot-side vector, critic = 22-D privileged vector)`. The actor must only read
  `"actor"` (asymmetric actor-critic, P-146 D3).
- **Critic fields (22, a subset of the spec's 29):** layer angle and remaining turn (unwrapped), drift, core slip and
  rotation vectors, fingertip normal force and torque on the layer, cubie and pad penetration, six contact flags,
  the t0 offset, the episode's misalignment bound, and the magnet tilt. Not yet included: layer rate, the t0 offset
  vector, the other stress parameters (not varied under P-148).
- **Reward and termination:** `PHASE_3_G3_ENV_SPEC.md` §5.1 / §5.3 (weights are placeholders until the pilots).
  Train mode terminates early on certain G2 failure (T3–T7); eval mode never does. The wall-clock watchdog (T9) is
  not implemented yet.
- **Seeds:** `residual_arm.SEED_BLOCKS` (dev 29900–29999; G4 keeps 29800–29899).

**First episode (2026-11-28, seed 29900, zero residual, eval):** moves U U2 U′, 215 decisions, G2 PASS, return
6.86, 368 s wall on a moderately loaded machine.

Run one episode: `~/.venvs/rubiknetic/bin/python experiments/G3_env/env/g3_env.py --seed 29900 --mode eval --policy zero --out ep.json`.
Tests: `tests/test_g3_env.py` (fast tests always; `G3_SLOW=1` for the episode tests).

## Pilot-2 options (P-154; off by default, so the default environment is pilot 1's)

Full list with rationale: [`../PILOT2_CHANGES.md`](../PILOT2_CHANGES.md).
- **G2 per-move verdict (always computed, read-only):** the hook computes G2's per-move `ok_*` flags as
  `two_arm.run()` does and sends them with each move-end message; they appear in the terminal info (`move_flags`,
  next to G2's full `g2_per_move` list and `g2_trial` totals). At a natural end they are compared with G2's record; a
  mismatch is a harness error (train: void episode; eval: `harness_flag_mismatch`).
- **`per_move_verdict=True`** (`--per-move-verdict`): train mode ends the episode with −5 as soon as a move fails
  G2's per-move checks (`g2_move_ok`: every `ok_*`, no guard stop, per-move core slip ≤ 1 mm),
  `info["early_terminal"] = ["move_fail"]`. Eval mode never stops early; it only records. +5 / −5 at the natural
  end is unchanged. This amends spec §5.1/§5.3.
- **`critic_context=True`** (`--critic-context`): the critic vector grows from 22 to 31 (`CONTEXT_FIELDS`: move
  index one-hot, decisions-left fraction from the hook's schedule, trial core slip ÷ 2 mm and rotation ÷ 2° since
  t0, largest cubie misalignment ÷ 4°, earlier-move results +1/−1/0). The actor observation is unchanged.
- **`tail=`** (`--tail`): `spec` (default), `zero`, `p6ramp`.

Since P-156 (pending) the layer angle is the circular mean of the cubie angles (the U2 wrap fix); this is not an
option.
