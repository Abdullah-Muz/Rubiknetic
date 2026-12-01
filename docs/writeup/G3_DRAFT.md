# G3 pilots 1 and 2: a residual SAC policy on top of the G2 controller did not beat it, and why (negative result, UNSCORED)

> **DRAFT section for later inclusion in the write-up** (`docs/writeup/G1_G2_DRAFT.md` §8 is where G3 currently
> appears). Not for publication or circulation without the project owner's approval. Every number is taken from a
> committed file, cited inline; nothing here has been fact-checked independently yet. §G3.1–G3.4 were written
> 2026-11-29 from the repository at commit `4b488f2`; §G3.5–G3.10 were added or updated 2026-11-30 from commit
> `a6a538d`. **Both pilots are unscored, single-seed runs on pilot seeds. Nothing here is a G3 result or a
> `VALIDATED_RESULT`.** One check (P-159, fresh seeds) was still running when this was written; its result is a
> marked placeholder in §G3.8.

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
- Status: not fixed at `4b488f2`; fixed before pilot 2 by a circular mean of the per-cubie angles
  (`residual_arm.circular_mean_deg`, always on; `DECISION` P-156 (1); `experiments/G3_env/PILOT2_CHANGES.md` item 0).
  Pilot 1 trained on the wrapped reward.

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
  (R1 Summary items 1–2; matrix §2 item 4). X2 measured noise alone: at pilot 1's initial spread it broke 14 of B0's
  24 passes (§G3.5).

**3. The residual was active during release.** (Code `FACT`; X1/X4 §2.)
- With `tail="spec"` the last P6 action is held through P7 and ramped out over P8 (matrix §2 item 1).
- In the 50k evaluation, a **P8 roll-back of a U2 at move 1** is the first failure in 10 of 17 broken B0-pass seeds.
  In all 15 primary roll-back moves the layer was within 2° of its target and in the right oracle state at the end of
  P7, and moved back during P8.
- `INFERENCE`: release is where most SAC50k failures start, but not most SAC30k failures (core rotation on move 2 U2,
  placed at or before the roll start). The U2 specificity fits the wrap bug at least as well as release exposure; the
  records cannot separate them. X3 (residual forced to 0 from the open command) tested release alone: it removed
  every roll-back but left the policy well below B0 (§G3.5).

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

### G3.5 X2 and X3: noise alone, and release protected alone (`FACT` unless marked; `experiments/G3_env/diagnostics/x2_x3/`, committed at `65ff470`)

Defined in P-154 (decision matrix §5). Evaluation only, no learning, on the 40 pilot seeds 50000–50039 (33 scored and
7 void in every run, as for B0), paired per seed with B0's 24/33 (`SUMMARY.txt`, `*/summary.json`).
- **X2:** B0 plus a squashed Gaussian residual, tanh(N(0, σ²)) per component, no policy, release tail `spec` as in
  pilot 1. σ 0.368 is pilot 1's initial spread (log-std −1).
- **X3:** pilot 1's 50k policy (deterministic) with the release protected: the residual faded over the P6 hold and
  zero from the open command (`p6ramp`), or forced to zero from the open command (`zero`).

| Run | Pass | B0 passes broken | B0 failures fixed | Episodes with a roll-back |
|---|---|---|---|---|
| B0 (P-150) | 24/33 | — | — | 0 |
| X2, σ 0.05 | 24/33 | 0 | 0 | 0 |
| X2, σ 0.135 | 23/33 | 1 (50013) | 0 | 0 |
| X2, σ 0.368 | 10/33 | 14 | 0 | 0 |
| X3, `p6ramp` | 12/33 | 13 | 1 (50003) | 0 |
| X3, `zero` | 12/33 | 13 | 1 (50003) | 0 |

- Unprotected, the same 50k policy passed 7/33 and broke 17 (§G3.3), with 20 of its 38 U2 moves rolled back (X1/X4
  §2.2).
- Counted here from the `fail_reasons` in the `ep_*.json` files: the two X3 variants fail on the same 21 seeds; every
  X3 failure includes a per-move core-rotation failure; the most common first failure is core rotation on move 2 U2
  (9 of 21 in each variant). At σ 0.368, 22 of 23 failures include core rotation and 2 a causality failure.
