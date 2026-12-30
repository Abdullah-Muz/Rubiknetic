# D-3, the five planned-fault tours: how each result will be read

**Written 2026-12-30, before any plan or tour of D-3 exists.** UNSCORED; never a G4 verdict. Neither the freeze nor D-3 is approved. `reading.py` applies this page; it decides nothing. Labels: `FACT` with its source, `INFERENCE`, `PROPOSAL`. Everything called a rule here is the gate's own rule as it is on `main` (`c1bdcc58`); this page adds no limit.

## 1. Two answers for every tour

A tour can fail for a reason that has nothing to do with its fault. So each gets two words.

| Tour | When |
|---|---|
| **PASSED** | both judges (`criteria.py`, `verify_g4.py`) pass it |
| **FAILED** | both fail it. In the scored test this tour would have cost the gate |
| **THE JUDGES DISAGREE** | one passes it, the other fails it: the user decides (known cases: section 5) |
| **SAYS NOTHING** | no finished record (broken off, or never flown) |

| Reaction to the fault | When |
|---|---|
| **AS EXPECTED** | none of S1 to S5 and, for TF5, not the 0.2 s rule is among the reasons |
| **NOT AS EXPECTED** | one of them is |
| **SAYS NOTHING** | the robot stopped before it reached the fault, the program broke off with an error, the start was void, or there is no record |

All five together: `ALL FIVE PASSED`; `NOT ALL PASSED` as soon as one has failed, whatever else is missing; `INCOMPLETE` if none failed but one is missing; `THE USER DECIDES` if the judges disagree anywhere, or if the second judge calls the files of the run INVALID for another reason than a program error (section 5, case 4).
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
| INCOMPLETE | nothing | the missing fault has not been tried on this code; the user decides |

Expected (`INFERENCE`): D-3 flies about 10 turns, 6 of them in TF1. At 1 of 54 aimed half turns above the limit (step 3: 1 of 27, PR4: 0 of 27) a failure by twist somewhere in the five tours has a chance of roughly 5 to 10 %. That is a chance per tour like in PR4 and no sign of a broken fault reaction.

## 4. Questions for the user (nothing here is decided)

1. **What happens if one of these tours fails after the freeze?** No row says it; P-188 D-3 and the runbook still speak of a failure *before* the freeze. `PROPOSAL`: the scored run does not start; no tour is flown again; the cause is worked out from the records; then the user chooses between repairing (with a new freeze, and a new practice round if the robot's program changes), going on with the known weakness named, and ending G4 here. The result is reported in every case.
2. **Does the 5 mm rule hold for these five plans?** P-278 speaks of scored plans, P-281 of round 4. `PROPOSAL`: as in round 4: if something touches, was not measured, cannot be reached or is below 5 mm, the work stops and the user decides; no plan is exchanged. A gap behind the operation at which the robot is to stop is named and marked, because it is flown only if the stop fails.
3. **Do round 4's rules for restarts hold?** `PROPOSAL`: yes (six starts; not after two breaks in the same tour that did not clearly come from outside), without the seven days, because nothing is counted here.
4. **The text of the pre-registration** still says that D-3 runs before the freeze and has places to fill in with its result (`PREREG_REV3_CANDIDATE.md` §0.15, §10 item 11). With P-290 they cannot be filled at the freeze. `PROPOSAL`: before the freeze both places say "flown after the freeze; the result stands in the decision log and in the report; it changes no rule".
5. **The file watcher** that was to ride on these tours (which files a real worker opens; addendum R3-59) was never built. `PROPOSAL`: leave it out and say so; the test without a worker stays.
6. **The judges' differences 1, 2 and 4 of section 5:** `PROPOSAL`: settle them before the freeze, with a second reader, because afterwards they are frozen in. Case 4 matters most: in the scored test one program error would leave NOT PASSED against INVALID. `PROPOSAL` for the words: NOT PASSED.

## 5. Where the two judges are known to differ

`FACT`, found on 2026-12-30 with made-up records (`test_known_differences_between_the_judges`); no judge was changed.

| | Case | `criteria.py` | `verify_g4.py` | How likely (`INFERENCE`) |
|---|---|---|---|---|
| 1 | TF5: the check never saw arm A's fingers part, then the watch stops | passes | fails, "8 thresholds" | very unlikely: seen in 83 of 83 releases of PR4 and in all five early releases of D45 |
| 2 | TF3 or TF4: the turn arrives at the asked-for state, but more than 2 degrees off | passes: the turn has failed | fails S1: the asked-for move was observed | unlikely: the recorded faulted turns ended with no recognisable move |
| 3 | TF1 with a bad turn **before** the fault | fails, "5.2" | fails, "5.2" and "5.5 S6" | as likely as a twist in TF1. Both fail it; only the comparison says DISAGREE, and `reading.py` reads FAILED |
| 4 | **a program error inside any tour, clean ones too** | the tour fails; the run is NOT PASSED | the tour fails, **and the whole run is INVALID**: such a record names no fault, plan or arrays | never in the 36 recorded tours of the four rounds, but possible. `verdict.py` also counts it as a clean tour (block G4-1), whatever it was |

## 6. What the tours do not show

How often a fault is noticed (one tour each). A fault at an aimed receive: the faults sit in arm B's receives and in turns. Faults in the sixth turn or after a carry, unless the plan happens to have them. False stops. Anything about a real robot: arm A's small angle comes from fixed numbers taken from the simulation's true cube pose in earlier runs.
