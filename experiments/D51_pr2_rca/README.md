# D51: root-cause analysis of the two PR2 failures (s28151 t18, s28153 k7) from saved records

> **Status note (2026-12-22, docs-status-sync):** the scope decision of §6 was taken: P-208 (in principle), then P-209 to P-212. PR2 failed 7/10 (P-207); P-209 raised the pre-freeze round cap to 3 and PR3 (10 fresh tours, c1 one-layer receives only, 10 of 10 to pass) is the final round (P-209 to P-212); the replays are deferred until after PR3. Option A's fix continues on development seeds only (P-208 (3)); options D and E were not chosen (P-208 (4)). Kept as written. **Update 2027-01-01:** rounds 3 and 4 passed 10 of 10 (unscored; round 3 only under an exception; P-223, P-287), and G4's rules and robot program are frozen (P-312). The scored run has not been flown; G4 is not passed.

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

## Revision 1 (2026-12-19): revised after independent review 0f71be6

Sections 1-6 were revised after the independent review `REVIEW_RCA_INDEPENDENT.md` (commit `0f71be6`, branch
`g4-rca-review`) and the checks X1-X3 (`X1_X3_PRESTATED.md` at `8bf24f6`, run afterwards: `X1_X3_RESULTS.md` at
`1cd3694`). The original text is unchanged in git history: `git show 9ebb7fb:experiments/D51_pr2_rca/README.md`
(identical in `0f71be6`). Section 7's T1-T4 table is a record committed at `515dda3` and is **not** edited; new
predictions are added after it as T5-T7.

What changed and why:
1. **Correlation evidence for cause 1 withdrawn.** corr(z0, dz) = -0.63, corr(y0, dy) = -0.88 and
   corr(|dz|, drift) = 0.75 are not evidence of re-seating. corr(x0, x1 - x0) is negative under almost any model; with
   z1 independent of z0 it would be -0.78 (review F1). In fact corr(z0, z1) = +0.92 and the slope of z1 on z0 is
   0.75: offsets mostly persist through a turn. corr(|dz|, drift) is close to a definition, because drift is measured
   in the core's frame. The "moderate-strong" rating is withdrawn.
2. **Cause 1 cannot by itself exceed 2° in either failure.** Both starting offsets were below the limit (|r0| 1.58°
   and 1.41°). t18 ended as far from square as it started (1.58° → 1.55°); t2 overshot square (review F2).
3. **New cause: move type.** Move type (side × quarter type) explains R² 0.31 of core rotation, against 0.007 for
   |z0| (review F3). X1: offset size tracks core rotation within +x prime turns (corr 0.94) but not within ±y half
   turns (0.02 / -0.02). X3: none of the 7 turns over 1.5° is a pure re-seat; each has 1.0-1.6° of rotation
   perpendicular to "back to square".
4. **Cause 2 restated as linked to cause 1.** At k7 the B-versus-A roll mismatch was ordinary (z = +0.74); the tail was
   the inherited cube-in-A offset (-1.60°, the minimum of 36; review F5).
5. **Comparisons with G2 and D10 qualified** for move mix (review F4); the straddle A2 rate is given empirically
   (about 1 in 35 closures, review F8); option (b)'s c1 margin corrected (review F10).
6. **Predictions:** T1-T3 have little power against the rivals; only T4 does (review F6). T5-T7 (X1-X3 on the new
   tours) are added in section 7, dated, before tours 7-10 were read.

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
| `x_checks.py`, `X1_X3_PRESTATED.md`, `X1_X3_RESULTS.md` | Checks X1-X3 from the review (revision 1): predictions committed before the run; tables only. Outputs `results/x1_x3.json`, `tables/x3_large_turns.csv`, `tables/x_class_stats.csv`. |
| `REVIEW_RCA_INDEPENDENT.md` | The independent review (`0f71be6`) that revision 1 answers. |
| `x_t18_variants.py` | Review checks X6 (perturbation) and X4 (squared core) on s28151 t18, and C5 (squared core on s28154 t4, cause 5), prepared after the merge (2026-12-20), NOT RUN. X4 and C5 are diagnostic-only state edits, disclosed, never in a scored path. Pre-stated outcomes in its docstring and `OPTION_TESTS_READY.md` §8. |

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

