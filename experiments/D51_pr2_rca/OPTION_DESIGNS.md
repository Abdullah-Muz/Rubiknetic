# D51 option designs: what options A, B and E of the G4 scope brief would cost (PROPOSAL, nothing implemented)

> **Status note (2026-12-22, docs-status-sync):** an option was chosen: round 3 = c1 holds only (variant B, P-208 (2), confirmed P-209 to P-212); option A is developed in parallel on development seeds only (P-208 (3)); options D and E were not chosen (P-208 (4)). Kept as written.

Status: UNSCORED design note, written 2026-12-19 while the PR2 pilot was still running. It feeds
`docs/G4_SCOPE_DECISION_BRIEF_DRAFT.md` (options A, B, E). **It recommends no option.** The user decides after the
pilot (P-199 (2), P-202 (1)).

Sources:
- Every PR2 number comes from the six finished tours s28151-s28156 (P-203: interim results were seen at 6 of 10), via
  the committed D51 tables, plus the six D10 tours.
- Tours 7-10 and `pilot_r2/logs/` were not read.
- Nothing under `pilot_r2/` was opened or written. The only inputs are this folder's `tables/` and the D22 static
  reach map.

What was not done:
- No MuJoCo simulation, replay, compile or rendering ran.
- No frozen file was edited.
- `docs/DECISION_LOG.md` and the master specification were not edited.

New file: `option_numbers.py`.
- Offline; reads only `tables/*.csv` and `experiments/D22_face_reach/results/reach.json`.
- Runs in 0.6 s using 25 MB; two runs give byte-identical output.
- It writes `results/option_numbers.json`. Every "S1"-"S6" reference below points into that file.

Labels:
- `FACT`: read in the code, a decision row or a committed table, or computed from one.
- `INFERENCE`: reasoned or computed from facts.
- `ASSUMPTION`: taken as given without a check.
- `PROPOSAL`: a design, not decided and not built.

Every statistic here was chosen after the PR2 interim read, so all of them are exploratory.

---

## Revision 1 (2026-12-20): numbers and premises after the independent review and X1-X3

