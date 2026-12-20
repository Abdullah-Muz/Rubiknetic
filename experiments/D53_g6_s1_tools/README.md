# D53: tools for the G6 S1 pilot — gaps T-1..T-6 (DRAFT; UNSCORED; NOT IN FORCE)

Written 2026-12-19, branch `g6-s1-tools` (from `g6-offline-tools` at `40916b4`). Labels: `FACT` (code / test cited),
`INFERENCE`, `ASSUMPTION`, `PROPOSAL`.

**Nothing here has run against MuJoCo.** No simulation, compile or rendering was run while building this folder. No
G4 frozen path, no existing file and no main-tree or OneDrive file was changed; no `experiments/E9_scored_g4/pilot_r2/`
file was read (the D10 records under `pilot_d10/`, D49 code and the frozen G4 sources were read as text only). Every hook into an
existing D49 file is a **patch file** in `patches/`, validated with `git apply --check` against `40916b4` and not
applied on this branch. G6 gate: NOT STARTED; G4: not signed off. These tools are the `S1_PILOT_PLAN.md` §2 gaps;
they do not make the pilot start: its gate (G4 sign-off, sheet sections A / B, approval rows) is unchanged.

## 1. What each tool does and how it closes its gap

| T | Gap (`S1_PILOT_PLAN.md` §2) | Closed by (`FACT`) | Status |
|---|---|---|---|
| T-1 | the runner has no real path | `src/rubiknetic/g6/seq_tour_adapter.py` (`SeqTourG6Executor`: imports `seq_tour` in the worker as G4 does, checks the P-185 interface, `RUNNER_ENV`, `SEEDS_OK`, the `scored_tour` keywords, the result shape and its binding to the call) and `real_start.py` (`main_real_start` for `g6_exec`, `rerun_real_start` for the R10 re-run: gates S1-S6, then `g6_exec.execute` / `g6_rerun.run_rerun` with the real adapter); patches 0001 / 0003 wire them into the two CLIs; 0002 pins the adapter in `CODE_FILES` | code + patch; **gated** (`REAL_EXECUTION_ENABLED` stays False; a start also needs `--approval P-NNN` naming a G6 row, and the G4 pin) |
| T-2 | no pin of the G4 freeze (G-33 a) | `src/rubiknetic/g6/g4_freeze.py` (pin = freeze commit, sign-off row, G4 `FROZEN_PATHS` parsed from `run.py` at that commit, object ids; checks P1-P7) and `g4_freeze_pin.py` (`record` / `check`). `real_start` refuses a start unless the pin checks, records it in the manifest (`environment.g4_freeze`) and refuses a resume with another pin | code; **gated** (no pin file exists: G4 is not signed off; `record` is run only after sign-off) |
| T-3 | the S1 launcher pins only the 10 S0 specs | `s1p2_compile.sh` (+ `s1p2_preflight.py`): specs pinned by a pins file whose SHA-256 the approval row must quote; R3 = the T-2 pin check; `--dry-run` stops before the compile | code; tested in dry / fake-compile mode only |
| T-4 | no trial-list builder for dev seeds from compiled plans | `s1_trial_list.py`: trial fields, plan / spec / summary hashes, the §4 Part-2 config, the runner's own `load_g6_trials` check, registered-list SHA-256 in `<out>_registration.json`; refuses seeds outside 52000-52099 or without the T-5 registry row | code |
| T-5 | 52000-52099 not registered | patch 0004 (7 registry rows: the seed sub-block, status **reserved**, and its six draw-image ranges 752000-752099 ... 757000-757099, one per r); `t5_registry_check.py`, run read-only on 2026-12-19: §4 | patch; **gated** by G-7 (flip `reserved` → `approved-unused` + the P-row after the decision) |
| T-6 | adapter never checked on a current-executor record | `s1_contract_check.py`: C1 contract table, C2 D42 fields (`carry_logs`, D42 `online_rules`), C3 the frozen `criteria.d42_online_failures`, C4 the `run_job` mapping | code; ready, tested on a SYNTHETIC record; waits for one real current-executor record |

