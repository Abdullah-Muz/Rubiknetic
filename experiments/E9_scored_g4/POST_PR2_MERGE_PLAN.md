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
change in the same commit; neither file is in any `FROZEN_PATHS`):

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
git status --short     # must be empty apart from pilot_r2/run and logs (untracked)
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
