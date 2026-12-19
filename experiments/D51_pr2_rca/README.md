# D51: root-cause analysis of the two PR2 failures (s28151 t18, s28153 k7) from saved records

Status: UNSCORED diagnostic. Written 2026-12-19 while the PR2 pilot was still running (tour 7 of 10).
Interim results were seen at 6 of 10 (P-203). Every PR2 statement here is about the six finished records
s28151-s28156. Records of tours 7-10 and `pilot_r2/logs/` were not read.

What was not done:
- No MuJoCo simulation, replay, compile or rendering ran.
- No frozen file was edited.
- Nothing under `pilot_r2/` was written or moved. The SHA-256 of all 18 record files read is the same before and
  after.

Evidence labels:
- `FACT`: computed from the records or read from the code.
- `INFERENCE`: a reasoned interpretation.
- `ASSUMPTION`: taken as given without a check.
- `PROPOSAL`: a suggestion, not decided.

Every statistical test below is exploratory. It was chosen after the PR2 results were seen.

## Files

| File | What it does |
|---|---|
| `extract_tables.py` | Builds the per-turn table (`tables/turns.csv`, 56 turns: PR2 32, D10 24) and the per-B-receive A2 decisions (`tables/handoff_decisions.csv`). Sources: the records and their compiled plans. |
| `history_scan.py` | Collects every committed D26/D28 development record that names its hold, plus D10. Output: `tables/history_b_closure.csv` and `tables/history_turns.csv`, de-duplicated. |
| `closure_settle.py` | Reads B's aperture from `.signals.npz` at the A2 decision and over the following dwell. Output: `tables/b_closure_settle.csv`. |
| `closure_pose.py`, `turn_pose.py` | Compute the core's residual rotation from the nearest cube symmetry, using `phase_end_core_pose` (P-185) in A's and B's gripper axes (x; y = pad axis; z = approach axis). Inputs: before and after each B receive, and before and after each turn. They also split the misalignment at a receive into a cube-in-A part and a B-versus-A gripper part. |
| `analyse.py` | Writes `results/summary.json`: all numbers quoted below, the tests (fixed RNG seed) and reference distributions (G2 scored moves, development history). |
| `run_offline.sh` | Runs all of the above in about 2 min, CPU only, under 0.3 GB. Re-running gives byte-identical tables and summary. |
| `replay_pr2.py`, `analyse_replay.py`, `py_blobs_2276c24.tsv` | Replays and checks prepared for after the pilot (section 7). Not run. |
| `OPTION_DESIGNS.md`, `option_numbers.py` | Costs of scope options A (fix + pilot), B (c1 only) and E (revised metric): files and frozen status, decision rows to amend, fix candidates with pre-stated tests, machine time (PROPOSAL, no option chosen). `option_numbers.py` is offline (tables + D22 `reach.json`), writes `results/option_numbers.json`. |

## 1. s28151 turn t18 (D2, op 27): what happened

### The turn's measurements (`FACT`, record `turn_logs.t18.move`)

| Measure | Value | Limit or comparison |
|---|---|---|
| Oracle | passed (D2 observed) | |
| Turn error | 0.117° | |
| Final cube state | correct | |
| Core rotation in A's grip | **2.195°** | 2.0° |
| Non-target drift | **1.391°** | 1.0° |
| Core slip | 0.056 mm | |
| Cubie penetration | 0.153 mm | |
| Pad penetration | 1.91 mm | |
| Wrist F/T τz peak | 0.604 N·m | highest of all 56 PR2 and D10 turns; FT_STOP is 1.0 |
| Tool torque on the layer | 0.615 N·m | highest of 56 |
| Drive impulse | 0.295 N·m·s, i.e. 0.147 per quarter | highest of 56; other +y half turns 0.08-0.13 per quarter |
| J7 lag | 0.068° | |
| R2 aperture maximum | 56.87 mm | R2 fires at 58.5 |

### Hold geometry (`FACT`)

- Arm A holds the cube with grasp COAX-p97:n-y:y+z: it enters from -y, so its approach axis is the turned face's axis.
- Arm B turns the +y face with grasp COAX-c1:n+y:y+x.
- This edge is the half-turn sibling of edge 5, which P-183 D1 excluded for prime turns. The half-turn edge stayed
  eligible.
