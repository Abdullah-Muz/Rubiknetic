# The sign-off row of G4, brought up to round 4

**A template, not a sign-off.** Written 2027-01-01, before any scored tour had flown. `PROPOSAL`: it takes the place of the template in `experiments/E9_scored_g4/patches/FREEZE_COMMIT_EDITS.md` (2026-12-24) once the user agrees. Nothing in the decision log or in `docs/VALIDATION_PLAN.md` was changed. Section 2 was changed and section 2a added after a reading by somebody else (`REPAIRS_D71.md`); the row of section 1 was not touched.

## 1. The row after a pass

Only after a final PASS (`RESULT_REPORT_TEMPLATES.md`, letter A) **and** the user's own yes to the sign-off. One line, letter by letter; only the number, the commit and the date are filled in.

```text
| P-NNN | **G4 signed off; freeze commit FULL-40-CHARACTER-COMMIT.** G4 SIGNED OFF: PASS in simulation (c1 one-layer receives only, narrowed after PR2; arm A aims by fixed angles from earlier simulation runs, not measured by a robot; aiming and a more patient drop check were added after PR3), with the limitations of the G4 report | **APPROVED (USER DECISION yyyy-mm-dd)** |
```

The freeze commit is `caa08d32bbc847d142f4116644d160e6597dde91`. If a check after the freeze fails and a new freeze is made, it is the new one.

**What differs from 2026-12-24, and why**

| | 2026-12-24 | Now | Why |
|---|---|---|---|
| the scope in brackets | "(c1 one-layer receives only, narrowed after PR2)" | the longer phrase above | the robot was changed after that day (P-277). Registration, section 5.7: every pass statement in one line carries this phrase, the log row of the pass named expressly; the user approved it word for word (P-303 (1)). It is copied from there, and a test compares it |
| the freeze commit | open | known | P-312 |
| everything else | | the same, letter by letter | G6's programs read the row as a whole |

Nothing else is added to the row. The two limits of the maker, the known failed tour and the counting of the scored turns stand in the next row and in the report.

## 2. The row behind it: the fields of `docs/VALIDATION_PLAN.md`

Names in `{{...}}` are those of `report_numbers.py`. The words "replaced", "error", "void" and "mistake" are avoided here: G6's programs print a warning when a row that names the sign-off holds one of them (`check_signoff_row.py` tries it).

```text
| P-NNN+1 | **G4 sign-off record: the fields of docs/VALIDATION_PLAN.md for row P-NNN.** `gate_id` G4; `date` yyyy-mm-dd; `approver` the user; `test_evidence_paths` the results folder, its logs, verdicts and repeats, and the G4 report; `tolerances_and_trial_counts_pre_registered` experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md revision 3, frozen in `caa08d32` (P-312): 20 clean and 10 planned-fault tours, all had to be good at both judges; `PASS` in simulation (c1 one-layer receives only, narrowed after PR2; arm A aims by fixed angles from earlier simulation runs, not measured by a robot; aiming and a more patient drop check were added after PR3), with the limitations of section 12 of the registration; `unresolved_risks`: simulation only; two limits of the maker are not kept: arm A's joint 2 goes to 120 degrees instead of 116, arm B's wrist is commanded at up to 565 degrees per second instead of 180 (flown: {{J2_FLOWN}}; {{WRIST_FLOWN}}); the same robot does not pass development tour 887114 (2.12 degrees of twist, limit 2.0; P-271, P-285); the turns of the scored clean tours were counted on 2026-12-24, before aiming was decided, and the count was used in the chances behind it (section 0, item 12); at an early release of a one-layer cube the drop check alone did not see the drop, the watch that follows it did; largest twist here {{TWIST_MAX}}; the clean tours still fit a failure rate of up to {{CLEAN_RATE_UPPER}}; drawn again {{REPLACED}}; lost {{LOST_TOURS}}; repeats {{REPEATS}}; exceptions {{EXCEPTIONS}}; slide after a carry {{CAUSE_ANALYSIS}}; `next_authorized_phase` to be chosen by the user | RECORDED yyyy-mm-dd |
```

## 2a. The same phrase in the other places

Section 5.7 of the registration names them: every pass statement in one line carries the phrase. `docs/VALIDATION_PLAN.md`, behind the five boxes of G4 (in the form of the line for G2):

