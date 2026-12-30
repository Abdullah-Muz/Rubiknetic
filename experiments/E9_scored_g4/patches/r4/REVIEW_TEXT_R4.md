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

---

# Second section: closing look at `0a09f9af`

2026-12-30. Same reader, same limits (AI assistant; nothing simulated, planned or changed). `Y7` to `Y11` were not read here. T and W as above, line numbers of `0a09f9af`.
RAN in a new trial state (`main` `c4e6cc49` + `0a09f9af`): `EVERY STEP FITS`, 97 paths, checksum `a28ef8a6...`; `make_prereg_text.py check` exit 0; `test_prereg_text.py` passes.

## Word

**Must change first: M1 to M6, all with the exact words below.** No number is wrong and no rule has to change. Once they are in as written, the page may be shown to the user and the branch merged as preparation, without another round. S1 to S7 are small; take them in the same step.
Every old passage below occurs exactly once in its file (RAN). The files are made by `make_prereg_text.py`, so the change belongs there; the three new open places have to go into its list of open places as well.

## 1. The first review: closed?

| Point | State |
|---|---|
| A1 failed tour | closed, and first on the page. "Known to fail", not "failed once": right, since P-285 flew it again |
| A2 limitations | closed; see 2 and M2 |
| A3 same measurements | closed (T §5, §5.6, §7.5, §12 item 25; W) |
| A4 failed loading for lack of memory | closed in the text ("can be either") |
| A5 Ctrl-C, closed window | closed: told to the user in part 8, point 1 |
| A6 PASS without the second judge | closed in the text; a disagreement now has a word (NOT PASSED) |
| A7 commit `2a50f194` | closed. The extension is right: only the second judge was loosened, `criteria.py` accepted such a turn before as well. It still counts, because both must pass |
| A8 re-run tool | closed by `Y11` (it pins the threads and refuses `python -O`; READ) |
| B1 to B7 | closed, but for B5 (M3) and half of B7 (S7) |
| C1 | closed. The extension is right: every early release tried in D45 was an E_z release (`trials_proposed.json`, `DESIGN.md` section 1) |
| C2 to C9, C11 to C14 | closed |
| C10 | one leftover (S1) |

Nothing was closed by softer words. The two lists are sorted honestly: the points that only take away a second try stand apart, and point 11 says that the user was not asked.

## 2. The eleven new limitations

RAN, from the plans and records of all four rounds; the joint 7 commands with the project's own method (`arm_b_last_joint.py`, `515c8236`):

| Statement | Result |
|---|---|
| joint 2 above 116 degrees in PR4: 2 of 47 carries, 2 of 10 tours, draws 528179 and 528180, 120.0 | right |
| all rounds: 19 of 179 carries, 12 of 36 tours | right (2, 6, 9, 2) |
| joint 4 inside the data sheet in every plan | right: smallest -1.7 degrees, limit -6; joint 6 stays inside, too |
| wrist: 34 of 60 turns in PR4 (22 by 180, 7 by 270, 5 by 360 degrees), 29 of 60 in PR3; 283, 424, 565 degrees per second | right |
| end stop: 2.9 degrees in PR4, 2.2 the closest before | right (2.88; 2.24 in PR2) |
| pads sink in by up to 2.009 mm | right (s28181) |
| 33 operations, 20 handoffs at most | right |
| 23 % (0 to 53 %), 59 of 82 releases | as in P-227 and the limits page; not worked out again |

**P-17, P-96, P-97.** Told correctly in substance. P-17 approved the narrower ranges *if* the arms are 1305+; P-96 (3) set 1305+; P-97 (4) accepted the list that keeps R2-15 (joint ranges) **and** R2-17 (speed). The row P-97 gives only the number of requirements; the list is section 4 of `docs/research/G2_STEP2_GRIPPER_FINGERTIP_PROPOSAL.md` (S2). What is missing is the speed in question 2 (M2).

## 3. Must change first

### M1. Question 5 is not marked open; the text already answers it with yes.

T's row on P-210 (2) keeps only the half on controller paths and drops "only scoring, report and text may change"; the runner and the re-run tool change all the same (`E1R4`, `FC4A`, `Y9`, `Y10`, `Y11`). RAN: neither is on the controller list, and no file on that list differs from round 4's launch commit.

**M1a**, T l. 1462

Old:

