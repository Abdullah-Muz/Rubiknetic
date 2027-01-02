# G5 plan: what changed from draft v2.1 to draft v3 (2026-12-31)

**v3 is a DRAFT and NOT IN FORCE. A line in this table is no approval.** Left: `PHASE_5_G5_PREREGISTRATION_DRAFT_v2_1.md` (unchanged). Right: `PHASE_5_G5_PREREGISTRATION_DRAFT_v3.md`.

- **Pass easier or harder?** Compared with v2.1 as written. "Same" = the chance of a pass does not change, or only the description does.
- **After a result?** "Yes" = the change was thought of after a result was seen that it touches. **No stage of G5 has run,** so no registered result was seen; the results meant here are our own development tests (R1, R5, R6) and the tours of G4.
- **Decided?** Only V3-2 is decided by the user, for the 1 mm line. All others are `PROPOSAL`. Qn = question n in `PHASE_5_G5_V3_QUESTIONS.md`.

## 1. Changes that touch a pass

| # | Old words (v2.1) | New words (v3) | Reason | Pass easier or harder? | After a result? | Decided? |
|---|---|---|---|---|---|---|
| V3-1 | §2.2: "at 20 poses in the shared view" | 80 poses and the first 8 once more, 352 pictures; the list is checked beforehand, every camera must be expected to find 0.18 of the edges | 20 poses were too few for the checker; the poses shown again find late movements that nothing else finds (17 of 97 bad made-up setups, `STEP22_D5_RESULTS.md`) | **easier:** four times the pictures, and unsuited lists are left out. The poses shown again make it harder | **yes, after R1** | Q1 |
| V3-2 | §2.2: "translation ≤ 1 mm" | reported, decides nothing | the robot uses the place of the cube, not the place of the camera; a camera can be 1.8 mm off with the cube right to about 0.1 mm (made-up setups) | **easier.** 13 of 69 accepted made-up setups break this line (`results_step22_count.json`) | **yes.** The wish came after R1 had failed on this line | **user, P-247** |
| V3-3 | §2.2: "rotation across the optical axis ≤ 0.25°, roll ≤ 0.5°, … principal point ≤ 2 px, focal length ≤ 0.5 %" | reported, decides nothing | the same reason. **P-247 names only the 1 mm line;** R5 and R6 already treated all five alike | **easier,** little: 1 of 69 broke one of these four without the 1 mm line | **yes, after R1.** In R5 and R6 all five were met | Q1 |
| V3-4 | §2.2: "may displace any point of the cube by at most 0.35 mm" | the same limit, at 29 places within 120 mm of the middle; no answer outside | says where it is measured | same | yes (R1), but the limit is unchanged | Q1 |
| V3-5 | no rule which checker says "calibrated"; "If S1 fails, gate item 1 is not met and G5 cannot pass" | checker d5 with its fixed limits; a refusal = S1 not passed; one registered run. **What follows a failure is asked:** the old rule holds until then; proposed: the user decides about one more try | the old checker d3 refused a good calibration in R1 | **easier,** twice: d5 instead of d3, which accepted none of the 320 made-up setups; and a way back after a failed S1 that v2.1 did not have (*corrected on 2026-12-31 after the second reading: this line had said "harder"*) | **yes.** d5 is the third development after R1 and would accept R1 | Q1 |
| V3-6 | §3.3: "60 rigs, each calibrated by S1"; nothing about refusals | refused = "not identified", no second try, no exchange. The same for the up to 12 moved setups of S8b: refused before a clean tour = not completed (§3.4) | v2.1 left it open; fixed before the run it cannot be used to pick good cases | **harder** | after R5 and before R6; R6 had no refusal | Q2 |
| V3-7 | nothing | at least 54 of 60 setups accepted | otherwise 37 accepted and 23 refused could pass | **harder:** 0.97 if d5 refuses 5 % of good setups, 0.61 at 10 % | after R5 and before R6, as V3-6 | Q2 |
| V3-8 | nothing | one accepted setup that is wrong by the labels: G5 not passed | gate item 1 has no fallback | **harder** | after R5 and before R6, as V3-6 | Q2 |
| V3-9 | §3.3: cameras "moved 2-5°" and "2-5 %" | the same; **if Q3 is answered yes:** 3-5° and 3-5 %, after a trial at 2-3. One of its three setups refused or wrong: stop, cause, the user is asked again | R6 tried at most 1.5; without a trial the first attempt is the only one | **both:** the trial can show a fault before the one run (easier); the small movements drop out (harder) | after R6, which was good | Q3 |
| V3-10 | §2.4: slip is measured from where the cube was gripped; "Constant belief and calibration errors largely cancel" | slip is what lies **beyond the usual slide** of 0.7 to 1.8 mm that every carry makes (table for each kind of carry); new upper line 4 mm / 4°. Counted from the moved place everywhere: check, slip pairs, audit of CF4, simulator's log. The table comes from the simulator's true poses, not from cameras, and has passed no blind test yet | the slide stood in no G5 paper before D59. With the old rule 10 of 25 good tours would have been stopped even with perfect cameras (`SLIP_ACROSS_CARRIES.md`) | **easier, very much:** chance of H8 from about 7 % (old rule) to a level where slip costs no clean tour (made-up tours). The cube may sit 3.3 to 4 mm from where it was gripped, until now 1.5. **The claim gets narrower:** only slip beyond the usual slide. An allowed slip after two carries can pass 4 mm and counts as slip (harder) | **yes,** made after 26 pilot tours of G4 had been read; no camera result | Q5 |
| V3-25 | §2.2, §2.4, §2.3 (5): no line for a turning hand; slip pairs without a carry; "completed" says nothing about slip | a measurement for carries (0.20 mm, 0.25°) beside S1, for the unmoved cameras and S8b only; if it is missed, H10 is missed, not S1; a third of the slip pairs across a carry with 38 of 40 and 0 of 40; an unseen harmful slip or a slip check without a measurement costs the completion | the old pairs would never have tested the part of the grasp where the cube moves most: 41 of 141 comparisons lie across a carry | **harder.** Without a usable table (Q5 no, or the blind test missed) the pairs across a carry and the measurement fall away: easier, and the claim says that slip while the cube is turned over was not tested. Without this way out G5 would then have ended for certain | after made-up tests of step 18 and the records of G4; no camera result | Q6 |
| V3-11 | §3.4: "The start offset stays within ±1 mm and ±1°" | the same start, said exactly: the cube's place on the stand ±1 mm per axis, **each layer** ±1° off square (`start_draw` in G2's `trials.py`). The tilt of the cube **in the hand** is another quantity; it is reported before each turn | v2.1's words were short, and our own S8a page read them as a limit for the tilt in the hand. That was wrong; no such limit was found in G2's or G4's rules. 16 of 60 turns in PR4 began with more than 1° of it (largest 1.46), and none broke a rule | **same** | the look at PR4 made us read the source; no rule changes | nothing to decide |
| V3-26 | §3.2: main cells with the cube ±1.5 mm off | the same, with an open point: after a carry the cube lies up to 1.8 mm off, after two up to 3.3 | D59; nobody had compared the cells with the tours | **harder** if the cells are widened | after records of G4 | open; the user is told with the questions and asked before S2's list (§9.2, O-10) |
| V3-12 | §6.3: "S8a with its calibrations 16 h" | no number before S2; then worked out by a rule fixed now | 60 setups need 8.5 h instead of 1.3-1.6; sum 14.7-17.5, on a slow day up to 22.4 | **easier:** a run that reaches the cap is not finished and cannot pass | **yes,** after the times of R5 and R6 | open, asked after S2 |
| V3-13 | §3.2: "Arm-B postures from recorded c1 tours", S3 with "s28158" | a recorded tour of today's robot | s28158 is a tour of round 2 with the old robot | same (unknown, nothing measured) | no | Q4 |
| V3-14 | §4.2, §3.3: left out | points found while building D59 (O-7 a to f): sign of the white-balance error, a wrong name is not "recognised", KNOWN while a layer is 10° off is wrong, lines for CF6 to CF8, start of the plan after a second view, an OK never clears a flag | gaps in the text | **harder:** d, e, f and "OK never clears". **Easier:** a (without it a tour that needs a second view could not be planned). **Unknown:** c | no | open (§9.2) |
| V3-27 | Status line: in force only with "G4 sign-off, recorded decisions and a freeze commit" | two dates: in force before S2 (answers, second reader, the user's yes, a row in the log); frozen before S8a (G4's sign-off, every open rule decided, freeze commit). Rules changed after results of S2, S4, S5 or S7 are named as such | S1 to S7 need not wait for G4; v2.1 let them run too (§3.1), but under a plan that was not in force | **easier:** some rules (O-1, O-7, O-8) are settled after S2 may have been seen | no | open, with the yes to v3 |
| V3-28 | §10, W-15: "two development tours, old and new code", "identical `d.ctrl` with the hook off" | one stored G4 tour again with pauses; trace, signals and record bit for bit; the commands are not stored and are not compared | the stored tour is the old code's tour; pauses are really used in the proof | **both:** pauses are tried (harder), commands are not compared directly (easier) | no | open, with the question for the proof tour |

