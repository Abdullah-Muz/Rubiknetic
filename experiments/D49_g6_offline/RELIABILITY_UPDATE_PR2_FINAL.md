# G6 reliability update with the FINAL PR2 records (2026-12-20; UNSCORED; offline arithmetic only)

**Status.** Analysis for the user. It contains no recommendation and no `PROPOSAL`; it is not a decision and not a
G4 or G6 result. It replaces the numbers of `RELIABILITY_UPDATE_PR2_INTERIM.md` (6 of 10 tours, 2026-12-19), which is
kept unchanged as the record of what was seen early (P-203). PR2 ended with run state COMPLETE: **7 of 10 tours
passed, so PR2 FAILS its 10/10 rule (P-200 (1)); the user confirmed FAIL.** No MuJoCo simulation, compile or rendering
was run. The ten PR2 record JSON files were read read-only (no trace or signals array, nothing under
`pilot_r2/logs/`); their SHA-256 was the same before and after the read (§7). Root-cause analysis is another worker's
(branch `g4-pr2-rca`) and is not attempted here.

**Labels.** `FACT` = read from a committed record, report or decision (source given), or a count made here by code
from the records. `INFERENCE` = arithmetic on facts. `ASSUMPTION` = taken as true for an estimate, not checked.
Arithmetic: `reliability_update_final.py` (reuses `reliability_update.py`). Output:
`results/reliability_update_pr2_final_2026-12-20.json`. Tests: `test_d49_reliability_update_final.py`.

---

## 0. Summary

- **Counts** (`FACT`, G4 per-op criteria, clean rules, all 10 PR2 tours): **4 operation failures in 265 operations**
  (any failure). **1/265** ended a tour (s28153 op 11, A→B, A2/I1); **3/265** were §5.2 limit excesses on turns that
  completed (s28151 t18, s28153 t2, s28157 t8; all core rotation 2.155-2.263° against 2.0°, s28151 also drift).
- **Agreement** (`FACT`): the counts equal the filled G4 scope brief §1.1a (`docs/G4_SCOPE_DECISION_BRIEF_FILLED.md`,
  `g4-pr2-rca` `baeb035`) on all 12 compared counts, and the D36 final report on every tour result and on its
  tour-ending count **1/255** (the report leaves the 10 t0 operations out of the exposure; with them, 1/265).
- **Rates** (`INFERENCE`, exact two-sided Clopper-Pearson 95 %):
  - any failure 1.51 % [0.41, 3.82]; tour-ending only 0.38 % [0.01, 2.08];
  - c1 tours 0/141 = 0 % [0, 2.58]; straddle tours 4/124 = 3.23 % [0.89, 8.05] (post hoc split, §2.3);
  - pooled with D10 10/381 = 2.62 % [1.27, 4.77].
- **Projected solve success, any failure** (`INFERENCE`; independence `ASSUMPTION`), at the planner op counts of the
  cost-aware study:

  | Stage | Ops, first → cost-chosen | PR2 1.51 %, first | PR2, cost-chosen | p needed for 80 % (cost-chosen) |
  |---|---|---|---|---|
  | L_s = 8 | 39.0 → 37.3 | 55.3 % | 56.8 % | 0.598 % |
  | L_s = 10 | 50.4 → 48.5 | 46.5 % | 47.9 % | 0.459 % |
  | L_s = 12 | 59.0 → 56.0 | 40.9 % | 42.8 % | 0.398 % |
  | uniform | 99.4 → 89.7 | 22.2 % | **25.7 %** | 0.249 % |

- **Distance to 80 %** (`INFERENCE`): at the PR2 any-failure rate the per-op failure probability must fall
  **3.3×** (L_s = 10) to **6.1×** (uniform, cost-chosen). Counting tour-ending failures only, PR2 already sits at
  0.8-1.5× of the needed rate. The gap is set by the three turn limit excesses, as at the interim.
- **Interim → final** (`INFERENCE`): any 3/150 = 2.00 % → 4/265 = 1.51 %; full solve (98.4 ops) 13.7 % → 22.4 %.
  The interval narrowed from [0.41, 5.73] to [0.41, 3.82]; the lower end did not move.

## 1. Inputs and definitions

**Records (`FACT`).**
- D10: `experiments/E9_scored_g4/pilot_d10/run/results/D10/s28145..s28150.json` (committed, `e3fa63b`). History only.
- PR2: `C:\dev\Rubiknetic\experiments\E9_scored_g4\pilot_r2\run\results\PR2\s28151..s28160.json`, manifest run code
  `2276c247782d+smoke`, `scored: false` (pilot of record, P-196), read in place. Holds alternate by seed parity:
  odd seeds straddle, even seeds c1 (D36 report, pilot section).
