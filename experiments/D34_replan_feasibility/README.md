# D34 — Can a replan start mid-tour? (offline; planner + static compile; UNSCORED)

Written 2026-12-10. Input for conflict C3 of `docs/ROADMAP_DECISION_BRIEF_2026-12-10.md`, G5 recovery tier 2
(`experiments/PHASE_5_G5_PLAN_DRAFT.md` §9.3) and G6 §8.2 (`experiments/PHASE_6_G6_PLAN_DRAFT.md`). Both drafts are
not approved. G4 itself has no replanning (P-181; draft), and this folder does not change that.

**No simulation was run.** There was no `mj_step`, no `seq_tour.py`, and no `compile_batch.py`. No existing file was
changed: D28, D26, D22, D30 and `src/` are only imported. Every run was one process at a time, with
`OMP_NUM_THREADS=1`, in WSL Ubuntu-24.04 with `~/.venvs/rubiknetic` (Python 3.12.3, numpy 2.5.4). Free memory was
checked before each compile (MemAvailable 9 GB each time). D33 and another project's training job were running at
the same time.

## 1. Question
Can the pipeline solver → D28 planner → D28 compiler → executor start from a **mid-tour** state instead of the G2
start? What would that cost in handoffs and in latency?

## 2. What a mid-tour replan needs, and what the code accepts today (`FACT` with file:line unless marked)

| Input | Planner (`D28 planner.py`) | Compiler (`D28 compile.py`) | Executor (`D28 seq_tour.py`) |
|---|---|---|---|
| Graph state (holder, grasp in the cube frame, cube orientation) | **Accepted.** `plan(B, G, start, moves, ...)` takes any graph state (`planner.py:72`, `:77`). Only `load()` fixes the G2 start (`planner.py:51-55` → D22 `graph.py:153-156`, `RC_G2` at `graph.py:37`). | Implicit. The compiler reads the step list and does not hold a graph state. | Not represented. The op list is fixed at start-up (`seq_tour.py:134-136`). |
| Which arm holds | Part of the graph state. | Implicit from the steps. A step's kind and edge decide which op runs (`compile.py:475-502`). | Follows the ops. |
| Arm A joint posture (IK branch continuity) | Not needed. | **Hard-wired to G2:** `qA = self.sol["A"]["q"]` (`compile.py:451`), with `nomA = {"kind": "fk", ...}` (`:453`). The search `_dfs(steps, i, qA, nomA, ops)` itself is generic (`:466`). Transits start from FK of `q_start` (`:168-172`). The carry requires FK(qA) to equal the plan's grasp rotation within `atol=1e-3` (`:260-263`). | A's initial nominal pose comes from `ops[0]["nomA"]` (`:893-900`). |
| Arm B posture | Not needed. | Not tracked. Every B operation starts at B's +x pre-grasp `self.q_pre` (`turn_x` `:352`, `turn_y` `:369`, `b_receive` `:435-437`). B's holding posture is recomputed from the grasp id, seeded at B's G2 posture (`b_conf`, `:148-157`, used in the transit at `:175`). | After a carry, B is parked 100 mm up or back at its pre-grasp, depending on the *next* op (`:924-927`). B's start posture is asserted against `SIM_QB_PRE` once, at start (`:643-648`). |
| Cube orientation in the holder's frame | Ideal: the grasp key `ck` and one of the 24 orientations `oi`. Face names map through `oi` (`graph.py:131-137`, `face_at`). | Ideal grasp poses (`self.grasps[gid]`). | Only the cube *centre* in the gripper is estimated (`cin`, `:274-300`). The in-grip orientation is not estimated. |
| Logical cube state | Not an input: `moves` only. | Not an input. | Audit only: the oracle at t0 (`:793`), advanced by each executed move (`:806-807`). |
| Start-up physics | – | – | G2 start draw, then the stand under the cube drops away (`:140-145`; D18 `two_arm.py:8-9`, `:338-351`). The stand is lowered for the rest of the tour. D22's static scene does not model it (no "stand" in `reach.py`). |
| D30 `fastplan` | – | – | Starts at state 0 = G2 (`fastplan.py:88`, `:122`). The state enumeration (BFS from G2, `:47-60`) contains every reachable mid state. |

