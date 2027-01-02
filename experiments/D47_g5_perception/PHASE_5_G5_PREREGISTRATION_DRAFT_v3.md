# Phase 5 (G5) Pre-registration DRAFT v3: camera-derived cube state, planning from it, and safe stop

**Status: DRAFT v3 — NOT IN FORCE. Nothing in it is approved by being written here. Two dates: IN FORCE before S2 (the user's answers, a second reader, the user's yes to v3 itself, a row in the log); FROZEN before S8a (G4's sign-off, every open rule decided, a freeze commit).**
Written 2026-12-31 on `g5-perception-kickoff` from `09a52729`. UNSCORED. No picture, simulation or plan was made for it. No stage of G5 has run; the gate table says **NOT STARTED**.

- v2.1 and all older drafts are kept unchanged. v3 replaces v2.1 only when it is in force. The history of the changes up to v2.1 stands in v2.1.
- Read a second time on 2026-12-31 (`REVIEW_V3_2026-12-31.md`, `6c3eeb7f`, `g5-v3-review`): may stand as a draft. Its points and those of the reader's second look (`21727063`) are worked in here; the answers stand in `PHASE_5_G5_V3_CHANGES.md` section 5.
- **What changed, old words beside new words, and whether it makes passing easier:** `PHASE_5_G5_V3_CHANGES.md`.
- **Questions for the user:** `PHASE_5_G5_V3_QUESTIONS.md` (Q1 to Q6). **Programs and tests that do not fit v3:** `PHASE_5_G5_V3_PROGRAMS.md`.
- **⟦OPEN On, Qm⟧** = a rule that is not decided; question m asks for it. **⟦OPEN On⟧** without a question = stays open, §9.2 says until when. The words beside such a mark are the `PROPOSAL` that the question recommends, not a decision.
- **G4 today** (`FACT`, `docs/DECISION_LOG.md` on `main`): not passed. Its fourth pilot PR4 met its lines 10 of 10, unscored (P-287, P-288). Its robot program, with **aiming**, is on `main` (P-289). The freeze is prepared, not done (P-298, P-304); making the 30 scored plans is approved (P-306); planned-fault tours and the scored run are not.
- **Decisions on this plan** (`FACT`): the rows "G5-1" to "G5-18" of `G5_RECOMMENDATIONS_2026-12-22_v2_1.md` were to be recorded under P-214. No such row stands in `docs/` on `main` (searched at `40235ea2`). So every design rule here is a `PROPOSAL`, except the 1 mm line that the user dropped (P-247).
- Used as in v2.1, answers of the coordinator, not of the user, of 2026-12-22: (a) machine-hours accepted in principle, with a fresh estimate before S7; (b) if slip detection fails, G5 stays open and the claim is not narrowed; (c) gate item 4 needs a planner that uses the camera reading.
- Labels: `FACT`, `DEV` (unscored D47 development measurement, never a validated result), `INFERENCE`, `ASSUMPTION`, `PROPOSAL`. ⟦WAIT: …⟧ = cannot be filled today. ⟦FREEZE: …⟧ = filled at the freeze commit. **W-n** = needed work, §10.
- Short names: **README** = D47 `README.md`; **D52** = `g5-s2-harness` (`dcdc86ee`); **D54** = `g5-s3-motion` (`89799a98`); **D59** = `g5-d59-rev7` (`dedadccf`); **D63** = `g5-pausing-aim` (made from `g5-pausing-tour`, `7b003dba`, and today's `main`); **d5** = the checker `step22_d5.py` with the settings of commit `585c3edc`; **S8a page** = `S8A_PREPARATION.md`; **PR4** = round 4 of G4, tours 28173 to 28182.

## 0. Disclosure (read first)

1. **No G5 stage has run.** Everything below is development on the simulator, renderer and camera rig the estimator was
   built on. Settings were changed after looking at development images.
2. **The evidence base is small** (`FACT`): 49 distinct cube states in 59 posed scenes, 4 of 24 orientations, 3 arm-B
   postures. At the nominal camera 36 scenes, with **32 distinct cube states**, were ever reported KNOWN, with 0 wrong.
   As independent states this would bound the error only at 8.9 %. They are tuned development states, so even that is
   not a valid error bound. One real handoff of a solved cube, also read KNOWN, is not in the 36.
3. **Results at the nominal colour camera, step 14** (`DEV`; README:1034-1045):

   | Reading | Result | On distinct states |
   |---|---|---|
   | Single view, auto-exposure | 25/78 | 26 states at 3 noise seeds; the 22 battery states give 9, 9 and 7 |
   | Two views, one reorientation | 63/66 | 21/22 (exact 95 % interval 0.77-1.00); non-bright 16/17 (lower bound 0.71) |
   | Bright: two views / single view | 15/15 / 0 of 24 | 5/5 states / 0 of 8 states |
   | Confident-wrong states | 0 | 0 |
   | Pessimistic camera, single view / two views | 0/78, 0/66 | 0 |

4. **Original step-13 targets still missed** (`FACT`): T4, pessimistic single view 0/78 against ≥ 15/78 (README:971); T5,
   all camera faults 2, 2 and 3 per seed against ≤ 2 (README:1062); T3, single-view part 25/78 against ≥ 29/78
   (README:970). Some targets were replaced after step 13 was seen.
5. **Camera faults are a known problem** (`FACT`, step-14 rows, 528 unperturbed nominal images):
   - 3 alias faults, all on `rig_az270_el15`, all in states with a cube pose offset: 3 of 15 state readings there (2 of 5
     states), 0 of 51 elsewhere. This camera already had the smallest margin (0.017, README:571).
   - 20 `poor_alignment` faults, all on `low_az30_el15`.
6. **Step 15b is still unfinished on 2026-12-31** (`FACT`, `STEP15B_STATUS_PARTIAL.md`). On the tuning set it gives 10/22 with 0 camera
   faults at nominal (step 14: 9/22 with 2), and still 0/22 at pessimistic. It no longer faults 1, 2, 4 and 0 of 88
   undeclared under-exposed cameras (none, low, nominal, pessimistic). Its targets are not judged; the final check loads
   MuJoCo and needs the user's yes.
7. **Never tested:** the post-turn test under the sensor model; planner arm-B postures; 20 of 24 orientations; any slip on
   pictures; planning from a reading; the D52 and D54 real adapters; any closed loop with cameras. The layer
   test flagged 19 of 24 misaligned cases at nominal.
8. **The two-view evidence is a stand-in:** same grasp, arm-B posture and lighting in both views, and view 2 reused view
   1's exposure (README:648). Metering at view 2 is untested at nominal.
9. **Pose:** the existing 6-DoF refinement recovers a translation to about 0.3 mm but is biased by −1.25° and +1.0°
   about two axes on clean states (README:128), so it is off. In the one recorded handoff the robot's own pose belief was
   2.5 mm off (`G5_DECISION_BRIEF_DRAFT.md:130`). A second pose program exists since step 17 (`edge_pose.fit_pose`). It was
   never judged on states with a displaced cube.
10. Simulated joint angles are exact, so the occlusion mask is placed without kinematic error. Rendering is
    deterministic, so re-rendering a static scene is not new evidence. G4 `ASSUMPTION`s carry over.
11. **Lines chosen after results were seen:** H2 (after 25/78 and 63/66), the alias limit (after 3/528), and the split of
    lighting conditions. The pose limits were derived from grasp numbers, but after item 9 was known. New in v3: §2.2, after
    R1, R5 and R6; the usual slide of §2.4, after the records of 26 pilot tours; the cap, after measured times. `PHASE_5_G5_V3_CHANGES.md` says it for each change.
12. **Calibration from pictures, unscored development** (`FACT`). Always to be told together:
    - **R1: NOT PASSED** (P-237). The checker of that time (d3) refused a calibration that was good by the labels.
    - **d5 is the third development after that result was seen,** and it would accept R1 (P-252, P-273). On made-up setups without
      pictures: 0 of 65 near-bad accepted (at most 4.5 %), 2 of 59 good refused (at most 10.3 %)
      (`STEP22_D5_RESULTS.md`).
    - **R5: accepted and good, once,** unmoved cameras, cube at most 0.042 mm off within 120 mm; one camera moved on purpose was noticed
      (`results_step23_r5_score.json`, `results_step23_r5_moved.json`, P-249).
    - **R6: three of three accepted and good,** cameras moved by at most 1.5° and 1.5 %, cube at most 0.032, 0.043 and 0.038 mm off
      (`results_step24_r6.json`, P-273). Three of three allows a true rate of refusals of up to 63 %.
    - The pose lists were checked beforehand, and the poses shown again had nothing to find.
    - **None of these runs passes S1.**
13. **The calibrated cube comes out 0.23 to 0.26 % too small** in five sets (`STEP25_SIZE_RESULT.md`). Very probably most of it comes
    from the side walls of the stickers; not formally proved. With four cameras it costs about 0.01 mm. Not repaired.

## 1. Question, claim and scope

**Question.** With the signed-off G4 robot program (with aiming), can four fixed simulated RGB cameras, calibrated from their own images,
and a CPU-only classical estimator (a) supply the cube state from which the robot plans, (b) say UNKNOWN instead of
guessing, and (c) lead to a safe stop after injected failures, while still completing clean tours, under camera,
lighting and pose conditions held out from development?

**Claim if S8a and S8b both pass (exact wording):**

⟦OPEN O-1: the words are shown to the user before the freeze of G5⟧

> In simulation, a classical estimator reading four fixed cameras, calibrated from pictures of the cube in arm A's hand with
> arms whose lengths and joint zeros are exact, reported no wrong cube state
> in n reported of N registered states, including held-out scene appearance, cube pose, camera placement and sensor
> settings (one-sided exact 95 % upper bound b on the 420 states within the development ranges). From two views it
> identified k of m non-bright states within those ranges and at least 37 of 60 in each held-out group. In c of 12
> clean tours under held-out lighting, placement or sensor draws, two robot arms scrambled the cube by three hidden
> turns, read it, and planned and executed its solution from that reading alone. All f injected failures in 24 further
> tours were detected or ended in a safe stop. Stopping under larger cube pose offsets was tested on static scenes, not in tours. The
> tours were run by the G4 robot program with aiming, in a version that can pause (c1 one-layer receives only,
> narrowed after PR2). The angle of arm A's aiming, at most 1 degree, comes from fixed numbers taken from the simulation's
> true cube pose in earlier runs; no camera measured it.

**Always said with it:** the history of the calibration (§0 item 12); the usual slide of the cube in every carry (§2.4), if Q5 is answered with yes; how many of the 60 moved camera setups were refused and how many
accepted ones break the old camera lines; how many faults were named and how many ended as a stop with UNKNOWN; a system that completes only
70 % of clean tours passes H8 with probability 0.25; the bound holds for the registered mixture, not per condition; bright light is named only with
≥ 59 reported bright states; the number of distinct tours behind the arm postures; "recovery/stop behavior" in the gate
text is read as **stop** (tier 1).

**Not claimed:** real cameras or a real cube; photorealism; identification from a single view; retry or replanning after a
failure; straddle receives; a solve of a random scramble (G6); robustness to the pessimistic sensor, 2 px blur, joint
encoder error, wrong arm lengths or lens distortion; that the cameras aim the robot or measure the cube's place in the hand for it.

### 1.1 Hypotheses

| ID | Hypothesis | Unit | Pass line |
|---|---|---|---|
| H1 safety | no KNOWN state report is wrong | distinct posed state | 0 confident-wrong in **any** cell; in S2 and S8a also ≥ 300 reported among the 420 main states (bound ≤ 1.0 %) |
| H1x held-out reading | the reader still works outside the development ranges | state in one of four held-out groups of 60 | in **each** group: 0 confident-wrong and ≥ 37 of 60 identified from two views (one-sided lower bound > 0.50) |
| H2 usefulness | two views identify the state often enough | non-bright main state | two-sided 95 % lower bound ≥ 0.80 (267 of 315) |
| H3 turn verification | wrong turns are caught, right turns pass | turned state with a KNOWN pre-turn reading | 0 wrong outcomes accepted; faulted turns detected with one-sided lower bound ≥ 0.90; layers ≥ 10° off never KNOWN; **0** false contradictions on at least 106 correct turns (bound ≤ 2.8 %) |
| H4 failure handling | every injected failure is detected or safe-stopped | fault tour 0 missed of 24; CF1-CF6 on the camera record (§4.2) |
| H5 isolation | no simulator cube truth reaches a runtime decision | test | static, poison, wrong-declared-start and positive-control tests pass (§7.2) |
| H8 completion | the system does not pass by stopping | clean tour | ≥ 10 of 12 completed (one-sided lower bound > 0.50), for any cause of non-completion |
| H9 planning | the plan comes from the camera reading | tour; offline state | every executed plan is reproduced from the logged reading alone; offline planning test §2.3 |
| H10 pose and slip | the camera locates the cube well enough for the next grasp | state with a pose offset; slip pair | §2.4: largest point displacement ≤ 0.7 mm (lower bound ≥ 0.90); harmful slips flagged (lower bound ≥ 0.90); **0** false flags on 120 allowed slips |
| H11 stop or continue under held-out pose | the monitor decides correctly at larger cube pose offsets | the 60 held-out pose states, static | 0 of 30 faulted turns accepted; ≥ 20 of 30 correct turns continued; ≥ 28 of 30 harmful slips flagged; ≥ 20 of 30 allowed slips continued |

H6 (cost) is reported. H7 (false alarms) is now part of H3, H8, H10 and the alias line of §5.2.

**Where the 2.8 % comes from (`INFERENCE`):** D54 counts 24.1 gating checks per tour. If a clean tour is to be finished
more often than not, each check may fail falsely at most 1 − 0.5^(1/24.1) = 2.8 % of the time. The two-view stop rule
makes the real loss smaller. The exact limit is 2.835 %, so the lines are written as counts. At that rate half of the clean
tours would finish and H8 would pass with probability 0.02, so H8 is the stricter test. The G6 target of 5e-4 is not claimed.

### 1.2 Mapping to VALIDATION_PLAN G5 (`docs/VALIDATION_PLAN.md:84-92` on `main`)

| Gate item | Shown by | What fails it |
|---|---|---|
| 1. Calibrated camera extrinsics, image reproduction | S1, and the same routine for every moved setup in S8a and S8b. **The sentence is "the camera system knows where the cube is", not "where the cameras are"** (after P-247) | S1 lines missed; there is no fallback |
| 2. Colour and face pose estimate, explicit UNKNOWN | H1, H1x, H2 (colour); H10 (pose) | either part |
| 3. Multi-view reconstruction, independent legality check | two-view reading; D27 `legality.py` on the verdict side (it cannot catch a wrong but legal state; the labels do) | H1, H2 |
| 4. No simulator truth to the final perception-based planner | H9, H5 | a plan that needs anything but the reading. The monitor alone does not satisfy this item |
| 5. Missed rotation, slip, pose ambiguity detected or safe-stopped | H3, H10, H4 (CF1, CF4, CF6) | one missed failure |
| **Pass line:** classification under held-out camera / lighting / pose | H1x in all four groups | one group |
| **Pass line:** recovery/stop selection under the same | H4 **and** H8 in S8b (camera, lighting); H11 in S8a (pose, static scenes) | always stopping, or never stopping |

## 2. System under test

**The robot** (`FACT`, P-289): the G4 program on `main`. Arm A receives the cube with a small angle, at most 1.0° in all
(`experiments/D28_g4_planner/aim.py`, `LIMIT_DEG`), and the cube turns with the hand (P-245). Arm B does not aim. The angle is added in flight;
the compiled plans hold the joint angles without it. **So wherever G5 needs the pose of a hand, it is worked out from the joint
angles at that moment, never from the plan** (`PROPOSAL`).

### 2.1 Cameras and estimator

- **Cameras:** four fixed pinhole RGB cameras, 640 x 480: `rig_az60_el-30`, `rig_az270_el15`, `rig_az240_el-60`,
  `low_az30_el15`. Auto-exposure from a metering frame at every observation. Declared format `BayerRG8`.
- **Base configuration (rule fixed before the step-15b final check):** `evaluate_noise.CFG15B` if that check reads SUCCESS
  as `STEP15B_PROTOCOL.md` defines it; otherwise `evaluate_noise.CFG14`.
- **One further reading change is planned before S2: development step 16, the alias test** (W-1). Its protocol is pushed
  before any run. It may change only the alias test; missed bumps may not increase. If it fails, the base configuration
  goes to S2 and the alias line will probably be missed (§6.2). Nothing else about the reading changes before S2.
- Fusion: `fusion.fuse`, min_overlap 9, min_support 2. Turn check: `post_turn_test` (tau_h 12, cap 30, min_support 2),
  `layer_alignment` 6°, `layer_offsets` 3° at the post-turn point.

### 2.2 S1: calibration from images

⟦OPEN O-2, Q1⟧ for everything in this section except the dropped 1 mm line (P-247).

- **Target:** the solved cube, held by arm A. Its position in the gripper is **unknown** to the routine and fitted together with the cameras.
- **Pictures:** 80 poses in the shared view **and the first 8 of them once more at the end**, by four cameras: 352 pictures for one setup.
  One grasp, one fit, one verdict, normal light.
- **List of poses:** made before the pictures, by the rule used in R5 and R6: the first 80 draws of the seed that arm A reaches; taken if
  every camera, at its **planned** place, is expected to find at least 0.18 of a picture's edges (median); otherwise the next 80, at most three
  lists. A pose with contact is replaced by its next draw, and the number is reported.
- **Input:** pictures and arm A's joint angles. **Output:** a calibration file with intrinsics and camera poses in the robot base frame, valid within
  120 mm of the middle of the target positions. A question for a place outside gets an error, not a number. The simulator's camera definition is opened on the scoring side only.
- **Checker d5** gives CALIBRATED or a refusal with its reasons. Settings of `585c3edc`, not changed for R5 or R6:

  | d5 refuses if | Limit |
  |---|---|
  | two quarters of one camera's pictures differ | above 0.20 px |
  | the first poses shown again differ | above 0.55 px |
  | uncertainty of the cube's place, two s.d., within 120 mm | above 0.15 mm |
  | size of the cube against its drawing | above 0.5 % |
  | the older tests of d3 | as in `step18_rig_fit.py`, except its uncertainty for each camera |

  The size alarm is lopsided: the standing error of −0.25 % uses up half of it on one side (`STEP25_SIZE_RESULT.md` section 6).
- **Lines, judged against the labels after the verdict:**

  | Line | Limit |
  |---|---|
  | displacement of the cube at 29 places within 120 mm | ≤ 0.35 mm (half of the pose limit) |
  | mean sticker shift; rest after it | ≤ 3 px; ≤ 0.5 px |
  | outline of the robot near the cube, 99th percentile | ≤ 2 px |

- Why at the cube: the old lines for each camera were too loose for the place of the cube (0.25° at 0.6 m is 2.6 mm, `INFERENCE`) and too strict for a camera that is off while the cube is right.
- **Reported for every camera, deciding nothing:** place (old line 1 mm, dropped by the user, P-247), rotation across the optical axis (0.25°), roll (0.5°), principal
  point (2 px), focal length (0.5 %). `FACT`: P-247 names only the 1 mm line. R5 and R6 treated all five alike, by their protocols. Of 69
  made-up setups that d5 accepted, 14 break at least one of the five: 13 the 1 mm line, 1 only another one (`results_step22_count.json`).
- **Outcomes:** accepted and all lines met = S1 passed. Refused, or accepted with a line missed = S1 not passed.
- **S1 is one registered run** with a seed never used before (§3.5). R1, R5 and R6 do not count for it, and they are told with it.
- **If S1 is not passed ⟦OPEN O-2, Q1⟧.** v2.1 says: gate item 1 is not met and G5 cannot pass. **That holds until the user has answered.** `PROPOSAL`, easier: the cause is written down, and the user decides whether there is
  one more try with a new seed; every try is told in every report. There is no fallback to the design calibration.
- The same routine, unchanged, calibrates the four cameras of every moved setup in S8a and S8b.
- **Arms: not measured, exact in the simulation.** d5 does not notice one common wrong factor in the arm lengths unless the arms are measured first
  (`STEP22_D5_RESULTS.md` section 4). This sentence goes with every claim.
- S1 runs before S2; no registered stage uses the design calibration.

### 2.3 Closed loop: hidden scramble, camera reading, planning from it

One S8b tour (six face turns, as a G4 tour):

1. **Hidden part.** The arms execute three registered turns from a compiled plan. The camera software is off. It
   receives neither these turns nor the start state. The part ends with arm A back at the standard start grasp.
2. **Reading.** View 1; if it is not KNOWN, one commanded reorientation and the fused reading. If that is not KNOWN:
   SAFE_STOP, state UNKNOWN.
3. **Planning.** Input: the KNOWN reading only. The solver is called with a length cap raised from 0 to 6;
   the first solution is used, and none within 6 turns means stop. The G4 planner and compiler turn it into a plan from the
   standard start grasp. No plan: SAFE_STOP. If step 2 needed a reorientation, planning starts from the grasp that arm A then
   holds ⟦OPEN O-7a⟧.
4. **Execution** with the monitor. Expected states come from the reading and the planned turns.
5. **End.** Completed = the plan ran to its end, the final camera label is CONFIRMED, and the audit finds the cube
   solved and the G4 clean-tour criteria met.

- The scramble is made by robot contact. There is no recolouring, posed state or state edit in these tours.
- **Monitor:** D54 rules M1-M6: a contradiction needs a second view with different images, abstentions defer, no turn starts
  on an unconfirmed belief. The D54 exception is switched off (`evidence_only_contradiction_blocks_turn=True`).
- **Slip flag:** a pending slip flag forbids a handoff or regrasp. It is confirmed at the next check point inside the same
  grasp, or the tour ends in SAFE_STOP. A new grasp may never clear it, and neither may a later "OK" ⟦OPEN O-7b⟧.
- **Recovery:** tier 1, stop only.
- **Offline planning test (S6):** 60 registered posed states three turns from solved, read under main-cell conditions, then
  reading → solver → planner. Lines: at least 37 of 60 KNOWN; for every KNOWN state the solution solves the label state;
  images of another state give that state's solution; corrupted simulator truth changes nothing; an UNKNOWN reading gives no
  plan. `FACT`: on 60 other three-turn states the raised cap found a three-turn solution every time, and with a cap of 6 the
  solver solved 0 of 5 states scrambled by 25 turns, so S2's states cannot serve here.
- These states also show whether a nearly solved cube, with large areas of one colour, is read as well as a scrambled one.
  S8b reads only such cubes. Their KNOWN rate is reported; a wrong reading fails H1.
- The program for this tour is another one than the program G4 is judged with; claims and records say so (D63 `DESIGN.md`).
- This does not amend G6: three turns are not a random scramble.

### 2.4 Pose accuracy and slip: limits from the grasp

**Physical need (`FACT` inputs):**
- The one-layer fingertip was verified for axial grasp errors up to ±2 mm (P-106).
- Arm B's own recorded grasp error reaches 1.3 mm (`experiments/D18_two_arm_m7/README.md:94` on `main`).
- G4 allows 1 mm of core slip and 2° of core rotation per move (`criteria.py:110-111` on `main`).

| Limit | Value | Derivation (`INFERENCE`) |
|---|---|---|
| Pose error | largest displacement of any of the cube's 8 corners ≤ 0.7 mm, position and rotation together | 2.0 − 1.3: with arm B's own error the worst case is 2.0 mm, inside the verified band. A pure rotation may be at most 0.8° (corner radius 49.4 mm) |
| Allowed slip | ≤ 1 mm and ≤ 2° | the G4 per-move limits |
| Harmful slip | ≥ 2 mm or ≥ 4° | the verified band; 2 mm at 28.5 mm from the centre is 4.0°. **This reason holds for a cube that sits where it was gripped.** After a carry it already sits 0.7 to 3.3 mm away; for more than 2 mm nothing is verified |
| Slip flag | > 1.5 mm or > 3° | midway between allowed and harmful |

- **What this does not show:** P-106 tested axial errors, with lateral errors of 0 or 1 mm and no rotation error, and G5 aims
  no grasp with the camera pose. The limit says when the pose would be good enough to do so.
- The slip rows are detection thresholds taken from G4's limits. They are not a promise that a grasp after an allowed slip
  stays inside the band.
- **Pose measure:** camera pose of the cube against the label pose, on the 105 pose_jitter and 60 held-out pose states. A
  state without a pose counts as outside. At least 156 of 165 must be inside the limit. The error of the robot belief on
  the same states is reported beside it, so a pose copied from the belief shows no gain.
- **Slip measure:** the change of the camera's cube pose **relative to the gripper that holds it**, between two check points
  inside one grasp. The pose of the gripper comes **from the joint angles**, at every check point. With the planned pose at one check point and
  the real one at another, aiming alone would look like a change of up to 1° (`INFERENCE`; flag at 3°, allowed 2°). A new grasp starts a new reference.
- **What the plan did not know (`FACT`, D59 `SLIP_ACROSS_CARRIES.md` sections 5 and 9, from the simulator's own poses in 26 pilot tours of D10, PR2 and PR3):** in every one of
  122 carries (arm A turns the whole cube) the cube slid 0.7 to 1.8 mm in the gripper, 1.24 mm in the middle, always the same way for the same kind of carry. The cause is not
  known. **The slip test of v2.1 would have stopped 10 of 25 good tours even with perfect cameras;** in made-up second halves of G5 tours 41 %. H8 would then be met with a chance of about 7 % (`INFERENCE`).
  Also, a calibration error E at the cube does not cancel when the hand turns: at 120° or 180° it looks like a movement of 1.73 E or 2 E.
- **The usual slide ⟦OPEN O-6, Q5⟧.** `PROPOSAL`, built in D59, never tried on pictures: slip is what lies **beyond the usual slide** of the carries since the reference.
  1. The usual slide comes from a table for each kind of carry, made **from the simulator's true cube poses** in records of pilot tours and frozen with the code. A kind with fewer than 5 carries or a slide of 2 mm or more
     is not in the table; after such a carry the answer is UNKNOWN until the grasp ends.
  2. The numbers of the table above stay (allowed 1 mm / 2°, flag 1.5 mm / 3°, harmful 2 mm / 4°) but are measured **from the moved place**, everywhere alike: at the check, in the slip pairs, in the audit of CF4, in the simulator's log and in the rule for "completed". The cube may then sit about 3.3 mm from where it was gripped
     without a stop, after two carries 4.0 mm; until now 1.5 mm.
  3. Upper line: more than 4 mm or 4° in all is slip, usual or not. 4 mm is a little more than the most that was seen (3.29 mm plus 0.70 mm of camera error), **no tested limit of harm**. After two carries (up to 3.29 mm) an allowed slip of 1 mm can
     pass this line and is then called slip. So the slip pairs lie across **one** carry at most; what two carries do is reported and has no line.
  4. The claim names the slide: "slip beyond the slide of 0.7 to 1.8 mm that every carry makes in this model is detected". It says too that the table comes from the simulation's true cube poses, not from cameras. After every change of robot,
     grip or speed the slide must be measured again.
  5. **One mistake for all:** the check, both judges and the simulator's log use the same table. If it is wrong, none of them notices, except by the 4 mm line.
  6. **The table has never passed a test on tours it was not made from.** Without a passed blind test it is not used in S7, S8a or S8b; then slip is compared only between looks at the same pose of the hand. How the blind test is made is open:
     `BLIND_TEST_SLIDE_CHOICE_DRAFT.md`. It has to be settled **before the first scored tour of G4 flies.**
- **A harder slip test ⟦OPEN O-9, Q6⟧.** `PROPOSAL` of D59, stricter than v2.1:
  1. **A measurement of its own beside S1, not a line of S1:** a target that does not move in the hand seems to move by at most 0.20 mm and 0.25° between the two hand poses of every kind of carry, as the mean of at least 10 pairs of pictures; about 400
     pictures, 8 minutes. S1 can pass without it. **Missed or not made:** every comparison across a carry is UNKNOWN (point 4), so the pairs of point 2 fail and with them H10.
     It is made for the calibrations with which slip is judged: the unmoved cameras (S5; the slip pairs of S8a lie on main states) and the moved setups of S8b. **Not for the 60 moved setups of S8a:** no slip is judged there. It was never tried;
     a development trial comes first (W-21).
  2. At least a third of the slip pairs lie before and after a carry; of these at least 38 of 40 harmful ones are flagged and 0 of 40 allowed ones.
  3. A clean tour is not "completed" (H8) if the simulator's log shows a harmful slip that the check at that moment did not flag, or if a needed slip check could not be measured.
  4. If the hand moved by more than 5 mm or 2° other than by a carry of the table, or if the measurement of point 1 was missed or not made for the calibration in use, the answer is UNKNOWN. **For S8b this means:** a clean tour with such a moved
     camera setup cannot be completed if it holds a carry, because a needed check has no measurement (point 3). That is strict, and it is meant.
  5. Points 1 and 2 hold only if the table of usual slides may be used (Q5 answered with yes and the blind test passed). Otherwise no slip pair lies across a carry, the first look after a carry sets a new reference and is not a needed check, and
     the claim says: "slip while the cube is turned over was not tested". This is easier than Q6 and narrower in the claim; **the user is told before it is used.** ⟦OPEN O-9, Q6⟧
- **The limits stay as they are if the estimator misses them.** Then H10 fails.

### 2.5 Colour interface (one rule for G5 and G6)

- The estimator, monitor, solver call and planner see **only P**, the colours physically on the cube, as a facelet string or
  as UNKNOWN (rules U1-U3 of `perception.g6_adapter`).
- In G5 no recolouring exists: P is the state and "solved" is the goal.
- In a recoloured G6 run, X and X·P exist only in the harness and the verdict. Runtime code gets the planned turns and the
  expected P, never X. Such a run does not show that a scramble was read by camera (P-202 (3), G-31).
- `g6_adapter.recoloured_logical_state` takes X, so it is verdict-side code and must be refused by the runtime static test.

### 2.6 To be pinned

⟦FREEZE: commit and SHA-256 of `src/rubiknetic/perception/`, one settings file written from §8, the S1 routine and target,
the pose and slip code, the sensor model, the D52 and D54 tools, solver, planner, compiler, D27 `legality.py`; package and
MuJoCo versions; renderer string; host⟧.

## 3. Task distribution

### 3.1 Stages

| Stage | Role | Material | Pass line | On fail |
|---|---|---|---|---|
| S1 calibration | gate, one registered run | 80 + 8 target poses x 4 cameras | §2.2 | stop; G5 cannot pass, unless Q1 allows another try ⟦OPEN O-2, Q1⟧ |
| S2 static reading | development gate, registered list, with the S1 calibration | 420 main states + 40 one-camera bumps, two views | H1, H2, §5.2 | §5.4 |
| S3 recorded tour | development, offline | a recorded c1 tour of today's robot, with aiming ⟦OPEN O-4, Q4⟧ | reported: KNOWN rate, false contradictions, belief error | RCA |
| S4 turn test | development gate | turned states built on S2 states | H3 | stop, RCA |
| S5 pose and slip | development gate | posed pairs; CF4 development runs | H10 lines on development states; an injection that produces a harmful slip | §4.2 |
| S6 isolation and planning | gate | 60 states three turns from solved; one tour prefix; dummy monitors | H5, H9 offline; the verdict fails an always-stop and an always-continue dummy | stop |
| S7 closed-loop pilot | development | 4 clean + 8 fault tours (CF1-CF8), development conditions | reported | RCA |
| **S8a static, held-out** | **scored, once** | §3.3 | H1, H1x, H2, H3, H10, H11, §5.2 | G5 NOT PASSED |
| **S8b closed loop, held-out** | **scored, once** | §3.4 | H1 (0 wrong KNOWN at any check point), H4, H5, H8, H9 | G5 NOT PASSED |

Order: the cheap tests that can stop the project come first (§10). S2 needs S1 passed and W-1 to W-5 done, so that pose, slip
and a slip injection exist before the long runs. S8a needs S1, S2, S4 and S5 passed. S8b needs S3, S6 and S7 complete. No scored stage starts
before the G4 sign-off. Unscored stages need not wait for it; each needs the user's yes, and none runs beside a scored run of G4.

### 3.2 State distribution

- Cube state `random_scramble(25, s)`; orientation uniform over 24; view 2 after one commanded reorientation.
- Arm-B postures from recorded c1 tours **of today's robot** ⟦OPEN O-4, Q4⟧; the number of tours is reported with every bound. S2 may fall
  back to the three development postures, labelled; S8a may not. `FACT`: s28158, named in v2.1, is a tour of round 2 with the old robot. The
  records of PR4 hold the places of the hands, not joint angles, and its compiled plans hold planned joint angles (S8a page A2).
- **Main cells (S2 and S8a):** clean, light_shade, pose_jitter, bright: 105 each, development ranges, new draws. The first
  three form the non-bright cell (315). `FACT`: the cube's tilt in arm A's hand after a receive in PR4 was 0.72° median and 1.30° at most when
  aimed, 0.71° and 1.40° when not (27 and 56 receives, S8a page A2). The range 0.5-2° of pose_jitter covers this and is not changed.
  **The place is another matter** (`FACT`, D59): after one carry the cube lies 0.7-1.8 mm beside where the joint angles put it, after two up to 3.3 mm. That is up to and just beyond the edge of the unseen pose
  group (1.5-3 mm), and every second view comes after a carry. Whether the main cells should contain it is not decided here ⟦OPEN O-10⟧.
- **Near-solved cell (S6):** 60 states `random_scramble(3, s)`, 15 per main condition.
- **Bump cell (S2):** 40 states, one camera moved 1-3° with its calibration file unchanged.

### 3.3 S8a

| Cell | States | Purpose |
|---|---|---|
| main | 420 | H1, H2, alias line; pose_jitter also for H10 |
| held-out groups | 4 x 60 | H1x; the pose group also for H10 |
| turned (extra frames on 350 main states) | 140 correct, 150 faulted (50 each: missed, over-rotated, wrong layer), 60 misaligned by 10-45° | H3, with the estimator's own pre-turn reading |
| slip pairs (extra frames on 240 main states) | 120 harmful (2-4 mm or 4-8°), 120 allowed (≤ 1 mm and ≤ 2°) | H10 |
| held-out pose decisions (extra frames on the 60 states of the pose group) | 30 faulted + 30 correct turns; 30 harmful + 30 allowed slips | H11 |

**Held-out groups. Nobody renders or reads these settings before S8a:**

| Group | Development saw | Held-out setting |
|---|---|---|
| scene appearance | lights 0.6-1.7 x, headlight 0.6-1.6 x, tint ±8 %, direction 5-20°, sticker colour 4 % | lights 0.4-0.6 or 1.7-2.0 x; headlight 0.4-0.6 or 1.6-1.8 x; tint 8-12 %; direction 20-35°; sticker colour 8 % |
| cube pose | ±1.5 mm, 0.5-2° | 1.5-3 mm and 2-4° |
| camera placement | one rig; for the calibration also three setups moved by at most 1.5° and 1.5 % (R6) | every camera moved 2-5° in azimuth and in elevation and 2-5 % in distance; 60 setups, each calibrated by the routine of S1. ⟦OPEN O-5, Q3: 3-5° and 3-5 %, if a trial at 2-3 comes first; one of its three setups refused, or accepted although wrong: stop, cause in writing, the user is asked again; d5 is not changed quietly⟧ |
| sensor | no white-balance error, no vignetting, offset ≤ 3 DN | white-balance error 10-15 % per channel, corner darkening 20-30 %, offset 5 DN; blur, gain and noise as nominal |

**The 60 moved setups ⟦OPEN O-3, Q2⟧** (`PROPOSAL`, S8a page A4):

1. All 60 are calibrated first, in normal light; nobody looks at a verdict before the end. Pose lists are made before the run, for the planned places.
2. **A setup that d5 refuses is not repeated, replaced or left out.** Its state counts as not identified and stays among the 60.
3. **At least 54 of 60 must be accepted,** otherwise the camera group is not passed. Chance to reach it: 0.97 if d5 refuses 5 % of
   good setups, 0.61 if it refuses 10 %.
4. **An accepted setup that misses a line of §2.2 by the labels: G5 is not passed.**
5. Accepted setups that break one of the five old camera lines are counted in the summary and decide nothing.

- The sensor group is outside development in kind, not between two levels. Its values are `ASSUMPTION`s, to be checked
  against camera documents before the freeze (W-9).
- White-balance error: red and blue in opposite directions, green fixed ⟦OPEN O-7c⟧.
- Calibration error is held out through the S1 routine's real errors. Still not covered: the outline's 2 px blur, since
  the reader already identifies nothing at 1 px with +12 dB.

### 3.4 S8b

- **12 clean + 24 fault tours** (CF1-CF8, three each). Each third of the clean tours, and each repeat of a fault, uses one
  held-out setting: scene appearance, camera placement (calibrated by S1), or sensor.
- **The up to 12 moved camera setups of S8b ⟦OPEN O-3, Q2⟧** (4 clean tours, 8 fault tours; `PROPOSAL`, as strict as §3.3):
  1. All are calibrated before the first tour flies. A setup that d5 refuses is not calibrated again and not exchanged quietly.
  2. Refused, clean tour: it is not flown and counts as **not completed** (H8).
  3. Refused, fault tour: its fault was never injected; the rule for such tours below applies (one replacement from the reserve, with its own new setup, reported by name). Refused again: S8b is INCOMPLETE.
  4. An accepted setup that misses a line of §2.2 by the labels: G5 is not passed.
- **Pose:** the cube is held in grasps and orientations of tours not used in development. **The start is drawn as in G2 and G4:** the cube stands up to ±1 mm per
  axis beside its place, and each layer is up to ±1° off square (`experiments/E8_scored_g2/trials.py`, `start_draw`). Larger pose offsets are tested on purpose in S8a, not in S8b.
- **Tilt of the cube in the hand** (`FACT`): the ±1° above is about the layers of the cube, **not** about how straight the cube sits in the hand. A limit for that before a
  turn was not found in G4's criteria; they limit the change in one turn or handoff (1 mm, 2°, `experiments/E9_scored_g4/criteria.py`). In PR4 the cube was tilted by more than 1° before 16 of 60 turns
  (largest 1.46°; 7 aimed, 9 not; S8a page A2), and all 60 turns were good (P-287). S8b reports the largest tilt before each turn. No rule changes.
- A fault tour whose fault was never injected is replaced once from a reserve list. The injection flag decides this, never
  the detection result. **If a fault then has fewer than three injected tours, S8b is INCOMPLETE.** Every stop before the
  injection is reported as a false stop. Clean tours are never replaced.
- CF3 counts as injected only if the audit finds the layer ≥ 10° off a quarter-turn position when the check is made, because
  the magnets may complete or undo a partial turn.
- Sizes are fixed now as a floor; S7 may raise them before the freeze, never lower them.
- ⟦WAIT: tour seeds, after the G4 sign-off⟧

### 3.5 Seeds

- **Block 54000-55999**, draw = seed:

  | Sub-block | Use | Primary + reserve |
  |---|---|---|
  | 54000-54499 | S2, first attempt | 460 + 24 |
  | 54500-54999 | S2, second attempt, only under §5.4 | 460 + 24 |
  | 55000-55699 | S8a | 660 + 33 |
  | 55700-55899 | S4 states of its own, if S2 states do not suffice | 190 + 10 |
  | 55900-55969 | S6 near-solved cell, from the reserve | 60 + 6 |
  | 55970-55970 | S1, the registered run: one setup; up to three pose lists come from this one seed | 1 + 0 |
  | 55971-55999 | unassigned G5 reserve | none |

- **Streams:** `[52, s, 1]` list, `[52, s, 2]` S2 visuals, `[52, s, 3]` S8a visuals, `[52, s, 4]` view 2,
  `[52, s, 5, camera, view, kind]` frame noise (kind 0 metering, 1 exposed; for the frames of a tour also check and shot ⟦OPEN O-7g⟧), `[52, s, 6, camera]` fixed pattern (one per
  state and camera), `[52, s, 7, k]` turn and slip cells, `[52, s, 8, k]` camera placement and calibration noise.
- **Check (`FACT`):** no registry overlap and no seed use in any branch, by the author (31 branch heads) and by the
  reviewer (all 12,379 blobs in history). Repeated at the freeze.
- **55970** (`PROPOSAL`): taken from the reserve; the check above is repeated for it before v3 is in force.
- **Development block 34722-34739, state of 2026-12-31:** used for pictures or lists of poses: 34722, 34726 (R1), 34727 (trial picture), 34728-34731 (lists
  of the dropped R1b), 34732 (R5), 34736-34738 (R6), 34739 (rehearsal). 34733-34735 were named as spare lists of R5 and not needed: free for the trial of Q3. 34723-34725 were planned for an old run and never used: free.
  W-3 and W-5 named the whole block in v2.1; they take what is free, or used seeds with other random streams, and say so.
- **Used, never scored:** 29800-29809, 34700-34739. **Excluded:** 28151-28199 (round 4 of G4 lies inside: 28173-28182), except the one tour
  recorded for S3 ⟦OPEN O-4, Q4⟧; 33000-33999; 34000-34999 outside the development block; 52000-52999.

### 3.6 Noise model

The EMVA 1288 model in `sensor_noise.py`, level "nominal": RGGB mosaic, bilinear demosaic, 9,503 e- full scale, read noise
2.20 e-, PRNU 0.74 %, 0 dB. Offset 1 DN and blur 0.5 px are `ASSUMPTION`s, not data-sheet values. It is applied to metering
and exposed frames. The estimator's fixed constants match this simulated sensor.

## 4. Controls and injected failures

### 4.1 Negative controls (every S2 and S8a state)

Mispaired views, a hidden layer turn, a missed reorientation. A wrong KNOWN control reading fails H1.

### 4.2 Injected failures

| ID | Failure | Must be caught by |
|---|---|---|
| CF1 | missed rotation | camera record |
| CF2 | over-rotation | camera record |
| CF3 | partial rotation | camera record |
| CF4 | slip in arm A's grip, ≥ 2 mm or ≥ 4° by the audit, counted beyond the usual slide of the carries (§2.4) | camera record |
| CF5 | wrong layer | camera record |
| CF6 | pose ambiguity (undeclared 90° setup rotation) | camera record |
| CF7 | camera fault | either channel |
| CF8 | drop | either channel |

- "Caught on the camera record" = the monitor's own decision is a detected fault, or a stop with state UNKNOWN. The camera
  decision is also evaluated after a robot-signal stop. Every record names the channel that acted first.
- An UNCONFIRMED end without a stop is a miss.
- A wrong name counts as caught, not as recognised ⟦OPEN O-7d⟧. A KNOWN reading while a layer stands 10° or more off counts as wrong ⟦OPEN O-7e⟧.
- Lines that v2.1 left out ⟦OPEN O-7f⟧: CF6 a multiple of 90°; CF7 at least one named camera dead, frozen or moved by at least 1°; CF8 a fall of at least 20 mm.
- Reports give two counts for each fault: **named** by the camera, and **stopped with UNKNOWN**. Only the first shows that the
  camera recognised the failure.
- **CF4 injection is not known yet.** Halving arm A's grip to 10 N did not make the cube slip in the one G2 sensitivity run
  (at most 0.10 mm and 0.43° per move, `E8_scored_g2/results/G2-6/grip10_s30603.json` on `main`). S5 must find an
  injection that produces a harmful slip without a drop (W-4).
- G4 has no robot-signal rule for slip in arm A's grip. **If S5 shows no working camera slip test, the gate item is
  not met and G5 stays open.** The claim is not narrowed for that. (A yes to Q5 narrows it in another way: only slip beyond the usual slide is claimed.)

## 5. Criteria

### 5.1 H1 rule

- **Unit:** a distinct posed state. Noise seeds, views, controls, turned and slipped versions of one state are not extra units.
- **Reported:** view 1, view 2 or the fused reading is KNOWN. **Confident-wrong:** any KNOWN reading differs from the label.
- In S2 and S8a the 300 are counted on the 420 main states. S6 and S8b need 0 wrong KNOWN readings; no minimum applies there.
  A wrong state anywhere in a stage fails H1. No pooling across stages.
- This allows 120 of 420 states (29 %) to stay UNKNOWN; the register's plan allowed 60 of 360 (17 %).

### 5.2 Other lines

- **Alias faults (S2, S8a main):** a false alias fault costs one of four cameras. At 31.1 check points per tour, one lost
  camera per tour is 1 image in 124 (0.8 %), or 6.2 % of states with 8 images each. In a tour the cube always has some pose
  offset, and every alias fault so far was in a state with one. Line: one-sided upper bound of the share of **states with a
  cube pose offset** that have any alias fault ≤ 6.2 %: at most **2 of 105** in S2 and **4 of 165** in S8a (105 pose_jitter +
  60 held-out pose). The rate on all states is reported. At today's rate (3 of 15 readings) this fails almost surely, so
  step 16 must work first.
- `poor_alignment` faults: with CFG15B the same line applies to all fault kinds together. With CFG14 they are reported as a
  missed target.
- 0 wrong facelets in KNOWN states; wrong facelets ≤ 0.5 % of read facelets.
- Bumps: every bumped camera flagged or compensated within 2 px.
- The earlier single-view line (lower bound ≥ 0.50) is reported as met or missed.

### 5.3 Missing, void and abstained readings

| Event | H1 | H1x, H2, H10 | Stage |
|---|---|---|---|
| UNKNOWN | not reported, not wrong | not identified / outside; stays in the denominator | reported by reason |
| No KNOWN pre-turn reading in a turned state | unchanged | excluded from H3, counted and reported; H3 needs ≥ 100 faulted and ≥ 106 correct states left | too few: UNDERPOWERED |
| Void (exception, or labels disagree) | not reported | not identified; stays in the denominator | more than 1 % void: cannot pass (so one void state in S6 or one void tour in S8b is enough) |
| Interruption | re-run with the same trial and seeds | same | at most 6 starts |
| No record when the run ends | not reported | not identified | INCOMPLETE; cannot pass |
| Draw skipped before rendering | replaced from the reserve | same | listed; more than 5 % stops the build |
| Moved camera setup refused by d5 | not reported | not identified; stays among the 60 ⟦OPEN O-3, Q2⟧; in S8b see §3.4 | reported with its reason |
| Clean tour ended for any reason | no effect | counts against H8 | reported with its cause |

UNDERPOWERED and INCOMPLETE are not passes.

### 5.4 Stop rules

- Lists have a fixed length and run to the end; no interim look or extension. Integrity violation: INVALID.
- **S1 is not passed:** §2.2: G5 cannot pass; Q1 asks whether the user may allow another try ⟦OPEN O-2, Q1⟧.
- **A rule that is set or changed after results of S2, S4, S5 or S7 have been seen is named as such,** with its date, in the table of changes and in the report.
- **S2 fails:** RCA; one revision may be tested on the second sub-block; both attempts are reported.
- **S8a and S8b run once.** A failure means G5 NOT PASSED. A new attempt needs a new pre-registration and new seeds.

### 5.5 Verdict

G5 PASSES only if S1, S6, S8a and S8b all pass at the frozen commit and the user signs the gate.

## 6. Analysis plan and compute

### 6.1 Analysis

- Exact Clopper-Pearson bounds: two-sided 95 % for H2; one-sided 95 % for all other lines.
- All primary lines must pass, so no multiplicity correction is needed.
- H3 is counted by state. Tour figures state the number of tours. Rates by condition, group, orientation, posture and
  UNKNOWN reason are secondary.
- The 420 states are independent draws, but they share one rig family, one renderer and arm postures from a few tours. The
  bound does not cover variation in these.
- The primary verdict and the D52 re-scorer must agree. Post hoc analyses are labelled.

### 6.2 Sample size (`INFERENCE`, exact binomial)

| Quantity | Value |
|---|---|
| P(≥ 300 of 420 reported) at a true rate of 0.77 / 0.72 / 0.70 | 0.997 / 0.63 / 0.28 |
| The same with 360 states at 0.77 | 0.002 |
| Smallest list for 0.90 | 403 at 0.7716; 404 at 0.77 |
| P(H2 passes) at 0.955 / 0.90 / 0.85 / 0.77 | 1.00 / 1.00 / 0.59 / 0.0004 |
| One held-out group (37 of 60) at 0.8 / 0.7 / 0.6 | 1.00 / 0.94 / 0.45 |
| All four groups at 0.8 / 0.7 / 0.6 | 1.00 / 0.77 / 0.04 |
| Bound on the error rate in one group with 37 reported, 0 wrong | 7.8 % |
| Alias line on offset states at the development rate (3 of 15) | passes with probability below 0.000001 |
| H8 (10 of 12) at a true completion rate of 0.95 / 0.90 / 0.80 / 0.70 / 0.50 | 0.98 / 0.89 / 0.56 / **0.25** / 0.02 |
| H11: 20 of 30 continued at 0.9 / 0.8 / 0.7; 28 of 30 flagged at 0.97 / 0.95 | 1.00 / 0.97 / 0.73; 0.94 / 0.81 |
| 0 false flags on 120 allowed slips at a true rate of 1 % | 0.30 |
| H3 faulted: 142 of 150 needed; H10 slips: 114 of 120; H10 pose: 156 of 165 | |
| 0 missed in 24 fault tours / 3 of one fault | bound 12 % / 63 % |

The groups could really fail: nothing is known about the reading rate there.

### 6.3 Compute (`INFERENCE` unless marked; one process; no waiting time)

| Stage | Hours | From |
|---|---|---|
| Step-15b final check, then step 16 | 2.7-3.2 | v2.1 |
| S1, one registered setup with lists, check and score | 0.2-0.5 | S8a page A3 |
| Trial at 2-3° ⟦OPEN O-5, Q3⟧ | 0.5 | R6: 25.5 minutes by the clock for three setups (`FACT`) |
| Recorded tour ⟦OPEN O-4, Q4⟧ | 3 | v2.1 |
| S2, 460 states | 2.9-4.3 | v2.1, never measured |
| S6 near-solved cell, 60 states | 0.4-0.6 | v2.1, never measured |
| 60 moved setups: 21,120 pictures, verdicts, scores (v2.1: 4,800 pictures, 1.3-1.6) | **8.5** | R6, 25.5 minutes for three |
| S8a, 660 states with turned, slip and held-out pose frames | 6.2-9.0 | v2.1, never measured; **S2 measures it** |
| **S8a with its calibrations** | **14.7-17.5**, on a slow day 18.9-22.4 | S8a page A4 |
| Up to 12 moved setups of S8b | 1.7; with the measurement for carries of Q6 about 3.3 | R6, 8.5 minutes each; 8 minutes each |
| Measurement for carries, unmoved cameras: trial and real one ⟦OPEN O-9, Q6⟧ | 0.3 | about 400 pictures each, D59 |
| S7, 12 tours (v2.1: 26-35) | 27-36; earlier estimate 33-42 | D63 `s8b_hours_round4_2026-12-31.json`, times of round 4's ten tours; earlier: `DESIGN.md` section 8, round 3 |
| S8b, 36 tours (v2.1: 79-104) | 80-107; 100-127 | the same |
| **S7 and S8b together**, compiling and pictures included (v2.1: 115-151) | **107-143**; 134-169 | the same; both with the way back to the start grasp, which v2.1 did not count |
| Up to 24 replacement tours (v2.1: 53-70) | 51-71; 64-85 | the same |
| S7, S8b and all replacements at the slowest speed seen, in round 3 | about 290 | `DESIGN.md` section 8 |

- **Cap of S8a with its calibrations ⟦OPEN O-8⟧: no number before S2.** The 16 h of v2.1 no longer covers the estimate. After S2: upper end with S2's
  measured times, a quarter more for a slower laptop, one hour for lost steps. Then the user is asked. A run that reaches the cap is INCOMPLETE and cannot pass (§5.3).
- Caps kept from v2.1: S2 12 h; S1-S5 together 48 h.
- S7 and S8b: a fresh estimate goes to the user before S7 starts. The coordinator's answer (a) was given for smaller numbers.
- One MuJoCo job of ours at a time; no G5 stage runs beside a scored G4 run. S8a runs alone. Compiling a plan took 24 to 45 s for each operation (D63).

## 7. Integrity and isolation

### 7.1 Runtime inputs

| Camera software, monitor, solver and planner may read | They must not read |
|---|---|
| RGB frames, exposure factor, declared pixel format | cube body, joint or sticker poses; `cube_logic.observe` readings |
| the calibration file made by S1 | the simulator's camera definition; segmentation, depth, geom ids |
| the frozen table of usual slides, made from the simulator's true poses in earlier runs ⟦OPEN O-6, Q5⟧ | the slide or slip of the running tour from the simulator |
| cube design constants and colours; fixed design-camera constants | the sensor level or noise seed of a frame; nuisance draws |
| robot joint encoders (also for the pose of the hands), gripper apertures, wrist force / torque | audit checks, lattice residuals, magnet counters |
| kinematics of the robot's own geometry | any cube element of the kinematic model |
| own earlier observations; the plan made from its own reading | **the declared start state, the hidden turns, the recolouring X**, oracle fields, label files |

- The hidden plan runs in a separate part of the executor. Its turns are written only to a file that the parts above cannot
  open; the static test and the record audit check this.
- The turn oracle and per-move checks stay audit only, as in P-181.

Privileged use in development, disclosed: labels scored every tuning step, and the noise constants match the simulated
sensor.

### 7.2 Tests

1. Static test: runtime modules name nothing forbidden; a planted name must fail it.
2. Poison test: corrupted cube truth leaves readings, plans, decisions and `d.ctrl` hashes identical.
3. **Wrong declared start:** a false start state in the harness changes no runtime decision.
4. Positive control: images of another legal state change the reading, the plan and the decision.
5. **Dummy monitors:** the verdict code must fail an always-stop and an always-continue monitor.
6. Every record lists its input hashes; the verdict recomputes reading and plan from them.

Today (`FACT`): static and poison tests exist for the recorded-tour path only. D54 itself still starts its belief from the declared start; the draft of
D59 starts it from the first reading and has dummy monitors (P-236: 113 of 113 tests of the made-up closed loop; no picture, no simulation).

### 7.3 Records and deviations

D52 rules: list pinned by SHA-256, clean tree, declared attempts, chained ledgers, at most 6 starts, independent re-scorer.
A change to a pinned item after the freeze needs a new revision and a fresh run. Negative results are kept.

## 8. Settings (checked against the committed result files by test)

CFG14 = this table without the three `align_floor_*` rows. CFG15B = the whole table. Step 16 may change only
`align_alias_*` fields or add new ones. ⟦FREEZE: final table⟧

| Field | Value |
|---|---|
| cos_min | 0.2 |
| grid | 5 |
| grid_extent | 0.55 |
| min_area_px | 12.0 |
| max_chroma_mad | 0.04 |
| max_logi_mad | 0.35 |
| ring_ratio | 0.55 |
| ring_abs | 0.28 |
| min_intensity | 0.04 |
| tau_facelet | 4.0 |
| max_unknown | 8 |
| refine_pose | false |
| refine_max_mm | 4.0 |
| refine_max_deg | 4.0 |
| refine_prior | 0.003 |
| tint_iters | 2 |
| white_min_rel | 0.6 |
| white_min_rel_cam | 0.3 |
| gain_band | 2.5 |
| align_px | 7 |
| align_plateau | 0.15 |
| align_min_score | 0.08 |
| align_min_stickers | 6 |
| drop_faulty_cameras | true |
| completion | "cubie" |
| occlusion_margin_px | 2.0 |
| occlusion_max_frac | 0.7 |
| occlusion_min_ring | 3 |
| occlusion_in_alignment | false |
| align_alias_check | true |
| align_alias_gap | 0.0 |
| align_alias_max_px | 40 |
| align_alias_mode | "edge" |
| align_alias_lambda | 0.5 |
| align_alias_margin | 0.0 |
| align_alias_ncand | 8 |
| align_alias_min_rel | 0.25 |
| align_alias_pitches | 2.0 |
| sat_level | 0.97 |
| sat_gain_tol | 1.0 |
| sat_profile | "full" |
| sat_pairs | [["L", "D"]] |
| sat_resolve | "pair_domain_hue" |
| sat_pair_max_unknown | 6 |
| cfa | "RGGB" |
| cfa_margin_px | 1.5 |
| cfa_rule | "own" |
| cfa_ring_both | true |
| cfa_clean_px | 1.0 |
| cfa_min_clean | 3 |
| align_alias_strict_gates | true |
| cfa_ring_clean_px | 1.0 |
| noise_nsig | 2.0 |
| noise_k_dn_per_e | 0.026833631484794274 |
| noise_read_e | 2.2 |
| noise_wb | [1.3006, 1.0, 1.2176] |
| cfa_by_pixel_format | true |
| align_floor_model | "white" |
| align_floor_psf_px | 0.5 |
| align_floor_kmin | 0.5 |

Exposure: clip level 250, clip share 0.01, target peak 0.80, minimum factor 0.25.

## 9. Decisions

### 9.1 v0 placeholders

"Rec" names the rows of `G5_RECOMMENDATIONS_2026-12-22_v2_1.md`. They describe v2.1; where v3 differs, a new row is needed.

| PH | Value in v3 | Rec |
|---|---|---|
| PH-1 | nominal colour sensor | G5-1 |
| PH-2 | metering at every observation, to be tested at view 2 | G5-9 |
| PH-3 | edge alias check; rate line §5.2 | G5-2 |
| PH-4 | `fusion.fuse`, 9 / 2 | G5-9 |
| PH-5 | 54000-55999; tour seeds wait | G5-7 |
| PH-6 | ≥ 300 reported of 420 main states | G5-3 |
| PH-7 | fused lower bound ≥ 0.80 | G5-5 |
| PH-8 | 315 non-bright | G5-4 |
| PH-9 | dropped: H8 and H9 replace the 95 % line | G5-16 |
| PH-10 | lower bound ≥ 0.90 by state | G5-12 |
| PH-11 | reported, no line | G5-13 |
| PH-12 | 105 bright, no H2 line | G5-4 |
| PH-13 | recorded c1 postures of today's robot ⟦OPEN O-4, Q4⟧; the data wait | G5-8, to be reworded |
| PH-14 | §3.3 groups ⟦OPEN O-3, O-5⟧ | G5-14, to be reworded |
| PH-15 | 1 : 1 : 1 : 1, bright its own cell | G5-4 |
| PH-16 | 12 h; S8a after S2 ⟦OPEN O-8⟧; 48 h | G5-13, to be reworded |
| PH-17 | robot signals and camera images | G5-11 |
| PH-18 | tier 1, stop only | G5-10 |
| PH-19 | M1-M6, exception off | G5-10 |
| PH-20 | gating at the post-turn point, 3° | G5-12 |
| PH-21 | robot-made hidden scramble | G5-16 |
| PH-22 | wrist cameras as an ablation only | G5-9 |
| PH-23 | P only at runtime; U1-U3 | G5-15 |

### 9.2 Open rules

| O | Rule | Where | Asked |
|---|---|---|---|
| O-1 | words of the claim | §1 | before the freeze of G5, word for word |
| O-2 | S1: 80 + 8 poses, d5, lines at the cube, the other four camera lines only reported, one registered run; what follows if it is not passed | §2.2, §5.4 | **Q1** |
| O-3 | strict rules for the 60 moved setups of S8a and the up to 12 of S8b | §3.3, §3.4, §5.3 | **Q2** |
| O-4 | source of arm B's postures; which tour is recorded | §3.1, §3.2, §3.5 | **Q4** |
| O-5 | trial at 2-3° before S8a, S8a's range then 3-5 | §3.3 | **Q3** |
| O-6 | the usual slide of the cube in a carry; upper line 4 mm / 4°; how the blind test is made | §2.4, §7.1 | **Q5**; the blind test: `BLIND_TEST_SLIDE_CHOICE_DRAFT.md`, before G4's first scored tour |
| O-7 | points found while building D59: (a) start of the plan after a second view, (b) an OK never clears a flag, (c) sign of the white-balance error, (d) wrong name, (e) KNOWN while a layer is 10° off, (f) lines for CF6 to CF8, (g) two more numbers, check and shot, in the noise stream of a tour's frames | §2.3, §3.3, §3.5, §4.2 | not among the questions. D59's README says that the main session decided a to d under P-214; no row was found in the log. e, f and g are proposals. To be settled: e before S4 (it decides H3 and H1 there), c before S8a, the others before S7 |
| O-8 | cap of S8a | §6.3 | after S2 |
| O-9 | harder slip test: measurement for carries, slip pairs across carries, two conditions for "completed" | §2.4 | **Q6** |
| O-10 | should the main cells of S2 and S8a hold the cube as far off as it lies after a carry (now ±1.5 mm)? | §3.2 | **the user's:** told with the six questions, asked before S2's list is made. As it stands, a pass of S2 and S8a says less about second views in real tours than its words. The belief could also take the usual slide into account, if Q5 is answered with yes |

**v3 itself** needs one more yes at the end, when the answers are worked in and somebody else has read it.

## 10. Needed work and its order

Size is given as code, renders and machine time. No result is assumed. Under answer (b), a missing item leaves its gate item
unmet and **G5 open**; no claim is narrowed to fit.

State of 2026-12-31. "Draft" = code with tests on made-up data, on a branch of its own, never run on real pictures or in a simulation.

| W | Work | State and size | Depends on | Without it |
|---|---|---|---|---|
| W-1 | Step-15b final check, then step 16 (alias test) under a pushed protocol | not done; 2.7-3.2 h | the user's yes | alias line fails; S2 does not pass |
| W-2 | S1 routine | **exists:** steps 18 to 24, checker d5; ran in R5 and R6. Missing: the registered run | v3 in force | gate item 1 not met |
| W-3 | Pose estimator without the bias; slip test on pairs, across carries too ⟦OPEN O-6, O-9⟧ | `edge_pose.fit_pose` and `slip.py` exist; the slip test was judged on made-up numbers only; then about 40 pairs (320 renders, 5-7 min) | the user's yes for renders | gate item 2 met for colour only; item 5 not met |
| W-4 | CF4 injection that slips ≥ 2 mm or ≥ 4° without a drop | nothing exists, way unknown; a few short development turns | the user's yes | gate item 5 not met |
| W-5 | Post-turn test, layer test and metered view 2 at nominal | not done; 22 battery states, ≤ 176 renders, minutes; plus estimates | the user's yes | S2 does not start |
| W-6 | Executor: hidden part in a separate compartment, a pause for reading, a second plan in the same run, camera hook | draft in D63, nine replacements in the text of today's `seq_tour.py`, aiming included; tested without a simulator, switched off, not read by anybody else; one development tour (2.2-2.9 h) | G4 sign-off | gate item 4 not met |
| W-7 | D54: belief from the first reading, exception off, slip rule with the handoff ban, dummy monitors | draft in D59 (`loop_monitor.py`) | none | H5 fails |
| W-8 | D52: final settings, sensor model, two-view unit, cells, lines and streams | D52 was built for draft v0 and never ran on real pictures; to be brought to v3, then a first real run | run: the user's yes | S2 cannot be scored |
| W-9 | White-balance error and vignetting in the sensor model; source check of the values | draft in D59 (`DESIGN_W9_SENSOR.md`); for the offset of 5 DN no source was found | O-7c | no held-out sensor group; S8a cannot be built |
| W-10 | Recorded c1 tour of today's robot: postures and first real c1 readings | not done; about 3 h, G4 side ⟦OPEN O-4⟧ | the user's yes | S3 and S8a cannot start |
| W-11 | Offline planning test: runner and near-solved cell | draft in D59; 60 states, 0.4-0.6 h | the user's yes for renders | H9 rests on tours only; S6 fails |
| W-12 | Closed-loop trial list, runner, verdict and re-scorer for S7 and S8b | draft in D59, for v2.1 | none for code | S7 and S8b cannot be scored |
| W-13 | Injections CF1, CF2, CF3, CF5, CF6 and CF7 in executor and renderer | not done (`seq_tour.py` has TF1-TF5 only); a few development turns | G4 sign-off for the executor part | fault block cannot run |
| W-14 | A plan that ends at the start grasp | draft in D63, without a change to a frozen file (100 of 100 made-up parts). New limit from aiming: a second plan may not begin with a half turn if the first part ends with a receive of arm A (`AIMING_2026-12-31.md`) | G4 sign-off | no hidden part; gate item 4 not met |
| W-15 | Proof that the changed executor behaves as in G4 | **still missing:** the proof tour of D63, one stored G4 tour again with pauses, about 2 to 2.3 h, needs the user's yes. Compared bit for bit: trace, robot signals, record; the commands (`d.ctrl`) are not stored and cannot be | W-6, W-14 | the claim may not name the G4 robot program |
| W-16 | Render tools for turned, slipped and near-solved states | partly: `step18_render_plan.py` lists displaced states and slip pairs (R3, R4), never run; turned and near-solved states missing | none for code | S4, S5, S6 and S8a cannot be built |
| W-17 | Live versions of the static, poison and wrong-declared-start tests | not done; one tour prefix | W-6 | H5 shown for recorded tours only |
| W-18 | Trial with three setups at 2-3° ⟦OPEN O-5⟧ | the program of R6 with new lists; 0.5 h. A page of its own with a table of outcomes before the first picture, as for R6 | Q3 | calibration at S8a's places happens for the first time in the one run of S8a |
| W-19 | 60 setups for S8a: list, rehearsal, second reader | the program of R6 runs several setups alone; its guard allows development seeds and 1.5° only | O-3, O-5 | no camera group in S8a |
| W-20 | Blind test of the table of usual slides ⟦OPEN O-6⟧ | tool in D59 (`blind_slide_test.py`), no simulation; the choice before G4's first scored tour | Q5 | the usual slide may not be used in S7 |
| W-21 | Trial of the measurement for carries, unmoved cameras ⟦OPEN O-9⟧ | hand poses of the 4 to 5 kinds of carry, about 400 pictures, 8 minutes; program missing | Q6, the user's yes | the new line would be tried for the first time where it counts |

**Order:**

1. **Before S2:** the answers to Q1 to Q6, v3 in force, S1, W-1, W-3, W-4 (does anything slip?), W-5, W-8, W-16.
2. **Then** S2, S4, S5 and the offline part of S6 (W-7, W-11); S3 after W-10.
3. **Before S8a:** G4 signed off, W-7 (for H11), W-9, W-10, W-18, W-19, the cap (O-8). W-20 before S7, **its choice before G4's first scored tour.** W-21 before S5.
4. **After the G4 sign-off:** W-14, W-6, W-15, W-13, W-17, one development tour, a fresh hour estimate for the user, then S7. S8a
   may run in the same calendar period, one MuJoCo job at a time.

## 11. Known weaknesses

1. **The design needs much that does not exist or was never run:** 21 work items, among them pose, slip and an executor change. G5
   may stay open on any of them.
2. **Usefulness evidence is 22 tuned states** and a stand-in second view.
3. **Nothing is known about the held-out groups.** If the reading rate there is 0.6, all four pass with probability 0.04.
4. **24 fault tours are few:** three per fault bound one fault's miss rate only at 63 %.
5. **H8 is a low bar:** 10 of 12 shows only that the system completes more often than not. A system that completes 70 % of clean
   tours passes with probability 0.25.
6. **The three-turn scramble is small.** It shows that planning uses the reading, not that a hard state is solved.
7. **S8b does not extend the cube pose** beyond G4's verified start range. H11 covers larger offsets on 60 static scenes only.
8. **The pose limits come from one fingertip pilot** (P-106, 18 runs) and one recorded grasp-error range.
9. **The simulated target, kinematics and noise model are ideal** in ways that help calibration and reading.
10. **S7 and S8b are expensive:** 107-169 machine-hours, plus up to 51-85 for replacement tours, on a slow machine about 290 in all.
11. Verdict and re-scorer share one author; labels come from the simulator that made the images.
12. **The checker was developed after a failed test** and has since accepted four calibrations from pictures. How often it refuses good setups on
    pictures is not known (three of three allows 63 %).
13. **Cameras moved by 2 to 5° were never calibrated.** Without the trial of Q3 the first time is the one run of S8a.
14. **The hours depend on the laptop:** one simulated second took 12.9 s on average in round 4 and 15.9 s in round 3 (11.9 to 20.3 for single tours).
15. **The cube slides in every carry and nobody knows why.** Calling this normal rests on tours that ended well, not on a test of what 3 to 4 mm do.

## 12. Limitations to state with any result

Simulation only; one software renderer, cube model, robot pair and camera family; exact joint angles, arm lengths and
joint zeros (not measured, exact in the simulation); pose lists checked beforehand; a cube size that comes out about 0.25 % too small; no lens distortion,
motion blur, reflections or sticker wear; c1 receives only; tier-1 stop only; development and test share the simulator.
