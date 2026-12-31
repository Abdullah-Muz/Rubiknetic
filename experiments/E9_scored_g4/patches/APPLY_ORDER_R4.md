# G4 freeze after practice round 4: order of all patches

2026-12-30, fifth version, branch `g4-freeze-text2-r4`, tried on `main` `fde20b54` (P-303) and on `g4-freeze-steps23`, which holds steps 1 to 3 as real commits. **PROPOSAL. Not approved, applied nowhere. Read three times by a second reader, a model (`r4/REVIEW_R4.md`): `4a48b8a5` and `e8182cae` "may be merged as preparation". None of those patches has changed since. **`Y7` to `Y11` were read twice; the last repairs were taken over exactly as the reader gave them (`r4/review_rule6/second_reading_repairs.diff`), so by his word they may be merged as preparation without a further reading.** It takes the place of `APPLY_ORDER_R3.md`, `APPLY_ORDER_VARIANT_B.md` and `experiments/D64_scored_plan_checks/patch_drafts/README.md` as the list of what is applied and when; those keep their reasons and stay as they are. The text edits by hand are in `FREEZE_COMMIT_EDITS.md` (branch `g4-freeze-r3`), read with `r4/FILL_LIST_R4.md`. The steps one by one, and what to undo: `r4/FREEZE_PROCEDURE_R4.md`.

## Prove it

```
bash experiments/E9_scored_g4/patches/r4/apply_r4.sh SOURCE EMPTY_TARGET      git only, about 1 minute in WSL; prints every step, the frozen list and all checksums; exit 0 = every step fits
bash experiments/E9_scored_g4/patches/r4/test_r4.sh STATE prepare             FROZEN = True, stand-ins for the scored list and the gap result (two tests failed only with them)
bash experiments/E9_scored_g4/patches/r4/test_r4.sh STATE 1|2|3|4             tests of what the patches change, no simulation step
bash experiments/E9_scored_g4/patches/r4/groups_r4.sh STATE LOGS G1|...|sum   the six processes of the freeze tests, every gate on, no simulation step: what would simulate is counted by itself
python -B experiments/E9_scored_g4/patches/r4/frozen_commits.py --repo STATE  every commit since round 2 that touches a frozen path, with a judgement; exit 1 if one has none
```
`r4/SHA256SUMS` holds the checksum of every patch; the script refuses any other file. It applies every patch of `r4/after_yes/` by default, since the user has said yes to the six rules (P-300); `YES=""` applies none, `NO="FC4A RW4A RW7"` leaves these out (tried: without the cap, without the interruption rules, without both, each with none and with all of `YES`: every step fits). On a start that holds steps 1 to 3 already the script leaves them out and nothing is made up. Otherwise two **stand-ins** exist in the target only: a made-up log row `P-9001` for the new checksum of the gap programs, and the release of the four remade series patches from "awaiting review" (on `main` a commit of its own that names `r4/REVIEW_R4.md`; `r4/FREEZE_PROCEDURE_R4.md`, command 1).

## Order

