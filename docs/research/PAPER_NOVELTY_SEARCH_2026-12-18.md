# Paper novelty and positioning search (2026-12-18)

**Status:** research note for the paper draft `docs/paper/main.tex` (draft 1, 2026-12-13). This is a literature search, not
a change to the paper. No file other than this one was edited. Nothing was committed.
**Access date for every source:** 2026-12-18.
**Extends, does not repeat:** `docs/research/M7_NOVELTY_LITERATURE_SEARCH_2026-11-26.md` (M7) and
`docs/research/G4_BIMANUAL_REGRASP_LITERATURE_2026-11-28.md` (G4). Sources already read in full there (PR2 cube papers,
Warsaw IRp-6, FINGR, Li 2019, Amiet 2026, Zakka `mujoco_cube`) are re-opened here only where this search needed a fact
they did not record.

**Labels:** `FACT` (stated by a source, at the verification level given in Section 2), `INFERENCE` (this note's reading),
`PROPOSAL` (a suggested change for the author to accept or reject).

**Verification levels:** **FULL** = the full text, or the relevant full section, page or source file was opened and read
(PDFs by local `pdftotext`); **ABSTRACT** = arXiv or publisher abstract page only; **META** = title, authors, venue and
DOI confirmed (Crossref, PMLR, publisher page) and nothing about content is claimed beyond that.

**Scope limits of this search (read before relying on it):**
- Google Scholar and IEEE Xplore were not queried directly. Coverage comes from web search (standard and extended), the
  arXiv API (full-text-abstract queries), the Semantic Scholar citation API (citations of Yang et al. 2020 and Li et al.
  2019), Crossref, and GitHub. A Semantic Scholar keyword search was rate-limited (HTTP 429) and could not be run.
- Citations of OpenAI 2019 (over a thousand) were not traversed one by one; they were covered by keyword queries instead.
- Absence of a source in this note is not proof that none exists. Every "not found" statement below is an `INFERENCE`
  from the queries in Section 5.

---

## 1. Bottom line

### 1.1 The most important new findings

1. `FACT` (FULL, source files and commit log) **The official MuJoCo repository now ships a calibrated, contact-mechanism
   3×3×3 cube.** On 2026-11-30 `google-deepmind/mujoco` upgraded `model/cube/cube_3x3x3.xml` (originally Zakka's) with
   "calibrated mass and inertia, flush outer collision hulls, and internal drive and 90-degree detent mechanics": 1,054
   explicit contact pairs, including 360 frictionless core-to-corner detent pairs and 310 frictional seam pairs; the README
   states "~0.17 N·m breakaway torque, ~0.10 N·m kinetic turning torque, passive 90-degree detent capture across a ±10°
   fixed-core basin", corner cutting to about 11–12°, and hard-locking at 35–45°. It keeps six centre hinge joints with
   face motors (`ctrlrange` ±0.45 N·m), edge and corner pieces on ball joints. [S13]
   `INFERENCE`: the paper's sentence that the public MuJoCo model "drives face rotation through actuators on the centre
   hinges" is now incomplete, and reviewers who know MuJoCo will see a calibrated, detented cube 18 days older than this
   note. The paper must cite it and state the difference (Section 1.2, claim 1).
2. `FACT` (FULL, source files) **A contact-driven in-hand 3×3 face turn in MuJoCo has been public since January 2024.**
   The MuJoCo MPC (MJPC) `rubik` task removes the six face motors from the cube, gives it a free joint, and has a Shadow
   Hand turn faces under sampling-based predictive control, using face joint angles in the cost and a 0.085 rad
   completion tolerance. Scrambling is done by a separate actuated "transition model" whose joint positions are copied
   into the scene (`mju_copy(data->qpos + 11, transition_data_->qpos, 86)`), that is, a state write, but only for scrambling.
   [S14] OpenAI's `robogym` (MIT licence, 2020, archived) also released a Rubik's cube with full internal degrees of
   freedom for a simulated Shadow Hand. [S2]
3. `FACT` (FULL) **A passive-joint, contact-driven layer turn appears in a 2026 robot paper.** Amiet et al. train a
   quadruped's layer-turning skill in Isaac Lab on a giant 3×3×3 cube modelled as "three layers of nine cubelets connected
   by two passive revolute joints", with joint friction from real measurements (6.0 N·m breakaway, 4.0 N·m sustained), the
   layer turned only by the robot's feet; the reported teacher success is 99.7 % with a 0.51° median layer error. [S5]
4. `FACT` (FULL, README; GitHub API) **A concurrent MuJoCo 2×2×2 cube uses the same core idea as the paper's cube:**
   cubies on ball joints at the cube centre, held to layer rotations only by contact between neighbours (0.4 mm gap),
   with no detents and sharp edges. Repository `vctr-dng/manip-rubiks`, created 2026-11-15, Apache-2.0, 0 stars. [S11]
5. `FACT` (FULL) **A simulated single-arm, parallel-gripper cube solver exists**: Fan and Yuan (arXiv 2507.05607,
   2025) use a Franka Panda with the Franka Hand, in CoppeliaSim and on hardware, with an LLM-generated control script per
   move ("rotate gripper at right layer counter-clockwise by 1*90 degrees"); the cube's physical modelling in simulation
   is not described. [S7]
6. `FACT` (ABSTRACT) **LLM review has measured limits that the paper should acknowledge.** On SPOT (83 papers, 91 real
   errors), the best model reached 21.1 % recall and 6.1 % precision, and runs rarely rediscovered the same errors [S45];
   an execution-grounded reviewer that reads code reports >80 % agreement with human judges and 51 extra issues found
   [S43]. `INFERENCE`: both support the paper's lesson (iii), that reviewers given code catch more, but they also show
   that one catch is an anecdote, not evidence that LLM review is reliable.

### 1.2 Contribution claims: what survives

| # | Paper's claim | Verdict | Closest prior work | Required change |
|---|---|---|---|---|
| 1 | A validated contact-driven cube model | **Survives only if reworded.** Contact-driven simulated cubes are not new (OpenAI 2019 [S1], robogym [S2], MJPC 2024 [S14], MuJoCo upgraded cube 2026-11-30 [S13], Amiet 2026 [S5], manip-rubiks 2026 [S11]). | MuJoCo upgraded cube [S13] (calibrated, contact detents, centre hinges); OpenAI 2019 [S1] (26 convex cubelets, centre hinges, "rely on the cubelet shapes, contact forces and friction") | Claim only what is distinctive (see 1.3). Cite all six. Replace the Zakka-only sentence. |
| 2 | A two-arm, contact-driven layer turn, controllers never read cube state | **Survives, narrowed to simulation and to the reliability evidence.** The grasp split (one gripper holds two layers, the other turns the third by a wrist roll) is the PR2 real-robot method (Yang, Lancaster, Smith 2016/2017/2020; G4-01–G4-03). Contact-driven robot face turns in simulation already exist (MJPC Shadow Hand [S14]; OpenAI [S1]); a simulated parallel-gripper arm turns cube layers in Fan and Yuan [S7]; two-handed contact twisting of an articulated object is Lin et al. [S24]. | Yang et al. PR2 (hardware); MJPC [S14] (sim, contact, but the controller reads face angles); Fan and Yuan [S7] (sim, single arm) | Do not say or imply "first two-arm cube turn" or "first contact-driven robot turn in simulation". A defensible wording: "We are not aware of a simulated two-arm, parallel-jaw layer turn on a fully contact-driven cube that reports a pre-registered reliability bound; prior simulated contact turns (MJPC, OpenAI) use privileged face-angle state in the controller or cost." |
| 3 | An evaluation procedure, explicitly "not new" | **Survives as written**; it now needs citations. | Kress-Gazit et al. 2024 (success criteria defined ahead of time, blind A/B) [S34]; Agarwal et al. 2021 [S35]; NeurIPS 2021 pre-registration workshop (PMLR 181) [S36]; ASME V&V 40 [S31]; NASA-STD-7009 [S32]; 2026 preprints already pre-registering simulated studies with hashed protocols and disjoint seed ranges [S39], and a MuJoCo SO-101 pre-registered simulated evaluation (blog) [S40] | Cite them. Avoid "uncommon" or "rare" without a count; the one count found is from child–robot interaction: 3.38 % of 296 papers pre-registered [S37]. |
| 4 | Silent magnet defect, caught by review | **Survives** as a case study. | SimuGuard (contact artefacts in simulated benchmarks, bit-exact replay, one-parameter reruns) [S28]; PhysiXFails taxonomy of physics failures [S30]; evolved agents exposing unrecognised bugs [S33] | Add these citations. Qualify lesson (iii) with SPOT [S45] and MechEvalAgent [S43]: one catch, n = 1. |
| 5 | Negative residual-RL result | **Survives** as a narrow, task-specific negative result (already framed that way). | Residual RL: Johannink et al. ICRA 2019 [S47], Silver et al. 2018 [S48]; asymmetric actor–critic: Pinto et al. 2017 [S49]; SAC [S50] | Cite the methods it uses; the draft cites none of them. |

### 1.3 What is distinctive about the cube model (`INFERENCE`; confirm each against the code before using it)

Each item is stated against the closest source found:
- **No hinge joint defines any layer axis.** OpenAI [S1] and the MuJoCo cube [S13] put each centre on a hinge joint;
  Amiet [S5] uses two revolute joints; Lin et al.'s lid uses a revolute joint plus a brake link [S24]. The draft says
  all 26 cubies, centres included, are on ball joints and the 1.7 g core is free. If the code confirms this, it is the
  sharpest one-line distinction. Only manip-rubiks (2×2×2, concurrent, no detents) [S11] is architecturally similar.
- **Detents from a modelled passive magnet force law** (48 magnets, dipole tables, a per-step check that the force acts)
  rather than contact cams [S13] or none [S1, S11].
- **The extent and form of the validation**: a pre-registered 204-trial battery with abuse cases, energy and impulse
  accounting, penetration limits, and a documented failure regime (timestep, gap, no NoSlip, no magnets). No source found
  publishes comparable validation evidence for a simulated twisty puzzle. The MuJoCo cube README gives calibrated torque
  figures but no validation protocol or data [S13]; OpenAI describes "very rudimentary dynamics calibration" [S1];
  Amiet reports skill success rates, not a mechanism validation [S5].
- **Controllers that never read cube state, tested by scrambling cube joint state.** MJPC's cost uses face joint
  angles [S14]; OpenAI's policies use face angles from a sensor cube in hardware and from the simulator in training [S1].

### 1.4 Specific text in the draft that should change (`PROPOSAL`)

1. Abstract, first sentence ("easy to make turn and hard to make turn honestly"): keep it, but the introduction should
   then say that contact-driven simulated cubes exist (OpenAI 2019; MuJoCo's cube; MJPC) and that the contribution is the
   joint-free mechanism and its validation, so a reviewer does not read it as a claim of priority.
2. Related work, "Simulated cubes": replace with the paragraph in Section 3.1.
3. Related work, "Limitation of this section": replace with one sentence that states the search method (Section 5) and
   its date.
4. Limitations, turning torque ("the only verified real-cube figure we found is 0.09 N·m"): add that the MuJoCo cube
   README reports ~0.17 N·m breakaway and ~0.10 N·m kinetic torque as "calibrated" values, source not stated [S13], and
   that Amiet measured 6.0 / 4.0 N·m on a giant cube [S5]. Do not present the MuJoCo figures as measurements.
5. Review section and Acknowledgements: IEEE requires disclosure of AI-generated content (text, figures, images, code)
   in the acknowledgments, naming the system and the sections it was used in, with a brief explanation of the level of
   use; editing and grammar use is exempt but disclosure is recommended [V13]. The LLM-review disclosure in Sec. V is
   good. If any text or code in the paper or repository was generated by an AI assistant, the acknowledgments must say
   so. RA-L uses double-anonymous review [V10], so the author block and "Independent researcher" must be removed for an
   RA-L submission.
6. Bibliography: the entry `yang2017pretouch` marked VERIFY can now be completed (Section 3.2); `li2019learning` gains
   pages.

---

## 2. Source table

**Literature (S-numbers).** "Ver." = verification level.

| ID | Title (exact) | Authors | Venue / year | URL or DOI | Ver. | What it establishes for this paper |
|---|---|---|---|---|---|---|
| S1 | Solving Rubik's Cube with a Robot Hand | OpenAI: I. Akkaya, M. Andrychowicz, M. Chociej, et al. | arXiv 1910.07113, 2019 | https://arxiv.org/abs/1910.07113 ; HTML v1 read | FULL (Sec. 4.2 and 3.2; first ~100k of ~206k characters) | `FACT`: 26 rigid convex cubelets; six centre cubelets on one hinge each, 20 others on three hinges (66 DoF); 1.9 cm cubelets bevelled 1.425 mm; no custom physics, "rely on the cubelet shapes, contact forces and friction"; spring joints tried, "not necessary"; "very rudimentary dynamics calibration"; Giiker cube encoder error 5.90° mean. Contact-driven cube with equivalent centre hinges: the prior art for claim 1. |
| S2 | Robogym (GitHub repository) | OpenAI | 2020, MIT licence, archived | https://github.com/openai/robogym | FULL (README; GitHub API) | `FACT`: public MuJoCo environments for a Shadow Hand with a Rubik's cube with "full internal 6 degrees of freedom" (`dactyl/full_perpendicular.py`); repo created 2020-10-19. Public contact-driven cube code. README gives BibTeX `robogym2020`. |
| S3 | Learning to Solve a Rubik's Cube with a Dexterous Hand | T. Li, W. Xi, M. Fang, J. Xu, M. Q.-H. Meng | IEEE ROBIO 2019, pp. 1387–1393 | doi:10.1109/ROBIO49542.2019.8961560 | META (Crossref); FULL in G4 | Pages for the bib entry. Content already in G4-20. |
| S4 | Pre-touch sensing for sequential manipulation | B. Yang, P. Lancaster, J. R. Smith | IEEE ICRA 2017, pp. 5088–5095 | doi:10.1109/ICRA.2017.7989594 | META (Crossref); FULL in G4-02 | Completes the VERIFY entry. |
| S5 | Solving a Giant Rubik's Cube with a Quadruped Robot | L. Amiet, G. Sánchez-Blanco Repgen, M. Mittal, V. Klemm, A. Cramariuc, M. Hutter, C. Cadena | arXiv 2610.24610, 2026 (v1 17 Oct) | https://arxiv.org/abs/2610.24610 ; HTML read | FULL (simulation-model and results sections) | `FACT`: Isaac Lab, 200 Hz; "three layers of nine cubelets connected by two passive revolute joints"; friction 6.0 N·m start / 4.0 N·m sustain (real measurement), viscous 0.15 N·m·s/rad, randomised; teacher Rotate CCW 99.7 %, median error 0.51°; three hardware solves. Passive-joint, contact-driven turn in simulation. |
| S6 | FINGR: Learning Dexterous Hand Control for Real-World Rubik's Cube Solving | Y. Liang, Q. Peng, M. Kim, X. Wang | arXiv 2609.33973 (v3 13 Oct 2026) | https://arxiv.org/abs/2609.33973 | FULL (HTML; related work and setup) | `FACT`: real hardware only (xArm7 + Sharpa hand, 2×2×2); no cube simulation; related work cites only OpenAI 2019 and Li 2019 for cube robots. Confirms FINGR does not overlap claims 1–2. |
| S7 | Structured Task Solving via Modular Embodied Intelligence: A Case Study on Rubik's Cube | C. Fan, S. Yuan | arXiv 2507.05607, 2025 | https://arxiv.org/abs/2507.05607 | FULL (PDF text) | `FACT`: Franka Panda + Franka Hand; CoppeliaSim simulation and real hardware; LLM-generated per-move scripts; 79 % end-to-end success (158/200); simulation physics of the cube not described. Closest simulated parallel-gripper cube system; different contribution (planning, not mechanics). |
| S8 | CubeRobot: Grounding Language in Rubik's Cube Manipulation via Vision-Language Model | F. Wang, X. Yu, W. Wu | Companion Proc. ACM Web Conference 2025 (WWW '25), pp. 2181–2186 | doi:10.1145/3701716.3717565 ; arXiv 2503.19281 | ABSTRACT + META | VLM planning; no physics simulation or robot hardware described in the abstract. Not a competitor. |
| S9 | ASPIRE: Agentic /Skills Discovery for Robotics | R. Lu, Y. Wu, E. Kou, et al. (16 authors) | arXiv 2607.00272 (v2 20 Oct 2026) | https://arxiv.org/abs/2607.00272 | ABSTRACT | Code-as-policy agent; "solve a Rubik's Cube" with skills learned on physical robots. Shows LLM-agent cube solving on hardware; no cube simulation claim. |
| S10 | Generative Action Synthesis: Inferring Robot Actions from Kinematic Demonstrations | E. Hsieh, W.-H. Hsieh, Z. Wang, J. Pan, A. G. Gomes, X. Qiu, P. Culbertson, Z. Xu | arXiv 2612.17334, 2026 | https://arxiv.org/abs/2612.17334 | ABSTRACT | Lists "Rubik's-cube manipulation" as a zero-shot task; not a cube-mechanics paper. |
| S11 | manip-rubiks (GitHub repository) | `vctr-dng` (real name not given) | created 2026-11-15, last push 2026-11-24, Apache-2.0 | https://github.com/vctr-dng/manip-rubiks | FULL (README; GitHub API) | `FACT`: MuJoCo 2×2×2 with core plus eight 25 mm box cubies, "each on a ball joint at the cube centre"; 0.4 mm gaps; contact blocks all but layer rotations; sharp edges, no detents; Sharpa Wave hand; PPO with privileged critic. Concurrent, architecturally similar; much less validated. |
| S12 | mujoco_cube (GitHub repository) | K. Zakka | 2023–, Apache-2.0 | https://github.com/kevinzakka/mujoco_cube | FULL (README, XML re-checked) | `FACT`: six `general` actuators on centre hinges (`ctrlrange` ±0.05); cubelet 1.9 cm with 1.425 mm chamfer (same as OpenAI). Still as the draft describes. |
| S13 | `model/cube` in the MuJoCo repository (README, `cube_3x3x3.xml`, commit "Upgrade model/cube/cube_3x3x3.xml with calibrated physics", 2026-11-30) | Google DeepMind (MuJoCo developers); original model by K. Zakka | 2023 (added), upgraded 2026-11-30, Apache-2.0 | https://github.com/google-deepmind/mujoco/tree/main/model/cube | FULL (README, joint and actuator lines of XML, commit log) | `FACT`: 97.1 g, 57 mm; 26 joints (centres hinge, others ball); 6 face motors ±0.45 N·m; 1,054 contact pairs incl. 360 detent pairs; ~0.17 N·m breakaway, ~0.10 N·m kinetic; detent capture ±10°; locking at 35–45°; `timestep=0.002`, `integrator=discrete`. Closest prior model for claim 1; calibration source not stated. |
| S14 | MuJoCo MPC `rubik` task (`task.xml`, `solve.cc`, `cube_3x3x3.xml.patch`, `transition_model.xml.patch`, README) | Google DeepMind | task added Jan 2024 (as `cube`, renamed `rubik` 2024-02-16), Apache-2.0 | https://github.com/google-deepmind/mujoco_mpc/tree/main/mjpc/tasks/rubik | FULL (source files) | `FACT`: patch deletes the six face motors and adds a free joint; Shadow Hand from Menagerie; sampling-based MPC with face-angle residuals; solve tolerance 0.085 rad; scramble written into `qpos` from an actuated transition model. `INFERENCE`: in Solve mode the face turns can only come from hand contact. Prior contact-driven robot turn in MuJoCo; uses privileged cube state. No published validation. |
| S15 | Solving Rubik's Cube with Bimanual Robot Hands (project page) | not stated on the page (site `seongminjung.github.io`) | undated (2025 project folder) | https://seongminjung.github.io/projects/2025-2/detail.html | FULL (page) | `FACT`: Isaac Lab + LeRobot; Unitree G1 with Inspire hands; cube asset "simplified to reduce collision overhead"; ~120 teleoperated episodes, GR00T N1.5; peak 60 % success. Bimanual cube rotation in simulation exists in student work; cube mechanics not described. |
| S16 | RoboARC: Physical Puzzles for Robotic Manipulation under Spatial Constraints | Q. Wang, J. Lyu, P. Zhang, et al. (12 authors) | arXiv 2611.33390, 2026 | https://arxiv.org/abs/2611.33390 | ABSTRACT | MuJoCo benchmark of 90 physical-puzzle tasks with physics-based graders; no twisty puzzle. Positioning for "puzzle benchmarks in MuJoCo". |
| S17 | ManipulationNet: An Infrastructure for Benchmarking Real-World Robot Manipulation with Physical Skill Challenges and Embodied Multimodal Reasoning | Y. Chen, K. Kimble, E. H. Adelson, et al. (23 authors) | arXiv 2603.04363, 2026 | https://arxiv.org/abs/2603.04363 | ABSTRACT | Real-world distributed benchmark; cites Yang 2020; no cube task, no pre-registration in abstract. |
| S18 | Computational design of twisty joints and puzzles | T. Sun, C. Zheng | ACM Trans. Graph. 34(4):1–11, 2015 (SIGGRAPH) | doi:10.1145/2766961 | META (Crossref, project BibTeX) | Twisty-puzzle mechanism design (non-blocking joints, SO(3) subgroups). Optional background for the mechanism. |
| S19 | SAPIEN: A SimulAted Part-based Interactive ENvironment | F. Xiang, Y. Qin, K. Mo, et al. (14 authors) | arXiv 2003.08515, 2020 (CVPR 2020 venue not verified: CVF page returned 403) | https://arxiv.org/abs/2003.08515 | ABSTRACT | Articulated-object simulation (PartNet-Mobility); joints imposed by the asset. |
| S20 | DexArt: Benchmarking Generalizable Dexterous Manipulation with Articulated Objects | C. Bao, H. Xu, Y. Qin, X. Wang | CVPR 2023 (per arXiv comments); arXiv 2305.05706 | https://arxiv.org/abs/2305.05706 | ABSTRACT | Articulated-object benchmark with multi-finger hands; generalisation focus. |
| S21 | ManiSkill3: GPU Parallelized Robotics Simulation and Rendering for Generalizable Embodied AI | S. Tao, F. Xiang, A. Shukla, Y. Qin, X. Hinrichsen, et al. (23 authors) | arXiv 2410.00425 (v2 2025) | https://arxiv.org/abs/2410.00425 | ABSTRACT | GPU simulator for contact-rich manipulation; throughput focus. |
| S22 | Towards Human-Level Bimanual Dexterous Manipulation with Reinforcement Learning | Y. Chen, T. Wu, S. Wang, et al. (11 authors) | arXiv 2206.08686, 2022 | https://arxiv.org/abs/2206.08686 | ABSTRACT | Bi-DexHands (Isaac Gym) bimanual benchmark, incl. bottle opening. |
| S23 | Factory: Fast Contact for Robotic Assembly | Y. Narang, K. Storey, I. Akinola, M. Macklin, P. Reist, L. Wawrzyniak, Y. Guo, A. Moravanszky, G. State, M. Lu, A. Handa, D. Fox | RSS 2022 | doi:10.15607/RSS.2022.XVIII.035 | ABSTRACT (RSS page) | Contact-rich assembly simulation at speed; the standard citation for contact-rich simulation. |
| S24 | Twisting Lids Off with Two Hands | T. Lin, Z.-H. Yin, H. Qi, P. Abbeel, J. Malik | Proc. 8th CoRL (2024), PMLR 270:5220–5235 (published 2025) | https://proceedings.mlr.press/v270/lin25c.html ; arXiv 2403.02338 | FULL (HTML simulation section) + META | `FACT`: Isaac Gym; lid on "a continuous revolute joint"; a brake link "artificially generates frictional forces"; twist driven by finger contact. Closest bimanual contact-twisting precedent; equivalent joint plus artificial friction. |
| S25 | On the use of simulation in robotics: Opportunities, challenges, and suggestions for moving forward | H. Choi, C. Crump, C. Duriez, A. Elmquist, G. Hager, D. Han, F. Hearl, J. Hodgins, A. Jain, F. Leve, C. Li, F. Meier, D. Negrut, L. Righetti, A. Rodriguez, J. Tan, J. Trinkle | PNAS 118(1):e1907856118, 2021 | doi:10.1073/pnas.1907856118 | FULL (PMC text, targeted reading) | `FACT`: "well-validated computer simulation can provide a virtual proving ground"; calls to "identify new ways in which models can be validated"; gaming engines "emphasize plausibility rather than accuracy". Motivation citation for claim 3. |
| S26 | Validating Robotics Simulators on Real-World Impacts | B. Acosta, W. Yang, M. Posa | IEEE RA-L 7(3):6471–6478, 2022 | doi:10.1109/LRA.2022.3174367 | ABSTRACT + META | Real-data validation of Drake, MuJoCo, Bullet contact; inelastic impacts captured, elastic not. Example of simulator validation against reality (which this paper does not do). |
| S27 | Contact Models in Robotics: A Comparative Analysis | Q. Le Lidec, W. Jallet, L. Montaut, I. Laptev, C. Schmid, J. Carpentier | IEEE T-RO 40:3716–3733, 2024 | doi:10.1109/TRO.2024.3434208 | ABSTRACT + META | Physical relaxations in simulators' contact models can "severely widen the reality gap"; supports stating NoSlip and soft contact as numerical choices. |
| S28 | When the Simulator Fails, Not the Policy: Auditing Contact Artifacts in Simulated Robot Benchmarks | A. Zhou, J. Wu, X. Zhou, Y. Huo, H. Gao, D. Zhu, Z. Zhang, Y. Chen | arXiv 2610.41857 (v2 22 Nov 2026) | https://arxiv.org/abs/2610.41857 | ABSTRACT | Per-step logging, bit-exact replay, one-parameter reruns; false PhysX contacts ejected objects; repaired engine ranking matches real robot. Nearest work to the defect case study and self-checks. |
| S29 | A Study on the Challenges of Using Robotics Simulators for Testing | A. Afzal, D. S. Katz, C. Le Goues, C. S. Timperley | arXiv 2004.07368, 2020 | https://arxiv.org/abs/2004.07368 | ABSTRACT | Survey of 82 developers; 85 % use simulation for testing; reproducibility among 10 challenges. |
| S30 | Runtime Failure Hunting for Physics Engine Based Software Systems: How Far Can We Go? | S. Li, Q. Chen, X. Ren, M. R. Lyu | arXiv 2507.22099, 2025 | https://arxiv.org/abs/2507.22099 | ABSTRACT | Taxonomy and dataset (PhysiXFails) of physics failures; most tools target crashes, not silent physics errors. |
| S31 | Assessing Credibility of Computational Modeling through Verification and Validation: Application to Medical Devices (ASME V&V 40-2018) | ASME | 2018 (stabilized maintenance) | https://www.asme.org/codes-standards/find-codes-standards/assessing-credibility-of-computational-modeling-through-verification-and-validation-application-to-medical-devices | ABSTRACT (official page) | Risk-informed credibility; does not prescribe step-by-step methods. Background for claim 3. |
| S32 | NASA-STD-7009 Standard for Models and Simulations (Version B) | NASA | document date 2024-03-05, active | https://standards.nasa.gov/node/263 | META + scope (official page) | Requirements for M&S credibility at NASA. Background for claim 3. |
| S33 | The Surprising Creativity of Digital Evolution: A Collection of Anecdotes from the Evolutionary Computation and Artificial Life Research Communities | J. Lehman, J. Clune, D. Misevic, C. Adami, L. Altenberg, et al. (53 authors) | arXiv 1803.03453, 2018 (v4 2019) | https://arxiv.org/abs/1803.03453 | ABSTRACT | Optimisers subvert designers' intentions and "expose unrecognized bugs"; motivates the "honest simulation" rule. |
| S34 | Robot Learning as an Empirical Science: Best Practices for Policy Evaluation | H. Kress-Gazit, K. Hashimoto, N. Kuppuswamy, P. Shah, P. Horgan, G. Richardson, S. Feng, B. Burchfiel | arXiv 2409.09491, 2024 | https://arxiv.org/abs/2409.09491 | FULL (HTML, targeted reading) | `FACT`: recommends "Defining detailed success criteria ahead of time", blind A/B testing, statistical analysis, failure-mode reporting; does not mention pre-registration. Closest robotics evaluation-practice paper. |
| S35 | Deep Reinforcement Learning at the Edge of the Statistical Precipice | R. Agarwal, M. Schwarzer, P. S. Castro, A. Courville, M. G. Bellemare | NeurIPS 2021 (Outstanding Paper, per arXiv); arXiv 2108.13264 | https://arxiv.org/abs/2108.13264 | ABSTRACT | Few-run RL results need interval estimates. Relevant to the single-seed RL pilots. |
| S36 | Volume 181: NeurIPS 2021 Workshop on Pre-registration in Machine Learning | eds. S. Albanie, J. F. Henriques, L. Bertinetto, A. Hernández-García, H. Doughty, G. Varol | PMLR 181, 2022 | https://proceedings.mlr.press/v181/ | META | Pre-registration as a publication model in ML. Precedent for claim 3. |
| S37 | A Systematic Review on Reproducibility in Child-Robot Interaction | M. Spitale, R. Stower, E. Yadollahi, M. T. Parreira, N. I. Abbasi, I. Leite, H. Gunes | arXiv 2309.01822, 2023 | https://arxiv.org/abs/2309.01822 | FULL (PDF text) | `FACT`: "Only 3.38% of the 296 manuscripts ... reported that they pre-registered their works." The only robotics pre-registration rate found. |
| S39 | Separating Decision Time from Decision Quality in the Real-Time Gap of Distilled Deciders: Evidence from a Game and a Conveyor Simulator | C. Shin, J. Lee, K. Jeong, W. Kwon | arXiv 2610.04810, 2026 | https://arxiv.org/abs/2610.04810 | ABSTRACT (search snippet also showed hashed pre-registration and disjoint seed ranges; not read in full) | "three preregistered studies" in simulation. Pre-registered simulation studies are appearing in 2026. |
| S40 | Pre-registration post, "Bijou research log" | "Fontaine" (blog) | 2026-08-11 (amended 2026-08-12) | https://mcobzarenco-fontaine-blog.static.hf.space/posts/2026-08-11-prereg-sim-policy-eval-100seeds.html | FULL (page) | `FACT`: a pre-registered SO-101 policy evaluation in MuJoCo 3.11.0 on seeds 0–99, paired across arms, with validity gates. Informal precedent for pre-registered simulated robot evaluation. Not citable in a paper (blog). |
| S41 | Can large language models provide useful feedback on research papers? A large-scale empirical analysis | W. Liang, Y. Zhang, H. Cao, B. Wang, D. Ding, X. Yang, K. Vodrahalli, S. He, D. Smith, Y. Yin, D. McFarland, J. Zou | arXiv 2310.01783, 2023 | https://arxiv.org/abs/2310.01783 | ABSTRACT | GPT-4 overlap with human review points 30.85 % (Nature) and 39.23 % (ICLR), similar to human–human overlap. LLM reviewing of papers (not code). |
| S42 | The AI Scientist: Towards Fully Automated Open-Ended Scientific Discovery | C. Lu, C. Lu, R. T. Lange, J. Foerster, J. Clune, D. Ha | arXiv 2408.06292, 2024 | https://arxiv.org/abs/2408.06292 | ABSTRACT | Automated LLM reviewer with self-reported "near-human performance". |
| S43 | The Story is Not the Science: Execution-Grounded Evaluation of Mechanistic Interpretability Research | X. Bai, A. Baumgartner, H. Sun, A. Holtzman, C. Tan | arXiv 2602.18458, 2026 | https://arxiv.org/abs/2602.18458 | ABSTRACT | LLM agent reviewing code and data: >80 % agreement with humans; 51 issues humans missed. Closest precedent for LLM review of research code. |
| S44 | CORE-Bench: Fostering the Credibility of Published Research Through a Computational Reproducibility Agent Benchmark | Z. S. Siegel, S. Kapoor, N. Nadgir, B. Stroebl, A. Narayanan | arXiv 2409.11363 (v2 2026) | https://arxiv.org/abs/2409.11363 | ABSTRACT | 270 tasks from 90 papers; best agent 21 % on hardest tasks. |
| S45 | When AI Co-Scientists Fail: SPOT-a Benchmark for Automated Verification of Scientific Research | G. Son, J. Hong, H. Fan, H. Nam, H. Ko, S. Lim, J. Song, J. Choi, G. Paulo, Y. Yu, S. Biderman | arXiv 2505.11855, 2025 | https://arxiv.org/abs/2505.11855 | ABSTRACT | Best model 21.1 % recall, 6.1 % precision on 91 real errors; poor run-to-run consistency. Caution for lesson (iii). |
| S46 | Exploring the use of AI authors and reviewers at Agents4Science | F. Bianchi, O. Queen, N. Thakkar, E. Sun, J. Zou | arXiv 2511.15534, 2025 | https://arxiv.org/abs/2511.15534 | ABSTRACT | A conference with AI agents as first-round reviewers. Context only. |
| S47 | Residual Reinforcement Learning for Robot Control | T. Johannink, S. Bahl, A. Nair, J. Luo, A. Kumar, M. Loskyll, J. A. Ojea, E. Solowjow, S. Levine | IEEE ICRA 2019, pp. 6023–6029 | doi:10.1109/ICRA.2019.8794127 ; arXiv 1812.03201 | ABSTRACT + META | Residual RL on a conventional controller; method citation for Sec. IX. |
| S48 | Residual Policy Learning | T. Silver, K. Allen, J. Tenenbaum, L. Kaelbling | arXiv 1812.06298, 2018 | https://arxiv.org/abs/1812.06298 | ABSTRACT | Residual on non-differentiable controllers; reports consistent improvement in MuJoCo tasks (contrast with this paper's negative result). |
| S49 | Asymmetric Actor Critic for Image-Based Robot Learning | L. Pinto, M. Andrychowicz, P. Welinder, W. Zaremba, P. Abbeel | arXiv 1710.06542, 2017 | https://arxiv.org/abs/1710.06542 | ABSTRACT | Critic with full simulator state, actor without; method citation. |
| S50 | Soft Actor-Critic: Off-Policy Maximum Entropy Deep Reinforcement Learning with a Stochastic Actor | T. Haarnoja, A. Zhou, P. Abbeel, S. Levine | arXiv 1801.01290 (ICML 2018 per comments) | https://arxiv.org/abs/1801.01290 | META | Method citation for SAC. |

Also opened and found not relevant (no claim depends on them): Hurova et al., arXiv 2511.21264 (bimanual MPPI, no cube);
Škerlj et al., arXiv 2602.02269 (multi-Franka ROS2, no cube); Chalise et al., arXiv 2508.12469 (stepper-motor solver,
found by search only); an RPI graphics course report (Rube Goldberg machines, not a cube).

**Venues and policies (V-numbers).** All FULL (official page read on 2026-12-18).

| ID | Page | URL | What it establishes |
|---|---|---|---|
| V1 | ICRA 2027 Call for Papers | https://2027.ieee-icra.org/announcements/call-for-technical-papers/ | Paper deadline Sep 16, 2026 (extended; the intro text still says Sep 15); notification Jan 31, 2027. |
| V2 | ICRA 2027 Contribute page | https://2027.ieee-icra.org/contribute/ | Workshop full proposals were due Nov 2, 2026, acceptance Jan 31, 2027; no late-breaking track listed. |
| V3 | ICRA 2027 home | https://2027.ieee-icra.org/ | May 24–28, 2027, COEX, Seoul. |
| V4 | IROS 2027 home | https://2027.ieee-iros.org/ | Sep 27–Oct 1, 2027, Fortezza da Basso, Florence; deadline and page limit not yet posted. |
| V5 | IEEE RAS event: IROS 2027 paper deadline | https://www.ieee-ras.org/event/call-for-papers-paper-submission-deadline-iros-2027-ieee-rsj-international-conference-on-intelligent-robots-and-systems-iros-27403-0/ | Paper submission deadline Mar 1, 2027. |
| V6 | IEEE RAS deadlines list; PaperPlaza | https://www.ieee-ras.org/events/category/important-dates/deadlines/ ; https://ras.papercept.net | IROS and CASE 2027 Mar 1, 2027; ERAS and AIM Mar 2, 2027; PaperPlaza lists IROS 2027 as Sep 25–30 (conflicts with V4/V5 by days; trust the IROS site); IROS submission links "available soon". |
| V7 | IEEE RAS event: ERAS 2027 | https://www.ieee-ras.org/event/deadlines-paper-submission-deadline-eras-2027-ieee-engineering-reliable-autonomous-systems-eras-30529-0/ | 2027 IEEE Engineering Reliable Autonomous Systems, Halifax, Jul 19–20, 2027; deadline Mar 2, 2027; site https://2027.ieee-eras.org (not opened). |
| V8 | RSS 2027 Call for Papers | https://roboticsconference.org/information/cfp/ | Athens, Jul 6–11, 2027; mandatory Stage-1 extended abstract was due Dec 4, 2026 (passed). |
| V9 | CoRL 2026 instructions; corl.org | https://2026.corl.org/contributions/instruction-for-authors ; https://www.corl.org/ | CoRL 2026 deadline was May 28, 2026, 8 pages, double-blind; no CoRL 2027 information posted. |
| V10 | RA-L page (IEEE RAS) | https://www.ieee-ras.org/publications/ra-l | Rolling submission; 6 pages + up to 2 paid; decision within 6 months, ~4 months average to publication; double-anonymous; transfer windows by acceptance date: ICRA 2027 closed Dec 31, 2026; IROS 2027 and CASE 2027 Aug 1, 2026–Apr 30, 2027; Humanoids 2027 to Jun 30, 2027. |
| V11 | RAM Reproducible Articles | https://www.ieee-ras.org/publications/ram/information-for-authors-ram/reproducible-articles-r-articles-short-replication-articles-r-articles-reply-articles | R-article: magazine article + supplement + code/data repository (Code Ocean recommended for simulation code); extra code-consistency check. |
| V12 | arXiv endorsement policy; blog post 2026-01-21 | https://info.arxiv.org/help/endorsement.html ; https://blog.arxiv.org/2026/01/21/attention-authors-updated-endorsement-policy/ | Since Jan 21, 2026 an institutional email alone no longer endorses a new author; otherwise "personal endorsement directly from an established arXiv author in the same endorsement domain" is required. |
| V13 | IEEE Author Guidelines for AI-Generated Text | https://open.ieee.org/author-guidelines-for-artificial-intelligence-ai-generated-text/ | Disclose AI-generated content in the acknowledgments: name the system, the sections, and the level of use; editing/grammar exempt (disclosure recommended). |
| V14 | arXiv category taxonomy | https://arxiv.org/category_taxonomy | cs.RO = ACM I.2.9; cs.SE covers "testing and debugging"; cs.LG for applications of ML. |

**Count:** 49 literature sources verified (S1–S50; S38 is unused), plus 14 venue/policy pages (V1–V14), 63 in all.
4 further pages were opened and judged not relevant.

---

## 3. Suggested related-work rewrite and new BibTeX entries (`PROPOSAL`)

### 3.1 Replacement paragraphs for Section II

> **Robot cube solving.** OpenAI solved a real Rubik's cube with a Shadow hand using policies trained in simulation with
> automatic domain randomization~\cite{akkaya2019rubiks}; Li et al.\ solved a simulated $2\times2\times2$ cube with a
> simulated Shadow hand~\cite{li2019learning}. Recent work turns real cubes with a dexterous hand~\cite{liang2026fingr},
> a quadruped's feet~\cite{amiet2026giant} and LLM-generated arm programs~\cite{fan2025autorubikai}. Closest to our
> setting, Yang et al.\ solved a real cube with the two parallel-jaw grippers of a PR2, one gripper holding two layers
> while the other turns the third, and showed that pre-touch sensing before each regrasp prevents the accumulation of
> errors~\cite{yang2017pretouch}; they later proposed the cube as a manipulation benchmark~\cite{yang2020benchmarking}.
> We use the same grasp split, in simulation.
>
> **Simulated cubes.** Contact-driven simulated cubes are not new. OpenAI's MuJoCo cube consists of 26 convex cubelets
> whose faces are moved by contact and friction, with each centre on a hinge joint~\cite{akkaya2019rubiks,robogym2020};
> the MuJoCo MPC Rubik task removes the face motors from a public $3\times3\times3$ model so that a simulated hand turns
> faces by contact, with face angles in the controller's cost~\cite{mjpc_rubik}; and the $3\times3\times3$ model shipped with MuJoCo
> was recently given calibrated inertia, contact detents and seam stops while keeping centre hinges and face
> motors~\cite{mujoco2026cube,zakka2023mujococube}. Amiet et al.\ train a quadruped to turn a giant cube modelled with
> passive revolute joints and measured joint friction~\cite{amiet2026giant}, and bimanual lid twisting has been learned
> on a revolute joint with an artificial brake~\cite{lin2024twisting}. Our model differs in three ways: no joint defines a
> layer axis (all 26 cubies, centres included, sit on ball joints to a free core), detents come from a modelled magnet
> force law with a per-step check that it acts, and its regime of validity was established in a pre-registered battery,
> including the configurations in which it fails.
>
> **Simulation credibility and evaluation practice.** Simulators favour plausibility over accuracy, and calls to validate
> them are long-standing~\cite{choi2021simulation}; contact relaxations in common engines can widen the reality
> gap~\cite{lelidec2024contact}, and real-data validation of contact simulation remains rare and
> partial~\cite{acosta2022validating}. Simulated benchmarks can fail silently through contact artefacts that only per-step
> auditing reveals~\cite{zhou2026simuguard}. Credibility frameworks for computational models exist in other
> fields~\cite{asme2018vv40,nasa2024std7009}. In robot learning, recommended practice includes defining success criteria
> in advance, blind comparisons and statistical reporting~\cite{kressgazit2024empirical,agarwal2021precipice};
> pre-registration has been piloted in machine learning~\cite{albanie2022prereg} but is rare in robotics (3.38\,\% of
> child--robot interaction studies in one review~\cite{spitale2023reproducibility}). LLM agents are now used to review
> papers and code~\cite{liang2023llmfeedback,bai2026mechevalagent}, but their recall on real errors is
> low~\cite{son2025spot}. We apply these practices together to one simulated object and report what they caught.

`INFERENCE`: the residual-RL section (Sec. IX) should cite `johannink2019residual`, `silver2018residual`,
`pinto2017asymmetric` and `haarnoja2018sac` where the method is introduced.

### 3.2 BibTeX (IEEEtran-compatible; every field below was verified on 2026-12-18)

Corrections to existing entries:

```bibtex
@inproceedings{yang2017pretouch,
  author    = {Yang, Boling and Lancaster, Patrick and Smith, Joshua R.},
  title     = {Pre-touch Sensing for Sequential Manipulation},
  booktitle = {Proc. IEEE Int. Conf. Robotics and Automation (ICRA)},
  pages     = {5088--5095},
  year      = {2017},
  doi       = {10.1109/ICRA.2017.7989594}
}

@inproceedings{li2019learning,
  author    = {Li, Tingguang and Xi, Weitao and Fang, Meng and Xu, Jia and Meng, Max Q.-H.},
  title     = {Learning to Solve a {Rubik's} Cube with a Dexterous Hand},
  booktitle = {Proc. IEEE Int. Conf. Robotics and Biomimetics (ROBIO)},
  pages     = {1387--1393},
  year      = {2019},
  doi       = {10.1109/ROBIO49542.2019.8961560}
}
```

New entries:

```bibtex
@misc{robogym2020,
  author       = {{OpenAI}},
  title        = {{Robogym}},
  howpublished = {\url{https://github.com/openai/robogym}},
  note         = {MIT licence; accessed 2026-12-18},
  year         = {2020}
}

@misc{mujoco2026cube,
  author       = {{Google DeepMind}},
  title        = {{MuJoCo} model collection: $3\times3\times3$ cube (\texttt{model/cube/cube\_3x3x3.xml})},
  howpublished = {\url{https://github.com/google-deepmind/mujoco/tree/main/model/cube}},
  note         = {Upgraded with calibrated physics on 2026-11-30; Apache-2.0; accessed 2026-12-18},
  year         = {2026}
}

@misc{mjpc_rubik,
  author       = {{Google DeepMind}},
  title        = {{MuJoCo MPC}: Rubik's cube task (\texttt{mjpc/tasks/rubik})},
  howpublished = {\url{https://github.com/google-deepmind/mujoco_mpc/tree/main/mjpc/tasks/rubik}},
  note         = {Apache-2.0; accessed 2026-12-18},
  year         = {2024}
}

@misc{amiet2026giant,
  author       = {Amiet, Lukas and S{\'a}nchez-Blanco Repgen, Gabriel and Mittal, Mayank and Klemm, Victor and
                  Cramariuc, Andrei and Hutter, Marco and Cadena, Cesar},
  title        = {Solving a Giant {Rubik's} Cube with a Quadruped Robot},
  howpublished = {arXiv:2610.24610},
  year         = {2026}
}

@misc{liang2026fingr,
  author       = {Liang, Yutong and Peng, Quanquan and Kim, Matthew and Wang, Xiaolong},
  title        = {{FINGR}: Learning Dexterous Hand Control for Real-World {Rubik's} Cube Solving},
  howpublished = {arXiv:2609.33973},
  year         = {2026}
}

@misc{fan2025autorubikai,
  author       = {Fan, Chongshan and Yuan, Shenghai},
  title        = {Structured Task Solving via Modular Embodied Intelligence: A Case Study on {Rubik's} Cube},
  howpublished = {arXiv:2507.05607},
  year         = {2025}
}

@inproceedings{lin2024twisting,
  author    = {Lin, Toru and Yin, Zhao-Heng and Qi, Haozhi and Abbeel, Pieter and Malik, Jitendra},
  title     = {Twisting Lids Off with Two Hands},
  booktitle = {Proc. 8th Conf. Robot Learning (CoRL)},
  series    = {Proc. Mach. Learn. Res.},
  volume    = {270},
  pages     = {5220--5235},
  year      = {2025}
}

@article{choi2021simulation,
  author  = {Choi, HeeSun and Crump, Cindy and Duriez, Christian and Elmquist, Asher and Hager, Gregory and
             Han, David and Hearl, Frank and Hodgins, Jessica and Jain, Abhinandan and Leve, Frederick and
             Li, Chen and Meier, Franziska and Negrut, Dan and Righetti, Ludovic and Rodriguez, Alberto and
             Tan, Jie and Trinkle, Jeff},
  title   = {On the use of simulation in robotics: Opportunities, challenges, and suggestions for moving forward},
  journal = {Proc. Natl. Acad. Sci. USA},
  volume  = {118},
  number  = {1},
  pages   = {e1907856118},
  year    = {2021},
  doi     = {10.1073/pnas.1907856118}
}

@article{acosta2022validating,
  author  = {Acosta, Brian and Yang, William and Posa, Michael},
  title   = {Validating Robotics Simulators on Real-World Impacts},
  journal = {IEEE Robotics and Automation Letters},
  volume  = {7},
  number  = {3},
  pages   = {6471--6478},
  year    = {2022},
  doi     = {10.1109/LRA.2022.3174367}
}

@article{lelidec2024contact,
  author  = {Le Lidec, Quentin and Jallet, Wilson and Montaut, Louis and Laptev, Ivan and Schmid, Cordelia and
             Carpentier, Justin},
  title   = {Contact Models in Robotics: A Comparative Analysis},
  journal = {IEEE Transactions on Robotics},
  volume  = {40},
  pages   = {3716--3733},
  year    = {2024},
  doi     = {10.1109/TRO.2024.3434208}
}

@misc{zhou2026simuguard,
  author       = {Zhou, Alex and Wu, Junhao and Zhou, Xueyang and Huo, Yixiao and Gao, Hongcheng and Zhu, Di and
                  Zhang, Zhenghao and Chen, Yongchao},
  title        = {When the Simulator Fails, Not the Policy: Auditing Contact Artifacts in Simulated Robot Benchmarks},
  howpublished = {arXiv:2610.41857},
  year         = {2026}
}

@inproceedings{narang2022factory,
  author    = {Narang, Yashraj and Storey, Kier and Akinola, Iretiayo and Macklin, Miles and Reist, Philipp and
               Wawrzyniak, Lukasz and Guo, Yunrong and Moravanszky, Adam and State, Gavriel and Lu, Michelle and
               Handa, Ankur and Fox, Dieter},
  title     = {Factory: Fast Contact for Robotic Assembly},
  booktitle = {Proc. Robotics: Science and Systems (RSS)},
  year      = {2022},
  doi       = {10.15607/RSS.2022.XVIII.035}
}

@misc{asme2018vv40,
  author       = {{ASME}},
  title        = {Assessing Credibility of Computational Modeling through Verification and Validation:
                  Application to Medical Devices},
  howpublished = {ASME V\&V 40-2018},
  year         = {2018}
}

@misc{nasa2024std7009,
  author       = {{NASA}},
  title        = {Standard for Models and Simulations},
  howpublished = {NASA-STD-7009B, \url{https://standards.nasa.gov/node/263}},
  year         = {2024}
}

@misc{kressgazit2024empirical,
  author       = {Kress-Gazit, Hadas and Hashimoto, Kunimatsu and Kuppuswamy, Naveen and Shah, Paarth and
                  Horgan, Phoebe and Richardson, Gordon and Feng, Siyuan and Burchfiel, Benjamin},
  title        = {Robot Learning as an Empirical Science: Best Practices for Policy Evaluation},
  howpublished = {arXiv:2409.09491},
  year         = {2024}
}

@inproceedings{agarwal2021precipice,
  author    = {Agarwal, Rishabh and Schwarzer, Max and Castro, Pablo Samuel and Courville, Aaron and
               Bellemare, Marc G.},
  title     = {Deep Reinforcement Learning at the Edge of the Statistical Precipice},
  booktitle = {Advances in Neural Information Processing Systems (NeurIPS)},
  year      = {2021},
  note      = {arXiv:2108.13264}
}

@misc{albanie2022prereg,
  editor       = {Albanie, Samuel and Henriques, Jo{\~a}o F. and Bertinetto, Luca and Hern{\'a}ndez-Garc{\'i}a, Alex and
                  Doughty, Hazel and Varol, G{\"u}l},
  title        = {{NeurIPS} 2021 Workshop on Pre-registration in Machine Learning},
  howpublished = {Proc. Mach. Learn. Res., vol. 181},
  year         = {2022}
}

@misc{spitale2023reproducibility,
  author       = {Spitale, Micol and Stower, Rebecca and Yadollahi, Elmira and Parreira, Maria Teresa and
                  Abbasi, Nida Itrat and Leite, Iolanda and Gunes, Hatice},
  title        = {A Systematic Review on Reproducibility in Child-Robot Interaction},
  howpublished = {arXiv:2309.01822},
  year         = {2023}
}

@misc{liang2023llmfeedback,
  author       = {Liang, Weixin and Zhang, Yuhui and Cao, Hancheng and Wang, Binglu and Ding, Daisy and Yang, Xinyu and
                  Vodrahalli, Kailas and He, Siyu and Smith, Daniel and Yin, Yian and McFarland, Daniel and Zou, James},
  title        = {Can large language models provide useful feedback on research papers? {A} large-scale empirical analysis},
  howpublished = {arXiv:2310.01783},
  year         = {2023}
}

@misc{bai2026mechevalagent,
  author       = {Bai, Xiaoyan and Baumgartner, Alexander and Sun, Haojia and Holtzman, Ari and Tan, Chenhao},
  title        = {The Story is Not the Science: Execution-Grounded Evaluation of Mechanistic Interpretability Research},
  howpublished = {arXiv:2602.18458},
  year         = {2026}
}

@misc{son2025spot,
  author       = {Son, Guijin and Hong, Jiwoo and Fan, Honglu and Nam, Heejeong and Ko, Hyunwoo and Lim, Seungwon and
                  Song, Jinyeop and Choi, Jinha and Paulo, Gon{\c{c}}alo and Yu, Youngjae and Biderman, Stella},
  title        = {When {AI} Co-Scientists Fail: {SPOT}-a Benchmark for Automated Verification of Scientific Research},
  howpublished = {arXiv:2505.11855},
  year         = {2025}
}

@inproceedings{johannink2019residual,
  author    = {Johannink, Tobias and Bahl, Shikhar and Nair, Ashvin and Luo, Jianlan and Kumar, Avinash and
               Loskyll, Matthias and Ojea, Juan Aparicio and Solowjow, Eugen and Levine, Sergey},
  title     = {Residual Reinforcement Learning for Robot Control},
  booktitle = {Proc. IEEE Int. Conf. Robotics and Automation (ICRA)},
  pages     = {6023--6029},
  year      = {2019},
  doi       = {10.1109/ICRA.2019.8794127}
}

@misc{silver2018residual,
  author       = {Silver, Tom and Allen, Kelsey and Tenenbaum, Josh and Kaelbling, Leslie},
  title        = {Residual Policy Learning},
  howpublished = {arXiv:1812.06298},
  year         = {2018}
}

@misc{pinto2017asymmetric,
  author       = {Pinto, Lerrel and Andrychowicz, Marcin and Welinder, Peter and Zaremba, Wojciech and Abbeel, Pieter},
  title        = {Asymmetric Actor Critic for Image-Based Robot Learning},
  howpublished = {arXiv:1710.06542},
  year         = {2017}
}

@misc{haarnoja2018sac,
  author       = {Haarnoja, Tuomas and Zhou, Aurick and Abbeel, Pieter and Levine, Sergey},
  title        = {Soft Actor-Critic: Off-Policy Maximum Entropy Deep Reinforcement Learning with a Stochastic Actor},
  howpublished = {arXiv:1801.01290},
  year         = {2018}
}
```

Optional (cite only if the text uses them): `afzal2020simulators` (arXiv:2004.07368), `li2025physixfails`
(arXiv:2507.22099), `lehman2018creativity` (arXiv:1803.03453), `sun2015twisty` (ACM TOG 34(4):1–11,
doi:10.1145/2766961), `manip_rubiks2026` (GitHub, author `vctr-dng`), `siegel2024corebench` (arXiv:2409.11363),
`chen2022bidexhands` (arXiv:2206.08686), `xiang2020sapien` (arXiv:2003.08515). All fields as in the Section 2 table.

Note on `zakka2023mujococube`: keep it, but cite it together with `mujoco2026cube`, because the version most readers will
open (the one inside MuJoCo) is no longer the actuated-only model.

---

## 4. Venue recommendation (deadlines from official pages, 2026-12-18)

| Venue | Status / deadline | Format | Fit (`INFERENCE`) |
|---|---|---|---|
| **IEEE RA-L** [V10] | Rolling. Presentation transfer depends on acceptance date: IROS 2027 if accepted Aug 1, 2026–Apr 30, 2027; Humanoids 2027 to Jun 30, 2027; ICRA 2027 closed (Dec 31, 2026). | 6 pages + up to 2 paid; double-anonymous; decision within 6 months (average ~4 months to publication). | **Best fit.** Short, self-contained systems-and-evaluation letter; double-anonymous review means the author block must go. Acceptance by Apr 30 for an IROS 2027 slot is possible only with a fast first round; plan for ICRA 2028 instead. |
| **IROS 2027** [V4, V5, V6] | Paper deadline **Mar 1, 2027** (IEEE RAS listing; the IROS site has not posted it yet). Florence, Sep 27–Oct 1, 2027. | Page limit not yet posted (`UNVERIFIED`; IROS has historically used 6 + 2 pages). | **Good fit, fixed date.** The realistic conference target. |
| **ERAS 2027** (IEEE Engineering Reliable Autonomous Systems) [V7] | Deadline **Mar 2, 2027**. Halifax, Jul 19–20, 2027. | Not checked (site not opened). | **Best topical fit for contributions 3–4** (protocol, silent defect, review). Smaller audience. Same content must not go to IROS and ERAS at once; a split (full system paper to IROS/RA-L, protocol/defect paper to ERAS) is possible only if the two papers are genuinely different. |
| IEEE RAM R-article [V11] | Rolling | Magazine article + supplement + code/data (Code Ocean recommended) | Fits the reproducibility emphasis; requires public code and a reproducibility package. Better as a second paper after release. |
| ICRA 2027 [V1–V3] | Main deadline **passed** (Sep 16, 2026). Workshops announced Jan 31, 2027; workshop paper calls not yet posted. Seoul, May 24–28, 2027. | — | A workshop paper (e.g., on benchmarking, simulation, or reproducibility) is possible after Jan 31, 2027. |
| RSS 2027 [V8] | Mandatory Stage-1 abstract **passed** (Dec 4, 2026). | — | Not possible this cycle. |
| CoRL 2027 [V9] | Not announced; CoRL 2026's deadline was May 28, 2026. | 8 pages, double-blind (2026). | Weak fit: the positive results are not learning; the RL result is negative. |
| arXiv [V12, V14] | Anytime | — | Primary **cs.RO**; a cross-list to **cs.SE** suits the testing and defect material. A first-time submitter now needs a **personal endorsement from an established cs.RO author** (since Jan 21, 2026, an institutional email alone no longer suffices). Plan for this before the conference deadline. |

**Recommendation (`PROPOSAL`):** (1) post to arXiv cs.RO once an endorser is found; (2) submit the full paper to
**IROS 2027 by Mar 1, 2027**, or to **RA-L** as soon as it is ready if a journal letter is preferred (RA-L gives an IROS 2027
slot only if accepted by Apr 30, 2027); (3) consider a separate, clearly different short paper on the protocol and the
silent-defect lessons for **ERAS 2027 (Mar 2, 2027)** or an ICRA 2027 workshop. Before any submission: anonymise for
double-anonymous review, add the IEEE AI-use disclosure to the acknowledgments [V13], and fill the reproducibility TODO
(public repository, tag, licence).

---

## 5. Search log (2026-12-18)

Web search (S = standard, E = extended):
1. E: simulated Rubik's cube physics engine contact-driven layer rotation MuJoCo Isaac
2. S: Rubik's cube simulation Isaac Lab OR Isaac Gym dexterous hand face rotation reinforcement learning 2024 2025
3. S: PyBullet Rubik's cube model articulated cubelets robot simulation
4. E: arXiv 2025 Rubik's cube robot manipulation simulation benchmark twisty puzzle
5. S: "Rubik's cube" MuJoCo model github cubelets ball joint contact
6. E: Rubik's cube robot 2026 arXiv dexterous OR bimanual OR humanoid
7. S: in-hand Rubik's cube face rotation learning tactile Allegro OR LEAP hand paper
8. S: "Rubik's cube" robot arm parallel gripper solving 2024 OR 2025 paper IEEE vision layer turn
9. S: Genesis OR Drake OR "MuJoCo Playground" OR ManiSkill "Rubik's cube" environment simulation layer twist
10. S: vctr-dng manip-rubiks github MuJoCo 2x2 cube tactile
11. S: preregistration robotics research human-robot interaction paper transparency registered reports
12. S: "Robot Learning as an Empirical Science" best practices policy evaluation arXiv
13. S: pre-registration in machine learning research NeurIPS workshop preregistration experiments paper
14. S: Agarwal "Deep Reinforcement Learning at the Edge of the Statistical Precipice" NeurIPS 2021 arXiv
15. S: Choi "On the use of simulation in robotics ..." PNAS 2021
16. S: Acosta "Validating Robotics Simulators on Real-World Impacts" RA-L 2022 arXiv
17. S: Le Lidec "Contact Models in Robotics: a Comparative Analysis" T-RO arXiv
18. S: Narang "Factory: Fast Contact for Robotic Assembly" RSS 2022 arXiv
19. S: articulated object manipulation benchmark simulation SAPIEN PartNet-Mobility DexArt ManiSkill3
20. S: LLM agents as reviewers of research code reproducibility AI reviewer scientific papers evaluation 2025
21. S: Agents4Science 2025 conference AI reviewers ...; AAAI-26 AI-assisted peer review pilot (AAAI part: no result)
22. S: NASA-STD-7009B standard for models and simulations official page
23. S: Afzal "A Study on Challenges of Testing Robotic Systems" OR "Simulation for Robotics Test Automation ..." ICST
24. S: "Twisting Lids Off with Two Hands" arXiv CoRL 2024
25. S: empirical study of bugs in robotics simulation software physics engine silent bugs reinforcement learning environments
26. E: "pre-registered" robot manipulation evaluation hypotheses arXiv 2025 2026 robot learning (no hit)
27. S: preregistration simulation study robotics "preregistered" sim evaluation held-out seeds frozen protocol reinforcement learning
28. S: ICRA 2027 paper submission deadline official site
29. S: IROS 2027 call for papers submission deadline
30. S: iros2027 official website Florence call for papers deadline March 2027
31. S: ERAS 2027 IEEE Engineering Reliable Autonomous Systems conference call for papers
32. S: CoRL 2027 Conference on Robot Learning 2027 dates location submission deadline
33. S: RSS 2027 Robotics: Science and Systems 2027 paper deadline
34. S: IEEE author guidelines artificial intelligence generated text disclosure acknowledgments policy
35. S: magnetic speed cube simulation magnets detent model physics Rubik's cube turning torque measurement paper (no cube-specific hit)
36. S: Sun Zheng "Computational design of twisty joints and puzzles" SIGGRAPH 2015
37. S: dual-arm robot Rubik's cube simulation Gazebo OR CoppeliaSim OR MuJoCo gripper turn layer (no two-arm sim cube found)
38. S: physically based rigid body simulation of Rubik's cube mechanism interlocking pieces contact simulation paper OR thesis
39. S: SPOT benchmark automated verification of scientific research LLM detect errors in papers arXiv 2025
40. S: IEEE Robotics and Automation Magazine reproducible article R-article code ocean reproducibility badge
41. S: arXiv blog January 2026 updated endorsement policy

arXiv API queries:
- `all:"rubik's cube" AND cat:cs.RO` (sorted by date; 11 results, all reviewed)
- `abs:rubik AND (abs:simulation OR abs:simulator OR abs:MuJoCo OR abs:physics)` (14 results, all reviewed)
- `abs:"magic cube" OR abs:"puzzle cube" OR abs:"twisty puzzle" OR abs:"speedcube"` (18 results; no robot work)

Citation traversal (Semantic Scholar API):
- Citations of Yang et al., RA-L 2020 (doi:10.1109/LRA.2020.2969912): 20 citing papers; cube-related: CubeRobot,
  VisionCube (CVPRW 2025, VLM, not opened), ManipulationNet.
- Citations of Li et al. 2019 (arXiv:1907.11388): 16 citing papers; cube-related: FINGR, two cube-solver journal papers
  (colour recognition, not opened), OpenAI 2019.
- Keyword search `Rubik's cube robot manipulation` (2019–2026): failed, HTTP 429.

GitHub (API and raw files): `google-deepmind/mujoco` (`model/` listing, `model/cube` README, XML, commit history);
`google-deepmind/mujoco_mpc` (`mjpc/tasks/rubik` files, commit history, README); `kevinzakka/mujoco_cube` (README, XML);
`vctr-dng/manip-rubiks` (README, metadata); `openai/robogym` (README, metadata).

Crossref lookups: 10.1145/2766961; 10.1109/LRA.2022.3174367; 10.1109/TRO.2024.3434208; 10.1109/ROBIO49542.2019.8961560;
10.1145/3701716.3717565; 10.1073/pnas.1907856118; bibliographic queries for Yang 2017 (pre-touch), Yang 2020
(benchmark) and Johannink 2019.

Not done (suggested before submission): Google Scholar and IEEE Xplore keyword searches ("Rubik" in ICRA/IROS/RA-L
2023–2026 proceedings); a forward-citation pass over OpenAI 2019 filtered by "simulation" and "cube"; reading the MJPC
Rubik video and the MuJoCo cube changelog for how the "calibrated" torques were obtained.
