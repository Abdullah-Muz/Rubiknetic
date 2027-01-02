# G5: the open questions, in the order in which they are needed

2027-01-01. For the user. **None was asked by this page, and none has an answer.** Nothing starts with an answer but where it says "run". Everything is simulation. "Easier" and "harder" mean: for the camera part to pass.

## Now, or as soon as the laptop is free

| | Question | My recommendation | Against it |
|---|---|---|---|
| **1** (run) | **May the program that plans the arm movements work on paper once?** At most 232 plans, to count how often a camera tour would have to stop because of a half turn, and our test files that need this program. No simulation. I expect minutes, nobody has measured it; I stop after one hour | yes | nothing but the time |
| **2** (run) | **May the proof tour run, after G4's scored tours are judged?** One stored tour again, with 25 stops, compared number by number; 1.8 to 2.4 hours. Exact words: `RUN_CARD_PROOF_TOUR.md` | yes; without it no camera tour can start | if G4's robot has to change, it must be flown again |

## Before the first registered camera test

| | Question | My recommendation | Against it |
|---|---|---|---|
| **3** | **May the first test be judged by where the cube is, not where the cameras are, and may you decide about a second try?** (Q1; easier) | yes | the check was changed three times after it had failed once |
| **4** | **The cube always slides 0.7 to 1.8 mm when the arm turns it over. May the check treat that as normal and stop only for more?** (Q5; much easier, and our claim gets narrower) | yes, if the numbers pass their test on G4's scored tours | nobody knows why the cube slides, and no test shows that 3 to 4 mm do no harm |
| **5** | **May the slip test become harder in return?** (Q6; harder; only with a yes to 4) | yes | more ways to fail, and we cannot yet make a cube slip on purpose |
| **6** | **If the numbers of question 4 fail their test, what then: a narrower claim, or the camera part stays open?** Our papers say both: on 2026-12-22 the coordinator, not you, answered "stays open", and the new plan says "narrower claim" | the narrower claim: "slipping while the cube is turned over is not checked" | a part of the gate is then not shown, and a reader may say so |
| **7** | **In the big reading test the cube lies up to 1.5 mm beside its place; in a real tour it can be 1.8, after two turnings 3.3 mm. Shall the test contain that too?** (harder; before its list is made) | yes, a part of the cases | more cases that may not be read, and nothing was tried there yet |
| **8** | **May the new rules come into force?** After 3 to 7 are worked in and somebody else has read them | yes, then | from that day a rule can only be changed openly |

The long wording of Q1 to Q6 with all numbers: `PHASE_5_G5_V3_QUESTIONS.md`.

## Before the big scored reading test

| | Question | My recommendation | Against it |
|---|---|---|---|
| **9** (run) | **May I first try three setups with cameras moved by 2 to 3 degrees, and use 3 to 5 in the big test?** Half an hour (Q3; both ways) | yes | we look at a part of what was to stay unseen |
| **10** (run) | **May one tour of today's robot be recorded, for real positions of the second arm?** About 3 hours (Q4) | yes | ten planned tours show more positions and cost nothing |
| **11** | **May the rules for the 60 moved setups be strict:** "not sure" counts as not read, 54 of 60 must be accepted, one wrong one ends everything? (Q2; harder) | yes | one single wrong case ends the camera part |
| **12** | **How long may this test compute?** 15 to 22 hours by today's guess | ask again after the smaller reading test has been timed | - |

## Before the camera tours

| | Question | My recommendation | Against it |
|---|---|---|---|
| **13** | **What happens if a tour would have to begin with a half turn for which the hand was not tilted?** Three ways; `REPAIRS_2027-01-01.md` section 3. Asked with the count of question 1 | none before the count | - |
| **14** | **May a hidden first part with more than 25 movements be drawn again, by a rule written down beforehand?** About 4 of 100 (easier) | yes, and say it with the result | it takes out the longest tours |
| **15** | **The cameras notice a planted fault, but the robot's own record shows a wrong hand angle. Is that tour good?** | no, as built (harder) | the cameras did their part; the fault lies in our program |
| **16** | **A tour is cut off (power, network) after the cameras had seen it to its end, or nobody knows how far it was. May it be flown again and count?** Without an answer the whole test has no result | it counts against us | one power cut in a week of flying could end the test |
| **17** | **While the plan is made, about 5 to 10 minutes and up to 20 for a long one, the clock of the simulation stands still. Is that all right, if every claim says so?** A real robot could not do that | yes | a reader may not expect it |
| **18** (run) | **May the camera tours use about 107 to 143 machine hours, up to 71 more for tours that must be replaced?** | ask again after the first ones; a fresh estimate comes first | nearly a week of the laptop |
| **19** | **The exact words of what we claim,** before everything is frozen | shown to you word for word then | - |

**To be known with 18:** the two scored tests run once each, and one tour that breaks for a technical reason already means "cannot pass" in the last one (plan v3, section 5.3).

**Sources.** 1: `REVIEW_CLOSING_2027-01-01.md` section 6. 3 to 5, 9 to 11: `PHASE_5_G5_V3_QUESTIONS.md`. 6: plan v3, line 13 (b) and section 2.4; found by the reader of the joined state. 7: v3 O-10. 12, 18: v3 section 6.3 (`INFERENCE`; 18 from the times of practice round 4; by the clock that round took a fifth longer). 14: D63 `DESIGN.md` section 1, 100 made-up parts. 15: `INTEGRATION_2027-01-01.md`. 16: D59 `DESIGN_REVISION_6.md` section 3. 17: D63 `DESIGN.md` section 1 (`INFERENCE`: 24 to 45 s for each movement to be compiled, 13.5 movements in a mean second plan). 2: see the run card.
