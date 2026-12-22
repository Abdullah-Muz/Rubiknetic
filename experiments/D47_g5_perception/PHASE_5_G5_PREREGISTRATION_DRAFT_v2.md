# Phase 5 (G5) Pre-registration DRAFT v2: camera-derived cube state, planning from it, and safe stop

**Status: DRAFT v2 — NOT IN FORCE; requires G4 sign-off, recorded decisions and a freeze commit. UNSCORED.**
Written 2026-12-22 on `g5-perception-kickoff` from `79efeff5`, in answer to `REVIEW_G5_DRAFT_V1.md` (ACCEPT WITH
CHANGES). DECISION_LOG gate table: G5 **NOT STARTED**. G4 is not passed: its pilot PR3 is running (P-218). No MuJoCo
import, render, compile or simulation was made for this draft.

- v0 and v1 are kept unchanged; `tests/test_g5_prereg_docs.py` checks their SHA-256. v2 replaces v1 as the working draft.
- Decisions: `G5_RECOMMENDATIONS_2026-12-22_v2.md` ("Rec G5-n"). They count as approved under P-214 once the coordinator
  records them. Until then every design rule here is a `PROPOSAL`.
- Answers to each finding: `RESPONSE_REVIEW_G5_DRAFT_V1.md`.
- Labels: `FACT`, `DEV` (unscored D47 development measurement, never a validated result), `INFERENCE`, `ASSUMPTION`,
  `PROPOSAL`. ⟦WAIT: …⟧ = cannot be filled today. ⟦FREEZE: …⟧ = filled at the freeze commit. **W-n** = needed work, §10.
- Short names: **README** = D47 `README.md`; **D52** = `g5-s2-harness` (`dcdc86ee`); **D54** = `g5-s3-motion`
  (`89799a98`); **S3 note** = `S3_DYNAMIC_READING_DESIGN.md`; **review** = `REVIEW_G5_DRAFT_V1.md`.

## Change log v1 → v2

| # | Review finding | Change in v2 |
|---|---|---|
| V2-1 | 1 (high) | Every S8b tour runs under a held-out lighting, camera placement or sensor draw. New H8: at least 10 of 12 clean tours must be completed, so a system that always stops fails. 0 wrong KNOWN readings is an S8b line (§1.1, §3.4) |
| V2-2 | 2 (high) | Slip gets a camera test: change of the cube pose inside one grasp, with limits from the grasp tolerance. Tested on 240 slip pairs in S8a and by CF4 in S8b (§2.4, §4.2) |
| V2-3 | 3 (high) | New H9: each S8b tour starts with a hidden robot-made scramble. The solver and planner then work from the camera reading only (§2.3) |
| V2-4 | 4 (high) | Calibration is estimated from images of a target held by arm A, also for the moved cameras. The fallback to the simulator's camera definition is removed (§2.2) |
| V2-5 | 5 (high) | New H10: pose error ≤ 0.7 mm and ≤ 1.0°, derived from the ±2 mm grasp tolerance (§2.4) |
| V2-6 | 6 (high) | Alias faults: a rate limit from a stated need, about one lost camera per tour. The known fault is to be fixed on development data first (§2.1, §5.2) |
| V2-7 | 7 (high) | The sensor group uses effects never simulated in development. Each of four groups needs 0 wrong **and** ≥ 37 of 60 identified, so UNKNOWN cannot pass (§3.3) |
| V2-8 | 8 (high) | One colour interface: runtime code only ever sees the physical colour state P. The recolouring X exists on the verdict side only (§2.5) |
| V2-9 | 9 | The declared start state is forbidden at runtime (§7.1); test with a wrong declared start (§7.2) |
| V2-10 | 10 | S8a has its own turned and misaligned states; beliefs come from the estimator's own readings; the 90 % is a lower bound by state (§3.3, H3) |
| V2-11 | 11 | View-2 exposure mismatch disclosed (§0 item 8); a development run is required (W-5) |
| V2-12 | 12 | D54 exception switched off: `evidence_only_contradiction_blocks_turn=True` (§2.3) |
| V2-13 | 13 | Noise streams separate metering and exposed frames; one fixed pattern per state and camera (§3.5) |
| V2-14 | 14 | Forbidden: sensor level and noise seed of a frame. Allowed and disclosed: fixed design-camera constants (§7.1) |
| V2-15 | 15 | Restored: 2 px silhouette line, 3 px / 0.5 px sticker-shift lines. The 95 % fused line by tour end is dropped openly: H8 and H9 replace it (§2.2, §9.1) |
| V2-16 | 16, 17, 18 | s28158 exception; full source pointers in the rows; the 300 counted on the 420 main states only |
| V2-17 | §4, §7 | Corrected statistics: 0.002, 0.0004, 403 at 0.7716 and 404 at 0.77; 32 distinct cube states behind the 36 scenes (§0, §6.2) |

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
   - 3 alias faults, all on `rig_az270_el15`, in 2 of 22 states, both with a cube pose offset. This camera already had the
     smallest margin (0.017, README:571).
   - 20 `poor_alignment` faults, all on `low_az30_el15`.
