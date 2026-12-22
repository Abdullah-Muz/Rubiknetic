# Response to the review of the after-PR3 tools (2026-12-22)

**Written after PR3 launched (2026-12-22T17:16:02Z, `main` `49cac47`) and before any PR3 record was read.** Nothing
under `pilot_r3/run/` or `pilot_r3/logs/` was listed or opened; the only check was whether `logs/PILOT_DONE` exists.
No MuJoCo import, no simulation. Answers `docs/REVIEW_AFTER_PR3_TOOLS_2026-12-22.md` (`516f786`, findings 1-15) and
implements `experiments/D58_pr3_rca/PR3_RULINGS_BEFORE_READING.md` (`f526cb5`, V1-V4, R1-R7). Branch
`g4-post-pr3-plan`. `PR3_PRESTATED_READINGS.md`, `check_pr3_readings.py` (sha256 `dc57851b…`) and the rulings file are
unchanged. Labels: `FACT`, `INFERENCE`, `PROPOSAL` as `CLAUDE.md`.

Tests (`FACT`, WSL, one process, synthetic inputs only): `tools/test_post_pr3.py` 36, `experiments/D58_pr3_rca/`
163 (`test_apply_rulings.py` 15 new, `tools/test_fill_brief_d58.py` 51, `test_check_pr3_readings.py` 24 unchanged,
`tools/test_offline_tools.py` + `tools/test_replay_pr3.py` 73): 199 pass. The adversarial cases W1-W8, B1-B3 and
C1-C9 are now tests of the corrected behaviour, with the real D36 report shape (a section-a row for every registered
trial, rows without a record `present: false`; `pilot.run_code_commit` = the manifest commit with `+smoke`).

PR2 outputs unchanged (`VALIDATED_RESULT`): `fill_brief.py` PR2 mode on the real PR2 inputs gives sha256 `d0844290…`,
equal to blob `ac2ca3d` (`baeb035`) and the worktree file. `run_offline.sh` on D51's six records gives
`D51_pr2_rca`'s 10 files (csv tables equal after csv.writer's CRLF is normalised to LF, as git stores them;
`summary.json` and `trials.json` byte for byte). The ten-record run was refused, by design, because PR3's processes are
alive; `analyse.py`'s change adds a key only for non-PR2 labels (asserted in `test_pr2_pipeline_synthetic`).

## Findings

