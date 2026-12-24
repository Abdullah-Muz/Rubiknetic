# The straight-cube test: turns, readings and limits, fixed before any run

2026-12-24, **second version**. DEVELOPMENT, UNSCORED. **Nothing on this page has been run.** Every edited copy sets the simulated cube's state by hand: a diagnostic, never part of an evaluation. The user has answered nothing on this test.

The first version (commit 5a4ee1a2) was reviewed as NOT READY (`docs/REVIEW_STRAIGHT_CUBE_TEST_2026-12-24.md`, 0247a6b4). Its readings, its choice of turns and its counter-check no longer hold. Section 8 lists every change.

**In short.**
- Question: **how much of a large twist goes away when the cube lies straight?** The answer is a share with its uncertainty, not a yes or no.
- Turns: **all four one-layer half turns of PR2 above 1.2 degrees**: s28156 t4, s28160 t8, s28154 t4, s28154 t6. One quarter turn, s28156 t2, stands beside them and does not count.
- Error chances (made-up results, not runs): for a true share of 0 or 1 the opposite letter never came up in 1500 tries each. The 95 % range misses the true share in 5 to 6 %. In the worst case the range is 0.24 wide on each side, and about one result in three names two neighbouring letters.
- Time: **3.3 to 5.8 hours** for all five turns, 3.0 to 5.2 for the four half turns.

## 1. The question for the user

> May the **straight-cube test** run? It repeats five recorded turns of practice round 2: the half turns s28156 t4, s28160 t8, s28154 t4 and s28154 t6, and the quarter turn s28156 t2. Shortly before each turn the simulated cube is set **by hand** into other positions in arm A's grip: straight, half as crooked, and crooked the other way. This is only for finding a cause and never part of a run that counts. It takes 3.3 to 5.8 hours and would run beside your other project.

- **A yes to question 2 of `G4_DECISIONS_AFTER_PR3.md` (C5 and X4) does not cover this.** C5 is one of these turns with one position; this test has five turns and four positions.
- **"Beside your other project" needs its own yes.** `FACT`: P-218 names a rule of one MuJoCo job at a time, P-201 (3), and makes an exception for round 3 only.
- The launcher asks for the number of the decision-log row and refuses if that row does not contain the words "straight-cube test".

## 2. What is measured

The twist of a turn has a direction: every copy stores it as a vector in arm A's axes. Each turn runs from its recorded start up to 2.0 to 2.5 simulated seconds before arm B grips. From that one moment it runs on several times, with the cube at x times its recorded crookedness:

| Copy | x |
|---|---|
| unchanged, must repeat the record | 1 |
| half | 0.5 |
| straight | 0 |
| minus half | -0.5 |
| mirrored | -1 |

Fit over the four **edited** copies: **twist(x) = push + x times crooked part**. The **share** is the crooked part along the recorded twist, divided by the recorded twist.

- The unchanged turn is **not** in the fit. It was picked for being large; in the fit it would make the share too large. What it has beyond push and crooked part is reported as "left over".
- How well the four copies lie on one line measures the scatter. If every edit draws the turn anew, or the effect is bent, the copies do not lie on a line and the range becomes wide by itself.

