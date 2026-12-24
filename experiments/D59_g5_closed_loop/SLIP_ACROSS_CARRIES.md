# Slip test across carries: options for the next version of the G5 plan

> **2026-12-24.** Sections 1 to 4 (2026-12-23) look at errors of the calibration only. Section 5: in G4's records the cube really slides about 1.25 mm in arm A's gripper in every carry. **Sections 6 to 8 (revision 7) are replaced by section 9 (revision 8):**
> the slide is regular, so it can be part of the reference, and slip in carries **is** tested, beyond the usual slide. **Section 10 (revision 9) corrects section 9:** the limits have the same numbers, but they are measured from another place.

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

**How bad it is for tours (`INFERENCE`).** The largest recorded core slip of a clean turn is 0.262 mm in D28 (its README corrects 0.32 mm to this) and
0.37 mm / 1.56° in the turns of PR2 (reviewer's figure). Arm A makes at most one turn per grasp. With `E` = 0.35 mm a clean tour would show at most
about 1.07 mm and 2.37° after a turn and a carry: about 3.5 s.d. below the flag. So a calibration that passes S1 will rarely stop a clean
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

1. **S1 line for slip:** for every kind of carry that arm A uses, the false movement of a RIGID target between the two gripper poses is at most
   **0.20 mm and 0.25°, as the mean of at least 10 image pairs per kind of carry**. One pair cannot show it: with no true error only 54 % of single
   pairs measure this little; with the mean of 10, 99.9 % pass at a true 0.10 mm and 91 % at 0.16 mm (reviewer's figures, step-18 noise). This is `E` ≤ 0.10 mm at the cube. The target of S1 is already held by arm A; it is photographed at the gripper poses of the
   grasps too. The first pose is repeated at the end, to see whether the target itself moved.
   - Why 0.10 and not 0.15 mm: 0.15 leaves 1.7 s.d., that is about 4 % errors at the edge of the allowed range. 0.10 leaves 2.6 s.d., about
     0.5 %. The review's target for 90 % clean tours is 0.6 % per check.
   - `FACT` (synthetic): the wide set of step 18 had at most 0.08 mm at the cube in 5 of 5 rigs. The planned set of 20 poses had up to 0.25 mm and
     would fail.
2. **Flag limits stay** at 1.5 mm and 3°, for all comparisons.
3. **The detector refuses what was not shown:** if the gripper turned or moved since the reference and S1 has no passed line for that pair of
   poses, the answer is UNKNOWN, not OK. **Tolerance:** moves of up to 5 mm and 2° count as the same pose. Re-centring moves the gripper by
   millimetres; without a tolerance most checks would become UNKNOWN. The two numbers are a `PROPOSAL`: they must cover the re-centring moves of
   recorded tours, and S1 must show that a move of this size gives no more false movement than line 1 allows.
4. **UNKNOWN costs something.** Otherwise "not measured" is the easy way out. A needed slip check without a measurement makes a clean tour "not
   completed", so it counts against H8. The D59 verdict does this since revision 3 and lists the checks (`slip_not_measurable`).
5. **H10, H11 and R4 get carries, with a pass line of their own:** at least a third of the slip pairs lie before and after a carry. Of these, at least
   **38 of 40 harmful slips are flagged and 0 of 40 allowed ones**. Reporting alone is too weak: all 6 misses that H10 allows could be carry pairs.
6. **Fallback if S1 misses the line:** option D across carries, and the claim then says that slips below 2.9 mm during a carry are not surely
   found. This narrows the claim, so it needs the user (the coordinator's answer (b) says that G5 stays open instead).

With 1 to 5 the attacks C4 and C5 could be closed in code: C4 by point 3, C5 because its two calibrations would no longer pass S1. **Until the next
version of the plan takes them up, C4 and P1 / C5 stay open.**

Points 1, 3, 4 and 5 were completed on 2026-12-23 with the four additions of the closure check (`REVIEW_D59_STEP18_INDEPENDENT.md`, last part, section 4).

## 4. What stays untested under every option

- A slip between closing the gripper and the first check of a grasp, and between the last check and the handoff.
- Arm B's grasps: one check each, which only sets the reference.
- Errors that differ between the target and the cube (other colours, contact, covered edges). The rigid target cannot show them.
- Joint angles are exact in simulation. On a real arm their error adds to `F`.
- Counts are from eight plans; 5 of the 37 carries use two edges (ranks 6 and 8) that the G4 round-2 set leaves out.

## 5. What the 26 pilot tours show (2026-12-24)

`slip_in_records.py`, `results/slip_in_records.json`; `FACT` from the simulator's own poses at the end of every phase (D10, PR2, PR3), that is with perfect cameras. s28149 lost the cube in a carry and is left out of the numbers.

| Slip in arm A's gripper | Cases | Middle / 95 % / most | Seen by the check? |
|---|---|---|---|
| from the start of a grasp to its first check | 212 | 0.01 / 0.01 / 0.07 mm | no |
| in a turn | 140 | 0.13 / 0.27 / 0.36 mm; up to 2.25 degrees | yes |
| **in a carry** | 122 | **1.24 / 1.59 / 1.84 mm**; up to 0.82 degrees | mixed with the calibration error |
| while standing, or moving by millimetres | 161 | 0.02 / 0.06 / 0.51 mm | yes |
| from the last check until arm A lets go | 190 | 0.08 / 0.23 / 0.35 mm | no |
| arm B, whole grasp | 186 | at most 0.15 mm, 0.45 degrees | no (one check only) |

**In plain words:** nearly every carry moves the cube by more than the plan's "allowed" 1 mm (106 of 122). It is no accident: the size hardly changes from tour to tour, it does not go back, and two carries in one grasp add up to 3.0 to 3.3 mm. D32 found the same in December
(81 carries, 1.0 to 1.8 mm, cause not known: not gravity). The G5 papers did not take it up.

**What follows for the check as it was (until revision 6):**
- **It would have stopped 10 of 25 good tours, 7 of 17 with hold c1, even with perfect cameras** (14 flags, all across a carry; the slide stays, so the second look confirms it). *Corrected in section 9:* the chance for H8 was first worked out from whole tours; the cameras see only the second part.
- 5 of its comparisons are "harmful" by the plan (2 mm or more). All these tours went on to the end.

**Can the slide make a tour fail or a reading wrong?** `FACT`: none of the 25 tours stopped because of it; two handoffs later the cube is held anew, and the turns that followed a carry directly in PR3 (five) went well. `INFERENCE`: the reader looks for the cube where the joints say it is.
One carry puts it 0.7 to 1.8 mm beside that; the plan tests 1.5 to 3 mm. Two carries reach 3.3 mm, just outside. The second view comes after exactly one carry. A **lost** cube (s28149) is another matter: no camera finds a cube there, so the state check cannot confirm, and no turn may begin.

**What the check misses today:** a harmful slip during a carry that points against the usual slide. With 1.84 mm of slide and 0.7 mm of calibration error it could be up to about 4 mm long and stay below the flag (`INFERENCE`). In the 26 tours no such slip occurred.

## 6. Fallback: a carry begins a new reference (revision 7; built, **switched off** since revision 8)

**A carry begins a new reference, like a handoff.** Slip is only compared between looks at the same pose of the gripper.

| | |
|---|---|
| Which looks | those that exist: after each handoff or carry (reference), before and after each turn, at the end. No new ones |
| Compared with | the first look since the gripper last moved. "Moved": more than 5 mm or 2 degrees by the joint encoders. Re-centring moved arm A's gripper by at most 2.7 mm in 20 tours (429 cases) |
| Limits | unchanged: 1.5 mm, 3 degrees |
| Cost | no picture, no time. 37 of 141 comparisons in eight plans become references; 16.3 to 11.6 per pilot tour, 9 to 7 in the made-up S8b tours |
| On the records | 0 flags in 301 comparisons; the largest 0.76 mm and 2.21 degrees |
| A flag in a turn before a carry | still confirmed and named: arm B parks first, and there the second look is taken (tested on all eight plans) |

**What it still misses:** every slip during a carry, whatever its size, unless the cube is lost; the first and the last row of the table in section 5; arm B's grasps. **G5 may then not say that slip was tested during carries.**
The strongest objection, already in section 2 ("A and B hide the problem"), stays true. The answer: the old comparison did not test it either. It could not tell the usual slide from a slip.

## 7. A limit of its own for carries (on paper; replaced by section 9)

Measure across the carry and stop above **3.0 mm or 3 degrees**, once per carry. From: largest slide seen 1.84 mm, calibration 0.70 mm at the plan's limit (0.20 mm with section 3, point 1), noise 0.4 mm. It finds a cube that is being lost, not a slip of 2 mm.
It needs the S1 line of section 3 (10 pairs for each of 4 to 5 kinds of carry: about 320 to 400 pictures, 6 to 8 minutes per calibration) and a field for the number in the record. ~~An expected slide for each kind of carry does not help enough.~~ **That was wrong:** I had mixed carries in which the gripper is rolled by 180 degrees. Kept apart, at most 0.3 mm remain (section 9).

**The better way is to find the cause of the slide** (D32 section 2.5 names a short simulation: the same carry with half the speed, without gravity, with stiff pads). That belongs to G4 and needs the simulator.

## 8. Rows for the fallback only (drafts; not needed if section 9 is adopted)

> `| P-NNN | **G5: a carry begins a new slip reference** <words and date of the decision>. Slip is compared only between looks at the same pose of arm A's gripper (5 mm, 2 degrees by the encoders). The limits 1.5 mm and 3 degrees are unchanged. The claim says that slip during a carry of the whole cube is not tested. Reason: the cube slides 0.7 to 1.8 mm in every carry of G4's pilots; the old rule would have stopped 10 of 25 good tours. Code: D59 revision 7 | <status> |`

> `| P-NNN | **G5: "needed" and "harmful" in the H8 conditions** <...>. The first check after a carry gives a reference and is not a needed slip check. The simulator's slip is counted from the same reference as the camera's | <status> |`

## 9. The usual slide as part of the reference (revision 8; built; `PROPOSAL`)

`expected_slide.py`, table `results/expected_slide.json`, study `carry_slide_study.py`, `results/carry_slide_study.json`.

**Rule.** After a carry the cube is expected where the reference was **plus the usual slide of this kind of carry**, along each axis of the gripper, with its usual small turn. What lies beyond that is slip. The plan's limits stay (1.5 mm, 3 degrees), and slip still adds up over the whole grasp.
A flag is settled by a second look before the next handoff; the schedule has one after every carry (tested on all eight plans).
A *kind* is how the gripper points and how it is rolled, before and after. Both come from the joint encoders. **The roll matters:** a gripper turned by 180 degrees slides the other way.

**How regular is the slide?** (`FACT`, 122 carries; outward in all of them, 0.69 to 1.84 mm)

| Kind (approach axis, pad axis) | Carries / tours | Slide x, y, z in mm | Farthest from the mean |
|---|---|---|---|
| +y +z to +x +y | 57 / 24 | -0.96, 0.09, 0.87 | 0.17 mm, 0.18 deg |
| +y -z to -z +y | 20 / 15 | 0.14, 0.21, 1.15 | 0.09 mm, 0.20 deg |
| +x -y to -z +y | 16 / 9 | 1.00, 0.05, 0.84 | 0.14 mm, 0.17 deg |
| +y +z to -z -y | 13 / 13 | 0.55, -0.14, 0.56 | 0.10 mm, 0.25 deg |
| +x +y to -z -y | 11 / 9 | -1.11, 0.00, 1.24 | 0.24 mm, 0.12 deg |
| two rare kinds | 3 and 2 / 2 | **not used:** fewer than 5 carries or 3 tours | |

**Found on one part, tested on the other** (`FACT`; *corrected:* PR3 had been read before this rule was made, so it is **no blind test** of the rule, only of the numbers):

| Table from | Tested on | Beside the expected place: middle / 95 % / most | Not in the table |
|---|---|---|---|
| D10 and PR2 | PR3, 51 carries | 0.07 / 0.18 / **0.27 mm**; 0.16 deg | 0 |
| PR3 | D10 and PR2, 71 carries | 0.11 / 0.21 / 0.22 mm; 0.28 deg | 5 |

**With the camera's own error** (`INFERENCE`: true poses of the records, noise of step 18, constant calibration error E in random directions; each tour judged with a table made without it):

| Tours with a false flag | E = 0 | E = 0.10 mm | E = 0.35 mm (plan) | E = 0.35 mm, noise twice |
|---|---|---|---|---|
| old check | 38 % | 44 % | 67 % | 73 % |
| **usual slide taken off** | **0** | **0** | **0** | **0** |
| fallback | 0 | 0 | 0 | 0 |

| Slip in a carry, beyond the usual one | Found, E = 0.10 mm | Found, E = 0.35 mm |
|---|---|---|
| 2.0 mm along x, y or z, either way | 99.7 to 100 % | **94 to 99 %** |
| 2.5 mm | 100 % | 100 % |
| 4 degrees about x, y or z | 98.6 to 100 % | 98 to 100 % |

**Smallest slip that is found:** the plan's harmful slip of 2 mm in at least 94 of 100 cases at the plan's calibration limit; surely, in the worst direction, from about 2.9 mm (E = 0.35) or 2.3 mm (E = 0.10).

**What harm is known from slip above 3.3 mm? None in the records, because nothing larger occurred** except the lost cube of s28149. The usual slide itself reached 3.3 mm (two carries) and those tours ended well. In G2 a start 3.2 mm beside its place (one trial) and one 5 mm sideways (two trials) still turned rightly. Arm B's grasp 3 mm off centre: the
handoff was completed, with an inner force of 3.1 to 4.1 N against a limit of 3 N (D26). So 2 mm is the edge of what was *verified* (P-106), not of what is known to do harm.

**H8 corrected.** The cameras see only the second part of a G5 tour. In 100 made-up second parts (2.4 carries each) the old check would have stopped **41 %** with perfect cameras and 55 % at E = 0.35 mm. The chance of 10 of 12 is then **7 %** and 1 %. My first 7 % came from whole tours, which was wrong; the right way gives the same number by chance.
The review's estimate is about 45 %. The difference may be the first grasp: 28 of 100 second parts begin with a carry from the start grasp, whose slide (1.57 to 1.84 mm) is always above the limit. **With the new rule slip costs no clean tour (0 of 100).**

**What it still misses, and its limits**
- A carry of a kind that is not in the table: UNKNOWN until the grasp ends, counted as not measured. 5 of 122 carries, none in PR3. Three of the five belong to steps that G4 no longer uses.
- A slip that begins after the last look of a grasp; arm B's grasps (as before).
- **The table belongs to this model, grip force and carry time (6 s).** The cause of the slide is not known (D32). If G4 changes one of these (Way II, repair P), it must be made again. Both parts of the test come from the same simulator; a real robot would need its own table.
- **Two views at the start:** a frame file holds one gripper pose for each check, not for each view. The slip in the carry between the two views is not compared. The real executor (W-6) must save a pose for each view.
- C5 stays open (two cases): at E = 0.35 mm an *allowed* slip of 1 mm in the worst direction reads 1.7 mm, and a calibration that fails S1 is not refused here. The line below closes it.

**What changes in the plan:** ~~No limit and no claim changes; answer (b) stays as it is.~~ **Wrong; see section 10**, which also replaces the two drafts below.

> `| P-NNN | **G5: the usual slide of a carry belongs to the slip reference** <words and date>. Plan section 2.4: "the change of the cube pose relative to the gripper since the first look of the grasp, beyond the usual slide of the carries since then (table from development records, frozen with the code)". The limits 1.5 mm and 3 degrees, "allowed" and "harmful" are unchanged and mean slip beyond the usual one, in the simulator's log as well. A carry whose kind is not in the table is not measured. Reason: 0.7 to 1.8 mm in every one of 122 carries, regular to 0.3 mm | <status> |`

> `| P-NNN | **G5, S1: a line for carries** <...>. The false movement of a rigid target between the gripper poses of each kind of carry is at most 0.20 mm and 0.25 degrees (mean of 10 pairs). Cost: about 400 pictures, 8 minutes per calibration. NEW line, stricter than the plan | <status> |`

The second row is advisable, not necessary: without it 2 mm are found in 94 instead of 99.7 of 100 cases.

## 10. Corrections and the two rows (revision 9, after the review `f89acc37`)

### What really changes

**The numbers 1.5 mm and 3 degrees stay. What they are measured from moves with the cube.** Until now: from where the cube was gripped. With the table: from where the usual slide takes it.

| How far the cube may sit from where it was gripped without a stop | Until now | With the table | With the upper line (U3) |
|---|---|---|---|
| after one carry | 1.5 mm | about 3.3 mm | about 3.3 mm |
| after two carries in one grasp | 1.5 mm | about 4.6 mm | **4.0 mm** |

- **The claim must say it:** "slip *beyond the slide of 0.7 to 1.8 mm that every carry makes in this model* is detected".
- **No blind test yet.** All 26 tours had been read when the rule was made. `BLIND_TEST_SLIDE.md` fixes now which tours will count.
- **That the usual slide is harmless is only supported indirectly:** PR3 passed 10 of 10 with it, and no stop in the pilots is known to come from it. No test was ever made for it. The turner's grasp was verified up to 2 mm along its axis and 1 mm sideways (P-106); the slide reached 3.3 mm.
- **One mistake for all:** runtime, both scorers and the simulator's log use the same table. If it is wrong, none of them reports it. Only the upper line below does not depend on it; since revision 10 that is also true in the code, and both scorers report a cube over the line that the cameras missed.

### The upper line (U3, V1, V3), `PROPOSAL`, built

1. A slide of **2 mm or more in one carry is never "usual"**: such a kind is not taken from the table. 2 mm is the plan's own "harmful". The largest mean is 1.7 mm.
2. A cube that sits **more than 4 mm or 4 degrees from where it was gripped is a slip**, usual or not.

**Where 4 mm comes from:** the most seen in 26 tours (3.29 mm) plus the camera's error at the plan's limit (0.70 mm), rounded up. **It is no limit of harm.** 4 degrees is the plan's own "harmful"; the most seen was 2.31. With the camera's error at the plan's limit PR3's tours read at most 3.88 mm; none of 400 made-up repeats was stopped. With a lower line of 3.5 mm good tours with two carries would be stopped.
**Strongest objection:** 4 mm is where good tours end, not where harm begins. Nobody knows where that is, and 2 mm is all that was verified. One short development run would tell more: handoff and turn with a cube placed 4 mm beside (`PROPOSAL`, needs the simulator).
**On the strict side:** from the largest slide seen (3.29 mm) an *allowed* slip of 1 mm more is already named slip (V2). Three carries in one grasp (never seen) could pass 4 mm without any fault.

### Row 1: a question for the user

> **When the arm turns the whole cube over, the cube always slides 1 to 2 mm in the gripper, each time in the same way. May the camera check treat this usual slide as normal and stop only for what goes beyond it?**
>
> - **Recommendation: yes**, with a stop at 4 mm, and with the slide named in what we claim. 4 mm is a little more than the most we have seen, not a tested limit.
> - **A yes softens your earlier answer** that what we claim is not narrowed.
> - **What it costs:** a cube may sit about 3.3 mm (after two such moves up to 4 mm) from where it was gripped without a stop; so far it was 1.5 mm. After every change of robot, grip or speed the usual slide must be measured again.
> - **Strongest objection:** we would call normal what has only gone well so far. No test shows that 3 to 4 mm do no harm, and the rule was made after we had seen the data.
> - **The other way, already built:** we do not check slip while the cube is turned over, and say so. That narrows the claim more; not recommended.
> - **If neither:** the check as planned stops about 4 of 10 good tours, and G5 can hardly pass. First the cause of the slide would have to be found and removed in G4.

Draft, only with the user's own words: `| P-NNN | **G5: the usual slide of a carry belongs to the slip reference** <the user's words and date>. Plan section 2.4: slip = change of the cube in the gripper since the first look of the grasp, beyond the usual slide of the carries since then (frozen table). The limits keep their numbers but are measured from the moved place. New: more than 4 mm or 4 degrees in all is slip; a slide of 2 mm or more is never usual. After two carries an allowed slip of 1 mm can therefore already count as slip. The claim names the slide. This narrows answer (b) by that much. The table must pass the blind test before S7 | <status> |`

### Row 2: under the standing approval (P-214); the user is told

`| P-NNN | **G5, S1: a line for carries** (standing approval, P-214; the user was told <date>). The false movement of a rigid target between the gripper poses of each kind of carry is at most 0.20 mm and 0.25 degrees (mean of 10 pairs); that is an error of the calibration of 0.10 mm, because it counts twice across a carry. Stricter than the plan, nothing else changes. First tried in a development run | <status> |`

**C5 and S1, what the user is told (no question):** "The plan allows the cameras' calibration an error of 0.35 mm; to see slip while the cube is turned over we want to ask 0.10 mm of ourselves, which costs about 8 minutes for each calibration. Without it a harmful slip is still found in about 94 of 100 cases, with it nearly always; a calibration that misses the new line would hold G5 up, so we try it in a
development run first."
