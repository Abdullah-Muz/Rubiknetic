# G3: can any bounded residual prevent B0's core rotation? Reachability tests and non-RL optimisers (research, 2026-11-30)

Scope: literature and industry practice for (1) oracle / upper-bound tests of what a policy class can achieve,
(2) sensitivity analysis of controllable variables, (3) sample-efficient tuning of controller parameters, (4) distilling a
planner into a policy, (5) experiment design for such diagnostics. It ends with a `PROPOSAL` for a reachability test on
Rubiknetic. Nothing here is decided, run or validated. Inputs read: `G3_PILOT_DECISION_MATRIX_2026-11-29.md`,
`experiments/G3_env/train/pilot2/analysis_final/summary.md`, `experiments/G3_env/diagnostics/X1_X4_REPORT.md`, and
(for facts about the code) `experiments/G3_env/env/g3_env.py`, `experiments/G3_env/residual/residual_arm.py`, `docs/DECISION_LOG.md`.

Labels: `FACT` = stated in a source I accessed (or counted/read in the repo), `INFERENCE` = my reading,
`ASSUMPTION` = a number I could not measure, `PROPOSAL` = needs the user's approval. Access date for every source:
**2026-11-30**. "Full text" = I extracted and searched the PDF text; "abstract" = only the abstract/landing page was read;
"bibliographic" = only the citation record and search-engine summaries were seen (content claims are then marked).

## 1. Executive summary

- `FACT` (repo): B0 fails 9/33 pilot seeds, all on core rotation > 2 deg; 8 of the 9 fail at **move 1** and one only on
  the 3-move total (50010, 2.09 deg). Pilot 2 (SAC, release-safe window) passed 22/33, fixed 0 B0 failures, broke 2.
  The zero-residual environment is bit-identical to plain G2, and dev-seed episodes rerun with the D25 callback
  reproduce the same record hash (DECISION_LOG P-150, P-152, P-153), i.e. the simulator is **deterministic per seed**.
- `INFERENCE` (key point): for a deterministic system and a fixed start, every closed-loop policy produces one specific
  action sequence. So the best **open-loop** residual sequence for a seed is an **upper bound on what any policy in the
  same action space can achieve on that seed** (cf. PEGASUS [O08], which turns policy evaluation into a deterministic
  problem by fixing the randomness). A per-seed search over open-loop residuals is therefore the right "oracle" test of
  reachability; a closed-loop privileged teacher [O09–O13] is a weaker and more expensive version of the same test here.
- `INFERENCE`: a positive oracle result (a bounded residual that fixes a B0-fail seed robustly) means the problem is
  learnable in principle and the gap is learning/observability; a negative result from a well-run optimiser is strong,
  but never conclusive, evidence of an action-space limit. It needs a widened-bound and a full-dimensional check to
  separate "bounds too small" from "setpoint residuals cannot influence core rotation".
- `FACT`: derivative-free optimisers are the standard tools when gradients through contact are unreliable [O06]:
  CMA-ES [O01] (default population 4 + floor(3 ln n)), CEM/iCEM [O02], MPPI [O03], predictive sampling [O04]. In
  controller tuning, GP Bayesian optimisation reaches good parameters in roughly **10–80 evaluations for 2–8
  parameters** on hardware [O20–O26] and **100 + 200 evaluations for 12 parameters** in a digital twin (Siemens/ZHAW
  [O30]); higher dimensions need structure (domain kernels [O25, O26], local/trust-region BO [O31], SAASBO [O30]).
- `INFERENCE`: global variance-based sensitivity (Sobol) costs N(2D+2) runs with N in the hundreds to thousands
  [O40] — infeasible at ~2 worker-minutes per move. A one-at-a-time (OAT) screen at the bounds is affordable but misses
  interactions [O39]; use it only as a screen before the optimiser.
- `PROPOSAL` (§5): a pre-registered, UNSCORED **per-seed oracle**: (0) forward G2's numeric per-move values and stop the
  episode after move 1; (1) OAT screen of 24 phase-wise residual offsets on the 8 move-1 B0-fail seeds (~1.8 h);
  (2) CMA-ES per seed over the same 24 offsets, ≤ 195 evaluations per seed (~6.5 h); (3) robustness re-checks (~0.5 h);
  (4) only if (2) finds nothing: iCEM over the full 20 Hz sequence and a 2x-bound diagnostic on 3 seeds (~6 h).
  Decision rule: ≥ 4/8 robust fixes = reachable (learning problem); 1–3 = partial; 0/8 plus a negative step 4 = not
  reachable within P-146 D2 bounds. Total ≈ 9 h of 8-worker compute, +6 h if step 4 runs.
