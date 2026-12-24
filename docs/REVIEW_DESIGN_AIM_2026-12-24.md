# Review of `DESIGN_AIM_V1.md` (`fa775faa`): aiming arm A's hand before a half turn

2026-12-24. Records and paper only; no simulation. I neither had the idea nor wrote the page. **The user has not said whether aiming may be tried; this review claims no answer.** Labels: `FACT` (recomputed by me), `INFERENCE`, `PROPOSAL`.

**Verdict: READY WITH CHANGES.** The evidence is better than the page says. Three things must change before programs are written: the rule for the word (A), what is reported (B), and what the user is asked first (C).

## 1. The evidence

**All numbers are right** (`FACT`, own code from the records, every step kept in room axes, hand directions from the plans):

| | Page | Mine |
|---|---|---|
| slope; push at +x, +y, -y (from D10 and PR2) | -1.18; (y 0.55, z -0.42), (x 0.18, z -0.80), (x -0.65, z 0.34) | the same |
| kept through a pair of handoffs | 0.46, 0.89, 0.84 | the same |
| paper gain on the 13; on all 19; without the three largest | 0.49; 0.44; 0.19 | the same |

**It survives the shuffle tests.** PR3, numbers from D10 and PR2; "best of 15" allows for fifteen tries:

| What is shuffled | 13 half turns: 95 % stay below | As good as 0.49 | Best of 15 tries as good |
|---|---|---|---|
| same angles, other direction per tour | 0.26 | 0.4 % | 4 % |
| angle of another half turn on the same side | 0.37 | 0.1 % | 1 % |
| sides exchanged when learning | 0.40 | 0.2 % | below 1 % |
| twists exchanged when learning | 0.20 | 0.2 % | below 1 % |

For all 19 the results are as clear. Drawing whole tours of both rounds gives 0.44 (-0.14 to 0.62) for the 13 and 0.40 (-0.03 to 0.58) for the 19; at least 0.25 in 84 and 81 %.
**What no shuffle can show:** the calculation takes the fitted slope for the true one, and the form of the rule was chosen with PR3 in view. With a true slope of 0.6 instead of 1.18 the gain is 0.35, with 0.3 it is 0.20.

**"Twist = after minus before": is it regression to the mean?**
- Not the usual kind. That comes from measuring errors, and these poses are exact.
- But the slope of about -1 says only this: **where the cube ends hardly depends on where it starts** (slope of the end on the start -0.18 and -0.04).
- The push per side also shows without any subtraction: one fixed end place per side, learnt on D10 and PR2, explains **0.63** of the crookedness after the half turns of PR3 (other way 0.75). With sides shuffled that happens in 0.06 %.
- So the plain statement is: **a half turn turns the cube to a fixed place per side. Aiming puts it near that place beforehand.** That leads to finding B.

## 2. Does P-233 support it as a cause?

**Yes, clearly, for direction and slope; roughly for size.** `FACT`: I learnt slope and push without the three tours of P-233 (30 half turns, slope -1.08) and predicted its copies.

- The numbers explain **0.65** of the mean square twist of the 16 set copies of the four half turns.
- Own slopes: -1.04, -1.42, -1.28, -0.76; quarter turn -0.59.
- The push at a straight start points mainly to the side the numbers say. Its size does not always fit: s28154 t6 1.15 instead of 0.65 degrees.

**Limits:** four half turns, picked for being large; each was moved only along its own crookedness, never across it; set by hand, not by a grip.

## 3. The experiment

Branch point, the one change, step 1 before step 2, and the hours are sound.

- **Branch point:** right. The hand is empty, and record and branch share one state. The re-centring that turns the hand back gives up above 5 mm; with the aim I get at most 3.4 mm in the 13. In new tours up to 5.6 is possible (largest error so far 2.6 plus 3.0). Then the cube would **not** be brought back. `PROPOSAL`: "re-centring skipped" becomes a hard stop.
- **Hours:** PR3 needed 13.4 to 20.3 s per simulated second beside the other project. So 9.2 usual and 13.6 slow is right.

**A (HIGH). The rule can say "less twist" although the idea is wrong.** My made-up runs with the page's rule:

| Case | Less twist | Not decided | Does not help | Stop |
|---|---|---|---|---|
| as on paper | 98 | 2 | 0 | 0 |
| half the slope | 61 | 36 | 3 | 0 |
| no effect, scatter 0.15 / 0.3 degrees | 0 / 0 | 4 / 4 | 91 / 71 | 5 / 25 |
| no effect, the unexplained rest falls anew | 2 | 11 | 77 | 10 |
| **the angle does nothing, but any other change of the grip makes twists 20 % smaller** | **76** | 24 | 0 | 0 |