| # | Review proposal | Done (`FACT` unless marked) | Test |
|---|---|---|---|
| 1 | UNDECIDABLE unless the re-judge is AGREE | V1 in `post_pr3_lib.reading`: any status but AGREE (NOT RUN, DISAGREE, NOT_COMPARED) gives UNDECIDABLE for PASS and FAIL alike; the rejudge STOP says so. No override option was added: the rulings give none, and the user decides outside the script (commit-only path, list E). | `test_v1_pass_and_fail_need_agree`, `test_v1_disagreement_then_reading_is_undecidable` (W1, W2) |
| 2 | Run this branch's script by path; merge this branch first | `post_pr3.sh` uses the `post_pr3_lib.py` beside itself, not the tree's; the `merge2` STOP lists `g4-post-pr3-plan` first; runbook S1-S4, P1, 1.1 use `/mnt/c/dev/Rubiknetic_wt_post_pr3/tools/post_pr3.sh`. | `test_runs_its_own_library_not_the_trees`, merge order in `test_pass_walk_to_the_freeze_stop` |
| 3 | A ruling on resume | Ruling V2 (not loosened; `round2.py` untouched). Its consequence is printed at the `reading` and `derive` STOPs, after `--declare-ended`, in the runbook (3.0, 1.1 C/D) and in the PR3 brief for INCOMPLETE. | INCOMPLETE walk and brief tests assert the V2 text |
| 4 | Compare over records; list missing apart | `rejudge_compare` skips `present: false` rows and reports `missing_records`; `reading` lists `missing_trials`; `failing_trials` names trials with a record only. | `test_rejudge_compare_skips_rows_without_a_record`, `test_incomplete_real_shape_agrees_and_reaches_commit_and_scope` (W8 shape) |
| 5 | `fill_brief` ignores `present: false` | Section-a ids with a record must equal the tours; all section-a ids must be exactly s28163-s28172; the check file's missing trials must be the report's. | `test_pr3_incomplete_brief` (B1, real shape), `test_pr3_incomplete_check_file_must_list_the_missing_trials` |
| 6 | UNDECIDABLE unless exactly s28163-s28172 | V3: the trial list must be exactly those ten ids, label PR3, hold c1, once each, and the report must have exactly one row per registered trial. | `test_v3_exactly_the_ten_pr3_trials`, `test_v3_pr2_seed_ids_labelled_pr3_are_undecidable` (W3, W3b) |
| 7 | Manifest commit = launch commit; postmerge refuses a dirty tree | V4: `pilot.run_code_commit` without `+smoke` must equal `HEAD_at_launch.txt`'s head (exact string), else UNDECIDABLE. Postmerge refuses (exit 2) if `git status --porcelain -- <CONTROLLER_PATHS>` is not empty. | `test_v4_manifest_commit_must_be_the_launch_commit` (W4), `test_postmerge_refuses_uncommitted_controller_change` (W5) |
| 8 | Commit for all outcomes; scope for abandoned INCOMPLETE with a row; a route without `PILOT_DONE` | `commit` for PASS, FAIL, INCOMPLETE, UNDECIDABLE (UNDECIDABLE ends there); `scope` for INCOMPLETE only with `--abandon-row P-<n>`. Interrupted run: `post_pr3.sh --declare-ended P-<n>` (no process alive, `PILOT_DONE` absent) writes `experiments/D36_pilot_report/results/pr3_run_ended.json` in the main tree, never anything under `pilot_r3/`; every later call adds `--run-ended`. The D58 tools accept the same declaration (`tools/run_ended.py`): `fill_brief.py` (fixed path), `apply_rulings.py` and the checker (`--pilot-done <declaration>`), `run_offline.sh` (`D58_RUN_ENDED`), `replay_pr3.py` (`--run-ended`). Nobody writes `PILOT_DONE` by hand (runbook 1.1 D). | `test_undecidable_readings_commit_only` (W7), `test_incomplete_…` (W6), `test_run_ended_without_pilot_done_needs_an_explicit_declaration` (W8), D58 declaration tests |
| 9 | Checker command in the runbook | Runbook F4: run from the main tree with absolute worktree paths, then `apply_rulings.py`. Not run (PR3 has not ended). | – |
| 10 | List failing tours without an event | `fill_brief` prints them beside the checker's set reading; `apply_rulings` applies R5. | `test_pr3_fail_brief_quotes_checker_and_ruled_readings` (B3) |
| 11 | Document the explicit trial list | Runbook F4 and `run_offline.sh --help`: explicit trial list, new `--out`, omitted tours stated. | – |
| 12 | Readings from the PR3 folder; no missing records when COMPLETE | `fill_brief` refuses another `records_dir`, missing records with a COMPLETE report, and missing records that differ from the report's. | `test_pr3_readings_refusals` (B2) |
| 13 | `n_nonfinite` | Added beside `n_over_limit` for non-PR2 labels only. | `test_pr3_pipeline_synthetic`, `test_pr2_pipeline_synthetic` |
| 14 | `replay_pr3.py` guards | `HEAD_at_launch.txt` required; every `head` line must equal `--pilot-commit`; refuses this project's MuJoCo jobs (run.py, run_pilot.sh, seq_tour, replay, render, compile scripts) and any process naming mujoco or polypanda unless `--allow-concurrent P-<n>`; its own process tree is excluded. | four new tests in `test_replay_pr3.py` |
| 15 | Stale runbook text | P13 lists SC1_01, SC1_02 and P-217 (3); P-217 and P-218 are cited at the top; G-3 and G-4 are closed in the script (no `P-NEW` left; INCOMPLETE cites P-210 (2)). | `test_no_placeholder_rows_left` |

Section 2 of the review (the runbook walked on paper): runbook section 1.1 now gives one ordered command list per
outcome (A PASS, B FAIL, C INCOMPLETE, D interrupted, E INVALID/UNDECIDABLE).

## Rulings R1-R7

`experiments/D58_pr3_rca/apply_rulings.py` reads the checker's unchanged output, the D36 report (R5) and, for R3 and
R4 only, the records; it writes a second file with the checker's and the ruled reading side by side and every
difference listed (`differences`). Same guards as the checker (G1-G3: the PR3 set needs `--pr3-results-exist` and an
existing `PILOT_DONE` or a valid declaration; G2 on each record; output never overwritten, never under `pilot_r2/` or
`pilot_r3/`). `fill_brief.py --pilot PR3` requires its output with `--readings` and quotes both.

## Points reported, not changed (rulings stay as written)

1. **V1 also applies to INCOMPLETE.** `INFERENCE`: if `verify_g4.py` or `g4_criteria_dump.py` cannot process an
   incomplete or exception record, an INCOMPLETE run reads UNDECIDABLE and the walk offers only `commit`. The review
   observed exit 0 and "9 of 9 agree" with one record removed, so a plain missing record is unaffected.
2. **R3 when both attempts fail A2.** The checker classifies the first failing A2 decision of the receive. The ruling
   names "the failing attempt's own H1"; the tool keeps the checker's choice of decision and uses that decision's own
   H1 (`H1_<k>#<n>` for a retry). If the ruling means the last attempt, that would need a new ruling.