Tests (`FACT`, WSL, `PYTHONPATH=src`, one process): `test_d53_executor.py` (T-1), `test_d53_freeze_pin.py` (T-2,
throwaway WSL-git repositories), `test_d53_s1p2_compile.py` (T-3, fake checkout, fake compile command),
`test_d53_trial_list.py` (T-4, the D49 fixture plans), `test_d53_registry.py` (T-5, synthetic trees),
`test_d53_contract_check.py` (T-6). Counts: §6.

### 1.1 T-1 design notes (`FACT` unless marked)

- **Fake `seq_tour`** (`fake_seq_tour/seq_tour.py`): the P-185 interface; replays the D10 record whose `plan_meta.seed`
  equals the handed plan's draw; emulates the seed guard (SEEDS_OK, or `scored_seeds` with the marker set). The
  frozen `seq_tour.py` is never imported by a test (an autouse fixture checks that the only `seq_tour` module ever
  loaded is the fake). Through `g6_exec.execute` the adapter writes the same six records as D49's `FakeExecutor`
  (every non-host field equal), the verdict is 2/6, and the `runner_seeds` path passes the manifest seeds with the
  marker set.
- **Where the pin and the approval are recorded:** `environment.g4_freeze` / `environment.g6_approval` of the run
  manifest. `execute` writes `manifest_body(...)` unchanged, and `environment` is the one manifest field the caller
  supplies without changing `execute` (whose line numbers the D49 docs test cites). The G4 `resume_problems`
  compares only `ENV_COMPARED`, so `real_start` compares the pin and approval itself at every resume (tested).
- **`--stop-after`**: as in G4, a stop point ends the process (`os._exit`); the interruption test uses a one-time
  MemoryError in the fake instead.
- D49's own `g6_exec.SeqTourG6Executor` (never run) is left in place, unused once 0001 is applied (`PROPOSAL`: delete
  it in the D49 lane).

## 2. Patch files and the order to apply them

All four apply cleanly to `40916b4`, alone and together (`git apply --check`, transcript `patches/APPLY_CHECK.txt`).
The other D49 worker is editing `g6_exec.py`, `g6_integrity.py`, `g6_rerun.py` and docs on `g6-offline-tools` now:
**re-run `git apply --check` after their fixes land**; a context conflict is resolved by hand (each patch is small).

The four patches touch different files and apply in any order (checked alone and together). Recommended order:

| Order | Patch | Changes | Apply when |
|---|---|---|---|
| 1 | `0002_code_files_pin_d53_modules.patch` | `g6_integrity.CODE_FILES` + `seq_tour_adapter.py`, `g4_freeze.py` (same line count: lines 99-103 stay as cited); draft v1 §2.1 "9 package files" and change-log row 11 | first of the wiring group (so every run made through the adapter pins it) |
| 2 | `0001_g6_exec_wire_real_start.patch` | `g6_exec.main`: `--approval`; the "not wired" refusal replaced by `real_start.main_real_start` (after the unchanged `REAL_EXECUTION_ENABLED` refusal; no cited line moves) | with 0002, any time after the other worker's fixes (inert while `REAL_EXECUTION_ENABLED` is False) |
| 3 | `0003_g6_rerun_wire_real_start.patch` | `g6_rerun.main run`: `--approval`; `real_start.rerun_real_start` when no refusal applies | with 0001 |
| 4 | `0004_seed_registry_g6_dev_block.patch` | `seed_audit.REGISTRY` + 2 lines (one seed row; six draw rows from one generator line); `test_d49_seed_audit.py`: the SEED-1 `free` test drops the T-5 rows (that test is about branch hits) | after the G-7 decision only: then change status `reserved` → `approved-unused` and add the P-row to `source` |

Validated with the patches applied (`FACT`, §6): a scratch worktree copy of `40916b4` plus this folder, with 0001-0004 applied runs the
D53 suite (the two patched-CLI / registry tests then run instead of skipping) and the affected D49 test files.