**In one sentence:** the changes to S1 (V3-1 to V3-5, the way back after a failed S1 included), the usual slide (V3-10) and the cap (V3-12) make a pass easier and came after results; the rules for the 60 setups and the harder slip test make it harder, and nothing of the kind has been tried on pictures yet, except three moved setups.

## 2. Changes of words, state and hours

| # | Old | New | Reason | Pass easier or harder; after a result? |
|---|---|---|---|---|
| V3-15 | "the G4 controller" | "the G4 robot program with aiming, in a version that can pause", and the sentence that no camera measured the angle | P-289, P-282, D63. The claim becomes narrower and more exact | same; not after a G5 result |
| V3-16 | slip measured against the gripper, `slip.py` with the commanded pose | the pose of the hand always from the joint angles | with aiming the planned hand is up to 1° wrong; this would look like slip | **easier** than the wrong use, same as the right one; no real tour was seen |
| V3-17 | "calibrated from images"; gate item 1 without a sentence | "from pictures of the cube in arm A's hand with arms … exact"; "knows where the cube is" | P-247; `STEP22_D5_RESULTS.md` section 4 | same; after R1 (words of the dropped line) |
| V3-18 | §0: "Never tested: … image-based calibration" | R1 not passed, R5, R6, and the cube 0.23 to 0.26 % too small | P-237, P-249, P-273, `STEP25_SIZE_RESULT.md` | same; reports results |
| V3-19 | S7 and S8b 115-151 h, replacements 53-70 | 107-143 h by round 4's times, 134-169 by round 3's; replacements 51-85; about 290 at the slowest | D63 `DESIGN.md` section 8 and `s8b_hours_round4_2026-12-31.json` | same (no cap on them; the user is asked again); after tours of G4 |
| V3-20 | "after PR3", "PR3 is running" | G4's state on 2026-12-31; each run needs the user's yes | P-287 to P-306 | same |
| V3-21 | seeds 55970-55999 free; 34722-34739 "never rendered" | 55970 for S1, no spare; list of the development seeds used so far | R1, R5, R6 and rehearsals | same |
| V3-22 | 17 work items, most "not started" | 21, with what exists as a draft and on which branch | W-18 (trial), W-19 (60 setups), W-20 (blind test of the slide), W-21 (trial of the measurement for carries) are new | same |
| V3-23 | "counted as approved under P-214 once recorded" | not one of the rows G5-1 to G5-18 stands in `main`'s log | searched on 2026-12-31 at `40235ea2` | same |
| V3-29 | §5.3: "more than 1 % void: cannot pass" | the same, and what it means: one void state in S6 or one void tour in S8b is enough | D59, point 4 | same |
| V3-30 | §6.3: S7 and S8b "are accepted in principle by the user" | "answers of the coordinator, not of the user" | no row of the user was found | same |
| V3-24 | §2.2: "plus the arm's plus the arm's joint angles"; two old change logs at the top | corrected; the logs stay in v2.1 | typing error; length | same |

