# G6: what is needed before the first practice solve

2026-12-24. `PROPOSAL`; starts nothing and answers nothing for the user. Times are estimates; *guess* = nothing measured behind it. Machine hours: quiet laptop to 1.9 times slower.

| # | What | Who | Estimate | Blocked by |
|---|---|---|---|---|
| 1 | Accept round 3, choose way I or way II for G4 ([page](https://github.com/Abdullah-Muz/Rubiknetic/blob/g7-stranger-test/docs/G4_DECISIONS_AFTER_PR3.md)) | user | – | the choice waits for the straight-cube test |
| 2 | G4: last fault and drop tests, freeze, scored run, sign-off. V3-12 before the freeze | G4, then user | **way I 1 to 2 weeks, way II 3 to 5 weeks** (*guess*) | 1 |
| 3 | Rows on `main`: G-32, G-9 and the decisions already taken ([texts](V31_CODE_STATUS.md)) | we | 1 h | 1 (`main` is closed until then) |
| 4 | Four answers: beside the other project, compile caps (P), scramble on stickers, second start after an outside crash ([page](G6_DECISIONS_FOR_USER_2026-12-24.md)) | user | – | nothing; best soon after 2 |
| 5 | G5: a tour that pauses, takes its plan in the middle and gives the cube back in the start grasp (W-14, W-6, W-15); reader on our branch | G5 | **1 to 2 weeks** (*guess*), of it 7 to 9 machine hours | 2: it changes files that G4 freezes |
| 6 | Merge G4, G6 and G5 in this order, connect the six parts. **The first, the guarded process, is built and reviewed** ([page](G6_GUARDED_PROCESS_2026-12-24.md)) and fits the runner and the way into the compiler; it waits for G5's program files. Still to build: a second guarded process for the compiler, which needs MuJoCo; list builder for practice solves with cameras; G4's scope words in the verdicts ([design, section 7](G6_CAMERA_ROUTE_RUNNER_DESIGN.md)) | we | 2 to 4 days with reviews (*guess*) | 2 and 5; the compiler's process needs a free machine for trying MuJoCo |
| 7 | Fix the solver's limits and choice O, first or cheapest solution ([section 6](G6_OPEN_CHOICES_LISTS_2026-12-24.md)) | we; O after G4's failure rate | 1 h; O if built: 1 day | 2 for O |
| 8 | Compile twelve plans (S1), two of them long: cost, search limit and joint jumps of long plans | we; the user's yes to this run | 5 to 12 machine hours | 2, 4 |
| 9 | Machine checks, seed 52010, the same short solve three times: with pose log, without, with a pause. Then `RESUME_ENABLED` | we; the user's yes to this run | **10 to 19 machine hours**, more if they show a fault | 3, 5, 6 |
| 10 | Independent review of the final code, repairs | we | 1 to 2 days (*guess*) | 6, 7, 9 |
| 11 | The user's yes to exactly the first practice list; then it starts | user | – | 10 |

**In all** (`INFERENCE`): about 3 to 6 weeks on way I, 5 to 9 on way II, nearly all of it G4 and G5. Our own part is about one to two weeks, much of it beside theirs.

- **Can be done now, without anybody:** the solver's limits of 7.
- **G5 need not be passed for practice,** only its parts must work (`INFERENCE` from the programs: they ask for G5's sign-off when the counted lists are built). If the camera code changes afterwards, a new practice set follows.
- **Largest unknown:** whether plans of about 95 operations compile at all. Step 8 is the first answer; every plan compiled so far has six turns, about 28 operations.
- **What comes after:** seven practice solves (32 to 62 hours), the go rule, the freeze, the counted solves: [draft v3.1, sections 6.1 and 10](PHASE_6_G6_PREREGISTRATION_DRAFT_v3_1.md).
