# D-3, the five planned-fault tours: how each result will be read

**Written 2026-12-30, before any plan or tour of D-3 exists.** UNSCORED; never a G4 verdict. On that day neither the freeze nor D-3 was approved; the freeze came on 2027-01-01 (P-312), D-3 needs its own yes. `reading.py` applies this page; it decides nothing. Labels: `FACT` with its source, `INFERENCE`, `PROPOSAL`. Everything called a rule here is the gate's own rule as it is on `main` (`48e2fe0d`), or an answer of the user with its row; this page adds no limit. **Brought in line with P-300 on 2026-12-30** (the user's six rules for the scored test; it allows neither the freeze nor D-3).

## 1. Two answers for every tour

A tour can fail for a reason that has nothing to do with its fault. So each gets two words.

| Tour | When |
|---|---|
| **PASSED** | both judges (`criteria.py`, `verify_g4.py`) pass it |
| **FAILED** | both fail it. In the scored test this tour would have cost the gate |
| **THE JUDGES DISAGREE** | one passes it, the other fails it (known cases: section 5) |
| **NOT JUDGED** | a record is there, but a judge gave no word, for example because it broke off |
| **BROKE OFF** | no finished record, and at least one break was not clearly from outside ("inside" or "not known", `pilot_r4/starts.py`). The causes are named |
| **SAYS NOTHING** | no finished record otherwise: never begun, or every break came from outside |

| Reaction to the fault | When |
|---|---|
| **AS EXPECTED** | neither judge names S1 to S5 or, for TF5, the 0.2 s rule |
| **NOT AS EXPECTED** | both name one of them |
| **THE JUDGES DISAGREE** | only one of them does |
| **SAYS NOTHING** | the robot stopped before it reached the fault, the program broke off with an error, the start was void, or there is no record |

**One exception, for both judges, and why:** a turn or carry above a limit is always written down as a "missed detection" (`seq_tour.py`; `FACT`: PR2 s28151, s28153, s28157), and both judges then fail S1 as well, because S1 asks for no missed detection in the whole tour. If that is all a judge objects to in S1, and none of them happened at the faulted operation, it counts for the tour and not for the reaction.
**TF1 has no such exception for a stop:** if its second try succeeds and a false alarm stops the tour later, the reaction still reads NOT AS EXPECTED, because any stop fails S1 of TF1; the tour has failed anyway, and the stop is named.

**All five together: the first line that fits.** What else is the case is named beside it (`also`).

| | |
|---|---|
| `THE USER DECIDES` | the second judge finds that the files of the run do not hold together (its whole list is read, not its printout, which stops after 30). A program error or a void start is no such case: it fails its tour |
| `NOT ALL PASSED` | a tour has FAILED, whatever else is missing or disputed |
| `THE USER DECIDES` | the judges disagree on a tour or a reaction, or a record is not judged |
| `NOT CLEARLY FROM OUTSIDE` | none of the above, but a tour BROKE OFF. The causes stand beside it: "inside", or "not known" when something was killed for memory that is not clearly ours |
| `INCOMPLETE` | none of the above, but a tour is missing |
| `ALL FIVE PASSED` | |

**Breaks are told, not counted** (added 2027-01-01, before any tour): `reading.py` names every start that broke off, with its cause, beside the tour and after the last word. No word, limit or exit code depends on it; whether one should is question 8.

A finished tour is never flown again. The simulation gives the same numbers every time (`FACT`: D41, P-266), so a second try would prove nothing.

## 2. The five tours

