# D73: the drift of the layers that should stay still, the narrowest margin of round 4

2027-01-01. UNSCORED; records only, no simulation, no planner; the scored plans were not opened. Nothing frozen is changed. Labels: `FACT` counted from records, `INFERENCE` reckoned from them.

**Correction, 2027-01-01, later the same day: the start is no second narrow place.** The 181 starts of section 4 include 23 development starts of D26 in which the cube had been set up to 2 mm off per axis on purpose; the scored run draws up to 1 mm. The two worst, 2.85 and 2.66 mm, are of that kind. With the registered range (`start_correction.py`): 148 starts, worst 2.57 mm; the 54 tours of random plans among them 2.19 mm. The offset follows almost exactly from the draw (along x 0.75 mm + 1.11 times the draw, scatter 0.21; along z the draw - 0.15); none of 400,000 made-up draws lies above 3.0 mm, and the worst corner with the worst scatter gives 2.86. **"About 5 %" and "about 1 in 20" below are wrong for the scored run; the danger is next to nothing.** The sentences stand as they were told to the user. Drift and twist are not touched.

**Second reading, the same evening** (`../D75_early_release_margin/REVIEW_2027-01-01.md`): counts, largest values and the comparison with and without the angle came out the same from the raw records. Its own reckoning of a turn beyond one of the two limits has **38 % for the 20 clean tours and 43 % with the turns of the planned-fault tours** (11 to 71 % fits; `../D76_before_the_scored_choice/second_reading.py`); "about 1 in 3" below is the friendly end. **What is said to the user now: about 4 in 10.** Left open there: s28173 t14 was never flown without the angle, so nobody knows whether aiming made it better or worse. And it counts 158 usual starts where the correction above has 148: the ten aiming tours are missing there, with the same largest value.

## To be said to the user

> In round 4 the narrowest margin was not the one I had named to you. I told you about the twist of the cube: 1.78 degrees, 2.0 are allowed. In the same round the layers that should stay still turned by 0.97 degrees in one turn, and there only 1.0 is allowed. That tour passed by less than three hundredths of a degree. The number stood in the round's report, and I did not see it before you confirmed the round and approved the freeze. No result changes: all ten tours passed, and no rule has to change.
> For the scored test it means: a turn can break one of two limits, not only one. The chance that this happens at least once in the 20 clean tours is about 1 in 3, by simple counting a little under 1 in 2; anything from about 1 in 25 to 2 in 3 fits the records. That is as much as I had told you for the twist alone, because round 4 itself speaks for a smaller twist. One more narrow place was never named: how far the cube may lie off its place after the pick-up. 181 starts were good, but the worst lay 2.85 mm off, and the limit is 3.0. That adds about 1 in 20. Other dangers come on top, above all a false alarm of the drop check. So "about even at best" still holds, and one bad tour means "not passed".

## 1. What the records say (`FACT`; `results/turns.json`, `results/drift.json`)

*Drift:* the largest turning of a piece outside the turned layer, about the turn's axis, seen from the cube's core. Limit 1.0 degree.

| Turns, one-layer grip | Turns | Mean drift | Above 0.5 | Largest drift | Twist in that turn |
|---|---|---|---|---|---|
| Round 1 (D10) | 15 | 0.28 | 1 | 0.64 (s28145 t12) | 1.82 |
| Round 2 (PR2) | 30 | 0.24 | 3 | 0.52 (s28160 t10) | 0.68 |
| Round 3 (PR3) | 60 | 0.21 | 2 | 0.62 (s28169 t2) | 1.32 |
| **Round 4 (PR4)** | 60 | 0.26 | 4 | **0.97 (s28173 t14)** | 1.71 |
| Ten aiming tours | 60 | 0.24 | 3 | 0.57 (887107 t2) | 0.86 |
| Development tours | 39 | 0.20 | 2 | 0.80 (28143 t2) | 1.37 |
| *With the two-layer grip, which is no longer used:* rounds 1 and 2 | 35 | 0.37 | 6 | 1.39 (s28151 t18) | 2.20 |

