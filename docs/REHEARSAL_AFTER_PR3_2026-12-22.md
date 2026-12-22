# Rehearsal of the steps after PR3, 2026-12-22 (`PROPOSAL`; UNSCORED; nothing applied to any real branch)

**Status.** Full rehearsal, in a throwaway WSL clone, of merge 2, patches T1-T3, E4A, E7A, series S, SC1_01, SC1_02
and the freeze-commit edits, and of the FAIL branch. Made while PR3 was running (launched 2026-12-22T17:16:02Z at
`main` `49cac47`). No MuJoCo was imported, no model was built, and no PR3 record or log was read. The clone could not
push and was deleted afterwards. Labels: `FACT` (observed here), `INFERENCE`, `PROPOSAL`.

## 1. Result

- **Merges:** no conflict on either branch. No controller path is touched, so merge 2 does not void PR3.
- **Patches:** all apply in the documented order, with the recorded SHA-256 values.
- **PASS: the freeze is not ready as written.** Six points need a fix first (section 6.1). The two that matter most:
  - with `FROZEN = True`, two tests in `tests/test_g4_verdict.py` fail, so the freeze tests cannot pass;
  - the runbook writes the c1 pre-registration text (P12) before series S (P13). Even a one-line edit made in that
    order makes S refuse to apply.
- **FAIL:** the records-only analysis needs no merge and has no blocker found here. The replays and the option-A work
  may never start while `polypanda_integ` runs (section 6.2).

## 2. Inputs

| Ref | Commit | Role |
|---|---|---|
| `main` | `49cac47` | base; taken as the PR3 launch commit (from the task text, not from the launch logs) |
| `g4-post-pr3-plan` | `d5193258`, then `71412609` | merged first; the branch moved during the rehearsal, so both tips were rehearsed |
| `g4-freeze-prep` / `g4-d45-inject` / `g4-tour-gif` | `0f0258a` / `d086e72` / `e67d2a6` | merge 2 |
| `g4-postpilot-prep` / `g4-freeze-r3` | `3c04385` / `92a5062e` | merge 2 |
| `g7-techreport-update` | `e1ebe86d` | docs only |
| `g4-pr2-rca` / `g4-optionA-dev` | `4bbb499` / `86d374b2` | FAIL branch only |

Path lists were read with `ast` from `experiments/E9_scored_g4/run.py` (82 frozen) and `tools/post_pilot_check.py`
(41 controller).

## 3. Merges (`FACT`)

### 3.1 PASS branch, runbook order

| # | Branch | Conflicts | Auto-merged files | Controller paths | Frozen paths |
|---|---|---|---|---|---|
| 1 | `g4-post-pr3-plan` (both tips) | none | D-3 `README.md` | none | none |
| 2 | `g4-freeze-prep` | none | `criteria.py`, `scored_list.py`, `test_g4_scored_list.py`, `test_g4_verdict.py`, two READMEs | none | 7: `criteria.py`, `plan_provenance.py`, `run.py`, `scored_list.py`, `verdict.py`, `tests/test_g4_scored_list.py`, `tests/test_g4_verdict.py` |
| 3 | `g4-d45-inject` | none | none | none | none |
| 4 | `g4-tour-gif` | none | none | none | none |
| 5 | `g4-postpilot-prep` | none | `docs/G4_POST_PILOT_RUNBOOK.md` | none | none |
| 6 | `g4-freeze-r3` | none | none | none | none |
| 7 | `g7-techreport-update` | none | none | none | none |

All seven frozen paths are on the D-3 `ALLOWED_TO_DIFFER` list. No branch in the table edits `docs/DECISION_LOG.md`, so
the PR3 row and the records commit on `main` should not conflict with them (`INFERENCE`; no PR3 commit was simulated).

**Where `g7-techreport-update` fits (`PROPOSAL`):** last, after E4A/E7A, and only once its `⟦PR3: …⟧` placeholders are
filled on its own branch. It also merges cleanly as the first branch. It touches no code, so its position does not
affect the freeze. Its number check (`verify_techreport_2026-12-22.py`) exits 0 on the merge-2, freeze and FAIL states.

