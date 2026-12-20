# D57 option-A development: which candidate to try first after the replays, and how a candidate passes (PROPOSAL)

Status: written 2026-12-20 on branch `g4-optionA-dev` (from `g4-pr2-rca` `d028661`), under P-208 (3): option A's fix is
developed in parallel, **on development seeds only**, as a possible later extension to straddle holds. Nothing here is
in force, nothing is chosen, and **no replay, MuJoCo simulation, compile or rendering has run**. No replay result
exists yet: every row below is conditional on a pre-stated outcome that D51 wrote before any replay ran. This is not
round 3 (round 3 is c1-only, variant B, P-208 (2)). The branch is never merged; the controller insertions exist only
here.

**Revision 1 (2026-12-20), answering `REVIEW_OPTA_INDEPENDENT.md` (M1-M7, minors).** The changes are listed in §6
(changelog); the revision-0 text is in git history (commit `fd413d8`). This revision was committed before any D51
replay output existed: the state of `C:\dev\Rubiknetic_wt_pr2_rca\experiments\D51_pr2_rca\out\` at commit time is
recorded in §6.

Labels: `FACT` (read in code, a record, a committed table or a decision row), `INFERENCE`, `ASSUMPTION`, `PROPOSAL`.

## 1. Candidates on this branch and their flag-OFF identity

| Candidate | Where | Flag (default OFF) | What ON does (`PROPOSAL`) |
|---|---|---|---|
| A2 receiver roll match | `opta_hooks.Hooks` via `seq_tour.OPTA` | `OPTA = None`; `seq_tour_dev.py --candidate A2 --param mode=b\|ab` | after P1 of every B receive (own phase `A2B_k`) B rolls J7 by the encoder-only mismatch (D52 `a2_match`, unchanged); `ab`: A's R1 orientation target from B's measured gripper |
| A1 cage receive | same | `--candidate A1` + 6 required parameters | receiver closes to `qcage`, giver lowered to `f_hold_n` by a position target from its own encoder, receiver pushes `gap + excess_mm` along its pad normal and back, full close (existing H2/R2), giver restored (phases `CG1-3_k`, `CGR_k`) |
| A4 pre-turn squaring grip | same | `--candidate A4` + 6 required parameters | before each in-scope turn: B grips at straddle depth with pads orthogonal to A's pad normal (cage), A softened, B pushes and returns, A restored, B opens and retreats (phases `SQ1-6_tag`); the turn then runs unchanged |
| A5 planner exclusion | `dev_compile.py` | `--candidate off` (= `compile_batch._init(8, (5, 6, 8))` + `compile_batch._one`, PR2's settings) | removes named half-turn edges from the allowed set: `y2` (t18's +y edge), `ym2` (C5's -y edge), `x2` (t8's +x edge), `yy2`, `y2x2`, `all2` |
| A3p orthogonal receives | `dev_compile.py` | `--candidate off` | D51 `a3_coverage.plan_cost` variant `tie` / `tienew` / `max` on the pilot set (or `--set all`: static only); its tours run with A1 on (S3: orthogonal receives alone squared nothing) |

**A1 is implemented because a force basis can be stated** (`opta_hooks.py` docstring): the gripper is a force-limited
position servo, so a per-pad holding force is commanded as `ctrl = theta_meas + (F*k - spring_tau)/kp` from the giver's
own encoder (`FACT`: P2 `build_model.py` gain and calibration; `handoff.release` already holds this way with
`RELEASE_PRE`), which keeps P-168 D-4 ("never a mid-trial force-setting change"; `TU.set_grip` is not used). Lower
bound: `2*mu*F >= m*g*SF`, mu = 0.8 (`FACT`, `two_arm.PAD_MU`), m about 0.1 kg (`ASSUMPTION`: 26 x 3.4 g cubies +
core). The upper bound (push torque against the giver's torsional pad friction) is **not** established: it is what the
A1 sweep (§4) measures. No A1/A4 parameter has a default.

Revision 1 (review m7): the giver's target is ramped at the gripper's `CLOSE_RATE` (as a close), not over a fixed
0.2 s, so the grip falls from about 50 N to `f_hold_n` no faster than a close raises it; `T_GRIP` = 0.2 s is the
minimum ramp. After the settle the hook logs the static-model pad force from the giver's own encoder
(`squeeze_force(ctrl, theta)`, `realized_f_hold_n`) and whether the target is within the drive range. dF/dθ is about
1 N/mrad, so this is a model reading, not a force measurement.

**Flag-OFF identity, static (`FACT`, run 2026-12-20, `results/flag_off_identity_2026-12-20.json`):**
`flag_off_identity.py` PASS:
- `seq_tour.py` has 9 guards `if OPTA is not None:` (no `else`, whole lines, inside functions) and the single module
  line `OPTA = None`.
- No guard stores a new local name, yields, or declares global/nonlocal, and `OPTA` is used nowhere else.
- Deleting those 20 lines gives bytes with git blob `6d77ad2e…`, the PR2 controller's `seq_tour.py` (2276c24 = d028661).
- All other 447 files of D51's 2276c24 blob table (controller, compiler, planner, cube physics and logic, tests)
  have their PR2 blob ids.

So with OPTA None the only extra work is nine `is not None` tests on a module global (`INFERENCE`: no step, no RNG
draw, no record field). Wording corrected in revision 1 (review §1, m1): the guards do not leave every function's
name table unchanged. A guard's reference to a local turns it into a cell variable (`a_receive`'s `k`) and adds free
variables to the nested functions `r1`, `b_receive` and `do_turn`. No name changes between local and global, and the
values and the floating-point arithmetic are the same. Line numbers after line 136 shift, so a traceback text would
differ.

**Existing tests (`FACT`):** `tests/test_d28_seq_tour_static.py` (controller blindness, stop decisions, P-185
interface with subprocess imports), `tests/test_d42_carry_fixes.py`, `tests/test_d42_memory_fixes.py` and
`experiments/D52_receive_squaring/test_a2_match.py` all passed with the insertions (82 tests). D57 tests: see
`README.md` (all with fakes, no MuJoCo).

**Flag-OFF identity, dynamic: NOT RUN. Exact command and acceptance rule (`PROPOSAL`):** run it once, before the first
candidate tour, one job at a time, with at least 5 GB available. The workload is P-194's bitwise prefix regression
workload (seed 29899 c1, `d22_tour.json`, handoff 5). REF is the detached Windows-git checkout of 2276c24 made by
`AFTER_PILOT_FAIL_PATH.md` step 5, with the robot model linked and the magnet table copied:

```bash
# REF: the PR2 controller
cd /mnt/c/dev/Rubiknetic_wt_pr2_code && OMP_NUM_THREADS=1 PYTHONPATH=/mnt/c/dev/Rubiknetic_wt_pr2_code/src \
  /home/fwdev/.venvs/rubiknetic/bin/python -B -u experiments/D28_g4_planner/seq_tour.py --seed 29899 --hold c1 \
  --plan experiments/D28_g4_planner/results/compiled/d22_tour.json --stop-after 5 --out /home/fwdev/d57_regress/ref --tag c1
