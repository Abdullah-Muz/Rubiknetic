# Why G4 tours fail: root causes from the stored records

2026-12-27. UNSCORED; offline; not reviewed by anybody yet. Labels: `FACT` (measured in the records), `INFERENCE`, `ASSUMPTION`, `PROPOSAL`. **Every rule here was found after the records had been seen.** Where a number was tested on tours that did not make it, this is said.
Sources: D10, PR2, PR3, the aiming flights of steps 1 to 3 with all sealed files, the straight-cube copies (P-233). Programs beside this page, results in `results/`. Settled earlier and only cited: D40, D41, D43, D51, `RELEASE_CHECK_RISK_2026-12-24.md`, `G4_SOURCE_OF_THE_CROOKED_CUBE_2026-12-24.md`.

## 1. Answers

1. **One cause stands behind nearly everything since D10: the cube lies crooked in the hand.** Twist, false drop alarm and one refused grasp all grow from it.
2. **The twist has a mechanism now.** The cube's own turning axis and arm B's roll axis are not parallel when B grips. The grip fixes the angle, the rolling hand swings it round, and the cube is dragged along.
3. **Aiming treats this cause, but by forecast.** Its goal is right. Its forecast of the cube's place is the weak part.
4. **Way 4 treats a symptom,** and is right to: the check starts too early when the cube is crooked, and waiting costs nothing.
5. **I see no reason not to fly the round.** It may still fail: about 1 in 10 by reckoning (0 to 28 %), about 1 in 2 by count alone (1 of 27 aimed turns was above 2.0).
6. **The table has a wrong rule for quarter turns.** It led to the largest twist of all (887114 t16). I recommend not to change it before this round, but to write the better angle down beside it.

## 2. What has failed so far

| Tour | Grip | What | Cause |
|---|---|---|---|
| D10 s28147 k13, s28148 k7, s28150 k5 | one, two, two layers | false drop alarm by the old check | arm A still pressed on a crooked cube (D40, D41). Check changed (P-198) |
| D10 s28149 carry 3 | one | cube lost | program error, a joint a whole turn off (D40). Repaired |
| D10 s28147 carry 2 | one | stand touched | route excluded (P-188) |
| PR2 s28153 t2, s28157 t8 | two | twist 2.16 and 2.26 | swinging axis (section 3) |
| PR2 s28151 t18 | two | twist 2.19, drift 1.39 | **a different one:** the cube was rolled by 1.55 degrees about the turn axis itself, and the grip straightened it |
| PR2 s28153 k7 | two | grasp check refused | crooked cube makes the grip too wide (D51) |
| Aiming 887114 t16 | one | twist 2.12 with the angle, 2.83 without | forecast wrong by 1.5 degrees, and the cube followed unusually fully |

PR3: none. **With one-layer grips and today's program, the twist is the only limit ever broken.**

**How close the others came** (one layer, 28 tours, largest passing value as a share of the limit):

| | Share | | Share |
|---|---|---|---|
| **twist of the cube** | **91 %** | jam stop, wrist torque | 55 % |
| **load at the release check** | **80 %** | tilt of the magnets | 52 % |
| re-centring | 67 % | turn in a handoff | 39 % |
| drift of the other layers | 64 % | slip in a turn | 38 % |
| width of arm B's grip | 62 % | angle error of a turn | 20 % |

**Thinnest after the twist: the release check.** Nothing else is above 70 %. (One value above that, pieces pressed at 76 %, belongs to the lost cube of s28149.) With two layers, twist, drift and grip width all stand at or above the limit; they stay out.

## 3. The twist

