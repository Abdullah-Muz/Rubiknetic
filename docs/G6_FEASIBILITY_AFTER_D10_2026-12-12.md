# G6 feasibility and compute after the D10 pilot, 2026-12-12 (decision brief)

> **Overtaken (2026-12-31).** The numbers below come from the robot of round D10, which no longer exists: since then one-layer grips only, arm A aims, and the drop check is more patient. For today's estimates see `experiments/D69_g6_after_round4/G6_AFTER_ROUND4.md`, section 3. The text below is kept as it was.

**Status: `PROPOSAL`, not in force, not a decision.** Written 2026-12-12 against `main` `e522e44` (the D10 pilot
records and the D36 final report). No other file was changed. No simulation and no compile were run. The numbers below
come from committed records and JSON only. The arithmetic is in two scratch scripts outside the repository (§7).

**Purpose.** These are the first measured G4 executor numbers: per-skill failures, wall time, real-time factor (RTF)
and peak RSS. This brief uses them to update the G6 (full solve) reliability and compute picture in
`experiments/PHASE_6_G6_PLAN_DRAFT.md` (§4, §6-§7) and `docs/ROADMAP_DECISION_BRIEF_2026-12-10.md` (§1, #15, #19,
#37-#46). The goal is to let the user decide G6's scale and the G4 → G6 path while the D10 root-cause analysis
(`experiments/D40_pilot_rca/`, running, not read here) is under way.

**Labels:** `FACT` = a committed record, report or decision, with its source; `INFERENCE` = this brief's arithmetic or
reading; `ASSUMPTION` = taken as true for the estimate and not checked; `PROPOSAL` = for the user to decide. No number here
is a validated G6 result. D10 is an **UNSCORED smoke** pilot of 6 tours, and every rate taken from it has a wide
interval.

---

## 0. Summary (`INFERENCE` unless marked)

- **Reliability is the binding constraint for G6, not compute.**
  - A full solve with the current G4 allowed set is about **98 operations**: 58.9 handoffs, 18.5 carries, 20.0 turns
    and a t0. The source is D35's minus-rank-8 planner numbers on 80 G6 scrambles.
  - For 80 % solve success, a uniform per-operation failure rate must be **≤ 0.23 %**. For 50 % it must be ≤ 0.70 %.
  - D10 counted 6 operation failures in 116 operations, **5.2 %** (`FACT`, D31 ledger rows). That is about **23×**
    the 80 % budget.
- **Implied full-solve success** (independence `ASSUMPTION`):
  - all D10 failures counted: about **0.4 %**;
  - the three A7d stops removed (`ASSUMPTION`: false positives fixed by a detector change): about **7 %**;
  - additionally counting s28149 once, as its carry, and dropping the rank-8 carry that P-188 already excludes: about
    **37 %**;
  - pooled unscored data (post hoc): about **22 %** with all failures, about **36 %** without the A7d stops.
  - Every interval is wide. The 95 % intervals reach from about 0 to between 4 % and 66 % (§1.3).
- **Even with every A7d stop removed, the carry is a problem.** The carries alone (2/22 in D10) cap solve success at
  about 17 % (point estimate) and at about 62 % at their Wilson lower bound. If the rank-8 contact is also removed,
  the remaining carry failure is 1/19, and the cap is 37 % (point) or 84 % (bound).
- **Compute is smaller than the roadmap brief assumed.**
  - Measured RTF is 0.082-0.085 for a tour alone on a quiet host, and 0.055-0.058 when the host is busy (`FACT`, 6
    tours).
  - With the measured per-operation simulated times, a full solve is about 1,930 simulated s. That is **6.4 h of wall
    time alone on a quiet host, or 9.4 h on a busy one**. The D28 wall model (10.7 h) matches only the busy host and
    the two-in-parallel case.
  - N = 100 serial is therefore about **3.8-5.6 machine-weeks**, against the brief's 6-7.
- **Two new compute risks:**
  1. Peak RSS grows linearly with simulated time: 513 MB + 1.16 MB per simulated s, residual ≤ 7 MB (`FACT` fit on 6
     tours). Extrapolated, one solve would peak at about **2.7 GB**, against 1.14 GB for a six-move tour.
  2. The only parallel measurement (D28 3c, two tours at once, older commit) gave about **1.2× the throughput** of one
     tour alone, not 2×.
- **R-3 (#19).**
  - D36 shows `r3_flag = False` for A→B handoffs at 4/34 for two reasons. (i) The flag counts only failures screened
    *inside the residual's authority*: here 0 are inside, 3 are undetermined (the A7d stops) and 1 is outside
    (s28149). (ii) Even counting all 4 failures, the Wilson lower bound is 4.67 %, and R-3 requires more than 5 %.
  - R-3 is not a scored-only rule. Pooling only lowers the rate (4/176).
  - D10 triggers R-3's step 2, a trace-based RCA, which is already running. It does not trigger an RL comparison.

## 1. Per-operation reliability: needed vs observed

### 1.1 Operations per solve (`FACT` sources; `INFERENCE` arithmetic)

| Mix (t20 solutions, i.e. the solver's target-20 setting, 30 s; planner only) | Handoffs | Carries (planner "reorients") | Turns | Ops incl. t0 | D28 wall model h |
|---|---|---|---|---|---|
| D29/D30, P-184 (1) allowed set (with rank 8), dev / held-out | 49.85 / 50.70 | 20.5 / 20.2 | 20.0 / 20.0 | about 91 | 9.94 / 9.99 |
| **Current G4 set (P-188 G-1 c: rank 8 excluded), D35 `gate_cost.json`, dev / held-out** | **58.70 / 59.15** | **18.20 / 18.85** | **20.0 / 20.0** | **about 98.4** | 10.62 / 10.73 |

- Turns are derived from D35's modelled hours: (h·3600 − (handoffs + reorients)·375) / 470. They equal the t20 move
  count, about 20.0 (`INFERENCE`; it agrees with D30's 20.02 moves).
- A→B and B→A alternate in every handoff pair, so each is taken as half the handoffs: **29.5 A→B, 29.5 B→A**
  (`INFERENCE`). D10 executed 34 A→B and 30 B→A; it had more A→B because the stopped tours stopped at an A→B
  handoff.
- The rank-8 exclusion added about 8.7 handoffs and removed about 1.8 carries per solve (D35, `FACT`). It raised
  exposure to handoffs, the skill that failed most in D10.

### 1.2 What G6 needs (`INFERENCE`; independence is an `ASSUMPTION`, and G4 draft §11 item 9 warns it may not hold)

Solve success is S = Π (1 − p_skill)^(n_skill). With one uniform per-operation rate over 98.4 operations:

| Target solve success S | Uniform per-op failure p ≤ | If only handoffs failed: p_handoff ≤ | Operations with 0 failures needed to show that p at 95 % |
|---|---|---|---|
| 90 % | 0.107 % | 0.179 % | 2,799 |
| **80 %** (G6 §4's "useful") | **0.226 %** | 0.378 % | **1,322** (about 13 solves' worth, or about 45 G4 tours) |
| 50 % | 0.702 % | 1.169 % | 426 |
| 20 % | 1.622 % | 2.694 % | 184 |

- **G4 cannot certify this.** A clean scored G4 (0 failures in 20 tours) bounds the per-tour failure rate at 13.9 %.
  At about 29.5 operations per six-move tour with the current set, that is a per-op bound of about 0.51 %, or **solve
  success ≥ about 61 %** at the 95 % level (`INFERENCE`; independence and an operation-mix scaling of 3.34 are
  `ASSUMPTION`s).
- So a clean G4 pass would make G6 plausible, but it would not show the 0.23 % that 80 % solve success needs. As G6
  §4 already says, the G6 block itself is the reliability test.

### 1.3 What D10 shows: implied full-solve success per case

Per-skill counts are `FACT` (D36 §f and the D31 ledger JSON `d10_pilot_final_d31_ledger.json`). Cases B, C, E and F
are sensitivity cases. **None is a finding.**

The D10 failure events (`FACT`, D36 §a/§f):
- **s28147, s28148, s28150:** A7d "drop suspected" safe stops at A→B handoffs, at k = 13, 7 and 5. The window mean
  force was 0.064, −0.648 and −0.617 N against the 0.11 N threshold.
- **s28149:** the cube was lost in carry 3 (13,445 unsupported steps, arm-arm contact). Then A→B handoff k = 9 failed
  with "A2/I1 failed", after one retry.
- **s28147, carry 2:** a robot-stand contact on the rank-8 edge, which P-188 G-1 c now excludes. The tour went on and
  later stopped at its A7d event.

The ledger counts s28149 in both the handoff row and the carry row. Case A therefore counts one physical event twice,
which makes it slightly pessimistic.

| Case | A→B | B→A | Carry | Turn | t0 | Point S | Jeffreys 95 % interval (Monte Carlo) | Upper limit from the failing skills alone (their Wilson lower bounds) |
|---|---|---|---|---|---|---|---|---|
| **A. D10, all failures (ledger as reported)** | 4/34 | 0/30 | 2/22 | 0/24 | 0/6 | **0.43 %** | 0.00 – 4.2 % | 15 % |
| **B. as A, three A7d stops removed** (`ASSUMPTION`: false positives, fixed by a detector change; denominators kept) | 1/34 | 0/30 | 2/22 | 0/24 | 0/6 | **7.1 %** | 0.01 – 22 % | 53 % |
| C. as B, s28149 counted once (as the carry), and the 3 rank-8 carries and their contact removed (P-188 G-1 c) (`ASSUMPTION`) | 0/34 | 0/30 | 1/19 | 0/24 | 0/6 | 37 % | 0.1 – 52 % | 84 % |
| D. pooled unscored (D26 pilot + D26 dev + D28 dev + D10), all failures. **Post hoc, not pre-registered** | 4/176 | 0/172 | 2/45 | 0/75 | 0/74 | 22 % | 2.1 – 44 % | 61 % |
| E. as D, A7d stops removed (`ASSUMPTION`) | 1/176 | 0/172 | 2/45 | 0/75 | 0/74 | 36 % | 3.8 – 63 % | 77 % |
| F. as E, turns and t0 from POOLED_ALL (adds the G2 scored turns, 0/435 and 0/194) | 1/176 | 0/172 | 2/45 | 0/435 | 0/194 | 36 % | 4.5 – 66 % | 77 % |

Reading (`INFERENCE`):
- **Per-skill factors** for case A: A→B contributes 0.025 and carries 0.171. The zero-failure skills contribute 1 at
  the point estimate. In the Jeffreys intervals, however, they carry most of the width: 0/24 turns allows up to 13.8 %
  per turn (Wilson upper bound).
- **D10 bounds S from above, not from below.** The failing skills alone limit S to at most 15 % (A), 53 % (B) or 84 %
  (C) at their Wilson lower bounds. Nothing in D10 bounds S away from 0.
- **Tour-level cross-check.**
  - 4 of 6 D10 tours failed: per-tour success 33 %, Wilson interval 10-70 %.
  - Scaled by operations (98.4 / about 26 operations per D10 plan), that gives S ≈ 1.6-2.5 %. This is consistent with
    cases A-B.
- **Distance to the 80 % budget** (per-op failure, all operations pooled):

  | Case | Per-op failure | Multiple of the 0.226 % budget |
  |---|---|---|
  | A | 6/116 = 5.2 % | about 23× |
  | B | 3/116 = 2.6 % | about 11× |
  | C | 1/113 = 0.9 % | about 4× |
  | D | 6/542 = 1.1 % | about 5× |
  | E | 3/542 = 0.55 % | about 2.4× |

- **Per skill**, against a uniform 0.226 %:
  - D10 A→B, 11.8 %: about 52×.
  - D10 carry, 9.1 %: about 40×.
  - Pooled A→B, 2.3 %: about 10×.
  - Pooled carry, 4.4 %: about 20×.
  - Turns and B→A have no failures, but only enough data to bound them at ≤ 0.9 % (pooled-all turns) to ≤ 13.8 %
    (D10 turns).

**Plain statement (`INFERENCE`).**
- For G6 to be meaningful, meaning S of roughly 50-80 %, every G4 skill must fail at about 0.2-0.7 % per operation or
  less.
- Handoffs and carries carry about 78 % of the operations, so they dominate the budget.
- D10, taken at face value, is one to two orders of magnitude away.
- If the A7d stops prove to be false positives and are fixed, D10 is still about one order of magnitude away (case B).
  Most of the remaining gap is the carry.
- Only the optimistic case C, or the pooled case E, comes within a factor of 2-4. Both rest on `ASSUMPTION`s that the
  RCA has to confirm.

## 2. Compute

### 2.1 Measured (`FACT`: D10 records, D36 §c, WSL `nproc` / `lscpu` / `free`, read 2026-12-12)

| Quantity | Value |
|---|---|
| Machine | AMD Ryzen 7 250 (8 cores, 2 threads per core, 16 logical CPUs), 14 GB RAM and 4 GB swap visible to WSL, shared with another project |
| Free memory at tour start (6 tours) | 13.5 GB (4 tours), 9.86, 6.86 GB. Run starts: 9.87, 6.88 GB |
| Peak RSS per tour | 683, 777, 869, 1069, 1095, 1138 MB, for 149-544 simulated s |
| RSS vs simulated time | **513 MB + 1.161 MB per simulated s**, max residual 7 MB (6 points; linear fit, `INFERENCE`) |
| RTF, host quiet (load about 1.0 at start; s28147-s28150) | 0.0836, 0.0824, 0.0839, 0.0854 (median 0.0837): about 12 wall s per simulated s |
| RTF, host busy (load 2.6 and 9.3 at start; s28145, s28146) | 0.0550, 0.0583: about 17-18 wall s per simulated s |
| RTF, two tours at once (D28 3c, 28128/28129, older commit `19abe86`) | about 0.051 per tour: 8,097 / 8,044 wall s for about 410 / 395 simulated s (phase sums 402.6 / 387.6 s plus the about 7 s unphased gap seen in D10; the gap is an `ASSUMPTION`) |
| Simulated s per operation (D10 phase sums; includes the partial failed operations) | A→B 14.9 (n 34), B→A 25.4 (30), carry 9.0 (22), turn 28.0 (24), fixed per tour about 12.4 |
| Compile (FRP 10.4) | 6 six-move plans in 1,598 s on 3 workers |

### 2.2 Per solve (`INFERENCE`; it assumes that per-operation simulated time and RTF stay constant over a tour 3.5× longer than any measured; `ASSUMPTION`)

- **Simulated time per solve:** 29.5 × 14.9 + 29.5 × 25.4 + 18.5 × 9.0 + 20.0 × 28.0 + 12 ≈ **1,930 s**.
  - Check: the same per-operation means reproduce the two complete D10 tours within −4 % / +6 %.
- **Wall time per solve:**

  | Condition | Wall time | Note |
  |---|---|---|
  | Alone on a quiet host | **6.4 h** | |
  | Alone on a busy host | **9.4 h** | |
  | Two at once (3c RTF) | **10.6 h** per tour | **5.3 h** per solve effective |

- The D28 wall model's 10.7 h is close to the busy and two-at-once cases. It overstates a tour alone on a quiet host
  by about 1.7×.
- **Peak RSS per solve:** 513 + 1.161 × 1,930 ≈ **2.75 GB**. This extrapolates 3.5× beyond the measured range.
  - The cause of the growth is not known. The trace array is only about 22 MB per 500 simulated s. The rest is
    unexplained.
  - If P-186 (2)'s rule a carried over to G6 with P = 2.69 GB, the free-memory threshold would be max(2.0, 1.5 P
    rounded up to 0.5 GB) = **4.5 GB**.
- **Compile per solve plan:** about 4.4 min per six-move plan on 3 workers × 3.3-3.8 ≈ **15-17 min** on 3 workers,
  if compile time is linear in operations. This is not measured for full solves; G6 S1 measures it.
- **Failed attempts are cheaper.** An attempt ends at its first failure. With a uniform hazard, the expected fraction
  of a solve executed is 0.36 (S = 7 %), 0.52 (S = 22 %), 0.63 (S = 37 %) or 0.72 (S = 50 %).

### 2.3 Concurrency on this machine (`INFERENCE`)

Memory needed = c × P + 2.0 GB floor. Add 2.5 GB if the rule-a threshold of 4.5 GB is applied at each start.

| c | Six-move tour (P = 1.11 GB, measured) | Full solve (P ≈ 2.7 GB, extrapolated) | Fits at the observed free memory (6.86 / 9.86 / 13.5 GB), solves | Throughput vs c = 1 quiet |
|---|---|---|---|---|
| 1 | 3.1 GB | 4.7 GB (7.2 with 4.5 GB) | yes / yes / yes (with 4.5 GB: wait / yes / yes) | 1.0× |
| 2 | 4.2 GB | 7.4 GB (9.9) | no / yes / yes | **about 1.2×**: one pair, older commit, unknown host load |
| 3 | 5.3 GB | 10.1 GB (12.6) | no / no / yes | not measured |

- **CPU count does not limit c ≤ 3.** The measured slowdowns do: about 1.45× when the other project is busy, and
  0.084 → 0.051 per tour with two tours running. They point to shared limits (power or thermal envelope of a mobile
  part, memory bandwidth, SMT). The cause is not determined.
- **Concurrency 2 buys about 20 %, not 50 %, on the one measurement available.** It also needs the other project to
  leave 7.4 GB or more free.
- P-187 #15 a set scored G4 concurrency to 1 and left G6 open. On present evidence 1 remains the planning value. A
  short throughput probe would settle c = 2 or 3 (§5, D-3).

### 2.4 S5 block tour time

Every attempt is assumed to run to completion, an upper bound. Excluded: compile (about 0.25-0.3 h per solve on 3
workers), resumes, the S1-S4 pilots, G5 rendering (unmeasured) and idle time.

| N | c = 1, quiet (6.4 h) | c = 1, busy (9.4 h) | c = 2 (5.3 h effective) | c = 3 | Roadmap brief §1 (D28 model) |
|---|---|---|---|---|---|
| 30 | 192 h = **1.1 weeks** | 283 h = 1.7 weeks | 159 h = 0.9 weeks | not estimable | about 13-14 days |
| 50 | 320 h = 1.9 weeks | 472 h = 2.8 weeks | 264 h = 1.6 weeks | not estimable | – |
| 100 | 639 h = **3.8 weeks** | 944 h = **5.6 weeks** | 528 h = 3.1 weeks | not estimable | 6-7 weeks |

- A week here is 168 machine-hours.
- At the solve success of cases B-E, failed attempts end early: multiply by about 0.4-0.7. The block then costs less,
  but it mostly reports failures.

## 3. Sample size: N vs the lower confidence bound on solve success (`INFERENCE`)

G6 §7 and roadmap #41 phrase the G6 result as k/N with an exact interval. The table gives the one-sided 95 %
Clopper-Pearson lower bound on S when the observed count equals its expectation (k = round(S·N)).

| N | S = 0.1 | 0.2 | 0.3 | 0.4 | 0.5 | 0.7 | 0.8 | 0.9 | 1.0 (0 failures) | Machine weeks at c = 1 (quiet / busy) |
|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.5 % | 3.7 % | 8.7 % | 15 % | 22 % | 39 % | 49 % | 61 % | 74 % | 0.4 / 0.6 |
| 20 | 1.8 % | 7.1 % | 14 % | 22 % | 30 % | 49 % | 60 % | 72 % | 86 % | 0.8 / 1.1 |
| 30 | 2.8 % | 9.1 % | 17 % | 25 % | 34 % | 54 % | 64 % | 76 % | 90 % | 1.1 / 1.7 |
| 50 | 4.0 % | 11 % | 20 % | 28 % | 38 % | 58 % | 68 % | 80 % | 94 % | 1.9 / 2.8 |
| 100 | 5.5 % | 14 % | 23 % | 32 % | 41 % | 62 % | 72 % | 84 % | 97 % | 3.8 / 5.6 |

Probability that the 95 % lower bound clears a threshold L (binomial power):

| L | True S | N = 10 | 20 | 30 | 50 | 100 |
|---|---|---|---|---|---|---|
| 0.3 | 0.5 | 0.38 | 0.59 | 0.71 | 0.90 | 0.99 |
| 0.3 | 0.7 | 0.85 | 0.98 | 1.00 | 1.00 | 1.00 |
| 0.5 | 0.7 | 0.15 | 0.42 | 0.73 | 0.86 | 0.99 |
| 0.5 | 0.8 | 0.38 | 0.80 | 0.97 | 1.00 | 1.00 |

Reading:
- **At the reliability D10 implies (S of about 0.4-7 %), no N ≤ 100 shows more than "low".** The bound stays below
  6 %.
  - The first demonstration alone (G6 item 4, stage S3) would need about 14 attempts on average at S = 7 %, which is
    about 32-47 machine-hours.
  - Reaching a 90 % chance of at least one success would need 32 attempts.
  - At S = 0.4 % it would need about 230 attempts on average.
- **At S ≈ 35 % (cases C/E), N = 30 gives a lower bound of about 17-25 %, and N = 100 gives about 23-32 %.** The
  extra 70 solves cost 2.7-3.9 machine-weeks and gain about 6-7 points of bound.
- **At S ≈ 80 %**, N = 20 → 60 %, N = 30 → 64 %, N = 100 → 72 %. The returns diminish quickly after N ≈ 30.
- **A pre-set pass threshold such as "lower bound ≥ 50 %"** would pass with ≥ 80 % power only if S ≥ 0.8 (N ≥ 20) or
  S ≈ 0.7 (N ≥ 50). On D10's evidence that is not plausible yet. This supports #41 a (k/N with an interval, no
  minimum rate) over a threshold.

## 4. R-3 / RL placement (#19)

**What R-3 requires** (`FACT`, P-168 R-3). The steps are:
1. Classical control first, on the natural task distribution.
2. A trace-based RCA of each failure cluster.
3. The named classical remedy next.
4. A skill qualifies for RL only if, "under the best classical controller", its failure rate stays ≥ 10 % with a
   Wilson lower bound > 5 %, and the failures are inside the residual's authority (CMA-ES oracle design).
5. If no skill qualifies "when the classical G4 pilots end", RL is reported neutral for v1, and the user decides
   between MS (c) and G5 recovery.

**Why D36 shows `r3_flag = False` for A→B at 4/34 = 11.8 %** (`FACT`: `experiments/D31_rl_qualification/ledger.py`
`r3_screen` and `tally`, and the D10 ledger JSON):
1. **Scope (main reason).**
   - `r3_flag` is the screen applied to failures classified *inside* the residual's authority only. The residual is
     arm B's setpoints: ±3 mm, ±2°, J7 ±1.5° (D31 README §2).
   - The D10 A→B row has k_inside = 0, k_undetermined = 3 (the three A7d stops: "not completed: A7d drop suspected",
     whose cause is not determined from the record) and k_outside = 1 (s28149, a consequence of the cube loss in the
     carry).
   - The "inside" category is itself a screening `PROPOSAL`, not the oracle (D31 `meta.r3`).
2. **The lower-bound condition fails even with all failures.** `r3_all_failures` for the D10 A→B row: rate 0.118 ≥
   0.10 (true), Wilson lower bound **0.0467**, which is not > 0.05 (false), so the screen does not pass. One more
   failure in the same n would pass it.
3. **Not pooling, not a scored-only rule.**
   - The ledger reads unscored sources by design (D31 §1). Nothing in R-3 restricts it to scored data.
   - Pooling makes the rate smaller, not larger: A→B 4/176 = 2.3 %, all handoffs 4/348.
   - The carry, 2/22 = 9.1 %, is below 10 % and both of its failures are "outside".

**What D10 triggers (`INFERENCE`; nothing is decided here).**
- It triggers R-3 step 2, the trace RCA of the failure clusters. That is already running in D40, and P-187 N-R3-2 A's
  carry RCA trigger also tripped for s28149 carry 3.
- It does **not** trigger an RL comparison:
  - no failure is classified inside the authority;
  - the all-failure screen also fails;
  - R-3 asks for the rate "under the best classical controller", i.e. after the classical remedy (B4).
- If the A7d stops prove to be detector false positives, the classical remedy is a detector change. That is outside
  the residual's action space altogether.
- If they prove to be mechanical drops inside the authority, the A→B rate would need re-measuring under the remedied
  classical controller. D31's sample-size block: about 42 handoffs to qualify if the true rate were 12 %
  (expected-count design), or 222 for 80 % power.
- **Timing:**
  - R-3's neutral ruling is due "when the classical G4 pilots end". Roadmap #19 read that as after D10.
  - If the RCA leads to a code change and a pilot re-run, the classical pilots have not ended. The ruling then moves
    to after that re-pilot.
  - Recording which reading applies is the user's call (§5, D-6).

## 5. Decisions for the user (`PROPOSAL`)

### Answerable now

| # | Question | Options | Recommendation | What would change it |
|---|---|---|---|---|
| D-1 | **G6 result shape** (roadmap #41, unchanged question; new evidence) | a) ≥ 1 verified solve, plus k/N with an exact 95 % interval and failure taxonomy, no minimum rate; b) 0 failures in N; c) a pre-set lower bound (e.g. ≥ 50 %) | **a**. On D10's evidence S is likely below 40 %, so (b) and (c) would almost surely fail at any affordable N (§3) | Scored G4 and S2/S3 showing per-op failure ≤ about 0.3 % (S ≳ 0.75): then (c) with L = 0.5 becomes testable at N ≈ 30 |
| D-2 | **Fix the G6 budget now and set N later?** (replaces #40's "N = 20 now") | a) cap S5 tour time now (e.g. 2 machine-weeks), with N set at the G6 pre-registration from S3 and pilot evidence; b) N = 20 now; c) N = 30 now; d) N = 100 now | **a**, with **N = 30 as the planning value**. That is 1.1-1.7 machine-weeks at c = 1 and is affordable (§2.4). Beyond 30 the bound improves slowly (§3) | If S3/S2 show S < about 0.2, N hardly matters (bound < 10 %). Then reconsider running S5 at all vs more reliability work. If S ≳ 0.7, N = 50 buys a usable bound for about 0.8-1.1 more weeks |
| D-3 | **G6 concurrency** (P-187 #15 a left it open for G6) | a) plan at c = 1; run a short throughput probe (2 vs 1 identical unscored tours on used seeds, RSS and RTF logged) before the G6 pre-registration; b) c = 2 now; c) c = 3 now | **a**. The only measurement shows about 1.2× at c = 2. A solve may need about 2.7 GB per tour, and the other project's use varies (6.86-13.5 GB free) | The probe showing ≥ 1.6× at c = 2 with free memory ≥ 2P + 2 GB held through a run |
| D-4 | **RSS growth before any full solve** | a) find the source of the 1.16 MB per simulated s growth offline (code reading and a memory profile on a short development run) before S3, and record whether a fix touches G4-frozen paths; b) accept it and size the threshold from S2/S3; c) ignore it | **a** if it can run when the machine is free; otherwise **b**. A 2.7 GB tour with a 4.5 GB threshold halves the usable concurrency | S2 (partial solve) showing that RSS growth flattens beyond about 550 simulated s |
| D-5 | **G6 S1 (compile 5-10 solve plans) before the G4 RCA ends?** | a) yes, offline compile only, when free memory allows, no MuJoCo stepping; b) wait | **a**. It measures compile time and compile failure at solve length, the last unmeasured budget input. It does not depend on the RCA | The RCA leading to a compiler or allowed-set change (then S1 is redone) |

