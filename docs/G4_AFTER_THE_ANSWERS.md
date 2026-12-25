# G4: what is entered and done after the user's answers

**State of 2026-12-24, after "Yes to all three". Parts 1, 2 and 2b are answered; their rows are on `main`.** The questions stand in [`G4_DECISIONS_AFTER_PR3.md`](G4_DECISIONS_AFTER_PR3.md).

| Part | Rows | Done | Open |
|---|---|---|---|
| 1, round 3 accepted | P-221 rulings, P-222 exception V8, P-223 result, P-224 to P-226 disclosures, P-227 two risks, P-228 closing row for the G5 render guard and the corrected time in P-224 | records and report (`4b5c2d7d`), filled candidate (`a91ccb17`), re-judge with git check, readings (`4c450fbf`) | – |
| 2, two test files | P-220; P-229 result of the first | G5's file: 113 of 113 passed (P-236). G6's file: 5 of 6 cases passed, case (f) failed (P-229); repaired (`03d68627`, `g6-offline-tools`) | the repeat of G6's file: it was refused and stays open (a further run needs a written reason, P-229) |
| 2b, straight-cube test | P-219; P-230 first start without a reading; P-231 second start | read: letter A (P-233), corrected in P-238 | – |
| choice | P-234: pressing, first step only, up to 60 hours | nothing run | **stopped before it began** (P-238): the gain was overstated; a new question is open (aim the hand, or the present robot) |
| **3 and versions 2, 3** | none | – | **wait for the answer to the new question ([`G4_CHOICE_AFTER_THE_TEST.md`](G4_CHOICE_AFTER_THE_TEST.md), top). Merge 2, freeze and scored run are not approved** |

*The parts below are kept as prepared. Where they say "not answered", the table above holds.*

**How to use it.** Part 1 is for question 1 alone, part 2 for question 3 alone, part 2b for question 2 alone. Each can be carried out without the others. Part 3 says what waits. Versions 2 (way I) and 3 (way II) are kept for the choice after the test; both must be read again then. A row is entered only if its question was answered, with the date and the user's own words in place of the marks `⟦…⟧`.
- Row numbers: `P-⟦n⟧`, given in the order below. `FACT`: the last row on `main` `7e47fed8` is P-239. Look again before writing.
- Two kinds of approval. "USER DECISION" only where the user was asked. Rows about which the user was **not** asked say "STANDING APPROVAL, P-214", so that no row claims an answer that was never given.

---

## Part 1: question 1 alone ("round 3 is accepted as a passed practice round under V8")

### 1.1 Does this bind the user to way I? No.

`FACT`, read in `tools/post_pr3.sh`, `post_pr3_lib.py`, `fill_rev3_pilot.py` and the runbook (`g4-post-pr3-plan`, `2849d71f`):
- `--outcome PASS` only repeats the reading. The script refuses any other word than the one in its own check file.
- **derive** writes new files and changes none: the memory value, and a copy of the plan text filled with round 3's numbers, which is not in force. It prints the key for the self-check.
- **commit** only prints a list. The records are committed for every outcome, also after a failure (runbook S4, P-193 (e)).
- After it the script names `merge2` as the next step, but that is a stop of its own, which the user must approve. Nothing goes on by itself.

**Two things need care, because they could be read as more:**
- By P-212 (6), "if PR3 passes", merge 2, the freeze and the scored run are the next steps of the plan, P-202 (1) approved the same steps in advance for round 2, and P-214 is a general approval. So row 3 says in words that this acceptance approves none of them.
- `INFERENCE`: way II stays open. It needs its own row in any case, because P-209 and P-210 (2) must be changed for a further round.

### 1.2 The rows, in this order

**Rows 1 and 2** (rulings after the launch; exception V8) and **row 4** (three disclosures): word for word as in version 2 below.

**Row 3, the result:** the text of row 3 in version 2, without its sentence on row 6, and with this end:

> … In 5 of the 10 tours arm A's joint 2 is planned beyond the 1305 data sheet; what follows from that is not decided. **This acceptance approves neither merge 2 nor the freeze nor the scored run.** The user chooses first between going on with the present robot and repairing it; until then PR3 is neither confirmed nor given up as the base for the freeze | APPROVED (USER DECISION ⟦yyyy-mm-dd⟧) |

