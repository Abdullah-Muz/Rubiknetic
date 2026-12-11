# D30 — G6 edge value and solution choice for full solves (offline; planner only; UNSCORED)

Written 2026-12-10. Input for `experiments/PHASE_6_G6_PLAN_DRAFT.md` §6 / §8.1 (draft, not approved). Follows D29.
**No simulation was run.** There was no MuJoCo stepping and no `compile.py` / `compile_batch.py`. No existing file was
changed. Every run was a single process, run one at a time, with peak RSS ≤ 97 MB.

**All hours below are MODELLED wall time.** They come from D28's linear model `planner.WALL_S`: 375 s per handoff or
reorient and 470 s per turn. That model was calibrated on six-move tours run two in parallel. These are **not measured
tour times**. Plans use static kinematics only (D22 graph). A plan is not an executable tour (D28 README).

## 1. Questions
1. Which of the edges that have not been validated buy the most modelled time per full solve? Start from G4's
   allowed set: P-184 (1), which is the 12 run edges plus greedy ranks 1-4, 7 and 8 of
   `D28_g4_planner/results/coverage_coax_L6.json`, 18 edges in total. Does the ranking hold on scrambles it was not
   chosen on?
2. How much does choosing among solver solutions by planner cost buy, with the allowed set and with the top added
   edges?

**Excluded from the candidates:** greedy ranks 5 and 6.
- Edge 5 is `turn COAX-p97:n-y:y+z / COAX-c1:n+y:y+x, q=3`. P-183 D1 excluded it for core rotation (1.97° against
  the 2.0° limit).
- Edge 6 is `reorient A COAX-p97:n+y:y+z -> COAX-p97:n-x:y+y`. P-184 (1) excluded it for stand contact (4 of 6 runs).

There are 752 candidates: every other world edge of the coax graph (770 edges excluding 5 and 6), minus the 18
allowed edges. By kind: 475 reorients, 250 handoffs, 27 turns.

## 2. Method (`FACT`: what the code does)

| Script | What it does |
|---|---|
| `fastplan.py` | Re-implements the **cost** returned by D28 `planner.plan()`. It uses the same D22 graph, the same `edge_key`, and the same turn rule. The state graph (768 states) is enumerated once. The cost is computed layer by layer, as a multi-source Dijkstra for each move index. This gives the same shortest path as `plan()`'s single Dijkstra over (state, move index). |
| `crosscheck.py` | Checks `fastplan` against `planner.plan()` (see the next paragraph). |
| `gen_pools.py` | Builds a pool of solutions for each scramble. Every solution is verified with CubieCube **and** GeometricCube. Solver time is recorded for each call. The pool members: **first** = `solve(≤30, 30 s)`; **t22** = `solve(target 22, 10 s)`; **t20** = `solve(target 20, 30 s)`, which is option A and the baseline; **k20** = `solve_many(len(t22)+2, 20, 20 s)`, which is D29's option B; **short** = `solve_many(len(t20), 50, 20 s)`; **big** = `solve_many(len(t20)+2, 100, 30 s)`. |
| `common.py` | Policy evaluation. Within a policy's solution set, the solution with the least modelled hours wins. Ties go to fewer handoffs, then fewer moves, then the earlier solution. |
| `edge_value.py` | Greedy ranking of the candidate edges, with pair look-ahead (described below). |
| `evaluate.py` | Exact curves for k = 0..8 added edges, for 11 solution-choice policies, on dev and held-out. Also a ceiling (all edges except 5 and 6). |
| `summ.py` | Prints the tables below from `results/`. |

**Cross-check against `planner.plan()`.** The two implementations are identical on every case tested
(`results/crosscheck.json`, `all_equal: true`):
- The 1,000 six-move draws 533000-533999 with the allowed set give the same cost for every draw. The means are
  handoffs 14.572 and reorients 5.871, equal to `coverage_x56_533000.json`.