- D36 final report (read only): `C:\dev\Rubiknetic_wt_g4_pr2_report\experiments\D36_pilot_report\out_pr2_final\
  pr2_pilot_final.json`, SHA-256 `25fffdc6…f686`, generated 2026-12-20T06:20:19Z, run state COMPLETE.
- Cost-aware study: `results/cost_aware_solve_study_2026-12-20.json` (`39dfe6d`; 110 scrambles on D49 development
  draws 880100-880419), SHA-256 `2614ad6f…e15d`.

**Per-op attribution (`FACT`, code).** `g6_verdict.op_failures`, which applies the G4 `criteria.py` clean-tour rules
read-only and reproduces the D31 ledger 6/116 on D10 (interim §1). No phase was unattributed in any of the 16 records.
Tour-level G4 `evaluate_record` gives the same 7 pass / 3 fail as the D36 report.

**Failure definitions** (unchanged from the interim):
- **Exposure n** = executed operations: t0, A→B handoff, B→A handoff, carry, turn; the operation at which a SAFE_STOP
  ended the tour is included.
- **Any failure (k_any)** = operations with at least one failure under the G4 per-op criteria. This is the G6 solve
  criterion (draft v1 §5.1: a solve fails on any failed turn, handoff or carry check, a missed detection or a
  SAFE_STOP), so **k_any drives every solve projection**.
- **Tour-ending (k_end)** = the operation at which the tour's SAFE_STOP ended it.
- **Limit excess (k_limit)** = k_any − k_end: the operation completed and the tour went on, but a per-op limit failed.

**Independence (`ASSUMPTION`).** Every projection treats operations as independent Bernoulli trials with one rate
(or one rate per hold). Failures may cluster by tour, hold, turn type or inherited tilt: s28153 had two, and the RCA's
cause 1 (tilt carried through handoffs) is a dependence mechanism by its nature. Clustering makes the exact intervals
too narrow.

## 2. Counts (`FACT`)

### 2.1 Failure events (all 10 tours)

| Tour (hold) | Op | Kind | Class | What the record shows |
|---|---|---|---|---|
| s28151 (straddle) | 27 | turn t18 D2 | limit excess, completed | drift 1.391° > 1.0°, core rotation 2.195° > 2.0°; all 32 ops completed, final state correct |
| s28153 (straddle) | 3 | turn t2 R' | limit excess, completed | core rotation 2.155° > 2.0° |
| s28153 (straddle) | 11 | A→B | tour-ending | A2/I1 failed on both attempts; SAFE_STOP, state KNOWN |
| s28157 (straddle) | 15 | turn t8 L2 | limit excess, completed | core rotation 2.263° > 2.0°; all 26 ops completed, final state correct |

Tours 7-10 added 115 operations and one failure (s28157). No A7d drop decision and no carry failure in any PR2 tour.

### 2.2 Exposure and failures per kind (k_any / n; tour-ending in brackets)

| Kind | D10 | PR2 final | PR2 interim (6 tours) | CP 95 %, PR2 final |
|---|---|---|---|---|
| t0 | 0/6 | 0/10 | 0/6 | 0-30.8 % |
| A→B handoff | 4/34 (4) | 1/75 (1) | 1/42 (1) | 0.03-7.2 % |
| B→A handoff | 0/30 | 0/74 | 0/41 | 0-4.9 % |
| carry | 2/22 (0) | 0/50 | 0/29 | 0-7.1 % |
| turn | 0/24 | 3/56 (0) | 2/32 (0) | 1.1-14.9 % |
| **all, any** | **6/116** | **4/265** | 3/150 | 0.41-3.82 % |
| **all, tour-ending** | **4/116** | **1/265** | 1/150 | 0.01-2.08 % |

### 2.3 By hold (post hoc)

| Hold | Tours passed | Any failure | Tour-ending | One-sided 95 % upper (any) |
|---|---|---|---|---|
| c1 | 5/5 | **0/141** = 0 % [0, 2.58] | 0/141 | 2.10 % |
| straddle | 2/5 | **4/124** = 3.23 % [0.89, 8.05] | 1/124 = 0.81 % [0.02, 4.41] | 7.23 % |

- One-sided Fisher exact test, straddle more than c1: p = 0.047 (`INFERENCE`). The comparison was chosen after the
  interim had already shown every failure on straddle tours (P-203), so this p-value is post hoc and not a test of a
  stated hypothesis. Tours 7-10 alone (1 straddle failure in 2 straddle tours, 0 in 2 c1 tours) are far too few to
  confirm it.
