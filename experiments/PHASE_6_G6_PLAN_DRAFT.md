# Phase 6 (G6) Plan DRAFT: integrated full-cube solves

> **Overtaken (2026-12-31).** The numbers below come from the robot of round D10, which no longer exists: since then one-layer grips only, arm A aims, and the drop check is more patient. For today's estimates see `experiments/D69_g6_after_round4/G6_AFTER_ROUND4.md`, section 3. The text below is kept as it was.

> **Status note (2026-12-22, docs-status-sync):** decisions for the G6 pre-registration draft (v2.1, branch `g6-offline-tools`, not in force) were adopted in P-205 and P-215, including G6 seed block 52000-52999 with offset 700000 (G-7), c1 holds for every solve (U-2) and L_s = 10 (S1-1). Open questions in §11 that those rows answer are settled there. Kept as written.

**Status: DRAFT PROPOSAL — NOT APPROVED, NOT IN FORCE.** Nothing in this file is decided, scored, frozen or validated.
- Written 2026-12-10 against `main` at `02d101b` (working tree; the G4 pre-registration is draft revision 2, not in
  force). Gate: `docs/VALIDATION_PLAN.md` §G6 (lines 94-102); phase plan `phases/PHASE_6_FULL_CUBE_SOLVING.md`
  (status NOT STARTED; prerequisites G1-G5). DECISION_LOG gate table: **G6 NOT STARTED**, **G5 NOT STARTED**, **G4
  AUTHORISED for design and unscored pilots (P-168), no scored run**.
- What was done for this draft (all offline, single process, WSL `~/.venvs/rubiknetic`, `OMP_NUM_THREADS=1`; no MuJoCo
  simulation, no compile, no package installed, no existing file modified):
  1. a bounded two-phase solver, `src/rubiknetic/cube_solve/solver.py`, and its tests,
     `tests/test_cube_logic_solver.py` (§5);
  2. solver measurements on 100 offline scramble draws (§5.3);
  3. D28 `planner.py` (static kinematics only) run **planner-only** on 50 full solutions per solver setting, with the
     G4 allowed edge set (§6).
