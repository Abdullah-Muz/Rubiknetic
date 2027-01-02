# D79: how close do the arms come with arm B's elbow where it really stands?

2027-01-01. UNSCORED; stored records and static geometry; no simulation step, nothing in the robot changed. **Only the ten plans of practice round 4 were measured. The 30 scored plans were neither opened nor measured.** Labels: `FACT`, `INFERENCE`, `PROPOSAL`.

## For the user

> On one side arm B's elbow stands 6 to 9 cm away from where our plans have it. We told you about the distances between the arms at the planned places, and you approved the scored plans partly because of them. So we measured the ten plans of practice round 4 again with the elbow where it really stood.
>
> **Nothing comes near the 5 mm line because of it.** At the sides and on the ways there and back the two arms stay at least 13 mm apart, the same figure as before. When they hand the cube over, it is 10 mm at worst instead of 12. On the way back arm B's open hand passes the cube 3 mm closer than planned, and 11 mm are left. The one smaller gap is the one you know: arm B's open fingertip passes the cube at 2.2 mm.
>
> But we had told you too little. Our text says the arms miss their places by one or two millimetres. That is true for the hands, not for the elbow. And a touch would not stay hidden: the simulation watches for it in every step, and one touch fails the tour. The distances are an early warning, not the proof.

## 1. How sure is the elbow's place? (`FACT` unless marked)

It no longer rests on one turn. Arm B's program holds the place of its hand and the direction of its axis and tells the last joint its angle. One motion is left open, the elbow's swing, and it also rolls the hand. **The roll is in every record:** the cube's place is stored in both hands at the end of every phase, and the cube drops out. Hand place, axis, roll and last joint give the six joints, with no force law and nothing fitted (`swing.py`, `from_records.py`).

| | Side +y | Side -y |
|---|---|---|
| Turns with stored poses, four practice rounds | 67 | 45 |
| Elbow off the plan at the grip | **63 to 86 mm**, mean 74 | 2 to 20 mm |
| 40 mm before the grip | 74 to 100 mm, mean 87 | 8 to 20 mm |
| Direction | 42 mm towards arm A, 60 mm towards the middle, 12 mm down | – |

D78 said about 65 mm; the records say 74 on average.

**What was held against it**

| Check | Result |
|---|---|
| Arm A's hand must stand square for this | in the five replays of D41, which stored both hands: at most 0.05 degrees off |
| Own kinematics against arm B's stored hand and joints (same replays, the only stored joint angles of arm B) | 0.000 degrees, 0.001 mm |
| The torques of s28154 t6 (P-233), a way of its own | 65 mm; the records' way gives 73 for this turn. So take **about 1 cm of doubt** |
| The force law of D78, a third way | begun at the recorded waiting place, it ends the way to the side within 20 mm of the recorded elbow, the way back within 5 mm |
| Stored joints at a side, contact lists, pictures | **none.** D41 covers handoffs only; the copies of P-233 hold torques, those of P-245 and proof run A poses and no joints; no record lists distances or near contacts |

**Not known:** where the elbow is halfway to the side. It is reckoned there, between recorded ends.

## 2. The gaps of round 4's ten plans

38 side turns, 23 at +y and 15 at -y. D64's `gap_measure.py`, unchanged; the planned column is its own. Each cell: smallest gap planned / **with the real elbow**, in mm. At the grip the swing was also taken 15 % smaller and larger, on the ways 5 and 10 degrees to both sides (10 degrees are about 2 cm at the elbow); the smallest counts.

| Side | Part | Arm to arm | Arm B or A to cube | Arm B to itself | Arm to stand |
|---|---|---|---|---|---|
| +y | way there | 40.5 / **37.4** | 14.7 / **14.7** | 15.6 / **15.4** | 26.1 / **26.1** |
| +y | way back | 38.0 / **34.4** | 14.0 / **10.9** | 15.6 / **16.5** | 26.1 / **26.1** |
| +y | last 40 mm | 38.0 / **34.7** | 14.0 / **11.6** | 38.5 / **34.7** | 26.1 / **26.1** |
| +y | turn | 12.9 / **12.9** | 14.7 / **14.7** | 33.0 / **26.4** | 23.8 / **23.8** |
| +y | open hand rolls back | 21.8 / **21.8** | 2.2 / **2.2** | 33.0 / **26.4** | 10.7 / **10.7** |
| -y | way there | 40.0 / **37.5** | 14.7 / **14.7** | 15.6 / **15.4** | 26.1 / **26.1** |
| -y | way back | 38.0 / **36.0** | 14.0 / **11.4** | 15.6 / **16.8** | 26.1 / **26.1** |
| -y | last 40 mm | 38.0 / **36.5** | 14.0 / **13.0** | 38.5 / **38.4** | 26.1 / **26.1** |
| -y | turn | 12.9 / **12.9** | 14.7 / **14.7** | 32.8 / **32.5** | 23.8 / **23.8** |
| -y | open hand rolls back | 21.8 / **21.8** | 2.2 / **2.2** | 32.8 / **32.4** | 10.7 / **10.7** |

Arm to table: 60 mm or more everywhere.

