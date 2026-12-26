# Second look: aiming on ten new tours, version 2 (`1edee780`)

2026-12-26. DEVELOPMENT; UNSCORED. Same reviewer; paper and own calculations, no simulation, nothing of the author changed. `FACT` unless marked. No answer of the user is claimed beyond the log.

## READY FOR THE USER'S DECISION

The first question stands where it belongs, the whole way is shown, and the risks are named. No remaining point changes what the user has to weigh. **Seven sentences must be put right:** points 1 to 5 in the draft before its row is written, points 5 to 7 on the user's page, best before the question is asked.

## Remaining points by weight

1. **MEDIUM: no word is fixed if the hours run out after the third tour, or a tour is given up.** Version 1 had "limit reached before the tenth tour: NOT DECIDED". Version 2 lost this sentence. On a slow machine only 2 hours are left, less than one lost tour, so it can happen.
   *Change:* as in P-251: hard stop first; otherwise NOT DECIDED, values stay closed.
2. **MEDIUM: "too few large turns" can hide harm.** If the ten tours hold few large turns and the angle **doubles** every square, the program still says NOT DECIDED: too few large turns (tried, 100 of 100). The rule was meant for the case that the angle works as always.
   *Change:* it applies only if the mean square **with** the angle is at most about 0.6 (so far 0.43). Above that: DOES NOT HELP. The same for the look after five tours.
3. **MEDIUM: the rule after the third tour looks at the three lightest tours.** The first three hold 2 half turns each, the other seven 3.0 on average. By the lengths so far that is about 630 against 690 simulated seconds, so the mean of the three is about 9 % too low.
   *Change:* reckon with hours per simulated second, times the seconds that the plans give for the other seven.
4. **LOW, before the start: the program lacks the rule of 18 pairs.** The draft calls the word "written and tested", but `word` says LESS TWIST with 16 large pairs (tried), where the page says NOT DECIDED.
5. **MEDIUM: "less twist" can stand beside tours that G4 would fail.** A quarter turn above 2.0 degrees or a false alarm in an aimed tour is only reported. That is right for the question, but easy to miss.
   *Change:* the first line under the word also says: "x of 10 whole tours would have passed G4's own rules". Say it on the user's page too.
6. **MEDIUM, user's page: "stop: the angle did harm" is too strong.** Where no copy flies (carries, quarter turns, most handoffs) today's robot might have failed in the same way.
   *Change:* "something broke while aiming was on; whether the angle did it may stay open. Aiming is not used unless the cause is found."
7. **LOW, user's page: what a failed scored run costs is missing.** The table says that today's robot needs 0 extra hours, with a chance of about 0.4. By the page on the drop check a failure costs 55 to 57 hours of tours, then a new revision, review, freeze and seeds. One sentence is enough; without it row 1 looks free.

## 1. Are the seven findings settled?

| Finding | Settled? |
|---|---|
| 1. turn above 2.0 degrees | yes: STOP |
| 2. fly what G4 would fly | yes, turned round, whole tours |
| 3. the whole way | yes, six ways |
| 4. number of large turns | yes in idea, see point 2 |
| 5. three sentences | yes, all corrected |
| 6. hours | yes, see points 1 and 3 |
| 7. dropped conditions | yes, named with their effect |

**Both corrections of the author are right.** Recomputed: the angle changes the start by 0.65 degrees; 0.47 is left after the turn and 0.31 after the next handoff (12 turns). My 0.18 counted only the planned slope and left out the scatter. And whole tours need 668 instead of 592 simulated seconds, about 3 hours more; "the same hours" held only for tours cut after the last half turn.

## 2. New ways to a false or meaningless word?

- **Aimed main line, copy from an aimed history:** each pair stays clean. But earlier aims may make **both** twists larger, and the comparison is then not with today's robot. How much (`INFERENCE`, rough): with round 3's turns the test would show G 0.39 where today's robot would give 0.33; with all tours 0.60 and 0.56. Small. The draft reports today's 0.94 and 0.77 beside it; that is enough.
- **Softer STOP for a false drop alarm:** acceptable and openly said. It needs a clear test that arm B really holds the cube; the program for it is still to be written.
- **Quarter of large turns:** point 2.
- **Third tour:** decides by time only, not by values, so it cannot favour a word. Point 3.
- **Side reading from 0.57 degrees on:** harmless. It has no word, and its border comes from D10 and PR2 alone (0.57 confirmed in the stored result). One limit to name: the main line is aimed at **every** turn, so it is only nearly the robot that would aim at some.

## 3. Hours and the table of the whole way

- **Hours: right.** 31.8 and 46.1 follow from round 3's plan times and 668 seconds per tour. The cap of 48 fits; the margin on a slow machine is one half tour.
- **Table: confirmed with an own reckoning** (another curve for the twist): today 0.39, aiming 0.55, aiming and drop check 0.65; with a twist risk of 15 % 0.65 / 0.70 / 0.79, with 80 % 0.15 / 0.38 / 0.48.
- **Honestly described as rough: yes,** also that it is not the chance to pass G4.
- **What it means, in plain words** (`INFERENCE`): aiming pays most if the twist risk is high (0.15 to 0.35) and hardly if it is low (0.65 to 0.70). Nobody knows which it is. That sentence would help more than the row of six numbers.
- Missing: point 7. Nothing else.

## 4. Can a lay reader decide?

**Yes.** The first question can be answered without the rest, and a no ends it. The page advises against the test in that case, which I share. Two things are still hard: the names of rows (P-183 D4, P-198, P-210, P-212) mean nothing to him; "rules you would have to change" with a few words each would do. And the six numbers after "if it is really 15 %" should become the sentence above.

## Not checked

The seconds per tour beyond the author's collected data; the 12 to 18 % for a false alarm in ten tours; the assumed 5 % for a repaired drop check and 3 % with one alarm allowed; the hours of 27 to 31 and 33 to 45 for other ways; his tests (read, not run). The programs for the run do not exist yet and need their own review.
