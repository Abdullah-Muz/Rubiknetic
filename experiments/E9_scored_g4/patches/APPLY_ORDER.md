# Freeze-time patch series (P-202 (2)): order, sources, tests

**Status: `PROPOSAL` tooling for an approved change set.** P-202 (2) (main `085334c`) approved the content: Appendix B
with Appendix C and E3A of `docs/G4_FREEZE_EDITS_PROPOSAL.md`, the reason mapping of
`docs/G4_REASON_MAPPING_PROPOSAL.md` with its companion `verify_g4.py` change in the same step, the snapshot-based
`test_live_pr2_partial_read_only` (freeze rehearsal F2 (b)) and SR-5. Each is applied **only at the G4 freeze, after
the PR2 verdict, with its tests**. Nothing here is applied on any branch. Labels: `FACT`, `INFERENCE`, `PROPOSAL`.
P-204 (2) (main `3b9dfaf`) confirmed that the approval includes part B (05). P-204 (3) adopted a part D (09) on
condition that it is validated in a throwaway clone, leaves every D10 pass/fail and first failing criterion unchanged,
and **is reviewed before it is applied**: 09 is **AWAITING REVIEW** (note 5), and `tools/apply_freeze_patches.sh`
refuses to apply the series while 09 is listed in its `AWAITING_REVIEW_REAL`.

`p200_4_extra_rest.patch` in this folder is **not** part of this series: it is the P-200 (4) commit of merge 1
(`tools/post_pr2.sh` merge1 STOP).

## When and how (`PROPOSAL`)

At the `freeze` STOP of `tools/post_pr2.sh` (after merge 1, the report, the P-200 (1) reading PASS, merge 2,
and whatever D-3 / D45 / GIF steps the user ran), in the main tree, before the freeze tests:

```bash
bash tools/apply_freeze_patches.sh --check --selfcheck-key PR2/s<N>   # whole series against HEAD; changes nothing
bash tools/apply_freeze_patches.sh --selfcheck-key PR2/s<N>           # same check, then git apply --index in order
```

`PR2/s<N>` is the P-200 (3) key that `post_pr2.sh` prints (derive A6, freeze STOP). The E3A patch writes
`PR2/s28151`; any other key makes the script refuse (a user decision: change and re-review E3A, or E3 option B). The
script refuses (exit 2, nothing changed) if a merge is missing, a patch file is missing, unlisted or changed (SHA-256
below), a touched file differs from HEAD, or any patch fails `git apply --check` after the ones before it (checked in a
temporary index from HEAD). It stages the result and **never commits**: the patched files go into the freeze commit
with the other freeze edits (revision 3 fill, `FROZEN = True`, scored list), which the user approves.

## Series

