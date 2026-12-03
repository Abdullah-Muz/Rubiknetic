# G3: root-cause analysis and review of practice (2026-12-02)

Status: **diagnostic and research report. UNSCORED. No new seeds were used.** The analysis covers only data already
recorded, plus four probe re-runs of seeds that had already been run. Each probe record is identical to its original
record (`diagnostics/rca_dist/probe_summary.json`, `reproduces_record: true`). Every claim below is labelled `FACT`,
`INFERENCE`, `ASSUMPTION` or `PROPOSAL`.

The literature section draws only on search-engine abstracts and excerpts. **No paper was read in full.** Those items
are marked *(abstract-level)* and should be verified before anything is cited formally.

## 0. Bottom line

1. **We went round in circles because of the process, not the physics.**
   - G3's premise was "RL fixes G2's failures". That premise ended when B1c fixed the root cause classically
     (0/58 failures on S).
   - Since then, every step has *manufactured* room for RL, with injected pushes, and then hunted for a force level
     using fixed gates on small samples.
   - On a steep response curve, each gate on a new sample is close to a coin flip. Both gates missed narrowly, on
     opposite sides: 0.62 at 80 N, 0.094 at 57 N.
2. **The physical failure mechanism is now identified** (`FACT` from traces, `INFERENCE` for the interpretation).
   - The two arms and the cube form a closed chain.
   - A push displaces the compliant arm A by 4–8 mm at 80 N. Arm B is pulled along through the cube.
   - The resulting internal force and moment pass through arm A's two-pad pinch, and the cube rotates in that grip
     **mainly about the pad normal**. That is the torsional-friction mode, the weakest mode of a parallel pinch.
   - Pushes along the pad normal are the least harmful. Pushes in the pad plane are the most harmful.
3. **The weak mode is governed by an uncalibrated contact parameter** (`FACT`, consequence `INFERENCE`).
   - The pads use `condim 4`, with torsional friction coefficient 0.005 m, MuJoCo's default (`m1_model.py:76`).
     It was not derived from the 30 × 30 mm pad and was never validated.
   - How much of the stress-region failure rate is a modelling artefact is therefore unknown.
4. **Practice in industry and academia** would not use RL as the first answer to this failure:
   - classical internal-force (admittance / object-impedance) control of the second arm, using the wrist F/T that
     arm B already has;
   - grip-force adaptation with slip detection;
   - grasp-quality margins to set the grip analytically.

   Studies that compare tuned classical controllers with RL fairly often find the gap small or reversed. RL tends to
   win under unmodelled dynamics, constraints or richer observations *(abstract-level)*.
5. **Recommendation (§4):**
   - Stop the force-level search now.
   - Close G3's "RL vs classical under injected pushes" line as a neutral comparison, with the findings recorded.
   - Spend at most about 2 h on one decisive model-validity check (torsional friction). It matters for G2 and G4,
     not only G3.
   - Move RL to a phase where it has natural room.

## 1. Process root cause (why the last two days went in circles)

| Step | What happened | Root cause |
|---|---|---|
| P-162/P-163 | B1c removes G2's failure cause classically: 0/58 on S | G3's original RL target vanished. The *right* stop point for "RL fixes G2" |
| P-164 map | Region chosen at the band edge from 12 seeds per cell (6/12, Wilson 0.25–0.75) | Per-cell sampling noise (±25 points) is much larger than the band. A 12-seed cell cannot place a level inside a 40-point band reliably |
| 80 N gate | 23/37 = 0.62 > 0.50: stop | The same level on a new sample: expected under that noise. Pooled, 80 N is about 59 % |
| 57 N gate | 3/32 = 0.094 < 0.10: stop | The response curve is steep: 0 % at 40 N, 9 % at 57 N, 59 % at 80 N. A fixed-level gate near the edge of the band is a coin flip |
| Each stop | A new user decision and a new pre-registration | Serial gating creates serial forking paths, and each one costs about 2 h plus 80 seeds |

