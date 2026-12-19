<div align="center">

# Rubiknetic

[![CI](https://github.com/Abdullah-Muz/Rubiknetic/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Abdullah-Muz/Rubiknetic/actions/workflows/ci.yml)

### Learning-Enabled Bimanual Robotic Manipulation for Physically Solving a Rubik's Cube

**Simulation research in progress · G1 cube physics passed · G2 two-arm contact turning passed (simulation) · G3 RL closed as a neutral comparison · G4 multi-move work in unscored development: second pre-freeze pilot cannot pass, root-cause analysis under way · No cube solve claimed**

<img src="docs/media/g2_two_arm_u_turn.gif" alt="Two simulated xArm7 arms: arm A holds the cube's lower layers, arm B grips the top layer and turns it a quarter turn by contact" width="480">

<sub>MuJoCo simulation, 2× speed: arm A holds the free-core cube, arm B turns the U layer by fingertip contact (magnets
on, pilot seed 29001). Close-up: <a href="docs/media/g2_u_turn_closeup.gif">g2_u_turn_closeup.gif</a>.</sub>

</div>

## Overview

**Rubiknetic** is an independent, simulation-first robotics project studying how two robotic manipulators can cooperatively perceive, grasp, reorient, and **physically turn** a 3×3 Rubik's Cube. The puzzle is a demanding test case for contact-rich manipulation, hierarchical autonomy, and long-horizon task-and-motion planning—not merely a software cube solver or a preanimated demonstration.

The proposed platform uses **two UFACTORY xArm7 seven-axis manipulators**, parallel-jaw grippers with **research-informed custom fingertips**, and **MuJoCo** physics. A mathematical cube solver determines legal moves; a manipulation planner chooses feasible arm roles, grasps, transfers, and trajectories. **Residual reinforcement learning** is intended to improve selected contact-intensive skills on top of classical Cartesian and impedance-aware control.

The final system aims to infer cube state from **simulated cameras**, execute its solution by simulated **contact forces**, verify each result, and recover from selected failures. All capabilities are *targets*, not results, until tested and documented.

## Research questions

1. Can a dynamically constrained cubie model support successive, mechanically valid, contact-driven rotations across different cube axes without scripted pose updates?
2. Which custom fingertip geometries let two parallel grippers stabilize separate portions of the cube, rotate one layer, and perform handoffs?
3. Does bounded residual RL improve contact-rich face turning compared with a matched classical-controller baseline?
4. How do grasp choice, reorientation, and handoff cost affect the best physically executable cube-solving sequence?
5. Can camera-derived state and closed-loop monitoring support repeatable complete solves across unseen valid scrambles?

### Where each question stands (2026-12-19, simulation only)

| # | Answer so far | Evidence |
| --- | --- | --- |
| 1 | **Yes, in simulation, for cube model M7.** Layers turn across all three axes through contact forces alone, with no scripted pose updates. Limits: simulation only; clearance and turning torque assumed, not calibrated. | G1: 204/204 pre-registered scored trials incl. cross-axis sequences, every turn checked against an independent cube-state oracle ([G1 report](experiments/E7_scored_m7/G1_REPORT_M7.md)); G2: 360 contact-driven turns by two xArm7 arms; G4 development tours turned all six faces. |
| 2 | **Partly.** One fingertip design (30 × 30 mm flat stabiliser pad, 25 × 14 mm flat turner pad) is shown sufficient for holding the cube and turning one layer. Handoffs are not yet reliable, and the root-cause analysis points partly at the pads: two flat pads do not resist the cube twisting about the pad axis, so small offsets carry across handoffs. No comparison of different geometries has been made. | G2: 128/128 scored trials ([G2 report](experiments/E8_scored_g2/G2_REPORT.md)); G4 second pre-freeze pilot: 4 of the first 6 tours passed (unscored). |
| 3 | **Inconclusive (closed as a neutral comparison).** No scored RL-vs-classical result exists: after a classical fix to arm A's grasp, the classical controller had 0 failures in 58 episodes, leaving no failure region for a residual policy to improve. RL stays available for skills where the best classical controller still fails at least 10 % of the time. | [G3 root-cause review](experiments/G3_env/G3_RCA_AND_PRACTICE_REVIEW.md); two unscored SAC pilots (22/33 vs 24/33 classical). |
| 4 | **Open.** A planner exists, and early unscored hints suggest the hold type and the move type matter (in the current pilot, "c1" holds 3/3 and "straddle" holds 1/3; half turns rotate the cube core more). Six tours are far too few to conclude anything. A solution choice that minimises handoffs is planned (decision P-205), not built. | [D28 planner](experiments/D28_g4_planner/README.md): 1,000/1,000 random six-move sequences planned; G4 pilot records (unscored). |
| 5 | **Open.** No complete solve has been attempted. A camera-based cube-state estimator is in development (unscored): it has given no confident wrong reading so far, but under a realistic camera-noise model it mostly answers "unknown". | Development branches only; Phases 5 and 6 not started as gates. |

## System (built so far, and planned)

| Layer | Approach |
| --- | --- |
| Physics engine | MuJoCo 4 / MJCF, CPU-first headless operation (WSL2 Ubuntu) |
| Arms | 2 × UFACTORY xArm7, revision 1305+ (MuJoCo Menagerie model + UFACTORY xarm_ros2 limits and meshes) |
| End effectors | UFACTORY Gripper G2 with passive custom fingertips: a 30 × 30 mm flat stabiliser pad and a 25 × 14 mm flat turner pad (C1); a shouldered turner (C2) is the contingency |
| Cube | **M7**: 26 cubies on fixed-radius ball joints with 48 modelled N35 magnets, 2.5 mm rounded piece edges, 0.05 mm clearance; layers turn only through contact forces (no switched constraints, no hidden actuator) |
| Low-level control | Cartesian target tracking with impedance/force-aware safeguards |
| Learning | Hierarchical task execution + bounded residual RL (SAC candidate; PPO comparison) |
| Coordination | One classical stabilizer and one classical turning arm (residual RL was piloted in Phase 3 and not adopted; see Current status); handoffs in development; role switching planned |
| Planning | Independent symbolic cube state, two-phase solver, task/motion planning |
| Perception | Simulator state for early debugging; final RGB camera-based observation and verification |
| Evaluation | Classical-vs-RL comparisons, randomized legal scrambles, held-out seeds and disturbances |

## Development phases

| Phase | Purpose | Exit artifact | Status |
| --- | --- | --- | --- |
| **0 — Research** | Literature, cube mechanism and fingertip feasibility | Verified reports, comparative design decision, documented open risks | Conditional pass (2026-11-12) |
| **1 — Cube physics** | Mechanically credible cubie simulation | Verified one-turn and cross-axis consecutive turns driven by external physical torque | **Passed for M7** (2026-11-26), with stated limitations |
| **2 — Robot integration** | Two xArm7s, grippers, classical controllers | Contact-driven face turn with one arm stabilizing and the other turning | **Passed for M7** (2026-11-28): 128/128 scored trials, with stated limitations |
| **3 — Reinforcement learning** | Residual Cartesian RL for manipulation | Reproducible learned-vs-classical benchmark; negative results accepted | **Closed as a neutral comparison** (2026-12-02): no scored RL-vs-classical result; not a pass of the G3 checklist; RL carried into later phases by a measurement rule |
| **4 — Bimanual autonomy** | Task/motion planning, regrasp and handoff | Legal, coordinated multi-turn sequences and state continuity | **In progress** (since 2026-12-02): unscored; first pre-freeze pilot failed (2/6, 2026-12-12); fixes merged; second and last pilot round running (2026-12-18/20) and already unable to pass (4 of the first 6 tours passed); root-cause analysis and a scope decision follow; pre-registration not in force; no scored result |
| **5 — Perception and recovery** | Cameras, cube-state estimation, feedback | Vision-derived pose/state and independently tested error detection | Not started as a gate (unscored estimator development and a draft pre-registration on development branches) |
| **6 — Complete solving** | Integrated cube solver and physical actions | Documented complete solves on valid unseen scrambles | Not started (offline judging and planning tools on a development branch; no solve run) |
| **7 — Evaluation and release** | Robustness studies, ablations, reproducibility | Technical report, benchmarks, failures, runnable documented release | Not started |

> Phase completion is evidence-based. A smooth video alone does not prove physical validity or autonomy. The phases may contain independent parallel tasks but cannot bypass prerequisites.

## Technology candidates

**Initially:** Python, MuJoCo, MJCF, MuJoCo Menagerie, NumPy, SciPy, pytest, Git, `uv`, Ubuntu / WSL2.

**Added when justified:** CAD (Fusion 360 or FreeCAD), PyTorch, Gymnasium, Stable-Baselines3, TensorBoard, OpenCV, Pinocchio, OMPL, pandas, Matplotlib, Ruff. ROS 2, MoveIt 2, CasADi, GPU-centric tooling and multi-agent RL are **not required** for v1.

## What counts as a physical cube solve?

A valid solve requires robot-actuated grippers to generate the contact forces/torques responsible for face rotations; independently checked cube-state legality; no commanded teleportation, direct rotation setting, or solver-to-physics state overwrite during execution; and accurate documentation of any mechanical abstractions such as reconfigured constraints. Camera-derived state is required for the final vision milestone, while privileged simulator state is allowed only for early baselines, training or independent verification as specified.

## Documentation

- [Master engineering specification](RUBIKNETIC_MASTER_SPEC.md) — authoritative scope, invariants, interfaces and approval gates.
- [Claude Code operating instructions](CLAUDE.md) — single-session, research-first workflow.
- [Research plan](docs/RESEARCH_PLAN.md) and [seed references](docs/REFERENCES_SEED.md).
- [Cube mechanics research brief](docs/CUBE_MECHANICS_RESEARCH.md).
- [Gripper and fingertip research brief](docs/GRIPPER_DESIGN_RESEARCH.md).
- [System architecture](docs/SYSTEM_ARCHITECTURE.md).
- [RL experiment specification](docs/RL_EXPERIMENT_SPEC.md).
- [Validation and acceptance plan](docs/VALIDATION_PLAN.md).
- [Decision log](docs/DECISION_LOG.md).
- [Phase-by-phase plans](phases/PHASE_0_RESEARCH.md).

## Current status (2026-12-19)

Everything below is **simulation only**. Nothing here establishes sim-to-real transfer.

All reviews mentioned below (pre-registration reviews, independent re-scoring) were done by AI assistants working
from the written records, not by human reviewers.

**Phase 1 — cube physics: passed for mechanism M7** ([G1 report](experiments/E7_scored_m7/G1_REPORT_M7.md)).
- A pre-registered, independently reviewed battery of **204/204 scored trials** passed with zero tolerance
  ([pre-registration](experiments/PHASE_1_M7_PREREGISTRATION.md), [results](experiments/E7_scored_m7/RESULTS.md)).
- It covers quarter, half and reverse turns, cross-axis sequences, 60 s rests, negative controls and a sensitivity
  screen.
- Every turn is checked against an independent logical cube-state oracle; any direct state edit is audited and fails
  the trial.
- The report lists 12 limitations. Among them: assumed clearance, uncalibrated turning torque, a solver setting
  (NoSlip) chosen after rehearsals, and a test-rig grip that never exceeded about 11.5 N.

**Phase 2 — two-arm turning: passed for M7** ([G2 report](experiments/E8_scored_g2/G2_REPORT.md)).
- **Two full xArm7 arms** facing each other (bases 1.0 m apart): arm A holds the free-floating cube's lower two layers,
  arm B grips the top layer and turns it with its wrist. Only fingertip contact turns the layer; the controllers never
  read the cube's state.
- A pre-registered, seven-times independently reviewed battery of **128/128 scored trials** passed with zero tolerance
  ([pre-registration](experiments/PHASE_2_G2_PREREGISTRATION.md), [verdict](experiments/E8_scored_g2/VERDICT.md)):
  - 100 turn trials (U, U′, U2, 5-move and 10-move random sequences), 360 moves: turn error ≤ 0.41°, other layers
    ≤ 0.31°; 95 % upper bound on the per-trial failure rate 3 %;
  - 20 one-minute holds: the cube moves ≤ 0.16 mm;
  - negative cases detected: blocked turns are stopped by a wrist force/torque guard, and wrong grips, collisions and
    a gripper opening mid-turn are caught.
- **A bug found by review:** the cube's magnets had been switched off in every earlier two-arm run. They were restored,
  every trial now proves they acted at every step, and all pilots were repeated before the scored run.
- Limitations include: simulation only; U-family turns from one grasp (no regrasps or other faces in the scored
  battery); modelled friction, turning torque and force sensor.
- **Stickers:** the cube carries coloured stickers in the viewer. They are visual only (no mass, no collision), and the
  physics is bit-identical with and without them.

**Watch it** (WSL with a display, e.g. WSLg on Windows 11):
```bash
~/.venvs/rubiknetic/bin/python experiments/D18_two_arm_m7/two_arm.py --view
```

**Phase 3 — reinforcement learning: closed as a neutral comparison (2026-12-02)**
([root-cause review](experiments/G3_env/G3_RCA_AND_PRACTICE_REVIEW.md)). This is a negative result, not a pass of the
G3 checklist.
- Two unscored 50k-step SAC residual pilots did not beat the classical G2 controller (pilot 2: 22/33 against 24/33 on
  paired seeds).
- Root-cause analysis attributed the failures to the cube tilting in arm A's grip (an inference from two independent
  analyses). A classical fix to arm A's grasp start (B1c) then had 0 failures in 58 valid episodes on the task
  distribution, leaving no failure region where a residual could help.
- Harder stress settings did not give the 10–50 % classical failure rate the comparison needed (80 N: too many
  failures; 57 N: too few). No SAC policy was trained and evaluated on held-out seeds; no scored comparison exists.
- RL is carried into later phases by a measurement rule: a skill qualifies only if the best classical controller still
  fails it at least 10 % of the time, with failures within the residual's authority. The first candidate (the
  two-arm phase of a handoff) did not qualify: 0 mechanical failures in 55 handoff pilot trials.

