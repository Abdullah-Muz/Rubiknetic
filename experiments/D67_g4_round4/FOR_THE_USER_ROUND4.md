# Practice round 4 for G4: what I would like to start, and what may go wrong

*Answered by the user on 2026-12-27: P-281 to P-283. The text below stays as it was at `371a3d5c`; P-281 and P-282 hold the words he was shown.*

**What it is.** Ten complete simulated tours of the two arms, six random moves each, never used before. Before the scored test, drop tests and five tours with built-in faults still follow. Two things are new:

1. **Arm A aims.** Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot; it is meant to make the twist during a half turn smaller, it does not make the cube lie straighter.
2. **The drop check is more patient.** Before the robot stops because it thinks the cube has fallen, it looks again while its fingers are still as far apart as a cube is wide.

**Two words.** A *half turn* turns one side by 180 degrees. *Too large* means: the whole cube has twisted in the hand by more than 2.0 degrees.

**The rule.** All ten tours must pass. One failed tour, and the round has failed, even if it stops early. No finished tour is repeated or taken out.

**How likely is it?**

| | By a curve through 27 test turns | By counting alone (1 of 27 was too large) |
|---|---|---|
| The round passes (twist, and a guess for false alarms) | **about 8 in 10** (6 to 9½) | **about 1 in 2** |
| No half turn too large in the scored test | about 7 in 10 (3 to 9½) | about 1 in 4 |
| Both | about 1 in 2 (2 to 9 in 10) | about 1 in 8 |

**How good is the evidence?** Weak. In ten test tours the twist (its mean square) was 38 % smaller with aiming, but the true gain could be anything from 3 to 64 %. In three of the ten it was larger, and no turn came from too large to good. **A pass proves little:** ten of ten would still fit a robot that fails in up to 26 % of its tours.

**What may go wrong**
- **A turn twists the cube too far.** The most likely failure: the forecast behind the aiming is sometimes wrong.
- **A false drop alarm.** The older check once stopped a tour like these by mistake. Today's has not, but in 7 of 208 releases (moments when one hand lets go) only the second or third look was good enough. No tour has tested the patient check yet.
- **The computer breaks off.** The same command flies the broken tour again. Six starts are allowed, one is planned. After that, or after two breaks in the same tour that did not clearly come from outside my program, the round is "incomplete": not passed, the hours are lost.
- **The first test run shows a difference** from the earlier flight that it repeats, or in a plan the arms touch, come closer than 5 mm, or cannot reach a place. Then I stop and ask you.

**What it costs.** About 28 hours of computing (23 to 41). A break costs 2 to 3½ hours.

**What we would have to say openly after a pass:** the robot was tuned with the simulator's own knowledge of the cube, on the very number it is judged by; and round 3 was called the last practice round, and had passed.

**If it passes,** the new robot becomes the official one, and the scored test is the next question to you. **If it fails or stays incomplete,** nothing changes in the official version, and there is no further round by itself.

**One recommendation.** We know a better way to work out the angle after quarter turns. I would **not** use it now, only write its values down: nearly all its gain comes from the one turn that gave us the idea. **The price:** after a pass, today's numbers are fixed for the scored test.

**My questions**
1. May I start the test run, make the ten plans and, if both are good, fly the ten tours by these rules, **while your other project keeps running on the same laptop?** For a practice round you have allowed that once, for round 3. It changes the hours, not the results. If memory gets short my run waits, but it can also be killed by it, as in round 3.
2. After a pass I would write: "G4 passed in simulation: 20 of 20 clean tours and 10 of 10 fault tours. A clean tour has six random moves. Every grip in a handoff holds one layer only; this was narrowed after the second practice round. The third practice round was called the last, and it passed; after it two things were added, and a fourth round was flown: arm A aims, and the drop check is more patient. [the sentence under 1 above] A real robot would have to measure these angles itself; that has not been shown." This is for the scored test, not for this round. Is that right?
3. Do we fly with today's numbers, as I recommend?
