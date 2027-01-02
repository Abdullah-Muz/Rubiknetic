# D77: hypotheses, written down before the test

2027-01-01, 21:05 local. UNSCORED; stored records only; no simulation, no planner; the scored plans are not opened.

**Question.** Why does a single turn twist the cube in arm A's hand (limit 2.0 degrees) or move layers that should stay still (drift, limit 1.0) far more than the others?

**Known before this page** (not a discovery of it): D66 explains about 0.65 to 0.85 of the twist by the angle between the cube's axis and arm B's; D73: the two largest drifts belong to the only two turns in which the cube rolled by more than 1 degree about the
turn's axis, 11 of 13 drifts above 0.5 have arm B at -y, aiming does not change the drift, a turn's drift comes back in its copy (correlation 0.81); D51 once saw in s28151 t18 that the cube lay rolled about this axis before the turn; D76: 28 half turns with arm B at +x, largest drift 0.39.
**Already looked at for this page:** one turn, s28173 t14, in the log of round 4: the cube lay rolled by 1.09 degrees about the turn's axis before arm B gripped, by 0.95 after the grip, by 0.0 at 45 degrees of the roll. So H1 is not tested by this turn.

"Roll" is the cube's turning about the turn's axis, counted in arm A's hand from its straight place. All half turns go in the same direction about it.

| | Hypothesis | What must be seen in all turns if it is right |
|---|---|---|
| H1 | **The cube lies rolled before the turn, and the turn sets it straight.** The layer in arm A's pads stays, the core goes back, and this shows as drift | change of roll = minus a fixed share of the roll before; drift grows with the size of this change, slope near 1; also in quarter turns |
| H2 | The pieces are already out of line with each other before the turn (largest misfit before) | drift grows with "crooked before", beyond what H1 gives |
| H3 | Arm B's hand stands rolled against arm A's when it grips | change of roll follows this mismatch, beyond the roll before |
| H4 | The turning layer drags the core along (friction) | the change of roll has the sign of the turn, whatever the start; half turns more than quarter turns |
| H5 | Arm A's grip is weaker, or its pads slip | less force in arm A's fingers, more change of its opening or more slip goes with more drift and more twist |
| H6 | Arm B presses or pulls harder: grasp place off, more wrist torque | "grasp_err_mm", force and torque of the wrist during the roll go with drift and twist, before the large change, not after it |
| H7 | What came before: a carry, a turn without a new grip, late in the tour | groups differ when side and kind of turn are the same |
| H8 | The magnets' detent: the jerk when the layer leaves its place or passes 90 degrees moves the core | the change of roll sits at these angles of the roll, not spread out |
| H9 | Side +x is better for a mechanical reason | the difference to +y and -y remains in a test that compares half turns with half turns and keeps tours together; and it disappears when H1 (or another cause) is taken into account |
| H10 | The roll before the turn comes from the turn or handoff before it, in a fixed direction per way of the cube | the place where it arises is the same in most tours and can be named |

**Rules for the words.** Turns: every recorded one-layer turn with stored poses, each once; copies of a turn are used only as copies. Ranges and chance tests keep whole tours together. Outcome 1 is the drift, outcome 2 the twist.
*Established*: chance below 0.05 after dividing by the number of tests tried, same sign in the older (D10, PR2) and newer tours (PR3, PR4, ten aiming tours), and at least a quarter of the outcome's scatter explained in tours left out of the fit.
*Likely*: chance below 0.05 without the division, and the same sign in both parts. *Rejected*: neither. Every test tried is counted, also those that led nowhere. Anything found on the way is marked as found afterwards.
