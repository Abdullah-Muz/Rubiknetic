# Decision-log rows needed after PR3 for G4, G5, G6 and G7: the user's page and the drafts

**Everything here is a `PROPOSAL`; nothing is in force, and nothing of G5, G6 and G7 was answered by the user.** The three G4 questions are answered (2026-12-24, "Yes to all three": P-219, P-220, P-223). Last change 2026-12-24 (G5 slide of the cube, hours and proof tour; G6 process test; table in section 0).

**Round 3 (PR3) has ended.** The tools read it as **PASS, but only under exception V8**: 10 of 10 tours passed; two of ten kill-and-resume items failed and are waived by V8. **You accepted this on 2026-12-24 as a passed practice round, on these terms (P-223; exception P-222).** The acceptance approves neither merge 2 nor the freeze nor the scored run.
Numbers and the full disclosure: `docs/PR3_RESULT_TEXTS_DRAFT.md`.

## 0. What you will be asked, in this order

*Brought up to date after P-242 (2026-12-24). Answered so far: the first two lines. Asked now: line 3 only, no answer recorded here.* Numbers: section 1b.

| Order | Question | What a yes opens |
|---|---|---|
| ~~1.~~ **Answered** | G4: the three questions of [`G4_DECISIONS_AFTER_PR3.md`](G4_DECISIONS_AFTER_PR3.md): yes to all (P-219, P-220, P-223) | done: PR3's records are on `main`; the straight-cube test is read (P-233, corrected in P-238); `test_d59_loop.py` 113 of 113 (P-236); G6's file 5 of 6 (P-229); its repeat was refused and stays open |
| ~~2.~~ **Answered** | G4: way I or the first step of way II, pressing the cube straight, up to 60 hours: yes to the first step (P-234). G5: R1 and its corrected check (P-232, P-235) | the pressing **has not begun:** its gain was overstated (P-238). R1 has run: **not passed** (P-237) |
| **3. Asked now** | G4: **aim the hand instead of pressing, or go on with the present robot?** ([`G4_CHOICE_AFTER_THE_TEST.md`](G4_CHOICE_AFTER_THE_TEST.md), correction at the top) | aiming: a design page with its own row, then development runs. The present robot: merge 2 and the way to the freeze, each with its own approval |
| 4. Before any new camera pictures are judged | G5: **may a camera be more than 1 mm off its stated place, if the cube is still seen in the right place?** The new check d5 would drop the plan's 1 mm line (`STEP22_D5_PROTOCOL.md` section 6, `g5-perception-kickoff`; d5 is in development, made after R1 was seen). *Withdrawn: R1b (P-240, P-241)* | d5 may judge a successor of R1; new renders need a yes of their own |
| 5. After line 3 | G5: one proof tour of the pausing version, about 2.3 h (18). It is ready; a changed robot program would make a repeat necessary | next: the same tour with cameras and planning in the pauses |
| 6. Before the G4 freeze | G4: drop test D45 and drop check (A6, A7), time limit (A3), crash rules (A4). *Told, not asked:* a separate gap check of every scored plan (P-239); what happens to a plan below 15 mm is fixed before anybody looks, and the list of the plans, with their SHA-256 **and turns,** is committed in the step that makes them | the freeze, then G4's scored run, which you start |
| 7. After the scored run | G4's sign-off; publish G1 to G4 (9) and the licence points (11, 12) | release `v0.1.0`; the first G6 plans |
| 8. Before any registered G5 run | G5: the usual slide of the cube (20); camera may stop the robot (3); stopped tours (17); machine hours (2). *Told, not asked:* stricter "completed" (H8), stricter calibration line (S1) | the stages S7 and S8b |
| 9. After G4, before the first G6 plans | G6: beside your other project (8b); limits for computing plans (19); scramble shown by stickers (4) | the first two long plans |
| 10. Before the first G6 practice solve | G6: second start after an outside crash (6); **24 instead of 20 hours for the practice list, because the compiling lies inside the solves (choice R)**; seeds and exactly this run | machine checks, then practice solves |
| 11. After S8b | G5's sign-off (14) | the lists of the counted G6 solves |
| 12. Before the counted G6 solves | G6: how many and the other list values (13); repeat run (15); each list. *To be fixed before (`PROPOSAL`):* counted plans are accepted only from a list with turns that is committed first | the counted solves; after them G7 |

## 1. What you are asked now: line 3 above

**The G4 questions stand on one page, with your answers: [`G4_DECISIONS_AFTER_PR3.md`](G4_DECISIONS_AFTER_PR3.md).** A1 is answered (P-223). A2 (longer runs beside the other project), A6 (D45 before D-3) and A7 (the drop check) are asked after line 3 is answered. The table below is kept as it was.

**The earlier set (A1 answered; A2 and A6 later)**

| | Question | My recommendation | If nothing is decided |
|---|---|---|---|
| ~~A1~~ **yes, P-223** | Do you accept the reading "PASS under V8"? Without the exception, which was made after the crash, this run would not have passed | Read the disclosure first (section 3 of the page above); then yes, with that disclosure in every report | Nothing follows: no merge, no freeze, no G5 pictures |
| A2 | May the next G4 jobs run beside your other project? | Yes; one job of ours at a time | They wait until the other project is not running |
| A6 | May the drop test D45 run before the fault tours D-3? Three rows say the other order | Yes: one page, `docs/G4_DROP_CHECK_DECISION.md` | D-3 runs first, as the rows say |

