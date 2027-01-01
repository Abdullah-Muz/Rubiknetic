# Last look at the freeze of G4, with the real list

2026-12-31, first on `main` `e57a12c5`, brought up to date on `d11fe225` (P-310). By an AI assistant who had not written the older pages. Nothing is frozen, nothing was simulated, planned or measured by it. Steps 8, 9, 11 and 12 were walked through in fresh Linux clones with the real list and the command blocks of the procedure; only step 10's report was made up.

**In short: what would have stopped us is repaired. I know of nothing in the package that speaks against asking the user for the freeze.** Before the freeze commit itself there is still work (next section), above all step 10. No scored plan gives cause for worry.

## Still open before the freeze commit

1. **A second reader** for the changes of this branch: text programs, text, procedure, the new test.
2. Merge into `main`; then steps 8 and 9 for real.
3. **The seed search** (step 9). Nobody has decided its `--rmax`; 5 is the program's own value and my proposal.
4. **Step 10:** all 30 plans compiled again and measured again, 7 to 8 hours. If one byte differs, there is no freeze.
5. The eleven last places of the text, with the words of `FILL_LIST_R4.md` part 5, and the reading list of the procedure.
6. The user's yes, as a row in the freeze commit.

After it: step 13 (about 2 hours of simulation, and about 3 hours of tests). It is now a condition of steps 15 and 16.

## For the user, before they decide

1. **A yes freezes the rules, nothing else.** The five planned-fault tours and the scored run are asked for on their own.
2. **One fault was found and repaired today.** The list of the 30 tours was accepted only in one folder on this laptop, because three program files there ended their lines differently. The distances were measured once more. Every one is the same, and no plan was changed.
3. **The approved words stay true.** They say the test has "about 38" half turns; counted, 37 are flown without a fault of their own, 34 of them with arm A aiming. The full text gives the exact numbers.
4. **The table for the aiming counts some carries as zero that are not.** In the test this adds at most 0.16 degrees of twist; the limit is 2.0. It now stands in the text.
5. **Three half turns come before arm A has received the cube, so it does not aim there.** Two earlier tours began like that; both turns were good (0.02 and 0.39 degrees).
6. **Two checks of today's robot program can run only after the freeze** (step 13). If one fails, a new freeze is needed, and no tour starts before.
7. **Unchanged:** today's robot fails one tour that we know, and the test needs 30 of 30.

## Findings by weight

As found on `main` `e57a12c5` (line numbers from there, folder `patches/r4` unless named); the last column says what became of it.

