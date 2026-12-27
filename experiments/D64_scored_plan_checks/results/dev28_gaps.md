# Real gaps along the paths of the listed plans

Static geometry, measured by `gap_check.py`; no simulation. Millimetres. 28 plans, all paths measured or tried: 0 touches, 22 below the planner's limit, 3952 free, 0 not measured. 28 plans, only paths with the grip depth of the trial: 0 touches, 7 below the planner's limit, 2187 free, 0 not measured.
Commit of planner and plans `245ad98e30cf`, fingerprint of all inputs `0a0f4984c6c42ad3`, list `718ddd81ee6d590a`.

## All grip depths

| Path | Number | Smallest | Without the extra hull | Gap | Plan, step | Planner's limit | Touches | Below the limit | Free | Not measured |
|---|---|---|---|---|---|---|---|---|---|---|
| carry | 286 | 0.6 | 0.6 | arm to stand | 528146, 4 | 10.0 | 0 | 6 | 280 | 0 |
| B's open hand rolls back after the turn (planner does not look) | 168 | 2.2 | 2.2 | arm to cube | 528145, 2 | - | 0 | 0 | 168 | 0 |
| B's line to its grasp | 442 | 9.1 | 9.9 | arm to arm | 528145, 13 | - | 0 | 0 | 442 | 0 |
| B leaves after A took the cube (planner does not look) | 442 | 9.1 | 12.8 | arm to arm | 528145, 4 | - | 0 | 0 | 442 | 0 |
| transit | 442 | 10.3 | 10.9 | arm to table | 528151, 12 | 10.0 to 15.0 | 0 | 16 | 426 | 0 |
| A leaves its old grasp (planner does not look) | 442 | 11.2 | 11.2 | arm A to itself | 528145, 8 | - | 0 | 0 | 442 | 0 |
| A goes to its new grasp (planner does not look) | 442 | 12.1 | 12.1 | arm to stand | 528145, 1 | - | 0 | 0 | 442 | 0 |
| turn | 168 | 12.9 | 12.9 | arm to arm | 528145, 2 | - | 0 | 0 | 168 | 0 |
| B's last 40 mm to the turn (planner does not look) | 90 | 14.0 | 14.0 | arm to cube | 528145, 2 | - | 0 | 0 | 90 | 0 |
| B's line to the turn | 78 | 14.0 | 14.0 | arm to cube | 528145, 15 | - | 0 | 0 | 78 | 0 |
| B leaves its pre-grasp | 90 | 14.7 | 14.7 | arm to cube | 528145, 2 | - | 0 | 0 | 90 | 0 |
| B's way to the turn | 90 | 14.7 | 14.7 | arm to cube | 528145, 2 | 14.6 to 14.9 | 0 | 0 | 90 | 0 |
| B goes in | 90 | 14.7 | 14.7 | arm to cube | 528145, 2 | - | 0 | 0 | 90 | 0 |
| B goes up before the carry (planner does not look) | 286 | 14.7 | 14.7 | arm to cube | 528145, 6 | - | 0 | 0 | 286 | 0 |
| B comes down after the carry (planner does not look) | 286 | 14.7 | 14.7 | arm to cube | 528145, 6 | - | 0 | 0 | 286 | 0 |
| B's hand rolls back (planner does not look) | 132 | 14.7 | 14.7 | arm to cube | 528145, 15 | - | 0 | 0 | 132 | 0 |

## Only the grip depth that the trial uses

| Path | Number | Smallest | Without the extra hull | Gap | Plan, step | Planner's limit | Touches | Below the limit | Free | Not measured |
|---|---|---|---|---|---|---|---|---|---|---|
| carry | 132 | 0.6 | 0.6 | arm to stand | 528146, 4 | 10.0 | 0 | 3 | 129 | 0 |
| B's open hand rolls back after the turn (planner does not look) | 156 | 2.2 | 2.2 | arm to cube | 528145, 2 | - | 0 | 0 | 156 | 0 |
| B's line to its grasp | 205 | 9.1 | 9.9 | arm to arm | 528146, 5 | - | 0 | 0 | 205 | 0 |
| B leaves after A took the cube (planner does not look) | 205 | 9.1 | 12.8 | arm to arm | 528146, 6 | - | 0 | 0 | 205 | 0 |
| transit | 205 | 10.3 | 10.9 | arm to table | 528151, 12 | 10.0 to 15.0 | 0 | 4 | 201 | 0 |
| A leaves its old grasp (planner does not look) | 205 | 11.2 | 11.2 | arm A to itself | 528145, 8 | - | 0 | 0 | 205 | 0 |
| A goes to its new grasp (planner does not look) | 205 | 12.1 | 12.1 | arm to stand | 528145, 1 | - | 0 | 0 | 205 | 0 |
| turn | 156 | 12.9 | 12.9 | arm to arm | 528145, 2 | - | 0 | 0 | 156 | 0 |
| B's last 40 mm to the turn (planner does not look) | 80 | 14.0 | 14.0 | arm to cube | 528145, 2 | - | 0 | 0 | 80 | 0 |
| B's line to the turn | 76 | 14.0 | 14.0 | arm to cube | 528145, 15 | - | 0 | 0 | 76 | 0 |
| B leaves its pre-grasp | 80 | 14.7 | 14.7 | arm to cube | 528145, 2 | - | 0 | 0 | 80 | 0 |
| B's way to the turn | 80 | 14.7 | 14.7 | arm to cube | 528145, 2 | 14.6 to 14.9 | 0 | 0 | 80 | 0 |
| B goes in | 80 | 14.7 | 14.7 | arm to cube | 528145, 2 | - | 0 | 0 | 80 | 0 |
| B goes up before the carry (planner does not look) | 132 | 14.7 | 14.7 | arm to cube | 528145, 6 | - | 0 | 0 | 132 | 0 |
| B comes down after the carry (planner does not look) | 132 | 14.7 | 14.7 | arm to cube | 528145, 6 | - | 0 | 0 | 132 | 0 |
| B's hand rolls back (planner does not look) | 65 | 14.7 | 14.7 | arm to cube | 528145, 15 | - | 0 | 0 | 65 | 0 |

