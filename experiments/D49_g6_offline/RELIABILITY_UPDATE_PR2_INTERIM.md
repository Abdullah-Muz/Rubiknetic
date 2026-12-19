# G6 reliability update with the PR2 interim records (2026-12-19; UNSCORED; offline arithmetic only)

**Status.** Analysis for the user; it contains no `PROPOSAL`. Not a decision, not a G4 or G6 result, and not the
P-200 (1) verdict: that verdict is taken only on all 10 PR2 records. **The PR2 figures below are interim: 6 of 10
tours (s28151-s28156). The user chose to see them early, while tour 7 was running (P-203, `main` DECISION_LOG
line 282).** They can change when tours 7-10 finish. No MuJoCo simulation, compile or rendering was run. Only the six
finished PR2 record JSON files were read, read-only (no trace or signals array, no tour 7-10 file, nothing under
`pilot_r2/logs/`). Their SHA-256 was the same before and after the read (§7). Root-cause analysis of the PR2 failures
is another worker's task (branch `g4-pr2-rca`) and is not attempted here.

**Labels.** `FACT` = read from a committed record, report or decision (source given), or a count made here by code
from the records. `INFERENCE` = arithmetic on those facts. `ASSUMPTION` = taken as true for an estimate, not
checked. `PROPOSAL` = for the user to decide (none in this note). Arithmetic: `reliability_update.py`. Output:
`results/reliability_update_pr2_interim_2026-12-19.json`. Tests: `test_d49_reliability_update.py`.

This note updates the reliability figures of `docs/G6_FEASIBILITY_AFTER_D10_2026-12-12.md` §1.2-1.3 ("the G6 brief"),
`experiments/D48_g6_groundwork/G6_GROUNDWORK_2026-12-18.md` §3 ("D48"), and the D10-based numbers in
`S1_PILOT_PLAN.md` §6 and brief §7.2 (G-29). Those documents are not changed.

---

## 0. Summary

- **Counts** (`FACT`, G4 per-op criteria, clean rules). PR2 interim: **3 operation failures in 150 operations**.
  One of them ended a tour (**1/150**); two were limit excesses on turns that completed (**2/150**). D10: **6/116**
  (4/116 tour-ending, 2/116 on completed carries), the same 6/116 as the D31 ledger. Pooled: **9/266** (5/266
  tour-ending).
- **Per-op failure rate, any failure** (`INFERENCE`, two-sided exact Clopper-Pearson 95 %):
  - PR2: 2.00 % [0.41, 5.73].
  - Pooled: 3.38 % [1.56, 6.33].
  - D10: 5.17 % [1.92, 10.92].
- **Projected solve success** (`INFERENCE`; independent operations at one uniform rate is an `ASSUMPTION`):

  | Solve | PR2 | Pooled | D10 |
  |---|---|---|---|
  | 10-move scramble, about 50 ops | 36.6 % [5.3, 81.4] | 18.1 % | 7.1 % |
  | Full solve, about 98 ops | **13.7 %** [0.3, 66.5] | **3.4 %** | **0.5 %** |

- **Distance to 80 % full-solve success.** That target needs a per-op rate of 0.227 % or less.
  - PR2 is **8.8× too high** (1.8-25× over its interval). Pooled is 14.9× too high, D10 22.8×.
  - If the true rate were 0.227 %, 3 or more failures in 150 operations would happen with probability 0.5 %. So the
    interim data do not fit 80 % full solves (`INFERENCE`).
  - Counting tour-ending failures only, PR2 is 1/150. That fits 80 % (probability 29 %); the gap comes from the two
    turn limit excesses.
- **The 14-clean-solves rule for 80 %:** the probability of 14 clean full solves in a row is about 10⁻¹² at the PR2
  point. Even at the optimistic end of its interval it is 0.3 %. For 10-move scrambles the figures are 8 × 10⁻⁷ and
  5.6 %.
- **For the G6 plan** (`INFERENCE`; §5):
  - The S1 pilot (3 stage-S solves) now expects about 1.1 passes, not 0.2.
  - The G-29 futility rule (b, m = 1) would very likely be met: P(at least one pass in 10 stage-S solves) is 99 %
    at the PR2 rate and 86 % at the pooled rate. So it would stop stage R only if the rate were D10-like or worse.
  - "At least one verified full solve" looks likely within 30 stage-R attempts at PR2 rates (98.8 %). An 80 % claim
    still looks out of reach.

