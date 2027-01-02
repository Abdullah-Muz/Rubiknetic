# Independent reading of the repairs of D71

2027-01-01. Read: `f52878f0..094010ac` (`g4-result-texts-review`), by an AI assistant who wrote neither the package nor the repair (but the change of the D-3 kit that question 4 is about). Compared with the registration at `caa08d32` (**REG**), `verdict.py`, `criteria.py`, P-271, P-275, P-285, P-300, P-303, P-312 and the kit at `b657c4ae` (`g4-before-d3`, not on `main`). No tour has flown, nothing was simulated, no frozen file was touched. RAN = tried with made-up runs, MuJoCo blocked; READ = read only.

**In short: with the changes of section 2 the page can be shown to the user. Without them it could not:** R1 and R5 let a report say more, or less hard things, than the sources allow. The changes of section 2 are mine, so somebody else has to look at them once.

## 1. M1 to M10

| | Closed? | |
|---|---|---|
| M1, M2, M4, M6, M8, M9, M10 | yes (RAN, READ) | M2 with one gap outside "final": R4 |
| M3 | yes; one sentence was too kind: R3 | |
| **M5** | **no: R1** | |
| M7 | yes; two fields that the program now also reads (`integrity`, `selfcheck.nonidentical` and `folder_problems`) were added to the list | |

## 2. Found, and repaired here (each with a test that fails on `094010ac`; `test_second_review.py`)

| | Weight | Finding | Now |
|---|---|---|---|
| **R1** | **high, RAN** | **`--d3-row` took ten rows that exist today as the user's yes to the scored run after an unclear D-3**, among them P-300, P-303, P-311 and P-312, which say that it is NOT approved. Asked was only: "approved" in the last field, and both names somewhere. The coming start row of D-3 ("NOT covered: ... the scored run") would have been taken, too | the bold words at the beginning of the row must say that the scored run (or test) "may start" or "may be started". A test asks the real log |
| R2 | medium, RAN | A start of D-3 that our own program broke off, and whose tour then passed, was not told: the kit now writes it (`starts_that_broke_off`, `breaks`), RN did not read it | new value `D3_BREAKS`, in item 10 of the fixed block. An older reading says "not given", never "none" |
| R3 | medium, RAN | If a slide could not be worked out, the line ended "so no cause analysis is required". That is not known | "whether a cause analysis is required is NOT KNOWN for ...", and item 12 says it |
| R4 | medium, RAN | A damaged record before the repeats are made: INVALID, never final, because the repeat of a damaged record is refused. Letter N named only the missing repeats; `REPAIRS_D71.md`, open point 3, says the cause stands there, but it did not | the cause stands first under "still open"; it names no outcome of a tour |
| **R5** | **high, RAN** | Final verdicts with other inputs, see section 3, third choice | |
| R6 | low | C, D, E1 and E2 did not give the largest memory (P-303 (4), REG 7.3: it is reported), the hours, first start and last record (REG 6: "with the result") | the line "The run" in each |
| R7 | low | Item 5: "the check passed 5 of 5 such drops" can be read as praise. Item 7 left out that the aiming test was passed only just (0.043, allowed 0.05; REG 12, item 19). B said "both judges agree on not given" when the second judge gave no word | words changed |

Two expectations in the repairer's tests were changed for this: S9 (a PASS and then an end by rule 6 is E1, not D) and the sentence of R3.

## 3. The three choices

1. **Letter AW: right.** REG 5.3 asks for the analysis "with the result before any G4 claim", and a pass is a claim. The text hides nothing: it says that every tour was good and why nothing is claimed. The word of the verdict stays. In B, C, D and E the missing analysis is named in item 12; nothing is claimed there.
2. **Letter A although a slide could not be worked out: acceptable, with R3.** REG does not speak of it, and `verdict.py` names it beside the result without holding anything back. Mostly it means that there was no time between the end of the carry and arm B's touch, so nothing could slide. **It is weaker if a whole recording could not be used;** then somebody should look at that recording by hand before report A goes out. The user should know of this choice.
3. **Letter D for two final verdicts with different inputs: not as it was.** REG 5.6 makes the **first** final verdict the one of record and says INVALID only for the same inputs. With D for every pair, a later verdict (a foreign file in the folder is enough, RAN) turned "not passed" into "it says nothing about whether the robot passes". That is kinder than the source. Now: same inputs: D. Other inputs: a "not passed" that came first stays; an end by rule 6 counts even if it came later, also over a PASS (REG 7.3); otherwise D, and always D if a repeat was not identical (P-303 (1)), unless rule 6 had ended the run. **REG has no sentence for other inputs, so this is a choice of the page; it says so, and the user approves it with the page.**

## 4. The page for the user

- **Word for word (RAN):** the pass sentence (P-282) is in the page, in the approved page and in the log; the title phrase (P-303) in page and approved page; the approved page still has the checksum `35510f47...`. The sign-off row is the same in `c04f4087`, `5e9814cb`, `f52878f0` and `094010ac`, and here.
- **Numbers:** items 3, 4, 6, 7 and 8 compared again with REG section 0 item 12, section 6, section 12 items 19, 22 and 23, P-271, P-275 and P-285: right. Kinder than the source: only R7.
- **For a reader without our history:** the letters, titles and quoted rules can be understood. What stays hard: "c1", "PR2", "PR3" and "D10" in the approved words (not to be changed), and the row numbers.

## 5. The D-3 reading

`RAN` with the kit's own `reading()` at `b657c4ae` (five passed with a break of our own, one failed, one broken off): every field is found, tours are recognised as `s28135` and so on, letters right. With the kit as it is on `main` now it works, too; then `D3_BREAKS` says what that reading lacks. Question 8 of the kit (may such a break stand under `ALL FIVE PASSED`?) is open; if the user decides that he wants to be asked, `D3_ROW` ("not needed, all five passed") has to follow.

## 6. Tests

`094010ac`: 132 passed. Here: **160 passed**, none skipped (own Linux clone with the files the tests need, MuJoCo blocked; clone deleted). The new file on the old program: 22 of 25 fail; the other 3 were right before.

## 7. Not checked

G6's three readers (the row is unchanged); a real scored record (none exists); the real second judge beyond the package's own tests. The list of numbers in the last table of the page was not compared field by field again.
