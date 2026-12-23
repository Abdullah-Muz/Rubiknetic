# D59 revision 2: after the independent review (design note, written before the code)

2026-12-23. DEVELOPMENT; UNSCORED. Answers `REVIEW_D59_STEP18_INDEPENDENT.md` and the 22 expected failures of `test_review_attacks.py`. No
MuJoCo, render, simulation or compile. The plan (v2.1) is not edited.

## What changes

| Finding | Change |
|---|---|
| A1 | The needed check points follow from the plan's steps: start; one after every handoff and reorientation; one before and one after every turn; final. A record must hold exactly these up to its last point, also after a stop. Points used only to settle a slip flag are marked `extra` |
| A2 | Every point holds D54's evidence class. CONFIRM is checked against the logged letters: none against the expected state, at least 2 against every other outcome (the rule of `post_turn_test`), and at least one live camera. The verdict audits: no turn on an unconfirmed belief; a contradiction is settled at the next point; a slip flag ends the tour; the final point needs a live camera |
| A3 | Every view lists the four cameras by name: image hash and number of accepted samples, or null. KNOWN needs two live cameras (one camera sees at most 3 of 6 faces). An image may be used once in a run. The same for the offline test |
| A4 | The audit logs the largest layer angle error at EVERY check point. At 10° or more any KNOWN reading is wrong |
| A5 | CF1, CF2, CF5: the kind is read from the audited states. CF3, CF4, CF6, CF7, CF8 need a measure with a limit; CF7 is also compared with the logged cameras |
| A6 | No free text at runtime: reasons, sources and stop codes come from closed lists. The re-scorer also searches all runtime strings for the hidden turns |
| A7 | The verdict lists every tour that was begun more than once |
| A8 | Any contradiction between view 1, view 2 and the fused reading gives UNKNOWN. A KNOWN state may have at most 8 facelets without a confident letter |
| A9 | The offline test uses D52's attempt registry: declared before the run, a second attempt over the same list is INVALID |
| C1, item 4 | The adapter measures single steps itself with the functions of `slip.py`. `clear_on_second_ok=True` is refused |
| C2 | A confirming view may share no image with the first one |
| C6 | The gripper pose is defined as the one from the joint encoders |
| H5 (low) | The isolation report must name its file hash and the run's commit |

New line `record` in verdict and re-scorer: one tour with a missing check point, unsupported evidence or a broken monitor rule fails the stage.
This is stricter than the plan's text (`PROPOSAL`).

## Decisions of the main session used here (under P-214; to be recorded after PR3; not in force)

1. After view 2 arm A stays in the grasp it holds, and planning starts there. The grasp is a field of the reading: it is known from the
   robot's own command. The executed reorientation is written into the plan as already done.
2. An OK never clears a slip flag. The option is removed.
3. White balance: red and blue shift in opposite directions, green is fixed.
4. A wrong name counts as caught, not as recognised. Three counts: named correctly, named otherwise, stopped with UNKNOWN.

## Limits set here (`PROPOSAL`)

CF6: a multiple of 90°. CF7: at least one named camera, dead, frozen, or moved by at least 1°. CF8: the cube falls at least 20 mm. The plan gives no
limits for these three.

## Outcome

- 18 of 22 attacks closed; none was made weaker, and most now also assert the line that refuses them. Open: C4, C5 (two cases), B1. Reasons in
  `README.md`.
- **Every finding of the review that I checked in D59 was right.** One point I would put more mildly: with a calibration that passes S1, false
  slip stops after a carry should be rare; the harm is missed slips just above 2 mm (`SLIP_ACROSS_CARRIES.md` §1).
- **One of my own tests was wrong and had passed for the wrong reason:** the test of a hand-made plan compared results of a real process with
  results of a stand-in, so its line `recomputed` always failed. It now uses the same kind of run on both sides.
