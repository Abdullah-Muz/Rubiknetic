# Independent reading of the G4 gap check (D64)

2026-12-26. Read: branch `g4-plan-gap-check` at `96820eb2`, folder `experiments/D64_scored_plan_checks`; log rows P-239, P-261. Labels: `FACT`, `INFERENCE`, `PROPOSAL`.
MuJoCo was not loaded, nothing was simulated, and neither the author's program nor his tests were run. All numbers here come from stored plans, stored results and the stored records of round 3 (PR3), by programs of my own.

## 1. Verdict

**The gap check is sound and can be used on the scored plans. "No path touches in the 28 plans" stands.** Two things must be corrected first, both in words:

1. **The warning about round 3 (README section 6, P-261) does not hold.** The stored records do contain the forces of B's fingertips. In all 60 roll backs they are zero.
2. **One planned posture is missing:** both hands closed on the cube. With the two-layer grip only 1.95 mm lie between the fingertips of the two arms there. With the one-layer grip, which all scored tours use, it is 12.95 mm.

Of the 12 text corrections 4 may be applied as they stand, 8 need a change (section 6). One correction is missing.

## 2. "No path touches": supported

**Independent evidence, which was missing until now (`FACT`).** I calculated gaps a second way without MuJoCo: joints from the plans, own forward kinematics from the robot's XML, corner points from the shape files, own distance between convex bodies. My kinematics meets a grasp place stored in a plan within 0.0002 mm.

| Gap | D64 | Own calculation |
|---|---|---|
| Transit 528151 step 12 to the table, with / without extra hull | 10.285 / 13.448 | 10.285 / 13.448 |
| Transit 528146 step 28 between the arms, two layers, with / without | 14.267 / 15.785 | 14.267 / 15.786 |
| Carry 528146 step 4 to the stand | 0.613 | 0.613 |

- For all 59 different transits and carries of the 28 plans I compared the smallest gap to the table, to the stand and (transits) between the arms at both grip depths: 200 values. **190 agree within 0.001 mm.**
- The other 10 are not comparable. All are gaps to the stand in transits; D64 has 27.1 mm there, my arm A alone 50 or 53 mm. `INFERENCE`: the near part is arm B, which I had left out of that number.
- Not recalculated: an arm to itself, arm to cube, and the paths on which B moves.