The long runs are started by you, as before. *Days later, before G4 is frozen:* A3, what happens at the time limit of 120 hours; A4, fixed rules for crashes in the scored run; A7, the drop check that can stop a good tour by mistake (after D45). Undecided, today's rules stay.

*Kept, not needed now: the case FAIL.* It would have asked A1 and A2 as well, and after the analysis A5, how G4 goes on. It comes back only if you do not accept the reading.

**What can wait, in this order**

| When | Questions (numbers: section 1b) |
|---|---|
| Before a G5 tour is recorded; before the last two G5 stages | may the camera stop the robot (3); one proof tour (18); the usual slide of the cube (20); what a stopped tour counts (17); machine hours for G5 (2) |
| Soon after G4 is signed off, before the first G6 plans are computed | may G6 run beside your other project, and how long (8b) |
| Before the first G6 practice solve | scramble shown by stickers (4); a second start after an outside crash (6); your yes to exactly that run |
| Before the counted G6 solves | how many, and the other list values (13); is G5 passed (14); which solve is repeated (15); your yes to each list |
| Any time once G4 has an outcome; nothing is published without you | publish early (9); the licence entry "TODO" (11); the 3 mm value (12) |
| *Not needed now:* only after a failed round 3 | merge the G5 and G6 code without a freeze (10); G6 until then (16) |

## 1b. All questions that only you can answer

P-214 does not cover these. No answer is recorded here.