**Phase 4 — bimanual autonomy: in progress, unscored development only.** No G4 result is scored or claimed.
- Handoffs between the arms ([D26](experiments/D26_handoff_pilot/README.md)): a pilot on 4 fresh seeds ran full tours
  of 10 handoffs and 6 turns (U L R D B F); all 24 turns matched the independent cube-state oracle.
- A planner and compiler for random move sequences ([D28](experiments/D28_g4_planner/README.md)): 1,000/1,000 random
  six-move sequences planned (static kinematics only). Two development tours of compiled random sequences each
  completed 10/10 handoffs and 6/6 turns with the expected final state.
- An injected-fault block (missed receive, repeated failed receive, wrong turn grasp, gripper opening mid-turn, early
  release): 5/5 development faults handled as designed by decisions on robot signals only (a retry or a safe stop);
  in a 10-tour fault pilot 8 passed and 2 failed (a carry motion touched the robot stand; one cube drop was missed).
  The motion was excluded and the drop rule fixed; the failed drop case passes on rerun. All of this is development
  evidence.
- **First pre-freeze pilot failed (2026-12-12, negative result kept).** Six unscored tours on fresh random
  sequences (seeds 28145–28150): **2/6 passed**. What held: all 24 turns matched the independent cube-state oracle,
  the per-handoff cube-pose check passed on all 60 handoffs, and a deliberate kill-and-resume of the runner worked.
  What failed:
  - **3 tours: false drop alarms.** In handoffs where arm A releases the cube from above, A's fingertips were still
    dragging the cube when the drop check ran, so arm B's force sensor read near zero although B held the cube at
    about 19 N per pad. Exact replays of the pilot tours (bit-identical to the records) confirmed it: A's sideways
    pad force explains 104–105 % of the reading, and A stayed in contact about 0.5 s past the check point.
  - **1 tour: cube thrown during a carry.** A planner bug: two stored arm postures differed by one full turn of a
    wrist-side joint, so the carry spun that joint 360° at up to 7 m/s and flung the cube. About 13 % of compiled
    plans contained such a mismatch.
  - Neither cause is in the cube or contact physics.
