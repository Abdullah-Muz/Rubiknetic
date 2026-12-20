# G4 freeze rehearsal 3 (2026-12-19): PAUSED, lane redirected

**Status: paused 2026-12-19, lane redirected** (the user moved this lane to a root-cause analysis before rehearsal 3
proper started). This file records what was done, what was not, and the open G6 reason-mapping finding. Labels:
`FACT`, `INFERENCE`, `PROPOSAL`. Nothing in the main tree `C:\dev\Rubiknetic`, the OneDrive copy or
`pilot_r2/run/`, `pilot_r2/logs/` was edited or read. No frozen file was edited in any real worktree. No MuJoCo model was
built and nothing was simulated: every Python process ran with a guard on `PYTHONPATH` that replaces
`MjModel.from_*`, `MjSpec.compile` and `mujoco.Renderer` with raising functions (0 blocked attempts were logged).
The throwaway clones (WSL git, push URL `DISABLED`) were deleted afterwards.

## Backlog status

| Item | Status |
|---|---|
| 1. Freeze-time diffs as committed patch files + `APPLY_ORDER.md` + `tools/apply_freeze_patches.sh` + the command in `post_pr2.sh`'s freeze STOP | **done** (this commit) |
| 2. Rehearsal 3 (main + merges + synthetic PR2 data + full `post_pr2.sh` walk + `apply_freeze_patches.sh` + freeze test groups + scored-run stand-in start) | **partial**: the merge set and the patch series were rehearsed in a clone (below); the synthetic-PR2 walk, `freeze_tests.sh --dry-run` and the scored-run stand-in start were **not started**. The builder for the synthetic all-pass PR2 folder was written (scratch, not committed) but not run |
| 3. `docs/G4_FREEZE_DAY_CHECKLIST.md` | **not started** |
| 4. Note for the G6 owner (tests pinning the old `OTHER`) | **partial**: see "G6" below; the list was not re-derived on the current G6 head |
| G6 worker's reason-mapping finding (coordinator request) | **partial**: claim corrected in `docs/G4_REASON_MAPPING_PROPOSAL.md` section 5 and listed as decision item RM-5; the "name the triggering stop" diff (part D) was drafted but **not validated**, so it is not given here |

## 1. What was done (`FACT`)

### 1.1 Merge set and patch series in a throwaway clone

Clone of the repository with WSL git (`--shared`, push disabled), `main` `085334c`, then merge-plan 9.6:
`g4-launcher-fix` `f8510f7`, `g4-pr2-report` `3399496`, the P-200 (4) patch (`git apply --check` clean, committed),
`g7-repro-guide` `58a70de`, `g4-freeze-prep` `0f0258a`, `g4-d45-inject` `d086e72`, `g4-tour-gif` `a8fc89c`,
`g4-postpilot-prep` `de3e15f`. **0 conflicts** (auto-merges: the two READMEs at `g4-freeze-prep`, as before, and
`docs/G4_POST_PILOT_RUNBOOK.md` at `g4-postpilot-prep`).

The eight approved diffs were extracted from their documents and applied in order, one clone commit each; then
`git diff` per step or the extracted bytes became `experiments/E9_scored_g4/patches/01..08_*.patch`
(`APPLY_ORDER.md`). Re-applied from scratch on the merged head with plain `git apply --check` / `--index` (no
`--recount`): all apply, and the tree equals the step-by-step one. 01-06 are byte-identical to the documents' blocks
(SHA-256 of Appendix B `82e77234…`, C `6dc1b96c…` as recorded there). 07 (SR-5) and 08 (F2 (b)) were regenerated
(`APPLY_ORDER.md` note 1): their printed blocks lost blank context lines (SR-5 also lacks `diff --git` separators, so
`--recount` swallowed the second file's `--- a/` line; F2 (b) lacks three trailing context lines, so git anchored the
hunk at end of file). Their `+`/`-` lines are identical to the documents'.

### 1.2 Tests on the patched merged tree (one pytest process per row, guard on, `OMP_NUM_THREADS=1`)

| Row | Files | Result | Exit | Peak RSS |
|---|---|---|---|---|
| P1 | `tests/test_g4_verdict.py tests/test_g4_scored_list.py` | 86 passed | 0 | 64 MB |
| P2 | `tests/test_g4_criteria.py` | 363 passed, 1 warning (report-only, as before) | 0 | 125 MB |
| P3 | `tests/test_g4_check_plans.py` | 22 passed | 0 | 54 MB |
| P4 | `tests/test_verify_g4.py tests/test_verify_g3.py` | 83 passed | 0 | 78 MB |
| P5 | D36 `test_report.py test_pr2_report.py test_pr2_progress.py` | 75 passed, 5 skipped (environment: 4 need the git-ignored robot MJCF, 1 the PR2 manifest) | 0 | 186 MB |
| P6 | `tests/test_freeze_groups.py` | 9 passed | 0 | 51 MB |
| P7 | `tests/test_scored_g4_runner.py` | 125 passed | 0 | 68 MB |

