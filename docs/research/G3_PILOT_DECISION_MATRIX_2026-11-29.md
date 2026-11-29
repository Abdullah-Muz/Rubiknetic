# G3 after the SAC pilot: options and decision matrix (2026-11-29)

Synthesis of three research reports written after the 50k-step SAC pilot (UNSCORED, P-151):

- [R1] `G3_RESIDUAL_DEGRADATION_RESEARCH_2026-11-29.md` — why a residual degrades a good base controller (RD01–RD35)
- [R2] `G3_CREDIT_ASSIGNMENT_REWARD_RESEARCH_2026-11-29.md` — reward design and credit assignment (22 sources)
- [R3] `G3_GATING_BOUNDS_EXPLORATION_RESEARCH_2026-11-29.md` — where/when/how much the residual acts (W01–W32)

Sources, access levels and quotations are in those reports; this file cites them by report and ID only. Labels:
`FACT`, `INFERENCE`, `PROPOSAL`. Nothing here is decided; every option needs the user's approval, and several touch
locked G3 design decisions (P-146 D2 bounds and window, P-148 episode format, env spec §5 reward).

## 1. What the pilot showed (`FACT`, unscored)

| | B0 (zero residual) | SAC, stochastic, training seeds | SAC 50k deterministic, pilot seeds | SAC 30k deterministic, pilot seeds |
|---|---|---|---|---|
| G2 pass | prefill 32/41 (78 %); pilot seeds 24/33 (73 %, P-150) | 75/236 (32 %); by quarter 29 / 22 / 34 / 42 % | 7/33 (21 %) vs B0 24/33 on the same seeds; 0 B0 failures fixed, 17 B0 passes broken; exact McNemar p = 1.5e-5 | 12/33 (36 %); 0 fixed, 12 broken; p = 4.9e-4 |
| Failure modes | core rotation > 2 deg only | — | adds layer roll-back, wrong final state (cubie 12–43 deg off), a guard stop | same |

The 50k model is worse than the 30k checkpoint: more training on this setup made the deterministic policy worse. Records: `experiments/G3_env/train/pilot1/`.
Entropy coefficient fell from 0.60 to 0.0018; critic loss stable; 1 early terminal (guard) in 236 training episodes.
Training throughput 2.2 decisions/s (8 envs), so 2e5 steps per seed is about 25 h.

## 2. What the code does that matters (`FACT`, checked in code 2026-11-29)

1. **The residual is active during release.** `residual_arm.py` `tail="spec"` (lines 15, 136, 262–266): the last
   P6 action is HELD through P7 (gripper opening) and ramped to zero on a cosine over P8 (1 s roll-back).
   `tail="zero"` exists but `g3_env.py:116` hard-codes `"spec"`.
2. **The critic has no episode-level context.** `g3_env.py` `_critic` / `CRITIC_FIELDS`: per-move progress, slip,
   core rotation and drift that restart each move; no move index, no decisions left, no cumulative totals, no record
   of earlier moves passing. G2's verdict depends on episode totals (e.g. total core rotation <= 2 deg, B0's own
   failure mode) [R2].
3. **Failure is judged once, at the episode end.** ±5 terminal; the shaping between a 1.5 deg (pass) and 2.5 deg
   (fail) turn error differs by about 0.01; a 12–43 deg roll-back costs 0.13–0.48 [R2].
4. **Exploration starts large.** Initial log-std −1 (σ ≈ 0.37 before tanh: about ±1 mm, ±0.7 deg tilt, ±0.5 deg J7
   every 50 ms); SB3 `ent_coef="auto"` starts at 1.0 with target entropy −6; the prefill is exactly a = 0, so the
   critic has no data on how value changes with the action; `learning_starts=0`; the actor updates on every gradient
   step [R1, R3].
5. **n-step returns are not available for our Dict observations in SB3 2.9.2** (`off_policy_algorithm.py`:
   `assert self.n_steps == 1` for Dict spaces); a custom buffer is needed.

## 3. Where the three reports agree (`INFERENCE` from the literature)

- **The drop is a known effect** of an off-policy actor starting at a good policy and following an untrained
  critic (Silver et al. 2018 "Residual Policy Learning"; Jump-Start RL; WSRL; Cal-QL) [R1]. No single critic-side fix
  removed it in those papers; methods that **limit how much and where the residual acts** have the best support
  (Policy Decorator: bounded residual + progressive mixing; Google X/DeepMind NIST insertion: small action range grown
  over time; xArm7 book insertion: residual gated by phase, scripted release) [R1, R3].
- **No source trains a residual through a gripper release**, and none judges several chained sub-tasks by one
  end-of-episode verdict; Factory/IndustReal and the ANYmal layer-turn paper use per-phase or per-skill rewards,
  success bonuses and early termination [R2, R3].
- **All three ask for cheap diagnostics before more training.**

## 4. Decision matrix: the four candidate fixes and the additions the research supports

Effort: S = hours, M = about a day, L = several days. Evidence: strength of published support for this kind of fix.

