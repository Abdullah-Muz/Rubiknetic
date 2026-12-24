# Would PR3 have run exactly the same with "one more look before a stop"? (2026-12-24)

This checks a claim on `docs/G4_DROP_CHECK_DECISION.md` (annex 1, last paragraph). It is **not a recommendation**, and nothing is decided or changed. UNSCORED.

**The variant:** the present release check (A7d with C2c, P-198) stays as it is; only where it would say "drop", it looks at one more 0.15 s window first.
That is option (d) of `RELEASE_CHECK_RISK_2026-12-24.md`.

## Answer

**Yes for the robot's motion and for every pass or fail, by reading the code and from the recorded data; not proven by a run.** In PR3 and in PR2's c1 tours the present rule
never said "drop", so the new branch would never have been entered.

## What is shown

1. `FACT` (code, `seq_tour.py` at PR3's launch commit `49cac47f`, lines 326 to 366 and 395 to 407): the check only reads the sensor samples and keeps its own notes. It draws no random
   number, writes nothing to the simulation and takes no simulated time. The sensor noise is drawn before the check sees the sample (`signals.py`, `sample`).
2. `FACT` (lines 584 to 589 and 652 to 654): the robot uses the result only **after** the whole release phase has ended, and only the question "drop or not".
   The length of that phase does not depend on the check.
3. `INFERENCE` from 1 and 2: until the first "drop", the present rule and the variant hold the same notes after every sample, so they give the same answer at the same time. A run without
   a "drop" is therefore the same under both.
4. `FACT` (data, `release_check_risk/one_more_look.py`, on the recorded noisy signals):

| | Tours | Releases | Present rule said "ok" | Re-checks | My replay equals the recorded log, window by window | Variant equals present rule |
|---|---|---|---|---|---|---|
| PR3 | 10 | 82 | 82 | 4 | 82 | 82 |
| PR2, c1 | 5 | 40 | 40 | 0 | 40 | 40 |
| PR2, two-layer | 5 | 34 | 34 | 3 | 34 | 34 |

   It holds in both forms of the variant: with and without one more look at the 0.6 s limit. No tour ended through this check, and its second part, the watch of P-184, was never armed. PR2 and
   PR3 ran the same `seq_tour.py`, `handoff.py`, `signals.py` and `two_arm.py`.

## What is not shown

- **That a program with the change gives identical files.** No such program exists. A mistake in writing it could change a run. The usual proof is a bit-for-bit repeat of an old tour, which needs a simulation.
- **That the new part works.** PR2 and PR3 never reached it, so they are no evidence for it, in either direction.
- **Anything about new seeds.** With other noise some release may reach "drop"; from there on the two rules differ. That is the purpose of the change.
- **That the records stay valid for the scorers.** `criteria.py` and `verify_g4.py` hold their own copy of the rule and were not tested with a changed one.
- **That PR3 may be kept.** P-210 (2) voids PR3 after **any** change in a frozen controller file, also one that changes no motion, and P-212 (5) asks for zero difference to
  the launch commit. Whether to amend these rows is the user's question.

## Real drops: what the variant delays

| Recorded drop | Present rule, s after the last contact | Variant | Delay | Within 0.2 s |
|---|---|---|---|---|
| 29887 (F5) | 0.020 | 0.170 | 0.15 s | yes |
| 29873 (F5) | 0.095 | 0.245 | 0.15 s | **no** |
| 29874 (F5) | 0.075 | 0.225 | 0.15 s | **no** |
| 28134 (TF5) | -1.745 | -1.595 | 0.15 s | yes |
| 28144 (TF5, two-layer) | -0.050 | 0.100 | 0.15 s | yes |
| 28143 (TF5) | check says "ok"; the watch stops at 0.040 | the same | none | yes |

- `FACT`: every drop that the check itself finds is reported exactly one window, 0.15 s, later. Negative times mean that the stop was decided while the cube still touched a finger.
- `FACT`: the G4 limit of 0.2 s applies to the TF5 fault tours. The three F5 cases are single handoffs and were never judged by it. They show that the variant can exceed it if a cube
  falls clear just as the pads part.
- `FACT`: the delay is in the recorded decision only. The robot reacts at the end of the release phase, 1.2 to 1.9 s after the decision in these six runs, under either rule.
- Six drops are few, and B was open in all of them.
