# Independent review of the freeze fixes after the PR3 rehearsal (2026-12-22; `PROPOSAL`; UNSCORED; nothing applied)

Reviewed: `g4-freeze-r3` `92a5062..0aebc32c` and `g4-post-pr3-plan` `7141260..675abc59`, against `main` `49cac47f`.
The reviewer is an AI assistant that did not write the reviewed files. Written while PR3 was running
(`pilot_r3/logs/PILOT_DONE` absent) and without reading anything under `pilot_r3/run/` or `pilot_r3/logs/`.
Labels: `FACT` (observed here), `INFERENCE`, `PROPOSAL`.

## Verdict: READY WITH CHANGES

The patches are sound: SC1_01 at merge 2 gives the identical tree, no controller, G1 or G2 path is touched, FC1 and
FC2 do what they say, and no route to a false PR3 PASS was found. The **procedure around them** is not ready. Two of
the six blockers (2 and 6) are not closed as written, blocker 3 is only partly closed, and the compute-cap decision is
scheduled after the freeze, when it can no longer be changed without a second freeze commit. None of this affects
the running PR3 or its reading.

## Findings, by severity

| # | Severity | Where | Finding | Fix (`PROPOSAL`) |
|---|---|---|---|---|
| 1 | High | `FREEZE_COMMIT_EDITS.md` 2.0 steps 1 and 3; runbook P13 l. 489-490; `post_pr3.sh` l. 556-558 | The check "staged tree equals RB" (`git diff --cached --quiet RB --`) will always fail in the real sequence. `FACT`: (a) with RB made as step 1 says (S + SC1b, no FC), it exits 1 even if `main` has not moved, because step 3 has also staged FC1 and FC2; the runbook's P12 has a different RB (with FC). (b) With RB as in P12, one decision-log row and one D-3 file committed on `main` also give exit 1. Between P12 and P13 `main` always gains D-3 and D45 records, the P9 row and the freeze row. The text then says "stop, the review branch was made on another base". Part 2 passed only because its `main` never moved | One RB definition (with FC1, FC2). Compare only the paths RB changes: `git diff --cached --quiet RB -- $(git diff --name-only RB^ RB)` (exit 0 in the same test), and also require that `main` has not changed the two PREREG files since `RB^` |
| 2 | High | `FREEZE_COMMIT_EDITS.md` 2.0 step 1 (l. 43); runbook P12 l. 462-463 and 473 | The review branch is made with `git switch -c g4-rev3-rewrite main`, no worktree named, and P12 "can overlap P5-P11". Run in the main checkout, this puts series S into the tree that D-3 or D45 is running from. `FACT`: the runner starts one **spawned** process per tour, which imports `run.py` again from disk, and S changes `run.py` and `criteria.py`; `frozen_check.py` refuses after S, so a D-3 resume would also be refused. The result would be D-3 records made partly by other code | Say `git worktree add <new folder> -b g4-rev3-rewrite main`, and run the patch script there with Git Bash (`INFERENCE`: WSL git cannot follow a Windows worktree's `.git` file). State that the main checkout never leaves `main` between P5 and P13 |
| 3 | High (before the filter is applied) | `tools/project_jobs.sh` l. 16-20; LS1-LS4 | The filter can miss a real Rubiknetic job. `FACT` (synthetic proc folder): `python -B experiments/D41_rca_replay/replay.py` with an activated venv and a working directory in a scratch clone whose path has no "rubiknetic" is **dropped**. Without the filter it is caught. The proposal's residual risk names only a system Python under `/tmp`; the scratch clones used today have such paths | Also keep a process whose `/proc/<pid>/maps` contains `/.venvs/rubiknetic/` or whose `VIRTUAL_ENV` names it; keep it if `maps` cannot be read. Add this case to the tests |
| 4 | High (older than these commits, but the proposal keeps it) | LS1-LS3 context lines ("The patterns are not changed") | The launcher patterns themselves miss this project's MuJoCo jobs. `FACT`: the D-3 pattern does not match `replay_pr2.py`, `replay_pr3.py`, `make_tour_gif.py`, `dev_compile.py`, `after_pilot_queue.sh`, `freeze_tests.sh`, `run_scored.sh`, a pytest run, or a spawn worker whose parent has died (`python -c from multiprocessing.spawn ...`). `run_pilot.sh` l. 107 already has a wider pattern. The stray pytest run disclosed in the draft rows is exactly this case | With the project filter in place, use the queue's stronger check in every launcher: any project process with `libmujoco` mapped refuses, plus `run_pilot.sh`'s wider pattern with `pytest`, `run_scored`, `freeze_tests`, `run_candidate` and `dev_compile` added |
| 5 | High (decision) | draft row 4 (4); `PROPOSAL_LAUNCHER_PROJECT_SCOPE.md` section 3; runbook G-24 | The compute-cap check is placed "before the scored launch", which is after the freeze. `COMPUTE_CAP_H` is in frozen `run.py` and in PREREG section 6. With F2, stopping at the cap turns a run with **no failed tour** into a final NOT PASSED. See question 7 | Decide before the freeze, from PR3's walls (options below) |
| 6 | Medium | `fill_check.py` l. 18, 35-38 | It exits 0 on several wrong states (question 4). The worst: if the candidate is never copied over the frozen draft (blocker 3), it still exits 0, because today's draft has no marker | See question 4 |
| 7 | Medium | `ROWS_AFTER_PR3_DRAFT.md` section 7; `FREEZE_COMMIT_EDITS.md` 2.6 L1-L6 | "No other row covers them" is wrong for O-5 A and F2. `FACT`: P-202 (2) (user, 2026-12-19) approved "the recommended freeze-edit set (`docs/G4_FREEZE_EDITS_PROPOSAL.md` Appendix B ...)", and that set lists **E2A** (O-5 A), **R33A** (F2) and **E9A** (the acknowledged seed-search entry). No row *names* them, so the author's grep is right but the conclusion is not | Fill L1-L6 with "P-202 (2) (E2A / R33A / E9A)" plus the freeze row. Ask the user to re-confirm F2 anyway, because P-202 was given before the cap could be reached through another project's load |
| 8 | Medium | WSL process 2590070 (child 2602138) | A shell left over from the author's rehearsal has been alive since 20:27:42Z, waiting in `bash -n`. PART2 section 9 (2) says it was stopped. Its command line names `run_smoke.sh`, `compile_plans.sh` and `D45_drop_injection`, so the D-3 and scored launchers would refuse, with or without the filter (it also contains "rubiknetic"). It does not affect `post_pr3.sh` or PR3. I did not stop it | Its owner stops these two processes before D-3 |
| 9 | Low | `tests/test_g4_verdict.py` with FC1 | After FC1 no test in that file calls the real `runner_frozen_flag()` in a way that can fail (question 2) | One small test that the function returns True, False and None on three small files; at the freeze, one assertion that the committed flag is True |
| 10 | Low | runbook P13 l. 494-497 | The order reads "freeze commit ...; then `fill_check.py`", so the check runs after the commit; `FREEZE_COMMIT_EDITS.md` 2.6 and `post_pr3.sh` want it before | Move it before the commit |
| 11 | Low | runbook P13 l. 490-491 | The `git checkout` of the PREREG files is a separate command, so a pasted block runs it even when the RB check fails (`post_pr3.sh` joins them with `&&`) | Join with `&&` |
| 12 | Low, conditional | runbook section 4 l. 841-842 against P-217 (3) and P13 l. 492 | If the memory value rises above 2.0, P11 (before the freeze) needs the new `SKELETON_CONFIG`, because the filler refuses another value, but P-217 (3) changes it only in the freeze commit | Say which one holds; the change must come before P11 |
| 13 | Low | `post_pr3.sh` l. 486 | postmerge prints the `freeze_groups.py list` exit code but does not stop when it is not 0 | `\|\| fail` |
| 14 | Low | `post_pr3.sh` l. 435; draft row in section 2 | The commit STOP lists rulings "V1-V6" (V7 is missing). The row says the pre-stated readings did not change; `3109a28` added five lines to that file before launch (its own commit hash and time, no reading changed) | Say V1-V7; add "except the commit note `3109a28`" |
| 15 | Low | LS3 | The helper is found with `readlink -f "$0"` after `cd "$REPO"`, so a start from inside `experiments/E9_scored_g4/` refuses. This fails safe | Resolve the path before `cd` |

## Question 1: the six blockers

| # | Blocker | Fix | Closed? | How checked |
|---|---|---|---|---|
| 1 | two verdict tests fail with `FROZEN = True` | FC1 | **Yes** | freeze state: `tests/test_g4_verdict.py` 57 passed with `FROZEN = False` and 57 with `True`; the two failures without FC1 are in part 1 and part 2, not repeated here with `FROZEN = True` |
| 2 | rewrite before S | review branch that carries S | **No, as written** (findings 1, 2). The mechanism itself works | git-only rehearsal, cases A, B and C |
| 3 | candidate not copied over the frozen draft | step 2.8, last review round | **Partly**: documented, but no check notices a missing copy (finding 6) | `fill_check.py` exits 0 without the copy |
| 4 | SC1_01 too late | SC1a at merge 2 | **Yes**, once its row is in | merge-2 state with SC1_01: every fill-tool test passes except one that my own import guard trips (see "What was run"); same final tree |
| 5 | seed search reading 2 without the compile summary | `--own` and `--ack` | **Yes** | fake block 34000-34009 with a stand-in compile summary: exit 1 without `--own`, exit 0 with it, both with `--ack` |
| 6 | jobs beside the other project | LS1-LS4 and a row | **No**: not applied, row not approved, and the filter needs findings 3 and 4 first | live process list and synthetic proc folder |

## Question 2: FC1 and FC2

`FACT`:
- The frozen state is still tested: `_decide_all` sets the flag True, `test_complete_frozen_fully_decided_run_is_final`
  requires a final PASS and a final NOT PASSED, and `[not_frozen]` requires a provisional one. Making `final` ignore
  the flag fails 2 tests with FC1 in place. FC1 hides no defect in the verdict rule.
- FC1 does lose one thing. With `runner_frozen_flag()` changed to always return True (committed flag False), the file
  passes with FC1 and fails 2 tests without it. Changed to always return False (committed flag True), it also passes
  with FC1. The second case is safe (nothing would be final). `run_scored.sh` reads the flag with its own code.
- FC2 can fail: with one path added (86) and with one path dropped (84), the test fails. With one path **swapped** for
  a wrong one (85) it passes; the old pin of 82 had the same weakness. It also accepts 82 after S. Edit P16 pins the
  three added names and 85, but it is in no freeze-test group. `PROPOSAL`: put P16's name check in a freeze-test group.

## Question 3: SC1_01 at merge 2

`FACT`, on `49cac47f` + the six merges (no conflict) + T1-T3, all hashes as recorded:
- old order (S, SC1_01, SC1_02) and new order (SC1_01, S, SC1_02) both give tree `2da0da00fdf6c718a40643a93e02862a35dfd389`.
  (The author's `854e3090` has older branch tips as its base.) `--check`: 9 of 9 OK, exit 0; SC1_02 does not apply before S.
- Everything changed from `49cac47f` to the freeze state, 132 files: **0** of the 41 controller paths, **0** of the 26
  G2 `FROZEN_PATHS`, **0** of the G1 list (`M7_FROZEN_PATHS` with the M5 and M4 lists it extends, compared by hand).
  Ten G4 frozen paths change, all scoring, list or test files. SC1_01's two files are not frozen.
- D-3's `frozen_check.py --base 49cac47f`: accepted (exit 0, 7 allowed differences) after merge 2 and SC1_01; refused (exit 1) after S. So SC1_01 at merge 2 does not block D-3, and D-3 must end before S.

## Question 4: `fill_check.py` can exit 0 on a wrong state

`FACT`, each tried in the clone. In the correct unfilled state it exits 1 with the 6 lines L1-L6. It exits **0** when:
1. L1-L6 are filled with `P-000`, a row that does not exist, `FROZEN` is still False, and the candidate has **not** been
   copied over the draft;
2. `seed_search_ack.json` is missing, or the frozen draft is missing (absent files are skipped without a message);
3. the draft contains `⟦OPEN: X-1 …⟧`, `⟦RESULT: other⟧`, `⟦PR3 OUTCOME⟧`, `⟦V⟧` or `⟦ FILL: x⟧`. The docstring says only
   `⟦OPEN: N-R3-7 result⟧` is allowed; in fact no `⟦OPEN` is looked for, and the candidate's N-R3-7 item is a `⟦RESULT:`;
4. `scored_list.py`'s docstring still has the `⟦V⟧` placeholder of edit P14.

`PROPOSAL`: list every `⟦` in the frozen files except one exact N-R3-7 line; fail on a missing file; require `FROZEN =
True`; require that the draft names round 3 and is not its pre-freeze blob; require that every `P-<n>` written into L1-L6
is a row of `docs/DECISION_LOG.md`.

## Question 5: `post_pr3.sh` and the runbook lists

- **No route to PASS other than 10 clean tours with both scorers agreeing was found.** `FACT` (code): PASS needs the re-judge
  AGREE, exactly s28163-s28172 / PR3 / c1 with one row each, the exact launch commit, COMPLETE, smoke verdict PASS,
  every row `pass_ is True`, 10 = `n_pass` = `n_tours` with 0 failed and 0 not evaluated, kill-and-resume PASS, D8 PASS,
  and `PILOT_DONE`. Every later step requires `--outcome` to equal the stored reading. `tools/test_post_pr3.py`: 53 passed.
- **PASS list (A):** the order is right up to P11. P12-P13 have findings 1, 2, 10 and 11.
- **FAIL list (B):** no wrong path or missing flag found. The existing outputs are kept, so a repeat needs a new `--name`,
  as the text says.
- **INCOMPLETE / interrupted / UNDECIDABLE (C, D, E):** consistent with V2, V5, V6 and V7; a resume cannot give PASS.
- Runbook P9: the `awk` line reproduces blob `fe53489` (`FACT`).

## Question 6: the launcher filter

`FACT`, on the live process list (read only): the filter keeps `run_pilot.sh` and PR3's `run.py`, and a polypanda MuJoCo
job is running that it would drop. PR3's spawn worker has its working directory in the main tree, so the filter would
keep it, but the launcher pattern never selects it; only the parent is seen. If the parent is killed and the worker
survives, no launcher sees it (`run.py` has its own `leftover_workers` step on resume because this happens, but only for its own
results folder). Other cases:

| Case | Result |
|---|---|
| job from a `Rubiknetic_wt_*` worktree, or started by its full venv path from anywhere | kept |
| deleted working directory, or working directory unreadable (another user) | kept |
| activated venv, relative script, scratch clone or home folder | **missed** (finding 3) |
| orphaned spawn worker, pytest, `replay_pr2.py`, GIF recorder, queue, freeze tests | **missed by the pattern**, before the filter (finding 4) |
| Python on the Windows side | not visible to WSL `ps`; unchanged by the proposal (`INFERENCE`) |
| own wrapper | the launchers do not match themselves. A wrapper or leftover shell whose command line names another launcher is refused, as process 2590070 shows (fails safe) |

LS1-LS4 hashes match and all four apply. With LS3 applied `test_run_scored.py` gives 25 passed, but its test mode leaves the filter off unless `RS_PROC` is set, and no test sets it, so the filter inside `run_scored.sh` is untested. `bash -n` passes on the four launchers. With LS4 `test_after_pilot_queue.py` gives 111 passed.

## Question 7: the compute cap

**What it counts (`FACT`).** `run.py` `compute_line`: 8.95 h (D10) + the sum of `wall_s` over the scored records. `wall_s` is
`time.perf_counter()` from the last load attempt to the end of the tour: wall time, not CPU time. Not counted: waits for
memory, lost tours, time between tours, the section 7.6 re-runs. The author's description is correct.

**What happens at the cap (`FACT`).** Only a log line, "STOP-AND-REPORT ... stop the run and report to the user before any
further start". The runner starts the next tour. Neither `verdict.py` nor `verify_g4.py` compares the total with the cap,
so a run that goes past it is not marked. PREREG section 6 says the operator stops the run. After S, `verdict.py
--run-stopped compute_cap` gives NOT PASSED even if no tour failed (F2); it is final once nothing else is pending.

**Margin, from the committed PR2 records (`FACT` for the walls, `INFERENCE` for the projection).** Nine full tours, mean
2.416 h (c1 only: 2.454 h). Scored estimate = 22 full tours + 3.4-5.7 h for the 8 stopped fault tours. Room: 111.05 h.

| Basis | Scored run | With D10 | Slowdown that reaches 120 h |
|---|---|---|---|
| PR2 mean, 9 tours | 56.6-58.9 h | 65.5-67.8 h | 1.89-1.96 |
| PR2 mean, c1 only | 57.4-59.7 h | 66.3-68.6 h | 1.86-1.94 |
| resampling the 9 tours, 5-95 % | 53.8-61.7 h | 62.8-70.7 h | 1.80-2.06 |
| the project's own "loaded" rate, wall/sim 30 (D45 cost model) | 104-108 h | 113-117 h | 1.03-1.07 |
| wall/sim 32 (one D41 replay smoke at load 7-11, with audit hooks; D45 `STAGE0_READINESS.md` section 4) | 111-115 h | **120-124 h** | **0.96-1.00** |

The author's 1.9 is confirmed, but it is relative to PR2, which itself ran under load: wall/sim was about 14
for four of the five full tours started at load below 4 (19 for the fifth) and 17-21 for the four started above 6. The last two rows are pessimistic (`INFERENCE`): that rate comes from a
replay with per-step hooks, and PR2 at load 7-8 stayed at 17-21. At PR2's own high-load rate (18.2) the factor is
1.70-1.77. The machine showed a load average of 7-10 during this review. PR3's walls will settle it.

**Decide before the freeze.** The projection is known as soon as `PILOT_DONE` exists, because PR3 ran beside the other project.

| Option | For | Against |
|---|---|---|
| A. Keep 120 h, no other change | nothing to edit | machine sharing alone can end G4 as NOT PASSED, or the operator decides at the cap after seeing results |
| B. Keep wall time and the 120 h figure if PR3's walls project below 100 h; otherwise set a higher cap in the freeze commit. In both cases write down what the cap means | one constant and one test (`test_compute_line` pins 120.0), no accounting change | amends P-187 #18 a, so it needs the user |
| C. Count CPU time | insensitive to most sharing | new frozen code and rule, new review; CPU time also grows under contention |
| D. Pause the other project for 2-3 days | cleanest | the user has said no (P-218) |

**Recommendation: B**, with this rule fixed in PREREG section 6 and the freeze row before any scored tour: the cap is a
machine-time trigger, never a result. If it is reached with no failed record, the user is told the hours only, not the
per-tour results, and the run continues to 30 tours (the runner prints `safe_stop` per record in the same terminal, so this rests on discipline); it is stopped only for a reason written down beforehand. F2 then applies
only to a real abandonment. Suggested higher value: 8.95 h + 1.5 x the projection from PR3's walls, rounded up to 10 h.

## Question 8: the draft rows

| Row | Accurate? | Notes |
|---|---|---|
| PR3 result | yes | blank, no claim |
| Rulings V1-V7, R1-R7, A1-A5 | yes, one detail | all commit times and the checker hash `dc57851b…` checked against git; finding 14 |
| SC1_01 to merge 2 | yes | tree identity reproduced |
| Jobs after PR3 | not yet true as worded | "launchers count only this project's processes" holds only after LS1-LS4; findings 3-5. The freeze tests, `plan_provenance.py` and `selfcheck.py rerun` have no launcher check at all, so the one-job rule there is manual. This is the user's decision and the row leaves approval open, but it should say plainly that the cap decision is the user's |
| G6 G-24 (iv) b | yes | the wording is verbatim (compared by program). "Switched on once C1-C3 ... pass" would act as the switch, so the row should name the commit where those tests passed |
| Disclosure, stray test run | plausible, not verifiable | no committed source for the 19:05-19:14Z times or the worktree; the row should name its source |
| Disclosure, seed search | yes | matches rehearsal section 8 |
| Section 7 | **no** for O-5 A, F2 and the acknowledged entry | finding 7. FC1, FC2 and the review branch really have no row |

`FACT` for the author's claim: `grep` on `main`'s decision log finds no "O-5", no F2 rule and no `stopped_incomplete`. P-192
NR1 a covers only a stopped run that already has a failed record. The approval is by reference, in P-202 (2).

## What was run

One Python process at a time (WSL venv, `-B`, `OMP_NUM_THREADS=1`), at least 10 GB available, `mujoco` blocked through a
`sitecustomize.py` (`sys.modules["mujoco"] = None`). Throwaway clones with the push URL disabled. No simulation, compile or render.

| State | What | Result |
|---|---|---|
| freeze state, `FROZEN = False` / `True` | `tests/test_g4_verdict.py` | 57 passed / 57 passed |
| same, `runner_frozen_flag()` forced True / forced False | the same file | 57 passed / 57 passed (not detected); forced True without FC1: 2 failed |
| same, `final` ignores the flag | the same file | 2 failed (detected) |
| freeze state, 85 / 86 / 84 / 85 with one swapped | FC2's test | pass / fail / fail / pass |
| freeze state, `FROZEN = True` | `test_verify_g4.py` | 80 passed |
| freeze state, `FROZEN = True` | FC2's test, `test_fill_scored_trials.py`, `test_fill_check.py` | 26 passed, 1 failed |
| merge 2 + SC1_01 | `test_fill_scored_trials.py`, `test_project_jobs.py` | 25 passed, 1 failed |
| merge 2 + SC1_01 + LS1-LS3 | `test_post_pr3.py`; `test_run_scored.py` | 53 passed; 25 passed |
| `g4-pr2-rca` + LS4 | `test_after_pilot_queue.py` | 111 passed |

The one failure, twice, is `test_no_mujoco_loaded`: it asserts that "mujoco" is not a key of `sys.modules`, and my guard puts
that key there with the value None. It is caused by the guard, not by the code under review.

## Not checked, and deviations

- Not checked: E4A/E7A edits, the freeze tests themselves, the real `post_pr3.sh` walk, the launchers against
  live jobs, the full PREREG rewrite, the branch scan of the seed search (`--no-branches`).
- Deviations: one of my scripts was started while an earlier one was finishing a `git checkout` in the same clone; it was
  stopped before any Python started and run again alone. An empty `python -` command on the Windows side hung for a few minutes and was
  stopped; it ran no code, but it may have been a second Python process beside a test run. I listed WSL processes (command lines and working directories), PR3's included, but read none of its
  files.
