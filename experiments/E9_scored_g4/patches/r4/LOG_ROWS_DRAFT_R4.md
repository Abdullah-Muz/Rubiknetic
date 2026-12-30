# Draft rows for the decision log (not entered; number, date and status are for whoever keeps the log)

Needed before step 3 of `../APPLY_ORDER_R4.md` (P-278, point 6), after a second reader's yes and after the development plans have been measured again:

> | P-NNN | **G4 gap check: new checksum of the measuring programs, `ebe5449afab9fa8666f9ffb78af1149e3696cac8f432fd0e1b02efde121ed961` (replaces the one of P-274; before any scored plan exists).** Reason: since P-288 the robot takes the cube with arm A's hand turned a little before every half turn, and the old programs measured the planned pose only. New: the turned target and all paths after it, with cube and arm B where the robot then sends them; the word "out of reach"; a result without the plan's own angles, with a missing path, a value that is no number or other planner files is refused. The rule of P-278 is unchanged. Tried: <the 28 development plans without the angle: every value as before; with it, and round 4's ten plans: ...>. Reader: <commit> | <status> |

With the freeze commit (P-187 #16 a and P-188 T-split were decisions of the user, so he should be told): the line on the test processes in `experiments/D64_scored_plan_checks/NEXT_STEPS.md`, with **six** instead of five: PLANS as there, and OFFLINE for three files that prove that nothing in them loads MuJoCo (D36 reports, D45 injection), which cannot hold in one process with files that load it.

No rows are drafted for the questions in `FREEZE_READINESS_R4.md`: they need the user's answers first.