- `INFERENCE`: if fixes exist and share structure across seeds, the cheapest improvement may be **non-RL**: a fixed
  residual schedule or B0 parameter change tuned by BO/CMA-ES on optimisation seeds and evaluated on a held-out block
  [O20–O30, O41]. Distillation (BC/DAgger/GPS, [O14–O19]) needs a state-feedback expert and is the most expensive path.

## 2. Sources

| ID | Title | Authors | Year / venue | URL / DOI | Access | What it establishes (for us) |
|---|---|---|---|---|---|---|
| O01 | The CMA Evolution Strategy: A Tutorial | N. Hansen | 2016 (rev. 2023), arXiv | https://arxiv.org/abs/1604.00772 | full text | Default λ = 4 + floor(3 ln n) (reference code line `lambda = 4+floor(3*log(N))`); small λ converges faster, large λ helps avoid local optima; restarts with larger λ recommended |
| O02 | Sample-efficient Cross-Entropy Method for Real-time Planning (iCEM) | Pinneri, Sawant, Blaes, Achterhold, Stückler, Rolínek, Martius | CoRL 2020, PMLR 155:1049–1065 | https://proceedings.mlr.press/v155/pinneri21a.html ; arXiv 2008.06389 | abstract | Temporally correlated (coloured) noise + memory: 2.7–22x fewer samples than CEM, 1.2–10x better in high-dim control |
| O03 | Information theoretic MPC for model-based reinforcement learning (MPPI) | Williams, Wagener, Goldfain, Drews, Rehg, Boots, Theodorou | ICRA 2017, pp. 1714–1721 | doi:10.1109/ICRA.2017.7989202 | bibliographic | Sampling-based MPC for general nonlinear dynamics and costs (cart-pole, quadrotor, aggressive driving) |
| O04 | Predictive Sampling: Real-time Behaviour Synthesis with MuJoCo (MJPC) | Howell, Gileadi, Tunyasuvunakool, Zakka, Erez, Tassa | 2022, arXiv | https://arxiv.org/abs/2212.00541 | abstract | MuJoCo MPC: iLQG, gradient descent and derivative-free Predictive Sampling; the "elementary" sampler was competitive |
| O05 | Synthesis and stabilization of complex behaviors through online trajectory optimization | Tassa, Erez, Todorov | IROS 2012, pp. 4906–4913 | doi:10.1109/IROS.2012.6386025 | bibliographic | Online trajectory optimisation (MPC) in MuJoCo; content not re-read (UNVERIFIED beyond the record) |
| O06 | Do Differentiable Simulators Give Better Policy Gradients? | Suh, Simchowitz, Zhang, Tedrake | ICML 2022 | https://arxiv.org/abs/2202.00817 | abstract | Stiffness and discontinuities (contact) can compromise first-order gradient estimators; zeroth-order estimates are more robust there |
| O07 | MuJoCo documentation: Simulation | DeepMind | stable docs | https://mujoco.readthedocs.io/en/stable/programming/simulation.html | full page (first 100k chars) | "MuJoCo simulations are deterministic"; state save/restore via mj_getState / mj_setState / mj_copyState; identical integration state gives identical output; warmstart matters for exact reproduction |
| O08 | PEGASUS: A Policy Search Method for Large MDPs and POMDPs | Ng, Jordan | UAI 2000, pp. 406–415 | https://arxiv.org/abs/1301.3878 | abstract | Any (PO)MDP can be transformed into one with deterministic transitions; policy values are then estimated in the deterministic version |
| O09 | Learning Quadrupedal Locomotion over Challenging Terrain | Lee, Hwangbo, Wellhausen, Koltun, Hutter | Science Robotics 5(47) eabc5986, 2020 | https://arxiv.org/abs/2010.11251 | full text | Teacher with privileged terrain/contact state trained by RL, student trained by DAgger; direct RL of the student "was not successful"; teacher learns quickly because of privileged information |
| O10 | Learning by Cheating | Chen, Zhou, Koltun, Krähenbühl | CoRL 2019 | https://arxiv.org/abs/1912.12294 | abstract | Two-stage: privileged agent with ground-truth state, then vision student imitates it |
| O11 | A System for General In-Hand Object Re-Orientation | Chen, Xu, Agrawal | CoRL 2021 (oral) | https://arxiv.org/abs/2111.03043 | abstract | Policies trained in sim then distilled to observations available in the real world |
| O12 | Asymmetric Actor Critic for Image-Based Robot Learning | Pinto, Andrychowicz, Welinder, Zaremba, Abbeel | 2017, arXiv | https://arxiv.org/abs/1710.06542 | abstract | Critic on full simulator state, actor on images; improves performance |
| O13 | Deep Drone Acrobatics | Kaufmann, Loquercio, Ranftl, Müller, Koltun, Scaramuzza | RSS 2020 | https://arxiv.org/abs/2006.05768 | abstract | Policy trained from demonstrations of an optimal controller with privileged information |
| O14 | Guided Policy Search | Levine, Koltun | ICML 2013, PMLR 28(3):1–9 | https://proceedings.mlr.press/v28/levine13.html | bibliographic | DDP trajectory optimisation produces guiding samples for policy search, to avoid poor local optima |
| O15 | Learning Deep Control Policies for Autonomous Aerial Vehicles with MPC-Guided Policy Search | Zhang, Kahn, Levine, Abbeel | ICRA 2016, pp. 528–535 | https://arxiv.org/abs/1509.06791 | abstract | MPC with full state generates training data; the network uses onboard sensors only, at a fraction of MPC cost |
| O16 | Combining the benefits of function approximation and trajectory optimization | Mordatch, Todorov | RSS 2014 | https://roboticsproceedings.org/rss10/p52.html | bibliographic + abstract summary | Trajectory optimiser (contact-invariant) supplies trajectories and feedback gains to train a network, coupled by ADMM; "not easy" to make a trajectory optimiser help a network |
| O17 | A Reduction of Imitation Learning and Structured Prediction to No-Regret Online Learning (DAgger) | Ross, Gordon, Bagnell | AISTATS 2011 | https://arxiv.org/abs/1011.0686 | abstract | Iterative imitation on the learner's own state distribution with performance guarantees |
| O18 | MPC-Net: A First Principles Guided Policy Search | Carius, Farshidian, Hutter | RA-L 2020 (ETH) | https://arxiv.org/abs/1909.05197 | abstract | Imitation of MPC via the control Hamiltonian; quadruped gaits from < 10 min of MPC data |
| O19 | Thinking Fast and Slow with Deep Learning and Tree Search (ExIt) | Anthony, Tian, Barber | NeurIPS 2017 | https://arxiv.org/abs/1705.08439 | abstract | Planner generates improved plans, network generalises them, network then guides the planner |
| O20 | Bayesian optimization for learning gaits under uncertainty | Calandra, Seyfarth, Peters, Deisenroth | Ann. Math. Artif. Intell. 76 (2016) 5–23 | doi:10.1007/s10472-015-9463-9 | full text | Bipedal walker: 4 parameters, good gait in < 30 experiments (GP-UCB); 8 parameters, optimum after ~80 evaluations; > 1800 experiments for the comparison |
| O21 | Automatic LQR Tuning Based on Gaussian Process Global Optimization | Marco, Hennig, Bohg, Schaal, Trimpe | ICRA 2016 | https://arxiv.org/abs/1605.01950 | full text | 2-D and 4-D LQR weight tuning on a 7-DoF arm balancing a pole; 20 iterations (46 in one case from a destabilising start) |
| O22 | Bayesian Optimization with Safety Constraints: Safe and Automatic Parameter Tuning in Robotics | Berkenkamp, Krause, Schoellig | 2016, arXiv (ETH) | https://arxiv.org/abs/1602.04450 | full text | SafeOpt with multiple safety constraints separate from the objective, plus context variables; quadrotor, 30 experiments |
| O23 | Safe Exploration for Optimization with Gaussian Processes (SafeOpt) | Sui, Gotovos, Burdick, Krause | ICML 2015, PMLR 37:997–1005 | https://proceedings.mlr.press/v37/sui15.html | bibliographic | Only evaluates parameters predicted safe with high probability |
| O24 | Data-efficient Auto-tuning with Bayesian Optimization: An Industrial Control Study | Neumann-Brosig, Marco, Schwarzmann, Trimpe | IEEE TCST (2020) | doi:10.1109/TCST.2018.2886159 ; arXiv 1812.06325 | full text | Bosch throttle-valve control (Schwarzmann at Bosch per bio); BO budget 10 experiments per run; beats manual calibration |
| O25 | Bayesian Optimization Using Domain Knowledge on the ATRIAS Biped | Rai, Antonova, Song, Martin, Geyer, Atkeson | ICRA 2018 | https://arxiv.org/abs/1709.06047 | full text | 5-D and 9-D controllers on hardware in < 10 trials with a domain-knowledge kernel; SE kernel needed ~20 trials or failed |
| O26 | Deep Kernels for Optimizing Locomotion Controllers | Antonova, Rai, Atkeson | CoRL 2017, PMLR 78:47–56 | https://arxiv.org/abs/1707.09062 | full text | 5-D ATRIAS: learned kernel finds walking in ~8 trials; SE kernel not reliable within 20 |
| O27 | Data-efficient Domain Randomization with Bayesian Optimization (BayRn) | Muratore, Eilers, Gienger, Peters | RA-L 2021 | https://arxiv.org/abs/2003.02471 | abstract | BO over simulator-parameter distributions with sparse real data; sim-to-sim and sim-to-real |
| O28 | Contextual Tuning of Model Predictive Control for Autonomous Racing | Fröhlich, Küttel, Arcari, Hewing, Zeilinger, Carron | IROS 2022 (ETH) | https://arxiv.org/abs/2110.02710 | abstract | Contextual BO transfers MPC tuning across conditions; > 3000 laps on 1:28 RC cars |
| O29 | Contextual Gaussian Process Bandit Optimization | Krause, Ong | NIPS 2011, pp. 2447–2455 | https://proceedings.neurips.cc/paper_files/paper/2011/file/f3f1b7fc5a8779a9e618e1f23a7b7860-Paper.pdf | bibliographic | CGP-UCB: GP over joint context–action space |
| O30 | Bayesian Optimization for Automatic Tuning of Torque-Level Nonlinear MPC | Fadini, Ingole, Son, Rupenyan (ZHAW; Siemens Digital Industries Software) | 2025, arXiv | https://arxiv.org/abs/2512.03772 | full text | 12-D MPC weights + gains tuned in a digital twin: 100 Latin-hypercube samples + 200 SAASBO iterations; +41.9 % in sim, +25.8 % on a UR10e |
| O31 | Scalable Global Optimization via Local Bayesian Optimization (TuRBO) | Eriksson, Pearce, Gardner, Turner, Poloczek | NeurIPS 2019 | https://arxiv.org/abs/1910.01739 | abstract | Global-model BO struggles in high dimensions; trust-region local GPs do better |
| O32 | Google Vizier: A Service for Black-Box Optimization | Golovin, Solnik, Moitra, Kochanski, Karro, Sculley | KDD 2017, pp. 1487–1495 | doi:10.1145/3097983.3098043 | bibliographic | Industry: Google's internal default black-box tuning service (transfer learning, early stopping) |
| O33 | A survey on policy search algorithms for learning robot controllers in a handful of trials | Chatzilygeroudis, Vassiliades, Stulp, Calinon, Mouret | IEEE T-RO 2020 | https://arxiv.org/abs/1807.02303 | abstract | "Micro-data" policy search combines prior structure (policy parameterisation, simulators) with surrogate models (BO) |
| O34 | Robot Skill Learning: From Reinforcement Learning to Evolution Strategies | Stulp, Sigaud | Paladyn 4(1):49–61, 2013 | doi:10.2478/pjbr-2013-0003 | bibliographic | Black-box ES on low-dim movement-primitive parameters converges with RL policy improvement |
| O35 | Simple random search provides a competitive approach to reinforcement learning (ARS) | Mania, Guy, Recht | 2018, arXiv | https://arxiv.org/abs/1803.07055 | abstract | Random search on linear policies matches RL sample efficiency on MuJoCo locomotion; high variance across seeds |
| O36 | Combined Optimization and Reinforcement Learning for Manipulation Skills (CORL) | Englert, Toussaint | RSS 2016 | doi:10.15607/RSS.2016.XII.033 | bibliographic | BO with a black-box success constraint for a contact skill (PR2 door opening) |
| O37 | Factorial Sampling Plans for Preliminary Computational Experiments | M. D. Morris | Technometrics 33(2):161–174, 1991 | doi:10.2307/1269043 | bibliographic | Elementary-effects screening (cost grows linearly in the number of inputs per trajectory; exact formula not re-read) |
| O38 | Global Sensitivity Analysis: The Primer | Saltelli et al. | Wiley 2008 | doi:10.1002/9780470725184 | bibliographic | Reference text for variance-based (Sobol) sensitivity analysis |
| O39 | How to avoid a perfunctory sensitivity analysis | Saltelli, Annoni | Environ. Model. Softw. 25(12):1508–1517, 2010 | doi:10.1016/j.envsoft.2010.04.012 | bibliographic + abstract summary | OAT is inefficient and misses interactions |
| O40 | SALib: An open-source Python library for Sensitivity Analysis (+ docs) | Herman, Usher | JOSS 2(9):97, 2017 | doi:10.21105/joss.00097 ; https://salib.readthedocs.io/en/latest/user_guide/basics.html ; https://github.com/SALib/SALib | abstract + docs | MIT licence; Sobol, Morris, radial OAT, DGSM, FAST etc.; Saltelli sampler needs N(2D+2) runs (example N = 1024) |
| O41 | On Over-fitting in Model Selection and Subsequent Selection Bias in Performance Evaluation | Cawley, Talbot | JMLR 11:2079–2107, 2010 | https://jmlr.org/papers/v11/cawley10a.html | abstract | Selection on a noisy criterion over-fits; degradation can rival algorithm differences; evaluate on data not used for selection |
| O42 | Deep RL at the Edge of the Statistical Precipice | Agarwal, Schwarzer, Castro, Courville, Bellemare | NeurIPS 2021 | https://arxiv.org/abs/2108.13264 | abstract | Few-run evaluation must report uncertainty (interval estimates, robust aggregates) |
| O43 | Deep Reinforcement Learning that Matters | Henderson, Islam, Bachman, Pineau, Precup, Meger | AAAI 2018 | https://arxiv.org/abs/1709.06560 | abstract | Results vary with non-determinism and method variance; need significance testing and standard reporting |
| O44 | How Many Random Seeds? Statistical Power Analysis in Deep RL Experiments | Colas, Sigaud, Oudeyer | 2018, arXiv | https://arxiv.org/abs/1806.08295 | abstract | Choosing the number of seeds from desired type-I/II error |
| O45 | The Surprising Creativity of Digital Evolution | Lehman, Clune, Misevic, Adami, Altenberg, et al. | 2018, arXiv | https://arxiv.org/abs/1803.03453 | abstract | Optimisers often exploit unrecognised bugs in simulators/objectives |

