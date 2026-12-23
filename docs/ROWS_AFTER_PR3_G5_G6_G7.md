# Decision-log rows needed after PR3 for G5, G6 and G7: drafts

**`PROPOSAL`; not in force.** Written 2026-12-23 while PR3 ran and `main` had to stay unchanged. No PR3 result was known. The
coordinator copies the rows into `docs/DECISION_LOG.md` after PR3 has ended. `P-⟦n⟧` is a number to fill in.

**G4 is not here.** Its rows are in `docs/ROWS_AFTER_PR3_DRAFT.md` (branch `g4-post-pr3-plan`; it also holds the row for the G6 rule
G-24 (iv) b) and in `experiments/E9_scored_g4/patches/FREEZE_COMMIT_EDITS.md` section 2.10 (branch `g4-freeze-r3`, rows C1 to C9). Row C8
there also settles the G6 question V3-12.

**Who approves.** "P-214" = covered by the standing approval, recorded only. "USER" = it changes an approved row, or what a
gate means, so an explicit yes is needed, although the user has already been told most of these.

## 1. For the user: nine questions in plain words

| # | Question | If you say yes | Rows |
|---|---|---|---|
| 1 | **Is G5 judged strictly?** If the cameras cannot notice that the cube slipped in arm A's grip, G5 stays open. The same if the robot does not plan from what the cameras read. No smaller claim is accepted instead | G5 is harder to pass, and a pass means what the gate says | G5-A |
| 2 | **May G5 use about 105 to 151 hours of machine time** for its last two stages, and up to 70 more if tours must be replaced? You get a new estimate before they start | planning can go on; nothing starts yet | G5-B |
| 3 | **May two older rules change for G5 only?** In G5 the robot may stop because of a camera reading; until now only robot signals counted. And a different, simpler tour is recorded for development | the camera can do its job in G5; G4 stays as it is | G5-C |
| 4 | **Is the scramble in G6 shown by coloured stickers,** and does the robot plan only from its camera reading? The counted solves then wait until G5 has passed | G6 can meet its gate, but later. The older plan, without cameras, could not | G6-A |
| 5 | **Does a wrong camera reading count as a failed solve?** No new draw, no second reading | the success rate includes reading errors | G6-B |
| 6 | **What happens after a crash in G6?** Caused from outside: that solve may start again once. Our own fault, unclear, or a restart of WSL: that solve has failed. The other solves go on | one crash does not end days of work, and no failure is hidden | G6-C |
| 7 | **When may the boxes of the G6 gate be ticked?** "One verified solve" only for a solve that passed on its first attempt. "Tested on many scrambles" only when all planned solves of that stage are done | a run that is stopped early cannot look complete | G6-D |
| 8 | **Is there a fixed test before the long solves?** Seven practice solves with at least 200 robot operations, and few enough failures. If it fails, the long solves are not run. Also: may G6 run beside your other project, with longer time limits? | up to 16 days of machine time are not spent on a robot that is not ready | G6-E, G6-F |
| 9 | **Do we publish G1 to G4 before G5 and G6 are done?** As a release that says openly what is missing, not as a passed G7. Then also: where the 35 missing files are published, and how the comparison "learned against classical control" is met | something citable much sooner | G7-A, G7-B, G7-C |

**Recommendation: yes to all nine.** For 9: once G4 has an outcome.

## 2. G5 rows

### 2.0 The 18 rows that already exist

Rows G5-1 to G5-18 are ready to paste in `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2_1.md` (branch
`g5-perception-kickoff`, `056a34e`). They are not repeated here. **Two things to correct when pasting:**
- All 18 are labelled P-214. By the rule above, **seven need the user**: G5-8 (changes P-202 (1)), G5-11 (changes P-181 R1), and G5-3, G5-10,
  G5-14, G5-16 and G5-17, which say how the gate is read. Questions 1 and 3 cover them.
- G5-13 says the hours were "accepted in principle by the user". The same file calls this one of "the coordinator's answers". Question 2
  settles it; until then the row should not say that the user accepted.

### 2.1 New rows

