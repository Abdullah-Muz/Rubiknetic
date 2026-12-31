# Independent review: patch 01R and the variant-B freeze tooling (R3B, P206, E4A/E7A)

Reviewer: an AI assistant working alone as an independent reviewer. It did not write 01R, R3B, P206 or the
extraction. Work done 2026-12-20 to 2026-12-22 (UTC). Scope: `REVIEW_REQUEST_01R.md` (all 20 checks) plus the
coordinator's questions (a)-(e). Basis: `docs/DECISION_LOG.md` P-204 (1), P-206, P-209..P-212 on `main`.
Labels: `FACT` (re-derived here), `INFERENCE`, `PROPOSAL`.

**Verdict: APPROVE WITH CHANGES (ACCEPTABLE WITH CHANGES).** 01R is correct: it is 01 with only item 17
changed, it says nothing untrue under P-211, and it changes no code or test file. R3B, P206 and the E4A/E7A
extraction are correct. Before the freeze, though, the series as a whole does **not** apply on the current `main`
(`fbcf911`): patch 03R fails on `tools/freeze_groups.py` (finding H1). A `main` fix the coordinator has announced
resolves this. Neither H1 nor the required changes R2-R4 need a 01R v2.

## Method (`FACT`)

- This was done in a throwaway WSL clone of `main` `fbd045c` in the session scratchpad, with push disabled. It is
  deleted after this review. Since then `main` has moved to `fbcf911`, which only adds a DECISION_LOG row: `git diff
  --stat fbd045c origin/main` shows 1 file, `docs/DECISION_LOG.md`. B01 v2 (`1c72db6`) is already on `main`.
- Merge 2 merged `g4-freeze-prep` `0f0258a`, `g4-d45-inject` `d086e72`, `g4-tour-gif` `e67d2a6` and
  `g4-postpilot-prep` `3c04385`, with no conflicts. Then T1 `R3_apply_freeze_patches.patch` (`dc8fd1c6…`, committed),
  then a merge of `g4-freeze-r3` `e0a2b5e` (no conflicts), then T2 R3B and T3 P206, each `git apply --check` +
  `--index` and committed. The series base is `f4d24d7`.
- Nothing ran a simulation or loaded MuJoCo. The re-judge tools ran under an import guard that refuses `mujoco`. Each
  Python process ran alone, and free memory was ≥ 8 GB throughout. Nothing was written under any real `pilot_r2/` or
  `pilot_r3/`, and no real work tree was changed. The series patches `pilot_r2/check_plans.py` inside the throwaway
  clone only.

## A. Identity (checks 1-3): PASS

1. The SHA-256 values match the request: 01 `82e77234…c725`, 01R `b73e8228…6347`, R3B `ecd821f9…5d79`,
   P206 `22fb76a7…caccd`, E4A `d88bda2b…4164`, E7A `f2a22a66…ad43`. The other eight series hashes equal `SERIES_REAL`.
2. In a worktree at `0f0258a`:
   - `git apply` 01, `git add -N seed_search_ack.json`, `git diff --abbrev=7`: identical to 01 (`cmp`);
   - the same steps with 01R: identical to 01R.

   01R has no CR characters.
3. `diff 01 01R` shows exactly two places: the PREREG `index` post-image `a447bba` → `ebbb232`, and the three `+17.`
   lines. No other hunk, header or context line differs.

## B. Item 17 under variant B (checks 4-6): PASS, one ordering caveat

4. The item does not contain "straddle". It states "every scored fault tour also uses c1" and carries the P-211 (b)
   phrase verbatim.
5. The rows are cited correctly:
   - P-210 (3) puts D-3 after PR3, on the code to be frozen, all c1, before D45 stage 0;
   - P-211 (a) makes every scored trial c1.
   
   The code agrees: `fault_smoke_d3/make_trials.py` has `HOLD = "c1"` and one seed per TF1..TF5, and on `main`
   `scored_list.py` and `criteria.py` have `SCORED_HOLDS = ("c1",)`.

   "Ran" and "pre-freeze" are true only if D-3 runs before the series is applied. Two sources order it that way: the
   confirmation sheet's PASS path (step 3 D-3, step 4 D45, step 5 the series) and the runbook (step 9 D-3, step 13
   freeze). P-212 (6)'s literal wording, "merge 2, the freeze, the D-3 smoke tours", could be read the other way.
   `INFERENCE`: P-210 (3) and the sheet show what was meant. The coordinator should confirm that reading when the
   freeze row is written.

   Nuance: D-3 runs on the merged base before the series, so it runs on the **controller** code to be frozen (all
   41 paths identical, see (a)). It does not run on the final scoring code, which patches 01/02/04-09 change. The
   wording is the same as 01's and P-210 (3)'s; not a defect.