| # | Question | Recommendation | If nothing is decided |
|---|---|---|---|
| **A3** | G4, compute cap (row 4b): report the hours at the cap and go on, instead of stopping at 120 hours? With it, please confirm again: a stopped run without a failed tour counts as "not passed" | Yes to both; you first see the hours measured in round 3 | At 120 hours the run stops and you are asked |
| **A4** | G4, crashes in the scored run (rows C1 to C4, C6): fixed rules instead of your choice after each stop? One crash of our own code then ends the run as "not passed" | Yes | You choose after each stop, as today |
| **A5** | *Not needed now.* G4 after a failed round 3: how does it go on (P-210 (2))? | after the analysis | G4 stays open; nothing runs |
| **A6** | G4: may D45 (the robot drops the cube on purpose) run before D-3 (P-201 (3), P-210 (3), P-212 (6) change only in the order)? | Yes; then a change of the drop check would not mean a second D-3 | D-3 first |
| **A7** | G4: the drop check can stop a clean tour by mistake (about 23 % for 20 tours, range 0 to 53 %). Keep it, change it with a fourth practice round, or allow a stated number of such stops? Page: `docs/G4_DROP_CHECK_DECISION.md` | Keep it for now; decide after D45 and before the freeze | The rule stays; one false stop fails the scored run |
| **2** | May G5 use about 135 to 170 machine-hours for its last two stages, and up to about 85 more for replaced tours; together about 255, on a slow machine up to about 290? *Confirmed by a second reader (`g5-pausing-tour`, `2089c715`). Old, too low: 105 to 151, and up to 70 more* | Yes in principle; new estimate before they start | The two stages do not run; G5 stays open |
| **3** | May two older rules change, for G5 only? The robot may also stop because of a camera reading, and another tour is recorded | Yes; G4 stays as it is | The camera may watch but not stop the robot. G5 cannot be passed as planned |
| **4** | Is the G6 scramble shown by coloured stickers and read by cameras, while the clock stands still for planning? | Yes; every claim says so | Only the version without cameras is left. It can never pass G6 |
| **6** | May a G6 solve, or the repeat run, start again once after a crash that provably came from outside? | Yes; every other crash counts as failed | Every interrupted solve counts as failed |
| **8b** | May G6 run beside your other project, up to 489 hours for the counted solves and about 100 for preparation? With it: the partial solve is dropped, two long plans are computed instead | Yes, later; new estimate from measured times | G6 waits until the other project is not running |
| **9** | Do we publish G1 to G4 before G5 and G6 are done, openly as unfinished, and with a new wording of the item "learned against classical control"? | Yes, once G4 has an outcome | Nothing is published |
| **10** | *Not needed now.* Only if round 3 fails: may the G5 and G6 code be merged without a G4 freeze? | Yes for the code; no new runs by that | The code stays on its branches |
| **11** | The package with the 35 missing files: UFACTORY's licence entry for the package that holds the meshes says "TODO"; 25 of the files depend on it. Publish all the same, or ask first? | Ask first; a draft of the question is ready and not posted | The package is not built and not published |
| **12** | The same package: our robot model holds a length of 3 mm, measured on a UFACTORY drawing file for which we found no licence. Publish that number? | Yes; the notice in the package says where it comes from | As in 11 |
| **13** | G6: how many counted solves, and the other eight values of the two lists (row G6-L)? | 10 short and 30 long. **Another number than 30 must be said before the first practice solve** | The lists cannot be built |
| **14** | Is G5 passed? | only after its scored runs | The program refuses to build the G6 lists |
| **15** | G6: if the solve chosen for the repeat run has no record, may the next one that has a record be repeated? (V3-8) | Yes | After an early stop, about two repeat runs in three give no final result |
| **16** | *Not needed now.* G6 after a failed round 3 (V3-11)? | Nothing runs; first G4's scope | Nothing runs |
| **17** | G5: what does a tour count that was stopped and started again (row G5-K)? Proposal: it counts only if two complete repeats are the same, byte for byte; if they differ, the whole run is invalid | Yes; it must be decided before any registered G5 run | Such a run stays INCOMPLETE; S7 does not start |
| **18** | **May the proof tour of the pausing tour run on your laptop?** About 2.3 hours after a start test of two to three minutes; it repeats round 3's tour s28163 with a pause before every operation and compares the two bit for bit. It counts for nothing and changes no file of G4. The exact words, with the exception for your other project: `RUN_CARD_PROOF_TOUR.md` (`g5-pausing-tour`, `7b003dba`; review `b89c9796`: ready for your yes) | Yes, but **asked after line 3 of section 0:** a changed robot program changes the tour and would make a repeat necessary. Before G4's freeze is possible, with your word | G5's tours with pauses cannot start; the claim "the G4 controller with a pause" stays unproven |
| **19** | G6: longer limits for computing the robot plans (P)? Figures and reason only in [`G6_DECISIONS_FOR_USER_2026-12-24.md`](https://github.com/Abdullah-Muz/Rubiknetic/blob/g6-offline-tools/experiments/D49_g6_offline/G6_DECISIONS_FOR_USER_2026-12-24.md) (`g6-offline-tools`) | as there | as there |
| **20** | G5: **When the arm turns the whole cube over, the cube always slides 1 to 2 mm in the gripper, each time in the same way. May the camera check treat this usual slide as normal and stop only for what goes beyond it?** (row G5-N; asked before any registered G5 run, not now) | **Yes,** with a hard stop at 4 mm or 4 degrees, and with the slide named in what we claim. *Price:* a cube may sit about 3.3 mm, after two such moves up to 4 mm, from where it was gripped without a stop; so far 1.5 mm. *Strongest objection:* we would call normal what has only gone well so far. No test shows that 3 to 4 mm do no harm, and the rule was made after we had seen the data | **A no means:** the check as planned stops about 4 of 10 good tours, and G5 can hardly pass; first the cause of the slide would have to be found and removed in G4 |
| **each run** | G6: do you approve these seeds and exactly this list? Also for the machine checks, the first practice set, and every re-run | after its check | That run cannot start |

**All other G6 choices** are in the same file, `G6_DECISIONS_FOR_USER_2026-12-24.md`, and choice R in `G6_OPEN_CHOICES_LISTS_2026-12-24.md` (same branch; `PROPOSAL`). The list with turns: `docs/REVIEW_G6_GAP_AND_LIST_2026-12-24.md` (`g5-d59-review2`); where it and this page differ on who decides, the stricter one holds.

**Covered by P-214: they count unless you object; the rows must not say that you answered.** (H8) In G5 a clean tour is no longer "completed" if a harmful slip went unnoticed or a needed slip check was not measured (row G5-M; you were told, you have not answered). (S1) The calibration of the cameras gets a stricter line of our own, 0.20 mm and 0.25 degrees between the gripper poses of a carry (row G5-O; told, not asked). (1) G5 stays open if the cameras cannot notice a slipped cube, or the robot does not plan from what they read; one count
in row G5-3 is easier than in an older draft. (5) A wrong camera reading is a failed solve. (7) The last two G6 boxes need a first attempt that passed, and all planned solves done. (8a) Seven practice solves with a
limit on failures come before the long ones. (V3-12) One sentence in G4's limits. (G-32) A hanging solve is only marked. (G-9) Three retries per solve. 25 hours as the limit of the machine checks.

**Why this split.** By its words P-214 covers every recommendation you do not object to. Your own answer is asked for where a rule or claim gets easier, a row you approved yourself changes, days of your laptop are used,
something is published, or a rule names you. The coordinator has accepted this split; where two pages differed, the stricter one was taken.

**Limits of G4 found after PR3,** with one approved choice (P-17, joint ranges) that seems to have been left out: `docs/G4_LIMITS_FOUND_AFTER_PR3.md`.

**G4's other rows** are in `docs/ROWS_AFTER_PR3_DRAFT.md` (`g4-post-pr3-plan`; A2 is its section 4, A3 its row 4b) and in `FREEZE_COMMIT_EDITS.md` section 2.10 (`g4-freeze-r3`; A4). Merges: `docs/MERGE_REHEARSAL_2026-12-23.md`.

## 1c. V3-12: the sentence for G4's limits (P-214)

**The decision:** G4 stores the cube's state as labels, not as positions; this is accepted and said in one sentence. It must be recorded before the G4 freeze. (The PR3 reading is accepted, so it does not lapse.)

> The cube states in the records are labels read by the simulator's oracle. The poses behind them are not saved, so the states can be checked against the moves but not recomputed.

**Both places are made (`FACT`, 2026-12-24); nothing is applied or in force.**
- **Freeze series, `g4-freeze-r3` `ad2f1dd7` (unchanged at `acacdb5f`):** patch RW8 (limitation 18) and row C8 now cover every stored state: at the start, after each turn, at the end. SHA-256 of RW8: `801f0dab9b8f3d17dcd37f467f6ff49001e0d12a503c3241b749203c1bb8fdbe`.
- **Runbook, `g4-post-pr3-plan` `2849d71f`:** step P12 (section 2.2, PASS path only) says when row C8 is recorded and RW8 applied, and stops the freeze if either is missing.
- **Proof with git only,** in a temporary index, on the PASS order of the merge page: merge 2, T1 to T3, SC1_01, E4A, E7A, series S (01R to 09), SC1_02, FC1 to FC3, RW4A, RW7, RW8 and FC4A all apply. The state before RW4A differs from the
  one with the old patch in three files only: the runbook, `FREEZE_COMMIT_EDITS.md` and the RW8 patch file itself. RW8 and RW7 give the same text in both orders. No test was run.

| Row | Text | Amends | Source | Approval |
|---|---|---|---|---|
| **G4-S** (= C8) | the text of row C8 in `FREEZE_COMMIT_EDITS.md` section 2.10 (`ad2f1dd7`); copied from there, not from here | – | V3-12, `9c8a37a9` §2 | P-214 |

## 2. G5 rows

**Rows G5-1 to G5-18** are ready in `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2_1.md` (`g5-perception-kickoff`, `056a34e`). Correct two things when
pasting: G5-8 and G5-11 are labelled P-214 but belong to question 3; and G5-13 must not say "accepted in principle by the user" before question 2 is answered.

| Row | Text | Amends | Source | Approval |
|---|---|---|---|---|
| **G5-A** | **G5: strict reading of two gate items (draft v2.1, not in force).** (1) If the camera slip test for arm A's grip fails or does not exist, the item "injected failures detected or appropriately safe-stopped" is not met and G5 stays open; the claim is not narrowed. (2) "No simulator cubie truth supplied to final perception-based planner" needs a robot that plans and executes from its own camera reading. (3) Rows G5-3, G5-10, G5-14, G5-16 and G5-17 are adopted with this reading | nothing; gate text unchanged | `056a34e` | P-214 (1) |
| **G5-B** | **G5: machine time.** S7 and S8b may use about 135 to 170 machine-hours, second plans, compiling and pictures included, and up to 85 more for up to 24 replacement tours; together about 255, on a slow machine up to about 290. Approval in principle: a fresh estimate goes to the user before S7 starts. The figures are an estimate (`INFERENCE`) from round 3's tours, confirmed by a second reader; not in them: repeats after a stop and the scorers reading the frames again (4 to 7 h). *Old figures, too low because the way back of the cube was not counted: 105 to 139, 115 to 151 with second plans, 53 to 70 more* | words in G5-13 | `s8b_hours_2026-12-24.json` and `DESIGN.md` section 8 in `experiments/D63_pausing_tour/` (`g5-pausing-tour`, `5e64cad3`), second look `2089c715`; old: `056a34e` | **USER** (2) |
| **G5-C** | **G5: two older rows change for G5 only.** (1) P-181 R1: in G5 tours the camera record may also stop the tour (row G5-11). The oracle stays audit only. (2) P-202 (1): the development tour is the c1 tour s28158, not 28146 (row G5-8) | P-181 R1; P-202 (1) | `056a34e` | **USER** (3) |
| **G5-D** | **G5: after the second view arm A does not go back.** Planning starts from the grasp it then holds, known from the robot's own command; the reorientation is written into the plan as done | draft v2.1 §2.3 | `b6ff3d02` | P-214 |
| **G5-E** | **G5: an OK never clears a slip flag.** A flagged slip ends in a safe stop, whether or not it is confirmed | G5-10, more precise | `b6ff3d02` | P-214 |
| **G5-F** | **G5: white-balance error.** Red and blue are shifted in opposite directions by 10 to 15 %; green is fixed | G5-14, more precise | `b6ff3d02` | P-214 |
| **G5-G** | **G5: a fault stopped under the wrong name** counts as caught, not as recognised. Reports give three counts: named correctly, named otherwise, UNKNOWN | draft v2.1 §4.2 | `b6ff3d02` | P-214 |
| **G5-H** | **G5: calibration set and acceptance rule.** 40 target poses (not 20), exposure 0.4, edge finder on native colour samples, acceptance settings d3. Disclosed: both choices followed failures on made-up data; exposure 0.4 missed its line (94.1 % of regions right, line 95 %); the new finder missed one of three lines (edges found) | draft v2.1 §2.2, S1; G5-17 | `e6d5be01`, `58ec9a63`, `e2fa5e05` | P-214 |
| **G5-I** | **G5: rules for R1, the first real test of the calibration.** One trial state (4 pictures, never fitted), then set A. One fit. Set B only if A is refused, then one joint fit. The verdict is final and is never repeated; labels stay closed until then. R2 to R4 are rendered only if R1 is accepted **and** scored good. Limit R1 to R4: 1,732 pictures. A refusal is reported as "S1 not passed"; new poses or cameras need a new written step | draft v2.1, S1 | `0f00bdb7`, `785bff29`, `5e2ce57b`, `fb1be198` | P-214 |
| **G5-J** | **G5: how camera readings are scored.** The simulation side saves the frames of every check; verdict and re-scorer each make the readings again from them. The method is not used to score S8b until the list in `0fd8eebd` is done | draft v2.1, S7, S8b | `18e6a950`, `491d7e07`; `70740637`, `0fd8eebd` | P-214 |
| **G5-K** | **G5: tours that were begun more than once.** "A tour that was begun more than once counts only if, after the last stop, it is run to its end twice with the same frames and the same result, byte for byte; if the two differ, the run is INVALID." **Strongest objection:** two equal repeats show that the simulator repeats itself now; they cannot show that the lost first run was the same, so a rare difference could still be used. *Not taken:* the author's rule (count it if the earlier pictures are a true beginning of the last run's). It trusts a file on the laptop of the person who may want to choose | new version of the plan, before any registered G5 run | reviewer's proposal, `0fd8eebd` (`g5-d59-review2`), end of `REVIEW_REVISION_4_2026-12-24.md`; the author's: `DESIGN_REVISION_6.md` section 3 (`g5-d59-rev5`, `70740637`) | **USER** (17) |
| **G5-L** | **G5: one proof tour of the pausing version (UNSCORED).** The row below, word for word; asked after line 3 of section 0. The reviewer wishes one addition before the question is put: a tour that ends early may begin again once; if the two tours differ, one more tour is asked for separately | P-201 (3), for this run only | `RUN_CARD_PROOF_TOUR.md` (`7b003dba`); review `b89c9796`; never run, switched off | **USER** (18) |
| **G5-M** (H8) | the row below, word for word | plan section 2.3 (5), H8 | `DESIGN_REVISION_6.md` section 4 (`70740637`); wording confirmed in `0fd8eebd` | P-214; told, not answered |
| **G5-N** | **G5: the usual slide of a carry belongs to the slip reference.** The row below, word for word | plan section 2.4; narrows the user's answer (b) | `SLIP_ACROSS_CARRIES.md` section 10, `BLIND_TEST_SLIDE.md` (`g5-d59-rev7`, `06c297ba`); review `f89acc37` (`g5-d59-review2`) | **USER** (20) |
| **G5-O** (S1) | the row below, word for word | plan S1, stricter | the same section 10; review `f89acc37` point 6 | P-214; told, not asked |

