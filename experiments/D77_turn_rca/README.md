# D77: why do single turns go too far?

2027-01-01. UNSCORED; from stored records only: no simulation, no planner, no scored plan opened, nothing in the robot changed. Labels: `FACT` (counted or measured in the records), `INFERENCE`, `PROPOSAL`. The hypotheses were written down and committed (`HYPOTHESES.md`, `7e4ecf06`) before they were tested.

## For the user

> A turn can go wrong in two ways: the whole cube twists in arm A's hand, or layers that should stay still move along.
>
> **The twist** has the cause we already suspected. The cube and arm B's hand are not quite parallel when B grips, and the rolling hand swings the cube round. The new log of round 4 shows this swing directly.
>
> **The layers that move along:** on one side they probably move more when the cube already leans against the coming turn, and the turn pulls it straight. That happened in the two worst turns of all. The lean is mostly left over from the turn before.
>
> **We also found that arm B grips crooked:** 6 to 7 degrees on one side, 1 to 3 on the other, every time. The plan is right. The arm's elbow can swing freely, and friction stops it before it gets there. This may be a reason why layers move along. We see no good sign that it causes the twist. Nothing of this is proven.
>
> A repair would be small, but nobody has tried it. About 4.2 hours of computing could show whether it helps (`../D78_square_hand`). That would not touch the frozen program. Using the repair in the scored test would need a new practice round and a new freeze.

**Corrected on the same evening** after an independent reading (`REVIEW_2027-01-01.md`). Old words are ~~struck through~~, the new ones stand beside them. In short:

| | First version | Corrected |
|---|---|---|
| H1, the cube's lean | ~~established for side +y~~ | **likely.** Our own rule asks for a quarter of the scatter explained in tours left out. The quantity written down beforehand gives 0.25, without s28173 t14 0.21; the 0.32 belongs to a version found afterwards |
| Tests to pay for | ~~66~~ | **about 100,** with the plain looks before and the limits chosen on the way. H1, H10 and the first visit survive that; "side +x is better" does not |
| Main cause of arm B's crooked hand | ~~the last joint stays where it was on the last 40 mm~~ | **the free swing of the elbow,** mostly on the way to the side. The elbow stands 65 mm (from torques, one turn) or 79 mm (reckoned) off the plan |
| What the crooked hand may explain | ~~drift and twist~~ | **the drift, not the twist** |
| The experiment of section 6 | ~~five turns, a word about the lean~~ | seven turns, three of them good; no word about the lean (`../D78_square_hand/READING_RULES.md`) |

**A lead, found afterwards, not tested:** taken against the **cube** instead of against arm A, arm B's roll goes with the drift of half turns at both sides (r 0.58 at +y, 0.82 at -y), about 0.13 degrees of drift per degree. It would explain why the lean has the opposite sign at -y. Against it: at 6 degrees +y drifts less than -y at 3; within first visits alone r is 0.24.

## 1. Result

260 recorded turns with stored poses (rounds 1 to 4 and the ten aiming tours), 225 of them with the one-layer grip, 38 tours. ~~**66 tests were counted;**~~ "chance x 66" is the chance after paying for 66 tests. **Corrected:** about 100 is the honest number, half as much again. r is the correlation among turns of the same side and kind (half or quarter), with whole tours kept together. All numbers: `results/analysis.json`.

