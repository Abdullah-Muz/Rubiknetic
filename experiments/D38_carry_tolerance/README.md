# D38 — carry end-grasp tolerance (UNSCORED; static kinematics only)

Written 2026-12-11. Code: `d38.py`, one process per phase (`admit`, `down`, `regress`, `report`), run in WSL with
`OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 ~/.venvs/rubiknetic/bin/python experiments/D38_carry_tolerance/d38.py --phase <p>`.
The runs used no `mj_step`, no `seq_tour`, no `compile_batch` and no full plan compile: only single `Compiler.carry`
calls. No existing file was modified. The only outputs are under `experiments/D38_carry_tolerance/`.

Runtime: admit 9 s, down 67 s, regress 92 s, report 8 s (wall time, including about 5 s of `Compiler()` init per
process). Peak RSS (VmHWM): 538 / 541 / 547 / 542 MB.

## Question
D37 traced D33's rank-3 downstream failure ("carry does not end at the plan's grasp") to
`experiments/D28_g4_planner/compile.py:262-268`. In `Compiler.carry`, the start check matches A's rotation with
`np.allclose(..., atol=1e-3)`. The end-grasp match uses `np.allclose(..., atol=1e-6)`. The IK (D18 `layout.ik`) stops
once the rotation error is below 1e-6 rad and accepts results up to 0.01 deg (`RC.IK_ROT`). D38 tests whether
loosening only the end-grasp atol removes the failure, and whether it changes any carry that already passed.

## Method
- **Patched carry (`TolCompiler`)**: the script reads `compile.Compiler.carry`'s own source with `inspect.getsource`.
  It asserts that the source has exactly two `atol=1e-6` and two `atol=1e-3` literals. It replaces only the two
  `atol=1e-6` literals with `atol=self.end_atol`, then execs the result in a copy of compile.py's module namespace.
  Everything else in the method is compile.py's own code. **Check: at end_atol = 1e-6, the patched method and the
  unmodified `Compiler.carry` gave exactly equal full results (canonical JSON) in 30/30 downstream cases.**
- **Downstream (`results/downstream.json`)**: input is every D33 landing posture at `n-y:y+z`
  (`precheck.json` → `carries.rank3/rank4.results[].q_end`): 8 from rank 3 and 7 from rank 4 (rank 4's 8th start has
  no IK). D33's `downstream()` uses only 4 branch representatives; this run uses all 15. Each posture is run through
  both carries that leave `n-y:y+z` in D33's edge set (`→ n+z:y-y` and `→ n-x:y+y`), at atol 1e-6, 1e-5, 1e-4 and
  1e-3. **Check: D33's recorded downstream verdicts at its 4 representatives were reproduced (8/8).**
- **Regression (`results/regression.json`, `results/regress_cache.jsonl`)**: input is every carry op in the
  committed compiled plans, harvested as D35 `stand_clear.plan_files`: D28 `results/compiled/{batch, batch_greedy,
  batch_dfs_nowrap_partial, dev, pilot_d10}/*.json` + `d22_tour.json`, 264 files. Plans are walked from G2 as in D33
  `precheck.walk_plan`, and Qc is computed as `compile._dfs` does. Each distinct exact input (start posture, edge,
  Qc) is recomputed at atol 1e-6 and at 1e-4.
- **Admitted angle (`results/admit_angles.json`)**: for each atol, a bisection per rotation axis (4,039 axes) finds
  the largest rotation E for which `np.allclose(R_t, E @ R_t, atol)` holds. This uses the default rtol 1e-5, as
  compile.py does. It is run at all 16 A-grasp target rotations (4 grasps × roll variant × ROLL180).

## Results (FACT)

### Downstream of ranks 3 and 4 (pass counts per atol; 30 carries = 15 landing postures × 2 next carries)
| atol | rank 3 (16) | rank 4 (14) | all (30) | failures |
|---|---|---|---|---|
| 1e-6 (current) | 5 | 11 | 16 | 10 "does not end at the plan's grasp", 4 "no carry above CARRY_MIN_CLEAR" |
| 1e-5 | 14 | 11 | 25 | 5 "no carry above CARRY_MIN_CLEAR" |
| 1e-4 | 14 | 11 | 25 | 5 "no carry above CARRY_MIN_CLEAR" |
| 1e-3 | 14 | 11 | 25 | 5 "no carry above CARRY_MIN_CLEAR" |