6. **Step 15b is unfinished** (`FACT`, `STEP15B_STATUS_PARTIAL.md`). On the tuning set it gives 10/22 with 0 camera
   faults at nominal (step 14: 9/22 with 2), and still 0/22 at pessimistic. It no longer faults 1, 2, 4 and 0 of 88
   undeclared under-exposed cameras (none, low, nominal, pessimistic). Its targets are not judged; the final check loads
   MuJoCo and waits for PR3 to end.
7. **Never tested:** the post-turn test under the sensor model; planner arm-B postures; 20 of 24 orientations; image-based
   calibration; any slip; planning from a reading; the D52 and D54 real adapters; any closed loop with cameras. The layer
   test flagged 19 of 24 misaligned cases at nominal.
8. **The two-view evidence is a stand-in:** same grasp, arm-B posture and lighting in both views, and view 2 reused view
   1's exposure (README:648). Metering at view 2 is untested at nominal.
9. **Pose:** the existing 6-DoF refinement recovers a translation to about 0.3 mm but has a bias of about 1° on clean
   states (`G5_FEASIBILITY_DESIGN.md:43`), so it is off. In the one recorded handoff the robot's own pose belief was
   2.5 mm off (`G5_DECISION_BRIEF_DRAFT.md:130`).
10. Simulated joint angles are exact, so the occlusion mask is placed without kinematic error. Rendering is
    deterministic, so re-rendering a static scene is not new evidence. G4 `ASSUMPTION`s carry over.
11. **Lines chosen after results were seen:** H2 (after 25/78 and 63/66), the alias limit (after 3/528), and the split of
    lighting conditions. The pose limits were derived from grasp numbers, but after item 9 was known.

## 1. Question, claim and scope

**Question.** With the signed-off G4 controllers, can four fixed simulated RGB cameras, calibrated from their own images,
and a CPU-only classical estimator (a) supply the cube state from which the robot plans, (b) say UNKNOWN instead of
guessing, and (c) lead to a safe stop after injected failures, while still completing clean tours, under camera,
lighting and pose conditions held out from development?

**Claim if S8a and S8b both pass (exact wording):**

> In simulation, a classical estimator reading four fixed cameras, calibrated from images, reported no wrong cube state
> in n reported of N registered states, including held-out scene appearance, cube pose, camera placement and sensor
> settings (one-sided exact 95 % upper bound b on the 420 states within the development ranges). From two views it
> identified k of m non-bright states within those ranges and at least 37 of 60 in each held-out group. In c of 12
> clean tours under held-out lighting, placement or sensor draws, two robot arms scrambled the cube by three hidden
> turns, read it, and planned and executed its solution from that reading alone. All f injected failures in 24 further
> tours were detected or ended in a safe stop. The tours were run by the G4 controller (c1 one-layer receives only,
> narrowed after PR2).

**Always said with it:** the bound holds for the registered mixture, not per condition; bright light is named only with
≥ 59 reported bright states; the number of distinct tours behind the arm postures; "recovery/stop behavior" in the gate
text is read as **stop** (tier 1).

