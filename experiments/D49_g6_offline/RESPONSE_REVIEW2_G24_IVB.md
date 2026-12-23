# Response to the second independent review of G-24 (iv) b (`REVIEW2_G24_IVB.md`)

- Date: 2026-12-22 (UTC). Branch `g6-offline-tools`. Author's response; the review files are not edited.
- Conditions: FAKE executor and synthetic folders only; no MuJoCo import or load, no simulation, compile or rendering;
  nothing under `pilot_r3/` read or listed (PR3 running).
- `NO_RECORD_RERUN_RULE` stays `"rerun_required"`. It is switched on only by a decision-log row, after the
  coordinator has checked this result.
- Labels: `FACT` = shown by a test or read in the code; `INFERENCE` = argued, not tested; `PROPOSAL` = not built.

## Summary

| Item | Status | Where |
|---|---|---|
| C1 (R2-1), required | done | `g6_integrity.RUN_RECORD` / `log_record` / `logged_record_problems`; `g6_exec._write`, `log_unlogged_records`, `stop_problems`; `g6_integrity.check_reproduced`; `g6_rerun.original_record_problems` |
| C2 (R2-3), required | done | `g6_combined.combined_verdict` (`registry_problems`) |
| C3 (R2-7), required | done | `g6_rerun.guarded_selection`, `record_original_stop`, `run_rerun`, `run_reattempt`; `g6_exec.execute(before_declare=...)`; `g6_rerun stop` |
| R2-6, recommended | done | `g6_exec.stop_problems` (`g6_integrity.registry_problems`) |
| R2-9, recommended | done | `g6_rerun.r10_guard_problems` |
| General limit stated, anchor proposed | done (not built) | `g6_integrity.LIMIT`; draft v2.1 §7.6, §12, V2.1-13; `G6_FOR_THE_USER.md` |
| Decision-log wording | replaced by the reviewer's version | section 4 below |
| R2-1, R2-3 (both rules), R2-7 | pass as ordinary tests, assertions unchanged | `test_d49_review2_g24_ivb.py` |
| Crash between record, LEDGER line and registry line | resumes honestly at every point (tested) | `test_d49_review2_changes.py` |

## 1. Required changes

### C1 (R2-1): every run logs its records; the logs are checked

`FACT`:

- Every G6 attempt now logs each record it writes in the attempt registry.
  - An R10 re-run logs R10_RECORD lines, as before.
  - Any other attempt logs `run_record` lines (`g6_integrity.RUN_RECORD`).
  - Each line holds `of_attempt`, exp, tid, start, the record SHA-256 and the array SHA-256s.
  - The line is written right after the record's LEDGER line (`g6_exec.execute`, `_write`).
  - Record lines carry no `attempt_id` or `registered_list_sha256`, so they are never counted as attempts.
- `g6_integrity.logged_record_problems(out, lines, attempt_id)` finds three things:
  - a logged record that is missing from the folder;
  - a logged record whose bytes differ, or one of whose arrays is missing or differs;
  - a record logged twice. A record is written once, so a second line means it was removed and written again.
- Three places check the logs:
  - **The verdict.** `check_reproduced` makes the run INVALID on any of these problems. This applies to every run folder, including a re-run folder, under both rules.
  - **A resume.** `g6_exec.stop_problems` refuses it before any compute is spent. Otherwise the deleted trial would simply be run again.
  - **Rule b.** `original_record_problems(out, registry)` refuses the selection in `guarded_selection`, and it is a mismatch at comparison (`r10_guard_problems` passes the registry lines).
- **R2-1 now passes.** The fabricated no-record case is REFUSED before anything is written. Separately, the original's verdict is INVALID under both rules (`test_C1_consistent_deletion_is_invalid_and_refused_under_both_rules`).
- **Rule a also changes.** The same deletion now makes the run INVALID under rule a, where the review measured RERUN_REQUIRED. This is the "side benefit" the review names.

**Crash windows.** Both are tested (`test_C1_crash_between_record_ledger_and_registry_line_resumes_honestly`, 6 cases):

- The cases are a crash after an array's temporary file, after an array's link, after the record's temporary file, after the record's link (before its LEDGER line), after the LEDGER line (before the registry line), and after the registry line.
- In every case the honest resume finishes the run.
- Every record is logged exactly once. A record whose crash came before its registry line is logged at the next start with `late: true` and `logged_at_start` (`g6_exec.log_unlogged_records`, after the LEDGER is reconciled).
- After the resume:
  - the verdict's integrity holds;
  - rule b's bookkeeping check is clean;
  - the R10 re-run REPORTS.

**Residual window** (`INFERENCE`, stated in draft v2.1 §12):

- Suppose a crash comes after a record's LEDGER line and before its registry line.
- If that record, its arrays and its LEDGER line are then deleted consistently before the next start, nothing in the registry shows it.
- This needs a crash at that exact point. Every record not affected by such a crash is covered.

