# D59 revision 9: the table of the usual slide knows what it is for

2026-12-24. DEVELOPMENT; UNSCORED; NOT IN FORCE. Answers U1 to U3 of the review of revisions 7 and 8 (`REVIEW_REVISION_4_2026-12-24.md`, last part). No MuJoCo, no simulation. The numbers in the table are unchanged. Not reviewed. Wording, upper line, rows and the question for the user: `SLIP_ACROSS_CARRIES.md`, section 10. Blind test: `BLIND_TEST_SLIDE.md`.

| Finding | Repair |
|---|---|
| **U1** an old table is not refused | the table names robot model, gripper calibration, grip force, pad friction and softness, carry time and way points, time step, MuJoCo's version, compiler, tour, handoff, arm and trial program (by hash) and the SHA-256 of its 26 records. At the start the runner compares them with the files of today, later the verdict, and the re-scorer with its own code. Registered data are refused at any difference or missing file |
| **U2** a look without a gripper pose | a gap in the way: UNKNOWN until the grasp ends, in detector and reader |
| **U3** no upper line | 2 mm for one usual slide; 4 mm and 4 degrees for the whole way in one grasp |

**Strict on purpose:** any change of the five programs refuses the table, also one that cannot touch the slide. Then somebody must look and either make the table again or add the version openly.
**G5's tour with pauses** (D63) is another text on top of G4's file; the table is bound to G4's file.

**Not built:** the whole slide is not written into the record beside the rest (review, proposal (a)); that needs a field in the record format, and all tests.

## Tests

Light runs only, because the straight-cube test was running: `tests/test_d59_revision9.py` and `test_review_revision8.py` (U1 to U3, marks removed, nothing else changed): 13 passed. From `tests/test_d59_revision7.py` the 12 cases without made-up tours: passed.

**To be run when the machine is free, on this version:**
1. `tests/test_d59_revision7.py` (whole), `tests/test_d59_monitor.py`, `tests/test_d59_frozen_reader.py`, `tests/test_d59_revision4.py`, `_5`, `_6`
2. `test_review_attacks.py` (expected: B1 and C5 twice open), `_2`, `_3`, `test_review_revision4.py`, `test_review_revision5.py`
3. `tests/test_d59_loop.py`, once, on the final version
4. the start check with the real robot model in the checkout (here only tried from outside, against the main checkout: no difference)
