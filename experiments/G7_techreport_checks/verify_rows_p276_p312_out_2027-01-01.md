# Numbers of rows P-276 to P-312 in the technical report

**226 checks, 0 mismatches; 0 numbers of 4.4.13 to 4.4.18 not covered.**

| What | Section | Result | Source |
|---|---|---|---|
| P-287 says: Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot; it is meant to make the twist during a half turn smaller, it does not make the cube lie straighter | - | OK | P-287 |
| Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot; it is meant to make the twist during a half turn smaller, it does not make the cube lie straighter. | 4.4.13 | OK | P-287 |
| ten records, 28173 to 28182, one-layer grip, six moves each, no safe stop | - | OK | records of PR4, worked out again |
| criteria.py: 10 of 10 pass; the second judge agrees; reading PASS | - | OK | experiments/D36_pilot_report/results/pr4_pilot_final |
| Ten new tours, 28173 to 28182, six random moves each, one-layer grips only. All ten passed, without an exception. Both judges agree on every tour | 4.4.13 | OK | records of PR4, worked out again |
| (UNSCORED; 10 of 10 tours; no exception) | 4.4.13 | OK | records of PR4, worked out again |
| ten of ten still fits a failure rate of up to 31 % per tour | 4.4.13 | OK | exact limit for 0 of 10, two-sided 95 % |
| still fits a failure rate of up to 31 % per tour | 1 | OK | exact limit for 0 of 10, two-sided 95 % |
| / s28173 / L2 B F2 U R2 B / 3 / 1.71° (t14, R2) / passed / | 4.4.13 | OK | records of PR4, worked out again |
| / s28174 / U' B' U B2 L R / 1 / 0.79° (t12, L) / passed / | 4.4.13 | OK | records of PR4, worked out again |
| / s28175 / D2 F U B U B2 / 2 / 1.01° (t4, D2) / passed / | 4.4.13 | OK | records of PR4, worked out again |
| / s28176 / L2 F D U F2 L' / 2 / 0.88° (t16, L') / passed / | 4.4.13 | OK | records of PR4, worked out again |
| / s28177 / L2 B2 R2 F' B L' / 3 / 1.00° (t6, B2) / passed / | 4.4.13 | OK | records of PR4, worked out again |
| / s28178 / F' R2 D2 B2 U2 R2 / 5 / 1.18° (t8, D2) / passed / | 4.4.13 | OK | records of PR4, worked out again |
| / s28179 / D' L2 B L U2 D' / 2 / 1.26° (t12, L) / passed / | 4.4.13 | OK | records of PR4, worked out again |
| / s28180 / D' R2 L B2 U2 D2 / 4 / 0.81° (t16, U2) / passed / | 4.4.13 | OK | records of PR4, worked out again |
| / s28181 / F2 D' R U2 R' L2 / 3 / 1.78° (t18, L2) / passed / | 4.4.13 | OK | records of PR4, worked out again |
| / s28182 / L R' U R2 B' F2 / 2 / 1.18° (t16, F2) / passed / | 4.4.13 | OK | records of PR4, worked out again |
| / turns as asked / 60 of 60 / all / | 4.4.13 | OK | records of PR4, worked out again |
| / largest twist of the cube in arm A's hand in a turn / 1.78° / 2.0° / | 4.4.13 | OK | records of PR4, worked out again |
| / largest turn error / 0.43° / 2.0° / | 4.4.13 | OK | records of PR4, worked out again |
| / largest drift of the other layers / 0.974° / 1.0° / | 4.4.13 | OK | records of PR4, worked out again |
| The largest twist, 1.78°, came in tour s28181, turn t18. Closer still to its limit came the drift of the layers that should stay still: 0.974° of 1.0°, in tour s28173, turn t14, a half turn that also twisted the cube by 1.71° | 4.4.13 | OK | records of PR4, worked out again |
| the drift is nearer to its limit than the twist, and that turn is a half turn | - | OK | records of PR4, worked out again |
| P-314 says: 0.974 of 1.0 degrees (s28173, turn t14 | - | OK | P-314 |
| the pre-registration says: The thinnest judged margin of all is the twist of the core in a turn: 1.776° of 2.0° in PR4 | - | OK | pre-registration, revision 3 |
| the largest drifts were 0.65° (D10), 1.39° (PR2, a failed tour) and 0.62° (PR3) | 4.4.13 | OK | records of D10, PR2, PR3 |
| in round 4 (0.974° of 1.0°, 4.4.13) | 4.4.17 | OK | records of PR4, worked out again |
| Largest twist 1.78° of 2.0°, largest drift 0.974° of 1.0° | 1 | OK | records of PR4, worked out again |
| / handoffs judged / 166 of 166 pass / all / | 4.4.13 | OK | experiments/D36_pilot_report/results/pr4_pilot_final |
| / largest move of the cube in a handoff / 0.239 mm and 0.731° / 1 mm and 2° / | 4.4.13 | OK | experiments/D36_pilot_report/results/pr4_pilot_final |
| / carries / 47 of 47 / none lost / | 4.4.13 | OK | experiments/D36_pilot_report/results/pr4_pilot_final, records |
| / largest slip in one carry / 1.85 mm / none (reported only) / | 4.4.13 | OK | experiments/D36_pilot_report/results/pr4_pilot_final |
| / releases to arm B, looked at twice, false alarms / 83, 2, 0 / no false alarm / | 4.4.13 | OK | records of PR4, worked out again |
| / smallest load on arm B at a look that said "ok" / 0.127 N / 0.11 N / | 4.4.13 | OK | records of PR4, worked out again |
| P-284 says: (0.11 N, 2.5 N/s, 0.6 s) | - | OK | P-284 |
| the check before it (P-198) would have stopped none of them | - | OK | records of PR4, worked out again |
| P-287 says: the new finger rule (way 4) acted in none, and the old check would have stopped none | - | OK | P-287 |
| its new part acted in no tour, and the check before it would have stopped none either | 4.4.13 | OK | P-287 |
| / time / 19.7 h for ten tours, 108 to 128 min each / – / | 4.4.13 | OK | records of PR4, worked out again |
| / 19.7 h; 108 to 128 min per tour; at most 709 MB / | 7 | OK | records of PR4, worked out again |
| every half turn is aimed at, no quarter turn | - | OK | experiments/D36_pilot_report/results/pr4_pilot_final_turns |
| Over the 27 half turns, all aimed, the mean square of the twist is 0.73 deg², the same as in the ten aiming tours (0.73), and two of them were above 1.5° | 4.4.13 | OK | experiments/D36_pilot_report/results/pr4_pilot_final_turns |
| P-271 says: Mean square of the twist 0.73 deg2 with the angle | - | OK | P-271 |
| missed by a mean square of 0.36 deg² (0.31 in the aiming tours) and by 1.28° at most | 4.4.13 | OK | experiments/D36_pilot_report/results/pr4_pilot_final_turns |
| P-287 says: (0.31 in step 3) | - | OK | P-287 |
| The 33 quarter turns are not aimed; the largest twist among them was 1.26° | 4.4.13 | OK | experiments/D36_pilot_report/results/pr4_pilot_final_turns |
| 27 pairs; one half turn above 2.0 degrees with the angle, in 887114, the tour that failed | - | OK | 5d75ae6a |
| proof run A: EQUAL, tour 887114, no difference | - | OK | proof run A |
| 887114, by a twist of 2.12° (limit 2.0°) | 4.4.13 | OK | 5d75ae6a, proof run A |
| tour 887114 was flown again with the new program and came out equal to its record | 4.4.13 | OK | proof run A |
| The same robot fails the known tour 887114 (2.12°) | 1 | OK | 5d75ae6a, proof run A |
| P-286 says: smallest gap that counts 12.0 mm | - | OK | P-286 |
| Smallest gap that counts 12.0 mm; arm B's open fingertip passes the cube at 2.2 mm in every plan | 4.4.13 | OK | P-286 |
| P-286 says: arm B's open fingertip passes the cube at 2.2 mm in every plan | - | OK | P-286 |
| P-281 says: passes in about 8 of 10 cases by the best estimate, 1 of 2 by count | - | OK | P-281 |
| about 8 in 10 by the best estimate and 1 in 2 by simple counting | 4.4.13 | OK | P-281 |
| the design page: at most 1.0 degree, at most 0.6 s, 6 starts | - | OK | DESIGN_ROUND4.md |
| turned by a fixed angle, at most 1.0°, when it receives the cube before a half turn | 4.4.13 | OK | DESIGN_ROUND4.md |
| while arm B's fingers stand at a cube's width, at most 0.6 s | 4.4.13 | OK | DESIGN_ROUND4.md |
| P-287 says: The laptop slept at least twice on 2026-12-28 while a tour was flying (s28177 and s28178) | - | OK | P-287 |
| two starts, the second after the first record | - | OK | experiments/D36_pilot_report/results/pr4_pilot_final |
| 20 trials, ten drops, ten stops; one layer {'watch': 5}, two layers {'check': 2, 'watch': 3} | - | OK | score_options.json of D45, counted again |
| In 20 trials we made the robot lose the cube, or tried to. Ten cubes were dropped, and the robot stopped ten times | 4.4.14 | OK | score_options.json of D45, counted again |
| / arm A lets go too early, one-layer grip / 5 / 5 dropped; stopped 5 times by the watch, never by the check / | 4.4.14 | OK | score_options.json of D45, counted again |
| the check never stopped a one-layer drop | - | OK | score_options.json of D45, counted again |
| / arm A lets go too early, two-layer grip / 5 / 5 dropped; stopped 2 times by the check, 3 times by the watch / | 4.4.14 | OK | score_options.json of D45, counted again |
| / arm B grips too short by 8 to 12 mm / 8 / the cube was held / | 4.4.14 | OK | score_options.json of D45, counted again |
| / arm B grips too short by 13 mm / 2 / the grasp check refused, arm A never opened / | 4.4.14 | OK | score_options.json of D45, counted again |
| readings: check SAYS NOTHING (time unknown), with the watch NEEDS THE WATCH, B too short SAYS NOTHING; no late stop | - | OK | score_options.json of D45, counted again |
| The check passed 5 of 5 such drops | 4.4.14 | OK | score_options.json of D45, counted again |
| It passed 5 of 5 one-layer drops of this kind; the watch after it stopped all five | 4.4.17 | OK | score_options.json of D45, counted again |
| The drop check alone missed 5 of 5 early releases of a one-layer cube; the watch after it stopped all five | 1 | OK | score_options.json of D45, counted again |
| the drop check alone missed 5 of 5 early releases of a one-layer cube | 6.4 | OK | score_options.json of D45, counted again |
| The limit is 0.2 s after the last touch of a fingertip. For six of the ten drops the time is known: none was too late, the latest stop came 0.175 s after the last touch. For the other four there is no time | 4.4.14 | OK | score_options.json of D45, counted again |
| without a time: A04, A05, A10, A11; only A11 of them with one layer | - | OK | score_options.json of D45, counted again |
| One of the four was a one-layer trial (A11) | 4.4.14 | OK | score_options.json of D45, counted again |
| (5 of 5 still fits a miss rate of up to 45 %) | 4.4.14 | OK | exact limit for 5 of 5, one-sided 95 % |
| P-294 says: both scored TF5 tours would then escape this with 54 to 64 % | - | OK | P-294 |
| With one of five trials ending like this, both scored tours of this kind would have escaped it with a chance of 54 to 64 % | 4.4.14 | OK | P-294 |
| P-296 says: of 17 recorded TF5 tours only D45 A04, A05, A10 and A11 change | - | OK | P-296 |
| It changes the reading of 4 of the 17 recorded tours of this kind, all four from D45 | 4.4.14 | OK | P-296 |
| these are the four without a time | - | OK | score_options.json of D45, counted again |
| P-296 says: (D45: up to 2.9 s) | - | OK | P-296 |
| the longest in D45 was 2.9 s | 4.4.14 | OK | P-296 |
| P-295 says: a stop counts as in time when the cube is still touching a finger at the end of the recording | - | OK | P-295 |
| the result page says that both new switches were off | - | OK | experiments/D45_drop_injection/RESULT_STAGE0_2026-12-30.md |
| 30 first draws, none replaced, five kinds of fault, two of each, all c1 | - | OK | scored list, 30 plans and their gaps, counted again |
| 20 clean tours (33000 to 33019) and 10 with a planned fault (33500 to 33509), two of each of five kinds. All 30 plans are the first draws; none was replaced | 4.4.15 | OK | scored list, 30 plans and their gaps, counted again |
| The 30 scored tours: plans and distances | 4.4.15 | OK | scored list, 30 plans and their gaps, counted again |
| The 30 tours were drawn by the registered seeds | 4.4.15 | OK | scored list, 30 plans and their gaps, counted again |
| both judges, the 30 plans and their list | 4.4.16 | OK | scored list, 30 plans and their gaps, counted again |
| / / 30 scored plans / Round 4 / | 4.4.15 | OK | scored list, 30 plans and their gaps, counted again |
| / paths measured, at the grip depth flown / 3,632 / 1,293 / | 4.4.15 | OK | scored list, 30 plans and their gaps, counted again |
| / paths that touch, were not measured or are out of reach / 0 / 0 / | 4.4.15 | OK | scored list, 30 plans and their gaps, counted again |
| / paths below the planner's own limit, without touching / 23 (20 of arm B's ways to the turn, 3 transits) / 12 / | 4.4.15 | OK | scored list, 30 plans and their gaps, counted again |
| / smallest distance in a carry (cube to stand) / 9.6 mm / 9.7 mm / | 4.4.15 | OK | scored list, 30 plans and their gaps, counted again |
| carry: the smallest is cube_stand | - | OK | scored list, 30 plans and their gaps, counted again |
| / smallest distance in a transit (arm A's finger to the table) / 10.3 mm / 10.9 mm / | 4.4.15 | OK | scored list, 30 plans and their gaps, counted again |
| transit: the smallest is robot_table | - | OK | scored list, 30 plans and their gaps, counted again |
| / arm B's open fingertip to the cube when the hand rolls back / 2.2 mm / 2.2 mm / | 4.4.15 | OK | scored list, 30 plans and their gaps, counted again |
| B's open hand rolls back after the turn: the smallest is robot_cube | - | OK | scored list, 30 plans and their gaps, counted again |
| each of them goes to 120.0 | - | OK | scored list, 30 plans and their gaps, counted again |
| / carries with arm A's joint 2 beyond the maker's 116° / 6 of 153, in 5 of 30 tours, each to 120.0° / 2 of 47, in 2 of 10 tours / | 4.4.15 | OK | scored list, 30 plans and their gaps, counted again |
| / half turns / 53, of which 37 are flown without a fault of their own if each planned fault stops its tour as planned: 34 aimed, 3 not / 27, all aimed / | 4.4.15 | OK | scored list, 30 plans and their gaps, counted again |
| / longest tour / 33 operations, 22 handoffs / 30 operations, 18 handoffs / | 4.4.15 | OK | scored list, 30 plans and their gaps, counted again |
| two scored tours have 22 handoffs; no tour so far had more than 20 | 4.4.15 | OK | scored list, 30 plans and their gaps, counted again; records of four rounds |
| Three half turns are not aimed at, because the tour begins with them (draws 533002, 533505 and 533509) | 4.4.15 | OK | scored list, 30 plans and their gaps, counted again |
| the pre-registration says: In the 30 scored plans 41 of 153 carries, in 27 tours, are of these three kinds | - | OK | pre-registration, revision 3 |
| 41 of the 153 carries, in 27 tours, are of these kinds; by the table's own slope that adds at most about 0.2° to the twist of a half turn. The table was not changed (pre-registration §12 item 33) | 4.4.15 | OK | pre-registration, revision 3 |
| the pre-registration says: at most 0.16 degrees of twist to a half turn (0.21 at the edge of the means' error; limit 2.0) | - | OK | pre-registration, revision 3 |
| P-310 says: the verdict there would have read INVALID | - | OK | P-310 |
| P-312 says: all 30 scored plans compiled again byte for byte the same and all gaps measured again the same | - | OK | P-312 |
| all 30 were compiled again byte for byte the same | 4.4.15 | OK | P-312 |
| can no longer be changed for this run: 97 paths | 4.4.16 | OK | run.py, FROZEN_PATHS counted |
| none of the 45 controller paths differs from round 4's launch commit 15f7ade0 | - | OK | git diff |
| None of the 45 files that move the robot differs from round 4 | 4.4.16 | OK | post_pilot_check.py, git diff |
| P-312 says: none of the 45 controller paths differs from `15f7ade0` | - | OK | P-312 |
| FROZEN = True, six starts, 120 hours | - | OK | run.py |
| all 30 tours pass: 20 clean ones and 10 with a planned fault | 4.4.16 | OK | scored list, 30 plans and their gaps, counted again |
| after 120 hours of computing the run goes on | 4.4.16 | OK | run.py |
| eleven changes in the table, numbered 1 to 11 | - | OK | the report |
| the pre-registration lists eleven and seven | - | OK | pre-registration §0 item 12 |
| The pre-registration lists eleven (§0 item 12) | 4.4.16 | OK | pre-registration §0 item 12 |
| P-313 says: STEP 13: PASS, all three, at the freeze commit | - | OK | P-313 |
| P-313 says: Both runs are the same in all 193,262 steps and all 7 decisions | - | OK | P-313 |
| the same in all 193,262 steps and all 7 decisions | 4.4.16 | OK | P-313 |
| P-313 says: 0 failed, 0 errors, 0 skipped | - | OK | P-313 |
| the tests: none failed, 2,831 passed | 4.4.16 | OK | P-313 |
| P-313 says: has quarter turns only, so arm A never aims in it | - | OK | P-313 |
| this tour has quarter turns only, so arm A never aims in it | 4.4.16 | OK | P-313 |
| the pre-registration says: (0.68; 10 to 90 % range 0.34 to 0.97; | - | OK | pre-registration, revision 3 |
| about 2 in 3 that there is none (10 to 90 % range 0.34 to 0.97) | 4.4.16 | OK | pre-registration, revision 3 |
| by counting: (53/54) to the power of 34 is 0.53, to the power of 38.4 0.49 | - | OK | reckoned |
| about 1 in 2 by counting, from 1 such turn in 54 aimed half turns | 4.4.16 | OK | reckoned |
| the pre-registration says: So far 1 of 54 aimed half turns in new tours was above the limit | - | OK | pre-registration, revision 3 |
| P-311 says: the chance is about even at best | - | OK | P-311 |
| a turn above 2.0° in the scored run | 4.4.16 | OK | criteria.py |
| Tour 887114 ends with a twist of 2.12° (limit 2.0°), with aiming, by the very quantity that aiming is for; without it 2.83° | 4.4.17 | OK | 5d75ae6a |
| P-303 says: arm A's joint 2 goes to 120 degrees instead of the 116 of the data sheet, arm B's wrist turns at up to 565 degrees per second instead of 180 | - | OK | P-303 |
| Arm A's joint 2 goes to 120° instead of the 116° of the data sheet. Arm B's wrist is commanded to turn back at up to 565 degrees per second instead of 180 | 4.4.17 | OK | P-303 |
| peak of the way back (half a cosine over one second): 90 degrees 141/s, 180 degrees 283/s, 270 degrees 424/s, 360 degrees 565/s | - | OK | reckoned |
| the pre-registration says: In PR4 this concerns 34 of 60 turns (22, 7 and 5) | - | OK | pre-registration, revision 3 |
| In round 4 the fast way back concerns 34 of 60 turns; in the plans of the 20 clean scored tours 46 of 120, in 19 tours | 4.4.17 | OK | pre-registration, revision 3 |
| PR4 by angle: {90: 26, 180: 22, 270: 7, 360: 5} | - | OK | plans of PR4 |
| the study of 2026-12-24 had the same for the 20 clean tours: 46 ways, 19 tours | - | OK | 515c8236 |
| the risk page of 2026-12-24 says it of the 20 clean seeds | - | OK | 7af21f45 |
| counted the turns of the 20 clean ones: 32 half turns and 88 quarter turns | 4.4.17 | OK | the 20 plans, counted again |
| planned the first draws of all 30 scored tours | 4.4.17 | OK | P-312 |
| P-312 says: the count was used in the chances reckoned for the repair and for aiming | - | OK | P-312 |
| P-312 says: three offline studies of 2026-12-24 | - | OK | P-312 |
| On 2026-12-24 three offline studies | 4.4.17 | OK | P-312 |
| "38 % less" is the mean square of the twist. The twist itself was about 21 % smaller | 4.4.17 | OK | 5d75ae6a, worked out again |
| Against the robot of rounds 2 and 3 it is about 23 % of the mean square, a twist about 12 % smaller | 4.4.17 | OK | 5d75ae6a, worked out again |
| P-281 says: (38 % less twist, 3 to 64 %) | - | OK | P-281 |
| Anything from 3 to 64 % of the mean square fits, the chance test was passed only just (0.043, limit 0.05) | 4.4.17 | OK | P-281 |
| P-271 says: chance test 0.043 (rule: at most 0.05) | - | OK | P-271 |
| P-286 says: "38 % less twist" is the mean square, the twist itself was about 21 % smaller | - | OK | P-286 |
| P-275 says: neither number is the true gain | - | OK | P-275 |
| P-272 says: brought no counted half turn from above the limit to below it | - | OK | P-272 |
| P-283 says: nearly all its gain comes from one single turn | - | OK | P-283 |
| Passing 20 of 20 would not show high reliability: it still fits a failure rate of up to 13.9 % per clean tour (one-sided 95 %) | 4.4.17 | OK | exact limit for 0 of 20 |
| the pre-registration says: the chance of at least one false stop in 20 clean tours was reckoned at about 23 % (0 to 53 %; | - | OK | pre-registration, revision 3 |
| the chance of at least one in 20 clean tours was reckoned at about 23 % (0 to 53 %) | 4.4.17 | OK | pre-registration, revision 3 |
| the pre-registration says: The real xArm accepts only positions or speeds (P-134) | - | OK | pre-registration, revision 3 |
| the pre-registration's list of limits ends with 34 | - | OK | pre-registration §12 |
| The full list has 34 items | 4.4.17 | OK | pre-registration §12 |
| G4 passed in simulation: 20 of 20 clean tours and 10 of 10 fault tours. A clean tour has six random moves. Every grip in a handoff holds one layer only; this was narrowed after the second practice round. The third practice round was called the last, and it passed; after it two things were added, and a fourth round was flown: arm A aims, and the drop check is more patient. Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot; it is meant to make the twist during a half turn smaller, it does not make the cube lie straighter. A real robot would have to measure these angles itself; that has not been shown. | 4.4.18 | OK | P-282, word for word |
| the pre-registration has the same words | - | OK | pre-registration §5.7 |
| nine open places, numbered 2 to 10; place 1 is filled from P-313 | - | OK | the report |
| / 1, filled: checks at the freeze commit / passed, all three (4.4.16) / P-313 / | 4.4.18 | OK | P-313 |
| the pre-registration says: The five planned-fault tours (28135 TF1, 28137 TF2, 28139 TF3, 28141 TF4, 28143 TF5; all c1) | - | OK | pre-registration, revision 3 |
| five tours, 28135, 28137, 28139, 28141 and 28143 | 4.4.18 | OK | pre-registration, revision 3 |
| clean: … of 20; planned faults: … of 10 | 4.4.18 | OK | scored list |
| … of 20 clean tours and … of 10 fault tours passed. | 4.4.18 | OK | scored list |
| 120 instead of 116 degrees and up to 565 instead of 180 degrees per second | 4.4.18 | OK | P-303 |
| how many turns above 1.5° | 4.4.18 | OK | a border for the report, no limit |
| the two numbers of place 8 | 4.4.18 | OK | the table of open places |
| only if place 3 says PASS | 4.4.18 | OK | the table of open places |
| the pre-registration says: (c1 one-layer receives only, narrowed after PR2; arm A aims by fixed angles from earlier simulation runs, not measured by a robot; aiming and a more patient drop check were added after PR3) | - | OK | pre-registration, revision 3 |
| (c1 one-layer receives only, narrowed after PR2; arm A aims by fixed angles from earlier simulation runs, not measured by a robot; aiming and a more patient drop check were added after PR3) | 2.3 | OK | pre-registration, revision 3 |
| Over the 225 one-layer turns of the four rounds and the ten aiming tours it goes only loosely with the twist (correlation 0.46) | 4.4.13 | OK | D73 (c5a6530c) |
| two turns rolled more than 1 degree, and they have the two largest drifts | - | OK | D73 (c5a6530c) |
| the cube rolled by more than 1° about the turn's own axis | 4.4.13 | OK | D73 (c5a6530c) |
| in 40 half turns flown with and without the angle the mean square of the drift is 1.01 times as large with it (95 %: 0.86 to 1.20), while that of the twist fell by 41 % | 4.4.13 | OK | D73 (c5a6530c) |
| failed by drift: one tour, s28151, together with the twist | - | OK | D73 (c5a6530c) |
| In round 4 it was up to 2.19 mm off, 73 % of the limit of 3.0 mm; the worst of 148 recorded starts with the range of the scored run had 2.57 mm | 4.4.13 | OK | records of PR4, D73 start_correction.json |
| An earlier version of this page named 2.85 mm; that start, and the next largest, had been set up to 2 mm off on purpose, while the scored run draws up to 1 mm | 4.4.13 | OK | D73 start_correction.json |
| the worst corner of the draw with the largest scatter seen gives 2.86 mm | 4.4.13 | OK | D73 start_correction.json |
| none of the made-up draws is above the limit | - | OK | D73 start_correction.json |
| no recorded start was void; D73 has the same value for round 4 | - | OK | D73 (c5a6530c) |
| in round 4 the cube lay up to 2.19 mm off its place, and the limit is 3.0 mm | 4.4.17 | OK | D73 (c5a6530c) |
| counting: none above the drift's limit, one above the twist's | - | OK | D73 (c5a6530c) |
| with the 32 half and 88 quarter turns of the 20 clean tours | 4.4.16 | OK | D73 (c5a6530c) |
| / Limit / Best-fitting curve (95 % range) / Different curves / Counting, 54 aimed half turns / | 4.4.16 | OK | D73 (c5a6530c) |
| / drift above 1.0° / 19 % (0 to 52) / 0.5 to 27 % / none seen / | 4.4.16 | OK | D73 (c5a6530c) |
| / twist above 2.0° / 23 % (3 to 65) / 13 to 49 % / 1 seen: 45 % / | 4.4.16 | OK | D73 (c5a6530c) |
| / either of the two / 33 % (4 to 68) / 23 to 49 % / 1 seen: 45 % / | 4.4.16 | OK | D73 (c5a6530c) |
| (lognormal; 94 % for the twist, 84 % for either) | 4.4.16 | OK | D73 (c5a6530c) |
| So "about 1 in 3" stays | 4.4.16 | OK | D73 (c5a6530c) |
| start: 5.3 and 5.7 % by the two curves that fit best | - | OK | D73 (c5a6530c) |
| adds next to nothing (an earlier "about 5 %" was wrong; 4.4.13) | 4.4.16 | OK | D73 start_correction.json |
| the chance of at least one bad turn in the 20 clean tours is about 1 in 3; 4 to 68 % fits the records | 4.4.17 | OK | D73 (c5a6530c) |
| In the trial with 0.175 s (A06) the program decided 0.30 s after arm A's fingers had parted, and the arms acted on it only 2.04 s after the parting | 4.4.14 | OK | D75 late_stop.json, D76 second_reading.json |
| D75 and the second reading have the same moment of the decision | - | OK | D75, D76 |
| without a last brush against a finger it would have been 0.215 s, too late | 4.4.14 | OK | D75 late_stop.json |
| Two of the 30 scored tours let go too early on purpose | 4.4.14 | OK | trial list: two TF5 |
| two tours of the list are of this kind | - | OK | scored_trials.json |
| 0.175 s of 0.2 s in one of six comparable drops (4.4.14) | 4.4.17 | OK | D75 late_stop.json |
| at least one turn beyond a limit 38 % in the 20 clean tours and 43 % with the turns of the fault tours (11 to 71 % fits) | 4.4.16 | OK | D76 second_reading.json |
| About 4 in 10 is what is said now | 4.4.16 | OK | D76 second_reading.json |
| 38 and 43 % are about 4 in 10 | - | OK | D76 second_reading.json |
| A second reading has 38 %, and 43 % with the fault tours (4.4.16) | 4.4.17 | OK | D76 second_reading.json |
| the best guess for a pass is a little above 1 in 3; fair ways to reckon give 1 in 4 to 1 in 2 | 4.4.16 | OK | D76 second_reading.json |
| the rows behind it lie between 1 in 4 and 1 in 2: 0.28 to 0.48, middle 0.38 | - | OK | D76 second_reading.json |
| Largest twist in a turn 1.78° (limit 2°); the drift of the other layers came closer still, 0.974° (limit 1°), and the angle does not make it smaller (D73) | README | OK | D73 (c5a6530c) |
| the chance of at least one bad turn in the 20 tours is about 1 in 3 (4 to 68 % fits the records; D73) | README | OK | D73 (c5a6530c) |
| up to 2.19 mm off in round 4 (limit 3.0 mm). An earlier line here gave 2.85 mm and about 5 % in 20 tours | README | OK | D73 (c5a6530c) |
| a second reading has 38 %, and 43 % with the turns of the other ten tours | README | OK | D76 second_reading.json |
| the best guess for a pass, all dangers together: a little above 1 in 3; fair ways to reckon give 1 in 4 to 1 in 2 (D76) | README | OK | D76 second_reading.json |
| P-309 says: old table, 47 of 47 carries, at most 0.235 mm and 0.178 degrees beside it | - | OK | P-309 |
| all 47 carries lay at most 0.235 mm and 0.178° beside the older table | 4.5 | OK | P-309 |
| P-301 says: nobody has flown more than 11 pairs (a solve of 20 turns has about 30) | - | OK | P-301 |
| nobody has flown more than 11 pairs, while a solve of 20 turns has about 30 | 4.6 | OK | P-301 |
| P-301 says: best guess 1 in 3 to 3 in 4, but anything from about 1 in 10 to 19 in 20 still fits | - | OK | P-301 |
| between 1 in 3 and 3 in 4 by the best guess, but anything from about 1 in 10 to 19 in 20 still fits | 4.6 | OK | P-301 |

## Numbers not covered

none

## Files read (SHA-256)

- `docs/DECISION_LOG.md` 6df973f7d8c24da00f4140d4f7140cb7b59ac82559bac07ffdcd17ae6f68779b
- `experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md` 5901e7ac8d4c3078f3be60831110d263effed13c802ff4559f8e50b8c0a9dd95
- `experiments/D36_pilot_report/results/pr4_pilot_final.json` fa95fd67004206063424ad03042e506b0f796b37010e341279ed036075d97f30
- `experiments/D36_pilot_report/results/pr4_pilot_final_turns.json` de9ae564ad4a31acc8ba31b0c5177f2f5485ca508ec3d5b4d350a80bda1a3207
- `experiments/E9_scored_g4/pilot_r4/trials.json` 1a3e54c0f80d93a7cdad674b99e059c91d2df2401c7412cc6511b9e409f1399f
- `experiments/E9_scored_g4/pilot_d10/run/results/D10/s28145.json` e4e3ea7eeb84cacf9398a533028a4aa31700bca32d7b41f5b45cec4c4ac7ee4c
- `experiments/E9_scored_g4/pilot_d10/run/results/D10/s28146.json` 2f63e7a642147d80c5a89312e3c42bf78cf4581f6f488a9699c25b9ea3b9bfa7
- `experiments/E9_scored_g4/pilot_d10/run/results/D10/s28147.json` 5e5ad72db722ff1515c559b77c9aece9df60cd4a5408861f5df4a88f5f0722b2
- `experiments/E9_scored_g4/pilot_d10/run/results/D10/s28148.json` 44b66fbe755664b8dde79a66420bc0eaa9603612b3502ea3fd2c26c8d25d2df8
- `experiments/E9_scored_g4/pilot_d10/run/results/D10/s28149.json` f38781650cdc48db00060f5d9ec0998e5affeef83efec815f6b42988b170d443
- `experiments/E9_scored_g4/pilot_d10/run/results/D10/s28150.json` 1019e4babe3cd2f041a6247f45598f2e3875d2950bf295bff9410971e05b5f38
- `experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28151.json` b082b6907efb577e41369891e4393e55af193eccdf59cb7ebe7e96275d076f31
- `experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28152.json` 3773cc13160f787acb3be3ea0d6533ffbd90624796ab2e96da81000d7247bd29
- `experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28153.json` 2ab4640877f4e59192ff5aa152fdb3367f18dc0297f7aa049021e4b3c1429e79
- `experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28154.json` 1d7ac362f3752679221170f8a4757e8145fa17f6f0c0aaf71575f09fcdf82b71
- `experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28155.json` 590b6623bf2be59a6b8cd55f04054fa36ce3b0b524e5e36b4a28bd2720ae4612
- `experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28156.json` 577f7ee34d79b2d03e34922e513e36796ae24e7fe399ca4be157594328deeb66
- `experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28157.json` ca8a24a66e0d5755fce8dc8c9f30469752912e3a372e40784ffffe8924445cf5
- `experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28158.json` 3cf8a8975fa5386dfabe85e9f3ca97199bfeb6a4d6afc73efdcbd5932eca9a3c
- `experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28159.json` 6c45e1e67bfebacbc2afdf5197be42b978a02ffd2b336fde0227c33f7df44dae
- `experiments/E9_scored_g4/pilot_r2/run/results/PR2/s28160.json` a2cc4b07bc2a8cf8b9b429c9429095e1d2d61ccaa07f3bac29c86f3dad78f86c
- `experiments/E9_scored_g4/pilot_r3/run/results/PR3/s28163.json` db531852cd6926975c08ad512987552170e0940e49855d6421f15033daabbe29
- `experiments/E9_scored_g4/pilot_r3/run/results/PR3/s28164.json` a6717030009a05c34776777f7e3134c4f27e77f8362edf821dd8aeaa98e08d0f
- `experiments/E9_scored_g4/pilot_r3/run/results/PR3/s28165.json` b6b248c861a829eef707e1c864d9ded18ab02a0d5d4c468c65cd129264b3065d
- `experiments/E9_scored_g4/pilot_r3/run/results/PR3/s28166.json` 6b29c1111972b7e82eda0af4ab91cb792c07bd02bec1d526794f74800cc06cdf
- `experiments/E9_scored_g4/pilot_r3/run/results/PR3/s28167.json` 6607ceacb2909ec53103506ebce3239d9379cfb43bda4e8dc0020b7f59d6fa11
- `experiments/E9_scored_g4/pilot_r3/run/results/PR3/s28168.json` 0b2e4b742b67667a94927623a26ebd552d37624872ae7253f5c9fa282451b1a4
- `experiments/E9_scored_g4/pilot_r3/run/results/PR3/s28169.json` a288e4f2712e97c49f809c126beec92a925120b457a4c3abd0c75fbda569c95c
- `experiments/E9_scored_g4/pilot_r3/run/results/PR3/s28170.json` 530bd526cb69826df8f1e25bcf7bb9c9bbbdefd93899ac58e69c0ad84f465164
- `experiments/E9_scored_g4/pilot_r3/run/results/PR3/s28171.json` e00d0f89460aee82f26fb6bfa9e0364ba21c1f2ac45667a83f41c49d57f9bea7
- `experiments/E9_scored_g4/pilot_r3/run/results/PR3/s28172.json` 98060a24f8cc9d04f3251bb40a69860d152fae19203d4e74b325b88fe8ebed0f
- `experiments/E9_scored_g4/pilot_r4/run/results/PR4/s28173.json` 37e9552e4210b9533879101218c64775419d6ed9d2a752c2fca875d77d9ef823
- `experiments/E9_scored_g4/pilot_r4/run/results/PR4/s28174.json` f8d46f5d32ee971d3fbd93405ddad646abebe972e74ca000598f665dd8b75401
- `experiments/E9_scored_g4/pilot_r4/run/results/PR4/s28175.json` e07accb2f0d3034a170e5ddc57e83f9fde7fb4e5d53406bd5ee5985a37b96c75
- `experiments/E9_scored_g4/pilot_r4/run/results/PR4/s28176.json` 1a4485b7c8ec3a3ac1d8db8c3be61311f02ced85e8699b6e44bbc204c63e78d6
- `experiments/E9_scored_g4/pilot_r4/run/results/PR4/s28177.json` 3668d92a5d76414ccb240824e4c0345d0b9761226f40a1ec2d2e0e587dcd138e
- `experiments/E9_scored_g4/pilot_r4/run/results/PR4/s28178.json` 7466490090d9a4005f0dceb54991a932adad570e1ae816f7bdbdd6a714c693f8
- `experiments/E9_scored_g4/pilot_r4/run/results/PR4/s28179.json` ff681ab0a69810c4badb962a80fd592b9671eb15a832f40fa3087779550f653d
- `experiments/E9_scored_g4/pilot_r4/run/results/PR4/s28180.json` 825ea3579f094ebe6c3cb65120d6cf2f592d3af519e094e333d926da9a7845b5
- `experiments/E9_scored_g4/pilot_r4/run/results/PR4/s28181.json` 92428d628805df16f4c0e2fa2e69c0fd7e0a2572d26d8c3934d45d6af2cc26ec
- `experiments/E9_scored_g4/pilot_r4/run/results/PR4/s28182.json` e6340b82dbd0d3681487cde5dc5ccfb1e27d1ac33d921aa950d0b8a416d23403
- `experiments/D36_pilot_report/results/pr4_pilot_final_reading.json` 8077c82a41de2265b13d10b4e7c61c9a3f3aa4c0cbf5795005b61838dd3bb91c
- `experiments/E9_scored_g4/criteria.py` b4912d707b9dcd70f9cf9daf89dd208741accb596475accbe0b7c034cd44d297
- `5d75ae6a:experiments/D62_g4_repairs/results/REPORT_aim_step3_2026-12-27.json` 0c6e37acad68d189284bd39abbe4a68bfe9ae5e38c0891c553f5b54e93351fc4
- `experiments/E9_scored_g4/pilot_r4/proof_a/RESULT.json` f84379dbd93e7767dc7139a2993453656f8c3983f3ec559778eb6e8a1571b494
- `experiments/D67_g4_round4/DESIGN_ROUND4.md` 8cdb97ef78ecf3f0a2c125e8435f9d745b6629444c6ec4accbb8028152b1134e
- `experiments/D45_drop_injection/results_stage0/score_options.json` ce21a993fb922e049bb3196e4f91f5c9220660616388322c90958d7b97a398ad
- `experiments/D45_drop_injection/RESULT_STAGE0_2026-12-30.md` 1cac57035f5a0bb40da94eea011c9cc8a3c6c286f930b25300c602a5aefc0c31
- `experiments/E9_scored_g4/scored_trials.json` cc990053f9c203e4286caedfed27dd4a9c48cf145dbd27823300c5a25535a27d
- `experiments/D64_scored_plan_checks/results/scored_g4_gaps.json` 1b97864a1e1e77e3e561f85ffdf1e611ae827e42f382b78797db8664b915e1fd
- `experiments/D64_scored_plan_checks/results/round4_gaps_2026-12-30.json.gz` 845ff07bd4f50be120ffd04383061f32b14402cc31260e039c224e8c5bcb119f
- `experiments/D28_g4_planner/results/compiled/scored_g4/seq_533000.json` 994c6fbd3f655c6a27f9c52843f8aaf2fa00eb48353c0905cf6da13ed76ca519
- `experiments/D28_g4_planner/results/compiled/scored_g4/seq_533001.json` 345999c04c8bd41c8bf4ccdd79c3bf5250b0565c43d790495aa38d975b29510e
- `experiments/D28_g4_planner/results/compiled/scored_g4/seq_533002.json` 6133c56a36fbcd8ff19d7fcca270c082e09fc54458bd1efc98c7d1a36a6ea729
- `experiments/D28_g4_planner/results/compiled/scored_g4/seq_533003.json` 49d1f836d3dde6d966e0c7da6cc894f0afdbaca9e93c4e7c65e9c830b57cea18
- `experiments/D28_g4_planner/results/compiled/scored_g4/seq_533004.json` 0046bdaa7244f7bd6530956e7d09f7b30b2293c733b5c9aee8ff3c0b2dabb5ef
- `experiments/D28_g4_planner/results/compiled/scored_g4/seq_533005.json` 84b7932478e3801601e0018e989cda603195e076e8ddd6c2553617ead4dab0c3
- `experiments/D28_g4_planner/results/compiled/scored_g4/seq_533006.json` 629a83b14a3bc677040ce6b6395e27572d8309ea98ba0e874fa6d6a53b09247f
- `experiments/D28_g4_planner/results/compiled/scored_g4/seq_533007.json` e62ef69c41c4f60ae6827987fd06dc6a4774df228a4c0ea5f285ef4dc28a5f26
- `experiments/D28_g4_planner/results/compiled/scored_g4/seq_533008.json` 22ef912a6bd1aa96d88e8f854dabd7c393bd486f0606c342d7e44e21c66649cf
- `experiments/D28_g4_planner/results/compiled/scored_g4/seq_533009.json` 178f68379859ab3e93467823b3fdac35054aadaf76aec468635359e8bbb5f9f8
- `experiments/D28_g4_planner/results/compiled/scored_g4/seq_533010.json` c41648c61c586aa3a45bbbc2eccfbb350daba6d76e77a4481331cabe8ab4af7d
- `experiments/D28_g4_planner/results/compiled/scored_g4/seq_533011.json` 44e36d1a14f5029e210b1e68c2cae99086fe5d8aa7b8ae2f29585288dbbf33d3
- `experiments/D28_g4_planner/results/compiled/scored_g4/seq_533012.json` 50c7fc1265036651e848614f1385f29e0a9aeaee561387917b9825a3520a9a05
- `experiments/D28_g4_planner/results/compiled/scored_g4/seq_533013.json` c3057af6fa46414047d6380c441495d213a8acf1937fd5c3d92c528659c5f1dd
- `experiments/D28_g4_planner/results/compiled/scored_g4/seq_533014.json` e536702d8f6763bf615fe5ddbbd7bbb9e58892b6cb2c8c75c6805e0d5213cbb0
- `experiments/D28_g4_planner/results/compiled/scored_g4/seq_533015.json` 9b3b29d6375ba2b9cf185daac9aa07fb6c45a2e356b1f6d69cdd562a51715588
- `experiments/D28_g4_planner/results/compiled/scored_g4/seq_533016.json` 9bdb3a0665b6baddcda3381afa39db4ab24edf5f9e7f5f96273a18d71617d35b
- `experiments/D28_g4_planner/results/compiled/scored_g4/seq_533017.json` 0e525c6dd4aea875ee1c5ea1ed4aa1cc82e5f428f20f530b99a4eac1ec4fae76
- `experiments/D28_g4_planner/results/compiled/scored_g4/seq_533018.json` 9bdb615fb386e40fff56e74d52eaa811ce7c81769721a39afb3d7cc477ed6430
- `experiments/D28_g4_planner/results/compiled/scored_g4/seq_533019.json` e8bd3afda0aef7ebb27b2432c4197488b90abfdebbb418f54523c03507ad450b
- `experiments/D28_g4_planner/results/compiled/scored_g4/seq_533500.json` d251049e0bb2f2ee2bdcca324d01a4bda76efb92938d73f6cc970408fba58a49
- `experiments/D28_g4_planner/results/compiled/scored_g4/seq_533501.json` 945bc15b76d95fd78c2123a9b59eee81c0297be0e6509f30f45a56e1858baa55
- `experiments/D28_g4_planner/results/compiled/scored_g4/seq_533502.json` 07d044f372b516cc4ba323e741422c2e811d89ed75e68638f9292801cf3fbdf8
- `experiments/D28_g4_planner/results/compiled/scored_g4/seq_533503.json` db50f84f1fbd54865d178aaefa12cbd3a6a3785b479d6e533836d2dac7c5f3d6
- `experiments/D28_g4_planner/results/compiled/scored_g4/seq_533504.json` 8f126093b2094a591faf04a5b4858b43a6df3a99af0d2f5d16239a98d2ecad83
- `experiments/D28_g4_planner/results/compiled/scored_g4/seq_533505.json` 1fad8f6fa831285752cccb05583a1d5d649851bddfa3677f321d31727ff7a250
- `experiments/D28_g4_planner/results/compiled/scored_g4/seq_533506.json` e0ede5dfcb71b515998efc9a7708057e6f419e0fe3fc6a987b1c43fecf87c2a5
- `experiments/D28_g4_planner/results/compiled/scored_g4/seq_533507.json` 564a596cf218efefc5a320335ba8cdefead6c287e324d34b0a18c31e59b4b890
- `experiments/D28_g4_planner/results/compiled/scored_g4/seq_533508.json` 2a2eb770c40df69a0dae871fcc734d9976fce0ee29c2114012b6c727e0bcf4ab
- `experiments/D28_g4_planner/results/compiled/scored_g4/seq_533509.json` 3518928d0208222866a74cdca1ab737447464951a39315e99404f26168321683
- `experiments/D28_g4_planner/results/compiled/pilot_r4/seq_528173.json` f4036a75343b1dda33c199eaaa39bd5a40a8b059c66e14a27ad18a286a47dc0d
- `experiments/D28_g4_planner/results/compiled/pilot_r4/seq_528174.json` 5cfdb440b34c04b9b48e4b130e9d5b2a12b1461ffd2a3669a9a561e807226948
- `experiments/D28_g4_planner/results/compiled/pilot_r4/seq_528175.json` eb63e58a39f16d48e4e071c5fd96f7859094741ff1bd88b0626d27c976f83e46
- `experiments/D28_g4_planner/results/compiled/pilot_r4/seq_528176.json` 9aa011551ac278851ded176ea023fc9332e5eb7641a1bc7c1d7b4f9e57f5ff00
- `experiments/D28_g4_planner/results/compiled/pilot_r4/seq_528177.json` be02f4db75e66e2755987db6723dcb744d46bf0e084d3079b553f85c311323a5
- `experiments/D28_g4_planner/results/compiled/pilot_r4/seq_528178.json` 21c67940930249632fc26a990ff8cca36e3c401c92079483ece2bd33ed03794a
- `experiments/D28_g4_planner/results/compiled/pilot_r4/seq_528179.json` 5f8fd3eb6dc339ba2efe255a6a82250b53c2b0bc6959aa2075ed2ad666b745b9
- `experiments/D28_g4_planner/results/compiled/pilot_r4/seq_528180.json` 5cc81c690ec3d29e2f5d527fce2974836ef7580e8ec62744a5295086be0b0e6d
- `experiments/D28_g4_planner/results/compiled/pilot_r4/seq_528181.json` f732d75922c09039c514ea087ae152e0e3d87790718493771fb83663366187b1
- `experiments/D28_g4_planner/results/compiled/pilot_r4/seq_528182.json` ecf889e23d25caa9350ade51108fd3f1ae2fba9a6e4bd2b8b83a340c1f40f2ca
- `experiments/E9_scored_g4/run.py` 6c01f2bda997044bf5cb3b047dc8a04f3ea21ec9e24ba2f5390d5384d79d9ee4
- `tools/post_pilot_check.py` 2b9a190fe5714455f4514c8451cb031476c05f14caf897bc929fad478bd480cd
- `515c8236:experiments/D61_g6_long_plans/results/joint_speed_study_2026-12-24.json` 05937e10027d66d8f10b1db10a6e7960bb6361ed4cc8616e43a72626e120af9e
- `7af21f45:experiments/D61_g6_long_plans/CORE_ROTATION_RISK_2026-12-24.md` fa0589aec5455de48020eb6fe9872183ec15dc3cd09fd786a8294532a80d5c35
- `c5a6530c:experiments/D73_drift_margin/results/drift.json` f2201a4896d3c0e84f08a9e9a5d5ff96546f896d45c409325cfefa221db97daa
- `c5a6530c:experiments/D73_drift_margin/results/margins.json` 282b1ad407173e5d4de6c581db69fdb98366cdcbc217e941ba23d2d85d3b9798
- `experiments/D73_drift_margin/results/start_correction.json` 54d73798202adf255dbd3b1b64777cf8776f99329b758aa1188fa2296561bd93
- `experiments/D75_early_release_margin/results/late_stop.json` 524d56181757258624c8ae9eef7405f42228f9cd2742ad6b207fa95261a93823
- `experiments/D76_before_the_scored_choice/results/second_reading.json` 4837864ed350c8a753ea05f8283ca01bf51136526e8c6e9b4e00f288a98f0e6a
- the report itself: de551361e2a82c81651e812945678b8e42d1f1b973ad5e626ddaf868aa2f0bc9