# NEW: this branch, plain command line (OPTA None)
cd /mnt/c/dev/Rubiknetic_wt_optA && OMP_NUM_THREADS=1 PYTHONPATH=/mnt/c/dev/Rubiknetic_wt_optA/src \
  /home/fwdev/.venvs/rubiknetic/bin/python -B -u experiments/D28_g4_planner/seq_tour.py --seed 29899 --hold c1 \
  --plan experiments/D28_g4_planner/results/compiled/d22_tour.json --stop-after 5 --out /home/fwdev/d57_regress/new --tag c1
# compare, both directions (equal row counts) and the records
cd /mnt/c/dev/Rubiknetic_wt_optA/experiments/D28_g4_planner
/home/fwdev/.venvs/rubiknetic/bin/python -B cmp_prefix.py /home/fwdev/d57_regress/new /home/fwdev/d57_regress/ref 29899_c1
/home/fwdev/.venvs/rubiknetic/bin/python -B cmp_prefix.py /home/fwdev/d57_regress/ref /home/fwdev/d57_regress/new 29899_c1
```

**Acceptance rule:**
- Both `cmp_prefix.py` runs print `"pass": true` for trace and signals.
- Neither record has a `harness_error` (revision 1, review m1: a traceback text would differ by line numbers alone,
  so a harness error is not compared, it fails the regression).
- `tour_29899_c1.json` of NEW equals REF's after removing `wall_s`, and has no `optA` / `optA_log` key.
- Before either run, `flag_off_identity.py --manifest <PR2 MANIFEST.json>` passes in both checkouts (revision 1,
  review m12): the git-ignored artifacts that both runs link (robot model, gripper calibration, meshes, magnet table)
  have the PR2 manifest's sha256. Without this, REF and NEW could share a drifted artifact and still agree.
- Any difference refutes the flag-OFF identity claim. No candidate tour may then run until the cause is found; the
  failure is kept as a result.

Optional second pair, after `compile_base` exists: REF plain `seq_tour.py` against NEW `seq_tour_dev.py --candidate
off`, seed 29875 straddle, plan `out/D1/plans/base/seq_529875.json`, `--stop-after 3`. It shows the wrapper adds
nothing; same acceptance rule.

## 2. Development seeds (`FACT` source; `PROPOSAL` blocks; `dev_seeds.py`)

From the D49 seed registry (`seed_audit.py`, g6-offline-tools `00eafa0`, inventory 2026-12-19):
- Seeds 29875-29899 are "used, G4 handoff dev", and their draws 529875-529899 are "used, G4 dev seeds + 500000".
- They lie inside `seq_tour.SEEDS_OK`, so no seed-guard edit is needed. (Seeds outside `SEEDS_OK` would need a
  `seq_tour.py` edit, which would break the flag-OFF identity, so no fresh seeds are available to this branch.)
- `dev_seeds.check_seed` refuses 28100-28199, 29899, 33000-33999, 34000-34999 and 52000-52999.

| Block | Seeds | Use |
|---|---|---|
| D1 | **29875-29880** | the one-day development test of a candidate (3 straddle odd, 3 c1 even, by parity as P-187 #12 a) |
| A1S | 29881-29886 | the A1 and A4 parameter sweeps only (OPTION_DESIGNS §1.2 A1 (b) named these seeds for A1; A4 added in revision 1, review M1) |
| D2 | 29887-29898 | confirmation of a candidate that passed on D1: **reused development seeds; not held out** (rule below) |

**D2 is not held out (revision 1, review M5).** Seeds 29878-29899 were used to develop the controller that serves as
OFF:
- D26 README:105 (monitor thresholds checked on 29878-29880) and :137 (seeds used 29878-29888);
- `seq_tour.py:567` and `:812` (29889, 29899);
- P-173 and P-180 ("all used");
- the plan draws 529875-529899 were used by P-183.

So D2 is held out from the candidate only, never from the controller it is compared against.

**D2 rule (`PROPOSAL`; enforced by `run_candidate.sh` and recorded by `dev_eval.py`):**
- D2 runs a candidate label only after D1's evaluation of the same label has verdict PASS.
- The ON-code and eval-code hashes of the D2 jobs must equal those recorded by that label's D1 jobs (§4, code
  version). The candidate and its parameters are frozen between D1 and D2.
- D2 runs once per label. A D2 result is never followed by a parameter change on that label: a changed candidate is a
  new label and needs its own D1 PASS first.
- The OFF baseline on D2 (`--candidate off --block D2`) runs only when some label has a D1 PASS.
- No sweep uses D2.
- Every D2 evaluation record carries `"held_out": "candidate only: reused development seeds, not held out from the
  OFF controller"`.

