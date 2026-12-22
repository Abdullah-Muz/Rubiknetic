# Rehearsal after PR3, part 3: the steps changed after the review of the freeze fixes (2026-12-22 late evening; `PROPOSAL`; UNSCORED; nothing applied)

Written after PR3 launched (17:16:02Z, `main` `49cac47`) and before any PR3 record was read. It answers
`docs/REVIEW_FREEZE_FIXES_2026-12-22.md` (`e92dcdc0`, READY WITH CHANGES) and rehearses the changed steps in the
**real order**: decision-log rows and D-3/D45-like records committed on `main` between P12 and P13. Inputs: `main`
`49cac47`; `g4-post-pr3-plan` `cf49a1f6`; `g4-freeze-r3` `1fcdc0c0`; `g4-freeze-prep` `0f0258a`, `g4-d45-inject`
`d086e72`, `g4-tour-gif` `e67d2a6`, `g4-postpilot-prep` `3c04385`, `g7-techreport-update` `e1ebe86d`; `g4-pr2-rca`
`4bbb499a` (queue only). Labels: `FACT`, `INFERENCE`.

**Conditions (`FACT`).** One throwaway clone made with Windows git under the session scratchpad (`--shared`, push URL
invalid), with two extra worktrees, deleted afterwards. Git steps ran in Git Bash with Windows git. Every Python
process ran in WSL with `OMP_NUM_THREADS=1`, `-B`, at least 4 GB available before it started (9-11 GB seen), one at a
time, and a `sitecustomize.py` guard that refuses and logs any `import mujoco` (0 blocked imports: the guard log was never created). Nothing under
`pilot_r3/run` or `pilot_r3/logs` was read or listed; `pilot_r3/logs/PILOT_DONE` was absent at every check (`test -e`).
E4A/E7A were not applied (unchanged since part 2).

## 1. Merge 2 (rows M2, T1-T3, SC1a)

`49cac47` + `--no-ff` merges of the six branches, no conflict; T1, T2, T3 and SC1_01 SHA-256-checked, `--check`,
`--index`, own commits; `g7-techreport-update` merged last, no conflict. State `m2state` (tree `52285ae3`).

## 2. P12: the review branch in its own worktree (findings 2, 1)

- `git worktree add <scratch>/rev3 -b g4-rev3-rewrite main`: the branch lives in its own folder. The main checkout
  stayed on `main`, 0 status lines, `run.py` unchanged.
- In that worktree: S by the script (`--check`, then applied), SC1_02, FC1, FC2, FC3 (each SHA-256 as
  `APPLY_ORDER_VARIANT_B.md` row FC, `--check`, `--index`), committed as RB (`RB^` = `main`). RB changes 17 paths.
- Round 1: the P9 one-line edit of the candidate. Last round: the candidate copied over the draft, every `⟦…⟧` span
  replaced by a marked stand-in and one stand-in line naming PR3 and 28163 (0 markers left in the draft).

## 3. Between P12 and P13 on `main` (the real order)

Three commits on `main` after RB^: a stand-in D-3 record (`fault_smoke_d3/results/`), a stand-in D45 record
(`D45_drop_injection/results/`), and two stand-in decision-log rows P-229 (P9) and P-230 (freeze).

## 4. P13: the RB check (findings 1, 11)

On `main` after the three commits: S by the script, SC1_02, FC1, FC2, FC3 staged (17 files).

| Case | Old check `git diff --cached --quiet RB --` | New chain (`FREEZE_COMMIT_EDITS.md` 2.0 step 3, run verbatim) |
|---|---|---|
| R: the real order (rows and records on `main`) | **exit 1** (review finding 1 reproduced) | **exit 0**; the two PREREG files then equal the branch tip; 18 files staged |
| a: `main` changed an RB path after RB^ (a comment line appended to `verdict.py`) | — | exit 1 |
| b: `main` changed the candidate after RB^ (a line appended) | — | exit 1 |
| c: the review branch also changed a file other than the two PREREG files (`README.md`) | — | exit 1 |
| R again (fresh branch from the same `main`) | — | exit 0 |

The chain is one `&&` list ending in the checkout, so a failing step leaves the PREREG files untouched (finding 11).

## 5. Finding 12: the memory value before S

On a branch from the same `main`, `scored_list.py` `"min_free_mem_gb": 2.0,` changed to 2.5 and committed, then
`apply_freeze_patches.sh --check --selfcheck-key PR3/s28163`: **exit 2**, "REFUSED: 01R_appendix_B_recommended_set_variant_b.patch
does not apply". So P-217 (3) holds: the value can change only after S (freeze commit), and P10-P11 are re-run at P13
when it rises above 2.0 (runbook section 4, `FREEZE_COMMIT_EDITS.md` 2.5 M1).

