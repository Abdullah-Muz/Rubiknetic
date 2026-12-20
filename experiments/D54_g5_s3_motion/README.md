# D54 — G5 stage S3: checking the cube state from cameras during a tour (DRAFT; UNSCORED; no renders)

**Status: DRAFT PROPOSAL — NOT APPROVED, NOT IN FORCE, UNSCORED.** Written 2026-12-19 on branch `g5-s3-motion`
(from `g5-perception-kickoff` at `e32ff89`). This is future-roadmap code. It does not change a locked decision, the
master spec, the decision log, a frozen path, the G4 executor, any G6 file or the estimator. **No MuJoCo simulation,
physics step, model compile or render was run for D54.** Every executor used here is a fake. Nothing below is a
perception result.

Labels: `FACT` (code or committed record, with its location), `INFERENCE`, `ASSUMPTION`, `PROPOSAL` (for the user to
decide), `SYNTHETIC` (D54 runs of the decision rules under made-up error models; these say nothing about the D47
estimator).

Read first (read-only): `experiments/D47_g5_perception/S3_DYNAMIC_READING_DESIGN.md` ("S3 note"),
`PHASE_5_G5_PREREGISTRATION_DRAFT_v0.md` (stage S3, PH list), `G5_DECISION_BRIEF_DRAFT.md` (A2, D1-D4, E3-5..E3-7),
`src/rubiknetic/perception/` (contract, `hypothesis.post_turn_test` / `layer_offsets`, `fusion`, `g6_adapter`), D47
`real_pose_eval.py`, and `experiments/D28_g4_planner/seq_tour.py` (phases).

## 1. What is built

All new code is in `src/rubiknetic/g5_motion/` and this folder. No existing file was edited.

