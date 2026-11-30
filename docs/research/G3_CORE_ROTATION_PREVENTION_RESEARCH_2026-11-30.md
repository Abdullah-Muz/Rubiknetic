# Preventing unwanted core / held-part rotation while turning one layer (research, 2026-11-30)

**Status:** desk research only. No simulation was run, no repository file other than this one was written, nothing
committed. A subagent compiled it on 2026-11-30 (access date for every web source). Labels: `FACT` (stated by the
cited source or read in the cited code), `INFERENCE` (my reasoning), `PROPOSAL` (a suggestion needing the user's
approval), `UNVERIFIED` (search snippet only). Access levels: FULL (full text or the relevant sections read), SECTIONS
(named sections read through a fetch tool), ABSTRACT, META (bibliographic record only), ON RECORD (verified in an
earlier repo report, not re-read today), PAGE (vendor/patent page read).

**Trigger.** Pilot 2 (P-156) ended at 22/33 vs B0 24/33, 0 B0 failures fixed, 2 broken
(`experiments/G3_env/train/pilot2/analysis_final/summary.md`), i.e. P-155's *stop* branch, which names "a redesign of
what the residual adjusts (e.g. impedance gains)" or accepting B0. Every B0 failure is core rotation > 2° (P-150).
Builds on, and does not repeat: `TURNING_TORQUE_FINDINGS.md`, `CORE_MAGNET_PRACTICE_FINDINGS.md`,
`NOSLIP_AND_CUBE_FRICTION_FINDINGS.md`, `MUJOCO_CONTACT_CREEP_FINDINGS.md`, `CUBE_MECHANISM_FINDINGS.md`,
`G4_BIMANUAL_REGRASP_LITERATURE_2026-11-28.md` (cube-robot survey; its IDs G4-xx are cited, not re-listed).

---

## 0. What the repo says the failure is (`FACT`, read today)

- **What is measured.** `core_rot_deg` is the angle of `R1 R0ᵀ`, the core body's orientation expressed in **arm A's
  base frame** (`two_arm.py` `rel()`, l. 737–740), from move start through the roll-back (l. 849); judged ≤ 2° per move
  (l. 105, 891) and ≤ 2° per trial. It is a 3-D rotation; the per-move axis is available (critic field `rot_vec`,
  `PHASE_3_G3_ENV_SPEC.md` l. 574) but no committed report decomposes it by axis.
- **Cube topology.** Corners and edges carry a **ball joint at the cube centre**, centres one **hinge about their face
  normal** (`m1_model.py` l. 6–10), all children of the free core (1.7 g, I = 2e-8 kg·m², `D17_real_holder_m7/hold.py`
  l. 11–12). M7 uses L0 magnets, which are piece-to-piece only: "Centres and core carry none" (`magnets.py` header;
  L0 vs C52 in DECISION_LOG l. 140). `INFERENCE`: the core's orientation is tied to the cube **only through the six
  centre hinges**; each hinge fixes the core's rotation about the two axes perpendicular to that centre's normal.
- **Holder.** Arm A: joint position servos at the IK grasp pose (stiff), G2 at 20 N (P-97), 30 × 30 mm pads, μ 0.8,
  condim 4, torsional coefficient 0.005 m (`m1_model.py` l. 76–79), covering the D and E rows of two opposite side
  faces (`hold.py` l. 11–14), so each pad presses on one side centre.
- **Turner.** Arm B: Cartesian impedance to the **nominal** grasp pose `p_d` and axis `a_d` (never re-centred on the
  cube after the grip; `two_arm.py` l. 554, 760): K_P 4000 N/m, K_R 50 N·m/rad, plus an integral term "held, not
  zeroed, while gripping" (|I_P| ≤ 25 N, |I_R| ≤ 3 N·m; l. 10–12, 52–53, 555–559). J7 torque law with budget; wrist
  F/T stop at 1 N·m.
- **When and where.** B0 fails 9/33; 8 of 9 on **move 1**; P(fail | earlier moves clean) is 27 % at move 1 and 4 % at
  moves 2–3 (`X1_X4_REPORT.md` §3.2). By misalignment bound: 3–4° 0/6, 4–5° 5/14, 5–6° 4/13 (P-150). In U/U′ failures
  the potential drop sits at P5 j = 40–41, the first 0.1 s of the roll; B0's U2 failures are gradual or not
  localisable (`X1_X4_REPORT.md` §2.4). Under G2's ±1° start draw the maximum was 1.237° (P-143).