- `INFERENCE`: noise at pilot 1's starting spread breaks 14 of B0's 24 passes by itself, so pilot 1's immediate
  training drop (78 % → 29 %) needs no learned cause; σ 0.05 is harmless and σ 0.135 nearly so on these seeds.
- `INFERENCE`: protecting the release removes every roll-back and lifts the 50k policy from 7/33 to 12/33, but it
  still breaks 13 B0 passes, all with a core-rotation failure. Release exposure explains the roll-backs, not the whole
  degradation. The records cannot apportion the rest between the wrap-trained reward (cause 1) and learning under
  large noise (cause 2).
- `INFERENCE`: X2's noise was held through release (`spec` tail) and produced no roll-back, so random residual noise
  at release did not cause roll-backs on these seeds; the pilot-1 roll-backs came with the learned policy.
- P-155 quoted the first two findings from interim counts; P-156 (2) records that the final counts confirm both.

### G3.6 What changes for pilot 2, and the stop rule fixed before launch

**Pilot 2 package** (`DECISION` P-154; exact settings fixed after X2/X3 in P-156 and P-157, §G3.7). Same 50k steps,
one seed, same seeds and evaluation as pilot 1:
- **Release protected:** the residual is stopped before release; P7–P8 run at zero residual (amends P-146 D2's
  window).
- **Tamer exploration and critic-first updates.**
- **Critic context** (critic only; P-146 D3 unchanged): move index, decisions left, cumulative totals, earlier-move
  results.
- **Per-move G2 verdict with early termination in training** (amends env spec §5 reward and termination).
- Conditional: bound schedules only if X2 shows that noise alone breaks B0 (it does at σ 0.368; P-156 answered with
  a smaller initial spread and P-157 with a cap, §G3.7); an actor pull towards zero only if X3 shows degradation with
  release protected (it does, §G3.5), but P-156's configuration does not include one and no decision records why
  (`FACT`). γ / n-step changes and stiffness residuals are deferred.
- **The U2 wrap fix** (X1/X4 §5 item 1) was not named in P-154 or P-155; it was adopted in P-156 (1).

**Go / one-more-try / stop rule** (`DECISION` P-155, recorded before pilot 2 is launched). The deterministic pilot-2
policy is judged on the same 33 valid pilot seeds, paired per seed with B0's 24/33:
- **Go**: ≥ 24/33 passes **and** ≥ 2 B0 failures fixed **and** B0 passes broken ≤ B0 failures fixed. The user then
  chooses the per-seed budget (P-151) and the G3 pre-registration proceeds to freeze.
- **One more try**: ≥ 21/33 **and** ≥ 1 B0 failure fixed. Exactly one targeted change (e.g. a longer run with the same
  settings), then this rule again.
- **Stop**: anything else. No further tuning. The user decides between accepting B0 as G3's controller, with the RL
  result reported as negative, and a redesign of what the residual adjusts (e.g. impedance gains).

P-156 (4) closed two gaps before launch: only the final model is judged, and a truncated, void-in-episode or
non-finite pilot-2 evaluation episode counts as a failure.

`INFERENCE`: against this rule, pilot 1 (7/33 and 12/33, 0 B0 failures fixed) would have been a **stop**. The
per-seed budget decision (P-151) stays deferred until a pilot matches or beats B0 (P-154).

### G3.7 Pilot 2 (UNSCORED; `experiments/G3_env/train/pilot2/`; `DECISION` P-156, P-157, P-158)

**Configuration** (`FACT`; `config.json`, P-156 (3), P-157; code changes in `experiments/G3_env/PILOT2_CHANGES.md`).
What differs from pilot 1:

