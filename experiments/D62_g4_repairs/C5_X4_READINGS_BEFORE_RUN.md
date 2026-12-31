# The straight-cube test: turns, readings and limits, fixed before any run

2026-12-24, **third version; the program was repaired after a first start that saved nothing usable (section 10)**. DEVELOPMENT, UNSCORED. **No result exists and no value has been seen.** Turns, positions, limits, fit and letters are as before the first start. Every edited copy sets the simulated cube's state by hand: a diagnostic, never part of an evaluation. The user's answers: P-219 (first start), P-231 (second start).

The first version (commit 5a4ee1a2) was reviewed as NOT READY (`docs/REVIEW_STRAIGHT_CUBE_TEST_2026-12-24.md`, 0247a6b4). Its readings, its choice of turns and its counter-check no longer hold. The second version (8195d7ae) got two more corrections (closing check, f2a0d70d): the borders of the letters, and the straight copy's own value. Section 8 lists every change.

**In short.**
- Question: **how much of a large twist goes away when the cube lies straight?** The answer is a share with its uncertainty, not a yes or no.
- Turns: **all four one-layer half turns of PR2 above 1.2 degrees**: s28156 t4, s28160 t8, s28154 t4, s28154 t6. One quarter turn, s28156 t2, stands beside them and does not count.
- **The borders follow the scored risk, not the words.** A share of 0.30 would already lower the risk from 38 to 9 % or from 58 to 23 %. So: **A, a reason to try repair P**, if the whole range is at 0.15 or above. **B, no reason for P**, if the whole range is at 0.10 or below. **C, open**, otherwise.
- **The test can give a reason to try P. It can rule P out only if the copies lie close to a line:** if the true share is 0, B comes out in 90 % of cases at a scatter of 0.1 degrees, in 38 % at 0.2 and in 10 % in the worst case, 0.4.
- Wrong letters (made-up results, not runs): A although the share is 0.10 or less, at most 0.1 %. B although it is 0.15 or more, at most 0.2 % if the effect follows a line, up to 5 % if only the size of the crookedness counts with 0.30; with 0.15, exactly on the border, up to 48 %.
- Time: **3.3 to 5.8 hours** for all five turns, 3.0 to 5.2 for the four half turns.

## 1. The question for the user

> May the **straight-cube test** run? It repeats five recorded turns of practice round 2: the half turns s28156 t4, s28160 t8, s28154 t4 and s28154 t6, and the quarter turn s28156 t2. Shortly before each turn the simulated cube is set **by hand** into other positions in arm A's grip: straight, half as crooked, and crooked the other way. This is only for finding a cause and never part of a run that counts. It takes 3.3 to 5.8 hours and would run beside your other project.

- **A yes to question 2 of `G4_DECISIONS_AFTER_PR3.md` (C5 and X4) does not cover this.** C5 is one of these turns with one position; this test has five turns and four positions.
- **One yes covers both,** the test and running it beside the other project, because the question names both. `FACT`: P-218 names a rule of one MuJoCo job at a time, P-201 (3), and makes an exception for round 3 only; the row below makes one for this test.
- The answer will be a share, not a yes or no; it may stay open, and it does not choose between the ways. Without an answer nothing runs, and the choice rests on what is known today.

**The row to enter after a yes.** It must stand in the **main tree**, `C:\dev\Rubiknetic\docs\DECISION_LOG.md`, on one line. The number, the user's words and the date (twice the same) are open:

```
| P-NNN | **The straight-cube test may run (UNSCORED; diagnostic state edits)** (user, <yyyy-mm-dd>: "<user's words>") One run of `experiments/D62_g4_repairs/run_straight_cube_tests.sh --straight` as fixed in `C5_X4_READINGS_BEFORE_RUN.md`: PR2 half turns s28156 t4, s28160 t8, s28154 t4 and s28154 t6 and quarter turn s28156 t2, the simulated cube set by hand to find a cause, never in a run that counts. It may run beside the user's other project: exception to P-201 (3) for this test only. No other MuJoCo job of this project runs meanwhile. | **APPROVED (USER DECISION <yyyy-mm-dd>)** |
```

The launcher takes exactly one such row. It refuses another status, "not approved" anywhere in the row, an open `<...>`, or a row that does not say "straight-cube test". Checked with a filled copy and seven wrong ones.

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

