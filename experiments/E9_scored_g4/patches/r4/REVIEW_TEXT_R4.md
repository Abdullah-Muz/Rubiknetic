# Second reading of the filled pre-registration text (round 4)

2026-12-30. Read: `3ef29b93` (`g4-freeze-text-r4`), against `main` `a2016a36` and row P-300. The reader is an AI assistant, not a person. Nothing was simulated, planned or changed. The patches `Y7` to `Y10` were read only where the text speaks of them.
**T** = `PREREG_TEXT_R4_DRAFT.md`, **W** = `WORDS_FOR_THE_USER_R4.md`, "l." = line. RAN = run by me in a trial state of my own (`apply_r4.sh` with every yes: `EVERY STEP FITS`, 97 paths, checksum `a28ef8a6...`); READ = read only.

## Word

**Must change first:** A1 to A8 in the text, and the list in part B on the user's page. Everything else can follow.
The filled numbers are right. What is missing are unfavourable facts that the project already knows, and a few rules that work differently from what the user has read.

## A. Must change first

**A1. The text does not say that a tour with aiming failed by exactly the quantity that aiming is for.** T l. 1743 (§12 item 19), l. 318 (§0 item 19), l. 1706 (§12 item 7), W l. 26.
- Source: P-271. "**9 of 10** whole tours would have passed G4's own rules. The tenth, 887114, failed by 5.2 core rotation"; its half turn t16 was **2.12 degrees with the angle**, limit 2.0.
- The text gives only the favourable half of that sentence: "no half turn was brought from above the limit to below it". It names 1.817, 1.751 and 1.776 as the largest one-layer twists and calls 1.776 "the thinnest judged margin of all".
- Also left out of P-271: more twist in 9 of 27 half turns; without the three largest the gain is 0.22 instead of 0.38.
- Wanted: "One of these ten tours failed: 2.12 degrees with the angle." With it: 1 of the 54 half turns flown with aiming in new tours was above the limit (27 in step 3, 27 in PR4), and the 20 clean tours will have about as many. `INFERENCE`: such a twist somewhere in the scored run is therefore no rare event; the range is very wide, and step 3's tours were picked for half turns.

**A2. Eleven limitations found after round 3 have not reached this text, and nothing says why.** T §12.
- Source: `docs/G4_LIMITS_FOUND_AFTER_PR3.md` and the draft patch `experiments/G7_techreport_checks/drafts/RW9_prereg_limits_19_to_29.patch`, both only on the branch `g7-stranger-test`; read by a second reader (`docs/REVIEW_G4_LIMITS_2026-12-24.md`, `g4-decision-audit`). Neither the fill list nor the order of the patches names them. No row of the log drops them.
- Missing altogether:
  - joint ranges wider than the maker's data sheet. P-223 says of this "what follows from that is not decided". RAN for PR4: 2 of 47 carries, in 2 of 10 tours, go above 116 degrees at arm A's joint 2, up to 120.0;
  - arm B's wrist turns back faster than the real one can;
  - commands by joint torque, which the real arm does not take (P-134);
  - one measuring program for both judges (A3);
  - sinking of the pads, recorded but not judged;
  - what the records cannot show (short force peaks, the first seconds);
  - the start sequence, which no gate has tested;
  - repeats shown on one computer only.
- Partly there: false stops of the drop check, tested length, assumed force noise.
- Wanted: take them in with today's numbers, or a row in which the user leaves them out. **The joint ranges need his word**, because P-223 left them open.

**A3. "Two judges" promises more than it is.** T l. 625, l. 852, l. 1150; W l. 144.
- Both programs read the same stored values for turn angle, drift, twist, slip and penetration, measured once during the run (`criteria.py` `turn_criteria`, `verify_g4.py` `check_turns`; READ). Their agreement does not test the measurement.
- "Recomputes every criterion from raw values" is too strong. After rule 4 this matters more, because the user now relies on two judges. One sentence is needed in §5.6 and on W.

**A4. Shortage of memory while a tour is being loaded ends the test as not passed.** T l. 985, l. 1069; W l. 159.
- RAN: a start log with "OSError: model load failed 3 times: [Errno 12] Cannot allocate memory" gives "inside" in `verdict.py`, so NOT PASSED, final. `run_scored.sh` refuses the resume as well (READ).
- It has happened: in a G2 pilot three trials hit this error before their first step, because of other processes on the laptop (P-132).
- The user read: "An interruption from outside, such as ... low memory, is always resumed."
- The text also contradicts itself: l. 985 calls it "an interruption, never a failing record", l. 1069 never lets it be resumed.
- Wanted: with errno 12, or with little free memory in the recorder's file, it is judged like any other end.

**A5. Closing the window or pressing Ctrl-C twice ends the test as not passed.** T l. 1070; W l. 161.
- That is written there, but P-300 speaks of "a second interruption **without a provable cause**". Someone who closes the window himself knows the cause. The user would not expect this (part B).

