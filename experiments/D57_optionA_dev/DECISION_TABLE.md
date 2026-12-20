# D57 option-A development: which candidate to try first after the replays, and how a candidate passes (PROPOSAL)

Status: written 2026-12-20 on branch `g4-optionA-dev` (from `g4-pr2-rca` `d028661`), under P-208 (3): option A's fix is
developed in parallel, **on development seeds only**, as a possible later extension to straddle holds. Nothing here is
in force, nothing is chosen, and **no replay, MuJoCo simulation, compile or rendering has run**. No replay result
exists yet: every row below is conditional on a pre-stated outcome that D51 wrote before any replay ran. This is not
round 3 (round 3 is c1-only, variant B, P-208 (2)). The branch is never merged; the controller insertions exist only
here.

Labels: `FACT` (read in code, a record, a committed table or a decision row), `INFERENCE`, `ASSUMPTION`, `PROPOSAL`.

## 1. Candidates on this branch and their flag-OFF identity

| Candidate | Where | Flag (default OFF) | What ON does (`PROPOSAL`) |
|---|---|---|---|
| A2 receiver roll match | `opta_hooks.Hooks` via `seq_tour.OPTA` | `OPTA = None`; `seq_tour_dev.py --candidate A2 --param mode=b\|ab` | after P1 of every B receive (own phase `A2B_k`) B rolls J7 by the encoder-only mismatch (D52 `a2_match`, unchanged); `ab`: A's R1 orientation target from B's measured gripper |
| A1 cage receive | same | `--candidate A1` + 6 required parameters | receiver closes to `qcage`, giver lowered to `f_hold_n` by a position target from its own encoder, receiver pushes `gap + excess_mm` along its pad normal and back, full close (existing H2/R2), giver restored (phases `CG1-3_k`, `CGR_k`) |
| A4 pre-turn squaring grip | same | `--candidate A4` + 6 required parameters | before each in-scope turn: B grips at straddle depth with pads orthogonal to A's pad normal (cage), A softened, B pushes and returns, A restored, B opens and retreats (phases `SQ1-6_tag`); the turn then runs unchanged |
| A5 planner exclusion | `dev_compile.py` | `--candidate off` (= `compile_batch._init(8, (5, 6, 8))` + `_one_inner`, PR2's settings) | removes named half-turn edges from the allowed set: `y2` (t18's +y edge), `ym2` (C5's -y edge), `x2` (t8's +x edge), `yy2`, `y2x2`, `all2` |
| A3p orthogonal receives | `dev_compile.py` | `--candidate off` | D51 `a3_coverage.plan_cost` variant `tie` / `tienew` / `max` on the pilot set (or `--set all`: static only); its tours run with A1 on (S3: orthogonal receives alone squared nothing) |

