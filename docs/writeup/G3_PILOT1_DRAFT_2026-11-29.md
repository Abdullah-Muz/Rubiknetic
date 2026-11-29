# G3 pilot 1: a residual SAC policy on top of the G2 controller made it worse (negative result, UNSCORED)

> **DRAFT section for later inclusion in the write-up** (`docs/writeup/G1_G2_DRAFT.md` §8 is where G3 currently
> appears). Not for publication or circulation without the project owner's approval. Every number is taken from a
> committed file, cited inline; nothing here has been fact-checked independently yet. Written 2026-11-29 from the
> repository at commit `4b488f2`. **This is an unscored, single-seed pilot. It is not a G3 result and not a
> `VALIDATED_RESULT`.** The diagnostics X2 and X3 were still running when this was written; their section is a
> placeholder.

**Labels** (as in the project reports): `FACT` (from a committed record, file or the code), `INFERENCE` (a reading of
the records), `PROPOSAL` (not yet done or decided), `DECISION` (the user's, cited by its P-number).

---

### G3.1 What was attempted, and why

- **Baseline.** B0 is G2's validated classical controller: torque-level Cartesian impedance on arm B plus a J7 torque
  law, disclosed as an abstraction the real xArm cannot run (P-134; `experiments/PHASE_3_G3_DESIGN.md` §1). It passed
  128/128 scored G2 trials under G2's narrow start distribution, so a residual had no room to improve success there
  (design D1, `FACT`).
- **A harder task with room for RL** (`DECISION` P-148). Every face starts misaligned by U(−m, m) with
  m ~ U(3°, 6°) per episode; everything else is G2's draw. An episode is **3 U-family moves** (U, U′, U2, drawn from the
  seed). Starts that already break a G2 start rule before arm B acts are screened out as void
  (`experiments/PHASE_3_G3_ENV_SPEC.md` §2.1). Success is exactly G2's classification of the 3-move record (§6).
- **B0 in this format** (`FACT`, P-150; `experiments/G3_env/b0_rate/README.md`, pilot seeds 50000–50039): 33 scored
  episodes, **24 pass, 9 fail (27 %)**; 7 of 40 starts void. Every failure is excess core rotation (8 of 9 over the 2°
  per-move limit, one only over the 2° trial total). By bound m: 3–4° 6/6 pass, 4–5° 9/14, 5–6° 9/13.
- **What was learned** (`DECISION` P-146 D2–D4, P-148 (3); env spec §3–§5): a bounded **residual on arm B's
  setpoints**, never on torques: gripper-base position ±3 mm per axis, axis-direction tilt ±2° (two components), J7
  roll target ±1.5° (6-D action in [−1, 1]⁶). Zero residual reproduces B0 bit-identically (env spec §3.6). The policy
  acts at 20 Hz inside the grasp window P3–P6 (close, dwell, roll, hold), about 65 decisions per U/U′ move and 85 per
  U2, about 215 per episode (§2.2–§2.3). After the window the last action was **held through P7 (gripper opens) and
  ramped to zero over P8 (1 s roll-back with the gripper open)** (§3.5, `tail="spec"`). Asymmetric actor-critic
  (P-146 D3): the actor sees 57 robot-side signals (§4.1); the critic also sees privileged simulator fields, including
  the layer angle (22-D as implemented, §11 item 10).
- **Reward** (env spec §5.1; weights still placeholders): per-move potential differences of layer progress P, core
  slip, core rotation and drift (weights 1.0, 0.5, 0.5, 0.5), small F/T, action-size and smoothness penalties, and
  **one terminal ±5 from G2's verdict on the whole 3-move episode**. Training terminates early only when G2 failure
  is certain (§5.3).

### G3.2 Setup of pilot 1 (`FACT`; `experiments/G3_env/train/pilot1/config.json`, `experiments/G3_env/train/README.md`)