### C2 (R2-3): one attempt registry

`FACT`:

- `combined_verdict` resolves the original's registry: `attempt_registry`, or the plan root's.
- A `rerun_attempt_registry` that is a different file sets `combined_status` to INVALID under both rules, and the reason is stated in the new `registry_problems` field.
- The comparison then uses the original's registry.
- Without a `rerun_attempt_registry`, the re-run now uses the original's registry. Before, it used the plan root's, which was itself a way to split the registries. The CLI already passed one registry (D53 F-4).
- R2-3 passes under both rules.
- Changed for this: two of my own tests in `test_d49_rerun_no_record_b.py` had given the re-run its own registry file. `_reg` now returns the original's registry. No assertion was changed.

### C3 (R2-7): check first, record the stop last

`FACT`:

- `guarded_selection` no longer writes the stop first. The order is now:
  1. `settle_original_stop(..., record=False)` checks the stated stop: a valid reason, no contradiction with a recorded stop, and an attempt id.
  2. The bookkeeping (C1) is checked.
  3. The G-27 coupling and the selection with require_ended are checked.
  4. Only then is the stop written (`record_original_stop`).
- `run_rerun` defers the write one step further. It passes `before_declare` to `g6_exec.execute`, which calls it after every refusal check, immediately before the declaration. So the stop is not recorded if execute itself refuses, for example on memory, config, frozen paths or a G-30 repeat (`test_C3_a_rerun_refused_by_execute_records_no_stop`).
- `run_reattempt` writes the stop immediately before its re-attempt declaration.
- Direct callers of `guarded_selection` keep `record_stop=True`, so the review's R2-5 set-up still works.
- A stop with no re-run is now its own explicit command, `g6_rerun.py stop --out DIR --reason compute_cap|abandoned`. Its help text says it is irreversible.
- R2-7 passes. R2-7b and R2-7c still pass.

## 2. Recommended items

- **R2-6** (`FACT`): a resume now checks:
  - the registry's hash chain and its heads file (`g6_integrity.registry_problems`, as the verdict checks them);
  - the logged records (C1).

  A blanked or edited stop line, or a heads file cut back by one line, refuses the resume (`test_R2_6_resume_checks_the_registry_chain_and_heads`). A first start already refused a broken chain. It does not check the heads file; I left that unchanged.
- **R2-9** (`FACT`):
  - Under b, `r10_guard_problems` finds the given re-run folder's own declaration.
  - If it lacks `r10_of` or `r10_selection`, that is a mismatch (INVALID).
  - Under a nothing changes (`test_R2_9_rerun_without_declaration_fields_is_a_guard_problem_under_b`).
- **R2-5b**: draft v2.1 §7.6 now says it. The recovery after a crash between an R10 declaration and its first start is the declared P-204 re-attempt (cause `host_interruption_before_first_record`). Repeating the same command is a G-30 repeat.

## 3. The general limit and the proposed anchor

`FACT` / `INFERENCE`:

- This limit is not specific to b and is the same under both rules.
- Every check rests on files the analyst controls. The registry and its heads file catch a change to one that the other does not repeat. Cutting both back, or rewriting both, consistently cannot be detected from the files alone.
- It is now stated in:
  - `g6_integrity.LIMIT`;
  - draft v2.1 §7.6 and §12 (V2.1-13);
  - the one-pager's limitations.

`PROPOSAL`, not built:

- The simplest external anchor is to commit, and push, the registry's head SHA-256 (the last heads line) at each start and end of a run and of the R10 re-run.
- A later rewrite would then disagree with the published history.
- It needs only a `git commit` of one small file per start. It is not automated here.

## 4. Decision-log wording (the reviewer's corrected version, replacing mine)

My proposed wording in `RESPONSE_REVIEW_G24_IVB.md` is withdrawn. The reviewer's replacement is below, verbatim:

> G-24 (iv) b clarified (P-215, review `REVIEW_G24_IVB.md` / `REVIEW2_G24_IVB.md`): "the next trial" is the next trial
> in the same stage's SHA-256 ranking (key g6-r10-subset-v1) that has an original record; every trial ranked ahead of
> it without one is skipped, listed and stated, and stays a failure in k/N; a stage with fewer than k recorded trials
> keeps rule a for its remaining places (RERUN_REQUIRED, never INVALID). b is refused unless both G-27 rules count a
> trial without a record as a failure. "Has an original record" = the record file exists and agrees with the
> original's LEDGER (record and array SHA-256s), the STARTS chain holds, and [after C1] the record logged for the
> original in the attempt registry; any disagreement refuses the re-run and is a mismatch at comparison. A stop of the
> original stated to a re-run is recorded in the attempt registry [after C3: only once every check has passed] and
> ends the original for good; the verdicts use it. Each R10 declaration names the original (attempt id) and records
> its selection and rule; a difference at comparison is a mismatch. Only the first ordinary R10 attempt over an
> original run, whatever its subset, is the R10 result; any other except the one declared P-204 re-attempt makes the
> run INVALID (G-30). Limit: a consistent rewrite of the attempt registry and its heads file is not detectable from
> files (both rules). Switched on once C1-C3 of REVIEW2 are in and its tests R2-1, R2-3, R2-7 pass.