Excluded:
- 28151-28199: PR2, G4 R3 and G4 reserve.
- 28100-28150: G6 v1 §3.4 fallback (ii), and G5's recording seed 28146.
- 29899: D55's G6 scaling bench, and the P-194 regression workload, which §1 uses for the identity regression only.
- G6 52000-52999 and G5 34700-34739.

Plans: draw = seed + 500000, recompiled at current code (`compile_base`).

## 3. Decision table: pre-stated replay outcome → order of candidates (`PROPOSAL`)

The outcome wording is D51's, from README §7, `analyse_replay.py`, `x_t18_variants.py`, OPTION_TESTS_READY §4, §8-9
and the T10 addendum §8. "First" is the candidate whose D1 test runs first; "second" runs only if the first FAILs or
leaves the named turns above its band. **`decide.py` implements this section** (`python -B decide.py --fired R2,R7,S1
[--void C5] [--x6 stable|between|unstable] [--q1-void]`); `test_d57_decide.py` checks that every row below has the
same check, First and Second as `decide.ROWS`.

### 3.1 Validity gates

| # | Replay | Pre-stated outcome | Consequence |
|---|---|---|---|
| G1 | Q1 | V1 or V2 fails (void) | No t18-based choice. Only rows of C5b, Q4, Q3, Q2/Q2c, X7 are used (the +x-edge rows and the A2-stop rows). |
| G2 | X6 | spread > 0.3° "Hns: unstable" | X4 is not interpreted (as D51 says). t18 does not choose a candidate through X4. |
| G3 | X6 | 0.1-0.3° "between" | X4 rows apply, and the choice is marked "numerically sensitive" in the dev report. |
| G4 | any check | void, or undecidable (e.g. E1/E2 void, E3 undecidable) | That check gives no row. Use the remaining ones. |

**No row → no candidate (revision 1, review m8).** An outcome that has no row here gives no candidate from that check.
Examples: Q3 "mixed", Q4 UNDECIDABLE, a Q1 P1b reading other than the two below, and X4's flagged E3 band 0.3-0.5°.
The same holds for a row whose First is "none".

### 3.2 Rows

