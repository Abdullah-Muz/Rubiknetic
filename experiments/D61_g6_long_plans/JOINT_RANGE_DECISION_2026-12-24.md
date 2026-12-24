# The joint ranges of the simulated arms: an approved choice that was not carried out

2026-12-24. DEVELOPMENT; UNSCORED. For a decision of the user; **this note recommends nothing.** No simulation, no compile, no MuJoCo; all records read only. Scripts: `joint_kinematics.py`, `joint_range_study.py`,
`test_d61_joint_ranges.py`; numbers in `results/joint_range_study_2026-12-24.json`. Rows and lines: `main` at `49cac47f`. PR3 ended with a mechanical PASS under exception V8, not accepted by the user yet.

**In short.** The choice was approved, its condition was met, and no later text drops it. In use are the wider ranges. No signed-off result has a recorded joint angle outside the narrower ones; in the unscored pilots 10 of 26 tours do,
always arm A's joint 2 (120 instead of 116 degrees). Plans inside the narrower ranges seem possible, but the change would reach further than these carries and would end PR3's role.

| Joint | In use (robot description) | Data sheet of revision 1305 |
|---|---|---|
| 2 | -118 to 120 degrees | -117 to **116** |
| 4 | -11 to 225 | **-6** to 225 |
| 6 | -97 to 180 | the same |

(`PHASE_2_ROBOT_MODEL_FINDINGS.md`, lines 89 and 90.)

## 1. Was it approved, and was it dropped later?

`FACT`, exact words:

| Where | Words |
|---|---|
| P-17, log line 95, approved 2026-11-13 | "Robot model choices approved: ... **narrow J2/J4 to the 1305 spec if the arms are 1305+**" |
| `P2_robot_model/README.md`, table 1 (c) | "**off by default** ... **user-approved as a flag until the revision is confirmed**" |
| P-96, line 175, approved 2026-11-26 | "(3) **Hardware revision 1305+** is the G2 model's revision." |
| P-97 (4), line 176, approved 2026-11-26 | "18 R2 requirements kept". The accepted table (`G2_STEP2_GRIPPER_FINGERTIP_PROPOSAL.md`, line 104) keeps "**R2-15 joint envelope (now 1305+)**" |
| R2-15, `PHASE_2_REQUIREMENTS_FROM_PHASE_1.md`, lines 283-294 | "joint ranges per `--clip-1305-spec-limits` (J2 −117…116°, J4 −6…225°, J6 −97…180°)"; "Any trial whose commanded or measured joint state leaves the intersection is flagged." |
| header of the model in use | "J2/J4 1305-spec ranges: off (URDF ranges)." |

- `FACT`: on all branches (72 references, searched for "1305", "J2/J4", "joint range" and "URDF range") only four log rows name the revision or these ranges: P-17, P-62, P-96, P-114. P-62 and P-114 say nothing about ranges. The pre-registrations of G1 to G3, G2's seven reviews, G2's report and the G4 plan drop,
  defer or replace nothing; G2's plan says only "Two xArm7 1305+". No tour or trial was flagged as R2-15 asks.
- **Confirmed** (`INFERENCE` from these texts): the choice was approved twice (P-17, P-97) and not carried out. "Off by default" was meant for the time before the revision was known.
- **The other reading:** P-17 says "if the **arms** are 1305+". No real arms exist, and `G2_STEP1_MODEL_SOURCE_STATUS_2026-11-26.md` (lines 33-34) still called "the user's hardware revision" pending; P-96 fixes the *model's* revision. P-97 (4) and R2-15 speak against this
  reading. Only the user can say what was meant.
- **Found beside it** (`FACT`): the same table keeps **R2-17**, "The controller enforces arm joint speed ≤ 3.14 rad/s ... any violation fails the trial". Arm B's way back after a turn commands up to 565 degrees/s (`ARM_B_LAST_JOINT_2026-12-24.md`). No text drops R2-17 either.

