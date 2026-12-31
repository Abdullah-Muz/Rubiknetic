# G6: what is needed before the first practice solve

**The table below is of 2026-12-24. The current list, in order and with hours: [`G6_PATH_TO_FIRST_SOLVE_2026-12-26.md`](G6_PATH_TO_FIRST_SOLVE_2026-12-26.md).**

State: evening of 2026-12-24, decision log up to P-240. `PROPOSAL`; starts nothing and answers nothing for the user. *Guess* = nothing measured behind it. Machine hours: quiet laptop to 1.9 times slower.

| # | What | Who | Estimate | Blocked by |
|---|---|---|---|---|
| 1 | G4's way. Round 3 is accepted (P-223). The user chose the first step of the repair, pressing the cube straight (P-234). Its expected gain was then corrected downwards (P-238), so **it has not started; the user decides again** | user | – | the user's answer |
| 2 | G4: repair or not, last fault and drop tests, freeze, scored run, sign-off | G4, then user | **no honest date before 1**; without a repair 1 to 2 weeks (*guess*) | 1 |
| 3 | Rows in the log: G-32, G-9 and the decisions already taken ([texts](V31_CODE_STATUS.md)) | we | 1 h | nothing: `main` is open again |
| 4 | Four answers: beside the other project, compile caps (P), scramble on stickers, second start after an outside crash ([page](G6_DECISIONS_FOR_USER_2026-12-24.md)) | user | – | nothing; best soon after 2 |
| 5a | G5's reader: **the first calibration test was not passed (R1, P-237): the calibration was good, but our own check refused it.** The second test was not run, because that check becomes blind with more poses (P-240). A new version of the check comes first | G5 | **no date**; new pictures need the user's yes | the new check |
| 5b | G5's pausing tour: written, switched off; one proof tour is missing | G5; the user's yes | 2.3 machine hours for the proof tour; the rest 1 to 2 weeks (*guess*) | proof tour: the user's yes; the rest: 2 |
| 6 | Merge G4, G6, G5 in this order and connect the six parts ([design, section 7](G6_CAMERA_ROUTE_RUNNER_DESIGN.md)). The guarded process for reader, solver and planner is built, not connected ([page](G6_GUARDED_PROCESS_2026-12-24.md)). The one for the compiler is built and reviewed; the real compiler loads in it with the same numbers as outside, one stored plan came out the same to the last digit ([page](G6_COMPILER_GUARD_2026-12-24.md)). Missing: G4's scope words | we | 2 to 4 days with reviews (*guess*) | 2, 5a, 5b |
| 7 | Solver's limits; choice O, first or cheapest solution ([section 6](G6_OPEN_CHOICES_LISTS_2026-12-24.md)) | we | 1 h; O if built: 1 day | O: G4's failure rate |
| 8 | Compile twelve plans (S1), two of them long; **then measure their gaps with the corrected method** (below) | we; the user's yes to this run | 5 to 12 machine hours | 2, 4 |
| 9 | Machine checks, seed 52010, the same short solve three times. Before `RESUME_ENABLED`: worker and runner as real processes. Case (f) failed (P-229) and is repaired, **but its repeat was refused, so this is still unproven** | we; the user's yes to this run | **10 to 19 machine hours** | 3, 5, 6 |
| 10 | Independent review of the final code, repairs | we | 1 to 2 days (*guess*) | 6 to 9 |
| 11 | The user's yes to exactly the first practice list; then it starts | user | – | 10 |

**In all: no date.** G4's way and G5's calibration are both open. Our own part stays about one to two weeks.

## The planner's gaps (P-239)

- `FACT`: G6 uses the same `reach.json`, `graph.json` and `reach.py` as G4 (pinned, same SHA-256), and G4's compiler. **So the fault holds for G6's plans too, long ones included.** None of them exists, so none was measured.
- **Which way to go (the planner) is not affected:** it counts handoffs and carries and uses only "touches or not"; collisions are found. **The compiler is affected:** its limits of 15 mm (transits), 10 mm (carries) and 10 mm to the stand use gaps that can be too large.
- **What rests on it in G6:** the words "carry gate 10 mm" (draft v2, planner and compiler; v3.1 §4.2 takes them over; G-19 in P-215; the notes written into every plan) and the condition that all twelve plans of S1 compile. They are true only "as the compiler measured them". **No verdict, no scorer and not the go rule reads a gap**; they judge contacts.
- `INFERENCE`: with the one-layer grip 3 of 221 measured transits lie below 15 mm (10.3 mm to the table). A long plan has about 27 transits, so about one long plan in three may hold such a place. None touched.
- **Check and rule are written** ([proposal](GAP_RULE_PROPOSAL_2026-12-24.md)): `gap_check.py` gives round 3's numbers again exactly. Rule for G6: every plan is measured and reported, none is replaced because of a gap, because that would favour easy cubes. It is not in force; G4's rule comes with its freeze.

## What can be prepared now (needs neither G4's way nor G5's calibration)

| | What | Effort | Limit |
|---|---|---|---|
| 1 | The rows of item 3 | 1 h | rows for the user's own questions wait for his answers |
| 2 | Gap rule and gap check for G6's plans, and the wording above | **done, not reviewed** | its row waits for a yes |
| 3 | List builder for practice solves with cameras (`g6_practice_camera_list.py` in D53) | **done, not reviewed** | writes nothing before the camera route is connected, G4 is signed off and the user's row is there. Found: the cap of 20 hours for list P is too small with cameras ([choice R](G6_OPEN_CHOICES_LISTS_2026-12-24.md)) |
| 4 | Guarded process for the compiler | **loading done 2026-12-26** ([results](G6_COMPILER_START_RESULTS_2026-12-26.md)) | **run A: SAME** ([results](G6_RUN_A_RESULTS_2026-12-26.md)). Next: two more plans whose search goes back ([run B](G6_RUN_B_CARD_2026-12-26.md)); needs a short look and a yes |
| 5 | Compile two long made-up plans: does it work at all, how long, how large are the gaps? **The largest unknown:** every compiled plan so far has six turns | **program written 2026-12-26** ([page](G6_LONG_PLANS_2026-12-26.md)); 2 to 4.5 machine hours, 20 by all limits | read once, changed; needs a short look and a yes |

**What comes after practice:** seven solves (32 to 62 hours), the go rule, the freeze, the counted solves: [draft v3.1, sections 6.1 and 10](PHASE_6_G6_PREREGISTRATION_DRAFT_v3_1.md). G5 need not be passed for practice, only its parts must work (`INFERENCE` from the programs).
