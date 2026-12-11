# D29 — G6 solver and full-solve handoff feasibility (offline; UNSCORED; no MuJoCo)

Measurements behind `experiments/PHASE_6_G6_PLAN_DRAFT.md` §5.3 and §6 (draft, not approved). Solver:
`src/rubiknetic/cube_solve/solver.py` (two-phase; tests `tests/test_cube_logic_solver.py`). Written 2026-12-10.

| Script | What | Command (WSL, repo root, one process) | Output |
|---|---|---|---|
| `measure.py` | solution length and solve time, 3 settings, every solution checked with CubieCube and GeometricCube | `python experiments/D29_g6_solver_feasibility/measure.py 100 601000 OUT.json` | `results/measure_601000.json`, `results/measure.log` |
| `plan_solves.py` | D28 `planner.plan` (static kinematics only) on full solutions with the P-184 (1) allowed set (run edges + greedy ranks 1-4, 7, 8); first arg N, seed0, alternatives K, out, reproduction draws | `python experiments/D29_g6_solver_feasibility/plan_solves.py 50 602000 20 OUT.json 1000` | `results/plan_602000.json` |
| `summ.py` | summaries of both results | `python experiments/D29_g6_solver_feasibility/summ.py m` / `... p` | stdout |

`FACT` (results files): 100/100 solved and verified in every setting; mean length 23.14 (first), 21.76 (target 22),
20.20 (target 20, 30 s; 3 time-outs). The allowed set reproduces `coverage_x56_533000.json` (1000/1000, 14.572
handoffs). Full solutions: 50/50 plan; mean handoffs 57.6 (first), 54.5 (target 22), 50.1 (target 20).
`INFERENCE`: about 10-11.5 h per solve by the D28 wall model (`planner.WALL_S`), not a measured tour time.

Draws are symbolic only (no simulation): `random_scramble(30, 601000 + j)`, j < 100; `602000 + j`, j < 50; the
solver tests use 600000+ and 699000+. **Seed note:** under G4's draw rule (trial seed + 500000) these numbers equal
the draws of trial seeds 100000-102049 and 199000+ (inside G3's training range 100000-209999), and the facelet tests'
900000+ those of trial seeds 400000+. None of those trial seeds is assigned to any scored block; any future block
that uses them should avoid or disclose the overlap.
