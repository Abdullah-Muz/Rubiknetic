# D49 — G6 offline tooling: scramble/solve/plan pipeline, verdict, storage ledger, runner skeleton (2026-12-18/19)

**Status: UNSCORED. DRAFT PROPOSAL. Not in force.** Built on branch `g6-offline-tools` (from `main` `da155ab`) in
worktree `C:\dev\Rubiknetic_wt_g6_offline_tools`, following D48 decision D-5 a (build C2 + C4 + C5 + C11 offline,
nothing under frozen paths). **No MuJoCo simulation, compile or rendering was run.** No existing file was changed;
the decision log, master spec, validation plan and every frozen path are untouched. No PR2 (`pilot_r2`) file was
opened. Every number about G6 below is an estimate unless marked `FACT`.

**Labels:** `FACT` = code read / test result / committed record (source given); `INFERENCE` = reading or arithmetic
done here; `ASSUMPTION` = taken as true, not checked; `PROPOSAL` = for the user to decide.

## Contents

Start with **`STATUS.md`** (one page: what exists, how it is tested, what is untested against real simulation, what
runs after PR2 / after G4 sign-off). Sections 1-9 are the first session (test counts there are historical; the
current count is in `STATUS.md`).

| § | Topic | Main files |
|---|---|---|
| 1 | What exists (first session) | `src/rubiknetic/g6/`, `g6_pipeline.py`, `g6_verdict.py`, `g6_runner.py` |
| 2 | How to run | — |
| 3 | Key results (D10 cross-check, planner reproduction, budget constants) | tests |
| 4 | What each component does not do (first session) | — |
| 5 | Findings 1-5 for the user | — |
| 6 | Decisions (superseded by `G6_DECISION_BRIEF_DRAFT.md`) | — |
| 7 | Full-solve plan probe (D10 edge set) | — |
| 8 | Frozen-file changes needed later (C6, C7) | — |
| 9 | Files (first session) | — |
| 10 | Compile driver, stage solver, round-2 plan length, findings 3-4 | `g6_compile.py`, `stage_solve.py`, `solver_length_probe.py` |
| 11 | C4 runner execution path; C6 seed guard; C7 retry budget | `g6_exec.py`, `g6_fake_executor.py` |
| 12 | C13 throughput probe (prepared, not run) | `c13_probe.sh`, `c13_analyze.py`, `run_logged.sh` |
| 13 | C9 in-tour checkpoint (design note only) | `C9_CHECKPOINT_DESIGN.md` |
| 14 | Tests after the third session | — |
| 15 | Seed audit, recolouring adapter, S0 dry run, decision brief | `seed_audit.py`, `recolour.py`, `s0_dryrun.py`, `s0_dryrun/`, `G6_DECISION_BRIEF_DRAFT.md` |
| 16 | S1 compile launcher (prepared, not run) | `s1_compile.sh` |
| 17, 18 | G6 pre-registration draft v0 (not in force); §18 sixth session: launcher git-check fix, review of draft v0, open-decision map | `PHASE_6_G6_PREREGISTRATION_DRAFT_v0.md`, `REVIEW_DRAFT_v0.md` |
| 19-27 | §27 sixteenth session: the user's decisions P-204 (4) applied (G-29 scored lists only; one declared R10 re-attempt for pre-listed procedural causes; G-26 path disagreement stays INVALID); §26 fourteenth session: G6 under both G4 reason mappings (P-202 (2); `g4_reason_mode.py`, `test_d49_g4_reason_mapping.py`, `g4_reason_mapping_copy_check.sh`), P-202 clarifications; §25 thirteenth session: the user's decisions P-202 applied (`test_d49_futility.py`); §19 seventh session: review High findings fixed (run-level INVALID, no-record trials in N, record binding, skipped-draw rule), Medium fixes, §19.6 SEED-1 (G6 block moved to 52000-52999), §19.7 R2-2; §20 re-scorer, G6 reasons, D10 dry verdict; §21 R10 re-run tool, draft v1, one-pager; §22 review of draft v1 handled; §23 IR-11 record format, real-executor integration design; §24 docs-code consistency test, decision sheet, S1 pilot plan | `g6_integrity.py`, `g6_draws.py`, `g6_rescore.py`, `g6_combined.py`, `g6_reasons.py`, `g6_rerun.py`, `record_order.py`, `g6_adapter_contract.py`, `test_d49_docs_consistency.py`, `G6_DECISIONS_SHEET.md`, `S1_PILOT_PLAN.md` |

Other documents: `G6_PREREG_OUTLINE_DRAFT.md` (outline, Q-1..Q-21), `G6_DECISION_BRIEF_DRAFT.md` (G-1..G-33, the single decision list, id map §6),
`STORAGE_POLICY_PROPOSAL.md` (C11), `C9_CHECKPOINT_DESIGN.md`, `results/` (solver lengths, seed audit reports).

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
$P -B experiments/D49_g6_offline/g6_pipeline.py spec --seed S --kind uniform_state --offset O --out spec.json   # development only; G6 seeds are refused: s1p2_preflight.py specs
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
   `OTHER` because its first failing id is `5.1 ops-recorded` (`criteria.py:249-270`, `:507`); a carry loss maps to
   `HANDOFF_FAILURE` (`criteria.py:264`, "5.3 support"). D49 reports the per-op reason beside the G4-table reason.
4. **The G6 draft's used-draw list is incomplete:** D30 used 610000-610039 and 620000-620039
   (`D30_g6_edge_value/README.md:73-74`), not in `PHASE_6_G6_PLAN_DRAFT.md:268-275`. `g6_pipeline.KNOWN_USED_DRAW_RANGES`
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

- **C6 seed guard:** `seq_tour.py:93` `SEEDS_OK` and the assert at `seq_tour.py:284` admit only 29875-29899,
  28100-28199 and runner-passed scored seeds; G6 seeds need either the scored-seed path or a guard change (after G4
  sign-off).
- **C7 retry budget:** `seq_tour.py:126` `RETRY_MAX_TOUR = 3` (recorded in `online_rules`, `seq_tour.py:312`) and its
  copy in `criteria.py:117`, checked by `thresholds_in_force` (`criteria.py:566`) and `_retries`. A G6 budget change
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

## 10. Additions 2026-12-19 (second D49 session; UNSCORED; DRAFT)

No MuJoCo simulation, compile or rendering was run; no frozen path, main-tree file or `pilot_r2/run|logs` file was
touched. New: `g6_compile.py`, `src/rubiknetic/g6/stage_solve.py`, `solver_length_probe.py` (+ its result
`results/solver_lengths_2026-12-19.json`), `G6_PREREG_OUTLINE_DRAFT.md`, tests `test_d49_compile.py`,
`test_d49_stage_solve.py`. Changed: `g6_pipeline.py` (default planner = round-2 allowed set; `stage_policy` option;
re-plan with the spec's own allowed set; longer used-draw list), `test_d49_pipeline.py`, `test_d49_frozen_guard.py`
(also scans `experiments/*/*/run.py`; asserts the G4 compile files are frozen).

### 10.1 Finding 2 addressed: G6 compile driver `g6_compile.py` (**untested against a real compile**)

- `FACT` (code): loads the frozen `compile_batch.py` read-only (private name, bytecode off), calls its own `_init(8,
  [5, 6, 8])` (allowed set, graph, `Compiler()` with the default 10 mm stand gate; P1 0.2 rad and `MAX_EXPANSIONS`
  are module constants inside `compile`) and runs a line-for-line copy of `_one`/`_one_inner` with the move string
  supplied instead of `random_scramble(L, seed)`. Same `Pool(workers, initializer=_init)` model and summary layout.
  Plan file `seq_<draw>.json` = compile_batch layout + trailing `g6` provenance key; never overwritten. After the
  compile: pilot_r2 `check_plans.check_plan` gates G2-G5 (G1 replaced by "meta.moves = solution") and turn ops =
  solution. `--dry-run` plans with compile_batch's own allowed set (a stub compiler that raises if constructed) and
  prints ops, CPU and wall estimates (D48: 24.2-32.2 CPU-s per op). A real compile requires `--confirm-compile` and
  refuses while a G4 job (seq_tour / E9 run.py / compile_batch / run_pilot.sh) is in `/proc`.
- Equivalence, `FACT` (tests with a fake compiler): identical planner and compiler call arguments and records, and
  byte-identical plan files, against compile_batch's own `_one_inner` on the 12 PR2 draws and 2 scored-range draws;
  with the fake compiler returning the recorded compile output, the driver re-creates all 12 committed
  `results/compiled/pilot_r2/seq_5281xx.json` **byte for byte** and the committed summary records; allowed set =
  `compile_batch.allowed_set(8, [5,6,8])` = run edges + ranks 1-4, 7; `compile_batch.py` sha256 pinned
  (`d50f7def...`, main da155ab).
- **Untested** (needs MuJoCo): the real `Compiler` on a ~100-op plan (time, failure rate, whether 400 DFS expansions
  suffice), loading the real compile.py through the private loader, the fork-based Pool with that module, the real
  `run_compile` path (marked `pragma: no cover`), peak RSS.

### 10.2 Finding 1 addressed: stage-aware solve `rubiknetic.g6.stage_solve`

`policy_for_stage`: short random walk (L_s <= 12): target = L_s, max length 30, phase-1 bound >= L_s, attempts 120 s
then 600 s; random state: target 20, ladder (12, 30 s) -> (13, 60 s) -> (14, 120 s). Optional downward iterative
deepening (`minimise`) proves minimality when the search is exhausted without a time-out. Solver input is read from
the geometric model; every solution is checked in both models; `reproducible` = no attempt timed out.
`build_plan_spec(..., stage_policy=...)` uses it. `INFERENCE` (`guarantee_note`): with the phase-1 bound >= L_s and no
time-out a solution of <= L_s moves is always found.

`FACT` (`solver_length_probe.py`, 2026-12-19, 4,076 s single process, peak RSS 105 MB; result
`results/solver_lengths_2026-12-19.json`; all solutions verified in both models):

| Stage | Lengths | Target met | Fixed target 20 on the same draws (mean) |
|---|---|---|---|
| L_s = 8, 100 draws | all 8 (minimal: 100/100) | 100/100 | 13.8 (8-20) |
| L_s = 10, 100 draws | all 10 (minimal: 99/100) | 100/100 | 16.5 (10-20) |
| L_s = 12, 50 draws | 11: 1, 12: 48, 14: 1 | 49/50 (880312: best 14 after 720 s, timed out) | 17.6 (12-20) |
| uniform state, 40 draws | 17-21, mean 19.8 (20: 30, 21: 3) | 37/40 (25 at the first attempt) | — |

13/40 random states involved a timed-out ladder attempt (not bit-reproducible; the recorded solution is
authoritative). `PROPOSAL`: stage S with L_s <= 10.

### 10.3 New finding 5: the round-2 allowed set lengthens full-solve plans

`FACT` (static planner, 2026-12-19, uniform draws 880020-880024 at target 20, same solutions): with the G4 round-2 set
(rank 8 also out, P-188 G-1 c) the plans need **88-108 ops incl. t0, mean 100.2 (handoffs mean 60.0)**, against 84-96,
mean 91.2 (handoffs 50.4) with the D10 set used in §7. D48's planning value 98.4 ops is therefore about right for the
round-2 set, not conservative; at 100 ops, S = 80 % needs p <= 0.22 % per op. The §7 table above used the D10 set.

### 10.4 Findings 3 and 4

- Finding 3 (failure reason): a G6 rule is proposed in `G6_PREREG_OUTLINE_DRAFT.md` §5.2 (primary = first-failed-op
  reason with SAFE_STOPs labelled by their triggering rule; carry drop = `HANDOFF_FAILURE`/`carry_drop` or a new
  `CUBE_DROPPED` label; G4-table reason kept as secondary). Nothing in `criteria.py` changes.
- Finding 4 (seeds): `G6_PREREG_OUTLINE_DRAFT.md` §8 has a used-seed table (simulation seeds and offline draws) with
  its search method; it is not a completeness guarantee (a P-196-style audit is required). `KNOWN_USED_DRAW_RANGES`
  gained 10000-10999, 17000-17999, 29800-29809, 530320-530339 and 900000-900399. Candidate G6 block (`PROPOSAL`):
  trial seeds 34000-34999, draw = s + 700000 + 1000 r.

### 10.5 Tests

`$P -B -m pytest -p no:cacheprovider -o addopts="" experiments/D49_g6_offline` -> **84 passed, 1 skipped** (opt-in slow test), about 105 s (WSL,
`OMP_NUM_THREADS=1`, `PYTHONPATH=<worktree>/src`).

## 11. C4 runner execution path `g6_exec.py` (third D49 session, 2026-12-19; UNSCORED; DRAFT; **untested against real simulation**)

No MuJoCo simulation, compile or rendering was run; no frozen path, main-tree file or `pilot_r2/run|logs` file was
touched. New: `g6_exec.py` (runner), `g6_fake_executor.py` (TEST FAKE + D10-based fixture trials),
`test_d49_exec.py`. Changed: `g6_runner.py` (docstring and the `run` refusal now point to `g6_exec.py`).

### 11.1 What it does (`FACT`: code + tests with the fake executor)

- **Modelled on the G4 runner** (`E9_scored_g4/run.py`, loaded read-only; its file primitives and resume helpers are
  called unchanged: `write_trial_files`, `plan_resume` / `apply_resume`, `foreign_files`, `ledger_problems`,
  `ledger_hash_problems`, `starts_chain_problems`, `wait_for_memory`, `stop_workers` / `leftover_workers`,
  `exception_record`, void policy "fail"). Own: G6 config and trial checks (on top of `g6_runner.validate_trials`),
  MANIFEST (gate G6, D49 code SHA-256s, seed-guard record, per-trial estimates), `run_job` with a pre-tour preflight
  (plan SHA-256, retry budget), the record's `g6` block, compute cap, per-trial memory threshold, `run_verdict`.
- **Record** = executor record + G4-style runner metadata + `g6` block (`d49-g6-record-block-v1`: draw rule, trial
  seed, scramble in both models, solution, recolouring, solver summary, plan spec / plan SHA-256s, seed guard,
  retry budget (config vs record), estimate, per-solve wall-cap flag). C5 (`g6_verdict.evaluate_solve`) reads it
  unchanged.
- **Kill-and-resume at trial granularity** (tested): a kill after a record is linked but before its ledger line, a
  MemoryError mid-tour, and a load error are each followed by a resume that reconciles / moves / re-runs exactly as
  the G4 runner; refused resumes (changed config, changed D49 code, tampered record, foreign file, dirty frozen paths,
  low memory, `MAX_STARTS` = 6) use no start.
- **Compute cap** (`config.compute_cap_h`): used = summed `wall_s` of the run's records (lower bound) + in-flight and
  next-trial busy-host estimates; above the cap no further trial starts (`STOP-AND-REPORT`, exit 4), and a later start
  is refused before a STARTS line is written. `PROPOSAL`: G4 only logs the line and leaves the stop to the operator.
- **Memory gate:** per trial, threshold = max(`min_free_mem_gb`, peak-RSS estimate (D48 high slope) + remaining growth
  of in-flight trials + 2.0 GB floor), through G4's wait / MEMWAIT / interrupt rule; the dry run's static gate
  (`workers` × max peak + floor ≤ `min_free_mem_gb`) still applies.
- **`--dry-run`** prints per-trial ops, simulated s, wall h, peak RSS, memory threshold, totals, seed-guard mode and a
  resume preview of an existing folder. A real start is refused (`REAL_EXECUTION_ENABLED = False`); `scored` is
  refused (`G6_FROZEN = False`). `verdict --out DIR` runs C5 over a run folder after integrity checks.

### 11.2 C6 seed guard and C7 retry budget (`PROPOSAL`; G4 sign-off needed before real use)

- `seed_guard = "dev"`: trial seeds must lie in `seq_tour.SEEDS_OK`; `scored_seeds=None`. Usable without any
  reinterpretation; G6 uses none of 28151-28199 (reserved for G4 PR2/PR3 and the G4 reserve; G4 round-3 proposal rev 2 on P-208), refused under every mode by `G4_RESERVED_SEEDS` (2026-12-20).
- `seed_guard = "runner_seeds"`: the manifest's trial seeds are passed to `seq_tour.scored_tour(scored_seeds=...)`,
  and the runner sets `E9_SCORED_G4_RESULTS=<G6 results folder>` in its own process tree (seq_tour admits scored seeds
  only with that marker). No frozen edit, but it reuses the P-185 G4 scored-seed path for non-G4 seeds. The G4
  runner's leftover-worker scan matches its own folder only.
- **Entry point (`FACT`, code):** `scored_tour` calls `run(seed, hold, plan_path)` with the default `stop_after`, so a
  G6 trial always runs the whole plan; `run`'s `stop_after` cannot be reached through `scored_tour`. The G6 outline's
  S2 (partial solve, first ~12 ops) therefore needs the `seq_tour.py` command line with a dev seed, or a frozen change.
- **C7:** `config.retry_max_tour` must equal the frozen `RETRY_MAX_TOUR = 3`; the worker checks the executor's value
  before each tour (a mismatch is a load error, never a record). Copies of `SEEDS_OK`, `RUNNER_ENV` and
  `RETRY_MAX_TOUR` are checked against `seq_tour.py` / `criteria.py` by a static parse.

### 11.3 Untested (needs simulation or a decision)

The real adapter `SeqTourG6Executor` (never run), real record contents and sizes at solve length, the per-solve wall
cap inside a tour (only flagged after the tour; a watchdog that terminates the worker is a `PROPOSAL`), artifact
hashing (`artifacts()` spawns the executor to list its files; tests pass `arts` explicitly), `environment()` (imports
MuJoCo; tests pass a dict), behaviour under a real out-of-memory kill of a worker.

### 11.4 Tests

`test_d49_exec.py`: 12 tests (static copies vs frozen source; fixture validation with re-planning; end-to-end with
kill + two resumes and the C5 verdict: 2/6 pass = the D10 outcome, harness record `OTHER`, s28149 replayed after the
interruption; C11 array ledger agrees with every record; void start; load error, changed plan, wrong retry budget;
resume refusals and `MAX_STARTS`; trial-list refusals; `runner_seeds` guard path with seeds outside `SEEDS_OK`;
compute cap; memory threshold and wait; spawned two-worker pool; CLI).

## 12. C13 parallel throughput probe — PREPARED, NOT RUN (D48 D-1; UNSCORED)

Files: `c13_probe.sh` (launcher), `run_logged.sh` (unchanged copy of `tools/run_logged.sh` from branch
`g4-launcher-fix` at `a9b09ef`; a test compares it with the original), `c13_analyze.py` (log → D48 §1.3 table),
`test_d49_c13_probe.py` (8 tests: synthetic logs incl. a pessimistic curve, failed / missing tours, parser notes, CLI;
the launcher end to end in its fake-tour mode with a CPU-burning Python stub; refusals; the run_logged copy).
**The probe has never run; nothing in this section is a measurement.**

### 12.1 What it would do (`FACT`: code; durations are `INFERENCE`)

- Levels c = 1, 2, 4, then 8 only if MemAvailable ≥ 11 GB (11,264 MB) at that level's start; any level is skipped if
  MemAvailable < c × 800 MB + 2,048 MB. Each level starts c **identical** tours of the frozen executor's command line
  (`seq_tour.py --seed 28145 --hold c1 --plan .../pilot_d10/seq_528145.json`, its own `SEEDS_OK` guard, no runner, no
  scored path, thread variables pinned to 1) and waits for all of them before the next level.
- Every 60 s: per tour process VmRSS, VmHWM, CPU ticks; load average; MemAvailable (`SAMPLE` lines). Tours are found
  by a probe-specific environment marker; each tour's output goes through `run_logged` into its own `tour.log`.
- `c13_analyze.py OUTDIR` gives per level: per-tour RTF (sim_time_s / wall_s from the tour JSON), aggregate RTF
  (summed simulated s / level span), speed-up vs c = 1 next to D48's pessimistic / middle / optimistic values, per-tour
  slowdown, peak VmHWM, RSS slope per simulated s, min MemAvailable, mean load, a per-minute RTF estimate from CPU
  share (`INFERENCE`: constant simulated s per CPU s), the nearest D48 scenario, the D-1 rule (< 1.5× at c = 2 → stay at
  c = 1) and machine-days for 30 / 100 full solves at 1,930 simulated s each.
- Why seed 28145 with the D10 plan: a committed plan whose D10 tour completed every op (500.6 simulated s); re-using a
  spent development seed for a throughput-only run consumes no fresh seed. Outcomes are not used. With today's main
  (C2c, P1/P2/P4) the tour may differ from D10; identical tours stay identical to each other (deterministic), which is
  what the contention measurement needs.
- Duration (`INFERENCE` from D48 §1.3 at RTF 0.084 alone): c = 1 ≈ 1.7 h; c = 2 ≈ 1.8-2.7 h; c = 4 ≈ 1.9-4.7 h;
  c = 8 ≈ 3.2-8.8 h (optimistic-pessimistic) → about 9-18 h, one machine-day. `PROBE_STOP_AFTER=K` shortens every
  tour (stop before handoff K+1) if the day is short. Disk: about 25 MB of arrays per tour, about 0.4 GB for 15 tours
  (keep outside git; commit `probe.log`, the tour JSONs and the analysis).

### 12.2 When it may run (`PROPOSAL`; all must hold)

1. PR2 (G4 round-2 pilot) has finished and its report / RCA is written (D48 D-1 a), and no other G4 / G6 job runs
   (the launcher refuses while `seq_tour.py`, the E9 runner, `compile_batch`, `run_pilot.sh`, `g6_compile.py` or
   `g6_exec.py` is in `/proc`).
2. The user approves the day (one machine-day; the other project's load is logged, not controlled) and the commit to
   measure (a clean checkout; the launcher refuses uncommitted changes under the executor's paths and logs the commit).
3. If the PR2 RCA changes the controller, the probe runs on the changed commit (throughput depends on the code).

Command (WSL, repository root): `bash experiments/D49_g6_offline/c13_probe.sh --confirm-probe <OUTDIR outside git>`,
preferably inside `tools/run_logged.sh`-style logging or `nohup`; then `python experiments/D49_g6_offline/c13_analyze.py
<OUTDIR> --json probe.json --md probe.md`.

## 13. C9 in-tour checkpoint / resume — design note only

`C9_CHECKPOINT_DESIGN.md`: where the executor's state lives (only the physics is covered by `mj_getState`; controller,
monitor samples, A7d / carry-rule state, magnet and step counters, three NumPy generators and the op-loop closures of
`seq_tour.run` are Python objects), a bitwise resumed-vs-uninterrupted proof with negative controls, the hidden-reset
disclosure rules, a cost estimate (≈ 7-12 working days + 2-3 machine-days, including a G4-frozen controller change)
and the recommendation (`PROPOSAL`, = D48 D-6 a): not for the first G6 stages; count interruptions; reconsider at
≥ 1 per 10 solves. Nothing was built or run.

## 14. Tests after the third session

`PYTHONPATH=<worktree>/src OMP_NUM_THREADS=1 $P -B -m pytest -q -p no:cacheprovider -o addopts="" experiments/D49_g6_offline`
→ **104 passed, 1 skipped** (the opt-in slow test), about 135 s in WSL (84 before + 12 `test_d49_exec.py` + 8
`test_d49_c13_probe.py`). `G6_PREREG_OUTLINE_DRAFT.md` now references the runner, the probe and the C9 note and lists
new decisions Q-16 to Q-21.

## 15. Fourth session, 2026-12-19 (G6 offline backlog 1-4; UNSCORED; DRAFT)

No MuJoCo simulation, compile or rendering was run; no frozen path, main-tree file or `pilot_r2/run|logs` file was
touched (the audit tool refuses to enter `logs/` and `pilot_r2/run/`; PR2 counts as used from its committed
`trials.json`). Git was used read-only for the branch scan (`git ls-tree`, `git cat-file --batch`).

### 15.1 Seed / draw usage audit `seed_audit.py` (backlog 1)

- **What it does (`FACT`, code + `test_d49_seed_audit.py`, 13 tests):** reproduces the P-196 audit method
  (`pilot_r2/README.md` "Seed audit") as a tool. `inventory`: every file of a checkout (names; text < 3 MB by content),
  extracting seed / draw mentions with file:line from plan names `seq_<draw>.json`, record names (`*_s<seed>.*`,
  `trace_<seed>_*`, `ep_<seed>.json`), JSON seed / draw keys and `tid` strings (a plain `"seed"` key in an offline
  result is ambiguous and matched against both columns), LEDGER / STARTS lines, keyword-line ranges and `range(a, b)`
  in text and code, DECISION_LOG rows (with their P-id) and draw offsets; each mention is classified against the
  hand-read `REGISTRY` (status used / approved-unused / reserved, use, source), and strong evidence outside it is
  listed as UNREGISTERED. `check`: an exhaustive whole-number token scan for one block (seeds and every draw image
  r ≤ rmax) over the worktree, every local branch (deduplicated blobs) and other checkouts' file names; D49's own
  proposal text is listed separately. `free`: aligned free blocks in a window.
- **Shared namespace (`FACT`, code):** seeds and draws are both `default_rng(int)` seeds, so every check compares a
  number with both columns (`G6_PREREG_OUTLINE_DRAFT.md` §8).
- **Run 2026-12-19 (`FACT`):** inventory of this worktree (9,996 files, 5,911 read, 103 s): **no unregistered strong
  evidence** after the registry gained D7 4300-4499, D8 5100-5299, the G1-era blanket 10000-21003 (G3 pre-reg),
  G2-B1c 31000-31999 (reserved), the G2-4 +500000 streams 529000-530999, G3 blocks split by status, D24 streams as
  used, and D49's fake test seeds 428145-428150. Report: `results/seed_audit_inventory_2026-12-19.md`.
- **Proposed G6 block (`PROPOSAL`; withdrawn 2026-12-19, it contains the G5 development seeds 34700-34739: §19.6, now 52000-52999):** trial seeds **34000-34999**, draw = s + 700000 + 1000 r → **734000-739999**;
  sub-blocks 34000-34099 dev, 34100-34199 pilot, 34200-34999 registered. `check` (`results/seed_audit_checks_2026-12-19.json`):
  **no use** in the worktree, 32 branches (6,199 blobs) and 31 other checkouts (293,701 file names); hits read by hand
  are G3 SAC `timesteps` values and the proposal text itself. The first run (before hex substrings were excluded)
  had 105 + 99 hits, almost all SHA-256 fragments; `BLOCK_TOKEN` now skips them (tested).
- **Caveat (C6):** the block lies outside `SEEDS_OK`; the first preparation runs need either spent dev seeds
  28100-28150 re-used with new plans, or G4 sign-off + `runner_seeds` (the former option 28163-28199 is withdrawn, 2026-12-20: G6 uses none of 28151-28199, reserved for G4 PR2/PR3 and the G4 reserve; §32).
  `g6_pipeline.KNOWN_USED_DRAW_RANGES` is now derived from the registry (it contains the
  old 16-row list; tested).
- **Outline:** §8 now renders the registry (8.1 seeds, 8.2 draws / streams) and 8.3 the free blocks, the proposal,
  the sub-blocks and the caveat; Q-8 and Q-16 updated.
- **Limits:** `.npz` / `.gz` contents and files > 3 MB are read by name only; machines other than this one and
  `Rubiknetic_private_handoff` were not scanned; G3 pilot branches' records were not opened (their seeds lie in
  reserved G3 blocks). Not a completeness guarantee; re-run `check` at any freeze.

### 15.2 Recolouring adapter `rubiknetic.g6.recolour` (backlog 2; D48 D-3 a)

- **What it does (`FACT`, code + `test_d49_recolour.py`, 7 tests):** given an executor record (the cube physically
  home at t0) and a registered scramble X, maps the oracle's physical states (`t0_observed_state`, per-turn
  `move.observed_state`, `final_observed_state`) to the logical state L = X * P and decides "colour-solved for X"
  (L = identity, i.e. P = X⁻¹) by three separately written paths: the cubie model, `cube_solve.facelets` (one colour per
  face of L) and the geometric sticker model (physical `GeometricCube` rebuilt from the observed moves, which must equal
  the oracle's final state, carrying X's paint). Status `COLOUR_SOLVED` / `NOT_COLOUR_SOLVED` / `START_NOT_HOME` /
  `NOT_CHECKABLE` / `PATHS_DISAGREE`; per-turn and final logical distance (misplaced / twisted corners, misplaced /
  flipped edges) as the progress measure of a failed solve.