**Missing for a mid-tour replan (`INFERENCE` from the table):**
1. **Compiler:** an entry point that starts from a given `(qA, nomA)`. A small subclass is enough; see §5 (P1).
2. **Executor:** a way to replace the remaining ops at an op boundary. This does not exist. `seq_tour.run` builds the
   whole tour from one plan file. The carry's unpark decision and B's posture depend on the *old* next op.
3. **Supervisor bookkeeping:** the current graph state `(holder, ck, oi)` and A's *planned* posture at the boundary.
   Both can be derived from the active compiled plan (`common.replay`, `common.a_posture_at`). Both were checked here.
4. **A camera-derived whole-cube orientation.** This is needed only if the cube may have moved in the grip (G5 CF4).
   Without it, `oi` must be assumed to be the nominal value (`ASSUMPTION`).

## 3. Method
| File | Role |
|---|---|
| `common.py` | `replay()` walks a plan's steps over D22's graph from the G2 start. Every handoff or reorient must match exactly one neighbour by `planner.edge_key` (and `R_after`), and every turn must be one the graph allows. Also: `a_posture_at()` (A's `(qA, nomA)` as the compiler carried them), `logical_states()`, and `FastFrom` (D30 `Fast` with an arbitrary start, plus the cost of the way back to G2). |
| `replan_planner.py` | Step 2: planner only (results in §4.1). |
| `replan_compile.py` | Step 3: `MidCompiler(Compiler).compile_from(steps, qA, nomA)` calls D28's own `_dfs` from the boundary posture (results in §4.2). |
| `analyze.py` | Writes `results/summary.json`. |

- **Logical state (`ASSUMPTION`, G6 miniature).** G4 tours start solved and apply the drawn moves. Here the drawn
  moves are treated as a *solution*: the cube starts at `inverse(moves)`. At a boundary after j turns, the state is
  `inverse(moves)` followed by `moves[:j]`, computed with `cube_logic` only (never simulator truth). The "remaining
  moves" are then a real solve of that state.
- **Fault states (the G5 draft §9.2 REPLAN triggers), at turn boundaries:**
  - CF1: the last turn did not happen.
  - CF2: a quarter turn was executed as a half turn (quarter-turn moves only).
- **Solver settings:**
  - "tight": `solve(target_length = remaining + 1, timeout 10 s)`. The bound remaining + 1 can always be met: undo or
    redo the faulty turn, then do the remaining moves.
  - "t20": D30's G6 setting, `target 20, 30 s`.
  - Every solution was verified with CubieCube **and** GeometricCube.
- **Edge set.** All planning used the P-184 (1) allowed set: 18 edges (D30 `allowed_p184`).
- **Plans used.**
  - Part A (232 op boundaries): the 6 committed `pilot_d10` plans, plus batch plans `seq_178013`, `178024`,
    `178052` and `178054`. These four are the first batch plans after `178000` whose edges are all in the allowed set.
  - Part B (G6 scale; planner tours only, never compiled): D30 dev scrambles 610000-610009, using their recorded t20
    solutions (no new draws). The tour was cut after turns 5, 10 and 15.
- **Comparison.**
  - "mid" = plan from the boundary state.
  - "canon" = plan the same moves from the G2 start. This leaves out the cost of getting back to G2, which is
    reported separately as "return".
  - "fix" = the explicit correction sequence planned from the boundary state.

Commands (WSL, repo root; launched through script files in the session scratchpad):
```
python experiments/D34_replan_feasibility/replan_planner.py experiments/D34_replan_feasibility/results/planner_replan.json   # 149.6 s, peak RSS 97.5 MB
python experiments/D34_replan_feasibility/replan_compile.py --plan experiments/D28_g4_planner/results/compiled/pilot_d10/seq_528146.json --k 25 --case nom --out experiments/D34_replan_feasibility/results/compile_c1_528146_k25_nom.json --timeout 1200
python experiments/D34_replan_feasibility/replan_compile.py --plan experiments/D28_g4_planner/results/compiled/pilot_d10/seq_528149.json --k 18 --case CF2 --out experiments/D34_replan_feasibility/results/compile_c2_528149_k18_CF2.json --timeout 1200
python experiments/D34_replan_feasibility/replan_compile.py --plan experiments/D28_g4_planner/results/compiled/batch/seq_178054.json --k 19 --case CF2 --out experiments/D34_replan_feasibility/results/compile_c3_178054_k19_CF2.json --timeout 1200
python experiments/D34_replan_feasibility/analyze.py     # results/summary.json
```

## 4. Results (`FACT`)

### 4.1 Planner only (`results/planner_replan.json`, `results/summary.json`)

**Replay and consistency checks**
- All 10 plans replayed without error.
- Re-planning each full sequence from G2 reproduced its recorded cost.
- `planner.plan` and `FastFrom.cost_from` agreed on every call: 0 mismatches.

**Nominal replans, Part A** (232 boundaries: 69 after a handoff with B holding, 69 after a handoff with A holding,
50 after a turn, 44 after a reorient)
- 232/232 were plannable from the mid state.
- 232/232 cost **exactly** the original plan's suffix (handoffs, reorients). This is what optimal substructure
  predicts, so planning from a mid state behaves as expected.
- Planner time: median 0.036 s, max 0.23 s.

**Nominal replans, Part B** (30 cuts)
- 30/30 plannable, and 30/30 equal to the original suffix.
- Planner time: median 0.27 s, max 0.48 s.

**Fault replans (tight solution, planned mid vs canon)**

| | Part A (G4-length tours) | Part B (G6, cut after turn 5/10/15) |
|---|---|---|
| Cases | 78 (CF1 50, CF2 28) | 30 (CF1 17, CF2 13) |
| Solver "tight" solved | 78/78; length = remaining + 1 in all | 30/30; length = remaining + 1 in all |
| Tight solution identical to the explicit fix | 67/78 | 30/30 |
| Solver "t20" length minus tight length | median +6, max +13 (`t20` stops at its first ≤ 20 solution) | median 0, max +4 |
| Solver time, tight (tables prebuilt; build 1.73 s once) | median 0.001 s, max 0.38 s | median 0.001 s, max 0.27 s |
| Plannable from the mid state | 78/78 | 30/30 |
| Handoffs, mid: mean (max) | 7.4 (14) | 25.3 (42) |
| Handoffs, canon (without the return): mean (max) | 9.6 (16) | 27.7 (46) |
| Canon minus mid, handoffs: mean [min, max] | 2.2 [−2, 4]; canon cheaper in 2 cases | 2.4 [−2, 6]; canon cheaper in 1 case |
| Return to G2 from the mid state, handoffs: mean (max) | 4.5 (12) | 5.3 (10) |
| Canon + return minus mid, handoffs: mean [min, max] | 6.7 [0, 14] | 7.7 [0, 16] |
| Tight vs explicit fix, planned from mid | same cost 67; fix cheaper 8; tight cheaper 3 | same 30 |
| `planner.plan` time from mid: median (max) | 0.06 s (0.25 s) | 0.28 s (0.54 s) |
| `fastplan` time from mid: median | 0.6 ms | 1.3 ms |
| Ops per replan (handoffs + reorients + turns): median [min, max] | 15 [4, 28] | 45 [18, 75] |

- **Canon vs mid.** The canonical start can look cheaper (by up to 2 handoffs) only because its own return cost is
  left out. With the return counted, mid is never worse (min 0). This follows necessarily, since canon + return is
  itself one path out of the mid state.
- **Edge set.** All 108 fault replans stay inside the allowed set. 104 of them use at least one allowed edge that is
  not among the 12 run edges, as the original plans do.

### 4.2 Compile from a mid-tour A posture (`results/compile_c*.json`; static kinematics, single process)

| Case | Boundary | Replan | Steps / ops | Search | Compile s | Init s | VmHWM | Result |
|---|---|---|---|---|---|---|---|---|
| c1 nom | `seq_528146` k = 25: after a handoff, **B holds**, next op `a_receive` | remaining `F2`, (3, 1) | 5: a_receive, carry, b_receive, a_receive, turn ±y | 5 expansions, 0 dead ends | 146.5 | 3.96 | 579 MB | Compiled. **Equal to the original ops 25-29: max \|dq\| = 0** on every waypoint, `q_grasp` and `q_end`; B-receive clearances equal; planner steps equal to the original suffix. The reconstructed qA equals the original op's `qA_start` (\|dq\| = 0). |
| c2 CF2 | `seq_528149` k = 18: after turn `R` (executed as `R2`), A holds | solver `R' B`, (2, 1) | 5: carry, turn +x `R'`, b_receive, a_receive, turn ±y `B` | 5, 0 | 67.4 | 3.75 | 583 MB | Compiled. New sequence; only edges in the allowed set. |
| c3 CF2 | `seq_178054` k = 19: after turn `D` (executed as `D2`), A holds | solver `D' L`, (2, 0) | 4: turn +x `D'`, b_receive, a_receive, turn ±y `L` | 4, 0 | 80.5 | 3.83 | 583 MB | Compiled; run edges only. |

- **Compile time per op:** 13.5-29.3 s (mean 21.0 s).
- **Smallest recorded pose clearances,** all three cases: arm-arm 60 mm, self_B 15.7 mm, robot-cube 10.5 mm, sweep
  14.7 mm, finger hull-cube 0.02 mm. These are the same contact-region values as D28's batch.
- **No compile came near the 20 min abort.**
- **Sensitivity of the carry precondition to the posture fed in.** The check is FK(qA) rotation against the grasp
  rotation, `atol 1e-3` (`compile.py:262`). Uniform random joint offsets of size ε were added from the c2/c3 boundary
  postures (200 draws each):

  | ε | Pass rate |
  |---|---|
  | 0.1 mrad | 100 % |
  | 0.5 mrad | 93-96 % |
  | 1 mrad | 37-38 % |
  | 2 mrad | 8-9 % |
  | 5 mrad | 0-1 % |

## 5. Interpretation, verdict, latency

**Verdict (`INFERENCE`, static kinematics only): "replan as a solver call mid-tour" is feasible on the planning
side.**
- The solver and the planner already accept arbitrary inputs.
- The compiler needs only a new entry point. Its DFS reproduces the original ops bit for bit when started from the
  posture the original compile reached (c1), and it compiles new short fault replans (c2, c3).
- **What is not shown:**
  - that a compiled mid-tour replan executes;
  - an executor that can swap ops mid-tour;
  - recompiling from *measured* rather than planned postures;
  - any dynamics.
- The real gap is the executor, not the planner or the compiler.

**Points that bear on G5/G6 design (`INFERENCE`)**
- **Bound the solver by remaining + 1, or choose from a pool.**
  - D30's t20 setting is wrong for short corrections: median 6 moves longer in Part A. Each extra move costs about
    2 handoffs.
  - The tight bound was always met, in ≤ 0.38 s.
  - In 11/78 Part A cases the solver returned a different sequence of the same length. In 8 of those, the explicit
    fix planned cheaper. Choosing by planner cost among {solver solution(s), explicit fix} costs < 1 s more
    (planner 0.06-0.5 s per candidate; fastplan ~1 ms).
- **Never go back to G2 to replan.**
  - Returning costs 4.5-5.3 handoffs on average (up to 12).
  - Including the return, mid-state replanning saves 6.7-7.7 handoffs on average: about 0.7-0.8 h of modelled
    simulation wall time at 375 s per handoff.
- **Feed the compiler the planned posture, not measured joints.**
  - A measured posture 1 mrad off fails the carry precondition about 63 % of the time.
  - The planned posture of the active compiled plan is known exactly at every op boundary (`a_posture_at`). The
    executor has followed it by impedance control.
  - Whether the measured posture stays inside that plan's IK branch is checked online by nothing today. The executor
    asserts B's branch only once, at start (`seq_tour.py:643-648`).

**Latency estimate (`INFERENCE`; solver + planner from §4.1 measured, compile extrapolated from 3 compiles)**

| Replan | Solver | Planner | Compile (ops × 13.5-29.3 s, + 4 s init) | Total | Against the tour (D28 `WALL_S` model) |
|---|---|---|---|---|---|
| Short G5/G4 correction (c2/c3 measured) | ≤ 0.4 s | ≤ 0.01 s | 67-81 s (measured) | **~1.2-1.5 min** | Less than one handoff (375 s) |
| Median G4-length fault replan (15 ops) | ≤ 0.4 s | ≤ 0.25 s | ~3.5-7.5 min | **~4-8 min** | Remaining modelled tour ~1.6 h (mean 5,761 s): ~4-8 % |
| Median G6 fault replan (45 ops; max 75) | ≤ 0.3 s | ≤ 0.54 s | ~10-22 min (max ~17-37 min) | **~10-22 min** | Remaining modelled tour ~5.1 h (mean 18,392 s): ~3-7 % |

- **Basis for the compile figures.**
  - D28's batch median of 799 s per 22-30-op plan, run on 11 contended workers, is about 27-36 s per op. That is
    consistent with the upper end here.
  - DFS backtracking (up to `MAX_EXPANSIONS = 400`, `compile.py:514`) can lengthen a compile. D28 saw up to 45
    expansions per plan; these three needed none.
- **Simulation pauses (`INFERENCE`).** In simulation, the executor can stop stepping while it replans, so physics
  does not see the latency. A "hold" posture policy (G6 §8.2) matters only if the latency is to be simulated, or for
  a real robot. That is a design choice (Q3 below).

## 6. `PROPOSAL`: minimal code changes (not applied)
- **P1 — compiler entry point** (`compile.py`, about 10 lines). Add
  `Compiler.compile(steps, qA0=None, nomA0=None)`, defaulting to the G2 `sol["A"]["q"]` and FK nomA. This is exactly
  `MidCompiler.compile_from` here. Regression: c1 (`max |dq| = 0`) and D28's `regress_d22.py` unchanged.
- **P2 — planner/fastplan start** (D30 `fastplan.py`). Add `Fast.cost(moves, allowed, start=None)` using
  `d = {self.idx[start]: 0}`, plus `return_cost` (as `FastFrom` here). `planner.plan` needs no change.
- **P3 — boundary-state helper** (new module, not D28). This is `replay()` plus `a_posture_at()` (from `common.py`):
  graph state and planned `(qA, nomA)` at any op boundary of the active compiled plan, each step checked against the
  graph.
- **P4 — executor splice** (`seq_tour.py`, a larger change; needs its own design and a regression of clean tours).
  Run the ops from a mutable queue. At an op boundary, the supervisor may replace the remaining ops with a newly
  compiled list whose start `nomA`/qA equals the current planned posture. Requirements:
  - the carry's unpark decision must be re-evaluated against the *new* next op;
  - B must be at its pre-grasp (or the compiler must be told it is parked);
  - the turn tag, retry and audit counters must continue;
  - the record must log every splice (old ops, new ops, the trigger, latency);
  - clean tours must stay bit-identical (no splice → same code path).
- **P5 — replan policy** (G5/G6 supervisor). Solve with `target = remaining + 1` (or `solve_many` at that length).
  Add the explicit fix as a candidate, choose by planner cost, plan from the current graph state, and compile from
  the planned posture. A replan whose compile fails or exceeds a time budget is a SAFE_STOP with its own label.

## 7. Limits
- **Static kinematics only.** No compiled replan was executed. Fault states are logical only: a CF2 over-rotation
  in simulation may also leave the layer, the cube pose or B's posture off nominal.
- **Compile sample.** Only 3 compiles, all short and all from boundaries where the original plan was greedy
  (branch 0). Compiles from non-first-branch or unwound postures, and long G6 replans, were not compiled.
- **Part B tours** are planner-only and were never compiled. Their boundary postures do not exist.
- **The G6-miniature framing** (six drawn moves treated as a solution) is an `ASSUMPTION`. It is not G4's protocol.
- **Wall-time figures** use D28's linear model (`INFERENCE`) and are not measured tour times.
- **Seeds.** The D30 dev scrambles 610000-610009 carry D30's seed caveat (overlap with G3 training trial seeds under
  G4's +500000 rule). No new seeds were drawn.

## 8. Open questions for G5/G6
1. Executor splice (P4): is the user willing to change `seq_tour.py` (or a G5 successor) to accept mid-tour op
   replacement, and what regression evidence is required?
2. Which posture feeds the compile: planned (as here) or measured? If measured, the carry's `atol 1e-3` precondition
   needs a defined snap-to-branch rule.
3. Is replan latency simulated? Does the sim pause during compute, or step a hold posture for the compute time?
   This matters for G6's wall-time and for any real-time claim.
4. Can a camera reading give the whole-cube orientation `oi` and the grasp, or only facelets? A CF4 slip that rotates
   the cube in A's grip changes the graph state, and the planner has no notion of an off-lattice grasp.
5. Replan budget per solve (G6 Q8). Given a measured ~1-1.5 min for short corrections and ~10-22 min (`INFERENCE`)
   for G6-length replans, is a lazy or receding-horizon compile wanted (compile the first ops, execute while the rest
   compile)? That would need DFS dead ends to be confined to the uncompiled tail.
6. Should RETRY (CF1) and REPLAN share one code path? Here the tight solver output equals the explicit fix in 97/108
   cases.
