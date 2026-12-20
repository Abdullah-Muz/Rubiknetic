# c1-only planning study: what G6 would need under G4 scope option B (2026-12-20; UNSCORED; offline planner only)

**Status.** Analysis for the user, written for G4 scope option B ("narrow G4 to one-layer c1 grips",
`docs/G4_SCOPE_DECISION_BRIEF_FILLED.md`, branch `g4-pr2-rca`). It is not a decision and not a recommendation for or
against B. **No MuJoCo simulation, compile or rendering was run.** Only the D28 planner was run, on D49 symbolic
development draws (registry row 880000-880999; the draws used are 880100-880419). Script: `c1_only_planning.py`.
Output: `results/c1_only_planning_2026-12-20.json`. Tests: `test_d49_c1_only_planning.py`.

**Labels.** `FACT` = code read, a test result or the committed results file. `INFERENCE` = reasoning or arithmetic
done here. `ASSUMPTION` = taken as true, not checked. `PROPOSAL` = a change for the user to decide.

## 0. Answer

- **Every face turn can be planned with c1 holds only** (`FACT`). The D28 planner has no hold dimension: the hold
  never enters its state, its edges or its allowed set. Restricting the planner to "c1-hold edges" removes 0 of the
  17 allowed edges, so the c1-only planner is the current planner.
- **Plannable fraction:** 110/110 scrambles plannable with c1 holds only, for both the first and the cost-chosen
  solution, and 2,933/2,933 candidate solutions of the cost-aware pools (`FACT`).
- **Ops and handoffs per solve are unchanged** (`FACT`): every one of the 220 c1-only plans is step for step the same
  plan as the current one, and every op count equals the count recorded by the cost-aware study.
- **What B changes for G6 is the hold rule, not planning:** about 14 (L_s = 10) to 26 (uniform, cost-chosen) A→B
  receives per solve would all be made at the c1 depth (14 mm), where now half of the solves (odd seeds) make them
  at the straddle depth (25 mm) (`INFERENCE`).

## 1. Where the hold enters (`FACT`, code read)

| Place | What it says |
|---|---|
| D26 `handoff.py` `HOLDS` | `{"c1": 0.014, "straddle": 0.025}`: B's insertion depth in metres when B receives the cube (one layer vs two layers); same values as `transit.py` `DEPTHS` |
| D28 `seq_tour.py` `turn()` | the turn grasp uses the one-layer (C1) depth "whatever the handoff hold: a straddle-depth grip spans two layers and cannot turn one". The hold is a run parameter (`run(seed, hold, plan_path)`) and is not in the plan |
| D22 `graph.py` `build` | in the FIXED scenario only arm A holds during turns (turns with holder B are skipped); arm tips A = `p97`, B = `c1` |
| D28 `planner.py` | state = (holding arm, grasp in the cube frame, cube orientation); edges keyed by world grasps; `plan()` has no hold parameter |
| D28 `compile.py` | collision checks for A's transits and B's receive line run for **both** hold depths (`TT.DEPTHS`, 10 uses; header: "both B hold depths"). A compiled plan is valid for either hold |
| G6 `g6_runner.HOLD_BY_SEED_PARITY`, `g6_integrity.HOLD_BY_SEED_PARITY`, draft v1 §3.2 | `("c1", "straddle")`: even seed c1, odd seed straddle, checked as a scored-mode integrity cause (review R7) |

Two different "c1"s (`FACT`): the **c1 hold** is B's 14 mm insertion depth. The grasp ids `COAX-c1:…` name B's C1
**pad family** (tooling), which B uses under either hold. The audit counts only the first as hold-dependent.

So the hold matters only while B holds the cube, from an A→B handoff to the next B→A handoff. During turns A holds
(P-97 pads) and B turns at the one-layer depth under either hold. In every planned solve, all turns were held by A and
no reorient was made by B (results file).

## 2. Planner-level restriction (`FACT`; the method is a `PROPOSAL` for how it would be done)

`c1_only_allowed` removes from the allowed set every edge whose key names the straddle hold or a depth, or carries a
depth value (`COAX-c1` pad names do not count). `C1Planner` is `g6_pipeline.Planner` with that set (tag
`k8-x568-sg10-c1only`).

- Current allowed set (G4 round 2, `k8-x568-sg10`): 17 edges (6 handoffs, 3 reorients, 8 turns); element types `str`
  and `int` only.
- Hold-dependent edges: none. The c1-only set equals the current set.
- The exclusions already in the set are not hold-specific (`FACT`, decision log on this branch): edge 5 is a turn
  (core rotation, P-183 D1; turns use the one-layer depth under either hold); carry edge 6 touched the stand "on both
  holds" (P-184); the rank-8 carry is excluded by a stand-clearance gate (P-188 G-1 c).