Not found / not used: I found no source that applies an open-loop oracle to bound a **residual** policy class in
contact-rich manipulation, and no published Siemens use of BO beyond O30 (co-authored with ZHAW). Prior internal
reports R1–R3 (2026-11-29) cover residual RL, reward and gating; they are not repeated here.

## 3. Findings by theme

### 3.1 Oracle / upper-bound tests

- `FACT` [O07]: MuJoCo is deterministic; the full state can be saved and restored (mj_getState/mj_setState), and two
  mjData with the same integration state give identical outputs. `FACT` (repo, DECISION_LOG P-150, P-152, P-153):
  zero-residual G3 episodes are bit-identical to plain G2 and zero-residual dev-seed reruns under the D25 callback reproduce the same record hash.
- `INFERENCE`: given a fixed start (seed), the episode is a deterministic function of the 20 Hz residual sequence. Any
  policy, however trained and whatever it observes, yields one such sequence, so **max over open-loop sequences ≥ max over
  policies** on that seed. This is the PEGASUS view [O08] applied per seed. The bound is tight only if the search over
  sequences succeeds; failure to find a fix is evidence, not proof.
- `FACT`: the standard optimisers for this kind of search with a simulator as model are sampling-based: MPPI [O03],
  CEM/iCEM [O02] (temporally correlated noise reduces samples 2.7–22x), predictive sampling in MuJoCo MPC [O04], and
  CMA-ES [O01] over a low-dimensional parameterisation [O34, O35]. Derivative-based iLQG exists [O04, O05], but
  first-order gradients through stiff contact are unreliable [O06].
