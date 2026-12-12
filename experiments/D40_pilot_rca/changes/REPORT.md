# D40 RCA — what differs between the earlier runs and the D10 pilot

UNSCORED, post-hoc analysis of the D10 pre-freeze pilot (run code e3fa63b; records at e522e44). Read-only;
numpy/json/git only. Written 2026-12-12 from the analysing agent's report (the agent could not write this file).
Scripts and outputs in this folder: `compare.py` -> `compare.json`, `summarise.py` -> `summary.json`,
`extra.py` -> `extra.json`, `peek_signals.py`, `run.sh <script>` (WSL wrapper).

Labels: FACT, INFERENCE, PROPOSAL.

**Conclusion (INFERENCE):** nothing in the physics or controller changed. One rule did change: A7d became an
online stop after every earlier A->B handoff had run. In the pilot it fired three times on the edge that already had
the smallest margin, with the cube still held. The low loads are newly exposed rather than newly caused.

## 1. Earlier sources (FACT)

Uses the D31 ledger's catalogue and deduplication, so it matches D36 section f. Records carry no commit field; the
commit given is the one that added the records.

| Entry | Records added in | Records | A->B | B->A | Carries | Failures |
|---|---|---|---|---|---|---|
| dev_runs5 | fd7b0e8 | 3 single handoffs | 3 | 3 | 0 | 0 |
| pilot_runs (A1, B1) | c1448ae | 30 single | 30 | 30 | 0 | 0 |
| dev_runs6 | 2d61268 | 5 single | 5 | 5 | 0 | 0 |
| pilot_next | 65b5bfc | 20 single | 20 | 20 | 0 | 0 |
| pilot_tour | acd5e53 | 4 tours | 20 | 20 | 4 | 0 |
| tour_dev6 | 67dd3b7 | 4 tours | 14 | 14 | 2 | 0 |
| turn_smoke / turn_dev3 / turn_dev4 | 6d0552f / 54fbdb5 / 0d06de0 | 1 / 2 / 2 | 0 / 10 / 10 | same | 0 / 2 / 2 | 0 |
| turn_pilot (P-177) | ee514cf | 4 tours | 20 | 20 | 4 | 0 |
| c3 | 8367a50 (code 19abe86) | 2 tours | 10 | 10 | 9 | 0 |
| **Earlier total** | | 77 | **142** (58 single, 84 in tours) | 142 | 23 | **0** |
| D10 pilot | e3fa63b+smoke | 6 tours | 34 | 30 | 22 | 4 A->B, 2 carry ops |

Exposure only, not in the rates: clean reruns to handoff 5 (s4_regress cc87808, p184/regress 874558e,
p185/regress at de6b231) and the fault runs (faults, faultpilot, p184, p185). No other G4 tour runs exist; D32-D38
are offline analyses.

## 2. Code, rule and physics changes up to e3fa63b (FACT)

Diffed: the 52 FROZEN_PATHS, `compile.py`, `planner.py`, `compile_batch.py` and all of `src/`.

- No change to physics or controller files after turn_pilot: tour.py, handoff.py, signals.py, two_arm.py,
  layout.py, hold.py, turn.py, build_model, the E1-E7 loaders, D8 magnets, `cube_physics`, `cube_logic` are
  byte-identical ee514cf -> e3fa63b. The only `src/` change is the new `cube_solve` package (not imported by the
  executor). seq_tour.py is identical de6b231 -> e3fa63b. No changes to magnets, grasp/fuse logic, carry speeds,
  handoff sequence or the A2/I1 bands (54.68-56.18 mm in dev2 and dev3).
- Earlier D26 controller changes (set_B_pads, re-zero/re-centre, receiver feedback, dev3 log-only thresholds) fell
  inside the earlier set (12-04 to 12-06); every tour entry from turn_dev3 on ran the final D26 controller.
- **cc87808 (12-08, P-181/P-182) made A7d an online stop**: SAFE_STOP when the 0.15 s mean of B's tared vertical
  load after A's pad separation is < 0.11 N (UNKNOWN, no retry). R2 and the A2/I1 retry arrived here too. None of
  the 142 earlier A->B handoffs ran with it (`online_rules` null in every earlier rate record). Thresholds, window
  and `mean_N` unchanged since.