## Touches

None.

## Below the planner's limit

| Plan, step | Path | Grip depth | Trial uses it | Gap | Real | Limit | Stored in the plan | Without the extra hull | Parts |
|---|---|---|---|---|---|---|---|---|---|
| 528146, 4 | carry | c1 | no | arm to stand | 0.6 | 10.0 | - | 0.6 | left_inner_knuckle/mesh, world/stand |
| 528146, 4 | carry | straddle | yes | arm to stand | 0.6 | 10.0 | - | 0.6 | left_inner_knuckle/mesh, world/stand |
| 528146, 12 | carry | c1 | no | arm to stand | 0.6 | 10.0 | - | 0.6 | left_inner_knuckle/mesh, world/stand |
| 528146, 12 | carry | straddle | yes | arm to stand | 0.6 | 10.0 | - | 0.6 | left_inner_knuckle/mesh, world/stand |
| 528146, 28 | transit | straddle | yes | arm to arm | 14.3 | 15.0 | 22.0 | 15.8 | right_finger/mesh (extra hull), B_left_outer_knuckle/mesh |
| 528147, 4 | carry | c1 | yes | arm to stand | 0.6 | 10.0 | - | 0.6 | left_inner_knuckle/mesh, world/stand |
| 528147, 4 | carry | straddle | no | arm to stand | 0.6 | 10.0 | - | 0.6 | left_inner_knuckle/mesh, world/stand |
| 528149, 13 | transit | straddle | no | arm to arm | 14.3 | 15.0 | 22.0 | 15.8 | right_finger/mesh (extra hull), B_left_outer_knuckle/mesh |
| 528149, 20 | transit | straddle | no | arm to arm | 14.3 | 15.0 | 22.0 | 15.8 | right_finger/mesh (extra hull), B_left_outer_knuckle/mesh |
| 528151, 12 | transit | c1 | no | arm to table | 10.3 | 15.0 | 16.3 | 13.4 | left_finger/mesh (extra hull), world/table |
| 528151, 12 | transit | straddle | yes | arm to table | 10.3 | 15.0 | 16.3 | 13.4 | left_finger/mesh (extra hull), world/table |
| 528154, 18 | transit | straddle | no | arm to arm | 14.3 | 15.0 | 22.0 | 15.8 | right_finger/mesh (extra hull), B_left_outer_knuckle/mesh |
| 528154, 25 | transit | straddle | no | arm to arm | 14.3 | 15.0 | 22.0 | 15.8 | right_finger/mesh (extra hull), B_left_outer_knuckle/mesh |
| 528156, 12 | transit | straddle | no | arm to arm | 14.3 | 15.0 | 22.0 | 15.8 | right_finger/mesh (extra hull), B_left_outer_knuckle/mesh |
| 528156, 20 | transit | straddle | no | arm to arm | 14.3 | 15.0 | 22.0 | 15.8 | right_finger/mesh (extra hull), B_left_outer_knuckle/mesh |
| 528163, 26 | transit | c1 | yes | arm to table | 10.3 | 15.0 | 16.3 | 13.4 | left_finger/mesh (extra hull), world/table |
| 528163, 26 | transit | straddle | no | arm to table | 10.3 | 15.0 | 16.3 | 13.4 | left_finger/mesh (extra hull), world/table |
| 528166, 19 | transit | straddle | no | arm to arm | 14.3 | 15.0 | 22.0 | 15.8 | right_finger/mesh (extra hull), B_left_outer_knuckle/mesh |
| 528167, 15 | transit | c1 | yes | arm to table | 10.3 | 15.0 | 16.3 | 13.4 | left_finger/mesh (extra hull), world/table |
| 528167, 15 | transit | straddle | no | arm to table | 10.3 | 15.0 | 16.3 | 13.4 | left_finger/mesh (extra hull), world/table |
| 528168, 20 | transit | straddle | no | arm to arm | 14.3 | 15.0 | 22.0 | 15.8 | right_finger/mesh (extra hull), B_left_outer_knuckle/mesh |
| 528168, 27 | transit | straddle | no | arm to arm | 14.3 | 15.0 | 22.0 | 15.8 | right_finger/mesh (extra hull), B_left_outer_knuckle/mesh |

## Not measured

None.

## Paths that do not begin where the arm is

The way from the arm's place to the first posture of the path was not measured:
- 528149, step 14, carry, grip depth c1: 6.28 rad
- 528149, step 14, carry, grip depth straddle: 6.28 rad

"(extra hull)": the hull around a finger that the planner adds; the simulation does not have it. The words count it, as the planner does. "Without the extra hull" is the same smallest gap for all other parts; where both numbers are equal, a part that the simulation has comes just as close.
