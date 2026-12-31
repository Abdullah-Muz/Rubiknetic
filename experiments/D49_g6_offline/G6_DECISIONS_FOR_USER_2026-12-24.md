# G6: what is still open for you

2026-12-24. Nothing here starts a run, and **nothing needs an answer today.** "Only you": your general approval (P-214) is not enough. For the others my recommendation counts unless you object.

| Needed | Question | My recommendation | If nothing is decided | Only you? |
|---|---|---|---|---|
| **After round 3, before G4 is frozen** | G4 stores the cube's state as labels, not as positions. Is one honest sentence about it enough? (V3-12) | Yes; G6 saves the positions itself | The freeze waits | no |
| **Only if round 3 fails** | What does G6 do then? (V3-11) | Nothing runs; first decide what G4 may still claim | Nothing runs | **yes** |
| **Before the first G6 plans are computed, after G4** | May G6 run beside your other project, up to 489 hours for the counted solves and about 100 for preparation? (question 8b; V3-3, V3-5, V3-7) | Yes, later; you get a new estimate from measured times | G6 waits until the other project is not running | **yes** |
| | How long may the computer work on the robot plans? The old limits of 9 and 40 hours are too small for a slow machine (P) | 12 hours for the first test plans, 60 for the counted ones (the times of all plans added up), then a fixed formula. Only 3 hours more in all: the 489 hours contain the 60 already | At the speed of round 3 the 40 plans need 43 hours; we would have to ask you in the middle of the work | **yes** |
| | Is the scramble shown by coloured stickers and read by cameras, while the clock stands still for planning? (question 4; V3-1) | Yes; every claim says so | Only the version without cameras is left; it can never pass G6 | **yes** |
| **Before the first practice solve** | May a solve start again once after a crash that provably came from outside? (question 6; V3-14, V3-17) | Yes; every other crash counts as a failure | Every interrupted solve counts as failed | **yes** |
| | The same question, two details: (a) Memory runs out and the system ends the program that plans the arm movements, not the simulation. Is that an outside crash too, with one new start? (added 2026-12-26; question 6) | No; it counts as a failure. That is stricter, and it should be rare | It counts as a failure | **yes** |
| | (b) A crash is our own fault if we used more than 1.5 times the planned memory. Do simulation and planning program count together? (added 2026-12-26; question 6) | Yes; both are ours | They count together | **yes** |
| | What happens to a solve that hangs? (G-32) | It is only marked; a person may end it after 19 h (short) or 37 h (long), and it then counts as failed | No practice solve can start | no |
| | How often may a gripper try again in one solve? (G-9) | 3 times, as in G4 | No practice solve can start | no |
| | Seven practice solves with a fixed limit on failures before the long solves, and a stop if the first ten long ones all fail? (V3-4) | Yes to both | The programs do it, but it is not on record | no |
| | Time limit for the machine checks? The plan names none | 25 hours | The program uses 25 hours | no |
| | Do you approve these seeds and exactly this run? (machine checks: 52010; then each practice list) | Yes, once the final code is checked | That run cannot start | **yes, each time** |
| | What if no robot plan can be computed for a cube that was read? (Q) | The solve counts as failed; no other cube takes its place | The same: the programs do it already | no |
| **Before the counted solves are frozen** | Is G5 passed? | If it is, write: "G5 SIGNED OFF: PASS" | The program refuses to build the lists | **yes** |
| | How many counted solves (V3-9), and the other values of the two lists? One row of yours, see below | 10 short, 30 long. Another number than 30 must be said before the first practice solve, because the code depends on it | The lists cannot be built | **yes** |
| | Does only a solve that passed at its first attempt count for the main goal? (V3-6) | Yes; the others are shown beside it | The programs do it, but it is not on record | no |
| | If the solve chosen for the repeat run has no record, may the next one that has a record be repeated? (V3-8) | Yes | After an early stop, about two repeat runs in three would give no final result | **yes** |
| **Before each counted run** | Do you approve exactly this list? | Yes, after its check | It cannot start | **yes, each time** |
| **Only after a repair** | May another practice set run? | Decide when it happens | No further set | **yes, each time** |

**The nine list values I recommend:** (1) with cameras; (2) 10 and 30 solves; (3) at most 71 and 418 hours; (4) seeds from 52200 and from 52210; (5) names B1, G6S, G6R; (6) in the order of the seeds; (7) a mark after 19 and 37 hours;
(8) 6 GB of free memory; (9) 5 GB of free disk. Names and order must be fixed before any result, because they decide which solve is repeated. The row to copy is in `G6_OPEN_CHOICES_LISTS_2026-12-24.md`, section 1.

**Goes ahead under your general approval, unless you object** (you have not answered on it): the practice solves use the cameras too, and the solver knows only what the cameras saw. Otherwise the camera start would run for the first time in a
counted solve, and the solver would be told how long the scramble is. Details: `G6_OPEN_CHOICES_LISTS_2026-12-24.md`, section 6, K and N.

**Already taken, only to be written into the log:** V3-2, V3-10, V3-13, V3-15, V3-16, V3-18, V3-19, V3-20.

**Compared with the page of open rows for G5 to G7** (`docs/ROWS_AFTER_PR3_G5_G6_G7.md`): the recommendations are the same. Where the two differ on who decides, I follow the stricter one. The eight differences are listed in
`G6_OPEN_CHOICES_LISTS_2026-12-24.md`, section 5. Important for you: that page asks for your own yes only for each **further** practice set; the programs ask for it before **every** run.