| Step | When | What |
|---|---|---|
| 1 | before anything else | merge `g4-freeze-prep` `0f0258a4`, `g4-tour-gif` `e67d2a63`, `g4-postpilot-prep` `3c04385f`, `g4-freeze-r3` `acacdb5f`, this branch. One known conflict: `fault_smoke_d3/README.md`; `main`'s page stands (the script does that). On `main` already: D45, D64, round 4, and since P-297 the second judge's repair (`cc6dd7b2`) and D-3's new kit |
| 2 | with the merges | `R3`, `R3B`, `P206`, **`R4_apply_freeze_patches`** (tool and index); `SC1_01`, `E4A`, `E7A` |
| 3 | before the scored plans are compiled | **`A1R4`**, **`A2R4`**, **`A3R4`**, `A4`, `Y2`. Needs first: a log row with the checksum of the gap programs. On `g4-freeze-steps23` also **`B2R4`**, taken forward from step 5: it repairs a test that the merges bring in |
| | | then the scored plans, their gaps, the scored list (runbook; needs the user's yes), **each committed at once, before the freeze commit** (`r4/FREEZE_PROCEDURE_R4.md`) |
| 4 | freeze commit | series S by `tools/apply_freeze_patches.sh --selfcheck-key PR4/s28173`: `01R`, `02`, `03R`, **`04R4`**, **`05R4`**, **`06R4`**, `07`, `08`, **`09R4`**; then **`S1R4`**, `SC1_02`, `FC1`, `FC4A` |
| 5 | freeze commit | `B1`, **`B2R4`** (only if step 3 did not take it; the script sees that), **`B3R4`**, **`B5R4`**, **`C1R4`**, **`E1R4`**; `Y3a`, `Y3b`, `Y3d`, `Y6`, `Y7`, `Y8`, `Y9`, `Y10`, `Y11` |
| 6 | review branch of the text, before the freeze commit | `RW4A`, `RW7`, `RW8`, then `r4/make_prereg_text.py`, which makes the whole text and lists what is still open |
| 7 | after the freeze | D-3 (P-290), then the scored run; each needs its own yes |

**Changed by P-290 (freeze before D-3).** The D64 pages say "A1 to A4 only after D-3, because D-3's start check refuses them". `FACT`: that no longer holds. The new D-3 kit, on `main` since P-297, compares with the freeze commit itself. (The old kit refused the freeze state: ten frozen files outside its list; no file that moves the robot differs.)
**Answered (P-300, 2026-12-30):** yes to `FC4A` with `RW4A` (at 120 hours report and go on), `RW7` (rules for interruptions) and the six rules behind `r4/after_yes/` (`TEXTS.md` there). `Y7` to `Y11` came after the answer: they make the programs do what he read, and have been read (see above). `Y10` has a second file for the candidate of the text; it comes in step 6, after `RW4A`.

## Every patch: how it stood on 2026-12-30, and why

`FACT`, first trial with the old files on `main` `c1bdcc58` (old `try_order.sh`), then one by one.

| Patch | Old file | Now |
|---|---|---|
| A0 | **outdated**: its line is on `main` already | left out |
| R3, R3B, P206 | apply | unchanged; `R4_apply_freeze_patches` follows: key `PR4/s<N>`, the four remade files, old ones superseded, new ones locked until a review is recorded |
| SC1_01, E4A, E7A | apply | unchanged |
| A1 | applies, but **outdated**: pins the gap programs that know no angle | `A1R4`: rule R11 also demands the registered numbers, exactly the plan's own angles (worked out by the judge's `aim_check.py`), **every path that the plan's operations must have, only finite numbers, and the planner files that lie here** (the reader got a NaN and a missing hand-over through); "out of reach" refuses the list. Scene and shapes need MuJoCo; `plan_provenance.py` compares them. A frozen test no longer asks that the scored list be absent |
| A2 | the same | `A2R4`: a turned target out of reach stops with "ask the user" and replaces nothing; folder `pilot_r4` protected |
| A3 | applies; its tests pin the old programs | `A3R4`: tests only |
| A4 | applies | unchanged |
| 01R, 02, 03R, 07, 08 | apply | unchanged |
| 04 | **conflict**, `tests/test_g4_criteria.py`: round 4 and P-295 added tests at the same place | `04R4`: same lines; one test now calls the helper that hands the judge the angles |
| 05 | **conflict of its own**, same file (a neighbouring line was renamed in round 4). The earlier note "fits once 04 is solved" was wrong | `05R4`: same lines |
| 06 | **conflict**, `tools/verify_g4.py`, two places: `judge_record` and `check_thresholds` have new arguments | `06R4`: same lines |
| 09 | **conflict of its own**, the same new argument | `09R4`: same lines |
| *(new)* | with 06R4, round 4's test "both judges as at `219a4479`, word for word" fails, because a stopped tour now names its cause (P-202 (2)) | `S1R4`: verdict, failures, first criterion and its reason are still compared word for word |
| SC1_02, FC1, FC4A | SC1_02 failed only because 06 was missing | unchanged |
| B1 | applies | unchanged |
| B2, B3 | apply, their tests fail: 90 instead of 95 | `B2R4` (87, 90 or 95; and the copy in which that test judges now gets the aiming numbers, without which both judges stop), `B3R4` (95 and the checksum) |
| B4 | conflict | **left out, removed**: D-3's new kit on `main` names no number. The text edit P16 neither. On this branch the kit now measures with the gap programs of the freeze, not with those of round 4's launch |
| B5 | applies, but **breaks** `tools/test_freeze_patch_03r.py`, and the process REST could never reach "0 failed, 0 skipped" (also on plain `main`): three files prove that they load no MuJoCo, beside files that load it; one test was skipped because its branch is gone | `B5R4`: six processes instead of five, `OFFLINE` for those three files (a test finds every such file); D36's test asks today's `criteria.py` instead of the lost branch, whose commit `8cf86da` is in `main`; the test of 03R knows the lines beside it |
| *(new)* | `fill_check.py`, the last check before the commit, looked for round 3 only and knew only an old text of the draft | `C1R4`; since the reader also: **the report of `plan_provenance.py` must be in order (exit 0), complete and made for exactly this list** |
| *(new)* | the first scored start accepted any MuJoCo version and any robot model | `E1R4` (`run.py`, frozen): refused unless versions and the 41 shape and table files are those of round 4's manifest. It can only refuse; the user is told |
| *(new)* | | `Y2`, `Y3a`, `Y3b`, `Y3d`, `Y6` to `Y11`: `r4/after_yes/TEXTS.md` |
| RW4A, RW7, RW8 | apply | unchanged; RW4A and RW7 approved (P-300) |