**What practice does instead** *(abstract-level)*:
- **Find a level with a target event rate using a model-based adaptive design, not serial fixed levels.** Clinical
  dose-finding faces exactly this problem: find the dose with a target toxicity rate, typically 25–30 %. The tools
  are the continual reassessment method (CRM) and BOIN, which put trials at levels chosen by a fitted dose–response
  model ([PMC5267938](https://pmc.ncbi.nlm.nih.gov/articles/PMC5267938);
  [PMC8232832](https://pmc.ncbi.nlm.nih.gov/articles/PMC8232832)).
- **Psychophysics and explosive "sensitivity testing"** estimate a threshold (a 50 % point, or another quantile)
  with up-down staircases (Dixon & Mood 1948), QUEST, or maximum-likelihood fits of the whole psychometric curve
  ([PMC5516528](https://pmc.ncbi.nlm.nih.gov/articles/PMC5516528);
  [Springer BF03208169](https://link.springer.com/content/pdf/10.3758/BF03208169.pdf)).
- **Adaptive designs stay valid when the adaptation is prospectively planned.** The FDA defines an adaptive design
  as one with "prospectively planned modifications … based on accumulating data"
  ([FDA adaptive design guidance](https://www.hhs.gov/guidance/sites/default/files/hhs-guidance-documents/FDA/28545126fnl.pdf);
  [ICH E20 draft](https://www.ema.europa.eu/system/files/documents/scientific-guideline/ich-e20-guideline-adaptive-designs-clinical-trials_step-2b_en.pdf)).
  Unplanned changes after seeing the data are the "garden of forking paths"
  ([Gelman & Loken, via the forking-paths summary](https://en.wikipedia.org/wiki/Forking_paths_problem)).
- **In RL itself, OpenAI's Rubik's-cube work avoided hand-picking difficulty with automatic domain randomization.**
  The environment's parameter ranges widen automatically whenever performance crosses a threshold, so difficulty
  tracks competence ([OpenAI](https://openai.com/index/solving-rubiks-cube);
  [arXiv 1910.07113](https://arxiv.org/pdf/1910.07113)).

`INFERENCE`: had a stress level been needed, one pre-registered logistic fit over about 6 force levels × 8 seeds
(about 50 episodes, one run) would have given the 30 % point with an interval. The alternative we used was a chain of
fixed gates.

The more important lesson is earlier: **the question "is there room for RL?" was answered "no" at P-163.** The map
was an attempt to create room, not to find it.

## 2. Physical root cause of the stress failures

### 2.1 Evidence from the recorded runs (`FACT`; 774 moves over 10–160 N)

**Dose–response of B1c's per-move core rotation in arm A's grip:**

| Force | Median core rotation | Failing moves |
|---|---|---|
| 10 N | 0.23° | 0/36 |
| 20 N | 0.33° | 0/36 |
| 40 N | 0.48° | 0/36 |
| 57 N | 0.62° | 4/96 |
| 80 N | 1.02° | 44/147 |
| 160 N | 2.45° | 27/35 |

The rotation grows faster than linearly with force. Failures appear once the upper tail crosses G2's 2° limit.

**What the failures do not depend on:**
- The episode's no-push state does not predict them. On the same seed and move, core rotation at 10 N vs 80 N has
  correlation −0.05.
- The t0 tilt δ0, the t0 offset and the grasp error are all weak predictors: |r| ≤ 0.15.

**What they do depend on: push direction.**
- Adding the direction terms to a model of 243 moves at 57 N and 80 N raises R² from 0.16 to 0.37 for core rotation
  and from 0.11 to 0.45 for slip.
- The most sensitive axis is about (0.7, 0, 0.7) in world coordinates, for both rotation and slip.
- In arm A's grasp frame (`layout.py`): world x is arm A's gripper approach axis (the cube axis), y is the pad normal
  (squeeze direction), and z is vertical. The sensitive axis therefore lies **in the pad plane**.
- The least sensitive direction is **along the pad normal** (|dy| correlates −0.18 with rotation and −0.23 with
  slip).

### 2.2 Probe traces (`FACT`; `diagnostics/rca_dist/`)

Four runs, each identical to its original record: 50701 at 40 N (pass) and 80 N (fail, same pulses), 50712 at 80 N
(fail), and 50715 at 80 N (pass). Values per pulse:

| Quantity | 40 N | 80 N |
|---|---|---|
| Arm A gripper-base displacement | 2.0–2.9 mm | 4.0–8.4 mm |
| Arm B gripper-base displacement | 1.1–2.5 mm | 3.0–5.2 mm |
| A − B mismatch (closed-chain strain) | 0.4–1.0 mm | 0.9–4.4 mm |
| Arm B impedance spring-force change | 4.5–9.9 N | 12–21 N |
| Arm A pad forces, normal (sum, pre-pulse → peak) | about 40 → 45–51 N | about 40 → 42–63 N |
| Arm A pad forces, tangential (peak) | 14–24 N | up to about 29 N |

**The failing pulses are the large-mismatch ones:**
- 50701, move 3: mismatch 4.35 mm. The push alone rotates the core about 3.4° in arm A's grip, with **3.0° about the
  pad normal**, and shifts it 3.2 mm. The whole move scores 3.13° and 3.08 mm, so the failure is the pulse.
- 50712, move 1: mismatch 2.54 mm. The pulse gives about 2.5° of rotation, 2.0° of it about the pad normal; the move
  scores 2.80°.

**Passing 80 N pulses** mostly have a mismatch ≤ 1.5 mm and small rotations (0.3–0.6°).

`INFERENCE`, the mechanism:
1. The push displaces arm A, which holds position through its joint servos and is compliant at the end effector.
   The effective stiffness of the combined A–cube–B system is about 13 kN/m at 80 N.
2. Arm B (Cartesian impedance K_P 4000 N/m, with its integrator held while gripping) is dragged along through the
   cube. The force it exchanges with the cube (12–21 N at 80 N), together with the cube's inertia, has to pass
   through arm A's pinch.
3. A two-pad pinch holds forces along the pad normal by contact. It holds in-plane forces only by friction (μ = 0.8),
   and **moments about the pad normal only by torsional friction**. That is the weakest grasp mode, so the cube
   pivots there.
4. Grasp-mechanics literature agrees: point or small contacts give little torsional resistance, and "pivoting"
   about the contact normal is the expected failure of a parallel-jaw grasp under in-plane moments *(abstract-level;
   [arXiv 1809.08420](https://arxiv.org/pdf/1809.08420v1.pdf);
   [arXiv 2310.04846](https://arxiv.org/html/2310.04846v2))*.
5. Grasp-quality measures (Ferrari–Canny) quantify this as the smallest disturbance wrench the contacts cannot
   resist ([Miller 1999](https://www.cs.columbia.edu/~allen/PAPERS/miller.ra99.pdf);
   [Pokorny & Kragic](https://www.csc.kth.se/~fpokorny/static/publications/pokorny2013c.pdf)).

### 2.3 The weakest mode rests on an uncalibrated parameter (`FACT`, consequence `INFERENCE`)

- **The pads:** `condim 4` with friction (0.8, 0.005, 0.0001) (`src/rubiknetic/cube_physics/m1_model.py:76`). The
  second and third values are MuJoCo's documented defaults: per-contact torsional and rolling friction. They were not
  derived from the 30 × 30 mm P-97 pad, and no experiment in the log calibrates them.
- **A rough patch estimate** (`ASSUMPTION`: uniform pressure, μ = 0.8): a 30 mm square patch resists moments about
  its normal up to about μ·N·r̄, with r̄ ≈ 11.5 mm, so about 0.009 m × N. That is roughly twice the per-contact
  default.
- **Why this does not settle the question:** MuJoCo's box–box contact also spreads several contact points over the
  patch, and their in-plane friction resists torsion too. So whether the model under- or over-states the real pad's
  torsional capacity is **unknown**.
- **Why it matters beyond G3:** G2's per-move core-rotation limit (2°) and G4/G5's grasps all depend on this mode.
  `INFERENCE`: the stress-region failure rate, and part of B0's tilt failures, may be sensitive to an unvalidated
  default.

## 3. How industry and academia handle this kind of failure *(abstract-level)*

1. **Second arm compliant, internal force regulated.**
   - Dual-arm and closed-chain manipulation is standardly controlled with *object-level impedance* plus regulation of
     the *internal* (squeeze) force. Alternatively, relative motion is constrained while internal force is
     regulated.
   - These approaches exist precisely so that one arm being disturbed does not load the grasp of the other
     ([Abdallah, Wampler & Platt, object impedance](https://cse.buffalo.edu/~robplatt/papers/abdallah_closedchain_humanoids2010.pdf);
     [Dehio et al. arXiv 1707.00484](https://arxiv.org/pdf/1707.00484);
     [Gao, Zhou & Asfour, projected force-admittance](https://h2t.iar.kit.edu/pdf/Gao2018.pdf);
     [DiLeva et al. 2024](https://cris.unibo.it/retrieve/ab6b5dfd-7eba-4eda-92cd-c175a8e74714/DiLeva-Gattringer-Mueller-Carricato_MMT2024_Published.pdf)).
   - `INFERENCE`: here, that is an admittance law on arm B's setpoint driven by the wrist F/T force that arm B already
     measures. It moves through the same ±3 mm channel the RL residual would use.
2. **Grip-force adaptation.** Slip or incipient-slip detection raises the grip force until slip stops. This is the
   common research pattern, from tactile, vision-based or laser sensing
   ([arXiv 1810.13381](https://arxiv.org/pdf/1810.13381);
   [PMC5856036](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5856036/)). Industrial case studies were not found in
   this search.
3. **Grasp design by margin.** Ferrari–Canny-type margins and task-wrench ellipsoids size the grasp against expected
   disturbance wrenches before any trial (references in §2.2).
4. **Residual RL is used where a decent base controller has structured, hard-to-model residual error**, especially
   in contact-rich insertion. The residual corrects; the base does most of the work
   ([Johannink et al. arXiv 1812.03201](https://arxiv.org/abs/1812.03201v2);
   [Silver et al. arXiv 1812.06298](https://arxiv.org/pdf/1812.06298)).
5. **Fair comparisons often shrink the claimed RL advantage.**
   - In a careful quadrotor study, tuned geometric control matched or beat RL once objectives, data and feed-forward
     were made symmetric ([Kunapuli et al. RSS 2025, arXiv 2506.17832](https://arxiv.org/html/2506.17832v1)).
   - Other benchmarks find classical control competitive, with RL ahead mainly under saturation or unmodelled
     dynamics.
   - Evaluation guidance warns about seeds, tuning asymmetry and point estimates
     ([Henderson et al. AAAI 2018](https://arxiv.org/pdf/1709.06560);
     [Agarwal et al. NeurIPS 2021](https://arxiv.org/pdf/2108.13264);
     [Patterson et al. JMLR 2024](https://arxiv.org/abs/2304.01315)).
6. **Rubik's-cube robotics specifically:** dual-arm and PR2 benchmarks report small pose errors that *accumulate* to
   failure and use pre-touch sensing to correct them
   ([Yang et al. benchmark](https://personalrobotics.cs.washington.edu/publications/yang2020rubiks.pdf)). Dactyl
   reports whole-cube rotation, not face rotation, as a failure mode, recovered by re-grasping
   ([arXiv 1910.07113](https://arxiv.org/pdf/1910.07113)).
7. **Root-cause method:** a factor is a root cause when removing it prevents recurrence
   ([RCA overview](https://wikipedia.com/wiki/Causal_chain)). Fault-tree, fishbone and 5-whys analysis are the
   standard tools ([IBM on FTA](https://www.ibm.com/topics/fault-tree-analysis)). Applied here, the 5-whys chain is:
   - the move fails because the core rotates more than 2° in arm A's grip;
   - because the pinch pivots about its normal during the push;
   - because the closed chain sends arm B's resistance through that pinch;
   - because arm B is stiff in directions the turn does not need and arm A is compliant;
   - and the pinch's torsional capacity is set by an uncalibrated parameter.

## 4. Recommendations (efficient, no more circles)

1. **Stop the force-level search** (`PROPOSAL`).
   - Do not run a third level or the 80 N gate override.
   - The disturbance region was created to make room for RL. The mechanism now shows the textbook answer is classical
     (§3.1–3.3), so an RL win there would be expected to vanish against a fair classical B4 (`INFERENCE`).
2. **Close G3's comparison as neutral, with findings** (`PROPOSAL`). The findings to record:
   - B1c removes G2's failure cause: 0/58 on S.
   - B1c is robust to arm-A pushes up to about 57 N.
   - Above that, failures are torsional pivoting in arm A's pinch, caused by closed-chain internal force.
   - The known remedies are classical.

   This is P-164 (1)'s neutral outcome, reached with a mechanism instead of a null.
3. **One cheap model-validity check, worth doing whatever is decided about G3** (`PROPOSAL`, at most about 2 h, no
   new seeds).
   - Re-run the four probe runs with the pads' torsional friction at the patch estimate (0.005 → 0.009 m).
   - Also re-run 4–6 recorded B0 tilt-failure seeds from S.
   - If the outcomes move substantially, the pad torsion parameter needs a calibration decision before G4, because it
     governs the grasp mode G2's 2° rule polices. If they don't move, record it as a checked sensitivity.
4. **Where RL has natural room** (`PROPOSAL`, for the user to decide; the master spec keeps RL as a core
   contribution).
   - The literature places RL's advantage in partial observability, unmodelled dynamics and rich observations.
   - In this project those arrive with **G4 (bimanual autonomy) and G5 (perception and recovery)**: camera-derived
     state, re-grasp after failure, sequence-level recovery.
   - Moving the RL contribution there fits the evidence better than forcing it into a regime a classical
     internal-force loop solves.
5. **Process rules going forward** (`PROPOSAL`):
   1. RCA with traces before statistics. The 15-minute probe answered more than two days of gates.
   2. Before proposing RL for a failure, name the classical remedy and run it as B4 first.
   3. When a level with a target rate is genuinely needed, pre-register a model-based design (a logistic dose–response
      fit, CRM or BOIN style) in one run, not serial fixed-level gates.
   4. Size every gate with its binomial interval in mind; 12 seeds cannot place a 10–50 % band.

## Addendum 2026-12-02: pad torsion check (P-166 (2)) corrects §2

See `diagnostics/rca_torsion/README.md` (`FACT`):
- At 0.009 m, no verdict changed in 14 re-runs.
- Each arm-A pad touches 6 cubies at 24 contact points, at a 12.6–14.0 mm force-weighted lever arm.

**Correction (`INFERENCE`).** §2 says that moments about the pad normal are resisted "only by torsional friction".
**In this model that is wrong.**
- The main resistance is in-plane friction at the spread contact points: about 0.19 N·m per pad.
- The per-point torsional term adds about 0.09 N·m.
- The pivoting mechanism (closed-chain internal force rotating the cube about arm A's pad normal) stands.
- The model probably over-states the pinch's twist resistance, by up to about 1.5×. It does not under-state it.