| File | What it does |
|---|---|
| `g5_motion/phases.py` | The phase sequence `seq_tour` runs for a compiled plan on the clean path, with the `run_phase` names (`H0`, `Z_t0`, `TP_t0` ... `C2_carry#2` ... `R6_3`, `HOLD_end`), and the situation at each phase end: holder, the other arm's posture, contact motion, settle time, commanded cube orientation, grippers at the cube. Checks the plan for consistency (ops vs steps, turn orientations, carry `R_before`/`R_after`, A's grasp chain). |
| `g5_motion/visibility.py` | Pose-based visibility model: a facelet is visible if a fixed camera faces it (cos >= 0.20, the estimator's `cos_min`) and no fingertip pad at the cube covers it. Option-B camera positions are copied from the D47 calibration. Geometry only. |
| `g5_motion/schedule.py` | **Check-point scheduler.** Lists every phase end where a check is possible (still, held by one arm, visible, decidable), each with its **expected belief**: the start belief with each completed commanded turn applied through `perception.hypothesis.predict_after`, which goes through the oracle `cube_logic`. Each point gets its O-point (O0-O5, S3-a), check kind and whether it gates. Deterministic, with a digest. |
| `g5_motion/monitor.py` | **Runtime monitor.** `assess` classifies one check as CONFIRM / CONTRADICT / SUSPECT / ABSTAIN, using an exact facelet match, `post_turn_test` and the layer-offset result. `RuntimeMonitor.step` applies rules M1-M6 (§3) and returns CONTINUE / RECHECK / SAFE_STOP. Every call adds one log record. It never takes ground truth. |
| `g5_motion/evaluate.py` | **Offline S3 harness.** Executor protocol ("render at the instant + estimate"); fake executors `SyntheticPerception` and `ReplayExecutor`; fault injection on the belief side (`wrong_start`, `skipped_turn`, `over_rotation`, `wrong_layer`); scoring on a separate evaluation path; false-alarm and missed-detection rates with exact Clopper-Pearson intervals and tour counts. |
| `g5_motion/recorded.py` | **Real adapter**, written but never run. Takes a D50 tour recording (`model.mjb`, `qpos.npy`, `labels.json`), finds the last recorded pose of the check point's phase, renders the 4 fixed cameras (metering + exposed) and runs the D47 estimator. With `alignment=True` it also runs `layer_offsets` at post-turn points. It reuses D47 `real_pose_eval` (the `split_qpos` cut, the FK belief, `World.shooter`, `runtime_estimate`). Ground truth is available only through `RecordedTruth` (evaluation side). Exercised only with an injected fake `real_pose_eval`. |
| `g5_motion/hook.py` | `PhaseEndHook`: the object the proposed executor hook (§7) would call at each phase end. It ignores phases that are not check points, and stops observing if the executor leaves the predicted phase sequence (for example a retry's `BACK_k`). |
| `schedule_fixtures.py` → `results_schedule_fixtures.json` | Runs the scheduler on the 9 compiled fixture plans. |
| `evaluate_synthetic.py` → `results_synthetic.json` | `SYNTHETIC`: the decision rules under 6 error models on the 9 fixture plans. |
| `tests/` (5 files + `conftest.py`) | 44 tests (§10). They live here, not in `tests/`, to keep this branch to new paths. PROPOSAL: move them to `tests/test_g5_motion_*.py` at merge. |

## 2. Check-point scheduler

Rules (`PROPOSAL`; S3-a, brief D1):
- **Still:** no contact motion during the phase (`INFERENCE`, S3 note §1: H2-H4, R2-R4 and TURN are excluded), and the
  phase ends with a commanded hold of at least 0.3 s (`FACT` settle times from `seq_tour` / D26 `handoff.py`).
- **Held:** exactly one arm holds the cube.
- **Visible:** at least 27 facelets are visible.
- **Decidable:** every alternative outcome the check must rule out differs from the expected state on at least 2
  visible facelets (the hypothesis test's `min_support`). At a post-turn point the alternatives are the other
  outcomes of the 19-hypothesis set from the pre-turn belief. At every other point they are the 18 single-layer moves.
- **O-points:** O0 `H0` (acquire, gating); O1 `TP_*` (pre-turn: evidence only, plus the D2 pre-turn gate); O2 `TR_*`
  (post-turn, gating); O3 `H6_k` / `R6_k` (unchanged after a handoff, gating); O4 `C2_carry` (unchanged after a carry,
  gating); O5 `HOLD_end` (final, reported). Every other still, held and visible phase end (`Z`, `TA`, `C1`, `C3`, `P1`,
  `H1`, `H5`, `T1`, `R1`, `R5`) is listed as an extra point, evidence only. The monitor acts on O-points only by
  default (`act_on="o_points"`).

On the fixture plans (`results_schedule_fixtures.json`; d22_tour, dev 178000 / 178046, pilot_d10 528145-528150):
- `FACT` (this run): 9 plans gave 280 O-points (O0 9, O1 54, O2 54, O3 116, O4 38, O5 9). That is a mean of **31.1
  O-points per tour**, 24.1 of them gating (the S3 note estimated ≈ 35 and ≈ 28 from the round-2 means of 14.6
  handoffs and 5.9 reorients). The fixtures also have 615 extra points.
- Every candidate was possible under the default settings, and every O-point was decidable (minimum 2 discriminating
  facelets or more). Building one schedule takes 1.2-1.9 s.
- Tests show the plan consistency checks pass on all 9 plans, phase names are unique, the orientation changes only
  in `C2_carry`, and every expected belief matches `cube_logic` applied directly (final state = all moves of the plan).
- `FACT` (model check): at the G2 pose, the facing test gives each fixed camera exactly the world faces that D47's view
  table (design §2.2, `view_faces.json`) shows with accepted facelets (`test_facing_reproduces_d47_view_table_pattern`).
  The cube centre (0.5, 0, 0.3) agrees with every `a_receive` nominal A pose in the fixtures (gripper base − C lies
  along the grasp axis n).
- `INFERENCE` (the model is optimistic): for the two situations of D47's only real-pose run, the model sees 48
  facelets at `P1_1` (A holds at G2, B at pre-grasp) and 50 at `H6_1` (B holds, A retreated). The estimator actually
  left 7 and 10 unread there, so the model misses about 1 and 6 occluded facelets. Arm bodies and finger links are not
  modelled. The runtime decision does not depend on the model (the estimator's own FK mask decides what is read), but
  "possible" and "decidable" are upper bounds until the model is calibrated on S3 renders.

## 3. Runtime monitor rules (`PROPOSAL`; S3-b, S3-c, D2, PH-19, PH-20)

Evidence for one check (`assess`):
- **post_turn:** `post_turn_test(pre_turn, commanded)`.
- **All other kinds:** a KNOWN reading compared letter for letter with the expected state, plus
  `post_turn_test(expected, "none")`.

| Class | Tests that produce it |
|---|---|
| CONFIRM | ACCEPT; or KNOWN reading = expected (not at post-turn) |
| CONTRADICT | FAULT_DETECTED; KNOWN reading ≠ expected; POSE_MISMATCH; MISALIGNED (`layer_offsets`, only at post-turn: PH-20) |
| SUSPECT | INCONSISTENT. Treated as an abstention unless `suspect_is_contradiction=True` |
| ABSTAIN | UNDECIDED, CAMERA_FAULT, NO_BELIEF, no observation, turned layer not measurable (`ALIGNMENT_UNMEASURED`) |

Decision rules:
- **M1 two-view confirmation.**
  - A first CONTRADICT gives RECHECK (the contradiction is now pending).
  - SAFE_STOP needs a second CONTRADICT at a later check point with different images, and at least one of the two
    must be a gating point.
  - Identical image hashes do not count as a second view: renders are deterministic, so re-rendering a static scene
    proves nothing (S3-c).
  - `stop_immediately_on` lets the user make chosen tests stop at once (default: none).
- **M2 one re-check.** A pending contradiction must be resolved at the next acted-on check point
  (`max_recheck_points=1`):
  - CONFIRM clears it (logged as an unconfirmed contradiction);
  - CONTRADICT stops (M1);
  - an abstention stops with "contradiction unresolved", except in one case. If the first contradiction named an
    alternative state, and the re-check view abstains on the expected state but positively supports that
    alternative, the re-check counts as the second contradicting view (`ALTERNATIVE_CONFIRMED`) and the stop state
    is KNOWN. This was added after the first synthetic run: a wrong-layer turn is two moves away from the expected
    state, so the later "unchanged" test cannot name it (INCONSISTENT), and every wrong-layer stop had state UNKNOWN.
- **M3 abstentions defer.** An abstention never stops the tour by itself.
- **M4 pre-turn gate (D2).** At `TP_*`, after that point's own evidence, every completed turn must be confirmed and no
  contradiction may be pending. Otherwise SAFE_STOP. The start belief counts as confirmed only once O0 or a later
  point confirms it (tier 1: no first turn without B0).
  - Exception (S3-a makes O1 evidence only): a contradiction first seen *at* the TP itself, on a confirmed belief,
    lets the turn go ahead. The post-turn check then resolves it under M1/M2. The trade-off is that one turn may run
    on a wrong belief before the stop; `evidence_only_contradiction_blocks_turn=True` makes the TP stop instead.
- **M5 turns.** A completed turn leaves the belief unconfirmed until a later check confirms the expected post-turn
  state.
- **M6 final point.** The final label is CONFIRMED or UNCONFIRMED. A contradiction still pending at `HOLD_end` is a
  SAFE_STOP.
- **State at a SAFE_STOP.** KNOWN only if both contradicting views name the same alternative state; otherwise UNKNOWN.

**Runtime inputs only** (A2 / PH-17 wording: "robot signals and camera images"):
- Tested:
  - A static AST check that `assess`, `RuntimeMonitor`, `build_schedule`, `belief_trace` and `run_tour` name no
    ground-truth object, with a positive control on `score_tour`.
  - The monitor module imports neither the evaluation code nor the recording code.
  - `RuntimeMonitor.step(cp, obs)` has no other argument.
  - For the real adapter, a poison test: garbage in the cube's qpos columns leaves every estimator input identical.
- `INFERENCE`: the plan-derived expected belief is legitimate runtime knowledge: it comes from the commanded plan and
  the declared start, never from simulator state.

## 4. Offline evaluation harness and synthetic results (`SYNTHETIC`)

- **RUNTIME path:** `run_tour(schedule, executor, cfg)`.
- **EVALUATION path:** `score_tour(run, schedule, world, onset)`.
  - `world` maps each phase to the actual state. It is built by the same belief propagation, but with the moves the
    world actually applied.
  - A clean check is one where world == expected. A false contradiction is a CONTRADICT on a clean check.
  - Clean tours: a SAFE_STOP is a false stop.
  - Faulted tours: detection = a stop at or after the onset; also reported are latency in acted-on checks, turns
    executed on a wrong belief before the stop, and whether a KNOWN stop state is the actual state.
- Rates are Clopper-Pearson, with one-sided 95 % bounds (k = 0 → ≈ 3/n) and the number of distinct tours per check
  type. Checks within a tour are correlated (S3 note §4).

Each error model was run as 9 plans × 20 clean seeds (180 clean tours) plus 9 plans × 3 seeds × 4 belief-side faults
(108 faulted tours). Every visible facelet is read unless dropped (`p_unread`). Misreads are independent and
confident (margin 20). These are **not** D47 behaviour: D47 never produced a confident misread on clean development
states.

`SYNTHETIC` results (`results_synthetic.json`; 469 s, one process, peak RSS 104 MB; monitor defaults):

| Error model | Clean tours stopped (exact 95 % CI) | False CONTRADICT on clean gating checks | Faults detected: wrong start / skipped / over-rotation / wrong layer (of 27 each) | Missed, of which final label CONFIRMED |
|---|---|---|---|---|
| unread 15 % | 0/180 [0, 0.020] | 0/5,477 (upper 95 % 5.5e-4) | 27 / 27 / 27 / 27 | 0, 0 |
| + misread 1e-3 | 0/180 [0, 0.020] | 0/5,477 | 27 / 27 / 27 / 27 | 0, 0 |
| + misread 1e-2 | **15/180** [0.047, 0.134] | 0/5,163 | 27 / 24 / 22 / 21 (6 stopped before the onset) | 8, **0** |
| + 3-misread burst on one face, 1e-2 per check | 0/180 | 0/5,477 | 27 / 27 / 27 / 27 | 0, 0 |
| + camera fault 5 % of checks | 0/180 | 0/5,477 | 27 / 27 / 26 / 26 | 2, 0 |
| unread 40 % | 0/180 | 0/5,477 | 27 / 27 / 27 / 27 | 0, 0 |

In every model, every detected fault stopped before the next turn (0 turns on a wrong belief), the mean latency was
1.0-2.4 acted-on checks, and **no check CONFIRMED a wrong belief** (false confirmations 0 in every model and O-point).

- `INFERENCE` (rules only):
  - Independent random misreads almost never look like a layer move. The hypothesis test calls them INCONSISTENT or
    UNDECIDED, not FAULT_DETECTED, and illegal readings are never KNOWN. So the false-stop channel under misreads is
    **abstention persistence**: all 15 clean stops at 1e-2 came from M4 "belief unconfirmed" at a pre-turn gate, none
    from a false contradiction.
  - The 8 misses at 1e-2 and the 2 under camera faults all ended with the final label UNCONFIRMED. They must be faults in
    the last turn: M4 would have stopped at any later pre-turn gate, because no check confirmed a wrong belief.
    This is deduced from the rules, not read from per-tour rows, which are not saved. These tours are not confident-wrong, but they are not stopped
    either: whether an UNCONFIRMED final label counts as a G5 failure is a user decision (§8).
- `INFERENCE`: the per-check false-alarm channel that matters for f ≤ 5e-4 is therefore a confident CONTRADICT on a
  clean check. That needs a misread pattern that equals a legal layer move (FAULT_DETECTED), a POSE_MISMATCH caused
  by a pose-belief error, or a misaligned-layer flag after a clean turn. These synthetic models do not produce any of
  those. Only real renders of
  clean tours can bound that channel (§9).
- The 0/5,477 clean gating checks reach a one-sided bound of 5.5e-4, but they come from 180 synthetic tours of 9
  plans. This is a statement about the rules under these models, not a perception rate.

## 5. The real adapter (never run on real renders)

`RecordedTourExecutor(run_dir)` reads a D50 recording, cuts each pose once (`split_qpos`) and tracks the robot's
cube-pose belief from gripper FK (`track_beliefs`, R2 / E3-5). For a check point it:
1. takes the last recorded pose of the phase (`last_pose_of_phase`; a phase name that occurs in two separate blocks
   is ambiguous and skipped);
2. renders 4 cameras × (metering + exposed) through `World.shooter` (`mj_forward` on its own MjData, no physics
   step, 60-render cap per process, memory gate);
3. runs `runtime_estimate`, plus `layer_offsets` at post-turn points (`offsets_fn` can be injected, for example to
   pass the FK occlusion mask as `robot_mask`, which the default call does not);
4. returns `Observation(estimate, alignment, image hashes, meta)`.

`RecordedTruth` (evaluation only) reads the cube columns through D47 `TruthModel`. The real path is exercised only
with a fake `real_pose_eval` module in `tests/test_g5_motion_recorded.py`.

## 6. Assumptions (`ASSUMPTION` unless marked)

1. **Phase names and settle times** are `seq_tour` at `e32ff89` with RECENTRE and FUSE on (`FACT` for that commit).
   They must be re-read from the frozen G4 executor before any scored use (prereg §10 item 4). Only the clean path is
   modelled; a retry or a stop takes the tour off-schedule, and the hook then stops observing.
2. **Observation instant:** the end of the phase's commanded settle (the last recorded pose of the phase). No extra
   robot motion is made for perception (S3 note §2).
3. **Visibility model** (§2): camera facing plus fingertip pads only. It is optimistic, uncalibrated, and models no
   arm or link bodies.
4. **Cube orientation** comes from the plan (`RC_G2` start, `R_after` of each carry). The orientation the estimator
   uses at runtime is the robot belief (E3-5); the plan orientation only feeds the visibility model.
5. **Belief space.** Expected beliefs are propagated in whatever colour space the start belief is given in (a turn
   acts the same way on L and P). There is an open documentation conflict for G6 recolouring: the S3 note §5 says
   the camera sees the logical state L = X·P (painted stickers), while `g6_adapter.py` says the camera sees the
   physical P (relabelling). The monitor works either way, but the start belief must be given in the camera's
   space. This is for the user / the estimator owner to settle (it ties to E3-6 / PH-23).
6. **Timing:** the monitor's latency is not modelled. The executor waits at the phase end until the estimate is
   done, which is acceptable in simulation (time does not advance while waiting). Online cost is in §9.
7. **Synthetic error models** are rule tests only (§4).

## 7. Proposed hooks (diffs, NOT applied)

**G4 executor** (`experiments/D28_g4_planner/seq_tour.py`, G4-frozen after sign-off, so this needs a new revision
and the A2 amendment). The hook is a keyword argument, not a module global, so the D53 G6 adapter's rule "nothing set
in the module" still holds:

```diff
@@
-def run(seed: int, hold: str, plan_path: str, stop_after: int = 10 ** 6) -> dict:
+class PerceptionStop(Exception):
+    """G5 S3 (D54 PROPOSAL): a camera check at a phase end decided SAFE_STOP."""
+
+
+def run(seed: int, hold: str, plan_path: str, stop_after: int = 10 ** 6, phase_end_hook=None) -> dict:
@@ def run_phase(name, fn):
         pose_t[name] = float(d.time)                 # audit (P-185, D8)
+        if phase_end_hook is not None:               # G5 S3: observe only; the hook renders from its OWN MjData
+            v = phase_end_hook(name, {"model": arm.m, "qpos": d.qpos.copy(), "robot_qpos": robot_joint_state(d),
+                                      "cube_centre_belief": cube_belief_now(), "holder": holder_now()})
+            if v and v.get("action") == "SAFE_STOP" and not rec["safe_stop"]:
+                rec["safe_stop"] = {"k": k, "op": None, "reason": f"perception SAFE_STOP ({v['rule']})",
+                                    "t": float(d.time), "state": v.get("state_label", "UNKNOWN"), "source": "camera"}
+                raise PerceptionStop
         return name
@@
-    try:
+    try:
         run_phase("H0", ...)
         ...
+    except PerceptionStop:                           # B or A holds; no further command, SAFE_STOP settle below
+        rec["ops_completed"] = n_ops_done
     finally:
@@
-def scored_tour(seed, hold, plan_path, fault=None, fault_op=None, scored_seeds=None):
+def scored_tour(seed, hold, plan_path, fault=None, fault_op=None, scored_seeds=None, phase_end_hook=None):
@@
-    rec = run(seed, hold, plan_path)
+    rec = run(seed, hold, plan_path, phase_end_hook=phase_end_hook)
```

- `robot_joint_state(d)`, `cube_belief_now()` and `holder_now()` are small read-only helpers over what `run` already
  tracks (`cube_from_A` / `cube_from_B`, `cin`).
- The hook is `g5_motion.hook.PhaseEndHook(schedule, observe)`. Its `observe` copies `qpos` into its own MjData,
  calls `mj_forward`, renders and estimates.
- Non-intrusion must be shown the P-186 (6) way: identical `d.ctrl` hashes per step with the hook on and off on
  clean tours, with the hook rendering but never stopping.
- Record fields: `move.camera`, `stage.camera` = the hook's per-point log records; `final_camera` = the final label
  (prereg §2.2 item 3).
- With `hook=None`, the clean path is unchanged.

**G6 runner** (`src/rubiknetic/g6/seq_tour_adapter.py` on `g6-s1-tools`, D53; not edited):

```diff
-SCORED_TOUR_KEYWORDS = ("seed", "hold", "plan_path", "fault", "fault_op", "scored_seeds")
+SCORED_TOUR_KEYWORDS = ("seed", "hold", "plan_path", "fault", "fault_op", "scored_seeds")
+OPTIONAL_KEYWORDS = ("phase_end_hook",)              # G5 S3 camera-gated runs only (A2 / PH-17 amendment)
@@ class SeqTourG6Executor:
-    def run_tour(self, seed, hold, plan_path, ...):
+    def run_tour(self, seed, hold, plan_path, ..., camera_hook=None):
+        kw = {} if camera_hook is None else {"phase_end_hook": camera_hook}
-        rec, arrays = mod.scored_tour(seed=seed, hold=hold, plan_path=plan_path, ...)
+        rec, arrays = mod.scored_tour(seed=seed, hold=hold, plan_path=plan_path, ..., **kw)
```

- At the start of a solve, the O0 reading goes through `perception.g6_adapter.from_reading` → `solve_gate`
  (U1-U3): only a KNOWN reading starts a solve.
- That reading becomes the hook's start belief for the first tour. Each later tour's start belief is the previous
  tour's last confirmed belief, or the solve stops.
- A hook SAFE_STOP is a G6 failure "perception SAFE_STOP (rule)", counted per check type (S3 note §5.7).

## 8. User decisions this depends on

| Item | What D54 assumes (all PROPOSAL until decided) |
|---|---|
| S3-a / D1 O-point placement | the phase ends of §2; extras evidence only |
| S3-b / D2 / PH-19 gating policy | M1-M5: two-view confirmation, one re-check, abstentions defer, pre-turn gate |
| S3-c REOBSERVE meaning | "the next check point with different images", never a re-render |
| S3-d / D4 / PH-23 false-alarm target | f ≤ 5e-4 per gating check claimed only with ≈ 6,000 clean checks; the harness reports exact bounds |
| S3-e / D3 / PH-20 layer-offset role | gating at post-turn only, at the estimator's 3° (`layer_offsets` defaults); elsewhere logged |
| PH-17 / A2 (P-181 R1 runtime-input amendment) | "robot signals and camera images" (+ robot FK for the occlusion mask and pose belief) for G5 tours only |
| PH-18 recovery tier | tier 1 (SAFE_STOP; a KNOWN stop state is reported, never acted on) |
| E3-5 runtime pose source | robot belief (FK + in-grip estimate), as `real_pose_eval` R2 |
| E3-6 G6 UNKNOWN contract, §6 item 5 colour space | `g6_adapter` U1-U3; which colour space the camera reads |
| PH-1/2/3/4 camera model, exposure, alias check, fusion | taken from whatever estimator configuration `real_pose_eval.load_pipeline` gives (step-9 + ALIAS10); D54 does not choose |
| `stop_immediately_on`, `max_recheck_points`, `suspect_is_contradiction`, `act_on`, `evidence_only_contradiction_blocks_turn` | defaults as above; each is a user option |
| Final label UNCONFIRMED (no stop, belief not confirmed after the last turn) | reported, not counted as a stop; whether it fails a G5 tour (A5 clean-tour rule) is undecided |

## 9. What has never run on real renders, and the budget for a first real S3 run

Never run:
- `RecordedTourExecutor` and `RecordedTruth` (fakes only);
- the monitor on any D47 estimate from a rendered image;
- `layer_offsets` inside the loop;
- the visibility model against FK masks of tour states;
- the executor hook (§7, not applied);
- any clean-check false-alarm count.

Every synthetic number in §4 is about the rules.

**First real S3 run (`PROPOSAL`, after the G4 pilot finishes and its D50 recording exists; one process at a time,
MemAvailable ≥ 5 GB before every render):**
- **Input:** the full D50 recording of one development tour (default `/tmp/rubiknetic_tour_gif`, seed 28146) and its
  compiled plan. First a dry run (no render): map check points to recording poses, track beliefs, and confirm the
  phase names match the schedule.
- **Renders:** 8 per check point (4 cameras × metering + exposed; D47 R3). At 31-35 O-points per tour that is
  ≈ 250-280 renders. At the measured 0.80 s median (D47 step 11) to ≈ 1.2 core-s per render (D47 S0), rendering takes
  ≈ 3.5-5.5 min.
- **Estimates:** one per check point, ≈ 14 s (D47 step 11: 37 s wall for 12 renders and 2 estimates) to 15-25 s
  (S3 note §3), so ≈ 8-15 min.
- **Layer offsets:** at the ≈ 6 post-turn points, not timed yet (`INFERENCE`: seconds to tens of seconds each).
- **Total:** ≈ 15-25 min per tour on one core, with peak RSS ≈ 0.75 GB (D47 step 11: 0.73 GB).
- **Render cap:** D47's 60-render cap per process holds 7 check points, so either shard by check point (≈ 5
  processes per tour, as `real_pose_eval --start-handoff`) or have the user approve a higher per-process cap for S3
  (≈ 300).
- **Output:** per check point the monitor log, the `RecordedTruth` comparison and the image hashes; clean-check
  CONTRADICT counts per O-point with exact bounds (n = 1 tour: no rate claimed).
- **Not in this run:** camera-gated stopping in a live tour, which needs the §7 hook in a new G4 revision and the A2
  amendment.

## 10. Tests and how to run

`FACT` (2026-12-19, WSL Ubuntu-24.04, project venv, one process): **44 passed** in 3 min 10 s, peak RSS 114 MB.

| File | Tests | Covers |
|---|---|---|
| `test_g5_motion_schedule.py` | 14 | phase names and counts on all 9 fixture plans; `#n` and `t<k>+` naming; rejection of inconsistent plans; orientation changes only in carries; cameras = D47 calibration; cube centre vs plan grasps; facing pattern = D47 view table; pad coverage; determinism; expected beliefs = `cube_logic`; O-point counts; threshold behaviour; the world override |
| `test_g5_motion_monitor.py` | 14 | M1-M6 on synthetic estimates: clean tour; transient contradiction cleared; skipped turn stopped by two views with the KNOWN state; identical images are not a second view; abstentions stopped at the pre-turn gate; unconfirmed start; layer offsets gating only post-turn and unmeasured layer → abstain; immediate-stop option; POSE_MISMATCH; logging and replay; the M4 evidence-only exception; isolation (AST names, imports, signature, replay unchanged under a different world) |
| `test_g5_motion_evaluate.py` | 7 | Clopper-Pearson reference values and the ≈ 3/n bound; face-block order; fault onsets; synthetic executor determinism; perfect perception: 0 false stops, every fault stopped with 0 turns on a wrong belief; scoring |
| `test_g5_motion_recorded.py` | 6 | last pose of a phase; observation plumbing and render count; the cube-column poison test; render budget; truth side separate; schedule names map onto a seq_tour-style label list |
| `test_g5_motion_hook.py` | 3 | clean phase stream; a faulted stream stops before the next turn starts; an off-schedule phase disables the hook |

```
# WSL, from the worktree root, one process at a time, free -g >= 5 GB available:
OMP_NUM_THREADS=1 PYTHONPATH=src python -B -m pytest -q -p no:cacheprovider experiments/D54_g5_s3_motion/tests
OMP_NUM_THREADS=1 PYTHONPATH=src python -B experiments/D54_g5_s3_motion/schedule_fixtures.py
OMP_NUM_THREADS=1 PYTHONPATH=src python -B experiments/D54_g5_s3_motion/evaluate_synthetic.py   # ~8-20 min
```

No new dependency (numpy, scipy, the cube oracle and the perception package only). `cube_logic` is imported, never
modified.
