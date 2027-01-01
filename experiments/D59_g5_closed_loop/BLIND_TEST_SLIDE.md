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

Two rounds on one day: three gaps found by reading what G4's `run.py` writes (`ee1634e5`), then F1 to F8 of a second reader (`REVIEW_BLIND_TOOL_2026-12-31.md`, `3e966970`, branch `g5-v3-review`). No record of round 4 was opened for it, and the tool has not been run on that round:
which table is tested, and on what, waits for the user (`BLIND_TEST_SLIDE_CHOICE_DRAFT.md`, branch `g5-perception-kickoff`). **Where this section and the text above differ, this section counts.**

| Before | Now |
|---|---|
| "G4's next regular run"; any run with ten clean c1 tours would do | only G4's scored run: mode `scored`, block G4-1, tours 33000 to 33019, all c1 without a planned fault. Compared with the manifest before any record is opened, otherwise NOT A BLIND TEST. The result names the run's commit and the hashes of manifest and table |
| a record without `hold` (crash), or of another commit, was left out and **the next number took its place**; a void start ended the tool with an error | the ten tours are fixed by their numbers. One without a usable record is named, no other takes its place, INCOMPLETE. What is already seen to fail stays FAIL |
| the plan was read from the path in the record, nothing was compared | plan from git at the run's commit; its checksum against manifest and record, its operations and meta data against what the tour itself wrote down; every record against the run's `LEDGER.txt`. Anything that does not belong together: REFUSED, **before the first carry is read** |
| a carry without poses in the record disappeared silently | carries found and planned are printed for each tour. In a tour that ran to its end they must be equal; in one that stopped, every carry before the stop must be there. Otherwise the tour is not usable |
| a cube lost in a tour whose poses cannot be read was not counted | the robot's own stop in the carry is asked first: FAIL |
| a value that is no number counted as "at its place" | beside the line |
| an error of the program ended with code 1, which meant FAIL | 0 PASS, 3 FAIL, 2 everything else; an error is named ERROR |

**What follows from INCOMPLETE** (`PROPOSAL`, as in the page with the choice): because of too few carries in ten usable tours, the next ten are opened, once. Because of a missing or unusable tour: **the table is not used, and there is no second test on this run.**
After REFUSED or ERROR nothing is judged. If the cause is the tool and it is changed after the first scored tour has flown, the test is not blind any more and the table is not used.

Tests: `test_blind_slide_tours.py`. Records made up, but for an excerpt of one round 3 record and its plan (`fixtures/`; that tour made the table).
Not checked by the tool: after G4's freeze the fields that `run.py` writes have to be looked at once more, because freeze patches change that file.

## The renewed table (P-308, 2026-12-31; way 1). Where this differs from the text above, this counts

`FACT` unless marked. UNSCORED. Made by `round4_trial.py`, committed (`c993dbfc`) before its first run and before any slide of round 4 was opened; row P-308 was pushed before that. Whole result: `results/round4_trial.json`.

| File | Role | SHA-256 of the file | SHA-256 of the numbers |
|---|---|---|---|
| `results/slide_table_renewed.json` | from D10, PR2, PR3 and PR4 (36 tours); **decides** | `f5ffb4ffcc63829acbddd8a3f1c500c8050ae9e9027f729d5bb06518c3adde0e` | `ad7b8db3df612917cfb0be5991c8f77e8eb8d089039b10050101bfb6016bf91e` |
| `results/slide_table_2026-12-24.json` | the old numbers, with today's tour program named; tested on the same tours, reported, **decides nothing** | `5edc63992afc0afdbd5fb47173f38439c469331835ee106c4f06d948ec92e236` | `1a6bfb3022701fe9a078af5fd51de6fcbc4b1c9710671716362c67531e3cc9d2` |

`results/expected_slide.json` stays as it is until the test is passed; then the renewed table takes its place with exactly these numbers.

- **Old numbers against round 4:** 47 of 47 carries in 10 of 10 tours, all of known kinds; at most 0.23 mm and 0.18 degrees beside the table (lines 0.5 and 0.5). This is a trial, not the blind test: round 4 had been opened before.
- **Made-up slide of 0.6 mm** in one tour, along each axis of the gripper: FAIL all three times, in the right carry.
- **Joined (B5):** yes. The renewed numbers differ from the old ones by at most 0.010 mm and 0.015 degrees. So the renewed table makes passing hardly easier; the choice between the two tables matters little (`INFERENCE`).
- The old table came out again from its records number by number.
- **Found by the trial and repaired (tool, before any scored tour):** the plans were not found when the run's commit has the suffix that `run.py` writes for a practice round. Also repaired before the trial: L2 (any error in one tour keeps what was seen in the others) and L3 (a carry without a number is beside the line, whatever its kind).
- **Second reading** (`REVIEW_SLIDE_TABLE_2026-12-31.md`, `3378759b`, branch `g5-v3-review`): deviations and renewed numbers come out the same by his own calculation. Repaired after it: the old table is tested only if the carries were looked at anyway (T1); carries after an aimed receive are reported apart, decide nothing (T2; round 4: 10 carries, at most 0.16 mm and 0.18 degrees; the other 37: 0.23 mm and 0.13 degrees).
- **The old table comes from 26 records, not 25 tours** as P-308 and the choice page say (s28149 counts up to the loss of its cube) (T3).
- The most frequent kind of carry (`+y +z to +x +y`) has two heaps about 0.27 mm apart along x. Harmless for the line of 0.5 mm, but "always the same" hides a second cause that nobody knows (T4).
- After the freeze: `run.py`'s fields have to be looked at once more, and the tour program must still be the one that both tables name (`65a46f0d`).
