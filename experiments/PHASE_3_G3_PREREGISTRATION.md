# Phase 3 (G3) Pre-registration: residual RL on G2's classical controller (B0 / B1 / B2 SAC / B3 PPO)

**Status: DRAFT SKELETON, NOT IN FORCE — pending the user's decisions.**
- Drafted 2026-11-28 from `experiments/PHASE_3_G3_DESIGN.md` (P-146), `experiments/PHASE_3_G3_ENV_SPEC.md` (DRAFT),
  `docs/research/G3_DEPENDENCIES_2026-11-28.md`, `experiments/D24_b0_stress_map/README.md`,
  `docs/research/G3_RL_LITERATURE_UPDATE_2026-11-28.md`, `docs/RL_EXPERIMENT_SPEC.md`, `docs/VALIDATION_PLAN.md` G3
  and the structure of `experiments/PHASE_2_G2_PREREGISTRATION.md` (revision 7, in force).
- **Documents only.** No G3 runner, training code, policy, checkpoint, evaluation bank or result exists for this
  document. No simulation was run to write it. Nothing here changes a frozen G2 file, the master specification, the
  RL experiment specification or a decision.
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
     at the failure edges on seeds 29454–29498 (`cceec84`; `[DECISION: cite its results once committed]`);
   - the dependency probe on toy environments only (`f9956cf`);
   - the environment contract (DRAFT, `9b11625`);
   - the residual hook (`G3TwoArm`, 13 tests; `0bde075`), whose simulation tests run on development seed 29800;
   - `[DECISION: list every G3 pilot of §7 here once run, with seeds and commits]`.
   Only the evaluation banks (§3, seeds 40000–42999 and the negative-scene block) and the scored training start
   sequence are independent of the design.
2. **Why stress conditions (`FACT`, D24):** under G2's start draw (±1 mm, ±1°), B0 passed 128/128 (P-143), so a
   residual has no room to raise success there (design D1). In D24, B0 failed in two conditions only:
   - per-face start misalignment ±5°: 2/4 G2 pass; failure = core rotation > 2° in a move (2.24°, 2.26°, 2.68°);
   - pad friction μ 0.4: 1/3 G2 pass; failure = causality at the U2 grasp (layer motion 1–2 ms before the 0.5 N
     fingertip force), with turn error ≤ 0.11°;
   - cube offsets of 3–5 mm failed **only G2's pre-t0 offset rule** (turn OK 4/4 at each size).
   - `INFERENCE`: offsets give a residual acting in P3–P6 no room to help (the start rule fails before the window), and
     the friction failure is narrow and check-specific (D24 README "Reading").
3. **D24 rates are not per-episode rates (`INFERENCE`).** D24 ran 3-move sequences "U U′ U2" from one start; the
   misalignment failures occurred in U′/U2 after a U, and the friction failures at the U2 grasp. G3 episodes are
   `[DECISION: Q5 — one move per episode (env spec §2.3) or k moves]`. B0's failure rate on the chosen distribution in
   the chosen episode format must therefore be measured before the freeze (§7, pilot E-B0).
4. **B0 is an abstraction** (`DECISION`, P-134): G2's torque-level Cartesian impedance and J7 torque law, which the real
   xArm cannot run. The actor's commanded-torque observation shares this abstraction (env spec §4.1).
5. **Privileged state** (`DECISION`, P-146 D3): the simulator's layer angle and the other critic fields (env spec §4.2)
   reach the critic in training only. The evaluated policy is the actor alone, fed with the critic key filled with NaN
   (§2.5).
