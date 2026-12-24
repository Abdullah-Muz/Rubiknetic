# D31: RL-qualification ledger (P-168 R-3; UNSCORED; offline, records only; no gate)

**Rule tracked** (P-168 R-3, `docs/DECISION_LOG.md`): "a skill qualifies for RL only if its failure rate under the
best classical controller stays >= 10 % (Wilson lower bound > 5 %) with failures inside the residual's authority
(CMA-ES oracle design reused)". Until now this was recorded once, in P-173 ("the handoff closed-chain phase does not
qualify for RL (0/55 mechanical failures)"). This folder tracks it for every skill the records contain.

- `ledger.py`: reads committed records only, no simulation, no executor import. Its limits are its own copies (G2
  pre-registration §4.1; HD §6.4). The only repository import is the independent cube oracle `src/rubiknetic/cube_logic`.
  `.npz` traces are opened one at a time, and only `tr` and `phases` are read. Peak RSS was 65 MB; the run takes 16-26 s.
- `results/ledger_2026-12-10.json`: the full output. It holds every row below, each failure with its file and reasons,
  the excluded listings, the duplicate notes, the claims check and the sample-size block.
- `tests/test_rl_ledger.py` (27 tests): Wilson values against hand computations, edge cases of the R-3 screen, the
  dedup rule, and reading a synthetic runner folder.

Reproduce (WSL, repo root): `python -B experiments/D31_rl_qualification/ledger.py --out experiments/D31_rl_qualification/results/ledger_2026-12-10.json`.
For a G4 runner folder (the D10 pilot when it exists): add `--runner experiments/E9_scored_g4/pilot_d10/run/results
--runner-source D10_pilot` (repeatable). `--no-catalog` reads the runner folder alone.

**From a clone (2026-12-24).** The "edge-6 check" needs four compiled plans that were git-ignored until 2026-12-24:
`D28_g4_planner/results/compiled/batch/seq_178003.json`, `seq_178008.json`, `seq_178009.json`, `seq_178010.json`. They are committed in
`31e0c94c` (branch `g7-repro-guide`). With them the output is byte-identical in a new clone. In a clone without that commit
the block shows 1 run instead of 6, without a warning; all other rows, rates and R-3 flags are equal. Details: `docs/REPRODUCE.md` §7.2.

## 1. Sources, roles and the dedup rule (`FACT` from the READMEs cited; rules are this ledger's)

| Source | Records in rates | Controller | Seeds |
|---|---|---|---|
| `G2_scored` | `E8_scored_g2/results/G2-1..G2-4` (120 records: 20 holds, 100 turn trials) | G2 (B0) start, G2 turn | fresh, scored (P-143) |
| `D26_pilot` | `pilot_runs` blocks A1 and B1; `pilot_next` (N1, N2); `pilot_tour`; `turn_pilot` | B1c start (P-163), pilot configuration (P-169 to P-171), tours as their README | fresh, unscored |
| `D26_dev` | `dev_runs5`, `dev_runs6`, `tour_dev`, `tour_dev3`, `tour_dev5`, `tour_dev6`, `turn_smoke`, `turn_dev3`, `turn_dev4` | as above, development | used reserve 29875-29899 (not independent; D26 README slice 3) |
| `D28_dev` | `seq_dev/c3` | `seq_tour.py` at `19abe86` | P-180 development seeds |
| runner (`--runner`) | `<dir>/<exp>/<tid>.json` with a ledger line | `seq_tour` via `E9_scored_g4/run.py` | as the trial list (D10: 28145-28150) |