- It ran 13 times in PR2 and D10, with core rotation 0.30-2.19°:
  - straddle: 2.19, 1.67, 1.52, 1.20, 0.99, 0.44°;
  - c1: 1.47, 1.24, 0.83, 0.59, 0.57, 0.57, 0.30°.

### Where and how the core rotated (`FACT`, `phase_end_core_pose`)

- All of the 2.195° falls inside move()'s window (TA end to TURN end). The core rotation between these phase ends
  reproduces `core_rot_deg` to 4 decimals.
- Before and after the turn, the core moved by 0.03-0.05°.
- In A's gripper axes the core's offset from the lattice went:
  - from [-0.07, -0.29, **+1.55**]° before the turn,
  - to [-0.06, -1.53, -0.26]° after it.
- So the core rotated **-1.81° about the face axis** (A's approach axis) and **-1.24° about A's pad normal**. The
  rotation axis is [0.01, -0.57, -0.83].

### Where the +1.55° offset came from (`FACT`)

The offset was built up across earlier handoffs:
- From k15 to k17 the cube sat about 1.4-1.7° off the lattice about A's pad normal (world y). The sign follows A's
  grasp.
- B's straddle receive at k17 kept it: B's residual about its own pad axis, also world y, was 1.37-1.55°.
- At k18, A re-grasped from -y. That grasp maps world y onto A's approach axis, so the offset appeared as +1.48°
  about the face axis (T1_18).
- `INFERENCE`: two-pad grasps do not constrain rotation about their own pad normal. At +x receives both grippers' pad
  axes are world y, so an error about y passes through unchanged.

### The core moves back toward A's lattice during turns (`FACT` across all 56 turns)

- During a turn the core tends to move back toward A's lattice: corr(pre-turn offset z0, change dz) = -0.63.
- The size of that move tracks the drift: corr(|dz|, drift) = 0.75.
- At +x turns the same holds about A's pad normal: corr(y0, dy) = -0.88 (n = 17).
- On the ±y sides, where all rolls but one have the same sign in the record's convention, the effect is one-sided:
  - Positive z0 values were pulled back: +1.55 → -0.26 (t18, +y); +1.20 → +0.68 (s28151 t20, -y);
    +0.78 → +0.39 (s28155 t6, -y); +0.77 → +0.27 (s28145 t14, +y).
  - Negative ones hardly moved: -1.76 → -1.67; -1.70 → -1.71; -1.25 → -1.17 (all +y).

### Interpretation (`INFERENCE`, moderate)

- The drift excess and the core-rotation excess are one event. B's turn re-seated the core about the face axis, by
  roughly the inherited offset.
- `nontarget_drift_deg` is measured in the core's frame (`readout.poses`), so it records the core turning relative to
  the A-held cubies as drift.
- The extra torque is consistent with dragging the core.
- Whether the A-held layers themselves moved relative to each other cannot be told from the records. They store no
  per-cubie orientations. Replay Q1 settles it.

### Why the online check "missed" it (`FACT`, code)

- This is by design, not a threshold difference.
- P-181 R1: the controller stops only on robot signals (jam_stop: FT τz > 1.0 N·m or J7 stall; and R2). The oracle
  and G2's per-move checks are audit only, and an audit failure is logged as a missed detection.
- The audit thresholds are the same as the criteria's:
  - `seq_tour.turn_audit`: drift `TA.T["nontarget_drift_deg"]` = 1.0, core rotation `TA.CORE_ROT_MOVE_DEG` = 2.0;
  - `criteria.py`: `NONTARGET_DRIFT_MAX_DEG` 1.0, `CORE_ROT_MOVE_MAX_DEG` 2.0.
- No robot signal came near a limit: FT reached 60 % of FT_STOP, R2's aperture stayed 1.6 mm below its limit, and J7
  lag was 0.07°.
- No robot-observable rule for core rotation or drift exists.

### Margins (`FACT`, `results/summary.json`)

**Core rotation:**

| Data set | n | Mean | p95 | Max | Over 75 % of limit | Over limit |
|---|---|---|---|---|---|---|
| G2 scored | 360 | 0.33° | 0.70° | 1.24° | | |
| Development tours | 50 | 0.58° | 1.28° | 1.975° (edge 5) | | |
| D10 | 24 | 0.77° | | 1.82° | 2 | 0 |
| **PR2** | 32 | **0.91°** | 1.89° | 2.195° | 5 | **2** |

**Non-target drift:**

| Data set | Mean | Max | Over limit |
|---|---|---|---|
| G2 | 0.12° | 0.31° | |
| Development | 0.25° | 0.67° | |
| D10 | 0.29° | 0.65° | |
| PR2 | 0.33° | 1.39° | 1 |

### Where the limits came from (`FACT`, `INFERENCE`)

- `FACT`: the 1° drift limit is from Phase 1 E1-2, where the observed drift was 0.07°.
- `FACT`: the 2° core-rotation limit is from G2 (prereg §8): "about 1 mm at the cube's corner radius", and beyond
  G2's tail (mean 0.32°, sd 0.19°).
- `INFERENCE`: both limits were set on single turns from a fresh grasp. G4 tours carry orientation offsets inherited
  through handoffs, and PR2's mean per-turn core rotation is 2.7× G2's.
- `INFERENCE`: the drift metric cannot tell a core re-seat from a rotation of the non-target layers.
- Changing either limit or definition now would be **post hoc**.

## 2. s28153 handoff 7 (op 11, B receives at +x, straddle): A2 failure

### Sequence (`FACT`)

1. Carry #3 (op 10) was normal:
   - carry rule silent;
   - A's aperture 55.870-55.911 mm;
   - B's F/T change 0.42 N; tracking 1.57 mm;
   - 0 unsupported steps; no slowed segment; start-guard deviation 0.0066 rad.
2. H2_7: B closed. A2 = mean of the last 8 samples = **56.255 mm**, against the band [54.68, 56.18], so 0.075 mm over.
   - I1 was not evaluated.
   - B's F/T |ΔF| reached 5.13 N during the close (the I1 witness limit is 0.3 N), so B was pressing on the cube.
   - A's aperture stayed 55.87-56.10 mm, inside A's band: A held throughout.
3. BACK_7, then the retry H2_7#2: **56.222 mm** (0.042 over).
4. SAFE_STOP "A2/I1 failed", state KNOWN, t = 214.23 s.

### Not the s28149 mechanism (`FACT`)

- D10 s28149 lost the cube in a carry, and A then closed empty at 4.37 mm ("A2/I1 failed" after a 2π joint-3 wrap,
  P-193).
- Here the cube was never unsupported, A held it, and B's closure was 0.04-0.08 mm wide.

### Not a closure that was still settling (`FACT`; a negative result, kept)

- At the decision B's aperture was falling at about -2.6 mm/s.
- But in every one of 34 passing straddle closures the aperture then *opened* by +0.12 ± 0.06 mm during the dwell
  (minimum +0.015 mm).
- So a later decision would not have passed.

### Straddle closures sit higher (`FACT`, PR2 + D10, held closures)

| Hold | n | Mean | sd | Max |
|---|---|---|---|---|
| straddle | 36 | 55.724 mm | 0.199 mm | 56.255 mm |
| c1 | 40 | 55.165 mm | 0.102 mm | 55.540 mm |

- The difference is +0.56 mm (permutation p < 1e-4).
- The development history shows the same: straddle 55.67 mm (n = 103), c1 55.22 mm (n = 115). Straddle closures in
  the 56.0-56.13 mm zone recur: turn_dev4 29889, turn_pilot 28125 and 28127, D10 s28148, PR2 s28155.
- `FACT`: the band came from dev1, "about each gripper's loaded closure, B 55.17-55.18 mm". That was 3 one-layer
  handoffs; straddle closures were not used.
- At straddle the upper margin is 0.46 mm, or 2.3-2.6 sd. A normal-tail estimate gives about 0.5 % per closure, and
  about 5 % per ten-receive straddle tour (`INFERENCE`, n = 35).

### The width tracks misalignment about B's approach axis (`FACT`)

- Under straddle the closure width tracks the core's misalignment about B's approach axis at the end of H1 (B open,
  before the close):
  - corr = 0.84, slope 0.21 mm/°, intercept 55.40 mm;
  - for comparison, c1: corr 0.63, slope 0.10 mm/°, intercept 55.04 mm.
- k7 had the **largest misalignment of the 36 straddle closures, 3.40°**. The next were 2.61° (s28148 k3, 56.103 mm)
  and 2.27° (s28155 k7, 56.056 mm). The retry repeated it: 3.39°.
- The 3.40° is roughly the sum of two parts:
  - **-1.60°** of cube rotation about A's approach axis, held in A's grip since A's receive at k6. It came from B's
    straddle hold at k5, which was 2.39° about B's pad axis.
  - **+1.80°** of B-versus-A gripper orientation mismatch. This mismatch is systematic at straddle receives
    (+1.52 ± 0.38°); at c1 receives it is +1.02 ± 0.61°.

### Interpretation (`INFERENCE`)

- B was gripping a cube that was in a known state. A2 flagged a closure outside a band that was never calibrated for
  straddle. The excess came from two tails adding in the same direction.
- A plausible reason for straddle's higher intercept and doubled slope: with c1 the pads clamp only the outer layer,
  which can re-seat as a face turn. A straddle grip clamps two layers, and a misaligned cube can only align by
  rotating as a whole in A's grip.
- This is consistent with D26's "twist preload in E" under straddle.

### t2 R' core-rotation excess (2.155°, which already fails s28153 without the stop) (`FACT`)

- Turn at +x, arm A grasp n-x:y+y.
- The rotation axis is A's pad normal: [0.28, 0.96, -0.09].
- The pre-turn offset was -1.35° about the pad normal, and the core re-seated by +2.06° to +0.71°. The offset was
  inherited from A's receive at k2 (-1.19°), after B's straddle receive at k1.
- The six +x R' turns after a carry are all high, 1.02-2.16°, in both holds. U' at the start of a tour, with no
  inherited offset, gave 0.15-0.35°.
- **Both failing tours fail on core rotation.** s28153 would have failed §5.2 even without the A2 stop.

## 3. Straddle vs c1: what 6 tours can and cannot show

**Tours** (`FACT`):
- PR2 c1 3/3 passed, straddle 1/3. Fisher one-sided p = 0.20.
- The 95 % CI for PR2's tour pass rate is 0.22-0.96.
- At tour level, chance cannot be excluded.

**Events** (`FACT`, exploratory; turns are clustered within tours, so p values are optimistic):

| Measure | Straddle | c1 | p |
|---|---|---|---|
| B closure width (above) | | | < 1e-4 |
| Turn drift, PR2 + D10 | 0.40° | 0.25° | 0.008 (0.003 stratified by side and quarter) |
| Turn drift, development history (data independent of PR2) | 0.30° | 0.20° | 0.01 |
| Core rotation, PR2 + D10 | 0.99° | 0.76° | 0.12 (not significant) |
| Core rotation, history | | | 0.16 (not significant) |

- Orientation offsets after receives are modestly larger under straddle: A after an A receive, |y| 0.81° vs 0.58°.

**What this supports:**
- `INFERENCE`: a hold effect on the A2 margin, with good support (mechanism plus a large shift).
- `INFERENCE`: a probable hold effect on drift.
- No demonstrated effect on core rotation.
- c1 turns also come near the core-rotation limit: PR2 c1 maximum 1.52° (76 %); D10 c1 1.82° (91 %).
- Turns are executed at c1 depth in both holds. Any hold effect on turns can only act through the cube state that the
  receives deliver.

## 4. This week's fixes

`FACT`:
- In s28151 and s28153 every A7d decision was "ok" at its first window. C2c's re-check acted once in PR2: s28155 k11,
  a tour that passed. At s28153 k7, A2 failed before any release, so A7d was never reached.
- Across all 29 PR2 carries:
  - no start-guard shift;
  - no slowed segment;
  - the carry-loss rule never fired;
  - A-empty never fired.
- F1/F2 were accepted under a bit-identical trajectory regression (P-194/P-195).
- The controller paths at bbd8be4 are identical to 2276c24.

`INFERENCE`:
- Both failures are independent of C2c, the carry fixes and the memory fix.
- The same mechanisms predate the fixes: a D10 straddle closure at 56.103 mm (s28148 k3), a D10 c1 core rotation of
  1.82°, and edge 5 at 1.975° in development.
- Not excluded: P1's unwinding changes compiled B ±y paths. It does not change the move window where the metrics are
  taken.

## 5. Candidate causes, cheapest checks, fix families

| Rank | Cause (evidence) | Cheapest falsifiable check | Fix families (none would change frozen thresholds) |
|---|---|---|---|
| 1 | Inherited cube orientation offsets about pad normals carried through handoffs, re-seated during turns. This drives the core-rotation excess in both failing tours and t18's drift. `INFERENCE`, moderate-strong: correlations -0.63 / -0.88 / 0.75. | (a) Replays Q1/Q1c: timing, and whether the A-held layer moves. (b) Pre-stated out-of-sample prediction on tours 7-10, after PILOT_DONE: section 7. | Re-seat the cube (square it in A's grip) before each turn or receive; reduce the B-versus-A roll mismatch at receives; prefer receive geometries that do not hand a pad-normal error onto a turned face's axis (planner cost). |
| 2 | Systematic B roll mismatch (+1.5° at straddle) plus straddle's stiff two-layer clamp, which widen B's closure. `FACT` correlation; `INFERENCE` mechanism. | Replays Q2/Q2c: rigid versus inter-layer twist (P2b), retry state (P2c). | Compensate B's roll target; a per-hold A2 band derived from development data (post hoc for PR2); c1-only receives. |
| 3 | Limits calibrated outside the tour regime: drift measured relative to the core; 2° core rotation set on G2. `INFERENCE`. | Q1 P1b: did the A-held layers actually rotate relative to each other? | A revised metric (drift relative to the A-held layers) or limit, only in a new pre-registration with a rationale independent of PR2 (otherwise post hoc). |
| 4 | Turn torque demand on this edge (t18 highest of 56). `FACT`; causal role unclear. | Q1 (pad and contact forces in time) | Slower roll; edge exclusion (as for edge 5). |

