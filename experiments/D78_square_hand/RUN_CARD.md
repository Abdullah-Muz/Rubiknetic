# D78: run card

DEVELOPMENT; UNSCORED. **Never run.** Needs the user's yes as a row of its own (`LOG_ROW_DRAFT.md`). That row is entered only after the tours that are being flown now have been read.

## Before the start

1. A second reader checks the programs and `READING_RULES.md`. No change after that; the checksum tells. It is now **`88f0bb05875aab5c`**; `launch.py --check` prints the same in any folder. The branch with these files is merged into `main` first: row, clone script and clone all come from there.
2. The row goes into `docs/DECISION_LOG.md` on `main`, with the checksum and the user's own words. From that commit the branch `g4-square-run` is pushed.
3. The clone: `wsl -d Ubuntu-24.04 -- bash /mnt/c/dev/Rubiknetic/experiments/D78_square_hand/make_clone.sh` (15 to 20 minutes by the practice tours' card; not while another flight runs).
4. In a **window of its own**, in the clone:

```
wsl -d Ubuntu-24.04 --cd /mnt/c/dev/Rubiknetic_square_run/experiments/D78_square_hand
PY=/home/fwdev/.venvs/rubiknetic/bin/python
$PY -B launch.py --check                                        # no flight; prints the checksum. While anything else flies it does not load the robot model and ends with "NOT COMPLETE"
$PY -B launch.py --approval P-NNN --programs <checksum>         # the run; the same command goes on after a break
```

## What runs

| Flight | Turns | Simulated seconds, with the copies | Hours at 13.5 s of computing per simulated second |
|---|---|---|---|
| s28173 | t2, t10, t14 | 526 | 2.0 |
| s28178 | t4, t8, t10, t16 | 583 | 2.2 |
| **together** | seven, 17 copies | 1,109 | **4.2** |

13.5 is round 4's own speed for s28173 (7,496 s for 555 s). At 22 s per second, as on a busy laptop, 6.8 hours. **At 9.0 hours it ends by itself.**

- **Memory:** at least 5,000 MB free before each flight. One flight needs about 0.7 GB, at most twice that while a copy runs.
- **One simulation at a time.** It refuses while any other program of this project simulates or makes plans, and as long as the practice tours have no mark that they have ended (also if their folder is missing: then nobody can tell). It asks again before each of the two flights. It flies only in the run clone. **It does not stop others from starting: nothing else may be started meanwhile.**
- **The laptop may sleep;** that time is not counted. It must not restart.
- **What can be seen meanwhile:** `out/PROGRESS.txt`, names and times. Files called SEALED hold the values. Nobody opens them.

## After a break

| Exit | Meaning | What to do |
|---|---|---|
| 0 | all ended and read | commit `out/REPORT.json`, `PROGRESS.txt`, `HOURS.jsonl` unchanged; report word and table |
| 2 | refused, or not now | read the reason; same command later |
| 3 | Ctrl-C or the window was closed | same command; the running flight begins again, at most 2.2 hours are lost |
| 4 | killed from outside (memory?) | look at the memory; same command |
| 5 | program error, or a turn not equal to its record | **stop.** No sealed file is opened. Report it. Repair in the open: new checksum, new look, new row, new clone under another name (`make_clone.sh TARGET`): the old one stays as it is and refuses |
| 7 | something could not be saved | as 5. Broken off only while reading (`out/ENDED` is there, `REPORT.json` is not): same command, it reads and flies nothing |

**After a power cut or a restart:** open the window again (the three lines above) and give the same command. A flight that was complete stays; the other begins again. One window only: a second one is refused.

If the whole window is killed, the kernel ends the flight and its copy, too; the lost time is counted at the next start. After the third break of one flight the work pauses. To give up: `--end "why"`; then the word is NOT DECIDED unless both flights are complete.

## What the programs were tried with

`FACT`, 2027-01-01, no simulation: 99 tests with stand-ins for arm and cube (real forks, files, kills, the cap of hours, every word, ties); `dry` and `load` of the first version (five turns) against round 4's own run folder: every input and program file is round 4's. `load` builds the real robot and cube up to the first step, which is blocked: the hand reckoned from arm B's joints is the plan's to 0.001 degrees, five degrees at the last joint are found as five, and the cube is turned as a whole about its centre.
**Never tried:** a real flight, a real copy, the motion of the last joint in the simulation. The first copies come after 66 simulated seconds, about 15 minutes. The input check of the present version (what `dry` does) found every input of the seven turns in order, and the launcher's look for other programs found the practice tour that was flying. **`load` of the present version has not been run,** because of that tour; `launch.py --check` does it in the clone and must say that all is in order before the start.