`test_real_round_4_files_change_the_same_lines_as_the_reviewed_ones` compares 04R4, 05R4, 06R4 and 09R4 with the reviewed files line by line.

## The frozen list: 97 paths (95 without `Y3d`)

Checksum `a28ef8a63b51f1dd26215cb500287caa94f5df1720a0516050dac3810addda7d`; without `Y3d` `071eb5c96d57e334776b7a915082e8054bb7ef0e790ef5222b1a1bc53971de34`. `FACT`, worked out from the coverage scan of `tests/test_scored_g4_runner.py` on the finished state, not from the old number:

| Scan from | Files reached | Of these not frozen |
|---|---|---|
| the scored path (runner, judge, integrity, verdict, re-run) | 62 | 0 |
| compiler, planner and all frozen tests | 91 | 0 |
| every frozen Python file | 99 | 0 |

| Paths | Which | Why |
|---|---|---|
| 82 | round 3 | |
| + 5 = 87 | `aim.py`, `aim_numbers.json`, `aim_numbers.sha256`, `turn_log.py`, `aim_check.py` | round 4 (P-277), on `main` since P-289 |
| + 3 = 90 | `pilot_r2/check_plans.py`, `pilot_r2/make_trials.py`, `tests/test_g4_check_plans.py` | 01R, 02: the check of the scored plans |
| + 5 = 95 | D64: `gap_check.py`, `gap_measure.py`, `plan_table.py`, their test, `results/scored_g4_gaps.json` | B1. The turned targets add no path: `gap_measure.py` now also loads `aim.py`, which is frozen already; `scored_list.py` loads `aim_check.py`, too |

