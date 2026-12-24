# Where does the crooked cube come from?

2026-12-24. DEVELOPMENT; UNSCORED. Only the records of D10, PR2 and PR3 were read; no simulation. Labels: `FACT` (measured in the records), `INFERENCE`, `PROPOSAL`. No plan, no decision, no answer of the user: P-234 covers pressing only, and anything else needs his word.
Scripts: `docs/crooked_cube_2026-12-24/`. "Crooked" = how far the cube is turned away from its straight place in arm A's hand, in degrees. Room axes: x towards arm B, z up. Ranges are 95 %, from drawing whole tours.

## In short

1. **The crookedness is carried along and grows.** About 0.5 degrees at the first turn, 1.0 from the fourth turn on. The pads hardly straighten the cube at a handoff.
2. **Each pair of handoffs adds a nearly fixed amount,** the same in D10/PR2 and in PR3, up to 0.6 degrees about the vertical axis. A good part is a movement of the hands against each other, which the arms' own joint sensors see.
3. Taking this fixed amount away would remove **about 40 to 50 % of the crookedness** (tested on tours that did not make the numbers).
4. **But that would not make the half turns better; by the numbers it makes them worse.** A half turn twists the cube towards a fixed place about 0.7 degrees away from straight, and this place differs by side. **Straight is not the best start.**
5. **This concerns pressing and P-233 too:** a perfectly straight cube would take about **0.25** (0.09 to 0.38) of the mean square off all 37 half turns, not 0.53. The 0.53 holds for the four turns that were picked for being large.
6. The records point to another idea: let arm A receive the cube with a small, calculated turn, so that the expected twist becomes zero. On paper 0.45 (0.02 to 0.64) in one direction of the test and 0.75 (0.50 to 0.84) in the other. **Seen once, after the fact, never tried.**

## 1. Before each turn (one layer, 105 turns; `FACT`)

| Side | Turns | Mean x, y, z in the room | Scatter x, y, z | Size |
|---|---|---|---|---|
| +x | 48 | -0.02, 0.05, 0.00 | 0.30, 0.54, 0.35 | 0.71 |
| +y | 33 | 0.05, -0.27, -0.45 | 0.28, 0.64, 0.46 | 0.98 |
| -y | 24 | 0.18, -0.03, -0.47 | 0.23, 0.62, 0.39 | 0.92 |

- **A fixed offset per side explains 20 % of the mean square, 80 % is scatter.** Tested: 6 % (-8 to 18) from D10/PR2 on PR3, 20 % the other way. Finer groups (after a carry or not, number of the turn) do no better.
- **It grows:** 0.53 degrees at the first turn, 0.74 at the second and third, 1.01 later.
- Straddle holds (35 turns, D10 and PR2 only): 0.87, 1.42, 1.16 degrees on +x, +y, -y; a fixed offset explains 37 %, not tested on other tours.

**A trap in the axes:** arm A sometimes holds the cube with its hand turned by 180 degrees. In A's own axes the offsets then change their sign and seem to be scatter. In the room they are steady. My first calculation had this error too.

## 2. Where it arises (`FACT`)

| Step (one layer) | Number | Size before | Size after | Changed by |
|---|---|---|---|---|
| pair of handoffs A to B to A | 139 | 0.86 | 0.89 | 0.59 |
| carry | 86 | 0.83 | 0.95 | 0.43 |
| quarter turn | 68 | 0.83 | 0.78 | 0.68 |
| half turn | 37 | 0.90 | 0.97 | 0.95 |

**Through a pair of handoffs the cube keeps 85 to 90 % of its crookedness** about the room's y and z axes, about 45 % about x.
**What a pair adds is nearly fixed** (room axes, degrees):

| From to | Found on D10/PR2 | In PR3 |
|---|---|---|
| above to -x side | -0.17, 0.01, -0.13 | -0.24, 0.01, -0.15 |
| -x to +y side | 0.20, 0.02, -0.31 | 0.25, 0.03, -0.23 |
| -x to -y side | 0.07, -0.17, **-0.63** | 0.18, 0.04, **-0.51** |
| +y to -y side | 0.08, 0.07, -0.40 | 0.21, 0.07, -0.37 |

**At which moment** (one layer):

| Moment | What happens |
|---|---|
| between the two moments at which both hands hold the cube | **the hands move against each other about the vertical axis by -0.12 to -0.43, scatter 0.05 to 0.15.** The largest part |
| arm A lets go | the cube turns by 0.23 to 0.26 about B's approach axis, scatter about 0.19; direction depends on the kind. With straddle holds this happens when B closes instead |
| arm B closes | up to 0.14 about the y axis |
| arm A closes, arm B lets go | small, about 0.1 |

**P-233's five turns** (A's axes; came along + added by the last two handoffs + carry = before the turn, to rounding):

| Turn | Came along | Added | Carry | Before |
|---|---|---|---|---|
| s28156 t2 | -0.03, -0.37, 0.46 | -0.31, -0.29, -0.13 | -0.28, -0.17, 0.00 | -0.61, -0.83, 0.33 |
| s28156 t4 | 0.28, -0.44, 0.07 | 0.18, -0.36, 0.03 | - | 0.41, -0.85, 0.11 |
| s28160 t8 | 0.62, 0.41, 0.75 | -0.16, 0.04, -0.56 | - | 0.53, 0.40, 0.20 |
| s28154 t4 | -0.03, -0.33, 0.05 | 0.27, -0.10, -0.26 | - | 0.17, -0.44, -0.12 |
| s28154 t6 | 0.74, 0.65, 0.18 | -0.43, -0.59, 0.10 | - | 0.29, 0.07, 0.28 |

