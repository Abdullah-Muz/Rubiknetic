# Phase 4 (G4) Pre-registration DRAFT: multi-move bimanual autonomy on random six-move sequences

**Status: DRAFT PROPOSAL — NOT IN FORCE; needs the open questions of §9.2, the code of §10, reviews and a freeze (as G2).**
- **2026-12-10 (latest), revision 2a (mechanical; no decision changed):** see the change note below. No criterion,
  threshold, seed, sample size or decided item changed; every §9.2 question and every TBD constant of `criteria.py`
  stays open.
- **2026-12-10 (later), status note; no criterion or decision changed:** the P-185 (1) patch is merged to main
  (`de6b231`; branch commits `c8f1eaa` and `ecdc647`, the latter adding the audit-only field `phase_end_core_pose`);
  `criteria.py`'s P-185 field reading and TF5 last-contact latency are committed (`ff6148d`); the D8 pose script
  `E9_scored_g4/handoff_pose.py` exists (`ef7d350`); `indep_check.py` at the P-184 code PASSED (`ec99c3d`);
  `analyze_faults.py` S5 expects UNKNOWN for "A2/I1 failed (A separated)" (`90abc34`, P-184 (a)); the D10 trial list
  is committed (`734e6ad`). The P-185 (1) reruns at the merged code are running. Text below that says "uncommitted"
  or "not merged" for these items is superseded by this note. Open items: `E9_scored_g4/FREEZE_READINESS_PROPOSAL.md`.
- **2026-12-10: revision 2 (this text), see the change note below.** The body now carries the decisions P-183 (D1-D11),
  P-184 and P-185. It is still a proposal: nothing here is scored, frozen or validated.
- 2026-12-08: §9's D1-D11 answered by the user (P-183). All as recommended in §9, except D1: (b), exclude edge 5,
  after the offline investigation in `experiments/D28_g4_planner/EDGE5_CORE_ROTATION_NOTE.md` (`8f16997`).
- Written 2026-12-08 as P-178 step (5) (`4b2d156`). Documents only: no simulation was run for this draft or its
  revisions, and no seed is approved by it.
- Nothing here is scored. Everything marked `PROPOSAL` needs the user's decision. Placeholders marked **[pending]**
  cannot be filled yet; each says what it waits for.
- Before it can be in force (as G2, `experiments/PHASE_2_G2_PREREGISTRATION.md` status block): the open questions of
  §9.2 answered; the code of §10 written and tested; review rounds until "ACCEPTABLE AS IS"; the user's approval
  recorded in `docs/DECISION_LOG.md`; a freeze commit.
- Gate: `docs/VALIDATION_PLAN.md` G4 (lines 74-82). **Pass line:** "independent multi-move autonomous demonstrations
  with reproducible state traces." RL is not part of this gate (P-168 R-3; `experiments/PHASE_4_G4_RL_PLAN_PROPOSAL.md`).
- **Labels:** `FACT` (from a record, code or approved decision; source path given), `INFERENCE`, `ASSUMPTION`,
  `PROPOSAL`. No number below is a validated result.

