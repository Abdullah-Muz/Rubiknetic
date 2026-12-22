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
