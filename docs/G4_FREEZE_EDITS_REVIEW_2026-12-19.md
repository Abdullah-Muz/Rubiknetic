# Independent check of `G4_FREEZE_EDITS_PROPOSAL.md` (2026-12-19)

Second reader of the proposal written on this branch at `1508b6c` (which lists "a review of the diffs by a second
reader" and "pytest on any patched tree" as not done). Check made by the coordinating session, not the proposal's author.
No frozen file in any worktree was changed; everything below ran in a throwaway clone in the scratchpad, since deleted.

## What was checked (`FACT`)

1. **Appendix B applies.** Extracted the `REC_freeze_prep_recommended_set.patch` block (390 lines) and applied it to a
   clean checkout of `g4-freeze-prep` `0f0258a` with `core.autocrlf=false`: `git apply --check` clean, applied; 5 files
   change (PREREG_REV3_CANDIDATE.md +/-126, pilot_r2/check_plans.py +30, run.py 7, scored_list.py 10, verdict.py 18).
   The four changed Python files parse.
2. **Tests on the patched tree.** `tests/test_g4_verdict.py`, `tests/test_g4_scored_list.py`,
   `tests/test_scored_g4_runner.py` (WSL venv, no MuJoCo): exactly **one failure**,
   `test_g4_verdict.py::test_run_stopped_never_changes_a_status_or_makes_an_incomplete_run_final` (assertion at `:298`).
   This is the test the proposal itself names as changing under R33A (summary table row R-33: "`test_g4_verdict.py:286-298`
   + a new test"). No other test in these three files fails. So applying R33A at the freeze must include rewriting that
   test and adding the new one; the proposal's patch does not contain the test change.
3. **E1 finding re-derived from the committed PR2 plans** (`experiments/D28_g4_planner/results/compiled/pilot_r2/seq_*.json`,
   12 plans, JSON only): `chosen.clear_m` ranges a_receive 10.9-19.1 mm (96 ops), turn 14.7 mm (42), carry 14.7 mm (64).
   Every plan has turn ops at 14.7 mm < 15 mm, so a literal "`clear_m` >= 15 mm transit" check, as §3.3 (2) words it,
   would refuse all 12 plans; carries all pass the 10 mm carry rule. `run.py` at `0f0258a` contains no `clear_m` check
   (0 occurrences). The proposal's E1 finding holds.

## Not checked

- Options other than the recommended set (Appendix A blocks were not applied one by one here; the proposal records
  30/30 `git apply --check`).
- `check_plans.py` gate G6 on the plans (proposal reports PASS for all 12; not re-run).
- The PREREG text edits were not read line by line for wording.

## Reading (`INFERENCE`)

The recommended set is mechanically sound. The one predicted test change (R33A) is real and must be part of the freeze
commit if R-33 option 1 is chosen; otherwise the freeze test groups go red.
