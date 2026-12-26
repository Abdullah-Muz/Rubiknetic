# Aiming, step 3: the same numbers on ten new tours

**Final page of the test approved in P-260 (user, 2026-12-26, "Yes").** DEVELOPMENT, UNSCORED. The rules are those of `DRAFT_AIM_V3_NEW_TOURS_V2.md` at `af02e2ed`: sections 1 to 8 are taken over word for word (words like "PROPOSAL" and references to reviews included). Approved are ten new tours and at most 48 machine-hours; **not** a new practice round (P-209), a changed claim (P-211), aiming in G4, a change of the rules after the first simulation, or more hours.
**Nothing starts before a second reader has agreed to exactly these programs.** What the programs had to fix more exactly stands in section 9, openly, for the reader.

> Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot; it is meant to make the twist during a half turn smaller, it does not make the cube lie straighter.

## 1. Question

Do half turns twist less with the angle **in tours that nobody has seen, when the robot aims at every half turn?**

## 2. What stays exactly as in step 2

The fixed numbers (`aim_table.json`, sha256 `d14ab6f5...`), the rule for the angle (`aim_table.reckon`), the limit of 1.0 degree, the place where the hand is turned, everything else in the controller, one-layer grips. The rule reckons as if there had been no aim earlier in the tour; it stays so, although section 4 shows that this is not quite true.

## 3. Tours

Numbers from 887101 upwards; six random moves each (`random_scramble(6, number)`). Taken are the first ten whose moves hold at least two half turns. Only the moves were looked at.

| Number | Moves |
|---|---|
| 887101 | L' D2 B R D2 B' |
| 887104 | D B2 R' B2 U B' |
| 887105 | U R B L2 B2 F |
| 887107 | L2 R2 U' B2 D2 U2 |
| 887108 | L F B' L2 U L2 |
| 887111 | B F2 R2 D2 B' F2 |
| 887114 | B2 D' U2 B' F2 R' |
| 887115 | L R' F L2 B F2 |
| 887116 | D' U' B2 F2 L' F |
| 887117 | F2 U' D' L2 B2 D' |

27 half turns, 2.7 per tour; the average of all tours so far is 2.0. **So no rate per tour follows for ordinary tours.** Half turns before arm A's first receive cannot be aimed and do not count.
Fixed before the first simulation, in one commit: the ten plans (compiler and settings of round 3), the table of angles made from them, the checksums.
**Replacement:** only before the first simulation, and only if no plan can be made, a turned target cannot be reached, or a gap is below 10 mm. Then the next number (from 887118) with two half turns takes its place. This slightly favours tours with room; how many were replaced is reported. Afterwards nothing is replaced or added.

## 4. Flight

