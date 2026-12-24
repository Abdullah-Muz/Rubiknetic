# False "drop" stops of the release check: how likely, why, and the options (2026-12-24)

UNSCORED and offline. Nothing is decided here and no controller code was changed. PR3 is not a G4 verdict; its pass depends on
the crash exception V8, and the user has not accepted it yet. Labels: `FACT`, `INFERENCE`, `ASSUMPTION`, `PROPOSAL`.

After arm A lets go, the check (A7d with rule C2c, P-198) averages B's vertical wrist load over 0.15 s. At 0.11 N or more it says "ok". Below
that it looks at the next window if the load is reversed (under -0.11 N) or rising faster than S = 2.5 N/s; otherwise it stops the
tour as a suspected drop. It also stops if nothing is settled after 0.6 s. A false stop fails a clean tour.

## Answer

| Chance of at least one false stop | per tour | 20 tours | 30 tours |
|---|---|---|---|
| **PR2 c1 + PR3** (15 tours, not used to choose C2c) | **1.3 %** | **23 %** | **33 %** |
| bootstrap 95 % range over tours | 0 to 3.7 % | 0 to 53 % | 0 to 68 % |
| 95 % upper bound without assumptions on the spread | 22 % | 99 % | 99.9 % |
| same, without s28166 k13 | 0.2 % | 4 % | 6 % |

- `INFERENCE`: the honest reading is "probably somewhere between a few percent and about one half for 20 tours; the data cannot say
  more". One release, s28166 k13, carries 84 % of the PR3 total, and s28170 k7 another 15 %.
- `FACT`: no false stop occurred in the 122 c1 releases of PR2 and PR3. The table is about new noise and new tours.
- The 30-tour column treats the ten fault tours as full tours. `ASSUMPTION`: most of them stop at the fault, so 30 tours count as about
  24 full ones, which gives 27 %.

## 1. Rate

**Noise model (`FACT`, `noise_model.py`).** Each 200 Hz sample gets independent normal noise of 0.1 N per axis, from one generator per
tour (`default_rng([seed, 26])`). I re-created every draw of the 18 c1 tours of D10, PR2 and PR3; the largest difference is 4e-14 N.
There is no correlation between samples. The tare is the mean of 60 samples, so its error (0.013 N) is shared by the whole tour. The
trace holds the noise-free force at the same instants, so the chance per release can be calculated exactly, without random draws.

`ASSUMPTION`: the motion stays as recorded. This is not strictly true: the torque noise also decides small roll corrections of B before
some releases (H3 nulling).

A tour's seed fixes its noise. "Chance" therefore means: for a seed whose outcome is not yet known.

| Group (c1) | Tours or runs | Releases | of these used to choose C2c | Low first window* | Expected false stops, C2c | with the rule before C2c |
|---|---|---|---|---|---|---|
| Development, single handoffs | 48 | 48 | 44 | 0 | 0 | 0 |
| Development tours | 11 | 49 | 37 | 0 | 0 | 0 |
| Development fault tours, before the fault | 8 | 12 | 0 | 0 | 0 | 0 |
| D10 | 3 | 18 | 18 | 1 | 0 | 0.46 |
| PR2 | 5 | 40 | 0 | 1 | 0 | 0.03 |
| PR3 | 10 | 82 | 0 | 8 | 0.197 | 4.05 |

*Noise-free mean below 0.216 N, the clean minimum on which P-182 based the 0.11 N threshold. That minimum came from development
tours. Bit-identical repeats (24) are counted once. "0" means below 0.0001.

Releases with a chance above one in a million (`FACT` for the loads, `INFERENCE` for the chance):

| Release | Noise-free load | Slope | Chance of a false stop |
|---|---|---|---|
| s28166 k13 | 0.061 N | 2.9 N/s | 16.5 % |
| s28170 k7 | 0.152 N | 1.3 N/s | 2.9 % |
| s28170 k5 | 0.173 N | 1.7 N/s | 0.24 % |

- Per tour: s28166 17 %, s28170 3 %, all other D10, PR2 and PR3 c1 tours below one in a million.
- **PR3 alone:** 2.0 % per tour, 33 % for 20 tours, 45 % for 30 (bootstrap 0 to 66 % and 0 to 80 %).
- **D10, PR2 and PR3 together** (18 tours): 1.1 %, 20 %, 28 %. D10 helped choose the rule, so this is not independent.
- **All 37 c1 tours:** 0.5 %, 10 %, 15 %. Not representative: the development tours repeat a few easy plans.
- The bootstrap ranges are too narrow at the top: they cannot contain a release worse than those seen.
- **Sensitivity** (`INFERENCE`): blurring the recorded loads and slopes, to allow for releases between and just beyond those seen, gives 29 % to
  56 % for 20 tours and 40 % to 70 % for 30, depending on the amount of blur.

