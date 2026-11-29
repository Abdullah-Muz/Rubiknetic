# G3 research: where, when and how much a residual may act, and safe exploration around B0

**Date:** 2026-11-29 · **Status:** literature and industry review only. Nothing here is a `VALIDATED_RESULT`. No
simulation was run, no code, specification, pre-registration or `DECISION_LOG` entry was changed, and every `PROPOSAL`
needs the user's approval. It extends [`G3_RL_LITERATURE_UPDATE_2026-11-28.md`](G3_RL_LITERATURE_UPDATE_2026-11-28.md)
(sources U01–U33) and [`CONTACT_AND_RL_FINDINGS.md`](CONTACT_AND_RL_FINDINGS.md) (L01–L34, C01–C21) and does not repeat
their findings. Four earlier sources (L06 Policy Decorator, L10 VICES, L14 Beltran-Hernandez, and U06 book insertion)
were **re-opened** for details the earlier reviews did not record; they appear again under new IDs (W11, W15, W17, W12)
with a cross-reference.

**How it was made.** One session, no subagents. Every source in §9 was opened by this session with a web fetch (arXiv
abstract page, ar5iv/arXiv HTML full text, raw source code on GitHub, or a vendor page). The fetch tool returns a
model-written summary of the page, so "full" means the HTML text was read **through a summarising fetch**; quotations
are as that tool returned them and were not checked against PDFs. Pages over about 100,000 characters were read only in
part. Access date for all sources: **2026-11-29**.

