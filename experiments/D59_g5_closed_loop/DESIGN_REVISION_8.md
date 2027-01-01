# D59 revision 8: slip in carries is tested, with the usual slide in the reference

2026-12-24. DEVELOPMENT; UNSCORED; NOT IN FORCE. No MuJoCo, render or simulation. The limits kept their numbers, *but are measured from another place (corrected in revision 9)*. Reviewed: `f89acc37`; repairs in `DESIGN_REVISION_9.md`. Evidence, limits and draft rows: `SLIP_ACROSS_CARRIES.md`, section 9.

## What changed since revision 7

| Where | What |
|---|---|
| `expected_slide.py` (new), `results/expected_slide.json` | the usual slide for each kind of carry, from D10, PR2 and PR3; both files are in the pinned code list |
| `slip_interface.py` | the detector adds the usual slides on the way of the gripper to its reference. A move that is not known: UNKNOWN until the grasp ends |
| `frozen_reader.py` | the same for the scorers; `slip` now also gets the looks in between |
| `loop_records.py`, `loop_rescore.py`, `reread.py` | references per grasp again, as until revision 6; the first look after a carry is a needed check |
| fallback of revision 7 | switched off: `expected_slide.NEW_REFERENCE_AFTER_CARRY`, `loop_rescore.CARRY_BEGINS_ANEW` |
| `frame_store.py` | the simulator's slip is counted beyond the usual slide as well (a duty of W-6) |
| `slip_in_records.py` | saves the smallest slide too: 0.69 mm |

## How often a needed check could not be measured (section 2 of revision 7, new numbers)

About 9 needed checks and 12 poses for each clean tour (`INFERENCE`, equal and independent chances):

| Missing poses | H8 (10 of 12) reached by this condition alone |
|---|---|
| 4.1 % (all that is excluded today) | 9 % |
| 1 % | 85 % |
| **0.4 %** (0 of 750) | **98 %** |

To this come carries of an unknown kind: none in PR3, 2 of 122 on steps that G4 still uses.

## Tests

One light process at a time, because the straight-cube test was running.

| File | Result |
|---|---|
| `tests/test_d59_revision7.py` (now also for revision 8) | 40 passed: a harmful slip in a carry, along each axis and both ways, for each kind in the table, by detector, frozen reader and whole made-up tours |
| `test_review_attacks.py` | 32 passed, 3 strict expected failures: B1, and **C5 (twice), back in its first form**; revision 7 had rewritten it |
| `tests/test_d59_monitor.py`, `test_review_attacks_3.py` | 41 passed, 1 skipped. The older CF4 numbers are back (2 named, 1 stopped). One helper of the review got the new argument of `slip` |
| the tests of T1, T2 | passed |
| `test_review_attacks_2.py`, `tests/test_d59_frozen_reader.py` | passed; 5 skipped (saved pictures not at hand) |
| `test_review_revision4.py`, `test_review_revision5.py`, `tests/test_d59_revision4.py`, `tests/test_d59_revision5.py` | only the cases about slip, code list, calibration, H8, S1, S5, T1, T2 and one registered run: passed. The others last ran on revision 7 |
| `tests/test_d59_revision6.py` | not run again on revision 8 |
| `tests/test_d59_loop.py` | **not run** (excluded) |