- `FACT` (repo, DECISION_LOG): G3 uses a NumPy magnet force callback (D25) inside a child process; `INFERENCE`: this
  rules out autodiff (MJX-style) gradients without a rewrite, and finite-difference iLQG would cost ≥ 2 x 6 extra
  rollouts per decision. Derivative-free search is the practical choice.
- `FACT` [O09, O10, O13]: privileged-teacher studies train an RL or optimal-control teacher with simulator state, then
  distil it; in [O09] direct RL of the student failed while the privileged teacher learned quickly. `INFERENCE`: a
  teacher's success shows feasibility for the teacher's action space; for Rubiknetic the actor's action space is fixed
  and the sim is deterministic, so a per-seed open-loop oracle answers the same question more cheaply than training a
  privileged closed-loop teacher (which would itself need RL at ~0.8 transitions/s).
- Budgets `FACT`: CMA-ES default λ = 4 + floor(3 ln n): 9 for n = 6, 13 for n = 24, 21 for n = 390 (U/U' window,
  65 decisions x 6), 22 for n = 510 (U2) [O01, computed]. iCEM's reported gains are for model-predictive planning
  with many inner iterations; I did not verify per-problem sample counts, so the iCEM budget below is an `ASSUMPTION`.

### 3.2 Sensitivity and counterfactual analysis

