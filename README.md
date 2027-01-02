<div align="center">

# Rubiknetic

[![CI](https://github.com/Abdullah-Muz/Rubiknetic/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Abdullah-Muz/Rubiknetic/actions/workflows/ci.yml)

### Learning-Enabled Bimanual Robotic Manipulation for Physically Solving a Rubik's Cube

**Simulation research in progress · G1 cube physics passed · G2 two-arm contact turning passed (simulation) · G3 RL closed as a neutral comparison · G4 multi-move tours: four unscored practice rounds (2 of 6, 7 of 10, 10 of 10 under an exception decided after its launch, 10 of 10 without one); rules and robot program frozen on 2027-01-01, scored test not flown, G4 not passed · No cube solve claimed**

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

### Where each question stands (2027-01-01, simulation only)

| # | Answer so far | Evidence |
| --- | --- | --- |
| 1 | **Yes, in simulation, for cube model M7.** Layers turn across all three axes through contact forces alone, with no scripted pose updates. Limits: simulation only; clearance and turning torque assumed, not calibrated. | G1: 204/204 pre-registered scored trials incl. cross-axis sequences, every turn checked against an independent cube-state oracle ([G1 report](experiments/E7_scored_m7/G1_REPORT_M7.md)); G2: 360 contact-driven turns by two xArm7 arms; G4 development tours turned all six faces. |
| 2 | **Partly.** One fingertip design (30 × 30 mm flat stabiliser pad, 25 × 14 mm flat turner pad) is shown sufficient for holding the cube and turning one layer. For sequences with handoffs there is only practice so far. In the fourth practice round, with a one-layer receive, a small calculated angle at the receive and a more patient drop check, 10 of 10 new tours passed (P-287, unscored); the largest twist was 1.78° against a limit of 2°, and ten tours still fit a failure rate of up to 31 % per tour. The same robot fails one known development tour with 2.12° (P-271, P-285). The angle comes from the simulation's true cube pose in earlier runs; no robot has measured it. Two limits of the arm's data sheet are not kept (see System). Rules and robot program are frozen, the scored test has not been flown (P-312). In the second pre-freeze pilot all 148 completed handoffs kept the cube within 1 mm / 2°, but one receive was rejected by a grip-width check and three turns rotated the cube's core more than the 2° limit. The root-cause analysis points partly at the pads: two flat pads do not resist the cube twisting about the pad axis, so small offsets carry across handoffs. No cause is established, and no comparison of different geometries has been made. | G2: 128/128 scored trials ([G2 report](experiments/E8_scored_g2/G2_REPORT.md)); G4 second pre-freeze pilot: 7 of 10 tours passed (unscored; [report](experiments/D36_pilot_report/results/pr2_pilot_final.md), decision P-207). |
| 3 | **Inconclusive (closed as a neutral comparison).** No scored RL-vs-classical result exists: after a classical fix to arm A's grasp, the classical controller had 0 failures in 58 episodes, leaving no failure region for a residual policy to improve. RL stays available for skills where the best classical controller still fails at least 10 % of the time. | [G3 root-cause review](experiments/G3_env/G3_RCA_AND_PRACTICE_REVIEW.md); two unscored SAC pilots (22/33 vs 24/33 classical). |
| 4 | **Open.** A planner exists, and unscored hints, all found after the fact, suggest the hold type and the move type matter. In the second pre-freeze pilot, tours with the "c1" hold (arm B receives the cube with a one-layer, 14 mm deep grip) passed 5 of 5 and tours with the "straddle" hold (a two-layer, 25 mm deep grip) 2 of 5; a split this uneven could still be chance (one-sided p = 0.08). Half turns about one cube axis rotated the cube core more in the first six tours; the check of that written down before the last four tours could not be decided (too few such turns). In the third pilot half turns on two sides twisted the core 0.285° more than quarter turns, just under the 0.3° predicted beforehand, so that prediction failed. Ten tours are too few to conclude anything. How the hand takes the cube before a half turn matters too: with a small calculated angle the twist was smaller in ten new development tours (P-271, P-275; row 2 has the limits). A solution choice that minimises handoffs is planned (decision P-205), not built. | [D28 planner](experiments/D28_g4_planner/README.md): 1,000/1,000 random six-move sequences planned (grasps and steps; some compiled plans use a joint angle outside UFACTORY's data sheet); G4 pilot records (unscored). |
| 5 | **Open.** No complete solve has been attempted. A camera-based cube-state estimator is in development (unscored): it has reported no wrong cube state so far. With realistic camera noise it still answers "unknown" for most states seen in one view, and reads most when two views are combined; with harsher noise it reads nothing. Finding out from pictures where the cameras stand (calibration) failed its first test on rendered pictures and passed one later test, once, with a check made after that failure (P-237, P-249, P-252). A small trial with three slightly moved camera setups was then passed three times out of three; no rate follows (P-273). | Development branches only; Phases 5 and 6 not started as gates. |

## System (built so far, and planned)

| Layer | Approach |
| --- | --- |
| Physics engine | MuJoCo 4 / MJCF, CPU-first headless operation (WSL2 Ubuntu) |
| Arms | 2 × UFACTORY xArm7, revision 1305+ by its torque limits (MuJoCo Menagerie model + UFACTORY xarm_ros2 limits and meshes). Simulation only: joint 2 may go to 120° and joint 4 to −11° as in the maker's robot description, while the data sheet of the current xArm7 says 116° and −6° (some G4 plans go to 120° with joint 2; joint 4 stays inside the data sheet in all of them); joint speed is not limited, and the turning arm's wrist is commanded back at up to 565°/s where the data sheet allows 180°/s; the arms are controlled by joint torques, which the real arm does not accept |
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
| **4 — Bimanual autonomy** | Task/motion planning, regrasp and handoff | Legal, coordinated multi-turn sequences and state continuity | **In progress, not passed** (since 2026-12-02). Four unscored practice rounds of whole tours: 2 of 6 passed (P-193); 7 of 10 (P-207); 10 of 10, only under an exception decided after the launch (P-222 to P-224); 10 of 10 without an exception (P-287). After each of the first three something was changed. Rules and robot program frozen on 2027-01-01 (P-312). Of five practice tours with planned faults flown after the freeze, four passed and one failed by a false drop alarm (P-316). The scored run has not flown; a repair comes first (P-319). Limits and next steps: [Current status](#current-status-2027-01-01) |
| **5 — Perception and recovery** | Cameras, cube-state estimation, feedback | Vision-derived pose/state and independently tested error detection | Not started as a gate (unscored development on branches: a cube-state reader, one camera calibration test failed, one passed once, and a small trial with three moved camera setups passed three of three, no rate; draft pre-registration) |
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

## Current status (2027-01-01)

Everything below is **simulation only**. Nothing here establishes sim-to-real transfer.

All reviews mentioned below (pre-registration reviews, independent re-scoring) were done by AI assistants working
from the written records, not by human reviewers.

**Phase 1 — cube physics: passed for mechanism M7** ([G1 report](experiments/E7_scored_m7/G1_REPORT_M7.md)).
- A pre-registered, independently reviewed battery of **204/204 scored trials** passed with zero tolerance
  ([pre-registration](experiments/PHASE_1_M7_PREREGISTRATION.md), [results](experiments/E7_scored_m7/RESULTS.md)).
- **Earlier cube mechanisms did not pass this test:** [M1](experiments/E1_scored/README.md) failed,
  [M4](experiments/E4_scored_m4/results/SUMMARY.md) failed with 123 of 204 trials passed, and
  [M5](experiments/E5_scored_m5/SUMMARY.md) failed with 203 of 204. M2 has no valid scored run
  ([gate table](docs/DECISION_LOG.md#phase-gate-status)). M7 was designed after these failures and judged on new seeds.
- The M7 battery covers quarter, half and reverse turns, cross-axis sequences, 60 s rests, negative controls and a sensitivity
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
  battery); modelled friction, turning torque and force sensor. In the simulation the wrist of the turning arm goes
  back faster than the real one can, and the arms are commanded by joint torques, which the real xArm does not accept.
- **Stickers:** the cube carries coloured stickers in the viewer. They are visual only (no mass, no collision), and the
  physics is bit-identical with and without them.

**Watch it** (WSL with a display, e.g. WSLg on Windows 11). This needs the robot model and a magnet table, which are
not in the repository ([what is missing and why](docs/REPRODUCE.md)), and the environment of the section "Check the
results yourself" below:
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

**Phase 4 — bimanual autonomy: practice rounds done, rules frozen, scored test not flown.** G4 is not passed and not signed
off; every tour below is unscored.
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
    about 19 N per pad. Exact replays of two of the three tours (bit-identical to the records) confirmed it: A's sideways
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
  - memory: trace storage preallocated and two diagnostic logs trimmed (about 0.7 GB per tour at most instead of
    about 1.1 GB, second against first pilot); a regression run was bit-identical to the earlier runs.
- **Second pre-freeze pilot failed (2026-12-18/20, negative result kept; decision P-207).** Ten unscored tours on
  fresh random sequences (seeds 28151–28160), with fresh plans that all passed an independent plan check. The pass
  rule, fixed before any result existed, was 10 of 10 tours. The owner chose to look at the first six results early
  (recorded in the decision log before reading; the pilot was not changed). **Final: 7 of 10 tours passed, so the
  round failed its rule** ([report](experiments/D36_pilot_report/results/pr2_pilot_final.md)). An independent
  re-scoring from the records agreed on all ten tours.
  - What held: all 56 turns matched the independent cube-state oracle; every tour that ran to the end (9 of 10) had
    the expected final cube state; all 148 completed handoffs kept the cube within 1 mm / 2° (largest 0.34 mm /
    0.60°); no false drop alarm and no cube lost in 50 carries; a deliberate kill-and-resume of the runner worked.
    The report's carry-slip section failed on a file-path error; a re-measurement from the same records on a
    development branch found 0 of 50 carries over the 0.10 mm review trigger (largest slip after a carry 0.053 mm).
  - What failed: three tours, all with the "straddle" hold (arm B receives the cube from arm A with a two-layer,
    25 mm deep grip; the "c1" hold uses a one-layer, 14 mm grip). All five "c1" tours passed. In each failing tour
    one turn reached the correct state but rotated the cube's core more than the 2.0° limit (2.2°, 2.2° and 2.3°).
    In one of them the turned layer also drifted 1.4° (limit 1.0°); another then stopped safely at a handoff when
    arm B's grip-width check rejected the receive. The hold split was examined after the fact and could be chance.
  - Operation failures: 4 of 265 (1.5 %, 95 % interval 0.4–3.8 %), against 5.2 % in the first pilot; only one of
    the four ended a tour.
- **Root-cause analysis (from records only, all ten tours).** It points to small orientation offsets carried across
  handoffs, to the type of move, and to the grip-width check never having been calibrated for straddle holds. An
  independent review found that part of the first evidence was a statistical artefact; the analysis was revised.
  Of the predictions written down before the last four tours were read, seven held and two could not be decided;
  those two were the ones that would tell the leading causes apart, and the last four tours had too few of the
  relevant turns. No cause is established. Replays that would separate the causes are prepared and not run.
- **Round 3 (2026-12-22 to 24, unscored):** 10 of 10 fresh tours passed, all with the one-layer (c1) receive: 164 of 164
  handoffs, 60 turns, largest core rotation 1.75° of 2°. The c1 choice was made after seeing round 2's results. The pass
  holds only under an exception (V8) that loosened a rule after launch and before any result was seen: the run was stopped
  once by an out-of-memory kill and resumed by hand (decisions P-222 to P-224 have the full disclosure). Two of the
  predictions written down beforehand did not hold. In 5 of the 10 tours one joint is planned beyond the arm's data sheet
  (116°). With ten tours a true failure rate of up to 26 % per tour cannot be excluded (one-sided 95 %).
- **After round 3 (unscored):**
  - *Risks reckoned for the robot of round 3:* about one in two that a turn twists the cube by more than 2° in the scored
    run (anything from about 15 to 80 % fits the data), about 23 % for a false drop stop (range 0 to 53 %; P-227, estimates).
    What follows was made to lower them.
  - *Why turns twist the cube.* In a test in which the simulated cube was set straight by hand, a crooked cube in the
    holding gripper explained about half of the twist in four turns picked for being large. Over all recorded half turns
    of this kind it is only about a quarter; we had first used the higher share for all of them and corrected it (P-233,
    P-238). A planned repair, pressing the cube straight, was dropped and never ran (P-243).
  - *Aiming, first on recorded turns: not decided (P-256).* Arm A receives the cube with a small angle worked out
    beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a
    robot; it is meant to make the twist during a half turn smaller, it does not make the cube lie straighter. On 13
    recorded half turns the twist became smaller in 8 and larger in 5. The range of the gain includes none. Without the
    three largest turns the twist grew, so one of the four conditions fixed beforehand was not met. Before the turn the
    cube lay more crooked than without the angle: a part of the movement is only shifted into the handoff before it.
  - *Aiming, then on ten new tours: LESS TWIST IN NEW TOURS (P-271, P-275).*
    **9 of 10 whole tours would have passed G4's own rules.** Ten development tours, picked
    for half turns. Not a practice round. No rate for G4 follows. The mean square of the twist was 0.73 deg² with the angle and 1.18 without it; 18 of 27 half turns twisted
    less, 9 more. The limits belong to this result:
    - the chance test was met only just (0.043, rule at most 0.05). It says "better than nothing", not how much better;
    - **the size of the gain is uncertain.** The part of the mean square that went away (G) was 0.38, but anything from
      0.03 to 0.64 fits (95 %, whole tours drawn again by lot);
    - these 38 % are measured against copies that started inside tours that were already aimed. Against today's robot so
      far (0.94 deg²) the difference is about 23 %. Neither number is the true gain;
    - without the three largest turns the gain is 0.22, below the 0.25 that was asked for;
    - in three of the ten tours the twist was larger with the angle;
    - with the angle the twist was larger than expected from the first test (0.73 instead of 0.37 to 0.44 deg²). The page
      fixed beforehand says of values above 0.6 that the angle does not work as always;
    - before the turn the cube lay more crooked than without the angle;
    - one half turn was above the limit of 2.0°, with the angle and without it; it is why the tenth tour failed. No half
      turn was brought from above the limit to below it (P-272).
  - *The check for a dropped cube.* Two possible repairs were read on the same ten tours: **not tested,** because at no
    release did today's check have a chance of more than 1 % for a false alarm (P-272).
  - *Gaps.* A separate check of the 28 development plans found no path that touches, now with the hand-over from arm to
    arm included. There the arms come as close as 1.9 mm to each other with the two-layer grip. With the one-layer grip it
    is 12.9 mm, and the smallest gap of all is then 12.1 mm, arm to stand (geometry only; P-261, P-265, P-274, P-275).
- **Fourth pilot (PR4): 10 of 10 tours passed, unscored (P-281, P-287).** Ten fresh tours of six random moves, one-layer
  receives only, with the angle and a more patient drop check on in every tour. No exception, no stop; both judges agree.
  Largest twist in a turn 1.78° (limit 2°); the drift of the other layers came closer still, 0.974° (limit 1°),
  and the angle does not make it smaller (D73). Limits: ten tours still fit a failure rate of up to 31 % per tour (95 %); there
  is no comparison without the angle; the new part of the drop check never had to act. The owner confirmed
  the pass (P-288). **The same robot fails one known development tour:** 887114 ends with 2.12° (P-271, P-285).
- **Dropping the cube on purpose (P-294, unscored, without aiming):** the robot stopped at all ten dropped cubes. At an
  early release of a one-layer cube the drop check alone did not see the drop; the watch that follows it did.
- **Rules and robot program frozen (2027-01-01, P-312).** The [pre-registration](experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md)
  is in force: 30 scored tours, 20 without and 10 with a planned fault. All 30 must be good, and two separately written
  judging programs must agree. The 30 plans are made; no draw had to be replaced (P-307). What belongs to it:
  - two limits of the maker's data sheet are not kept: arm A's joint 2 goes to 120° instead of 116° (in 6 of 153 carries),
    arm B's wrist is commanded back at up to 565°/s instead of 180°/s. A real arm could not fly these tours as they are (P-303);
  - the scored sequences were planned offline on 2026-12-24, before aiming was decided, and the turns of the 20 tours
    without a fault were counted. The count was used in the chances reckoned for aiming; whether aiming would have been
    added without it cannot be shown;
  - the chance that no turn goes above 2° is put at between about 1 in 2 and 3 in 4. One bad tour fails the test;
  - with the drift counted, too, the chance of at least one bad turn in the 20 tours is about 1 in 3 (4 to 68 % fits the records; D73);
    a second reading has 38 %, and 43 % with the turns of the other ten tours;
  - the best guess for a pass, all dangers together: a little above 1 in 3; fair ways to reckon give 1 in 4 to 1 in 2 (D76);
    when the robot drops the cube on purpose, the decision to stop is judged, not the arms standing still;
  - the cube's place after the pick-up was up to 2.19 mm off in round 4 (limit 3.0 mm). An earlier line here gave 2.85 mm and about 5 % in 20 tours; that counted development starts with twice the range of the scored run (corrected in D73).
- **Five practice tours with planned faults, flown after the freeze: four passed, one failed (P-316, unscored).** In the failed
  tour the robot handled the planned fault as it should. Much later the drop check stopped it although the cube was held
  firmly: the force had not settled when the check's time limit ran out ([D80](experiments/D80_tf1_false_stop/FINDING.md)).
  With today's check that is 1 false stop in 100 releases, and the scored test has about 166. So the best guess for a pass
  above is too high for the robot as it is.
- **Next:** the scored run does not start with this program; the owner chose to repair first (P-319). A longer drop check is
  written on a development branch. Tried on deliberate drops, it was never needed there, so those say nothing about it; they
  did show that the check, old or new, misses a cube that lies in a hand without being pressed (P-320). A first test of a
  straighter grip of arm B was not decided (P-318), a second one is under way. A repaired robot needs a new practice round
  and a new freeze, which are not approved yet.

**Phase 5 — perception:** not started as a gate. Two unscored preparatory studies exist (a
[camera placement study](experiments/D21_camera_placement/README.md) and a
[colour reader prototype](experiments/D27_colour_reader/README.md)); no camera feeds any controller. On development
branches (not merged, unscored): a cube-state estimator that answers "unknown" when unsure. It has reported no
wrong cube state in any test so far, though single stickers were read wrongly in some. On the simulated states used
to develop it, with realistic noise, two camera views combined read 63 of 66 cases (22 states, three noise draws each);
one view mostly answers "unknown" (25 of 78 cases read, 26 states). With harsher noise nothing was read. This is not a
test on new states. Finding out from pictures where the cameras stand: the first test on rendered pictures was **not
passed** (P-237). A second one, judged by a new check made after that failure, was passed once, and a camera moved on
purpose was noticed (P-249, P-252). That is one run in
simulation, a pass had been expected, and it says nothing about how often it would work.
A small trial, R6, then used three setups in which the cameras had been moved a little: **all three were accepted and
good** (P-273). The cube was at most 0.043 mm off (line 0.35 mm). **No rate follows:** three of three still allows a true
rate of refusals of up to 63 %. What belongs to it: the new check is the third development after the failed first test
and would accept that test's data; the cube has come out 0.23 to 0.26 % too small in all five calibrations so far, for an unknown reason; the lists
of arm positions were checked beforehand, and the result holds only for such lists; the arms count as exact; the first
pictures taken again had nothing to find; the cameras were moved by at most 1.5° and 1.5 %, not by the 2 to 5 of the
planned large test; none of the three breaks the plan's old lines for each camera; an older check refused all three; no
gate item is met. A second reader agrees with the result (P-275). A [G5 plan](experiments/PHASE_5_G5_PLAN_DRAFT.md) and a
pre-registration are drafts, not approved.

**Phase 6 — complete solving:** not started. Offline tools exist on a development branch (scramble-to-plan pipeline,
judging code, attempt registry, reproducibility checks), reviewed independently three times. Inside its
safety layer the plan compiler has made one stored six-turn plan again exactly; its first start there had failed (P-250,
P-263). That says nothing about a whole solve. No solve has run.

**Not yet done:** the scored G4 run, camera-based state (Phase 5), complete solves (Phase 6) and the evaluation
release (Phase 7). No autonomous cube solve is claimed. A
[feasibility estimate](docs/G6_FEASIBILITY_AFTER_D10_2026-12-12.md) shows why: a complete solve needs about 100 robot
operations, and for an 80 % solve rate the per-operation failure rate would have to fall about 23-fold from the first
pilot's 5.2 % (about 7-fold from the second pilot's 1.5 %).

## Check the results yourself

The results of G1 and G2, the numbers behind G3's closure and the four unscored G4 pilots can be checked from the
committed records, without a simulation and without a GPU. You need Ubuntu 24.04 (native or WSL2), Python 3.12,
[uv](https://docs.astral.sh/uv/) 0.13.5, more than 5 GB of disk and about 2.1 GB of free memory for the G1 check. The
download is more than 2 GB; [docs/REPRODUCE.md](docs/REPRODUCE.md) has a smaller one.

```bash
git clone https://github.com/Abdullah-Muz/Rubiknetic.git && cd Rubiknetic      # full history: the checks need it
UV_PROJECT_ENVIRONMENT=~/.venvs/rubiknetic uv sync --locked --python /usr/bin/python3.12
PY=~/.venvs/rubiknetic/bin/python
$PY -B tools/verify_g1.py                    # expected: PASS, report equal to RESULTS.md, exit 0
$PY -B tools/verify_g2.py --no-artifacts     # expected: 128 scored, 0 failures, exit 0
$PY -B tools/verify_g3.py                    # expected: 53 of 53 documented numbers, exit 0
$PY -B tools/check_readme_claims.py          # other numbers on this page: 20 of 20, exit 0
```

What this does not do: the G2 check above leaves out 35 input files (robot model, one magnet table) that are not in the
repository. Running a simulation again needs those files too. How to rebuild them is described; nobody has done it from
start to end and compared the result. All of this was tried on the project's own machine only. Expected outputs, the G4
pilots and all known gaps: [docs/REPRODUCE.md](docs/REPRODUCE.md).

## License

Licensed under the [Apache License, Version 2.0](LICENSE). Third-party material keeps its own licence and attribution; see [NOTICE](NOTICE) (for example, the OpenAI robogym cube files under `experiments/D9_openai_baseline/robogym/` are MIT-licensed). Third-party CAD used during development is not included in this repository.

## Credits and naming

An independent educational/research project, not affiliated with or endorsed by the owners of the Rubik's Cube brand, UFACTORY, or Google DeepMind. “Rubik's Cube” is used descriptively. Original work and third-party assets must retain their respective licenses and attribution.
