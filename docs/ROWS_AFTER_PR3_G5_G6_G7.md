# Decision-log rows needed after PR3 for G5, G6 and G7: drafts

**Everything here is a `PROPOSAL`; nothing is in force.** First version 2026-12-23 (`60554223`), brought up to date the same day while PR3 ran and `main` stayed at
`49cac47f`. No PR3 result was known. The coordinator copies rows into `docs/DECISION_LOG.md` after PR3 has ended. `P-⟦n⟧` is a number to fill in.

**Reading guide.** Section 1 is for the user (3 minutes). Sections 2 to 4 hold the row texts. Merges: `docs/MERGE_REHEARSAL_2026-12-23.md`.

**G4 is not here.** Its rows are in `docs/ROWS_AFTER_PR3_DRAFT.md` (`g4-post-pr3-plan`) and in `FREEZE_COMMIT_EDITS.md` section 2.10 (`g4-freeze-r3`). Two G4
questions there are also the user's own: the compute cap (row 4b), and what follows if PR3 fails (P-210 (2)).

## 1. For the user

**Who has to answer (`PROPOSAL`).** By its words, P-214 covers every recommendation you do not object to. This file asks for **your own answer** in five cases: a rule or
claim gets easier; a row you approved yourself changes; days of your laptop are used; something is published; or a rule names you. Otherwise "P-214" is enough and you are told.

| # | Question | Who | Recommendation |
|---|---|---|---|
| 1 | **Is G5 judged strictly?** If the cameras cannot notice that the cube slipped in arm A's grip, or the robot does not plan from what they read, G5 stays open | P-214 may cover it: stricter only. You are told that the count in row G5-3 is easier than in an older draft | Yes |
| 2 | **May G5 use about 105 to 151 machine-hours** for its last two stages, and up to 70 more for replaced tours? | **Your own answer.** A draft row says you accepted this; its own file calls that the coordinator's answer | Yes in principle; new estimate before they start |
| 3 | **May two older rules change, for G5 only?** The robot may also stop because of a camera reading, and another tour is recorded for development | **Your own answer:** you approved both rows (P-181, P-202) | Yes; G4 stays as it is |
| 4 | **Is the G6 scramble shown by coloured stickers,** read by camera, while the clock stands still for planning? Counted solves wait for G5 | **Your own answer:** it decides what "solved a scrambled cube" means | Yes, and every claim says so |
| 5 | **Does a wrong camera reading count as a failed solve?** No new draw, no second reading | P-214 may cover it: stricter | Yes |
| 6 | **After a crash in G6 proven to come from outside, may that solve start again once?** The same for the repeat run. Every other crash fails the solve | **Your own answer:** easier than today's rule | Yes |
| 7 | **When may the last two G6 boxes be ticked?** One only for a solve that passed at its first attempt, the other only when all planned solves are done | P-214 may cover the rule: stricter. A tick is reported to you first in any case | Yes |
| 8a | **Is there a fixed test before the long solves?** Seven practice solves, at least 200 operations, few enough failures; otherwise no long solves | P-214 may cover it: stricter | Yes |
| 8b | **May G6 run beside your other project, with up to 489 hours (20 days) of machine time** for the counted solves at slow speed, preparation extra? | **Your own answer** | Yes, later: nothing can start yet (section 3) |
| 9 | **Do we publish G1 to G4 before G5 and G6 are done?** Openly as unfinished. Also: where the 35 missing files go, and the new wording of the item "learned against classical control" | **Your own answer:** publishing, your account, and the text of a gate | Yes, once G4 has an outcome |
| 10 | **Only if PR3 fails: may the G5 and G6 code be merged without a G4 freeze?** P-201 (3) lets it in only after that freeze, which would then not come | **Your own answer:** you approved P-201 | Yes for the code; no new runs by that |

**Never under P-214:** every further set of practice solves in G6. Each needs your own explicit yes to that one set, in fixed words (row G6-I). Nothing to answer now.

**Needed first:** 9 and 10 after the PR3 result; 3 before the G5 tour is recorded; 2 before stage S7. Questions 4 to 8 wait until G5 is further.

## 2. G5 rows

**Rows G5-1 to G5-18** are ready in `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2_1.md` (`g5-perception-kickoff`, `056a34e`). Correct two things when
pasting: G5-8 and G5-11 are labelled P-214 but belong to question 3; and G5-13 must not say "accepted in principle by the user" before question 2 is answered.

