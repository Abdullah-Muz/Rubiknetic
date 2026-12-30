# D45 stage 0: result (UNSCORED)

Run 2026-12-29 15:49 to 2026-12-30 00:15 local on `fc8bbf32` (approval P-293; height rule P-292). The laptop slept twice (16:55 to 17:31, 18:40 to 19:58); both trials went on by themselves.
The comparison run equals its old record bit for bit; 20 of 20 trials ended with exit 0, without a forbidden write and without a stop-and-report flag.
Readings: `STAGE0_READINGS_BEFORE_RUN.md` (fixed before the run). Output of the scorer: `results_stage0/score_options.txt`. The large records stay on the laptop; checksums: `results_stage0/SHA256_RECORDS.txt`.

**No drop was left unstopped and none was stopped too late.** `FACT`: ten cubes were dropped, ten times the robot stopped.

## Readings that count (one-layer trials; the same under both sets of labels)

| Kind | Reading |
|---|---|
| Arm A lets go too early (A/D): the check | **SAYS NOTHING (time unknown)**, because of A11 |
| Arm A lets go too early (A/D): check and watch | **NEEDS THE WATCH**: the check passed 5 of 5 one-layer drops, the watch stopped all five |
| Arm B grips too short (C0): the check | **SAYS NOTHING (fewer than 5 drops)**: no cube was dropped |
| Every form of B, and the wording of C | SAYS NOTHING; none is blocked |
| Section 8, today's rule (form (e)) | decides like the rule of P-198 in every trial that has a decision; not blocked: **says nothing** |

**Every report on the drop check must say: at an early release of a one-layer cube the check alone did not see the drop; the watch that follows it did.**

## Every trial

| Trial | Grip | Cube | First stop by | Time after the last fingertip contact | Counts as |
|---|---|---|---|---|---|
| A03 | one layer | rested on B's finger, then fell | watch | 1.020 s before | IN TIME |
| A06 | one layer | clear fall | watch | 0.175 s | IN TIME |
| A07 | one layer | rested, then fell | watch | 0.055 s | IN TIME |
| A09 | one layer | rested, then fell | watch | 0.010 s | IN TIME |
| **A11** | one layer | rested, slid, ended against B's finger | watch | **no last contact in the record** | **TIME UNKNOWN** |
| A04 | two layers (beside) | rested | check | no last contact | TIME UNKNOWN |
| A05 | two layers (beside) | clear fall, ended against B's finger | check | no last contact | TIME UNKNOWN |
| A08 | two layers (beside) | rested | watch | 0.075 s | IN TIME |
| A10 | two layers (beside) | rested | watch | no last contact | TIME UNKNOWN |
| A12 | two layers (beside) | rested, then fell | watch | 0.010 s | IN TIME |
| C0-8-1, C0-8-2, C0-10-1, C0-10-2, C0-11-1, C0-11-2, C0-12-1, C0-12-2 | one layer | held; moved less than 0.07 mm and 0.42 deg in B's grip | none | - | HELD, PASSED (8 of 8) |
| C0-13-1, C0-13-2 | one layer | B's grasp check failed twice, A never opened | grasp check | - | NO RELEASE |

## What this means for the scored fault tours (post hoc)

The readings page said beforehand that a scored fault tour would fail on a trial like A11. `FACT`: the gate's own function (`criteria.tf5_latency`, run on these records) gives PASS for the six trials with a time, with the same times as the
scorer, and NOT_CHECKABLE, which is a failure, for A04, A05, A10 and A11.

- In these four the robot had decided to stop, and a fingertip still touched the cube when the record ended. The rule passes a decision made **before** the last contact. Here no last contact exists, so it cannot be worked out, although the
  decision was made before the contact ended (`INFERENCE`).
- `INFERENCE`: 1 of 5 one-layer drops ended like this. If that is the rate, at least one of the two scored TF5 tours fails for this reason alone with 36 %; with a uniform prior after 1 of 5, 46 %. Five trials are few, and they flew without aiming.
- `PROPOSAL`, for the user, before the freeze: if the robot has decided to stop and no last contact exists up to the end of the record, the decision counts as in time. This would change a pass rule after a result was seen, so it needs
  the user's own decision and must be named as such. Nothing has been changed.

## What this does not show

- How often a good tour is stopped by mistake (no clean tours here). In C0 neither rule would have stopped any of the eight held cubes; that is no rate.
- That drops are found reliably: 5 of 5 one-layer drops stopped still allows a miss rate of up to 45 %.
- How the robot handles a drop while it aims: both new switches were off.

## Added 2026-12-30: the user's decision (P-295)

The proposal above was accepted: a stop counts as in time when the cube still touches a finger at the end of the recording. The second reader found that a damaged recording could have
hidden a stop that came too late; the exception now asks for a whole recording (every value there, begun before the support loss, no more than one row missing in a place). `FACT`: with it A04, A05, A10 and A11 pass this one rule in both judges and in the fault analysis; the other six trials and the
seven committed TF5 records keep their status and their times. The readings of stage 0 stay as they are.