## 3. Not changed

Hypotheses H1 to H11 with all their numbers, the limit for the place (0.7 mm), the numbers for slip (1.5 mm and 3°; but see V3-10 for what they are measured from), the four unseen groups except the possible move of V3-9, the sizes of all lists, seeds of S2 to S8b, stop rules of S2, S8a and S8b, the settings table (§8), the rules on what the running system may read (§7).
**Not looked at again:** whether these numbers still make sense. v3 takes them over as they stand.

## 4. The blind test of the table of usual slides: what was opened (`FACT`, as far as the author of this page knows, 2026-12-31)

D59's page `BLIND_TEST_SLIDE.md` (branch `g5-d59-rev7`, written 2026-12-24) counts the first ten tours of G4's next regular run after it. That run is round 4, PR4, 2026-12-28 to 12-29. Its rule: if the robot program has changed, "new table" or "same table with the version added" is chosen and written down with its reason **before any record of the new run is opened.** The program had changed (aiming, patient drop check).

**No such written choice is known.** Searched on 2026-12-31: the decision log on `main` (no row names the slide, the table or the blind test), and the commits of all branches since 2026-12-24 16:30 that add the name `blind_slide_test` or `BLIND_TEST_SLIDE` (only the pages of plan v3).

| When (local) | Who | What was opened of PR4 | Slides of the cube in a carry seen? |
|---|---|---|---|
| 2026-12-29, 04:09 and before | G4's own programs and the main session | all ten records: both judges and the report of D36 (`a731b61d`, P-287) | unknown. The report `D36_pilot_report/results/pr4_pilot_final.md` contains words like slide or carry slip (found by a search for words that names files only; not opened for this page) |
| 2026-12-30, 08:43 and after | the author of D69 (G6) | records of round 4; it has a program and a result file on carries (`carry_stop.py`, `results/carries.txt`, names only, not opened) | unknown |
| 2026-12-30, about 06:57 | the author of this page | the directions of the cube in both hands at the end of each phase, all ten records, for the tilt (`S8A_PREPARATION.md` A2, `09a52729`); the first 500 characters of the field `stages` of s28173 were printed too | no slide was worked out or looked for. The same field holds the places from which it could be worked out |
| 2026-12-31, 10:57 to 11:12 | the author of this page | start values (`t0`) of all ten; for the choice of a proof tour: number and kinds of operations, angles of aiming, time, retries, end | no |