- **Observability.** The actor sees arm B's 6-axis F/T (incl. off-axis moments), arm B's pose/axis error vs nominal
  and arm A's joint servo errors, but nothing from arm A's fingers (`PHASE_3_G3_ENV_SPEC.md` §4.1).
- **Parallel work.** Untracked folders `experiments/G3_env/diagnostics/rca_core_rotation/` and `rca_core_physics/`
  (created 2026-11-30 ~12:14) appear to be a root-cause analysis in progress. I did not use their results except one
  exploratory check (§4, flagged).

## 1. Executive summary

1. **Every successful system grounds the counter-torque, and none relies on light friction alone** (`FACT` per
   source, `INFERENCE` as a pattern). Speed robots drive all six centre caps, so the core is held by the other five
   motors (G4-28/29). Two-arm research rigs use **corner-shaped jaws that immobilise one or two layers by form**
   (Warsaw, C04). Industry grounds reaction torque through geometry: anti-rotation ribs in capping (C25) and torque
   reaction arms on nutrunners (C26).
2. **Alignment is treated as a precondition, at about the size of Rubiknetic's start draw.** OpenAI turn a face only
   when "all six are within 0.1 radians" (5.7°), otherwise "align face angles" first (C01). The ANYmal giant cube
   needs ±5° (G4-21). FINGR uses an explicit alignment motion (G4-19). G3's start draw is m ~ U(3°, 6°) and B0 has
   no alignment step. B0's failures sit only in the m > 4° bins, and mostly on move 1 (after which the cube is
   aligned).
3. **The failure has a named precedent.** OpenAI's real robot: "the cube slips, resulting in a rotation of the
   entire cube as opposed to a specific face"; the policy regrasps and retries (C01 §8.4.2). Yang et al. call it
   **under-constraint**: a held layer turns (G4-03).
4. **Torsion is the weak direction of a two-pad grasp.** Soft-finger limit surfaces trade tangential force against
   moment about the contact normal (C12, C13). Humans raise grip force in proportion to torsional load (C10).
   Tactile/limit-surface controllers modulate grip force against rotational slip (C14, C15). In MuJoCo the torsional
   coefficient is a length ("diameter of the surface contact patch"), default 0.005 m, coupled to tangential friction
   in the elliptic cone (C27).
5. **Closed kinematic chains need compliance in one of the two arms, and should keep internal wrenches small.**
   Warsaw: both arms "cannot be position controlled while executing the turns" (G4-04). Caccavale et al. add
   decentralised impedance "aimed at avoiding large internal loading of the object" (C20). The RCC (C23) and floating
   tap holders (C24) let a tool tilt and translate onto the workpiece's axis while still transmitting torque.
   `INFERENCE`: B0's arm B is stiff in tilt (K_R 50 N·m/rad, about 0.87 N·m per degree) and is pinned to the nominal
   pose. A 1° or 1 mm mismatch between nominal and actual cube pose therefore makes off-axis loads as large as the
   turning torque (0.1–0.5 N·m).
6. **Model topology matters (`INFERENCE`).** With centre-only coupling, the two pad-contacted side centres cannot
   resist core rotation about **arm A's grip axis** (their hinges are along it). Only the other four centres, held by
   contacts, resist that component. Any U-layer tilt also tilts the U centre and hence the core. Which axis the
   failing rotation is about is the cheapest and most decisive unknown.
7. **RL literature offers VICES-style gain actions (C18, C19), but nothing shows a setpoint residual on the turner
   fixing holder slip.** The only published bimanual-twisting RL (C09) shapes contact explicitly. It rewards lid
   angle *relative to* the body joint and uses no body-rotation penalty.
8. **Ranked fixes (§5).** First, two diagnostics (axis decomposition; a sim-parameter check). Then classical changes,
   each a new controller variant (B0 is frozen): an align-before-turn primitive; re-centring arm B's setpoint on its
   measured pose after the grip plus low tilt/lateral stiffness (RCC-like); grip scheduling on arm A. A gripper or
   fingertip change (form-fitting holder jaws) has the strongest real-world precedent but touches P-97.

## 2. Sources

