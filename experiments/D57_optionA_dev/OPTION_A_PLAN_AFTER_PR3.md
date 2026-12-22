# D57 option A: ranked development plan for after PR3 (PROPOSAL; records only; nothing run in MuJoCo)

Written 2026-12-22 on branch `g4-optionA-dev`, while round 3 (PR3, c1 only) was compiling. Development seeds only
(P-208 (3)). Nothing here is in force, chosen or run. No D51 replay output exists yet: the order of candidates stays
the one `decide.py` gives from the replay outcomes (`DECISION_TABLE.md` §3.3, revision 1). This file does not change
the decision table, its pass lines or D51's pre-stated readings. It adds what the committed records say about each
candidate, and the machine time of each step.

Labels: `FACT` (read or computed from committed records), `INFERENCE`, `ASSUMPTION`, `PROPOSAL`.

**Source of every number:** `opta_evidence.py` (records only; `--replan` runs the D28 planner with MuJoCo imports
blocked), output `results/opta_evidence_2026-12-22.json`, tests `test_d57_opta_evidence.py`. Inputs, all read only:
- D51 tables of all 10 PR2 and 6 D10 tours (`experiments/D51_pr2_rca_t10/tables/`, `baeb035e`; same blobs on
  `g4-pr2-rca`);
- the PR2 and D10 record JSONs in the main tree (`pilot_r2/run/results/PR2/`, `pilot_d10/run/results/D10/`; not
  written);
- the 20 committed compiled plans: `pilot_r2` 12 (s28151-s28162, of which s28161/s28162 were not run), `pilot_d10` 6,
  `dev` 2 (draws 178000, 178046);
- timing: the records' `wall_s`, `sim_time_s` and `stages`, the D46 records (P-194 workload), and
  `compile_pilot_r2_k8x568.json`.

Command (WSL, about 11 s, 50 MB):
```bash
cd /mnt/c/dev/Rubiknetic_wt_optA/experiments/D57_optionA_dev && OMP_NUM_THREADS=1 PYTHONPATH=/mnt/c/dev/Rubiknetic_wt_optA/src \
  /home/fwdev/.venvs/rubiknetic/bin/python -B opta_evidence.py --replan --out results/opta_evidence_2026-12-22.json
```

## 1. Events

`FACT`. Failure events:
- PR2: three straddle tours failed. s28151 t18 (+y half turn, 2.195°), s28153 t2 (+x prime, 2.155°) and its k7 A2 stop
  (56.255 mm, band top 56.18), s28157 t8 (+x half, 2.263°). c1 tours: 5 of 5 passed.
- D10: four stops (s28147 k13, s28148 k7, s28150 k5: "A7d: drop suspected"; s28149 k9: "A2/I1 failed").
  - P-193 records the causes as A7d false positives in the E_z release and a cube lost in a carry through a
    2π joint-3 wrap.
  - They were fixed by C2c (P-198; D46 re-ran s28148 to k8 with no stop) and by P1/P2/P4 (P-195).
  - **No option-A candidate targets any D10 stop.** They are not considered further here.

Near events: the 8 other turns with core rotation ≥ 1.5° (75 % of the 2.0° limit) in PR2 and D10. There are 11 such
turns in 80 executed turns.

## 2. What each candidate would have had to change, per turn event

Axes as D51: x; y = A's pad normal; z = A's approach axis, which is the turned face's axis. `r0` is the pre-turn
residual in A's grip (`turn_pose.csv`, TA end).

"Along / across" (`INFERENCE`, the X3 reading): the turn's core rotation is split into a part along "back to square"
(−r0) and a part across it. Perfect pre-turn squaring removes at most the along part. The across part is a floor
unless the turn itself changes.

"B carried" (`INFERENCE`, magnitudes only: the grasp labels give world axes, signs not resolved): B's |residual| at the
end of its own close at receive N−1, about the world axis that becomes A's y (or z) at receive N. It also gives which
B axis that was. A B cage (A1 `sides=B`) can square B's x and z, never B's y.

