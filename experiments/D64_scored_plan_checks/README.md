# Checks of the compiled G4 plans before the freeze: list and real gaps

2026-12-26. DEVELOPMENT; UNSCORED. Static geometry only: no simulation step, no plan compiled or changed. Labels: `FACT`, `INFERENCE`, `ASSUMPTION`, `PROPOSAL`.
Why: P-239. The planner's own gap values can be too large, so every scored plan is to be measured with the corrected method before the freeze. The scored plans do not exist yet; everything here was tried on the 28 development plans only (D10, PR2, PR3).

## 1. In short

1. **Two programs are ready:** `plan_table.py` writes and later checks the list of the plans; `gap_check.py` measures the real gaps along all their paths. Neither judges a plan.
2. **All 28 development plans are measured** (`FACT`): 3,974 paths, none touches, none left out. 22 lie below a limit of the planner, 7 of them at the grip depth that the tour used.
3. **Every number compared agrees with 2026-12-24** (1,469 numbers and 3,705 values stored in the plans). That shows nothing was broken; it is the same method, not a second one.
4. **New:** after every turn B's open fingertips pass the cube's edge with only 2.2 mm to spare (section 6).
5. **Three plans spoiled on purpose** were all found by the whole command (`results/spoiled_plans.md`).
6. Not reviewed by anyone else yet: `READER_CHECKLIST.md`.

## 2. How to run it

Linux, in the project's Python environment, from any folder. `CODE` is the checkout that holds planner, plans and the robot's shapes (`third_party_cad`, not in the repository).

```
python -B plan_table.py write  --code CODE --plans FOLDER --trials LIST.json --out plans.json          # also writes plans.md
python -B gap_check.py measure --code CODE --table plans.json --work WORKFOLDER --out gaps.json        # interrupted: the same command goes on
python -B gap_check.py report  --result gaps.json --out gaps.md
python -B plan_table.py verify --code CODE --table plans.json --provenance REPORT.json                 # later
python -B gap_check.py verify  --code CODE --table plans.json --result gaps.json                       # later
```

`FOLDER` and `LIST.json` are paths inside `CODE`; for the scored test `experiments/D28_g4_planner/results/compiled/scored_g4` and `experiments/E9_scored_g4/scored_trials.json`. The plans must be committed before.
One process, 0.77 GB of memory at its peak. About 40 s for a plan with `--planner-view` and both grip depths (28 plans: about 20 minutes), about 10 s with `--grip-depths trial` and without it. `--minutes M` begins no further plan after M minutes, so the work can be done in short pieces.
Not beside another MuJoCo run of the project, and in the foreground: on 2026-12-25 it ran in the background beside an approved run when the memory of the machine gave out, and both were ended. Check the free memory of the whole machine first, not only that of Linux.

Tests: `python -B -m pytest -p no:cacheprovider test_d64_plan_checks.py` (with `D64_CODE=CODE` if the shapes lie in another checkout). 32 tests, all passed together on 2026-12-26; 8 of them use the robot's shapes and are skipped without them.
Further programs: `compare_reference.py` (section 5), `open_hand.py` (section 6).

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

Every gap is given twice: with the hull that the planner adds around each finger (the words use this one, as the planner does), and without it, for the parts that the simulation has.

Limits are read from the planner's files: transit 15 mm (an arm to itself 10), carry 10 mm (to the stand 10), B's way to a turn at the side 15 mm or what the holding hand itself leaves (14.7), with the 0.1 mm the planner allows there.

- **Method:** that of `CLEARANCE_REMEASURE.md` (D62): MuJoCo is asked for the distance of every pair of parts, at most 0.01 rad per joint between two postures. `reach.py` and the other planner files are imported, not changed.
- **New against 2026-12-24:** ways that nobody had measured, neither the planner nor D62: B leaving after A has taken the cube, B going up before and coming down after a carry, B's hand rolling back at its pre-grasp, a carry with B's hand still rolled, B's open hand rolling back after a turn. Also new: the gap of the cube itself to the stand and the table, and the stand on every path.
- **Tied to its inputs:** checksums of the list and every plan, of all planner files that were loaded or read, of the complete scene with all shapes, of these programs, versions, settings and the commit. Files outside the repository are counted and summed up, not named. Planner files that differ from the commit are a refusal. (Until 2026-12-26 one planner file, which Python takes from its store of translated files, was missing here. The trial with spoiled plans brought it to light; it is closed, tested, and all plans were measured again with the same values.)
- **Interrupted work:** each finished plan is one file in the work folder with the fingerprint of all inputs. Parts with another fingerprint, damaged or changed parts are a refusal. At the end everything is checked again; if something changed meanwhile, there is no result.