**Row 5, two risks** (not asked; it only discloses)

> | P-⟦n⟧ | **Disclosure: two risks for G4's scored run, described after PR3.** (1) The release check can stop a clean tour by mistake: about 23 % for at least one stop in 20 clean one-layer tours (bootstrap 0 to 53 %), most of it from one release; at first look it missed one of six recorded drops (28143). (2) A turn can twist the whole cube in arm A's hand by more than the limit of 2.0°: about one in two for at least one such turn in 20 clean tours; anything from about 15 to 80 % fits the data. Largest one-layer values so far 1.817° (D10) and 1.751° (PR3). The size of the risk is not new: the round 3 confirmation sheet gave the scored run about 0.33-0.35. Sources: `RELEASE_CHECK_RISK_2026-12-24.md` (`g4-pr3-independent-look`), `CORE_ROTATION_RISK_2026-12-24.md` (`g5-plan-from-camera`) with its review `REVIEW_CORE_ROTATION_RISK_2026-12-24.md` (`09e8559f`). The limit of 2.0° is not changed | APPROVED (USER STANDING APPROVAL, P-214), ⟦yyyy-mm-dd⟧ |

*Not entered:* joint ranges and speed, D45, the test of question 2, way I or way II, SC1_01, runs beside the other project.

### 1.3 The commands

C = the assistant, U = the user. WSL unless Git Bash is named. Each step waits for the one before; exit 10 of `post_pr3.sh` is a planned stop, 2 a refusal: stop and report.

```bash
PP=/mnt/c/dev/Rubiknetic_wt_post_pr3/tools/post_pr3.sh; W=/mnt/c/dev/Rubiknetic_wt_post_pr3
P=/home/fwdev/.venvs/rubiknetic/bin/python; N=pr3_pilot_final_v8; R=experiments/D36_pilot_report/results
cd /mnt/c/dev/Rubiknetic
# 1. C: is PR3 over? exit 0 needed
$P -B $W/experiments/D58_pr3_rca/tools/run_ended.py --pilot-ended /mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r3/logs
# 2. C: memory value, selfcheck key, filled candidate; ends at STOP "commit"
bash $PP --from derive --name $N --outcome PASS
```

**3. C, Git Bash: the commits on `main`.** The STOP's list, plus the ledger file that it does not name:

```bash
cd /c/dev/Rubiknetic && git status --short --untracked-files=no                     # must print nothing
D=experiments/D36_pilot_report/results/pr3_pilot_final_v8; L=experiments/E9_scored_g4/pilot_r3
git add $L/run/results                                                              # 34 files, 252.7 MB
git add -f $L/logs/HEAD_at_launch.txt $L/logs/PILOT_DONE $L/logs/start1.log $L/logs/start2.log $L/logs/start3.log
git add $D.json $D.md ${D}_d31_ledger.json ${D}_criteria_dump.json ${D}_rejudge.txt ${D}_rejudge.json ${D}_pr3_check.json ${D}_mem_threshold.json
git diff --cached --stat | tail -1                                                  # 47 files
git commit -m "PR3 records, logs and D36 report (UNSCORED smoke; 10 of 10; PASS as read by the tools only under exception V8)"
git add experiments/E9_scored_g4/PREREG_REV3_CANDIDATE_pr3_pilot_final_v8_filled.md experiments/E9_scored_g4/PREREG_REV3_CANDIDATE_pr3_pilot_final_v8_filled.json
git commit -m "Revision-3 candidate filled from PR3 (not in force)"
git add docs/DECISION_LOG.md && git commit -m "P-⟦first⟧ to P-⟦last⟧: PR3 accepted as a passed practice round under V8; disclosures"     # rows 1 to 5
```

```bash
# 4. C, WSL: the re-judge once more, now with its git check; its result goes into row 3 (before the third commit) or into the next row
$P -B tools/verify_g4.py --results experiments/E9_scored_g4/pilot_r3/run/results --trials experiments/E9_scored_g4/pilot_r3/trials.json
# 5. C: the readings fixed before PR3 (the brief of the runbook waits: its text leads on to merge 2)
bash $W/experiments/D58_pr3_rca/tools/readings_pr3.sh --name $N
```