- `FACT` [O40]: Sobol indices via Saltelli sampling need N(2D+2) runs (N(D+2) without second-order), with N in the
  hundreds–thousands (docs example N = 1024). For D = 24 and N = 256 that is ~12,800 move-evaluations: infeasible.
- `FACT` [O37, O39]: Morris elementary-effects screening costs about (D + 1) runs per trajectory (a few to tens of
  trajectories); OAT is cheapest but misses interactions and covers little of the space. `INFERENCE`: for us, OAT at
  ±full bound per (dimension, phase) is a **screen**, i.e. "does anything move core rotation at all, and which sign",
  not an attribution. Morris with r = 4 trajectories (4 x 25 = 100 runs/seed) is the upgrade if OAT is ambiguous.
- `INFERENCE`: counterfactual branching is natural in a deterministic simulator: restore the state at a decision and
  replay with a changed residual for one phase [O07]. In G3 this needs a state-restore hook in the child process; until
  then, full replays from the seed give the same answer at ~1.5–2x the cost (start sequence re-simulated).
- `FACT` (repo, X1 §2.4): B0's U/U' core-rotation failures show their reward drop at P5 j = 40–41 (first 0.1 s of the
  roll); B0's U2 failures show no resolvable drop. `INFERENCE`: phase-resolved parameterisations should resolve P5
  onset separately from the rest of the roll.