After applying: run the whole D49 suite (its docs test checks citations and per-file test counts), then
`seed_audit.py check` (§4 says how to read it). Setting `REAL_EXECUTION_ENABLED = True` is a **separate one-line
change with its own user approval**; no patch here does it.

## 3. Commands (S1 pilot, after the gate; `PROPOSAL`)

```
# T-2, once, after G4 sign-off (row P-NNN quotes the freeze commit); commit the pin with approval
python -B experiments/D53_g6_s1_tools/g4_freeze_pin.py record --commit <freeze sha> --decision P-NNN
python -B experiments/D53_g6_s1_tools/g4_freeze_pin.py check
# T-3, after the three specs exist (g6_pipeline.py spec ...; only after the G-7 row)
python -B experiments/D53_g6_s1_tools/s1p2_preflight.py make --specs OUT_P2/specs/spec_752000.json,... --out OUT_P2/pins.json
bash experiments/D53_g6_s1_tools/s1p2_compile.sh --approval P-NNN --pins OUT_P2/pins.json --dry-run OUT_P2/compile
bash experiments/D53_g6_s1_tools/s1p2_compile.sh --approval P-NNN --pins OUT_P2/pins.json --confirm-compile OUT_P2/compile
# T-4
python -B experiments/D53_g6_s1_tools/s1_trial_list.py --base OUT_P2 --specs specs/spec_752000.json,... \
    --summary OUT_P2/compile/compile_summary.json --plans OUT_P2/compile/plans --out OUT_P2/trials.json
# T-1 (patched g6_exec; REAL_EXECUTION_ENABLED set with approval)
python -B experiments/D49_g6_offline/g6_exec.py smoke --trials OUT_P2/trials.json --base OUT_P2 --out OUT_P2/run --approval P-NNN
# T-6, on the first current-executor record
python -B experiments/D53_g6_s1_tools/s1_contract_check.py --record <record.json> --json <report.json>
```

`INFERENCE` (operational, for the user): with `--base OUT_P2` the attempt registry of the run goes to
`OUT_P2/experiments/D49_g6_offline/results/G6_RUN_ATTEMPTS.jsonl` (`g6_integrity.registry_path(base)`), not the
repository's; decide before the pilot whether the Part-2 specs and plans live under the repository root instead.

## 4. T-5 audit result (read-only, 2026-12-19)

Command (`FACT`): `python -B experiments/D53_g6_s1_tools/t5_registry_check.py --json
results/t5_registry_check_2026-12-19.json` (WSL, worktree at `40916b4` plus the uncommitted D53 files; Windows git
for the branch scan; 1228 s, max RSS 214 MB). It runs D49's `seed_audit` inventory and `check_block` in-process on
the registry **without** the proposed rows, for seeds 52000-52099 and their six draw ranges, with branch scan; it
additionally keeps `experiments/E9_scored_g4/pilot_r2/` out of the tree walk entirely (D49 skips only `pilot_r2/run`;
the deviation keeps this lane from reading any PR2 file; PR2 seeds are 29875-29899 and cannot meet the block).

Result (`FACT`, `results/t5_registry_check_2026-12-19.{json,txt}`): **clean**. Registry overlap 0; tree files
scanned 10 082, foreign token hits 0, name hits in other roots 0, inventory overlap 0; 38 branches (6 471 unique
blobs) scanned, foreign hits 0, required branches all present. Hits that are not foreign: 189 under
`experiments/D49_g6_offline/` (`seed_audit.SELF_PREFIX`: the G6 planning documents that name the block, earlier
seed-audit results, D49 tests) and 120 in this folder (`d53_own_hits`). With the seven proposed rows added, the only registry rows the block touches are its own.

How to read `seed_audit.py check` **after** 0004 is applied (`INFERENCE`): the D49 checker then reports the block as
not free (its own row is a registry overlap) — by construction; the clean result above is the pre-registration one,
and it is what G-7 needs.

