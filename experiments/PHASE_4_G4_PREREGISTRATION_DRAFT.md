# Phase 4 (G4) Pre-registration DRAFT: multi-move bimanual autonomy on random six-move sequences

**Status: DRAFT PROPOSAL — NOT IN FORCE; needs user decisions, reviews and a freeze (as G2).**
- **2026-12-08: §9's D1-D11 answered by the user (P-183).** All as recommended in §9, except D1: (b), exclude edge 5,
  after the offline investigation in `experiments/D28_g4_planner/EDGE5_CORE_ROTATION_NOTE.md`. The body below is not yet
  revised to match; still NOT IN FORCE (code of §10, reviews and freeze outstanding).
- Written 2026-12-08 as P-178 step (5). Documents only: no simulation was run for this draft, no code, frozen file,
  README or DECISION_LOG entry was changed, and no seed is approved by it.
- Nothing here is scored. Everything marked `PROPOSAL` needs the user's decision. Placeholders marked
  **[pending step-4 results]** cannot be filled until the step-4 fault development and fault pilot (P-181) are finished
  and reported.
- Before it can be in force (as G2, `experiments/PHASE_2_G2_PREREGISTRATION.md` status block): the open decisions of §9
  answered; the code of §10 written and tested; review rounds until "ACCEPTABLE AS IS"; the user's approval recorded in
  `docs/DECISION_LOG.md`; a freeze commit.
- Gate: `docs/VALIDATION_PLAN.md` G4 (lines 74-82). **Pass line:** "independent multi-move autonomous demonstrations
  with reproducible state traces." RL is not part of this gate (P-168 R-3; `experiments/PHASE_4_G4_RL_PLAN_PROPOSAL.md`).
- **Labels:** `FACT` (from a record, code or approved decision; source path given), `INFERENCE`, `ASSUMPTION`,
  `PROPOSAL`. No number below is a validated result.

## 0. Disclosure (read first)
1. **Everything below was designed after unscored development on the same simulator** (`FACT`): the D26 handoff
   pilot and tours (P-169 to P-177; `experiments/D26_handoff_pilot/README.md`), the D28 planner feasibility, coverage,
   compiler and 3c tours (P-178 to P-180; `experiments/D28_g4_planner/README.md`) and the step-4 executor and checks
   (P-181, P-182). Only the scored block proposed in §3.4 would be independent of the design.
2. **The evidence for random planner sequences is two tours** (`FACT`, D28 README "3c result";
   `results/c3/analyze_c3.json`): 28128 (c1, `U' D R2 B' R2 B2`) and 28129 (straddle, `U R' B' D2 U F`), each 10/10
   handoffs, 6/6 turns passing the oracle and G2's per-move checks, final state as expected, no safe stop, 0
   unsupported steps, no judged contact, 134-135 min wall. Each of the 8 new edges ran once or twice. The fixed D22
   tour adds 4 fresh pilot tours (28124-28127, `D26_handoff_pilot/README.md` step-3 pilot) and development tours on
   used reserve seeds (turn_dev3: one turn each; turn_dev4: six turns each).
3. **Scored tours will mostly be longer and less tested than the run tours** (`FACT`,
   `results/compile_batch_k8_L6.json`): over 100 compiled six-move plans, handoffs 10-16 (mean 13.44) and reorients
   3-8 (mean 5.15); both 3c tours had 10 handoffs. 48 of the 100 plans choose a non-first IK alternative at one step or
   more (`branches` > 0). Simulation has run one such step and one unwound transit (28129; D28 README 3c table).
   `INFERENCE`: untested arm postures are the largest known source of risk for a scored failure.
4. **Thinnest judged margin known today** (`FACT`, `results/c3/analyze_c3.json`, 28129 turns t2 `R'` and t4 `B'`, new
   edge 5): core rotation in arm A's grip 1.973° and 1.975° against G2's per-move limit `CORE_ROT_MOVE_DEG` = 2.0°
   (`D18_two_arm_m7/two_arm.py:105`), 98.7 % of the limit. The next highest in 3c is 1.389° (28128, `B2`). Edge 5 ran
   only on the straddle hold. This is open decision D1 (§9).
5. **Step 4 is not finished** (`FACT`, 2026-12-08): the executor (`cc87808`), the clean-path regression and the
   control-flow independence check (`2b07614`) are committed; fault development on 28130-28134 is in progress
   (uncommitted outputs exist in `seq_dev/faults/`; none is used here); the fault pilot on 28135-28144 has not run.
6. **`ASSUMPTION`s carried from G2** (`PHASE_2_G2_PREREGISTRATION.md` §0.6) all apply: M7 clearance and magnet law,
   pad friction and compliance, the F/T sensor model and noise, Menagerie joint parameters, collision geometry only at
   the fingertip boxes. Added for G4: the F/T force noise of 0.1 N per sample assumed by HD §3 and the A7d basis
   (`STEP4_FAULT_BLOCK_PROPOSAL.md` §7).
7. **Simulation only.** Nothing here establishes sim-to-real transfer.

## 1. Question and mapping to VALIDATION_PLAN G4
**Question (`PROPOSAL`):** with the classical controllers frozen at the step-4 configuration, does the bimanual
system execute randomly drawn six-move sequences, planned over D22's checked grasp graph and compiled offline, with
every turn, handoff and reorient correct and traced, and does it answer injected faults with a bounded retry or a
safe stop decided from robot signals only?

