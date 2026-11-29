# G3 credit assignment and reward design for the residual SAC: literature, our reward, and ranked options

**Date:** 2026-11-29 · **Status:** literature review plus a reading of the committed reward code. Nothing here is a
`VALIDATED_RESULT`. No simulation was run, no code, specification or decision was changed, and every `PROPOSAL` needs
the user's approval (and, where it touches the G3 pre-registration, a recorded decision). This note extends
[`G3_RL_LITERATURE_UPDATE_2026-11-28.md`](G3_RL_LITERATURE_UPDATE_2026-11-28.md) (U01–U33) and
[`CONTACT_AND_RL_FINDINGS.md`](CONTACT_AND_RL_FINDINGS.md) (S50, S51, L01–L34, C01–C21) and does not repeat their
sources; it cites them by ID where they bear on a point. New sources are CA01–CA22 (§9).

**How it was made.** One session, no subagents. Every new source was opened in this session on 2026-11-29: an arXiv
abstract page, an HTML full text through a summarising fetch tool, or a PDF converted locally with `pdftotext` and
searched (marked "full (pdftotext)"; those quotations are verbatim). SB3 behaviour was read from the installed
package in the project's WSL venv (`stable-baselines3==2.9.2`, as pinned in `pyproject.toml`). Project facts come from
`experiments/PHASE_3_G3_ENV_SPEC.md` (ENV_SPEC) and the code it cites; line numbers are as of commit `2cf1e7f`.

**Tags:** `FACT` (stated in the source at the access level in §9, or read from our code), `INFERENCE` (this review's
reasoning), `PROPOSAL` (a suggestion for the user). The pilot numbers in the problem statement below were given to
this session by the caller and are **UNSCORED**; they were not re-derived here.

---

## Summary

1. **Our shaping already "sees" roll-back and residual misalignment, but too weakly and too linearly to matter.**
   `FACT` (code): the end-of-move potentials are taken after G2's roll-back (P8) and paid at the next decision. With
   the weights in force, a 12–43° wrong layer angle at the end of a U/U′ move costs 0.13–0.48 reward (half that for
   U2), against a 10-point swing of the terminal ±5. And the progress potential is nearly flat at G2's pass/fail line:
   a turn error of 1.5° (pass) and 2.5° (fail) differ by 0.011. `INFERENCE`: only the terminal distinguishes success
   from failure, and it arrives once per ≈ 215 decisions.
2. **The critic cannot tell which of the three moves it is in, or how much of the trial-level budget has been used.**
   `FACT` (code): the critic vector has no move index or remaining-decision count, and slip, core rotation and drift
   restart at every move. G2's trial-level checks (total core rotation ≤ 2°, total slip ≤ 2 mm, every cubie ≤ 4° at the
   end) depend on the whole episode. `INFERENCE`: B0's own failures (total core rotation) and any move-1 failure give
   −5 at a state the critic sees as identical to a passing one. This is the state aliasing that Pardo et al. (CA05)
   describe for missing time information, and it is the most direct reading of "the critic cannot attribute the
   delayed outcome".
3. **Published contact-rich RL does not judge several sub-tasks by one end-of-episode verdict.** Factory (CA14),
   IndustReal (CA15) and the ANYmal giant-cube layer turn (CA17) train **one policy per phase or skill** with
   per-episode success bonuses and early termination. Dactyl's Rubik's cube (CA12) and DeXtreme (CA13) run **many
   goals per episode** but pay a bonus **at every goal reached** (+5 and +250). No source read here uses a single
   pass/fail verdict over several sub-tasks (`INFERENCE`, limited to the sources read).
4. **The closest published cube-layer reward (CA17, ANYmal) contains exactly the terms our failures point to.** These
   are: progress paid only above the best value so far; penalties for layer misalignment, cube translation and contact
   force; a one-time success bonus only after the goal **holds** for several steps; and, after success, rewards for
   holding the target layer angle and for **not touching the cube**. Weights and formulas are not published (`FACT`).
5. **Practical in SB3 2.9.2:** per-move rewards and early termination (environment-side only); critic-only extra
   fields; γ; exploration spread (`--log-std` exists). n-step returns exist in SB3 2.9.2, but `FACT` (installed
   source) SB3 asserts `n_steps == 1` for Dict observation spaces, and our observation is a Dict. So n-step needs a
   custom buffer. RUDDER/RRD (CA03, CA04) and HER (CA07) are poor fits at our budget and task structure (§5).
6. **Top recommendations (`PROPOSAL`, ranked in §7):**
   - (i) two evaluation-only diagnostics before any retraining: an exploration-noise tolerance curve, and
     phase-ablation replays of the pilot policy (a deterministic simulator gives paired attribution);
   - (ii) make the critic Markov: move index, decisions left, and cumulative trial-level quantities;
   - (iii) a per-move verdict reward with early termination when a move has certainly failed;
   - (iv) a residual that returns to zero before the gripper opens;
   - (v) smaller exploration spread or bounds;
   - (vi) γ and n-step only after (ii) and (iii).

---

## 0. The problem, and what our reward actually computes

### 0.1 Pilot observations (caller-supplied, UNSCORED, 2026-11-29)
- B0 passes G2 in about 73–78 % of 3-move episodes; all its failures are core rotation > 2°.
- Residual SAC (SB3; 6-D bounded setpoint residual; 20 Hz; ≈ 200 decisions per episode; γ = 0.995; 50k steps):
  - training pass rate 22–42 %;
  - deterministic evaluation (early) 1/8, against B0's 4/8 on the same seeds.
- New failure modes:
  - the layer rolls back after the turn;
  - a wrong final state, with cubies 12–43° misaligned;
  - a guard stop;
  - apparently near release or hand-off, and on U2 half-turns.

### 0.2 Reward as implemented (`FACT`, ENV_SPEC §5.1; `g3_env.py:60`, `:261-300`)
- r_k = Σ w·ΔΦ (progress P, slip S, core rotation Θ, drift D), minus three penalties (F/T peak, ‖a‖², ‖Δa‖²), plus R_end.
  - Weights: prog 1.0; slip, rot, drift 0.5; ft 0.05; a and Δa 0.01; end 5.
  - R_end = +5 if G2 passes the **3-move** record, −5 otherwise or on an early terminal (T3–T7).
