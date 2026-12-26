# D35 — static stand gate: clearance of every allowed edge and the planner cost of excluding the failing ones (UNSCORED)

Written 2026-12-11, while the D10 pilot (unscored, started at commit 4c8a818) is running. The purpose is to put numbers
on the user's post-pilot decision about allowed carry edge greedy rank 8, `reorient A COAX-p97:n-x:y+y →
COAX-p97:n+y:y+z` (D33 finding). **No simulation was run.** There was no `mj_step`, no `seq_tour`, no `compile_batch`
and no full compile. No existing file was changed. All outputs are in this folder.

> *Erratum 2026-12-11:* the D10 pilot start referred to above (commit `4c8a818`) was stopped during its first tour
> (28145) with no record written (`experiments/E9_scored_g4/pilot_d10/ABORTED_START_2026-12-11.md`); the pilot is
> restarted from scratch on the same machine (`b93cef0`). Its trial list is unchanged (`trials.json` last changed in
> `734e6ad`), so the pilot rank-8 carries in §2 are the same. All three are in `seq_528146`/`seq_528147` (§2), so the
> stopped start (tour 28145, `seq_528145`) ran none of them.

## 1. Method (`FACT`: what the code does)

| Script | What it does |
|---|---|
| `stand_clear.py` | Harvests every op with a chosen plan from **all** D28 compiled plans (`results/compiled/{batch,batch_greedy,batch_dfs_nowrap_partial,dev,pilot_d10}` and `d22_tour.json`: 264 files, 5,107 ops, **242 distinct motions**). Re-samples each motion joint-linearly at 0.01 rad in D33's `StandScene` (D22 static scene plus the simulation's dropped stand box; imported read-only from `D33_edge_precheck/precheck.py`). It measures robot–stand distance for arm A and arm B, with and without the conservative finger-mesh hulls, and cube–stand distance. Kinematics only (`mj_kinematics` / `mj_collision` / `mj_geomDistance`). |
| `analyze.py` | JSON only. Builds the per-edge and per-path table, joins it with the 30 D28 `seq_dev` tour records (phases are mapped to ops as `seq_tour.py` names them), and lists the edges that fail each gate. |
| `gate_cost.py` | Planner only. Uses D30 `fastplan.Fast.cost` (equal to `planner.plan()` on 1,320 D30 cases, and re-checked here on the 6 pilot sequences × 3 edge sets: 18/18 equal) and D30's `WALL_S` model. |

**Motions measured per op kind.**
- **carry** (A reorient): D33 `stand_sweep`, unchanged. A is closed, with the cube rigidly attached, along the 37
  compiled waypoints. B is at `b_away`.
- **a_receive** (handoff B → A): B holds the cube (closed, cube at C, both depths). A is open through these segments:
  - the retreat (compiler's Cartesian 40 mm line);
  - the compiled transit waypoints;
  - the approach (compiler's Cartesian line, `q_app` → `q_grasp`);
  - `grasp_open`: A at `q_grasp` with the gripper open.
- **b_receive** (handoff A → B): A is closed at its hold posture. B is open along the compiler's
  `[q_pre, q_r, q_hold]`, at both depths.
- **turn**:
  - The B approach: `+x` uses the compiler's `b_line`; `±y` uses the chosen waypoints followed by the Cartesian
    approach line.
  - Then B is closed at `q_grasp` with J7 swept over the angles the compiler checks (±90°, or ±180° for half turns).
    The turned layer co-rotates, as in `compile.turn_sweep`.

All Cartesian lines rebuilt end at the compiled posture (max diff 0.013 rad). One exception is 2 transit candidates
that the compiler "unwound": their line ends 2π away on a ±2π joint, which is the same pose.

Robot–stand values are capped at the 60 mm contact margin (60.0 means "nothing within 60 mm"). "no hull" excludes the
finger-mesh hulls, which are visual-only in the simulation (D33). It is the sim-like measure.

*Correction (P-239, P-261):* all values here come from the planner's contact list, which can be too large. Measured again
in the 28 pilot plans, the carries come as near to the stand as: rank 8 (`n-x → n+y`) 0.6 mm instead of 0.9; `n-y → n+z`
22.8 instead of 31.8; `n-y → n-x` 23.6 instead of 35.2; `n-x → n+z` 26.4 instead of 53.4. The 12.1 mm at arm A's open
grasp hold. The outcome of the 10 mm gate does not change. Edge 6 does not occur in these plans and was not measured
again. Arm B's open hand rolling back after a turn, which was not looked at here, comes as near to the stand as 10.7 mm.

## 2. Per-edge clearance (`FACT`; `results/edges.json`, `results/analyze.log`)

The minimum is taken over every distinct compiled path of the edge. "robot" is the minimum over arms A and B. Sim
columns come from the D28 `seq_dev` tour records: executions / phases with `robot_stand` > 0.

| Kind | Edge (`COAX-` omitted) | Status | Paths | Robot–stand no hull, mm (min / max) | With hulls, mm | Cube–stand min, mm | Sim runs / stand contacts | Where the minimum is |
|---|---|---|---|---|---|---|---|---|
| carry | A `p97:n-x:y+y → p97:n+y:y+z` | **allowed, greedy rank 8** | 13 | **0.9 / 1.2** | −4.4 | 11.1 | 11 / 0 | A inner knuckle, mid-carry |
| carry | A `p97:n+y:y+z → p97:n-x:y+y` | excluded (rank 6, edge 6) | 7 | 1.2 / 1.2 | −4.4 | 11.1 | 8 / **6** | A right inner knuckle |
| carry | A `p97:n-y:y+z → p97:n+z:y-y` | run | 3 | 31.8 / 31.8 | 31.8 | **9.7** | 7 / 0 | A outer knuckle |
| carry | A `p97:n-y:y+z → p97:n-x:y+y` | allowed, rank 3 | 10 | 35.2 / 35.2 | 35.2 | 11.2 | 18 / 0 | A outer knuckle, start |
| carry | A `p97:n-x:y+y → p97:n+z:y-y` | allowed, rank 2 | 11 | 53.4 / 53.8 | 53.4 | 10.0 | 5 / 0 | A gripper base |
| a_receive | B `c1:n+x:y+y` → A `p97:n-y:y+z` | run | 48 | 12.1 / 12.1 | **0.6** | 30.1 | 29 / 0 | A finger pad, gripper **open at the grasp** |
| a_receive | B `c1:n+x:y+y` → A `p97:n+y:y+z` | run | 22 | 12.1 / 12.1 | **0.6** | 30.1 | 15 / 0 | same |
| a_receive | B `c1:n+x:y+z` → A `p97:n-x:y+y` | run | 11 | 35.5 / 53.1 | 35.5 | 30.1 | 4 / 0 | A transit |
| b_receive | A `p97:n+y:y+z` → B `c1:n+x:y+y` | run | 20 | 35.2 | 35.2 | 30.1 | 16 / 0 | A (static hold) |
| b_receive | A `p97:n+z:y-y` → B `c1:n+x:y+z` | run | 11 | 46.0 | 46.0 | 30.1 | 12 / 0 | B line |
| b_receive | A `p97:n-x:y+y` → B `c1:n+x:y+y` | run | 20 | ≥ 60 | ≥ 60 | 30.1 | 42 / 0 | – |
| turn ×6 | holding A `p97:n±y:y+z`, B `c1:n±y:y+x`, q = 1/2/3 (run, ranks 1, 4, 7, and excluded rank 5) | – | 5–10 each | 24.9 | 19.5–19.6 | 18.3 | 2–12 / 0 each | B finger in the J7 sweep |
| turn ×3 | `p97:n-x:y+y` / `c1:n+x:y+y`, q = 1/2/3 | run | 7–9 each | ≥ 60 | ≥ 60 | 18.5 | 3–11 / 0 each | – |

> *Note 2026-12-11 (terminology, no number changed):* "rank" in the Status column is the greedy rank of P-184 (1)
> (`experiments/D28_g4_planner/results/coverage_coax_L6.json`). It is not the D30/D33 candidate rank: D33's "rank 3" is
> the reverse carry A `n-x:y+y → n-y:y+z` (D33 README, results table), whereas "allowed, rank 3" here is
> `n-y:y+z → n-x:y+y`.

- Across all 30 tour records, `robot_stand` > 0 occurs only in `C2_carry` phases (6). All six are edge 6. The 16
  `cube_stand` > 0 phases are all in handoff or stop phases (H2, H4, BACK, SAFE_STOP), never in a carry.
- **Rank 8 by compiled path** (all 13 paths are ≤ 1.2 mm, so its failure does not depend on the IK branch):
  - The minimum is on the **right** inner knuckle on 6 paths at 1.2 mm. Only one of these was simulated: 47 uses,
    11 runs, 0 contacts.
  - The minimum is on the **left** inner knuckle on 7 paths at 0.9–1.2 mm. None of these was ever simulated.
  - **All three D10 pilot rank-8 carries are on left-knuckle paths that had never been simulated before this pilot:**
    - `seq_528146` op 12 and `seq_528147` op 4: 0.87 mm, the minimum of the whole set;
    - `seq_528146` op 4: 1.22 mm.

  So D33's 0/11 does not cover the exact paths the pilot runs (`INFERENCE`: the paths are mirror wrist branches with
  near-equal static margins).

## 3. Gate outcomes (`FACT`)

An edge fails a gate when every one of its compiled paths is below the threshold. No edge has some paths passing and
others failing at any of these levels.

| Metric / scope | 5 mm | 10 mm | 15 mm |
|---|---|---|---|
| no hull, carries only | rank 8 (+ edge 6) | rank 8 (+ edge 6) | rank 8 (+ edge 6) |
| no hull, all motions | rank 8 (+ edge 6) | rank 8 (+ edge 6) | rank 8 + run handoffs B→A `p97:n-y:y+z` and B→A `p97:n+y:y+z` (12.1 mm) |
| hulls, carries only | rank 8 (+ edge 6) | rank 8 (+ edge 6) | rank 8 (+ edge 6) |
| hulls, all motions | rank 8 + both run handoffs (0.6 mm) | same | same |

- **The thresholds are insensitive in the useful range.**
  - With no hulls, any threshold in (1.2, 12.1] mm removes exactly rank 8 and edge 6.
  - For carries only, the same holds for any threshold in (1.2, 31.8] mm (really (1.2, 22.8] mm in the 28 pilot plans,
    P-239, P-261).
- The next-closest allowed motion is A's open gripper at the n±y:y+z receive grasp: 12.1 mm with no hulls, 0.6 mm with
  hulls.
  - It belongs to two run handoffs: 44 sim executions, 0 contacts.
  - Gating it makes **every** six-move draw and every G6 scramble unplannable (§4).
- **So the hull measure cannot be used for an all-motion gate.** It also cannot separate edge 6 (−4.4 mm, 6/8
  contacts) from the 0.6 mm handoffs (0 / 44).
- Cube–stand is not a usable gate either. The run carry `n-y:y+z → n+z:y-y` (7 / 0) is at 9.7 mm, the minimum of
  all carries.

## 4. Planner cost of excluding (`FACT`, planner only; hours are MODELLED, D28 `WALL_S`)

Every gate level above reduces to one of two edge sets:
- **P-184 (1) minus rank 8.** This set comes from every carry-only gate and from the no-hull all-motion gates at 5 and
  10 mm.
- **Minus rank 8 and the two run handoffs.** This set comes from the no-hull all-motion gate at 15 mm and from every
  hull all-motion gate. It plans **0 / 1000** six-move draws and **0 / 40** dev and **0 / 40** held-out G6 scrambles.

**(a) Six-move draws 533000-533999** (`random_scramble(6, 533000+j)`, as D28 `coverage_allowed.py` / D30 crosscheck;
the base reproduces `coverage_x56_533000.json` exactly: 14.572 / 5.871):

| Edge set | Plannable | Handoffs mean (max) | Reorients mean (max) | Modelled h per draw |
|---|---|---|---|---|
| P-184 (1) allowed (18 edges) | 1000 | 14.572 (18) | 5.871 (10) | 2.913 |
| minus rank 8 (17) | **1000** | **17.262** (24) | 5.216 (9) | 3.125 |
| paired difference | – | **+2.69** | −0.66 | **+0.21 h** (732 / 1000 draws change cost) |

**(b) D30 G6 pools, mean modelled hours per solve** (40 scrambles each; base equals D30 `evaluate.json` k = 0:
9.94 / 9.99 / 9.46 / 9.48):

| Pool | Policy | Allowed | Minus rank 8 | Paired Δ mean (max) | Scrambles costlier | Δ handoffs / reorients |
|---|---|---|---|---|---|---|
| dev 610000 | t20 | 9.94 | 10.62 | **+0.68 h** (2.29) | 32 / 40 | +8.85 / −2.30 |
| held-out 620000 | t20 | 9.99 | 10.73 | **+0.74 h** (1.77) | 36 / 40 | +8.45 / −1.35 |
| dev 610000 | best of all | 9.46 | 9.88 | +0.42 h (1.64) | 33 / 40 | +5.45 / −2.23 |
| held-out 620000 | best of all | 9.48 | 9.95 | +0.47 h (1.54) | 38 / 40 | +5.00 / −1.35 |

All 80 scrambles stay plannable without rank 8.

**(c) The six D10 pilot sequences** (`E9_scored_g4/pilot_d10/trials.json`, read only):

| Trial | Sequence | Compiled cost (rank-8 uses) | Without rank 8 | Modelled h, with → without |
|---|---|---|---|---|
| s28145 | L R2 F2 L2 U2 D | (14, 2) (0) | same plan | 2.45 → 2.45 |
| s28146 | F' B R B2 R2 F2 | (16, 8) (**2**) | **(18, 7)**, plannable | 3.28 → 3.39 (+0.10) |
| s28147 | R2 L B2 F R B' | (14, 5) (**1**) | **(18, 4)**, plannable | 2.76 → 3.08 (+0.31) |
| s28148 | L B L2 F2 U' F | (16, 5) (0) | same plan | 2.97 → 2.97 |
| s28149 | U2 R' F B2 R B | (12, 4) (0) | same plan | 2.45 → 2.45 |
| s28150 | B L2 D' F2 U' L' | (14, 4) (0) | same plan | 2.66 → 2.66 |

- **No pilot sequence becomes unplannable.**
- For the four unaffected sequences, the planner returns step lists identical to the compiled ones.
- The two affected plans were not compiled; the new step lists are in `results/gate_cost.json`.
  - `s28146`'s new plan uses the turn edge `p97:n+y:y+z / c1:n-y:y+x q=3` (allowed rank 4).
  - `s28147`'s new plan uses only edges already in its compiled plan, plus run edges.

## 5. Interpretation (`INFERENCE`)
- **Rank 8 stands out on static clearance.**
  - It is the only allowed edge, of any kind, whose static no-hull stand clearance (0.9–1.2 mm) is below the
    1–2 mm carry tracking deviation (D33).
  - Every other allowed motion is ≥ 12.1 mm, and every other carry is ≥ 31.8 mm (really ≥ 22.8 mm in the 28 pilot plans,
    P-239, P-261).
- **Its value is large.** It is worth about 2.7 handoffs per six-move tour and about 0.7 modelled h per G6 solve (t20).
  - Without it, the planner replaces the carry with extra handoffs (+2.7 handoffs, −0.7 reorients per six-move
    draw).
  - The loss is about 6× D30's rank-4 gain (+0.10-0.12 h).
  - Whether another candidate edge with a large stand margin could recover the loss was not evaluated here.
- **The pilot is the first evidence on the exact paths.** Its 3 rank-8 carries run on left-knuckle paths that had
  never been simulated, two of them at the global minimum of 0.87 mm.
  - 0 contacts in 3 would raise the evidence to 0 / 14 runs (Wilson 95 % upper bound about 22 %). That is still not
    enough to bound a rare contact.
  - Any contact would repeat edge 6's pattern.

## 6. PROPOSAL (text only; nothing applied; for the user)

1. **Gate rule.** Reject a carry branch in `compile.Compiler.carry` when its static robot–stand clearance is below
   **10 mm**. Measure it **without finger-mesh hulls** in D33's `StandScene` along the joint-linear fine-sampled path,
   for both depths. Place the check next to `CARRY_MIN_CLEAR` in the `ok` filter, before `chosen` and `alts` are
   formed. Record the value in the op's plan. Then remove from the planner's allowed set any carry edge whose every
   compiled branch fails.
   - Scope: **carries only.** An all-motion gate at ≥ 12.1 mm, or any hull-based all-motion gate, removes two run
     handoffs that have 0 contacts in 44 executions, and then no sequence can be planned.
   - Threshold: any value in (1.2, 31.8] mm gives the same result on present data (really (1.2, 22.8] mm in the 28 pilot
     plans, P-239, P-261). 10 mm is about 5× the measured carry tracking deviation (≤ 2 mm, D33) and well below the next
     carry (31.8 mm; really 22.8 mm in the 28 pilot plans, P-239, P-261).
   - Optionally, report the receive-grasp margin (12.1 mm, gripper open) as a watched quantity, not as a gate.
2. **Resulting allowed set (17 edges):** P-184 (1) minus greedy rank 8, i.e. the 12 run edges plus greedy ranks 1, 2,
   3, 4 and 7. Edges 5 and 6 stay excluded.
   - Cost: +0.21 modelled h per six-move tour, +0.68 / +0.74 h per G6 solve (t20, dev / held-out), +0.42 / +0.47 h with
     best-of-all.
   - No pilot sequence or G6 scramble becomes unplannable.
3. **If the user keeps rank 8 after the pilot:** record that its compiled paths are inside the tracking deviation, and
   that its evidence is per IK branch:
   - right-knuckle branch: 11 runs, 0 contacts;
   - left-knuckle branches: the pilot's 3 runs only.

   Watch the `robot_stand` of those three C2_carry phases in the pilot records.

## 7. Commands (WSL Ubuntu-24.04, `~/.venvs/rubiknetic/bin/python`, `OMP_NUM_THREADS=1`, `PYTHONDONTWRITEBYTECODE=1`, one process at a time; `free -g` checked first, MemAvailable 9-13 GB)

| Command (cwd) | Output | Wall | Peak RSS |
|---|---|---|---|
| `python stand_clear.py --out results/stand_clear.json` (cwd D35) | `results/stand_clear.json`, `.log` | 309 s | VmHWM 592 MB |
| `python experiments/D35_stand_gate/analyze.py` (repo root) | `results/edges.json`, `results/analyze.log` | 1 s | < 20 MB |
| `python experiments/D35_stand_gate/gate_cost.py` (repo root) | `results/gate_cost.json`, `.log` | 31 s | 53 MB |

Earlier runs, superseded and not kept:
- A `--dry` harvest count: 14 s, 655 MB.
- A `--limit 2` smoke run: 20 s, 615 MB, output in `/tmp`.
- A first full run that sampled the retreat and approach joint-linearly: 243 s, 642 MB. It reported −1.3 mm on 2
  "unwound" receive candidates, where joint-linear interpolation spins a wrist joint by 2π. The Cartesian rebuild
  removed that artifact. The simulation's `R1` phase also moves along the Cartesian line.

## 8. Limits
- Static geometry only: no dynamics, contact, or controller tracking (measured deviation up to about 2 mm, D33).
- The stand box comes from `two_arm.build` dimensions, held dropped throughout.
- The paths are those in the committed compiled plans; postures the compiler never reached are not covered.
- **Correction, 2026-12-24:** this page calls the compiled plans "committed". That was wrong when it was written. Of the 264 plans only 9 were in the repository then; `batch`, `batch_greedy` and `batch_dfs_nowrap_partial` (255 files) were git-ignored. They alone hold 10 of the 13 rank-8 paths.
  All of them are committed since 2026-12-24 (`31e0c94c`, `19031bcd`, branch `g7-repro-guide`). The results did not change. See `docs/REPRODUCE.md` §7.3.
- Turn sweeps use the compiler's checked angles. Retreat and approach use the compiler's Cartesian lines, not the
  simulation's closed-loop corrections.
- Sim calibration: only 30 D28 `seq_dev` records.
- Hours are D28's linear model calibrated on six-move tours (D30 caveat), and planner plans are not compiled plans.