| # | Option | Targets | Evidence | Effort | Touches a locked decision | Reports' rank |
|---|---|---|---|---|---|---|
| A | **Release-safe window**: residual ramps to 0 during P6 (still gripping); exactly 0 in P7–P8 (`tail="zero"`-like) | roll-back, wrong final state | medium (phase-gated residuals, scripted release; no counter-example) | S | yes: P-146 D2 window | R1 #1, R3 #2, R2 #4 (if diagnosis confirms) |
| B | **Roll-back penalty** as a separate shaping term | roll-back | weak on its own; reports call it largely redundant | S | env spec §5 reward | R1 #10, R2/R3: only via C2 |
| C1 | **Tame exploration**: lower initial σ (log-std −2 to −3) and entropy weight (fixed or start 0.01–0.05; target entropy −9 to −12); gSDE optional | training-phase drop | medium–strong | S (constructor args) | no (pilot setting) | R3 #1, R2 #5, R1 #6 |
| C2 | **Pull the actor towards zero**: BC-to-zero / TD3+BC-style penalty, applied only where Q(s,0) > Q(s,π(s)), decaying | learned degradation | medium (TD3+BC, Nair et al. Q-filter, CORE-RL) | M (SAC.train subclass, ~30 lines + tests) | no | R1 #2 |
| C3 | **Critic first**: actor updates delayed (every 2–4 gradient steps), short actor freeze; prefill with B0 + small random residual so the critic sees actions near 0 | early dip | mixed (helps in some papers, not alone in WSRL/DAWN) | S–M | P-146 D4 prefill (amount/content) | R1 #4, R3 #1 |
| C4 | **Gradual exposure**: execute the residual with probability ε ramped up, or grow the bound from about 1/3 to full on a pre-registered rule | degradation during learning | medium (Policy Decorator, Google X) | M | yes: P-146 D2 bounds (schedule) | R1 #3, R3 #4 |
| C5 | **Smaller fixed bounds** | everything, crudely | weak alone; reduces what RL can fix | S | yes: P-146 D2 / P-148 (3) | R3: only if noise test says so |
| D1 | **Critic context**: move index, decisions left, cumulative core rotation/slip since t0, max cubie misalignment, earlier-move pass flags (critic only, actor unchanged) | state aliasing, credit | strong in principle (Pardo et al. 2018 time limits) | S | no (critic is privileged, P-146 D3) | R2 #2 |
| D2 | **Per-move verdict**: −5 (or a move-level penalty) when a move fails G2's own per-move checks; end the training episode as soon as failure is certain (spec §5.3 already says so); B covered here | credit, roll-back | strong (per-phase rewards and early termination in Factory/IndustReal/ANYmal) | M (hook must forward G2's per-move ok_* flags) | env spec §5 reward/termination | R2 #3, R3 #3, R1 #5 |
| D3 | **Shorter horizon**: γ 0.99 once D2 gives per-move outcomes; n-step 3 with a custom Dict buffer; shaping as γΦ′ − Φ | credit | medium | M (custom buffer + tests) | gamma (open item) | R2 #6–7, R1 #5 |
| E | **Stiffness-gain residual** (VICES-style) instead of setpoints | contact quality | good, but a different action design and a stability check | L | yes: P-146 D2 action space | R3 #7 (later ablation) |

Not recommended now (all three reports): RUDDER/return decomposition, HER, learned gates, barrier functions,
constrained SAC, weighted controller fusion — evidence exists but cost is high and A, C1, D1, D2 target the same
failures more directly. A Q-based gate must never be used at evaluation (the critic reads privileged state, P-146 D3).

## 5. Diagnostics first (`PROPOSAL`, evaluation only, no training; about half a day of compute)

| ID | Test | Decides |
|---|---|---|
| X1 | From existing pilot and B0 records: which move and phase first broke a G2 check, by U / U′ / U2, with the last P6 action | whether release (P7–P8) is where failures start |
| X2 | B0 + fixed Gaussian residual noise, no learning, σ ∈ {0.37, 0.135, 0.05}, same seeds | how much of the training drop is exploration noise (C1) |
| X3 | The pilot's 50k policy re-evaluated with the residual forced to 0 from the open command (and from mid-P6), same 40 pilot seeds, paired | whether A alone removes the new failure modes |
| X4 | Fit a simple classifier: do cumulative critic-missing quantities predict episode pass better than the current critic inputs? | supports D1 |

## 6. Recommendation (`PROPOSAL`)

A **mixture**, in two steps, because the failures have at least two separate causes (release exposure and
exploration/learning dynamics), and credit assignment limits any fix:

1. Run X1–X4 (no training).
2. One new 50k-step SAC pilot ("pilot 2"), same seeds and evaluation as pilot 1, with the package the diagnostics
   support. Expected default package: **A + C1 + D1 + D2**, plus **C3** (cheap). **C2** if X3 shows the policy still
   degrades B0 with release protected. **B** is absorbed into D2; **C4/C5** only if X2 shows noise alone breaks B0
   at small σ; **D3** and **E** deferred.
3. Choose the per-seed budget (P-151) only after pilot 2 beats or matches B0 on the paired pilot seeds.

Cost of the alternative (running 1e5–2e5 steps per seed on the current setup): about 25 h per seed with a learning
curve that has not reached B0 by 50k steps and deterministic policies that are worse than B0 on the same seeds.
