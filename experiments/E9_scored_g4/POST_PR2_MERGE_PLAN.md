# Post-PR2 merge plan and merge rehearsal (2026-12-19)

**Status: `PROPOSAL` (procedure and rehearsal record), not a decision.** Written on branch `g4-postpilot-prep`
(from `main` `da155ab`) while the round-2 pilot PR2 (seeds 28151-28160, launched from the main tree at `2276c24`)
was still running. Nothing in the main tree `C:\dev\Rubiknetic` was edited, nothing under `pilot_r2/run/` or
`pilot_r2/logs/` was read, and no MuJoCo model was built: every test process below ran with a scratch guard that makes
`MjModel.from_*`, `MjSpec.compile` and `mujoco.Renderer` raise (0 attempts were recorded). No merge into `main` was
made; the rehearsal ran on a throwaway local branch `merge-rehearsal` (never pushed, deleted afterwards). Labels as
`CLAUDE.md`: `FACT`, `INFERENCE`, `ASSUMPTION`, `PROPOSAL`.

## 1. Branches merged and their heads (`FACT`, 2026-12-19)

| # | Branch | Head merged | Files changed vs its merge base | Touches a gate's `FROZEN_PATHS`? |
|---|---|---|---|---|
| 1 | `g4-launcher-fix` | `b8f06ff` | 9 (`tools/run_logged.sh` + test, `pilot_r2/run_pilot.sh`, `fault_smoke_d3/*.sh`, READMEs, runbook) | no |
| 2 | `g4-freeze-prep` | `0f0258a` | 13 (E9 runner/criteria/verdict/scored list/provenance + 2 tests, rev3 docs) | **yes, 7 G4 files** (section 3) |
| 3 | `g4-pr2-report` | `ac8dc79` | 13 (`experiments/D36_pilot_report/*`, `fill_rev3_pilot.py` + test) | no |
| 4 | `g4-tour-gif` | `c37a1fc` | 2 (`experiments/D50_tour_gif/`) | no |
| 5 | `g4-d45-inject` | `0e96cd7` | 3 (`experiments/D45_drop_injection/`, `tests/test_d45_inject.py`) | no |
| 6 | `g6-offline-tools` | `434428a` | 17 (`experiments/D49_g6_offline/`, new package `src/rubiknetic/g6/`) | no |
| 7 | `g5-perception-kickoff` | `671d6ca` | 56 (`experiments/D47_g5_perception/`, new package `src/rubiknetic/perception/`, 3 test files) | no |

- `g4-pr2-report` `ac8dc79` and `g4-d45-inject` `0e96cd7` are commits made during this rehearsal (section 5); the
  first rehearsal pass used `7e694eb` and `7326092` with the same (conflict-free) result.
- `g5-perception-kickoff` moved from `ef32aa4` to `671d6ca` while this was written (another worker is active on it,
  and on `g6-offline-tools`): **at merge time, use the then-current heads and re-run sections 2-4.**
- The frozen-path column was computed by parsing every `*FROZEN_PATHS` list literal in the `experiments/**/run.py`
  files at the merged head (E4-E9; 132 entries; prefix match for directory entries) against
  `git diff --name-status g4-postpilot-prep merge-rehearsal`. No G1 (E7), G2 (E8) or older gate file changes; the new
  packages `src/rubiknetic/g6/` and `src/rubiknetic/perception/` are outside `src/rubiknetic/{__init__.py,
  cube_physics, cube_logic}`.

## 2. Rehearsal commands and conflicts (`FACT`)

Git Bash, worktree `C:\dev\Rubiknetic_wt_postpilot`:

```bash
git -C /c/dev/Rubiknetic_wt_postpilot checkout -b merge-rehearsal g4-postpilot-prep
for b in g4-launcher-fix g4-freeze-prep g4-pr2-report g4-tour-gif g4-d45-inject g6-offline-tools g5-perception-kickoff; do
  git -C /c/dev/Rubiknetic_wt_postpilot merge --no-ff --no-edit $b || break
done
```

- **Conflicts: none** in all seven merges (both passes). Two files changed on two branches and were auto-merged:
  `experiments/E9_scored_g4/pilot_r2/README.md` and `experiments/E9_scored_g4/fault_smoke_d3/README.md`
  (`g4-freeze-prep` edits only their headers/status notes; `g4-launcher-fix` edits the launcher sections). The merged
  text reads consistently (checked by reading both hunks).
- **Order independence (`FACT`):** the alternative order launcher-fix, pr2-report, freeze-prep, tour-gif, d45-inject,
  g6, g5 was simulated with `git merge-tree --write-tree` (no work tree touched): no conflict, and the final tree is
  identical to the rehearsal's.
- Then the P-200 (4) edit (section 4) was applied on top.

## 3. Frozen files changed by the merges and their class (P-199 (2))

P-199 (2): after a passing PR2 "only scoring, report and documentation changes may follow without a new pilot; any
change under the frozen controller paths voids the round-2 pilot". The controller paths are the list of
`docs/G4_POST_PILOT_RUNBOOK.md` step 7 / `tools/post_pilot_check.py` `CONTROLLER_PATHS` (seq_tour, D26 handoff /
signals / tour, two_arm, layout, the fresh_run closure, E8 `trials.py`, `src/rubiknetic/{__init__.py, cube_physics,
cube_logic}`).

