# What has to change if practice round 4 passes

> **Done on 2026-12-30** on branch `g4-freeze-r4`, not read by a second reader: sections 1 to 4. One statement here was wrong: patches 05 and 09 conflict by themselves, not only because of 04 and 06. Section 5 (a turned target out of reach) is still open; the programs stop and ask.

2026-12-27. Written down only; no version for round 4 is made. State of the branch: `g4-round4-kit` at `982e0d4a`. **The measuring programs stay as they are until then** (checksum `b8df50c1...`, P-274). Labels as elsewhere.

`FACT`, tried with `try_order.sh ... g4-round4-kit`: the merge has no conflict. A0 to A4, B1, B2, B3 and B5 can be applied as they are. The frozen list then has **95 paths, checksum `071eb5c96d57e334776b7a915082e8054bb7ef0e790ef5222b1a1bc53971de34`** (the same as the reader found; it changes with every further entry and with the order).

## 1. The registered freeze patches

| Patch | Why | To do |
|---|---|---|
| 04 | one place in `tests/test_g4_criteria.py` | make again, new checksum, reader |
| 06 | one place in `tools/verify_g4.py` | the same |
| 05, 09, SC1_02 | fail only because 04 and 06 are missing before them (reader: clean once those are solved) | try again |

The new checksums also go into `tools/apply_freeze_patches.sh` (through T1 to T3) and `APPLY_ORDER_VARIANT_B.md`.

## 2. The drafts in this folder

| Draft | Change |
|---|---|
| B2 | allow 95 besides 82, 85 and 90 |
| B3 | 95 instead of 90, checksum `071eb5c9...`; it can be applied unchanged, but its test then fails |
| B4 | old line `== 87` instead of `== 82`, new value 95 |
| A1 | new checksum and row in `GAP_PROGRAMS` (section 3); R11 must also demand the angle (section 4) |
| A1, A3, their tests | the list of the three program checksums (`PROGRAMS`) |
| A2 | the reason for an unreachable target, if the user wants it (section 5) |

## 3. The measuring programs must learn the angle

Today `gap_check.py` measures arm A in the planned pose and accepts a plan without a word about the angle. Round 4 has two programs of its own for this (`pilot_r4/gaps_aimed.py`, `gaps_after.py`). For the scored plans it belongs into the pinned programs:

1. **Input:** the angles from `experiments/D28_g4_planner/aim.py` (reads only the plan and `aim_numbers.json`).
2. **Paths, each with the turned hand** (as `gaps_after.py` lists them from `seq_tour.py`): in to the target, closed, arm B away; arm A's way back to the planned direction; arm B's way to the turn, the turn, its open hand and its way out, with arm A as flown and still turned; what follows until arm A lets go or a carry has led it to a planned posture. The hand-over with both hands (`hand_over`) belongs to it.
3. **Reached or not** by the robot's own tolerance (0.01 mm, 0.001 degrees; the planner's is ten times wider). A word of its own, neither "touches" nor "not measured".
4. **In the result:** the checksum of `aim_numbers.json` and the angle of every aimed receive.
5. **Then:** new checksum in the log with the reason; all tests; the 28 development plans again, once without the angle (every value must be the old one) and once with it; a second reader.

## 4. A result without the angle must be refused

`confirm`, R11 (`read_gap_result`) and with it the fill program: the result must name the registered `aim_numbers.json` (`aim_numbers.sha256`, a frozen path). Tests: a result without the angle, with another table, and with an angle that is not the plan's own (the reader's number 8).

## 5. Open question for the user: a turned target that arm A cannot reach

P-278 names contact, small gaps and unmeasured paths, but not this. It must be answered **before the scored plans are compiled**, and only if round 4 passes. `PROPOSAL`, not asked yet, no answer exists:

> In the scored test arm A takes the cube with a small extra angle. A program can tell beforehand if arm A cannot reach one of these turned places in a drawn tour. **May such a tour then be replaced by the next one drawn, like a tour that touches on paper, and count towards the same 5 %?** I recommend yes: it is certain that this tour would break off with an error, and the decision is made by a program, not by looking at the tours. The report would say how often it happened. The other choice is to stop the whole list each time and ask you.

Against leaving out the angle for that one receive, or making it smaller: the robot would then fly another rule than the one round 4 has tried.
