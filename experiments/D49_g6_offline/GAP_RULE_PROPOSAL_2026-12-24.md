# Gaps of compiled plans: the check, and what its result may mean

2026-12-24, second version after the review `298c1b51` (`docs/REVIEW_G6_GAP_AND_LIST_2026-12-24.md` on `g5-d59-review2`). `PROPOSAL`; UNSCORED; NOT IN FORCE. Written before any scored plan of G4 and any plan of G6 exists. **G4's rule is decided with G4's freeze, not here.** Reason: P-239: the compiler reads near misses wrongly (a real 10.3 mm as 16.3 mm); collisions it finds.

## 1. The check

`python -B experiments/D49_g6_offline/gap_check.py --code CHECKOUT --known LIST --out NEW.json --plans PLAN.json ...`

- It measures nothing in its own way. The measuring program is D62's `clearance_remeasure.py`, the limits are those of its report; both are byte for byte those of `228aa114` and are compared with their SHA-256 before use. D62's check of the check runs first, every time.
- **New: a plan must be complete and genuine before its gaps count.** (1) Its operations are those of its own steps, one for one, and the steps hang together. (2) Everything the arms are sent to fits the grasps it names, by forward kinematics (genuine plans agree to 0.011 mm). (3) Its SHA-256 is the one in the list given with `--known`: a run's manifest, a trial list, a G6 compile
  summary (names the hashes from now on), a camera solve's `START.json`, or the output of `sha256sum`. A plan that fails one of them is `NOT_MEASURED`.
- Every plan gets one word, the worst first: `TOUCHES`, `NOT_MEASURED`, **`NEAR` (below 5 mm)**, `BELOW` (15 mm transits, 10 mm of an arm to itself, 10 mm carries with the stand), `OK`. Exit codes 13, 14, 12, 11, 0; 15 refused, **16 crashed**. 1 and 2 stay with Python and never mean a result.
- **`NOT_MEASURED` is never "ok".** Also for: a missing path, no joints found, a failed check of the check, and a plan whose stored values do not come out again, the distance to the stand included (compiled with another model).
- Judged is the grip that is flown (one layer). What lies below a limit only with the two-layer grip is listed. The output names gaps and operations, **never a move**, because whoever checks scored plans before a freeze must not see them.
- About 26 seconds and 0.6 GB for a six-turn plan (`FACT`, table below); about 1.5 minutes for a long one (`INFERENCE`).
- *Not looked at:* the arms' real motion (1 to 2 mm of tracking error and more), and the stand during arm A's moves without the cube (12.1 mm there, D35).
- **For plans that count** (`--counted`): the list must also name the turns of every cube and the commit it was made at; otherwise `NOT_MEASURED`. The compile summary now does; `gap_check.py --make-list` writes such a list for other plans. The result names each list with its SHA-256.
- **The registration step reads the result itself** (`g6_registered_list.py --gaps`) and works every word out again from the stored rows and the plans. `TOUCHES`, `NEAR`, `NOT_MEASURED`, a missing plan or another list than the compile summary: no list is written. `BELOW` is printed and registered.
- **Since the review `27331c66`:** the registered list names the result file with its SHA-256 and the word of every plan, under its own hash (G1). The result says with which `gap_check.py`, program files, commit, robot model and MuJoCo it was measured. Program files must be those of the registration's checkout, and all 14 geometry programs must be among them; robot model and MuJoCo those of the compile summary (G2). Every row must hold this plan's own values; two entries for one plan and a name given twice are refused (G3). The commit of the measured code may be a later one than that of the plans, because the files are compared one by one. *Not run with MuJoCo since this change.*
- *Known limit:* a plan cut everywhere in the same way is a smaller genuine plan. Only the list (hash, turns) shows that it is not the one that is meant.
- G4's `indep_check.py` is no help here: it runs the simulation twice to test the controller and looks at no plan (`FACT`, read).

**Tried with 40 damaged copies of a round-3 plan,** the reviewer's three among them, while the list vouched for the damaged file (`gap_check_damaged.py`, `results/gap_check_damaged_2026-12-24.json`): all 40 `NOT_MEASURED`, 38 of them before any gap was measured. Of 2,661 numbers that the arms are sent to, 300 drawn at random were changed a little (1 mm, 0.1 or 0.2 degrees): 300 found. All 28 genuine plans of D10, PR2 and PR3 pass questions 1 and 2.

**Proof on stored plans:** section 5.

## 2. The rule for G6 (`PROPOSAL`)

**Every plan is measured, every result is reported, and no result ever changes which cubes are solved.** A plan that touches or comes nearer than 5 mm stops the work before a list is registered, because then the compiler has a fault. Everything else is flown as it is.

| Result | Preparation (S1, practice) | Counted solves |
|---|---|---|
| `BELOW` | go on; list the places | **flown as it is,** listed with the solve |
| `NEAR` | **stop,** as for `TOUCHES`: look for the cause | lists with compiled plans: **stop before the registration.** Camera route: flown, the solve is named |
| `TOUCHES` | **stop:** the compiler has missed a collision. Find the cause before anything is counted | lists with compiled plans: **not registered.** Find the cause, repair the compiler for **all** plans, keep the cubes. Camera route (known only afterwards): flown; the simulation logs contacts and decides. Named at the top of the report |
| `NOT_MEASURED` | find the cause, measure again | lists with compiled plans: not registered before every plan is measured. Camera route: measured again after the run; if it stays so, the report says it |

