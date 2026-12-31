# State of the code for draft v3.1 (revision r2): memory, restart, launcher

2026-12-23, branch `g6-offline-tools`. UNSCORED; NOT IN FORCE. No simulation. Every crash and every memory value in the tests is made up. **`RESUME_ENABLED = False`.**
Answers to the code review: `RESPONSE_REVIEW_V31_CODE.md`. The rule itself: draft v3.1 §5.4 and §6.3.

## Where the rule sits

| Part | Code |
|---|---|
| wait for 6 GB over 10 minutes | `g6_interruptions.wait_stable`, `g6_exec.RunRule.wait` |
| readings every 30 s or 5 s, pause, stop, chained log | `MemoryWatch`, called by `RunRule.wait_for` |
| how the worker ended | `RunRule.worker_exit` |
| what the runner saw, into the registry first | `RunRule.interrupted` (line `run_ended`) |
| cause and consequence | `cause`, `next_step` |
| evidence file | `settle`; if the runner is gone: `g6_exec.py interruption --out DIR --trials FILE` |
| never begun | `void_begins` |
| checks | `problems`, `memory_problems` (integrity check); second version in `g6_rescore._interruptions` |
| no evidence, no opening | `verdict_refusal`, `g6_rescore._no_evidence`, `g6_pose_rescore.unproven_attempts` |
| pauses not counted against the cap | `without_pauses`, `RunRule.recorded` |
| go rule | `g6_go_rule.decide`, applied to the records by `g6_go.py`; a scored start needs its result |
| crash counts at the head of every report | `g6_exec.crash_report` |

## Why a pause cannot change the physics (code reading; bitwise proof AFTER PR3)

The operating system halts the worker process, also in the middle of a step, and later continues with the next machine instruction. Only code that reads the real clock could notice. `seq_tour.run`, the whole
tour, contains no clock call; in the other 11 files checked such calls sit in `main` and `run`, the files' own command-line paths. MuJoCo's compiled code was not read.

## Limits

1. The files cannot show whether a person opened a record by hand.
2. The registry and its heads file can be rewritten together (known limit of v2 §12).
3. "Outside" after a kill is an inference from signal, time and size.
4. If the runner is killed together with its worker, the solve is failed even if the cause was outside.
5. Not built: k on first attempts as its own number, the stop after 10 failures, the camera executor.

## S1 launcher

`s1_compile.sh` looks at no `PILOT_DONE` file. It needs a committed decision-log row with "G4 signed off" and "freeze commit" plus the full hash of an existing commit. It refuses while any G4 or G6 runner or
left-over worker is alive (the same check of workers in `s1p2_compile.sh`).

## Tests (WSL, MuJoCo blocked, one file at a time)

**On the final code (r2): 22 files, 464 passed, 7 expected failures, 0 failed.**

