# D78: run card

DEVELOPMENT; UNSCORED. **Not approved, never run.** Needs the user's yes as a row of its own (`LOG_ROW_DRAFT.md`). That row is entered only after the tours that are being flown now have been read.

## Before the start

1. A second reader checks the programs and `READING_RULES.md`. No change after that; the checksum tells.
2. The row goes into `docs/DECISION_LOG.md` on `main`, with the checksum and the user's own words. From that commit the branch `g4-square-run` is pushed.
3. The clone: `wsl -d Ubuntu-24.04 -- bash /mnt/c/dev/Rubiknetic/experiments/D78_square_hand/make_clone.sh` (15 to 20 minutes by the practice tours' card; not while another flight runs).
4. In a **window of its own**, in the clone:

```
wsl -d Ubuntu-24.04 --cd /mnt/c/dev/Rubiknetic_square_run/experiments/D78_square_hand
PY=/home/fwdev/.venvs/rubiknetic/bin/python
$PY -B launch.py --check                                        # starts nothing; prints the checksum
$PY -B launch.py --approval P-NNN --programs <checksum>         # the run; the same command goes on after a break
```

## What runs

| Flight | Turns | Simulated seconds, with the copies | Hours at 13.5 s of computing per simulated second |
|---|---|---|---|
| s28176 | t2 | 101 | 0.4 |
| s28173 | t2, t14 | 513 | 1.9 |
| s28178 | t4, t16 | 578 | 2.2 |
| **together** | five | 1,192 | **4.5** |

13.5 is round 4's own speed for s28173 (7,496 s for 555 s). At 22 s per second, as on a busy laptop, 7.3 hours. **At 9.0 hours it ends by itself.**

- **Memory:** at least 5,000 MB free before each flight. One flight needs about 0.7 GB, at most twice that while a copy runs.
- **One simulation at a time.** It refuses while any other program of this project simulates or makes plans, and as long as the practice tours have a folder but no mark that they have ended. It asks again before each of the three flights. **It does not stop others from starting: nothing else may be started meanwhile.**
- **The laptop may sleep;** that time is not counted. It must not restart.
- **What can be seen meanwhile:** `out/PROGRESS.txt`, names and times. Files called SEALED hold the values. Nobody opens them.

## After a break

| Exit | Meaning | What to do |
|---|---|---|
| 0 | all ended and read | commit `out/REPORT.json`, `PROGRESS.txt`, `HOURS.jsonl` unchanged; report word and table |
| 2 | refused, or not now | read the reason; same command later |
| 3 | Ctrl-C or the window was closed | same command; the running flight begins again, at most 2.2 hours are lost |
| 4 | killed from outside (memory?) | look at the memory; same command |
| 5 | program error, or a turn not equal to its record | **stop.** No sealed file is opened. Report it. Repair in the open: new checksum, new look, new row |
| 7 | something could not be saved | as 5 |

If the whole window is killed, the kernel ends the flight and its copy, too; the lost time is counted at the next start. After the third break of one flight the work pauses. To give up: `--end "why"`; then the word is NOT DECIDED unless all three flights are complete.

## What the programs were tried with

`FACT`, 2027-01-01, no simulation: 39 tests with stand-ins for arm and cube (real forks, files, kills, the cap of hours, every word, ties); `dry` and `load` against round 4's own run folder: every input and program file is round 4's. `load` builds the real robot and cube up to the first step, which is blocked: the hand reckoned from arm B's joints is the plan's to 0.001 degrees, five degrees at the last joint are found as five, and the cube is turned as a whole about its centre.
**Never tried:** a real flight, a real copy, the motion of the last joint in the simulation. The first flight is the shortest for this reason.