Records that are **excluded from rates but listed** (role in `ledger.py` `CATALOG`, reason cited there):
- **fault**: G2-7 negatives, D26 F1-F5 (`dev_runs3`, `pilot_runs`), D28 `faults`, `faultpilot`, `p184/faults`, `p184_v1`.
  Their **fault-free prefix** (the operations before the injected fault's operation) is tallied separately and is never
  pooled.
- **stress**: G2-6 sensitivity trials. Also D26 pilot blocks A2/B2 (extended starts) and A3 (contact-made offsets).
  These are designed widenings of the start, not R-3's "natural task distribution".
- **defect**: results affected by a code defect that was fixed afterwards:
  - `tour_dev2`: B's pad axis was not reset after the carry;
  - `tour_dev4`: two re-centre bugs;
  - `turn_dev1`: B's turn grasp used the straddle depth;
  - `turn_dev2`: harness error before the first step.
- **config**: `dev_runs`, `dev_runs3`, `dev_runs4`: development before P-169/P-170 fixed the configuration.
- **rerun**: D28 `regress`, `s4_regress`, `p184/regress`, the bitwise regression reruns of plan prefixes.
- **Not read**:
  - D28 `seq_dev/indep` and `p184/indep`: independence checks; the poison runs corrupt the audit on purpose.
  - `seq_dev/p185`: being written by the running chain on 2026-12-10 and not yet reported.
  - D26 `d22_straddle`: static only.
  - G2 pilots and smoke runs.
  - G3 records: outside the G2/G4 scope.

**Dedup rule.** An operation is keyed by (skill, seed, hold, and every planned operation up to and including it). A t0
is keyed by (seed, start controller).
- The same key in several records (a rerun of the same start draw and plan prefix) is counted **once**.
- The record from the **latest catalog entry** (chronological) is kept.
- A `rerun` record never wins against any other role.
- Every dropped duplicate is listed in `duplicates`, with whether its outcome agrees.
- 156 duplicates were found. 2 duplicate notes disagree, both about the same operation, 29889 straddle handoff 1:
  - `tour_dev5`'s judged arm-arm contact in H2_1 (D26 README: "New: arm-arm contact on 29889 (straddle), 2 steps in
    H2_1") is superseded by `tour_dev6`. P-176 (2) changed A's re-centre, so this failure belongs to a superseded
    classical configuration.
  - It is the only failure the rule removes from the rate set.
- Records with an integrity problem are excluded from rates and listed in `integrity_excluded`. Integrity problems are:
  harness error or exception, audit violation, numerical failure, magnets not acting at every step, or the force law
  outside its validated range. The only ones found are the two `turn_dev2` harness errors.

**Sources are never pooled silently.** The rows `POOLED_UNSCORED(...)` and `POOLED_ALL(...)` are labelled as pooled and
are not pre-registered estimates.

## 2. Skill definitions

Record fields are `FACT` (code and READMEs). Failure definitions follow recorded criteria where one exists; otherwise
they are marked `PROPOSAL`. The "inside the residual's authority" categories are all a **`PROPOSAL` screen**. The
authority itself is shown only by the CMA-ES oracle (`G3_env/diagnostics/oracle_dist80/FROZEN.md`, reused by R-3).
The residual in that design acts on **arm B's setpoints**: gripper position ±3 mm per axis, axis ±2°, J7 roll ±1.5°,
at 20 Hz (`PHASE_3_G3_ENV_SPEC.md` §0 D2, P-148 (3)). It never sends torques.

How each failure is screened. An operation's failure counts as *inside* only if every one of its reasons is inside,
as in `stress_b1c/FROZEN.md` §4's "reachable" rule. It counts as *outside* if any reason is outside, and as
*undetermined* otherwise. Each row gives three R-3 screens:
- `r3_flag`: inside failures only;
- all failures;
- inside plus undetermined, as an upper bound.

| Skill (unit) | Failure under the classical controller | Inside the authority (screen) |
|---|---|---|
| **t0 / grasp** (one start per seed) | G2 records: G2 §4.1 pre-t0, meaning stand-drop shift > 1 mm, t0 offset > 3 mm, a start contact, or not solved at t0. D26/D28: a void start (`fresh_run.void_reasons`: start contacts plus the pre-t0 checks) or those same checks; contacts or unsupported steps in H0; `t0_solved` and `t0_observed_state` (cube_logic) when recorded. Decided for G4 by P-183 D5. | **Outside.** This is arm A's start sequence on the stand; the residual acts on arm B. The classical remedy is B1c (P-163). |
| **turn** (one move) | G2 §4.1 "every move", recomputed from **raw values, not `ok_*` flags**: observed move = commanded (the oracle's `infer_move` output); \|turn error\| <= 2°; drift <= 1°; cubie penetration <= 0.5 mm; causality; drive sign; roll-back <= 1° with state unchanged; the six contact counts; core rotation <= 2°; **core slip <= 1.0 mm**, which `ok_all` omits (D28 README correction); no guard stop. In tours also: contacts and unsupported steps in B's transit, approach and retreat phases (Z/TP/TA/TR), and R2. Where a record carries `move.observed_state` (P-185), it must equal solved plus the commanded moves so far (cube_logic). G2 also: approach contacts, counted against move 1. | **Inside** for the per-move checks, as stress_b1c §4. **Outside** for a guard stop, R2, or a contact in a planned transit (path planning). |
| **handoff A->B / B->A** (one handoff) | Any of: not completed (SAFE_STOP at this handoff, or the record ends in it); a judged contact or cubie penetration > 0.5 mm in its phases; unsupported steps in its phases; cube pose change vs the receiver > 1 mm or > 2° (HD §6.4 signal 1); solo holds > 1 mm or > 1° (single records); record-level drop > 1 mm, a changed state, or cubie end > 4° (single records). **A successful A2/I1 retry is not a failure** (P-183 D4); first-attempt failures, retries and unrecovered handoffs are counted separately. Pose: single records use `cube_rel_*` (translation and rotation). Tours use trace translation (columns 7-12) from the end of the receiver's last close to the end of the settle; **rotation cannot be checked before P-185** (no orientation in the trace). P-185 records use `phase_end_core_pose`. | **Inside**: pose change; an A2/I1 miss within 3 mm of the aperture band. **Undetermined**: contacts in the close, release or settle (depth not recorded). **Outside**: contacts in a transit, re-centre or retreat; unsupported steps (drops); a miss more than 3 mm outside the band (missed or empty grasp, as TF1 and TF5). |
| **reorient** (one carry op) | The 3c rule (G4 draft §5.3): completed, with no unsupported steps in its phases. Also cubie penetration <= 0.5 mm, and cubie misalignment <= 4° at the post-carry stage. The core's displacement in A's grip over the carry is **reported, not judged**: no recorded criterion exists (see §4). | **Outside**: arm A moves alone while B is parked; the G3 residual is an arm-B residual. |
| **carry** (same ops) | Any judged contact in the C1_park / C2_carry / C3_unpark phases: robot-stand, robot-table, arm-arm, robot-block, non-pad robot-cube, cube-stand. This is the edge-6 finding (D28 README). | **Outside**, as for reorient. Contact depth is not recorded (D28 README), so not even a hypothetical arm-A residual could be judged. |
| **hold** (G2-1) | G2 §4.2. | Outside (no motion). |
| **sequence** (trial or full tour; context only) | G2: §4.1 trial level. Tours: any operation failing, SAFE_STOP, final state != expected, `final_observed_state` (cube_logic) when recorded, or cubie end > 4°. | Not screened. |

## 3. Ledger (`FACT`, `results/ledger_2026-12-10.json`; Wilson 95 %; deduplicated; k = failures, all categories)

| Skill | Source | n | k | Rate | Wilson 95 % | R-3 flag |
|---|---|---|---|---|---|---|
| t0 | G2_scored (B0 start) | 120 | 0 | 0 | [0, 3.1 %] | no |
| t0 | D26_pilot (B1c) | 58 | 0 | 0 | [0, 6.2 %] | no |
| t0 | D26_dev | 8 | 0 | 0 | [0, 32.4 %] | no |
| t0 | D28_dev | 2 | 0 | 0 | [0, 65.8 %] | no |
| turn | G2_scored (100 trials) | 360 | 0 | 0 | [0, 1.1 %] | no |
| turn | D26_pilot (tour turns) | 24 | 0 | 0 | [0, 13.8 %] | no |
| turn | D26_dev | 15 | 0 | 0 | [0, 20.4 %] | no |
| turn | D28_dev, all edges / allowed set | 12 / 10 | 0 | 0 | [0, 24.2 %] / [0, 27.8 %] | no |
| handoff A->B | D26_pilot / D26_dev / D28_dev | 90 / 42 / 10 | 0 | 0 | [0, 4.1 %] / [0, 8.4 %] / [0, 27.8 %] | no |
| handoff B->A | D26_pilot / D26_dev / D28_dev | 90 / 42 / 10 | 0 | 0 | [0, 4.1 %] / [0, 8.4 %] / [0, 27.8 %] | no |
| handoff, both | D26_pilot / D26_dev / D28_dev | 180 / 84 / 20 | 0 | 0 | [0, 2.1 %] / [0, 4.4 %] / [0, 16.1 %] | no |
| reorient | D26_pilot / D26_dev / D28_dev (all; allowed 8) | 8 / 6 / 9 | 0 | 0 | [0, 32.4 %] / [0, 39.0 %] / [0, 29.9 %] | no |
| carry | D26_pilot / D26_dev / D28_dev (all; allowed 8) | 8 / 6 / 9 | 0 | 0 | [0, 32.4 %] / [0, 39.0 %] / [0, 29.9 %] | no |
| hold | G2_scored | 20 | 0 | 0 | [0, 16.1 %] | no |
| sequence | G2_scored / D26_pilot / D26_dev / D28_dev | 100 / 8 / 8 / 2 | 0 | 0 | [0, 3.7 %] / [0, 32.4 %] / [0, 32.4 %] / [0, 65.8 %] | — |

Pooled, labelled (`POOLED_UNSCORED` = D26_pilot + D26_dev + D28_dev; not pre-registered estimates):

| Skill | n | k | Wilson 95 % |
|---|---|---|---|
| t0 (B1c) | 68 | 0 | [0, 5.3 %] |
| turn (tour turns) | 51 | 0 | [0, 7.0 %] |
| handoff (A->B 142, B->A 142) | 284 | 0 | [0, 1.3 %] |
| reorient | 23 | 0 | [0, 14.3 %] |
| carry | 23 | 0 | [0, 14.3 %] |

`POOLED_ALL` adds G2: t0 0/188 [0, 2.0 %], turn 0/411 [0, 0.9 %].

Reported alongside (`FACT`):
- **Handoffs.**
  - First-attempt A2/I1 failures in rate records: 0 of 142 receives by B. Retries: 0. Unrecovered: 0.
  - Translation was checked on all 284 handoffs, maximum 0.315 mm (turn_pilot 28125 straddle, k = 8). This agrees
    with `E9_scored_g4/handoff_pose_recorded.json`, which gives 0.3146 mm for the same handoff.
  - Rotation was checked on 116 handoffs (single-handoff records only). It cannot be checked on tours before P-185.
- **Turns.** Core rotation maxima: G2 1.237°, D26 0.83° (pilot) and 1.11° (dev). D28 reaches 1.975° on edge 5, with
  1.389° in the allowed set. Two turns exceed 1.5°, both on edge 5 (P-183 D1). Core slip maximum 0.262 mm.
- **Starts.** The P-163 tilt marker (delta0 > 1.5°) is 0 of 68 on B1c starts (maximum 0.71°).

**R-3 flag: false for every skill and source.** No operation of the best classical controller failed in any rate
record.

### Excluded listings (`FACT`; never in the rates above)
- **Fault-free prefixes of fault runs** (operations before the injected fault's operation):
  - zero failures for t0 (0/23), turn (0/15), handoff (0/36) and reorient (0/18);
  - **carry 3/18** (Wilson [5.8 %, 39.2 %]). All three are robot-stand contacts on **carry edge 6**: 28136 carry 1,
    28140 carry 2, 28143 carry 1 (the `p184/faults` rerun). Without edge 6: 0/14.
- **Edge 6, every recorded run** (rate and fault records together, deduplicated):
  - 4 of 6 runs touched the stand (Wilson [30.0 %, 90.3 %]). This agrees with the D28 README ("4 of 6 runs").
  - 5 of the 6 runs are in fault tours. 3 of the 4 contacts happened before the fault. 28136 carry 2 came after it.
- **Fault runs, at or after the fault** (the expected detections):
  - turn 14/33 (G2-7 negatives, TF3/TF4);
  - handoff 12/75 (F1, F5, TF1, TF2, TF5);
  - carry 4/21 (edge 6).
- **Stress blocks:** handoff 0/45 (A2, B2, A3); turn 0/40 (G2-6). The G2-6 `offset2mm` start fails the t0 offset
  check (3.23 mm, as the G2 verdict records).
- **Defect records:**
  - `tour_dev2` handoff 8 (B->A): arm-arm contact and 10.6-30.5 mm in-grip displacement, then handoff 9 A2/I1 failed;
  - `tour_dev4` re-centre bugs;
  - `turn_dev1` straddle D turns stopped by the F/T guard.
  - All match their README entries.
- **Config records:** handoff 0/62.

## 4. Checks against recorded claims (`FACT`)

1. **P-173 "0/55 mechanical failures"** is reproduced: 55 pilot A/B trials, 0 failures (Wilson [0, 6.5 %]).
   - The 55 include 25 designed-stress trials (A2/B2 extended starts, A3 offsets). The natural blocks A1 + B1 alone are
     0/30, and Wilson [0, 11.4 %] does **not** exclude 10 %.
   - P-173's conclusion holds on the larger record: D26_pilot handoffs 0/180 [0, 2.1 %]; pooled unscored 0/284
     [0, 1.3 %].
   - Not a contradiction. A caveat on what 0/55 alone shows.
2. **D28 README correction (2026-12-08)**: "largest core slip over all 56 recorded clean turns (turn_dev3/4,
   turn_pilot, 3c) is 0.32 mm". **This does not match the records** (`claims_check`):
   - The four named folders hold **50** turns, with a maximum of **0.262 mm**.
   - The 56 and the 0.32 mm appear only when `turn_dev1` (4 turns) and `turn_smoke` (2) are added. The 0.32 mm values
     (0.323 / 0.325 mm) belong to the two `turn_dev1` straddle D turns, which were **stopped by the F/T guard**.
     They failed the oracle, turn error, drift and guard checks, so they are not clean turns.
   - The conclusion (all turns well under 1.0 mm) is unchanged. The wording needs a correction.
3. **P-184 (3) "no clean record has an A2/I1 failure"**: true for every rate record (0 first-attempt failures).
   - Literally, it is contradicted by fault-free development records with defective code: `tour_dev2` (4 tours,
     handoff 9) and `tour_dev4` (2 tours) have A2/I1 failures.
   - The intended scope (records of the current code) holds.
4. **Agreements:**
   - G2: 0 failures in 100 turn trials and 360 moves; per-move maxima core slip 0.260 mm and rotation 1.237°
     (VERDICT.md).
   - P-172 mechanics per block (15/15, 10/10, 5/5, 15/15, 10/10).
   - D26 step-2 pilot: 40/40 handoffs and 4/4 carries clean.
   - Step-3 pilot: 4/4 tours, 24 turns clean.
   - 3c: 2 tours, 12 turns, 20 handoffs and 9 carries clean.
   - Edge 6: 4/6.
5. **New measurement, not a recorded claim (`FACT`):** over every carry, the core moves 1.00-1.83 mm in arm A's
   gripper frame. 22 of 23 rate carries exceed 1.0 mm (D26: 1.00-1.03 mm; D28: 1.05-1.83 mm).
   - Measured as the trace translation from the start of C1_park, maximum over the carry phases. The end-of-carry
     values are similar (diagnostic on 28128, 28129 and 28124).
   - The displacement lies mainly along the gripper-frame x and z axes (for example 28128 carry 5: (-1.30, -0.00,
     +1.28) mm), with little along y.
   - `INFERENCE` (not verified): the gravity direction turns in A's frame during the carry, and the cube shifts on
     compliant pad contacts in the pad plane.
   - The reorient criterion (3c rule) does not judge this. If G2's per-move 1.0 mm slip limit were ever applied to
     reorients, almost every carry would fail. This is a point for the G4 pre-registration: keep the 3c rule, or set
     a carry-specific limit from data.

## 5. Which skill is closest to qualifying, and what sample sizes would settle it (`INFERENCE`)

**No skill qualifies, and none is close on the rate records.** Every rate is 0 under the best classical controller.

- **Carry on edge 6** is the only operation type with recorded failures outside a fault and the only numeric R-3
  pass. It still does not qualify, for three reasons:
  1. 5 of its 6 runs are fault tours, which the rule excludes.
  2. The edge is already removed by a classical remedy: excluded from the eligible set (P-184 (1)), with replanning the
     carry path as the named alternative.
  3. The failure is arm A's carry path reaching the stand while B is parked. That is outside the G3 residual's
     authority (arm-B setpoints), and the contact depth needed to judge any residual is not recorded.
  On the allowed set, carry is 0/23 (rate records) plus 0/14 (fault prefixes, not pooled).
- **Turns on the G4 tours** have the thinnest *margin*: edge 5 reached 1.973/1.975° core rotation against 2.0°. Core
  rotation is a per-move check, which the screen counts as inside the authority. But edge 5 is excluded (P-183 D1),
  and the allowed set peaks at 1.389°.
- **t0 is the only skill with a recorded non-zero rate near the thresholds, and that rate is outside this ledger's
  records.** P-163 recorded 12/140 void B1c starts (8.6 %, Wilson [4.97 %, 14.4 %]). Both R-3 thresholds narrowly
  fail: the rate is below 10 % and the lower bound is not above 5 %. Those starts used G3's distribution S (face
  misalignment up to ±6°, P-148 (1)); G4's natural start (G2's draw, ±1°) gives 0/68 on B1c and 0/120 on B0. The
  failure is in any case outside the authority (arm A's start).
- **Not yet excluded at 10 %:**
  - reorient and carry: 0/23, upper bound 14.3 %;
  - tour turns, per source: D26_pilot 0/24, upper 13.8 %; D26_dev 0/15, upper 20.4 %; D28_dev 0/12, upper 24.2 %.
    Pooled 0/51 is already below 10 %.
  - D28_dev handoffs alone: 0/20, upper 16.1 %.
- **Already excluded:**
  - handoff: D26_pilot 0/180, D26_dev 0/84, pooled upper 1.3 %;
  - t0: B1c 0/58 pilot, 0/68 pooled; B0 0/120;
  - the G2 turns: 0/360.

**Sample sizes** (`results/...json` `sample_size`; Wilson 95 %):

| Question | n needed |
|---|---|
| Exclude 10 % with 0 failures (upper bound < 10 %) | **35** operations: 0/34 gives 10.15 %, 0/35 gives 9.89 % |
| Same, 80 % probability, if the true rate is 1 % / 2 % / 5 % | 53 / 84 / 242 |
| Show >= 10 % with LB > 5 %, if the true rate is exactly 10 % (expected count) | 80: 8/80 has LB 5.15 %, 7/70 has LB 4.93 % |
| Same, if the true rate is 12 / 15 / 20 / 30 % (expected count) | 42 / 20 / 10 / 7 |
| Same with 80 % probability (binomial), true rate 12 / 15 / 20 / 30 % | 222 / 59 / 33 / 14 |

Applied to the gaps:
- **reorient / carry** need 12 more clean carries on the allowed set to reach 35 pooled. The D10 pilot plans 28
  carries (from its compiled plans; no edge 6).
- **Tour turns** are 0/51 pooled (already below 10 %, upper 7.0 %). A single source needs 35: D10 adds 36 turns.
- A true rate of 10 % could only be *shown* with about 80+ operations of one skill and 8+ failures on the natural
  distribution. Nothing recorded points that way.

## 6. When to re-run (`PROPOSAL`)

1. **After the D10 pilot** (28145-28150, P-183 D10 / P-185), unchanged code:
   `ledger.py --runner experiments/E9_scored_g4/pilot_d10/run/results --runner-source D10_pilot`.
   - Expected volume (plans): 86 handoffs, 36 turns, 28 carries, 6 starts.
   - If clean, the reorient/carry and per-source turn questions close at 10 %.
   - Any failure gets trace RCA before anything else (R-3 steps 2-3).
   - The P-185 fields (`phase_end_core_pose`, observed states) make handoff rotation and the per-turn state check
     judgeable there for the first time.
2. **After the scored G4 run** (20 tours, P-183 D2), as its own source (`G4_scored`; the runner's `scored` flag sets
   this), never pooled with development data without the label.
   - Roughly 290 handoffs, 120 turns and 117 reorients at the allowed set's means.
3. **At the end of the classical G4 pilots** (R-3, R-5): if every row's flag is still false, the ledger is the evidence
   for "RL reported neutral for v1" (R-3 point 6). The user then decides on (c) or G5 recovery.
4. Re-run whenever a new record folder is committed: add it to `CATALOG` with its role and the reason, in
   chronological order.

## 7. Limits
- The authority categories are a screening `PROPOSAL` and do not replace the CMA-ES oracle. "Undetermined" is reported
  as an upper-bound screen.
- Development records on the reserve seeds reuse the same start draws (seeds 29878, 29889, 29890, 29899) across
  procedures. A single-handoff record and a tour on the same seed are counted separately: they are different
  procedures, but they are not independent samples.
- The roles (`rate`, `stress`, `defect`, `config`) are this ledger's reading of the cited READMEs. Changing a role
  changes the rates, and every role is listed in the JSON `meta.catalog`.
- "Committed" could not be checked with git (no-git constraint). The catalog lists the folders named in the D26 and D28
  READMEs, and the `p185` folder in flight is left out.
- Unscored throughout. No gate, no decision.
