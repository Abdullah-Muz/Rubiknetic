# Last look at the freeze of G4, with the real list

2026-12-31, on `main` `e57a12c5` (P-307, P-308). By an AI assistant who had not written these pages. Nothing is frozen, nothing was simulated, planned or measured. Steps 8 to 12 were walked through in throwaway clones; only step 10 was replaced by a made-up report.

**In short: do not freeze yet. One thing has to be repaired first (finding 1, about 20 minutes of computing), two more would have stopped us on the way (2 and 3).** After the repairs in this branch steps 8 to 12 go through with the real list. No scored plan gives cause for worry.

## For the user, before they decide

1. **The list of the 30 tours is accepted only in one folder on this laptop.** In every fresh copy of the repository our own check refuses it, because three program files there end their lines differently. Nobody else could confirm a result, and one ordinary git command here could block the test. Repair: measure the distances once more (20 minutes). No plan is made, chosen or exchanged, and the distances must come out the same; if one does not, you are asked.
2. **The approved words stay true.** They say the test has "about 38" half turns; counted, it is 37, 34 of them with arm A aiming.
3. **What we knew about the aiming is a little incomplete:** the table counts some carries as zero that are not. In the test this adds at most 0.16 degrees of twist; the limit is 2.0. It now stands in the text.
4. **Three half turns come before arm A has received the cube, so it does not aim there.** Two earlier tours began like that; both turns were good (0.02 and 0.39 degrees).
5. **Two checks can run only after the freeze** (about 2 hours of simulation, step 13). The text will say that their result stands in the log. If one fails, a new freeze is needed.
6. **Unchanged:** today's robot fails one tour that we know, and the test needs 30 of 30.

## Findings by weight

Line numbers: `main` `e57a12c5`, folder `patches/r4` unless named.

