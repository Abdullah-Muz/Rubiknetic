# D78: how the copies are read (written before anything is flown)

2027-01-01, changed the same evening after an independent reading (`../D77_turn_rca/REVIEW_2027-01-01.md`; what changed stands at the end). DEVELOPMENT; UNSCORED. Nothing has been flown. The numbers below are in `read.py`; its tests check ties, missing copies and every word. **A change after the first start is not allowed.**

## What is compared

Seven half turns of practice round 4. **Four bad ones:** s28173 t2, s28173 t14, s28178 t4, s28178 t16. **Three good ones as a control:** s28173 t10, s28178 t8, s28178 t10. They were picked; so no rate follows from any result.

| Name | At which turns | What is different from the record | Who could do it |
|---|---|---|---|
| flown | all | nothing. Must be equal to the record bit for bit before the copies and again after the turn: every stored state, every sensor sample, every number of the move | - |
| **waited** | all | arm B waits 1.3 s before it closes, nothing else | - |
| **squared** | all | in these 1.3 s its last joint turns until the hand stands as the plan has it | the robot, from its own joints |
| no_lean | s28173 t2, t14 | after the 1.3 s the simulated cube no longer leans about the turn's axis: it was turned by hand about its centre before; its tilt across the axis stays | nobody: a diagnosis, an edit of the state |
| both | s28173 t14 | no_lean, then squared | nobody |

**Squared is compared with waited, never with the record.** Drift and twist are what the robot's own `move()` measures, as in every tour.

## The word

The list is gone through from the top. **The first line that fits gives the word; there is always exactly one.**

