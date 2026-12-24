# G4 freeze: the ordered edit list outside the patch series (`PROPOSAL`; review R2-R4 and (c))

Prepared 2026-12-22 on `g4-freeze-r3` from `REVIEW_01R_INDEPENDENT.md` (APPROVE WITH CHANGES). Under P-214 (standing
approval, main `docs/DECISION_LOG.md`) the reviewer's recommended changes are approved. Rows used: P-210 (2), (3);
P-211 (e); P-212 (5), (6); P-201 (3); P-206. Labels: `FACT`, `INFERENCE`, `PROPOSAL`. Nothing here is applied: no
patch file is edited, the series is applied to no real branch, and no DECISION_LOG row is written here.

**Where the line numbers come from (`FACT`, 2026-12-22).** They were read in a throwaway WSL clone, deleted
afterwards. Its base is `g4-freeze-r3` `22794bc` (main `da5b4ab` merged), with merge 2 simulated (`g4-freeze-prep`
`0f0258a`, `g4-d45-inject` `d086e72`, `g4-tour-gif` `e67d2a6`, `g4-postpilot-prep` `3c04385`), then T1 R3, T2 R3B and
T3 P206, each committed. That gives the series base `d6c3534`. The series S was then applied with
`apply_freeze_patches.sh --selfcheck-key PR3/s28163` (exit 0; 15 files, +971/-112), giving `dce3ff7`. "Post-series"
means `dce3ff7`. If `main` moves before the freeze, find each edit by its quoted old text; the line numbers are guides
only.

## 1. Order of the commits these edits go into

| Commit | When | Edits here |
|---|---|---|
| M2 | after a PR3 PASS: merge 2 + T1-T3 (`APPLY_ORDER_VARIANT_B.md`) | **R4** (section 4) |
| SC1a | with M2, after T3, own commit (moved 2026-12-22; `APPLY_ORDER_VARIANT_B.md` row SC1a; needs a row) | `SC1_01` (section 2.5) |
| E | before the scored compile (runbook step 10), at the latest with merge 2 | **R3**: E4A, E7A and their fills (section 3) |
| D-3, D45 | after M2, **before S** (section 5) | none (run only) |
| RW | any time after M2, on a review branch in its own worktree that already carries S, SC1b and FC (section 2.0) | the PREREG rewrite P1-P13 and the copy over the draft (2.8), reviewed until ACCEPTABLE AS IS; never on `main` |
| RW4 | review branch, first round after RB, only if row 4b is approved | `RW4A` (cap stays 120 h) or `RW4B` (new value) on the candidate (section 2.9) |
| RW7, RW8 | review branch, first round after RB, after RW4 if any; RW7 only if rows C1-C4 and C6 are approved | `RW7` (crash rules 1-4) and `RW8` (limitation 18) on the candidate (section 2.10) |
| S | freeze STOP | `apply_freeze_patches.sh --check --selfcheck-key PR3/s<N>`, then the same without `--check` (stages) |
| SC1b | after S, staged with it (P-217 (2); `APPLY_ORDER_VARIANT_B.md` row SC1b) | `SC1_02` (section 2.5) |
| FC | after SC1b, staged with it | `FC1`, `FC2`, then `FC3` (section 2.7) |
| FC4 | after the 3b checkout, staged, only if row 4b is approved | `FC4A` or `FC4B` (section 2.9) |
| P (the freeze commit) | after S, SC1b and FC, in the same commit as the staged series | the reviewed PREREG files from RW (2.0, 2.8), **R2** and P-211 (e) (section 2), P-217 (3) (section 2.5), the `⟦FILL⟧` list (2.6) and the usual step-13 items |

## 2. Freeze commit (after S): ordered edit list

The PREREG edits follow P-211 (e)'s ordering rule: write them **after** S, because 01R, 04, 05 and 09 carry PREREG
context. The edits are listed in file order. All are in one commit with the staged series.

### 2.0 Where the PREREG rewrite is written (rehearsal 2026-12-22, blocker 2; `PROPOSAL`)