| # | Weight | Finding | How it failed | Now |
|---|---|---|---|---|
| **1** | **stops us, or lets a good result be called void** | `D64_scored_plan_checks/results/scored_g4_gaps.json`, `planner_files`: the checksums of `D26_handoff_pilot/tour_plan.py`, `transit.py` and `E7_scored_m7/run.py` are those of files with **Windows line ends**, as they lie in `main`'s folder. In the repository they have Linux line ends. `scored_list.py:633` compares byte for byte | `FACT`: in a fresh clone `scored_list.py` says "measured with other planner files", `gap_check.py confirm` ends with 1, `run.py scored --dry-run` with 2. With Windows line ends in the three files: 0. `verdict.py:463` uses the same rule, so the verdict would read INVALID in any other copy. In `main` too if git writes the files anew: `git reset --hard`, our own way back, does that when another git wrote the index (`FACT` in a clone) | **repaired, P-310** (`b0f283ff`, `7a1307bc`): measured again, every gap equal. The list is accepted in a fresh Linux clone: `scored_list.py` no problems, `confirm` 0, dry run 0 |
| **2** | **stops us** | `frozen_commits.py:17`: `099d17db` (list and gaps) has no judgement | `make_prereg_text.py` refuses in step 8 with the right `--commits-to`. With the one that the procedure names (line 58, "main before step 3") it runs, **but the list then leaves out `f7d91315`, the commit that lets drawn tours be replaced**, which the text promises to name | **repaired:** all three commits judged, procedure names `RB^` |
| **3** | **stops us** | procedure line 14: text branch "in a worktree", line 57: "WSL" | Linux git cannot read a worktree made by Windows: "REFUSED: frozen_commits.py". Windows Python fails, too, unless `PYTHONUTF8=1` | **repaired:** a clone |
| **4** | **cannot be filled truthfully** | marks REGRESSION, ZERO DIFF, COMMIT LIST and FREEZE ROW ask for something at or after the freeze commit; `fill_check.py` demands them before it | either an untrue sentence is frozen or we stop. REGRESSION is the worst: its two checks run in step 13 | **repaired on paper:** the words to be used stand in `FILL_LIST_R4.md` part 5; step 13 is a condition of steps 15 and 16 (command 7). Still no program that stops a start without it |
| **5** | stops us for a moment | procedure line 42: check C allows only the text, but the row with the user's yes belongs into the same commit (runbook, step 13) and the text names its number | check C says that `docs/DECISION_LOG.md` does not belong there | **repaired:** `FREEZE_ADD` extended |
| **6** | open places nobody fills | `run.py:54` and `:247` in the finished state ("cap row") stand in no list; no command for the other six; no value for `--rmax`; no command for the 18 patches that are applied by hand twice and the 4 more for the text | `fill_check.py` finds the marks, the rest is typing by hand | **repaired:** commands 4a and 4b, tried. 4c is not run (P-226); **`--rmax` is open** |
| **7** | **a check that compares nothing** | no test opens the real list: 1,486 tests pass in the very state in which the scored start is refused | finding 1 would have been seen first at the scored start | **repaired:** `tests/test_g4_real_scored_list.py`, not frozen, no controller file; runs with the freeze tests (REST). It compares the real result and list with what git holds, and it finds the fault in the old result, which is kept |
| 8 | left out | step 16 did not name the second row of P-308 (G5's slide test), which must come before the first scored tour | without it that test is lost for good; G4 does not suffer | settled while this was written: P-309 on `main` (`9922fb29`); the step names it |
| 9 | small | `make_prereg_text.py final` accepts any words in an open place, also none | a reader has to look at the eleven places | **repaired on paper:** "To be read before the freeze commit" in the procedure |
| 10 | small | the text says the skeleton of the list is kept in the freeze log; it lies in `$HOME/g4_scored_prep` only | it can be lost; the program prints it again (`FACT`: same checksum) | step 14 |

**Text, page, log and programs against each other:** the page is unchanged (`35510f47...`), and every passage it quotes still stands word for word in the text. The text did not know P-305 to P-310; now it knows those that concern G4. 97 frozen paths with the checksum that the text names: right. I found no other contradiction between P-278 to P-308, text and programs.

## What changed in this branch

- **Text and the programs that make it** (`PREREG_TEXT_R4_DRAFT.md`, `make_prereg_text.py`, `frozen_commits.py`, `test_prereg_text.py`) belong together again; the patch file is gone. Six open places filled, the second measurement and why (§3.3 (2)), what was changed after the tours were known (§0 item 12), the count of half turns (§6), two new limitations (§12 items 33 and 34). 11 marks are left, 9 different ones.
- `SHA256SUMS` is unchanged: it lists the patches, and none has changed.
- Procedure: step 7b done, commands 4a to 4c and 7, the reading list. Fill list and draft rows brought up to date.

## Checked

- Walk-through on `06a8459f` (a fresh Linux clone; only pages changed after it): 27 patches and 4 for the text fit, checks A, B and C pass, the text comes out letter for letter as the draft, `fill_check.py` 0, `make_prereg_text.py final` 0, and on the trial freeze commit `scored_list.py` no problems, `confirm` 0, `run.py scored --dry-run` 0.
- Tests, no simulation: group 1 1,486 passed, group 2 221 passed, nothing skipped in either. Text tests 18 passed in the trial state of `apply_r4.sh`. The new test of the real list: 4 passed, before and after the trial freeze.
- The seed search finds no strong hit in the files of this branch (only these files were looked at, not the block as a whole).
- No freeze patch touches one of the 45 planner files of the gap result; none of the 45 controller paths differs from round 4's launch commit, with the freeze patches applied.
- P-307 counted again from the files: 3,632 paths, 50 turned receives, 0 touches, 23 below the planner's limit, 9.6 and 10.3 mm; 6 of 153 carries, 5 of 30 tours, 120.0. All right. The second result has the same gaps (a test compares them).
- `main`'s folder has the 41 files of round 4's manifest, unchanged, so the first scored start is not refused for those.

## Not checked

- Step 10, the seed search, D-3, the recorder, the real launcher, `freeze_tests.sh`, and every test that simulates.
- Groups 3 and 4 of the tests, and D-3's kit, were run before P-310 only (no failure; 19 tests skipped, because a clone lacks the robot's shapes).
- The whole text was not read again line by line, only the changed places and what the programs compare.
- The changes of this branch have had no second reader.