| G4 item (`docs/VALIDATION_PLAN.md` lines 76-80) | Measurement / criterion (`PROPOSAL`) | Evidence today (`FACT`) |
|---|---|---|
| 1. Unique cube/orientation/arm frames; no ambiguous notation | `tests/test_g4_frames.py` frozen and run with 0 skipped; every scored turn's observed move equals the commanded move (§5.2) | 26 tests (commit `dcc9db0`); they pin D22 and D26 `tour.py` tables, not `compile.py` output (§11 item 7) |
| 2. Planner generates only feasible, collision-checked actions | every op of every scored plan passes `compile.py`'s static checks (recorded clearances); executed with no judged contact (§5.2, §5.3); plan and compile failures counted and reported (§3.3) | 1000/1000 plannable (`results/feasibility.json`); 100/100 compiled (`results/compile_batch_k8_L6.json`); static only, no dynamics in the planner |
| 3. Regrasp, support transfer, role swap without teleportation | every handoff and reorient: 0 unsupported steps, empty edit audit, clean model audit, no judged contact (§5.1, §5.3). Role swap = holder swap (P-168 D-6); **"turner/stabiliser swap not demonstrated" is stated with any result** | 3c and step-3 pilot tours: 0 unsupported steps |
| 4. Physical/logical continuity across multiple nonparallel moves | per-turn oracle (observed = commanded, state = expected), final state = symbolic expectation, end misalignment (§5.2, §5.4). `FACT` (code, `src/rubiknetic/cube_logic/scramble.py`): `random_scramble` forbids a repeat of the same face and an X, opposite-X, X pattern, so every six-move draw turns faces on at least two axes | 3c: 12/12 turns, final states as expected |
| 5. Failed manipulations -> bounded retry/replan/stop, no hidden reset | fault block TF1-TF5 (§4, §5.5); robot-signal-only control flow with the oracle as audit (P-181 R1); control-flow independence check at the frozen code; edit audit; missed detections zero-tolerance | step-4 independence check PASS on a prefix (D28 README "Pre-fault checks"); fault results **[pending step-4 results]** |
| Pass line: reproducible state traces | every record with its trace and signal files, hashed in the ledger; a post-run bitwise re-run of a pre-listed subset (§7.6) | clean-path prefix regression bitwise equal (`cmp_prefix.py`, D28 README) |

Replanning after a failure is not part of G4 (P-181 Q3): item 5 is addressed by "retry" (TF1) and "stop" (TF2-TF5).

## 2. System under test (to be frozen; `PROPOSAL`)
- Executor `experiments/D28_g4_planner/seq_tour.py` at the step-4 code (`cc87808` or its successor at the freeze),
  with D26 `handoff.py`, `signals.py` (`ACTIVE = "dev3"`), `tour.py`, G2's `two_arm.py`/`layout.py` and the G3/B1c
  start code it imports (`FR`, `fresh_check_b1c/fresh_run.py`). Start: B1c's start (P-163; D26 README "Adaptations").
- Controller settings as approved: P-169 (aniso giver stiffness, `clff` re-grasp, F4 adaptation), P-170 (H3 torque
  nulling), P-171 (A5-tau on 0.1 s means), P-176 (receiver feedback, holder re-centre, dev3), P-177 (dev3 active),
  P-181/P-182 (robot-signal stops; R2, A7d online). Grip 20 N, G2 fingertips, magnets on and counted per step.
