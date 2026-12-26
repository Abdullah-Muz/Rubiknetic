# Aiming, step 3: the same numbers on ten new tours (draft of a preregistration)

**DRAFT. NOT APPROVED. Nothing may be started from this page.** 2026-12-26; DEVELOPMENT, UNSCORED; not reviewed. P-257 covers preparing it, not running it. All of it is PROPOSAL. Step 2 ended NOT DECIDED (P-256). Why this step: `AIM_STEP2_EXPLAINED_AND_NEXT.md`.

**REPLACED by `DRAFT_AIM_V3_NEW_TOURS_V2.md` (2026-12-26, after the review `82866a05`, CHANGES NEEDED FIRST).** The text below is unchanged and partly wrong; the new page says where.

> Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot; it is meant to make the twist during a half turn smaller, it does not make the cube lie straighter.

## 1. Question

Do half turns twist less with the angle **in tours that nobody has seen**?

## 2. What stays exactly as in step 2

The fixed numbers (`aim_table.json`, sha256 `d14ab6f5...`), the rule for the angle (`aim_table.reckon`), the limit of 1.0 degree, the place where the hand is turned, the current robot's controller, one-layer grips. The errors found in step 2 (too strong about the pads' normal, the pattern on side +x) are **not** repaired here.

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

27 half turns. Those before arm A's first receive cannot be aimed and do not count (2 of 37 so far).
Fixed before the first simulation, in one commit: the ten plans (compiler and settings of round 3), the table of angles made from them, their checksums.
**Replacement:** only before the first simulation, and only if no plan can be made, a turned target cannot be reached, or a gap is below 10 mm. Then the next number (from 887118) with two half turns takes its place, and it is reported. After the first simulation nothing is replaced or added.

## 4. Flight

- **Main line:** the current robot, no angle, from the start to the handoff after the last half turn that counts. It is also the comparison.
- **Branch:** at each half turn that counts, from the same moment as in step 2 (arm A's receive, before the hand moves in), a copy with the angle, up to the next handoff. The main line knows nothing of it.
- Order: as in the table. One simulation at a time.

## 5. Measured value and words

Per counted half turn: the twist, as G4 measures it, without the angle (a) and with it (b).
**G** = 1 - sum of b² / sum of a², over all counted half turns of all ten tours.
**Chance test:** over whole tours. For each tour the sum of a² - b². How many of the 1024 ways to swap signs give at least the total seen? That part must be at most 0.05.

| Word | Rule |
|---|---|
| **LESS TWIST IN NEW TOURS** | G at least 0.25 **and** chance test at most 0.05 |
| **DOES NOT HELP** | G at most 0.10 |
| **NOT DECIDED** | everything else |
| **STOP** | section 6 |

**One look on the way,** after the fifth tour, by the reading program: if G is 0 or less, the test ends with DOES NOT HELP. It prints only "go on" or "end". With the full gain this happens in 0 to 4 of 100 cases, with half the gain in 4 to 14, with none in about half.

**Said openly about this rule:**
- It was written after step 2 was seen. By this rule step 2 would **also** be NOT DECIDED (chance test 0.11).
- The condition of step 2 that failed (G without the three largest recorded turns above 0) is **not** a condition here. Reason: we now expect small twists not to shrink, and G4 fails on large ones. That one tour cannot carry the word is now the chance test's task. **The value is reported in the first line under the word, whatever it is.**

Always reported too: all pairs (a, b); how many got smaller; the largest a and b; every b above 1.5 degrees; the measured slope; crookedness before, after, and after the next handoff; hours; all interruptions; every hard stop; forecast against outcome from section 8.
Always with the word: the sentence at the top, and "The aimed turns were flown one at a time. A whole tour with every half turn aimed, and drops, have not been tested."

## 6. Stops, and turns without a value

| Event | What follows |
|---|---|
| A cube dropped or unsupported in a branch, the simulation comes apart, the main line and a branch disturb each other | **STOP** at once |
| Any other hard stop of step 2 in a branch that the main line does not have at the same place | reported; the second one is **STOP** |
| A branch ends before its turn is finished | b counts as 2.0 degrees, or as a if a is larger |
| The main line ends early (the current robot stops itself or fails) | reported; its finished half turns count; the tour is not flown again. A half turn without a value for a is left out, together with its branch, and named |
| Fewer than 18 pairs at the end | NOT DECIDED |

## 7. Hours, limit, interruptions

| | Usual (15 s per simulated second) | As in step 1 (13.4) | Slow (22) |
|---|---|---|---|
| ten plans (static, about 11 minutes each) | 1.8 | 1.8 | 2.0 |
| ten tours, about 592 simulated seconds each with branches | 24.7 | 22.0 | 36.2 |
| **together** | **26.5** | 23.8 | **38.2** |

Limit: **38 machine-hours**, plans, failures and cut-off starts counted. When it is reached before the tenth tour: NOT DECIDED; what is there is reported.
Longest single piece: one tour, up to about 760 simulated seconds, 3.2 hours (slow 4.6). Only this is lost when the process is ended from outside; the tour then starts again from its beginning, its old files are renamed, unread. The third interruption of a tour pauses the work. The values stay closed until the end; only the reading program opens them.
Memory: about 0.7 GB, for a short time up to twice that. Step 2 was stopped twice by low memory; this run should have a window of its own.

**Programs needed first, not written:** a launcher for new tours (the present one only repeats records), the comparison of main line and branch without a record, the table maker for new plans, the reading program with the look after five tours. Before the start: tests with made-up data, a main line that repeats a known tour of round 3 bit for bit, a second reader, a checksum.
The rule itself is written and tested (`aim_next_numbers.word`, `chance_test`).

## 8. Forecast before any run

LESS TWIST 60 %, NOT DECIDED 25 %, DOES NOT HELP 15 %. G about 0.4 (0.1 to 0.65). In about 4 of 10 half turns the twist gets larger. With the angle the mean square stays near 0.45 degrees squared.
**Strongest reason against:** in round 3, the last tours tried, the gain on paper is 0.40 with a range that reaches below 0, and it hangs on few turns.

## 9. What a success allows, and what not

It allows one sentence: "In ten new simulated tours half turns twisted less with this angle." It does not allow aiming in G4. For that the user would have to decide: a new practice round (P-209 allows none), an amended P-211 (the controller would no longer be unchanged), and the sentence at the top wherever G4 is named. **This test is not a practice round:** it has no pass mark for a tour, does not count for G4, and its tours cannot be used for one. Whether the user sees it the same way has to be asked.

## 10. Open before approval

1. The user's word: to run it, the hours, beside his other projects or not, and that it is not a practice round.
2. An independent review of this page and of the programs.
3. The numbers 887101 to 887199 were found in no `.md`, `.py`, `.sh` or `trials.json` file on any remote branch (2026-12-26). Other kinds of files were not searched; that must be done before the plans are made.
4. By its options the compiler takes these numbers directly; it has not been tried. The present table program adds 500000 to a tour's number and must not do so here.
