# Independent review of G6 since `c171a31d` (`c171a31d..2fc5daaf`)

2026-12-24. UNSCORED; nothing here is in force. The reviewer did not write this code. No simulation, no real compile, MuJoCo blocked; nothing was repaired.
Cases: `../D53_g6_s1_tools/test_d53_review_since_c171a31d.py`. The commit after `c8cda243` only adds two row templates.
PR3 is unscored; its mechanical PASS rests on the crash exception V8 and is not yet accepted by the user.

**Verdict: nothing can start, and I found no way to drop a hard solve on the camera route.** A1 and B1 are answered. B3 is answered, but opens a new gap (F2). F1 and F2 should be repaired before the first practice solve; F5 should be settled before the rows for P and Q go to the user.

## Findings

| No. | Severity | Finding | Case | Repair (`PROPOSAL`) |
|---|---|---|---|---|
| **F1** | Medium | `FACT`: the three sign-off checks are not alike when the row itself is changed. Builder and freeze pin read only the present commit. The launcher `s1_compile.sh` tries the present commit and then `main`. If the present commit has changed the row and `main` still holds the old one, the launcher says signed off. This contradicts the rule "any change, and every check refuses". The fallback is older than this range | `test_F1_…` | the launcher reads the present commit only |
| **F2** | Medium | `FACT`: a camera practice solve counts as short because its draw is of the kind `random_moves`; the length of the draw is not looked at. A one-turn scramble counts as one of the six short solves. Before this range such a solve counted as "between". Neither the go rule nor the announcement checks the length; for compiled plans `s1p2_preflight.py` does | `test_F2_…` | short only if the draw's length is 10 |
| **F5** | Medium, text | **Choice P:** "by the clock" is not defined. In round 3 the plans took 3.4 h added up, but the batch 8.0 h by the clock (28,954 s, several at a time), probably because the laptop slept. By the batch clock, ten six-turn plans would use two thirds of the 12 h for S1. **Choice Q:** the row says that the next solutions are tried "before any counted solve". The text above it means that the code is built before, and then also serves the counted solves. As written, the row can be read both ways | read | P: the sum of the plans' own times, without sleep and logged pauses. Q: say whether a counted solve gets the further tries |
| **F3** | Low | `compile_from_reading` checks names, not values. A scramble as `solver.status`, `direction`, `used`, `reason` or `read_state`, and wrong `cost`, `counts` or `unrun_edges`, are accepted; so is a field given twice. `FACT`: none of this reaches the compiler or its result | `test_F3_…` | closed lists; refuse bytes that are not in the fixed form |
| **F4** | Low | The switch `READING_COMPILE_ENABLED = False` refuses only while no compiler is loaded. After the first way in has run in the same process, the second one compiles. Today nothing calls it, and the camera route stops earlier | `test_F4_…` | ask the switch first; let tests set it |
| **F6** | Low | Odd characters: Python accepts non-Latin digits in number and date, the shell does not. A second sign-off row with a non-breaking space is seen by Python only | `test_F6_…` | `[0-9]` instead of `\d` |
| **F7** | Low | Design page, section 8: the worst stored plan needed 17 extra tries for 28 operations (45 tries), not for 25. For 95 operations that is about 153, not 160. The conclusion stays | recomputed | correct the number |

## The questions

**1. Sign-off.** `FACT`: the agreed row, read from `acacdb5f` itself, passes all three checks. More than 600 versions with one character dropped, changed or in the other case are refused by all three, as are the row given twice and a number used twice. Later rows only warn. Not alike: F1 and F6.
The rule has a price, which the documents state: a row "G4 sign-off withdrawn" written later has no effect except a warning.

**2. The kind of the draw.** It is asked after the run, on the runner's side. `FACT`: the request has five fixed fields without it, the solver limits are the same for all solves, and no file that talks to reader or planner uses it. The worker process does hold the scramble, because it paints the cube; reader and planner are to get only bytes, in a process that is not built yet. Gap: F2.

**3. Solved start, limits, pinned list.** `start_read_as_solved` is used only for the start, in both checks. The limits 10,000,000 and 12,000,000 stand only in the study, in a test and in documents, always as proposals. `reading_solver.py` is on the pinned list.

**4. `compile_from_reading`.** `FACT`: ten telling names were refused at six places in the record, and in a step of the plan. A record made from another reading, another hold, start grasp or edge set, or other steps than the frozen planner makes is refused. The scramble cannot influence what is compiled: only the solution does, and the steps must be those the frozen planner makes for it. The first way in is unchanged; its tests pass. Renamed values: F3.

**5. The stops.** `FACT`: all 14, and the older `no_solution`, run through runner, both checks and verdict: each is a failed solve with the same reason everywhere.

**6. P and Q.** `FACT`, recomputed from the four stored summaries: 24.2, 31.3, 32.2 and 44.9 seconds for each operation; 128 of 128 plans compiled; the table of hours; at most 2.3 % and about 9 % failures, 2.7 of 30. All agree, except F7.
- **P** is fair: a slow machine must not cost solves. The 60 h are inside the stage caps only with cameras; without cameras they come on top.
- **Q** is fair and hard on the robot. **It cannot drop a hard solve on the camera route:** a plan that does not compile fails, stays in N and is not repeated. `FACT`: the same holds for an error of our own program after the reading, a memory error included. **On the route with compiled plans it can:** up to five other draws may replace one that does not compile. That is disclosed and limited to 5 %, but "k of N random cubes" is then not strictly true, as the text says itself.

**7. Nothing can start.** `FACT`: exactly four items of `PLANNED` are open (camera route, G4 words, G-32, G-9). `REAL_EXECUTION_ENABLED`, `RESUME_ENABLED` and `READING_COMPILE_ENABLED` are False, and all six parts of G5 refuse.

## Tests, exact counts

Mine: 91 passed, 14 strict expected failures (F1 one, F2 one, F3 nine, F4 one, F6 two). The author's, for the changed parts: 429 passed, 12 expected failures, 3 skipped. One process at a time, `nice -n 15`.

## Not checked

`test_d49_camera_processes.py` and `test_d49_review_v31_code.py` (forbidden), the solver study itself (not run again), G6 test files outside the changed parts, a real compile, the guarded process, the cost numbers of choice O, the merge order.
