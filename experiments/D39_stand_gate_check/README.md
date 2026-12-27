# D39 — P-188 G-1 c carry stand gate: implementation check (UNSCORED)

P-188 G-1 c: the rank-8 carry (A `p97:n-x:y+y → n+y:y+z`) is excluded by a 10 mm carry-only, no-hull stand-clearance
gate in `Compiler.carry` (D35 `7528df2` §6). This folder checks the implementation on branch `g4-p188-gate`. It was
written while the D10 pilot ran from the main working tree. No simulation was run: no `mj_step`, no `seq_tour`, no
`compile_batch` pool. MuJoCo was used only for kinematics, one process at a time.

## The gate (`FACT`: what the code does)
- `experiments/D28_g4_planner/compile.py`:
  - `CARRY_STAND_GATE_MM = 10.0`.
  - `Compiler(stand_gate_mm=CARRY_STAND_GATE_MM)`; `None` gives the pre-P-188 compiler.
  - `Compiler.carry_stand_clear` measures the clearance with D35's method:
    - D33 `precheck.stand_sweep` runs in D33's `StandScene`, unchanged and imported on first use.
    - `carry_stand_clear_m` takes the minimum over both depths of min(A without hulls, B). This is D35
      `stand_clear.m_carry` plus `analyze` `robot_nh`.
  - `select_carry` makes the choice. A branch must pass `CARRY_MIN_CLEAR` and the step limit, then the gate.
  - When every branch that passes clearance fails the gate, the fail reason reads `no carry above CARRY_STAND_GATE_MM
    (robot-stand clearance, no hull: best branch X mm < 10.0 mm)`.
  - Each measured candidate records `stand_clear_no_hull_m` and `stand_per_depth`. The carry result records
    `stand_gate_mm`, and the compiled plan records `carry_stand_gate_mm`.
- **Carries only.** Transits, B receives and turns are not gated (`tests/test_d28_carry_stand_gate.py`).
- **Planner allowed set.** The compile DFS backtracks over A's IK branches, not over planner routes. A gated edge
  therefore has to leave the allowed set too, or every plan that uses it becomes a compile failure. This follows D35
  §6.1: P-184 (1) minus every allowed edge whose every compiled path fails the gate. That is rank 8, which gives
  `compile_batch --k 8 --exclude-ranks 5,6,8`.

## Results (`FACT`)
| Check | Script / output | Result | D35 |
|---|---|---|---|
| 1 | `check_gate.py` → `results/check_gate.json` | 264 plan files, 5,107 ops, 242 motions, **44 carry paths**; the gate function equals D35's value bit for bit on all 44. Edges failing on every path: **rank 8** (13/13, 0.865–1.226 mm) and excluded edge 6 (7/7, 1.203–1.232 mm). Other carries: 31.8 / 35.2 / 53.4 mm, 0 fail. Gated `Compiler.carry` on all **43 distinct carry inputs**: all rank-8 and edge-6 inputs fail with the gate reason. 0 of the 23 others fail, 0 change their chosen path and 0 change their alternatives. Ungated `Compiler.carry` reproduces the compiled path on 43/43. 310 s, VmHWM 659 MB | §2-3: same edges, same values |
| 2 | `plannable.py` → `results/plannable.json` | The set derived from check 1 equals P-184 (1) minus rank 8, which equals `allowed_set(8, (5,6,8))`. **1000/1000** six-move draws plannable; handoffs 14.572 → 17.262 (**+2.69**), reorients −0.655, +0.212 h, 732 costlier. s28146 / s28147 plan (18, 7) / (18, 4) with no rank 8, with D35's step lists | §4: identical |
| 3 | `compile_one.py --seed 528146`, `--seed 528147` → `results/compile_<seed>.json`, `results/compiled/` | Both compile with `fail` None. The `seq_tour` preconditions hold: every non-b_receive op has a chosen path and every b_receive is ok. Rank-8 steps: 2 → **0** and 1 → **0**. Plan cost (16, 8) → **(18, 7)** and (14, 5) → **(18, 4)**. The step lists equal D35's planner prediction. Every carry passes the gate: 528146 has 7 × `n-y:y+z → n-x:y+y` at 35.18 mm; 528147 has `n-x:y+y → n+z:y-y` at 53.41 mm and 3 × `n-y:y+z → n+z:y-y` at 31.81-31.85 mm. Search: 31 expansions / 0 dead ends, and 30 / 2. Each plan differs from the committed pilot plan from step 0 on. Wall 1079 s / 1206 s; peak RSS 617 / 627 MB | §4 (c): (18, 7), (18, 4) |

## Commands (WSL Ubuntu-24.04, `~/.venvs/rubiknetic/bin/python`, `OMP_NUM_THREADS=1`, `-B`, repo root, one process at a time, `free -g` ≥ 5 GB available first)
`python experiments/D39_stand_gate_check/check_gate.py`; `python experiments/D39_stand_gate_check/plannable.py`;
`python experiments/D39_stand_gate_check/compile_one.py --seed 528146` (then 528147). The git-ignored compiled
batches and `third_party_cad/` were symlinked from the main tree and read only.

## Limits

**Correction, 2026-12-24:** this page calls the compiled plans "committed". That was wrong when it was written. Of the 264 plans only 9 were in the repository then; 255 were git-ignored.
All of them are committed since 2026-12-24 (`31e0c94c`, `19031bcd`, branch `g7-repro-guide`). The results did not change. See `docs/REPRODUCE.md` §7.3.

These are static geometry checks on the committed compiled plans, as D35 did, with no dynamics. Postures the compiler
never reached are covered only when a future compile meets them, because the gate runs inside `Compiler.carry`.