- **Below 5 mm only the known open fingertip, 2.2 mm in every plan, as before.** P-278's exception asks that it is not smaller than 2.2; it is not (2.23 both ways).
- **Smaller than planned:** the cube on the way back at 10.9 mm (14.0), because the open hand leaves rolled; arm to arm on the ways 34 mm (38); arm B to itself in the turn 26 mm (33). The turn's own 12.95 mm between the arms are fingertips and do not change.
- **Everything else** (`gaps_waiting.py`; the cells as above). At the waiting place the elbow is at most 24 mm off, because the arm is nearly straight there. Measured with its first joint at the smallest and the largest angle recorded there (-2.5 and 23.7 degrees; the worst of both counts):

| Part | Arm to arm | Arm B or A to cube | Arm B to itself | Arm to stand |
|---|---|---|---|---|
| handoffs | 12.4 / **9.9** | 11.5 / **10.1** | 14.9 / **14.9** | 12.0 / **12.0** |
| arm A on its way, arm B holds | 18.7 / **14.8** | 13.5 / **13.5** | 27.3 / **27.3** | 12.0 / **12.0** |
| carry, B goes up and down | 32.2 / **29.0** | 14.4 / **14.4** | 15.7 / **15.5** | 22.8 / **22.8** |
| turn at +x | 12.3 / **12.3** | 14.0 / **13.5** | 15.7 / **15.7** | 24.9 / **24.9** |
| open hand at +x | 21.2 / **21.2** | 2.2 / **2.2** | 28.0 / **28.0** | 18.5 / **18.5** |

- **The next smallest is the handover, 9.9 mm between the arms,** planned 12.4. It takes the largest angle ever recorded and sets it against every handover, so it is a worst case, not a flown one.
- **A first try was wrong and is not used:** it put the recorded swing on top of the planner's posture and gave 1.4 mm between two parts of arm B. But at many handovers the planner assumes the elbow on the other side than the robot has it (first joint at -12 to -16 degrees). Where the robot really stands, 14.9 mm are left.
- **The planned figure alone would not have protected us.** With the elbow as far to the **other** side, which was never flown, the arms would pass at 7 to 23 mm instead of 42 to 43 (three turns at +y of s28173, `results/mirror.json`). It is friction that puts the elbow on the harmless side, not the plan.

## 3. What the flights say

`FACT`, from the code: in **every simulation step** of every phase `two_arm.contacts()` counts arm to arm, arm to cube outside the pads, arm to table, arm to stand and cube to stand. Both judges demand zero for each of them in every phase and every turn (`criteria.py`, `_phase_failures` and the turn table; `verify_g4.py`, 5.2 and 5.3). So **an unplanned touch fails the tour, whatever distance was on paper.** The distance rule is an advance warning.

- All 36 tours of the four rounds, 5,771 phases: two touches, both known from round 1 (s28147 stand, s28149 after the cube was lost). None at a side turn. None in rounds 2 to 4.
- **Two limits.** Nobody counts arm B touching **itself**; its smallest gap here is 15 mm. And zero touches say nothing about how near it was.

## 4. What follows

**For the freeze: nothing changes** (`INFERENCE`). The robot never reads a gap; the judges do not use them; no frozen file, limit or rule is touched. P-278's rule was applied to the planned places, as it was written. But these sentences are incomplete:

| Where | What it says | What is missing |
|---|---|---|
| Registration, "Real gaps (decided, P-278)", frozen | the gaps are those of the places the robot is sent to; the arms miss them by up to 0.95 mm at aimed turns and 1.7 at others | the elbow of arm B: 63 to 86 mm at side +y |
| `RULE_PROPOSAL.md`, section 4 | "Why 5 mm: the arms are 1 to 3 mm off their way in a tour" | true for the hands only |
| P-303, P-306, P-307: what the user was told | the gaps of the plans | that arm B's elbow does not follow the plan at one side |

**To be told to the user:** the three paragraphs at the top. The frozen text is not edited; every report of the result names it.

### The question for the user (not asked yet, no answer claimed)

> "The distances I gave you for the 30 scored plans hold for the planned places. At one side arm B's elbow really stands 6 to 9 cm beside them. In the ten plans of practice round 4 that brought nothing near 5 mm. May I measure the 30 scored plans once more with the elbow where it really stands? It takes about an hour of computing and changes no plan. If a gap falls below 5 mm, you decide as agreed: all 30 or stop."

**Recommendation: yes** (`PROPOSAL`). You approved the plans on these figures, so the figures should be right. It is cheap, and the rule for the answer stands already.
- **For it:** only two different ways of arm B to the sides exist, the same ones in all 112 recorded side turns, so a surprise is unlikely; if there is one, it is better known before the test than after.
- **Against it:** the scored records do not exist yet, so the elbow would be set by a fixed swing from the practice rounds, with a band. It is a second look at plans that are fixed; whatever it shows, only "all or stop" is left. And the flights judge every touch anyway.
- **If the answer is no,** nothing becomes invalid. The report says that the gaps hold for planned places.

## Files

| File | What |
|---|---|
| `swing.py` | the elbow's swing and the posture that belongs to a recorded roll |
| `from_records.py` | section 1, `results/from_records.json` |
| `gaps.py` (`--mirror`), `gaps_waiting.py` | section 2; need a folder with the frozen program and the robot model, which is not in the repository |
| `tour_posture.py` | arm B's ways by the force law of D78. For a whole tour it is **not** good enough: after the handoffs its elbow is 15 degrees off the stored joints (`results/joints_against_replays.json`). So every way starts from the recorded posture |
| `summary.py`, `page.py`, `test_d79.py` | the tables; tests, no MuJoCo |