- **Verdict hook:** `g6_verdict.colour_block` (X from the record's `g6` block, or from the trial entry if the record
  has none) runs on every solve; each result carries `colour` (summary), `PATHS_DISAGREE` adds a `5.4 final-state`
  failure, and `aggregate` reports `recolouring` (claim term, method sentence, colour-solved count, status counts,
  and any PASS that is not colour-solved — none possible by construction, tested). `g6_exec.CODE_FILES` now hashes
  `recolour.py` and `seed_audit.py`.
- **Tests (`FACT`):** synthetic records (12 short scrambles: colour-solved by all three paths, distance 0 only at the
  last turn; truncated one turn early: not colour-solved, paths agree; a uniform random state with and without its
  move sequence; a wrong X; start not home; missing final state; missing observed move; an oracle final inconsistent
  with the observed moves → `PATHS_DISAGREE`). **D10 records** read as solves of X = S⁻¹: s28145 and s28146
  `COLOUR_SOLVED` (final distance 0); s28147, s28148, s28149, s28150 `NOT_COLOUR_SOLVED` with 8, 16, 13, 19 pieces
  wrong at the end (5, 2, 4, 1 of 6 turns executed) — the same 2/6 as the D10 G4 outcome; any unrelated X is never
  colour-solved; the adapted D10 fixtures through `evaluate_solve`: every PASS is colour-solved.