With C1-C3 built, the two bracketed conditions hold. Whether to keep or drop the brackets is the coordinator's choice
when writing the row.

**Update 2026-12-23** (review of `g6_go.py`, `REVIEW_V31_CODE.md`, last section). C1 to C3 are built, so the two brackets "[after C1]" and "[after C3: ...]" are dropped; their content holds. The reviewer's addition, verbatim:

> "Without an original record" includes a solve that failed under the interruption rule (draft v3.1 §5.4: own or unproven crash, or a second interruption); its evidence file must exist. A solve whose record comes from the one allowed restart has a record and
> is not skipped. The program still treats such a run as resumable, so its stop must be stated before the re-run. This rule does not cover a crash of the re-run itself.

A crash of the re-run itself is covered by a separate decision (P-214, to be logged after PR3; draft v3.1 §5.5): the re-run is started again once after a proven outside crash; otherwise the run is final and says "not
reproduced".

## 5. Tests

- **Adoption.** The review's file is now `test_d49_review2_g24_ivb.py`, moved from `review_tests/` (which is now empty): 21 tests.
  - No assertion, set-up line or helper was changed; only markers and the module docstring.
  - R2-1, R2-3 (x2) and R2-7: their strict xfail markers were removed, and they pass as ordinary tests.
- **Four tests asserted the behaviour before the changes the review asked for.** Each now carries `xfail(strict=True, raises=...)` with the reason, and companion tests pin the new behaviour:
  - **R2-1 facts:** the re-run at its set-up step is now refused (C1).
  - **R2-1 control (rule a):** the deletion is now INVALID instead of RERUN_REQUIRED (C1).
  - **R2-6:** the resume at its set-up step is now refused (R2-6).
  - **R2-9:** the guard now reports the missing fields (R2-9).
- **The other 13 pass unchanged:** LIMIT x2, R2-4 x2, R2-5 x2, R2-5b x2, R2-6b, R2-7b, R2-7c, R2-8 x2.
  - LIMIT still REPORTS, which is the stated general limit.
- **New tests:** `test_d49_review2_changes.py`, 20 tests: C1 x11 (6 of them crash points), C2 x2, C3 x3, R2-6 x2, R2-9 x2.
- **Existing tests adjusted for C1 and C2.** None of these changes weakens what a test checks.
  - Several tests emulate a record written by the executor by editing a record and its LEDGER line together. Under C1 that edit is now found, so these tests also re-log the record with `d49_relog_testsupport.relog`. That helper is test support only: it performs the consistent registry rewrite that section 3 says cannot be detected. The tests copy their plan root first, so the shared registry is never changed.
  - Tests whose re-run used a second registry now declare the original and its re-runs in one registry: `test_d49_rerun.py`, `test_d49_rerun_no_record_b.py` and `probes/test_review_p202_p204_probes.py`.
  - `test_tampered_rerun_record_is_not_reproduced` now also expects the re-run folder to be INVALID, because C1 finds the edit.
  - `test_undeclared_folder_and_broken_registry_are_invalid` now counts the record lines.
- **Measured full runs** (WSL, one process, at least 4 GB available before each start):
  - D49: **598 passed, 4 skipped, 7 xfailed** (full directory, 401 s, max RSS 237 MiB). The 7 xfails are F1a, F1b and F1c from the first review and R2-1 facts, R2-1 control, R2-6 and R2-9 from the second. The 4 skips are the opt-in slow test and the 3 tests that read pilot_r2 files.
  - The first full run after the code changes gave 33 failures: existing tests not yet adjusted for C1 and C2 (adjusted as described above), plus the not-yet-updated count line. The run quoted here came after those adjustments; no code changed between it and the commit.
  - D53: **101 passed** (61 s, max RSS 125 MiB).

## 6. One edge case found while making the change (`INFERENCE`, not changed)

- With one registry, an R10 re-run whose subset is the whole registered list (k at least the number of trials in every stage) has the original's registered-list SHA-256.
- The attempt check therefore counts that re-run as a G-30 repeat of the original, and the re-run folder is INVALID.
- Two tests with a two-trial list hit this, and they keep a registry of their own.
- No G6 list planned so far has a stage this small: the drafts use k = 1 against many trials per stage.
- If such a list is ever registered, the attempt check should exempt a declaration that names its original through `r10_of`. I have not built this; it needs a decision.