### Answerable after the G4 RCA (D40) or the scored G4 run

| # | Question | Options | Recommendation | Depends on |
|---|---|---|---|---|
| D-6 | **R-3 timing and RL placement (#19)** | a) R-3 keeps running; D10 is not the end of the classical pilots if the RCA leads to a code change and re-pilot; ruling after that; b) rule "RL neutral for v1" now on D10; c) start an RL comparison for A→B handoffs | **a**. D10 qualifies nothing (§4). A detector false positive is a classical remedy | RCA outcome: an A7d mechanical drop inside the authority, recurring at ≥ 10 % (LB > 5 %) under the remedied controller, would move this towards (c) |
| D-7 | **Gate S5 on a reliability check** | a) S5 only after S3 succeeds and an unscored multi-solve pilot (e.g. 3-5 solves) shows S compatible with the D-2 budget; b) S5 straight after S3/S4 | **a**. At case-B reliability, S5 would mostly record failures (§3) | Case-C-like RCA results (A7d fixed, carry ≤ about 1 %) |
| D-8 | **Solution choice objective (#38)** | a) minimise modelled hours (D29/D30 option A/B, as now); b) minimise expected failure: weight handoffs, carries and turns by their measured failure rates; c) hours, with a carry or handoff cap | Decide after the RCA. If the carry rate stays ≥ 2-4 % while handoffs fall below 1 %, **b** can change which solutions are chosen. Rank-8's removal already traded 1.8 carries for 8.7 handoffs | Per-skill rates from the remedied controller |
| D-9 | **Edge set for G6 (#44)** | a) the G4 set unchanged; b) validate D30's top 1-3 edges (about −1.7 h and fewer handoffs per solve) after G4 sign-off; c) a replacement for rank 8 with stand margin | **a** until G4 is signed. Reconsider **b** if handoffs stay the dominant failure, because fewer handoffs means fewer exposures | Scored G4 and RCA. Each new edge needs G4-type validation |
| D-10 | **Retry/replan budget per solve (#43)** | a) scale from G4 (3 × 58.9 / 17.3 ≈ 10) and set from S2/S3; b) keep 3 | **a**. It now scales with about 59 handoffs (not 55) under the rank-8 exclusion | S2/S3 retry counts. Retries help only if the A2/I1 path, not A7d, catches the failures |

## 6. Limits of this brief

- **D10 is 6 unscored tours.** Every per-skill rate has a wide interval, and the full-solve figures multiply up to
  about 30 of them. The independence `ASSUMPTION` probably flatters or penalises unpredictably: failures may cluster
  by edge, hold or tour stage.
- **Cases B, C, E and F** anticipate the RCA. They are `ASSUMPTION`s, not results. The D40 folder was not read.
- **RTF, per-operation time and RSS** are extrapolated from 149-544 simulated s to about 1,930 s. The two-at-once
  RTF comes from a different commit and an unknown host load. "Quiet" and "busy" are read from the 1-minute load at
  tour start only.
- **G5 camera checks** (false alarms compound over about 100 checks per solve, G6 §4) and their render cost are not
  included.
- **The solve operation mix** is planner-only (D35/D30, 80 scrambles, t20). Compile failures at solve length are
  unmeasured (S1).

## 7. Reproduction

The scratch scripts are outside the repository and read-only on repository files. Run them with WSL
`/home/fwdev/.venvs/rubiknetic/bin/python -B`, `OMP_NUM_THREADS=1`; each takes a few seconds and under 200 MB:
- `C:\Users\abdul\AppData\Local\Temp\claude\s\680424942973\scratchpad\agentG6\g6calc.py` computes the per-operation
  simulated times, the solve mix from D35 `gate_cost.json`, the RTF and RSS fits, the memory table, the six
  reliability cases (seeded Jeffreys Monte Carlo, 400,000 draws, seed 12345), the required per-op rates, the G4 → solve
  bound and the sample-size tables.
- `C:\Users\abdul\AppData\Local\Temp\claude\s\680424942973\scratchpad\agentG6\g6calc2.py` computes the attempt-length
  fractions, the attempts to a first success, and the Clopper-Pearson table.

Inputs:
- `experiments/E9_scored_g4/pilot_d10/run/results/D10/*.json` and `*.npz` (shapes only);
- `experiments/D36_pilot_report/results/d10_pilot_final.{md,json}` and `d10_pilot_final_d31_ledger.json`;
- `experiments/D35_stand_gate/results/gate_cost.json`;
- `experiments/D28_g4_planner/seq_dev/c3/tour_2812{8,9}_*.json`.

If the user wants these numbers kept, the scripts can be committed as an experiment folder.