Events (the PR2 event each check is about; used by §3.3):
- E18: s28151 t18, the +y half turn;
- E4: s28154 t4, the -y half turn (the C5 turn);
- E8: s28157 t8 and s28160 t8, the +x half-turn edge;
- E2: s28153 t2, the +x prime turn;
- K7: s28153 k7, the straddle receive stopped at A2 (cause 2).

**Core-rotation excesses (causes 1 and 5):**

| # | Check | Replay outcome (pre-stated) | First | Second | Event | Why (`INFERENCE`) |
|---|---|---|---|---|---|---|
| R1 | X4 | X4 ≤ 0.5° "H1 (cause 1)" | **A1** `sides=AB` | A4 `scope=all` | E18 | t18's offset was about A's face axis, entered at A receive k18: a pad-plane axis of A. A1 at the receive squares it; A4 from +x cannot square A's face axis on a +y turn. |
| R2 | X4 | X4 1.2-1.4°, \|w_y\|/\|w\| ≥ 0.7, "Hmc (cause 5)" | **A5** `y2` | A5 `yy2` | E18 | Squaring does not remove a turn-driven rotation. Excluding t18's +y half-turn edge is the direct remedy; coverage decides first. |
| R3 | X4 | X4 "neither as stated" (incl. 0.5-1.2°: both; not the flagged E3 band 0.3-0.5°) | **A5** `y2` | A1 `sides=AB` | E18 | Cheapest first (offline coverage, no new controller step), then the squaring part. |
| R4 | C5 | C5 ≥ 1.0° "cause 5" (−y half turn) | **A5** `ym2` | A4 `scope=all` | E4 | Cause 5 on the −y edge too. With R2, the merged A5 variant is `yy2` (§3.3). |
| R5 | C5 | C5 ≤ 0.5° "cause 1" | **A4** `scope=all` | A1 `sides=AB` | E4 | The C5 turn rotated 1.48° from \|r0\| 0.48°. If squaring removes it, the pre-turn residual is the lever. |
| R6 | C5 | C5 0.5-1.0° "mixed" | **A4** `scope=all` | A5 `ym2` | E4 | |
| R7 | C5b | C5b ≤ 0.3° "cause 1" | **A4** `scope=x_only` | A1 `sides=AB` | E8 | t2/t8's +x edge: A grasp `n-x`, so A4's x_only geometry (B's +x straddle grasp, compiled and run in PR2). |
| R8 | C5b | C5b 0.3-1.0°, w_y < 0, \|w_y\|/\|w\| ≥ 0.7, "cause 1 + half-turn push" (D51's prediction) | **A4** `scope=x_only` | A5 `x2` | E8 | On the fitted line squaring leaves about 0.5° of push on t8. A5 `x2` removes +x half turns but not t2 (q = 3). |
| R9 | C5b | C5b ≥ 1.0° "move type" | **A5** `x2` | A4 `scope=x_only` | E8 | t2 (prime) is untouched by A5. Its own row is Q3. |
| R10 | C5b | C5b "mixed" | **A4** `scope=x_only` | A5 `x2` | E8 | |
| R11 | Q4 | Q4 P4a "drag" (≥ 50 % of the pad-normal rotation in B's roll) | none (consistent with R7-R10; no change) | | E8 | the rotation is turn-driven, so a pre-turn offset matters only through the roll |
| R12 | Q4 | Q4 P4a "grasp/release induced" | none: no prepared candidate targets B's turn grasp or release; **engineering review** before any dev test for t8 | | E8 | |
| R13 | Q3 | Q3 P3a "whole cube rotated in A's grip" (t2) | **A4** `scope=x_only` | A1 `sides=AB` | E2 | a grip failure about A's pad normal. A4 squares that axis from +x. |
| R14 | Q3 | Q3 P3a "core re-seat relative to A-held layer" | none: none of A1-A5 targets it (option E's basis); no A candidate for t2 | | E2 | |
| R15 | Q1 | Q1 P1b "layer follows the core" (grip slipped) and the pad-normal part in the roll | **A5** `y2` (as R2) | | E18 | D51: "cause 5: a pivot between A's pads" |
| R16 | Q1 | Q1 P1b "layer static" (core vs cubie motion) | none: no A candidate for t18 (cause 3, metric reading) | | E18 | |
| R17 | Q1c | Q1c P1c fails (core ≥ 0.3° in a clean turn's roll) | modifier: A5 goes before A4 in §3.3 whatever the counts | | (all) | drag is common, not specific to the failing edges |

**A2 stop (cause 2):**

| # | Check | Replay outcome | First | Second | Event | Why |
|---|---|---|---|---|---|---|
| S1 | Q2/Q2c | Q2 P2b "rigid" (and Q2c the same reading) | **A1** `sides=B` | A2 `mode=ab` | K7 | Revision 1 (review M2): "rigid" means the stated straddle mechanism stands, and D51 places k7's tail in the inherited cube-in-A offset, not B's roll mismatch (`OPTION_DESIGNS.md:52`). D51's cause-2 fixes are "per-hold band; square the cube before receives; c1-only receives" (`README.md:374`), and roll matching is not among them. So squaring at B's receives comes first, and A2 second (it removes only the roll-mismatch part). |
| S2 | Q2/Q2c | Q2 P2b "twist" | **A1** `sides=B` | none | K7 | refutes the stated mechanism (X8). A2's benefit at straddle shrinks. |
| S3 | X7 | X7 (not prepared) A2 ≈ 55.78 mm | **A1** `sides=AB` | A2 `mode=ab` | K7 | the inherited offset made the stop: squaring at receives |
| S4 | Q2-vs-Q2c | Q2 and Q2c disagree | **A2** `mode=ab` | | K7 | A2 is tried, but its D1 verdict is "BETWEEN" at best (control did not reproduce) |

### 3.3 Priority when several rows fire (revision 1, review M3: one fixed order, stated before any result)

1. **Validity gates** (§3.1) remove rows.
2. **One governing row per event.** Within an event the row of the higher-priority check governs, and the other
   rows of that event are recorded and not used:
   - E18: X4 over Q1;
   - E8: C5b over Q4;
   - K7: Q2-vs-Q2c (S4) over X7 (S3) over Q2/Q2c (S1, S2);
   - E4 (C5) and E2 (Q3) have one check each.

   (Revision 0 wrote "X4 over C5 for t18", but C5 is about t4. C5 now governs its own event, E4.)
3. **No row → no candidate** (§3.1).
4. **Order of the First candidates.** Candidates are merged per family:
   - A5's edge sets are united and mapped to the smallest named variant that contains them (y2+ym2 → `yy2`, y2+x2
     → `y2x2`, ym2+x2 → `all2`);
   - A4 x_only + all → `all`;
   - A1 B + AB → `AB`.

   Families are ordered by the number of events whose governing row names them First, descending. Ties are broken
   A5 → A4 → A1 → A2 (offline and plan-only first, then by added controller steps). If R17 fired, A5 goes before A4
   whatever the counts.
5. **Second candidates.** After every First family has been tried (each FAILed, or left its events above band), the
   governing rows' Second entries whose family has not been tried run next, ordered the same way.

A combined fix is tried only after each part passed alone on D1. Every combination is a new candidate with its own
D1 test.

## 4. Development tests (`PROPOSAL`; coded in `dev_eval.py`, launched by `run_candidate.sh`; NOT RUN)

Each test pairs ON (the candidate) with OFF (current controller) on the same D1 seeds and the same base plans. A5
and A3p are paired on the base plans for OFF and their own plans for ON. The OFF tours (`off_<seed>`) run once per
block and stop-after setting, and every candidate shares them.

**Plan-aware pairing (revision 1, review M6).** ON and OFF events are matched by identity, not by op or handoff index
(`dev_eval.plan_identity`):
- a handoff is identified by (kind, A grasp, B grasp, occurrence of that triple in the plan);
- a turn by (move, side, A grasp, occurrence);
- a SAFE_STOP by the identity of its op.

The plan is the file named in each record's `plan` field. For A1, A2 and A4, ON and OFF run the same base plan, so
identity and index agree. S5 checks this: the same plan file for A1/A2/A4, a different one for A5/A3p. For A5 and
A3p an identity exists in both runs only where both plans use that edge in the same order. Otherwise the ON event has
no OFF counterpart and counts as new. If a plan cannot be read, the rule is UNDECIDABLE.

**Common rules S1-S5 (every candidate):**
- **S1**: no harness error or void start (else VOID).
- **S2**: no SAFE_STOP that OFF did not have at the same op identity with the same reason.
- **S3**: in the candidate's own phases: 0 unsupported steps, no non-pad cube contact, no arm-arm or table contact,
  cubie penetration ≤ 0.5 mm.
- **S4**: the oracle's final state is as expected when the tour completed.
- **S5**: the record's `optA` mode matches the candidate, OFF has none, and the plan files are as labelled (above).

**Candidate rules:**

| Candidate | Rules (all must PASS; a FAIL fails the candidate) | Basis |
|---|---|---|
| A2 | A2-1: \|mis_BA_z\| ≤ 0.4° after the roll, none skipped (> 4°)<br>A2-2: paired straddle first-attempt aperture lower by 0.15-0.50 mm<br>A2-3: every ON straddle first attempt ≤ 55.95 mm, no straddle retry<br>A2-4: c1 not worse by > 0.15 mm | OPTION_DESIGNS §1.2 A2 C1, C4, C2's line; A2-4 new |
| A4 | A4-1: pre-turn residual about A's y and z ≤ 0.5° on every squared turn<br>A4-2: core rotation on squared turns < 1.3° (FAIL ≥ 1.5°, BETWEEN otherwise)<br>A4-3: paired mean not worse<br>A4-4: the squaring step's own core rotation ≤ 2.0° (honesty condition; recorded per turn in `phase_end_core_pose`) | OPTION_DESIGNS §1.2 A3/A4 in-tour lines (rev. 1), A4 honesty condition |
| A1 | A1-1: mean \|residual\| about the receiver's pad-plane axes at the end of H2/R2 ≤ 0.3° (FAIL > 0.5°)<br>A1-2: no new A2/I1 retry or failure (matched by handoff identity) | OPTION_DESIGNS §1.2 A1 (b) |
| A3p | A3p-1: orthogonal receives ≥ 80 % in the dev plans<br>A3p-2: compile failures ≤ 5 % (P-183 D6)<br>plus the A1 rules (its tours run with A1) | OPTION_DESIGNS §1.2 A3 |
| A5 | A5-1: no excluded edge in the ON plans<br>A5-2: every ON turn passes its per-move checks (`ok_all`)<br>Coverage first (offline): PASS ≥ 99 % plannable and ≤ +1 handoff; FAIL < 95 % or ≥ +2 (exit 3 stops the launcher) | OPTION_DESIGNS §1.2 A3 lines, P-183 D6 |

Recorded, not judged (revision 1):
- m6: the cube's displacement across the A1/A4 push. This is the core position in the pushing gripper's frame
  before the push and at the end of the candidate's phases (`phase_end_core_pose`, audit, after the run), in
  `displacement_mm` of the A1-1 / A4-1 details. The in-grip estimate is not updated: that would need a `seq_tour.py`
  edit (breaking the identity) or a cube-pose read (P-16).
- m13: the receive geometry of every A1 receive: `parallel` when the receiver's pad normal lies along the giver's
  (\|nA·nB\| > 0.7, from both grippers' FK), else `orthogonal`. A1-1 is reported per geometry as well.

**A1 sweep before A1's D1 test (pre-stated):**
- Block A1S, `--stop-after 2`, `sides=B`, `qcage=0.30`, `mass_kg=0.10`, `sf=3`.
- Grid: `f_hold_n` ∈ {4, 8, 16}, `excess_mm` ∈ {0.5, 1.0}: 6 cells.
- The OFF baseline is `--candidate off --block A1S --stop-after 2`.
- Selection rule (`sweep.py select --candidate A1`): among cells whose S1-S5 PASS, the lowest A1-1 mean; ties go to
  the lower `f_hold_n`, then the lower `excess_mm`. If no cell passes S1-S5, A1 stops there (`INFERENCE`: the
  mid-air assumption failed) and the result is kept.
- Deviation from OPTION_DESIGNS §1.2 A1 (b) (revision 1, review m10): that design described a single
  `--start extended` handoff. The sweep runs `seq_tour.py --stop-after 2` instead (two handoffs from the tour start:
  one B receive, one A receive), because `seq_tour.py` has no `--start extended` mode and adding one would break the
  flag-OFF identity.
- Geometry covered (revision 1, review m13): which receives of the A1S plans are parallel or orthogonal is known only
  after `compile_base`. The hook logs the geometry of every receive, and the sweep's verdict states it. If the sweep
  contains only one geometry, the D1 test is the first exercise of the other, and the dev report says so.
- A side (revision 1, review m11): the sweep tunes `sides=B`. When the chosen row calls `sides=AB` (R1, R3, R5, R7,
  R13, S3), one confirmation run follows the selection: `sides=AB` at the selected cell, block A1S,
  `--stop-after 2` (the same OFF baseline). If its S1-S5 PASS, D1 runs `sides=AB`. If not, D1 runs `sides=B`, and
  the dev report states that A's push failed on A1S.

**A4 sweep (revision 1, review M1; pre-stated now, before any result):**
- When it runs: A4 is in the order (§3.3) and A1 has not been swept. If A1 has been swept, A4 uses A1's selected
  `f_hold_n`, `excess_mm` and `qcage` and no A4 sweep runs.
- Block A1S (the launcher and `seq_tour_dev.py` accept A4 there), the scope given by §3.3's merged variant,
  `qcage=0.30`, `mass_kg=0.10`, `sf=3`. Grid: `f_hold_n` ∈ {4, 8, 16}, `excess_mm` ∈ {0.5, 1.0}: 6 cells.
- Stop-after, per seed (`--stop-after a4`): `sweep.py stops` reads each seed's compiled base plan. K is the number of
  handoffs before that plan's first in-scope turn, so the tour stops before handoff K+1 and the first in-scope turn
  is included:
  - in-scope for `x_only`: A's grasp is `n±x` (A's approach along world x);
  - in-scope for `all`: any turn.

  This plan reading is an `INFERENCE` about the hook's runtime choice, which uses A's FK. A seed with no in-scope turn
  is left out of the sweep and recorded. If fewer than 4 of the 6 seeds remain, the A4 sweep is UNDECIDABLE and A4
  is not tried (kept). The OFF baseline uses the same per-seed K (output folder `A1S_a4<scope>`).
- Selection rule (`sweep.py select --candidate A4`): among cells whose S1-S5 PASS, with at least one squared turn
  (A4-0 decided) and A4-4 PASS, the lowest A4-1 metric (the largest pre-turn residual about A's y or z over the
  squared turns). Ties go to the lower `f_hold_n`, then the lower `excess_mm`. If no cell qualifies, A4 stops there
  and the result is kept.

**Verdict use:**
- PASS on D1 → the same candidate and parameters on D2, unchanged (§2 D2 rule). A D2 PASS is the development evidence
  a later V-A row would cite, always with the words "reused development seeds; not held out" (review M5).
- FAIL → the next candidate in §3.3's order.
- Every verdict, including FAIL and VOID, is kept.
- Development results never count toward a pilot (P-193 (b)).

**Code version per job (revision 1, review M7).** Every `.ok` record carries:
- a code group (`off`, `on`, `eval`, `offline`) and the sha1 of that group's files, listed in `<job>.code`;
- sha1 of the git-ignored artifacts: the robot model XML, the gripper calibration JSON and the magnet table;
- the worktree's HEAD, read from its gitdir without a git call.

The groups:
- `off`: `seq_tour.py`, `dev_compile.py`, `dev_seeds.py`, the 2276c24 blob table, and the artifacts;
- `on`: `off` plus `opta_hooks.py`, `a2_match.py` and `seq_tour_dev.py`;
- `eval`: `dev_eval.py`, `a2_match.py`, `dev_compile.py`, `dev_seeds.py` and `sweep.py`.

On resume, a recorded success whose group hash differs from the current one refuses the launch (exit 2) and lists the
changed files. The identity job re-runs at every launch (it is offline and takes seconds), so the 447 table files are
re-checked each time. Git does not work in WSL for this worktree, hence file hashes.

**Machine time per candidate on D1** (`INFERENCE`: PR2 tours 2.4-3.1 h):
- OFF baseline, once per block: 6 × 2.4-3.1 h ≈ 14-19 h, plus `compile_base` ≈ 30 min (6 × 5 min).
- ON: the same 14-19 h, plus +2-4 min per tour (A2), +5-15 (A1) or +13-20 (A4).
- A first candidate therefore needs OFF and ON: about 29-39 h on 6 seeds.
- `--n 4` (2 straddle + 2 c1): about 10-12 h for ON alone, and about 20-25 h when OFF must also run (corrected in
  revision 1, review m5). Later candidates on the same block reuse OFF.
- A5 / A3p add a coverage run (offline, minutes to about 25 min) and about 30 min of compile.
- A1 sweep: 36 short runs ≈ 6-12 h. The A4 sweep is similar (the stop includes at least one turn), plus its own OFF
  baseline.

Example (WSL, nothing else running):
```bash
bash /mnt/c/dev/Rubiknetic_wt_optA/experiments/D57_optionA_dev/run_candidate.sh --candidate A2 --param mode=ab --dry-run
bash /mnt/c/dev/Rubiknetic_wt_optA/experiments/D57_optionA_dev/run_candidate.sh --candidate A2 --param mode=ab
```
Guards are those of `tools/after_pilot_queue.sh`, plus (revision 1):
- one job at a time;
- **one machine-wide lock**, shared with `tools/after_pilot_queue.sh` (revision 1, review M4):
  - the lock is the queue's own lock file, `/mnt/c/dev/Rubiknetic_wt_pr2_rca/experiments/D51_pr2_rca/out/queue/.lock`;
  - the launcher opens it read-only and never creates it. If it is absent, the launcher refuses;
  - it holds the lock (`flock`) around every heavy job, from the gate check to the job's end;
  - the queue holds it for its whole run, so neither launcher starts a MuJoCo job while the other runs one;
  - `NOTE_FOR_QUEUE_BRANCH.md` lists what the queue side could add;
- no PR2, scored or other MuJoCo process. The process pattern now also names `after_pilot_queue.sh`,
  `option_test.sh`, other `run_candidate.sh` instances, `replay*.py` (e.g. `replay_pr2_t2.py`) and
  `x_t18_variants.py`. The launcher's own process tree is excluded by ancestry, not only by direct children. The
  check covers every WSL process, whichever project it belongs to: it is conservative, and it also blocks on
  unrelated MuJoCo jobs. Windows-side processes and the host's memory outside WSL are not seen (review m4);
- `free -g` ≥ 5 GB before each heavy job, and a watchdog that stops a job below 2 GB available;
- a per-output-folder flock as well;
- nothing written under `pilot_r2/` (checked after every job). The `pilot_r2` folder must exist at start (review m3);
- resumable `.ok` / `.failed` records with the code version (above);
- robot model and magnet table must be reachable in this worktree (git-ignored, as step 5).

## 5. Not done here

- No replay, MuJoCo simulation, compile, rendering or bit-identical regression ran.
- `docs/DECISION_LOG.md` and the master specification are unchanged.
- No file under `experiments/E9_scored_g4/pilot_r2/` was opened or written.
- The main tree and the OneDrive copy were not touched.
- A1/A4's mid-air squaring is untested (`ASSUMPTION` until the sweep).
- A4 `scope=all` on ±y turns is kinematically unchecked: B's +x straddle grasp beside an A `n-y` grasp was never
  compiled. Contacts in SQ phases fail S3 if it collides.
- X7 and X5 are not prepared.
- Any use of these candidates beyond development needs the V-A rows (`G4_ROUND3_PROPOSAL_DRAFT.md` §A(a)) and the
  user's approval.

## 6. Changelog

**Revision 1, 2026-12-20**, answering `REVIEW_OPTA_INDEPENDENT.md` (responses in `REVIEW_OPTA_RESPONSES.md`).
Revision 0 is commit `fd413d8` (`git show fd413d8:experiments/D57_optionA_dev/DECISION_TABLE.md`).

| Where | Change | Finding |
|---|---|---|
| §3.2 S1 | First A2 `mode=ab` → **A1 `sides=B`**; Second A1 `sides=B` → A2 `mode=ab` | M2 |
| §3.2 | Rows gain a Check and an Event column. R4's "(with R2: `yy2`)" moved to §3.3's merge rule. R10's "A4 x_only and A5 x2, in this order" is written as First / Second. R11, R12, R14 and R16 are written as "none". R17 is a stated modifier. | M3, m8 |
| §3.3 | New fixed order across events: one governing row per event, families counted over events, ties A5 → A4 → A1 → A2, R17 modifier, then Seconds. Revision 0's "X4 over C5 for t18" corrected (C5 is t4). `decide.py` implements it. | M3 |
| §3.1 | "No row → no candidate"; G1's kept checks listed; G4 covers any check | m8 |
| §2 | A1S also serves the A4 sweep. D2 "never used to tune" → "reused development seeds; not held out", plus the D2 rule | M1, M5 |
| §4 | A4 sweep pre-stated: block, per-seed stop, grid, selection, minimum seeds | M1 |
| §4 | Plan-aware pairing for S2 and A1-2. S5 also checks the plan files. | M6 |
| §4 | Code version per job; identity re-run at every launch | M7, m12 |
| §4 | Machine-wide lock shared with the queue; process pattern; gate scope stated; `pilot_r2` must exist | M4, m3, m4 |
| §4 | Time estimate with OFF | m5 |
| §4 | A1 sweep: deviation from `--start extended` stated; geometry logged and stated; `sides=AB` confirmation run | m10, m11, m13 |
| §4 | Displacement across the push recorded | m6 |
| §1 | Ramp at `CLOSE_RATE` and realized force logged; "name resolution unchanged" corrected; "no `harness_error`" and the manifest artifact check added to the dynamic acceptance rule | m7, m1, m12 |
| §4 Verdict use | FAIL → next in §3.3's order (was: the row's second) | M3 |

Unchanged:
- every outcome threshold;
- every candidate rule S1-S5, A1-A5 (apart from the matching method);
- the seeds of D1, A1S and D2;
- the A1 sweep grid.

**D51 replay output at the time this revision was committed (`FACT`, read 2026-12-20 19:13 UTC, and again just
before the commit):** `C:\dev\Rubiknetic_wt_pr2_rca\experiments\D51_pr2_rca\out\` contains exactly one file,
`out/queue/.lock`, 0 bytes, modified 2026-12-20 17:23:44 UTC. It holds no `queue.log`, no job record, no replay folder
and no replay output. No replay result existed when these rows were fixed.