**A6. The verdict program prints "PASS", final, without asking the second judge.** T l. 837, l. 841, l. 852.
- READ: `verdict.py` does not know `verify_g4.py`. Rule 4 is text only (`TEXTS.md`, `Y3c`).
- §5.6 says three things side by side: l. 817 "`criteria.py` is the only verdict path", l. 837 "PASS: every scored trial passes", l. 852 "PASS only if both say so". It gives no word for the other case, only "not PASS".
- Wanted: l. 837 "... and the second judge agrees (below)"; the word NOT PASSED for a disagreement; a sentence that the printed verdict is one of two readings and that nobody reports it alone.

**A7. The table of commits calls a loosening a tightening.** T l. 208, `frozen_commits.py` l. 28.
- `2a50f194` is entered as "no ... more reasons to fail". It also does the opposite: a TF3 or TF4 tour whose faulted turn arrives as asked, but outside the limits, failed at the second judge before and passes now. RAN on 2026-12-30 on made-up records, old against new.
- Since rule 4 the second judge's word is needed for a PASS. So this is a "YES", though a small and unlikely one, and an eleventh point for the list.

**A8. Two statements about the re-run tool are false.** T l. 1113 and l. 1120.
- The text: "`run.py` **and `selfcheck.py`** set `OMP_NUM_THREADS` ... to 1" and both "refuse to run when `sys.flags.optimize` is set".
- READ in the trial state: `selfcheck.py` does neither. The text half admits it ("not re-read for this").
- It matters: a repeat that is not bit-identical makes the run INVALID. Repair the tool or the sentence; the tool is better, before the freeze.

## B. What must change on the user's page (W), because he reads it first

1. **A1:** one of the ten aiming tours failed, with 2.12 degrees. Part 3 leaves it out.
2. **Add to "What your words did not say" (l. 110):**
   - Ctrl-C, a closed window or a kill by hand counts as "cause not shown". The second one ends the test (A5).
   - Three failed attempts to load a tour end the test, today also when memory was short (A4).
   - Neither judge may be repaired. If one is shown to be wrong, the result stays "not passed" and a new decision is needed. This stands in the quotation under Rule 4, but not in the list.
   - "Within the same 5 % limit" means **at most one** replaced tour among the 30; with two, nothing is frozen (T l. 495).
   - A start that waits six hours for memory in vain uses up one of the six (T l. 1033).
3. **Say plainly:** the two judges read the same stored measurements (A3).
4. **The new limitations** of A2, above all the joint ranges, which need his answer.
5. **A sentence on the chances.** The page names no probability. For round 4 he was told "about 8 of 10 by the best estimate, 1 of 2 by count" (P-281). For the scored run T l. 905 has figures for round 3's robot only. He should read that they exist, and that a NOT PASSED is the result (P-188 D-6).
6. Part 4: "**ten**" becomes eleven (A7). Point 9 of the second list (versions and shapes are checked) has no row of its own; the page should say that it is new.
7. Part 6 and part 5: of the ten dropped cubes, the time could not be worked out for four (C5).

Otherwise the page is honest. Its passages are word for word those of the text (RAN: `make_prereg_text.py check`, exit 0), and its six points on rule 6 are right.

## C. Smaller points in the text

| # | Place in T | Finding | Source |
|---|---|---|---|
| C1 | l. 1660 (§11 item 28) | "no E_z drop is recorded" contradicts l. 316 and l. 1677, which call 28143 an E_z early release | the text itself |
| C2 | l. 512 (§3.4) | "before the search is run": the search **was** run once on the scored block, by mistake; output not used | P-226, to be disclosed |
| C3 | l. 317 | s28151 failed by its drift, too: 1.391 degrees, limit 1.0 | P-207; RAN |
| C4 | l. 1706 | handoff: "0.330 mm in D10" is not the largest; PR2 had 0.343. The rotation is missing: 0.731 of 2 degrees in PR4. Slip over one holding stretch: PR3 had 3.328 mm, more than PR4's 3.119 | RAN |
| C5 | l. 316 | "none too late": for 4 of the 10 drops the time was unknown under the rule then in force | `RESULT_STAGE0_2026-12-30.md`, table |
| C6 | l. 1731 | the wait for memory "if it waits, in the pilot of record": it did not wait. In none of the 30 tours of rounds 2 to 4; so it has never acted in a real run | RAN, `mem_wait` null in all |
| C7 | l. 386 | "41 shape and table files that git does not see": 6 of them are in the repository | RAN, `git ls-files` |
| C8 | l. 1069 | "any but `MemoryError`, `OSError`": the program goes by the bare name. `PermissionError`, `FileNotFoundError` and `BrokenPipeError` are kinds of `OSError`, but count as "inside"; so does numpy's own memory error | RAN |
| C9 | l. 841, l. 1179 | "final only with no pending input" and "PROVISIONAL without the re-runs" need the exception of rule 6 ("final by itself") | l. 1069, `verdict.py` |
| C10 | l. 821, l. 829 | the compute cap still stands there as a way to stop; since rule 6 it stops nothing. The program still offers `compute_cap` | l. 887 |
| C11 | l. 1043 | "a tour lost this way is re-run, never scored as failed" needs "unless our program was above 1.5 GB" | l. 1069 |
| C12 | l. 1051 | "outside" rests on the recorder's file, but the launcher neither starts the recorder nor asks for it, and steps 13 to 16 of the procedure do not name it. Forgotten, every kill for memory becomes "not shown", and the second ends the run | READ |
| C13 | §7.3, "Launch and logs" | the launcher `run_scored.sh`, which applies rule 6, is not in the frozen list. It refuses only if it differs from HEAD. Should be said | READ |
| C14 | l. 1187, l. 1633 | "behaviour not re-read in detail", "Still so ... pending": either check them or take them out; a final text cannot carry them | the text itself |