- D10 pointed the other way (c1 4/64, straddle 2/52). The executor changed between the rounds (interim §3), so D10
  says little about the current hold effect.
- The RCA attributes the straddle-only A2/I1 stop to a width band calibrated on one-layer grips (brief §1, cause 3)
  and the three core-rotation excesses to inherited tilt plus turn type (causes 1 and 5). Why those excesses came only
  on straddle tours is not established (`FACT`, brief §2).

## 3. Rates and intervals (`INFERENCE`)

| Estimate | k/n | p | CP 95 % | Jeffreys 95 % | One-sided 95 % upper |
|---|---|---|---|---|---|
| PR2, any | 4/265 | 1.51 % | 0.41-3.82 % | 0.51-3.55 % | 3.42 % |
| PR2, tour-ending only | 1/265 | 0.38 % | 0.01-2.08 % | 0.04-1.75 % | 1.78 % |
| PR2 c1, any | 0/141 | 0 % | 0-2.58 % | 0-1.76 % | 2.10 % |
| PR2 straddle, any | 4/124 | 3.23 % | 0.89-8.05 % | 1.10-7.49 % | 7.23 % |
| PR2 straddle, tour-ending | 1/124 | 0.81 % | 0.02-4.41 % | 0.09-3.71 % | 3.77 % |
| Pooled with D10, any | 10/381 | 2.62 % | 1.27-4.77 % | 1.36-4.61 % | 4.41 % |
| D10, any | 6/116 | 5.17 % | 1.92-10.92 % | 2.19-10.35 % | 9.95 % |

Sensitivity (`INFERENCE`):
- **Ops until the first failure** (the hazard that matters when a solve ends at its first failure): PR2 3/243 =
  1.23 % [0.26, 3.57]; straddle 3/102 = 2.94 %; c1 0/141.
- **Tour-level cross-check:** 7/10 passed, CP [34.8, 93.3] %. At 1.51 % per op a 28.3-op tour passes with 65 %
  probability; 10 of 10 such tours pass with 1.4 % probability. For P(10/10) = 50 % the rate would have to be at most
  0.245 %, for 80 % at most 0.079 %. The G4 10/10 rule is therefore about as demanding as 80 % success on random-state
  solves.
- **Pooling:** one-sided Fisher p = 0.048 for "D10 rate > PR2 rate". As at the interim, PR2 alone is the estimate for
  the current executor; pooled is a pessimistic cross-check.

## 4. Projected solve success (`INFERENCE`)

**Model** (`ASSUMPTION`): a solve of N operations (t0 included) succeeds with probability (1 − p)^N. The tables give
the mean of (1 − p)^N_i over the scrambles of each stage of the cost-aware study (planner op counts, not compiled
plans). Brackets: p at the CP interval ends. "First" is the D49 stage solve; "cost-chosen" is the P-205 (3) layer's
choice (objective `ops`, slack 2; DEVELOPMENT, not in force).

### 4.1 Any failure (the G6 solve criterion)

| Stage (scrambles) | Solution | Mean ops (range) | Handoffs | PR2 1.51 % | Pooled 2.62 % | p needed for 80 % | Improvement needed at PR2 |
|---|---|---|---|---|---|---|---|
| L_s = 8 (30) | first | 39.0 (32-46) | 22.8 | 55.3 % [22.0, 85.1] | 35.5 % | 0.570 % | 2.7× [0.7, 6.7] |
| | cost-chosen | 37.3 (31-46) | 21.6 | 56.8 % [23.6, 85.7] | 37.3 % | 0.598 % | 2.5× [0.7, 6.4] |
| L_s = 10 (30) | first | 50.4 (42-59) | 30.1 | 46.5 % [14.2, 81.2] | 26.3 % | 0.442 % | 3.4× [0.9, 8.7] |
| | cost-chosen | 48.5 (41-57) | 28.5 | 47.9 % [15.3, 81.8] | 27.6 % | 0.459 % | 3.3× [0.9, 8.3] |
| L_s = 12 (30) | first | 59.0 (48-67) | 35.2 | 40.9 % [10.2, 78.4] | 21.0 % | 0.378 % | 4.0× [1.1, 10.1] |
| | cost-chosen | 56.0 (47-66) | 33.1 | 42.8 % [11.5, 79.3] | 22.7 % | 0.398 % | 3.8× [1.0, 9.6] |
| uniform (20) | first | 99.4 (91-110) | 59.5 | 22.2 % [2.1, 66.3] | 7.2 % | 0.224 % | 6.7× [1.8, 17.0] |
| | cost-chosen | 89.7 (76-97) | 52.0 | **25.7 %** [3.1, 69.0] | 9.3 % | 0.249 % | **6.1×** [1.7, 15.4] |

