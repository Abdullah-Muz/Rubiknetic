# Freeze-time patch series for variant B (PR3 as pilot of record): order, hashes, validation (`PROPOSAL`, not reviewed, not in force)

Prepared 2026-12-20 on branch `g4-freeze-r3` for P-211 (e) and P-212 (6), recorded on `main` in `cf6f6ad`. This
file adds to `APPLY_ORDER.md` (P-202 (2) series, `g4-postpilot-prep`) and `APPLY_ORDER_R3.md` (03R, `g4-round3-kit`)
and replaces neither. No existing patch file is edited. Nothing here is applied on any real branch. Labels: `FACT`,
`INFERENCE`, `PROPOSAL`. The independent review this needs is set out in `REVIEW_REQUEST_01R.md`.

## Order (`PROPOSAL`)

| Step | When | What | SHA-256 |
|---|---|---|---|
| B01 v2 | **before the PR3 compile** (P-212 (3); launch checklist step 5). Not in the freeze series | `experiments/D56_g4_round3/patches/B01_c1_only_scoring_v2.patch` with `--exclude=experiments/E9_scored_g4/pilot_r3/make_trials.py --exclude=tests/test_g4_pilot_r3_trials.py`, committed | `db30462e8e79514841e719493b0db8f6246d9c73ccc273cac189a27fd1ec241a` |
| M2 | after a PR3 PASS (P-212 (6), P-201 (3)) | merge 2: `g4-freeze-prep`, `g4-d45-inject`, `g4-tour-gif`, `g4-postpilot-prep`, then this branch `g4-freeze-r3`, for the new patch files only | — |
| T1 | in the merge-2 commit, or its own reviewed commit | `R3_apply_freeze_patches.patch` (kit; PR3 key, 03R, `SUPERSEDED_REAL`) | `dc8fd1c6cda4c28ce484bcde7a14c7c3867cb6e2bc6b7946de34e93e5d270357` |
| T2 | after T1 | `R3B_apply_freeze_patches_01R.patch` (new here: `SERIES_REAL` 01 → 01R; 01 superseded; the guard also catches unlisted `NN*_` files; 2 tests) | `ecd821f9235375fe2637fa4cf94dd2dcc83f1b9ee1774c225c9ebb5592ba5d79` |
| T3 | after T2; P-206 says "only when the freeze branches are merged" | `P206_release_09_from_awaiting_review.patch` (new here: `AWAITING_REVIEW_REAL` empty, citing P-206; row 09 of `APPLY_ORDER.md`; test) | `22fb76a7ec74496556dc8fcb7183dab1522cc3f780e67ef13dcc31713e0caccd` |
| S | at the freeze STOP, after the D-3 smoke tours and D45 stage 0 | `bash tools/apply_freeze_patches.sh --check --selfcheck-key PR3/s<N>`, then the same command without `--check` (stages, never commits). It applies the series below in this order | — |
| SC1a | **with merge 2**, after T3, its own commit (moved here 2026-12-22 from the freeze commit; rehearsal blocker 4; amends P-217's "after series S in the freeze commit" for SC1_01 only, so it needs a row, draft in `docs/ROWS_AFTER_PR3_DRAFT.md` on `g4-post-pr3-plan`). Not in the script series (see note SC1) | `scored_c1/SC1_01_fill_scored_trials_c1.patch`, `git apply --check` then `git apply --index` | SC1_01 `04f70eeb06baa531dc7e791c095384314200e3c0f11918860c2050aab2864f99` |
| SC1b | **after S**, staged with it and committed in the freeze commit P (P-217 (2)) | `scored_c1/SC1_02_verify_g4_hold_scope.patch`, `git apply --check` then `git apply --index` | SC1_02 `08ae965bcfa6aaf9dfd0f860d2d73a98d9b6ee6ac09a8584dfd4410ccf05a8e8` |
| FC | **after SC1b**, staged in the freeze commit P (rehearsal 2026-12-22 section 5.1; `FREEZE_COMMIT_EDITS.md` section 2.7) | `freeze_commit/FC1_test_g4_verdict_frozen_flag.patch`, then `freeze_commit/FC2_test_post_pr2_frozen_count.patch`, then `freeze_commit/FC3_test_scored_g4_runner_frozen_paths.patch` (new 2026-12-22, review of the freeze fixes question 2), each `git apply --check` then `git apply --index`. The review branch's base RB is S + SC1_02 + FC1 + FC2 + FC3 (`FREEZE_COMMIT_EDITS.md` 2.0) | FC1 `67a537f0185b117d89c370482cc005e17a237bc5755a94b56846b73da089c51d` (regenerated 2026-12-22, finding 9; was `bca57a74…`); FC2 `81e2080256eb663c83f45560e1c01664939c925371260a2dc54617e5b4a7ac8d`; FC3 `f4700406463728fc6aa810d6c20953c947eec6edde4dc12a1732a38b8694612f` |
| FC4 | only if row 4b (compute cap) is approved: after the RB check's checkout (`FREEZE_COMMIT_EDITS.md` 2.0 step 3b), staged in the freeze commit P; its PREREG half RW4A/RW4B is the review branch's first round | `freeze_commit/FC4A_cap_report_and_continue_120.patch` (cap stays 120 h) or `freeze_commit/FC4B_cap_report_and_continue_new_value.patch` filled with the value (`FREEZE_COMMIT_EDITS.md` 2.9), `git apply --check` then `git apply --index` | FC4A `7f69f181622a62f15f8a632b50dd9c7cc8ca228135acbcb378b52f4e747134a1`; FC4B (template) `1a372d480b218c55c15c77fac112c203d429ff4228ef30ddf24a6392c7e44925`; RW4A `975d651e5222c179a29ad845cebbbe1cdd9f2abdb1cc104d55d55cb87ef90245`; RW4B (template) `1187fb54bd9aa1d57dd92d389736863a179d7df2132f9582f09b92c6717fee19` |
| E | before the scored compile (runbook step 10), at the latest with merge 2. Not in the script series (see note E) | `E4A_allowed_tag_sg10_runbook_launcherfix.patch`, then `E7A_runbook_step14_launcher_launcherfix.patch` (P-212 (6): "E4A and E7A join the freeze set", user Q2 = yes) | E4A `d88bda2b9b5c5dca1f35fce860334a35b7b79008a8d5a9282c1f856c3bfd4164`; E7A `f2a22a663d70a1e92c7aa810f295212084a81048b8ff866dfd11acff1da3ad43` |
| P | the freeze commit, after S, SC1b and FC | the reviewed PREREG rewrite brought from its review branch and copied over the frozen draft (`FREEZE_COMMIT_EDITS.md` sections 2.0 and 2.8), the revision-3 fills, every remaining `⟦FILL⟧` in code (section 2.6), `FROZEN = True`, the scored list | — |

**Series S (`SERIES_REAL` after T1-T3):**

| # | File | SHA-256 | Status |
|---|---|---|---|
| 01R | `01R_appendix_B_recommended_set_variant_b.patch` | `b73e82285000c7067d3ea94da33c460f890c70208513773354b0bdb6cba26347` | **new; to be reviewed** (`01R_DIFF_OF_DIFFS.md`) |
| 02 | `02_appendix_C_tests.patch` | `6dc1b96cfbb8ade17dc18db02c657e3ac76102fb022e8c75ec77e8be3ce3c206` | unchanged (P-202 (2)) |
| 03R | `03R_selfcheck_defaults_ledger.patch` | `7c749b7ca529a0274faa9d62157c83f468a7bf021de7f6b77a38ef6378a2858c` | kit; to be reviewed (P-212 (6)) |
| 04 | `04_reason_mapping_A_criteria.patch` | `388c7eb3450081a20dd13dc576c44b52e98a73d7e6f5fb241026bf01bf3725c6` | unchanged (P-202 (2)) |
| 05 | `05_reason_mapping_B_section_order.patch` | `856848aa011224a202acd34d8156a2ec9b5db3118760e8e146537aea6edb5fc0` | unchanged (P-204 (2)) |
| 06 | `06_reason_mapping_C_verify_g4.patch` | `881dfe520960efd3872a4f8456ce5b855f1c27500cbc2e3fd81ba2e4b3a7810a` | unchanged (P-202 (2)) |
| 07 | `07_SR5_carry_crosscheck.patch` | `90ca362197885d57b81c0c113f991c3b33afe69fc021b4a5a5fb8f246a90a5f5` | unchanged (P-202 (2)) |
| 08 | `08_F2b_snapshot_live_pr2_test.patch` | `dc408184943e0421dc90c1b98e1f5d3dd9223b485812ac76a226495bd30e2847` | unchanged (P-202 (2)) |
| 09 | `09_reason_mapping_D.patch` | `7423d6aaa6ab74e7f600a035b5e807a04ce033fd7e8a31cf83bfff39e8fc0e7d` | unchanged; approved by P-206 (released by T3) |

Superseded, kept in the folder, never applied: `01_appendix_B_recommended_set.patch` (`82e77234…`) and
`03_E3A_selfcheck_defaults_pr2.patch` (`24501a1c…`). `p200_4_extra_rest.patch` is not part of the series (merge 1,
already on `main` as `53c4b7b`).

**Amendment to note SC1 (2026-12-22, evening; `PROPOSAL`, needs the row drafted in `docs/ROWS_AFTER_PR3_DRAFT.md`).**
The rehearsal `docs/REHEARSAL_AFTER_PR3_2026-12-22.md` (branch `g4-r3-rehearsal`, `4253a8a7`) found that P1 stops
on red fill tests and P11 uses the fill tool, both before S. So `SC1_01` moves to merge 2 (row SC1a above);
`SC1_02` stays after S (row SC1b), because it needs patch 06's `verify_g4.py`. `FACT` (validation "New order"
below): S touches neither file of `SC1_01`, and the tree after S + SC1b is byte-identical to the old order's.
Where the note below says both are applied after S, read it for `SC1_02` only.

