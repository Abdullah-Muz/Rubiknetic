# Checks of the compiled G4 plans before the freeze: list and real gaps

2026-12-25. DEVELOPMENT; UNSCORED. Static geometry only: no simulation step, no plan compiled or changed. Labels: `FACT`, `INFERENCE`, `ASSUMPTION`, `PROPOSAL`.
Why: P-239. The planner's own gap values can be too large, so every scored plan is to be measured with the corrected method before the freeze. The scored plans do not exist yet; everything here was tried on the 28 development plans only (D10, PR2, PR3).

## 1. In short

1. **Two programs are ready:** `plan_table.py` writes and later checks the list of the plans; `gap_check.py` measures the real gaps along all their paths. Neither judges a plan.
2. **The trial on the development plans is UNFINISHED: 22 of 28 plans are measured** (D10 and PR2 whole, PR3 528163 to 528166). It was stopped at 16:39 on 2026-12-25 because the machine ran short of memory. Missing: 528167 to 528172.
3. **So far every number compared agrees with those of 2026-12-24;** nothing touches.
4. **New (`FACT`, 22 plans):** after every turn B's open hand rolls back with only 2.2 mm to the cube's corner. Nobody had measured this way; the planner does not look at it. It is the same in every plan.
5. The list of all 28 plans is written and holds: `results/dev28_plans.md`.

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
One process, about 0.7 GB of memory at its peak (one plan, without `--planner-view`; not measured for a whole run). About 40 s for a plan with `--planner-view` and both grip depths, about 10 s for one grip depth without it (one plan tried). `--minutes M` ends in time before the next plan.
While another program of the project runs that refuses to start beside a second simulation (`aim_launch.py` looks for "rubiknetic" in the command line or working folder of every process that has MuJoCo loaded), use a working folder and paths without that word.

Tests: `python -B -m pytest -p no:cacheprovider test_d64_plan_checks.py` (with `D64_CODE=CODE` if the shapes lie in another checkout). 30 tests: 29 passed together on 2026-12-25, among them the 8 with the robot's shapes; the 30th (provenance report) was written afterwards and passed alone.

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

Limits are read from the planner's files: transit 15 mm (an arm to itself 10), carry 10 mm (to the stand 10), B's way to a turn at the side 15 mm or what the holding hand itself leaves (14.7), with the 0.1 mm the planner allows there.

- **Method:** that of `CLEARANCE_REMEASURE.md` (D62): MuJoCo is asked for the distance of every pair of parts, at most 0.01 rad per joint between two postures. `reach.py` and the other planner files are imported, not changed.
- **New against 2026-12-24:** ways that nobody had measured, neither the planner nor D62: B leaving after A has taken the cube, B going up before and coming down after a carry, B's hand rolling back at its pre-grasp, a carry with B's hand still rolled, B's open hand rolling back after a turn. Also new: the gap of the cube itself to the stand and the table, and the stand on every path.
- **Tied to its inputs:** checksums of the list and every plan, of all planner files that were loaded or read, of the complete scene with all shapes, of these programs, versions, settings and the commit. Files outside the repository are counted and summed up, not named. Planner files that differ from the commit are a refusal.
- **Interrupted work:** each finished plan is one file in the work folder with the fingerprint of all inputs. Parts with another fingerprint, damaged or changed parts are a refusal. At the end everything is checked again; if something changed meanwhile, there is no result.

## 5. Tried on the development plans

**The list:** all 28 plans pass; the turns of every plan agree with the draw's scramble, the trial, the planner's steps and the worked-out faces (`results/dev28_plans.json`, `.md`).

**The gaps: UNFINISHED, 22 of 28 plans** (`results/dev_22_of_28_unfinished.json`; a comparison of the finished parts, not a result file of the program):

| Compared with 2026-12-24 (D62) | Numbers | Differences |
|---|---|---|
| paths below a limit: which ones | 18 of the 22 listed there; the other 4 are in plans not yet measured | none, none too many |
| their real gap, the planner's value, the two parts | 54 | none |
| the stand beside arm A's ways, real and planner's value | 1,032 | none |
| the planner's check made again against the values stored in the plans | 2,860 | none (0.001 mm) |

