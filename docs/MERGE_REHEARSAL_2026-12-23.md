# Merge rehearsal of 2026-12-23: order, commands, conflicts, checks

**`PROPOSAL` for the order; nothing was merged.** First written while PR3 ran, with `main` at `49cac47f`; **newest pass: `main` at `302d522f`** (section 1). The rehearsal used `git merge-tree --write-tree` and `git commit-tree` only:
no checkout, no branch, no tag. **No test was run on a merged tree.** Row texts and questions: `docs/ROWS_AFTER_PR3_G5_G6_G7.md`.

## 1. Result

**State of 2026-12-24, after P-234 to P-239** (`main` at `7e47fed8`): merge 2 is still not approved. The first step of way II (pressing) was approved and then stopped before it began, because its expected gain had been overstated (P-238). **Merge 2 waits for the user's answer to the new question:** aim the hand, or go on with the present robot. If the robot program changes, the G4 order below waits for a new round.
New before the freeze: every scored plan gets a separate gap check (P-239, `clearance_remeasure.py` on `g4-repair-design`); texts to correct: [`CLEARANCE_TEXT_PATCHES_2026-12-24.md`](CLEARANCE_TEXT_PATCHES_2026-12-24.md). *No new rehearsal with this `main` was made for this note.*

**Eighth pass, 2026-12-24, `main` at `302d522f`** (P-228, P-229 and five README corrections; git only): **one conflict, in step 10, `README.md`; none in the other 14 branches.** Heads as in the table below, but `g6-offline-tools` is at `03d68627`.
- *Place:* the table of research questions, rows 4 and 5. `main` changed row 4 (round 3), `g7-stranger-test` changed row 5 (camera figures); they stand next to each other.
- *Resolution:* row 4 from `main`, row 5 from `g7-stranger-test`. Everything else in the README merges by itself.