| Item | Pilot 2 |
|---|---|
| Layer angle (reward, critic) | U2 wrap fixed: circular mean of the 8 cubie angles (P-156 (1)) |
| Release | tail `p6ramp`: residual faded over the P6 hold, zero from the open command (amends P-146 D2's window) |
| Exploration | initial log-std −2 (σ 0.135), capped at log-std ≤ −2 (P-157); entropy coefficient auto from 0.05 (pilot 1: 1.0); target entropy −6 |
| Critic-first | no actor or entropy update in the first 2,000 gradient steps, then every 2nd step (`CriticFirstSAC`) |
| Pre-fill | 10k transitions of B0 + tanh(N(0, 0.05²)) |
| Critic | 31-D: pilot 1's 22-D plus move index, decisions left, trial totals of core slip and rotation, largest cubie misalignment, earlier-move results (actor unchanged, 57-D) |
| Training termination | a move that fails G2's per-move rule (`g2_move_ok`) ends the episode with −5 |
| Unchanged | 50k steps, seed 0, 8 environments, block `pilot_train`, γ 0.995; SB3 2.9.2, torch 2.15.0+cpu, MuJoCo 4.0.1 |
| Wall time | 46,494 s (about 12.9 h); 0.829 transitions/s while training (`analysis_final/summary.md`) |

Pilot-2 evaluation records also store the actions and G2's numeric per-move values (`PILOT2_CHANGES.md` item 6).

**The aborted run and the cap** (`FACT` from P-157; records `aborted_sigma_run1/`). The first pilot-2 run used P-156's
configuration without a cap. The actor's σ started at 0.135 but grew to about 0.38–0.43 (about 0.25 within about 800
actor updates in the smoke run), measured from saved models and inferred from the entropy-coefficient log. That is
the spread at which X2 broke 14 of B0's passes. Its training pass rate fell 61 % → 39 % → 33 % over the first about
9k steps (P-157). `INFERENCE` (P-157): SAC's entropy term pushes the log-std up, and Adam's normalised steps move it at
a near-constant rate while the critic does not yet penalise noise. Pilot 1 showed the same growth (about 0.45 at 4k
steps, below 0.1 only after about 24k). The run was stopped and restarted with the actor's log-std clamped at −2
(`asym_ac.CappedActor`, tested in `tests/test_g3_train.py`); everything else unchanged. The aborted run's
`episodes.csv` (47 pre-fill, 59 training episodes) is not used below.

**Training curve** (`FACT`; `analysis_final/summary.md`). Stochastic policy on training seeds; with the per-move verdict
a failing training episode usually ends early (110 of 270). Returns are not comparable with pilot 1's (fixed reward,
early termination).

| Phase | G2 pass (Wilson 95 %) | Mean return |
|---|---|---|
| Pre-fill, B0 + σ 0.05 noise, 47 episodes | 37/47 = 78.7 % [65.1, 88.0] | 4.68 |
| Training, quarter 1 (0–12.5k steps) | 37/58 = 63.8 % [50.9, 74.9] | 2.78 |
| Quarter 2 | 41/72 = 56.9 % [45.4, 67.7] | 1.37 |
| Quarter 3 | 31/73 = 42.5 % [31.8, 53.9] | −0.324 |
| Quarter 4 (37.5k–50k) | 40/67 = 59.7 % [47.7, 70.6] | 1.87 |
| All training | 149/270 = 55.2 % [49.2, 61.0] | 1.34 |

- Entropy coefficient 0.05 → 0.000715; 37 void starts (seed gaps).
- `INFERENCE` (from the analysis): pass-rate slope over all training −2.2 percentage points per 10k steps
  [−6.5, +2.1]; the quarter-4 and pre-fill intervals overlap. The first-quarter drop is much smaller than pilot 1's
  (63.8 % vs 29.1 %).

**Final model vs B0** (`FACT`; `analysis_final/summary.md`; 33 seeds scored in both arms, 7 void in both):
22/33 = 66.7 % [49.6, 80.2] vs B0 24/33 = 72.7 % [55.8, 84.9]. Both pass 22, B0 failures fixed (b) **0**, B0 passes
broken (c) **2** (50007, 50018), both fail 9; exact McNemar p = 0.5; return, policy − B0, mean −0.431.
- Both broken seeds fail core rotation on move 2. They are B0's two closest passes (largest per-move core rotation
  among B0's 24 passes, 1.95° and 1.68°; RCA records §4.3).
