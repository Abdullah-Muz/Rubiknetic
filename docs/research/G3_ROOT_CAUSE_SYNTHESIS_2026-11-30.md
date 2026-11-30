# G3 after pilot 2: root cause and options (2026-11-30)

Synthesis of five reports written after pilot 2 (UNSCORED; P-155 verdict Stop: final model 22/33 vs B0 24/33 on the
paired pilot seeds, 0 B0 failures fixed, 2 broken; records `experiments/G3_env/train/pilot2/`). Labels `FACT`,
`INFERENCE`, `PROPOSAL`. Nothing here is decided.

- [S1] `docs/research/G3_PLATEAU_FAILURE_FOCUSED_RESEARCH_2026-11-30.md`: residual plateaus, failure-focused training, industry practice
- [S2] `docs/research/G3_CORE_ROTATION_PREVENTION_RESEARCH_2026-11-30.md`: preventing unwanted rotation, cube robots
- [S3] `docs/research/G3_REACHABILITY_AND_OPTIMISATION_RESEARCH_2026-11-30.md`: oracle/reachability tests, BO/CMA-ES
- [R1] `experiments/G3_env/diagnostics/rca_core_rotation/RCA_RECORDS_REPORT.md`: root cause from existing records
- [R2] `experiments/G3_env/diagnostics/rca_core_physics/RCA_PHYSICS_REPORT.md`: instrumented B0 runs and counterfactuals

## 1. Root cause (`INFERENCE`, strong; two independent analyses agree)

1. **What fails is not the core turning inside the cube.** The core and all 17 D/E cubies rotate together, as one
   block, relative to arm A's gripper [R1, R2]. G2's `core_rot` is measured relative to arm A's base and stores only
   the magnitude, so a tilt of the whole held block in arm A's grip counts. The rotation is a tilt about the two axes
   perpendicular to U; about U itself it is <= 0.15 deg per move [R2].
2. **When:** almost entirely during the roll (P5), rate following layer speed (r 0.76-0.84); holds, closing, opening
   and roll-back add <= 0.33 deg; no growth during holds, so not creep [R1, R2].
3. **Why:** at t0 the cube sits in arm A's grip with its U axis tilted by delta0 (0.03-3.34 deg), from rocking while it
   settles on the stand (r 0.89). On failing starts arm A grips diagonally: one pad carries about 18-20 N on the E row
   and the other about 18-20 N on the D row, the opposite pad rows near 0 N; passing starts share about 10/10 N
   (`rca_core_physics/t0_axis_vs_b0_summary.txt`). Arm B then rolls about the nominal axis, so the held block must
   rotate by about 2 sin(theta/2) delta0; arm A's grip is what gives.
4. **Fit on all 33 scored pilot seeds:** move-1 core rotation = 0.67 x 2 sin(theta/2) delta0 (r 0.97, R2 0.94);
   delta0 > 1.5 deg flags all 9 B0 failures with 2 false alarms [R2]. Independently, `res_t0_mean` (already in the
   records) separates failures with AUC 0.98 [R1]. Both predictors were found after looking at the data; they need
   confirmation on fresh seeds.
5. **Why G2 passed 128/128:** its +-1 deg start draw never produced such starts (`res_t0_mean` <= 0.305 deg); move count
   is not the cause [R1].
6. **Ruled out** (single runs, seed 50033 move 1): drag about U, magnet torque (<= 8 mN m vs 150-260 mN m bending),
   soft-contact creep in arm A's pads (5x stiffer pads: 2.83 vs 2.80 deg) [R2].

## 2. Why the residual could not fix it (`INFERENCE`)

- delta0 exists before the residual acts and is not in the actor observation.
- The tilt setpoint moved arm B's actual axis by only about 15-20 % of the command, so +-2 deg gives about 0.3-0.4 deg
  against delta0 up to 3.3 deg [R2].
- Privileged oracles failed too: nulling arm B's bending moment (3.02 deg vs 2.80 baseline), one-shot axis alignment
  (2.93), closed-loop alignment at 15 deg bound (3.25: roll-phase rotation halved but closing pushed the cube 2.0 deg)
  [R2]. Arm B tilt stiffness 50 -> 5: 2.65. Arm A pad friction 0.8 -> 2.0: 2.01 (the largest single effect).
- Pilot 2's learned residual was a smooth, nearly seed-independent bias (about 1 mm, 0.5 deg), not zero, not
  saturated; on both-fail seeds it shifted moves by up to +-1.4 deg without fixing any [R1].
- Literature: a residual is a local correction that saturates when the base trajectory cannot be fixed locally [S1];
  failure-focused training only helps when a fix is reachable [S1, S3].

## 3. What practice does (`FACT` from sources, `INFERENCE` for transfer) [S2]

Cube robots never hold by light friction alone (motorised centres, corner-shaped jaws); they square/align faces
before turning (OpenAI: all faces within 0.1 rad before a turn); for two arms on one object, one arm is compliant
(floating holders, RCC devices). OpenAI's real robot reported the same failure ("the cube slips, resulting in a
rotation of the entire cube").

## 4. Options (`PROPOSAL`; effort S = hours, M = about a day, L = several days)

| # | Option | Targets | Evidence | Effort | Touches |
|---|---|---|---|---|---|
| A | **Squaring diagnostic first**: on the 9 failing + ~6 passing pilot seeds, test 2-3 ways to remove delta0 before arm B acts (arm A open-and-re-grip after settle; a short squaring press; stand/seat change in a model copy), measuring delta0, pad load split and move-1 core rotation | the cause directly | strong mechanism, untested fixes | S-M | nothing until adopted |
| B | **New controller variant B1** with the winning squaring step, then G2-style re-validation and a fresh B0-vs-B1 comparison on new seeds; RL only on top of B1 if failures remain | the cause | strong practice precedent | M-L | frozen G2 controller (new variant, not an edit), P-97 / start sequence |
| C | Arm-B compliance (follow the cube axis) or higher arm-A friction/grip | partial (2.65 / 2.01 deg, single runs) | weak-medium | S-M | P-115, P-97 |
| D | Accept B0; report G3 RL as a negative result with this root cause (residual cannot reach a pre-existing grasp error) | write-up | — | S | G3 plan |
| E | CMA-ES reachability oracle within D2 bounds [S3] | confirms D2 limit | now low value: oracles in R2 already failed | M (about 9 h) | none |
| F | Failure-focused / constrained RL, BO of residual [S1] | learning | weak here: cause not reachable by this action | M-L | P-146 D2 |
| G | Narrow the start distribution or screen starts on delta0 | test design | — | S | P-148; changes the test to fit the controller, so only with a stated rationale |

Recommended sequence: A, then B if A finds a squaring step that removes the failures without new ones; D is the
fallback if A finds none. Also record the core-rotation axis and sign in future evaluation records, and state in the
write-up that G2's `core_rot` check measures slip of the held block in arm A's grip.
