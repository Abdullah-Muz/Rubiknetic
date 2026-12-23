# Merge rehearsal of 2026-12-23: order, commands, conflicts, checks

**`PROPOSAL` for the order; nothing was merged.** Written while PR3 ran. `main` = `49cac47f`. The rehearsal used `git merge-tree --write-tree` and `git commit-tree` only:
no checkout, no branch, no tag. **No test was run on a merged tree.** Row texts and questions: `docs/ROWS_AFTER_PR3_G5_G6_G7.md`.

## 1. Result

- **No conflict in any step,** in the order for a PASS and in the order for a FAIL (`FACT`).
- **Three repairs are needed before a merge** (section 4): the G5 tests that switch MuJoCo off for the whole test run, the open placeholders of the tech report, and `NOTICE` for
  the G5 images. The folder number `D52` is used twice.
- **The list of eight branches is not complete.** After a PASS the runbook also merges `g4-freeze-prep`, `g4-d45-inject`, `g4-tour-gif` and `g4-postpilot-prep` before `g4-freeze-r3`.
  The first three are not contained in `g4-freeze-r3`, and git gives no warning if they are forgotten: the patches T1 to T3 apply without them too.
- The rehearsal holds for the commits below. `main` first gets the PR3 records and rows, and `g4-post-pr3-plan` the readings. **Repeat section 3's check just before each merge.**

## 2. Order

Fixed by the runbook (`docs/G4_AFTER_PR3_RUNBOOK.md` on `g4-post-pr3-plan`, sections 1.1 and 2.2) and P-201 (3): the G4 order, `g7-techreport-update` last in merge 2, G5 and
G6 only after the G4 freeze. The rest is my proposal.

**After a PR3 PASS**

| Step | Branch | Commit | When | Conflicts | Files |
|---|---|---|---|---|---|
| 1 | `g4-post-pr3-plan` | `5c0dcaeb` | merge 2, after the PR3 records, the row and the readings are committed | 0 | 48 new, 7 changed |
| 2 | `g4-freeze-prep` | `0f0258a4` | merge 2 | 0 | 3 new, 10 changed |
| 3 | `g4-d45-inject` | `d086e72f` | merge 2 | 0 | 5 new, 1 changed |
| 4 | `g4-tour-gif` | `e67d2a63` | merge 2 | 0 | 4 new |
| 5 | `g4-postpilot-prep` | `3c04385f` | merge 2 | 0 | 37 new, 1 changed |
| 6 | `g4-freeze-r3` | `e01518be` | merge 2 | 0 | 32 new, 1 changed |
| 7 | patches T1, T2, T3, SC1_01, then E4A with E7A | – | own commits, as the runbook says | all six apply | – |
| 8 | `g7-techreport-update` | `105500ce` | end of merge 2, **after repair R2** | 0 | 3 new, 1 changed |
| – | D-3, D45 stage 0, freeze | – | runbook P3 to P13 | not rehearsed | – |
| 9 | `g7-repro-guide` | `66ea5340` | after the freeze | 0 | 13 new, 1 changed |
| 10 | `g7-stranger-test` | `60554223` | after the freeze | 0 | 5 new, 3 changed |
| 11 | `g6-offline-tools` | `04c43d5c` | after the freeze | 0 | 204 new |
| 12 | `g6-scaling-bench` (not in the list; optional) | `310604b7` | after the freeze | 0 | 9 new |
| 13 | `g5-perception-kickoff` | `fb1be198` | after the freeze, **after R1 and R3** | 0 | 313 new |
| 14 | `g5-plan-from-camera` | `491d7e07` | right after step 13, with R4 | 0 | 94 new, 1 changed |

- `g7-stranger-test` contains `g7-repro-guide`; `g5-plan-from-camera` contains `g5-s2-harness` and `g5-s3-motion`; `g6-offline-tools` contains `g6-s1-tools`; `g4-freeze-r3`
  contains `g4-postpilot-prep`. Those need no merge of their own (steps 5 and 9 are kept for a readable history).
- The given eight alone, in the order of the request, also merge without conflict.
- **Never:** `g4-optionA-dev`, `paper-draft3`, `privacy-username-redaction`.

**After a PR3 FAIL or an abandoned run.** The runbook stops: no merge 2, no freeze, and the next step is the user's scope decision. `g4-freeze-r3` and steps 2 to 7 are not merged.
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