- P = 1 − min(|φ* − φ| / |φ*|, 2). φ is the mean layer-member angle about the face, relative to the core, unwrapped,
  and relative to the **current move's** start. φ* = −90° for U, +90° for U′, −180° for U2.
- **Move ends:** the hook sends a privileged snapshot after G2's end-of-move measurements, i.e. **after the roll-back
  (P8)**. The shaping from the move's last decision to that snapshot is paid at the first decision of the next move,
  or at the terminal step for move 3 (`_flush_move_ends`, `g3_env.py:292-300`).
- The shaping uses the undiscounted difference Φ(s′) − Φ(s), not γΦ(s′) − Φ(s) (`_shaping`, `g3_env.py:287-290`).

### 0.3 What follows from this (`INFERENCE` from the code above; checkable without simulation)
- **A1. Roll-back is seen, but weakly.** A layer that ends the move 12–43° short of its target loses
  ΔP = 12/90 … 43/90 = 0.13–0.48 for U/U′, and 0.07–0.24 for U2, at weight 1. The hypothesis "the reward does not see
  roll-back until the terminal" is therefore only partly right: the signal exists one transition after the move's
  last action, but it is 3–15 % of the terminal swing. The last decision's action is held through P7 (the gripper
  opens) and ramped to zero through P8, so this one action's consequences for release land in one transition. That
  attribution is short; its weight is small.
- **A2. P has almost no slope at G2's pass/fail line.** G2 requires turn error ≤ 2°, roll-back ≤ 1°, every cubie's end
  misalignment ≤ 4°, and the oracle state. ∂P/∂φ = 1/90 per degree for U and U′ (1/180 for U2). So "just passes" and
  "just fails" differ by about 0.01 reward, far below the per-step noise of the action and F/T terms during
  exploration. Only R_end separates them.
- **A3. The shaping is not policy-invariant (and was not meant to be).** Ng et al. (CA01) give invariance for
  F = γΦ(s′) − Φ(s). Grzes (CA02) shows that in episodic tasks the potential must be **zero at the state where the
  trajectory stops**, or the terminal term "depends on actions ... and, as a result, this term can modify the policy"
  (CA02, discussion of its Eq. 3, verbatim).
  - Our potentials are non-zero at every move end and at the terminal, so the shaping is a dense **outcome** reward
    on end-of-move P, S, Θ, D. ENV_SPEC §5.1 already calls it "guidance only".
  - The missing γ adds about (1 − γ)·Φ per step, i.e. a small bonus for reaching high P early: at γ = 0.995 about
    0.005·P per decision, ≲ 0.3 per move.
  - Neither effect is large. Both mean the shaping's optimum is not guaranteed to be G2's optimum, which is why the
    terminal weight matters.
- **A4. The critic's state is aliased across moves (the strongest structural finding).**
  - Critic fields (`CRITIC_FIELDS`, `g3_env.py:63-65`; `_critic`, `:274-285`): φ and slip, rotation and drift
    vectors relative to the current move's start; latched penetration and contacts; t0 offset; misalignment bound;
    magnet tilt.
  - Missing:
    - the move index (1, 2, 3);
    - the number of decisions left in the episode;
    - the **cumulative** core rotation and slip since t0, which G2's trial-level checks (and B0's failure mode)
      depend on;
    - the absolute misalignment of every cubie;
    - whether an earlier move already failed.
  - After a move-1 failure, the moves-2–3 states can look like a passing episode's, yet every transition there
    bootstraps toward −5. Pardo et al. (CA05) name this failure for time limits: without the remaining time in the
    input, "state aliasing and invalidation of experience replay".
- **A5. Distance and discount.**
  - A move-1 failure is paid ≈ 140–170 decisions later; 0.995^143 ≈ 0.49.
  - At the first decision, 0.995^215 ≈ 0.34 (0.99^215 ≈ 0.12, ENV_SPEC §2.3).
  - With 1-step TD at UTD 1, the terminal value must propagate back through ≈ 150 bootstraps from ≈ 230 episodes
    (50k / 215).
- **A6. Exploration noise is large near contact.**
  - `train.py` sets the SAC log-std bias to −1 by default (`train.py:16`, `:107`). Pre-tanh σ ≈ e⁻¹ ≈ 0.37, about
    0.35 of the bound after tanh: about ±1.1 mm, ±0.7° tilt and ±0.5° J7, i.i.d. every 50 ms, including the
    decision held through gripper opening.
  - SB3's automatic entropy target is −dim(A) = −6 (`sac.py:172-174`, `FACT`), i.e. σ ≈ 0.09 per dimension once α
    has adapted.
  - So part of the 22–42 % training pass rate may be exploration noise rather than a worse mean policy. §7 E1 tests
    this.

---

## 1. Potential-based shaping and its limits

