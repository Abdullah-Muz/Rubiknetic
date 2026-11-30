# G3: a residual that plateaus at B0 — failure-focused training, alternatives to RL, and when to stop (2026-11-30)

**Status:** literature and industry review only. No simulation was run; no code, specification, pre-registration or
decision record was changed. Nothing here is a `VALIDATED_RESULT`; every `PROPOSAL` needs the user's approval.
It builds on [`G3_RESIDUAL_DEGRADATION_RESEARCH_2026-11-29.md`](G3_RESIDUAL_DEGRADATION_RESEARCH_2026-11-29.md) (RD..),
[`G3_CREDIT_ASSIGNMENT_REWARD_RESEARCH_2026-11-29.md`](G3_CREDIT_ASSIGNMENT_REWARD_RESEARCH_2026-11-29.md) (CA..),
[`G3_GATING_BOUNDS_EXPLORATION_RESEARCH_2026-11-29.md`](G3_GATING_BOUNDS_EXPLORATION_RESEARCH_2026-11-29.md) (W..),
[`G3_RL_LITERATURE_UPDATE_2026-11-28.md`](G3_RL_LITERATURE_UPDATE_2026-11-28.md) (U..) and the decision matrix
[`G3_PILOT_DECISION_MATRIX_2026-11-29.md`](G3_PILOT_DECISION_MATRIX_2026-11-29.md); re-used sources are cited by
their old ID with only new detail.

**Method.** One session. Every new source (P01–P41) was opened on 2026-11-30 through a web-fetch tool that returns a
**model-written summary** of the page; "full" means HTML full text read that way (long pages only to ~100,000
characters: "partial"); "abstract" means the arXiv/publisher abstract page only. Numbers quoted below are as that tool
returned them. No DOI was resolved except where a record printed it. Labels: `FACT` (stated by the source at the
access level given, or read from this repository), `INFERENCE` (my reading), `PROPOSAL` (a suggestion for the user).

## 0. Executive summary

1. `FACT` (repository): by the pre-registered P-155 rule, pilot 2 (22/33 vs B0 24/33; 0 B0 failures fixed, 2 broken)
   falls in **Stop** ("one more try" needs ≥ 1 B0 failure fixed). P-155 then leaves the user two choices: accept B0
   with RL reported as negative, or redesign what the residual adjusts.
2. `FACT` (X1 report): B0's failures are **not mainly cumulative** — 8 of 9 fail core rotation in **move 1**; one
   (50010) fails only the trial total (2.09°). Failures occur only at misalignment m ≥ 4° (0/6 at 3–4°, 9/27 at 4–6°).
   So the question is less "credit over a long episode" and more "can arm B's bounded setpoint residual stop the core
   from rotating in the first move at all?".
3. `INFERENCE`: the literature's failure-focused methods (start-state selection where the policy *sometimes*
   succeeds — DemoStart's zero-variance filter, P05; worst-ε training, P03; success-gated curricula, P08) only help
   if **a fix exists within the action authority**. ResiP (P11) states the residual is "a local correction mechanism"
   that "still relies on the base policy for macro-level behaviors" and saturates when base trajectories cannot be
   corrected locally. Neither our pilots nor the literature show that a ±3 mm / ±2° / ±1.5° arm-B residual can stop
   a core rotation that originates at the holding arm.
4. `PROPOSAL` (rank 1): before any more RL, run a **residual-authority existence test**: per B0-failing *training*
   seed, a black-box search (CMA-ES or random search, P20/P21) over a low-dimensional open-loop residual inside the
   D2 bounds, privileged simulator, move 1 only. Positive → failure-focused training / a parametric baseline is
   justified; negative → Stop is confirmed on mechanism grounds, and the choice is "accept B0" or "change the
   authority" (arm A, gains). Cost about half a day of compute for 3–4 seeds.
5. `INFERENCE` (industry): every industrial primary source found tunes **parameters of a structured controller**
   (FANUC/PFN servo tuning P32, ABB DOE patent P33, Intrinsic primitive-parameter patent P34, KUKA-iiwa BO studies
   P18/P19) or keeps the model-based controller and learns around it (Boston Dynamics, P31). No primary source was
   found describing a company dropping RL after a plateau; the closest practice is BD's failure-to-simulation loop and
   its "no regressions across hundreds of other scenarios" gate.
6. `INFERENCE`: constrained/Lagrangian RL (P12–P14) is a weak fit now: pilot 2 already has the Saute-like ingredient
   (core rotation ÷ 2° budget in the critic) plus a −5 per-move terminal, and the failure is mostly a move-1 event.

