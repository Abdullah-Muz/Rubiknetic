# D76: start the scored test as it is, or repair first?

2027-01-01. `PROPOSAL`, UNSCORED. From stored records only: nothing was flown, nothing in the robot changed, no scored plan opened. **The user has not been asked and has not answered.** The five practice tours with planned faults were not finished when this was written.

## One page for the user

**What it is about.** Two of the 30 tours let the cube go too early on purpose, and the robot must stop within 0.2 seconds. We found a weak spot: if the cube slides off quickly, the robot needs about 0.3 seconds from the opening of the fingers. One practice drop was in time by 0.025 seconds, with luck. A small repair exists on paper: the second watch keeps the load of the last 0.15 seconds in mind instead of starting empty.

**Way 1: start as it is.** About 54 hours of computing.
- For it: everything is ready and frozen. The repair would touch two tours of 30; the larger danger, a turn that goes too far, stays as it is either way. We would know the result in a few days.
- Against it: we would start with a weakness that we know. My best guess for a pass is **about 4 in 10**; anything from about 1 in 7 to 2 in 3 is easily possible. That counts on the other eight tours with planned faults going well; the records say very little about them. If it fails, the result is "not passed" and is published. A new attempt needs new seeds, new plans and a new freeze, about 75 to 80 hours more, and more if the robot is changed then.

**Way 2: repair first.** By our own rule a change of the robot's program needs a new practice round and a new freeze: about 45 to 70 hours of computing before the scored test can start, and several days (round 4 and its freeze took five).
- For it: the weak spot is gone on all stored drops, without one false stop in 395 good handoffs. The guess for a pass rises **from about 4 to about 5 in 10**.
- Against it: the new round can fail itself, in about 3 of 10 cases. Counted together, the chance of passing at the first try is then no better than today. And it is one more change made after seeing results.

**A middle way, if you want it:** repair, test it on new early drops, freeze again, but fly no whole practice round, because the changed lines run only when the cube is let go too early on purpose. About 25 hours. Only you could allow this exception to the rule of 2026-12-20. Strongest objection: we would be bending our own rule in our own favour.

**My recommendation: way 1,** if all five practice tours are good. I am fairly sure, not very: about 2 to 1. The repair helps against the smaller danger and costs about as much as the test itself. If the test fails and the robot has to change anyway, the repair goes along in the same new round; if it fails for this very reason, we pay then what we save now.

**I would recommend otherwise** if tonight's early-release tour stops too late or close to it (later than 0.15 seconds after the last touch), or if passing at the first try matters more to you than a week and a cleaner record.

## a) The repair, replayed (`FACT` for the records; `watch_memory.py`, `results/watch_memory.json`)

Today the watch starts empty after an "ok" of the drop check and can answer only 0.15 s later, so not before 0.30 s after the parting. The smallest change: it starts with the 0.15 s of load that it already has. Same 0.15 s, same 0.11 N, no new number. The replay of today's watch gives the recorded time in all nine drops in which it stopped, and the recorded load in all 395 good releases.

| Drop | Stop today, after the last touch | With memory |
|---|---|---|
| **A06** (one layer, quick slide) | **0.175 s** | **0.065 s** |
| A03, A07, A09, 28143 (one layer, slow) | -1.020, 0.055, 0.010, 0.040 | the same |
| A08, A12 (two layers) | 0.075, 0.010 | the same |
| A10, A11 (never a last touch) | stop at 0.305 and 2.280 s after the parting | the same |
| worst case: the recorded load cut off at the worst moment of the first look, one-layer drops | 0.275 to 0.290 s, **too late** | 0.150 s, in time |

**False stops in good handoffs: none to be expected.** `FACT` (code): the watch is armed only in the branch of the planned early release (`seq_tour.py`, lines 612 to 623), never in a normal handoff; so the change cannot stop a good tour. Even if somebody armed it everywhere, it would have stopped none of 395 good releases (D10 30, round 2 74, round 3 82, round 4 83, aiming tours 86, development 40), the 12 that were looked at more than once among them. Up to 0.8 % still fits.

**What the replay cannot show:**
- what the robot does after an earlier stop: arm B moves away sooner, and the cube may fall differently;
- drops while arm A aims: there is no record;
- the second way to be late stays: no touch for 0.1 s, then a new touch (never seen; longest pause 0.04 s);
- that the change is free of mistakes. It is not written.

## b) The other narrow margins: is there a cheap remedy?

