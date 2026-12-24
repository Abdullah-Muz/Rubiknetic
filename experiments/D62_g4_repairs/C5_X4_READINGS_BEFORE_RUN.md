# The straight-cube test: turns, readings and limits, fixed before any run

2026-12-24. DEVELOPMENT, UNSCORED. **Nothing on this page has been run.** Every edited copy sets the simulated cube's state by hand: a diagnostic, never part of an evaluation. The user has answered nothing on this test.

**In short.**
- **The proposed test is no longer D51's C5.** C5's turn (PR2 s28154 t4) is left out: its cube was only 0.48 degrees crooked, so a high value after straightening would say little. A question to the user must name the new test: *PR2 s28156 turns t2 and t4, s28152 turn t8, and s28152 turn t4 as counter-check, with the cube set by hand in four copies of each turn.*
- P-208 (1) names X4, not C5 and not these turns. The new test needs the user's own yes.
- Time: about 2.5 to 4.4 hours, the first turn after 21 to 37 minutes. Memory up to about 1.9 GB.
- Wrong-answer chance with the readings below: "crooked cube" although the turn itself is the cause **0.3 to 9 %**; "the turn itself" although the crooked cube is the main cause **0.4 %**. All from a made-up scatter model, not from runs.

## 1. What C5 and X4 of D51 are

`FACT`, read from `x_t18_variants.py` (blob ac0a267c, the same on main and g4-pr2-rca).

| | C5 | X4 |
|---|---|---|
| Turn | PR2 s28154 t4, R2, side -y, one-layer, 1.481 degrees, crooked 0.48 | PR2 s28151 t18, D2, side +y, **two-layer** tour, 2.195 degrees, crooked 1.58 |
| What happens | the tour is repeated from its start with its own seed; at 124.5 s the program splits; one copy gets a straight cube and makes the turn; the original goes on unchanged and must repeat the record | the same, split at 530.8 s |
| Code and seed | commit 2276c247, seed 28154, draw 528154 | commit 2276c247, seed 28151 |
| Time | 28 to 49 min | 1.8 to 3.2 h |
| D51's reading | 0.5 or less: crooked cube; 1.0 or more: kind of turn; between: mixed | 0.5 or less: crooked cube; 1.2 to 1.4 mostly about the pad normal: kind of turn |

**Do they still start?** `FACT`, dry run with MuJoCo blocked: 448 code files equal commit 2276c247; 51 inputs equal PR2's manifest; Python, NumPy, SciPy and the installed MuJoCo have PR2's versions; records and plans are there; no earlier output exists. Whether the replay is bit-identical today is not known until it runs.

**What was missing or in the way**
1. The user's yes, for C5 and for the new test alike.
2. `tools/after_pilot_queue.sh` refuses as long as **any** program has MuJoCo loaded; the user's other project has. Patch LS4 (branch g4-post-pr3-plan) would change that; it is not applied. The launcher below does not need it.
3. The queue takes PR3's file `PILOT_DONE` as the end of round 3. That file was written on 2026-12-22, more than a day too early. **Harmless today:** ten records exist, the last of 2026-12-24 02:52. The new launcher counts the ten records instead.
4. D51's program knows only PR2 turns. PR3 s28169 t18 and D10 s28145 t12 would need checkouts of 49cac47f and e3fa63b, new file lists, and 540 and 403 simulated seconds.
5. D51's program has no counter-check for the edit itself, and saves no grip force.

## 2. Which turns can answer the question

`FACT`: all 105 one-layer turns of D10, PR2 and PR3 (`choose_turns.py`, `results/choose_turns_2026-12-24.json`). Over all of them, a turn's twist grows by 0.44 degrees per degree of crookedness for quarter turns (scatter 0.29) and by 0.31 for half turns (scatter 0.50). At zero crookedness the lines give 0.27 and 0.59.

Prediction for a straight cube: **if the crooked cube is the main cause**, 0.27 or 0.59. **If the turn itself is**, the value stays, or falls back to the mean of its kind (0.60 or 0.83), because these turns were picked for being large. All values in degrees.

