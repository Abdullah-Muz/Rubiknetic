# Repairs of D71 after the reading (`REVIEW_D71.md`)

2027-01-01, by the reader of that review, **so nobody else has read this yet**; the author of D71 reads it next. No scored or planned-fault tour has flown. No frozen file was changed: the program adapts to `verdict.py`, `criteria.py`, `verify_g4.py` and `reading.py` as they are. The approved passages (P-282, P-303) and the sign-off row are letter by letter as before (tests). RN = `report_numbers.py`, TPL = `RESULT_REPORT_TEMPLATES.md`, ROW = `SIGNOFF_ROW_R4.md`; tests in `test_review_cases.py`, named by point.

**Two rules now hold everywhere:** every final verdict gets exactly one report, and a missing source is named, never "none" and never 0.

## Must be changed: all ten done

| | What changed | Test |
|---|---|---|
| M1 | A tour that broke off by a program error has no recording; RN says so and goes on. A recording that the record names must still be there. What such a tour flew is "not known" in the lines on joint 2 and the wrist, no longer 0 | `test_M1_*` (2) |
| M2 | If the verdict is INVALID by the records, damaged, missing or foreign sources are no refusal any more. Letter D (or E1), `PROBLEMS`, and each value from the records names what could not be used. Also without a usable printout of the second judge | `test_M2_*`: ten kinds of damage, and two more |
| M3 | New value `CAUSE_ANALYSIS` (item 12 of the fixed block) and **new letter AW**: every tour passed, but the analysis is missing. Its title and text claim nothing. With `--analysis FILE`, which must name the tours, the letter is A | `test_M3_*` (3) |
| M4 | `LOST_TOURS` also names a lost tour that has no record, with the starts that lost it | `test_M4_*` (3) |
| M5 | `--d3-row P-NNN`: the row with which the user allowed the scored run after an unclear D-3. It must exist once, be approved, and name both. Word and row stand in item 10. Without it RN refuses as before | `test_M5_*` (3 words) |
| M6 | Letter C says in title and text which tours failed at both judges, which at one only, and which only for another reason | `test_M6_*` (2) |
| M7 | In scored mode every field that `verdict.py` always writes must be there, or RN stops with exit 2 and names it. Memory, hours and waits name the records that lack them | `test_M7_*`: each of 29 fields, and one more |
| M8 | If the saved printout of the second judge says something else than the verdict heard, RN stops with exit 4 and asks for a new printout. No letter | `test_M8_*` (3) |
| M9 | Item 2: planned faults come early in a tour; the computer was shared | `test_M9_M10_S5_S6_*` |
| M10 | Item 7: "Neither number is the true gain" | the same |

## Should be changed: all eighteen done, three with a limit

| | What changed |
|---|---|
| S1 | E1 lists what would have made the test invalid besides |
| S2 | The error itself is named (last line), on one line; also among the stops of clean tours |
| S3 | `INTERRUPTIONS` names every start that did not end with exit 0, also one that waited for memory in vain |
| S4 | Without a final verdict only the letter N, what is open, starts and hours. A test compares a run with a failed tour and one without: the same text. The verdict's own word is not printed, because "NOT PASSED, not final" gives an outcome away |
| S5, S6 | Items 8 and 4 say what the registration says: 1 in 4 before round 4, the ranges, the known failed tour; the test with the straight cube, and when the user was told |
| S7 | Commit, number of tours, records and starts in the second judge's printout must be those of the run. **Limit:** not the folder, because a clone has another one |
| S8 | `VERDICT_FILES` gives for each verdict what was stated and how many inputs were open |
| S9 | Two final verdicts with different words: letter D, "to be reviewed", both named. RN does this also if they were asked with different inputs; the registration says it for equal inputs only. To be confirmed by the author |
| S10 | Releases and second looks stand in item 5 |
| S11 | If the judges differ in D, E1 or E2, the counts read "not given: the judges differ" |
| S12 | The record row writes the phrase out. Asked again: G6's three readers accept both rows with patch 0005 and refuse them without it, as before |
| S13 | ROW, section 2a: lines for `docs/VALIDATION_PLAN.md`, README and status files |
| S14 | A D-3 reading must be of the five seeds with their faults, and its word must fit its count. **Limit:** it cannot be tied to the freeze commit, because `reading.py` does not write one |
| S15 | Turns that the robot stopped are left out of `WRIST_FLOWN` and counted beside it |
| S16, S17 | Words of item 9 and of the order of letters |
| S18 | Repeats made after the verdict are named; if one is not identical, the verdict program must run again. **Limit:** in D and E1 it is only named, because the word would stay the same |

## Tests

| | |
|---|---|
| before | 44 passed |
| after | 132 passed, none skipped: 43 of the author's file and 89 new |
| the new ones against the old program | 76 of 89 fail. The other 13: twelve look at the pages and fail on the old pages; one (M8, another exit code) was right before |

Changed in the author's tests: the made-up printout has the line with commit and counts; "only the saved printout differs" is no longer C but a contradiction (M8); two final words are D (S9); letter AW. The **real second judge** (`tools/verify_g4.py`, own process, without its git checks, because a made-up run is in no repository) read four made-up runs: passed, one tour failed, stopped, damaged. Letters A, B, E2, D.

## What is still open

1. A reader who did not write this.
2. AW is not named in the registration. It follows from section 5.3 ("reported with the result before any G4 claim"). If a slide could not be worked out at all, the report says so and the letter stays A; section 5.3 does not speak of that case.
3. A verdict that is INVALID but not final (for example an unreadable manifest) is letter N, with the cause under "still open". `verdict.py` never makes it final.
4. `LOST_TOURS` without a record rests on the rule that one tour flies at a time, in list order (registration, 7.3).
5. TF1 to TF4 tours were not tried one by one.
