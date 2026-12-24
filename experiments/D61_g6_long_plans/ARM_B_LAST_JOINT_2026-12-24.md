# Arm B's last joint: how close to its limit, and does it matter?

2026-12-24. DEVELOPMENT; UNSCORED. No simulation, no MuJoCo; records of D10, PR2 and PR3 read only. Scripts: `arm_b_last_joint.py`, `arm_b_limit_model.py`, `test_d61_last_joint.py`; numbers in
`results/arm_b_last_joint_2026-12-24.json` and `results/arm_b_limit_model_2026-12-24.json`. Code lines: `main` at `49cac47f`. PR3 ended with a mechanical PASS under exception V8; the user has not accepted it yet.

**Verdict (`INFERENCE`): G4: no sign of a problem and very unlikely, but nothing in the code rules it out. G6: the same small margin at each such turn, about six times as many of them; it does not grow
during a solve. If it happened, a turn would end short or the tour would stop; no wrong result would look right.** The margin is 3.4 degrees before corrections, 2.2 at the closest so far.

## 1. The limit

- `FACT`: joint 7 may go to ±6.28319 rad = **±360.0 degrees** in the model PR3 loaded. The manufacturer states ±360 degrees (S21, `PHASE_0_SOURCE_REGISTER.md`). They agree.
- `FACT`: only the **joint range** acts. The joint is driven by torque (`two_arm.py:372-377`, `567-578`), so its actuator range is a torque, not an angle. No code compares the commanded angle with the limit:
  `set_roll` stores any value (`two_arm.py:580-584`).
- `FACT`: the compiler checks the reach of a turn from the angle of the plain grasp (`compile.py:468-472`, `:482-487`). It does not know that B may already be rolled by 180 degrees. For these turns it
  assumes about 180 degrees of room too much.

## 2. The largest angle that can occur

| Part | Degrees | Code |
|---|---|---|
| angle before the cube is touched | -3.43 | `seq_tour.py:89` |
| pads changed twice since the last turn, always +90 | +180 | `seq_tour.py:659-675` |
| half turn | +180 | `two_arm.py:764`, `:769-783` |
| **sum** | **356.57** | room: **3.43** |
| correction of the wrist torque before a handoff: at most 0.25 + 2 + 2 | up to +4.25 each | `seq_tour.py:688-705`, limits in `handoff.py:279` |

- `FACT` (searched over all cheapest ways between two turns, registered set of 17 steps): the roll before a turn is 0 or 180, never more, and at most **3** receives lie before such a turn. **Worst case by the
  code alone: 356.57 + 3 x 4.25 = 369.3 degrees, 9 beyond the limit;** 382 if each of the three handoffs were also repeated once (`RETRY_MAX_TOUR = 3`).
- `FACT`: every turn brings the joint back to its start angle (`two_arm.py:813-821`; on ±y `seq_tour.py:966-973`). So **nothing adds up over a tour**, however long.
- `FACT`: nothing else adds to the angle. The roll ends exactly at its target; the stops for wide fingers (R2) and for jams freeze it at the angle reached; the waits of the drop check (C2c) do not turn it; the grip has no part in the command.
- `FACT`: all other turns stay below 321 degrees (half turns on side -y: 320.2).