- All 300 costs recorded in D29's `plan_602000.json` match, including the unrestricted ones.
- 20 live comparisons on full solutions match.

`fastplan` takes about 3 ms per full solution with the allowed set, against 0.54 s for `planner.plan()`. With the
ceiling set it takes about 54 ms, against 2-3.6 s.

**Greedy ranking (`edge_value.py`).** The objective is the mean modelled hours on the 40 dev scrambles of the solution
chosen by a policy. Two policies were used:
- `t20`: the target-20 solution only.
- `pool_all`: the best of all solutions found for the scramble (about 76 per scramble).

Each greedy step does the following:
1. **Singles.** Every candidate whose source state is reachable under the current set is scored exactly. An edge
   that starts from an unreachable state cannot change any plan, so this pruning is exact.
   - For `pool_all`, each scramble is scored on a reduced pool. The pool contains the top 3 solutions under the
     current set, the top 3 under the ceiling set, and t20.
2. **Pairs (e1, e2).** e1 leaves the reachable set and e2 starts from e1's target. Pairs are screened on the first
   20 dev scrambles (12 for `pool_all`), with each scramble's current best solution held fixed. The top 10 pairs are
   then scored exactly.
3. **Choice.** If a pair saves more than twice the best single, both edges are added: the one with the larger single
   saving first. Otherwise the best single is added.

After every addition, the objective is recomputed exactly on the full pools. The ranking is chosen on dev only.
`evaluate.py` then applies it unchanged to the **disjoint held-out set**.

## 3. Commands (WSL Ubuntu-24.04, repo root, `~/.venvs/rubiknetic/bin/python`, `OMP_NUM_THREADS=1`, one at a time)

| Command | Output | Runtime |
|---|---|---|
| `python experiments/D30_g6_edge_value/crosscheck.py experiments/D30_g6_edge_value/results/crosscheck.json 10` | `results/crosscheck.json` | 185 s |
| `python experiments/D30_g6_edge_value/gen_pools.py 40 610000 experiments/D30_g6_edge_value/results/pools_dev_610000.json 50 20 100 30` | `results/pools_dev_610000.json` (`.log`) | 1,871 s |
| `python experiments/D30_g6_edge_value/gen_pools.py 40 620000 experiments/D30_g6_edge_value/results/pools_heldout_620000.json 50 20 100 30` | `results/pools_heldout_620000.json` (`.log`) | 1,863 s |
| `python experiments/D30_g6_edge_value/edge_value.py experiments/D30_g6_edge_value/results/pools_dev_610000.json t20 experiments/D30_g6_edge_value/results/ranking_t20.json 8 3 20 10` | `results/ranking_t20.json` (`.log`) | 1,768 s |
| `python experiments/D30_g6_edge_value/edge_value.py experiments/D30_g6_edge_value/results/pools_dev_610000.json pool_all experiments/D30_g6_edge_value/results/ranking_pool_all.json 8 3 12 10` | `results/ranking_pool_all.json` (`.log`) | 1,888 s |
| `python experiments/D30_g6_edge_value/evaluate.py experiments/D30_g6_edge_value/results/pools_dev_610000.json experiments/D30_g6_edge_value/results/pools_heldout_620000.json experiments/D30_g6_edge_value/results/evaluate.json experiments/D30_g6_edge_value/results/ranking_pool_all.json experiments/D30_g6_edge_value/results/ranking_t20.json` | `results/evaluate.json` (`.log`) | 754 s |
| `python experiments/D30_g6_edge_value/summ.py` | stdout (the tables below) | < 1 s |

Total about 8,330 s, roughly 2.3 h single process. A 73 s smoke test of `edge_value.py` (K = 2) was also run; its
output went to a scratch file outside the repository and is not part of the results.

## 4. Seeds
All draws are symbolic `random_scramble(30, seed)` draws. None is a simulation seed.
- Development: 610000-610039.
- Held-out: 620000-620039. The two sets are disjoint.
- The cross-check reuses the six-move draws 533000-533999 (offline planning only, as D29) and D29's recorded
  602000+ solutions.