| Item | Value |
|---|---|
| Algorithm | Stable-Baselines3 2.9.2 SAC, CPU torch 2.15.0, gymnasium 1.4.0 (pinned, P-149); MuJoCo 4.0.1 |
| Budget | 50,000 learning steps after 10,000 zero-residual (B0) pre-fill transitions; 8 environments; one seed (0) |
| Training starts | block `pilot_train` (200000–209999), disjoint from the pilot evaluation seeds |
| SAC settings | net 256×256, critic LayerNorm, actor mean initialised at zero, log-std bias −1, lr 3e-4, batch 256, buffer 300k, γ 0.995, update-to-data ratio 1, `learning_starts` 0, automatic entropy |
| Magnets | G2's original callback throughout (P-153: the faster bit-identical callback was merged after the pilot) |
| Wall time | 29,216 s (about 8.1 h); 2.21 transitions/s while training, against 2.65 decisions/s for B0 alone at 8 environments (`analysis_sac50k/summary.md`; P-150) |
| Evaluation | the deterministic policy of the final (50k) model and of the 30k checkpoint, on the same 40 pilot seeds as B0; paired by seed; exact two-sided McNemar on discordant pairs |

Records were committed at `dec2685`. Two settings differ from the design text: the pre-fill was 10k transitions, not
P-146 D4's "about 20k", and γ was 0.995, not the env spec's proposed 0.99. Both are disclosed in the env spec (§11
item 7; §2.3) and the trainer README, but neither is a recorded decision (`FACT`).

### G3.3 Results (`FACT` unless marked; `analysis_sac50k/summary.md`, `analysis_sac30k/summary.md`)

**Training curve.** Training episodes use SAC's stochastic policy, so they mix learning with exploration noise.

| Phase | G2 pass (Wilson 95 %) | Mean return |
|---|---|---|
| Pre-fill, B0 (zero residual), 41 episodes | 32/41 = 78.0 % [63.3, 88.0] | 4.26 |
| Training, quarter 1 (0–12.5k steps) | 16/55 = 29.1 % [18.8, 42.1] | −2.7 |
| Quarter 2 | 13/60 = 21.7 % [13.1, 33.6] | −3.51 |
| Quarter 3 | 21/62 = 33.9 % [23.3, 46.3] | −2.0 |
| Quarter 4 (37.5k–50k) | 25/59 = 42.4 % [30.6, 55.1] | −1.02 |
| All training | 75/236 = 31.8 % [26.2, 38.0] | −2.3 |

- The entropy coefficient fell from 0.596 to 0.00175; 1 of 236 training episodes ended early (a guard stop); 33 void
  starts in training (seed gaps).
- `INFERENCE` (from the analysis): the pass-rate slope over training is +4.0 percentage points per 10k steps, 95 %
  interval [−0.2, +8.2], a crude fit on correlated 0/1 outcomes. At 50k steps the training rate had not returned to
  the B0 pre-fill rate.

**Paired deterministic evaluation against B0** (33 seeds scored in both arms; 7 void in both):

| Policy | Pass | Both pass | B0 fail → policy pass (b) | B0 pass → policy fail (c) | Both fail | McNemar p | Return, policy − B0 (mean) |
|---|---|---|---|---|---|---|---|
| B0 | 24/33 = 72.7 % [55.8, 84.9] | — | — | — | — | — | — |
| SAC 30k checkpoint | 12/33 = 36.4 % [22.2, 53.4] | 12 | **0** | 12 | 9 | 4.9e-4 | −5.29 |
| SAC 50k final | 7/33 = 21.2 % [10.7, 37.8] | 7 | **0** | 17 | 9 | 1.5e-5 | −6.56 |

- Neither policy fixed any B0 failure. On B0's 9 failing seeds both fail at the same first move with the same
  core-rotation check (`experiments/G3_env/diagnostics/X1_X4_REPORT.md` §2.3).
- The policies add failure modes B0 never showed: the layer **rolling back** after the turn, a **wrong final cube
  state** with a cubie misaligned by 13.1–44.1° at the end, and **guard stops** (4 in the 50k evaluation)
  (`analysis_*/summary.md`, discordant-seed tables; X1/X4 §2.2).
- The 50k model is worse than the 30k checkpoint: more training on this setup made the deterministic policy worse
  (`docs/research/G3_PILOT_DECISION_MATRIX_2026-11-29.md` §1).
- `INFERENCE`: one seed and 33 starts. The p-values describe this pilot only; they are not a pre-registered result.
  The direction, however, is unambiguous: 0 discordant pairs favour the policy.

### G3.4 What went wrong, and the evidence for each cause

Four causes are supported by the records and the code. They are not mutually exclusive, and the committed records
cannot yet apportion the damage between them (X1/X4 §4).