| Event | Hold | Class | Core ° | r0 x / y / z ° | Along / across ° | B carried about A's y | B carried about A's z | A4 must remove (y, z) to A4-1 | A4 x_only in scope | misBA_z at N−1 ° (A2) | A5 edge |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **PR2 s28157 t8 L2** | straddle | +x half | **2.263** | +0.35 / +1.01 / −0.01 | 2.19 / 0.57 | B x 0.97 | B z 1.61 | 0.51, 0 | yes | 1.58 | x2 |
| **PR2 s28151 t18 D2** | straddle | +y half | **2.195** | −0.07 / −0.29 / +1.55 | 1.55 / 1.55 | B x 0.30 | **B y 1.43** | 0, 1.05 | no | 1.58 | y2 |
| **PR2 s28153 t2 R'** | straddle | +x prime | **2.155** | +0.31 / −1.35 / +0.26 | 1.87 / 1.07 | **B x 0.22** | B y 0.69 | 0.85, 0 | yes | 1.61 | none (q = 3) |
| D10 s28145 t12 U2 | c1 | −y half | 1.817 | +0.14 / −0.84 / −1.07 | 1.22 / 1.35 | B x 0.43 | B y 1.28 | 0.34, 0.57 | no | 1.17 | ym2 |
| PR2 s28157 t14 L2 | straddle | −y half | 1.737 | −0.75 / −0.89 / +0.60 | 1.38 / 1.06 | B x 0.14 | B y 1.03 | 0.39, 0.10 | no | 1.84 | ym2 |
| PR2 s28155 t8 U2 | straddle | +y half | 1.674 | +0.99 / −0.06 / −0.12 | 0.89 / 1.42 | B x 0.75 | B y 0.37 | 0, 0 | no | 1.49 | y2 |
| PR2 s28159 t16 F2 | straddle | +x half | 1.599 | +0.44 / +0.60 / +0.11 | 1.57 / 0.30 | B x 0.55 | B z 0.47 | 0.10, 0 | yes | 0.75 | x2 |
| PR2 s28160 t8 R2 | c1 | +x half | 1.563 | +0.53 / +0.40 / +0.20 | 1.52 / 0.37 | B x 0.66 | B z 0.15 | 0, 0 | yes | 0.66 | x2 |
| PR2 s28151 t10 R' | straddle | +x prime | 1.560 | +0.52 / −1.23 / +0.68 | 1.18 / 1.03 | B x 0.00 | B y 0.51 | 0.73, 0.18 | yes | 0.96 | none |
| PR2 s28156 t10 R' | c1 | +x prime | 1.520 | +0.33 / −1.17 / −0.66 | 1.02 / 1.12 | B x 0.27 | B y 0.69 | 0.67, 0.16 | yes | 1.03 | none |
| D10 s28146 t16 F2 | straddle | +y half | 1.519 | −0.14 / +0.46 / −1.27 | 0.79 / 1.30 | B x 0.53 | B y 1.71 | 0, 0.77 | no | 0.63 | y2 |

In every event, receive N−1 was a B receive and receive N was an orthogonal A receive.

What this says per candidate (`INFERENCE` unless marked):

- **A4, pre-turn squaring.**
  - It is the only candidate that reaches the pad-normal offsets of the +x prime class: t2 and the two near R' turns.
  - Those offsets were not carried by B: 0.00-0.27° about that axis, against 1.17-1.35° in A before the turn. They
    appeared at or after A's receive, where neither cage can square A's pad normal.
  - Needed: y down by 0.67-0.85°. The across floor is 1.03-1.12°, below A4-2's 1.3° pass line.
  - On the +x half turns (t8, two near) the floor is 0.30-0.57°. A4 `x_only` covers 6 of the 11 events.
  - On ±y half turns (`scope=all`; five events) the floor is 1.06-1.55°, and four of the five are ≥ 1.30°. So A4-2 is
    expected to read BETWEEN or FAIL on squared ±y half turns. Squaring does not reach the across part (D51 cause 5).