**D29's seed caveat applies.** Under G4's draw rule (trial seed + 500000), 610000+ and 620000+ equal the draws of
trial seeds 110000-110039 and 120000-120039. Those trial seeds are inside G3's training range 100000-209999. A search
of `docs/` found no assignment of these numbers. Any future block that uses them should avoid or disclose the overlap.

## 5. Results (`FACT`; modelled hours)

### 5.1 Edge ranking (greedy on dev; mean modelled saving per solve)

**Ranking chosen for `pool_all` (the primary ranking).**

| Rank | Edge | Step | Dev, t20 (h) | Dev, best of all (h) | Held-out, t20 (h) | Held-out, best of all (h) |
|---|---|---|---|---|---|---|
| 0 | allowed set (18 edges) | – | 9.94 | 9.46 | 9.99 | 9.48 |
| 1 | handoff B `c1:n+x:y+y` → A `p97:n-x:y+y` | single | 8.82 (−1.12) | 8.52 (−0.94) | 8.89 (−1.10) | 8.56 (−0.92) |
| 2 | handoff A `p97:n-y:y+z` → B `c1:n+x:y+y` | single | 8.50 (−1.45) | 8.19 (−1.28) | 8.48 (−1.51) | 8.20 (−1.27) |
| 3 | reorient A `p97:n-x:y+y` → `p97:n-y:y+z` | single | 8.27 (−1.67) | 7.94 (−1.53) | 8.20 (−1.79) | 7.98 (−1.50) |
| 4 | reorient A `p97:n+y:y+z` → `p97:n-y:y+z` | single | 8.15 (−1.80) | 7.83 (−1.63) | 8.09 (−1.90) | 7.88 (−1.60) |
| 5 | handoff B `c1:n-y:y-z` → A `p97:n-x:y+y` | pair, 1st | 8.15 (−1.80) | 7.83 (−1.63) | 8.09 (−1.90) | 7.88 (−1.60) |
| 6 | reorient B `c1:n+x:y+y` → `c1:n-y:y-z` | pair, 2nd | 7.91 (−2.04) | 7.66 (−1.80) | 7.84 (−2.15) | 7.65 (−1.83) |
| 7 | handoff B `c1:n+z:y+x` → A `p97:n+y:y+z` | pair, 1st | 7.91 (−2.04) | 7.66 (−1.80) | 7.84 (−2.15) | 7.65 (−1.83) |
| 8 | reorient B `c1:n+x:y+y` → `c1:n+z:y+x` | pair, 2nd | 7.77 (−2.17) | 7.57 (−1.89) | 7.75 (−2.24) | 7.56 (−1.92) |
| ceiling | all 770 edges except 5, 6 | – | 7.46 (−2.48) | 7.29 (−2.17) | 7.46 (−2.53) | 7.27 (−2.21) |

- The gripper prefix is `COAX-` throughout. Numbers in brackets are the paired mean saving against k = 0.
- Per-scramble range at k = 3, held-out, t20: 0.73-2.50 h. Every scramble gained at every k ≥ 1 (min > 0, all
  four columns).

**Counts behind the hours, `pool_all` ranking, t20 policy.**

| | Dev handoffs | Dev reorients | Held-out handoffs | Held-out reorients |
|---|---|---|---|---|
| k = 0 | 49.85 | 20.50 | 50.70 | 20.20 |
| k = 3 | 41.00 | 13.28 | 40.65 | 13.10 |
| k = 4 | 39.65 | 13.45 | 39.55 | 13.12 |
| k = 8 | 39.65 | 9.88 | 39.55 | 9.80 |
| ceiling | 39.65 | 6.90 | 39.55 | 7.05 |

From k = 4 on, the handoff count equals the ceiling's. The remaining 0.3 h to the ceiling is reorients only.
- For comparison, D29's reference was the target-22 solution on the fully unrestricted graph, edges 5 and 6
  included. The same reference here gives 42.4 / 42.85 handoffs and 7.6 / 7.7 reorients on dev / held-out. D29
  reported 42.7 and 7.4.