## 1. Inputs and definitions

**Records (`FACT`).**
- D10: `experiments/E9_scored_g4/pilot_d10/run/results/D10/s28145..s28150.json`, committed, manifest commit
  `e3fa63b`.
- PR2: `C:\dev\Rubiknetic\experiments\E9_scored_g4\pilot_r2\run\results\PR2\s28151..s28156.json`, manifest commit
  `2276c24`, `scored: false` / `smoke: true` (pilot of record, P-196), read in place.
- Holds alternate tour by tour, 3 c1 and 3 straddle per round. In D10 the odd seeds were c1; in PR2 the odd seeds
  were straddle (records).

**Per-op attribution (`FACT`, code).**
- The attribution code is `g6_verdict.op_failures`. It applies the G4 `criteria.py` clean-tour rules read-only and
  attributes each failure to the operation whose phases, turn checks, retries, A7d decisions, handoff pose or
  SAFE_STOP produced it.
- On D10 it reproduces the D31 ledger exactly: A→B 4/34, B→A 0/30, carry 2/22, turn 0/24, t0 0/6 (README §3; test).
- No phase was left unattributed in any of the 12 records.
- Tour-level G4 `evaluate_record` agrees with the interim result reported to the user under P-203: PR2 4 pass
  (s28152, s28154, s28155, s28156), 2 fail; D10 2 pass.

**Definitions.**
- **Exposure n** = executed operations: t0, A→B handoff, B→A handoff, carry and turn. The operation at which a
  SAFE_STOP ended the tour is included. Operations after a limit excess count, because the tour went on and they
  were judged.
- **k_any** = operations with at least one failure under the G4 per-op criteria. This is the G6 solve criterion:
  draft v1 §5.1 fails a solve on any failed turn, handoff or carry check, a missed detection or a SAFE_STOP. **k_any
  is the count used for solve projections.**
- **k_end (tour-ending)** = the operation at which the tour's SAFE_STOP ended it.
- **k_limit (limit excess on a completed op)** = k_any − k_end. The operation finished and the tour continued, but a
  per-op limit or contact/support check failed.

## 2. Counts (`FACT`)

### 2.1 The failure events

| Tour (hold) | Op | Kind | Class | What the record shows |
|---|---|---|---|---|
| D10 s28147 (c1) | 4 | carry | limit excess, completed | `C2_carry#2` robot-stand contact (rank-8 edge, now excluded by P-188 G-1 c) |
| D10 s28147 (c1) | 22 | A→B | tour-ending | A7d "drop suspected" safe stop (k = 13) |
| D10 s28148 (straddle) | 10 | A→B | tour-ending | A7d "drop suspected" (k = 7) |
| D10 s28149 (c1) | 14 | carry | limit excess, completed | cube lost in `C2_carry#3`: 13,445 unsupported steps, arm-arm contact |
| D10 s28149 (c1) | 15 | A→B | tour-ending | A2/I1 failed after one retry (k = 9). This is the consequence of op 14: one physical event counted twice |
| D10 s28150 (straddle) | 7 | A→B | tour-ending | A7d "drop suspected" (k = 5) |
| PR2 s28151 (straddle) | 27 | turn t18 D2 | limit excess, completed | drift 1.391° > 1.0°, core rotation 2.195° > 2.0°. The oracle saw the correct move; all 32 ops completed with the correct final state; logged as a missed detection |
| PR2 s28153 (straddle) | 3 | turn t2 R' | limit excess, completed | core rotation 2.155° > 2.0°; logged as a missed detection |
| PR2 s28153 (straddle) | 11 | A→B | tour-ending | A2/I1 failed on both attempts (k = 7; aperture 56.26 / 56.22 mm). Safe stop, state KNOWN |

PR2 had **no A7d drop decision** in the six tours and **no carry failure** (0/29). D10 had three A7d stops and two
failed carries (records; `FACT`).

### 2.2 Exposure and failures per kind (k_any / n; tour-ending in brackets)

| Kind | D10 | PR2 interim | Pooled |
|---|---|---|---|
| t0 | 0/6 | 0/6 | 0/12 |
| A→B handoff | 4/34 (4) | 1/42 (1) | 5/76 (5) |
| B→A handoff | 0/30 | 0/41 | 0/71 |
| carry | 2/22 (0) | 0/29 | 2/51 (0) |
| turn | 0/24 | 2/32 (0) | 2/56 (0) |
| **all, k_any** | **6/116** | **3/150** | **9/266** |
| **all, tour-ending k_end** | **4/116** | **1/150** | **5/266** |
| all, limit excess k_limit | 2/116 | 2/150 | 4/266 |

