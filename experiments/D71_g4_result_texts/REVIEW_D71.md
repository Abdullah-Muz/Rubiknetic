# Independent reading of D71: the texts and the number program for the scored G4 result

2027-01-01. Read: `5e9814cb` on `g4-result-texts`. The reader did not write the package. Compared with the registration (`caa08d32`, short **REG**), `WORDS_FOR_THE_USER_R4.md`, `verdict.py`, `criteria.py`, `tools/verify_g4.py`, `fault_smoke_d3/reading.py` and rows P-227, P-233, P-242, P-271, P-275, P-282, P-285, P-287, P-294, P-295, P-300, P-303, P-307, P-310 to P-312. **RN** = `report_numbers.py`, **TPL** = `RESULT_REPORT_TEMPLATES.md`, **ROW** = `SIGNOFF_ROW_R4.md`. RAN = tried with made-up runs in the package's own test frame (MuJoCo blocked); READ = read only. No simulation, no planner. Nothing of the package was changed.

## Verdict

**Not ready for the user's yes; M1 to M10 should be repaired first.** No case was found in which a run that did not pass is called passed. The sign-off row is right, letter by letter. But three final results get no report at all, one final pass can be called "not passed", and a lost tour, a required cause analysis and missing sources can read "none" or not appear.

## 1. Must be changed

| | Severity | Where | Finding | Smallest repair |
|---|---|---|---|---|
| **M1** | high, RAN | RN:206-208 | **A program error in a TF5 tour leaves no report.** Such a tour is a failing record (REG 5.6, rule 2 of P-300) and has no recording. The verdict was a final NOT PASSED; RN refused with exit 2 ("source missing: recording") | for a record with `harness_exception` say "no recording, broken off by an error" and go on. Refuse only if the record names a recording that is not there |
| **M2** | high, RAN | RN:238-245, 61-68, TPL:11 | **An INVALID run gets no report when its cause is a damaged record.** A changed record and an unreadable record both gave a final INVALID; RN refused with exit 4, without a letter. The same by reading: no manifest, another trial list. Exactly the causes of REG 5.6 are refused; only a foreign file and a repeat that differs reached D | if the verdict is a final INVALID: print letter D, `PROBLEMS` and what can still be read, and call the numbers "not given" |
| **M3** | high, RAN | TPL A and fixed block; RN has no such value | **"RCA REQUIRED" is never mentioned.** REG 5.3: if a cube drifts more than 0.10 mm after a carry, a cause analysis must be reported "with the result before any G4 claim". With that entry in a PASS verdict the printout was the same to the letter, and the letter was A | new value from `carries (reported, N-R3-2 A)`: `rca_required`, `not_computable`, largest slide; one line in the fixed block; in A: no title before the analysis is there |
| **M4** | high, RAN | RN:332, TPL:59 | **"Tours lost in flight: none" although one was lost.** `rule6.lost` names only tours that have a record by now. After a crash in flight (E1) and after six starts that all lost the same tour (E2) the line read "none". `MISSING_TOURS` names it in E1 and E2, but the fixed block then contradicts it | add: "lost and without a record: ..." from the starts without a good end and the tours without a record; never "none" while both exist |
| **M5** | high, RAN | RN:353-354 | **A scored run that the user has allowed after an unclear D-3 can never be reported.** P-303 (1): if a planned-fault tour has no clear result, the user is asked; the user may say yes. RN refuses every word but ALL FIVE PASSED ("to be settled with the user first") and has no way to say that it is settled | an argument with the number of the user's row; the report prints word and row. Without it refuse as now |
| **M6** | high, RAN | RN:161, TPL:110-119 | **Letter C hides tours that both judges fail.** Both failed tour s2 and differed only in the reason. The report says "its two judges disagree", names the tours that pass and "no common number"; that a tour failed at both is not said | in C: "Failed at both judges: ...", "failed at one only: ...", "same word, other reason: ...", and in the title, if there are any, "and tours failed at both" |
| **M7** | high, RAN | RN:323-339 | **Missing sources read as "none".** With `rule6`, `selfcheck`, `set_aside` and `plans` taken out of a scored verdict (an older verdict program would write it so), RN ended with 0, letter A: interruptions none, lost none, repeats none, exceptions none, "0 of 3 draws". This is the one place where a plausible value is printed without a source | in scored mode refuse with 2 if one of these fields, `status_by_the_records`, `second_judge` or `carries ...` is missing |
| **M8** | medium, RAN | RN:262-272 | **A final PASS can be called "not passed".** The verdict had asked the second judge, who agreed; the saved printout was another one. RN wrote letter C while `VERDICT = PASS, final`. The check for such a contradiction (line 271) is skipped exactly when the two differ. REG 5.6: the first final verdict is the one of record | if the verdict's own question found no difference and the saved printout does: exit 4, contradiction, no letter |
| **M9** | medium, READ | TPL:33-42 | **Two limits that REG wants "with any result" are missing:** faults come early in the tour only (REG section 4, D7; section 12 item 6), and the run shares computer and memory with other programs (REG 7.3, "stated with any result"). A pointer to section 12 is not a statement | one line each in item 2 |
| **M10** | medium, READ | TPL:52 | **Item 7 names a "true gain" that the source denies.** "It is not the true gain: against the robot of rounds 2 and 3 it was about 23 %" reads as if 23 % were the true one. P-275 (3) and REG 12 item 19: **neither** number is | "Against the robot of rounds 2 and 3 it was about 23 % ... Neither number is the true gain." |