- `FACT` (repo, X1 §0, §4): G2's numeric per-move core rotation is computed in the child but not forwarded by
  `g3_env.step`. A continuous objective is required for both sensitivity and optimisation (pass/fail gives no gradient).

### 3.3 Sample-efficient tuning of controller parameters (BO, safe BO, contextual BO, ES)

- `FACT` sample counts: 4-D gait < 30, 8-D ~80 evaluations [O20]; 2-D/4-D LQR 20 (46) iterations [O21];
  quadrotor safe BO 30 experiments [O22]; Bosch throttle valve 10 experiments per run [O24]; 5-D/9-D ATRIAS < 10 trials
  only with domain-knowledge kernels, standard SE kernels ~20 or fail [O25, O26]; 12-D MPC in a Siemens/ZHAW digital
  twin 100 LHS + 200 SAASBO iterations [O30]; contextual MPC tuning over > 3000 laps [O28].
- `FACT` [O31]: global GP-BO is weak in high dimension; local trust-region BO (TuRBO) or sparse-axis priors (SAASBO
  [O30]) are the remedies. `INFERENCE`: up to ~10 parameters, standard GP-BO with 50–150 evaluations is the evidence-
  backed regime; at 24 parameters prefer CMA-ES or TuRBO/SAASBO with ≥ 200–300 evaluations.
- `FACT` [O22, O23, O36]: safe BO / constrained BO keep evaluations within constraints (several safety functions
  separate from the objective; a black-box success constraint for a contact skill). `INFERENCE`: safety is not an issue
  in simulation, but **constraint handling** is: a candidate that reduces core rotation by breaking slip, roll-back or
  turn error must be rejected; constrained BO or a lexicographic penalty does this.
