# Blind test of the usual slide: which tours count, fixed now

2026-12-24. `PROPOSAL`; DEVELOPMENT; UNSCORED. Written before any of these tours exists. Tool: `blind_slide_test.py`. **It costs no simulation:** the tours are made for G4 anyway, and their records are only read.

**The table is frozen:** `results/expected_slide.json`, SHA-256 `25680295def27c9896b2bedf6b389b54240277bee7d96eb7f284adb61af2b577`. The tool refuses another one. (Until revision 9: `59f55e3d...`. The slides are the same numbers; the file now also names the robot file, the cube's model and five more programs.)

## Which tours

**The first ten tours, in the order of their numbers, of G4's next regular run that starts after the commit of this file** (the scored run, or a further pilot, whichever comes first). Hold c1, no injected fault. All of their carries count, also in tours that stop, up to the stop.
- **A lost cube counts as a failed carry** (rule fixed on 2026-12-24, before any of these tours): a carry after which the cube is no longer in the gripper, or one that the robot's own loss rule stopped. It is named, and the test is FAIL, whatever else holds and whatever the cause was. The cause goes to the user with it.

- Fewer than 40 carries in ten tours: INCOMPLETE; then the next ten are added, once. (PR3 had 51.)
- **They do not count:** repeats of tours that made the table (the proof tour s28163 of D63), the straight-cube test, tours with faults, single development tours.
- The records are opened for this only after G4's run is finished and judged, so that nothing here can touch G4.
- The tool takes robot, versions and commit from the run's own manifest, the programs from git at that commit, and hold and fault from each record. Tours that do not count are listed with the reason.

## If G4's repairs void the table first

This is likely: every repair drafted for G4 changes `seq_tour.py` or the robot. Then the tool says NOT A BLIND TEST, and **one of two things happens, decided and written down with its reason before any record of the new run is opened:**

1. **New table.** Made from the first ten tours of G4's next regular run with the repaired robot, frozen by its hash, tested on the next ten by the same lines. This costs no simulation only if that run has 20 tours or more; otherwise the test waits for the run after it, and S7 with it.
2. **Same table, version added openly.** Only if a second reader confirms from the text of the change that it cannot touch a carry (robot, grip, way, speed, contact). Then this blind test stays as it is.

**Without a passed blind test the table is not used in S7.** Then only the fallback is left (slip in carries is not checked, and the claim says so), or waiting.

## What must hold

| Line | Value | Why |
|---|---|---|
| every carry of a known kind beside its expected place | at most **0.5 mm and 0.5 degrees** | so far at most 0.31 mm and 0.28 degrees. 0.5 mm more still leaves room in the 1.5 mm for the camera's error of 0.70 mm |
| carries of an unknown kind | at most 5 % | each costs a measurement; 4 % so far, none in PR3 |

A lost cube: none.

**PASS:** the table may be used, if row 1 is answered with yes. **FAIL:** it is not used, and the numbers go to the user with row 1; nothing is adjusted and tested again on the same tours.

**What it does not show:** that the slide does no harm, and that cameras see it. For the second, slip pairs across a carry with real pictures are needed (S5).

## Repair of the tool, 2026-12-31 (before any run on a new round; no line and no table changed)

Three gaps, found by reading what G4's `run.py` writes. No record of round 4 was opened for it, and the tool has not been run on that round: which table is tested, and on what, waits for the user (`BLIND_TEST_SLIDE_CHOICE_DRAFT.md`, branch `g5-perception-kickoff`).

| Before | Now |
|---|---|
| a void start has no poses: the tool ended with an error | named, INCOMPLETE |
| a record without `hold` (crash of the tour program), or of another commit, was left out and **the next number took its place** | the ten tours come from the run's manifest by their numbers; one without a usable record is named, no other takes its place, INCOMPLETE. What is already seen to fail stays FAIL |
| the plan was read from the path in the record, its checksum was not compared | read from git at the run's commit; if the checksum is not that of the record and of the manifest: REFUSED, nothing is judged |

The next ten tours are opened only if the first ten are all usable and hold fewer than 40 carries. "Tours that do not count" are now only those that the manifest itself names otherwise (another block, another hold, a planned fault); a named tour that made the table makes the whole test NOT A BLIND TEST.
Tests: `test_blind_slide_tours.py`, made-up records only.