**Rows G5-L, G5-N and G5-O,** word for word from the sources; not entered, the open words `<...>` stay until then:

```text
| P-NNN | **The proof tour of the pausing version may run (DEVELOPMENT; UNSCORED)** (user, <yyyy-mm-dd>: "<user's words>") `experiments/D63_pausing_tour/proof_tour.py`, version `fa1a17429490`: first the start test of two to three minutes, repeated if something has to be corrected, then once the stored tour s28163 of round 3 with a pause before every operation, as fixed in `RUN_CARD_PROOF_TOUR.md`. No result that counts, no file of G4 changed. It may run before G4's freeze and beside the user's other project: exception to P-201 (3) for this run only. No other MuJoCo job of this project runs meanwhile. | **APPROVED (USER DECISION <yyyy-mm-dd>)** |
| P-NNN | **G5: the usual slide of a carry belongs to the slip reference** <the user's words and date>. Plan section 2.4: slip = change of the cube in the gripper since the first look of the grasp, beyond the usual slide of the carries since then (frozen table). The limits keep their numbers but are measured from the moved place. New: more than 4 mm or 4 degrees in all is slip; a slide of 2 mm or more is never usual. The claim names the slide. This narrows answer (b) by that much. The table must pass the blind test before S7 | <status> |
| P-NNN | **G5, S1: a line for carries** (standing approval, P-214; the user was told <date>). The false movement of a rigid target between the gripper poses of each kind of carry is at most 0.20 mm and 0.25 degrees (mean of 10 pairs). Stricter than the plan, nothing else changes. First tried in a development run | <status> |
```

