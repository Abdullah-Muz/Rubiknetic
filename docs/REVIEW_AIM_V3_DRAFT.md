# Review: aiming, ten new tours (`DRAFT_AIM_V3_NEW_TOURS.md`, `AIM_STEP2_EXPLAINED_AND_NEXT.md`, `9a2bea7b`)

2026-12-26. DEVELOPMENT; UNSCORED. Independent reader; paper and records only, no simulation, nothing of the author changed. Labels: `FACT` (read or recomputed), `INFERENCE`, `PROPOSAL`. No answer of the user is claimed beyond the log.

## CHANGES NEEDED FIRST

The idea of the test is right: same numbers, new tours, record and angle from the same moment. My own program confirms the main numbers. **But the user would decide on a picture that is not complete:** three points must change (1 to 3), four more should (4 to 7).

## Findings by weight

### 1. HIGH: the angle may cause a turn above 2.0 degrees, and the word could still be "LESS TWIST"
In step 2 a turn above 2.0 degrees with the angle was a hard stop: STOP at once. In the draft such an event is only "reported" the first time; the second one is STOP. That is exactly the failure that aiming should prevent, and the only kind of twist that G4 counts. The page does not say that this rule was softened.
**Change:** a turn above 2.0 degrees with the angle, where the same turn without it stayed below, is STOP, or at least rules out "LESS TWIST". (`INFERENCE`: rare; the largest value so far is 1.08 measured, 1.49 on paper.)

