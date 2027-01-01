# D47 step 18 results: stage S1 fit, slip monitor, render scripts (DEVELOPMENT; UNSCORED; 2026-12-22)

Protocol `STEP18_PROTOCOL.md` (`a2a33c84`), pushed before any code. Code and tuning: `71ecb71f`, pushed before the final seeds
were run. No render, no MuJoCo. **Everything on S1 and slip is synthetic.** It shows how the code behaves on its own assumptions,
not that calibration or slip detection works on rendered images.

## Verdict

1. **The planned target set of R1 (20 poses within ±60 mm) is not enough for the plan's S1 lines per camera** (`INFERENCE`,
   synthetic). 0 of 10 rigs were accepted. In the 7 rigs that were fitted, the cube is placed within 0.12-0.25 mm (limit 0.35), but
   single cameras are up to 11.6 mm off (limit 1 mm).
2. **A wider set reaches the lines:** 40 poses within ±120 mm, tilts up to 35°: all 5 rigs inside every line, 3 of 5 accepted. This
   set is not in the protocol; it was added after the tuning runs.
3. The slip monitor follows the plan's rules. At the measured noise it makes no error on synthetic slips outside the zone between
   the limits. The noise model is mild, see below.
4. The render scripts are written and their lists agree with the protocol. The rendering part has never been executed.

## Targets

| Target | Line | Result |
|---|---|---|
| V1 S1 fit, 10 final rigs | 10 CALIBRATED, all lines | **missed: 0 of 10.** 3 rigs without a start value, 7 refused for camera uncertainty |
| V2 no silent bad result, F1-F10 | 0 | met: 0 of 50. **Weak evidence:** with 20 poses even good runs are refused |
| V3 cases that must be refused | 100 % | met: 30 of 30 |
| V4 colour detector on rendered set K | ≥ 95 % right | **missed: 87.0 % noiseless, 86.2 % nominal** |
| V5 allowed slips flagged, measured noise | ≤ 0.58 % | met: 0 of 20,000 (synthetic) |
| V6 harmful slips not flagged, measured noise | ≤ 5 % | met: 0 of 20,000 (synthetic) |
| V7 every slip rule tested | all | met |
| V8 dry run | counts, seeds, no MuJoCo | met: 160 + 480 + 288 + 640 = 1,568; seeds 34722-34739 |
| V9 no existing module or test edited | none | met |

## Part A: stage S1

Built: an edge version of the S1 fit with a colour detector for the start (`step18_rig_fit.py`). It returns cameras only with the
status CALIBRATED.

**Final seeds, configuration c5** (error of the single cameras; 28 cameras of 7 rigs, and 20 cameras of 5 rigs):

| | line | 20 poses, ±60 mm: median, largest | outside | 40 poses, ±120 mm: median, largest | outside |
|---|---|---|---|---|---|
| across the axis | 0.25° | 0.30, 0.93 | 16 of 28 | 0.05, 0.10 | 0 of 20 |
| roll | 0.5° | 0.01, 0.03 | 0 | 0.00, 0.01 | 0 of 20 |
| position | 1 mm | 3.5, 11.6 | 23 of 28 | 0.43, 0.95 | 0 of 20 |
| principal point | 2 px | 2.9, 9.0 | 18 of 28 | 0.51, 1.06 | 0 of 20 |
| focal length | 0.5 % | 0.61, 2.06 | 16 of 28 | 0.09, 0.18 | 0 of 20 |
| cube, worst of 9 places | 0.35 mm | largest 0.25 | 0 of 7 | largest 0.08 | 0 of 5 |

**Failure cases** (5 seeds each, all refused): half of every face covered; cube started 90° wrong; 15° wrong; 6 poses; tilts ≤ 2°; gripper
standing still; positions within ±3 mm; cube slips 2 mm half way; one camera without the cube; 5 wrong gripper poses.

**What the numbers warn about:**

- **The uncertainty is estimated too low.** Leaving out one pose at a time gives an s.d. that 47 of 140 camera errors exceed by more
  than three times (32 of 160 on the wide sets). **The cause is not known.** An error common to all poses would not show in this s.d.;
  that is a guess, not tested. So CALIBRATED is not yet a safe statement near the lines.
