# The freeze of G4 after round 4, step by step

2026-12-30, fifth version. **PROPOSAL. The scored plans, the freeze, D-3 and the scored run are not approved (P-303).** Step 1 is done; steps 2 and 3 are prepared as real commits on the branch `g4-freeze-steps23`, not on `main`. **Bring it in with a real merge, no squash and no rebase:** the text's list of commits names its commit `f7d91315`. For steps 4 to 7: `RUN_CARD_PLANS_R4.md`, with every command. It takes the place of sections 1, 2.0, 2.3 and 5 of `../FREEZE_COMMIT_EDITS.md` (branch `g4-freeze-r3`), which still puts D-3 before the freeze and does not know the gap result. What is applied: `../APPLY_ORDER_R4.md`. Texts and numbers: `FILL_LIST_R4.md`. "U" = only the user can say yes. Everything runs in the foreground, one job at a time, **from step 4 on in one and the same folder** (the scene's checksum contains the folder's path, see `../../../D64_scored_plan_checks/results/dev28_gaps_2026-12-30.md`; step 10 would refuse a result of step 6 from another folder).

| # | Step | Must be true before going on |
|---|---|---|
| 1 | The user's answers: the six rules (P-300), the words and four more points (P-303). `Y7` to `Y11`, the text and the page have been read (`REVIEW_R4.md`, `REVIEW_TEXT_R4.md`) | done |
| 2 | On `main`: the merges and the tool patches (steps 1 and 2 of the order). Then **a commit of its own that empties the list of patches waiting for review and names the review** (command 1). Log row with the checksum of the gap programs; both measurements it needs are done (28 development plans, round 4's ten) | `gap_check.py pin` gives the checksum of the row; `apply_freeze_patches.sh --check --selfcheck-key PR4/s28173` says `check OK` and names nothing as `AWAITING` |
| 3 | `A1R4` to `A4` and `Y2`, one commit; the row's number goes into `GAP_PROGRAMS`. Then `B2R4` as a commit of its own, taken forward from step 5 (a test only) | its tests pass |
| 4 | **U** The 30 plans, first draws (runbook step 10, tag `k8-x568-sg10`). `INFERENCE`: 30 x 751 s, 6 hours with one process. Made in six pieces of five with `--note`, so that a break costs at most one piece (`RUN_CARD_PLANS_R4.md`; `compile_batch.py` writes its summary only at the end, and without `--note` the fill program refuses every plan). **Then commit plans and compile summaries at once** (command 2), so that no way back can delete them. No program asks for it here: `plan_table.py write --before-list` (step 5) also takes plans that are not committed; only with a trial list does it refuse them | the compiler's files do not change any more from here on |
| 5 | The first plan list, over every compiled plan: `plan_table.py write --before-list c1 --out experiments/D64_scored_plan_checks/results/scored_g4_first_list.json`. Step 10 needs exactly this file (`--gap-table`) | |
| 6 | `gap_check.py measure --table <first list> --out experiments/D64_scored_plan_checks/results/scored_g4_gaps.json` | exit 0. It refuses to write over an old result |
| 7 | `fill_scored_trials.py`. Exit 3: compile the named draws, commit them as in 4, rename the old list and gap result (`..._1`), **then 5 and 6 again for all plans**. Exit 4: **U**, gaps below 5 mm. "ASK THE USER": **U**. Exit 0: its output becomes `scored_trials.json`. **Commit first list, gap result and scored list** (command 3) | the three files are in a commit of their own, before any edit of the freeze |
| 8 | The text on its review branch, in a worktree of its own made from `main` after step 3. First commit there, `RB`: series S, `S1R4`, `SC1_02`, `FC1`, `FC4A`, `B1` to `B5R4` without `B2R4` (step 3 has it), `C1R4`, `E1R4`, and `Y3a`, `Y3b`, `Y3d`, `Y6` to `Y11`. Second commit: **`RW4A`, `RW7`, `RW8`** and `Y10_candidate_120_hours`. Then **`make_prereg_text.py make --state . --text <the draft> --words <page>`** writes the whole text over the frozen draft (command 5; the candidate stays as the patches leave it, a test reads its markers) and lists every open place; these are filled in as they become known, and the result is read until accepted. May begin before step 4 | only the two pre-registration files change after `RB`; no `⟦` left in the draft |
| 9 | On `main`, nothing committed yet: check A (command 4); the same patches as in `RB`, series S with `tools/apply_freeze_patches.sh --selfcheck-key PR4/s28173`; check B, which takes the text from the branch; then the fills in the code, `FROZEN = True`, the seed search (`seed_search.py` with `--own` for the plans, the compile summary, first list, gap result and scored list; **`--out` to a file outside the repository**, otherwise check C stops on it; it is committed with the log row of step 14), `git add` for each file by name | A and B say OK |
| 10 | **`plan_provenance.py --gap-table <first list> --out REPORT.json`: exit 0 is a condition of the freeze commit.** It compiles every plan again and measures every gap again, in today's scene with today's shapes; no other program compares those. About as long as steps 4 and 6 together. `REPORT.json` lies outside the repository until step 14 | `ok: true` |
| 11 | `fill_check.py --provenance REPORT.json`: exit 0. It refuses a report that is not in order, not complete or made for another list | |
| 12 | **`make_prereg_text.py final`** (command 6): the finished text is what the program makes, with something else only in the places of the marks, and no mark is left. Check C (command 4). **U** The freeze commit | exit 0; C says OK |
| 13 | **U, simulation, about 2 hours:** `indep_check.py` and the bitwise regression at the freeze commit. The text asks for both, because the robot's program has changed since they last ran (P-187 #14 a; §10 item 5), and the old runbook has them, this page did not until now. `freeze_tests.sh` with `G4_SELFCHECK_RESULTS=experiments/E9_scored_g4/pilot_r4/run/results`: six processes, 0 failed, 0 skipped | PASS |
| 14 | Log row with the freeze commit, with the reports of the seed search and of `plan_provenance.py`; push | |
| 15 | **U** D-3 (P-290), from a clone of its own. Its result changes no rule; **if one tour fails, the scored run does not start** (P-300, rule 5) | the recorder runs (`tools/scored_run_recorder.py`, in a second window, started by hand) |
| 16 | **U** The scored run: a question of its own. **First the recorder**, in a second window, by hand; it stays on until the last re-run. The launcher refuses every start and resume while it does not run (`Y8`), also after a power cut, which ends it too; before a re-run nothing asks for it. Without its file a kill for lack of memory is "not shown"; the second one ends the run. Before every resume and every further re-run one line in `scored_logs/INTERRUPTIONS.txt` (§7.3; the launcher prints how it begins) | the recorder's file grows |
| 17 | The re-runs (`selfcheck.py rerun ... --as-runner-worker`): every lost tour, then 33000 and 33001. **Commit records and logs**, because the second judge refuses files that are not committed. Then `verdict.py`: it asks the second judge itself. **Every report of the result states both numbers** of the two limits of the maker that are not kept: 120 instead of 116 degrees, 565 instead of 180 degrees per second (P-303 (2); no program writes them) | INCOMPLETE names what is still open |

## Commands

```bash
E9=experiments/E9_scored_g4; D28=experiments/D28_g4_planner/results; D64R=experiments/D64_scored_plan_checks/results
CAND=$E9/PREREG_REV3_CANDIDATE.md; DRAFT=experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md

# 1 (step 2): the review is patches/r4/REVIEW_R4.md; compare the four checksums there first
sed -i "s/^AWAITING_REVIEW_REAL='[^']*'/AWAITING_REVIEW_REAL=''/" tools/apply_freeze_patches.sh
git add tools/apply_freeze_patches.sh && git commit -m "04R4, 05R4, 06R4 and 09R4 released: read, see experiments/E9_scored_g4/patches/r4/REVIEW_R4.md (a model's reading)"

# 2 (step 4). If the commit failed: commit again, NEVER git reset (the plans are staged and would be deleted)
git add $D28/compiled/scored_g4 $D28/compile_scored_g4_k8x568sg10_*.json && git commit -m "G4: the 30 scored plans, first draws"

# 3 (step 7). The same holds
git add $D64R/scored_g4_first_list.json $D64R/scored_g4_first_list.md $D64R/scored_g4_gaps.json $E9/scored_trials.json && git commit -m "G4: scored list and gaps of its plans (before the freeze)"

# 4 (steps 9 and 12), one shell. RB: the first commit of the review branch; TEXT: that branch
RB=<commit>; TEXT=<branch>; FREEZE_ADD="$DRAFT"
# check A, before the first patch
RBP=$(git diff --name-only "$RB^" "$RB") && [ -n "$RBP" ] && git diff --quiet && git diff --cached --quiet && git diff --quiet "$RB^" HEAD -- $RBP $DRAFT &&
  git diff --quiet "$RB" "$TEXT" -- . ":(exclude)$CAND" ":(exclude)$DRAFT" && echo "A: OK"
# check B, after the last patch: only what RB has is staged, exactly so; then the text
EXTRA=$(git diff --cached --name-only -- . $(printf ' :(exclude)%s' $RBP $FREEZE_ADD)) && [ -z "$EXTRA" ] && git diff --quiet && git diff --cached --quiet "$RB" -- $RBP &&
  git checkout "$TEXT" -- $CAND $DRAFT && echo "B: OK"
# check C, right before the commit; echo "$EXTRA" names what does not belong there
EXTRA=$(git diff --cached --name-only -- . $(printf ' :(exclude)%s' $RBP $FREEZE_ADD)) && [ -z "$EXTRA" ] && git diff --quiet && echo "C: OK"
```
`FREEZE_ADD` is only the draft now: plans, compile summary, lists and gaps are committed before (steps 4 and 7). D-3's test needs no edit.

`FACT` (2026-12-30, git in a throwaway clone with the real patches and made-up plans): A, B and C pass on the way through; C stops on a change that is not staged and on a foreign file, and names it. After the undo below the plans, lists and gaps are there byte for byte, nothing else is changed, and check A passes again. In the state after command 3, before the freeze, the tests of runner, judge, scored list, fill program, seed search and `fill_check.py` pass (368).

```bash
# 5 (step 8), on the review branch, WSL; the draft is a frozen path, the page goes beside the patches
python -B experiments/E9_scored_g4/patches/r4/make_prereg_text.py make --again --state . --commits-to <main before step 3> --text "$DRAFT" --words experiments/E9_scored_g4/patches/r4/WORDS_FOR_THE_USER_R4.md
```
```bash
# 6 (step 12), WSL, after every place is filled in: exit 0, or it names where something else was changed
python -B experiments/E9_scored_g4/patches/r4/make_prereg_text.py final --state . --commits-to <the same commit as in 5> --text "$DRAFT" --words experiments/E9_scored_g4/patches/r4/WORDS_FOR_THE_USER_R4.md
```
The page is only read and compared: it is the record of what the user approved (P-303). `PREREG_TEXT_R4_DRAFT.md` is what it gives today; `test_prereg_text.py` (group 3 of `test_r4.sh`) makes it again and compares.

## If it breaks off

| When | What to do |
|---|---|
| **before command 2 or 3** | the new files lie there untracked. Never `git clean`. Go on at the step that failed |
| **command 2 or 3 stopped between `git add` and the commit** (a hook, a full disk, a closed window) | the files **are staged**. **Commit again, never reset:** `git reset --hard` would delete them all, the 30 plans included. `git log -1 --stat` must show them before anything else is done |
| **steps 9 to 12, before the freeze commit** | `git reset --hard HEAD`, then `git status --porcelain --untracked-files=no` must print nothing. This takes back every patch and edit; plans, lists and gaps stay, because they are committed. (**The version before this one had them staged with the freeze: the same command would have deleted all 30 plans.**) Then again from step 9. The compiled plans are the drawn plans; a second drawing would be a choice |
| **a plan, planner file, gap program or shape has changed** | rename first list, gap result and scored list (`git mv`, commit), then from step 5 for all plans |
| **the user stops for a gap below 5 mm** | the list is not used; plans, gaps and list are kept and reported with every later result (P-278, point 7). What follows is a new decision |
| **after the freeze commit** (tests fail, D-3 fails, an error is found) | the commit stays in the history; nothing is rewritten, no frozen file is repaired in passing. **Only a new freeze commit helps**, with a row that says what changed and why; the old one is named in the report. If the robot's program changes, round 4 no longer stands for it, and a new practice round comes first. The scored plans were known by then; the text must say so |
| **after the first scored start** | no repair at all: the run ends as the rules say |
