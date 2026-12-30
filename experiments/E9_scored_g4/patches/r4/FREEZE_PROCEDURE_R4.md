# The freeze of G4 after round 4, step by step

2026-12-30. **PROPOSAL. Not approved; nothing of it has been done.** It takes the place of sections 1, 2.0, 2.3 and 5 of `FREEZE_COMMIT_EDITS.md` (branch `g4-freeze-r3`), which still puts D-3 before the freeze and does not know the gap result. What is applied: `../APPLY_ORDER_R4.md`. Texts and numbers: `FILL_LIST_R4.md`. "U" = only the user can say yes. Everything runs in the foreground, one job at a time.

| # | Step | Must be true before going on |
|---|---|---|
| 1 | The user's answers (questions 1 to 6 of `../../FREEZE_READINESS_R4.md`), each with its log row; second reader done | every patch that waits has its row, or is left out and `apply_r4.sh` was tried without it |
| 2 | On `main`: the merges, the tool patches, the gap programs. All 28 development plans and round 4's ten measured again: with `--no-aim` every value as before, then with the angles. Log row with the checksum of the programs | `gap_check.py pin` gives the checksum of the row |
| 3 | `A1R4` to `A4` (and `Y2`, if yes), one commit; the row's number goes into `GAP_PROGRAMS` | its tests pass |
| 4 | **U** The 30 plans, first draws (runbook step 10, tag `k8-x568-sg10`). `INFERENCE`: 30 x 751 s, 6 hours with one process | the compiler's files do not change any more from here on |
| 5 | **The first plan list**, over every compiled plan: `plan_table.py write --before-list c1 --out FIRST_LIST.json`. **Keep this file**, as `experiments/D64_scored_plan_checks/results/scored_g4_first_list.json`: step 10 needs exactly it (`--gap-table`) | |
| 6 | `gap_check.py measure --table FIRST_LIST.json --out .../results/scored_g4_gaps.json` | exit 0. It refuses to write over an old result |
| 7 | `fill_scored_trials.py`. Exit 3: compile the named draws, put the old gap result and list aside, **then 5 and 6 again for all plans**. Exit 4: **U**, gaps below 5 mm. "ASK THE USER": **U** | exit 0; its output becomes `scored_trials.json` |
| 8 | The text on its review branch (own worktree, with series S on it), read until accepted | no `⟦` left in the draft |
| 9 | On `main`, nothing committed yet: series S with `tools/apply_freeze_patches.sh --selfcheck-key PR4/s28173`, `S1R4`, `SC1_02`, `FC1`, `FC4A` (if yes), `B1` to `B5R4`, `C1R4`, `E1R4`, `Y3a`, `Y3b`, `Y3d`, `Y6` (if yes); the two files of the text; every fill; `FROZEN = True`; seed search recorded | `git diff --quiet` (nothing unstaged) |
| 10 | **`plan_provenance.py --gap-table FIRST_LIST.json --out REPORT.json`: exit 0 is a condition of the freeze commit.** It compiles every plan again and measures every gap again, in today's scene with today's shapes; no other program compares those. About as long as steps 4 and 6 together | `ok: true` |
| 11 | `fill_check.py --provenance REPORT.json`: exit 0. It refuses a report that is not in order, not complete or made for another list | |
| 12 | **U** The freeze commit. Staged may be only what the patches touch and `FREEZE_ADD` below | `EXTRA` is empty |
| 13 | `freeze_tests.sh` with `G4_SELFCHECK_RESULTS=experiments/E9_scored_g4/pilot_r4/run/results`: six processes, 0 failed, 0 skipped | PASS |
| 14 | Log row with the freeze commit; push | |
| 15 | **U** D-3 (P-290), from a clone of its own. Its result changes no rule | |
| 16 | **U** The scored run: a question of its own | |

```bash
FREEZE_ADD="experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md experiments/E9_scored_g4/scored_trials.json
  experiments/D64_scored_plan_checks/results/scored_g4_gaps.json experiments/D64_scored_plan_checks/results/scored_g4_first_list.json experiments/D64_scored_plan_checks/results/scored_g4_first_list.md
  experiments/D28_g4_planner/results/compiled/scored_g4 experiments/D28_g4_planner/results/compile_scored_g4_k8x568sg10.json"
```
New against the old list: the gap result (a frozen path; without it no scored start is possible) and the first plan list. Left out: the D-3 test (P16 is gone).

## If it breaks off

`FACT` (tried with git in an empty folder): `git reset --hard HEAD` **deletes** new files that were already staged, and **leaves** new files that were not. Both can hurt: a staged gap result is lost, an unstaged one stays and `measure` then refuses to start.

| When | What to do |
|---|---|
| **before the freeze commit** | 1. copy `scored_trials.json`, `scored_g4_gaps.json`, the first list and the report to a dated folder outside the repository. 2. `git reset --hard HEAD`; `git status --porcelain` shows what is left. 3. move the left-over files of `FREEZE_ADD` into the same folder, by name; never `git clean`. The compiled plans stay where they are: they are the drawn plans, and a second drawing would be a choice. 4. go on at the step that failed. If plan, planner file, gap program or shape has changed: from step 5 for all plans |
| **the user stops for a gap below 5 mm** | the list is not used; plans, gaps and list are kept and reported with every later result (P-278, point 7). What follows is a new decision |
| **after the freeze commit** (tests fail, D-3 fails, an error is found) | the commit stays in the history; nothing is rewritten, no frozen file is repaired in passing. **Only a new freeze commit helps**, with a row that says what changed and why; the old one is named in the report. If the robot's program changes, round 4 no longer stands for it, and a new practice round comes first. The scored plans were known by then; the text must say so |
| **after the first scored start** | no repair at all: the run ends as the rules say |