**Ranking chosen for `t20` (robustness check).**
- Ranks 1-3 are identical to the `pool_all` ranking.
- The `pool_all` rank-4 reorient comes 6th.
- The rest are different B-arm reorient + handoff pairs: rank 4 handoff B `c1:n+y:y-z` → A `p97:n-x:y+y`; rank 5
  reorient B `c1:n+x:y+y` → `c1:n+y:y-z`; rank 7 handoff A `p97:n-x:y+y` → B `c1:n-y:y-z`; rank 8 reorient B
  `c1:n-y:y-z` → `c1:n+x:y+y`.
- At k = 8 both rankings give the same modelled hours within 0.02 h, on dev and on held-out: t20 7.76 vs 7.77 and
  7.75 vs 7.75; best of all 7.57 vs 7.57 and 7.58 vs 7.56.

**Near-ties.** In the greedy logs (`steps[].top_pairs`), from step 2 on, several different pairs score within
0.005-0.06 h of the best pair.
- Example: B reorients `c1:n+x:y+y` → `c1:n±y:y±z`, followed by a handoff back to A at `p97:n-x:y+y`.
- Ranks 5-8 are therefore one representative of a family of nearly equivalent choices, not a unique answer.

**No turn edge was ever useful as a single addition.** At step 1 the 131 reachable singles were 85 reorients and
46 handoffs. All 27 candidate turns are at holding grasps that the allowed set cannot reach.

### 5.2 Solution choice (mean over 40 scrambles; modelled hours; edge sets from the `pool_all` ranking)

| Policy | Solutions planned | Solver s, mean (max) | `planner.plan` s (`INFERENCE`: n × 0.54 s) | k = 0 h, dev / held-out | k = 0 handoffs, dev | k = 0 moves, dev | k = 3 h, dev / held-out | k = 8 h, dev / held-out | ceiling h, dev / held-out |
|---|---|---|---|---|---|---|---|---|---|
| first ≤ 30 | 1 | 0.2 (1.2) | 0.5 | 11.26 / 11.42 | 57.05 | 22.90 | 9.40 / 9.49 | 8.84 / 8.91 | 8.54 / 8.61 |
| t22 | 1 | 0.4 (2.3) | 0.5 | 10.63 / 10.80 | 53.40 | 21.50 | 8.81 / 8.92 | 8.31 / 8.39 | 8.02 / 8.10 |
| **(a) t20, shortest found (baseline)** | 1 | 4.5 (17.6) | 0.5 | **9.94 / 9.99** | 49.85 | 20.02 | **8.27 / 8.20** | 7.77 / 7.75 | 7.46 / 7.46 |
| (b) k20, D29 option B (best of 20, ≤ len(t22)+2) | 20 | 3.4 (8.3) | 10.8 | 10.08 / 10.24 | 50.65 | 21.40 | 8.45 / 8.48 | 8.08 / 8.09 | 7.77 / 7.78 |
| (b) k20 + t20 | 21 | 7.8 (22.7) | 11.3 | 9.80 / 9.86 | 49.15 | 20.43 | 8.22 / 8.15 | 7.75 / 7.72 | 7.45 / 7.42 |
| (c) short: best of `solve_many` at len(t20) | 3.7 | 21.1 (35.6) | 2.0 | 9.55 / 9.55 | 47.60 | 19.80 | 8.01 / 8.01 | 7.58 / 7.57 | 7.29 / 7.27 |
| (c) big, first 5 (≤ len(t20)+2) | 5 | 23.8 (39.3) | 2.7 | 10.07 / 10.12 | 50.65 | 20.98 | 8.44 / 8.44 | 8.02 / 7.96 | 7.73 / 7.66 |
| (c) big, first 20 | 19.3 | 23.8 (39.3) | 10.4 | 9.71 / 9.72 | 48.50 | 20.77 | 8.13 / 8.13 | 7.73 / 7.73 | 7.45 / 7.43 |
| (c) big, first 50 | 41.6 | 23.8 (39.3) | 22.5 | 9.57 / 9.52 | 47.85 | 20.48 | 8.03 / 8.02 | 7.64 / 7.61 | 7.36 / 7.30 |
| (c) big, all (≤ 100) | 62.3 | 23.8 (39.3) | 33.6 | 9.48 / 9.48 | 47.20 | 20.25 | 7.95 / 7.99 | 7.58 / 7.57 | 7.31 / 7.27 |
| (c) best of all solutions found | 75.8 | 43.9 (64.4) | 40.9 | **9.46 / 9.48** | 47.15 | 20.18 | **7.94 / 7.98** | 7.57 / 7.56 | 7.29 / 7.27 |

