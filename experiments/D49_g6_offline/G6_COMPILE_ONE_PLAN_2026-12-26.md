# G6: does the guarded compiler make the same plan? Run A (one plan), then run B (nine)

2026-12-26. UNSCORED; `PROPOSAL`. **Run A: SAME on 2026-12-26 ([results](G6_RUN_A_RESULTS_2026-12-26.md)). Run B is not allowed yet ([card](G6_RUN_B_CARD_2026-12-26.md)).** Program: `g6_compile_one.py`. The outcomes below were written before the program and before any run. Read independently (`3108b781` on `g4-decision-audit`: design sound, changes needed first); the changes are in, a short look at them is open (section 8).

## 1. The question

Round 3's plans were compiled in the ordinary way on 2026-12-22. Does the compiler in the guarded process make the same plan from the same turns, and what time and memory does it need?
- **Run A:** `seq_528164`, 25 operations, the quickest of round 3.
- **Run B:** the other nine, one after the other, each with its own command and result. Only if A is the same.

## 2. What "same" means

**Every value to the last digit; no tolerance.** Compared as saved: number by number, and 1, 1.0 and true count as different.

| Field of the stored plan | Compared |
|---|---|
| `ops` (every operation: grasps, joints, waypoints, all candidates, all gaps, chosen ones) | yes, all of it |
| `steps`, `plan_cost`, `unrun_edges` (the planner's part, planned again inside) | yes |
| `fail`, `search` (branches tried, dead ends), `carry_stand_gate_mm` | yes |
| `meta.moves`, `meta.allowed` | yes |
| the rest of `meta` (`seed`, `note`) | no: another remark, and the seed is not told to the process |
| new field `g6` | must be there and say `COMPILED`, so the plan has passed the static check outside |

**Why no tolerance** (`FACT`): all 46 program and table files are those of the compile commit `12eb1ab`; MuJoCo, numpy and scipy have the same versions; it is the same machine; the finished models were the same byte for byte with and without threads; the short start gave all numbers to the last digit. The search draws its starting points with a fixed seed. So there is no known reason for a difference, and a small one would be a finding.

## 3. Outcomes and what follows, fixed beforehand

| Code | Outcome | When | What follows |
|---|---|---|---|
| 0 | **SAME** | everything in section 2 is equal | A: the user can be asked for B. B: after nine times SAME the compiler's process may be connected (stage 4) |
| 41 | **DIFFERENT** | a plan came out, or a failed one, and any compared value differs | no B. The result names the fields, the number of places, the largest difference and whether decisions differ or only digits. Whatever the size, it stays DIFFERENT. Cause first, by reading; the next test would be the same plan outside the guard with the same switches, which needs a new yes |
| 42 | **NOT FINISHED** | time or memory limit, halted too long, or ended from outside (signal, Ctrl-C, window closed) | says nothing about sameness. Time and memory so far are reported. No second try without a new yes |
| 43 | **REFUSED** | before anything was loaded: changed files, too little memory, another simulation, no yes on record, a try was made already | the try is not used; the same command may be given later |
| 44 | **PROGRAM ERROR** | a call was refused, an error inside or in the comparison, or the plan did not pass the check outside | named in the result. Repair, review, new yes. **One case is really a difference:** if the planner inside plans other steps than the stored ones, the compiler refuses its input and the code is 44. The result then says `read_as: DIFFERENT, the planner's part`, and what follows is as for 41 |
| 45 | **dry run** | without `--run` | nothing was compiled; the last lines say whether a run could begin |

**Read the result file, never the code alone.**

**What SAME does not show**
- nothing about the reading of the cube, the solver or the rest of the camera route: none of them takes part
- nothing about leaks in a real solve: here the turns and the state that belongs to them, so the true start of this stored plan, are handed over openly
- `steps`, `plan_cost` and `unrun_edges` are no finding of their own: a plan with other steps would not come out at all. The finding lies in `ops`
- nothing about other plans than those compiled, and nothing about longer ones

**Tries:** one for each plan and each decision row. The program refuses a second one. A start that ended with 43 does not count.

## 4. Limits

| | |
|---|---|
| Time | 60 minutes for each plan, running time and processor time alike; time in which it was halted for memory does not count |
| Memory of the process | 1,500 MB |
| To begin | 5,000 MB available in WSL and 5,000 MB free in Windows |
| Halted | below 2,500 MB available in WSL; goes on from 4,000 MB. Not while it loads (about 7 s) |
| Ended | below 1,000 MB available, or halted for more than 60 minutes in all: NOT FINISHED |
| Processor | the guarded process stays on one. The program picks the one that was idlest over 5 seconds and refuses (43) if none was idle for 70 % |
| Stopping it by hand | Ctrl-C, closing its window, or ending its process: the guarded process ends with it, halted or not. NOT FINISHED, the try is used |

## 5. How the stored plan is kept away

- Its file is not among the files handed in, and the process can open no other file. The program refuses if a compiled plan, by name or by hash, is among them.
- The input holds the turns, the planner's steps with their cost, and the state that belongs to the turns. The steps are the planner's part; **the planner inside must find them again itself,** otherwise the compiler refuses.
- Before the start, the input is searched for every computed number of the stored operations (8 digits and more). None may be there. (`FACT`, reader: five of these 2,525 numbers stand in the table of grasps `reach.json`, which is handed in as it was for the ordinary compile.)
- The stored operations are read for the comparison only after the process has answered and ended.

## 6. Halting when memory is short

Built into the guard's caller side (`g6_guard.Pause`), **off unless a caller asks for it;** the inside of the guard is unchanged. The caller looks at WSL's memory once a second, halts the process and lets it go on. The halted time is not counted. Halting frees nothing; it only stops the process from taking more.
- **Found while testing:** halted in its very first moment, before it is bound to its caller, the process would have stayed behind for good after the caller's death (as in P-229). So it is halted only after "ready"; until then only the 1,000 MB line holds.
- **For real solves this is not connected yet** (stage 4). There the runner halts its worker below 2 GB, and a halted worker can halt nobody. With 2.5 GB for the compiler's process, that one comes first. The runner's own record would not know about it: open.

## 7. Run card

**Before:** the user's yes to A in a row of its own on `main` that names `seq_528164` and ends with "APPROVED (USER DECISION ...)"; no simulation of this project running; the independent look below done.

1. Dry run (compiles nothing; about 20 s, code 45). Its last line must be "A run could begin." or name only the missing approval.
```
cd /mnt/c/dev/Rubiknetic_wt_g6_offline_tools
nice -n 19 ~/.venvs/rubiknetic/bin/python -B experiments/D49_g6_offline/g6_compile_one.py --model /mnt/c/dev/Rubiknetic
```
2. Run A, once, **in a visible PowerShell window of its own on the user's desktop.** To be opened only with the user's word:
```
Start-Process powershell.exe -ArgumentList '-NoExit','-Command','wsl -d Ubuntu-24.04 -- bash /mnt/c/dev/Rubiknetic_wt_g6_offline_tools/experiments/D49_g6_offline/g6_run_a_window.sh P-NNN'
```
   - **Why so:** a command in a session may be moved to the background and ended before it is over (P-255), and there is one try. The program refuses to run without a terminal (43, try not used). It is **not** started with `setsid` or `nohup`: hidden and detached, nobody would see it and no window could end it.
   - **What protects the laptop:** the program's own limits (section 4), and the user can close the window at any time.
   - **Closing the window ends everything:** the program gets the signal, ends the guarded process and writes NOT FINISHED. `FACT`: tested in Linux with a terminal of its own, also for Ctrl-C and for the program being killed; nothing was left behind. `INFERENCE`: that closing a PowerShell window closes the terminal in WSL. That can be tried beforehand with `sleep 300` in such a window, without using the try.
   - Each minute it prints a line and writes it to `runs/compile_one/<plan>_<time>.log` (not followed by git). If nobody reads the output, the run goes on.
   - Start it once. Two starts within the first half minute would both pass the check for an earlier try.

3. Read the file `results/g6_compile_one_528164_<time>.json`, not only the code. Then section 3.
4. Run B, only after SAME and a new yes: the same command with the plan behind the row, `... g6_run_a_window.sh P-NNN 528163`, then `528165` up to `528172`, one after the other. The row must name each plan. After anything but SAME: stop.

**Expected** (`INFERENCE` from round 3 and the short start)

| | Time | Memory |
|---|---|---|
| A | 10 to 20 minutes. `FACT`: 14.8 minutes in round 3, three side by side | 600 to 900 MB. `FACT`: 528 MB when loaded; an ordinary compile needs about 660 MB |
| B | about 3.2 hours in all, 15 to 28 minutes each (`FACT`, round 3) | the same, one at a time |

`FACT`: round 3's compile lasted 8 hours by the clock, but the plans together took 3.4 hours of work; the rest is not explained by its records (`INFERENCE`: the computer slept).

## 8. For the independent reader

**Changed since `56e35b7a`; only this needs a second look** (guard and its caller side, comparison, input, approval check: unchanged)
1. `g6_compile_one.py`, `say` and `tell`: an unread output is ignored, a log file is written; a window that has gone ends the run. Can the two be mixed up?
2. `stop`, `ENDS` and the two `except` branches in `run`: signals to the program and to the guarded process give NOT FINISHED. Is the result still written, and is nothing left behind?
3. `idle_shares`, `best_processor`, `give_processor`: the program gives up the lower processors, so that the guard, which takes the lowest one allowed, gets the chosen one. Does that loosen anything? **Corrected (reader, `ef438732`): the process can read the number of its processor,** by an instruction that needs no call to the kernel, before and after "ready". Until now the number was the same in every call; with this choice it says which processor was idle. That tells nothing about plan or cube. For real solves the choice is not to be taken over without a thought about this.
4. The refusal without a terminal, and `g6_run_a_window.sh`.
5. Code 45 for a dry run, `read_as`, and the new words in sections 3, 4, 5 and 7.

Known and left: the guard counts waiting for the processor as time. If another program takes the chosen processor later, the hour can still run out.

**What the tests do not show:** the real compiler, planner and MuJoCo with this start file; how long a compile takes in the guard; whether the timer that calls Python in every collision slows it down; a real PowerShell window.