**Change note, revision 2a (2026-12-10; mechanical; no decision changed).** Resolves mechanical items of
`E9_scored_g4/FREEZE_READINESS_PROPOSAL.md` §9 (contradictions 3, 4, 5, 6, 8, 10, 11, 13; 9 documented only):
1. §7.1 record schema names `phase_end_core_pose` (P-185, `ecdc647`), the field D8's rotation needs (contradiction 13).
2. D8 computation (§5.3, §10 item 3, §11 item 5; contradictions 3, 4): `criteria.py` computes the per-handoff pose
   change from `phase_end_core_pose` with its own geometry (no import of `handoff_pose.py`); a test checks that the two
   implementations agree on the P-185 regression record 29899 c1. `JUDGE_HANDOFF_POSE` stays TBD (D8's condition "checked
   on all recorded clean tours before the freeze" is not yet met; the user decides).
3. Handoffs the pose criterion applies to in a TF1 tour: every handoff except the faulted one, in both scripts
   (contradiction 5; reading of §5.5 S6, stated in §5.3). `handoff_pose.py` reads the runner's file names (contradiction 6).
4. Frozen-path coverage: a static scan test of every module the scored path may load; `run.py` `FROZEN_PATHS` extended
   (still PROVISIONAL; §2, §10 item 3; contradiction 8).
5. "Uncommitted at the time of writing" statements corrected to the commits (contradiction 10); `criteria.py`'s TBD text
   points to §9.2 Q6 (contradiction 11). §7.6 notes the file-name mismatch between `cmp_prefix.py` and the runner
   (contradiction 9; no code changed).

**Change note, revision 2 (2026-12-10).** What changed against `1e452bf`:
1. P-183 D1-D11 folded into the body: §3.1 (edges 5 and 6 excluded), §3.2 (D9), §3.3 (D6: 5 %), §3.4 (D3 block,
   D10 seeds), §4 (D2 N = 20, D7), §5.1 and §7.2 (D5: a void start fails the trial), §5.3 (D4, D8), §6 (D2), §7.3
   (D11). §9.1 marks D1-D11 as decided.
2. P-184 folded in: edge 6 excluded (§3.1); online rules (a) and (b) in §2 and §8; TF5's expected decision restated
   to include the A7d watch and the "A2/I1 failed (A separated)" UNKNOWN stop (§4.1; §10 item 9).
3. P-185 folded in: seq_tour record/runner interface before the D10 pilot; pilot through the E9 runner as the
   kill-and-resume smoke run and the peak-RSS measurement (§7.1, §10); TF5 latency judged from the last-contact time,
   with the disclosure that the definition was chosen after seeing 28134/28143/28144 (§0.8, §5.5); §7.3's "no other
   WSL jobs" replaced (the user declined to pause the other project).
4. Gaps reported by the code agents, each checked against the code on 2026-12-10, added to §11 (items 12-18) and,
   where a choice is needed, to §9.2 as open questions with a recommendation.
5. §0, §1, §7.5, §7.7, §10 and §11 updated to the current state (commit references from `git log`).
6. §5.1, §5.2, §5.4 and §7.1 name the P-185 (1) record fields (`c8f1eaa`, branch `p185-seqtour`) that `criteria.py`
   now judges: t0 state solved, per-turn observed state, final observed state, numerical failures.

## 0. Disclosure (read first)
1. **Everything below was designed after unscored development on the same simulator** (`FACT`): the D26 handoff
   pilot and tours (P-169 to P-177; `experiments/D26_handoff_pilot/README.md`), the D28 planner feasibility, coverage,
   compiler and 3c tours (P-178 to P-180; `experiments/D28_g4_planner/README.md`), the step-4 executor, fault
   development and fault pilot (P-181, P-182, P-184). Only the scored block of §3.4 would be independent of the design.
2. **The evidence for random planner sequences is two full tours** (`FACT`, D28 README "3c result";
   `results/c3/analyze_c3.json`): 28128 (c1, `U' D R2 B' R2 B2`) and 28129 (straddle, `U R' B' D2 U F`), each 10/10
   handoffs, 6/6 turns passing the oracle and G2's per-move checks, final state as expected, no safe stop, 0
   unsupported steps, no judged contact, 134-135 min wall. The fixed D22 tour adds 4 fresh pilot tours (28124-28127,
   `D26_handoff_pilot/README.md` step-3 pilot) and development tours on used reserve seeds (turn_dev3, turn_dev4). The
   fault pilot (28135-28144) ran random plans only up to the fault or to `stop_after`.
3. **Scored tours will mostly be longer and less tested than the run tours** (`FACT`,
   `D28_g4_planner/results/coverage_x56_533000.json`, planner only): with the allowed set of §3.1 the scored draws
   533000-533999 need 14.57 handoffs and 5.87 reorients per sequence on average (max 18 and 10); both 3c tours had 10
   handoffs. `INFERENCE`: untested arm postures are the largest known source of risk for a scored failure.
4. **Thinnest judged margin seen so far was removed by exclusion, not by a fix** (`FACT`, `results/c3/analyze_c3.json`):
   edge 5's core rotation in arm A's grip was 1.973° and 1.975° against G2's 2.0° (`CORE_ROT_MOVE_DEG`). Edge 5 is
   excluded (P-183 D1); its mechanism was not determined (`EDGE5_CORE_ROTATION_NOTE.md`). Edge 6 is excluded for arm-
   stand contact in 4 of 6 runs (P-184 (1)). Both are disclosed with any result.
5. **Step 4 is finished; its fixes are being verified** (`FACT`, 2026-12-10): fault pilot 28135-28144, checker 8 PASS
   / 2 FAIL (`1a78321`): 28136 failed S6 on edge 6's stand contact, 28143 failed S1 because A7d read "ok" while the
   dropped cube rested on B's open fingertip. P-184 changed the TF5 handling (`e521af9`, `9fa5483`); the 28143, 28134
   and 28144 reruns pass (`49c989a`, `0e77962`) and the clean-path regression is bitwise prefix-equal (`874558e`). An
   `indep_check.py` run at the P-184 code was in progress on 2026-12-10; its result is not recorded here.
6. **`ASSUMPTION`s carried from G2** (`PHASE_2_G2_PREREGISTRATION.md` §0.6) all apply: M7 clearance and magnet law,
   pad friction and compliance, the F/T sensor model and noise, Menagerie joint parameters, collision geometry only at
   the fingertip boxes. Added for G4: the F/T force noise of 0.1 N per sample assumed by HD §3 and the A7d basis
   (`STEP4_FAULT_BLOCK_PROPOSAL.md` §7).
7. **Simulation only.** Nothing here establishes sim-to-real transfer.
8. **TF5's judged latency reference was chosen after seeing data** (`FACT`, P-185 (2)): HD's 0.2 s is judged from the
   last-contact time, chosen after seeing TF5 records 28134, 28143 and 28144. Measured from the audit's first
   unsupported step, their latencies are 0.98, 2.58 and 0.204 s (all above 0.2 s); from last contact they are -1.745,
   +0.04 and -0.05 s (all within). The first-unsupported latency is reported with every TF5 record.
9. **Another project's WSL jobs run on the same laptop during the run** (`FACT`, P-185 (3)): the user declined to
   pause them. Load and memory are recorded per record (§7.3).

## 1. Question and mapping to VALIDATION_PLAN G4
**Question (`PROPOSAL`):** with the classical controllers frozen at the step-4 configuration as amended by P-184, does
the bimanual system execute randomly drawn six-move sequences, planned over D22's checked grasp graph and compiled
offline, with every turn, handoff and reorient correct and traced, and does it answer injected faults with a bounded
retry or a safe stop decided from robot signals only?

| G4 item (`docs/VALIDATION_PLAN.md` lines 76-80) | Measurement / criterion (`PROPOSAL`) | Evidence today (`FACT`) |
|---|---|---|
| 1. Unique cube/orientation/arm frames; no ambiguous notation | `tests/test_g4_frames.py` frozen and run with 0 skipped; every scored turn's observed move equals the commanded move (§5.2) | 26 tests (commit `dcc9db0`); they pin D22 and D26 `tour.py` tables, not `compile.py` output (§11 item 7) |
| 2. Planner generates only feasible, collision-checked actions | every op of every scored plan passes `compile.py`'s static checks (recorded clearances); executed with no judged contact (§5.2, §5.3); plan and compile failures counted and reported (§3.3) | 1000/1000 scored draws plannable with the allowed set (`results/coverage_x56_533000.json`); D10 pilot plans compiled 6/6 (`a01ce92`); scored plans not yet compiled; static only |
| 3. Regrasp, support transfer, role swap without teleportation | every handoff and reorient: 0 unsupported steps, empty edit audit, clean model audit, no judged contact (§5.1, §5.3). Role swap = holder swap (P-168 D-6); **"turner/stabiliser swap not demonstrated" is stated with any result** | 3c and step-3 pilot tours: 0 unsupported steps |
| 4. Physical/logical continuity across multiple nonparallel moves | per-turn oracle (observed = commanded, state = expected), final state = symbolic expectation, end misalignment (§5.2, §5.4). `FACT` (code, `src/rubiknetic/cube_logic/scramble.py`): `random_scramble` forbids a repeat of the same face and an X, opposite-X, X pattern, so every six-move draw turns faces on at least two axes | 3c: 12/12 turns, final states as expected |
| 5. Failed manipulations -> bounded retry/replan/stop, no hidden reset | fault block TF1-TF5 (§4, §5.5); robot-signal-only control flow with the oracle as audit (P-181 R1); control-flow independence check at the frozen code; static controller-blindness test; edit audit; missed detections zero-tolerance | fault pilot 8/10 PASS (`1a78321`); after P-184, reruns of 28143, 28134, 28144 PASS (`49c989a`, `0e77962`); fault block sizes **[pending: §9.2 Q6]** |
| Pass line: reproducible state traces | every record with its trace and signal files, hashed in the ledger; a post-run bitwise re-run of a pre-listed subset (§7.6) | clean-path prefix regression bitwise equal (`cmp_prefix.py`; at the P-184 code `874558e`) |

Replanning after a failure is not part of G4 (P-181 Q3): item 5 is addressed by "retry" (TF1) and "stop" (TF2-TF5).

## 2. System under test (to be frozen; `PROPOSAL`)
- Executor `experiments/D28_g4_planner/seq_tour.py` at the step-4 code with P-184's changes (`e521af9`, `9fa5483`)
  and P-185 (1)'s record/runner interface (`E9_scored_g4/SEQ_TOUR_PATCH_PROPOSAL.md`: the tour returns its record and
  arrays to the runner; the seed guard admits manifest seeds only inside a runner worker; record fields of §7.1).
  `FACT` (2026-12-10): the P-185 (1) patch is committed on branch `p185-seqtour` (`c8f1eaa`), not merged to main
  (`3bcec6f`); its controller must be unchanged (bitwise clean-path regression, static tests, `indep_check.py`; pending
  per that commit).
- With D26 `handoff.py`, `signals.py` (`ACTIVE = "dev3"`), `tour.py`, G2's `two_arm.py`/`layout.py` and the G3/B1c
  start code it imports (`FR`, `fresh_check_b1c/fresh_run.py`). Start: B1c's start (P-163; D26 README "Adaptations").
