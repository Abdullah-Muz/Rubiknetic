# Second reader: programs for aiming, step 3 (`73c70220`)

2026-12-26. DEVELOPMENT; UNSCORED; P-260. Judged from the code and own tries with played-back tours and made-up twists. No simulation, plan, trial or tour was started; no sealed file was opened.

AGREED 9e115d59e93ac4ce

This holds for exactly these program files, for the steps trial, plans and tours, **on two conditions for the run:**
1. **Nothing in `experiments/D62_g4_repairs` or `D61_g6_long_plans` of the worktree is changed from the start of a step to its end,** and the branch is not switched there (finding A).
2. **The four readings in section 1 are written into the decision log and told to the user before the first tour.** None needs a new yes.

`FACT` unless marked.

## Findings by weight

**A. MEDIUM: a program changed during the run is not noticed.** The checksum is asked for once, when a command starts. Each flight and each reading then loads the files as they are at that moment, up to 28 hours later (tried: the launcher never asks again). The fixed file is compared with the commit only at the start as well. A plan or angle that does not fit the fixed file is refused by every flight, and a changed fixed file is found after the flight (tried).
*No change of the code is asked for,* because the condition above closes it and every stop asks again. *Evidence afterwards:* the checksum before the start, at every restart and right after the end must be the same; write all of them down.

**B. LOW: "the same place" is not exact for carries.** The page excuses a fault if the copy shows the same at the same place. The program does not look at which carry of the tour it was. It matters only if main line **and** copy both lose the cube in different carries; then a STOP would be missed. *Watch:* if a report ever names a carry fault, look at it by hand.

**C. LOW: other codes.** A flight that ends with code 1 (a plan the page does not cover, or a refusal deep in the robot program) leaves no `BROKEN` mark; the same command would start it again and lose a few minutes. The run card says "report it", which is right.

**D. LOW: the window.** If it is closed, the launcher may end with an error text instead of code 3, because it can no longer print (`INFERENCE`). Flight, copy and hours are settled before that.

## 1. Section 9: only more exact?

Sections 1 to 8 are word for word those of `af02e2ed` (compared; only the heading of section 9 differs). The rule in `aim_next_numbers_v2.py` is unchanged since then.

| Point | My reading |
|---|---|
| **1. other G4 limits of a counted turn, broken only with the angle: STOP** | **It adds a reason to stop that the approved table does not name.** It is stricter, it is step 2's rule, and the page says that the false alarm is the only softening against step 2. It can never help the good word. **No new yes needed, but the user should be told.** In step 2 none of 13 turns did it |
| **2. a jam or slipping fingers in a turn: STOP unless the copy ends alike** | the same: stricter, not in the table. No new yes, to be told |
| **3. the numbers are also the start value of chance, and are admitted in the running process** | follows from "numbers used directly" in the approval. No new yes. See section 2 |
| **4. "the cube was held"** | a strict and fair reading: one written instant (5 ms) without one of the two pads is enough for a STOP (tried). It can turn a harmless alarm into a STOP, never the other way round |
| 5, 6, 7, 8, 11, 12, 13 | only more exact |
| 9. sleep and waiting are not counted | fits "48 hours of computing", as the user was asked |
| 10. seconds from the plan | only for the check after the third tour; the author's test on 16 old tours passes |

## 2. Admitting the numbers

- **What the guard is for:** the robot program accepts only two development blocks; scored numbers get in only through G4's runner. So nobody can fly a scored tour by mistake.
- **This purpose is kept.** Admitted are 887101 to 887199 and nothing else. Tried: G4's scored block, the G2 and G3 blocks, held-out ones, G6's block and the neighbours 887100 and 887200 stay closed. The way for scored numbers is not touched.
- The admission lives only in the running process, the file is unchanged.
- **The robot is that of round 3 plus the aim:** the frozen text with nine lines added; every flight compares the loaded files, inputs and versions with round 3's. Compiler settings are those of round 3's script (k 8 without 5, 6, 8; same tag; 10 mm).

## 3. Flight, copies, saving

- Main line and copy begin after `T1`, before `R1`. The state is checked by a checksum before the copy, at its start and after its end; a difference is a STOP.
- The copy is a process of its own with its own memory and chance; the main line waits.
- **Swapped?** Four pairs with eight different made-up twists came out with the right partners and sides; two copies exchanged by hand are found.
- **Lost?** A flight counts as finished only when its last file is there; it is read back first.
- **Too early?** The check, the look and errors print kinds and places only. The report refuses while a tour is missing or a STOP is open.

## 4. Words, stops, launcher

- **Words and look:** an own version gave the same in 400 made-up results; all five words came up. A missing number never gave the good word.
- **After three tours:** right, with lost starts counted among the hours but not in the speed.
- **A STOP in tour two** ends everything; nothing further is flown or read; the next start is refused.
- **Third interruption, second start, closed window, kill, 48 hours, sleep, memory:** covered by the author's tests with real processes; all pass here.

## 5. Trial, plans, tours

Plans are made once, checked by round 3's gate, and written with angles, seconds, gaps and checksums into one file. The step `tours` starts only if that file has the named checksum and lies on the branch, with all ten plans, exactly as on disk.

## 6. Run card

It can be followed without seeing a value early. Everything it allows to look at holds names, times and kinds. Two sentences would help: condition 1 above, and "write the checksum down before, at every restart and after the end".

## Tests

| | Result |
|---|---|
| mine, `docs/review_aim_v3_2026-12-26/test_own_faults.py` | 20 passed (two of them show finding A, one finding B) |
| author's `test_d62_aim3_launch.py` | 49 passed |
| author's `test_d62_aim3.py` | 51 passed, in two parts |
| dry run of the trial | 503 files, inputs, tour program loaded without a step; missing was only this page |

## Not checked

The simulation itself: a whole tour with a turned hand, a copy of the real process, real memory and time. The compiler and the gap check inside these programs (read, not run). The chance of a false alarm in the report (the author's test compares it with the published value). The trial flies without an angle, so **the first tour is the first real flight of the main line.**