6. **Budget estimates disagree (`FACT`):** the design estimated about 8 h per 2×10⁵-step seed (design D4; literature
   update §5.1, counting window steps only); the env spec estimates about 24 h per seed on 8 workers with one move per
   episode (env spec §2.4, from G2's scored wall times). Neither is a throughput measurement. The compute cap is set
   after that measurement (§2.6).
7. **`ASSUMPTION`s carried from G2** (G2 pre-registration §0.6) apply unchanged: M7's clearance, rounded edge,
   uncalibrated turning torque, core mass and inertia, the L0 magnet force law, pad μ and compliance, the F/T sensor
   model, the Menagerie joint parameters, the soft-constraint linkage, collision-geometry-only cube contact. Added by
   G3: the observation F/T force noise σ_F `[DECISION: Q7; proposed 0.1 N]`; no sensor or policy latency.
8. **Simulation only.** Nothing here establishes sim-to-real transfer.

## 1. System under test
### 1.1 Physics and B0 (frozen by G2, unchanged; `FACT`)
Exactly G2 §1 (cube M7 with L0 magnets checked at every step, free core, two xArm7 arms, Gripper G2 models, arm A pads,
arm B C1 fingertips, wrist F/T sensor, stand, 0.5 ms timestep, visuals off) and G2 §2 (the start sequence, the approach,
arm A position servos, arm B Cartesian impedance with the open-only integral, the J7 torque law, the per-move schedule,
the F/T stop at 1.0 N·m and the stall rule). Code: G2's frozen set (`experiments/E8_scored_g2/run.py` `FROZEN_PATHS`),
read-only.

### 1.2 G3 additions (`PROPOSAL`, env spec; new files only)
| Part | Configuration | Source |
|---|---|---|
| Residual | 6-D, `a ∈ [−1, 1]⁶`: Δp ±3 mm per axis in the nominal task frame T; axis tilt ±2° per component about e1, e2 (`[DECISION: Q3 box or disk]`); J7 roll target ±3° signed by the commanded roll direction | `DECISION` P-146 D2; env spec §3.1 |
| Effective J7 bound | G2's stall rule (2° lag on the nominal command, 20 ms) is kept; the J7 residual is then effectively about ±1.9° during the roll and ±3° outside it | `[DECISION: Q2 — accept, or reduce the J7 bound to ±1.5–2°]`; env spec §3.3 |
| Injection | `G3TwoArm(TwoArm)` overrides `impedance()`, `j7_control()`, `set_roll()`; every G2 procedure variable stays nominal; bound into `two_arm.TwoArm` at run time in the worker process so G2's own `run_seq` and classification run | `[DECISION: Q12]`; env spec §3.3, §3.7 |
| Rate and window | 20 Hz (100 physics steps), zero-order hold `[DECISION: Q4 — hold or linear interpolation]`; acts in P3–P6 (close to open command), held in P7, cosine-ramped to 0 in P8, 0 elsewhere | `DECISION` D2; `[DECISION: Q1]`; env spec §2.2, §3.5 |
| Actor observation | 57-D, non-privileged only (robot joints, commanded torques, pose errors vs nominal, F/T mean and peak with its own noise stream, aperture, arm A joint errors `[DECISION: Q9]`, move, phase, fractions, previous action); fixed normalisation | env spec §4.1 |
| Critic-only observation | 29-D privileged (layer angle unwrapped, remaining turn, layer rate, drift, core slip and rotation, fingertip force and torque, penetrations, contact flags, t0 offset, stress parameters, magnet tilt) | `DECISION` D3; env spec §4.2 |
| Reward | potential-based progress, slip, rotation and drift; F/T peak, action-size and smoothness penalties; terminal ±5 from G2's classification only | `[DECISION: Q8 — weights, set by the B0/B1 pilot]`; env spec §5.1 |
| Termination | training: early on certain G2 failure (T1–T7), void on harness faults (T8, T9); evaluation: never early | `[DECISION: Q14]`; env spec §5.3 |
| Success | G2's `pass` for the episode's record, unchanged (`_seq_reasons`) | `[DECISION: Q6 — exact G2 success, or a named G3-specific success without the pre-t0 limits]`; env spec §6 |
| Software | stable-baselines3 2.9.2, gymnasium 1.4.0, torch 2.15.0+cpu (CPU index), in a separate `rl` dependency group; Python 3.12.3, MuJoCo 4.0.1, NumPy 2.5.4, SciPy 1.18.1 unchanged | `PROPOSAL` (dependency report §1); `[DECISION: approve the pins; DECISION_LOG entry when introduced]` |
| Asymmetric actor-critic | `AsymmetricSACPolicy` (critic LayerNorm, zero-initialised actor mean), `AsymmetricActorCriticPolicy` for PPO (zero-initialised `action_net`) | `DECISION` D3/D4; dependency report §3.2 |
| Processes | one environment per process (`SubprocVecEnv`, `forkserver`), magnet callback installed in the worker; P-130's per-step magnet counter kept | env spec C4; dependency report pitfall 7 |

## 2. Procedure
### 2.1 Stages (`PROPOSAL`)
1. **S0, pre-freeze evidence** (§7). Unscored; development and pilot seeds only.
2. **Freeze** (status block).
3. **S1, B0 replay prefill:** about 20k B0 transitions (residual 0) on prefill seeds, generated **once** and shared by
   every SAC run (`DECISION` D4; `[DECISION: count the prefill inside or outside SAC's budget, §2.3]`).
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

- Every arm sees the same start, the same commanded move and the same observation-noise stream `[3, seed, 1]` on a
  given episode, so outcomes are paired by episode.
- `[DECISION: optional ablation arm "B0 via the subclass with a ≡ 0"; proposed only as the §6.6 identity check, not as an arm]`.

### 2.3 Training configuration (to be frozen; values are `PROPOSAL` unless labelled)
**Common to SAC and PPO (matched):**
- Environment, observation, action bounds, reward weights, termination rules: as §1.2 after the user's decisions.
- Training start sequence: the j-th episode of environment i uses start seed `T0 + 8j + i` (§3.3), identical for every
  run of both algorithms and every learner seed.
- 8 environments `[DECISION: after the throughput measurement]`; budget **2×10⁵ environment transitions per run**
  (`DECISION` D4) = 25,000 vector steps × 8.
- Learner seeds: 0, 1, 2 `[DECISION: 3 or 5 seeds — 3, 4 added if the compute cap allows; decided before the freeze, never after seeing results]`.
- Checkpoints at 25k, 50k, 100k and 200k transitions (`DECISION` D4). **The final checkpoint is the 200k one.**
- Curriculum: none; training draws from S directly `[DECISION: confirm; the Phase 3 plan task 4 lists a curriculum, the design has none]`.
- Torch threads: `torch.set_num_threads(1)` in the learner; `OMP_NUM_THREADS=1` and `MKL_NUM_THREADS=1` in every
  worker; recorded per run (dependency report pitfalls 4–5). `[DECISION: thread count k if the throughput measurement favours k > 1; fixed for every scored run]`.
- Device: CPU only; `torch.cuda.is_available()` recorded and must be False.

**SAC (B2):**
| Item | Value |
|---|---|
| Policy | `AsymmetricSACPolicy`, net [256, 256] for actor and critics, critic LayerNorm (`DECISION` D4), zero-initialised actor mean |
| Initial exploration | `actor_log_std_bias` `[DECISION: e.g. −1 to −2, from the 50k pilot]` (dependency report §3.4) |
| `learning_starts` | **0** with the prefill (dependency report pitfall 1) |
| Update-to-data ratio | `[DECISION: UTD; with 8 envs, gradient_steps = 8·UTD per vector step; literature proposes 4–10, the 50k pilot decides]` |
| Batch, buffer, γ, τ, learning rate, entropy | 256; ≥ 2.2×10⁵ (no eviction); γ 0.99 (env spec §2.3); τ 0.005; 3×10⁻⁴; automatic, target −6 — the SB3 2.9.2 defaults where they apply, to be confirmed from the pinned source and written into the frozen config |
| Prefill | the S1 buffer, loaded before `learn()`; `[DECISION: inside or outside the 2×10⁵ budget]` |

**PPO (B3):**
| Item | Value |
|---|---|
| Policy | `AsymmetricActorCriticPolicy`, pi [256, 256], vf [256, 256], zero-initialised `action_net` |
| Value LayerNorm | `[DECISION: vf_layer_norm on or off; not decided by P-146 (dependency report §3.4)]` |
| `log_std_init` | `[DECISION: e.g. −1 to −2, to match SAC's initial exploration]`; the environment clip count is logged |
| n_steps, batch, epochs, clip, GAE λ, learning rate | `[DECISION: from a PPO pilot, or SB3 defaults stated as such]` |
| Prefill | none (on-policy). `INFERENCE`: this is a disclosed asymmetry in favour of SAC if the prefill is outside SAC's budget |

### 2.4 Episode (env spec §2; `PROPOSAL`)
- Start: G2's `start_draw(seed)` (±1 mm, ±1°, solved) plus stress overrides from S drawn with `default_rng([3, seed, 0])`;
  override keys only those G2's `configure`/`run_trial` accept (offset, per-face misalignment, pad μ, grip, insertion).
- Commanded move: training — uniform over {U, U′, U2} from `[3, seed, 3]`; banks — every start crossed with all three
  moves (3 episodes per start condition).
- Moves per episode: `[DECISION: Q5 — 1 (65 decisions for U/U′, 85 for U2) or k]`.
- The G2 procedure runs unchanged around the window; the end-of-move checks and `_seq_reasons` classify the record.
- Pre-window failures (start contacts, pre-t0 limits, approach) are independent of the policy: in training the start is
  void and logged; in evaluation they are a failure for **every** arm (concordant). `[DECISION: Q6 changes this if a G3-specific success is adopted]`.

### 2.5 Evaluation rules (`PROPOSAL`)
- **Only the final (200k) checkpoint of each run is evaluated on the held-out and no-harm banks.** No checkpoint,
  run, learner seed, hyperparameter or arm is selected, dropped, re-trained or replaced after training starts. A run
  that diverged is evaluated as it is.
- Intermediate checkpoints (25k, 50k, 100k) are evaluated on the validation bank only, for learning curves; **no
  selection** is made on the validation bank (env spec §7; this differs from the literature update's §5.7 proposal of
  validation-based checkpoint selection, §10 item 5).
- The actor is fed the critic key filled with NaN. A non-finite action at evaluation is a **failure** of that arm's
  episode (reason `nonfinite_action`), not a void episode, and triggers the privilege-leak audit (§4.5 A1).
- Evaluation never stops early (`[DECISION: Q14]`): after a guard stop Δq7 is latched to 0 and the move runs to its end,
  so every episode has a full G2 record.
- One episode per spawned process (`max_tasks_per_child = 1`), as G2; the policy zip is loaded in the worker and its
  SHA-256 checked against the manifest before the first step.
- The B0 arm runs through G2's unmodified `TwoArm`; the B1, B2 and B3 arms through `G3TwoArm`.

### 2.6 Compute cap (`PROPOSAL`)
- `[DECISION: total CPU-hour and wall-time cap for S1–S3, set after the throughput measurement with 1, 4 and 8 environments (design step 4)]`.
- The cap is checked against the measured rate **before the freeze**; the frozen plan (seeds × budget × banks) must fit
  in it. If it does not, the user reduces the plan before the freeze (seeds 5 → 3, bank size, B3), never after.
- `INFERENCE` (env spec §2.4): at about 244 s per one-move episode under 8 workers, a 2×10⁵ run is about 2,800 episodes
  or 24 h; 3 SAC + 3 PPO runs + prefill take roughly 6–7 days, before evaluation.

## 3. Runs and evaluation banks
### 3.1 Scored training runs
| ID | Runs | Learner seeds | Start seeds | Scored |
|---|---|---|---|---|
| G3-T-SAC | SAC, 2×10⁵ transitions each | 0, 1, 2 `[DECISION: + 3, 4]` | the training sequence (§3.3) | the final checkpoints are evaluated; training logs are reported |
| G3-T-PPO | PPO, 2×10⁵ transitions each | 0, 1, 2 `[DECISION: + 3, 4]` | the same sequence | as above |
| G3-P | B0 prefill, about 20k transitions (about 280 episodes) | — | prefill block | artifact, hashed |

### 3.2 Evaluation episodes (S3)
| ID | Bank | Start conditions | Arms | Scored |
|---|---|---|---|---|
| **G3-H** | held-out stress bank, distribution **S** | `[DECISION: N_H conditions × 3 moves; S from D24 — candidates: (a) per-face misalignment at the edge (4.5–6°), (b) pad μ 0.40–0.48, (c) a mixture; offsets excluded unless Q6 adopts a G3-specific success]` | B0, B1, B2_i, B3_i | **primary** (H1, H3, H4) |
| **G3-N** | no-harm bank, G2's start distribution, no stress | `[DECISION: N_N conditions × 3 moves]` | B0, B2_i, B3_i (`[DECISION: B1 too?]`) | **co-primary** (H2) |
| G3-V | validation bank, distribution S | `[DECISION: N_V, e.g. 30 conditions × 3 moves]` | every checkpoint of every run | reported only (learning curves) |
| G3-X | out-of-distribution, beyond S (e.g. misalignment 6–7°, μ 0.35) | `[DECISION: include or not; size]` | B0, B2_i, B3_i | reported only |
| G3-7 | G2's negative scenes with the policy acting: 2 each of jam, two_layer, collision, open_midturn | 8 per arm | B2_i, B3_i | scored as G2 §4.3 (detection still works with the residual on) |
| G3-8 | throughput and compute: transitions, wall time, CPU-hours, steps/s, memory, per run and per evaluation | — | — | reported only |

- **Bank sizes** are fixed before the freeze from a power calculation on the discordance pilot (§7): target power
  `[DECISION: 0.8]` for a minimum improvement of `[DECISION: e.g. +15 percentage points]` at the B0 failure rate measured
  by pilot E-B0. `INFERENCE` (literature update §4.2): an unpaired 70 % vs 85 % comparison needs about 120 conditions
  per arm; the paired design needs fewer if discordance is low.
- **Cost (`INFERENCE`):** 100 held-out conditions × 3 moves × 8 arms (3 seeds each of B2 and B3) is 2,400 episodes,
  about 20 h on 8 workers at 244 s per episode.

### 3.3 Seed blocks (`PROPOSAL`; resolves a conflict between two drafts)
**Conflict (`FACT`):** the G3 env spec §7 reserves **29800–29999** for G3 development; the G4 handoff design
(`experiments/PHASE_4_G4_HANDOFF_DESIGN.md` "Seeds", table, D-9) reserves **29800–29899** for the first handoff pilot,
"never used elsewhere afterwards". D24's follow-up comment (`stress_map.py`, `FOLLOWUP_SEED0`) notes the reservation.

**Used ranges (`FACT` from the env spec's text search, extended):** 10000–21003 (G1 era); 29001–29779 inside the pilot
space (G2 pilots, D24 29700–29779, D24 follow-up 29454–29498); 30000–30999 (G2 scored). Derived streams +500000,
+700000, +800000. G3 streams use list entropy `[3, seed, k]` and cannot collide with integer seeds.

| Block | Seeds | Use | Guard |
|---|---|---|---|
| G4 handoff pilot | 29800–29899 | G4 only, as its design proposes | G3 code refuses it |
| **G3 unit tests** | **29900–29999** | the env-spec tests (§8 of the env spec), short scene checks | never in a reported comparison |
| **G3 development pilots** | **50000–50999** | E-B0 calibration, the residual-bound pilot (B1), reward-weight pilot, discordance pilot, throughput | never in a reported comparison |
| **G3 pilot training starts** | **200000–209999** | the 50k-step SAC pilot and any PPO pilot | training guard accepts it only with `--pilot` |
| Scored training starts | 100000–189999 | `T0 = 100000`; seed `100000 + 8j + i` | the trainer refuses a seed ≥ 190000 (`INFERENCE`: 3,000 episodes per run reach about 124000) |
| B0 prefill | 190000–190999 | S1, shared by every SAC run | prefill only |
| Validation | 40000–40999 | G3-V | evaluator `--bank V` only |
| **Held-out** | **41000–41999** | G3-H | untouched until S3 |
| **No-harm** | **42000–42999** | G3-N; G2's distribution on new seeds (G2's 30000–30999 not reused) | untouched until S3 |
| Negative scenes | 43000–43099 | G3-7 | evaluator only |
| Out-of-distribution | 43100–43999 | G3-X, if adopted | evaluator only |
| Reserve | 44000–49999 | unassigned | — |

- The training environment refuses every seed in 40000–49999 and 29900–29999 outside test mode; the evaluator refuses
  every seed outside 40000–43999. (The env spec's evaluator guard, 41000–42999, would refuse validation seeds; §10 item 6.)
- `[DECISION: approve these blocks (Q11); any G3 code already using 29800–29899 moves to 29900–29999]`.
- **Seed search** before the freeze (as P-141): no tracked record, result or log uses a seed in 40000–43999,
  100000–190999 or 200000–209999 except pilots in their own blocks; repeated and recorded at the freeze.

## 4. Hypotheses, endpoints, criteria and verdict (stated before any scored data)
### 4.1 Episode success (unchanged G2)
An episode succeeds iff its record has G2's `pass = True` (`_seq_reasons(rec, n_moves)`): integrity, the magnets at every
step with steps = sim_steps = round(t/dt), magnet validity, solved at t0, the pre-t0 limits, start and approach
contacts, every per-move check (oracle, turn error ≤ 2°, drift ≤ 1°, penetration ≤ 0.5 mm, contacts, drive, roll-back,
core rotation ≤ 2°, causality, no guard stop, core slip ≤ 1 mm), the final oracle state, and the trial-level checks
(total slip ≤ 2 mm, rotation ≤ 2°, end misalignment ≤ 4°) (`FACT`, G2 §4.1; env spec §6).
- `[DECISION: Q6 — if S keeps the t0 offset ≤ 3 mm, success is exactly G2's; otherwise a named "G3 turn success" without the pre-t0 limits, reported beside G2 success]`.
- The verdict recomputes `pass` independently from every stored record (G2's frozen `analyze.recompute_seq`, an
  independent copy of the limits) plus the G3 failure reasons (`nonfinite_action`).

### 4.2 Hypotheses (`PROPOSAL`)
- **H1 (primary):** on the held-out stress bank G3-H, B2 (SAC residual) has a higher success rate than B0.
- **H2 (co-primary, no harm):** on the no-harm bank G3-N, B2 fails no episode that B0 passes.
- **H3 (secondary):** on G3-H, B2 has a higher success rate than B1 (learning beats a random residual of the same
  bounds).
- **H4 (secondary, PPO):** on G3-H, B3 vs B0 by the H1 rule; B2 vs B3 paired by learner-seed index. `INFERENCE`
  (literature update §5.3): PPO is expected to underperform at 2×10⁵ transitions; this is reported as found.
- **Negative control:** B1 vs B0 on G3-H. B1 is not expected to improve on B0 (the bound pilot chooses bounds at which
  B1 does not degrade B0 on the development distribution). If B1 improves significantly, H1 is reported together with
  H3 and is not attributed to learning alone.

### 4.3 Endpoints
**Primary:** per-episode success (§4.1) on G3-H, paired by episode (start seed × move) across arms.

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
- validation-bank learning curves at 25k/50k/100k/200k.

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
- **Per run:** `config.json`; checkpoints `ckpt_{25k,50k,100k,200k}.zip`; resume state (replay buffer, optimiser, RNG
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

### 6.5 Frozen paths (`PROPOSAL`)
- this file; the G3 runner, trainer, evaluator, analyser and self-check; the G3 environment, `G3TwoArm`, the
  observation and reward modules, the asymmetric policies (from `experiments/G3_env/deps_probe/asym_ac.py`, moved into
  frozen G3 code); `tests/test_g3_*.py`;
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
| Q-1 | The user's decisions on env-spec Q1–Q14 and every `[DECISION]` here (§9) | open |
| Q-2 | D24 follow-up results committed; the user chooses S (training and held-out) | follow-up running |
| Q-3 | Dependency pins added to `pyproject.toml`/`uv.lock` (`rl` group), DECISION_LOG entry | proposed (dependency report) |
| Q-4 | Environment implemented in new files; ~35 env-spec tests pass with `G2_REQUIRE_SCENE=1`, 0 skipped; G2's 63 tests still pass | not started |
| Q-5 | Throughput: 1, 4 and 8 environments (and the learner), quiet machine; then the compute cap (§2.6) | not started |
| Q-6 | **E-B0:** B0 on S in the frozen episode format, development pilots block, enough episodes to estimate its failure rate (target 10–50 %, design D1) | not started |
| Q-7 | Residual-bound pilot (B1): the largest bound at which B1 does not degrade B0 (design D2); bounds confirmed or reduced | not started |
| Q-8 | Reward-weight pilot (B0/B1 returns; Q8) | not started |
| Q-9 | 50k-step SAC pilot, one seed, pilot training block: the critic learns; UTD and `actor_log_std_bias` chosen; `[DECISION: a PPO pilot for its hyperparameters]` | not started |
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
5. **Stress distribution:** chosen from D24's B0 failure edges on small pilot samples; the result holds for S, G2's
   distribution (no-harm) and, if adopted, G3-X only.
6. **Few training seeds** (3, or 5): the per-seed rule is conservative; aggregate intervals over seeds are not
   trustworthy at this count (literature U31).
7. **Budget:** 2×10⁵ transitions per run is small for PPO (literature §1.4); a B3 deficit at this budget does not show
   PPO cannot learn the task.
8. **Matched budget, not matched information:** SAC receives the B0 prefill `[DECISION: inside or outside its budget]`;
   PPO cannot use it.
9. **Sensor model:** no latency, bias drift or bandwidth limit; no policy computation delay; F/T force noise assumed;
   G2's guard noise is one stream restarted every episode, so false-stop risk is correlated across episodes.
10. **Determinism:** bit-reproducibility holds for the pinned versions, the fixed thread count and the CPU used; SB3
    does not guarantee it across PyTorch releases or platforms (dependency report pitfall 4).
11. **Success is G2's classification:** an episode that achieves the turn but fails a G2 tolerance (e.g. causality by
    1–2 ms) is a failure. `[DECISION: Q6]` determines whether the pre-t0 limits count.
12. **Fixed schedule:** timing and grip force are not learned (D2); "faster" or "gentler" grip is out of scope.

## 9. Open decisions (index of `[DECISION]` placeholders)
**Environment contract (env spec §9):**
- Q1 window (P3–P6) · Q2 effective J7 bound vs the stall rule · Q3 axis bound box/disk · Q4 hold vs interpolation ·
  **Q5 moves per episode** · **Q6 G3 success with offsets** · Q7 F/T force noise and gravity compensation · Q8 reward
  weights and energy · Q9 arm A in the actor · Q10 checks on in training (proposed yes) · Q11 seed blocks (§3.3) ·
  Q12 run-time substitution · Q13 B1 form · Q14 termination asymmetry.

**This pre-registration:**
- runner location and command names; approval of the pins;
- the stress distribution S and the out-of-distribution set (from D24 and its follow-up);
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
1. **Seed blocks:** env spec §7 reserves 29800–29999 for G3 development; the G4 handoff design reserves 29800–29899.
   Proposed fix in §3.3 (G3 unit tests 29900–29999; G3 pilots 50000–50999 and 200000–209999). The committed residual
   hook (`0bde075`, `experiments/G3_env/residual/`, `tests/test_g3_residual.py`) already runs on seed 29800 and its
   runner accepts 29800–29999; under the fix it moves to 29900–29999.
2. **Budget:** design D4 and the literature update estimate about 8 h per 2×10⁵-step seed; env spec §2.4 estimates about
   24 h (one move per episode, 69 % of the physics outside the window). Only the throughput measurement settles it.
3. **Env spec §0 is stale on D24:** it says no D24 result is committed; the results are committed at `42cfd00`.
4. **Design D3 text vs decision D3:** the design's proposal text (kept "as written") evaluates one policy with and one
   without the privileged angle; decision D3 makes the evaluated actor non-privileged, with the angle in the critic only.
   This pre-registration follows the decision; no privileged-actor arm is evaluated.
5. **Checkpoint selection:** the literature update §5.7 proposes a validation range "for checkpoint selection"; the env
   spec §7 forbids selection and evaluates the final checkpoint. This pre-registration follows the env spec.
6. **Evaluator seed guard:** env spec §7 lets the evaluator accept only 41000–42999, but the validation bank
   40000–40999 must also be evaluated (learning curves). §3.3 widens the guard by bank.
7. **Non-finite actions:** env spec §3.2 voids the episode on a NaN or infinite action. At evaluation this would let a
   diverged policy escape scoring; §2.5 counts it as a failure (training keeps the void rule).
8. **D24 format vs G3 format:** D24's failure rates come from 3-move sequences with the failures in the second and third
   moves; G3 episodes are one move (unless Q5 changes it). B0's rate must be re-measured in the G3 format (Q-6).
9. **Offsets and Q6:** D24 shows offsets fail only G2's start rule, so they give a residual no room; Q6 matters only if
   the user still wants offsets in S.
10. **PPO status:** VALIDATION_PLAN G3 and RS §7 call PPO optional ("if resource budget permits"); P-146 D5 includes it.
    The decision governs; if the compute cap cannot fit it, the user drops it before the freeze.
11. **Curriculum:** the Phase 3 plan (task 4) and RS §5 describe a curriculum; the design and env spec train directly
    on S. A decision is needed.
12. **RS §3 vs the env spec:** RS §3 lists a "current face angle estimate" in the observation and terminations on slip
    and excess force; the env spec keeps the angle critic-only (D3) and does not terminate on mid-move slip (G2 judges it
    at the move's end). RS §3's task is a 90° turn; G3 includes U2 (180°).
13. **Prefill nesting:** env spec §7 places the prefill block 190000–190999 inside the training block 100000–199999.
    Harmless at about 3,000 episodes per run, but §3.3 adds a guard so the training sequence cannot reach it.