## 2. Mechanism

- `FACT`: all 10 low first windows of D10, PR2 and PR3 are releases **directly after a carry**, 10 of 75. Of the 65 other releases none is
  low; their lowest load is 0.476 N.
- `FACT`: in the low ones A still presses the cube harder at the separation point (median 2.9 N, sum of both pads, against 1.0 N in the other
  releases after a carry), and the cube sits more twisted in A's grip (0.8 deg against 0.3 deg). Over all 140 releases A's force and B's
  load are correlated at -0.74. A's contact ends 0.28 to 0.81 s after the separation point.
- `FACT`: B holds at least 16.9 N per finger throughout, the cube moves at most 0.071 mm in B's grip, and the load always ends at 0.884 N, the
  cube's weight.
- `INFERENCE`: a slightly twisted cube is wider between A's pads, so A lets go later than the fixed aperture of 57 mm assumes. Until then
  A's pads carry part of the weight by friction, or pull the cube upwards when A grips from above (reversed load). The force
  needed is 0.4 to 0.8 of A's pad force, within the model's friction coefficient of 0.8.
- `INFERENCE`: the dangerous case is not the strongest pull, because that reads as reversed or fast rising and is re-checked. It is a medium
  pull that fades slowly, as at s28166 k13 and s28170 k5 and k7.

**Can a plan predict it?** Only the class, not the release.
- The rule "directly after a carry, with A's pads horizontal", taken from D10 and PR2, flags all 8 low releases of PR3 (`FACT`). It also flags 38
  others: 46 of 82.
- Every PR3 tour contains 4 to 6 flagged releases, so it separates no tour from another. What decides is the twist
  after the carry, which is not in the plan.
- **Choosing scored tours with such a prediction would be selection.** The result would then hold only for the selected kind of tour, not
  for random six-move sequences, and the 20 of 20 would no longer estimate the rate for them. P-211 (d) also rules out excluding
  tours by edge or any other subset after their records exist, and says any further narrowing needs a new round, which P-209 forbids.

## 3. Options

Groups: **choose** = development + D10 (127 releases, the data C2c came from); **test** = PR2 (40). PR3 raised the question, so its column is
an illustration, not evidence. Real drops: only **six** recorded early releases (D26 F5: 29887, 29873, 29874; TF5: 28134, 28143, 28144), all
with B wide open. D10 s28149 lost the cube during a carry, not at a release, so this check never saw it.

| Option | False stops, choose | test (PR2) | PR3 (illustration) | Real drops missed | Cost in time |
|---|---|---|---|---|---|
| (a) keep C2c, S = 2.5 | 0 | 0 | 0.197 | 1 of 6 (28143) | none; clean decisions at most 0.30 s |
| (b) S = 2.0 | 0 | 0 | 0.045 | 1 of 6 | none seen |
| (b) S = 1.5 | 0 | 0 | 0.022 | 1 of 6 | none seen |
| (b) S = 1.0 | 0 | 0 | 0.008 | 1 of 6 | two F5 drops later than 0.2 s in 1 % of draws |
| (b) S = 0 | 0 | 0 | 0 | 1 of 6 | a quarter to half of clear drops later than 0.2 s |
| (b) S = 3.0 | 0 | 0 | 0.611 | 1 of 6 | none |
| (c1) judge only from 58.5 mm aperture | 0 | 0 | 0 | 1 of 6 | clean decisions up to 0.98 s; 4 drops at 0.70 to 0.85 s |
| (c2) judge when A is really clear | 0 | 0 | 0 | 1 of 6 | needs a signal the robot does not have; up to 1.5 s |
| (d) one more window before a stop | 0 | 0 | 0 | 1 of 6 | two F5 drops at 0.23 to 0.25 s; others within 0.2 s |
| (e) re-check while B's aperture is in its band | 0 | 0 | 0 | 1 of 6 | none seen |

"0" is below 0.001 expected false stops. Times for drops count from the last fingertip contact; it cannot be determined for 28134 and 28143.

- `FACT`: the 0.2 s limit for real drops is a G4 criterion for the TF5 fault tours, and options (b) with S = 0, (c1) and (d) can break it.
- `FACT`: **choose and test cannot rank the options.** Both show no false stop for any of them. Only PR3 separates them, and PR3
  cannot be its own evidence. The two-layer releases of PR2 (34) do not separate them either.
- `FACT`: 28143, where the cube came to rest on B's open lower finger, is missed by every option. The other five are missed with a
  chance of about one in a million.
- `INFERENCE`: (e) looks best on paper only because every recorded drop has B open (86.8 mm). For a cube lost while B's fingers are at normal
  width it would delay the stop to 0.6 s. No such case is recorded, so this is untested. (b) likewise rests on five drops with flat load.