**Note SC1 (added 2026-12-22; `FACT` for the row, `PROPOSAL` for the mechanics).** P-217 (main
`docs/DECISION_LOG.md`, approved under P-214) adopts the two scored-run fixes of `experiments/E9_scored_g4/SCORED_C1_READINESS.md`
(branch `g4-scored-c1-check` `4516bd3`, brought to this branch by cherry-pick) into the freeze series: "Both are
applied after series S in the freeze commit and listed in the freeze apply order." Applied **only at a G4 freeze after a
PR3 pass; nothing applied now**.
- `SC1_01` (`fill_scored_trials.py`: `pilot_r3` in `PROTECTED_DIRS`, c1 docstring; `test_fill_scored_trials.py`: the
  two parity asserts become c1, one refusal test). Required: without it the fill tool's tests stay red (P-217 (1)).
- `SC1_02` (`tools/verify_g4.py`: its own `SCOPE_HOLDS = ("c1",)` and `hold_scope_problems()`, an INVALID cause in scored
  runs; `tests/test_verify_g4.py`: one test). It needs the tree after S, because patch 06 changes `verify_g4.py`
  (P-217 (2)).
- They live in the subfolder `patches/scored_c1/`, so `apply_freeze_patches.sh`'s unlisted-file guard (which globs
  `patches/[0-9][0-9]*_*.patch` after T2) does not see them, and `SERIES_REAL` is not changed. They are applied by hand
  after the script has staged S, with the same `--check` then `--index` pair as E4A/E7A, and committed with the staged
  series in P. Neither file is in `run.py` `FROZEN_PATHS` (readiness section 3), so the D-3 pin (85 after S) is
  unchanged by them.
