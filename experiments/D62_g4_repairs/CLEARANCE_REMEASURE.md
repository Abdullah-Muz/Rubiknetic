# The gaps along the arm paths of the G4 plans, measured again

2026-12-24. DEVELOPMENT; UNSCORED. Static geometry only: no simulation step, no planner file changed, no plan compiled again. Labels: `FACT` (measured or read), `INFERENCE`, `PROPOSAL`.
Programs: `clearance_remeasure.py` (measures), `clearance_report.py` (compares). Numbers: `results/clearance_remeasure_2026-12-24.json`, `results/clearance_stand_2026-12-24.json`.

## 1. In short

1. **No path touches anything.** The only gaps below 5 mm are three carries of D10 past the lowered stand: 0.6 mm really, 0.9 to 1.2 mm believed. This carry was already known as too close and has been excluded since P-188; PR2 and PR3 do not contain it.
2. **Everywhere else the smallest gap is 9.1 mm,** and the compiler had that one right.
3. **13 of 221 transits lie below the planner's 15 mm:** three pass the table at 10.3 mm (believed 16.3), ten pass arm B at 14.3 mm (believed 22.0). The ten count only for the two-layer grip. Flown: four of the 13. No carry except the three above lies below 10 mm.
4. **The simulation logged no contact on any of these 13.**
5. **No verdict rests on a wrong gap.** Some sentences do, see section 7.
6. `PROPOSAL`: state it, leave the frozen files alone, and run this check on the scored plans before the freeze.

## 2. The fault

D22's `reach.py` (line 256) gives every part a contact margin **after** the model is compiled, but leaves `body_margin` at zero. MuJoCo 4.0.1 then drops pairs of bodies whose boxes do not touch, before it measures them. The contact list, which the compiler reads as "gap", then simply lacks the pair:
the compiler believes a larger gap, often "60 mm or more".

- **Collisions are found.** 400 random postures of both arms, 2,000 class values: 189 collisions, all seen both ways; none missed, none invented.
- **Near misses are not reliable.** In 21 of 726 such cases the list gave more than 1 mm too much, at worst 40 mm.
- The same contact list is read by the carry's stand gate (`D33 precheck.py`) and by `D35`.

## 3. All paths

