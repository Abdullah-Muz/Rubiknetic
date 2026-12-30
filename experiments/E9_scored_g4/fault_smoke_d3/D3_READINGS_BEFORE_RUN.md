# D-3, the five planned-fault tours: how each result will be read

**Written 2026-12-30, before any plan or tour of D-3 exists.** UNSCORED; never a G4 verdict. Neither the freeze nor D-3 is approved. `reading.py` applies this page; it decides nothing. Labels: `FACT` with its source, `INFERENCE`, `PROPOSAL`. Everything called a rule here is the gate's own rule as it is on `main` (`c1bdcc58`); this page adds no limit.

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

| Result | For the freeze | For the scored run |
|---|---|---|
| All five passed | nothing changes | a start may be asked for; it is still the user's question. Five of five fits a failure rate of up to 45 % per tour (one-sided 95 %), and there is one tour per fault: **it shows that nothing breaks, not how often faults are handled** |
| A reaction NOT AS EXPECTED | cause first. If the robot's program has to change: no rule to do that inside the freeze exists, and round 4 would no longer stand for the robot (P-210 (2)) | **open, question 1** |
| Tour FAILED, reaction AS EXPECTED or SAYS NOTHING (a twist, a handoff, an error before the fault) | the same question as in a clean tour: PR4 had none in ten tours, which allows up to 26 % per tour (one-sided 95 %) | **open, question 1** |
| Both judges read something wrongly, or they disagree | scoring may change without a new round (P-210 (2)), but the freeze would have to be made again | not before that is settled |
| NOT CLEARLY FROM OUTSIDE | **not nothing:** the program itself may break at this point, or the memory was short; both are open. The cause is looked for first, in the log of the start and the kernel's lines. If the robot's program has to change: as in the second line | not before the cause is known; a break costs a start there too, and only six are allowed |
| INCOMPLETE (only breaks from outside, or given up) | nothing | the missing fault has not been tried on this code; the user decides |

Expected (`INFERENCE`): D-3 flies about 10 turns, 6 of them in TF1. At 1 of 54 aimed half turns above the limit (step 3: 1 of 27, PR4: 0 of 27) a failure by twist somewhere in the five tours has a chance of roughly 5 to 10 %. That is a chance per tour like in PR4 and no sign of a broken fault reaction.

## 4. Questions for the user (nothing here is decided)

Questions 1, 2, 3 and 7 can be answered with the start itself: `LOG_ROW_DRAFT.md` has a question that names them.

1. **What happens if one of these tours fails after the freeze?** No row says it; P-188 D-3 and the runbook still speak of a failure *before* the freeze. `PROPOSAL`: the scored run does not start; no tour is flown again; the cause is worked out from the records; then the user chooses between repairing (with a new freeze, and a new practice round if the robot's program changes), going on with the known weakness named, and ending G4 here. The result is reported in every case.
2. **Does the 5 mm rule hold for these five plans?** P-278 speaks of scored plans, P-281 of round 4. `PROPOSAL`: as in round 4: if something touches, was not measured, cannot be reached or is below 5 mm, the work stops and the user decides; no plan is exchanged. A gap behind the operation at which the robot is to stop is named and marked, because it is flown only if the stop fails. **If he accepts named gaps,** that is a row of its own which names exactly this measurement and these plans (run card, "The rows").
3. **Do round 4's rules for restarts hold?** `PROPOSAL`: yes (six starts; not after two breaks in the same tour that did not clearly come from outside), without the seven days, because nothing is counted here.
4. **The text of the pre-registration** still says that D-3 runs before the freeze (`PREREG_REV3_CANDIDATE.md` §0.15, §2 line 521, §9.1 line 1470, §10 item 11, §12 item 14) and has two places to fill in with its result (§0.15, §10 item 11). With P-290 they cannot be filled at the freeze. `PROPOSAL`: before the freeze all five places say "after the freeze", and the two say "flown after the freeze; the result stands in the decision log and in the report; it changes no rule".
5. **The file watcher** that was to ride on these tours (which files a real worker opens; addendum R3-59) was never built. `PROPOSAL`: leave it out and say so; the test without a worker stays.
6. **The judges' two differences that are left** (section 5): `PROPOSAL`: settle them before the freeze, with a second reader, because afterwards they are frozen in. For the word in case 2, `PROPOSAL`: NOT PASSED.
7. **How strict may the check of the code be?** Decided is option B: only the paths that move the robot are compared, with round 4's launch (P-201 (1), P-210 (2)); P-290 has left that as it is. The kit checks more: no frozen path, no judge and no report program may differ from the freeze, and Python, MuJoCo, NumPy and SciPy must be round 4's versions. `PROPOSAL`: keep the stricter check. Option A was refused then because it would have stopped D-3 after the scoring fixes were merged; compared with the freeze itself, that cannot happen. It can only refuse more. If the user prefers option B alone, three lines of `frozen_check.py` go.

## 5. Where the two judges are still known to differ

`FACT`, with made-up records (`test_known_differences_between_the_judges`, `test_whole_way_tours_fail`), after the repair of the second judge (`2a50f194`, `cc6dd7b2`, merged here; `tests/test_g4_judges_agree.py`). If one of these is repaired too, this section and its test must follow.

| | Case | `criteria.py`, `verdict.py` | `verify_g4.py` | How likely (`INFERENCE`) |
|---|---|---|---|---|
| 1 | the check never saw arm A's fingers part, and the cube was not lost, or the watch stopped the robot. **Clean tours too** | passes | fails, "8 thresholds" and, in a clean tour, "5.3 A7d-drop" | very unlikely: seen in 83 of 83 releases of PR4 and in all five early releases of D45 |
| 2 | **a program error in a fault tour of the scored run** (not in D-3: an unscored run has no registered blocks) | the whole run is INVALID (`criteria.py` line 2002) | the tour fails, the run is NOT PASSED | never in the 36 recorded tours of the four rounds, but possible |

**Alike since the repair:** a program error and a void start fail their tour, not the run; a faulted turn that ends more than 2 degrees off, or with too much drift, has failed; a missed detection fails S1; still incomplete after the sixth start is NOT PASSED. In D-3 `verdict.py` still counts a program error under clean tours (block G4-1), whatever the tour was; the reading does not use that.

## 6. What the tours do not show

How often a fault is noticed (one tour each). A fault at an aimed receive: the faults sit in arm B's receives and in turns. Faults in the sixth turn or after a carry, unless the plan happens to have them. False stops. Anything about a real robot: arm A's small angle comes from fixed numbers taken from the simulation's true cube pose in earlier runs.