- **Fixes (merged into main 2026-12-13/18, all verified on development runs before merging):**
  - planner: every arm motion must start where the previous one ended (0.2 rad tolerance), else the plan is rejected;
  - executor: a start check before each carry, carry speed limits, and a new cube-loss check during carries;
  - drop check: a reversed or rising force reading triggers a re-check 0.15 s later instead of a stop (fail-safe
    stop after 0.6 s). Offline on 199 recorded releases: 0 false alarms in 193 normal releases (was 3), the same 5
    of 6 recorded drops caught with unchanged delay. Known gap, shared with the old check: a "partial-load" drop in
    which the released cube comes to rest on arm B's open lower finger is not detected; injected-drop tests are
    designed for it;
  - memory: trace storage preallocated and two diagnostic logs trimmed (about 1.3 GB per tour instead of about
    2.7 GB); a regression run was bit-identical to the earlier runs.
- **Second pre-freeze pilot (running since 2026-12-18, negative result kept).** Ten unscored tours on fresh random
  sequences (seeds 28151–28160), with fresh plans that all passed an independent plan check. The pass rule, fixed
  before any result existed, is 10 of 10 tours. The owner chose to look at the first six results early (recorded in
  the decision log before reading; the pilot was not changed and its verdict is taken only after all ten):
  **4 of 6 passed, so this round cannot pass.**
  - What held: no false drop alarms, no cube thrown, and every tour that ran to the end had the final cube state the
    independent oracle expected.
  - What failed: one tour ran all 32 operations to the correct state, but in one half turn the cube's core rotated
    2.2° (limit 2.0°) and the turned layer drifted 1.4° (limit 1.0°); another stopped safely at a handoff when arm
    B's grip-width check rejected the receive. Both failing tours used the "straddle" hold (arm A holding across two
    layers); the three "c1" tours all passed. Six tours are too few to say more.
  - Operation failures: 3 of 150 (2.0 %, 95 % interval 0.4–5.7 %), against 5.2 % in the first pilot.
