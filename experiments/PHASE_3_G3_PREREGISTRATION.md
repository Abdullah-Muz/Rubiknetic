# Phase 3 (G3) Pre-registration: residual RL on G2's classical controller (B0 / B1 / B2 SAC / B3 PPO)

**Status: DRAFT SKELETON, NOT IN FORCE — pending the user's decisions.**
- Drafted 2026-11-28 from `experiments/PHASE_3_G3_DESIGN.md` (P-146), `experiments/PHASE_3_G3_ENV_SPEC.md` (DRAFT),
  `docs/research/G3_DEPENDENCIES_2026-11-28.md`, `experiments/D24_b0_stress_map/README.md`,
  `docs/research/G3_RL_LITERATURE_UPDATE_2026-11-28.md`, `docs/RL_EXPERIMENT_SPEC.md`, `docs/VALIDATION_PLAN.md` G3
  and the structure of `experiments/PHASE_2_G2_PREREGISTRATION.md` (revision 7, in force).
- **Skeleton update 1 (2026-11-28, still DRAFT, NOT IN FORCE):** placeholders the user has since decided are filled in
  with their P-number (`docs/DECISION_LOG.md` P-148 to P-151); §0, §1, §2, §3.3 and the budget follow the env spec
  revision 2 and the code that now exists (unscored building blocks, not a G3 runner): `experiments/G3_env/residual/
  residual_arm.py`, `experiments/G3_env/env/g3_env.py` (`f0c6c0c`), `experiments/G3_env/b0_rate/` (`62e38c0`,
  `9d8104b`), `experiments/G3_env/train/train_sac.py` and `eval_policy.py` (`6b0cdb3`), `tests/test_g3_residual.py`,
  `tests/test_g3_env.py`. Where the code differs from this skeleton, the text says so ("**code:**"). A code behaviour
  is not adopted for the scored runs by being described here.
- **Documents only.** No G3 runner (`experiments/E9_scored_g3/`), PPO trainer, trained policy, checkpoint, evaluation
  bank, verdict code or scored result exists. The SAC pilot trainer exists; the pilot has not produced a committed
  result. No simulation was run to write this document. Nothing here changes a frozen G2 file, the master
  specification, the RL experiment specification or a decision.
- Every `[DECISION: …]` is a choice the user has not yet made. §9 lists them all. Every number without a `FACT`,
  `DECISION` or `INFERENCE` label is a `PROPOSAL`.