- Already at 1e-5, all 10 gate failures are gone. Nine of them become passing carries. The tenth (rank-3 landing 3,
  `→ n+z:y-y`) then fails on clearance.
- In every case that passes at more than one atol, the full carry result (chosen path, alternatives, candidates) is
  identical across those atols.
- The 5 remaining failures are all `→ n+z:y-y` with "no carry above CARRY_MIN_CLEAR": rank-3 landings 3 and 5, and
  rank-4 landings 5, 6 and 7. Loosening the tolerance does not change them. They depend on the landing posture (IK
  branch or clearance), not on the tolerance. Four of the five already fail this way at 1e-6, where the gate passes.
  At D33's 4 representatives, rank-3 landings 4, 0 and 1 fail at 1e-6 and pass at ≥ 1e-5. Landing 2 passes at every
  atol.

### Regression over all committed compiled carries

**Correction, 2026-12-24:** this page calls the compiled plans "committed". That was wrong when it was written. Of the 264 plans only 9 were in the repository then; 255 were git-ignored.
All of them are committed since 2026-12-24 (`31e0c94c`, `19031bcd`, branch `g7-repro-guide`). The results did not change. See `docs/REPRODUCE.md` §7.3.

- 264 plan files → **1,133 carry ops → 47 distinct exact inputs.** The 47 inputs cover 5 edges.
- **1e-6 recomputation vs the records: 1,133/1,133 ops match (ok/fail, fail string, Qc).** For the 1,097 ops recorded
  as passing, the number of branches matches (1,097/1,097), and the recorded path equals `alts[branch]` with
  max |dq| = 0 (1,097/1,097).
- **1e-4 vs 1e-6: 44/44 passing inputs (1,097 ops) give an identical chosen joint path (max |dq| = 0) and an identical
  full result.** All 47/47 inputs give identical results, including the 3 inputs (36 ops) that fail on clearance at
  both atols.
- Limit of this check: every recorded carry input has an end-gate residual ≤ 9.87e-7 (max entry; at most 6.8e-5
  deg), so all 47 already pass the 1e-6 gate. This is a selection effect. A carry that failed the gate during a DFS
  compile was a memoised dead end and was never written to a plan. The regression therefore shows that loosening
  changes no carry that already passed. It cannot show that recompiled plans stay the same (see PROPOSAL).

### Rotation residuals of the 15 landing postures (FK vs the `n-y:y+z` grasp, nearest of roll / ROLL180)
| landing | max entry | Frobenius | angle (deg) | 1e-6 gate (both next carries) |
|---|---|---|---|---|
| rank3 #0 (D33 rep 1) | 1.25e-6 | 2.02e-6 | 8.2e-5 | fail |
| rank3 #1 (rep 2) | 1.06e-6 | 1.50e-6 | 6.1e-5 | fail |
| rank3 #2 (rep 3) | 5.48e-7 | 1.06e-6 | 4.3e-5 | pass |
| rank3 #3 | 1.25e-6 | 2.02e-6 | 8.2e-5 | fail |
| rank3 #4 (rep 0) | 1.43e-6 | 2.35e-6 | 9.5e-5 | fail |
| rank3 #5 | 6.22e-7 | 1.06e-6 | 4.3e-5 | pass |
| rank3 #6 | 1.25e-6 | 2.02e-6 | 8.2e-5 | fail |
| rank3 #7 | 7.53e-7 | 1.23e-6 | 5.0e-5 | pass |
| rank4 #0, #1, #3–#7 | 4.6e-7 – 7.3e-7 | 8.5e-7 – 1.24e-6 | 3.4e-5 – 5.0e-5 | pass |

The carry's end gate sees the same residual, because Qc is an exact signed permutation. All landing postures are
within 1e-4 deg of the grasp, about 100 times inside the IK's own 0.01-deg acceptance.

