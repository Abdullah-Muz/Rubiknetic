# Run card: aiming, trial and step 1 (P-243)

DEVELOPMENT; UNSCORED. **Nothing has been run. Before the first run somebody else must have reviewed page and programs.**

> Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot; it is meant to make the twist during a half turn smaller, it does not make the cube lie straighter.

Page: `DESIGN_AIM_V2.md` (`e64d63f1`). At most 5.0 machine-hours in all, counted from the trial on, failed starts too. After step 1 the work stops.

## Commands

In WSL (Ubuntu-24.04), in the foreground:

```bash
cd /mnt/c/dev/Rubiknetic_wt_d62_design/experiments/D62_g4_repairs
PY=/home/fwdev/.venvs/rubiknetic/bin/python
$PY -B aim_launch.py --step trial --dry-run                                        # checks everything, prints the checksum of the programs
$PY -B aim_launch.py --step trial --approval P-243 --reviewed <checksum>           # 0.6 hours (slow machine 0.8)
$PY -B aim_launch.py --step step1 --approval P-243 --reviewed <checksum>           # 2.6 hours (slow machine 3.8)
```

`<checksum>`: the one the reviewer has written down. After any change of a program it no longer fits, and the change needs a new look.
Nothing else can be started: no step 2, no other row.

## What it does

| Job | Tour | Branches | Simulated seconds |
|---|---|---|---|
| trial | s28171 | before the receive of t2: angle zero, then the angle of the table | 132 |
| step1_s28164 | s28164 | t2, t6 | 290 |
| step1_s28163 | s28163 | t4, t8 | 326 |

It reads the program and the records in `/mnt/c/dev/Rubiknetic` and changes nothing there. Everything it writes lies in `out/aim/` (not committed). Files called `SEALED_...` hold the twist: **nobody opens them before step 2 is done or dropped.**

## What is shown

Names, times, hours, "complete: yes" or what is missing, "hard stop: no" or its kinds. After step 1 `out/aim/REPORT_step1.json` with what section 4 of the page allows; commit it unchanged.

## Exit codes and what follows

| Code | Meaning | What to do |
|---|---|---|
| 0 | done | trial: start step 1. Step 1: read the report, stop, tell the user |
| 2 | refused, or the hours are used up | read the reason; nothing was started, or the running job was ended |
| 3 | stopped from outside (Ctrl-C, SIGTERM) | same command again |
| 4 | a branch was killed from outside (memory?) | look at the memory, same command again |
| 5 | program error, replay or zero branch not equal to the record | nothing further. Repair in the open, new commit, new look, new checksum |
| 6 | hard stop | the work ends here and is reported |
| 7 | something could not be saved or read | as 5 |

**Stop:** Ctrl-C in the window, or `kill -TERM` to the launcher; it ends the replay too. **Go on:** the same command. Finished jobs are skipped, an interrupted one begins from its start; its old files are renamed `...__interrupted_<time>` and not read. The third interruption of a job pauses the work.
**It refuses to start** while another simulation of this project runs, below 5000 MB of memory, or if a job could end above 5.0 hours at 22 s per simulated second.

## Where the programs had to decide something the page leaves open

1. **The trial has two branches.** The page has one. The branch with angle zero is added so that branching itself is shown to repeat the record bit for bit. Cost: 0.2 hours; the trial needs 0.6 (0.8) instead of 0.4 (0.5) hours. All together 3.1, on a slow machine 4.5.
2. **Hard stops in the trial are shown too.** The page says for the trial "only complete: yes or no" and also "any time: STOP". A dropped cube must not stay unsaid, so its kind is shown, without a value.
3. **"The cube followed"** is judged at the end of the re-centring before the turn, as the change of the cube's direction in A's hand against the record. The value after arm B has left stands beside it.
4. In a single branch an axis with less than 0.1 degrees of angle gets no followed part; it still counts in the sums.

## Reach and gaps (static, `aim_geometry.py`, `results/aim_geometry_2026-12-24.json`)

All five targets are reached. The hand moves by 0.9 to 3.0 mm. Smallest real gap on the way in, with both hands closed and while arm B leaves: 12.0 mm (12.1 with angle zero; the page asks for 10). Taken with a straight cube at its planned place.

## Words after step 1

REPORT, or "THE HAND DOES NOT CARRY THE CUBE: end", or STOP. Rules: page, section 6. Whatever the word: the work stops and the user decides again.