| Half turns | Range, each side | A, if the share is 0.5 | B, if the share is 0 | the same at scatter 0.1: A at 0.3 / B at 0 | Hours, together |
|---|---|---|---|---|---|
| s28156 t4 | 0.56 | 21 % | 4 % | 54 / 29 % | 0.7 to 1.1 |
| + s28160 t8 | 0.35 | 48 % | 6 % | 90 / 62 % | 1.6 to 2.8 |
| + s28154 t4 | 0.28 | 67 % | 7 % | 98 / 78 % | 2.2 to 3.8 |
| **+ s28154 t6** | **0.24** | **77 %** | **10 %** | **100 / 90 %** | **3.0 to 5.2** |
| + D10 s28145 t12 | 0.21 | 90 % | 13 % | 100 / 97 % | 4.5 to 7.8 |
| + PR3 s28169 t18 | 0.19 | 96 % | 15 % | 100 / 99 % | 6.4 to 11.2 |

**More turns do not help to rule P out in the worst case:** 15 instead of 10 %.

## 4. When a turn counts

1. The unchanged turn repeats the record bit for bit, trace and signals, and its twist to 1e-9 degrees. Otherwise the turn says nothing.
2. A copy is left out, and named, if it crashed, if the pads are more than 1.0 mm in the cube after the edit, if the cube is more than 0.2 degrees away from the position it was set to when the turn begins, or if it still turned in the last 0.5 s by more than 0.02 degrees **more than in the unchanged turn**.
3. The turn counts with the straight copy and at least two others.
4. At least three of the four half turns must count. Otherwise there is no reading.
5. Only in s28156 t4 there are two more copies: the edit with angle zero (more than 0.05 degrees away from the unchanged turn: program error, no reading at all) and the cube moved by 1e-9 m (reported only). If the zero copy itself crashes, the result says that this check is missing.

**The pad-force check is gone as a proof.** The review is right: a force limit presses the fingers, 39.8 N whatever the cube does. The force now only shows a lost grip (below 30 N). Whether the cube came to rest is checked by point 2; that check can fail.

**Not caught:** a cube that shifted sideways in the grip. The shift against the unchanged turn is stored and reported (`shifted_mm`), without a limit.

**Does the edit change the contact?** Yes, at that moment: 1 degree moves the cube's surface by 0.17 mm per 10 mm from the pad's centre, and the pads are only 0.35 to 0.53 mm in. All copies but the unchanged one have this in common, and the fit compares only them.

## 5. The reading, fixed now

**What a share would do to the scored run** (`straight_cube_rule.risk`; my own code, same numbers as the review): chance that at least one of the 20 clean tours has a turn above 2.0 degrees.

| Share | Rayleigh | Weibull |
|---|---|---|
| 0 (today) | 38 % | 58 % |
| 0.05 | 32 % | 52 % |
| **0.10** | **26 %** | **46 %** |
| **0.15** | **21 %** | **40 %** |
| 0.20 | 16 % | 34 % |
| 0.25 | 12 % | 28 % |
| 0.30 | 9 % | 23 % |
| 0.50 | 2 % | 7 % |
| 0.70 or more | 2 % | 3 % |

`ASSUMPTION`: the share comes off the mean square of all half turns, quarter turns stay as they are, pressing makes the cube perfectly straight and does no harm, and the tails have these shapes. Good for the size of the borders, not for the second digit. Why the mean square: if push and crooked part are independent, the share measured on turns picked for being large equals, in the mean,
the crooked part's share of the mean square.

**The letters.** Share = mean over the counting half turns, with its 95 % range. Fall = how much smaller the straight copies are than the records (root mean squares, scatter taken off).

| Letter | Rule | Meaning |
|---|---|---|
| **A** | the **whole** range at 0.15 or above, **and** fall at least 0.10 | **a reason to try P:** the risk could at best fall from 38 to 21 or from 58 to 40 % at the lower border |
| **B** | the **whole** range at 0.10 or below, **and** fall below 0.15 | **no reason for P:** at the very best 38 to 26 or 58 to 46 % |
| **C** | everything else | **open** |