3. **Implementation choices, each the less conclusive option** (`INFERENCE`): R7 makes the ruled set reading
   NOT_DECIDABLE_FROM_RECORDS when any event is not decidable (neither explained nor "new"); R5 turns
   NO_FAILURE_EVENT into NOT_EXPLAINED_BY_PR2_MECHANISMS when a failing tour has no event (besides EXPLAINED into
   PARTLY_EXPLAINED); R4 treats an absent (null) first-closure aperture like a non-finite one.
4. **Not re-run:** the pilot_r3 dry run (`pilot_r3/dryrun/dryrun.sh`, 42 checks) calls `post_pr3.sh`; it starts
   `run.py`'s main with a stand-in executor and was not run while PR3 runs. Its reading may now be UNDECIDABLE under
   V4 if its manifest commit differs from its launch head. No PR3 record, replay or simulation was run.

## Second review (`docs/REVIEW2_AFTER_PR3_TOOLS_2026-12-22.md`, `960fc48`) and addendum 2 (V5, V6, `00780704`)

**Also written after PR3 launched and before any PR3 record was read.** The only look at the main tree's `pilot_r3/`
was the existence check for `logs/PILOT_DONE` (absent each time). The fixed files are unchanged: `PR3_PRESTATED_READINGS.md`,
`check_pr3_readings.py`, the rulings file, both reviews, the D51 files and `round2.py`.

Tests (`FACT`, WSL, one pytest at a time, synthetic inputs only): `tools/test_post_pr3.py` 48 and
`experiments/D58_pr3_rca/` 182, which is 230 in total. The D58 count breaks down as `test_apply_rulings.py` 20,
`tools/test_fill_brief_d58.py` 55, `test_check_pr3_readings.py` 24 (unchanged), `tools/test_offline_tools.py` 41,
`tools/test_replay_pr3.py` 34 and `tools/test_readings_pr3.py` 8 (new). All 230 pass.

PR2 outputs are unchanged (`VALIDATED_RESULT`):
- `fill_brief.py` PR2 still produces sha256 `d0844290…`, equal to blob `ac2ca3d`.
- `run_offline.sh` on D51's six records matches `D51_pr2_rca` on 10 of 10 files, once csv.writer's CRLF is normalised.
- The ten-record run is refused while PR3's processes are alive, as designed.