## 6. Implications for the scope decision (facts and trade-offs, no decision)

### P-200 verdict

- The P-200 verdict for PR2 is FAIL whatever tours 7-10 show.
- P-199 (2): no third round follows automatically. P-193 (e) caps fix-and-re-pilot rounds at 2.

### Options

**(a) Fix plus a new pre-registered pilot under an amended rule.**
- Needs the user to amend P-193 (e).
- Families 1 and 2 are controller changes. They need development evidence on development seeds, then fresh seeds.
- PR2's s28151 took about 2.5 h of wall time, so 10 tours take about 25-30 h of machine time.
- Risk: core-rotation margins in tours are thin in both holds.

**(b) Narrow G4 to c1 holds.**
- Removes the straddle A2 issue: c1 margin 0.64 mm, more than 6 sd.
- Removes the elevated straddle drift.
- Does not remove the core-rotation tail (c1 up to 91 % of the limit).
- Amends P-183 D9 ("both holds balanced"); claims are limited to c1.
- Still needs a pilot round to stand as a pre-freeze pilot (amended P-193 (e)).

**(c) A pass bar below "all pass", with a statistical rule fixed before more data is seen.**
- The pass rate is reported with a confidence interval. For example, 16/20 gives a 95 % lower bound of about 0.56.
- Under any rule adopted now, interim results have been seen (P-203) and must be disclosed.
- For reference: passing 10/10 with 80 % probability needs a per-tour pass rate of at least 0.978.

