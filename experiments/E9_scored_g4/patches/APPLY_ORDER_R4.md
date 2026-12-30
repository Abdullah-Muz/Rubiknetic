# G4 freeze after practice round 4: order of all patches

2026-12-30, branch `g4-freeze-r4`, tried on `main` `c1bdcc58`. **PROPOSAL. Not approved, applied nowhere, not read by a second reader.** It takes the place of `APPLY_ORDER_R3.md`, `APPLY_ORDER_VARIANT_B.md` and `experiments/D64_scored_plan_checks/patch_drafts/README.md` as the list of what is applied and when; those keep their reasons and stay as they are. The text edits by hand are in `FREEZE_COMMIT_EDITS.md` (branch `g4-freeze-r3`), read with `r4/FILL_LIST_R4.md`.

## Prove it

```
bash experiments/E9_scored_g4/patches/r4/apply_r4.sh SOURCE EMPTY_TARGET      git only, about 1 minute in WSL; prints every step, the frozen list and all checksums; exit 0 = every step fits
bash experiments/E9_scored_g4/patches/r4/test_r4.sh STATE 1|2|3|4             tests of the result, no simulation step
```
`r4/SHA256SUMS` holds the checksum of every patch; the script refuses any other file. Two **stand-ins** exist in the target only: a made-up log row `P-9001` for the new checksum of the gap programs, and the release of the four remade series patches from "awaiting review".

## Order

| Step | When | What |
|---|---|---|
| 1 | before anything else | merge `g4-freeze-prep` `0f0258a4`, `g4-tour-gif` `e67d2a63`, `g4-postpilot-prep` `3c04385f`, `g4-freeze-r3` `acacdb5f`, this branch. No conflict. (`g4-d45-inject`, `g4-plan-gap-check` and `g4-round4-kit` are on `main`.) `g4-d3-round4` `480ad729`: one conflict, `fault_smoke_d3/README.md` against `g4-freeze-prep`; take D-3's page |
| 2 | with the merges | `R3`, `R3B`, `P206`, **`R4_apply_freeze_patches`** (tool and index); `SC1_01`, `E4A`, `E7A` |
| 3 | before the scored plans are compiled | **`A1R4`**, **`A2R4`**, **`A3R4`**, `A4`. Needs first: a log row with the checksum of the gap programs |
| | | then the scored plans, their gaps, the scored list (runbook; needs the user's yes) |
| 4 | freeze commit | series S by `tools/apply_freeze_patches.sh --selfcheck-key PR4/s28173`: `01R`, `02`, `03R`, **`04R4`**, **`05R4`**, **`06R4`**, `07`, `08`, **`09R4`**; then **`S1R4`**, `SC1_02`, `FC1`, `FC4A` |
| 5 | freeze commit | `B1`, **`B2R4`**, **`B3R4`**, (**`B4R4`**), **`B5R4`**, **`C1R4`** |
| 6 | review branch of the text, before the freeze commit | `RW4A`, `RW7`, `RW8`, then the texts of `r4/FILL_LIST_R4.md` |
| 7 | after the freeze | D-3 (P-290), then the scored run; each needs its own yes |

**Changed by P-290 (freeze before D-3).** The D64 pages say "A1 to A4 only after D-3, because D-3's start check refuses them". `FACT`: that no longer holds. The new D-3 kit (`480ad729`, unread) compares with the freeze commit itself. With the *old* kit on `main` the freeze state is refused (tried: ten frozen files outside its list; no file that moves the robot differs), so the new kit has to be on `main` before D-3.
**Only with the user's yes** (no row exists): `FC4A` with `RW4A` (at the cap of 120 hours report and go on), `RW7` (rules for interruptions). Without it they are left out; the script then has to be tried again.

## Every patch: how it stood on 2026-12-30, and why

`FACT`, first trial with the old files on `main` `c1bdcc58` (old `try_order.sh`), then one by one.

| Patch | Old file | Now |
|---|---|---|
| A0 | **outdated**: its line is on `main` already | left out |
| R3, R3B, P206 | apply | unchanged; `R4_apply_freeze_patches` follows: key `PR4/s<N>`, the four remade files, old ones superseded, new ones locked until a review is recorded |
| SC1_01, E4A, E7A | apply | unchanged |
| A1 | applies, but **outdated**: pins the gap programs that know no angle | `A1R4`: rule R11 also demands the registered numbers, exactly the plan's own angles (worked out by the judge's `aim_check.py`) and the paths of every aimed receive; "out of reach" refuses the list |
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
| B4 | **conflict**: 87 stands where 82 was | `B4R4`, **needed only if D-3's new kit is not merged**; that kit names no number (checked). The text edit P16 is not needed in either case. The script finds out by itself |
| B5 | applies, but **breaks** `tools/test_freeze_patch_03r.py`: 03R can then be found neither forwards nor backwards | `B5R4`: the test knows that B5 changes lines beside it |
| *(new)* | `fill_check.py`, the last check before the commit, looked for PR3 only and knew only an old text of the draft: an uncopied draft would have passed that point | `C1R4` |
| RW4A, RW7, RW8 | apply | unchanged; RW7 needs decisions |

`test_real_round_4_files_change_the_same_lines_as_the_reviewed_ones` compares 04R4, 05R4, 06R4 and 09R4 with the reviewed files line by line.

## The frozen list: 95 paths

Checksum `071eb5c96d57e334776b7a915082e8054bb7ef0e790ef5222b1a1bc53971de34`. `FACT`, worked out from the coverage scan of `tests/test_scored_g4_runner.py` on the finished state, not from the old number:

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
**Not frozen although they belong nearby** (`PROPOSAL`: leave it so): `tests/test_g4_round4.py`, the test of `aim.py` and `aim_check.py` (freezing it would pull in `tools/verify_g4.py` and `verify_g1.py`, which stay outside on purpose; it runs at the freeze in the group REST); the plans and gaps of rounds 3 and 4 that the D64 test reads (P-195 froze such data for D42's tests; here the test compares their checksums).

## Test results on the finished state (`FACT`, 2026-12-30, patches as in `r4/SHA256SUMS` `c48431cb...`, no simulation)

| Group | Result |
|---|---|
| 1 judges and runner | 1309 passed, 1 failed: `test_the_committed_runner_is_frozen`, as it must while `FROZEN` is `False`. With `True` set in the copy, that whole file passes (62) |
| 2 freeze tools | 156 passed |
| 3 reports, D-3 kit, texts | 175 passed, 1 skipped |
| 4 gap check and fill program, with the robot's shapes | 100 passed |
| round 4's kit (`pilot_r4/test_kit.py`) | 47 passed |
| D-3's new kit merged into the finished state | 48 passed |
| all 36 recorded tours of D10, PR2, PR3, PR4 judged again by both judges, before and after the patches | no verdict, no failure and no first criterion differs; the two judges agree on 36 of 36. Five stopped tours of D10 and PR2 now name a cause instead of OTHER, as decided in P-202 (2) |

Not run: `tools/freeze_tests.sh` itself (3 hours, real simulations), the groups G1, G2 and G3.