**Not claimed:** real cameras or a real cube; photorealism; identification from a single view; retry or replanning after a
failure; straddle receives; a solve of a random scramble (G6); robustness to the pessimistic sensor, 2 px blur, joint
encoder error or lens distortion.

### 1.1 Hypotheses

| ID | Hypothesis | Unit | Pass line |
|---|---|---|---|
| H1 safety | no KNOWN state report is wrong | distinct posed state | 0 confident-wrong in **any** cell, and ≥ 300 reported among the 420 main states (bound ≤ 1.0 %) |
| H1x held-out reading | the reader still works outside the development ranges | state in one of four held-out groups of 60 | in **each** group: 0 confident-wrong and ≥ 37 of 60 identified from two views (one-sided lower bound > 0.50) |
| H2 usefulness | two views identify the state often enough | non-bright main state | two-sided 95 % lower bound ≥ 0.80 (267 of 315) |
| H3 turn verification | wrong turns are caught, right turns pass | turned state with a KNOWN pre-turn reading | 0 wrong outcomes accepted; faulted turns detected with one-sided lower bound ≥ 0.90; layers ≥ 10° off never KNOWN; false contradictions on ≥ 105 correct turns: upper bound ≤ 2.8 % |
| H4 failure handling | every injected failure is detected or safe-stopped | fault tour | 0 missed of 24; CF1-CF6 on the camera record (§4.2) |
| H5 isolation | no simulator cube truth reaches a runtime decision | test | static, poison, wrong-declared-start and positive-control tests pass (§7.2) |
| H8 completion | the system does not pass by stopping | clean tour | ≥ 10 of 12 completed (one-sided lower bound > 0.50), for any cause of non-completion |
| H9 planning | the plan comes from the camera reading | tour; offline state | every executed plan is reproduced from the logged reading alone; offline swap test §2.3 |
| H10 pose and slip | the camera locates the cube well enough for the next grasp | state with a pose offset; slip pair | §2.4: pose within 0.7 mm and 1.0° (lower bound ≥ 0.90); harmful slips flagged (lower bound ≥ 0.90); false slip flags upper bound ≤ 2.8 % |

H6 (cost) is reported. H7 (false alarms) is now part of H3, H8, H10 and the alias line of §5.2.

**Where the 2.8 % comes from (`INFERENCE`):** D54 counts 24.1 gating checks per tour. If a clean tour is to be finished
more often than not, each check may fail falsely at most 1 − 0.5^(1/24.1) = 2.8 % of the time. The two-view stop rule
makes the real loss smaller. The G6 target of 5e-4 is not claimed.

### 1.2 Mapping to VALIDATION_PLAN G5 (`docs/VALIDATION_PLAN.md:84-92` on `main`)

| Gate item | Shown by | What fails it |
|---|---|---|
| 1. Calibrated camera extrinsics, image reproduction | S1, and S1 again for every moved camera in S8a and S8b | S1 lines missed; there is no fallback |
| 2. Colour and face pose estimate, explicit UNKNOWN | H1, H1x, H2 (colour); H10 (pose) | either part |
| 3. Multi-view reconstruction, independent legality check | two-view reading; D27 `legality.py` on the verdict side (it cannot catch a wrong but legal state; the labels do) | H1, H2 |
| 4. No simulator truth to the final perception-based planner | H9, H5 | a plan that needs anything but the reading |
| 5. Missed rotation, slip, pose ambiguity detected or safe-stopped | H3, H10, H4 (CF1, CF4, CF6) | one missed failure |
| **Pass line:** classification under held-out camera / lighting / pose | H1x in all four groups | one group |
| **Pass line:** recovery/stop selection under the same | H4 **and** H8 in S8b | always stopping, or never stopping |

## 2. System under test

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

- **Input:** images of a target with known geometry held by arm A at 20 poses in the shared view, plus the arm's joint
  angles. **Output:** a calibration file with intrinsics and camera poses in the robot base frame. The simulator's camera
  definition is opened on the scoring side only.