| Row | Text | Amends | Source | Approval |
|---|---|---|---|---|
| **G5-A** | **G5: strict reading of two gate items (draft v2.1, not in force).** (1) If the camera slip test for arm A's grip fails or does not exist, the item "injected failures detected or appropriately safe-stopped" is not met and G5 stays open; the claim is not narrowed. (2) "No simulator cubie truth supplied to final perception-based planner" needs a robot that plans and executes from its own camera reading. (3) Rows G5-3, G5-10, G5-14, G5-16 and G5-17 are adopted with this reading | nothing; gate text unchanged | `056a34e` | P-214 (1) |
| **G5-B** | **G5: machine time.** S7 and S8b may use about 105 to 139 machine-hours, about 115 to 151 with second plans and camera work, and 53 to 70 more for up to 24 replacement tours. Approval in principle: a fresh estimate goes to the user before S7 starts | words in G5-13 | `056a34e` | **USER** (2) |
| **G5-C** | **G5: two older rows change for G5 only.** (1) P-181 R1: in G5 tours the camera record may also stop the tour (row G5-11). The oracle stays audit only. (2) P-202 (1): the development tour is the c1 tour s28158, not 28146 (row G5-8) | P-181 R1; P-202 (1) | `056a34e` | **USER** (3) |
| **G5-D** | **G5: after the second view arm A does not go back.** Planning starts from the grasp it then holds, known from the robot's own command; the reorientation is written into the plan as done | draft v2.1 §2.3 | `b6ff3d02` | P-214 |
| **G5-E** | **G5: an OK never clears a slip flag.** A flagged slip ends in a safe stop, whether or not it is confirmed | G5-10, more precise | `b6ff3d02` | P-214 |
| **G5-F** | **G5: white-balance error.** Red and blue are shifted in opposite directions by 10 to 15 %; green is fixed | G5-14, more precise | `b6ff3d02` | P-214 |
| **G5-G** | **G5: a fault stopped under the wrong name** counts as caught, not as recognised. Reports give three counts: named correctly, named otherwise, UNKNOWN | draft v2.1 §4.2 | `b6ff3d02` | P-214 |
| **G5-H** | **G5: calibration set and acceptance rule.** 40 target poses (not 20), exposure 0.4, edge finder on native colour samples, acceptance settings d3. Disclosed: both choices followed failures on made-up data; exposure 0.4 missed its line (94.1 % of regions right, line 95 %); the new finder missed one of three lines (edges found) | draft v2.1 §2.2, S1; G5-17 | `e6d5be01`, `58ec9a63`, `e2fa5e05` | P-214 |
| **G5-I** | **G5: rules for R1, the first real test of the calibration.** One trial state (4 pictures, never fitted), then set A. One fit. Set B only if A is refused, then one joint fit. The verdict is final and is never repeated; labels stay closed until then. R2 to R4 are rendered only if R1 is accepted **and** scored good. Limit R1 to R4: 1,732 pictures. A refusal is reported as "S1 not passed"; new poses or cameras need a new written step | draft v2.1, S1 | `0f00bdb7`, `785bff29`, `5e2ce57b`, `fb1be198` | P-214 |
| **G5-J** | **G5: how camera readings are scored.** The simulation side saves the frames of every check; verdict and re-scorer each make the readings again from them. The method is not used to score S8b until the open findings below are closed | draft v2.1, S7, S8b | `18e6a950`, `491d7e07` | P-214 |

**State of the work (`FACT`, all UNSCORED):**
- **Step 19 (`e2fa5e05`), made-up pictures only:** d3 accepted 28 of 30 good calibrations and 0 of 78 bad ones. **Review (`d3faf9d3`): READY WITH CHANGES.** Without cases R1 cannot
  have it is 0 of 48 (at most 6.1 %). All 110 disturbed rigs were refused, good or bad. No rate may be claimed for rendered pictures.
- **R1 is prepared, not run.** The review of the preparation (`785bff29`) was READY WITH CHANGES; its points were applied in `fb1be198` and not reviewed again. Run card:
  `STEP20_RUN_CARD.md`. **A refusal is the likely outcome** (review).
- **D59 revision 3 (`18e6a950`), closure check (`491d7e07`): READY WITH CHANGES.** All 7 earlier attacks are blocked, 6 of 16 new cases get through. **Two high findings are open:**
  E5, the held-out sensor setting cannot be saved in the format; E7, one calibration for the whole run, although every moved-camera tour has its own. Before a
  scored run also: a witness outside the run's files (E2) and one complete test run. The reviewer did not run `test_d59_loop.py` (113 tests).