**6. C, Git Bash:** commit the two files with the readings on `g4-post-pr3-plan` (worktree `C:\dev\Rubiknetic_wt_post_pr3`) and push; push `main`.

**Then stop. Merge 2 waits for the choice between the ways.** `post_pr3.sh` is not called with `--from merge2`, and the technical report keeps its marks for the open base.

---

## Part 2: question 3 alone (two test files)

> | P-⟦n⟧ | **One run each of `test_d59_loop.py` (G5) and `test_d49_camera_processes.py` (G6).** User: "⟦the user's words⟧". Without MuJoCo, on a quiet machine, when no run of this project is active. The second starts up to three Python processes and stops only its own. The result is reported as it is; a repeat needs a reason that is written down | APPROVED (USER DECISION ⟦yyyy-mm-dd⟧) |

- It depends on nothing in part 1. If part 1 is not carried out, this row is a commit of its own on `main`.
- The files are on branches, not on `main`: `experiments/D59_g5_closed_loop/tests/test_d59_loop.py` on `g5-plan-from-camera`, `experiments/D49_g6_offline/test_d49_camera_processes.py` on `g6-offline-tools`. Each is run in its branch's worktree, one after the other, with the row's number in the report.
- The second needs its switch `RUBIKNETIC_REAL_PROCESSES=1` and the Linux disk (its first lines give the command). Its duration is not known. **U starts them in the user's own terminal,** because one of them was refused by the permission system before; the answer does not lift that refusal.

---

## Part 2b: question 2 alone (the straight-cube test)

**The row,** word for word from section 1 of `C5_X4_READINGS_BEFORE_RUN.md` (`g5-plan-from-camera`, `e9c6f253`). It stays on one line; only the number, the user's words and the date (twice the same) are filled in. This row keeps its own marks `<…>`, because the launcher looks for them and refuses if one is left:

```
| P-NNN | **The straight-cube test may run (UNSCORED; diagnostic state edits)** (user, <yyyy-mm-dd>: "<user's words>") One run of `experiments/D62_g4_repairs/run_straight_cube_tests.sh --straight` as fixed in `C5_X4_READINGS_BEFORE_RUN.md`: PR2 half turns s28156 t4, s28160 t8, s28154 t4 and s28154 t6 and quarter turn s28156 t2, the simulated cube set by hand to find a cause, never in a run that counts. It may run beside the user's other project: exception to P-201 (3) for this test only. No other MuJoCo job of this project runs meanwhile. | **APPROVED (USER DECISION <yyyy-mm-dd>)** |
```

It is entered in the **main tree**, `C:\dev\Rubiknetic\docs\DECISION_LOG.md`, and committed there as a commit of its own, before the start. The general approval P-214 does not cover it: it sets the cube's state by hand and makes an exception to P-201 (3).

**The start command.** U, own WSL window (Ubuntu-24.04) that stays open; first the check, which starts nothing:

```bash
bash /mnt/c/dev/Rubiknetic_wt_g5_plan/experiments/D62_g4_repairs/run_straight_cube_tests.sh --dry-run --straight --approval P-NNN    # must end with READY
bash /mnt/c/dev/Rubiknetic_wt_g5_plan/experiments/D62_g4_repairs/run_straight_cube_tests.sh --straight --approval P-NNN
```

- 3.3 to 5.8 hours. Ctrl-C stops it; the same command goes on. Exit 4 means: start the same command once more, no reading before that. Exit 1 or 2: stop and report.
- Meanwhile no other MuJoCo job of this project, and not the two test files of part 2 (they need a quiet machine). Part 1 needs no MuJoCo; its steps may be done before or after.
- The outputs (`experiments/D51_pr2_rca/out/` in the worktree of `g4-pr2-rca`) are not committed by the script: copy them away.
- **After it:** the letter with the share, its range and the risk at both ends goes into the log in a row of its own, also if it is C. Then annexes 1 and 2 of the decision page are brought up to date and the choice between the ways is asked. A letter starts nothing by itself.
- **If the answer is no, or none comes:** no row, nothing runs; the choice is asked on today's knowledge.

---

## Part 3: what waits