**(d) Stop G4 here.**
- PR2 is recorded as a negative pre-freeze result, together with this analysis.
- No further machine time.
- G4's claim becomes a documented feasibility limit.

## 7. Prepared post-pilot work (NOT run)

Cross-references (added 2026-12-19, before `PILOT_DONE`):
- Ordered steps from `PILOT_DONE` to the scope brief, with the user's STOPs: `AFTER_PILOT_FAIL_PATH.md`.
- The four replays and the GIF run one at a time through `tools/after_pilot_queue.sh` (checks before every job,
  including at least 5 GB available; log in `out/queue/`). The manual loop below stays valid.
- Offline re-run on the full set: `run_offline.sh --out-name D51_pr2_rca_t10 <trial list>` (replaces the
  `D51_PR2_TRIALS` folder copy described at the end of this section). T1-T4 check: `check_predictions.py`.

### Rules

- One MuJoCo job at a time.
- Check `free -g` before each run: at least 3 GB available.
- Use a detached checkout of PR2's commit, because merges after PR2 may change controller paths:

```
git -C /mnt/c/dev/Rubiknetic worktree add --detach /mnt/c/dev/Rubiknetic_wt_pr2_code 2276c247782d8b2cc96298f9b75b7ba79af4352c
cd /mnt/c/dev/Rubiknetic_wt_pr2_code
for P in Q2 Q1 Q2c Q1c; do
  OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=/mnt/c/dev/Rubiknetic_wt_pr2_code/src \
  /usr/bin/time -v /home/fwdev/.venvs/rubiknetic/bin/python -B -u \
  /mnt/c/dev/Rubiknetic_wt_pr2_rca/experiments/D51_pr2_rca/replay_pr2.py --code /mnt/c/dev/Rubiknetic_wt_pr2_code \
  --preset $P 2>&1 | tee /mnt/c/dev/Rubiknetic_wt_pr2_rca/experiments/D51_pr2_rca/out/$P.log
done
cd /mnt/c/dev/Rubiknetic_wt_pr2_rca/experiments/D51_pr2_rca && /home/fwdev/.venvs/rubiknetic/bin/python -B analyse_replay.py Q2 Q2c Q1 Q1c
```

