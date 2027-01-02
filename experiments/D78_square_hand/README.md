# D78: does it help if arm B squares its hand before it grips?

2027-01-01. Preparation only: **nothing was simulated, nothing is approved.** UNSCORED. Labels: `FACT`, `INFERENCE`, `PROPOSAL`.

## For the user

> We wanted to be sure before asking you for computing time: does arm B really grip crooked, or is that only in our plans or in our way of measuring? It is real. The plans are right. The robot's program leaves one motion of the arm free, and friction stops the arm before it reaches the planned posture. We found the same crookedness in three separate ways.
>
> We also saw something new. On that same side arm B's elbow stands about 6 cm away from where the plan has it, towards arm A. Our check of the gaps between the arms uses the planned posture. In the 200 turns of the four practice rounds nothing ever touched. But the gap we have on paper there is not the real one. It should be measured again before the scored test.
>
> The test itself is ready: five bad turns again, each once as recorded and three times changed, about 4.5 hours.

## 1. Is the roll real? Yes, three ways

| | Side +y (arm B's hand rolled when it grips) | Side -y |
|---|---|---|
| **Plan** (`FACT`, 112 turns, own forward kinematics; the real robot model says the same) | 0.000 | 0.000 |
| **Measured** with the cube in both hands (86 and 66 turns; `FACT`) | 6.1 to 7.1 | -2.8 to -0.6 |
| **From stored torques** (`posture_from_torque.py`; three turns, no cube in it, nothing fitted) | 6.2 (measured there: 6.5) | -2.0 and -2.1 (measured: -2.3 and -2.4) |
| **Reckoned** from the program's force law and the joints' friction (`roll_check.py`; nothing fitted) | 6.1, 5.7, 6.4 (measured 6.1, 6.8, 6.6: first visit, after +y, after -y) | -2.1, **-2.6**, -1.1 (measured -2.4, **-1.0**, -1.2) |

- **The measurement cannot make it up:** the cube's place cancels out when arm B's hand is taken against arm A's.
- **It arises in two steps, both reckoned and measured:** on the way to the side (at +y 4.7 to 5.4 measured, 4.3 to 5.0 reckoned) and on the last 40 mm (1.4 to 1.5 more at +y, 1.8 to 2.1 at -y; 2.1 degrees is what the plan would have the last joint turn there).
- **One of the six cases does not fit:** at -y directly after a visit to +y, 1.6 degrees apart. The reckoning leaves out the handoffs in between. It changes nothing for +y.
- **The records hold no joint angles of arm B.** So the planned angles could not be compared with stored ones, as was asked; the torques are the nearest thing. They exist only for the three turns of P-233 at the sides.

## 2. New: arm B's elbow is not where the plan has it

`FACT` for s28154 t6 (side +y), from the torques: joints -21, 51, **-21**, 95, 74, 124 degrees; the plan has -37, 48, **3**, 94, 62, 113. The elbow stands **65 mm** off, 37 mm towards arm A and 52 mm towards the middle. The reckoning gives 54 to 68 mm for every turn at +y (86 recorded), 1 to 13 mm at -y.
- **Why it matters:** the gap check (D64) measures the planned postures and says itself that it leaves out by how much the arms miss their targets. Its rule is 5 mm.
- **What speaks against alarm:** in all 800 recorded phases of turns in the four rounds no arm touched the other arm, the table or the stand.
- `PROPOSAL`: measure the gaps at +y again with the reckoned posture, offline, before the scored run. Not done here.

## 3. Remedy A, as it would fly

- **When:** arm B is at the grasp, its fingers still open, before the turn's own 0.3 s of rest.
- **From what:** its own seven joint angles and the plan. Not the cube, not arm A (`moves.angle`, `replay_square.square`).
- **How:** the last joint turns by the missing angle in 1.0 s along half a cosine, then 0.3 s of rest. At 7 degrees the fastest moment is 11 degrees per second; the turn itself reaches 141.
- **Limits:** the joint reaches from -360 to 360 degrees. At +y it stands at 42.5, turns to about 36 and then through the half turn to 216; at -y at 138, then about 140 and 320. So at least 39 degrees are left. The program refuses below 5, above 10 degrees of correction, or if the hand's axis is more than 3 degrees off.
- **Room:** the hand turns from the crooked place, where it stands today without touching, to the planned one, for which the plan was checked.
- **It squares the hand, not the elbow.** Section 2 stays as it is.

## 4. Files

| File | What |
|---|---|
| `READING_RULES.md` | what is compared, when a copy helps, every word, ties, gaps |
| `RUN_CARD.md`, `make_clone.sh`, `LOG_ROW_DRAFT.md` | window, memory, hours, breaks; the run clone; the row, not entered |
| `replay_square.py`, `moves.py`, `files.py`, `plan.json`, `py_blobs_pr4.tsv` | the flights and their copies. Built after P-233 and P-245 (`x_t18_variants.py`, `aim_replay.py`, `press_files.py`); D41's bit-for-bit comparison is used as it is. Frozen modules are loaded unchanged |
| `launch.py`, `read.py` | one flight after another, hours, refusals; opens the sealed files once, at the end |
| `roll_check.py`, `posture_from_torque.py`, `results/` | section 1 and 2 |
| `test_d78.py` | 39 tests, no simulation |

**Difference to D77's sketch:** the three copies wait 1.3 s alike; the turn as flown is the main line itself; less drift must show in three of five turns; and more twist makes a remedy void.