- **Labels:** `FACT` (a committed record, code or decision, cited), `INFERENCE` (reasoning from facts), `ASSUMPTION`,
  `PROPOSAL` (for the user), `DECISION` (the user's, cited by P-number).
- **Before it is in force** (as G2, P-121): the pre-freeze evidence of §7; review rounds until "ACCEPTABLE AS IS" (one
  reviewer per round); then the user's approval recorded in `docs/DECISION_LOG.md`.
- **One freeze covers training and evaluation.** The training code, the evaluation code, the verdict code, the
  hyperparameters, the reward, the seed blocks, the banks and the decision rules are all frozen **before the first
  scored training step**. Nothing is tuned between training and evaluation.
- **Freeze procedure (`PROPOSAL`, as G2):** the freeze commit changes exactly three things:
  - `FROZEN = True` in the G3 runner `[DECISION: runner location; proposed experiments/E9_scored_g3/run.py]`;
  - this status line ("IN FORCE");
  - the review and approval rows of the §7 table (status only), with the DECISION_LOG entry.

  No other change to a frozen path. The scored training and the scored evaluation refuse to start while
  `FROZEN = False` or with uncommitted changes in the frozen paths (§6).
- **After the freeze, frozen files are never edited.** The verdict checks the frozen paths against the manifest
  commit; an edit would make a re-run of the verdict INVALID. Results, the verdict and any discussion go in a separate
  G3 report.
- **Gate:** `docs/VALIDATION_PLAN.md` G3. **Pass = a scientifically honest, reproducible comparison, not necessarily an
  RL win** (`FACT`, VALIDATION_PLAN G3). Mapping in §5.

## 0. Disclosure (read first)
1. **The design was made after unscored results** (`FACT`):
   - G2's scored run, 128/128 at G2's start distribution (P-143, P-144), seeds 30000–30999;
   - D24, the B0 stress map: 80 trials of "U U′ U2" on pilot seeds 29700–29779 (`42cfd00`), and a 45-trial follow-up
     at the failure edges on seeds 29454–29498 (set `cceec84`, results `7b5b10c`): misalignment ±5° 7/9 G2 pass over
     both runs, ±5.5° 4/5, ±6° 1/5, with part of the 5.5–6° failures due to cubie penetration in the start sequence
     before arm B acts; friction 0.40–0.42 8/10, ≥ 0.44 15/15 (D24 README "Follow-up");
   - the dependency probe on toy environments only (`f9956cf`);
   - the environment contract (DRAFT, `9b11625`; revision 2 with this update);
   - the residual hook (`G3TwoArm`, 13 tests; `0bde075`), whose simulation tests ran on development seed 29800 and now
     run on 29900 (`f0c6c0c`);
   - the G3 environment (`f0c6c0c`) and its first episode (seed 29900, zero residual, G2 pass, return 6.86;
     `experiments/G3_env/env/README.md`);
   - **P-150, B0 in the P-148 format** (unscored, pilot seeds 50000–50039, `62e38c0` / `9d8104b`): 33 scored episodes,
     24 pass, 9 fail (27 %); 7/40 starts void; throughput 0.67 / 1.56 / 2.65 decisions/s at 1 / 4 / 8 environments;
   - the SAC pilot trainer, smoke-tested (`6b0cdb3`);
   - `[DECISION: list the 50k-step SAC pilot (P-151) here once run, with seeds (pilot_train block 200000–209999), the
     commit and its learning curve; and every other §7 pilot]`.
   Only the evaluation banks (§3, seeds 40000–42999 and the negative-scene block) and the scored training start
   sequence are independent of the design. **The per-seed training budget will be chosen after the pilot's learning
   curve is seen** (P-151); this is a disclosed design-after-data step.
2. **Why stress conditions (`FACT`, D24):** under G2's start draw (±1 mm, ±1°), B0 passed 128/128 (P-143), so a
   residual has no room to raise success there (design D1). In D24, B0 failed in two conditions only:
   - per-face start misalignment ±5°: 2/4 G2 pass; failure = core rotation > 2° in a move (2.24°, 2.26°, 2.68°);
   - pad friction μ 0.4: 1/3 G2 pass; failure = causality at the U2 grasp (layer motion 1–2 ms before the 0.5 N
     fingertip force), with turn error ≤ 0.11°;
   - cube offsets of 3–5 mm failed **only G2's pre-t0 offset rule** (turn OK 4/4 at each size).
   - `INFERENCE`: offsets give a residual acting in P3–P6 no room to help (the start rule fails before the window), and
     the friction failure is narrow and check-specific (D24 README "Reading").
   - **The user chose misalignment (`DECISION` P-148 (1)):** every face's start misalignment U(−m, m), m ~ U(3°, 6°),
     everything else as G2; starts that fail G2's start rules before arm B acts are screened out and redrawn.
3. **D24 rates are not per-episode rates (`INFERENCE`).** D24 ran 3-move sequences "U U′ U2" from one start; the
   misalignment failures occurred in U′/U2 after a U, and the friction failures at the U2 grasp. G3 episodes are
   **3 U-family moves, each drawn uniformly from {U, U′, U2} by the seed** (`DECISION` P-148 (2); env spec §2.3).
   B0's failure rate in this format was measured before this update (`FACT`, P-150): **27 % (9/33)**. By misalignment
   bound: 3–4° 0/6 fail, 4–5° 5/14, 5–6° 4/13. Eight of the nine failures include a per-move core rotation > 2°; seed
   50010 fails only the trial-level total core rotation (2.09°) (`experiments/G3_env/b0_rate/results/summary.json`).
   P-150 is a pilot on 33 episodes, not the bank estimate; the discordance pilot (§7 Q-10) is still needed.
4. **B0 is an abstraction** (`DECISION`, P-134): G2's torque-level Cartesian impedance and J7 torque law, which the real
   xArm cannot run. The actor's commanded-torque observation shares this abstraction (env spec §4.1).
5. **Privileged state** (`DECISION`, P-146 D3): the simulator's layer angle and the other critic fields (env spec §4.2)
   reach the critic in training only. The evaluated policy is the actor alone, fed with the critic key filled with NaN
   (§2.5).
6. **Budget: measured (`FACT`, P-150).** The earlier estimates (about 8 h per 2×10⁵-step seed in design D4; about 24 h
   in env spec revision 1) are superseded. Measured: 2.65 decisions/s on 8 environments, so 2×10⁵ decisions take
   **about 21 h per seed**, plus void starts and learner time; 3 SAC + 3 PPO seeds at 2×10⁵ take **about 6 days**. The
   user has decided to run a 50k-step SAC pilot first and to choose the per-seed budget (1×10⁵ or 2×10⁵) from its
   learning curve before the freeze (`DECISION` P-151). The compute cap follows (§2.6).
7. **`ASSUMPTION`s carried from G2** (G2 pre-registration §0.6) apply unchanged: M7's clearance, rounded edge,
   uncalibrated turning torque, core mass and inertia, the L0 magnet force law, pad μ and compliance, the F/T sensor
   model, the Menagerie joint parameters, the soft-constraint linkage, collision-geometry-only cube contact. Added by
   G3: the observation F/T force noise σ_F `[DECISION: Q7; proposed 0.1 N, which the code uses (residual_arm.py:68)]`;
   no sensor or policy latency.
   - **Magnet code (`DECISION` P-148 (4)):** G3 adopts D25's bit-identical NumPy magnet callback with its equivalence
     tests; G1/G2 frozen runs are untouched. **Decided, not yet implemented:** the G3 code runs G2's own magnet system
     (no G3 file imports `experiments/D25_magnet_speedup/fast_magnets.py`). It must be wired in, with its equivalence
     tests in the G3 test set, before the freeze (§7 Q-4).
8. **Simulation only.** Nothing here establishes sim-to-real transfer.

## 1. System under test
### 1.1 Physics and B0 (frozen by G2, unchanged; `FACT`)
Exactly G2 §1 (cube M7 with L0 magnets checked at every step, free core, two xArm7 arms, Gripper G2 models, arm A pads,
arm B C1 fingertips, wrist F/T sensor, stand, 0.5 ms timestep, visuals off) and G2 §2 (the start sequence, the approach,
arm A position servos, arm B Cartesian impedance with the open-only integral, the J7 torque law, the per-move schedule,
the F/T stop at 1.0 N·m and the stall rule). Code: G2's frozen set (`experiments/E8_scored_g2/run.py` `FROZEN_PATHS`),
read-only.

### 1.2 G3 additions (`PROPOSAL`, env spec revision 2; new files only)
"**code:**" states what the existing building blocks do (`FACT`, env spec revision 2); it is not the user's approval.

| Part | Configuration | Source |
|---|---|---|
| Starts (S) | G2's start draw with every face's misalignment U(−m, m), m ~ U(3°, 6°) per episode; everything else as G2. **code:** `g3_env.py:60`, `:211-218`, streams `default_rng([5, seed])` (misalignment) and `default_rng([6, seed])` (moves) | `DECISION` P-148 (1); env spec §2.1 |
| Start screening | a start that fails G2's start rules before arm B acts is void and redrawn (training) or excluded (banks). **code:** screens every G2 start rule (start-sequence judged contacts incl. cubie penetration > 0.5 mm, stand-drop shift > 1 mm, t0 offset > 3 mm), wider than P-148's wording ("cubie-penetration rule") | `DECISION` P-148 (1); `[DECISION: confirm the screened rule — cubie penetration only (P-148's wording) or every G2 start rule (the code)]`; env spec §2.1 |
| Episode | **3 U-family moves**, each uniform over {U, U′, U2} from the seed; about 215 decisions | `DECISION` P-148 (2); env spec §2.3 |
| Residual | 6-D, `a ∈ [−1, 1]⁶`: Δp ±3 mm per axis in the nominal task frame T; axis tilt ±2° per component about e1, e2 (`[DECISION: Q3 box or disk]`; **code:** box); J7 roll target **±1.5°** signed by the commanded roll direction | `DECISION` P-146 D2, P-148 (3); env spec §3.1 |
| J7 bound and stall rule | G2's stall rule (2° lag on the nominal command, 20 ms) is kept. At ±1.5° a constant full-bound J7 residual does not trip it; at the original ±3° it tripped about 20 ms into the roll | `DECISION` P-148 (3) (resolves Q2); `FACT` `tests/test_g3_residual.py`, `experiments/G3_env/residual/README.md` |
| Injection | `G3TwoArm(TwoArm)` overrides `impedance()`, `j7_control()`, `set_roll()` (and wraps `ramp_grip()`, `move()`); every G2 procedure variable stays nominal; bound into `two_arm.TwoArm` at run time so G2's own `run_seq` and classification run. **code:** implemented (`residual_arm.py:450-476`) | `[DECISION: Q12]`; env spec §3.3, §3.7 |
| Rate and window | 20 Hz (100 physics steps), zero-order hold `[DECISION: Q4 — hold or linear interpolation]` (**code:** hold); acts in P3–P6 (close to open command), held in P7, cosine-ramped to 0 in P8, 0 elsewhere, in each of the 3 moves | `DECISION` D2; `[DECISION: Q1]`; env spec §2.2, §3.5 |
| Actor observation | 57-D, non-privileged only (robot joints, commanded torques, pose errors vs nominal, F/T mean and peak with its own noise stream, aperture, arm A joint errors `[DECISION: Q9]` (**code:** included), move, phase, fractions, previous action, reset to 0 at each move); fixed normalisation | env spec §4.1 |
| Critic-only observation | **22-D** privileged: layer angle (unwrapped) and remaining turn, drift, core slip and rotation vectors, fingertip normal force and layer torque, cubie and pad penetration, 6 contact flags, t0 offset (scalar), the episode's misalignment bound, magnet tilt. Revision 1's 29-D design also had the layer rate, the t0 offset vector and four other stress parameters | `DECISION` D3; **code:** `g3_env.py:63-66`; env spec §4.2 |
| Reward | potential-based progress, slip, rotation and drift **per move** (the move-end state after the roll-back is credited at the next decision); F/T peak, action-size and smoothness penalties; terminal ±5 from G2's classification of the 3-move trial only | `[DECISION: Q8 — weights, set by the B0/B1 pilot; the code uses the env spec's starting weights]`; env spec §5.1 |
| Termination | training: early on certain G2 failure (T3–T7; **code:** T1/T2 end through G2's failing record, not early), void on harness faults (T8); T9 watchdog not implemented; evaluation: never early | `[DECISION: Q14]`; env spec §5.3 |
| Success | G2's `pass` for the episode's 3-move record, unchanged (`_seq_reasons(rec, 3)`) | Q6 resolved in effect by P-148 (1): S has no deliberate offsets, so exact G2 success (`INFERENCE`; env spec §6) |
| Software | stable-baselines3 2.9.2, gymnasium 1.4.0, torch 2.15.0+cpu (CPU index), in the `rl` dependency group; Python 3.12.3, MuJoCo 4.0.1, NumPy 2.5.4, SciPy 1.18.1 unchanged | `DECISION` P-149 (pinned and installed; a default `uv sync` does not install the group) |
| Asymmetric actor-critic | `AsymmetricSACPolicy` (critic LayerNorm, zero-initialised actor mean), `AsymmetricActorCriticPolicy` for PPO (zero-initialised `action_net`); **code:** `experiments/G3_env/deps_probe/asym_ac.py`, used by `train_sac.py` | `DECISION` D3/D4; dependency report §3.2 |
| Processes | **code:** each episode runs G2's trial in its **own child process** (plain subprocess, local socket to the Gymnasium environment); in train mode the next episode's child is prefetched in the background so `SubprocVecEnv` resets do not stall; the `SubprocVecEnv` workers (`spawn`) hold only the environment objects; P-130's per-step magnet counter kept (G2's own trial code) | env spec C4, §3.7 (revision 2) |

## 2. Procedure
### 2.1 Stages (`PROPOSAL`)
1. **S0, pre-freeze evidence** (§7). Unscored; development and pilot seeds only.
2. **Freeze** (status block).
3. **S1, B0 replay prefill:** about 20k B0 transitions (residual 0) on prefill seeds, generated **once** and shared by
   every SAC run (`DECISION` D4; `[DECISION: count the prefill inside or outside SAC's budget, §2.3]`). **code:** the
   pilot trainer pre-fills 10k transitions by default, per run, from the first seeds of its own training sequence
   (`train_sac.py:99-109`); it does not generate a shared prefill once. `[DECISION: prefill size (D4: about 20k; the
   pilot default 10k) and whether it is shared across runs]`.
4. **S2, scored training:** every run of §3.1, to its full budget, with checkpoints.
5. **S3, scored evaluation:** every arm of §3.2 on every bank, from the final checkpoints only.
6. **S4, verdict:** `analyze` (independent recomputation, statistics, audits), read-only, re-runnable.

S1–S4 use only frozen code and frozen configuration. The held-out and no-harm banks are first touched in S3.

### 2.2 Arms
| Arm | Policy | Randomness at evaluation | Source |
|---|---|---|---|
| **B0** | G2's controller, residual ≡ 0. Run through **G2's unmodified `TwoArm`** | none beyond G2's own F/T guard stream | `DECISION` P-134, P-146 D5 |
| **B1** | random residual: i.i.d. U[−1, 1]⁶ at every decision `[DECISION: Q13 — i.i.d. or one constant per episode]`, stream `default_rng([3, seed, 2])` | one realisation per episode | RS §7; env spec §3.6 |
| **B2_i** | SAC final checkpoint of learner seed i, deterministic action (tanh of the mean) | none | `DECISION` D4/D5 |
| **B3_i** | PPO final checkpoint of learner seed i, deterministic action (the mean, clipped) | none | `DECISION` D5 |

- Every arm sees the same start, the same commanded 3-move sequence and the same observation-noise stream
  `[3, seed, 1]` on a given episode (start seed), so outcomes are paired by episode.
- `[DECISION: optional ablation arm "B0 via the subclass with a ≡ 0"; proposed only as the §6.6 identity check, not as an arm]`.

### 2.3 Training configuration (to be frozen; values are `PROPOSAL` unless labelled)
**Common to SAC and PPO (matched):**
- Environment, observation, action bounds, reward weights, termination rules: as §1.2 after the user's decisions.
- Training start sequence (`DECISION` P-151): the training starts are **pre-screened offline once** (the §1.2
  screening rule), and every training run of both algorithms and every learner seed uses the **same screened
  sequence**. The j-th episode of environment i uses the j-th screened seed assigned to environment i (§3.3).
  **code:** not implemented yet; `train_sac.py:31-40` gives environment i the raw seeds `lo + i, lo + i + n, …` of its
  block and screens online (each void start costs a start sequence, about 2 min; about 17 % of starts, P-150).
- 8 environments `[DECISION: number of environments; P-150 measured 1, 4 and 8 (0.67 / 1.56 / 2.65 decisions/s); the
  pilot trainer defaults to 8]`; budget per run **`[DECISION: 1×10⁵ or 2×10⁵ environment transitions, chosen by the
  user from the 50k-step SAC pilot's learning curve before the freeze (P-151)]`**. (P-146 D4 set 2×10⁵; P-151 reopened
  it.)
- Learner seeds: 0, 1, 2 `[DECISION: 3 or 5 seeds — 3, 4 added if the compute cap allows; decided before the freeze, never after seeing results]`.
- Checkpoints at 25k, 50k, 100k and 200k transitions (`DECISION` D4), truncated at the chosen budget. **The final
  checkpoint is the one at the full budget.** (**code:** `train_sac.py` saves every `--ckpt` = 25k steps and a final
  model.)
- Curriculum: none; training draws from S directly `[DECISION: confirm; the Phase 3 plan task 4 lists a curriculum, the design has none]`.
- Torch threads: `torch.set_num_threads(1)` in the learner; `OMP_NUM_THREADS=1` and `MKL_NUM_THREADS=1` in every
  worker; recorded per run (dependency report pitfalls 4–5). `[DECISION: thread count k if the throughput measurement favours k > 1; fixed for every scored run]`.
  **code:** the pilot trainer sets **2** learner threads (`train_sac.py:66`) and 1 in the environment workers and the
  episode children (`OMP_NUM_THREADS=1`); `MKL_NUM_THREADS` is not set.
- Device: CPU only; `torch.cuda.is_available()` recorded and must be False.

**SAC (B2):**
| Item | Value |
|---|---|
| Policy | `AsymmetricSACPolicy`, net [256, 256] for actor and critics, critic LayerNorm (`DECISION` D4), zero-initialised actor mean |
| Initial exploration | `actor_log_std_bias` `[DECISION: e.g. −1 to −2, from the 50k pilot]` (dependency report §3.4). **Pilot setting (code):** −1 (`--log-std`, `train_sac.py:52`) |
| `learning_starts` | **0** with the prefill (dependency report pitfall 1). **code:** 0 |
| Update-to-data ratio | `[DECISION: UTD; with 8 envs, gradient_steps = 8·UTD per vector step; literature proposes 4–10, the 50k pilot decides]`. **Pilot setting (code):** UTD 1 (`gradient_steps = n_envs`, `train_freq = 1`) |
| Batch, buffer, γ, τ, learning rate, entropy | 256; ≥ 2.2×10⁵ (no eviction); γ 0.99 (env spec §2.3); τ 0.005; 3×10⁻⁴; automatic, target −6 — the SB3 2.9.2 defaults where they apply, to be confirmed from the pinned source and written into the frozen config. **Pilot setting (code):** batch 256, buffer 3×10⁵, γ 0.99, τ 0.005, lr 3×10⁻⁴, `ent_coef="auto"` (target entropy SB3's default), net [256, 256] (`train_sac.py:75-79`). `INFERENCE`: with about 215 decisions per episode, γ 0.99's horizon (about 100 decisions) is shorter than an episode (env spec §2.3) |
| Prefill | the S1 buffer, loaded before `learn()`; `[DECISION: inside or outside the training budget]`. **code:** 10k transitions, before `learn()`, outside `--steps` (`train_sac.py:107`, `:118`) |

**PPO (B3):**
| Item | Value |
|---|---|
| Policy | `AsymmetricActorCriticPolicy`, pi [256, 256], vf [256, 256], zero-initialised `action_net` |
| Value LayerNorm | `[DECISION: vf_layer_norm on or off; not decided by P-146 (dependency report §3.4)]` |
| `log_std_init` | `[DECISION: e.g. −1 to −2, to match SAC's initial exploration]`; the environment clip count is logged |
| n_steps, batch, epochs, clip, GAE λ, learning rate | `[DECISION: from a PPO pilot, or SB3 defaults stated as such]` |
| Prefill | none (on-policy). `INFERENCE`: this is a disclosed asymmetry in favour of SAC if the prefill is outside SAC's budget |
| Trainer | **code:** none. No PPO trainer exists; `eval_policy.py` can load a PPO model by file name |

### 2.4 Episode (env spec revision 2 §2)
- Start (`DECISION` P-148 (1)): G2's `start_draw(seed)` (±1 mm, ±1°, solved) with every face's misalignment replaced by
  U(−m, m), m ~ U(3°, 6°), drawn from `default_rng([5, seed])` (**code**; revision 1 proposed `[3, seed, 0]`). No other
  override. The no-harm bank uses G2's draw unchanged.
- Commanded moves (`DECISION` P-148 (2)): **3 moves per episode**, each uniform over {U, U′, U2}, drawn from
  `default_rng([6, seed])` (**code**; revision 1 proposed `[3, seed, 3]`), in training and in the banks. The banks
  therefore do **not** cross every start with every move; the move mix of a bank is whatever its seeds give.
  `[DECISION: accept seed-drawn move sequences in the banks, or a balanced bank design (e.g. a fixed set of 3-move
  sequences crossed with starts)]`.
- About 215 decisions per episode (195–255; 65 per quarter-turn move, 85 per U2).
- The G2 procedure runs unchanged around each move's window; the end-of-move checks and `_seq_reasons(rec, 3)`
  classify the record.
- **Void starts (`DECISION` P-148 (1); code `g3_env.py:303-315`):** a start that fails the screening rule (§1.2) is
  void in training (no transitions, next seed) and, in the code's eval mode, raises `VoidStart` for an explicit seed.
  `PROPOSAL` (applies P-148's "screened out and redrawn" to the banks): a void start is excluded from every bank for
  every arm and never scored; bank seeds are screened before S3, and each bank is filled with screened seeds in seed
  order until its size is reached. `INFERENCE`: screening is policy-independent (the residual is 0 until the first window), so
  excluding a start for every arm keeps the pairing. Revision 1's rule (a pre-window failure is a failure for every arm)
  is replaced. Approach-contact failures are not screened and stay concordant failures. P-150: 7/40 starts void
  (17.5 %).
- Harness faults after the first decision: training — truncated, void, logged (T8); evaluation — §6.4.

### 2.5 Evaluation rules (`PROPOSAL`)
- **Only the final (full-budget, §2.3) checkpoint of each run is evaluated on the held-out and no-harm banks.** No checkpoint,
  run, learner seed, hyperparameter or arm is selected, dropped, re-trained or replaced after training starts. A run
  that diverged is evaluated as it is.
- Intermediate checkpoints (25k, 50k, 100k) are evaluated on the validation bank only, for learning curves; **no
  selection** is made on the validation bank (env spec §7; this differs from the literature update's §5.7 proposal of
  validation-based checkpoint selection, §10 item 5).
- The actor is fed the critic key filled with NaN (**code:** `eval_policy.py:42`). A non-finite action at evaluation is
  a **failure** of that arm's episode (reason `nonfinite_action`), not a void episode, and triggers the privilege-leak
  audit (§4.5 A1). **code: not so yet.** `G3Env.step` clips with `np.clip`, which passes NaN; the hook then raises, the
  child reports a harness error and the episode ends truncated and void; `eval_policy.py`'s summary does not count it
  as scored, void or error (env spec revision 2 §3.2). The scored evaluator must implement the rule above.
- Evaluation never stops early (`[DECISION: Q14]`; **code:** eval mode never stops early): after a guard stop Δq7 is
  latched to 0 and the move runs to its end, so every episode has a full G2 record.
- One episode per process, as G2 (**code:** each episode runs in its own child process, env spec §3.7;
  `eval_policy.py` also runs each seed in its own Python process); the policy zip is loaded and its SHA-256 checked
  against the manifest before the first step (not in the pilot evaluator).
- The B0 arm runs through G2's unmodified `TwoArm`; the B1, B2 and B3 arms through `G3TwoArm`.

### 2.6 Budget and compute cap
- **Per-seed budget: `[DECISION: 1×10⁵ or 2×10⁵ transitions, chosen by the user from the 50k-step SAC pilot's learning
  curve, before the freeze]`** (`DECISION` P-151: "Pilot first, then decide").
- **Pilot (`DECISION` P-151, P-146 D4):** one SAC seed, 50k steps, pilot training block 200000–209999, with
  `train_sac.py` (`6b0cdb3`; settings in §2.3). It is unscored; its result is disclosed in §0 and decides only the
  budget (and, if the user so decides, UTD and the initial exploration).
- **Measured throughput (`FACT`, P-150):** 0.67 / 1.56 / 2.65 decisions/s at 1 / 4 / 8 environments (eval mode, zero
  residual, one episode per process, quiet machine).
- `INFERENCE` from P-150 (8 environments, before void starts and learner time):

| Item | Transitions | Time |
|---|---|---|
| SAC pilot + its prefill | 5×10⁴ + 10⁴ | about 6.3 h |
| One scored run at 1×10⁵ | 1×10⁵ | about 10.5 h |
| One scored run at 2×10⁵ | 2×10⁵ | about 21 h (P-150) |
| 3 SAC + 3 PPO runs at 1×10⁵ | 6×10⁵ | about 2.6 days |
| 3 SAC + 3 PPO runs at 2×10⁵ | 1.2×10⁶ | about 5.2 days of simulation; about 6 days with overheads (P-150) |

  Void starts add about 2 min each (about 17 % of raw starts) unless the starts are pre-screened (P-151); training
  throughput with the prefetch and SAC updates is not yet measured (env spec §2.4).
- `[DECISION: total CPU-hour and wall-time cap for S1–S3]`, set after the pilot.
- The cap is checked against the measured rate **before the freeze**; the frozen plan (seeds × budget × banks) must fit
  in it. If it does not, the user reduces the plan before the freeze (seeds 5 → 3, bank size, B3), never after.

## 3. Runs and evaluation banks
### 3.1 Scored training runs
| ID | Runs | Learner seeds | Start seeds | Scored |
|---|---|---|---|---|
| G3-T-SAC | SAC, the chosen budget (1×10⁵ or 2×10⁵, P-151) each | 0, 1, 2 `[DECISION: + 3, 4]` | the screened training sequence (§3.3) | the final checkpoints are evaluated; training logs are reported |
| G3-T-PPO | PPO, the same budget each | 0, 1, 2 `[DECISION: + 3, 4]` | the same sequence | as above |
| G3-P | B0 prefill, about 20k transitions (D4; about 93 episodes at about 215 decisions; the pilot trainer's default is 10k) | — | prefill block | artifact, hashed |

### 3.2 Evaluation episodes (S3)
| ID | Bank | Start conditions | Arms | Scored |
|---|---|---|---|---|
| **G3-H** | held-out stress bank, distribution **S** = per-face misalignment U(−m, m), m ~ U(3°, 6°), screened starts, 3-move episodes (`DECISION` P-148 (1), (2)) | `[DECISION: N_H screened start seeds (one 3-move episode each)]` | B0, B1, B2_i, B3_i | **primary** (H1, H3, H4) |
| **G3-N** | no-harm bank, G2's start distribution, no stress, 3-move episodes | `[DECISION: N_N start seeds]` | B0, B2_i, B3_i (`[DECISION: B1 too?]`) | **co-primary** (H2) |
| G3-V | validation bank, distribution S | `[DECISION: N_V, e.g. 30 start seeds]` | every checkpoint of every run | reported only (learning curves) |
| G3-X | out-of-distribution, beyond S (e.g. misalignment 6–7°, μ 0.35) | `[DECISION: include or not; size]` | B0, B2_i, B3_i | reported only |
| G3-7 | G2's negative scenes with the policy acting: 2 each of jam, two_layer, collision, open_midturn | 8 per arm | B2_i, B3_i | scored as G2 §4.3 (detection still works with the residual on) |
| G3-8 | throughput and compute: transitions, wall time, CPU-hours, steps/s, memory, per run and per evaluation | — | — | reported only |

- **Bank sizes** are fixed before the freeze from a power calculation on the discordance pilot (§7): target power
  `[DECISION: 0.8]` for a minimum improvement of `[DECISION: e.g. +15 percentage points]` at the B0 failure rate measured
  by pilot E-B0 (`FACT`, P-150: 27 %, 9/33, a small pilot). `INFERENCE` (literature update §4.2): an unpaired 70 % vs
  85 % comparison needs about 120 conditions per arm; the paired design needs fewer if discordance is low.
- **Cost (`INFERENCE`, from P-150):** 100 held-out episodes × 8 arms (B0, B1, 3 × B2, 3 × B3) is 800 three-move
  episodes, about 172,000 decisions, about 18 h on 8 environments at 2.65 decisions/s, plus void starts if the bank is
  not pre-screened. (Revision 1's figure, 2,400 one-move episodes in about 20 h, assumed one move per episode.)

### 3.3 Seed blocks (`PROPOSAL`; the development part is resolved in the code)
**Conflict (`FACT`):** the G3 env spec §7 (revision 1) reserved **29800–29999** for G3 development; the G4 handoff
design (`experiments/PHASE_4_G4_HANDOFF_DESIGN.md` "Seeds", table, D-9) reserves **29800–29899** for the first handoff
pilot, "never used elsewhere afterwards". D24's follow-up comment (`stress_map.py`, `FOLLOWUP_SEED0`) notes the
reservation.

**Resolved in the code as proposed below (`FACT`, `experiments/G3_env/residual/residual_arm.py:70-73`, `f0c6c0c`):**
`SEED_BLOCKS = {"dev": (29900, 29999), "pilot": (50000, 50999), "pilot_train": (200000, 209999)}`. G4 keeps
29800–29899; the G3 seed guard refuses it (`tests/test_g3_residual.py` `test_seed_guard`). The G3 tests now use seed
29900. Used so far: dev 29900 (tests); pilot 50000–50039 (P-150). The other blocks below are not in the code yet. The
user has not approved the table as a whole (Q11).

**Used ranges (`FACT` from the env spec's text search, extended):** 10000–21003 (G1 era); 29001–29779 inside the pilot
space (G2 pilots, D24 29700–29779, D24 follow-up 29454–29498); 30000–30999 (G2 scored). Derived streams +500000,
+700000, +800000. G3 streams use list entropy `[3, seed, k]` and cannot collide with integer seeds.

| Block | Seeds | Use | Guard |
|---|---|---|---|
| G4 handoff pilot | 29800–29899 | G4 only, as its design proposes | G3 code refuses it (**code: in force**) |
| **G3 unit tests** | **29900–29999** | the env-spec tests (§8 of the env spec), short scene checks | never in a reported comparison (**code:** `dev`) |
| **G3 development pilots** | **50000–50999** | E-B0 calibration (done: 50000–50039, P-150), the residual-bound pilot (B1), reward-weight pilot, discordance pilot, throughput | never in a reported comparison (**code:** `pilot`) |
| **G3 pilot training starts** | **200000–209999** | the 50k-step SAC pilot (P-151) and any PPO pilot | training guard accepts it only with `--pilot` (**code:** `pilot_train`, selected by `--block`; no `--pilot` flag) |
| Scored training starts | 100000–189999 | pre-screened once (P-151); the screened list is a hashed artifact; environment i takes screened seeds i, i + 8, … | the trainer refuses a seed ≥ 190000 (`INFERENCE`: about 930 episodes per run at 2×10⁵ transitions and about 215 decisions per episode, about 1,120 raw seeds at 17 % voids) |
| B0 prefill | 190000–190999 | S1, shared by every SAC run | prefill only (**code:** not used; the pilot trainer pre-fills from its own training sequence) |
| Validation | 40000–40999 | G3-V | evaluator `--bank V` only |
| **Held-out** | **41000–41999** | G3-H | untouched until S3 |
| **No-harm** | **42000–42999** | G3-N; G2's distribution on new seeds (G2's 30000–30999 not reused) | untouched until S3 |
| Negative scenes | 43000–43099 | G3-7 | evaluator only |
| Out-of-distribution | 43100–43999 | G3-X, if adopted | evaluator only |
| Reserve | 44000–49999 | unassigned | — |

- The training environment refuses every seed in 40000–49999 and 29900–29999 outside test mode; the evaluator refuses
  every seed outside 40000–43999. (The env spec's evaluator guard, 41000–42999, would refuse validation seeds; §10 item 6.)
- `[DECISION: approve these blocks (Q11)]`. (The move of G3 code from 29800–29899 to 29900–29999 is done, `f0c6c0c`.)
- **Seed search** before the freeze (as P-141): no tracked record, result or log uses a seed in 40000–43999,
  100000–190999 or 200000–209999 except pilots in their own blocks; repeated and recorded at the freeze.

## 4. Hypotheses, endpoints, criteria and verdict (stated before any scored data)
### 4.1 Episode success (unchanged G2)
An episode succeeds iff its 3-move record (`DECISION` P-148 (2)) has G2's `pass = True` (`_seq_reasons(rec, 3)`): integrity, the magnets at every
step with steps = sim_steps = round(t/dt), magnet validity, solved at t0, the pre-t0 limits, start and approach
contacts, every per-move check (oracle, turn error ≤ 2°, drift ≤ 1°, penetration ≤ 0.5 mm, contacts, drive, roll-back,
core rotation ≤ 2°, causality, no guard stop, core slip ≤ 1 mm), the final oracle state, and the trial-level checks
(total slip ≤ 2 mm, rotation ≤ 2°, end misalignment ≤ 4°) (`FACT`, G2 §4.1; env spec §6).
- Q6 is resolved in effect by P-148 (1): S varies the misalignment only (no deliberate offsets), and starts that fail
  the pre-t0 limits are screened out (§2.4), so success is **exactly G2's** (`INFERENCE`; env spec revision 2 §6). No
  G3-specific success is defined.
- The verdict recomputes `pass` independently from every stored record (G2's frozen `analyze.recompute_seq`, an
  independent copy of the limits) plus the G3 failure reasons (`nonfinite_action`).

### 4.2 Hypotheses (`PROPOSAL`)
- **H1 (primary):** on the held-out stress bank G3-H, B2 (SAC residual) has a higher success rate than B0.
- **H2 (co-primary, no harm):** on the no-harm bank G3-N, B2 fails no episode that B0 passes.
- **H3 (secondary):** on G3-H, B2 has a higher success rate than B1 (learning beats a random residual of the same
  bounds).
- **H4 (secondary, PPO):** on G3-H, B3 vs B0 by the H1 rule; B2 vs B3 paired by learner-seed index. `INFERENCE`
  (literature update §5.3): PPO is expected to underperform at 1×10⁵–2×10⁵ transitions; this is reported as found.
- **Negative control:** B1 vs B0 on G3-H. B1 is not expected to improve on B0 (the bound pilot chooses bounds at which
  B1 does not degrade B0 on the development distribution). If B1 improves significantly, H1 is reported together with
  H3 and is not attributed to learning alone.

### 4.3 Endpoints
**Primary:** per-episode success (§4.1) on G3-H, paired by episode (start seed; the seed fixes the start and the
3-move sequence) across arms.

**Co-primary:** per-episode success on G3-N.

**Secondary (reported per arm, per seed, per move and per stress stratum; maxima and medians):**
- per-move core rotation and core slip relative to arm A; trial-level totals; end misalignment;
- turn error, drift, roll-back rotation;
- peak wrist |τ_z|, peak fingertip–cubie normal force, fingertip–cubie impulse, pad penetration;
- guard stops (F/T, stall), causality margin (steps between the 0.5 N force and the 5°/s layer onset);
- arm B ∫‖τ‖² dt (energy proxy; reported, not rewarded, `[DECISION: Q8]`); actuator saturation counts;
- residual usage: mean |a| per component, fraction of decisions at the bound (|a| > 0.95), J7 residual in P5;
- G2 failure reasons, tabulated per arm;
- training: return, success rate, critic loss, entropy coefficient, episodes, transitions, wall time, CPU-hours;
- validation-bank learning curves at 25k/50k/100k/200k (up to the chosen budget).

### 4.4 Statistical tests and decision rules (`PROPOSAL`)
**Per learner seed i, on a bank, B2_i vs B0** (and likewise B2_i vs B1, B3_i vs B0, B1 vs B0):
- b_i = episodes where B0 fails and B2_i succeeds; c_i = episodes where B0 succeeds and B2_i fails.
- **Exact two-sided McNemar:** p_i = min(1, 2·P(X ≤ min(b_i, c_i))), X ~ Binomial(b_i + c_i, 0.5); p_i = 1 if
  b_i + c_i = 0. α = 0.05.
- **Wilson 95 % interval** for each arm's success rate (z = 1.959964).
- **Paired difference** (B2_i − B0) with a 95 % paired score interval `[DECISION: Newcombe's paired method 10 — citation to be verified before the freeze — or an exact conditional interval]`.
- Per-seed classification on G3-H:
  - **IMPROVES:** b_i > c_i and p_i < 0.05;
  - **HARMS:** c_i > b_i and p_i < 0.05;
  - **NO DETECTABLE DIFFERENCE:** otherwise.

**No harm on G3-N, per seed i:**
- **NO HARM:** c_i^N = 0 `[DECISION: zero tolerance (proposed, as G2) or c_i^N ≤ c_max]`;
- **HARM ON NOMINAL:** otherwise; every such episode is listed with its G2 failure reasons.
- Reported: the Clopper–Pearson 95 % upper bound on B2_i's failure rate on G3-N. `INFERENCE`: with B0 near 100 % on
  G3-N, McNemar has little power to show harm, hence the count rule.

**Overall H1/H2 outcome (all learner seeds of B2; every seed reported):**
| Outcome | Rule |
|---|---|
| **RL HELPS** | every seed IMPROVES on G3-H, **and** every seed NO HARM on G3-N, **and** the anti-hacking sensitivity (§4.5 A3) leaves every seed IMPROVES |
| **RL HELPS ON STRESS, HARMS NOMINAL** | every seed IMPROVES on G3-H; at least one seed HARM ON NOMINAL |
| **INCONSISTENT ACROSS SEEDS** | at least one seed IMPROVES, not all, and none HARMS on G3-H |
| **NO DETECTABLE DIFFERENCE** | no seed IMPROVES or HARMS on G3-H. Stated with the paired-difference intervals. **No equivalence is claimed** unless every interval lies within ±δ `[DECISION: δ, or no equivalence claim]` |
| **RL HARMS** | at least one seed HARMS on G3-H and none IMPROVES |
| **MIXED** | at least one seed IMPROVES and at least one HARMS on G3-H |

- `INFERENCE`: requiring every seed to reach p < 0.05 (an intersection–union rule) keeps the error rate of the "RL
  HELPS" claim at or below 0.05 without a multiplicity correction; it is conservative with 3 seeds.
- H3 uses the same table with B1 in place of B0 ("LEARNING BEATS RANDOM" when every seed IMPROVES over B1).
- H4 uses the same table for B3 vs B0; B2_i vs B3_i (same index) is reported per pair with McNemar p, labelled
  exploratory.
- Aggregates over seeds (pooled success rate, an rliable probability of improvement) are reported as **descriptive,
  approximate** only (literature update U31); they never change an outcome.
- Per stress stratum (e.g. misalignment vs friction), per move: descriptive, no test unless pre-registered here
  `[DECISION]`.
- `[DECISION: a sequential test (literature U30) only if pre-registered; proposed: no]`.

### 4.5 Anti-hacking audits (`PROPOSAL`; RS §6, Phase 3 task 7)
| ID | Audit | Rule |
|---|---|---|
| A1 | **Privilege leak, on the actual final checkpoints** | env-spec O1/P2 rerun on each final zip: critic key replaced by random values, 1e6 and NaN → bit-identical deterministic actions on 100 recorded actor observations; `autograd.grad(action, priv)` is None. A failure makes **that policy INVALID** (its arm is not reported as a result) |
| A2 | Actor observation provenance | env-spec O2/O3 (recording proxy, cube scramble) at the frozen code; failure blocks the freeze |
| A3 | **Contact-exploitation sensitivity** | for each B2/B3 success, flag the episode if its peak fingertip–cubie normal force, fingertip impulse, pad penetration, cubie penetration or peak |τ_z| exceeds B0's maximum over the same bank by `[DECISION: factor, e.g. 1.5×]`. The H1 outcome is recomputed with flagged successes counted as failures; "RL HELPS" requires every seed to IMPROVE in this recomputation too. Flagged episodes are listed and reviewed; physics exploitation found → engineering review (CLAUDE.md), never a reported win |
| A4 | Reward–success consistency | episodes in the top decile of shaped return that G2 classifies as failures are listed per run (the reward-hacking signature) |
| A5 | Static scan | env-spec H6: no write to the audited arrays, no `mj_resetData`, `mj_setState` or `mj_forward` on the simulation data in any G3 module |
| A6 | Seed audit | every training log seed is in its block; no bank seed appears in any training or pilot log; the training start sequence is identical across runs |
| A7 | Integrity in every record | G2's model audit, edit audit, magnet counter and magnet validity (as §4.1) in every training and evaluation record |
| A8 | Residual saturation | fraction of decisions at the bound and stall trips per arm; a policy at the bound in > `[DECISION: e.g. 50 %]` of decisions is flagged for review (reported) |
| A9 | Negative scenes | G3-7: each final policy in jam, two_layer, collision and open_midturn, judged as G2 §4.3 |

### 4.6 Verdict (`analyze`)
**INVALID** if any of the following (G2 §4.4, adapted):
- no training manifest or no evaluation manifest; a record or log that does not parse;
- a ledger SHA-256 mismatch (training ledger, evaluation ledger); a record without a ledger line, or a ledger key with
  more than one line or without a record;
- any file or directory the procedure does not produce, including any `*.tmp` at verdict time;
- an inconsistent start log (training or evaluation);
- a frozen path that differs between the manifest commit and HEAD, or has uncommitted changes;
- the manifest's run list or episode list differs from the registered builders; its frozen paths differ from the
  runner's `FROZEN_PATHS`;
- an artifact SHA-256 differs from its manifest: G2's artifacts (robot model, calibration, meshes, magnet table, V3
  records), the prefill buffer, a training config, **a final checkpoint** (the evaluation manifest's copy vs the training
  ledger vs the file);
- an environment field differs: Python, MuJoCo, NumPy, SciPy, SB3, Gymnasium, torch (build string included), the
  lock-file hash, CPU model, **torch and OMP thread counts**;
- a record's metadata (stage, run, arm, learner seed, bank, episode, commit) differs from its manifest entry;
- a record's stored `pass` differs from the independent recomputation;
- any arm evaluated on a different episode list from the others on the same bank;
- a training or evaluation seed outside its block (A6);
- the §6.6 reproduction check fails;
- a privilege-leak failure (A1) makes the affected policy's arm INVALID; the others stand.

**INCOMPLETE:** a training run below its budget, or a manifest episode without a record. After the start limits of §6
an incomplete stage is **NOT PASSED** under this pre-registration.

**VALID** (the G3 gate evidence): neither INVALID nor INCOMPLETE, every audit run and reported. A VALID result carries
the H1/H2 outcome of §4.4, the H3 and H4 outcomes, A3's sensitivity, and the G3-7 table. **Any outcome category,
including RL HARMS and NO DETECTABLE DIFFERENCE, is a valid G3 result** (VALIDATION_PLAN G3).

**Reported regardless:** every seed, every arm, every bank; Wilson intervals; failure narratives (literature U29); G3-8.

## 5. Mapping to VALIDATION_PLAN G3
| G3 checklist item | Evidence |
|---|---|
| Action/observation/frame specification and reward unit tests | the env spec (approved version) and its ~35 tests (E1–E10, O1–O7, R1–R7, H1–H6, T-all, M1, E16–E19, P1–P3, X1), 0 skipped (§7) |
| Classical B0 and no-op/random residual controls on matched starts | B0 and B1 on G3-H and G3-N, paired by episode; B0 identity check (§6.6) |
| SAC residual trained with seed/config/checkpoint/logging, held-out evaluation; PPO optional | G3-T-SAC (and G3-T-PPO, `DECISION` D5) with hashed configs, checkpoints and logs; G3-H from final checkpoints only |
| All physics validity checks active during RL evaluation | every evaluation record carries G2's integrity, magnet and per-move checks; the verdict recomputes them; A7 |
| Training steps, wall time, CPU resources, uncertainty, negative cases | G3-8; Wilson and paired intervals, per-seed McNemar; G3-7; every negative outcome reported |

## 6. Run integrity
### 6.1 Commands (`PROPOSAL`; WSL, repo root, after the freeze)
`~/.venvs/rubiknetic/bin/python experiments/E9_scored_g3/run.py prefill`, then `train --all`, then `evaluate --all`,
then `analyze.py` `[DECISION: names and layout]`.

### 6.2 Manifests, logs and ledgers (as G2 §6)
- **Training stage:** `results_train/` must be empty at the first start. `TRAIN_MANIFEST.json` is linked atomically. It
  holds the run list (algorithm × learner seed), the training start-sequence definition, every training config and its
  SHA-256, the prefill definition, the environment (§4.6 fields), the frozen paths, the commit and G2's artifact
  SHA-256s.
- **Per run:** `config.json`; checkpoints `ckpt_{25k,50k,100k,200k}.zip` (up to the chosen budget); resume state (replay buffer, optimiser, RNG
  states of Python, NumPy, torch and each environment) if resumes are allowed; `episodes.jsonl` (start seed, move, end
  reason, return, G2 pass, transitions, wall time, load average); `learner.csv` (losses, entropy coefficient, UTD
  actually achieved); `env.json`.
- `TRAIN_LEDGER.txt`: one line per artifact with its SHA-256, written after fsync and `os.link` (never overwritten).
  `TRAIN_STARTS.txt` logs each start and its resume plan before it is applied.
- **Evaluation stage:** `results_eval/` must be empty at the first start. `EVAL_MANIFEST.json` holds the episode list
  (bank × start seed × move × arm), the **final checkpoint SHA-256 of every run copied from the training ledger**, the
  bank definitions, the environment, the frozen paths and the commit. `EVAL_LEDGER.txt` and `EVAL_STARTS.txt` as G2.
- Every record stores the manifest commit, the start's HEAD, the arm, the checkpoint SHA-256 it loaded, and
  `torch.get_num_threads()`.

### 6.3 Resume and interruption limits (`PROPOSAL`)
- **Evaluation:** as G2: at most 5 resumes (6 starts); in-flight temporary files moved to `_interrupted/`; records
  without a ledger line reconciled; each start logs the records present; still INCOMPLETE after the fifth resume →
  NOT PASSED.
- **Training:** `[DECISION: (a) an interrupted run restarts from scratch with the same learner seed in a fresh folder, at most 2 times, the interrupted partial run kept and reported (bit-reproducible); or (b) resume from the last full checkpoint with saved replay buffer and RNG states, at most 3 times, the run flagged "resumed" and not claimed bit-reproducible unless the §7 resume-identity test passes]`.
  Start seeds are never reused: after a resume, the run continues at the next unused episode index, and the discarded
  transitions are logged.
- A training run still below its budget after the limit is INCOMPLETE; G3 is NOT PASSED under this pre-registration.
  No run is replaced by another learner seed.

### 6.4 Errors (phase-based, as G2 §6)
- **Before an episode's first control step** (any type or message): a load error; retried in a fresh worker at most 3
  times; if it persists, the stage is interrupted (resume), never recorded as a failure or a void episode.
- **After the first step:** MemoryError, OSError, the magnet-availability refusal or a broken worker pool interrupt the
  stage (exit 3).
- Any other exception after the first step:
  - in **evaluation**, a failing record for that arm (as G2);
  - in **training**, a void episode (T8: truncated, logged; transitions before it stay in the buffer). More than
    `[DECISION: e.g. 1 %]` void episodes in a run make that run INVALID (harness unreliable).
- Wall-clock watchdog (T9): an episode over 5× the measured median is void in training, an interruption in evaluation.
  **code:** not implemented (env spec revision 2 §5.3); must exist before the freeze.
- **code (train mode):** a harness error after the first decision gives a truncated, void episode; 20 void starts in a
  row raise an error in `reset()` (`g3_env.py:325`).

### 6.5 Frozen paths (`PROPOSAL`)
- this file; the G3 runner, trainer, evaluator, analyser and self-check; the G3 environment, `G3TwoArm`, the
  observation and reward modules, the asymmetric policies (from `experiments/G3_env/deps_probe/asym_ac.py`, moved into
  frozen G3 code); `tests/test_g3_*.py`; D25's NumPy magnet callback as adopted for G3 (P-148 (4)) and its equivalence
  tests. (`INFERENCE`: today these are `experiments/G3_env/residual/residual_arm.py`, `experiments/G3_env/env/g3_env.py`,
  `experiments/G3_env/train/*.py` and `asym_ac.py`; the scored versions may be moved or copied into the runner's
  folder before the freeze, under the runner-location decision of the status block and §6.1.)
- **G2's whole frozen set** (`experiments/E8_scored_g2/run.py` `FROZEN_PATHS`), which must stay clean;
- `pyproject.toml` and `uv.lock` (the `rl` group pins).
- Coverage tests as G2: every repository module loaded by a training worker, an evaluation worker and the learner is
  frozen; every repository file a worker opens is frozen or a hashed artifact.

### 6.6 Reproduction checks (`PROPOSAL`)
- **B0 identity:** on `[DECISION: e.g. 6]` pre-registered G3-H episodes, B0 via G2's `TwoArm` and via `G3TwoArm` with
  a ≡ 0 give identical records except `wall_s` (`final_qpos_sha256` included). Failure → INVALID.
- **Evaluation determinism:** after S3, `[DECISION: e.g. 2 per arm]` episodes chosen by a pre-registered seed are re-run
  and must equal their records bit for bit. Failure → INVALID.
- **Training determinism** (pre-freeze, §7): one short run (e.g. 2,000 transitions) twice gives bit-identical
  parameters at the frozen thread count.

### 6.7 Procedure
- No other WSL jobs during scored stages (G2 pilot 4's memory errors); each record stores its load average; the runner
  refuses to start with less than `[DECISION: free memory, measured for 8 workers + learner]`.
- Before a resume, leftover worker processes are found and stopped.
- The verdict is read-only, deterministic on unchanged files, and may be re-run; every run is written to
  `verdict_runs/VERDICT_<UTC time, microseconds>.{md,json}` in exclusive-create mode; a file-read INVALID must reproduce
  on a re-run to stand (G2 §6).
- Statistics are computed twice: SciPy (`binomtest`) and an independent exact sum in the verdict, tested to agree.

## 7. Evidence before the freeze
| # | Prerequisite | Status |
|---|---|---|
| Q-1 | The user's decisions on env-spec Q1–Q14 and every `[DECISION]` here (§9) | partly: Q2, Q5 decided (P-148), Q6 resolved in effect (P-148 (1)); the rest open |
| Q-2 | D24 follow-up results committed; the user chooses S (training and held-out) | **done:** results `7b5b10c`; S chosen (P-148 (1)) |
| Q-3 | Dependency pins added to `pyproject.toml`/`uv.lock` (`rl` group), DECISION_LOG entry | **done:** P-149 (`4ce7c7a`) |
| Q-4 | Environment implemented in new files; ~35 env-spec tests pass with `G2_REQUIRE_SCENE=1`, 0 skipped; G2's 63 tests still pass; D25's NumPy magnet callback wired in for G3 with its equivalence tests (P-148 (4)) | **in progress:** environment implemented (`f0c6c0c`); 20 G3 tests pass with the slow tier (P-150), covering part of the env-spec list (env spec revision 2 §8); D25 callback not yet wired in; T9 and the non-finite-action rule not implemented |
| Q-5 | Throughput: 1, 4 and 8 environments (and the learner), quiet machine; then the compute cap (§2.6) | **partly done:** environments measured (P-150: 0.67 / 1.56 / 2.65 decisions/s); training throughput with the learner and the prefetch comes from the SAC pilot; compute cap open |
| Q-6 | **E-B0:** B0 on S in the frozen episode format, development pilots block, enough episodes to estimate its failure rate (target 10–50 %, design D1) | **done (pilot):** P-150, 27 % (9/33) on seeds 50000–50039, 7/40 void; to be repeated at the final code (Q-13) |
| Q-7 | Residual-bound pilot (B1): the largest bound at which B1 does not degrade B0 (design D2); bounds confirmed or reduced | not started (the J7 bound was set to ±1.5° by P-148 (3), not by this pilot) |
| Q-8 | Reward-weight pilot (B0/B1 returns; Q8) | not started |
| Q-9 | 50k-step SAC pilot, one seed, pilot training block: the critic learns; UTD and `actor_log_std_bias` chosen; **the user chooses the per-seed budget (P-151)**; `[DECISION: a PPO pilot for its hyperparameters]` | **trainer ready** (`6b0cdb3`, smoke test passes); pilot not yet run (no committed result) |
| Q-9b | Training starts pre-screened offline once; the screened sequence is a hashed artifact used by every run (P-151) | not started |
| Q-10 | Discordance pilot → bank sizes N_H, N_N by the §3.2 power rule | not started |
| Q-11 | Training determinism and (if §6.3 b) resume-identity tests | not started |
| Q-12 | Smoke runs at the final code: a short training run killed and resumed per §6.3; an evaluation kill-and-resume; verdict PASS on the smoke | not started |
| Q-13 | Self-check: B0 identity (§6.6) and pilot records reproduced at the final code; frozen paths clean | not started |
| Q-14 | Seed search (§3.3) | not started |
| P-7 | Independent reviews until "ACCEPTABLE AS IS" | not started |
| P-8 | The user's approval; freeze commit; DECISION_LOG | not started |

## 8. Limitations (to be stated with any G3 result)
1. **Simulation only;** every `ASSUMPTION` of §0.7 applies. Nothing here establishes sim-to-real transfer.
2. **B0 and the commanded-torque observation are abstractions** the real xArm cannot run (P-134).
3. **Scope:** U-family moves (U, U′, U2) from G2's single stabiliser grasp; no regrasp, no other faces (G4), no camera
   state (G5).
4. **Privileged training:** the critic sees simulator state. The actor has no layer-angle source; its J7 angle is the
   only proxy (D3). A real deployment would need G5's estimate.
5. **Stress distribution:** chosen from D24's B0 failure edges on small pilot samples (P-148 (1): misalignment only); the
   result holds for S, G2's distribution (no-harm) and, if adopted, G3-X only, and only for **screened** starts: starts
   whose start sequence already fails G2's start rules (e.g. cubie penetration at 5.5–6°) are excluded.
6. **Few training seeds** (3, or 5): the per-seed rule is conservative; aggregate intervals over seeds are not
   trustworthy at this count (literature U31).
7. **Budget:** 1×10⁵ or 2×10⁵ transitions per run (P-151) is small for PPO (literature §1.4); a B3 deficit at this
   budget does not show PPO cannot learn the task. The budget is chosen after seeing the SAC pilot's learning curve
   (§0.1).
8. **Matched budget, not matched information:** SAC receives the B0 prefill `[DECISION: inside or outside its budget]`
   (**code:** outside `--steps`); PPO cannot use it.
9. **Sensor model:** no latency, bias drift or bandwidth limit; no policy computation delay; F/T force noise assumed;
   G2's guard noise is one stream restarted every episode, so false-stop risk is correlated across episodes.
10. **Determinism:** bit-reproducibility holds for the pinned versions, the fixed thread count and the CPU used; SB3
    does not guarantee it across PyTorch releases or platforms (dependency report pitfall 4).
11. **Success is G2's classification** of the whole 3-move trial: an episode that achieves the turns but fails a G2
    tolerance (e.g. core rotation 2.09° in total, seed 50010 in P-150) is a failure, and one failed move fails the
    episode. The pre-t0 limits count only through the start screening (Q6 resolved in effect by P-148 (1)).
12. **Fixed schedule:** timing and grip force are not learned (D2); "faster" or "gentler" grip is out of scope.
13. **J7 bound:** ±1.5° (P-148 (3)), set to stay under G2's 2° stall rule, not by a bound pilot.

## 9. Open decisions (index of `[DECISION]` placeholders)
**Decided since the skeleton (filled in above):** Q2 J7 bound ±1.5° (P-148 (3)); Q5 3 moves per episode (P-148 (2));
Q6 exact G2 success, in effect (P-148 (1)); the stress distribution S (P-148 (1)); the pins (P-149); the D24
follow-up citation (`7b5b10c`); the B0 rate in the episode format (P-150); the budget procedure (P-151: pilot first,
then the user chooses 1×10⁵ or 2×10⁵); pre-screened, shared training starts (P-151); the G3 development seed blocks
(as coded; the full table still needs Q11).

**Environment contract (env spec §9):**
- Q1 window (P3–P6) · Q3 axis bound box/disk · Q4 hold vs interpolation · Q7 F/T force noise and gravity
  compensation · Q8 reward weights and energy · Q9 arm A in the actor · Q10 checks on in training (proposed yes) ·
  Q11 seed blocks (§3.3) · Q12 run-time substitution · Q13 B1 form · Q14 termination asymmetry. (Each is implemented as
  proposed in the code; implementation is not approval.)

**New since the skeleton (from the code and P-148):**
- the start-screening rule: cubie penetration only (P-148's wording) or every G2 start rule (the code) (§1.2);
- bank move sequences drawn from the seed, or a balanced design (§2.4);
- prefill size and sharing (§2.1 S1);
- the per-seed budget after the pilot (§2.3, §2.6).

**This pre-registration:**
- runner location and command names;
- the out-of-distribution set;
- learner seeds 3 vs 5; curriculum (none proposed);
- SAC: UTD, `actor_log_std_bias`, prefill inside or outside the budget;
- PPO: value LayerNorm, `log_std_init`, the other hyperparameters, a PPO pilot;
- number of environments, torch thread count, free-memory floor, compute cap;
- bank sizes N_H, N_N, N_V; power target and minimum effect; B1 on the no-harm bank;
- the paired-difference interval method; equivalence margin δ or none; stratum tests; sequential testing;
- the no-harm rule (zero tolerance or c_max);
- audit thresholds (A3 factor, A8 saturation fraction); the void-episode cap;
- training resume policy (restart vs resume) and limits;
- the number of identity and determinism re-runs (§6.6).

## 10. Inconsistencies found among the input documents (for the user and the reviewers)
Status as of skeleton update 1: **RESOLVED** (how), **OPEN**, or **CHANGED** (the question now has a different form).

1. **RESOLVED (code, `f0c6c0c`).** **Seed blocks:** env spec §7 reserves 29800–29999 for G3 development; the G4 handoff
   design reserves 29800–29899. Proposed fix in §3.3 (G3 unit tests 29900–29999; G3 pilots 50000–50999 and
   200000–209999). The committed residual hook (`0bde075`, `experiments/G3_env/residual/`, `tests/test_g3_residual.py`)
   already runs on seed 29800 and its runner accepts 29800–29999; under the fix it moves to 29900–29999. *Now:*
   `SEED_BLOCKS` implements the fix and the tests use 29900; env spec revision 2 §7 follows. The full table still needs
   the user's approval (Q11). `experiments/G3_env/residual/README.md` still says 29800–29999 (stale; not edited here).
2. **RESOLVED (P-150).** **Budget:** design D4 and the literature update estimate about 8 h per 2×10⁵-step seed; env
   spec §2.4 estimates about 24 h (one move per episode, 69 % of the physics outside the window). Only the throughput
   measurement settles it. *Now:* measured, about 21 h per 2×10⁵ decisions on 8 environments (3-move episodes); the
   budget itself is open until after the pilot (P-151).
3. **RESOLVED (env spec revision 2).** **Env spec §0 is stale on D24:** it says no D24 result is committed; the results
   are committed at `42cfd00` (follow-up `7b5b10c`).
4. **RESOLVED (by following the decision; unchanged).** **Design D3 text vs decision D3:** the design's proposal text (kept "as written") evaluates one policy with and one
   without the privileged angle; decision D3 makes the evaluated actor non-privileged, with the angle in the critic only.
   This pre-registration follows the decision; no privileged-actor arm is evaluated.
5. **OPEN (this document's proposal stands; needs the user's approval with Q11).** **Checkpoint selection:** the literature update §5.7 proposes a validation range "for checkpoint selection"; the env
   spec §7 forbids selection and evaluates the final checkpoint. This pre-registration follows the env spec.
6. **OPEN (no evaluator exists yet).** **Evaluator seed guard:** env spec §7 lets the evaluator accept only
   41000–42999, but the validation bank 40000–40999 must also be evaluated (learning curves). §3.3 widens the guard by
   bank. The code's guard is per named block (`RA.check_seed`); no bank block is defined yet.
7. **OPEN, and now also a code gap.** **Non-finite actions:** env spec §3.2 voids the episode on a NaN or infinite
   action. At evaluation this would let a diverged policy escape scoring; §2.5 counts it as a failure (training keeps
   the void rule). The code voids it in both modes, and `eval_policy.py` does not count such episodes (env spec
   revision 2 §3.2).
8. **RESOLVED (P-148 (2), P-150).** **D24 format vs G3 format:** D24's failure rates come from 3-move sequences with the
   failures in the second and third moves; G3 episodes are one move (unless Q5 changes it). B0's rate must be
   re-measured in the G3 format (Q-6). *Now:* G3 episodes are 3 moves (P-148 (2)); B0 measured in that format, 27 %
   (P-150), with failures also in move 1.
9. **RESOLVED (P-148 (1)).** **Offsets and Q6:** D24 shows offsets fail only G2's start rule, so they give a residual no
   room; Q6 matters only if the user still wants offsets in S. *Now:* S has no deliberate offsets; success is exact G2
   success.
10. **OPEN (sharper after P-150).** **PPO status:** VALIDATION_PLAN G3 and RS §7 call PPO optional ("if resource budget
    permits"); P-146 D5 includes it. The decision governs; if the compute cap cannot fit it, the user drops it before
    the freeze. P-150 puts 3 SAC + 3 PPO seeds at 2×10⁵ at about 6 days; no PPO trainer exists.
11. **OPEN.** **Curriculum:** the Phase 3 plan (task 4) and RS §5 describe a curriculum; the design and env spec train
    directly on S. A decision is needed.
12. **OPEN (unchanged; the code follows the env spec).** **RS §3 vs the env spec:** RS §3 lists a "current face angle
    estimate" in the observation and terminations on slip and excess force; the env spec keeps the angle critic-only
    (D3) and does not terminate on mid-move slip (G2 judges it at the move's end). RS §3's task is a 90° turn; G3
    includes U2 (180°) and now 3 moves per episode.
13. **CHANGED.** **Prefill nesting:** env spec §7 places the prefill block 190000–190999 inside the training block
    100000–199999. Harmless at about 3,000 episodes per run, but §3.3 adds a guard so the training sequence cannot
    reach it. *Now:* about 930 episodes per 2×10⁵ run, so nesting is harmless; but the pilot trainer does not use a
    prefill block at all (it pre-fills from its own training sequence, 10k by default vs D4's about 20k). Decision
    needed (§2.1 S1).

**Added in skeleton update 1 (code vs documents and decisions; for the user or the main session):**

14. **OPEN.** **Start-screening rule:** P-148 (1) names G2's cubie-penetration rule; the code screens every G2 start
    rule (judged contacts, penetration, stand-drop shift, t0 offset). Some of P-150's void starts are t0 offsets of
    3.03–3.04 mm, which the literal P-148 rule would not screen (§1.2).
15. **OPEN.** **D25 magnet callback:** decided for G3 (P-148 (4)); not wired into the G3 code (§0.7, Q-4).
16. **OPEN.** **P-151 pre-screened training starts:** decided; `train_sac.py` screens online instead (§2.3, Q-9b).
17. **OPEN.** **Random streams:** the code uses `[5, seed]` (misalignment) and `[6, seed]` (moves), not the env spec's
    `[3, seed, 0]` and `[3, seed, 3]`. Harmless (`INFERENCE`), but this document now names the code's streams (§2.4).
18. **OPEN.** **Bank design:** 3-move sequences drawn from the seed replace "every start crossed with all three moves"
    (§2.4).
19. **OPEN.** **Termination details:** T1/T2 end through G2's failing record (no early `invalid` termination); T9 not
    implemented (env spec revision 2 §5.3; §6.4).
20. **OPEN.** **Learner threads:** the pilot trainer uses 2 learner threads; §2.3 proposes 1 (or a fixed k). The pilot's
    determinism and throughput refer to its own setting.
21. **OPEN (minor).** **Reward details:** move 1's shaping starts at its first decision while moves 2–3 start at the move
    start; the smoothness penalty crosses move boundaries although the actor's previous-action field resets per move
    (env spec revision 2 §5.1).
22. **OPEN (minor, P-150 wording).** P-150 says every B0 failure was a core rotation > 2° "in a move"; the summary
    shows seed 50010 failing only the trial-level total core rotation (2.09°). Eight of nine failures include a per-move
    core-rotation failure (§0.3). The DECISION_LOG and `experiments/G3_env/b0_rate/README.md` were not edited here.
23. **OPEN (stale files, not edited here).** `experiments/G3_env/residual/README.md` (29800–29999, ±3° J7, 3-field
    critic, "no Gymnasium wrapper"); `experiments/G3_env/env/README.md` line 4 ("worker thread"; the code uses a child
    process); the docstring of `tests/test_g3_residual.py` ("full 3 deg bound").
