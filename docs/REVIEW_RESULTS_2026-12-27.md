# Second reading of the results P-271 to P-274 and of the estimate for the owner

2026-12-27. Read: rows P-271 to P-274 on `main` at `f671a5d1`. Labels: `FACT`, `INFERENCE`, `PROPOSAL`.
No simulation, planner, MuJoCo or picture was made. From the sealed aiming files I opened the tour 887114 (`SEALED_tour.json`, `SEALED_t16__without.json`), the hours file, the look and the report, for the one question I was asked.

| | Subject | Word |
|---|---|---|
| 1 | P-273, camera trial R6 | **AGREED** |
| 2 | P-271, aiming step 3 | **AGREED WITH POINTS.** Word right; two sentences are missing |
| 3 | P-272, drop check | **AGREED** |
| 4 | The estimate for the owner | **NOT AGREED** with the numbers; the recommendation **AGREED WITH POINTS** |
| 5 | P-274, gap check | **AGREED WITH POINTS** (small) |

## 4. The estimate for the owner (first, because it goes to him)

Page `experiments/D65_drop_check_plan/WHOLE_WAY_AFTER_STEP3.md`, `becf00fb`.

**The numbers are too kind in all three rows, and the range is too narrow.**

| | Page | My own reckoning (`INFERENCE`): middle | 8 of 10 cases lie between |
|---|---|---|---|
| today's robot | about 1 in 4 to 1 in 3 | **about 1 in 5** | 1 in 11 and 1 in 2 |
| aiming, check left | about 1 in 2 | **about 2 in 5** | 1 in 8 and 3 in 5 |
| aiming and way 4 | about 1 in 2 to 4 in 5 | **about 1 in 2** | **1 in 5 and 4 in 5** |

How: the same kind of curve as in the page, fitted to all 64 half turns without the angle and to the 27 with it; whole tours drawn again by lot; false alarm and quarter turns as in the page; practice round and scored run both have to go well; 1,500 draws.

**Why the page comes out higher:**
1. **It does not use its own fit** (line 12 against line 13). It takes a twist risk of 0.5 to 0.6 for today's robot; its own curve says 0.64, range 0.31 to 0.84. For the aimed robot the program assumes 0.10 to 0.31; the fit says 0.29, range 0.01 to 0.57. The case 0.80, which gives 0.29 to 0.55 in the best row, stands only in the last line and not in what the owner is told.
2. **It counts a way back that is not there.** `whole_way.py` (`back=True`) lets today's robot fly the scored run after a failed practice round. `DROP_CHECK_PLAN_V2.md`, section 7, called that "too kind" for way 4 alone, and section 6 says that after a failed round neither change is kept. Without it the best row reads 0.48 to 0.77. The output file has these numbers; the page does not mention them.
3. **The practice round itself may fail, and he is not told.** By curve it passes in about 5 of 6 cases (range 3 in 5 to 19 in 20). By count alone, one of 27 turns above the limit, only in about 1 of 2. The ten aiming tours were such a set of ten, and one tour failed.
4. **The gain from way 4 is an assumption.** "It leaves 5 per cent in 20 tours" (`whole_way.py`, `LEFT`) was never tested; the ten tours could not test it (P-272). It is the whole difference between the second and the third row.
5. **One point the other way:** the alarm risk still rests on 15 tours. In the ten new ones the chance was 0 at all 86 releases. If they are counted in, the alarm risk falls by about two fifths, both upper rows rise a little, and **way 4 gains less.** These tours were aimed, so it is not certain that they count for today's robot.

**Sentence for him** (`PROPOSAL`):
> "Two dangers are known: a twist above the limit and a false drop alarm. My rough guess that neither strikes the final test: today's robot about 1 in 5, with aiming about 2 in 5, with aiming and the repair of the drop check about 1 in 2. All three could easily be half as good or much better; we have seen only one turn above the limit. Dangers we do not know are not in it, so this is not the chance to pass. The practice round before it would itself fail in 1 of 6 to 1 of 2 cases."

**The recommendation (one round with both changes): carried in its direction, not by its size.**
- `INFERENCE`: aiming with way 4 is better than today's robot in about 19 of 20 of my draws, aiming alone in about 17 of 20.
- What speaks against it belongs beside it: 27 to 31 machine-hours and about 7 more; round 3 no longer counts as the base; the claim changes; in the new tours aiming brought no half turn from above the limit to below it (P-272).
- The round can stop a bad change. It cannot show that way 4 works, because way 4 will probably not act.

## 2. P-271, aiming step 3