- **C5 and X4:** their row stays withdrawn (`5495fa56`). C5 is contained in the straight-cube test. X4 stays approved by P-208 (1), but is not part of that test.
- **The choice between way I and way II,** and with it merge 2, D-3, D45, the drop check, joint ranges and speed: versions 2 and 3.

---

## Version 2: way I, for the choice after the test

*For the choice after the test, and the source of the rows that part 1 cites. Written for the first page with six questions (`6d34abd9`): rows 6 to 9 belong to questions that would be asked again. Row 5 is replaced by row 5 of part 1. What part 1 has entered and committed is not done again.*

### 2.1 The rows, in this order

**Row 1, rulings after the launch** (not asked)

> | P-⟦n⟧ | **PR3 rulings made after launch and before any PR3 record was read.** ⟦the draft row of `docs/ROWS_AFTER_PR3_DRAFT.md` section 2, first one, word for word, on `g4-post-pr3-plan` `2849d71f`; its last sentence filled:⟧ PR3's reading under them: PASS, only with ruling V8 (next row) | APPROVED (USER STANDING APPROVAL, P-214), ⟦yyyy-mm-dd⟧ |

**Row 2, the exception V8** (decided by the user on 2026-12-22 local time, before any result)

> | P-⟦n⟧ | **PR3 crash exception (ruling V8), decided by the user before any PR3 result was seen.** ⟦the V8 draft row of the same section, word for word, with its marks filled as follows⟧ | APPROVED BY THE USER before any PR3 record was opened (`PR3_CRASH_EXCEPTION_BEFORE_READING.md`), entered ⟦yyyy-mm-dd⟧ |

| Mark in that draft | Filling |
|---|---|
| the reading of the cause file | external confirmed: a python process with 623.7 MB of its own was killed for lack of memory at 2026-12-23T00:57:11Z, 8 s before the stop; other processes held 96.6 % of the listed memory; that it was PR3's worker is an inference from name, size and time |
| written / committed / ledger lines | 2026-12-23T04:42:03Z / 04:42:06Z (`356b4a7b`) / 2 |
| pushed | ⟦time from GitHub; not looked up here⟧ |
| end of start 3 | 2026-12-24T07:52:19Z |
| review | `docs/REVIEW_V8_TOOLS_2026-12-23.md`, closure check 3 `4a103e54`, READY |
| outcome and decision | PASS as read by the tools; V8 WAIVED |

**Row 3, the result** (question 1)

> | P-⟦n⟧ | **PR3 (round 3, the last pre-freeze pilot of G4) recorded: PASS under exception V8, 10 of 10 tours. The user accepts this reading: "⟦the user's words⟧".** UNSCORED; not a G4 result. Run code `49cac47f`, seeds 28163-28172, c1 one-layer receives only; run state COMPLETE, 10 records, all ledgered, start 3 ended 2026-12-24T07:52:19Z. **Without V8 it would not have passed:** the D36 report's kill-and-resume check reads FAIL in 2 of 10 items and stays so. Independent re-judge: AGREE, 10 of 10 (its git check was skipped before the commit; repeated after it: ⟦result⟧). D8 PASS on 164 handoffs, largest change 0.183 mm / 0.687°. 60 of 60 turns match the oracle; largest core rotation 1.751° of 2.0° (D10 had 1.817° in a one-layer tour that passed). Failed operations 0 of 275 without the 10 t0 operations, 0 of 285 with them. Carry analysis required: 0 of 51. Peak memory 751 MB: `min_free_mem_gb` stays 2.0 (⟦confirmed by `pr3_pilot_final_v8_mem_threshold.json`⟧). Selfcheck record: `PR3/s28163`. The c1 restriction was chosen after all 10 PR2 records, the D51 analysis and the early look at 6 of 10 (P-203) had been read; PR2's c1 tours are not pooled with PR3 (P-210, P-211 (d)). Until the freeze the pre-registration's text on holds contradicts `scored_list.py` (P-211 (e)). In 5 of the 10 tours arm A's joint 2 is planned beyond the 1305 data sheet (row ⟦n of row 6⟧). Report: `experiments/D36_pilot_report/results/pr3_pilot_final_v8.md`, SHA-256 `dea920fd…57f2`; records ⟦commit 1⟧ | APPROVED (USER DECISION ⟦yyyy-mm-dd⟧) |