**Hard list, sorting.** Points 3 and 7 (INVALID or INCOMPLETE becomes NOT PASSED) do not make this run harder to pass, because neither was a pass before. They take away a second try. The heading "or can only take it away" half covers that; a clause would be clearer. The other seven are right.
**Easy list, sorting.** The ten are right and in the right place. Missing: A7.

## D. The six rules against P-300

| Rule | Text | Goes further than the words | On W? |
|---|---|---|---|
| 1 | as approved; program agrees (`scored_list.py`, own reason, counted) | tolerance 0.01 mm and 0.001 degrees; at most one draw | tolerance yes, "at most one" **no** |
| 2 | as approved; `criteria.py` agrees | nothing | - |
| 3 | as approved; `criteria.py` agrees | nothing | - |
| 4 | as approved, but see A6 | no repair of a judge | only in the quotation |
| 5 | as approved | no second flight; a new round if the robot's program changes | yes |
| 6 | mostly | six starts, 1.5 GB, repeat not identical, log of the repeats | yes |
| 6 | | failed loading, Ctrl-C and closed window, start used up by waiting | **no** |

The quotations of all six rules are word for word those of P-300.

## E. The open places

- 20 places between ⟦ and ⟧, all named, each with what is still to come. None is hidden behind other brackets. Not counted among them: seven in the code (`run.py` 3, `verdict.py` 4; the fill list and step 9 of the procedure know them), the unread points (C14) and the joint ranges (A2).
- **Limitation 18.** No row of the log records it; I searched `main` and every branch. What the author looked for is a **draft**: row **C8** in `experiments/E9_scored_g4/patches/FREEZE_COMMIT_EDITS.md`, section 2.10 (`g4-freeze-r3`, l. 434), written for V3-12 of the G6 draft. It was never entered. P-214 is only the general approval it was to rest on; P-215 does not contain it.
- C8 says itself: "recorded only; **the user has not answered on it, and the row must not say so**". So "decided under P-214" in l. 1740 should become "recorded under P-214". The row can be entered from C8 as it stands.

## F. What was checked

**Numbers, against the source (RAN unless marked): all right.**
- Round 4: 10 of 10; start times; 60 turns, 166 handoffs, 83 releases (20 over the edge), 47 carries; twist 1.776 and 1.708; 27 half turns, all aimed, mean square 0.73; two second looks, both ok after 0.30 s; handoffs 0.239 mm and 0.731 degrees; carries 1.847, 1.846, 3.119 and 0.047 mm; 108 to 128 minutes, 19.7 hours; 30.0 hours by the model; 709 MB; 0 to 31 %.
- The other rounds: twists 1.817, 1.751, 2.195, 2.155 and 2.263; memory 1138, 727 and 751 MB; D10's 8.95 hours, 24 turns, 60 handoffs; the fields of the six D10 records.
- The ledger rows of §12 item 11: every range worked out again from its counts. The counts themselves were not traced to their sources.
- Checksums of the aiming numbers, the gap programs and the frozen list; the table of commits (`frozen_commits.py`, exit 0; the judgements only read, A7).
- D45, against its result page: 20 trials, 10 drops, 5 of 5 by the watch, 45 %.
- P-300, P-207, P-223, P-256, P-271, P-275, P-278, P-281 and P-282 against the sentences that cite them.

**Programs (READ in the trial state):** interruptions, lost tours, final word and exit codes of `verdict.py`; launcher; cap, versions and cut line in `run.py`; counting of replaced draws; rules 2 and 3 in `criteria.py`.

**Not checked:**
- Numbers taken over from the older candidate (D22 to D44, G2, §3.1, §4, §8), except where named above.
- "7 of 208 releases", "up to 0.95 mm and 1.7 mm" and "up to 2.9 s": found only in texts, not worked out from records.
- The quality of `Y7` to `Y10` and their tests.
- Whether the eleven limitations of A2 are right in every detail; only the joint ranges were counted again, for PR4.
- Line references inside the text to older code versions.

**Must change first: A1 to A8 in the text, part B on the user's page.**