- **Root-cause analysis (in progress, from records only).** It points to small orientation offsets carried across
  handoffs and to the grip-width check never having been calibrated for straddle holds. An independent review found
  that part of the evidence for the first explanation is a statistical artefact and that the type of move predicts
  the core rotation better; the analysis is being revised, and replays are prepared for after the pilot.
- **Next:** this was the last pilot round the decision log allows before the pre-registration freeze, so after the
  tenth tour the owner chooses the scope (for example fix and re-pilot, c1 holds only, or stop G4 and keep the
  negative result). The G4 [pre-registration](experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md) is a draft, not frozen
  or in force. Limits so far: only arm A holds for turns and only arm B turns (no turner/stabiliser swap); no
  replanning.

**Phase 5 — perception:** not started as a gate. Two unscored preparatory studies exist (a
[camera placement study](experiments/D21_camera_placement/README.md) and a
[colour reader prototype](experiments/D27_colour_reader/README.md)); no camera feeds any controller. On development
branches (not merged, unscored): a cube-state estimator that answers "unknown" when unsure. It gave no confident wrong
reading in any test so far, and fusing two camera views read 22 of 22 test states, but under a realistic colour-camera
noise model it mostly answers "unknown"; that is being worked on. A [G5 plan](experiments/PHASE_5_G5_PLAN_DRAFT.md) and a
pre-registration are drafts, not approved.

