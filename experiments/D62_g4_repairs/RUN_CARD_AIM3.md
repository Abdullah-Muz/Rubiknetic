# Run card: aiming, step 3 (P-260)

DEVELOPMENT; UNSCORED. Page: `DESIGN_AIM_V3.md`. **Nothing has been started: no plan, no trial, no tour.** All of it runs in a WSL window (Ubuntu-24.04) **of its own on the desktop,** not inside a Claude Code session: there the low-memory protection ended step 2 twice.

> Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot; it is meant to make the twist during a half turn smaller, it does not make the cube lie straighter.

## Before the first start: the second reader

The reader writes `docs/REVIEW_AIM_V3_PROGRAMS.md` on the branch `g4-decision-audit`. If the reader agrees, it holds a line of its own:

```
AGREED <checksum>
```

The launcher looks for exactly this line (local branch or `origin`) and refuses without it. Any changed program file changes the checksum and needs a new look.

## Commands

```bash
cd /mnt/c/dev/Rubiknetic_wt_d62_design/experiments/D62_g4_repairs
PY=/home/fwdev/.venvs/rubiknetic/bin/python
SUM=<checksum>

$PY -B aim3_launch.py --step trial --dry-run                                         # starts nothing; prints the checksum and what is missing
$PY -B aim3_launch.py --step trial --approval P-260 --reviewed $SUM                  # 1. about 0.6 hours
$PY -B aim3_launch.py --step plans --approval P-260 --reviewed $SUM                  # 2. about 3.5 hours; prints the sha256 of aim3_fixed.json
```

3. **Commit `aim3_fixed.json` and the folder `aim3_plans/` in one commit on `g4-repair-design` and push.** Look at `replaced` and at the angles before; nothing in them may be changed by hand. Then:

```bash
$PY -B aim3_launch.py --step tours --dry-run --fixed <sha256>
$PY -B aim3_launch.py --step tours --approval P-260 --reviewed $SUM --fixed <sha256>  # 4. about 28 hours; the same command goes on after every stop
```

## Hours and memory

| | As in step 1 | Usual | Slow |
|---|---|---|---|
| trial | 0.5 | 0.6 | 0.8 |
| ten plans with gap checks | 3.4 | 3.4 | 4.5 |
| ten tours, 2.5 to 2.8 (slow 4.1) hours each | 24.9 | 27.8 | 40.8 |
| together, limit 48 | 28.8 | 31.8 | 46.1 |

**Memory:** about 0.7 GB for a flight, at most about twice that while a copy flies (estimate from round 3 and step 2). A start needs **5000 MB available**, otherwise it is refused at once (exit 2, nothing lost). Between two flights the program waits up to two hours for memory or for another simulation of this project; that is not counted. **Disk:** about 30 MB per tour (estimate).

## What may be looked at during the run

**Yes:** what the launcher prints; `out/aim3/HOURS.jsonl`; `out/aim3/*.log` (names, times, kinds of errors); `<job>.alive` (counted seconds, written every 15 s: the sign of life); `TIME_CHECK`, `LOOK`, `STOP`, `NOT_COMPLETE`; `plans/`; `flight.json` (times).
**No, nobody:** every file called `SEALED_...`. Only `aim3_read.py` opens them. After each tour it says "complete", "ended early" with the kind, and "STOP" with the kind; after the fifth tour "go on" or "end"; the values come only in `REPORT.json`.

## If it stops

- **Ctrl-C, or the window is closed:** the flight and its copy are ended too, the time is written down. Same command again.
- **Killed without warning:** the kernel ends the flight and its copy. At the next start the lost time is counted up to the last sign of life.
- **Longest single piece: one tour, about 3 hours (slow 4.7).** Only that is lost; its old files are renamed, unread. A tour that was finished but not yet checked is not flown again.
- **After the third interruption of one tour** the launcher refuses it: a report first. If the tour is then given up, the word is NOT DECIDED (page, section 5).

| Code | Meaning | What to do |
|---|---|---|
| 0 | the step is done | trial: go on with the plans. Plans: commit. Tours: commit `out/aim3/REPORT.json` unchanged, tell the user, stop |
| 2 | refused, or not now | read the reason; "NOT NOW" and "PAUSE" say so |
| 3 | stopped from outside | same command again |
| 4 | a flight was killed from outside, probably for memory | look at the memory, same command again |
| 5 | program error; the trial differs from its record; the compiler failed | nothing further starts under these programs. Repair in the open, new checksum, new look by the reader. If the cause lay outside (for example a full disk), remove `out/aim3/BROKEN` and write down why |
| 6 | STOP, the kind stands in `out/aim3/STOP` | the test is over. The word is STOP; the sealed files stay closed; report the kind |
| 7 | something could not be saved or read | from a flight: as 5. If only the check, the look or the report failed: the same command makes only that again |
| 8 | over without being complete: 48 hours used, or ten tours do not fit after the third | the main session writes NOT DECIDED (page, section 5) without opening a sealed file |
| other | the program stopped with a message in the log (for example a plan the page does not cover) | report it; nobody decides it alone |

## For the reader: where to look first

1. `DESIGN_AIM_V3.md`, section 9, points 1 to 4: are these fair readings of the approved page?
2. `replay_aim_tours.py`: `Flight` (who gets the angle, when a copy begins and ends) and `admit` (the numbers).
3. `aim3_read.py`: `stops`, `held`, `pairs`. The rule itself is `aim_next_numbers_v2.word` and `look`, unchanged since `af02e2ed`.
4. `aim3_launch.py`: `agreed`, `committed`, `Hours`, `time_check`.

**Never shown by a test:** the real tour program with a turned main line over a whole tour, a copy of the real process under it, the compiler and the gap check inside these programs, the real memory. The trial shows branching and equality for the start of one old tour, without an angle.
