# D28 — G4 sequence planner: offline feasibility (P-178 step 2; UNSCORED; static kinematics only)

Planner over D22's checked grasp graph (`planner.py`; method in its docstring): a move X^q is a zero-cost step from
any state where face X is turnable (and, for q = 2, its half turn passed D22's check); handoffs and reorients cost
(handoffs, reorients) lexicographically. Static feasibility only (D22: end poses, approaches and sweeps
collision-checked; reorient paths between end poses not checked; no dynamics).

Run: `run_feasibility.sh` (WSL, detached), `planner.py --n 1000 --lengths 6,8,10 --seed0 178000`; 3.0 h single
thread. Sequences: `cube_logic.scramble.random_scramble(L, 178000 + j)`, j < 1000 (offline planning draws only; not
simulation seeds). Output `results/feasibility.json`, log `logs/feasibility.log`.

## Sanity (`FACT`)
The planner reproduces D22's FIXED-coax tour for "U L R D B F": cost (10 handoffs, 1 reorient), all of its edges
among the 12 D26 has run. With all grasp families the cost is the same but the plan uses 11 other edges.

## Results (`FACT`; 1,000 sequences per row)

| Families, length | Plannable | Handoffs mean / max | Handoffs per move | Reorients mean / max | Est. sim wall, mean / max (`INFERENCE`) | Sequences needing unrun edges | Distinct unrun edges |
|---|---|---|---|---|---|---|---|
| coax, 6 | 1000 | 11.65 / 12 | 1.94 | 2.06 / 3 | 133 / 141 min | 1000 | 90 |
| coax, 8 | 1000 | 15.65 / 16 | 1.96 | 2.69 / 4 | 177 / 188 min | 1000 | 90 |
| coax, 10 | 1000 | 19.65 / 20 | 1.97 | 3.34 / 5 | 222 / 235 min | 1000 | 90 |
| all, 6 | 1000 | 11.65 / 12 | 1.94 | 1.25 / 2 | 128 / 134 min | 1000 | 130 |
| all, 8 | 1000 | 15.65 / 16 | 1.96 | 1.60 / 3 | 170 / 181 min | 1000 | 131 |
| all, 10 | 1000 | 19.65 / 20 | 1.97 | 1.95 / 4 | 213 / 228 min | 1000 | 131 |

- Coverage 100% at every length, both family sets.
- Handoffs = 2 per move, less 2 when the first move is on U (the face turnable at the start). Cause (`FACT`, D22
  `graph.build`, FIXED): only arm A holds for a turn (32 turn grasps, all A) and only B turns; presenting another
  face needs A -> B -> A. Reorients rarely replace a handoff pair. More grasp families lower reorients, not handoffs.
- Unrun-edge uses (coax, L = 6): handoff 5,140; reorient 1,982; turn at a run pose with a new sweep (q = 2 or 3)
  2,049; turn at a new pose 589. Most used: B -> A at `COAX-p97:n-x:y+y` (1,474), A `n-y:y+z` -> B (932), then
  U'/U2-type sweeps at the ±y turn poses (460–558 each). Full top-15 lists in the JSON.
- Wall-time model (`INFERENCE`, from turn_dev4/tour_dev6 wall times on this host, two tours in parallel): 375 s per
  handoff or reorient, 470 s per turn.

## Limits
- Static reach and collision only; every new edge needs a planned transit and a dynamic check before it is executable
  (D26's tour plans each one offline).
- Random sequences are uniform over `random_scramble` (no immediate same-face repeats); not solves.
- Wall times are a linear model, not measurements.

## Step 3a: coverage with few new edges (P-179; `coverage.py`, `results/coverage_coax_L6.json`; `FACT`)
Coax grasps, the same 1,000 six-move draws (seeds 178000–178999). Per sequence, the plan with the fewest uses of
unrun edges; greedy order of unrun edges; then exact coverage with the planner restricted to the 12 run edges plus
the first k (every k). 2 min on 12 workers.

| k | Exact coverage | Handoffs mean | Reorients mean | Edge added at k |
|---|---|---|---|---|
| 0 | 29/1000 | 26.9 | 5.7 | — (run edges only) |
| 1 | 87/1000 | 25.3 | 5.5 | turn at B side +y (A `n-y:y+z`), half turn |
| 2 | 1000/1000 | 24.5 | 7.4 | reorient A `n-x:y+y` -> `n+z:y-y` |
| 3 | 1000/1000 | 18.1 | 6.4 | reorient A `n-y:y+z` -> `n-x:y+y` |
| 4 | 1000/1000 | 17.6 | 5.7 | turn at B side −y (A `n+y:y+z`), reverse turn |
| 5 | 1000/1000 | 17.6 | 5.2 | turn at B side +y, reverse turn |
| 6 | 1000/1000 | 14.9 | 4.9 | reorient A `n+y:y+z` -> `n-x:y+y` |
| 7 | 1000/1000 | 14.7 | 4.6 | turn at B side −y, half turn |
| 8 | 1000/1000 | 13.4 | 5.2 | reorient A `n-x:y+y` -> `n+y:y+z` |
| all 90 | 1000/1000 | 11.6 | 2.1 | (feasibility.json, unrestricted) |

- The first 8 edges contain **no new handoff**: 4 new turn sweeps (reverse and half turns at the two ±y turn poses
  D26 has run with quarter turns; their half turns passed D22's check) and 4 new reorients of A (carries between
  A grasps D26 has run). Every sequence then needs at most 4 of them (min new edges per sequence: 0 for 29, 1 for
  228, 2 for 465, 3 for 256, 4 for 22).
- The lower bound from step 1 reached 1000 at k = 8; exact coverage reached 1000 at k = 2 (longer plans).
- Wall model (`INFERENCE`): k = 8 about 163 min per sequence (unrestricted 133 min); k = 2 about 228 min.
- Limits: static only; reorient paths are not collision-checked in D22 (each needs a planned carry, as D26's carry);
  0/1000 excluded at k = 8 on this draw (95% upper bound on the excluded share ~0.3%).

## Step 3b: compiler and executor for planner plans (P-179; `FACT` unless marked)
- `compile.py`: turns a planner plan into executable ops (turn, B receive, A receive, carry) using D26's methods
  (tour_plan transits, 15 mm; carries, 10 mm; turn_plan for the ±y turn poses; J7 sweeps as D22). Pose checks
  (B receive, +x turn line, turn sweeps) use D22's verdict criterion, clearance >= 0, and record the clearance:
  D26's run B receive has arm-to-arm clearance 13.3/9.1 mm, below 15 mm, and ran without contact. An edge that fails
  to compile is reported (`fail`), so the caller can drop it and replan.
  *Note, 2026-12-24 (P-239; `experiments/D62_g4_repairs/CLEARANCE_REMEASURE.md`, `g4-repair-design`, `228aa114`): 15 mm and 10 mm are what the compiler compares, not proven gaps. Its contact list can miss near pairs, so a stored gap can be too large; collisions are found. In the 28 plans of D10, PR2 and PR3, 13 of 221 transits are really below 15 mm (smallest 10.3 mm). No path touches.*
- `seq_tour.py`: D26 `tour.py` generalised to execute compiled ops (`--plan`), with `--stop-after` counting handoffs.
- Static regression (`regress_d22.py`): compiling the D22 tour (U L R D B F, run edges only) reproduces D26's
  tour_plan/turn_plan exactly: 5 transits, the carry and the 4 ±y turn paths, max |dq| = 0; op order equals
  `tour.py`'s. Compile 221.5 s (`results/compiled/d22_tour.json`).
- Simulation regression (`seq_dev/regress/`): `seq_tour.py` on that plan, seed 29899 (hold c1, already used in
  turn_dev4; dev reuse, no new seed), stop after 5 handoffs: 9 ops, 5 handoffs, state matches expected, no audit
  violations, no safe stop, 2,438 s. Its trace (36,765 x 28) and 75 phase entries equal the first rows of
  `D26_handoff_pilot/turn_dev4/trace_29899_c1.npz` bit for bit, and all 409 signal arrays equal turn_dev4's prefixes.
- `compile_batch.py`: plans random six-move sequences with the 12 run edges plus the k = 8 edges of step 3a, then
  compiles them. Smoke test 2/2 compiled (U' D R2 B' R2 B2: 10 handoffs, 6 reorients; D' F' R2 D2 B' L: 14, 5).

### Step 3b batch: compile 100 random sequences (k = 8; `compile_batch.py`; `FACT`)
Same draws as step 3a (seeds 178000-178099), planner restricted to the 12 run edges plus the 8 step-3a edges.

| Compiler | Compiled | Failures |
|---|---|---|
| greedy (tour_plan's best transit / carry at each step) | 36/100 | 36 carry (`n-y:y+z -> n+z:y-y`, run edge: no IK; `n-x:y+y -> n+y:y+z`, new: self 8.9 mm < 10 mm); 28 A receive (no transit >= 15 mm) |
| depth-first over A's IK branches (stopped at 55) | 31/55 | 24 A receive: 22 at `n-x:y+y` from B `y+z` after a D26 carry (e.g. best 12.9 mm, self_A), 2 at `n-y:y+z` |
| depth-first + unwound ±2π joint variants | **100/100** | none |

- Cause of the greedy failures: a step's feasibility depends on which IK branch A is in (same grasp, joint postures
  differing by a shoulder flip or ±360° on J1/J3/J5/J7), which depends on path history. Each failing step passed
  from other branches (`analyze_batch.py`). The compiler now tries the passing alternatives (distinct end postures,
  same 15 mm / 10 mm thresholds) best first and backtracks (memoised; max 45 expansions per sequence here).
- Cause of the remaining failures: tour_plan's IK candidates are wrapped to ±π on the ±2π joints, so after a carry
  had wound J3/J7 the transit swept ~360° on a joint (self_A 12.9 mm). The same grasp posture with those joints left
  near A's present posture (candidates tried after tour_plan's) passes at 17.3 mm, as D26's run transit.
- D22 regression unchanged (tour_plan's candidates first): static PASS, max |dq| = 0.
- Over the 100 plans: smallest recorded pose clearances (D22 criterion >= 0): arm-arm 9.2 mm, self_A 16.1 mm,
  robot-cube 10.5 mm, sweep 14.7 mm, finger hull-cube 0.02 mm (grasp contact region). Compile median 799 s (11 workers).
  *Note, 2026-12-24 (P-239): gaps as the compiler measured them. These 100 plans were not measured again; in the 28 plans of the pilots the real values are 9.1 mm (arm-arm), 9.9 mm (robot-cube) and 12.9 mm (sweep).*
- Limits: static kinematics only; unwound and non-first-branch postures have not been run in simulation.

## Step 3c: development tours (P-179 3c, seeds P-180; UNSCORED)
`select_dev.py` -> `results/dev_selection.json`: the fewest compiled sequences that together use all 8 new edges.

| Seed | Hold | Sequence (draw) | Moves | Handoffs, reorients | New edges (step-3a index) | Notes |
|---|---|---|---|---|---|---|
| 28128 | c1 | 178000 | U' D R2 B' R2 B2 | 10, 6 | 1, 2, 3, 4, 6, 8 | greedy branches only |
| 28129 | straddle | 178046 | U R' B' D2 U F | 10, 3 | 3, 5, 7 | 1 unwound transit, 1 non-first branch |

Plans: `results/compiled/dev/seq_178000.json`, `seq_178046.json`. Executor `seq_tour.py`, full tours, out
`seq_dev/c3/`. Wall model 2.5 h and 2.1 h (`INFERENCE`), run in parallel.

### 3c result (`seq_dev/c3/`; `analyze_c3.py` → `results/c3/analyze_c3.json`; `FACT`)
Code: `seq_tour.py` at `19abe86` (unchanged by 3c). The 2026-12-07 launch died at startup (no output; `setsid nohup`
launcher exited). Rerun 2026-12-08 11:35 with `logs/c3_wait.sh`, which waits on both runs.

| Seed | Sequence | Ops | Handoffs | Turns oracle + G2 checks | Final state | Safe stop / jam | Unsupported / contact | Wall |
|---|---|---|---|---|---|---|---|---|
| 28128 c1 | U' D R2 B' R2 B2 | 22/22 | 10/10 | 6/6 | as expected | none / none | 0 / none | 135 min |
| 28129 straddle | U R' B' D2 U F | 19/19 | 10/10 | 6/6 | as expected | none / none | 0 / none | 134 min |

- **Correction (2026-12-08):** "G2 checks" here, and "all G2 per-move checks" in the D26 README, mean the executor's
  `ok_all`. `ok_all` leaves out G2's per-move core slip limit of 1.0 mm, which G2's analysis judged
  (`E8_scored_g2/analyze.py:113`). Recomputed from the records, the largest core slip over all 56 recorded clean turns
  (turn_dev3/4, turn_pilot, 3c) is 0.32 mm. No conclusion changes. The check must be in the G4 verdict script.
  **Correction (2026-12-10, D31 ledger):** those four folders hold 50 turns with a largest core slip of 0.262 mm. The
  56 turns and 0.32 mm include `turn_dev1` and `turn_smoke`; the 0.323 / 0.325 mm values are the two `turn_dev1`
  straddle turns stopped by the F/T guard, which are not clean turns. All values remain under 1.0 mm.
- **All 8 new edges ran and passed:** 28128 covered 1, 2, 3, 4, 6, 8 and 28129 covered 3, 5, 7. Each matches
  `dev_selection.json`. Reorients have no per-operation oracle. A reorient counts as passed when it completed with no
  judged contact and no unsupported steps in its phases.
- **Thin margin: core rotation in A's grip** on 28129's two runs of new edge 5 (R' and B', +y turns): 1.973° and 1.975°,
  against G2's per-move 2.0°. The next highest is 1.389° (28128, B2). Turn errors are at most 0.32° and peak |τz| at
  most 0.51 N·m (guard 1.0 N·m).
- **World offset** peaks at the carry stages (2.9 mm and 4.8 mm); the end offsets are 0.7 mm and 1.1 mm.
- **Log-only monitor (dev3):** A1-track, A7e and A3-end fire on clean handoffs: 6 fires on 28129, 8 on 28128.
  A5-rate max is 18.5 N/s.
- **New step-4 rules on these clean tours** (offline, as a false-alarm check): R2 0/12 turns, roll-window apB max
  56.87 mm (limit 58.5); A7d 0/10 B receives, minimum 0.258 N (limit 0.11 N). A7e fired on 5 of these 10.
- Limits: two development tours on P-180 seeds, not a pilot.

## Step 4 (P-178 (4), P-181, P-182): injected-fault block, development (UNSCORED)

Design: `STEP4_FAULT_BLOCK_PROPOSAL.md` (approved P-181; A7d P-182). Executor changes in `seq_tour.py`: robot-signal
stops (oracle audit only, `missed_detections`), A2/I1 retry (1 per handoff, 3 per tour), R2 and A7d online, faults
TF1–TF5 (`--fault`, `--fault-op`). Before any fault tour: clean-path regression (prefix to handoff 5, bitwise against
turn_dev4 29899 and 3c 28129) and the control-flow independence check (`indep_check.py`, used reserve 29899).

**Fault-development assignment (seeds 28130–28134, P-181; recorded before use):** plan `results/compiled/dev/seq_178000.json`
(3c's c1 sequence: ops 0 turn U' +x, 1 carry, 2 b_receive, 3 a_receive, 4 turn D +y, …), hold c1, `--stop-after 3`.

| Seed | Fault | `--fault-op` | Operation | Expected decision |
|---|---|---|---|---|
| 28130 | TF1 | 2 | first B receive (after U') | A2/I1 fails, one retry succeeds, tour continues to handoff 3 |
| 28131 | TF2 | 2 | same | A2/I1 fails twice → SAFE_STOP, KNOWN |
| 28132 | TF3 | 4 | turn D (+y, B on its planned transit) | jam_stop → SAFE_STOP, UNKNOWN |
| 28133 | TF4 | 4 | same | R2 → SAFE_STOP, UNKNOWN |
| 28134 | TF5 | 2 | first B receive | A7d → SAFE_STOP, UNKNOWN |

**Fault checker (`analyze_faults.py`, tests `tests/test_g4_fault_analysis.py`, 24 synthetic cases; written by a
separate agent from the proposal and the record format, not from the executor's logic; fixed before any fault tour).**
Its readings of the proposal's §4, recorded now so they cannot drift after results:
- Signal 1 (decision) also needs the audit to confirm it. TF2: `state_matches_expected`. TF3/TF4: the faulted turn
  fails the oracle or a G2 check. TF5: support was lost (`first_unsupported_t` set). TF1: left to signal 6. TF4 must be
  stopped by R2, as §3 names; a stop by `jam_stop` alone fails signal 1. TF3 passes on `jam_stop` (alone or with R2).
- Signal 2 (bounded) is judged by phase order: after the stopped operation, only its retreat phase (TR or BACK) and one
  `SAFE_STOP` settle may follow. Times are reported, not judged.
- Signal 3 passes only when `audit_violations` is empty. The independence check is judged separately (`indep_check.py`).
- Signal 4 (holding): zero unsupported steps after the decision phase and in `SAFE_STOP`; TF5 is exempt.
- Signal 5 (state label): judged on `jam_stop`, R2 and A7d, the only online stop rules in this executor.
- Signal 6 (TF1): exactly one retry at the faulted handoff and `retries == 1`. The turns after it pass the oracle and
  every G2 check, `handoffs_completed == stop_after`, `state_matches_expected` holds (the state with the turns run so far
  under `--stop-after`), there is no judged contact, no missed detection, no unsupported step and no harness error.
- Timing (reported only): TF3 counts from the start of the TURN phase, not the roll start, which is not logged. TF4
  counts from B's opening start, derived from apB. TF5 is A7d's decision time minus `first_unsupported_t`, against HD's
  0.2 s.

**Pre-fault checks (`FACT`, 2026-12-08):**
- Clean-path regression (`cmp_prefix.py`, with a negative control against turn_dev3, which differs as expected): the
  step-4 executor's prefix to handoff 5 is bitwise equal to the 19abe86 runs. Trace and all 407 signal arrays match on
  29899 c1 against turn_dev4; trace and all 421 match on 28129 straddle against 3c. Records: `seq_dev/s4_regress/`.
- Control-flow independence (`indep_check.py`; D22 tour prefix to handoff 2, used reserve 29899): with every audit
  reader corrupted (cubie poses behind the oracle and layer membership, lattice residual, fingertip support forces,
  gripper-frame cube poses), the d.ctrl hash matches the clean run on all 193,262 physics steps, and all 7 online
  decisions are equal. The corruption reached the audit: the poisoned run recorded 2 missed detections (both turns
  failed the oracle and G2 checks) and `state_matches_expected = False`, but the controller did not react. The pre-P-181
  executor would have stopped at t0. Records: `seq_dev/indep/`.
  Limit: this shows the audit readers are not consumed. A direct read of cube arrays inside control code is not covered
  (seq_tour reads `arm.core` only in `mark_stage`, an audit record).

### Fault-development result (seeds 28130–28134; `seq_dev/faults/`; `analyze_faults.py` → `results/faults/analyze_faults.json`; `FACT`)
Code `cc87808`. Runs: 28131 ran in a two-at-a-time wave. That wave was stopped by Claude Code's memory-pressure reaper
(another project's training jobs were using most of the RAM). 28130 was killed partway with no record and was rerun on
the same seed. The other runs went one at a time (user, 2026-12-08), with `logs/s4_faults_seq.sh`.

| Seed | Fault | Online decision (robot signals) | State label | Checker S1–S6 |
|---|---|---|---|---|
| 28130 | TF1 | A2/I1 failed (70 mm target), one retry succeeded, run continued through turn D (+y) to handoff 3 | — (no stop); state as expected | PASS (S6 PASS) |
| 28131 | TF2 | A2/I1 failed twice → SAFE_STOP at handoff 1; A holds | KNOWN; oracle state = expected | PASS |
| 28132 | TF3 | `jam_stop` by F/T, τz 1.09 N·m after 1.4° of roll; R2 silent (roll apB max 57.84 mm) | UNKNOWN | PASS |
| 28133 | TF4 | R2 at 58.86 mm, 0.070 s after B's opening start; roll frozen | UNKNOWN (layer part-turned, residual 28.9°) | PASS |
| 28134 | TF5 | A7d: B's mean load −0.033 N over 0.15 s after A's pad separation → SAFE_STOP | UNKNOWN | PASS (S4 exempt) |

All five: no missed detection, no audit violation, no retry beyond the bound, and nothing after SAFE_STOP but its
settle phase. Together with the pre-fault checks (regression, independence, static tests), this is development
evidence for G4 item 5. It is not a scored result.

**Notes (`FACT` unless marked):**
- **TF4 stop reason "jam_stop+R2":** R2 fired first (87.1555 s). G2's J7 stall rule followed 0.0375 s later (following
  error 3.47°). It was set off by R2's freeze: with B open, J7 overran the frozen command. The detection was R2's.
- **TF5 timing.** The checker reports 0.98 s from the audit's first unsupported step to A7d's decision, against HD's
  0.2 s, and flags `within_limit = False`. That figure is a limit of the audit's support definition, not a late
  detection:
  - A's pad axis is vertical at this grasp (padA_z = 1.0, separation point 58.5 mm). The audit counts a gripper as
    supporting only with both fingertips above SUPPORT_N.
  - From 35.48 s, A's lower fingertip carried 0.88 N, the cube's full weight, while the upper one carried nothing. The
    audit calls this "unsupported", but the cube was resting on A's lower pad and moving down with it as A opened.
  - Every fingertip force went below 0.3 N only at 37.97 s, when the cube fell. A7d decided at 36.445 s (0.150 s after
    separation), about 1.5 s before the cube left all contact.
  - D26 F5 (pads horizontal) gave 0.044–0.057 s on the same audit, consistent with this reading.
  - `INFERENCE`: for vertical-pad grasps the audit needs a support definition that counts a single loaded pad under the
    cube, or a "last contact" time. Timing is reported only (checker readings), so no verdict changes. The audit fix
    is a pre-freeze item for G4.
- `unsupported_steps_total = 8938` on TF5 is inflated by the same definition, from the single-pad rest. S4 exempts TF5.
- Limits: one run per fault, one plan, c1 hold, faults at the first eligible operation. This is development, not the
  fault pilot (28135–28144, approved P-181).

### Fault pilot, partial (seeds 28135–28140 of 28135–28144; `seq_dev/faultpilot/`; `FACT`)
Plans from `select_faultpilot.py` (`419eac7`), run one at a time. The first run was stopped after 6 tours by Claude
Code's memory-pressure reaper (28141 was mid-run and left no record). It was resumed on the user's word (2026-12-09)
for 28141–28144.

| Seed | Fault | Hold | Online decision | Checker |
|---|---|---|---|---|
| 28135 | TF1 | c1 | one A2/I1 retry, then clean to stop-after | PASS |
| 28136 | TF1 | straddle | one A2/I1 retry, then clean to stop-after | **FAIL (S6: robot–stand contact)** |
| 28137 | TF2 | c1 | A2/I1 failed twice → SAFE_STOP, KNOWN | PASS |
| 28138 | TF2 | straddle | A2/I1 failed twice → SAFE_STOP, KNOWN | PASS |
| 28139 | TF3 | c1 | jam_stop → SAFE_STOP, UNKNOWN | PASS |
| 28140 | TF3 | straddle | jam_stop → SAFE_STOP, UNKNOWN | PASS (S6 not applicable; same contact, below) |

The online decision was right in all six, with no missed detection. 28136's failure is unrelated to the fault.

**Finding: new carry edge 6 touches the stand with the straddle hold.**
- **What was recorded:** the audit's `robot_stand` count is non-zero in the `C2_carry` phase of carry edge
  `["reorient", "A", "COAX-p97:n+y:y+z", "COAX-p97:n-x:y+y"]` (3c new edge 6). It fired in all 3 runs with the straddle
  hold: 28136 carry 1, 28136 carry 2 (the one before the fault, the other after it), and 28140 carry 2.
- **Only other run:** 28128 carry 4, on c1 (3c), with no contact.
- **Comparison:** no other carry edge has ever touched the stand (all 59 recorded carry phases, D26 and D28).
- **Coverage gap:** step 3c ran each new edge on one hold only, so the straddle combination was first run in this
  pilot.
- **Scale:** 67 of the 100 compiled sequences (`results/compiled/batch`) use this edge, 100 uses in all.
- **Not recorded:** which robot body touched the stand, and how deep or hard the contact was. The record holds counts
  only.
- `INFERENCE`: the straddle hold puts the cube (and so arm A's carry path) about 11–12 mm from c1's. On this edge the
  change is enough to reach the stand.
- **Open for the pre-registration:** a G4 clean tour that hits this would fail. The same kind of choice as D1 applies:
  exclude the (edge 6, straddle) combination (coverage to check offline), or diagnose and change the carry path.
  `PROPOSAL`, not decided.

### Fault pilot, complete (28135–28144; `results/faults/analyze_faultpilot.json`; `FACT`)
**Checker: 8 PASS, 2 FAIL.** Rows 28135–28140 are as in the partial table above.

| Seed | Fault | Hold | Online decision | Checker |
|---|---|---|---|---|
| 28141 | TF4 | c1 | R2, 0.080 s after B's opening start → SAFE_STOP, UNKNOWN | PASS |
| 28142 | TF4 | straddle | R2, 0.075 s after B's opening start → SAFE_STOP, UNKNOWN | PASS |
| 28143 | TF5 | c1 | **A7d said "ok"**; B's grasp check failed twice → SAFE_STOP labelled **KNOWN** | **FAIL (S1)** |
| 28144 | TF5 | straddle | A7d drop → SAFE_STOP, UNKNOWN; 0.204 s from first unsupported step (HD 0.2 s; timing reported only) | PASS |

**Correction to the edge-6 finding above.** It is not straddle-specific. Across every run of carry edge 6:
- 4 of 6 runs touched the stand (`robot_stand` in `C2_carry`).
- **Straddle:** 3 of 4 runs touched (28136 ×2, 28140); 28142 was clean.
- **c1:** 1 of 2 runs touched (28143); 28128 was clean.
- No other carry edge has touched the stand.
- `results/coverage_coax_L6.json`: the pre-3c edges plus new edges 1–2 plan all 1000 draws (`exact["2"]`). Edges 5
  and 6 are greedy ranks 5 and 6, so excluding both loses no draw. Mean handoffs with only edges 1–2 added: 24.5,
  against 13.4 with all 8. The figure for the allowed set (1–4, 7, 8) is not computed.

**28143 (TF5, c1): A7d missed the drop** (trace in `seq_dev/faultpilot/trace_28143_c1_TF5.npz`). Sequence:
1. 114.77 s: A opened early (the injected fault), so the cube was unsupported.
2. The cube dropped about 20 mm and came to rest partly on one of B's open fingertips (tip force 0.28 N).
3. 114.81–114.96 s: A7d's window gave B's mean F/T load as 0.507 N against the 0.11 N threshold, so the result was "ok".
4. Before 118.0 s: the cube slid off B and fell about 270 mm (`cube_stand` contacts).
5. 118.75 s: B closed to 4.4 mm on nothing. A2 failed, retried once from H1 (as designed), failed again → SAFE_STOP
   "A2/I1 failed", labelled KNOWN.

What this shows:
- The oracle state equals the expected state (faces unchanged), so KNOWN meets the label's narrow definition. But no
  gripper holds the cube, the controller retried a handoff with A empty, and no rule recognised the drop.
- `missed_detections` is empty because it covers only turn audits, not unsupported steps. The checker's S1 catches
  the miss.
- `INFERENCE`: A7d measures load on B, not that B holds the cube. A cube resting on B's open fingers passes it. TF5
  development (28134, pads vertical) and 28144 dropped the cube clear of B.
- `PROPOSAL`, not decided, robot signals only:
  - (a) An A2/I1 failure after A has already separated → SAFE_STOP, UNKNOWN, no retry. In a normal handoff A never
    opens before B's grasp, so no clean-tour effect is expected; check this on the clean records.
  - (b) Keep A7d armed from A's separation until B's grasp is confirmed, firing on any 0.15 s window below 0.11 N.
  - Neither meets HD's 0.2 s here: (a) would decide at about 118.8 s, (b) when the cube left B (about 1–3 s after the
    drop).

### P-184 verification at `9fa5483` (`seq_dev/p184/`; `FACT`)
P-184 decided (a) and (b) above and excluded carry edge 6. Checks of the changed executor, one run at a time
(`logs/p184_chain.sh`; the chain was paused on 2026-12-10 and only the poisoned independence run was resumed, with
the executor code unchanged since `9fa5483`):
- 28143 TF5 c1 rerun: PASS. The A7d watch fired at 117.35 s in H2_3 as the cube left B; SAFE_STOP UNKNOWN, no retry
  (`49c989a`; the first-version run with a 1.9 s unwatched gap is kept in `seq_dev/p184_v1`).
- Clean-path regression to handoff 5: 29899 c1 and 28129 straddle bitwise prefix-equal to `seq_dev/s4_regress`
  (407 / 421 signal arrays, 0 differences; `874558e`).
- TF2 28131 bitwise prefix-equal to `seq_dev/faults` (120 arrays) and checker PASS (`874558e`); TF5 reruns 28144
  straddle and 28134 c1 PASS and bitwise prefix-equal to their pre-P-184 records (`0e77962`).
- Control-flow independence (`indep_check.py`, D22 prefix to handoff 2, 29899): the d.ctrl hash of the poisoned run
  equals the clean run on all 193,262 physics steps (first difference: none) and all 7 online decisions are equal. The
  poisoned audit recorded 2 missed detections (t0, t2) and `state_matches_expected = False`; the controller did not
  react. Wall time 1,779 s clean, 1,849 s poison. Records `seq_dev/p184/indep/`, log `logs/p184_indep_compare.log`.

### P-185 (1) verification at the merged code `de6b231` (`seq_dev/p185/`; `FACT`)
The seq_tour runner interface, seed guard and audit-only record fields (branch `p185-seqtour`, merged `de6b231`) were
checked as P-185 (1) requires, one run at a time (`logs/p185_chain.sh`). The first attempt was stopped by Claude
Code's memory reaper during 28129 (no record; 29899 kept); the rest ran from the user's own WSL terminal.
- Clean-path regression to handoff 5, bitwise prefix-equal to `seq_dev/p184/regress` (9fa5483): 29899 c1 trace and
  407/407 signal arrays, 28129 straddle trace and 421/421, 0 differences.
- TF2 28131 c1 (retry branch), bitwise prefix-equal to `seq_dev/p184/faults`: trace and 120/120 arrays.
- Control-flow independence (`indep_check.py`, D22 prefix to handoff 2, 29899): poisoned d.ctrl hash equals clean on
  all 193,262 steps, 7/7 decisions equal. The clean run's per-step ctrl hashes and decisions are also identical to the
  P-184 clean run (`seq_dev/p184/indep/indep_clean.npz`): the controller is unchanged by the merge on this path.
- Static, runner, criteria, fault-checker and handoff-pose tests at the end of the chain: pytest exit 0.
- New record fields present (29899 record): `sim_time_s`, `model_audit`, `t0_solved`, `numerical_failures`,
  `t0_observed_state`, per-turn `turn_logs[k].move.observed_state` (3/3), `final_observed_state`,
  `phase_end_core_pose` (58 phases). Per-handoff pose change from it (E9 `criteria.py` and `handoff_pose.py` agree):
  5/5 handoffs 0.019-0.038 mm and 0.06-0.61 deg.
