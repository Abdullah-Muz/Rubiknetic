# D49 — G6 offline tooling: scramble/solve/plan pipeline, verdict, storage ledger, runner skeleton (2026-12-18/19)

**Status: UNSCORED. DRAFT PROPOSAL. Not in force.** Built on branch `g6-offline-tools` (from `main` `da155ab`) in
worktree `C:\dev\Rubiknetic_wt_g6_offline_tools`, following D48 decision D-5 a (build C2 + C4 + C5 + C11 offline,
nothing under frozen paths). **No MuJoCo simulation, compile or rendering was run.** No existing file was changed;
the decision log, master spec, validation plan and every frozen path are untouched. No PR2 (`pilot_r2`) file was
opened. Every number about G6 below is an estimate unless marked `FACT`.

**Labels:** `FACT` = code read / test result / committed record (source given); `INFERENCE` = reading or arithmetic
done here; `ASSUMPTION` = taken as true, not checked; `PROPOSAL` = for the user to decide.

## 1. What exists

| Component | Files | What it does (`FACT`: tested) |
|---|---|---|
| Cube helpers (new package) | `src/rubiknetic/g6/cube.py` | Uniform random-state sampler (the oracle has none); group inverse; two-model state records; **recolouring** (`Recolouring`: physically home, logically relabelled to X; colour-solved iff physical P = inverse(X); checked by the cubie model AND by a geometric sticker-paint model; the paint is built two independent ways, which agree) |
| Exact intervals | `src/rubiknetic/g6/stats.py` | Two-sided Clopper-Pearson, one-sided bounds, "clean solves needed"; checked against pure-Python bisection and the G4 `criteria.cp_upper` |
| C2 pipeline | `g6_pipeline.py` | draw rule → scramble (`random_moves` = `random_scramble(L_s, draw)`, or `uniform_state`) → solver (`cube_solve.solver.solve`, default target 20 / 30 s) → D28 `planner.plan` over the G4 allowed set (run edges + greedy ranks 1-4, 7, 8, tag `k8-x56`) → **plan spec** = the pre-compile half of a `compile_batch --keep` file (`meta`, `plan_cost`, `steps`, `unrun_edges`) + a `g6` block (scramble in both models, solver result, alternatives, recolouring, checks, op counts). `verify_plan_spec` re-derives everything (draw, scramble, both-model identity, plan turn steps, colour-solved, optional re-plan / re-solve). `attach_compile` merges a compile result (tested with recorded D10 ops and a fake compiler) |
| C5 verdict | `g6_verdict.py` | Per solve: G4 `criteria.integrity`, `thresholds_in_force`, `all_turns` (incl. per-turn physical state chain), `handoff_criteria` reused read-only by import; G6 tour checks (scramble from the draw rule, sequence, scramble ∘ solution = identity in both models, final state = inverse(X) and colour-solved by both models, ops/safe-stop/missed-detections/residual-end); `hidden_reset` (one H0, monotonic times, magnet counters). Per-op exposure/failure attribution (t0, A→B, B→A, carry, turn) with reasons from the G4 table. Solve-level k/N with exact intervals (D48 D-2 a); `adapt_g4_record` turns a G4 record into a G6 fixture |
| C11 ledger | `src/rubiknetic/g6/ledger.py`, `STORAGE_POLICY_PROPOSAL.md` | `build` / `verify` / `check-records` / `sha256sum`; never overwrites a ledger; refuses symlinks |
| C4 runner skeleton | `g6_runner.py` | G6 trial-list schema, dry-run validation (hashes, draw rule, scramble, plan spec re-verification, compiled-plan "scramble ∘ plan = identity" on the compiled turn ops in both models, seeds, duplicates, used draw ranges), per-solve budget estimate (sim s, wall h, peak RSS, disk), compute cap and memory gate. **No execution path** (`run` refuses) |
| Read-only loader | `d49_readonly.py` | Loads frozen `planner.py`, `criteria.py`, `run.py` from source with bytecode writing off (nothing written next to a frozen file; tested) |

Tests are next to the code (`experiments/D49_g6_offline/test_d49_*.py`); nothing in `tests/` was added or changed,
so the running pilot's tree and test set are unaffected.

## 2. How to run (WSL, worktree root)

```bash
export PYTHONPATH=$PWD/src OMP_NUM_THREADS=1
P=/home/fwdev/.venvs/rubiknetic/bin/python
$P -B -m pytest -p no:cacheprovider -o addopts="" experiments/D49_g6_offline          # 58 passed, 1 skipped, ~40 s
RUBIKNETIC_SLOW=1 $P -B -m pytest -p no:cacheprovider -o addopts="" experiments/D49_g6_offline -k slow   # opt-in
$P -B experiments/D49_g6_offline/g6_pipeline.py spec --seed S --kind uniform_state --offset O --out spec.json
$P -B experiments/D49_g6_offline/g6_pipeline.py verify spec.json
$P -B experiments/D49_g6_offline/g6_runner.py dry-run --trials trials.json
$P -B -m rubiknetic.g6.ledger build ARCHIVE --out ARRAY_LEDGER.json ; ... verify ARCHIVE --ledger ARRAY_LEDGER.json
```

