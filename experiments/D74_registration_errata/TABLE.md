# D74: the frozen G4 registration, sentence by sentence

Text: `experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md` at `caa08d32` and `WORDS_FOR_THE_USER_R4.md`. Made by `make_table.py`. RAN: worked out again or tried; READ: compared by reading. What is wrong, and how much it weighs: `ERRATA.md`.

## 1. Rules in the text, and what the programs do

| Place | Text | Program | Result | How |
|---|---|---|---|---|
| 5.1 | harness, audits, magnets, solved start, start checks (1 mm, 3 mm), void start fails | criteria.py, verify_g4.py | fits | READ |
| 5.1 | the start contacts pass: that includes cubies pressed into each other by at most 0.5 mm, which the sentence does not say | both judges | fits (incomplete) | READ |
| 5.1 | D42 fields, C2c windows, aim and A7d_fingers must be named with their values, angles worked out again | criteria.py, aim_check.py, verify_g4.py | fits | READ |
| 5.2 | table of limits for every turn; no jam_stop, no R2 | both judges | fits | READ; four limits RAN |
| 5.3 | support, contacts, 0.5 mm, retries 1 and 3, no drop, pose 1 mm / 2 degrees; the same before the fault in TF2 to TF5 | both judges | fits | READ |
| 5.4 | all operations, no stop, no missed detection, final state worked out from the moves, 4 degrees | both judges | fits | READ |
| 5.5 | S1 to S6, latency 0.2 s after the last contact, the exception of P-295, a release never seen fails | both judges, analyze_faults.py | fits | READ |
| 5.6 | INVALID causes | integrity.py, criteria.aggregate, verdict.py | fits | READ |
| 5.6 | One exception: a NOT PASSED by rule 6 is final by itself and waits for no input | verdict.py has a second one: first judge PASS, second judge NOT PASSED, INVALID or different | **does not fit** | RAN |
| 5.6 | If it (the second judge) gives no result, there is no verdict yet | verdict.py: only before a PASS; a NOT PASSED of the first judge is final without it | **does not fit** | RAN |
| 5.6 | If the second judge ... differs on one single tour, the run is NOT PASSED | verdict.py: not while a tour lacks its record (INCOMPLETE), not over INVALID | **does not fit** | RAN |
| 5.6 | two runs after the stop with the same inputs and different statuses are reported and make the result INVALID pending review | no program compares the files in verdict_runs/ | **does not fit** | RAN |
| 5.6 | a run that stops with tours missing is NOT PASSED; PROVISIONAL; RERUN_REQUIRED | verdict.py | fits | READ |
| 7.3 | Not shown: ... Ctrl-C, a closed terminal and a kill by a person, which are never "outside" | verdict.py takes the written word "outside" for them; two such ends still give PASS | **does not fit** | RAN |
| 7.3 | Can be either: ... Ctrl-C | contradicts the sentence above; the program follows this one | **does not fit** | READ |
| 7.3 | exit 132 to 136, 139, 159 and errors of our own code are inside, whatever is written; one ends the run | verdict.py rule6(), log_end(), own_error() | fits | READ |
| 7.3 | load error 3 times, six starts, 2.0 GB, 5.0 GB, 60 s, 6 h, one tour at a time, hash chain, thread pins, python -O | run.py, run_scored.sh, scored_list.py | fits | READ |
| 7.3 | a tour lost in flight needs an identical repeat before a PASS; torn last lines are mended | verdict.py, run.py, selfcheck.py | fits | READ |
| 7.3 | the launcher refuses a start without the recorder, and a resume that rule 6 forbids | run_scored.sh | fits | READ |
| 7.4, 7.6 | integrity twice; every re-run attempt is read; another result is INVALID; exit codes 0, 1, 4 | verdict.py, selfcheck.py | fits | READ |
| 6 | above 120 h the line reads REPORT-AND-CONTINUE and the runner does not stop | run.py | fits | READ |
| 3.3, 3.4 | list rules R1 to R11; at most one skipped draw of 30 | scored_list.py | fits | READ |
| 4 | blocks, faults, first eligible operation after the first turn, expected decisions | scored_list.py, criteria.py, analyze_faults.py | fits | READ |
| Appendix A | table, order and the rule for stopped clean tours | criteria.py, verify_g4.py | fits | READ |
| 8 | values in force | seq_tour.py, criteria.py, verify_g4.py | fits | READ |