## 6. `fill_check.py` on the freeze state (finding 6, findings 7 and 10)

State: case R after the chain (S, SC1_02, FC1-FC3, the reviewed PREREG files). The checker runs before any commit.

| State | Exit | Lines |
|---|---|---|
| before L1-L6, `FROZEN = False`, no scored list | 1 | 8: `FROZEN is False`; `run.py:228`; `verdict.py:19, 104, 426, 495`; `scored_trials.json: missing`; `seed_search_ack.json:4` |
| the draft put back to its pre-freeze text (blob `020af592…`) | 1 | 11: the 8 above, "still the pre-freeze text", does not name `PR3`, does not name `28163` |
| L1 filled with "P-202 (2) (E2A)", L2-L5 with "P-202 (2) (R33A)", L6 with "P-202 (2) (E9A)", plus stand-in row P-230, `FROZEN = True`, a stand-in scored list | **0** | none (no other `⟦`, no unknown `P-<n>` in `run.py`, `verdict.py` or the ack file, no frozen path missing) |
| the same with `verdict.py` l. 19 citing `P-000` | 1 | 1: `P-000 is not a row of docs/DECISION_LOG.md` |

`tests`: `test_fill_check.py` 41 passed (one test per wrong state of review question 4).

## 7. Freeze-state tests (FC1, FC3, FC2)

Same state, `FROZEN = True`, L1-L6 filled, stand-in scored list removed: one pytest process (342 s, peak RSS 81 MB, `test_collection_guard_blocks_model_building` deselected because it loads MuJoCo on purpose) over `tests/test_g4_verdict.py` (with the regenerated FC1: `runner_frozen_flag` on three small files, the committed flag True), `tests/test_scored_g4_runner.py` (with FC3: 85 entries, the three names, the list SHA-256 `0f583694â¦`), `tests/test_freeze_groups.py`, `freeze_commit/test_fill_check.py` and the D10 re-judge test of `tools/test_post_pr2.py` (FC2): **237 passed, 0 failed, 0 skipped**, exit 0.

## 8. Launchers (findings 3, 4, 15)

- `tools/launcher_scope/SHA256SUMS`: 4 × OK. LS1-LS3 `git apply --check` on `m2state`: OK; applied, the helper there
  (merged from `g4-post-pr3-plan`) is byte-identical to `tools/project_jobs.sh`.
- `experiments/E9_scored_g4/test_run_scored.py` with LS3 applied: **32 passed**, exit 0 (25 existing + 7 new: the filter inside the
  launcher with `RS_PROC`: another project's job by pattern and by libmujoco is ignored; a scratch-clone job with an
  activated venv, an orphaned spawn worker with libmujoco mapped and a pytest run in the tree are refused; the
  machine-wide check without `RS_PROC`; the helper read from the repository).
- LS4 on `g4-pr2-rca` `4bbb499a`: applies and adds `tools/project_jobs.sh` byte for byte; `tools/test_after_pilot_queue.py`
  **114 passed**, exit 0 (111 earlier + 3 new: scratch-clone job with an activated venv and with an unreadable map refused under
  `--project-only`; the helper present).
- `bash -n`: OK on the four patched launchers and the patched queue.
- `tools/test_project_jobs.py` (on the branch): 17 passed. The same tests against the previous helper: the four
  finding-3 cases fail (the scratch-clone jobs were dropped), and the helper had no libmujoco check (finding 4).

## 9. Other tests on `g4-post-pr3-plan`

`tools/test_post_pr3.py` 55 passed (the freeze STOP: own worktree, RB = S + SC1_02 + FC1-FC3, the chain in order, the
fill check before "only then the freeze commit", no whole-tree check, P-202 (2) citations; postmerge stops when
`freeze_groups.py list` fails; V1-V7). `tools/test_compute_cap_projection.py` 11 passed: on the committed PR2 records
9 full tours, mean 2.416 h, scored 56.55-58.85 h, 65.5-67.8 h with D10, cap kept at 120 h; synthetic PR3 folders:
refused without `PILOT_DONE`, 170 h at a 4.2 h mean, refused with an extra, missing, foreign, non-finite or all-stopped
record. Python tests on the branch: 83 passed, 0 failed.

## 10. Deviations (`FACT`)

1. At 21:44:29Z (Windows process start time) a Git Bash command started the Windows `python` with an empty here-document (a malformed
   shell line); it read nothing, ran no code and imported nothing, and I stopped it (its task and both Windows
   processes) after about 2 minutes. It was a Python process outside WSL; no other Python process of mine was running.
2. One `python3 --version` call in Git Bash (Windows Python, version print only).
3. Throwaway helper branches were made and deleted in the clone; nothing was pushed (push URL invalid).
