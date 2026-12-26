# Aiming after step 2: what happened, and what could come next

**2026-12-26. DEVELOPMENT, UNSCORED, on paper; not reviewed.** Base: P-256, P-257, `results/REPORT_aim_step2_2026-12-26.json`. Numbers: `aim_data.py`, `aim_next_numbers.py`, `results/aim_next_numbers_2026-12-26.json`. The result of step 2 stays **NOT DECIDED**. Its 13 half turns are seen data; nothing here confirms anything.

**REPLACED by `AIM_NEXT_FOR_THE_USER_V2.md` (2026-12-26, after the review `82866a05`, CHANGES NEEDED FIRST).** The text below is unchanged and partly wrong; the new page says where.

> Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot; it is meant to make the twist during a half turn smaller, it does not make the cube lie straighter.

## 1. In short

1. **What happened.** With the angle, a half turn twists by about 0.6 degrees on average (0.2 to 1.1), whether it twisted a lot or a little before. Large twists fall, small ones rise.
2. **Why.** The fixed numbers miss the right angle by about 0.5 degrees per turn. That is far better than nothing when a turn would twist by 1.5 degrees, and useless when it would twist by 0.3.
3. **Recommendation (PROPOSAL):** test **the same numbers, unchanged, on ten new tours.** About **27 machine-hours** (slow 38), limit 38.
4. **What I expect:** less twist 60 %, not decided 25 %, does not help 15 %.
5. **What a success is not:** a passed G4. After it a new practice round (against P-209) and a changed claim (P-211) would still be needed.

## 2. Why the small turns got worse

**FACT** (degrees; "forecast" was printed before the first run):

| Half turn | Record | Forecast | With the angle |
|---|---|---|---|
| s28169 t18 | 1.75 | 1.18 | 0.76 |
| s28164 t6 | 1.40 | 0.66 | 0.43 |
| s28169 t2 | 1.32 | 0.60 | 0.41 |
| s28171 t14 | 1.03 | 0.55 | 0.50 |
| s28163 t8 | 0.94 | 0.68 | 0.28 |
| s28171 t10 | 0.89 | 0.43 | 0.20 |
| s28164 t2 | 0.72 | 0.59 | 0.41 |
| s28169 t16 | 0.58 | 0.47 | **0.98** |
| s28166 t4 | 0.38 | 0.46 | **1.08** |
| s28171 t2 | 0.37 | 0.74 | **0.85** |
| s28167 t2 | 0.36 | 0.35 | 0.33 |
| s28163 t4 | 0.35 | 0.93 | **0.87** |
| s28169 t6 | 0.17 | 0.31 | **0.63** |

- The forecast was right about better or worse in 12 of 13. It named four turns that would get worse; all four did. The fifth is s28169 t16. **Its merit is limited:** the forecast knew the recorded twist of each turn. A plan alone could not have named them.
- It missed the size by 0.26 degrees on average. The seven largest came out better than forecast. Of the five that got worse, three came out clearly worse than forecast, one a little, one a little better.

**The explanations, tested:**

| Explanation | What the numbers say | How sure |
|---|---|---|
| **The numbers are too coarse for small twists.** A turn twisted little because the cube happened to lie near its rest place already. The table did not know that and moved it away | The cube's place before the turn is missed by 0.33 degrees, the turn's own rest place by 0.34, the hand's effect by 0.20 (root mean square). The aimed size does not depend on the recorded size | **about 90 %** as the main cause |
| **The angle works too strongly** about the pads' normal | The twist answers with 1.57 degrees per degree there; 1.18 was planned. Four of the five worse turns overshot in just this direction. With the planned strength G without the three largest would have been about 0.17 instead of -0.11 | about 65 % as a second cause; it does not explain everything |
| The condition was unfair, because it leaves out exactly the turns with the largest recorded twist | Only in part. By my error model it fails in 17 of 100 cases although the idea works; so bad as here in 11 | the failure is unlucky, not impossible. It is no excuse: the result stands |
| Chance in the replay | No. The same turn flown twice gave the same result | ruled out |
| The cube does not follow the hand | No. 0.96 of the angle on the whole, never against the hand | ruled out as main cause |
| The limit of 1.0 degree | It touches three turns only, all of them large | ruled out |
| The rest place depends on more than the side | On side +x, turns of D, F or U rest 0.26 degrees off the table (7 turns), L or R 0.21 the other way (5 turns, wide scatter) | **a late find, one of many patterns looked at.** No cause known; used nowhere |

**What the 13 turns cannot tell:** whether the gain holds in new tours (these tours were known when the rule was made); whether a smaller angle would be better; whether the +x pattern is real; what happens when every half turn of a tour is aimed; anything about drops.

**Does it matter that small turns get worse?** For G4's limit hardly: it is a turn above 2.0 degrees that fails, and 0.4 growing to 1.0 is no failure. For the claim it matters: "makes the twist smaller" is true on the whole, not for each turn.