- If the true rate were the one needed for 80 % at uniform / cost-chosen (0.249 %), 4 or more failures in 265
  operations would happen with probability 0.5 %; at L_s = 10 / cost-chosen (0.459 %), 3.5 %. The final data do not
  fit 80 % random-state solves under the G6 criterion (`INFERENCE`).
- The cost-aware choice adds 1.4-3.5 points at PR2 rates and does not close the gap (as in `COST_AWARE_SOLVE_STUDY.md`
  §4).
- Generic lengths, for continuity with the interim (4.87 ops per move + t0): 6 moves 63.2 %, 10 moves 47.0 %, full
  solve (98.4 ops) 22.4 % [2.2, 66.6] at PR2; 26.7 % and 7.3 % pooled (10 moves, full).

### 4.2 Per hold and tour-ending only (cost-chosen; post hoc / not the G6 criterion)

| Stage | c1, any: S at CP upper p (2.58 %) / at one-sided upper (2.10 %) | straddle, any 3.23 % | PR2 tour-ending only 0.38 % |
|---|---|---|---|
| L_s = 8 | 37.9 % / 45.4 % | 29.6 % [4.5, 71.8] | 86.9 % [45.7, 99.6] |
| L_s = 10 | 28.2 % / 35.8 % | 20.5 % [1.8, 65.0] | 83.2 % [36.1, 99.5] |
| L_s = 12 | 23.3 % / 30.6 % | 16.1 % [1.0, 60.8] | 80.9 % [30.9, 99.5] |
| uniform | 9.7 % / 15.0 % | 5.4 % [0.1, 45.1] | 71.3 % [15.2, 99.2] |

- **c1 has no point estimate worth projecting:** 0/141 gives a point of 0 %, so the point projection is 100 % and
  meaningless. What the data say is only that the c1 rate is below 2.1 % (one-sided 95 %); the table shows the
  pessimistic end. 80 % uniform solves need 0.249 %, about 8× below that bound, so the c1 data neither show nor rule
  out 80 % (`INFERENCE`).
- **Tour-ending only:** PR2 is at 0.8× (L_s = 10) to 1.5× (uniform) of the needed rate. The three turn limit excesses
  make the difference between "plausibly 70-80 %" and "about 25 %".

## 5. Solve-level evidence plans under each G4 scope option (no recommendation)

Common arithmetic (`INFERENCE`):
- **Clean-run rule for "at least 80 %"** (one-sided exact 95 % lower bound): 14 of 14 clean solves, 21 of 22, or 28
  of 30. These are fixed-N rules; restarting the count after a failure invalidates the bound.
- **Zero-failure exposure** that alone would bound the per-op rate at or below the rate needed for 80 % (one-sided
  95 %): 652 operations at L_s = 10 cost-chosen (677 first), 1,204 for uniform cost-chosen (1,334 first). That is
  about 23-24 or 43-47 six-move G4 tours of 28.3 operations, with no failure at all.
- **Chance of 14/14** at the PR2 any-failure point: uniform cost-chosen 5.4 × 10⁻⁹ (optimistic CP end 0.56 %);
  L_s = 10 cost-chosen 3.3 × 10⁻⁵ (optimistic end 6.0 %). Tour-ending only: uniform 0.87 % (optimistic end 89 %);
  L_s = 10 7.7 % (optimistic end 94 %).
- G6 draft v1 is "NOT IN FORCE ... Requires G4 sign-off" (line 3). No G6 solve can run under it until G4 is signed
  off in some form (`FACT`).

**Option A — fix and run one more pre-registered pilot.** The PR2 rates describe the executor before the fix, so none
of the projections above would carry over: the fixed executor's rate would be unknown until its own pilot. A new
10-tour pilot passes its 10/10 rule with probability 50 % only if the per-op rate is at most 0.245 % (80 %: 0.079 %),
which is already near the 0.249 % that 80 % random-state solves need. If it passed, it would add about 283 operations,
and the 10/10 pass alone would bound the rate only at about 1.1 % (one-sided 95 %, 0/283), which projects to about
60 % at L_s = 10 and 39 % uniform (cost-chosen), not 80 %. The solve-level evidence would then come from G6 itself: stage S as
planned (S1 pilot, then the G-29 m = 1 futility rule), and an 80 % claim would need 14/14 clean solves of the claimed
length. An 80 % claim becomes plausible only if the fix brings the rate near 0.25-0.46 %, the tour-ending-only level
PR2 already shows.

