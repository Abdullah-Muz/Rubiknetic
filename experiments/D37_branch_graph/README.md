# D37 — branch-level graph for arm A (UNSCORED; offline; kinematics only) — INCOMPLETE

Written 2026-12-11. **Status: the graph build was stopped after 2 of ~50 history nodes. Claude Code's host
memory-pressure reaper killed it while the session was idle. Validation (step 2) and re-scoring (step 3) have NOT
been run. No results below are final.**

## Files

**Correction, 2026-12-24:** this page calls the compiled plans "committed". That was wrong when it was written. Of the 267 plans only 12 were in the repository then (9 of D28, 3 of D34); 255 were git-ignored.
All of them are committed since 2026-12-24 (`31e0c94c`, `19031bcd`, branch `g7-repro-guide`). The results did not change. See `docs/REPRODUCE.md` §7.3.

| File | Role |
|---|---|
| `common.py` | Read-only imports: D28 `compile.Compiler`, D33 `precheck` (walk, distinct), D30 `fastplan`. It also holds the history loader (all 267 committed compiled plans: D28 batch / batch_greedy / batch_dfs_nowrap_partial / dev / pilot_d10 / d22_tour, plus D34), the IK-branch classes (BRANCH_TOL 0.2 rad on raw joints, as `compile._branches`) and the carry end-grasp gate. |
| `build_graph.py` | Nodes are (A grasp, branch class). Seeds are every A posture in history, then the closure over every passing alternative of carries and transits. It calls D28's own `turn_x/turn_y`, `b_receive`, `carry` and `transit` once per (class representative, edge). It covers the 18 allowed edges plus D30 ranks 1-4. The build can resume: raw step results go to `results/step_cache.jsonl`. |
| `bgraph.py` | Replays `compile._dfs` on the graph (`emulate`) for three compiler variants: greedy (84e8dce), DFS without unwound candidates, and the current DFS with unwound candidates. It has three carry-gate modes: rep, path and none. |
| `validate.py` | Step level: every recorded op against the graph. Plan level: each emulated compile against the recorded outcome (36/100 greedy, 31/55 no-unwound, 100/100 current). **Not run yet.** |
| `rescore.py` | Takes the D30 t20 solutions (dev and held-out) for k = 0..4. For each it records the D30 cost and checks whether `planner.plan`'s plan is branch-feasible. It also runs a branch-aware layered Dijkstra over (state, class, landing posture) and re-ranks ranks 1-4. **Not run yet.** |
| `summ.py` | Prints the tables from the result files. |

## Established so far (`FACT`)
- History: 267 plans; 2,320 / 967 / 1,162 / 760 A postures at `n-x:y+y` / `n+y:y+z` / `n-y:y+z` / `n+z:y-y`,
  forming 15 / 16 / 9 / 10 history classes (50 in total).
- Step costs measured in the first two nodes: transit 84–92 s; turn_y about 6 s; carry about 0.5 s; b_receive and
  turn_x under 0.2 s. A full history expansion needs about 90 transits, about 2.5–3 h in one process. Peak RSS was
  563 MB.
- **D33's downstream "carry does not end at the plan's grasp" failure is a numerical-tolerance effect, not an IK
  branch effect.** `compile.carry` compares the carried FK rotation with the grasp rotation using `np.allclose`
  (atol 1e-6). The rank-3 landing postures that fail have a residual of 1.06e-6 to 1.43e-6; the passing ones have
  5.5e-7 and 7.4e-7. The IK stops when the rotation error falls below 1e-6 rad or after 400 iterations, and
  IK_ROT accepts up to 0.01°. Whether the next carry passes therefore depends on the exact posture's IK residual,
  not on its branch class. (Checked by FK on D33's `precheck.json` downstream postures.)
- Edge structure: each reorient world key has exactly one cube rotation Qc in the D30 state graph.

## To resume (needs the user's go-ahead; memory on the host was the stopping cause)
WSL, repo root, `OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 ~/.venvs/rubiknetic/bin/python -u
experiments/D37_branch_graph/build_graph.py --out experiments/D37_branch_graph/results/graph.json --budget-s 14400`.
The run reuses the cache, then runs `validate.py` and `rescore.py` (usage in their docstrings), then `summ.py`.