- **G5-N:** the table must pass the blind test before S7: the first ten c1 tours of G4's next regular run, read only after that run is judged. After a change of the robot, the grip or the tour program (way II) the table is void and is made again.
- **G5-O:** "told" needs the date on which the user is told; the line is tried in a development run first, because S1 has no fallback.

**Row G5-M, the stricter "completed" (H8).** The sentence for the plan:

> "A clean tour does not count as completed if, at any check inside a grasp of arm A after the first, the simulator's log shows a harmful slip (section 2.4) that this check did not flag, or if a slip check that section 2.4 asks for could not be measured. Slip in arm B's hand or across a handoff is not covered."

```text
| P-NNN | **G5 plan: two conditions added to "completed" (H8)** <the user's words and date>. In a clean tour, a harmful slip that the check at that moment did not flag (checks inside a grasp of arm A after the first), or a needed slip check that was not measured, costs the completion. H8's number (10 of 12) is unchanged; fewer tours can pass. Decided before any S7 or S8b tour. Code: SLIP_COSTS_COMPLETION in loop_verdict.py and loop_rescore.py becomes True. | <status> |
```

- Under P-214 `<the user's words and date>` becomes "(standing approval; the user was told on ⟦date⟧ and has not answered)", and the status "APPROVED (USER STANDING APPROVAL, P-214)". The row never says that the user answered.
- **What decides H8 now** (`f89acc37`, section 5; `INFERENCE`): with the table of G5-N the usual slide stops nothing any more. **The share of missing poses decides.** Chance that 10 of 12 clean tours meet this condition alone: about 93 % if 0.4 % of the poses are missing, 74 % at 1 %, 7 % at 4.1 %, which is all that is excluded today. The reviewer's earlier 45 % is withdrawn.
- **Before it is entered** that share has to be measured (S5). Until the row stands, the switch stays off.

**State of the work (`FACT`, all UNSCORED):**
- **Step 19 (`e2fa5e05`), made-up pictures only:** d3 accepted 28 of 30 good calibrations and 0 of 78 bad ones. **Review (`d3faf9d3`): READY WITH CHANGES.** Without cases R1 cannot
  have it is 0 of 48 (at most 6.1 %). All 110 disturbed rigs were refused, good or bad. No rate may be claimed for rendered pictures.