## 2. Should be changed

| | Severity | Where | Finding | Smallest repair |
|---|---|---|---|---|
| S1 | medium, RAN | TPL:145-147 | E1 does not give the causes of an INVALID. REG 7.3: an end by our own program comes before INVALID, "whose causes stay listed". Tried: crash and a repeat that differs: E1, and `PROBLEMS` is printed but has no place | add `{{PROBLEMS}}` to E1 |
| S2 | medium, RAN | RN:143 | The error itself is not named. The first 120 characters of a traceback are its heading and a file path; the value also breaks over two lines. `ValueError: our own program` did not appear | last line of the traceback, on one line |
| S3 | medium, RAN | RN:329 | A start that waited for memory in vain is no "interruption": starts "2 of at most 6", interruptions "none". REG 7.3 calls it an interruption that uses a start | name every start that did not end with exit 0, with its class |
| S4 | medium, RAN | RN:173, 286-320 | While the run goes on (letter N) RN prints every count, failed tour and twist. TPL forbids writing them, but whoever runs it has then seen them, and REG 7.3 wants the cause of an interruption written down without any result of a tour read | at N print only letter, what is open, starts, hours |
| S5 | medium, READ | TPL:54 | Item 8 is right but kinder than its source (REG section 6). Left out: counting gave about **1 in 4** before round 4; the ranges (2 in 3: 0.34 to 0.97; 3 in 4: 0 to 74 % for at least one such turn); the known failed tour is counted in the first two; "1 in 2" includes round 4 | one sentence with the ranges and the 1 in 4 |
| S6 | medium, READ | TPL:46 | Item 4 is milder than REG section 0, item 12. Left out: the borders of an earlier test (straight cube) were set by that chance, too; joint limits of arm B were counted besides; the user was told of it only on 2027-01-01 | add the first and the last |
| S7 | medium, RAN | RN:87-95 | The second judge's printout is not tied to the run. One that names another folder and another commit was accepted (same tour names, all passed) | compare its lines "results:" and "manifest commit" with the run |
| S8 | medium, READ | RN:277, TPL:66 | REG 5.6: the report lists every kept verdict "with its status, **inputs and flags**". Only name, word and final are printed | add `run_stopped`, `failed_by_rule` and the open inputs |
| S9 | medium, RAN | RN:249-251 | Two final verdicts with different words: REG 5.6 says both are **reported** and the result is INVALID pending review. RN gives "no report" and no letter | print letter D with both verdicts and "to be reviewed" |
| S10 | low, READ | RN:316 | Second looks of the drop check are "counted and reported" (REG 5.3). `RELEASES` is printed, no template uses it; the same for `TURNS_FLOWN` and `J2_PLANNED` | one line after the drop check in the fixed block |
| S11 | low, READ | TPL:25, 133, 147 | If the judges differ in D, E1 or E2, RN leaves out `CLEAN_GOOD`, `FAULT_GOOD` and `FAILED_TOURS`, which these templates need; for D the block of C is not foreseen | say what stands there then; name D in line 25 |
| S12 | low, READ | ROW:30 | The record row says PASS "with the scope of row P-NNN". REG 5.7: every pass statement in one line carries the phrase itself | write the phrase out, then try G6's three readers again |
| S13 | low, READ | ROW | REG 5.7 also names the sign-off line of `docs/VALIDATION_PLAN.md`, README and status files. The package has no text for them | one prepared line each |
| S14 | low, RAN | RN:172 | An empty D-3 reading gave "ALL FIVE PASSED, 0 of 5 passed". Nothing ties the reading to the freeze commit or to the five seeds | refuse unless there are five tours and the count fits the word |
| S15 | low, READ | RN:187 | `WRIST_FLOWN` counts a turn that rule R2 stopped with its whole way back, although the roll was frozen halfway. At most the two TF4 tours; too high, not too low | leave out turns with `R2.fired` and say how many |
| S16 | low, READ | TPL:62 | "six ... after practice results": REG says "after results". One of the six (P-295) followed D45, no practice round | "after results" |
| S17 | low, READ | TPL:25 | "Sections 5.6 and 7.3 decide" is true for E1 before D. That E2 goes before C and B is the package's own choice | say so |
| S18 | low, RAN | RN:232 | A repeat made after the verdict that was not identical is not noticed until the verdict program runs again | compare the number of repeats in the folder with the verdict |

