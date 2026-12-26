# Way 4 as a change of the robot program: draft on paper

**DRAFT. NOT APPROVED. Only for the case that aiming succeeds and the user allows a new practice round.** 2026-12-26; UNSCORED. The eight controller lines were read in `c8142bf4` ("right"); the drafts for the judges and the report have not been read. The controller `experiments/D28_g4_planner/seq_tour.py` is unchanged; nothing was simulated. Putting this patch on `main` would void round 3 as the practice round of record (P-210 (2)) and needs changes of P-198, P-209, P-211 (a) and P-212 (5).

`way4_seq_tour.patch` belongs to the controller of round 3, which is the present one on `main`. **It adds eight whole lines and changes none.**

| Lines | What they do |
|---|---|
| 1 | a switch, `A7D_FINGERS = False`. Off, the program is the present one |
| 2 and 3 | switched on, the record says so (`online_rules.A7d_fingers`) |
| 4 to 6 | the first answer that the **present** rule would have given is written down (`present_rule`), not acted on. It is what the practice round needs to tell repair and aiming apart. If it is missing, the present rule decides as the new one does, at the end of the 0.6 s |
| 7 and 8 | where the present rule would stop (no load, not rising), but arm B's aperture is inside the band of its own grasp check: look again. How often is written down (`fingers_waited`). The end after 0.6 s stays: then it stops |

It uses one signal that the robot has already and already writes down: arm B's finger width. It does not touch the watch of P-184, the grasp checks, any motion, or the sensor noise.

**With the nine aiming lines** (`73c70220`, `seq_tour_aim.py`) it fits in either order; no line of one lies inside the other's change.

## What must change with it (drafts, made after the reading `c8142bf4`)

**Correction: my sentence "nobody can switch the change on unnoticed" was wrong.** Today's judges do not look at an entry they do not know. They refuse only a tour in which the new part really **waited**; a tour flown with the switch on and without such a wait, about 88 of 100 rounds, passes them silently. A test now shows this for both.

| File | Draft | What it does |
|---|---|---|
| `experiments/E9_scored_g4/criteria.py` | `way4_criteria.patch` | (1) `A7d_fingers` must be exactly `True` in every record; missing, `False`, `1` or a text is a failure. (2) **Any entry in `online_rules` that nobody registered is a failure.** (3) A look with no load that waited is worked out again from load, slope and arm B's width; `fingers_waited`, `present_rule` and `apB_in_band` must fit. (4) Those two notes without the named switch are a failure |
| `tools/verify_g4.py` | `way4_verify_g4.patch` | the same four, written separately, not copied |
| `experiments/D36_pilot_report/round2.py` | `way4_round2.patch` | a report, no judge: counts releases in which the fingers were asked, and false alarms prevented |
| `tests/test_g4_criteria.py`, `tests/test_scored_g4_runner.py`, `tests/test_verify_g4.py`, plan text | **not written** | their made-up records must name the new rule |

**The finished rounds D10, PR2 and PR3** flew without the rule. Their records must **not** name it, and every one of them gets the same judgement as today (tested, all 26). They are recognised by the name of the round inside the record; that name is checked against the trial list elsewhere, not here.

## What the tests show (`test_d65_way4_patch.py`, 14; `test_d65_way4_judges.py`, 28)

The changed functions are cut out of the patched text itself and fed with recorded signals.
- **Off:** all 122 releases of rounds 2 and 3 give the robot's own log again, to the last digit.
- **On:** the same 122 decisions at the same moments; the new part never acts.
- **s28166, handoff 13, with 600 draws of new noise:** the present rule stops in about one of six, way 4 never; the plan's calculation and the patch agree each time.
- **Six recorded drops:** the same answer at the same moment.
- **Made up:** an empty load with the fingers at a cube's width is stopped after 0.6 s; if the fingers close, at the next look; with arm B open, at once.
- The project's own test that the controller sees no truth about the cube passes on the patched text.
- **The changed judges** accept a round 3 tour whose release notes were made anew by the patched rule, with noise under which the present rule stops at s28166, handoff 13; today's judges refuse it. They refuse every altered copy: switch missing or of another value, an unknown entry, width, band note, number of waits, `present_rule`, load, time and result changed.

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
4. The judges: is the list of registered entries complete, and is the exception for the three finished rounds safe?
