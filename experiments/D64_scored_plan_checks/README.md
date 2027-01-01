# Checks of the compiled G4 plans before the freeze: list and real gaps

2026-12-26. DEVELOPMENT; UNSCORED. Static geometry only: no simulation step, no plan compiled or changed. Labels: `FACT`, `INFERENCE`, `ASSUMPTION`, `PROPOSAL`.
Why: P-239. The planner's own gap values can be too large, so every scored plan is to be measured with the corrected method before the freeze. When this page was written the scored plans did not exist; everything here was tried on the 28 development plans only (D10, PR2, PR3). **Update (2027-01-01):** the 30 scored plans are made and measured, none touches, and they are frozen (P-307, P-310, P-312).

## 1. In short

1. **Two programs are ready:** `plan_table.py` writes and later checks the list of the plans; `gap_check.py` measures the real gaps along all their paths. Neither judges a plan.
2. **All 28 development plans are measured** (`FACT`): 3,974 paths, none touches; none of the measured kinds of path was left out. 22 lie below a limit of the planner, 7 of them at the grip depth that the tour used.
3. **An independent reader found the check sound** (`docs/REVIEW_D64_GAP_CHECK.md`, `dda3ecba` on `g4-decision-audit`). A second way without MuJoCo, his own, gives the same smallest gaps: 190 of 200 values within 0.001 mm; the other ten are not comparable.
4. **Every number compared agrees with 2026-12-24** (1,469 numbers and 3,705 values stored in the plans). That is the same method and shows only that nothing was broken.
5. After every turn B's open fingertips pass the cube's edge with 2.2 mm to spare by geometry. **In the 60 turns of PR3 no force of a fingertip was recorded there** (section 6, corrected).
6. **Three plans spoiled on purpose** were all found by the whole command (`results/spoiled_plans.md`).
7. **Measured again on 2026-12-27 with the present programs** (checksum of all three `b8df50c1ef875a87824d847ab9100c541843345f1d7c890a99a6614ab30eda48`): all 28 plans, 4,858 paths, none touches, 22 below the planner's limit as before, none unmeasured. Every value of the earlier result is the same (each row has two new fields). New is the hand-over, 884 paths, smallest gap between the two arms 1.9 mm with the two-layer grip (straddle) and 12.9 mm with the one-layer grip (c1); smallest gap of all with c1: 12.1 mm, arm to stand. Files `results/dev28_*_2026-12-27.*`; the earlier files are kept. All 43 tests pass, the ten with the robot's shapes included. Where this page still says that this has to be done (sections 2, 5 and 7), it is done.

8. **Changed on 2026-12-30: the turned targets of round 4** (branch `g4-freeze-r4`; read twice by a second reader, a model: "may be pinned as they are" (`../E9_scored_g4/patches/r4/REVIEW_R4.md`); checksum not in the log yet). Checksum of all three programs now `ebe5449afab9fa8666f9ffb78af1149e3696cac8f432fd0e1b02efde121ed961`; items 1 to 7 were measured with the older ones.
   - At every receive that the robot aims (P-277) the turned target is measured in place of the planned one, with the angle from the robot's own `aim.py`, and every path after it twice: turned back, and still turned.
   - **The cube, and arm B's targets at it, then stand beside the plan** (up to 2.5 mm along x), because the robot leaves that direction out when it turns back. The first version had left them at the planned place. `FACT`, against `B_target_offset_mm` in the records of round 4: at the 27 aimed turns the calculated place is at most 0.95 mm off the robot's own (mean +0.26, correlation 0.97).
   - These are the places the robot is **sent** to. What the arms miss them by is in no plan and is not measured.
   - New word: **out of reach**. `confirm` refuses a result without the angle, with other numbers, with an angle that is not the plan's own, with a missing path, with a value that is no number, or with other planner files. `--no-aim` measures as before, only to compare.
   - **Round 4's ten plans, old against new** (`results/round4_gaps_2026-12-30.*`): 1,293 paths, of which 1,200 can be compared; 1,057 identical, 143 changed, all of them after an aimed receive; no word changed. Smallest gap per plan 9.7 to 9.8 mm (arm to stand in carries), before 9.5 to 9.8; largest losses 12.05 to 11.19, 10.32 to 9.71, 10.41 to 9.81 mm.
   - **The 28 development plans again** (`results/dev28_gaps_2026-12-30.md`, measured by the second reader): without the angles all 43,722 distances of the 4,858 paths are the old ones; with them 60 aimed receives, 5,653 paths, nothing touches, nothing is out of reach; 15 paths go from "free" to "below the planner's limit" (14.4 to 14.6 mm).
   - **Measure twice only in the same folder:** the scene's checksum contains the full path of the shape files, so `verify` and `plan_provenance.py` say "differs" in a checkout elsewhere (same page).