- **A1, cage receive.**
  - `sides=A` at k18 squares t18's +1.55° face-axis offset. B carried it about B's own pad normal (1.43°), so a B cage
    cannot. The across part, 1.55°, remains.
  - `sides=B` at k7 squares the offset that t8 inherited (B carried 0.97° about B's x, which became A's pad normal;
    A had 1.01°).
  - A1 does nothing for the +x prime class (above).
  - It is the main lever on K7 (§3).
- **A5, half-turn edge exclusion.**
  - It removes t18 (`y2`) and t8 (`x2`) outright, and 6 of the 8 near events (`all2`).
  - It never removes t2 or K7. Alone it cannot make s28153 pass, so it cannot pass a straddle pilot on its own
    (D51 OPTION_DESIGNS A5, confirmed).
  - It is the only prepared lever for the ±y across part. Costs are in §4.
- **A2, roll match.** It removes misBA_z, which was 0.63-1.84° at the receives before these turns. It is not a
  pre-turn lever: the turn events' offsets are cube-in-A offsets. K7 only (§3).
- **A3p, orthogonal receives.** Every receive N here was already orthogonal, so A3p changes nothing at these events.
  Its records-only coverage is in §4.

## 3. K7 (s28153 k7) and the straddle closures

`FACT`:
- The straddle fit of the A2 width on |misalignment about B's approach axis at H1| over all 10 + 6 tours gives
  n = 51, slope 0.216 mm/°, intercept 55.41 mm, r = 0.85. D51 found 0.21, 55.40 and 0.84 on six tours.
- In 50 first straddle closures, the only one over the band was K7: 56.255 mm, 3.40° misalignment.
  - misBA_z (the B-versus-A roll) was +1.80°.
  - The cube-in-A part was −1.60°.
- The next widest were s28148 k3 (56.103 mm), s28159 k3 (56.089 mm) and s28155 k7 (56.056 mm).

`INFERENCE` (on the fit; D51 review F5 found the additive decomposition weak, r = −0.38):

| Candidate | K7 width | Straddle minimum margin to 56.18 | Pre-stated line |
|---|---|---|---|
| none (record) | 56.255 | −0.075 | |
| A2 (removes misBA_z) | 55.87 | +0.31 | A2-3: ≤ 55.95 on the first attempt (holds on the fit, by 0.08 mm) |
| A1 `sides=B` (B's z squared to A1-1's 0.3°) | 55.59 | +0.55 | A1-1: mean ≤ 0.3° |

A1 has the larger predicted margin and does not depend on the weak additive split. A2 passes A2-3 by only 0.08 mm on
the fit. This agrees with decision-table row S1 (A1 `sides=B` first, A2 second). c1: no closure over the band; the
minimum margin is 0.64 mm.

## 4. Planning cost: A5 and A3p (`FACT`, from the plans)

**A5: turns that would have to be routed through another edge.** "16 run tours" are the plans of PR2 s28151-s28160
and D10 s28145-s28150. "Executed" counts the 80 turns in `turns.csv`, of which 11 are ≥ 1.5°.

| Variant | Excluded turns, 16 run tours | Run tours affected | Excluded turns, all 20 plans (plans affected) | Executed turns removed: ≥ 1.5° / < 1.5° | Failing turns removed |
|---|---|---|---|---|---|
| `y2` | 16 | 13 / 16 | 22 (16 / 20) | 3 / 11 | s28151 t18 |
| `ym2` | 7 | 6 / 16 | 9 (8 / 20) | 2 / 5 | none |
| `x2` | 13 | 10 / 16 | 15 (11 / 20) | 3 / 7 | s28157 t8 |
| `yy2` | 23 | 14 / 16 | 31 (18 / 20) | 5 / 16 | t18 |
| `y2x2` | 29 | 16 / 16 | 37 (19 / 20) | 6 / 18 | t18, t8 |
| `all2` | 36 | 16 / 16 | 46 (20 / 20) | 8 / 23 | t18, t8 |