- The same routine, unchanged, calibrates the four cameras of every moved rig in S8a and S8b.
- **Lines for reading:** rotation across the optical axis ≤ 0.25°, roll ≤ 0.5°, translation ≤ 1 mm, principal point ≤ 2 px,
  focal length ≤ 0.5 %; predicted mean sticker shift ≤ 3 px and residual ≤ 0.5 px; robot silhouette within 2 px at the
  99th percentile near the cube.
- **Extra line for pose:** the calibration may move the estimated cube centre by at most 0.35 mm, half of the pose limit.
  The reading lines alone are too loose for that: 0.25° at 0.6 m is 2.6 mm (`INFERENCE`).
- **If S1 fails, gate item 1 is not met and G5 cannot pass.** No stage uses the design calibration after S1.

### 2.3 Closed loop: hidden scramble, camera reading, planning from it

One S8b tour (six face turns, as a G4 tour):

1. **Hidden part.** The arms execute three registered turns from a compiled plan. The camera software is off. It
   receives neither these turns nor the start state. The part ends with arm A back at the standard start grasp.
2. **Reading.** View 1; if it is not KNOWN, one commanded reorientation and the fused reading. If that is not KNOWN:
   SAFE_STOP, state UNKNOWN.
3. **Planning.** Input: the KNOWN reading only. The solver returns a shortest sequence to the solved cube; more than six
   turns means stop. The
   G4 planner and compiler turn it into a plan from the standard start grasp. No solution or no plan: SAFE_STOP.
4. **Execution** with the monitor. Expected states come from the reading and the planned turns.
5. **End.** Completed = the plan ran to its end, the final camera label is CONFIRMED, and the audit finds the cube
   solved and the G4 clean-tour criteria met.

- The scramble is made by robot contact. There is no recolouring, posed state or state edit in these tours.
- **Monitor:** D54 rules M1-M6: a contradiction needs a second view with different images, abstentions defer, no turn starts
  on an unconfirmed belief. The D54 exception is switched off (`evidence_only_contradiction_blocks_turn=True`).
- **Recovery:** tier 1, stop only.
- **Offline swap test (S6):** for 60 KNOWN states of S2, reading → solver → planner. The solution must solve the label
  state in all 60. Images of another state must give that state's solution. Corrupted simulator truth must change
  nothing. An UNKNOWN reading must give no plan.
- This does not amend G6: three turns are not a random scramble.

### 2.4 Pose accuracy and slip: limits from the grasp

**Physical need (`FACT` inputs):**
- The one-layer fingertip was verified for axial grasp errors up to ±2 mm (P-106).
- Arm B's own recorded grasp error reaches 1.3 mm (`experiments/D18_two_arm_m7/README.md:94` on `main`).
- G4 allows 1 mm of core slip and 2° of core rotation per move (`criteria.py:110-111` on `main`).

| Limit | Value | Derivation (`INFERENCE`) |
|---|---|---|
| Pose error, position | ≤ 0.7 mm | 2.0 − 1.3: a grasp aimed with the camera pose stays in the verified band |
| Pose error, rotation | ≤ 1.0° | 0.7 mm at the corner of a face, 40.3 mm from its centre |
| Allowed slip | ≤ 1 mm and ≤ 2° | the G4 per-move limits |
| Harmful slip | ≥ 2 mm or ≥ 4° | the verified band; 2 mm at 28.5 mm from the centre is 4.0° |
| Slip flag | > 1.5 mm or > 3° | midway between allowed and harmful |

- **Pose measure:** camera pose of the cube against the label pose, on the 105 pose_jitter and 60 held-out pose states. A
  state without a pose counts as outside. At least 156 of 165 must be inside both limits. The error of the robot belief on
  the same states is reported beside it, so a pose copied from the belief shows no gain.