- Planner `planner.py` (coax families) restricted to the eligible edge set of §3.1; compiler `compile.py`
  (depth-first over A's IK branches with unwound ±2π variants, 15 mm transit / 10 mm carry thresholds).
- The exact frozen path list is set by coverage tests as in G2 §6 (every loaded module and every opened file frozen or
  a hashed artifact). Not yet written (§10).

## 3. Task distribution
### 3.1 Eligible sequence set (`FACT` basis, `PROPOSAL` rule)
- `FACT` (P-179 (3a); `results/coverage_coax_L6.json`): with the 12 edges D26 has run plus the first k = 8 unrun edges
  of the greedy order, **1000/1000** six-move draws (seeds 178000-178999) are plannable; the excluded fraction on that
  draw is **0/1000** (D28 README: 95 % upper bound about 0.3 %). The 8 edges are 4 new turn sweeps (reverse and half
  turns at the two ±y turn poses) and 4 new reorients of A; none is a new handoff.
- `FACT` (`results/c3/analyze_c3.json` `union`): all 8 edges executed and passed in 3c.
- **Eligible set (`PROPOSAL`):** six-move sequences from `random_scramble(6, ·)` that the planner can plan using only
  those 20 edges, coax grasps, start state solved. The excluded fraction is reported for the scored draws (§3.3).
  If D1 (§9) excludes edge 5, the coverage must be recomputed offline with 19 edges before the freeze (not computed
  today).
- **Update (P-183 D1, P-184 (1); 2026-12-09):** edges 5 (turn COAX-p97:n-y:y+z / COAX-c1:n+y:y+x, prime; core rotation
  1.973/1.975° against 2.0°) and 6 (reorient A COAX-p97:n+y:y+z → n-x:y+y; arm-stand contact in 4 of 6 runs, fault pilot)
  are **excluded**. The allowed set is the 12 run edges plus greedy ranks 1-4, 7 and 8 (18 edges). `FACT`
  (`D28_g4_planner/results/coverage_x56_533000.json`, planner only): on the scored draws 533000-533999 this set plans
  **1000/1000**, with mean 14.57 handoffs and 5.87 reorients per sequence (max 18 and 10). With edges 5 and 6 kept, the
  figures are 13.39 and 5.19. Edges 5 and 6 and the reasons for excluding them are disclosed with any G4 result.
  Still to do: the exclusion makes no claim about other unrun (edge, hold) combinations. Edge 6's contact was seen on
  both holds, and 3c had run it on one hold only.

### 3.2 Holds and grasps (`PROPOSAL`)
- Coax grasp families only (P-179 (1)).
- Both of B's receive holds, c1 (14 mm insertion) and straddle (25 mm) (`handoff.py:236` `HOLDS`), alternated by
  trial index so each hold gets half of each block. P-168 D-2 said "prefer C1 if margins are similar"; both ran
  without failure in the step-3 pilot and 3c, but edge 5's margin was seen on straddle only (decision D9).

### 3.3 Drawing and compiling sequences (`PROPOSAL`)
1. Trial i with seed s_i draws its sequence as `random_scramble(6, s_i + 500000)` (independent symbolic generator,
   `src/rubiknetic/cube_logic/scramble.py`, NumPy `default_rng`; the offset mirrors G2's `default_rng(seed + 500000)`).
   The start offset and misalignment come from `TR.start_draw(s_i)` as in the development tours.
2. **All scored plans are planned and compiled before the freeze** (static kinematics only; no simulation of a scored
   plan before the scored run). Each compiled plan becomes a hashed artifact in the manifest with its seed, sequence,
   cost, chosen branches and minimum clearances.
3. A draw that the restricted planner cannot plan is **excluded** (outside the eligible set). A draw that plans but
   fails to compile is a **compile failure** (taxonomy `PLANNER_FAILURE`). Neither is silently replaced: the trial
   takes the next draw `s_i + 500000 + 1000·r` (r = 1, 2, ...), and every skipped draw is listed in the manifest with
   its reason. Both counts are reported against the 1000 and 100 static draws above.
4. **Stop rule:** if more than **[D6: threshold]** of the draws needed for the scored list are excluded or fail to
   compile, the pre-registration does not freeze; the result is reported to the user. `INFERENCE`: static evidence so
   far (0/1000 excluded, 0/100 compile failures) predicts few or none.
5. Compile cost (`FACT`, D28 README 3b): median 799 s per plan on 11 workers.

### 3.4 Seeds (`PROPOSAL`; **needs user approval**; nothing approved here)
- **Proposed scored block: 33000-33999** (clean tours from 33000, fault tours from 33500; exact sub-blocks set with
  the sample size, D3). Sequence draws then use 533000-533999 (+1000·r for replacements).
- **Checked (2026-12-08):**
  - `docs/DECISION_LOG.md` ranges: 28100-28199 (P-174, P-180; 28124-28127 step-3 pilot; 28128-28129 3c; 28130-28134
    fault development; 28135-28144 fault pilot; the whole block is "not eligible for the G4 pre-registered block",
    P-180), 29500-29699, 29800-29899 (D26), 29900-29902, 30000-30999 (G2 scored), 40000-43099 (G3 reserved),
    50000-50999 sub-blocks (G3 pilots, 50752-50791 and 50832-50871 held out).
  - `experiments/PHASE_3_G3_PREREGISTRATION.md` seed table: 100000-209999 training ranges, 40000-43999 evaluation,
    **44000-49999 G3 reserve "unassigned"** (left alone here).
  - `experiments/PHASE_3_B1_REVALIDATION_PLAN_DRAFT.md`: **31000-32999 proposed/reserved** for the B1c re-validation
    (draft, not decided; left alone here). D16 used 21000-21003. G2's random sequences used 530320-530339.
  - D28 planning draws 178000-178999 (offline symbolic draws only).
  - Text search of tracked `.md/.py/.sh/.txt` files and tracked `.json` records for 33xxx seeds (`_s33…`,
    `"seed": 33…`, ranges): none found; 533xxx: none found. Hash strings were excluded by hand. To be repeated and
    recorded at the freeze, as G2 §6.
- **Pre-freeze pilot seeds (decision D10):** 28145-28199 are unused as far as the D28 README records; P-180 approved
  them for 3c development only, so any use needs approval.

## 4. Conditions and blocks (`PROPOSAL`)
| ID | Trials | Seeds | Kind | Scored |
|---|---|---|---|---|
| G4-1 | N_clean random six-move tours, full plan, half c1 / half straddle | from 33000 | clean tour | yes |
| G4-2 | TF1 x n_TF1: first-attempt receiver miss at a B receive after >= 1 turn; tour continues to the end of the plan | from 33500 | fault | yes |
| G4-3 | TF2 x n_TF2: receiver miss on both attempts -> SAFE_STOP, KNOWN | | fault | yes |
| G4-4 | TF3 x n_TF3: B's turn grasp at G2's two_layer depth (0.025 m) -> jam_stop | | fault | yes |
| G4-5 | TF4 x n_TF4: B opens mid-turn -> R2 | | fault | yes |
| G4-6 | TF5 x n_TF5: A opens before B closes -> A7d | | fault | yes |
| G4-7 | throughput: real-time factor and wall time per record | – | – | reported only |
| G4-8 | reproducibility re-run of a pre-listed subset (§7.6) | same seeds | re-run | judged as integrity |

- Fault definitions as `STEP4_FAULT_BLOCK_PROPOSAL.md` §3 and P-181 Q3, with A7d in place of A7e (P-182). Faults are
  on controller targets or parameters only, never on cube state.
- **Fault placement (`PROPOSAL`, decision D7):** each fault tour runs its own drawn six-move plan; the fault is
  injected at the first operation of the fault's kind after the first completed turn (the rule the development
  assignment used: op 2 or op 4 of `seq_178000`, D28 README step 4).
- **Fault block sizes: [pending step-4 results].** Sizing rule (`PROPOSAL`): n_TFk >= 2 for every fault (G2-7's n = 2
  per negative case; the step-4 pilot's 2 per fault, P-181 Q4), raised to **[pending]** only if the step-4 pilot shows
  that a detection margin (timing against HD's 0.2 s for TF5; jam stop angle for TF3; R2 delay for TF4) is closer
  than **[pending]** to its limit. If any step-4 pilot tour fails its signal, the fault block is not sized; the
  failure returns to the user first (P-177 (2) practice). As in G2 §4.3, n = 2 shows that detection works on two
  instances, not a detection rate.

## 5. Criteria (stated before any scored data; `PROPOSAL`)
The worker records raw values; an independent verdict script (§7.5) recomputes every criterion from them with its own
copy of the limits. **A trial passes only if all apply.** Zero tolerance wherever G2 used it.

### 5.1 Integrity (every trial; as G2 §4.1)
- no harness exception, numerical failure, edit-audit violation (`audit_violations` empty), or model-audit finding
  (no actuator of any transmission, tendon, equality constraint or gravity compensation acting on a cube body);
- magnets: `magnets.steps` > 0, `steps_without_magnet_force` = 0, `steps` = `sim_steps` = round(sim_time / 0.0005);
  largest near-pair tilt <= 5°; no near perpendicular pair. (`FACT`: 3c records 0 steps without force, tilt 2.39° and
  1.76°; `analyze_c3.py` did not judge these, §11 item 4.)
- the cube is solved at t0; the start contacts and pre-t0 checks pass (G2's stand-drop shift <= 1 mm, t0 offset <= 3
  mm; these are the `void_reasons` of `fresh_run.py:39`). How a failed start is counted is decision D5.
- every planned operation is recorded, or the record shows an online stop that the fault rules allow.

### 5.2 Every turn (G2 §4.1 per-move table, applied in the tour)
| Check | Limit | Source |
|---|---|---|
| Oracle: observed move = commanded; state = symbolic expectation | exact | `seq_tour.turn_audit` `ok_oracle` |
| Turn error | <= 2° | G2 |
| Non-target drift | <= 1° | G2 |
| Cubie-cubie penetration | <= 0.5 mm | G2 |
| Causality; drive impulse sign | as G2 | `ok_causal`, `ok_drive` |
| Roll-back rotation <= 1° and state unchanged | as G2 | `ok_rollback` |
| Contacts: non-fingertip robot-cube, arm-arm, robot-table, robot-stand, robot-block, cube-stand | none | G2 |
| Core slip relative to arm A's gripper | <= 1 mm | G2; **recorded (`core_slip_mm`) but missing from `seq_tour`'s `ok_all`** (§11 item 3) |
| Core rotation relative to arm A's gripper | <= 2.0° (`CORE_ROT_MOVE_DEG`) | G2; see D1 |
| Guard stop (`jam_stop`) or R2 in a clean tour | none | P-181 |

### 5.3 Every handoff and reorient (`PROPOSAL`, from HD §2.2/§6.4 and P-169)
- support continuity: 0 unsupported steps in every phase (`unsupported_steps_total` = 0, `first_unsupported_t` null);
- no judged contact in any phase (integer contact counts zero), cubie penetration <= 0.5 mm;
- online decisions: A2/I1 retries at most 1 per handoff and 3 per tour; in clean tours, see D4;
- no A7d drop decision in a clean tour (a SAFE_STOP in a clean tour fails it);
- cube pose change relative to the receiver <= 1 mm / 2° per handoff (HD §6.4 signal 1): **not a field of the
  seq_tour record today** (§11 item 5); judged only if computed from the trace before the freeze (D8);
- a reorient passes when it completes with no judged contact and no unsupported steps in its phases (the 3c rule;
  there is no per-reorient oracle, but the next turn's oracle and the final state check that no layer moved).

### 5.4 Tour level (clean tours)
- all planned operations completed; no SAFE_STOP; no missed detection (`missed_detections` empty);
- final state valid and equal to the symbolic application of the drawn sequence, recomputed by the verdict script from
  the move string (not only the executor's `state_matches_expected`);
- every cubie's misalignment at the end <= 4° (`residual_end_max_deg`; G2's end limit). `FACT`: 3c 0.44° and 0.78°;
- reported, not judged: world offset per stage (no criterion registered, D26 README step-3 pilot), dev3 log-only
  fires, A3 realignment, hanging-layer measures (HD §2.4), per-handoff time and retries, real-time factor.
- G2's trial-level totals (core slip 2 mm, rotation 2° relative to arm A) do not carry over: the cube changes holder.
  Reported per holding segment (D8).

### 5.5 Fault tours (signals of `STEP4_FAULT_BLOCK_PROPOSAL.md` §4 as read by `analyze_faults.py`, D28 README)
- S1 decision: the expected decision (§4 table) made by the named robot-signal rule at the faulted operation, confirmed
  by the audit; TF4 must be stopped by R2 (`jam_stop` alone fails), TF3 passes on `jam_stop` (alone or with R2);
- S2 bounded: <= 1 retry per handoff, <= 3 per tour; after a SAFE_STOP only the stopped operation's retreat and one
  SAFE_STOP settle follow;
- S3 no reset: `audit_violations` empty (plus §5.1);
- S4 holding: 0 unsupported steps after the decision and in SAFE_STOP (TF5 exempt);
- S5 state label: KNOWN only for an A2/I1 stop with `state_matches_expected` true; UNKNOWN when `jam_stop`, R2 or A7d
  fired;
- S6 (TF1): exactly one retry at the faulted handoff, then the rest of the tour passes every §5.2-§5.4 criterion;
- integrity §5.1 for all; cubie penetration <= 0.5 mm judged (`analyze_faults.py` reports it only, §11 item 4);
- reported only: detection times (TF3 from TURN start, TF4 from B's opening, TF5 against HD's 0.2 s).

### 5.6 Verdict (as G2 §4.4)
- **INVALID**: any G2 §4.4 cause (no manifest, unparsable record, ledger mismatch, unlogged or foreign files, any
  `*.json.tmp`, inconsistent start log, frozen path differing from the manifest commit or dirty, trial list differing
  from the registered list, artifact SHA-256 mismatch incl. every compiled plan, record metadata mismatch, stored pass
  differing from the independent recomputation), plus a failed reproducibility re-run (§7.6).
- **INCOMPLETE**: a manifest trial without a record; after the last allowed start, NOT PASSED.
- **PASS**: every scored trial passes (zero tolerance).
- **NOT PASSED**: otherwise.
- **Reported:** one-sided 95 % Clopper-Pearson upper bound on the per-tour failure rate of G4-1 (G2's form:
  `E8_scored_g2/G2_REPORT.md` reports 0/100 as 3.0 %); per-turn and per-handoff maxima; the excluded and
  compile-failure counts; G4-7.

## 6. Sample size and compute
**Basis (`FACT`):**
- measured wall per full six-move tour: 134-135 min (3c, two tours in parallel, 10 handoffs each);
  `D26_handoff_pilot` step-3 pilot 95-102 min (fixed tour, two at a time);
- wall model (`INFERENCE`, D28 README: 375 s per handoff or reorient, 470 s per turn) over the 100 compiled plans:
  mean 163 min, range 128-191 min per tour;
- runs were moved to one at a time on 2026-12-08 for memory (`logs/s4_faults_seq.sh` comment: "one at a time (user
  2026-12-08: memory)"); the laptop is shared with another project (G2 pilot 4 had ENOMEM retries with other WSL jobs,
  G2 §6);
- P-168 R-5 caps classical G4 pilots and RCA at about 5 compute days (the scored run is not named there).

**Zero-failure design (`PROPOSAL`):** PASS requires 0 failures in N_clean tours. With 0/N the one-sided 95 % upper bound
on the per-tour failure rate is 1 − 0.05^(1/N) (rule of three: 3/N). Per-turn and per-handoff bounds would assume
independence that tours do not have (shared cube, shared start, one F/T guard-noise stream, §11 item 9); they are
reported as descriptive counts only.

| Option | N_clean (c1 / straddle) | Upper bound 0/N (rule of 3) | Turns / handoffs (`INFERENCE`, mean plan) | Clean-tour wall, serial (`INFERENCE`, model mean) | With 2 in parallel, if memory allows (`INFERENCE`) |
|---|---|---|---|---|---|
| A | 10 (5/5) | 25.9 % (30 %) | 60 / about 134 | about 27 h | about 14-16 h |
| B | 20 (10/10) | 13.9 % (15 %) | 120 / about 269 | about 54 h (2.3 days) | about 27-30 h |
| C | 30 (15/15) | 9.5 % (10 %) | 180 / about 403 | about 82 h (3.4 days) | about 41-45 h |

- Plus the fault block: [pending step-4 results]. `INFERENCE` (`STEP4_FAULT_BLOCK_PROPOSAL.md` §5): a tour stopped at
  its fault takes about 0.5-1 h; TF1 runs to the end of its plan (about one clean tour).
- Plus resumes (one tour lost per interrupted worker, up to about 3 h each), the pre-freeze pilot (D10) and the
  reproducibility re-run (§7.6).
- **Recommendation (`PROPOSAL`): option B.** It gives 120 scored turns and about 270 handoffs over 20 distinct random
  sequences, balanced over holds, for about 2.3 days serial. A is a demonstration with a weak bound; C costs about 3.4
  days before faults and, with the pre-freeze pilot, would exceed the R-5 order of magnitude. G4's pass line asks for
  demonstrations, not a rate; the bound is reported, not claimed as a success rate.

## 7. Run integrity (`PROPOSAL`; as G2 §6 unless stated)
### 7.1 Runner and records
- A new scored runner (`experiments/E9_scored_g4/run.py`, name `PROPOSAL`) with G2's procedure: `FROZEN` flag, empty
  `results/`, atomically linked `MANIFEST.json` (trial list with seed, hold, sequence, plan file and its SHA-256, fault
  and fault op; environment; frozen paths; commit; artifact SHA-256s: robot model, calibration, meshes, magnet table,
  V3 records, every compiled plan), `STARTS.txt` with each resume plan logged before it is applied, `LEDGER.txt` with
  one SHA-256 line per record file, records written by the parent only (temporary file, fsync, `os.link`).
- `FACT` (code): `seq_tour.py` writes its record with `write_text` and refuses seeds outside 29875-29899 and
  28100-28199 (`SEEDS_OK`). Both need changes before a scored run.
- **Record schema:** the seq_tour record (`seq_tour.py:86-99, 823-836`: seed, hold, t0, void, plan meta, moves, ops,
  online rules, fault, safe_stop, missed_detections, retries, A7d_log, turn_logs with raw G2 values and `ok_*`,
  handoff_logs, stages, phases, online_decisions, first_unsupported_t, unsupported_steps_total, state_valid_after,
  state_matches_expected, magnets, audit_violations, residual_end_max_deg, wall_s) **plus** experiment, trial ID,
  scored/smoke, manifest commit, the start's HEAD, sequence draw seed and replacement index r, plan SHA-256, load
  average, free memory, peak RSS, and a failure reason from the VALIDATION_PLAN taxonomy. The trace and signal
  `.npz` files of each record are ledgered with it.

### 7.2 Void starts
A start failing the pre-t0 checks (`void_reasons`) is handled by decision D5. `FACT`: no void start in D26's 65 pilot
trials (P-172) or the two 3c tours; B1c's cage start had 16/140 voids in G3's start distribution (P-160), which is not
the D26 start.

### 7.3 Interruptions and resume (as G2 §6)
- One tour per spawned process; settings never carry over.
- Any exception before the first control step is a load error: retried in the same worker at most 3 times, then an
  interruption, never a failing record. After it: MemoryError, OSError, a broken pool are interruptions (exit 3); any
  other exception is a failing record.
- At most 5 resumes (6 starts); still INCOMPLETE after that is NOT PASSED. A code fix needs a new revision, review,
  freeze and a fresh run in an empty folder.
- Before a resume, leftover workers are stopped; in-flight temporary files of manifest trials move to `_interrupted/`;
  records without a ledger line are reconciled; every start logs the records present.
- No other WSL jobs during the run (the other project's processes included); the runner refuses to start with less
  free memory than **[measured peak RSS per tour x workers + margin; to be measured before the freeze]**.

### 7.4 Integrity checks in the verdict
As G2 §4.4 and §6: read-only, deterministic, may be re-run; a file-read INVALID must reproduce; every verdict run kept
as `verdict_runs/VERDICT_<UTC time, microseconds>.md/.json` in exclusive-create mode.

### 7.5 Independent analysis
- The verdict script imports nothing from the executor (`seq_tour`, `handoff`, `signals`, `two_arm`), holds its own
  copy of every limit (a test checks the copies agree), recomputes each criterion from raw record values rather than the
  stored `ok_*` flags, and recomputes the expected final state from the move string with `cube_logic`.
- It is written from this text and the record format, not from the executor's logic, as `analyze_faults.py` was (D28
  README step 4), and gets synthetic tests incl. tamper tests (as G2 review 1 item 4).

### 7.6 Reproducible state traces
- `PROPOSAL`: after the scored run, re-run 2 pre-listed scored trials (one clean per hold) in a separate folder at the
  frozen commit and require the trace and every signal array to be bitwise equal (`cmp_prefix.py`). A mismatch makes
  the run INVALID (the pass line requires reproducible traces).
- Before the freeze, `selfcheck`: physics identity of a prefix against committed records (the step-4 regression
  against turn_dev4 29899 and 3c 28129 is the model; D28 README "Pre-fault checks").

### 7.7 No hidden reset (evidence)
- edit audit and model audit per record (§5.1); magnet step counting (§5.1);
- `indep_check.py` re-run at the frozen code (`FACT` at `2b07614`: d.ctrl hash identical on 193,262 steps, 7 online
  decisions equal, with every audit reader corrupted);
- a static test for `seq_tour.py`'s controller functions (`on_sample`, `step_hooked`, `b_receive`, `a_receive`,
  `turn`, `carry`, `recentre`), as `tests/test_d26_handoff.py::test_tour_controller_paths_never_name_cube_state`
  does for `tour.py`. `FACT`: no such test exists for `seq_tour.py`; `indep_check.py` states it cannot see a direct
  read of cube arrays inside control code.

## 8. Monitor thresholds in force (`FACT`, as approved; none retuned after the freeze)
| Rule | Status | Setting | Source |
|---|---|---|---|
| A2 / I1 | online | dev3 band apB [54.68, 56.18] mm, apA [55.01, 56.51] mm, `witness` 0.3; one retry from H1 per handoff, at most 3 per tour; second failure SAFE_STOP, KNOWN | `signals.py` dev3, P-169 (1), P-181, `seq_tour.py` `RETRY_MAX_TOUR` |
| jam_stop | online | wrist F/T \|τz\| > 1.0 N·m on 2 consecutive 200 Hz samples, or J7 lag > 2° for 0.02 s; SAFE_STOP, UNKNOWN | `two_arm.py:85, 92`; P-181 R1 |
| R2 | online | apB > 58.5 mm on 2 consecutive samples while the roll is commanded; roll frozen; SAFE_STOP, UNKNOWN | P-181 Q2; `seq_tour.py` `R2_AP_MM, R2_N`; clean 3c max 56.87 mm |
| A7d | online | B's mean tared vertical load over 0.15 s after A's pad separation (57.0 mm; 58.5 mm when A's pad axis is vertical) < 0.11 N; SAFE_STOP, UNKNOWN, no retry | P-182; `seq_tour.py` `A7D_WIN_S, A7D_MIN_N`; clean min 0.216 N (n = 87), 3c 0.258 N |
| A1, A3-A7, A7e, A5-tau, A6 | log-only | dev3 (A5-rate 25 N/s, A5-tau 0.1 N·m on 0.1 s means, A7e 0.58 N, A6 gate 60 mm, A1-track from 1.5 s) | P-171, P-176, P-177, P-182 |

- **Rule (`PROPOSAL`):** nothing in this table, in the controller settings of §2 or in the criteria of §5 is changed
  after the freeze. A false alarm or miss in the scored run is a result. Changes found necessary in the pre-freeze pilot
  (D10) need the user's approval and a new revision before the freeze.

## 9. Open decisions for the user (each with a recommendation; none decided here)
**Decided 2026-12-08/09 (`docs/DECISION_LOG.md` P-183, P-184):** every item as recommended below, except D1. D1 became (b),
exclude edge 5, after the offline investigation (`D28_g4_planner/EDGE5_CORE_ROTATION_NOTE.md`); edge 6 was excluded
as well (P-184). D10's pilot plans are compiled (`D28_g4_planner/results/compiled/pilot_d10/`, draws 528145-528150, 6/6).
The items are kept below as written, for the record.
1. **D1 — New edge 5 and the 2.0° core-rotation limit.** 28129's two runs of edge 5 (reverse turn at B's +y pose,
   straddle hold) gave 1.973° and 1.975° against 2.0°. Options: (a) keep edge 5 and the limit as is; (b) exclude edge 5
   from the eligible set (coverage to be recomputed offline); (c) investigate first: trace-based RCA of the two turns and
   a few runs of edge 5 on both holds on development seeds, then (a) or (b). **Recommended: (c)**, then decide; the 2.0°
   limit itself stays (justified from the task, about 1 mm at the corner radius, G2 §8 item 8; lowering a limit's
   strictness after seeing data is excluded by VALIDATION_PLAN's threshold policy). Rationale: at 98.7 % of the limit,
   a scored failure on edge 5 is plausible (`INFERENCE`), and P-166 asks for RCA with traces before statistics.
2. **D2 — Sample size.** Options A/B/C of §6. **Recommended: B (20 clean tours, 10 per hold).** Rationale: 120 turns and
   about 270 handoffs within about 2.3 days serial; the bound is reported, not claimed.
3. **D3 — Scored seed block.** **Recommended: 33000-33999** (sequence draws 533000-533999), after the search of §3.4 is
   repeated and recorded. Rationale: no use found in the repository; it avoids 31000-32999 (B1 draft) and 44000-49999
   (G3 reserve).
4. **D4 — A2/I1 retries in clean tours.** Options: (a) a successful retry is allowed and reported (the designed bounded
   behaviour), the tour must still pass every other criterion; (b) any online rule firing in a clean tour fails it (the
   D26 pilot's "0 false alarms" signal, P-169 (1)). **Recommended: (a)** with every retry reported as a possible false
   alarm. Rationale: item 5 explicitly allows bounded retries; a SAFE_STOP in a clean tour still fails it. `FACT`: no
   A2/I1 retry occurred on any clean D26 or D28 record cited here.
5. **D5 — Void starts.** Options: (a) a failed pre-t0 check fails the trial (G2); (b) void, replaced by the next seed of
   a pre-listed reserve, with the void count reported and NOT PASSED if voids exceed a stated share. **Recommended:
   (a)**. Rationale: G2 judged the same checks as failures; D26 and 3c had no void starts, so the cost is expected to be
   small, and (a) avoids a replacement rule.
6. **D6 — Plan exclusions and compile failures.** Recommended: counted, listed and reported, not gate failures, with a
   stop-before-freeze threshold of 5 % of draws (`PROPOSAL`). Rationale: static evidence predicts about 0; a planner
   that declines a draw does not execute an infeasible action, but a high rate would contradict §3.1.
7. **D7 — Fault placement.** Options: first eligible operation after the first turn (as development), or an operation
   drawn at random among eligible ones. **Recommended: first eligible**, for cost and continuity with the step-4 pilot;
   the limit (faults early in the tour only) is stated.
8. **D8 — Per-handoff pose change and segment totals.** Options: judge HD's <= 1 mm / 2° relative to the receiver per
   handoff (needs code to compute it from the trace and a check on the existing records first), or report it. Segment
   totals of core slip and rotation: report only. **Recommended: judge per handoff if the computation is in place and
   checked on all recorded clean tours before the freeze; otherwise report only.** Rationale: it is HD's own handoff
   signal, but no tour record has been evaluated against it.
9. **D9 — Holds.** Both holds balanced (recommended), or c1 only (P-168 D-2's preference). Rationale for both: both
   passed the step-3 pilot and 3c; dropping straddle would hide edge 5's thin margin rather than test it.
10. **D10 — Pre-freeze pilot on random sequences.** **Recommended: yes**, 4-6 random six-move tours at the final code on
    approved development seeds (e.g. 28145-28150, needs approval), incl. plans with non-first IK branches. Rationale:
    the random-sequence evidence is two tours (§0.2-§0.3); G2 froze after 144 pilot-4 trials.
11. **D11 — Concurrency of the scored run.** One tour at a time (recommended unless the measured peak RSS shows two fit)
    or two. Rationale: the 2026-12-08 memory constraint; one-at-a-time also removes cross-process memory pressure as a
    source of interruptions.

## 10. To be finished before a freeze
1. Step-4 fault development (28130-28134) and fault pilot (28135-28144) results, judged by `analyze_faults.py`, with
   R2/A7d false-alarm counts on their clean parts; then the fault block sizes (§4).
2. The user's answers to D1-D11, recorded in `docs/DECISION_LOG.md`; D1's RCA if chosen.
3. Code: the scored runner (§7.1), the independent verdict script and its tests (§7.5), `selfcheck` (§7.6), the
   core-slip and (if D8) per-handoff checks, the `seq_tour.py` seed guard, the static controller-blindness test
   (§7.7), frozen-path coverage tests, a kill-and-resume smoke run; all tests with 0 skipped (`G2_REQUIRE_SCENE=1`).
4. All scored plans compiled and hashed (§3.3); exclusions and compile failures listed.
5. `indep_check.py` and the clean-path regression re-run at the final code.
6. Peak memory per tour measured; free-memory threshold set (§7.3).
7. The pre-freeze pilot (D10), if approved, and its report.
8. Reviews (one reviewer per round, as G2) until "ACCEPTABLE AS IS"; the user's approval; the freeze commit.
9. (Added 2026-12-09.) P-184's TF5 changes verified: 28143 rerun, bitwise clean-path regression, `indep_check.py`
   (`D28_g4_planner/logs/p184_chain.sh`). The fault block's expected decisions for TF5 restated to include the A7d watch.
10. (Added 2026-12-09.) Audit support definition for vertical-pad grasps. The audit counts a single loaded pad under the
    cube as "unsupported" (TF5 development, 28134: 0.98 s checker latency against a real 1.5 s rest on A's lower pad).
    A definition that counts it, or a last-contact time, is needed before any HD 0.2 s latency is judged.

## 11. Gaps and contradictions found in the sources (2026-12-08)
1. `docs/DECISION_LOG.md` P-177 (3) says the sample size comes "from VALIDATION_PLAN G4"; `docs/VALIDATION_PLAN.md` G4
   gives none (its threshold policy leaves trial counts TBD until registered). P-178 (5) says "from the step-3 pilot
   and step (3)". This draft follows P-178 (5).
2. `experiments/D28_g4_planner/STEP4_FAULT_BLOCK_PROPOSAL.md` status line says "not yet implemented. Nothing here has
   run", and its §3 TF5 row still names A7e online; both are stale after the R2 calibration, §7, P-182 and `cc87808`.
3. `seq_tour.py` `turn_audit` builds `ok_all` without G2's per-move core slip <= 1 mm (`core_slip_mm` is recorded;
   G2 judged it, `PHASE_2_G2_PREREGISTRATION.md` §4.1). The D28 README's "all G2 per-move checks pass" therefore omits
   it; the recorded 3c values (0.04-0.26 mm) are within 1 mm.
4. `analyze_c3.py` does not judge the magnet checks; `analyze_faults.py` reports cubie penetration only. G2 judged both.
5. HD §6.4's per-handoff pose change relative to the receiver is not a field of the seq_tour record (`handoff_logs`
   hold `B_target_offset_mm`, `A2_ok`, `I1_ok`, `fuse`; stages hold `core_in_holder_minus_nominal_mm`).
6. No scored G4 runner exists; `seq_tour.py` writes records non-atomically and has a development seed guard.
7. `tests/test_g4_frames.py` pins D22 and D26 `tour.py` tables, not the turn directions in `compile.py` plans (the
   per-turn oracle checks them dynamically).
8. D28 planning draws 178000-178999 lie inside G3's "scored training starts 100000-189999" range
   (`PHASE_3_G3_PREREGISTRATION.md` seed table). They are offline symbolic draws, not simulation starts, so
   `INFERENCE`: no contamination; the overlap should be listed in the freeze-time seed search.
9. `two_arm.py:457` seeds the guard F/T noise with `default_rng(29000)`. `INFERENCE` (code reading, not confirmed
   through FreshArm): every tour may share one guard-noise stream, as G2 disclosed in §8 item 4.
10. `phases/PHASE_4_BIMANUAL_AUTONOMY.md` still says "NOT STARTED"; its tasks 1 (solver integration) and 7 (naive vs
    manipulation-aware planning comparison) are not covered by the G4 gate or by this draft.
11. Naming: D26's README says "one-layer" where `handoff.py` and `seq_tour.py` say `c1` (same 14 mm insertion).

## 12. Limitations (to be stated with any G4 result)
1. Simulation only; every `ASSUMPTION` of §0.6 applies.
2. Arm A always holds and arm B always turns (D28 README); the role swap shown is the holder swap (P-168 D-6). Turner /
   stabiliser swap not demonstrated.
3. Coax grasps and six-move sequences only; uniform over `random_scramble`, not solves (G6).
4. The planner's checks are static; dynamics are tested only by execution.
5. No camera state; recovery after an UNKNOWN state is out of scope (G5). No replanning after a failure.
6. Faults are injected early in the tour, n per fault small; detection on n instances is not a detection rate.
7. Controllers and monitor thresholds were set on development and pilot seeds; margins (edge 5 core rotation, A5-tau
   on straddle at 0.103-0.104 N·m against 0.1 log-only) are stated, not guaranteed.