- **R1 is prepared, not run.** The review of the preparation (`785bff29`) was READY WITH CHANGES; its points were applied in `fb1be198` and not reviewed again. Run card:
  `STEP20_RUN_CARD.md`. **A refusal is the likely outcome** (review).
- **D59, the program that judges G5's tours, is at revision 9** (`06c297ba`, `g5-d59-rev7`). It uses the table of the usual slide and refuses it for another robot, grip or program (U1), leaves a gap in the way unmeasured (U2) and has the upper lines of 2 and 4 mm (U3, `PROPOSAL`). Revision 9 itself has not been reviewed, and most of its
  tests wait for a free machine. **No registered run can start.** What is missing: the list at the end of the check `0fd8eebd`, and the last sections of `f89acc37`. `test_d59_loop.py` has run once on revision 10 (`dedadccf`): 113 of 113 passed, with stand-ins (P-236).
- **D63, the tour that can pause,** is written and switched off (`7b003dba`, `g5-pausing-tour`). Third look `b89c9796`: ready for the user's yes. Never run.

**The G5 render guard finds its row now:** P-228 (`main`, `d58ff09d`) repeats P-223 in the form that the guard reads. R1 has run and was **not passed** (P-237): d3 refused a calibration that was good on all ten lines, because the uncertainty of camera 3 was above its line. R2 to R4 stay blocked.

## 3. G6 rows

Source unless named otherwise: `experiments/D49_g6_offline/PHASE_6_G6_PREREGISTRATION_DRAFT_v3_1.md` (revision r11) at `9c8a37a9` (`g6-offline-tools`, "v3.1"). The draft still calls V3-1, V3-14 and V3-17
"taken"; here they need the user (questions 4 and 6). **No practice solve can start today** (section 3.1).

| Row | Text | Amends | Source | Approval |
|---|---|---|---|---|
| **G6-A** | **G6: how the gate is met (draft v3.1, not in force).** The scramble is shown by the sticker colours of a second, visual model; the physics model is unchanged. Solver and planner work only from a camera reading. Reading and tour run in one simulation, whose clock stands still while the plan is made. Stages S and R start after G5 is signed off. Every claim says: scramble shown by colour, cube seen at the start and the end only, clock stood still | P-215 G-1; later G-31 | §3, V3-1 | **USER** (4) |
| **G6-B** | **G6: a wrong reading is a failed solve.** A camera list holds seeds and scrambles, no solution, no plan, no redraw. A wrong, missing or impossible reading, or no plan from it, is a failure and stays in N. The redraw rule stays for preparation without cameras | P-215 G-8, for camera lists | §3.2 | P-214 (5) |
| **G6-C** | **G6: interrupted solves.** (1) After a crash proven to come from outside a solve starts again once, from its beginning. (2) Proven = logged by the living runner: it ended the solve itself (below 1 GB, or 6 h of pause), or the worker got signal 9 while in the last minute the kill counter rose, under 2 GB was free and the worker was at most 1.5 times its plan. Reports call this an inference. (3) Own crash, unclear cause, second interruption, or any restart of the machine or WSL: that solve has failed. (4) The other solves go on. (5) Every attempt is reported; a pass after a restart is not a first attempt. (6) Memory: 6 GB free for 10 minutes before a solve, pause below 2 GB, end below 1 GB. (7) A crashed repeat run starts again once under (2); otherwise the result stands as "not reproduced" | P-215 G-27 | §5.4, §5.5, §6.3; V3-14, V3-17 | **USER** (6) |
| **G6-D** | **G6: gate items 4 and 5.** Item 4 only for a stage-R solve that passed on its first attempt. Item 5 only when every registered solve of the stage has a record or has failed under G6-C. A stage R stopped after 10 failures leaves item 5 open. First-attempt passes are reported beside k of N | adds to P-215 G-2 c, G-5 | §3.1, §5.2; V3-6, V3-13 | P-214 (7) |
| **G6-E** | **G6: go rule before stage R.** Seven preparation solves (6 short, 1 long), all with a record, at least 200 operations begun, failures at most 2 for 100, 3 for 150, 4 for 200, 5 for 300, 6 for 350, 7 for 399 begun operations (between: `g6_go_rule.py`). A solve that ends without a record counts as one failure unless an outside crash is proven; signal 15 and any stop of ours count too. No go: no stage R under this plan. In stage R: stop if the first 10 solves all fail | adds to P-202 (3), G-29 | §5.3; V3-4, V3-16 | P-214 (8a) |
| **G6-F** | **G6: machine time and other jobs.** (1) A G6 solve may run beside the user's other project; no second job of this project does. (2) Limits at 1.9 times slower: S 71 h, R 418 h, P 20 h; compiling at most 9 CPU-hours for S1, 9 for the preparation, and 40 for stages S and R together, which with cameras is all compiling during the runs ⟦these compile limits change if question 19 is answered with yes⟧; S1 part 2 with the long solve 60 h. Several lists share a limit; a person adds up their hours. (3) The partial solve S2 is dropped; two long plans are compiled in S1 | P-201 (3), P-218; P-215 G-11, G-13 | §6 (r11); V3-3, V3-5, V3-7 | **USER** (8b) |
| **G6-G** | **G6: pose log, in G6 only.** The pose of every piece is saved at each reading and separate code recomputes the cube state. Log missing: not solved. Contradiction: RERUN_REQUIRED | new, stricter | §4.3, V3-2 | P-214 |
| **G6-H** | **G6: seeds** 52100 to 52999 are reserved in the seed registry | carries out P-215 G-7 | §4.2, V3-10 | P-214 |
| **G6-I** | **G6: order, sets and announcements.** (1) All planned code first, then the preparation set (V3-18). (2) Machine checks are announced as such before the first set; they are shown, never counted, and their seeds and scrambles are not used again (V3-18). (3) A repair ends a set and starts a new one with new seeds; earlier sets are reported first (V3-15). (4) **Every run needs the user's own yes to exactly that list: machine checks, the first practice set, every further set, stages S and R, every re-run. P-214 does not count.** A further set also needs the words "explicit yes of the user to preparation set ⟦n⟧, not under P-214" (V3-20). (5) Camera code that changes after a "go" gets one set of its own, without the words for a further set (V3-18). (6) Every run is announced, committed and pushed before it starts, with seed, solution and plan hash; every announced solve is run, or a row of the user says why not (V3-19). (7) G6 runs from one folder and one branch | new, stricter | §5.3, §10; `V31_CODE_STATUS.md` L4 | P-214 for the rule (8a); each run: **USER** |
| **G6-M** | **G6: machine checks.** One short solve, seed 52010, in three lists: with the pose log, without it, and with a pause. They test the machine, are never counted, and may use at most 25 hours of machine time. This row starts nothing | new; the draft names no limit | §10; `G6_OPEN_CHOICES_LISTS_2026-12-24.md` F | P-214 for the 25 hours; seed and each list: **USER** |
| **G6-P** | **G6: the next solve that has a record may be repeated (V3-8, G-24 (iv) b).** Text: `docs/ROWS_AFTER_PR3_DRAFT.md` section 5 (`g4-post-pr3-plan`) | P-215, G-24 | §5.3; that section | **USER** (15) |
| **G6-Q** | **G6 after a failed PR3 (V3-11): nothing runs** until the user has decided what G4 may still claim. Only after a FAIL | – | §2 | **USER** (16) |