### 2.3 By hold (k_any / n)

| Hold | D10 | PR2 interim | Pooled |
|---|---|---|---|
| c1 | 4/64 (6.3 %) [1.7, 15.2] | 0/81 (0 %) [0, 4.5] | 4/145 (2.8 %) [0.8, 6.9] |
| straddle | 2/52 (3.8 %) [0.5, 13.2] | 3/69 (4.3 %) [0.9, 12.2] | 5/121 (4.1 %) [1.4, 9.4] |

Notes on the hold split:
- In PR2 every failure came on a straddle tour (s28151, s28153). In D10 most came on c1 tours. The two rounds point
  in opposite directions (`FACT`).
- One-sided Fisher exact tests (`INFERENCE`): PR2 straddle against c1, p = 0.095; D10 c1 against straddle, p = 0.44.
  Neither round separates the holds at conventional levels.
- With 3 tours per hold per round, a real hold effect cannot be told apart from chance. A hold-specific per-op rate
  is not estimable with useful precision: PR2 c1 at 0/81 says only "below 4.5 %".
- Tour-level: PR2 c1 3/3 passed, straddle 1/3. D10 c1 1/3, straddle 1/3.
- G6 draws the hold by seed parity (even c1, odd straddle), so half the solves would use each hold (draft v1
  line 179). That makes a
  per-hold estimate matter for G6, but it cannot be had from these data (`INFERENCE`).

## 3. Rates and intervals (`INFERENCE`)

Exact two-sided 95 % Clopper-Pearson (CP) intervals are primary (`rubiknetic.g6.stats`). Jeffreys equal-tailed 95 %
intervals and the one-sided 95 % CP upper bound are given for comparison.

| Estimate | k/n | p | CP 95 % | Jeffreys 95 % | One-sided 95 % upper |
|---|---|---|---|---|---|
| PR2, any | 3/150 | 2.00 % | 0.41-5.73 % | 0.57-5.24 % | 5.09 % |
| PR2, tour-ending only | 1/150 | 0.67 % | 0.02-3.66 % | 0.07-3.07 % | — |
| Pooled, any | 9/266 | 3.38 % | 1.56-6.33 % | 1.69-6.08 % | 5.83 % |
| Pooled, tour-ending only | 5/266 | 1.88 % | 0.61-4.33 % | 0.72-4.07 % | — |
| D10, any | 6/116 | 5.17 % | 1.92-10.92 % | 2.19-10.35 % | 9.95 % (D48: 9.9 %) |
| D10, tour-ending only | 4/116 | 3.45 % | 0.95-8.59 % | 1.17-7.99 % | — |

Per kind (`INFERENCE`, CP 95 %):
- PR2: turn 2/32 = 6.3 % [0.8, 20.8]; A→B 1/42 = 2.4 % [0.06, 12.6]; B→A 0/41 [0, 8.6]; carry 0/29 [0, 11.9].
- Pooled: A→B 5/76 = 6.6 % [2.2, 14.7]; turn 2/56 = 3.6 % [0.4, 12.3]; carry 2/51 = 3.9 % [0.5, 13.5].
- Every per-kind interval spans an order of magnitude or more.

**Sensitivity estimators** (`INFERENCE`):
- **"Ops until the first failure":** each tour contributes its operations up to and including its first failure.
  This is the hazard that matters when a solve ends at its first failure.
  - PR2: 2/138 = 1.45 % [0.18, 5.14].
  - D10: 4/97 = 4.12 %.
  - Pooled: 6/235 = 2.55 %.
- **D10 with s28149 counted once:** 5/116 = 4.31 %; pooled 8/266 = 3.01 %.
- Under independence, k_any/n and the first-failure estimator estimate the same rate. They differ here by about 1.4×
  for PR2 because s28153 failed twice. With n this small the difference is noise-sized.

**Tour-level cross-check** (`INFERENCE`):
- PR2 passed 4/6 tours, CP [22.3, 95.7] %. D10 passed 2/6, CP [4.3, 77.7] %.
- At 2.0 % per op, a 28-op PR2 tour (mean planned ops including t0) passes with 56.8 % probability. That is
  consistent with 4/6.

