# G6: MuJoCo and the plan compiler in the guarded process, results of 2026-12-26

UNSCORED; development. Allowed by P-253: the tiny test once outside and once inside the guard, and, because it worked, one second real start. Code of both runs: `a84df37e`. No plan, no simulation step, no picture. **Both worked. The second start is used up; none was repeated.**

| Run | Began (UTC) | Exit code | Result file says |
|---|---|---|---|
| **1. Tiny made-up model** | 07:01:54 | 0 | `SAME`: same numbers inside as outside, to the last digit |
| **2. Real start of the compiler** | 07:02:33 | 0 | `LOADED, same numbers as outside`, largest difference 0.0 |
| Earlier: first real start, 2026-12-25 | | 21 | `DID NOT LOAD`: a file of ours was missing on the list (P-250) |

## 1. Tiny test (`results/g6_mujoco_tiny_20261226T070154Z.json`)

- `FACT`: outside 0.5 s and 61 MB, inside 1.6 s and 122 MB. Nothing differs: posture, Jacobian, 13 hashes over each finished model, all contacts and the distance. The answer after "ready" is the same as before it.
- `FACT`: six kinds of pairs met: mesh and mesh, mesh and box, mesh and plane, box and box, cylinder and box (the five that were asked for), and cylinder and mesh. So the answer is not empty.
- `FACT`: outside, too, threads were off and the timer said 0. So this shows what the guard does to the numbers, not what these two switches do.

## 2. Second real start (`results/g6_compiler_start_20261226T070233Z.json`)

- `FACT`: before it began, the walk over the source found nothing missing, and the rehearsal loaded all programs and opened all 32 meshes.
- `FACT`: compiler, planner, tables and robot model loaded in the guard in 6.6 s with at most 528 MB (limits 300 s and 1,500 MB). After files and clock were closed, it answered the one question: collisions of a fixed posture and the stand's check. All eight numbers are those of the load outside on 2026-12-25.
- `FACT`: those numbers were made outside with MuJoCo's own timer. So the timer that always says 0 does not change them.
- `INFERENCE`: the clock, `gettid`, the timer called from C and the reading of the real meshes live with the guard. Each of them would have ended the process.
- `INFERENCE`: it was quicker than expected (half a minute) because MuJoCo keeps finished meshes between models; the load outside emptied that store each time.
- The negative number in the answer (`arm_arm`, -1.5 mm) means nothing: the posture is not one of a plan, it was chosen only to have something to ask.

## 3. What this does not show

- **No plan was compiled in the guard.** Its search asks many more postures. Whether a plan comes out the same as outside is open.
- How long and with how much memory a plan compiles inside.
- Halting the compiler's process when memory gets short is not built.
- Nothing is connected; all switches are off.

## 4. Next step (`PROPOSAL`, not run, not allowed yet): one known plan inside the guard

**Question:** does the compiler in the guard make the same plan, number by number, as the stored one of round 3?

1. **To write first,** about half a day with a review: a start program that hands the planning result of one stored plan to the guarded compiler and compares operations, steps, cost and search with the stored plan. The switch `READING_COMPILE_ENABLED` stays off; it would be on only inside this one process, by a start file of its own. Outcomes and codes are fixed beforehand.
2. **Run A: one plan,** `seq_528164` (25 operations, the quickest of round 3). `FACT`: it took 15 minutes in round 3, with three compiled side by side and the same MuJoCo version. Proposed limits: 60 minutes, 1,500 MB.
3. **Run B, only if A is the same:** the other nine, one after the other. `FACT`: 15 to 28 minutes each in round 3, together about 3.2 hours.
4. **Needs:** the user's yes to A, and to B; no other simulation of this project beside it.

If A differs, B is not run: the cause comes first. After B the compiler's process can be connected, together with G5's parts.