## 2. How far does it reach?

`FACT`. Degrees; "outside" = outside -117 to 116 (joint 2) or -6 to 225 (joint 4). Joint 6 is never outside (14.5 to 161.7).

| | What is recorded | Arm A, joint 2 / 4 | Arm B, joint 2 / 4 | Outside |
|---|---|---|---|---|
| G1 | no robot arms | - | - | none possible |
| G2, 138 records | the posture at the grasp, in 118; the 20 holds have none | -0.7 / 17.9 | -8.0 to -4.5 / 8.1 to 11.9 | **0 of 118** |
| G3, 2,019 files | **no joint angle at all** | - | - | unknown from records |
| D26 | the three plans; no angles in the runs | -58.5 to 67.0 / -1.7 to 110.0 | -43.3 to 66.2 / 0.3 to 125.4 | 0 |
| D10 | compiled plans | -58.5 to **120.0** / -1.7 to 110.0 | -43.3 to 66.2 / 0.3 to 125.4 | **2 of 6 tours**, 2 of 28 carries |
| PR2 | the same | -63.2 to **120.0** / -1.7 to 110.6 | the same | **3 of 10 tours**, 6 of 53 carries |
| PR3 | the same | -63.2 to **120.0** / -1.7 to 110.6 | the same | **5 of 10 tours**, 9 of 51 carries |

- **Joint 4 is never outside, in no plan and for no arm.** Joint 2 is outside only for arm A, on one kind of carry.
- Measured angles are stored nowhere. For D10 to PR3 they are the planned ones; PR2's and PR3's records show arm A's commands within 0.6 degrees of the plan at the start of every move. Arm B's receives hold its posture at the grasp only.
- **G2 and G3 (`INFERENCE`):** both use one layout. Arm A stands still; arm B moves 40 mm to and fro. My kinematics gives its joint 4 as 8.1 at the grasp and **0.4** when it stands back, 6.4 degrees inside the narrower range. The pushes of G3 moved arm A's hand by 4 to 8 mm (P-166),
  far less than its 24 degrees of room.
- **Signed-off results:** G1 not touched. G2 (P-144) and G3 (closed as neutral, P-166) are **not touched in what they found**. Only G2's stated margins are measured against the wider range: arm B 19.1 degrees would be 14.1, arm A 28.9 would be 23.9.

## 3. What would the correction cost?