## 2. Numbers worked out again (RAN, `check_numbers.py`)

89 checks: 76 fit, 11 do not, 2 things the text does not say.

| Place | Sentence | Worked out | Source | Result |
|---|---|---|---|---|
| 12 item 7 | The thinnest judged margin of all is the twist of the core in a turn: 1.776° of 2.0° in PR4 | nontarget_drift_deg 97.4 % of its limit (s28173 t14, 0.974); core_rot_deg 88.8 % of its limit (s28181 t18, 1.776); pen_cubie_mm 31.5 % of its limit (s28182 t10, 0.158); core_slip_mm 25.1 % of its limit (s28181 t18, 0.251); turn_error_deg 21.7 % of its limit (s28175 t18, 0.433); rollback_rot_deg 11.3 % of its limit (s28180 t18, 0.113) | PR4, ten records | **does not fit** |
| 12 item 7 | 1.776° of 2.0° in PR4 (s28181, turn t18, L2) |  | PR4, ten records | fits |
| 12 item 7 | next 1.708° (s28173, t14); PR3 had 1.751°, D10 1.817° |  | records | fits |
| 12 item 7 | Handoff: 0.343 mm of 1 mm (PR2) and 0.731° of 2° (PR4) at most |  | D36 reports of the four rounds | fits |
| 0 item 19 | the largest twist with one-layer grips was 1.817 degrees in D10, 1.751 in PR3 and 1.776 in PR4 |  | records | fits |
| 0 item 19 | a turn can twist the core by more than 2.0 degrees, and the drop check can stop a good tour by mistake | incomplete: the drift, 0.974 of 1.0 in s28173 t14, is not named | PR4, ten records | **does not fit** |
| 12 | (nothing is said of it) | place of the cube at the start, judged by 5.1: 2.19 of 3.0 mm in PR4 (s28175), 2.57 mm in the worst of 148 recorded starts with the registered range | PR4, ten records, D73 start_correction.json | **missing in the text** |
| 5.3 | max 0.239 mm / 0.73° (limits |  | D36 report PR4 | fits |
| 5.3 | PASS 166 / FAIL 0 / NOT_CHECKABLE 0 |  | D36 report PR4 | fits |
| 5.3 | max 0.330 mm / 0.534°; |  | D36 report D10 | fits |
| 5.3 | 60 judged handoffs PASS, 0 FAIL |  | D36 report D10 | fits |
| 5.3 | 47 carries; per-carry displacement (D31 metric) 1.004-1.847 mm, end max 1.846 mm; holding-segment maximum 3.119 mm; post-carry static drift max 0.047 mm |  | carry values of verdict.py in the D36 report | fits |
| 12 item 10 | up to 1.847 mm per carry, PR4, and 3.328 mm over one holding stretch, PR3 | PR2 3.365, PR3 3.328, PR4 3.119 mm. PR2's own section on carries had broken off (10 errors, 0 carries); the verdict section of the same file holds its values | carry values of verdict.py in the D36 reports | **does not fit** |
| 5.4 | all other recorded segments 0.98-1.43 mm | true of the records D32 read on 2026-12-10; since then PR2 3.365, PR3 3.328, PR4 3.119 mm | the same | **does not fit** |
| 8 | A2/I1 retries 0 (in 0 tours); R2 fires 0 and jam_stop 0 over 60 turns; SAFE_STOP 0 |  | PR4, ten records | fits |
| 8 | 83 releases of arm A, 20 of them over the edge E_z; 2 looked at twice (s28176 handoff 13 and s28179 handoff 9, both E_z, both ok after 0.30 s) |  | PR4, ten records | fits |
| 5.5 | It was seen in all 83 releases of round 4 and in every release of D45 |  | PR4, ten records (D45 not worked out again) | fits |
| 12 item 28 | in 59 of 82 releases of PR3 arm A still touched the cube |  | PR3, force of arm A's fingertips (trace) at the moment of the decision | fits |
| 12 item 19 | in 7 of 208 one-layer releases only its second or third look was good enough |  | one-layer tours of PR2 and PR3, ten aiming tours | fits |
| 12 item 19 | The check of P-198 had stopped none |  | the same | fits |
| 12 item 7 | (nothing is said of it) | smallest load at which the drop check said ok: PR2 0.117, PR3 0.144, PR4 0.127 N; limit 0.11 N (8 names 0.216 N, from before the rounds) | records | **missing in the text** |
| 12 item 14 | in none of the 30 tours of rounds 2 to 4 did the runner have to wait |  | records | fits |
| 12 item 16 | it armed in no clean record (D10: 33 A7d releases, D46: 7) |  | D10 records (D46 not opened) | fits |
| 0 item 2 | 2 of 6 tours passed (s28145, s28146) |  | D36 report D10 | fits |
| 0 item 2 | three A7d "drop suspected" at A→B handoffs (s28147 k13, s28148 k7, s28150 k5) |  | D10 records | fits |
| 0 item 18 | s28151 and s28157 by a core rotation of 2.195 and 2.263 degrees in a turn (limit 2.0; s28151 also by a drift of 1.391, limit 1.0), s28153 by two refused grasps at a handoff, and one of its turns was above the limit, too (2.155) |  | PR2 records | fits |
| 0 item 18 | With the one-layer grip 5 of 5 tours passed, with the two-layer grip 2 of 5 |  | D36 report PR2 | fits |
| 0 item 18 | Fisher one-sided p = 0.083 |  | worked out | fits |
| 0 item 2 | both judges agree on all ten |  | D36 report PR4 | fits |
| 12 item 29 | No tour of the four rounds had more than 33 operations or 20 handoffs |  | records | fits |
| 12 item 26 | The finger pads sink into the cube by up to 2.0 mm (PR4: 2.009) |  | records of four rounds | fits |
| 12 item 25 | done for the 140 turns of D10, PR2 and PR3 |  | records | fits |
| 12 item 34 | No tour of PR4 began like that; one in D10 (s28149) and one in PR3 (s28168) did, with a twist of 0.02 and 0.39 degrees | judged twist {'s28149': 0.14, 's28168': 0.43}; 0.02 and 0.39 are only the part across the hand's approach axis (D73: turns.json, w) | records | **does not fit** |
| 12 item 22 | In PR4 2 of 47 carries, in 2 of 10 tours (draws 528179 and 528180), go to 120.0 degrees at arm A's joint 2 |  | records and plans of PR4 | fits |
| 12 item 22 | in all four rounds 19 of 179 carries in 12 of 36 tours | that counts the plans; flown were 18 of 170 carries, in 11 tours (five tours broke off) | records and plans of four rounds | **does not fit** |
| 12 item 22 | Joint 4 stays inside it in every plan of the four rounds |  | arm A, carries and receives in the 36 plans | fits |
| 12 item 15 | The robot of the scored run has been flown in PR4 only: 10 tours | also in proof run A (EQUAL): tour 887114, which fails by its twist of 2.12 degrees | pilot_r4/proof_a/RESULT.json | **does not fit** |
| 12 item 23 | In PR4 this concerns 34 of 60 turns (22, 7 and 5), in PR3 29 of 60 |  | plans of PR3 and PR4 | fits |
| 12 item 23 | the commanded peak is 283, 424 or 565 degrees per second |  | half a cosine over one second | fits |
| 12 item 19 | In PR4 arm A aimed at all 27 half turns; the largest twist of the core in any turn was 1.776 degrees of 2.0, and the mean square over the 27 half turns 0.73 deg² |  | pr4_pilot_final_turns.json | fits |
| 12 item 19 | 38 % less mean square of the twist against copies without the angle, which is a twist about 21 % smaller |  | 5d75ae6a | fits |
| 12 item 19 | in three of the ten tours and in 9 of the 27 half turns it was more; without the three turns that twisted most without the angle the 38 % are 22 % |  | 5d75ae6a | fits |
| 12 item 19 | no half turn was brought from above the limit to below it |  | 5d75ae6a | fits |
| 12 item 19 | So far 1 of 54 aimed half turns in new tours was above the limit |  | 5d75ae6a, PR4 | fits |
| 12 item 19 | d2afdcefbd1aa87b43bf090e04410a6f6919b90ef1567384e8c60773df3ae051 |  | aim_numbers.json | fits |
| 6, table | 25.9 % (30 %) |  | worked out | fits |
| 6, table | 13.9 % (15 %) |  | worked out | fits |
| 6, table | 9.5 % (10 %) |  | worked out | fits |
| 6 | 0.74 at p = 1 %, 0.40 at 3 %, 0.21 at 5 % |  | worked out | fits |
| 0 item 2 | up to 31 % per tour (exact, two-sided 95 %) |  | worked out | fits |
| 0 item 17 | 5 of 5 fits a miss rate of up to 45 % |  | worked out | fits |
| 6 | (53/54) to the power of 38.4 = 0.49 |  | worked out | fits |
| 6 | (53/54) to the power of 34 = 0.53 |  | worked out | fits |
| 6 | by simple counting about 1 in 4 (0.23, from 1 of 27) |  | worked out | fits |
| 6 | 10 tours, measured wall 108-128 min per tour (19.7 h in all) |  | PR4, ten records | fits |
| 6 | From the hours of PR4 (1.8 to 2.1 per whole tour) about 50 to 55 h | by the clock the ten tours took 23.7 h (2.4 per tour); wall_s has 19.7 h; the laptop slept at least twice (P-287) | STARTS.txt, time of PILOT_DONE | **does not fit** |
| 6 | 1746-9320 s per tour, 8.95 h in total |  | D10 records | fits |
| 7.3 | 727, 751 and 709 MB |  | records | fits |
| 7.3 | P = 1138 MB / 1024 = 1.111 GB (s28146, the largest of the six records |  | D10 records | fits |
| 7.3 | D10's longest tour simulated 543.6 s (s28146, 16 handoffs judged) |  | D10 records | fits |
| 0 item 3 | need 17.26 handoffs and 5.22 reorients per sequence on average (max 24 and 9 |  | gate_cost.json | fits |
| 3.1 | +2.69 handoffs, −0.66 reorients and +0.21 modelled h per draw, 732/1000 draws costlier |  | gate_cost.json | fits |
| 3.1 | mean 14.57 handoffs and 5.87 reorients (max 18 and 10); with edges 5 and 6 kept the means are 13.39 and 5.19 |  | coverage_x56_533000.json | fits |
| 0 item 4 | edge 5's core rotation in arm A's grip was 1.973° and 1.975° |  | analyze_c3.json | fits |
| 0 item 17 (d) | None of the six stops whose time could be worked out was too late; for four (one with the one-layer grip) there was no last contact |  | score_options.json | fits |
| 12 item 7 | TF5 +0.04 s against +0.2 s in 28143 | the latest stop of a one-layer drop in D45 came 0.175 s after the last contact (A06), limit 0.2 s; the text says 'none too late' and gives no number | score_options.json | **does not fit** |
| 4 | Detection margins measured so far | the latest stop of a one-layer drop in D45 came 0.175 s after the last contact (A06), limit 0.2 s; the text says 'none too late' and gives no number | score_options.json | **does not fit** |
| 12 item 8 | without it one of five one-layer and three of five two-layer drops there would have failed |  | score_options.json | fits |
| 12 item 16 | the check passed 5 of 5 such drops, the watch stopped all five |  | score_options.json | fits |
| 12 item 7 | P4 0.588/0.618 mm on aperture, 0.554 N against 5 N, 3.255 mm against 10 mm on 100 held carries |  | p4_offline.json | fits |
| 8 | 0/193 clean false positives, 5/6 recorded drops detected with unchanged latency, clean decisions 0.15 s (max 0.30 s) |  | D43 results.json | fits |
| 5.1 | 3c records 0 steps without force, tilt 2.39° and 1.76° |  | records of 3c | fits |
| 5.4 | FACT: 3c 0.44° and 0.78° |  | records of 3c | fits |
| 5.4 | one development segment reached 2.71 mm (two consecutive carries, 28128) |  | carry_slip_2026-12-10.json | fits |
| 9.1 | the frozen list from 82 to 87, and with the freeze to 97 |  | manifests of PR3 and PR4, run.py | fits |
| 2 | the 41 shape, table and check files are those of PR4's manifest (35 of them are not in the repository; |  | manifest of PR4, git | fits |
| 12 item 11 | the pilot of record's rows: t0/all (all recorded edges): 0/10 |  | ledger rows in the D36 report | fits |
| 2 | run.py FROZEN_PATHS, 97 paths |  | run.py | fits |
| 5.1, 5.2 | / Turn error / <= 2° / |  | criteria.py, verify_g4.py | fits |
| 5.1, 5.2 | / Non-target drift / <= 1° / |  | criteria.py, verify_g4.py | fits |
| 5.1, 5.2 | / Core rotation relative to arm A's gripper / <= 2.0° |  | criteria.py, verify_g4.py | fits |
| 5.1, 5.2 | t0 offset <= 3 mm |  | criteria.py, verify_g4.py | fits |
| WORDS, in short | Thin margin, few tours. The largest twist in round 4 was 1.78 degrees. | the twist is right, but the thinnest margin was the drift: 0.974 of 1.0 (s28173 t14) | PR4, ten records | **does not fit** |
| WORDS, in short | In new tours 1 of 54 aimed half turns was above the limit |  | 5d75ae6a, PR4 | fits |
| WORDS, question 2 | In 2 of round 4's 10 tours arm A's second joint goes to 120 degrees |  | plans of PR4 | fits |
| WORDS, question 2 | in 34 of 60 turns arm B's wrist turns back faster than his 180 degrees per second, up to 565 |  | plans of PR4 | fits |
| WORDS, question 4 | Round 4 needed at most 0.7 GB |  | PR4, ten records | fits |
| WORDS, question 3 | round 4 needed two |  | STARTS.txt | fits |
| WORDS, part 5 | It was needed for 4 of the 10 cubes dropped in D45, one of the 5 with the one-layer grip |  | score_options.json | fits |

## 3. Read only, or not checkable

| Place | Sentence | Compared with | Result |
|---|---|---|---|
| 0 item 2, 12 item 19 | both judges agree on PR4; 887114 flown again came out equal | P-287, P-285, pr4_pilot_final_rejudge.txt | fits |
| 3.3, 6, 12 items 22, 29, 33, 34 | numbers of the 30 scored plans and their gaps (3,632 paths, 53, 37, 34, 31, 3 half turns, 6 of 153, 41 of 153, two with 22 handoffs) | counted on 2027-01-01 by the report's checker, and D69; not opened here | fits |
| 6 | 3 in 4; 2 in 3 (0.68, 0.34 to 0.97); 0.23; 0.82 and 0.55 | RCA_G4.md 09197599, its second reading 67825e1b | fits |
| 6, heading | How likely is it that no turn goes above the limit? | covers the twist only; the drift has a limit of its own (D73: 19 %, either of the two about 1 in 3; second reading 38 to 43 %) | **does not fit** |
| 6 | the planned-fault tours (about 4 h) | D70's start sheet and P-315: about 6 hours, up to 10 (second reader) | **does not fit** |
| 12 item 28 | about 23 % (0 to 53 %), 15 tours, one release makes most of it | recompute_false_stop_out_2026-12-24.json (0.231; 0 to 0.531; 0.040 without that tour) | fits |
| 12 item 23 | 2.9 degrees from the end stop in PR4, 2.2 in the rounds before | REVIEW_TEXT_R4.md, which had worked out 2.88 and 2.24 | fits |
| 2, 7.5, 7.6, 7.7, 11, 12 item 16 | line numbers in seq_tour.py and fresh_run.py (:72, :74, :128, :133, :135-137, :151-155, :164, :282-285, :367-376, :614-616; :39) | the programs at the freeze commit: these lines hold something else now; what is said of the programs is right | **does not fit** (place only) |
| 3.3 (2) | what the arms miss the places by: 0.95 mm at aimed turns; 1.7 mm at others | 0.95: D64's README (read); 1.7: no source found | 0.95 fits; 1.7 cannot be checked |
| 3.4 | 590 hits of the seed search read by hand | the record was not read again | cannot be checked |
| 7.8, 10 | counts of tests, test outcomes, times of old runs | not run again; the outcome at the freeze commit: P-313 | cannot be checked |
| 0 items 16, 17; 7.3 | D40, D41, D43, D44, D46: loads, windows, memory fits, replays | single values only (see above); the rest was not worked out again | cannot be checked |
| 12 item 22 | the maker's data sheet: 116 and -6 degrees | the sheet itself is not in the repository; the text says so | cannot be checked |
| WORDS, part 8 item 1 | A closed window, Ctrl-C or a kill by hand counts as "cause not shown". The second one ends the test | as 7.3: the program does not make sure of it; whoever writes the cause must | **does not fit** |
| WORDS, part 8, rule 4 | If it gives no result, there is no verdict yet | as 5.6 | **does not fit** |
| WORDS, in short | The chance. That no turn in the test goes above the limit ... about 2 in 3; by counting about 1 in 2 | right for the twist; the drift is left out (D73) | **does not fit** |
| WORDS, parts 1 to 7 | the copied passages are those of the draft; six of the eleven changes came after results | compared with the registration by reading | fits |
| WORDS, question 5, part 8 | what Y7 to Y11 do | verdict.py, run_scored.sh, run.py, selfcheck.py | fits |