| Source | What it establishes (`FACT` at the access level in §9) | Bearing on us (`INFERENCE`) |
|---|---|---|
| CA01 Ng, Harada, Russell (ICML 1999) | Shaping by a difference of potentials preserves optimal policies, and this is "a necessary condition for invariance"; non-potential shaping explains known shaping "bugs" (abstract) | Our telescoping per-move terms are potential-like; they cannot create a reward loop (mid-move excursions cost nothing). They give no gradient where G2 decides pass/fail (A2) |
| CA02 Grzes (AAMAS 2017), full (pdftotext) | In finite-horizon or terminated trajectories, invariance needs Φ = 0 at the state where each trajectory stops, including states where a time limit stops it; otherwise the term γᴺΦ(s_N) "can modify the policy" | Our shaping is an end-of-move outcome reward (A3). That is fine as long as R_end dominates where shaping and G2 disagree |
| CA11 Skalse et al. (arXiv 2022, rev. 2025) | Reward hacking defined formally; "unhackability is a very strong condition"; simplifying a reward usually does not make it unhackable (abstract) | Every new penalty term must be a quantity G2 itself judges, or be capped. Otherwise SAC can trade it against the terminal |
| CA14 Factory (RSS 2022), full (pdftotext) | Screw subtask, 3 seeds per cell. Linear keypoint reward −‖d‖: 83.6 % success; exponential e^{−‖d‖}: 0.5 %; inverse 1/(1+‖d‖): 0 % (Table XII) | Sharper shapes near the goal are not automatically better; a **thresholded event** term (§7 P3) is preferable to a steeper P |
| CA13 DeXtreme (ICRA 2023), full (first ≈ 100k of 109k characters) | Per-step rotation term 1/(d + 0.1) (weight 1.0) plus a 250 bonus when d < 0.1 rad; action, action-delta and joint-velocity penalties (Table 2) | The dense term is steep near the goal **and** a large discrete bonus marks success: a shape our P lacks |
| CA17 ANYmal giant cube (arXiv 2026), full (summarising fetch) | Progress reward "only when it exceeds the best value reached so far", capped per step; penalties for cube translation, layer misalignment and excessive contact force; one-time success bonus once the goal holds for a set number of steps; after success, rewards for holding the target layer angle, restoring the base pose and **not touching the cube**; penalties ramped up from zero by a curriculum. Weights and formulas deferred to a code release | The only published RL layer-turn reward found. Its post-success "hold angle, do not touch" terms target exactly our roll-back-at-release failures |

**Reading (`INFERENCE`).** Shaping theory explains why the dense terms do not mislead in the large. It does not make
them informative at the decision boundary. The robotics practice above adds explicit, thresholded success events and
failure-specific penalties (misalignment, contact force, touching after success). It does not steepen the progress
potential, and Factory's Table XII warns against that.

---

## 2. Episode and horizon structure, and credit-assignment machinery

### 2.1 Per-sub-task episodes versus multi-goal episodes (`FACT`)
- **Factory (CA14):** nut-on-bolt split into Pick, Place and Screw subpolicies, each trained separately with its own
  success bonus.
  - Screw: "early termination was applied on success and failure".
  - Chaining by training each subpolicy's start distribution to span the previous one's end states gave 74.2 %
    end-to-end, against Screw alone at 85.6 %. The paper notes "3 perfectly-coupled subpolicies with 90% success
    rates can produce a combined policy with a 72.9% success rate".
- **IndustReal (CA15):** one policy per task phase (Reach, Pick, Place, Insert).
  - Horizon T = 128 with γ = 0.99 (Reach, Pick, Place); T = 256 with γ = 0.998 (Insert); GAE λ = 0.95 (Table XI).
  - Sparse success bonus 10 (Table VI).
  - A sampling-based curriculum gave 88.6 % against 66.8 % (none) and 32.4 % (standard curriculum) (Table II).
- **ANYmal cube (CA17):** one PPO teacher per skill, including "Rotate CCW". Episode length and γ are not stated.
- **Dactyl Rubik's cube (CA12):** an episode chains goals (rotations and flips) and ends at 50 consecutive successes,
  a drop, or a timeout (800 steps to the next goal).
  - Reward = change in distance to goal + 5 per goal achieved − 20 per drop (§6.1).
  - PPO γ = 0.998, GAE λ = 0.95 (Table 14).
  - Face rotations are only commanded when all faces are within 0.1 rad of aligned (Appendix C.1).
  - The physical robot "first aligns faces after performing a flip before attempting a rotation to avoid interlocking
    due to misalignment" (§8.4.2).
- **DeXtreme (CA13):** consecutive goals in one episode without reset; +250 per goal; γ = 0.998 (0.99 for MLP
  policies).
- **QT-Opt (CA18), industrial-scale grasping (Google / X):**
  - reward 1 at the end on success, otherwise 0; −0.05 per step;
  - at most 20 steps;
  - γ = 0.9 in the main ablations;
  - "a reward penalty did better than decreasing the discount factor" (App. A, Table 3).

**Reading (`INFERENCE`).** Two patterns work in the literature:
- per-sub-task episodes with their own success and termination (assembly practice);
- long multi-goal episodes that pay a **per-goal** bonus (dexterous in-hand practice, at 10⁹–10¹⁰-sample PPO scale).

Our design is a third pattern: multi-goal episodes paid only by an **episode-level** verdict. It was not found in any
source read. Note also that Dactyl does not start a rotation from misaligned faces; our P-148 starts misalign every
face by U(−m, m), m ∈ [3, 6]°, on purpose.

