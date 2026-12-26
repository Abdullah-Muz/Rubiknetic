# Three plans spoiled on purpose: the page that the program wrote

2026-12-26. Copies of 528163 to 528165 in a small checkout outside the repository; no plan of the project was changed. Spoiled were:
- 528163, step 1: one posture in the middle of the transit bent by 0.30 rad;
- 528164, first receive of arm A (step 2): the same by 0.22 rad;
- 528165, step 2: from the middle of the carry on, one wrist joint a whole turn further.

The values that the plans store about themselves were left alone and still say "free". The 10.3 mm in 528163, step 26, are in the real plan as well.

---

# Real gaps along the paths of the listed plans

Static geometry, measured by `gap_check.py`; no simulation. Millimetres. 3 plans, all paths measured or tried: 3 touches, 1 below the planner's limit, 251 free, 1 not measured. 3 plans, only paths with the grip depth of the trial: 3 touches, 1 below the planner's limit, 251 free, 1 not measured.
Commit of planner and plans `f88adcd48b2a`, fingerprint of all inputs `ccb48f60084f6d8f`, list `0422c8931928d3c7`.

## All grip depths

| Path | Number | Smallest | Without the extra hull | Gap | Plan, step | Planner's limit | Touches | Below the limit | Free | Not measured |
|---|---|---|---|---|---|---|---|---|---|---|
| transit | 25 | -34.4 | -34.4 | arm A to itself | 528164, 2 | 10.0 to 15.0 | 2 | 1 | 22 | 0 |
| carry | 15 | -14.6 | -14.6 | cube to stand | 528165, 2 | 10.0 | 1 | 0 | 14 | 0 |
| B's open hand rolls back after the turn (planner does not look) | 18 | 2.2 | 2.2 | arm to cube | 528163, 3 | - | 0 | 0 | 18 | 0 |
| B's line to its grasp | 25 | 11.6 | 11.6 | arm to cube | 528163, 0 | - | 0 | 0 | 25 | 0 |
| A leaves its old grasp (planner does not look) | 25 | 12.1 | 12.1 | arm to stand | 528163, 21 | - | 0 | 0 | 24 | 1 |
| A goes to its new grasp (planner does not look) | 25 | 12.1 | 12.1 | arm to stand | 528163, 1 | - | 0 | 0 | 25 | 0 |
| turn | 18 | 12.9 | 12.9 | arm to arm | 528163, 13 | - | 0 | 0 | 18 | 0 |
| B leaves after A took the cube (planner does not look) | 25 | 13.3 | 14.7 | arm to arm | 528163, 1 | - | 0 | 0 | 25 | 0 |
| B's last 40 mm to the turn (planner does not look) | 7 | 14.0 | 14.0 | arm to cube | 528163, 13 | - | 0 | 0 | 7 | 0 |
| B's line to the turn | 11 | 14.0 | 14.0 | arm to cube | 528163, 3 | - | 0 | 0 | 11 | 0 |
| B goes up before the carry (planner does not look) | 15 | 14.7 | 14.7 | arm to cube | 528163, 2 | - | 0 | 0 | 15 | 0 |
| B comes down after the carry (planner does not look) | 15 | 14.7 | 14.7 | arm to cube | 528163, 2 | - | 0 | 0 | 15 | 0 |
| B leaves its pre-grasp | 7 | 14.7 | 14.7 | arm to cube | 528163, 13 | - | 0 | 0 | 7 | 0 |
| B's way to the turn | 7 | 14.7 | 14.7 | arm to cube | 528163, 13 | 14.6 to 14.9 | 0 | 0 | 7 | 0 |
| B goes in | 7 | 14.7 | 14.7 | arm to cube | 528163, 13 | - | 0 | 0 | 7 | 0 |
| B's hand rolls back (planner does not look) | 11 | 14.7 | 14.7 | arm to cube | 528163, 7 | - | 0 | 0 | 11 | 0 |

## Only the grip depth that the trial uses