**Row 4, disclosures** (not asked; three rows, texts in `ROWS_AFTER_PR3_DRAFT.md` section 6, word for word)

> | P-⟦n⟧ | **Disclosure: PR3's unplanned stop and the exception V8.** ⟦draft text; cause file status: external confirmed⟧ | APPROVED (USER STANDING APPROVAL, P-214), ⟦yyyy-mm-dd⟧ |
> | P-⟦n⟧ | **Disclosure: a stray run of the default test suite beside PR3.** ⟦draft text; the tour running then: s28163 (start 1 from 17:16:17Z, wall time 7,774 s, so until about 19:26Z at the earliest)⟧ | APPROVED (USER STANDING APPROVAL, P-214), ⟦yyyy-mm-dd⟧ |
> | P-⟦n⟧ | **Disclosure: the seed search was run once, by mistake, on the registered scored block.** ⟦draft text⟧ | APPROVED (USER STANDING APPROVAL, P-214), ⟦yyyy-mm-dd⟧ |

**Row 5, false stops** (not asked; it only discloses)

> | P-⟦n⟧ | **Disclosure: the release check of G4 can stop a clean tour by mistake.** ⟦second row of annex 2 in `G4_DROP_CHECK_DECISION.md`, word for word⟧ Whether the check stays is not decided; the user decides after D45 and before the freeze | APPROVED (USER STANDING APPROVAL, P-214), ⟦yyyy-mm-dd⟧ |

**Row 6, joint ranges and speed** (question 2)