### 3.1 Rows whose words the G6 programs read

Copy each as **one** line, with a number that occurs only once. The programs refuse a run row that holds words such as "open", "pending", "proposal", "not yet", "unless" or "standing approval" (`V31_CODE_STATUS.md`).

**Under P-214** (they start nothing; the user has not answered on them, and the rows must not say so). Each closes one of the four missing pieces:

```text
| P-NNN | **G6 G-32: option a, mark only.** No program ends a solve for its time. A person may end one only after 19 h (short) or 37 h (long) and without looking at its results; it counts as failed and is not repeated. | **APPROVED (USER STANDING APPROVAL, P-214)** |
| P-NNN | **G6 G-9: option a, the retry budget stays 3 per solve.** To be looked at again after G4's scored tours and before the first preparation solve. | **APPROVED (USER STANDING APPROVAL, P-214)** |
```

**Only after the user's own answer** (templates, **not approved today**; the date is the day of the answer):

```text
G6-L, the nine list values (question 13; recommended values):
| P-NNN | **G6 registered lists: route camera; block B1; stage S 10 solves from seed 52200, names G6S_SEED; stage R 30 solves from seed 52210, names G6R_SEED; in the order of the seeds; caps 71 h and 418 h; marks 19 h and 37 h; memory 6 GB; disk 5 GB** | **APPROVED (USER DECISION yyyy-mm-dd)** |
The seed of the machine checks:
| P-NNN | **G6: machine-check seeds 52010 approved** | **APPROVED (USER DECISION yyyy-mm-dd)** |
The seeds of a preparation list:
| P-NNN | **G6: preparation seeds 52000, 52001, 52002 approved** | **APPROVED (USER DECISION yyyy-mm-dd)** |
Every run:
| P-NNN | **G6: run approved; registered list SHA-256-OF-THE-LIST** | **APPROVED (USER DECISION yyyy-mm-dd)** |
G5 passed (question 14):
| P-NNN | **G5 SIGNED OFF: PASS** for the simulation, with the limits of the report | **APPROVED (USER DECISION yyyy-mm-dd)** |
```

- **The nine values:** route; 10 and 30 solves; 71 and 418 hours; first seeds; names; order; marks at 19 and 37 hours; 6 GB of memory; 5 GB of disk. Names and order must stand before any result, because they decide which solve is
  repeated. The hours are computed again from the times measured in the preparation.
- **The G4 sign-off is one row with fixed words** (rule in `FREEZE_COMMIT_EDITS.md` section 2.10, `ad2f1dd7`; a template, not a sign-off):
  `| P-NNN | **G4 signed off; freeze commit FULL-40-CHARACTER-COMMIT.** G4 SIGNED OFF: PASS in simulation (c1 one-layer receives only, narrowed after PR2), with the limitations of the G4 report | **APPROVED (USER DECISION yyyy-mm-dd)** |`
  It passes the three checks of the G6 programs (tried with a made-up commit). **Nothing is added to it:** the sign-off fields of `VALIDATION_PLAN.md` go into the next row, because a word like "open" in this row makes the list builder refuse it.

**The approved process test of G6 (P-220) ran once: 5 of 6 cases passed, case (f) failed (P-229).** A worker outlived its dead runner, and the test waited for the end of its output. Both are repaired (`g6-offline-tools`, `03d68627`), shown so far with a made-up runner only.
**The repeat was refused and is open.** The repair is therefore not shown with real processes. If it is allowed later, the written reason that P-229 asks for is ready: "Case (f) failed because a worker outlived its dead runner and the test waited for its output; both are repaired, and only real processes can show that the worker now ends by itself."