- **More poses alone do not help further:** 80 instead of 40 wide poses were accepted in 3 of 3 rigs, but the largest position error stayed
  at 0.96 mm.
- **A slip of the target during the calibration is dangerous.** The residual stays at 0.23 px while the cube is up to 3.1 mm wrong. In
  one wide tuning run only the per-camera uncertainty line refused it; the cube line at two s.d. would have let a 0.67 mm error
  through. If the per-camera lines are ever dropped, this case needs its own test, for example first against second half.
- 3 of 10 rigs had no start value, because a low camera saw too few complete coloured faces. White is not used.
- Wide sets with a failure (F1, F3, F8, F10; 2 seeds each): 8 of 8 refused, cube slip among them with 0.9 and 1.7 mm error at the cube.

**Configurations tried** (tuning seeds; limit six):

| | Change | Result |
|---|---|---|
| c1 | start by a linear camera from random samples | no start in 2 of 4 rigs; run stopped, code replaced |
| c2 | start by a grid of upright cameras | 2 of 5 refused at the start, 3 for uncertainty |
| c3 | 9 instead of 5 points per edge | no better: errors along one edge go together |
| c4 | 8 instead of 12 matched poses for the start | 5 of 5 fitted, cube within 0.11-0.19 mm, all refused. On wide sets 2 of 2 were accepted with a camera 1.03 and 1.04 mm off: **a silent bad result by the 1 mm line** |
| c5 (chosen) | three s.d. inside the lines instead of two | stricter than the protocol text; chosen because of c4 |
| c6 | one common edge shift per camera fitted as well | **aborted, not a result.** Started after the final run on tuning seeds; ended early on the overloaded machine without a result file. Code not committed |

**Can 20 poses do it at all?** Computed from geometry alone (independent errors of 0.2 px per sticker edge), two s.d. of the
camera position: 3.4-4.9 mm for 20 poses within ±60 mm, 2.3-3.2 mm for 40, 0.7-1.0 mm for 40 poses within ±120 mm and 35°. Knowing the
principal point helps the direction, not the position.

## Part B: slip monitor (`src/rubiknetic/perception/slip.py`)

Share of slips flagged at the first check point (20,000 synthetic grasps per cell):

| Slip | 0-1 mm | 1.25 mm | 1.5 mm | 1.75 mm | ≥ 2 mm | 0-2° | 2.5° | 3° | 3.5° | ≥ 4° |
|---|---|---|---|---|---|---|---|---|---|---|
| measured noise | 0 | 0.3 % | 52 % | 99.7 % | 100 % | 0 | 0.1 % | 52 % | 100 % | 100 % |
| twice the noise | ≤ 0.5 % | 8 % | 54 % | 95 % | ≥ 99.8 % | ≤ 0.1 % | 5 % | 54 % | 97 % | ≥ 99.9 % |
| 2 % gross errors, 10 % missing poses | 3 % | 3 % | 43 % | 81 % | 81 % | 3 % | 3 % | 44 % | 81 % | 81 % |

- In the last row nearly all misses are check points without a pose: UNKNOWN, not OK.
- With gross errors 5.0 % of the grasps with an allowed slip end in a stop if the warning is kept, 3.6 % if a good second
  check clears it.
- **The noise is mild:** Gaussian, scaled to the step-17 figures (median 0.29, 95 % 0.48 mm change of pose), from an unmoved gripper and
  a cube without contact. Real slips, new occlusions and robot motion are not in it.
- **New limit on a step-17 statement.** Step 17 inferred that a poor calibration is good enough for the slip test. That holds
  only while the gripper stays in place. With the poor calibration (C-off, nominal) and no slip at all, a gripper move of 20 mm looks
  like up to 1.0 mm of slip, a turn of 25° like 1.1 mm, and a move of 60 mm like up to 3.4 mm (18 of 40 moves flagged). Without noise
  in the calibration images it is 0.5 mm at 60 mm.
- A grasp with only one valid check point is never compared with anything. The plan's rule still allows the handoff.

## Part C: colour detector on rendered images (set K)