| File (all from `g4-freeze-prep`) | What changes (`FACT`, diff read) | Class |
|---|---|---|
| `experiments/E9_scored_g4/verdict.py` | `--run-stopped compute_cap\|abandoned`; a NOT PASSED with missing records is final only after a stop (P-192 NR1 a; candidate D-4) | scoring (verdict) |
| `experiments/E9_scored_g4/criteria.py` | comment only (NR1 now "decided by P-192") | scoring (criteria), no code change |
| `experiments/E9_scored_g4/scored_list.py` | `SKELETON_CONFIG["min_free_mem_gb"]` None -> 2.0 (P-193; D-7) and docstrings | scoring (scored-list config) |
| `experiments/E9_scored_g4/run.py` | module docstring only (min_free_mem_gb wording) | runner, documentation only |
| `experiments/E9_scored_g4/plan_provenance.py` | module docstring only | freeze tool, documentation only |
| `tests/test_g4_verdict.py`, `tests/test_g4_scored_list.py` | tests of the two changes above | tests |

- **No controller path changes** (`FACT`). `INFERENCE`: none of the merges voids PR2 under P-199 (2), under either
  reading of O-9 (run.py and plan_provenance.py change only in docstrings, which are documentation).
- **But:** each merge that changes a `FROZEN_PATHS` file must wait until PR2 has **ended and been closed**: the PR2
  runner's resume check compares frozen files with the launch commit (`run.py` resume path), so if the D36 report
  says `INCOMPLETE` and the user chooses a manual resume (P-188 O-2), `g4-freeze-prep` must not be in `main` yet.
- **Stale after P-200 (`FACT`):** `scored_list.py`'s new comment says the re-derivation of `min_free_mem_gb` "is still
  open (P-199)". P-200 (2) decided it: value = max(2.0, 1.5 P) rounded up to 0.5 GB with P = max PR2 `peak_rss_mb`
  /1024. After PR2: if D36 `c_resources.memory_rule_candidates_gb.a` is 2.0 the value stands and only the comment
  needs updating; if it is larger, `SKELETON_CONFIG` changes (a scoring change, allowed) together with a
  DECISION_LOG row.

## 4. P-200 (4) `EXTRA_REST` edit (applied in the rehearsal; to apply with the `g4-pr2-report` merge)

`tools/freeze_groups.py` and its own test (`tests/test_freeze_groups.py` asserted the old one-element tuple, so it must
change in the same commit; neither file is in any `FROZEN_PATHS`). **Committed as a ready patch (2026-12-19, freeze
rehearsal M1):** `experiments/E9_scored_g4/patches/p200_4_extra_rest.patch` (`git apply --check` OK against `main` +
`g4-launcher-fix` + `g4-pr2-report`, and after all seven 9.6 merges; commands in 9.6 and in `tools/post_pr2.sh` merge1):

```diff
-EXTRA_REST = ("experiments/D36_pilot_report/test_report.py",)   # P-190: outside testpaths, run in REST
+EXTRA_REST = ("experiments/D36_pilot_report/test_report.py",   # P-190: outside testpaths, run in REST
+              "experiments/D36_pilot_report/test_pr2_report.py",   # P-200 (4): PR2-aware D36 report
+              "experiments/D36_pilot_report/test_pr2_progress.py",
+              "experiments/E9_scored_g4/test_fill_rev3_pilot.py")
```

and the docstring line "REST ... plus EXTRA_REST: the D36 pilot-report tests (P-190) and the PR2 report, PR2
progress and fill_rev3 tests (P-200 (4));". In `tests/test_freeze_groups.py::test_four_groups_partition_the_test_files`:

```diff
-    assert FG.EXTRA_REST == ("experiments/D36_pilot_report/test_report.py",) and gr["REST"][-1] == FG.EXTRA_REST[0]  # P-190
-    assert FG.EXTRA_REST[0] not in FG.outside_testpaths() and FG.outside_testpaths()      # the rest are listed only
+    assert FG.EXTRA_REST == ("experiments/D36_pilot_report/test_report.py",                   # P-190
+                             "experiments/D36_pilot_report/test_pr2_report.py",               # P-200 (4)
+                             "experiments/D36_pilot_report/test_pr2_progress.py",
+                             "experiments/E9_scored_g4/test_fill_rev3_pilot.py")
+    assert gr["REST"][-len(FG.EXTRA_REST):] == list(FG.EXTRA_REST)
+    assert not set(FG.EXTRA_REST) & set(FG.outside_testpaths()) and FG.outside_testpaths()  # the rest are listed only
```

`tools/freeze_groups.py list` (stdlib only, no MuJoCo) on the merged tree: exit 0, groups G1 1 / G2 1 / G3 6 /
REST 40 files, `unknown_env` {}, `partition_problems` []; REST ends with the four EXTRA_REST files.

## 5. Tests run on the merged tree (`FACT`)

WSL, `/home/fwdev/.venvs/rubiknetic/bin/python -B -m pytest -p no:cacheprovider -o addopts="" -q -rsfE`, one process
per row, `OMP_NUM_THREADS=1`, `PYTHONPATH=<scratch guard>:src`, and (rows marked g) `GIT_DIR=/mnt/c/Dev/Rubiknetic/.git/
worktrees/Rubiknetic_wt_postpilot GIT_WORK_TREE=/mnt/c/dev/Rubiknetic_wt_postpilot` because WSL git cannot follow the
Windows path in a Windows-made worktree's `.git` file (without it, every git-reading test errors or skips: first pass
29 errors in D36, 1 failure in verdict, 2 skips in D45, all `fatal: not a git repository`).