`FACT` (`docs/REHEARSAL_AFTER_PR3_2026-12-22.md` section 6.1, branch `g4-r3-rehearsal` `4253a8a7`): a PREREG edit
made before S, even one line (P9), makes S refuse (`01R` does not apply, exit 2), and the old texts of P2, P8 and
P14 exist only after S. The rewrite takes days of review (runbook P12), but S may only be applied on `main` after
D-3 and D45 (section 5; D-3's `frozen_check.py` refuses after S). So the rewrite is written on a **review branch
that already carries S**, and S and the reviewed text reach `main` together in the freeze commit:

1. After M2 (with SC1a), C makes the review branch **in a new worktree**, never by switching the main checkout
   (review of the freeze fixes, finding 2: D-3 and D45 run from the main checkout between P5 and P13, the runner
   starts one spawned process per tour that imports `run.py` from disk, and S changes `run.py` and `criteria.py`;
   `frozen_check.py` also refuses after S). With Windows git in Git Bash (`INFERENCE`: WSL git cannot follow a
   Windows worktree's `.git` file):
   ```bash
   git -C /c/dev/Rubiknetic worktree add /c/dev/Rubiknetic_wt_rev3_rewrite -b g4-rev3-rewrite main
   cd /c/dev/Rubiknetic_wt_rev3_rewrite
   bash tools/apply_freeze_patches.sh --check --selfcheck-key PR3/s<N> && bash tools/apply_freeze_patches.sh --selfcheck-key PR3/s<N>
   # then SC1_02, FC1, FC2, FC3 (section 2.7), each SHA-256 first, git apply --check, git apply --index; then
   git commit -m "series S + SC1_02 + FC1-FC3 on the review branch (not the freeze)"   # this commit is RB
   ```
   **RB has one definition: S + SC1_02 + FC1 + FC2 + FC3**, committed on `main`'s tree of that day (RB^). The main
   checkout stays on `main` from P5 to P13.
2. C writes P1-P13 (2.1) and the step-11 copy and clean-up (2.8) on that branch, one commit per review round; R
   reviews the branch until ACCEPTABLE AS IS. Nothing else changes on it: no code file, no test.
3. At the freeze, on `main` (after D-3 and D45, the P9, cap and freeze rows, all **committed**; review of the freeze
   fixes, closure check N1-N4). `main` has moved since RB^ (rows, D-3 and D45 records), so the whole tree cannot equal
   RB's (finding 1); only RB's paths are compared. Three checks, in one shell (the variables carry over):
   ```bash
   RB=<the review branch's base commit>
   CAND=experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md; DRAFT=experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md
   FREEZE_ADD="$DRAFT experiments/E9_scored_g4/scored_trials.json experiments/E9_scored_g4/fault_smoke_d3/test_fault_smoke_d3.py experiments/D28_g4_planner/results/compiled/scored_g4 experiments/D28_g4_planner/results/compile_scored_g4_k8x568sg10.json"
   # 3a, BEFORE S (N4): tracked tree clean, main has not touched RB's paths or the draft since RB^, the branch changed
   #     only the two PREREG files
   RBP=$(git diff --name-only "$RB^" "$RB") && [ -n "$RBP" ] &&
   git diff --quiet && git diff --cached --quiet &&
   git diff --quiet "$RB^" HEAD -- $RBP $DRAFT &&
   git diff --quiet "$RB" g4-rev3-rewrite -- . ":(exclude)$CAND" ":(exclude)$DRAFT" &&
   echo "before S: OK"
   # then S by the script, SC1_02, FC1, FC2, FC3 (all staged), and:
   # 3b (N3): nothing staged outside RB's paths and FREEZE_ADD, nothing unstaged, RB's paths staged exactly as in RB;
   #     only then the reviewed text from the branch
   EXTRA=$(git diff --cached --name-only -- . $(printf ' :(exclude)%s' $RBP $FREEZE_ADD)) && [ -z "$EXTRA" ] &&
   git diff --quiet &&
   git diff --cached --quiet "$RB" -- $RBP &&
   git checkout g4-rev3-rewrite -- $CAND $DRAFT &&
   echo "RB check: OK"
   ```
   `FREEZE_ADD` is the explicit list of files the freeze commit adds outside RB's paths: the draft (from the branch),
   the scored list, P16's D-3 pin (2.3) and the scored plans and compile summary (a folder entry covers its files).
   Nothing else may be staged; `echo "$EXTRA"` names what was. Any non-zero step stops its chain; 3b stops before the
   checkout. 3a stops before anything is staged. The reasons: one of RB's paths or the draft changed on `main` after
   RB^ (the checkout would drop that change), the branch changed a third file, or the tree was not clean. Then
   rebase the review branch on the new `main` and re-read its last round.

   **Undo after a stop in 3b or later, before the freeze commit** (3a passed, so the tracked tree was clean before S):
   ```bash
   git reset --hard HEAD        # drops S, SC1_02, FC1-FC4 and every staged or unstaged edit to tracked files
   git status --porcelain --untracked-files=no    # must print nothing
   ```
   `HEAD` does not move (no history is rewritten), and untracked files (D-3, D45 and pilot records not yet committed)
   are not touched: `git reset --hard` changes tracked files only. Never run `git clean` here.
4. Then the code and list items of the freeze commit (2.2-2.7, 2.4, 2.9), `git add` for each, and **before the
   commit** the same staged-set check again, then `fill_check.py` (2.6, exit 0 required), then the commit P:
   ```bash
   EXTRA=$(git diff --cached --name-only -- . $(printf ' :(exclude)%s' $RBP $FREEZE_ADD)) && [ -z "$EXTRA" ] &&
   git diff --quiet && echo "staged set: OK"
   ```

`FACT` (rehearsed 2026-12-22 evening, throwaway clone; `APPLY_ORDER_VARIANT_B.md` "New order"): a one-line P9
edit made on such a branch reaches the freeze state this way, and S applies and stays byte-identical. `FACT`
(rehearsal part 3, `docs/REHEARSAL_AFTER_PR3_2026-12-22_PART3.md` on `g4-post-pr3-plan`): with rows and D-3/D45-like
files committed on `main` between P12 and P13, the old whole-tree check exits 1 and the check above exits 0; with one
of RB's paths changed on `main`, a PREREG file changed on `main`, or the review branch changing a third file, it
exits 1, and the PREREG files are not checked out. `FACT` (rehearsal part 4, `docs/REHEARSAL_AFTER_PR3_2026-12-22_PART4.md`, the steps as written above): real order: 3a exit 0, 3b exit 0, the staged-set check exit 0 with the listed `scored_trials.json` staged; exit 1 with `README.md` staged and with it modified but not staged. 3b exits 1, before the checkout, with `seq_tour.py` staged (`EXTRA` names it) and with an unstaged `run.py` edit, and 0 with the listed scored list staged early. 3a exits 1, with nothing staged, when `main` changed an RB path or the candidate after RB^, when the tracked tree is dirty, and when the branch changed a third file. After each stop the undo left no tracked change, `HEAD` unmoved and an untracked record byte-identical.

### 2.1 `experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md`

| # | Source | Post-series location | Old text | New text |
|---|---|---|---|---|
| P1 | P-211 (e), kit B5 | status block and §0 pointers (pre-series l. 23-73; e.g. post-series l. 201) | "the pre-freeze pilot of record" = round 2 / `PR2` / `pilot_r2/`; `⟦PILOT:<key>⟧` "round 2, not D10" | Re-point to round 3 / `PR3` / `pilot_r3/`. Every `⟦PILOT:…⟧` value comes from `pr3_pilot_final.json` (`experiments/E9_scored_g4/pilot_r3/PRELAUNCH_CHANGES.md` B5). Add the B2 forking-paths text in P-211 (d)'s wording, which supersedes B2's draft wording. |
| P2 | **F1** (review C; R2) | §0, l. 350 | `this text also lists every commit from the pilot of record's launch commit (\`2276c24\`) to the freeze commit that` | `this text also lists every commit from the round-2 pilot's launch commit (\`2276c24\`), before the PR3 launch commit, which is the zero-diff base (P-212 (5)), to the freeze commit that` (reflow to the paragraph's width). Keep the `2276c24..FREEZE` range, which is a superset. Fill `⟦FILL: post_pilot_commits …⟧` (l. 352-353) by its own rule in the same edit. |
| P3 | P-211 (e), kit B7 | §0 items 16 (l. 414) and 17 (l. 445; "the last pilot round") | round 2 the last; D10 the only negative pre-freeze result | Round 3 is the last (P-209). PR2 (P-207) becomes the second recorded negative pre-freeze result, next to D10. |
| P4 | P-211 (e), kit B1 | §3.2, l. 611 ff. | "Both of B's receive holds, c1 … and straddle …, balanced … even seed c1, odd seed straddle (P-187 #12 a; rule R4)" | B1 text (c1 for every trial; straddle not used in G4; scope chosen after PR2), citing P-211 (a) instead of "P-NEW-B" |
| P5 | P-211 (e), kit B3 | §3.4 sub-blocks, l. 684 ff. | sub-blocks with c1/straddle by parity | B3 text (33000-33019 all c1; 33500-33509 TF1, TF1, …, TF5 all c1; re-runs 33000, 33001 both c1) |
| P6 | P-211 (e), kit B4 | §3.4 bullet "Pre-freeze pilot of record (round 2 of at most 2, the last; …", l. 749 | round-2 bullet | B4: round 3 of at most 3, the last; seeds 28163-28172; size 10, no top-up; c1; label `PR3`, `pilot_r3/`; kill-and-resume repeated. The round-2 text stays under a "Round 2 (PR2), FAIL 7/10, P-207" heading. `⟦FILL: pilot-of-record seeds⟧` → `pilot_r3/plan_check.json`, `pilot_r3/trials.json` |
| P7 | P-211 (e), kit B6 | §4 table rows G4-1, G4-2, l. 787-788 | "10 c1 / 10 straddle (**decided, P-183 D2**)"; "TF1 x 2 (one c1, one straddle)" | "20 random six-move tours, full plan, all c1 (P-183 D2 as amended by P-211 (a))"; "TF1 x 2 (both c1)" |
| P8 | **F2** (review C; R2; outside P-211 (e)'s list, added here explicitly) | §6, l. 1092 | `D10 pilot and the scored run count against the cap; the pre-freeze pilot of record (round 2), the D41 replays, the` | `D10 pilot and the scored run count against the cap; the pre-freeze pilots (PR2; PR3, the pilot of record), the D41 replays, the` (reflow). The counting rule does not change. |
| P9 | **F5** (review C; R2; outside P-211 (e)'s list) | §9.2, l. 1655 | `    a controller change and would void the round-2 pilot (P-199 (2)).` | `    a controller change and would void the round-2 pilot (P-199 (2)) and PR3 (P-210 (2)).` |
| P10 | P-211 (e), kit B7 | §10 item 7b, l. 1810 ("**7b. Pre-freeze pilot of record (round 2 of at most 2, the last; …**") | round 2 | as P6, short form |
| P11 | P-211 (e), "§10 item 16" | see note | — | `INFERENCE`: B7's content for "item 16" (D10 as a recorded negative result) matches §0 item 16 (P3). §10 item 16 (l. 2009) is "A7d detector limits", which has no round text. Whoever writes the rewrite checks both and records which one P-211 (e) means. |
| P12 | review B6 (`PROPOSAL`, optional) | §10 item 17, l. 2017-2019 (01R's item) | — | Optionally add: "n = 1 smoke tour per fault; the TF2-TF5 smoke tours stop at the faulted operation." Its `⟦FILL: DECISION_LOG row⟧` is filled with the other revision-3 fills (2.4). |
| P13 | P-211 (e), kit B8 | Appendix Z items 23-27, l. 2355-2382 | "applying it to the pilot of record" | read "pilot of record" as PR3 |

### 2.2 `experiments/E9_scored_g4/scored_list.py` (frozen; on `ALLOWED_TO_DIFFER`, not a controller path)

**P14, F3 (review C; R2).** The comment contradicts P-212 (5). It must be corrected at the freeze **even if the
value stays 2.0**, because otherwise nothing else touches the file at the freeze. The change is to comments only and
changes no behaviour.

- Docstring, post-series l. 62-65. Old:
  ```
  entry's compiler_commit, args allowed_tag and note. The config carries the decided values: min_free_mem_gb 2.0
  (P-200 (2): max(2.0, 1.5 P) rounded up to 0.5 GB, P = the round-2 pilot of record's peak RSS, read mechanically by
  pr2_mem_threshold.py; P-193 gave 2.0 from the D10 pilot; a value above 2.0 is set here only with its DECISION_LOG
  row) and min_free_disk_gb 5.0 (P-189). It writes no file and compiles nothing; scored_trials.json is written at the freeze.
  ```
  New:
  ```
  entry's compiler_commit, args allowed_tag and note. The config carries the decided values: min_free_mem_gb ⟦V⟧
  (the P-200 (2) rule max(2.0, 1.5 P) rounded up to 0.5 GB, P = max(PR2, PR3) peak RSS (P-212 (5); tools/post_pr3.sh
  derive); P-193 gave 2.0 from the D10 pilot; a value above 2.0 is set here only with its DECISION_LOG row) and
  min_free_disk_gb 5.0 (P-189). It writes no file and compiles nothing; scored_trials.json is written at the freeze.
  ```
- `SKELETON_CONFIG`, post-series l. 516-517. Old:
  ```
      "min_free_mem_gb": 2.0,    # P-200 (2): the rule on the round-2 pilot of record's peak RSS (pr2_mem_threshold.py;
                                 # P-193 gave 2.0 on D10); a higher value only with its DECISION_LOG row
  ```
  New:
  ```
      "min_free_mem_gb": ⟦V⟧,    # P-212 (5): the P-200 (2) rule on max(PR2, PR3) peak RSS (tools/post_pr3.sh derive;
                                 # P-193 gave 2.0 on D10); a higher value only with its DECISION_LOG row
  ```
- **⟦V⟧ is a placeholder known only after PR3.** Its source is `min_free_mem_gb` in
  `experiments/D36_pilot_report/results/pr3_pilot_final_mem_threshold.json`, written by `tools/post_pr3.sh` step
  `derive` (`post_pr3_lib.py mem-threshold`). That file holds `peak_rss_mb` {PR3, PR2, used}, `min_free_mem_gb` and
  `change_from_2_0`. If `change_from_2_0` is false, ⟦V⟧ = `2.0` (the value does not change). If it is true, ⟦V⟧ is the
  file's value, entered with its own DECISION_LOG row. P-217 (3) records the same rule for the freeze commit (item
  M1 in section 2.5). `FACT`: no test pins `SKELETON_CONFIG`'s 2.0
  (`tests/test_g4_scored_list.py`, `tests/test_scored_g4_runner.py` use test values).

**P15 (`PROPOSAL`, optional; review "seen, out of scope").** The B01 v2 comments still cite "P-NEW-B", the kit's name
for the row recorded as P-211. Change "P-NEW-B" → "P-211 (a)" **in comments only**:
- `scored_list.py`, post-series l. 90, 94, 101, 102, 111;
- `criteria.py` l. 136, 137, and the docstring at l. 1821.

Leave the two f-string messages (`scored_list.py` l. 193, 313) and the tests' "P-NEW-B" comments alone, so that the
freeze commit changes no behaviour or test text beyond P16.

### 2.3 `experiments/E9_scored_g4/fault_smoke_d3/test_fault_smoke_d3.py` (not frozen; `outside_testpaths`)

**P16, the D-3 pin (review (e); R2).** Make this edit after S, not before D-3. `FACT`: `FROZEN_PATHS` has 82 entries at
the series base `d6c3534` and 85 after S. The three added entries are `experiments/E9_scored_g4/pilot_r2/check_plans.py`
and `experiments/E9_scored_g4/pilot_r2/make_trials.py` (01R) and `tests/test_g4_check_plans.py` (02). Line 277 at the
time of the review; **line 298** after merge 2, because `g4-post-pr3-plan` (`4d89df6`, D-3 re-pointing) adds lines
above it (`FACT`, rehearsal clone 2026-12-22). This file is in none of the freeze-test groups (`tools/freeze_groups.py`
lists no `fault_smoke_d3` path), so the pin does not block the freeze tests; it is fixed so the test suite stays green.
The same name check, with the list's SHA-256, is in a freeze-test group through FC3 (section 2.7; review of the freeze
fixes, question 2).
Old:
```
    assert frozen == list(R.FROZEN_PATHS) and len(frozen) == 82        # ast parse == the imported list
```
New:
```
    assert frozen == list(R.FROZEN_PATHS) and len(frozen) == 85        # ast parse == the imported list (82 + 3: 01R, 02)
    assert {"experiments/E9_scored_g4/pilot_r2/check_plans.py", "experiments/E9_scored_g4/pilot_r2/make_trials.py",
            "tests/test_g4_check_plans.py"} <= set(frozen)            # added by freeze patches 01R and 02
```
The "82" in `frozen_check.py`'s docstring (option A history) stays.

### 2.4 The other step-13 items (not repeated here)

These follow `docs/G4_POST_PILOT_RUNBOOK.md` step 13 and `APPLY_ORDER_VARIANT_B.md` step P:
- `FROZEN = True`;
- the revision-3 fills (`fill_rev3_pilot.py` on `pr3_pilot_final`; check kit C4 first);
- the PREREG `D10_COMPUTE_H` marker: `⟦FILL: freeze` / `commit⟧` (split over two lines, post-series l. 1094-1095; the
  value 8.95 is already set by 01R). The code marker next to `D10_COMPUTE_H` in `run.py` is a different text, listed
  in 2.6;
- `scored_trials.json`;
- the freeze DECISION_LOG row, which also records the section 5 reading.

### 2.5 P-217: SC1_01, SC1_02 and the memory config (added 2026-12-22)

P-217 (main `docs/DECISION_LOG.md`, approved under P-214) adds three items. They are applied only at a G4 freeze
after a PR3 pass; nothing is applied now.

| # | P-217 item | When, in this commit | What |
|---|---|---|---|
| SC1a | (1) | **moved to merge 2** (after T3, own commit; was: right after S, before the P1-P16 edits); see the note below the table | `git apply --check experiments/E9_scored_g4/patches/scored_c1/SC1_01_fill_scored_trials_c1.patch`, then `git apply --index` the same file (SHA-256 `04f70eeb…`, `APPLY_ORDER_VARIANT_B.md` row SC1) |
| SC1b | (2) | after SC1a | the same for `scored_c1/SC1_02_verify_g4_hold_scope.patch` (`08ae965b…`). Needs the post-S `verify_g4.py` (patch 06); it does not apply before S |
| M1 | (3) | with P14 (section 2.2) | If max(PR2, PR3) peak memory implies `min_free_mem_gb` above 2.0 (`pr3_pilot_final_mem_threshold.json` `change_from_2_0` true), `scored_list.py` `SKELETON_CONFIG["min_free_mem_gb"]` takes that value **in this same freeze commit**, with P14's comment text. If it is false the value stays 2.0 and only P14's comments change. Reason (readiness 2.10, `FACT` there): `fill_scored_trials.py` refuses any `--min-free-mem-gb` other than `SKELETON_CONFIG`'s, and `run_scored.sh` refuses a threshold JSON whose value differs from the list's. **Which order holds (review of the freeze fixes, finding 12): P-217 (3), the freeze commit.** The value cannot change on `main` before S: 01R's hunk removes the line `"min_free_mem_gb": 2.0,` (`FACT`; rehearsal part 3: the value edited before S makes `apply_freeze_patches.sh --check` refuse 01R). So with a value above 2.0, P11's fill and rules check (and P10's skeleton, which carries the config) are re-run at P13 after S and M1 are staged and before `fill_check.py`; runbook section 4's "before P11" is corrected accordingly |

**SC1a moved to merge 2 (2026-12-22 evening, `PROPOSAL`; amends P-217's wording for item (1), so it needs a row:
`docs/ROWS_AFTER_PR3_DRAFT.md` on `g4-post-pr3-plan`).** P1 stops on red fill tests and P11 uses the fill tool, both
before S. S touches neither `fill_scored_trials.py` nor its test (`FACT`: no series patch names them), so SC1_01
applies at merge 2 and S still applies after it; the tree after S + SC1b equals the old order's
(`APPLY_ORDER_VARIANT_B.md` "New order").

Checks after SC1a/SC1b (`FACT`, "Validation with SC1" in `APPLY_ORDER_VARIANT_B.md`, main `589f52c` + merge 2 +
T1-T3 + S + SC1 + E4A/E7A): `test_fill_scored_trials.py` and `tests/test_verify_g4.py` pass (with the freeze-tool
tests: 149 passed, 0 skipped). Without SC1a the fill tool has 2 red tests (readiness row 2.3), a P1 stop condition.
The two patches add no `FROZEN_PATHS` entry, so P16's 85 is unchanged.

### 2.6 Every `⟦FILL⟧` left in code and data after S (rehearsal 2026-12-22, section 7, row P13; `PROPOSAL`)

`FACT` (rehearsal clone 2026-12-22 evening, post-series tree): `grep` over the 85 `FROZEN_PATHS` and
`seed_search_ack.json` finds these markers outside the PREREG files. The value of each fill is a decision-log row;
where no row exists yet, it is the freeze row, which must then state the decision.

| # | File, post-series line | Marker | Fill (`INFERENCE` where marked) |
|---|---|---|---|
| L1 | `experiments/E9_scored_g4/run.py` l. 228 (comment of `D10_COMPUTE_H`) | `⟦FILL: DECISION_LOG row⟧: no other G4 run is counted)` | **P-202 (2) (E2A)** plus the freeze row. Corrected 2026-12-22 (review of the freeze fixes, finding 7, `FACT`): no row *names* O-5 A, but P-202 (2) (user, 2026-12-19) approved the recommended freeze-edit set of `docs/G4_FREEZE_EDITS_PROPOSAL.md` Appendix B, which lists E2A (O-5 A), R33A (F2) and E9A (the acknowledged seed-search entry) |
| L2 | `experiments/E9_scored_g4/verdict.py` l. 19 (docstring) | `F2 (⟦FILL: DECISION_LOG row⟧)` | **P-202 (2) (R33A)** plus the freeze row. F2: a scored INCOMPLETE with no failed record becomes NOT PASSED once `--run-stopped` is given (P-192 NR1 a covers only a run with a failed record). P-202 was given before the compute cap could be reached through another project's load, so **the freeze row asks U to re-confirm F2** (with the compute-cap decision, `docs/ROWS_AFTER_PR3_DRAFT.md` section 4b) |
| L3 | `verdict.py` l. 104 (comment) | the same | the same row as L2 |
| L4 | `verdict.py` l. 426 (docstring of `verdict`) | `(F2, ⟦FILL: DECISION_LOG row⟧)` | the same row as L2 |
| L5 | `verdict.py` l. 495 (comment) | `F2 (self-review 2026-12-18; ⟦FILL: DECISION_LOG row⟧)` | the same row as L2 |
| L6 | `experiments/E9_scored_g4/seed_search_ack.json` l. 4 (`source`; not a frozen path) | `acknowledged before the freeze search by FILL: DECISION_LOG row` | **P-202 (2) (E9A)**: approved 2026-12-19, so before reading 1 (runbook P9) and before both readings |
| L7 | `PREREG_REV3_CANDIDATE.md` l. 1094-1095 | `⟦FILL: freeze` / `commit⟧` (`D10_COMPUTE_H`) | the freeze commit is not known while it is written: fill with "this commit" or leave the reference to the freeze row (part of the rewrite, 2.1) |
| L8 | `run.py` module docstring and `COMPUTE_CAP_H` comment; candidate section 6 (all from 2.9, only if row 4b is approved) | `⟦FILL: cap row⟧` | the cap row's number (row 4b) |

L1-L5 change comments and docstrings only; no behaviour. Check **before the commit** (work tree = index), with the
read-only checker added here (stdlib, no MuJoCo; tests `test_fill_check.py`):
```bash
$P -B experiments/E9_scored_g4/patches/freeze_commit/fill_check.py      # exit 0 required; 1: problems listed
```
Revised 2026-12-22 (review of the freeze fixes, finding 6 and question 4: the earlier version exited 0 on several
wrong states). It lists, and exits 1 on: a missing `FROZEN_PATHS` entry or ack file; `FROZEN` not True; any `⟦` in
the frozen files, the frozen folders' text files and the ack file, whatever follows it, and the bracket-less
`FILL: DECISION_LOG`; a draft that is still its pre-freeze blob `020af592…` or does not name `PR3` and `28163`; any
`P-<n>` in `run.py`, `verdict.py` or the ack file that is not a row of `docs/DECISION_LOG.md`. No marker is allowed,
not even N-R3-7: the candidate's note says its `⟦RESULT:` marker is replaced at application (2.8). Rehearsal results:
`docs/REHEARSAL_AFTER_PR3_2026-12-22_PART3.md` on `g4-post-pr3-plan`.

### 2.7 FC1 and FC2: tests that assumed the pre-freeze state (rehearsal 2026-12-22, section 5.1; `PROPOSAL`)

| # | Patch (`patches/freeze_commit/`) | SHA-256 | What |
|---|---|---|---|
| FC1 | `FC1_test_g4_verdict_frozen_flag.patch` | `67a537f0185b117d89c370482cc005e17a237bc5755a94b56846b73da089c51d` (was `bca57a74…`; regenerated 2026-12-22, review of the freeze fixes finding 9) | `tests/test_g4_verdict.py` (frozen; on `ALLOWED_TO_DIFFER`): `test_scored_pass_judges_manifest_blocks_and_is_not_final_while_draft` and `test_nonidentical_rerun_is_invalid_and_final_when_all_else_is_resolved[False]` set `V.runner_frozen_flag` to False themselves instead of reading `run.py`'s committed `FROZEN`; added: `runner_frozen_flag` returns True, False and None on three small files, and the committed flag is True |
| FC2 | `FC2_test_post_pr2_frozen_count.patch` | `81e2080256eb663c83f45560e1c01664939c925371260a2dc54617e5b4a7ac8d` | `tools/test_post_pr2.py` (not frozen): `test_rejudge_with_the_real_tools_on_the_d10_records` reads `FROZEN_PATHS`'s length from `run.py` (82 before S, 85 after) instead of pinning 82 |
| FC3 | `FC3_test_scored_g4_runner_frozen_paths.patch` | `f4700406463728fc6aa810d6c20953c947eec6edde4dc12a1732a38b8694612f` (new 2026-12-22, review of the freeze fixes, question 2) | `tests/test_scored_g4_runner.py` (in the REST freeze-test group): `test_frozen_paths_after_series_s` pins 85 entries, the three names P16 pins, and the SHA-256 of the list (`0f583694…`), so a swapped entry also fails (FC2's 82/85 check alone passes a swap) |

Why the tests, not the code (`FACT`, rehearsal clone, `FROZEN = True` on the post-series tree): `verdict.py` sets
`final = mode == "scored" and runner_frozen and not unresolved and not unresolved_inputs and status in (...)`
(post-series l. 470-471). After S every TBD of `criteria.py` is decided, so with `FROZEN = True` and nothing pending a
scored result is final. That is the registered rule; the two tests encoded the draft state (`FROZEN = False`). With
FC1 the file passes 57 of 57 with `FROZEN = True`; without it 2 fail. The verdict code is unchanged.

FC1 is made against the tree after S + SC1b (patch 02 changes the same file) and applies only there; FC2 touches a file
S does not change and applies before or after S; FC3 needs S's 85 entries (its test fails before S). Each: SHA-256 check, `git apply --check`, `git apply --index`.

### 2.8 Copy the candidate over the frozen draft (rehearsal 2026-12-22, blocker 3; `PROPOSAL`)

Only `experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md` is a frozen path; every PR3 edit goes to
`PREREG_REV3_CANDIDATE.md`. The copy is the old runbook's step 11 (`docs/G4_POST_PILOT_RUNBOOK.md` "11. Apply revision 3
to the draft"), which that runbook places before S. Here it is the last commit on the review branch (2.0), so the
reviewed text is exactly what is frozen:
1. `cp experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md`;
2. in the draft: fill every `⟦FILL⟧` and `⟦PILOT:…⟧`, replace the one `⟦RESULT: N-R3-7 …⟧` marker by the run's result or its
   "had not run at the freeze" text (candidate note; corrected 2026-12-22, it was "keep"), delete the candidate
   note and Appendices Y-Z (Appendix A stays), delete every bracket whose option was not chosen (step 11's list);
3. `grep -c "⟦" experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md` must print 0 (`fill_check.py` checks this at P13);
4. the reviewer's last round reads the draft, not only the candidate.

At the freeze, 2.0 step 3 brings both files to `main` with `git checkout g4-rev3-rewrite -- <the two paths>`.

### 2.9 Compute cap: "report and continue" (row 4b; review closure check N1; `PROPOSAL`, applied only if row 4b is approved)

Written 2026-12-22 late evening, after PR3 launched and before any PR3 record was read. `FACT` (post-series tree):
`run.py`'s module docstring, the `COMPUTE_CAP_H` comment, `compute_line`'s docstring and its log line, and PREREG
section 6 (post-series l. 1086-1087 and 1094-1100) all say that the operator **stops** the run at the cap;
`tests/test_scored_g4_runner.py` pins `COMPUTE_CAP_H == 120.0` and the `STOP-AND-REPORT` prefix. Row 4b changes the
meaning to "report and continue" **even if the value stays 120 h**, so these texts change in every case. The
runner's behaviour does not otherwise change: it already only logs a line and never stops itself (`used > cap`, as
before). The new line starts `REPORT-AND-CONTINUE` and says: tell the user the hours used, never a per-tour result;
the run continues to 30 tours unless a reason written down before the scored launch applies.

Two variants; use the pair that matches the approved value (`tools/compute_cap_projection.py --pilot PR3`, row 4b (2)):

| Variant | Where, when | File (`freeze_commit/`) | SHA-256 |
|---|---|---|---|
| A, cap stays 120 h | review branch, **first round right after RB** (its context includes lines that later rounds fill) | `RW4A_prereg_cap_report_and_continue_120.patch` (candidate section 6) | `975d651e5222c179a29ad845cebbbe1cdd9f2abdb1cc104d55d55cb87ef90245` |
| A | freeze commit, right after the 3b checkout, before the 2.6 fills | `FC4A_cap_report_and_continue_120.patch` (`run.py`, `tests/test_scored_g4_runner.py`) | `7f69f181622a62f15f8a632b50dd9c7cc8ca228135acbcb378b52f4e747134a1` |
| B, cap changes | as RW4A | `RW4B_prereg_cap_report_and_continue_new_value.patch` (template) | `1187fb54bd9aa1d57dd92d389736863a179d7df2132f9582f09b92c6717fee19` |
| B | as FC4A | `FC4B_cap_report_and_continue_new_value.patch` (template) | `1a372d480b218c55c15c77fac112c203d429ff4228ef30ddf24a6392c7e44925` |

Variant B's templates hold `⟦CAP_H⟧` three times each (PREREG: the bold cap, `COMPUTE_CAP_H` =, "against … h";
code: the module docstring, the constant, the test pin). Fill a copy outside the repository, then apply the copy:
```bash
V=150.0     # the approved value, written as a float
sed "s/⟦CAP_H⟧/$V/g" experiments/E9_scored_g4/patches/freeze_commit/FC4B_cap_report_and_continue_new_value.patch > /tmp/FC4B_filled.patch &&
! grep -q '⟦CAP_H⟧' /tmp/FC4B_filled.patch && git apply --check /tmp/FC4B_filled.patch && git apply --index /tmp/FC4B_filled.patch
```
(the same for RW4B on the review branch). Both variants add the marker `⟦FILL: cap row⟧` (twice in `run.py`, once in
the candidate): fill it with the cap row's number (2.6 L8). `fill_check.py` exits 1 while any `⟦` is left, and on
any `P-<n>` in `run.py` that is not a row. RW4A/RW4B change only the candidate, so the RB chain's "only the two
PREREG files" check still holds; FC4A/FC4B change only RB's paths, so 4's staged-set check still holds.
Rehearsal: `docs/REHEARSAL_AFTER_PR3_2026-12-22_PART4.md` on `g4-post-pr3-plan`.

### 2.10 Outside crashes in the scored run: rules 1-4, limitation 18 and the recorder (added 2026-12-23; `PROPOSAL`, not applied)

Written 2026-12-23 while PR3's start 3 ran, before any PR3 record was opened. Source:
`docs/G4_SCORED_RUN_CRASH_PREP.md` (branch `g7-stranger-test`, `0a433e3f`; seven rules, rules 1-4 need text in the
candidate). `FACT` (checked against `main` `49cac47` before writing): its table of today's rules holds. CAND:1117-1119,
1128-1136, 1157-1162, 1170-1174 and 1262; `run.py`:22-28, 36-38, 202-205, 564-575, 1074-1076, 1123 and 1178-1181;
`integrity.py`:76-87, 144, 296-304, 531-535; `verdict.py`:86-90, 272-274, 489; `selfcheck.py`:403-406, 426-430;
`seq_tour.py`:1308 and `handoff.py`:790; the launcher `run_scored.sh`:23-26, 149; series S 01R (`--run-stopped
compute_cap|abandoned`, the start logs committed). Two points it leaves out, used below: `verdict.py` holds the
verdict pending only for the registered re-run keys (`SL.rerun_keys`), so it does not notice a missing re-run of a
lost tour; and it reads every attempt in the §7.6 folder for the manifest, so a non-identical re-run of a lost tour
makes the run INVALID.

**Revision after the independent review** (`docs/REVIEW_CRASH_RULES_2026-12-23.md`, `g4-post-pr3-plan` `f5c458b5`,
READY WITH CHANGES, 17 findings; written 2026-12-23 while PR3's start 3 ran, no PR3 record opened). Every finding was
checked and taken: 1 (CaptureCrash in RW7, the recorder and `v8.py`), 2 (boot id), 3 (one "not shown" per run), 4
(runner kill, MemoryError or full disk with low memory or disk in the recorder's file, restart, Ctrl-C, MEMWAIT
named), 5 (the failing-record exception and INVALID log lines stated), 6 (`tools/check_lost_tour_reruns.py`), 7 (the
ledger beacon; the ten largest other processes; a Windows-side heartbeat), 8 (`MemTotal`, largest others, disk free),
9 (kernel ids and stamps: lines placed by the time seen; test ids differ), 10 (`COMPUTE`, `STOP-AND-REPORT`,
`REPORT-AND-CONTINUE` lines filtered too), 11 (errors caught; a half line starts a new part), 12 (the recorder runs
until a stop file after the last re-run), 13 (gap and line count in the restart line; `oom_kill` rising without a
line marked), 14 (§5.6), 15 (corrected below), 16 (corrected below), 17 (any path in the repository refused); RW8
names `final_observed_state` in the reviewer's plain wording.

**Revision after the closure check** (same review file, closure section, `g4-post-pr3-plan` `b2bab665`: NOT READY,
13 of 17 closed; written 2026-12-23 while PR3's start 3 ran, no PR3 record opened). N1: RW7 says a `CaptureCrash`
line counts only if its WSL pid is one the recorder listed for this run's runner or a worker (the recorder marks
`capture_pid_of_run`); name, size and time link only out-of-memory kill lines; any other crash line is reported and
decides nothing. N2: a lost re-run is classed by the same rules; "not shown" counts toward the same one per run; an
inside crash of a re-run means G4 is not passed, stated by rule in the report because `--run-stopped` cannot express
it once all records exist (row C4). Evidence location: RW7 says WSL's crash lines are in the live kernel buffer and
the system log, never a kernel-only log, and the class names the logs searched; the runbook names `dmesg`,
`/var/log/syslog` and `/var/log/kern.log` and who may read each; `v8.py`'s reason names the log searched
(`g4-post-pr3-plan`; `PR3_V8_CAUSE.json` unchanged, still "external confirmed"). C3 says it in plain words. N3:
`check_lost_tour_reruns.py` pairs logs and STARTS lines by order without the `exit 2` logs and exits 2 if the counts
differ. N4: the recorder judges the `oom_kill` counter after the same cycle's `dmesg`. N5: only workers whose marker
names this run's results folder (or a folder under `selfcheck_runs`) are listed. Finding 11: a failed write's piece in
mid-file is skipped and counted, never refused. Question 4: the beacon pushes sealed lines at fixed times (new
`tools/check_ledger_beacon.py` checks them after the run), with a separate heartbeat loop, a push time limit, no
prompt and no gc.

**Revision of RW8 and row C8 (2026-12-24; V3-12 of the G6 draft; written while PR3 ran, no PR3 record opened).** Limitation 18
named only the final state. The records hold such labels for the start and after every turn too (`t0_observed_state`,
`move.observed_state`, `final_observed_state`; `seq_tour.py`), and the criteria use them. The text now covers all of
them, in the words of V3-12. Only the five added lines changed; every other patch of the series is unchanged.

**Tested** (after the closure check, 2026-12-23 05:51-05:57Z on mains; `FACT`): one at a time, in WSL at the
repository root with the project venv (`$P = /home/fwdev/.venvs/rubiknetic/bin/python`), `nice -n 10`, at least
6000 MB available:
```bash
$P -B -m pytest -q -p no:cacheprovider tools/test_scored_run_recorder.py                # 25 passed (maxrss 37 MB)
$P -B -m pytest -q -p no:cacheprovider tools/test_check_lost_tour_reruns.py             # 10 passed
$P -B -m pytest -q -p no:cacheprovider tools/test_scored_ledger_beacon.py      # 6 passed; local throwaway remote only
# on g4-post-pr3-plan: the V8 tests (the searched-log reason added)
$P -B -m pytest -q -p no:cacheprovider tools/test_post_pr3.py -k "v8 and not walk"      # 99 passed
$P -B experiments/D58_pr3_rca/tools/v8.py check-cause experiments/D58_pr3_rca/PR3_V8_CAUSE.json   # "external confirmed", pid 4980, 00:57:11Z, 623.7 MB; the reason now names kern.log and says it cannot show the absence of a CaptureCrash line
```
Earlier (before the closure check, 05:35-05:39Z): the recorder read the real `/proc` for 60 s (2 samples, a scratch
file outside the repository; PR3's start 3 was running): it listed the one PR3 worker (VmSize 1,175,044 kB, own memory
664,320 kB, oom_score_adj 0) and the runner, not the resource tracker; MemTotal, swap, `oom_kill` 9, boot id and disk
free were read; 6 kernel lines already in the buffer (WSL `CaptureCrash` lines among them) were recorded with
`in_buffer_at_start`. Not run again after the closure check (the worker match now also needs the marker's value).
Not run: `fill_check.py` with the three new markers left in (its "no ⟦ left" rule is generic; `INFERENCE`: exit 1).

| What | File | SHA-256 | Where, when |
|---|---|---|---|
| Rules 1-4: §7.3 new bullet, §7.3 memory bullet, §4 row G4-8, §7.6 two lines | `freeze_commit/RW7_prereg_crash_rules_1_to_4.patch` (candidate only; +56/-2 lines) | `5794801ce543e2637171af52661b84557f41a296984dd9fc935e6b8fcb8ee2d3` | review branch, first round after RB, after RW4A/RW4B if row 4b is approved, only if rows C1-C4 and C6 are approved; reaches the draft by the 2.8 copy |
| Limitation 18 (§12) | `freeze_commit/RW8_prereg_limitation_18_stored_state.patch` (candidate only; +5 lines) | `801f0dab9b8f3d17dcd37f467f6ff49001e0d12a503c3241b749203c1bb8fdbe` | same round, independent of RW7 (row C8) |

`FACT` (2026-12-23, git only, scratch copy outside the repository): the post-series candidate was rebuilt from
`g4-freeze-r3`'s candidate plus `g4-freeze-prep`'s change to it and the candidate hunks of 01R, 04, 05 and 09; its
blob is `17ff6ac8`, the base named in RW4A (the reviewer rebuilt the same blob from git objects). RW7 as revised
after the closure check alone gives `c5148e76`, RW8 (as revised 2026-12-24) alone `a53712b2`, both in either order `caa0315b`, after RW4A
`f630e59e`, after RW4B (filled with 150.0) `42427a5a` (all remade 2026-12-24 in a temporary index; the old RW8 gave `ab12e969`, `a65d45ed`, `51ad87fd`, `e0b79eec`
there, as recorded before); reversing RW8, RW7 and RW4B gives `17ff6ac8` again. Both change only the candidate, so
3a's "the branch changed only the two PREREG files" still holds; the final tree differs by them only in the
candidate's lines and, through the 2.8 copy, the same lines of the draft. They add `⟦FILL: crash rules row⟧` and
`⟦FILL: recorder commit⟧` (twice) (RW7) and `⟦FILL: stored-state row⟧` (RW8), filled with the 2.6 items;
`fill_check.py` exits 1 while any is left. Order (finding 15, corrected): `FACT` (git): RW7 also applies to the
pre-series candidate and all four series patches that touch the candidate still apply after it; RW8 does not apply
before S. Neither is meant for that order: both go on the review branch after RB.

The tools, none a frozen path, none in `FREEZE_ADD`, none imported by the runner, the verdict or their tests; they are
committed on `g4-freeze-r3`, so they reach `main` with this branch's merge (finding 16: not "in their own commit");
that merge commit fills `⟦FILL: recorder commit⟧`:
- `tools/scored_run_recorder.py` (rule 5; test `tools/test_scored_run_recorder.py`, 22 cases with the parametrised ones);
- `tools/check_lost_tour_reruns.py` (rule 4's missing check; test `tools/test_check_lost_tour_reruns.py`);
- `tools/scored_ledger_beacon.sh` (pushes at fixed times, every 3 h whatever happened, a sealed line: SHA-256 of a
  secret number, the time, and the line counts and SHA-256 of `STARTS.txt` and `LEDGER.txt`, from a separate worktree
  on branch `g4-scored-evidence`; the secret is published after the run; a Windows-side heartbeat in its own loop)
  and `tools/check_ledger_beacon.py` (after the run: every pushed line must match a beginning of the final files, in
  order); test `tools/test_scored_ledger_beacon.py` for both.
Who starts them and when: runbook P14a and P15 (`docs/G4_AFTER_PR3_RUNBOOK.md` on `g4-post-pr3-plan`).

**Draft DECISION_LOG rows** (numbers at writing; "U" = needs the user's approval because it changes something already
approved; "P-214" = covered by the standing approval, recorded only):

| Row | Content | Approval |
|---|---|---|
| C1 | Rule 1: an interruption classed *outside* (an out-of-memory kill of the worker or the runner at most 1.5 GB of its own memory with other processes holding most of the memory; a `MemoryError` or full disk with less than `min_free_mem_gb` available or under 1 GB disk in the recorder's file; a restart or power loss, a new boot id; and no python crash line, `CaptureCrash` included) is always resumed within the 6 starts. A `MEMWAIT` stop is resumed likewise | **U**: replaces the user's free choice after reading the last start log (P-188 O-2; launcher rule 7) by a fixed rule |
| C2 | Rule 2: a python crash line of the run (`segfault`, `traps:`, `general protection`, WSL `CaptureCrash`) or a worker above 1.5 GB → stop, `--run-stopped abandoned`. A `CaptureCrash` line is the run's only if its pid is one the recorder listed for this run's runner or a worker; any other crash line is reported and decides nothing. The class names the logs searched (`CaptureCrash` lines are in `dmesg` and the system log, never `kern.log`). **Plainly: one crash of our own code ends the scored run as NOT PASSED** (F2, §5.6), where today it is a resumable interruption | **U**: today such a loss is an interruption, resumed up to 6 starts and "never scored as failed" (CAND §7.3); the 1.5 GB line is new |
| C3 | Rule 3: cause not shown (including Ctrl-C, a closed terminal, a kill by a person) → the run may be resumed after one such interruption **per run**; a second anywhere → rule 2. **Plainly: two stops whose cause cannot be shown end the run as NOT PASSED, even if both were harmless** (for example two closed terminal windows: up to 60 h of machine time lost; the runbook says never to close them). Per run, not per tour: otherwise a fault of our own that comes and goes could hit different tours and still end in PASS | **U**: lowers the resume cap (P-183, §7.3 "at most 5 resumes") for this case |
| C4 | Rule 4: every tour lost in flight is re-run after the scored run by §7.6's procedure, before 33000 and 33001, bit by bit; non-identical → INVALID; a lost re-run attempt is classed by the same rules: outside → made again; not shown → counts toward the same one per run (made again if the first, rule 2 if the second); **inside → G4 not passed**, as for a crash of our own in the run, stated by RW7 in the report beside the verdict tool's output (all records exist then, so `--run-stopped` cannot express it and the tool may print PASS); `tools/check_lost_tour_reruns.py` exit 0 before the first verdict after the stop. Cost (`INFERENCE`, PR2's walls): about 2.4 h per lost tour, at most about 17 h for five, besides 5-7 h for 33000/33001; the lost attempts cost up to the same again | **U**: widens §7.6 (P-187 #12 a, two pre-listed trials) and adds an INVALID path |
| C5 | Rule 5: evidence during the whole run and its re-runs: the recorder (memory, swap, `oom_kill`, boot id, disk, this run's workers, ten largest others by name, kernel OOM and crash lines with the run's pid match) in WSL, and the ledger beacon (sealed lines pushed every 3 h at fixed times; the secret and the counts published after the run and checked with `check_ledger_beacon.py`) with its Windows-side heartbeat; both started by the user before the first start, stopped by a stop file after the last re-run | P-214 (adds evidence only) |
| C6 | Rule 6: the assistant classes the cause before each resume from the evidence only (the start log without `RECORD`, `COMPUTE`, `STOP-AND-REPORT` and `REPORT-AND-CONTINUE` lines), commits and pushes the class from the `g4-scored-evidence` worktree, never the main checkout; a second reviewer checks it later | **U**: changes how P-188 O-2's "after reading the last start log" is done |
| C7 | Rule 7: always disclosed in the G4 report: starts, each lost tour with its class, evidence and re-run, time lost, our own jobs then, who decided, whether results had been seen | P-214 (adds disclosure only) |
| C8 | Limitation 18 (RW8; V3-12 of the G6 draft): "The cube states in the records (at the start, after each turn, at the end) are labels read by the simulator's oracle, which the controller does not use. The poses behind them are not saved, so the states can be checked against the moves but not recomputed; for that the tour has to be run again." (G6 closure review §2 (d); its response accepts "one sentence in G4's limits".) Recorded before the first round of the review branch, because RW8 quotes its number | P-214 (recorded only; the user has not answered on it, and the row must not say so) |
| C9 | The three tools above, their start rules, and their arrival on `main` with this branch | P-214 |

**The sign-off row of G4 (rule; written 2026-12-24; a template, not a sign-off).** No G4 document fixed its words. G1 and G2
used "G<n> SIGNED OFF: PASS" (P-95, P-144); the G6 programs look for "G4 signed off; freeze commit <40 hex>". One row
serves both. After a scored PASS and the user's own yes it reads exactly, on one line:

```text
| P-NNN | **G4 signed off; freeze commit FULL-40-CHARACTER-COMMIT.** G4 SIGNED OFF: PASS in simulation (c1 one-layer receives only, narrowed after PR2), with the limitations of the G4 report | **APPROVED (USER DECISION yyyy-mm-dd)** |
```

- Only the number, the commit and the date are filled in. The commit is the freeze commit (P), not the sign-off's own.
- **Nothing is added to this row.** Words such as "open", "pending" or "not yet" anywhere in it make the G6 list
  builder refuse it, and the sign-off fields of `docs/VALIDATION_PLAN.md` ("unresolved_risks ... open items") hold
  them. The fields go into the next row: `| P-NNN+1 | **G4 sign-off record: the fields of docs/VALIDATION_PLAN.md for
  row P-NNN.** ... |`.
- **Taking it back (added 2026-12-24):** A sign-off is taken back only by changing its own row: any change makes it differ
  from the agreed text, and every check then refuses it; a later row that only talks about it does not count. (`FACT`: the
  G6 programs follow this since `g6-offline-tools` `e3631163`; a later row that sounds like a withdrawal gives a printed
  warning only, and a second row that begins like a sign-off is refused.)
- After a scored NOT PASSED no row holds the words "G4 signed off" without "not" before "signed".
- `FACT` (2026-12-24, made-up commit; functions of `g6-offline-tools` `9c8a37a9`): the row passes `signed_off` of
  `g6_registered_list.py`, `signoff_row_problems` of `src/rubiknetic/g6/g4_freeze.py` and the pattern of
  `s1_compile.sh`; with the fields in the same row the first one refuses; "G4 SIGNED OFF: PASS" alone fails all three.

Not changed: the 2.0 GB memory threshold (prep doc section 3: kept), no repair rule for broken `STARTS.txt` /
`LEDGER.txt` lines (INVALID is reported; RW7 now says so), no change to `run.py` or any frozen file.

## 3. R3: E4A and E7A (commit E, before the scored compile)

Apply `E4A_allowed_tag_sg10_runbook_launcherfix.patch`, then `E7A_runbook_step14_launcher_launcherfix.patch`, each
with `git apply --check` and then `--index`. The patch files stay as they are. `FACT`: both apply on the series tree
and on the merged base. The series does not touch `docs/G4_POST_PILOT_RUNBOOK.md`, so the line numbers are the same on
both. In the same commit, edit `docs/G4_POST_PILOT_RUNBOOK.md`:

| # | Line (after E4A + E7A) | Old | New |
|---|---|---|---|
| E1 | 525 (E4A) | `**Decided (G7, ⟦FILL: DECISION_LOG row⟧):**` | `**Decided (G7, P-212 (6)):**` |
| E2 | 605 (E7A) | `G4_MEM_THRESHOLD_JSON=/tmp/pr2_mem_threshold.json \` | `G4_MEM_THRESHOLD_JSON=/mnt/c/dev/Rubiknetic/experiments/D36_pilot_report/results/pr3_pilot_final_mem_threshold.json \` (the max(PR2, PR3) output of `post_pr3.sh derive`, P-212 (5); `run_scored.sh` reads its `min_free_mem_gb`) |
| E3 | 612-613 (E7A) | `**Decided (⟦FILL:` / `DECISION_LOG row⟧):**` | `**Decided (P-212 (6)):**` (reflow) |
| E4 | 544-546 (step 11; review closure check N8) | ``keep the `⟦OPEN: N-R3-7 result⟧` (cand. line 1185; not blocking, P-187 N-R3-7 a) as an open item`` and, l. 546, ``must be 0 except the one N-R3-7 item.`` | ``replace the `⟦RESULT: N-R3-7 …⟧` item by the run's result or its "had not run at the freeze" text (the candidate's note; section 2.8)`` and ``must be 0.`` (reflow) |

E4 corrects the old runbook's step 11 to section 2.8 (closure check N8; `FACT`: lines 544 and 546 after E4A + E7A, rehearsal part 4). The N-R3-7 line 624 ("fills the one `OPEN` item") is history of the D32 plan and is left.

Two notes:
- If commit E is made before PR3's `derive` has run, E2's file does not exist yet. The runbook line is still correct,
  because the launch comes later. `INFERENCE` (review section F, item 19): if the file is missing, or if PR3 raised the value,
  `run_scored.sh` refuses the start, so it fails safe.
- Optional, not frozen: `experiments/E9_scored_g4/run_scored.sh` header l. 20 and 32 still name `pr2_mem_threshold.py`
  and `/tmp/pr2_mem_threshold.json` as the example. Re-point them the same way in a later launcher-doc edit.

## 4. R4: `APPLY_ORDER.md` (commit M2, with or right after T3)

T3 (P206) changes only row 09 and the script, so the folder's own index would contradict the script. The line numbers
below are after T1-T3; S does not touch this file.

- **l. 10-11.** Old:
  `and **is reviewed before it is applied**: 09 is **AWAITING REVIEW** (note 5), and \`tools/apply_freeze_patches.sh\``
  / `refuses to apply the series while 09 is listed in its \`AWAITING_REVIEW_REAL\`.`

  New: `and **is reviewed before it is applied**: the review is recorded (P-206, 2026-12-20; \`REVIEW_09_PART_D.md\`,
  \`g4-partd-review\` \`d5a0e87\`), and \`P206_release_09_from_awaiting_review.patch\` (merge 2) empties
  \`AWAITING_REVIEW_REAL\` in \`tools/apply_freeze_patches.sh\` (note 5).`
- **l. 79** (note 5 heading). Old: `5. **Part D (09), AWAITING REVIEW (\`FACT\`, …`. New: `5. **Part D (09), reviewed
  and approved (P-206) (\`FACT\`, …`.
- **l. 83-85.** Old: `Before it is applied, the review is recorded and \`09_reason_mapping_D.patch\` is removed from
  \`AWAITING_REVIEW_REAL\` in \`tools/apply_freeze_patches.sh\` in a reviewed commit; if the review rejects it, 09 is
  removed from the series, \`SERIES_REAL\` and this table instead (01-08 do not depend on it).` New: `The review is
  recorded (P-206), and \`P206_release_09_from_awaiting_review.patch\` removed it from \`AWAITING_REVIEW_REAL\` at
  merge 2.`
- Checks:
  - `tools/test_apply_freeze_patches.py` asserts that row 09 contains "P-206" and "P-204 (3)" and not "AWAITING
    REVIEW". The text above leaves row 09 unchanged.
  - The 03R row is unchanged, so `tools/test_freeze_patch_03r.py` still finds its index listing.

## 5. (c) The D-3 smoke tours run before S (the reading adopted; to be stated in the freeze DECISION_LOG row)

**Reading.** At a PR3 PASS the order is:
1. merge 2 + T1-T3;
2. the postmerge checks;
3. the **D-3 smoke tours** (on the merged base, before the series);
4. D45 stage 0 and the GIF;
5. **S** (the series), then the freeze commit P.

P-212 (6)'s phrase "merge 2, the freeze, the D-3 smoke tours … before D45 stage 0" is read as naming the stages of
the freeze path, not as an order that puts S before D-3. The reviewer recommended this reading (review B5, (c)), and
it is approved under P-214.

What it rests on:

| Source | What it says |
|---|---|
| P-210 (3) | D-3 runs "after PR3, on the code to be frozen, all c1, before D45 stage 0" |
| P-201 (3) | "D-3 smoke tours before D45 stage 0" (the post-pilot order, read with "PR2" as "PR3" by P-212 (6)) |
| P-211 (e) | the PREREG rewrite comes after the series. 01R's item 17 says the D-3 smoke "ran … at the code to be frozen **before the scored run**" and calls it "pre-freeze" |
| `docs/G4_ROUND3_CONFIRMATION_SHEET.md` l. 280-288 (On PASS) | 1 merge 2 + R3 patch; 2 postmerge checks; **3 D-3**; 4 D45 stage 0 + GIF; **5 the freeze: 01R, the series with `PR3/s<N>`, the PREREG rewrite** |
| `docs/G4_POST_PILOT_RUNBOOK.md` step list l. 150, 154 | step **9** D-3 smoke tours; step **13** freeze commit |
| `APPLY_ORDER_VARIANT_B.md` l. 17 | S "at the freeze STOP, after the D-3 smoke tours and D45 stage 0" |
| `FACT` (this clone) | `test_fault_smoke_d3.py:277` pins 82, which holds at the series base `d6c3534` and fails after S (85), so the D-3 kit's own tests assume the pre-series tree |

What D-3 covers (review B5; `FACT`):
- D-3 runs on the **controller** code that will be frozen: S touches none of the 41 controller paths, and
  `run_smoke.sh` → `frozen_check.py` (option B) compares controller paths only.
- It does **not** run on the final scoring code, which 01R, 02 and 04-09 change. 01R's item 17 and P-210 (3) say "code
  to be frozen", which is consistent with this.
- Before D-3, `run_smoke.sh` must be re-pointed from `pilot_r2` to `pilot_r3`: kit C3, sheet step 3. This is not a
  freeze-commit item.

## 6. Validation recorded with this list (`FACT`, 2026-12-22, the throwaway clone above, deleted afterwards)

- `bash tools/apply_freeze_patches.sh --check --selfcheck-key PR3/s28163` on `d6c3534`, real mode: **exit 0**,
  **9 × `check OK`** in the order 01R, 02, 03R, 04, 05, 06, 07, 08, 09. The 03R note reads "writes no selfcheck key …
  recorded only". This confirms R1/H1 resolved on the real merged base: main `12eb1ab` contains the `freeze_groups.py`
  move.
- `tools/test_freeze_patch_03r.py` (R1 version, `22794bc`), in four states:

  | State | Result |
  |---|---|
  | series base (03R applies) | 12 passed |
  | `freeze_groups.py` drifted inside 03R's context, indices listing 03R | **exit 1: 1 failed, 3 errors** (the earlier version skipped here) |
  | same drift, with every index listing removed | 8 passed, 4 skipped |
  | after S (03R already applied) | 12 passed, 0 skipped (the earlier version skipped 3 here) |