## 3. The options

G = part of the mean square twist that goes away. On paper, with numbers from other tours only, the answer strength measured in step 2 put in.

| Option | Round 3 (19 turns) | All 18 tours (35 turns) | Danger of fitting to seen turns |
|---|---|---|---|
| **A. Same numbers** | 0.40 (-0.13 to 0.63) | 0.58 (0.41 to 0.70) | **none new** |
| B1. Three quarters of the angle | 0.47 | 0.58 | high: chosen because of the 13 |
| B2. Half the angle | 0.43 | 0.49 | high |
| B3. Less about the pads' normal only | 0.47 | 0.58 | high |
| B4. New numbers from all three rounds | 0.44 | the rows above already use them | middle: more data, but round 3 was looked at many times |
| C. Aim only where the plan asks for at least 0.4 / 0.6 / 0.8 degrees | 0.33 / 0.40 / 0.34 | 0.57 / 0.55 / 0.49 | high: the border would be picked now |

**INFERENCE: no change is visibly better than the same numbers.** The differences (at most 0.07) are far smaller than their uncertainty. C sounds natural, but the plan knows the start and the rest place only to 0.3 degrees each; it cannot tell which turns will twist little.

| | A. Same numbers, new tours | B or C, new tours | D. Straight into a practice round with aiming | E. Stop aiming |
|---|---|---|---|---|
| Machine-hours | **27** (slow 38) | 27 (slow 38) | 24 to 28 | 0 |
| Clear answer about aiming | about 75 % | about 75 %, but a failure leaves the next variant open | **hardly:** round 3 passed 10 of 10 without aiming, so a pass proves nothing about it | none; stays NOT DECIDED |
| P-209 (no fourth practice round) | not touched, if the user agrees that this test is not one. Needed later | same | must be changed now | stays |
| P-211 (claim, unchanged controller) | must be changed only if aiming enters the robot | same | must be changed now | stays |
| What it costs otherwise | programs and a review first; then, after a success, a practice round and weeks | same, plus the question "why this variant?" | the claim is changed before anybody knows whether it helps | the final test keeps today's risk, about one in two; 15 to 80 % fits |

Both variants side by side in A (one more branch per turn) would cost about 6 hours more. It could not tell them apart, so it is left out.

## 4. Recommendation

**Option A.** It is the only one that asks the open question, whether the rule holds in tours nobody has seen, without a new choice made after looking. Every new tour is flown as the current robot flies it; at each half turn a copy flies the same turn with the angle. So chance between tours falls out.

| Tours | Hours, usual (slow), with plans | "Less twist" if the gain is as in round 3 / as in all tours | if half as large | if there is none |
|---|---|---|---|---|
| 6 | 16 (23) | 30 / 86 % | 12 / 32 % | 4 % |
| 8 | 21 (31) | 53 / 98 % | 21 / 53 % | 5 to 6 % |
| **10** | **27 (38)** | **68 / 100 %** | 28 / 64 % | 5 to 6 % |
| 12 | 32 (46) | 79 / 100 % | 30 / 71 % | 5 to 6 % |

My 60 / 25 / 15 % weighs these cases by my own judgement (**ASSUMPTION**): 55 % for one of the two full gains, 30 % for half the gain, 15 % for none.

**What each outcome would mean:**

| Word | Meaning | What the user decides then |
|---|---|---|
| LESS TWIST IN NEW TOURS | the rule holds beyond the tours it was made on. If G is about 0.4, the twist alone would fail the scored run in very roughly 1 of 10 cases instead of about one in two (two guessed curves say 4 and 14 %). Drops are not in this number | practice round and changed claim, or the current robot |
| DOES NOT HELP | aiming is finished in this form | current robot, or another repair |
| NOT DECIDED | a gain, if any, is small | I would then advise stopping |

**A by-catch, whatever comes out:** about 27 more half turns and 25 more quarter turns of the current robot. Today's estimate of its risk rests on 37 half turns.

The draft: `DRAFT_AIM_V3_NEW_TOURS.md`.

## 5. What the user would have to decide

> We found that the aiming angle makes big twists smaller and small ones somewhat larger. Whether it helps in tours we have not seen, we do not know. I suggest ten new tours with exactly the same angle rule. It takes about 27 hours of computing, at most 38, spread over several days beside your other projects. It is a test, not the practice round you excluded. If it works, you would still have to allow a new practice round and a changed claim before G4 could use it. Shall I prepare and run it?

*No answer exists.*

## 6. Not done, not checked

No simulation. The plans of the new tours are not made, so reach, gaps and angles for them are unknown. The programs for new tours are not written (draft, section 7). The model is linear and was partly measured on the 13 turns themselves. Nobody has reviewed this page.