| | Hypothesis | Word | Numbers |
|---|---|---|---|
| H1 | The cube lies rolled against the coming turn, and the turn sets it straight | ~~**established for side +y only**~~ **likely, side +y only** | drift r 0.53, chance x 66 0.003; older tours 0.32, newer 0.59; explains 0.32 of the drift at +y in tours left out (0.25 if the lean counts in both directions). Without s28173 t14 still r 0.49. At +x nothing (-0.07), at -y rather the opposite (-0.36) |
| H10 | The lean comes from the turn before | **established** | r 0.76 at +y and 0.86 at -y; explains 0.67 of the lean in tours left out. What one turn leaves as a tilt across its axis lies along the axis of the next turn, because arm A has taken the cube from another side |
| H3 | Arm B's hand stands rolled | **pattern established at -y, reason likely** (corrected: for the drift only) | arm B's first visit to a side: drift of half turns 0.53, later 0.27; r 0.54 (older tours 0.17, newer 0.68), chance x 66 0.003; explains 0.39 of the drift at -y in tours left out. Section 3 |
| D66 | The swinging axis (twist) | **established**, now seen during the roll | section 4 |
| H4 | The turning layer drags the cube along | **direction established, size small** | the cube moved with the turn in 207 of 225 turns; 0.05 to 0.25 degrees on average |
| H2 | Pieces out of line before the turn | **likely, small** | r 0.30, chance x 66 0.010; adds 0.06 to what is explained |
| H7 | After a carry | **likely** | only at +x: r 0.58 (drift), 0.41 (twist), 20 turns; the pieces are also more out of line then. Late in the tour: twist only, r 0.23, weak. Aimed or not: no difference in drift |
| H9 | Side +x is better | ~~**likely, for the drift only**~~ **a lead, for the drift only** | section 5 |
| H5 | Arm A grips more weakly | **rejected** | force before r -0.06, smallest force 0.11. Slip goes with both outcomes (0.32, 0.57), but it is the same event, not a cause |
| H6 | Arm B presses or pulls harder | **rejected** as a cause | grasp place 0.12, side force 0.05, bending torque -0.11. The torque about the tool goes with the drift (0.39), but it is measured during the event |
| H8 | The jerk of the magnets | **jerk rejected** (0.17, chance 0.45) | but the cube is pulled straight at the start of the turn, section 2 |

Together (side, kind, lean, first visit, pieces out of line) 0.41 of the drift's scatter is explained in tours left out. **More than half stays open.**

## 2. The four turns (`FACT`)

All four are at side +y, all are half turns, and arm B's hand stood 6.4 to 6.6 degrees rolled in all four.

| Turn | Drift | Twist | Cube's lean against the turn before it | Moved across / about the axis | What it was |
|---|---|---|---|---|---|
| s28173 t14 | **0.97** | 1.71 | **1.09**, second largest of 47 like turns | 1.04 / 1.35 | pulled straight (H1) **and** swung round |
| s28151 t18 (two layers) | **1.39** | **2.19** | **1.55**, largest of 47 | 1.24 / 1.81 | the same |
| 887114 t16 | 0.29 | **2.12** | 0.22 | 2.08 / 0.38 | swung round; aiming missed its place (D66) |
| s28181 t18 | 0.36 | **1.78** | 0.34 | 1.68 / 0.58 | swung round |

- **When?** In s28173 t14 the lean was 1.09 degrees before the grip, 0.95 after it and 0.0 after the first 22.5 degrees of the roll: the cube is pulled straight **as the layer leaves its place.** The tilt across the axis comes late: about the pads' normal it was 0.35 degrees after the grip, 0.11 at the half of the roll, -0.24 at 135 degrees and -1.11 at the end.
- **Where did the lean come from?** In s28173 turn t12 left the cube tilted by 0.99 degrees across its axis; the next grip of arm A took it from another side, and the tilt was now a lean of 1.12 about the new axis. In s28151 the same with 1.73 and 1.58, after two handoffs. So **a twist that stays within the limit in one turn prepares the drift of a later one.**
- **Why has aiming not helped?** It turns the cube only across the turn's axis (`aim.py`, `ACROSS`). The lean about the axis is left out. This fits D73: no change of the drift in 40 pairs.
- **Which pad slips** cannot be told: the records hold the cube's core and no single pieces. Arm A's finger force was ordinary in all four (39.6 to 39.9 N before, 34.3 to 35.6 smallest).

## 3. A fault in the program: arm B's hand is not rolled back to its place