## 1. Context used (`FACT`, from the repository)

| Item | Value | Source |
|---|---|---|
| B0 on pilot seeds | 24/33 pass; 9 fail, all core rotation: 8 fail the per-move check first in move 1 (U2 4, U 3, U′ 1), 1 (50010) only the trial total 2.09° | P-150, `b0_rate/README.md`, X1 report §2.1 |
| Failure vs misalignment m | 3–4°: 0/6; 4–5°: 5/14; 5–6°: 4/13 | `b0_rate/README.md` |
| Pilot 2 (deterministic, 50k) | 22/33; b (B0 fail→pass) 0; c (B0 pass→fail) 2; McNemar p = 0.5; both failures move-2 `ok_core_rot` | `pilot2/analysis_final/summary.md` |
| Pilot 2 training (stochastic) | train-phase G2 pass 55 % vs prefill B0 79 %; 110 early terminals, all `move_fail` | same |
| Earlier evidence of any fix | pilot-1 50k policy with release protected: 1 B0 failure fixed, 13 passes broken | P-156 (2) |
| Simulator determinism | zero-residual episodes bit-identical per seed | P-150, P-153 |
| Cost | ~2.5 decisions/s at 8 envs; 50k steps ≈ 6 h of env time (pilot 2 wall time ≈ 13 h incl. learner) | summary.md, P-150 |
| Power on the pilot seeds | p < 0.05 (exact McNemar) needs ≥ 6 discordant pairs in one direction, i.e. fixing ≥ 6 of B0's 9 failures with 0 broken | summary.md |

## 2. Sources (new; access date 2026-11-30)