- **What a report must say (`PROPOSAL`, outline §2.2, Q-13, decision brief G-1):** `REPORT_WORDING` in
  `src/rubiknetic/g6/recolour.py` — claim term "colour-solved (recoloured start)"; the method sentence; what it shows
  (every turn, handoff and regrasp of X's solution executed through contact; final permutation P = X⁻¹); what it does
  not show (not a physically scrambled assembly; physical pieces end at X⁻¹, not home; no perception unless G5 is
  reported; identical simulated pieces are an `ASSUMPTION` to disclose); forbidden phrases; per-result fields (X,
  draw rule and draw, solution, P, X * P, the three path results, `physical_start_home`).

### 15.3 S0 offline dry run `s0_dryrun.py` → `s0_dryrun/` (backlog 3; planner only)

- **What ran (`FACT`, 2026-12-19, WSL, one process, 35 s wall, peak RSS 116 MB):** 10 stage-S plan specs (L_s = 10,
  `policy_for_stage("random_moves", 10)`, D28 planner over the G4 round-2 set `k8-x568-sg10`) for synthetic trial
  seeds 38000-38009, draw = s + 900000 → **draws 938000-938009, registered in `seed_audit.REGISTRY` as "offline
  planning only"** (the scrambles have been seen; never G6 trial seeds or draws); every spec re-verified
  (`verify_plan_spec`, re-plan). Then, without MuJoCo: `g6_compile.py --dry-run` (CLI output
  `s0_dryrun/compile_dryrun_cli.txt`; stub compiler; compile_batch SHA-256 = pinned), `g6_runner.py dry-run` on
  `s0_dryrun/trials_uncompiled.json` (ok, no problems; 10 warnings = the S0 registry rows), and the `g6_exec` dry run
  (`load_g6_trials` + `dry_run_report`) on the same trials with **SYNTHETIC** compiled plans (one op per step,
  scratch folder, not committed; the runner refuses uncompiled trials). Committed: `specs/spec_9380xx.json` (10),
  `summary.json`, `trials_uncompiled.json`, `compile_dryrun_cli.txt`; test `test_d49_s0.py` (4 tests).
- **Numbers (`FACT` = planner output; everything else `INFERENCE` from the D48 / D10 budget model):**

| Quantity | Per solve (10 draws) | Total |
|---|---|---|
| Solution length (stage solver) | 10 moves each, all `TARGET_MET`, all reproducible (no time-out) | — |
| Ops incl. t0 (`FACT`) | 46-55, mean 49.0 (handoffs 26-32, mean 29.0; carries 7-12, mean 9.0; turns 10) | 490 |
| Compile estimate (24.2-32.2 CPU-s per op) | 18.1-29.0 CPU-min | 3.23-4.29 CPU-h; 1.26-1.68 h wall on 3 workers; ≈ 2.0 GB RSS |
| Simulated time | 894-1,042 s (mean 955) | 9,547 s |
| Tour wall, one process (RTF 0.0837 quiet / 0.057 busy) | 2.97-3.46 h quiet / 4.36-5.08 h busy (mean 3.17 / 4.65) | 31.7 h quiet / 46.5 h busy at c = 1 |
| Peak RSS (513 MiB + 0.27 / 0.50 MiB per sim s) | 754-794 / 960-1,034 MiB | — |
| Disk (47 KB per sim s) | 42-49 MB | ≈ 455 MB |
| Memory gate | per-trial threshold 4.0 GB (= `min_free_mem_gb`; computed need 1.01 GB + 2.0 GB floor = 3.0 GB); static gate 1 × 1,034 MiB + 2.0 GB = 3.0 GB ≤ 4.0 GB: passes | — |

- `INFERENCE`: stage S ≈ 49 ops matches D48's 4.87 ops per move + 1 (≈ 50) and is about half of a stage-R solve
  (≈ 100 ops with the round-2 set, §10.3); 10 stage-S attempts to completion fit a 60 machine-h S3 cap at c = 1 on a
  busy host (46.5 h), with no margin for a second round. The S1 compile of these 10 plans would take ≈ 3.2-4.3 CPU-h.
- **Limits:** no compile (the real compiler may add, change or fail ops; `MAX_EXPANSIONS = 400` untested at this
  length); the synthetic compiled plans only exercise the runner's bookkeeping; RTF, RSS slope and per-op sim time are
  D10-based assumptions.

### 15.4 G6 decision brief `G6_DECISION_BRIEF_DRAFT.md` (backlog 4)

One deduplicated, plain-language list **G-1..G-21** merging D48 D-1..D-9, outline Q-1..Q-21 and the 2026-12-12
brief's D-1..D-10 where not already covered; each row: sources, options, recommendation (`PROPOSAL`), what it
blocks, when (before G6 pre-reg / after G4 sign-off / later) and whether it needs a DECISION_LOG row. §1 the five
most urgent (G-7 seeds, G-1 recolouring wording, G-2 short scramble first, G-9 C6/C7 frozen changes at sign-off,
G-5 result shape); §3 the seed proposal and the first-run options with their approval needs; §4 the S0 numbers.
Nothing is decided.

### 15.5 Tests

`experiments/D49_g6_offline/test_d49_*.py`: **128 passed, 1 skipped** (was 104 passed, 1 skipped): + 13 seed audit, + 7 recolouring, + 4 S0
(the skip is unchanged). The commit message of backlog 1 says "14 tests"; the correct count is 13.

## 16. S1 compile launcher `s1_compile.sh` — PREPARED, NOT RUN (fifth session, 2026-12-19; UNSCORED; DRAFT)

No MuJoCo simulation, compile or rendering was run; no frozen path, main-tree file or `pilot_r2/run|logs` file was
touched. New: `s1_compile.sh`, `test_d49_s1_compile.py`. **The launcher's real path has never run; every test uses a
fake compile command.**

### 16.1 What it would do (`FACT`: code)

Compile the 10 S0 stage-S plan specs (`s0_dryrun/specs/spec_938000-938009.json`, §15.3) with
`g6_compile.py --specs <10> --keep OUTDIR/plans --out OUTDIR/summary.json --workers 3 --confirm-compile` (G4 round-2
semantics, §10.1; never `--allow-concurrent`), after a `--dry-run` preflight of the same specs, with the compile's
output going through the `run_logged` copy (`run_logged.sh`) into `OUTDIR/s1_compile.log`. The log header records
launch time, host, MemAvailable, HEAD, the approval id with its decision-log row and source, the PILOT_DONE path
("existence checked, not read"), the SHA-256s of `g6_compile.py`, `compile_batch.py` and the 10 specs, and the dry
run's estimate. Expected cost (`INFERENCE`, `s0_dryrun/compile_dryrun_cli.txt`): 480 ops, 3.2-4.3 CPU-h, 1.3-1.7 h wall
on 3 workers, about 2 GB RSS.

### 16.2 Refusals (exit 2, nothing written; each covered by a test with a fake environment)

| # | Refuses when | Test |
|---|---|---|
| R1 | `--confirm-compile` missing, or no OUTDIR | `test_refuses_without_confirm` |
| R2 | `--approval` missing / not `P-NNN` / not a row `\| P-NNN \|` of `docs/DECISION_LOG.md` (checkout file, else committed `main:docs/DECISION_LOG.md` through git) / the row does not mention G6 | `test_refuses_without_approval_row` (6 cases, incl. a prefix id); `test_approval_row_committed_on_main_only_is_accepted` |
| R3 | `experiments/E9_scored_g4/pilot_r2/logs/PILOT_DONE` does not exist in the tree PR2 runs from (`/mnt/c/dev/Rubiknetic`, `run_pilot.sh`). **Existence only** (`[ -e ]`); the tests make the marker unreadable (mode 000) and the happy path still passes | `test_refuses_before_pilot_done`, `test_happy_path_fake_compile` |
| R4 | a process whose command line matches `seq_tour.py`, a `run.py`, `run_pilot.sh`, `compile_batch.py`, `*replay.py`, `inject.py`, `run_stage0.sh`, `plan_provenance.py`, `g6_compile.py`, `g6_exec.py` or `c13_probe.sh` is in `/proc` (scanned in bash, so the pattern cannot match its own grep; re-checked after the preflight) | `test_refuses_while_a_job_runs` (13 command lines), `test_unrelated_processes_do_not_block` |
| R5 | `git status --porcelain` (untracked included) is not empty, or git cannot read the tree (WSL git cannot follow this worktree's Windows `.git` link; the launcher then tries `git.exe` through WSL interop, and refuses if neither works) | `test_refuses_on_dirty_tree`, `test_refuses_without_readable_git` |
| R6 | OUTDIR exists and is not an empty folder | `test_refuses_non_empty_outdir` |
| R7 | a spec is missing or its SHA-256 differs from the value pinned in the launcher (even if committed) | `test_refuses_changed_spec_even_when_committed`, `test_pinned_spec_hashes_match_committed_specs` |
| R8 | the `g6_compile.py --dry-run` preflight exits non-zero | `test_refuses_when_dry_run_reports_a_problem` |
| — | a test-only override (`S1_REPO`, `S1_PROC`, `S1_PILOT_DONE`) is set without the fake compile command `S1_COMPILE_CMD` | `test_test_overrides_refused_in_real_mode` |

Exit codes after a launch: 0 every plan compiled and passed the G6 gates; 1 a plan failed (or the compiler crashed);
3 `g6_compile.py` itself refused; 130 Ctrl-C (`test_compile_failure_and_refusal_exit_codes`). A real-mode smoke on
this worktree (2026-12-19) was taken only as far as R2 (`--approval P-0` → "not a row"; `P-20` → "does not mention
G6"; no `--confirm-compile` → R1), which exercised the `git.exe` fallback for the `main:` lookup; nothing else ran.

### 16.3 When it may run (`PROPOSAL`; decision brief G-12, outline Q-15)

After PR2 has ended (PILOT_DONE written; its report need not be finished for a compile, but the PR2 RCA must not
have changed the compiler — if it did, the specs are re-planned and re-pinned first), with no other job running, on
a DECISION_LOG row that approves S1 machine time and mentions G6, from a clean checkout of this branch (or of `main`
after a merge the user approves). Command (WSL, the user's own terminal, foreground):
`bash experiments/D49_g6_offline/s1_compile.sh --approval P-NNN --confirm-compile <OUTDIR>`; keep OUTDIR outside git
or commit `summary.json` + plan files afterwards as a separate step.

**Limits:** the real `g6_compile.py` compile path is untested (§10.1); the launcher's process markers are a list, not
a guarantee that no other heavy job runs (the other project's load is not detected); R2 checks that a row exists and
mentions G6, not that it approves exactly this compile — the user names the row.

### 16.4 Tests

`test_d49_s1_compile.py`: 34 tests (WSL; skipped elsewhere), about 14 s. Whole folder: **162 passed, 1 skipped** (was 128
+ 1 skipped; the skip is the opt-in slow test), 231 s in WSL.

## 17. G6 pre-registration draft v0 (fifth session, 2026-12-19; DRAFT v0 — NOT IN FORCE)

`PHASE_6_G6_PREREGISTRATION_DRAFT_v0.md` (476 lines) turns the outline into full pre-registration text in the G4
draft's section structure: §0 disclosure, §1 hypotheses H1-H7 and the VALIDATION_PLAN G6 mapping, §2 system under test
with the tool list and **draft-time** SHA-256s to be pinned at the freeze (§2.1) and the C6/C7 frozen-file items,
§3 stages S/R, holds, solve-plan-compile rules with the r + 1 fallback and stop rule, seeds and draws (registry,
proposed 34000-34999 block), recolouring with `REPORT_WORDING` quoted verbatim, §4 blocks, §5 per-solve criteria,
per-op attribution, failure-reason rule and verdict states, §6 exact-interval statistics (no rate threshold in v1),
sample size, caps and memory gate, §7 run integrity (runner, voids, interruptions, independent analysis, reproducible
traces, hidden reset, storage, **deviations policy**), §8 thresholds, §9 placeholders PH-1..PH-26 mapped to the
decision brief, §10 freeze to-do, §11 gaps, §12 limitations. Every number is sourced (file:line) or a ⟦PH-n⟧ /
⟦FREEZE⟧ placeholder. Test `test_d49_prereg_draft.py` (2 tests): the wording is quoted verbatim from
`rubiknetic.g6.recolour.REPORT_WORDING`, the status banner is present, and every placeholder used is listed in §9.2.

## 18. Sixth session, 2026-12-19 (G6 offline backlog: launcher fix, review, consistency; UNSCORED; DRAFT)

Appended at the end so that the README line numbers cited by `PHASE_6_G6_PREREGISTRATION_DRAFT_v0.md` do not move
(the contents table gained no row). No MuJoCo simulation, compile or rendering was run; `c13_probe.sh` and
`s1_compile.sh` ran only in their fake modes inside the tests.

### 18.1 `c13_probe.sh`: the dirty-tree check could pass silently (fixed)

- **Bug (`FACT`).** The probe ran `dirty=$(git status --porcelain -- <executor paths> 2> /dev/null)` and refused only
  if the output was non-empty. In this worktree WSL git exits 128 with `fatal: not a git repository:
  /mnt/c/dev/Rubiknetic_wt_g6_offline_tools/C:/Dev/Rubiknetic/.git/worktrees/...` (checked 2026-12-19, git 2.43.0):
  the worktree's `.git` file holds a Windows path. With stderr discarded the output was empty, so the check passed and
  `COMMIT=$(git rev-parse HEAD)` logged an empty commit. In the fake mode the check did not run at all.
- **Fix (`FACT`: code + tests).** Same approach as `s1_compile.sh` R5: WSL `git rev-parse --verify HEAD`; if that fails,
  `git.exe` through WSL interop on `wslpath -w` of the checkout; if neither reads HEAD the probe **refuses** and the
  refusal quotes both errors; `git status --porcelain -- experiments/D28_g4_planner experiments/D26_handoff_pilot src`
  failing is a refusal; `git rev-parse` failing is a refusal; the HOST line now logs `git=git|git.exe`. The check now
  runs in the fake mode too (the working directory is the checkout). Also: an OUTDIR that is not a readable folder is
  a refusal (was `ls -A ... 2> /dev/null` → "empty"), and a missing `/proc` is a refusal (the job scan would
  otherwise see no jobs).
- **Tests** (`test_d49_c13_probe.py`, now 11; whole folder 167 passed, 1 skipped): end to end in a temporary git checkout (logs the commit and `git=git`);
  dirty tracked / untracked file under an executor path refuses, a change outside them does not (the probe's
  documented scope); **git unreadable → refuse** with a `.git` file holding a Windows `gitdir:` (the real failure
  mode) and (a) a failing `git.exe` stand-in, (b) no `git.exe` on PATH, (c) a failing `wslpath`; and the **`git.exe`
  fallback** with a stand-in that can read the moved repository (runs, logs `git=git.exe`; a dirty executor path still
  refuses through it). Stand-ins are put first on a PATH from which the Windows folders are removed.

### 18.2 Scan of the other launchers for the same pattern (a safety check that passes when it cannot look)

| File | Finding | Action |
|---|---|---|
| `s1_compile.sh` | R5 already refused when neither git works, but hid git's error text; R6 treated an unreadable OUTDIR as empty (`ls -A 2> /dev/null`); R2 `git show main:...` with errors hidden fails closed (no row → refusal); spec hashes fail closed | refusal now quotes git's error (test asserts `not a git repository` is shown); unreadable OUTDIR refuses |
| `g6_compile.py` `other_g4_jobs` | a missing `/proc` returned "no jobs" (the test asserted `[]`) | now returns a blocking entry, so `--confirm-compile` refuses (exit 3); test updated |
| `g6_exec.py` | frozen-path status through G4 `run._git` (`check=True`): a git failure raises and becomes `Refusal` (fail closed; from this worktree a real start would refuse) | none |
| `seed_audit.py` | branch scan uses `check=True` | none |
| `run_logged.sh` | `2> /dev/null` only on process listing / kill of leftovers (best-effort cleanup, not a check) | none |
| `g6_runner.py`, `s0_dryrun.py`, `c13_analyze.py`, `g6_pipeline.py` | no git or process check | none |

`INFERENCE`: `g6_compile.py`'s own job markers omit `g6_exec.py` and `c13_probe.sh` (the launchers check them);
not changed (a second layer only).

### 18.3 Sceptical review of the pre-registration draft v0 (`REVIEW_DRAFT_v0.md`)

Every number and file:line of `PHASE_6_G6_PREREGISTRATION_DRAFT_v0.md` was checked against the outline, the decision
brief, STATUS, this README, D48, the G4 draft, VALIDATION_PLAN, DECISION_LOG (read through git) and the code; the
§2.1 hashes and the statistics were recomputed (`FACT`: all hashes and nearly all citations correct). **32 findings:
4 High, 12 Medium, 16 Low.** The High ones are promises the code does not keep (the G4 §3.3 class): (R1) no run-level
INVALID is computed — the G6 verdict checks only ledger, ledger hashes, STARTS chain and foreign files, while the draft
promises every G4 §5.6 cause and "H3 violation → INVALID"; (R2) a started trial that never leaves a record drops out
of k/N; (R3) the verdict never binds a record's executor seed, hold and plan to its manifest trial; (R4) the "skipped
draw → r + 1" rule is free input that nothing checks (post-hoc plan selection possible). 11 edits of fact or reference
were applied (draft lines 25-26, §1.2 item 5 "27 machine-days busy" → 27 quiet / 39 busy, §2.1, §3.4, §5.3, §5.4,
§6.3 and brief §4 "0.75-1.03 GiB" → 754-1,034 MiB, §7.6, §10 item 2, §11 item 7); no decision was changed.

### 18.4 Consistency pass: one list of open decisions

`G6_DECISION_BRIEF_DRAFT.md` is now the single list: G-1..G-21 as before plus **G-22..G-24** (the draft's new
placeholders PH-22, PH-25, PH-26) and **G-25..G-27** (decisions raised by the review: S1 pass line for the stage-S
specs, `PATHS_DISAGREE` severity, no-record trials in N). Its new §6 maps every outline Q-1..Q-21, D48 D-1..D-9,
2026-12-12 brief D-1..D-10 (D-4, RSS growth, had been dropped by the merge; now mapped to G-11), draft PH-1..PH-26 and
review R-id to one G-id. The outline's §10 table has a G column, the draft's §9.2 names G-22..G-24, STATUS and this
README refer to G-1..G-27. No recommendation was changed except that G-22..G-27 now carry one (`PROPOSAL`).

## 19. Seventh session, 2026-12-19 (review findings fixed in code; UNSCORED; DRAFT)

The four High findings of `REVIEW_DRAFT_v0.md` are fixed in code with failing-first tests, the Medium findings that
were code or text errors are fixed, the rest are decisions in the brief (status per finding: review §4). Where a fix
embodies an open decision, the code implements the **strictest** option (the one that can never count a failure as a
success) as a named constant, and the brief states the code behaviour. No simulation, compile or rendering ran; no
frozen path, main-tree file or `pilot_r2` run/log file was touched.

### 19.1 Run-level INVALID (`g6_integrity.py`; review R1, R8)

`FACT` (code, `test_d49_integrity.py`): `run_verdict` now runs `g6_integrity.check_reproduced` (twice; a disagreement
is RERUN_REQUIRED) before any solve is judged; INVALID or RERUN_REQUIRED becomes the run's status and no rate,
interval or per-op rate is reported. The module imports neither the executor nor the G6 or G4 runner; it reuses G4
`integrity.py` read-only (`d49_readonly.g4_integrity()`; integrity.py is a G4 frozen path and imports neither either).
The verdict now needs the registered trials file (`verdict --out DIR --trials FILE`; without it: INVALID).

G4 §5.6 / `integrity.py` causes **mapped** (each an INVALID cause for G6): no / unparsable manifest; unparsable
STARTS / LEDGER line or record; ledger SHA-256 mismatch; record without ledger line; ledger key duplicated, without
record or not in the manifest; array file missing / unlisted / differing; foreign files and folders, temporary files,
unlogged `_interrupted/` files; STARTS numbering, more than `MAX_STARTS` starts, a present record now missing or
changed, ledger start out of range, reconciled line not in its plan; broken STARTS hash chain (required on every line);
manifest gate / mode; trial list, config and skipped_draws differing from the registered list; trial-entry fields;
duplicate keys; required config values; (scored) failure_reason_map all OTHER and workers = 1; frozen-path list =
run.py's; frozen paths unchanged between the manifest commit and HEAD and clean (git unreadable fails closed);
artifact and compiled-plan SHA-256; record metadata vs manifest entry and start (G4 `record_problems`); G4
`binding_problems` (fault, ops, plan); stored `pass` key (G4 P-187 #7 a). **G6 additions:** D49 code hashes
(`CODE_FILES`, now incl. `g6_integrity.py`, `g6_draws.py`) vs the manifest; plan-spec SHA-256; H3 violations
(positive `hidden_reset` findings, G4 `5.1 edit-audit` / `5.1 model-audit` findings, a cube-state discontinuity:
a turn's `observed_state` or the `final_observed_state` differing from home + every observed move so far,
`H3_DISCONTINUITY_RULE = "invalid_run"`, decision G-28); `PATHS_DISAGREE` (`PATHS_DISAGREE_RULE = "invalid_run"`,
G-26); R3 binding (§19.3); BEGUN.txt (§19.2); the skipped-draw rule (§19.4); (scored) hold parity (R7).
**Not mapped** (`FACT`: reason): TF5 latency and fault-block kind (G6 v1 has no fault trials; a record with a fault
fails the binding check); G4's `sequence` field (G6 binds solution and scramble); the selfcheck_runs folder (the G6
re-run is a separate folder compared by `g6_rerun.py`, R10, §21.1; listed in `unresolved` until a REPRODUCED
comparison is combined); G4 scored_list rules (replaced by `g6_draws` and the
hold-parity check). NOT_CHECKABLE findings (a field missing) are not run-level causes: they fail the solve.

### 19.2 Trials that never leave a record (`BEGUN.txt`; review R2, decision G-27)

The runner appends one hash-chained line `{start, exp, tid, time, prev_begun_sha256}` (fsync) to `BEGUN.txt` before
it hands a trial to a worker. The verdict reports per trial `NO_RECORD` (begun, no record; with `attempts`) or
`NOT_STARTED`; `aggregate` counts every NO_RECORD trial as a failed solve in N (reason OTHER, sub-label `no_record`;
`NO_RECORD_RULE = "count_as_failure"`) and, once the run has ended (MAX_STARTS used, or `verdict --run-stopped
compute_cap|abandoned`), every never-started trial too (`NEVER_STARTED_AT_END_RULE = "count_as_failure"`, sub-label
`not_started`). While the run can resume the status is INCOMPLETE. Integrity: chain, start range, manifest key, every
record begun in the start that wrote it and not re-begun after.

### 19.3 Record bound to its manifest trial (review R3)

`g6_integrity.binding_problems`: the tour's `seed` and `hold` must be present and equal to the trial (stricter than
G4, which checks them only when present); fault None, executed ops = the hashed plan's ops, plan path = the trial's
plan (G4 `binding_problems`); the record's g6 block (trial seed, r, draw rule, draw, scramble, solution, plan / plan
spec and their SHA-256) = the trial; metadata `plan_sha256` (G4 `record_problems`). Harness-exception records carry
no tour fields and are exempt from those only.

### 19.4 Skipped draws checked by code (`g6_draws.py`; review R4, decision G-8)

Trials files carry `compile_summaries` ([{path, sha256}] of `g6_compile.py` summaries) and each skipped draw
`{seed, r, draw_seed, reason, evidence}`. Permitted reasons: `solver_failed` / `planner_failure` (a hashed plan spec
with that status, or a summary record failing with kind `graph`), `compile_failure` (summary record failed, kind not
`graph`; kind `harness` is **not** permitted: strict default), `g6_gate_failure` (compiled, in `g6_gates_failed`).
Also: no draw in two summaries; no listed draw compiled cleanly; every trial's own draw compiled cleanly in exactly
one summary; every r' < r listed exactly once; r ≤ `MAX_R` = 5 (PH-24); skipped share ≤ `SKIP_STOP_FRACTION` = 5 %
(PH-13; scored: problem, smoke: warning). The runner refuses a start on any problem; the verdict re-runs the check on
the manifest (re-hashing every summary and spec) and makes the run INVALID.

### 19.5 Medium findings fixed (review R5-R9, R15, R28)

R5: one behaviour for `PATHS_DISAGREE` (solve FAIL and run INVALID; draft §3.5 / §5.4). R6: a PASS needs recolouring
status `COLOUR_SOLVED`. R7: hold = seed parity (scored problem, smoke warning, scored integrity cause). R8: §19.1.
R9: `verdict --keep` keeps every verdict run (G4 `keep_verdict_run`, exclusive create). R10: built in the ninth session
(`g6_rerun.py`, §21.1); until a REPRODUCED re-run is combined every verdict lists it in `unresolved`. R15: `g6_compile.S1_PASS_RULE = "all"` (strict default, G-25 open), each
summary carries `s1_reading`. R28: a solver time-out while re-deriving the scramble fails the solve instead of
crashing the verdict.

### 19.6 SEED-1: G6 block moved off the G5 development seeds (2026-12-19)

- **Collision (`FACT`):** G5 development used seeds **34700-34739** (`g5-perception-kickoff` a0fad51 "battery render
  plan, G5-development seed block 34700-34739"; 22 states 34700-34721 rendered in a06d3cd; state i =
  `random_scramble(25, 34700 + i)`, `render_step9.py:69,197`). The commit came after this tool's audit of 2026-12-19
  and lies inside the proposed G6 block 34000-34999; the registry did not list it.
- **Registry:** 34700-34739 added as **used** in both columns (seed: G5 development; draw: `random_scramble(25, seed)`),
  plus the G5 harness generators `default_rng(4700/4747/4748)` (4700-4748, seed column). Outline §8.1-8.2 updated.
- **Tool (`seed_audit.py`):** `check` and `free` now read every local branch **and remote-tracking ref** (one ref per
  distinct commit); `free` applies the inventory extraction to every branch (`branch_inventory`), where before it saw
  only this checkout; `check` is clean only if branches were read and every `REQUIRED_BRANCHES` ref was found
  (`("g5-perception-kickoff",)`; fail closed); the CLI uses Windows git by default (WSL git cannot read a worktree
  whose `.git` file holds a Windows path) and `--no-branches` makes `check` never clean. 4 new tests (failing first).
- **New proposal (`PROPOSAL`, brief G-7 open):** trial seeds **52000-52999**, draw = s + 700000 + 1000 r (r ≤ 5) →
  draws **752000-757999**; sub-blocks 52000-52099 development, 52100-52199 multi-solve pilot, 52200-52999 registered.
  `FACT`: `free` over 51000-77999 with branches: every 1000-block free (27 blocks); `check`
  (`results/seed_audit_checks_2026-12-19_seed1.json`): registry 0, inventory overlap 0, other checkouts' names 0, `g5-perception-kickoff` read, 32 refs / 6,266 blobs; the 4 tree hits (and the same blobs on other refs) read by hand are not seeds: "52100 steel" in a research note and three solver `nodes` counts in D29 results. Outline §8.3, brief G-7 / §3.1-3.2, draft v0 §3.4,
  §4, §9.2 and STATUS changed consistently; the 34000-34999 record is kept as history. The synthetic seeds 34000+ in
  `test_d49_draws.py` / `test_d49_integrity.py` are test data in temporary folders only.

### 19.7 R2-2: freeze tool after a merge with main

`FACT`: in a throwaway clone in the scratchpad (Windows git; `main` merged with this branch), before the fix:
`freeze_groups.unknown_env(scan_env())` listed 6 reads (PATH, S1_FAKE_ARGLOG, PYTHONPATH, OMP_NUM_THREADS,
S1_FAKE_DRY_FAIL, S1_FAKE_RC), `tools/freeze_groups.py list` exited 1, `tests/test_freeze_groups.py` 1 failed /
8 passed. After `fb83c73` (the fake `g6_compile` reads `fake_compile.json` beside it and records the environment it
was handed via `dict(os.environ)`; `os.get_exec_path()` for PATH): no unknown read, `list` exits 0, 9 passed. Every S1
launcher refusal test is unchanged and passes.

### 19.8 Tests

`FACT`: 234 passed, 1 skipped (was 167 passed, 1 skipped at `64cea81`); 67 new tests, all written failing-first.

## 20. Eighth session, 2026-12-19 (independent re-scorer, G6 reasons, D10 dry verdict; UNSCORED; DRAFT)

No simulation, compile or rendering ran; launchers were not run; no frozen path, main-tree file, OneDrive file or
`pilot_r2` run/log file was touched. Commits on `g6-offline-tools`: C-1 `b37cf4a`, item 1 `d0fbfd6`, item 2
expectations `4cb22ed`, item 2 code `5dcbfed`, item 3 `26ef73d`, documents (this section, STATUS, brief, review) in
the commit after `26ef73d`.

### 20.1 Independent re-scorer (`g6_rescore.py`, `g6_combined.py`; decision G-22)

`FACT` (code, `test_d49_rescore.py`, 27 tests):
- **What it shares with the primary:** only the files it reads (registered trials file, MANIFEST.json, LEDGER.txt,
  BEGUN.txt, STARTS.txt, records) and the documented record format (cubie record = Kociemba slot order, "is replaced
  by" form; geometric record = 26 positions + rotations; criterion ids as names). Imports: standard library + numpy
  (numpy only because the registered draw rules are defined through `numpy.random.default_rng`); a static test fails
  on any other import, relative import, `importlib`, `sys.path` or `exec` / `eval`.
- **What it does not share:** no `g6_verdict`, `g6_integrity`, `g6_exec`, `rubiknetic.g6`, `rubiknetic.cube_logic`,
  G4 `criteria.py` / `integrity.py`, scipy. Its cube model is a 54-sticker facelet model whose face turns are derived
  from geometry (sticker = position + normal, clockwise quarter turn = -90° about the outward normal); cubie and
  geometric records are converted from slot names and geometry; the draw rules (G4 random walk, its inverse,
  uniform state) are re-implemented from their definitions; thresholds are its own copies (a test re-reads
  `criteria.py` as text and compares each); intervals are exact Clopper-Pearson by bisection on a log-space binomial
  tail. Cross-checks (tests may import primary code): facelet model = both oracle models on 300 random sequences; draw
  rules identical on 43 seeds × 2 lengths; intervals = `g6.stats` to 1e-10 on 8 sample sizes.
- **Scope:** 36 criterion families (5.1 harness … 5.4 final-state, `5.6 parse`); run level: manifest = registered
  list (13 fields per trial), ledger SHA-256, records without ledger line / outside the list, binding (seed, hold, g6
  draw rule / draw / r / solution / plan / plan spec and their SHA-256, every registered scramble field), H3
  (edit-audit, model-audit, cube-state discontinuity), stored `pass` key, BEGUN hash chain, STARTS numbering. The
  denominator comes from the registered list (coordinator finding C-1). **Not re-scored** (the primary alone judges
  them): `8 thresholds`, `5.1 hidden-reset`, `5.3 handoff-pose`, per-op attribution / exposure counts, the
  skipped-draw rule, code / artifact / frozen-path hashes, foreign files, `_interrupted/`.
- **Comparison (`compare`):** status, n_registered, run_ended, no_record, never_started, trial ids; per trial the
  primary's failure ids restricted to the scope = the re-scorer's ids, pass consistency, colour-solved; k (a primary
  failure confined to out-of-scope families counts as a failure for both and is noted), N, failed tids, colour
  count, point estimate, two-sided and one-sided bounds (|Δ| ≤ 1e-9). Any disagreement → **RERUN_REQUIRED**; a
  primary INVALID / RERUN_REQUIRED stands whatever the re-scorer says.
- **Agreement results:** every fixture run folder agrees (six D10 records; two-trial folder; harness error + void;
  killed / interrupted run mid-run INCOMPLETE with NO_RECORD, declared stopped, completed). Six record corruptions
  (turn error, colour state, stand contact, residual, numerical, scramble moves) agree; an out-of-scope corruption
  (`signals_thresholds`) agrees with a note; a ledger mismatch is INVALID for both; a folder corrupted after the
  primary ran, and six corrupted primary verdicts (pass flipped, failure id lost, interval, N, colour count, missing
  ids), each give RERUN_REQUIRED.
- **RS-1 (found by the re-scorer on its first run, fixed):** the primary bound only the scramble *cubie* to the trial,
  though its docstring listed "scramble"; a record whose `g6.scramble.moves` differed from the registered moves was a
  solve failure, not an INVALID run. `g6_integrity.binding_problems` now binds every registered scramble field
  (failing-first test). The re-scorer and the primary then agree (INVALID).
- **R10 is not this.** Review R10 / G-24 is the reproducibility re-run of trials (draft §7.6); built separately in the
  ninth session (`g6_rerun.py`, §21.1). `G6_FROZEN = False` keeps `final: false` in any case.

### 20.2 G6 failure reasons from record fields (`g6_reasons.py`; decision G-6)

`PROPOSAL` (rule table in the module docstring; first match wins; each rule cites its record field and its source
file:line, checked by a test that the cited line still holds the named token):

| Rule | Condition (record field) | G6 primary reason / sub-label | Source (read-only) |
|---|---|---|---|
| M0 | no record (BEGUN.txt / registered) | OTHER / no_record, not_started | `g6_verdict.NO_RECORD_REASON` |
| M1 | `harness_exception` / `harness_error` / `aborted` | OTHER / harness | `run.py:569`, `criteria.py:414` |
| M2 | `fault` not None | OTHER / fault_in_g6_record | `g6_verdict.evaluate_solve` |
| M3 | `void` | OTHER / void_start | `criteria.py:477` |
| M4 | `numerical_failures` non-empty | SIM_NUMERICAL_ERROR / numerical | `criteria.py:250` |
| M5 | first failed op is a carry with `phases[C1_park/C2_carry/C3_unpark(#n)].unsupported_steps` > 0 | HANDOFF_FAILURE / carry_drop | `criteria.py:203`, `:1089`; `seq_tour.py:1050` |
| M6a-f | first failed op = `safe_stop.op`; `safe_stop.reason` (first `+` part): "A7d: drop suspected" / "A2/I1 failed…" / "carry loss suspected" / "carry/transit start discontinuity" / "jam_stop" / "R2" | HANDOFF_FAILURE / a7d_drop, a2i1_failed, carry_drop, start_guard; EXCESS_FORCE / jam_stop; HANDOFF_FAILURE / r2 | `seq_tour.py:672`, `:669`, `:661`, `:138`, `:132`, `:1155-1157`, `:1171` |
| M6z | same, any other reason | OTHER / unknown_stop_reason | `seq_tour.py:1157` |
| M7 | otherwise, a failed op exists | G4 table on that op's failures / its first failing id | `criteria.py:249`, `g6_verdict.op_failures` |
| M8 | tour-level failure only | the solve's G4-table reason / tour_level | `criteria.py:1946` |

The G4-table reason stays the secondary reason, unchanged. `run_verdict` now reports `reason_g6` per trial and
`reasons_g6` counts. **D10 expected vs derived** (expectations committed first, `4cb22ed`,
`results/d10_g6_reason_expectations.json`; `test_d49_reasons.py`):

| Record | Expected (rule, reason / sub, op) | Derived | Secondary (G4 table) |
|---|---|---|---|
| s28145, s28146 | pass | pass | — |
| s28147 | M7, ROBOT_COLLISION / 5.3 contacts, op 4 (carry) | same | OTHER |
| s28148 | M6, HANDOFF_FAILURE / a7d_drop, op 10 | M6a, same | OTHER |
| s28149 | M5, HANDOFF_FAILURE / carry_drop, op 14 (carry; also ROBOT_COLLISION) | same | OTHER |
| s28150 | M6, HANDOFF_FAILURE / a7d_drop, op 7 | M6a, same | OTHER |

Reasons, sub-labels, ops and secondary reasons all equal the expectations. Two naming differences, recorded and not
edited away: the expectations name the rule family (M6) where the code names the sub-rule (M6a), and the plan op
(`b_receive`) where the per-op attribution names the direction (`a_to_b`).

### 20.3 D10 end-to-end dry verdict (`d10_dry_verdict.py`; SYNTHETIC)

`FACT` (`results/d10_dry_verdict_2026-12-19.json`, `test_d49_dry_verdict.py`): the six D10 records, replayed by the
FAKE executor through the runner's real bookkeeping into a folder with experiment `SYNTHETIC_D10` and manifest commit
`SYNTHETIC-D10-DRY` (draw rule `inverse_of_g4_draw`, a fixture kind; recoloured start; frozen-path git check stubbed
clean; real D49 code hashes), judged by the whole stack: integrity none, primary **REPORTED, k/N = 2/6**, point
0.333, two-sided 95 % CP [0.0433, 0.7772], one-sided lower 0.0628; re-scorer REPORTED 2/6 with the same bounds (to
3e-16); **31 fields compared, 0 disagreements, combined REPORTED** (39 fields since the tenth-session regeneration of the committed report, `"fields_compared": 39`); colour-solved 2 (both scorers); G6 reasons
2 × HANDOFF_FAILURE / a7d_drop, 1 × HANDOFF_FAILURE / carry_drop, 1 × ROBOT_COLLISION / 5.3 contacts (G4 table:
4 × OTHER); per op 6 / 116 failed (one-sided upper 0.0995, as D48). `final: false` (R10, G6_FROZEN; the committed
report's `unresolved` text predates `g6_rerun.py` and is left as generated). This is a plumbing check on six-move G4 tours, **not a G6 result**.

### 20.4 Tests

`FACT`: **287 passed, 1 skipped** (was 234 passed, 1 skipped at `8584df4`); 53 new tests (C-1 1, RS-1 1, re-scorer 27,
reasons 23, dry verdict 1); the C-1 and RS-1 tests were written failing-first.

## 21. Ninth session, 2026-12-19 (R10 re-run tool, pre-registration draft v1, one-pager; UNSCORED; DRAFT)

No simulation, compile or rendering; FAKE executor only; no frozen path, main-tree or OneDrive file touched; no
pilot_r2 run / logs file read.

### 21.1 Reproducibility re-run (`g6_rerun.py`; review R10, decision G-24)

- `FACT` (code): **subset rule** `RERUN_SUBSET_RULE = "sha256_rank_per_stage"`: trials grouped by draw-rule kind
  (stage); in each group the `RERUN_K_PER_STAGE = 1` trial(s) with the smallest SHA-256(`RERUN_SEED`|exp|tid) are
  taken, `RERUN_SEED = "g6-r10-subset-v1"`. A pure function of the registered list: no record or outcome is read
  (test). `g6_rerun.py` is in `g6_integrity.CODE_FILES`, so the rule is pinned by SHA-256 in every manifest. This is
  the G-24 placeholder (option a's count, chosen by a fixed rule instead of by hand); G-24 stays open.
- `FACT` (code): **re-run** through the same runner (`g6_exec.load_g6_trials` + `execute`) into a separate folder
  (refused inside / around / equal to the original), at the original manifest commit, subset document = registered
  config, compile summaries and the subset's own skipped draws.
- `FACT` (code): **comparison**, no tolerances (`TOLERANCES = {}`): the re-run folder passes `g6_integrity` against
  the subset document; manifests equal on gate, mode, runner, commit, compared environment keys, frozen paths,
  artifacts, config, compile summaries, D49 code hashes, seed guard; re-run trial list = the selected subset of the
  original's; per record every field except `HOST_FIELDS` (wall_s, loadavg_start, free_mem_gb_start, peak_rss_mb,
  mem_wait, load_retries, start_k, start_head; g6.over_per_solve_wall_cap) equal in canonical JSON (bitwise on
  doubles); per array file SHA-256 **and** decoded content (dtype, shape, raw bytes) equal; a selected trial without
  an original record is NOT_REPRODUCED (`MISSING_ORIGINAL_RULE`). `g6_combined.combined_verdict(..., rerun_out=DIR)`:
  NOT_REPRODUCED -> RERUN_REQUIRED (INVALID stands); REPRODUCED removes the R10 item from `unresolved`; INCOMPLETE or
  none leaves it.
- `FACT` (determinism evidence, read-only): G4 clean-path prefixes bit-identical under `cmp_prefix.py` —
  `D46_c2c_check/README.md:8` (trace 1 + signals 407 arrays, 0 diffs vs two references), `D28_g4_planner/README.md:83`,
  `:186`, `:314-331`; procedure `D42_carry_fixes/README.md:44-62`. numpy 2.5.4 writes `.npz` entries with the fixed
  zip time 1980-01-01 (checked in WSL), so equal arrays give equal file bytes. `ASSUMPTION`: a 50-100-op G6 solve is as
  deterministic as those 9-22-op prefixes; never shown.
- Difference from draft v0 §7.6 (`FACT`): v0 says a mismatch makes the run INVALID and compares arrays only; the code
  gives RERUN_REQUIRED (task instruction; recorded in draft v1 as decision G-24 (iii)) and compares record fields too.
- Known limit (`INFERENCE`): in scored mode the skip-fraction stop rule (PH-13) would be evaluated on the subset.
- Severity is a named constant (`g6_rerun.RERUN_MISMATCH_RULE = "rerun_required"`, option `"invalid_run"`): G4's
  decided rule for its §7.6 re-run is INVALID (P-188 X-2 b, `docs/DECISION_LOG.md:267`); decision G-24 (iii).

### 21.2 Tests

`FACT`: **312 passed, 1 skipped** (was 287 / 1); 21 new tests in `test_d49_rerun.py` (incl. the `invalid_run` option)
and 4 for draft v1 (§21.3): subset rule (fixed,
outcome-blind, per stage), code pin, deterministic re-run REPRODUCED and R10 cleared in the combined verdict,
harness-error records reproduce, a deliberately non-deterministic fake (`NondeterministicFakeExecutor`, 1-3 ulp
random step in a record float or a trace element) NOT_REPRODUCED and combined RERUN_REQUIRED, the fake differs from
itself, host-only control reproduces, refusals, another subset / another environment / a tampered re-run record /
a missing original record NOT_REPRODUCED, interrupted re-run INCOMPLETE, primary INVALID stands, bitwise array and
leaf comparison (NaN, -0.0, 1 ulp), CLI exit codes, evidence citations still hold.

### 21.3 Pre-registration draft v1 (`PHASE_6_G6_PREREGISTRATION_DRAFT_v1.md`)

`FACT`: 453 lines; v0 kept unchanged (its LF-normalised SHA-256 is pinned in `test_d49_prereg_draft.py`). Change log
v0 → v1 at the top (12 rows): G-id placeholders ⟦G-n⟧ instead of PH-n (every PH mapped once in §9.2, G-25..G-28
added), run integrity, denominator (C-1, G-27), record binding (R3, RS-1), skipped draws (R4), independent re-scorer
(G-22 b), G6 reasons (G-6), R10 (§7.6 rewritten; G-24 split into (i) subset rule, (ii) k, (iii) severity), seed block
52000-52999, the medium fixes, pinned-file list instead of stale draft-time hashes, the synthetic dry verdict as
plumbing evidence. Every number is cited `file:line` (v0 lines for carried text) or is a placeholder; §13 lists 33
D49 code anchors that a test re-checks; the test also checks the banner, the verbatim wording and the G-id map.

### 21.4 One-pager for the user (`G6_FOR_THE_USER.md`)

Under one page, plain words: what a G6 run would show, what is built and tested (fakes only), what has never run on
the real simulation, machine-time estimates (each cited), the 8 decisions that matter most (G-7, G-1, G-2, G-5, G-9,
G-11, G-22, G-24) with recommendations, and what happens first after G4 sign-off. `PROPOSAL` throughout.

## 22. Tenth session, 2026-12-19 (independent review of draft v1 handled; UNSCORED; DRAFT)

Input: `REVIEW_DRAFT_v1_INDEPENDENT.md` (cold review at `3e8eb12`: 3 High, 6 Medium, 5 Low) and its probes. Status per
finding: that file's §5. Fake executor only; no MuJoCo simulation, compile or rendering; no frozen path, main-tree or
`pilot_r2` run / log file touched. Suite: **337 passed, 1 skipped, 2 xfailed** (probes IR-4, IR-11 stay strict-xfail).

### 22.1 Code (`FACT`, tests named in each commit)

- **IR-6** (`099b450`): `g6_pipeline.scramble_cubie` recomputes a draw's scramble state without the solver; the verdict
  no longer calls `make_scramble` (whose uniform-state path runs the wall-clock-limited solver), so a busy verdict host
  cannot fail a completed solve. R28's "time-out fails the solve" rule is gone.
- **IR-3, IR-8** (`d667046`): `g6_verdict.aggregate(..., stages=)` and `g6_rescore.rescore` give k/N, exact intervals,
  per-op rates and colour-solved counts in `per_stage`; with more than one stage none of them is pooled; `compare`
  checks each stage. One stage key (`g6_verdict.STAGE_KEY`, `stage_of`) for the verdict and the R10 subset; the
  re-scorer's copy is checked by a test. No rate or interval while INCOMPLETE. Synthetic dry verdict regenerated (39
  fields compared, was 31).
- **IR-2** (`ef3255b`): `registered_list_sha256` (canonical hash of mode, config, skipped draws, compile summaries and
  the trial list); `REGISTERED_LIST_SHA256` pins it at the freeze (scored runs over an unpinned list are INVALID); the
  runner declares every first start in a hash-chained attempt registry (`ATTEMPT_REGISTRY`; attempt id in STARTS line
  1) and refuses a scored repeat; `integrity()` makes an undeclared folder, a broken registry or a repeat attempt
  INVALID (`REPEAT_ATTEMPT_RULE`, G-30); every verdict lists all attempts over its list (`run_attempts`). Mirrors G4
  P-188 D-6 a (read-only citation).
- **IR-10** (`fe53c08`): R10 `no_record_cases` (no original record, or none after the re-run ended) are kept apart from
  mismatches and make the combined verdict RERUN_REQUIRED, never INVALID, with a `rerun_statement`; tracebacks are
  compared on their last line.
- **IR-4 text, IR-13, IR-11 part, IR-7, IR-12** (`83565d8`): `state_discontinuities` in every verdict (rule, effect,
  alternative); slip-type PATHS_DISAGREE labelled as the same event; H3 on aborted records with tour data (both
  scorers); R10 key-order comparison; `rescore_independence` / `uncovered_by_rescore` in the combined verdict; `h1`.

### 22.2 Documents (`PROPOSAL`)

Brief §7 (`a81ff27`): G-28 / G-26 options and consequences (recommendation c), G-29 futility rule, G-30 repeat attempts,
G-24 (iv), G-31 with the exact proposed VALIDATION_PLAN amendment text and the alternative "gate not met by this
design" statement (VALIDATION_PLAN not edited). Draft v1 revision table R-1..R-9 and anchors re-pinned (`83565d8`).
One-pager rewritten so a pass cannot be read as "solved a scrambled cube" or "observed" (`a81ff27`).

## 23. Eleventh session, 2026-12-19 (IR-11 record format; real-executor integration design; UNSCORED; DRAFT)

Fake executor only; no MuJoCo simulation, compile or rendering; no frozen path, main-tree, OneDrive or `pilot_r2`
run / log file touched (G4 `run.py` and `seq_tour.py` read with `git show main:...`; identical to this branch's copies).

### 23.1 IR-11: execution order as explicit lists (`FACT`, `test_d49_record_order.py`)

- New `src/rubiknetic/g6/record_order.py` (in `CODE_FILES`). The runner (`g6_exec.run_job`, the adapter boundary)
  writes `g6.execution_order = {"schema": "d49-g6-execution-order-v1", phases: [...], phase_end_core_pose: [...],
  turn_logs: [...], handoff_logs: [...]}` from the executor record's insertion order (= execution order;
  `criteria.turn_entries` docstring) right after its JSON round trip. Record block schema now `d49-g6-record-block-v2`.
- Readers: `g6_verdict` (evaluate_solve, phase_ops, op_failures, hidden_reset, g6_tour, colour_block), `g6_integrity`
  (h3_problems, state_discontinuities, colour_problems), `g6_reasons` (via phase_ops) and the G4 criteria (fed the
  re-ordered view, nothing changed in them) all see the objects in the listed order. The re-scorer has its own copy
  (`g6_rescore.ORDER_SCHEMA`, `ORDERED_FIELDS`, `order_problems`, `_turns`; constants checked by static parse).
- Rejection (strict, named constants): no order block although an ordered object is non-empty (old format, incl. a G4
  record), wrong schema, unknown keys, or a list that is not exactly the object's keys -> solve fails
  `[5.1 record-format]` with the reason, nothing order-dependent is judged from key order, and the run is INVALID
  (`g6_integrity.RECORD_FORMAT_RULE = "invalid_run"`, `record_order.OLD_FORMAT_RULE = "reject"`); the re-scorer is
  INVALID too (`5.1 record-format` added to `RESCORE_SCOPE`), so the scorers agree.
- R10: `KEY_ORDER_COMPARED = True` (key order still compared, strict); the order lists are compared like any leaf; a
  record without a usable order block on either side is a mismatch with the format reason.
- Probe IR-11 is now an ordinary test (key-sorted copy passes; a permuted order list fails on 5.2 state / 5.4; a record
  without the block is rejected). A key-sorted copy of a whole fake run folder gives the same combined verdict.
- Suite: **349 passed, 1 skipped, 1 xfailed** (the xfail is probe IR-4, a user decision, G-28).

### 23.2 Real-executor integration design (`3f79c81`; `REAL_EXECUTOR_INTEGRATION.md`)

- `FACT` (G4 `run.py` and `seq_tour.py` read with `git show main:`): G4 calls `seq_tour.scored_tour(seed, hold,
  plan_path, fault, fault_op, scored_seeds)` in a spawned worker. It returns `(record, arrays)` and writes no file.
  The seed guard is `SEEDS_OK` plus `scored_seeds` under the `E9_SCORED_G4_RESULTS` marker. `RETRY_MAX_TOUR = 3`.
  `stop_after` cannot be reached through `scored_tour`. There is no time limit inside a tour.
- Adapter boundary (`PROPOSAL`, code already exists, never run for real): `g6_exec.SeqTourG6Executor` calls only the
  P-185 public interface. `g6_exec.run_job` maps the record: JSON round trip, the G4-named metadata (same 12 names,
  `runner` differs), host fields, the `g6` block from the plan spec and config, and the derived `execution_order` /
  `retry_budget` / `over_per_solve_wall_cap`. The G4 file primitives are loaded read-only. No frozen file is edited.
- Contract test (`test_d49_adapter_contract.py`, 7 tests) over the six D10 records, read-only (`FACT`):
  - executor fields: 45 of 46 derivable; **`carry_logs` missing** (D10 ran at `e3fa63b`, before D42);
  - runner fields: **`mem_wait` absent** (the G6 runner always writes it);
  - `g6` block (14 plan-spec fields, 3 config fields): supplied by the G6 runner; `execution_order`, `retry_budget`
    and `over_per_solve_wall_cap` are derivable from the executor record;
  - `harness_error` and `aborted` are read by the criteria but written by nothing in the scored path;
  - every field both scorers read is in the table, and `run_job` changes no executor value.
- **Gaps** (`INFERENCE` for completeness):
  - no G6 *check* needs a field the frozen executor does not emit or the G6 runner cannot add;
  - G4-side changes G6 may need are operational post-freeze decisions: PFD-1 seed admission and PFD-2 retry budget
    (G-9), PFD-3 per-solve wall cap inside a tour (**G-32**, new), PFD-4 partial solve through the runner (G-13),
    PFD-5 in-tour checkpoint (G-16), PFD-6 pin of the G4 freeze for G6 starts (**G-33**, new, G6-side only);
  - untested: a record of the current (D42) executor, and records, memory and time of 50-100-op tours (the executor
    keeps the whole trace in memory until the tour ends).
- Suite after 23.2: **356 passed, 1 skipped, 1 xfailed**.

## 24. Twelfth session, 2026-12-19 (docs-code consistency; UNSCORED; DRAFT)

No MuJoCo simulation, compile or rendering; no frozen path, main-tree file or `pilot_r2` run / log file touched.

### 24.1 Docs-code consistency audit and test (`FACT`, `test_d49_docs_consistency.py`, 13 tests)

Every `file:line` citation (colon form, `:N` continuations, and the "file.py N-M" form of
`REAL_EXECUTOR_INTEGRATION.md`), every quoted `NAME = value`, backticked `module.attr` and file name, the G-id list
and the quoted test counts in draft v1, the brief, the one-pager, STATUS, this README and
`REAL_EXECUTOR_INTEGRATION.md` were checked against HEAD. The test keeps a registry (`ANCHORS`, 161 distinct citations: D49
code, D49 documents, D48 and other repository documents, the frozen G4 files read-only) of the token each citation
must find on its cited line(s); an unregistered citation, a moved line, a constant whose quoted value differs from the
module-level value (an open decision's named option is allowed), a missing attribute or file, a G-id outside the brief's
list or a stale count fails. Citations of files not on this branch (`main`'s DECISION_LOG P-188 / P-201 lines, the
`g4-freeze-prep` candidate, the G5 branch) are listed with the date they were checked by hand; v0 is frozen as a file.
Two self-tests feed the checkers a synthetic stale citation and drifted constants.

Mismatches found and fixed (documents changed to match the code; no code was wrong):

| # | Where | Was | Now |
|---|---|---|---|
| 1 | draft v1 body (§0-§9, change log) | 37 D49 code citations at pre-IR-11 / pre-v1-revision lines (e.g. `integrity` cited at line 407 of `g6_integrity.py`, `G6_FROZEN` / `REAL_EXECUTION_ENABLED` / `RETRY_MAX_TOUR_IN_FORCE` at lines 89 / 90 / 95 of `g6_exec.py`, `NO_RECORD_RULE` at line 373 of `g6_verdict.py`, `compare` at line 1055 of `g6_rescore.py`, `PATHS_DISAGREE_RULE` at line 104 of `g6_integrity.py`, which is `G6_BLOCK_BOUND`) | re-pinned to lines 433, 91 / 92 / 97, 393, 1107, 109; §13 now points at the rule lines, not at the option tuples above them |
| 2 | draft v1 §2.1, change-log row 11 | "18 pinned files", "6 package files" | 19 / 7: `record_order.py` (IR-11) is in `CODE_FILES` |
| 3 | draft v1 header and §9.2 | decisions G-1..G-31; no G-32 / G-33 rows | G-1..G-33, rows added with the code behaviour today |
| 4 | draft v1 §9.2 G-12, G-15, G-24 | "after PR2 ends"; "R once S complete"; no (iv) | after P-201's queue (IR-9); R-after-S timing under G-29; (iv) next-ranked trial (as the brief) |
| 5 | draft v1 §1.2, STATUS | DECISION_LOG gate lines 290-292 / 292 without the branch | this branch 290-292; `main` 291-293 (P-201 shifted them) |
| 6 | brief §2 G-29, §7.1, §7.2, §7.5 | draft v1 lines 213, 251, 50, 195-196, 89 (stale) | lines 233, 276, 65-66, 215-216, 105 |
| 7 | brief G-11 / G-32 | per-solve wall cap in both rows | G-11 points to G-32 for how the cap acts inside a tour |
| 8 | STATUS | integrity 44, re-scorer 27, re-run 21 tests; dry verdict "31 fields" | 56, 30, 27 (collected at HEAD); 39 fields (`results/d10_dry_verdict_2026-12-19.json`) |
| 9 | README contents | stopped at §19; "G-1..G-28" | one row for §19-§24 (kept on one line so README line citations do not move); G-1..G-33 |
| 10 | README §20.3 | "31 fields compared" (eighth-session text) | note: 39 since the tenth-session regeneration |

### 24.2 Decision sheet (`G6_DECISIONS_SHEET.md`, `PROPOSAL`)

Every open G-id of the brief, sorted by when the answer is first needed: A before the S1 compile (G-12, G-25, G-2,
G-4, G-19, G-20, G-11's S1 cap), B before the first G6 start (G-9, G-33, G-32, G-7, G-13, G-14, G-10, G-11's S2-S3
cap), C before the freeze of the G6 pre-registration (G-31, G-28, G-1, G-3, G-5, G-6, G-8, G-11's block cap, G-15,
G-18, G-22..G-24, G-26, G-27, G-29, G-30), D later (G-16, G-17, G-21). Each row: one-line options, the brief's
recommendation and the code behaviour today; G-9, G-28, G-31, G-32, G-33 are marked as also touching G4. The
consistency test checks its constants and that it lists every G-id.

### 24.3 S1 short-scramble pilot plan (`S1_PILOT_PLAN.md`, `PROPOSAL`; `s1_pilot_dryrun.sh`)

The first real G6 activity proposed for after G4 sign-off: Part 1 = the S1 compile of the 10 S0 specs (feasibility
only); Part 2 = N = 3 stage-S solves from dev seeds 52000-52002 (draws 752000-752002, not planned yet: their scrambles
stay unseen until the G-7 row) at c = 1, one R10 re-run, verdict and combined verdict. Gated on G4 sign-off, P-201's
queue, the decision sheet's sections A / B, approval rows and six tool gaps found while writing it (`FACT`): no real
runner path (T-1), no G4-freeze pin (T-2), the S1 launcher pins only the S0 spec hashes (T-3), no trial-list builder
for dev seeds (T-4), the G6 block is not in the seed registry (T-5), the adapter never checked on a current-executor
record (T-6). Estimates (`INFERENCE`, README lines 455-459 and D48): about 4.2-5.6 CPU-h of compile and 14-16 h quiet /
19-22 h busy wall; peak RSS per tour 754-1,034 MiB (memory gate ≈ 3.0 GB free). Stop rules S-1..S-8 (no
outcome-dependent stop; N fixed); continuing needs a VALID run, a bit-for-bit R10 and measurements within 1.5 × of the
estimates, not a pass (≈ 21 % chance of ≥ 1 pass in 3 at D10's per-op rate).

`s1_pilot_dryrun.sh OUTDIR` ran every command of the plan in the mode that is safe today, one process at a time
(about 50 s; transcript `s1_pilot_dryrun/transcript_2026-12-19.txt`, paths shortened): exits 2 / 2 / 0 for the
launcher (R1, R2, fake checkout), 0 for the compile `--dry-run` (480 ops, 3.23-4.29 CPU-h), 0 for spec verify and the
skeleton dry run, 2 for the runner on an uncompiled list, 0 for the runner dry run on the compiled fixture list, 2 for
the real start and the real re-run (`REAL_EXECUTION_ENABLED = False`), 0 for the FAKE-executor chain (combined
REPORTED 2/6), 4 for the CLI verdict / combined on that folder (INVALID: synthetic commit, expected), 4 for R10 compare
without a re-run (NOT_REPRODUCED). It is a recorder, not a test; the suite does not run it.

## 25. Thirteenth session, 2026-12-19 (the user's decisions P-202 applied; UNSCORED; DRAFT)

`FACT`: `DECISION_LOG.md` row P-202 on `main` (commit 085334c), approved 2026-12-19 ("all approved"), item (3): G6
design rules for the pre-registration draft, not in force. Applied here with tests written first; fake executor only;
no MuJoCo simulation, compile or rendering; no frozen path, main-tree file, VALIDATION_PLAN or DECISION_LOG text
changed. Suite: **395 passed, 1 skipped, 0 xfailed** (was 369 / 1 / 1).

**G6 gate statement (G-31 b):** this design (recoloured start, simulator-truth input) does **NOT** meet the
VALIDATION_PLAN G6 gate as written; G6 cannot be signed off on it alone; the gate text is amended only if the user
later asks. Code: `rubiknetic.g6.recolour.REPORT_WORDING["gate_status"]`, carried as `g6_gate_statement` in every
primary (`g6_exec.run_verdict`, also in the kept verdict text) and combined verdict. Tests:
`test_g31_gate_statement_is_in_the_report_wording`, `test_every_verdict_carries_the_g31_gate_statement`.

| Decision | Code change (`FACT`) | Tests |
|---|---|---|
| G-28 / G-26 c | `g6_integrity.H3_DISCONTINUITY_RULE = "fail_solve_and_flag"`: a cube-state discontinuity is no longer a run-level cause; the solve already fails on 5.2 state (per turn) or 5.4 final-state (end) in both scorers; `discontinuity_report` adds `flag_for_review` and says the flag starts an RCA and never changes the verdict, and that only positive audit evidence voids a run. `recolour_record` returns the new status `STATE_DISCONTINUITY` when the geometric cube from the observed moves ≠ `final_observed_state` while cubie and facelet paths agree, so `PATHS_DISAGREE` means only a cubie / facelet disagreement (`PATHS_DISAGREE_RULE = "invalid_run"`, unchanged). The re-scorer has its own copy of the rule, lists `state_discontinuities` without a run-level cause, and `compare` checks both lists (one more compared field: the dry-verdict report now has `"fields_compared": 40`, regenerated). The combined verdict carries `flagged_for_review` and `review_flags` | probe IR-4 (now an ordinary test: run scored, solve fails, one event, combined REPORTED and agreed); integrity: per-turn and end discontinuity, decided-constant test, superseded option a still voids; recolour: `STATE_DISCONTINUITY`, `PATHS_DISAGREE` only for a cubie / facelet disagreement; re-score: flagged trial in both scorers, copy check, flag disagreement → RERUN_REQUIRED |
| G-31 b | statement above | above |
| G-30 a | none needed: the attempt registry (IR-2) already declares every first start, refuses a scored re-attempt over the same list ("a re-attempt needs a new revision and a fresh registered seed sub-block"), makes any later folder over the list INVALID and lists every attempt in each verdict (attempt 1 stays the result of record). Comments now say DECIDED | `test_g30_decided_every_attempt_declared_and_reported_never_best_of` (+ the IR-2 tests) |
| G-29 b, m = 1 | `g6_exec.futility_problems(doc, stage_s_verdict)`: for lists in `FUTILITY_MODES = ("scored",)` with stage-R (`uniform_state`) trials, refuses unless the list is stage R only and the given stage-S combined verdict is REPORTED, contains stage S (`random_moves`) only, is attempt 1 over a pinned registered list and has ≥ `FUTILITY_MIN_STAGE_S_PASSES` = 1 PASS; `execute(..., stage_s_verdict=)` applies it at every start (refused before anything is written). `futility_abandonment` reports an abandoned stage R: every registered trial a never-started failure (G-27), run ended, reason stated | `test_d49_futility.py` (18) |
| G-24 (iii) | `g6_rerun.RERUN_MISMATCH_RULE = "invalid_run"`: a genuine R10 mismatch makes the combined verdict INVALID, with `rerun_statement`; a no-record case alone stays RERUN_REQUIRED, never INVALID (G-24 (iv) open, as brief §7.4); (i) subset rule and (ii) k unchanged placeholders | rerun: non-deterministic fake → INVALID; decided-rule test with the superseded option; no-record case under both rules |

Limits and points for the user (`INFERENCE` / `PROPOSAL`):
- G-29 scope: the rule is enforced for scored lists only; preparation (smoke) lists such as the S1 pilot's are outside
  it (`PROPOSAL`; `FUTILITY_MODES` is one constant). Because nothing is frozen, `REGISTERED_LIST_SHA256` is empty and a
  scored stage-R start is refused on the pin as well.
- G-24 (iii): a re-run folder that fails its own integrity check (e.g. a stray file) is listed as a mismatch, so it
  also voids the run; with G-30 a second R10 re-run is a repeat attempt, so such an operator error cannot be repaired
  by re-running. Whether that is intended is for the user.
- G-28 c: the failure-reason label of a discontinuity (recommended `CONTACT_SLIP` / `state_discontinuity`) is still
  under G-6; today the G6 rule table labels it like any failed solve.
- G-26: P-202 records option c; the code keeps run INVALID for a genuine cubie / facelet disagreement, as the brief's
  recommendation "b + c" said.

## 26. Fourteenth session, 2026-12-19 (G4 reason-mapping readiness; P-202 clarifications; UNSCORED; DRAFT)

No MuJoCo simulation, compile or rendering; no frozen path, main-tree file, DECISION_LOG, VALIDATION_PLAN or master-spec
text changed; no `pilot_r2/run` or `logs` file read. Suite: see `STATUS.md`.

### 26.1 G6 under both G4 Appendix A reason mappings (P-202 (2); `g4_reason_mode.py`, `test_d49_g4_reason_mapping.py`)

`FACT`: the user approved under P-202 (2) the G4 reason mapping of `docs/G4_REASON_MAPPING_PROPOSAL.md` (branch
`g4-postpilot-prep`, de3e15f; read only), to be applied at the G4 freeze. It changes only the G4-table reason of a
stopped clean tour, which G6 reports as its SECONDARY reason (`reason_g4_table`, `secondary_g4_table`), and (part B)
the within-section order of `first_failing_criterion`. `FACT` (run at `66d4872` in a patched scratch copy before any
change): 18 G6 tests failed under A + B: the 16 `OTHER` pins the proposal lists (`test_d49_reasons` 15,
`test_d49_verdict` 1), `test_d49_dry_verdict` (`reasons_g4_table`) and the rule-table citation test (criteria.py lines
moved by 38 / 41); the docs citation test also reported six moved criteria.py citations in this README.

How it is solved (`FACT`, tested):
- `g4_reason_mode.mapping_of` names the mapping the loaded criteria implement: the version markers (`reason_detail`,
  `STOP_REASON_TABLE`, `CRITERION_ORDER`) and two behaviour probes (a synthetic A7d stop; two 5.2 ids in reverse text
  order) must all agree, otherwise `MappingUnknown` (part A without part B is refused, tested).
- Explicit expected values for each mapping, nothing loosened: D10 secondary reasons PRE `OTHER` x4 (the committed
  expectation file) and MAPPED `ROBOT_COLLISION`, `HANDOFF_FAILURE` x3 (the proposal's section 4); the ten stop-rule
  cases PRE `OTHER`, MAPPED `HANDOFF_FAILURE`; dry-verdict counts; criteria.py citation lines after A + B
  (`CRITERIA_LINE_AFTER_P202_2`, eight lines; lines below 259 unchanged). `test_d49_reasons`, `test_d49_verdict`,
  `test_d49_dry_verdict` and `test_d49_docs_consistency` select them by `g4_reason_mode.in_use`.
- `g4_p202_2/reason_mapping_A.patch`, `_B.patch`: the proposal's Appendix A blocks, extracted with its awk line,
  SHA-256 pinned (`g4_reason_mode.PATCHES`; equal to the digests of the extraction in the scratchpad).
- `test_d49_g4_reason_mapping.py` (29 tests): applies the criteria.py hunks of A + B to a COPY in a temporary
  directory (`git apply` outside any repository; the worktree's criteria.py SHA-256 is checked unchanged), loads it
  under a private name, swaps it into `g6_verdict`, `g6_reasons`, `g6_integrity` for one test, and runs the D10,
  stop-rule, part-B order, dry-verdict and citation checks under both mappings. After the G4 freeze (criteria in use
  already MAPPED) the same tests run on the file in use.
- `g4_reason_mapping_copy_check.sh WORKDIR`: the whole D49 suite in a `git archive HEAD` copy with A + B applied (one
  Python process). `FACT`, run at HEAD `2c533b3` (transcript `results/g4_reason_mapping_copy_check_2026-12-19.txt`):
  mapping detected in the copy `p202_2`; **422 passed, 3 skipped** (the opt-in slow test; the part-A-alone test,
  which needs a PRE base; the C13 test that needs branch `g4-launcher-fix`, not in a copy without git data).

What else G6 reports is identical under both mappings (`FACT`, both probes and the tests): pass / fail, G6 primary
reason, rule, sub-label, op, `also`, first failed op, k/N, colour-solved.

Finding for the G4 lane (`FACT`, probe 2026-12-19): for s28148 with its stop reason replaced by `jam_stop`,
`jam_stop+R2` or an unregistered reason, the mapped G4 reason is `HANDOFF_FAILURE` (its "5.3 A7d-drop" failure remains
after the stop's consequences are skipped) while G6's primary reason is `EXCESS_FORCE`, `EXCESS_FORCE`, `OTHER`. The
proposal's section 5 sentence "on G6's ten synthetic stop-rule cases, G4's new reason equals G6's reason" holds for 7
of 10; its statement that those G6 tests fail only on the `OTHER` pin is correct. Not a defect of either rule (section
order vs first failed op, proposal section 5 "Order"); a wording point for the proposal.

At the G4 freeze (`PROPOSAL`): run `g4_reason_mapping_copy_check.sh` on the merged tree before the freeze commit
(expected: the whole suite passes in the copy); after it, the ordinary suite runs on MAPPED. If the freeze also
changes other lines of criteria.py, the citation tests report the lines to re-pin (intended).

### 26.2 P-202 clarifications for the user (brief §8.1, sheet; `PROPOSAL`, no code change)

P202-Q1 G-29 binds scored lists only (recommend: confirm). P202-Q2 a re-run folder failing its own integrity check
voids the run and G-30 forbids a second re-run (recommend: option b, one declared technical re-attempt for a closed
list of procedural causes when no record / array mismatch was found). P202-Q3 G-26 code = "c for the geometric case +
INVALID for a real cubie / facelet disagreement" (recommend: keep).

All three were decided by P-204 (4) on 2026-12-19 as recommended (§27).

## 27. Sixteenth session, 2026-12-19 (the user's decisions P-204 (4) applied; UNSCORED; DRAFT)

`FACT`: `DECISION_LOG.md` row P-204 on `main` (commit 3b9dfaf), approved 2026-12-19 ("all approved"), item (4): the
three P-202 clarifications of §26.2 / brief §8.1, decided as recommended, for the pre-registration draft (not in force).
No MuJoCo simulation, compile or rendering; fake executor only; no frozen path touched.

- (a) G-29 binds **scored lists only**. Code unchanged (`g6_exec.FUTILITY_MODES`); the comment now says DECIDED. New
  test `test_p204_a_preparation_list_is_not_blocked_and_a_scored_list_is` (`test_d49_futility.py`): a preparation
  stage-R list starts through the runner without a stage-S verdict; the same list as scored is refused under G-29.
- (b) **One declared re-attempt of an R10 re-run** (G-24 with G-30). Code: `g6_rerun.RERUN_REATTEMPT_CAUSES` (three
  pre-listed procedural causes, `stray_or_partial_file`, `wrong_launch_argument`, `host_interruption_before_first_record`,
  each matched by fixed patterns on the problem text), `g6_rerun.reattempt_problems` (allowed only if the first re-run
  failed its own folder integrity check or the manifest comparison, every problem matches a listed cause, the declared
  causes are exactly those found, no record or array differed, no selected trial lacked a record, and every decodable
  leftover of a cut write equals the original), `g6_rerun.run_reattempt` (refuses, or declares a hash-chained
  `g6_integrity.REATTEMPT_KIND` line before `g6_exec.execute` starts the re-attempt with it; a second re-attempt is
  refused), `g6_rerun.compare_runs` (the registry picks the folders; both attempts reported in `reattempt`; a
  disallowed, second or undeclared re-attempt is a mismatch, so INVALID), `g6_integrity.attempt_report`
  (`reattempt_ok`, set only by the R10 comparison; elsewhere a re-attempt line is a repeat attempt), combined verdict
  fields `rerun_reattempt` / `rerun_reattempt_statement`. `INFERENCE`: a launch with another trials file, subset or mode
  is declared over another registered list, so it is outside `wrong_launch_argument` (refused: the subset list then
  has no first attempt). 12 new tests in `test_d49_rerun.py`, written first: each allowed cause (re-attempt declared,
  REPORTED, both scorers agree, same result whichever declared folder is given), disallowed cause names and problems,
  interruption cause in a folder where a trial began, nothing to re-attempt, a differing record (refused, and INVALID
  when forced past the refusal), a differing decodable leftover, an undeclared re-attempt (INVALID; an undeclared line
  cannot start), a second re-attempt (refused; a hand-declared third line INVALID), a re-attempt line outside R10.
- (c) G-26: a cubie / facelet path disagreement **keeps the run INVALID**. Code unchanged (`PATHS_DISAGREE_RULE`);
  its comment now says DECIDED. New test `test_p204_c_paths_disagree_stays_run_invalid_decided`.

Documents: brief §2 rows, §7.2, §8 table, §8.1 (each question DECIDED); sheet; draft v1 D-6..D-8, §4, §7.6, §9.1, §9.2;
one-pager; STATUS. Line citations into `g6_integrity.py` and `g6_exec.py` re-pinned (code above them grew).

## 28. Seventeenth session, 2026-12-19 (fixes for the independent review of P-202 / P-204; UNSCORED; DRAFT)

`FACT`: every finding of `REVIEW_P202_P204_INDEPENDENT.md` (High F1; Medium F2, F3, D1, D2; Low F4, F5, D3, D4) is
fixed on this branch; the per-finding table is in the review file ("Status of the findings"). Fake executor only; no
MuJoCo simulation, compile or rendering; no frozen path touched; nothing under `pilot_r2/` read. The 7 strict-xfail
probes are ordinary passing tests now, with 10 more (`probes/test_review_p202_p204_probes.py`, 17 tests).

- **F1 (re-attempt could hide a mismatch).** Evidence outside the folder: `g6_exec.execute(..., r10_log=True)` (set by
  `g6_rerun.run_rerun` and `run_reattempt`) appends `R10_BEGUN` before each BEGUN line, `R10_RECORD` with the record and
  array SHA-256s after each write, and `R10_SEAL` with the folder's file list at the end of each start, to the attempt
  registry (`g6_integrity.append_event`; event lines name `of_attempt`, never an attempt id, so attempt counting is
  unchanged). Every comparison of a first re-run is recorded (`R10_COMPARISON`, `g6_rerun.record_comparison`;
  `run_reattempt` and the `compare` command) before a re-attempt can be declared, and the first re-run is compared as a
  finished attempt (`FIRST_RERUN_ENDED`). `reattempt_problems` refuses on any recorded or current difference, any begun
  selected trial without a record compared equal, any undecodable file named for a selected trial (anywhere, incl.
  foreign and `_interrupted/` directories), an interruption the registry contradicts, a missing folder, a folder that
  lost a sealed file or changed since its recorded comparison, or a first re-run not started by `g6_rerun`.
- **F2 (registry chain anchored only inside the file).** Heads file `<registry>.heads.jsonl` written with every line
  (`g6_integrity._append_registry`, `heads_problems`); STARTS line 1 carries `registry_anchor`; the verdict states the
  registry head. `INFERENCE` (limit): a consistent rewrite of the registry, the heads file and every affected STARTS
  file is not detected; committing the registry head to git at each declaration is a `PROPOSAL`.
- **F3 (G-29 trusted any stage-S verdict).** `g6_exec.futility_problems` needs a FINAL stage-S verdict (R10 REPRODUCED,
  nothing unresolved) of the same `block` and of the stage-S list named by the stage-R list's
  `stage_s_registered_list_sha256` (both tie fields hashed into `registered_list_sha256`); manifest `g29_admission`;
  `run_verdict` re-checks it (`g6_exec.g29_recheck`, output `g29_recheck`).
- **F4 (strict option).** A recolouring `STATE_DISCONTINUITY` that the cube_logic replay does not see is a code fault:
  `g6_integrity.colour_problems` reports a geometric `PATHS_DISAGREE`; the run is INVALID.
- **F5.** `g6_combined` CLI prints the G-31 statement, `flagged_for_review`, `review_flags`, the R10 statements,
  `unresolved`, `final`.
- **D1-D3.** Draft v1 (H3 row, D-2, D-4, D-7, §4, §5.3, §5.4, §7.6, §9.2 G-26), brief (§7.5, §8.1, §8 rows), sheet,
  one-pager and STATUS state what the code checks; the G-31 statement is now also in the R10 comparison and the
  abandonment report, and the docs list where it appears (not the re-scorer's own result).
- **D4.** `g4_reason_mode.MAPPED_D` (`p204_3`, parts A + B + D; marker `STOP_RULES_NAMED_FIRST`, jam-stop probe);
  `g4_p202_2/reason_mapping_D.patch` byte copy of `g4-postpilot-prep:experiments/E9_scored_g4/patches/09_reason_mapping_D.patch`
  (SHA-256 `7423d6aa…` pinned); `STOP_CASE_G4_REASON[mode][case]`; `g4_reason_mapping_copy_check.sh` takes `PARTS=ABD`.
- Suite: **478 passed, 1 skipped, 0 xfailed** (was 445 / 1 / 7). Citations into `g6_integrity.py`, `g6_rerun.py`,
  `g6_exec.py` and draft v1 re-pinned (code and text above them grew).

## 29. Eighteenth session, 2026-12-20 (robot-cost-aware solution choice, P-205 (3); DEVELOPMENT; UNSCORED; DRAFT)

The user's decision P-205 (3) (a layer choosing, among near-shortest solutions, the one with the fewest handoffs /
regrasps; development only until pre-registered) is prototyped offline; full write-up `COST_AWARE_SOLVE_STUDY.md`.
New files: `src/rubiknetic/g6/candidates.py` (candidate pool: the solver's public `solve_many` continued past the first
solution, plus commuting-order variants of every solution; each candidate checked in both cube models; `solver.py`
untouched), `cost_choice.py` (planner-only robot cost over the G4 round-2 allowed set, deterministic choice, study
CLI restricted to the D49 draw range 880000-880999), `test_d49_cost_choice.py` (11 tests), results
`results/cost_aware_solve_study_2026-12-20.json`. Not in `CODE_FILES`; nothing in the runner or verdict uses it. No
compile was run: the cost is the static planner's.

`FACT` (study, 110 draws, 4,498 s, 115.6 MB peak RSS): mean ops incl. t0 first -> cost-chosen 39.0 -> 37.3 (L_s = 8),
50.4 -> 48.5 (L_s = 10), 59.0 -> 56.0 (L_s = 12), 99.4 -> 89.7 (uniform states, +0.7 moves); implied solve success
(1 - p)^ops at p = 2.0 % 13.5 % -> 16.4 % and at p = 3.38 % 3.4 % -> 4.7 % for uniform states. Every candidate passed
both cube models. `INFERENCE`: short-scramble savings come almost entirely from commuting reorders; the effect is real
but small next to per-op reliability.

## 30. Eighteenth session, part 2, 2026-12-20 (fixes for the D53 worker's findings F-1..F-4; UNSCORED; DRAFT)

The D53 worker (branch `g6-s1-tools`, `experiments/D53_g6_s1_tools/README.md` §6) found four problems in D49 files.
Each is fixed here, with tests in `test_d49_d53_findings.py`; nothing is imported from the D53 branch, and the G6
block rows used by the tests are monkeypatched fixtures, not a registration (G-7 stays open).

- **F-1 (a registered G6 block collided with itself).** `seed_audit.Entry` gained an optional `block` tag
  (`G6_BLOCK_PREFIX = "G6-"`); the rows that register one G6 block (its seed row and its draw-image rows) share it.
  `seed_audit.own_block_tags(trial_seed)` returns the tags of the G6 seed rows containing a trial seed;
  `g6_pipeline.draw_collisions(draws, trial_seed)` no longer reports those rows (every other row, including a
  foreign row overlapping the block and a row of another G6 block, still collides); `g6_runner.validate_trials` and
  `build_plan_spec` pass the trial seed. `seed_audit.check_block(..., own_block=TAG)` (CLI `check --own-block TAG`)
  lists the block's own rows under `own_registry` instead of counting them. When patch 0004 (D53) is applied, its
  seven rows need the tag (one extra argument per row).
- **F-2 (malformed spec crashed the dry run).** `g6_runner.validate_trials` checks each trial in
  `g6_runner._check_trial`; any exception (unreadable JSON, unparsable scramble moves, a non-integer or unhashable
  seed, a recolouring error) becomes that trial's problem "malformed trial, plan spec or plan (...)", one entry per
  trial is kept, and `g6_exec.load_g6_trials` no longer re-reads a spec that already has a problem (one-line change,
  no cited line moved), so the runner refuses with a Refusal instead of a traceback.
- **F-3 (D53 parent-side modules not pinned).** `g6_integrity.PIN_WHEN_PRESENT` lists
  `experiments/D53_g6_s1_tools/real_start.py`, `experiments/D53_g6_s1_tools/d53_common.py`,
  `src/rubiknetic/g6/seq_tour_adapter.py` and `src/rubiknetic/g6/g4_freeze.py`; `g6_integrity.pinned_code_files`
  = `CODE_FILES` + those present under the root, and `code_hashes` hashes that set. A present file is therefore in the
  manifest's code hashes, a resume refuses if one changes, appears or disappears, and the verdict reports it.
  `CODE_FILES` itself (and draft v1 §2.1's counts) is unchanged; at the G6 freeze the list moves into `CODE_FILES` or
  is emptied (`PROPOSAL`).
- **F-4 (`--base` and the attempt registry).** `g6_exec.py` (smoke / scored / verdict), `g6_rerun.py` (run /
  compare) and `g6_combined.py` take `--attempt-registry`, default the repository's `G6_RUN_ATTEMPTS.jsonl`
  (`g6_integrity.registry_path` of the repository root), whatever `--base` is; the library functions keep their
  in-process default (the registry under the plan root they are given) for the tests. `S1_PILOT_PLAN.md` §3 steps
  2.4-2.8 now carry `--base OUT_P2`; `s1_pilot_dryrun.sh` names its synthetic folder's registry explicitly (the
  2026-12-19 transcript predates this).
- Tests: 9 in `test_d49_d53_findings.py`; the docs test now knows the four D53 file names (they live on
  `g6-s1-tools`). Suite: **498 passed, 1 skipped, 0 xfailed**.

## 31. Eighteenth session, part 3, 2026-12-20 (D53 merged; patches 0002 / 0001 / 0003 applied; UNSCORED; DRAFT)

`FACT` unless marked. Branch `g6-s1-tools` (D53, `experiments/D53_g6_s1_tools/`, head `4beb9ef`: the G6 S1 tool gaps
T-1..T-6, independently reviewed in `REVIEW_D53_INDEPENDENT.md`, every finding fixed) is merged into this branch
(`git merge --no-ff`, no conflict: the merge only adds D53 files and the two package modules
`src/rubiknetic/g6/seq_tour_adapter.py` and `src/rubiknetic/g6/g4_freeze.py`). Its patches, regenerated on `f555815`,
were applied on this head, by hand where part 2 (§30) had changed the same code:

- **0002** (applied as is): `g6_integrity.CODE_FILES` gains the two package modules (12 D49 + 9 package files; draft
  v1 §2.1 and change-log row 11 updated by the patch). Hand re-base: the two modules left
  `g6_integrity.PIN_WHEN_PRESENT` (`CODE_FILES` and that list stay disjoint, as `test_d49_d53_findings.py` checks),
  which keeps the two D53 parent-side files, always present on this branch now.
- **0001** (re-based by hand; context had moved): `g6_exec.py smoke` / `scored` take `--approval`; past the unchanged
  `REAL_EXECUTION_ENABLED` refusal, `main` imports the D53 `real_start` lazily and calls its gates (approval row,
  G4 freeze pin, real adapter), then `execute`. The D53 side now passes the CLI's `--attempt-registry` (§30 F-4) to
  `execute` (`real_start.cli_execute_kw`), so a real start uses the repository's registry whatever `--base` is.
- **0003** (re-based by hand): `g6_rerun.py run` takes `--approval` and, when no refusal applies, calls the D53
  re-run gates; a D53 refusal is printed with the others (exit 2). Same registry handling.
- **0004** NOT applied (it waits for G-7). Regenerated on this head with the §30 F-1 block tag (`block="G6-dev-52000"`
  on all seven rows; status still reserved), kept as a patch file; the D53 test that needs it stays skipped with
  that reason.

`REAL_EXECUTION_ENABLED` stays False, so every real start and real re-run is still refused; nothing here has run
MuJoCo. The F-3 test now allows exactly the two lazy `real_start` imports inside `main` of `g6_exec.py` and
`g6_rerun.py` (after the `REAL_EXECUTION_ENABLED` refusal) and still forbids any module-level import of the D53 lane.

Three D49 tests read files under `experiments/E9_scored_g4/pilot_r2/` (the committed PR2 `trials.json`; the frozen
check_plans.py through `g6_compile.gate_compiled`) and are now skipped unless `RUBIKNETIC_READ_PILOT_R2=1` (not read
while the G4 round-2 pilot runs): `test_registry_matches_committed_constants` in `test_d49_seed_audit.py`,
`test_gate_compiled_on_committed_plans` and `test_run_compile_loop_and_summary` in `test_d49_compile.py`. The docs
test counts them apart from the opt-in slow test. Suite: **495 passed, 4 skipped, 0 xfailed**; the D53 suite is
recorded in `experiments/D53_g6_s1_tools/README.md` §8.

## 32. Twentieth session, part 2, 2026-12-20 (G4 block 28151-28199 refused under every seed guard; UNSCORED; DRAFT)

`FACT` (source): the G4 round-3 proposal rev 2 (`g4-pr2-rca` `d028661`, §(c), P-NEW-S), on P-208 (`main`,
2026-12-20), keeps the whole block 28151-28199 for G4: PR2 28151-28162, round 3 28163-28172, an unassigned G4
reserve 28173-28199. G6 uses none of 28151-28199 (reserved for G4 PR2/PR3 and the G4 reserve).

- Code: `g6_exec.G4_RESERVED_SEEDS = (28151, 28199)`. `g6_config_problems` (called by `load_g6_trials` and again
  by `execute`) refuses any trial seed in it under `"dev"`, `"runner_seeds"` or any other `seed_guard` value. Before
  this, `"dev"` accepted 28163-28199 because `seq_tour.SEEDS_OK` contains 28100-28199. The D53 real adapter
  (`seq_tour_adapter.SeqTourG6Executor.run_tour`) raises before `scored_tour` for such a seed (a load error, never a
  record). The new code sits after every cited line of `g6_exec.py`, so no citation moved.
- Registry (`seed_audit.REGISTRY`): 28163-28172 approved-unused (round 3) and 28173-28199 reserved (G4 reserve),
  draws 528163-528172 / 528173-528199 likewise. The dated `results/seed_audit_inventory_2026-12-19.md` is unchanged;
  `results/seed_audit_inventory_2026-12-19_SUPERSEDING_NOTE_2026-12-20.md` records what changed.
- Documents: option (i) (28163-28199 for the first preparation runs) is withdrawn in the brief §2 G-7 / §3.2, the
  sheet, the outline §8 / Q-16, draft v1 §3.4 and §11.2 / §15.1 here. Draft v0 is frozen (hash test) and keeps its text.
- Tests: `test_g4_reserved_seeds_refused_under_every_guard_mode` and `test_g4_reserved_seeds_refused_end_to_end`
  (`test_d49_exec.py`), `test_g4_block_rows_follow_round3_proposal_rev2` (`test_d49_seed_audit.py`), and in D53
  `test_adapter_refuses_g4_reserved_seeds_before_seq_tour`. The option-B patches and D53 patch 0004 still pass
  `git apply --check`.

## 33. Twenty-first session, 2026-12-22 (G4 round 3, c1 receives only, applied to G6; UNSCORED; DRAFT)

`FACT` (source, DECISION_LOG on `main`, read only): P-209..P-212 (2026-12-20) make round 3 (PR3) the last pre-freeze
G4 pilot: PR2's controller unchanged, c1 receives only (P-211 (a)), seeds 28163-28172, 10/10 rule; a G4 pass carries
"(c1 one-layer receives only, narrowed after PR2)" (P-211 (b)); if PR3 fails, no fourth round (P-210 (2)). P-213
(G7, paper venue) does not touch G6.

- **Draft v2** (`PHASE_6_G6_PREREGISTRATION_DRAFT_v2.md`, NOT IN FORCE; change log V2-1..V2-7): one declared hold c1;
  the executor is the G4 controller frozen after a PR3 pass; the G4 scope phrase beside the recolouring wording
  (`PROPOSAL` for the G6 form; enters `REPORT_WORDING` only after PR3, §10 item 9); reliability basis §6.4;
  scramble-length plan §3.1 (S1 pilot 3 solves at L_s = 10; stage S at 10; no planned rate claim); seeds; gaps and
  limitations. v1 is unchanged and now hash-frozen (`test_v1_is_kept_unchanged`, LF SHA-256 at `23bfd20`).
- **Option-B patches:** 0001, 0002, 0003, 0005 applied after `git apply --check` on `23bfd20` (no regeneration
  needed); 0004 superseded by v2 §3.2 / §5.4 (it edited v1). The constant's comments now cite P-211 (a) (same lines).
  None depends on the G4 freeze or touches a G4 frozen path (`OPTION_B_PATCHES/README.md`, update at its top).
- **c1 reliability** (`reliability_c1.py`, `results/reliability_c1_2026-12-22.json`, `test_d49_reliability_c1.py`):
  committed inputs only. PR2 c1 0/141 operations; scenarios now / after a PR3 pass (PR3 alone 0/282, an exposure
  `ASSUMPTION`; pooled 0/423, descriptive); frequentist pessimistic ends and Bayesian predictive ranges under uniform
  and Jeffreys priors; P(PR3 10/10) 33.5 % / 57.8 % (P-211 (c) quotes 0.33-0.38 for the uniform prior). Internal
  checks: p-needed values and the one-sided-bound projections equal the final PR2 result; in PR2 a tour passed exactly
  when none of its operations failed.
- **Register** `G6_OPEN_DECISIONS.md` revised: §0 answered (U-1, P-204 (1), the code part of U-2), §1 answerable now
  (U-2..U-4, S1-1..S1-3, PF-2 and the G-items independent of PR3), §2 waiting on PR3 / the G4 freeze (U-5, G-9,
  G-33, the memory gate, W-1..W-3, the S1 approval row).
- **Tests:** draft v2 checks in `test_d49_prereg_draft.py` (banner, change log, wording, decision table, §13 anchors,
  hold rule and scope phrase); the docs-consistency checker now reads v2 as well.

## 34. Twenty-second session, 2026-12-22 (recommendations for the "answerable now" G6 decisions; draft v2.1; UNSCORED; DRAFT)

No MuJoCo, compile, simulation or rendering. Under the user's standing approval (P-214 on `main`: a stated
recommendation counts as approved unless the user objects; the coordinator records each row):

- **`G6_RECOMMENDATIONS_2026-12-22.md`:** one block per item of the register's §1 (U-2, U-3, U-4, S1-1..S1-3, PF-1,
  PF-2 and the brief G-items that do not depend on PR3): question, options, one recommendation, rationale with
  evidence, the draft change, and a ready-to-paste decision-log row (status "APPROVED (USER STANDING APPROVAL,
  P-214)", number P-2xx). The register's §2 items are only restated with the reason they wait.
- **Draft v2 → revision v2.1** (same file; v0 and v1 hash-frozen): change log V2.1-1..V2.1-10, placeholders
  ⟦G-n v2.1: …⟧, §9.3 effective values. Substantive changes: the reliability quotation rule (U-3), the S1 pilot fixed
  at L_s = 10, N = 3 with a 4.53 % "do not continue" line (S1-1..S1-3), G6 item 4 claimed from stage R only (G-2),
  c = 1 with no C13 probe (G-10), the S2 seed route (G-13), the R10 no-record rule (iv) b (G-24, code pending).
- **Tests:** 3 new in `test_d49_prereg_draft.py` (v2.1 marking and scope, coverage of every register item, the S1-3
  arithmetic with exact intervals); the docs-consistency checker now also reads the recommendations file.

## 35. Twenty-third session, 2026-12-22 (P-215 follow-ups: measured test counts, D53 patch 0004, G-24 (iv) b; UNSCORED; DRAFT)

No MuJoCo, compile, simulation or rendering; one Python process at a time in WSL. The recommendations of §34 are
decision-log row **P-215** on `main` (adopted 2026-12-22 under P-214).

- **Measured counts** (`FACT`): at `5275f9b`, before any change, the whole D49 directory: 528 passed, 4 skipped
  (394 s, max RSS 237 MiB), so §34's arithmetic 525 + 3 held; D53: 100 passed, 1 skipped (142 s, 126 MiB). After
  this session: see STATUS (measured, full directories).
- **D53 patch 0004 applied** (G-7, P-215): `git apply` clean (offsets 1-18 lines, no fuzz); its seven rows (seeds
  52000-52099; draws 752000-752099 + 1000 r, r = 0..5; block tag `G6-dev-52000`) keep status `reserved`, as P-215's
  G-7 row states, and their use / source now cite P-215 (`t5_registry_check.PROPOSED_ROWS` = the applied rows; the
  patch file keeps its 2026-12-20 text as history; `test_d53_registry` compares spans, status and tag with it).
  Numbers checked against P-215: block 52000-52999, draw offset 700000, r ≤ 5, development sub-block 52000-52099,
  none of 28151-28199: no conflict. One difference, stated rather than resolved: D53 (README T-5, D53-L5,
  `s1_trial_list.registry_problems`) expected the G-7 row to flip `reserved` → `approved-unused`; P-215 says
  reserved, so the S1 trial-list builder keeps refusing 52000-52002 until a later row flips it. The rest of the G6
  block (52100-52999, pilot and registered sub-blocks) is not yet a registry row (outside patch 0004).
  `test_d49_d53_findings.py` now builds its fixture registry without the applied rows (they would double them).
- **G-24 (iv) b** (`PROPOSAL` built to the adopted rule; not active): `g6_rerun.select_for_rerun` is the one
  selection step of `run_rerun`, `compare_runs`, `run_reattempt`, the `select` command (`--out`) and the D53 real
  re-run gate (`real_start.rerun_real_start`). Under `NO_RECORD_RERUN_RULE = "next_in_stage_ranking"` it walks the
  same per-stage SHA-256 ranking (key `g6-r10-subset-v1`) and takes the first k trials whose original record file
  exists (presence only; the file is never opened); the trials ranked ahead without a record are listed
  (`skipped_no_record`, `substitutions`) and stay failures in k/N (the verdict reads the original run, unchanged); a
  stage without any recorded trial keeps rule a for its places (`stages_without_record`: a no-record case,
  RERUN_REQUIRED, never INVALID); a re-run that ends without a record stays a no-record case; a substitution is
  refused (Refusal) while the original run can still resume (fewer than `MAX_STARTS` starts and no stated stop,
  `--original-stopped`), since a later record would change the subset of record. Comparisons carry
  `substitution_statement`, the combined verdict `rerun_substitution_statement`. Under the default `"rerun_required"`
  the step returns `select_subset` unchanged. As P-215 requires, the default stays `"rerun_required"` until (iv) b is
  reviewed before the freeze (an independent review is still needed). Lines 88-119 of `g6_rerun.py` (cited) unchanged
  in position. 13 tests in `test_d49_rerun_no_record_b.py`.
- **Draft v2.1:** §9.3 and the header cite P-215 instead of "pending" / "P-2xx"; G-7 and G-24 rows updated;
  change-log row V2.1-11. v0 / v1 untouched (hash-frozen).

## 36. Twenty-fourth session, 2026-12-22 (fixes for the independent review of G-24 (iv) b; UNSCORED; DRAFT)

No MuJoCo, compile, simulation or rendering; nothing under `pilot_r3/` read (PR3 running). The review
(`REVIEW_G24_IVB.md`, APPROVE WITH CHANGES) is answered finding by finding in `RESPONSE_REVIEW_G24_IVB.md`; summary:

- **F1 (HIGH), four parts.** (1) R10 attempts are counted per ORIGINAL run: every R10 declaration names its original
  (`r10_of`: attempt id, list SHA-256, folder); `g6_rerun.r10_guard_problems` makes any ordinary R10 attempt after
  the first over the same original, whatever subset it re-ran, a mismatch (INVALID, G-30). (2) The declaration
  records the selection and the rule (`r10_selection`, via `g6_exec.execute(..., r10_log=dict)`); the comparison
  checks both against the selection now. (3) Under rule b `original_record_problems` checks the original's manifest,
  STARTS chain, LEDGER lines against record files and their SHA-256s, and records without a LEDGER line; any problem
  refuses the selection (`guarded_selection`) and is a mismatch at comparison. (4) A stop stated to a re-run step is
  written to the attempt registry (`g6_integrity.declare_stop`, kind `run_stop`); `g6_exec.execute` then refuses every
  resume of that run, and `run_verdict` / `combined_verdict` use the recorded stop (an argument that contradicts it
  is refused). New code in `g6_exec.py` / `g6_integrity.py` sits after every cited line (in-place edits keep the
  cited line numbers).
- **F2 (MEDIUM):** `select_for_rerun` refuses rule b unless `g6_verdict.NO_RECORD_RULE` and
  `NEVER_STARTED_AT_END_RULE` are both `"count_as_failure"` (`g27_problems`); a docs-consistency test checks the
  constants and the draft sentence.
- **F3 (LOW):** a stage with fewer than k recorded trials lists the trials it passes over in `skipped_no_record`,
  states itself in `substitution_statement`, and the can-still-resume refusal applies.
- **F4 (LOW):** constant comment and the comparison message say "counted as a failed solve"; draft v2.1 §7.6 states
  the chain rule and the no-record stage (V2.1-12).
- **Tests:** the review's file moved into the suite as `test_d49_review_g24_ivb.py` (15 tests; markers changed only:
  F2 x2 and F3 ordinary; F1a, F1b, F1c strict xfail with `raises=Refusal`, since the fix refuses their set-up step);
  7 new author tests in `test_d49_rerun_no_record_b.py` (20); 1 in `test_d49_docs_consistency.py`.
  `NO_RECORD_RERUN_RULE` stays `"rerun_required"` until a second independent review.

## 37. Twenty-fifth session, 2026-12-22 (changes for the second independent review of G-24 (iv) b; UNSCORED; DRAFT)

No MuJoCo, compile, simulation or rendering; nothing under `pilot_r3/` read (PR3 running). The second review
(`REVIEW2_G24_IVB.md`, APPROVE WITH CHANGES) is answered in `RESPONSE_REVIEW2_G24_IVB.md`; summary:

- **C1 (R2-1):** every G6 attempt logs each record in the attempt registry (`run_record` lines; R10 re-runs keep
  R10_RECORD) right after its LEDGER line; a record left unlogged by a crash is logged at the next start (`late`).
  `g6_integrity.logged_record_problems` (missing, changed or twice-logged record) makes the verdict INVALID
  (`check_reproduced`, both rules), refuses a resume, and under b refuses the selection (`original_record_problems`
  with the registry). The consistent deletion of R2-1 is now REFUSED / INVALID.
- **C2 (R2-3):** `combined_verdict` uses one registry; a different `rerun_attempt_registry` is INVALID
  (`registry_problems`); without one the re-run uses the original's.
- **C3 (R2-7):** a stated stop is written only after every check (`guarded_selection`), and by `run_rerun` /
  `run_reattempt` immediately before the declaration (`g6_exec.execute(before_declare=...)`); `g6_rerun.py stop`
  records a stop with no re-run.
- **R2-6:** a resume checks the registry chain and heads (`g6_integrity.registry_problems`). **R2-9:** under b an R10
  folder declared without `r10_of` / `r10_selection` is a mismatch.
- **Limit** (both rules): a consistent rewrite of the registry and its heads file is not detectable from files
  (`g6_integrity.LIMIT`; draft v2.1 §7.6, §12, V2.1-13; one-pager); `PROPOSAL`, not built: commit the registry's
  head SHA-256 at each start and end.
- **Tests:** the review's file moved into the suite as `test_d49_review2_g24_ivb.py` (21 tests; markers and the
  docstring changed only: R2-1, R2-3 x2, R2-7 ordinary; R2-1 facts, R2-1 control, R2-6, R2-9 strict xfail with
  `raises=`, since they assert the behaviour before C1 / R2-6 / R2-9); 20 new tests in `test_d49_review2_changes.py`
  (6 crash points between record, LEDGER line and registry line, each resumed honestly).
- **Existing tests adjusted for C1 / C2** (no weakening of what they check): tests that emulate an executor-written
  record by editing a record and its LEDGER line also re-log it (`d49_relog_testsupport.relog`, TEST SUPPORT ONLY: the
  consistent registry rewrite of the stated limit) and copy the plan root first, so the shared registry is never
  changed; tests whose re-run used a second registry now declare the original and the re-run in one registry
  (`test_d49_rerun.py`, `test_d49_rerun_no_record_b.py`, the P-202 / P-204 probes); `test_tampered_rerun_record_*`
  now also expects the re-run folder INVALID (C1 finds the edit). A re-run whose subset is the whole list keeps its own
  registry in two tests: over one registry it is a G-30 repeat of the original (same registered list), an edge case
  stated in the response (section 6). `NO_RECORD_RERUN_RULE` stays `"rerun_required"`.

## Draft v3.1: go rule program, crash counts, and a test that crashes a real process (2026-12-23)

- **`g6_go.py --trials LIST ...`** applies the go rule to the current set of seven preparation solves. It takes every preparation run from the one attempt registry of the repository, reads the records itself and
  refuses missing, altered, unregistered, repeated or extra ones, another hold, and runs that differ in code or settings. It prints the earlier set, the crashes, the counts and "go" or "stop", and writes one result
  file per set beside the registry. A scored list must name that file's SHA-256; the start compares code, settings and hold.
- **Before a run:** `g6_go.py --announce LIST` writes the list into the registry. Commit the registry and its heads file (`experiments/D49_g6_offline/results/`) and push. The start refuses otherwise.
- **The first machine runs:** `g6_go.py --announce LIST --machine-check`, before the first preparation list. Shown, never counted; their seeds and scrambles are never used again.
- **Run G6 from one folder and one branch only.** Two copies that both add entries and push them block the start for good.
- **After a repair:** `g6_go.py --new-set` with the defect, the record and the changed function. **Every further set needs a row of the user.** Only the final camera code does not: `g6_go.py --new-set --camera`,
  once, after a "go".
- **The user's row** in the committed decision log is his own yes. The assistant never writes it under P-214. The program looks for these words and this last cell:
  `| P-NNN | ... explicit yes of the user to preparation set 2, not under P-214 ... | **APPROVED (USER DECISION yyyy-mm-dd)** |`. The last row about the set counts.
- **The report shows every announced solve** and what became of it, also withdrawn lists.
- **Every report begins with the crashes** (`crashes`): of our own, from outside, unproven. Counts of passes come after.
- **DO NOT RUN WHILE A PILOT OR A SCORED RUN IS ACTIVE: `test_A1_own_segfault_beside_another_process_kill`** (`test_d49_review_v31_code.py`). It ends a real process with a segmentation fault. Windows keeps only
  the newest ten crash dumps, so the test can overwrite the dump of a real crash. It runs only on request, when the environment variable RUBIKNETIC_REAL_CRASH is set to 1. The reviewer's old copy
  in `review_tests/` had no such switch and was deleted, as the closure check asks. No other test here crashes a process; some end a helper process with the kill signal, which leaves no dump.

### When a program refuses: what to do

"Registry" means both registry files. "Push" means: commit them and push the branch. Everything typed here stays in the registry and in the report.

| The refusal says | What to do | What is disclosed |
|---|---|---|
| entries that are not committed; the server's branch does not hold them | push | nothing new |
| the server's branch has commits that are missing here | `git pull --ff-only`, then repeat | nothing |
| its history cannot be read (other cause) | restore the network or git, then repeat. There is no way without the server | nothing |
| not the beginning of the present file | commit the last good registry again (`git checkout COMMIT -- FILES`) and push. A committed damaged version does no harm then: only lines that are no entries may be missing. If real entries were lost, there is no way back | the damaged lines, in every report |
| this list is not announced | `g6_go.py --announce LIST`, push | the list and its solves |
| the code has changed since this list was announced; not that of the first run | file edited by mistake: set it back (a freeze switch or a comment does not matter). List not started yet: `--withdraw LIST --reason "..."`, then announce it again, push. After a repair: `--new-set` | the withdrawal with its reason, or the repair |
| announced and never run; "no decision yet" | run these solves with their own seeds, solution and plan, in the same list or in a corrected one. If they shall not be run: a row of the user with "explicit yes of the user to not running list" and the first 12 characters, then `--withdraw LIST --reason "..." --decision P-NNN` | every announced solve, the reason, the row |
| a solve announced before has another solution or plan here | announce it with the first solution and plan. If they were wrong: the user's row for the first list, as above | both lists, the row |
| a machine check is possible only before the first preparation list; its seed, draw or scramble is never used again | use another draw, or run the solve as a preparation solve | the machine checks |
| announced in an earlier set | `--withdraw LIST --reason "..."`, then announce it again, push | the withdrawal with its reason |
| a list is missing, given twice, or belongs to no run of the set | give `--trials` exactly the lists of all runs of the current set | nothing new |
| another attempt registry is refused | leave the option out: the program finds the registry itself | nothing |
| nothing to end: the set has no run | withdraw its lists, then announce them again on the new code | the withdrawals |
| planned changes of the code are missing | build and test them. There is no other way | nothing |
| record(s) are there, more are needed; a run is not finished | finish the run, or announce and run another preparation solve | every run |
| too many solves, or a seed used twice | this set cannot be decided: end it (new set) | the whole set |
| the code has uncommitted changes | commit the repair, then `--new-set` | the commit |
| the code has not changed; the function did not change; not a solve of the set | name the real defect, record and function. A comment is no repair | the repair |
| **a run is INVALID, damaged, or has other settings, and no code was wrong** | first restore the file. If that fails: a row of the user that also says "without a repair", then `--new-set --defect "..." --record TID` | the damage, the row, the whole earlier set |
| this needs a recorded decision of the user | the user's row in the words above. It also quotes the SHA-256 of the result of the set that ends, or says "set 1 is complete but has no result"; the refusal names what is missing | the row, the repair, the earlier set |
| scored start: code, settings, hold or robot files differ from the preparation solves | set them back. If the change is wanted: a new set (`--camera` for the camera code) | the new set |

A scored start that names later preparation runs asks for them in `runs_after_go` of the registered list. A decided set is final: no command changes it.

### Planned code that needs no simulator (2026-12-23)

- **First attempts:** every verdict shows k1 (passes on the first attempt) beside k, with an interval and the names of the solves. Both scorers count it and must agree.
- **Started trials:** passes over started trials stand beside k of N, without a rate. k of N stays the result.
- **Stop of stage R:** if the first ten registered solves all failed, the runner begins no further one. It writes the stop into the attempt registry; every verdict shows it (`stage_r_stop`).
- **Wording:** the gate statement now says that the executor never receives X.
- **Pinned files:** `g6_compile.py`, `s1_compile.sh` and `run_logged.sh` are in every manifest.
- **Seeds:** the whole G6 block is entered in `seed_audit.py`.
- **For the user:** `G6_TWO_DECISIONS_G32_G9.md`. Tests: `test_d49_planned_code.py`.

### From preparation to the last verdict: the commands (2026-12-24)

`test_d53_whole_path.py` walks this path once with replayed records. After every step the attempt registry is committed and pushed.

0. plan files of approved seeds: `s1p2_preflight.py specs --seeds ... --seed-decision P-NNN --out DIR` (the only command for G6 seeds: it uses the solver rule of each stage), compile with `s1p2_compile.sh`,
   then the preparation lists with `s1_trial_list.py`. **With cameras** nothing is compiled beforehand; the lists come from `g6_practice_camera_list.py`
1. `g6_go.py --announce LIST`, then `g6_exec.py smoke --trials LIST --out RUN --base BASE --approval P-NNN` for each preparation list
2. `g6_go.py --trials LIST ... --base BASE`
3. the registered lists, before the freeze: `g6_registered_list.py --stage S --choices P-NNN --out S.json`, then the same for R with `--stage-s-list S.json`; each is checked by
   `g6_list_check.py`. With anything missing nothing is written; `--preview` shows what is missing, in a file that cannot be started. Then the freeze: the five switches, with both lists pinned
4. stage S: `g6_go.py --announce`, `g6_exec.py scored`, `g6_rerun.py run`
5. `g6_combined.py --out RUN --trials LIST --rerun-out AGAIN --base BASE --write S_VERDICT` writes the whole verdict and logs its SHA-256
6. stage R: `g6_go.py --announce`, `g6_exec.py scored ... --stage-s-verdict S_VERDICT`, `g6_rerun.py run ... --stage-s-verdict S_VERDICT`
7. `g6_combined.py` as in step 5

If a first re-run was spoilt by one of the listed causes: `g6_rerun.py reattempt --first-rerun-out AGAIN --cause NAME ...`, once. A start that is refused before the declaration does not use it up. **If this second re-run is interrupted, continue it with `g6_rerun.py run`** and the same `--out`, `--rerun-out` and `--trials`, not with `reattempt`.
If stage R says that the verdict file was "edited, from another registry, or replaced by a later one": use the file that was written last, or write it again under a new name. A resume keeps the file of its first start.

### Lists for the camera route (2026-12-24)

- A list with `start_source: "camera"` holds no solution, no plan and no compile summary. Built by `g6_registered_list.py` (route camera). The route is part of the SHA-256 that the freeze pins.
- During the solve the runner writes one folder for each attempt in `RUN_camera`: the requests to the reader, the pictures it was given, the reading, the planning result, the plan, and the start that names all of them. The reading is logged in the attempt registry before anything is planned, the start before the arms move on.
- `g6_integrity.py` and, with code of its own, `g6_rescore.py` check these files. A missing, late, edited, swapped or repeated reading, or a plan that does not come from it, makes the run INVALID. A wrong or missing reading is a failed solve.
- **No such list can be started for real today:** `g6_camera_g5.py` lists the six parts that are still owed, the guarded separate process first; each refuses. A registered list also needs the row "G5 SIGNED OFF: PASS".
- Tests use stand-ins (`g6_camera_standin.py`). A real start, a registered run and the go rule refuse them, and a verdict over them is never final. Tests: `test_d49_camera_run.py`, one solve in `test_d53_whole_path.py`.