| Arm B against arm A, rolled about the turn's axis when it grips | Turns | Mean | Smallest to largest |
|---|---|---|---|
| side +y, first visit to a side / later | 19 / 67 | -6.1 / **-6.7** degrees | -7.1 to -6.1 |
| side -y, first visit / later | 27 / 39 | **2.4** / 1.1 | 2.3 to 2.8 / 0.6 to 1.3 |

- **Seen before, never followed up** (`FACT`): the independent review of D51 (finding F11) saw the -6.5 degrees and took them for intended. They are not: the plan has the hand square.
- **Corrected: the main cause is the next point, the free swing of the elbow,** confirmed by two reckonings and by stored torques (`../D78_square_hand/README.md`). What follows here explains only the last 40 mm.
- **Why** ~~(the whole)~~ **on the last 40 mm** (`FACT` from the code, and reckoned in `hand_roll.py`): the force control of arm B's first six joints holds the hand's place and axis; its rolling about that axis is held only by the weak spring named below. On the last 40 mm the program moves the place only (`seq_tour.py`, `turn_y`, `b_line`); the last joint should turn by 2.1 degrees there and stays where it was. Reckoned: the hand ends 2.2 degrees rolled. Measured: 1.4 at +y and 2.0 at -y added on this stretch.
- The larger rest at +y (4.7 to 5.3 degrees) is there before this stretch. `INFERENCE`: the six joints are held by a weak spring (2 Nm per radian) against 1 Nm of friction each and stop short of the planned posture. That also explains why the first visit differs from later ones.
- **Nobody notices:** the check `set_B_pads` accepts up to 8.1 degrees and runs before the way to the side.
- **What it does** (`FACT`): at +y arm B's fingers stand 1 mm wider during the roll (56.2 instead of 55.2 mm), the torque about the tool is two to three times as large (0.42 to 0.47 Nm; 0.14 at +x, 0.18 to 0.20 at -y), and closing the grip already tilts the cube by 0.43 degrees (elsewhere 0.17 to 0.20). So arm B holds the layer crooked.
- **Not shown:** that this makes drift ~~or twist~~ larger. **Corrected:** for the twist there is no good sign at all. At +y the roll is nearly the same in every turn, so it explains no difference between them. At -y, among first visits only, a larger roll does not go with more drift (r 0.18). First visits also have the grasp place 0.78 instead of 0.36 mm off and come early in the tour. Quarter turns at +y twist least of all.

## 4. The twist: D66's picture passes its own test (`FACT`)

D66 asked for the cube's place **during** the roll: "it must follow an arc". Round 4 logged it, and nobody had compared it yet as far as I found. If the hand swings the cube round, the change since the grip must point in a foretold direction; nothing is fitted but the share that the cube follows.

| Rolled by | 22.5 | 45 | 67.5 | 90 | 135 | 180 |
|---|---|---|---|---|---|---|
| direction foretold / measured (degrees) | 101 / 104 | 113 / 112 | 124 / 120 | 135 / 128 | 158 / 140 | 180 / 156 |
| explained by the swing | 0.88 | 0.87 | 0.83 | 0.81 | 0.84 | 0.80 |

60 turns up to 90 degrees, 27 half turns beyond. With the angles swapped among like turns 0.04 (90 degrees) and 0.18 (180) are left. In the second half the cube trails by 18 to 24 degrees, as D66 had fitted. The cube follows by 0.5 to 0.7 of the swing. **Why some turns follow more fully is still open;** none of the quantities here explains it.

## 5. Is side +x better? (the lead from D76)

- Half turns, mean square of the drift: +x 0.036 (28 turns), elsewhere 0.130 (63). Sides shuffled within each tour: chance 0.002; quarter turns 0.011. In the newer tours alone 0.006; the older ones have only 4 such turns at +x (0.25). ~~**Probably real, not proven:**~~ **A lead, no more:** times 66 tests it is 0.12, and the lead came from the same records.
- **It fits the two causes:** without the first visits at -y and without the cubes leaning more than 0.3 at +y, the difference is no longer clear (0.036 against 0.070, chance 0.24).
- **Mechanically** arm B comes straight from its waiting place at +x. Its hand stands about 1 degree rolled (-0.8 to 2.0), and the torque about the tool is a third of that at +y.
- **For the twist +x is not better** (half turns 0.57 against 0.93, chance 0.11; quarter turns 0.47 against 0.41).