- `FACT` [O28, O29]: contextual BO shares information across contexts. `INFERENCE`: natural contexts here are move type
  (U/U'/U2) and the misalignment bound m; the evidence from pilot 2 (B0 fails across m bins) does not say which matters.
- `FACT` [O32]: Google runs a central black-box tuning service; [O24, O30] show BO in Bosch and Siemens-co-authored
  control work. Industry practice therefore supports BO/ES tuning of a classical controller as a normal step.
- `INFERENCE` (cost): one G3 "evaluation" of a shared controller is a pass rate or mean margin over a seed set, not one
  episode; a 16-seed move-1 batch costs ~32 worker-minutes (`ASSUMPTION` 2 min per move-1 evaluation, §5.2).

### 3.4 Distilling a planner or optimiser into a policy

- `FACT`: GPS uses trajectory optimisation to guide policy search [O14]; MPC-GPS trains a policy on MPC data generated
  with full state [O15]; MPC-Net imitates MPC via the Hamiltonian [O18]; Mordatch & Todorov couple trajectory
  optimisation and a network by ADMM and note it is "not easy" [O16]; DAgger queries the expert on the learner's own
  states [O17]; ExIt alternates planner improvement and network generalisation [O19]; [O09, O13] use DAgger or
  imitation from privileged experts.
- `INFERENCE`: DAgger/GPS need an expert that can be queried at **arbitrary states** the student visits. A per-seed
  open-loop oracle is not such an expert. An online sampling-MPC expert would be: e.g. 16 samples x 20-decision horizon
  = 320 simulated decisions per real decision, ~64,000 per 200-decision episode ≈ 7 h of 8-worker compute per
  episode at 2.5 decisions/s. Infeasible now; feasible only with a state-restore hook, a much shorter horizon, and
  faster simulation. Behaviour cloning on oracle trajectories is possible but suffers compounding error [O17].
- `INFERENCE`: distillation is therefore the last step, worthwhile only after the oracle shows fixes exist and a
  shared-schedule controller (non-RL) has been tried.

### 3.5 Experiment design for diagnostics

- `FACT` [O08]: fixing randomness turns policy comparison into a deterministic comparison (common random numbers);
  G3's paired-seed McNemar design already does this.
- `FACT` [O41]: selecting a configuration on a noisy criterion over-fits the selection set; performance must be
  measured on data not used for selection. `FACT` [O42–O44]: report interval estimates, use enough seeds for the
  desired error rates, and expect variance across seeds and runs; `FACT` [O35]: random-search results vary strongly
  across seeds.
- `FACT` [O45]: optimisers exploit simulator bugs. `INFERENCE`: every oracle solution must pass all G2 integrity
  checks (penetration, magnet validity, guard, contact) and the P-16 constraints; a "fix" that relies on an artefact is
  an engineering-review finding, not a success.
- `INFERENCE` (chaos): a deterministic per-seed optimum may sit on a knife edge of contact events. Robustness
  re-evaluation under small action perturbations is required before counting a fix.
- `INFERENCE` (seed roles): (a) **diagnostic seeds** (the 8 B0-fail pilot seeds; already inspected, fine for an
  oracle, never a result); (b) **optimisation seeds** for any shared controller, from a training/dev block; (c) a
  **held-out block** never touched by the optimiser or by hyper-parameter choices, for the final paired comparison.
  Optimiser settings (σ0, λ, parameterisation) must be fixed before looking at (c).

## 4. What the oracle can and cannot answer (`INFERENCE`)

| Oracle result | Meaning | Not shown |
|---|---|---|
| Robust fix on a seed within P-146 D2 bounds | Core rotation is controllable by the residual on that seed; the RL gap is learning/credit/observability | That a policy seeing only actor observations can infer the seed-specific fix |
| Fixes share sign/structure across seeds | A context-free schedule (or B0 change) may fix them; try non-RL tuning first | That it generalises to held-out seeds (must test) |
| Core rotation reduced but never below 2 deg | Partial controllability; bounds may be limiting | Whether larger bounds would be safe for G2's other checks |
| No change at all under ±bound screens and search | Setpoint residuals of arm B do not influence core rotation at these magnitudes | Anything about other action types (stiffness, E) or B0/mechanism changes |

## 5. PROPOSAL: per-seed reachability oracle on Rubiknetic (UNSCORED diagnostic; needs user approval)

### 5.1 Method

- **Seeds** (`FACT` from X1 §2.3): the 8 B0 move-1 failures: 50001, 50002, 50003, 50027, 50030, 50032, 50033, 50034
  (U2 x4, U x3, U' x1). 50010 (trial-total only) is excluded: its fix would need all three moves.
- **Step 0 — instrumentation (S, no RL).** (a) Return G2's numeric per-move record (core_rot_deg, core_slip_mm,
  turn_error_deg, rollback_rot_deg, drift, guard) from the child (X1 proposal 3). (b) An option to end the episode after
  move 1's G2 checks (including the P8 roll-back, since core rotation is measured move start → after roll-back).
  (c) A fixed-sequence "policy" that replays a given residual array through the unchanged hook, bounds and clipping
  (release window zero as in pilot 2). (d) Rerun B0 on the 8 seeds twice: confirms determinism and gives each seed's
  B0 core rotation (the margin to 2 deg). Integrity: the oracle reads G2 results only to score candidates; it never
  enters the actor; results are UNSCORED and never a G3 result (P-146 D3).
- **Objective** (lexicographic penalty): J = core_rot_deg(move 1) + 10 x [any other G2 per-move check fails, guard
  stop, penetration or magnet-validity flag] + 0.01 x mean |a|². Target: J ≤ 1.5 (0.5 deg margin below the 2 deg limit).
- **Parameterisation P24**: a constant residual (6-D: 3 position, 2 tilt, 1 J7 roll, in normalised [-1, 1]) per phase
  segment: P3 (close), P4 (pre-roll hold), P5 onset (first 10 decisions of the roll, X1 §2.4), rest of P5 + P6; 6 x 4 =
  24 parameters, zero-order hold at 20 Hz, cosine ramps of 2 decisions between segments.
- **Step 1 — OAT screen.** Per seed: baseline + each of the 24 parameters at +1 and −1 alone (49 runs) + 4 "jitter"
  runs at ±0.02 on two random parameters (numerical sensitivity floor). Output: Δcore_rot per parameter and sign.
- **Step 2 — CMA-ES** [O01] per seed on P24: x0 = 0, σ0 = 0.3, λ = 13, ≤ 15 generations (≤ 195 runs), bounds by
  clipping in the normalised box; seeds interleaved to keep 8 workers busy; stop a seed early at J ≤ 1.5 once step 3
  confirms it. Optimiser settings fixed before any run (no retuning on these seeds).
- **Step 3 — robustness.** For each candidate with J ≤ 1.5: 10 re-evaluations with i.i.d. Gaussian noise of 5 % of the
  bound added per decision, plus ±1-decision time shifts; a **robust fix** = ≥ 8/10 pass all move-1 G2 checks. Then
  one full 3-move episode (oracle residual on move 1, zero on moves 2–3) to check nothing downstream breaks.
- **Step 4 — only if step 2 yields < 4 robust fixes.** On the 3 seeds with the smallest B0 margin: (a) iCEM-style
  search [O02] over the full 20 Hz sequence (390/510 dims) with coloured noise, 30 samples x 10 iterations; (b) CMA-ES on
  P24 with **2x bounds** (diagnostic only; P-146 D2 is not changed by this).

### 5.2 Budget (`ASSUMPTION`: one move-1 evaluation ≈ 2 worker-minutes, from ~5 min per ~200-decision episode with
65/85 decisions in move 1 plus the start sequence; 8 workers ⇒ ~240 evaluations/h; measure in step 0)

