# Review request: patch 01R and the variant-B freeze tooling (R3B, P206) (`PROPOSAL`; request for an independent review)

**Headline.** Please give an independent verdict on whether patch 01R meets these conditions. They follow P-206's form
for patch 09:
- **(a) validated:** 01R applies in a throwaway clone of the real merged base, and the affected tests pass;
- **(b) re-judge unchanged:** every D10 and PR2 pass/fail and first failing criterion is the same when re-judged
  with 01R in the series;
- **(c) reviewed:** an independent reviewer has checked it.

Also check that 01R says nothing untrue under variant B (P-211). The verdict to return is APPROVE, APPROVE WITH CHANGES
or REJECT, with findings by severity.

Basis: P-211 (e) ("Freeze patch 01 is regenerated so that its item 17 no longer says the straddle fault path went
untested") and P-212 (6) (01 regenerated; SHA-256 re-recorded in `APPLY_ORDER.md` and `SERIES_REAL`; "all are
independently reviewed before the freeze (review M4)"). Both are recorded on `main` in `cf6f6ad`. Branch:
`g4-freeze-r3`. The reviewer was not involved in writing 01R. Please do not take the author's results on trust:
re-derive them.

## Items under review

| File (in `experiments/E9_scored_g4/patches/`) | SHA-256 |
|---|---|
| `01R_appendix_B_recommended_set_variant_b.patch` | `b73e82285000c7067d3ea94da33c460f890c70208513773354b0bdb6cba26347` |
| `R3B_apply_freeze_patches_01R.patch` | `ecd821f9235375fe2637fa4cf94dd2dcc83f1b9ee1774c225c9ebb5592ba5d79` |
| `P206_release_09_from_awaiting_review.patch` | `22fb76a7ec74496556dc8fcb7183dab1522cc3f780e67ef13dcc31713e0caccd` |
| `E4A_allowed_tag_sg10_runbook_launcherfix.patch`, `E7A_runbook_step14_launcher_launcherfix.patch` (extraction only) | `d88bda2b…4164`, `f2a22a66…ad43` |

Context: `01R_DIFF_OF_DIFFS.md` (what changed and why, and F1-F5) and `APPLY_ORDER_VARIANT_B.md` (order, hashes, the
author's validation). Out of scope: 03R and `R3_apply_freeze_patches.patch`, which have their own review under
P-212 (6), and the PREREG hold-text rewrite, which is reviewed with the freeze commit (P-211 (e)).

## What the reviewer must check

**A. 01R is 01 with item 17 changed, and nothing else (identity).**
1. Recompute the SHA-256 of 01 (`82e77234…`) and of 01R (above).
2. Check out `g4-freeze-prep` `0f0258a` and `git apply` 01. Confirm that `git diff --abbrev=7` (with `git add -N` on the
   new file) reproduces 01 byte for byte. Then replace only item 17 by 01R's three lines and confirm that this
   reproduces 01R byte for byte.
3. `diff 01 01R`: exactly two places, the PREREG `index` post-image (`a447bba` → `ebbb232`) and the three `+17.` lines.
   No other hunk, file, hunk header or context line differs.

**B. 01R's item 17 is true under variant B and makes no claim about straddle.**
4. The new item 17 contains no mention of straddle. It states a c1-only scored fault list ("every scored fault tour
   also uses c1"). It carries the scope phrase verbatim: "(c1 one-layer receives only, narrowed after PR2)" (P-211 (b)).
5. Each statement holds against the recorded rows:
   - D-3 runs one tour per fault on c1 (P-188 D-3 a; O-8 (2) a);
   - D-3 runs after PR3, on the code to be frozen, before D45 stage 0 and so before the scored run (P-210 (3),
     P-201 (3));
   - every scored trial, the fault blocks included, is c1 (P-211 (a));
   - the past tense "ran" is right at the moment the patch is applied (freeze STOP after D-3).
   Also check that the citations "P-210 (3), P-211 (a)" point to those rows.
6. Decide whether item 17 still belongs in §10, the limitations list. As rewritten, its remaining limitation is one
   smoke tour per fault at the frozen code. Say whether it should state that limit more plainly.

**C. The rest of 01 is still right under variant B (F1-F5 in `01R_DIFF_OF_DIFFS.md`).** The author kept every other
item identical, as instructed. Rule on each:
7. **F1:** `2276c24`, PR2's launch commit, is called "the pilot of record's launch commit". P-212 (5) makes the PR3
   launch commit the zero-diff base.
8. **F2:** the compute-cap text says "pre-freeze pilot of record (round 2)".
9. **F3:** the docstring and comment in `scored_list.py` (a frozen code file) say "P = the round-2 pilot of record's
   peak RSS". P-212 (5) says max(PR2, PR3).
10. **F4, F5:** the §3.4 and §9.2 context lines (straddle sub-blocks; "void the round-2 pilot"). They are context and
    must stay unchanged so that 01R applies before the P-211 (e) rewrite.
For each item, choose one: acceptable as is; fix in the freeze commit (name where); or 01R v2 needed (say what text).

**D. Validation (condition (a)).**
11. Build a throwaway clone that matches the confirmation sheet's launch checklist, then add merge 2:
    - `main` at or after `53c4b7b` (round-3 prerequisites merged);
    - B01 v2 with the two excludes, if `main` does not yet have it;
    - merge 2: `g4-freeze-prep`, `g4-d45-inject`, `g4-tour-gif`, `g4-postpilot-prep`;
    - `R3_apply_freeze_patches.patch`;
    - `g4-freeze-r3`;
    - R3B, then P206.
12. Run `bash tools/apply_freeze_patches.sh --check --selfcheck-key PR3/s<N>`, then the same command without `--check`.
    Expected: exit 0 both times, 9 patches in the order 01R, 02, 03R, 04-09. Confirm that the result equals a plain
    sequential `git apply` of the same 9 files.
13. Run the per-patch tests of `APPLY_ORDER.md` (03R's list from `APPLY_ORDER_R3.md`) and
    `tools/test_apply_freeze_patches.py` on the patched tree. Report pass, fail and skip counts. Any failure that is not
    explained by an environment skip is a finding.

    The author got 895 passed, 2 failed, 7 skipped (`APPLY_ORDER_VARIANT_B.md` result 7). Confirm or refute both
    failures:
    - the unregistered test environment variables (`D51_X_DIAGNOSTIC_IMPORT_OK`, `KIT_CALLS`, `KIT_CHECK_RC`) are
      pre-existing on `main` `53c4b7b`;
    - the D-3 test's `len(FROZEN_PATHS) == 82` pin is broken by 01/02 (85 after the series), and not by 01R in
      particular.
    Say for each whether it must be fixed before the freeze, and where.

**E. Re-judge unchanged (condition (b)).** No simulation: records only.
14. With `tools/g4_criteria_dump.py`, compare the trees before the series and after it for D10 (default folder) and for
    PR2 (`--results experiments/E9_scored_g4/pilot_r2/run/results`). Pass/fail, first failing criterion and the
    criterion-id set must be unchanged for all 16 tours. Reason changes are allowed only where patches 04/09 define
    them; the author saw D10 s28147-s28150 and PR2 s28153.
15. Run `tools/verify_g4.py --compare`: D10 must give 6/6; PR2 (with `--trials experiments/E9_scored_g4/pilot_r2/trials.json`)
    must give 10/10, exit 0.
16. Confirm the stronger point: swapping 01 for 01R changes no code or test file. The trees of the 01 series and the
    01R series differ only in `PREREG_REV3_CANDIDATE.md`. So (b) holds for 01R exactly when it held for 01.

**F. Tooling patches (R3B, P206) and the E files.**
17. R3B:
    - `SERIES_REAL` lists 01R with the hash above;
    - `SUPERSEDED_REAL` lists 01 and 03 only;
    - the unlisted-file guard glob `[0-9][0-9]*_*.patch` refuses an unlisted `05R_x.patch` and still ignores `E4A_…`,
      `E7A_…`, `R3_…`, `R3B_…`, `P206_…` and `p200_4_…`;
    - the two new tests check what they claim;
    - the `APPLY_ORDER.md` row-01R format passes `test_real_series_files_hashes_and_apply_order_doc_agree`.
18. P206: P-206's text allows removing 09 from `AWAITING_REVIEW_REAL` only "when the freeze branches are merged".
    Check that the patch says so and is placed in merge 2. Note that `APPLY_ORDER.md`'s opening paragraph and note 5
    still say AWAITING REVIEW. Decide whether that matters.
19. E4A/E7A: re-extract both with the awk line of `docs/G4_FREEZE_EDITS_PROPOSAL.md` and compare bytes. Then say
    whether keeping them out of `SERIES_REAL` is right, given that E4A must be in place before the scored compile
    (note E of `APPLY_ORDER_VARIANT_B.md`).

**G. Process.**
20. No existing patch file was edited: `git diff --name-status` of `g4-freeze-r3` against `g4-round3-confirm` +
    `g4-postpilot-prep` shows added files only. Also confirm that nothing was written under `pilot_r2/` and that no
    frozen file in a real worktree was changed.

## Record of the result

Write the verdict as `REVIEW_01R.md` beside this file, as `REVIEW_09_PART_D.md` was done. Include the reviewer, the
date, the commands run with their outputs, and the findings. Before the freeze, the coordinator records the approval
in `docs/DECISION_LOG.md` (a user decision); this request records nothing.