> | P-⟦n⟧ | **G4: joint ranges and joint speed stay as simulated (changes P-17's clause "narrow J2/J4 to the 1305 spec if the arms are 1305+", and R2-15 and R2-17 as kept by P-97 (4)).** User: "⟦the user's words⟧". Both decisions had been approved and were not carried out; this was found and is changed **after** D10, PR2 and PR3 were known. The arms keep the ranges of the manufacturer's robot description (joint 2 to 120°, joint 4 to −11°) instead of those of the 1305 data sheet (116°, −6°), and joint speed is not limited: arm B's last joint turns back in one second, commanded at 283, 424 or 565°/s against 180°/s, with the hand open but still around the cube, which arm A holds (29 of PR3's 60 turns; 59 of G2's 128 scored trials). The fingers never exceed 225 mm/s (at most 139). Named as R2-15 asks: 2 of 6 tours of D10, 3 of 10 of PR2 and 5 of 10 of PR3 have planned postures of arm A's joint 2 outside the data sheet; for the scored run the number is reported. Every G4 report, the README and the plan's limits 19 and 20 say so. G2 stays signed off by its own plan (P-141, P-144); against the data sheet its margins at the grasp are 14.1° (arm B) and 23.9° (arm A). If the robot program is changed for another reason before the scored run, both are corrected in the same round. Source: `JOINT_RANGE_DECISION_2026-12-24.md` (`515c8236`) | APPROVED (USER DECISION ⟦yyyy-mm-dd⟧) |

**Row 7, order** (question 3)

> | P-⟦n⟧ | **G4: D45 stage 0 runs before the D-3 fault smoke tours** (changes only the order in P-201 (3), P-210 (3) and P-212 (6)). User: "⟦the user's words⟧". Both still run before the freeze (P-198, P-188 D-3 a). What each D45 result means was committed before the run (`STAGE0_READINGS_BEFORE_RUN.md`, ⟦commit used⟧). The thresholds are not re-tuned on D45 (P-201 (2)). The drop check is decided between D45 and D-3 | APPROVED (USER DECISION ⟦yyyy-mm-dd⟧) |

**Row 8, what counts as a drop** (question 4)

> | P-⟦n⟧ | **D45: a second way to count a real drop** (adds to the labels approved in P-201 (2)): for at least 0.1 s no gripper supports the cube, and it is more than 5 mm lower than at the start of the release. User: "⟦the user's words⟧". The rule is used only where the approved labels leave a release "unclear". Fixed before D45 started; both readings are always printed; an approved label is never changed. The rule was made after seeing the six recorded drops and has no independent test | APPROVED (USER DECISION ⟦yyyy-mm-dd⟧) |

The first sentence must stay word for word: the scorer looks for it, and for the date, and refuses the row otherwise.

**Row 9, beside the other project** (question 5)

> | P-⟦n⟧ | **The Rubiknetic jobs after PR3 may run while the user's other projects run (extends P-218 (1) beyond PR3).** User: "⟦the user's words⟧". ⟦`ROWS_AFTER_PR3_DRAFT.md` section 4, word for word⟧ | APPROVED (USER DECISION ⟦yyyy-mm-dd⟧) |

**Row 10, two test files** (question 6)

> | P-⟦n⟧ | **One run each of `test_d59_loop.py` (G5) and `test_d49_camera_processes.py` (G6).** User: "⟦the user's words⟧". Without MuJoCo, on a quiet machine, when no run of this project is active. The second starts up to three Python processes and stops only its own. The result is reported as it is; a repeat needs a reason that is written down | APPROVED (USER DECISION ⟦yyyy-mm-dd⟧) |

**Row 11, order of one patch** (not asked)

> | P-⟦n⟧ | **SC1_01 is applied with merge 2, not in the freeze commit (amends P-217's wording for item (1)).** ⟦`ROWS_AFTER_PR3_DRAFT.md` section 3, word for word; outcome: PASS⟧ | APPROVED (USER STANDING APPROVAL, P-214), ⟦yyyy-mm-dd⟧ |

*Not entered now:* the time limit (row 4b), the crash rules (C1 to C9), the drop check itself, the G1 limitation 13, what happens to the re-validation of B1c. Each comes later, some only with the user's own answer.

### 2.2 The commands

C = the assistant, U = the user. WSL unless Git Bash is named. **Each step waits for the one before; exit 10 of `post_pr3.sh` is a planned stop, 2 a refusal: stop and report.**

```bash
PP=/mnt/c/dev/Rubiknetic_wt_post_pr3/tools/post_pr3.sh; W=/mnt/c/dev/Rubiknetic_wt_post_pr3
P=/home/fwdev/.venvs/rubiknetic/bin/python; N=pr3_pilot_final_v8; R=experiments/D36_pilot_report/results
cd /mnt/c/dev/Rubiknetic
# 1. C: is PR3 over? exit 0 needed
$P -B $W/experiments/D58_pr3_rca/tools/run_ended.py --pilot-ended /mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r3/logs
# 2. C: memory value, selfcheck key, filled candidate; ends at STOP "commit"
bash $PP --from derive --name $N --outcome PASS
```

**3. C, Git Bash: the commits on `main`.** The STOP's list, plus the ledger file that it does not name:

```bash
cd /c/dev/Rubiknetic && git status --short --untracked-files=no                     # must print nothing
D=experiments/D36_pilot_report/results/pr3_pilot_final_v8; L=experiments/E9_scored_g4/pilot_r3
git add $L/run/results                                                              # 34 files, 252.7 MB
git add -f $L/logs/HEAD_at_launch.txt $L/logs/PILOT_DONE $L/logs/start1.log $L/logs/start2.log $L/logs/start3.log
git add $D.json $D.md ${D}_d31_ledger.json ${D}_criteria_dump.json ${D}_rejudge.txt ${D}_rejudge.json ${D}_pr3_check.json ${D}_mem_threshold.json
git diff --cached --stat | tail -1                                                  # 47 files
git commit -m "PR3 records, logs and D36 report (UNSCORED smoke; 10 of 10; PASS as read by the tools only under exception V8)"
git add experiments/E9_scored_g4/PREREG_REV3_CANDIDATE_pr3_pilot_final_v8_filled.md experiments/E9_scored_g4/PREREG_REV3_CANDIDATE_pr3_pilot_final_v8_filled.json
git commit -m "Revision-3 candidate filled from PR3 (not in force)"
git add docs/DECISION_LOG.md && git commit -m "P-⟦first⟧ to P-⟦last⟧: PR3 accepted under V8, disclosures, joint ranges, D45 order"     # rows 1 to 11
```

```bash
# 4. C, WSL: the re-judge once more, now with its git check; its result goes into row 3 (before the third commit) or into the next row
$P -B tools/verify_g4.py --results experiments/E9_scored_g4/pilot_r3/run/results --trials experiments/E9_scored_g4/pilot_r3/trials.json
# 5. C: the readings fixed before PR3, then the brief
bash $W/experiments/D58_pr3_rca/tools/readings_pr3.sh --name $N
$P -B $W/experiments/D58_pr3_rca/tools/fill_brief.py --pilot PR3 $R/$N.json --check $R/${N}_pr3_check.json --outcome PASS \
   --readings $W/experiments/D58_pr3_rca/results/${N}_readings.json --rulings $W/experiments/D58_pr3_rca/results/${N}_readings_ruled.json \
   --out $W/docs/G4_SCOPE_BRIEF_PR3.md
```

**6. C, Git Bash:** commit these three files on `g4-post-pr3-plan` (worktree `C:\dev\Rubiknetic_wt_post_pr3`) and push. Fill the 13 open places of the technical report on `g7-techreport-update`, take the marks away, run its check again, push.

**7. `bash $PP --from merge2 --name $N --outcome PASS`, then merge 2 in this order** (Git Bash; the check before each merge: `MERGE_REHEARSAL_2026-12-23.md` section 3; its tests: section 6):

| Step | What | Head when rehearsed |
|---|---|---|
| 1 | `g4-post-pr3-plan` (with the readings) | `2849d71f` |
| **1b** | `g4-pr3-independent-look` | `833272f9` |
| 2 | `g4-freeze-prep` | `0f0258a4` |
| 3 | `g4-d45-inject` | `d086e72f` |
| **3b** | `g4-d45-readings` | `f598fe7e`; now `7d7becc3`, the same files |
| 4, 5, 6 | `g4-tour-gif`, `g4-postpilot-prep`, `g4-freeze-r3` | `e67d2a63`, `3c04385f`, `acacdb5f` |
| 7 | patches T1, T2, T3, then SC1_01, then E4A with E7A, own commits | hashes in `APPLY_ORDER_VARIANT_B.md` |
| 8 | `g7-techreport-update` | `b75d1be6` |
| 9 | LS1, LS2, LS3 in one commit (row 9; runbook P4b) | `tools/launcher_scope/SHA256SUMS` |

`FACT`, rehearsed on 2026-12-24 with git only: 0 conflicts, all patches apply, 0 of 41 controller paths change. No test was run on the merged tree. `post_pr3.sh` does not name 1b and 3b.

```bash
# 8. C: checks after merge 2
bash $PP --from postmerge --name $N --outcome PASS
# 9. U, own terminal, one job at a time: D45 (6 to 14 h), after the point below
bash experiments/D45_drop_injection/run_stage0.sh --approval P-201
# 10. C: read D45 against the page that was fixed before
$P -B experiments/D45_drop_injection/score_options.py --runs experiments/D45_drop_injection/runs --height-rule-row P-⟦n of row 8⟧
```

- **Before step 9, because of row 8:** row 8 must be committed on `main` before D45 starts; the scorer checks this for every trial. The switch is built (`7d7becc3`): in step 10 add `--height-rule-row P-⟦n of row 8⟧`. Without it the approved labels count. Revisions 3 and 4 of the page have had no second review; I recommend one short look before D45.
- **After step 10:** the user decides on the drop check (A keep, B change, C allow a number). **Only then D-3** (runbook P5, P6). `post_pr3.sh` names the video and the freeze after its D45 step; it does not remind of D-3.
- If the check stays: D-3, seed search, scored plans, the plan text with limits 19 to 29 (RW9 right after RW8), freeze. If it changes: version 3.

---

## Version 3: way II, for the choice after the test (preview)

**NOT USED (2026-12-24).** P-234 is shorter: it covers the first step of pressing only, because the long row below asks for more than the user was asked. And P-238 corrects the gain that pressing can bring (about 0.12 at best, not three quarters of 0.53). If the hand is to aim instead of press, this version must be written anew.

*Must be brought in line with the test and with a reviewed design page before use.*

### 3.1 The rows, in this order

Rows 1 to 5 and the row of the test files stand in the log already (parts 1 and 2).

**The row of the choice**

> | P-⟦n⟧ | **G4: the robot is repaired, then exactly one more practice round (changes P-209, P-210 (2) and P-212 (5)).** User: "⟦the user's words⟧". (1) First one repair on the present robot, in development: pressing the cube straight in arm A's grip before a turn, with a two-layer grip of arm B. This names P-211 (a) ("the controller code ... unchanged"), adds to its scope phrase "with a two-layer pressing grip before each turn", and uses P-168 D-8, whose condition (more than about 1 degree) is met. Only if pressing shows the effect fixed beforehand: the joint ranges of the data sheet as approved in P-17 (joint 2 to 116°, joint 4 to −6°) and joint speed at most 3.14 rad/s (R2-17, kept by P-97 (4)). The release check stays as in P-198; the form "one more window" is only computed and logged. (2) Development runs are unscored and never count toward a round. Pressing is judged by comparing the same turns with and without it; the turns without it come from the one-layer tours of PR2 ⟦and PR3, whose own result does not change by this⟧. Wanted effect: ⟦value, fixed beforehand⟧. Hard stops: a turn above 2.0°, a drop, a new contact, a shift of the cube or a twist by the pressing above ⟦limits⟧. One attempt, at most ⟦60⟧ machine-hours until the decision on pressing and ⟦90⟧ in all; otherwise the work stops and returns to the user. Development stays on a branch and changes no frozen path on `main`, so the present robot with PR3 as its base stays available. (3) The exact rules, numbers, seeds and the crash rule are fixed in a design page with its own row before the first development run. (4) The cap of 3 rounds (P-209) becomes 4. Round 4 is the last: ten one-layer tours on ten seeds of the reserve 28173-28199, 10 of 10 to pass, no top-up. Its launch commit becomes the base for the zero-diff check, its records the source of the selfcheck record and of the memory value. (5) During development the changed parts stay on a branch; once they go into round 4, PR3 is void as the pilot of record (P-210 (2)). D10, PR2 and PR3 stay reported, and every G4 statement names all four rounds and all development attempts. (6) The limits of the G4 criteria, 2.0° included, are not changed. (7) The changed parts get new files; G2's files, its model and its sign-off stay untouched. With the new speed and joint ranges G4's turn is no longer the turn that G2 tested; every G4 text says so, and every record names the versions that ran. Decided after D10, PR2 and PR3 were known | APPROVED (USER DECISION ⟦yyyy-mm-dd⟧) |

**Also needed then:** a row for longer runs beside the other project (row 9 of version 2); the rows on D45 before D45 starts.

*Entered later, before the first development run:* the row of the design page (annex 1.4 of the decision page), as P-212 was for round 3.

### 3.2 What follows

1. The PR3 records are committed already (part 1).
2. **No merge 2, no freeze.** `post_pr3.sh` is not continued after its commit step. `g4-freeze-prep`, `g4-postpilot-prep`, `g4-freeze-r3` and the patches name PR3 in many places and wait until round 4 is accepted; then they are brought up to date and reviewed again.
   `PROPOSAL`: merge only `g4-post-pr3-plan`, `g4-pr3-independent-look`, `g4-d45-inject` and `g4-d45-readings` (records, tools, tests; no frozen file). *This shorter order was not rehearsed.*
3. Write and review the design page; enter its row.
4. A development branch with the changed parts in new files. `FACT`: G2's `two_arm.py`, `layout.py` and `build_model.py` are frozen (P-141) and are used by G4, so they are copied, not edited. The kit of D57 (`g4-optionA-dev`) holds a prepared program for pressing the cube straight, its rules and its launcher; it was written for the program of round 2 and has never run.
5. Development runs, one job at a time; then D45 on the changed program; then the go or stop by the numbers fixed in step 3.
6. Lock the program, review, seed audit, plans, launch of round 4 with the crash rule fixed beforehand.
7. Reading as for PR3. Only after its acceptance merge 2, D-3 and the freeze, with round 4 in the place of PR3. Plan limits 7, 19, 20, 25 and 26 (RW9) must then be written anew.

---

## Not checked

The commands were read from the runbook and the scripts, not run. The push time of the cause file. Whether `verify_g4.py` passes its git check on the committed records. The rows were not compared with a log format checker.