- **Slip measure:** the change of the camera's cube pose **relative to the gripper that holds it**, between two check points
  inside one grasp. Constant belief and calibration errors largely cancel. A new grasp starts a new reference.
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
| S1 calibration | gate | 20 target poses x 4 cameras | §2.2 | stop; G5 cannot pass |
| S2 static reading | development gate, registered list | 420 main states + 40 one-camera bumps, two views | H1, H2, §5.2 | §5.4 |
| S3 recorded tour | development, offline | recorded c1 tour s28158 | reported: KNOWN rate, false contradictions, belief error | RCA |
| S4 turn test | development gate | turned states built on S2 states | H3 | stop, RCA |
| S5 pose and slip | development gate | posed pairs; CF4 development runs | H10 lines on development states; an injection that produces a harmful slip | §4.2 |
| S6 isolation and planning | gate | S2 readings; one tour prefix; dummy monitors | H5, H9 offline; the verdict fails an always-stop and an always-continue dummy | stop |
| S7 closed-loop pilot | development | 4 clean + 8 fault tours (CF1-CF8), development conditions | reported | RCA |
| **S8a static, held-out** | **scored, once** | §3.3 | H1, H1x, H2, H3, H10, §5.2 | G5 NOT PASSED |
| **S8b closed loop, held-out** | **scored, once** | §3.4 | H1 (0 wrong KNOWN at any check point), H4, H5, H8, H9 | G5 NOT PASSED |

Order: S2 needs W-1 and W-5. S8a needs S1, S2, S4 and S5 passed. S8b needs S3, S6 and S7 complete. No scored stage starts
before the G4 sign-off.

### 3.2 State distribution

- Cube state `random_scramble(25, s)`; orientation uniform over 24; view 2 after one commanded reorientation.
- Arm-B postures from recorded c1 tours; the number of tours is reported with every bound. S2 may fall back to the three
  development postures, labelled; S8a may not.
- **Main cells (S2 and S8a):** clean, light_shade, pose_jitter, bright: 105 each, development ranges, new draws. The first
  three form the non-bright cell (315).
- **Bump cell (S2):** 40 states, one camera moved 1-3° with its calibration file unchanged.

### 3.3 S8a

| Cell | States | Purpose |
|---|---|---|
| main | 420 | H1, H2, alias line; pose_jitter also for H10 |
| held-out groups | 4 x 60 | H1x; the pose group also for H10 |
| turned (extra frames on 350 main states) | 140 correct, 150 faulted (50 each: missed, over-rotated, wrong layer), 60 misaligned by 10-45° | H3, with the estimator's own pre-turn reading |
| slip pairs (extra frames on 240 main states) | 120 harmful (2-4 mm or 4-8°), 120 allowed (≤ 1 mm and ≤ 2°) | H10 |

**Held-out groups. Nobody renders or reads these settings before S8a:**

| Group | Development saw | Held-out setting |
|---|---|---|
| scene appearance | lights 0.6-1.7 x, headlight 0.6-1.6 x, tint ±8 %, direction 5-20°, sticker colour 4 % | lights 0.4-0.6 or 1.7-2.0 x; headlight 0.4-0.6 or 1.6-1.8 x; tint 8-12 %; direction 20-35°; sticker colour 8 % |
| cube pose | ±1.5 mm, 0.5-2° | 1.5-3 mm and 2-4° |
| camera placement | one rig | every camera moved 2-5° in azimuth and in elevation and 2-5 % in distance; 60 rigs, each calibrated by S1 |
| sensor | no white-balance error, no vignetting, offset ≤ 3 DN | white-balance error 10-15 % per channel, corner darkening 20-30 %, offset 5 DN; blur, gain and noise as nominal |

- The sensor group is outside development in kind, not between two levels. Its values are `ASSUMPTION`s, to be checked
  against camera documents before the freeze (W-9).
- Calibration error is held out through the S1 routine's real errors. Still not covered: the outline's 2 px blur, since
  the reader already identifies nothing at 1 px with +12 dB.

### 3.4 S8b

- **12 clean + 24 fault tours** (CF1-CF8, three each). Each third of the clean tours, and each repeat of a fault, uses one
  held-out setting: scene appearance, camera placement (calibrated by S1), or sensor.
- **Pose:** the cube is held in grasps and orientations of tours not used in development. The start offset stays within ±1
  mm and ±1°, because G2 and G4 are verified only there. Larger pose offsets are tested in S8a, not in S8b.
- A fault tour whose fault was never injected is replaced once from a reserve list. The injection flag decides this, never
  the detection result. Clean tours are never replaced.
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
  | 55900-55999 | unassigned G5 reserve | none |