**The tool.** My own kinematics from the published lengths of the xArm7 (written down from memory, therefore tested first; the hand's offset from one stored pose, the 120 mm base height also from the stored poses). `FACT`: it repeats 360 stored poses of each arm within **0.018 mm and 0.002 degrees**, and all 18 different
stored carries, 37 postures each, within **2e-9 rad**. It knows nothing about collisions.

**Which steps need the wider range?** `FACT`: of the 17 registered steps only the carry `n-x:y+y -> n+z:y-y` (arm A turns the cube from the standard grasp to the grasp from above): 17 of its 28 uses were outside, 11 inside, depending on the posture in which it began. No handoff or turn needs it;
receives are touched only because arm A starts from there. All stored solutions of the 8 grasps in use lie inside (24 of 24).

**Other joint solutions?** `FACT`, kinematics only:
- All 17 carries can be solved again inside the ranges, from the same start and with the compiler's own method. They end at 116.0 degrees, exactly on the new limit; no joint differs by more than 12.7 degrees, no joint's place by more than 39 mm. The retreat after them is solvable in all four directions.
- The grasp from above has solutions with up to 75 degrees of room (44 of 104 found have more than 10).
- `INFERENCE`: whether the changed carries keep their distance is **open**. The old ones had at least 14.7 mm to the nearest part and 53.7 mm to the stand (D10 has no figure for the stand); a shift of up to 39 mm can use that up. Only the compiler can tell.

**The change does not stop at these carries.** `INFERENCE` from repeating the search: arm A's start posture, the same in G2, G3 and all G4 tours, comes from the one of six starts whose search passes through the region that would be cut off. With the narrower ranges that start ends elsewhere, and another one would most likely be chosen:
same place of the hand, other elbow. Then **every** plan begins differently. From three of the six possible start postures the critical carry works with joint 2 below 8 degrees, from the other three it fails. Arm B's posture does not change.

**If this kind of carry were taken out instead** (`FACT`, planner only; nobody proposes it here):

| Mean per tour | 6 turns, 200 offline draws | 19-20 turns, 100 solver solutions |
|---|---|---|
| today: handoffs / carries / operations | 16.8 / 5.2 / 29.0 | 57.3 / 18.1 / 96.2 |
| without the carry `x -> z` | 18.3 / 5.3 / 30.6 (**+5 %**) | 62.1 / 18.1 / 101.0 (**+5 %**) |
| without both carries to the grasp from above | 22.8 / 8.2 / 38.0 (+31 %) | 79.0 / 29.3 / 129.1 (+34 %) |
| plans that do not exist | 0 of 200 in all three | 0 of 100 in all three |

118 of 200 short and 90 of 100 long plans use the critical carry today.

**Work** (`FACT` for the past): a new model file, all plans compiled again (18 to 20 minutes for one of six turns, `plan_provenance.py`), a new pilot (PR3 took 39 hours beside another program), and whatever rests on it.

## 4. What would become invalid by the rules?

| | Rule (`FACT`) | Consequence |
|---|---|---|
| **PR3** | P-210 (2), line 289: "Any change under the frozen controller paths (the 41-entry list, P-201 (1)) voids PR3 as the pilot of record." `layout.py` (names the model file, line 53) and `build_model.py` are on that list (`tools/post_pilot_check.py`, lines 53 and 63) | **void** if either file changes. If only the generated file were replaced under its old name, no listed file would change, but its SHA-256 is part of the run's manifest (`E9_scored_g4/run.py`, `artifacts`): PR3's records would belong to another model (`INFERENCE`: the same result). P-210 also says that no fourth round follows *a failed* PR3; a new pilot after a voluntary change is not regulated |
| **Compiled plans** | each plan is hashed and must be what the frozen compiler gives (P-192 NR2 a, `scored_list.py` R10) | all to be made again |
| **G2's sign-off** | P-141, line 220: "After the freeze, frozen files are never edited"; P-144, line 223. The model is fingerprinted | no row withdraws the sign-off; it stays valid for the model it names. `build_model.py` and the model file are G2's as well: a changed file under the old name would make `tools/verify_g2.py` fail. Because of the start posture, G2's runs would **not** repeat bit for bit with the new model |
| **G3** | P-166, line 245, closed as neutral | nothing to withdraw; its comparisons hold for the model used |
| **G1** | P-95, line 174 | not touched |
| **G4's frozen paths** | `compile.py`, `layout.py`, `build_model.py` (`E9_scored_g4/run.py`, lines 130, 164, 168) | the freeze has not happened; the edit would have to come before it |
| **G5, G6** | nothing scored | plans and studies made with today's edge set would have to be repeated |

## 5. If the ranges stay as they are

`PROPOSAL`, what would have to be amended and disclosed:
1. **A new decision row** that replaces the clause of P-17 and, for this point, R2-15 under P-97 (4): which ranges apply, why, from when, and that it was decided **after** D10, PR2 and PR3 had been seen. It should also settle R2-17 (joint speed).
2. **R2-15's own rule:** the tours outside the narrower ranges are to be flagged: 2, 3 and 5 tours of D10, PR2 and PR3; later the number for the scored run.
3. **G4's plan:** a limit in section 12. A draft exists (`G4_LIMITS_FOUND_AFTER_PR3.md`, limit 19, branch `g7-stranger-test`). "Feasible" would mean: inside the model's ranges.
4. **README, line 49**, and the technical report: "revision 1305+" must not stand alone, because the ranges are not those of that revision (drafts on the same branch).
5. **G2:** `VALIDATION_PLAN.md` line 54 ("validated ... limits", margins 19.1 and 28.9) is signed off and is not edited; the new row should give the margins against the data sheet (14.1 and 23.9 at the grasp).
6. **`P2_robot_model/README.md`, (c):** "until the revision is confirmed" has been overtaken by P-96.
7. Any statement about real arms: 17 of 132 pilot carries could not be made as planned by an arm that ends at 116 degrees.

## 6. The strongest argument for each side

| For carrying out the approved choice | For leaving the ranges and disclosing it |
|---|---|
| The user approved it twice, and the project's own rule says that approved choices are not changed silently. The model is called 1305+, and half of PR3's tours use a posture which that arm does not have. The scored run has not begun: later the same correction would cost a signed-off gate | The gate is about a simulation, and the wider ranges are the manufacturer's own (robot description and developer manual). No signed-off result depends on the difference. A change after three pilots gives up the only pilot that passed, for four degrees on one kind of carry, and moves the start posture of everything that was tested |

## 7. Not checked

Collisions, distances and the compiler's choice with narrower ranges; measured joint angles (stored nowhere); G3's angles; G2-1's holds (no posture stored; the same layout by the code); D28's development tours and the fault tours; the scored draws; whether the data sheet's ranges changed since the access noted in the source register.
Arm A's new start posture is an inference: which of the starts wins depends on errors of about 1e-7.

## 8. Added 2026-12-24: the speed limit R2-17

R2-17 (`PHASE_2_REQUIREMENTS_FROM_PHASE_1.md`, lines 308 to 315): "The controller enforces arm joint speed ≤ 3.14 rad/s and gripper finger speed within 15–225 mm/s". 3.14 rad/s = 180 degrees/s. Script: `joint_speed_study.py`, tests: `test_d61_joint_speed.py`, numbers:
`results/joint_speed_study_2026-12-24.json`. No recommendation.

**Commanded speeds in PR3** (largest joint, degrees/s). `FACT` from code and compiled plans for arm A and for arm B's joint 7; `INFERENCE` for arm B's joints 1 to 6, which follow a path of the hand by torque (own kinematics). Corrections of a few millimetres are left out.

| Movement | Largest | Joint | Cube |
|---|---|---|---|
| **B: way back after a turn, one second** | **142 / 283 / 424 / 567** for 90 / 180 / 270 / 360 degrees | 7 | held by A. B's hand is open but **still around the turned layer** |
| A: carry | 151 | 7 | held |
| B: turn | 141 | 7 | layer held |
| B: pads turned by 90 degrees | 94 | 7 | not touched by B |
| A: transit, empty | 72 | several | not touched by A |
| B: way to and from a turn on ±y | 54 | 4, 5, 7 | not touched by B |
| B: 100 mm up or down (making room) | 39 | 6 | not touched by B |
| A: retreat | 20 | 2 | just let go |
| A: closing in / B: in and out by 40 mm | 14 / 13 | 1 / 2 | not yet touched |
| B: correction before a handoff | 9 | 7 | held |
| A: pick-up, pushing by 6 mm (not in G2) | 4 | 5 | touched |

**Only one movement is too fast: the way back of arm B's last joint** (`two_arm.py`, lines 813 to 821: always one second, whatever the angle).
- `FACT`, PR3: 60 turns, **29 too fast, in all ten tours** (0.6 to 6.4 s would have to be added): 11 half turns with 180 degrees back, 9 half turns with 360, and **9 quarter turns with 270**, after the pads had been changed twice. The other 31 stay at 142.
- `FACT`: while it happens, arm A holds the cube and arm B's fingers are open for 0.3 s already. The records show no contact effect: the pieces turned by at most 0.06 degrees (PR3) and 0.09 degrees (G2) in this time.

**Fingers.** `FACT`: the real opening is recorded at 200 Hz in PR3 (width between the fingers). Largest: **139 mm/s** when B lets go after a turn (the target jumps, the drive limits itself), 79 mm/s at releases, 77 mm/s when closing. **Never above 225** in 388 phases. Below 15 mm/s is only the slow release on purpose
(commanded 2 mm/s, `handoff.py` line 65). Word for word that is outside "within 15–225"; R2-17's own acceptance test names only the 225. G2 recorded no openings.

**Real joint speeds.** `FACT`: no record of G2, G3, D26, D10, PR2 or PR3 holds a joint speed or a series of joint angles. One bound can be derived: the controller's torque cap grows with the measured speed (`two_arm.py`, 567 to 576), and the recorded torque of PR3's nine ways back over 360 degrees was possible only
above **334 degrees/s**. So the limit was really exceeded there, not only commanded. For the ways over 180 and 270 degrees the bound proves nothing (6 and 57). `INFERENCE`: in the one-joint model the joint follows the command within 2 degrees/s.

**G2.** `FACT`: **59 of its 128 scored trials** contain a half turn, 101 of 368 scored turns, each with 180 degrees back in one second, commanded at 283 degrees/s (G2-3: 20 of 20 trials, G2-4: 39 of 40; the holds, G2-2 and the negative tests: none). All 59 passed by G2's own plan, which has no speed criterion. Of the trials that were
only reported, 8 of 10 have one.

**What a limit would change.**

| | |
|---|---|
| Time for one way back at 180 degrees/s at most, same shape | 1.57 / 2.36 / 3.14 s instead of 1 for 180 / 270 / 360 degrees: **+0.6 / +1.4 / +2.1 s** |
| Per tour | PR3: **+3.8 s on average** (0.6 to 6.4) of about 532 simulated seconds, +0.7 %. First draws of G4's 20 clean tours: 46 such ways back in 19 tours, +2.4 s on average |
| File | `two_arm.py`: on the controller list (`tools/post_pilot_check.py`, line 53), G4 frozen path (`E9_scored_g4/run.py`, line 164), G2 frozen path (`E8_scored_g2/run.py`, line 54). `residual_arm.py` (line 382) counts on the same second for its phases, without effect when the learned part is zero, as in G4 |
| Rules | P-210 (2), log line 289: voids PR3 as pilot of record. P-141, line 220: G2's frozen files are not edited. Compiled plans hold no times and would stay valid |
| Does it act while the cube is touched? | not by arm B; arm A holds the cube 0.6 to 2.1 s longer. `INFERENCE`: every later step would start later, so runs would not repeat bit for bit |

**Figures in `docs/G4_DECISIONS_AFTER_PR3.md` (`g7-stranger-test`, `3d5182d6`).** 283 and 565 degrees/s are **right** (567 with the small corrections); 565 is 3.1 times 180. To correct:
1. Line 6, "every half turn uses the speed": true, but **quarter turns do as well** after the pads were changed twice: 9 of PR3's 29, at 424 degrees/s.
2. Line 6, "up to three times too fast": 3.1 times; "about three times" is exact enough, "up to three" is slightly too low.
3. Line 61, "the speed of the fingers; that was not checked": checked now, never above 225 mm/s in PR3.
4. Line 68, "about 2 s of simulated time to a turn at most": right (2.1). Per tour it is 3.8 s on average.

In `docs/G4_LIMITS_FOUND_AFTER_PR3.md` (same commit), line 42, "with the hand open and **away from the cube**" is **wrong**: the hand opens, turns back while still around the layer, and only then moves away. The 424 degrees/s are missing there too.

**Not checked:** real speeds of all other joints; the corrections of a few millimetres; retries and fault tours; accelerations; the finger speeds in G2, D10 and PR2.