- **Main line: the robot with the angle at every half turn that counts, from the start to the end of the tour.**
- **Copy:** at each such turn, from the same moment (arm A's receive, before the hand moves in), the same flight **without** the angle, up to the next handoff. The main line knows nothing of it.
- Order as in the table. One simulation at a time.

**What this does to the comparison:**
- Main line and copy still start from the same moment, so every pair is a clean comparison of "with" and "without" **for this one turn.**
- But the copy starts from a tour that was aimed before. It is not exactly today's robot. In step 2 a change of 0.65 degrees by the angle left 0.47 after the turn and **0.31 after the next handoff** (root mean square, 12 turns). That is as much as the table's usual miss of the start (0.33). The next pair of handoffs keeps 0.46 to 0.89 of it. The passing-on is thus larger than the 0.18 that the review took from the planned slope (1.18 - 1; with the measured slope it is 1.32 - 1 = 0.32, and the turns' rest places scatter besides).
- **Consequences:** later turns of a tour may be aimed somewhat worse than in step 2, so G may come out lower. That is a true property of the robot G4 would fly; single copies could not have shown it. And the mean square of the copies must not be read as today's robot.
- **Checks for it, always reported:** G of the first counted turn of each tour alone (no aim before it, ten pairs), G of the later ones, and the mean square without the angle beside today's 0.94 (all 37 so far) and 0.77 (round 3).

**Which tours can end early:** the controller stops a tour by itself for a drop alarm, a refused receive or a failed start or carry check. It does **not** stop for a twist; that is judged afterwards. A false alarm in at least one of ten tours: about 12 to 18 %. The rest of such a tour is lost for the comparison, its finished pairs count.

## 5. Measured value and words

Per counted half turn: the twist, as G4 measures it, without the angle (a, copy) and with it (b, main line).
**G** = 1 - sum of b² / sum of a², over all counted half turns.
**Chance test:** over whole tours. For each tour the sum of a² - b². Of the 1024 ways to swap signs, the part that gives at least the total seen must be at most 0.05.
**Large turn:** a above 1.0 degree.

| Word | Rule |
|---|---|
| **STOP** | section 6. It goes first, also if the hours run out later |
| **NOT DECIDED: not complete** | the hours run out, the test stops after the third tour, a tour is given up (third interruption), or a program error is not repaired. **The values stay closed;** the main session writes the word without opening them (as in P-251) |
| **NOT DECIDED: too few pairs** | fewer than 18 pairs |
| **LESS TWIST IN NEW TOURS** | G at least 0.25 **and** chance test at most 0.05 |
| **NOT DECIDED: too few large turns** | G at most 0.10, fewer than a quarter of the pairs are large, **and the mean square with the angle is at most 0.6** |
| **DOES NOT HELP** | G at most 0.10 otherwise |
| **NOT DECIDED** | everything else |

The rules are applied from top to bottom. A tour that the controller ended early counts as flown.

**The word depends on how many large twists the ten tours happen to hold.** With the angle the twist is about the same whatever it was before (mean square 0.43 in step 2). So G mostly measures how large the twists are without it. With round 3's turns "less twist" comes in 15 % of cases if the share of large turns is in the lowest third, in 92 and 100 % in the others. Fewer than a quarter are large in 22 % of cases with round 3's turns, in 2 % with all tours.
**Why the border of 0.6:** "too few large turns" is meant for an angle that works as always and only had nothing to gain. If it works as so far, the mean square with the angle over ten tours is 0.37 to 0.44, in 95 of 100 cases below 0.52, and practically never above 0.6 (after five tours: in 1 of 200 cases or fewer). The rest up to 0.6 is room for what earlier aims leave behind. Above it the angle does **not** work as always, and few large turns are no excuse. **What still slips through:** harm that stays below 0.6; the first line then shows both mean squares.
**Directly under the word, always:** "**x of 10 whole tours would have passed G4's own rules**" (a tour ended early by a false alarm has not passed), and what the others failed by.
**Next line:** mean square with the angle and without, today's 0.94 beside it, the share of large turns, and G without the three largest a.

**One look on the way,** after the fifth tour, by the reading program: it ends with DOES NOT HELP if G is 0 or less, **unless** fewer than a quarter of the pairs so far are large and the mean square with the angle is at most 0.6. It prints only "go on" or "end".

**A side reading, without a word:** the same G if only turns had been aimed for which the plan asks for **0.57 degrees or more** (below: a is used). It costs nothing, because both values are known. The border is the table's usual miss on D10 and PR2, each tour reckoned with numbers from the others; neither round 3 nor an aimed turn is in it. The idea to set it this way came after step 2. One limit: the main line is aimed at every turn, so this is only nearly the robot that would aim at some. Section 8 says why it is looked at.

Also reported: all pairs; how many got smaller; the largest a and b; every b above 1.5; slope with range; G without each tour; crookedness before, after, and after the next handoff; every tour judged by G4's own rules from start to end; for every release the reckoned chance of a false alarm, with the method of `RELEASE_CHECK_RISK_2026-12-24.md`; quarter turns; hours; interruptions; forecast against outcome.
**Always with the word:** the sentence at the top, and "Ten development tours, picked for half turns. Not a practice round. No rate for G4 follows."

## 6. Stops

| Event in the main line | What follows |
|---|---|
| **A counted turn above 2.0 degrees with the angle, not above without** | **STOP** (as in step 2) |
| A dropped or unsupported cube, a foreign contact, pieces pressed more than 0.5 mm into each other, a cube moved too far in a handoff, the re-centring gives up, the simulation comes apart, main line and copy disturb each other | **STOP**, unless the copy shows the same at the same place |
| Drop alarm, or a refused receive, **although the records show the cube held with both fingers of one hand the whole time** (same test as choice C of `docs/G4_DROP_CHECK_DECISION.md`; its program is still to be written) | the tour ends, is reported, its pairs count. Not STOP. If this cannot be shown: STOP |
| A quarter turn or uncounted turn above 2.0 degrees | reported. Not STOP: there is no comparison for it |
| A counted turn above 2.0 degrees with **and** without the angle | reported, both values count |
| A copy ends before its turn is finished | the pair is left out and named |

**Softer than step 2, said openly:** there every change in a receive or release check was a hard stop. Here a false drop alarm is not, because it is a known danger of today's robot too, and would end the whole test in about one of six to eight cases for a reason that has nothing to do with the angle.

## 7. Hours

| | As in step 1 (13.4 s per simulated second) | Usual (15) | Slow (22) |
|---|---|---|---|
| ten plans (round 3: 3.4 hours together) | 3.4 | 3.4 | 4.5 |
| trial: the start of a known tour without angle, must be bit for bit the same | 0.5 | 0.6 | 0.8 |
| ten whole tours with copies, about 668 simulated seconds each | 24.9 | 27.8 | 40.8 |
| **together** | **28.8** | **31.8** | **46.1** |

**Limit 48 machine-hours,** failures and cut-off starts counted. **After the third tour:** hours per simulated second of the three finished tours, times the simulated seconds of the other seven, plus all hours used so far. If that is more than 48, the test stops there: NOT DECIDED, not complete. The seconds of all ten tours with their copies are reckoned from the plans and fixed with them before the start. The mean of the three would be too low: they hold two half turns each, the other seven 3.0 on average. The check sees times only, no value. The review reckoned "the same hours" for this way round; that holds if the main line is cut after the last half turn. Flying the tours to their end costs about 3 hours more; I think they are worth it, because only then G4's rules can be applied to whole tours.
Longest single piece: one tour, about 3.2 hours (slow 4.7). Cut off, it starts from its beginning; old files are renamed unread; the third interruption of a tour pauses the work. Values stay closed until the end; only the reading program opens them. Memory as in step 2 (about 0.7 GB, for a short time up to twice that), in a window of its own.

## 8. Forecast, and what the conditions are worth

LESS TWIST 55 %, NOT DECIDED 25 %, DOES NOT HELP 13 %, STOP 7 %. G about 0.4 (0.05 to 0.65). In about 4 of 10 turns the twist gets larger. The 55 % is lower than in version 1 (60 %) because of what one aim leaves behind for the next, and because STOP is stricter.

| Made-up case, per cent (round 3's turns / all tours) | Less twist | Not decided | Does not help |
|---|---|---|---|
| gain as on paper | 68 / 100 | 32 / 0 | 0 / 0 |
| only half of the turns answer | 27 / 64 | 52 / 30 | 21 / 6 |
| every turn answers half as strongly | 96 / 100 | 4 / 0 | 0 / 0 |
| **every turn answers a quarter more strongly** | **26** / 100 | 41 / 0 | 33 / 0 |
| record and angle swapped by lot | 5 / 5 | 38 / 28 | 57 / 68 |
| every twist 14 % larger | 0 / 0 | 0 / 0 | 100 / 100 |
| every square doubled | 0 / 0 | 0 / 0 | 100 / 100 |

These cases leave out what an earlier aim leaves behind. So the danger is an angle that works too strongly, not too weakly.

**Conditions of step 2 that are no longer conditions:** (1) G without the three largest recorded turns above 0: this one failed. (2) G above 0 whichever tour is left out. (3) The slope with its range. All three are still reported. (2) makes no difference: in none of about 17,700 made-up successes would it have failed, because the chance test already forbids that one tour carries the word. (3) asked whether the twist answers the angle at all; that is settled in step 2 (-1.50 to -1.23), and main line and copy differ in nothing but the angle. (1) is left out because small twists are not expected to shrink and G4 fails on large ones. **This was decided after step 2. By the present rule step 2 would also be NOT DECIDED** (chance test 0.11).

**Why "aim only where the plan asks for a lot" gets a side reading.** Version 1 said that the plan cannot tell which turns will twist little. **That was wrong.** The wanted angle and the recorded twist go together: 0.83 in the 13, 0.62 in round 3, 0.67 over 35 turns with numbers from other tours. Below 0.6 degrees wanted, the mean twist is 0.58; from 0.6 on, 1.35. In the 13, the turns below the border got worse on the whole (mean square 0.40 without, 0.48 with the angle), those above much better. **Against it:** the gain on paper over 35 turns is not larger (0.55 against 0.58), one turn with little wanted still reached 1.24 degrees, and choosing it now would be picking from seen turns. So the test keeps the old rule, and the side reading tells for free whether the other one deserves a test of its own.

## 9. Made more exact by the programs

Nothing here is meant to change a rule. **Points 1 to 4 are readings of the page that somebody else should check first.**

| | What the page leaves open | What the programs do | Why |
|---|---|---|---|
| **1** | whether other G4 limits of a counted half turn (turn error, drift, slip, wrong move) are a STOP. Section 6 does not name them | **STOP if they are broken with the angle and not without it, as in step 2** | section 6 says that the false alarm is the only softening against step 2. In quarter turns and uncounted turns they are reported |
| **2** | a tour that the controller ends in a turn (jam, slipping fingers). Section 4 names only drop alarm, receive, start and carry check | **STOP, unless the copy ends the same way at the same place** | the strict reading, as in step 2 |
| **3** | what the tour's number does besides the moves | it is also the start value of the simulation's own chance (small offsets of the cube, noise of the sensor). In round 3 these were two numbers (28163 and 528163) | "numbers used directly". **The robot program refuses numbers that were not registered when it was written; the ten are admitted in the running process only, the file stays as it is** (`replay_aim_tours.admit`) |
| **4** | when "the records show that the cube was held" | no step in the whole tour without support, **and** at every written instant (5 ms) both pads press: at a drop alarm arm A's from the start of the handoff until arm B has closed, then arm B's to the end; at a refused receive arm A's; at a start or carry check one and the same hand's | choice C of the drop page, made exact (`aim3_read.held`) |
| 5 | a carry between the receive and the half turn, or two half turns in one grip | the programs stop and somebody has to decide | the page does not cover it; it happened in none of 346 half turns planned so far |
| 6 | when a pair has a value | when both flights finished the turn (arm B has left again) and neither jammed | |
| 7 | how "main line and copy disturb each other" is noticed | a checksum of the simulation's state before and after every copy, and at the copy's start | |
| 8 | whether the values are read after a STOP | no. The kind is reported, the files stay closed | as in step 2 |
| 9 | what counts as a machine-hour | everything that computes: plans, gap checks, trial, tours, lost starts up to the last sign of life (every 15 s). Not: gaps of more than 5 minutes between two signs of life (the laptop slept), and waiting for memory | a sleeping laptop computes nothing |
| 10 | how the seconds of a tour follow from its plan | from the plan's paths and the fixed lengths of the phases (`aim3_table.seconds`). For the 16 complete old tours it is right to 2 of about 550 seconds | |
| 11 | a second start after a program error | refused as long as the programs are the same | it would end the same way and cost hours |
| 12 | a start in which the cube is not where it should be before the first step | ends as a program error (5); somebody has to look | did not happen in rounds 2 and 3 |
| 13 | "before the first simulation" in section 3 | means the first of the ten tours. The trial of section 7 may come before the plans | it flies an old tour |

## 10. What a success allows, and what is open

It allows one sentence: "In ten new simulated tours half turns twisted less with this angle." It does not allow aiming in G4. **This is not a practice round:** no pass mark for a tour, a development program, picked tours.

**Earlier use of the numbers, searched on 2026-12-26 before any plan** (`FACT`): all 13,479 files on all remote and local branches, every type, 3.3 GB, for 887100 to 887199 and 1387100 to 1387199. Found only in this test's own pages, its number files, the reviews and the decision log. Two chance hits: the end of a file's checksum (...887145) and six bytes inside a compressed file (887165). Not searched: the contents of packed files after unpacking, files that git ignores.

Open until the plans are made: angles, reach, gaps and seconds of the ten tours. The answers to the two reviews stand in the draft, section 11.