- **When:** plans compiled beforehand before the list is registered. With cameras a plan exists only in the middle of its solve: it is measured after the run from the stored `plan.json`, and before the verdict is opened. Nothing in the solve waits for it, because nothing depends on it.
- **Why 5 mm:** the arms miss their path by 1 to 2 mm and more, so 1 mm is a likely contact and 14 mm is not. In all 28 plans so far only three carries of D10 were that near; one of them logged a contact, and that way has been excluded since P-188.
- **Why "flown" and not "made again":** 15 and 10 mm are search limits of the planner, not limits of a verdict. Whether an arm touches something is judged in the simulation, in every tour.

## 3. Why a plan is never replaced because of its gap

- `FACT` (`CLEARANCE_REMEASURE.md`): with the one-layer grip 3 of 221 transits lie below 15 mm. `INFERENCE`: a plan has such a place the more often, the longer it is: about 18 % of short solves (15 transits) and 31 % of long ones (27 transits).
- **So a new seed for every plan below the limit would remove long and awkward tours more often than easy ones.** The success rate would then be that of a friendlier set of cubes, and nobody would see it in the number.
- Safeguards: (1) this rule stands in the log before the first plan is made; (2) all plans are measured, also those of failed and never flown solves; (3) the check gets plans, no results; (4) no draw, solution or plan is chosen by its gap, and choice O (first or cheapest solution) must not use gaps either.
- **In every report:** how many plans got which word; the smallest real gap; k of N for plans `BELOW` and for the others side by side, without a conclusion from so few; the number of operations of both groups. Never the sentence "all plans keep 15 mm".

## 4. For G4's 30 scored plans (`PROPOSAL` for the freeze; decided there)

G4's plans exist before the freeze, so the rule must be fixed before they are made. About 3 of 30 will have a place below 15 mm (`INFERENCE`), so it will be needed.

| | What happens | For | Against |
|---|---|---|---|
| **A (recommended by the reviewer and me)** | all are flown; the freeze stops at `TOUCHES` or `NEAR` | no selection, no change of frozen code; a contact would be a true result | about 3 plans must be explained |
| B | the same cubes, another way for the arms, by a fixed rule for all plans | no selection; the gaps are really kept | changes the frozen compiler; the practice round then stands for other ways |
| C | another seed | easy | **favours easy tours** (section 3); the rate would have to be given twice |
| D | not measured | nothing to do | against P-239 |

**Sentence to be fixed with A:** "If a plan touches or comes nearer than 5 mm, the cause is looked for. If it is an error of the compiler, the compiler is repaired and all 30 plans are compiled again for the same cubes. A seed is never replaced for this reason."

Two things for G4's texts at the freeze: `PREREG_REV3_CANDIDATE.md` line 457 must say "clearances as the compiler measures them", with the real values beside them; and G4's plans need a list of their SHA-256 made when they are compiled (`sha256sum`), because G4's compiler writes none.

## 5. Proof on round 3's plans

| Plan | Result | Least real gap, mm | Where | Below a limit with the other grip only |
|---|---|---|---|---|
| 528163 | `BELOW` | 10.3 | operation 26, transit, left_finger/mesh - world/table | - |
| 528164 | `OK` | 11.6 | operation 8, B's line to its grasp, B_left_finger/B_left_fingertip_c1 - cube_full/cube_full | - |
| 528165 | `OK` | 11.6 | operation 0, B's line to its grasp, B_left_finger/B_left_fingertip_c1 - cube_full/cube_full | - |
| 528166 | `OK` | 10.9 | operation 4, transit, link2/mesh - link5/mesh | operation 19 |
| 528167 | `BELOW` | 10.3 | operation 15, transit, left_finger/mesh - world/table | - |
| 528168 | `OK` | 11.6 | operation 1, B's line to its grasp, B_left_finger/B_left_fingertip_c1 - cube_full/cube_full | operation 20, operation 27 |
| 528169 | `OK` | 11.6 | operation 0, B's line to its grasp, B_left_finger/B_left_fingertip_c1 - cube_full/cube_full | - |
| 528170 | `OK` | 10.9 | operation 5, transit, link2/mesh - link5/mesh | - |
| 528171 | `OK` | 10.9 | operation 9, transit, link2/mesh - link5/mesh | - |
| 528172 | `OK` | 11.6 | operation 1, B's line to its grasp, B_left_finger/B_left_fingertip_c1 - cube_full/cube_full | - |

`FACT`: all 10 plans of round 3, 26 s each, 610 MB at most. Every value below a limit, at both grips, and the whole check of the check are the same as in `228aa114`; the compiler's own values come out again to 0.0005 mm. Stored: `results/gap_check_pr3_2026-12-24.json`.

## 6. Row for the log (G6 only; words left open)

`| P-NNN | **G6: real gaps of all plans are measured with `gap_check.py`, reported and never used to choose.** No cube, solution or plan is replaced because of a gap; a plan below the planner's limits is flown as it is. A plan that touches or comes nearer than 5 mm stops the preparation, and the registration of a list with compiled plans, until the cause is found; then the compiler is repaired for all plans and the cubes stay. Such lists are registered only when every plan has been measured; with cameras the stored plans are measured before the verdict is opened. Texts: `GAP_RULE_PROPOSAL_2026-12-24.md`. G4's own rule comes with its freeze | <status> |`