**Pooling.**
- What a pooled estimate assumes:
  - D10 and PR2 share one per-op failure probability.
  - Operations are independent across tours and rounds.
  - The op mix and the conditions are comparable.
- The first assumption is doubtful. The executor changed between the rounds, and each change targeted a D10 failure:
  - A7d detector C2c (P-198), aimed at the three A7d stops.
  - Carry fixes P1/P2/P4 (D42, P-195), aimed at the carry loss.
  - Memory fixes F1/F2 (P-194).
  - The plan set also excludes rank 8 (P-188 G-1 c), the edge of the stand contact.
- The observed pattern fits those targets (0 A7d stops, 0/29 carry failures in PR2). It also shows a failure type
  D10 did not have: two turn limit excesses.
- Statistically, D10 is not distinguishable from PR2: one-sided Fisher p = 0.14 for "D10 rate > PR2 rate". The
  reason not to pool is the code change, not a test result.
- **This note therefore reports PR2-only as the estimate for the current executor, pooled as a pessimistic
  cross-check, and D10 as history.** Both are `INFERENCE` on 6 + 6 tours.

## 4. Projected solve success (`INFERENCE`)

**Model** (`ASSUMPTION`): S = (1 − p)^n with one uniform rate p and independent operations.
- n = 4.87 ops per move + 1 for t0 (D48 §3.3, from the D35 full-solve mix).
- 6 moves ≈ 30.2 ops; 10 moves ≈ 49.7 ops (stage S, L_s = 10; the S0 plans have 46-55 ops); full solve ≈ 98.4 ops.
- Interval ends: S evaluated at the CP interval ends of p (S is monotone in p).
- Additional assumptions, not checked: per-op rates and failure modes stay the same over tours 3.3× longer than any
  run so far, and G6 recolouring does not change the physics.

### 4.1 Any failure (the G6 solve criterion)

| Estimate | 6 moves (30 ops) | 10 moves (50 ops) | Full solve (98 ops) | p needed for 80 % (30 / 50 / 98 ops) | Improvement needed at 98 ops |
|---|---|---|---|---|---|
| PR2 2.00 % | 54.3 % [16.8, 88.2] | 36.6 % [5.3, 81.4] | **13.7 %** [0.3, 66.5] | 0.736 / 0.448 / 0.227 % | **8.8×** [1.8, 25.3] |
| Pooled 3.38 % | 35.3 % [13.9, 62.2] | 18.1 % [3.9, 45.8] | **3.4 %** [0.2, 21.3] | same | 14.9× [6.9, 27.9] |
| D10 5.17 % | 20.1 % [3.0, 55.6] | 7.1 % [0.3, 38.1] | **0.5 %** [0.0, 14.8] | same | 22.8× [8.5, 48.2] |

Improvement needed for 80 % at the shorter lengths:
- 6 moves: PR2 2.7× (interval 0.6-7.8×), pooled 4.6×.
- 10 moves: PR2 4.5× (0.9-12.8×), pooled 7.6×.
- For 10-move scrambles the optimistic end of the PR2 interval already reaches 80 %. For full solves it does not
  (1.8×).

How surprising the PR2 failures would be if solves really succeeded 80 % of the time: P(at least 3 failures in 150 |
p = p needed) is 10 % at the 6-move length, 3.1 % at 10 moves and 0.5 % for full solves.

### 4.2 Tour-ending failures only (not the G6 criterion; shown to locate the gap)

| Estimate | 6 moves | 10 moves | Full solve | Improvement needed at 98 ops |
|---|---|---|---|---|
| PR2 0.67 % | 81.7 % [32.4, 99.5] | 71.7 % [15.7, 99.2] | 51.8 % [2.6, 98.4] | 2.9× |
| Pooled 1.88 % | 56.4 % | 38.9 % | 15.5 % | 8.3× |
| D10 3.45 % | 34.6 % | 17.5 % | 3.2 % | 15.2× |

What this table shows (`INFERENCE`):
- In PR2, the two marginal turn limit excesses decide most of the distance to 80 %. Their sizes were core rotation
  2.155° and 2.195° against 2.0°, and drift 1.391° against 1.0°.