### 2. HIGH: the test flies what G4 would not fly
The main line is the current robot; the angle is flown in single copies. So even after a success nobody knows how a whole tour with every half turn aimed behaves, although this is what a practice round would need. The page says so in one sentence, but does not offer the other way round:
**Turned round:** the main line flies **with** the angle at every half turn, and the copy flies **without** it. Same pairs, same rule, same hours, and in addition ten whole tours with aiming: handoffs, drop checks, one aim after another.
- Price: the comparison is no longer exactly today's robot, because the tour before it was aimed. By the author's own numbers this matters little: a half turn passes on only about 0.18 of a change of the start.
- The by-catch (more turns of today's robot) becomes weaker.
**Change:** put this option on the page, choose with a reason, and let the user see the difference.

### 3. HIGH: what the whole way can bring is not said
The user reads "risk one in two falls to one in ten". That holds for the twist alone. **The false drop alarm (P-227, about 23 % in 20 tours) stays.** A rough reckoning (`INFERENCE`, with the author's chances):

| | Chance that neither known danger strikes the scored run |
|---|---|
| today's robot, now | about 0.4 (0.32 to 0.48) |
| with aiming, if everything before it works | about 0.7 |
| **the whole way with aiming,** falling back to today's robot if it fails | **about 0.55** |

(0.60 for "less twist" x about 0.84 for a new practice round x 0.70, plus 0.40 and 0.10 x 0.40 for the ways back.)
So about 27 + 24 to 28 machine-hours, new programs, two reviews and weeks buy roughly **15 points,** not 40. That may be worth it; the user should see this number.
**Change:** add such a table. Add the missing option: **the drop check.** If a new practice round comes at all, a repair of the false alarm could be tried in the same round.

### 4. MEDIUM: the word hangs on how many large turns the ten tours happen to hold
With the angle the twist is about the same whatever it was before (mean square 0.43 to 0.47). So G mostly measures how large the twists **without** the angle are. Own simulation with round 3's turns (6,000 draws):

| Share of turns above 1.0 degree in the ten tours | "LESS TWIST" |
|---|---|
| lowest third | **16 %** |
| middle third | 90 % |
| highest third | 100 % |

If only turns below 1.3 degrees came up, the test would end at the look after five tours in 39 to 76 % of cases, with "DOES NOT HELP", although the angle works as always.
**Change:** (a) say it in plain words; (b) report the mean square **with** the angle beside today's 0.94 in the first line; (c) if fewer than, say, a quarter of the turns lie above 1.0 degree without the angle, "DOES NOT HELP" should read "NOT DECIDED: too few large turns". That is to be fixed now. The same holds for the look after five tours.

### 5. MEDIUM: the explanation is good, but two sentences go too far
- **"The plan cannot tell which turns will twist little."** The author's own result file says otherwise and the page leaves it out: the angle that the plan asks for goes with the size of the recorded twist, correlation **0.83** in the 13. I get 0.62 in round 3 and **0.67 over all 35 turns** with numbers from other tours. Wanted below 0.6 degrees: 0.58 degrees of twist on average; above: 1.35.
  On the 13 (seen data) aiming only from 0.6 degrees on would have given G 0.60, 0.18 without the three, and **no turn worse**. The author's paper table shows no gain in G for this option (0.40 against 0.40), and choosing it now would be picking. So option A may stay. The sentence must go, and option C deserves a fairer line: "same gain on paper, probably fewer worse turns".
- **"The angle works too strongly about the pads' normal: 1.57 instead of 1.18."** That is counted per degree **sent**. Per degree that the cube **really moved** the answer is the same on both axes: 1.33 across, 1.32 about the normal. The difference comes from the cube following the hand by 0.77 and 1.23. So the row "the cube does not follow the hand: ruled out" and this row contradict each other in part.
- **"About 90 % as the main cause"** is too sure. The "own rest place" of a turn is worked out from the two flights that it should explain, and these two give places 0.32 degrees apart, as much as the error it is meant to show (0.34). It is a good description, not a tested cause. I would say "most likely".

### 6. MEDIUM: hours
- **The plans take twice as long.** Round 3's ten plans took 14.8 to 27.5 minutes each, **3.4 hours** together, not 1.8 (11 minutes was round 2). Together then about **28 hours usual, about 40 slow.**
- The rest is plausible: step 2 needed about 13.4 seconds per simulated second, without the lost hour.
- **A cap of 38 hours is not sensible if 40 is the slow case.** A slow machine would work for some 35 hours and then end NOT DECIDED, because the tenth tour may not start. At usual speed the cap leaves about 8 hours for interruptions; step 2 lost more than one hour in 5.7.
**Change:** cap 44 hours, **or** a rule after the third tour: if ten tours cannot be reached, stop then.

### 7. MEDIUM: more was dropped than the page says
It says openly that the condition which failed is no longer a condition. Two others were dropped too: the slope, and "G above 0 whichever tour is left out". I tried whether that matters: in 0 of all made-up successes would the second one have failed, and none hung on one tour for more than half. **So the rule is not weaker because of it,** but the page must say it, with this result.

### 8. LOW
- "Half the gain" on the page means: half of the turns answer fully, the others not at all. If instead every turn answers half as strongly, "LESS TWIST" comes out in nearly 100 % of cases, because a weaker angle overshoots less. If it answers a quarter **more** strongly than so far: 18 % with round 3's turns. The danger is too much, not too little.
- "In very roughly 1 of 10 cases instead of one in two" is right for G = 0.4, but only for the twist (point 3).
- Say what "ten new tours" are not: they are picked to hold at least two half turns (2.7 on average; the general average is 2.0). That is fine for pairs, but no rate per tour follows from it.

## How often each word comes out (own program, look after five tours included)

| Case | True G | Less twist | Not decided | Does not help or ended early |
|---|---|---|---|---|
| the angle changes nothing at all | 0 | 0 | 0 | 100 |
| angle in a random direction (does harm) | -0.3 to -1.4 | **0 to 1** | 0 to 5 | 95 to 100 |
| as on paper, round 3's turns / all tours | 0.43 / 0.64 | 68 / 100 | 26 / 0 | 6 / 0 |
| every turn answers half as strongly | 0.50 / 0.53 | 100 / 100 | 0 | 0 |
| a quarter too strongly | 0.19 / 0.55 | 18 / 94 | 43 / 5 | 39 / 0 |
| only turns below 1.3 degrees | -0.29 / 0.08 | 1 / 7 | 6 / 42 | 93 / 51 |

For swaps by lot the author has 5 to 6 % "less twist"; the chance test allows at most 5 % by its construction, so I did not repeat it. His 68 / 100 % and the 60 % forecast (0.55 / 0.30 / 0.15) I get too.
**Is the rule fair? Yes** against false success: harm or no effect practically never pass. It is honest that step 2 would fail by it too (0.109, confirmed). Its weak side is point 4.

## The tours

- **The choice is free of bias** (`FACT`, repeated): the first ten numbers from 887101 on with two half turns give the same ten move lists and 27 half turns.
- **Not used before:** searched on all 48 remote branches in programs, texts, tables, patches and the result files of the `D*` and `E9*` folders, also as 1387101 and so on. No hit but the draft itself. Hits elsewhere were decimals such as 0.887101. The number ranges in programs end below 887000. Not searched: binary files.
- **The replacement rule is safe:** it works before the first simulation, by reach and gaps only. One sentence is missing: it slightly favours tours with room. Report how many were replaced.

## Is it worth the hours?

`INFERENCE`, my view: **yes, but only if the user is willing today to allow a new practice round and a changed claim.** If not, the test answers a question without use, and stopping is the honest choice. It is better than changing the angle now (options B, C) and better than going straight into a practice round, **unless** point 2 is taken up: ten tours flown with aiming would come close to one.
The page asks the user for this in its last lines. It should be the **first** question.

## Recomputed / not checked

**Recomputed with own code:** G 0.490, -0.115 without the three, 8 of 13, mean sizes 0.79 and 0.59, the chance test, the answers per axis, the ten tours, all chances above, plan times.
**Taken from the author's functions:** collecting the turns and the fixed numbers for leaving tours out.
**Not checked:** the drawn-anew chances of 17 and 11 %; the pattern on side +x; the seconds per tour; his tests were read by name only; the programs for new tours do not exist yet. The reckoning in point 3 is rough and takes the dangers as independent.
