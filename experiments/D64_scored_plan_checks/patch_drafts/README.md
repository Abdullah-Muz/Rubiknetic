# Patch drafts for the rule on touching plans

2026-12-26. **DRAFTS, applied nowhere.** They only make sense if the user says yes to `QUESTION_DRAFT.md`; no answer is recorded here. If the answer differs, they have to change. They need a review of their own. No program outside this folder was changed.

## What each one does

| Patch | Files | Content |
|---|---|---|
| `A1_scored_list_path_touches.patch` | `scored_list.py`, its test | new reason `path_touches`, category `separate`; evidence: checksum of the plan and of the gap result; all from one measurement |
| `A2_fill_reads_gap_result.patch` | `fill_scored_trials.py`, its test | needs `--gap-result` and `--gap-pin`. A touching plan becomes `path_touches` and the next draw is taken. A plan that is missing in the result, is another file or has an unmeasured path is a refusal, never a skip. At the end the check of `gap_check.py confirm` must find nothing |
| `A3_provenance_checks_gap_result.patch` | `plan_provenance.py`, its test | a touching draw must compile again to the same file; runs `gap_check.py confirm` as a program of its own, both ways; both options are required |
| `B1_frozen_paths_d64.patch` | `run.py`, `tests/test_scored_g4_runner.py`, `tools/sim_import_graph.py` | the three programs of D64, their tests and the gap result `results/scored_g4_gaps.json` become frozen paths: 90 instead of 85 |
| `B2_FC2_new.patch`, `B3_FC3_new.patch` | `tools/test_post_pr2.py`, `tests/test_scored_g4_runner.py` | **in place of** FC2 and FC3: 90 paths and their checksum |
| `B4_d3_pin_new.patch` | `fault_smoke_d3/test_fault_smoke_d3.py` | **in place of** the text edit P16: 90 instead of 82 |

## When

1. **D64 on `main`,** its ten waiting tests passed, the 28 plans measured again, the checksum in the log.
2. **A1, A2, A3 after the D-3 fault tours and D45, before the scored plans are compiled** (runbook P10). Not earlier: the D-3 start check (`frozen_check.py`) refuses a changed frozen file that is not on its list, and `tests/test_g4_plan_provenance.py` is not on it.
3. A1 changes `scored_list.py`, which patch 01R changes too. If the review branch for the pre-registration text exists by then, its check 3a stops, and the branch has to be rebased (`FREEZE_COMMIT_EDITS.md` 2.0).
4. In the freeze commit: S, SC1_02, FC1, (FC4), then **B1, B2, B3, B4**.

## Tried (`FACT`, on copies, without MuJoCo)

- Base: `main` (`f7d2846d`) with `g4-freeze-prep`, `g4-d45-inject`, `g4-tour-gif`, `g4-postpilot-prep` and `g4-freeze-r3` merged (no conflict), then T1 to T3, SC1_01, E4A, E7A.
- **The complete series applies with the drafts in it:** A1 to A3, then 01R, 02, 03R, 04 to 09, SC1_02, FC1, RW4A, RW7, RW8, FC4A, then B1 to B4. RW4B and FC4B were not tried.
- A1 and A3 also fit `main` and `g4-freeze-prep` as they are; A2 needs `g4-freeze-r3`.
- Tests on the finished state: `test_g4_scored_list.py`, `test_g4_plan_provenance.py`, `test_fill_scored_trials.py` (76 together), `test_g4_check_plans.py` (22), `test_sim_import_graph.py` (8), the tests about frozen paths in `test_scored_g4_runner.py` (5) and in the D-3 kit (1), the tests about lists and counts in `test_g4_verdict.py`, and the 33 of D64 that need no MuJoCo: all pass.
- On the real stored result with the trial list of PR3, `plan_provenance.py` calls `confirm` and gets "in order"; a wrong checksum and a free plan listed as touching are found.
- **Not run:** everything that needs MuJoCo, the real compiler or the records of tours; the whole test files `test_scored_g4_runner.py` and `test_post_pr2.py` (only the tests about frozen paths of the first; of the second only its new number was written).

## Texts that have to follow (not written here)

| Where | What |
|---|---|
| `patches/APPLY_ORDER_VARIANT_B.md` | rows for A and B; checksums of the new FC2 and FC3 |
| `patches/FREEZE_COMMIT_EDITS.md` 2.0 | `FREEZE_ADD` must also name `experiments/D64_scored_plan_checks/results/scored_g4_gaps.json`; otherwise the check of the staged files stops |
| the same, 2.3, 2.5, 2.7 | 85 becomes 90; P16 is replaced by B4 |
| runbook, steps 10 and 11, and P10 to P13 | list, measurement, fill with the two new options, `confirm`; `plan_provenance.py` with the two new options |
| the seed search before the freeze (`seed_search.py --own`) | the gap result and the plan lists contain the draws, so they must be named as own files |
| pre-registration §3.3 (3), (4), (6) | reason, count and rule, after the patches (P-211 e) |
| `⟦FILL: DECISION_LOG row⟧` | stands in all three programs of part A; to be filled when they are applied |

## What the reader should look at

1. **A2, `touch` and its place in `build`:** is it asked only after the other reasons, and can no path lead from "not measured" to a replaced draw?
2. **A2 and the 5 % limit:** a second touching plan is refused by the existing rule R8. Is that the stop that the rule means?
3. **A3, `compare`:** a touching draw is expected to compile "ok". Can a trial, or a draw with another reason, profit from that?
4. **A3 runs `confirm` as a program of its own** and does not import it, because the scan of frozen files refuses a path in `plan_table.py` that it cannot work out. The programs are in the frozen list instead (B1). Is that enough?
5. **B1:** is `results/scored_g4_gaps.json` the right place for the result, and is it right that a scored start is refused while it is missing?
6. The scored list itself does not name the gap result unless a draw was replaced; the fill report and the provenance report do. Is that enough?
