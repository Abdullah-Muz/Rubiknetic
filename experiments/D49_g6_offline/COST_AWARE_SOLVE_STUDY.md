# Robot-cost-aware solution choice: offline development study (P-205 (3))

**Status: DEVELOPMENT ONLY. UNSCORED. NOT IN FORCE.** Written 2026-12-20 on branch `g6-offline-tools`. P-205 (3)
(user decision 2026-12-19) approved a layer that picks, among near-shortest solutions, the one with the fewest
handoffs / regrasps. It stays development work until it is pre-registered. Nothing in the G6 runner, pipeline or
verdict calls this code, and it is not in `g6_integrity.CODE_FILES`. **No MuJoCo simulation, compile or rendering was
run.** Every robot cost below comes from the static planner alone. Whether every chosen plan would also compile
(collision-checked transits) is not known.

**Labels:** `FACT` means code read, a test result or the committed results file. `INFERENCE` means arithmetic or a
reading done here. `ASSUMPTION` means taken as true without a check. `PROPOSAL` means a choice for the user.

## 1. What was built (`FACT`)

| Part | File | What it does |
|---|---|---|
| Candidate pool | `src/rubiknetic/g6/candidates.py` | Starts from the first solution (the D49 stage solve). (a) Search: `solve_many` (the solver's public API; `cube_solve/solver.py` is not modified) carries on the two-phase search past the first solution and returns distinct solutions of length <= first + slack (default slack 2, at most 32, 20 s). (b) Commuting variants: the solver always writes opposite faces in one order (U before D, R before L, F before B). Every reordering of each run of same-axis moves is added (at most 64 per solution, 128 per pool). Every candidate is checked in both cube models (`stage_solve.verify_solution`: cubie model, and the geometric model applied from the scramble's move sequence). A candidate that fails the check is dropped and counted. |
| Cost model and choice | `cost_choice.py` | Plans every candidate with the D28 planner over the G4 round-2 allowed set (`g6_pipeline.Planner`, the same set the G6 specs use). Op counts follow what the compiler would emit: one op per plan step (turn; A->B and B->A handoff; carry = reorient), plus t0. The objective `ops` (default) minimises (ops incl. t0, handoffs, reorients). The objective `handoffs_regrasps` (the literal P-205 wording) minimises (handoffs + reorients, handoffs, ops). Ties are broken by fewer moves, then by the move string, so the choice is deterministic. An unplannable candidate is never chosen. |
| Tests | `test_d49_cost_choice.py` (11) | Commuting variants. A pool that is deterministic and verified in both models when no time bound is hit. Refusals. Tie-breaks. The two objectives. The success formula. The cost model on three committed S0 specs (it reproduces their plan cost, step counts and the runner's op counts). Never worse than the first solution. The CLI refuses draws outside 880000-880999. |

Implied solve success (`INFERENCE` under an `ASSUMPTION`): **P = (1 - p)^N**. N is the op count including t0. The
formula assumes independent op failures, one per-op failure probability p, and no retries. The two values of p are
2.0 % (PR2 interim, 3/150) and 3.38 % (PR2 + D10 pooled, 9/266), from `RELIABILITY_UPDATE_PR2_INTERIM.md`. The
tables give the mean of P over the scrambles, not P at the mean op count.

## 2. Draws and run (`FACT`)

The study used only D49 symbolic development draws, which sit in the registry row 880000-880999 ("D49 unit tests and
probes (symbolic only)"). It reused the starts of the `solver_length_probe.py` stages:

| Stage | Draws |
|---|---|
| L_s = 8 | 880100-880129 |
| L_s = 10 | 880200-880229 |
| L_s = 12 | 880300-880329 |
| Uniform state | 880400-880419 |

No G6 scored or held-out block and no G4 PR2 seed was used. The CLI refuses any draw outside 880000-880999.

The run was one single-threaded process in WSL on 2026-12-20, on a shared host. It took 4,498 s wall (1 h 15 min) at
115.6 MB peak RSS (`/usr/bin/time -v`). Results are in `results/cost_aware_solve_study_2026-12-20.json`, including
every candidate with its length, op counts, source and its verification in both models. Command:

```
python -B experiments/D49_g6_offline/cost_choice.py study --stage short:8:880100:30 --stage short:10:880200:30 \
    --stage short:12:880300:30 --stage uniform:880400:20 --out experiments/D49_g6_offline/results/cost_aware_solve_study_2026-12-20.json
```

## 3. Results (`FACT`, from the results file; objective `ops`, slack 2)

Means per scramble. Ops include t0; handoffs count both directions.

| Stage (n) | Solution | Moves | Ops (min-max) | Handoffs | Reorients | Implied success, p = 2.0 % | Implied success, p = 3.38 % |
|---|---|---|---|---|---|---|---|
| L_s = 8 (30) | first | 8.00 | 39.03 (32-46) | 22.80 | 7.23 | 45.5 % | 26.3 % |
| | cost-chosen | 8.00 | 37.27 (31-46) | 21.60 | 6.67 | 47.2 % | 27.9 % |
| L_s = 10 (30) | first | 10.00 | 50.43 (42-59) | 30.13 | 9.30 | 36.2 % | 17.8 % |
| | cost-chosen | 10.03 | 48.53 (41-57) | 28.53 | 8.97 | 37.6 % | 19.0 % |
| L_s = 12 (30) | first | 12.03 | 59.00 (48-67) | 35.20 | 10.77 | 30.5 % | 13.3 % |
| | cost-chosen | 12.07 | 56.03 (47-66) | 33.13 | 9.83 | 32.4 % | 14.8 % |
| uniform (20) | first | 20.10 | 99.35 (91-110) | 59.50 | 18.75 | 13.5 % | 3.4 % |
| | cost-chosen | 20.80 | 89.65 (76-97) | 52.00 | 15.85 | 16.4 % | 4.7 % |

| Stage | Scrambles improved | Ops saved, mean / max | Where the chosen solution came from | Pool size, mean (min) | Candidate search hit its time bound |
|---|---|---|---|---|---|
| L_s = 8 | 18 / 30 | 1.77 / 6 | variant 18, first 12 | 6.0 (1) | 4 / 30 |
| L_s = 10 | 17 / 30 | 1.90 / 7 | variant 17, search 1, first 12 | 6.4 (1) | 29 / 30 |
| L_s = 12 | 25 / 30 | 2.97 / 7 | variant 24, search 1, first 5 | 12.6 (1) | 25 / 30 |
| uniform | 17 / 20 | 9.70 / 28 | variant 15, search 2, first 3 | 109.2 (36; 9 pools hit the 128 cap) | 9 / 20 |

- No candidate failed the check in either cube model (0 rejected; `all_verified_both_models` true for every
  scramble). No candidate was unplannable.
- **Slack.** For uniform states, limiting the pool to first-length candidates gives 94.45 mean ops. Slack 1 gives
  90.60 and slack 2 gives 89.65. For short scrambles slack hardly matters: L_s = 10 gives 48.63 / 48.53 / 48.53 and
  L_s = 8 is the same at every slack.
- **Objectives.** The `handoffs_regrasps` objective picks the same solutions as `ops` for every short scramble. For
  uniform states it gives 89.75 mean ops (52.00 handoffs, 15.80 reorients, 20.95 moves).

## 4. Reading (`INFERENCE`)

1. **The cost-aware choice lowers the planned op count without making solutions longer in any way that matters.**
   - Short scrambles: about 2-3 ops fewer, 4-5 % of ops.
   - Random states: about 10 ops fewer, 9.8 %, at +0.7 moves on average.
   - At p = 2.0 % this raises implied success by 1.4-2 points for short scrambles and by 2.9 points for random states
     (13.5 % -> 16.4 %). At p = 3.38 % random-state success goes from 3.4 % to 4.7 %.
   - It does not change the P-205 conclusion that per-op reliability, not solution choice, sets the full-solve
     success rate. 80 % at about 90 ops still needs p <= 0.25 % per op.
2. **For short random-walk scrambles the extra choice comes almost entirely from commuting reorders, not from other
   solutions.**
   - With slack <= 1 the continued two-phase search found no second distinct solution for the L_s = 10 draws probed
     before the study. Its search space then contains every canonical sequence of that length (stage_solve
     `guarantee_note`), and those searches ran to completion.
   - With slack 2 the search mostly hits its 20 s bound: 29/30 at L_s = 10. So the short-stage pools are not
     bit-reproducible, although the variant part is.
   - A short-stage layer could drop the search and keep only the commuting variants. That would be fast and fully
     deterministic (`PROPOSAL`).
3. **For random states both sources matter.** Longer search solutions (+1 / +2 moves) were chosen for 2 of 20
   scrambles, and variants of the search solutions for most others. 9 pools hit the 128-candidate cap, so a larger
   pool might save a little more.
4. **Caveats.**
   - These are planner-only costs. A compiled plan can fail where the planner succeeded.
   - Equal per-op failure across op kinds is an `ASSUMPTION`: D10 had A->B 4/34 against turn 0/24.
   - Weighting handoffs more heavily would favour the `handoffs_regrasps` objective.
   - n = 20-30 per stage is small.
   - Short-stage results with time-bounded searches depend on host speed.

## 5. Proposals (for the user; nothing applied)

- **P-1.** If the layer is pre-registered, fix its rule: the source set (variants only for short stages; search +
  variants for random states), slack, caps, time bound or a node budget, objective, and tie-break. Fix it before any
  scored draw is seen, and record the chosen solution in the plan spec as authoritative, as `stage_solve` already
  does.
- **P-2.** Re-plan the chosen solutions through `g6_compile.py --dry-run`, then compile a small sample in S1, before
  claiming any op saving for executed tours.
- **P-3.** If the per-op failure rates by kind become reliable, weight the cost by kind instead of counting ops
  equally.