**1. A bug in the G3 reward code: the U2 layer angle wraps.** (`FACT` in code; effect `INFERENCE`, strong; X1/X4 §1.)
- `residual_arm.privileged_observation` averages the eight layer cubies' angles, each from `atan2` in (−180°, 180°].
  At the U2 target (−180°) a cubie that passes −180° reads about +180°, shifting the **mean** by 360°/8 = 45°.
  `g3_env._unwrap` corrects only jumps of the mean larger than 180°, so it does not catch this. Each such cubie moves
  the U2 progress potential by 0.25.
- The unit test for the unwrap (`tests/test_g3_env.py::test_unwrap_through_180`) feeds a single already-averaged
  angle, so it never exercised the per-cubie wrap (`FACT`, test code).
- Evidence: B0's release-step reward on U2 moves is quantised at multiples of −0.25 in **43 of 43** U2 moves; clean B0
  U2 finishes have a median of −0.497, while clean U/U′ finishes have +0.016. SAC50k's U2 moves that **rolled back**
  have a median of −0.130, i.e. a roll-back was charged **less** than a clean U2 finish.
- `INFERENCE` (X1/X4 §1): the shaping therefore favoured a U2 roll-back over a clean U2 finish in most starts; only
  the terminal −5, credited across 100–200 decisions, opposed it. The same angle feeds two critic inputs.
- G2's own checks wrap each cubie's error before averaging (`two_arm.py:828`) and are not affected: **every G2 verdict
  above is sound**. The bug is in the G3 environment code, not in G2 or the cube model.
- Status: not fixed in the repository at `4b488f2`. A fix and a test are a `PROPOSAL` (X1/X4 §5 item 1).

**2. Exploration was large for a contact task.** (Code `FACT`; effect `INFERENCE`; research reports R1–R3.)
- Initial log-std −1 gives σ ≈ 0.37 before tanh, about 0.35 of each bound: about ±1.1 mm, ±0.7° tilt and ±0.5° J7 at
  1σ, redrawn every 50 ms, including the action held while the gripper opens
  (`docs/research/G3_RESIDUAL_DEGRADATION_RESEARCH_2026-11-29.md` §0;
  `G3_CREDIT_ASSIGNMENT_REWARD_RESEARCH_2026-11-29.md` A6).
- The pass rate dropped from 78 % (pre-fill) to 29 % in the first training quarter (table above); `INFERENCE`: the
  drop is immediate, which is what noise on a good controller would produce.
- `INFERENCE`: noise cannot be the whole story, because the **deterministic** policies, which have no noise, are also
  worse than B0. The literature names the matching learned effect: an off-policy actor that starts at a good policy
  follows an untrained critic, whose action gradient at a = 0 is pure extrapolation after a pre-fill of exactly a = 0
  (R1 Summary items 1–2; matrix §2 item 4). How much of the training drop is noise alone is X2's question (pending).

**3. The residual was active during release.** (Code `FACT`; X1/X4 §2.)
- With `tail="spec"` the last P6 action is held through P7 and ramped out over P8 (matrix §2 item 1).
- In the 50k evaluation, a **P8 roll-back of a U2 at move 1** is the first failure in 10 of 17 broken B0-pass seeds.
  In all 15 primary roll-back moves the layer was within 2° of its target and in the right oracle state at the end of
  P7, and moved back during P8.
- `INFERENCE`: release is where most SAC50k failures start, but not most SAC30k failures (core rotation on move 2 U2,
  placed at or before the roll start). The U2 specificity fits the wrap bug at least as well as release exposure; the
  records cannot separate them. X3 (residual forced to 0 from the open command) tests release alone (pending).

**4. Credit assignment over a 3-move episode.** (Code `FACT`; counts `FACT`; reading `INFERENCE`; X1/X4 §3; R2.)
- The critic has no move index, no count of decisions left and no cumulative core rotation or slip, although G2
  judges trial totals and B0 fails on core rotation (matrix §2 item 2). Slip, rotation and drift restart every move.
- The episode outcome is often decided early while the critic still sees a live-looking state: decisions after the
  failure was already certain are 15.6 % (B0), 25.0 % (SAC30k) and 35.3 % (SAC50k) of all decisions.
- The failure probability depends on the move index, which the critic cannot see. For B0, P(fail | earlier moves
  clean) is 27 % at move 1 and 4 % at moves 2 and 3.