| ID | Title (short) | Authors | Year | URL / DOI | Access | What it establishes (as used here) |
|---|---|---|---|---|---|---|
| C01 | Solving Rubik's Cube with a Robot Hand | OpenAI (Akkaya, Andrychowicz, Chociej, et al.) | 2019 | https://arxiv.org/abs/1910.07113 ; https://arxiv.org/html/1910.07113v1 | SECTIONS (§4.2, §8.4.2, App. B, goal pseudocode) | 26 cubelets, 1 hinge per centre, 3 hinges per other cubelet, movement from "cubelet shapes, contact forces and friction"; faces aligned if all within 0.1 rad, align first otherwise; real-robot failure "the cube slips, resulting in a rotation of the entire cube"; spin/roll friction randomised x₀·e^(wλ), w = 2 |
| C02 | Li et al., Learning to Solve a Rubik's Cube with a Dexterous Hand | Li, Xi, Fang, Xu, Meng | 2019 | https://arxiv.org/abs/1907.11388 | ON RECORD (G4-20) | MuJoCo 2×2×2, ball joint at the centre, ~5° chamfer tolerance |
| C03 | Benchmarking Robot Manipulation with the Rubik's Cube; Pre-touch Sensing | Yang, Lancaster, Srinivasa, Smith | 2017/2020 | https://arxiv.org/abs/2202.07074 | ON RECORD (G4-02/03) | Held-layer turning ("under-constraint") and blocked layer ("over-constraint") as the two grasp failure classes; ~half-cubie pose margin |
| C04 | Skill-Based Bimanual Manipulation Planning | Szynkiewicz | 2012 | DOI 10.26636/jtit.2012.4.1292 | ON RECORD (G4-04, FULL) | Corner-shaped jaws immobilise 1 or 2 layers; both arms cannot be position-controlled in the closed chain; position-force control during turns; F/T spike when a face jams |
| C05 | Rubik's cube as a benchmark validating MRROC++ | Zieliński, Szynkiewicz, Winiarski, et al. | 2007 | DOI 10.1108/01439910710774377 | ON RECORD (G4-05, ABSTRACT) | Force sensing: "jamming of the faces has always been avoided" |
| C06 | Solving a Giant Rubik's Cube with a Quadruped Robot | Amiet, Sánchez-Blanco Repgen, Mittal, et al. | 2026 | https://arxiv.org/abs/2610.24610 | ON RECORD (G4-21) | ±5° alignment before flips; residual misalignment corrected by later flips |
| C07 | FINGR: Dexterous Hand Control for Real-World Rubik's Cube Solving | Liang, Peng, Kim, Wang | 2026 | https://arxiv.org/abs/2609.33973 | ON RECORD (G4-19) | Explicit alignment motions (4 in 10 solves, 0.70–3.20 s) |
| C08 | The Rubik's Contraption; Mitsubishi 0.305 s record | B. Katz; Guinness WR | 2018; 2024 | see G4-28, G4-29 | ON RECORD | Six centre-cap motors; cube "camming" when loose; first record attempt jammed |
| C09 | Twisting Lids Off with Two Hands | T. Lin, Z.-H. Yin, H. Qi, P. Abbeel, J. Malik | 2024 | https://arxiv.org/abs/2403.02338 ; https://arxiv.org/html/2403.02338v2 | SECTIONS (§3.1–3.3, §4.2, §5, §9) | Lid–body revolute joint with a "Brake Link" pressing the lid via a prismatic joint for screw-like friction. Reward = lid joint angle increment (relative to body) + contact keypoint reward (called "crucial") + body-axis pose reward. No body-rotation penalty. PD gains randomised. Real baselines drop the bottle |
| C10 | Tangential Torque Effects on the Control of Grip Forces… Precision Grip | Kinoshita, Bäckström, Flanagan, Johansson | 1997 | DOI 10.1152/jn.1997.78.3.1619 | ABSTRACT (OpenAlex) | Slip force and employed grip force rise in proportion to torque about the grasp normal (0–50 N·mm); torque and tangential-force effects roughly additive, with interaction |
| C11 | Roles of glabrous skin receptors… precision grip… slippery objects | Johansson, Westling | 1984 | DOI 10.1007/BF00237997 | META (Crossref) | Existence only (grip-force adaptation to friction, from the title) |
| C12 | Modeling of Contact Mechanics and Friction Limit Surfaces for Soft Fingers | Xydas, Kao | 1999 | DOI 10.1177/02783649922066673 | ABSTRACT (OpenAlex) | Contact radius ∝ N^γ (0 ≤ γ ≤ 1/3). The limit surface is approximated by an ellipse whose axes are the maximum friction force and the maximum moment about the contact normal |
| C13 | Practical Force-Motion Models for Sliding Manipulation | Howe, Cutkosky | 1996 | DOI 10.1177/027836499601500603 | ABSTRACT (OpenAlex) | The limit surface only approximates measured force-motion relations; ellipsoid/cone/pyramid approximations for control and simulation |
| C14 | Two-Fingered In-Hand Object Handling Based on Force/Tactile Feedback | Costanzo, De Maria, Natale | 2020 | DOI 10.1109/TRO.2019.2944130 | ABSTRACT (Semantic Scholar) | Parallel-jaw gripper; limit surface + LuGre to estimate object–finger relative velocity; grip force controlled against slip, incl. pivoting about the grasp axis |
| C15 | Maintaining Grasps within Slipping Bound by Monitoring Incipient Slip | Dong, Ma, Donlon, Rodriguez | 2018 | https://arxiv.org/abs/1810.13381 | ABSTRACT | GelSlim detects "translational and rotational incipient slip"; grip-force feedback in cap screwing/unscrewing; 86.25 % detection over 240 trials |
| C16 | Perception, Control and Hardware for In-Hand Slip-Aware Object Manipulation with Parallel Grippers | Arslan Waltersson, Karayiannidis | 2024–25 | https://arxiv.org/abs/2410.19660 | ABSTRACT | Parallel gripper sensing contact force and sliding velocity; controllers for rotational and linear slippage |
| C17 | Methods and Sensors for Slip Detection in Robotics: A Survey | Romeo, Zollo | 2020 | DOI 10.1109/ACCESS.2020.2987849 | ABSTRACT | Slip detection/correction methods by sensor type; "no impact on the industrial market" yet |
| C18 | VICES: Variable Impedance Control in End-Effector Space | Martín-Martín, Lee, Gardner, Savarese, Bohg, Garg | 2019 | DOI 10.1109/IROS40897.2019.8968201 | ABSTRACT | Variable impedance in end-effector space as an RL action space improves sample efficiency and robustness in contact tasks (door, wiping) |
| C19 | Variable Impedance Control and Learning—A Review | Abu-Dakka, Saveriano | 2020 | DOI 10.3389/frobt.2020.590681 | ABSTRACT | Survey of variable impedance control and learning |
| C20 | Six-DOF Impedance Control of Dual-Arm Cooperative Manipulators | Caccavale, Chiacchio, Marino, Villani | 2008 | DOI 10.1109/TMECH.2008.2002816 | ABSTRACT (OpenAlex) | Object-level centralised impedance plus decentralised end-effector impedance "aimed at avoiding large internal loading of the object"; wrist F/T outer loop |
| C21 | Dual arm manipulation—A survey | Smith, Karayiannidis, Nalpantidis, Gratal, Qi, Dimarogonas | 2012 | DOI 10.1016/j.robot.2012.07.005 | META | Existence only |
| C22 | Unified Impedance and Admittance Control | Ott, Mukherjee, Nakamura | 2010 | DOI 10.1109/ROBOT.2010.5509861 | ABSTRACT | Impedance and admittance control have complementary stability/performance properties; continuous interpolation |
| C23 | Quasi-Static Assembly of Compliantly Supported Rigid Parts | Whitney | 1982 | DOI 10.1115/1.3149634 | ABSTRACT | Remote centre compliance: mating succeeds under misalignment when the support is compliant about a chosen centre; guidelines for its parameters |
| C24 | US 5,882,015 A, Floating toolholder | R. L. McPherson | 1999 | https://patents.google.com/patent/US5882015A/en | PAGE | Radial clearance lets the tap self-centre on the hole while torque still passes through a pin ("two points of contact … through which torque is transmitted") |
| C25 | US 5,816,029 A, Anti-rotation device for capping machine | K. M. Sweeny | 1998 | https://patents.google.com/patent/US5816029A/en | PAGE | Container rotation during capping prevented by a rib entering a recess of the base, explicitly not by downward friction |
| C26 | Reaction force and ergonomics (Atlas Copco expert hub) | Atlas Copco | n.d. | https://atlascopco.com/en-us/itba/expert-hub/articles/reaction-force-and-ergonomics-how-to-keep-your-workers-safe-and-happy | PAGE | Tightening reaction torque must be countered by the holder; tools/accessories "developed to absorb torque reaction" (vendor) |
| C27 | MuJoCo 4.0.1 documentation (installed copy) | DeepMind | 2026 | `.venv/Lib/site-packages/mujoco/doc/`: `computation/index.rst` l. 1074–1110; `XMLreference.rst` l. 2958–2964; `modeling.rst` l. 572, 1695–1760, 1900–1930 | FULL (sections) | condim 4 "torsional friction torque opposing rotation around the contact normal"; torsional coefficient has "units of length … diameter of the surface contact patch"; default friction "1 0.005 0.0001"; elliptic cone couples tangential and torsional terms; "Preventing slip" checklist; PGS/NoSlip slow with "large mass ratios" |
| C28 | MuJoCo issues #3328, #2934, #698 | various | 2023–26 | https://github.com/google-deepmind/mujoco/issues/3328 (/2934, /698) | ON RECORD (`NOSLIP_AND_CUBE_FRICTION_FINDINGS.md`) | Creep inside the cone is "WAI"; NoSlip reduces it ~110× at 10 iterations; unexplained object-slides-in-gripper-during-wrist-rotation report |
| C29 | Repo: real cube mechanism | — | 2026-11-12 | `docs/research/CUBE_MECHANISM_FINDINGS.md` | ON RECORD | Real centres pivot on fasteners riveted to the core; all tension from centre springs |
| C30 | Capping patents (gripper belts) | various | — | e.g. https://patents.google.com/patent/US6023910 | UNVERIFIED (snippet) | Side gripper belts "prevent rotation" while the cap closes; spinning reduces cap tightness |