## 2. How to run it

Linux, in the project's Python environment, from any folder. `CODE` is the checkout that holds planner, plans and the robot's shapes (`third_party_cad`, not in the repository).

```
python -B plan_table.py write  --code CODE --plans FOLDER --trials LIST.json --out plans.json          # also writes plans.md
python -B gap_check.py measure --code CODE --table plans.json --work WORKFOLDER --out gaps.json        # interrupted: the same command goes on
python -B gap_check.py report  --result gaps.json --out gaps.md
python -B gap_check.py confirm --code CODE --result gaps.json --list LIST.json --pin SUM               # does the result cover the finished trial list? no MuJoCo
python -B plan_table.py verify --code CODE --table plans.json --provenance REPORT.json                 # later
python -B gap_check.py verify  --code CODE --table plans.json --result gaps.json                       # later
```

`FOLDER` and `LIST.json` are paths inside `CODE`; for the scored test `experiments/D28_g4_planner/results/compiled/scored_g4` and `experiments/E9_scored_g4/scored_trials.json`. The plans must be committed before.
**For the scored plans, before a trial list exists:** `plan_table.py write --before-list c1` instead of `--trials LIST.json`; every plan in the folder is then listed and measured. The order of work is in `RULE_PROPOSAL.md`, section 2. That list says of no plan that it is in use, so it is **not for the proof of origin (NR2)**: when the trial list is finished, a second list is written with `--trials`, and `verify --provenance` gets that one. At the freeze `gap_check.py verify` runs once more, because `confirm` compares the plans, but not the planner's files or the scene.
One process, 0.77 GB of memory at its peak. About 40 s for a plan with `--planner-view` and both grip depths (28 plans: about 20 minutes), about 10 s with `--grip-depths trial` and without it. `--minutes M` begins no further plan after M minutes, so the work can be done in short pieces.
Not beside another MuJoCo run of the project, and in the foreground: on 2026-12-25 it ran in the background beside an approved run when the memory of the machine gave out, and both were ended. Check the free memory of the whole machine first, not only that of Linux.

Tests: `python -B -m pytest -p no:cacheprovider test_d64_plan_checks.py` (with `D64_CODE=CODE` if the shapes lie in another checkout). All 43 tests passed on 2026-12-27 with the present programs, also the 10 that use the robot's shapes.
Further programs: `compare_reference.py` (section 5), `open_hand.py` (section 6), `text_corrections.py` (checks the proposed corrections).

## 3. What the list holds and checks (`plan_table.py`)

For every plan: file, trial, seed, draw, grip depth, the turns in order with face, direction and side, the cube's state afterwards, full checksum, the commit that last changed the file.
- The face is worked out from the cube's attitude in the hands, not copied; half or quarter turn from the swept angles. Both must agree with the name in the plan, the planner's own steps, the draw's scramble and the trial.
- Two independent cube models (`cube_logic`) must give the same legal state after the turns.
- A missing, extra, unreadable, uncommitted or changed plan is a refusal. A plan that no trial uses must be named by hand (`--no-trial`); skipped draws come from the trial list.