- P-184 (e521af9, 9fa5483): A2/I1-with-A-separated stop and the A7d "watch" (not used by the three stops).
- P-185 (c8f1eaa, ecdc647, merged de6b231): runner interface and audit-only record fields.
- Bitwise regression chain: turn_dev4, 19abe86, cc87808, 9fa5483, de6b231 bitwise equal to handoff 5 on 29899 and
  28129 (identical ctrl hash over 193,262 steps).
- Record fields: `signals_thresholds` dev2 up to turn_dev4, dev3 from turn_pilot; `stop_mode` robot-signals-only
  from cc87808; `rezero`/`recentre`/`fuse` true in turn_pilot, c3 and the pilot; `model_audit` clean (pilot only);
  magnet counters 0 everywhere; `max_near_tilt_deg` peaks 2.60 in the pilot vs 2.39 earlier.
- An offline A7d re-implementation reproduces the pilot's online `mean_N` to 4 decimals (33/33).

## 3. Conditions that line up with the failures

All three A7d stops are on one receive edge, **E_z**: A->B receive with A at COAX-p97:n+z:y-y and B at
c1:n+x:y+z, pads along z, always right after a carry into n+z:y-y.

| Group | A7d mean B load (N) | Below 0.11 N |
|---|---|---|
| Earlier E_z, 17 deduplicated | 0.216, 0.258, 0.279, 0.334, ... up to 1.08 | 0 |
| Pilot E_z, 8 | -0.648, -0.617, 0.064 (stops), 0.271, 0.340, 0.599, 0.870, 0.872 | 3 |
| Earlier other edges | min 0.323 | 0 |
| Pilot other edges | min 0.281 | 0 |

- The P-182 calibration minimum (0.216 N) and the next two lowest earlier values are all on E_z: margin about
  0.1 N there.
- E_z was not used more often (24 % of pilot A->B handoffs vs about 20-30 % earlier); its values are lower.
- The record audit shows the cube was never unsupported in the three stops: `unsupported_steps` 0 through
  SAFE_STOP, `first_unsupported_t` null, `min_support` >= 1.
- Two stops read strongly negative (-0.62, -0.65 N; B pushed up, not unloaded), with about -1.9 N on B before
  separation. F5 drop faults read -0.03 to 0.01 N. Earlier rate runs never went below -0.85 N before separation.
  The only matching signature is tour_dev2 defect run 29890 k5 (-1.45 N before, mean -0.02 N), whose defect was
  B's pad axis not restored after the carry — a lead, not a finding.
- Arm-A IK branch and preceding ops: s28150 k5 and s28148 k7 use the D22 branch (Q2; 13 earlier runs, min 0.216 N)
  in a never-run context: b_receive n-x:y+y -> a_receive n-y:y+z -> turn B at +y -> carry n-y>n+z. Earlier Q2
  receives followed turn R at +y after b_receive n+y:y+z, or no turn. s28147 k13 uses Q7 (once before, 0.886; in
  the pilot 0.34, 0.60, 0.87, 0.064). Q6 read low both times (0.279, 0.271). Q13 is new.
- Tour length: earlier tours had <= 10 handoffs, k <= 9, <= 409 s simulated; the pilot reached 16 handoffs, k 15,
  544 s, with 7 A->B handoffs at k >= 11 (never before). Two of three stops (k 5, 7 at 146 s, 223 s) are inside
  earlier coverage, so accumulation is not needed to explain them; only k13 at 470 s is beyond it.
- Offsets at the failing handoffs are inside earlier ranges (B_target_offset 0.43-0.70 mm), except the largest
  fuse `new_minus_old` 3.2 mm in s28147 vs <= 2.48 mm earlier.
- s28149 carry: edge n-y:y+z > n-x:y+y (branch 0/1) ran 16 times before without loss; 11 times in the pilot with
  one loss — exposure doubled, not a new edge. (Root cause now established separately: `../carry_s28149/REPORT.md`,
  a joint-3 wrap mismatch.)