- **Labels:** `FACT` (a measurement made for this draft, or a record/decision with its source), `INFERENCE` (this
  draft's reading), `ASSUMPTION` (taken as true for planning, to be checked), `PROPOSAL` (a suggestion needing the
  user's decision). No number below is a validated G6 result; no physical solve has been attempted.
- **Not decided here:** the G6 solver choice is an open item of P-148 ("(b) G6 solver choice (own two-phase +
  post-processing vs a robot-cost-aware search that prices handoffs), to be decided at G6 design start, with handoff
  costs from the G4 pilots"). The solver in §5 is a **candidate and a measuring instrument**, not that decision.

---

## 1. Question and scope (`PROPOSAL`)

**Question:** can the frozen G4 executor (classical controllers, D28 planner and compiler, `seq_tour.py`), fed with
the state estimate that G5 will provide and a symbolic solver, take a cube from a legal unseen scramble to an
independently verified solved state through robot contacts only, without any hidden reset — once (first
demonstration), and then on a pre-registered distribution of scrambles with a declared denominator?

**G6 would not claim:** sim-to-real transfer; optimal (God's-number) solutions; a turner/stabiliser role swap beyond
what G4 shows (G4 D-6, P-168); RL improvement unless the separate RL comparison (P-148 pending (a), P-168 R-3) is run
and passes; robustness outside the scramble, camera and pose distribution actually tested.

## 2. Starting point (`FACT` unless marked)

| Source | Content relevant to G6 |
|---|---|
| `RUBIKNETIC_MASTER_SPEC.md` §9.1 | "Choose a vetted 3×3 cube solver (e.g., two-phase Kociemba). Verify cube-state encoding and solutions independently." Manipulation-aware cost (move, regrasp, handoff count, duration, …) is "a stated investigation … Do not assert improvement without baseline." |
| MS §11 line 142 | Physical solve = unbroken episode from a reachable scramble, robot-actuated legal layer turns, independently verified solved state, no prohibited kinematic edits, no unreported resets. |
| DECISION_LOG P-148 | Pending (a): G6 order — classical full solves first as the baseline, then the RL-assisted variant on the same scrambles. Pending (b): solver choice (above). |
| P-183 / P-184 | G4 allowed edge set = 12 run edges + greedy ranks 1-4, 7, 8 of `D28_g4_planner/results/coverage_coax_L6.json` (edges 5 and 6 excluded). G4 scored tours run one at a time (D11). |
| D28 README | Only arm A holds for a turn and only arm B turns; presenting another face needs A → B → A, so about 2 handoffs per move (unrestricted graph). Wall model 375 s per handoff or reorient, 470 s per turn (`INFERENCE` there). Measured six-move tours (3c): 134-135 min wall, two in parallel. |
| G4 draft §3.3, §6 | Compile: median 799 s per six-move plan on 11 workers. Allowed-set wall model about 175 min per six-move tour. |
| `seq_tour.py:88` | `RETRY_MAX_TOUR = 3` (A2/I1 retries per tour; 1 per handoff). |
| G5 draft (`experiments/PHASE_5_G5_PLAN_DRAFT.md`) | Not approved. §9.3 recovery tiers (tier 2 = RETRY/REPLAN from a confident camera state needs "a planner that accepts an arbitrary state"); §9.4 Option B (short camera-driven solves, in-house bounded search); §16 what G5 must feed G6. |
| G4 freeze-readiness proposal (`experiments/E9_scored_g4/FREEZE_READINESS_PROPOSAL.md`) | Not approved. No peak RSS yet measured for any G4 executor; D10 pilot (6 tours, 28145-28150) not run; memory events on this shared machine recorded. |
| `src/rubiknetic/cube_logic/` | Two independent cube models (`cubie.py` tables, `geometric.py` exact geometry) cross-checked in `tests/test_cube_logic.py`; `scramble.random_scramble` generates scrambles from legal turns only. |

## 3. VALIDATION_PLAN G6 checklist, item by item

| G6 item (VALIDATION_PLAN lines 96-100) | Present evidence (`FACT`) | Gap | Proposed measurement (`PROPOSAL`; thresholds TBD in a pre-registration) |
|---|---|---|---|
| 1. Legal scrambles generated from independent symbolic oracle | `random_scramble` builds scrambles from legal turns only; both cube models verify reachability invariants | No G6 scramble distribution, length or seed list; how the scramble is put on the *physical* cube is undecided (§8.3) | Scramble = `random_scramble(L_s, draw)` with L_s fixed (e.g. 25-30, `ASSUMPTION` near-uniform; see Q5), draws derived from the trial seed by a registered rule; the scrambled state is recorded by both cube models before t0 |
| 2. System observes, plans and executes through robot contacts only | G4 executes planned six-move sequences through contacts (3c, fault pilot; unscored); G2's no-shortcut audits | No solver in the loop until now (§5); no camera state (G5 not started); planning from an *observed* state does not exist | Solver input = the G5 camera state at t0 (not simulator truth); solution → D28 planner → compiler → `seq_tour.py`; the G4/G5 isolation tests (`indep_check.py`, G5 §8) rerun at G6 scale |
| 3. All face rotations, gripper releases, handoffs and state verifications traced | `seq_tour.py` records turns, handoffs, reorients, oracle audit per turn, A2/I1 checks | Records for ~100-op tours (size, write cadence) untested; camera verifications are G5's | One record per solve with every op traced; trace size and write time measured in the G6 pilot |
| 4. At least one uninterrupted, independently verified full solve on a nontrivial legal scramble | None | Everything | First demonstration (§9 stage S3): one solve, both cube models and the camera reading agree on "solved", no reset, full trace published |
| 5. Evaluation expanded to a pre-registered distribution of randomized unseen scrambles (target 100 if compute allows) | None | Compute (§7): at the modelled rates 100 solves are about 1,000 h (about 6 weeks) of serial wall time | Sample size declared from the compute budget actually available (§7), with the 0-failure / k-failure bounds stated; "100" stays a target, not an implied result |
| Pass: solved states verified independently; transparent denominator and failure taxonomy; no hidden mid-episode reset | Failure taxonomy exists (VALIDATION_PLAN) | G6-specific labels (e.g. retry budget exhausted, replan) | Every started trial counted; each failure labelled with the VALIDATION_PLAN taxonomy plus any G6 additions approved before scored data |

## 4. Dependencies on G4 and G5

**G4 (`INFERENCE` unless marked).**
- G6 inherits every G4 component: allowed edge set, compiler, executor, online rules (A2/I1, A7d, R2, P-184 (a)/(b)),
  the oracle audit and the run-integrity machinery. A G6 tour is a G4 tour about 3.5-4 times longer (§6).
- G4's pass bound does not carry over: 0 failures in 20 six-move tours bounds the per-tour failure rate at 13.9 %
  (G4 draft §6, `FACT`); a G6 solve has about 4-5 times as many operations. If operations failed independently with
  rate p, a solve with n operations succeeds with probability (1 − p)^n (`ASSUMPTION`: independence, which G4 §11
  item 9 warns does not hold). For n = 100 operations (§6: about 90 per solve), 80 % solve success needs p ≲ 0.22 %, 50 % needs p ≲ 0.69 %.
  G4's scored block alone cannot show per-op rates that small; G6 is therefore itself the main reliability test.
- `RETRY_MAX_TOUR = 3` (`FACT`) was sized for ~14-handoff tours; with ~55 handoffs per solve the per-tour budget
  needs a decision (Q8).
- Compile at G6 length is untested. `FACT`: 799 s median per six-move plan on 11 workers. `INFERENCE`: roughly
  proportional to the number of operations, so of the order of 45-60 min on 11 workers per solve plan; compile
  failures (G4 D6: counted, not gate failures) compound with length — a solve whose plan fails to compile needs
  another solution (§8.1), which is only possible with a solver in the loop.
- Edge coverage: the allowed set planned 50/50 full solutions here (§6), so no new edge is needed for coverage
  (`FACT`, static kinematics only).

**G5 (`INFERENCE`).**
- G6 item 2 needs the camera-derived t0 state (G5 §16). Until G5 passes, any G6 run is a *G6 preparation* run with
  simulator-truth input, labelled as such (the same distinction as G5 draft §1).
- Every check G5 adds (pre/post-turn, per handoff, per reorient) runs about 4-5 times as often in a solve; a small
  per-check false-alarm rate compounds (G5 §16 asks G5 to report it per check type). With about 100 checks per solve
  and a false-alarm rate f per check, the chance of at least one false alarm is 1 − (1 − f)^100 (e.g. f = 0.5 %
  → about 39 %). A false alarm that triggers SAFE_STOP fails a solve; one that triggers a re-observation costs time.
- Recovery: G6 phase task 4 ("stop safely or replan from *observed* state") needs G5's tier-2 path (RETRY/REPLAN).
  The solver here accepts an arbitrary legal state, so REPLAN after a confident camera reading of a legal state is a
  solver call (§8.2); G5 draft §9.4's "in-house bounded search" can be this solver if the user agrees (Q3).

## 5. Solver (`src/rubiknetic/cube_solve/solver.py`)

### 5.1 Method (`FACT`: what the code does)
- Two-phase reduction: phase 1 to G1 = ⟨U, D, R2, L2, F2, B2⟩, phase 2 to solved within G1; the search continues for
  shorter totals. The subgroup and the continued search follow Kociemba's description, "Two-Phase Algorithm Details",
  https://kociemba.org/math/imptwophase.htm (accessed 2026-12-10; the page was read for these two points only; it uses
  symmetry-reduced coordinates that this implementation does **not** use). Written from that description; no
  published solver's code was used (Kociemba's reference implementations are GPL-3.0, G5 draft §15).