- The freeze-commit edit list (`FREEZE_COMMIT_EDITS.md` section 1 and 2.5) carries the same order and P-217 (3).

**Note E (`PROPOSAL`).** E4A and E7A change only `docs/G4_POST_PILOT_RUNBOOK.md`, which is not frozen. E4A sets the
**scored compile** command (runbook step 10). Step 10 runs before the freeze commit, so E4A must already be in place
then. Putting it in the script series, which runs at the freeze STOP, would be too late for step 10. Both are therefore
kept out of `SERIES_REAL` and applied as their own commit: on `main` any time after `g4-launcher-fix` (merged in
`3aedaf7`), and at the latest with merge 2. Their `⟦FILL: DECISION_LOG row⟧` is P-212 (6). They were extracted
byte-identically from `docs/G4_FREEZE_EDITS_PROPOSAL.md` Appendix A with that file's own awk line. That file records no
SHA-256 for them; the values above are those of the extracted files.

## Validation (`FACT`, 2026-12-20, throwaway WSL-git clone in the session scratchpad, push disabled, deleted afterwards)

Base, matching the confirmation sheet's launch checklist (steps 4-5) and then merge 2:
- `main` `53c4b7b` contains `g4-launcher-fix` `f8510f7`, `g4-pr2-report` `3399496`, `g4-round3-confirm` `7ab9143`
  and the P-200 (4) `EXTRA_REST` commit. `g7-repro-guide` is merged at `27c55d5`. The clone merged its later tip
  `242c6f9`, which only adds six new files (G7 artifact proposal, `tools/build_artifact_bundle.py`, two `docs/*.patch`),
  none of them a path the series touches.