| # | File | Source and approval | Files touched | Tests to run after it | SHA-256 |
|---|---|---|---|---|---|
| 01 | `01_appendix_B_recommended_set.patch` | `G4_FREEZE_EDITS_PROPOSAL.md` Appendix B (`REC_freeze_prep_recommended_set`, base `g4-freeze-prep` `0f0258a`); byte-identical to the document's block; P-202 (2) | PREREG_REV3_CANDIDATE.md, pilot_r2/check_plans.py, run.py, scored_list.py, verdict.py, new seed_search_ack.json | with 02 (alone, `test_g4_verdict.py` has the one predicted R33A failure) | `82e77234d0faf52a036e203ea4bed2934d60651d166019ab6b646868caa8c725` |
| 02 | `02_appendix_C_tests.patch` | Appendix C (`REC_tests_appendix_C`, base 0f0258a + B); byte-identical; P-202 (2) | check_plans.py, run.py (`FROZEN_PATHS`), new tests/test_g4_check_plans.py, tests/test_g4_verdict.py | `tests/test_g4_verdict.py tests/test_g4_scored_list.py`, `tests/test_g4_check_plans.py`, `tests/test_scored_g4_runner.py` | `6dc1b96cfbb8ade17dc18db02c657e3ac76102fb022e8c75ec77e8be3ce3c206` |
| 03 | `03_E3A_selfcheck_defaults_pr2.patch` | Appendix A `E3A_selfcheck_defaults_pr2` (base 0f0258a); byte-identical; P-202 (2). Carries two `⟦FILL: confirm⟧` comments; the script compares the key | tools/freeze_groups.py, tools/freeze_tests.sh (not frozen) | `tools/freeze_groups.py list` (exit 0), `tests/test_freeze_groups.py`, `bash -n tools/freeze_tests.sh` | `24501a1ca1889378bdb28e992d6818395b1fdb54e68930ea54c650cd68efbe86` |
| 04 | `04_reason_mapping_A_criteria.patch` | `G4_REASON_MAPPING_PROPOSAL.md` Appendix A `reason_mapping_A` (RM-1); byte-identical; P-202 (2) | PREREG, criteria.py, tests/test_g4_criteria.py | with 05-06 | `388c7eb3450081a20dd13dc576c44b52e98a73d7e6f5fb241026bf01bf3725c6` |
| 05 | `05_reason_mapping_B_section_order.patch` | `reason_mapping_B` (RM-2: within a section, `first_failing_criterion` follows the §5.x text order); byte-identical; see note 2 | PREREG, criteria.py, tests/test_g4_criteria.py | with 06 | `856848aa011224a202acd34d8156a2ec9b5db3118760e8e146537aea6edb5fc0` |
| 06 | `06_reason_mapping_C_verify_g4.patch` | `reason_mapping_C_verify_g4` (RM-3, required with 04); byte-identical; P-202 (2) | tools/verify_g4.py, tests/test_verify_g4.py (not frozen) | `tests/test_g4_criteria.py`, `tests/test_verify_g4.py tests/test_verify_g3.py`, D36 `test_report.py`; then `tools/g4_criteria_dump.py` + `tools/verify_g4.py --compare` on D10 (6 of 6 agree expected) | `881dfe520960efd3872a4f8456ce5b855f1c27500cbc2e3fd81ba2e4b3a7810a` |
| 07 | `07_SR5_carry_crosscheck.patch` | `G4_SCORED_RUN_REHEARSAL_2026-12-19.md` 5.1 (SR-5); **regenerated** (note 1); P-202 (2) | criteria.py, tests/test_g4_criteria.py | `tests/test_g4_criteria.py` | `90ca362197885d57b81c0c113f991c3b33afe69fc021b4a5a5fb8f246a90a5f5` |
| 08 | `08_F2b_snapshot_live_pr2_test.patch` | `G4_FREEZE_REHEARSAL_2026-12-19.md` 6B (F2 (b)); **regenerated** (note 1); P-202 (2) | experiments/D36_pilot_report/test_pr2_report.py (not frozen; REST via EXTRA_REST) | D36 `test_report.py test_pr2_report.py test_pr2_progress.py` | `dc408184943e0421dc90c1b98e1f5d3dd9223b485812ac76a226495bd30e2847` |
| 09 | `09_reason_mapping_D.patch` | `G4_REASON_MAPPING_PROPOSAL.md` part D (RM-5), section 9 and Appendix A `reason_mapping_D`; byte-identical; P-204 (3); **AWAITING REVIEW (P-204 (3))** | PREREG, criteria.py, tests/test_g4_criteria.py, tools/verify_g4.py, tests/test_verify_g4.py | `tests/test_g4_criteria.py`, `tests/test_verify_g4.py tests/test_verify_g3.py`; then `tools/g4_criteria_dump.py` + `tools/verify_g4.py --compare` on D10 (6 of 6 agree expected) | `7423d6aaa6ab74e7f600a035b5e807a04ce033fd7e8a31cf83bfff39e8fc0e7d` |

