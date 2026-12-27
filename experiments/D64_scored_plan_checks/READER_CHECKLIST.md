# What an independent reader should check

For somebody who did not write these programs. Sorted by weight. Nothing here needs a simulation.

**State:** read once for the program at `96820eb2` (`docs/REVIEW_D64_GAP_CHECK.md`, `dda3ecba` on `g4-decision-audit`): sound; its findings are worked in. Not covered by that reading: the tests, the plan list in depth, the checksums and the going-on after an interruption (points 5 and 7), an arm to itself and arm to cube by a second way, and everything written afterwards:
- the hand-over in `gap_measure.py`: found right by reading (`13315de2`); its two tests with the robot's shapes have not run;
- the programs, the rule, the question and the corrections were read a second time (`ab3c001c`) and found right; its two small additions are in;
- the drafts in `patch_drafts/`, `try_order.sh` and `ROUND4_CHANGES.md` were read (`308e5298`, `2f6d9c0c`). **New and unread:** how the row with the user's decision is read (`user_decision` in A1, exits 4 and 5 in A2) and `NEXT_STEPS.md`.

1. **Is a gap ever too large?** `gap_measure.py`, class `Real`: which pairs are left out, and why. `self.pairs` (neighbouring links, fingers against their own hand, base against table, fingers against stand), and in `look`: the fingertip on the cube it holds, the turned layer with the hand that turns it, pairs further apart than the smallest gap so far. A pair left out wrongly is a contact nobody sees.
2. **Are all ways there?** Go through one tour in `experiments/D28_g4_planner/seq_tour.py`, phase by phase (T1, R1 to R6, P1, H1 to H6, C1 to C3, TP, TA, TURN, TR), and look for the path in `gap_measure.py` that stands for it. Missing on purpose: repeated receives, stops, fault tours, closing and opening a hand. In particular: does B's hand after a turn really roll as in `op_turn`, and does arm A really start where the previous step left it?
3. **Are the limits the planner's?** `Measure.limits` and `op_turn` against `experiments/D28_g4_planner/compile.py` (transit: `score`, `MIN_CLEAR`, `SELF_CREDIT`; carry: `CARRY_MIN_CLEAR`, `CARRY_STAND_GATE_MM`; turn at the side: `thr`, 0.1 mm).
4. **B's open hand (README section 6).** Done by the reader; the conclusion was wrong and is corrected.
5. **Can a wrong input slip through?** `gap_check.py`: `used_files`, `inputs_of`, `read_part`, the check at the end of `measure`. One hole of this kind was found on 2026-12-26 (a planner file that Python took from its store was missing in the checksums) and closed; look for the next one. Known: files that MuJoCo opens itself are covered only through the checksum of the finished scene.
6. **Do the words stay apart?** `judge`: "touches" at 0 or less, "below the planner's limit" only where the planner has a limit, no path without a word.
7. **The list.** `plan_table.py`, `turns_of`: work out two or three turns of one plan by hand from the start attitude and the carries. The sense of a quarter turn is only a name in the plan; does the text say so clearly enough?
8. **The agreement with 2026-12-24 is not a second method.** The measuring code was taken over from there. It shows that nothing was broken on the way, not that the method is right. For the method see point 1 and the tests `test_known_gaps` and `test_leaving_out_far_pairs_changes_nothing`.
9. **The proposals.** README section 8 and `TEXT_CORRECTIONS_PROPOSAL.md`: do the arguments follow from the numbers? Is anything written as decided that nobody has decided?