## 5. What has never run for real, and what gates use

Never run for real (`FACT`): the adapter against the real `seq_tour.py` (any MuJoCo tour), `real_start` with a real
pin, real artifacts (`R4.artifacts` with the adapter in a spawned process) and real `environment()`; the pin check
against a real G4 freeze; `s1p2_compile.sh` without its fake compile command (and `g6_compile.py --confirm-compile`
at all); the builder on real compiled plans (only on the D49 fixture plans); the contract check on a real
current-executor record (only on a SYNTHETIC record: D10 + hand-made D42 fields). Every real path is refused today.

User decisions that gate use (`G6_DECISIONS_SHEET.md`):

| Decision | Gates |
|---|---|
| **G-7** (seed block, first-run seeds) | patch 0004 status / P-row; building the three Part-2 specs (scrambles unseen until then); T-4's registry check |
| **G-9** (C6 seed guard, C7 retry budget) | T-1 real starts use `seed_guard = "runner_seeds"` (the T-4 config) and `retry_max_tour = 3`; both need G-9 |
| **G-12** (when S1 compiles) | the approval rows of T-3 (S1 Part 2 compile) and Part 1 (`s1_compile.sh`) |
| **G-25** (S1 pass / RCA line) | whether Part 2 (T-3, T-4, T-1) may start after Part 1 |
| **G-33** (G4 freeze pin) | T-2 option a as built; `record` after G4 sign-off; T-1 and T-3 refuse without the pin |

Also relevant: G-13 (S2 path; the T-6 record may come from an S2 dev tour), G-14 (preparation label), G-32 (per-solve
wall cap stays a flag), P-203 (T-6 refuses a `pilot_r2` record unless `--allow-pilot-r2`).

## 6. Findings and test counts

Findings for the D49 lane (`FACT`, not fixed here: they are in existing files):

- **F-1** `g6_pipeline.draw_collisions` reads every `seed_audit.REGISTRY` row, so once a G6 block is registered its
  own draws "collide" with its own row: a warning in a smoke list, a **refusal in a scored list**
  (`g6_runner.validate_trials`, the `scored` branch). Needs an exemption for the list's own registered G6 row before
  any scored G6 list (not needed for S1, which is smoke).
- **F-2** `g6_runner.validate_trials` can raise (`ValueError` from `Recolouring`) on a malformed plan spec instead of
  reporting a problem; `s1_trial_list.build` catches it (tested), `g6_exec.load_g6_trials` does not.
- **F-3** `real_start.py` and `d53_common.py` (parent-side orchestration) are not in `CODE_FILES` (adding experiment
  files would change the draft's "12 D49 files" count); the record-shaping code (`seq_tour_adapter.py`) is pinned by
  0002. `PROPOSAL`: pin them, or move `real_start` into `g6_exec`, at the G6 freeze.
- **F-4** S1 plan step 2.4 / 2.5 commands lack `--base OUT_P2` (the trial list's paths are relative to it).

Test counts (`FACT`, 2026-12-19, WSL, `OMP_NUM_THREADS=1`, one process):

- This branch (patches not applied): **75 D53 tests, 73 passed, 2 skipped** (the two that need patches 0001 / 0004):
  T-1 21, T-2 14, T-3 18, T-4 12, T-5 5, T-6 5. 52 s.
- Patched copy (`results/patched_copy_validation_2026-12-19.txt`): D53 suite plus D49 `test_d49_exec`,
  `test_d49_rerun`, `test_d49_integrity`, `test_d49_seed_audit`, `test_d49_docs_consistency`: **216 passed, 1 failed,
  1 skipped, 2 deselected**. The failure is a copy artifact (`pilot_r2/` was deleted unread from the copy; a doc names
  a file in it); the skip needs the whole D49 directory collected; deselected: the test that reads
  `pilot_r2/trials.json` and the spawned-pool test. The whole D49 suite with the patches has **not** been run
  (`INFERENCE`: run it after applying, on the other worker's final files).
