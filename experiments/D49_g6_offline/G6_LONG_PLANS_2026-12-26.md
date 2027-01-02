# G6: do plans for a whole cube compile at all? Two long made-up plans

2026-12-26. UNSCORED; `PROPOSAL`. **Not run, not allowed.** Program: `g6_compile_long.py`. Read independently twice (`00312fa5`, `8a0f205d` on `g4-decision-audit`): ready at `1029538d`. Four small weaknesses are repaired since then; these lines were read, too (section 8). Sections 1 to 5 were written before any run.

## 1. The question

A cube in any state needs up to 20 turns, that is about 95 to 105 operations of the arms. **No plan with more than six turns was ever compiled** (128 of 128 short ones were). A long plan can fail where short ones do not:
- the compiler gives up after **400** tried steps for the whole plan. A short plan needed 25 to 45
- it checks **only at the end** whether arm A's joints run on without a jump. A jump anywhere gives up the whole plan
- the time: 40 to 90 minutes are expected, never measured. In a camera solve the simulation waits that long

## 2. Which two plans, and by which rule

**Draws 880021 and 880020:** the first two of the five long development draws 880020 to 880024, by their numbers. They were fixed for S1 on 2026-12-24 (`s1_compile.sh`), when no long plan had been compiled and nothing was known about how they would go. The shorter one goes first.

| Draw | Turns | Operations | Planned file |
|---|---|---|---|
| 880021 | 19 | 95 | `s0_dryrun/specs/spec_880021.json` |
| 880020 | 20 | 104 | `s0_dryrun/specs/spec_880020.json` |

- `FACT`: draws 880000 to 880999 are entered in `seed_audit.py` as "used, unit tests and probes". They are not reserved, not held out, and never to be used for a counted solve. The arms have never flown them.
- **No replacement.** If one does not compile, that is the answer. The three others (880022 to 880024) are not touched without a new page.
- They are the two long plans of S1. If the program files stay the same until then, S1 need not compile them again.

## 3. What counts as good, without a stored plan to compare with

| # | Check | Who checks | When |
|---|---|---|---|
| 1 | The planner inside the guard finds the same steps as the planned file; otherwise the compiler refuses | planner, compiler | during the compile |
| 2 | The compiler reports no failure: every step has a way, 400 not reached, no jump | compiler | during the compile |
| 3 | The static check of G4, outside the guard: allowed edges, stand limit, arm A's joints, turns as asked. It must agree with the compiler | `check_plans.py` | right after |
| 4 | The plan is whole and genuine: one operation for each step, the steps hang together; the joints really lead to the named grasps (forward kinematics) | `gap_check.py`, questions 1 and 2 | the first part right after, the second with check 5 |
| 5 | **The real gaps along all paths:** nothing touches, nothing nearer than 5 mm with the one-layer grip | `gap_check.py` of this branch (read independently) | step of its own |
| 6 | **The same plan outside the guard,** in the ordinary way, to the last digit. For 880021 only, whatever its outcome was | comparison of run A | step of its own |