The next four rows split the 225 one-layer turns of the four rounds and the ten aiming tours:

| | Turns | Mean drift | Above 0.5 | Largest |
|---|---|---|---|---|
| half turn, aimed | 54 | 0.29 | 5 | 0.97 |
| half turn, not aimed | 37 | 0.25 | 4 | 0.64 |
| quarter turn | 134 | 0.22 | 4 | 0.54 |
| right after arm A took the cube / after a carry / first step of the tour | 198 / 20 / 7 | 0.24 / 0.27 / 0.12 | 12 / 1 / 0 | 0.97 / 0.51 / 0.20 |

- **Tours that failed by drift:** one, s28151 of round 2 (two-layer grip), and the same turn was above the limit of the twist, too. **By drift alone: none.** In the four rounds and the ten aiming tours four turns broke a limit, three of them by the twist only.
- Two early development tours with the two-layer grip (29889 and 29890, first try of the turn) had 1.57 and 1.73 with a twist below 2.0; there a guard had stopped the turn.
- **0.97 stands far out.** The next aimed half turn has 0.68.
- Most large values come from one side: 11 of the 13 turns above 0.5 are turns with arm B at -y (60 of the 225 turns).

## 2. Is it the twist once more? Partly

- `FACT`: drift and twist go together only loosely (correlation 0.46 over 225 turns). Of the 22 turns with the largest drift 6 are among the 22 with the largest twist. The turn with the largest twist of round 4 (1.78) has a drift of 0.36; 887114 t16 (2.12) has 0.29.
- `FACT`: **the two largest drifts of all tours that ended belong to the only two turns in which the cube rolled by more than 1 degree about the turn's own axis** in arm A's hand: s28173 t14 (1.35) and s28151 t18 (1.81). `INFERENCE`: there the turned layer drags the core along while arm A's pads hold the outer pieces, so the roll itself appears as drift. Such a turn is hit by both limits. Two turns are few.
- `FACT`: in five turns of PR2 whose cube had been set straight by hand (P-233, diagnosis only) the drift became smaller in all five; the mean square fell from 0.150 to 0.057 deg². So the crooked cube is one cause, as for the twist. The five were picked for a large twist.
- **Aiming does not help here** (`FACT`): 40 half turns exist with and without the angle. The mean square of the drift is 1.01 times as large with it (95 %: 0.86 to 1.20), smaller in 20 of 40. In the same turns the mean square of the twist fell by 41 %. The drift of a turn stays nearly what it was (correlation 0.81 between the two flights). **So it is a danger of its own, and the change made after round 3 does not touch it.**

## 3. How likely is it in the scored run? (`INFERENCE`)

Turns reckoned with: 32 half and 88 quarter turns in the 20 clean tours, as the registration states them (§0 item 12). Basis: the 54 aimed half turns of round 4 and the aiming tours, and all 134 quarter turns. Chance of **at least one** turn above the limit, in brackets the 95 % range when whole tours are drawn again:

| Way | Drift above 1.0 | Twist above 2.0 | Either |
|---|---|---|---|
| counting (54 half turns: 0, 1, 1 above) | 0 %, up to 89 % | 45 % (1 to 96) | 45 % (1 to 96) |
| Weibull curve, as in the registration | 2 % (0 to 24) | 21 % (2 to 55) | 23 % (1 to 59) |
| Rayleigh curve | 0.5 % (0 to 6) | 13 % (2 to 43) | 32 % (11 to 63) |
| gamma curve | 5 % (0 to 27) | 49 % (24 to 74) | 49 % (20 to 74) |
| lognormal curve | **27 %** (7 to 54), fits the drift best | *94 %, fits the twist worst* | *84 %, fits worst* |
| only the largest 30 % of the values, exponential | 15 % (1 to 52) | 42 % (13 to 77) | 46 % (9 to 79) |
| **best-fitting curve, chosen anew in every draw** | **19 % (0 to 52)** | **23 % (3 to 65)** | **33 % (4 to 68)** |

"Either" is one curve through the larger of the two shares of a turn, because both limits can fall in the same turn.

