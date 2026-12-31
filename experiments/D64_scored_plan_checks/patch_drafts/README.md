# Patch drafts for the rule on touching plans (P-278), third version

> **Out of date since 2026-12-30.** Only A4 and B1 are still used from this folder. A0 is on `main`; A1, A2, A3, B2, B3, B4 and B5 have round 4 versions in `experiments/E9_scored_g4/patches/r4/`; the order is in `../../E9_scored_g4/patches/APPLY_ORDER_R4.md` (P-290: freeze before D-3).

2026-12-27. **Drafts, applied nowhere.** The rule is approved (P-278). Read twice on `g4-deep-rca`: `docs/REVIEW_D64_PATCHES_2026-12-27.md` (`308e5298`) and `docs/REVIEW_D64_PATCHES_2_2026-12-27.md` (`2f6d9c0c`). **A0, A4 and B1 to B5 are agreed and unchanged since. A1 and A2 were agreed except for one point, the reading of the user's row; it is changed here, with one place in A3, and is to be read again.** What may be merged when: `../NEXT_STEPS.md`. Round 4 is not in here: `ROUND4_CHANGES.md`.

## What each one does

| Patch | Files | Content |
|---|---|---|
| `A0` | `tools/freeze_groups.py` | the D64 tests read `D64_CODE`, a name the freeze test tool does not know. Without this line `tests/test_freeze_groups.py` fails as soon as D64 is on `main` (`FACT`, tried) |
| `A1` | `scored_list.py`, its test | reason `path_touches`. **New rule R11:** the list always names its gap result, and every scored start and the verdict open it: file unchanged, made by the registered programs, every plan in use measured and free of contact, every replaced one touching, gaps below 5 mm listed and decided |
| `A2` | `fill_scored_trials.py`, its test | replaces a touching plan, refuses an unmeasured one. **Below 5 mm it stops (exit 4)**, names plan, step and gap, writes nothing, exchanges nothing, and says: ask the user first. `--decision-row P-NNN` names his answer; if he stops the freeze, the program ends (exit 5) |
| `A3` | `plan_provenance.py`, its test | `confirm` as a program of its own; the rows in the log; **measures every plan again itself** and compares; a touching draw must compile again to the same file |
| `A4` | `verdict.py`, its test | every G4 report says how often a planned path touched and that the planner had accepted the plan, 0 included |
| `B1` | `run.py`, `test_scored_g4_runner.py`, `sim_import_graph.py` | three programs, their tests and the gap result become frozen paths: 90 instead of 85 |
| `B2`, `B3` | `test_post_pr2.py`, `test_scored_g4_runner.py` | in place of FC2 and FC3 |
| `B4` | `test_fault_smoke_d3.py` | in place of the text edit P16 |
| `B5` | `freeze_groups.py`, `freeze_tests.sh`, their tests | the tests of the gap check and of the fill program run at the freeze, in a fifth process |

## How the reader's points are settled

| Point | Now |
|---|---|
| 1. Below 5 mm in silence | A2 stops. A3 reads the row again, R11 demands it at every start |
| **Second reading: a "stop" was taken for a "go on"** | words somewhere in the row no longer count. The row must end its text with `DECISION: GO ON WITH ALL 30` or `DECISION: STOP THE FREEZE`, as a sentence of its own and nowhere else in the row; quote question and answer; name the checksum of exactly this gap result; hold "Gaps below 5 mm: N, smallest X mm." with the numbers of the result; be a decision of the user and not mention P-214 or a standing approval. Two rows that decide differently about the same result are refused. A stop counts even if nobody names its row |
| 2. The checksum was only typed in | `GAP_PROGRAMS` in `scored_list.py`: checksum `b8df50c1...` and its row P-274. No option any more. A test holds constant, program files and log row together; fill and provenance read the row. Another value is a visible change of a frozen file with its own row |
| 3. An edited result with a new checksum | His way (measure again and compare), with one step more: the provenance program does it **itself**, so nobody can hand it a second edited file. It compares gaps, words, planner files, scene, programs and settings; only the commit may differ. That also replaces the separate `gap_check.py verify`. About 20 minutes more |
| 4. The stop came late | the limit is counted before further plans are asked for |
| 5. The frozen result was never opened | R11 (A1) |
| 6. Tests not run at the freeze | B5. A process of its own, because D64 loads the planner's modules under short names. **"Four processes" (P-187 #16 a) becomes five; that needs a line in the log** |
| 7. Sentence of rule 1, open `FILL` places | A4; no `FILL` is left in these patches |