**D64 is not part of this run.** Its check knows a few paths more (B's hand rolling back, B leaving, ways round a carry) and was read independently (P-265), but its files still change, and its command wants a list of G4 trials. Its measuring part takes any plan. So it can measure these two plans **afterwards,** when it is final, from the kept files. Until then these paths are open.

**None of the checks is a simulation:** a good plan can still fail when it is flown.

## 4. Outcomes and what follows

**Compile (inside the guard)**

| Code | Outcome | What follows |
|---|---|---|
| 0 | **COMPILED**: checks 1 to 3 and the first part of 4 | gaps are measured; time and memory go into the plan's estimates |
| 51 | **NO PLAN**: the compiler itself ended without a complete plan. The result says why: *limit* (400 used up), *jump* (arm A's joints), *no way* (a step without a posture) | an answer, not an error; no second try |
| 53 | **CHECKS DISAGREE**: the compiler calls the plan complete, the static check refuses it | one of our two programs or a setting is wrong. No answer about long plans yet; cause first, then the kept plan is judged again |
| 42 | NOT FINISHED (time, memory, ended from outside) | says nothing about the question. If it was the time: more than 400 steps' worth was not enough, and that is an answer for camera solves |
| 43 / 44 / 45 | REFUSED / PROGRAM ERROR / dry run or status | as for run A |

**Gaps:** 0 GAPS GOOD (words OK or BELOW); 52 GAPS BAD (touches, or nearer than 5 mm): the compiler has missed something in a long plan; cause first. **54 NOT MEASURED:** our measuring program did not run, or not to the end. **It says nothing about the plan.** The reason stands under `not_measured`; the plan is kept. A second measuring takes about two minutes and needs a new yes.
**Outside:** 0 SAME; 41 DIFFERENT: the guard changes a long plan; cause first, nothing is connected.

**Both plans together**

| Result | What it means | Proposal then |
|---|---|---|
| both COMPILED, gaps good, SAME outside | long solves are not blocked by the compiler. Two of two is little: even if only 22 % of all long plans compiled, this would still happen once in twenty times | go on as planned; time and memory into draft §6 |
| both COMPILED, gaps bad in one or both | the plans exist, but the compiler has missed something. Long solves could touch | cause first; short plans get the same look. No long solve before |
| one COMPILED, one NO PLAN | many long solves would fail before the arms move. No rate follows from two | tell the user. A second solution when the first does not compile (choice O); three to five more draws on a new page |
| both NO PLAN, same reason *limit* | G6's number of steps is too small | G6 raises it in its own process, G4's file unchanged; then both draws again, with a new yes |
| both NO PLAN, same reason *jump* | the search looks at the joints too late | G6 needs a search of its own beside the frozen file: days of work and a review, before stage R |
| both NO PLAN, same reason *no way* | grasps or reach are not enough somewhere | cause by reading. The planner's list of edges is G4's too; another solution of the same cube may avoid the place (choice O) |
| both NO PLAN, two different reasons | several weak points; stage R cannot work as planned | tell the user first; the more frequent reason is not known from two |
| one or both NOT FINISHED by time | even a compile that works is too slow for a camera solve, or something hangs | the log shows whether it was halted; time per step from the other plan. New yes before a longer try |
| one or both CHECKS DISAGREE, or DIFFERENT outside | our own programs contradict each other | nothing follows about long plans; cause first |

**What a failure means for S1.** S1 has to compile the same two draws, and there "all must compile" (draft §4.1; `S1_PASS_RULE`). If one does not compile here, **S1 is already failed before it begins,** and preparation cannot go on as planned. The rule must not be bent afterwards by taking other draws: it needs a repair of G6's compiler, or an open change of the plan by the user before S1.

## 5. Limits, tries, stops

| | |
|---|---|
| Time | **6.5 hours** for each compile, running and processor time alike, halted time not counted. Reason (`FACT`): the slowest plan of round 3 needed 54 s for each tried step; 400 steps then take 6.0 hours. So the answer "limit" can still come. Gaps: 20 minutes for each plan |
| **All limits together** | three compiles of 6.5 hours and two gap checks: **20 hours**. With the longest halts for memory 25 hours. A step that is cut off and begun again adds its own time. **Expected are 2 to 4.5 hours** |
| Memory | 1,500 MB, inside the guard and outside. Expected 530 to 700 MB |
| To begin; halted; ended | as run A: 5,000 MB free in WSL and in Windows; halted below 2,500 MB; ended below 1,000 MB or after 60 minutes of halts |
| Processor | the idlest one; refused if none was idle for 70 % |
| Tries | one for each step. A try that was cut off from outside before an answer may begin again if the row says so, **three tries in all** |
| **A finished plan is kept** | it is written at once, before any check, and once more if a signal came in the middle of the writing. If a check of ours fails, or the run ends then, it is judged later (`--kept`); the sequence does that by itself. **Two gaps are left:** a window closed in the hundredths of a second between the answer and the end of the guarded process, and a power cut before the writing is over. Then the plan is made again. To close the first one the guard itself would have to be changed; that is not worth a new review |
| Stops | the sequence goes on after COMPILED, NO PLAN, GAPS GOOD and SAME. It ends at anything else |
| **What is reported** (one rule for every window, run B too) | **Anything but "EVERY STEP HAS ITS ANSWER" or "ALL SAME" is reported, and nobody goes on by hand** (`--step`) before the cause is written down and the main session agrees. **Only two exceptions,** in which the same command is given again: the window was closed or the run was cut off from outside; or REFUSED because another program or window is at work, or memory or processors are taken (wait first). The window prints this rule at its end. Steps that were not begun yet still have their one try under the same yes |
| **Asked again** | from the second step on, a step that meets another program, too little memory or busy processors asks again for 10 minutes before it is REFUSED. Nothing is written meanwhile, no try is used. The first step of a command is refused at once: somebody sits at the window |
| **Judged again after a repair** | a CHECKS DISAGREE or an error of ours, **only if the repaired file is not on the guard's list** (this program, `gap_check.py`). If it is on the list (`g6_compile.py`, `compile.py`, the planner; 46 files), the kept plan belongs to the old program. Then there is no short way, and for CHECKS DISAGREE that is the likely case: a new list, run A again, the plans made again, a new yes |
| **One window only** | a second window, or a second start by hand, is refused at once and uses no try (section 7) |

## 6. Now, or wait for G4?

**Run it soon, when the aiming window is closed for good. G4 does not wait for it, and it does not wait for G4.** (Corrected after the review; the first version gave G4's freeze as the reason.)
- **Why soon:** it is cheap and answers G6's largest question. If G6 needs a search of its own, that is days of work, and it is better to know now.
- **Why G4 need not wait** (`FACT`, reader): the limit of 400 is one number. G6 can set it higher in its own process with G4's file unchanged; a plan that needs fewer steps stays the same. The jump is harder, but a search of G6's own can stand beside the frozen file as well.
- **If G4's own file were to be changed all the same,** the freeze would be too late: `compile.py` must stay as it was from the practice round that counts. So before G4's next practice round. I do not propose that.
- `INFERENCE` (reader): 400 will hardly be reached; short plans needed 1.0 to 1.5 steps for each operation. A jump or a step without a way is more likely.
- **Aiming does not change the answer** (`FACT`, by git at `73c70220`): no file of planner, compiler or robot model that git follows is changed. The robot's shapes are not in git; the program compares their checksums at the start.
- **What would make a repeat necessary:** other joint ranges, another table or stand, other grips, a corrected gap limit in the compiler (P-239), or any change in the 46 program files. Then these plans and runs A and B are repeated: 2 to 5 machine hours.
- **Not between two aiming tours:** the program refuses while the aiming launcher is open, even if it only waits.

## 7. Run card

**One window, and other programs.** The program holds a lock of the kernel as long as it lives (`only_one`; run A's program and run B use the same one). After a hard end nothing stays behind. `--status` says whether a window is at work.

| Who looks | For what | Is the other one found? |
|---|---|---|
| **the aiming launcher** (`press_launch.others`, read at `73c70220`) before each flight | programs of this project with MuJoCo in their readable memory map, or with a name such as `replay*.py`, `run.py` | **Before: no.** The guarded process hides its map, and our names did not fit. **Now yes:** the windows start through `replay_g6_compile.py`, which lives as long as the run (tested with the launcher's own function) |
| **our programs** before each step | the same, and also the launchers themselves (`*_launch.py`): between two flights, when it waits for up to two hours, only the launcher lives | yes. Before, only a flight was found |

Both look only before they begin something. The lock is between our own windows; the aiming programs do not know it. **So nothing else is started by hand meanwhile.** A start without `replay_g6_compile.py` is not seen by the aiming launcher.

**Before:** the user's yes in a row of its own on `main`; an independent look at the program; no simulation of this project running; mains power, lid open, no sleep.

1. **The row** must name both draws, hold the words "may begin again after a stop", and end with "APPROVED (USER DECISION ...)". `PROPOSAL` for its core: "G6: the two long made-up plans of draws 880021 and 880020 are compiled once each in the guarded process, their gaps are measured, and 880021 is compiled once more outside the guard for comparison; at most 6.5 hours for each compile, 20 hours by all limits together. A step that was cut off from outside before an answer may begin again after a stop, at most three tries in all. If a cube does not compile, no other takes its place."
2. Dry run (starts nothing, code 45) and status:
```
cd /mnt/c/dev/Rubiknetic_wt_g6_offline_tools
nice -n 19 ~/.venvs/rubiknetic/bin/python -B experiments/D49_g6_offline/g6_compile_long.py --model /mnt/c/dev/Rubiknetic
nice -n 19 ~/.venvs/rubiknetic/bin/python -B experiments/D49_g6_offline/g6_compile_long.py --status
```
3. The run, in a visible window opened with the user's word. The same command goes on after a stop:
```
Start-Process powershell.exe -ArgumentList '-NoExit','-Command','wsl -d Ubuntu-24.04 -- bash /mnt/c/dev/Rubiknetic_wt_g6_offline_tools/experiments/D49_g6_offline/g6_long_window.sh P-NNN'
```
4. Order: compile 880021, compile 880020, gaps of both, 880021 outside. Each step is a process and a result file of its own: `results/g6_long_<step>_<time>.json`. The plans themselves lie in `runs/compile_long/` (not followed by git); the results hold their SHA-256. **Copy the plans to a safe place afterwards;** S1 can use them.
5. **Do not work in this worktree meanwhile:** every step wants a clean commit that is on the server.
6. A kept answer without a word, by hand: `g6_compile_long.py --model CHECKOUT --kept compile-880021_<time>`. The sequence does it by itself.
7. Read the result files, then section 4.

**Expected** (`INFERENCE`)

| Step | Time | Reason |
|---|---|---|
| compile 880021 | 40 to 85 minutes; if it reaches 400 steps 2.5 to 6 hours | 95 operations at 25 s (run A) to 54 s (slowest plan of round 3) |
| compile 880020 | 45 to 95 minutes; the same | 104 operations |
| 880021 outside | as inside | |
| gaps of both | about 2 minutes for each plan | 26 s for 28 operations |
| **Together** | **2 to 4.5 hours expected; at most 20 by the limits, 25 with the longest halts** | |

It can be spread over several evenings: every finished step counts.

## 8. For the independent reader

**Done (2026-12-26, `6ea2e0b8`, `docs/REVIEW_G6_WINDOW_AND_MEMORY_HALT.md`): ready from `679dfc3c`; `test_d49_one_window.py` may be used again.** Two small points may stay for these runs: a window that vanishes without a signal during the 10 minutes of waiting is not noticed, and the commit in the result is the one from before the waiting. What follows is the list that was read.

**Read at `042e39d0` (`267d8fa6`): ready. Changed since then; only this needs a look**
1. `g6_compile_one.py`: `REPORT`, `what_passes` (it took over three checks from `work`), `main`, `work`; `other_programs` can be given another list of processes, for tests.
2. `g6_compile_long.py`: `one_step`, `sequence`, `main`. `g6_run_b.py`: `one`, `main`, `in_order`.
3. `test_d49_seeing.py` (no process but git) and **`test_d49_one_window.py`, which stays barred until it is read:** does any process in it have a name or a memory map that the aiming launcher looks for?


The guard, its inside, the start files, the list, the input, the limits and the comparisons are unchanged.


`ORDINARY` has still never run with the real parts.

**What the tests do not show:** the real compiler, planner, MuJoCo and the gap check together with this program; any long plan; a real window.
