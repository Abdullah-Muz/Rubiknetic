# G3 pilot 2: code changes (UNSCORED tooling; P-154, P-156 pending)

The pilot-2 package approved in DECISION_LOG P-154 ("Diagnose, then pilot 2"), implemented as **opt-in options**.
Every default reproduces pilot 1's behaviour, so existing records and tests stay valid. The exact pilot-2 settings are
**not** chosen here; P-154 says they are fixed from the diagnostics and shown to the user before launch.
This file is the change list for the environment spec (`../PHASE_3_G3_ENV_SPEC.md`). The spec itself is not edited.

Labels: `FACT` = in the code and tested; `DEVIATION` = differs from the spec text; `OPEN` = needs the user's decision.

| # | Change | Files | Option (default = pilot 1) | Decision | Spec section amended |
|---|---|---|---|---|---|
| 0 | U2 layer-angle wrap fixed: the critic's and the reward's layer angle is the **circular** mean of the 8 cubie angles (was a plain mean, which jumped by 45° per cubie at ±180°, the U2 end) | `residual/residual_arm.py` `circular_mean_deg`, `privileged_observation` | **none; always on** (a bug fix: it changes pilot 1's reward for U2 moves) | P-156 (pending, recorded by the main session) | §4.2 `phi_frac`, §5.1 P (U2) |
| 1 | G2's per-move verdict in the hook: after `TwoArm.move` returns, the hook computes G2's per-move `ok_*` flags exactly as `two_arm.run()` does (same functions and thresholds: `infer_move`, `SOLVED`, `T`, `CORE_ROT_MOVE_DEG`; previous observation and expected state carried as in `run()`), plus `g2_move_ok` (all `ok_*`, no guard stop, per-move core slip ≤ 1 mm: the per-move part of `trials._seq_reasons`). Passed to `on_move_end(arm, flags)` (1-argument callbacks still work), kept in `arm.g2_move_flags`, and forwarded in the child's `("move_end", priv, flags)` message | `residual/residual_arm.py` (`g2_move_verdict`, `move_flags`, `G3TwoArm._g2_flags`), `env/g3_env.py` | always computed (read-only; does not touch the simulation) | P-154 D2 | §3.3 (hook overrides `move()`), §3.7 (message) |
| 1b | Consistency check: at a natural episode end the hook's flags are compared with the record's `rec["per_move"]` `ok_*` flags and `g2_move_ok`. A mismatch is a **harness error**: logged in `void_log`; train mode: the episode is void (truncated, no ±5); eval mode: kept and flagged in `info["harness_flag_mismatch"]` | `env/g3_env.py` `flag_mismatches`, `step` | always on (fires only on a harness bug) | P-154 D2 | §5.3 (new T8-like void) |
| 2 | Per-move termination: a move with `g2_move_ok` False ends a **training** episode at once (when its move-end message arrives, before the next move's first decision), reward = shaping to the move's end − action penalty − 5, terminal observation zeros, `info["early_terminal"] = ["move_fail"]`. **Eval mode never stops early**: flags recorded only (`info["move_flags"]`). +5 / −5 at the natural end on G2's trial verdict as before | `env/g3_env.py` `_recv_decision`, `step` | `G3Env(per_move_verdict=False)`; `--per-move-verdict` in `train_sac.py`, `train.py`, `g3_env.py` | P-154 D2 (amends spec §5 reward/termination) | §5.1 R_end, §5.3 |
| 3 | Critic context (critic only; the 57-D actor vector is unchanged byte for byte): 9 fields appended to the 22-D critic vector (31): move index one-hot (3); decisions-left fraction of the episode (1), from the hook's own window schedule (`ceil(window / 100)` per move: 65 U/U′, 85 U2 in the P-148 format, computed, not hard-coded); trial totals since t0 relative to arm A as G2's `rec["trial"]` (`p_t0`, `R_t0`): core slip ÷ 2 mm and core rotation ÷ 2° (G2's trial limits) (2); largest cubie misalignment from the cube lattice ÷ 4° (G2's end limit; vectorised `lattice_residual_deg`) (1); earlier moves (2): +1 passed G2's per-move checks, −1 failed, 0 not yet | `residual/residual_arm.py` `schedule_context`, `trial_context`, `max_lattice_residual_deg`; `env/g3_env.py` `CONTEXT_FIELDS`, `_context` | `G3Env(critic_context=False)`; `--critic-context` | P-154 D1 (P-146 D3 unchanged) | §4.2 |
| 3b | `asym_ac.KeySubsetExtractor` sizes itself from the observation space, so the 31-D critic needs no change there (tested: actor features 57, critic 88, NaN critic ignored by the actor). `eval_policy.py` detects the critic size of a saved model and builds the matching environment | `train/eval_policy.py` | automatic | — | — |
| 4 | Release tail selectable for training (`G3Env(tail=)` existed: `spec` / `zero` / `p6ramp`) | `train/train_sac.py`, `train/train.py`, `train/train_envs.py` | `--tail spec` | P-154 (A; amends P-146 D2's window if not `spec`) | §3.5 |
| 5 | Exploration and critic-first: `--ent-coef-init X` (SB3 `"auto_X"`), `--target-entropy H`, `--actor-delay K` (actor and entropy-coefficient updates only on global gradient steps g with g % K = 0), `--critic-burnin N` (none for g < N); the critic and its target update on every step. `CriticFirstSAC` copies SB3 2.9.2's `SAC.train` line by line with only that gate added (marked `C3`); it is used only when K > 1 or N > 0 (also on resume), otherwise stock `SAC` | `train/sac_variants.py` (new), `train/train_sac.py`, `train/train.py` | `--log-std -1`, auto, auto, `K = 1`, `N = 0` | P-154 (C1, C3) | — (pilot setting) |
| 5b | Pre-fill with noise: `--prefill-sigma S`: B0 + tanh(N(0, S²)) residual per component, stream `[9, training seed, vector step]` (stateless, so a resumed pre-fill draws the same actions); the stored buffer action equals the executed action **bit for bit**: with S > 0 the executed action is stored directly, because SB3's `scale_action` (the identity on [−1, 1] only mathematically) rounds a non-zero float32 action by ~1e-8 (found by the test). S = 0 keeps SB3's `scale_action` path (exact for 0) | `train/sac_variants.py` `prefill_actions`, `buffer_action`; `train/train.py` `prefill_steps`; `train/train_sac.py`; `deps_probe/asym_ac.py` `prefill_replay_buffer(store_executed=False)` | `0` = exactly zero (pilot 1) | P-154 (C3; amends P-146 D4's pre-fill content if S > 0) | — |
| 6 | Richer evaluation records: each `ep_*.json` holds the action of every decision (`actions`), G2's full `per_move` list (`g2_per_move`, numbers and flags), the trial totals (`g2_trial`), the hook's flags (`move_flags`) and any `harness_flag_mismatch` (also listed in `summary.json`) | `train/eval_policy.py`, `env/g3_env.py` (terminal info) | always (records only) | X1/X4 report proposal 3 | — |
| 7 | Logging: `train_sac.py` and `train.py` write every option to `config.json` (`args`), plus the SAC class, the resolved entropy coefficient / target entropy, the critic observation size and the pre-fill noise stream. A `train.py` run saved before these options existed resumes with their defaults | `train/train_sac.py`, `train/train.py` | — | — | — |

## Notes and deviations

- `DEVIATION` (item 2): P-154 and the request say "when a move's `ok_all` is False". The code uses `g2_move_ok`,
  which is `ok_all` **and** no guard stop **and** per-move core slip ≤ 1 mm, because G2's sequence classification
  (`trials._seq_reasons`) fails a move on all three; with `ok_all` alone a move that slips 1.2 mm would not end the
  episode although G2's failure is already certain. A guard stop already ends a training episode (T6). `OPEN`: the
  user may prefer `ok_all` only.
- Item 2: the check runs when the move-end message arrives, i.e. after G2's end-of-move measurements (after the P8
  roll-back), so the episode ends before the next move starts its window. Trial-level checks (total slip and rotation
  ≤ 2 mm / 2°, cubie misalignment ≤ 4°) stay end-of-episode only.
- Item 3: the decisions-left fraction counts the current decision as left (1 at the first decision, 1/215 at the last
  of a U U2 U′ episode). Windows shortened by a guard stop are not anticipated (training ends there anyway).
- Item 3: the cubie-misalignment field is cheap (one 26 × 24 trace einsum per decision), so it is included.
- Item 1: `two_arm.py` is frozen and not edited; the replicated code is checked by a source scan
  (`test_hook_verdict_mirrors_two_arm_run`: same 13 keys, same expressions) and by full simulations
  (`test_hook_flags_equal_record_through_env_with_options`, seed 29900; `test_hook_flags_equal_record_on_failing_moves`,
  seed 29901, where B0 fails per-move checks).

## Tests (`tests/`)

Fast: `test_g3_env.py` (`test_spaces_critic_context`, `test_hook_verdict_mirrors_two_arm_run`,
`test_move_end_callback_signatures`, `test_max_lattice_residual`, per-move verdict and flag-mismatch tests with a
scripted child, `test_critic_context_values`); `test_g3_train.py` (`test_critic_first_sac_k1_n0_bit_identical_to_stock`,
`test_critic_first_sac_delay_and_burnin`, `test_ent_coef_init_and_target_entropy`,
`test_prefill_sigma_stores_executed_action_and_resumes`, `test_asym_ac_handles_the_bigger_critic`,
`test_train_cli_pilot2_options_logged_and_resumed`, `test_resume_of_a_pre_pilot2_run_uses_the_defaults`).
Slow (`G3_SLOW=1`): the two hook-flag tests above.