| Row | Exact text | Amends | Source | Approval | Blocks |
|---|---|---|---|---|---|
| **G5-A** | **G5: the strict reading of two gate items (draft plan v2.1, not in force).** (1) If the camera slip test for arm A's grip fails, or no such test exists, the item "injected failures detected or appropriately safe-stopped" is not met and G5 stays open; the claim is not narrowed. (2) The item "no simulator cubie truth supplied to final perception-based planner" needs a robot that plans and executes from its own camera reading; watching alone does not meet it. (3) Rows G5-3, G5-10, G5-14, G5-16 and G5-17 are adopted with this reading. | reads the G5 gate in `VALIDATION_PLAN.md`; its text does not change | `056a34e`, answers (b) and (c) | **USER** (1) | the G5 freeze; work on the slip test and on the executor |
| **G5-B** | **G5: machine time.** S7 and S8b may use about 105 to 139 machine-hours, about 115 to 151 with second plans and camera work, and 53 to 70 more for up to 24 replacement tours. This is approval in principle: a fresh estimate goes to the user before S7 starts. The other limits are those of row G5-13. | – (new; replaces the words "accepted … by the user" in row G5-13) | `056a34e`, answer (a) | **USER** (2) | S7, S8b |
| **G5-C** | **G5: two older rows change for G5 only.** (1) P-181 R1 ("robot signals only"): in G5 tours the camera record may also stop the tour, as row G5-11 says. The oracle stays audit only, and G4 is unchanged. (2) P-202 (1): the recorded development tour is the c1 tour s28158 instead of 28146, as row G5-8 says. | P-181 R1; P-202 (1) | `056a34e`, rows G5-11 and G5-8 | **USER** (3) | the closed-loop work; the recorded tour |
| **G5-D** | **G5: after the second view arm A does not go back.** If a reorientation was made for the second view, arm A keeps the grasp it then holds, and planning starts from that grasp. The grasp is known from the robot's own command. The executed reorientation is written into the plan as already done. | plan v2.1 §2.3 (draft); fits row G5-6 | `b6ff3d0`, D59 `DESIGN_REVISION_2.md` decision 1 | P-214 | the planner and compiler for S7 and S8b |
| **G5-E** | **G5: an OK never clears a slip flag.** Once a slip is flagged, the tour ends in a safe stop, whether or not a later check confirms the slip. The option to clear a flag is removed from the code. | makes row G5-10 precise | `b6ff3d0`, decision 2 | P-214 | the monitor |
| **G5-F** | **G5: white-balance error.** In the held-out sensor test red and blue are shifted in opposite directions by 10 to 15 %, and green is fixed. | makes row G5-14 precise (it gave no direction) | `b6ff3d0`, decision 3 | P-214 | the sensor settings, before the freeze |
| **G5-G** | **G5: a fault stopped under the wrong name.** It counts as caught, not as recognised. Every report gives three counts: named correctly, named otherwise, stopped with UNKNOWN. | plan v2.1 §4.2 (two counts); fits the gate words "detected or appropriately safe-stopped" | `b6ff3d0`, decision 4 | P-214 | the S8b verdict |
| **G5-H** | **G5: the calibration set.** Arm A shows the target in 40 poses instead of 20, within ±120 mm and with tilts up to 35°, at one exposure of 0.4 of the full one, for R1, R2 and the calibration of moved cameras. Disclosed: the set was chosen after 20 poses failed on made-up data (0 of 10 rigs accepted; with 40 wide poses 3 of 5). Exposure 0.4 is the fallback of the protocol: it removed the orange-yellow errors, but 94.1 % of regions were right against a line of 95 %. Step 19 is unfinished. | plan v2.1 §2.2 and its S1 row (20 poses); row G5-17 | `e6d5be0` (protocol), `c56f42c` (interim result), `321cccd` (step 18) | P-214 | R1 and R2, the first renders |

**Two effects to check for G5-H** (`INFERENCE`): the 60 moved rigs of S8a need about 9,600 renders instead of 4,800, about 2.6 to 3.2 hours instead
of 1.3 to 1.6. That should fit the limits of row G5-13, but the plan's table must be redone. And the edge finder must be scaled to the darker
images; `step18_s1_from_renders.py` did not do this at `c56f42c`.

## 3. G6 rows

Source unless named otherwise: `experiments/D49_g6_offline/PHASE_6_G6_PREREGISTRATION_DRAFT_v3_1.md` at `362df4f`, branch
`g6-offline-tools` ("v3.1"). Earlier G6 choices are in P-215.