### 3.2 FAIL branch

| Question | Answer |
|---|---|
| Merges the after-fail analysis needs | **None.** The runbook runs the readings, tables and brief from the `g4-post-pr3-plan` worktree, the queue from `g4-pr2-rca`, and option A from its own worktree |
| Optional, to have the tools on `main` | `g4-post-pr3-plan`, `g4-pr2-rca`, then `g7-techreport-update` |
| Conflicts without the freeze branches | none; one auto-merge in `AFTER_PILOT_FAIL_PATH.md`; 0 controller and 0 frozen paths |
| `g4-optionA-dev` | merges cleanly but **changes the controller path `experiments/D28_g4_planner/seq_tour.py`**. Keep it out of `main` as long as PR3 may serve as the pilot of record |

## 4. Patches (`FACT`)

Order used: T1, T2, T3 (own commits), E4A + E7A (one commit), S, SC1_01, SC1_02. Each was SHA-256-checked, then
`git apply --check`, then `--index`.

| Step | Result |
|---|---|
| T1, T2, T3, E4A, E7A | apply; hashes as in `APPLY_ORDER_VARIANT_B.md` |
| S `--check`, key `PR3/s28163` | exit 0, 9 of 9 `check OK` |
| S applied | exit 0; 15 files, +971/-112, as in the earlier rehearsals |
| SC1_01, SC1_02 | apply after S; 17 files in all, +1019/-120. SC1_02 does not apply before S, as documented |
| Byte identity | plain `git apply` of the 11 files gives the same tree |
| Frozen paths after S | 85 entries; 10 differ from the launch commit, 0 of them controller paths |
| D-3 `frozen_check.py`, base `49cac47` | accepted before S (7 allowed differences); **refused after S** (`check_plans.py`, `test_g4_check_plans.py`, `test_g4_criteria.py`). D-3, resumes included, must finish before S |
| Same series on the newer tip `71412609` | applies; differs from the first run only in that branch's own seven files |

### Placeholders used in the clone

| Value | Placeholder |
|---|---|
| Selfcheck key `PR3/s<N>` | `PR3/s28163`; the real key comes from the PR3 ledger |
| `min_free_mem_gb` (edit P14, M1) | `2.0`; the real value comes from the PR3 peak memory |
| Freeze decision-log row in `run.py` and `verdict.py` | `P-000 ⟦REHEARSAL-PLACEHOLDER: freeze row⟧` |
| `scored_trials.json`, scored plans, compile summary | absent, except as marked stand-ins on a fake seed block for the seed-search check |
| Pre-registration `⟦PILOT⟧`, `⟦FILL⟧`, `⟦RESULT⟧` markers; c1 rewrite P1, P3-P7, P10-P13 | not filled, not written |

The exactly quoted edits (R4, E1-E3, P2, P8, P9, P14, P16) each matched their old text once after S.

## 5. Tests (`FACT`)

One pytest process per file, WSL venv, `-B`, `OMP_NUM_THREADS=1`, at least 4 GB available before each file. The guard
was a private mount namespace: `mujoco` replaced by a stub that raises and logs, for every child process; the real
trees read-only; the PR3 `run` and `logs` folders masked. Largest process: 347 MB.

| State | Files | Passed | Failed or errored | Skipped |
|---|---|---|---|---|
| Freeze state, `FROZEN = True`, every test file in the repository | 97 | 2666 | 67 | 28 |
| After S + SC1 (G4-related files) | 52 | 2234 | 3 | 7 |
| After merge 2, before T1 (G4-related files) | 52 | 2208 | 3 | 7 |
| After T1-T3, E4A, E7A (7 files) | 7 | 168 | 3 | 0 |
| FAIL branch (G4-related files) | 46 | 1962 | 1 | 7 |
| `main` `49cac47` (5 files, baseline) | 5 | 145 | 1 | 0 |
| Newer plan tip, after S / FAIL (7 files each) | 7 / 7 | 240 / 241 | 1 / 0 | 0 / 0 |

### 5.1 Real failures

