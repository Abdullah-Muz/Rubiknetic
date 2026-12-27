# Practice round 4 for G4: what I would like to start, and what may go wrong

**Draft for you, 2026-12-27. Nothing has been started.** You have approved the preparation only. This page needs your yes before the first tour.

**What it is.** Ten complete simulated tours of the two arms, six random moves each, with cubes never used before. It is the last rehearsal before the scored test. Two things are new in the robot:

1. **Arm A aims.** Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot; it is meant to make the twist during a half turn smaller, it does not make the cube lie straighter.
2. **The drop check is more patient.** Before the robot stops because it thinks the cube has fallen, it looks again while its fingers are still as far apart as a cube is wide.

**The rule.** All ten tours must pass. One failure, and the round has failed. No tour is repeated or taken out. If the computer breaks off, the same command goes on; a program decides by fixed lines whether that is allowed.

**How likely is it?** Two ways to reckon, and both are honest:

| | By a curve through the 27 aimed half turns | By counting alone (1 of 27 was too large) |
|---|---|---|
| This round passes | **about 8 in 10** (6 to 9½ in 10) | **about 1 in 2** |
| No half turn is too large in the scored test | about 7 in 10 (3 to 10 in 10) | about 1 in 4 |
| Both | about 1 in 2 (2 to 9 in 10) | about 1 in 8 |

These are the odds of the twist only. Other things can fail, too.

**What may go wrong**
- **A turn twists the cube too far.** That is the most likely failure. The aiming works with a forecast, and the forecast is sometimes wrong.
- **A false drop alarm.** It has not stopped a tour with today's grip, but it has come closer than it looks: in 8 of 226 releases the first look saw too little weight, and only the second or third was good enough. The more patient check is made for this, but no tour has tested it yet.
- **The first test run shows a difference.** Then there is no round, and I come back to you.
- **In a plan two parts of the robot come closer than 5 mm or touch, or arm A cannot reach its place with the small angle.** I check this before the tours. Then I stop and you decide.

**What it costs.** About 28 hours of computing (23 to 41) in a window of its own; you can go on working. Told before: 34 to 38. A break costs at most one tour, about 2 to 3½ hours.

**What we would have to say openly after a pass:** the robot was tuned with the simulator's own knowledge of the cube, on the very number it is judged by. And round 3 was once called the last practice round.

**If it passes:** the new robot becomes the official one, and the scored test is the next question to you. **If it fails:** nothing has changed in the official version. There is no fifth round by itself. I look for the cause and ask you.

**One point I recommend, and you may decide otherwise.** We have found a better way to work out the angle after quarter turns. I recommend **not** to use it now, only to write its values down beside the round. Nearly all its gain comes from the one turn that gave us the idea; on round 3's tours it is no better. **The price:** if the round passes, today's numbers are fixed for the scored test, and a better table later would need another round.

**My questions**
1. May I start the first test run and, if it is good, the ten tours, by these rules?
2. Is the wording for a pass right (`CLAIM_ROUND4.md`, section 1)?
3. Do we fly with today's numbers, as I recommend?