### 2.2 Episode boundaries inside a continuing physical run (`FACT`, CA05)
- Pardo et al. distinguish two cases:
  - a time limit that is part of the task: give the agent the remaining time as input;
  - a time limit that only diversifies experience: bootstrap from the value of the final state ("partial-episode
    bootstrapping").
- `FACT` (installed SB3 2.9.2): `ReplayBuffer` stores `info["TimeLimit.truncated"]` and does not cut the bootstrap at
  truncation (`buffers.py:277-278`).

`INFERENCE` for us: a move boundary can be made either a true terminal, with a per-move outcome (Factory), or a
truncation that bootstraps into the next move. In both cases the critic needs the move index and the cumulative
state (A4).

### 2.3 Discount (`FACT`, CA10, CA18)
- Jiang et al. (CA10): the planning horizon "is a complexity control parameter". A shorter horizon can give a better
  policy when the model is estimated from data (abstract).
- QT-Opt (CA18): γ = 0.9 over ≤ 20 steps.
- `INFERENCE`:
  - γ = 0.995 over ≈ 215 decisions keeps the terminal visible from the start (0.34) but makes value targets
    long-horizon and noisy;
  - γ = 0.99 over a **per-move** horizon (65–85 decisions; 0.99^72 ≈ 0.49) fits only if success is also paid per
    move;
  - changing γ alone, with an episode-level verdict, trades one problem for the other.

### 2.4 Multi-step targets
- **`FACT` (CA21, CA22):** SB3 2.7.0 (2025-07-25) added `n_steps` for off-policy algorithms, through
  `NStepReplayBuffer`. In the pinned 2.9.2:
  - `off_policy_algorithm.py:190-193` selects `DictReplayBuffer` for Dict spaces and asserts
    `"N-step returns are not supported for Dict observation spaces yet."`;
  - `NStepReplayBuffer` handles termination and truncation inside the window (`buffers.py:891-929`);
  - it applies no off-policy correction.
- **`FACT` (CA06, abstract):** uncorrected ("non-conservative") Peng's Q(λ) "often outperforms" conservative methods in
  complex continuous control, and is proven to converge if the behaviour policy slowly tracks the greedy one.
- ResFiT (U02, earlier review) used n-step 3 with an off-policy residual.
- `INFERENCE`: n = 3–5 cuts the bootstrap chain for a terminal 150 decisions away by 3–5×. That helps, but it does not
  remove A4's aliasing.
- Cost: a ≈ 60-line Dict n-step buffer (combine `DictReplayBuffer` storage with `NStepReplayBuffer._get_samples`
  logic), plus unit tests against the toy environments in `experiments/G3_env/deps_probe/`.

### 2.5 Return decomposition and relabeling
- **`FACT`:**
  - RUDDER (CA03, abstract; NeurIPS 2019 per CA04's references) redistributes a delayed reward by an LSTM return
    predictor. It claims "exponentially faster" learning than TD(λ), MC and reward shaping on artificial
    delayed-reward tasks, and gains on PPO Atari.
  - RRD (CA04, ICLR 2022, full via pdftotext) learns a Markov proxy reward from random length-64 subsequences of
    1000-step MuJoCo episodes whose only reward is the episode sum. It is built on SAC and beats IRCR and RUDDER
    there. CA04 notes RUDDER's "long-term return prediction is a hard optimization problem and requires on-policy
    samples". Curves are from 30 runs. The number of environment steps per run was **not checked**.
- **`INFERENCE`:**
  - Both learn a reward model from episode outcomes. We have ≈ 230 episodes per 50k steps, and our episodic reward is
    a binary verdict on a non-sum-decomposable conjunction of thresholds (trial-level checks couple the moves). That is
    a poor regime for a learned redistribution, and a learned proxy is a new surface for reward hacking (CA11).
  - Where we know which move failed and why (G2's per-move `ok_*` flags), a hand-written per-move redistribution is
    exact and free. That is option P3.
- **HER (CA07, abstract):** relabels goals for binary, sparse, goal-reaching rewards with any off-policy algorithm.
  `INFERENCE`: our goals are three discrete legal turns judged by many non-goal checks (slip, rotation, contacts,
  oracle), so "the angle actually reached" is rarely a legal goal and the other checks cannot be relabeled. Low fit.

### 2.6 Start-state curricula (`FACT`, abstracts)
- JSRL (CA08): a guide policy rolls in for the first part of an episode and an exploration policy acts afterwards. A
  curriculum shrinks the guide's share. The paper gives a bound showing this can turn exponential into polynomial
  sample complexity in the horizon.
- Reverse curriculum (CA09): start near the goal and move the start states outward.
- `INFERENCE`: B0 is a natural guide. "Residual active only in phase X" is a JSRL-style window. It matters which
  phases the residual is allowed to touch first (§7 P4).

---

## 3. Contact-rich manipulation reward practice: compact comparison (`FACT` unless marked)

| Work | Task | Episode structure | Success / failure terms | Discount / horizon | Access |
|---|---|---|---|---|---|
| CA12 Dactyl Rubik's (OpenAI 2019) | Hand: cube face rotations and flips | Many goals per episode; ends at 50 successes, drop, or 800-step timeout | Δdistance + 5 per goal − 20 per drop; rotations only from aligned faces (0.1 rad) | PPO γ 0.998, λ 0.95 | full (summarising) |
| CA13 DeXtreme (NVIDIA 2022/23) | Hand: cube reorientation (no face turns) | Consecutive goals, no reset; ends on drop or 80 s stuck | 1/(d+0.1) + 250 per goal (d < 0.1 rad train, 0.4 rad test); action, Δaction and joint-velocity penalties | γ 0.998 (0.99 for MLP) | full, ≈ 92 % |
| CA14 Factory (NVIDIA, RSS 2022) | Nut on bolt (Pick, Place, Screw) | One subpolicy per phase; early termination on success and failure | Keypoint distance (linear best) + success bonus; "reward functions ... never involved contact forces" | PPO; Table IX | full (pdftotext) |
| CA15 IndustReal (NVIDIA, RSS 2023) | Peg and gear insertion | One policy per phase; sampling-based curriculum | SDF distance (88.6 % vs 1.8–54.2 % for other distances) + success 10; SAPU weights each episode's return by 1 − tanh(max interpenetration / ε) and filters > 1 mm (84.9–87.6 % vs < 40 %) | T 256, γ 0.998, λ 0.95 (Insert) | full (summarising) |
| CA16 FORGE (NVIDIA, 2024) | Snap-fit, nut threading, gear meshing | — | Force threshold during training; policy also predicts success for early termination (abstract) | — | abstract |
| CA17 ANYmal cube (ETH, 2026) | Legged robot turns a 40 cm cube's layer | One teacher per skill | Best-so-far progress; misalignment, translation and force penalties; success after a hold; post-success hold-angle and no-touch rewards; penalty ramp | PPO, 50 Hz; γ not stated | full (summarising) |
| CA18 QT-Opt (Google/X, CoRL 2018) | Real grasping, 580k attempts | ≤ 20 steps | Binary end reward, −0.05 per step | γ 0.9 | full (pdftotext) |
| CA19 Offline meta-RL insertion (Zhao et al., ICRA 2022) | Industrial insertion | — | Reward type not stated in the abstract | — | abstract |

Earlier IDs with reward facts (not re-read today): L01 (Schoettler et al., Siemens/Berkeley, "natural" rewards for
industrial insertion), S50 (residual RL block insertion), L26 (Dactyl 2018), L30 (Popov et al.).

**Other cube face-turning RL found:**
- CA17 (legged; layer turns by foot);
- FINGR (L29: imitation, 2×2×2, not RL reward);
- the project's own public repository (seen in search; not a source).

No parallel-gripper or bimanual RL face-turn reward was found.

## 4. Industry practice that is publicly documented (`FACT`, with limits)
- Public reward details from industry are almost all research papers by industrial labs:
  - NVIDIA: CA13–CA16;
  - Google and X: CA18;
  - DeepMind / Intrinsic-affiliated authors: CA19 (affiliations not shown on the abstract page, so not asserted);
  - Siemens with Berkeley: L01, S50.
- No deployed-product documentation of reward design was found.
- The common elements are:
  - binary or thresholded success from an automatic check (QT-Opt's background subtraction, Factory's and
    IndustReal's thresholds);
  - phase decomposition with scripted or classical parts kept where they already work (Factory notes that Pick and
    Place "can be solved with classical grasping and motion controllers");
  - early termination;
  - discarding or down-weighting episodes that exercise simulator artefacts (IndustReal's SAPU).

## 5. Mapping onto the candidate fixes (evidence strength / cost in our SB3 setup / fit)

| Fix | Evidence | Cost here | Fit (`INFERENCE`) |
|---|---|---|---|
| **(a) Narrower window**, especially no residual at release | Indirect: JSRL (CA08) supports guide-policy windows; CA17 rewards "not touching" after success; B0 has no roll-back failures in the pilot (caller fact). No paper tests "residual off before release" | Low. `tail="zero"` already exists in `residual_arm.py` (`:136`, `:262-264`) but `g3_env.py:116` hard-codes `tail="spec"`. A "ramp to 0 across P6" mode is a few lines plus a test | **High** if E2 (§7) shows the release-phase residual causes the roll-backs; otherwise moderate (fewer decisions, shorter horizon) |
| **(b) Roll-back / misalignment penalty** | CA17 (misalignment penalty, post-success hold-angle and no-touch); CA12 (rotations only from aligned faces); CA14 warns against steeper distance shapes | Low. The hook already measures φ after roll-back; G2 computes roll-back and per-cubie misalignment | **Medium-high** as a **thresholded per-move event** (G2's own tolerances), low as a steeper P (A2, CA14) |
| **(c) Smaller bounds or B0 warm start** | U01 (λ ≈ 0.1 scale, 20k B0 warm-up essential), L06 (bounded residual essential), U06 (1–2 mm per step); A6 | Trivial: `--log-std`, `target_entropy`, `BOUNDS`. Warm start already done (prefill) | **High** for exploration spread (tested cheaply by E1); bounds are a D2 decision and need user approval |
| **(d) Shorter reward horizon, per-move episodes, better credit** | Factory, IndustReal, ANYmal (per-phase episodes); Dactyl, DeXtreme (per-goal bonuses); CA05 (aliasing, bootstrapping); CA06, U02 (n-step); CA10, CA18 (short horizons) | Per-move reward and early termination: low-moderate (hook must forward per-move `ok_*`). Markov critic: low. γ: trivial. n-step: moderate (custom Dict buffer). Logical per-move resets: moderate-high (reset semantics, prefetch) | **High**, in the order: critic Markov → per-move verdict → γ / n-step |
| Return decomposition (RUDDER, RRD) | CA03, CA04 on MuJoCo episodic-reward benchmarks and Atari | High (reward model, training loop changes) | **Low** at ≈ 230 episodes per 50k steps; adds a hackable learned reward |
| HER | CA07 | Moderate | **Low** (§2.5) |
| SAPU-like episode weighting | CA15 | Low | Low: our T5 and T7 already terminate on penetration and magnet-validity breaches |

---

## 6. Searches that came up empty, and items not relied on
- An RL reward for turning a cube layer with parallel grippers or two arms. CA17's exact formulas are deferred to a
  future code release (project page `leggedrobotics.github.io/rubik-skills`, not opened).
- A residual-RL paper that switches the residual off before a release or hand-off and measures the effect.
- Any source using a single end-of-episode verdict over several chained contact sub-tasks.
- Deployed-product (non-paper) documentation of reward design for RL manipulation.
- Not opened, not relied on: Wiewiora (2003) on shaping vs Q-initialisation; Devlin & Kudenko (2012) dynamic PBRS
  (cited inside CA02); Align-RUDDER (2009.14108); hindsight credit assignment (Harutyunyan et al. 2019); Fedus et al.
  hyperbolic discounting (1902.06865); Wu et al. "Learning dense rewards for contact-rich manipulation" (ICRA 2021);
  the 2022 Rubik's-cube manipulation benchmark (2202.07074).

---

## 7. Ranked options for our case (`PROPOSAL`, each with a cheap falsifiable experiment)

Ordering rule: first the experiments that tell us **which** mechanism is failing, at evaluation cost only. Then the
changes that remove a structural defect (A4) at no physics cost. Then reward and horizon changes. All experiments
reuse the paired, deterministic start seeds of `eval_policy.py` (block `pilot`). Cost figures use P-150's 2.65
decisions/s on 8 environments, i.e. about 8–10 min per batch of 8 episodes.

**E0. Re-read the pilot records first (zero simulation; `INFERENCE`-checking).** From the existing evaluation and
training logs, tabulate for every pilot failure:
- the failing move;
- the G2 `fail_reasons`;
- per-move roll-back, turn error, end misalignment and core rotation;
- the move type (U, U′, U2);
- the last-decision action magnitude.

**Falsifies:** "failures cluster at release" (if roll-back and misalignment failures are not in P7–P8 or are not
associated with the last held action, P4 below drops in rank).

**P1. Diagnose before retraining (two evaluation-only experiments).**
- **E1, exploration-noise tolerance curve:**
  - Run zero-mean random residuals with the SAC sampling law (tanh of a Gaussian, per-dimension σ ∈ {0.37, 0.135,
    0.05}) and no learning, on 40 pilot seeds each.
  - Cost: ≈ 3 × 50 min. Needs a Gaussian-σ variant of `RandomResidual`; the current one is uniform at full bound,
    i.e. B1.
  - **Prediction if A6 is right:** pass at σ = 0.37 is near the 22–42 % training rate; at σ = 0.05 it is near B0.
  - **Falsified if** σ = 0.37 passes ≈ B0. Then training-time failures are the policy mean, not noise.
- **E2, phase-ablation replay of the pilot's final policy:**
  - On the seeds where B0 passes and the pilot fails (plus all others), run the same deterministic policy with the
    residual forced to 0:
    - (i) from the open command on (the existing `tail="zero"`);
    - (ii) across P6, a cosine to 0 before opening;
    - (iii) in P5–P6;
    - (iv) everywhere except P5.
  - Cost: 4 variants × ≈ 50 min.
  - **Prediction if the release hypothesis is right:** (i) or (ii) removes the roll-back and misalignment failures
    and leaves the others.
  - **Falsified if** they persist under (ii). Then the cause is upstream (grasp or roll), and P4 is not the fix.

**P2. Make the critic Markov (critic-only; no effect on what the actor may observe).**
- Add to the critic vector:
  - move index (one-hot, 3);
  - decisions left in the episode (normalised);
  - cumulative core-rotation vector and slip vector since t0 (the quantities G2's trial-level checks use);
  - maximum absolute cubie misalignment so far;
  - per-move pass flags of completed moves.
- Evidence: CA05 (aliasing), L25 (asymmetric critic, earlier review). Cost: low (`_critic` and the hook snapshot;
  the critic Box grows from 22-D).
- **E3, offline and free:** from existing training logs and G2 records, fit a logistic classifier that predicts
  episode pass at the first decision of moves 2 and 3, from (a) today's critic fields and (b) those plus the
  cumulative fields.
  - **Prediction:** (b) has clearly higher held-out AUC.
  - **Falsified if** the AUCs are equal. Then aliasing is not why the critic fails, and P2 drops below P3–P5.

**P3. Pay a per-move verdict, and terminate training episodes when failure is certain.**
- At each move end, from G2's own per-move checks (oracle, turn error ≤ 2°, drift ≤ 1°, roll-back, core rotation,
  causality, contacts, no guard stop, slip ≤ 1 mm):
  - add +R_m on pass;
  - on fail, end the training episode at once with −5, under ENV_SPEC §5.3's own rule ("terminates on any condition
    that makes G2's failure certain"). A failed move fails the episode (ENV_SPEC §6).
- Keep R_end for the trial-level checks at the natural end.
- Evidence: per-goal bonuses (CA12 +5, CA13 +250, CA17 success-after-hold); early termination on failure (CA14).
  Hacking risk is low because the signal is G2's own verdict, not a proxy (CA11).
- Cost: low-moderate. The hook must forward the move's `ok_*` record in the `move_end` message. Evaluation is
  unchanged (it never stops early).
- Weights (R_m ≈ 1–2, versus the 0.5–1 total of per-move shaping) are pre-registration choices, set from a B0/B1
  return table, not from training curves.
- **E4:** a 50k-step SAC run, same seeds and settings as the pilot, P2 + P3 against the pilot.
  - **Prediction:** a deterministic checkpoint at 25k and 50k that is not worse than B0 on the 40 pilot seeds (paired
    McNemar), and a per-move pass rate that rises over training.
  - **Falsified if** the curve is as flat as the pilot's.

**P4. Return the residual to zero before the gripper opens (narrower window, variant of (a)).**
- Window P3–P5 with a cosine ramp to 0 across P6, so P7–P8 (open and roll-back) run exactly B0's setpoints. Decisions
  per move fall by ≈ 6.
- Contingent on E2(ii). Evidence: indirect (B0 shows no roll-back failures; CA17's no-touch-after-success; CA08's
  guide windows).
- Cost: low, but this is a change to ENV_SPEC §2.2 and §3.5 (`PROPOSAL` there), so it needs approval and a test that
  P7–P8 setpoints are bit-identical to B0's.
- **E5:** included in E2(ii) for the existing policy; for a retrained policy, the same paired evaluation as E4.

**P5. Reduce the exploration spread first, the bounds second (variant of (c)).**
- `--log-std −2` (σ ≈ 0.14) and/or a fixed `target_entropy` below −6. Halving `BOUNDS` (1.5 mm, 1°, 0.75°) only if E1
  shows that even σ ≈ 0.14 at full bounds costs passes.
- Evidence: U01 (λ ≈ 0.1), L06, U06 (1–2 mm per step), A6.
- Cost: trivial (flags). Bounds are D2-decided, so changing them is the user's call.
- **E6:** E1 already gives the noise-only curve. Then a 25k-step run at the chosen σ.
  - **Prediction:** training pass ≥ 60 % from the start (it starts at B0 + noise).
  - **Falsified if** training pass is still far below the E1 value for that σ (then the mean policy drifts, and P2–P3
    are the fix).

**P6. Horizon: γ = 0.99 with per-move outcomes; then n-step 3.**
- Only after P2 and P3, because γ alone with an episode-level verdict reduces the terminal's reach (§2.3).
- n-step needs a Dict n-step buffer (SB3 2.9.2 asserts against Dict + n-step, §2.4), with a unit test against a
  hand-computed n-step target on the toy environments.
- Evidence: CA10, CA18 (short horizons); U02, CA06 (n-step / uncorrected multi-step).
- **E7:** an ablation on the P2 + P3 configuration: γ ∈ {0.99, 0.995} × n ∈ {1, 3}, 25k steps each, one seed,
  read only as a screening signal, not as G3 evidence.

**P7. Small shaping corrections (low priority, near-zero cost).**
- Use γΦ(s′) − Φ(s) (A3).
- Add capped hinge terms only for quantities G2 judges and the shaping misses (absolute per-cubie misalignment beyond
  4°, roll-back beyond 1°), if P3 is not adopted.
- Do not steepen P (CA14 Table XII).

**Not recommended now:**
- RUDDER/RRD (data-poor regime, learned proxy reward);
- HER (no legal relabeling);
- a full logical per-move episode reset (same benefit as P2 + P3 at higher engineering cost);
- a JSRL-style curriculum (worth revisiting only if P4 restricts the window and learning is still slow).

**Suggested sequence (`PROPOSAL`):**
1. E0 (no simulation) and E3 (no simulation);
2. E1 and E2 (evaluation only, ≈ 6 h in total);
3. user decision on P2–P5 (some touch ENV_SPEC and D2);
4. one 50k-step run (E4) before any 1–2×10⁵-step budget is spent.

---

## 8. Limits
- One session on one day. "Not found" in §6 means not found in this session's searches.
- Several sources were read only as abstracts (CA01, CA03, CA05–CA11, CA16, CA19, CA20). "Full (summarising)" means
  an HTML full text read through a model-written summary; numbers were not cross-checked against PDFs except for the
  pdftotext sources (CA02, CA04, CA14, CA18). CA01's PDF was downloaded, but its fonts did not extract, so CA01 is
  abstract-level here; its theorem form is the one quoted in CA02.
- Every quantitative result is for its own task and simulator. None involves our two-arm, magnet-cube, torque-level
  impedance setup.
- §0.3 is a reading of the code at `2cf1e7f`, not a measurement. The pilot numbers in §0.1 are the caller's, UNSCORED,
  and not re-derived. Whether the pilot's roll-backs happen in P7–P8 is not established here (E0 and E2 test it).
- The trial-level check definitions (e.g. whether "total core rotation" is a vector sum or a per-move sum) were taken
  from ENV_SPEC §6 and not re-read in G2's code; P2's cumulative fields must match G2's definition exactly.

---

## 9. Source register (all accessed 2026-11-29)
Access levels:
- **full (pdftotext):** the PDF was fetched, converted locally and searched; quotations are verbatim;
- **full (summarising):** the HTML full text was read through a summarising fetch tool;
- **abstract:** an arXiv or proceedings abstract page;
- **docs / code:** official documentation or the installed package source.

| ID | Citation | Identifier / URL opened | Access | What it actually establishes (for this note) |
|---|---|---|---|---|
| CA01 | A. Y. Ng, D. Harada, S. Russell, "Policy Invariance Under Reward Transformations: Theory and Application to Reward Shaping", ICML 1999, pp. 278–287 | https://mlanthology.org/icml/1999/ng1999icml-policy/ ; PDF https://people.eecs.berkeley.edu/~pabbeel/cs287-fa09/readings/NgHaradaRussell-shaping-ICML1999.pdf (fonts not extractable) | abstract | Potential-difference shaping preserves optimal policies and is "a necessary condition for invariance"; non-potential shaping explains shaping bugs |
| CA02 | M. Grzes, "Reward Shaping in Episodic Reinforcement Learning", AAMAS 2017 (São Paulo) | https://www.cs.kent.ac.uk/people/staff/mg483/documents/grzes17goals-in-pbrs.pdf | full (pdftotext) | In terminated or finite-horizon trajectories the potential must be 0 at the stopping state, including time-limit stops, or shaping can change the policy (Eq. 3 and discussion) |
| CA03 | J. A. Arjona-Medina, M. Gillhofer, M. Widrich, T. Unterthiner, J. Brandstetter, S. Hochreiter, "RUDDER: Return Decomposition for Delayed Rewards", arXiv v3 2019 (NeurIPS 2019 per CA04's references) | arXiv:1806.07857, https://arxiv.org/abs/1806.07857 | abstract | Reward redistribution to return-equivalent MDPs; claimed exponential speed-ups over MC, MCTS, TD(λ) and shaping on artificial delayed-reward tasks; PPO Atari gains |
| CA04 | Z. Ren, R. Guo, Y. Zhou, J. Peng, "Learning Long-Term Reward Redistribution via Randomized Return Decomposition", ICLR 2022 | arXiv:2111.13485, https://arxiv.org/abs/2111.13485 ; PDF https://arxiv.org/pdf/2111.13485 | full (pdftotext) | SAC + learned proxy reward from length-64 subsequences of 1000-step episodic-reward MuJoCo tasks beats IRCR and RUDDER; RUDDER "requires on-policy samples" |
| CA05 | F. Pardo, A. Tavakoli, V. Levdik, P. Kormushev, "Time Limits in Reinforcement Learning", ICML 2018 (PMLR 80) | arXiv:1712.00378, https://arxiv.org/abs/1712.00378 | abstract | Time-limit handling: remaining time as input for fixed-period tasks; partial-episode bootstrapping otherwise; ignoring this causes state aliasing and invalid replay |
| CA06 | T. Kozuno, Y. Tang, M. Rowland, R. Munos, S. Kapturowski, W. Dabney, M. Valko, D. Abel, "Revisiting Peng's Q(λ) for Modern Reinforcement Learning", arXiv 2021 | arXiv:2103.00107, https://arxiv.org/abs/2103.00107 | abstract | Uncorrected multi-step Peng's Q(λ) converges under slowly tracking behaviour and often beats conservative methods in continuous control |
| CA07 | M. Andrychowicz et al. (10 authors), "Hindsight Experience Replay", arXiv v3 2018 | arXiv:1707.01495, https://arxiv.org/abs/1707.01495 | abstract | Sample-efficient learning from binary sparse rewards with any off-policy algorithm; robotic push, slide, pick-and-place |
| CA08 | I. Uchendu et al. (12 authors), "Jump-Start Reinforcement Learning", arXiv v2 2023 | arXiv:2204.02372, https://arxiv.org/abs/2204.02372 | abstract | Guide-policy roll-in plus exploration policy with a curriculum; horizon-polynomial sample-complexity bound |
| CA09 | C. Florensa, D. Held, M. Wulfmeier, M. Zhang, P. Abbeel, "Reverse Curriculum Generation for Reinforcement Learning", CoRL 2017 | arXiv:1707.05300, https://arxiv.org/abs/1707.05300 | abstract | Start-state curriculum growing outward from the goal for sparse-reward manipulation |
| CA10 | N. Jiang, A. Kulesza, S. Singh, R. L. Lewis, "The Dependence of Effective Planning Horizon on Model Accuracy", IJCAI 2016 pp. 4180–4188 (AAMAS 2015 version not opened) | https://ijcai.org/proceedings/2016/626 | abstract | Planning horizon (γ) acts as a complexity control; shorter horizons can give better policies with estimated models |
| CA11 | J. Skalse, N. H. R. Howe, D. Krasheninnikov, D. Krueger, "Defining and Characterizing Reward Hacking", arXiv v2 2025 | arXiv:2209.13085, https://arxiv.org/abs/2209.13085 | abstract | Formal reward hacking; unhackable proxies are rare; simplification seldom yields unhackability |
| CA12 | OpenAI, I. Akkaya et al., "Solving Rubik's Cube with a Robot Hand", arXiv 2019 | arXiv:1910.07113, https://ar5iv.labs.arxiv.org/html/1910.07113 (both halves) | full (summarising) | Reward Δdistance + 5 per goal − 20 per drop; multi-goal episodes (50 successes, drop, 800-step timeout); rotations only from aligned faces (0.1 rad); PPO γ 0.998, λ 0.95 (Table 14); failure modes (§8.4.2) |
| CA13 | A. Handa et al. (14 authors), "DeXtreme: Transfer of Agile In-hand Manipulation from Simulation to Reality", arXiv 2022; smaller version at ICRA 2023 | arXiv:2210.13702, https://arxiv.org/html/2210.13702 ; https://arxiv.org/abs/2210.13702 | full (summarising, first ≈ 92 %) | Reward table (1/(d+0.1), position, action, Δaction, joint-velocity, +250 goal); consecutive goals without reset; γ 0.998 |
| CA14 | Y. Narang et al. (12 authors), "Factory: Fast Contact for Robotic Assembly", RSS 2022 | arXiv:2205.03532, https://arxiv.org/abs/2205.03532 ; PDF https://arxiv.org/pdf/2205.03532 | full (pdftotext) | Per-phase subpolicies; early termination on success and failure; Screw linear reward 83.6 % vs exponential 0.5 % vs inverse 0 % (Table XII); chaining 74.2 % |
| CA15 | B. Tang, M. A. Lin, I. Akinola, A. Handa, G. S. Sukhatme, F. Ramos, D. Fox, Y. Narang, "IndustReal: Transferring Contact-Rich Assembly Tasks from Simulation to Reality", RSS 2023 | arXiv:2305.17110, https://arxiv.org/html/2305.17110 (both parts) ; https://arxiv.org/abs/2305.17110 | full (summarising) | SAPU return weighting and filtering by interpenetration; SDF reward; sampling-based curriculum; per-phase T, γ, λ (Table XI); success bonus 10 (Table VI) |
| CA16 | M. Noseworthy et al. (10 authors), "FORGE: Force-Guided Exploration for Robust Contact-Rich Manipulation under Uncertainty", arXiv v2 2025 | arXiv:2408.04587, https://arxiv.org/abs/2408.04587 | abstract | Force threshold in training, policies conditioned on maximum force, success prediction for early termination |
| CA17 | L. Amiet, G. Sánchez-Blanco Repgen, M. Mittal, V. Klemm, A. Cramariuc, M. Hutter, C. Cadena, "Solving a Giant Rubik's Cube with a Quadruped Robot", arXiv 2026-10-17 | arXiv:2610.24610, https://arxiv.org/html/2610.24610 ; https://arxiv.org/abs/2610.24610 | full (summarising) | Layer-turn reward structure (best-so-far progress, misalignment, translation and force penalties, success after hold, post-success hold-angle and no-touch, penalty ramp); per-skill PPO teacher; ±5° success; formulas deferred to a code release |
| CA18 | D. Kalashnikov et al. (12 authors), "QT-Opt: Scalable Deep Reinforcement Learning for Vision-Based Robotic Manipulation", CoRL 2018 | arXiv:1806.10293, https://arxiv.org/abs/1806.10293 ; PDF https://arxiv.org/pdf/1806.10293 | full (pdftotext) | Binary end reward, −0.05 per step, ≤ 20 steps, γ 0.9; per-step penalty beat lowering γ (App. A, Table 3) |
| CA19 | T. Z. Zhao, J. Luo, O. Sushkov, R. Pevceviciute, N. Heess, J. Scholz, S. Schaal, S. Levine, "Offline Meta-Reinforcement Learning for Industrial Insertion", ICRA 2022 | arXiv:2110.04276, https://arxiv.org/abs/2110.04276 | abstract | Industrial insertion via offline meta-RL + online fine-tuning; 100 % success claim; reward type not stated in the abstract |
| CA20 | T. Haarnoja et al., "Soft Actor-Critic Algorithms and Applications", arXiv 2018 | arXiv:1812.05905, https://arxiv.org/abs/1812.05905 | abstract | Automatic temperature tuning removes hand-tuning of the entropy weight (context for A6) |
| CA21 | Stable-Baselines3 changelog | https://stable-baselines3.readthedocs.io/en/master/misc/changelog.html | docs | `n_steps` / `NStepReplayBuffer` added in 2.7.0 (2025-07-25); 2.9.2 (2026-10-26) clarifies that `n_steps` is ignored with a custom buffer |
| CA22 | Stable-Baselines3 2.9.2 source in the project venv (`~/.venvs/rubiknetic`, WSL) | `common/off_policy_algorithm.py:181-197`, `common/buffers.py:193-278, 847-929`, `sac/sac.py:172-174` | code | Dict spaces assert `n_steps == 1`; `NStepReplayBuffer` handles termination and truncation, no off-policy correction; timeouts read from `TimeLimit.truncated`; auto target entropy = −dim(A) |

Earlier IDs cited (not re-read today): U01, U02, U06, U07 (G3 literature update); L06, L25, L26, L29, L30, S50, L01
(CONTACT_AND_RL_FINDINGS).
