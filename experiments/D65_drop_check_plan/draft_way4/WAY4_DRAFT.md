# Way 4 as a change of the robot program: draft on paper

**DRAFT. NOT APPROVED. Only for the case that aiming succeeds and the user allows a new practice round.** 2026-12-26; UNSCORED; not read by anybody. The controller `experiments/D28_g4_planner/seq_tour.py` is unchanged; nothing was simulated. Putting this patch on `main` would void round 3 as the practice round of record (P-210 (2)) and needs changes of P-198, P-209, P-211 (a) and P-212 (5).

`way4_seq_tour.patch` belongs to the controller of round 3, which is the present one on `main`. **It adds eight whole lines and changes none.**

| Lines | What they do |
|---|---|
| 1 | a switch, `A7D_FINGERS = False`. Off, the program is the present one |
| 2 and 3 | switched on, the record says so (`online_rules.A7d_fingers`) |
| 4 to 6 | the first answer that the **present** rule would have given is written down (`present_rule`), not acted on. It is what the practice round needs to tell repair and aiming apart. If it is missing, the present rule decides as the new one does, at the end of the 0.6 s |
| 7 and 8 | where the present rule would stop (no load, not rising), but arm B's aperture is inside the band of its own grasp check: look again. How often is written down (`fingers_waited`). The end after 0.6 s stays: then it stops |

It uses one signal that the robot has already and already writes down: arm B's finger width. It does not touch the watch of P-184, the grasp checks, any motion, or the sensor noise.

**With the nine aiming lines** (`73c70220`, `seq_tour_aim.py`) it fits in either order; no line of one lies inside the other's change.

## What must change with it (not written)

| File | Change |
|---|---|
| `experiments/E9_scored_g4/criteria.py` | its own copy of the rule: a look with no load and flat is "look again" if arm B's recorded width lies in the band and the record names the new rule; `online_rules` must name it. **Today's judge refuses such a release, and that is good:** nobody can switch the change on unnoticed |
| `tools/verify_g4.py`, `experiments/D36_pilot_report/round2.py` | the same |
| `tests/test_g4_criteria.py`, `tests/test_scored_g4_runner.py`, `tests/test_verify_g4.py`, plan text | the new rule |

## What the tests show (`test_d65_way4_patch.py`, 14)

The changed functions are cut out of the patched text itself and fed with recorded signals.
- **Off:** all 122 releases of rounds 2 and 3 give the robot's own log again, to the last digit.
- **On:** the same 122 decisions at the same moments; the new part never acts.
- **s28166, handoff 13, with 600 draws of new noise:** the present rule stops in about one of six, way 4 never; the plan's calculation and the patch agree each time.
- **Six recorded drops:** the same answer at the same moment.
- **Made up:** an empty load with the fingers at a cube's width is stopped after 0.6 s; if the fingers close, at the next look; with arm B open, at once.
- The project's own test that the controller sees no truth about the cube passes on the patched text.

## What they do not show

- **No robot program with this change has ever run.** Bit-for-bit equality with it in place, and a tour that goes on after a prevented alarm, need the proof runs (about 7 hours, not approved).
- The recorded motion is kept when the noise is drawn anew.
- A real loss with arm B's fingers closed: made up only.
- With aiming: only that the text fits together. How aiming changes the loads is open (P-269 will say something about it).
- Arm A's motor force is not in the recorded signals; two log fields were therefore not compared.

## What a reader should look at first

1. The place of lines 4 to 8: after the decision of the look is made, before it is written down and before the 0.6 s limit is applied. Is the limit still reached in every case?
2. `present_rule`: is it really the present rule's answer in every order of looks, also after a "look again" for a rising or reversed load?
3. The band: 54.68 to 56.18 mm from `signals.py`, the active set. The grasp check uses the same numbers.
4. Whether the judge's refusal is wanted as a lock.