- **If share and straight copy disagree, the letter is C and the reading says "disagree".** Two cases: (1) the range says B, but the straight copies are 0.15 or more smaller. Then only the size of the crookedness may count, not its direction, or the picked value was partly chance; the test cannot tell which. (2) The range says A, but the straight cube twists about as much, in another direction.
- The result always gives: the share and its range, the risk at both ends of the range, the fall, each turn's own share, and each straight copy's twist beside the record.
- A second, wider range treats the four turns as a sample of all large half turns. It is reported, not used for the letter. The quarter turn is reported in the same way and never changes the reading.

**Chances** (1000 made-up results per case; `results/choose_turns_v3_2026-12-24.json`):

| Truth | Scatter 0.1 (range 0.06) | Scatter 0.2 (range 0.12) | Scatter 0.4, worst case (range 0.24) |
|---|---|---|---|
| share 0 | B 90, C 10 % | B 38, C 62 % | B 10, C 90 % |
| share 0.05 | B 39, C 61 % | B 12, C 88 % | B 5, C 95 % |
| share 0.10 | B 2.5, C 97.5 % | B 2, C 98 % | B 2, C 98, A 0.1 % |
| share 0.15 | A 2, C 98 % | A 1, C 98.5, B 0.1 % | A 1, C 98.6, B 0.2 % |
| share 0.20 | A 35, C 65 % | A 12, C 88 % | A 4, C 96, B 0.1 % |
| share 0.30 | A 100 % | A 64, C 36 % | A 19, C 81 % |
| share 0.50 | A 100 % | A 100 % | A 77, C 23 % |
| share 1 | A 100 % | A 100 % | A 100 % |
| only the size counts, 0.15 of the twist (on the border) | C 52, **B 48 %** | C 68, B 32 % | C 89, B 11 % |
| only the size counts, 0.30 of the twist | C 100 % | C 99, B 1 % | C 95, **B 5 %** |
| only the size counts, all of the twist | C 100 % | C 100 % | C 100 % |
| share 0, and 0.4 of the twist was chance of the pick | C 100 % | C 100 % | C 99.8, B 0.2 % |

- **Can the test rule P out?** Only if the scatter is small and the share is close to 0. In the worst case almost never, and never if part of the picked size was chance. A result of C must therefore not be read as "P does not help".
- **Can it give a reason for P?** Yes, for a share of 0.5 in at least 77 %, for 0.3 between 19 and 100 %. For 0.2 usually not.
- `ASSUMPTION`: scatter equal on all axes and independent between copies; the share is the same in the four turns.

**The counter-check is dropped** (small turn s28152 t4). `FACT` (review, recomputed there): it vetoed about a third of the true "crooked cube" results, 93 down to 62 %, because a turn picked for being small is expected to rise. Its purpose, seeing that an edit alone does not lower a picked value, is met by leaving the unchanged turn out of the fit. Veto now: 0 %.

## 6. What a result means

