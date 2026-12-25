# Gaps of compiled plans: the check, and what its result may mean

2026-12-24. `PROPOSAL`; UNSCORED; NOT IN FORCE. Written before any scored plan of G4 and any plan of G6 exists. **G4's rule is decided with G4's freeze, not here.** Reason: P-239: the compiler reads near misses wrongly (a real 10.3 mm as 16.3 mm); collisions it finds.

## 1. The check

`python -B experiments/D49_g6_offline/gap_check.py --code CHECKOUT --out NEW.json PLAN.json ...`

- It measures nothing in its own way. The measuring program is D62's `clearance_remeasure.py`, the limits are those of its report; both are byte for byte those of `228aa114` and are compared with their SHA-256 before use. D62's check of the check runs first, every time.
- Every plan gets one word: `OK`, `BELOW` (15 mm transits, 10 mm of an arm to itself, 10 mm carries with the stand), `TOUCHES`, `NOT_MEASURED`. Exit code 0, 1, 2, 3; the worst plan decides (touches, not measured, below, ok); 4 = refused.
- **`NOT_MEASURED` is never "ok".** It covers: an unreadable or unfinished plan, an operation or path that is missing, no joints found, a failed check of the check, and a plan whose stored values do not come out again (it was compiled with another model).
- Judged is the grip that is flown (one layer). What lies below a limit only with the two-layer grip is listed.
- About 26 seconds and 0.6 GB for a six-turn plan (`FACT`, table below); about 1.5 minutes for a long one (`INFERENCE`).
- *Not looked at:* the arms' real motion (1 to 2 mm of tracking error and more), and the stand during arm A's moves without the cube (12.1 mm there, D35).

**Proof on stored plans:** section 5.

## 2. The rule for G6 (`PROPOSAL`)

**Every plan is measured, every result is reported, and no result changes which cubes are solved or whether a plan is flown.**

| Result | Preparation (S1, practice) | Counted solves |
|---|---|---|
| `BELOW` | go on; list the places | **flown as it is,** listed with the solve |
| `TOUCHES` | **stop:** the compiler has missed a collision. Find the cause before anything is counted | flown as it is; the simulation logs contacts and decides. Named at the top of the report |
| `NOT_MEASURED` | find the cause, measure again | lists with compiled plans: not registered before every plan is measured. Camera route: measured again after the run; if it stays so, the report says it |

- **When:** plans compiled beforehand before the list is registered. With cameras a plan exists only in the middle of its solve: it is measured after the run from the stored `plan.json`, and before the verdict is opened. Nothing in the solve waits for it, because nothing depends on it.
- **Why "flown" and not "made again":** 15 and 10 mm are search limits of the planner, not limits of a verdict. Whether an arm touches something is judged in the simulation, in every tour.

## 3. Why a plan is never replaced because of its gap

- `FACT` (`CLEARANCE_REMEASURE.md`): with the one-layer grip 3 of 221 transits lie below 15 mm. `INFERENCE`: a plan has such a place the more often, the longer it is: about 18 % of short solves (15 transits) and 31 % of long ones (27 transits).
- **So a new seed for every plan below the limit would remove long and awkward tours more often than easy ones.** The success rate would then be that of a friendlier set of cubes, and nobody would see it in the number.
- Safeguards: (1) this rule stands in the log before the first plan is made; (2) all plans are measured, also those of failed and never flown solves; (3) the check gets plans, no results; (4) no draw, solution or plan is chosen by its gap, and choice O (first or cheapest solution) must not use gaps either.
- **In every report:** how many plans got which word; the smallest real gap; k of N for plans `BELOW` and for the others side by side, without a conclusion from so few; the number of operations of both groups. Never the sentence "all plans keep 15 mm".

## 4. For G4's scored plans: the choices (decided with the freeze)

| | What happens to a plan below a limit | Danger |
|---|---|---|
| **a (my recommendation)** | reported and flown, as in section 2; `TOUCHES` before the freeze stops the freeze until the cause is found | a tour with 10 mm to the table may fail by a contact. That would be a true result |
| b | the same cube and the same turns, another way for the arms, found by a fixed rule for all plans | no selection of cubes, but it needs a change of the frozen compiler, and four plans of round 3 would change too |
| c | another seed | **favours easy tours** (section 3) |

If c is wanted all the same, only with all of this: fixed beforehand; at most a stated number; every replaced draw stays in the list with its gap; the report gives the rate twice, once with every replaced draw counted as failed.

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

`| P-NNN | **G6: real gaps of all plans are measured with `gap_check.py`, reported and never used to choose.** No cube, solution or plan is replaced because of a gap; a plan below the planner's limits is flown as it is. In preparation a plan that touches stops the work until the cause is found. Lists with compiled plans are registered only when every plan has been measured; with cameras the stored plans are measured before the verdict is opened. Texts: `GAP_RULE_PROPOSAL_2026-12-24.md`. G4's own rule comes with its freeze | <status> |`