- Coordinates (this module's choice): twist 2187, flip 2048, UD-slice positions 495 (phase 1); corner permutation
  40320, U/D-edge permutation 40320, slice permutation 24 (phase 2). IDA* with max of two pruning tables per phase
  (twist×slice, flip×slice; corners×slice-perm, U/D-edges×slice-perm), built by numpy BFS.
- Tables built in memory on first use, deterministic, no file cache: **build 1.6 s** (`FACT`, WSL, this machine,
  alone; 3.6 s in §5.3's run with other jobs on the host), so no cache file is needed. Peak RSS of a solver process **about 97 MB** (`FACT`, `ru_maxrss`).
  Table maxima (`FACT`): 9 / 9 (phase 1), 14 / 12 (phase 2).
- Bounds: `max_length` (no longer solution is returned), `timeout_s` (checked every 1,024 nodes; the call returns),
  `max_phase1_depth` (default 12), `target_length` (stop once reached). Result status `solved` / `not_found`;
  unreachable cubes raise `ValueError`. `solve_many` returns distinct alternative solutions up to a length for
  external costing (§8.1).
- Pure Python + numpy only (both already pinned dependencies); nothing new introduced.

### 5.2 Verification (`FACT`)
`tests/test_cube_logic_solver.py`: **72 passed, 1 skipped (opt-in batch), 14.0 s** (WSL, `-p no:cacheprovider`).
- Every returned solution is applied and checked, never trusted: with `CubieCube` (model B) and, independently of
  `cubie.py`'s move tables, with `GeometricCube` (model A); for random scrambles the solver input itself is derived
  from the geometric model through `convert.geometric_to_cubie`.
- Cases: solved cube → empty solution; all 18 single moves → their inverse; 12 short sequences (2-6 moves) solved in
  no more moves than the sequence; 15 random 25-move scrambles (draws 600000-600014) solved and verified by both models;
  move tables equal `CubieCube.apply` coordinate by coordinate on random cubes; pruning values admissible on short
  scrambles; determinism; `solve_many` distinct and verified; 7 illegal cubes (twist, flip, edge swap, corner swap,
  non-permutation, out-of-range twist, wrong length) and a non-cube input rejected; bounds: `max_length` too small →
  `not_found` without timeout, `max_phase1_depth = 0` → `not_found`, a 0.2 s time bound respected (returns well
  within 1.2 s), returned length never above `max_length`.
- Opt-in batch (`RUBIKNETIC_SLOW=1`): 100 scrambles (draws 601000-601099) at target 20 / 30 s, input from and
  check by the geometric model — **1 passed, 907 s** (shared host).
- Limits: the solver's own move tables derive from `cubie.BASIC`, so model-B checks share those tables; the
  geometric check is the independent one. Optimality is not claimed or tested (two-phase is not optimal).

### 5.3 Solution length and solve time (`FACT`)
N = 100 scrambles, `random_scramble(30, 601000 + j)`, j < 100 (offline draws, §10), one process, shared host (other
WSL jobs running, including the §6 planner run). Every solution verified with both models.

| Setting | Solved / verified | Length mean (p50, p95, min-max) | Length histogram | Time s mean (p50, p95, max) | Hit time bound |
|---|---|---|---|---|---|
| first solution ≤ 30 (30 s) | 100 / 100 | 23.14 (23, 25, 19-25) | 19:1, 20:2, 21:4, 22:16, 23:38, 24:30, 25:9 | 0.28 (0.15, 1.28, 2.72) | 0 |
| target 22, 10 s | 100 / 100 | 21.76 (22, 22, 19-22) | 19:2, 20:2, 21:14, 22:82 | 0.63 (0.39, 2.13, 3.92) | 0 |
| target 20, 30 s | 100 / 100 | 20.20 (20, 21, 18-22) | 18:3, 19:6, 20:60, 21:30, 22:1 | 9.24 (7.05, 24.5, 30.0) | 3 |

- Target 20 was missed on 31/100: 3 by the 30 s bound, 28 because the phase-1 depth bound (12) was exhausted first
  (`FACT`: status solved, `timed_out` false). Raising `max_phase1_depth` or the time bound is the trade-off (not
  measured).
- Table build in this run 3.6 s (1.6 s alone; the host was shared with the §6 run); peak RSS 96 MB.

`INFERENCE`: solve time is negligible against a tour (hours, §6) at every setting; the choice of setting is about
move count and therefore handoffs and wall time (§6), not compute.

## 6. Handoff and duration feasibility (planner only)

**Method (`FACT`).** `experiments/D28_g4_planner/planner.py`'s `plan()` (static kinematics over D22's checked grasp
graph, coax families; no MuJoCo, no compile) on full solutions, single process. Allowed set reconstructed as P-184 (1):
`PL.run_edges()` (12) + greedy ranks 1-4, 7, 8 of `coverage_coax_L6.json` = 18 edges. Reconstruction check: the
same planner and set on the 1,000 six-move draws 533000-533999 gave planned 1000/1000, handoffs mean 14.572, reorients mean 5.871 — **identical**, against
`results/coverage_x56_533000.json` (planned 1000, handoffs mean 14.572, reorients mean 5.871). Sanity: the
unrestricted D22 tour "U L R D B F" plans at (10 handoffs, 1 reorient), as the D28 README. Scrambles:
`random_scramble(30, 602000 + j)`, j < 50 (offline draws). Per scramble, three solver settings (first solution
≤ 30; target 22 / 10 s; target 20 / 30 s), plus up to 20 alternative solutions (`solve_many`, length ≤ the target-22
solution + 2, 20 s) planned one by one, keeping the cheapest. Script and raw JSON are scratch files outside the repo
(§12 item 6). Planner runtime: about 0.8 s per full-solution plan with the allowed set, 3.8 s unrestricted (one probe).

All 150 solutions and all 1,000 alternatives were plannable with the allowed set (`FACT`; static kinematics only).
Run time 2,238 s single process, peak RSS 110 MB.

| Solution (N = 50 scrambles) | Moves mean (min-max) | Handoffs mean (p50, p95, min-max) | Reorients mean (min-max) | Handoffs per move | Wall model h mean (min-max), `INFERENCE` |
|---|---|---|---|---|---|
| first solution ≤ 30 | 23.12 (20-25) | 57.6 (58, 62, 48-64) | 23.4 (16-30) | 2.49 | 11.45 (9.75-12.72) |
| target 22 / 10 s | 21.70 (20-22) | 54.5 (54, 60, 48-60) | 21.5 (16-26) | 2.51 | 10.75 (9.75-11.62) |
| target 20 / 30 s | 20.06 (17-22) | 50.1 (50, 54, 42-56) | 20.1 (16-25) | 2.50 | **9.94** (8.78-11.18) |
| best of 20 alternatives (≤ target-22 length + 2) by wall model | 21.50 (19-23) | 51.5 (52, 56, 46-56) | – | – | 10.26 (9.36-11.34) |
| best of 20 alternatives by (handoffs, reorients) | 21.58 (19-23) | 51.1 (52, 54, 46-56) | 20.7 (17-24) | – | 10.29 (9.36-11.34) |
| min(target 20, best alternative) per scramble | – | – | – | – | 9.81 (8.78-10.53) |
| *reference:* target-22 solution, **unrestricted** graph (all 90 coax edges, most never run) | 21.70 | 42.7 (43, 44, 40-44) | 7.4 (5-9) | 1.97 | – |

- Paired, same scramble: target 20 has 4.4 fewer handoffs than target 22 on average (range −12 to +4). The best
  alternative beats the target-22 solution by 0.48 h on average (it can be worse, up to +0.45 h, because the 20
  alternatives are the first 20 in search order and need not include the target-22 solution), and loses to target 20
  by 0.33 h on average (range −1.33 to +1.93 h).
- Least-squares fit over the 150 solutions: handoffs ≈ 2.38 × moves + 2.7.

**Duration (`INFERENCE`).** D28's linear wall model (375 s per handoff or reorient, 470 s per turn; calibrated on
six-move tours run two in parallel; the model gave 147 min for 28128, which took 135 min) applied to the plans above
gives about 9.9 h (target 20) to 11.5 h (first solution) per solve, mean; handoffs and reorients make up about
74 % of the modelled time (target 20: (50.1 + 20.1) × 375 s of 9.94 h). Measured G4 tours exist only at six moves;
whether per-operation time stays constant over a ~90-operation tour (state growth, record size, drift) is untested
(`ASSUMPTION`).