| | Way I (go on with today's robot) | Way II (repair first) | Repair P (press the cube straight) |
|---|---|---|---|
| **A** | its chance does not change: about one in two, 15 to 80 % | has a repair with a reason to be tried | worth trying. The table in section 5 gives what the measured share could bring at best. Not shown: that pressing makes the cube straight and does no harm |
| **B** | unchanged | loses the reason for pressing; joint ranges and speed are untouched | no good reason |
| **C** | unchanged | nothing decided; the share and its range still say what is likely | open. If share and straight copy disagree, straightness may still help |

No result says which way to choose. **Not shown in any case:** the chance of staying below 2.0 degrees; anything about D10's or PR3's code; anything about turns that are small today. The four turns come from three tours.

## 7. The command

In WSL (Ubuntu-24.04), in a window that stays open, after the row exists:

```
bash /mnt/c/dev/Rubiknetic_wt_g5_plan/experiments/D62_g4_repairs/run_straight_cube_tests.sh --straight --approval P-231
```

| Order | Simulated | Wall time |
|---|---|---|
| s28156 t2 (quarter turn, first) | 80 + 27 s | 21 to 37 min |
| s28156 t4 | 146 + 50 s | 39 to 69 min |
| s28160 t8 | 259 + 31 s | 58 to 102 min |
| s28154 t4 | 133 + 33 s | 33 to 58 min |
| s28154 t6 | 207 + 33 s | 48 to 84 min |

- `--dry-run` checks everything, rehearses the saving, and starts nothing. Ctrl-C stops; the same command goes on with the first unfinished turn, which starts from its beginning.
- **Order since the repair:** the quarter turn first, as a trial of the whole way. It does not count. The reading is printed once, after the last turn.
- **A copy that cannot be saved stops everything at once** (exit 7), before the next copy is simulated.
- **A copy whose simulation crashes costs only that copy.** The job is done as long as the unchanged turn is good. A copy killed from outside (for example for lack of memory) gets one more try at the next start; the other turns go on meanwhile, and **no reading is printed before that try**. Only a failed unchanged turn stops the test.
- It refuses while another simulation of this project runs, below 5 GB of available memory, or if any input differs. It looks before each job, not during one: start nothing else of this project by hand.
- Memory: 850 to 950 MB measured in earlier replays, up to twice that while a copy runs (estimate).
- Outputs go to `experiments/D51_pr2_rca/out/` in the worktree of g4-pr2-rca. They are not committed; copy them away after the run.
- Time basis: 12 to 21 s per simulated second in the three rounds. Beside the other project not measured.

**C5 and X4 of D51.** Both still start (448 code files, 51 inputs and all versions equal PR2's; dry run). C5 is contained in this test. X4 (`--x4`, 1.8 to 3.2 h) is approved by P-208 (1), after PR3 by P-209; it asks about a turn of a two-layer tour and adds little for one-layer turns (`INFERENCE`). X6 is not needed for them: the copies measure the scatter themselves. The queue `tools/after_pilot_queue.sh` still refuses beside the
other project (patch LS4 not applied) and takes the file `PILOT_DONE` as the end of round 3; the file came more than a day too early, but round 3 has ended since, so today that is harmless.

## 8. What changed against the first version, and why

| Review | Change |
|---|---|
| S1 mirrored copy not neutral | Agreed. Vectors instead of sizes, two more positions, share with range. A partial share is no longer read as "the turn itself". **One difference to the proposal:** the crooked part is not half the difference of unchanged and mirrored. Case: a turn of 1.5 degrees of which 0.6 is chance of the pick, 0.5 crooked part, 0.4 push. Unchanged and mirrored would then give a share of 0.53, the edited copies 0.33, which is right |
| S2 reading from quarter turns alone | Agreed. Half turns only; the quarter turn beside |
| S3 counter-check | Agreed, dropped |
| S4 pad force | Agreed, replaced by "has the cube come to rest" |
| S5 crash blocks every start | Agreed, repaired |
| S6 s28160 t8 | Agreed, taken; my omission |
| S7 the user's yes | Agreed, the launcher asks for the row; question in section 1 |
| S8 | No longer arises |
| N1 the letters' meaning for P (closing check) | Agreed. Second version: B up to 0.30, "no good reason for P". Wrong, because 0.30 would bring the risk from 38 to 9 %. New borders 0.10 and 0.15, taken from the risk; the letter needs the whole range, so two letters are never named any more: that case is C |
| N2 effect of the size only | Agreed. The straight copies' fall stands beside the share; if they disagree, C. **Stricter than proposed:** the review wanted no B if the straight copy keeps less than half. Case: size alone makes 0.30 of the twist; the straight copy keeps 0.70, so B would stand, although P would bring the risk down to 9 %. My limit is a fall of 0.15 |
| N3 approval row, N4 reading before the second try, N5 crashed zero copy | Agreed, repaired |
| "0.3 to 9 %" and "0.4 %" wrong answers | Withdrawn. They left out the counter-check and the case of a partial cause |

## 9. Checked and not checked

Checked with stand-ins, without MuJoCo: the edits' geometry, the share for known mixtures, the risk against the review's table, each reason to leave out a copy, the ranges, the launcher's order, restart, crash handling, approval row and refusals (`test_d62_straight_cube.py`). The dry run on the real inputs said READY. **Not checked:** a whole real replay up to its saved files, Ctrl-C during a real replay, memory, time beside the other project, and whether 0.2, 0.02, 0.05 degrees and 1.0 mm are well chosen; they are judgement, set before any result.
A curved effect of crookedness widens the range; it is named only through "disagree".

## 10. The first start and the repair (2026-12-24)

**What happened.** Started 14:57:42Z under P-219, stopped by the main session 16:49:50Z. Of s28156 t4 two copies (straight and half) were simulated to the end; both failed **while saving**. The third (minus half) was running. No summary exists, so there is no reading.
**No value was seen:** the main session looked at error lines only; I looked at the error line it passed on, and at names and sizes of the files, and opened none of them.

**Cause.** `FACT`: a turn's result contains an object that JSON does not know, the cube reading `Observation` (`two_arm.py` line 833). In a normal tour it is taken out right after the turn (`seq_tour.py` line 986). The replay stops one step earlier, at the end of the turn, so it is still there.
D51's program saves with `default=float` (line 548), which fails for it. **It would have failed for every copy and also for the unchanged turn, in all five turns and in D51's own C5, X4 and X6.**

**Why nobody saw it.** My stand-ins had a turn's result without that object, and said "copies" were checked although D51's saving had never run with a real result. The mistake is mine.

**What was changed** (D62's own files only; D51's file is untouched, blob `ac0a267c`):

| | |
|---|---|
| saving | D51's program gets a writer that knows every object type. Numbers are written as before, letter for letter (tested) |
| order | s28156 t2 first, then the four half turns as before |
| a copy that cannot be saved | ends everything at once, exit 7. Before: the next copy was simulated |
| after each turn | the launcher checks that all files are there, readable and finite, and that the reading can be made from them. **It prints no value** |
| before each turn | the dry run saves a made-up result through D51's own saving code, with a real `Observation` made by the PR2 program, reads it back and removes it. With the old way this rehearsal gives the same error as the first start (tested) |
| leftovers | renamed to `..._interrupted_<time>`, unread, not deleted |
| approval | P-219 is used up; the launcher takes P-231. **P-231 has a condition the launcher cannot check:** a second reader must have looked at this repair |

**What was not changed:** turns, positions, edits, the moment of the edit, all limits, the fit, the letters (`straight_cube_rule.py` is the same file), the reading, the simulation itself.

**Files of the first start,** in `C:\dev\Rubiknetic_wt_pr2_rca\experiments\D51_pr2_rca\out\`: `D62_s28156_t4/c5_sq/rows.npz` (3,485,491 bytes), `D62_s28156_t4/half/rows.npz` (3,454,976 bytes), `straight_cube/s28156_t4.log` (18,945 bytes). The next start renames folder and log when it comes to s28156 t4. **They are kept and stay unopened until the reading of the second start is made;** they do not enter it.

**Other places that could fail only at the end** (looked for in the whole way from the turn to the reading):

| Place | State |
|---|---|
| other objects in the result: numpy numbers and arrays, missing values, violations, numbers as keys | covered by the same writer |
| disk full, no right to write | rehearsed in the real folder; at least 2 GB free asked for; if it happens anyway: exit 7 at once |
| the trace and the pad forces (`grip.npz`), written after D51's part | now inside the same guard |
| end of a copy (`os._exit`), exit codes, the parent's waiting | whole jobs with real forks and stand-in simulation |
| the final reading | made and written from made-up turns; if it fails, exit 1 and "only the reading is made again" |
| D51's comparison with the record at the end of the unchanged turn | used in earlier replays; not tried here |
| **not covered:** memory at the end of a real copy, a hanging file system | can only show in the trial turn |

| Program | SHA-256 before | SHA-256 now |
|---|---|---|
| `straight_cube_tests.py` | `75c662a9a48789c7cf8328aeee0156593baa8687eadda442637dce5ed5d4f216` | `29d4faa03f569d1f8bb385fb77c5380d9297fe8ebf54fda04e5063588aacaa13` |
| `run_straight_cube_tests.sh` | `b494b680cbff427467af4fe97db238aea01db7655c866d59f94fd3f449efc825` | `6989ed1171e6301415542b882bc632944b8174688c5c89ff3182cae07c09f4db` |
| `straight_cube_rule.py` | `65ef5d72370e5584515a083ae99fec4ccf57da72fea5bba0e27cb3e5ad8dbf13` | `65ef5d72370e5584515a083ae99fec4ccf57da72fea5bba0e27cb3e5ad8dbf13` |

**Checked:** 51 tests; dry run with P-231 on the real inputs: READY; with P-219: refused.