## 3. Replanning on the D49 development draws (`FACT`, results file)

Draws: the 110 scrambles of the cost-aware study (`results/cost_aware_solve_study_2026-12-20.json`): L_s = 8
880100-880129, L_s = 10 880200-880229, L_s = 12 880300-880329, uniform 880400-880419. The script refuses any draw
outside 880000-880999. One WSL process, 632 s, 57 MB peak RSS.

| Stage | Solution | Plannable, current | Plannable, c1 only | Mean ops (incl. t0) | Handoffs | A→B (B receives at the hold depth) | Reorients |
|---|---|---|---|---|---|---|---|
| L_s = 8 | first | 30/30 | 30/30 | 39.03 | 22.80 | 11.40 | 7.23 |
| | cost-chosen | 30/30 | 30/30 | 37.27 | 21.60 | 10.80 | 6.67 |
| L_s = 10 | first | 30/30 | 30/30 | 50.43 | 30.13 | 15.07 | 9.30 |
| | cost-chosen | 30/30 | 30/30 | 48.53 | 28.53 | 14.27 | 8.97 |
| L_s = 12 | first | 30/30 | 30/30 | 59.00 | 35.20 | 17.60 | 10.77 |
| | cost-chosen | 30/30 | 30/30 | 56.03 | 33.13 | 16.57 | 9.83 |
| uniform | first | 20/20 | 20/20 | 99.35 | 59.50 | 29.75 | 18.75 |
| | cost-chosen | 20/20 | 20/20 | 89.65 | 52.00 | 26.00 | 15.85 |

- The ops, handoffs and reorients columns are the same for both planners; every c1-only plan has the same steps as
  the current plan (`same_plan` true for all 220).
- All candidate pools replanned with the current planner: L_s = 8 179/179, L_s = 10 193/193, L_s = 12 377/377, uniform
  2184/2184 plannable, and every op count equals the study's record.
- A→B and B→A are equal in every plan (each regrasp is a round trip).

## 4. What G6 would need under option B (`INFERENCE`; the changes are `PROPOSAL`s for the user, none applied)

1. **Hold rule.** Replace seed parity by "c1 for every solve" in `g6_runner.HOLD_BY_SEED_PARITY`,
   `g6_integrity.HOLD_BY_SEED_PARITY` and draft v1 §3.2 (review R7). Trial lists and the dry-run check follow. No
   planner, solver, cost-choice or plan-spec change is needed: plan specs carry no hold.
2. **Compile.** No change is needed. Plans compiled under the current rule were checked at both depths, so they hold
   for c1. Dropping the straddle check could only admit more transits; no draw needs that (every draw is plannable
   with the current set, and the 12 PR2 plans compiled under both depths), and the compiler is G4-frozen. Not proposed.
3. **Reliability basis.** Under B the relevant estimate is c1's 0/141, an upper bound of 2.10 % (one-sided 95 %).
   That is post hoc, from 5 tours, and does not support a projection (`RELIABILITY_UPDATE_PR2_FINAL.md` §2.3, §4.2,
   §5). The RCA's causes 1 and 5 (core rotation from inherited tilt and turn type) are not known to be hold-specific
   (brief §2).
4. **Per-hold estimate.** The interim note's concern that G6 needs a per-hold rate because half of its solves would
   use each hold (interim §2.3) goes away under B: all solves use one hold.
5. **Exposure.** Per solve, about 14 (L_s = 10) to 26 (uniform, cost-chosen) A→B receives would be made at the c1
   depth instead of half of the solves making them at 25 mm. The width band that stopped s28153 was calibrated on
   one-layer grips (brief §1, cause 3), so B would stay inside the condition it was calibrated for (`INFERENCE`).

## 5. Limits

- Planner-only, static kinematics. Whether every c1-only plan compiles is not re-checked here. The compiler checks
  both depths, so compiled G4 plans are not affected (`INFERENCE` from code read).
- Only the 110 study scrambles (and their 2,933 pool candidates) were planned. The hold-independence of the planner
  is a property of the code and does not depend on the draws.
- Option B's effect on per-op reliability is an execution question that no planner study can answer.

## 6. Reproduction

```
# WSL, worktree root (one process, about 10.5 min, about 57 MB peak RSS; --no-pool: about 1 min)
PYTHONPATH=src OMP_NUM_THREADS=1 /home/fwdev/.venvs/rubiknetic/bin/python -B experiments/D49_g6_offline/c1_only_planning.py
```
