# D53: tools for the G6 S1 pilot — gaps T-1..T-6 (DRAFT; UNSCORED; NOT IN FORCE)

Written 2026-12-19, branch `g6-s1-tools` (from `g6-offline-tools` at `40916b4`). Labels: `FACT` (code / test cited),
`INFERENCE`, `ASSUMPTION`, `PROPOSAL`.

**Nothing here has run against MuJoCo.** No simulation, compile or rendering was run while building this folder. No
G4 frozen path, no existing file and no main-tree or OneDrive file was changed; no `experiments/E9_scored_g4/pilot_r2/`
file was read (the D10 records under `pilot_d10/`, D49 code and the frozen G4 sources were read as text only). Every hook into an
existing D49 file is a **patch file** in `patches/`, validated with `git apply --check` against `40916b4` and, after
the review fixes, against `g6-offline-tools` `f555815` (§2), and not applied on this branch. G6 gate: NOT STARTED; G4: not signed off. These tools are the `S1_PILOT_PLAN.md` §2 gaps;
they do not make the pilot start: its gate (G4 sign-off, sheet sections A / B, approval rows) is unchanged.

**Status (2026-12-20).** The independent review `REVIEW_D53_INDEPENDENT.md` (verdict NOT READY TO WIRE: High 1,
Medium 4, Low 8) has been worked through: H1, M1-M4 and L1-L8 are fixed (§7; one related item and two documentation
items are accepted, §7.2). Its 13 strict-xfail probes are now ordinary passing tests that assert the refusals
(`probes/test_review_d53_probes.py`). `REAL_EXECUTION_ENABLED` stays False. Patches 0002 / 0003 were regenerated on
the current `g6-offline-tools` head (§2). Not re-reviewed yet (`PROPOSAL`: a short independent re-check of §7 before
0001 / 0003 are applied).

**Integration (2026-12-20, later; §8).** `g6-s1-tools` is merged into `g6-offline-tools` (on top of `bfd7a36`, which
fixed findings F-1..F-4 of §6). On that branch patches **0002, 0001 and 0003 are applied** (by hand where `bfd7a36`
had changed the same code); `REAL_EXECUTION_ENABLED` stays False. Patch **0004 was not applied** then (it waited for G-7; **applied 2026-12-22 under P-215, §9**); it
was regenerated on the merged head with the F-1 block tag (`G6-dev-52000`), status still reserved. The sentences
above and §2-§6 describe this branch before the merge; §8 is the state on `g6-offline-tools`.

## 1. What each tool does and how it closes its gap

