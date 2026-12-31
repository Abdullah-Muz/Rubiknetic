# How `g6_exec.py` will call the frozen G4 executor (DRAFT; UNSCORED; NOT IN FORCE)

Written 2026-12-19 (eleventh D49 session), branch `g6-offline-tools`. **Nothing here has run against MuJoCo.** No
frozen file was edited. The G4 runner `experiments/E9_scored_g4/run.py` and the executor
`experiments/D28_g4_planner/seq_tour.py` were read as text with `git show main:<path>`. Both are byte-identical to
this branch's copies (`git diff main HEAD -- <path>` is empty). Record format comes from the six committed D10 records
`experiments/E9_scored_g4/pilot_d10/run/results/D10/s2814[5-9].json, s28150.json`, read-only. No `pilot_r2` file was
read. Labels: `FACT` (source given), `INFERENCE`, `ASSUMPTION`, `PROPOSAL`.

Code behind this document: `g6_adapter_contract.py` (the field table and `contract_report`) and
`test_d49_adapter_contract.py` (the contract test over the D10 records). The adapter itself
(`g6_exec.SeqTourG6Executor`, `g6_exec.run_job`) already existed. The only change this session is IR-11's
`g6.execution_order` (README §23.1).

## 1. How G4 calls the executor today (`FACT`)

| Step | G4 (`run.py`, main) | Lines |
|---|---|---|
| Adapter | `SeqTourExecutor`: imports `seq_tour` from `experiments/D28_g4_planner` in the worker only. It checks that the P-185 interface (`reset_phase`, `simulation_started`, `scored_tour`, `RUNNER_ENV`) exists and that `seq_tour.RUNNER_ENV == run.RUNNER_ENV` | run.py 446-504 |
| Entry point | `seq_tour.scored_tour(seed, hold, plan_path, fault, fault_op, scored_seeds)`. It runs `run(seed, hold, plan_path)` with the default `stop_after` (the whole plan) and returns `(record, arrays)` without writing any file | seq_tour.py 1251-1269 |
| Seed guard | `run` asserts `seed` is in `SEEDS_OK = ((29875, 29899), (28100, 28199))` or in `SCORED_SEEDS`. `scored_seeds` widens the guard only when `RUNNER_ENV = "E9_SCORED_G4_RESULTS"` is set in the worker's environment | seq_tour.py 90-92, 279, 1259-1264 |
| Retry budget | `RETRY_MAX_TOUR = 3` (module constant; recorded in `online_rules.retry_max_tour`) | seq_tour.py 121, 307 |
| Record | One dict built by `run` (fields: §3). `split_arrays` pops `_trace` / `_signals` into `{"trace": {"tr", "phases"}, "signals": {...}}` | seq_tour.py 293-314, 1111-1216, 1231-1240 |
| Worker | `run_job`: up to `LOAD_ATTEMPTS = 3` tries for load errors (before the first control step). After that step, MemoryError and OSError are interruptions and any other exception becomes `exception_record`. The record goes through a JSON round trip, then `metadata()` and the host fields are added | run.py 532-589 |
| Files | Parent only: arrays, then the record (`array_files` with SHA-256), then one LEDGER line. Each file is written as a temporary file, fsynced, then `os.link`ed | run.py 684-710 |

Order inside the record (`FACT`, seq_tour.py 486-503, 1172-1205): `phases[name]` is set when a phase ends, and
`poses` / `pose_t` (which become `phase_end_core_pose`) are set in the same call. `logs[k]` (`handoff_logs`) and
`turns[tag]` (`turn_logs`) are filled as the operations run. Each object's insertion order is therefore its execution
order, which is what `criteria.turn_entries` assumes. `carry_logs` is keyed by op index (`str(i_op)`), so its order can
be recovered from its keys, and the criteria read it by key (criteria.py 743-770).

## 2. The adapter boundary for G6 (`PROPOSAL`; code exists, never run for real)

```
g6_exec.execute (parent) ──spawn──> g6_exec.run_job (worker) ──> SeqTourG6Executor.run_tour
                                         │                           └─> seq_tour.scored_tour(seed, hold, plan_path,
                                         │                                fault=None, fault_op=None, scored_seeds)
                                         └─> JSON round trip; G4-named metadata + host fields; g6 block;
                                             g6.execution_order  ──> R4.write_trial_files (G4 run.py, read-only)
```

Rules:

1. **Frozen files are called, never changed.** `SeqTourG6Executor` (g6_exec.py 701-753) imports `seq_tour` exactly
   as G4's adapter does and calls only its public P-185 interface: `reset_phase`, `simulation_started`,
   `scored_tour`, `RETRY_MAX_TOUR` (read), `TR.MagnetSystem.uninstall` (teardown) and `TA.H.M4.table_path`
   (artifacts). It does not monkey-patch, subclass or set module globals. The only process-level input besides the
   arguments is the environment marker `E9_SCORED_G4_RESULTS`. `execute` sets it to the G6 results folder
   (g6_exec.py 534-537) for its own process tree. `seq_tour` reads it only when `scored_seeds` is passed, which
   happens under `seed_guard = "runner_seeds"` only (g6_exec.py 474). The G4 runner's own helpers (file primitives,
   resume, memory wait, `exception_record`) are loaded read-only from source by `d49_readonly.g4_runner()`. Nothing
   is written next to a frozen file. A test checks that the call uses the frozen signature's keywords and that the
   G4 metadata names are unchanged (`test_real_adapter_calls_the_frozen_entry_point_with_its_signature`, static
   parse).