### Largest angle each atol admits (rtol 1e-5 included)
| atol | admitted angle, deg (min over axes – max over axes) | small-angle bound [atol, √3·atol] in deg |
|---|---|---|
| 1e-6 | 5.73e-5 – 9.92e-5 | 5.73e-5 – 9.92e-5 |
| 1e-5 | 5.73e-4 – 9.92e-4 | same |
| 1e-4 | 0.00573 – 0.00992 | same |
| 1e-3 | 0.0573 – 0.0992 | same (the carry's start check) |

A rotation error δ about a unit axis n changes only the entries where the target signed permutation is zero, by
δ·|n_i|. The rtol term therefore adds almost nothing, and the admitted angle lies between atol (axis on a coordinate
axis) and √3·atol (body-diagonal axis). **atol 1e-4 ≈ 0.006–0.010 deg, which is the IK's own acceptance (0.01 deg).**
The current 1e-6 admits ≤ 9.9e-5 deg. That is the same order as the IK's stopping tolerance (1e-6 rad = 5.7e-5 deg).
Since the carry IK targets `Qs @ FK(q0)`, the start residual carries into the end, and the result is close to a coin
flip.

## INFERENCE
- D33's "downstream MARGINAL" verdict for rank 3 (3 of 4 postures) is a gate-tolerance artefact. With any atol in
  [1e-5, 1e-3], 14/16 rank-3 downstream carries pass and the other 2 fail on clearance (`→ n+z:y-y`). This is the
  same failure rank 4 shows (3/14) at any tolerance.
- The `→ n+z:y-y` clearance failure from some `n-y:y+z` landings is a real posture-dependent limit. Tolerance does
  not affect it.

## PROPOSAL (not applied; needs the user's approval)
For a **G6 compiler version only**: in `Compiler.carry`, change the end-grasp match from `atol=1e-6` to `atol=1e-4`.
That is ≈ 0.0057–0.0099 deg, matching `RC.IK_ROT` = 0.01 deg, and 10× tighter than the carry's own start check
(1e-3 ≈ 0.057–0.099 deg). Introduce it as a named constant, e.g. `CARRY_END_ATOL = 1e-4`, recorded in each compiled
plan's meta.

Evidence: 1e-5 and above remove all 10 gate failures in the D33 rank-3 downstream set. Every carry that passed at 1e-6
stays bit-identical at 1e-4 (44/44 inputs, 1,097 ops).

Caveats and required follow-up:
1. `compile.py` produced the plans of the **running D10 pilot** (`results/compiled/pilot_d10/*.json`, already
   compiled). Do not edit `compile.py` in place while the pilot runs or while its frozen-path checks apply. Make the
   change in a new compiler version or file.
2. Identity per carry does not mean identity per plan. 87 of the 263 compiled plans under `results/compiled/*/` record
   DFS dead ends (`search.dead_ends > 0`), and 74 recorded an op on a branch > 0. Where a dead end came from the
   gate, a loosened compiler could take an earlier branch and produce a different plan. This includes the pilot
   plans, which have 0–15 dead ends each. The change therefore needs its own regression: recompile the batch and
   pilot sequences with the new version, compare them op by op with the committed plans, and report every plan that
   differs (not authorised here: full compiles).
3. A looser gate lets the rotation residual build up over chains of consecutive carries with no re-grasp. Each IK
   adds ≤ ~1e-6 rad, so even many carries stay far below 1e-4 deg. The start check (1e-3) already bounds this.
4. This is static kinematics. Whether a plan with a residual 1e-6 to 1e-4 behaves differently in simulation is not
   tested. A residual of this size (≤ 0.01 deg) is far below the D33/D35 grip deviations (about 1–2 mm).

## Files
| File | Content |
|---|---|
| `d38.py` | all phases (patched carry, downstream, admit, regress, report) |
| `results/downstream.json` | 15 landing postures (residuals), 30 cases × 4 atols, patched source, checks, counts |
| `results/admit_angles.json` | admitted angle per atol |
| `results/regress_cache.jsonl` | per distinct carry input: 1e-6 / 1e-4 outcomes, identity, gate residual, per-op reproduction |
| `results/regression.json` | regression summary (counts, by edge, failures) |
| `results/run_*.log`, `results/regress_run_*.json` | console logs, runtime / VmHWM |
