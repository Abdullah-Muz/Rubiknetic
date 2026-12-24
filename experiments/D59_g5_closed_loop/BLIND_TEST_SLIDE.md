# Blind test of the usual slide: which tours count, fixed now

2026-12-24. `PROPOSAL`; DEVELOPMENT; UNSCORED. Written before any of these tours exists. Tool: `blind_slide_test.py`. **It costs no simulation:** the tours are made for G4 anyway, and their records are only read.

**The table is frozen:** `results/expected_slide.json`, SHA-256 `59f55e3d0b9e6ec5d4c8f7363133600883048cf233852d6dc1296aa80208957e`. The tool refuses another one.

## Which tours

**The first ten tours, in the order of their numbers, of G4's next regular run that starts after the commit of this file** (the scored run, or a further pilot, whichever comes first). Hold c1, no injected fault. All of their carries count, also in tours that stop, up to the stop.

- Fewer than 40 carries in ten tours: INCOMPLETE; then the next ten are added, once. (PR3 had 51.)
- **They do not count:** repeats of tours that made the table (the proof tour s28163 of D63), the straight-cube test, tours with faults, single development tours.
- The records are opened for this only after G4's run is finished and judged, so that nothing here can touch G4.
- **If robot, grip, carry time, compiler or tour program has changed** (Way II, repair P), the tool says NOT A BLIND TEST: the table is void. Then the same rule holds for the new one: made from the first ten tours, tested on the next ten.

## What must hold

| Line | Value | Why |
|---|---|---|
| every carry of a known kind beside its expected place | at most **0.5 mm and 0.5 degrees** | so far at most 0.31 mm and 0.28 degrees. 0.5 mm more still leaves room in the 1.5 mm for the camera's error of 0.70 mm |
| carries of an unknown kind | at most 5 % | each costs a measurement; 4 % so far, none in PR3 |

**PASS:** the table may be used, if row 1 is answered with yes. **FAIL:** it is not used, and the numbers go to the user with row 1; nothing is adjusted and tested again on the same tours.

**What it does not show:** that the slide does no harm, and that cameras see it. For the second, slip pairs across a carry with real pictures are needed (S5).