- Then B01 v2 with the two excludes (applies; SHA-256 as above), committed: `081ed39`.
- Merge 2: `g4-freeze-prep` `0f0258a`, `g4-d45-inject` `d086e72`, `g4-tour-gif` `e67d2a6`, `g4-postpilot-prep`
  `3c04385`. All merged without conflict (auto-merges in `criteria.py`, `scored_list.py`, two tests and two READMEs).
- Then T1, `f50d0cd`. Then `g4-freeze-r3` `f7ecb7a` merged, which adds only the new patch files. Then T2 and T3, each
  `git apply --check` + `--index` and committed: `587809d` (the series base).

Results:
1. **`apply_freeze_patches.sh --check --selfcheck-key PR3/s28163`: exit 0.** All 9 report `check OK` in the order
   above. 03R note: "writes no selfcheck key ... recorded only". No refusal.
2. **The same command without `--check`: exit 0.** 9 applied and staged. 15 files, +971/-112. Committed as `6f4f31a~2`.
3. **Byte identity.** Plain sequential `git apply --cached` of the 9 files in a temporary index from `587809d` gives
   the same tree as the script.
4. **01 → 01R changes only PREREG.** The series with 01 in place of 01R, applied in a temporary index from the same base,
   differs from the 01R series in one path only: `experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md`. No code or test
   file differs.