6. Item 17 still belongs in §10. `PROPOSAL` (optional, in the freeze commit): state the limit plainly, as "n = 1
   smoke tour per fault; TF2-TF5 smoke tours stop at the faulted operation".

## C. Passages kept unchanged (checks 7-10, question (d))

P-211 (e)'s rewrite list covers §0 pointers, §3.2, §3.4, §4, §10 items 7b and 16, and Appendix Z. It does **not**
cover §6, §9.2 or `scored_list.py`.

| # | Ruling | Where and what |
|---|---|---|
| F1 | **Fix in the freeze commit** (§0, where the `⟦FILL: post_pilot_commits⟧` is written anyway) | "the pilot of record's launch commit (`2276c24`)" → "the round-2 pilot's launch commit (`2276c24`), before the PR3 launch commit, which is the zero-diff base (P-212 (5))". Keep the `2276c24..FREEZE` range (a superset). |
| F2 | **Fix in the freeze commit** (§6, outside P-211 (e)'s list: add it explicitly) | "the pre-freeze pilot of record (round 2)" → "the pre-freeze pilots (PR2; PR3, the pilot of record)". The counting rule is unchanged and right. |
| F3 | **Fix in the freeze commit** (not 01R v2) | `scored_list.py`: the docstring at l. 63-65 and the `SKELETON_CONFIG` comment say "P = the round-2 pilot of record's peak RSS"; change to "P = max(PR2, PR3) peak RSS (P-212 (5); `tools/post_pr3.sh derive`)". This is a comment in a frozen file, but not in a controller file (it is on `ALLOWED_TO_DIFFER`), and it changes no behaviour. It must be on the explicit freeze-edit list: if the value stays 2.0, nothing else touches this file at the freeze, and the stale comment would be frozen. |
| F4 | **Acceptable as is** | Context lines. They must stay for 01R to apply. §3.4 is rewritten after the series (P-211 (e), kit B3). |
| F5 | **Acceptable as context; add to the freeze rewrite** | §9.2 "would void the round-2 pilot (P-199 (2))" → add "and PR3 (P-210 (2))". §9.2 is not on P-211 (e)'s list. |

## D. Validation (checks 11-13): PASS with finding H1

- **H1 (high; blocks step S on the current `main`, not 01R).** The command `bash tools/apply_freeze_patches.sh --check
  --selfcheck-key PR3/s28163` on `f4d24d7` gives exit 2: `03R_selfcheck_defaults_ledger.patch does not apply ...
  patch failed: tools/freeze_groups.py:54`.
  - 01R and 02 report `check OK`.
  - 03R applies on `53c4b7b` and on `1c72db6^`, but not on `1c72db6`, `fbd045c` or `fbcf911` (`git apply --cached
    --check` in a temporary index).
  - The cause is that `1c72db6` added three `NON_GATE_ENV` lines inside 03R's hunk-1 context. That is the author's
    "failure 1" fix: fixing failure 1 broke 03R.
  - `tools/test_freeze_patch_03r.py` **skips** rather than fails when 03R does not apply (l. 81), so the break was
    masked on `main`.
- **The announced fix, simulated.** On `f4d24d7` + a commit that moves the three names into
  `NON_GATE_ENV.update({...})` after `RL_MODULES`, the real-mode script with the recorded, unchanged `SERIES_REAL`
  gives:
  - `--check`: exit 0, 9 × `check OK` in the order 01R, 02, 03R, 04-09;
  - apply: exit 0, 15 files, +971/-112;
  - the tree equals a plain sequential `git apply --cached` (`ddf8163`);
  - `test_freeze_groups.py`, `test_freeze_tests_dry_run.py`, `test_apply_freeze_patches.py`: 34 passed;
  - `test_freeze_patch_03r.py`: 6 passed, 0 skipped;
  - `freeze_groups.py list`: exit 0.
- **Rest of validation.** It used a stand-in 03R' (03R applied by `git apply --3way`, which differs only in context
  and offsets; a reviewer device, not a proposal) and the script in its test mode, with the other 8 files
  byte-identical:
  - check and apply: exit 0;
  - script tree = plain sequential tree (`e676e10`);
  - a second `--check` after applying refuses with "01R ... does not apply" (correct, but the wording is unhelpful,
    as the author noted).