- 80 of 1,471 regions have the wrong colour, all of them orange read as yellow in over-exposed images (255, 182-212, 0-12). The other
  111 are 3-5 px off, mostly partly covered stickers.
- R1 and R2 therefore need the second, shorter exposure. The matching step also drops wrong colours by position.

## Part D: camera subsets (late addition to step 17; set K; not a test)

Set T was not opened, because the step-17 protocol allows a second run on it only for a programming error. The saved estimates
hold only four-camera poses, so the pose fit was repeated on set K. All four cameras give exactly the step-17 figures again.
Nominal sensor, C-off, cameras numbered 0-3 (calibration made with all four):

| Cameras | Scenes without a pose (of 27) | Median error, mm | Change of pose, mm: median, 95 %, largest |
|---|---|---|---|
| all four | 0 | 0.86 | 0.24, 0.43, 0.51 |
| best three (0, 2, 3) | 0 | 0.83 | 0.20, 0.40, 0.53 |
| worst three (1, 2, 3) | 0 | 1.11 | 0.45, 0.84, 1.23 |
| best two (0, 2) | 0 | 0.79 | 0.24, 0.46, 0.51 |
| worst two (1, 3) | 0 | 1.42 | 1.04, 2.89, 4.94 |
| 0 alone | 0 | 1.10 | 1.25, 2.61, 3.21 |
| 1, 2, 3 alone | 26, 0, 8 | -, 1.22, 3.30 | -, (1.46, 2.94, 3.95), (2.97, 7.49, 9.16) |

One camera is not enough for a slip limit of 1.5 mm. Two are enough only if they are the right two. All 60 rows:
`results_step18_subsets.json`.

## Part E: render scripts

`step18_render_plan.py` (lists and refusals), `render_step18.py` (dry run and rendering), `step18_s1_from_renders.py` (S1 on the renders,
without labels). Refusals tested: PR3 unfinished, another MuJoCo job of this project, under 5 GB. The user's other project does
not block. **Not tested:** everything after the MuJoCo import, among it whether arm A reaches the poses.

## Problems found in the plan v2.1 (not edited)

1. **§2.2:** 20 target poses do not support the per-camera lines (above). Either the set grows (40 poses, ±120 mm: 160 renders per
   rig with one exposure, so 60 moved rigs need 9,600 renders instead of 4,800, about 2.5-3.2 h) or the lines per camera
   change. The user or coordinator decides; `PROPOSAL`: the wider set, with the arm's reach checked first.
2. **§2.1:** exposure is metered with a calibration, but S1 makes the calibration. S1 needs a fixed exposure rule.
3. **§2.3:** the text does not say what happens if the check after a slip warning is below the limit. Built as read: the warning stays and
   ends in SAFE_STOP.
4. **§2.4:** "calibration errors largely cancel" holds only for an unmoved gripper.
5. **§2.2:** a doubled phrase, "plus the arm's plus the arm's joint angles".

## After PR3

| Step | Renders at most | Minutes |
|---|---|---|
| R1, then S1 on it | 160 | 3 + about 2 |
| R2 | 480 | 8-10 |
| R3 | 288 | 5-6 |
| R4 | 640 | 10-13 |
| Total | 1,568 | 25-32 for the renders |

`PROPOSAL`: change the R1 target set before rendering. As planned, R1 will most probably end in NOT_CALIBRATED, and R3 and R4 cannot
start without an accepted S1 file.

## Checks

- 34 new tests passed (rig fit 9, slip monitor 16, render lists 9) on the code of `71ecb71f`. That code is unchanged since then and
  is the code of the final runs.
- **The step-17 tests were not run again:** the start was refused for lack of memory (1.8 GB available), and no further process was
  allowed. No file they test was changed.
- Peak memory of the S1 runs 0.8 GB.

## Deviations

- c5 uses three s.d. where the protocol says two (stricter). The wide sets, the failures on them and the geometry study are not in the
  protocol.
- Short Python edits of source files ran on Windows while a WSL run was active, so for seconds two Python processes existed.
- One helper script was started from a shared scratch folder and picked up another agent's `inspect.py`. That script read a PR2 record in
  another worktree and printed its key names. Nothing was written, and nothing of PR3 was read.