- In both arms every per-move failure is `ok_core_rot`; no roll-back, no guard stop, no other `ok_*` failure (RCA
  records, data check). The pilot-1 failure modes are gone; B0's own failure mode remains.

**Checkpoint series** (`FACT`; diagnostic only, P-156 (4) judges the final model; `analysis_ck*/summary.md`, `bea0f87`):

| Model | Pass | Fixed (b) | Broken (c) | McNemar p | Return, policy − B0 (mean) |
|---|---|---|---|---|---|
| 10k | 18/33 | 0 | 6 | 0.031 | −1.94 |
| 20k | 13/33 | 1 (50003) | 12 | 0.0034 | −3.87 |
| 30k | 11/33 | 0 | 13 | 2.4e-4 | −4.73 |
| 40k | 13/33 | 0 | 11 | 9.8e-4 | −3.8 |
| 50k (final) | 22/33 | 0 | 2 | 0.5 | −0.431 |

- The broken seeds at the checkpoints fail on core rotation (per move or trial total) or, at 20k, on causality;
  none on roll-back (discordant-seed tables).
- `INFERENCE`: the series is not monotone. Three of four checkpoints are clearly worse than B0, and the pass count
  rose from 13 to 22 in the last 10k steps. With one seed, the final number is not evidence of convergence; a run
  stopped at 40k would have been judged at 13/33.

**Verdict** (`DECISION` P-158, applying P-155): 22/33 is below 24/33 with 0 B0 failures fixed, so not Go; One more try
needs ≥ 1 fixed; hence **Stop**. P-158 directed a root-cause round and a squaring diagnostic, not further training.

### G3.8 Root cause of B0's failures, and why the residual cannot reach it

Sources (all UNSCORED, pilot seeds 50000–50039 only): the synthesis `docs/research/G3_ROOT_CAUSE_SYNTHESIS_2026-11-30.md`;
[RCA-R] `experiments/G3_env/diagnostics/rca_core_rotation/RCA_RECORDS_REPORT.md` (records only); [RCA-P]
`experiments/G3_env/diagnostics/rca_core_physics/RCA_PHYSICS_REPORT.md` (instrumented B0 runs on 3 seeds, t0 probes
on all 33 scored seeds, single-run counterfactuals on 50033 move 1); [SQ]
`experiments/G3_env/diagnostics/squaring/SQUARING_REPORT.md`. Literature: [S1]
`docs/research/G3_PLATEAU_FAILURE_FOCUSED_RESEARCH_2026-11-30.md`, [S2]
`docs/research/G3_CORE_ROTATION_PREVENTION_RESEARCH_2026-11-30.md`, [S3]
`docs/research/G3_REACHABILITY_AND_OPTIMISATION_RESEARCH_2026-11-30.md` (access levels as stated in each report). The
synthesis rates the causal chain `INFERENCE`, strong: two independent analyses agree.

1. **What rotates.** Not the core inside the cube: the core and all 17 D/E cubies turn as one block relative to arm
   A's gripper (agreeing within about ±0.5°), almost entirely about the two axes perpendicular to U (about U itself
   ≤ 0.15° per move), and almost only during the roll P5 (other phases ≤ 0.33°) [RCA-P §1, `FACT` in the runs]. G2's
   `core_rot` is the magnitude of the core's rotation in arm A's base frame [RCA-R §0], so a tilt of the held block in
   arm A's grip fails it.
2. **δ0, from settling yaw on the stand.** At t0 the cube's U axis is off arm B's nominal roll axis by δ0, 0.03–3.34°
   over the 33 scored seeds [RCA-P §1]. It is set before arm B acts: the misaligned cube yaws about the vertical in the
   first about 0.07 s while it settles on the stand (50033: 3.72°), and arm A's closing removes only 0.4° of it
   (3.72° → 3.34°) before pad friction locks it [SQ §1, `FACT`]. δ0 vs stand-settle rotation: r 0.89 [RCA-P §3.3].