## 4. Environment and runner path (FACT)

- Same host as all earlier runs (Ryzen 7 250, WSL2 6.18.58.1, mujoco 4.0.1, numpy 2.5.4, scipy 1.18.1,
  python 3.12.3).
- Start 1 (e3fa63b) ran s28145 and was killed by design; start 2 ran at HEAD 44f2bd0 with frozen paths identical to
  e3fa63b and plan SHA-256s matching the committed plans (a01ce92). Each tour runs in a fresh spawned process
  (`max_tasks_per_child=1`).
- Load does not line up: s28146 ran at load about 9.2 with 6.9 GB free and passed; all four failing tours ran at
  load 1.0-1.1 with 13.5 GB free.
- Logs: only the known two_arm.py:356 empty-prefix warning and a semaphore warning at the killed start;
  `numerical_failures` empty.
- Determinism: wall-clock only in `wall_s`; RNGs seeded; `scored_tour` calls the same `run()` as the CLI with CLI
  defaults; OMP/BLAS threads 1. Untested gap: no full tour compared bitwise between runner and CLI (regressions ran
  on the CLI to handoff 5 only).

## 5. Base rates (post-hoc, unscored; Fisher one-sided)

| Comparison | Pilot | Earlier | p |
|---|---|---|---|
| A->B failures, all reasons | 4/34 | 0/142 | 0.0012 |
| A7d stops only | 3/34 | 0/142 | 0.0067 |
| A7d fires: pilot online vs earlier tour handoffs recomputed offline | 3/34 | 0/71 | 0.032 |
| E_z only, load < 0.11 N | 3/8 | 0/17 | 0.024 (exact rank-sum on E_z loads: 0.043) |
| Failing carry ops | 2/22 | 0/23 | 0.23 |
| Cube unsupported in a carry | 1/22 | 0/23 | 0.49 |

If every A->B handoff shared one failure probability, 0/142 then >= 4/34 has probability <= 2.8e-4 (at p = 0.024);
for the three A7d stops alone <= 1.7e-3. Caveats: tests chosen after seeing the data; the sets are not exchangeable
(58 earlier handoffs are single handoffs at the start grasp, none on E_z, none ran A7d online; the pilot's 34 are
clustered in 6 tours). Comparisons respecting the rule change and the edge give p = 0.02-0.04.

## 6. Conclusion (INFERENCE)

1. Physics, magnets, grasp/fuse logic, carry speeds, the handoff sequence and thresholds did not change
   (byte-identical files, bitwise chain). Confidence high.
2. The one change that matters: A7d became an online stop (cc87808, P-182) after the earlier runs. Recomputed
   offline it would not have fired on any earlier tour handoff (0/71), so 0/142 is genuine, but only 17 clean E_z
   receives stood behind its 0.1 N margin. In the pilot all three stops came on E_z with the cube still supported —
   false drop alarms by the rule's own definition. Confidence high that these were A7d decisions on E_z with the
   cube held; medium that they were false alarms rather than early signs of a real loss.
3. The low and negative loads are newly exposed, not newly caused (medium): E_z already had the least margin, and
   the pilot ran it in contexts never run before. The two Q2 stops match the tour_dev2 pad-axis-defect signature.
4. The s28149 carry loss: see `../carry_s28149/REPORT.md` (a compiler joint-wrap defect exposed by a posture pair
   never run before).
5. No evidence the environment or runner path contributed; the CLI-vs-runner gap remains untested.

## 7. Proposals (not run)

- Runner check: rerun s28150 (about 1,750 s wall) on the CLI at e3fa63b and compare bitwise with the pilot record
  up to k5; then rerun the same prefix with A7d log-only in a development copy to see whether B keeps the cube.
- Offline A7d variants: replay variants on the recorded releases (`compare.json`) to find one that separates the
  pilot stops from real drops (F5 faults). Any change is a P-182 amendment for the user.
- For the A7d analysis: compare B's pad axis, J7 roll and contact forces at E_z in s28148/s28150 against
  turn_pilot k5 and tour_dev2 29890 k5.