Not run: the verify_g4-on-D10 fresh-dump comparison of `APPLY_ORDER.md` row 06 (expected 6 of 6), the G1/G2/G3 groups,
`freeze_tests.sh` (dry or full), anything that builds a model.

### 1.3 `tools/apply_freeze_patches.sh` on that clone (real mode, the committed patches and script copied in)

- `--check --selfcheck-key PR2/s28152`: exit 2, refused (key differs from the E3A key `PR2/s28151`).
- `--check --selfcheck-key PR2/s28151`: exit 0, "8 patch(es) apply in order on HEAD …; nothing was changed".
- apply: exit 0, 15 files staged (799 insertions, 109 deletions); staged tree equals the step-by-step tree.
- a second run: exit 2 (touched files differ from HEAD).

Worktree tests (WSL, synthetic repositories only): `tools/test_apply_freeze_patches.py` 14 passed (exit 0; three
first-run failures were two test mistakes and a message wording, fixed); `tools/test_post_pr2.py` 62 passed,
1 skipped (exit 0; the skip is the real-tool rejudge test, which needs `g7-repro-guide` merged).

### 1.4 `post_pr2.sh` changes

- Freeze STOP: new step 0 printing `bash tools/apply_freeze_patches.sh --check --selfcheck-key <key> &&
  bash tools/apply_freeze_patches.sh --selfcheck-key <key>` before the freeze tests (test
  `test_freeze_stop_names_the_patch_series_command_before_the_freeze_tests`).
- **R3-1 (plain bug, fixed):** before merge 2, `tools/post_pr2.sh` is not in the main tree (it comes with
  `g4-postpilot-prep` at merge 2), so the walk must run from the worktree or a copy, but every STOP printed
  `bash tools/post_pr2.sh --from …`, which does not exist in the main tree then. Continue commands now name the script
  that runs (relative `tools/post_pr2.sh` only when it is the repository's own file). Test
  `test_continue_command_names_the_script_that_runs_when_it_is_not_the_repositorys_own`. `FACT`: test-first was not
  demonstrated (the test was not run against the old script before the fix).

## 2. Findings so far

- **R3-1** (above): fixed. `INFERENCE`: the freeze-day checklist must say how the walk is started before merge 2,
  e.g. `bash /mnt/c/dev/Rubiknetic_wt_postpilot/tools/post_pr2.sh` (the script's repository is fixed to the main tree).
- **R3-2** SR-5 and F2 (b) blocks do not apply as printed (`APPLY_ORDER.md` note 1); the committed 07/08 do.
- **R3-3** E4A and E7A (runbook text, in the proposal's recommended set) are not named in P-202 (2); not in the
  series (user question).
- **R3-4** RM-2 (reason mapping part B) is a separate decision item in its document; the series includes it
  (patch 05) following the document's section 8 (`APPLY_ORDER.md` note 2; user to confirm).
- **R3-5** WSL `git apply --index` on `/mnt/c` with `core.filemode=false` warns "tools/freeze_tests.sh has type
  100644, expected 100755" (environment; the mode in the index stays 100755).

## 3. G6 reason-mapping finding (coordinator request; open)

`FACT` (read on `g6-offline-tools` `0fdeb3d`, `g4_reason_mode.py`): G6's `test_stop_rule_labels` replaces D10 s28148's
stop reason with ten values. With parts A+B, G4 gives `HANDOFF_FAILURE` in all ten (the record's "5.3 A7d-drop" failure
remains and is mapped), G6 gives `EXCESS_FORCE` for "jam_stop" and "jam_stop+R2" and `OTHER` for an unregistered
reason. So G4 = G6 in 7 of 10, not 10 of 10 as the proposal said. Done: the claim is corrected in
`docs/G4_REASON_MAPPING_PROPOSAL.md` section 5 (prose only; the Appendix A blocks are unchanged, SHA-256 `388c7eb3…`,
`856848aa…`, `881dfe52…`, so G6's pins in `g4_p202_2/` stay valid) and added as decision item **RM-5**.

`PROPOSAL` (drafted, **not validated**, so no diff is given): a part D that (a) lets a `jam_stop` name `EXCESS_FORCE`
even when other failures remain and (b) keeps `OTHER` (sub-label `unknown_stop_reason`) for an unregistered stop
reason, in `criteria.reason_detail` and, mirrored, `verify_g4.stopped_tour_reason`. `INFERENCE`: D10 reasons and
pass/fail would not change (the four D10 stops are registered handoff stops), G4 = G6 on all ten G6 cases, but G4 still
differs from G6 where an earlier contact precedes a jam stop (G6 orders by operation time). If adopted it changes
`criteria.py` beyond parts A/B, so G6 would re-pin its line citations and its `STOP_CASE_G4_REASON`. Next steps when the
lane resumes: apply the draft in a throwaway clone, test first, D10 check, both test files, then a patch `06b`.

`G6` follow-up (item 4): the proposal counted 16 G6 tests pinning `OTHER` (at `60d4497`). `FACT`: G6 has since made
those tests mode-aware (`g4_reason_mode.py`: `PRE` / `MAPPED` expectations), so the count must be re-derived on the
G6 head at merge time; not done here.
