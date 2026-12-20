# Responses to `REVIEW_OPTA_INDEPENDENT.md` (D57 revision 1, 2026-12-20)

The review is unchanged. Nothing was simulated, compiled, replayed or rendered. The decision-table revision was
committed (`ddb1ce7`, 19:23:24 UTC) before any D51 replay output existed. At that time
`C:\dev\Rubiknetic_wt_pr2_rca\experiments\D51_pr2_rca\out\` held only `out/queue/.lock` (0 bytes, 17:23:44 UTC), with
no queue log, no job record and no replay folder. Revision 0 is `fd413d8`. Changelog: `DECISION_TABLE.md` §6.

## Medium findings: all fixed

| # | Fix | Where | Tests |
|---|---|---|---|
| M1 | A1S also serves the A4 sweep, in the launcher and in `seq_tour_dev.py`. A4 on A1S requires `--stop-after a4:<scope>`: the job `stops_a4<scope>` (`sweep.py stops`) sets each seed's stop to the number of handoffs before its base plan's first in-scope turn. Seeds without an in-scope turn are left out, and fewer than 4 seeds makes the sweep UNDECIDABLE (A4 not tried). The grid and selection rule are pre-stated (`sweep.py select`). | `DECISION_TABLE.md` §4, `sweep.py`, `run_candidate.sh`, `seq_tour_dev.py` | `test_a4_sweep_on_a1s_per_seed_stops`, `test_sweep_*`, refusals, `test_seq_tour_dev_a1s_for_a1_and_a4_only_and_main_tree_e9` |
| M2 | S1: First is **A1 `sides=B`**, Second A2 `mode=ab`, for D51's reason (`OPTION_DESIGNS.md:52`, `README.md:374`). | §3.2 | `test_s1_follows_d51_a1_first`, `test_markdown_rows_match_code` |
| M3 | One fixed order: gates → one governing row per event (E18 X4 > Q1; E8 C5b > Q4; K7 S4 > S3 > S1/S2) → families merged and ordered by the number of events they are First for, ties A5 → A4 → A1 → A2, R17 puts A5 before A4 → then the Seconds. Revision 0's "X4 over C5 for t18" is corrected. `decide.py` implements it, and the markdown rows are tested against the code. | §3.3, `decide.py` | `test_d57_decide.py` (8) |
| M4 | A machine-wide lock **shared with the queue**: its own lock file `.../D51_pr2_rca/out/queue/.lock`, opened read-only and never created, held around every heavy job from the gate check to the job's end. The process pattern adds the queue scripts, other launchers, `replay*.py` and `x_t18_variants.py`. The launcher's own process tree is excluded by ancestry. Queue-side suggestions: `NOTE_FOR_QUEUE_BRANCH.md` (`g4-pr2-rca` not edited). | `run_candidate.sh` | `test_global_lock_*` (2), `test_queue_and_replay_processes_block` (5), `test_own_process_tree_never_blocks` |
| M5 | D2 is labelled "reused development seeds; not held out" in §2, §4 Verdict use and `dev_seeds.py`. The D2 rule is enforced: D2 runs only after a D1 PASS of the same label with the same ON and eval code hashes, once per label, and OFF on D2 only after some PASS. Every evaluation record carries `blocks` and `held_out`. | §2, `run_candidate.sh`, `dev_eval.py`, `dev_seeds.py` | `test_d2_rule`, `test_eval_records_held_out_status_and_cfg` |
| M6 | Plan-aware matching (`dev_eval.plan_identity`, `Matcher`): S2 and A1-2, and A4-3's pairing, compare by handoff / turn / op identity read from each record's plan file. A plan-changing candidate with unreadable plans gives UNDECIDABLE. S5 checks the plan files. | §4, `dev_eval.py` | `test_plan_identity_uses_seq_tours_numbering`, `test_s2_matches_stops_by_identity_not_index`, `test_s2_undecidable_*`, `test_a1_2_matches_retries_by_handoff_identity`, `test_s5_checks_plan_files` |
| M7 | Every `.ok` / `.failed` carries `code_group`, `code_sha1` and `head`. `<job>.code` lists the sha1 of every file of the group and of the git-ignored artifacts (robot model, gripper calibration, magnet table). A resume across a change is refused, with the changed files named. Records without a code version are refused. `identity` re-runs at every launch. | §4, `run_candidate.sh` | `test_code_version_recorded_and_resume_refused_on_change`, `test_record_without_code_version_refused`, `test_full_fake_run_then_resume` |

## Minor findings

| # | Response |
|---|---|
| m1 | Agreed. "No `harness_error`" is added to the dynamic acceptance rule. The wording is corrected in `DECISION_TABLE.md` §1 and in the `flag_off_identity.py` docstring (test). |
| m2 | Agreed. `dev_seeds.under_e9` covers this worktree's and the main tree's E9, equal or under it, and is used by `seq_tour_dev.py` and `dev_compile.py` (tests). |
| m3 | Agreed. The launcher refuses when `pilot_r2/` is absent (test). |
| m4 | Agreed. The scope of the process gate is stated in the header and in §4. |
| m5 | Agreed. The estimate is corrected (§4). |
| m6 | Agreed in part. The displacement across the push is recorded in both grippers' frames (audit poses, after the run; `displacement_mm`). **Declined: re-centring the in-grip estimate.** It would need a `seq_tour.py` edit, which would break the flag-OFF identity, or a cube-pose read inside the hook, which P-16 and the blindness test forbid. |
| m7 | Agreed in part. The giver's target now ramps at `CLOSE_RATE` (minimum 0.2 s), and the realized static-model pad force and the drive-range flag are logged (test). **Declined: a pass/fail check of the realized force against `f_hold`.** It is a model reading (about 1 N/mrad), and any band would be invented now. It stays recorded. |
| m8 | Agreed. "No row → no candidate" is stated. Rows with no candidate are written "none", and `decide.py` implements this (test). |
| m9 | Agreed. `compile_batch._one` is used, and A3p has the same exception record (test). |
| m10 | Agreed. The deviation from `--start extended` is stated (§4). |
| m11 | Agreed. One pre-stated `sides=AB` confirmation run at the selected cell on A1S, falling back to `sides=B` (§4). |
| m12 | Agreed. `flag_off_identity.py --manifest` checks the artifacts' sha256 (D41's rule; test). The launcher passes the PR2 manifest (read only) and refuses if it is unreadable. The dynamic regression's acceptance rule requires this check in both checkouts. |
| m13 | Agreed. Every A1 receive logs its geometry (parallel / orthogonal, from FK), and A1-1 is reported per geometry (test). The torsional-friction basis is unchanged and still `INFERENCE`. |

## State after revision 1 (`FACT`)

- D57 tests: 146 passed (98 before), all with fakes, no MuJoCo.
- `flag_off_identity.py` (static): PASS. The rebuilt blob is `6d77ad2e…`, with 9 guards and 447 table files equal.
  `seq_tour.py` is not touched by this revision.
- `tests/test_d28_seq_tour_static.py`, `tests/test_d42_carry_fixes.py`, `tests/test_d42_memory_fixes.py` and
  `experiments/D52_receive_squaring/test_a2_match.py`: 82 passed.
- The dynamic flag-OFF regression is still NOT RUN.