**Seventh pass, 2026-12-24, with the new `main` `876bc59e`** (PR3's records, rows P-219 to P-227, new README; git only): **0 conflicts,** each branch alone and all 15 one after the other in the order of section 2, the six patches left out.

| Branch | Head | Branch | Head |
|---|---|---|---|
| `g4-post-pr3-plan` | `4c450fbf` | `g7-techreport-update` | `4bfa52d1` |
| `g4-pr3-independent-look` | `833272f9` | `g7-repro-guide` | `529a798d` |
| `g4-freeze-prep` | `0f0258a4` | `g7-stranger-test` | this branch |
| `g4-d45-inject` | `d086e72f` | `g6-offline-tools` | `0f461e54` |
| `g4-d45-readings` | `e73f516f` | `g6-scaling-bench` | `310604b7` |
| `g4-tour-gif` | `e67d2a63` | `g5-perception-kickoff` | `325ba557` |
| `g4-postpilot-prep` | `3c04385f` | `g5-plan-from-camera` | `e9c6f253` |
| `g4-freeze-r3` | `acacdb5f` | | |

- The README merged cleanly in this pass; since `d58ff09d` it does not (eighth pass). `main` has changed no controller path since `49cac47f`. No test was run; the checks of section 5 were not repeated for branches that moved.
- **Merge 2 is not approved** (P-223). It waits for the choice between way I and way II ([`G4_CHOICE_AFTER_THE_TEST.md`](G4_CHOICE_AFTER_THE_TEST.md)). R2 is done: the technical report has no open PR3 place any more.

**The tests have now been run on a merged tree** (`docs/MERGE_TEST_RUN_2026-12-24.md`, `g4-decision-audit`, `1bf49df7`; done by another agent in a rehearsal worktree that is never pushed; PASS order, steps 1 to 7 with 1b and 3b, without the technical report, G5, G6 and G7).

- **No conflict, and no test failed because of the merge:** 2,917 passed, 5 failed, 20 skipped. The 5 need MuJoCo, which was blocked; they fail the same way on `main`'s code. `freeze_groups.py list` ends with 0 after every single step; the `postmerge` check of `post_pr3.sh` passes.
- **Warning: do not set `GIT_OPTIONAL_LOCKS=0` for the test step.** With it, `test_frozen_status_reads_real_git_without_rewriting_the_index` fails although nothing is wrong. (`git --no-optional-locks` in single read-only commands is not affected.)
- `tools/test_sim_import_graph.py::test_tool_is_stdlib_only` fails under the guard `sys.modules['mujoco'] = None`, which the function `T` of section 6 uses. Run that file without this guard, or with one that refuses the import.
- The D-3 pin on 82 frozen paths is **green** until the freeze series is applied. If it is red before that, it is a real finding.
- `tools/test_post_pr3.py` needs about 3.5 minutes. Still not run: everything that needs MuJoCo, the freeze series, D-3 and D45.
- **When:** merge 2 waits for the user's choice between way I and way II (`G4_DECISIONS_AFTER_PR3.md`), also after round 3 has been accepted.

**Fifth rehearsal, 2026-12-24, about 08:40Z: PASS order with `g4-freeze-r3` at `acacdb5f` and the new branch `g4-pr3-independent-look` (`1e0ed04a`).**

- **No conflict in any step** (steps 1 to 14, git only; the big `.npz` files were left out of the stand-in for the PR3 records). All six patches apply, hashes as listed. After merge 2: 0 of 41 controller paths changed. The new sentence in `FREEZE_COMMIT_EDITS.md` changes no patch.
- **`g4-pr3-independent-look` fits as step 1b.** It holds `g4-post-pr3-plan` at `2849d71f` and adds 17 files under `experiments/D58_pr3_rca/`: two reports and their scripts, no test file, no frozen path, nothing private. **It gives the same files whether it is merged right after step 1 or after the patches.**
  Merge step 1 first: the PR3 readings are committed there. No G4 step needs it, but it must be on `main` before a decision row cites its two reports.
- `g5-plan-from-camera` moved to `5851b6bc` (4 more files in `experiments/D61_g6_long_plans/`): 0 conflicts. The checks of section 5 were not repeated for these four.
- **Order D-3 and D45:** D45 stage 0 also works before D-3, but three decision rows say the other order: `docs/G4_DROP_CHECK_DECISION.md`, annex 1.

- **Sixth pass, 09:20Z, for merge 2 with `g4-d45-readings` (`f598fe7e`) as step 3b and `g4-pr3-independent-look` at `833272f9`:** 0 conflicts, all patches and LS1 to LS3 apply, 0 of 41 controller paths changed, no test files with the same name. The steps after the freeze also merge without conflict; `g5-plan-from-camera` had moved again.

- **`g7-repro-guide` at `e44fdde4` (2026-12-24, evening):** 0 conflicts with `main` and, one by one, with `g7-stranger-test`, `g7-techreport-update`, `g4-post-pr3-plan`, `g4-pr3-independent-look`, `g4-freeze-prep`, `g4-d45-readings`,
  `g4-freeze-r3`, `g4-tour-gif`, `g6-offline-tools`, `g6-scaling-bench`, `g5-perception-kickoff` and `g5-plan-from-camera` (git only; the whole chain was not repeated).
  New since `e3215615`: corrections of `docs/REPRODUCE.md`, notes in the READMEs and reports of 13 experiment folders, the release checklist, **1,329 single-run records of the G3 diagnostics, 5.6 MB** (`e4db7f8f`, under `experiments/G3_env/diagnostics/`), and **255 compiled plans, 22.2 MB,** in `experiments/D28_g4_planner/results/compiled/` (`batch`, `batch_greedy`, `batch_dfs_nowrap_partial`; `31e0c94c`, `19031bcd`).
- **They are on no frozen and no controller list** (`FACT`: all 1,628 changed files compared with the lists of G1, of G2, of G4 on `main`, `g4-freeze-prep` and `g4-freeze-r3`, and with `CONTROLLER_PATHS`: 0 hits). The only entry under `results/compiled` is `pilot_d10`.
- **The merge into the main tree, where these files lie as ignored files** (`FACT`, tried in throwaway clones: the plans with Linux git and Git for Windows at `19031bcd`; the G3 records with Linux git at `e44fdde4`, first case only):

  | Case | What git does |
  |---|---|
  | the 255 plans and the 1,329 records are there with the same content (the main tree today) | it merges without a stop; no file changes; the tree is clean afterwards |
  | one of them has other content | **it merges without a warning and overwrites that file.** Git treats ignored files as replaceable |
  | after the merge, back to a commit without them (`reset --hard`, or a checkout of an older commit) | **all 255 plans are deleted from the disk;** the same must be expected for the G3 records |

  **So, before the merge:** compare the files on disk with the branch. This prints nothing if all is well (Git Bash, main tree, read only):

  ```bash
  D="experiments/D28_g4_planner/results/compiled experiments/G3_env/diagnostics"
  git ls-tree -r origin/g7-repro-guide -- $D | awk '{print $3" "$4}' | sort > /tmp/branch.txt
  git ls-files -o -i --exclude-standard -- $D | grep '\.json$' > /tmp/here.txt; wc -l < /tmp/here.txt                    # 1584 = 255 + 1,329
  git hash-object --stdin-paths < /tmp/here.txt | paste -d' ' - /tmp/here.txt | sort | comm -23 - /tmp/branch.txt
  ```

  **Backup:** `C:\dev\rubiknetic_backup_2026-12-24` (outside the repository, 34 MB): `D28_compiled` with all 286 plans, the 255 among them, `G3_records` with 1,329 records. Keep it until the merge is on `main` and nobody goes back behind it. The drop test D45 reads six of the plans from the main tree.
  They also come back with `git checkout origin/g7-repro-guide -- experiments/D28_g4_planner/results/compiled/`.
- Until this branch is on `main`, the D31 ledger several counts of D33 to D45 and the G3 summaries of P-160 to P-165 cannot be repeated from a public clone.
- `g4-d45-readings` (`e73f516f`) and `g6-offline-tools` (`accdd791`) have moved since the table was made. Only the pair with this branch was tried; look at their new commits before their steps.

*Fourth rehearsal, same day, about 08:10Z (kept):*

**Fourth rehearsal, 2026-12-24, about 08:10Z, for the PASS order.** PR3 has ended; the mechanical reading is PASS under exception V8. **The user has not accepted it yet, so nothing is merged.**

- **No conflict in any step** (`FACT`, git only). `main` was taken as it will be after runbook step S4: 47 record, log and report files, the filled candidate and new decision rows (stand-ins at the real paths), and `g4-post-pr3-plan` with its three
  reading files.
- **All six patches (T1, T2, T3, SC1_01, E4A, E7A) have the listed SHA-256 and apply in this order.** They change only tools, their tests, `APPLY_ORDER.md` and the old runbook text.
- **Against `49cac47f`, after merge 2, patches and tech report: 0 of 41 controller paths changed; 7 of 82 G4 frozen paths changed,** all by `g4-freeze-prep`, all on the list `ALLOWED_TO_DIFFER` of `frozen_check.py`: `criteria.py`, `plan_provenance.py`,
  `run.py`, `scored_list.py`, `verdict.py`, `tests/test_g4_scored_list.py`, `tests/test_g4_verdict.py`. G2: none. `src/`: none.
- **Must be done first:** the 13 open places in the tech report (R2; they wait for the answer A1, the step `derive` and the D58 readings); before the G5 merges the folder number `D52` (R4). `D61` is now taken on the G5 branch; `D60` is still free.
- **The branches `g4-freeze-prep`, `g4-d45-inject`, `g4-tour-gif` are easy to forget:** they are not contained in `g4-freeze-r3`, and git gives no warning.
- `main` stands at `49cac47f`. **Repeat section 3's check just before each merge.**

## 2. Order

Fixed by the runbook (`docs/G4_AFTER_PR3_RUNBOOK.md` on `g4-post-pr3-plan`, sections 1.1 and 2.2) and P-201 (3): the G4 order, `g7-techreport-update` last in merge 2, G5 and
G6 only after the G4 freeze. The rest is my proposal.

**After a PR3 PASS**

| Step | Branch | Commit | When | Conflicts | Files |
|---|---|---|---|---|---|
| 1 | `g4-post-pr3-plan` | `2849d71f` | merge 2, after the PR3 records, the row and the readings are committed | 0 | 48 new, 7 changed |
| 1b | `g4-pr3-independent-look` (contains step 1) | `833272f9` | merge 2, right after step 1 | 0 | 19 new |
| 2 | `g4-freeze-prep` | `0f0258a4` | merge 2 | 0 | 3 new, 10 changed |
| 3 | `g4-d45-inject` | `d086e72f` | merge 2 | 0 | 5 new, 1 changed |
| 3b | `g4-d45-readings` (contains step 3) | `7d7becc3` | merge 2, right after step 3 | 0 | 7 new |
| 4 | `g4-tour-gif` | `e67d2a63` | merge 2 | 0 | 4 new |
| 5 | `g4-postpilot-prep` | `3c04385f` | merge 2 | 0 | 37 new, 1 changed |
| 6 | `g4-freeze-r3` | `acacdb5f` | merge 2 | 0 | 32 new, 1 changed |
| 7 | patches T1, T2, T3, SC1_01, then E4A with E7A | `dc8fd1c6…`, `ecd821f9…`, `22fb76a7…`, `04f70eeb…`, `d88bda2b…`, `f2a22a66…` | own commits, as the runbook says | all six apply, hashes right | 6 changed |
| 8 | `g7-techreport-update` | `b75d1be6` | end of merge 2, **after repair R2** | 0 | 11 new, 1 changed |
| – | D-3, D45 stage 0, freeze | – | runbook P3 to P13 | not rehearsed | – |
| 9 | `g7-repro-guide` | `e44fdde4` | after the freeze (it may go earlier, see section 1); **compare the ignored files first** | 0 | 1,607 new, 21 changed |
| 10 | `g7-stranger-test` | this branch | after the freeze | 0 | 7 new, 3 changed |
| 11 | `g6-offline-tools` | `e3631163` | after the freeze | 0 | 235 new |
| 12 | `g6-scaling-bench` (not in the list; optional) | `310604b7` | after the freeze | 0 | 9 new |
| 13 | `g5-perception-kickoff` | `325ba557` | after the freeze | 0 | 314 new, 1 changed |
| 14 | `g5-plan-from-camera` | `5851b6bc` | right after step 13, with R4 | 0 | 106 new, 1 changed |

- `g7-stranger-test` holds only an old state of `g7-repro-guide` (`66ea5340`): **both must be merged,** in this order; the result then has the new package tools. `g5-plan-from-camera` contains `g5-s2-harness` and `g5-s3-motion`; `g6-offline-tools` contains `g6-s1-tools`; `g4-freeze-r3`
  contains `g4-postpilot-prep`. Those need no merge of their own (step 5 is kept for a readable history).
- The eight branches of the first request alone were not rehearsed again.
- **Never:** `g4-optionA-dev`, `paper-draft3`, `privacy-username-redaction`.

**After a PR3 FAIL or an abandoned run (kept; NOT NEEDED NOW, unless the user does not accept the reading; not rehearsed again on 2026-12-24).** The runbook stops: no merge 2, no freeze, and the next step is the user's scope decision. `g4-freeze-r3` and steps 2 to 7 are not merged.
- G7 may go first: `g7-techreport-update` (after R2), `g7-repro-guide`, `g7-stranger-test`.
- `g4-post-pr3-plan` (readings, brief, analysis tools) only with the scope decision's row, because the runbook has no merge after a FAIL.
- G5 and G6 need a new row: P-201 (3) ties them to a freeze that will not come (question 10). Rehearsed in this order: 0 conflicts.

## 3. Commands

Git Bash, main tree, one step at a time, only after PR3 has ended and no runner is alive.

```bash
cd /c/dev/Rubiknetic && git fetch origin && git status --short --untracked-files=no     # must print nothing
B=g4-post-pr3-plan                                                                      # the branch of this step
git rev-parse --short=8 origin/$B                                                       # compare with the table; if it moved, look at the new commits first
git merge-tree --write-tree --name-only HEAD origin/$B; echo "exit $?"                  # 0 = no conflict; changes nothing
git merge --no-ff origin/$B -m "Merge $B into main (P-<row>)"                           # no co-author or AI lines
```

**A conflict or a red test: stop.** `git merge --abort` before the commit; do not repair in the merge.


**A conflict to expect later** (`FACT`, tried): `README.md`, if the PR3 status is written into the table row of question 5 (line 42) before step 10. Edits of line 9 and
of the "Next" paragraph (lines 208 to 212) merge cleanly. *Resolution:* keep the newer status on `main` and take the stranger branch's other changes of that row.

## 4. Repairs before a merge

| Id | Finding | Before | Proposed repair |
|---|---|---|---|
| **R1** | **Repaired in `71a5fdba`.** The G5 tests switched MuJoCo off for the whole test run. Now the switch is set only when a D47 script runs as a program, and `tests/test_perception_no_leaks.py` guards it. `FACT` (read): no file in `tests/` of the merged tree, and no D47 module they import, switches it off on import any more | – | None. The full CI command after step 13 is still the proof |
| **R2** | **Done in `4bfa52d1`** (2026-12-24): the 13 open PR3 places of `g7-techreport-update` are filled or deleted, the marks for "not accepted" are gone, and the number check ran against the committed files (108 checks, 0 mismatches) | – | None |
| **R3** | **Repaired in `325ba557`:** the D47 images have an entry of their own in `NOTICE`; steps 13 and 14 merge without conflict (`FACT`) | – | None |
| **R4** | **Two folders `D52`:** `D52_receive_squaring` on `main`, `D52_g5_scored` in step 14. `D50` doubles as well (`D50_verify_g4`, `D50_tour_gif`), but is cited in the G4 tools: leave it | step 14 | Rename the second to `D60_g5_scored`. All references: section 9 |
| **R5** | **A computer name** (`DESKTOP-…`) stands in `experiments/D49_g6_offline/results/solver_lengths_2026-12-19.json`. The branch is already public, and one file on `main` has it too | step 11, optional | Belongs to the postponed privacy work. Decide there |

## 5. Checks per branch (`FACT`)

Made again on 2026-12-24 for the new heads of steps 8, 9, 11, 13 and 14: no file under the G2 and G4 frozen paths, no new file under `src` beside those counted below, `RUBIKNETIC_MASTER_SPEC.md` and the decision log untouched, no file over 5 MB,
no test files with the same name, and one more script name in two folders than before: `measure.py` (D29, D61), which nothing imports (section 8).

| Check | Result |
|---|---|
| **Files under a signed-off gate's frozen paths, G2** (26 entries) | none |
| **G1** (E7's list with the lists it builds on, plus `src`, `pyproject.toml`, `uv.lock` from `scored.py`) | E7's own entries: none. Under `src`: new files only, 12 in `g6` (step 11), 14 in `perception` (13), 21 in `g5_motion` and `g5_scoring` (14). `verify_g1.py` will list them; by the stranger test its verdict does not depend on them |
| **G4** (82 entries; not signed off, but PR3's code) | only `g4-freeze-prep`: 7 changed files, as the runbook expects. **All others: none.** So nothing but step 2 must wait for PR3's code; the rest waits by rule |
| `RUBIKNETIC_MASTER_SPEC.md`, `docs/DECISION_LOG.md`, `docs/VALIDATION_PLAN.md` | not changed by any branch |
| CAD, magnet tables, keys | none. `FAKE_MAGNET_TABLE.txt` (step 11) is a one-line test file |
| E-mail addresses | none real (only `t@example.invalid` in tests). Commits use the noreply address |
| Log copies | 48 `.log` files in D47, all output of its own scripts; some hold local paths. `PR3_V8_CAUSE.json` and the exception text (step 1) quote kernel log lines with the host name masked and only rows named python |
| User name in paths | new in `REVIEW_V31_CODE.md` and one D53 result file (step 11); 19 files on `main` have such paths. Postponed privacy work |
| AI attribution in commits | none. Two commits match the search only through the word "regenerated with": `f7ecb7a0`, `4171c3f0` |
| Files over 5 MB | none; the largest is 1.2 MB (step 11) |
| Test files with the same name | none in the merged tree |

## 6. Tests after each merge

WSL, main tree, one process at a time, `nice -n 15`, no other job of this project. `T` blocks MuJoCo; `M` allows it and waits until no simulation runs.

```bash
cd /mnt/c/dev/Rubiknetic && export OMP_NUM_THREADS=1 PYTHONPATH=src && P=/home/fwdev/.venvs/rubiknetic/bin/python
T() { nice -n 15 $P -B -c "import sys; sys.modules['mujoco']=None; import pytest; sys.exit(pytest.main(sys.argv[1:]))" -p no:cacheprovider -o addopts= -q -rsfE "$@"; }
M() { nice -n 15 $P -B -m pytest -p no:cacheprovider -o addopts= -q -rsfE "$@"; }
$P -B tools/freeze_groups.py list > /dev/null; echo "groups exit $?"        # after every step: 0
```

| Step | Run |
|---|---|
| every | `T tests/test_freeze_groups.py` |
| 1 | `T tools/test_post_pr3.py tools/test_project_jobs.py tools/test_compute_cap_projection.py`; `T experiments/D58_pr3_rca`; `T experiments/E9_scored_g4/fault_smoke_d3/test_fault_smoke_d3.py` |
| 2 | `M tests/test_g4_verdict.py tests/test_g4_scored_list.py tests/test_g4_criteria.py tests/test_scored_g4_runner.py tests/test_g4_plan_provenance.py` |
| 3, 4 | `M tests/test_d45_inject.py` (blocks MuJoCo itself); `T experiments/D50_tour_gif/test_make_tour_gif.py` |
| 5, 6, 7 | `T` on `tools/test_apply_freeze_patches.py`, `test_post_pr2.py`, `test_freeze_patch_03r.py`, `test_scored_run_recorder.py`, `test_scored_ledger_beacon.py`, `test_check_lost_tour_reruns.py`; after 7 also `test_fill_scored_trials.py`, `test_run_scored.py`, `test_seed_search.py`, `test_pr2_mem_threshold.py` in `experiments/E9_scored_g4/`. Before SC1_01 the fill tests are expected to be red (runbook) |
| 8, 10 | `$P -B tools/check_readme_claims.py` (20 of 20; it also fails if a quoted README phrase was reworded); read the changed pages once |
| 9 | `T tools/test_build_artifact_bundle.py tools/test_install_artifact_bundle.py tools/test_review_package_tools.py tools/test_review_package_tools_2.py` , `tools/test_review_package_tools_3.py` (expected: 229 passed, 1 skipped, 4 expected failures) |
| 11 | `T` on the test files of `experiments/D49_g6_offline` and `experiments/D53_g6_s1_tools`, **file by file**, as their author ran them. `test_d49_review_v31_code.py` only on a quiet machine: it crashes processes on purpose |
| 12 | `T experiments/D55_scaling_bench/tests` |
| 13 | `T` on each `tests/test_perception_*.py` and `tests/test_g5_prereg_docs.py`, **except four files with `M`:** `test_perception_step13.py`, `test_perception_step14.py` and `test_perception_step15b.py` (one test in each loads `evaluate_noise`, which reaches `render_probe` and so MuJoCo) and `test_perception_real_pose.py`. **The last one was not run by the author of `71a5fdba`.** Then the full CI command once |
| 14 | `T` on the folders `D60_g5_scored`, `D54_g5_s3_motion/tests` and `D59_g5_closed_loop`, one process each. `test_d59_loop.py` needs one complete run (113 tests); the reviewer of D59 did not run it |

`step18_run.sh` names the G5 worktree. After step 13 it still tests the worktree, not `main`. CI stops after 20 minutes; whether the G5 tests fit in is unknown.

## 7. Not checked

- CI, and on a merged tree every test that needs MuJoCo (the others: section 1). That R1 is repaired, and all of section 8, comes from reading the code. Whether the three `M` files of steps 13, 14 and 15b pass on CI, without the robot model, is unknown.
- The freeze commit itself. (Series S, SC1_02, FC1 to FC3, RW4A, RW7, RW8 and FC4A were applied in a temporary index on 2026-12-24 without an error; no test was run on the result.)
- The step `derive` and the readings of the PR3 records (they come after the user's answer). Size and privacy of the records: `docs/PR3_RESULT_TEXTS_DRAFT.md` section 5.
- 25 of the 26 G5 images; the contents of the 48 D47 logs beyond a search for names, addresses and paths.
- Whether every text on the G5, G6 and G7 branches fits the result of PR3.

## 8. Module names that exist in two folders

**Question:** can a test import a bare name such as `evaluate` and get another folder's file? **Answer (`INFERENCE` from reading the merged tree): not in the test runs used here. No repair is needed.**

30 script names exist in two or more folders of the merged tree. A wrong file is loaded only if two of the same name are wanted in **one** process.

| Name | Folders | Who imports it in a test process | Verdict |
|---|---|---|---|
| `evaluate` | D27, D30, D43, D47 | in `tests/`, only the step 13, 14 and 15b files, by way of D47's `evaluate_step4.py:33`. That file puts D47 first in the path in the line before. The only other importer, D43's `c2c_xcheck.py`, is reached by no test | safe |
| `common` | D27, D30, D34, D37, D43, `tools/verify_g4_compare` | in `tests/`, only D47's `render_probe.py:53`, which puts D27 first just before. The importers in the other folders are reached by no test. D52's test loads D27's file by its path and restores the old entry | safe |
| `analyze_pilot` | D26, G3 `pilot_analysis` | `tests/test_g3_pilot_analysis.py`, own folder first; nobody imports D26's | safe |
| `seq_tour` | D28, D53 (`fake_seq_tour`) | `tests/`: D28 only. D53's tests remove the fake one again | safe in separate processes |
| `run`, `make_trials` | many | E9's tests want E9's file only; the other test files that need a `run.py` load it by its path | safe in separate processes |
| `analyse`, `bench`, `closure_pose` | D41, D51, D55, D58, E1 and others | D55's tests by bare name, D58's by path with D58 first | safe in separate processes |

- **The condition is one process per folder,** as section 6 has it. One `pytest` call over several `experiments/` folders could load the wrong `analyse`, `seq_tour` or `run`.
- D47 and D27 stay first in the path after the step 13 test. Later tests in `tests/` want no name that exists there. A new test that imports a bare `evaluate` or `common` would change that.
- **Smallest safeguard, if wanted (`PROPOSAL`):** in `evaluate_step4.py`, load the file next to it by its path instead of `import evaluate as E`. One place, no renaming. Not before the R1 score.
- **A similar weak point, harmless today:** `tests/test_d45_inject.py:44` (step 3) blocks new imports of MuJoCo from the moment pytest reads it until its last test ends. In a full run MuJoCo is
  already loaded by `test_d28_seq_tour_static.py`. In a selection without that file, later files such as `test_edge_profile.py` would fail. So run it alone.

## 9. `D52`: which folder is renamed

**`PROPOSAL`: `experiments/D52_g5_scored` becomes `experiments/D60_g5_scored`,** on `g5-plan-from-camera`, before step 14. `D52_receive_squaring` stays: it is on `main`, and a prepared G4 patch
(`A2_receiver_roll_match.patch`) and `option_test.sh` contain its path. `D44` to `D59` are all taken on `main` or a branch; no branch has a folder `D60`. (`D60` in
`docs/writeup/G1_G2_FACTCHECK_2026-11-28.md` is a row number.) Nothing was renamed.

**Must change: the path** (10 files; line numbers in the merged tree)

| File | Lines |
|---|---|
| `src/rubiknetic/g5_scoring/runner.py` | 4, **52, 61, 62** (lists of files whose hash is recorded, and the results folder) |
| `src/rubiknetic/g5_scoring/__init__.py`; `attempts.py` | 5, 8; 30 |
| in the renamed folder: `README.md` | 13, 91, 93, 94, 95, 96, 98, 119, 123 |
| `build_trials.py`; `g5_verdict.py`; `run_g5_scored.py` | 4, 5; 4, 5, 6; 4, 5, 7 |
| `test_d52_attempts_git_static.py` | 94, 95, 118, 125 |
| `experiments/D47_g5_perception/G5_OPEN_DECISIONS.md`; `G5_RECOMMENDATIONS_2026-12-22.md` | 14; 11 |

**Should change: the short name `D52` in text that is still in use**

| File | Lines |
|---|---|
| `src/rubiknetic/g5_scoring/__init__.py`; `placeholders.py` | 1; 1, 66, 68 |
| in the renamed folder: `README.md`; `conftest.py`, `d52_testkit.py`, `fake_executor.py` and the five `test_d52_*.py` | 1, 9; line 1 each |
| `experiments/D59_g5_closed_loop/`: `loop_runner.py`; `offline_run.py`; `README.md`; `DESIGN_W12_CLOSED_LOOP.md`; `DESIGN_REVISION_2.md` | 3; 12; 75; 12, 55; 18 |
| `experiments/D47_g5_perception/PHASE_5_G5_PREREGISTRATION_DRAFT_v2_1.md` | 18, 93, 262, 449, 525, 642, 646 |
| `experiments/D47_g5_perception/G5_RECOMMENDATIONS_2026-12-22_v2_1.md` | 36, 156 |
| `docs/G7_TECH_REPORT_DRAFT.md` (`g7-techreport-update`) | 1079 |

**Stays as history:** the reviews, `G5_STATUS_2026-12-20.md`, the pre-registration drafts v1 and v2, recommendations v2, the other lines of `G5_OPEN_DECISIONS.md` and
`G5_RECOMMENDATIONS_2026-12-22.md`, and `docs/STRANGER_TEST_2026-12-22.md`. One line in the renamed README, "until 2026-12 this folder was called `D52_g5_scored`", makes them readable.

**Take care:**
- `tests/test_g5_prereg_docs.py` checks citations by line number and skips the words "D52 README:" (line 132). Do not add or remove lines in the D47 files, and leave v1 as it is.
- File names `test_d52_*`, `d52_testkit` and the labels `d52-g5-…-v1` in `runner.py` and `trials.py` may stay. They clash with nothing.
- `g5-s2-harness` keeps the old name and is not merged separately any more. Two of the D47 files belong to `g5-perception-kickoff`: change them there or after step 14.
- Afterwards: `git grep -n D52_g5_scored` may find only history, and the tests of `D60_g5_scored` must pass.