### What the wrapper does

- `replay_pr2.py` runs D41's unchanged replay, re-pointed at PR2:
  - records, manifest and trials;
  - the 2276c24 blob table. The same `git ls-tree` filter reproduces D41's e3fa63b table byte for byte.
- Dry-checked: it loads, re-points and refuses a missing input without importing MuJoCo.
- `analyse_replay.py` was smoke-tested on a scratch copy of D41's R1 output:
  - its A-frame and B-frame residuals equal the record's `phase_end_core_pose` to 0.000°;
  - its pad-centroid measure is dominated by a ±9 mm geometric offset, so P2a is reported only.

### Presets

Wall-time estimates assume a quiet machine at about 12 s per simulated second, plus 70 s.

| Preset | Trial | Window | Estimated wall time |
|---|---|---|---|
| Q2 | s28153 | H1_7 to the end of H2_7#2 | about 45 min |
| Q2c | s28155 | H1_7 to the end of H2_7 | about 48 min |
| Q1 | s28151 | TA_t18 to the end of TURN_t18 | about 1.85 h |
| Q1c | s28156 | TA_t14 to the end of TURN_t14 | about 1.55 h |

Peak memory is about 0.9 GB. Each audit file is about 60-110 MB; keep it out of git.

### Pre-stated checks (docstring of `analyse_replay.py`)