## 3. Findings by theme

### 3.1 Cube-turning robots: how the rest of the cube is kept still

- `FACT` (C01): OpenAI's simulated cube relies on "the cubelet shapes, contact forces and friction". Its goal
  generator aligns faces to the nearest straight angle whenever any face is > 0.1 rad off, before attempting a turn.
  It randomises cube spin friction with twice the log-weight of slide friction. On the real robot the whole cube
  sometimes rotated instead of the face; the policy "rearranges its grasp" and retries.
- `FACT` (G4-04, C04): the Warsaw two-arm system grasps diagonally with jaws shaped like the cube corner, immobilising
  one or two layers. Turns use position-force control because a position-controlled closed chain builds up force
  from small misalignments.
- `FACT` (G4-28/29, C08): high-speed robots replace grasping with six centre-cap motors. Katz reports camming when
  the cube is loose.
- `FACT` (C03): PR2 holder-2-layers/turner-1-layer. Failures are under- or over-constraint from pose error of about
  half a cubie.
- `INFERENCE`: no source found measures "core rotation". Real systems judge only face/state outcomes. On a real cube
  the core is rigidly joined to the six centre screws (C29), so a core rotation appears as a displacement of the
  centres, i.e. a held-block rotation in the grip, a slice (E) rotation, or layer tilt/wobble. The 2° limit (about
  1 mm at the corner radius, G2 pre-registration §8) is therefore observable in principle on hardware. It sits at
  the scale of real layer play, which no source quantifies (search gap, §6).