```text
**G4 PASSED in simulation (yyyy-mm-dd, user sign-off, P-NNN)** (c1 one-layer receives only, narrowed after PR2; arm A aims by fixed angles from earlier simulation runs, not measured by a robot; aiming and a more patient drop check were added after PR3), with the limitations of [the G4 report](<path>).
```

README and status files:

```text
G4 passed in simulation (c1 one-layer receives only, narrowed after PR2; arm A aims by fixed angles from earlier simulation runs, not measured by a robot; aiming and a more patient drop check were added after PR3); report: <path>.
```

Both only after the row of section 1. The boxes of G4 are ticked by the user's yes, not by a program.

## 3. The row after any other outcome

No row holds the words "G4 signed off" without "not". The first bold words say NOT PASSED, INVALID or NOT STARTED, as the letter of the report says.

```text
| P-NNN | **G4 NOT PASSED in simulation (scored run, freeze commit `caa08d32`): <the title of the report of letter B, C, E1 or E2>.** Report: <path and commit>. G4 is not signed off. What follows is the user's choice (P-188 D-6 a) | RECORDED yyyy-mm-dd (result) |
| P-NNN | **G4 INVALID (scored run, freeze commit `caa08d32`): <reason, letter D>.** Neither passed nor failed. Report: <path and commit>. G4 is not signed off | RECORDED yyyy-mm-dd (result) |
| P-NNN | **G4 NOT STARTED: <word of the D-3 reading, letter F>.** No scored tour has flown. Report: <path and commit>. G4 is not signed off | RECORDED yyyy-mm-dd (result) |
```

## 4. Who reads the row, and what they say to the new words

`FACT`: on `main` no program reads it. A search of all local branches for the words of the row finds three readers, all of G6 (`g6-robot-update`, `2bc50e9b`; older G6 branches hold older copies of the same three). `check_signoff_row.py` asked each of them on 2027-01-01 without changing them; what they said: `signoff_check_2027-01-01.txt`.

| Reader | G6 as it is | G6 with patch 0005 |
|---|---|---|
| `src/rubiknetic/g6/g4_freeze.py`, `signoff_problems` (pin of the freeze) | row of 2026-12-24: accepts; **new row: refuses** | row of 2026-12-24: refuses; **new row: accepts** |
| `experiments/D53_g6_s1_tools/d53_common.py`, `signed_off` (list builder, camera lists; asks the one above) | the same | the same |
| `experiments/D49_g6_offline/s1_compile.sh`, `signoff_of` (launcher) | the same | the same |

With the patch all three also accept the new row when the record row of section 2 stands behind it, without a warning. They refuse it with one word added, and they refuse the rows of section 3 (asked: NOT PASSED) in both states.

**So nothing wrong can start, but nothing right either:** without the patch G6 refuses a real sign-off.

## 5. What patch 0005 has to say

`experiments/D53_g6_s1_tools/patches/0005_g4_signoff_words_p303.patch` on `g6-robot-update` (`7286c08a`, not applied). `FACT`: its row is the row of section 1, letter by letter, so **its words need no change**. It applies without a conflict to `2bc50e9b` and changes 9 files: the two patterns, one dry run, one helper and five test files.

`FACT`, six of G6's test files that ask about the row, run in a clone with MuJoCo and the planner blocked: without the patch 208 passed, with it 207 passed and **1 failed**: `test_d53_review_since_c171a31d.py::test_the_agreed_row_passes_and_no_single_character_can_be_dropped_or_changed`. It takes the row of 2026-12-24 from commit `acacdb5f` and asks that it is accepted. (78 further cases of that file and 2 of another were skipped in both runs; `test_d53_whole_path.py`, which the patch also changes, was not run.)

`PROPOSAL`, what has to be added to the patch:

1. That test takes the row from `SIGNOFF_ROW_R4.md` at the commit that the user has agreed to, instead of `acacdb5f`, and asks once that the old row is now refused.
2. The comments in `g4_freeze.py` (line 45), `s1_compile.sh` (line 126) and `test_d53_registered_list.py` (line 370) name `FREEZE_COMMIT_EDITS.md`, section 2.10, `ad2f1dd7` as the source of the words. They should name this page, section 5.7 of the registration and P-303 (1).

Order: (1) the user agrees to this page; (2) a line in `FREEZE_COMMIT_EDITS.md` points here (the file is not frozen, but it belongs to the freeze package, so the user is asked); (3) the patch with the two additions is applied on `g6-robot-update`; (4) only then, and only after a pass and the user's yes, the row is written.
