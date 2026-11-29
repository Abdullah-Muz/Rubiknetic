# G3 building block 1: bounded setpoint residual on G2's controller (UNSCORED)

> **Update (2026-11-28, P-148/P-149):** since this README was written, the J7 bound is **±1.5°** (P-148; the +3°
> test below now checks the full bound stays clear of the stall guard), the development seeds are **29900–29999**
> (`SEED_BLOCKS`; G4 keeps 29800–29899), `privileged_observation()` returns the fuller critic set used by the
> Gymnasium environment in `../env/` (which now exists), and a move-end hook feeds its reward. The tables below
> describe the original building block; the tests in `tests/test_g3_residual.py` are current.

**Status:** development code and tests only. No training, no reward, no Gymnasium environment, no learned policy.
Spec: `experiments/PHASE_3_G3_ENV_SPEC.md` (DRAFT; §2.2, §3, §4.1, §8), decisions P-146 (D2, D3). Development seeds
29800–29999 only; the runner refuses anything else. No G2 frozen file (`experiments/E8_scored_g2/run.py`
`FROZEN_PATHS`) is edited; G2's modules are imported only.

## What exists
`residual_arm.py`
- `G3TwoArm(two_arm.TwoArm)`: the residual subclass. Same constructor signature as `TwoArm`.
  - Action `a ∈ [-1, 1]^6` (clipped; non-finite raises `G3ActionError`): Δp = 3 mm · RBt @ a[0:3] in the fixed
    task frame T (nominal grasp rotation); axis tilt rotation vector v = 2° · (a[3] e1 + a[4] e2), applied by
    Rodrigues (`a_d ← cos|v| a_d + sinc|v| (v × a_d)`); J7 offset Δq7 = s · 3° · a[5] with s = roll_sign ·
    sign(delta) ("further in the commanded roll direction", from the nominal layout and the commanded move only).
  - Overrides: `impedance()` and `j7_control()` swap in the effective `p_d`, `a_d`, `j7[0]` and restore the nominal
    values in a `finally`, so every G2 procedure variable (roll command, stall-rule lag, hold, roll-back,
    `track_err_mm`) stays nominal. `set_roll()` latches the J7 offset to 0 after G2's F/T or stall freeze.
    `ramp_grip()` and `move()` are also overridden (pure wrappers) to know the window start and the commanded move.
  - Window = P3 close … P6 hold (first step of arm B's closing ramp up to the open command). Policy queried at
    window steps 0, 100, … (20 Hz), zero-order hold. Before the window the controller path is not touched at all.
    After the open command: `tail="spec"` holds the last action in P7 and ramps it to 0 on a cosine over P8 (the 1 s
    roll-back), spec §3.5; `tail="zero"` drops it at the open command.
  - `actor_observation()`: the 57-D actor observation of spec §4.1 (robot joint states, arm B forward kinematics,
    the controller's own commands/setpoints, wrist F/T mean and peak from the environment's own noise stream
    `[3, seed, 1]` (never `TwoArm.ft_rng`), gripper aperture, arm A servo errors, move, phase, fractions, previous
    action). This vector is the only thing a policy receives.
  - `privileged_observation()`: a 3-field subset of the critic observation (U-layer angle relative to the core,
    core slip and rotation relative to arm A). Never passed to the policy.
- Policies: `ZeroResidual` (B0 through the G3 path), `ConstantResidual(a)`, `RandomResidual(seed, bound)` (B1, stream
  `[3, seed, 2]`).
- `run_trial(moves, seed, policy, ...)`: runs G2's own `trials.run_trial("seq", ...)` (start draw, `configure`,
  `two_arm.run`, G2's classification) with `two_arm.TwoArm` bound to `G3TwoArm` for the duration of the call
  (spec §3.7, open question Q12); `policy=None` is the plain G2 run. Adds a `g3` summary to G2's record.
- CLI: `python residual_arm.py --seed 29800 --moves U --policy {g2,zero,const,random} --out rec.json [--trace tr.npz]`.

## Tests (`tests/test_g3_residual.py`)
Run in WSL with the project venv (one simulation process at a time):

```
cd /mnt/c/dev/Rubiknetic
~/.venvs/rubiknetic/bin/python -m pytest tests/test_g3_residual.py              # fast + scene tests
G3_SLOW=1 ~/.venvs/rubiknetic/bin/python -m pytest tests/test_g3_residual.py -s # + 5 full trials (subprocesses)
```
`G3_RUN_DIR=<dir>` keeps the five records/traces and reuses them on a rerun.

| Tier | Tests |
|---|---|
| fast | policies (incl. stream `[3, seed, 2]`), seed guard, observation layout, a whitelist AST scan of the actor observation builder (with a positive control) and that the policy is called with the observation only |
| scene (one scene built in-process; skipped without the git-ignored robot model, as G2's) | zero action leaves `p_d`, `a_d`, `j7` bit-identical and restored; frames and signs (E3/E4: ±3 mm along e1/e2/e3, 2° right-handed tilt about e1/e2, box corner 2.83°, J7 +3° in the commanded direction for U, U′, U2); actor observation unchanged when every cube joint is scrambled (O3), with positive controls (critic subset changes; arm B state changes the actor observation); guard latch |
| simulation (`G3_SLOW=1`; five U trials on seed 29800, each in a fresh subprocess, sequentially) | **B0 identity** (plain G2 vs zero residual: every record field except `wall_s` equal, incl. `final_qpos_sha256`); constant residual 0.5 on all six components (positive control, same state at the window start, applied offsets = commanded, within bounds, no stall trip at 1.5°); J7-only residual at +3° (trips G2's 2° stall rule); B1 random (window, policy call steps, zero-order hold, P7 hold, P8 cosine ramp); magnet counter and integrity under the subclass for every G3 run |

## Measured
2026-11-28, WSL Ubuntu-24.04, MuJoCo 4.0.1, numpy 2.5.4, scipy 1.18.1, pytest 9.2.0; the machine was shared with
other jobs (load average about 11 on 16 threads), so the wall times are upper-bound indications, not throughput
numbers. Seed 29800, one U move, G2 defaults, `tail="spec"`.

`G3_SLOW=1 G2_REQUIRE_SCENE=1 pytest tests/test_g3_residual.py`: **13 passed, 0 skipped** in 1489 s (24.8 min);
the in-process scene build took 71 s; the subprocess trials 1413 s (the zero run was reused from a smoke run of the
same code in its own fresh process, 335 s). Without `G3_SLOW` the suite takes about 1.5 min (fast + scene tests).

| Run | G2 `pass` | `final_qpos_sha256` (first 16) | trial wall (s) | J7 lag max (deg) | turn error (deg) | note |
|---|---|---|---|---|---|---|
| plain G2 | yes | `a002e5105289f054` | 328 | 0.065 | −0.015 | reference |
| zero residual (G3 path) | yes | `a002e5105289f054` | 302 | 0.065 | −0.015 | **record identical to plain G2 in every field except `wall_s`** |
| constant 0.5 on all six | yes | `aa0c0c9895ba5f5a` | 449 | 1.567 | +0.142 | same state hash at the window start; offsets 1.5 mm, 1°/component (1.41° tilt), 1.5° J7 |
| J7 only, +3° | **no** (guard stop; oracle, turn error) | `1d2f854ff3923bd3` | 336 | 2.936 | 90.1 | G2's stall rule stopped the roll 40 steps (20 ms) after the roll start |
| B1 random, full bounds | yes | `ba80ba0c80752c7d` | 274 | 1.443 | −0.018 | 65 decisions; max applied 3.0 mm, 2.55° tilt, 2.9° J7; no guard stop on this one seed |

Full B0 hash (both runs): `a002e5105289f0544052cba7e507a6fef36062e491e51663907ec630747ceb47`. Window: 6417 physics
steps (P3 3217, P4 600, P5 2000, P6 600), 65 policy calls at window steps 0, 100, …, 6400, matching the spec's §2.3
inference. The magnet counter held in every run (`steps_without_magnet_force` 0; steps = sim_steps = 20817).

One B1 seed passing is not evidence about B1's failure rate; that is the residual-bound pilot's job.

## Where the spec did not match the code (or needed a choice)
- The spec names three overrides (`impedance`, `j7_control`, `set_roll`). Detecting the window and the commanded
  move also needs `ramp_grip` (window start) and `move` (commanded move, schedule) overrides; both only wrap
  `super()`. The open command (`two_arm.py:808`) is a direct `d.ctrl` write, so the window end is detected from the
  gripper command equal to `th_open`, and P8 from the integral flag turning on (`two_arm.py:810`).
- The phase is taken from the schedule (step counts computed exactly as `TwoArm.ramp_grip`/`move` do) and the latch.
  The latch reads `acc["rolling"]` (a controller flag), as the spec allows.
- In P3–P4 the J7 offset is applied while the fingers close on the layer (the spec's window); with +3° it pre-rotates
  J7 before the roll, and G2's stall rule (lag vs the NOMINAL command > 2° for 20 ms) then stops the roll ~20 ms in.
  The effective J7 bound during the roll is below 2° (open question Q2).
- `G2_OPEN_MIDTURN` (a G2 negative case) ends the window early at the mid-turn open; not used here.
- One environment per process is assumed (the magnet callback is process-global), but a second build is not refused
  (spec E10 not implemented).

## Limitations / what remains (after the user's decisions on the spec's open questions)
- No Gymnasium wrapper / inversion of control (spec §3.7), no reward (§5), no termination (§5.3), no SB3, no
  learner. These need gymnasium/torch/SB3, which are not introduced yet (pinned when introduced, CLAUDE.md).
- Critic observation: 3 of the spec's 29 fields.
- Only seed 29800 and one U move are exercised by the simulation tests; U′/U2 are covered by the scene tests' sign
  checks only. Spec tests E5 (U2 counts), E7 (jam scene), E9 (determinism across processes beyond the B0 pair),
  E10, O1, O4–O7, R*, H*, M1's negative control and P* are not implemented.
- The stress distribution, bounds and reward weights are not set (D24, the B1 bound pilot, the B0/B1 pilot).