- **Tests (check 13).** The same 17 files as the author ran at the final tree (series + E4A/E7A), in one pytest
  process, with the MuJoCo-importing `test_collection_guard_blocks_model_building` deselected: **896 passed, 1
  failed, 7 skipped** (459 s).
  - Skips: 4 in D36 `test_report.py` (git-ignored robot MJCF); 3 in `test_freeze_patch_03r.py` (03R is already
    applied in this tree).
  - Author's failure 1 (unregistered env names): **gone** on `main` since `1c72db6`. `test_freeze_groups.py`
    passes.
  - Author's failure 2: **confirmed**. `test_fault_smoke_d3.py::test_frozen_check_lists_on_the_repository_sources`
    pins 82. `FROZEN_PATHS` has 82 entries on `main` and on `f4d24d7`, and 85 after the series. The three added
    paths are `pilot_r2/check_plans.py` and `pilot_r2/make_trials.py` (01/01R, identically) and
    `tests/test_g4_check_plans.py` (02). Not caused by 01R. See (e).

## E. Re-judge unchanged (checks 14-16): PASS

`tools/g4_criteria_dump.py` was run at the series base `f4d24d7` and at the final tree `dca69c2`:

| | Tours | Pass | Pass/fail changes | First failing changes | Id-set changes | Reason changes (by design) |
|---|---|---|---|---|---|---|
| D10 | 6 | 2 | 0 | 0 | 0 | patch 04 RM-1: s28147 OTHER → ROBOT_COLLISION; s28148-s28150 OTHER → HANDOFF_FAILURE |
| PR2 | 10 | 7 | 0 | 0 | 0 | s28153 OTHER → CONTACT_SLIP |

- The final dump agrees with the committed records:
  - `D50_verify_g4/pr2_clean_clone/02a_criteria_dump.json`: the same, except s28153's reason;
  - D36 `pr2_pilot_final.json` and `d10_pilot_final.json` `per_trial`: pass and failure-id sets 16/16, 0
    mismatches;
  - first failing in PR2: s28151 5.2 drift, s28153 5.1 ops-recorded, s28157 5.2 core-rot.
- `verify_g4.py --compare`:
  - D10: exit 0; 6/6 agree with `D42_carry_fixes/d10_rejudge.json` and with the fresh dump.
  - PR2 (`--trials pilot_r2/trials.json`): exit 0; 10/10 agree (pass, reason, first failing, id set).
- Check 16: the 01-series and 01R-series trees differ in one path only, `PREREG_REV3_CANDIDATE.md`.

## F. Tooling and E files (checks 17-19): PASS, small changes

17. **R3B**: `SERIES_REAL` lists 01R with its hash, and `SUPERSEDED_REAL` = 01, 03. The glob `[0-9][0-9]*_*.patch`
    matches only the 11 `NN*_` files: E4A_, E7A_, R3_, R3B_, P206_ and p200_4_ are not matched (`ls`). The two new
    tests and the APPLY_ORDER row test pass (in the 34 and in the 896). R3B touches no frozen path.
    Cosmetic: T1-T3 record mode 100755 for `apply_freeze_patches.sh`, but the base has 100644, so `git apply` warns.
18. **P206**: the header says to apply it "in the merge-2 commit, after R3B", which matches P-206's "only when the
    freeze branches are merged". **R4 (low):** `APPLY_ORDER.md` l. 10-11 and note 5 still say AWAITING REVIEW after
    P206. Correct them in the merge-2 commit, because the folder's own index would otherwise contradict the script.