**Reading (`INFERENCE`).**
- Handoffs scale with move count (about 2.4 handoffs per move with the allowed set, against about 2 per move on the
  unrestricted graph), because every face change needs A → B → A or a reorient. Among solver settings, move count is
  the main lever (target 20 vs first solution: −7.4 handoffs, −3.3 reorients, −1.5 h). Re-ranking 20 slightly longer
  alternatives gained less than searching for shorter solutions; taking the better of the two per scramble gained a
  further 0.13 h on average (9.81 vs 9.94 h).
- The **edge set** is a larger lever than the solver: the same target-22 solutions on the unrestricted graph need
  11.8 fewer handoffs and 14.1 fewer reorients (≈ 2.7 h less by the wall model) — but most of those edges have never
  been run and would each need G4-style validation (D28 README: 90 distinct unrun edges).
- A full solve is a ~9-12 h simulated tour with ~50-60 handoffs, ~20 reorients and ~20 turns (~90 operations); this
  sets the compute budget (§7) and the reliability requirement (§4).

## 7. Compute budget (`INFERENCE` from §6 and the G4 draft; `ASSUMPTION` where marked)
- Per solve: tour about 10 h wall (one at a time, G4 D11), plus compile of the solve plan (of the order
  of 45-60 min on 11 workers, §4), plus G5 rendering/estimation (G5 draft §14: under about 5 % of a tour if a render
  is under about 1.5 s, not measured).