- **For the drift alone the ways differ by a factor of 50, from 0.5 to 27 %.** Nobody has seen an aimed or one-layer turn above 1.0, and the answer hangs on the shape of the curve beyond the last value. Without the one turn s28173 t14 the 19 % are 7 %.
- **For both limits together: about 1 in 3.** The ways that fit give 23 to 49 %, counting gives 45 %.
- **Compared with what was said before.** The registration (§6) has about 2 in 3 that no turn twists by more than 2.0, from 27 flights. With round 4 the twist alone is about 1 in 4, and the drift adds about 1 in 10. Together that is again about 1 in 3. The number told to the user stays; it now stands for two dangers.
- With all 91 one-layer half turns instead of the 54 aimed ones, either limit falls with 41 % (16 to 70).
- Left out: the ten tours with planned faults, whose turns are judged, too. They raise every value a little. The three half turns without an angle are reckoned as if aimed.

### The same reckoned a second time (`second_reckoning.py`, `results/second_reckoning.json`)

A second program opens the raw records itself, sorts the turns by the records' own fields, fits with scipy's general optimiser and draws the tours with another generator. It shares no code and no intermediate file with `extract.py` and `drift.py`. **The same author wrote both,** so it checks the reckoning, not the choice of question and inputs.

| | First | Second |
|---|---|---|
| turns: aimed half / other half / quarter | 54 / 37 / 134 | 54 / 37 / 134 |
| every one of the four curves, for drift, twist and either | table above | the same within 0.1 points |
| best curve chosen anew in every draw: drift | 19 % (0 to 52) | 19 % (0 to 50) |
| the same: twist | 23 % (3 to 65) | 21 % (3 to 65) |
| **the same: either** | **33 % (4 to 68)** | **31 % (5 to 70)** |
| either, each limit with its own best curve, as if independent | not worked out | 33 % |
| either, averaged over all Weibull shapes and sizes instead of one best | not worked out | 30 % |
| drift, averaged in the same way | not worked out | 5 % |

**Where they differ:** in the middle of the draws by 2 points, because 400 draws were made instead of 2,000 and with other random numbers. **What does not come out more certain:** the drift alone. Weibull gives 2 to 5 % however it is used, the best-fitting curve about 20 %. "About 1 in 3" for both limits together comes out by every way but the lognormal curve (84 %) and lies between 23 and 49 %.

## 4. Every other judged number (`FACT`; `results/margins.json`, 26 numbers)

Share of the limit that the worst passing case used up. Everything not listed stays below 50 % in both rounds.

| Number | Limit | PR3 | PR4 | If it is exceeded |
|---|---|---|---|---|
| **drift of the other layers** | 1.0° | 62 % | **97 %** | tour fails |
| twist of the cube | 2.0° | 88 % | 89 % | tour fails |
| load on arm B when the drop check says "ok" | at least 0.11 N | 76 % | **87 %** (0.127 N) | the robot looks again, at most 0.6 s; only then it stops, and the tour fails |
| **place of the cube after the pick-up** | 3.0 mm | 50 % | **73 %** (2.19 mm) | start is void, tour fails (P-183 D5) |
| width of arm B's grip | 54.68 to 56.18 mm | 61 % | 59 % | second try; after that a stop |
| torque at arm B's wrist in a turn | 1.0 Nm | 55 % | 60 % (s28173 t14 again) | guard stop, tour fails |
| time of the drop check's decision | 0.6 s | 50 % | 50 % | stop, tour fails |