What remains (`INFERENCE`): whoever changes the frozen file, the log and the program that measures again can still deceive. That is visible in git, and no program can prevent it.

## Order, tried once in a clone of its own

`bash try_order.sh SOURCE EMPTY_TARGET` does it again (git only, nothing in SOURCE is changed). On 2026-12-27, `main` `219a4479`: **every step fits.**

1. Merge `g4-freeze-prep`, `g4-d45-inject`, `g4-tour-gif`, `g4-postpilot-prep`, `g4-freeze-r3`, `g4-plan-gap-check`: no conflict.
2. With these merges: **A0**; then T1, T2, T3, SC1_01, E4A, E7A.
3. After the D-3 fault tours and D45, before the scored plans are compiled: **A1, A2, A3, A4.** Not earlier: D-3's start check refuses `tests/test_g4_plan_provenance.py`, a changed frozen file that is not on its list.
4. Freeze commit: 01R, 02, 03R, 04 to 09, SC1_02, FC1, FC4A.
5. Freeze commit, in place of FC2, FC3 and P16: **B1, B2, B3, B4, B5.**
6. Review branch of the pre-registration text: RW4A, RW7, RW8. A1 changes `scored_list.py`, as 01R does. If that branch exists by then, it has to be rebased (`FREEZE_COMMIT_EDITS.md` 2.0, check 3a).

RW4B and FC4B were not tried.

## Tests on the finished state (no MuJoCo)

`FACT`, import of MuJoCo blocked:
- `test_fill_scored_trials.py` 43, `test_g4_scored_list.py` 73, `test_g4_plan_provenance.py` 20, `test_g4_check_plans.py` 22, D64's own 33: all pass (the 10 of D64 with the robot's shapes were skipped).
- `test_g4_verdict.py`: 61 pass; `test_the_committed_runner_is_frozen` fails as expected, because `FROZEN` becomes `True` only in the freeze commit.
- `test_freeze_groups.py` and `test_freeze_tests_dry_run.py`: 10 pass; the one that builds a MuJoCo model could not run.
- `test_sim_import_graph.py`, `test_g4_opened_files.py`, the D-3 kit's tests: pass.
- `test_scored_g4_runner.py`: only the five tests about frozen paths. `test_post_pr2.py`: only its new number is written, not run.
- **On the real measurement of 2026-12-27** the new reading of R11 gives: PR3 ten plans free of contact, none below 5 mm; PR2 21 gaps below 5 mm (its two-layer hand-overs, 1.9 mm); D10 **15** gaps below 5 mm (the three known carries with 0.6 mm and 12 two-layer hand-overs with 1.9 mm) and one tour "not measured" (the known jump of 28149). As expected.

The reader's list of missing tests: 1 to 7 are there. (7) is the whole chain with the real programs: list before the trial list, measurement, fill, a replacement, a gap of 3 mm with the user's row, `confirm`; only the geometry is a stand-in. For 3, an edited result and one of another planner or scene are found by measuring again. 8 belongs to round 4.

## Texts that have to follow (not written here)

| Where | What |
|---|---|
| `patches/APPLY_ORDER_VARIANT_B.md` | rows for A0 to A4 and B1 to B5, checksums |
| `patches/FREEZE_COMMIT_EDITS.md` | 2.0: `FREEZE_ADD` must name `experiments/D64_scored_plan_checks/results/scored_g4_gaps.json`; 2.3, 2.5, 2.7: 85 becomes 90, P16 is replaced by B4 |
| runbook, steps 10 to 13 | list, measurement, fill (exits 4 and 5, `--decision-row`), `plan_provenance.py --gap-table`; five test processes |
| decision log | the fifth test process; the checksum of the gap result with the user's decision, only if a gap is below 5 mm |
| the seed search before the freeze (`--own`) | gap result and plan lists contain the draws |
| pre-registration §3.3 (3), (4), (6) | reason, count, rule, after the patches (P-211 e) |

What the program cannot know (`INFERENCE`): whether the user was really asked, and whether the decision field agrees with the quoted answer. Both can be seen in the row.

## What the reader should look at

1. **`user_decision` in A1:** is there still a row that says "stop" or "not" and is taken for "go on"? 27 refused rows are in the test.
2. **The text at exit 4 in A2:** does it name both ways with equal weight, and does it say plainly that the user is asked first?