- `INFERENCE`: two levers recur, and neither is in B0: (a) **squaring the cube before the turn**; (b) **holding by
  form**, not by friction alone.

### 3.2 Torsional friction, grip-force modulation, slip sensing

- `FACT` (C12, C13): for a soft contact the friction limit surface is close to an ellipse (or ellipsoid) in
  (tangential force, moment about the normal), so a pad loaded in shear has less torsional capacity left. The maximum
  moment scales with μ·N and the contact radius (which grows only weakly with N, C12).
- `FACT` (C10): humans raise grip force in proportion to torque about the grasp normal, and torque and tangential
  force add. `FACT` (C14–C16): parallel-jaw controllers estimate rotational slip from tactile/force data and raise grip
  force, or deliberately allow pivoting. C15 does this in cap screwing.
- `INFERENCE` for Rubiknetic: a turning reaction that loads arm A's pads in torsion is the case these papers
  address. The classical response is **anticipatory grip increase on the holder before and during the high-torque
  phase** (breakaway, first ~0.1 s of the roll, where B0's U/U′ failures start). Arm A has no tactile/F-T sensing
  in the model, so slip-reactive control would need a new sensor. Anticipatory scheduling needs none.

### 3.3 Controller structure for a closed chain (impedance, admittance, internal wrench)

- `FACT` (C20): dual-arm impedance control adds per-arm (decentralised) compliance specifically to avoid large
  internal loading. `FACT` (C22): impedance and admittance have complementary properties (impedance for stiff
  environments/contact, admittance for accuracy in free space). `FACT` (C04): one arm position-controlled, the other
  force-controlled, is the Warsaw solution for the closed chain.
- `FACT` (C23, C24): industrial practice decouples torque transmission from misalignment. The tool floats radially
  and angularly (RCC, floating tap holder) so it follows the workpiece axis without side loads, while torque still
  passes through.
- `FACT` (repo §0): arm B tracks the **nominal** pose with K_P 4000 N/m and K_R 50 N·m/rad plus a held integral
  bias. `INFERENCE` (order of magnitude): an axis mismatch of 1° costs about 0.87 N·m, and 1 mm of lateral offset 4 N
  (about 0.08 N·m at a 19 mm lever). The measured turning torques are 0.1–0.5 N·m (P-132, P-143). So the internal
  wrench from pose mismatch can match or exceed the useful torque, and its direction (tilt about axes ⟂ U) is the one
  the model couples straight into the core via the U centre. Larger start misalignment and t0 offset make the
  mismatch larger; the cube is squared after move 1, which would fit the move-1 concentration. This is a hypothesis
  (H2 in §4), not a finding.
- `FACT` (C18, C19): variable impedance as an RL action improves contact-task learning; the decision matrix's
  option E. `INFERENCE`: a *fixed* compliance redesign (RCC-like arm B) is a classical change that should be tested
  before learning gains, because it targets the hypothesised mechanism directly and is cheap to falsify.

### 3.4 Magnet / free-core cubes: why a core can turn relative to held layers

- `FACT` (`CORE_MAGNET_PRACTICE_FINDINGS.md`): commercial core magnets act between core and corner feet (8, on-axis)
  and are tuned by radial gap; they add to piece-to-piece magnets. `FACT` (repo §0): M7's L0 magnets are
  piece-to-piece only; the core couples through centre hinges alone.
- `INFERENCE`: in M7 the pads press on two side centres whose hinges are along arm A's grip axis. So the core's
  rotation **about the grip axis** is resisted only by the U, D and other two side centres, located by
  cubie–cubie contacts with 0.05 mm gaps and rounded edges. Rotation about U or the third axis is resisted by the
  pad-held centres directly. A real cube has the same topology (C29). Its centres seat on springs with play, so the
  core "floats" by the same mechanism. A core magnet layout (C52, M6) would add a direct core–corner coupling;
  P-58/C52 exists but is not M7.
- `INFERENCE`: three physical routes to > 2° can be told apart by axis: **(R1)** the whole held block turns about U
  in arm A's grip (torsional slip of arm A's pads, reaction to the turn or to squaring); **(R2)** the core tilts
  about an axis ⟂ U because the U layer is tilted by arm B's off-axis wrench (via the U centre); **(R3)** the core
  rotates about arm A's grip axis because a gripped side face is being squared or dragged, with that axis resisted
  only by contacts.