5. **E4A, then E7A,** apply (`--check`, `--index`) after the series. Final `6f4f31a`. `bash -n tools/freeze_tests.sh`: OK.
6. **D10 and PR2 re-judged** (`tools/g4_criteria_dump.py`, a records-only re-judge; no simulation), comparing the series
   base `587809d` with the final tree `6f4f31a`:
   - **D10:** 6 tours, 2 pass. Pass/fail changed 0, first failing criterion changed 0, criterion-id sets changed 0.
     The reason changed for 4 tours, by design (patch 04, RM-1): s28147 OTHER → ROBOT_COLLISION; s28148, s28149 and
     s28150 OTHER → HANDOFF_FAILURE.
   - **PR2:** 10 tours, 7 pass. Pass/fail changed 0, first failing criterion changed 0, id sets changed 0. The reason
     changed for one tour, by design (P-202 (2) stopped-tour reason): s28153 OTHER → CONTACT_SLIP.
   - **PR2 compared with the committed dump** `experiments/D50_verify_g4/pr2_clean_clone/02a_criteria_dump.json`: the
     same result (0 pass, first-failing or id changes; s28153's reason as above).
   - **`tools/verify_g4.py --compare` at `6f4f31a`:**
     - D10: exit 0. 6 of 6 agree with `experiments/D42_carry_fixes/d10_rejudge.json` (pass, reason) and with the fresh dump (pass,
       reason, first failing, id set).
     - PR2, with `--trials experiments/E9_scored_g4/pilot_r2/trials.json`: exit 0, NOT PASSED 7/10, 10 of 10 agree.
       Without `--trials`, the default trials file does not match PR2's manifest: two INVALID causes, exit 1. That is
       an invocation difference, not a re-judge disagreement.
7. **Tests at `6f4f31a`.** One pytest process (WSL venv, `-B`, `OMP_NUM_THREADS=1`; 10.5 min; peak RSS 238 MB) ran
   17 files:
   - `tests/test_g4_criteria.py`, `test_g4_scored_list.py`, `test_g4_verdict.py`, `test_g4_check_plans.py`,
     `test_scored_g4_runner.py`, `test_freeze_groups.py`, `test_verify_g4.py`, `test_verify_g3.py`;
   - `tools/test_apply_freeze_patches.py`, `test_freeze_patch_03r.py`, `test_freeze_tests_dry_run.py`, `test_post_pr3.py`;
   - D36 `test_report.py`, `test_pr2_report.py`, `test_pr2_progress.py`;
   - `fault_smoke_d3/test_fault_smoke_d3.py`, `pilot_r3/test_kit.py`.

   One test was deselected: `test_freeze_groups.py::test_collection_guard_blocks_model_building`, which imports MuJoCo
   in a child process. **Result: 895 passed, 2 failed, 7 skipped.**
   - Skips (environment): 4 in D36 `test_report.py` (git-ignored robot MJCF absent in a clone). 3 in
     `test_freeze_patch_03r.py` ("03R does not apply to this tree's freeze tools": 03R is already applied in this tree).
   - Failure 1, **not caused by the series**: `tests/test_freeze_groups.py::test_every_env_read_in_tests_is_known_and_every_gate_is_used`.
     Three environment variables read by tests are not registered in `tools/freeze_groups.py`:
     `D51_X_DIAGNOSTIC_IMPORT_OK` (`experiments/D51_pr2_rca/test_x_t18_variants.py:21`), and `KIT_CALLS` and
     `KIT_CHECK_RC` (`pilot_r3/test_kit.py`). The same test also fails at the series base `587809d` and on `main`
     `53c4b7b` itself, so it is pre-existing on `main` since the round-3 merges. It would fail the freeze tests' REST
     group unless fixed (a `freeze_groups.py` registration, not frozen).
   - Failure 2, **caused by the series** (by 01/02 in the same way, not by the 01 → 01R change):
     `fault_smoke_d3/test_fault_smoke_d3.py::test_frozen_check_lists_on_the_repository_sources` asserts
     `len(FROZEN_PATHS) == 82`. The series adds 3 frozen paths: `pilot_r2/check_plans.py` and `pilot_r2/make_trials.py`
     (01), and `tests/test_g4_check_plans.py` (02). So the count is 85. The test passes at `587809d` and on `main`. The D-3 tours run before
     the freeze (P-210 (3)), so the pin holds then. It needs an update in the freeze commit (82 → 85, or derived from
     the list), with the freeze edits.

### Validation with SC1 (`FACT`, 2026-12-22, P-217; throwaway WSL-git clone in the session scratchpad, push disabled, deleted afterwards)

Base: `main` `589f52c` (B01 v2 already on `main` since `1c72db6`), then merge 2 with `--no-ff`: `g4-freeze-prep`
`0f0258a`, `g4-d45-inject` `d086e72`, `g4-tour-gif` `e67d2a6`, `g4-postpilot-prep` `3c04385`, `g4-freeze-r3` `5e96bd9`
(this branch with the SC1 cherry-pick and the SC1 rows). No conflict (auto-merges as before). Then T1, T2, T3, each
SHA-256-checked, `--check` + `--index`, committed: series base `0edd35a`.
1. Before S: `SC1_02` does not apply (expected: it needs patch 06's `verify_g4.py`); `SC1_01` applies.
2. `apply_freeze_patches.sh --check --selfcheck-key PR3/s28163`: **exit 0**, 9 × `check OK`; without `--check`:
   **exit 0**, 9 applied and staged, 15 files, +971/-112 (as on 2026-12-20 and 2026-12-22).
3. Then `SC1_01`, then `SC1_02`, each SHA-256-checked, `--check` + `--index`: both apply; 17 files staged, +1019/-120.
   Committed `4840c98`. Then E4A, then E7A: both apply; final `ccbd04a`. Work tree clean after.
4. Byte identity: plain `git apply --cached` of the 9 series files and then SC1_01, SC1_02 in a temporary index from
   `0edd35a` gives the same tree as the script + SC1 (`4840c98^{tree}`).
5. `FROZEN_PATHS` (ast read, no import): 85 at `ccbd04a`; no entry for `fill_scored_trials`, `verify_g4`, `run_scored`,
   `run_smoke`, `freeze_tests` or `pilot_r3`. SC1 adds none, so P16's 85 holds.
6. Tests at `ccbd04a`, one pytest process (WSL venv, `-B`, `OMP_NUM_THREADS=1`, MemAvailable 11 GiB at start; 1 min
   16 s; peak RSS 85 MB) with a `sitecustomize.py` guard that refuses and logs any `import mujoco`:
   `experiments/E9_scored_g4/test_fill_scored_trials.py`, `tests/test_verify_g4.py`, `tools/test_apply_freeze_patches.py`,
   `tools/test_freeze_patch_03r.py`, `tools/test_freeze_tests_dry_run.py`, `tests/test_freeze_groups.py`.
   **149 passed, 0 failed, 0 skipped**; guard log: 0 blocked imports. One test deselected, not run, for the MuJoCo
   rule: `tests/test_freeze_groups.py::test_collection_guard_blocks_model_building` (it imports MuJoCo in a child
   process on purpose; it belongs to the real freeze-test run).

Observed while doing this (`FACT`; for the reviewer, no action taken):
- (a) `git apply` warns "tools/apply_freeze_patches.sh has type 100644, expected 100755" for T1, T2 and T3. The index
  lines of these patches record mode 100755, while the merged base has the file as 100644. The patches apply, and the
  script is run as `bash tools/...`.
- (b) A second `--check` after the series is applied refuses with "01R ... does not apply after the patches before
  it", not with the script's "looks already applied" message. Reverse-applying the first patch alone fails because
  04/05/09 also change PREREG. The refusal is still correct; only its wording is less helpful.
- (c) `APPLY_ORDER.md`'s opening paragraph and note 5 still describe 09 as AWAITING REVIEW after T3. T3 changes only
  row 09 and the script.

### New order: SC1_01 at merge 2, FC1/FC2, rewrite branch (`FACT`, 2026-12-22 evening, written after PR3 launched and before any PR3 record was read)

Throwaway clones (Windows git, push disabled, deleted afterwards); full record `docs/REHEARSAL_AFTER_PR3_2026-12-22_PART2.md`
on `g4-post-pr3-plan`. Base `main` `49cac47` + merge 2 (`g4-post-pr3-plan` `ca6dc7cc`, the four branches, this branch
`3d289a5a`), no conflict; T1-T3 and SC1a (SC1_01) SHA-256-checked, `--check` + `--index`, own commits; then
`g7-techreport-update` merged, no conflict.
1. `test_fill_scored_trials.py` at the merge-2 state: 23 passed. FC2 there (82 frozen paths): its test passes.
2. S after SC1a: `--check` exit 0, 9 × `check OK`; applied, exit 0. SC1_02 applies after S. The tree equals the old
   order's (S, SC1_01, SC1_02 by `git apply --cached` from the T3 commit): `854e3090…` both.
3. FC1, FC2 (SHA-256 as row FC at that time: FC1 `bca57a74…`, since regenerated) apply after SC1_02. `FROZEN = True`: `test_g4_verdict.py` 57 passed with FC1 (2 failed
   without).
4. Review branch (FREEZE_COMMIT_EDITS.md 2.0): RB = S + SC1_02 + FC1 + FC2 (FC3 added later, part 3); a one-line P9 edit and the copy over the
   draft committed on it; on the main-like branch the staged tree equals RB, and after bringing the two PREREG files it
   equals the review branch's tip (17 files).
5. Freeze state (+ L1-L6 with placeholder text, `FROZEN = True`), one pytest process, MuJoCo import guard (0 blocks),
   `test_collection_guard_blocks_model_building` deselected: `test_g4_verdict.py`, `test_verify_g4.py`,
   `test_fill_scored_trials.py`, `test_apply_freeze_patches.py`, `test_freeze_patch_03r.py`, `test_freeze_groups.py`,
   `test_g4_scored_list.py`, `test_g4_check_plans.py`, `test_g4_criteria.py`, `test_scored_g4_runner.py`,
   `freeze_commit/test_fill_check.py` and the D10 re-judge test of `tools/test_post_pr2.py`: **751 passed, 0 failed,
   0 skipped** (356 s, peak RSS 139 MB).

### Part 3: the review of the freeze fixes (`FACT`, 2026-12-22 late evening, written after PR3 launched and before any PR3 record was read)

Review `docs/REVIEW_FREEZE_FIXES_2026-12-22.md` (`g4-post-pr3-plan` `e92dcdc0`, READY WITH CHANGES). Changes here:
FC1 regenerated (finding 9), FC3 added (question 2: P16's name check in a freeze-test group), `fill_check.py`
rewritten (finding 6), `FREEZE_COMMIT_EDITS.md` 2.0 (findings 1, 2), 2.5 M1 (finding 12), 2.6 L1-L6 (finding 7),
2.8 (no marker left). Rehearsed in the real order (rows and D-3/D45-like files committed on `main` between P12 and P13):
`docs/REHEARSAL_AFTER_PR3_2026-12-22_PART3.md` on `g4-post-pr3-plan`.

### Part 4: the reviewer's closure check (`FACT`, 2026-12-22 night, written after PR3 launched and before any PR3 record was read)

Closure check in `docs/REVIEW_FREEZE_FIXES_2026-12-22.md` (`g4-post-pr3-plan` `38cf6268`): 14 of 15 findings closed;
N1-N8 open. Changes here: row FC4 (N1: the compute-cap texts as two prepared variants, `FREEZE_COMMIT_EDITS.md` 2.9);
`FREEZE_COMMIT_EDITS.md` 2.0 step 3 split into 3a (before S), 3b (after S, with an explicit `FREEZE_ADD` list and no
unstaged change) and the staged-set check before `fill_check.py`, plus the undo `git reset --hard HEAD` (N3, N4);
section 3 row E4 (N8). Rehearsal: `docs/REHEARSAL_AFTER_PR3_2026-12-22_PART4.md` on `g4-post-pr3-plan`.