| File | passed | | File | passed |
|---|---|---|---|---|
| review_v31_code (reviewer's tests) | 17 | | rerun | 39 |
| interruptions | 36 | | rerun_no_record_b | 20 |
| v31_rules | 43 | | review2_changes | 20 |
| prereg_draft_v31 | 8 | | review2_g24_ivb | 17, 4 expected failures |
| pose_log | 29 | | prereg_draft | 14 |
| exec | 17 | | dry_verdict | 1 |
| rescore | 31 | | D53 executor | 30 |
| integrity | 61 | | D53 trial_list | 12 |
| futility | 21 | | D53 contract_check | 5 |
| record_order | 9 | | D53 registry | 6 |
| | | | D53 freeze_pin | 16 |
| | | | review_g24_ivb | 12, 3 expected failures |

**NOT RUN on the final code (battery stop):** `runner`, `docs_consistency`, `d53_findings`, `seed_audit`, `compile`, `c13_probe` and the D53 file `s1p2_compile` import or read changed files. They passed on
the version before (`1c3ebe7c`). The other older files (`stats`, `frozen_guard`, `s0`, `ledger`, `c1_only_planning`, three `reliability` files, `reasons`, `stage_solve`, `cost_choice`, `cube`, `adapter_contract`,
`draws`, `pipeline`, `recolour`, `g4_reason_mapping`, `verdict`, `s1_compile`, `prereg_draft_v3`) test code that did not change since they passed there; they were not repeated either.

**First runs that failed on this version, repaired:** one wrong figure in a test (8 instead of 9 %); an edited or cut memory log was not always found. The log is now chained over the whole file.

The older files run with one switch (`conftest.py`, `RESUME_WITHOUT_RULE = True`), because they resume lists without the rule. The tests of the rule and the reviewer's tests run without it.

## Added after the closure check (2026-12-23): `g6_go.py`, crash counts first

`test_d49_go.py` is new. Its end-to-end tests use two solves of six turns with lowered planned numbers; seven real records do not exist yet. On this code passed: go 16, interruptions 36, integrity 61, futility 21,
exec 17, rescore 31, rerun 39, dry_verdict 1, docs_consistency 14 (1 skipped), d53_findings 9, prereg_draft_v31 8, D53 executor 30. **`review_v31_code` was NOT RUN on this code**, by order: one of its tests crashes a real process
(README, last section). That test now runs only on request. The seven files left open above passed in the reviewer's closure check.

## After the review of `g6_go.py` (2026-12-23, second version)

| Finding | Repair |
|---|---|
| W1 second registry | only the registry of the repository counts, for the decision, for a scored start and for every real run; its committed history must be intact |
| W2 signal 15 | every end without a record counts as a failure, except a proven outside crash |
| W3 long solves labelled short | length read from the turns; without "go" only ten-move scrambles may be registered |
| W4 code, settings, hold | in the result, compared at the start. The freeze flips some constants; these one-line switches are left out of the comparison and named in the result |
| W5 later failures | preparation runs after the decision must be named in the registered list; the refusal shows their crashes |
| V1 repair during preparation | `--new-set`: at most two sets, repair named, earlier set reported first, new seeds |
| V2 killed between file and registry line | the same result completes it; another one is refused |
| crash of the re-run | once again after a proven outside crash; otherwise final, "not reproduced" |

**All 13 attacks pass in the suite** (`test_d49_review_go.py`; only the seven marks, their helper, the introduction and one path changed). Two of its tests describe today's behaviour on purpose: a changed code still makes
old runs unusable for a decision (the way out is a new set), and a re-run that crashed by itself is not reproduced.

Tests on this version: go 27, review_go 13, v31_rules 43, prereg_draft_v31 8, interruptions 36, docs_consistency 14 (1 skipped), futility 21, exec 17, dry_verdict 1, rerun 39, integrity 61, review2_g24_ivb 17 (4 expected failures),
rerun_no_record_b 20, d53_findings 9, D53 executor 30. No test that crashes a process was run; `review_v31_code` was not run on this version. Seven real records do not exist yet: check the first real set by hand.

## After the closure check of `g6_go.py` (2026-12-23, third version)

| Finding | Repair |
|---|---|
| Z1 order of work | `PLANNED` in `g6_go.py`: the first set is refused while one planned change is missing. Today all five are missing, so **no preparation solve can start**. The reviewer checks each "True" |
| Y1 nothing outside | every run is announced in the registry, committed and pushed before it starts. The start asks the server (`git ls-remote`). One announcement covers all solves of a list, by name and seed |
| Y2 dead end | the new set compares with every run of the set; an announcement on other code is refused; README has a table with a way out for each refusal |
| Y3 comment as repair | program files are compared by their syntax tree, without comments and introductions. Defect, record and changed function are named and checked. After a "stop" the user's row is needed too |
| Y4 controller | every program file that can run in a solve is compared at a scored start, the frozen G4 files included, and the robot and magnet files by their hashes in the manifest |
| own finding: damaged files | an undecided set may also end without a repair, but only by a committed row of the user |

**Limits.** The push shows that a registry existed before a run started. It does not stop someone who runs a solve with other software and never announces it. The program cannot judge whether a named defect was the real
cause; the reviewer and the user do that. The start was tested with a made-up git server in a temporary folder, not with GitHub from WSL: do that before the first real run.

The four new attacks are in the suite (`test_d49_review_go2.py`); only the marks, their helper, the introduction and one path changed.

Tests on this version, one file at a time, 0 failed: go 34, review_go 13, review_go2 4, v31_rules 43, prereg_draft_v31 8, docs_consistency 14 (1 skipped), exec 17, integrity 61, futility 21, rerun 39, interruptions 36, D53 executor 30.
`v31_rules` and `exec` ran just before the last small change of `g6_go.py` (an announcement belongs to its set). `review_v31_code` was not run, by order. Not repeated: the files that do not touch the go rule.

## After the last closure check of `g6_go.py` (2026-12-23, fourth version)

| Finding | Repair |
|---|---|
| H1 hidden run | every announced preparation solve must be begun with its own seeds, also after a withdrawal. Until then: one failure each and no decision. Only a row of the user excuses a list. The report shows what became of every announced solve |
| P1 planned order refused | a list may be announced as a machine check, before the first preparation list: shown, never counted. The five freeze switches and comments no longer count as a change inside a set |
| H2 approval avoided | every further set needs the user's row, except the camera set. The limit of two sets is gone, because it is no longer needed. A complete set without a result must be named so in the row |
| S1 damaged registry blocks | every entry ever committed must still be there, in its place. Lines that are no entries may go; the report shows them |
| P2 planned code | five more items; ten are missing today, so **no preparation solve can start** |
| S2 server ahead | the refusal says "git pull --ff-only" |
| the user's row | fixed words and a fixed last cell; the last row about the set counts; P-214 and REFUSED do not pass |

**The four differences between draft and program are settled:** machine checks (§5.3, §10), the user after a "stop" (§5.3), ending a set without a repair and withdrawing a list (§5.3), the list of planned code (§10).

**Reviewer's cases** (`review_tests/test_review_go3.py`, left in place): four of the five expected failures pass, only their marks were removed. Two cases stay expected failures:

- `test_P1_the_first_machine_checks_are_not_counted_as_preparation_solves` runs three solves and never says that the first is a machine check. A program that guesses this would let a bad first solve be dropped, and
  `test_no_solve_can_be_added_after_the_planned_number` asks for the opposite on the same input. The reviewer's own proposal, an announcement that says "machine check", is built and tested in
  `test_machine_checks_come_first_are_shown_and_never_counted`.
- `test_FACT_the_users_row_is_read_by_words_only` recorded that a REFUSED row passes. That was the defect. Its line is unchanged and now marked as an expected refusal.

**In the test helper:** the made-up decision log now holds the user's plain yes to a second set, because older cases of the reviewer open one. Without that row they are refused, as the new rule asks.

**Limits.** The program cannot know who wrote a row, only that it is committed and says that the user decided. If two copies of the registry grew apart and both were committed, one of them has to lose entries: that is refused for good,
on purpose. That the same seed gives the same solve was not yet shown for a full solve.

Tests on this version, one file at a time, 0 failed: go 39, review_go3 8 (2 expected failures), review_go2 4, review_go 13, prereg_draft_v31 8, docs_consistency 14 (1 skipped), v31_rules 43, exec 17, integrity 61, futility 21,
interruptions 36, D53 executor 30. `review_v31_code` was not run, by order. Not repeated: the re-run files and the older files that do not touch the go rule. `RESUME_ENABLED` is still `False`.

## After the check of these repairs (2026-12-23)

- **R1:** the announcement stores the solution and the plan's SHA-256. A later list that changes them is refused, unless the user's row excuses the first list. A run counts for its announcement only if they are the same.
- **R2:** a machine check blocks its seed, its draw and the scrambled cube itself, whatever the seed.
- Draft §5.3 and README: G6 is run from one folder and one branch only.
- `review_tests/test_review_go4.py`: only the two marks were removed.

Tests on this version, one file at a time, 0 failed: review_go4 5, go 40, review_go3 10, review_go2 4, review_go 13, prereg_draft_v31 8, docs_consistency 14 (1 skipped), D53 executor 30. `review_v31_code` was not run, by order.

## Closing run of all G6 test files (2026-12-23)

Every D49 and D53 test file and the one G6 file in `tests/` (the solver), one file at a time, one Python process, MuJoCo blocked, `nice -n 15`, at least 6000 MB available before each file.
**54 files, 936 passed, 0 failed, 6 skipped, 7 expected failures.**

- **One failure, repaired.** `test_f3_pin_list_is_disjoint_and_nothing_imports_the_d53_lane` failed on `04c43d5c`. The go-rule work caused it: since `09ed5730` `g6_go.py` imported a git helper from the D53 folder, which the rule forbids.
  The helper now stands in `g6_go.py` itself (`502d4d54`), and the file passes. The test was not changed. The six other files marked `04c43d5c` ran before this repair; none of them uses that helper.
- **Seen on the way:** the new helper read this folder and the real GitHub server from WSL, read-only. The registry does not exist yet, so the comparison with the server is still untested on real entries.
- **Left out:** `test_d49_review_v31_code.py` (17 tests), because it crashes real processes. The other files in `tests/` belong to the cube model and to G1-G4 and are not G6 tests.
- **Skipped by their own switches:** three tests that read files of the second G4 pilot, two long batches, and one check that needs the whole folder in one run.
- **Expected failures:** all seven are older ones about rule G-24 (iv), in the two `g24_ivb` files. None concerns the go rule.

| File | Commit | Passed | Failed | Skipped | Expected failures |
|---|---|---|---|---|---|
| `test_cube_logic_solver.py` | 502d4d54 | 72 | 0 | 1 | 0 |
| `test_d49_adapter_contract.py` | 04c43d5c | 7 | 0 | 0 | 0 |
| `test_d49_c13_probe.py` | 04c43d5c | 11 | 0 | 0 | 0 |
| `test_d49_c1_only_planning.py` | 04c43d5c | 8 | 0 | 0 | 0 |
| `test_d49_compile.py` | 502d4d54 | 13 | 0 | 2 | 0 |
| `test_d49_cost_choice.py` | 04c43d5c | 11 | 0 | 0 | 0 |
| `test_d49_cube.py` | 04c43d5c | 13 | 0 | 0 | 0 |
| `test_d49_d53_findings.py` (after the repair) | 502d4d54 | 9 | 0 | 0 | 0 |
| `test_d49_d53_findings.py` (first run) | 04c43d5c | 8 | 1 | 0 | 0 |
| `test_d49_docs_consistency.py` | 502d4d54 | 14 | 0 | 1 | 0 |
| `test_d49_draws.py` | 04c43d5c | 12 | 0 | 0 | 0 |
| `test_d49_dry_verdict.py` | 502d4d54 | 1 | 0 | 0 | 0 |
| `test_d49_exec.py` | 502d4d54 | 17 | 0 | 0 | 0 |
| `test_d49_frozen_guard.py` | 502d4d54 | 3 | 0 | 0 | 0 |
| `test_d49_futility.py` | 502d4d54 | 21 | 0 | 0 | 0 |
| `test_d49_g4_reason_mapping.py` | 502d4d54 | 43 | 0 | 0 | 0 |
| `test_d49_go.py` | 502d4d54 | 40 | 0 | 0 | 0 |
| `test_d49_integrity.py` | 502d4d54 | 61 | 0 | 0 | 0 |
| `test_d49_interruptions.py` | 502d4d54 | 36 | 0 | 0 | 0 |
| `test_d49_ledger.py` | 502d4d54 | 6 | 0 | 0 | 0 |
| `test_d49_pipeline.py` | 502d4d54 | 13 | 0 | 1 | 0 |
| `test_d49_pose_log.py` | 502d4d54 | 29 | 0 | 0 | 0 |
| `test_d49_prereg_draft.py` | 502d4d54 | 14 | 0 | 0 | 0 |
| `test_d49_prereg_draft_v3.py` | 502d4d54 | 9 | 0 | 0 | 0 |
| `test_d49_prereg_draft_v31.py` | 502d4d54 | 8 | 0 | 0 | 0 |
| `test_d49_reasons.py` | 502d4d54 | 23 | 0 | 0 | 0 |
| `test_d49_recolour.py` | 502d4d54 | 9 | 0 | 0 | 0 |
| `test_d49_record_order.py` | 502d4d54 | 9 | 0 | 0 | 0 |
| `test_d49_reliability_c1.py` | 502d4d54 | 6 | 0 | 0 | 0 |
| `test_d49_reliability_update.py` | 502d4d54 | 7 | 0 | 0 | 0 |
| `test_d49_reliability_update_final.py` | 502d4d54 | 7 | 0 | 0 | 0 |
| `test_d49_rerun.py` | 502d4d54 | 39 | 0 | 0 | 0 |
| `test_d49_rerun_no_record_b.py` | 502d4d54 | 20 | 0 | 0 | 0 |
| `test_d49_rescore.py` | 502d4d54 | 31 | 0 | 0 | 0 |
| `test_d49_review2_changes.py` | 502d4d54 | 20 | 0 | 0 | 0 |
| `test_d49_review2_g24_ivb.py` | 502d4d54 | 17 | 0 | 0 | 4 |
| `test_d49_review_g24_ivb.py` | 502d4d54 | 12 | 0 | 0 | 3 |
| `test_d49_review_go.py` | 502d4d54 | 13 | 0 | 0 | 0 |
| `test_d49_review_go2.py` | 502d4d54 | 4 | 0 | 0 | 0 |
| `test_d49_runner.py` | 502d4d54 | 9 | 0 | 0 | 0 |
| `test_d49_s0.py` | 502d4d54 | 4 | 0 | 0 | 0 |
| `test_d49_s1_compile.py` | 502d4d54 | 39 | 0 | 0 | 0 |
| `test_d49_seed_audit.py` | 502d4d54 | 17 | 0 | 1 | 0 |
| `test_d49_stage_solve.py` | 502d4d54 | 10 | 0 | 0 | 0 |
| `test_d49_stats.py` | 502d4d54 | 3 | 0 | 0 | 0 |
| `test_d49_v31_rules.py` | 502d4d54 | 43 | 0 | 0 | 0 |
| `test_d49_verdict.py` | 502d4d54 | 20 | 0 | 0 | 0 |
| `test_d53_contract_check.py` | 502d4d54 | 5 | 0 | 0 | 0 |
| `test_d53_executor.py` | 502d4d54 | 30 | 0 | 0 | 0 |
| `test_d53_freeze_pin.py` | 502d4d54 | 16 | 0 | 0 | 0 |
| `test_d53_registry.py` | 502d4d54 | 6 | 0 | 0 | 0 |
| `test_d53_s1p2_compile.py` | 502d4d54 | 19 | 0 | 0 | 0 |
| `test_d53_trial_list.py` | 502d4d54 | 12 | 0 | 0 | 0 |
| `test_review_go3.py` | 502d4d54 | 10 | 0 | 0 | 0 |
| `test_review_go4.py` | 502d4d54 | 5 | 0 | 0 | 0 |
| `test_d49_review_v31_code.py` | left out | - | - | - | - |
| **Total, without the first run of `test_d49_d53_findings.py`** | | **936** | **0** | **6** | **7** |

## Planned code that needs no simulator (2026-12-23)

"Built" means written, tested and described in the draft. **It is not reviewed yet.**

| Item | Commit | Stricter reading chosen |
|---|---|---|
| passes on first attempts | `e492df6f` | N is the same for k1 and k. A disagreement between the scorers makes the run RERUN_REQUIRED |
| passes over started trials | `1f000643` | shown without a rate or an interval |
| stop of stage R after ten failures | `853778b8` | "first ten" by the order of the list. A solve without a record counts as failed only if it can never be begun again. A false stop, a stop stated by hand, or solves begun after ten failures make the run INVALID |
| wording: the executor never receives X | `96160089` | the draft also says that the plan file holds X as a note, which the tour program does not read |
| three files on the pinned list | `87b8ae4d` | in a shell file a changed comment counts as a change |
| seed rows | `d4bc0ee4` | entered as "reserved"; the status approves no run and is not edited at the freeze |

**Still missing:** the camera route (waits for G5), the G4 scope words and thresholds (wait for G4's outcome), the time limit inside a solve and the retry budget (wait for the user: `G6_TWO_DECISIONS_G32_G9.md`).
So the program still refuses the first preparation list.

**Known limits**
1. After a stop of stage R the re-run may pick a solve that never ran. With rule a of G-24 (iv) such a run gets no final verdict; rule b (open, V3-8) avoids that.
2. The second scorer checks which solves were begun before the stop; that all ten failed is checked by the first scorer and by the comparison of each solve.
3. (Closed on 2026-12-24, review F2: the list builder accepts the preparation seeds with a decision-log row; the seed table needs no edit.)
4. The test of the stop uses a rule of three solves on six replayed tours; the numbers in the code are ten and thirty.

**Synthetic report:** `results/d10_dry_verdict_2026-12-23.json` is the old one made again with today's code; only the number of compared fields changed (40 to 47). The old report stays, because drafts v1 and v2 quote it.

**Tests on the final code, one file at a time:** every D49 and D53 test file except `test_d49_review_v31_code.py` (it crashes real processes), 54 files: 881 passed, 0 failed, 5 skipped, 7 expected failures (all older, rule G-24 (iv)).

## Repairs after the review of the planned code (2026-12-24)

All seven findings were right. `REVIEW_PLANNED_CODE_2026-12-24.md` holds them.

| Finding | Commit | Repair |
|---|---|---|
| F1 verdict command broken | `3d0ddf8a` | the stop functions stand above the main guard. One test runs the verdict as a program, one checks all command files of D49 and D53; no other file had the mistake |
| F4 a stop for time | `616e33bd` | the runner logs why it ends a solve: memory, pause or time. "Time" is always our own fault and never restarted. A stop without a reason proves nothing. The limit itself is not built |
| F5, F6 | `ea235559` | the reason is gone from the hand-stated ones. A registered list holds one stage, and stage R all 30 solves; asked at the start and by the verdict |
| F3 two long plans | `010f8589` | planned offline (105 and 96 operations) and pinned in `s1_compile.sh`; nothing was compiled |
| F2 seeds | `8c46ff17` | the list builder accepts exactly the seven preparation seeds, and only with a committed decision-log row that approves exactly the seeds of the list |
| F7, comment, rule b | `8952b759` | the page for the user has the corrected rate, its limit and a new recommendation for hanging solves |

**Reviewer's tests:** the marks of F1, F2, F3 and F4 (two cases) are removed; all five pass. `test_FACT_the_stop_can_be_recorded_by_hand_and_then_voids_an_honest_run` recorded the defect F5. Its text is unchanged and it is now an expected
refusal; the new behaviour is tested in `test_F5_the_stop_of_stage_r_cannot_be_stated_by_hand`.

**Open:** no seeds are named for the machine checks (draft §10, step 2). They must be others than the preparation seeds, and the list builder accepts only those.

**Tests on the final code (`8952b759`), one file at a time:** 55 files, 909 passed, 0 failed, 5 skipped, 8 expected failures (seven older ones about rule G-24 (iv), one for F5). Not run, by order: `test_d49_review_v31_code.py`. Two of its cases
ask about a stop by the runner; read against the new code, both should still hold (`INFERENCE`).

## Repairs after the closing check, and the walk through the whole path (2026-12-24)

| Point | Commit | Repair |
|---|---|---|
| C2, C1 | `bcc461b7` | `g6_combined.py --write` writes the verdict of stage S and logs its SHA-256; `--stage-s-verdict` hands it to stage R and its re-runs through both real start paths. The start checks it: last logged verdict of that list, unchanged, stage S, final, a pass, same code and settings. The run records the file. The second re-run is exempt from the 30 solves, and it is declared only after the last check, so a refused start does not use it up |
| F2 | `7ada59f4` | a decision row counts only if it is the only one with its number, says approved without a word that takes it back, and its last cell is the user's own yes (since the last check: see below). The same in the list builder, the real start, `s1_compile.sh` and, for the number, `g6_go.py`. A seed row may name no other seed |
| machine-check seed | `7ada59f4` | `MACHINE_CHECK_SEEDS` holds 52010, with its own words in its own row; `--machine-check` and `--no-pose-log`. The seed table needs no change. This approves no run |
| G-32 | `e353de25` | recommendation "mark only", with the rule for a person. The code needed no repair: cause "unproven", failed, never repeated, the run goes on, one failure in the go rule, counted by the stop of stage R |

**Found by walking the path at the command line** (preparation, go, freeze, stage S, re-run, verdict, stage R, re-run, verdict). Repaired, all in pinned code:
1. No command wrote the full combined verdict to a file; the printed one is shortened.
2. No command handed it to stage R (C2).
3. Every registered start was still refused after the freeze: `execute` did not look at `G6_FROZEN`.
4. Every re-run of a frozen list counted as INVALID, because its one-solve list is not itself pinned. It now counts as pinned if the registered list is.
5. The one allowed second re-run had no command.
6. `g6_go.py --trials` could not be told the base folder of the lists.
7. The stop of stage R was announced as "compute cap".

**Found and still open. None of these files is pinned, so they can follow later without voiding the preparation solves:**
- (Closed on 2026-12-24:) no command built the registered lists; `s1p2_compile.sh` did not cover 52003, 52100-52102 and the registered plans.
- The paused machine check has no command: a person halts and continues the worker with `kill -STOP` and `kill -CONT`.
- While `RESUME_ENABLED` is off, any interruption ends a run for good.
- The runs need a normal checkout: git in WSL cannot read a worktree made by Windows git, and the G4 checks use that git.

**Not walked for real.** Made up in the walk were: the approval and pin gate (tested on its own), the executor and the worker process, the code hashes, the pose check (always "no failure"), the G4 clean-tree check, the
limits of the go rule (2 solves, 99 failures allowed), `PLANNED` (empty), the stage of a solve (by its seed), the 30 solves of stage R (2), the check that registered draws are unused, and one threshold that the old
replayed records do not carry. The walk shows that the commands fit together. It shows nothing about a real solve.

**What closes the last two items of `PLANNED`.** Both stay False until the row below is in the committed decision log on `main`. Then one commit sets the item to True and names the row; no other code changes.
- G-32: `| P-NNN | **G6 G-32: option a, mark only.** No program ends a solve for its time. A person may end one only after 19 h (short) or 37 h (long) and without looking at its results; it counts as failed and is not repeated. | **APPROVED (USER STANDING APPROVAL, P-214)** |`
- G-9: `| P-NNN | **G6 G-9: option a, the retry budget stays 3 per solve.** To be looked at again after G4's scored tours and before the first preparation solve. | **APPROVED (USER STANDING APPROVAL, P-214)** |`

These two rows start nothing, so the standing approval is enough for them (`d53_common.planned_decision_problems`). The user has not answered on them one by one; the rows must not say so. If the user chooses otherwise, code must be built first, and the item stays False until it is tested.

**Reviewer's tests:** the marks of C1 and C2 are removed; both pass. `test_F2_FACT_loose_rows_that_still_pass` (three cases) recorded the loose rows. Its text is unchanged and it is now an expected failure; the new behaviour is tested in
the D53 file for the list builder.

**Tests on the final code, one file at a time:** 56 files, 940 passed, 0 failed, 5 skipped, 10 expected failures (seven older ones about rule G-24 (iv), three loose rows). One failure on the way: the walk test first stood in the D49 folder,
which may not import the D53 folder; it was moved and both files were run again. Not run, by order: `test_d49_review_v31_code.py`.

## After the last check (2026-12-24)

| Finding | Repair |
|---|---|
| L1 | a registered list that the freeze does not pin, or a registered start while `RESUME_ENABLED` is off, is refused before the list is used up. Preparation lists, machine checks and both re-runs start as before |
| L2 | after an interrupted second re-run the message and the README name `g6_rerun.py run` |
| L3 | the decision page and the draft say what the rule for a person cannot do. Counting the operations that had already failed is only a proposal: the programs do not know that number while a solve runs |
| L4 | every list that runs solves (machine checks, preparation, stages S and R, re-runs) needs the user's own yes to that list. The standing approval, a condition, or a missing last cell is refused. `s1_compile.sh` asks for the same last cell |
| L5 | the list of stand-ins above is complete; the code no longer says "checked and not trusted": a hand-made verdict with a hand-made log line would be accepted. It stays visible |

**The exact rows that pass** (one number, one row; a withdrawal is written into the row itself, because one in another row is not seen):
- a run: `| P-NNN | **G6: run approved; registered list SHA-256-OF-THE-LIST** | **APPROVED (USER DECISION yyyy-mm-dd)** |`
- the seeds of a preparation list: `| P-NNN | **G6: preparation seeds 52000, 52001, 52002 approved** | **APPROVED (USER DECISION yyyy-mm-dd)** |`
- the seed of the machine checks: `| P-NNN | **G6: machine-check seeds 52010 approved** | **APPROVED (USER DECISION yyyy-mm-dd)** |`

These words anywhere in the row refuse it: open, pending, proposed, proposal, await, undecided, not yet, conditional, in principle, unless, subject to, standing approval, and every word that takes an approval back.

(Closed on 2026-12-24:) `s1p2_compile.sh` now follows the same rule for its row.

**Reviewer's tests:** the marks of the three cases of L1 are removed because they pass. The case of L2 stays an expected failure: the same command is still refused, and the message now names the right one. Eight cases that recorded the
old behaviour (one of L1, seven of L4) are now marked "no longer so"; their text is unchanged. In `test_d49_review_planned_code.py` the last cell of the made-up good row was brought up to the new rule; every row that had to be refused still is.

**Tests on the final code (`663a6baa`), one file at a time:** 57 files, 978 passed, 0 failed, 5 skipped, 19 expected failures: seven older ones about rule G-24 (iv), eleven recorded behaviours that no longer hold (three loose rows, eight above),
and the case of L2. Not run, by order: `test_d49_review_v31_code.py`.

## The registered lists and the other seeds (2026-12-24)

| Piece | Where | Commit |
|---|---|---|
| builder of the lists of stages S and R | `g6_registered_list.py` (D53 folder) | `2afc2401` |
| independent check, no shared code, numbers copied from the draft | `g6_list_check.py` (D53 folder) | `2afc2401` |
| compile launcher for 52003, 52010, 52100-52102 and the registered plans of route paper; plan files only for approved seeds | `s1p2_compile.sh`, `s1p2_preflight.py` | `7a7ef2ec` |
| open values and disagreements, for the user | `G6_OPEN_CHOICES_LISTS_2026-12-24.md` | |

**No pinned file changed** since `7e63aecb` (compared by name with all 111 files that the go rule compares), and none of the new files is on that list.

**The walk** now builds both registered lists with the real command. **Still a stand-in there:** route paper with replayed plans (camera lists cannot be started), the draw rule and the seeds of the replayed tours, the missing origin note
of their plans, the two rows of the decision log, and everything named under "Not walked for real" above. The independent check is therefore run on finished camera lists of test draws, not on the lists of the walk.

**Not done:** nothing was compiled; no scramble of a preparation or registered seed was computed.

**Tests, one file at a time:** 18 files, 417 passed, 0 failed, 1 skipped, 12 expected failures (all older). The other D49 files were not run again: no program file they use has changed since their last full run (978 passed).

## Follow-up on the open choices (2026-12-24)

Commit `201f268e`: preparation lists use the caps and marks of the draft (point F); draft r11 on compiling during the run (C); `g6_pipeline.py spec` refuses G6 seeds (H; the only pinned file changed); exact words for the G5 sign-off (I).
The builder of the registered lists now also asks for exactly one sign-off row that begins with the fixed words and ends with the user's own yes. On paper only: `G6_CAMERA_ROUTE_RUNNER_DESIGN.md` (A, B, D), `G6_DECISIONS_FOR_USER_2026-12-24.md`.

**Tests, one file at a time:** 22 files, 391 passed, 0 failed, 5 skipped, 12 expected failures (all older). They are the files that use the changed programs or read the changed documents, except `test_d49_review_v31_code.py`, not run by
order. The other files were not run again. Nothing was compiled; no real plan file was made with either command.

## The camera route, first half (2026-12-24)

**Half done.** The part of the runner that needs no G5 is built and tested with stand-ins; `PLANNED` still says False for the camera route, and no preparation solve can start.

| Built | Still missing (waits for G5) |
|---|---|
| lists without plans; the route in the pinned SHA-256; an unknown route is refused | the tour that pauses for pictures and takes its plan in the middle (W-6, W-15) |
| reading, plan and start written once and logged in order by the runner | the painted model, the reader, the join of two views |
| both checks and both scorers; a failed start as a failed solve with its reason | a solver and planner for up to 20 turns from the reading alone (choice K) |
| repeat run and restart read again | the compiler for such a plan, also from the grasp after a second view (W-14) |
| the real start asks for the five parts and for "G5 SIGNED OFF: PASS", and refuses stand-ins | the file guard around reader and planner; the G5 files on the pinned list; practice lists with cameras (choice N) |

**Pinned files changed** (no preparation solve exists, so nothing is voided): `g6_exec.py`, `g6_integrity.py`, `g6_rescore.py`, `g6_verdict.py`, `g6_reasons.py`, `g6_rerun.py`, `g6_go.py`, `g6_draws.py`, `g6_camera_start.py`, `s1_compile.sh` (D49); `real_start.py`,
`d53_common.py` (D53); `src/rubiknetic/g6/g4_freeze.py`. **New on the pinned list:** `g6_camera_run.py`, `g6_camera_g5.py` (now 113 files).

**The sign-off row of G4:** all three checks (freeze pin, `s1_compile.sh`, list builder) accept exactly the text agreed in `FREEZE_COMMIT_EDITS.md` section 2.10 (`ad2f1dd7`) and refuse "NOT signed off", "SIGNED OFF: FAIL" and a row without the full commit. Before, two of
them accepted a row that said "signed off" and "SIGNED OFF: FAIL" together.

**Tests on the final code, one file at a time:** 59 files, 1087 passed, 0 failed, 5 skipped, 19 expected failures (all older). Not run, by order: `test_d49_review_v31_code.py`. Nothing was simulated, rendered or compiled.

## After the independent review of the camera route (2026-12-24)

`REVIEW_CAMERA_ROUTE_2026-12-24.md`; the reviewer's cases are in `../D53_g6_s1_tools/test_d53_review_camera_route.py`. I agree with every finding.

| Finding | Repair |
|---|---|
| H1 | the guarded separate process is the sixth part of `g6_camera_g5.py` and part of the `PLANNED` item. Reader and planner can be reached only through it. A start with any five of the six parts is refused in both modes. **Interface and refusal only; the guard is built after G5** |
| M1 | both checks compare the readings of the two attempts, each with its own code |
| M2 | every picture is kept before it is read; both checks compare its hash. Disk space: `G6_CAMERA_ROUTE_RUNNER_DESIGN.md`, section 6 |
| M3 | the exact names of half-written files are allowed in an attempt without a record, and every verdict lists them. Any other foreign file still makes the run INVALID |
| M4 | one rule for all three checks: the last row that begins like a sign-off must be the one agreed text, with the full commit and the user's yes; its number is used once; no later row takes it back. The same for G5. The agreed text was compared byte by byte with `FREEZE_COMMIT_EDITS.md` section 2.10 (`ad2f1dd7`) |
| K, N | go ahead under P-214, not as an answer of the user; draft r12. The solver is not built |
| L1 | the same line is never written twice; another file under the same question is an error |
| L2 | the worker looks once more before it gives up |
| L3 | a request has one fixed form, `robot_belief` holds numbers only, a PNG keeps only its pixels; the text says that the leak search is a help, not a proof |
| L4 | the second check looks at the pose log as well |
| real processes | `test_d49_camera_processes.py`, cases (a) to (f), skipped by default; run once on 2026-12-24 (P-229, last section of this file) |

**What remains of M4:** a later row that takes the sign-off back is found by words ("superseded", "withdrawn", "no longer" and similar), because such a row has no agreed text. A row in other words would be missed.

**Reviewer's cases:** the marks of all 20 are removed because they pass. One line was changed: the freeze pin is now asked with the whole log instead of its first line, as the pin itself does. Two cases that recorded the old behaviour (names inside the stand-in's pictures; the second check without the
pose log) are marked "no longer so"; their text is unchanged. In the older probe file two made-up rows were completed; one of its cases has failed since the rule about the last cell (`40c845fb`; read from the message, not run on the old commit), unnoticed, because that folder was not in my test runs.

**Found on the way:** `src/rubiknetic/cube_solve` was not on the pinned list, although the camera start uses it. It is now.

**Pinned files changed:** `g6_camera_run.py`, `g6_camera_g5.py`, `g6_camera_start.py`, `g6_exec.py`, `g6_integrity.py`, `g6_rescore.py`, `g6_go.py`, `s1_compile.sh` (D49); `d53_common.py` (D53); `src/rubiknetic/g6/g4_freeze.py`. New on the list: the three files of `cube_solve` (now 116 files).

**Tests on the final code, one file at a time:** 62 files, 1162 passed, 0 failed, 9 skipped (4 of them the real-process cases), 21 expected failures (19 older, 2 "no longer so"). Not run, by order: `test_d49_review_v31_code.py`. Nothing was simulated, rendered or compiled.

## After the closing check of the repairs and the review of the solver (2026-12-24)

`REVIEW_CAMERA_REPAIRS_AND_SOLVER_2026-12-24.md`; the reviewer's cases are in `../D53_g6_s1_tools/test_d53_review_camera_repairs.py`.

| Point | Done |
|---|---|
| A1 | a later row never takes a sign-off back; only a change of its own row does. A second row that begins like a sign-off is still refused. The words give a printed warning only. The same in the freeze pin, the list builder, the compile launcher, and for G5. The rule stands beside the agreed text in `G6_OPEN_CHOICES_LISTS_2026-12-24.md`, section 4 |
| B1 | proposed limits 10,000,000 and 12,000,000 steps; the document says that the first limit had been read off its own evidence. **One thing does change with the larger second limit:** a state that needed a second or later direction can get another solution. Measured later on all 500 stored states: all solved, 28 of these 66 got another solution, the other 472 none |
| B3 | a practice solve of a camera list counts by the kind of its draw. The planner cannot know the kind: it stands in no request, and other lists with the same pictures give the same bytes |
| a start read as solved | a failed solve with the reason `start_read_as_solved`, only for the start; the solver is not asked. The list check refuses a registered scramble that is a solved cube |
| pinned list, seeds | `reading_solver.py` is pinned (now 117 files) although it is not connected yet; rows for the draws 885000-885999 and 886000-886099 |
| B2 | not built; open choice O |
| case (f) of the real-process tests | written, off by default, **not run and not even loaded** |

**Reviewer's cases:** the three cases of an honest later row pass, their mark is removed. The seven cases that wanted other words to take a sign-off back stay expected failures, because the point was settled the other way, as the reviewer proposed. Marked "no longer so": the reason of a start read as
solved, and two cases of the earlier review in which a later row took the sign-off back. No text of a case was changed.

**Pinned files changed:** `g6_camera_run.py`, `g6_camera_start.py`, `g6_go.py`, `g6_integrity.py`, `g6_rescore.py`, `seed_audit.py`, `s1_compile.sh` (D49); `d53_common.py` (D53); `src/rubiknetic/g6/g4_freeze.py`. New on the list: `src/rubiknetic/g6/reading_solver.py`.

**Later the same day:** the 19 test files that had not been run on the final code were run: 240 passed, 0 failed, 2 skipped, 3 expected failures; nothing had to be repaired. The solver study was made again with the new limits (`READING_SOLVER_2026-12-24.md`).

## Ready for the long planner (2026-12-24)

Read: D61 on `g5-plan-from-camera` (planner `fcccb9a3`). Nothing is connected, nothing of it was copied, nothing was compiled.

| Piece | Where |
|---|---|
| second way into the compile driver, for a plan made from a reading: no draw, scramble, seed or length of the scramble; hold c1 only; names the reading and the planning result; the frozen planner must give the same steps; switched off (`READING_COMPILE_ENABLED`) | `g6_compile.py`, `compile_from_reading` |
| the reasons of a planner that stops, in both checks and in the verdict; its own words are kept in the report (`detail`) | `g6_camera_start.PLANNER_STOPS`, `g6_rescore._STOPS` |
| files, processes and merge order for the connection; cost of long plans; the limit of 400 | `G6_CAMERA_ROUTE_RUNNER_DESIGN.md`, sections 7 and 8 |

The first way into the compile driver, for lists with a known scramble, is unchanged; its tests are too. **The one "length" that is allowed** is the solver's own: the number of turns it found.

**Pinned files changed:** `g6_compile.py`, `g6_camera_start.py`, `g6_camera_run.py`, `g6_camera_g5.py`, `g6_rescore.py`.

**Tried once by hand, not a test:** three plans made by the real wrapper of D61 (made-up readings, solutions of 10, 20 and 20 turns, 45 and 90 operations, a made-up solver) went through `compile_from_reading` with a made-up compiler; `g6_camera_run.outcome` says RUN for each.

## After the independent review since `c171a31d` (2026-12-24)

`REVIEW_G6_SINCE_C171A31D_2026-12-24.md`; the reviewer's cases are in `../D53_g6_s1_tools/test_d53_review_since_c171a31d.py`. I agree with every finding.

| Finding | Repair |
|---|---|
| F1 | the compile launcher reads the committed log of `HEAD` only, like the list builder and the freeze pin; no falling back to `main`. **The same for its approval row** (not asked for: until now even a row in the uncommitted working copy counted there) |
| F2 | a camera practice solve is short only if its draw is a ten-turn scramble, long only for a random state; anything else counts as "between". Asked after the run, on the runner's side only |
| F3 | closed lists for every value of a plan made from a reading; cost, counts and edges must be those of its steps; bytes that are not in the fixed form (a field twice) are refused |
| F4 | the switch is asked whatever was loaded before |
| F5 | choice P counts the sum of the plans' own times, without logged pauses (round 3: 3.4 h, not 8.0 h). The caps 12, 9 and 60 h were computed in that way and stay. Choice Q now has two separate cases and says that counted solves get the further tries in the second one |
| F6 | only the digits 0 to 9, spaces and tabs count, in Python as in the shell; the shell rule no longer depends on the language of the system (found while testing: a wide space counted there only, the old long s in Python only) |
| F7 | 45 tries for 28 operations; about 153 for 95 |

**Reviewer's cases:** all 14 marks are removed because they pass. His set-up for the second way into the compiler now switches it on, because the switch is asked first; without that line the cases would pass for the wrong reason. The case that recorded "an innocent name changes nothing" is marked "no longer so".

**Pinned files changed:** `g6_go.py`, `g6_compile.py`, `g6_camera_start.py`, `g6_rescore.py`, `s1_compile.sh` (D49), `d53_common.py` (D53), `src/rubiknetic/g6/g4_freeze.py`.

**Long planner at `80babf9f`:** its new stop `planner_files_changed` is in both tables under the same name, so the report shows that our own setup was at fault. It is a failed solve in N like every other stop.
Findings F6 and F7 of `REVIEW_REPAIRS_2026-12-24.md` (D61): F6 is closed by the lists of F3 above; in addition the cube in `read_state` must be the one that the solution solves. F7 was withdrawn by its reviewer (`34cad01a`): an error after the reading already fails the solve, `MemoryError` and `OSError` too.

**The planner's three data files (`reach.json`, `graph.json`, `coverage_coax_L6.json`) are now pinned for every list,** also for lists compiled beforehand. `FACT`: the three values, and those of the two program files, equal the long planner's at `80babf9f`.
- They stand in the pinned list (now 120 files) and as `planner_data_sha256` in the compile summary, in the registered list (part of its SHA-256) and in the run's manifest. The summary's values are measured after the last plan.
- Refused with another file or without the values: compiling (both ways in), loading a list, the start. Both checks make a finished run INVALID; `g6_rescore.py` has its own copy of the values and reads the files itself; `g6_list_check.py` compares the list with its own copy.
- A camera list needs no values, because its plans are made later, but the files on disk are compared at its start all the same.
- Tests: `test_d49_planner_data.py`. Pinned files changed for it: `g6_draws.py`, `g6_integrity.py`, `g6_exec.py`, `g6_rescore.py`, `g6_compile.py`.
- Limit: a file changed while compiling and changed back before the last plan is not noticed.

**The reviewer's four sign-off cases** skip themselves in WSL unless git can find the repository (the worktree names it by a Windows path). They were run separately with `GIT_DIR` set: 4 passed.

## The guarded process is merged (2026-12-24), still not connected

Branch `g6-guard-review` (`6ab4a524`). Page: `G6_GUARDED_PROCESS_2026-12-24.md`; review with its closing check: `REVIEW_GUARDED_PROCESS_2026-12-24.md`.

- **Pinned** (now 124 files): `g6_guard.py`, `g6_guard_child.py`, `g6_guard_probe.py`, `g6_guard_no_generator.py`. No other pinned file loads them.
- **The gate** names it as the sixth part, "built, not connected"; the other five still say "G5 has not delivered". `run_guarded` refuses; the camera item of `PLANNED` and `RESUME_ENABLED` are False.
- **Does the interface fit?** Yes, tested on the whole way with stand-ins and, for the planner, with the real one. Three things were missing and are added: a failure of the guard has its own reason in both checks (before: only "harness"); a connected guard is asked for its barriers before every start; the gate no longer says that G5 owes our own part.
- **R1 to R3** of the closing check are repaired; the four strict expected failures are normal tests, their text unchanged.
- Pinned files changed for it: `g6_camera_g5.py`, `g6_camera_run.py`, `g6_camera_start.py`, `g6_reasons.py`, `g6_rescore.py`, `g6_integrity.py`.
- **W1 to W4** of the reviewer's check of the merged state (`76ee65ca`) are repaired: the real program is tried once before a start; only the guard itself is accepted in its place; its inside is compared before every call; halts of the worker are not counted, the program's processor time always is.
  The six strict expected failures are normal tests, unchanged. The made-up readings are pinned too (now 125 files). Still not connected.

## A runner that dies while its worker returns a tour (P-229, 2026-12-24)

The approved run of `test_d49_camera_processes.py` on `0f461e54`: (a) to (d) and the set-up passed, **case (f) failed.** Read from the kept folder, nothing was run again.

**What happened**
- `FACT`: the runner died as ordered. The file `died` was written at 09:52:01, just before its own kill; the registry ends with `camera_start`; there is no record and no line after it.
- `FACT`: two processes were left, the worker and the small helper of Python's multiprocessing. Both had inherited the output of the runner.
- `FACT` (Python's source, and a test): a worker gets **both** ends of the pipe for results. So the system never reports a missing reader, and writing 4 MB waits for ever. `INFERENCE`: the worker hung there until the test ended it 170 s later; no trace of its last call was kept.
- The test waited for the END OF THE OUTPUT, not for the end of the runner. That is why it saw no exit code.

**So two faults: one of the test (the waiting) and one of our program (the worker outlives its runner).**

**What it would have meant in a real run** (`INFERENCE`, read in the code)
- The user sees only that the command ended ("Killed"). With a pipe behind it (`| tee`) even that is missing: the line hangs. `run_logged.sh` ends such leftovers after two seconds; it does so only if it is alive itself.
- A runner usually dies in the middle of a tour. The worker then went on simulating for up to 12 hours, with 0.7 to 1.1 GB and **without anybody watching the memory**, and hung for good at the end.
- The next start refuses and asks for the evidence first; the evidence command names the leftover processes and the command that ends them. That was right and stays.
- The solve counts as the rule says: interrupted, cause "unproven", failed, never begun again; the other solves go on.

**Repair**
- `g6_exec.end_with_runner`, the first thing in every worker: a thread that waits for the end of the runner and then ends the worker within a second. Nothing is lost by it, because the solve has failed already. The thread touches nothing of the tour. Not covered: a worker that is halted by a memory pause at that moment; the evidence command names it, as before.
- The test writes the output into a file and waits for the process itself. Case (f) now asks that the worker ends by itself.
- `test_d49_runner_gone.py`: 7 tests with a made-up runner, among them the hang itself; no Python process is started.

**Still to be shown with real processes:** case (f). The repeat was refused, so this stays open. The normal way with real workers passed on `03d68627` (`test_d49_exec.py`, 17 passed). Reason that had been given for a repeat: "Case (f) failed because a worker outlived its dead runner and the test waited for its output; both are repaired, and only real processes can show that the worker now ends by itself."

## Gap check and practice lists with cameras (2026-12-24, not reviewed)

- `gap_check.py` (P-239): D62's measuring program unchanged, one word for each plan, never "ok" for what was not measured. Rule as a proposal: `GAP_RULE_PROPOSAL_2026-12-24.md`. Pinned file changed for the wording: `g6_compile.py` (two notes).
- `../D53_g6_s1_tools/g6_practice_camera_list.py`: the lists S1, its two repeats, P, L and the machine check for solves with cameras. Everything is fixed by the draft; without `--out` it shows only what is missing. It writes no scramble before the planned code is finished, the camera route is connected, G4 is signed off and the user's row
  names exactly these seeds. No scramble of the plan's own seeds was made for its tests. No pinned file uses it.

**After the review `298c1b51` (gap check NOT READY, rule READY WITH CHANGES, list builder READY):** every point was checked and is right; all are repaired, not reviewed again.
- **G1** a plan must be whole, genuine and named by a list before its gaps count (`whole`, `fits`, `meant` in `gap_check.py`); 40 damaged plans refused, 300 of 300 small changes found. **G2** codes from 10 on, a crash has its own. **G3** the stand is compared too. **G4, G5** `NEAR` below 5 mm; a touching or near plan stops the registration.
- **L1** the user's row must name the one list. **L2** the common 60 hours are added up by hand; the draft says so. **L3** reason of choice R corrected.
- Pinned file changed: `g6_compile.py` writes the SHA-256 of every plan file into its summary.

## The compiler's guarded process, stage 1, and the registration conditions (2026-12-24)

- Guard for the compiler: `G6_COMPILER_GUARD_2026-12-24.md`. Built with a stand-in; the real compiler and MuJoCo were never started in it. Not connected, not reviewed.
- Second look of the gap check, G6 and G7: lists for counted plans name turns and commit; the registration step stops on touching, near and not measured plans. Not built: L4 (low), the pose log among the words of a row.
- Found in the gap check while doing this: a **second** list that named no plan was passed over in silence; two lists that gave one plan to two cubes were accepted. Both are refused now.
- Pinned files changed: `g6_compile.py` (names its commit in the summary, two halves), `g6_guard.py`, `g6_guard_child.py`, `g6_integrity.py`; new on the list `g6_compile_inside.py`.

**After the review `27331c66` (2026-12-25; second look open):** W1, W2, W4, G1, G2, G3 repaired, W3 written down; two outdated skips in `test_d49_compile.py` and one in `test_d49_seed_audit.py` are switched on and pass. The guard names a forbidden call from the kernel's log.
- Compiler and robot model were loaded once outside the guard for the list of files; no plan, no step. The start inside was not made.
- A list of compiled plans now carries `gaps`; the pinned list has `gap_check.py`.
- Pinned files changed: `g6_guard.py`, `g6_compile.py`, `g6_compile_inside.py`, `g6_camera_start.py`, `g6_camera_run.py`, `g6_camera_g5.py`, `g6_rescore.py`, `g6_integrity.py`, `g6_exec.py`, `gap_check.py`.

**After the second look `65d31f8a` (2026-12-25):** the clock (S1) and three more points of its kind are repaired; G2 asks for all 14 geometry programs; the short start keeps its result in a file. `G6_COMPILER_GUARD_2026-12-24.md`, section 7. Pinned files changed: `g6_guard.py`, `g6_guard_child.py`, `g6_compile_inside.py`, `gap_check.py`. For reader, solver and planner nothing changes.

**After the failed start (P-250, 2026-12-25):** `E1_scored/run.py` is on the list, private files lie where the model looks, and `g6_compiler_reach.py`, `g6_compiler_rehearsal.py`, `g6_compiler_standin.py` find a missing file before a start (page, section 8). The guard and all pinned files are unchanged.

**After the fourth look `2277faec` (ready for a second try):** `g6_mujoco_tiny.py` and `g6_mujoco_tiny_inside.py`, a tiny test of real MuJoCo in the guard with a made-up model; prepared, not run (page, section 9). No pinned file changed.

**2026-12-26 (P-253):** tiny MuJoCo test in the guard SAME, second real start of the compiler LOADED with the same numbers: `G6_COMPILER_START_RESULTS_2026-12-26.md`. No program changed.

**Run A prepared (2026-12-26, not run, not allowed):** `g6_compile_one.py`, `g6_compile_one_inside.py`, `G6_COMPILE_ONE_PLAN_2026-12-26.md`. Pinned file changed: `g6_guard.py` (halting when memory is short, off unless asked for).

**After run A (P-263, 2026-12-26):** a finished plan is not lost if the disk refuses its file; run B prepared (`g6_run_b.py`, not allowed). New, not connected, not reviewed: the reading at the end of a solve, first part (`g6_camera_end.py`, `G6_END_READING_2026-12-26.md`). No pinned file changed.

**Two long plans prepared (2026-12-26, not run, not allowed):** `g6_compile_long.py`, `g6_compile_long_inside.py`, `g6_long_window.sh`, page `G6_LONG_PLANS_2026-12-26.md`. No pinned file and nothing of runs A and B changed.

**After the review `00312fa5` (2026-12-26):** run B takes 528163 and 528165; kept plans are written in one move and checked by checksum. Long plans: D64 is out, a finished plan can be judged later, both compiles first, 6.5 hours for each, CHECKS DISAGREE has a code of its own. Drafts of the two questions: `G6_QUESTIONS_DRAFT_2026-12-26.md`. Nothing was run.

**After the second look `8a0f205d` (2026-12-26):** one window only (lock of the kernel), seen by the aiming launcher through `replay_g6_compile.py`, NOT MEASURED (54) apart from GAPS BAD, a finished plan survives a signal while it is written. Nothing was run.

**The runner's memory rule and the compiler (2026-12-26, read in `267d8fa6`):** `g6_interruptions.py` counts, halts, continues and ends the guarded process together with the worker, and writes down what it saw of it. `test_d49_guard_memory.py`; `G6_COMPILER_GUARD_2026-12-24.md`, section 7.

**After the review `267d8fa6` (2026-12-26):** one rule for what is reported, printed at the end of every window; later steps ask again for 10 minutes before they are refused; a guarded process that is still halted goes on at the next normal reading; two open points for question 6 (draft §5.4). `test_d49_one_window.py` was changed and is **not run**: barred until it is read and the aiming runs are over.