### 3.5 Simulation-specific causes (MuJoCo 4.0.1)

- `FACT` (C27, "Preventing slip"): the checklist is normal force × μ vs load, **"Torsional friction is insufficient …
  Increase condim to 4 or 6 and choose appropriate friction coefficients"**, geometry/multiccd (more contact points),
  and then slow slippage (impratio, NoSlip). The torsional coefficient is a length; pads use the default **0.005 m**,
  while a 30 × 30 mm pad's patch is several times wider. `INFERENCE`: box–box contacts give several contact points,
  so most torsional resistance comes from their lever arms, not from the condim-4 term. The default is still worth a
  sensitivity check (e.g. 0.005 vs 0.02 m) because arm A's grasp resists R1/R3 mainly in torsion.
- `FACT` (C27 l. 572, 1720–1730; `NOSLIP…FINDINGS`): NoSlip is PGS-based, slow to converge with "large mass ratios",
  and "can occasionally cause instabilities". The core (1.7 g, I = 2e-8) sits between arm links of order kg.
  `INFERENCE`: a light hub body coupled through six hinges, with contacts resolved by NoSlip (10 iterations), is the
  configuration where solver error is likeliest to appear as hub rotation. D16 found free-core jitter that "heavier
  core inertia reduces but does not remove" (P-100), later attributed to the stand-in pad (P-101). A core-inertia /
  NoSlip-iteration / timestep sensitivity on the failing seeds would show whether part of the 2° is numerical.
- `FACT` (C28): sustained tangential load creeps inside the cone by design; MuJoCo #2934 reports an object sliding in
  a gripper during wrist rotation with NoSlip on, unexplained. `INFERENCE`: a constant reaction torque on arm A's pads
  over a 1–2 s roll can integrate creep into rotation, even below the friction limit.

### 3.6 Industry twisting with one hand holding

- `FACT` (C25, C30 unverified, C26): capping machines stop container spin with geometric engagement (ribs into base
  recesses) or side belts, since spin reduces cap tightness. Nutrunner reaction torque goes into a reaction bar/arm,
  not the operator's grip.