| | Word | When |
|---|---|---|
| 1 | **NOT DECIDED** | (a) a flight is missing, was not equal to its record, or the hours were used up: no sealed file is opened; or (b) flown, waited or squared is missing, cannot be read or does not count at one of the seven turns, or the turn broke in flown or waited; or (c) **waiting alone** changed the drift by more than 0.10 or the twist by more than 0.25 degrees (root mean square over the seven turns, waited against flown): then single turns change too much by themselves to read anything |
| 2 | **SQUARING DOES HARM** | one of: a squared turn broke (the robot stopped it, by force or because arm B's fingers opened too far, or the simulation came apart); a squared turn fails another of G4's own checks that it kept when it only waited (the layer more than 2.0 degrees from its end, pieces pressed more than 0.5 mm into each other, a layer taken along on the way back, a touch that is not allowed); squaring pushed the cube by more than 0.1 degrees or 0.1 mm in arm A's hand; a squared turn is above a limit of G4 that it kept when it only waited, **and** is worse by more than 0.2 degrees of drift (limit 1.0) or 0.3 of twist (limit 2.0); the sum of the squared twist is more than 1.3 times as large; the three good turns drift more, by more than 0.1 degrees on average |
| 3 | **SQUARING HELPS** | all of: the sum of the squared drift is at most 2/3; without s28173 t14 it is at most 0.8; at least three of the four bad turns drift less |
| 4 | **SQUARING DOES NOT HELP** | everything else |

**Does not count** (squared): the last joint was not turned (more than 10 degrees missing, the hand's axis more than 3 degrees off, or less than 5 degrees left to the joint's limit), or more than 0.5 degrees are left before the grip. This goes first, also if the turn broke afterwards: a hand that was not squared says nothing about squaring.
**Ties:** a value exactly on a line keeps it. **No rounding** before the comparison. A copy that does not count is not flown again.
**no_lean and both never touch the word,** also not if they are missing or cannot be read. Of the four bad turns only one has a cube that leans clearly against its turn (s28173 t14, 1.09 degrees); s28178 t10 has one, too (0.92), but is a good turn already. One turn cannot decide about the lean. Their numbers are reported, with this sentence. s28173 t2 hardly leans (0.03): what no_lean changes there against waited is what the edit itself does.

## What each word means for the user's choice: repair first, or start the scored test as it is (D76)

| Word | For the choice |
|---|---|
| **SQUARING HELPS** | There is a first tried candidate against the larger danger (a turn that goes too far, about 4 in 10). Whoever wants to **repair first** knows what to build. It costs a new program, a trial with quarter turns, a new practice round and a new freeze (D76: 45 to 67 hours). It does not say by how much the chance of passing would rise; **starting as it is** stays open |
| **SQUARING DOES NOT HELP** | It speaks for **starting as it is:** there is still no tried cure, and repairing first would not touch the larger danger |
| **SQUARING DOES HARM** | It speaks against putting this repair into the robot. Starting as it is stays as good or as bad as before; repairing first would need another idea |
| **NOT DECIDED** | Nothing. The choice stands as before this test, with D76's recommendation |

No word changes the robot, the frozen program or a rule of the scored test.

## Why these lines (`rule_chances.py`, `results/rule_chances.json`; 20,000 draws each, with the program's own rules)

How much a copy changes for no reason is **not known**. Known is only: 40 pairs of copies that differed in arm A's aim differ by 0.09 degrees in drift and 0.5 to 0.6 in twist, and a wait should do less. So four sizes were reckoned. Percent of the cases; order: not decided / harm / helps / does not help.

| Change for no reason (drift, twist) | nothing changes | every drift 40 % smaller | only s28173 t14 gets better | drift 40 % smaller, every twist 0.3 larger |
|---|---|---|---|---|
| 0.02, 0.05 | 0 / 0 / 0 / 100 | 0 / 0 / 100 / 0 | 0 / 0 / 0 / 100 | 0 / 100 / 0 / 0 |
| 0.05, 0.10 | 0 / 2 / 0 / 98 | 0 / 1 / 99 / 0 | 0 / 2 / 5 / 94 | 0 / 99 / 1 / 0 |
| 0.05, 0.15 | 1 / 7 / 0 / 93 | 1 / 6 / 93 / 0 | 1 / 7 / 4 / 88 | 1 / 94 / 5 / 0 |
| 0.09, 0.30 | 73 / 9 / 0 / 18 | 73 / 7 / 20 / 0 | 73 / 8 / 3 / 16 | 73 / 23 / 4 / 0 |

- **The twist line.** At 1.05 (the first version) it broke in 19 to 44 of 100 cases although no twist had changed. At 1.3: 0, 1 and 5 of 100 for the three smaller sizes. For the largest no line would be fair; that is what line 1 (c) is for.
- **The price:** every twist larger by 0.2 is noticed in 70 to 95 of 100 cases, by 0.3 in 94 to 100 (three smaller sizes). A drift smaller by only 20 % gives "helps" in 59 to 82.
- **0.2 of drift at the limit:** s28173 t14 stands at 0.97 of 1.0; with 0.1 it would have crossed by chance in up to 8 of 100.

## A flown turn that is not equal to its record, a break, the end of the hours

- **Not equal:** the program stops and no sealed file is opened. For the choice that is NOT DECIDED, line 1 (a); no report file is written. It is reported as a program error.
- **Broken off from outside:** the flight begins again from its start; its old files are put aside unread. After the third break of one flight the work pauses.
- **9.0 hours used up, or given up by hand:** NOT DECIDED if one of the two flights is missing.
- The sealed files are opened once, by `read.py`, after everything has ended. Until then there are only names and times (`out/PROGRESS.txt`).

## Reported beside the word, without a rule

- The sums of the squares for side +y (hand 6.3 to 6.6 degrees off) and side -y (1.2 to 2.8) apart, for the bad and the good turns, and without s28173 t14.
- What waiting alone changed at every turn.
- For every turn and copy: drift, twist, slip, opening of arm B's fingers during the roll, torque about the tool, turn error, how deep the pads are pressed, arm A's finger force; how far the hand still stands rolled before the grip and when the roll begins; the cube's crookedness before, after the change, gripped and after the turn; what the last joint did; how far squaring moved the cube.
- **How every single piece outside the turned layer lies in arm A's hand before the turn, beside the cube's core.** The records hold the core only. If only the core leans and the pieces lie straight, no_lean turns straight pieces out of the pads and is no fair test of the lean.

**A prediction, written down now** (from a lead found afterwards: drift goes with arm B's hand against the cube, about 0.13 degrees per degree): squared, the two bad turns at -y fall from 0.62 and 0.68 to about 0.3. If they do not, the lead is wrong. It is no rule.

## What changed after the independent reading

Seven turns instead of five (s28176 repeats s28173 t2; three good turns are new); the copy "waited"; no word about the lean; the twist line 1.3 with its reckoning instead of 1.05, and no line for a single turn's twist except at the limit; line 1 (c); harm as a word of its own; one list from the top, so that no case is open; what each word means for the choice.

**After the closing reading** (same evening, nothing flown): the robot's second stop (fingers too far open) counts as a stop, the program had looked for the first only; G4's other checks count as harm, before that a squared turn in which the arms touched could have been called a help; a hand that was not squared does not count, also if the turn broke; "not equal" is NOT DECIDED in both places of this page. No number of the word changed.