| # | Weight | Finding | How it fails | Repair |
|---|---|---|---|---|
| **1** | **stops us, or lets a good result be called void** | `D64_scored_plan_checks/results/scored_g4_gaps.json`, `planner_files`: the checksums of `D26_handoff_pilot/tour_plan.py`, `transit.py` and `E7_scored_m7/run.py` are those of files with **Windows line ends**, as they lie in `main`'s folder. In the repository they have Linux line ends. `scored_list.py:633` compares byte for byte | `FACT`: in a fresh clone `scored_list.py` says "measured with other planner files", `gap_check.py confirm` ends with 1, `run.py scored --dry-run` with 2. With Windows line ends in the three files: 0. `verdict.py:463` uses the same rule, so the verdict would read INVALID in any other copy. In `main` too if git writes the files anew: `git reset --hard`, our own way back, does that when another git wrote the index (`FACT` in a clone) | measure again with Linux line ends, fill, commit: **step 7b and command 3b, new, not tried** (they compute and write on `main`). Changing the comparison instead would change pinned programs |
| **2** | **stops us** | `frozen_commits.py:17`: `099d17db` (list and gaps) has no judgement | `make_prereg_text.py` refuses in step 8 with the right `--commits-to`. With the one that the procedure names (line 58, "main before step 3") it runs, **but the list then leaves out `f7d91315`, the commit that lets drawn tours be replaced**, which the text promises to name | `last_look/T1R4_...patch`; procedure corrected (`RB^`) |
| **3** | **stops us** | procedure line 14: text branch "in a worktree", line 57: "WSL" | Linux git cannot read a worktree made by Windows: "REFUSED: frozen_commits.py". Windows Python fails, too, unless `PYTHONUTF8=1` | a clone; corrected |
| **4** | **cannot be filled truthfully** | marks REGRESSION, ZERO DIFF, COMMIT LIST and FREEZE ROW ask for something at or after the freeze commit; `fill_check.py` demands them before it | either an untrue sentence is frozen or we stop. REGRESSION is the worst: its two checks run in step 13 | words that are true, `FILL_LIST_R4.md` part 5. No program stops a scored start if step 13 was forgotten |
| **5** | stops us for a moment | procedure line 42: check C allows only the text, but the row with the user's yes belongs into the same commit (runbook, step 13) and the text names its number | check C says that `docs/DECISION_LOG.md` does not belong there | `FREEZE_ADD` extended |
| **6** | open places nobody fills | `run.py:54` and `:247` in the finished state ("cap row") stand in no list; no command for the other six; no value for `--rmax`; no command for the 18 patches that are applied by hand twice and the 4 more for the text | `fill_check.py` finds the marks, the rest is typing by hand | commands 4a, 4b (both tried), 4c (not run, P-226; `--rmax 5` is a proposal) |
| **7** | **a check that compares nothing** | no test opens the real list: 1,486 tests pass in the very state in which the scored start is refused | finding 1 would have been seen first at the scored start | new condition of step 7b: `scored_list.py` in a fresh clone. `PROPOSAL`: one test for it, in a file that is not frozen |
| 8 | left out | step 16 did not name the second row of P-308 (G5's slide test), which must come before the first scored tour | without it that test is lost for good; G4 does not suffer | settled while this was written: P-309 on `main` (`9922fb29`); the step names it |
| 9 | small | `make_prereg_text.py final` accepts any words in an open place, also none | a reader has to look at the eleven places | named here |
| 10 | small | the text says the skeleton of the list is kept in the freeze log; it lies in `$HOME/g4_scored_prep` only | it can be lost; the program prints it again (`FACT`: same checksum) | step 14 |

**Text, page, log and programs against each other:** the page is unchanged (`35510f47...`), and every passage it quotes still stands word for word in the text. The text did not know P-305 to P-307; now it does. 97 frozen paths with the checksum that the text names: right. I found no other contradiction between P-278 to P-308, text and programs.

## What changed in this branch

- **Text** (`PREREG_TEXT_R4_DRAFT.md`): six open places filled from P-305 and P-307 (gaps, replaced draws, list, plans, carries, stored states), two new limitations (§12 items 33 and 34), item 29 with the real numbers, the count of half turns (§6), and a paragraph that says what was changed after the tours were known (§0 item 12). 11 marks are left, 9 different ones.
- **`last_look/T1R4_text_with_scored_plans.patch`, NOT applied:** the programs that make this text (`make_prereg_text.py`, `frozen_commits.py`, `test_prereg_text.py`). **Text and patch belong together:** merged without the patch, three tests of `test_prereg_text.py` are red and step 8 would write the old text again. After step 7b two checksums, a commit and two lines change in it.
- Procedure, fill list and draft rows: corrected as above.

## Checked

- `apply_r4.sh` on today's `main`: every step fits. Then steps 8, 9, 11 and 12 by their own commands with the real list: checks A, B and C pass, `fill_check.py` 0, `make_prereg_text.py final` 0. The new text is made again, letter for letter, in two different copies.
- No freeze patch touches one of the 45 planner files of the gap result; none of the 45 controller paths differs from round 4's launch commit.
- P-307 counted again from the files: 3,632 paths, 50 turned receives, 0 touches, 23 below the planner's limit, 9.6 and 10.3 mm; 6 of 153 carries, 5 of 30 tours, 120.0. All right.
- `main`'s folder has the 41 files of round 4's manifest, unchanged, so the first scored start is not refused for those.
- The tests of `test_r4.sh`, no simulation, on the walked-through freeze state with the real list and the new text: group 1 1,486 passed; group 2 221 passed; group 3, in two pieces, no failure, 6 skipped (4 need the robot's shapes, which a clone does not have; 2 do not apply to a frozen tree); group 4 no failure, 15 skipped (the robot's shapes again).
- The command blocks 4, 4a and 4b as they stand in the procedure now, copied out of the page and run in a fresh clone.

## Not checked

- Step 10 (`plan_provenance.py`), step 7b, the seed search, D-3, the recorder, the real launcher, `freeze_tests.sh`, and every test that simulates.
- Whether new distances are equal to the old ones. `INFERENCE`: yes, the programs are the same but for line ends.
- Which git last wrote `main`'s index, so whether a `git reset --hard` there would really rewrite the files today.
- The whole text was not read again line by line, only the changed places and what the programs compare.
- The patch and this page have had no second reader.