| Step | Runs | Wall time (8 workers) |
|---|---|---|
| 0 determinism + margins | 16 | ~5 min (+ S engineering: hours) |
| 1 OAT screen | 8 x 53 = 424 | ~1.8 h |
| 2 CMA-ES (cap) | 8 x 195 = 1,560 | ≤ 6.5 h (less with early stops) |
| 3 robustness | ≤ 8 x 10 moves + 8 episodes | ≤ 0.5 h |
| **Base total** | ≤ ~2,060 | **≈ 9 h** (one overnight run) |
| 4a iCEM full sequence (conditional) | 3 x 300 = 900 | ~3.8 h |
| 4b 2x bounds (conditional) | 3 x 195 = 585 | ~2.4 h |

### 5.3 Pre-registered decision rule

- **Reachable** (≥ 4/8 robust fixes): the action space suffices on most B0 failures; pilot 2's 0/9 is a learning or
  observability problem. Next: compare the fixes across seeds (sign agreement per parameter, cosine similarity); if
  shared, run alternative A2 (shared schedule, non-RL) before more RL; if seed-specific, the policy must infer seed
  conditions from actor observations: check which actor features separate the seeds, then RL changes (D1-style context,
  credit) or distillation (A5).
- **Partial** (1–3 robust fixes): report per-seed margins; run step 4. RL can at best add a few seeds (each fixed seed is
  ~3 percentage points of B0's 73 % on 33 pairs; ≥ 6 discordant pairs are needed for p < 0.05, summary.md).
- **Not reachable** (0/8 in step 2, 0/3 in step 4a): within P-146 D2 bounds no residual sequence found prevents B0's
  core rotation. If 4b fixes seeds ⇒ bounds-limited (a locked-decision question for the user). If 4b also fails ⇒ setpoint
  residuals of arm B cannot control this failure; candidates are B0/mechanism/gripper changes or a different action
  type (option E), each a user decision.
- In all cases: preserve negative results; per-seed best J and B0 margins go into the record.

### 5.4 Limits

`INFERENCE`: 8 seeds from one 40-seed block; the oracle bounds the open-loop P24 class (step 2) or the full sequence
(step 4a) only as far as the optimiser converges; per-seed fixes say nothing about held-out seeds; G2 thresholds
(2 deg) are a design choice, not physics.

## 6. Ranked alternatives (`PROPOSAL`; effort S = hours, M = ~1 day, L = several days)

| Rank | Alternative | What it answers / improves | Effort | Evidence strength |
|---|---|---|---|---|
| A1 | Per-seed oracle (§5) | Reachability within bounds: learning vs action-space limit | M (S engineering + ~9 h compute) | Strong in principle (deterministic upper bound, [O07, O08]); optimiser practice [O01–O04]; no direct robotics precedent for residual classes |
| A2 | Shared residual schedule (P24 or 6-D) or B0 parameter tuning by CMA-ES / TuRBO / contextual BO on 16–24 optimisation seeds, scored by mean margin; final paired test on a held-out block | A non-RL improvement of B0 | M (~100–300 batch evaluations ≈ 0.5–1.5 days compute at 16 move-1 seeds/batch) | Strong for ≤ 12 parameters [O20–O26, O28, O30]; constraint handling [O22, O36]; selection-bias control [O41] |
| A3 | OAT/Morris screen alone (step 1 only) | Which variables move core rotation and in which direction | S (~2 h compute) | Medium: cheap but misses interactions [O37, O39] |
| A4 | State-restore branching hook (mj_getState/mj_setState in the child) | Cheaper counterfactuals (only the changed phase re-simulated) for A1/A2/A5 | M | Supported by the engine [O07]; not yet tried in G3 |
| A5 | Distil oracle/MPC expert (BC on oracle trajectories; DAgger/GPS with an online expert) | Turns per-seed fixes into a policy | L (online expert infeasible at current speed, §3.4) | Strong in other domains [O09, O13–O19]; needs a state-queryable expert |
| A6 | Privileged closed-loop RL teacher (critic and actor see cube state), then student | Feasibility with feedback | L (RL at ~0.8 transitions/s) | Strong in locomotion/driving [O09, O10]; dominated by A1 here because the sim is deterministic |
| A7 | Global Sobol analysis | Full variance attribution | L–XL (≥ 10⁴ runs) | Infeasible at this cost [O40] |
| A8 | Gradient-based trajectory optimisation (MJX / iLQG) | Fast local search | XL (NumPy magnet callback, contact gradients) | Weak for contact [O06] |

Recommended order (`PROPOSAL`): A1 (with A3 as its step 1) → depending on §5.3, A2 or a locked-decision discussion
(bounds/action type) → A5/A6 only if fixes exist, are seed-specific, and A2 fails. None of these touches
`DECISION_LOG.md`, the env spec, or P-146 decisions until the user approves.