- A dead idea is found well. **An effect that has nothing to do with the direction of the aim is not told apart,** because only sizes are compared.
- `PROPOSAL`, second condition for "less twist": over all 13 branches the change of the twist is set against the **measured** change of the start, both axes. The slope must be below -0.4 with its whole 95 % range. In my runs: met in 100 % as on paper, 56 % with half the slope, 0 % in the case in bold. It needs no further run and rests on all 13, not on three.
- **Three turns:** leaving out one tour is not enough protection, because two of the three lie in s28169. `PROPOSAL`: G without the three must be above 0; otherwise the word is "NOT DECIDED". Both conditions together leave 78 % as on paper and 41 % at half the slope.
- **The reverse error** (idea right, word wrong): if the cube follows only about one axis, G gets small. So step 1 reports both axes, about the pad normal and across. The weighted mean of all four branches can hide an axis that does not follow.

## 4. What is really gained, and the rules

**B (HIGH). The twist gets smaller, the cube does not get straighter** (`FACT`, on paper, 13 half turns, mean square across the approach, degrees squared):

| | Record | Aimed |
|---|---|---|
| crookedness before the turn | 0.37 | 0.39 |
| **twist in the turn** | | **0.49 less** |
| crookedness after the turn | 0.57 | 0.50 |

G4's limit of 2.0 degrees counts the twist in the turn. Aiming moves a part of the movement from the turn into the handoff before it. That may be a real gain for this limit. It is not a cube that lies better in the hand. The page does not say so. Reported must be: crookedness before the turn, after it, and after the next handoff, record against branch.

**The letter:**
- P-16 speaks of forces **in the model** that know the target. Aiming adds none.
- `CLAUDE.md` bans "layer-level or target-aware alignment forces" and state injection during evaluation. The hand's place is a planned command, nothing of the running simulation enters, contact alone moves the cube. **Allowed by the letter.**
- There is a precedent for "true state in learning, only real signals in use" (P-146, D3).
- P-211 (a) says that the controller code is unchanged. It would have to be amended.

**The spirit is touched twice:** the numbers come from the true cube pose, and the aim is made for the very quantity that is scored.

**What a strict outside reader would say:** "The controller was tuned with the ground truth of the simulator in which it is scored, and tuned to the scored number: it sets the cube crooked so that the turn looks calm. No robot has measured these numbers, and your own camera test did not pass."

**Sentence for every text** (`PROPOSAL`):
> "Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs, not measured by a robot. It makes the twist during a half turn smaller; it does not make the cube lie straighter."

The user's own word is needed; the standing approval is not enough.

## 5. Are 9 to 14 hours well spent?

**C (HIGH). Only if the user would accept what comes after a success:** a new round (P-209 allows none), a changed controller and a changed claim. If not, the result changes nothing and the hours are lost. `PROPOSAL`: ask this **before** the first run, with these numbers:

| My own chances (`INFERENCE`) | |
|---|---|
| the cube follows the hand (step 1) | 80 % |
| "less twist in seen tours", with my two conditions | 55 to 60 % |
| a new round confirms at least 0.25 | **45 %** (page: 35 %) |

- I am a little above the page because the push shows in the ends, survives the shuffles and predicts P-233's copies. I stay below one half because of the grip, one aim following another, and 20 half turns per round.
- Even then G4 is not safe. Aiming does nothing about the false drop stop (P-227), and the page gives no risk of a turn above 2.0 degrees with aiming. **That number is missing** and belongs in the question. In the records 2 of 37 half turns lie above 1.7 degrees, none above 2.0.
- **Step 1 alone is the better buy:** about 3 hours (4.2 slow) for the largest unknown. `PROPOSAL`: the user decides about step 2 after it.

## 6. To change before the programs are written

1. **A:** the two further conditions for "less twist": slope of the measured change, and G without the three turns above 0.
2. **B:** the table before / during / after the turn and after the next handoff, and the sentence of section 4.
3. **C:** the question says what a success would require, and gives the risk above 2.0 degrees with aiming.
4. Step 1 reports both axes; "re-centring skipped" is a hard stop.
5. MEDIUM: section 8 calls the rule one "without a known cause". Say instead what is known: the half turn ends at a fixed place per side; why is unknown.
6. LOW: whether the cube with an aim gets closer to the plan's gaps was not calculated. Do it in the static check before the trial (P-239).

## Not checked

Whether the hand reaches the turned target; the programs, which do not exist; two-layer grips; the chances table of the page with my own code (mine is a separate one and gives 98 instead of 85 % "as on paper", because I drew less uncertainty).
My first run gave other numbers, by two mistakes of mine: the hand's 180-degree flip, and one tour that lost the cube in a carry. Both were found by comparing with the author's code and corrected. My scripts are only in my scratch folder.