**Between two postures.**
- `FACT`: in the 59 transits and carries no point of arm A moves more than 11.0 mm from one posture to the next (median of the paths' largest steps: 4.5 mm).
- A contact between two postures needs a motion of at least the sum of the two gaps. For the gaps to table and stand and between the arms, all these paths are therefore free between the postures too, **except the known carry past the stand** (0.6 mm; D10 only, excluded since P-188).
- At the two transits of the table, with steps ten times finer near the smallest place, the gap falls by 0.002 mm (table) and 0.07 mm (between the arms). The carry stays at 0.613.
- Turn, every 10 degrees: smallest gap 12.95 mm. `INFERENCE`: no point of a closed hand moves more than 13.4 mm in 10 degrees, less than twice the gap, so nothing is missed.
- README section 7 ("a gap of 1 to 3 mm does not prove...") is right, but too modest for everything else.

**Which shapes and pairs are left out.** I went through `seq_tour.py` phase by phase.

| Left out | Weight |
|---|---|
| **Both hands closed on the cube** (end of H2/R2 until H4/R4). README names "opening and closing" as not measured, but not this posture or its size. Closing moves the fingertips about 8 mm forward, so the open hand measured there (9.1 mm) is not the worst case | **To be added.** Own calculation, A at `n-x`, B at `n+x:y+y`: **1.95 mm** with two layers, 12.95 mm with one. All other hand-overs: 12.5 mm or more. The 1.95 is known (`D26_handoff_pilot/d22_straddle/README.md:43`) and occurs in at least 33 hand-overs of the D10 and PR2 two-layer tours |
| An open hand's fingertips along the cube while it leaves or arrives (roles "grasp") | Small. Geometry gives about 14 mm per side. `FACT`, PR3: a free hand's fingertips have no force on the cube in H1, H5, P1, R1, R5, T1, TP, TA and TR (all stored samples) |
| The extra hull of the own finger beside the held cube (`finger_hull_cube`, 0.025 mm) | None: not in the simulation; written down but not judged |
| Neighbouring links, parts within one hand | None: touch by design |
| Fingertips against the layer that the other hand turns or holds | Small: one-layer depth is 14 mm of 19 |
| Repeated receives, stops, fault tours | Named in the README; right |

The search that stops early (`Real.look`) is correct: its lower bound is a true bound, and penetrations are handled.

`PROPOSAL`: add one row per hand-over, "both hands closed", to `gap_measure.py`. If the program is not to be changed any more, one sentence in README section 7 is enough, because the scored tours have 12.95 mm.

**Wording.** "None left out" (README section 1) should read "none of the measured kinds of path left out".

## 3. B's open hand: the geometry is right, the conclusion is not

**The 2.23 mm** (42.5 less 28.475 times the square root of 2) is right for the planner's scene and for the real fingertip there. Three things differ in the simulation:

| | Effect on the gap |
|---|---|
| The simulated cube has rounded edges of 2.5 mm (P-80; `hold.py:92`), the planner's cube is a sharp box. The edge is 39.23 mm from the axis, not 40.27 | **+1.0 mm: 3.3 mm** |
| The hand rolls back while it still opens. In half turns the first edge passes after a third of a second | up to -0.8 mm |
| Hand and cube are not exactly in line | see below |

**What the PR3 records show (`FACT`; 60 turns, 10 tours).** The trace files (`run/results/PR3/*.trace.npz`) hold, every 5 ms, the force of each fingertip on the cube and the place of the cube in B's hand.

- **Force of B's fingertips during the roll back: 0 in all 12,060 samples of all 60 turns.** The last force is at most 0.13 s after the command to open.
- Across the edge, in the direction that counts, the cube was off by 0.72 mm (median), 1.31 mm at most.
- Smallest gap calculated from these places and the hand's opening: **1.4 mm** with rounded edges (median 2.4), 0.4 mm even with a sharp cube. Tilt is not included; it would cost about 0.5 mm per degree.

**Why the 2.7 mm misled.** `armB_track_err_mm` is the largest error over settling, gripping, turning under load, opening and rolling back, in any direction, measured to the hand's target and not to the cube. Only 4 of 60 turns exceed 2.23 mm at all. The author says that time and direction are unknown; the files answer both.

**To be corrected:**
- README section 6 and P-261: "the records do not count fingertip contacts" is wrong for the trace files. "Contact is neither shown nor ruled out" and "may brush" should go.
- New wording: "In the 60 turns of PR3 no fingertip force was recorded during a roll back (every 5 ms); the smallest gap worked out from the recorded positions is about 1.4 mm."
- P-261 is not rewritten; a new row should correct it.

What remains true: the margin is small, and nothing in the planner guards it. The same look costs nothing after the scored run, because the trace files are written anyway.

## 4. The comparison with the reference

`FACT`: it is the same method, as the author says, and shows only that nothing was broken. The three spoiled plans show that touching paths are found, not that gap values are right. The second way in section 2 now does that for table, stand and between the arms.

## 5. The author's proposals

- **A1 (report, keep the plan, only "touches" to the user): agree, with two additions.** `PROPOSAL`:
  1. Say before the scored plans are seen what happens if one touches (for example: counted as a draw that cannot be compiled, next replacement). Otherwise the rule is made with the plan in view.
  2. Also bring gaps **below 5 mm** at the one-layer grip to the user, without changing the plan. Following errors are 1 to 3 mm, and G6 already uses this limit. In the 28 plans that would have named only the three excluded carries.
  - B's roll back (2.2 mm in every turn) is named once and left out of rule 2.
- **B (the one-layer grip counts): agree.** At that depth 6 paths lie below a limit: the three excluded carries and three transits at the table.
- **C (no new limits): agree.** A limit made now would come after looking at the results.
- **D (no change to the controller): agree,** and the records now support it. The sentence for the limits has to change (correction 12).

## 6. The 12 text corrections

| No. | Right? | Needed? | Apply |
|---|---|---|---|
| 1 | Yes | Yes | **As it stands**, once D64 is on `main` (it names a file there) |
| 2 | Yes | Yes | **As it stands** |
| 3 | Partly | Yes | **Not yet.** It replaces a registered start check, has an open field and depends on E1. It warns only for E1A, but **E1C, the recommended option, uses the same rule** on the same stored values and needs the same sentence |
| 4 | Yes | Yes | Change: line 560 also says "any threshold in (1.2, 31.8] mm gives the same set". Really the next carry has 22.8 mm, not 31.8. The 10 mm limit and the set of edges stay |
| 5 | Numbers right | Yes | Change: 13 of 221 counts both grip depths. Add "4 of 205 at the grip depth flown" |
| 6 | Yes, 29.0 and 28.4 confirmed in the stored results | Yes | **As it stands** |
| 7 | Yes | Useful | Change: for the carry in this table (`n-y to n+z`) the arms come as near as 22.8 mm in the 28 plans, not 60 or more |
| 8 | Yes | Yes | **As it stands** |
| 9 | "Smallest real robot-cube 9.9 mm" is wrong beside the 2.2 mm of the open hand | Yes | Change: "on the same kinds of path"; turn sweep 12.95, so 13.0 or 12.95 |
| 10 | Too weak | Yes | Change: in all 168 measured turns the arms come as near as **12.95 mm**, where the planner's list says 60. `INFERENCE`: "at least 28 mm" is wrong, not only unproven. For line 163 the note is enough |
| 11 | **Wrong in its last sentence:** the other carries were measured | Yes | Change: `n-y to n+z` 22.8 instead of 31.8; `n-y to n-x` 23.6 instead of 35.2; `n-x to n+z` 26.4 instead of 53.4. Lines 97, 157, 178 and 179 repeat the 31.8 |
| 12 | **No**, see section 3 | Yes, in new words | New: "After every turn arm B's open fingertips pass the cube's edge with 2.2 mm to spare by geometry (3.3 mm with the rounded edges of the simulated cube). The planner does not check this. In the 60 turns of PR3 no fingertip force was recorded during a roll back; the smallest gap worked out from the recorded positions is about 1.4 mm" |

**Missing (needed):** `PREREG_REV3_CANDIDATE.md:487`, the carry stand gate. The proposal leaves the line because it names only the limit. But the gate reads the same contact list (`precheck.py:187`) and can also be too large: 0.86 for 0.61 mm, 31.8 for 22.8 mm. Add: "measured with the planner's contact list, which can be too large (P-239)". The verdict of the gate does not change for any carry in the 28 plans.

"The planner finds every collision" (page head) should be "found every collision tried (189 of 189)".

I compared the quotes in `PREREG_REV3_CANDIDATE.md`, the G7 draft and the READMEs of D22, D26, D28 and D35 with `main` at `c04f7164`: text and line numbers fit.

## 7. Not checked, and for later with MuJoCo

Not checked: the tests and the plan list (`plan_table.py`) beyond a first reading; the checksums and the going-on after an interruption; whether the plans come from the frozen planner (NR2); the direction of quarter turns; the real motion except the roll backs and the fingertip forces of PR3.

Later, when MuJoCo may be loaded (short, none blocks the use of the program):
1. The author's 32 tests once in a second person's hands.
2. A row "both hands closed" for each hand-over, against 1.95 and 12.95 mm.
3. The roll back with the simulated cube (rounded edges) in place of the box, against 3.3 mm.
4. An arm to itself and arm to cube on a few paths, by a second way.

Slip of mine: I started one bare `python -` in Windows by mistake, against the rules. It did nothing, was stopped after two minutes, and no Python was left running.
