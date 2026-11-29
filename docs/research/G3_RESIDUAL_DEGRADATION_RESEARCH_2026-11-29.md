# G3: why a residual policy can degrade a good base controller, and the fixes in the literature

**Date:** 2026-11-29 · **Status:** literature review only. Nothing here is a `VALIDATED_RESULT`. No simulation was run,
no code, specification, pre-registration or decision was changed, and every `PROPOSAL` needs the user's approval. It
extends [`G3_RL_LITERATURE_UPDATE_2026-11-28.md`](G3_RL_LITERATURE_UPDATE_2026-11-28.md) (sources U01–U33) and
[`CONTACT_AND_RL_FINDINGS.md`](CONTACT_AND_RL_FINDINGS.md) (S50, S51, L01–L34). It does not repeat their results; where
a source already listed there is re-used, only the **new detail** read for this question is given (e.g. U01, U06, L06).

**Question (from the main session).** In the unscored 50k-step SAC pilot (2026-11-29), the residual made B0 worse.
Which methods do academia and industry use to keep a residual or fine-tuned RL policy from degrading a good base
controller, how strong is the evidence, what does each cost in SB3 SAC, and which fit G3?

**How it was made.** One session, no subagents. Every source in §9 was opened in this session (arXiv abstract page,
arXiv/ar5iv HTML full text, an institutional repository record, or official documentation) through a fetch tool that
returns a **model-written summary** of the page. "Full" therefore means "HTML full text read through a summarising
fetch"; quotations are as that tool returned them. Long pages were read only to about 100,000 characters ("partial").
Three PDFs (Silver et al., PIRLNav, Wexler et al.) could not be decoded by the tool; Silver et al. was then read via
ar5iv HTML, PIRLNav is **not relied on**, and Wexler et al. is used at **abstract level** only. Access date for every
source: **2026-11-29**. No DOI was resolved except where a repository record printed it.