**The word is right** by the rules of `DESIGN_AIM_V3.md`, section 5, from top to bottom (`FACT`, worked out again from the 27 pairs):
- not complete: no (29.78 of 48 hours, ten tours whole); too few pairs: no (27);
- G 0.382 (at least 0.25); chance test 44 of 1,024 = 0.043 (51 would still do); without the three largest 0.220.
- Program and page are unchanged since the commit before the first tour (`63dba0d7`); that commit only adds the report. The report beside the tours is the committed one.

**No event of section 6 is a STOP** (`FACT`, tour 887114):
- t16 (F2): 2.116 degrees with the angle, 2.833 without it. Section 6 names exactly this case: "reported, both values count".
- **"5.4 missed-detections" is the same event under a second name.** The list holds one entry: turn t16, failed `core_rot`, cube state right. The rule notes it whenever a turn fails and the robot goes on. No drop, no foreign contact, no unsupported step, no refused receive, pieces at most 0.16 mm into each other, no early end.
- The reading program does not look at 5.4 for a STOP (`aim3_read.py`, `happened` and `stops`). Here nothing was missed by that, but a failed **carry** would also stand there and would not have been noticed. For a later test this should be added.

**Points:**
1. **A sentence of the page is missing in the row.** The mean square with the angle is 0.73. The page says of values above 0.6: "Above it the angle does **not** work as always." The row only says that 0.73 is higher than expected.
2. **"5.2 core rotation and 5.4 missed detections" reads like two faults.** It is one.
3. **How uncertain G is** is not said. Tours drawn again by lot give 0.03 to 0.64 for G (95 %). The chance test says "better than nothing"; it does not say "0.38".
4. **38 % is measured against copies that start in aimed tours.** Against today's robot (0.94) the difference is about 23 %. The page forbids reading the copies as today's robot, so neither number is the gain. The row shows both means but does not warn.

## 1. P-273, camera trial R6

- **Outcome and values: right.** I placed 29 points within 120 mm by my own geometry, seen by the true cameras and placed by the judged ones: 0.033, 0.042 and 0.028 mm at most; the trial has 0.032, 0.043, 0.038 at its own points. Places of the cameras the same as in the report. All lines met with much room.
- **Journal: whole.** 32 lines, every link right; all 60 files have their checksum, the pictures too; the summary's checksum fits. 32 of 32 pictures shown again are the same in every setup.
- **Order: right.** One start; every step begins after the one before; program `c01e557a` in every line; page and code are those the second reader agreed to; nothing changed since the run but the result page. Its commit came 74 seconds after the end. Whether somebody looked earlier cannot be seen from files.
- **The report names everything** that section 1 and the end of section 8 ask for.
- **Named openly, and right to name:** the look at Windows' own programs is missing. `INFERENCE`: no effect on the verdict, which rests on fixed numbers.
- `PROPOSAL`, not a fault: the cube has now come out too small in **all five** calibrations, by 0.23 to 0.26 %. That is not chance. The cause should be found before the large test S8a, not beside it.

## 3. P-272, drop check

- **Order in time: right** (`FACT`). Rule and program `87e1fa0d`, 2026-12-26 06:02; first tour 06:46; aiming report committed 2026-12-27 10:17:54; reading committed 10:19:16. Rule and programs are unchanged between; the checksum is `471b97c9240b8f46` by my own calculation.
- **Word: right.** 86 releases, all held, none with a chance above 1 % for the present rule: NOT TESTED for both ways, top to bottom.
- The added remark to P-271 is right: one half turn above 2.0 degrees with the angle, one without, the same one.
- A remark without weight: the program counts a handoff once and would leave out a repeated release (`H4_5#2`), although the rule says "every release". I did not check whether there was one.

## 5. P-274, gap check

- **"Every earlier row unchanged": true for every value.** 3,974 of 3,974 old rows are there in the same order, with the same parts, places, limits and words. Each has two new fields (`below_5_mm`, `known_open_hand_mm`), so "row unchanged" should read "every value unchanged".
- **Checksum: right.** `gap_check.py pin` prints `b8df50c1...eda48` for all three programs. The new result holds the same checksums.
- 884 new paths, all hand-overs; 4,858 in all; 0 touch, 22 below the limit, 0 unmeasured.

**Points:**
1. **The row names only 1.9 mm, which is the two-layer grip.** With the one-layer grip, which all scored tours use, the smallest gap is 12.1 mm. Without this the row frightens for nothing.
2. **The README contradicts itself** (`49c9146c`): line 14 says that all 43 tests pass, line 34 that the two for the hand-over "have not run yet".

## Not checked

The aiming tours other than 887114; whether the reading programs would find every kind of STOP; the drop check's chances one by one; the ten tests with the robot's shapes; the camera pictures by eye; the verdict program run again. My estimate in section 4 is rough and made after the results, like the page's.