**Added after the second reading:**

| When (local) | Who | What | Slides seen? |
|---|---|---|---|
| 2026-12-30 | the second reader of this plan, by his own word (`REVIEW_V3_2026-12-31.md`, M5) | all ten records: angles of aiming, direction of the cube in arm A's hand; printed too: the cube's place in both hands at the end of the first phase of s28173 (before any carry) and one handoff log | none worked out or looked for, he says |
| 2026-12-30 | D69 | the first lines of `carry_stop.py` say that it "reads every carry" of rounds D10, PR2, PR3 and PR4 and how each ended | how they ended is known; slides unknown |
| 2026-12-29 | everybody, P-287 | all 47 carries of PR4 went well. A lost cube is one of the two ways to fail the blind test, so this half is known | |

`INFERENCE`: PR4 can no longer be called blind. G4's scored run has not flown, so a clean way is open: `BLIND_TEST_SLIDE_CHOICE_DRAFT.md`.

Others may have read the records; this list does not claim to be complete. The records themselves are public on `main` since 2026-12-29.
**What follows for the blind test is not decided here** (O-6).

## 5. Answers to the second reading (`REVIEW_V3_2026-12-31.md`, `6c3eeb7f`)

Each point was looked up at its source before anything was changed.

| Point | Right? | What was done |
|---|---|---|
| H1 | yes (v2.1 lines 192 and 271) | the old rule holds until the user has answered; the way back is a proposal in Q1, named as easier; V3-5 corrected |
| H2 | yes; **one part not followed** | the line is now a measurement of its own beside S1: missing it means missing H10, not S1. A trial comes first (W-21). **The 8 more hours for the 60 setups fall away:** no slip is judged there. S8a's slip pairs lie on main states, H11 on the pose group, both with unmoved cameras (§3.3). About 1.6 h are added for the 12 setups of S8b |
| H3 | yes | Q5 names the source of the table, the missing blind test and the narrower claim; the choice has its own page |
| H4 | yes | rules for the 12 setups in §3.4, as strict as for the 60, told in Q2; hours added |
| M1 | yes (3.29 + 1 mm is above 4) | slip pairs across one carry at most; two carries are reported without a line |
| M2 | yes | "from the moved place" holds for CF4, log and "completed" too; the reason "verified band" is limited in the table |
| M3 | yes | table named among the allowed inputs; source and "one mistake for all" in §2.4 |
| M4 | yes | two dates (V3-27); O-7e before S4 |
| M5 | yes | rows added above; the choice page |
| M6 | yes | the user is told with the questions, and asked before S2's list is made |
| M7 | yes | one sentence in Q3 and §3.3; a page with a table of outcomes before the trial (W-18) |
| M8 | yes (the rule of R6 takes up to three lists from one seed) | spares removed |
| Table in section 3 | yes | V3-27 to V3-30; V3-14 corrected; the reason "0.25° at 0.6 m is 2.6 mm" is back in §2.2. W-15 was wrong in v3 beyond what the reader says: the proof tour does not compare `d.ctrl` at all (`RUN_CARD_PROOF_TOUR.md`) |
| "88 positions", "1 to 2 mm" | yes | corrected in Q1 and Q5 |

**The reader's second look** (sections 8 to 13, `21727063`):

| Point | Right? | What was done |
|---|---|---|
| 8 hours | he agrees that they are not needed | nothing |
| N1 | yes: without the table every comparison across a carry is UNKNOWN, so 38 of 40 could never be reached | point 5 of the harder slip test, in his words |
| N2 | yes | point 4 names the missed measurement and what it means in S8b |
| Q5, Q6 | yes | his wording |
| Blind test: three holes, seven points | yes | `BLIND_TEST_SLIDE_CHOICE_DRAFT.md`; two more holes found while checking the fields of a scored record are closed there too |
