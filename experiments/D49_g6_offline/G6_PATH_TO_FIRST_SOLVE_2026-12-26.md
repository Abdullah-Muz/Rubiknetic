# G6: everything between here and the first solve, in order

> **Newer state (2027-01-01):** `experiments/D69_g6_after_round4/G6_STATE_2027-01-01.md`. The times below are still the ones it uses. Corrected here: the last looks at steps 1, 3 and 5 were made on 2026-12-26; step 4 is written on a branch of its own.

2026-12-26 (second state of the day), decision log up to P-264. `PROPOSAL`; starts nothing and answers nothing for the user. Replaces the table of `G6_READY_LIST_2026-12-24.md`. "Hours" are working hours of ours or machine hours; *guess* = nothing measured behind it. **First solve** = the first practice solve. The machine checks (step 14) already let the arms solve one cube completely; they count for nothing.

## A. Free of G4 and G5: can be done now

| # | What | Written? | Run | User's word | Time |
|---|---|---|---|---|---|
| 1 | Run B: two more stored plans in the guard ([card](G6_RUN_B_CARD_2026-12-26.md)) | yes; read three times, ready from `679dfc3c` (`docs/REVIEW_G6_WINDOW_AND_MEMORY_HALT.md`) | yes | **yes** | 29 to 42 machine minutes. Less important than step 3 |
| 2 | Rows in the log for G-32 (time mark) and G-9 (retries); texts are ready (`V31_CODE_STATUS.md`) | yes | no | they go ahead under P-214; the user may object | 1 h |
| 3 | **Two long made-up plans, compiled in the guard, their gaps measured, one made again outside** ([page and run card](G6_LONG_PLANS_2026-12-26.md)). The largest unknown: does a plan of 20 turns compile at all, how long, is it stopped by the limit of 400 or by a jump in arm A's joints. If one fails, **S1 (step 13) is failed too** | **yes;** read three times, ready from `679dfc3c` (`docs/REVIEW_G6_WINDOW_AND_MEMORY_HALT.md`) | yes | **yes** | 2 to 4.5 machine hours expected, 20 by all limits; can be spread over evenings |
| 4 | **The reading at the end of a solve.** The plan says the cube is seen at the start and at the end; only the start is built | **written** on the branch `g6-end-reading` (`945618c0`), read once at `14f27ff4`; the changes after that are not read, and no tour calls it yet | no | how it counts is a question to the user | 1 to 2 days (*guess*) |
| 5 | The halt of the compiler's process when memory is short, joined to the runner's own memory record ([page, section 7](G6_COMPILER_GUARD_2026-12-24.md)) | **yes** (2026-12-26); read, may stay (`docs/REVIEW_G6_WINDOW_AND_MEMORY_HALT.md`) | no | no | done |
| 6 | Worker and runner as real processes: one case failed (P-229), repaired, **the repeat was refused** | yes | a short test | **yes**, the refusal needs his word | half an hour |

## B. Waits for G4

| # | What | Written? | Run | User's word | Time |
|---|---|---|---|---|---|
| 7 | G4: freeze, five planned-fault tours, scored run, sign-off (aiming step 3 and practice round 4 are done: P-271, P-289; the words are fixed: P-303) | by G4 | yes | **several** | **no honest date** |
| 8 | G4's limits and scope words in every verdict of G6 (open item in `PLANNED`) | place prepared, words missing | no | no | half a day after the sign-off |
| 9 | If the robot or its joint ranges change for G4: step 3 again, and runs A and B too, because the program files are then others | – | yes | yes | as before |

## C. Waits for G5

| # | What | Written? | Run | User's word | Time |
|---|---|---|---|---|---|
| 10 | Calibration and reader on pictures of moved camera setups (R6, P-254), then the real pictures of the robot scene. The reader's settings are fixed after that | by G5; R6 prepared and allowed | yes | R6: given; further ones: **yes** | R6 30 to 45 minutes for the pictures; the rest **no date** |
| 11 | The pausing tour: one proof tour that a pause changes nothing | written, switched off | yes | **yes** | 2.3 machine hours; then 1 to 2 weeks into the final tour program (*guess*; that part waits for G4's freeze) |

## D. Joining, and the runs before the first solve

| # | What | Written? | Run | User's word | Time | Waits for |
|---|---|---|---|---|---|---|
| 12 | Merge G4, G6, G5; connect the six parts in `g6_camera_g5.py`; put the files of D59, D61, `perception`, the compiler's start file and list on the pinned list; tests of the leaks again with the real parts | stand-ins and one part each are there; the connection is **missing** | short tests | merging before G4's sign-off: **yes** | 2 to 4 days with reviews (*guess*) | 7, 10, 11 |
| 13 | S1: compile twelve plans, two of them long, and measure the gaps | yes | yes | **yes** | 5 to 12 machine hours; 1.5 to 3 hours less if the two long ones of step 3 are taken over (only if no program file changed) | 7 |
| 14 | Machine checks: one short solve three times (with the log, without, with a pause), seed 52010. Then restarts are switched on | yes, list builder too | yes | **yes** | 10 to 19 machine hours | 12, 13 |
| 15 | Last independent look at the whole code; repairs | – | no | no | 1 to 2 days (*guess*) | 14 |
| 16 | **The first practice solve** (list S1: three short solves and two repeats) | list builder: yes | yes | **yes, to exactly this list** | 3.3 to 6.2 machine hours for the first; 16 to 31 for the list | 15 |

**After that:** all practice solves together 32 to 62 hours, the go rule, the freeze, then the counted solves (236 to 448 hours). Plan: draft v3.1, sections 6.1 and 10.

## E. In short

- **Our own open work that waits for nobody:** steps 1 to 6, about 2 to 3 working days and 3 to 5 machine hours.
- **Step 3 first:** a "no" there means days of work on a search of G6's own. G4 does not wait for it; G6 can change the limit in its own process.
- **Then G6 stands still** until G4 is signed off and G5's reader and pausing tour are there. No honest date for either.
- **From there to the first solve:** about 1 to 2 weeks of work and 15 to 31 machine hours before it (steps 13 and 14).
- **Questions to the user, in this order:** the two long plans when their program is read; run B with two plans; the repeat of the refused test; how the reading at the end counts (section F). Later: merging early, S1, the machine checks, the practice list.

## F. The reading at the end: what I chose to begin with, and why

Of the missing pieces that need neither a run nor a decision **to begin**, this is the largest that is G6's own: without it the sentence "cameras read the cube at the start and at the end" (draft §3.5) has nothing behind it. The program for the long plans came next and is written. Design and first part: `G6_END_READING_2026-12-26.md`.