- **Streams:** `[52, s, 1]` list, `[52, s, 2]` S2 visuals, `[52, s, 3]` S8a visuals, `[52, s, 4]` view 2,
  `[52, s, 5, camera, view, kind]` frame noise (kind 0 metering, 1 exposed), `[52, s, 6, camera]` fixed pattern (one per
  state and camera), `[52, s, 7, k]` turn and slip cells, `[52, s, 8, k]` camera placement and calibration noise.
- **Check (`FACT`):** no registry overlap and no seed use in any branch, by the author (31 branch heads) and by the
  reviewer (all 12,379 blobs in history). Repeated at the freeze.
- **Development of W-1 to W-5** may use the 18 registered but never rendered development seeds 34722-34739.
- **Used, never scored:** 29800-29809, 34700-34739. **Excluded:** 28151-28199 except s28158, which is used development data
  for S3; 33000-33999; 34000-34999 outside the development block; 52000-52999.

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
| CF4 | slip in arm A's grip, ≥ 2 mm or ≥ 4° by the audit | camera record |
| CF5 | wrong layer | camera record |
| CF6 | pose ambiguity (undeclared 90° setup rotation) | camera record |
| CF7 | camera fault | either channel |
| CF8 | drop | either channel |

- "Caught on the camera record" = the monitor's own decision is a detected fault, or a stop with state UNKNOWN. The camera
  decision is also evaluated after a robot-signal stop. Every record names the channel that acted first.
- An UNCONFIRMED end without a stop is a miss.
- **CF4 injection is not known yet.** Halving arm A's grip to 10 N did not make the cube slip in the one G2 sensitivity run
  (at most 0.10 mm and 0.43° per move, `E8_scored_g2/results/G2-6/grip10_s30603.json` on `main`). S5 must find an
  injection that produces a harmful slip without a drop (W-4).
- G4 has no robot-signal rule for slip in arm A's grip. **If S5 shows no working camera slip test, H10 and CF4 fail and G5
  is NOT PASSED as registered.** A narrower G5 without slip would need the user's gate reading and a new revision. Its
  claim would say: "slip in the holding grip is not detected by camera".

## 5. Criteria

### 5.1 H1 rule

- **Unit:** a distinct posed state. Noise seeds, views, controls, turned and slipped versions of one state are not extra units.
- **Reported:** view 1, view 2 or the fused reading is KNOWN. **Confident-wrong:** any KNOWN reading differs from the label.
- The 300 are counted on the 420 main states. A wrong state anywhere in the stage fails H1. No pooling across stages.
- This allows 120 of 420 states (29 %) to stay UNKNOWN; the register's plan allowed 60 of 360 (17 %).

### 5.2 Other lines

- **Alias faults (S2, S8a main):** a false alias fault costs one of four cameras. At 31.1 check points per tour, one lost
  camera per tour is 1 image in 124 (0.8 %), or 6.2 % of states with 8 images each. Line: one-sided upper bound of the
  share of states with any alias fault ≤ 6.2 %, which means at most 17 of 420.
- `poor_alignment` faults: with CFG15B the same line applies to all fault kinds together. With CFG14 they are reported as a
  missed target.
- 0 wrong facelets in KNOWN states; wrong facelets ≤ 0.5 % of read facelets.
- Bumps: every bumped camera flagged or compensated within 2 px.
- The earlier single-view line (lower bound ≥ 0.50) is reported as met or missed.

### 5.3 Missing, void and abstained readings

| Event | H1 | H1x, H2, H10 | Stage |
|---|---|---|---|
| UNKNOWN | not reported, not wrong | not identified / outside; stays in the denominator | reported by reason |
| No KNOWN pre-turn reading in a turned state | unchanged | excluded from H3, counted and reported; H3 needs ≥ 100 faulted and ≥ 105 correct states left | too few: UNDERPOWERED |
| Void (exception, or labels disagree) | not reported | not identified; stays in the denominator | more than 1 % void: cannot pass |
| Interruption | re-run with the same trial and seeds | same | at most 6 starts |
| No record when the run ends | not reported | not identified | INCOMPLETE; cannot pass |
| Draw skipped before rendering | replaced from the reserve | same | listed; more than 5 % stops the build |
| Clean tour ended for any reason | no effect | counts against H8 | reported with its cause |