**Four pieces are missing before a practice solve can start (`FACT`, `STATUS.md`):** the camera route (waits for G5), G4's final wording and thresholds (wait for the end of G4), and the rows G-32 and G-9 above. The go rule is closed.
`RESUME_ENABLED` stays off until a paused tour gives the same result as one without a pause and row G6-C is recorded.

**Two intended differences from G4** (today's G4 drafts, question A4)**:** an own crash ends the G4 scored run, but in G6 fails only that solve (G4 needs all 30 tours, G6 reports k of N). A restart of
the machine is an outside cause in G4, not in G6.

## 4. G7 rows

| Row | Text | Amends | Source | Approval |
|---|---|---|---|---|
| **G7-A** | **G7: an earlier release.** Once G4 has an outcome, G1 to G4 are released with their failures as `v0.1.0`. It says that G5 and G6 are open and that it is not a passed G7. The user creates the tag and the release | – | `docs/G7_WHAT_IS_LEFT.md` §3 (`105500ce`) | **USER** (9) |
| **G7-B** | **G7: where the 35 files go.** On the GitHub release; in an archive with a DOI only if the paper needs one. Never in the repository. Builder, installer and pages are ready; no package was built | completes P-213 (2) | `docs/release/G7_RELEASE_CHECKLIST.md` U-R1 (`4a1dd3fa`) | **USER** (9) |
| **G7-F** | **G7: the open licence entry.** In UFACTORY's xarm_ros2, the package that holds the meshes says "TODO: License declaration"; the only licence file of that repository is the BSD-3-Clause text at its root. 25 of the 35 files depend on that package: 16 unchanged meshes, 7 converted ones, the robot model and its calibration. ⟦the user's decision: ask first / publish all the same / do not publish⟧. The sources do not answer the question, and the package says so | new | `BUNDLE_NOTICE.txt` section 4; `docs/release/QUESTION_TO_UFACTORY_DRAFT.md` (`4a1dd3fa`; not posted) | **USER** (11) |
| **G7-G** | **G7: the 3 mm value.** The robot model holds one length, 3 mm at the finger pads, measured on a UFACTORY G2 STEP file for which no licence was found. ⟦the user's decision: publish the number / do not publish⟧. The STEP file itself is never published | new | `build_model.py` lines 81-84; checklist U-R5 (`4a1dd3fa`) | **USER** (12) |
| **G7-C** | **G7: the item "Classical/RL ablations"** becomes: "a classical against RL comparison where a skill qualifies under P-168 R-3; otherwise the qualification screen, its data and the neutral result are reported" | gate text in `VALIDATION_PLAN.md` | `docs/G7_PLAN_DRAFT.md`, G7-1 a | **USER** (9) |
| **G7-D** | **G7: checks from a public copy.** `verify_g1.py` and `verify_g2.py` may load MuJoCo with model building blocked, once each. After the package is built: unpack it in a fresh copy, expect 7 of 10 for PR2 and all checksums right | P-213 (V1) | `docs/STRANGER_TEST_2026-12-22.md` §2.2 | P-214 |
| **G7-E** | **Merges.** Order, conditions and repairs as in `docs/MERGE_REHEARSAL_2026-12-23.md`. After a PR3 pass: the G4 branches in the runbook's order, then `g7-techreport-update`; G7, G6 and G5 branches after the freeze. `D52_g5_scored` becomes `D60_g5_scored`; `NOTICE` names the G5 robot images (done, `325ba557`) | replaces the order in the first version of this row | rehearsal of 2026-12-23 | P-214; without a freeze **USER** (10) |

## 5. Not decided yet: no row

| Point | Needed before |
|---|---|
| **Slip across a carry.** The usual slide: question 20, row G5-N. The calibration line: row G5-O. Still open: test pairs with a carry and real pictures (S5); no line of the plan tests a harmful slip in a carry by itself, only CF4 could show it | S1 and S5 of G5 |
| Limits for the faults CF6 to CF8; the strict line on complete records (D59 `DESIGN_REVISION_2.md`) | the S8b freeze |
| G6: G-33 and W-1 to W-3, which wait for G4 | as in v3.1 §9 |
| Release tasks outside: second computer, human reviewer, GrabCAD terms, text of the package notice, citation file | the release |

## 6. Where the sources still differ

1. **V3-12:** settled (section 1c).
2. **Words of the G4 sign-off:** settled by one row (section 3.1). The G6 programs now ask for exactly this text (`g6-offline-tools` `5dc32400`).
3. **For the author of the G6 draft** (`PHASE_6_G6_PREREGISTRATION_DRAFT_v3_1.md` at `9c8a37a9`; nothing was changed there):
   - "taken" although the user is asked: V3-1 in lines 77, 122, 402; V3-14 in lines 285, 366, 415; V3-17 in lines 308, 418. Also `g6_registered_list.py` line 13 ("taken as V3-1").
   - G-32 still open: line 356 ("open; recommended: a") and line 423 (waiting list; G-9 stands there too). Proposed words: "recommended and covered by P-214; in force once its row is on `main`".
4. **Jobs beside your other project:** the G4 draft (section 4 of `ROWS_AFTER_PR3_DRAFT.md`) leaves the kind of approval blank; round 3 itself ran that way under P-214. For G6 the same point is yours, so A2 is treated as yours too.