**The rule:** twist = 0.69 x (swing - 1) x (place of the cube - arm B's axis). The swing reaches 144 degrees in a half turn and 73 in a quarter turn; the cube trails behind the hand.

| Explanation, each tour foretold from the others (205 turns, one layer) | Half turns | Quarter turns | All |
|---|---|---|---|
| crookedness alone | 0.32 | 0.31 | 0.31 |
| the aiming table's rule: a fixed push per side, less a slope | 0.77 | 0.43 | 0.52 |
| the same with a push for every side and direction (20 numbers) | | 0.67 | 0.73 |
| **swinging axis** (7 numbers, full swing) | 0.77 | **0.80** | 0.75 |
| swinging axis, reached swing free (9 numbers) | | | **0.80** |

**Why I believe it and not only like it:**
- **Set by hand.** In P-233's copies the crookedness was changed on purpose, before this rule was thought of. In the quarter turn the twist answered at 138 degrees to the change. The rule says 126 (135 for a full swing), the old rule 180.
- **Old numbers, new tours.** Numbers from D10 and PR2 alone explain 0.77 of PR3 and the aiming flights.
- **Two-layer tours** were never used to fit: 0.80.
- **Arm B's axis is where the fit puts it:** side +x 0.30 and -0.32 degrees fitted, 0.34 and -0.49 measured after the turn. The other two sides agree within 0.35.
- **Control:** with the places of the cube swapped among like turns, 0.22 is left of 0.82.

**Shares** (half turns without the angle, mean square 1.04): a straight cube would take away 0.34 of it, parallel hands 0.19, both together 0.83. **What is left (0.17)** follows nothing I tried: not torque, slip, impulse, tracking or pad pressure (all below 0.3). It is partly the same again in both flights of a pair: some turns drag the cube along more fully than others (0.5 to 0.9). Why is open.

**Where I now disagree with earlier pages:** "a half turn ends at a fixed place, nobody knows why" (24 December): the place is arm B's roll axis. "The half turn itself is a cause" (D51, cause 5): it only swings further. "A straight cube brings 0.25": 0.34 by this rule and more flights; the range then given (0.09 to 0.38) holds it.

## 4. Aiming

| Where the rest with the angle comes from | deg² of 0.73 |
|---|---|
| **forecast of the cube's place** | **about 0.5** |
| goal of the table a little beside the axis | 0.07 |
| left over by the rule | 0.11 |
| about the turn axis itself, which aiming cannot reach | 0.08 |

- **Not the limit:** the 1.0 degree cut (3 of 27 turns), arm A's reach, slip in the grip (the cube follows by 0.93 on average).
- **The forecast loses its way during a tour:** miss 0.17 deg² at the first aimed turn, 0.40 later. That is why 38 % and not the 49 % of step 2, whose tours had no aimed turn before. Counting earlier aims would not help: a half turn wipes them out.
- **Where it goes wrong: at quarter turns.** The table uses one push for both directions. One quarter turn adds 0.287 deg² to the miss, more than any other step. With the swinging axis, learnt on the same old tours, it is **0.089** on 73 later turns. The whole miss would then be 0.23 instead of 0.31.
- **887114 t16:** the quarter turn before it (t14, F') was forecast wrong by 1.45 degrees. The table asked for 0.20 degrees where 1.52 were needed.
- **The three worse tours:** 887105 t10 lay almost right already, and the table moved the cube away by 0.7. In 887111 and 887115 the table asked for little (0.1 to 0.4) and mostly in the wrong direction. All three are forecast errors, no failure of the hand.
- **"No half turn came from above 2.0 to below":** only one of 27 was above at all. That says little either way.

**Would something else do better? All post hoc:**

| Idea | On the ten tours, reckoned | Can stored data decide? |
|---|---|---|
| new rule for quarter turns, old numbers | mean square 0.72 instead of 0.79; 887114 t16 about 1.9 instead of 2.5 | partly: the forecast yes, the gain no |
| three quarters of the angle | 0.58 instead of 0.63 over all 40 | no: too small a gain |
| aim only where much is asked | better in step 2, worse in step 3 | no |
| know the cube's true place | about 0.25 | yes, but it needs a camera |

## 5. The false drop alarm

**Chain:** crooked by about 1 degree **about arm A's approach axis** → a square cube is then wider between flat pads → arm A's fingers still press when they pass the fixed width of 57 mm → they carry part of the weight → arm B feels too little → stop.
- `FACT`: force with which arm A still presses against this crookedness: correlation 0.84 (114 releases after a carry). About the pads' normal: 0.15.
- `FACT`: low first looks: 9 of 15 releases with more than 0.75 degrees, 4 of 99 others. **s28166 handoff 13: 1.02 degrees.**
- `FACT`, new: the hardest release of all is in an aiming tour, 887114 handoff 11: arm A pulled the cube up by 2.3 N, and the load was low for **0.28 s**. The present rule went on, because a reversed load is looked at again.

**Way 4** does not touch the crookedness. It removes the wrong assumption that arm A has let go at 57 mm. **Can it hide a real loss?** Not a dropped cube: arm B's fingers would close. **But a normal width does not mean a good grip:** in D26 a grip 8 mm too short stood at 55.09 mm, a normal width. Way 4 would wait there and may then say "ok". So would the present rule.

## 6. Cause tree

| Link | Label | What would prove it wrong |
|---|---|---|
| handoffs and turns leave the cube crooked; the pads hardly straighten it | `FACT` (24 December page) | |
| crooked cube and tilted arm B → angle between the two axes | `FACT` | |
| → B's grip fixes the angle, the hand swings it round | `INFERENCE`, strong | the place of the cube during the roll, recorded: it must follow an arc |
| → arm A's grip yields, the cube stays turned | `INFERENCE`; arm B's wrist torque at the end of the roll points the same way (tried aside, about 0.3 to 0.4 explained) | a stiffer grip of arm A that does not lower the twist |
| → above 2.0 degrees if the axes are far apart **and** the cube follows fully | `FACT` for 4 of the 5 flights above the limit; s28151 is the fifth | |
| arm B tilts by 0.3 to 0.6 degrees, the same on each side | `FACT`; cause: joint friction of 1 Nm against a soft spring (`ASSUMPTION`) | arm B's axis read during the roll |
| crooked about the approach → arm A lets go late → low load | `FACT` as a connection, `INFERENCE` as a cause | releases with this crookedness and no late force |
| cube very crooked → it slides back slowly by itself | one case, see section 8 | |

**Verdicts:** aiming **treats the cause,** as far as the forecast is right. Way 4 **treats a symptom.** Neither makes the cube lie straighter; nothing in the robot does.

## 7. Both changes together

- **No conflict found.** Aiming turns the cube about the two axes that do not matter for the release. The crookedness that does matter was the same in PR3 and in the ten aimed tours (0.46 and 0.44), low first looks were not more frequent (8 of 46, 3 of 39).
- **One link remains:** both fail on a very crooked cube, and 887114 had both in one tour. If way 4 lets such a tour go on, its next turn is a risky one. A failure there should be read as "crooked cube", not as "aiming".
- Aiming makes the cube more crooked before a turn (0.53 instead of 0.40 deg²). Around 2 degrees in all, section 8 may begin.

## 8. Not looked at before

1. **A cube that turned by itself.** In s28165 (`TP_t18`) the cube turned by **1.18 degrees in arm A's hand within 12 s, while nobody touched it.** It had been the most crooked of all (2.1 degrees). Next largest of 1,138 such waits: 0.19. No criterion looks at this, and no forecast can know it.
2. **The turn axis itself.** A cube rolled about this axis is straightened by the grip (s28151). With one layer at most 0.8 degrees so far. Aiming does not touch it.
3. **A step in the check of the grip:** width says nothing about depth (section 5).

**What the records cannot answer:** where cube and arm B's axis are **during** the roll (only before and after); forces between the pieces; peaks shorter than 5 ms; why some turns drag the cube along more fully; whether another grip force or pad would change the 0.69; anything about real arms, whose joints bend.

## 9. How likely is a turn above 2.0 degrees?

| `INFERENCE`, ordinary tours | 10 tours | 24 full tours (scored run) |
|---|---|---|
| without the angle | 31 % (10 to 53) | 59 % (23 to 83) |
| **with the angle, as in the ten tours** | **11 %** (0 to 28) | **25 %** (0 to 55) |

Quarter turns add nothing visible (0 of 101 above 2.0). Half turns before arm A's first receive are not aimed and keep the old risk. These are the odds of the twist only.

## 10. Before the round: at most five things (`PROPOSAL`)

| | What | Machine-hours |
|---|---|---|
| **1** | **Record what is missing,** for every turn and every tour: place of the cube **and** arm B's axis in arm A's hand at the end of `TA`, at the end of the grip, at a quarter, half and three quarters of the roll, at its end before the fingers open. Only written down, never read by the robot. It must be in the program before that is fixed; proof run A then shows that no motion changed | 0 |
| **2** | **Fly the table as it is, and work out the angle of the new rule beside it.** It follows from the plans alone, so it can be committed before the first tour without touching the robot. The evidence of P-271 belongs to the present table. A change now would be a third untested change. If the round fails by a forecast error, the better table is ready and has been watched | 0 |
| **3** | **Take 887114 for proof run A, not 887105.** Same purpose, but it holds the hardest release and the largest twist on record. It is longer (627 simulated seconds instead of 442) | about 2.4 instead of 1.7 |
| **4** | **Fix now how a failed turn is read:** forecast error (cube more than 0.5 degrees from the forecast), unusual drag (more than 0.85 followed), roll about the turn axis (more than half of the twist), or slid by itself (more than 0.3 degrees while arm A holds alone). Otherwise "not explained" | 0 |
| **5** | **Judge every waited release by the cube's place in arm B's hand** (1 mm and 2 degrees against the plan), not only by finger force and width | 0 |

**After a failed round, or for the scored run, first in the list:** the new rule for quarter turns, on development tours, about 20 hours. In the long run the cube's place has to be measured, or the cube straightened. Both are outside this round.
**A guard** ("stop aiming when the forecast is unsure") is not worth it: the forecast does not know when it is wrong.

## 11. Limits of this page

One person, one day, all data seen. The rule was found among several tries (whether the twist can be foretold from arm B's wrist torque before the roll: no; whether the arms' joint sensors forecast the cube's place better than the table: no). These two tries were made aside and are not in the programs here. Copies of a tour are not independent of it; ranges draw whole tours. The odds in section 9 rest on 27 aimed turns. Nothing was simulated.