## 6. What could be done (`PROPOSAL`; nothing tried)

| | Change | What it would do | What speaks against it |
|---|---|---|---|
| **A** | Before arm B closes at a side, it reads its own joints and turns the last joint until its hand is square, at most about 7 degrees | removes the fault of section 3. Robot sensors only, one small motion | effect on drift and twist unknown; the push for which the aiming numbers were learnt would change, so they may have to be learnt again |
| B | Aiming also about the turn's axis | takes away part of the lean | from the plan alone only 0.24 of the lean can be foretold (0.67 with the cube's true place, which the robot does not know) |

**A is the smallest remedy.** G4's program is frozen: using A or B in the scored test needs a new practice round and a new freeze (D76: 45 to 67 hours). This page does not change D76's recommendation; it gives a first candidate if the larger danger is to be repaired.

### The one experiment that would decide (design only; needs the user's yes)

**Replaced by `../D78_square_hand` (seven turns, a copy that only waits, no word about the lean). What follows is the first sketch, kept as it was.**

Copies of recorded turns from the moment before arm B closes, as in P-233. Three tours of round 4 are flown again up to the turn: s28176 (t2), s28178 (t4, t16), s28173 (t2, t14). Each of the five turns in four copies:

1. as flown (must repeat the record bit for bit, or nothing is read);
2. arm B's hand squared with its last joint (remedy A);
3. the cube's lean set to zero by hand (a diagnostic edit of the state, never part of an evaluation);
4. both.

**Read by rules fixed now.** Sum of the squared drift over the five turns: copy 2 at least a third below copy 1, and no turn worse by more than 0.1 degrees in drift or 0.3 in twist: the rolled hand is a cause, A is worth developing. Only copy 3 does this: the lean is the cause, and B or a camera is the way. Only copy 4: both are needed. None: the cause is elsewhere, and no repair is proposed.
**Limits:** five turns picked because they were bad or are like those; a yes gives no rate.
**Time:** about 4.5 hours, one process. Round 4 took 13.5 seconds of computing per simulated second (s28173: 7,496 s for 555 s); the way to the last turn is 470 + 534 + 80 simulated seconds, about 4.1 hours, and 20 copies of about 8 seconds add 0.6 if each is flown once. Writing and checking the program comes on top.

## 7. What this does not show

- Anything about real arms or a real cube; drift and twist are measured once, by the program that flies.
- The movement of single pieces, so neither which layer moves nor which pad slips.
- A cause by experiment: everything here is a connection in records, except that a cube set straight by hand drifted less (five turns, mean square 0.150 to 0.057, D73).
- **Found after looking:** the first visit, the carry, the lean counted in one direction only, and the last 40 mm. They are counted among the 66 tests where a test was made. Before the counted tests I had looked at about 20 plain correlations of the same quantities.
- The two turns behind the strongest sentence (lean above 1 degree at +y) are two. The connection holds without s28173 t14, but how steep it gets beyond 1 degree rests on them.

## Files

| File | What |
|---|---|
| `HYPOTHESES.md` | written before the test; not changed afterwards |
| `table.py` | makes `results/turns.json` from the raw records (the aiming tours' raw records are not in the repository: `--aim-records`), with the SHA-256 of every record |
| `analyse.py` | every number of sections 1 to 5, writes `results/analysis.json` (half a minute) |
| `hand_roll.py` | section 3, arm B's hand on the last 40 mm; needs the robot's model file, which is not in the repository |
| `test_d77.py` | tests: signs, the swing on made-up turns, the numbers of this page against the results |

`python -B -m pytest -q -p no:cacheprovider -o addopts= experiments/D77_turn_rca/test_d77.py`