`INFERENCE`: every variant also removes 2-4 clean turns for each high one. The added handoffs are what coverage
decides: `dev_compile.py coverage`, pre-stated lines ≥ 99 % plannable and ≤ +1 handoff, FAIL < 95 % or ≥ +2. They are
not computed here.

**A3p: receives in the 20 compiled plans that would change.**

Planner only, pilot edge set. The pilot/base replan reproduces all 12 PR2 plans step for step, so for PR2 the changes
below are A3p's alone. D10 and dev plans were planned on other edge sets (`k8-x56`, `k8`).

| Variant | Receives (compiled 298) | Changed receives vs compiled (vs pilot/base) | Plans changed | Added handoffs | Orthogonal share | A3p-1 line (≥ 80 %) |
|---|---|---|---|---|---|---|
| compiled | 298 | | | | 70.8 % | |
| `tie` / `tienew` (same result) | 308 | 33 (12) | 5 (3) of 20 | +10 | 70.1 % | not met |
| `max` | 362 | 132 (129) | 14 (13) of 20 | +64 (+3.2 per plan) | 80.7 % | met, but coverage FAIL (≥ +2 handoffs) |

On PR2 alone, `tie` changes 4 receives in 1 of 12 plans (s28156), and `max` changes 69 receives in 7 of 12 plans
(+32 handoffs).

`INFERENCE`: this matches D51's 1000-draw coverage (`tie` 72.5 % orthogonal, BETWEEN; `max` 79.8 % and +1.9
handoffs). On the pilot set, A3p cannot meet A3p-1 and the coverage line together. It is not in any decision-table row
and is ranked last.

## 5. Replay-outcome scenarios through `decide.py` (unchanged code)

Rows fixed where D51 stated a prediction:
- C5b "cause 1 + half-turn push": R8;
- Q4 "drag": R11;
- Q2 "rigid": S1;
- Q3: R13, from D51's "cause 1 is the better-supported explanation for t2" (`INFERENCE`, not a D51 prediction row).

These are crossed with every X4 row (R1/R2/R3) and every C5 row (R4/R5/R6). D51 predicted neither.

| X4 | C5 | Order `decide.py` gives |
|---|---|---|
| R1 | R4 | A4 `x_only` → A1 `sides=AB` → A5 `ym2` → (second) A2 `ab` |
| R1 | R5 or R6 | A4 `all` → A1 `sides=AB` → (second) A5 `x2` (R5) / `all2` (R6) → A2 `ab` |
| R2 or R3 | R4 | A5 `yy2` → A4 `x_only` → A1 `sides=B` → (second) A2 `ab` |
| R2 or R3 | R5 or R6 | A4 `all` → A5 `y2` → A1 `sides=B` → (second) A2 `ab` |

What the scenarios show:
- A4 is first in 7 of 9 scenarios and second in the other 2.
- A1 is a First candidate in all 9.
- A5 is first in 2 of 9.
- A2 is always last (a K7 second).

## 6. Ranked plan (`PROPOSAL`)

Seed blocks (`DECISION_TABLE.md` §2, unchanged):
- **D1** 29875-29880: straddle 29875, 29877, 29879; c1 29876, 29878, 29880.
- **A1S** 29881-29886: sweeps only.
- **D2** 29887-29898: reused development seeds, not held out; the D2 rule applies.

Plans: draw = seed + 500000, compiled at current code (`compile_base`). One MuJoCo job at a time, under the shared
machine lock, with ≥ 5 GB available. The largest peak RSS in the records is 1138 MB (D10), and the PR2 maximum is
727 MB.

Timing basis (`FACT`):
- complete PR2 tours: 1.81-3.46 h wall (mean 2.42 h, n = 9);
- wall per simulated second: 11.7-20.9 (mean 15.4) over the 16 records, which ran alongside other WSL jobs;
- P-194 workload (D46 `regress`, 29899 c1 to k5): 2773 s wall for 190.7 s simulated;
- compile: 424-885 s per plan (mean 661 s; recorded with 3 workers);
- offline coverage: 120 s per 1000 pilot draws (`a3_coverage.log`);
- simulated time at the handoff-2 and handoff-3 stage entries: 46-60 s and 71-111 s.