```text
read for PR4: any change of a controller path voids PR4 as the round of record |
```

New:

```text
read for PR4: any change of a controller path voids PR4 as the round of record. Two programs beside the robot's own change after PR4 although they are neither scoring nor report: the runner (`run.py`) and the re-run tool (`selfcheck.py`), §0 item 12. ⟦AFTER ROUND 4: the user's word on this exception⟧ |
```

**M1b**, T l. 1269

Old:

```text
only scoring, report and documentation changes may follow without a new round; any change
```

New:

```text
only scoring, report and documentation changes may follow without a new round (two programs outside the controller list, `run.py` and `selfcheck.py`, change all the same: §9.1, row P-210 (2)); any change
```

### M2. The user is asked about one of two limits that he had approved, and the promised number stands in no rule.

The wrist speed (R2-17) was approved by the same sentence as the joint ranges (R2-15) and not built in either; P-234 names both as not covered. The page mentions the speed as a fact but does not ask. And the recommendation "with the number beside every result" is written down nowhere: neither the pass sentence nor the list "With every statement" has it.

**M2a**, W l. 21

Old:

```text
| 2 | In 2 of round 4's 10 tours arm A's second joint goes to 120 degrees. The maker's data sheet ends at 116, his robot model at 120. Go on and say so? | yes, with the number beside every result | you had approved the narrower range (P-17, P-97) and it was never switched on. Doing it now needs new plans, a new practice round and a new freeze |
```

New:

```text
| 2 | Two limits of the maker are not kept. In 2 of round 4's 10 tours arm A's second joint goes to 120 degrees; his data sheet ends at 116, his robot description, which our model follows, at 120. And in 34 of 60 turns arm B's wrist turns back faster than his 180 degrees per second, up to 565. Go on and say so? | yes, with both numbers in every report of a result | you had approved keeping both limits (P-17, P-97) and neither was built in. A robot that keeps them could not fly these tours as they are. Doing it now needs a new practice round and a new freeze, for the joint also new plans |
```

**M2b**, T l. 860

Old:

```text
- With every statement: what the number of tours allows
```

New:

```text
- With every report of a result: in how many of the 30 scored plans arm A's joint 2 goes beyond 116 degrees, and in how many turns arm B's wrist turns back faster than 180 degrees per second (§12 items 22 and 23) ⟦JOINT RANGES AND WRIST SPEED: with the user's word⟧.
- With every statement: what the number of tours allows
```

**M2c**, T l. 1737

Old:

```text
(R2-17, kept by P-97 (4)) was not built in.
```

New:

```text
(R2-17, kept by P-97 (4)) was not built in; P-234 left it open, like the joint ranges ⟦WRIST SPEED: the user's word, together with the joint ranges⟧.
```

### M3. The chance needs the comparison with what he was told, and it is not the only reckoning.

The figures are those of the source (0.68, 0.34 to 0.97, 0.23), and the branch is right (`g4-decision-audit`, not on `main`). But the reader sees "1 of 54" one line above and "1 in 4 by counting" beside it, which rests on 1 of 27; and he remembers "8 of 10". Both can be explained in two sentences. "One reckoning is on record" is wrong: the root cause page has its own (25 % for at least one turn).

**M3a**, W l. 11

Old:

```text
- **The chance.** That no turn goes above the limit was reckoned before round 4 at about 2 in 3 (range: 1 in 3 to nearly 1), by simple counting at about 1 in 4; the failed tour is counted in it (`REVIEW_RCA_G4_2026-12-27.md`, section 2). Other faults are not, so the chance to pass is lower. One bad tour means "not passed".
```

New:

```text
- **The chance.** That no turn in the test goes above the limit was reckoned before round 4 at about 2 in 3 (likely range: 1 in 3 to nearly 1). Simple counting gave about 1 in 4 then (1 bad half turn in 27) and gives about 1 in 2 with round 4 (1 in 54). The failed tour is counted each time. **For round 4 you were told about 8 of 10, and 1 of 2 by counting.** That came from the same table (`REVIEW_RCA_G4_2026-12-27.md`, section 2), but for 16 half turns; the test has about 38, and one bad turn is enough. Other faults, such as a false stop of the drop check, are not in these numbers, so the chance to pass is lower. One bad tour means "not passed".
```

**M3b**, T l. 892

Old:

```text
One reckoning is on record, made before round 4 (`docs/REVIEW_RCA_G4_2026-12-27.md`, branch `g4-decision-audit`, `67825e1b`; table, today's angle numbers): about **2 in 3** (0.68; 10 to 90 % range 0.34 to 0.97), and by simple counting **about 1 in 4** (0.23). It counts the tour that is known to fail (887114, §12 item 19; one of its 27 half turns); without that tour
```

New:

```text
For today's robot it was reckoned twice before round 4. The root cause page has about 3 in 4 (`experiments/D66_deep_rca/RCA_G4.md`, branch `g4-deep-rca`: 25 % for at least one such turn, 95 % range 0 to 74). Its second reader has, and this text uses, about **2 in 3** (0.68; 10 to 90 % range 0.34 to 0.97; `docs/REVIEW_RCA_G4_2026-12-27.md` section 2, branch `g4-decision-audit`, `67825e1b`; today's angle numbers), and by simple counting **about 1 in 4** (0.23, from 1 of 27). It was reckoned for 38.4 half turns; the 0.82 for round 4 in the same table, told to the user as "about 8 of 10" (P-281), was for 16. It counts the turn above the limit in the tour that is known to fail (887114, §12 item 19; one of the 27 half turns used); without that tour
```

**M3c**, T l. 892

Old:

```text
Since then round 4 had 0 of 27 aimed half turns above the limit; nobody has reckoned again.
```

New:

```text
Since then round 4 had 0 of 27 aimed half turns above the limit; the curve was not fitted again. By simple counting it is now about 1 in 2 (`INFERENCE`: (53/54) to the power of 38.4 = 0.49).
```

### M4. Three things that matter stand only further down on the page.

The first sentence states a pass without the one-layer grip, although part 1 wants that phrase behind every such statement. That no fault tour was flown with today's robot stands in T (§12 item 17) and nowhere on the page. That the drop check alone missed five of five drops stands only in part 6, although P-294 wants it in every report.

**M4a**, W l. 5

Old:

```text
were good by rules written before. Arm A aims
```

New:

```text
were good by rules written before. Every grip in a handoff holds one layer only; this was narrowed after round 2 had failed. Arm A aims
```

**M4b**, W l. 13

Old:

```text
- **Some movements go beyond the maker's data sheet** (question 2), and in 34 of round 4's 60 turns arm B's wrist turns back faster than the real one can.
```

New:

```text
- **No tour with a planned fault has been flown with today's robot,** and the test needs 10 of 10. Five are flown after the freeze and before the test (part 7).
- **The drop check misses some drops.** In a test without aiming it let all five early releases of a one-layer cube pass; a second watch stopped all five (part 6).
- **The real arm could not do all of this.** Some movements go beyond the maker's data sheet, one of them in more than half of the turns (question 2), and the real arm does not take the kind of commands used here (joint torques, P-134).
```

**M4c**, W l. 26

Old:

```text
Six smaller things that you have not been told yet stand in part 8.
```

New:

```text
Two things that go further than your words of rule 5 stand in part 7, and six smaller things that you have not been told yet in part 8. If you object to one of them, say so with question 1.
```

### M5. Two objections are weaker than the strongest ones.

**M5a**, W l. 24

Old:

```text
| 5 | After round 4 two programs change, the runner (`run.py`) and the repeat program (`selfcheck.py`): they mend their own logs after a power cut and refuse other versions. They move no robot. By the letter of P-210 (2) only scoring, report and text may change without a new practice round. Accept them? | yes | it is an exception, and exceptions add up |
```

New:

```text
| 5 | After round 4 the runner (`run.py`), which starts every tour, and the repeat program (`selfcheck.py`) change: both mend their own logs after a power cut, and the runner refuses other versions than round 4's. The robot's own program does not change. By the letter of P-210 (2) only scoring, report and text may change without a new practice round. Accept them? | yes | no practice round was flown with them, and one crash of the runner would end the test as not passed (rule 6). The five planned-fault tours are its first real use |
```

**M5b**, W l. 20

Old:

```text
six of the eleven changes that make a pass more likely were decided after results had been seen |
```

New:

```text
six of the eleven changes that make a pass more likely were decided after results had been seen, and about one (part 4, point 11) you were not asked |
```

### M6. The open place for question 1 names less than the question asks.

**M6**, T l. 858

Old:

```text
were not yet shown to the user word for word (P-282); his answer and its row⟧
```