- 100 scored solves serial: about 100 × 10 h ≈ 1,000 h ≈ 6 weeks of uninterrupted wall time, before resumes,
  pilots and re-runs. Two in parallel (only if measured peak RSS allows and the user agrees, as G4 D11) halves it.
- The G4 run alone is about 58 h clean (G4 draft §6). P-168 R-5's caps (about 5 compute days for classical G4 pilots
  and RCA) suggest G6 needs its own explicit budget (Q6).
- Scaling options (`PROPOSAL`, each needs evidence): faster per-operation execution (a speed study, as D19 did for
  turns), shorter solutions (§8.1), fewer reorients by the allowed set (more edges validated), sample size by
  budget with the 0-failure bound stated (N = 10: 25.9 %; N = 20: 13.9 %; N = 30: 9.5 % one-sided 95 % upper bounds).

## 8. Solution choice, stopping and recovery

### 8.1 Choosing the solution to minimise handoffs (`PROPOSAL`)
Options, to be compared on identical scramble draws before the user decides P-148 (b):
- **A. Shortest found within a time budget** (e.g. target 20 / 30 s): plain two-phase; handoffs follow move count.
- **B. Re-rank alternatives by robot cost:** `solve_many` produces many solutions up to a length; each is costed by
  `planner.plan()` with the allowed set (≈ 0.8 s each) and the cheapest by the wall model (or lexicographic handoffs,
  reorients) is executed. Measured (§6, `FACT` on the wall model): over the first 20 alternatives ≤ target-22 length
  + 2, mean 10.26 h vs 10.75 h for the target-22 solution and 9.94 h for target 20; best of both 9.81 h. A better
  variant (not measured): B over a pool of target-20-length solutions. Cheap, keeps the solver and planner independent, and naturally
  supports "skip solutions whose compile fails" (§4).