`FACT` (2026-12-19, throwaway WSL-git clone, push disabled, deleted afterwards): on `main` `085334c` + the merge-plan
9.6 merges (`g4-launcher-fix` `f8510f7`, `g4-pr2-report` `3399496`, the P-200 (4) patch, `g7-repro-guide` `58a70de`,
`g4-freeze-prep` `0f0258a`, `g4-d45-inject` `d086e72`, `g4-tour-gif` `a8fc89c`, `g4-postpilot-prep` `de3e15f`) the
eight files apply in this order with plain `git apply --check` / `git apply --index` (no `--recount`), and the
result is byte-identical to applying them one commit at a time. Test results: `docs/G4_FREEZE_REHEARSAL_3_2026-12-19.md`.

## Notes

1. **Regenerated patches (`FACT`).** The SR-5 and F2 (b) blocks do not apply as printed in their documents: SR-5's
   blank context lines lost their leading space, its hunk headers count lines that are not there, and without
   `diff --git` separators `--recount` reads the second file's `--- a/` line as a deletion; F2 (b)'s hunk header counts
   three trailing context lines (two blank lines and `def test_no_mujoco_imported():`) that the printed block lacks, so
   git treats the hunk as anchored at the end of the file and refuses it. 07 and 08 were made by restoring exactly
   those lines, applying, and writing `git diff` of the result. The code and test lines are the documents' lines,
   unchanged (`git diff` of 07/08 against the documents' `+`/`-` lines: identical text).
2. **RM-2 (05) (`INFERENCE`).** P-202 (2) approves "the clearer Appendix A failure-reason mapping (this document)".
   The document lists part B as its own decision item RM-2 ("adopt (fixes a text/code mismatch)") and its section 8
   applies A, then B, then C. The series follows section 8. If the user reads P-202 (2) as covering part A only, 05 is
   removed from the series (and from `SERIES_REAL`) before the freeze; 04 and 06 do not depend on it to apply, but
   without it the re-judge can report a "first failing criterion" DISAGREE for a tour that fails two ids of one section.
3. **Not in the series.** E4A and E7A (runbook text on `g4-launcher-fix`, part of the proposal's recommended set, §3)
   are not named in P-202 (2), which lists Appendix B, C and E3A; they are a question for the user (rehearsal 3
   finding). A `min_free_mem_gb` value change (only if PR2's P-200 (2) value exceeds 2.0) and `D10_COMPUTE_H`'s value
   beyond Appendix B's E2A are separate freeze edits with their own DECISION_LOG rows.
4. **G6 follow-up.** With 04 applied, G6 tests that pin the old G4 reason `OTHER` fail once `g6-offline-tools` is
   merged (after the G4 freeze, P-201 (3)), unless G6's mode-aware expectations cover them; post-freeze follow-up
   (`docs/G4_FREEZE_REHEARSAL_3_2026-12-19.md` section 3). Part D (09) changes G6's expected G4 reason for three of
   its ten stop-rule cases (note 5).
5. **Part D (09), AWAITING REVIEW (`FACT`, 2026-12-19, throwaway WSL-git clone, push disabled, deleted afterwards).**
   Made with `git diff` in a clone of `main` `3b9dfaf` + the merge-plan 9.6 merges (`g4-postpilot-prep` at `76de25b`)
   + patches 01-08 applied by this script; it applies after 08 (`docs/G4_REASON_MAPPING_PROPOSAL.md` section 9 has
   the rule, the D10 table, the ten G6 cases and the test results). It touches only the reason of stopped clean tours:
   every D10 pass/fail, first failing criterion, criterion-id set and reason is unchanged. Before it is applied, the
   review is recorded and `09_reason_mapping_D.patch` is removed from `AWAITING_REVIEW_REAL` in
   `tools/apply_freeze_patches.sh` in a reviewed commit; if the review rejects it, 09 is removed from the series,
   `SERIES_REAL` and this table instead (01-08 do not depend on it). G6 follow-up: with 09, G6's
   `g4_reason_mode.STOP_CASE_G4_REASON` (one value, `HANDOFF_FAILURE`, for all ten mapped cases) must become per-case
   (`EXCESS_FORCE` for "jam_stop" and "jam_stop+R2", `OTHER` for an unregistered reason); 09 adds no line above
   `criteria.py`'s `failure_reason`, so it moves none of G6's criteria.py citations.
