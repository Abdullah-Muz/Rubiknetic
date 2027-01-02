# D75: how close is the stop after an early release to its limit?

2027-01-01, after the freeze (`caa08d32`) and before any scored tour. UNSCORED; stored records only, nothing flown, nothing fitted, no rule changed. Follows erratum E5 (`experiments/D74_registration_errata/ERRATA.md`). Two of the 30 scored tours are of this kind (TF5: arm A lets go before arm B closes). The robot must stop no later than 0.2 s after the last touch of a fingertip.

## For the user

> In two of the 30 scored tours arm A lets go of the cube too early on purpose, and the robot has to stop within 0.2 seconds after a fingertip last touched the cube. In the six comparable drops that we have, it stopped in time every time. One of them was close: 0.175 seconds. It was in time only because the falling cube brushed a finger once more, for a hundredth of a second; without that it would have been 0.215, and in the scored test that fails the tour and the whole test. The cause is known: if the cube slides off quickly, the robot needs a fixed 0.3 seconds from the opening of the fingers, and nothing that was added after round 3 makes that shorter. Six drops give no rate. If a quick slide comes as often as we saw it, one in six, the chance that one of the two tours fails for this reason lies somewhere between almost none and 3 in 10; the records alone do not rule out 6 in 10. This comes on top of the chances you were told.

## What the records say (`FACT`; `late_stop.py`, `results/late_stop.json`)

Times in seconds. "Left" and "stop" count from the moment at which arm A's fingers are seen to part.

| Trial | Grip | Stopped by | Left | Stop | After the last touch |
|---|---|---|---|---|---|
| A03 | one layer | watch | 3.725 | 2.705 | -1.020 |
| **A06** | one layer | watch | **0.125** | **0.300** | **0.175** |
| A07 | one layer | watch | 2.440 | 2.495 | 0.055 |
| A09 | one layer | watch | 2.845 | 2.855 | 0.010 |
| A11 | one layer | watch | never | 2.280 | none (P-295) |
| 28143 | one layer | watch | 2.495 | 2.535 | 0.040 |
| A08, A12 | two layers | watch | 0.335, 2.575 | 0.410, 2.585 | 0.075, 0.010 |
| A10 | two layers | watch | never | 0.305 | none (P-295) |
| A04, A05 | two layers | check | never | 0.150 | none (P-295) |
| 28144 | two layers | check | 0.200 | 0.150 | -0.050 |
| 28134 | one layer, arm A from the side | check | 1.895 | 0.150 | -1.745 |
| 29873, 29874 | one layer, arm A from the side | check | 0.055, 0.075 | 0.150 | 0.095, 0.075 |
| 29887 | grip not recorded, arm A from the side | check | 0.130 | 0.150 | 0.020 |

A03 to A12: D45. 28134 to 28144: fault pilot and its repeats (the first flights of 28143 and 28144 had the same releases). 29873 to 29887: single handoffs of D26, flown before the check could stop; time of its decision worked out in D43.

## Why A06 took 0.175 s

1. The cube slips out of arm A's fingers shortly before they count as parted, falls 12 to 16 mm and hits the lower finger of arm B's open hand (6.7 N at the peak).
2. It slides off. In five of six one-layer trials it first lies on that finger for two seconds and more; in A06 it was gone after about 0.1 s.
3. The check looks at the mean load of 0.15 s. The hit alone is enough for "ok" (0.36 N, limit 0.11), although the cube has left by then.
4. Only then does the watch begin, **with an empty memory**. It needs 0.15 s of its own. So the earliest stop after an "ok" is 0.15 + 0.15 = 0.30 s. A06 stopped at exactly that moment.
5. Last touch at 0.125 s: 0.30 - 0.125 = 0.175. That touch was arm A's finger brushing the falling cube for 0.01 s, after 0.03 s without any contact. Without it: 0.30 - 0.085 = **0.215 s, too late**.

**What sets the time is how soon the cube is gone,** not the height of the fall (about the same in A03, A06 and A11, where it was looked at) and not noise. A stop is too late if the cube leaves for good between about 0.02 and 0.10 s after the parting (`FACT` for the loads of the six records: from 0.01 to 0.025 up to 0.095). Earlier, the check itself sees no load and stops at 0.15 s. Later, the 0.30 s are early enough. If the cube lies on the finger for a while, the watch's memory is full and it stops within 0.01 to 0.075 s.

**A second way to be late, never seen:** if the cube touches no fingertip for 0.1 s and then touches again, the judges count from the first pause. The longest pause before a stop was 0.04 s.

## What round 4's changes do here

- **The more patient drop check: nothing.** It waits only while arm B's fingers stand at a cube's width (54.68 to 56.18 mm). Here arm B is open (86.8 mm or more at every first look), and the watch has no such rule (READ: `seq_tour.py`; D45's scorer gave the same decisions with and without it).
- **Aiming: not known.** All these drops were flown without it. It matters only if arm A's hand is still turned at that handoff. Then the cube lies up to 1 degree askew (about 0.5 mm at its edge) and, with arm B, up to 2.5 mm beside the plan. The timing of the robot does not change; how the cube slides may (`INFERENCE`).

## The chance (`INFERENCE`)

- Comparable are one-layer drops with arm A above the cube: six, none late. The data give no rate. Up to 39 % per tour still fits (one-sided 95 %), so up to 63 % for at least one of two.
- By the mechanism a late stop needs a quick slide: one of six. If all quick slides were late: 31 % for two tours. If none: about 0. A06 was 0.025 s away from the border, and on the other side of it without the last brush.
- With arm A at the side of the cube the check sees the drop at once; the latest stop was 0.095 s after the last touch. Which way arm A holds the cube in the two scored tours was not looked up; the scored plans were not opened.
- None of this is in the chances of D73 or of section 6 of the registration.

The tour 28143 is flown again with today's robot before the scored run. It gives one more time, not a rate.

`PROPOSAL`: tell the user before the question about the scored run. A shorter way to stop (the watch starting with the check's own samples) would be a change of the robot's program: new practice round, new freeze (P-210 (2)). Not proposed here.

## Files

`late_stop.py --runs DIR` needs the raw records of D45, which are not in the repository (30 files, compared with their checksums); the result is committed. `test_late_stop.py`: made-up loads and touches, and the times against D45's own scorer.