- **What the solver column counts.** It is the sum of the solver calls a policy needs: k20 needs t22 first, and short
  and big need t20 first. Held-out times are similar (`evaluate.json` `runtime`).
- **`planner.plan` column (`INFERENCE`).** These values were not measured per policy. They multiply the number of
  solutions by 0.54 s, the live mean in `crosscheck.json` with the allowed set. Measured `fastplan` time is about
  3 ms per solution, so even best-of-all takes about 0.2 s.
- **The short pool is small.** It has 3.7 solutions on dev and 3.3 on held-out: `solve_many` at the t20 length often
  runs out of phase-1 depth or time.

## 6. Interpretation (`INFERENCE`)
- **The edge set is the bigger lever. Three edges give most of what eight do.**
  - Ranks 1-3 save 1.7-1.8 h per solve with the t20 solution, and about 1.5 h with best-of-all. That is about 17 %
    of the modelled solve.
  - Held-out matches dev to within 0.12 h at every k, so the ranking does not look overfitted to the 40 dev
    scrambles.
  - Eight edges reach about 87-89 % of the ceiling saving with all 770 non-excluded edges (t20: 2.17 of 2.48 h on
    dev, 2.24 of 2.53 h on held-out).
  - After four edges, handoffs are at the ceiling. What remains is reorients, about 0.3 h.
- **Ranks 1-3 are reversals of edges that have already been executed.** (`FACT` for the key relations; whether a
  reversal behaves like the original is not established.)
  - Rank 1 reverses run handoff A `n-x:y+y` → B `c1:n+x:y+y`, the G2 start handoff. A already receives at
    `n-x:y+y` in run handoff B `c1:n+x:y+z` → A.
  - Rank 2 reverses run handoff B `c1:n+x:y+y` → A `n-y:y+z`. It mirrors run handoff A `n+y:y+z` → B `c1:n+x:y+y`.
  - Rank 3 reverses reorient A `n-y:y+z` → `n-x:y+y` (allowed; greedy rank 3, run in D28 3c).
  - The same world grasps and end poses are used. What changes is which arm approaches, closes and releases, and the
    reorient sweep direction. These parts need their own validation.
- **Rank 4 needs care.** It is reorient A `n+y:y+z` → `n-y:y+z` and is worth 0.10-0.12 h. It starts at the same
  grasp as excluded edge 6, which touched the stand. D22 does not check reorient paths (D28 planner docstring).
- **Ranks 5-8 are not robust.** They save another 0.26-0.38 h (k = 4 to 8, all four columns), but:
  - They all use **B-arm reorients**. None of the 12 run edges or 18 allowed edges is a B reorient, so this would be
    a new class of motion for D26.
  - They come from near-tied families, so the specific edges are not a robust choice.
- **Solution choice is the smaller lever, and it shrinks as edges are added.**
  - Best-of-all saves 0.48 / 0.51 h against t20 at k = 0, 0.33 / 0.22 h at k = 3, and 0.20 / 0.19 h at k = 8
    (dev / held-out).
  - The cheap short pool (about 3.5 alternatives at the t20 length) gets most of that: 0.39 / 0.44 h at k = 0 and
    0.26 / 0.19 h at k = 3.
  - D29's option B (k20) is *worse* than t20 here, as in D29, because those alternatives are longer.
  - The cost is a solver budget of about 20-65 s plus planning. That is small next to a tour of about 8-10 h.