**Tags:** `FACT` (stated in the cited source, at the access level in §9; or stated in a project file, cited by path),
`INFERENCE` (this review's reasoning or arithmetic), `ASSUMPTION`, `PROPOSAL` (a suggestion for the user). Source IDs
W01–W32 are new.

---

## 0. The problem, and what is implemented

**Pilot facts as reported by the caller (`FACT`, UNSCORED pilot, 2026-11-29; not re-derived from logs by this
review):** B0 passes G2 in about 73–78 % of episodes. The residual SAC policy degraded this: training pass 22–42 % vs
78 %; deterministic evaluation early 1/8 vs B0 4/8. New failure modes: layer roll-back after the turn, wrong final state
(cubies 12–43° misaligned), one guard stop; they cluster near release / hand-off and on U2 half-turns.

- `INFERENCE`: 1/8 vs 4/8 is not yet evidence of harm by itself. Wilson 95 % intervals are [2 %, 47 %] and [22 %, 78 %]
  and overlap; with at most 4 discordant pairs an exact McNemar test cannot reach p < 0.05 (the pilot analysis README
  states that at least 6 one-directional discordant pairs are needed). The training-rate gap (22–42 % vs ≈ 78 %) is
  larger, but it is measured on the **stochastic** policy, so it mixes exploration noise and any shift of the mean.

**What the code does today (`FACT`, from [`../../experiments/PHASE_3_G3_ENV_SPEC.md`](../../experiments/PHASE_3_G3_ENV_SPEC.md)
and [`../../experiments/G3_env/train/README.md`](../../experiments/G3_env/train/README.md)):**

| Item | Implemented value |
|---|---|
| Action | 6-D in [−1, 1]: Δp ±3 mm per axis (T frame), axis tilt ±2° per component (box, up to 2.83°), J7 roll ±1.5° signed by the move (§3.1) |
| Where it enters | added to G2's impedance setpoint `p_d`, `a_d` and J7 target inside overridden methods; zero action is bit-identical to B0 (§3.3, §3.6) |
| Learning window | P3 close, P4 dwell, P5 roll, P6 hold: 65 decisions per U/U′ move, 85 per U2; 3 moves per episode, ≈ 195–255 decisions (§2.2–2.3) |
| **Outside the window** | **P7 (gripper opens, 0.3 s): the last action is held. P8 (arm rolls back with the gripper open, integral on, 1 s): every component falls to 0 on a cosine ramp** (§3.5) |
| Stiffness | K_P 4000 N/m, so a 3 mm setpoint step is about 12 N on a closed gripper (§3.3) |
| Reward | potential-based shaping on progress, slip, rotation, drift; F/T, action-size (0.01) and smoothness (0.01) penalties; terminal ±5 from G2's classification of the **3-move** record (§5.1) |
| Termination (train) | early only on certain G2 failure: contacts, penetration, guard stop, magnet validity (T3–T7, §5.3) |
| SAC | SB3 SAC, asymmetric actor–critic, 256×256, critic LayerNorm, actor mean zero-initialised, actor log-std **bias −1** (state-dependent log-std layer with zero weights), `ent_coef="auto"`, default target entropy, γ 0.995, UTD 1, `learning_starts=0`, 10k zero-residual (B0) pre-fill transitions (train README) |

**So the residual is in fact active during release.** `INFERENCE`: the action chosen at the last P6 decision is held
while the fingers open (P7) and then decays over the arm's roll-back (P8). A held Δp or tilt can keep one pad pressed on,
or close to, the turned layer while the arm rolls J7 back, which is a plausible mechanism for the roll-back and
mis-seated (12–43°) failures. This is a hypothesis; §7 gives a direct test.

---

## Summary

1. **The SAC exploration settings, not only the residual's reach, are a likely main cause of the training-time
   degradation (`INFERENCE`, checkable from existing logs).** SB3's `ent_coef="auto"` starts the temperature at
   **α = 1.0** and targets entropy **−dim(A) = −6** (W01; the −dim(A) heuristic is SAC's own, W03). With log-std −1 the
   initial policy has ≈ +1.75 nats; α = 1 rewards raising it towards the tanh-Gaussian maximum (≈ +4.1 nats, σ ≈ 0.85,
   close to a uniform B1 residual), while the task's per-decision shaping is of order 10⁻². The temperature needs
   roughly 2×10⁴ Adam updates to fall to 0.002 (§3.1). SAC's authors state that a "sub-optimal temperature can
   drastically degrade performance" and that the temperature must compensate the reward scale (W03, `FACT`).
2. **Even the initial exploration noise is large for this base controller (`INFERENCE`).** σ = e⁻¹ in pre-tanh units
   gives a per-decision residual standard deviation of ≈ 1.0 mm, 0.66° tilt and 0.49° J7 (95th percentile of |a| ≈ 0.62
   of the bound), re-drawn independently every 50 ms: about ±4 N of white setpoint force noise at K_P 4000 N/m.
   The default target −6 corresponds to σ ≈ 0.09 (≈ 0.27 mm, 0.18°, 0.13°).
3. **Published residual methods that work from a good base all restrict exploration explicitly:** a bounded residual
   plus a schedule that adds the residual stochastically with a probability ramped from 0 to 1 (W11 Policy Decorator;
   "a too-small H can lead to complete failure due to aggressive exploration"), an uncertainty threshold that executes
   the base alone where it is confident (W08), an action space that starts "small and conservative" and grows
   exponentially as the policy becomes reliable (W13, Google X / DeepMind), critic-only "burn-in" before the actor moves
   (W04), and warm-up rollouts so the critic is calibrated before fine-tuning (W27, U01) (`FACT`).
4. **Phase gating is common practice and the closest analogue gates release.** In the xArm7 book-insertion residual
   (W12 = U06), "the release transition is a fixed, scripted open-retreat-reclose sequence", so the residual is not
   active there (`FACT`). JSRL hands control from a guide policy to the learner at a step h that is moved earlier by a
   curriculum (W10). No source found trains a residual through a gripper release.
5. **Mixing rules with a weight are well supported but costlier here.** CORE-RL mixes u = (u_RL + λ·u_prior)/(1+λ),
   with an adaptive λ that grows with the TD error (W06); Bayesian Controller Fusion multiplies the two action
   Gaussians so the prior "naturally dominates" where the policy ensemble is uncertain (W07). Both need machinery
   (TD-error plumbing, a 10-member ensemble) that the residual form already approximates (`INFERENCE`).
6. **Learning impedance gains instead of setpoints has good evidence for contact tasks (W15, W16, W17, U05) but is a
   change of a locked decision (D2) and brings a stability question** (time-varying stiffness can destabilise an
   otherwise stable impedance law, W18, snippet level). It is not the first fix.
7. **Safety layers, shields and constrained RL (W21–W26) fit as deterministic, observation-only guards** (e.g. shrink
   the J7 or tilt residual as the measured τ_z approaches the 1 N·m stop). They are evidence-backed in general, but none
   was shown on a contact-rich residual over a good base; cost is low to medium.
8. **Credit assignment for the release failures is weak in the current reward (`INFERENCE`).** A 1–5° roll-back on a
   90° move changes the progress potential by ≈ 0.01–0.06; the decisive signal is the terminal ±5, paid once for three
   moves and discounted by ≈ 0.995^(decisions remaining). A per-move pass/fail term from G2's own move-end checks, or
   ending the training episode when a move's checks already fail, would localise it.
9. **Industry practice found publicly is conservative and mostly qualitative:** compliant low-level control carries
   safety, learned actions are incremental targets with per-step limits, action ranges start small, episodes stop on
   force or workspace limits (W13, W14, W17); FANUC markets learning only for parameter/feed-forward tuning (W31). No
   public document from ABB, Covariant, TRI or Intrinsic on how they gate or bound a learned component was found.
10. **Ranked proposals (§8):** (1) fix exploration (small fixed or lower-target entropy, low initial α, critic burn-in on
    small-noise warm-up data); (2) end the residual before release (turn-only window with a ramp-out inside P6);
    (3) per-move failure signal or per-move early termination; (4) progressive residual exposure or a scale curriculum;
    (5) temporally correlated exploration; (6) observation-only guard margins; (7) gain residuals only as a later
    ablation. Each has a cheap falsifiable test, and two of them can be run on existing checkpoints without training.

---

## 1. Where and when a residual acts

### 1.1 Findings (`FACT` at the level in §9)

| ID | Mechanism | What the source establishes | Evidence strength |
|---|---|---|---|
| W12 (= U06, re-opened) | **Phase exclusion by construction.** Additive residual, clipped, "Residual PPO acts at every learned control step" during grasped insertion and post-release seating; the release itself is a scripted open-retreat-reclose sequence; the release is requested by a sixth policy output (a_g > 0.5) | The closest published analogue (xArm7, nominal task-space controller, bounded residual) keeps the residual out of the gripper-release transition. No ablation of that choice is reported. Residual L2 coefficient 0.01 (Table II). Per-unit action scales 2.0/1.0/1.5 mm and 0.35°/0.30° | Medium: one paper, design choice not ablated |
| W10 JSRL | **Time-gated hand-over.** "we roll out π_g for h steps, then π_e continues ... for the additional H−h steps"; h starts at the full horizon and decreases when the combined policy reaches a moving-average threshold; a random-h variant is competitive at convergence but less sample-efficient early | Gating the learner to a sub-interval of the episode and widening it by curriculum is a principled way to start from a good controller; sample-complexity bound "from exponential in horizon to polynomial" (abstract) | Medium (sim benchmarks; theory) |
| W11 Policy Decorator (= L06, re-opened) | **Stochastic gate on the whole residual.** Behaviour policy executes base + residual "with probability ε" and the base alone otherwise; "ε increases linearly from 0 to 1" over H steps (H = 30k–8M by task) | "a too-small H can lead to complete failure due to aggressive exploration, while a large H may result in relatively poor sample efficiency"; bounded residual "essential"; schedule "further enhances sample efficiency" | Medium-strong (ManiSkill, Adroit; several tasks; ablation qualitative in text) |
| W08 Dodeja et al. | **Uncertainty-gated residual.** Execute the base alone if its uncertainty < τ, else base + residual; τ = U·e^(−step/decay) decays to 0. Uncertainty = distance-to-data or ensemble variance | Plain residual RL "only improves over the base ... for the Lift task" with GMM bases; naive residual on image Can "drops to 0% before recovering" while the gated version avoids early dips; a constant threshold kept the policy near base performance; decay rates too low caused "aggressive exploration and hard-to-recover dips" | Medium (sim + real; gate not isolated by ablation) |
| W09 TRANSIC | **Learned binary gate.** Gate shares the residual's encoder, trained jointly by classification on human-correction data, used "as an indicator function" at deployment | Learned gate ≈ human gate (81 % vs 82 % average; Screw 85 % both); no ablation without a gate in the part read | Weak for our case (needs human intervention labels) |
| W06 CORE-RL | **Weighted mix with a prior.** u = u_θ/(1+λ) + λ·u_prior/(1+λ); adaptive λ = λ_max(1 − e^(−C\|δ\|)) from the previous step's TD error δ | Policy-gradient variance reduced by (1/(1+λ))²; bias ≤ λ/(1+λ) × TV distance to the prior; intermediate λ (≈ 4–5) best; stability of the prior "approximately preserved" | Medium (cart-pole, car-following, TORCS) |
| W07 BCF | **Uncertainty-weighted product of Gaussians.** μ = (μ_π σ_ψ² + μ_ψ σ_π²)/(σ_ψ² + σ_π²); prior variance floored at a hyperparameter σ_d; policy uncertainty from a 10-member SAC ensemble; used in training and deployment | Prior "naturally dominates" in unknown states; σ_d 0.5–1 worked, lower stopped learning (prior dominates), higher let the policy always dominate | Medium (navigation, reaching; IJRR 2023 per arXiv comment) |
| W32 Fu et al. | Task split into a tactile align phase and a vision insertion phase; F/T sensing for "safe self-supervised data collection" | Phase decomposition plus F/T limits made real-world learning safe enough; 45/45 vs TD3 0/45 (different method class) | Weak-medium (abstract only) |

### 1.2 Reading for G3 (`INFERENCE`)

- **A deterministic gate that depends only on the observed phase is part of the environment, not of the learner.** The
  actor already sees a phase one-hot and elapsed fractions (§4.1 of the env spec), so `executed = g(phase, t) · a`
  keeps the MDP consistent with the stored action a. SB3 needs no change. A **stochastic** gate (W11's ε, W08's
  threshold) changes the executed action without changing the stored one; for SAC this requires storing the executed
  action (a subclass of `_store_transition` / `_sample_action`) or putting the gate state into the observation.
- **The release (P7) and the arm's roll-back (P8) are the parts where the residual has no information and no leverage**
  (env spec §2.2, reasons 1–4, which were written for P0–P2 and P7–P8) **and yet the held action still acts there.**
  Keeping the residual out of P7–P8 would make the contract consistent with its own rationale and with W12.
- **U2 exposure is larger:** 85 vs 65 decisions per move and a 2 s roll, so more exploration draws per move and a longer
  hold under residual load (`FACT` counts from the env spec; the link to U2 failures is `INFERENCE`).
- **Learned gates (W09) and uncertainty fusion (W07, W08) are poor fits now:** B0 is deterministic (no base
  uncertainty), there are no human labels, and a 10-member ensemble multiplies learner cost. A cheap analogue of W08 is
  to gate on the **critic ensemble disagreement** (SB3 SAC has `n_critics`), but this was not found in the literature.

---

## 2. How much: bounds, scale curricula and the action space

### 2.1 Findings (`FACT`)

- **W11 (bound).** The residual is tanh-bounded and scaled by α to (−α, α); α is set "close to the action scale observed
  in the demonstration dataset"; "If α is too small, the final performance may be adversely affected. Conversely, if α
  is too large, it may lead to poor sample efficiency"; α in a broad range (0.1–0.5 PushChair, 0.03–0.1 StackCube)
  converged to similar success with different sample efficiency.
- **W13 (scale curriculum, Google X / DeepMind, real NIST-board insertion).** "Initially the available action space is
  quite small and conservative, but is grown exponentially (up to a maximum) as the agent policy becomes more
  reliable", introduced "To improve training and safety". Safety otherwise "can be attained by an appropriate
  impedance/admittance controller". Episodes end when the end effector leaves the workspace; in the key-lock task also
  when F/T exceeds a limit. Not residual RL (DDPGfD with demonstrations and corrections). 99.8 % success over 13,096
  trials. No final action-range values given.
- **W14 IndustReal (NVIDIA).** Policy outputs incremental pose targets to a task-space impedance controller; a
  Policy-Level Action Integrator applies each action to the last desired target; a "Leaky PLAI" clamps accumulated
  effort to prevent wind-up in contact. Per-step bounds and real-robot safety rules not found in the part read.
- **W15 VICES (= L10, re-opened).** Action = pose deltas plus per-axis stiffness/damping gains at 20 Hz, torques at
  500 Hz. Wiping: faster convergence and higher reward than fixed impedance; mean wiping force 28 N; real-robot
  zero-shot 8/10. Door: fixed **low** impedance could not overcome friction; fixed high impedance succeeded but used
  higher, penalised forces. Stiffness ranges not given in the part read.
- **W16 Bogdanovic et al.** Joint-space impedance + desired position as the action; more robust than torque-output
  policies under contact uncertainty; a regularising reward on the impedance (abstract only).
- **W17 Beltran-Hernandez et al. (= L14, re-opened).** SAC outputs pose plus controller gains (e.g. "6 pose, 6 PD gains,
  and 1 stiffness value"), each mapped from [−1, 1] to [P_base − P_range, P_base + P_range]; "performance depends
  heavily on these values". A fail-safe layer skips actions without an IK solution or above a joint-velocity limit; an
  episode ends at once when contact force exceeds a maximum; −10 per safety violation. Real peg insertion (0.05 mm
  clearance) solved after ≈ 13k steps.
- **U05 CG-RL** (earlier update): RL outputs residual motion, rate and a gain that the controller clamps; 85.8 % vs
  fixed-gain 50.1 % (abstract).
- **W18 Kronander & Billard (T-RO 2016, DOI 10.1109/TRO.2016.2593492; search snippet only):** standard impedance
  stability arguments do not hold when stiffness and damping vary in time; a constraint relating stiffness, its rate and
  damping is proposed.

### 2.2 The tanh-squashed initial spread on a zero-mean residual (`INFERENCE`, computed here)

SB3's SAC actor produces a state-dependent log-std (clamped to [−20, 2]) and squashes a diagonal Gaussian with tanh
(W02, `FACT`). The project sets the log-std layer's weights to 0 and its bias to −1. Monte Carlo (4×10⁵ samples per
row) of a = tanh(u), u ~ N(0, σ²), per dimension:

| Pre-tanh σ (log σ) | Entropy, 6-D (nats) | std of a | Δp std | Tilt std | J7 std | Note |
|---|---|---|---|---|---|---|
| 0.85 (−0.16) | +4.1 | 0.58 | 1.74 mm | 1.16° | 0.87° | ≈ maximum entropy of a tanh-Gaussian; close to B1 |
| 0.37 (−1.0) | +1.75 | 0.33 | 0.99 mm | 0.66° | 0.49° | **current initial policy** |
| 0.090 (−2.4) | −6.0 | 0.088 | 0.27 mm | 0.18° | 0.13° | SB3 default target −dim(A) |
| 0.054 (−2.9) | −9.0 | 0.054 | 0.16 mm | 0.11° | 0.08° | target −1.5·dim(A) |
| 0.033 (−3.4) | −12.0 | 0.033 | 0.10 mm | 0.07° | 0.05° | target −2·dim(A) |

- At σ = 0.37 the 95th percentile of |a| is ≈ 0.62, i.e. ≈ 1.9 mm, 1.2° and 0.9° on single draws, re-drawn every
  50 ms. At K_P 4000 N/m, 1 mm of setpoint is ≈ 4 N.
- The zero mean is exactly B0 only for the deterministic policy. Every training transition carries this noise.
- **Whether α = 1 actually widened σ in the pilot is not known** (SB3 logs `train/ent_coef` but not the actor's
  log-std). It is the first thing to check (§8, E1).

---

## 3. Safe exploration near a good controller

### 3.1 SAC's temperature and target entropy

- **`FACT` (W01, SB3 source):** `ent_coef="auto"` → `init_value = 1.0` (`"auto_0.1"` starts at 0.1);
  `target_entropy="auto"` → `−prod(action_space.shape)` = −6 here; loss
  `−(log_ent_coef · (log_prob + target_entropy).detach()).mean()`. Defaults also include `use_sde=False`,
  `sde_sample_freq=−1`, and no actor delay (the actor is updated on every gradient step).
- **`FACT` (W03):** the −dim(A) target is SAC's published default (Appendix D, Table 1); max-entropy RL depends on reward
  scale, "the scaling factor has to be compensated by the choice of a suitable temperature", and "a sub-optimal
  temperature can drastically degrade performance". W29 (Meta-SAC, workshop paper, abstract) also reports SAC as "very
  sensitive" to the temperature.
- **`INFERENCE` (arithmetic):**
  - While entropy exceeds the target, Adam moves log α by about one learning rate (3×10⁻⁴) per update. From α = 1 that
    is ≈ 2.3k updates to 0.5, ≈ 7.7k to 0.1, ≈ 15k to 0.01 and ≈ 21k to 0.002. At UTD 1 (`gradient_steps = n_envs`),
    updates ≈ transitions, so roughly the first 10–20k of a 50k-step pilot run under a temperature that is large for
    this reward.
  - Per decision, α·H ≈ 1.75 at α = 1 against shaping rewards of order 10⁻² (progress ≈ 1/65 per decision on a U move)
    and action/smoothness penalties of 0.01. Accumulated in the soft value with γ = 0.995 (horizon ≈ 200), the entropy
    term is of order 10²; the task return is ≈ 6–7 (env spec §5.1). Early actor updates are therefore driven mainly by
    entropy, which pushes σ **up**, towards the B1-like regime of the first table row.
  - With a B0-only pre-fill (all stored actions exactly 0), the critic has no data on how Q varies with a, so ∂Q/∂a at
    a = 0 is an extrapolation of the network. Silver et al. (W04) note that a poor critic can make the residual policy
    worse ("the policy performance may degrade, since it is trained with reference to the critic") and train the
    critic alone during a burn-in until its loss is below a threshold. DAWN (U01) and WSRL (W27) both seed the online
    phase with base-policy rollouts to calibrate the value function; W27 attributes the collapse at the onset of
    fine-tuning to "a sudden divergence in the value function".
- **Practical knobs in SB3 (`FACT` from W01/W02, cost `INFERENCE`):** `ent_coef="auto_0.01"` (or a fixed float),
  `target_entropy=−9…−12`, or a fixed exploration σ (freeze the log-std layer and set `ent_coef=0`, i.e. TD3-like
  exploration with a SAC critic). Each is a constructor argument or a few lines in the policy class.

### 3.2 Structure of the noise

- **W19 gSDE (`FACT`):** "Sampling independently at each step leads to shaky behavior"; real systems "act as a low pass
  filter" so "consecutive perturbations may cancel each other, leading to poor exploration"; on a tendon robot "the
  high-frequency noise in the command was damaging the tendons". gSDE-8 with SAC matched or beat unstructured noise on
  three of four PyBullet tasks with a lower continuity cost (e.g. Hopper 2646 ± 45 vs 2434 ± 190; cost 2.4 vs 3.6). SB3
  SAC supports it (`use_sde`, `sde_sample_freq`, W01).
- **W20 pink noise (`FACT` at search/package level):** ICLR 2023 (spotlight per search results); pink (1/f) action noise
  outperformed white and OU noise across many environments for SAC and MPO; package `pink-noise-rl` 2.0.1 (MIT) swaps
  the SAC actor's distribution (`model.actor.action_dist = PinkNoiseDist(seq_len, action_dim)`). Paper not opened.
- **`INFERENCE` for G3:** the impedance loop (K_P 4000 N/m) low-pass filters a 20 Hz setpoint, so white 50 ms draws mostly
  add force jitter rather than exploring a new grasp. Correlated noise over a few decisions (≈ 0.2–0.5 s) explores
  "lean the pad 0.3 mm further" behaviours with less chatter. None of W19/W20 is a contact-rich residual study.

### 3.3 Guards, projections, constraints and early termination

| ID | Idea | What the source establishes (`FACT`) | Fit and cost here (`INFERENCE`) |
|---|---|---|---|
| W21 Dalal et al. 2018 | Safety layer that "analytically solves an action correction formulation per each state" from a learned linearised constraint model | Zero constraint violations where reward shaping failed (abstract) | A hand-written analogue fits: shrink Δψ and tilt as the measured τ_z peak approaches the 1 N·m stop, or as J7 lag approaches the 2° stall rule. Observation-only, deterministic, so it is part of the composite controller. Low-medium cost |
| W22 Alshiekh et al. | Shield before (list of safe actions) or after (override only unsafe ones) the learner, from a temporal-logic spec | Specification enforced during learning; conditions for keeping convergence discussed (abstract) | "Post-posed" shield ≈ the guard above; the logic-synthesis part is unnecessary |
| W23 Cheng et al. AAAI 2019 | RL + CBF controller + GP dynamics model | Safety with high probability during learning, any RL algorithm (abstract) | No usable barrier model of cube contact; poor fit |
| W24 CPO; W25 Ha et al. 2020; W26 Srinivasan et al. | Constrained policy optimisation; safety-constrained RL on a real quadruped; a safety critic learned on prior tasks constrains new learning | Near-constraint satisfaction per iteration (CPO); "substantially fewer safety incidents" (safety critic) — abstracts only | A Lagrangian cost on roll-back / guard events is possible but SB3 has no constrained SAC; medium-high cost. A pre-trained safety critic could be learned from B0/B1 data (`PROPOSAL`, untested) |
| W17, W13 | Early termination on force or workspace limits; fail-safe that skips infeasible actions | See §2.1 | G3 already terminates on certain failures (T3–T7). Per-move end checks are not yet used (§5) |
| W04 Silver et al. | Zero-initialised last layer; critic-only burn-in until critic loss < β = 1.0 | See §3.1 | Small SB3 subclass or an actor-lr schedule. Strong fit |

### 3.4 How much exploration noise does a contact-rich base tolerate?

- **No source measured this for a torque-level impedance base.** The closest evidence (`FACT`): Johannink et al. (W05,
  Siemens + Berkeley) show the hand-designed controller degrading under increasing actuator noise and bias while the
  residual policy kept performance; Policy Decorator (W11) states that unconstrained random exploration "often leads to
  failure in tasks requiring precise control"; U07 showed a residual reducing a 97.55 % base to 82.37 %.
- `INFERENCE`: the project can measure it directly and cheaply: B0 plus fixed zero-mean tanh-Gaussian noise at
  σ ∈ {0.37, 0.09, 0.03} on a fixed seed bank, no learning (E1 in §8). This "noise-tolerance curve" separates the two
  explanations of the training-rate drop (noise vs a shifted mean). It is the stochastic analogue of the earlier Q9
  bound pilot (B1 at several bounds).

---

## 4. Industry practice (publicly documented only)

| Company / group | Source | What is gated or bounded (`FACT`) | Level |
|---|---|---|---|
| Google X + DeepMind (X's robotics work became Intrinsic; Intrinsic not named in the paper) | W13 | Compliance from a custom impedance controller carries safety; action-space curriculum from small to large; termination on workspace exit and F/T limit (key-lock) | full (via summary) |
| Siemens (with UC Berkeley) | W05; earlier L01 | Residual added to a hand-designed controller; no bound or gate reported; ≈ 8,000 real samples (≈ 3 h) for block insertion; misaligned 2/20 → 15/20 | full (via summary) |
| NVIDIA (with USC, Stanford, UW) | W14 | Incremental targets into a task-space impedance controller; integrator with a leaky clamp against wind-up | partial |
| FANUC | W31 | "AI SERVO Tuning": machine learning tunes gain/filter, feed-forward and acc/dec **parameters** of the servo; no on-line learned action (vendor page; no safety statement) | vendor page |
| Intrinsic, ABB, Covariant, TRI | — | **Nothing found** in this session on how a learned component is gated or bounded on top of a classical controller | searches only |

`INFERENCE`: the documented industrial pattern is "learned component proposes, compliant classical layer disposes":
learning outputs targets or parameters with per-step limits; the low-level impedance, force limits and scripted
transitions (grasp, release) stay classical. G3 already follows the first half; the release is the exception.

---

## 5. Credit assignment of the release failures (`INFERENCE` from the env spec)

- The transition from a move's last decision to the next move's first decision contains P7, P8, the end checks and the
  next P2, and its shaping includes the move-end potentials (§5.1 notes). **The held last action is credited
  directly** with the roll-back effect; earlier actions only through bootstrapping. That part is reasonable.
- **The signal is small.** G2's roll-back limit is 1°. A 1–5° roll-back on a 90° move lowers P by ≈ 0.011–0.056
  (w_prog = 1); a 12–43° misalignment by ≈ 0.13–0.48 (U, U′) or ≈ 0.07–0.24 (U2, φ* = 180°). The ±5 terminal is paid
  once for three moves, after up to ≈ 200 further decisions (0.995²⁰⁰ ≈ 0.37), and does not say which move failed.
- Two direct fixes, both from oracle quantities that G2 already computes at each move end, introduce no new
  information to the actor and are not hackable beyond G2 itself: (i) a per-move term, e.g. −k if that move's G2
  checks (turn error ≤ 2°, roll-back ≤ 1°, drift ≤ 1°) fail; (ii) training-mode early termination with −5 when a move's
  end checks already make G2 failure certain (consistent with the §5.3 rule "terminate on any condition that makes G2's
  failure certain"). RUDDER (W28, abstract) is the general method for delayed rewards; it is heavier than needed here.
- Both are **reward/termination changes to a pre-registered contract**, so they need approval (`PROPOSAL`).

---

## 6. Mapping onto the candidate fixes

| Candidate | Evidence | SB3 / env cost | Fit and caveats (`INFERENCE`) |
|---|---|---|---|
| **(a) Narrower window: turn only, not release/hand-off** | W12 scripts the release; W10 time-gated hand-over; env spec's own rationale for P7–P8; failure locus | Small: a new `tail` mode in the residual hook. Gate must ramp, not step: a 3 mm step to 0 on a closed gripper is ≈ 12 N (env spec §3.3) | **Strong fit.** Proposed form: active P3–P5 at full scale, cosine ramp to exactly 0 over P6 (6 decisions), 0 in P7–P8. Possible cost: fewer levers for seating the layer during the hold. Testable without training (E2) |
| **(b) Roll-back penalty** | §5 arithmetic; W26/W24 for constraint framing (weak) | Small: reward term in `G3Env` | **Good fit** if expressed as G2's own per-move checks (not a hand-tuned angle score); pair with per-move early termination |
| **(c) Smaller bounds or warm-start of B0** | W11 (α trade-off), W13 (grow range), W04 (zero-init + burn-in), U01/W27 (warm-up data) | Bounds: a constant. Warm start: zero-init mean and B0 pre-fill already exist; missing: action-varied warm-up data and critic burn-in | Bounds alone do not remove the noise problem: the spread scales with the bound. **The warm-start is incomplete** because the pre-fill has a ≡ 0. Smaller bound on Δψ during P6 hold is a cheap partial |
| **(d) Better credit assignment** | §5; W28 (weak) | Small (per-move term) to large (RUDDER) | Per-move signal is the cheap version; γ 0.995 already gives a horizon ≈ episode length |
| **(e) Exploration settings** (new) | W01, W03, W29, §2.2 | Trivial: `ent_coef`, `target_entropy`, frozen log-std | **Strongest expected effect per unit cost**; first check the pilot's logs (E1) |
| **(f) Progressive exposure / scale curriculum** (new) | W11, W08, W13, W10 | Stochastic gate: SAC subclass to store the executed action. Scale ramp: env multiplier plus the scale in the observation (else the replay buffer mixes MDPs) | Good fit; adds one schedule hyperparameter to pre-register |
| **(g) Correlated noise** (new) | W19, W20 | gSDE: built-in flag, compatibility with the custom `AsymmetricSACPolicy` to be checked; pink: new MIT dependency | Medium fit; secondary to (e) |
| **(h) Observation-only guard margins** (new) | W21, W22, W17 | Low-medium: in the hook, using the noisy F/T and J7 lag the actor already observes | Targets the guard stop; must not read cube state (C1) |
| **(i) Impedance-gain residual** (new) | W15, W16, W17, U05; caution W18 | Medium: new action dims in `impedance()`; changes D2 (locked) | Plausible for release (lower stiffness → less drag) but changes the architecture and adds a stability check. Later ablation only |
| **(j) Weighted blending (CORE-RL, BCF), learned gates (TRANSIC)** | W06, W07, W09 | Medium-high (TD-error plumbing, ensembles, labels) | In residual form, a fixed λ is a scale on the bound; the adaptive versions are research projects in themselves |

---

## 7. Diagnostics that need no training (`PROPOSAL`)

These run on the existing pilot artefacts and B0, and decide which fix matters before any new training seed.

- **E1 — noise tolerance and the entropy trajectory.** (i) From the pilot's `sb3_log`, plot `train/ent_coef` against
  timesteps; load 2–3 checkpoints and evaluate the actor's log-std on a few hundred buffer observations (mean per
  dimension). (ii) Run B0 plus fixed zero-mean tanh-Gaussian noise (σ = 0.37, 0.09, 0.03; no learning; the same
  20–40 seeds; eval mode except the noise). **Falsifies** "exploration noise explains the training-rate drop" if
  B0 + σ 0.37 stays near B0's pass rate.
- **E2 — post-hoc release gate on the pilot policy.** Evaluate the pilot's deterministic policy twice on the same seeds:
  as is, and with its output multiplied by a gate that ramps to 0 over P6 and is 0 in P7–P8. **Falsifies** the
  release-exposure hypothesis (§0) if roll-back and misalignment failures persist under the gate. Add B1 with and
  without the gate as a second instrument.
- **E3 — per-move attribution.** From existing eval and training records, tabulate which move (1, 2, 3) and which phase
  first violated a G2 check, split by U/U′/U2, and the last P6 action's components on failing vs passing moves. Tests
  whether Δψ < 0 (lagging) or a held Δp/tilt precedes roll-back.

---

## 8. Ranked options for our case (`PROPOSAL`)

Ranking weighs expected effect on the observed failures, strength of evidence, cost in the SB3 setup, and whether a
locked decision changes. All need the user's approval and, where they change the reward, window or action, an update
to the env spec and pre-registration.

1. **Tame exploration and calibrate the critic before the actor moves.**
   - What: `ent_coef` starting at 0.01–0.05 (or fixed), `target_entropy` −9 to −12 (σ ≈ 0.05–0.03) or a fixed small σ;
     log-std bias −2.5 to −3; replace part of the a ≡ 0 pre-fill with B0 + small-noise transitions (σ ≈ 0.05); actor
     updates start after a critic burn-in (e.g. 5–10k gradient steps or a critic-loss threshold, W04).
   - Why: §3.1 arithmetic; W03 temperature sensitivity; W04, U01, W27 calibration; W11, W08 early-collapse evidence.
   - Cost: constructor arguments plus a small subclass or lr schedule for the burn-in.
   - Falsifiable test: E1 first; then two 10k-step learning runs (current settings vs the new ones), same seeds, with
     the rolling training pass rate and the actor log-std logged. Prediction: the new settings keep the training pass
     rate within the B0 + small-noise band of E1 for the first 10k steps; the current ones fall towards the
     B0 + σ 0.37/0.85 band.
2. **End the residual before release (narrower window, candidate a).**
   - What: full residual P3–P5, cosine ramp to 0 over P6, exactly 0 in P7–P8 (a new `tail` mode; old behaviour kept for
     comparison).
   - Why: W12; W10; the env spec's own reasons for excluding open-gripper phases; failure locus.
   - Cost: small, environment side; the MDP stays consistent because the gate depends on the observed phase.
   - Falsifiable test: E2 on the existing policy, then B1 with and without the gate on 20–40 seeds. Prediction: the
     gate removes most roll-back and misalignment failures and does not reduce B0's rate (it is exactly B0 at a ≡ 0).
3. **Per-move failure signal (candidates b and d).**
   - What: at each move end, add −k (k ≈ 2–5) when that move's G2 checks fail, and in training mode terminate with −5
     when the failure already makes G2 failure certain; evaluation unchanged.
   - Why: §5; spec §5.3's own termination rule.
   - Cost: small.
   - Falsifiable test: replay existing training episodes offline and compute how often per-move failures occur in
     moves 1–2 (they currently continue for up to two more moves); then a matched 10k-step run. Prediction: lower
     variance of returns and fewer late-move failures at equal steps.
4. **Progressive exposure or scale curriculum (part of candidate c).**
   - What: either Policy-Decorator-style ε (residual executed with probability ε per move, ε 0 → 1 over H ≈ 20–50k
     transitions) with the executed action stored, or a bound multiplier 0.25 → 1 grown when the rolling pass rate stays
     within a margin of B0 (W13) and fed to the observation.
   - Why: W11, W13, W08, W10.
   - Cost: medium (SAC subclass or observation change).
   - Falsifiable test: compare with option 1 alone at 20–30k steps; keep only if it adds to option 1.
5. **Temporally correlated exploration.**
   - What: gSDE (`use_sde=True`, `sde_sample_freq` ≈ 4–10 decisions) or pink noise; or simply sample the exploration
     noise once per 2–5 decisions.
   - Why: W19, W20; impedance low-pass filtering (`INFERENCE`).
   - Cost: low-medium (check the custom policy's compatibility; pink adds a pinned MIT dependency).
   - Falsifiable test: E1-style noise-tolerance run with correlated vs white noise at the same per-draw σ.
6. **Observation-only guard margins and a lower J7 bound in P6.**
   - What: scale Δψ and tilt by a factor that falls to 0 as the measured τ_z peak approaches 0.9 N·m or the J7 lag
     approaches 1.5°; optionally Δψ ±0.75° in P6.
   - Why: W21, W22, W17; the observed guard stop.
   - Cost: low-medium; must use actor-visible signals only.
   - Falsifiable test: count guard stops under B1 with and without the margin on the same seeds.
7. **Impedance-gain residual (later ablation, needs a D2 decision).**
   - What: one or two extra dimensions scaling K_P (e.g. 0.5–1.0) during P6 only, damping kept critical.
   - Why: W15, W16, W17, U05; caution W18.
   - Cost: medium plus a stability check (energy/tank or a bound on dK/dt).
   - Falsifiable test: scripted, not learned: B0 with K_P scaled to 0.5 in P6 on the stress-map seeds. If roll-back
     failures do not change, drop the idea.
8. **Not recommended now:** CORE-RL/BCF blending, learned gates, CBFs, constrained SAC. Evidence exists (W06, W07,
   W09, W23–W26), but the cost is high and options 1–3 address the same failure more directly.

Pre-registration note (`INFERENCE`): every option above changes the trained arm, not B0, so the paired B0-vs-B2
evaluation design of the earlier update (§5 item 7) is unaffected. The no-harm set on G2's nominal distribution is the
check that matters most for options 1, 2 and 4.

---

## 9. Source register (all accessed 2026-11-29)

Levels: **full** = HTML full text through a summarising fetch; **partial** = first ≈ 100,000 characters;
**abstract** = arXiv abstract page only; **code** = source file on GitHub; **vendor** = company web page;
**snippet** = search results only, page not opened.

| ID | Citation | Identifier / URL opened | Level | What it actually establishes (for this review) |
|---|---|---|---|---|
| W01 | Stable-Baselines3, `stable_baselines3/sac/sac.py` (master) | https://raw.githubusercontent.com/DLR-RM/stable-baselines3/master/stable_baselines3/sac/sac.py | code | `ent_coef="auto"` → α₀ = 1.0; `"auto_x"` → α₀ = x; target entropy −prod(shape); entropy loss form; `use_sde`, `sde_sample_freq=-1` defaults; actor updated every gradient step |
| W02 | Stable-Baselines3, `stable_baselines3/sac/policies.py` (master) | https://raw.githubusercontent.com/DLR-RM/stable-baselines3/master/stable_baselines3/sac/policies.py | code | Log-std from a state-dependent linear layer, clamped to [−20, 2]; squashed diagonal Gaussian |
| W03 | T. Haarnoja, A. Zhou, K. Hartikainen, G. Tucker, S. Ha, J. Tan, V. Kumar, H. Zhu, A. Gupta, P. Abbeel, S. Levine, "Soft Actor-Critic Algorithms and Applications", 2018 | arXiv:1812.05905; https://arxiv.org/abs/1812.05905 ; https://ar5iv.labs.arxiv.org/html/1812.05905 | abstract + partial | Automatic temperature tuning; target entropy −dim(A) (Appendix D Table 1); reward-scale/temperature sensitivity statements |
| W04 | T. Silver, K. Allen, J. Tenenbaum, L. Kaelbling, "Residual Policy Learning", 2018 | arXiv:1812.06298; https://ar5iv.labs.arxiv.org/html/1812.06298 | full | Zero-initialised last layer; critic-only burn-in until critic loss < 1.0 because a poor critic degrades the policy |
| W05 | T. Johannink, S. Bahl, A. Nair, J. Luo, A. Kumar, M. Loskyll, J. Aparicio Ojea, E. Solowjow, S. Levine, "Residual Reinforcement Learning for Robot Control", 2018 (Siemens, UC Berkeley, TU Hamburg) | arXiv:1812.03201; https://ar5iv.labs.arxiv.org/html/1812.03201 | full | Additive residual, no bound or gate reported; real block insertion 2/20 → 15/20 (misaligned), ≈ 8k samples; base degrades under actuator noise |
| W06 | R. Cheng, A. Verma, G. Orosz, S. Chaudhuri, Y. Yue, J. W. Burdick, "Control Regularization for Reduced Variance Reinforcement Learning", ICML 2019 | arXiv:1905.05380; https://arxiv.org/abs/1905.05380 ; https://ar5iv.labs.arxiv.org/html/1905.05380 | abstract + partial | Mixing formula with λ, adaptive λ from TD error, bias/variance bounds, intermediate λ best |
| W07 | K. Rana, V. Dasagi, J. Haviland, B. Talbot, M. Milford, N. Sünderhauf, "Bayesian Controller Fusion", 2021 (IJRR 2023 per arXiv comment) | arXiv:2107.09822; https://arxiv.org/abs/2107.09822 ; https://ar5iv.labs.arxiv.org/html/2107.09822 | abstract + partial | Inverse-variance fusion of prior and 10-SAC ensemble; σ_d sweep; prior dominates in unknown states. (The paper's text and table percentages appeared inconsistent in the fetched summary; not relied on) |
| W08 | L. Dodeja, K. Schmeckpeper, S. Vats, T. Weng, M. Jia, G. Konidaris, S. Tellex, "Accelerating Residual Reinforcement Learning with Uncertainty Estimation", 2025 (v2 2026) | arXiv:2506.17564; https://arxiv.org/abs/2506.17564 ; https://arxiv.org/html/2506.17564v2 | abstract + full | Residual executed only above an uncertainty threshold decaying to 0; early-dip evidence; decay-rate trade-off |
| W09 | Y. Jiang, C. Wang, R. Zhang, J. Wu, L. Fei-Fei, "TRANSIC: Sim-to-Real Policy Transfer by Learning from Online Correction", 2024 | arXiv:2405.10315; https://arxiv.org/html/2405.10315 | partial | Learned binary gate trained on human-intervention data ≈ human gating (81 % vs 82 %) |
| W10 | I. Uchendu et al., "Jump-Start Reinforcement Learning", 2022 | arXiv:2204.02372; https://arxiv.org/abs/2204.02372 ; https://ar5iv.labs.arxiv.org/html/2204.02372 | abstract + partial | Guide policy for h steps then learner; curriculum shrinking h on a performance threshold; random-h variant |
| W11 | X. Yuan et al., "Policy Decorator", 2024 (= L06, re-opened) | arXiv:2412.13630; https://arxiv.org/html/2412.13630 | partial | Residual bound α and its trade-off; progressive ε schedule 0 → 1 over H; "too-small H" failure statement |
| W12 | T. Liu, R. A. Patamia, B. Champion, A. Cosgun, R. Dazeley, "Hybrid Residual Reinforcement Learning for Contact-Rich Robotic Book Insertion", 2026 (= U06, re-opened) | arXiv:2609.19962; https://arxiv.org/html/2609.19962 | full | "Hybrid" = additive + clip; residual not active in the scripted release; per-unit action scales; residual L2 0.01; no bound ablation or scale curriculum |
| W13 | J. Luo, O. Sushkov, R. Pevceviciute, W. Lian, C. Su, M. Vecerik, N. Ye, S. Schaal, J. Scholz, "Robust Multi-Modal Policies for Industrial Assembly via Reinforcement Learning and Demonstrations: A Large-Scale Study", 2021 (Google X, DeepMind) | arXiv:2103.11512; https://ar5iv.labs.arxiv.org/html/2103.11512 | full | Action-space curriculum small → exponentially larger; impedance controller as safety; workspace and F/T termination; 99.8 % over 13,096 trials |
| W14 | B. Tang, M. A. Lin, I. Akinola, A. Handa, G. S. Sukhatme, F. Ramos, D. Fox, Y. Narang, "IndustReal: Transferring Contact-Rich Assembly Tasks from Simulation to Reality", 2023 | arXiv:2305.17110; https://ar5iv.labs.arxiv.org/html/2305.17110 | partial | Incremental targets into task-space impedance; PLAI and leaky PLAI against wind-up |
| W15 | R. Martín-Martín et al., "Variable Impedance Control in End-Effector Space: An Action Space for Reinforcement Learning in Contact-Rich Tasks", IROS 2019 (= L10, re-opened; full author list not re-checked) | arXiv:1906.08880; https://ar5iv.labs.arxiv.org/html/1906.08880 | full | Pose deltas + per-axis gains at 20 Hz; wiping and door results; 28 N mean wiping force; real 8/10 |
| W16 | M. Bogdanovic, M. Khadiv, L. Righetti, "Learning Variable Impedance Control for Contact Sensitive Tasks", 2019/2020 | arXiv:1907.07500; https://arxiv.org/abs/1907.07500 | abstract | Joint impedance + desired position as action; more robust than torque output under contact uncertainty |
| W17 | C. Beltran-Hernandez et al., "Learning Force Control for Contact-rich Manipulation Tasks with Rigid Position-controlled Robots", 2020 (= L14, re-opened; full author list not re-checked) | arXiv:2003.00628; https://ar5iv.labs.arxiv.org/html/2003.00628 | full | SAC on pose + gains in [base ± range]; fail-safe layer; force-limit termination; −10 violation penalty; real 0.05 mm peg after ≈ 13k steps. (Fetched text gave 206 → 121 collisions with "about 70 % fewer"; the arithmetic does not match; not relied on) |
| W18 | K. Kronander, A. Billard, "Stability Considerations for Variable Impedance Control", IEEE T-RO 32(5):1298–1305, 2016 | DOI 10.1109/TRO.2016.2593492 (from search results; EPFL page refused the fetch) | snippet | Time-varying impedance breaks standard stability arguments; a stiffness/rate/damping constraint is proposed |
| W19 | A. Raffin, J. Kober, F. Stulp, "Smooth Exploration for Robotic Reinforcement Learning" (gSDE), CoRL 2021 (PMLR 164, 2022) | arXiv:2005.05719; https://arxiv.org/abs/2005.05719 ; https://ar5iv.labs.arxiv.org/html/2005.05719 | abstract + full | White step noise is jerky and filtered away by real systems; gSDE + SAC results and continuity cost |
| W20 | O. Eberhard, J. Hollenstein, C. Pinneri, G. Martius, "Pink Noise Is All You Need: Colored Noise Exploration in Deep RL", ICLR 2023 | https://pypi.org/project/pink-noise-rl/ (opened); ICLR/OpenReview/MPI pages refused or blocked | snippet + package page | Pink noise outperformed white/OU for SAC/MPO (search summary); SB3 integration and MIT license (package page) |
| W21 | G. Dalal, K. Dvijotham, M. Vecerik, T. Hester, C. Paduraru, Y. Tassa, "Safe Exploration in Continuous Action Spaces", 2018 | arXiv:1801.08757; https://arxiv.org/abs/1801.08757 | abstract | Per-state analytic action correction from a learned linearised constraint model; zero violations claimed |
| W22 | M. Alshiekh, R. Bloem, R. Ehlers, B. Könighofer, S. Niekum, U. Topcu, "Safe Reinforcement Learning via Shielding", 2017 | arXiv:1708.08611; https://arxiv.org/abs/1708.08611 | abstract | Pre- and post-posed shields from a temporal-logic spec |
| W23 | R. Cheng, G. Orosz, R. M. Murray, J. W. Burdick, "End-to-End Safe RL through Barrier Functions for Safety-Critical Continuous Control Tasks", AAAI 2019 | arXiv:1903.08792; https://arxiv.org/abs/1903.08792 | abstract | RL + CBF + GP model; high-probability safety during learning |
| W24 | J. Achiam, D. Held, A. Tamar, P. Abbeel, "Constrained Policy Optimization", ICML 2017 | arXiv:1705.10528; https://arxiv.org/abs/1705.10528 | abstract | Near-constraint satisfaction per iteration |
| W25 | S. Ha, P. Xu, Z. Tan, S. Levine, J. Tan, "Learning to Walk in the Real World with Minimal Human Effort", 2020 | arXiv:2002.08550; https://arxiv.org/abs/2002.08550 (PDF fetched but unreadable) | abstract | A "safety-constrained RL framework" on a real quadruped; algorithm details not verified |
| W26 | K. Srinivasan, B. Eysenbach, S. Ha, J. Tan, C. Finn, "Learning to be Safe: Deep RL with a Safety Critic", 2020 | arXiv:2010.14603; https://arxiv.org/abs/2010.14603 | abstract | Safety learned on prior tasks constrains new learning; fewer incidents |
| W27 | Z. Zhou, A. Peng, Q. Li, S. Levine, A. Kumar, "Efficient Online RL Fine-Tuning Need Not Retain Offline Data" (WSRL), ICLR 2025 | arXiv:2412.07762; https://arxiv.org/abs/2412.07762 | abstract | Value divergence at the onset of fine-tuning; warm-up rollouts recalibrate Q |
| W28 | J. A. Arjona-Medina, M. Gillhofer, M. Widrich, T. Unterthiner, J. Brandstetter, S. Hochreiter, "RUDDER: Return Decomposition for Delayed Rewards", 2018 | arXiv:1806.07857; https://arxiv.org/abs/1806.07857 | abstract | Reward redistribution for delayed rewards |
| W29 | Y. Wang, T. Ni, "Meta-SAC: Auto-tune the Entropy Temperature of Soft Actor-Critic via Metagradient", ICML AutoML workshop 2020 | arXiv:2007.01932; https://arxiv.org/abs/2007.01932 | abstract | SAC "very sensitive" to temperature; SAC-v2 auto-tuning has limitations |
| W30 | H. Zhang, R. Dai, G. Solak, P. Zhou, N. Tsagarakis, Y. She, A. Ajoudani, "Safe Learning for Contact-Rich Robot Tasks: A Survey ...", 2025 (v4 2026; npj Robotics per arXiv) | arXiv:2512.11908; https://arxiv.org/abs/2512.11908 | abstract | Taxonomy: safe exploration vs safe execution; constrained RL, risk-sensitive, uncertainty-aware, CBF, MPC safety shields. Pointer for further reading; nothing relied on |
| W31 | FANUC America, "AI Servo Tuning" product page | https://www.fanucamerica.com/products/software/ai-servo-tuning | vendor | ML tunes gain/filter, feed-forward, acc/dec parameters of the servo; no safety statement |
| W32 | L. Fu, H. Huang, L. Berscheid, H. Li, K. Goldberg, S. Chitta, "Safe Self-Supervised Learning in Real of Visuo-Tactile Feedback Policies for Industrial Insertion", 2022 (ICRA 2023 per search) | arXiv:2210.01340; https://arxiv.org/abs/2210.01340v2 | abstract | Two-phase decomposition; F/T for safe data collection; 45/45 vs online TD3 0/45 |

No DOIs were checked except W18's (from search results). Venues are as on the arXiv page unless marked "per search" or
"per arXiv comment". Opened but **not used** (the page did not establish what was searched for): Cal-QL
(arXiv:2303.05479, abstract gives no fine-tuning-dip mechanism), DynaForge (arXiv:2609.25631, abstract does not
confirm a phase-gated residual), Abu-Dakka & Saveriano review (arXiv:2010.06246, abstract silent on stability),
Scherzinger et al. (arXiv:2303.12440, off-topic).

---

## 10. Searches that came up empty, and limits

**Empty in this session:** residual RL trained through a gripper **release** or hand-off; a measured noise-tolerance
curve of a torque-level impedance controller under exploration noise; a study of SAC's initial temperature or target
entropy for a residual on a strong base; public documentation by Intrinsic, ABB, Covariant or TRI of how learned
components are gated or bounded on top of classical control (one Intrinsic patent appeared in search, US 12,384,039 B2,
but its page returned 404 and it is not relied on); a residual over an impedance base with a separate roll-torque law.

**Limits.**
- One session, one day; search coverage is limited, and absence above is absence in these searches.
- All "full" and "partial" levels were read through a summarising fetch; numbers were not checked against PDFs.
- The pilot facts in §0 come from the caller, not from this review's reading of logs.
- The entropy and temperature arithmetic in §2.2 and §3.1 is an approximation (Adam step ≈ learning rate while the
  gradient sign is constant; reward magnitudes from the env spec, not the pilot's logs). E1 checks it.
- Nothing here is shown for a Rubik's cube, a magnet detent, or a torque-level impedance base with a J7 roll law; every
  transfer to G3 is `INFERENCE`.