No single cause: three of five came mostly with the cube.

## 3. What would removing the fixed part bring?

Each number is found on one part of the tours and tested on the other.

| Taken away | Crookedness gone: PR3 / D10+PR2 | Half turns' mean square gone (P-233's factor): PR3 / D10+PR2 |
|---|---|---|
| fixed amount per kind of pair | **0.48** (0.15 to 0.65) / 0.39 | **-0.42** (-1.49 to 0.01) / -0.24 (-0.54 to 0.05) |
| the hands' motion, from the joint sensors | **0.50** (0.19 to 0.67) / 0.43 | -0.22 (-0.73 to -0.03) / -0.36 (-0.73 to 0.00) |
| all crookedness (perfectly straight) | 1.00 | 0.16 (-0.10 to 0.41) / 0.32 (0.13 to 0.47) |

- **Minus means worse.** The project's fitted rule says the same: -0.45, and only 0.15 for a perfectly straight cube in PR3.
- **Multiplying P-233's share by the crookedness removed (0.53 x 0.48 = 0.25) would be wrong.** It assumes that push and crookedness are independent. They are not.

**Why worse?** From P-233's copies: a half turn changes the twist by about -1.3 times the crookedness (`FACT` for four turns; the slope over all 37 half turns is about -1). On top comes a push that is nearly fixed per side:

| Side | Push in a half turn, room axes across the approach | A straight cube brings |
|---|---|---|
| +x | y 0.46, z -0.41 | 0.15 |
| +y | x 0.19, z -0.78 | **-0.39** |
| -y | x -0.64, z 0.35 | **0.66** |

**"Fixed push per side minus about 1.1 times the crookedness" explains 75 % of the half turns' mean square in PR3 (61 to 84) and 84 % the other way (78 to 89).** The project's rule so far explains less than half. Today's crookedness partly cancels the push on +y; that help would be lost.

**What this means for P-233:** its measurement stands. The step from "0.53 for these four" to "the scored risk falls to 2 to 6 %" does not: for the four largest I get 0.55 with the same factor, for all 37 together 0.25. By the project's own table that is a risk of about 12 to 28 % instead of 38 to 58 %.

## 4. Why, and what could the controller do?

**Why the hands move** (`INFERENCE`): arm B is a soft spring in its turning directions (50 Nm per radian) with 1 Nm of joint friction, so it can rest up to about 1 degree beside its target. It yields when both hands hold the cube and creeps back when A lets go. After closing, the program sets B's target place anew to where B is, but **not its target direction**.
B's last joint also stands 0.7 to 1.9 degrees off when it grips. That fits the turn about B's approach axis when A lets go. **Why the push in a half turn is fixed per side is not known.**

**With what the controller may know** (joint sensors, plan, fixed numbers; no cube pose):

| Idea | On paper | |
|---|---|---|
| A receives with its hand turned by what both arms' sensors saw since the double grip | crookedness -0.34 to -0.39 with what is known before A closes, up to 0.5 with all | alone it does **not** help the half turns |
| B's target direction is also set anew after closing | not calculated | small change of the program, removes the cause instead of the effect (`PROPOSAL`) |
| **aim instead of straighten:** the program keeps count of the expected crookedness (joint sensors, fixed amounts) and A receives with the small turn at which the next turn's expected twist is zero | half turns' mean square gone: **0.45** (0.02 to 0.64) on PR3, **0.75** (0.50 to 0.84) on D10+PR2. Without the joint sensors 0.40 and 0.72 | quarter turns 0.04 and 0.47 |
| only one fixed turn per side | 0.08 (-0.85 to 0.53) and 0.48 | too uncertain |

The count works because 51 to 74 % of the crookedness can be foreseen without looking at the cube.

**Could a real robot do this?**
- **The hands' motion: yes.** Both arms have joint sensors. The real arms bend and their zero points are off by some tenths of a degree, so it would be less exact than here.
- **The fixed amounts and the push per side: yes as a method, no as numbers.** They were taken from the true cube pose, which only the simulation gives. A real robot would have to measure its own with a camera or a marked test cube, for its own pads and arms, and again after every change. **The numbers here are knowledge of this simulation.** They would be fixed before a run and never read the cube during it. Whether the project's rules and G4's claim allow that is a question for the user.

## 5. What speaks against it

1. **Nobody has tried it.** I assume that a hand turned by 0.5 degrees turns the cube by 0.5 degrees in the grip, and that nothing else changes: release check, grip width, room, the next handoff.
2. **All records had been seen before.** PR3 did not make the numbers, but I tried about fifteen ways of looking, and the idea of aiming came last, from the same data. The range on PR3 begins at 0.02.
3. **Few half turns:** 20 in PR3 and 17 before, only 8 on -y. The factor -1.3 rests on four turns; with 0.8 instead a straight cube brings 0.30, with 1.5 only 0.09.
4. The slope of -1 over all turns can partly come from the way it is calculated (twist = after minus before). Only P-233's four turns show that it is a cause.
5. Aiming makes the cube **more** crooked on purpose, by about 0.5 to 0.7 degrees. The camera checks and the handoffs would have to bear that.
6. It would be a change of G4's controller: new development runs, a new round, and a new decision.
7. Straddle holds: the fixed amounts exist there too (0.51 of the crookedness, inside the same tours). Aiming was not calculated for them.

**The cheapest check of point 1** (`PROPOSAL`, named only): the branch program written for pressing could turn A's hand instead of pressing. That needs the user's word.

## Not checked

The cause of the fixed push. Whether arm A or arm B moves (the records hold only their position to each other). Effects on time, joint limits and collisions. The scored risk with aiming.