**A1 is implemented because a force basis can be stated** (`opta_hooks.py` docstring): the gripper is a force-limited
position servo, so a per-pad holding force is commanded as `ctrl = theta_meas + (F*k - spring_tau)/kp` from the giver's
own encoder (`FACT`: P2 `build_model.py` gain and calibration; `handoff.release` already holds this way with
`RELEASE_PRE`), which keeps P-168 D-4 ("never a mid-trial force-setting change"; `TU.set_grip` is not used). Lower
bound: `2*mu*F >= m*g*SF`, mu = 0.8 (`FACT`, `two_arm.PAD_MU`), m about 0.1 kg (`ASSUMPTION`: 26 x 3.4 g cubies +
core). The upper bound (push torque against the giver's torsional pad friction) is **not** established: it is what the
A1 sweep (§4) measures. No A1/A4 parameter has a default.

**Flag-OFF identity, static (`FACT`, run 2026-12-20, `results/flag_off_identity_2026-12-20.json`):**
`flag_off_identity.py` PASS:
- `seq_tour.py` has 9 guards `if OPTA is not None:` (no `else`, whole lines, inside functions) and the single module
  line `OPTA = None`.
- No guard stores a new local name, yields, or declares global/nonlocal, and `OPTA` is used nowhere else.
- Deleting those 20 lines gives bytes with git blob `6d77ad2e…`, the PR2 controller's `seq_tour.py` (2276c24 = d028661).
- All other 447 files of D51's 2276c24 blob table (controller, compiler, planner, cube physics and logic, tests)
  have their PR2 blob ids.

So with OPTA None the only extra work is nine `is not None` tests on a module global (`INFERENCE`: no step, no RNG
draw, no record field).

**Existing tests (`FACT`):** `tests/test_d28_seq_tour_static.py` (controller blindness, stop decisions, P-185
interface with subprocess imports), `tests/test_d42_carry_fixes.py`, `tests/test_d42_memory_fixes.py` and
`experiments/D52_receive_squaring/test_a2_match.py` all passed with the insertions (82 tests). New D57 tests: 98 (76
Python + 22 launcher), all passed, no MuJoCo.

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
- `tour_29899_c1.json` of NEW equals REF's after removing `wall_s`, and has no `optA` / `optA_log` key.
- Any difference refutes the flag-OFF identity claim. No candidate tour may then run until the cause is found; the
  failure is kept as a result.

Optional second pair, after `compile_base` exists: REF plain `seq_tour.py` against NEW `seq_tour_dev.py --candidate
off`, seed 29875 straddle, plan `out/D1/plans/base/seq_529875.json`, `--stop-after 3`. It shows the wrapper adds
nothing; same acceptance rule.

## 2. Development seeds (`FACT` source; `PROPOSAL` blocks; `dev_seeds.py`)

From the D49 seed registry (`seed_audit.py`, g6-offline-tools `00eafa0`, inventory 2026-12-19):
- Seeds 29875-29899 are "used, G4 handoff dev", and their draws 529875-529899 are "used, G4 dev seeds + 500000".
- They lie inside `seq_tour.SEEDS_OK`, so no seed-guard edit is needed.
- `dev_seeds.check_seed` refuses 28100-28199, 29899, 33000-33999, 34000-34999 and 52000-52999.

| Block | Seeds | Use |
|---|---|---|
| D1 | **29875-29880** | the one-day development test of a candidate (3 straddle odd, 3 c1 even, by parity as P-187 #12 a) |
| A1S | 29881-29886 | the A1 parameter sweep only (OPTION_DESIGNS §1.2 A1 (b) named these seeds) |
| D2 | 29887-29898 | confirmation, opened only after a candidate passed on D1; never used to tune |

Excluded:
- 28151-28199: PR2, G4 R3 and G4 reserve.
- 28100-28150: G6 v1 §3.4 fallback (ii), and G5's recording seed 28146.
- 29899: D55's G6 scaling bench, and the P-194 regression workload, which §1 uses for the identity regression only.
- G6 52000-52999 and G5 34700-34739.

Plans: draw = seed + 500000, recompiled at current code (`compile_base`).

## 3. Decision table: pre-stated replay outcome → first candidate (`PROPOSAL`)

The outcome wording is D51's, from README §7, `analyse_replay.py`, `x_t18_variants.py`, OPTION_TESTS_READY §4, §8-9
and the T10 addendum §8. "First" is the candidate whose D1 test runs first; "second" runs only if the first FAILs or
leaves the named turns above its band.

**Validity gates first:**

| # | Replay | Pre-stated outcome | Consequence |
|---|---|---|---|
| G1 | Q1 | V1 or V2 fails (void) | No t18-based choice. Rows X4-* are not used. Candidates come from the +x-edge rows (C5b, Q4, Q3) and the A2 rows only. |
| G2 | X6 | spread > 0.3° "Hns: unstable" | X4 is not interpreted (as D51 says). t18 does not choose a candidate. |
| G3 | X6 | 0.1-0.3° "between" | X4 rows apply, and the choice is marked "numerically sensitive" in the dev report. |
| G4 | C5 / C5b / X4 | E1/E2 void, or E3 undecidable | That check gives no row. Use the remaining ones. |

**Core-rotation excesses (causes 1 and 5):**

| # | Replay outcome (pre-stated) | First | Second | Why (`INFERENCE`) |
|---|---|---|---|---|
| R1 | X4 ≤ 0.5° "H1 (cause 1)" | **A1** `sides=AB` | A4 `scope=all` | t18's offset was about A's face axis, entered at A receive k18: a pad-plane axis of A. A1 at the receive squares it; A4 from +x cannot square A's face axis on a +y turn. |
| R2 | X4 1.2-1.4°, \|w_y\|/\|w\| ≥ 0.7, "Hmc (cause 5)" | **A5** `y2` | A5 `yy2` | Squaring does not remove a turn-driven rotation. Excluding t18's +y half-turn edge is the direct remedy; coverage decides first. |
| R3 | X4 "neither as stated" (incl. 0.5-1.2°: both) | **A5** `y2` | A1 `sides=AB` | Cheapest first (offline coverage, no new controller step), then the squaring part. |
| R4 | C5 ≥ 1.0° "cause 5" (−y half turn) | **A5** `ym2` (with R2: `yy2`) | A4 | Cause 5 on the −y edge too. |
| R5 | C5 ≤ 0.5° "cause 1" | **A4** `scope=all` | A1 | The C5 turn rotated 1.48° from \|r0\| 0.48°. If squaring removes it, the pre-turn residual is the lever. |
| R6 | C5 0.5-1.0° "mixed" | **A4** `scope=all` | A5 `ym2` | |
| R7 | C5b ≤ 0.3° "cause 1" | **A4** `scope=x_only` | A1 | t2/t8's +x edge: A grasp `n-x`, so A4's x_only geometry (B's +x straddle grasp, compiled and run in PR2). |
| R8 | C5b 0.3-1.0°, w_y < 0, \|w_y\|/\|w\| ≥ 0.7, "cause 1 + half-turn push" (D51's prediction) | **A4** `scope=x_only` | A5 `x2` | On the fitted line squaring leaves about 0.5° of push on t8. A5 `x2` removes +x half turns but not t2 (q = 3). |
| R9 | C5b ≥ 1.0° "move type" | **A5** `x2` | A4 x_only | t2 (prime) is untouched by A5. Its own row is Q3. |
| R10 | C5b "mixed" | A4 x_only and A5 x2, in this order | | |
| R11 | Q4 P4a "drag" (≥ 50 % of the pad-normal rotation in B's roll) | consistent with R7-R10; no change | | the rotation is turn-driven, so a pre-turn offset matters only through the roll |
| R12 | Q4 P4a "grasp/release induced" | no prepared candidate targets B's turn grasp or release: **engineering review** before any dev test for t8 | | |
| R13 | Q3 P3a "whole cube rotated in A's grip" (t2) | **A4** `scope=x_only` | A1 | a grip failure about A's pad normal. A4 squares that axis from +x. |
| R14 | Q3 P3a "core re-seat relative to A-held layer" | none of A1-A5 targets it (option E's basis); **no A candidate for t2** | | |
| R15 | Q1 P1b "layer follows the core" (grip slipped) and the pad-normal part in the roll | same as R2 (A5 `y2`) | | D51: "cause 5: a pivot between A's pads" |
| R16 | Q1 P1b "layer static" (core vs cubie motion) | no A candidate for t18 (cause 3, metric reading) | | |
| R17 | Q1c P1c fails (core ≥ 0.3° in a clean turn's roll) | weight on A5 rises over A4 for half turns | | drag is common, not specific to the failing edges |

**A2 stop (cause 2):**

| # | Replay outcome | First | Second | Why |
|---|---|---|---|---|
| S1 | Q2 P2b "rigid" (and Q2c the same reading) | **A2** `mode=ab` | A1 `sides=B` | the stated straddle mechanism stands; A2 removes the roll-mismatch part |
| S2 | Q2 P2b "twist" | **A1** `sides=B` | none | refutes the stated mechanism (X8). A2's benefit at straddle shrinks. |
| S3 | X7 (not prepared) A2 ≈ 55.78 mm | A1 `sides=AB` | A2 | the inherited offset made the stop: squaring at receives |
| S4 | Q2 and Q2c disagree | A2 is tried, but its D1 verdict is "BETWEEN" at best (control did not reproduce) | | |

**Priority when several rows fire:**
1. Validity gates.
2. Core-rotation rows: X4 over C5 for t18; C5b over Q4 for t8.
3. A2-stop rows.

A combined fix is tried only after each part passed alone on D1. Every combination is a new candidate with its own
D1 test.

## 4. Development tests (`PROPOSAL`; coded in `dev_eval.py`, launched by `run_candidate.sh`; NOT RUN)

Each test pairs ON (the candidate) with OFF (current controller) on the same D1 seeds and the same base plans. A5
and A3p are paired on the base plans for OFF and their own plans for ON. The OFF tours (`off_<seed>`) run once per
block and stop-after setting, and every candidate shares them.

**Common rules S1-S5 (every candidate):**
- **S1**: no harness error or void start (else VOID).
- **S2**: no SAFE_STOP that OFF did not have at the same op.
- **S3**: in the candidate's own phases: 0 unsupported steps, no non-pad cube contact, no arm-arm or table contact,
  cubie penetration ≤ 0.5 mm.
- **S4**: the oracle's final state is as expected when the tour completed.
- **S5**: the record's `optA` mode matches the candidate, and OFF has none.

**Candidate rules:**

| Candidate | Rules (all must PASS; a FAIL fails the candidate) | Basis |
|---|---|---|
| A2 | A2-1: \|mis_BA_z\| ≤ 0.4° after the roll, none skipped (> 4°)<br>A2-2: paired straddle first-attempt aperture lower by 0.15-0.50 mm<br>A2-3: every ON straddle first attempt ≤ 55.95 mm, no straddle retry<br>A2-4: c1 not worse by > 0.15 mm | OPTION_DESIGNS §1.2 A2 C1, C4, C2's line; A2-4 new |
| A4 | A4-1: pre-turn residual about A's y and z ≤ 0.5° on every squared turn<br>A4-2: core rotation on squared turns < 1.3° (FAIL ≥ 1.5°, BETWEEN otherwise)<br>A4-3: paired mean not worse<br>A4-4: the squaring step's own core rotation ≤ 2.0° (honesty condition; recorded per turn in `phase_end_core_pose`) | OPTION_DESIGNS §1.2 A3/A4 in-tour lines (rev. 1), A4 honesty condition |
| A1 | A1-1: mean \|residual\| about the receiver's pad-plane axes at the end of H2/R2 ≤ 0.3° (FAIL > 0.5°)<br>A1-2: no new A2/I1 retry or failure | OPTION_DESIGNS §1.2 A1 (b) |
| A3p | A3p-1: orthogonal receives ≥ 80 % in the dev plans<br>A3p-2: compile failures ≤ 5 % (P-183 D6)<br>plus the A1 rules (its tours run with A1) | OPTION_DESIGNS §1.2 A3 |
| A5 | A5-1: no excluded edge in the ON plans<br>A5-2: every ON turn passes its per-move checks (`ok_all`)<br>Coverage first (offline): PASS ≥ 99 % plannable and ≤ +1 handoff; FAIL < 95 % or ≥ +2 (exit 3 stops the launcher) | OPTION_DESIGNS §1.2 A3 lines, P-183 D6 |

**A1 sweep before A1's D1 test (pre-stated):**
- Block A1S, `--stop-after 2`, `sides=B`, `qcage=0.30`, `mass_kg=0.10`, `sf=3`.
- Grid: `f_hold_n` ∈ {4, 8, 16}, `excess_mm` ∈ {0.5, 1.0}: 6 cells.
- The OFF baseline is `--candidate off --block A1S --stop-after 2`.
- Selection rule: among cells whose S1-S5 PASS, the lowest A1-1 mean; ties go to the lower `f_hold_n`. If no cell
  passes S1-S5, A1 stops there (`INFERENCE`: the mid-air assumption failed) and the result is kept.
- A4 uses the selected cell's `f_hold_n`, `excess_mm` and `qcage`. If A4 is first and A1 has not been swept, the same
  sweep runs with `--candidate A4`.

**Verdict use:**
- PASS on D1 → the same candidate and parameters on D2, unchanged. D2 PASS is the development evidence a later V-A row
  would cite.
- FAIL → the second candidate of the row.
- Every verdict, including FAIL and VOID, is kept.
- Development results never count toward a pilot (P-193 (b)).

**Machine time per candidate on D1** (`INFERENCE`: PR2 tours 2.4-3.1 h):
- OFF baseline, once per block: 6 × 2.4-3.1 h ≈ 14-19 h, plus `compile_base` ≈ 30 min (6 × 5 min).
- ON: the same 14-19 h, plus +2-4 min per tour (A2), +5-15 (A1) or +13-20 (A4).
- `--n 4` (2 straddle + 2 c1) gives about 10-12 h for a strict one-day budget.
- A5 / A3p add a coverage run (offline, minutes to about 25 min) and about 30 min of compile.
- A1 sweep: 36 short runs ≈ 6-12 h.

Example (WSL, nothing else running):
```bash
bash /mnt/c/dev/Rubiknetic_wt_optA/experiments/D57_optionA_dev/run_candidate.sh --candidate A2 --param mode=ab --dry-run
bash /mnt/c/dev/Rubiknetic_wt_optA/experiments/D57_optionA_dev/run_candidate.sh --candidate A2 --param mode=ab
```
Guards are those of `tools/after_pilot_queue.sh`:
- one job at a time;
- no PR2, scored or other MuJoCo process (process list and libmujoco maps);
- `free -g` ≥ 5 GB before each heavy job, and a watchdog that stops a job below 2 GB available;
- flock;
- nothing written under `pilot_r2/` (checked after every job);
- resumable `.ok` / `.failed` records;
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