UNDERPOWERED and INCOMPLETE are not passes.

### 5.4 Stop rules

- Lists have a fixed length and run to the end; no interim look or extension. Integrity violation: INVALID.
- **S2 fails:** RCA; one revision may be tested on the second sub-block; both attempts are reported.
- **S8a and S8b run once.** A failure means G5 NOT PASSED. A new attempt needs a new pre-registration and new seeds.

### 5.5 Verdict

G5 PASSES only if S1, S6, S8a and S8b pass at the frozen commit and the user signs the gate.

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
| Alias line at the development rate 3/528 per image, if images were independent | passes with probability 0.40; at 0.2 % per image 1.00 |
| H8 (10 of 12) at a true completion rate of 0.95 / 0.90 / 0.80 | 0.98 / 0.89 / 0.56 |
| H3 faulted: 142 of 150 needed; H10 slips: 114 of 120; H10 pose: 156 of 165 | |
| 0 missed in 24 fault tours / 3 of one fault | bound 12 % / 63 % |

The groups could really fail: nothing is known about the reading rate there. The alias line fails more often than not if
step 16 brings no improvement.

### 6.3 Compute (`INFERENCE`; one process; no waiting time)

| Stage | Hours |
|---|---|
| Step-15b final check | 1.7-2.2 |
| S2, 460 states | 2.9-4.3 |
| S8a, 660 states with turned and slip frames | 5.9-8.5 |
| S1 for 60 moved rigs (4,800 renders) | 1.3-1.6 |
| S7, 12 tours at 2.2-2.9 h | 26-35 |
| S8b, 36 tours, if none stops early | 79-104 |

Caps: S2 12 h, S8a with its calibrations 16 h, S1-S5 together 48 h. ⟦WAIT: S7 and S8b caps, set by the user after S7 is
planned⟧. No G5 render runs during PR3 (P-218 (2)) or beside a scored G4 run. Compiling a plan took 24-32 CPU-seconds per
operation in the G6 estimate, so planning inside a tour adds minutes, not hours.

## 7. Integrity and isolation

### 7.1 Runtime inputs

| Runtime may read | Runtime must not read |
|---|---|
| RGB frames, exposure factor, declared pixel format | cube body, joint or sticker poses; `cube_logic.observe` readings |
| the calibration file made by S1 | the simulator's camera definition; segmentation, depth, geom ids |
| cube design constants and colours; fixed design-camera constants | the sensor level or noise seed of a frame; nuisance draws |
| robot joint encoders, gripper apertures, wrist force / torque | audit checks, lattice residuals, magnet counters |
| kinematics of the robot's own geometry | any cube element of the kinematic model |
| own earlier observations; the plan made from its own reading | **the declared start state, the hidden turns, the recolouring X**, oracle fields, label files |

Privileged use in development, disclosed: labels scored every tuning step, and the noise constants match the simulated
sensor.

### 7.2 Tests

1. Static test: runtime modules name nothing forbidden; a planted name must fail it.
2. Poison test: corrupted cube truth leaves readings, plans, decisions and `d.ctrl` hashes identical.
3. **Wrong declared start:** a false start state in the harness changes no runtime decision.
4. Positive control: images of another legal state change the reading, the plan and the decision.
5. **Dummy monitors:** the verdict code must fail an always-stop and an always-continue monitor.
6. Every record lists its input hashes; the verdict recomputes reading and plan from them.

Today (`FACT`): static and poison tests exist for the recorded-tour path only; D54 still starts its belief from the declared
start (W-7).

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