**Phase 6 — complete solving:** not started. Offline tools exist on a development branch (scramble-to-plan pipeline,
judging code, attempt registry, reproducibility checks), reviewed independently three times. No solve has run.

**Not yet done:** any scored G4 run, camera-based state (Phase 5), complete solves (Phase 6) and the evaluation
release (Phase 7). No autonomous cube solve is claimed. A
[feasibility estimate](docs/G6_FEASIBILITY_AFTER_D10_2026-12-12.md) shows why: a complete solve needs about 100 robot
operations, and for an 80 % solve rate the per-operation failure rate would have to fall about 23-fold from the first
pilot's 5.2 % (about 9-fold from the 2.0 % seen in the first six tours of the second pilot).

## License

Licensed under the [Apache License, Version 2.0](LICENSE). Third-party material keeps its own licence and attribution; see [NOTICE](NOTICE) (for example, the OpenAI robogym cube files under `experiments/D9_openai_baseline/robogym/` are MIT-licensed). Third-party CAD used during development is not included in this repository.

## Credits and naming

An independent educational/research project, not affiliated with or endorsed by the owners of the Rubik's Cube brand, UFACTORY, or Google DeepMind. “Rubik's Cube” is used descriptively. Original work and third-party assets must retain their respective licenses and attribution.