| Test | State | Cause |
|---|---|---|
| `tests/test_g4_verdict.py::test_scored_pass_judges_manifest_blocks_and_is_not_final_while_draft` and `::test_nonidentical_rerun_is_invalid_and_final_when_all_else_is_resolved[False]` | `FROZEN = True` only | They read the committed `FROZEN` flag and expect it to be False. **New; not in the runbook, the edit list or the earlier rehearsals I searched.** This file is in the freeze-test group REST |
| `test_fill_scored_trials.py::test_fake_block_rules_mirror_the_registered_rules` and `::test_clean_fill_passes_load_trials_and_the_rules` | from merge 2 until SC1_01 | Parity rule replaced by c1 only; known (P-217 (1)); fixed by SC1_01 |
| `tools/test_post_pr2.py::test_rejudge_with_the_real_tools_on_the_d10_records` | after S | Pins 82 frozen paths; now 85. **New.** Not in a freeze-test group |
| `fault_smoke_d3/test_fault_smoke_d3.py::test_frozen_check_lists_on_the_repository_sources` | after S | Pins 82; known (gap G-6); passes with edit P16. Not in a freeze-test group |

### 5.2 Not real failures

- **MuJoCo guard, reported as not run.** At the freeze state 63 of the 67: 53 name the guard directly and 10 are
  knock-on errors of a half-imported module (`er9g_run`, `E8_scored_g2/trials.py`). In every other state the only guard
  failure is `test_freeze_groups.py::test_collection_guard_blocks_model_building`.
- **Timing, 1.** `pilot_r3/test_kit.py::test_low_memory_wait_then_start_or_refuse` failed once: a 2 s limit had already
  passed (4 s) on the loaded machine. The file passed in all seven other valid runs (35 tests each).
- **Skips.** Missing git-ignored robot model, opt-in slow tests, or modules that need MuJoCo.

### 5.3 Other checks

- `freeze_groups.py list` and `sim_import_graph.py` exit 0 on the FAIL, merge-2, after-S and freeze states.
- `scored_list.py --skeleton`: 30 trials, all c1. `run.py scored --dry-run` refuses while `FROZEN` is False and, once
  True, because the scored list does not exist yet.
- D10 and PR2 records re-judged at the freeze state: `verify_g4.py --compare` exits 0 for both.

## 6. Blockers

### 6.1 For a freeze after a PASS

| # | Blocker | Proposed fix (`PROPOSAL`) |
|---|---|---|
| 1 | The two `test_g4_verdict.py` failures under `FROZEN = True`; the freeze tests need 0 failures. The file is itself frozen, so a later fix means a second freeze commit | In both tests add `monkeypatch.setattr(V, "runner_frozen_flag", lambda *a, **k: False)` (the first test also needs the `monkeypatch` argument), in the freeze commit. Tried in the clone: 57 of 57 pass |
| 2 | P12 (c1 rewrite, reviews) comes before P13 (series S). Edit P9 made before S: `01R` refused, exit 2. The old texts of P2, P8 and P14 exist only after S. P-211 (e) and `FREEZE_COMMIT_EDITS.md` section 2 require S first | Prepare and review the rewrite on a branch that already has S, then bring S and the rewrite to `main` together, after D-3 and D45 |
| 3 | No PR3 document says to copy the finished candidate over `experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md`. Only that file is frozen; every edit goes to `PREREG_REV3_CANDIDATE.md`. The step exists only in the older `G4_POST_PILOT_RUNBOOK.md` step 11, which places it before S | Add the copy after S and the rewrite, in the freeze commit |
| 4 | SC1_01 is placed in the freeze commit, but P1 stops on red fill tests and P11 uses the fill tool | Apply SC1_01 with merge 2 (`SCORED_C1_READINESS.md` proposed this); SC1_02 stays after S. This changes the wording of P-217, so it needs a row |
| 5 | The P13 seed search omits the compile summary as `--own`. On a fake block with stand-in files it exits 1; with that `--own` and `--ack` it exits 0 | Add `--own` for the compile summary and `--ack experiments/E9_scored_g4/seed_search_ack.json`, as `G4_SCORED_RUN_READINESS.md` has it |
| 6 | P-218 lets a job run beside `polypanda_integ` for PR3 only. No row covers D-3, D45, the compile, the freeze tests or the scored run. Those launchers also refuse any process whose arguments contain `replay.py`, a pattern P-218 says a polypanda argument can match | A row for the post-PR3 jobs, and a launcher filter limited to this project |