3. **The diagonal grip.** On failing starts arm A's flat pads meet the yawed cube on diagonally opposite rows (E on
   one side, D on the other): 50033 loads 19.9/0.0 N and 0.0/20.0 N, against 11.0/9.2 N and 10.9/9.3 N on passing
   50011 [RCA-P §3.3]. `INFERENCE` [SQ §1]: the squaring couple has about a 30 mm lever against a friction lever of about
   46 mm, so a closing parallel gripper cannot square the cube.
4. **The fit.** Rolling the layer by θ about an axis δ0 off the cube's own forces a relative rotation of about
   2 sin(θ/2) δ0, and arm A's grip is the part that gives. Across the 33 scored B0 starts, move-1 core rotation
   ≈ 0.67 × 2 sin(θ/2) δ0 (r 0.97, R² 0.94); δ0 > 1.5° flags all 9 failures with 2 false alarms [RCA-P §1, §3.3]. U2
   gets twice the lever of U/U′. Independently, the t0 lattice residual `res_t0_mean`, already in the records,
   separates the failures with AUC 0.98 [RCA-R §2.1]. Both predictors were found post hoc.
5. **Why G2 passed 128/128.** G2's ±1° start draw never gave `res_t0_mean` above 0.305°, and none of G2's 360 scored
   moves exceeded 1.24° of core rotation [RCA-R §1.1, §3].
6. **Ruled out** (single runs, 50033 move 1): drag about U, magnet torque (≤ 8 mN·m against 150–260 mN·m of
   bending), pad compliance (5× stiffer pads: 2.83° vs 2.80°) [RCA-P §1].

**Why the residual cannot reach it** (`INFERENCE`; [RCA-P §5], synthesis §2):
- δ0 exists before the residual's window opens and is not in the actor's observation; the wrist F/T sees the
  bending moment only once arm B grips.
- Authority: arm B's tilt setpoint moved its actual axis by only about 15–20 % of the command, so the ±2° bound buys
  about 0.3–0.4° against δ0 up to 3.3° [RCA-P §1].
- Privileged oracles also failed on 50033 move 1 (baseline 2.80°): moment-nulling tilt 3.02°, one-shot axis alignment
  2.93°, closed-loop alignment with a 15° bound 3.25° (roll-phase rotation about halved, but arm B pushed the weakly
  held cube 2.0° during closing). The largest single effect was a model change, arm A pad friction 0.8 → 2.0: 2.01°
  [RCA-P §3.4, `FACT` single runs].
- What pilot 2 learned [RCA-R §4]: a smooth, nearly seed-independent bias (median ‖a‖₂ 0.73 of a possible 2.45;
  seed-to-seed s.d. of episode-mean actions 0.05–0.09), neither zero nor saturated. It raised core rotation slightly
  on passing seeds (median +0.11° per move), tipping B0's two closest passes over 2°, and changed moves on both-fail
  seeds by up to about 1.4° with no consistent sign.
- The literature agrees in general terms: a residual is a local correction that saturates when the base trajectory
  cannot be fixed locally, and failure-focused training helps only where a fix is reachable [S1 §0; S3 §1].
- Not shown: that no residual could work. The position residual was not tested as an eccentricity correction [RCA-P §5],
  and the per-seed reachability oracle proposed in [S3] was not run.

**Squaring the cube at the start** (`FACT` [SQ]; the P-158 diagnostic; robot and stand commands only, no state edits,
P-16; arm B, B0 and every G2 check unchanged after t0). A "cage" start: arm A first closes to a cage about 2 mm per
side wider than the cube, shifts its gripper sideways (6 mm commanded) so that one pad pushes the cube square,
returns and closes as B0. On B0's 9 failing and 6 passing pilot seeds:
- δ0 1.58–3.34° → 0.19–0.66° on the 9 failures; the pad load split goes from diagonal to even.
- Full 3-move episodes: cage **15/15** vs B0 **6/15**; 9 B0 failures fixed, 0 passes broken. Every per-move core
  rotation ≤ 0.90° (B0 up to 3.79°), trial totals ≤ 0.73°; no guard stop; every per-move `ok_*` flag true in all 45
  moves.