| Row | Exact text | Amends | Source | Approval | Blocks |
|---|---|---|---|---|---|
| **G6-A** | **G6: how the gate is met (draft v3.1, not in force).** The scramble is shown by the sticker colours of a second, visual model of the cube. The signed-off physics model stays unchanged. Solver and planner work only from a camera reading; no program that decides sees the true scramble. Reading and tour run in one simulation, whose clock stands still while the plan is made. The registered stages S and R start after G5 is signed off; preparation solves may run before. Every claim says that the scramble was shown by colour, that the cube was seen at the start and at the end only, and that the clock stood still. | P-215 G-1 (scramble on paper only). The statement of P-202 (3), G-31, stays true for runs without cameras | v3.1 §3, V3-1 | **USER** (4) | stages S and R; the executor with a pause |
| **G6-B** | **G6: a wrong reading is a failed solve.** The list of a camera stage holds seeds and scrambles, but no solution, no plan and no redraw. If the reading is wrong, missing or impossible, or no plan can be made from it, the solve is a failure and stays in N. Reading failures are also reported on their own. The redraw rule stays for preparation without cameras. | P-215 G-8 (at most 5 redraws), for camera lists | v3.1 §3.2; review points D2, N1 (`9b46a47`) | **USER** (5) | the lists of S and R |
| **G6-C** | **G6: interrupted solves.** (1) After a crash proven to come from outside, a solve starts again once, from its beginning. (2) "Proven" means what the running runner logged: either it ended the solve itself because less than 1 GB was left or after 6 hours of pause, or the worker was killed by signal 9 while, in the last logged minute, the system's counter of memory kills rose, less than 2 GB was available and the worker was no larger than 1.5 times its plan. That the worker was the victim is an inference, and every report says so; the kernel's own line is not needed. (3) A crash of our own program, an unclear cause, a second interruption, or any restart of the machine or of WSL, deliberate or not, fails that solve. It is never begun again. (4) The other solves go on. (5) Every attempt is reported. A solve that passed after a restart counts in k, but not as a first attempt. (6) Memory: 6 GB free for 10 minutes before a solve; pause below 2 GB, until 6 GB are free; end below 1 GB. | P-215 G-27 (a begun solve without a record fails). G-23 (six starts) stays | v3.1 §5.4, §6.3, V3-14; review `2f13f5b` | **USER** (6) | every G6 run that may be resumed |
| **G6-D** | **G6: when gate items 4 and 5 may be ticked.** Item 4 (one uninterrupted, verified solve): only for a solve of stage R that passed on its first attempt. Item 5 (registered distribution): only when every registered solve of that stage has run to a record or has failed under the rule for interruptions. A stage R stopped after 10 failures leaves item 5 open: "10 run, 20 not run". First-attempt passes are reported beside k of N, each with its interval. | reads the G6 gate; adds to P-215 G-2 c and G-5 | v3.1 §3.1, §5.2, V3-13 (taken), V3-6 (recommended) | **USER** (7) | the G6 freeze |
| **G6-E** | **G6: go rule before stage R.** Count begun and failed operations in the 7 preparation solves (6 short, 1 long). Go only if all seven have a record, at least 200 operations were begun, and failures are at most 2 for 100, 3 for 150, 4 for 200, 5 for 300, 6 for 350 and 7 for 399 begun operations (values between: `g6_go_rule.py`). A failed solve without a failed operation, and a crash of our own program, count as one failure each. No go: no stage R under this plan; stage S alone may be run as a narrower result. In stage R: stop if the first 10 solves all fail. | P-202 (3), G-29 (stage R needs one pass in stage S): adds conditions, removes none | v3.1 §5.3, V3-4; 200 confirmed in review `2f13f5b` | **USER** (8) | the first preparation solve |
| **G6-F** | **G6: machine time and other jobs.** (1) A G6 solve may run beside the user's other project, as P-218 allowed for PR3. No second job of this project runs beside it. (2) Limits for a machine 1.9 times slower: stage S 71 h, stage R 418 h, preparation P 20 h; 9 CPU-hours of compiling for preparation and 40 for the registered plans. S1 stays at 9 CPU-hours, and S1 part 2 with the long solve at 60 h. (3) The partial solve S2 is dropped; two long plans are compiled in S1 instead. | P-201 (3), P-218; P-215 G-11 and G-13 | v3.1 §6.2, §6.3, §4.1; V3-3, V3-5, V3-7 (all recommended, not yet taken) | **USER** (8) | the first G6 machine run |
| **G6-G** | **G6: pose log, in G6 only.** The G6 adapter saves the pose of every piece at each reading, and separate code recomputes the cube state from it. A missing or incomplete log means the solve counts as not solved; the run can still become final. A contradiction means not solved, and the verdict is RERUN_REQUIRED until the cause is found. G4 stays as it is. The effect of the log on a tour is tested once, bit for bit, in preparation. | – (new and stricter) | v3.1 §4.3, V3-2 | P-214 | the first preparation solve |
| **G6-H** | **G6: seeds.** 52100 to 52999 are entered in the seed registry as reserved for G6. | carries out P-215 G-7, no change | v3.1 §4.2, V3-10 | P-214 | the lists of P, L, S and R |

**Two differences from G4 that a reader will ask about.** They are intended, and the rows should not be made equal by mistake:
- One crash of our own code ends the **G4** scored run as NOT PASSED (row C2). In **G6** it fails that solve only. Reason: G4 needs all 30 tours, so
  one failure decides anyway. G6 reports k of N.
