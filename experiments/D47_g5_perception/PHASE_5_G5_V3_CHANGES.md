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
| V3-5 | no rule: which checker says "calibrated", and what a refusal means | checker d5 with its fixed limits; a refusal = S1 not passed; one registered run; no second run without the user | the old checker d3 refused a good calibration in R1 | **easier** than with d3, which accepted none of the 320 made-up setups. **Harder** than v2.1's text, which allowed repeats | **yes.** d5 is the third development after R1 and would accept R1 | Q1 |
| V3-6 | §3.3: "60 rigs, each calibrated by S1"; nothing about refusals | refused = "not identified", no second try, no exchange | v2.1 left it open; fixed before the run it cannot be used to pick good cases | **harder** | after R5 and before R6; R6 had no refusal | Q2 |
| V3-7 | nothing | at least 54 of 60 setups accepted | otherwise 37 accepted and 23 refused could pass | **harder:** 0.97 if d5 refuses 5 % of good setups, 0.61 at 10 % | after R5 and before R6, as V3-6 | Q2 |
| V3-8 | nothing | one accepted setup that is wrong by the labels: G5 not passed | gate item 1 has no fallback | **harder** | after R5 and before R6, as V3-6 | Q2 |
| V3-9 | §3.3: cameras "moved 2-5°" and "2-5 %" | the same; **if Q3 is answered yes:** 3-5° and 3-5 %, after a trial at 2-3 | R6 tried at most 1.5; without a trial the first attempt is the only one | **both:** the trial can show a fault before the one run (easier); the small movements drop out (harder) | after R6, which was good | Q3 |
| V3-10 | §2.4: slip is measured from where the cube was gripped; "Constant belief and calibration errors largely cancel" | slip is what lies **beyond the usual slide** of 0.7 to 1.8 mm that every carry makes (table for each kind of carry); new upper line 4 mm / 4° | the slide stood in no G5 paper before D59. With the old rule 10 of 25 good tours would have been stopped even with perfect cameras (`SLIP_ACROSS_CARRIES.md`) | **easier, very much:** chance of H8 from about 7 % (old rule) to a level where slip costs no clean tour (made-up tours). The cube may sit 3.3 to 4 mm from where it was gripped, until now 1.5 | **yes,** made after 26 pilot tours of G4 had been read; no camera result | Q5 |
| V3-25 | §2.2, §2.4, §2.3 (5): no line for a turning hand; slip pairs without a carry; "completed" says nothing about slip | an S1 line for carries (0.20 mm, 0.25°); a third of the slip pairs across a carry with 38 of 40 and 0 of 40; an unseen harmful slip or a slip check without a measurement costs the completion | the old pairs would never have tested the part of the grasp where the cube moves most: 41 of 141 comparisons lie across a carry | **harder** | after made-up tests of step 18 and the records of G4; no camera result | Q6 |
| V3-11 | §3.4: "The start offset stays within ±1 mm and ±1°" | the same start, said exactly: the cube's place on the stand ±1 mm per axis, **each layer** ±1° off square (`start_draw` in G2's `trials.py`). The tilt of the cube **in the hand** is another quantity; it is reported before each turn | v2.1's words were short, and our own S8a page read them as a limit for the tilt in the hand. That was wrong; no such limit was found in G2's or G4's rules. 16 of 60 turns in PR4 began with more than 1° of it (largest 1.46), and none broke a rule | **same** | the look at PR4 made us read the source; no rule changes | nothing to decide |
| V3-26 | §3.2: main cells with the cube ±1.5 mm off | the same, with an open point: after a carry the cube lies up to 1.8 mm off, after two up to 3.3 | D59; nobody had compared the cells with the tours | **harder** if the cells are widened | after records of G4 | open (§9.2, O-10) |
| V3-12 | §6.3: "S8a with its calibrations 16 h" | no number before S2; then worked out by a rule fixed now | 60 setups need 8.5 h instead of 1.3-1.6; sum 14.7-17.5, on a slow day up to 22.4 | **easier:** a run that reaches the cap is not finished and cannot pass | **yes,** after the times of R5 and R6 | open, asked after S2 |
| V3-13 | §3.2: "Arm-B postures from recorded c1 tours", S3 with "s28158" | a recorded tour of today's robot | s28158 is a tour of round 2 with the old robot | same (unknown, nothing measured) | no | Q4 |
| V3-14 | §4.2, §3.3: left out | points found while building D59 (O-7 a to f): sign of the white-balance error, a wrong name is not "recognised", KNOWN while a layer is 10° off is wrong, lines for CF6 to CF8, start of the plan after a second view, an OK never clears a flag | gaps in the text | **harder:** d, e, f and "OK never clears". **Unknown:** a and c | no | open (§9.2) |

**In one sentence:** the changes to S1 (V3-1 to V3-5), the usual slide (V3-10) and the cap make a pass easier and came after results; the rules for the 60 setups and the harder slip test make it harder, and nothing of the kind has been tried on pictures yet, except three moved setups.

## 2. Changes of words, state and hours

| # | Old | New | Reason | Pass easier or harder; after a result? |
|---|---|---|---|---|
| V3-15 | "the G4 controller" | "the G4 robot program with aiming, in a version that can pause", and the sentence that no camera measured the angle | P-289, P-282, D63. The claim becomes narrower and more exact | same; not after a G5 result |
| V3-16 | slip measured against the gripper, `slip.py` with the commanded pose | the pose of the hand always from the joint angles | with aiming the planned hand is up to 1° wrong; this would look like slip | **easier** than the wrong use, same as the right one; no real tour was seen |
| V3-17 | "calibrated from images"; gate item 1 without a sentence | "from pictures of the cube in arm A's hand with arms … exact"; "knows where the cube is" | P-247; `STEP22_D5_RESULTS.md` section 4 | same; after R1 (words of the dropped line) |
| V3-18 | §0: "Never tested: … image-based calibration" | R1 not passed, R5, R6, and the cube 0.23 to 0.26 % too small | P-237, P-249, P-273, `STEP25_SIZE_RESULT.md` | same; reports results |
| V3-19 | S7 and S8b 115-151 h, replacements 53-70 | 107-143 h by round 4's times, 134-169 by round 3's; replacements 51-85; about 290 at the slowest | D63 `DESIGN.md` section 8 and `s8b_hours_round4_2026-12-31.json` | same (no cap on them; the user is asked again); after tours of G4 |
| V3-20 | "after PR3", "PR3 is running" | G4's state on 2026-12-31; each run needs the user's yes | P-287 to P-306 | same |
| V3-21 | seeds 55970-55999 free; 34722-34739 "never rendered" | 55970-55979 for S1; list of the development seeds used so far | R1, R5, R6 and rehearsals | same |
| V3-22 | 17 work items, most "not started" | 20, with what exists as a draft and on which branch | W-18 (trial), W-19 (60 setups), W-20 (blind test of the slide) are new | same |
| V3-23 | "counted as approved under P-214 once recorded" | not one of the rows G5-1 to G5-18 stands in `main`'s log | searched on 2026-12-31 at `40235ea2` | same |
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

Others may have read the records; this list does not claim to be complete. The records themselves are public on `main` since 2026-12-29.
**What follows for the blind test is not decided here** (O-6, question 5).