## 3. Key results (`FACT`, from the tests)

- **D10 cross-check of the verdict.** On the six D10 records adapted as G6 fixtures, pass/fail equals G4
  `evaluate_record` (2 pass: s28145, s28146). The per-op attribution reproduces the D10 ledger of the G6 brief §1.3
  case A exactly: A→B 4/34, B→A 0/30, carry 2/22, turn 0/24, t0 0/6 = **6/116** (95 % upper bound 9.95 %, D48:
  9.9 %), with no unattributed phase. Solve level: 2/6, CP 95 % [4.3 %, 77.7 %].
- **Planner reproduction.** The pipeline's own allowed-set copy re-plans all six committed D10 plans with identical
  steps, cost and unrun edges.
- **Budget constants** recomputed from the D10 phases (sim s per executed op: A→B 15.05, B→A 25.36, carry 9.04, turn
  28.0, t0 0.5, plus 6.9 s pre-t0) give 1,880-1,980 simulated s for the D35 full-solve mix (D48: about 1,930 s),
  6.2-6.6 h quiet / 9.0-9.7 h busy.
- **Ledger.** A ledger built from the committed D10 arrays matches all 12 record-embedded `array_files` hashes.
- **Full-solve plans.** See §7 (probe of five uniform-state draws at target 20).

## 4. What each component does NOT yet do

- **C2:** no compile (D48 C3/S1; needs MuJoCo kinematics). `compile_spec` is written but **UNTESTED and never run**.
  The draw offset is a parameter, not a registered rule. Time-bounded solver results are not reproducible (recorded
  as `reproducible: false`); `solve_many` alternatives are time-bounded too. The uniform sampler's move sequence (for
  the geometric model and paint) is the inverse of a first solver solution, so for uniform draws the geometric
  identity check is not independent of the solver in the way it is for random-walk scrambles (group invariants
  still prove reachability).
- **C5:** the G6 record format is an `ASSUMPTION` (G4 record + `g6` block); no executor writes it. Synthetic
  fixtures are D10 records adapted (`scramble = inverse(six-move draw)`) and mutations of them; nothing has been
  tested on a ~100-op record. `hidden_reset` cannot detect a reset that rewinds and replays bit-identically. G5
  camera checks (G6 item 2) are not included. No G6 pass threshold exists (`status` is `REPORTED`/`INCOMPLETE`).
- **C11:** policy only; no archive exists; the G4 runner does not write the ledger.
- **C4:** **skeleton, untested against real simulation**: no worker, no executor hand-off, no resume, no STARTS/MANIFEST
  chain, no seed guard pass-through. Budget figures are D48's model with D10 per-op times (`ASSUMPTION`: constant
  over a solve). Compute cap and per-solve cap values are placeholders in the test config.

## 5. Findings for the user (contradictions / gaps; file:line)

1. **Short scrambles are not solved short at target 20** (`INFERENCE` from code + `FACT` test
   `test_finding_target20_does_not_shorten_short_scrambles`). D48 `G6_GROUNDWORK_2026-12-18.md:258` says a short
   scramble (L_s = 8-10) "is solved in at most L_s moves", and D-4 (`:290`) prices a 10-move stage at ≤ 50 ops. With
   the G6 draft's solver setting (target 20; `cube_solve/solver.py:357`, stops at the first solution ≤ target) a
   10-move scramble got a 20-move solution (≈ 98 ops). D-4's benefit needs `target_length = L_s` (tested: ≤ 10).
2. **No existing compile CLI accepts a G6 solution with the G4 allowed set.** `compile.py:653-660` builds `k`-greedy
   sets without rank exclusions (P-184 (1) excludes 5, 6); `compile_batch.py:62-65` compiles only
   `random_scramble(L, seed)` draws. S1 (D48 D-8) needs a new thin driver (`compile_spec`, unrun).
3. **G4 failure-reason table loses information for stopped tours.** Every online SAFE_STOP in a clean tour maps to
   `OTHER` because its first failing id is `5.1 ops-recorded` (`criteria.py:235-256`, `:493`); a carry loss maps to
   `HANDOFF_FAILURE` (`criteria.py:250`, "5.3 support"). D49 reports the per-op reason beside the G4-table reason.
4. **The G6 draft's used-draw list is incomplete:** D30 used 610000-610039 and 620000-620039
   (`D30_g6_edge_value/README.md:73-74`), not in `PHASE_6_G6_PLAN_DRAFT.md:266-273`. `g6_pipeline.KNOWN_USED_DRAW_RANGES`
   lists what D49 found (not a complete search).