### 6.2 For the analysis after a FAIL

- **Records-only analysis (F1-F5): no blocker found.** Its tests pass, on synthetic records.
- **Replays and option A (F6, F8):** the queue counts any process with MuJoCo loaded, of any project, and
  `--wait-for-mujoco-free` has no deadline. With `polypanda_integ` running it may wait forever. It needs a row and a
  queue option, or the replays wait.

## 7. Runbook errors, by step

Line and step names refer to `docs/G4_AFTER_PR3_RUNBOOK.md` at `71412609`.

| Step | Kind | Problem |
|---|---|---|
| P1, P13 | missing | The runbook never names `FREEZE_COMMIT_EDITS.md`. Edits R4 (`APPLY_ORDER.md`) and E2 (memory JSON path in the scored launch command) are therefore invisible from it |
| P1 | imprecise | "Pure tests of section 9.6 after each" merge: `POST_PR2_MERGE_PLAN.md` and several named tests reach `main` only with later merges, and its zero-diff base is `2276c24`, not the PR3 launch commit. (The controller diff `2276c24`..`49cac47` is empty, so this gives no wrong result today) |
| P1 | missing | `g7-techreport-update` has no place in the order (section 3.1) |
| P1 / P13 | out of order | SC1_01 (blocker 4) |
| P6 | wrong | `run_smoke.sh` is printed without `--pilot-of-record PR3`; as printed it shows the usage text and exits 2. P4 has the right form |
| P9 | missing | `--ack` is left to the user, but the file `seed_search_ack.json` arrives only with S, after P9 |
| P12 / P13 | out of order | c1 rewrite before S (blocker 2); copy step missing (blocker 3) |
| P13 | missing | `⟦FILL: DECISION_LOG row⟧` stays in frozen code after S: `run.py:228` and four places in `verdict.py`, plus a `FILL` in `seed_search_ack.json`. The edit list names only `D10_COMPUTE_H`, with a marker text that does not match |
| P13 | missing | The 82 → 85 pin in `tools/test_post_pr2.py` |
| P13, G-6 | wrong | The D-3 pin does not block the freeze tests: that file is in none of their groups. Its line is now 298, not 277 |
| G-19 | stale | The `git.exe` path is recorded, in the `seed_search.py` docstring |
| F6 | stale | `Rubiknetic_wt_pr2_code` already exists at `2276c24` with the model link and tables, so the printed `worktree add` would fail |
| F6 | missing | If PR3 ended without `PILOT_DONE`, the queue also needs `--pr3-abandoned` |

Also, in `g7-techreport-update`: line 892 names `pr3_readings.json`, but the tool writes
`pr3_pilot_final_readings.json`; line 895 lists the freeze before the D-3 tours.

## 8. Limits and deviations

- **Not rehearsed:** the real `post_pr3.sh` walk (it refuses while PR3 runs; its six-outcome test passed on synthetic
  records), compiles, D-3, D45, the freeze tests themselves, the scored launcher on a real list, and merges with
  Windows git in the main tree.
- **Seed search run on the real block, by mistake.** One check ran `seed_search.py` on 33000-33999 in the clone.
  `G4_FREEZE_EDITS_PROPOSAL.md` (E9) makes that run the user's act. It was read-only, wrote nothing to the repository,
  and ran on a clone in an inconsistent state, so its output is **not** a valid reading 1 or 2 and is not used here.
  The search must still be done as registered. The check was repeated on a fake block.
- **Two scripts overlapped once.** For several minutes two of the rehearsal's own scripts used the same clone, so more
  than one Python process may have run at once. The results from that period were discarded and repeated in sequence in
  a fresh clone. The test counts of the first six rows in section 5 were complete before the overlap.