### What the offsets do during turns (`FACT` across all 56 turns; revised after independent review 0f71be6)

Withdrawn: the original version cited corr(z0, dz) = -0.63, corr(|dz|, drift) = 0.75 and, at +x, corr(y0, dy) =
-0.88 (n = 17) as evidence that the core moves back toward A's lattice. The numbers are correct but are not evidence
for it (Revision 1, item 1): under "z1 independent of z0" corr(z0, dz) would be -0.78, and corr(|dz|, drift) is
close to a definition.

What the records do show:
- **Offsets mostly persist through a turn.** corr(z0, z1) = +0.92; slope of z1 on z0 0.75; sd(z1)/sd(z0) 0.81
  (X2). They shrink by about a quarter on average.
- **Direction.** 27 of 28 turns with core rotation ≥ 0.8° and |r0| ≥ 0.3° rotate with a positive cosine against
  -r0 (0.46-0.92; review F1). This is the one direct pointer toward re-seating.
- **Depends on move type** (X1, X2):
  - +x prime turns (n = 11; t2's class): the pad-normal offset is reset during the turn, y0 -1.35° to +0.19° →
    y1 -0.08° to +0.71° (slope about 0). Core rotation tracks |y0| (corr 0.96).
  - ±y half turns (n = 13 + 6; t18's class): z partly re-seats (slope 0.55 at +y), but core rotation does not
    track the offset size (corr 0.02 and -0.02).
- **No large turn is a pure re-seat** (X3). Of the 7 turns over 1.5°, none ended closer than 0.72 × its starting
  offset. Each had 1.0-1.6° of rotation perpendicular to "back to square".
- On the ±y sides, where all rolls but one have the same sign in the record's convention, the effect is one-sided
  (unchanged from the original):
  - Positive z0 values were pulled back: +1.55 → -0.26 (t18, +y); +1.20 → +0.68 (s28151 t20, -y);
    +0.78 → +0.39 (s28155 t6, -y); +0.77 → +0.27 (s28145 t14, +y).
  - Negative ones hardly moved: -1.76 → -1.67; -1.70 → -1.71; -1.25 → -1.17 (all +y). The two largest |z0| on t18's
    edge gave the smallest rotations, 0.44° and 0.57° (review F3).
  - A one-sided pattern cannot separate "re-seat toward 0" from "drag to a fixed stop".
- On t18's edge, runs that started near y0 ≈ 0 moved about -1.3° about A's pad normal, away from the lattice:
  0.07 → -1.32 (s28154 t6, c1); -0.06 → -1.33 (s28155 t8); -0.29 → -1.53 (t18); +0.46 → -0.97 (s28146 t16)
  (review F3).

### Interpretation (`INFERENCE`; revised after independent review 0f71be6)

- **t18 is roughly the vector sum of two rotations of similar size**, neither above 2° on its own:
  - a face-axis re-seat of the inherited +1.55° (cause 1);
  - a rotation of about 1.2-1.3° about A's pad normal, away from the lattice, that recurs on this edge whatever the
    offset (cause 5 in section 5, new: move type).
  - √(1.81² + 1.24²) = 2.19°. In norm the core went 1.58° → 1.55° off square: it did not "snap back to square".
  - "Cause 1 drives it" and "the edge's geometry drives it" fit the records about equally well.
- The drift excess and the core-rotation excess are probably one event: `nontarget_drift_deg` is measured in the
  core's frame (`readout.poses`), so it records the core turning relative to the A-held cubies as drift
  (drift ≈ 0.63·|dz| + 0.2°).
- Part of the "inherited offset" may be play between the core and the cubies, not the whole cube's orientation in
  A's grip: |r0| correlates with the stage cubie-lattice residual (r = 0.51); core rotation does not (r = 0.02)
  (review F12).
- Torque: over all 56 turns corr(FT τz, core rotation) = -0.08. t18's high torque may be a consequence of the core
  moving, not its cause (review, cause 4).
- Whether the A-held layers themselves moved relative to each other cannot be told from the records. They store no
  per-cubie orientations. Replay Q1 (P1b) settles it.
- Numerical sensitivity of the simulation can be neither supported nor excluded from the records (check X6).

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
  - Revised after independent review 0f71be6: the 2.7× ratio and PR2's higher mean than D10 are partly a move-mix
    effect. PR2 has 18 of 32 turns in the two high-rotation classes (+x prime 9, +y half 9), D10 6 of 24. G2's moves
    are all at +x from a fresh grasp. The ratio is not evidence that inherited offsets have grown (review F4).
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
  - Revised after independent review 0f71be6: the empirical rate is 1 of 35 first closures = 2.9 % (Clopper-Pearson
    95 % 0.07-14.9 %), about 16 % per tour at 6 closures, with a very wide interval (`FACT`, review F8). The width
    depends on a misalignment whose tail comes from inherited offsets, so the normal tail is not a safe model; the
    empirical figure should be quoted next to it. PR2 + D10 straddle tours had 3-10 first B closures.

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
- Added after independent review 0f71be6 (`FACT`, review F5, 36 straddle closures):
  - The sum needs A's approach axis to map onto minus B's approach axis at this receive; the signs above assume it.
  - The **B-versus-A mismatch at k7 was ordinary**: +1.80° against +1.52 ± 0.38° (z = +0.74), below the maximum of
    1.88°.
  - The **cube-in-A part was the tail**: -1.60° against -0.20 ± 0.55° (z = -2.55), the minimum of the 36.
  - The additive model does not hold well across the straddle rows: (resB_z - misBA_z) on resA_z has slope -0.41,
    r = -0.38.
  - The straddle intercept at zero misalignment (55.40 mm, against 55.04 mm for c1) is a 0.36 mm hold offset that the
    roll mismatch does not explain: contact geometry or clamp.
  - Without the two k7 rows the straddle correlation is still 0.74 (slope 0.18).

### Interpretation (`INFERENCE`; revised after independent review 0f71be6)

- B was gripping a cube that was in a known state. A2 flagged a closure outside a band that was never calibrated for
  straddle.
- Withdrawn: "the excess came from two tails adding in the same direction". Only one part was a tail: the 1.6°
  cube-in-A offset inherited from k5-k6, the same class of offset as cause 1. **Causes 1 and 2 are linked**: the stop
  was mostly an inherited offset on top of a straddle baseline (about +0.36 mm hold offset plus a steeper slope) that
  the band never covered.
- Consequence for fixes: a per-hold A2 band would also hide a 1.6° inherited offset; squaring the cube in A's grip
  before a receive would address the tail but not the 0.36 mm baseline.
- A plausible reason for straddle's higher intercept and steeper slope: with c1 the pads clamp only the outer layer,
  which can re-seat as a face turn. A straddle grip clamps two layers, and a misaligned cube can only align by
  rotating as a whole in A's grip. This mechanism predicts **rigid** in replay Q2's P2b; "twist" would refute it
  (stated here before Q2 runs; review X8).
- This is consistent with D26's "twist preload in E" under straddle.

### t2 R' core-rotation excess (2.155°, which already fails s28153 without the stop) (`FACT`)

- Turn at +x, arm A grasp n-x:y+y.
- The rotation axis is A's pad normal: [0.28, 0.96, -0.09].
- The pre-turn offset was -1.35° about the pad normal, and the core re-seated by +2.06° to +0.71°. The offset was
  inherited from A's receive at k2 (-1.19°), after B's straddle receive at k1.
- Added after independent review 0f71be6 (`FACT`, review F2 and X1-X3): |r0| was 1.41°, below 2°. Squaring exactly
  would have been a 1.41° rotation. The excess came from overshooting square (y1 = +0.71°, the largest of the 11 +x
  prime turns) and a +0.62° change about A's x axis. In t2's class offset size tracks core rotation closely
  (corr 0.94), so cause 1 is the better-supported explanation for t2, with the overshoot unexplained.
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
- Added after independent review 0f71be6 (`FACT`, review F10 and §4): the drift hold effect survives tour-level
  clustering (exact permutation, 6 straddle against 6 c1 tours, PR2 + D10: p = 0.024). Core rotation by hold at tour
  level: p = 0.53. Move mix differs between tours (review F4), so event-level comparisons by hold are also confounded
  by move type.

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

Revised after independent review 0f71be6 and X1-X3. Cause ids 1-4 keep their original numbers so that references
elsewhere (the brief, option designs) stay valid; the new cause is id 5. The original table is in
`git show 9ebb7fb:experiments/D51_pr2_rca/README.md`.

| Rank | Id | Cause (evidence) | Cheapest falsifiable check | Fix families (none would change frozen thresholds) |
|---|---|---|---|---|
| 1 | 1 | Inherited cube orientation offsets about pad normals, carried through handoffs and (partly) re-seated during turns. **A contributor in both core-rotation failures, the main explanation for t2; not by itself enough to exceed 2° in either** (both \|r0\| < 2°). `FACT`: offsets are inherited (k15-k18, k1-k2); 27 of 28 larger rotations point back toward the lattice; within +x prime turns core rotation tracks \|y0\| (corr 0.96, n = 11). `INFERENCE`: **moderate for +x prime turns, weak for ±y half turns** (corr 0.02, n = 13). The earlier correlation evidence (-0.63 / -0.88 / 0.75) is withdrawn (regression-to-the-mean artefact). | X4 (Q1 with the core squared: ≤ 0.5° under cause 1); X1/T5 on tours 7-10 (offset coefficient and within-class correlation); Q1 P1a/P1b for timing and grip slip. | Square the cube in A's grip before each turn or receive; reduce the pad-normal error handed on at receives; planner cost against handing a pad-normal error onto a turned face's axis. X3 suggests squaring removes only the "along" part of large rotations (0.8-1.9°), not the 1.0-1.6° "across" part. |
| 2 | 5 (new) | **Move type: ±y half turns rotate the core more (mean 1.10° against 0.49° for quarter turns), and there the rotation does not depend on the inherited offset's size; on t18's edge cores that started near square rotated about 1.3° about A's pad normal, away from the lattice.** `FACT`: class explains R² 0.31 of core rotation, \|z0\| 0.007; on t18's edge cores starting near y0 ≈ 0 moved about -1.3° away from the lattice; X3: 3 of 7 large turns have the Hmc signature, none the pure re-seat one. `INFERENCE`, **plausible**; for t18 about as consistent with the records as cause 1 (t18 ≈ a 1.81° face-axis re-seat ⊕ a 1.24° pad-normal rotation). | X4 (core squared: still 1.2-1.4°, mostly about A's pad normal, under cause 5); X5 (z0 mirrored); X1/T5 on tours 7-10. | Planner cost or exclusion for the ±y half-turn edge (as for edge 5); split the half turn or change B's grasp/roll on that edge; slower roll. Not addressed by squaring the cube. |
| 3 | 2 | The straddle A2 band was never calibrated for two-layer grips (+0.56 mm shift, of which about 0.36 mm is a hold offset unexplained by roll mismatch), **plus an unusually misaligned cube at k7: the inherited 1.6° cube-in-A offset (cause-1 class)**; the B-versus-A roll mismatch at k7 was ordinary. `FACT` for the shift (robust, also in independent development data) and the k7 decomposition; `INFERENCE` for the mechanism. Linked to cause 1. Did not change s28153's result (t2 had already failed). | Q2/Q2c: P2b rigid (predicted by the stated mechanism) versus twist (refutes it); X7 (Q2 with the cube squared: A2 ≈ 55.78 mm, a pass, if the offset is the tail). | A per-hold A2 band from development data (post hoc for PR2; would also hide a 1.6° inherited offset); square the cube before receives; c1-only receives. |
| 4 | 3 | Limits calibrated outside the tour regime: drift is measured relative to the core (drift ≈ 0.63·\|dz\| + 0.2°, so it mostly re-measures core motion); 2° set on G2 fresh-grasp turns; part of the "offset" may be core-versus-cubie play (\|r0\| vs lattice residual r = 0.51). `INFERENCE`, plausible. | Q1 P1b: did the A-held layers actually rotate relative to each other? | A revised metric (drift relative to the A-held layers) or limit, only in a new pre-registration with a rationale independent of PR2 (otherwise post hoc). |
| 5 | 4 | Turn torque demand on this edge (t18 highest of 56). `FACT` that it was highest; over 56 turns corr(FT τz, core rotation) = -0.08. `INFERENCE`: weak; torque may be a consequence of the core moving. | Q1 (pad and contact forces in time) | Slower roll; edge exclusion (as for edge 5). |

Not ranked: numerical sensitivity (neither supported nor excluded; X6). The rival "this week's fixes caused it"
remains not supported (section 4; the review agrees).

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
- Revised after independent review 0f71be6: a fix aimed at cause 1 alone (squaring the cube) addresses t2's class
  but, on X1-X3, probably not the ±y half-turn rotation (cause 5). A fix plan needs both, or a planner change for the
  ±y half-turn edges.

**(b) Narrow G4 to c1 holds.**
- Removes the straddle A2 issue. c1 margin (corrected after independent review 0f71be6): 1.01 mm from the c1 mean,
  about 10 sd; 0.64 mm from the c1 maximum (55.54 mm). The original "0.64 mm, more than 6 sd" mixed the maximum with
  the sd. The development history has two c1 closures over the band (56.73 and 56.69 mm, `tour_dev2` 29878 and
  29899, before the pad-axis fix, with the handoff-8 slip; D26 README).
- Removes the elevated straddle drift.
- Does not remove the core-rotation tail (c1 up to 91 % of the limit), nor cause 5 (the high-rotation move classes
  occur in both holds).
- Amends P-183 D9 ("both holds balanced"); claims are limited to c1.
- Still needs a pilot round to stand as a pre-freeze pilot (amended P-193 (e)).

**(c) A pass bar below "all pass", with a statistical rule fixed before more data is seen.**
- The pass rate is reported with a confidence interval. For example, 16/20 gives a 95 % lower bound of about 0.56
  (two-sided Clopper-Pearson; the one-sided 95 % bound is 0.60; method named after independent review 0f71be6).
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

Note added with revision 1 (the T1-T4 table above is unchanged since `515dda3`): the review (F6) found that T3
cannot tell re-seating from random post-turn offsets (under "z1 independent of z0" it passes with probability 1.000),
T1 re-tests a shift already established, and T2's slope range includes c1's slope. Only T4 has real power; on the
existing data t18 would be a near miss (|r0·a| = 1.114 against 1.0). T1-T4 will still be scored as written.

### T5-T7 (added after review, before reading tours 7-10)

Added 2026-12-19 at 23:42Z (commit `c770783`) on branch `g4-rca-review`, after the independent review (`0f71be6`) and after X1-X3
were run on the six PR2 + six D10 tours (`1cd3694`). **Tours 7-10 (s28157-s28160, and s28161/s28162 if present) and
`pilot_r2/logs/` were not read by the author of this section.** The ranges below were chosen with the six-tour
results in view, so these predictions are out of sample only with respect to tours 7-10. They are scored on the new
tours' turns only, with the X1-X3 definitions of `X1_X3_PRESTATED.md` (r0, r1, class, axis). No evaluation code for
the new-tours-only subset exists yet: it must be committed before the new tables are opened (otherwise the scoring is
done from the tables by the rules below, and that is disclosed).

| Prediction | What it says (cause it tests) | Falsified if | Not testable if |
|---|---|---|---|
| T5a | Mean core rotation of the new ±y half turns exceeds that of the new quarter turns by at least 0.3° (cause 5; six-tour value 1.10° vs 0.49°). | the difference is < 0.3° | fewer than 3 turns in either group |
| T5b | Within the new +x prime turns, corr(core rotation, \|y0\|) ≥ 0.5 (cause 1 in t2's class; six-tour 0.96). | corr < 0.5 | fewer than 4 such turns |
| T5c | Within the new ±y half turns, corr(core rotation, \|r0\|) < 0.3 (cause 5 against cause 1; six-tour 0.02 / -0.02). | corr ≥ 0.3 | fewer than 5 such turns |
| T6 | Over all new turns, the slope of z1 on z0 is 0.5-0.95 and sd(z1)/sd(z0) < 1 (partial persistence; six-tour 0.75 and 0.81). | outside these ranges | fewer than 8 new turns |
| T7 | No new turn with core rotation > 1.5° shows the pure re-seat signature (\|r1\|/\|r0\| ≤ 0.5 and cos(axis, -r0) ≥ 0.8), and every new ±y half turn > 1.5° has at least 1.0° of rotation perpendicular to -r0 (six-tour: 0 of 7 re-seat-like; perpendicular 1.30-1.55° in the ±y half turns). | either part fails | no new turn > 1.5° |

What each outcome means (`INFERENCE`, stated now): T5a and T5c passing with T5b passing is the revised picture
(cause 1 at +x prime, cause 5 at ±y half turns). T5c or T7 failing would move weight back to cause 1 as the single
driver. T5b failing would weaken cause 1 in t2's class. T6 outside its range in either direction would contradict
partial persistence (slope near 1: exact persistence; near 0: no relation).

### X9: record timing of tour 7 (to do after `PILOT_DONE`; not done now)

The tour-7 record may have been written before T1-T4 (`515dda3`, 2026-12-19 21:58Z) or before this section; the
protection is procedural (not read; `run_offline.sh` refuses new trials while `PILOT_DONE` is absent), not the record
being absent (review F7). After `PILOT_DONE`, record the mtime of `pilot_r2/run/results/PR2/s28157.json` against
21:58Z and against the commit time of this section (`git log -1 --format=%cI -- experiments/D51_pr2_rca/README.md` at
the commit that added "T5-T7"), and state both in the disclosure. Reading the mtime is not done before
`PILOT_DONE`.

### Suggested order of replays after the pilot (`PROPOSAL`, revision 1; nothing here was run)

Given the revised ranking (cause 1 and cause 5 close for t18; cause 2 linked to cause 1), the most informative order
is the one that first establishes the replay is valid and stable, then separates cause 1 from cause 5 on t18, then
tests cause 2. The prepared queue (`tools/after_pilot_queue.sh`, order Q2, Q1, Q2c, Q1c) is not changed here; this is
a suggestion for the user. X4-X7 need new code (a state snapshot at TA_t18 / H1_7, a diagnostic state edit outside
any evaluation, disclosed under CLAUDE.md), so they come after the prepared replays.

| Order | Replay | Why now | Pre-stated outcomes |
|---|---|---|---|
| 1 | Q1 (s28151 t18, about 1.85 h) | Gate for everything on t18: V1/V2 validity; provides the TA_t18 state for X4-X6. | V1 fails: void, stop the t18 line. P1b "layer static": core-versus-cubie motion, supports cause 3's metric reading. P1b "layer follows": the whole cube turned in A's grip. Added now, to be computed from Q1's audit: the pad-normal component (about -1.24°) happens during the roll and the A-side layer follows it (cause 5: a pivot between A's pads); if it happens outside the roll, cause 5 as a turn-driven rotation is weakened. |
| 2 | Q2 (s28153 k7, about 45 min) | Cheap; tests cause 2's stated mechanism. | P2b "rigid": consistent with the stated straddle mechanism. "twist": refutes it (X8). P2c is already known from the records (3.39° vs 3.40°) and adds nothing. |
| 3 | X6 (three perturbed runs from TA_t18) | X4/X5 differences of about 1° mean nothing if the turn is numerically sensitive. | Spread of core rotation < 0.1°: stable, go on to X4. > 0.3°: the 2.19° is not a stable mechanistic quantity; report that and do not interpret X4/X5. |
| 4 | X4 (Q1 with the core squared in A's grip) | The single most discriminating test between causes 1 and 5. | ≤ 0.5°: cause 1 (squaring is the fix). 1.2-1.4°, mostly about A's pad normal: cause 5 (squaring is not enough). Between 0.5° and 1.2°: both contribute. |
| 5 | X7 (Q2 with the cube squared before H1_7) | Tests the cause 1 → cause 2 link. | A2 about 55.78 mm (≤ 56.18): the inherited offset made the stop. ≥ 56.18 mm: hold geometry alone. |
| 6 | Q2c, then Q1c | Controls; lower value once Q1/Q2 are in. | Q2c: P2b on a passing straddle receive, same reading as Q2. Q1c: P1c, core moves < 0.3° during the roll. |
| 7 | X5 (z0 mirrored) | Only if X4 leaves cause 1 in play. | dz ≈ +1.5°: symmetric re-seat (cause 1). dz ≈ 0: one-sided drag to a stop. |