Smallest gaps in millimetres, both grip depths, 3,114 paths (2,094 of them also measured on 2026-12-24):

| Path | Smallest | Between | Below the planner's limit |
|---|---|---|---|
| carry | 0.6 | arm A and stand | 6 (three D10 carries at two depths; route excluded since P-188) |
| B's open hand rolls back after the turn (new) | 2.2 | B's finger (extra hull) and cube | no limit |
| B's line to its grasp | 9.1 | arm to arm | no limit |
| B leaves after A took the cube (new) | 9.1 | arm to arm | no limit |
| transit | 10.3 | arm A and table | 12 |
| A leaves its old grasp | 11.2 | arm A to itself | no limit |
| A goes to its new grasp | 12.1 | arm A and stand | no limit |
| all others | 12.9 or more | | 0 |

- One path does not begin where the arm is: 528149 (D10), step 14, a carry that starts a whole joint turn away. That is the known fault of P-193. The program names it without being told.
- "A goes to its new grasp" was 19.1 on 2026-12-24; there the stand was counted in a separate table (12.1). No contradiction.
- A carry with B's hand still rolled does not occur in these 22 plans.

**Bad paths on purpose** (tests, plan 528163, one posture in the middle of a transit bent; the plan's stored values untouched and still "free"): bent by 0.30 rad it is found as "touches", by 0.22 rad as "below the planner's limit". At 0.20 rad 16.3 mm were real where the planner's check said 54.6.

**Not yet shown:**
- the six missing plans, and with them a complete result file, its `verify` and its page on real plans;
- `compare_reference.py`, which compares a complete result, has not been run;
- the whole command, from list to page, on a plan with a bad path (so far only the measuring part and the words);
- the program's going on after an interruption is tested with a stand-in, and real parts were saved; the six plans have not been added to them.

## 6. What it cannot show

- **The real motion.** Following errors of 1 to 2 mm, bending, and corrections made during the run come on top. The simulation's contact record stays the judge.
- **Between two postures** nothing is measured. `INFERENCE`: with 0.01 rad per joint a hand can move a few millimetres between two postures, so a gap of 1 to 3 mm does not prove that nothing touches in between. (On 2026-12-24 sampling the carries finer changed no gap by more than 0.16 mm.)
- **The run's own detours:** a repeated receive, stops, and the ways of the fault tours (dropped grasp, jam, opening too early) are not in a plan and not measured.
- **Gripping:** fingertips on the cube they hold are not counted, nor is the opening and closing of a hand.
- **Shapes** are convex hulls, as in the simulation. "(extra hull)" marks a hull around a finger that only the planner has; such gaps are on the safe side.
- It does not say whether a gap is enough.

## 7. Open decisions (`PROPOSAL`; nothing is built in, no answer exists)

**A. What happens with a scored plan that has a real gap below a limit of the planner?** To be decided before anybody looks at the scored plans.

| Option | For | Against |
|---|---|---|
| A1. Report it, keep the plan; stop only if a path touches | plans stay those of the frozen planner; the limits are safety margins, and four such transits were flown without contact | a tour may fail for a reason known before |
| A2. Take the draw's replacement (next r), as for a draw that cannot be compiled | keeps the planner's stated margin | a new reason for skipped draws; it counts against the 5 % limit (about one draw in 31), while 3 of the 28 (one layer deep; 9 of the 28 if both depths count) of the development plans would be hit; needs a change of the rules |
| A3. Repair the planner and compile again | removes the cause | changes the planner after the round it was tried in, so a new round would be needed |

Recommended: **A1**, with the list of such paths written into the pre-registration before the run, and with "touches" brought to the user before the freeze.

**B. Which grip depth counts?** All scored tours grip one layer deep. Recommended: judge that depth, report the other.

**C. Do the ways without a limit of the planner need one?** Recommended: no new limit now; report the smallest gaps, and treat only "touches" as in A.

**D. The texts that name gaps:** `TEXT_CORRECTIONS_PROPOSAL.md` has the exact sentences.