| PH | v2 value | Rec |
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
| PH-13 | recorded c1 postures; the data wait | G5-8 |
| PH-14 | §3.3 groups | G5-14 |
| PH-15 | 1 : 1 : 1 : 1, bright its own cell | G5-4 |
| PH-16 | 12 h, 16 h, 48 h | G5-13 |
| PH-17 | robot signals and camera images | G5-11 |
| PH-18 | tier 1, stop only | G5-10 |
| PH-19 | M1-M6, exception off | G5-10 |
| PH-20 | gating at the post-turn point, 3° | G5-12 |
| PH-21 | robot-made hidden scramble | G5-16 |
| PH-22 | wrist cameras as an ablation only | G5-9 |
| PH-23 | P only at runtime; U1-U3 | G5-15 |

## 10. Needed work

Size is given as code, renders and machine time. No result is assumed.

| W | Work | Size | Depends on | Claim without it |
|---|---|---|---|---|
| W-1 | Step-15b final check, then step 16 (alias test) under a pushed protocol | 1.7-2.2 h; then one small estimator change and one re-check of about 1 h | PR3 end | alias line likely missed; S2 fails |
| W-2 | S1 routine: target, detector, least-squares fit, tests | new module; 80 renders per rig (about 1.5 min) | PR3 end for renders; code can start now | gate item 1 not met; G5 cannot pass |
| W-3 | Pose estimator without the 1° bias; slip test on pairs | new module on existing images, then about 40 pairs (320 renders, 5-7 min) | PR3 end (the occlusion mask loads MuJoCo) | pose is an input only: gate item 2 met for colour, not pose |
| W-4 | CF4 injection that slips ≥ 2 mm or ≥ 4° without a drop | a few short development turns; number unknown | PR3 end; W-3 for the camera part | "slip in the holding grip is not detected by camera"; gate item 5 not met |
| W-5 | Post-turn test, layer test and metered view 2 at nominal | 22 battery states, ≤ 176 renders, minutes; plus estimates | PR3 end | H2 and H3 rest on untested settings; S2 does not start |
| W-6 | Executor: hidden part ending at the standard start grasp, a pause for reading, a second plan in the same run, camera hook | a new revision of G4-frozen `seq_tour.py`; one development tour (2.2-2.9 h) | G4 sign-off | gate item 4 shown for the monitor only: a gate-reading question for the user |
| W-7 | D54: belief from the first reading, exception off, slip rule, dummy monitors | code and tests, no MuJoCo | none | declared start leaks into the monitor; H5 fails |
| W-8 | D52: final settings, sensor model, two-view unit, cells, lines and streams of this draft | code and tests with the fake executor, no MuJoCo; then a first real run | none for code; PR3 end to run | S2 cannot be scored |
| W-9 | White-balance error and vignetting in the sensor model; source check of the values | small simulator-side change and tests, no MuJoCo | none | no held-out sensor group; the claim drops "sensor", and the camera axis rests on placement |
| W-10 | Recorded c1 tour s28158: postures and first real c1 readings | about 3 h, G4 side | PR3 and its report | S8a cannot start |
| W-11 | Offline planning test | code; solver and planner run without rendering | S2 readings | H9 rests on tours only |

## 11. Known weaknesses

1. **The design now needs much that does not exist:** W-2, W-3, W-4 and W-6 are new capabilities. G5 may fail on any of them.
2. **Usefulness evidence is 22 tuned states** and a stand-in second view.
3. **Nothing is known about the held-out groups.** If the reading rate there is 0.6, all four pass with probability 0.04.
4. **24 fault tours are few:** three per fault bound one fault's miss rate only at 63 %.
5. **H8 is a low bar:** 10 of 12 shows only that the system completes more often than not.
6. **The three-turn scramble is small.** It shows that planning uses the reading, not that a hard state is solved.
7. **S8b does not extend the cube pose** beyond G4's verified start range.
8. **The pose limits come from one fingertip pilot** (P-106, 18 runs) and one recorded grasp-error range.
9. **The simulated target, kinematics and noise model are ideal** in ways that help calibration and reading.
10. **S8b is expensive:** up to 104 machine-hours.
11. Verdict and re-scorer share one author; labels come from the simulator that made the images.

## 12. Limitations to state with any result

Simulation only; one software renderer, cube model, robot pair and camera family; exact joint angles; no lens distortion,
motion blur, reflections or sticker wear; c1 receives only; tier-1 stop only; development and test share the simulator.
