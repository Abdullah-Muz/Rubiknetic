# D59 revision 7: slip across carries, how often slip cannot be measured, two small gaps

> **Section 1 is replaced by revision 8** (`DESIGN_REVISION_8.md`): slip in carries is tested, the rule of this revision is a fallback and off. In section 2 a tour has again about 9 needed checks and 12 poses; the numbers are in revision 8.

2026-12-24. DEVELOPMENT; UNSCORED; NOT IN FORCE. Answers C4, C5 / P1 (`REVIEW_D59_STEP18_INDEPENDENT.md`) and T1, T2 (`REVIEW_REVISION_4_2026-12-24.md`, last section). No MuJoCo, render or simulation. No threshold of G5 was changed and the plan was not edited. Nobody has reviewed this revision.

## 1. C4, C5: slip across carries

`SLIP_ACROSS_CARRIES.md`, sections 5 to 8. In short: **the cube really slides about 1.25 mm in the gripper in every carry of G4's tours. The old check would have stopped 10 of 25 good pilot tours.** Now a carry begins a new reference. Slip during a carry is no longer judged; G5's claim must say so. This needs a row.

| Where | What |
|---|---|
| `slip_interface.py` | `gripper_moved`; the detector forgets its reference when the gripper has moved, also if the cube is not seen at that moment |
| `frozen_reader.py` | no comparison across a move |
| `loop_records.py`, `loop_rescore.py`, `reread.py` | both scorers count a carry as a new stand, each with its own code. **With a second view the reference is that view**, not the first: the cube is turned between them |
| `frame_store.py` | the simulator's slip is counted from the same reference. A duty of the real executor (W-6) |
| `loop_monitor.confirm_points` | counted anew: 104 instead of 141 checks where a flag can appear; 48 instead of 56 without a later O-point; 8 (the last of each tour) without any later look, as before |

C4 passes unchanged. **C5 was changed openly:** it asked for a right measure across a carry, which no code can give. It now asks what the detector says: no slip after the carry, OK while the cube stays, SLIP for 1.6 mm after it; and it still shows that the measure itself is wrong. In one older test the made-up CF4 tours are now
stopped without a name (0 named, 3 stopped; was 2 and 1), because the made-up executor takes no extra look before a carry. The real schedule does (tested).

## 2. How often could a needed slip check not be measured?

**It is not known.** What can be said:

| Source | What it shows |
|---|---|
| G4's records | nothing: they hold no pictures. Only how many checks are needed |
| step 18, synthetic pose series | nothing: missing poses were put in by hand (0 or 10 %), not measured |
| step 17, rendered pictures of 71 states (sets K and T), nominal noise, four cameras | a pose in **71 of 71**. So at most 4.1 % without one (95 %) |
| step 18, the 27 states of set K with fewer cameras | three or four cameras: 27 of 27; one camera alone: up to 26 of 27 missing |

A made-up S8b tour has 7 needed checks; with their references 10 poses must be found. `INFERENCE`, if every pose fails with the same chance and independently:

| Missing poses | Clean tours without a gap | H8 (10 of 12) is reached by this condition alone |
|---|---|---|
| 4.1 % (all that is excluded today) | 66 % | 16 % |
| 1 % | 90 % | 90 % |
| **0.4 %** | 96 % | **99 %** |

**So the stricter H8 rule should not be adopted before about 750 poses without a failure** (0 of 750: at most 0.4 %), or a measured rate below it.

**Which run measures it:**
1. **First and cheapest: S2's 460 states.** The pictures are planned anyway; finding the pose costs 1.0 s each, about 8 minutes. 0 failures: at most 0.65 %.
2. **S5's slip pairs and S8a's 240 pairs** give two poses each at real grasps. S2 and S5 are development stages, so they come before S7. S8a is scored; it may confirm the rate, not choose the rule.
3. **S7** (12 tours, about 120 poses) shows whether whole tours have more gaps than single states: arms in other places, cube 1 to 3 mm beside its place. Alone it is too small (0 of 120: at most 2.5 %).

One condition for all: with the robot mask, because fingers cover edges of the cube. Step 17 had none of a tour's looks after a turn.

## 3. T1, T2

| Gap | Repair |
|---|---|
| **T1** replaced objects in the bare folder mislead the first scorer | the first scorer believes nothing that git hands over. It walks from the head that the remote names, and every commit, folder and file must have the SHA-1 that is its name. This also stops grafts, a shortened history and changed object files (tested), not only `refs/replace` |
| **T2** a frame file cut to nothing passes as the beginning of any tour | a beginning counts only with at least one whole picture; otherwise "nothing is known" and the tour is doubtful. Only the runner itself, in time, may say that a tour had not begun to look. Both scorers, each with its own code. Tested: nothing, half a line, the first line only, half a picture |

**Still open:** a file cut to its first picture passes. The repeat must then show that same picture, so it proves little but not nothing. The counting rule for restarted tours (review, last section) would close it and is not decided.

## 4. Tests

WSL, one process, MuJoCo blocked, in parts under three minutes; no single run of everything.

| File | Result |
|---|---|
| `test_review_attacks.py` | 34 passed, 1 strict expected failure (B1, a file of another branch); C4 and C5 (three cases) are ordinary tests now |
| `test_review_revision5.py` | 20 passed, T1 and T2 among them |
| `tests/test_d59_revision7.py` (new) | 31 passed |
| `test_review_attacks_2.py`, `test_review_attacks_3.py`, `tests/test_d59_monitor.py`, `tests/test_d59_frozen_reader.py` | passed; 5 skipped (saved pictures not at hand) |
| `tests/test_d59_revision4.py`, `tests/test_d59_revision6.py` | 26 and 15 passed |
| `tests/test_d59_revision5.py` | 22 of 27 run and passed. Not run: four cases of a missing witness, and the stop while the remote is away |
| `test_review_revision4.py` | 18 of 19 run and passed; the last one (N8) was cut off by the time limit |
| `tests/test_d59_loop.py` | **not run** (excluded). Read: I expect no failure; what it asks of slip checks was repeated in the new file on its own made-up tour |

## 5. Open

1. The two rows of `SLIP_ACROSS_CARRIES.md`, section 8, and G5's claim about carries.
2. The cause of the slide in carries (G4, needs the simulator).
3. The rate of section 2, before the H8 rule.
4. The 5 mm and 2 degrees are a `PROPOSAL`. The turning of the gripper in a re-centring is not in the records; only its movement was measured.
5. The records give the core of the cube, at the ends of phases. A slide that goes back within a phase is not seen.
