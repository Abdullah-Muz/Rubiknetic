# Run card: aiming, step 2 (P-246)

DEVELOPMENT; UNSCORED. The trial and step 1 (P-243) are done (P-245, `results/REPORT_aim_step1_2026-12-25.json`); their run card is in `edc88419`. **Step 2 has not been started. Before the start a second reader must have checked this version.**

> Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot; it is meant to make the twist during a half turn smaller, it does not make the cube lie straighter.

Page: `DESIGN_AIM_V2.md` (`e64d63f1`), unchanged. At most 10.0 machine-hours for step 2, counted apart from step 1, failed and cut-off starts too.

## Commands

In WSL (Ubuntu-24.04), in the foreground:

```bash
cd /mnt/c/dev/Rubiknetic_wt_d62_design/experiments/D62_g4_repairs
PY=/home/fwdev/.venvs/rubiknetic/bin/python
$PY -B aim_launch.py --step step2 --dry-run                                        # starts nothing; prints the checksum of the programs
$PY -B aim_launch.py --step step2 --approval P-246 --reviewed <checksum>           # the run; the same command goes on after a stop
```

`<checksum>`: the one the second reader has written down. Every other step is refused, the trial and step 1 too.

## What it does

| Job, in this order | Half turns | Simulated seconds | Hours as in step 1 (13.4 s) | Page, usual (15 s) | Slow (22 s) |
|---|---|---|---|---|---|
| step2_s28167 | t2 | 104 | 0.4 | 0.4 | 0.6 |
| step2_s28166 | t4 | 152 | 0.6 | 0.6 | 0.9 |
| step2_s28171 | t2, t10, t14 | 543 | 2.0 | 2.3 | 3.3 |
| step2_s28169 | t2, t6, t16, t18 | 734 | 2.7 | 3.1 | 4.5 |
| **together** | nine | 1533 | **5.7** | 6.4 | 9.4 |

Memory: about 0.7 GB for the replay (rounds' records), at most about twice that while a branch runs; it does not start below 5000 MB. Disk: some 20 MB; 500 GB are free.
Files called `SEALED_...` hold the twist. **Nobody opens them.** After the last job the reading program does, and writes `out/aim/REPORT_step2.json`. The launcher prints where it lies, not what it says. It is committed unchanged; then the work stops and the user decides.

## If it is ended from outside

- **The longest piece without a break is step2_s28169: about 2.7 hours, slow 4.5.** Lost is only the running job, from its start; finished jobs stay.
- **Ctrl-C, `kill -TERM`, a closed window:** the replay and its branch are ended too, the time is written down. Exit 3.
- **Killed without warning** (as on 2026-12-24 by the low-memory protection): the kernel ends the replay and its branch at once. At the next start the lost time is counted up to the last sign of life (every 15 s) and gets a line of its own in `HOURS_step2.jsonl`. Nothing has to be added by hand.
- **Should a replay still run,** the start is refused with its process number, and its time keeps counting.
- **Go on:** the same command. The interrupted job begins from its start; its old files are renamed, not read. The third interruption of a job pauses the work.
- **At 10.0 hours** the running job is ended (exit 2). The sealed files stay closed.

## Exit codes and what follows

| Code | Meaning | What to do |
|---|---|---|
| 0 | all done, report written | commit the report unchanged, stop, tell the user |
| 2 | refused, or the hours are used up | read the reason |
| 3 | stopped from outside | same command again |
| 4 | a replay or branch was killed from outside (memory?) | look at the memory, same command again |
| 5 | program error, or a replay not equal to its record | nothing further. Repair in the open, new commit, new look, new checksum |
| 6 | hard stop | the work ends here and is reported by kind; the sealed files stay closed |
| 7 | something could not be saved or read | as 5. If only the report failed: the same command makes only the report again |

## Words after step 2 (page, section 6; unchanged)

LESS TWIST IN SEEN TOURS / DOES NOT HELP / NOT DECIDED, or STOP. Over all 13 half turns of both steps.

## For the second reader: what the page leaves open

1. **Range of the slope.** The page says "whole 95 % range", whole tours drawn. The program uses the function that the page's numbers were made with (`aim_numbers_v2.py`, 300 draws, fixed seed), line for line. The report also gives the range over all 46,656 possible draws and says whether both agree. The first one decides.
2. **Hours used up before all nine are done:** version 2 of the page says nothing. (Version 1: the last tour falls away and the word is NOT DECIDED.) The program gives **no word** and leaves the files closed; then it has to be decided.
3. **After a hard stop** the twist is not read out either; the page does not say more than STOP.
4. **s28171 t2** was already flown in the trial. P-246 names it, so it is flown again. The trial's branch is not one of the 13; the reading program only says whether both are the same.
5. **"After the next handoff"** is read in arm B's hand, which then holds the cube. s28169 t18 has no next handoff, so that line rests on 12 half turns.
6. **Lost time:** each job is reckoned with 22 s per simulated second before it may start. If more than about 2.5 hours are lost before the last job, its start is refused although 13 s would do. This is step 1's rule, unchanged.
7. **Rehearsed only with played-back data, never in the simulation:** a branch that flies to the end of its tour (s28169 t18), and the death signal inside a real replay (it was tested with real processes and a real kill, but with a stand-in for the simulation).

## Reach and gaps (static, `aim_geometry.py`, `results/aim_geometry_step2_2026-12-25.json`)

All nine targets are reached. The hand moves by 0.3 to 3.0 mm. Smallest real gap 12.1 mm (the page asks for 10), with a straight cube at its planned place.