Not checked:
- **The sense of a quarter turn.** A plan holds clockwise or counter-clockwise only as a name; the run turns that into motion. The name is compared, the motion is not.
- **NR2, whether the plans come from the frozen planner.** Nothing in a plan file proves that. The project has a program for it that compiles every plan again (`experiments/E9_scored_g4/plan_provenance.py`, P-192). `verify --provenance` reads its report and demands, for every trial's plan of the list, "compiled again, byte for byte the same", with the checksum of the list. That closes the gap as soon as that program has run on the scored plans. It was tried with that program's own report format and a stand-in for the compiler; no plan was compiled here.
- Skipped draws are listed, but their reason is not checked here (that program does it).

## 4. What the gap check measures (`gap_check.py`)

One line per path: kind of path, grip depth, word, smallest gap, the two parts, where on the path, the planner's limit if it has one, and the value stored in the plan.

| Word | Meaning |
|---|---|
| touches | gap of 0 or less |
| below the planner's limit | no contact, but less than the limit the planner itself uses on this path |
| free | neither. On many paths the planner has no limit; then "free" only means "no contact" |
| not measured | the way could not be worked out |

**Gaps below 5 mm without contact** at the grip depth of the trial have a section of their own, whatever their word. B's open fingertip after a turn is named there once, as long as it has 2.2 mm.

Every gap is given twice: with the hull that the planner adds around each finger (the words use this one, as the planner does), and without it, for the parts that the simulation has.

Limits are read from the planner's files: transit 15 mm (an arm to itself 10), carry 10 mm (to the stand 10), B's way to a turn at the side 15 mm or what the holding hand itself leaves (14.7), with the 0.1 mm the planner allows there.

- **Method:** that of `CLEARANCE_REMEASURE.md` (D62): MuJoCo is asked for the distance of every pair of parts, at most 0.01 rad per joint between two postures. `reach.py` and the other planner files are imported, not changed.
- **New against 2026-12-24:** ways that nobody had measured, neither the planner nor D62: B leaving after A has taken the cube, B going up before and coming down after a carry, B's hand rolling back at its pre-grasp, a carry with B's hand still rolled, B's open hand rolling back after a turn, and (written, not measured yet) the hand-over with both hands at the cube. Also new: the gap of the cube itself to the stand and the table, and the stand on every path.
- **Tied to its inputs:** checksums of the list and every plan, of all planner files that were loaded or read, of the complete scene with all shapes, of these programs, versions, settings and the commit. Files outside the repository are counted and summed up, not named. Planner files that differ from the commit are a refusal. (Until 2026-12-26 one planner file, which Python takes from its store of translated files, was missing here. The trial with spoiled plans brought it to light; it is closed, tested, and all plans were measured again with the same values.)
- **Interrupted work:** each finished plan is one file in the work folder with the fingerprint of all inputs. Parts with another fingerprint, damaged or changed parts are a refusal. At the end everything is checked again; if something changed meanwhile, there is no result.

## 5. Tried on the development plans

**The list:** all 28 plans pass; the turns of every plan agree with the draw's scramble, the trial, the planner's steps and the worked-out faces (`results/dev28_plans.md`).

**These results belong to the programs at `96820eb2`.** Since then they were extended, so `verify` calls them different until all plans are measured again (about 20 minutes). The gaps below do not depend on the additions. `confirm` accepts them for the ten plans of PR3 and of PR2; the section below 5 mm says "not noted" for them.

**The gaps** (`results/dev28_gaps.md`; every path in `dev28_gaps.json.gz`, to be unpacked before `verify` or `report`). Smallest gaps in millimetres, both grip depths:

| Path | Number | Smallest | Without the extra hull | Between | Below the planner's limit |
|---|---|---|---|---|---|
| carry | 286 | 0.6 | 0.6 | arm A and stand | 6 (three D10 carries at two depths; route excluded since P-188) |
| B's open hand rolls back after the turn (new) | 168 | 2.2 | 2.2 | B's fingertip and cube | no limit |
| B's line to its grasp | 442 | 9.1 | 9.9 | arm to arm | no limit |
| B leaves after A took the cube (new) | 442 | 9.1 | 12.8 | arm to arm | no limit |
| transit | 442 | 10.3 | 10.9 | arm A and table | 16 |
| A leaves its old grasp | 442 | 11.2 | 11.2 | arm A to itself | no limit |
| A goes to its new grasp | 442 | 12.1 | 12.1 | arm A and stand | no limit |
| turn | 168 | 12.9 | 12.9 | arm to arm | no limit |
| all others | 1,142 | 14.0 or more | 14.0 or more | | 0 |

- **The 16 transits** are 13 different ones (three count at both grip depths). Three pass the table at 10.3 mm, 13.4 without the extra hull. Ten pass arm B at 14.3 mm, only with the two-layer grip; without the extra hull they have 15.8 mm, more than the limit.
- **At the grip depth of the tour** 7 paths lie below a limit: the three D10 carries, 528146 step 28, 528151 step 12, 528163 step 26, 528167 step 15.
- The cube itself comes no closer to the stand than 9.7 mm (in carries; the planner writes this value down but has no limit for it).
- One path does not begin where the arm is: 528149 (D10), step 14, a carry that starts a whole joint turn away. That is the known fault of P-193; the program names it without being told.
- A carry with B's hand still rolled does not occur in these plans.