28 plans (D10 6, PR2 12, PR3 10; two of PR2's were never flown), both grip depths of arm B: 2,660 paths, about 460,000 postures.
**How fine:** at most 0.01 rad per joint between two postures, as the compiler; carries too, where the compiler looked at 37 points only; the turn every 10 degrees instead of 30. Sampling the carries finer changed no gap by more than 0.16 mm.

Smallest gap in millimetres (own fingertips on the cube are not counted):

| Path | Number | Believed | Real | Below the limit |
|---|---|---|---|---|
| A's transit (checked at 15 mm, itself 10) | 442 | 10.9 | 10.3 | 16 |
| carry (10 mm, stand included) | 286 | 0.9 | 0.6 | 6 |
| B's way to a turn on ±y (15 mm) | 90 | 14.7 | 14.7 | 0 |
| B's line to a receive (no contact) | 442 | 9.1 | 9.1 | 0 |
| B's line to a turn on +x (no contact) | 78 | 14.0 | 14.0 | 0 |
| B leaves its pre-grasp (own rule) | 90 | 14.7 | 14.7 | 0 |
| B goes in to ±y (own rule) | 90 | 14.7 | 14.7 | 0 |
| the turn itself (no contact) | 168 | 14.7 | 12.9 | 0 |
| A leaves its old grasp (*not checked*) | 442 | 11.2 | 11.2 | 0 |
| A's last 40 mm to its new grasp (*not checked*) | 442 | 19.1 | 19.1 | 0 |
| B's last 40 mm to a turn on ±y (*not checked*) | 90 | 14.0 | 14.0 | 0 |

Every path of arm A and every receive counts twice, once for each grip depth.

Per kind of gap:

| Gap | Smallest believed | Smallest real | Paths where the believed gap is more than 1 mm too large |
|---|---|---|---|
| arm to arm | 9.1 | 9.1 | 1776 of 2660 |
| arm to cube | 10.5 | 9.9 | 473 of 2660 |
| arm to table | 16.3 | 10.3 | 6 of 2660 |
| arm A to itself | 10.9 | 10.9 | 0 of 2660 |
| arm B to itself | 15.6 | 15.6 | 0 of 2660 |
| arm to the stand (carries) | 0.9 | 0.6 | 280 of 286 |

The believed value is often far too large ("60 or more" where 23 to 50 mm are real). It hardly ever mattered, because the smallest gaps are mostly right.
Outside the carries the stand comes no closer than 12.1 mm to arm A, believed and real (`clearance_stand_2026-12-24.json`). So D35's 12.1 mm holds.

"B's line", "B goes in" and the turn have no limit in millimetres: the compiler only asks for "no contact". Three of the paths are not looked at by the compiler at all (marked *not checked*); they are free.

## 4. Below the planner's own limits

| Path | Plan and step | Real | Believed | Limit | Parts | Flown |
|---|---|---|---|---|---|---|
| carry | 528146 steps 4 and 12, 528147 step 4 (all D10) | 0.6 | 0.9 to 1.2 | 10 | A's left inner knuckle, stand | all three |
| transit | 528151 step 12, 528163 step 26, 528167 step 15 | 10.3 | 16.3 | 15 | A's left finger, table | all three |
| transit, only with B two layers deep | 528146 step 28, 528149 steps 13 and 20, 528154 steps 18 and 25, 528156 steps 12 and 20, 528166 step 19, 528168 steps 20 and 27 | 14.3 | 22.0 | 15 | A's right finger, B's outer knuckle | only 528146 (the other tours grip one layer deep) |

- Below 10 mm are also 221 receives with the two-layer grip (9.1 and 9.9 mm); their only rule is "no contact".
- A's finger here is an extra hull that the simulation does not have. The two transit rows are therefore on the safe side.

## 5. The ten smallest gaps

One line per kind of path; many plans use the same path.

| Real | Believed | Path | Parts | First plan and step |
|---|---|---|---|---|
| 0.6 | 0.9 to 1.2 | carry | A's left inner knuckle, stand | 528146 steps 4 and 12, 528147 step 4 |
| 9.1 | 9.1 | B's line to a receive, two layers | A's palm, B's finger | 528151 step 23; 99 paths |
| 9.9 | 10.5 | B's line to a receive, two layers | B's fingertip, cube | 528151 step 0; 122 paths |
| 10.3 | 16.3 | A's transit | A's left finger, table | 528151 step 12, 528163 step 26, 528167 step 15 |
| 10.9 | 10.9 | A's transit | A's link 2, link 5 | 528152 step 5; 17 transits |
| 11.2 | 11.2 | A leaves its old grasp | A's link 2, link 5 | 528152 step 5; 17 times |

Taken path by path, the ten smallest are the three carries (each at both grip depths, 0.6 mm) and four of the 99 receives with 9.1 mm (528151 step 23, 528153 steps 21 and 27, 528155 step 19).

## 6. What the simulation logged

The simulation logs contacts per phase, not gaps. In the 1,369 paths that were really flown, two have a logged contact, both in D10:
- s28147 step 4: A touches the stand in the carry past it (0.6 mm by geometry). In s28146 the same carry was flown twice without contact.
- s28149 step 14: the arms touch in a carry whose plan leaves at least 32 mm between them. That is the known fault of the wrong joint turn (P-193, P-195), not of the gap.

PR2 and PR3: no foreign contact in any tour. How near an arm really came cannot be read from the records.

## 7. Which texts rest on these gaps

| Text (`main`) | What it says | After the new measurement |
|---|---|---|
| `docs/VALIDATION_PLAN.md:77` | planner gives only collision-checked actions | holds: collisions are found. "15 mm" or "10 mm" must not be added |
| `docs/DECISION_LOG.md:267` (P-188), `PREREG_REV3_CANDIDATE.md:363-367, 487, 559, 1470` | stand gate of 10 mm for carries; the excluded carry has 0.9 to 1.2 mm | gate and exclusion hold; the real value is 0.6 mm in these plans |
| `experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md:457, 484, 593-594` | every scored plan passes the static checks; stored gaps are compared with 15 and 10 mm | **not true as written for the gaps:** the stored values can be too large |
| `docs/G7_TECH_REPORT_DRAFT.md:274, 280` | thresholds of 15 mm for transits, 10 mm for carries | needs "as the compiler measured them" |
| `docs/G7_TECH_REPORT_DRAFT.md:261` | poses, approaches and sweeps are collision-checked | holds |
| `experiments/D28_g4_planner/README.md:72-75, 99-105` | the same thresholds; smallest arm to arm 9.2 mm | 9.1 holds here; its 100 batch plans were not measured |
| `experiments/D26_handoff_pilot/README.md:452-453` | transit: arm to arm at least 60 mm | **wrong:** the same transit has 29.0 mm (one layer) and 28.4 mm (two layers) in these plans |
| `experiments/D26_handoff_pilot/README.md:461, 545-550`, `D33_edge_precheck/README.md:21` | 13.3 and 9.1 mm at B's retreat and line | hold |
| `experiments/D22_face_reach/README.md:97, 163`, `D35_stand_gate/README.md:44-98` | gaps in the first tours and at the stand | same contact list; only D35's 12.1 mm was measured again and holds |

`criteria.py`, `run.py` and `integrity.py` read no gap from a plan (`FACT`, searched). So **no verdict of D10, PR2 or PR3 rests on a wrong gap:** they judge contacts in the simulation.

## 8. The smallest honest correction

- `reach.py` is on G4's list of frozen files (`experiments/E9_scored_g4/run.py:138`), and so are `compile.py`, `transit.py`, `tour_plan.py`, `turn_plan.py` and `D33 precheck.py`. It is on no list of G1 or G2 (`FACT`, searched in all `run.py`).
- **Now: only state it** (`PROPOSAL`). A sentence in the decision log and the corrections of section 7. Nothing frozen changes and round 3 stays valid.
- **Before the freeze:** run `clearance_remeasure.py` on the scored plans when they are made, and report real gaps beside the stored ones. What happens to a plan below 15 mm must be decided before anybody looks. The planned comparison of stored gaps (`PREREG_REV3_CANDIDATE.md:593`) should read the real ones.
- **Changing `reach.py`** would be one line (`m.body_margin[:] = MARGIN`). In random postures that repairs all large errors (0 of 726 more than 1 mm too large), but not between two fingertips: there it still gave 20.0 instead of 24.6 mm, and in part 1 a pair 10 mm apart was missing. Right would be `mj_geomDistance`.
- **What a repaired compiler would do to the plans that exist:** it would refuse 13 transits in 9 of the 28 plans, 4 of them of PR3 (528163, 528166, 528167, 528168), and look for another way. If it checked only the one-layer grip, three transits in three plans. Those plans would change, and their tours could no longer be repeated bit for bit. That speaks against changing it now.

## 9. The check of the check

| Check | Contact list | Asked directly |
|---|---|---|
| fingertips of both arms on one face: 1.95 mm by their sizes | 1.95 | 1.95 |
| the same 5 mm deeper: 3.05 mm in each other | -3.05 | -3.05 |
| fingertips across each other | "60 or more" (with the one-line repair 20.0) | 24.6 |
| lowest point of the arms above the table, from the mesh points: 223.76 mm | - | 223.76 |
| 400 random postures: collisions | 189 | the same 189 |
| pairs left out because the spheres around them are far apart | - | same result as with all pairs |

The compiler's own check, made again here, gives the values stored in the plans: 4,420 values compared, largest difference below 0.001 mm.

## 10. Not checked

- The arms' real motion: tracking errors of 1 to 2 mm, bending, and corrections of the way at run time come on top.
- Plans of development, batch and fault tours, G6's long plans, and D35's other edges. Only the plans of D10, PR2 and PR3 were measured.
- Whether the compiler would choose other paths with right gaps.
- Hulls: every mesh is taken as its convex hull, as in the simulation. The finger meshes are hulls that the simulation does not have; a gap to them is on the safe side.