- At 2/32 per turn, the 20 turns of a full solve alone give (1 − 0.0625)^20 ≈ 27 % success.
- Whether these excesses are a systematic turn issue or rare tails is for the RCA. G6 counts them as failures under
  the G4 thresholds (draft v1 §5.1).

### 4.3 Per-skill product (sensitivity)

- Method: S = Π (1 − p_s)^(n_s) at the G6 mix (58.9 handoffs, 18.5 carries, 20 turns, 1 t0).
- Point values: PR2 13.5 %, pooled 3.1 %, D10 0.43 %.
- Seeded Jeffreys Monte Carlo (200,000 draws, seed 20261219), median and 95 % interval:
  - PR2: 4.1 % [0.10, 31.7].
  - Pooled: 1.6 % [0.08, 11.7].
  - D10: 0.09 % [0.0002, 4.2].
- The Monte Carlo is lower than the point value because the zero-failure kinds (B→A, carry in PR2) get non-zero
  posterior rates. Their exposures (29-41) bound them only at 9-12 %.

### 4.4 How many clean solves would show at least 80 %, and the chance of getting them

**The rule** (`INFERENCE`; one-sided exact 95 % lower bound ≥ 80 %):
- 14 of 14 clean (D48 §3.1), 21 of 22, or 28 of 30.
- These are fixed-N rules. Restarting the count after a failure would invalidate the bound.

**Probability of meeting the rule** (`INFERENCE`), as point, then [optimistic CP end, pessimistic CP end]:

| Estimate | Length | 14/14 | 21/22 | 28/30 |
|---|---|---|---|---|
| PR2 any | 6 moves | 1.9 × 10⁻⁴ [0.17, ≈ 0] | 2.9 × 10⁻⁵ [0.25, ≈ 0] | 3.7 × 10⁻⁶ [0.30, ≈ 0] |
| PR2 any | 10 moves | 7.9 × 10⁻⁷ [0.056, ≈ 0] | 1.0 × 10⁻⁸ [0.065, ≈ 0] | 1.1 × 10⁻¹⁰ [0.063, ≈ 0] |
| PR2 any | full solve | 8.2 × 10⁻¹³ [0.0033, ≈ 0] | 1.4 × 10⁻¹⁷ [0.0015, ≈ 0] | 2.2 × 10⁻²² [0.0006, ≈ 0] |
| Pooled any | full solve | 2.6 × 10⁻²¹ [4.0 × 10⁻¹⁰, ≈ 0] | ≈ 0 | ≈ 0 |
| PR2 tour-ending only | full solve | 1.0 × 10⁻⁴ [0.79, ≈ 0] | 1.1 × 10⁻⁵ [0.95, ≈ 0] | 1.1 × 10⁻⁶ [0.99, ≈ 0] |

What the table shows (`INFERENCE`):
- At the measured rates, no affordable N demonstrates 80 % full-solve success.
- Even at the most favourable end of the PR2 interval, 14 clean full solves in a row has about a 0.3 % chance.
- Direct demonstration becomes plausible only for short scrambles, and only if the true rate sits near the low end
  of the PR2 interval.

## 5. What this means for the G6 plan (facts and trade-offs; no decision)

**S1 pilot, Part 2: 3 stage-S solves of about 50 ops** (`S1_PILOT_PLAN.md` §6, `INFERENCE`). The plan quotes D10:
about 7.4 % per solve, P(at least one pass in 3) ≈ 21 %. Updated:

| Rate | S per solve | Expected passes in 3 | P(at least one pass) |
|---|---|---|---|
| PR2 | 36.6 % | 1.1 | 75 % |
| Pooled | 18.1 % | 0.54 | 45 % |
| D10 | 7.1 % | 0.21 | 20 % |

- The plan's "do not continue" trigger is a per-op rate clearly worse than D10's (above 3 × 5.17 % = 15.5 %). Both
  PR2 (2.0 %) and pooled (3.4 %) are far below it.
- None of the pilot's continue conditions depends on a pass, so this changes only the expectation, not the plan
  (`FACT`, plan §6).

**G-29, decided P-202 as b, m = 1: stage R runs only after at least one stage-S pass** (`INFERENCE`):

| Rate | P(at least one pass) in 10 stage-S solves | in 20 | Stage R, 30 solves: expected passes | P(at least one pass) |
|---|---|---|---|---|
| PR2 | 99.0 % | ≈ 100 % | 4.1 | 98.8 % |
| Pooled | 86.4 % | 98.1 % | 1.0 | 64.4 % |
| D10 | 52.3 % | 77.3 % | 0.16 | 14.9 % |