- **C. Robot-cost-aware search** (P-148 (b)'s second option): a search over (cube state × grasp state) whose step
  cost is the planner's edge cost (turn, handoff, reorient), e.g. phase 2 of the two-phase search run in the product
  space, or IDA* with the cube-only distance as an admissible lower bound on turns. More work and harder to verify;
  justified only if B leaves a large gap.
- Other levers: penalise half turns only if they need edges outside the allowed set (`FACT`: the allowed set
  contains half-turn sweeps at the ±y poses); prefer sequences that keep consecutive moves on faces reachable with a
  reorient instead of a handoff pair (B captures this implicitly).
- MS §9.1: "Do not assert improvement without baseline" — option A is the baseline; any B/C advantage is reported
  against it on the same draws.

### 8.2 Stopping and recovery interplay with G5 (`PROPOSAL`)
- **Precedence:** G4's online rules (A2/I1, A7d, R2, P-184 (a)/(b)) and SAFE_STOP stay as frozen; G5's camera
  checks add REOBSERVE / RETRY / REPLAN / SAFE_STOP (G5 §9.3 tiers).
- **REPLAN = new solve from the observed state.** After a confident, legal camera reading that differs from the
  expected state (missed or extra turn, wrong layer), the supervisor calls the solver on the *observed* state and
  re-plans with the D28 planner from the *current* grasp state. Never overwrite the cube (phase task 4). An illegal
  or UNKNOWN reading → REOBSERVE (bounded) then SAFE_STOP.
- **Bounds:** a per-solve budget of REPLANs and RETRYs, fixed before scored data (Q8); a solve that exhausts it is a
  failure with its label, not a reset.
- **Plan from the current grasp state:** `planner.plan()` takes a start state; replanning mid-tour needs the current
  graph state and a compile of the new suffix from the current robot pose (`ASSUMPTION`: the compiler can start from
  a mid-tour pose; not checked). Compile latency (minutes to an hour) during a tour needs a "hold" posture policy.
- **Final verification:** "solved" is judged by the camera state (G5) and, independently and offline, by the
  oracle's cubie truth from the simulator record (audit only, never fed back), both required for a PASS.

### 8.3 Putting the scramble on the cube (`PROPOSAL`, as G5 draft §9.4)
(i) visual re-colouring of a physically solved cube (D27 method; the physical pieces stay home, so a solve returns
them to the re-coloured state; `INFERENCE`: acceptable for planning/perception but the physical "solved" then means
"colours solved", to be stated); (ii) a physically scrambled assembly at setup (unknown whether M7 magnets allow it);
(iii) the robot executes the scramble first (doubles the tour, about 20 h per trial). Q4.

## 9. Staged plan (`PROPOSAL`; each stage unscored, small, falsifiable; stop and report on failure)

| Stage | Question | Cost (`INFERENCE`) | Depends on |
|---|---|---|---|
| S0 (done here, offline) | Does an in-house solver give verified solutions in bounded time, and can the G4 planner plan them with the allowed set? | done (§5, §6) | – |
| S1 planner/compile | Do full-solve plans compile? Failure rate per operation kind; compile time per plan | ~1 h per plan on 11 workers; 5-10 plans | G4 compiler frozen |
| S2 partial solve | Execute the first ~12 operations of a solve plan (seq_tour `--stop-after`), development seed | ~2-3 h | G4 D10 pilot done |
| S3 first full solve (simulator-truth input; "G6 preparation") | One uninterrupted full solve, both cube models verify solved | ~10-12 h | S1, S2 |
| S4 camera-in-the-loop solve | As S3 with the G5 state at t0 and G5 checks | ~10-12 h + renders | G5 passed |
| S5 pre-registered block | N solves, N from budget (§7) | N × ~10 h | S4, pre-registration approved |

Order per P-148 pending (a) (`FACT`, not yet decided): classical solves first; an RL-assisted variant later on the same
scrambles.

## 10. Seeds (`PROPOSAL` only; **seeds to be assigned by the user**)
- This draft assigns no simulation seed. Offline symbolic draws used here (`FACT`, not simulation seeds):
  `random_scramble` draws 600000-600099 and 600700-600999 (tests), 601000-601099 (§5.3 and the opt-in batch),
  602000-602049 (§6), 699000-699004 and 900000-900004 (smoke probes), plus the existing 533000-533999
  (re-planned only). **Collision note (`INFERENCE`):** G4 derives
  sequence draws as trial seed + 500000; a future trial seed in 100000-102049, 199000-199004 or 400000-400004
  using that rule would collide with these draws. G3's training ranges are 100000-209999 (G3 pre-registration), so the rule must not be reused there;
  either record 600000-602999 as "used offline" or pick another offset for G6 (Q7).
- Structure: development on already-used material where possible; a fresh unscored pilot block; a fresh scored block
  confirmed unused by a recorded search at the freeze (as G4 §3.4). Separate registered derivation rules for the
  physics start, the scramble draw, the visual variation and the image noise.

## 11. Open questions for the user (numbered)
1. **Solver decision (P-148 (b)):** accept this in-house two-phase solver as the G6 baseline (with its tests as the
   "vetted" evidence), or require an external vetted solver as a cross-check (licence: Kociemba's reference code is
   GPL-3.0)? MS §9.1 says "vetted"; an in-house solver is verified by tests, not externally vetted.
2. **Solution choice:** option A (shortest within budget), B (re-rank alternatives by planner cost) or C (robot-cost
   search) for the first full solve? (§8.1, measured effect in §6.)
3. Is this solver also G5's "in-house bounded search" (G5 §9.4 Option B) and the REPLAN engine (§8.2)?
4. **Scramble realisation** (§8.3): re-colouring, scrambled assembly, or robot-executed scramble?
5. **Scramble length / distribution:** `random_scramble` with L_s = 25 or 30 (random-walk, not exactly uniform), or a
   uniform random-state generator (needs a new, tested sampler)?
6. **Compute budget:** how many wall hours are available for G6 (pilot + scored)? This sets N (§7); 100 solves are
   about 1,000 h serial at the current rates.
7. **Seeds and draw offsets** for G6 (§10), including whether 600000-602999 is recorded as used offline.
8. **Retry/replan budgets per solve** (`RETRY_MAX_TOUR = 3` was set for six-move tours).
9. **First demonstration before G5?** May S3 (simulator-truth input, labelled G6 preparation) run before G5 passes?
10. **Speed:** is a per-operation speed study (handoff and reorient time) in scope before G6, given that ~75 % of a
    solve's modelled wall time is handoffs and reorients (§6)?
11. **Pass threshold shape:** 0 failures in N, or k failures in N with a reported interval (G6 pass text asks for a
    transparent denominator, not 100 % success)?

## 12. Contradictions and gaps found (for the user)
1. MS §9.1 asks for a "vetted" solver; P-148 (b) frames the choice as "own two-phase + post-processing" vs a
   robot-cost-aware search. An own solver is not "vetted" in the usual sense; this needs an explicit ruling (Q1).
2. `phases/PHASE_6_FULL_CUBE_SOLVING.md` lists "classical and RL-assisted controllers" in the integrated system
   (task 2), while P-166 closed G3 as neutral and P-168 R-3 may report RL as neutral for v1; whether G6 needs an RL
   arm is open (P-148 (a) suggests the RL variant follows classical solves).
3. Phase task 4 asks to "replan from observed state"; G4 has no replanning (P-181 Q3, as cited in the G5 draft) and
   the compiler has only been run offline from the tour start (§8.2 `ASSUMPTION`).
4. Phase plan target "100 randomized valid test scrambles if CPU/runtime feasibility permits": at the §6/§7 estimates
   this is about 6 weeks of serial wall time; feasibility must be argued from the budget, not assumed.
5. `RETRY_MAX_TOUR = 3` and the G4 per-tour 0-failure bound are sized for six-move tours (§4).
6. The §5.3 and §6 measurement scripts and raw JSON are outside the repository (session scratch) because this task
   was restricted to the three named files; to make the §5.3/§6 numbers reproducible from the repo, they should be
   committed as an experiment folder if the user wants them kept (they are short; each re-run took about 35-40 min on this
   shared host).

## 13. Limitations of this draft
- No simulation, compile or camera work was done; §6 is static kinematics (D22) and a linear wall model.
- 50 solves (§6) and 100 scrambles (§5.3) on one shared host; timings are host-dependent.
- The solver is not optimal and its speed is pure-Python; target 20 was missed on 31/100 scrambles (3 at the 30 s
  bound, 28 at the phase-1 depth bound).
- Nothing here changes the G4 or G5 drafts, the decision log, the validation plan or the master spec.