- `FACT` (C09): in RL lid twisting the body is held by the other hand. Success depends on a contact reward pulling
  fingertips to reference contact points on both base and lid. The task reward measures the lid joint angle relative
  to the body, so body rotation is not rewarded but also not penalised directly.
- `INFERENCE`: industrial twisting grounds reaction torque through form or a dedicated reaction path. A friction-only
  two-pad grasp of a 57 mm cube at 20 N is the configuration industry avoids. In the model the cube's holder-side
  centres also sit on hinges that cannot resist rotation about the grip axis.

## 4. What this suggests about B0's failures (`INFERENCE`; to be tested, not concluded)

| Hypothesis | Mechanism | Predicts | Cheap discriminator |
|---|---|---|---|
| H1 = R1 | Held block slips in torsion about U in arm A's pads at breakaway | rotation vector ∥ U; scales with roll torque; less at 30–50 N grip | axis decomposition; arm A grip 20 → 35 N on the 9 failing seeds |
| H2 = R2 | Arm B's stiff, nominal-anchored impedance applies off-axis moments; U centre tilts the core | rotation ⟂ U; correlates with t0 offset / grasp error, arm B off-axis F/T moments, misalignment | axis decomposition; re-centre `p_d`/`a_d` at grip close, or K_R 50 → 5 N·m/rad |
| H3 = R3 | Squaring/dragging a misaligned gripped side face turns the block about arm A's grip axis (centres' hinges free there) | rotation ∥ arm A grip axis; grows with that face's start misalignment | axis decomposition; per-face misalignment regression |
| H4 | Numerical: light free core + NoSlip + soft pads creep | changes with core inertia ×10, NoSlip 10 → 3/20, dt 0.5 → 0.25 ms, pad torsion 0.005 → 0.02 m | same seeds, physics-only variations (not for evaluation) |

Exploratory check (`INFERENCE`; untracked `rca_core_rotation/per_move_all.csv`, B0 + G2 scored + D24 moves pooled,
n = 591, mixed conditions, not a result): Spearman ρ of `core_rot_deg` with `core_slip_mm` 0.60, with the misalignment
bound 0.39, `max_roll_torque_Nm` 0.34, `grasp_err_mm` 0.20, `armB_track_err_mm` 0.14, wrist `ft_tau_z_max` 0.10.
Rotation co-moves with translation of the core in arm A's frame. That points to the held block moving in the grip
(H1/H3) or being pushed (H2) more than to pure turning-torque reaction, but it is confounded by condition and does
not settle the axis.

## 5. Candidate fixes for Rubiknetic, ranked (`PROPOSAL`; none decided)

Effort: S = hours, M = about a day, L = several days. Evidence = strength of published/industrial support for this
kind of fix in this kind of failure. Every classical change is a **new controller variant** (B0/`two_arm.py` is
frozen), so a G2-style re-validation of that variant would be needed before it could replace B0 in G3.