**13 of the 95 are not reached by the two scans that the tests make**; each is on the list for another reason: the pre-registration; the scored list and the gap result (written at the freeze); `plan_provenance.py`, the three D64 programs and their test (run as programs of their own); the two aiming number files, the carry signals, the D10 plans and the checksum file of `fresh_run` (data).
**Not frozen although they belong nearby** (`PROPOSAL`): `tools/verify_g4.py` with `verify_g1.py`, which it loads: **they join with `Y3d` (P-300, rule 4)**; `tests/test_g4_round4.py`, `test_verify_g4.py`, `test_g4_judges_agree.py` (the scan cannot follow all that they load; they run at the freeze in the process REST); the plans and gaps of rounds 3 and 4 that the D64 test reads (P-195 froze such data for D42's tests; here the test compares their checksums).

## Test results on the finished state (`FACT`, 2026-12-30, no simulation step)

State: `apply_r4.sh` on `main` `59699025`, then `test_r4.sh prepare` (`FROZEN = True`, stand-ins for the scored list and the gap result), with real copies of the robot's shapes and the magnet table.

**The six processes of the freeze tests** (`groups_r4.sh`: files, gates and options of `freeze_tests.sh`; a call of a simulation step ends the test, and it is counted by itself):

| Process | Tests | Passed | Would simulate, not run | Failed | Skipped for another reason |
|---|---|---|---|---|---|
| G1 | 35 | 35 | 0 | 0 | 0 |
| G2 | 63 | 59 | 4 | 0 | 0 |
| G3 | 92 | 76 | 16 | 0 | 0 |
| REST | 2,184 | 2,163 | 21 | 0 | 0 |
| PLANS | 104 | 104 | 0 | 0 | 0 |
| OFFLINE | 209 | 209 | 0 | 0 | 0 |

Two differences from the real run: REST ran in four pieces (files 1-2, 3, 4-34, 35-43), because one command here may take 9 minutes; and one long batch of the cube solver (`test_batch_100_scrambles_target_20`, 907 s when it was written, no simulation) was not run to its end. The first try of piece 35-43 had one failure: G2's re-check calls the run invalid if the robot's folder is only linked into the copy. With a real copy it passes; the scored run's own check (`E1R4`) would refuse a linked folder, too.

| Also | Result |
|---|---|
| **with every patch, on `g4-freeze-steps23`, and the text draft with P-303 in the frozen place** (`test_r4.sh` 1 to 4) | 1,486 passed; 221; 222 and the same 1 skipped; 104. The finished tree differs from the old way (`main` with the stand-ins) in three lines: the made-up row, the number of the real one, and the comment beside the released patches |
| **`g4-freeze-steps23` as it would stand on `main`** (steps 1 to 3, no simulation) | judges, runner, freeze and D45 tests: 1,693 passed, 2 skipped; D64: all passed; launchers, kits, reports, seed search, fill program: passed, each kit in a process of its own; tools: 431 passed, 1 skipped, **1 failed**: `tools/test_post_pr2.py::test_rejudge_with_the_real_tools_on_the_d10_records`. The file comes with `g4-postpilot-prep` and does not know the aiming numbers of round 4; `B2R4` (step 5) repairs it. Until then it stays red on `main`, or `B2R4` is taken earlier |
| what the patches change without `r4/after_yes/` (`test_r4.sh` 1 to 4) | 1,364 passed; 156; **213 and 1 skipped** (a check that only an unfrozen tree needs), the six `test_whole_way*` of D-3's kit included; 104. An earlier version of this page said 182 and 1: that was D-3's old kit; the new one's six failed on frozen code until its made-up freeze commit was allowed to be empty |
| with a no to questions 5 and 6 (`NO="FC4A RW4A RW7"`): judges, runner, `fill_check.py` | 1,364 passed; 48 and the same 1 skipped |
| with every waiting patch (`YES`): judges, runner; D-3's kit whole | 1,370 passed; 59 passed |
| with all five waiting patches (`YES`): judges, runner, import graph, D-3's kit, fill program | pass; first run found one wrong assertion in `Y3d`, repaired |
| all 36 recorded tours by both judges, before the patches, after them, and with every waiting patch | no verdict, failure or first criterion differs; the judges agree on 36 of 36. Five stopped tours of D10 and PR2 now name a cause instead of OTHER (P-202 (2)) |

The numbers above are from the state after the closing check, with `main` merged in.

Not run: the 41 tests that simulate, and with them `tools/freeze_tests.sh` itself.