**The PR3 result row opens the G5 renders** (`FACT`, `STEP19_RESULTS.md` §1). The guard reads `main` and wants a title in the form of P-207, the run state COMPLETE or
the pilot closed, and a status that begins "APPROVED (USER". An approval under P-214 counts. Other wording keeps all renders blocked.

## 3. G6 rows

Source unless named otherwise: `experiments/D49_g6_offline/PHASE_6_G6_PREREGISTRATION_DRAFT_v3_1.md` at `04c43d5c` (`g6-offline-tools`, "v3.1"). **No practice solve can
start today:** ten planned code changes are missing, the camera route among them (`FACT`, `V31_CODE_STATUS.md`).

| Row | Text | Amends | Source | Approval |
|---|---|---|---|---|
| **G6-A** | **G6: how the gate is met (draft v3.1, not in force).** The scramble is shown by the sticker colours of a second, visual model; the physics model is unchanged. Solver and planner work only from a camera reading. Reading and tour run in one simulation, whose clock stands still while the plan is made. Stages S and R start after G5 is signed off. Every claim says: scramble shown by colour, cube seen at the start and the end only, clock stood still | P-215 G-1; later G-31 | §3, V3-1 | **USER** (4) |
| **G6-B** | **G6: a wrong reading is a failed solve.** A camera list holds seeds and scrambles, no solution, no plan, no redraw. A wrong, missing or impossible reading, or no plan from it, is a failure and stays in N. The redraw rule stays for preparation without cameras | P-215 G-8, for camera lists | §3.2 | P-214 (5) |
| **G6-C** | **G6: interrupted solves.** (1) After a crash proven to come from outside a solve starts again once, from its beginning. (2) Proven = logged by the living runner: it ended the solve itself (below 1 GB, or 6 h of pause), or the worker got signal 9 while in the last minute the kill counter rose, under 2 GB was free and the worker was at most 1.5 times its plan. Reports call this an inference. (3) Own crash, unclear cause, second interruption, or any restart of the machine or WSL: that solve has failed. (4) The other solves go on. (5) Every attempt is reported; a pass after a restart is not a first attempt. (6) Memory: 6 GB free for 10 minutes before a solve, pause below 2 GB, end below 1 GB. (7) A crashed repeat run starts again once under (2); otherwise the result stands as "not reproduced" | P-215 G-27 | §5.4, §5.5, §6.3; V3-14, V3-17 | **USER** (6) |
| **G6-D** | **G6: gate items 4 and 5.** Item 4 only for a stage-R solve that passed on its first attempt. Item 5 only when every registered solve of the stage has a record or has failed under G6-C. A stage R stopped after 10 failures leaves item 5 open. First-attempt passes are reported beside k of N | adds to P-215 G-2 c, G-5 | §3.1, §5.2; V3-6, V3-13 | P-214 (7) |
| **G6-E** | **G6: go rule before stage R.** Seven preparation solves (6 short, 1 long), all with a record, at least 200 operations begun, failures at most 2 for 100, 3 for 150, 4 for 200, 5 for 300, 6 for 350, 7 for 399 begun operations (between: `g6_go_rule.py`). A solve that ends without a record counts as one failure unless an outside crash is proven; signal 15 and any stop of ours count too. No go: no stage R under this plan. In stage R: stop if the first 10 solves all fail | adds to P-202 (3), G-29 | §5.3; V3-4, V3-16 | P-214 (8a) |
| **G6-F** | **G6: machine time and other jobs.** (1) A G6 solve may run beside the user's other project; no second job of this project does. (2) Limits at 1.9 times slower: S 71 h, R 418 h, P 20 h; compiling 9 and 40 CPU-hours; S1 9 CPU-hours, S1 part 2 with the long solve 60 h. (3) The partial solve S2 is dropped; two long plans are compiled in S1 | P-201 (3), P-218; P-215 G-11, G-13 | §6; V3-3, V3-5, V3-7 | **USER** (8b) |
| **G6-G** | **G6: pose log, in G6 only.** The pose of every piece is saved at each reading and separate code recomputes the cube state. Log missing: not solved. Contradiction: RERUN_REQUIRED | new, stricter | §4.3, V3-2 | P-214 |
| **G6-H** | **G6: seeds** 52100 to 52999 are reserved in the seed registry | carries out P-215 G-7 | §4.2, V3-10 | P-214 |
| **G6-I** | **G6: order, sets and announcements.** (1) All planned code first, then the preparation set (V3-18). (2) Machine checks are announced as such before the first set; they are shown, never counted, and their seeds and scrambles are not used again (V3-18). (3) A repair ends a set and starts a new one with new seeds; earlier sets are reported first (V3-15). (4) **Every further set needs the user's own explicit yes to that set. P-214 does not count.** The row says "explicit yes of the user to preparation set ⟦n⟧, not under P-214" and ends "APPROVED (USER DECISION yyyy-mm-dd)" (V3-20). (5) Camera code that changes after a "go" gets one set of its own, without such a row (V3-18). (6) Every run is announced, committed and pushed before it starts, with seed, solution and plan hash; every announced solve is run, or a row of the user says why not (V3-19). (7) G6 runs from one folder and one branch | new, stricter | §5.3; `27cc059a`, `adb3a977`, `04c43d5c` | P-214 for the rule (8a); each set: **USER** |