| Path | Number | Smallest | Without the extra hull | Gap | Plan, step | Planner's limit | Touches | Below the limit | Free | Not measured |
|---|---|---|---|---|---|---|---|---|---|---|
| transit | 25 | -34.4 | -34.4 | arm A to itself | 528164, 2 | 10.0 to 15.0 | 2 | 1 | 22 | 0 |
| carry | 15 | -14.6 | -14.6 | cube to stand | 528165, 2 | 10.0 | 1 | 0 | 14 | 0 |
| B's open hand rolls back after the turn (planner does not look) | 18 | 2.2 | 2.2 | arm to cube | 528163, 3 | - | 0 | 0 | 18 | 0 |
| B's line to its grasp | 25 | 11.6 | 11.6 | arm to cube | 528163, 0 | - | 0 | 0 | 25 | 0 |
| A leaves its old grasp (planner does not look) | 25 | 12.1 | 12.1 | arm to stand | 528163, 21 | - | 0 | 0 | 24 | 1 |
| A goes to its new grasp (planner does not look) | 25 | 12.1 | 12.1 | arm to stand | 528163, 1 | - | 0 | 0 | 25 | 0 |
| turn | 18 | 12.9 | 12.9 | arm to arm | 528163, 13 | - | 0 | 0 | 18 | 0 |
| B leaves after A took the cube (planner does not look) | 25 | 13.3 | 14.7 | arm to arm | 528163, 1 | - | 0 | 0 | 25 | 0 |
| B's last 40 mm to the turn (planner does not look) | 7 | 14.0 | 14.0 | arm to cube | 528163, 13 | - | 0 | 0 | 7 | 0 |
| B's line to the turn | 11 | 14.0 | 14.0 | arm to cube | 528163, 3 | - | 0 | 0 | 11 | 0 |
| B goes up before the carry (planner does not look) | 15 | 14.7 | 14.7 | arm to cube | 528163, 2 | - | 0 | 0 | 15 | 0 |
| B comes down after the carry (planner does not look) | 15 | 14.7 | 14.7 | arm to cube | 528163, 2 | - | 0 | 0 | 15 | 0 |
| B leaves its pre-grasp | 7 | 14.7 | 14.7 | arm to cube | 528163, 13 | - | 0 | 0 | 7 | 0 |
| B's way to the turn | 7 | 14.7 | 14.7 | arm to cube | 528163, 13 | 14.6 to 14.9 | 0 | 0 | 7 | 0 |
| B goes in | 7 | 14.7 | 14.7 | arm to cube | 528163, 13 | - | 0 | 0 | 7 | 0 |
| B's hand rolls back (planner does not look) | 11 | 14.7 | 14.7 | arm to cube | 528163, 7 | - | 0 | 0 | 11 | 0 |

## Touches

| Plan, step | Path | Grip depth | Trial uses it | Gap | Real | Limit | Stored in the plan | Without the extra hull | Parts |
|---|---|---|---|---|---|---|---|---|---|
| 528163, 1 | transit | c1 | yes | arm to cube | -3.1 | 15.0 | 19.1 | -3.1 | right_finger/right_fingertip_p97, cube_full/cube_full |
| 528164, 2 | transit | c1 | yes | arm A to itself | -34.4 | 10.0 | 12.3 | -34.4 | link1/mesh, link5/mesh |
| 528165, 2 | carry | c1 | yes | arm to cube | -7.2 | 10.0 | 14.7 | -1.9 | B_left_finger/mesh (extra hull), cube_full/cube_full |
| 528165, 2 | carry | c1 | yes | cube to stand | -14.6 | - | 9.8 | -14.6 | cube_full/cube_full, world/stand |

## Below the planner's limit

| Plan, step | Path | Grip depth | Trial uses it | Gap | Real | Limit | Stored in the plan | Without the extra hull | Parts |
|---|---|---|---|---|---|---|---|---|---|
| 528163, 1 | transit | c1 | yes | arm to arm | 2.2 | 15.0 | 60 or more | 4.6 | right_finger/mesh (extra hull), B_left_finger/mesh (extra hull) |
| 528163, 26 | transit | c1 | yes | arm to table | 10.3 | 15.0 | 16.3 | 13.4 | left_finger/mesh (extra hull), world/table |

## Not measured

- 528165, step 4, A leaves its old grasp, grip depth c1: the arm's joints could not be found

## Paths that do not begin where the arm is

None.

"(extra hull)": the hull around a finger that the planner adds; the simulation does not have it. The words count it, as the planner does. "Without the extra hull" is the same smallest gap for all other parts; where both numbers are equal, a part that the simulation has comes just as close.