## 3. The four questions

**1. Numbers and sentences.** Every number of the fixed block was compared. Right: 120 and 116 degrees, 6 of 153 carries in 5 tours, 565 and 180 degrees per second (commanded), 32 and 88 turns, 5 of 5 drops and the watch, 2.12 degrees, 2 of 6, 7 of 10, 10 of 10, 10 of 10, 38 %, 21 %, 3 to 64 %, 23 %, 12 %, 3 of 5, edges 5 and 6 and carry 8, 45 %, eleven and six. Too kind: items 4, 7, 8 (S6, M10, S5). Harsher than the source: none worth changing (S15, S16). The quotations of P-300, rule 5, the pass sentence and the title phrase are word for word.

**2. Outcomes and order.** E1 before D is right and RAN. Every letter was reached with made-up data, by the package's tests or by mine. **Not covered:** INVALID by damaged records (M2), final verdicts that contradict each other (S9), a scored run after an unclear D-3 (M5). Wrong letter: M8; an honest but hiding letter: M6.

**3. Plausible numbers without a source.** Yes, in M7; in a smaller way in S7, S14 and S18. By reading: a record without `peak_rss_mb` or `wall_s` would count as 0. Everything else that was missing or changed was refused.

**4. The sign-off row.** The phrase is letter by letter that of part 1 of the page approved in P-303 (1); the page at `03c9b9f2` has the checksum `35510f47...` that P-303 names. The row is that of 2026-12-24 with only this phrase exchanged, and its phrase is that of G6's patch 0005. What is missing around it: S12, S13.

## 4. Tried and found right

- The package's own 44 tests pass (28 s, MuJoCo blocked).
- A second judge who says INVALID while all tours agree: C. Six starts used up: E2, "six starts used". A program error in a clean tour: B, counted as failed (2 of 3). A foreign file: D. A crash with a repeat that differs: E1.
- A lost tour that has a record by now is named with its repeat (package's test). Replaced draws are counted with their reasons; of repeats that broke off only the number is given (READ).
- Made-up data and practice rounds are never called "SCORED RUN".
- A failed tour always lowers `CLEAN_GOOD` or `FAULT_GOOD`; both count against the full numbers of the list.
- No sentence that REG 5.7 forbids stands in the page.

## 5. Not checked

G6's three readers were not run again; the words of patch 0005 were only compared. The real second judge was not started on a made-up scored run, so its printout there is the package's imitation (that of round 4 is real). TF1 to TF4 tours were not tried one by one. The 23 made-up cases behind "RAN" are described above and are not part of the package; each repair needs its own test.