## 4. What a change would cost (facts, no recommendation)

- **Files.** The rule is in `experiments/D28_g4_planner/seq_tour.py`, which is on the controller list and the frozen list. The same values
  are copied in `criteria.py` and `tools/verify_g4.py`, and appear in the report tool `D36_pilot_report/round2.py`, the pre-registration candidate
  and three test files (`tests/test_g4_criteria.py`, `test_scored_g4_runner.py`, `test_verify_g4.py`). (c) or (e) would need new recorded fields too.
- **Decision log.** P-210 (2): any change under the frozen controller paths voids PR3 as the pilot of record. After a PR3 pass only
  scoring, report and documentation changes may follow without a new pilot. P-212 (5): the scored code must show zero difference from
  PR3's launch commit `49cac47f`. P-209: no fourth round. So a changed rule needs the user to amend at least these rows. P-201 (2): the
  thresholds (0.11 N, S = 2.5 N/s) are not re-tuned on D45.
- **Keeping the rule** costs nothing in process; the risk in section 1 remains, and a false stop counts as a failed tour.
- **D45 stage 0** is approved (P-201 (2)): 20 trials, about 6 h on a quiet machine, 14 h on a loaded one.
  - It could give: ten early releases with A from above (five c1, five two-layer), a class with one recorded example so far (28143); how
    often the cube rests on B's finger instead of falling; whether a cube can be lost with B closed (ten trials with short insertion); and A's
    gripper force over time, the signal option (c) lacks. C2c and other rules can be scored offline on the same trials.
  - It cannot give: a false-stop rate. It has no clean trials as such; the 50 clean ones are in stage 1, which is not approved. Its design
    expects mostly "resting" drops, which no option detects.
  - Order: P-198 places it before the freeze; P-212 (6) lists the freeze, then the fault smoke tours "before D45 stage 0". The round 3 kit
    runs D45 before the freeze. The two rows do not read the same.

## 5. Correction to the PR3 report

The 19 % for PR3's own ten tours stands: the exact value is 19.1 %. The single figures change slightly: s28166 k13 16.5 % (was 17 %),
s28170 k7 2.9 % (was 2.7 %). For 20 new tours the better basis is PR2 and PR3 together, see "Answer".

## Not checked

No simulation. Not covered: how changed noise would alter the motion itself; drops with B closed; the watch that runs after an early
release in TF5 tours (P-184); the early single handoffs without a recorded hold (`dev_runs3`) and four early tour folders without a recorded pad
orientation, which are left out.

## Scripts

`release_check_risk/run.sh <script> <cache prefix>`: `extract.py` (builds the cache, outside the repository), `noise_model.py`, `rate.py`, `mech.py`,
`options.py`; `rc.py` is shared code.

## Corrections of 2026-12-24 (after `docs/G4_DROP_CHECK_DECISION.md`, `bcf7a0ca`)

The text above keeps its wording; where it differs, this section counts.

1. **28143 was not lost without notice.** `FACT`: the check itself said "ok" while the cube lay on B's open finger, and every option in section 3 does the same. But the watch of P-184, which stays on until B's grasp is
   confirmed in TF5 tours, stopped the repeated tour 2.39 s later, 0.04 s after the cube had left the finger. By the G4 rule (P-185 (2)) that is in time. "1 of 6 missed" therefore means
   "missed by the first look". The watch is not armed in normal releases.
2. **The lower end 0 of the ranges does not mean that the risk may be zero.** It arises because 12 % of the bootstrap draws contain neither s28166 nor s28170, the only two tours with a
   noticeable chance. s28166 k13 did happen, so releases like it exist and the true chance is above 0. How far above, the data do not say.
3. **Pooling PR2 c1 with PR3.** P-211 (d) says that PR2's c1 tours are not pooled with PR3, because PR3 is the test of the c1 choice. The pooled figures (1.3 %, 23 %, 33 %) are only an estimate of the risk of a
   false stop. They must not be used to judge PR3 or to support its result. PR3 alone gives 2.0 % per tour, 33 % for 20 tours and 45 % for 30.
4. **Times after the last contact.** `FACT`: section 3 counted from the last sample with contact; the G4 rule counts from the first sample without, 5 ms later. All those times are 0.005 s smaller by the G4 rule; no "late"
   or "in time" changes. The time can also be determined for 28134 (-1.745 s) and for 28143 (watch, 0.040 s), from the whole record instead of the release phase alone.
5. **The robot does not react faster or slower.** `FACT`: it acts on the check only when the release phase has ended. The delays in section 3 concern the recorded decision, which is what the 0.2 s limit judges.

New since then: `ONE_MORE_LOOK_CLAIM_2026-12-24.md` (option (d) and PR3), and on `g4-d45-readings` the readings stated before D45 with an offline scorer.
