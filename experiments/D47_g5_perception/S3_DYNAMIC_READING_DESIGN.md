# S3 dynamic reading: when to observe in a tour, how many checks, false-alarm compounding, link to G6 (D47; DRAFT PROPOSAL)

**Status: DRAFT PROPOSAL — NOT APPROVED, NOT IN FORCE, UNSCORED.** Written 2026-12-19 on branch
`g5-perception-kickoff`. Nothing here changes a locked decision, the master spec, the decision log, a frozen path, the
G4 executor or any G6 file. It refines `G5_FEASIBILITY_DESIGN.md` §3 (observation schedule) and §8 stage S3 using the
G4 executor's actual phase names. No tour was re-simulated and no tour state was rendered for this note.

Labels: `FACT` (code or committed record, with its location), `INFERENCE` (this note's reading), `ASSUMPTION`,
`PROPOSAL` (for the user to decide), `DEV` (unscored D47 development measurement).

Sources read (read-only): `experiments/D28_g4_planner/seq_tour.py` at `002e3a9` (this branch; phase names and settle
times); `src/rubiknetic/g6/cube.py` and `experiments/PHASE_6_G6_PLAN_DRAFT.md` in the worktree
`Rubiknetic_wt_g6_offline_tools` at `434428a` (another worker's branch; not edited).

---

## 1. Phases of a G4 tour and where the cube is still (`FACT` from `seq_tour.py` unless marked)

Every phase is a `run_phase(name, fn)` call; names carry the handoff index `k` or the turn tag. Cube situation is
`INFERENCE` from what each phase commands.

| Operation | Phases in order (`FACT`) | Ends with a settle (`FACT`) | Cube situation at the phase end (`INFERENCE`) |
|---|---|---|---|
| start | `H0` | 0.5 s step + F/T tare | A holds after the t0 grasp; static |
| B receives (A→B), `b_receive` | `P1_k` (B to its pre-grasp), `H1_k` (B approach, 1 s), `H2_k` (B closes), `H3_k` (B re-zero), `H4_k` (A releases, A7d armed), `H5_k` (A retreats), `H6_k`; on a failed A2/I1 or A7d: `BACK_k` | `H6_k`: 1.0 s hold; `H4_k`, `H5_k`: 0.3 s | after `H6_k`: B holds alone at +x, A retreated, static |
| A receives (B→A), `a_receive` | `T1_k` (A transit), `R1_k` (A approach, closed loop), `R2_k` (A closes), `R3_k` (0.5 s, both hold), `R4_k` (B releases), `R5_k` (B backs off along +x), `R6_k` | `R6_k`: 1.0 s hold; `R3_k`: 0.5 s | after `R6_k`: A holds alone, B at its +x pre-grasp, static |
| holder re-centre | `Z_k` | closed-loop steps | holder alone, static after the loop |
| turn (B turns, A holds), `turn` / `turn_y` | `TP_tag` (B to the path start / pre-grasp), `TA_tag` (B in to the grasp, open), `TURN_tag` (G2 move: close, roll, open, roll back), `TR_tag` (B back out) | `TP`: 0.3 s; `TA`: 1.0 s; `TR`: 0.3 s | after `TP`: A holds, B at pre-grasp; after `TA`: B open around the layer (layer covered); after `TR`: A holds, B at pre-grasp |
| carry / reorient, `carry` | `C1_park` (B up 100 mm), `C2_carry` (A carries along its path), `C3_unpark` (B down, only if the next op is not a B receive) | `C1`: 0.3 s; `C2`: 1.0 s (if the carry rule stayed silent); `C3`: 0.3 s | after `C2`: A holds at the new pose, B parked 100 mm up (least occlusion of the +x face) |
| end | `HOLD_end` (`HO.HOLD_S`), or `SAFE_STOP` (1.0 s) | hold | static |

`INFERENCE`: the cube is in contact motion during `H2-H4`, `R2-R4`, `TURN` and `C2`; images there would need motion
blur and contact-state modelling the renderer does not provide. Observation points are therefore placed only at phase
ends that follow a commanded hold (≥ 0.3 s; preferably the 1.0 s holds), where no robot command is changing.

## 2. Observation points (`PROPOSAL`; replaces the generic O0-O5 of design §3 with phase names)

| Point | Taken at the end of | Holder / other arm | What is read | Decision | Gating? |
|---|---|---|---|---|---|
| O0 | `H0` | A / B at its start pose | full state (t0 acquisition, all four cameras) | belief B0 KNOWN or UNKNOWN; planner start | yes: no first turn without a KNOWN B0 (tier 1) |
| O1 | `TP_tag` | A / B at pre-grasp | pose check + facelets of the layer to turn | GO, or defer | **no** (evidence only; see §4) |
| O2 | `TR_tag` | A / B at pre-grasp | post-turn hypothesis test (`hypothesis.post_turn_test`) + layer-alignment checks (`layer_alignment`, `layer_offsets`) | ACCEPT → continue; FAULT_DETECTED / MISALIGNED / POSE_MISMATCH → SAFE_STOP; UNDECIDED → defer | yes on a confident fault; an abstention defers |
| O3 | `H6_k`, `R6_k` | receiver alone / giver retreated | state-unchanged test (hypothesis test with commanded move "none") + newly exposed facelets | fuse if "none" accepted; slip / drop flag | yes on a confident change; abstention defers |
| O4 | `C2_carry` | A alone at the new pose / B parked up | as O3 | as O3 | as O3 |
| O5 | `HOLD_end` or `SAFE_STOP` | static | full reading | final camera label | reported, not gating |

- `PROPOSAL` (defer rule): an UNKNOWN / UNDECIDED result never stops the tour by itself. It is carried to the next
  O-point, where the robot (and so the occlusion pattern) has changed. The tour stops (SAFE_STOP, state UNKNOWN) only
  if the belief cannot be confirmed KNOWN by the O1 of the next turn (the belief a turn is planned from must be
  KNOWN). This bounds the cost of abstention without a re-render.
- `FACT` (D47 S0): rendering is bit-identical for the same scene and settings, so **re-observing a static scene from
  the same cameras returns the same image and the same decision**. "REOBSERVE" in design §3/§9 must therefore mean
  "defer to the next O-point" (or a deliberate robot motion, which design §3 rules out), not "render again". A
  repeated render cannot lower a per-check false-alarm rate in simulation.
- Occlusion by point (`INFERENCE` from the D47 view table, design §2.2, kinematic states only): the face toward arm B
  (+x) has one fixed reader (rig (240, −60)); with B at its pre-grasp (O1, O2, O3 after `R6_k`) that face is partly
  covered by B's gripper, at O4 (B parked up) it is the most visible. The faces under the holder's pads (±y for A's
  grip) lose their centre column at every O-point. Which O-point exposes which facelets must be measured in S3 on
  re-simulated states; no number here.

## 3. Checks per tour and per solve (`INFERENCE` from G4/G6 records)

`FACT` inputs: six-move G4 tours on the round-2 allowed set: handoffs mean 14.572, reorients mean 5.871 per tour (1,000
draws; G6 plan draft §5.3); G6 target-20 solutions: 20.06 moves, 50.1 handoffs, 20.1 reorients per solve (50
scrambles, same table).

| Point | Per six-move tour | Per 20-move solve |
|---|---|---|
| O0 | 1 | 1 (one t0 acquisition per solve; ~3.3 tours' worth of moves in one episode) |
| O1 (evidence only) | 6 | 20 |
| O2 | 6 | 20 |
| O3 | 14.6 | 50 |
| O4 | 5.9 | 20 |
| O5 | 1 | 1 |
| **all points** | **≈ 35** | **≈ 112** |
| gating points (O0, O2, O3, O4) | ≈ 28 | ≈ 91 |

Render cost at 4 cameras and ≈ 1.2 core-s per image (D47 S0, step 6): ≈ 170 core-s per tour, ≈ 540 core-s per
solve, against a 9-10 h solve (G6 wall model): negligible. Estimation with the step-6/7 estimator: ≈ 15-25 s per
observation with the FK occlusion mask in this numpy prototype (DEV, step 7 run times) → ≈ 30-45 min per solve on
one core. `INFERENCE`: acceptable for offline evaluation, too slow for an online loop at this cadence unless the
occlusion test is vectorised or cached per robot posture; noted as an engineering item, not a blocker.

## 4. False-alarm compounding over a solve (`INFERENCE`; arithmetic)

Let f be the probability that one gating check on a clean operation produces a confident fault decision (a false
alarm → SAFE_STOP, the solve fails), and u the probability that it abstains. With N gating checks per solve and
independent checks, P(no false alarm) = (1 − f)^N.

| f per gating check | N = 28 (one tour) | N = 91 (solve, gating) | N = 112 (solve, every point gating) |
|---|---|---|---|
| 1e-2 | 0.75 | 0.40 | 0.32 |
| 1e-3 | 0.97 | 0.91 | 0.89 |
| 5e-4 | 0.986 | 0.955 | 0.946 |
| 1e-4 | 0.997 | 0.991 | 0.989 |

- For ≤ 5 % solve loss from false alarms the per-check rate must be f ≤ ≈ 5e-4 (N ≈ 91-112). G6's own example
  (f = 0.5 % → ≈ 39 % of solves with at least one false alarm) is the same formula.
- Demonstrating such a rate needs volume: with 0 false alarms in n independent clean checks, the one-sided 95 %
  upper bound is ≈ 3/n, so f ≤ 5e-4 needs n ≈ 6,000 clean checks; checks within a tour share lighting, calibration
  and cube pose, so the effective n is smaller than the count. `PROPOSAL`: S3/S7 report the clean false-alarm count
  per check type with exact (Clopper-Pearson) bounds and the number of distinct tours, and G5 does not claim a rate
  below what the data bound.
- Abstention compounds differently under the defer rule: an abstention costs a SAFE_STOP only if it persists until the
  next turn's O1. If successive O-points abstained independently with probability u, a stop needs the ≈ 4-5 points
  between two turns to all abstain (≈ u^4); they are not independent (same cube state, similar views), so this must be
  measured, not assumed.
- `DEV` evidence so far (step 7, part H; 10 + 10 + 8 kinematic states, option B cameras, labels used only to build
  beliefs): every clean post-turn case (commanded = actual; 18 per state) was ACCEPTED under step 6 on the tuned and
  step-5 sets (180/180 each) and on the step-6 fresh set (144/144); 0 confident-wrong decisions in all
  consistent-belief cases; all wrong-belief cases UNKNOWN. These are 28 correlated states, not thousands of clean
  checks: no false-alarm rate is estimated from them.
- The per-check false-alarm channel that most threatens G6 is not the colour test (whose clean cases all passed) but
  the geometric checks on clean operations after contact: the layer-offset test (`layer_offsets`, threshold 3°)
  fires if the magnets leave a layer ≥ 3° off after a clean turn, which is a *real* misalignment but may be harmless
  if the next turn's grasp re-seats it. Whether clean G2 turns end within 3° is a measurement for S3/S4 (the G4
  records' per-move lattice residuals, audit side, would answer it without rendering).

## 5. How perception connects to G6's recolouring representation (`INFERENCE` unless marked)

`FACT` (G6 `cube.py`, `Recolouring`): the cube is physically assembled at home at t0 and its stickers are painted so
it reads as the logical state X; with P the physical state reached by the executed turns, the logical (colour) state
is X · P (`CubieCube.multiply`: apply X, then P); colour-solved iff P = inverse(X). Paint is built from a
`GeometricCube` realisation of X (and cross-checked through `cube_solve.facelets`).

1. **What the cameras see is the logical state.** The estimator reads sticker colours, so its 54-letter output is the
   facelet string of L = X · P, not of P. Centres are never repainted (a CubieCube has no centre permutation), so the
   centre/pose check (estimator step 5) is unchanged.
2. **Turn predictions are the same in logical space.** A physical turn m maps P → P · m, so L → X · P · m = L · m:
   the post-turn test applies m to the current colour belief exactly as it does now (`predict_after` on the colour
   string). No change to `hypothesis.py` is needed.
3. **Interface.** Perception's KNOWN state → `facelets.validate` → `CubieCube` (via `cube_logic.geometric_to_cubie`)
   = L. The verdict side (audit only) compares it with `Recolouring.logical_state(P_audit)`, P_audit from the oracle
   reading, through a separately written converter (design §4.2: D27's `legality.py` or G6's `cube_solve.facelets`
   path). The physical P is never a perception input.
4. **t0 acquisition replaces the declared X.** In a camera-gated G6 run, O0 estimates X from images (L at t0 = X,
   since P = identity); the solver plans from that estimate. The recolour map stays harness-hidden (design §5, "the
   harness's hidden scramble / recolour map" may not be read at runtime). Until G5 passes, G6 runs use the declared X
   and are labelled G6 preparation (G6 plan draft, G5 paragraph).
5. **Rendering.** Painted colours are applied as sticker `rgba` at setup (visual only; D27 method; no physics change).
   The estimator's colour priors are the six design colours, which the paint reuses. A paint whose rendered colours
   differ from the design (e.g. a printed-sticker colour model) would need the colour priors updated, not the logic.
6. **Belief propagation for G6.** The supervisor's belief is a colour state; after each accepted turn it becomes
   L · m; after a confirmed handoff or carry it is unchanged (whole-cube rotations are robot kinematics and change
   only the assumed pose). Evidence fusion (design §3) therefore runs in colour space and never needs P.
7. **Failure semantics.** A G6 solve stopped by a G5 check is a G6 failure with reason "perception SAFE_STOP (type)",
   counted per check type (G6 plan draft, G5 paragraph, asks for exactly this attribution).

## 6. What S3 should measure (`PROPOSAL`)

1. Deterministic re-simulation of committed dev tours with a state-dump hook at the O-point phase ends (P-186 (6)),
   proven non-intrusive by identical `d.ctrl` hashes; render the four fixed cameras at each dump (≈ 140 renders per
   six-move tour).
2. Per O-point type: facelet coverage, identifiability at the instant, and after fusion; abstention by reason.
3. Clean false-alarm counts per check type (O2, O3, O4, layer offsets), with exact bounds and tour counts (§4).
4. The end-of-turn lattice residual distribution of clean G2 turns (audit side, existing records), to decide whether
   the 3° layer-offset threshold is compatible with clean turns before it is made gating.
5. Estimator run time per observation with the occlusion mask, and whether caching per robot posture is needed.

## 7. Decisions for the user (`PROPOSAL`)

| # | Decision | Recommendation |
|---|---|---|
| S3-a | O-point placement | phase ends `H0`, `TP`, `TR`, `H6_k`, `R6_k`, `C2_carry`, `HOLD_end` / `SAFE_STOP` (§2); none during contact phases |
| S3-b | Gating policy | stop only on confident faults; abstentions defer to the next O-point; SAFE_STOP if no KNOWN belief by the next turn's O1 |
| S3-c | Meaning of REOBSERVE | defer (no re-render: identical images in simulation) |
| S3-d | False-alarm target | f ≤ 5e-4 per gating check claimed only with ≥ ≈ 6,000 clean checks; otherwise report the bound achieved |
| S3-e | Layer-offset test gating | evidence only until S3/S4 show clean turns end < 3° (or the threshold is raised). *(2026-12-19, step 8: recorded clean turns bound the statistic at ≤ 0.83° right after a turn (419 turns, G2 + D10; `results_layer_offset.json`): gating candidate at the post-turn point; other phase ends stay evidence-only)* |
| S3-f | G6 interface | perception outputs the colour (logical) state; verdict compares with `Recolouring.logical_state` through a separate converter |