| ID | Title; authors; year/venue | URL / DOI | Access | What it actually establishes |
|---|---|---|---|---|
| P01 | "Prioritized Level Replay"; M. Jiang, E. Grefenstette, T. Rocktäschel; arXiv 2020 (v4 2021; no venue on page) | arXiv:2010.03934, https://arxiv.org/abs/2010.03934 | abstract | Replays training levels by estimated learning potential (TD error); emergent curriculum; better sample efficiency and generalisation on Procgen (games, not robots) |
| P02 | "Emergent Complexity and Zero-shot Transfer via Unsupervised Environment Design" (PAIRED); M. Dennis, N. Jaques, E. Vinitsky, A. Bayen, S. Russell, A. Critch, S. Levine; arXiv 2020 | arXiv:2012.02096, https://arxiv.org/abs/2012.02096 | abstract | Adversary generates environments maximising regret (antagonist − protagonist return) |
| P03 | "EPOpt: Learning Robust Neural Network Policies Using Model Ensembles"; A. Rajeswaran, S. Ghotra, B. Ravindran, S. Levine; ICLR 2017 | arXiv:1610.01283, https://ar5iv.labs.arxiv.org/html/1610.01283 | full (ar5iv) | Updates only on the worst ε-percentile of sampled trajectories (CVaR); ε = 0.1; **using the worst-case subset from the start was unstable** — they ran ε = 1 first (100 iters) then ε = 0.1; a value baseline is "crucial"; lower ε: less variance, small drop in mean return |
| P04 | "Robust Adversarial Reinforcement Learning"; L. Pinto, J. Davidson, R. Sukthankar, A. Gupta; arXiv 2017 | arXiv:1703.02702, https://arxiv.org/abs/1703.02702 | abstract | Zero-sum training against a learned disturbance adversary; MuJoCo locomotion; better robustness |
| P05 | "DemoStart: Demonstration-led auto-curriculum applied to sim-to-real with multi-fingered robots"; M. Bauza et al. (16 authors, Google DeepMind); arXiv 2024 | arXiv:2409.06613, https://arxiv.org/html/2409.06613 | full (≈98 %) | Start states drawn from demonstrations; **zero-variance filtering (ZVF)**: 4 probe episodes per start, train (50 episodes) only on starts where the policy "sometimes succeeds and sometimes fails". Sim plug insertion: demo starts without ZVF 0 %, with ZVF 97.2 %, full method 99.6 %. Notes ZVF can select starts where actions do not matter in stochastic environments |
| P06 | "Empirical Reset Pose Curriculum for Multi-Step Manipulation Tasks"; W. Wong; NeurIPS 2026 workshop poster | https://neurips.cc/virtual/2026/159694 | abstract (possibly truncated) | Reset pose adapted to measured sub-task performance so experience concentrates at the bottleneck; IsaacLab, 16 seeds; IQM success Cabinet 70.7→80.0 %, Factory 91.0→93.2 %, Lift 36.3→99.0 %. Workshop paper: weak evidence |
| P07 | "Emergent Dexterity via Diverse Resets and Large-Scale Reinforcement Learning" (OmniReset); P. Yin, T. Westenbroek et al. (12); arXiv 2026 | arXiv:2603.15789, https://arxiv.org/html/2603.15789 | partial | Diverse resets from four task-structure regions, sampled uniformly; **not failure-driven**; no curriculum; sim state-RL 89.6–95.0 % |
| P08 | "IndustReal" (= RD29 / CA15), new detail | arXiv:2305.17110, https://arxiv.org/html/2305.17110 | partial | Sampling-based curriculum: full start range from the start; lower bound of the start distribution moves +5 mm when success > 80 %, −3 mm when < 10 %; 88.6 % vs 66.8 % (no curriculum) vs 32.4 % (naive curriculum, "ineffective") |
| P09 | "Prioritized Experience Replay"; T. Schaul, J. Quan, I. Antonoglou, D. Silver; ICLR 2016 | arXiv:1511.05952, https://arxiv.org/abs/1511.05952 | abstract | Replay important transitions more often; DQN better on 41/49 Atari games |
| P10 | "Residual Reinforcement Learning Enhanced With Unsuccessful Episode Buffer"; P. Farkas, T. Bécsi, S. Aradi; IEEE Open J. Computer Society 7:37–48, 2026 | DOI 10.1109/OJCS.2025.3637504 (record: https://doaj.org/article/f76b60f7eca843ffac7ca4f31de169bf; abstract via api.semanticscholar.org) | abstract (summary only; IEEE/DOAJ pages blocked) | Second network corrects a pre-trained base policy while preserving it; extra samples from scenarios where the base struggles; "wider range of scenarios" in robot and vehicle tasks. **No numbers verified** |
| P11 | "From Imitation to Refinement — Residual RL for Precise Assembly" (ResiP); L. Ankile, A. Simeonov, I. Shenfeld, M. Torne, P. Agrawal; arXiv 2024 | arXiv:2407.16677, https://arxiv.org/html/2407.16677 | partial | PPO residual (scale 0.1) on a frozen BC policy: e.g. one_leg 54→98 %, lamp 7→97 % (low randomisation); medium randomisation saturates at 70–77 % because some base trajectories cannot be fixed locally; residual is "a local correction mechanism"; ~75 M env steps, 1024 parallel envs, ~4,000 steps/s |
| P12 | "Saute RL: Almost Surely Safe RL Using State Augmentation"; A. Sootla et al. (7); ICML 2022 (PMLR 162) | arXiv:2202.06558, https://arxiv.org/html/2202.06558v3 | partial | Remaining safety budget z (normalised to 1) added to the state, z ← (z − l/d)/γ_l; reward replaced by a penalty once z < 0; SAC/PPO/TRPO "sautéed"; fewer violations than Lagrangian and CPO baselines on pendulum, double pendulum, Safety Gym |
| P13 | "Responsive Safety in RL by PID Lagrangian Methods"; A. Stooke, J. Achiam, P. Abbeel; ICML 2020 | arXiv:2007.03964, https://arxiv.org/abs/2007.03964 | abstract | Standard Lagrange multipliers oscillate/overshoot → violations during training; PI/D terms damp this; Safety Gym |
| P14 | "Recovery RL: Safe RL with Learned Recovery Zones"; B. Thananjeyan et al. (10); RA-L/ICRA 2021 | arXiv:2010.15920, https://arxiv.org/abs/2010.15920 | abstract | Offline data of violations learns unsafe zones; separate task and recovery policies; 2–20× better violation/success trade-off in sim |
| P15 | "Automatic LQR Tuning Based on Gaussian Process Global Optimization"; A. Marco, P. Hennig, J. Bohg, S. Schaal, S. Trimpe; ICRA 2016 | arXiv:1605.01950, https://arxiv.org/abs/1605.01950 | abstract | BO (Entropy Search) tunes 2-D and 4-D LQR parameterisations on a 7-DoF arm balancing a pole, from an initial controller |
| P16 | "Safe Controller Optimization for Quadrotors with Gaussian Processes"; F. Berkenkamp, A. Schoellig, A. Krause; ICRA 2016 | arXiv:1509.01066, https://arxiv.org/abs/1509.01066 | abstract | SafeOpt: only evaluates parameters predicted to stay above a safe performance threshold |
| P17 | "A Decade of Bayesian Optimization for Controller Tuning and Robot Learning: Tutorial, Review, and Future Prospects"; D. Stenger, P. Brunzema, J. Menn, A. von Rohr, A. Schoellig, S. Trimpe; arXiv 2026 (under review) | arXiv:2609.09403, https://arxiv.org/html/2609.09403 | partial (first third) | "BO should be preferred over deep reinforcement learning when limited system interactions are available" (if the controller structure is expressive enough); structure reduces the search to "typically fewer than ten" / "tens of" parameters; BO for expensive, noisy objectives; trade-off: bounded by the controller structure |
| P18 | "Learning Skill-based Industrial Robot Tasks with User Priors"; M. Mayr, C. Hvarfner, K. Chatzilygeroudis, L. Nardi, V. Krueger; CASE 2022 | arXiv:2208.01605, https://arxiv.org/abs/2208.01605 | abstract | Multi-objective BO of skill parameters with operator or sim-transferred priors; 3 sim + 2 real tasks |
| P19 | "Combining Planning, Reasoning and RL to solve Industrial Robot Tasks"; M. Mayr, F. Ahmad, K. Chatzilygeroudis, L. Nardi, V. Krueger; IROS 2022 workshop | arXiv:2212.03570, https://arxiv.org/abs/2212.03570 | abstract | Learns only the parameters of a planned skill sequence (multi-objective BO), real KUKA iiwa, two contact-rich tasks |
| P20 | "Simple random search provides a competitive approach to reinforcement learning" (ARS); H. Mania, A. Guy, B. Recht; arXiv 2018 | arXiv:1803.07055, https://arxiv.org/abs/1803.07055 | abstract | Random search over linear policies matches deep-RL sample efficiency on MuJoCo locomotion; high variance across seeds; criticises common evaluation |
| P21 | "The CMA Evolution Strategy: A Tutorial"; N. Hansen; arXiv 2016 (v2 2023) | arXiv:1604.00772, https://arxiv.org/abs/1604.00772 | abstract | Reference for CMA-ES: derivative-free, non-convex continuous optimisation |
| P22 | "A particle swarm optimization with a reduced-subspace trust-region safeguard for contact-rich controller tuning"; M. Kimiaei, R. Khalili-Amirabadi, M. Jalaeian-Farimani; arXiv 2026 | arXiv:2610.20032, https://arxiv.org/abs/2610.20032 | abstract | Derivative-free tuning of an interpretable insertion controller's motion/feedback/recovery parameters (synthetic planar sim): completion 97.8 % vs 91.2 % (development), 58.0 % vs 31.1 % (held-out stress) for the fixed staged controller |
| P23 | "Hybrid Offline-Online RL for Sensorless, High-Precision Force Regulation in Surgical Robotic Grasping"; E. Fazzari et al. (5); arXiv 2026 | arXiv:2602.23870, https://arxiv.org/abs/2602.23870 | abstract | Receding-horizon CMA-ES as an expert oracle → IQL offline → TD3 online; avoids exploring a stiff nonlinear system from scratch |
| P24 | "Survey of Iterative Learning Control: A Learning-Based Method for High-Performance Tracking Control"; D. Bristow, M. Tharayil, A. Alleyne; IEEE Control Systems 26(3):96–114, 2006 | DOI 10.1109/MCS.2006.1636313, https://experts.illinois.edu/en/publications/survey-of-iterative-learning-control-a-learning-based-method-for-/ | record only | Bibliographic record; content (repetitive-trial assumption) **not verified** here |
| P25 | "A Reduction of Imitation Learning and Structured Prediction to No-Regret Online Learning" (DAgger); S. Ross, G. Gordon, J. A. Bagnell; AISTATS 2011 | arXiv:1011.0686, https://arxiv.org/abs/1011.0686 | abstract | Iterative expert labelling of the learner's own state distribution |
| P26 | "HG-DAgger: Interactive Imitation Learning with Human Experts"; M. Kelly, C. Sidrane, K. Driggs-Campbell, M. Kochenderfer; arXiv 2018/2019 | arXiv:1810.02890, https://arxiv.org/abs/1810.02890 | abstract | DAgger variant for human experts; learned risk threshold; driving |
| P27 | "End-to-End Training of Deep Visuomotor Policies" (guided policy search); S. Levine, C. Finn, T. Darrell, P. Abbeel; JMLR (arXiv v5 2016) | arXiv:1504.00702, https://arxiv.org/abs/1504.00702 | abstract | Trajectory-centric RL teacher supervises a neural policy; real manipulation |
| P28 | "PLATO: Policy Learning using Adaptive Trajectory Optimization"; G. Kahn, T. Zhang, S. Levine, P. Abbeel; arXiv 2016/2017 | arXiv:1603.00622, https://arxiv.org/abs/1603.00622 | abstract | MPC teacher, supervised learner, never runs the unsafe partial policy; fewer crashes |
| P29 | "Predictive Sampling: Real-time Behaviour Synthesis with MuJoCo" (MJPC); T. Howell, N. Gileadi, S. Tunyasuvunakool, K. Zakka, T. Erez, Y. Tassa; arXiv 2022 | arXiv:2212.00541, https://arxiv.org/abs/2212.00541 | abstract | Open-source MuJoCo MPC with iLQG, gradient descent and derivative-free predictive sampling |
| P30 | "Offline RL with Implicit Q-Learning" (IQL); I. Kostrikov, A. Nair, S. Levine; arXiv 2021 | arXiv:2110.06169, https://arxiv.org/abs/2110.06169 | abstract | Improves over the best behaviour **in the dataset** without querying unseen actions |
| P31 | "Starting on the right foot with reinforcement learning"; Boston Dynamics blog (no date/author on page; image paths suggest 2024) | https://bostondynamics.com/blog/starting-on-the-right-foot-with-reinforcement-learning/ | full (vendor) | RL integrated **into** the MPC-based stack, keeping the model-based controller "for the parts it handles well"; sim benchmarks require gains on hard cases and **no regressions across hundreds of others**; reproducible field failures recreated in sim and added to training/evaluation sets; thousands of sim and robot hours before release; no quantitative RL metrics |
| P32 | FANUC news release, "AI functions with Preferred Networks", 2018-04-16 | https://www.fanuc.co.jp/en/profile/pr/newsrelease/2018/notice20180529.html | full (vendor) | ML sets parameters of a feed-forward servo model (AI Servo Tuning); deep learning orders bin picks; no RL mentioned |
| P33 | US 9,008,836 B2 "Method and system for robotic assembly parameter optimization"; ABB Inc.; G. Zhang, H. Zhang, J. He, J. Wang; granted 2015 (priority 2007) | https://patents.google.com/patent/US9008836 | full (patent record) | Force-control insertion parameters tuned by DOE (screening + factorial, ANOVA), verified by repeated runs (mean, mean + 3σ, success rate), repeated until cycle time / success rate meet targets |
| P34 | US 12,384,039 B2 "Learning to acquire and adapt contact-rich manipulation skills with motion primitives"; Intrinsic Innovation LLC (earlier X Development); W. Lian, S. Schaal, Z. Wu; granted 2025-08-12 | https://patents.google.com/patent/US12384039B2/en | abstract + claim 1 | Insertion skills as motion-primitive **parameters** optimised against a successful trajectory, stored in a library and adapted |
| P35 | "AutoMate: Specialist and Generalist Assembly Policies over Diverse Geometries"; B. Tang et al. (10, NVIDIA); arXiv 2024 | arXiv:2407.08028, https://arxiv.org/abs/2407.08028 | abstract | 80 specialist policies ≥ 80 % sim success; generalist on 20 assemblies; no curriculum detail in abstract |
| P36 | "Stow: Robotic Packing of Items into Fabric Pods"; N. Hudson et al. (Amazon, 37); arXiv 2025 | arXiv:2505.04572, https://arxiv.org/abs/2505.04572 | abstract | 500k+ production stows; abstract does not say whether control is learned — **establishes nothing about RL vs classical** |
| P37 | "A Careful Examination of Large Behavior Models for Multitask Dexterous Manipulation"; TRI LBM Team (+81); arXiv 2025 | arXiv:2507.05331; https://toyotaresearchinstitute.github.io/lbm1 | abstract + project page | Blind randomized comparisons; 50 real / 200 sim rollouts per task; Clopper-Pearson CIs; sequential hypothesis testing; "many effects were only measurable with larger-than-standard sample sizes"; at 50 rollouts CI width ~20–30 points |
| P38 | "Deep Reinforcement Learning that Matters"; P. Henderson, R. Islam, P. Bachman, J. Pineau, D. Precup, D. Meger; AAAI 2018 | arXiv:1709.06560, https://arxiv.org/abs/1709.06560 | abstract | Results vary with seeds/implementation; calls for significance testing and standard reporting |
| P39 | NeurIPS 2020 workshop "The pre-registration experiment: an alternative publication model for ML research"; L. Bertinetto, J. Henriques, S. Albanie, M. Paganini, G. Varol | https://neurips.cc/virtual/2020/workshop/16158 | workshop page | Negative results "are often omitted", so others "unknowingly and wastefully repeat" them; pre-registered papers judged on protocol before results (PMLR vol. 148, per search result only) |
| P40 | "Neural Bridge Sampling for Evaluating Safety-Critical Autonomous Systems"; A. Sinha, M. O'Kelly, R. Tedrake, J. Duchi; NeurIPS 2020 | arXiv:2008.10581, https://arxiv.org/abs/2008.10581 | abstract | Rare-event simulation to find failure modes and estimate their probability efficiently |
| P41 | "How to Train Your Robot with Deep RL; Lessons We've Learned"; J. Ibarz, J. Tan, C. Finn, M. Kalakrishnan, P. Pastor, S. Levine; IJRR 2021 | arXiv:2102.02915, https://arxiv.org/abs/2102.02915 | abstract | Review of real-robot deep-RL case studies; abstract says nothing on classical-vs-RL choice |

Re-used (new detail only where stated): RD01 Silver et al. RPL; RD02 Johannink et al. (Siemens co-authors) residual
RL; RD07 Policy Decorator; RD27 Luo et al. (Google X/DeepMind NIST insertion); CA09 reverse curriculum; W25 Ha et al.
(safety-constrained RL); W26 safety critic; W31 FANUC AI Servo Tuning page; U28 Agarwal et al. (statistical
precipice); U30 Snyder et al. (policy comparison with near-optimal stopping).

**Searched, no primary source found (UNVERIFIED):** Covariant (only press coverage of RFM-1; nothing on RL vs
classical control), Amazon (no learned-vs-engineered controller comparison found), an Intrinsic blog post on RL
insertion, ABB/Siemens BO-of-RL comparisons, a controlled BO-vs-deep-RL benchmark on one robot task (P17 notes the
lack of standard benchmarks), and any paper that reports a residual plateauing at its base controller and then being
abandoned.

## 3. Findings by theme

### 3.1 Failure-focused training (question 1)

- `FACT` P05: the strongest manipulation evidence for selecting starts by outcome is DemoStart's ZVF — train only on
  starts with **mixed** outcomes under the current policy; without it the same start states gave 0 % (sim plug
  insertion). Always-failing starts are skipped as too hard, always-succeeding as uninformative.
- `FACT` P03: training only on the worst ε = 10 % of trajectories from the start was unstable; a warm-up on all data
  (ε = 1) and a value baseline were needed; mean return dropped slightly while variance fell.
- `FACT` P08: success-gated start distributions beat both no curriculum and a naive "harder over time" curriculum,
  and exposed the full start range from the beginning. P06 (workshop) reports the same idea at sub-task level.
- `FACT` P01/P02/P04: prioritised/adversarial level selection is established for games and locomotion; no
  manipulation-residual result was found. P09 (PER) is the transition-level analogue. P10 is the only residual-RL
  paper found that oversamples the base policy's difficult scenarios; its effect size is **unverified**.
- `FACT` P31: Boston Dynamics adds reproducible field failures to training and evaluation sets, gated by "no
  regressions" on hundreds of other scenarios.
- `INFERENCE` for G3: (a) under deterministic B0 a failing start is "always fail"; it becomes a ZVF-useful start only
  if the stochastic residual sometimes passes it. Pilot 2's training data can show whether any B0-failing training
  start ever passed under exploration — a cheap check from `episodes.csv`. (b) Failures are concentrated at
  m ≥ 4° and in move 1, so oversampling m ∈ [4°, 6°] (or B0-fail-labelled starts from pre-screening, P-151) is the
  obvious lever; P03 and P31 argue for keeping a share of normal starts to avoid breaking B0's passes. (c) None of
  these methods creates authority the action space lacks (P11: residuals are local corrections).

### 3.2 Reward and credit for the rare failure (question 2)

- `FACT` P12: Saute RL puts the remaining constraint budget in the state and penalises after it is exhausted; it gave
  fewer violations than Lagrangian methods and CPO, including with SAC.
- `FACT` P13: plain Lagrangian multipliers oscillate and cause violations during training; PID damping helps.
  P14: separate recovery policy from offline violation data.
- `INFERENCE`: pilot 2 already contains the Saute-like parts — trial core rotation ÷ 2° and per-move pass flags in
  the critic (PILOT2_CHANGES item 3) and an early −5 terminal on the first failing move (item 2). The remaining gap is
  a **dense per-step cost on core rotation rate** (the quantity that fails), which would give a gradient before the
  2° threshold; the literature supports this form (CA/R2: Factory/IndustReal per-phase terms) but gives no evidence
  that it fixes a failure the policy cannot physically prevent. Because 8/9 failures happen in move 1, multi-move
  credit methods (RUDDER, n-step, γ) are not the bottleneck.

### 3.3 Alternatives to RL for improving a good classical controller (question 3)

- `FACT` P15–P19, P22: BO and other derivative-free methods routinely tune a small number of controller/skill
  parameters (2–tens) in simulation and on real arms; P17's review says BO "should be preferred over deep RL when
  limited system interactions are available", at the cost of being bounded by the controller structure.
  P22 (synthetic) shows a tuned structured insertion controller beating the fixed one on held-out stress conditions.
- `FACT` P20: random search over simple (linear) policies is competitive with deep RL on MuJoCo benchmarks.
- `FACT` P23: CMA-ES as an **oracle/teacher** whose data then initialise RL (IQL → TD3); P27/P28: trajectory
  optimisation or MPC teachers distilled into a policy; P25/P26: DAgger-style relabelling on the learner's states.
- `FACT` P30: offline RL improves over the best behaviour *in the data*; it cannot invent actions the dataset lacks.
- `INFERENCE` for G3: (a) B0 data are zero-residual (prefill σ = 0.05), so offline RL has almost no action coverage —
  low value. (b) ILC (P24) assumes repeated trials; G3 starts differ, so it reduces to per-seed optimisation (the
  oracle below). (c) MPC teachers (P29) need many model rollouts per decision; at ~0.7 decisions/s per environment
  this is not affordable. (d) A **per-seed black-box search** is affordable because the simulator is deterministic
  per seed and the failure is in move 1 (~72 decisions ≈ 2 min per evaluation per environment).

### 3.4 Industry practice (question 4)

| Organisation | What the primary source shows | Source |
|---|---|---|
| Boston Dynamics | Keeps the MPC-based controller, adds RL where it helps; failure-to-sim loop; no-regression gate | P31 |
| FANUC / Preferred Networks | ML tunes servo feed-forward parameters; deep learning for pick ordering; no RL | P32, W31 |
| ABB | Insertion force-control parameters tuned by DOE until success rate / cycle time meet targets | P33 |
| Intrinsic (ex-X) | Motion-primitive parameters optimised and stored in a skill library | P34 |
| Google X / DeepMind | RL on an impedance controller with demos, small action space grown with reliability (RD27); DemoStart's outcome-filtered starts (P05) | RD27, P05 |
| NVIDIA (Factory/IndustReal/AutoMate) | Success-gated start curriculum; per-part specialists | P08, P35 |
| Siemens (with Berkeley) | Residual RL on a hand-designed controller | RD02 |
| TRI | Statistical evaluation practice (CIs, sequential tests, blind A/B) | P37 |
| Covariant, Amazon | Nothing verifiable on RL vs classical control | P36; search only |

`INFERENCE`: in shipped industrial systems the learned part is most often a **parameter set of a structured
controller**, tuned against a success-rate target; full learned policies appear in research labs and in BD's
locomotion, where the model-based controller was kept. No source describes RL replacing a tuned contact controller
in production after it failed to beat it.

### 3.5 When to stop RL and how to report it (question 5)

- `FACT` P-155 (repository) is already a pre-registered stop rule; it gives **Stop** for pilot 2.
- `FACT` P37/U30: credible policy comparisons need many trials and sequential tests; at 33 pairs, CIs are ~±15 points
  and only ≥ 6 one-directional discordant pairs reach p < 0.05.
- `FACT` P38/U28/P20: single-seed results are unreliable; report variability. P39: negative results should be
  published with the pre-registered protocol so others do not repeat them.
- `INFERENCE` — stop criteria consistent with these sources: (1) a pre-registered rule says stop (met);
  (2) no B0 failure fixed after the planned budget, i.e. the improvement mechanism shows no signal (met twice);
  (3) an existence test shows the action space cannot fix the failures (not yet run); (4) the cost of the next step
  (2e5 steps ≈ 21–25 h per seed, P-150) exceeds what the evidence justifies. Report as: B0 is G3's controller;
  RL pilots 1 and 2 with their paired tables, the P-155 rule, and the authority test's result, labelled negative.

## 4. Options for Rubiknetic, ranked (`PROPOSAL`; none decided)

Effort: S = hours, M = about a day, L = several days. Evidence = support for this kind of step in the sources above.

| Rank | Option | What it decides / does | Effort | Evidence | Decision it touches |
|---|---|---|---|---|---|
| 1 | **Apply P-155 Stop formally** and pause SAC training | Records that pilot 2 met neither Go nor One-more-try | S | rule pre-registered (repository) | P-155, P-151 (budget not chosen) |
| 2 | **Residual-authority existence test** (oracle, diagnostic only): on 3–4 B0-failing **training-block** seeds (from pre-fill/pre-screen labels, not the pilot or future scored seeds), CMA-ES / random search (P20, P21) over a low-dimensional open-loop residual inside D2 bounds (e.g. a constant 6-D offset per phase P3–P6, 6–24 parameters), privileged objective = move-1 core rotation (max over the move) with G2's checks as constraints; ~20 generations × 8 parallel ≈ 1 h per seed | Whether *any* arm-B residual within bounds prevents the failure. Negative ⇒ Stop is mechanistic; positive ⇒ RL headroom exists and gives teacher data | S–M | method standard (P20–P23); use as authority test is my proposal; P11 supports the concern | none locked (diagnostic); uses training seeds only |
| 3 | If 2 is positive: **parametric (non-neural) residual baseline B4** — tune the same few phase-wise offsets **once for all starts** (or as a linear function of measured misalignment) by CMA-ES/BO on a training block, then evaluate paired on the pilot seeds | A cheap, interpretable controller improvement; also the baseline SAC must beat | M | medium (P15–P19, P22; industry P32–P34) | P-146 D5 (new baseline arm); inside D2 bounds; B0 itself unchanged |
| 4 | If 2 is positive and 3 leaves failures: **failure-focused SAC**: training starts mixed ~50 % from m ∈ [4°, 6°] / B0-fail-labelled starts, ZVF-style filter (P05), warm-up on the normal distribution first (P03), dense core-rotation-rate cost; evaluation distribution unchanged | Concentrates the 27 % rare case | M | medium (P05 strong in its study; P03, P08; P06/P10 weak) | P-151 (screened training sequence), P-148 (training distribution only), env spec §5 reward |
| 5 | If 2 is positive: **teacher distillation**: oracle residuals from 2 as demonstrations — BC term towards them in SAC, or DAgger-style relabelling (P23, P25, P27) | Turns per-seed fixes into a state-feedback policy | L | medium (other domains) | P-146 D4 (algorithm) |
| 6 | If 2 is negative: **change the authority** — residual on arm A's holding setpoints/grip, or impedance gains (matrix option E) | The failing quantity is produced by the holding arm | L | indirect (W15–W18; P-155 names it) | P-146 D2 (action space; gripper not learned), new design review |
| 7 | **Accept B0 as G3's controller; report RL as negative** with the P-155 rule, both pilots' paired tables and the result of 2 | Ends G3 RL work honestly | S | practice (P31–P34; P37–P39) | P-155 Stop branch; VALIDATION_PLAN G3 gate wording; DECISION_LOG |
| 8 | Constrained RL (Saute/PID-Lagrangian) on core rotation | Mostly already approximated in pilot 2 | M | medium in benchmarks, none in residual manipulation | env spec §5 |
| — | Not recommended now: MPC teacher (P29, compute), ILC (P24, non-repeating starts), offline RL on B0 data (P30, no action coverage), adversarial/PAIRED curricula (P02/P04, compute and no manipulation evidence) | | | | |

**Suggested sequence (`PROPOSAL`):** 1 → 2 (half a day) → if negative: user chooses 7 or 6; if positive: 3 first,
then 4/5 only if 3 leaves failures, each with its own go/stop rule fixed before launch (as P-155). A cheap
pre-check for 2 (`FACT`-level, from existing files): count B0-fail-labelled training starts that ever passed under
pilot 2's stochastic policy in `episodes.csv`; any such start is direct evidence that the residual can fix some
failures.

## 5. Limits of this review

- Most sources were read at abstract level through a summarising fetch; numbers from P05, P08, P11, P12 and P37 come
  from partial full-text reads and should be re-checked before being quoted in a write-up.
- P10's method and results are unverified beyond a summary of its abstract; P06 is a workshop paper; P22 and P23 are
  2026 preprints; P31 has no date or author on the page.
- No source studies a residual on one arm of a bimanual cube turn, a free-core magnet cube, or a failure produced by
  the *other* arm; all transfer to G3 is `INFERENCE`.
- The authority test (option 2) is a proposal; its outcome is unknown, and an open-loop per-seed fix is an upper
  bound on what a state-feedback residual could do, not a deployable controller.