5. Confirmed (no contradiction): D48's 6/116, 9.9 % and ≈ 1,930 simulated s are reproduced from records.

## 6. Decisions needed (numbered, `PROPOSAL`)

1. **Draw rule** for G6: offset and step (`DrawRule`; G6 draft Q7), and whether 600000-602999, 610000-620039 and
   880000-880999 (D49 tests) are recorded as used.
2. **Scramble kind:** `uniform_state` (new sampler, tested) vs `random_moves` L_s = 25-30 (G6 draft Q5).
3. **Solver setting per stage:** target 20 / 30 s for random states; `target_length = L_s` for a short-scramble stage
   (finding 1); a fixed node budget instead of a wall-clock timeout if bit-reproducible re-derivation is wanted.
4. **Compile-failure fallback order:** next `solve_many` alternative, or next replacement draw r (both supported in
   the spec; G4 D6 counts compile failures outside N).
5. **Failure-reason rule for G6:** keep the G4 table (stops → `OTHER`), or report the first failed op's reason
   (finding 3), and whether a carry drop should be `CUBIE_DETACHED` rather than `HANDOFF_FAILURE`.
6. **Pass threshold shape** (G6 draft Q11) — the verdict only reports k/N with intervals today.
7. **Storage policy** (`STORAGE_POLICY_PROPOSAL.md`): archive location, off-machine copy, LFS or not, retention.
8. **Recolouring wording** ("colour-solved", D48 D-3 a) in every G6 report — the verdict's `Recolouring.to_record()`
   carries it.

## 7. Full-solve plan probe (symbolic only; draws 880020-880024)

`FACT` (one run, 2026-12-18, shared host; `build_plan_spec(s, DrawRule("uniform_state", 880000), SolverSettings())`,
s = 20-24, i.e. target 20 / 30 s; static planner only; every spec passed `verify_plan_spec`; the same draws are the
opt-in slow test, which passed in 24.9 s):

| Draw | Moves | Timed out | Handoffs (A→B / B→A) | Reorients (carries) | Turns | Ops incl. t0 | Est. sim s | Est. wall h quiet / busy (`INFERENCE`) | Pipeline s |
|---|---|---|---|---|---|---|---|---|---|
| 880020 | 20 | no | 54 (27 / 27) | 21 | 20 | 96 | 1,848 | 6.13 / 9.01 | 3.2 |
| 880021 | 19 | no | 46 (23 / 23) | 18 | 19 | 84 | 1,632 | 5.41 / 7.95 | 0.7 |
| 880022 | 20 | no | 52 (26 / 26) | 22 | 20 | 95 | 1,817 | 6.03 / 8.85 | 3.1 |
| 880023 | 20 | no | 52 (26 / 26) | 19 | 20 | 92 | 1,790 | 5.94 / 8.72 | 2.0 |
| 880024 | 19 | no | 48 (24 / 24) | 21 | 19 | 89 | 1,699 | 5.64 / 8.28 | 8.7 |

`INFERENCE`: 84-96 ops per random-state solve, consistent with D48's 98.4-op planning value (D35 means over 80
scrambles; five draws here are a small sample). The probe script is a scratch file (not committed); the slow test
re-runs the same draws.

## 8. Frozen-file changes that will be needed later (list only; nothing changed)

- **C6 seed guard:** `seq_tour.py:90` `SEEDS_OK` and the assert at `seq_tour.py:279` admit only 29875-29899,
  28100-28199 and runner-passed scored seeds; G6 seeds need either the scored-seed path or a guard change (after G4
  sign-off).
- **C7 retry budget:** `seq_tour.py:121` `RETRY_MAX_TOUR = 3` (recorded in `online_rules`, `seq_tour.py:307`) and its
  copy in `criteria.py:116`, checked by `thresholds_in_force` (`criteria.py:549`) and `_retries`. A G6 budget change
  therefore also needs either a criteria change or a G6-own thresholds check (the D49 verdict currently inherits
  G4's 3).
- **Compile driver:** a G6 compile entry point (finding 2) — new file, not a frozen edit, but S1 must run it.
- **Executor record fields:** a `g6` block (scramble, solution, recolouring) written by the runner/executor; with
  recolouring nothing in the physics changes.
- **G4 runner:** not to be edited; a G6 runner would be a new module (this skeleton) importing it read-only.

## 9. Files

`d49_readonly.py`, `g6_pipeline.py`, `g6_verdict.py`, `g6_runner.py`, `STORAGE_POLICY_PROPOSAL.md`, this README,
`test_d49_cube.py`, `test_d49_stats.py`, `test_d49_pipeline.py`, `test_d49_verdict.py`, `test_d49_ledger.py`,
`test_d49_runner.py`, `test_d49_frozen_guard.py`; package `src/rubiknetic/g6/` (`__init__.py`, `cube.py`, `stats.py`,
`ledger.py`). Offline draws used by tests: 880000-880999 (`random_scramble` / sampler seeds; symbolic only).