- A restart of the machine counts as an outside cause in G4. In G6 it fails the solve, because a later restart cannot prove what ended the solve.

`RESUME_ENABLED` stays off until a paused and an unpaused tour were compared bit for bit after PR3, and row G6-C is recorded.

## 4. G7 rows

Nothing in G7 has been decided since P-213. These are recommendations.

| Row | Exact text | Amends | Source | Approval | Blocks |
|---|---|---|---|---|---|
| **G7-A** | **G7: an earlier release.** Once G4 has an outcome, G1 to G4 are released with their failures, under the tag `v0.1.0`. The release says that G5 and G6 are open and that it is not a passed G7. The user creates the tag and the release. | – (answers G7-3, U-R2 and U-R10) | `docs/G7_WHAT_IS_LEFT.md` §3, `105500c` (`g7-techreport-update`) | **USER** (9) | the release |
| **G7-B** | **G7: where the 35 files go.** As a file on the GitHub release; also in an archive with a DOI only if the paper needs one. The robot file with the +3 mm pad value is included, with one sentence that says so. | completes P-213 (2) | `docs/release/G7_RELEASE_CHECKLIST.md` U-R1, U-R5, `66ea534` (`g7-repro-guide`) | **USER** (9) | building the package; every robot simulation by a reader |
| **G7-C** | **G7: the item "Classical/RL ablations".** Its text becomes: "a classical against RL comparison where a skill qualifies under P-168 R-3; otherwise the qualification screen, its data and the neutral result are reported". | the G7 gate text in `VALIDATION_PLAN.md` | `docs/G7_PLAN_DRAFT.md`, G7-1 a | **USER** (9) | G7 sign-off |
| **G7-D** | **G7: checks from a public copy.** `verify_g1.py` and `verify_g2.py` may load MuJoCo with model building blocked, run once each from a fresh public copy, on a quiet machine. After the package is built, check V1 is made: unpack it in a fresh copy, then expect 7 of 10 for PR2 and all checksums right. | P-213 (V1 was not approved there) | `docs/STRANGER_TEST_2026-12-22.md` §2.2; checklist U-R3 | P-214 | the tag |
| **G7-E** | **Merges after the G4 freeze.** Order: `g7-repro-guide`, `g7-techreport-update`, `g6-offline-tools` (contains `g6-s1-tools`), `g6-scaling-bench`, `g5-perception-kickoff`, `g5-s2-harness`, `g5-s3-motion`, `g5-plan-from-camera`, `g7-stranger-test`. In the merge of `g5-s2-harness`, `D52_g5_scored` becomes `D60_g5_scored`. `NOTICE` gains the new robot images. | – | `docs/STRANGER_TEST_2026-12-22.md` §4 | P-214 | one consistent `main` |

The rehearsal behind G7-E did not include `g5-plan-from-camera` and `g7-stranger-test`, and the G5 and G6 branches have moved since. It must be repeated.

## 5. Take care when the PR3 result row is written

`FACT` (`STEP19_PROTOCOL.md` §1, `STEP19_RESULTS.md` §1): the G5 render program starts only if `main` has a row that records the PR3 result. The row must have a title in
the form of P-207, say that the run state is COMPLETE or that the pilot is closed, and have a status beginning "APPROVED (USER". Other wording keeps
all G5 renders blocked. An approval under P-214 counts.

## 6. Not decided yet: no row

| Point | Where | Needed before |
|---|---|---|
| **Slip across a carry.** A calibration that passes today's limit can hide a slip of 2.0 to 2.2 mm when the gripper turns by 180°. Recommended: a tighter limit (0.10 mm at the cube), and test pairs with carries. The weaker fallback would narrow the claim and needs the user | `SLIP_ACROSS_CARRIES.md` §3, `b6ff3d0` | S1 and S5 of G5 |
| Limits for three injected faults (CF6: a multiple of 90°; CF7: a camera dead, frozen or moved by 1°; CF8: a fall of 20 mm), and the strict line on complete records | D59 `DESIGN_REVISION_2.md` | the S8b freeze |
| The rule that accepts or refuses a calibration | step 19, unfinished | R1 can be judged |
| 10 short and 30 long registered solves in G6 | v3.1, V3-9 | the G6 freeze, with measured times |
| What G6 does if PR3 fails (recommended: nothing runs) | v3.1, V3-11 | only then |
| G6 rows that wait for PR3 or G4: G-9, G-33, G-32, W-1 to W-3, and one approval per machine run | v3.1 §9 | as listed there |
| Outside release tasks: second computer, human reviewer, GrabCAD terms, notice text, citation file | `G7_WHAT_IS_LEFT.md` §4; checklist U-R6 to U-R12 | the release |