Trade-offs (facts and arithmetic only):
- **When the rule binds.** At PR2-like rates, m = 1 almost never stops stage R. It stops stage R mainly in a
  D10-like-or-worse world, which is the case it was designed for (brief §7.2).
- **What stage R would then show.** At PR2 rates stage R would be expected to give about 4 of 30 passes. The CP 95 %
  interval for 4/30 is 3.8-30.7 %. That is a measured rate far from 80 % but clearly above zero, and the
  "at least one verified solve" item would very likely be met.
- **If R is expected to be useful only above a minimum rate,** a larger m, or a per-op-rate condition, would bind
  more often. It would also need its own pre-registration and user decision. G-29 is decided and is not reopened
  here.
- **Machine time.** Each stage-R solve costs about 6.4-9.4 h wall at c = 1 (D48 §1.2). At PR2 rates, 30 solves buy
  about 4 passes. At pooled rates they buy about 1.

**The 80 % question.** An 80 % solve-success claim, at either scramble length, needs a per-op reliability gain of
about 2.7-9× at the PR2 rate before any G6 block can test it (§4.1). The largest single contributor in PR2 is the
turn limit excesses (§4.2). This is a G4 executor question, which the RCA is examining, not something more G6
machine time can show (`INFERENCE`, consistent with D48 §3.2 and S1 plan §6).

## 6. Limits (`ASSUMPTION` / caveats)

- **Interim.** PR2 is 6 of 10 tours, seen early (P-203). Tours 7-10 add about 110 operations. With no further
  failure PR2 would read about 3/260 = 1.2 %; each further failure adds about 0.4 percentage points. With such small
  k, one failure more or less changes the full-solve projection by about 1.5-2×.
- **Independence and a uniform rate** are `ASSUMPTION`s. Failures may cluster by tour, hold, edge or tour length.
  s28153 had two failures.
- **Extrapolation.** These projections stretch 23-33-op tours to 98-op solves. Effects that grow with tour length
  (for example drift or accumulated misalignment) are not represented.
- **The 4.87 ops-per-move mix** comes from planner statistics (D35), not from executed G6 plans.
- **Small-sample hold and per-kind rates** are reported for completeness only. They do not support a hold choice.
- **The PR2 failure mechanisms are not analysed here.** Whether the s28153 A2/I1 stop was a real grasp failure or a
  false alarm is for the RCA. The classification in §2.1 follows the G4 criteria as recorded.

## 7. Reproduction and provenance

```
# WSL, worktree root (one process, about 5 s, about 115 MB peak RSS)
PYTHONPATH=src OMP_NUM_THREADS=1 /home/fwdev/.venvs/rubiknetic/bin/python -B \
  experiments/D49_g6_offline/reliability_update.py \
  --pr2-dir /mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/run/results/PR2
```

- The script accepts only the tids s28151-s28156 for PR2 and refuses any `logs` folder.
- It reads `<tid>.json` only, never the `.trace.npz` / `.signals.npz` arrays.
- It hashes every input before and after the read and stops if a hash changed.
- SHA-256 of the six PR2 inputs (identical before and after; also identical to a hash taken separately before the
  run, `FACT`):

| File | SHA-256 |
|---|---|
| s28151.json | b082b6907efb577e41369891e4393e55af193eccdf59cb7ebe7e96275d076f31 |
| s28152.json | 3773cc13160f787acb3be3ea0d6533ffbd90624796ab2e96da81000d7247bd29 |
| s28153.json | 2ab4640877f4e59192ff5aa152fdb3367f18dc0297f7aa049021e4b3c1429e79 |
| s28154.json | 1d7ac362f3752679221170f8a4757e8145fa17f6f0c0aaf71575f09fcdf82b71 |
| s28155.json | 590b6623bf2be59a6b8cd55f04054fa36ce3b0b524e5e36b4a28bd2720ae4612 |
| s28156.json | 577f7ee34d79b2d03e34922e513e36796ae24e7fe399ca4be157594328deeb66 |

The D10 input hashes are in the result JSON (`meta.inputs_sha256`). The tests re-derive the D10 part from the
committed records and check the PR2 part for internal consistency from the committed JSON. They never read a
`pilot_r2` file.