- **What was not done: a product-space (planner-cost-aware) search, option C of §8.1.** The pools bound the gain only
  over the solutions that were found. Best-of-all already beats the best pool by little: big-all and short are within
  about 0.02-0.09 h of it. So a pool-based rerank looks close to saturated, but a search could find solutions
  outside the pools. The size of that gap is unknown.

## 7. `PROPOSAL` (for the user; nothing here is approved)
1. **Propose ranks 1-3 for simulation validation, in this order:**
   1. handoff B `COAX-c1:n+x:y+y` → A `COAX-p97:n-x:y+y`
   2. handoff A `COAX-p97:n-y:y+z` → B `COAX-c1:n+x:y+y`
   3. reorient A `COAX-p97:n-x:y+y` → `COAX-p97:n-y:y+z`

   **Why:**
   - They rank first in both rankings.
   - They give a held-out modelled saving of 1.79 h per solve with t20, or 1.50 h with best-of-all.
   - Each reverses an already-run or 3c-validated edge.
   - Rank 1 alone is worth about 1.1 h, so it is the single most valuable validation.

   The validation would be done in the D28 3c style, before any G6 use. The usual G4 gates and the user's seed
   assignment apply.
2. **Rank 4 is optional and should go after the first three.** It is reorient A `COAX-p97:n+y:y+z` →
   `COAX-p97:n-y:y+z`, worth +0.10-0.12 h. It should be proposed only together with an explicit stand-clearance
   check of the reorient path, because it shares its start grasp with excluded edge 6.
3. **Do not propose ranks 5-8 now.** They are B-arm reorients, a class of motion never run. They save +0.26-0.38 h
   and come from near-tied alternatives. Revisit them only if B reorients are shown to work for another reason.
4. **Solution choice for G6 (P-148 (b)):**
   - Take the best by planner cost over every solution found: first, t22, t20, k20, the short pool and the big pool.
   - If the solver budget must be small, use t20 plus the short pool.
   - Report it against the t20 baseline on the same draws (MS §9.1).
   - Skipping solutions whose compile fails (§4 of the draft) fits naturally with this.

## 8. Open questions
1. Whether reversed handoffs and reorients behave like their validated originals in simulation is untested. Points
   to check: contact, core rotation, stand clearance, and B's release at A's grasp.
2. The wall model is linear and was calibrated on six-move tours. Whether it holds over the roughly 70-90 operations
   of a full solve is untested (D29 `ASSUMPTION`). Relative savings depend less on this than absolute hours.
3. The planner minimises (handoffs, reorients) lexicographically (HCOST = 100). The wall model weighs both at 375 s.
   A plan that minimises handoffs + reorients could be cheaper in modelled time, but it would use more handoffs,
   which carry the main G4 failure risk. This was not evaluated.
4. **Limits of the greedy:**
   - Its look-ahead is limited to pairs, so a triple that only pays off together could be missed.
   - Pairs were screened on a subset of 20 dev scrambles (12 for `pool_all`), with solutions fixed.
   - The `pool_all` singles used reduced pools.

   The ceiling row bounds what any edge choice could add: at most about 0.3 h beyond k = 8.
5. Compile success and transit planning for the new edge combinations (D26) are not covered by a static plan.
6. Is a product-space search (option C) worth building, given that pool reranking is close to saturated on these
   pools?

## 9. Limitations
- 40 dev and 40 held-out scrambles.
- Static kinematics only: no dynamics, no reorient-path collision check, no compile.
- Modelled hours, not measured tour time.
- The fast planner is a re-implementation. It was checked equal to `planner.plan()` on 1,320 cases, but not proven
  equal for every possible input.