Added time per tour (`INFERENCE`, OPTION_DESIGNS): A2 +2-4 min, A1 +5-15, A4 +13-20.

| Step | What | Seeds | Machine time (`INFERENCE` from the basis above) |
|---|---|---|---|
| 0 | PR3 ends. Then the D51 queue in P-212 order (Q1, Q2, X6, X4, C5, Q4, C5b, Q2c, Q1c). Then `decide.py --fired …` on the outcomes. **Not option-A time.** | PR2/PR3 records | D51's estimates: about 5 h of replays, plus X6 and X4 1.8-2.7 h each, C5 27-40 min, Q4 53-79 min, C5b 51-77 min |
| 1 | Flag-OFF dynamic regression (DECISION_TABLE §1: REF and NEW, P-194 workload, `cmp_prefix` both ways, `--manifest` check). Gate: any difference stops all candidate tours. | 29899 (regression only) | 2 × 46 min ≈ **1.5 h** |
| 2 | Offline, no MuJoCo: A5 coverage for the variants `decide.py` names (or all six, about 12 min), so the planning cost is known before any tour. Coverage FAIL removes that variant (exit 3). A3p coverage only if the user wants it re-run (D51's 1000-draw result exists). | offline draws 178000+ | **≈ 2 min per variant** |
| 3 | `compile_base` for D1 and A1S (12 plans, one process) | D1, A1S | 12 × 7-15 min ≈ **1.4-3.0 h** (mean 2.2 h) |
| 4 | OFF baseline on D1 (`--candidate off --block D1`), shared by every candidate | D1 | 6 × 1.8-3.5 h ≈ **11-21 h** (mean 14.5 h) |
| 5 | **A1 sweep first** (`sides=B`, grid 3 × 2, plus its OFF on A1S), then the `sides=AB` confirmation if the chosen variant is AB. Reason: A1 is a First candidate in all 9 scenarios, and per DECISION_TABLE §4 A4 then reuses A1's selected cell, so no A4 sweep runs. Only the scheduling changes; the D1 order stays `decide.py`'s. | A1S | 42 runs × 9-39 min (typical 14-23) ≈ **10-16 h typical, 6-27 h extreme**; confirmation 6 runs ≈ 1.4-2.3 h. The decision table's "6-12 h" is at the low end of this |
| 6 | D1 ON, **first family in `decide.py`'s order**. On the records this is most likely A4 (7 of 9 scenarios; `x_only` or `all`), otherwise A5 `yy2`. | D1 | 6 tours ≈ 11-21 h, plus 1.3-2 h (A4), 0.5-1.5 h (A1) or 12-24 min (A2). A5 also needs a 6-plan compile (0.7-1.5 h) |
| 7 | PASS → D2, same label and parameters frozen: `compile_base` D2, OFF D2, ON D2. FAIL, VOID or BETWEEN → the next family in the order, on D1 (OFF reused). | D2 / D1 | D2: compile 12 plans 1.4-3.0 h, OFF 12 tours 22-42 h, ON 12 tours 22-42 h plus the candidate's overhead ≈ **45-87 h**. Each further D1 candidate ≈ 11-21 h |
| 8 | Combination (for example A4 + A1, or A4 + A5) only after each part passed alone on D1; a new label with its own D1. | D1 | 11-21 h per combination |

If A1 is not swept before an A4 D1 test, the A4 sweep runs instead (DECISION_TABLE §4). It uses per-seed stops that
include the first in-scope turn. On the PR2/D10 plans as a proxy, that turn lies at 34-162 s simulated (`all`, mean
91 s) or 34-426 s (`x_only`, mean 146 s), and 4 of 16 records give no value (s28154 has no `x_only` turn; three stopped D10 tours ended before theirs). Estimate: 42 runs ≈
**18 h (`all`) to 28 h (`x_only`) typical**, against step 5's 10-16 h.

**Total to a first D1 verdict** (steps 1-6): about 31-78 h of machine time, typical about 49 h. Through a D2
confirmation, add about 45-87 h.

**Pass lines (`DECISION_TABLE.md` §4, quoted unchanged):**
- S1-S5 for every candidate.
- A4:
  - A4-1: pre-turn residual about A's y and z ≤ 0.5° on every squared turn;
  - A4-2: core rotation on squared turns < 1.3° (FAIL ≥ 1.5°, BETWEEN otherwise);
  - A4-3: paired mean not worse;
  - A4-4: the squaring step's own core rotation ≤ 2.0°.
- A1:
  - A1-1: mean |residual| about the receiver's pad-plane axes at the end of H2/R2 ≤ 0.3° (FAIL > 0.5°);
  - A1-2: no new A2/I1 retry or failure.
- A2:
  - A2-1: |mis_BA_z| ≤ 0.4° after the roll, none skipped;
  - A2-2: paired straddle first attempt lower by 0.15-0.50 mm;
  - A2-3: every ON straddle first attempt ≤ 55.95 mm, no retry;
  - A2-4: c1 not worse by > 0.15 mm.
- A5:
  - A5-1: no excluded edge in the ON plans;
  - A5-2: every ON turn passes `ok_all`;
  - coverage: PASS ≥ 99 % and ≤ +1 handoff, FAIL < 95 % or ≥ +2.
- A3p:
  - A3p-1: ≥ 80 % orthogonal;
  - A3p-2: compile failures ≤ 5 %;
  - plus the A1 rules.

**What the records predict against those lines (`INFERENCE`; these are not results):**
- A4 `x_only`: A4-1 needs at most 0.85° of squaring (t2). The across floors of 0.30-1.12° allow A4-2 PASS on +x turns.
- A4 `all`: on ±y half turns, floors of 1.06-1.55° make A4-2 BETWEEN or FAIL likely. If decide.py gives `scope=all`,
  expect the second family (A5 `y2` / `yy2`) to be needed for ±y.
- A1 on K7: predicted 55.59 mm.
- A2: 55.87 mm, inside A2-3 by 0.08 mm.
- A5: removes the half-turn failures only.
- A3p: fails A3p-1 or the coverage line.

## 7. What the replays could overturn

- **X4.**
  - R1 ("H1", ≤ 0.5°) would mean t18 is cause 1 alone, against the 1.55° across part read here. A1 `sides=AB` then
    moves up.
  - R2 or R3 puts A5 `y2` first for E18.
  - X6 "unstable" removes the X4 rows (no candidate from E18).
- **C5.** R4 (cause 5 on −y) makes A5 `yy2` first with R2/R3. R5/R6 make A4 `all` first.
- **C5b.**
  - R9 ("move type", ≥ 1.0° with the core squared) contradicts the 0.57° across floor read here for t8. A5 `x2` then
    replaces A4 for E8.
  - R7 or R8 keeps A4 `x_only`.
- **Q3.** R14 ("core re-seat relative to the A-held layer") removes t2 from A4: no A candidate for t2. A straddle
  option A could then not pass s28153 at all.
- **Q2/Q2c.** S4 (Q2 and Q2c disagree) makes A2 the K7 candidate (BETWEEN at best). S2 (twist) keeps A1 `sides=B`.
- **Q4.** R12 ("grasp/release induced") puts an engineering review before any t8 development test.
- **Q1 void.** Only the C5b, Q4, Q3, Q2 and X7 rows are used.
- **Model caveats.**
  - The K7 numbers rest on a linear fit whose additive split D51's review found weak (F5). X7, not prepared, would
    test it.
  - The "B carried" and along/across readings are magnitude-only `INFERENCE` from grasp labels and X3 geometry. A
    replay or a D1 test decides.

## 8. Not done

- No MuJoCo, simulation, replay, compile or rendering. The planner replan ran with `sys.modules["mujoco"] = None`.
- Nothing was written under `pilot_r2/`, `pilot_r3/`, `pilot_d10/`, the main tree or the OneDrive copy.
- `DECISION_TABLE.md`, `decide.py`, D51's readings, the decision log and the master specification are unchanged.