- A plain re-grip after the settle does not square the cube: δ0 only falls to 1.09–3.01°, and 6 of 9 still fail move 1.
- Limits [SQ §5]: the seeds were chosen post hoc from B0's records and the cage parameters were set on three of the
  15 (50033, 50030, 50011), so this is a screening result, not a held-out comparison. The cage adds about 1 mm of
  axial t0 offset (0.80–2.85 mm; 50001 is 0.15 mm under G2's 3 mm void limit).
- Practice points the same way (`FACT` from sources as summarised in synthesis §3 [S2]): cube robots do not hold the
  cube by light friction alone and square faces before turning; OpenAI's real-robot report describes the same
  failure ("the cube slips, resulting in a rotation of the entire cube").

**Fresh-seed check: RUNNING** (`DECISION` P-159; no records committed at `a6a538d`). Cage settings and code hashes
are frozen before any fresh seed; paired B0 vs cage full episodes on pilot seeds 50100–50139, plus start-only runs on
50200–50299 (never used before; 40000–43099 stay reserved for scored G3). The cage HOLDS iff it breaks 0 B0 passes,
fixes ≥ half of B0's failures on the paired seeds, its void rate over all 140 starts is ≤ B0's + 5 percentage
points, and it shows no guard stops or new failure modes. Even if it holds, a controller variant B1 needs separate
approval and a pre-registered G2-style re-validation (P-158, P-159).

> **PLACEHOLDER — P-159 result not yet available; do not cite.** To be filled only from the committed records in
> `experiments/G3_env/diagnostics/squaring/fresh_check/` once the run has finished and been committed.

### G3.9 Lessons (`INFERENCE`)

- **What the negative RL result shows.** Two single-seed pilots: pilot 1 made B0 worse (7/33), pilot 2 came close but
  did not match it (22/33), and neither final model fixed a single B0 failure. With §G3.8, the plainest reading is
  that B0's failures are set at t0 by the grasp, outside what an arm-B setpoint residual can observe or move; the RL
  result is limited by the action and observation design, not only by tuning or budget. It is a negative result for
  this residual on this task, not for RL on the cube in general.
- **Root cause before more training.** The pilot-1 diagnostics found real defects (the wrap bug, noise, release
  exposure), and the fixes took the final model from 7/33 to 22/33, but none of them asked why B0 itself fails. That
  question was answered after pilot 2 from records, t0 probes and a few instrumented runs, and it pointed to a
  start-sequence change outside the residual. When RL is meant to fix a baseline's failures, the physical cause of
  those failures, and whether the action can reach it, should be established first ([S1] §0; [S3] §1 proposes an
  open-loop per-seed oracle as an upper bound on any policy in the same action space).
- **G2's `core_rot` check measures slip of the held block.** It is the core's rotation in arm A's base frame,
  magnitude only [RCA-R §0]; in this model the core is tied to the centre pieces by hinges, so it is the orientation
  reference of the held block, and the check measures that block slipping in arm A's grip, not internal core motion
  [RCA-P §4 item 4]. G2's verdicts stand, but the write-up should describe the check this way, and future records should
  store the rotation's axis and sign (synthesis §4).

### G3.10 Limits of this section
- One training seed per pilot, 33 paired evaluation starts, unscored pilot seeds; no B1 (random residual) or B3 (PPO)
  arm. (P-158 and P-159 use "B1" for a possible controller variant with a squaring start; the two are different.)
- Pilot-1 evaluation records hold G2's pass/fail reasons but not G2's numeric per-move values or the actions, so its
  phase-level attribution is partly indirect (X1/X4 §0, §4); pilot-2 records hold both.
- The root-cause mechanism is shown in detail on 3 seeds and statistically on 33; the counterfactuals are single runs
  on one seed and one move; the gain 0.67 is an empirical fit; both failure predictors were found post hoc [RCA-P §6].
- Training cost bounds what can be tried: pilot 2 ran at 0.829 transitions/s (about 12.9 h for 50k steps); at
  pilot 1's 2.21 transitions/s, 2×10⁵ steps per seed is about 25 h on 8 environments (matrix §1).
- Simulation only, with B0's torque-level abstraction (P-134). Nothing here concerns hardware.