- Wrap-free per-move reward sums after move 1 separate B0 passes from failures (AUC 0.99), while the critic-visible
  t0 offset (0.58) and bound m (0.66) do not. This is close to built in, because the sum contains core rotation.
- The shaping barely distinguishes a pass from a fail: a 1.5° and a 2.5° turn error differ by about 0.011 in reward
  (R2 A2). Only the terminal ±5 does, discounted to about 0.34 at the first decision (0.995²¹⁵; R2 A5).

**Also noted.** The failures concentrate on U2 in training as well: 5/63 training episodes with two or three U2 moves
passed (8 %), against 38/70 with none (54 %) (X1/X4 §3.4). P-151's offline pre-screening of training starts was not
implemented in the trainer (env spec §11 item 8); 33 training starts were void.

### G3.5 X2/X3 results (pending)

> **PLACEHOLDER — do not cite.** Diagnostics X2 (B0 plus fixed tanh-Gaussian residual noise, no learning,
> σ ∈ {0.37, 0.135, 0.05}, same seeds) and X3 (the 50k policy with the residual forced to 0 from the open command,
> and from mid-P6, same seeds, paired) were defined in P-154 and the decision matrix §5. **Their records are not in
> the repository at `4b488f2`.** This section is to be filled from the committed X2/X3 records only.
>
> Note for the editor: P-155 already summarises two diagnostic findings ("exploration noise at sigma 0.37 alone
> breaks about half of B0's passes, protecting the release removes all roll-backs"). No committed file supports
> these statements yet; check them against the X2/X3 records before using them.

### G3.6 What changes for pilot 2, and the stop rule fixed before launch

**Pilot 2 package** (`DECISION` P-154; exact settings to be fixed from the diagnostics and shown to the user before
launch, so they are a `PROPOSAL` until then). Same 50k steps, one seed, same seeds and evaluation as pilot 1:
- **Release protected:** the residual is stopped before release; P7–P8 run at zero residual (amends P-146 D2's
  window).
- **Tamer exploration and critic-first updates.**
- **Critic context** (critic only; P-146 D3 unchanged): move index, decisions left, cumulative totals, earlier-move
  results.
- **Per-move G2 verdict with early termination in training** (amends env spec §5 reward and termination).
- Conditional: an actor pull towards zero only if X3 shows degradation with release protected; bound schedules only if
  X2 shows that noise alone breaks B0. γ / n-step changes and stiffness residuals are deferred.
- **The U2 wrap fix** is a `PROPOSAL` (X1/X4 §5 item 1); it is not named in P-154 or P-155. `INFERENCE`: a pilot 2 run
  without it would repeat cause 1.

**Go / one-more-try / stop rule** (`DECISION` P-155, recorded before pilot 2 is launched). The deterministic pilot-2
policy is judged on the same 33 valid pilot seeds, paired per seed with B0's 24/33:
- **Go**: ≥ 24/33 passes **and** ≥ 2 B0 failures fixed **and** B0 passes broken ≤ B0 failures fixed. The user then
  chooses the per-seed budget (P-151) and the G3 pre-registration proceeds to freeze.
- **One more try**: ≥ 21/33 **and** ≥ 1 B0 failure fixed. Exactly one targeted change (e.g. a longer run with the same
  settings), then this rule again.
- **Stop**: anything else. No further tuning. The user decides between accepting B0 as G3's controller, with the RL
  result reported as negative, and a redesign of what the residual adjusts (e.g. impedance gains).

`INFERENCE`: against this rule, pilot 1 (7/33 and 12/33, 0 B0 failures fixed) would have been a **stop**. The
per-seed budget decision (P-151) stays deferred until a pilot matches or beats B0 (P-154).

### G3.7 Limits of this section
- One training seed, 33 paired evaluation starts, unscored pilot seeds; no B1 (random residual) or B3 (PPO) arm yet.
- Evaluation records hold G2's pass/fail reasons but not G2's numeric per-move values or the actions, so phase-level
  attribution is partly indirect (X1/X4 §0, §4).
- Training cost bounds what can be tried: at 2.21 transitions/s, 2×10⁵ steps per seed is about 25 h on 8 environments
  (matrix §1).
- Simulation only, with B0's torque-level abstraction (P-134). Nothing here concerns hardware.