| # | Finding | Answer |
|---|---|---|
| 1 (High) + V6 | A lost `start<k> exit N` line turns a clean 10 of 10 into FAIL | **Fixed.** A COMPLETE run whose kill-and-resume check is neither PASS nor FAIL now reads **UNDECIDABLE**. Every undecided check and its detail is named in `kill_resume_pending` and in `undecidable_why` (V6). A check that reads FAIL still fails PR3. If a tour fails as well, it is listed beside the V6 reason; V6 is applied as written. `round2.py` is untouched. Tests: `test_v6_…`, `test_pending_kill_resume_check_reads_undecidable_through_the_walk`, and rehearsal case 2. |
| 2 + V5 | The declaration is weakly tied to its run; a declared run can PASS | **Fixed.** There is now one implementation, `experiments/D58_pr3_rca/tools/run_ended.py`, used by `post_pr3_lib.py` and by every D58 tool. A declaration must name a row that exists in `docs/DECISION_LOG.md`. It records the launch commit and launch time from `HEAD_at_launch.txt`, plus the start state (the STARTS.txt line count and the `start*.log` list). All of these are re-checked on every use, and the declaration time must not be before the launch. **Any later start makes the declaration invalid**, and a new row is needed. `--abandon-row` and `replay_pr3.py --allow-concurrent` must also name existing rows. V5: a declared run that would read PASS reads UNDECIDABLE; FAIL and INCOMPLETE stay as read. The check file's `15_run_ended_by` says whether `PILOT_DONE` was present and names the row. `fill_brief.py` refuses a check file that disagrees with how the run ended. |
| 3 | The checker and `apply_rulings.py` can read records while a run is alive | **Fixed.** `apply_rulings.py` now refuses a PR3 set while `run.py`, `seq_tour` or `run_pilot.sh` is alive, or if the process list cannot be read. It accepts only the two fixed main-tree markers (`pilot_r3/logs/PILOT_DONE`, or the declaration). The checker's file is fixed, so the new `experiments/D58_pr3_rca/tools/readings_pr3.sh` runs those guards before it calls the checker and then `apply_rulings.py`. Runbook F4 and lists A-D call this wrapper. |
| 4 / A1 | Second attempt's values missing | **Fixed.** Each A2/I1 event lists every attempt with its phase, aperture, band, ok, and misB_z from its own H1 pose; the deciding attempt is marked. The brief quotes them. |
| 5 | A missing record skipped silently | **Fixed.** A trial with no record file is refused unless the checker listed it in `missing_records`; the refusal names the folder. |
| 6 | V1 can turn a clear FAIL into UNDECIDABLE | **Listed, not loosened.** With V1, `failing_under_both_scorers` names the tours that both `verify_g4.py` and `criteria.py` fail, and the reason states that P-212 (2) then leaves no way to PASS. The reading stays UNDECIDABLE under V1. |
| 7 | V4 ignores everything after `+` | **Fixed.** The manifest commit must equal `<launch commit>+smoke` exactly. |
| 8 | A failed `ps` reads as "nothing running" | **Fixed** in `post_pr3.sh`, `readings_pr3.sh`, `apply_rulings.py`, `run_offline.sh` and `replay_pr3.py`: a non-zero exit or empty output is a refusal. |
| 9 | `kill_resume 0` with "n/a" would read PASS | **Fixed.** `kill_resume 0` at launch reads UNDECIDABLE (P-212 (2) repeats the planned stop and resume). |
| 10 | The brief does not check which report the ruled file used | **Fixed.** `inputs.report_sha256` must be the given report's. |
| 11 | Runbook details | **Fixed.** The summary is corrected (six branches; D-3 already takes PR3, `4d89df6`; V5/V6 named). Lists A and B gain step 3a, which commits the readings and the brief before merge 2. F4 and F5 outputs are named after the report, so a second walk gets its own. The manual resume has an exact command (section 3.0, also printed by the `derive` STOP). `fill_brief.py` accepts readings made with an explicit trial list; the brief names the left-out tours and treats them as missing records, and `apply_rulings.py` does the same. That last part is an `INFERENCE` from the checker's own rule for a missing record, not a new ruling. |
| 12 | `dryrun.sh` no longer runs on today's `main` | **Not changed; reported.** The file is under `pilot_r3/`, which nothing may write to while PR3 runs. `PROPOSAL`: after PR3, skip the patch-apply lines (49, 54) when `git apply --check --reverse` shows the patch is already on `main`. |
| Rehearsal | Six outcomes as a committed test | **Done at walk level:** `tools/test_post_pr3.py::test_six_outcome_rehearsal`. Each kill-and-resume section is computed by the real `round2.kill_resume_check`, and the real `post_pr3.sh` and library are used; the report and the re-judge are stand-ins. Readings now: PASS; UNDECIDABLE (was FAIL); INCOMPLETE; FAIL; INCOMPLETE; UNDECIDABLE (was PASS). The runner-level form (`run.py` main with the stand-in executor) is **not** committed. It needs a clone of `main` at the launch commit, because `pilot_r3/trials.json` and the compiled plans are not on this branch, and it spawns runner workers while PR3 runs. `PROPOSAL`: run it after PR3. |

Points reported, not changed:
1. V6 was applied as written, even when a tour also failed (UNDECIDABLE, not FAIL). **Superseded by ruling V7**
   (addendum 3, `d5193258`); see below.
2. After a manual resume without `PILOT_DONE`, the old declaration lapses (V5, finding 2). The user must record a new
   row before the walk can continue. This is by design.

## Ruling V7 (addendum 3, `d5193258`)

**Written after PR3 launched and before any PR3 record was read** (`PILOT_DONE` absent). `post_pr3_lib.reading`:
run state COMPLETE, no V1/V3/V4 reason (so the re-judge is AGREE), at least one tour with a record failing, and a
kill-and-resume check that is neither PASS nor FAIL now reads **FAIL**. The pending checks are still named in
`kill_resume_pending` and in a `reading_notes` entry "V7: …"; `post_pr3.sh` prints both. With no failing tour, V6
(UNDECIDABLE) stays. V1, V3 and V4 keep priority (checked first). V5 only blocks a PASS, so a declared run with a
failing tour and a pending check reads FAIL. No path to PASS was added: a PENDING check never satisfies row 5.
`fill_brief.py --pilot PR3` accepts the report and a FAIL check file with pending checks only in the V7 case (at least
one failing tour with a record) and quotes the pending lines in the brief. PR2 mode is unchanged: `p200` takes the V7
case only with `pr3_v7=True`, and the PR2 brief is still sha256 `d0844290…`. Tests: `tools/test_post_pr3.py` 53 (V7: a
failing tour + pending; all tours passing + pending; a failing tour + pending + DISAGREE; a failing tour + pending in a
declared run; the walk), `experiments/D58_pr3_rca/` 183 (`test_pr3_v7_fail_check_file_with_pending_checks_is_accepted`).