| Rank | Fix | Category | Effort | Evidence | Touches locked decision | Why / falsifier |
|---|---|---|---|---|---|---|
| 0a | **Decompose each failing move's core rotation vector** into U, arm A grip axis, and third axis; time-resolve it over P1–P8 for the 9 B0 failures (re-run with logging) | diagnostic | S | n/a (method) | none (evaluation only) | Chooses between H1–H3; every fix below targets one axis. May overlap the in-progress RCA |
| 0b | **Physics sensitivity on the 9 failing + 9 passing seeds**: core inertia ×10, NoSlip 3/10/20, dt 0.25 ms, pad torsional 0.005 vs 0.02 m, pad solref 1 vs 4 ms | sim-parameter check | S–M | C27, C28; P-100/101 history | none if diagnostic only; **changing** any is a cube/G1–G2 model change (P-93 VALIDATED M7, P-97 pads) | If failures vanish under numerically better settings, part of the failure is an artefact (H4). Report, don't adopt silently |
| 1 | **Align-before-turn primitive**: before the roll, square the cube (e.g. arm B closes on U and waits, or a small ± roll "wiggle" under the torque budget), or turn only when the commanded state allows; classical, robot-state only | controller change | M | strong precedent (C01 0.1 rad rule; C06 ±5°; C07 alignment motions) | B0 frozen → new variant; P-148 task unchanged | Targets the m > 4° dependence and the move-1 concentration. Falsified if failures persist with the cube squared |
| 2 | **RCC-like turner**: at grip close, re-anchor arm B's `p_d`, `a_d` to its measured pose (robot kinematics only) and zero or freeze the held integral; lower lateral K_P and tilt K_R during P3–P6, keep the roll axis stiff | controller change | S | medium–strong by analogy (C20, C23, C24, C04); no cube-specific test | B0 frozen → new variant; P-115 (K_P 4000 tuning) | Targets H2; cheapest test of the internal-wrench hypothesis. Risk: axial grasp error tolerance (P-107 ±2 mm) and layer roll-back |
| 3 | **Grip scheduling on arm A**: raise holder grip (e.g. 20 → 35–50 N) from arm B's close through P6, back to 20 N after | controller change | S | medium (C10, C14, C15 grip-load coupling; G2 swept 10–50 N) | P-97 default 20 N (sweep 10–50 allowed) | Targets H1/H3. Risk: pad penetration (D16: 0.64 mm at 50 N fixed core) and cube squeeze-out |
| 4 | **Counter-torque/feedforward on the holder**: arm A's J7 (or wrist) given a small feedforward opposing the expected reaction during breakaway, or arm A switched to joint impedance with integral hold | controller change | M | weak–medium (C04 position/force split; C20) | P-97 stabiliser role; B0 frozen | Only if 0a shows rotation ∥ U and arm A's own joints yield (arm A servo errors) |
| 5 | **Form-fitting holder fingertips**: trough/corner-shaped jaws or ribs that engage the D/E rows by geometry, larger torsional moment arm | gripper/fingertip change | L | strongest real-world precedent (C04 Warsaw jaws; C25 capping rib; C27 "improve the geometry") | P-97 (C1+C2 tips, 30 × 30 pads); P-03; requires user's mechanical choice | Removes reliance on friction for H1/H3; needs CAD, a new G2 pre-registration and fit to a real cube |
| 6 | **Residual action-space change**: VICES-style residual on arm B's tilt/lateral stiffness (option E) and/or a bounded residual on arm A's grip force; add arm A grip/servo terms to the critic | residual action-space change | L | medium for VICES in contact tasks (C18, C19); none for this failure | P-146 D2 action space; P-155 stop branch names this | Do only after 1–3: if a fixed RCC or grip schedule fixes it, RL is unnecessary for this mode; if they don't, gains are a learnable continuous version |
| 7 | **Reward/termination targeting the axis that fails** (e.g. per-move core-rotation potential on the failing axis only; early per-move termination) | residual change | S | weak alone (decision-matrix D2 already did a per-move verdict) | env spec §5 | Pilot 2 already had per-move shaping and did not fix any B0 failure; low expected value |
| 8 | **Core magnets (C52/M6 layout) in the cube model** | cube-model change | L | real cubes use on-axis core–corner magnets (CORE_MAGNET_PRACTICE) | M7 VALIDATED (P-93); P-16 passive mechanism rules | Couples core to corners directly; changes the validated cube, so only via a new pre-registered model, not as a G3 fix |

Not recommended now (`INFERENCE`): tactile slip-reactive control (C14–C17). It needs a sensor on arm A that the
xArm/G2 stack does not have, and anticipatory scheduling (fix 3) addresses the same physics without one. Relaxing the
2° limit (P-143 thresholds) would also be possible, but only as a disclosed user decision backed by evidence that 2°
is within real-cube play. No source found quantifies real play (§6).

**Suggested order (`PROPOSAL`):** 0a + 0b (no training, about half a day), then the one of 1/2/3 that 0a points
to, on the 33 pilot seeds as an unscored variant B1, paired against B0 as in P-155. Escalate to 5 or 6 only if a fixed
classical change cannot reach the needed rate.

## 6. Searches that came up empty or thin; limits

- No paper or industrial source measures internal-core rotation of a Rubik's cube, or real layer play/wobble in
  degrees. No published controller turns one layer with a parallel gripper while a second gripper holds the other
  two and reports holding slip. G4's survey (2026-11-28) found the same gap.
- Tilted Twister: only press coverage was found (no mechanism description from the author's site), so it is not
  used. Industrial valve turning (DARPA DRC) was not searched in depth.
- MuJoCo GitHub search for free-body/hub spurious rotation, torsional-friction grasp issues and mass-ratio problems
  returned nothing specific (queries: "torsional friction", "rotational slip", "inertia", "condim"). Only the issues
  on record (C28) apply. Absence in a keyword search is not evidence of absence.
- C10–C23 were read at abstract level only; their in-paper numbers beyond the abstracts were not checked. C21 and C11
  are metadata only. C26 is vendor material. C30 is a search snippet.
- §4's correlations come from an untracked, in-progress CSV with pooled conditions; they are exploratory only.
- Every repo fact in §0 was read in code or reports today. Every proposal in §5 is untested.
