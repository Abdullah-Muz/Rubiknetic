# G6: does the guarded compiler make the same plan? Run A (one plan), then run B (nine)

2026-12-26. UNSCORED; `PROPOSAL`. **Not run. Neither A nor B is allowed yet: both need the user's yes.** Program: `g6_compile_one.py`. The outcomes below were written before the program and before any run.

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
| 42 | **NOT FINISHED** | time or memory limit, halted too long, or ended from outside | says nothing about sameness. Time and memory so far are reported. No second try without a new yes |
| 43 | **REFUSED** | before anything was loaded: changed files, too little memory, another simulation, no yes on record, a try was made already | the try is not used; the same command may be given later |
| 44 | **PROGRAM ERROR** | a call was refused, an error inside or in the comparison, or the plan did not pass the check outside | named in the result. Repair, review, new yes |

**Tries:** one for each plan and each decision row. The program refuses a second one. A start that ended with 43 does not count.

## 4. Limits

| | |
|---|---|
| Time | 60 minutes for each plan, running time and processor time alike; time in which it was halted for memory does not count |
| Memory of the process | 1,500 MB |
| To begin | 5,000 MB available in WSL and 5,000 MB free in Windows |
| Halted | below 2,500 MB available in WSL; goes on from 4,000 MB. Not while it loads (about 7 s) |
| Ended | below 1,000 MB available, or halted for more than 60 minutes in all: NOT FINISHED |
| Stopping it by hand | end the program (Ctrl-C or its process): the guarded process ends with it, halted or not. No result is a used try |

## 5. How the stored plan is kept away

- Its file is not among the files handed in, and the process can open no other file. The program refuses if a compiled plan, by name or by hash, is among them.
- The input holds the turns, the planner's steps with their cost, and the state that belongs to the turns. The steps are the planner's part; **the planner inside must find them again itself,** otherwise the compiler refuses.
- Before the start, the input is searched for every computed number of the stored operations (8 digits and more). None may be there.
- The stored operations are read for the comparison only after the process has answered and the answer has been written down.

## 6. Halting when memory is short

Built into the guard's caller side (`g6_guard.Pause`), **off unless a caller asks for it;** the inside of the guard is unchanged. The caller looks at WSL's memory once a second, halts the process and lets it go on. The halted time is not counted. Halting frees nothing; it only stops the process from taking more.
- **Found while testing:** halted in its very first moment, before it is bound to its caller, the process would have stayed behind for good after the caller's death (as in P-229). So it is halted only after "ready"; until then only the 1,000 MB line holds.
- **For real solves this is not connected yet** (stage 4). There the runner halts its worker below 2 GB, and a halted worker can halt nobody. With 2.5 GB for the compiler's process, that one comes first. The runner's own record would not know about it: open.

## 7. Run card

**Before:** the user's yes to A in a row of its own on `main` that names `seq_528164` and ends with "APPROVED (USER DECISION ...)"; no simulation of this project running; the independent look below done.

1. Dry run (starts nothing; about 20 s). Its last line must be "A run could begin." or name only the missing approval.
```
cd /mnt/c/dev/Rubiknetic_wt_g6_offline_tools
nice -n 19 ~/.venvs/rubiknetic/bin/python -B experiments/D49_g6_offline/g6_compile_one.py --model /mnt/c/dev/Rubiknetic
```
2. Run A, once. It prints a line each minute.
```
nice -n 15 ~/.venvs/rubiknetic/bin/python -B experiments/D49_g6_offline/g6_compile_one.py --model /mnt/c/dev/Rubiknetic --run --approval P-NNN
```
**It can take longer than a command may stay in the foreground (10 minutes).** Whoever starts it must keep it alive to the end: if the program ends, the guarded process ends with it, and the try is used.

3. Read the file `results/g6_compile_one_528164_<time>.json`, not only the code. Then section 3.
4. Run B, only after SAME and a new yes: the same command with `--plan 528163`, `528165`, up to `528172`, one after the other. The row must name each plan. After anything but SAME: stop.

**Expected** (`INFERENCE` from round 3 and the short start)

| | Time | Memory |
|---|---|---|
| A | 10 to 20 minutes. `FACT`: 14.8 minutes in round 3, three side by side | 600 to 900 MB. `FACT`: 528 MB when loaded; an ordinary compile needs about 660 MB |
| B | about 3.2 hours in all, 15 to 28 minutes each (`FACT`, round 3) | the same, one at a time |

`FACT`: round 3's compile lasted 8 hours by the clock, but the plans together took 3.4 hours of work; the rest is not explained by its records (`INFERENCE`: the computer slept).

## 8. For the independent reader

1. Are the outcomes complete, and is "to the last digit" right? Is anything left out of the comparison that matters?
2. Can the process know the stored operations by any way? (Section 5; is a search for numbers of 8 digits enough?)
3. The switch for plans from a reading is on in one new file, `g6_compile_one_inside.py`, inside this process only. Is it off everywhere else?
4. The halting (`_Halt` in `g6_guard.py`): time not counted twice, never before "ready", nothing left behind. Are reader, solver and planner unchanged?
5. Does the approval check do what it says (row on `main`, names the plan, one try)?
6. Can the program report SAME without a real answer? Can a crash of our own look like DIFFERENT or NOT FINISHED?
7. The result file: no private name, also if places differ.

**What the tests do not show:** the real compiler, planner and MuJoCo with this start file; how long a compile takes in the guard; whether the timer that calls Python in every collision slows it down.