**The go rule is closed (`FACT`).** The last check (`adb3a977`) left R1 and R2; both are repaired in `04c43d5c` and the reviewer's cases pass. No further review until the
planned code is built. `RESUME_ENABLED` stays off until a paused and an unpaused tour are compared bit for bit and row G6-C is recorded.

**V3-12 belongs to G4 (P-214).** Recommended: accept that G4's saved cube states are labels, and say so in one sentence. This is row C8 of `FREEZE_COMMIT_EDITS.md` 2.10.
**It must be recorded before the G4 freeze;** without a PR3 pass it lapses.

**Two intended differences from G4:** an own crash ends the G4 scored run, but in G6 fails only that solve (G4 needs all 30 tours, G6 reports k of N). A restart of
the machine is an outside cause in G4, not in G6.

## 4. G7 rows

| Row | Text | Amends | Source | Approval |
|---|---|---|---|---|
| **G7-A** | **G7: an earlier release.** Once G4 has an outcome, G1 to G4 are released with their failures as `v0.1.0`. It says that G5 and G6 are open and that it is not a passed G7. The user creates the tag and the release | – | `docs/G7_WHAT_IS_LEFT.md` §3 (`105500ce`) | **USER** (9) |
| **G7-B** | **G7: where the 35 files go.** On the GitHub release; in an archive with a DOI only if the paper needs one. The robot file with the +3 mm pad value is included, with one sentence that says so | completes P-213 (2) | `docs/release/G7_RELEASE_CHECKLIST.md` U-R1, U-R5 (`66ea5340`) | **USER** (9) |
| **G7-C** | **G7: the item "Classical/RL ablations"** becomes: "a classical against RL comparison where a skill qualifies under P-168 R-3; otherwise the qualification screen, its data and the neutral result are reported" | gate text in `VALIDATION_PLAN.md` | `docs/G7_PLAN_DRAFT.md`, G7-1 a | **USER** (9) |
| **G7-D** | **G7: checks from a public copy.** `verify_g1.py` and `verify_g2.py` may load MuJoCo with model building blocked, once each. After the package is built: unpack it in a fresh copy, expect 7 of 10 for PR2 and all checksums right | P-213 (V1) | `docs/STRANGER_TEST_2026-12-22.md` §2.2 | P-214 |
| **G7-E** | **Merges.** Order, conditions and repairs as in `docs/MERGE_REHEARSAL_2026-12-23.md`. After a PR3 pass: the G4 branches in the runbook's order, then `g7-techreport-update`; G7, G6 and G5 branches after the freeze. `D52_g5_scored` becomes `D60_g5_scored`; `NOTICE` gains the G5 robot images | replaces the order in the first version of this row | rehearsal of 2026-12-23 | P-214; without a freeze **USER** (10) |

## 5. Not decided yet: no row

| Point | Needed before |
|---|---|
| **Slip across a carry.** A calibration that passes today's limit can hide a slip of 2.0 to 2.2 mm at a 180° turn of the gripper. Recommended: limit 0.10 mm at the cube, and test pairs with carries. The weaker fallback narrows the claim: **user** (`SLIP_ACROSS_CARRIES.md` §3) | S1 and S5 of G5 |
| Limits for the faults CF6 to CF8; the strict line on complete records (D59 `DESIGN_REVISION_2.md`) | the S8b freeze |
| 10 short and 30 long registered solves (V3-9), with measured times; G-24 (iv) b (V3-8, row in the G4 draft) | the G6 freeze |
| What G6 does if PR3 fails (V3-11; recommended: nothing runs) | only then |
| G6 rows that wait for PR3 or G4: G-9, G-32, G-33, W-1 to W-3, and one approval per machine run | as in v3.1 §9 |
| Release tasks outside: second computer, human reviewer, GrabCAD terms, notice text, citation file | the release |