| Turn | Move, side | Twist | Crooked | Straight, if crooked cube | Straight, if the turn itself | Simulated s | |
|---|---|---|---|---|---|---|---|
| D10 s28145 t12 | U2 -y | 1.82 | 1.37 | 0.59 | 0.83 to 1.82 | 412 | other checkout |
| PR3 s28169 t18 | R2 +x | 1.75 | 1.13 | 0.59 | 0.83 to 1.75 | 548 | other checkout |
| PR2 s28156 t10 | R' +x | 1.52 | 1.39 | 0.27 | 0.60 to 1.52 | 346 | **reserve** |
| **PR2 s28156 t4** | F2 -y | 1.44 | 0.95 | 0.59 | 0.83 to 1.44 | 145 | **chosen** |
| D10 s28147 t8 | B2 -y | 1.42 | 0.85 | 0.59 | 0.83 to 1.42 | 288 | other checkout |
| PR3 s28164 t6 | L2 -y | 1.40 | 0.71 | 0.59 | 0.83 to 1.40 | 204 | other checkout |
| PR3 s28166 t16 | D2 -y | 1.37 | 1.25 | 0.59 | 0.83 to 1.37 | 530 | other checkout |
| **PR2 s28156 t2** | R' +x | 1.29 | 1.08 | 0.27 | 0.60 to 1.29 | 80 | **chosen** |
| D10 s28149 t6 | B2 +y | 1.24 | 1.58 | 0.59 | 0.83 to 1.24 | 219 | other checkout |
| **PR2 s28152 t8** | R' +x | 1.23 | 1.21 | 0.27 | 0.60 to 1.23 | 284 | **chosen** |
| *PR2 s28154 t4 (C5)* | R2 -y | 1.48 | 0.48 | 0.59 | 0.83 to 1.48 | 133 | left out |
| **PR2 s28152 t4** | B2 +y | **0.30** | 1.00 | stays small | stays small | 126 | **counter-check** |

**Why C5's turn does not help.** By the line, 0.48 degrees of crookedness explain 0.15 of its 1.48 degrees. A straight cube would then still give about 1.3, whichever cause is right. The second reader's objection holds.

**One turn cannot decide.** Chance of each reading (section 4), 20,000 made-up results per row, scatter as in the records:

| Set | Crooked cube is the cause: right / wrong | Turn itself, value stays: right / wrong | Turn itself, value falls to its mean: wrong |
|---|---|---|---|
| C5's turn alone | 58 / 22 % | 85 / 6 % | 23 % |
| s28156 t2 and s28152 t8 (quarter turns only) | 97 / 0.1 % | 91 / 0.6 % | 8 % |
| **chosen three** | **93 / 0.4 %** | **94 / 0.3 %** | **9 %** |
| chosen three plus s28156 t10 | 98 / 0.1 % | 98 / 0 % | 5 % |
| half turns s28156 t4, D10 s28145 t12, PR3 s28169 t18 | 70 / 8 % | 99 / 0.1 % | 13 % |

The rest of each row is "in between". Two quarter turns would be the smallest set. The third, a half turn, is in because half turns carry most of the risk. `ASSUMPTION`: the copies scatter like different turns do. If crookedness matters only as much as the average line says, "crooked cube" comes out in 51 % and "in between" in 46 %: **a partial cause will often stay undecided.**

## 3. Does the edit itself change the grip?

- `FACT`: just before the turn arm A's two pads press with 39.8 N together (39.56 to 39.90 over the 105 turns) and are pressed 0.35 to 0.53 mm into the cube.
- `FACT` (arithmetic): turning the cube by 1 degree moves its surface under the pad by 0.17 mm per 10 mm from the pad's centre, unless it turns about the pads' own axis. That is a large share of 0.4 mm. **So yes: at the moment of the edit pressure and friction under the pads change.** In the chosen large turns 0.83 to 1.04 of the crookedness is about the pads' own axis, where the pads only slide.
- `FACT`: 2.0 to 2.5 simulated seconds pass between the edit and the start of the turn. `INFERENCE`: the force has time to settle. The friction history does not come back.

Therefore each turn runs as **five** versions from the same moment:

| Version | What it shows |
|---|---|
| unchanged | the control: must repeat the record |
| straight | the question |
| **mirrored** (the same crookedness the other way round) | an edit of the same kind and twice the size that does **not** straighten. If it lowers the value as well, the edit or chance did it, not the straightness |
| **zero** (the same edit with angle zero) | the program's own effect |
| **moved by 1e-9 m** (D51's X6 edit) | how much the value jumps by itself |

Limit of the mirrored version: the arms' own tilt is not mirrored. By the tilt rule s28156 t4 would get 1.63 instead of 2.25, not the same.

## 4. The readings, fixed now

**A turn counts only if all of this holds.** Otherwise it says nothing:
1. the unchanged turn repeats the record bit for bit, trace and signals, and its twist to 1e-9 degrees (s28156: 1.292628 and 1.443942; s28152: 1.229167 and 0.296827);
2. all four copies ended without an error;
3. straight copy: at most 0.01 degrees crooked after the edit and at most 0.2 just before the turn; no pad more than 1.0 mm in the cube after an edit (D51's 0.5 mm would throw out good edits, the pads are already up to 0.53 mm in);
4. mirrored copy: just before the turn still at least half as crooked as the control;
5. zero copy within 0.05 degrees of the control; the 1e-9 m copy within 0.3;
6. pad force just before the turn within 1.0 N of the control, for the straight and the mirrored copy.

If exactly one of the three large turns does not count, s28156 t10 takes its place. If two do not count: undecided.

**Reading over the three large turns** (means; `straight_cube_rule.py`):

| Reading | Rule | What it means |
|---|---|---|
| **A** | straight at most 0.75 **and** mirrored at least 0.40 above straight | a straight cube turns clearly less |
| **B** | straight at least 1.00, **or** straight above 0.75 and mirrored at most 0.10 above it | the twist stays although the cube is straight |
| **C** | everything else, also "both low" | in between |

Counter-check: if in reading A the small turn (0.30) **rises** by more than 0.5 with a straight cube, the reading becomes C: straightening then only mixes the values.

| | Way I (go on with today's robot) | Way II (repair first) | Repair P (press the cube straight) |
|---|---|---|---|
| **A** | its risk is unchanged: about one in two, 15 to 80 % | has a cause to work on | has a reason. Not shown: that pressing really makes the cube straight and does no harm |
| **B** | unchanged | loses its only listed repair for this twist; its other reasons (joint ranges, speed) are untouched | has no reason |
| **C** | unchanged | no help from this test | open; the size of the fall (control minus straight) is the most P could gain |

No reading says which way to choose.

**What it cannot show.** The size of the risk or of a gain: that needs many turns. Anything about turns with a straight cube and a large twist (like C5's). Side +y half turns with a large twist. Two of the three large turns share one tour and one draw of friction; all are from PR2's code, not PR3's. The three were picked for being large, so some fall is expected anyway; the mirrored copy is there for that.

## 5. Are X4 and X6 still worth their time?

- **X4** (1.8 to 3.2 h) asks about a turn of a two-layer tour, crooked mostly about another axis (1.55 of its 1.58 degrees about the gripper's own axis). `INFERENCE`: it explains why PR2 failed there; for one-layer turns it adds little. It is approved (P-208 (1), after PR3 by P-209) and starts only with `--x4`; its result is read by D51's own rule.
- **X6** as D51 planned it repeats the same two-layer turn for another 1.8 to 3.2 h. Its question, whether the value jumps by itself, is asked here for every chosen turn with one extra copy of 2 to 3 minutes. For one-layer turns X6 is then not needed. D51 wants X6 before X4 is read; that still holds for X4.

## 6. The command

In WSL (Ubuntu-24.04), in a window that stays open:

```
bash /mnt/c/dev/Rubiknetic_wt_g5_plan/experiments/D62_g4_repairs/run_straight_cube_tests.sh --straight
```

- `--dry-run` checks everything and starts nothing. `--reserve` runs s28156 t10, `--x4` runs X4.
- One turn after another: s28156 t2, t4, then s28152 t4, t8, then the reading. While a copy runs, the original waits; only one of them computes.
- Ctrl-C stops it. The same command goes on with the first unfinished turn; an interrupted turn starts again from its beginning.
- It refuses while another simulation of this project runs, below 5 GB of available memory, or if any input differs. The other project is named and left alone.
- Outputs go to `experiments/D51_pr2_rca/out/` in the worktree of g4-pr2-rca, not committed.

| | Simulated | Wall time |
|---|---|---|
| s28156 t2 (first turn; the reading comes only after all four) | 80 + 27 s | 21 to 37 min |
| all four turns | 636 + 121 s | **2.5 to 4.4 h** |
| reserve | 346 + 27 s | 1.2 to 2.2 h |
| X4 | 539 + 8 s | 1.8 to 3.2 h |

Measured basis: 12 to 21 s of wall time per simulated second in the three rounds, 14.6 to 16.8 in four earlier replays of this kind; those needed 850 to 950 MB, here up to twice that while a copy runs. Beside the other project it may be slower; that was not measured.

## 7. Checked and not checked

Checked with stand-ins, without MuJoCo: the edits' geometry, each reason not to count, the readings, the launcher's order, restart and refusals (`test_d62_straight_cube.py`). The dry run on the real inputs said READY. **Not checked:** a real replay, `os.fork` with this program, Ctrl-C during a real replay, the pad force after an edit, and whether 1.0 N, 0.05 and 0.3 degrees are well chosen; they are judgement, set before any result.
