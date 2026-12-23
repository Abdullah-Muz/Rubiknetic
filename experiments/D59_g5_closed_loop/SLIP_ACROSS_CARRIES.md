# Slip test across carries: options for the next version of the G5 plan

2026-12-23. **On paper only. `PROPOSAL`; not in force.** The plan (v2.1) stays closed and was not edited. Nothing was simulated or rendered. The
finding is P1 of `REVIEW_D59_STEP18_INDEPENDENT.md`. Counts: `carry_counts.py`, `results/carry_counts.json`.

## 1. The problem

The slip test compares the cube pose in the gripper with a reference from the same grasp. A calibration error `E` moves the measured cube by
the same amount in the room. When the gripper turns by an angle θ, this error turns with it in the gripper frame and does not cancel:

`false movement F = 2 · E · sin(θ/2)` for an error across the turning axis: 1.73 E at 120°, 2 E at 180°.

| `E` at the cube | F at 120° / 180° | An allowed slip can be flagged from | A harmful slip is surely flagged from | Noise margin left at 180° |
|---|---|---|---|---|
| **0.35 mm (the plan's limit)** | 0.61 / 0.70 mm | 0.80 mm (allowed: up to 1.0) | 2.20 mm (harmful: from 2.0) | none |
| 0.15 mm | 0.26 / 0.30 mm | 1.20 mm | 1.80 mm | 1.7 s.d. |
| 0.10 mm | 0.17 / 0.20 mm | 1.30 mm | 1.70 mm | 2.6 s.d. |
| 0.08 mm (worst rig of the wide set, step 18) | 0.14 / 0.16 mm | 1.34 mm | 1.66 mm | 2.9 s.d. |

`INFERENCE`. Columns 3 and 4 are worst directions at 180° without noise. The margin from allowed (1.0) or harmful (2.0) to the flag (1.5) is 0.5 mm. One
s.d. is taken as 0.116 mm along the slip (review: 0.5 mm = 4.3 s.d.). This noise model is Gaussian and mild; the real tail is heavier.
Rotation: 0.35 mm at a cube corner is up to 0.41° of tilt, so up to 0.81° of false turning after 180°, against a margin of 1°.

**How often it matters (`FACT`, eight compiled plans):**

- 61 grasps of arm A; 34 contain a carry, 3 of them two. 37 carries: 23 of 120°, 14 of 180°.
- Of 141 slip comparisons, 41 go across a carry. After 35 of the 37 carries there is **one** check, and then the cube is handed over.
- The gripper never comes back to an earlier pose of the same grasp.
- The cube centre stays at the hand-over point during a carry (`D26 tour_plan.plan_carry`), and all other checks of a grasp are made at one gripper
  pose. So the carry is the only large gripper move inside a grasp. The 60 mm move of attack C4 does not occur in these plans.

**How bad it is for tours (`INFERENCE`).** The largest recorded core slip of a clean turn is 0.32 mm (D28 README). With `E` = 0.35 mm a clean tour
would show at most about 1.0 mm after one turn and a carry: 4 s.d. below the flag. So a calibration that passes S1 will rarely stop a clean
tour. The harm is on the other side: slips of 2.0 to 2.2 mm can stay below the flag, and H10 claims a limit that it never tested, because
neither S8a nor R4 contains a carry. With a calibration that fails S1 (C-off) false stops are certain: 1.45 to 4.75 mm.

## 2. Options

| | Option | What it misses | Cost |
|---|---|---|---|
| A | **Check only between equal gripper poses** | every slip DURING a carry: all 37 carries. 41 of 141 comparisons are lost | none |
| B | **New reference after each carry** | the same as A in these plans, because no pose comes back. After 35 of 37 carries the only check sets the reference and nothing is tested before the handoff | none |
| C | **Tighter calibration line** at the cube, over all grasp poses of arm A | nothing in principle. The line must be shown where it is used: at the gripper poses of the carries | more target poses (40, ±120 mm, tilts to 35°, as in step 18). Step 18 accepted 3 of 5 such rigs |
| D | **Larger slip line across a carry** (flag above 1.5 + 0.7 = 2.2 mm) | slips between 2.0 and 2.9 mm during a carry are not surely found. These are harmful by the plan's own definition (±2 mm grasp band) | none, but H10 becomes weaker exactly where the cube moves most |
| E | **Check pose**: the arm returns to one fixed pose before and after | a slip on the last way out of the check pose | two more carries per carry; about 375 s of machine time each (D28 estimate). The edge set of the plans has no way back. Every extra carry is another chance to slip |

A and B hide the problem: the part of the grasp with the largest motion would no longer be tested, and a report could still say "slip tested".
Correcting the measure with the known error (subtracting it) is a further option. It is not recommended now: a target that moved during the
calibration would then be written into the slip test as a correction (step 18 found such a case that stayed at 0.23 px residual).

## 3. Recommendation (`PROPOSAL`)

**C, with a test of its own, and D only as a named fallback.**

1. **S1 line for slip:** for every carry that arm A uses, the false movement of a RIGID target between the two gripper poses is at most **0.20 mm and
   0.25°**. This is `E` ≤ 0.10 mm at the cube. The target of S1 is already held by arm A; it is photographed at the gripper poses of the
   grasps too. The first pose is repeated at the end, to see whether the target itself moved.
   - Why 0.10 and not 0.15 mm: 0.15 leaves 1.7 s.d., that is about 4 % errors at the edge of the allowed range. 0.10 leaves 2.6 s.d., about
     0.5 %. The review's target for 90 % clean tours is 0.6 % per check.
   - `FACT` (synthetic): the wide set of step 18 had at most 0.08 mm at the cube in 5 of 5 rigs. The planned set of 20 poses had up to 0.25 mm and
     would fail.
2. **Flag limits stay** at 1.5 mm and 3°, for all comparisons.
3. **The detector refuses what was not shown:** if the gripper turned or moved since the reference and S1 has no passed line for that pair of
   poses, the answer is UNKNOWN, not OK. The verdict already reports how many checks measured slip.
4. **H10, H11 and R4 get carries:** at least a third of the slip pairs lie before and after a carry, reported on their own.
5. **Fallback if S1 misses the line:** option D across carries, and the claim then says that slips below 2.9 mm during a carry are not surely
   found. This narrows the claim, so it needs the user (the coordinator's answer (b) says that G5 stays open instead).

With 1 to 4 the attacks C4 and C5 could be closed in code: C4 by point 3, C5 because its two calibrations would no longer pass S1.

## 4. What stays untested under every option

- A slip between closing the gripper and the first check of a grasp, and between the last check and the handoff.
- Arm B's grasps: one check each, which only sets the reference.
- Errors that differ between the target and the cube (other colours, contact, covered edges). The rigid target cannot show them.
- Joint angles are exact in simulation. On a real arm their error adds to `F`.
- Counts are from eight plans; 5 of the 37 carries use two edges (ranks 6 and 8) that the G4 round-2 set leaves out.