Final pass at merged head `215ba8d` (plus the section-4 edit, uncommitted), 2026-12-19, about 10 min in total:

| Row | Files | Result | git env |
|---|---|---|---|
| A | `tools/test_run_logged.py` | 11 passed | – |
| B | `tests/test_freeze_groups.py` (with the section-4 edit) | 9 passed | – |
| C | `experiments/D36_pilot_report/test_report.py`, `test_pr2_report.py`, `test_pr2_progress.py` | 75 passed, 5 skipped (environment) | g |
| D | `experiments/E9_scored_g4/test_fill_rev3_pilot.py` | 26 passed | – |
| E | `experiments/E9_scored_g4/fault_smoke_d3/test_fault_smoke_d3.py` (1 deselected, below) | 20 passed | – |
| F | `tests/test_g4_verdict.py`, `tests/test_g4_scored_list.py` | 85 passed | g |
| G | `tests/test_g4_criteria.py` | 356 passed (1 report-only warning: criteria on committed development records) | g |
| H | `tests/test_d45_inject.py` (at `0e96cd7`) | 124 passed | g |
| I | `tests/test_perception.py`, `test_perception_g5.py`, `test_perception_step6.py` | 87 passed | g |
| J | `experiments/D49_g6_offline/` (7 files) | 58 passed, 1 skipped (opt-in `RUBIKNETIC_SLOW`) | g |
| – | `tools/freeze_groups.py list` | exit 0 (section 4) | – |

Blocked model-building attempts recorded by the guard: **none**. At the first pass (heads `7e694eb`, `7326092`,
`ef32aa4`) row H had **1 failure** (`test_frozen_paths_clean_and_branch_touches_none`, finding 1), fixed in `0e96cd7`.

Not run (`FACT`), and why:
- every test that builds a MuJoCo scene or compiles plans: `tests/test_g4_plan_provenance.py` (recompiles; only a
  docstring of its subject changed), the G1/G2/G3 groups, `tests/test_scored_g4_runner.py` (spawns the runner),
  `tests/test_g4_selfcheck.py`; the full freeze run is `tools/freeze_tests.sh` at the freeze (runbook step 13);
- `freeze_groups.py collect` (imports every test module; it blocks model building, but it was not needed);
- `fault_smoke_d3/test_fault_smoke_d3.py::test_run_script_refuses_without_trials_and_bad_args` (deselected: it runs
  the real `run_smoke.sh`, which changes directory into the main tree).

Skips seen are environment-only (`FACT`): 4 D36 tests need the git-ignored robot MJCF (main tree only); 1 PR2-report
test needs the PR2 manifest (main tree only); 1 D49 test is opt-in `RUBIKNETIC_SLOW=1` (D49 is outside the freeze
run, P-190).

## 6. Findings that affect the post-PR2 sequence

1. **D45 test would have failed the freeze run (fixed, `0e96cd7`).** `tests/test_d45_inject.py::
   test_frozen_paths_clean_and_branch_touches_none` diffed the whole tree from `merge-base(HEAD, aea37cc)`; after
   `g4-freeze-prep` (7 frozen files) is merged, and after the freeze commit itself (`FROZEN = True` in `run.py`), it
   fails. Since it sits in `tests/`, it is in the freeze REST group ("0 failed"). Fixed on `g4-d45-inject`: it now
   checks only the non-merge commits since `aea37cc` that touch D45 files (124 passed on the branch and on the merged
   tree).
2. **`fault_smoke_d3/run_smoke.sh` will refuse D-3 after `g4-freeze-prep` is merged (blocker; user decision).** It
   refuses when *any* of the 82 `run.FROZEN_PATHS` differs from the PR2 launch commit (`2276c24`), not only the
   controller paths; `g4-freeze-prep` changes 7 of them. P-199 (3) wants D-3 "on the code to be frozen", which
   includes those changes. Options: (a) restrict the check to the controller paths (`tools/post_pilot_check.py`
   `CONTROLLER_PATHS`), the P-199 (2) condition; a launcher change, outside `FROZEN_PATHS`; (b) run D-3 before
   merging `g4-freeze-prep` (D-3 then runs the PR2 runner text, with only docstring differences in `run.py`);
   (c) merge and override by hand (not recommended). **`PROPOSAL`: (a)**, with its test, before D-3.
3. **The new G5/D45 tests join the G4 freeze run automatically.** `tests/test_d45_inject.py`,
   `tests/test_perception.py`, `tests/test_perception_g5.py`, `tests/test_perception_step6.py` are under `tests/`, so
   `freeze_groups` puts them in REST (P-190: "all tests" = `tests/` + EXTRA_REST). They are pure Python and passed;
   `test_d45_inject.py` skips two tests when git is unusable (fine in the main tree, where `.git` is a directory). A
   later G5 test that renders or skips would fail the G4 freeze run: `INFERENCE`, merge G5/G6 work after the G4 freeze
   or keep their tests free of skips and MuJoCo.
