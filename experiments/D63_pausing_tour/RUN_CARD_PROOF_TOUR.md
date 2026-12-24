# Run card: the one real proof tour of the pausing version

2026-12-24. DEVELOPMENT; UNSCORED. **Not to be run without the user's yes. It has never run, and it is switched off** (`pausing_source.ENABLED = False`).

## Question

Is a G4 tour with a pause before every operation the same tour, bit for bit, as the stored one without a pause?

## Which tour

`s28163` of round 3 (c1; 2.16 hours then). `FACT`: finished, no fault, no retry; 28 operations, among them 6 carries (4 before a receive by arm B, 2 before a turn), 2 sideways turns; it does not begin with a carry. So all kinds of transition occur. 29 pauses: one before each operation, one after the last.

## Before it may start

1. The user's yes.
2. G4's freeze is over, or the user says that it may run before. No file of G4 is changed either way.
3. A second look at the repaired version (package 4 in `DESIGN.md`), then `ENABLED = True` in a commit of its own.
4. The list of MuJoCo's data in `proof_tour.py` (`DATA`) checked once against the installed version. `ASSUMPTION`: it was written without MuJoCo. A wrong name stops the tour in the first minute.
5. A checkout with the round-3 files: G4's `seq_tour.py` must be blob `6d77ad2e` (checked by the program), and the magnet tables `experiments/D8_alignment/results/tables`, which are not in git, must be there.
6. No other long run on the machine; at least 5000 MB available.

## Command

In the Linux part, from the checkout; one process, nothing beside it:

```
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
R=/mnt/c/dev/Rubiknetic/experiments
/home/fwdev/.venvs/rubiknetic/bin/python -B experiments/D63_pausing_tour/proof_tour.py \
  --record $R/E9_scored_g4/pilot_r3/run/results/PR3/s28163.json \
  --plan $R/D28_g4_planner/results/compiled/pilot_r3/seq_528163.json \
  --out NEW_FOLDER --go
```

Without `--go` it only looks at the stored files and their hashes (tried: accepted). The stored files are only read.

**Time:** about 2.2 hours (`INFERENCE`: 1.9 to 2.8 at the speeds of the ten tours of round 3). **Memory:** 0.65 to 1.1 GB.

## What is compared

| | How |
|---|---|
| trace: every tenth step, 28 columns (poses, forces) | bit for bit |
| all robot signals at 200 Hz with their noise | bit for bit |
| every field of the record, with the magnets' count of force calculations | equal, except where the plan came from, program, pauses, and what the runner adds (`same_tour.py`) |
| at each pause: data, controllers, magnets with their list of neighbours, model, global settings | before = after |

**Not compared, because the stored tour does not hold it:** the commands themselves (`d.ctrl`) and how often the magnets' list was renewed. A difference there shows in the trace at the latest a few steps later.

## What each result means

| Result (`comparison.json`) | Meaning | Then |
|---|---|---|
| **identical, finished** | the program with pauses is the program without them, at every kind of transition. The words "the G4 controller with a pause" are covered for this version (hash in the record) | next: the same tour with the real work in the pauses |
| only fields of the record differ, trace and signals are equal | the motion is the same, the book-keeping is not | name each field and its cause; not passed until then |
| trace or signals differ from a certain row on | the pause changes the tour, **or** this machine no longer repeats the old tour | repeat G4's own version of the same tour once (2.2 h). Equal to the stored one: the fault is in D63. Not equal: machine or libraries have changed, and D63 is not judged |
| `NotStill` | something moved while the tour stood still; the message names it | a fault of the program; nothing is proven |
| safe stop "the plan does not fit the tour" | the check on entry refuses a plan that G4 carried out | the tolerances (0.2 rad, 5 mm, 5 degrees) are wrong for real data; correct them openly, run again |
| an exception in the first minute | most likely a name in `DATA` | correct, run again |

**It does not show** that pictures, reader, solver and compiler leave the tour alone (second tour), that a plan from a reading is right, or anything about success rates. One tour; no statistics.