| T | Gap (`S1_PILOT_PLAN.md` §2) | Closed by (`FACT`) | Status |
|---|---|---|---|
| T-1 | the runner has no real path | `src/rubiknetic/g6/seq_tour_adapter.py` (`SeqTourG6Executor`: imports `seq_tour` in the worker as G4 does, checks the P-185 interface, `RUNNER_ENV`, `SEEDS_OK`, the `scored_tour` keywords, the result shape and its binding to the call) and `real_start.py` (`main_real_start` for `g6_exec`, `rerun_real_start` for the R10 re-run: gates S1-S7, then `g6_exec.execute` / `g6_rerun.run_rerun` with the real adapter); patches 0001 / 0003 wire them into the two CLIs; 0002 pins the adapter in `CODE_FILES` | code + patch; **gated** (`REAL_EXECUTION_ENABLED` stays False; a start also needs `--approval P-NNN` naming a committed approval row that quotes the list's `registered_list_sha256` (§3.1), and the G4 pin) |
| T-2 | no pin of the G4 freeze (G-33 a) | `src/rubiknetic/g6/g4_freeze.py` (pin = freeze commit, sign-off row, G4 `FROZEN_PATHS` parsed from `run.py` at that commit, object ids; checks P1-P7) and `g4_freeze_pin.py` (`record` / `check`). `real_start` refuses a start unless the pin checks, records it in the manifest (`environment.g4_freeze`) and refuses a resume with another pin | code; **gated** (no pin file exists: G4 is not signed off; `record` is run only after sign-off) |
| T-3 | the S1 launcher pins only the 10 S0 specs | `s1p2_compile.sh` (+ `s1p2_preflight.py`): specs pinned by a pins file whose SHA-256 the approval row must quote; R3 = the T-2 pin check; `--dry-run` stops before the compile | code; tested in dry / fake-compile mode only |
| T-4 | no trial-list builder for dev seeds from compiled plans | `s1_trial_list.py`: trial fields, plan / spec / summary hashes (plans and summary without `g6_compile` provenance refused), the §4 Part-2 config, the runner's own `load_g6_trials` check, registered-list SHA-256 in `<out>_registration.json`; refuses seeds outside 52000-52099 or whose T-5 registry row is not yet decided (`approved-unused` / `used` with a P-row; the `reserved` row of patch 0004 is not enough) | code |
| T-5 | 52000-52099 not registered | patch 0004 (7 registry rows: the seed sub-block, status **reserved**, and its six draw-image ranges 752000-752099 ... 757000-757099, one per r); `t5_registry_check.py`, run read-only on 2026-12-19: §4 | patch; **gated** by G-7 (flip `reserved` → `approved-unused` + the P-row after the decision) |
| T-6 | adapter never checked on a current-executor record | `s1_contract_check.py`: C1 contract table, C2 D42 fields (`carry_logs`, D42 `online_rules`), C3 the frozen `criteria.d42_online_failures`, C4 the `run_job` mapping | code; ready, tested on a SYNTHETIC record; waits for one real current-executor record |

Tests (`FACT`, WSL, `PYTHONPATH=src`, one process): `test_d53_executor.py` (T-1), `test_d53_freeze_pin.py` (T-2,
throwaway WSL-git repositories), `test_d53_s1p2_compile.py` (T-3, fake checkout, fake compile command),
`test_d53_trial_list.py` (T-4, the D49 fixture plans), `test_d53_registry.py` (T-5, synthetic trees),
`test_d53_contract_check.py` (T-6), `test_d53_practice_round.py` (gate S7: versions and robot files as in the practice round that G4's freeze names). Counts: §6.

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
  compares only `ENV_COMPARED`, so `real_start` compares the pin, the approval id, the approval row's SHA-256 and the
  list hash itself at every resume (tested; a rewritten or withdrawn row refuses the resume). The R10 re-run
  (`rerun_real_start`) additionally reads the ORIGINAL run's manifest and requires the same pin and list hash
  (tested); `g6_rerun.manifest_diffs` itself (D49) still compares only `ENV_COMPARED` (§7.2).
- **D42 fields (review M2):** the adapter refuses a record without `carry_logs` and the three D42 `online_rules`
  keys (a failing harness record), because the frozen criteria judge a smoke record without them "as before D42".
  The D10 replay predates D42: tests that compare with D49's `FakeExecutor` use `pre_d42_fixture=True`, which
  `real_start` refuses; the fake `seq_tour` can add SYNTHETIC D42 fields (`"d42": true`).
- **`--stop-after`**: as in G4, a stop point ends the process (`os._exit`); the interruption test uses a one-time
  MemoryError in the fake instead.
- D49's own `g6_exec.SeqTourG6Executor` (never run) is left in place, unused once 0001 is applied (`PROPOSAL`: delete
  it in the D49 lane).

## 2. Patch files and the order to apply them

**Recorded base (review L8, 2026-12-20): `g6-offline-tools` at `f555815`** (`f555815fe85071af975a0056d62b9c689c0aabd1`,
read again after the validation run: unchanged). 0002 and 0003 were regenerated there (the same edits, re-based:
`CODE_FILES` is now `g6_integrity.py:104-108`, `g6_rerun.main` starts at line 816); 0001 and 0004 still applied
unchanged. All four apply cleanly to `f555815`, alone and together (`git apply --check` in a WSL-git throwaway clone,
transcript `patches/APPLY_CHECK.txt`). (They were first validated on `40916b4`, 2026-12-19.) Another worker may still
commit on `g6-offline-tools`: **re-run `git apply --check` on the head you apply to**; a context conflict is resolved
by hand (each patch is small).

The four patches touch different files and apply in any order (checked alone and together). Recommended order:

| Order | Patch | Changes | Apply when |
|---|---|---|---|
| 1 | `0002_code_files_pin_d53_modules.patch` | `g6_integrity.CODE_FILES` + `seq_tour_adapter.py`, `g4_freeze.py` (same line count: lines 104-108 at `f555815` stay as cited); draft v1 §2.1 "9 package files" and change-log row 11 | first of the wiring group (so every run made through the adapter pins it) |
| 2 | `0001_g6_exec_wire_real_start.patch` | `g6_exec.main`: `--approval`; the "not wired" refusal replaced by `real_start.main_real_start` (after the unchanged `REAL_EXECUTION_ENABLED` refusal; no cited line moves) | with 0002, any time after the other worker's fixes (inert while `REAL_EXECUTION_ENABLED` is False) |
| 3 | `0003_g6_rerun_wire_real_start.patch` | `g6_rerun.main run`: `--approval`; `real_start.rerun_real_start` when no refusal applies | with 0001 |
| 4 | `0004_seed_registry_g6_dev_block.patch` | `seed_audit.REGISTRY` + 2 lines (one seed row; six draw rows from one generator line); `test_d49_seed_audit.py`: the SEED-1 `free` test drops the T-5 rows (that test is about branch hits) | after the G-7 decision only: then change status `reserved` → `approved-unused` and add the P-row to `source` |
| - | `0005_g4_signoff_words_p303.patch` | the sign-off row of G4 with the words of P-303 in freeze pin, launcher and tests | **never; v2 takes its place, kept as history** |
| 5 | `0005_v2_g4_signoff_words_p303.patch` (2027-01-01) | the same, and: the reviewer's case takes the row from D71 `SIGNOFF_ROW_R4.md` and asks that the row of 2026-12-24 is refused; three comments name the new source | **only after the user has agreed to `experiments/D71_g4_result_texts/SIGNOFF_ROW_R4.md`.** How: below |

**Patch 0005 v2, before it is applied** (not applied; nobody but its author has read it):
1. The user has agreed to `SIGNOFF_ROW_R4.md`, and the row of its section 1 is unchanged.
2. Apply it alone, without v1: `git apply --check`, then `git apply`.
3. Write the commit to which the user agreed into `AGREED_AT` (`test_d53_review_since_c171a31d.py`). Now it names `094010ac` (branch `g4-result-texts-review`), which the user has not seen yet. That commit must be in the repository where the tests run; otherwise these tests are skipped, and a skip is no pass.
4. Run the tests named in `patches/APPLY_CHECK.txt`. Only then may the sign-off row be written. Without the patch G6 refuses a real sign-off; with it G6 refuses the old row. Nothing starts by itself in either case.

Validated with the patches applied (`FACT`, §6): a WSL-git throwaway clone of `f555815` plus this folder and the two
`src/rubiknetic/g6` modules, with 0001-0004 applied, runs the D53 suite (the two patched-CLI / registry tests then run
instead of skipping) and the affected D49 test files.

After applying: run the whole D49 suite (its docs test checks citations and per-file test counts), then
`seed_audit.py check` (§4 says how to read it). Setting `REAL_EXECUTION_ENABLED = True` is a **separate one-line
change with its own user approval**; no patch here does it.

## 3. Commands (S1 pilot, after the gate; `PROPOSAL`)

```
# T-2, once, after G4 sign-off (committed row P-NNN: "G4 signed off ... freeze commit <40-hex>", §3.1); commit the pin with approval
python -B experiments/D53_g6_s1_tools/g4_freeze_pin.py record --commit <freeze sha> --decision P-NNN
python -B experiments/D53_g6_s1_tools/g4_freeze_pin.py check
# T-3, after the three specs exist (s1p2_preflight.py specs --seeds ... --seed-decision P-NNN --out DIR)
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

### 3.1 Decision-log row formats the tools require (`FACT`, since the review fixes)

Every row is read from the **committed** `HEAD:docs/DECISION_LOG.md` of the checkout that runs the tool (never the
working copy, never another branch): commit the row before the command. `| P-NNN | ... |` as usual; inside the row:

| Tool / gate | The row must contain | Refused examples |
|---|---|---|
| G4 sign-off (pin P7, `g4_freeze_pin.py record` / `check`, `real_start` S3, `s1p2_compile.sh` R3) | `G4 signed off` and `freeze commit <full 40-hex commit>` (backticks allowed); not "not signed off" | a pilot / interim row that mentions G4 and a commit prefix |
| G6 real start (`real_start` S2, after patch 0001) | `G6`, `approved` (no "not approved", "withdrawn", "deferred", "revoked", "rejected", "refused", "denied", "superseded", "cancelled") and the trial list's `registered_list_sha256` (from `<list>_registration.json`) | P-194 / P-204 (no list hash); "G6 real start NOT approved"; a row quoting another list's hash |
| R10 re-run (`rerun_real_start`, after patch 0003) | as the real start, quoting the ORIGINAL list's `registered_list_sha256` (the original approval row may be reused) | a row quoting the subset document's hash |
| S1 Part-2 compile (`s1p2_compile.sh` R2) | `G6` and the full SHA-256 of the pins file | unchanged (a row without the pins hash) |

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

Test counts after the review fixes (`FACT`, 2026-12-20, WSL, `OMP_NUM_THREADS=1`, one process, max RSS < 140 MB):

- This branch (patches not applied): **97 D53 tests, 95 passed, 2 skipped** (the two that need patches 0001 / 0004),
  78 s; of them the 13 former probes (`probes/`), all passing.
- Patched clone (`results/patched_clone_validation_2026-12-20.txt`; `g6-offline-tools` `f555815` + 0001-0004 + this
  folder): D53 suite plus D49 `test_d49_exec`, `test_d49_rerun`, `test_d49_integrity`, `test_d49_seed_audit`,
  `test_d49_docs_consistency`, `test_d49_prereg_draft`: **244 passed, 1 failed, 1 skipped, 2 deselected** (178 s).
  The failure is the same copy artifact as before (`pilot_r2/` is absent from the clone; `PHASE_6_..._v1.md:166`
  names `pilot_r2/check_plans.py`); the skip needs the whole D49 directory collected; deselected as before. The whole
  D49 suite with the patches has still **not** been run.

Earlier counts (`FACT`, 2026-12-19, before the review fixes):

- This branch (patches not applied): **75 D53 tests, 73 passed, 2 skipped** (the two that need patches 0001 / 0004):
  T-1 21, T-2 14, T-3 18, T-4 12, T-5 5, T-6 5. 52 s.
- Patched copy (`results/patched_copy_validation_2026-12-19.txt`): D53 suite plus D49 `test_d49_exec`,
  `test_d49_rerun`, `test_d49_integrity`, `test_d49_seed_audit`, `test_d49_docs_consistency`: **216 passed, 1 failed,
  1 skipped, 2 deselected**. The failure is a copy artifact (`pilot_r2/` was deleted unread from the copy; a doc names
  a file in it); the skip needs the whole D49 directory collected; deselected: the test that reads
  `pilot_r2/trials.json` and the spawned-pool test. The whole D49 suite with the patches has **not** been run
  (`INFERENCE`: run it after applying, on the other worker's final files).

## 7. Independent review fixes (2026-12-20)

`REVIEW_D53_INDEPENDENT.md` (at `9d5f782`) found High 1, Medium 4, Low 8. Fixes on this branch (`FACT`, code and the
test that asserts each refusal; every former probe in `probes/test_review_d53_probes.py` is now an ordinary test
named by its finding id, with a positive control where the gate should open):

| Finding | Fix | Where | Test(s) |
|---|---|---|---|
| **H1** S2 accepted any row containing "G6", not bound to the run | the approval row must mention G6, say "approved" without a negation, and quote the trial list's `registered_list_sha256`; R10 re-run: the original list's hash; the hash is recorded in `environment.g6_approval` | `d53_common.approval_problems`, `real_start.gate_problems` / `prepare` | `test_H1_*` (P-194 at HEAD refused; a refusing row refused even with the hash; list A's row does not open list B), `test_real_start_gates` |
| **M1** uncommitted working-copy rows counted | decision rows are read only from the committed `HEAD:docs/DECISION_LOG.md` through git (the checkout file and `main:` are no longer read) by `real_start` (S2 and P7), `g4_freeze_pin.py` and `s1p2_compile.sh` R2 | `d53_common.decision_log_texts`, `s1p2_compile.sh` | `test_M1_uncommitted_approval_row_is_refused` (then committed: opens), `test_uncommitted_approval_row_is_not_read` (R2) |
| **M2** records without the D42 fields passed as pre-D42 smoke | the adapter refuses a record without `carry_logs` (dict) and the three D42 `online_rules` keys: a failing harness record (absent D42 fields = failure, never pre-D42); `pre_d42_fixture=True` for the D10 replay only, refused by `real_start` | `seq_tour_adapter.d42_field_problems`, `real_start.gate_problems` | `test_M2_*` (k_success 0), `test_records_without_d42_fields_fail_and_with_them_pass_the_adapter`, `test_d42_keys_match_the_frozen_criteria` |
| **M3** R10 re-run did not check the original run's pin / approval | `rerun_real_start` requires the original run's manifest (absent = refusal) to record the same G4 pin and the same list hash, and the approval to quote the original list's hash | `real_start.original_run_problems` | `test_M3_*` (pin B refused; subset hash refused; no original run refused; positive control) |
| **M4** pin row needed only "G4" and a commit prefix | P7 requires a sign-off row: `G4 signed off` and `freeze commit <full 40-hex>`, and no "not signed off" | `g4_freeze.signoff_row_problems` | `test_M4_*`, `test_decision_row_must_be_a_g4_sign_off_quoting_the_full_commit` |
| **L1** resume compared the approval id only | the recorded `row_sha256` (and list hash) are compared at every resume | `real_start.resume_gate_problems` | `test_L1_*` (amended row and withdrawn row both refused) |
| **L2** malformed manifest raised `AttributeError` | manifest / `environment` / `g6_approval` type-checked; unparsable or wrong types are refusals | `real_start._manifest_env` | `test_L2_*` (four malformed manifests) |
| **L3** git-ignored files under frozen paths invisible | P6 uses `--ignored`; entries inside `__pycache__` are exempt (Python loads them only for their existing source; the main tree has only those under the frozen paths, checked read-only 2026-12-20). Related item: `import_dir_problems` refuses importable files (`.py/.pyc/.pyo/.so/.pyd`, not `__pycache__`) in `experiments/D28_g4_planner` that are not frozen and are untracked, ignored, changed or changed since the freeze | `g4_freeze.pin_problems`, `g4_freeze.import_dir_problems`, `real_start` S3 | `test_L3_*`, `test_ignored_pycache_is_information_only`, `test_import_folder_check` |
| **L4** plans / summary without `g6_compile` provenance accepted | refused unless `build(fixture=True)` (tests only, no command-line switch; recorded as `fixture` in the registration) | `s1_trial_list.build` | `test_L4_*`, the fixture tests pass `fixture=True` |
| **L5** `reserved` registry row satisfied the builder | the row must be `approved-unused` / `used` with a `P-NNN` in its source (patch 0004 stays `reserved` until G-7) | `s1_trial_list.registry_problems` | `test_L5_*`, `test_dev_block_seed_check` |
| **L6** boolean `r` passed as 1 | `r`, `trial_seed`, `draw_seed` and the rule terms must be ints, not bools | `s1p2_preflight.check_pins` | `test_L6_*` |
| **L7** test override silently dropped R7 | test mode prints and logs "TEST MODE: R7 block / rule check skipped"; `--confirm-compile` in test mode needs `S1P2_TEST_CONFIRM=1` too (itself honoured only with `S1P2_COMPILE_CMD`) | `s1p2_compile.sh` | `test_L7_*`, `test_confirm_with_fake_compile`, `test_test_overrides_without_the_fake_command_are_refused` |
| **L8** patches 0002 / 0003 stale against `g6-offline-tools` | regenerated on the recorded base (§2, `patches/APPLY_CHECK.txt`) | `patches/` | throwaway-clone run (§6) |

Documentation items of review §3: 1 (resume overstated) and 2 (T-4 / G-7) are fixed by L1 / M3 and L5 and the text
above; 3 (approval = substring) by H1; 4 (`auto_git` only in `g4_freeze_pin.py`): `auto_git` moved to `d53_common`
and is now also `real_start`'s default git and the decision-log reader.

### 7.2 Accepted (not changed), with reasons

- **`g6_rerun.manifest_diffs` does not compare `g4_freeze`** (review M3, last sentence). It is a D49 file on
  `g6-offline-tools`, edited by another worker; `rerun_real_start` now refuses a re-run whose pin differs from the
  original run's before anything is written, which covers the case. `PROPOSAL` for the D49 lane: add `g4_freeze`
  and `g6_approval.registered_list_sha256` to the compared keys at the G6 freeze.
- **Review §3 item 5: no check that a T-6 contract report exists before a real start.** Left as a documented order
  (`REAL_EXECUTOR_INTEGRATION.md` §6 step 3). With M2 fixed, every G6 record without the D42 fields already fails,
  so a skipped T-6 run can no longer let such records pass; T-6 remains the check of the field *values* and the
  `run_job` mapping on the first real record.
- **README F-3** (`real_start.py` / `d53_common.py` not in `CODE_FILES`): unchanged, as self-reported (§6).
- Tracked, non-frozen modules in `experiments/D28_g4_planner` that are *unchanged since the freeze* are accepted by
  `import_dir_problems` (they were part of the tree at the freeze).

## 8. Integration on `g6-offline-tools` (2026-12-20)

`FACT`. `g6-s1-tools` (`4beb9ef`) was merged into `g6-offline-tools` at `bfd7a36` (`git merge --no-ff`, no conflict).
Patches, in the order of §2 (`patches/APPLY_CHECK.txt`, integration addendum):

| Patch | Result on `bfd7a36` + merge | Hand re-base |
|---|---|---|
| 0002 | applied as is | `seq_tour_adapter.py` / `g4_freeze.py` removed from `g6_integrity.PIN_WHEN_PRESENT` (added there by `bfd7a36` F-3), so `CODE_FILES` and that list stay disjoint; `real_start.py` / `d53_common.py` stay pinned through that list (F-3 of §6, now closed) |
| 0001 | context moved (`--attempt-registry`, `bfd7a36` F-4) | same two edits by hand |
| 0003 | context moved (same) | same edits by hand |
| 0004 | **not applied** (G-7) | regenerated on the merged head with `block="G6-dev-52000"` on all seven rows (`bfd7a36` F-1); `PROPOSED_ROWS` in `t5_registry_check.py` carries the same tag (`BLOCK_TAG`); status still `reserved` |

Code changes made with the merge: `real_start.cli_execute_kw` passes the CLI's `--attempt-registry` (F-4) to
`g6_exec.execute` for a real start and a real R10 re-run (an `execute_kw` from a test still wins). Tests:
`test_patched_cli_reaches_real_start_and_refuses_without_a_pin` now runs unconditionally (it asserts that 0001 is
applied); new `test_patched_rerun_cli_reaches_real_start_and_refuses_without_a_pin` (0003),
`test_cli_attempt_registry_reaches_execute` and `test_proposed_rows_carry_one_g6_block_tag` (the tag works with
`seed_audit.own_block_tags` / `g6_pipeline.draw_collisions` on a monkeypatched registry); the 0004-dependent
`test_patched_registry_holds_the_rows` stays skipped, with the G-7 reason. `REAL_EXECUTION_ENABLED` stays False.

Suites in the worktree (WSL, `OMP_NUM_THREADS=1`, one process at a time, no MuJoCo):

- D53: **100 tests, 99 passed, 1 skipped** (the 0004 test), 76 s, max RSS 125 MB.
- D49 (whole directory): **495 passed, 4 skipped, 0 xfailed** (D49 `STATUS.md`): the skips are the opt-in slow test
  and three tests that read `experiments/E9_scored_g4/pilot_r2/` files, now skipped by a marker with that reason
  unless `RUBIKNETIC_READ_PILOT_R2=1` (D49 README §31). No `pilot_r2` file was read by this integration.

2026-12-20, later (D49 README §32): the adapter's `run_tour` raises before `scored_tour` for a seed in
`G4_RESERVED_SEEDS` (28151-28199: G4 PR2, round 3, G4 reserve; G6 uses none of them, G4 round-3 proposal rev 2 on
P-208); test `test_adapter_refuses_g4_reserved_seeds_before_seq_tour`. D53: **101 tests, 100 passed, 1 skipped**;
D49: **513 passed, 4 skipped, 0 xfailed**.

## 9. Patch 0004 applied under P-215 (2026-12-22)

The G-7 decision is decision-log row **P-215** on `main` (block 52000-52999, draw = seed + 700000 + 1000 r, r ≤ 5,
development sub-block 52000-52099, first G6-runner runs option (iii); "D53 patch 0004 (registry rows, status
reserved) is applied citing this row"). Patch 0004 was applied on `g6-offline-tools` with `git apply` (clean; offsets
only). The seven rows keep status **reserved**, as P-215 states, with use / source citing P-215;
`t5_registry_check.PROPOSED_ROWS` are the applied rows; the patch file keeps its 2026-12-20 text (history) and
`test_d53_registry.py` compares spans, status and block tag with it; `test_patched_registry_holds_the_rows` now runs.

Stated difference (`FACT`; not resolved here): §1 T-5 and D53-L5 planned that the G-7 row would flip the status to
`approved-unused`; P-215 keeps it `reserved`, so `s1_trial_list.registry_problems` still refuses 52000-52002 (the
builder needs `approved-unused` / `used` with a P-row). A later decision row (for example the S1 approval row) must
flip it before an S1 Part-2 trial list can be built.

`real_start.rerun_real_start` now selects the R10 subset through `g6_rerun.select_for_rerun` (G-24 (iv) b, P-215;
D49 README §35) and passes `--original-stopped` on. Suite counts after this change: D49 STATUS (measured).
- D53: **101 passed, 0 skipped** (measured, full directory, 2026-12-22, 62 s, max RSS 126 MiB; the 0004 test now runs).