4. **`tools/test_run_logged.py` is not in any freeze group** (`tools/` is outside `testpaths` and outside
   `outside_testpaths()`'s `experiments/` scan). Like `tools/test_post_pilot_check.py` (runbook step 6), it runs only
   by hand. `PROPOSAL`: add it to the step-6 command list; no decision needed.
5. **The PR2 D36 report should run before `g4-freeze-prep` lands (`PROPOSAL`).** `report.py` section a imports
   `verdict`/`criteria` from the tree. `INFERENCE`: the `--run-stopped` change cannot alter a smoke verdict of a
   COMPLETE run (it only governs finality with missing records), but reporting at the PR2 code plus the report tools
   is the cleaner record. Hence the order in section 7.
6. `PR2_RUNBOOK.md` step 3 recommended a manual resume "with `tee`" (the hang pattern); changed to `run_logged` and
   the P-200 (1) pass rule noted (`ac8dc79`).

## 7. Proposed merge sequence after PR2 ends (`PROPOSAL`; the user approves the merge set)

Run in the main tree only after `start2 exit` is in `start2.log`, no runner/worker process is left, and
`logs/PILOT_DONE` exists. Steps 1-2 are the ones P-200 (4) requires before the report; 3-7 after the pilot is closed
(D36 `status.run_state.state` = `COMPLETE`) or abandoned.

```bash
cd /c/dev/Rubiknetic   # Git Bash; main tree; only after PR2 has ended
git status --short --untracked-files=no   # must print nothing (pilot_r2/run and logs are untracked; W1: ~6 min on this tree)
git merge --no-ff g4-launcher-fix              # 1. launcher fix + runbook (no frozen path)
git merge --no-ff g4-pr2-report                # 2. PR2-aware D36 report (no frozen path); then the EXTRA_REST commit:
#    apply section 4 to tools/freeze_groups.py and tests/test_freeze_groups.py; commit "P-200 (4): EXTRA_REST ..."
# --- D36 report pr2_pilot_final, P-200 pass rule, closure (decision brief template steps 2-5) ---
git merge --no-ff g4-freeze-prep               # 3. 7 G4 frozen files, scoring/docs only (section 3)
git merge --no-ff g4-d45-inject                # 4. D45 wrapper (not run until approved)
git merge --no-ff g4-tour-gif                  # 5. D50 GIF recorder
git merge --no-ff g6-offline-tools             # 6. current head; confirm with its worker first
git merge --no-ff g5-perception-kickoff        # 7. current head; confirm with its worker first
```

After each merge (WSL, main tree, the pure-Python subsets of section 5; in the main tree `.git` is a directory, so
no `GIT_DIR` workaround is needed; these files build no model, so no guard either):

```bash
cd /mnt/c/dev/Rubiknetic && export OMP_NUM_THREADS=1 && P=~/.venvs/rubiknetic/bin/python
$P -B tools/freeze_groups.py list > /tmp/fg.json; echo "list exit $?"        # 0: no partition problem, no unknown env
$P -B -m pytest -p no:cacheprovider -o addopts="" -q -rsfE tests/test_freeze_groups.py tools/test_run_logged.py
$P -B -m pytest -p no:cacheprovider -o addopts="" -q -rsfE experiments/D36_pilot_report/test_report.py \
    experiments/D36_pilot_report/test_pr2_report.py experiments/D36_pilot_report/test_pr2_progress.py
$P -B -m pytest -p no:cacheprovider -o addopts="" -q -rsfE experiments/E9_scored_g4/test_fill_rev3_pilot.py
$P -B -m pytest -p no:cacheprovider -o addopts="" -q -rsfE tests/test_g4_verdict.py tests/test_g4_scored_list.py tests/test_g4_criteria.py
$P -B -m pytest -p no:cacheprovider -o addopts="" -q -rsfE tests/test_d45_inject.py
$P -B -m pytest -p no:cacheprovider -o addopts="" -q -rsfE tests/test_perception.py tests/test_perception_g5.py tests/test_perception_step6.py
```

Zero-diff check after the merges (runbook step 7; P-193 (d): base = the PR2 launch commit):
`git --no-optional-locks diff --name-only 2276c24 HEAD -- <controller paths of runbook step 7>` must print nothing
(`INFERENCE` from section 3: it will).

## 8. Reproducing the rehearsal

Scratch files (not in the repository): the guard is a `sitecustomize.py` that wraps the `mujoco` import and replaces
the model-building entry points and `Renderer` with functions that raise and log; it is put first on `PYTHONPATH` so
child Python processes inherit it. The frozen-path check parses `*FROZEN_PATHS` assignments with `ast` from the
`run.py` files exported by `git show merge-rehearsal:<path>`. Both took seconds; total test wall time about 10 min.

---

## 9. Merge rehearsal 2 with the heads of 2026-12-19 (evening) (`FACT` unless labelled)

Re-run because sections 1-8 predate several commits (launcher-fix `bdb4ebc`..`2a7e8ae`, the readiness tools on this
branch, `g4-d45-inject` `d086e72`, `g4-tour-gif` `a8fc89c`, and the new branch `g7-repro-guide`). **Sections 1-8 are
kept as the record of rehearsal 1; where they differ, this section supersedes them.** Same rules: nothing in the main
tree edited, nothing under `pilot_r2/run/` or `pilot_r2/logs/` read, no MuJoCo model built (guard: 0 attempts), no
merge into `main`. Unlike rehearsal 1, it ran in a **throwaway clone** in the session scratchpad (not in a worktree),
deleted afterwards.

### 9.1 Heads merged

| # | Branch | Head | Files vs its merge base | `FROZEN_PATHS` files |
|---|---|---|---|---|
| 1 | `g4-launcher-fix` | `2a7e8ae` | 13 | none |
| 2 | `g4-postpilot-prep` | `f9b5987` (`2b390d4` + finding R2-1's fix) | 15 | none |
| 3 | `g4-pr2-report` | `ac8dc79` | 13 | none |
| 4 | `g4-freeze-prep` | `0f0258a` | 13 | 7 (section 9.4) |
| 5 | `g4-d45-inject` | `d086e72` | 6 | none |
| 6 | `g4-tour-gif` | `a8fc89c` | 3 | none |
| 7 | `g7-repro-guide` | `49fce2d` | 7 | none |
| later | `g6-offline-tools` | `601e3d8` | new folders `experiments/D49_g6_offline/`, `src/rubiknetic/g6/` | none |
| later | `g5-perception-kickoff` | `a0fad51` | new folders `experiments/D47_g5_perception/`, `src/rubiknetic/perception/` **and 6 `tests/test_perception*.py`** | none |

After the rehearsal, two new-file-only commits followed: `g4-postpilot-prep` `0c4e032` (`tools/post_pr2.sh` and
`tools/test_post_pr2.py`, 40 passed in the worktree) and `g7-repro-guide` `47f2054` (`docs/G7_TECH_REPORT_DRAFT.md`).
`INFERENCE`: neither touches a frozen path, a freeze-group file or an `experiments/**/test_*.py` file (tools/ and docs/
are not scanned by `freeze_groups`), so the results below stand; re-run 9.3 at merge time with the then-current heads.

Order: section 7's order with `g4-postpilot-prep` after the launcher fix and `g7-repro-guide` last, then the
section-4 `EXTRA_REST` edit as its own commit. The backlog's order (launcher-fix, postpilot-prep, pr2-report,
d45-inject, freeze-prep, tour-gif, g7) gives **the identical tree** (`3ac8640`, compared with `git rev-parse
HEAD^{tree}`), so the order among these seven does not matter for content.

### 9.2 Conflicts

**None** in the seven merges, and none when `g6-offline-tools` and `g5-perception-kickoff` are merged on top. The
only files changed by two branches are the two READMEs of rehearsal 1 (`pilot_r2/README.md`,
`fault_smoke_d3/README.md`; launcher-fix and freeze-prep), auto-merged as before.

### 9.3 Tests on the merged tree (WSL, guard on `PYTHONPATH`, `OMP_NUM_THREADS=1`, one process per row)

`.git` is a directory in the clone, so no `GIT_DIR` workaround was needed; `RUN_LOGGED_SH` was not set (the merged
`tools/run_logged.sh` is used). Peak RSS per row at most 244 MB (row K); the guard recorded 0 blocked model-building attempts in all rows.

| Row | Files | Result | exit |
|---|---|---|---|
| A | `tools/test_run_logged.py`, `tools/test_sim_import_graph.py`, `tools/test_post_pilot_check.py` | 32 passed | 0 |
| B | `tests/test_freeze_groups.py` (with the section-4 edit) | first pass 1 failed, 8 passed (finding R2-1); after `f9b5987`: **9 passed** | 1, then **0** |
| C | D36 `test_report.py`, `test_pr2_report.py`, `test_pr2_progress.py` | 75 passed, 5 skipped (environment: 4 need the git-ignored robot MJCF, 1 the PR2 manifest) | 0 |
| D | E9 `test_fill_rev3_pilot.py`, `test_fill_scored_trials.py`, `test_pr2_mem_threshold.py`, `test_run_scored.py`, `test_seed_search.py` | 118 passed (before and after `f9b5987`; `test_run_scored.py` runs, not skipped) | 0 |
| E | `fault_smoke_d3/test_fault_smoke_d3.py` (1 deselected: runs the real `run_smoke.sh`, which changes into the main tree) | 27 passed | 0 |
| F | `tests/test_g4_verdict.py`, `tests/test_g4_scored_list.py` | 85 passed | 0 |
| G | `tests/test_g4_criteria.py` | 356 passed, 1 report-only warning | 0 |
| H | `tests/test_d45_inject.py` | 127 passed | 0 |
| J | `experiments/G7_ablations/test_existing_evidence.py`, `tools/test_make_release_archive.py` | 29 passed | 0 |
| – | `tools/freeze_groups.py list` | first pass exit 1 (`unknown_env` RUN_LOGGED_SH); after `f9b5987`: **exit 0**, G1 1 / G2 1 / G3 6 / REST 37, `unknown_env` {}, `partition_problems` [], REST ends with the 4 EXTRA_REST files | 1, then **0** |

With `g6-offline-tools` and `g5-perception-kickoff` merged on top (rows on that tree):

| Row | Files | Result | exit |
|---|---|---|---|
| B3 | `tests/test_freeze_groups.py` | **1 failed**, 8 passed (finding R2-2) | 1 |
| I | 6 `tests/test_perception*.py` | 124 passed (pure Python: numpy and `rubiknetic.perception` only) | 0 |
| K | `experiments/D49_g6_offline/` | 167 passed, 1 skipped (opt-in `RUBIKNETIC_SLOW`) | 0 |
| – | `tools/freeze_groups.py list` | exit 1: G1 1 / G2 1 / G3 6 / REST 43 (the 6 perception files join REST), `unknown_env` = the 6 D49 names of R2-2, `partition_problems` [] | 1 |

Not run, as in section 5: every test that builds a scene or compiles (G1/G2/G3 groups, `test_g4_plan_provenance.py`,
`test_scored_g4_runner.py`, `test_g4_selfcheck.py`); the full freeze run is `tools/freeze_tests.sh` at the freeze.

### 9.4 Frozen files that differ from the PR2 launch commit `2276c24` after the merges

Method: union of every `*FROZEN_PATHS` list in `experiments/**/run.py` (E4-E9; 132 entries, 100 distinct; string
literals collected through list concatenation) against `git diff --name-only 2276c24 HEAD` (86 changed files; 244
with g6/g5); class from `tools/sim_import_graph.py` `audit()["frozen_classes"]` at the merged head
(`sim_import_graph.py` exit 0: 41 CONTROLLER_PATHS, every reachable frozen file on the list, 0 unclassified).

| File (all from `g4-freeze-prep`; all G4 `FROZEN_PATHS`) | Class (`sim_import_graph`) | Change |
|---|---|---|
| `experiments/E9_scored_g4/verdict.py` | scoring | `--run-stopped` (P-192 NR1 a) |
| `experiments/E9_scored_g4/criteria.py` | scoring | comment only |
| `experiments/E9_scored_g4/scored_list.py` | scoring | `min_free_mem_gb` 2.0 and docstrings |
| `experiments/E9_scored_g4/run.py` | **runner** | module docstring only (diff read: 8 lines of text) |
| `experiments/E9_scored_g4/plan_provenance.py` | compiler (section 3 called it a "freeze tool") | module docstring only |
| `tests/test_g4_verdict.py`, `tests/test_g4_scored_list.py` | tests-docs | tests of the two code changes |

- **Controller class: none.** The runbook step 7 zero-diff (`git diff --name-only 2276c24 HEAD -- <41 CONTROLLER_PATHS>`)
  is empty on the merged tree, with and without g6/g5. No E4-E8 (G1, G2 or older gate) frozen file differs.
- Same 7 files as rehearsal 1; the new commits since then (launcher-fix's D-3 option B and controller list, the
  readiness tools, D45 stage 0, D50 snippet, G7 tools) touch no frozen path.
- `INFERENCE` unchanged from section 3: the merges do not void PR2 under P-199 (2); `g4-freeze-prep` still waits until
  PR2 has ended and is closed (manual-resume comparison).

### 9.5 Findings of rehearsal 2

- **R2-1 (fixed on this branch, `f9b5987`).** `experiments/E9_scored_g4/test_run_scored.py` read
  `os.environ.get("RUN_LOGGED_SH")`. `tools/freeze_groups.py` `scan_env` scans every `experiments/**/test_*.py` for
  environment reads, and an unknown one fails `tests/test_freeze_groups.py::test_every_env_read_in_tests_is_known_and_every_gate_is_used`
  (a REST test, so the freeze run) and makes `freeze_groups.py list` exit 1. With `g4-launcher-fix` merged first the
  override is unnecessary; it was removed (the tests skip only if `tools/run_logged.sh` is absent). After the fix:
  row B 9 passed, `list` exit 0, row D unchanged.
- **R2-2 (open; `g6-offline-tools` is read-only for this worker).** The same check fails once `g6-offline-tools` is
  merged: its D49 tests read six environment variables (`PATH`, `PYTHONPATH`, `OMP_NUM_THREADS`, `S1_FAKE_ARGLOG`,
  `S1_FAKE_DRY_FAIL`, `S1_FAKE_RC`, in `test_d49_c13_probe.py` and `test_d49_s1_compile.py`) that are neither in
  `GATE_ENV` nor in `NON_GATE_ENV`. So g6 is new-folder-only in its files but **not** neutral for the G4 freeze tools.
  `PROPOSAL`, one of: (a) merge g6 after the G4 freeze (recommended; nothing in G4 needs it); (b) the g6 worker changes
  those tests (5 of the 6 reads sit inside a fake-`$P` script held as a string literal in `test_d49_s1_compile.py`,
  i.e. false positives of `scan_env`'s text scan; the values could reach the stand-in as arguments or a JSON file
  instead); (c) add them to
  `freeze_groups.NON_GATE_ENV` with a reason each (a freeze-tool change, outside `FROZEN_PATHS`, with its test).
- **R2-3 (`g5-perception-kickoff`).** Not new-folder-only: its 6 `tests/test_perception*.py` files join the G4 freeze
  REST group (finding 3 of section 6; 3 files more than at rehearsal 1). They passed (row I, 124, no skip, no MuJoCo). Recommendation unchanged: merge
  after the G4 freeze, or keep those tests free of skips and MuJoCo.
- **R2-4.** `g7-repro-guide` adds `tools/test_make_release_archive.py` and `experiments/G7_ablations/test_existing_evidence.py`;
  both are outside every freeze group (`tools/`; `experiments/` "listed only") and read no environment variable, so
  they do not affect the freeze run. Its merge can come any time after merge 2 (no frozen path).
- Section 6 finding 2 (D-3 `run_smoke.sh`) is now addressed on `g4-launcher-fix` by option B (`bdb4ebc`, controller
  list corrected to 41 entries in `2a7e8ae`); option A or B is a user decision (fault_smoke_d3 README). Under option
  A, `bdb4ebc` is reverted on `main` and D-3 runs before `g4-freeze-prep` is merged.

### 9.6 Updated merge sequence (`PROPOSAL`; replaces section 7's list; the user approves the merge set)

Unchanged conditions: PR2 ended (`start2 exit` in `start2.log`, no runner/worker process, `logs/PILOT_DONE`).
`tools/post_pr2.sh` (this branch) walks these steps with STOP points.

```bash
cd /c/dev/Rubiknetic   # Git Bash; main tree; only after PR2 has ended
git status --short --untracked-files=no   # must print nothing (pilot_r2/run and logs are untracked; W1: ~6 min on this tree)
git merge --no-ff g4-launcher-fix              # 1. launcher fix, D-3 option B, controller list (no frozen path)
git merge --no-ff g4-pr2-report                # 2. PR2-aware D36 report; then the section-4 EXTRA_REST commit:
git show g4-postpilot-prep:experiments/E9_scored_g4/patches/p200_4_extra_rest.patch | git apply --check
git show g4-postpilot-prep:experiments/E9_scored_g4/patches/p200_4_extra_rest.patch | git apply --index
git commit -m "P-200 (4): EXTRA_REST adds the PR2 report, PR2 progress and fill_rev3 tests"
git merge --no-ff g7-repro-guide               # 2b. (moved here from step 7, section 9.8) verify_g4.py for the rejudge step
# --- D36 report pr2_pilot_final, independent re-judge (9.8), P-200 (1) reading, PR2 closure; D-3 option B (P-201 (1)) ---
git merge --no-ff g4-freeze-prep               # 3. 7 G4 frozen files (scoring 3, runner docstring 1, compiler docstring 1, tests 2)
git merge --no-ff g4-d45-inject                # 4. D45 wrapper and stage-0 launcher (not run until approved)
git merge --no-ff g4-tour-gif                  # 5. D50 GIF recorder
git merge --no-ff g4-postpilot-prep            # 6. readiness tools, post_pr2.sh, this plan (may also go before step 3)
# (step 7, g7-repro-guide, is now step 2b)
# later, after the G4 freeze (R2-2, R2-3), each after asking its worker:  g6-offline-tools, g5-perception-kickoff
```

After each merge, the pure checks of section 7 plus the new tests (WSL, main tree; `.git` is a directory there):

```bash
cd /mnt/c/dev/Rubiknetic && export OMP_NUM_THREADS=1 && P=~/.venvs/rubiknetic/bin/python
$P -B tools/freeze_groups.py list > /tmp/fg.json; echo "list exit $?"            # 0
$P -B -m pytest -p no:cacheprovider -o addopts="" -q -rsfE tests/test_freeze_groups.py tools/test_run_logged.py \
    tools/test_sim_import_graph.py tools/test_post_pilot_check.py tools/test_post_pr2.py
$P -B -m pytest -p no:cacheprovider -o addopts="" -q -rsfE experiments/D36_pilot_report/test_report.py \
    experiments/D36_pilot_report/test_pr2_report.py experiments/D36_pilot_report/test_pr2_progress.py
$P -B -m pytest -p no:cacheprovider -o addopts="" -q -rsfE experiments/E9_scored_g4/test_fill_rev3_pilot.py \
    experiments/E9_scored_g4/test_fill_scored_trials.py experiments/E9_scored_g4/test_pr2_mem_threshold.py \
    experiments/E9_scored_g4/test_run_scored.py experiments/E9_scored_g4/test_seed_search.py
$P -B -m pytest -p no:cacheprovider -o addopts="" -q -rsfE tests/test_g4_verdict.py tests/test_g4_scored_list.py tests/test_g4_criteria.py
$P -B -m pytest -p no:cacheprovider -o addopts="" -q -rsfE tests/test_d45_inject.py
$P -B -m pytest -p no:cacheprovider -o addopts="" -q -rsfE experiments/G7_ablations/test_existing_evidence.py tools/test_make_release_archive.py \
    tests/test_verify_g3.py tests/test_verify_g4.py                                # after step 2b (9.8); REST group
$P -B tools/sim_import_graph.py; echo "sim_import_graph exit $?"                  # 0
git --no-optional-locks diff --name-only 2276c24 HEAD -- $($P -B -c "import ast
for n in ast.parse(open('tools/post_pilot_check.py').read()).body:
    if isinstance(n, ast.Assign) and any(getattr(t, 'id', None) == 'CONTROLLER_PATHS' for t in n.targets):
        print(' '.join(ast.literal_eval(n.value)))")                                  # must print nothing
```

### 9.7 Exact rehearsal commands (reproducible; Git Bash, then WSL)

```bash
S=<scratchpad>; git clone -q --no-checkout /c/dev/Rubiknetic $S/mr && cd $S/mr
git remote set-url --push origin DISABLED                      # the clone can never push
git checkout -q -b merge-rehearsal2 origin/main                # da155ab
for b in g4-launcher-fix g4-postpilot-prep g4-pr2-report g4-freeze-prep g4-d45-inject g4-tour-gif g7-repro-guide; do
  git merge -q --no-ff --no-edit origin/$b || break
done
# section-4 EXTRA_REST edit applied by a small script, committed in the clone only
git merge-tree --write-tree HEAD origin/g6-offline-tools; git merge-tree --write-tree HEAD origin/g5-perception-kickoff
# order check: same merges in the backlog order on another branch, compare `git rev-parse HEAD^{tree}`
# tests: the rows of 9.3, PYTHONPATH=<guard dir>:src (the section-8 guard), one pytest process per row
# frozen files: ast over experiments/**/run.py *FROZEN_PATHS, git diff --name-only 2276c24 HEAD, sim_import_graph.audit()
rm -rf $S/mr                                                    # deleted after the rehearsal
```

### 9.8 Independent re-judge in the post-PR2 flow: `g7-repro-guide` moves into merge 1 (2026-12-19, late)

`PROPOSAL` (the user approves the merge set; P-201 (3) and P-202 (1) approve merging the G4/G7 branches in the
P-201 (3) order). `tools/post_pr2.sh` has a new step **`rejudge` (template A3b)** between the D36 report and the P-200
(1) reading. It needs `tools/verify_g4.py`, `tools/g4_criteria_dump.py` and `tools/verify_g1.py`, which exist only on
`g7-repro-guide` (head `58a70de`). So `g7-repro-guide` is merged in **merge 1**, right after the `EXTRA_REST` commit
(step 2b in 9.6), instead of last in merge 2.

What the step does (`FACT`, `tools/post_pr2.sh`): `g4_criteria_dump.py --results <PR2 results>` (criteria.py per tour,
its own process; stdout to a temporary file outside the repository), then `verify_g4.py --results <PR2 results>
--trials pilot_r2/trials.json --compare <dump> --skip-git-check --full` (write guard over the repository and the
results folder; no-write check of the results folder; no import from `experiments/E9_scored_g4`). It compares per
tour (a) verify_g4 with criteria.py on pass, reason, first failing criterion and the criterion-id set (verify_g4's own
comparison) and (b) criteria.py's pass with the D36 report's `a_verdict_criteria.per_trial[*].pass_` (the P-200 (1)
input). It writes three new files beside the report (`<name>_criteria_dump.json`, `<name>_rejudge.txt`,
`<name>_rejudge.json`, never overwritten; a partial set is refused) and **STOPs** (exit 10) on any disagreement, an
INVALID cause found by verify_g4, a missing input or a tool error. It never resolves a disagreement and never changes
the P-200 (1) reading; its status (AGREE / DISAGREE / NOT_COMPARED / NOT RUN) is recorded in `<name>_p200_check.json`
as `independent_rejudge` and printed in the p200 STOP. Without `tools/verify_g4.py` it refuses (exit 2) with a message
naming `g7-repro-guide`, this section, and `--from p200` as the user's alternative ("independent re-judge: not run").
`--skip-git-check` because the PR2 records are uncommitted until the commit STOP (the git check would fail on them).

Checks for the move (`FACT`, 2026-12-19, throwaway clone of this repository, push disabled, deleted afterwards;
`main` `085334c` + `g4-launcher-fix` `f8510f7` + `g4-pr2-report` `3399496` + the `EXTRA_REST` patch +
`g7-repro-guide` `58a70de`, then `g4-freeze-prep` `0f0258a`, `g4-d45-inject`, `g4-tour-gif`, `g4-postpilot-prep`
`797337d` with this change's two files copied in):
- every merge clean (two README auto-merges at `g4-freeze-prep`, as before);
- `g7-repro-guide` changes no path in `run.py` `FROZEN_PATHS` and no controller path (its diff: `docs/`, `tools/`,
  `experiments/G7_ablations/`, two new `tests/test_verify_g*.py`), so merging it before the report cannot affect a
  manual PR2 resume (unlike `g4-freeze-prep`);
- `freeze_groups.py list` exit 0, groups G1 1 / G2 1 / G3 6 / REST 39, no unknown environment read, no partition
  problem; `tests/test_freeze_groups.py` 9 passed (exit 0);
- **correction to R2-4:** `g7-repro-guide` now also adds `tests/test_verify_g3.py` and `tests/test_verify_g4.py`,
  and both **join the G4 freeze REST group** (R2-4 predates them). They are pure Python (records only, no MuJoCo) and
  passed on the merged tree: 82 passed, no skip (exit 0). `test_verify_g4.py` skips its D10 tests if the D10 records
  are absent; they are committed, so no skip in the main tree;
- `tools/test_post_pr2.py` 61 passed (exit 0), including `test_rejudge_with_the_real_tools_on_the_d10_records`: the
  real `verify_g4.py` and `g4_criteria_dump.py` on a synthetic repository holding the committed D10 records as the
  "PR2" folder and the committed `d10_pilot_final.json` as the report: status AGREE, 6 tours, 2 pass (s28145,
  s28146), verify_g4 exit 0, and the two report-only lines (frozen paths 52 vs 82; absent git-ignored artifacts) kept
  in `report_only`. On this branch alone that test skips (60 passed, 1 skipped).

`INFERENCE`: for the PR2 records the two judges should agree, because criteria.py is byte-identical at `2276c24`,
`main` and `g4-freeze-prep` apart from comments (`git diff` 2276c24..main empty; main..g4-freeze-prep comment lines
only) and verify_g4 agreed 6/6 on D10 and on the 14 committed fault-development records (REPRODUCE.md 6.4). Its
limits (no P4 per-sample carry-loss decision, no I1 witness decision, reported-only carry values) are printed in
`<name>_rejudge.txt`; a P4 or I1 fire in PR2 would be judged by criteria.py alone on those points.
If the reason mapping of `docs/G4_REASON_MAPPING_PROPOSAL.md` is applied to criteria.py at the freeze, verify_g4's
reason rule must change with it (that document's part C), or the comparison reports a reason disagreement (`FACT`,
clone, D10: 2 of 6 agree without part C, 6 of 6 with it). The PR2 re-judge itself is unaffected (both judges
unpatched before the freeze). `INFERENCE`: until part B, criteria.py orders ids within a section by the record's
list order and verify_g4 by the §5.x text order; a PR2 tour failing two ids of one section could therefore stop A3b
with a "first failing criterion" DISAGREE and the same id set (a known difference, not a judging error; the user
decides).