- **Drift of the other layers (0.974 of 1.0 degrees): none that the records support.** Aiming does not change it (mean square 1.01 times as large, 95 % 0.86 to 1.20; D73). A cube set straight by hand had less drift in all five turns tried (0.150 to 0.057 deg²), but nobody has a way to straighten it: pressing was reckoned through, was expected to fail and was dropped (P-238, P-243). Why the cube rolled in the two worst turns is not known. One lead, found afterwards and not a remedy: of 28 one-layer half turns with arm B at its own side (+x) the largest drift was 0.39; of 63 at the other two sides nine were above 0.5, and the only twist above 2.0 and the 0.97 were there. Using that side more often would need other plans and a new practice round, and nobody knows whether the planner can.
- **Place of the cube at the start: no remedy needed.** The "about 1 in 20" in D73, told to the user, was wrong: 23 of the 181 starts counted had twice the range of the scored run. With the right range the worst of 148 was 2.57 mm, and even the worst draw with the worst scatter gives 2.86 of 3.0 mm (`../D73_drift_margin/start_correction.py`). For a later version: 0.75 mm of it is a constant shift along x that one number in the start program could take out.

## c) The chance of passing (`INFERENCE`; `chance.py`, `results/chance.json`)

| Danger, at least once in the run | Middle | 8 of 10 cases between | Source, and what is weak |
|---|---|---|---|
| a turn too far (twist or drift), all tours | 37 % | 13 and 62 % | D73, raised from 32 to the 37 half turns that are flown. Its base: 54 half turns, 1 above |
| an early release stopped too late (two tours) | 14 % | 2 and 44 % | D75: one quick slide in six drops; how many of those are late is a guess between none and all; as if arm A came from above in both |
| a false stop of the drop check | not reckoned apart | – | the patient check stopped nothing in any replay, and would not in up to twice as long or 1.5 times as deep dips, one case left out (D65); flown in 83 releases without a case in which it had to act. Inside the next line |
| anything else in a tour without a fault | 14 % | 1 and 60 % | none in 35 new one-layer tours |
| the other eight planned-fault tours | 20 % | 1 and 73 % | none in eight flights, all with older robots. The records say almost nothing; the faults are forced, so I expect less |
| start | about 0 | – | D73, correction |

| Chance to pass | As it is | With the repair |
|---|---|---|
| known dangers only (turns, late stop) | 50 % (26 to 76) | 62 % (38 to 87) |
| **and anything else in normal tours** | **39 % (14 to 66)** | **48 % (20 to 77)** |
| and the other planned faults, by their few flights | 28 % (6 to 54) | 34 % (8 to 64) |

Means, in brackets 8 of 10 cases. **Assumptions:** the dangers are independent; a rate never seen gets the usual cautious guess (Jeffreys); today's robot is the one of round 4 and of the aiming tours. **A check by counting whole tours:** 19 of 20 new tours with aiming were good (round 4 10 of 10, aiming tours 9 of 10); 20 good ones in a row at that rate: 36 %, with the rate itself unknown 26 %. That fits. "About even at best" (P-311) still holds, and it was on the kind side. Tonight's five tours can lower the two fault lines only a little: one flight per fault.

## d) What each way costs (computing hours)

| Step | Hours | Source |
|---|---|---|
| the scored run and its two re-runs | 54 | `../D70_before_d3/SCORED_START_SHEET.md` |
| ten plans, a proof run, ten tours (a practice round) | 28 (23 to 41); round 4 itself 23.7 by the clock | `../D67_g4_round4/DESIGN_ROUND4.md`, section 7; D74, E13 |
| new early drops with the repaired watch | about 3 for ten | D45: 21 runs in 8.4 h by the clock, 1.9 h of them asleep |
| making 30 plans, or making them again to compare | 7.7 | P-307 |
| checks after a freeze (step 13) | 5.9 | `../D72_g4_after_freeze/evidence/step13/step13.log` |
| planned-fault tours, again at the new freeze | 6 to 10 | P-315 |

- **Way 1:** 54. **After a "not passed"** (registration, section 6): cause from the records, new text and readers, fresh seeds, 30 new plans, freeze, checks, planned-fault tours, a second run: about 75 to 80. A practice round comes on top only if the robot's program changes.
- **Way 2:** change and readers, early drops (3), round 5 (23 to 41), the 30 plans compared again (7.7), freeze and checks (5.9), planned-fault tours (6 to 10): 45 to 67, then 54. The 30 plans can stay, because the planner does not change and no scored tour has flown (`INFERENCE`; the user would have to agree).
- **Middle way:** way 2 without round 5: 22 to 27, then 54. Against the letter of P-210 (2).

Round 5 passes in about 7 of 10 cases (the same spreads for 16 half turns and ten tours: 71 %, 8 of 10 cases between 50 and 89 %; before round 4 the user was told 8 of 10). 0.71 times 48 % is 34 %: as a first try not better than the 39 % of way 1.

## Files

`watch_memory.py --runs DIR --aim DIR2` needs raw records that are not in the repository (D45, aiming tours); its result is committed. `chance.py` needs only committed files. `test_d76.py`: the replay on made-up loads, and the numbers of this page against the results. One author; no second reader yet.