**The one conflict to expect later** (`FACT`, tried): `README.md`, if the PR3 status is written into the table row of question 5 (line 42) before step 10. Edits of line 9 and
of the "Next" paragraph (lines 208 to 212) merge cleanly. *Resolution:* keep the newer status on `main` and take the stranger branch's other changes of that row.

## 4. Repairs before a merge

| Id | Finding | Before | Proposed repair |
|---|---|---|---|
| **R1** | **The G5 tests switch MuJoCo off for the whole test run.** `FACT`: `step19_rigs.py:9`, `step20_score_r1.py:13`, `step20_trial_check.py:12` and `step20_made_up.py:12` set `sys.modules["mujoco"] = None` when they are imported, and four files in `tests/` import them (`test_perception_step19_native`, `_step19_rigs`, `_step20_r1`, `_step20_review`; the last also does it itself). pytest imports all files first. `INFERENCE`: in one process `tests/test_scored_m4.py`, which is imported later, fails at `import mujoco`, and so do tests that import it while running. That hits the CI job and the freeze group REST. The opposite also breaks: `test_perception_step18_render_plan.py:163` wants MuJoCo not loaded | step 13; the line 163 case also hits step 14 | Give the G5 tests their own process: move them out of `tests/` (as G6 does), or leave them out of the main CI step and the REST group and run them on their own. **Not between the first R1 picture and the R1 score,** because R1 records the state of the code |
| **R2** | **`g7-techreport-update` holds unfilled `⟦PR3: …⟧` places.** One also names `pr3_readings.json` (line 943); the tool writes `pr3_pilot_final_readings.json` | step 8 | Fill them on the branch from the committed PR3 report, correct the name, then merge |
| **R3** | **`NOTICE` does not name the 26 images** in `experiments/D47_g5_perception/png/`. The one opened shows the UFACTORY arms and grippers | step 13 | Add the path to the BSD-3-Clause entry, on the G5 branch |
| **R4** | **Two folders `D52`:** `D52_receive_squaring` on `main`, `D52_g5_scored` in step 14. `D50` doubles as well (`D50_verify_g4`, `D50_tour_gif`), but is cited in the G4 tools | step 14 | Rename to `D60_g5_scored` on the branch, with the 8 files there and the 2 in D47 that name it. Leave `D50` |
| **R5** | **A computer name** (`DESKTOP-…`) stands in `experiments/D49_g6_offline/results/solver_lengths_2026-12-19.json`. The branch is already public, and one file on `main` has it too | step 11, optional | Belongs to the postponed privacy work. Decide there |

## 5. Checks per branch (`FACT`)

| Check | Result |
|---|---|
| **Files under a signed-off gate's frozen paths, G2** (26 entries) | none |
| **G1** (E7's list with the lists it builds on, plus `src`, `pyproject.toml`, `uv.lock` from `scored.py`) | E7's own entries: none. Under `src`: new files only, 11 in `g6` (step 11), 14 in `perception` (13), 21 in `g5_motion` and `g5_scoring` (14). `verify_g1.py` will list them; by the stranger test its verdict does not depend on them |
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
| 9 | `T tools/test_build_artifact_bundle.py` |
| 11 | `T` on the test files of `experiments/D49_g6_offline` and `experiments/D53_g6_s1_tools`, **file by file**, as their author ran them. `test_d49_review_v31_code.py` only on a quiet machine: it crashes processes on purpose |
| 12 | `T experiments/D55_scaling_bench/tests` |
| 13 | each `tests/test_perception_*.py` and `tests/test_g5_prereg_docs.py` with `T`, but `test_perception_real_pose.py` with `M`. **Then the full CI command once: it shows whether R1 is repaired** |
| 14 | `T` on the folders `D60_g5_scored`, `D54_g5_s3_motion/tests` and `D59_g5_closed_loop`, one process each. `test_d59_loop.py` needs one complete run (113 tests); the reviewer of D59 did not run it |

`step18_run.sh` names the G5 worktree. After step 13 it still tests the worktree, not `main`. CI stops after 20 minutes; whether the G5 tests fit in is unknown.

## 7. Not checked

- Any test on a merged tree, and CI. Finding R1 comes from reading the code, not from a run.
- The freeze commit, series S and the FC and RW patches (the runbook has its own rehearsal).
- PR3's records; `pilot_r3/run/` and `pilot_r3/logs/` were neither opened nor listed.
- 25 of the 26 G5 images; the contents of the 48 D47 logs beyond a search for names, addresses and paths.
- Whether texts on the G5, G6 and G7 branches still fit once PR3's result is known.
