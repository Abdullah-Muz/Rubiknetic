# G6: do plans for a whole cube compile at all? Two long made-up plans

2026-12-26. UNSCORED; `PROPOSAL`. **Not run, not allowed, not read independently.** Program: `g6_compile_long.py`. Sections 1 to 5 were written before the program and before any run.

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
| 3 | The static check of G4, outside the guard: allowed edges, stand limit, arm A's joints, turns as asked | `check_plans.py` | right after |
| 4 | The plan is whole and genuine: one operation for each step, the steps hang together; the joints really lead to the named grasps (forward kinematics) | `gap_check.py`, questions 1 and 2 | the first part right after, the second with check 5 |
| 5 | **The real gaps along all paths:** nothing touches, nothing nearer than 5 mm with the one-layer grip | `gap_check.py` of this branch (read independently) | step of its own |
| 6 | The paths that check 5 does not know (B's hand rolling back, B leaving, ways round a carry) | D64's `gap_measure.py` on `g4-plan-gap-check`, only read. **Not read independently yet, so it reports and does not decide** | same step |
| 7 | **The same plan outside the guard,** in the ordinary way, to the last digit. For 880021 only, whatever its outcome was | comparison of run A | step of its own |

D64's own command cannot be used here: it wants a list of G4 trials and plans that are committed. Its measuring part takes any plan.

Checks 4 to 6 were written by different agents, but use the same robot model and the same distance function of MuJoCo. **None of the checks is a simulation:** a good plan can still fail when it is flown.

## 4. Outcomes and what follows

**Compile (inside the guard)**

| Code | Outcome | What follows |
|---|---|---|
| 0 | **COMPILED**: checks 1 to 3 and the first part of 4 | gaps are measured; time and memory go into the plan's estimates |
| 51 | **NO PLAN**: the compiler ended without a complete plan, or the static check refused it. The result says why: *limit* (400 used up), *jump* (arm A's joints), *no way* (a step without a posture), *static check* | an answer, not an error; no second try |
| 42 | NOT FINISHED (time, memory, ended from outside) | says nothing about the question. If it was the time: four hours are not enough, and that is an answer for camera solves |
| 43 / 44 / 45 | REFUSED / PROGRAM ERROR / dry run or status | as for run A |

**Gaps:** 0 GAPS GOOD (words OK or BELOW); 52 GAPS BAD (touches, nearer than 5 mm, not measured): the compiler has missed something in a long plan; cause first.
**Outside:** 0 SAME; 41 DIFFERENT: the guard changes a long plan; cause first, nothing is connected.

**Both plans together**

| Result | What it means | Proposal then |
|---|---|---|
| both COMPILED, gaps good | long solves are not blocked by the compiler. Two of two is little: even if only 22 % of all long plans compiled, this would still happen once in twenty times | go on as planned; time and memory into draft §6 |
| one of two | many long solves would fail before the arms move | tell the user. Think about a second solution when the first does not compile (choice O); three to five more draws before the freeze |
| none, reason *limit* or *jump* | **stage R cannot work as planned** | tell the user **before G4 freezes** `compile.py`: both limits lie in that file |
| none, reason *no way* | grasps or reach are not enough somewhere | cause by reading; the planner's list of edges is G4's as well |

## 5. Limits, tries, stops

| | |
|---|---|
| Time | **4 hours** for each compile, running and processor time alike, halted time not counted. Reason: 400 tried steps at run A's pace (25 s) take 2.8 hours, so that the answer "limit" can still come. Gaps: 20 minutes for each program |
| Memory | 1,500 MB, inside the guard and outside. Expected 530 to 700 MB |
| To begin; halted; ended | as run A: 5,000 MB free in WSL and in Windows; halted below 2,500 MB; ended below 1,000 MB or after 60 minutes of halts |
| Processor | the idlest one; refused if none was idle for 70 % |
| Tries | one for each step. A try that was cut off from outside before an answer may begin again, three times at most, if the row says so |
| Stops | the sequence goes on after COMPILED, NO PLAN, GAPS GOOD and SAME. It ends at anything else |

## 6. Now, or wait for G4?

**Do not wait for G4's end. Run it as soon as no simulation of this project is running, and in any case before G4's freeze.**
- **Why not wait:** the two limits that could stop a long plan (400 steps, no jump) stand in `compile.py`, and G4 will freeze that file. If they are a problem, it must be known before. Afterwards a change would cost G4's result.
- **Aiming does not change the answer** (`FACT`, by git at `73c70220`): the aiming branch changes no file of planner, compiler or robot model. Its new tours use "compiler and settings of round 3"; the angle is added by the controller in flight.
- **What would make a repeat necessary:** other joint ranges, another table or stand, other grips, a corrected gap limit in the compiler (P-239), or any change in the 46 program files. Then these plans and runs A and B are repeated: 2 to 5 machine hours. That risk is smaller than finding the limit too late.
- **What waiting would be good for:** only saving those hours.
- **Not beside the aiming runs:** the program refuses while a simulation of this project is running.

## 7. Run card

**Before:** the user's yes in a row of its own on `main`; an independent look at the program; no simulation of this project running; mains power, lid open, no sleep.

1. **The row** must name both draws and end with "APPROVED (USER DECISION ...)". `PROPOSAL` for its core: "G6: the two long made-up plans of draws 880021 and 880020 are compiled once each in the guarded process, their gaps are measured, and 880021 is compiled once more outside the guard for comparison; at most 4 hours for each compile. A step that was cut off from outside before an answer may begin again after a stop, three times at most."
2. Dry run (starts nothing, code 45) and status:
```
cd /mnt/c/dev/Rubiknetic_wt_g6_offline_tools
nice -n 19 ~/.venvs/rubiknetic/bin/python -B experiments/D49_g6_offline/g6_compile_long.py --model /mnt/c/dev/Rubiknetic --d64 /mnt/c/dev/Rubiknetic_wt_gapcheck/experiments/D64_scored_plan_checks
nice -n 19 ~/.venvs/rubiknetic/bin/python -B experiments/D49_g6_offline/g6_compile_long.py --status
```
3. The run, in a visible window opened with the user's word. The same command goes on after a stop:
```
Start-Process powershell.exe -ArgumentList '-NoExit','-Command','wsl -d Ubuntu-24.04 -- bash /mnt/c/dev/Rubiknetic_wt_g6_offline_tools/experiments/D49_g6_offline/g6_long_window.sh P-NNN'
```
4. Order: compile 880021, its gaps, compile 880020, its gaps, 880021 outside. Each step is a process and a result file of its own: `results/g6_long_<step>_<time>.json`. The plans themselves lie in `runs/compile_long/` (not followed by git); the results hold their SHA-256. **Copy the plans to a safe place afterwards;** S1 can use them.
5. Read the result files, then section 4.

**Expected** (`INFERENCE`)

| Step | Time | Reason |
|---|---|---|
| compile 880021 | 40 to 85 minutes; at the limit of 400 steps 2.8 hours or more | 95 operations at 25 s (run A) to 54 s (slowest plan of round 3) |
| compile 880020 | 45 to 95 minutes; the same | 104 operations |
| 880021 outside | as inside | |
| gaps of both | about 4 minutes for each plan | 26 s for 28 operations with our check, 10 to 40 s with D64's |
| **Together** | **2.2 to 4.6 hours**; if both reach the limit, up to 9 | |

It can be spread over several evenings: every finished step counts.

## 8. For the independent reader

1. Is the rule for the two draws right, and is nothing scored or reserved touched?
2. Are the outcomes complete? Can NO PLAN be mistaken for an error of ours, or the other way round (`why_no_plan`, `judge_compile`)?
3. `attempt`: written after the pattern of `g6_compile_one.run`, which was left untouched so that its last look stays valid. Is anything of that lost?
4. `child`: the ordinary process outside the guard. Limits, halting, and that nothing is left behind.
5. `ORDINARY` and `D64_WAY`: the two small programs inside the file. They have run in no test, because they need MuJoCo and the planner.
6. Does the ordinary way outside use the same settings as round 3 (`_compile_one_inner`)?
7. Approval, tries, going on after a stop.

**What the tests do not show:** the real compiler, planner, MuJoCo and both gap programs together with this program; any long plan; a real window.
