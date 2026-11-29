# Phase 3 (G3) Pre-registration: residual RL on G2's classical controller (B0 / B1 / B2 SAC / B3 PPO)

**Status: DRAFT SKELETON (update 3), NOT IN FORCE — pending pilot 2 (P-154, P-155) and the user's decisions.**
- Drafted 2026-11-28 from `experiments/PHASE_3_G3_DESIGN.md` (P-146), `experiments/PHASE_3_G3_ENV_SPEC.md` (DRAFT),
  `docs/research/G3_DEPENDENCIES_2026-11-28.md`, `experiments/D24_b0_stress_map/README.md`,
  `docs/research/G3_RL_LITERATURE_UPDATE_2026-11-28.md`, `docs/RL_EXPERIMENT_SPEC.md`, `docs/VALIDATION_PLAN.md` G3
  and the structure of `experiments/PHASE_2_G2_PREREGISTRATION.md` (revision 7, in force).
- **Skeleton update 1 (2026-11-28, still DRAFT, NOT IN FORCE):** placeholders the user has since decided are filled in
  with their P-number (`docs/DECISION_LOG.md` P-148 to P-151); §0, §1, §2, §3.3 and the budget follow the env spec
  revision 2 and the code that now exists (unscored building blocks, not a G3 runner): `experiments/G3_env/residual/
  residual_arm.py`, `experiments/G3_env/env/g3_env.py` (cited as `f0c6c0c` in update 1; committed at `b57fc4d`, P-152), `experiments/G3_env/b0_rate/` (`62e38c0`,
  `9d8104b`), `experiments/G3_env/train/train_sac.py` and `eval_policy.py` (`6b0cdb3`), `tests/test_g3_residual.py`,
  `tests/test_g3_env.py`. Where the code differs from this skeleton, the text says so ("**code:**"). A code behaviour
  is not adopted for the scored runs by being described here.
- **Documents only.** No G3 runner (`experiments/E9_scored_g3/`), scored training run, evaluation bank, verdict code or
  scored result exists. The SAC pilot trainer and `train.py` (SAC and PPO) exist; PPO has never run on the G3
  environment; the SAC pilot has not produced a committed result. *(Update 3: pilot 1's records are committed at
  `dec2685`, UNSCORED; §0.1.)* No simulation was run to write this document. Nothing here changes a frozen G2 file, the master
  specification, the RL experiment specification or a decision.
- **Skeleton update 2 (2026-11-29, still DRAFT, NOT IN FORCE; documents only, no simulation run, no code or decision
  edited):** every placeholder that does not depend on the running SAC pilot was filled with a labelled `PROPOSAL`
  (or with the `DECISION` that already fixes it). The rest stay open in two marked forms:
  - `[OPEN — pilot: …]`: decided by the user from the SAC pilot's results (P-151), with the evidence named;
  - `[OPEN — discrepancy Dn]`: the code and a document or decision disagree; both versions and a recommendation are in
    §11. Nothing is picked silently.
  Update 2 also records what changed in the repository after update 1 (`FACT`): P-152 (the G3 environment was **not** in
  `f0c6c0c`; it is tracked from `b57fc4d`, the child-process version with prefetch; P-150's 20 slow tests ran on an
  earlier worker-thread version that is in no commit; the committed version passed the 7 slow environment tests); the
  pilot discount default changed to γ = 0.995 (`c819ba6`, no decision ID); `experiments/G3_env/train/train.py` (SAC and
  PPO, pause/resume; `2f235cd`); the start screener `experiments/G3_env/screen/` (`c819ba6`, `6bb70a0`; no block screened
  yet). `g3_env.py` line numbers below refer to the committed file at `b57fc4d`.
- **Skeleton update 3 (2026-11-29, still DRAFT, NOT IN FORCE; documents only, no simulation run, no code, decision,
  specification or worktree file edited):** brings the draft past the first SAC pilot. It records (`FACT`, cited):
  - pilot 1's results (P-151's 50k-step SAC pilot, UNSCORED; `dec2685`), disclosed in §0.1 with numbers taken only from
    `experiments/G3_env/train/pilot1/analysis_sac50k/summary.md` and `analysis_sac30k/summary.md`;
  - DECISION_LOG P-152 (commit correction, already cited in update 2), **P-153** (D25 magnet callback is G3's default;
    merged `ddfb228`), **P-154** (diagnose, then pilot 2, with a default package), **P-155** (pilot-2 go / one-more-try /
    stop rule), and the U2 layer-angle wrap fix that is **pending as P-156** (found in
    `experiments/G3_env/diagnostics/X1_X4_REPORT.md` §1, `4fca840`; no DECISION_LOG entry yet);
  - the options of `docs/research/G3_PILOT_DECISION_MATRIX_2026-11-29.md` and the P-154 package as the **candidate
    training configuration** (new §2.3a); every value that depends on pilot 2 stays `[OPEN — pilot 2: …]` with owner
    and deciding evidence;
  - the pilot-2 code being built on branch `g3-pilot2` (worktree `C:\dev\Rubiknetic-wt-pilot2`, read only; its change
    list `experiments/G3_env/PILOT2_CHANGES.md` and all code changes are **uncommitted** at the time of this update,
    branch head `4fca840`);
  - diagnostics X2 and X3 (P-154 step 1) are **running; no X2/X3 record exists** and none of their numbers is used here;
  - an update-3 status for every discrepancy D1–D16 and new rows D17–D21 (§11), new contradictions (§12 items 10–17),
    and §4.4's distinction between P-155's pilot gate and the scored test.
  The pilot placeholders of update 2 that waited on "the SAC pilot" now wait on **pilot 2** (P-154 deferred the
  budget, P-151, until a pilot matches or beats B0). Marked `[OPEN — pilot 2: …]`; update 2's `[OPEN — pilot: …]`
  markers that remain are read the same way.
- A filled `PROPOSAL` is still only a proposal: the user approves or changes it before the freeze. §9 lists every
  placeholder with its state. Every number without a `FACT`, `DECISION` or `INFERENCE` label is a `PROPOSAL`.
- **Labels:** `FACT` (a committed record, code or decision, cited), `INFERENCE` (reasoning from facts), `ASSUMPTION`,
  `PROPOSAL` (for the user), `DECISION` (the user's, cited by P-number).
- **Before it is in force** (as G2, P-121): the pre-freeze evidence of §7; review rounds until "ACCEPTABLE AS IS" (one
  reviewer per round); then the user's approval recorded in `docs/DECISION_LOG.md`.
- **One freeze covers training and evaluation.** The training code, the evaluation code, the verdict code, the
  hyperparameters, the reward, the seed blocks, the banks and the decision rules are all frozen **before the first
  scored training step**. Nothing is tuned between training and evaluation.
- **Freeze procedure (`PROPOSAL`, as G2):** the freeze commit changes exactly three things:
  - `FROZEN = True` in the G3 runner, **`PROPOSAL`: `experiments/E9_scored_g3/run.py`** (the G2 pattern:
    `experiments/E8_scored_g2/run.py`, `FROZEN` at its line 49);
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
   - the G3 environment (first written in the `f0c6c0c` work, but **committed only at `b57fc4d`**, P-152) and its first
     episode (seed 29900, zero residual, G2 pass, return 6.86; `experiments/G3_env/env/README.md`);
   - **P-150, B0 in the P-148 format** (unscored, pilot seeds 50000–50039, `62e38c0` / `9d8104b`): 33 scored episodes,
     24 pass, 9 fail (27 %); 7/40 starts void; throughput 0.67 / 1.56 / 2.65 decisions/s at 1 / 4 / 8 environments;
   - the SAC pilot trainer, smoke-tested (`6b0cdb3`); its discount default changed to 0.995 (`c819ba6`);
   - `train.py` (SAC and PPO with pause/resume, toy-environment tests only; `2f235cd`) and the start screener, verified
     on 3 seeds (29900, 29901, 50004) (`experiments/G3_env/screen/README.md` "Verification");
   - **Pilot 1, the 50k-step SAC pilot of P-151 (UNSCORED; records `dec2685`, `experiments/G3_env/train/pilot1/`).**
     Every number below is copied from `analysis_sac50k/summary.md` or `analysis_sac30k/summary.md` (both generated
     2026-11-29 by `experiments/G3_env/pilot_analysis/analyze_pilot.py`, introduced in `a0ed52d`); nothing is
     recomputed here.
     - Configuration (`FACT`, summary "Inputs"): 50,000 learning steps, pre-fill 10,000, 8 environments, learner seed 0,
       start block `pilot_train` (200000–209999), γ 0.995, log-std −1.0; checkpoints at 10k, 20k, 30k, 40k and 50k
       steps plus `final_model.zip` (SHA-256s in `pilot1/model_sha256.txt`). UTD 1 (`gradient_steps = n_envs`) is the
       trainer's fixed setting, not a summary number. Trainer: `train_sac.py` (`INFERENCE` from the run's
       `config.json` key layout, the checkpoint names `sac_N_steps.zip` and the `train_log.txt` line format, all
       written by `train_sac.py`, not `train.py`); the commit of the trainer the run used is not recorded in
       `config.json`. The run used G2's magnet callback throughout (P-153) and the pre-P-156 layer angle (below).
     - Training episodes (`FACT`): pre-fill (B0, zero residual) G2 pass 32/41 = 78.0 % [63.3, 88.0]; train phase
       (stochastic SAC) 75/236 = 31.8 % [26.2, 38.0]; by quarter of the budget 16/55 = 29.1 %, 13/60 = 21.7 %,
       21/62 = 33.9 %, 25/59 = 42.4 %; mean return 4.26 (pre-fill) vs −2.3 (train); 1 early terminal (guard) in 236;
       33 void starts from seed gaps. Crude pass-rate slope over all train episodes +4.0 percentage points per 10k steps
       [−0.2, +8.2] (`INFERENCE` in the summary; the interval includes 0).
     - SAC statistics (`FACT`, SB3 log): entropy coefficient 0.596 → 0.00175; critic loss 1 → 0.598 (range 0.238–6.06);
       actor loss −29.9 → −22.5.
     - Throughput (`FACT`): 2.21 transitions/s in the train phase at 8 environments (least-squares slope, includes
       learner time and void starts); pre-fill 1.49 decisions/s (a lower bound); last logged episode at 2.91×10⁴ s.
     - Deterministic evaluation on the pilot seeds 50000–50039, paired with B0's P-150 records (`FACT`; 33 pairs,
       7 void starts excluded in both arms):
       | Policy | Pass | Both pass | b (B0 fail, policy pass) | c (B0 pass, policy fail) | Both fail | Exact McNemar p | Return, policy − B0 (mean) |
       |---|---|---|---|---|---|---|---|
       | 50k (final) | 7/33 = 21.2 % [10.7, 37.8] | 7 | 0 | 17 | 9 | 1.526×10⁻⁵ | −6.56 (policy higher on 0 pairs) |
       | 30k checkpoint | 12/33 = 36.4 % [22.2, 53.4] | 12 | 0 | 12 | 9 | 4.883×10⁻⁴ | −5.29 (policy higher on 0 pairs) |
       | B0 (P-150) | 24/33 = 72.7 % [55.8, 84.9] | | | | | | |
       New failure modes appear in the policies (layer roll-back, final state not matching the oracle, cubie misaligned
       by 13.12–44.06° at the end, and guard stops in the 50k policy; summary "Discordant seeds").
     - `INFERENCE`: pilot 1 does not give the evidence P-151 asked for: both deterministic policies are worse than B0
       on the same seeds (b = 0 for both), and the 50k policy passes fewer pilot seeds than the 30k checkpoint (7 vs 12;
       the Wilson intervals overlap, so this is a point-estimate reading). The user therefore deferred the budget
       choice (`DECISION` P-154). Evaluating the 30k checkpoint on the pilot seeds is a diagnostic, not a selection; no
       checkpoint of pilot 1 is carried forward.
   - **Diagnostics after pilot 1 (P-154 step 1, UNSCORED, evaluation only):**
     - X1 and X4 from pilot-1 and B0 records, no simulation (`FACT`, `4fca840`,
       `experiments/G3_env/diagnostics/X1_X4_REPORT.md`): the new failures concentrate on U2 moves (first failing move
       U2 in 16 of 17 broken B0-pass seeds for 50k, 12 of 12 for 30k; report §2.3); 0 B0 failures fixed by either
       policy; the outcome is often already decided at move 1 while the critic still sees a live-looking state
       (report §3). **Outside the planned scope**, the report found that the G3 layer angle used by the reward and the
       critic **wraps on U2** (a per-cubie `atan2` angle averaged without unwrapping; 45° jumps of the mean at −180°),
       so pilot 1's reward favoured a U2 that ends short of −180° over a clean U2 finish in most starts (`INFERENCE`,
       report §1). G2's own checks wrap the per-cubie error before averaging and are not affected: **every G2 verdict
       (P-150, pilot 1) stands** (report §1). The fix (circular mean of the cubie angles) is **pending as P-156**.
     - X2 (B0 + fixed Gaussian residual noise, σ ∈ {0.37, 0.135, 0.05}) and X3 (the 50k policy with the residual
       forced to 0 from the open command and from mid-P6) are **running; no record is committed and no X2/X3 number
       is used in this document** (plumbing: `c9e14a0`, `eval_policy.py --gauss`, `--tail`). See §12 item 10.
   - **Decisions after pilot 1:** P-153 (D25 magnet callback as G3's default, merged `ddfb228`); P-154 (diagnose,
     then pilot 2 with a default package; the budget waits until a pilot matches or beats B0); P-155 (pilot-2 go /
     one-more-try / stop rule, fixed before pilot 2's launch). Pilot 2 has **not** started (`FACT` as of this update:
     no pilot-2 record in the repository; its code is uncommitted on `g3-pilot2`).
   - `[OPEN — pilot 2: disclose pilot 2 here when it has finished, with the same fields as pilot 1 plus the exact
     package settings shown to the user before launch (P-154), the P-155 verdict (b, c, passes on the 33 pilot seeds)
     and, if P-155 gives "one more try", the single change and its re-run. Owner: the main session records, the user
     reviews. Evidence: pilot 2's committed config, episodes log, SB3 log, evaluation records and analysis]`.
   Only the evaluation banks (§3, seeds 40000–42999 and the negative-scene block) and the scored training start
   sequence are independent of the design. **The per-seed training budget, the exploration settings, the release tail
   and the learner seed count will be chosen after pilot 2's results are seen** (P-151, P-154, P-155); this is a
   disclosed design-after-data step. The pilot seeds 50000–50039 have now been used by P-150, pilot 1's evaluation,
   X1–X4 and (planned) pilot 2's P-155 judgement: they are development data, and no number measured on them is a G3
   result (§4.4 "Pilot gate vs scored test").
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
   *Update 3:* pilot 1 measured **2.21 transitions/s** in training at 8 environments, learner and void starts
   included (`FACT`, pilot-1 summary), so 2×10⁵ learning steps take about 25 h per seed (`INFERENCE`, arithmetic; the
   decision matrix §1 states the same). The budget choice is deferred until a pilot matches or beats B0 (`DECISION`
   P-154) and is made only on a P-155 "go" (`DECISION` P-155). Pilot-2 options that end failing training episodes
   early or enlarge the critic change the throughput; the cap is computed from pilot 2's measured rate (§2.6).