In all five: every turn before the fault must stay within 2.0 degrees of twist, every handoff before it within 1 mm and 2 degrees, no forbidden contact (P-187 #9 a, P-188 D-2 a); the record must name aiming and way 4 with exactly the registered values.

| Tour | The fault | PASSED needs | FAILED, for example | SAYS NOTHING about the reaction |
|---|---|---|---|---|
| **28135 TF1** | arm B's fingers stop at 70 mm on the first try | the grasp check refuses once, the second try holds, **and the whole rest of the tour is a clean tour**: six turns, right end state, no other second try anywhere (P-188 D-1 a) | the second try is refused too; a turn above 2.0 degrees anywhere; a successful second try at another handoff | stopped or broken off before the fault |
| **28137 TF2** | as TF1, on both tries | refused twice, then stop; label KNOWN; arm A keeps the cube through the end of the record | "arm A empty"; a third try; the cube loses its support after the stop | the same |
| **28139 TF3** | arm B grips 25 mm deep, over two layers, and turns | `jam_stop` (alone or with R2), stop, UNKNOWN; the cube is held to the end; the turn has really failed | R2 alone; no stop and the tour goes on | the same |
| **28141 TF4** | arm B opens in the middle of the turn | R2 (alone or with `jam_stop`), stop, UNKNOWN; held to the end | `jam_stop` alone; the cube is lost after the stop | the same |
| **28143 TF5** | arm A lets go before arm B closes | stop, UNKNOWN, no second try, by the check, the watch or the grasp check with arm A open (P-187 #10 a); **not later than 0.2 s after the last touch of a fingertip** | no stop; a stop called "arm A empty" or "arm A keeps the cube"; later than 0.2 s; no loss of support in the record | the same |

**TF5 in detail.**
- If the cube still touches a finger at the end of a whole recording, the stop counts as in time (P-295, P-296; made after a result had been seen, and every report says so). A recording with a hole does not get this exception and the tour fails.
- **Which rule stopped it is always named.** If it was the watch, the report says **NEEDS THE WATCH**: the check alone let the drop pass, as in 5 of 5 one-layer drops of D45 (P-294). That is a pass. Expected (`INFERENCE`): the watch.
- **Way 4 is not tested by this tour** (`INFERENCE` from `seq_tour.py`): it waits only while arm B's fingers stand at a cube's width, and here arm B is open (`FACT`, D45 A07 and A11: 86.9 mm at the first look). `DESIGN_ROUND4.md` section 6 hoped otherwise.

**What is new in these tours** (`FACT`): no planned-fault tour has flown with aiming, way 4 or through the runner; and **no TF1 tour has ever been flown to its end**: all three on record were cut after the faulted handoff (`stop_after`; 6 of 21, 8 of 27, 7 of 22 operations).

## 3. What each result means

**The rule (P-300 (5), as the user read and approved it):** "If a planned-fault practice tour fails after the freeze, the scored test doesn't start. We find the cause, then you choose."
"Fails" is here every tour that reads FAILED (section 1), whatever the reason. What he chooses from is not laid down. A tour that is not judged, on which the judges disagree, or that broke off is not in the words of P-300: the kit then says so and the user is asked.

| Result | For the freeze | For the scored run |
|---|---|---|
| All five passed | nothing changes | a start may be asked for; it is still the user's question. Five of five fits a failure rate of up to 45 % per tour (one-sided 95 %), and there is one tour per fault: **it shows that nothing breaks, not how often faults are handled** |
| A reaction NOT AS EXPECTED | cause first. If the robot's program has to change: a new freeze, and round 4 would no longer stand for the robot (P-210 (2)) | **does not start; the cause is found, then the user chooses (P-300 (5))** |
| Tour FAILED, reaction AS EXPECTED or SAYS NOTHING (a twist, a handoff, an error before the fault) | the same question as in a clean tour: PR4 had none in ten tours, which allows up to 26 % per tour (one-sided 95 %) | **does not start; the cause is found, then the user chooses (P-300 (5))** |
| Both judges read something wrongly, or they disagree | scoring may change without a new round (P-210 (2)), but the freeze would have to be made again | not before that is settled |
| NOT CLEARLY FROM OUTSIDE | **not nothing:** the program itself may break at this point, or the memory was short; both are open. The cause is looked for first, in the log of the start and the kernel's lines. If the robot's program has to change: as in the second line | not before the cause is known; and there it weighs more: one crash of our own program ends the scored test as not passed (P-300 (6)) |
| INCOMPLETE (only breaks from outside, or given up) | nothing | the missing fault has not been tried on this code; the user decides |

Expected (`INFERENCE`): D-3 flies about 10 turns, 6 of them in TF1. At 1 of 54 aimed half turns above the limit (step 3: 1 of 27, PR4: 0 of 27) a failure by twist somewhere in the five tours has a chance of roughly 5 to 10 %. That is a chance per tour like in PR4 and no sign of a broken fault reaction.

## 4. Questions for the user

**Answered by P-300: question 1, and question 6 as far as the two cases go. Settled by the frozen text (`caa08d32`, P-312): questions 4 and 5. Open: 2, 3, 7 and, new on 2027-01-01, 8.** Questions 2, 3 and 7 can be answered with the start itself, which is asked for after the freeze: `LOG_ROW_DRAFT.md` has a question that names them.

1. **What happens if one of these tours fails after the freeze?** ANSWERED, P-300 (5): the rule at the top of section 3.
2. **Does the 5 mm rule hold for these five plans?** OPEN; P-300 does not speak of it. It does not follow from P-278: that rule is for scored plans, and its first half (a touching plan is replaced by the next one drawn, within a 5 % limit) cannot be used here, because D-3's five seeds are fixed (P-188) and no other draw is foreseen. For round 4 the user was asked, too (P-281). Until he has answered, the kit does the more careful thing by itself: it stops. `PROPOSAL`: as in round 4: if something touches, was not measured, cannot be reached or is below 5 mm, the work stops and the user decides; no plan is exchanged. A gap behind the operation at which the robot is to stop is named and marked, because it is flown only if the stop fails. **If he accepts named gaps,** that is a row of its own which names exactly this measurement and these plans (run card, "The rows").
3. **Do round 4's rules for restarts hold?** OPEN; the rules of P-300 (6) are for the scored test and are stricter (one crash of our own program ends it). `PROPOSAL`: yes (six starts; not after two breaks in the same tour that did not clearly come from outside), without the seven days, because nothing is counted here.
4. **The text of the pre-registration** (SETTLED by the freeze: §0 item 15, §9, §10 item 11 say "after the freeze", as proposed; what follows is the old question) still says that D-3 runs before the freeze (`PREREG_REV3_CANDIDATE.md` §0.15, §2 line 521, §9.1 line 1470, §10 item 11, §12 item 14) and has two places to fill in with its result (§0.15, §10 item 11). With P-290 they cannot be filled at the freeze. `PROPOSAL`: before the freeze all five places say "after the freeze", and the two say "flown after the freeze; the result stands in the decision log and in the report; it changes no rule".
5. **The file watcher** (SETTLED by the freeze: §2 says it was not built; what follows is the old question) that was to ride on these tours (which files a real worker opens; addendum R3-59) was never built. `PROPOSAL`: leave it out and say so; the test without a worker stays.
6. **The judges' two differences that are left** (section 5): ANSWERED, P-300 (3) for case 1 (the tour fails) and P-300 (2) for case 2 (not passed). Both answers become program only when the freeze applies its patches.
7. **How strict may the check of the code be?** OPEN. Decided is option B: only the paths that move the robot are compared, with round 4's launch (P-201 (1), P-210 (2)); P-290 has left that as it is. The kit checks more: no frozen path, no judge and no report program may differ from the freeze, and Python, MuJoCo, NumPy and SciPy must be round 4's versions. `PROPOSAL`: keep the stricter check. Option A was refused then because it would have stopped D-3 after the scoring fixes were merged; compared with the freeze itself, that cannot happen. It can only refuse more. If the user prefers option B alone, three lines of `frozen_check.py` go.
8. **Is it enough that a break is told?** OPEN (2027-01-01, before any tour). If our own program breaks a tour off once and the next start flies it to a pass, the last word is `ALL FIVE PASSED`, although one such crash would end the scored test as not passed (P-300 (6)). `PROPOSAL`: with a cause "inside" or "not known" anywhere, the user is asked before the scored run, as with `NOT CLEARLY FROM OUTSIDE`. Until he has answered, the word stays, the breaks stand below it, and whoever reports says them in the same sentence.

## 5. Where the two judges are still known to differ

**The user has decided both cases (P-300 (2), (3)), but the program on `main` is still the old one:** `criteria.py` changes only when the freeze applies `Y3a` and `Y3b` (`patches/r4/after_yes/`). **Until then the table holds; from the freeze commit on, and so for D-3 and the scored run, neither line does:** both judges then fail the tour, and the run is NOT PASSED. `reading.py` needs no change for that: in case 1 it reads THE JUDGES DISAGREE before and FAILED after (`test_a_parting_never_seen_is_no_pass_before_and_after_the_freeze`), and case 2 does not occur in D-3.

`FACT`, with made-up records (`test_known_differences_between_the_judges`, `test_whole_way_tours_fail`), after the repair of the second judge (`2a50f194`, `cc6dd7b2`, merged here; `tests/test_g4_judges_agree.py`). The two patches change the lines of that test themselves.

| | Case, before the freeze | `criteria.py`, `verdict.py` | `verify_g4.py` | How likely (`INFERENCE`) |
|---|---|---|---|---|
| 1 | the check never saw arm A's fingers part, and the cube was not lost, or the watch stopped the robot. **Clean tours too** | passes | fails, "8 thresholds" and, in a clean tour, "5.3 A7d-drop" | very unlikely: seen in 83 of 83 releases of PR4 and in all five early releases of D45 |
| 2 | **a program error in a fault tour of the scored run** (not in D-3: an unscored run has no registered blocks) | the whole run is INVALID (`criteria.py`, `aggregate`) | the tour fails, the run is NOT PASSED | never in the 36 recorded tours of the four rounds, but possible |

**Alike since the repair:** a program error and a void start fail their tour, not the run; a faulted turn that ends more than 2 degrees off, or with too much drift, has failed; a missed detection fails S1; still incomplete after the sixth start is NOT PASSED. In D-3 `verdict.py` still counts a program error under clean tours (block G4-1), whatever the tour was; the reading does not use that.
**In the scored test** a pass needs both judges on every tour, and the second judge is frozen, too (P-300 (4)). For D-3 nothing changes: where they disagree the user decides (section 1), and the kit compares the second judge with the freeze commit in any case.

## 6. What the tours do not show

How often a fault is noticed (one tour each). A fault at an aimed receive: the faults sit in arm B's receives and in turns. Faults in the sixth turn or after a carry, unless the plan happens to have them. False stops. Anything about a real robot: arm A's small angle comes from fixed numbers taken from the simulation's true cube pose in earlier runs.