19. **E4A/E7A**:
    - Re-extracted with the proposal's own awk line (four-backtick fences): byte-identical.
    - Both apply on `main` now and after the series. Both touch only `docs/G4_POST_PILOT_RUNBOOK.md`, which is
      neither frozen nor a controller path.
    - Keeping them out of `SERIES_REAL` is right: runbook step 10 (scored compile) comes before step 13 (freeze).
    - **R3 (medium):**
      - each patch carries one `⟦FILL: DECISION_LOG row⟧`; fill it with P-212 (6) in the same commit;
      - E7A's example `G4_MEM_THRESHOLD_JSON=/tmp/pr2_mem_threshold.json` is the PR2-only P-200 (2) output, while
        P-212 (5) requires max(PR2, PR3). Point the runbook to `post_pr3.sh derive`'s
        `pr3_pilot_final_mem_threshold.json`, either in the same commit or in a follow-up runbook edit (not frozen).
        `INFERENCE`: if PR3's peak RSS raised the value, `run_scored.sh` would refuse the start (fail-safe), not
        launch silently.

## G. Process (check 20): PASS

- `git diff --name-status 25bef8d e0a2b5e`: 8 added files, nothing modified. The merge `25bef8d` has an empty
  `--cc` diff (clean).
- No path under `pilot_r2/` changed on the branch. The commits carry no AI attribution.

## Coordinator's questions

- **(a)** No. Zero of 14 patch files (01R, 02, 03R, 04-09, E4A, E7A, R3, R3B, P206) touch any of the 41
  `CONTROLLER_PATHS`, and `git diff --name-only main dca69c2 -- <41 paths>` is empty. Two points of timing:
  - the series is applied after PR3 (at the freeze STOP, after D-3);
  - T1-T3 are applied at merge 2, also after PR3.
  
  P-210 (2) is therefore not triggered. `run.py`, the harness rather than a controller, changes through 01/02 (the
  `FROZEN_PATHS` list and `D10_COMPUTE_H`); it is on `ALLOWED_TO_DIFFER`.
- **(b)** Yes, consistent. P-212 (6) settles the question P-204 (1) left open: E4A/E7A join the freeze set. They are
  documentation only, which P-210 (2) allows after a PR3 pass. Applying them before runbook step 10 is necessary,
  because putting them in the script series would be too late. They also apply on `main` now, before PR3, without
  affecting it. Condition: R3.
- **(c)** Yes, provided D-3 precedes the series (see B5). There is no straddle claim; the c1 statements and the
  citations are correct.
- **(d)** F1, F2, F3 and F5: fix in the freeze commit. F4: acceptable as is. None needs a 01R v2 (table C). The
  `scored_list.py` comment contradicts P-212 (5) and must be corrected at the freeze, even if the value stays 2.0.
- **(e)** In `experiments/E9_scored_g4/fault_smoke_d3/test_fault_smoke_d3.py:277`, change `len(frozen) == 82` to
  85, and preferably also assert that the three new paths are present.
  - When: in the freeze commit, after step S. Not before the D-3 tours: at D-3 the merged base has 82 entries
    (verified on `f4d24d7`).
  - `freeze_groups.py list` puts this file under `outside_testpaths`, so it does not fail `freeze_tests.sh`. It
    fails only the per-patch test set.
  - The "82" in `frozen_check.py`'s docstring (option A history) may stay.

## Required changes

1. **R1 (H1; before step S):** land the announced `freeze_groups.py` move on `main` (simulated here: the real-mode
   series passes with unchanged hashes), or regenerate 03R with a new hash re-recorded under its own review. Then
   re-run `--check --selfcheck-key PR3/s<N>` on the real merged base. Recommended: `test_freeze_patch_03r.py` should
   fail rather than skip when the merge-2 markers are present.
2. **R2:** add these to the freeze-commit edit list (kit B-list / `APPLY_ORDER_VARIANT_B.md` step P): F1 (§0), F2
   (§6), F3 (`scored_list.py` docstring and comment), F5 (§9.2), and the D-3 pin 82 → 85.
3. **R3:** when E4A/E7A are applied, fill the `⟦FILL⟧` with P-212 (6) and re-point E7A's threshold JSON to the
   max(PR2, PR3) output.
4. **R4:** correct `APPLY_ORDER.md` l. 10-11 and note 5 at merge 2.

Seen, out of scope: on `main`, the B01 v2 comments in frozen `scored_list.py:87` and `criteria.py:136` cite
"P-NEW-B" rather than P-211. Consider correcting them with F3 at the freeze.