**Option B — narrow G4 to c1 holds.** G6 would then run every solve with the c1 hold instead of seed parity (draft v1
line 188; `g6_runner.HOLD_BY_SEED_PARITY`); `C1_ONLY_PLANNING_STUDY.md` checks what that does to planning. The rate
estimate would be c1's 0/141, an upper bound of 2.10 %, which supports neither a projection nor a claim. It is post
hoc, from 5 tours, and causes 1 and 5 (core rotation) are not known to be hold-specific. A c1-only G4 pilot of 10
tours with no failure would bring the c1 exposure to about 424 operations and the bound to about 0.70 %. A solve-level
claim of 80 % at L_s = 10 would still need either about 650 failure-free operations in total (about 230 more beyond
such a pilot) or 14/14 clean c1 stage-S solves; for uniform states, about 1,200 operations or 14/14 clean random-state
solves (about 6.4-9.4 h of machine time each, D48 §1.2).

**Option E — a revised check in a new pre-registration.** If a revised drift / core-rotation check, justified without
reference to PR2, made the three PR2 turn excesses pass, the tour-ending-only figures are the most favourable bound
(`ASSUMPTION`: none of the three would count): 0.38 % [0.01, 2.08], uniform cost-chosen 71.3 % [15.2, 99.2], L_s = 10
83.2 %. G6's solve criterion would have to follow the revised check in its own pre-registration (draft v1 §5.1 now
counts every G4 per-op criterion). The evidence plan is then the same clean-run rule: 14/14 at the claimed length;
at the bound's point the chance of 14/14 is 7.7 % at L_s = 10 and 0.87 % uniform. With n = 265 and one event, the
interval spans two orders of magnitude, so the revised metric's rate would still need its own pilot evidence.

**Option D — stop G4 here.** G4 is not signed off, PR2 is recorded as a negative result, and G6 draft v1 cannot run
(it requires G4 sign-off). There is then no solve-level evidence plan within the current gates: what G6 can report is
the offline tooling (fake-executor tests, planner and solver studies) and these projections, labelled as projections
from an unsigned-off executor. Any G6 simulation would need a new user decision on its basis.

## 6. Limits (`ASSUMPTION` / caveats)

- **Independence and a uniform rate** are `ASSUMPTION`s; s28153 had two failures and the RCA's cause 1 is a carried
  state, which makes failures within a solve dependent.
- **Extrapolation:** 11-32-op tours stretched to 37-110-op solves; effects that grow with length (accumulated tilt)
  are not modelled.
- **Planner op counts:** the stage op counts are static plans of the D28 planner, not compiled or executed plans.
- **Post hoc hold split:** the c1 / straddle comparison was not pre-registered and was suggested by the interim data.
- **Small k:** with 4 events, one failure more or less changes the uniform projection by about 1.4× (3/265: 36.1 %, 5/265: 18.2 %, cost-chosen).

## 7. Reproduction and provenance

```
# WSL, worktree root (one process, about 7 s, about 116 MB peak RSS)
PYTHONPATH=src OMP_NUM_THREADS=1 /home/fwdev/.venvs/rubiknetic/bin/python -B \
  experiments/D49_g6_offline/reliability_update_final.py \
  --pr2-dir /mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/run/results/PR2 \
  --d36-report /mnt/c/dev/Rubiknetic_wt_g4_pr2_report/experiments/D36_pilot_report/out_pr2_final/pr2_pilot_final.json
```

- The script accepts only tids s28151-s28160, refuses any `logs` folder, reads `<tid>.json` only, and hashes every
  input before and after (and the D36 report).
- SHA-256 of the six interim inputs is identical to the interim note's table. New inputs (identical before and after):

| File | SHA-256 |
|---|---|
| s28157.json | ca8a24a66e0d5755fce8dc8c9f30469752912e3a372e40784ffffe8924445cf5 |
| s28158.json | 3cf8a8975fa5386dfabe85e9f3ca97199bfeb6a4d6afc73efdcbd5932eca9a3c |
| s28159.json | 6c45e1e67bfebacbc2afdf5197be42b978a02ffd2b336fde0227c33f7df44dae |
| s28160.json | a2cc4b07bc2a8cf8b9b429c9429095e1d2d61ccaa07f3bac29c86f3dad78f86c |

The tests re-derive the D10 part from the committed records and check the PR2 part, the cross-checks and every
projection for internal consistency from the committed JSON. They never read a `pilot_r2` file.
