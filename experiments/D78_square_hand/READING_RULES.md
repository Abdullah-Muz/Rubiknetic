# D78: how the copies are read (written before anything is flown)

2027-01-01. DEVELOPMENT; UNSCORED. Not flown, not approved. The numbers below are in `read.py`; its tests check ties, missing copies and every word. **A change after the first start is not allowed.**

## What is compared

Five half turns of practice round 4: **s28176 t2, s28178 t4, s28178 t16, s28173 t2, s28173 t14.** They were picked because they were bad or are like bad ones. So no rate follows from any result.

| Name | What is different from the record | Who could do it |
|---|---|---|
| flown | nothing. Must be equal to the record bit for bit before the copies and again after the turn: every stored state, every sensor sample, every number of the move | – |
| **squared** | before arm B closes, its last joint turns until the hand stands as the plan has it | the robot, from its own joints |
| no_lean | the simulated cube is turned by hand about its centre until it no longer leans about the turn's axis; its tilt across the axis stays | nobody: a diagnosis, an edit of the state |
| both | no_lean, then squared | nobody |

The three copies start 1.3 s later than the record. Drift and twist are what the robot's own `move()` measures, as in every tour.

## When a copy helps

All of these, over the five turns:

1. Sum of the squared **drift** at most 2/3 of the flown turns' sum.
2. Less drift in at least **three** of the five turns. (s28173 t14 alone is 40 % of the sum; one turn must not make the word.)
3. Sum of the squared **twist** at most 1.05 times the flown turns' sum. **Less drift with more twist is no remedy.**
4. No single turn with more than 0.1 degrees more drift or more than 0.3 degrees more twist.
5. No turn newly above a limit of G4 (drift 1.0, twist 2.0).
6. The robot did not stop the turn, and the simulation did not come apart. If either happens, the copy does not help: this is a result, not a gap.

**Ties:** a value exactly on a line keeps the rule. **No rounding** before the comparison.

## The word

| squared | no_lean | both | Word | What it means |
|---|---|---|---|---|
| helps | any | any | **THE ROLLED HAND IS A CAUSE** | squaring is worth developing. If no_lean helps, too, this is said beside it |
| does not | helps | any | **THE LEAN IS THE CAUSE** | squaring alone is no remedy; the lean would have to be foretold or seen |
| does not | does not | helps | **ONLY BOTH TOGETHER HELP** | squaring alone is no remedy |
| does not | does not | does not | **NEITHER** | no repair is proposed |
| does not | one of them cannot be read | | **SQUARING IS NO REMEDY** | nothing is said about the lean |
| cannot be read | any | any | **NOT DECIDED** | nothing is said about the remedy |

None of these words changes the robot, the frozen program or D76's recommendation. After "THE ROLLED HAND IS A CAUSE" come a program, development tours, a practice round and a new freeze, each with a yes of the user.

## When a copy does not count

A copy is read only if all five turns count. One that does not count is named with its reason and is not flown again.

- **squared, both:** the last joint was not turned (more than 10 degrees missing, the hand's axis more than 3 degrees off, or less than 5 degrees left to the joint's limit); or more than 0.5 degrees are left before the grip; or **squaring moved the cube** by more than 0.1 degrees or 0.1 mm in arm A's hand.
- **no_lean, both:** when the move begins the cube leans by more than 0.2 degrees or its tilt has changed by more than 0.2; or a pad is pressed more than 1.0 mm into the cube; or arm A holds with less than 30 N. (Lines of P-233.)

## A flown turn that is not equal to its record, a break, the end of the hours

- **Not equal:** the program stops, no sealed file is opened, no word. It is reported as a program error.
- **Broken off from outside:** the flight begins again from its start; its old files are put aside unread. After the third break of one flight the work pauses.
- **9.0 hours used up, or given up by hand:** the word is NOT DECIDED if one of the three flights is missing, and no sealed file is opened.
- The sealed files are opened once, by `read.py`, after everything has ended. Until then there are only names and times (`out/PROGRESS.txt`).

## Reported beside the word, without a rule

For every turn and copy: drift, twist, slip, opening of arm B's fingers during the roll, torque about the tool, turn error, how deep the pads are pressed, arm A's finger force; **how far the hand still stands rolled before the grip and when the roll begins**; the cube's crookedness before, after the change, gripped and after the turn; what the last joint did; how far squaring moved the cube. Both sums also without s28173 t14. New: how far every single piece that should stay turned in arm A's hand.

**s28173 t2 checks the edit:** its cube leans by 0.03 degrees only, so no_lean changes next to nothing there. If its drift or twist differs from the flown turn by more than 0.1 degrees, the 1.3 s of waiting or the edit itself matter, and that is said beside the word.