Next come arm B's opening in a turn (50 %), the tilt of the magnets (47 %), the turn of the cube in a handoff (37 %), the slip in a turn (36 % in PR3), pieces pressed into each other (33 %), shift in a handoff (24 %), the turn's own angle (22 %). Yes-or-no checks (forbidden contacts, support, the cube's state) have no margin and were all met.

**The start is a second margin that was never named.** `FACT`: of 181 recorded starts of this kind none was void, but the worst lay 2.85 mm off (95 % of the limit), the next 2.66 and 2.57. `INFERENCE`: at least one void start in 20 clean tours has a chance of about 5 % by the two curves that fit (1 to 12), 9 % by the tail alone, up to 33 % by counting. For 30 tours it is about half as much again.

## 5. Sentences that are wrong or incomplete (list only; nothing frozen is changed)

| Where | What it says | Verdict |
|---|---|---|
| Registration §12 item 7 (frozen) | "The thinnest judged margin of all is the twist of the core in a turn: 1.776° of 2.0° in PR4" | **wrong:** the drift, 0.974° of 1.0°, is thinner |
| `patches/r4/FILL_LIST_R4.md`, line 100; `REVIEW_TEXT_R4.md`, line 15 | the source of that sentence ("It is the thinnest margin of all") and the second reader, who quotes it without objection | wrong |
| Registration §6, "How likely is it that no turn goes above the limit?" (frozen) | reckoned for the twist only; it does say that it covers "this one danger only" | incomplete: the drift is not named |
| Registration §0 item 19, §12 item 19 (frozen) | known dangers: the twist and a false stop; PR4's largest twist | incomplete: the drift and its 0.974° are missing; aiming is said to lower the judged twist, not that it leaves the drift as it is |
| Registration §12 (frozen), no item | – | incomplete: the place of the cube at the start (2.85 of 3.0 mm in 181 starts) is not named; item 30 says only that the start sequence was not re-validated |
| `patches/r4/WORDS_FOR_THE_USER_R4.md`, lines 10 and 11 and part 3, **approved by the user** (P-303) | "Thin margin, few tours. The largest twist in round 4 was 1.78 degrees"; the chance that no turn goes above the limit | true for the twist, **incomplete: the user was not told of the drift** |
| P-287, P-288 | "Largest twist ... 1.78 deg (limit 2 deg), so the margin is narrow"; shown with the question whether round 4 is confirmed | true, incomplete in the same way |
| P-311 | "the chance is about even at best" | still holds |
| `README.md`, line 255 | "Largest twist in a turn 1.78° (limit 2°)" | incomplete; repaired on `g7-report-after-freeze` |
| `D66_deep_rca/RCA_G4.md` (branch `g4-deep-rca`), section on margins | "Nothing else is above 70 %" | right on 2026-12-27, before round 4; out of date |
| Technical report 4.4.17 (`g7-report-after-freeze`) | "No chance was reckoned for it" | out of date with this page |

The approved sentence for a pass (P-282) names no margin and stays right.

**Would a rule, a limit or the judging change? No** (`FACT`): the limit of 1.0 degree comes from G2, stands in §5.2, and both judges check it at every turn (`criteria.py` `NONTARGET_DRIFT_MAX_DEG`, line 1014; `verify_g4.py`). Round 4's reading used it: s28173 passed because 0.9743 is below 1.0. The robot never uses the value. This page adds no criterion and proposes no change of a limit.

## What this does not show

- Whether a real cube drifts like this. The value is measured once, by the program that flies; both judges read it.
- Why turns with arm B at -y drift more, and why the cube rolled in s28173 t14.
- The ranges draw the same few tours again; a shape that none of these curves has is not in them.

## Files

| File | What |
|---|---|
| `extract.py` | makes `results/turns.json`: 404 recorded turns and 181 starts, with the SHA-256 of all source files. The raw records of the aiming tours are not in the repository (they lie in the checkout of `g4-repair-design`) |
| `drift.py` | sections 1 to 3, writes `results/drift.json` (about one minute) |
| `second_reckoning.py` | the second reckoning of section 3; needs the raw records of the aiming tours (`--aim-records`) |
| `start_correction.py` | the correction above, writes `results/start_correction.json` |
| `margins.py` | section 4, writes `results/margins.json`; uses the frozen judge's own limits and its own handoff reckoning |
| `test_d73.py` | tests: curves against scipy, exact limits, counts, every number of this page's tables against the result files |

`python -B -m pytest -q -p no:cacheprovider -o addopts= experiments/D73_drift_margin/test_d73.py`