**Beside the numbers of 2026-12-24** (`results/dev28_comparison.json`, made by `compare_reference.py`): no difference in number and smallest gap of each kind of path, in the 22 paths below a limit (gap, planner's value, the two parts), in the ten smallest gaps and in 663 values beside the stand. The planner's own check, made again here, gives the 3,705 values that the plans store. "A goes to its new grasp" was 19.1 mm then, because the stand was listed separately (12.1).

**Spoiled on purpose** (`results/spoiled_plans.md`): one transit bent by 0.30 rad, one by 0.22 rad, one carry with a wrist joint a whole turn off. All three are found as "touches", while the plans themselves still store 12 to 19 mm. With the old list the changed plans are refused; so are a missing plan and a changed planner file. The list alone does not notice a bad path. It is not made for that.

## 6. B's open hand after a turn

**What happens.** After every turn B opens its hand, stays where it is and rolls the hand back by 90 or 180 degrees before it leaves (`two_arm.py`, `move`). Its two open fingers then circle around the cube. When they are at 45 degrees, an edge of the cube points at each finger. The planner checks the turn with the closed hand only; this way it does not look at, and neither did the measurement of 2026-12-24.

**The number (`FACT`, geometry).** 2.23 mm between fingertip and cube edge, in all 168 turns of all 28 plans, on all three sides: it depends on the hand and the cube, not on the plan.

**To be checked by hand:** the inner side of the open finger is 42.5 mm from the roll axis; the cube is 56.95 mm wide, so its edge is 28.475 mm x 1.41421 = 40.27 mm from the axis; 42.5 - 40.27 = 2.23. `open_hand.py` calculates it in both ways, by MuJoCo's distance in steps of one degree and from the corner points of the parts (`results/open_hand.json`). The fingertip reaches 6.2 mm past the cube's near face at that moment.

**In the simulation there is more room** (from the reader, checked by hand): the simulated cube has edges rounded by 2.5 mm, the planner's cube is a sharp box. Its edge is 40.27 - 2.5 x 0.41421 = 39.23 mm from the axis, which leaves 3.3 mm. Against that, the hand rolls back while it is still opening (up to 0.8 mm less) and is not exactly in line with the cube.

**What the records of PR3 show (`FACT`).** The trace files hold the force of each fingertip on the cube every 5 ms (`tr`, columns 5 and 6 counted from 0 for arm B). In the 60 turns of PR3 no fingertip force was recorded during a roll back; the smallest gap worked out from the recorded positions is about 1.4 mm.
- The roll back is the last second of phase `TURN`. Counted there by the reader and again here: 12,060 samples, largest force 0.0 N. The last force ends at most 0.13 s after the command to open.
- In phase `TR`, B's way out afterwards, it is also 0.0 N in all 70,954 samples. (P-265 calls `TR` the roll back; the result is the same.)
- The 1.4 mm are the reader's calculation. Checked here: the cube's sideways offset while an edge passes a finger is 1.27 mm at most (reader: 1.31). With the hand taken as fully open that leaves 2.0 mm; `INFERENCE`: the rest is the hand that is not yet fully open.
- Between two samples nothing is recorded; a contact shorter than 5 ms could be missed.

**What it means.** The margin is small, and nothing in the planner guards it. In the 60 turns of PR3 it was enough; D10 and PR2 were not looked at. After the scored run the same look at the trace files costs nothing.

> **Corrected on 2026-12-26.** Two earlier versions of this section were wrong.
> - The first said that only a hull which the simulation does not have comes so close. The real fingertip comes exactly as close.
> - The second said that a fingertip "may brush the cube's edge" and that the records do not count contacts of the fingertips. Both are withdrawn: the trace files record the forces, and they are zero. I had looked only at the summaries of the tours. The 2.7 mm of B's hand quoted there were the largest error over the whole turn, under load, in any direction; only 4 of 60 turns exceed 2.23 mm at all. P-265 corrects P-261, which had taken this over.

## 7. What it cannot show

- **The real motion.** Following errors of 1 to 3 mm, bending, and corrections made during the run come on top. The simulation's contact record stays the judge.
- **Between two postures** nothing is measured. The reader worked out that this hides nothing in the 59 different transits and carries (gaps to table and stand and between the arms) and in the turns, because the arms move too little from one posture to the next. The one exception is the known D10 carry past the stand (0.6 mm). For other kinds of gap (`INFERENCE`): a gap of 1 to 3 mm does not prove that nothing touches in between.
- **The run's own detours:** a repeated receive, stops, and the ways of the fault tours (dropped grasp, jam, opening too early) are not in a plan and not measured.
- **Both hands closed on the cube: not in these results.** Between two hand-over steps both hands hold the cube. The reader worked out the gap between the fingertips of the two arms there: **1.95 mm with the two-layer grip, 12.95 mm with the one-layer grip** that all scored tours use; at the other hand-overs 12.5 mm or more. The 1.95 mm were known (`experiments/D26_handoff_pilot/d22_straddle/README.md:43`) and are the smallest gap between the arms in the two-layer tours, smaller than the 9.1 mm in section 5.
  - The present program measures it: one row per hand-over, in which one hand closes and then the other opens. It was worth the change because this posture occurs at every hand-over and holds the smallest gap between the arms. The price: all plans must be measured again.
  - **Written and not tried with the robot's shapes.** Two tests wait for MuJoCo and compare with the reader's 1.95 and 12.95 mm.
- **Fingertips on the cube they hold** are not counted.
- **Shapes** are convex hulls, as in the simulation. "(extra hull)" marks the hull around a finger. In the simulation the finger itself has no contact at all, only its tip; a finger that touches something would not be noticed there.
- It does not say whether a gap is enough.

## 8. Open decisions (`PROPOSAL`; no answer exists)

The programs show what the proposed rule needs (gaps below 5 mm, draws listed as `path_touches`), but decide nothing by it.

**A. What happens with a scored plan that touches or comes too close?** Decided: P-278, 2026-12-27. The rule, and where the user's words end, is in `RULE_PROPOSAL.md`; the changes in other programs are drafts in `patch_drafts/`.

**B. Which grip depth counts?** All scored tours grip one layer deep. Recommended: judge that depth, report the other.

**C. Do the ways without a limit of the planner need one?** Recommended: no new limit now; report the smallest gaps, and treat only "touches" as in A.

**D. B's open hand (section 6).** Recommended: change nothing for G4, state the margin among the limits (correction 12), and look at the same forces in the trace files after the scored run.

**E. The texts that name gaps:** `TEXT_CORRECTIONS_PROPOSAL.md` has the exact old and new text of each. Eleven are on `main` (P-267); seven wait for the freeze.
