# The repair of the round 4 kit's check for a second run (`5a9809cb`)

2026-12-27. Read: `5a9809cb` on `origin/g4-round4-kit`, and everything changed since `371a3d5c`. UNSCORED, no simulation, no planner, MuJoCo blocked. All programs ran in my own clone; the round's clone was only looked at from outside (process list, file dates). Programs: `docs/review_round4_kit_3_2026-12-27/`.

| Question | Word |
|---|---|
| 1. Is the cause right, and is it gone everywhere? | **YES** |
| 2. Can the check now miss a second run that it saw before? | **NO** |
| 3. Is anything else tried only with made-up sources? | **Tried now with the real ones: no further fault found. Three steps have still never run for real** |
| 4. Does the yes for the ten tours hold? | **YES** |

**I had missed this fault, too.** It came with `c79480bd` (`of_this_project`), and I read that commit twice. My tests took the author's made-up process list.

## 1. The cause

`FACT`, tried with the real process list, 25 calls each:

| | before (`a6b00eb0`) | after (`5a9809cb`) |
|---|---|---|
| `compile_plans.sh` | goes on 0 of 25 | 25 of 25 |
| `run_pilot.sh` | goes on 0 of 25 | 25 of 25 |
| `measure_gaps.sh`, `after_round.sh`, `run_proof_a.sh` | 25 of 25 | 25 of 25 |

- The old refusal has the same form as the coordinator's line: two numbers and the script's own name. The second number is the shell of `$( )`, the first a part of its pipeline (`of_this_project`). The check leaves out only direct children of the script, not grandchildren.
- **`run_pilot.sh` would have refused every time as well.** The other three were spared only because their names are not in the list of names. That is why proof run A could start.
- After the repair only one process stands between script and `ps`, a direct child, and that is left out. A call with the long path through a second shell, as from the window: 25 of 25.
- After the planned stop `run_pilot.sh` does not call the check again; it stays in its own loop. A round with the real process list went through that stop (below).

## 2. Does it still see a real second run?

Yes. A second `run_pilot.sh`, `compile_plans.sh`, `gap_check.py`, `run.py` and `proof_run_a.py` were each seen 5 of 5 times, before and after. The list, the names and the filter are the same; only the moment of the list has moved forward by an instant.
**Never seen, before and after:** `plan_table.py`, and the shells `measure_gaps.sh` and `run_proof_a.sh` themselves. Only their simulation programs are in the list. The gap lasts seconds, while such a script starts. Small; the two names could be added later.
**Too strict, still:** a test of the kit in another folder counts as a second run if "pr4" stands in its path. While somebody tests, the round's programs may refuse. My own tests ran from about 20:28 to 20:39 (local) and are over. Rule for all: no tests of the kit while a step is to be started.

## 3. Other things that had only made-up sources

I ran the round with made-up tours, but with the **real** process list, memory, kernel log, clock and computer number, watching every 5 seconds as in the round:

| Case | Launcher | Cause noted | Then |
|---|---|---|---|
| worker vanishes once | 3 | inside | goes on, PASS |
| Ctrl-C to the whole group (a real signal) | 130 | outside: by hand | goes on, PASS |
| window closed (a real HUP to the group) | 129 | outside: window | goes on, PASS |
| only the launcher killed | -9 | outside: window | nothing left behind, goes on, PASS |

- `starts.py` on drive C with the real kernel log: begin, watch, end, overdue and show work. All kernel lines have a time stamp, as the program expects.
- One trap in my own test: started under `nohup`, a closed window is **not** noticed, and the cause becomes "inside". The run card's way (own window) is right. Do not start the round with `nohup`.
- **Gap step, its last part** (`together`): fed with the stored real result of D64 (28 plans, 26 with paths in use) and made-up rows for the turned targets. Checksum of the measuring programs, field names and words fit. With round 3's ten plans in it nothing would have stopped the work: 0 of 1,015 paths.
- **Gap step, its first part** (`plan_table.py write`): written without a complaint for round 3's ten plans.
- Git between the steps: none of the files that the run card adds without `-f` is ignored.
- A restart after an update of Windows or Linux: the runner compares MuJoCo, numpy, scipy, Python, processor and threads, not the system's version. Good (read).

**Never run for real yet, and what a fault would cost:**
1. `compile_plans.sh` beyond its checks (the planner itself is round 3's). A fault costs up to 2 hours, no tour.
2. `gap_check.py` and `gaps_aimed.py` with the robot's shapes **in this clone,** for ten plans. Tried on one plan elsewhere. Costs minutes.
3. The runner's own start checks in this clone (checksums of the model files, place, packages). **`run_pilot.sh --check` does not reach them:** the runner's `--dry-run` returns before (`run.py`, `_main`). The first real start will show it within a minute. If it refuses, nothing is flown and the start does not count.

A real kill for memory is still untried, as said before.

## 4. The ten tours

**Yes, the word stands.** Since `371a3d5c` only `common.sh`, the test, texts, and proof run A's log, record and result have changed. Robot program, table, judges, runner, report, start rule and gap programs are the same, file by file. Proof run A's `EQUAL` is bound to the robot program's checksums and stays valid. The conditions are unchanged: plans made and through the gate, `ALL GAPS IN ORDER`, the row of the start on `main` with the launch commit.
The new test is good: it uses the real list, and with the old check it would fail, because the old refusal has exactly the line it looks for. 72 quick tests passed.

## Not checked

Proof run A's record itself (only its result page and log were read). Anything inside `C:\dev\Rubiknetic_pr4_run`. The author's long tests at this commit. No answer of the user is claimed.