2. **The mapping is `run_job`** (g6_exec.py 291-347). Executor record, then JSON round trip, then a clash check (the
   executor may not carry runner fields or `g6`), then G4-named metadata (`metadata()`: the same 12 names as G4
   `run.py`; only `runner` differs), then host fields, then the `g6` block. The block holds the plan-spec fields
   (`record_block`), the config fields (seed guard, retry budget, estimate, per-solve wall cap) and the fields derived
   from the executor record (`retry_budget.record` from `online_rules.retry_max_tour`, `over_per_solve_wall_cap` from
   `wall_s`, and `execution_order` from the objects' insertion order, review IR-11).
3. **Executor values are copied unchanged.** The contract test checks that every executor value in the six G6
   records is byte-equal (canonical JSON) to the D10 value. The exceptions are `seed`, `hold` and `plan`, which the
   fake executor replaces with the fixture trial's values.
4. **After the G4 freeze** (`PROPOSAL`, decision G-33 below): the G6 manifest already records the G4 FROZEN_PATHS and
   refuses a dirty frozen tree (g6_exec.py docstring). In addition, the G4 freeze commit would be pinned, and every G6
   start would refuse unless `git diff --quiet <G4 freeze commit> HEAD -- <G4 FROZEN_PATHS>` holds. The adapter
   contract test would be re-run at that commit (its static parses read the frozen sources).

`INFERENCE`: importing `seq_tour` writes `experiments/D28_g4_planner/__pycache__/`, exactly as the G4 runner does.
`__pycache__/` is git-ignored (`.gitignore:8`), so the frozen-path porcelain check does not see it.

## 3. Field mapping: D10 records → G6 record (`FACT`, `contract_report` over the six D10 records)

Full table: `g6_adapter_contract.py` (`EXECUTOR_FIELDS`, `RUNNER_FIELDS`, `FILES_FIELDS`, `EXCEPTION_FIELDS`,
`LEGACY_FIELDS`, `G6_BLOCK_FIELDS`, each with the G6 consumers that read it). The test records which fields each
consumer reads (both scorers on the six adapted records) and checks that every field read is in the table.

| Source | Fields | From the D10 records |
|---|---|---|
| executor (`seq_tour.run`) | 46 | **45 derivable** (present in all six). **Missing: `carry_logs`** (D10 ran at `e3fa63b`, before the D42 executor added it, P-193..P-195; the current seq_tour writes it, seq_tour.py 1113-1149) |
| runner (G4 names) | 19 | 18 present. **`mem_wait` absent** (written at `e3fa63b` without it; `g6_exec.run_job` always writes it) |
| files | `array_files` | present |
| exception | `harness_exception`, `fail_reasons` | only on an exception record (none in D10) |
| camera route | `start_failed` | written by the G6 runner when a camera start failed; the record then holds nothing of a tour |
| legacy (read by criteria, written by nothing in the scored path) | `harness_error` (seq_tour `main()` only), `aborted` (no writer) | absent, correctly |
| `g6` block, from the plan spec / trial | 14 (`trial_seed`, `r`, `draw_rule`, `draw_seed`, `scramble`, `solution`, `recolouring`, `solver`, `plan_spec(_sha256)`, `plan(_sha256)`, `schema`, `label`) | not in any G4 record; supplied by the G6 runner (`record_block`) |
| `g6` block, from the config | `seed_guard`, `estimate`, `per_solve_wall_cap_h` | supplied by the G6 runner |
| `g6` block, derived from the executor record | `execution_order`, `retry_budget`, `over_per_solve_wall_cap` | **derivable** (the D10 object order gives `execution_order`; the test checks it equals `record_order.execution_order(D10 record)`) |

Fields G6 itself needs but the G4 executor can never supply: the whole `g6` block. It comes from the hashed plan spec
and trial list, which the G6 runner holds. Nothing in it needs the executor. Every G6 per-solve check (both scorers,
H3, recolouring, reasons, R10) reads only executor fields, G4-named runner fields and the `g6` block (test
`test_contract_lists_every_field_the_scorers_read`).

## 4. Which G6 checks need fields the G4 executor does not emit, and whether G4 must change

| Check | Needs | Emitted by the G4 executor? | G4-side change? |
|---|---|---|---|
| 5.4 scramble / sequence / final-state (G6 versions) | `g6.scramble`, `g6.solution`, `g6.draw_rule`, `g6.recolouring` | no (G6 inputs) | **no**: the G6 runner adds them from the plan spec |
| Order-dependent checks (5.2 state chain, hidden reset, per-op attribution, recolouring, H3) | `g6.execution_order` | the order exists only as object key order | **no**: derived in `run_job` (IR-11) |
| 8 thresholds, D42 rules (scored records) | `carry_logs`, D42 `online_rules` keys | yes, by the current executor; **not in D10** | **no**. The contract test cannot exercise them on D10, and no committed record of the current executor is readable here (PR2 excluded) |
| 5.4 sequence | `moves` = the G6 solution | yes (`plan["meta"]["moves"]`; `g6_compile` writes meta.moves = solution and refuses otherwise, g6_compile.py 169-173) | no |
| integrity `record_problems` (scored) | `mem_wait` | runner field | no (G6 runner writes it) |
| C7 retry budget check | `online_rules.retry_max_tour` | yes | no (but see PFD-2) |

**Conclusion (`FACT` for the checks above, `INFERENCE` for completeness):** no G6 *check* needs a field the frozen G4
executor does not emit or the G6 runner cannot add. The G4-side changes G6 may need are *operational*. Each would be a
frozen-file change after G4 sign-off, so each is a **post-freeze decision** for the user (none decided here; strict
behaviour today in brackets):

| # | Gap (`FACT` cited) | Needs a G4-side change? | Decision |
|---|---|---|---|
| PFD-1 | **Seed admission.** G6 seeds (proposed block 52000-52999, G-7) are outside `SEEDS_OK`. Without a change they need `scored_seeds` plus the G4 marker `E9_SCORED_G4_RESULTS`, which reuses G4's scored-seed path for non-G4 seeds [code: `seed_guard = "dev"` only; `runner_seeds` exists, unused] | yes, unless G4 sign-off accepts the reinterpretation (option a of G-9) | **G-9** (C6) |
| PFD-2 | **Retry budget.** `RETRY_MAX_TOUR = 3` per tour. A 50-100-op solve has about 30-65 handoffs (D10: 14 in 22 ops); D48 / brief D-10 suggested about 10 [code: `config.retry_max_tour` must equal 3] | only if G6 wants a budget other than 3 | **G-9** (C7) |
| PFD-3 | **Per-solve wall cap.** `scored_tour` has no time limit or stop hook, so the G6 cap is only flagged after the tour (`over_per_solve_wall_cap`). A runner-side watchdog that kills the worker would turn a long tour into an interruption with no record, a NO_RECORD failure under G-27 [code: flag only] | only for an in-tour limit (a new `seq_tour` parameter); a runner watchdog needs no G4 change but interacts with G-27 | **G-32** (new) |
| PFD-4 | **Partial solve (S2).** `scored_tour` cannot pass `stop_after` (seq_tour.py 1268: `run(seed, hold, plan_path)`). S2 must use the command line with a dev seed [code: S2 not in the runner] | only if S2 must go through the runner | **G-13** |
| PFD-5 | **In-tour checkpoint.** None. An interrupted solve re-runs from t0 (D48 D-6 a, C9 design) | yes (C9 touches a G4-frozen control path) | **G-16** |
| PFD-6 | **Pin of the G4 freeze for G6 runs** (§2 rule 4) | no (G6-side check) | **G-33** (new) |

`INFERENCE` (not a field gap): the executor keeps the whole trace in memory until the tour ends (`h.trace`, then
`np.array(h.trace)` at seq_tour.py 1215). Peak RSS at solve length is therefore untested (D48's model extrapolates
from six-move tours). The memory gate in `execute` is the only guard.

## 5. What the contract test does and does not show

- **Does** (`FACT`, `test_d49_adapter_contract.py`, 6 tests): every D10 field is classified. The derivable and missing
  fields are as in §3. `run_job` writes every field the contract lists and changes no executor value. Every field the
  scorers read is in the table. The real adapter's call matches the frozen `scored_tour` signature and the G4
  metadata names (static parse). Every executor field in the table appears as a key in `seq_tour.py`. The six D10
  files are byte-identical before and after.
- **Does not:** run `seq_tour` (no MuJoCo). It does not see a record of the *current* executor (D42 fields, start
  guard), check value semantics beyond presence and equality, or say anything about records of 50-100-op solves
  (size, memory, time). It does not test the `runner_seeds` path in a real worker.

## 6. Post-freeze sequence (`PROPOSAL`; each step needs the user's approval)

1. G4 signed off and frozen. Record the freeze commit (G-33) and re-run this contract test and the D49 suite at it.
2. Decide G-9 (PFD-1, PFD-2), G-32 (PFD-3) and G-13 (PFD-4). Any frozen-file change goes through G4's own revision
   procedure, never through a D49 edit.
3. Run one current-executor record (an approved dev-seed S2 tour) through `contract_report`. Its `carry_logs` and D42
   fields must then be derivable.
4. Only then set `REAL_EXECUTION_ENABLED` for G6 preparation runs (STATUS "What runs only after G4 sign-off").