Written after merging `g4-rca-review` (review `0f71be6`, X1-X3 `1cd3694`, README revision 1 `c770783`, brief revision
`4c98491`). Still before tours 7-10 were read; still no MuJoCo run. The revised cause ranking (README §1-6 revision 1,
brief §2): **1** inherited offsets (cause 1), mainly t2; **2** move type, NEW cause 5 (±y half turns rotate the core
about A's pad normal regardless of the offset), mainly t18; **3** the A2 band (cause 2), linked to cause 1 (k7's tail
was the inherited cube-in-A offset, −1.60°, not B's roll mismatch, +1.80°, ordinary); **4** limits/metric (cause 3);
**5** torque (cause 4), weak.

Each item of the brief's §2.1 list, with its status here (the original text below is kept and marked "[Rev. 1]"):

| Item (brief §2.1) | Status | Reason (`FACT` from X1-X3 / the review unless marked) |
|---|---|---|
| §0 fact 3, S5: "the core re-seats mostly about A's pad normal" in 6 of 7 turns ≥ 1.5° | **revised** | The axis split stays (`FACT`, S5: in 6 of 7 the in-turn rotation is mainly about A's pad normal). The word "re-seat" is withdrawn: X3 found 0 of 7 turns > 1.5° re-seat-like (\|rA1\|/\|rA0\| about 1, cos(axis, −r0) 0.46-0.92), and in the ±y half turns the pad-normal part moved away from square (cause 5). Read "in-turn rotation", not "re-seat". |
| A1 "which failures it addresses": t18 "yes"; upper bound 3 turns ≥ 1.5°, 1 over 2.0° | **revised** (bound now `ASSUMPTION`) | The bound assumed squaring before the turn removes the face-axis rotation one for one (cause 1 only). Under cause 5 t18 keeps about 1.2-1.4° about A's pad normal (below 2.0°, so t18 might still pass, but not for the stated reason). t18 is now "partly"; X4 decides. |
| A1 in-tour test (c): t18 core rotation < 1.2° with the cage | **revised** | The pass line stays as an engineering target for the fix. Any reading of (c) as evidence for cause 1 is withdrawn: < 1.2° sits at the edge of cause 5's 1.2-1.4°, so (c) separates nothing between causes 1 and 5. X4 (or C5) must run first. |
| A3 upper bound (S5): 1 turn ≥ 1.5° (t18, 1.81°), none over 2.0° | **withdrawn as an upper bound** | It counted t18's −1.24° pad-normal rotation (away from square) as a removable re-seat. Under cause 5 orthogonal receives plus a cage would not remove it. Kept only as "the bound if cause 1 were the only driver" (`ASSUMPTION`). |
| A3 / A4 in-tour test: pre-turn \|resA_y\| < 0.5° gives t2 core rotation < 1.0° | **revised** (pass line < 1.3°) | X1 supports cause 1 in t2's class (+x prime turns: core rotation tracks \|y0\|, corr 0.96, n = 11), but the overshoot beyond \|y0\| reached 0.81° in the six tours, so < 1.0° was optimistic. New pass line, stated now before any run: t2 core rotation < 1.3° (0.5° + 0.81°, rounded up); fail ≥ 1.5° unchanged; 1.3-1.5° "between". |
| A2 "what it should do" (S4): k7 at about 55.83 mm; minimum straddle margin +0.35 mm; mean −0.26 mm | **revised: predicted values are `ASSUMPTION`; pass lines unchanged** | The predictions come from an additive width-misalignment model (S4 fit, straddle corr 0.86, slope 0.234 mm/°). Review F5 found that model weak across straddle rows (slope −0.41, r = −0.38) and k7's tail was the inherited cube-in-A offset, not B's roll mismatch. A2 corrects only the roll mismatch, so it may not bring k7 under 55.95 mm. The pre-stated pass/fail C1-C4 (§1.2 A2, `a2_check.py`) is unchanged; only the predicted values are relabelled. |
| §0 fact 2: "B's roll mismatch is the systematic part of the straddle A2 width" | **revised** | The mismatch values stay (`FACT`, +1.52 ± 0.38° at straddle receives). "The systematic part of the width" is downgraded to `INFERENCE`, contested by review F5; about 0.36 mm of the +0.56 mm straddle shift is a hold offset that the roll mismatch does not explain (README revision 1, cause 2). |
| §2.2 "Cause 1 acts at c1 too": the two c1 turns ≥ 1.5° (D10 s28145 t12, PR2 s28156 t10) | **revised** | X3 classes both as having the cause-5 signature (ratio about 1, cosine 0.67), not a re-seat. Restated: "high core rotation occurs at c1 too (2 of the 7 turns ≥ 1.5°), with the move-type signature". Option B's core-rotation tail is therefore mainly cause 5, not cause 1. |
| §2.2 A2 row: c1 margin "0.64 mm, about 10 sd" | **revised** (number fix) | 0.64 mm is from the c1 maximum (55.54 mm); about 10 sd is from the c1 mean (margin 1.01 mm). Two development c1 closures over the band (56.73, 56.69 mm, `tour_dev2` 29878 / 29899, before the pad-axis fix) were not mentioned (review F10). |
| §3.1 option E premise ("when it re-seats, both metrics read the re-seat as failure"); §4 "Effect on G6": A gives "the largest reliability gain" | **revised** | Both rest on cause 1 (and cause 3) explaining the turn excesses, which is not established. E's premise is now conditional on Q1 P1b showing a re-seat relative to the held layer; A's G6 gain depends on how much of the excess causes 1 and 5 each explain (X4 / C5), and is not ranked. |
| A5 (exclude the t18 edge's +y half turn) | **unchanged; weight rises** (`INFERENCE`) | Not in the brief's list. Under cause 5 a planner exclusion or cost on ±y half turns is a direct remedy, not a partial one; still post hoc and still leaves t2 (2.155°). |
| §1.3 test order | **revised** | Now the review's order: Q1 → Q2 → X6 → X4 (and C5) → X7 → Q2c/Q1c → X5 (`tools/after_pilot_queue.sh --review-order`). |
| S6 (c1 normal-tail sketch), §1.1 file table, §1.4 decision rows, B and E file lists, machine times | **unchanged** | Not affected by the review's findings. |

**New: cheapest test of the move-type cause (cause 5)** (`PROPOSAL`, prepared 2026-12-20, NOT RUN):
- Free, records only: T5a and T5c on tours 7-10 (README §7, `c770783`). Already pre-stated.
- Cheapest MuJoCo test, **C5**: the X4 squaring edit on PR2 s28154 turn t4 (op 5, R2 half turn at −y, c1). That turn
  rotated the core 1.481° from a small offset (\|r0\| = 0.48°; `FACT`, `tables/turn_pose.csv`), so cause 1 can account
  for at most about 0.5° of it. Prefix 132.8 s simulated, about 27-40 min (`INFERENCE`), against about 1.8-2.7 h for
  X4 on t18. Script `x_t18_variants.py --variant c5`; queue entries `c5_s28154_squared`, `c5_analyse` (disabled).
  - **Pre-stated:** squared-start core rotation ≥ 1.0° → cause 5 supported; ≤ 0.5° → cause 1; 0.5-1.0° → mixed.
  - Valid only if: the prefix is bit-identical; the control reproduces 1.4812°; right after the edit the residual is
    ≤ 0.01° and no cubie-robot penetration exceeds 0.5 mm; at the end of TA_t4 the residual is ≤ 0.2°.
  - It is a **diagnostic-only state edit** (disclosed, never in a scored path), like X4.
- The full X4 on t18 remains the direct test of t18's own split (≤ 0.5° → cause 1; 1.2-1.4° mostly about A's pad
  normal → cause 5).

---

## 0. Summary

**New facts that shape the designs** (`FACT`, `option_numbers.py`):

1. **A closing receiver does not square the cube.**
   - Over B's close (end of H1 to end of H2), the core's mean residual about each of B's axes changes by less than
     0.2° in every group: 0.3-1.7° before, 0.3-1.6° after (S3).
   - This holds for both hold types, and whether B's pads are parallel or orthogonal to A's.
   - This matches G3's finding: a plain parallel-jaw close locks a misaligned cube by pad friction, and only a "cage"
     close squares it (`experiments/G3_env/diagnostics/squaring/SQUARING_REPORT.md` §1).
2. **B's roll mismatch is the systematic part of the straddle A2 width.** [Rev. 1: downgraded to `INFERENCE`, contested by review F5.]
   - At straddle receives, B's gripper-versus-A mismatch about B's approach axis is +1.52 ± 0.38°, while the
     cube-in-A part averages −0.02 ± 0.59° (S4).
   - The mismatch is a gripper-to-gripper quantity: both arms' encoders give it without any cube reading.
3. **The core re-seats mostly about A's pad normal.** [Rev. 1: "re-seat" withdrawn; read "in-turn rotation"; see Revision 1.]
   - In 6 of the 7 turns with core rotation ≥ 1.5°, the in-turn re-seat is mainly about A's pad normal, the axis that A's
     pads cannot correct (S5).
   - Only s28151 t18 re-seated mainly about the face axis, which lies in A's pad plane.
4. **Orthogonal receives are available.** For every A grasp used in PR2/D10, the D22 static map contains receive
   grasps whose pad axis is orthogonal to the holder's (S2). PR2's +x handoffs used the parallel pair only.
5. **c1 turns stay well inside every limit except core rotation.**
   - Only 1 of 33 c1 turns came within 10 % of any §5.2 limit: D10 s28145 t12, core rotation 1.817°, 91 % (S1).
   - Straddle: 2 of 23 core-rotation values and 1 drift value are at or above 90 % of the limit, and all three exceed it.

| | A: fix + new pilot | B: c1 holds only | E: revised turn metric |
|---|---|---|---|
| Code (all under the *pending* G4 FROZEN_PATHS; no signed-off G2/G3 file needs editing) | `seq_tour.py` (receive phases), optionally `planner.py` + `compile.py` | `scored_list.py`, `run.py`, `criteria.py` aggregate, tests | `seq_tour.py` (one audit-only record field), `criteria.py` §5.2, tests |
| Decision rows to amend or add | P-193 (e), P-199 (2), P-193 (d), new pilot row (as P-196 / P-200); P-176 extended; for A3 also P-183 D6 and recompile under P-196's flags | P-183 D9 and D2, P-187 #12 a, P-196 hold rule, P-193 (e), P-199 (2) | new pre-registration section; P-183 D1's "2.0° limit unchanged" clarified; P-185-type field row; P-193 (e), P-199 (2) |
| Development effort (`ASSUMPTION`, scaled from the 6-day D10→PR2 cycle) | 5-8 working days | 1-2 days | 2-3 days |
| Machine time to a G4 verdict | about 10-13 h replays and tests + 26-36 h pilot + 69-89 h freeze path | 25-30 h pilot + 69-89 h | about 3-4 h replays and regression + 25-30 h pilot + 69-89 h |
| What fails again, if anything (`INFERENCE`) | depends on whether the fixes work; every candidate has a test with its pass/fail stated in advance (§1.4) | the core-rotation tail stays: normal-tail sketch P(10 of 10) ≈ 0.60, P(30 of 30) ≈ 0.21 from c1 core rotation alone (S6) | the A2 stop stays; real layer rotations stay; whether it removes anything depends on replay Q1 |

---

## 1. Option A: fix, then one more pre-registered pilot

### 1.1 Files and functions involved

| File | Signed-off gate FROZEN_PATHS? | Pending G4 FROZEN_PATHS (`run.py` l. 121-198)? | Touched by |
|---|---|---|---|
| `experiments/D28_g4_planner/seq_tour.py`: `run.b_receive` (P1, H1, H2, H3), `run.a_receive` (R1, R2), `run.turn` / `turn_y` (TP, TA), `run.do_turn` | no | yes | A1, A2, A4 |
| `experiments/D26_handoff_pilot/handoff.py`: `Handoff.release`, `a_ik_local`, `move_A` (called, not edited) | no | yes | read only |
| `experiments/D28_g4_planner/planner.py` (edge cost), `compile.py` (B pad axis at receives) | no | yes | A3, A5 |
| `experiments/D22_face_reach/graph.py` (`neighbours`, `HCOST`) | no | yes | A3 (only if the cost lives in the graph) |
| `experiments/D18_two_arm_m7/two_arm.py`: `move` (turn metrics), `set_roll`, `roll_cmd`; `D17_real_holder_m7/turn.py`: `TU.set_grip` | **yes: G2 (E8 `run.py`), G3 hash list** | yes | called only; **never edited** |
| `src/rubiknetic/cube_physics`, `cube_logic` | yes (G2) | yes | not touched |
| `tests/test_d28_seq_tour_static.py`, `indep_check.py` | no | yes | re-run as is; extended only for new controller helpers |
| `experiments/E9_scored_g4/criteria.py` | no | yes | not touched by A |

- `FACT`: `run.py` sets `FROZEN = False`, so the G4 list is pending, not signed off.
- `FACT`: G2's FROZEN_PATHS (`experiments/E8_scored_g2/run.py`) include `two_arm.py`, `layout.py`, `hold.py`,
  `turn.py`, `grip_probe.py`, `build_model.py`, `cube_physics` and `cube_logic`.
- `INFERENCE`: none of A1-A5 needs a change there. Each acts through APIs that seq_tour already calls: `arm.set_roll`,
  `arm.p_d`, `d.ctrl[gripper]`, `h.a_ik_local`, `h.release`, `TU.set_grip`.

### 1.2 Fix candidates for cause 1 (inherited offsets) and cause 2 (B's roll mismatch with the straddle clamp)

All candidates obey CLAUDE.md "Physics and scientific constraints":
- Every cube rotation comes from pad contact.
- No state edit, hidden motor, snapping, layer-level or target-aware force.
- No controller input depends on the cube's simulated pose.

The existing guards enforce the last point and are re-run unchanged:
- `tests/test_d28_seq_tour_static.py`: controller functions never name cube state; stops use robot signals only.
- `indep_check.py` (P-181 R1): a poisoned audit channel leaves the command stream bit-identical.

#### A1. Cage receive: squaring by pad contact at the receiver's close (cause 1, pad-plane part; cause 2, cube-in-A part)

**Mechanism.** This generalises the frozen B1c start, which G4 tours already use at t0 (`FACT`:
`fresh_run.FROZEN_ARMS["b1c"] = {"cand": "cage", "qcage": 0.30, "shift": 0.006, ...}`), to every in-tour receive:
1. The receiver closes only to a cage, about 2 mm per side wider than the cube.
2. The giver lowers its grip force to a holding level. This is a gripper force-range parameter, as TF/F3 already do
   with `TU.set_grip`.
3. The receiver moves `shift` along its own pad normal through its own position targets (B: `arm.p_d`; A: IK targets),
   so one pad pushes the cube flush.
4. The receiver moves back and closes fully at the G2 rate.
5. The giver restores its force, and the release continues as now.

This squares the cube about the receiver's two pad-plane axes. It does nothing about the receiver's pad normal.

**Evidence that it can work.**
- G3 (`FACT`, `SQUARING_REPORT.md` §1, §4): the cage took a yaw about an axis in A's pad plane from 1.58-3.34° to
  0.19-0.66°. Move-1 core rotation fell from 1.30-3.79° to 0.09-0.90°, and the full 3-move episodes went from 6/15 to
  15/15 passing.
- A plain "regrip" did not square (1.09-3.01°), the same as S3 here.

**Main uncertainty** (`ASSUMPTION`, untested): in G3 the cube stood on a low-friction stand. In a tour the giver's
pads hold it in mid-air. Whether a softened giver lets it rotate, without dropping or sliding it, is unknown.

**Physics rules.** The construct is the same as G3's, recorded there as P-16 compliant (`FACT`, report §2):
- robot gripper and joint commands only;
- the same command every time, never conditioned on the cube's state;
- squaring only from pad-cube contact.

**Which PR2 failures it addresses** (`INFERENCE`, S5):
- **s28151 t18:** yes. Its +1.55° offset was about A's face axis, which is in A's pad plane, and it entered at A's
  receive k18.
- **s28153 t2:** no. Its −1.35° offset is about A's pad normal, and A1 alone cannot square that axis (see A3).
- Upper bound: removing every pad-plane re-seat leaves 3 turns ≥ 1.5° and 1 over 2.0°, versus 7 and 2 observed (S5).
  [Rev. 1: an `ASSUMPTION` (cause 1 only); t18 "partly" under cause 5; X4 decides.]

**Cheapest falsifiable tests:**
- (a) Offline, done: S3/S5 above. They show the need (closes do not square) and the reach (pad-plane offsets only).
- (b) Mechanism test, to run after the pilot. A dev wrapper in a **new** package, e.g. `experiments/D52_receive_squaring/`
  (frozen-paths rule), that subclasses D26 `handoff.run`, as `sq_run.py` subclasses `rca_run`:
  - one A→B receive with D26's `--start extended` draw, which rotates the whole cube by up to ±2° about each world axis
    (`FACT`: `EXT_ROT_DEG = 2.0`);
  - used-reserve seeds 29881-29886 (inside handoff.py's `SEEDS_OK`; development data);
  - cage on/off paired; c1 and straddle;
  - 24 runs of about 20-25 s simulated each.
  - Command, per run:
    `OMP_NUM_THREADS=1 PYTHONPATH=<wt>/src python -B experiments/D52_receive_squaring/cage_receive.py --seed 2988N --hold straddle --start extended --cage on|off --out experiments/D52_receive_squaring/runs`.
  - **Pass, predicted:** with the cage, the mean |residual| about B's pad-plane axes (x, z) at the end of H2 is ≤ 0.3°.
    Without it, each stays ≥ 0.8 × its H1 value (as S3).
  - Also required with the cage: 0 unsupported steps, no non-pad, arm-arm or penetration flag, A2 in band, and the D8
    pose change ≤ 1 mm / 2°.
  - **Fail:** cage mean > 0.5°, or any support or contact flag.
  - Machine time: 24 × (4-8 min) ≈ 2-3 h (`INFERENCE`: 12-18 s of wall time per simulated second, from D51 §7 and D10's
    2.53 h for 500.6 s simulated).
- (c) In-tour test: PR2 s28151 with `--stop-after 18` ("stop before handoff 19"), which ends after t18 (sim about 540 s).
  - **Pass, predicted:** pre-turn |resA_z| at TA_t18 < 0.5°, and t18 core rotation < 1.2°. [Rev. 1: kept as an
    engineering target; it does not separate causes 1 and 5.]
  - Machine time: 1.8-2.7 h.
  - The baseline is the PR2 record itself. `FACT`, D51 §4: the controller paths at `bbd8be4` equal those at `2276c24`.
  - This needs PR2's seeds declared development data after the pilot, as P-193 (b) did for D10.

**Effort** (`ASSUMPTION`): 2-3 days, including retuning `qcage` and `shift` for mid-air and the giver's holding force
from dev runs.

**Added pilot time** (`INFERENCE`):
- About 2-2.5 s simulated per receive, at 12-20 receives per tour (`FACT`, `tables/trials.json`: 12-20 handoffs in the
  complete PR2 tours).
- That is +25-50 s simulated, or **+5-15 min per tour**.

#### A2. Receiver orientation matched to the giver from robot kinematics only (cause 2; part of cause 1)

**Mechanism.** At a B receive, after P1's pad roll and before H1:
1. B computes the B-versus-A gripper mismatch from **both arms' encoder FK**: R_B^T R_A against the nominal relation
   of the compiled grasp pair, taking the nearest cube symmetry.
2. B rolls J7 by minus the component about its approach axis (`roll_B`, closed loop on its own encoders, 2
   iterations, as `recentre` does).

At an A receive:
- A's R1 orientation target becomes B's measured gripper orientation composed with the nominal B→A relation, instead
  of the compiled `R_grasp`.
- This is D26 `handoff.r1`'s `REGRASP="kin"/"clff"` construction (`FACT`: "A's H3 gripper pose carried by B's measured
  gripper motion ... robot state only"), which seq_tour's `a_receive.r1` does not use.

**Why it is allowed** (`FACT`):
- mis_BA = residual(R_B R_A^T) is cube-independent (`turn_pose.py` docstring). R_B R_A^T equals W_B^T W_A, the
  gripper-base orientations that the code already reads as "A's encoders (FK)" (`handoff.r1`, `seq_tour.recentre`).
- It extends P-176 (receiver feedback, robot state only) from position to orientation. **The cube's simulated pose is
  never read.**

**What it should do** (`INFERENCE`, S4; observational fit, straddle corr 0.86, slope 0.234 mm/°). [Rev. 1: the predicted
values below are `ASSUMPTION` (additive model found weak, review F5; k7's tail was the cube-in-A offset); the pass
lines further down are unchanged.]
- With the mismatch removed, straddle A2 widths fall by 0.26 mm on average, from a mean of 55.72 mm to 55.46 mm.
- The widest becomes s28153 k7 at about 55.83 mm (observed 56.255). The minimum straddle margin goes from −0.075 mm to
  about +0.35 mm.
- c1: minimum margin 0.79 mm (observed 0.64 mm).
- It does not remove the cube-in-A part (sd 0.59° at straddle). That part needs A1.

**Cheapest falsifiable test, after the pilot** (dev wrapper or dev branch, one MuJoCo job at a time):
- PR2 s28153 with `--stop-after 7`, roll compensation on. This covers t2 and the failed handoff k7; sim about 215-230 s
  (`FACT`, the record ends at 215.2 s), so **43-70 min**. The baseline is the PR2 record.
- D10 s28148 with `--stop-after 3` (k3: 56.103 mm), on and off. D10 seeds are already development data (P-193 (b)),
  but D10 plans predate the P1 compiler fix, so the baseline must be re-run at current code. About 2 × 15-25 min.
- Command:
  `OMP_NUM_THREADS=1 PYTHONPATH=<wt>/src python -B -u experiments/D28_g4_planner/seq_tour.py --seed 28153 --hold straddle --plan experiments/D28_g4_planner/results/compiled/pilot_r2/seq_528153.json --stop-after 7 --out experiments/D52_receive_squaring/a2 --tag a2`
  (dev branch; seq_tour has `--stop-after K` = "stop before handoff K+1", `FACT`).
- **Pass, predicted:**
  - |mis_BA_z| at the end of H1 ≤ 0.4° at every B receive;
  - s28153 k7 passes A2 at ≤ 55.95 mm on the first attempt;
  - s28148 k3 ≤ 55.90 mm;
  - mean straddle A2 lower by 0.15-0.50 mm than the paired baseline.
- **Fail:** any of these misses.
- Also predicted, a check that A2 is not a cure-all: s28153 t2's core rotation stays above 1.5°. A2 does not address
  the pad-normal offset.

**Effort** (`ASSUMPTION`): about 1 day, including a pure helper that can be unit-tested without MuJoCo. The
correction comes from two rotation matrices, like `align_start`.

**Added pilot time:** about 1 s simulated per B receive, so **+2-4 min per tour** (`INFERENCE`).

#### A3. Planner: alternate pad axes so that consecutive receives are orthogonal (cause 1, pad-normal part)

**Mechanism.**
- In PR2, every +x handoff pair had both pad normals along world y, so an offset about y passed through every receive
  unchanged (D51 §1).
- With orthogonal pads, each receiver's pad plane contains the giver's pad normal. A cage receive (A1) can then square
  the axis that the previous grip could not.
- The candidate: an edge cost in `planner.py` (or `graph.HCOST`-like tie-break) that prefers orthogonal receive grasps,
  e.g. B `COAX-c1:n+x:y±z` when A holds `n-x:y+y`. S2 lists these in the D22 map.
- Optionally, it also prefers routes that do not map a holder's pad normal onto a later turn's face axis without an
  intervening orthogonal receive.

**Physics rules.** An offline grasp choice by geometry; no runtime input.

**Limits** (`FACT`):
- S3: **orthogonal receives alone squared nothing** in PR2/D10. Straddle orthogonal |res_x| went 0.61 → 0.59°; c1
  orthogonal 0.58 → 0.43°. So A3 is useful only with A1 (`INFERENCE`).
- D22's checks are static only (planner docstring: no dynamics, reorient path not checked). New receive pairs need
  transit planning and the compile gates.

**Upper bound** (S5): removing every pad-normal re-seat leaves 1 turn ≥ 1.5° (t18, 1.81°) and none over 2.0°.
[Rev. 1: withdrawn as an upper bound; valid only if cause 1 were the only driver.]

**Cheapest falsifiable test, offline after the pilot (no MuJoCo):** run `planner.py`'s coverage on the 1000 offline
draws with the new cost, as `results/coverage_coax_L6.json` was produced.
- **Pass, predicted:** ≥ 99 % of draws plannable, ≤ +1 handoff per six-move tour on average, and ≥ 80 % of receives
  orthogonal.
- **Fail:** coverage < 95 %, or +2 handoffs on average (each handoff costs about 375 s wall, planner `WALL_S`).
- Then recompile the new pilot's plans. Compile uses MuJoCo, about 5 min per plan by `INFERENCE` from the readiness
  document's "3 h compile" for the scored set.
- Then an in-tour check: s28153 with `--stop-after 2`, recompiled with orthogonal k1/k2 receives and A1 on (sim about
  70 s, 15-25 min).
  - **Pass, predicted:** pre-turn |resA_y| at TA_t2 < 0.5°, and t2 core rotation < 1.0°. [Rev. 1: pass line now
    < 1.3°; 1.3-1.5° "between".]
  - **Fail:** core rotation ≥ 1.5°.

**Effort** (`ASSUMPTION`): 1-2 days plus the recompile.

**Added pilot time:** a 90° pad roll (1.5-2 s simulated, `set_B_pads`) at some receives, so **+3-8 min per tour**.

#### A4 (alternative to A3). Pre-turn squaring grip (cause 1, pad-normal part)

**Mechanism.** Before TP, B grips the cube at straddle depth with its pads rolled orthogonal to A's pad normal. A
softens its grip and B performs the cage push (A1's sequence, roles swapped). A then re-tightens, B opens, re-rolls its
pads to the turn axis and turns as now.

**Physics rules.** As A1.

**Honesty condition** (`INFERENCE`): this moves the re-seat out of `move()`'s measurement window. It is a fix only if
the turn itself then no longer drags the core. It is honest only if:
- the squaring step's own core rotation and contacts are recorded and judged by a criterion fixed in the
  pre-registration (for example, the §5.3 checks plus a pre-stated limit);
- it is executed unconditionally, on every turn, never selected by cube state.

**Cheapest test:** s28153 with `--stop-after 2` (15-25 min) and the same predictions as A3, plus: squaring-step core
rotation 1.0-2.0° with no flag.

**Effort:** 2-3 days.

**Added pilot time:** about 11 s simulated per turn, so **+13-20 min per tour** (`INFERENCE`).

#### A5 (partial, planner only). Exclude the t18 edge's half turn, as P-183 D1 did for edge 5

**FACT** (S5, `tables/turns.csv`):
- The +y half turn on edge A `n-y:y+z` / B `n+y:y+x` ran 13 times, at 0.30-2.19°. It accounts for 3 of the 7 turns
  ≥ 1.5°: 2.19°, 1.67° and 1.52°.
- Excluding it still leaves s28153 t2 at 2.155°.
- So **A5 cannot pass a pilot on its own**, and it is post hoc to PR2.

### 1.3 Order in which the tests could run if A is chosen (PROPOSAL; costs only, no choice implied)

[Rev. 1: order now Q1 → Q2 → X6 → X4 (and C5) → X7 → Q2c/Q1c → X5, `after_pilot_queue.sh --review-order`.]

1. The prepared replays (D51 §7, about 5 h). Q1 P1b and Q2 P2b decide which mechanism is real:
   - If Q1 shows A's grip slipped, A1/A3 target the wrong thing.
   - If Q2 shows inter-layer twist, A2's benefit at straddle shrinks.
2. A2 test (about 1.5 h).
3. A1 mechanism test (2-3 h).
4. A3 coverage (offline, minutes).
5. In-tour tests (about 2-3.5 h).

Total about **10-13 h** (5 h replays + 1.2-1.9 h A2 + 2-3 h A1 + 2.1-3.2 h in-tour, including about 5 min per recompiled plan) of machine time, one job at a time, before any new pilot.

### 1.4 New pilot and decision rows

**Machine time** (`FACT` base: PR2 tours 2.4-3.1 h; a 10-tour pilot about 25-30 h, D51 §6):
- With A1 + A2 + A3 added: about **26-36 h**.
- Then the freeze path of 69-89 h (brief §3, readiness document) and D-3 smoke tours of 5-8 h.
- D45 stage 0 (P-201 (2)) must run on the new frozen code.

**Decision rows** (`FACT`, wording of the rows):

| Row | What it says now | What A would need |
|---|---|---|
| P-193 (e) | at most 2 fix-and-re-pilot rounds | a third round, approved by the user |
| P-199 (2) | no third pilot round follows automatically; the next step is a scope decision; a change under the frozen controller paths voids the round-2 pilot of record | a new row authorising round 3 |
| P-193 (d) | zero-diff baseline at the next pilot commit | baseline moves to round 3's launch commit |
| P-196 / P-200 (1) | seeds, size, E_z top-up, holds by parity; all tours pass, run COMPLETE | equivalents written before compile and launch |
| P-193 (b), P-196 seeds | fresh, disjoint seeds; 28151-28199 audited unused, PR2 compiled 28151-28162 | `INFERENCE`: 28163-28199 remain usable (inside `SEEDS_OK`), to be re-audited; PR2's seeds become development data by a new row |
| P-176 | receiver feedback, position only | extended to orientation (A2) |
| P-183 D6 | stop before freeze above 5 % plan exclusions or compile failures | re-checked under A3's planner |
| P-201 (1) | 41-entry controller list | re-derived with `tools/sim_import_graph.py` if new modules are added |
| P-203 | interim results seen at 6 of 10 | carried into every round-3 report |

---

## 2. Option B: narrow G4 to c1 holds

### 2.1 What changes

All of these files are on the pending G4 FROZEN_PATHS. None is a controller path. (`FACT` for the current code.)

| File | Function or constant | Change |
|---|---|---|
| `experiments/E9_scored_g4/scored_list.py` | R3 hold balance (l. 300-306), R4 `HOLD_BY_SEED_PARITY` (l. 96), R5 `SEED_SUB_BLOCKS`, R9 `RERUN_SEEDS = [33000, 33001]` | all trials c1; balance rule replaced; rerun seed 33001 (straddle) replaced |
| `experiments/E9_scored_g4/run.py` | `HOLDS` (l. 210) and the list checks (l. 352) | c1 only |
| `experiments/E9_scored_g4/criteria.py` | `HOLDS`, `N_CLEAN_PER_HOLD = 10`, `aggregate()` per-hold counts (l. 1926) | c1 only, N re-stated |
| tests | `tests/test_g4_scored_list.py`, `test_scored_g4_runner.py`, `test_g4_criteria.py` | updated |
| `experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md` | §3.2, §4 | text |

- `FACT`: the controller (`seq_tour.py`, `handoff.HOLDS`) is unchanged. A c1 pilot would run PR2's controller code.

**Decision rows:**
- P-183 D9 ("both holds, balanced") and D2 ("20 clean scored tours, 10 per hold").
- P-187 #12 a (even seeds c1, odd straddle; fault order TF1 c1, TF1 straddle, ...).
- P-196 (pilot holds by seed parity).
- P-193 (e) and P-199 (2), for a pilot round.
- The fault blocks become c1 only. `N_FAULT_MIN = 2` per TF still holds. `FACT`: the D-3 smoke tours are already c1
  only (P-188 D-3 a).

**Not allowed** (`INFERENCE`): counting PR2's passing c1 tours as the c1 pilot. Selecting a subset after seeing
results is post hoc (P-199 (1): every tour that runs counts).

### 2.2 What B removes and what it leaves (S1, S1b, S6)

| Limit | c1 turns (PR2 + D10, n = 33): max, share of limit | c1 turns within 10 % of the limit | straddle (n = 23) within 10 % |
|---|---|---|---|
| core rotation 2.0° | 1.817° (91 %); PR2 c1 alone 1.520° (76 %) | **1** (D10 s28145 t12 U2 −y); PR2 c1: 0 of 18 | 2 (both over) |
| non-target drift 1.0° | 0.642° (64 %) | 0 | 1 (over) |
| turn error 2.0° | 0.341° (17 %) | 0 | 0 |
| cubie penetration 0.5 mm | 0.179 mm (36 %) | 0 | 0 |
| core slip 1.0 mm | 0.339 mm (34 %) | 0 | 0 |
| rollback 1.0° | 0.064° (6 %) | 0 | 0 |
| FT τz (online stop 1.0 N·m) | 0.512 N·m (51 %) | 0 | 0 |
| R2 aperture (58.5 mm) | headroom ≥ 1.69 mm | n/a | headroom ≥ 1.63 mm |
| A2 band upper edge 56.18 mm (B receives) | c1 max 55.540 mm, margin 0.64 mm from the max (1.01 mm, about 10 sd, from the mean; Rev. 1) | 0 of 40 within 0.15 mm | 4 of 36 within 0.15 mm, 2 over |

**Removes** (`FACT`): the straddle A2 problem and the higher straddle drift (D51 §3, p = 0.008).

**Leaves** (`INFERENCE`, normal-tail sketch on a skewed n = 33 distribution, core rotation only, independent turns,
S6):
- c1 core rotation, mean 0.756°, sd 0.522°: P(turn > 2.0°) ≈ 0.9 %.
- Per six-turn tour ≈ 5 %. P(10 of 10) ≈ 0.60. P(30 of 30) ≈ 0.21.
- For comparison, straddle: P(10 of 10) ≈ 0.10.
- Cause 1 acts at c1 too: two of the seven turns ≥ 1.5° are c1 (D10 s28145 t12, PR2 s28156 t10) (S5). [Rev. 1:
  both have the cause-5 signature (X3); read "high core rotation occurs at c1 too".]

**What G4 could then claim** (`INFERENCE`): "pre-registered multi-move bimanual tours pass every G4 check with
one-layer (c1) receiving grips". Straddle receives would be a documented limitation, with D51's evidence (+0.56 mm
closure shift; A2 band calibrated on one-layer closures only). The claim would not cover two-layer receives.

**Machine time:** 25-30 h pilot + 69-89 h. No controller development.

**Effort** (`ASSUMPTION`): 1-2 days, including tests and pre-registration text.

**Effect on G6** (brief): G6 draws the hold by seed parity, so c1-only solves need a G6 draft change.

---

## 3. Option E: a revised turn metric in a new pre-registration

### 3.1 What the metric would be (PROPOSAL)

How the current metrics are computed (`FACT`, `two_arm.move` l. 811-849, G2-frozen):
- `nontarget_drift_deg` is the rotation about the face axis of all non-member edges and corners, between r0 and r1, in
  the **core's** frame (`ro.poses`).
- `core_rot_deg` is the core's rotation in A's gripper frame.
- In tours the core can be offset from A's held layer by an inherited inter-layer offset (D51 §1). When it re-seats,
  both metrics read the re-seat as failure. [Rev. 1: conditional; that the excesses are re-seats is not established.]

The proposed metrics:
- **E1, grip rotation:** the rotation in A's gripper frame of the **A-held layer** (mean orientation of its cubies)
  between TA end and TURN end. Limit 2.0°, the same value and the same rationale as G2 ("about 1 mm at the cube's
  corner radius").
- **E2, layer-relative drift:** the maximum over non-target cubies of the rotation about the face axis **relative to
  the A-held layer**. Limit 1.0°.
- The old `core_rot_deg` and `nontarget_drift_deg` stay recorded and reported for every turn, and are no longer
  judged.

### 3.2 What changes

| File | Change | Frozen status |
|---|---|---|
| `seq_tour.py` `run_phase` | new audit-only field, e.g. `phase_end_cubie_rot`: 26 cubie orientations at each phase end, formatted from the `ro.poses(d)[1]` reading `run_phase` already takes for `poses[name]["res"]` (`FACT`, l. 501). No step, no `mj_forward`, no RNG draw, as P-185's fields. | pending G4 |
| `criteria.py` `turn_criteria` | E1/E2 from the new field; the old fields become report only; limits kept as own constants | pending G4 |
| `tests/test_d28_seq_tour_static.py` | the P-185 audit-field tests extended to the new field | pending G4 |
| `tests/test_g4_criteria.py` | updated | pending G4 |
| pre-registration draft §5.2 | text | pending G4 |
| `two_arm.py` | **not changed** (G2-frozen); its two metrics stay in the record | G2 signed off |

- `FACT`: the records store no per-cubie orientations (D51 §1). E therefore cannot be computed on PR2 or D10 records.
  That limits tuning on PR2, and it also means E's effect is unknown before new runs.

**Decision rows:**
- a new pre-registration section with the rationale;
- P-183 D1 ("the 2.0° core-rotation limit is unchanged") clarified: the value stays, the measured body changes;
- a P-185-type row for the field;
- P-193 (e) and P-199 (2), for a pilot round;
- a P-200-type pass rule;
- the P-203 disclosure;
- G6's draft would need the same turn metric to stay consistent.

### 3.3 Evidence needed and what it can show

- **Replay Q1** (s28151 t18, 1.85 h, prepared), check P1b:
  - **E has a physical basis only if** the A-side layer changes by less than 0.3° while the core changes by at least
    1.5° (a re-seat).
  - If the layer follows the core, A's grip slipped. E would then remove nothing, and adopting it would hide a real
    failure.
- **A replay of s28153 t2 is needed too** (not prepared). t2 re-seated by 2.06° about A's **pad normal** at an +x turn.
  That is not a face-turn degree of freedom, so it may be whole-cube rotation in A's grip or ball-joint slack
  (`INFERENCE`).
  - Window TA_t2 to TURN_t2. About 15-25 min (`INFERENCE`: sim end about 70 s; s28153's op 11 starts at 200.6 s).
  - It needs a new preset in `replay_pr2.py`, written before the replay runs.
- **E alone would not have saved s28153** (`FACT`): its A2 stop (cause 2) is untouched. E needs A2 or B alongside it.
- **Regression:** the new field must leave the command stream bit-identical. Run s28153 with `--stop-after 7` and
  compare trace and signals with the PR2 record (43-65 min), plus `indep_check.py`.

### 3.4 What would make E legitimate rather than post hoc (all needed)

1. The rationale is written and committed before any new data: G2's limits were derived for a fresh grasp, where core
   and held layer coincide, and E1 measures the quantity the 2° limit protects.
2. The limit values are unchanged (2.0°, 1.0°). No value is fitted to PR2.
3. Old and new metrics are both reported for every turn, including how many turns would fail under the G2 metrics.
4. Fresh seeds, a new pilot under the revised pre-registration, and PR2 not re-judged (as P-193 (a) did not re-judge
   D10).
5. Disclosure in every report that the change was motivated by PR2's failures, and that interim results were seen at
   6 of 10 (P-203).
6. A pre-stated check on development seeds that E1/E2 agree with the old metrics on turns without an inherited offset
   (tour-start turns), within 0.2°.
7. The replay evidence above (Q1 P1b showing a re-seat), recorded before the pre-registration is frozen.

Risks:
- Without items 1-7, a reviewer can fairly read E as moving the goalposts.
- With them, E is a disclosed metric revision whose motivation, not values, came from PR2.

**Machine time:** about 3-4 h of replays and regression, then 25-30 h pilot + 69-89 h.

**Effort** (`ASSUMPTION`): 2-3 days.

---

## 4. Comparison (`INFERENCE` unless marked)

| | A (A1 + A2 + A3; A4 instead of A3 possible) | B (c1 only) | E (E1 + E2) | B + A2, or E + A2 (combinations) |
|---|---|---|---|---|
| Development effort | 5-8 days | 1-2 days | 2-3 days | + 1 day for A2 |
| Machine time before the pilot | about 10-13 h (5 h replays + tests) | 0 (replays optional, 5 h) | about 3-4 h | + about 1.5 h |
| Pilot | 26-36 h | 25-30 h | 25-30 h | as the base option + 2-4 min per tour |
| Freeze path | 69-89 h | same | same | same |
| Decision-log changes | P-193 (e), P-199 (2), P-193 (d), new pilot row, P-176 ext., P-183 D6 (A3) | P-183 D2/D9, P-187 #12 a, P-196 holds, P-193 (e), P-199 (2) | new prereg section, P-183 D1 clarified, field row, P-193 (e), P-199 (2) | union |
| Claim if it passes | G4 as registered, both holds; fixes designed from PR2 (disclosed) | G4 for c1 receives only | G4 under a disclosed revised turn metric | as the base option |
| Risk of failing again | unknown until the tests in §1.2 run; each has stated pass/fail predictions | core-rotation tail: P(10 of 10) ≈ 0.60, P(30 of 30) ≈ 0.21 from c1 core rotation alone | the A2 stop and any real grip slip remain; worthless if Q1 shows slip | B + A2 does not touch the core-rotation tail; E + A2 removes the A2 margin problem (S4: +0.35 mm) |
| Effect on G6 | depends on how much of the turn excesses causes 1 and 5 explain (Rev. 1; was "the largest reliability gain") | G6 needs c1-only solves (G6 draft change) | no physical gain; G6 must adopt the same metric | as the base option |
| Effect on G5 | G5/G6 merges wait for the freeze (P-201 (3)) in every option; the slip is development time + pilot + freeze path | same, shortest | same | same |

---

## 5. Rules kept

- No simulation ran. One Python process ran at a time, at 25 MB.
- Only the committed D51 tables and D22's `reach.json` were read.
- No file under `pilot_r2/` was opened or written; tours 7-10 and `pilot_r2/logs/` were not read.
- No frozen file and no decision-log or master-specification text was edited.
- New files on `g4-pr2-rca`: `OPTION_DESIGNS.md`, `option_numbers.py`, `results/option_numbers.json`, plus a README
  cross-reference.