**What each hypothesis predicts**, as vectors (x, y = pads' axis, z; degrees). Share s: straight = (1 - s) times the record, mirrored = (1 - 2s) times the record.

| Turn | Move, side | Crooked | Recorded twist | Straight / mirrored, if all crooked cube (s = 1) | if half (s = 0.5) | if the turn itself (s = 0) |
|---|---|---|---|---|---|---|
| s28156 t4 | F2 -y | 0.95 | (-1.22, 0.72, -0.27) | 0 / (1.22, -0.72, 0.27) | (-0.61, 0.36, -0.14) / 0 | both as recorded |
| s28160 t8 | R2 +x | 0.69 | (-1.12, -1.08, -0.12) | 0 / (1.12, 1.08, 0.12) | (-0.56, -0.54, -0.06) / 0 | both as recorded |
| s28154 t4 | R2 -y | 0.48 | (-0.95, 1.13, -0.07) | 0 / (0.95, -1.13, 0.07) | (-0.48, 0.57, -0.04) / 0 | both as recorded |
| s28154 t6 | L2 +y | 0.40 | (-0.21, -1.39, -0.44) | 0 / (0.21, 1.39, 0.44) | (-0.11, -0.70, -0.22) / 0 | both as recorded |

The middle column shows why the first version was wrong: at a share of one half the mirrored copy has **no** twist.

## 3. Why these turns

`FACT`: nearly all of the risk lies in half turns (review: 37 of 38 % in the Rayleigh model). PR2 has exactly four one-layer half turns above 1.2 degrees. **All four are taken, however crooked their cube was.** Picking only clearly crooked ones would make the share look larger than it is for large half turns in general. They cover the sides +x, +y and twice -y.

- **s28160 t8 was missing before by my fault.** The first table was cut at a crookedness of 0.70 and this turn has 0.69; the page did not say so.
- **C5's own turn, s28154 t4, is back.** With a yes-or-no reading its small crookedness (0.48) made it useless. With a share it counts like the others.
- **D10 s28145 t12 (1.82) and PR3 s28169 t18 (1.75) are not proposed.** They are the largest, but each needs another checkout, a new file list and changes to D51's program, which knows PR2 only, and 1.5 to 2.6 and 1.9 to 3.4 hours more.

**What each further turn buys** (worst case: every edit draws the turn anew, scatter 0.4 degrees per axis; measured scatter of the records 0.39):

| Half turns | Range, each side | Exactly one letter, if s is 0 or 1 | Hours, together |
|---|---|---|---|
| s28156 t4 | 0.56 | 18 to 20 % | 0.7 to 1.1 |
| + s28160 t8 | 0.35 | 37 to 40 % | 1.6 to 2.8 |
| + s28154 t4 | 0.28 | 54 % | 2.2 to 3.8 |
| **+ s28154 t6** | **0.24** | **64 to 69 %** | **3.0 to 5.2** |
| + D10 s28145 t12 | 0.21 | 79 to 80 % | 4.5 to 7.8 |
| + PR3 s28169 t18 | 0.19 | 88 % | 6.4 to 11.2 |

If the copies lie well on a line (scatter 0.1), one turn gives 0.14 and four give 0.06.

## 4. When a turn counts

1. The unchanged turn repeats the record bit for bit, trace and signals, and its twist to 1e-9 degrees. Otherwise the turn says nothing.
2. A copy is left out, and named, if it crashed, if the pads are more than 1.0 mm in the cube after the edit, if the cube is more than 0.2 degrees away from the position it was set to when the turn begins, or if it still turned in the last 0.5 s by more than 0.02 degrees **more than in the unchanged turn**.
3. The turn counts with the straight copy and at least two others.
4. At least three of the four half turns must count. Otherwise there is no reading.
5. Only in s28156 t4 there are two more copies: the edit with angle zero (more than 0.05 degrees away from the unchanged turn: program error, no reading at all) and the cube moved by 1e-9 m (reported only).

**The pad-force check is gone as a proof.** The review is right: a force limit presses the fingers, 39.8 N whatever the cube does. The force now only shows a lost grip (below 30 N). Whether the cube came to rest is checked by point 2; that check can fail.

**Does the edit change the contact?** Yes, at that moment: 1 degree moves the cube's surface by 0.17 mm per 10 mm from the pad's centre, and the pads are only 0.35 to 0.53 mm in. All copies but the unchanged one have this in common, and the fit compares only them.

## 5. The reading, fixed now

The share over the counting half turns, with its 95 % range (`straight_cube_rule.py`). The letters are only names for ranges of the share:

| Letter | Share | In words |
|---|---|---|
| **B** | 0.30 or less | mostly the turn itself |
| **C** | 0.30 to 0.70 | both; the number says how much |
| **A** | 0.70 or more, **and** with a straight cube at most half of the recorded size is left | mostly the crooked cube |

- **Every letter that the 95 % range touches is named.** "B or C" is a proper result. "B or C or A" means: undecided.
- The page of results always gives the number first, then each turn's own share.
- A second, wider range treats the four turns as a sample of all large half turns. It is reported, not used for the letter.
- The quarter turn is reported in the same way, and never changes the reading.

| True share | Scatter 0.1 | Scatter 0.4 (worst case) |
|---|---|---|
| 0 | B 100 % | B 69, B or C 31 % |
| 0.15 | B 99.8 % | B 24, B or C 76 % |
| 0.40 | C 88, B or C 12 % | B or C 85, C 12, undecided 2, B 0.5 % |
| 0.50 | C 100 % | B or C 48, C 22, undecided 18, C or A 12 % |
| 0.60 | C 89, C or A 11 % | C or A 55, undecided 23, B or C 13, C 9 % |
| 0.85 | A 99.8 % | C or A 78, A 21, undecided 1 % |
| 1 | A 100 % | A 64, C or A 36 % |

On a border (0.30 or 0.70) the wrong side alone is named in 2.5 to 3 %. `ASSUMPTION`: scatter equal on all axes and independent between copies; the share is the same in the four turns.

**The counter-check is dropped** (small turn s28152 t4). `FACT` (review, recomputed there): it vetoed about a third of the true "crooked cube" results, 93 down to 62 %, because a turn picked for being small is expected to rise. Its purpose, seeing that an edit alone does not lower a picked value, is met by leaving the unchanged turn out of the fit. Veto now: 0 %.

## 6. What a result means

| | Way I (go on with today's robot) | Way II (repair first) | Repair P (press the cube straight) |
|---|---|---|---|
| **A** | its chance does not change: about one in two, 15 to 80 % | its repair has a reason to be tried | at most the share times the twist can go away. Not shown: that pressing makes the cube straight and does no harm |
| **C** | unchanged | part of the twist can be repaired this way; the number says how much | the same |
| **B** | unchanged | loses the reason for pressing; joint ranges and speed are untouched | no good reason |
| undecided or none | unchanged | nothing learned | nothing learned |

No result says which way to choose. **Not shown in any case:** the chance of staying below 2.0 degrees; anything about D10's or PR3's code; anything about turns that are small today. The four turns come from three tours.

## 7. The command

In WSL (Ubuntu-24.04), in a window that stays open, after the row exists:

```
bash /mnt/c/dev/Rubiknetic_wt_g5_plan/experiments/D62_g4_repairs/run_straight_cube_tests.sh --straight --approval P-NNN
```

| Order | Simulated | Wall time |
|---|---|---|
| s28156 t4 | 146 + 50 s | 39 to 69 min |
| s28160 t8 | 259 + 31 s | 58 to 102 min |
| s28154 t4 | 133 + 33 s | 33 to 58 min |
| s28154 t6 | 207 + 33 s | 48 to 84 min |
| s28156 t2 (quarter turn) | 80 + 27 s | 21 to 37 min |

- `--dry-run` checks everything and starts nothing. Ctrl-C stops; the same command goes on with the first unfinished turn, which starts from its beginning.
- **A crashed copy costs only that copy.** The job is done as long as the unchanged turn is good. A copy killed from outside (for example for lack of memory) gets one more try at the next start; the other turns go on meanwhile. Only a failed unchanged turn stops the test.
- It refuses while another simulation of this project runs, below 5 GB of available memory, or if any input differs. It looks before each job, not during one: start nothing else of this project by hand.
- Memory: 850 to 950 MB measured in earlier replays, up to twice that while a copy runs (estimate).
- Outputs go to `experiments/D51_pr2_rca/out/` in the worktree of g4-pr2-rca. They are not committed; copy them away after the run.
- Time basis: 12 to 21 s per simulated second in the three rounds. Beside the other project not measured.

**C5 and X4 of D51.** Both still start (448 code files, 51 inputs and all versions equal PR2's; dry run). C5 is contained in this test. X4 (`--x4`, 1.8 to 3.2 h) is approved by P-208 (1), after PR3 by P-209; it asks about a turn of a two-layer tour and adds little for one-layer turns (`INFERENCE`). X6 is not needed for them: the copies measure the scatter themselves. The queue `tools/after_pilot_queue.sh` still refuses beside the
other project (patch LS4 not applied) and takes the file `PILOT_DONE` as the end of round 3; the file came more than a day too early, but round 3 has ended since, so today that is harmless.

## 8. What changed against the first version, and why

| Review | Change |
|---|---|
| S1 mirrored copy not neutral | Agreed. Vectors instead of sizes, two more positions, share with range. A share of 30 to 70 % is now C and no longer "the turn itself". **One difference to the proposal:** the crooked part is not half the difference of unchanged and mirrored. Case: a turn of 1.5 degrees of which 0.6 is chance of the pick, 0.5 crooked part, 0.4 push. Unchanged and mirrored would then give a share of 0.53, the edited copies 0.33, which is right |
| S2 reading from quarter turns alone | Agreed. Half turns only; the quarter turn beside |
| S3 counter-check | Agreed, dropped |
| S4 pad force | Agreed, replaced by "has the cube come to rest" |
| S5 crash blocks every start | Agreed, repaired |
| S6 s28160 t8 | Agreed, taken; my omission |
| S7 the user's yes | Agreed, the launcher asks for the row; question in section 1 |
| S8 | No longer arises |
| "0.3 to 9 %" and "0.4 %" wrong answers | Withdrawn. They left out the counter-check and the case of a partial cause |

## 9. Checked and not checked

Checked with stand-ins, without MuJoCo: the edits' geometry, the share for known mixtures, each reason to leave out a copy, the ranges, the launcher's order, restart, crash handling, approval row and refusals (`test_d62_straight_cube.py`). The dry run on the real inputs said READY. **Not checked:** a real replay, `os.fork` with this program, Ctrl-C during a real replay, memory, time beside the other project, and whether 0.2, 0.02, 0.05 degrees and 1.0 mm are well chosen; they are judgement, set before any result.
A curved effect of crookedness would widen the range but not be named.