**At the limit** (`FACT` for the rules, `INFERENCE` for the motion: a model of this one joint with the controller's own law):

| Command beyond the limit | What happens |
|---|---|
| 0 to 2 degrees (corrections of 3.4 to 5.4 in sum) | the joint stops at 360.0, pushed with about 2.3 N·m. **The turn ends short by the difference, without a stop.** G4 allows a turn error of 2 degrees |
| more than 2 degrees | the stall rule (more than 2 degrees behind for 0.02 s, `two_arm.py:796-803`) freezes the roll and opens the hand: SAFE_STOP `jam_stop`, state UNKNOWN (`seq_tour.py:1135-1139`). The tour has failed |

No jump and no unwinding in either case.

## 3. What the records show

`FACT`: the angle is not recorded, but each turn holds `j7_lag_max_deg`, the largest difference between command and real joint during the roll. A joint held at a limit would show there directly.

| | Half turns on +x after 180 degrees | All 122 other turns |
|---|---|---|
| number (D10 / PR2 / PR3) | 18 (3 / 6 / 9) | 21 / 50 / 51 |
| commanded end | 356.57 to **357.76** (c1: 357.33) | up to 320.2 |
| largest lag | 0.072 | 0.072 |
| largest turn error | 0.26 | 0.41 |
| largest wrist torque | 0.33 N·m | 0.60 N·m |
| duration | 5.81 s | the same for half turns |
| stopped | 0 | 0 |

- **No sign of a clipped joint.** The joint followed to within 0.07 degrees, so it really reached 357.7 degrees.
- One number differs: the joint's own torque, 4.5 N·m instead of 2.2 to 2.6. `INFERENCE`: not the limit, but the **way back: 360 degrees in one second**. During the roll the controller cannot give more than 3.2 N·m;
  the model of the joint gives 4.50 (recorded 4.54) and, for the way back over 270 degrees, 2.57 (2.60).
- `FACT`: 189 corrections of the wrist torque: 98 needed no step; the largest sum towards the limit was **0.77 degrees**, the largest single step 0.60; the cap of 2 was never reached. 3.43 would be needed.

**G4's scored run.** `FACT` for the first draw of each registered seed (rule: `random_scramble(6, seed + 500000)`, all 30 seeds, none left out; a draw that does not compile would be replaced):
**7 such turns in the 20 clean tours** (6 tours: 33002, 33008, 33014, 33015, 33016, 33018 with two), 3 more in the 10 fault tours if they ran to the end. PR3 had 9 in 10 tours. No draw was judged or changed.

## 4. The other joints

Largest planned angles in the 26 tours (arm A, and arm B's joints 1 to 6: planned, not measured; arm B's joint 7: commanded as above). Room in degrees, narrowest first:

| Arm, joint | Angles | Room in the model | Room to the manufacturer's range |
|---|---|---|---|
| **A, 2** | -63.2 to **120.0** | **0.0** | **-4.0** |
| **B, 7** | -93.4 to 357.8 | 2.2 | 2.2 |
| A, 4 | -1.7 to 110.6 | 9.3 | 4.3 |
| B, 4 | 0.3 to 125.4 | 11.3 | 6.3 |
| A, 6 | 14.5 to 161.7 | 18.3 | 18.3 |
| A, 7 | -221.5 to 338.1 | 21.9 | 21.9 |
| A, 1 | -336.6 to 192.5 | 23.4 | 23.4 |
| A, 3 / B, 6 / B, 2 / A, 5 | | 51 / 53 / 54 / 113 | 51 / 53 / 50 / 113 |
| B, 5 / 1 / 3 | | 179 or more | 179 or more |

**Arm A's joint 2 is the narrowest place, not arm B's joint 7.** `FACT`: 17 of 132 carries (all to the grasp from above, in 10 of 26 tours) end with it exactly on the model's limit of 120.0 degrees, and the next receive starts there.
Of these 10 tours 9 were completed (of the other 16: 12). The manufacturer's current range ends at 116 degrees; the project knew the difference and left it open
(`PHASE_2_ROBOT_MODEL_FINDINGS.md`, lines 90 and 127; the narrower model is an option that is off). In the simulation this is allowed. `INFERENCE`: a robot with the narrower range could not make these carries as planned.
How well arm A holds the cube there, when a correction would need more of this joint, was **not checked**.

**For real hardware only:** the way back over 360 degrees in one second has a peak speed of 565 degrees/s; the manufacturer states at most 180 (S21). The hand is open and the cube is not touched.

## 5. Is it a real risk?

| For | Answer (`INFERENCE`) |
|---|---|
| G4, scored run | **No practical risk seen.** 18 of 18 such turns were clean; the corrections would have to be 4.5 times the largest one seen. Not excluded by the code. If it happened, G4 would count it as a failed or less exact turn, never as a false pass |
| G6 | **Small, the same at each such turn.** 2.3 of them in a solve of a random state against 0.35 in a scored G4 tour. The 189 corrections alone allow at most 1.6 % above 3.43 degrees (95 %), which is too weak for hundreds of handoffs; the sizes seen say much less |
| Real robot | the points in section 4 come first |

**What a check in the simulator would have to show** (`PROPOSAL`): (1) record joint 7's angle: at a half turn on +x after two changes of the pads it ends within 0.1 degrees of the command worked out here; (2) with corrections forced to
+3.0 degrees in sum the turn is as exact as before; (3) with +4.4 the turn ends short by about 1 degree without a stop; (4) with +6.4 the stall rule stops the tour and the cube stays in arm A's hand; (5) arm A's
joint 2 and the cube's position while arm A stands at 120 degrees.

## 6. Possible repairs, only listed

P-210 (2): after a PR3 pass only scoring, report and documentation may change without a new pilot; a change under the controller paths ends PR3's role as pilot of record.

| Repair | Where | Effect on PR3 as pilot of record |
|---|---|---|
| none; describe the margin in the report | documents | none |
| work out this angle from each record afterwards and report it | report code | none, as long as it is no new pass rule |
| roll the pads back by -90 instead of on by +90; or unroll before a turn | `seq_tour.py` | **ends it** |
| refuse or stop when the command comes near the limit | `seq_tour.py` or `two_arm.py` | **ends it** |
| let the compiler count the 180 degrees | `compile.py` | not on the controller, but the compiler of the scored plans; whether PR3 still counts would have to be decided |
| the manufacturer's range for joint 2 | robot model and all plans | **ends it**: other plans, other motions |

For G6 the first three rows cost nothing, because G6's code is not frozen yet and G4's executor is replaced for the camera tour anyway (W-6).

## 7. Not checked

The real angle of joint 7 (not recorded); the simulator's behaviour at the limit (one-joint model only; `ASSUMPTION`: MuJoCo's default limit settings); arm A's accuracy at joint 2's limit; measured angles of any joint; fault tours;
draws that would replace one that does not compile. The one-joint model does not explain the 2.2 N·m seen in all short turns; there it gives less.