7. **`ASSUMPTION`s carried from G2** (G2 pre-registration §0.6) apply unchanged: M7's clearance, rounded edge,
   uncalibrated turning torque, core mass and inertia, the L0 magnet force law, pad μ and compliance, the F/T sensor
   model, the Menagerie joint parameters, the soft-constraint linkage, collision-geometry-only cube contact. Added by
   G3: the observation F/T force noise σ_F, **`PROPOSAL` (Q7): 0.1 N, Gaussian, its own stream `[3, seed, 1]`; τ noise
   as G2's 0.01 N·m; tare only (P2 mean), no gravity compensation of the gripper payload** — exactly what the code does
   (`residual_arm.py:68`; env spec §4.1, Q7). It is an `ASSUMPTION` (no sensor datasheet); no sensor or policy latency.
   - **Magnet code (`DECISION` P-148 (4)):** G3 adopts D25's bit-identical NumPy magnet callback with its equivalence
     tests; G1/G2 frozen runs are untouched. ~~Decided, not yet implemented~~ *Update 3:* **implemented and approved
     as G3's default (`DECISION` P-153)**: `experiments/G3_env/residual/g3_magnets.py` (a cut-down copy of D25's tuned
     `FastApply`, same force law and magnet pairs), installed by `G3TwoArm` behind G2's P-130 magnet counter, flag
     `FAST_MAGNETS = True` (`residual_arm.py:78`), equivalence tests `tests/test_g3_magnets.py`; merged into main at
     `ddfb228` after pilot 1, which ran G2's callback throughout. P-153's evidence: force values bit-equal on 4,163,346
     values and 600 random poses; zero-residual episodes on dev seeds 29900–29902 bit-identical to the old callback;
     about 1.1× per step. Bit-identity is claimed for this machine and these library versions only (P-153). D7 is
     resolved (§11).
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
| Starts (S) | G2's start draw with every face's misalignment U(−m, m), m ~ U(3°, 6°) per episode; everything else as G2. **code:** `g3_env.py:61` (`MIS_RANGE`), `:226-232` (`episode_spec`), streams `default_rng([5, seed])` (misalignment) and `default_rng([6, seed])` (moves) | `DECISION` P-148 (1); env spec §2.1; streams: `[OPEN — discrepancy D10]` |
| Start screening | a start that fails G2's start rules before arm B acts is void and redrawn (training) or excluded (banks). **code:** screens every G2 start rule (start-sequence judged contacts incl. cubie penetration > 0.5 mm, stand-drop shift > 1 mm, t0 offset > 3 mm; `g3_env.py:82-83`, `:324-329`), wider than P-148's wording ("cubie-penetration rule"); the offline screener applies the same rule (`experiments/G3_env/screen/README.md`) | `DECISION` P-148 (1); `[OPEN — discrepancy D1: cubie penetration only (P-148's wording) or every G2 start rule (the code); recommendation in §11]`; env spec §2.1 |
| Episode | **3 U-family moves**, each uniform over {U, U′, U2} from the seed; about 215 decisions | `DECISION` P-148 (2); env spec §2.3 |
| Residual | 6-D, `a ∈ [−1, 1]⁶`: Δp ±3 mm per axis in the nominal task frame T; axis tilt ±2° per component about e1, e2 (**`PROPOSAL` (Q3): per-component box**, combined tilt up to 2.83°, for consistency with the per-axis position box; **code:** box, `residual_arm.py:63`); J7 roll target **±1.5°** signed by the commanded roll direction | `DECISION` P-146 D2, P-148 (3); env spec §3.1 |
| J7 bound and stall rule | G2's stall rule (2° lag on the nominal command, 20 ms) is kept. At ±1.5° a constant full-bound J7 residual does not trip it; at the original ±3° it tripped about 20 ms into the roll | `DECISION` P-148 (3) (resolves Q2); `FACT` `tests/test_g3_residual.py`, `experiments/G3_env/residual/README.md` |
| Injection | `G3TwoArm(TwoArm)` overrides `impedance()`, `j7_control()`, `set_roll()` (and wraps `ramp_grip()`, `move()`); every G2 procedure variable stays nominal; bound into `two_arm.TwoArm` at run time so G2's own `run_seq` and classification run. **code:** implemented (`residual_arm.py:450-476`) | **`PROPOSAL` (Q12): run-time substitution as implemented** (no frozen file edited; the alternative, a copy of `TA.run`, would duplicate G2's checks); env spec §3.3, §3.7 |
| Rate and window | 20 Hz (100 physics steps), **zero-order hold** (`DECISION` P-146 D2: "action held between updates", `PHASE_3_G3_DESIGN.md` D2, approved; Q4's linear interpolation is not adopted; **code:** hold); acts in P3–P6 (close to open command), held in P7, cosine-ramped to 0 in P8, 0 elsewhere, in each of the 3 moves. *Update 3:* P-154 amends the window to a **release-safe tail** (P7–P8 at zero residual); the code offers `tail="spec"` (P-146 D2, pilot 1), `"zero"` (0 from the open command) and `"p6ramp"` (cosine to 0 over the P6 hold, 0 from the open command) (`residual_arm.py:88`, `:296-301`, `c9e14a0`; training option `--tail` on `g3-pilot2`) | `DECISION` D2 as amended by P-154 (option A); update 2's Q1 `PROPOSAL` (`spec`) is withdrawn; **which release-safe tail: `[OPEN — pilot 2 / D17: "zero" or "p6ramp". Owner: user, when the pilot-2 settings are shown before launch (P-154). Evidence: X3 (running) and, for the frozen value, pilot 2's P-155 verdict with that tail]`**; env spec §2.2, §3.5 |
| Actor observation | 57-D, non-privileged only (robot joints, commanded torques, pose errors vs nominal, F/T mean and peak with its own noise stream, aperture, arm A joint errors (**`PROPOSAL` (Q9): included**, real-robot signals that carry the cube's load; **code:** included), move, phase, fractions, previous action, reset to 0 at each move); fixed normalisation | env spec §4.1 |
| Critic-only observation | **22-D** privileged: layer angle (unwrapped) and remaining turn, drift, core slip and rotation vectors, fingertip normal force and layer torque, cubie and pad penetration, 6 contact flags, t0 offset (scalar), the episode's misalignment bound, magnet tilt. Revision 1's 29-D design also had the layer rate, the t0 offset vector and four other stress parameters. *Update 3:* P-154 adds **critic context** (option D1, critic only): on `g3-pilot2`, 9 fields appended (31-D): move index one-hot (3), decisions-left fraction (1), trial core slip ÷ 2 mm and core rotation ÷ 2° since t0 (2), largest cubie misalignment ÷ 4° (1), earlier-move G2 results (2) (`PILOT2_CHANGES.md` item 3; option `critic_context`, default off). The layer angle (and with it `phi_frac`, `remaining_frac`) becomes the circular mean of the cubie angles (P-156 pending, D18) | `DECISION` D3 (unchanged by P-154); **code:** `g3_env.py:64-67` (main, 22-D); env spec §4.2; size of the frozen critic: `[OPEN — D13 (update 3): the critic pilot 2 trains with]` |
| Reward | potential-based progress, slip, rotation and drift **per move** (the move-end state after the roll-back is credited at the next decision); F/T peak, action-size and smoothness penalties; terminal ±5 from G2's classification of the 3-move trial only. *Update 3:* (i) the U2 progress potential used by pilot 1 is wrong because the layer angle wraps (`FACT`, X1_X4_REPORT §1); the fix, a circular mean, is always on in the `g3-pilot2` code and changes the reward of U2 moves (P-156 pending, D18); (ii) P-154 adds a **per-move G2 verdict** in training (option D2): a move that fails G2's per-move checks ends the training episode at once with −5 (`PILOT2_CHANGES.md` item 2; option `per_move_verdict`, default off; definition D19) | **`PROPOSAL` (Q8), revised in update 3: freeze the weights exactly as pilot 2 uses them** (`g3_env.py:60` `WEIGHTS`: progress 1, slip, rotation, drift 0.5, F/T 0.05, action and smoothness 0.01, terminal ±5; P-154 changes the terminal structure, not the weights), with the P-156 layer angle. Reason, updated: the budget evidence now comes from pilot 2 (P-154, P-155); the reward must be the one pilot 2 trains with, so that its learning curve and its P-155 verdict refer to the scored task. Update 2's reason (pilot 1's curve) no longer applies: pilot 1 trained on the wrapped U2 reward. The Q-8 reward check stays a **check**. Minor implementation details: `[OPEN — discrepancy D12]`; env spec §5.1 (amended by P-154 and P-156; the env spec itself is not yet revised) |
| Termination | training: early on certain G2 failure (T3–T7), void on harness faults (T8); evaluation: never early. **`PROPOSAL` (Q14): this asymmetry, as implemented** (training saves simulation on certain failures; evaluation keeps a full G2 record for every scored start). **code:** T1/T2 end through G2's failing record, not early; T9 watchdog not implemented. *Update 3:* with P-154's per-move verdict, training also ends at the end of the first move whose G2 per-move checks fail; evaluation still never ends early and records the per-move flags only. A mismatch between the hook's per-move flags and G2's record is a harness error (training: void; evaluation: kept and flagged) (`PILOT2_CHANGES.md` items 1b, 2; D20) | env spec §5.3 (amended by P-154); T1/T2: `[OPEN — discrepancy D5]`; T9: `[OPEN — discrepancy D6]`; per-move verdict adopted for the scored runs: `[OPEN — pilot 2: frozen only if pilot 2 uses it; owner user]` |
| Success | G2's `pass` for the episode's 3-move record, unchanged (`_seq_reasons(rec, 3)`) | Q6 resolved in effect by P-148 (1): S has no deliberate offsets, so exact G2 success (`INFERENCE`; env spec §6) |
| Software | stable-baselines3 2.9.2, gymnasium 1.4.0, torch 2.15.0+cpu (CPU index), in the `rl` dependency group; Python 3.12.3, MuJoCo 4.0.1, NumPy 2.5.4, SciPy 1.18.1 unchanged | `DECISION` P-149 (pinned and installed; a default `uv sync` does not install the group) |
| Asymmetric actor-critic | `AsymmetricSACPolicy` (critic LayerNorm, zero-initialised actor mean), `AsymmetricActorCriticPolicy` for PPO (zero-initialised `action_net`); **code:** `experiments/G3_env/deps_probe/asym_ac.py`, used by `train_sac.py` and `train.py` (both algorithms) | `DECISION` D3/D4; dependency report §3.2 |
| Processes | **code:** each episode runs G2's trial in its **own child process** (plain subprocess, local socket to the Gymnasium environment); in train mode the next episode's child is prefetched in the background so `SubprocVecEnv` resets do not stall; the `SubprocVecEnv` workers (`spawn`) hold only the environment objects; P-130's per-step magnet counter kept (G2's own trial code) | env spec C4, §3.7 (revision 2) |

## 2. Procedure
### 2.1 Stages (`PROPOSAL`)
1. **S0, pre-freeze evidence** (§7). Unscored; development and pilot seeds only.
2. **Freeze** (status block).
3. **S1, B0 replay prefill:** about 20k B0 transitions (residual 0) on prefill seeds, generated **once** and shared by
   every SAC run (`DECISION` P-146 D4 fixes "about 20k B0 transitions pre-filled"; "once" and "shared" are the
   skeleton's `PROPOSAL`). **Budget accounting, `PROPOSAL`:** the prefill is **outside** SAC's learning budget (as both
   trainers do: `train_sac.py:110`, `:121`; `train.py`), and PPO's environment-transition budget is SAC's learning
   budget **plus** the prefill size, rounded up to whole rollouts (`train.py --ppo-match total`, the default), so both
   algorithms consume the same number of simulated transitions per run. **code:** both trainers pre-fill 10k
   transitions by default, per run, from the first seeds of the run's own training sequence (`train_sac.py:102-111`;
   `train.py` `prefill_steps`); neither generates a shared prefill once. `[OPEN — discrepancy D3: prefill size (P-146 D4:
   about 20k; both trainers' default 10k) and whether it is generated once and shared from its own block]`.
4. **S2, scored training:** every run of §3.1, to its full budget, with checkpoints.
5. **S3, scored evaluation:** every arm of §3.2 on every bank, from the final checkpoints only.
6. **S4, verdict:** `analyze` (independent recomputation, statistics, audits), read-only, re-runnable.

S1–S4 use only frozen code and frozen configuration. The held-out and no-harm banks are first touched in S3.

### 2.2 Arms
| Arm | Policy | Randomness at evaluation | Source |
|---|---|---|---|
| **B0** | G2's controller, residual ≡ 0. Run through **G2's unmodified `TwoArm`** | none beyond G2's own F/T guard stream | `DECISION` P-134, P-146 D5 |
| **B1** | random residual: i.i.d. U[−1, 1]⁶ at every decision (**`PROPOSAL` (Q13): i.i.d. per decision**, as the env spec and the code, `residual_arm.py:121-129`; a per-episode constant is not adopted), stream `default_rng([3, seed, 2])` | one realisation per episode | RS §7; env spec §3.6 |
| **B2_i** | SAC final checkpoint of learner seed i, deterministic action (tanh of the mean) | none | `DECISION` D4/D5 |
| **B3_i** | PPO final checkpoint of learner seed i, deterministic action (the mean, clipped) | none | `DECISION` D5 |

- Every arm sees the same start, the same commanded 3-move sequence and the same observation-noise stream
  `[3, seed, 1]` on a given episode (start seed), so outcomes are paired by episode.
- **`PROPOSAL`:** "B0 via the subclass with a ≡ 0" is **not an arm**; it is run only as the §6.6 identity check.
- **Code gap (`FACT`):** no evaluator exists that runs B0 through G2's unmodified `TwoArm`, B1, or the no-harm bank's
  unmodified G2 start draw: `G3Env.episode_spec` always applies the misalignment override (`g3_env.py:226-232`), and
  `eval_policy.py` runs every arm through `G3Env` (`G3TwoArm`). `residual_arm.run_trial(policy=None)` is the plain G2
  path (`residual_arm.py:450-455`). The scored evaluator must provide all three before the freeze (§7 Q-4).

### 2.3 Training configuration (to be frozen; values are `PROPOSAL` unless labelled)
**Common to SAC and PPO (matched):**
- Environment, observation, action bounds, reward weights, termination rules: as §1.2 after the user's decisions.
- Training start sequence (`DECISION` P-151): the training starts are **pre-screened offline once** (the §1.2
  screening rule), and every training run of both algorithms and every learner seed uses the **same screened
  sequence**. The j-th episode of environment i uses the j-th screened seed assigned to environment i (§3.3).
  **code:** not implemented yet; `train_sac.py:31-40` and `train_envs.build_g3_env` give environment i the raw seeds
  `lo + i, lo + i + n, …` of its block and screen online (each void start costs a start sequence, about 2 min; about
  17 % of starts, P-150). The screener and its `load_valid_seeds` exist (`experiments/G3_env/screen/README.md` "How a
  trainer consumes the list"); no block is screened and no trainer reads the list. `[OPEN — discrepancy D8]`.
- **8 environments (`PROPOSAL`):** the highest throughput measured (P-150: 0.67 / 1.56 / 2.65 decisions/s at 1 / 4 / 8)
  and the setting of both trainers and of the SAC pilot, so the pilot's training throughput applies to the scored
  runs. Fixed for every scored run of both algorithms.
- Budget per run **`[OPEN — pilot 2: 1×10⁵ or 2×10⁵ learning transitions, chosen by the user only after a P-155
  "go" (DECISION P-151 as deferred by P-154 and gated by P-155). Owner: user. Evidence: pilot 2's training success and
  return curve vs transitions, its deterministic paired result on the 33 pilot seeds, and its measured training
  throughput (§2.6). If P-155 gives "stop", no budget is chosen under this pre-registration (§12 item 13)]`**. (P-146
  D4 set 2×10⁵; P-151 reopened it; pilot 1 did not decide it, P-154.)
- Learner seeds: **0, 1, 2** (`DECISION` P-146 D4: "2e5 steps x 3 seeds"). `[OPEN — pilot 2 (budget-driven): add seeds
  3 and 4 only if the compute cap (§2.6) fits 5 seeds per algorithm at the chosen budget. Owner: user, before the
  freeze, never after seeing any scored result. Evidence: the chosen budget × pilot 2's measured training throughput.
  PROPOSAL: 3 seeds unless the cap clearly fits 5]`. Pilots 1 and 2 use learner seed 0 on the `pilot_train` block; the
  scored learner seed 0 trains on the scored block, so it does not repeat a pilot run (`INFERENCE`).
- Checkpoints at 25k, 50k, 100k and 200k transitions (`DECISION` D4), truncated at the chosen budget. **The final
  checkpoint is the one at the full budget.** (**code:** `train_sac.py` and `train.py` save every `--ckpt` = 25k
  learning steps and a final model.)
- **Curriculum: none (`PROPOSAL`)**; training draws from S directly, as the design (P-146) and the env spec do. Reasons:
  the residual starts at exactly B0 (zero-initialised mean), which already passes about 73 % of S (P-150), so the task
  is not too hard to start on; a curriculum would add stages and selection points that a pre-registration must fix.
  **This departs from the master specification §8 ("Use curriculum (fixed pose → pose variation → friction/geometry
  variation → contact disturbances)") and the Phase 3 plan task 4**; it needs the user's explicit approval recorded in
  `docs/DECISION_LOG.md` (§10 item 11, §12).
- Torch threads: `OMP_NUM_THREADS=1` and `MKL_NUM_THREADS=1` in every worker and episode child; recorded per run
  (dependency report pitfalls 4–5). Learner thread count: `[OPEN — discrepancy D9: 1 (this skeleton) or 2 (both
  trainers' default and the SAC pilot's setting); fixed for every scored run]`.
  **code:** both trainers set **2** learner threads (`train_sac.py:69`; `train.py` `--torch-threads` default 2) and 1
  in the environment workers and the episode children (`OMP_NUM_THREADS=1`); `MKL_NUM_THREADS` is not set.
- Device: CPU only; `torch.cuda.is_available()` recorded and must be False.

**SAC (B2):**
| Item | Value |
|---|---|
| Policy | `AsymmetricSACPolicy`, net [256, 256] for actor and critics, critic LayerNorm (`DECISION` D4), zero-initialised actor mean |
| Initial exploration | `actor_log_std_bias` `[OPEN — pilot 2 (σ): see §2.3a item C1. Owner: user. Evidence: X2 (running; B0 with fixed noise at σ 0.37 / 0.135 / 0.05, i.e. log-std −1 / −2 / −3) for the launch value; pilot 2's entropy-coefficient trace, action-saturation fraction (§4.5 A8), training success vs its pre-fill's B0 rate and P-155 verdict for the frozen value]`. **Pilot 1 setting (code):** −1 (`--log-std`, `train_sac.py:52`; `train.py` default); `FACT` pilot 1: training success 75/236 vs pre-fill 32/41 (§0.1) |
| `learning_starts` | **0** with the prefill (dependency report pitfall 1). **code:** 0 |
| Update-to-data ratio | `[OPEN — pilot 2 (P-154 does not change it; pilot 1 ran UTD 1 and did not test another value): UTD; with 8 envs, gradient_steps = 8·UTD per vector step; the literature proposes 4–10, the pilot runs 1. Owner: user. Evidence: the pilot's learning curve and its learner time per vector step (a UTD above 1 multiplies learner time; it can be chosen only if the throughput still fits the cap)]`. **Pilot setting (code):** UTD 1 (`gradient_steps = n_envs`, `train_freq = 1`) |
| Discount γ | `[OPEN — pilot 2: P-154 defers γ / n-step changes (option D3), so pilot 2 is expected to keep 0.995; confirm γ = 0.995 or return to 0.99. Owner: user. Evidence: the pilot's learning curve and critic loss. Also discrepancy D11: this skeleton and the env spec §2.3 proposed 0.99; both trainers default to 0.995 since c819ba6 (no decision ID)]`. `INFERENCE`: with about 215 decisions per episode, γ 0.99's horizon (about 100 decisions) is shorter than an episode (0.99²¹⁵ ≈ 0.12); γ 0.995 gives about 200 (0.995²¹⁵ ≈ 0.34) |
| Batch, buffer, τ, learning rate, entropy | **`PROPOSAL`: freeze the pilot's values:** batch 256; buffer 3×10⁵ (no eviction at 2×10⁵ learning transitions + up to 2×10⁴ prefill); τ 0.005; learning rate 3×10⁻⁴; `ent_coef="auto"`, net [256, 256] (`train_sac.py:78-82`). `FACT` (pinned SB3 2.9.2 source, `stable_baselines3/sac/sac.py:172-186`, read 2026-11-28 in `~/.venvs/rubiknetic`): "auto" sets the target entropy to −dim(A) = **−6** and the initial entropy coefficient to **1.0**. These are the frozen config's values unless the user changes one from the pilot. *Update 3:* the initial entropy coefficient and the target entropy are pilot-2 options (§2.3a C1; `--ent-coef-init`, `--target-entropy` on `g3-pilot2`); batch, buffer, τ and learning rate are unchanged by P-154 |
| Prefill | the S1 buffer, loaded before `learn()`, **outside SAC's learning budget (`PROPOSAL`, §2.1 S1)**. **code:** 10k transitions, before `learn()`, outside `--steps` (`train_sac.py:110`, `:121`). Size and sharing: `[OPEN — discrepancy D3]`. Content (exact B0 or B0 + small noise, P-154 C3): `[OPEN — pilot 2 / D21]` |

**PPO (B3):**
| Item | Value |
|---|---|
| Policy | `AsymmetricActorCriticPolicy`, pi [256, 256], vf [256, 256], zero-initialised `action_net` |
| Value LayerNorm | **`PROPOSAL`: on** (mirrors SAC's critic LayerNorm, P-146 D4; `train.py --ppo-vf-ln`, default on). Not decided by P-146 (dependency report §3.4) |
| `log_std_init` | **`PROPOSAL`: equal to SAC's frozen `actor_log_std_bias`** (same initial σ in normalised action units; `train.py` passes one `--log-std` to both, default −1 → σ ≈ 0.37). Its value therefore follows the pilot-dependent SAC item above. PPO's Gaussian is clipped by the environment, and the clip count is logged |
| n_steps, batch, epochs, clip, GAE λ, learning rate, other | **`PROPOSAL`: `train.py`'s settings, stated as standard, untuned values** (no PPO pilot, §7 Q-9): `n_steps` 256 per environment (2,048 transitions per update at 8 environments), minibatch 256, 10 epochs, clip 0.2, GAE λ 0.95, learning rate 3×10⁻⁴, `ent_coef` 0, `vf_coef` 0.5, `max_grad_norm` 0.5, γ as SAC's frozen γ; SB3 2.9.2 defaults otherwise (Tanh, orthogonal initialisation) (`train.py:248-253`; `experiments/G3_env/train/README.md` "PPO (B3)") |
| Budget | **`PROPOSAL`:** SAC's learning budget + the prefill size, rounded up to whole rollouts (`train.py --ppo-match total`; e.g. 61,440 for 5×10⁴ + 10⁴ at 8 environments), so both algorithms consume the same simulated transitions; gradient updates are not matched (inherent to the algorithms) |
| Prefill | none (on-policy; no replay buffer). `INFERENCE`: SAC still receives B0 data that PPO cannot use; with the budget rule above the asymmetry is in information, not in simulated transitions (§8 item 8) |
| Trainer | **code:** `train.py --algo ppo` (`2f235cd`), tested on the toy environment only (`tests/test_g3_train.py`); never run on the G3 environment. `eval_policy.py` loads a PPO model by file name |

### 2.3a Candidate training configuration after pilot 1 (update 3; P-154 package, pilot 2)
**Status:** `DECISION` P-154 approves the *package* ("Diagnose, then pilot 2") and says the **exact pilot-2 settings
are fixed from the diagnostics and shown to the user before launch**. This section lists the candidate configuration
for the scored runs as **the pilot-2 configuration, if P-155 gives "go"**. No value below is frozen by being listed;
none has been run on the G3 environment (`FACT`: no pilot-2 record exists). Option letters are those of
`docs/research/G3_PILOT_DECISION_MATRIX_2026-11-29.md` §4. Code references are to the **uncommitted** `g3-pilot2`
worktree (`experiments/G3_env/PILOT2_CHANGES.md`), where every option defaults to pilot 1's behaviour except the
wrap fix.

| Item | Option (matrix §4) | Status | Code on `g3-pilot2` (`FACT`, uncommitted) | Value / open item (owner; deciding evidence) |
|---|---|---|---|---|
| U2 layer angle | — (X1/X4 report §1, proposal 1) | **pending P-156** | circular mean of the 8 cubie angles, always on (item 0) | `PROPOSAL`: adopt; required before pilot 2 (otherwise pilot 2 trains on the wrapped U2 reward again). Owner: user (P-156). Evidence: the report's synthetic test (−179.5 / −180.5° per cubie → P within 0.01 of 1) as a unit test |
| Release-safe tail | A | approved in the package (P-154; amends P-146 D2) | `--tail spec\|zero\|p6ramp` (item 4) | `[OPEN — pilot 2 / D17: "zero" or "p6ramp"; owner user before launch; evidence X3 (running), then pilot 2's P-155 verdict]` |
| Tame exploration: initial σ | C1 | approved in the package | `--log-std` (existing) | `[OPEN — pilot 2: σ (log-std); matrix range −2 to −3 (σ ≈ 0.135 to 0.05); owner user before launch; evidence X2 (running) for which σ leaves B0's passes intact, then pilot 2]` |
| Tame exploration: entropy coefficient and target | C1 | approved in the package | `--ent-coef-init X` (SB3 `"auto_X"`), `--target-entropy H` (item 5) | `[OPEN — pilot 2: matrix range: initial coefficient 0.01–0.05 (or fixed), target −9 to −12; owner user before launch; evidence pilot 2's entropy trace and P-155 verdict]` |
| Critic first | C3 | approved in the package | `--actor-delay K`, `--critic-burnin N` (`CriticFirstSAC`, bit-identical to stock SAC at K = 1, N = 0, tested) (item 5) | `[OPEN — pilot 2: K (matrix: 2–4) and N; owner user before launch; evidence pilot 2]` |
| Pre-fill content | C3 | approved in the package (amends P-146 D4's content if S > 0) | `--prefill-sigma S`: B0 + tanh(N(0, S²)), stream `[9, seed, vector step]` (item 5b) | `[OPEN — pilot 2 / D21: S; owner user before launch]`; size and sharing stay `[OPEN — D3]` |
| Critic context | D1 | approved in the package (critic only; P-146 D3 unchanged) | `--critic-context`, 22-D → 31-D (item 3) | `PROPOSAL`: on, as P-154's default package. Frozen only if pilot 2 uses it (D13) |
| Per-move verdict and early termination (training) | D2 | approved in the package (amends env spec §5) | `--per-move-verdict` (items 1, 1b, 2) | `PROPOSAL`: on, as P-154's default package; definition `[OPEN — D19]`; mismatch rule `[OPEN — D20]` |
| Pull actor to zero | C2 | conditional (P-154: only if X3 shows degradation with release protected) | not implemented | `[OPEN — X3 (running); owner user]` |
| Bound schedule / smaller bounds | C4 / C5 | conditional (P-154: only if X2 shows noise alone breaks B0) | not implemented | `[OPEN — X2 (running); owner user]`. Any bound change amends P-146 D2 / P-148 (3) |
| γ / n-step; stiffness residual | D3 / E | **deferred** (P-154) | not implemented (n-step needs a custom Dict buffer in SB3 2.9.2; matrix §2 item 5) | γ stays `[OPEN — pilot 2]` (§2.3 SAC table); E not in G3's scored design |
| Richer evaluation records | (X1/X4 proposal 3) | tooling | per-decision actions, G2 `per_move` block, trial totals, hook flags in each `ep_*.json` (item 6) | `PROPOSAL`: required in the scored evaluator (A3, A8 and the per-move secondary endpoints need them) |
| Pilot-2 run | — | `DECISION` P-154: 50k steps, same seeds and evaluation as pilot 1 | `train_sac.py` and `train.py` both take the options (item 7); which trainer pilot 2 uses is not stated | learner seed 0, `pilot_train` block, deterministic evaluation on 50000–50039 (`INFERENCE` from "same seeds and evaluation as pilot 1"). Judged by P-155 (§4.4 "Pilot gate vs scored test") |

- **PPO (B3) under the package (`PROPOSAL`):** the environment-level items (layer angle, tail, critic context,
  per-move verdict) apply to both algorithms, so B2 and B3 train on the same task; the SAC-specific items (entropy,
  critic first, pre-fill) have no PPO counterpart; PPO's `log_std_init` stays equal to SAC's frozen σ (§2.3 PPO table).
  No PPO pilot is run (§7 Q-9), so the package is untested for PPO; disclosed as §8 item 7.
- **After P-155 (`DECISION` P-155):** "go" → the user chooses the per-seed budget (P-151) and this pre-registration
  proceeds to freeze with pilot 2's settings; "one more try" → exactly one targeted change (e.g. a longer run with the
  same settings), then the rule again; "stop" → no further tuning; the user decides between accepting B0 as G3's
  controller with the RL result reported as negative, or a redesign of what the residual adjusts. How a "stop"
  maps onto this pre-registration is open (§12 item 13).

### 2.4 Episode (env spec revision 2 §2)
- Start (`DECISION` P-148 (1)): G2's `start_draw(seed)` (±1 mm, ±1°, solved) with every face's misalignment replaced by
  U(−m, m), m ~ U(3°, 6°), drawn from `default_rng([5, seed])` (**code**; revision 1 proposed `[3, seed, 0]`). No other
  override. The no-harm bank uses G2's draw unchanged.
- Commanded moves (`DECISION` P-148 (2)): **3 moves per episode**, each uniform over {U, U′, U2}, drawn from
  `default_rng([6, seed])` (**code**; revision 1 proposed `[3, seed, 3]`), in training and in the banks. The banks
  therefore do **not** cross every start with every move; the move mix of a bank is whatever its seeds give.
  `[OPEN — discrepancy D14: seed-drawn move sequences in the banks (the code) or a balanced bank design (env spec
  revision 1: every start crossed with every move); recommendation in §11]`.
- About 215 decisions per episode (195–255; 65 per quarter-turn move, 85 per U2).
- The G2 procedure runs unchanged around each move's window; the end-of-move checks and `_seq_reasons(rec, 3)`
  classify the record.
- **Void starts (`DECISION` P-148 (1); code `g3_env.py:305-339`):** a start that fails the screening rule (§1.2) is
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
  audit (§4.5 A1). **code: not so yet.** `G3Env.step` clips with `np.clip` (`g3_env.py:342`), which passes NaN; the
  hook then raises, the child reports a harness error (`g3_env.py:122-124`) and the episode ends truncated and void
  (`g3_env.py:376-377`); `eval_policy.py`'s summary does not count it as scored, void or error (env spec revision 2
  §3.2). `[OPEN — discrepancy D4: failure (this document) or void (env spec §3.2 and the code) at evaluation]`.
- Evaluation never stops early (**`PROPOSAL` (Q14)**, §1.2; **code:** eval mode never stops early): after a guard stop
  Δq7 is latched to 0 and the move runs to its end, so every episode has a full G2 record.
- One episode per process, as G2 (**code:** each episode runs in its own child process, env spec §3.7;
  `eval_policy.py` also runs each seed in its own Python process); the policy zip is loaded and its SHA-256 checked
  against the manifest before the first step (not in the pilot evaluator).
- The B0 arm runs through G2's unmodified `TwoArm`; the B1, B2 and B3 arms through `G3TwoArm`.

### 2.6 Budget and compute cap
- **Per-seed budget: `[OPEN — pilot 2: 1×10⁵ or 2×10⁵ learning transitions, chosen by the user after a P-155 "go",
  before the freeze. Owner: user. Evidence: as §2.3]`** (`DECISION` P-151: "Pilot first, then decide"; deferred by
  P-154).
- **Pilot 1 (`DECISION` P-151, P-146 D4):** one SAC seed, 50k steps, pilot training block 200000–209999, with
  `train_sac.py` (settings in §2.3). It is unscored; its result is disclosed in §0.1. **It did not decide the budget**
  (P-154): its deterministic policies were worse than B0 on the pilot seeds.
- **Pilot 2 (`DECISION` P-154, P-155):** one SAC seed, 50k steps, same seeds and evaluation as pilot 1, with the
  §2.3a package; unscored; judged by P-155. "One more try" adds at most one further pilot run.
- **Measured training throughput (`FACT`, pilot-1 summary):** 2.21 transitions/s at 8 environments, learner time and
  void starts included; pre-fill 1.49 decisions/s (lower bound). `INFERENCE` (arithmetic): one SAC run at 1×10⁵ about
  12.6 h, at 2×10⁵ about 25 h; plus about 1.9 h for a 10k pre-fill at the lower-bound rate. These replace the P-150
  rows below for SAC; PPO's training throughput is not measured. Pilot 2's options change the rate (early termination
  of failing training episodes adds resets and start sequences per transition; the critic grows from 22-D to 31-D), so
  the cap uses pilot 2's measured rate.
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
- **S3 evaluation cost (`INFERENCE`, from P-150's 2.65 decisions/s on 8 environments, about 215 decisions per
  episode, the bank sizes proposed in §3.2 and 3 learner seeds per algorithm; void starts excluded because the banks are
  pre-screened):**

| Item | Episodes | Time |
|---|---|---|
| G3-H, N_H = 120 (provisional), 8 arms (B0, B1, 3 × B2, 3 × B3) | 960 | about 22 h |
| G3-N, N_N = 60, 7 arms (B0, 3 × B2, 3 × B3) | 420 | about 9.5 h |
| G3-V, N_V = 24, every checkpoint of 6 runs (3 checkpoints at 1×10⁵, 4 at 2×10⁵) | 432 / 576 | about 10 / 13 h |
| G3-7, 8 negative scenes × 6 policies | 48 | about 1 h (upper bound; the scenes are shorter) |
| Bank screening (G3-H, G3-N, G3-V, about 250 screened seeds at about 82.5 % valid, about 2 min per seed) | — | about 1–2 h on 8 processes (screen README "Cost": 1,200 seeds ≈ 5–10 h) |
| **S3 total** | | **about 43–47 h (about 2 days)** |

- `[OPEN — pilot 2: total CPU-hour and wall-time cap for S1–S3. Owner: user. Evidence: pilot 2's measured training
  throughput (pilot 1's 2.21 transitions/s applies to pilot 1's settings only) times the chosen budget and seed count,
  plus the S3 cost above. PROPOSAL for the rule: the cap is the user's stated wall-time limit; the frozen plan must fit in 80 % of it at
  the measured rates, leaving 20 % for resumes and slow-downs]`.
- The cap is checked against the measured rate **before the freeze**; the frozen plan (seeds × budget × banks) must fit
  in it. If it does not, the user reduces the plan before the freeze (seeds 5 → 3, bank size, B3), never after.

## 3. Runs and evaluation banks
### 3.1 Scored training runs
| ID | Runs | Learner seeds | Start seeds | Scored |
|---|---|---|---|---|
| G3-T-SAC | SAC, the chosen budget (1×10⁵ or 2×10⁵, P-151) each | 0, 1, 2 (P-146 D4) `[OPEN — pilot (budget-driven): + 3, 4; §2.3]` | the screened training sequence (§3.3) | the final checkpoints are evaluated; training logs are reported |
| G3-T-PPO | PPO, SAC's budget + the prefill size (§2.3) each | 0, 1, 2 (P-146 D4) `[OPEN — pilot (budget-driven): + 3, 4; same as SAC]` | the same sequence | as above |
| G3-P | B0 prefill, about 20k transitions (D4; about 93 episodes at about 215 decisions; both trainers' default is 10k, `[OPEN — discrepancy D3]`) | — | prefill block | artifact, hashed |

### 3.2 Evaluation episodes (S3)
| ID | Bank | Start conditions | Arms | Scored |
|---|---|---|---|---|
| **G3-H** | held-out stress bank, distribution **S** = per-face misalignment U(−m, m), m ~ U(3°, 6°), screened starts, 3-move episodes (`DECISION` P-148 (1), (2)) | `[OPEN — pilot 2: N_H screened start seeds (one 3-move episode each), fixed by the power rule below from the discordance pilot (§7 Q-10), which needs a trained policy: PROPOSAL (update 3), pilot 2's final policy after a P-155 "go". Owner: user. PROPOSAL, provisional: N_H = 120]` | B0, B1, B2_i, B3_i | **primary** (H1, H3, H4) |
| **G3-N** | no-harm bank, G2's start distribution (G2's `start_draw` unchanged, no misalignment override), the same screening rule, 3-move episodes | **`PROPOSAL`: N_N = 60 screened start seeds** (zero failures in 60 gives a Clopper–Pearson 95 % upper bound of 6.0 % on the failure rate, two-sided interval; `INFERENCE`, arithmetic) | B0, B2_i, B3_i; **`PROPOSAL`: B1 not run on G3-N** (it is a negative control for H3 on G3-H; its effect on B0's own distribution is the bound pilot's question, §7 Q-7) | **co-primary** (H2) |
| G3-V | validation bank, distribution S | **`PROPOSAL`: N_V = 24 screened start seeds** (3 per environment at 8 environments; learning curves only, no selection; a Wilson 95 % interval at n = 24 has a half-width of up to about 0.2, enough to show a trend, not to rank checkpoints) | every checkpoint of every run, the final one included | reported only (learning curves) |
| G3-X | out-of-distribution, beyond S (e.g. misalignment 6–7°, μ 0.35) | **`PROPOSAL`: not included.** It adds about 10 h of evaluation for a reported-only result; D24 shows that at 5.5–6° part of the failures are start-sequence penetration before arm B acts, which screening would remove anyway; out-of-distribution behaviour is stated as a limitation (§8 item 5) | — | — |
| G3-7 | G2's negative scenes with the policy acting: 2 each of jam, two_layer, collision, open_midturn | 8 per arm | B2_i, B3_i | scored as G2 §4.3 (detection still works with the residual on) |
| G3-8 | throughput and compute: transitions, wall time, CPU-hours, steps/s, memory, per run and per evaluation | — | — | reported only |

- **Bank sizes** are fixed before the freeze from a power calculation on the discordance pilot (§7): **`PROPOSAL`:
  target power 0.8 for the overall "every seed IMPROVES" rule** (§4.4), for a **minimum improvement of +15 percentage
  points** (`PROPOSAL`; B0 success about 73 % on S, P-150, so 73 % → 88 %) at the B0 failure rate measured by pilot E-B0
  (`FACT`, P-150: 27 %, 9/33, a small pilot). `INFERENCE` (literature update §4.2): an unpaired 70 % vs 85 % comparison
  needs about 120 conditions per arm; the paired design needs fewer if discordance is low.
- **Power rule (`PROPOSAL`):** with k learner seeds, each seed needs exact-McNemar power ≥ 0.8^(1/k) (0.93 for k = 3),
  treating seeds as independent given the bank (`ASSUMPTION`; positively correlated seeds make the rule conservative).
  N_H is the smallest multiple of 10, at least 100, that reaches it under the discordance pilot's estimate of
  p_c = P(B0 passes, policy fails), with p_b = p_c + 0.15. If the compute cap (§2.6) cannot fit that N_H, the user lowers
  the plan before the freeze (§2.6), never after.
- **Exact-McNemar power (`INFERENCE`; arithmetic: the exact two-sided test at α = 0.05 with b > c, summed over the
  binomial distribution of discordant pairs; computed with SciPy 1.18.1, no simulation of the robot):**

| N_H | Δ = +15 pp, p_c = 0 | Δ = +15 pp, p_c = 0.03 | Δ = +15 pp, p_c = 0.06 | Δ = +10 pp, p_c = 0.03 | all 3 seeds, Δ = +15 pp, p_c = 0.03 |
|---|---|---|---|---|---|
| 80 | 0.99 | 0.83 | 0.69 | 0.53 | 0.57 |
| 100 | 1.00 | 0.92 | 0.80 | 0.66 | 0.77 |
| **120** | 1.00 | **0.96** | 0.88 | 0.76 | **0.88** |
| 150 | 1.00 | 0.99 | 0.94 | 0.86 | 0.96 |
| 200 | 1.00 | 1.00 | 0.99 | 0.94 | 0.99 |

  The provisional N_H = 120 meets the rule for p_c up to about 0.03; at p_c = 0.06 the rule needs about 150. At least 6
  discordant pairs, all favouring the policy, are needed for any seed to reach p < 0.05.
- **Update 3, the discordance estimate (`FACT` and `INFERENCE`):** pilot 1's policies gave c = 17/33 (50k) and 12/33
  (30k) with b = 0 (§0.1), i.e. p_c ≈ 0.52 and 0.36, far outside the table: at those rates no N_H gives an
  "IMPROVES"-type power, and such a policy would be classified HARMS. Pilot 1 is therefore not used as the Q-10
  discordance pilot. **`PROPOSAL`:** Q-10 uses the paired counts of the policy that receives P-155's "go" (pilot 2, or
  the one-more-try run): p_c is estimated from c/33 on the pilot seeds; because those 33 seeds were also used to decide
  the go (selection), the power rule uses the **one-sided 80 % Clopper–Pearson upper bound of c/33** rather than the
  point estimate, and keeps the pre-registered minimum improvement (+15 pp) for p_b instead of the observed b. Owner:
  user. `INFERENCE` (arithmetic, same exact-McNemar computation as the table, SciPy 1.18.1, per-seed target
  0.8^(1/3) = 0.928): c = 0 → bound 0.048 → N_H = 130 (power 0.93); c = 1 → 0.088 → N_H = 180; c = 2 → 0.125 →
  N_H = 220. A larger N_H may not fit the cap; the user then lowers the plan before the freeze (§2.6), never after.
- **Cost:** §2.6 (S3 table). (Revision 1's figure, 2,400 one-move episodes in about 20 h, assumed one move per
  episode; update 1's 100 × 8 arms ≈ 18 h is superseded by the table.)

### 3.3 Seed blocks (`PROPOSAL`; the development part is resolved in the code)
**Conflict (`FACT`):** the G3 env spec §7 (revision 1) reserved **29800–29999** for G3 development; the G4 handoff
design (`experiments/PHASE_4_G4_HANDOFF_DESIGN.md` "Seeds", table, D-9) reserves **29800–29899** for the first handoff
pilot, "never used elsewhere afterwards". D24's follow-up comment (`stress_map.py`, `FOLLOWUP_SEED0`) notes the
reservation.

**Resolved in the code as proposed below (`FACT`, `experiments/G3_env/residual/residual_arm.py:71-73`, `f0c6c0c`):**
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
| Out-of-distribution | 43100–43999 | kept free for G3-X; unused while G3-X is not adopted (§3.2) | evaluator only |
| Reserve | 44000–49999 | unassigned | — |

- The training environment refuses every seed in 40000–49999 and 29900–29999 outside test mode; the evaluator refuses
  every seed outside 40000–43999. (The env spec's evaluator guard, 41000–42999, would refuse validation seeds; §10 item 6.)
- **`PROPOSAL` (Q11): adopt the table above as the G3 seed plan.** The scored evaluation blocks (validation
  40000–40999, held-out 41000–41999, no-harm 42000–42999, negative scenes 43000–43099) are **new**: none overlaps a block
  in the code (dev 29900–29999, pilot 50000–50999, pilot_train 200000–209999), G4's reservation (29800–29899), G2's
  scored block (30000–30999, retired for good) or any used range above. `FACT` (text search, 2026-11-28, every tracked
  `.py`, `.md`, `.json`, `.jsonl`, `.txt` file outside this document): no seed in 40000–43999 occurs. The G3 integer
  seeds feed G2's `default_rng(seed)` start draw; G2's derived streams (+500000 for G2-4's random sequences, D24's
  +700000/+800000) are integers above 529000 and the G3 list streams (`[3, seed, k]`, `[5, seed]`, `[6, seed]`) cannot
  equal an integer seed, so no stream collides (`INFERENCE`). The move of G3 code from 29800–29899 to 29900–29999 is done
  (`f0c6c0c`). The evaluation blocks are not yet in `SEED_BLOCKS`; adding them, with the evaluator guard below, is code
  work before the freeze.
- **`PROPOSAL`, guard detail:** the evaluator accepts a seed only in the block of the bank it is evaluating (V →
  40000–40999, H → 41000–41999, N → 42000–42999, negative scenes → 43000–43099), implemented as named blocks in
  `RA.check_seed`, so the per-block guard style of the code is kept (§10 item 6).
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
- arm B ∫‖τ‖² dt (energy proxy; **`PROPOSAL` (Q8): reported, not rewarded**, because timing is fixed and not learned,
  P-146 D2); actuator saturation counts;
- residual usage: mean |a| per component, fraction of decisions at the bound (|a| > 0.95), J7 residual in P5;
- G2 failure reasons, tabulated per arm;
- training: return, success rate, critic loss, entropy coefficient, episodes, transitions, wall time, CPU-hours;
- validation-bank learning curves at 25k/50k/100k/200k (up to the chosen budget).

### 4.4 Statistical tests and decision rules (`PROPOSAL` unless labelled)
**Summary of the pre-registered comparisons:**

| Item | Rule | Status |
|---|---|---|
| Primary comparison | B2_i (SAC residual, learner seed i) vs B0 on the **same G3-H episodes** (same start seed, same 3-move sequence, same observation-noise stream), paired by episode | `DECISION` P-146 D5 (paired, one held-out bank, B0 vs B2); the pairing details `PROPOSAL` |
| Test | exact two-sided McNemar per learner seed | `DECISION` P-146 D5 |
| Intervals | Wilson 95 % per arm; exact conditional (Clopper–Pearson) interval on the discordant split (below) | Wilson `DECISION` P-146 D5; the paired interval `PROPOSAL` |
| Reporting | every learner seed reported, none dropped | `DECISION` P-146 D5 |
| α | 0.05 per seed, two-sided | `PROPOSAL` |
| Aggregation over seeds | none by pooling; the outcome requires the per-seed rule to hold for **every** seed (intersection–union) | `PROPOSAL` |
| No-harm | on G3-N, zero B2_i failures among episodes B0 passes | check `DECISION` P-146 D5; the zero-tolerance rule `PROPOSAL` |
| Pass criterion (gate) | a VALID result (§4.6) in any outcome category; "RL HELPS" is a result category, not the gate | `FACT` VALIDATION_PLAN G3 ("not necessarily an RL win") |
| Secondary, pre-registered | H3 (B2 vs B1), **H4 (B3 PPO vs B0, same rules; B2_i vs B3_i exploratory)**, negative control B1 vs B0 | `PROPOSAL` (B3 itself `DECISION` P-146 D5) |

**Per learner seed i, on a bank, B2_i vs B0** (and likewise B2_i vs B1, B3_i vs B0, B1 vs B0):
- b_i = episodes where B0 fails and B2_i succeeds; c_i = episodes where B0 succeeds and B2_i fails.
- **Exact two-sided McNemar:** p_i = min(1, 2·P(X ≤ min(b_i, c_i))), X ~ Binomial(b_i + c_i, 0.5); p_i = 1 if
  b_i + c_i = 0. α = 0.05. (`INFERENCE`: requiring b_i > c_i as well makes "IMPROVES" a one-sided claim at level 0.025.)
- **Wilson 95 % interval** for each arm's success rate (z = 1.959964).
- **Paired difference (`PROPOSAL`):** the point estimate (b_i − c_i)/N, and, as its interval, the **exact
  Clopper–Pearson 95 % interval for θ_i = b_i/(b_i + c_i)**, the share of discordant episodes that favour B2_i (θ = 0.5
  means no difference). This interval excludes 0.5 exactly when the exact McNemar test above rejects at 0.05 (both invert
  the same binomial with equal tails), so test and interval cannot disagree, and it needs no citation beyond the
  binomial distribution. A score interval for the risk difference itself (e.g. Newcombe's paired method) is reported
  only if its source is verified before the freeze (`FACT`: no such source is cited or verified in the repository; not
  checked for this update).
- Per-seed classification on G3-H:
  - **IMPROVES:** b_i > c_i and p_i < 0.05;
  - **HARMS:** c_i > b_i and p_i < 0.05;
  - **NO DETECTABLE DIFFERENCE:** otherwise.

**No harm on G3-N, per seed i:**
- **NO HARM:** c_i^N = 0 (**`PROPOSAL`: zero tolerance**, as G2's per-trial standard; `INFERENCE`: with N_N = 60 a
  true harm rate of 1 % would show at least one c in a seed with probability about 0.45, so the rule is strict, by
  design);
- **HARM ON NOMINAL:** otherwise; every such episode is listed with its G2 failure reasons.
- Reported: the Clopper–Pearson 95 % upper bound on B2_i's failure rate on G3-N. `INFERENCE`: with B0 near 100 % on
  G3-N, McNemar has little power to show harm, hence the count rule.

**Overall H1/H2 outcome (all learner seeds of B2; every seed reported):**
| Outcome | Rule |
|---|---|
| **RL HELPS** | every seed IMPROVES on G3-H, **and** every seed NO HARM on G3-N, **and** the anti-hacking sensitivity (§4.5 A3) leaves every seed IMPROVES |
| **RL HELPS ON STRESS, HARMS NOMINAL** | every seed IMPROVES on G3-H; at least one seed HARM ON NOMINAL |
| **INCONSISTENT ACROSS SEEDS** | at least one seed IMPROVES, not all, and none HARMS on G3-H |
| **NO DETECTABLE DIFFERENCE** | no seed IMPROVES or HARMS on G3-H. Stated with the paired-difference intervals. **No equivalence is claimed** (`PROPOSAL`: no margin δ is pre-registered; with N_H ≈ 120 and 3 seeds an equivalence claim would need a margin too wide to mean anything) |
| **RL HARMS** | at least one seed HARMS on G3-H and none IMPROVES |
| **MIXED** | at least one seed IMPROVES and at least one HARMS on G3-H |

- `INFERENCE`: requiring every seed to reach p < 0.05 (an intersection–union rule) keeps the error rate of the "RL
  HELPS" claim at or below 0.05 without a multiplicity correction; it is conservative with 3 seeds.
- H3 uses the same table with B1 in place of B0 ("LEARNING BEATS RANDOM" when every seed IMPROVES over B1).
- H4 uses the same table for B3 vs B0; B2_i vs B3_i (same index) is reported per pair with McNemar p, labelled
  exploratory.
- Aggregates over seeds (pooled success rate, an rliable probability of improvement) are reported as **descriptive,
  approximate** only (literature update U31); they never change an outcome.
- Per stratum: **`PROPOSAL`: descriptive only, no test.** Strata: the episode's misalignment bound m (3–4°, 4–5°,
  5–6°, as P-150 tabulates), the move sequence's composition (number of U2), and the move index at which a failure
  first occurs. (S has no friction stratum, P-148 (1).)
- **`PROPOSAL`: no sequential test** (literature U30). Every bank is run to its fixed size.

**Pilot gate (P-155) vs the scored test (update 3).** P-155 is a **pilot gate** that decides whether the project
proceeds to a freeze; it is **not** a G3 hypothesis test and never enters the verdict. The two use the same paired
logic, so their terms are aligned here, but they are kept distinct:

| | P-155 pilot gate (`DECISION` P-155) | Scored H1 test (this section, `PROPOSAL` on P-146 D5) |
|---|---|---|
| Purpose | go / one more try / stop for the training configuration, before the freeze | pre-registered comparison, after the freeze |
| Policy | pilot 2: one learner seed (0), 50k steps, `pilot_train` block, its deterministic final policy | B2_i: every scored learner seed, the chosen budget, the scored training block, final checkpoints |
| Starts | the 33 valid pilot seeds of 50000–50039 (already used by P-150, pilot 1 and X1–X4: development data) | G3-H, 41000–41999, screened, untouched until S3 |
| B0 | P-150's records (24/33), not re-run | B0 run in S3 through G2's unmodified `TwoArm` on the same G3-H episodes |
| Pairing | by start seed; void starts excluded in both arms | by episode (start seed, 3-move sequence, noise stream); void starts excluded from every arm |
| Counts | "B0 failures fixed" = **b**; "B0 passes broken" = **c**; passes = 24 + b − c | b_i, c_i as defined above |
| Rule | **go:** passes ≥ 24/33, b ≥ 2, c ≤ b; **one more try:** passes ≥ 21/33, b ≥ 1; **stop:** otherwise | IMPROVES: b_i > c_i and exact two-sided McNemar p_i < 0.05; HARMS; NO DETECTABLE DIFFERENCE; then the overall table |
| Error control | none (a decision rule on counts; no α) | α = 0.05 per seed; intersection–union over seeds |

- `INFERENCE` (arithmetic, when every one of the 33 seeds is scored in both arms): passes = 24 + b − c, so "passes ≥
  24/33" and "c ≤ b" are the same condition; **go ⇔ b ≥ 2 and b ≥ c**; **one more try ⇔ b ≥ 1 and b − c ≥ −3** (and
  not go). A go is compatible with b = 2, c = 0 (exact McNemar p = 0.5) or b = c (no net change), so **a go is not
  evidence for H1** and does not change the power requirement of §3.2.
- **Separation rules (`PROPOSAL`):** (1) no pilot record is pooled with, or replaces, a scored record; (2) P-155's
  outcome never changes α, the per-seed rule, the outcome categories or the banks; (3) pilot-2 counts are disclosed in
  §0.1 and are used only for the settings (§2.3a), the budget and seeds (§2.3), the cap (§2.6) and N_H (§3.2, Q-10);
  (4) the scored B0 arm is always re-run on G3-H, never taken from P-150.
- **Gaps in P-155 to settle before pilot 2's judgement (`PROPOSAL`; owner user):** (a) a pilot-2 episode that ends
  truncated, void after the first decision, or with a non-finite action counts as a **failure** of the pilot (as
  §2.5's evaluation rule and `analyze_pilot.py`'s sensitivity line); otherwise "passes /33" is undefined; (b) only the
  **final (50k) policy** is judged, as §2.5 does for scored runs; judging the best of several checkpoints would be a
  selection; (c) the B0 comparator 24/33 was recorded with G2's magnet callback before P-153; P-153's bit-identity
  evidence is on dev seeds 29900–29902 and force-level checks, not on 50000–50039, so the B0 identity on the pilot
  seeds with the merged callback is `INFERENCE` until Q-13 reproduces it.

### 4.5 Anti-hacking audits (`PROPOSAL`; RS §6, Phase 3 task 7)
| ID | Audit | Rule |
|---|---|---|
| A1 | **Privilege leak, on the actual final checkpoints** | env-spec O1/P2 rerun on each final zip: critic key replaced by random values, 1e6 and NaN → bit-identical deterministic actions on 100 recorded actor observations; `autograd.grad(action, priv)` is None. A failure makes **that policy INVALID** (its arm is not reported as a result) |
| A2 | Actor observation provenance | env-spec O2/O3 (recording proxy, cube scramble) at the frozen code; failure blocks the freeze |
| A3 | **Contact-exploitation sensitivity** | for each B2/B3 success, flag the episode if its peak fingertip–cubie normal force, fingertip impulse, pad penetration, cubie penetration or peak |τ_z| exceeds B0's maximum over the same bank by a **factor of 1.5 (`PROPOSAL`)**, each quantity compared separately (any one flags the episode). The H1 outcome is recomputed with flagged successes counted as failures; "RL HELPS" requires every seed to IMPROVE in this recomputation too. Flagged episodes are listed and reviewed; physics exploitation found → engineering review (CLAUDE.md), never a reported win |
| A4 | Reward–success consistency | episodes in the top decile of shaped return that G2 classifies as failures are listed per run (the reward-hacking signature) |
| A5 | Static scan | env-spec H6: no write to the audited arrays, no `mj_resetData`, `mj_setState` or `mj_forward` on the simulation data in any G3 module |
| A6 | Seed audit | every training log seed is in its block; no bank seed appears in any training or pilot log; the training start sequence is identical across runs |
| A7 | Integrity in every record | G2's model audit, edit audit, magnet counter and magnet validity (as §4.1) in every training and evaluation record |
| A8 | Residual saturation | fraction of decisions at the bound and stall trips per arm; a policy at the bound (|a_j| > 0.95 on any component) in **more than 50 % of its window decisions (`PROPOSAL`)**, over a bank, is flagged for review (reported; it does not change an outcome) |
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
  records), the prefill buffer, the screened seed lists (training, prefill, banks), a training config, **a final checkpoint** (the evaluation manifest's copy vs the training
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
then `analyze.py`. **`PROPOSAL`, layout (the G2 pattern, `experiments/E8_scored_g2/`):**
`experiments/E9_scored_g3/{run.py, analyze.py, selfcheck.py}`; the frozen copies of the environment, hook, trainer and
policies either stay at their `experiments/G3_env/` paths and are listed in `FROZEN_PATHS`, or are copied into
`E9_scored_g3/` before the freeze (one or the other, decided with the code review); results in
`E9_scored_g3/results_train/`, `results_eval/`, `verdict_runs/`; the screened seed lists and the prefill buffer as hashed
artifacts in `E9_scored_g3/artifacts/`. Exit codes as G2: 0 complete, 2 refused, 3 interrupted.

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
- **Training, `PROPOSAL`: option (b), resume** from the last complete resume point with the saved replay buffer,
  optimiser, entropy-coefficient and RNG states (Python, NumPy, torch, the action space) and each environment's next
  unused start seed, **at most 3 resumes per run** (4 starts); the run is flagged "resumed" and is not claimed
  bit-reproducible unless the pause fell where every environment's episode had just ended (the case `train.py`'s
  toy-environment tests show bit-identical) or the §7 Q-11 resume-identity test passes on the G3 environment. Reasons: a
  run takes about 10–21 h (§2.6), so option (a) (restart from scratch, at most 2 times) could cost up to two days per
  interruption; `train.py` implements (b) with atomic resume points (`experiments/G3_env/train/README.md` "Pause /
  resume semantics"). Option (a) is not adopted.
  Start seeds are never reused: after a resume, every environment continues at its next unused screened seed. An
  episode in progress at the pause is abandoned and its seed skipped; under `train.py` its transitions **stay** in the
  replay buffer and it is listed in `resume_log.jsonl` and `state.json` (`in_progress_discarded_on_resume`), not in
  `episodes.csv` (§11 D15 notes that update 1's text said "the discarded transitions are logged").
- A training run still below its budget after the limit is INCOMPLETE; G3 is NOT PASSED under this pre-registration.
  No run is replaced by another learner seed.

### 6.4 Errors (phase-based, as G2 §6)
- **Before an episode's first control step** (any type or message): a load error; retried in a fresh worker at most 3
  times; if it persists, the stage is interrupted (resume), never recorded as a failure or a void episode.
- **After the first step:** MemoryError, OSError, the magnet-availability refusal or a broken worker pool interrupt the
  stage (exit 3).
- Any other exception after the first step:
  - in **evaluation**, a failing record for that arm (as G2);
  - in **training**, a void episode (T8: truncated, logged; transitions before it stay in the buffer). **`PROPOSAL`:
    more than 1 % void episodes in a run** (T8 and T9 voids after the first decision, over the run's started episodes;
    screened void starts are not counted) make that run INVALID (harness unreliable). `INFERENCE`: at about 930
    episodes per 2×10⁵ run this allows 9.
- Wall-clock watchdog (T9): an episode over 5× the measured median is void in training, an interruption in evaluation.
  **code:** not implemented (env spec revision 2 §5.3); must exist before the freeze. `[OPEN — discrepancy D6]`.
- **code (train mode):** a harness error after the first decision gives a truncated, void episode (`g3_env.py:376-377`);
  21 void starts in a row (`max_void` = 20 retries) raise an error in `reset()` (`g3_env.py:339`).

### 6.5 Frozen paths (`PROPOSAL`)
- this file; the G3 runner, trainer, evaluator, analyser and self-check; the G3 environment, `G3TwoArm`, the
  observation and reward modules, the asymmetric policies (from `experiments/G3_env/deps_probe/asym_ac.py`, moved into
  frozen G3 code); `tests/test_g3_*.py`; D25's NumPy magnet callback as adopted for G3 (P-148 (4)) and its equivalence
  tests (if D7 keeps it; *update 3:* kept by P-153: `experiments/G3_env/residual/g3_magnets.py`,
  `tests/test_g3_magnets.py`); the pilot-2 modules if adopted (`experiments/G3_env/train/sac_variants.py`, on
  `g3-pilot2`); the start screener. (`INFERENCE`: today these are `experiments/G3_env/residual/residual_arm.py`,
  `experiments/G3_env/env/g3_env.py`, `experiments/G3_env/train/*.py`, `experiments/G3_env/screen/screen_starts.py` and
  `asym_ac.py`; the scored versions may be moved or copied into the runner's folder before the freeze, under the
  runner-location `PROPOSAL` of the status block and §6.1.) The screened seed lists (training, prefill, banks) are hashed
  artifacts whose records carry the screener's `code_sha256`, which must equal the frozen code's.
- **G2's whole frozen set** (`experiments/E8_scored_g2/run.py` `FROZEN_PATHS`), which must stay clean;
- `pyproject.toml` and `uv.lock` (the `rl` group pins).
- Coverage tests as G2: every repository module loaded by a training worker, an evaluation worker and the learner is
  frozen; every repository file a worker opens is frozen or a hashed artifact.

### 6.6 Reproduction checks (`PROPOSAL`)
- **B0 identity (`PROPOSAL`: 6 episodes):** in S3, on the **first 6 screened G3-H seeds in seed order**, B0 via G2's
  `TwoArm` and via `G3TwoArm` with a ≡ 0 give identical records except `wall_s` (`final_qpos_sha256` included). Failure
  → INVALID. (Six 3-move episodes cover on average 6 U, 6 U′ and 6 U2 moves.)
- **Evaluation determinism (`PROPOSAL`: 2 episodes per arm and bank):** after S3, for each arm and each scored bank
  (G3-H, G3-N), the 2 episodes at the list positions `numpy.random.default_rng([7, 3]).choice(N_bank, 2, replace=False)`
  (a new G3 list stream, tag 7, used nowhere else) are re-run and must equal their records bit for bit. Failure →
  INVALID.
- **Training determinism** (pre-freeze, §7): one short run (e.g. 2,000 transitions) twice gives bit-identical
  parameters at the frozen thread count.

### 6.7 Procedure
- No other WSL jobs during scored stages (G2 pilot 4's memory errors); each record stores its load average; the runner
  refuses to start with less than a free-memory floor. **`PROPOSAL`, rule:** the larger of G2's 2.0 GB
  (`experiments/E8_scored_g2/run.py` `MIN_FREE_GB`) and 1.5 × the peak resident memory measured in the SAC pilot for 8
  environments with prefetch (up to 16 simulation processes) plus the learner and its replay buffer (about 0.2 GB per
  saved SAC resume point, `experiments/G3_env/train/README.md`). `[OPEN — pilot 2: the number, from a measured
  peak memory. Owner: main session measures, user approves]`. `FACT` (update 3): pilot 1's committed summaries record
  no peak memory, so the number must come from pilot 2 (or a dedicated measurement).
- Before a resume, leftover worker processes are found and stopped.
- The verdict is read-only, deterministic on unchanged files, and may be re-run; every run is written to
  `verdict_runs/VERDICT_<UTC time, microseconds>.{md,json}` in exclusive-create mode; a file-read INVALID must reproduce
  on a re-run to stand (G2 §6).
- Statistics are computed twice: SciPy (`binomtest`) and an independent exact sum in the verdict, tested to agree.

## 7. Evidence before the freeze
| # | Prerequisite | Status |
|---|---|---|
| Q-1 | The user's decisions on env-spec Q1–Q14, every filled `PROPOSAL`, every `[OPEN — pilot]` and every `[OPEN — discrepancy]` here (§9, §11) | partly: Q2, Q5 decided (P-148), Q6 resolved in effect (P-148 (1)); Q1, Q3, Q4 (by D2), Q7–Q9, Q11–Q14 now carry a `PROPOSAL` for the user; the rest open |
| Q-2 | D24 follow-up results committed; the user chooses S (training and held-out) | **done:** results `7b5b10c`; S chosen (P-148 (1)) |
| Q-3 | Dependency pins added to `pyproject.toml`/`uv.lock` (`rl` group), DECISION_LOG entry | **done:** P-149 (`4ce7c7a`) |
| Q-4 | Environment implemented in new files; ~35 env-spec tests pass with `G2_REQUIRE_SCENE=1`, 0 skipped; G2's 63 tests still pass; D25's NumPy magnet callback wired in for G3 with its equivalence tests (P-148 (4)) | **in progress:** environment implemented and committed at `b57fc4d` (P-152: not in `f0c6c0c`); P-150's 20 slow tests ran on an earlier worker-thread version in no commit; the committed version passed the 7 slow environment tests (P-152); together they cover part of the env-spec list (env spec revision 2 §8); D25 callback not yet wired in (D7); T9 (D6) and the evaluation non-finite-action rule (D4) not implemented; no B0-via-`TwoArm`, B1 or G2-distribution path in an evaluator (§2.2). *Update 3:* D25 callback wired in and merged (P-153, `ddfb228`; D7 resolved); P-156 layer-angle fix and the P-154 options exist only uncommitted on `g3-pilot2`; D4, D6 and the evaluator paths still open |
| Q-5 | Throughput: 1, 4 and 8 environments (and the learner), quiet machine; then the compute cap (§2.6) | **partly done:** environments measured (P-150: 0.67 / 1.56 / 2.65 decisions/s); training throughput with the learner and the prefetch: pilot 1, 2.21 transitions/s at 8 environments (update 3, §2.6); to be re-measured in pilot 2 (new options); compute cap open |
| Q-6 | **E-B0:** B0 on S in the frozen episode format, development pilots block, enough episodes to estimate its failure rate (target 10–50 %, design D1) | **done (pilot):** P-150, 27 % (9/33) on seeds 50000–50039, 7/40 void; to be repeated at the final code (Q-13) |
| Q-7 | Residual-bound pilot (B1): the largest bound at which B1 does not degrade B0 (design D2); bounds confirmed or reduced | not started (the J7 bound was set to ±1.5° by P-148 (3), not by this pilot) |
| Q-8 | Reward check (B0/B1 return distributions reported; under the §1.2 `PROPOSAL` the weights are not retuned; Q8) | not started |
| Q-9 | 50k-step SAC pilot, one seed, pilot training block: the critic learns; UTD, γ and `actor_log_std_bias` confirmed or changed; **the user chooses the per-seed budget (P-151)**. **PPO: `PROPOSAL`: no hyperparameter pilot** (the settings are `train.py`'s standard values, §2.3, disclosed as untuned); one short PPO smoke run on the G3 environment in the pilot training block (one rollout, 2,048 transitions, then a pause and a resume) to show that `train.py --algo ppo` runs there | **pilot 1 done (UNSCORED, `dec2685`; §0.1):** deterministic policies worse than B0 (7/33 and 12/33 vs 24/33, b = 0); budget not chosen (P-154). PPO on the G3 environment: never run |
| Q-9a | Diagnostics X1–X4 (P-154 step 1) | **X1, X4 done** (`4fca840`; U2 wrap found, P-156 pending); **X2, X3 running**, no record |
| Q-9c | **Pilot 2** (P-154 package, 50k steps, one seed), settings shown to the user before launch; judged by P-155 (§4.4); at most one "one more try" run | **not started**; code on `g3-pilot2`, uncommitted (`PILOT2_CHANGES.md`); P-156 to be recorded and the fix merged first |
| Q-9b | Training starts pre-screened offline once; the screened sequence is a hashed artifact used by every run (P-151) | **tool ready** (`experiments/G3_env/screen/`, verified on 3 seeds); no block screened; no trainer reads the list (D8) |
| Q-10 | Discordance pilot → bank sizes N_H, N_N by the §3.2 power rule | not started; `PROPOSAL` (update 3): the paired counts of the policy that receives P-155's "go", with the §3.2 upper-bound rule; pilot 1 is not usable (b = 0, c = 12–17) |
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
7. **Budget:** 1×10⁵ or 2×10⁵ transitions per run (P-151) is small for PPO (literature §1.4), and PPO's settings are
   standard, untuned values (no PPO pilot, §7 Q-9); a B3 deficit at this budget does not show PPO cannot learn the task.
   The budget is chosen after seeing the SAC pilot's learning curve (§0.1).
8. **Matched transitions, not matched information:** SAC receives the B0 prefill outside its learning budget, and PPO's
   budget is SAC's plus the prefill size (`PROPOSAL`, §2.3; **code:** `train.py --ppo-match total`), so both simulate the
   same number of transitions; PPO cannot use the B0 data, and gradient updates are not matched.
9. **Sensor model:** no latency, bias drift or bandwidth limit; no policy computation delay; F/T force noise assumed;
   G2's guard noise is one stream restarted every episode, so false-stop risk is correlated across episodes.
10. **Determinism:** bit-reproducibility holds for the pinned versions, the fixed thread count and the CPU used; SB3
    does not guarantee it across PyTorch releases or platforms (dependency report pitfall 4).
11. **Success is G2's classification** of the whole 3-move trial: an episode that achieves the turns but fails a G2
    tolerance (e.g. core rotation 2.09° in total, seed 50010 in P-150) is a failure, and one failed move fails the
    episode. The pre-t0 limits count only through the start screening (Q6 resolved in effect by P-148 (1)).
12. **Fixed schedule:** timing and grip force are not learned (D2); "faster" or "gentler" grip is out of scope.
13. **J7 bound:** ±1.5° (P-148 (3)), set to stay under G2's 2° stall rule, not by a bound pilot.
14. **No curriculum** (if the §2.3 `PROPOSAL` is approved): a departure from the master specification §8, recorded as
    such.
15. **Reward weights not tuned** (if the §1.2 `PROPOSAL` is approved): the env spec's starting weights are used as
    frozen values; a different weighting might learn faster or slower.
16. **Configuration chosen after two unscored pilots** (update 3): the release tail, the exploration and critic-first
    settings, the critic context, the per-move verdict, the budget and the seed count are chosen from pilot 1's
    failure, diagnostics X1–X4 and pilot 2, all on the pilot seeds 50000–50039 and the `pilot_train` block. The scored
    banks are untouched, but the configuration is tuned to the pilot distribution, with one learner seed; the scored
    seeds may behave differently.
17. **Release is not learned** (if a release-safe tail is adopted, P-154 A): the residual is zero from the open
    command (or faded over P6), so G3 tests a residual on closing, pre-roll hold and roll only; failures that start in
    release are B0's.
18. **The first pilot trained on a wrong U2 reward** (the layer-angle wrap, P-156): pilot 1's learning curve and its
    U2 failures are not evidence about the corrected task; they are disclosed, not reused.

## 9. Placeholder index (update 2)
**Decided before update 2 (filled in update 1):** Q2 J7 bound ±1.5° (P-148 (3)); Q5 3 moves per episode (P-148 (2));
Q6 exact G2 success, in effect (P-148 (1)); the stress distribution S (P-148 (1)); the pins (P-149); the D24
follow-up citation (`7b5b10c`); the B0 rate in the episode format (P-150); the budget procedure (P-151: pilot first,
then the user chooses 1×10⁵ or 2×10⁵); pre-screened, shared training starts (P-151); the G3 development seed blocks
(as coded).

**The 56 placeholders of update 1, in document order.** State: **FILLED** (a labelled `PROPOSAL`, or the `DECISION`
that fixes it; the user still approves every `PROPOSAL`), **OPEN — pilot** (waits for the SAC pilot, P-151), **OPEN —
Dn** (code vs document or decision, §11).

| # | Where | Item | State | Value or owner / evidence |
|---|---|---|---|---|
| 1 | status block | runner location | FILLED | `PROPOSAL` `experiments/E9_scored_g3/run.py` |
| 2 | §0.1 | SAC pilot disclosure | OPEN — pilot | main session records, user reviews; the pilot's committed outputs |
| 3 | §0.7 | σ_F and gravity compensation (Q7) | FILLED | `PROPOSAL` 0.1 N, tare only (as code) |
| 4 | §1.2 | start-screening rule | OPEN — D1 | recommendation: every G2 start rule (the code) |
| 5 | §1.2 | axis bound box or disk (Q3) | FILLED | `PROPOSAL` box (as code) |
| 6 | §1.2 | run-time substitution (Q12) | FILLED | `PROPOSAL` as implemented |
| 7 | §1.2 | hold or interpolation (Q4) | FILLED | `DECISION` P-146 D2: zero-order hold |
| 8 | §1.2 | window (Q1) | FILLED | `PROPOSAL` P3–P6, P7 hold, P8 cosine (as code) |
| 9 | §1.2 | arm A in the actor (Q9) | FILLED | `PROPOSAL` included (as code) |
| 10 | §1.2 | reward weights (Q8) | FILLED | `PROPOSAL` the env spec's weights, frozen as the pilot uses them; Q-8 becomes a check |
| 11 | §1.2 | termination asymmetry (Q14) | FILLED | `PROPOSAL` as implemented; T1/T2 → D5, T9 → D6 |
| 12 | §2.1 S1 | prefill inside or outside the budget | FILLED | `PROPOSAL` outside SAC's; PPO budget = SAC's + prefill |
| 13 | §2.1 S1 | prefill size and sharing | OPEN — D3 | recommendation: P-146 D4's ~20k, generated once, shared |
| 14 | §2.2 | B1 form (Q13) | FILLED | `PROPOSAL` i.i.d. per decision (as code) |
| 15 | §2.2 | ablation arm "B0 via subclass" | FILLED | `PROPOSAL` identity check only, not an arm |
| 16 | §2.3 | number of environments | FILLED | `PROPOSAL` 8 |
| 17 | §2.3 | per-run budget | OPEN — pilot | user; the pilot's learning curve and throughput |
| 18 | §2.3 | learner seeds 3 or 5 | OPEN — pilot (budget-driven) | user; the cap at the chosen budget; `PROPOSAL` 3 |
| 19 | §2.3 | curriculum | FILLED | `PROPOSAL` none; departs from master spec §8, needs explicit approval (§12) |
| 20 | §2.3 | learner torch threads | OPEN — D9 | recommendation: 2 (the pilot's), if Q-11 passes at 2 |
| 21 | §2.3 SAC | `actor_log_std_bias` | OPEN — pilot | user; entropy trace, saturation, early success |
| 22 | §2.3 SAC | UTD | OPEN — pilot | user; learning curve, learner time per step |
| 23 | §2.3 SAC | prefill inside or outside (table) | FILLED | as #12 |
| 24 | §2.3 PPO | value LayerNorm | FILLED | `PROPOSAL` on |
| 25 | §2.3 PPO | `log_std_init` | FILLED (rule) | `PROPOSAL` = SAC's frozen log-std bias (value follows #21) |
| 26 | §2.3 PPO | n_steps, batch, epochs, clip, λ, lr | FILLED | `PROPOSAL` `train.py`'s standard values, untuned |
| 27 | §2.4 | bank move design | OPEN — D14 | recommendation: seed-drawn sequences (the code) |
| 28 | §2.5 | evaluation never early (Q14) | FILLED | `PROPOSAL` as implemented |
| 29 | §2.6 | per-seed budget | OPEN — pilot | as #17 |
| 30 | §2.6 | compute cap | OPEN — pilot | user; rule proposed (plan fits 80 % of the cap) |
| 31 | §3.1 | SAC seeds + 3, 4 | OPEN — pilot (budget-driven) | as #18 |
| 32 | §3.1 | PPO seeds + 3, 4 | OPEN — pilot (budget-driven) | as #18 |
| 33 | §3.2 | N_H | OPEN — pilot | user; the discordance pilot Q-10 (needs the SAC pilot's checkpoint); rule and provisional `PROPOSAL` 120 |
| 34 | §3.2 | N_N | FILLED | `PROPOSAL` 60 |
| 35 | §3.2 | B1 on G3-N | FILLED | `PROPOSAL` no |
| 36 | §3.2 | N_V | FILLED | `PROPOSAL` 24 |
| 37 | §3.2 | G3-X | FILLED | `PROPOSAL` not included |
| 38 | §3.2 | power target | FILLED | `PROPOSAL` 0.8 for the all-seeds rule |
| 39 | §3.2 | minimum improvement | FILLED | `PROPOSAL` +15 percentage points |
| 40 | §3.3 | seed blocks (Q11) | FILLED | `PROPOSAL` the §3.3 table; evaluation blocks 40000–43099 new and non-overlapping |
| 41 | §4.3 | energy reported, not rewarded (Q8) | FILLED | `PROPOSAL` reported only |
| 42 | §4.4 | paired interval | FILLED | `PROPOSAL` exact Clopper–Pearson on b/(b + c) |
| 43 | §4.4 | no-harm rule | FILLED | `PROPOSAL` zero tolerance |
| 44 | §4.4 | equivalence margin δ | FILLED | `PROPOSAL` no equivalence claim |
| 45 | §4.4 | stratum tests | FILLED | `PROPOSAL` descriptive only |
| 46 | §4.4 | sequential test | FILLED | `PROPOSAL` no |
| 47 | §4.5 | A3 factor | FILLED | `PROPOSAL` 1.5 × B0's bank maximum |
| 48 | §4.5 | A8 saturation fraction | FILLED | `PROPOSAL` 50 % of window decisions |
| 49 | §6.1 | command names and layout | FILLED | `PROPOSAL` G2 pattern, `E9_scored_g3/` |
| 50 | §6.3 | training resume policy | FILLED | `PROPOSAL` (b) resume, at most 3 per run |
| 51 | §6.4 | void-episode cap | FILLED | `PROPOSAL` 1 % of started episodes |
| 52 | §6.6 | B0 identity count | FILLED | `PROPOSAL` 6 (first 6 screened G3-H seeds) |
| 53 | §6.6 | evaluation determinism count | FILLED | `PROPOSAL` 2 per arm and bank, positions from `[7, 3]` |
| 54 | §6.7 | free-memory floor | OPEN — pilot | rule `PROPOSAL` max(2.0 GB, 1.5 × the pilot's peak); number from the pilot |
| 55 | §7 Q-9 | PPO pilot | FILLED | `PROPOSAL` no hyperparameter pilot; one G3 smoke run |
| 56 | §8 item 8 | prefill inside or outside (limitation) | FILLED | as #12 |

**Totals:** 41 FILLED (40 `PROPOSAL`s, 1 by `DECISION` P-146 D2); 11 OPEN — pilot (#2, 17, 18, 21, 22, 29, 30, 31, 32,
33, 54); 4 OPEN — discrepancy (#4 D1, #13 D3, #20 D9, #27 D14).

**Added by update 2:** one new `[OPEN — pilot]`, the discount γ (§2.3; also discrepancy D11), which update 1 stated as
0.99 although both trainers now default to 0.995; and `[OPEN — Dn]` markers beside text that update 1 already described
(D4, D5, D6, D7, D8, D10, D12, D13), so each code-vs-document difference points to §11.

**Update 3 (state changes; the table above keeps update 2's states as history):**
- #2 (§0.1 pilot disclosure): pilot 1 **FILLED** (§0.1, numbers from the two summaries); a new **OPEN — pilot 2** for
  pilot 2's disclosure.
- #8 (window, Q1): update 2's `PROPOSAL` (`spec`) **withdrawn**; P-154 amends D2 to a release-safe tail; which tail
  is **OPEN — pilot 2 / D17**.
- #10 (reward weights, Q8): **FILLED (revised)**: `PROPOSAL` weights as pilot 2 uses them, with the P-156 angle.
- #17, 29 (budget), #18, 31, 32 (seeds 3, 4), #21 (log-std), #22 (UTD), #30 (cap), #33 (N_H), #54 (memory floor), and
  γ: still open, now **OPEN — pilot 2** (P-154 deferred them; P-155 gates the budget).
- #33 (N_H): the discordance pilot is `PROPOSAL` pilot 2's go policy with the §3.2 upper-bound rule.
- New **OPEN — pilot 2** items (§2.3a): entropy coefficient / target entropy, actor delay K and burn-in N, pre-fill
  noise S (D21), per-move verdict on/off and its definition (D19), critic context on/off (D13), C2 and C4/C5 (gated
  by X3 / X2, running).
- New `PROPOSAL`s: the P-155 counting gaps (§4.4: unscored pilot episode = failure; final policy only); the separation
  rules of §4.4; the flag-mismatch rule (D20); richer evaluation records (§2.3a).
- **Totals (update 3), the 56 update-1 placeholders:** 40 FILLED (#8 re-opened; #10 revised, still filled);
  12 OPEN — pilot 2 (update 2's 11, with #2 now open for pilot 2's part only, plus #8); 4 OPEN — discrepancy
  (unchanged: #4 D1, #13 D3, #20 D9, #27 D14). Not counted in the 56: update 2's γ and the §2.3a items above.

## 10. Inconsistencies found among the input documents (for the user and the reviewers)
Status as of skeleton update 1: **RESOLVED** (how), **OPEN**, or **CHANGED** (the question now has a different form).
**Update 2:** the code-vs-document items are now the rows of §11 (D1–D16), with a recommendation each; new
contradictions among the documents are in §12. The update-2 status is given at the end of each item below.
**Update 3:** item 15 (D25 magnet callback) is **RESOLVED** by P-153 (merged `ddfb228`); items 13 and 21 change
form with the pilot-2 package (§11 status table: D3, D12); the others are unchanged.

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
   revision 2 §3.2). *Update 2:* §11 D4.
8. **RESOLVED (P-148 (2), P-150).** **D24 format vs G3 format:** D24's failure rates come from 3-move sequences with the
   failures in the second and third moves; G3 episodes are one move (unless Q5 changes it). B0's rate must be
   re-measured in the G3 format (Q-6). *Now:* G3 episodes are 3 moves (P-148 (2)); B0 measured in that format, 27 %
   (P-150), with failures also in move 1.
9. **RESOLVED (P-148 (1)).** **Offsets and Q6:** D24 shows offsets fail only G2's start rule, so they give a residual no
   room; Q6 matters only if the user still wants offsets in S. *Now:* S has no deliberate offsets; success is exact G2
   success.
10. **OPEN (sharper after P-150).** **PPO status:** VALIDATION_PLAN G3 and RS §7 call PPO optional ("if resource budget
    permits"); P-146 D5 includes it. The decision governs; if the compute cap cannot fit it, the user drops it before
    the freeze. P-150 puts 3 SAC + 3 PPO seeds at 2×10⁵ at about 6 days; no PPO trainer exists. *Update 2:* a PPO
    trainer exists (`train.py`, `2f235cd`); at 1×10⁵ the 6 runs take about 2.6 days (§2.6); still OPEN until the cap.
11. **OPEN.** **Curriculum:** the Phase 3 plan (task 4) and RS §5 describe a curriculum; the design and env spec train
    directly on S. A decision is needed. *Update 2:* `PROPOSAL` none (§2.3); it departs from master specification §8
    (§12 item 1).
12. **OPEN (unchanged; the code follows the env spec).** **RS §3 vs the env spec:** RS §3 lists a "current face angle
    estimate" in the observation and terminations on slip and excess force; the env spec keeps the angle critic-only
    (D3) and does not terminate on mid-move slip (G2 judges it at the move's end). RS §3's task is a 90° turn; G3
    includes U2 (180°) and now 3 moves per episode.
13. **CHANGED.** **Prefill nesting:** env spec §7 places the prefill block 190000–190999 inside the training block
    100000–199999. Harmless at about 3,000 episodes per run, but §3.3 adds a guard so the training sequence cannot
    reach it. *Now:* about 930 episodes per 2×10⁵ run, so nesting is harmless; but the pilot trainer does not use a
    prefill block at all (it pre-fills from its own training sequence, 10k by default vs D4's about 20k). Decision
    needed (§2.1 S1). *Update 2:* §11 D3 (a decision-vs-code difference, P-146 D4).

**Added in skeleton update 1 (code vs documents and decisions; for the user or the main session):**

14. **OPEN.** **Start-screening rule:** P-148 (1) names G2's cubie-penetration rule; the code screens every G2 start
    rule (judged contacts, penetration, stand-drop shift, t0 offset). Some of P-150's void starts are t0 offsets of
    3.03–3.04 mm, which the literal P-148 rule would not screen (§1.2). *Update 2:* §11 D1.
15. **RESOLVED (update 3, P-153).** **D25 magnet callback:** decided for G3 (P-148 (4)); not wired into the G3 code (§0.7, Q-4). *Update 2:* §11 D7. *Update 3:* wired in, default on, merged `ddfb228`.
16. **OPEN.** **P-151 pre-screened training starts:** decided; `train_sac.py` screens online instead (§2.3, Q-9b). *Update 2:* the screener exists, no block screened, no
    trainer reads its list; §11 D8.
17. **OPEN.** **Random streams:** the code uses `[5, seed]` (misalignment) and `[6, seed]` (moves), not the env spec's
    `[3, seed, 0]` and `[3, seed, 3]`. Harmless (`INFERENCE`), but this document now names the code's streams (§2.4). *Update 2:* §11 D10.
18. **OPEN.** **Bank design:** 3-move sequences drawn from the seed replace "every start crossed with all three moves"
    (§2.4). *Update 2:* §11 D14.
19. **OPEN.** **Termination details:** T1/T2 end through G2's failing record (no early `invalid` termination); T9 not
    implemented (env spec revision 2 §5.3; §6.4). *Update 2:* §11 D5, D6.
20. **OPEN.** **Learner threads:** the pilot trainer uses 2 learner threads; §2.3 proposes 1 (or a fixed k). The pilot's
    determinism and throughput refer to its own setting. *Update 2:* `train.py` also defaults to 2; §11 D9.
21. **OPEN (minor).** **Reward details:** move 1's shaping starts at its first decision while moves 2–3 start at the move
    start; the smoothness penalty crosses move boundaries although the actor's previous-action field resets per move
    (env spec revision 2 §5.1). *Update 2:* §11 D12.
22. **OPEN (minor, P-150 wording).** P-150 says every B0 failure was a core rotation > 2° "in a move"; the summary
    shows seed 50010 failing only the trial-level total core rotation (2.09°). Eight of nine failures include a per-move
    core-rotation failure (§0.3). The DECISION_LOG and `experiments/G3_env/b0_rate/README.md` were not edited here. *Update 2:* the b0_rate README
    was corrected in `c819ba6` ("true for 8 of 9"); P-150's wording in DECISION_LOG stands as recorded.
23. **OPEN (stale files, not edited here).** `experiments/G3_env/residual/README.md` (29800–29999, ±3° J7, 3-field
    critic, "no Gymnasium wrapper"); `experiments/G3_env/env/README.md` line 4 ("worker thread"; the code uses a child
    process); the docstring of `tests/test_g3_residual.py` ("full 3 deg bound"). *Update 2:* `c819ba6` updated the
    env README (child process) and the test docstring (1.5°), and added an update note at the top of the residual README;
    the residual README's body still describes 29800–29999, the 3-field critic subset and "no Gymnasium wrapper" as
    history. `PHASE_3_G3_ENV_SPEC.md` cites `f0c6c0c` for `g3_env.py` (§12 item 3).

## 11. Discrepancies requiring user decision (update 2)
Each row gives the document or decision version, the code version (`FACT`, cited), and a recommendation (`PROPOSAL`).
Nothing here is adopted by being listed. A row marked "decision" needs a DECISION_LOG entry because the code departs
from a recorded decision, not only from a draft.

| ID | Item | Document / decision says | Code does | Recommendation (`PROPOSAL`) |
|---|---|---|---|---|
| **D1** (decision) | Start-screening rule | P-148 (1): screen starts that "already violate G2's **cubie-penetration** rule before arm B acts" | `_checks` screens **every** G2 start rule: start-sequence judged contacts (incl. cubie penetration > 0.5 mm) and the pre-t0 limits (stand-drop shift > 1 mm, t0 offset > 3 mm, missing measurement) (`g3_env.py:79-84`, `:324-329`); the screener applies the same rule. Some of P-150's 7 voids are t0 offsets of 3.03–3.04 mm, which P-148's literal rule would keep | **Adopt the code's wider rule** and record it as a clarification of P-148 (1). A start that fails any G2 start rule fails G2's classification whatever the policy does (the residual is 0 until the first window), so keeping it adds only concordant failures to every arm and makes "success = exact G2 success" false for those starts (env spec §6, Q6) |
| **D2** | Void starts in the banks | env spec revision 1 §5.3: a pre-window failure is a failure for **every** arm (a concordant pair) | void in both modes; eval mode raises `VoidStart` for an explicit seed (`g3_env.py:324-329`); this document (§2.4) excludes void starts from every bank and fills banks in seed order | **Exclude** (this document's rule), which applies P-148's "screened out and redrawn" to the banks; pairing is kept because screening is policy-independent. Already reflected in env spec revision 2; listed for completeness |
| **D3** (decision) | Prefill size and sharing | P-146 D4: "about 20k B0 transitions pre-filled"; env spec §7 and update 1: generated **once** from a separate block 190000–190999 and shared by every SAC run | both trainers pre-fill **10k** by default, **per run**, from the first seeds of the run's own training sequence (`train_sac.py:47`, `:102-111`; `train.py` `prefill_steps`, default `prefill=10_000`); `train.py` abandons the prefill's unfinished episodes and keeps their partial transitions | **Follow P-146 D4: about 20k (≈ 93 episodes), generated once from screened seeds of the prefill block, stored as a hashed artifact and loaded by every SAC run.** Cost about 2 h once (20k / 2.65 decisions/s). Needs a trainer change (load a stored buffer). Disclose the pilot's 10k per-run prefill as a pilot-only deviation. If the user prefers to keep 10k per run (matching the pilot's evidence), P-146 D4 must be amended in DECISION_LOG |
| **D4** | Non-finite action at evaluation | this document §2.5: a **failure** of that arm's episode (reason `nonfinite_action`), and an A1 audit trigger; env spec §3.2: raises and **voids** the episode | `np.clip` passes NaN (`g3_env.py:342`); the hook raises `G3ActionError`, the child reports a harness error (`g3_env.py:122-124`), the episode is truncated and void (`g3_env.py:376-377`) in both modes; `eval_policy.py` counts it neither as scored, void nor error (`eval_policy.py:79-82`) | **Failure at evaluation, void in training.** A void at evaluation would let a diverged policy remove its worst episodes from the paired comparison. The scored evaluator must check every action in the parent before sending it; on a non-finite action it stops the episode and records it as a failure of that arm with reason `nonfinite_action` (the outcome is fixed, so no further physics is needed), and runs A1 on that policy. B0 and B1 cannot produce one |
| **D5** | T1/T2 (edit-audit, numerical failure) | env spec §5.3: early termination with R_end = −5 and an `invalid` flag | `TA.run` catches both inside G2; the child returns G2's failing record; the episode ends at its natural end with −5, no `invalid` flag; the reason is in `fail_reasons` (env spec revision 2 §5.3) | **Accept the code's behaviour** (the outcome, −5 and a G2 failure, is the same, and it uses G2's own classification), and add an `invalid` tag derived from `fail_reasons` to the training episode log so T1/T2 events are counted and reported (any T1 in a scored record is investigated, as G2) |
| **D6** | T9 wall-clock watchdog | env spec §5.3 and §6.4 here: an episode over 5× the measured median is void in training and an interruption in evaluation | not implemented; only the 30 s wait in `_Episode.stop()` exists (`g3_env.py` docstring line 35; env spec revision 2 §5.3) | **Implement before the freeze**, in the trainer (void) and in the evaluator (interruption), with the median taken from the pilot's measured episode times; add T9 to the T-all test |
| **D7** (decision) | D25 NumPy magnet callback | P-148 (4): adopted for G3, with its equivalence tests | no file under `experiments/G3_env/` imports `experiments/D25_magnet_speedup/fast_magnets.py`; G3 runs G2's own magnet code (env spec revision 2 §0) | **Either wire it in before any scored block is screened** (D25 reports bit-identity on 600 poses and full trajectories and about 1.2× per step, `experiments/D25_magnet_speedup/README.md` §3.2), then re-run the B0 identity tests and screen with the final code (the screened lists are tied to `code_sha256`); **or ask the user to amend P-148 (4)** and keep G2's frozen magnet code. Recommendation: wire it in only if the 1.2× gain matters for the cap; otherwise amend P-148 (4), which removes a code change and an equivalence argument from the frozen set |
| **D8** (decision) | Pre-screened training starts | P-151: training starts are pre-screened offline once; every run uses the same screened sequence | the screener exists (`experiments/G3_env/screen/`, verified on 3 seeds) but no block is screened, and both trainers give environment i the raw seeds `lo + i, lo + i + n, …` and screen online (`train_sac.py:31-40`; `train_envs.build_g3_env`) | **Implement before the freeze:** screen the scored training block (about 1,500 seeds for 2×10⁵, fewer for 1×10⁵; 6–13 h on 8 processes, screen README "Cost"), the prefill block and the banks with the final code; make the trainer read `load_valid_seeds` (environment i takes `valid[i::8]`); record the list's SHA-256 and the commit in each run's config and in the manifest |
| **D9** | Learner torch threads | update 1 §2.3: `torch.set_num_threads(1)` in the learner, or a fixed k if throughput favours it; `MKL_NUM_THREADS=1` | **2** learner threads (`train_sac.py:69`; `train.py --torch-threads` default 2); 1 in workers and children (`OMP_NUM_THREADS=1`); `MKL_NUM_THREADS` not set | **Fix k = 2 for every scored run** (the pilot's setting, so its throughput is the budget's evidence), set and record `MKL_NUM_THREADS=1`, and require the §7 Q-11 training-determinism test to pass at 2 threads; if it fails, use 1 and re-measure throughput before the freeze |
| **D10** | Random streams | env spec revision 1 §2.1: `[3, seed, 0]` (stress) and `[3, seed, 3]` (moves) | `[5, seed]` and `[6, seed]` (`g3_env.py:228-231`); `[3, seed, 1]` and `[3, seed, 2]` as proposed | **Adopt the code's streams** (harmless: list entropy cannot equal an integer seed or the other lists, `INFERENCE`); this document names them |
| **D11** | Discount γ | env spec §2.3 and update 1 §2.3: γ = 0.99 | γ = 0.995 default in both trainers since `c819ba6` (no decision ID; `train_sac.py:53-55`) | **Pilot-dependent:** confirm 0.995 from the pilot unless its critic diverges; record the choice in DECISION_LOG (§2.3 `[OPEN — pilot]`) |
| **D12** | Reward details | env spec §5.1: potentials start at 0 at each move start; the smoothness penalty uses the previous action the actor sees | move 1's reference potential is the value at its first decision, moves 2–3 start at 0; the smoothness penalty crosses move boundaries although the actor's previous-action field resets each move (env spec revision 2 §5.1) | **Accept as implemented and document** (both are small and policy-independent or nearly so); changing the reward after the pilot would make the pilot's evidence refer to a different reward |
| **D13** | Critic observation | env spec revision 1 §4.2: 29-D | 22-D, unclipped (`g3_env.py:64-67`) | **Accept 22-D** (the pilot trains with it); env spec revision 2 already describes it |
| **D14** | Bank design | env spec revision 1 §2.1: balanced banks, each start crossed with all three moves | the 3-move sequence is drawn from the seed in every mode (`g3_env.py:231`) | **Accept seed-drawn sequences:** they match the training distribution, keep pairing by seed, and cost one episode per start (crossing would triple S3); report the move mix per bank and the descriptive per-move strata (§4.4) |
| **D15** (minor) | Resume bookkeeping | update 1 §6.3: "the discarded transitions are logged" | `train.py` keeps an abandoned episode's transitions in SAC's buffer and lists the episode in `resume_log.jsonl` / `state.json`; a PPO pause by signal mid-rollout discards the partial rollout and subtracts its timesteps (`experiments/G3_env/train/README.md` "Limitations") | **Accept `train.py`'s semantics** and state them as written in §6.3 |
| **D16** (minor) | Output names | §6.2: `ckpt_{25k,50k,100k,200k}.zip`, `episodes.jsonl`, `learner.csv` | `checkpoints/{algo}_{N}_steps.zip`, `final_model.zip`, `episodes.csv`, `sb3_log/seg_NNN/progress.csv`, `resume/`, `resume_log.jsonl` (`experiments/G3_env/train/README.md`) | **The runner adopts `train.py`'s names** and lists them in the manifest; §6.2 is reworded at the code review |

### 11.1 Update-3 status of D1–D16 (after P-153, P-154, P-155 and the `g3-pilot2` code)
"Pilot-2 code" = the uncommitted changes on branch `g3-pilot2` as listed in its `experiments/G3_env/PILOT2_CHANGES.md`
(read only; `FACT` that the list says so, not a review of the code).

| ID | Update-3 status | What changed / why it remains |
|---|---|---|
| D1 | **OPEN** (unchanged) | not addressed by P-153–P-155 or the pilot-2 code |
| D2 | **OPEN** (approval only; unchanged) | pilot 1's analysis already excludes void starts in both arms, as recommended |
| D3 | **OPEN, widened** | size and sharing unchanged (pilot 2 keeps "same seeds" as pilot 1, P-154, i.e. a per-run 10k pre-fill from its own sequence); P-154 C3 adds the pre-fill **content** → split out as D21 |
| D4 | **OPEN** (unchanged) | the pilot-2 code keeps the void path for a non-finite action; see also §4.4 gap (a) for pilot 2 |
| D5 | **OPEN** (unchanged) | the per-move verdict (D19) adds an early end in training but does not change T1/T2 handling; the hook's flags make a T1/T2 tag easier to derive |
| D6 | **OPEN** (unchanged) | no watchdog in the pilot-2 code |
| D7 | **RESOLVED (P-153)** | wired in (`g3_magnets.py`, `FAST_MAGNETS = True`), tests `tests/test_g3_magnets.py`, merged `ddfb228`. Remaining (`PROPOSAL`): list `g3_magnets.py` and `tests/test_g3_magnets.py` in the frozen paths (§6.5's "if D7 keeps it" is now "it is kept"); P-153's bit-identity holds for the recorded machine and library versions, which §4.6 already checks |
| D8 | **OPEN** (unchanged) | the pilot-2 trainers still give environment i the raw seeds of the block and screen online |
| D9 | **OPEN** (unchanged) | the pilot-2 code keeps 2 learner threads |
| D10 | **OPEN** (accept; one stream added) | the pilot-2 pre-fill noise uses list stream `[9, seed, vector step]`; its first element differs from every other G3 list stream (`[3, …]`, `[5, …]`, `[6, …]`, `[7, 3]`), so no collision (`INFERENCE`) |
| D11 | **OPEN — pilot 2** | P-154 defers γ / n-step (option D3); pilot 2 is expected to keep 0.995 |
| D12 | **CHANGED** | the reward itself changes: U2 progress with the P-156 angle, and the per-move −5 in training (P-154 D2). The two minor details of D12 are not in `PILOT2_CHANGES.md`'s list (`INFERENCE`: unchanged); the recommendation "accept as implemented" now refers to the reward pilot 2 trains with |
| D13 | **CHANGED** | with P-154 D1 the critic is 31-D (22 + 9 context fields); revision 1's 29-D and revision 2's 22-D are both superseded if pilot 2 uses the context. `PROPOSAL`: freeze the critic pilot 2 trains with, and revise env spec §4.2 |
| D14 | **OPEN** (unchanged) | |
| D15 | **OPEN** (unchanged) | the pilot-2 pre-fill noise stream is stateless, so a resumed pre-fill draws the same actions (`PILOT2_CHANGES.md` item 5b); a pre-pilot-2 `train.py` run resumes with the new options at their defaults (item 7) |
| D16 | **OPEN** (unchanged; more fields) | the pilot-2 evaluator adds actions, G2's `per_move` block, trial totals and hook flags to each `ep_*.json` (item 6); the runner adopts these names too |

### 11.2 New discrepancies (update 3)
| ID | Item | Document / decision says | Code does | Recommendation (`PROPOSAL`) |
|---|---|---|---|---|
| **D17** (decision) | Release tail | P-146 D2: residual held in P7, cosine to 0 over P8 (`tail="spec"`); P-154 (option A) amends it: zero residual in P7–P8, value fixed before pilot 2's launch | main and `g3-pilot2`: default `spec`; options `zero` (0 from the open command) and `p6ramp` (cosine to 0 over the P6 hold, 0 from the open command) (`residual_arm.py:88`, `:296-301`) | **`p6ramp`**, because it is the matrix's option A as written ("ramps to 0 during P6 (still gripping); exactly 0 in P7–P8") and avoids a step in the setpoint at the open command, **unless X3 (running) shows `zero` breaks fewer B0 passes**; record the chosen tail in DECISION_LOG as the value of P-154's amendment of P-146 D2 and revise env spec §2.2/§3.5 |
| **D18** (decision pending) | U2 layer angle | env spec §4.2 / §5.1: layer angle and U2 progress P = 1 − \|−180 − φ\|/180; X1_X4_REPORT §1: the plain mean of per-cubie `atan2` angles wraps at −180° (45° per cubie) | main: plain mean (`residual_arm.privileged_observation`), used by pilot 1; `g3-pilot2`: circular mean, always on (item 0), uncommitted | **Record P-156 and merge the fix before pilot 2**, with the report's synthetic test (per-cubie −179.5° / −180.5° → P within 0.01 of 1) through the environment's unwrapping; revise env spec §4.2/§5.1; disclose that pilot 1 trained on the wrapped reward (§8 item 18). G2 verdicts are unaffected (report §1) |
| **D19** | Per-move verdict definition | P-154: end the training episode "when a move fails G2's per-move checks" (the request behind the code says `ok_all`) | `g2_move_ok` = all `ok_*` **and** no guard stop **and** per-move core slip ≤ 1 mm (the per-move part of `trials._seq_reasons`) (`PILOT2_CHANGES.md` "Notes and deviations") | **Adopt `g2_move_ok`**: it ends exactly the episodes G2's sequence classification will fail, no more, no fewer; `ok_all` alone would let a 1.2 mm slip continue although failure is certain. Record as a clarification of P-154 |
| **D20** | Hook-flag vs record mismatch | no document rule (new mechanism) | training: harness error → void, truncated, no ±5; evaluation: kept and flagged `info["harness_flag_mismatch"]` (items 1b, 6) | **Training as coded, counted in §6.4's 1 % void cap. Evaluation:** success stays G2's record, recomputed by the verdict (§4.1), so a mismatch does not change an outcome; every mismatch in a scored record is listed and triggers an engineering review; any mismatch in the pre-freeze smoke runs (Q-12) blocks the freeze |
| **D21** (decision) | Pre-fill content | P-146 D4: "about 20k **B0** transitions" (zero residual) | `g3-pilot2`: `--prefill-sigma S`, B0 + tanh(N(0, S²)) per component, executed action stored bit for bit; S = 0 is exact B0 (item 5b); P-154 C3 approves the idea | If pilot 2 uses S > 0 and gets a "go", **amend P-146 D4's content in DECISION_LOG together with D3** (size, sharing); the shared pre-fill artifact (§2.1 S1) then stores the executed actions and the stream `[9, …]` |

**Code gaps that are not disagreements** (each must be closed before the freeze; §7 Q-4): an evaluator path for B0 through
G2's unmodified `TwoArm`, for B1, and for the no-harm bank's unmodified G2 start draw (§2.2); the evaluation blocks and
the per-bank guard in `SEED_BLOCKS` (§3.3); the SHA-256 check of each loaded policy zip (§2.5); E10 (second scene
refused) and the env-spec tests not yet implemented (env spec revision 2 §8); `experiments/G3_env/residual/README.md`
and the other stale texts of §10 item 23. *Update 3:* the pilot-2 code (P-156 fix, P-154 options and their tests) is
uncommitted on `g3-pilot2` and must be committed, reviewed and merged before pilot 2 is cited as evidence; the env spec
(revision 2) does not yet describe P-154's amendments or P-156 (`PILOT2_CHANGES.md` is its change list).

## 12. Contradictions among the documents found in update 2 (for the user and the reviewers)
1. **Master specification §8 vs the design:** §8 says "Start one RL-assisted **90° face turn**" and "Use curriculum
   (fixed pose → pose variation → friction/geometry variation → contact disturbances)". G3 episodes are three moves
   including U2 (P-148 (2)) and train without a curriculum (§2.3 `PROPOSAL`). P-148 (2) is a user decision; the
   curriculum is not decided (§10 item 11). Recommendation: record in DECISION_LOG that G3 departs from §8 on both
   points, or ask for a master-specification note (not edited here).
2. **Section reference:** the reward of the master specification is in **§8** ("Reward actual measured target-layer
   progress and verified completion; penalize slip, wrong-layer movement, excessive force, collision, time and numerical
   instability"); master specification §5.1 is "Independent logical puzzle model". The G3 reward is defined in env spec
   §5.1. `INFERENCE`: the G3 reward has no time term (timing is fixed, D2) and no collision term beyond G2's terminal
   contact checks; the master text lists "time" among the penalties. This is disclosed, not changed (env spec §5.1
   "Notes").
3. **P-152 vs update 1 and the env spec:** both cite `f0c6c0c` for `g3_env.py`; the file is committed only at `b57fc4d`,
   and P-150's 20 slow tests ran on a worker-thread version that is in no commit (P-152). This document's citations are
   corrected; `PHASE_3_G3_ENV_SPEC.md` still cites `f0c6c0c` and `ENV` line numbers of the uncommitted version (e.g.
   `ENV:328` for the clip, now `g3_env.py:342`; `ENV:325` for `max_void`, now `:339`) (not edited here).
4. **P-146 D4 vs the trainers:** D4 is a recorded decision ("about 20k B0 transitions pre-filled"); the trainers default
   to 10k (D3). Update 1 treated this as a design-vs-code difference; it is a decision-vs-code difference.
5. **P-146 D4 vs P-151 on seeds:** D4 fixes "2e5 steps x 3 seeds"; P-151 reopens only the budget. The seed count 3 is
   therefore a decision; seeds 3 and 4 were only in the design's proposal text ("5 if affordable"). This document
   follows that reading (§2.3).
6. **Update 1 vs the code on PPO:** update 1 said "no PPO trainer exists"; `train.py --algo ppo` exists since `2f235cd`
   (toy-environment tests only). Corrected in §2.3.
7. **Update 1 vs the code on γ:** update 1 gave γ 0.99 as the pilot's setting; the pilot trainer's default is 0.995 since
   `c819ba6`, a change with no DECISION_LOG entry (D11).
8. **`max_void` wording:** update 1 said "20 void starts in a row raise"; the loop allows `max_void + 1` = 21 attempts
   (`g3_env.py:307`, `:339`; the train README says 21). Corrected in §6.4.
9. **VALIDATION_PLAN G3 vs P-146 D5 on PPO** (unchanged from §10 item 10): "PPO optional" vs B3 included by decision.
   The decision governs.

**Added in update 3:**

10. **P-155's evidence line vs the diagnostics record.** P-155 cites, among "diagnostics X1-X4", that "exploration
    noise at sigma 0.37 alone breaks about half of B0's passes" and that "protecting the release removes all
    roll-backs". Those are X2 and X3 findings. `FACT`: no X2 or X3 record is committed (only
    `experiments/G3_env/diagnostics/X1_X4_REPORT.md` and its script exist, and its §4 lists the X2/X3 questions as not
    answerable from the records); the main session reports X2/X3 as still running. This document uses no X2/X3
    number. Recommendation: when X2/X3 are committed, check P-155's evidence sentence against them and, if it was
    preliminary, annotate it in DECISION_LOG (not edited here). The rule of P-155 itself does not depend on that
    sentence.
11. **P-155's go conditions overlap** (`INFERENCE`, arithmetic, §4.4): on 33 paired seeds "passes ≥ 24/33" and
    "B0 passes broken ≤ B0 failures fixed" are the same condition; P-155 does not say how an unscored pilot-2 episode
    counts, nor which checkpoint is judged. Not a contradiction; gaps with `PROPOSAL`s in §4.4.
12. **P-151 vs P-154/P-155 on the budget evidence.** P-151 chose the budget "from the pilot's learning curve"; P-154
    deferred that choice after pilot 1 and P-155 gates it on pilot 2's go. Superseded, not contradictory; §2.3 and §2.6
    follow P-154/P-155. The decision matrix §1's "about 25 h per 2e5-step seed" agrees with pilot 1's measured rate and
    supersedes update 2's P-150-based 21 h for training.
13. **P-155 "stop" vs VALIDATION_PLAN G3 and §4.6 here.** On "stop", P-155 lets the user accept B0 as G3's controller
    "with the RL result reported as negative". The only RL results at that point would be unscored single-seed pilots
    on development seeds; VALIDATION_PLAN G3 asks for a SAC residual "trained with seed/config/checkpoint/logging" and
    a "held-out evaluation", and §4.6 makes a VALID scored comparison the gate evidence. **Open for the user:** after a
    "stop", (a) run the scored comparison anyway with a fixed configuration (e.g. pilot 2's) to obtain an honest,
    pre-registered negative or null result; (b) close G3 without a scored result, which needs a DECISION_LOG entry on
    how the G3 gate is judged; or (c) redesign (a new pre-registration). `PROPOSAL`: (a) is the only route that meets
    VALIDATION_PLAN G3 as written ("not necessarily an RL win").
14. **Decision matrix §2 item 1 is stale:** it says `g3_env.py:116` hard-codes `tail="spec"`; since `c9e14a0`
    `G3Env(tail=)` selects it (`g3_env.py:209-211`). Not edited here.
15. **`residual_arm.py` docstring vs the code:** the module docstring still gives the J7 offset as
    "Dq7 = s * 3 deg * a[5]" (line 10); the bound is ±1.5° (`ROLL_BOUND_RAD`, line 67; `BOUNDS`, line 83; P-148 (3)).
    A stale comment like those of §10 item 23. Not edited here.
16. **P-153's re-run of the slow tests on the merged code:** P-153 says the slow environment tests "are re-run on the
    merged code"; no commit message after `ddfb228` records that re-run (`FACT`, `git log`); it may be recorded
    elsewhere. It is a prerequisite of Q-4 and Q-13 either way.
17. **P-154 "same seeds and evaluation as pilot 1" vs a pilot-2 critic of a different size:** pilot 1's evaluator
    builds a 22-D critic; `PILOT2_CHANGES.md` item 3b makes `eval_policy.py` detect the critic size of a saved model,
    so the "same evaluation" holds for the actor (whose 57-D input is unchanged). Consistent; noted so that a reviewer
    does not read the 31-D critic as a change of the evaluated policy's inputs (P-146 D3: the actor never sees the
    critic key).