**Tags:** `FACT` (stated in the source at the access level in §9, or read from this repository / the installed
library), `INFERENCE` (this review's reasoning), `PROPOSAL` (a suggestion for the user). Source IDs **RD01–RD35** are
new.

## 0. The pilot facts this review starts from
`FACT` as reported by the main session for the unscored pilot (not re-checked by this review):
- B0 passes the G2 check in about 73–78 % of 3-move U-family episodes; every B0 failure is core rotation > 2° (P-150:
  24/33 on pilot seeds).
- Residual SAC, 50k steps, 8 environments: training-phase pass rate 22–42 % (stochastic policy, training seeds).
  Deterministic policy on the first pilot seeds: 1/8 (50k model), 0/8 (30k model); B0 4/8 on the same seeds.
- New failure modes not seen with B0: layer roll-back after the turn; wrong final cube state with cubies 12–43°
  misaligned; a guard stop. They appear around release/hand-off and on U2 moves.

`FACT` from this repository and the installed library (SB3 2.9.2, checked 2026-11-29):
- `train.py`: `learning_starts=0`, `gradient_steps = n_envs` (update-to-data ratio 1), `ent_coef="auto"`,
  `target_entropy` default (`"auto"` = −dim(A) = −6), critic LayerNorm, actor mean zero-initialised, actor log-std
  bias −1 (σ = e⁻¹ ≈ 0.37 in normalised units before tanh), 10k zero-residual B0 transitions pre-filled.
- **SB3 2.9.2 `SAC.train()` steps the entropy coefficient, the critic and the actor on every gradient step**
  (`sac.py` lines 252, 277, 290); SAC has **no actor delay** parameter (TD3 has `policy_delay`). `SAC.__init__` in
  2.9.2 **does** take `n_steps` (n-step returns), `use_sde`, `sde_sample_freq`, `target_update_interval` (RD32).
- `PHASE_3_G3_ENV_SPEC.md` §2.2, §3.5: the residual is computed in P3–P6 (close, dwell, roll, hold). In **P7 (gripper
  opens, 0.3 s) the last action is held**; in P8 (1 s roll-back of arm B with the gripper open) it ramps to 0 on a
  cosine. The step after a move's last decision therefore spans P7, P8, the end-of-move checks and the next move's P2.
- `PHASE_3_G3_ENV_SPEC.md` §5.1: progress, slip, rotation and drift are per-move potential differences evaluated at
  the end of each move **after** the roll-back; ±5 is paid once, after move 3; γ in the pilot 0.995 (the spec proposed
  0.99).

`INFERENCE` from these facts:
- At step 0 the critic has only seen a ≡ 0. Its action-gradient ∂Q/∂a at a = 0, which drives the very first actor
  updates, is pure extrapolation. This is exactly the condition that RD01, RD03, RD13 and RD05 identify as the cause of
  the early "unlearning" dip (§1).
- The initial stochastic policy is B0 plus i.i.d. per-decision noise of about 0.35 of each bound
  (tanh(0.37) ≈ 0.35): ≈ ±1.1 mm, ±0.7° tilt, ±0.5° J7 at 1σ, re-drawn every 50 ms. The training-phase pass rate
  therefore mixes exploration noise with learned degradation; the two have not been separated.
- If SAC's entropy tuning reaches its default target (−6 for 6 dimensions), the per-dimension σ settles near
  e^(−1−1.42) ≈ 0.09 before tanh, i.e. about a quarter of the initial noise. Until then, noise remains large.
- A held residual during P7 acts while the pads separate from the layer; a residual that pushes the pads into the
  layer, tilts them or offsets J7 can keep contact while arm B rolls back in P8. That is a plausible mechanism for the
  new "roll-back after the turn" failure. It is **not verified**; §7 lists the check.

## Summary
1. **The early drop is a known, named phenomenon with a well-supported cause.** Off-policy actor–critic initialised
   at a good policy degrades at the start of training because the actor follows a critic that has not yet learned the
   value of actions away from the prior: "If we begin with a perfect initial policy and a poor critic, the policy
   performance may degrade, since it is trained with reference to the critic" (RD01, residual RL, 2018). The same is
   reported for initialising from pretrained policies (RD03 JSRL: naive initialisation "often works poorly, especially
   for value-based methods"; RD13: degradation from value "extrapolation error" on actions the behaviour policy never
   took; RD05, RD04, RD06 in offline-to-online RL). (`FACT`)
2. **No single fix is shown to remove it, and some fixes conflict.**
   - A critic-only burn-in "mitigated the drop" (RD01).
   - But freezing the actor for 10k or 30k steps did not prevent a dip after unfreezing (RD05).
   - Explicit critic warm-up under SAC's soft-Q target collapsed the Q-values for a near-deterministic residual
     ("entropy dominance", RD08 = U01). Base-policy transitions in the buffer were sufficient there.
   - Conservative critic changes (Cal-QL) need an offline pre-trained critic, which G3 does not have. (`FACT` +
     `INFERENCE`)
3. **The methods with the most direct support for "do not leave the base where it is good" restrict how much and
   where the residual acts, rather than how the critic is trained:**
   - a small bounded residual plus a schedule that executes base-only actions early (RD07 = L06: "Bounded residual
     action is essential"; a too-small schedule H "can lead to complete failure due to aggressive exploration");
   - an explicit pull towards the prior in the actor objective (RD15 CORE-RL; RD11 TD3+BC; RD09 Q-filter);
   - keeping the frozen prior as a selectable option (RD06 PEX: freezing the prior "is important");
   - phase gating with a scripted release (RD35 = U06, the closest analogue: xArm7, bounded residual; "the release
     transition is scripted").
   (`FACT`)
4. **Industry documents gating, conservative action spaces and stopping rules, not clever critics.**
   - Google X/DeepMind's NIST study (RD27): HDMI action space "quite small and conservative", grown "as the policy
     becomes reliable"; episodes terminated on workspace exit or F/T over a limit.
   - Siemens/Berkeley (RD02): RL exploration called "a safety concern" in manufacturing.
   - NVIDIA FORGE (RD28): policies conditioned on a maximum allowable force.
   - Uncertainty-gated fallback to the classical controller (RD20–RD22, academic with industry co-authors).
   - No public document from Covariant, FANUC, ABB, MERL or Toyota Research Institute on residuals over classical
     controllers was found (§8).
   (`FACT`)
5. **For G3 (`INFERENCE`):** the pilot shows three separable problems: (i) actor moving on an ungrounded critic from
   step 0 with UTD 1 and no actor delay; (ii) large white exploration noise during training; (iii) a residual that is
   held through the release (P7) and then whose consequences are credited to one held action. The ranked options (§6)
   address them in order of evidence and cost: release-safe residual window, anchoring the actor to zero, a bound /
   execution schedule, critic-first updates, then credit-assignment changes. Two cheap diagnostics (§7) should come
   first, because the training-phase rate does not yet separate noise from learning.

## 1. Mechanisms of degradation (what the literature says, and whether it matches the pilot)
| # | Mechanism | Evidence (`FACT`) | Match to pilot (`INFERENCE`) |
|---|---|---|---|
| M1 | **Ungrounded critic steers the actor away from a good prior** | RD01: zero-initialised residual "should never make a good initial policy worse", yet without burn-in "performance of RPL drops early in training before quickly recovering". RD03 Fig. 2: actor performance decays because "the untrained critic provides a poor learning signal". RD13: warm-start degradation from value extrapolation error (abstract); that on-policy VPG/PPO/PPG did not show it comes only from a search-engine summary (`UNVERIFIED`). RD05: "sudden divergence in the value function at the onset of fine-tuning". RD04: CQL "unlearns the offline initialization" | Strong. Prefill is a ≡ 0 only; the actor updates on every gradient step from step 0 (§0). The deterministic policy got worse between B0 (4/8) and 30k (0/8), then 1/8 at 50k: the "dip, then maybe recover" shape of RD01/RD04, but 8 seeds cannot show a trend |
| M2 | **Exploration noise itself degrades a good base** | RD07: a randomly initialised residual makes the agent "exhibit highly random behavior"; "the base policy alone … can be more reliable during the early stages"; too-fast exploration schedule → "complete failure". RD02: RL "shows a broader spatial variance during training", "potentially dangerous in hardware". RD30 gSDE: step-based noise "leads to jerky motion patterns on real robots" | Likely for the training-phase rate (22–42 %), which is measured with the stochastic policy. Not for the deterministic evaluation |
| M3 | **Residual active where it has no information or leverage** | RD35 (U06): the residual controls "grasped insertion and post-release seating"; "the release transition is scripted"; forward motion allowed only when aligned | The pilot's new failures cluster at release (P7 hold, P8 roll-back) and U2. The spec already excludes P0–P2; it holds the last action through P7 |
| M4 | **Forgetting / no anchor to the prior** | RD16: fine-tuning deteriorates states not visited early; "standard knowledge retention techniques mitigate" it (abstract). RD15: regularising to a control prior reduces variance; very high λ "heavily constrain[s] learning" | Partial. Every episode visits all phases, but U2 and move-3 states are rarer; the only anchor to zero is the reward's ‖a‖² term (weight 0.01), which acts through the critic, not on the actor directly |
| M5 | **Long horizon, sparse terminal, coarse credit** | RD17 THOR, RD18 HuRL: a good shaping potential lets a shorter horizon suffice (abstracts). RD19: a lower γ acts as a regulariser with limited data (abstract). U02: n-step 3 in a residual setting | Plausible. γ 0.995 over ≈ 200 decisions; ±5 paid only after move 3; the outcome of P7–P8 is credited to the one held action |

## 2. Methods, evidence, SB3 cost, and fit
Cost scale for SB3 2.9.2 SAC with the project's custom `AsymmetricSACPolicy`:
- **trivial** = a constructor argument;
- **low** = < 50 lines (a callback or a `SAC.train()` subclass) plus tests;
- **moderate** = new policy or replay class, or an environment-contract change;
- **high** = a different algorithm family.

### 2.1 Initialisation and critic-first training
| Method | Problem it targets | Evidence strength (`FACT`) | SB3 cost | Fit (`INFERENCE`) |
|---|---|---|---|---|
| **Zero-initialised residual** (RD01 last layer = 0; DAWN, Res-HIL, U06 in the earlier review) | Residual must start as B0 | Universal in the residual papers; RD01 states it is not sufficient on its own (drop still seen) | Done | Already in place |
| **Critic burn-in with actor frozen until critic loss < β** (RD01, β = 1.0) | M1 | Sim only, MuJoCo Fetch-type tasks, DDPG+HER; "decreasing the burn-in parameter β mitigated the drop but did not significantly affect the time to convergence"; no numbers for the drop size | Low: subclass `SAC.train()` to skip the actor (and entropy) step while a counter or loss criterion holds | Good fit to M1, but see the next two rows; must not be the only change |
| **Freeze actor N steps** (RD05 App. F, N = 10k/30k) | M1 | Offline-to-online D4RL-type tasks: "the policy still suffers a dip after it is unfrozen" | Low | Counter-evidence: freezing alone did not prevent the dip. The likely reason (`INFERENCE`) is that the buffer still contains only prior-policy actions when the actor unfreezes |
| **Explicit soft-Q warm-up for SAC residuals** (RD08 = U01 §3.1.2) | M1 | ManiSkill/Adroit, 8 seeds: explicit warm-up variants (soft Q auto α, fixed α, hard Q) "fail to improve sample efficiency and often make it worse" than implicit warm-up; soft-Q values collapse because of "entropy dominance" with a near-deterministic residual; α diverged under auto-tuning | — | Caution for any G3 burn-in: with SAC, keep α fixed or exclude the entropy term during burn-in, and monitor Q against B0 Monte-Carlo returns. G3's initial σ ≈ 0.37 is not "minimal variance", so the effect is likely smaller here, but untested |
| **Implicit warm-up: base-policy transitions in the replay buffer** (RD08 = U01, default 20k; RD05 WSRL 5k rollouts of the pretrained policy before any update) | M1 | U01: without it, PegInsertionSide "fails entirely". RD05: 5k warm-up steps, ablated 1k/5k/20k; "too long adds offline-like data that slows online improvement" | Done (10k) | Already in place, and the dip still happened. **Gap:** the G3 prefill is exactly a = 0, so it carries no information about ∂Q/∂a. A prefill of B0 plus small random residuals (a B1 at reduced scale) would ground the action-gradient around 0. Not tested in the literature for residuals |
| **Actor update delay / UTD > 1** (TD3 `policy_delay`; RD05 uses UTD 4 with actor delay 4; RD10 RLPD UTD 20; U02 UTD 4) | M1, sample efficiency | Benchmarks (RD05, RD10); residual (U02, Robomimic/DexMimicGen) | Low (subclass `train()` to step the actor every k-th gradient step; raise `gradient_steps`) | Good fit. The simulator is the bottleneck (2.65 decisions/s at 8 environments, P-150), so extra critic updates are almost free |
| **Critic LayerNorm, critic ensembles** (RD10: LayerNorm bounds Q "even for actions outside the dataset"; ensemble of 10 best regulariser) | M1 (extrapolation) | Benchmarks; U01/U02 residual | LayerNorm done; ensembles = moderate (custom critic, `n_critics` exists in SB3 policies) | LayerNorm in place. `n_critics` > 2 is a cheap next step |
| **Calibrated / conservative critics** (RD04 Cal-QL; CQL; RD14 PORL re-initialises Q online) | M1 after offline pre-training | D4RL etc.: Cal-QL improves its offline initialisation by 106.9 % aggregate vs CQL 71.0 %, IQL 37.7 %, AWAC 23.7 % (Table 1) | High (needs an offline-trained conservative critic) | Poor fit: G3 has no offline critic. The **idea** transfers: B0's Monte-Carlo returns from the prefill give a reference value; a critic far below or above them at a = 0 is a red flag (a diagnostic, not a method) |

### 2.2 Keeping the actor close to the base ("prior = zero action")
For a residual, "the behaviour policy" of the offline literature is B0 itself, and "behaviour cloning to the base" is
simply **a pull of the residual towards 0** (`INFERENCE`).

| Method | Problem it targets | Evidence (`FACT`) | SB3 cost | Fit (`INFERENCE`) |
|---|---|---|---|---|
| **TD3+BC-style actor regulariser** (RD11): maximise λQ(s,π(s)) − (π(s) − a)², λ = α / mean\|Q\|, α = 2.5, state normalisation | OOD actions in offline RL | NeurIPS 2021, D4RL; matches state of the art, halves run time | Low: in a `SAC.train()` subclass add β·‖π_mean(s)‖² (target a = 0) to the actor loss, with Q-scale normalisation as in RD11 | Good. Directly encodes "stay at B0 unless the critic is confident". Needs a schedule (decay β) or it caps improvement (RD15, RD14 notes on BC regularisers) |
| **Q-filtered BC** (RD09): BC loss "only to states where the critic" rates the demonstrator action higher, i.e. 1[Q(s,a_demo) > Q(s,π(s))] | BC term pulling against a better policy | ICRA 2018, simulated block stacking; "the method without filtering is slower to learn"; mixed results on longer tasks; no numbers | Low: one extra critic evaluation at a = 0 per batch | Very good conceptual fit: penalise the residual only where Q(s,0) > Q(s,π(s)). The critic is asymmetric (privileged), which is allowed in training; it is not used at evaluation |
| **CORE-RL functional regularisation** (RD15): u = (u_RL + λ·u_prior)/(1+λ); adaptive λ(s) = λ_max·(1 − e^(−C\|δ\|)) from the TD error | Variance, safety near a stable prior | ICML 2019: CartPole, car-following data, TORCS; intermediate λ (≈ 4–5) best; high λ "heavily constrain[s] learning" | Trivial for fixed λ (it equals scaling the residual by 1/(1+λ), i.e. a smaller bound); low for adaptive λ | Fixed λ is the "smaller bounds" option (c). Adaptive λ uses the TD error, which needs rewards and the privileged critic: usable in training only |
| **AWAC / advantage-weighted updates** (RD12) | Fine-tuning from prior data | Abstract only: real dexterous hand, drawer, valve; no numbers seen | High (different actor objective) | Not worth switching algorithms for G3 |
| **Safe policy improvement with baseline bootstrapping** (RD24 SPIBB) | Never worse than the baseline in batch RL | ICML 2019, gridworld/random MDPs, SPIBB-DQN (abstract): bootstraps "with the baseline when the uncertainty is high" | High for continuous SAC | Conceptual support for the Q-filter / gating rows, not an implementation path |
| **Confidence-constrained learning** (RD13 CCL-PQD) | Warm-start degradation | IROS 2022, abstract only: trades maximal performance against minimal degradation (Pareto front) | Unknown (full text not read) | Supports the framing; not implementable from the abstract |

### 2.3 Gating and arbitration between the base and the residual
| Method | Problem it targets | Evidence (`FACT`) | SB3 cost | Fit (`INFERENCE`) |
|---|---|---|---|---|
| **Phase gating + scripted release** (RD35 = U06) | M3 | Closest analogue: xArm7, bounded residual PPO, sim 98.5 % and real 26.7 → 63.3 % (earlier review); the residual acts in insertion and seating phases, "the release transition is scripted"; clip on the combined command; L2 action penalty 0.01 | Moderate (environment contract change, tests E1/B0 identity unaffected for a ≡ 0) | **Best direct match to the new failure modes.** G3 already gates P0–P2; it does not yet make the release residual-free |
| **Progressive exploration schedule** (RD07 = L06): execute base + residual with probability ε, base only otherwise; ε linear 0 → 1 over H steps (H = 30k–8M in Table 8; α = 0.03–0.8) | M2 | ManiSkill/Adroit, SAC; ablation: bounded residual "essential", schedule "further enhances sample efficiency"; too-small H → "complete failure" | Low: a wrapper that replaces the sampled action by 0 with probability 1 − ε **and stores the executed action** | Good. Lets the training distribution stay near B0 while the critic learns. Note the stored action must be the executed one (0) to keep SAC's off-policy target correct |
| **Policy Expansion** (RD06 PEX): frozen prior and new policy in a set; sample one action from each, choose by softmax over Q (inverse temperature 3–10); "freezing the offline policy is important" | M1/M4 | ICLR 2023, D4RL 15 tasks, 5 seeds, IQL backbone; results only in figures | Moderate: per decision evaluate Q(s,0) and Q(s,π(s)) | Fits **training** exploration. At evaluation the G3 critic reads privileged state (D3), so a Q-gate would leak privileged information into the evaluated controller (CLAUDE.md); it would need a non-privileged critic or must be training-only |
| **JSRL guide/explore split** (RD03): guide policy for the first h steps, exploration policy after; h reduced once performance reaches a threshold | Exploration; M1 | D4RL/Adroit/simulated grasping: e.g. antmaze-medium-play (100k transitions) IQL 32.8 ± 32.6 vs IQL+JSRL 86.7 ± 3.7; grasping QT-Opt+JSRL 0.91 vs QT-Opt 0.00; no real-robot result | Low–moderate (curriculum over **moves or phases**: residual on only in move 3, then moves 2–3, then all; or only in P5, then P3–P6) | Plausible curriculum for G3. Its gain is exploration in sparse tasks; G3's problem is degradation, so this is a secondary use |
| **Uncertainty-gated fallback to a classical controller** (RD20 GUAPO, ICRA 2020, real peg insertion; RD21 MCF, IROS 2020, "falling back to the prior controller in uncertain states", navigation; RD22 BCF, IJRR 2023, "the control prior naturally dominates the action distribution" in unknown states) | Safe deployment, exploration | Abstracts only; real robots in all three, none with a contact-rich residual over an impedance controller | Moderate–high (needs an epistemic uncertainty estimate: an ensemble of actors or of non-privileged critics) | Good for a later real-robot stage; for G3 evaluation the gate would have to use only actor-side inputs |

### 2.4 Exploration noise and action smoothness
| Method | Evidence (`FACT`) | SB3 cost | Fit (`INFERENCE`) |
|---|---|---|---|
| **gSDE, state-dependent, temporally correlated noise** (RD30) | CoRL 2021: PyBullet plus three real robots; allows training on real robots "without loss of performance" (abstract) | Trivial in stock SB3 (`use_sde=True`, `sde_sample_freq`); moderate here because the custom asymmetric actor and its zero-mean initialisation must be re-checked with gSDE | Good for M2: correlated noise per move instead of a new draw every 50 ms |
| **Lower initial σ and lower target entropy** (RD08: small residual scale and near-zero initial variance) | Residual papers initialise near-deterministic; RD08 warns of entropy dominance at very low σ | Trivial (`--log-std`, `target_entropy`) | Good and cheap, but a too-small σ starves exploration; pair with the schedule of §2.3 |
| **Action smoothness regularisation** (RD31 CAPS: temporal and spatial terms in the policy loss) | ICRA 2021, real quadrotor: almost 80 % lower power (abstract) | Low (actor-loss term) | G3 already has a reward-level Δa term (0.01). An actor-loss term acts directly; useful only if chatter is seen in the failures |

### 2.5 Credit assignment and reward
| Method | Evidence (`FACT`) | SB3 cost | Fit (`INFERENCE`) |
|---|---|---|---|
| **n-step returns** (U02: n = 3 in ResFiT) | Residual BC fine-tuning, sim and real humanoid | Trivial (`n_steps=3`, available in SB3 2.9.2) | Good: propagates the per-move outcome back a few decisions, which matters for the step that absorbs P7–P8 |
| **Lower γ** (RD19: a lower γ is equivalent to a regulariser, helps with limited data; abstract) | ICML 2020; tabular and function-approximation | Trivial | γ 0.99 (the spec's own proposal) instead of 0.995; 0.98 if per-move terminal rewards are added. Must be pre-registered, not tuned on the test seeds |
| **Shorter horizon justified by a good potential** (RD17 THOR, RD18 HuRL) | Abstracts: an oracle value "can shorten the planning horizon to one"; a less accurate one needs a longer horizon | — | Supports per-move credit if the per-move potentials are informative. The progress potential is a heuristic, not B0's value function |
| **Per-move terminal signal** | No direct source; follows from RD17/RD18 and standard practice of dense success signals | Low (environment reward change) | Pay a per-move component from G2's own end-of-move checks (core rotation, roll-back ≤ 1°, turn error), keep ±5 for the 3-move G2 verdict. Changes the reward contract: needs approval and new unit tests |
| **Potential-based shaping invariance** (RD33 Ng et al. 1999: F = γΦ(s′) − Φ(s) preserves optimal policies; other forms may not; RD34 Grześ 2017 on episodic shaping, abstract only; the zero-terminal-potential condition is stated by later papers, not verified here) | Theory | — | G3's per-move terms use undiscounted differences and do not return to 0 at the end of the episode, so they are **objective terms, not invariant shaping**. That is intended (they mirror G2's judged end values), but it means a new "roll-back penalty" also changes the objective: define it from the same end-of-move roll-back value G2 judges, or it can create a target G2 does not have |

## 3. Industry practice (what is publicly documented)
| Organisation | Source | What it documents (`FACT`) | Relevance (`INFERENCE`) |
|---|---|---|---|
| Siemens Corporation + UC Berkeley + TU Hamburg | RD02 (Johannink et al.), affiliations as printed on ar5iv | Residual RL "superposition" of a hand-designed controller and a TD3 residual; real block insertion, 15/20 vs 2/20 on misaligned blocks, both 20/20 aligned (≈ 8,000 samples, ≈ 3 h); exploration "a safety concern"; no zero-initialisation or warm-up described | Base performance on easy cases preserved (20/20 both) in a real task. No mechanism reported for keeping it |
| Google X + DeepMind (as printed; no Intrinsic document on residual RL was found, and any later Intrinsic link of the authors was not checked) | RD27 (Luo et al., RSS 2021) | NIST board 99.8 % (13,069/13,096); impedance controller underneath; demonstrations in the replay buffer; human on-policy corrections; **HDMI action space started "quite small and conservative" and grew as the policy became reliable**; termination on workspace exit or F/T over a limit; "safety can be attained by an appropriate impedance/admittance controller" | Industrial evidence for a bound curriculum and hard stopping rules. Not a residual |
| NVIDIA (+ MIT, USC) | RD28 FORGE; RD29 IndustReal | FORGE: policies conditioned on a maximum allowable force, success prediction for early termination; real snap-fit and gear assembly (abstract). IndustReal: policy-level action integrator, curricula (abstract) | Force-limit conditioning resembles G3's F/T guard; neither is a residual over a classical controller |
| Academic, industry-relevant fallback designs | RD20–RD23, RD25, RD26 | Uncertainty gating to the classical controller (GUAPO, MCF, BCF); constrained residual with Lyapunov stability on a slider-crank (RD23); shields that correct unsafe actions (RD25); Simplex: a verified simple controller takes over from a complex one (RD26, metadata only) | Standard runtime-assurance pattern: B0 as the "simple" controller, the residual as the "complex" one, a monitor deciding |
| Covariant, FANUC, ABB, Mitsubishi Electric (MERL), Toyota Research Institute, OpenAI | — | **Nothing found** in this session's searches on residual RL over a classical controller, or on fallback for such a residual (§8) | Absence in searches, not evidence of absence |

## 4. Mapping onto the main session's candidate fixes
**(a) Narrower residual time window.**
- Evidence: RD35 (phase-gated residual, scripted release) and RD07 (base-only execution early) support it most
  directly. The pilot's new failures are at release and on U2 (`FACT` as reported).
- `INFERENCE`: the narrowing that matters most is probably **at the end of the window, not the start**: ramp the
  residual to 0 while the fingers still grip (e.g. over P6, 0.3 s) instead of holding the last action through P7 and
  ramping during P8 with the gripper open. The release then happens at B0's setpoints. A JSRL-style curriculum over
  phases (P5 only, then P3–P6) is a second, weaker step.
- Cost: moderate (env contract §3.5 change). B0 identity (a ≡ 0) is unaffected.

**(b) Roll-back penalty term.**
- Evidence: none specific. The progress potential already ends at the post-roll-back state, so roll-back already
  costs reward, and a roll-back over 1° is a G2 failure (−5).
- `INFERENCE`: the gap is credit, not signal. The cost lands on one held action whose effect plays out over 3,200
  physics steps (P7 + P8 + checks + next P2). n-step returns, a per-move outcome signal, and removing the held release
  (a) address this more directly.
- If added, define it from G2's judged roll-back value (RD33/RD34 caveat in §2.5). Low priority.

**(c) Smaller bounds, warm-start or imitation of B0.**
- Evidence for smaller bounds: RD07 ("Bounded residual action is essential"; α as small as 0.03), U01 λ ≈ 0.1,
  RD27 (start small, grow), RD15 (fixed λ = shrink).
- Evidence for imitation of B0 = pull to zero: RD11, RD09 (Q-filter), RD16 (retention).
- `INFERENCE`: a fixed smaller bound is the bluntest form; a **bound or execution schedule** plus a **Q-filtered
  zero-pull** keeps headroom. The current bounds (±3 mm, ±2°, ±1.5°) are much larger per decision than U06's per-step
  limits (≈ 1–2 mm, 0.30–0.35°), although the semantics differ: U06 clips per-step task-space increments, G3 offsets
  setpoints.

**(d) Shorter reward horizon / better credit assignment.**
- Evidence: n-step 3 (U02), a lower γ as a regulariser (RD19), short-horizon arguments when a good potential exists
  (RD17, RD18).
- `INFERENCE`: `n_steps=3` and γ 0.99 are trivial and low-risk. A per-move G2-check reward is a contract change with
  moderate value.

**Additional options with support:**
- critic-first updates (actor delay, burn-in with α fixed);
- a prefill that varies the action around 0;
- gSDE or a lower initial σ;
- more critics;
- a Q-gate in training only (PEX);
- a runtime fallback for later real-robot work.

## 5. What does *not* transfer well (`INFERENCE`)
- **Cal-QL / CQL / IQL fine-tuning:** they fix a dip caused by an offline-trained, over-conservative critic. G3's
  critic starts untrained; its problem is the opposite (extrapolation, M1).
- **AWAC / IQL actor objectives:** an algorithm change for the same effect as a Q-filtered zero-pull.
- **Long actor freeze alone:** RD05 shows the dip returns at unfreezing; RD08 shows SAC-specific failure of explicit
  warm-up.
- **Any Q-based gate at evaluation:** the critic is privileged (D3).
- **PPO as the fix:** RD13 reportedly found no warm-start degradation for on-policy methods (search summary only,
  `UNVERIFIED`). Even if so, the earlier review
  shows PPO needs far larger budgets (U02: 200k vs 40M; U06: 30M). B3 remains a comparison arm, not a remedy.

## 6. Ranked options for G3 (`PROPOSAL`; each needs the user's approval; none run)
Rank weighs (1) how directly the evidence matches the pilot's failure, (2) strength of evidence, (3) cost, (4)
compatibility with locked decisions (D2 action space and bounds, D3 asymmetric critic, G2 validity checks unchanged).

| Rank | Option | Rationale | Cost |
|---|---|---|---|
| 0 | **Two diagnostics before any change** (§7) | The training-phase rate conflates noise and learning (M1 vs M2), and the roll-back mechanism (M3) is an inference. Both are cheap to settle and decide between ranks 1–4 | Low; unscored runs |
| 1 | **Release-safe window:** ramp the residual to 0 inside the grip (during P6) and run P7–P8 with residual 0 | Matches the new failure modes; closest analogue (RD35) scripts the release; no effect on B0 identity; reduces the credit problem (b) at its source | Moderate (env §3.5, tests). Needs care that the ramp in P6 does not itself undo the turn (it returns to B0's own setpoints) |
| 2 | **Anchor the actor to zero with a Q-filtered penalty:** actor loss + β·1[Q(s,0) > Q(s,π(s))]·‖μ(s)‖², Q-scale normalised as in RD11; β decayed over training | Directly encodes "do not leave B0 unless the critic prefers it" (RD09, RD11, RD15, RD16); training-only use of the privileged critic is allowed | Low (`SAC.train()` subclass + tests) |
| 3 | **Execution / bound schedule:** RD07-style ε ramp (execute 0 with probability 1 − ε, store the executed action), or a bound scale growing from about 1/3 to 1 on a pre-registered rule (RD27) | Keeps training near B0 while the critic learns; strongest residual-specific ablation evidence (RD07) | Low |
| 4 | **Critic-first updates:** actor every 2–4 gradient steps; a short actor freeze at the start with α fixed (avoid RD08's entropy dominance); UTD 2–4; prefill of B0 + small random residual (e.g. B1 at 0.1–0.3 of the bounds) instead of a ≡ 0 | M1 is the best-supported cause; RD01 says burn-in mitigates, RD05/RD08 say it is not sufficient alone, so it is combined with 2–3 | Low; extra critic steps are nearly free at 2.65 decisions/s |
| 5 | **Credit assignment:** `n_steps=3`; γ 0.99; optionally a per-move G2-check reward | Cheap and well-founded (U02, RD19); the per-move reward is a contract change | Trivial / moderate |
| 6 | **Exploration noise:** lower initial σ (log-std −2) and/or gSDE with noise re-sampled per move | Reduces M2 during training; gSDE needs the custom actor re-checked | Trivial / moderate |
| 7 | **More critics** (`n_critics` 5–10, min over a subset as in RD10) | Better-supported than distributional critics (U01 found no gain from C51/QR/TQC) | Low–moderate |
| 8 | **PEX-style Q-gate in training only** | Literature-backed (RD06) but overlaps with 2–3; must not be used at evaluation with a privileged critic | Moderate |
| 9 | **Runtime fallback / shield to B0 at evaluation** (uncertainty from an actor ensemble or a non-privileged critic) | Industry pattern (RD20–RD22, RD25–RD27), but it changes what is evaluated (a B0/residual hybrid). Better reserved for the real-robot phase, and declared if used | Moderate–high |
| 10 | **Roll-back penalty (b)** | Redundant with the post-roll-back potential and G2's −5; only if diagnostics show the penalty is not reaching the critic | Low |

`INFERENCE` on combinations: options 1 + 2 + 3 + 4 (with 5 as free extras) form a coherent "conservative residual"
package. Each is a standard element in at least one cited residual or fine-tuning paper. No paper tests this exact
combination, on a torque-level impedance base, or on a cube. The package should be pre-registered as one
configuration with one or two ablations, not tuned on held-out seeds.

## 7. Cheap diagnostics to decide between options (`PROPOSAL`; not run)
1. **Noise vs learning.** Run B0 + i.i.d. Gaussian residual at the pilot's initial σ (0.37 before tanh), with no
   learning, on the training-seed stream. If its pass rate is near the pilot's 22–42 %, the training-phase drop is
   mostly M2 (rank 3, 6). If it is near B0's, the actor itself degraded (M1, ranks 2, 4).
2. **Release mechanism.** On the pilot's failing episodes (deterministic 30k/50k policies, same seeds), log per
   decision the residual components and, in P7–P8, pad–layer contact and the layer angle. If roll-back starts while a
   non-zero held residual keeps pad contact, rank 1 is confirmed.
3. **Critic grounding.** On held-out B0 prefill transitions, compare Q(s,0) with B0's discounted Monte-Carlo return,
   and log ∂Q/∂a at a = 0 over the first 5k gradient steps. A large mismatch or a gradient that points consistently
   away from 0 before the critic loss settles is the RD01/RD13 signature.
4. **Statistics.** 1/8 and 0/8 vs 4/8 cannot separate the arms: an exact McNemar test needs at least 6 discordant
   pairs all in one direction for p < 0.05 (pilot-analysis README). The full 40-seed pilot comparison should be used
   before choosing.

## 8. Searches that came up empty, and items seen but not relied on
**No source found for:**
- residual RL with an explicit release or hand-off gate in bimanual manipulation;
- a residual over a torque-level impedance controller that reports base degradation and its fix;
- public documentation from Covariant, FANUC, ABB, MERL or Toyota Research Institute on residual RL over classical
  controllers, or on fallback for such a residual (searches: company names + "residual reinforcement learning",
  "safety fallback conventional controller").

**Seen, not relied on (`UNVERIFIED`):**
- PIRLNav (arXiv:2301.07302; abstract read, but the critic-warm-up / actor learning-rate schedule recalled for it was
  **not** found on the abstract page and the PDF could not be decoded);
- MiDAS (arXiv:2608.11363; abstract mentions residual learning and "data balancing to prevent exploration collapse",
  no warm-up detail);
- PhaForce (2603.08342; supervised, contact-probability gating);
- DynaForge (2609.25631; residual "during dynamic interaction", no gate described);
- X-Safe (2606.22278);
- a cerebellar-inspired gated residual (2602.07227);
- Residual Reactive Navigation (1909.10972);
- "pink noise" exploration;
- the IROS 2022 / ALA 2022 Wexler PDFs (not decodable).

A search-engine summary attributed Johannink et al.'s authors to ABB; the printed affiliations (ar5iv) say **Siemens
Corporation**, UC Berkeley and TU Hamburg, which is what this review uses.

## 9. Source register (all accessed 2026-11-29)
Access levels:
- **full** = arXiv/ar5iv HTML full text read through a summarising fetch;
- **partial** = the first ~100,000 characters of it;
- **abstract** = abstract page only;
- **record** = repository or bibliographic record;
- **docs/source** = documentation page or installed library source.

| ID | Citation | Identifier | URL(s) opened | Access | What it establishes (for this question) |
|---|---|---|---|---|---|
| RD01 | T. Silver, K. Allen, J. Tenenbaum, L. Kaelbling, "Residual Policy Learning", 2018 (arXiv; no venue listed). Same paper as S51 | arXiv:1812.06298 | https://arxiv.org/abs/1812.06298 ; https://ar5iv.labs.arxiv.org/html/1812.06298 | full (ar5iv) | Zero-initialised last layer; critic-only burn-in until loss < β = 1.0; poor critic can degrade a perfect initial policy; drop early in training without burn-in; smaller β mitigated the drop; DDPG+HER, MuJoCo, six tasks |
| RD02 | T. Johannink, S. Bahl, A. Nair, J. Luo, A. Kumar, M. Loskyll, J. Aparicio Ojea, E. Solowjow, S. Levine, "Residual Reinforcement Learning for Robot Control", 2018 (arXiv; no venue listed). Same paper as S50 | arXiv:1812.03201 | https://arxiv.org/abs/1812.03201 ; https://ar5iv.labs.arxiv.org/html/1812.03201 | full (ar5iv) | Siemens/Berkeley/TUHH; TD3 residual on a hand-designed controller; real 15/20 vs 2/20 misaligned, 20/20 both aligned, ≈ 8k samples; exploration a safety concern; no residual initialisation or warm-up described |
| RD03 | I. Uchendu et al. (12 authors incl. S. Levine, K. Hausman), "Jump-Start Reinforcement Learning", 2022/2023 (arXiv; venue not listed) | arXiv:2204.02372 | https://arxiv.org/abs/2204.02372 ; https://arxiv.org/html/2204.02372v2 | partial | Guide policy for h steps then exploration policy; h reduced on a performance threshold; naive initialisation works poorly for value-based methods; numbers in §2.3 |
| RD04 | M. Nakamoto, Y. Zhai, A. Singh, M. S. Mark, Y. Ma, C. Finn, A. Kumar, S. Levine, "Cal-QL", NeurIPS 2023 | arXiv:2303.05479 | https://arxiv.org/abs/2303.05479 ; https://arxiv.org/html/2303.05479v4 | partial | CQL "unlearns the offline initialization"; calibration: Q not below a reference policy's value (MC returns); aggregate improvement 106.9 % vs CQL 71.0 %, IQL 37.7 %, AWAC 23.7 % |
| RD05 | Z. Zhou, A. Peng, Q. Li, S. Levine, A. Kumar, "Efficient Online Reinforcement Learning Fine-Tuning Need Not Retain Offline Data" (WSRL), ICLR 2025 | arXiv:2412.07762 | https://arxiv.org/abs/2412.07762 ; https://arxiv.org/html/2412.07762v2 | partial | Q divergence at fine-tuning onset from distribution shift; 5k warm-up steps with the frozen pretrained policy (1k/5k/20k ablated); freezing the policy 10k/30k steps did not prevent a dip after unfreezing; UTD 4, actor delay 4, 10 critics, LayerNorm |
| RD06 | H. Zhang, W. Xu, H. Yu, "Policy Expansion for Bridging Offline-to-Online Reinforcement Learning", ICLR 2023 | arXiv:2302.00935 | https://arxiv.org/abs/2302.00935 ; https://arxiv.org/html/2302.00935v4 | full | Frozen prior + new policy, choice by softmax over Q; "freezing the offline policy is important"; direct initialisation can destroy prior behaviour (cited, not measured) |
| RD07 | X. Yuan et al., "Policy Decorator", 2024. Same paper as L06 | arXiv:2412.13630 | https://arxiv.org/html/2412.13630 | partial | Bounded residual α = 0.03–0.8; progressive schedule ε: 0 → 1 over H = 30k–8M; ablations: bound "essential", too-small H "complete failure"; SAC |
| RD08 | G. Ma, L. Li, H. Wang, Z. Liu, P.-L. Bacon, D. Tao, "What Makes Value Learning Efficient in Residual RL?" (DAWN), 2026 (ICML 2026 pages seen in search). Same paper as U01 | arXiv:2602.10539 | https://arxiv.org/html/2602.10539v1 | partial | New detail: explicit critic warm-up (soft Q auto/fixed α, hard Q) not better and often worse than implicit warm-up; "entropy dominance" collapses soft-Q for a near-deterministic residual; LayerNorm on critic only; no numeric initial-degradation measure |
| RD09 | A. Nair, B. McGrew, M. Andrychowicz, W. Zaremba, P. Abbeel, "Overcoming Exploration in Reinforcement Learning with Demonstrations", ICRA 2018 | arXiv:1709.10089 | https://arxiv.org/abs/1709.10089 ; https://ar5iv.labs.arxiv.org/html/1709.10089 | full (ar5iv) | Q-filter: BC loss only where Q(s,a_demo) > Q(s,π(s)); without it "slower to learn"; mixed on longer tasks; no ablation numbers in text |
| RD10 | P. J. Ball, L. Smith, I. Kostrikov, S. Levine, "Efficient Online Reinforcement Learning with Offline Data" (RLPD), ICML 2023 | arXiv:2302.02948 | https://arxiv.org/abs/2302.02948 ; https://arxiv.org/html/2302.02948v4 | full | 50/50 symmetric sampling; critic LayerNorm bounds Q for OOD actions; 10-critic ensemble best regulariser; UTD 20; up to 2.5× improvement |
| RD11 | S. Fujimoto, S. S. Gu, "A Minimalist Approach to Offline Reinforcement Learning" (TD3+BC), NeurIPS 2021 | arXiv:2106.06860 | https://arxiv.org/abs/2106.06860 ; https://arxiv.org/html/2106.06860v2 | full | Actor objective λQ − (π(s) − a)², λ = α/mean\|Q\|, α = 2.5, state normalisation |
| RD12 | A. Nair, A. Gupta, M. Dalal, S. Levine, "AWAC: Accelerating Online Reinforcement Learning with Offline Datasets", 2020 (arXiv; venue not listed) | arXiv:2006.09359 | https://arxiv.org/abs/2006.09359 | abstract | Offline-pretrained policies are hard to improve online; AWAC for fine-tuning; real hand experiments mentioned; no numbers seen |
| RD13 | B. Wexler, E. Sarafian, S. Kraus, "Analyzing and Overcoming Degradation in Warm-Start Reinforcement Learning", IROS 2022, pp. 4048–4055 | DOI 10.1109/iros47612.2022.9981286 (as printed by the record) | https://cris.iucc.ac.il/en/publications/analyzing-and-overcoming-degradation-in-warm-start-reinforcement-/ (PDFs at u.cs.biu.ac.il and ala2022.github.io not decodable) | record (abstract) | Warm-start degradation from value extrapolation error on unseen actions; CCL-PQD trades performance vs degradation (record abstract). "On-policy methods not degraded" is from a search summary only, `UNVERIFIED` |
| RD14 | W. Xiao, J. Liu, Z. Zhuang, R. Suo, S. Lyu, D. Wang, "Efficient Online RL Fine Tuning with Offline Pre-trained Policy Only" (PORL), 2025 | arXiv:2505.16856 | https://arxiv.org/abs/2505.16856 | abstract | Re-initialises Q online to avoid pessimism of offline critics; no numbers seen |
| RD15 | R. Cheng, A. Verma, G. Orosz, S. Chaudhuri, Y. Yue, J. W. Burdick, "Control Regularization for Reduced Variance Reinforcement Learning" (CORE-RL), ICML 2019 | arXiv:1905.05380 | https://arxiv.org/abs/1905.05380 ; https://ar5iv.labs.arxiv.org/html/1905.05380 | full (ar5iv) | u = (u_RL + λu_prior)/(1+λ); adaptive λ from TD error; best λ ≈ 4–5; high λ constrains learning; variance factor (1/(1+λ))² |
| RD16 | M. Wołczyk, B. Cupiał, M. Ostaszewski, M. Bortkiewicz, M. Zając, R. Pascanu, Ł. Kuciński, P. Miłoś, "Fine-tuning Reinforcement Learning Models is Secretly a Forgetting Mitigation Problem", ICML 2024 | arXiv:2402.02868 | https://arxiv.org/abs/2402.02868 | abstract | Fine-tuning forgets capabilities on states not visited early; retention techniques mitigate (methods not named on the page) |
| RD17 | W. Sun, J. A. Bagnell, B. Boots, "Truncated Horizon Policy Search" (THOR), ICLR 2018 | arXiv:1805.11240 | https://arxiv.org/abs/1805.11240 | abstract | An accurate oracle value used as a shaping potential shortens the needed planning horizon |
| RD18 | C.-A. Cheng, A. Kolobov, A. Swaminathan, "Heuristic-Guided Reinforcement Learning" (HuRL), 2021 (arXiv; venue not listed) | arXiv:2106.02757 | https://arxiv.org/abs/2106.02757 | abstract | Heuristics induce a shorter-horizon subproblem; no numbers seen |
| RD19 | R. Amit, R. Meir, K. Ciosek, "Discount Factor as a Regularizer in Reinforcement Learning", ICML 2020 | arXiv:2007.02040 | https://arxiv.org/abs/2007.02040 | abstract | Lower γ is equivalent to a regulariser for TD methods; benefit depends on data size and distribution |
| RD20 | M. A. Lee, C. Florensa, J. Tremblay, N. Ratliff, A. Garg, F. Ramos, D. Fox, "Guided Uncertainty-Aware Policy Optimization" (GUAPO), ICRA 2020 | arXiv:2005.10872 | https://arxiv.org/abs/2005.10872 | abstract | Uncertainty splits the state space between a model-based controller and a learned policy; real peg insertion |
| RD21 | K. Rana, V. Dasagi, B. Talbot, M. Milford, N. Sünderhauf, "Multiplicative Controller Fusion", IROS 2020 | arXiv:2003.05117 | https://arxiv.org/abs/2003.05117 | abstract | "falling back to the prior controller in uncertain states"; prior influence annealed; navigation, sim-to-real |
| RD22 | K. Rana, V. Dasagi, J. Haviland, B. Talbot, M. Milford, N. Sünderhauf, "Bayesian Controller Fusion", IJRR 2023 | arXiv:2107.09822 | https://arxiv.org/abs/2107.09822 | abstract | Uncertainty-aware fusion; the prior dominates in unknown states; two real tasks |
| RD23 | T. Staessens, T. Lefebvre, G. Crevecoeur, "Adaptive control of a mechatronic system using constrained residual reinforcement learning", 2021 (arXiv) | arXiv:2110.02566 | https://arxiv.org/abs/2110.02566 | abstract | Residual constrained relative to the base to keep its robustness; Lyapunov stability; slider-crank |
| RD24 | R. Laroche, P. Trichelair, R. Tachet des Combes, "Safe Policy Improvement with Baseline Bootstrapping", ICML 2019 | arXiv:1712.06924 | https://arxiv.org/abs/1712.06924 | abstract | Use the baseline where uncertainty is high; SPI guarantees (Π_b-SPIBB) |
| RD25 | M. Alshiekh, R. Bloem, R. Ehlers, B. Könighofer, S. Niekum, U. Topcu, "Safe Reinforcement Learning via Shielding", 2017 (arXiv) | arXiv:1708.08611 | https://arxiv.org/abs/1708.08611 | abstract | Pre-emptive and post-posed shields that restrict or correct unsafe actions |
| RD26 | L. Sha, "Using simplicity to control complexity", IEEE Software 18(4):20–28, 2001 (Simplex architecture) | DOI 10.1109/MS.2001.936213 (from third-party indexes) | search results only (manuscript.isc.ac, synapsesocial.com) | record (metadata only) | Cited only as the origin of the simple-controller-fallback pattern; content not read |
| RD27 | J. Luo, O. Sushkov, R. Pevceviciute, W. Lian, C. Su, M. Vecerik, N. Ye, S. Schaal, J. Scholz, "Robust Multi-Modal Policies for Industrial Assembly via Reinforcement Learning and Demonstrations: A Large-Scale Study", RSS 2021 | arXiv:2103.11512 | https://arxiv.org/abs/2103.11512 ; https://ar5iv.labs.arxiv.org/html/2103.11512 | full (ar5iv) | Google X/DeepMind; impedance controller; demos in replay; small action space grown with reliability; F/T and workspace termination; 99.8 % NIST |
| RD28 | M. Noseworthy et al. (10 authors incl. Y. Narang, I. Akinola), "FORGE: Force-Guided Exploration for Robust Contact-Rich Manipulation under Uncertainty", 2024/2025 (arXiv) | arXiv:2408.04587 | https://arxiv.org/abs/2408.04587v2 | abstract | Policies conditioned on maximum allowable force; success prediction for termination; real assembly (no numbers seen) |
| RD29 | B. Tang et al., "IndustReal: Transferring Contact-Rich Assembly Tasks from Simulation to Reality", RSS 2023 | arXiv:2305.17110 | https://arxiv.org/abs/2305.17110 | abstract | Simulation-aware policy updates, SDF rewards, sampling curricula, policy-level action integrator; not residual |
| RD30 | A. Raffin, J. Kober, F. Stulp, "Smooth Exploration for Robotic Reinforcement Learning" (gSDE), CoRL 2021, PMLR 164 | arXiv:2005.05719 | https://arxiv.org/abs/2005.05719 | abstract | Step-based noise gives jerky motion on robots; gSDE gives smooth exploration; three real robots |
| RD31 | S. Mysore, B. Mabsout, R. Mancuso, K. Saenko, "Regularizing Action Policies for Smooth Control with Reinforcement Learning" (CAPS), ICRA 2021 | arXiv:2012.06644 | https://arxiv.org/abs/2012.06644 | abstract | Smoothness regularisation of the policy; ≈ 80 % lower power on a real quadrotor |
| RD32 | Stable-Baselines3 SAC documentation (master), and the installed SB3 2.9.2 `sac.py` / `SAC.__init__` signature in `~/.venvs/rubiknetic` | — | https://stable-baselines3.readthedocs.io/en/master/modules/sac.html | docs/source | `use_sde`, `sde_sample_freq`, `target_entropy`, `n_steps` (n-step returns), `target_update_interval`; no `policy_delay` in SAC; actor, critic and α stepped every gradient step |
| RD33 | A. Y. Ng, D. Harada, S. Russell, "Policy Invariance Under Reward Transformations: Theory and Application to Reward Shaping", ICML 1999, pp. 278–287 | — | https://mlanthology.org/icml/1999/ng1999icml-policy/ | record (abstract) | Potential-difference shaping preserves optimal policies; other forms may not |
| RD34 | M. Grześ, "Reward Shaping in Episodic Reinforcement Learning", AAMAS 2017 | — | https://kar.kent.ac.uk/60614 | record (abstract) | Unifying analysis of potential-based shaping in episodic RL. The zero-terminal-potential condition is attributed to it by later papers (search summaries), **not verified** here |
| RD35 | T. Liu, R. A. Patamia, B. Champion, A. Cosgun, R. Dazeley, "Hybrid Residual Reinforcement Learning for Contact-Rich Robotic Book Insertion", 2026. Same paper as U06 | arXiv:2609.19962 | https://arxiv.org/html/2609.19962 | full | New detail: residual phase-gated (insertion, post-release seating); release scripted; per-step clip on the combined command; L2 residual penalty 0.01; no initialisation, schedule or fallback described; nominal won 2 of 15 discordant real pairs |

Re-used earlier IDs (not re-opened for new detail unless listed above): U02 (ResFiT: n-step 3, UTD 4, 50/50 sampling),
U01 (= RD08), U06 (= RD35), L06 (= RD07), S50 (= RD02), S51 (= RD01).

## 10. Limits
- One session on one day; the fetch tool summarises pages, so quotations and numbers are as it returned them and were
  not cross-checked against PDFs; figures (where most ablation results live) were not read.
- Most offline-to-online evidence (RD03–RD06, RD10, RD11) is on D4RL-type benchmarks, not robot contact tasks. The
  residual-specific evidence (RD01, RD07, RD08, RD35) is simulated manipulation or insertion, with no torque-level
  impedance base and no cube.
- The pilot facts in §0 are as reported by the main session; this review did not open the pilot's run logs.
- Several mechanisms in §0–§1 (noise vs learning, the release roll-back mechanism) are `INFERENCE` until the §7
  diagnostics are run.
- Industry coverage is limited to public papers; absence of company documents in §8 is absence in these searches.