New:

```text
were not yet shown to the user word for word (P-282), nor were the two lists of §0 item 12 and what §0 item 15 adds to rule 5 (no second flight; a new practice round if the robot's program changes); his answer and its row⟧
```

## 4. Small, in the same step

**S1**, T l. 821: left over from C10

Old:

```text
(start cap, compute cap or abandonment; since rule 6 of P-300 the 120 hours stop nothing)
```

New:

```text
(start cap or abandonment; since rule 6 of P-300 the 120 hours stop nothing)
```

**S2**, T l. 1736: P-17 has a condition, and P-97 names only numbers of requirements

Old:

```text
The narrower ranges had been approved (P-17, P-97 (4)) and were never switched on;
```

New:

```text
The narrower ranges had been approved (P-17, for arms of revision 1305+, which P-96 (3) set; P-97 (4) with `G2_STEP2_GRIPPER_FINGERTIP_PROPOSAL.md` section 4, R2-15) and were never switched on;
```

**S3**, T l. 1068: the number stands in more places

Old:

```text
his word on the six starts⟧
```

New:

```text
his word on the six starts; §5.6, §7.3 (three places) and §7.6 follow it⟧
```

**S4**, T l. 1069: the same

Old:

```text
its memory stands in the record and is reported⟧
```

New:

```text
its memory stands in the record and is reported; the bound of 1.5 GB also stands in "Outside", in the rule for lost re-runs and in the paragraph on memory pressure⟧
```

**S5**, W l. 23: the objection in the words he read; 709 MB in PR4

Old:

```text
| 4 | "Too much memory" is a crash only if our program is above 1.5 GB when it is ended, not if such a tour finishes well. Right? | yes; the number is reported | your words can be read more strictly |
```

New:

```text
| 4 | "Too much memory" is a crash only if our program is above 1.5 GB when it is ended, not if such a tour finishes well. Right? | yes; the number is reported. Round 4 needed at most 0.7 GB | you read "Our program using too much memory counts as a crash", without this limit |
```

**S6**, W l. 22: point 2 of part 8 belongs to this question

Old:

```text
| 3 | "Always resumed" ends after six starts. Keep six? | yes | power cuts alone could then fail the test |
```

New:

```text
| 3 | "Always resumed" ends after six starts. Keep six? | yes; round 4 needed two | you read "always resumed", and power cuts alone could then fail the test. A start that waits for memory in vain counts, too |
```

**S7**, W l. 99: my first B7, only half done

Old:

```text
## 5. The exception for the planned early release (fault TF5)
```

New:

```text
## 5. The exception for the planned early release (fault TF5)

It was needed for 4 of the 10 cubes dropped in D45, one of the 5 with the one-layer grip: without it such a planned-fault tour would fail although the robot had stopped.
```

`FREEZE_READINESS_R4.md` repeats questions 2, 4 and 5 in its own words; change them there, too.

## 5. The five recommendations

- **1, words:** fair, with M4 and M5.
- **2, data sheet:** "go on and say so" is defensible, because the claim is about a simulation. It is fair only if both limits are asked and the saying is a rule (M2).
- **3, six starts:** fair; with S6 the objection uses the words he read.
- **4, memory:** fair; round 4's largest tour used 0.7 GB, so the bound is wide.
- **5, two programs:** fair. The strongest objection was missing: no round was flown with them, and rule 6 makes a crash of the runner final (M5).

## 6. Does every place that hangs on an answer say so?

| Question | Marked | Not marked |
|---|---|---|
| 1 | §5.7 | the lists of §0 item 12, the additions in §0 item 15 (M6) |
| 2 | §12 item 22 | §12 item 23; the rule for reports (M2) |
| 3 | §7.3 | §5.6, §7.3 and §7.6 repeat the six (S3) |
| 4 | §7.3 | the 1.5 GB in three more places (S4) |
| 5 | **nowhere** | §8 and §9.1 (M1) |

With the recommended answers no other sentence of the text has to change.

## 7. Not checked

`Y7` to `Y11` and their tests; whether the programs do what §7.3 says of them; "23 %", "59 of 82", "7 of 208"; the maker's data sheet itself; the chance beyond comparing it with its two sources and the one power worked out in M3.

**Must change first: M1 to M6, word for word as above. Then: may be shown to the user and merged as preparation.**
