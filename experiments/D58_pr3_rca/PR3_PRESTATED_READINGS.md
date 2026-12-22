# PR3 failure analysis: readings stated before any PR3 record exists (D58, UNSCORED)

Status: `PROPOSAL` of readings, committed before the round-3 pilot (PR3: c1 only, seeds 28163-28172) produced any
record. Closes gap G-9 of `docs/G4_AFTER_PR3_RUNBOOK.md` (branch `g4-post-pr3-plan`). Under P-214 (standing approval of
the runbook's recommended fixes). Modelled on `experiments/D51_pr2_rca/PRESTATED_READINGS.md` and D51 README §7
(T1-T7), which are not edited.

- Written 2026-12-22 from about 09:00Z (UTC). At 09:16Z neither `experiments/E9_scored_g4/pilot_r3/run/` nor
  `pilot_r3/logs/` existed in the main tree (checked with `test -e` only; nothing listed or read); the PR3 plans were
  still compiling (`compile_batch.py ... --keep results/compiled/pilot_r3`, started about 08:56Z). So **no
  PR3 record existed** when this file and its checker were written and committed, not only "none was read".
- Commit time: the authoritative time is `git log -1 --format=%cI -- experiments/D58_pr3_rca/PR3_PRESTATED_READINGS.md`
  at the commit that added this file; a follow-up commit adds a line with the hash and time and changes nothing else.

Commit: `b5c5f14` (`b5c5f14e856e0a22b94f3375f7bcd19e4be4a253`), committed **2026-12-22T09:19:30Z** (UTC), pushed to
`origin/g4-post-pr3-plan` at once; `check_pr3_readings.py` in that commit has SHA-256
`dc57851bd2df168fbc1c3c999b4c2680e7d79b3f0dcfcc521d8cb491f626ee85`. At 09:19:51Z `pilot_r3/run/` still did not exist
(`test -e`). This line was added by the follow-up commit, which changes nothing else.
- Inputs used: the D51 revised RCA (README revision 1, X1-X3), `docs/G4_SCOPE_BRIEF_ADDENDUM_T10.md` (s28157 t8), the
  committed PR2 records (main `c1a0584`) and the D51 tables. No MuJoCo, simulation, replay, compile or rendering ran.
- The checker's `residual()` is D51 `closure_pose.residual`'s algorithm with candidates of 90° or more skipped
  (D51's `rotvec` returns 0 for an exact half turn, reachable only by exact synthetic inputs); a test checks that
  both give the same values on every A and B pose of two PR2 records.
- Checker: `check_pr3_readings.py` (this folder). Each reading below is tied to code that carries its marker
  (`F1`..`F6`, `P1`..`P7`, `G1`..`G4`) on or next to the implementing line;
  `test_check_pr3_readings.py::test_every_reading_is_marked_in_code` checks every marker. The checker writes its own
  SHA-256 into every output (`checker_sha256`).
- Labels: `FACT` (from records or code), `INFERENCE`, `ASSUMPTION`, `PROPOSAL`.

## 0. What is and is not blind (`FACT`, disclosed)

- Every threshold was chosen with the PR2 records and D51/T10 analyses in view. The readings are out of sample only
  with respect to PR3.
- Two choices were made after running the checker on PR2 (calibration, §4):
  - the cause-1 cosine line is **cos ≥ 0.5**, not T7's 0.8 "pure re-seat" line. With 0.8, s28151 t18 (cos 0.706)
    would read as cause 5 alone; D51's revised RCA reads t18 as "a face-axis re-seat ⊕ a pad-normal rotation, about
    equally". 0.5 keeps the rotation within 60° of "back to square";
  - the A2 offset line is **2.5°** about B's approach axis: above every PR2 + D10 c1 first closure (max 2.19°, n 58;
    `D51_pr2_rca_t10/tables/receive_pose_decomp.csv`) and below k7's 3.40°.
- P7 (the T10 +x half-turn line) is in sample for PR2 (T10 fitted it on PR2 + D10); it is out of sample for PR3 only.
- No PR3 count, rate, or pass probability was used. For context only (not a reading): the round-3 review gave
  P(PR3 10/10 | c1) about 0.33-0.38 (`D56_g4_round3/REVIEW_ROUND3_INDEPENDENT.md` M1).

## 1. Mechanisms carried from PR2 (`INFERENCE`, D51 revised RCA and addendum T10)

| Id | Mechanism | PR2 failures it explains |
|---|---|---|
| C1 (D51 cause 1) | Orientation offset of the cube in A's grip, inherited through handoffs, re-seated (and often overshot) during the next turn, about the turn's rotation axis | s28153 t2 (+x prime, 2.155°), s28157 t8 (+x half, 2.263°), part of s28151 t18 |
| C5 (D51 cause 5) | Move type: ±y half turns rotate the core more, across "back to square", whatever the offset | part of s28151 t18 (+y half, 2.195°) |
| T10 | +x half turns push the core about A's pad normal: dy ≈ -0.55° - 1.53·y0 (post hoc, 9 turns) | amplifies C1 on s28157 t8 |
| C3 (D51 cause 3) | Drift is measured in the core's frame, so a large core rotation also reads as drift | s28151 t18 drift 1.391° |
| C2 (D51 cause 2) | Straddle A2 band never calibrated for two-layer grips, plus an inherited cube-in-A offset tail (C1 class) | s28153 k7 SAFE_STOP A2/I1 (56.255 mm, misalignment 3.40°) |
| C4 (D51 cause 4) | Turn torque demand | weak (corr -0.08); not used as a reading |

PR3 is c1 only. `INFERENCE`: C2's straddle baseline is removed; C1, C5, T10 and C3 act through turns, which ran at c1
depth in both holds in PR2, so they are not removed by c1-only.

## 2. Readings per failure event (F1-F6)

Definitions (checker docstring; D51 definitions): r0, r1 = core residual in A's gripper axes (x; y = A's pad normal;
z = the turned face's axis) at the end of TA_t and of TURN_t; axis = unit rotation axis TA → TURN in A's axes (not
rounded); a_par = |r0·axis|; cos = axis·(-r0/|r0|); perp = core × sin∠(axis, -r0); q = 1 quarter, 2 half, 3 prime;
side from the record's plan (+x, +y, -y); misB_z = core residual about B's approach axis at the end of H1_k. Limits:
core rotation 2.0°, drift 1.0° (`criteria.py` §5.2).

| # | Point | Reading (decided from records alone) | Implemented at |
|---|---|---|---|
| F1 | What counts as a failure event | Every one of: a turn with core rotation > 2.0° (TURN_CORE) or drift > 1.0° (TURN_DRIFT), non-finite values included; any other failed `ok_*` flag of a turn (TURN_OTHER); a `safe_stop`; `state_matches_expected` or `state_valid_after` false; non-empty `numerical_failures` or `audit_violations`; `void`; a `failure_reason`; `ops_completed` < number of ops without a safe stop. A turn whose `ok_core_rot`/`ok_drift` flag disagrees with the value is listed as FLAG_MISMATCH (check by hand). The tour verdict itself (incl. kill-and-resume, D8 gate, run state) is the D36 report's / `verify_g4`'s, not this checker's. | `record_events` |
| F2 | A core-rotation failure: which mechanism | **C1 signature**: a_par ≥ 1.0° (T4's line) and cos ≥ 0.5. **C5 signature**: a ±y half turn with perp ≥ 1.0° (T7 part ii). Label C1+C5 if both, C1 or C5 if one, NONE if neither. Descriptors (reported, not readings): overshoot = r0·axis and r1·axis of opposite sign with \|r1·axis\| ≥ 0.5°; on +x half turns, consistency with the T10 line (\|dy - (-0.55 - 1.53·y0)\| ≤ 0.5°). A turn without both poses is UNSCORABLE. | `describe_turn`, `record_events` |
| F3 | A drift failure | DRIFT_WITH_CORE if that turn's core rotation ≥ 1.5° (C3: the same event as a core motion; read its core rotation by F2 even if ≤ 2.0°); DRIFT_WITHOUT_CORE if < 1.5° (the non-target layers moved on their own: no PR2 mechanism). | `record_events` |
| F4 | An A2/I1 safe stop (c1) | From the first failing A2 decision of that receive: aperture < 50 mm → A2_EMPTY (closed on nothing: cube lost, the D10 s28149 class); above the band with \|misB_z\| ≥ 2.5° → A2_WIDE_OFFSET (C2's inherited-offset tail, now at c1); above the band with \|misB_z\| < 2.5° → A2_WIDE_BASELINE (c1 closures sit higher than PR2's: not a PR2 mechanism); below the band but ≥ 50 mm → A2_NARROW; no failing A2 decision → I1_ONLY. | `classify_a2` |
| F5 | Anything else | TURN_OTHER, a safe stop other than A2/I1 (jam stop, R2, carry loss, ...), state mismatch, numerical, audit, void, failure reason, incomplete without a stop: OUTSIDE_PR2_MECHANISMS. | `record_events` |
| F6 | Set-level reading | EXPLAINED_BY_PR2_MECHANISMS if every event (FLAG_MISMATCH aside) reads C1, C1+C5, C5, DRIFT_WITH_CORE or A2_WIDE_OFFSET; NOT_EXPLAINED_BY_PR2_MECHANISMS if none does; PARTLY_EXPLAINED otherwise; NO_FAILURE_EVENT_IN_RECORDS if no event; NOT_DECIDABLE_FROM_RECORDS if a record is missing, a hold is not c1, a plan is missing or its SHA-256 differs from the record's. | `PR2_MECHANISMS`, `set_reading` |

What each reading means for the RCA (`INFERENCE`, stated now; no fix is chosen here):
- **C1** (with or without overshoot): the inherited offset is still the driver at c1; c1-only did not address it.
  Points to squaring the cube in A's grip before turns or receives (option A family). If also T10-consistent on a +x
  half turn: the s28157 t8 pattern repeated.
- **C5**: the ±y half-turn class is the driver; squaring would not remove it. Points to a planner cost or exclusion
  for that edge class.
- **C1+C5**: the s28151 t18 pattern; both families are needed.
- **NONE**: a core-rotation excess with neither signature; the PR2 RCA does not explain it. Replay needed before any
  fix family is named.
- **DRIFT_WITH_CORE**: one event, read by its core rotation. **DRIFT_WITHOUT_CORE**: the non-target layers rotated;
  this is new (D51 cause 3's "drift re-measures the core" does not apply).
- **A2_WIDE_OFFSET**: c1-only removed C2's straddle baseline but not its inherited-offset tail (C1 class again).
  **A2_WIDE_BASELINE**: the premise of variant B (c1 closures have about 10 sd of margin) is wrong for PR3's plans.
  **A2_EMPTY**: a cube loss: the carry fixes did not hold.
- **OUTSIDE_PR2_MECHANISMS**: a failure class PR2 did not show; it is reported as such and not re-read as a PR2 class.

## 3. Population readings on all PR3 tours (P1-P7)

Scored on every scorable PR3 turn or closure, failed tour or not. Outcomes HELD, FALSIFIED, UNDECIDABLE, NOT_TESTED.

| # | Prediction (mechanism it tests) | Falsified if | Not testable if | Implemented at |
|---|---|---|---|---|
| P1 | Every c1 first B closure (A2 aperture, first attempt, ≥ 50 mm) is ≤ 55.90 mm (c1 margin; PR2 + D10 c1: mean 55.163 mm, sd 0.102, max 55.540, n 58; 55.90 mm is mean + 7 sd) | any closure > 55.90 mm | fewer than 10 such closures | `population` |
| P2 | No SAFE_STOP "A2/I1" in PR3 (variant B's premise: c1 removes the A2 stop) | any such stop (its F4 reading is reported) | – | `population` |
| P3 | T4 restated: every PR3 core-rotation or drift failure has a_par ≥ 1.0° (C1) | a failure with a_par < 1.0° | no such failure (NOT_TESTED); a failing turn unscorable (UNDECIDABLE) | `population` |
| P4 | T5a restated: mean core rotation of ±y half turns exceeds that of quarter turns by ≥ 0.3° (C5) | difference < 0.3° | fewer than 3 in either group | `population` |
| P5 | T6 restated: OLS slope of z1 on z0 (with intercept) in [0.5, 0.95] and sd(z1)/sd(z0) < 1 (partial persistence of offsets) | outside | fewer than 8 scorable turns | `population` |
| P6 | T5b restated: within +x prime turns, corr(core rotation, \|y0\|) ≥ 0.5 (C1 in t2's class) | corr < 0.5 | fewer than 4 such turns, or no spread | `population` |
| P7 | T10 line out of sample: over +x half turns, OLS of dy on y0 has slope < -1.0 (the core goes past square) and intercept < -0.2° (a push towards -y) | either fails | fewer than 5 +x half turns, or no spread | `population` |

What they mean (`INFERENCE`, stated now): P3-P7 all HELD with failures present supports carrying the PR2 picture to
PR3. P3 FALSIFIED weakens C1 as the general driver. P4 FALSIFIED weakens C5. P7 FALSIFIED withdraws the T10 line
(it was post hoc). P1 or P2 FALSIFIED says c1-only did not remove the closure problem (F4 says how). P5 outside its
range in either direction contradicts partial persistence.

## 4. Guard (G1-G4)

| # | Point | Rule | Implemented at |
|---|---|---|---|
| G1 | No accidental early run | Before any record is opened: a records path with a component `pilot_r3` or `PR3`, or any trial id in s28163-s28172, is refused (exit 2) unless `--pr3-results-exist` is given. The defaults (PR3 folder, PR3 block) are refused. | `guard_before_open`, `path_is_pr3`, `trials_are_pr3` |
| G2 | Last line | After a record is opened: `experiment == "PR3"`, a seed in 28163-28172 or a plan under `pilot_r3` is refused without the flag, with no output of its content. | `record_is_pr3`, `evaluate` |
| G3 | Flag needs the end of PR3 | With the flag, a PR3 set also needs `experiments/E9_scored_g4/pilot_r3/logs/PILOT_DONE` (or `--pilot-done`). | `guard_before_open` |
| G4 | Hold | Every PR3 record must be c1 (`--expect-hold c1`, default); otherwise NOT_DECIDABLE_FROM_RECORDS. | `evaluate` |

The checker writes nothing next to the records; `--out` refuses an existing file and any path under `pilot_r2/` or
`pilot_r3/`.

## 5. Calibration on PR2 (`FACT`; PR2 records, main `c1a0584`; `test_pr2_calibration`)

`check_pr3_readings.py --records experiments/E9_scored_g4/pilot_r2/run/results/PR2 --trials s28151,...,s28160
--expect-hold any --label PR2 --plan-root <repo>`:

| Event | Reading | Numbers |
|---|---|---|
| s28151 t18 (+y half) core 2.195° | C1+C5 | a_par 1.113°, cos 0.706, perp 1.555°, overshoot |
| s28151 t18 drift 1.391° | DRIFT_WITH_CORE | core 2.195° |
| s28153 t2 (+x prime) core 2.155° | C1 | a_par 1.223°, cos 0.867, overshoot |
| s28153 k7 SAFE_STOP A2/I1 | A2_WIDE_OFFSET | 56.255 mm, misB_z 3.398° (retry 56.222 mm) |
| s28157 t8 (+x half) core 2.263° | C1 | a_par 1.037° (T4's value), cos 0.968, overshoot, T10-consistent (dy -2.245° against -2.102°) |

Set reading EXPLAINED_BY_PR2_MECHANISMS. Population on PR2 (mixed holds; P1 on the 40 PR2 c1 first closures): P1 HELD
(max 55.540 mm), P2 FALSIFIED (k7), P3 HELD, P4 HELD (1.081° vs 0.598°), P5 HELD (slope 0.764, sd ratio 0.835),
P6 HELD (corr 0.93, n 15), P7 HELD (slope -1.68, intercept -0.44°, n 6; in sample). All plan SHA-256 values match the
records. These reproduce D51's readings of PR2; they are a check of the checker, not evidence about PR3.

## 6. How to run after PR3 (do not run before `PILOT_DONE`)

```bash
# WSL, repo root, after PR3's PILOT_DONE exists; one Python process; no MuJoCo is loaded
/home/fwdev/.venvs/rubiknetic/bin/python -B experiments/D58_pr3_rca/check_pr3_readings.py --pr3-results-exist \
    --out experiments/D58_pr3_rca/results/pr3_readings.json
```
The output and the readings it reports go into the FAIL-branch RCA (runbook F3/F4) as they are; any later reading
that departs from them is labelled post hoc.