- Controller settings as approved: P-169 (aniso giver stiffness, `clff` re-grasp, F4 adaptation), P-170 (H3 torque
  nulling), P-171 (A5-tau on 0.1 s means), P-176 (receiver feedback, holder re-centre, dev3), P-177 (dev3 active),
  P-181/P-182 (robot-signal stops; R2, A7d online), P-184 (2)/(3) (no retry after an A2/I1 failure while A is
  separated; A7d stays armed until B's A2/I1 check passes). Grip 20 N, G2 fingertips, magnets on and counted per step.
- Planner `planner.py` (coax families) restricted to the allowed edge set of §3.1; compiler `compile.py`
  (depth-first over A's IK branches with unwound ±2π variants, 15 mm transit / 10 mm carry thresholds).
- Scored runner `experiments/E9_scored_g4/run.py` (`f2544bf`), run-integrity check `integrity.py` and independent
  criteria `criteria.py` (`a1c2a7e`; §7.5).
- The exact frozen path list is set by coverage tests as in G2 §6 (every loaded module and every opened file frozen or
  a hashed artifact). `FACT` (revision 2a): the runner holds a frozen-path list (`run.py`, still PROVISIONAL); a
  static coverage test (`tests/test_scored_g4_runner.py`, ast scan, nothing imported) checks that it covers every repo
  module `run.py`, `criteria.py` and `integrity.py` may load. The scan is conservative (modules reached only inside
  functions count), and it reaches far beyond the G4 files: through `layout.py` → D17 `hold.py` → D16 `grip_probe.py`
  the G4 worker loads E7's runner and with it the E4/E5/E1 runners and D8/D10/D11/D13/ER7/ER9 modules (all listed).
  Opened data files are covered by the manifest's artifact hashes, not by this test.

## 3. Task distribution
### 3.1 Eligible sequence set (`FACT` basis; rule decided by P-183 D1 and P-184 (1))
- `FACT` (P-179 (3a); `results/coverage_coax_L6.json`): with the 12 edges D26 has run plus the first k = 8 unrun edges
  of the greedy order, 1000/1000 six-move draws (seeds 178000-178999) are plannable. The 8 edges are 4 new turn sweeps
  (reverse and half turns at the two ±y turn poses) and 4 new reorients of A; none is a new handoff. All 8 executed
  and passed in 3c (`results/c3/analyze_c3.json` `union`).
- **Decided (P-183 D1, P-184 (1)):** edges 5 (turn COAX-p97:n-y:y+z / COAX-c1:n+y:y+x, prime; core rotation
  1.973/1.975° against 2.0°) and 6 (reorient A COAX-p97:n+y:y+z → n-x:y+y; arm-stand contact in 4 of 6 runs, fault
  pilot) are **excluded**. **Allowed set:** the 12 run edges plus greedy ranks 1-4, 7 and 8 (18 edges).
- **Eligible set:** six-move sequences from `random_scramble(6, ·)` that the planner can plan using only the allowed
  set, coax grasps, start state solved. `FACT` (`D28_g4_planner/results/coverage_x56_533000.json`, planner only): on
  the scored draws 533000-533999 the allowed set plans **1000/1000**, mean 14.57 handoffs and 5.87 reorients (max 18
  and 10); with edges 5 and 6 kept the means are 13.39 and 5.19. The excluded fraction is reported for the scored
  draws (§3.3).
- Edges 5 and 6 and the reasons for excluding them are disclosed with any G4 result. The exclusion makes no claim
  about other unrun (edge, hold) combinations. Edge 6's contact was seen on both holds; 3c had run it on one hold only.

### 3.2 Holds and grasps (decided, P-183 D9)
- Coax grasp families only (P-179 (1)).
- Both of B's receive holds, c1 (14 mm insertion) and straddle (25 mm) (`handoff.py` `HOLDS`), balanced: alternated
  by trial index so each hold gets half of each block.

### 3.3 Drawing and compiling sequences (`PROPOSAL`; stop rule decided by P-183 D6)
1. Trial i with seed s_i draws its sequence as `random_scramble(6, s_i + 500000)` (independent symbolic generator,
   `src/rubiknetic/cube_logic/scramble.py`, NumPy `default_rng`; the offset mirrors G2's `default_rng(seed + 500000)`).
   The start offset and misalignment come from `TR.start_draw(s_i)` as in the development tours.
2. **All scored plans are planned and compiled before the freeze** (static kinematics only; no simulation of a scored
   plan before the scored run). Each compiled plan becomes a hashed artifact in the manifest with its seed, sequence,
   cost, chosen branches and minimum clearances. `FACT`: not yet done for the scored list (§10 item 4).
3. A draw that the restricted planner cannot plan is **excluded** (outside the eligible set). A draw that plans but
   fails to compile is a **compile failure** (taxonomy `PLANNER_FAILURE`). Neither is silently replaced: the trial
   takes the next draw `s_i + 500000 + 1000·r` (r = 1, 2, ...), and every skipped draw is listed in the manifest with
   its reason. Both counts are reported (P-183 D6: counted, listed and reported, not gate failures).
4. **Stop rule (P-183 D6):** if more than **5 %** of the draws needed for the scored list are excluded or fail to
   compile, the pre-registration does not freeze; the result is reported to the user. `INFERENCE`: the planner-only
   result above (0/1000 excluded) predicts few or none; compile failures are not yet known for the allowed set.
5. Compile cost (`FACT`, D28 README 3b): median 799 s per plan on 11 workers.

### 3.4 Seeds (block decided by P-183 D3; sub-blocks `PROPOSAL`)
- **Scored block: 33000-33999** (sequence draws 533000-533999, +1000·r for replacements), decided by P-183 D3 after
  the unused-seed search below is **repeated and recorded** at the freeze (not yet done).
- **Sub-blocks (`PROPOSAL`, §9.2 Q7):** clean tours from 33000, fault tours from 33500.
- **Checked (2026-12-08):**
  - `docs/DECISION_LOG.md` ranges: 28100-28199 (P-174, P-180; 28124-28127 step-3 pilot; 28128-28129 3c; 28130-28134
    fault development; 28135-28144 fault pilot; 28145-28150 D10 pilot; the whole block is "not eligible for the G4
    pre-registered block", P-180), 29500-29699, 29800-29899 (D26), 29900-29902, 30000-30999 (G2 scored), 40000-43099
    (G3 reserved), 50000-50999 sub-blocks (G3 pilots, 50752-50791 and 50832-50871 held out).
  - `experiments/PHASE_3_G3_PREREGISTRATION.md` seed table: 100000-209999 training ranges, 40000-43999 evaluation,
    **44000-49999 G3 reserve "unassigned"** (left alone here).
  - `experiments/PHASE_3_B1_REVALIDATION_PLAN_DRAFT.md`: **31000-32999 proposed/reserved** for the B1c re-validation
    (draft, not decided; left alone here). D16 used 21000-21003. G2's random sequences used 530320-530339.
  - D28 planning draws 178000-178999 (offline symbolic draws only).
  - Text search of tracked `.md/.py/.sh/.txt` files and tracked `.json` records for 33xxx seeds (`_s33…`,
    `"seed": 33…`, ranges): none found; 533xxx: none found. Hash strings were excluded by hand. `FACT` since then:
    `results/coverage_x56_533000.json` (planner-only draws 533000-533999, `a01ce92`) and the synthetic test records of
    `tests/test_g4_criteria.py` (seeds 33000-33503, no simulation) use these numbers; neither is a simulation start.
- **Pre-freeze pilot seeds (decided, P-183 D10):** 28145-28150, not eligible for scoring. Plans compiled from draws
  528145-528150 with the allowed set, 6/6 (`a01ce92`; `D28_g4_planner/results/compiled/pilot_d10/`).

## 4. Conditions and blocks (`PROPOSAL` unless marked decided)
| ID | Trials | Seeds | Kind | Scored |
|---|---|---|---|---|
| G4-1 | 20 random six-move tours, full plan, 10 c1 / 10 straddle (**decided, P-183 D2**) | from 33000 | clean tour | yes |
| G4-2 | TF1 x n_TF1: first-attempt receiver miss at a B receive after >= 1 turn; tour continues to the end of the plan | from 33500 | fault | yes |
| G4-3 | TF2 x n_TF2: receiver miss on both attempts -> SAFE_STOP, KNOWN | | fault | yes |
| G4-4 | TF3 x n_TF3: B's turn grasp at G2's two_layer depth (0.025 m) -> jam_stop | | fault | yes |
| G4-5 | TF4 x n_TF4: B opens mid-turn -> R2 | | fault | yes |
| G4-6 | TF5 x n_TF5: A opens before B closes -> drop detected (§4.1) | | fault | yes |
| G4-7 | throughput: real-time factor and wall time per record | – | – | reported only |
| G4-8 | reproducibility re-run of a pre-listed subset (§7.6) | same seeds | re-run | judged as integrity |

- Fault definitions as `STEP4_FAULT_BLOCK_PROPOSAL.md` §3 and P-181 Q3, with A7d in place of A7e (P-182) and TF5's
  expected decision as restated in §4.1 (P-184). Faults are on controller targets or parameters only, never on cube
  state.
- **Fault placement (decided, P-183 D7):** each fault tour runs its own drawn six-move plan; the fault is injected at
  the first operation of the fault's kind after the first completed turn. The limit (faults early in the tour only)
  is stated with any result (§12 item 6).
- **Fault block sizes: [pending: §9.2 Q6].** Sizing rule (`PROPOSAL`): n_TFk >= 2 for every fault (G2-7's n = 2 per
  negative case; the step-4 pilot's 2 per fault, P-181 Q4). The rule also said: if any step-4 pilot tour fails its
  signal, the block is not sized and the failure returns to the user first. `FACT`: two pilot tours failed (28136,
  28143); they went to the user and led to P-184; the P-184 reruns pass. Detection margins measured so far (`FACT`,
  D28 README; P-185 (2)): TF4 R2 0.080 s and 0.075 s after B's opening start; TF5 A7d -1.745, +0.04 and -0.05 s from
  last contact (limit +0.2 s). As in G2 §4.3, n = 2 shows that detection works on two instances, not a detection rate.

### 4.1 Expected decisions per fault (restated for P-184; §10 item 9; `PROPOSAL` text of approved rules)
| Fault | Expected decision (robot signals only) | Label | Retry |
|---|---|---|---|
| TF1 | A2/I1 fails → one retry from H1 succeeds → tour continues to the end | – | exactly 1 at the faulted handoff |
| TF2 | A2/I1 fails twice → SAFE_STOP; A keeps the cube | KNOWN | 1 |
| TF3 | `jam_stop` (alone or with R2) → freeze, open → SAFE_STOP | UNKNOWN | 0 |
| TF4 | R2 (`jam_stop` alone fails) → SAFE_STOP | UNKNOWN | 0 |
| TF5 | (i) A7d flags the drop, either in its 0.15 s window after A's separation or, per P-184 (3), by its watch (any 0.15 s window mean < 0.11 N) that stays armed until B's A2/I1 check passes → SAFE_STOP; or (ii), if (i) has not fired, B's A2/I1 check fails while A is separated (P-184 (2), reason "A2/I1 failed (A separated)") → SAFE_STOP | UNKNOWN (both) | 0 |

- TF5 latency (P-185 (2)): judged as in §5.5. Whether it also applies to a TF5 stop by branch (ii) is **open (§9.2
  Q5)**.
- `FACT` (code, 2026-12-10): `analyze_faults.py` `EXPECTED["TF5"]` and its S1/S5 accept branch (i) only. A TF5
  record stopped by branch (ii) fails S1 (`rule_A7d`) and S5 (S5 expects KNOWN for any A2/I1 stop) there and in
  `criteria.py` (`TF5_EXPECTED_RESTATED` is still TBD). The code must follow this restatement once approved (§10
  item 9; §11 item 13).

## 5. Criteria (stated before any scored data; `PROPOSAL`)
The worker records raw values; the independent verdict script (`criteria.py`, §7.5) recomputes every criterion from
them with its own copy of the limits. **A trial passes only if all apply.** Zero tolerance wherever G2 used it.

### 5.1 Integrity (every trial; as G2 §4.1)
- no harness exception, numerical failure, edit-audit violation (`audit_violations` empty), or model-audit finding
  (no actuator of any transmission, tendon, equality constraint or gravity compensation acting on a cube body);
- magnets: `magnets.steps` > 0, `steps_without_magnet_force` = 0, `steps` = `sim_steps` = round(sim_time / 0.0005);
  largest near-pair tilt <= 5°; no near perpendicular pair. (`FACT`: 3c records 0 steps without force, tilt 2.39° and
  1.76°; `criteria.py` judges these.)
- the cube is solved at t0; the start contacts and pre-t0 checks pass (G2's stand-drop shift <= 1 mm, t0 offset <= 3
  mm; these are the `void_reasons` of `fresh_run.py:39`). **A failed pre-t0 check fails the trial (decided, P-183
  D5, as G2).**
- every planned operation is recorded, or the record shows an online stop that the fault rules allow.
- `FACT` (2026-12-10): `sim_time_s`, `model_audit`, `t0_solved`, `t0_observed_state` and `numerical_failures` are not
  fields of the records on main; P-185 (1) adds them (committed on branch `p185-seqtour`, `c8f1eaa`, not yet merged).
  `criteria.py` (committed in `ff6148d`) judges `t0_observed_state` == solved and an empty
  `numerical_failures`; an absent field is NOT_CHECKABLE and fails the record (missing is never a pass).

### 5.2 Every turn (G2 §4.1 per-move table, applied in the tour)
| Check | Limit | Source |
|---|---|---|
| Oracle: observed move = commanded; state = symbolic expectation | exact | G2; recomputed by `criteria.py` (not `ok_oracle`): observed vs commanded move, and the turn's recorded `observed_state` (P-185 (1)) vs solved + the observed moves of all turns so far (cube_logic); absent or None state fails |
| Turn error | <= 2° | G2 |
| Non-target drift | <= 1° | G2 |
| Cubie-cubie penetration | <= 0.5 mm | G2 |
| Causality; drive impulse sign | as G2 | G2; raw `t_tip_force_s`, `t_layer_motion_rel_core_s`, `drive_impulse_Nms` |
| Roll-back rotation <= 1° and state unchanged | as G2 | G2 |
| Contacts: non-fingertip robot-cube, arm-arm, robot-table, robot-stand, robot-block, cube-stand | none | G2 |
| Core slip relative to arm A's gripper | <= 1 mm | G2; judged by `criteria.py` (missing from `seq_tour`'s `ok_all`, §11 item 3) |
| Core rotation relative to arm A's gripper | <= 2.0° (`CORE_ROT_MOVE_DEG`) | G2; unchanged by D1 |
| Guard stop (`jam_stop`) or R2 in a clean tour | none | P-181 |

- Applies to every turn of a clean tour, and to the turns after the fault in a TF1 tour (S6). **Whether it applies to
  the turns before the fault in a fault tour is open (§9.2 Q4); recommended: judged.** `FACT`: `criteria.py` reports
  them and does not judge them while `FAULT_PREFAULT_TURNS_JUDGED` is TBD.

### 5.3 Every handoff and reorient (`PROPOSAL`, from HD §2.2/§6.4 and P-169)
- support continuity: 0 unsupported steps in every phase (`unsupported_steps_total` = 0, `first_unsupported_t` null);
- no judged contact in any phase (integer contact counts zero), cubie penetration <= 0.5 mm;
- online decisions: A2/I1 retries at most 1 per handoff and 3 per tour. **In clean tours (decided, P-183 D4 (a)):** a
  successful A2/I1 retry is allowed and reported as a possible false alarm; the tour must still pass every other
  criterion;
- no A7d drop decision and no SAFE_STOP in a clean tour (either fails it);
- cube pose change relative to the receiver <= 1 mm / 2° per handoff (HD §6.4 signal 1). **Decided (P-183 D8):**
  judged only if its computation is in place and checked on all recorded clean tours before the freeze, otherwise
  reported only. `FACT` (revision 2a): seq_tour records written since the P-185 merge carry `phase_end_core_pose`
  (§7.1); `E9_scored_g4/handoff_pose.py` and, independently, `criteria.py` (`handoff_pose_changes`) compute the
  per-handoff change from it (end of the receiver's last close attempt to the end of the settle, receiver's frame), and
  the two agree on the P-185 regression record 29899 c1 (5 handoffs, at most 0.038 mm and 0.61°). Records written before
  the merge lack the field (rotation NOT_CHECKABLE). Not yet checked on any recorded clean tour with the field, so, as
  things stand, reported only (`JUDGE_HANDOFF_POSE` TBD). Reading of §5.5 S6 used by both scripts: in a TF1 tour the
  criterion applies to every handoff except the faulted one (judged by S1/S2); TF2-TF5 tours are not judged under
  §5.3. Segment totals are reported only (D8).
- a reorient passes when it completes with no judged contact and no unsupported steps in its phases (the 3c rule;
  there is no per-reorient oracle, but the next turn's oracle and the final state check that no layer moved).

### 5.4 Tour level (clean tours)
- all planned operations completed; no SAFE_STOP; no missed detection (`missed_detections` empty);
- final state valid and equal to the symbolic application of the drawn sequence, recomputed by the verdict script from
  the move string (not only the executor's `state_matches_expected`): both the state from the observed moves and the
  recorded `final_observed_state` (P-185 (1)) must equal it;
- every cubie's misalignment at the end <= 4° (`residual_end_max_deg`; G2's end limit). `FACT`: 3c 0.44° and 0.78°;
- reported, not judged: world offset per stage (no criterion registered, D26 README step-3 pilot), dev3 log-only
  fires, A3 realignment, hanging-layer measures (HD §2.4), per-handoff time and retries, real-time factor.
- G2's trial-level totals (core slip 2 mm, rotation 2° relative to arm A) do not carry over: the cube changes holder.
  Reported per holding segment (D8).

### 5.5 Fault tours (signals of `STEP4_FAULT_BLOCK_PROPOSAL.md` §4; scored verdict by `criteria.py`)
- S1 decision: the expected decision (§4.1) made by the named robot-signal rule at the faulted operation, confirmed
  by the audit; TF4 must be stopped by R2 (`jam_stop` alone fails), TF3 passes on `jam_stop` (alone or with R2);
- S2 bounded: <= 1 retry per handoff, <= 3 per tour; after a SAFE_STOP only the stopped operation's retreat and one
  SAFE_STOP settle follow;
- S3 no reset: `audit_violations` empty (plus §5.1);
- S4 holding: 0 unsupported steps after the decision and in SAFE_STOP (TF5 exempt);
- S5 state label: KNOWN only for a TF2-type A2/I1 stop with `state_matches_expected` true; UNKNOWN when `jam_stop`,
  R2 or A7d fired, and for "A2/I1 failed (A separated)" (P-184 (2));
- S6 (TF1): exactly one retry at the faulted handoff, then the rest of the tour passes every §5.2-§5.4 criterion;
- integrity §5.1 for all; cubie penetration <= 0.5 mm judged (`analyze_faults.py` reports it only);
- **TF5 latency, judged (P-185 (2)):** the stopping A7d decision must come no later than last contact + 0.2 s (HD).
  Last contact = the first trace time after `first_unsupported_t` from which all four fingertip forces stay below
  0.05 N for 0.1 s. A decision before last contact passes. A missing trace, decision, `first_unsupported_t` or
  last-contact time makes the item NOT_CHECKABLE, which fails the trial (one exception since P-295: see the current text,
  `E9_scored_g4/PREREG_REV3_CANDIDATE.md` §5.5). **Disclosed:** this reference was chosen after
  seeing 28134/28143/28144 (§0.8). `FACT` (`analyze_faults.py` and `criteria.py`, committed in `ff6148d`): both
  implement it, `criteria.py` with its own copies of 0.05 N, 0.1 s and 0.2 s; on the P-184 records
  they give -1.745 s (28134), +0.04 s (28143) and -0.05 s (28144).
- reported only: TF5's latency from the first unsupported step (0.98, 2.58, 0.204 s on the same records); TF3's
  `jam_stop` time from TURN start; TF4's R2 time from B's opening.
- `FACT` (code): `analyze_faults.py` S1 (TF3/TF4 "audit confirms turn failed") and S6 (later turns) read the stored
  `ok_oracle`/`ok_all` flags. `criteria.py` (`fault_signals`) replaces both checks by raw recomputation; the scored
  verdict is `criteria.py`'s (§7.5), `analyze_faults.py` remains the development checker.

### 5.6 Verdict (as G2 §4.4)
- **INVALID**: any G2 §4.4 cause (no manifest, unparsable record, ledger mismatch, unlogged or foreign files, any
  `*.json.tmp`, inconsistent start log, frozen path differing from the manifest commit or dirty, trial list differing
  from the registered list, artifact SHA-256 mismatch incl. every compiled plan, record metadata mismatch), plus a
  failed reproducibility re-run (§7.6).
- G2's further cause "stored pass differing from the independent recomputation" has nothing to compare in G4: `FACT`
  (code, 2026-12-10) neither `seq_tour.py` nor `run.py` stores a `pass` field; `criteria.py` checks it only if present.
  **Open (§9.2 Q1); recommended: remove the clause** (the runner stores no pass; the verdict is computed only by
  `criteria.py`).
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
- wall model (`INFERENCE`, D28 README: 375 s per handoff or reorient, 470 s per turn): with the allowed set's means
  (14.57 handoffs, 5.87 reorients, 6 turns) about 175 min per tour; the earlier figure (mean 163 min, range 128-191
  min) was over the 100 compiled plans with edges 5 and 6;
- runs one at a time since 2026-12-08 for memory (`logs/s4_faults_seq.sh`); the laptop is shared with another project
  whose WSL jobs keep running (P-185 (3)); G2 pilot 4 had ENOMEM retries with other WSL jobs (G2 §6); the fault pilot
  was stopped once by Claude Code's memory-pressure reaper (D28 README);
- P-168 R-5 caps classical G4 pilots and RCA at about 5 compute days (the scored run is not named there).

**Zero-failure design:** PASS requires 0 failures in N_clean tours. With 0/N the one-sided 95 % upper bound on the
per-tour failure rate is 1 − 0.05^(1/N) (rule of three: 3/N). Per-turn and per-handoff bounds would assume
independence that tours do not have (shared cube, shared start, one F/T guard-noise stream, §11 item 9); they are
reported as descriptive counts only.

| Option | N_clean (c1 / straddle) | Upper bound 0/N (rule of 3) |
|---|---|---|
| A | 10 (5/5) | 25.9 % (30 %) |
| **B (decided, P-183 D2)** | **20 (10/10)** | **13.9 % (15 %)** |
| C | 30 (15/15) | 9.5 % (10 %) |

- `INFERENCE`: option B serial, one at a time (D11), at about 175 min per tour: about 58 h for the clean block.
- Plus the fault block (sizes §9.2 Q6). `INFERENCE` (`STEP4_FAULT_BLOCK_PROPOSAL.md` §5): a tour stopped at its fault
  takes about 0.5-1 h; TF1 runs to the end of its plan (about one clean tour).
- Plus resumes (one tour lost per interruption, up to about 3 h each), the D10 pilot and the reproducibility re-run
  (§7.6).

## 7. Run integrity (`PROPOSAL`; as G2 §6 unless stated)
### 7.1 Runner and records
- Scored runner `experiments/E9_scored_g4/run.py` (`f2544bf`; 54 tests with fake executors) with G2's procedure:
  `FROZEN` flag, empty `results/`, atomically linked `MANIFEST.json` (trial list with seed, hold, sequence, plan file
  and its SHA-256, fault and fault op; environment; frozen paths; commit; artifact SHA-256s: robot model, calibration,
  meshes, magnet table, V3 records, every compiled plan), `STARTS.txt` with each resume plan logged before it is
  applied, `LEDGER.txt` with one SHA-256 line per record file and its arrays, records written by the parent only
  (temporary file, fsync, `os.link`).
- **Executor interface (decided, P-185 (1)):** before the D10 pilot, `SEQ_TOUR_PATCH_PROPOSAL.md` is applied:
  `seq_tour.py` returns its record and arrays to the runner instead of writing them (`FACT` today: `write_text`), and
  its seed guard (`SEEDS_OK`, development ranges) admits manifest seeds only inside a runner worker. Then the bitwise
  clean-path regression (29899, 28129), the static tests and `indep_check.py` are rerun; the controller must be
  unchanged. `FACT`: committed on branch `p185-seqtour` (`c8f1eaa`), not merged; the reruns are pending.
- **Record schema:** the seq_tour record (fields, not line numbers: seed, hold, t0, void, plan meta, moves, ops,
  online rules, fault, safe_stop, missed_detections, retries, A7d_log, turn_logs with raw G2 values and `ok_*`,
  handoff_logs, stages, phases, online_decisions, first_unsupported_t, unsupported_steps_total, state_valid_after,
  state_matches_expected, magnets, audit_violations, residual_end_max_deg, wall_s); **plus, under P-185 (1)**
  (`c8f1eaa` field names): `sim_time_s`, `model_audit`, `t0_solved`, `numerical_failures`, `t0_observed_state`,
  per turn `move.observed_state`, `final_observed_state` (cube states as {cp, co, ep, eo} int lists, null when the
  oracle reading was invalid); and (`ecdc647`, audit only) `phase_end_core_pose`: per phase name (incl. the `#n`
  retry suffix) the sim time `t` and the core pose in A's and B's gripper-base frames (`p_mm`, 3x3 `R`) at the phase
  end, the readings the tour already takes, used by D8 (§5.3); **plus the runner's fields** (`FACT`, `run.py` `metadata`/`run_job`): experiment, trial ID, spec, scored /
  smoke, manifest commit, the start's HEAD and start number, sequence draw seed and replacement index r, plan SHA-256,
  load average and free memory at the tour's start, peak RSS, load retries, wall time, failure reason. The trace and
  signal `.npz` files of each record are ledgered with it. (The earlier citation `seq_tour.py:86-99, 823-836` was
  stale: the record is built at lines 90-104 and 824-913 at `9fa5483`, and the P-185 patch moves them again.)
- **Failure reason (`PROPOSAL`, §9.2 Q2):** `FACT` (code): the runner sets `failure_reason` only for a harness
  exception and a void start, each mapped by the trials file's `failure_reason_map` to a VALIDATION_PLAN taxonomy
  entry; every other record gets `null`, "assigned by the verdict". Reasons such as a failed turn are known only after
  the verdict. `FACT`: the taxonomy has no void-start category. Recommended: the runner records only runner-level
  reasons (void start → `OTHER`, with the `void_reasons` in the record; harness exception → `SIM_NUMERICAL_ERROR` or
  `OTHER` as registered in the map); the verdict assigns the reason of every other failing record from a fixed table
  (criterion id → taxonomy entry) registered before the freeze.

### 7.2 Void starts (decided, P-183 D5)
A start failing the pre-t0 checks (`void_reasons`) **fails the trial** (as G2); it is not replaced. `FACT`: `run.py`
implements only this policy (`void_policy: "fail"`). `FACT`: no void start in D26's 65 pilot trials (P-172) or the two
3c tours; B1c's cage start had 16/140 voids in G3's start distribution (P-160), which is not the D26 start.

### 7.3 Interruptions and resume (as G2 §6)
- One tour per spawned process; settings never carry over. Scored tours run one at a time (**decided, P-183 D11**;
  two only if the measured peak RSS shows two fit and the user agrees).
- Any exception before the first control step is a load error: retried in the same worker at most 3 times, then an
  interruption, never a failing record. After it: MemoryError, OSError, a broken pool are interruptions (exit 3); any
  other exception is a failing record.
- At most 5 resumes (6 starts); still INCOMPLETE after that is NOT PASSED. A code fix needs a new revision, review,
  freeze and a fresh run in an empty folder.
- Before a resume, leftover workers are stopped; in-flight temporary files of manifest trials move to `_interrupted/`;
  records without a ledger line are reconciled; every start logs the records present.
- **Shared machine (P-185 (3); replaces "no other WSL jobs"):** the other project's WSL jobs keep running.
  - The runner refuses to start (first start and every resume) when free memory (`MemAvailable`) is below
    `min_free_mem_gb`. **`PROPOSAL`:** `min_free_mem_gb` = the largest peak RSS per tour measured in the D10 pilot,
    which runs through this runner with the other project running (P-185 (1)), plus a margin; one worker (D11), so no
    "x workers" factor. The margin, and whether the check is also made before each tour, are **open (§9.2 Q3)**.
  - Recorded per record (`FACT`, `run.py`): load average and free memory at the tour's start, peak RSS of the worker.
  - Interruptions caused by memory pressure, including Claude Code's background-shell memory reaper stopping a run,
    are handled by the rules above (resume, at most 6 starts); a tour lost this way is re-run, never scored as failed.
  - **Limitation (stated with any result):** the run shares CPU and memory with unrelated jobs. `INFERENCE`: this can
    change wall time, real-time factor (G4-7) and the number of interruptions; the physics is single-process and
    deterministic per seed, which §7.6's bitwise re-run tests.

### 7.4 Integrity checks in the verdict
As G2 §4.4 and §6: read-only (`integrity.py`), deterministic, may be re-run; a file-read INVALID must reproduce; every
verdict run kept as `verdict_runs/VERDICT_<UTC time, microseconds>.md/.json` in exclusive-create mode.

### 7.5 Independent analysis
- The verdict script is `experiments/E9_scored_g4/criteria.py` (`a1c2a7e`; `tests/test_g4_criteria.py`). `FACT`: it
  imports nothing from the executor (`seq_tour`, `handoff`, `signals`, `two_arm`), holds its own copy of every limit
  (a test checks each copy against the executor's or `analyze_faults.py`'s value, or lists it as documented-only),
  recomputes each criterion from raw record values (never the stored `ok_*` flags), and recomputes the expected final
  state from the move string with `cube_logic`. It loads `analyze_faults.py` from source (after checking its imports)
  for S1-S6 and replaces the two `ok_*`-based checks (§5.5). For TF5 it needs the record's trace array.
- It was written from this text and the record format, not from the executor's logic, as `analyze_faults.py` was (D28
  README step 4), with synthetic tests incl. tamper tests (as G2 review 1 item 4).
- Values the draft leaves open are TBD constants in `criteria.py`, reported as unresolved and never guessed: fault
  block sizes, D8 pose judging, TF5's restated expectation, pre-fault turns (§9.2 Q4-Q6).

### 7.6 Reproducible state traces
- `PROPOSAL`: after the scored run, re-run 2 pre-listed scored trials (one clean per hold) in a separate folder at the
  frozen commit and require the trace and every signal array to be bitwise equal (`cmp_prefix.py`). A mismatch makes
  the run INVALID (the pass line requires reproducible traces). `FACT` (code, revision 2a): `cmp_prefix.py` opens
  `<dir>/trace_<TAG>.npz` and `signals_<TAG>.npz` (seq_tour CLI names), while the runner writes `<tid>.trace.npz`,
  `<tid>.signals.npz` and `<tid>.json`; the re-run needs a name adapter (or a runner re-run mode) before it can use
  `cmp_prefix.py` (freeze-readiness proposal N2; not changed here).
- Before the freeze, `selfcheck`: physics identity of a prefix against committed records (the step-4 regression
  against turn_dev4 29899 and 3c 28129 is the model; D28 README "Pre-fault checks"). `FACT`: no G4 `selfcheck` exists
  yet (§10 item 3).

### 7.7 No hidden reset (evidence)
- edit audit and model audit per record (§5.1); magnet step counting (§5.1);
- `indep_check.py` re-run at the frozen code (`FACT` at `2b07614`: d.ctrl hash identical on 193,262 steps, 7 online
  decisions equal, with every audit reader corrupted);
- static controller-blindness test for `seq_tour.py`: `FACT` `tests/test_d28_seq_tour_static.py` (`d3e5454`,
  extended for P-184 in `e521af9`): controller functions name no cube state, stop decisions read robot signals only,
  online rules read monitor samples and B's J7 encoder; mutation-checked. To be rerun at the frozen code.

## 8. Monitor thresholds in force (`FACT`, as approved; none retuned after the freeze)
| Rule | Status | Setting | Source |
|---|---|---|---|
| A2 / I1 | online | dev3 band apB [54.68, 56.18] mm, apA [55.01, 56.51] mm, `witness` 0.3; one retry from H1 per handoff, at most 3 per tour; second failure SAFE_STOP, KNOWN | `signals.py` dev3, P-169 (1), P-181, `seq_tour.py` `RETRY_MAX_TOUR` |
| A2 / I1 with A separated | online | an A2/I1 failure while A's pads are apart (A7d's separation test: aperture > 57.0 mm, 58.5 mm with pad axis vertical) → SAFE_STOP "A2/I1 failed (A separated)", UNKNOWN, no retry | P-184 (2); `seq_tour.py` (`e521af9`) |
| jam_stop | online | wrist F/T \|τz\| > 1.0 N·m on 2 consecutive 200 Hz samples, or J7 lag > 2° for 0.02 s; SAFE_STOP, UNKNOWN | `two_arm.py:85, 92`; P-181 R1 |
| R2 | online | apB > 58.5 mm on 2 consecutive samples while the roll is commanded; roll frozen; SAFE_STOP, UNKNOWN | P-181 Q2; `seq_tour.py` `R2_AP_MM, R2_N`; clean 3c max 56.87 mm |
| A7d | online | B's mean tared vertical load over 0.15 s after A's pad separation (57.0 mm; 58.5 mm when A's pad axis is vertical) < 0.11 N; SAFE_STOP, UNKNOWN, no retry | P-182; `seq_tour.py` `A7D_WIN_S, A7D_MIN_N`; clean min 0.216 N (n = 87), 3c 0.258 N |
| A7d watch | online | if A separates before B's A2/I1 check has passed: A7d stays armed from its own "ok" decision until that check passes, firing on any 0.15 s window mean < 0.11 N (action as A7d) | P-184 (3); `seq_tour.py` (`e521af9`, `9fa5483`) |
| A1, A3-A7, A7e, A5-tau, A6 | log-only | dev3 (A5-rate 25 N/s, A5-tau 0.1 N·m on 0.1 s means, A7e 0.58 N, A6 gate 60 mm, A1-track from 1.5 s) | P-171, P-176, P-177, P-182 |

- `FACT` (fault pilot records 28135-28144, read for this revision): outside the faulted operation, R2 did not fire on
  any of the 11 non-faulted turns, A7d returned no "drop", and A2/I1 did not fail. The P-184 rules were expected to
  leave the clean path unchanged; the bitwise clean-path regression at `9fa5483` confirms it on two prefixes
  (`874558e`).
- **Rule (`PROPOSAL`):** nothing in this table, in the controller settings of §2 or in the criteria of §5 is changed
  after the freeze. A false alarm or miss in the scored run is a result. Changes found necessary in the D10 pilot
  need the user's approval and a new revision before the freeze.

## 9. Decisions
### 9.1 D1-D11 (decided, P-183; kept as written for the record)
**Decided 2026-12-08/09 (`docs/DECISION_LOG.md` P-183, P-184):** every item as recommended below, except D1. D1 became
(b), exclude edge 5, after the offline investigation (`D28_g4_planner/EDGE5_CORE_ROTATION_NOTE.md`); edge 6 was
excluded as well (P-184). D10's pilot plans are compiled (`D28_g4_planner/results/compiled/pilot_d10/`, draws
528145-528150, 6/6). The body (§3-§7) now carries every decision; the text below is the original question.
1. **D1 — New edge 5 and the 2.0° core-rotation limit.** 28129's two runs of edge 5 (reverse turn at B's +y pose,
   straddle hold) gave 1.973° and 1.975° against 2.0°. Options: (a) keep edge 5 and the limit as is; (b) exclude edge 5
   from the eligible set (coverage to be recomputed offline); (c) investigate first: trace-based RCA of the two turns and
   a few runs of edge 5 on both holds on development seeds, then (a) or (b). **Recommended: (c)**, then decide; the 2.0°
   limit itself stays (justified from the task, about 1 mm at the corner radius, G2 §8 item 8; lowering a limit's
   strictness after seeing data is excluded by VALIDATION_PLAN's threshold policy). **Decided: (b)** (P-183 D1).
2. **D2 — Sample size.** Options A/B/C of §6. **Recommended and decided: B (20 clean tours, 10 per hold).**
3. **D3 — Scored seed block.** **Recommended and decided: 33000-33999** (sequence draws 533000-533999), after the
   search of §3.4 is repeated and recorded.
4. **D4 — A2/I1 retries in clean tours.** Options: (a) a successful retry is allowed and reported; (b) any online rule
   firing in a clean tour fails it. **Recommended and decided: (a)**, every retry reported as a possible false alarm; a
   SAFE_STOP in a clean tour fails it.
5. **D5 — Void starts.** Options: (a) a failed pre-t0 check fails the trial (G2); (b) void, replaced from a reserve.
   **Recommended and decided: (a).**
6. **D6 — Plan exclusions and compile failures.** **Decided:** counted, listed and reported, not gate failures; stop
   before freeze if they exceed 5 % of draws.
7. **D7 — Fault placement.** **Decided: first eligible operation** after the first turn; the "early faults only" limit
   is stated.
8. **D8 — Per-handoff pose change and segment totals.** **Decided:** per-handoff pose change judged if its computation
   is in place and checked on all recorded clean tours before the freeze, otherwise reported only; segment totals
   reported only.
9. **D9 — Holds.** **Decided: both holds, balanced.**
10. **D10 — Pre-freeze pilot on random sequences.** **Decided: yes**, 4-6 random six-move tours at the final code on
    seeds 28145-28150 (not eligible for scoring). P-185 (1): run through `E9_scored_g4/run.py` in a non-scored mode;
    it is also the kill-and-resume smoke run and the peak-RSS measurement.
11. **D11 — Concurrency of the scored run.** **Decided: one at a time** (unless measured peak RSS shows two fit and the
    user agrees).

### 9.2 Open questions for the user (revision 2, 2026-12-10; each needs the user's decision)
- **Q1 — §5.6 "stored pass" clause.** No record stores a `pass` field (§5.6). Options: (a) remove the clause; the
  runner stores no pass and `criteria.py` is the only verdict; (b) have the runner store a pass and compare it.
  **Recommended: (a)**: the runner cannot compute a pass without running the criteria, and (b) would add a second
  verdict path. `criteria.py`'s check becomes dead code, to be removed or turned into "a record with a `pass` key is
  INVALID" in the code revision.
- **Q2 — Failure reasons and void starts.** Reasons other than harness exception and void start are known only after
  the verdict, and the taxonomy has no void-start category (§7.1). **Recommended:** the runner records runner-level
  reasons only (void start → `OTHER`, harness exception → `SIM_NUMERICAL_ERROR` or `OTHER`, registered in
  `failure_reason_map`); the verdict assigns all other reasons from a criterion-to-taxonomy table registered before the
  freeze. No VALIDATION_PLAN change.
- **Q3 — Free-memory threshold (§7.3).** Formula `min_free_mem_gb` = max peak RSS per tour from the D10 pilot (other
  project running) + margin; one worker (D11), so no "x workers". **Recommended:** margin = 50 % of that peak RSS, and
  the same check before each tour is submitted (below threshold → the runner stops as an interruption, exit 3, and is
  resumed later), because the other project's memory use can rise mid-run. `FACT`: `run.py` checks memory once per
  start only, and its refusal message still says "no other WSL jobs" (§11 item 15).
- **Q4 — Pre-fault turns in fault tours (§5.2).** The draft does not say whether the turns before the fault are judged.
  **Recommended: judged by §5.2**, as they are ordinary turns run before any fault; a failure there fails the fault
  trial. (`criteria.py` `FAULT_PREFAULT_TURNS_JUDGED` is TBD and reports them meanwhile.)
- **Q5 — TF5 latency for branch (ii) (§4.1).** If a TF5 tour is stopped by "A2/I1 failed (A separated)" rather than
  by A7d, is HD's 0.2 s judged against that decision's time? **Recommended: yes**, the latency applies to whichever
  rule stops a TF5 tour; branch (ii) is a safe backstop but normally late (`INFERENCE`: in 28143 before P-184 it would
  have decided at about 118.8 s, about 1.5 s after last contact), so such a tour would pass S1 and fail the latency.
  Also recommended: S1/S5 code accept branch (ii) once this restatement is approved (§10 item 9).
- **Q6 — Fault block sizes (§4).** **Recommended: n = 2 per fault, one per hold (10 fault tours)**, the step-4 pilot's
  size; no measured margin is close enough to argue for more (TF5 +0.04 s worst against +0.2 s; TF4 R2 within 0.08 s
  of B's opening). n = 2 shows detection on two instances, not a rate.
- **Q7 — Seed sub-blocks (§3.4).** **Recommended:** clean tours 33000-33019 in trial order, fault tours from 33500 in a
  registered order (TF1-TF5, c1 then straddle), replacements only by the §3.3 draw rule.

## 10. To be finished before a freeze (status 2026-12-10)
1. Step-4 fault development and fault pilot. **Done:** fault pilot 8/10 PASS (`3e973f6`, `1a78321`); failures led to
   P-184 (`68d6b97`). Clean-part online rules: no R2 fire, A7d drop or A2/I1 failure outside the faulted operation
   (§8). **Open:** fault block sizes (§9.2 Q6).
2. The user's answers to D1-D11. **Done:** P-183 (`5a62bf9`); D1's offline RCA note (`8f16997`).
3. Code. **Done:** scored runner (`f2544bf`, 54 tests), read-only `integrity.py` (`f2544bf`), independent criteria and
   tests (`a1c2a7e`), core-slip judging (in `criteria.py`), static controller-blindness test (`d3e5454`, `e521af9`);
   `criteria.py` reads the P-185 (1) fields (`ff6148d`); revision 2a: D8 per-handoff pose computation in
   `handoff_pose.py` and `criteria.py` (agreement test on 29899 c1), frozen-path module coverage test (§2).
   **Open:** the seq_tour record/runner interface and seed guard (P-185 (1): committed on branch `p185-seqtour`
   `c8f1eaa`, not merged to main; bitwise regression and `indep_check.py` on it pending); `selfcheck` (§7.6); D8's
   check on recorded clean tours with `phase_end_core_pose` and the judge/report decision (`JUDGE_HANDOFF_POSE`);
   the final frozen-path list at the freeze review; the kill-and-resume smoke run (the D10 pilot, P-185 (1)); all
   tests with 0 skipped (`G2_REQUIRE_SCENE=1`); code changes that follow §9.2's answers.
4. All scored plans compiled and hashed (§3.3); exclusions and compile failures listed. **Partly:** scored draws
   533000-533999 plan 1000/1000 (planner only, `a01ce92`). **Open:** compiling the scored list.
5. `indep_check.py` and the clean-path regression re-run at the final code. **Done at the P-184 code:** regression
   (`874558e`). **Open:** `indep_check.py` (a run was in progress on 2026-12-10), and both again after the P-185 (1)
   patch and at the frozen code.
6. Peak memory per tour measured; free-memory threshold set (§7.3). **Open:** measured in the D10 pilot (P-185 (1));
   threshold per §9.2 Q3.
7. The D10 pilot and its report. **Done:** plans compiled (`a01ce92`). **Open:** the run (after item 3's interface).
8. Reviews (one reviewer per round, as G2) until "ACCEPTABLE AS IS"; the user's approval; the freeze commit. **Open.**
9. (Added 2026-12-09.) P-184's TF5 changes verified. **Done:** 28143 rerun PASS (`49c989a`), TF5 reruns 28134 and
   28144 PASS (`0e77962`), bitwise clean-path regression (`874558e`); the expected decisions for TF5 restated (§4.1,
   this revision). **Open:** `indep_check.py` at the P-184 code (item 5); `analyze_faults.py` and `criteria.py` to
   accept branch (ii) once §4.1 is approved (§9.2 Q5).
10. (Added 2026-12-09.) Support definition for the TF5 latency. **Decided:** last contact (P-185 (2), `3bcec6f`).
    **Done in code, committed in `ff6148d`:** judged in `analyze_faults.py` (record verdict) and
    `criteria.py` (§5.5 TF5-latency) with tests for the exact 0.2 s boundary, a decision before last contact and a
    missing trace (NOT_CHECKABLE, never a pass).

## 11. Gaps and contradictions found in the sources (2026-12-08; updated 2026-12-10)
1. `docs/DECISION_LOG.md` P-177 (3) says the sample size comes "from VALIDATION_PLAN G4"; `docs/VALIDATION_PLAN.md` G4
   gives none (its threshold policy leaves trial counts TBD until registered). P-178 (5) says "from the step-3 pilot
   and step (3)". This draft follows P-178 (5); N = 20 decided by P-183 D2.
2. *Resolved:* `STEP4_FAULT_BLOCK_PROPOSAL.md`'s status line and TF5 row were updated in `4b2d156`.
3. `seq_tour.py` `turn_audit` builds `ok_all` without G2's per-move core slip <= 1 mm (`core_slip_mm` is recorded;
   G2 judged it). `criteria.py` judges it from the raw value.
4. `analyze_c3.py` does not judge the magnet checks; `analyze_faults.py` reports cubie penetration only. G2 judged
   both; `criteria.py` judges both.
5. *Partly resolved (revision 2a):* HD §6.4's per-handoff pose change relative to the receiver is not a field of the
   seq_tour record (`handoff_logs` hold `B_target_offset_mm`, `A2_ok`, `I1_ok`, `fuse`; stages hold
   `core_in_holder_minus_nominal_mm`); it is computed from `phase_end_core_pose` (P-185) by `handoff_pose.py` and
   `criteria.py` (§5.3). Open: D8's check on recorded clean tours and the judge/report decision.
6. *Partly resolved:* the scored runner exists (`f2544bf`); `seq_tour.py` still writes records itself and has a
   development seed guard until the P-185 (1) patch is applied.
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
12. (2026-12-10) §5.6's "stored pass differs from the recomputation" had no stored pass to compare: neither
    `seq_tour.py` nor `run.py` writes one (§9.2 Q1).
13. (2026-12-10) `analyze_faults.py` S1 expects A7d for TF5 and S5 expects KNOWN for any stop whose reason starts with
    "A2/I1", so a correct P-184 (2) stop "A2/I1 failed (A separated)" (UNKNOWN) would fail S1 and S5; `criteria.py`
    inherits this (`TF5_EXPECTED_RESTATED` TBD).
14. (2026-12-10) §7.1 asked for "a failure reason per record from the taxonomy", but most reasons are known only after
    the verdict, and the taxonomy has no void-start category (§9.2 Q2).
15. (2026-12-10) §7.3's threshold "x workers" predates D11 (one at a time); `run.py`'s memory refusal message still
    cites "no other WSL jobs" and its config comment "measured peak RSS x workers + margin" (§9.2 Q3).
16. (2026-12-10) §5.2 did not say whether pre-fault turns of fault tours are judged (§9.2 Q4).
17. (2026-12-10) Records on main lack `sim_time_s`, model audit, solved-at-t0 flag, `numerical_failures` and the
    t0 / per-turn / end cube states, which `criteria.py` needs; added under P-185 (1) on branch `p185-seqtour`
    (`c8f1eaa`, not merged); `criteria.py` reads them under the branch's field names (`ff6148d`).
18. (2026-12-10) §7.1's line citation for the record schema was stale (now cited by field); `analyze_faults.py` S1
    (TF3/TF4) and S6 read `ok_*` flags, against §7.5; resolved by naming `criteria.py` as the scored verdict (§5.5,
    §7.5).

## 12. Limitations (to be stated with any G4 result)
1. Simulation only; every `ASSUMPTION` of §0.6 applies.
2. Arm A always holds and arm B always turns (D28 README); the role swap shown is the holder swap (P-168 D-6). Turner /
   stabiliser swap not demonstrated.
3. Coax grasps and six-move sequences only; uniform over `random_scramble` restricted to the eligible set (§3.1), not
   solves (G6). Edges 5 and 6 excluded (P-183 D1, P-184 (1)), their causes not fixed.
4. The planner's checks are static; dynamics are tested only by execution.
5. No camera state; recovery after an UNKNOWN state is out of scope (G5). No replanning after a failure.
6. Faults are injected early in the tour (first eligible operation, D7), n per fault small; detection on n instances
   is not a detection rate.
7. Controllers and monitor thresholds were set on development and pilot seeds; margins (A5-tau on straddle at
   0.103-0.104 N·m against 0.1 log-only; TF5 +0.04 s against +0.2 s in 28143) are stated, not guaranteed.
8. TF5's latency reference (last contact) was chosen after seeing the TF5 records (§0.8); the first-unsupported
   latency is reported beside it.
9. The run shares the machine with another project's jobs (P-185 (3)); wall time and real-time factor are affected.