| Check | Meaning |
|---|---|
| V1 | Trace and signals bit-identical; no module differs; no AuditedSim violation. If V1 fails, the replay is void. |
| V2 | The audit's A-frame core residual equals the record at every phase end, within 0.05°. |
| P2b | Straddled layers 0 and +1 within 0.5° of each other: "rigid"; otherwise "twist". |
| P2c | The retry has the same misalignment, within 0.3°. |
| P1a | At least 50 % of the face-axis core rotation happens during the roll: "drag"; otherwise grasp- or release-induced. |
| P1b | The A-side layer changes by less than 0.3° while the core changes by at least 1.5°: a re-seat. If the layer follows the core: A's grip slipped. |
| P1c | In Q1c the core moves by less than 0.3° during the roll. |

### Out-of-sample prediction for PR2 tours 7-10 (stated before reading them)

Run the offline pipeline with
`D51_PR2_TRIALS=s28151,...,s28160[,s28161,s28162]` in a copy of this folder inside the worktree (for example
`experiments/D51_pr2_rca_t10/`, so that the committed six-tour tables stay).

| Prediction | What it says | Falsified if |
|---|---|---|
| T1 | In the new tours, the straddle-minus-c1 mean B closure is at least 0.3 mm. | it is smaller |
| T2 | Within straddle closures, corr(A2 width, misalignment about B's approach axis) is at least 0.5, with slope 0.1-0.35 mm/°. | outside these ranges |
| T3 | Over the new tours' turns, corr(z0, dz) < -0.3 and, at +x, corr(y0, dy) < -0.5. | outside these ranges |
| T4 | Any new §5.2 core-rotation or drift failure has a pre-turn offset of at least 1.0° along its rotation axis. | a failure without one |