## 5. Tried on the development plans

**The list:** all 28 plans pass; the turns of every plan agree with the draw's scramble, the trial, the planner's steps and the worked-out faces (`results/dev28_plans.md`).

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

**Correction.** The first report named only the extra hull around the finger, "which the simulation does not have", as the nearest part. That sounded like a gap on the safe side. It is not: the real fingertip, which the simulation does have, comes exactly as close.

**What it means.** 2.2 mm is what remains if hand and cube stand exactly where they should. In the 60 turns of the PR3 tours B's hand was off its target by up to 2.7 mm at some moment of the turn (half of the turns: 1.7 mm or more; `FACT`, `armB_track_err_mm`, highest value over the whole turn, in any direction). `INFERENCE`: a fingertip may brush the cube's edge during the roll back.

**What it does not mean.**
- Not that it touched. In those 60 turns no cubie rotated by more than 0.06 degrees during the roll back, and the cube's state never changed (`FACT`). No other part of the robot touched the cube.
- But also not that it did not: the records do not count contacts of the fingertips, because they are allowed to touch the cube. When the largest following error occurred is not recorded in the summary either.
- It is no fault of a plan and says nothing against a verdict. Whether it matters for a real cube and a real hand is open.

## 7. What it cannot show

- **The real motion.** Following errors of 1 to 3 mm, bending, and corrections made during the run come on top. The simulation's contact record stays the judge.
- **Between two postures** nothing is measured. `INFERENCE`: with 0.01 rad per joint a hand can move a few millimetres between two postures, so a gap of 1 to 3 mm does not prove that nothing touches in between. (On 2026-12-24 sampling the carries finer changed no gap by more than 0.16 mm.)
- **The run's own detours:** a repeated receive, stops, and the ways of the fault tours (dropped grasp, jam, opening too early) are not in a plan and not measured.
- **Gripping:** fingertips on the cube they hold are not counted, nor is the opening and closing of a hand.
- **Shapes** are convex hulls, as in the simulation. "(extra hull)" marks the hull around a finger. In the simulation the finger itself has no contact at all, only its tip; a finger that touches something would not be noticed there.
- It does not say whether a gap is enough.

## 8. Open decisions (`PROPOSAL`; nothing is built in, no answer exists)

**A. What happens with a scored plan that has a real gap below a limit of the planner?** To be decided before anybody looks at the scored plans.

| Option | For | Against |
|---|---|---|
| A1. Report it, keep the plan; stop only if a path touches | plans stay those of the frozen planner; the limits are safety margins, and four such transits were flown without contact | a tour may fail for a reason known before |
| A2. Take the draw's replacement (next r), as for a draw that cannot be compiled | keeps the planner's stated margin | a new reason for skipped draws; it counts against the 5 % limit (about one draw in 31), while 3 of the 28 (one layer deep; 9 of the 28 if both depths count) of the development plans would be hit; needs a change of the rules |
| A3. Repair the planner and compile again | removes the cause | changes the planner after the round it was tried in, so a new round would be needed |

Recommended: **A1**, with the list of such paths written into the pre-registration before the run, and with "touches" brought to the user before the freeze.

**B. Which grip depth counts?** All scored tours grip one layer deep. Recommended: judge that depth, report the other.

**C. Do the ways without a limit of the planner need one?** Recommended: no new limit now; report the smallest gaps, and treat only "touches" as in A.

**D. B's open hand (section 6).** Recommended: change nothing for G4, because it would change the frozen controller; state the 2.2 mm in the pre-registration's limits; and, if it is to be known, look at the fingertip contacts of one turn in a repeated development tour. That is a simulation and needs its own approval.

**E. The texts that name gaps:** `TEXT_CORRECTIONS_PROPOSAL.md` has the exact sentences.
