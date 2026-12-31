# G4 scope decision after the round-2 pilot (PR2): brief for the user (DRAFT, 2026-12-19)

> **Filled 2026-12-20T16:26:07Z by `experiments/D51_pr2_rca/fill_brief.py`** from the D36 report `/mnt/c/dev/Rubiknetic_wt_g4_pr2_report/experiments/D36_pilot_report/out_pr2_final/pr2_pilot_final.json` (sha256 `25fffdc672720ca3`), `experiments/D51_pr2_rca_t10/results/predictions_T1_T4.json` (sha256 `a193cce9ef9f5cdc`), `experiments/D51_pr2_rca_t10/results/predictions_T5_T7.json` (sha256 `8534d006f820cb54`), t10 tables `experiments/D51_pr2_rca_t10`, replays: none given. Only the draft's result slots were filled, and §1.1a and §3.0 were inserted (labelled as computed from PR2 final counts); all other text is the draft's, written at 6 of 10 tours. The report came from the `g4-pr2-report` worktree: its git checks (section b) are of that worktree's HEAD. Run state COMPLETE; final count 7 of 10 passed. The recommendation (§5) is still empty: it is written only after this, labelled `PROPOSAL`.

**Status: DRAFT. Not a decision and not the P-200 (1) verdict. It has no recommendation yet.** P-199 (2) and
P-202 (1) say that if PR2 fails, the next step comes back to you as a scope decision, after a root-cause analysis.
This brief prepares that decision. **Interim results were seen at 6 of 10 tours (P-203).** Everything about PR2 below
comes from the six finished tours (s28151-s28156), as analysed in `experiments/D51_pr2_rca/README.md` (revision 1,
branch `g4-rca-review`, `c770783`; first version `515dda3`) and `experiments/D49_g6_offline/RELIABILITY_UPDATE_PR2_INTERIM.md`
(branch `g6-offline-tools`, `7fdc198`). Tours 7-10: their slots were filled mechanically by `fill_brief.py` (see the note below); the replays
are stated as run or not run in §1.3. No simulation was run to write this brief, and nothing under `pilot_r2/` was read.

**Revised 2026-12-19 after the independent review of D51** (`experiments/D51_pr2_rca/REVIEW_RCA_INDEPENDENT.md`,
`0f71be6`) and the record checks X1-X3 (`experiments/D51_pr2_rca/X1_X3_RESULTS.md`). Changed: page 1 "Why the two
tours failed" and "What it means for later gates"; the option A and B one-liners; §1.2 (T5-T7 added); §1.3 (suggested
order); §2; three numbers in options B and C (review F10). The options A-E themselves are unchanged. The earlier
text is in git history (`git show 0f71be6:docs/G4_SCOPE_DECISION_BRIEF_DRAFT.md`).

Labels used in the detail part: `FACT` (read in a record, a committed table or a decision row; source given),
`INFERENCE` (reasoned or computed from facts), `ASSUMPTION` (taken as given, not checked), `PROPOSAL` (an option for
you; none is chosen here).

---

## Page 1, in plain words

**What happened.** PR2 was G4's second and last allowed practice run before the freeze (P-193 (e): at most two
rounds). It runs 10 six-move tours. A tour passes only if every check passes. Of the first 6 tours, **4 passed and 2
failed**, so PR2 cannot pass, whatever tours 7-10 show (P-200 (1) needs every tour to pass). Both failures were on
"straddle" tours, where the receiving gripper holds two layers of the cube. The three "c1" tours (one layer) all
passed. Six tours are too few to say that straddle is worse: chance alone could give this split.

**Why the two tours failed.** Both failed tours failed because the cube's core rotated more than 2.0 degrees in the
holding gripper during a face turn (s28151 turn 18: 2.19°, which also tripped the drift check; s28153 turn 2:
2.16°). s28153 then also stopped on a width check. Two causes together explain the core rotation; neither explains
it alone:
1. *Small tilts carried through handoffs.* Each handoff can leave the cube about 1-2 degrees off square in the
   gripper, and a two-pad grip does not correct a tilt about the line between its pads, so the tilt is passed on.
   During the next turn part of that tilt is undone. Both failed turns started below the 2° limit (1.58° and 1.41°
   off square), so undoing the tilt alone cannot exceed it. In s28153 the core went past square (overshoot); in
   s28151 it ended as far off square as it started, tilted a different way. Evidence: moderate for the turn type of
   s28153 (the core's rotation there closely follows the tilt's size), weak for the turn type of s28151.
2. *The type of turn.* Half turns on the ±y faces rotate the core about twice as much as quarter turns (about 1.1°
   against 0.5° on average), and there the size of the starting tilt does not predict the rotation. On the hand-over
   geometry of s28151's turn 18, cores that started nearly square still rotated about 1.3 degrees about the holding
   gripper's pad axis, away from square. Turn type explains about a third of the variation in core rotation; tilt
   size alone explains almost none. s28151's turn 18 looks like the sum of a tilt being undone and this turn-type
   rotation, of similar size. Evidence: plausible, found after the fact in 56 turns; a replay with the cube squared
   will separate causes 1 and 2.
3. *A width band never calibrated for two-layer grips, plus an unusually tilted cube.* In s28153 the receiving gripper
   closed 0.04-0.08 mm wider than the allowed band, twice, and the robot stopped safely. The band was set from three
   one-layer handoffs; two-layer grips close about 0.56 mm wider on average. On top of that, this cube carried the
   largest inherited tilt of 36 two-layer receives (1.6°, the same kind of tilt as in cause 1). The cube was held
   the whole time. Evidence: strong for the 0.56 mm difference (36 vs 40 closures, and older development runs);
   the link to the inherited tilt is from the records. This stop did not change s28153's result: turn 2 had
   already failed.

The earlier wording of this page ("the core snaps back towards square", "fairly strong correlations") was withdrawn
after an independent review: the correlations were a statistical artefact and the failed turns did not end square.

None of these comes from this week's fixes (drop detector, carry fixes, memory fix). All were already present, below
the limits, in older runs.

**What it means for later gates.** If the per-operation failure rate seen in PR2 (about 2 %) held for full solves,
a full solve (about 98 operations) would succeed about 14 % of the time and a 10-move scramble about 37 % (G6 note).
Most of that gap comes from the turns' core-rotation excesses; how much of them causes 1 and 2 each explain is not
yet known.

**The choice you will be asked to make** (each option is set out below with cost, what it lets the project claim,
risk and effect on G5/G6):

| | Option | In one line |
|---|---|---|
| A | Fix and run one more pre-registered pilot | Change the controller (and/or the planner) to stop tilts building up and to avoid or change the ±y half turns, then run a new 10-tour pilot under an amended round limit. |
| B | Narrow G4 to one-layer (c1) grips | Drop straddle; still needs a pilot, and causes 1 and 2 (core rotation) are not removed. |
| C | A statistical pass bar fixed in advance | Accept "most tours pass" with a confidence bound, fixed before any new data and disclosing that PR2's interim results were seen. |
| D | Stop G4 here | Record PR2 as a negative result with the analysis; G4 is not signed off. |
| E | A revised check, in a new pre-registration | Measure drift against the held layers, or re-base the core-rotation limit, only with a reason that does not depend on PR2. |

Options can be combined (for example B + C, or A + E). **No recommendation is given yet.** It will be written after
tours 7-10 are read and the replays have run (the last section is left empty on purpose).

**Still to come before a recommendation:** tours 7-10 (ended: `PILOT_DONE` written 2026-12-20T06:18:48+00:00, from the D36 report), the four replays (about 5 h of machine
time, one job at a time), the four predictions D51 wrote down in advance, and three more added after the review
(still before tours 7-10 were read).

Numbering note: page 1 numbers causes by rank. In the detail part and in D51 they keep D51's ids: page-1 cause 1 is
D51 cause 1, page-1 cause 2 is D51 cause 5 (new), page-1 cause 3 is D51 cause 2.

---

## 1. What PR2 showed

### 1.1 Tours (`FACT`, D51 and the G6 note; holds by seed parity: odd = straddle, P-196)

| Tour | Hold | Result | First cause | Detail |
|---|---|---|---|---|
| s28151 | straddle | FAIL | turn t18 (D2, op 27): core rotation 2.195° > 2.0°, drift 1.391° > 1.0° | all 32 ops completed; final cube state correct; oracle saw the right move; logged as a missed detection (no online rule covers it, by design, P-181 R1) |
| s28152 | c1 | PASS | | |
| s28153 | straddle | FAIL | turn t2 (R', op 3): core rotation 2.155° > 2.0°; then handoff 7 (op 11): SAFE_STOP "A2/I1 failed" on both attempts (B's aperture 56.255 / 56.222 mm, band upper end 56.18 mm), state KNOWN | the A2 stop ended the tour at op 11 of 30 |
| s28154 | c1 | PASS | | |
| s28155 | straddle | PASS | | |
| s28156 | c1 | PASS | | |
| s28157 | straddle | FAIL | turn t8 (L2, op 15): core-rot L2: 2.263 deg > 2.0 | ops 26/26; handoffs 14/14; final state = full sequence: True; missed detections 1 |
| s28158 | c1 | PASS |  | ops 30/30; handoffs 18/18; final state = full sequence: True; missed detections 0 |
| s28159 | straddle | PASS |  | ops 27/27; handoffs 16/16; final state = full sequence: True; missed detections 0 |
| s28160 | c1 | PASS |  | ops 28/28; handoffs 18/18; final state = full sequence: True; missed detections 0 |
| s28161 / s28162 | | not in the trial list (the report's seeds are exactly 28151-28160) | | |

- Interim: 4 of 6 passed (95 % CI for the tour pass rate 0.22-0.96, D51 §3). c1 3/3, straddle 1/3 (Fisher one-sided
  p = 0.20).
- **P-200 (1) verdict: FAIL** (`INFERENCE` from the rule: two tours already failed). Final count: **7 of 10 passed** (3 failed, 0 not evaluated);
  run state **COMPLETE**; kill-and-resume **PASS**; D8 **PASS**. The verdict is taken only on
  the complete set (P-203). Mechanical reading of P-200 (1) rows 1-6 from the report (`fill_brief.py`): **FAIL** (rows not holding: 2, 3, 4); row 7 n_rca_required = 0 (a finding).
- Per operation (G6 note §2): PR2 interim 3 failures in 150 operations (1 tour-ending, 2 limit excesses on turns that
  completed); 0 A7d drop decisions, 0 of 29 carries failed.

### 1.1a Final counts (computed from PR2 final counts by `fill_brief.py`, 2026-12-20T16:26:07Z)

`FACT` per tour (D36 report sections a, g, h); `INFERENCE` for rates and intervals (exact two-sided 95 % Clopper-Pearson unless stated). Definitions as the G6 reliability note: exposure = executed operations plus one t0 per tour; *any* = every operation with a failure (tour-ending, §5.2 limit excess on a completed turn, a handoff retry); *tour-ending* = the operation a SAFE_STOP ended the tour at.

| Tour | Hold | Result | First cause | Detail |
|---|---|---|---|---|
| s28151 | straddle | FAIL | turn t18 (D2, op 27): drift D2: 1.391 deg > 1.0; core-rot D2: 2.195 deg > 2.0 | ops 32/32; handoffs 20/20; final state = full sequence: True; missed detections 1 |
| s28152 | c1 | PASS |  | ops 26/26; handoffs 14/14; final state = full sequence: True; missed detections 0 |
| s28153 | straddle | FAIL | turn t2 (R', op 3): core-rot R': 2.155 deg > 2.0 | ops 11/30; handoffs 6/18; final state = full sequence: False; missed detections 1; op 11 (b_receive, handoff 7): SAFE_STOP "A2/I1 failed", state KNOWN |
| s28154 | c1 | PASS |  | ops 27/27; handoffs 16/16; final state = full sequence: True; missed detections 0 |
| s28155 | straddle | PASS |  | ops 22/22; handoffs 12/12; final state = full sequence: True; missed detections 0 |
| s28156 | c1 | PASS |  | ops 25/25; handoffs 14/14; final state = full sequence: True; missed detections 0 |
| s28157 | straddle | FAIL | turn t8 (L2, op 15): core-rot L2: 2.263 deg > 2.0 | ops 26/26; handoffs 14/14; final state = full sequence: True; missed detections 1 |
| s28158 | c1 | PASS |  | ops 30/30; handoffs 18/18; final state = full sequence: True; missed detections 0 |
| s28159 | straddle | PASS |  | ops 27/27; handoffs 16/16; final state = full sequence: True; missed detections 0 |
| s28160 | c1 | PASS |  | ops 28/28; handoffs 18/18; final state = full sequence: True; missed detections 0 |

- Tours 1-6 against the interim read (P-203): same results as reported at 6 of 10.
- Tours: **7 of 10 passed**, 3 failed, 0 not evaluated; tour pass rate 95 % CI [34.8, 93.3] %.
- c1: tours 5 of 5 passed; per operation, any failure 0/141 = 0.00 % [0.00, 2.58] % (one-sided 95 % upper 2.10 %); tour-ending 0/141 = 0.00 % [0.00, 2.58] %.
- straddle: tours 2 of 5 passed; per operation, any failure 4/124 = 3.23 % [0.89, 8.05] % (one-sided 95 % upper 7.23 %); tour-ending 1/124 = 0.81 % [0.02, 4.41] %.
- **Per operation, all 10 tours: any failure 4/265 = 1.51 % [0.41, 3.82] %**; tour-ending only 1/265 = 0.38 % [0.01, 2.08] %. Of the 4: 1 tour-ending, 3 §5.2 limit excesses on completed turns, 0 handoff retries. (Interim at 6 of 10, G6 note: 3/150 any, 1/150 tour-ending.)
- Per kind (k any / n; tour-ending in brackets): A→B handoff (B receives) 1/75 (1) [0.0, 7.2] %; B→A handoff (A receives) 0/74 (0) [0.0, 4.9] %; turn 3/56 (0) [1.1, 14.9] %; carry 0/50 (0) [0.0, 7.1] %; t0 0/10 (a t0 failure would be listed below).
- P-200 (1) rows read from the report: 1 run state COMPLETE; 2 smoke verdict NOT PASSED; 3 every per-trial pass: False; 4 counting all 7 pass / 3 fail / 0 not evaluated of 10; 5 kill-and-resume PASS; 6 D8 PASS; 7 n_rca_required 0 (a finding, not a pass condition).
- Not in the report, so not filled here: the X9 disclosure (the time the s28157 record was written, README §7 X9), still to be added by hand.

### 1.2 Predictions written before tours 7-10 (D51 §7; results filled from `predictions_T1_T4.json` and `predictions_T5_T7.json`)

| Id | Prediction | Result |
|---|---|---|
| T1 | straddle-minus-c1 mean B closure ≥ 0.3 mm in the new tours | **HELD**: straddle − c1 = 0.572 mm (n 15 / 18) |
| T2 | within straddle closures, corr(A2 width, misalignment about B's approach axis) ≥ 0.5, slope 0.1-0.35 mm/° | **HELD**: corr 0.86, slope 0.183 mm/° (n 15) |
| T3 | over the new tours' turns, corr(z0, dz) < -0.3 and, at +x, corr(y0, dy) < -0.5 | **HELD**: corr(z0, dz) -0.68 (n 24), at +x corr(y0, dy) -0.87 (n 14) |
| T4 | any new §5.2 core-rotation or drift failure has a pre-turn offset ≥ 1.0° along its rotation axis | **HELD**: s28157 t8: core 2.263°, drift 0.435°, offset along axis 1.037° |

T1-T4 are as committed at `515dda3` and will be scored as written. The review (F6) found that only T4 has real power
against the rival explanations: T3 passes under almost any model, T1 re-tests a known shift, and T2's slope range
includes the c1 slope.

Added after the review, before tours 7-10 were read (D51 README §7, `c770783`; the ranges were chosen with the six
tours in view, so these are out of sample only for tours 7-10):

| Id | Prediction (cause it tests) | Result |
|---|---|---|
| T5a | new ±y half turns rotate the core ≥ 0.3° more on average than new quarter turns (cause 5) | **UNDECIDABLE** (fewer than 3 turns in a group) |
| T5b | within new +x prime turns, corr(core rotation, offset about the pad axis) ≥ 0.5 (cause 1) | **HELD**: corr 0.87 (n 6) |
| T5c | within new ±y half turns, corr(core rotation, offset size) < 0.3 (cause 5 against cause 1) | **UNDECIDABLE** (fewer than 5 new ±y half turns) |
| T6 | the face-axis offset partly persists through a turn: slope 0.5-0.95, spread ratio < 1 | **HELD**: slope 0.789, sd ratio 0.821 (n 24) |
| T7 | no new turn > 1.5° is a pure re-seat; every new ±y half turn > 1.5° has ≥ 1.0° of rotation away from "back to square" | **HELD**: no pure re-seat: True; ±y half perpendicular ≥ 1.0°: True; s28157 t8 2.26° (perp 0.57°), s28157 t14 1.74° (perp 1.06°), s28159 t16 1.60° (perp 0.30°), s28160 t8 1.56° (perp 0.37°) |

T5-T7 were scored by `check_predictions_t5_t7.py` (sha256 `4027d1573d6f9017`, from the T5-T7 output; same as the file in this worktree at fill time), with the README §7 rules, the X1-X3 definitions and the readings of `PRESTATED_READINGS.md` (T5c: one correlation over the +y and -y half turns, per-side values shown). Every new tour contributed scorable turns (24 in all).

Disclosure to add after `PILOT_DONE` (review F7, check X9): the time the tour-7 record was written, against the
times T1-T4 and T5-T7 were committed. The protection is that the records were not read, not that they did not yet
exist.

### 1.3 Replays (prepared in D51 §7, not run; about 5 h in total, one MuJoCo job at a time)

| Preset | Trial, window | Pre-stated checks | Result |
|---|---|---|---|
| Q1 | s28151, TA_t18 → TURN_t18 (≈1.85 h) | V1, V2; P1a (drag during the roll?), P1b (core re-seat vs A's grip slipping) | not run when this brief was filled (2026-12-20T16:26:07Z) |
| Q1c | s28156, TA_t14 → TURN_t14 (≈1.55 h) | P1c (control: core moves < 0.3° in the roll) | not run when this brief was filled (2026-12-20T16:26:07Z) |
| Q2 | s28153, H1_7 → H2_7#2 (≈45 min) | P2b (rigid vs inter-layer twist), P2c (retry repeats the misalignment) | not run when this brief was filled (2026-12-20T16:26:07Z) |
| Q2c | s28155, H1_7 → H2_7 (≈48 min) | control for Q2 | not run when this brief was filled (2026-12-20T16:26:07Z) |

If V1 fails (trace not bit-identical), that replay is void and says nothing about the mechanism.

Suggested order after the review (`PROPOSAL`, D51 README §7; the prepared queue runs Q2, Q1, Q2c, Q1c and is not
changed): Q1 first (validity, and the starting state for the new variants), then Q2; then three new diagnostic
variants that need code written after the pilot: X6 (three slightly perturbed re-runs of t18: is the 2.19° stable?),
X4 (t18 with the core squared in A's grip: ≤ 0.5° means cause 1, about 1.2-1.4° about A's pad axis means cause 5),
X7 (k7 with the cube squared: a pass at about 55.8 mm means the inherited tilt made the stop); the controls Q2c and
Q1c last. X4 and X7 set the cube's state by hand for diagnosis only, outside any evaluation, and must be disclosed as
such.

## 2. Root causes, with evidence levels (from D51 revision 1)

Revised after the independent review (`0f71be6`) and X1-X3. Ids are D51's (kept so that references stay valid);
rank is the revised order. All statistics are exploratory and post hoc.

| Rank | Id | Cause | Evidence | Level |
|---|---|---|---|---|
| 1 | 1 | Orientation offsets about a gripper's pad normal are carried through handoffs and partly re-seated during the next turn, which shows as core rotation (and in t18 as drift). A contributor in both failed turns, the main explanation for t2; **cannot by itself exceed 2° in either** | `FACT`: in s28151 the +1.55° pre-turn offset about the face axis was built up across k15-k18; in s28153 t2 the -1.35° offset came from the receive at k2. Both starting offsets were below 2° (\|r0\| 1.58°, 1.41°); t18 ended 1.55° off square, t2 overshot to +0.71°. 27 of 28 larger rotations point back toward the lattice. Within +x prime turns (t2's type) core rotation tracks the offset (corr 0.96, n = 11); within ±y half turns (t18's type) it does not (0.02, n = 13). Withdrawn: corr(z0, dz) = -0.63, corr(\|dz\|, drift) = 0.75, corr(y0, dy) = -0.88 (a regression-to-the-mean artefact: offsets mostly persist, corr(z0, z1) = 0.92) and the 2.7× ratio to G2 as evidence (move mix differs) | `INFERENCE`: moderate for +x prime turns, weak for ±y half turns; replay variant X4 tests it |
| 2 | 5 (new) | Move type: ±y half turns rotate the core more, independent of the offset; on t18's edge cores that started near square rotated about 1.3° about A's pad normal, away from square | `FACT`: move type explains R² 0.31 of core rotation, offset about the face axis 0.007; half turns 1.07° mean, quarter turns 0.49°; none of the 7 turns over 1.5° is a pure re-seat, each has 1.0-1.6° of rotation across "back to square". t18 ≈ 1.81° face-axis re-seat ⊕ 1.24° pad-normal rotation (√ of squares = 2.19°) | `INFERENCE`, plausible; about as consistent with t18 as cause 1; X4 and X5 test it |
| 3 | 2 | The A2 band was never calibrated for two-layer grips (+0.56 mm shift, of which about 0.36 mm is a hold offset that roll mismatch does not explain), plus an unusually misaligned cube at k7: the inherited 1.6° cube-in-A offset (cause-1 class). B's roll mismatch at k7 was ordinary (+1.80° against +1.52 ± 0.38°). Linked to cause 1 | `FACT`: straddle closures 55.724 ± 0.199 mm (n = 36) vs c1 55.165 ± 0.102 mm (n = 40), +0.56 mm, permutation p < 1e-4; same in development history (n = 103 / 115); k7's cube-in-A part -1.60° was the minimum of 36 (z = -2.55). Empirical straddle A2 exceedance 1 in 35 closures (95 % 0.07-14.9 %), about 16 % per tour at 6 receives | `FACT` for the shift and the k7 decomposition; `INFERENCE` for the mechanism; Q2 P2b ("twist" refutes the stated mechanism) and X7 test it |
| 4 | 3 | The limits were set outside the tour regime: drift is measured relative to the core (drift ≈ 0.63 × face-axis core rotation + 0.2°), the 2° core-rotation limit comes from single G2 turns from a fresh grasp; part of the "offset" may be play between core and cubies | `FACT`: 1° drift limit from Phase 1 E1-2 (observed 0.07°); 2° from G2 (mean 0.32°, sd 0.19°); offset vs cubie-lattice residual r = 0.51 | `INFERENCE`, plausible; replay Q1 P1b says whether the held layers really rotated |
| 5 | 4 | High turn torque on this edge (t18 had the highest of 56 turns) | `FACT` that it is the highest; over 56 turns corr(torque, core rotation) = -0.08 | weak; torque may be a consequence |

Not ranked: numerical sensitivity of the simulation (neither supported nor excluded by the records; X6).

Also `FACT` (D51 §4): every A7d decision in the two failing tours was "ok"; no start-guard shift, slowed segment,
carry-loss or A-empty fire in any of 29 PR2 carries; controller paths unchanged from `2276c24`. `INFERENCE`: both
failures are independent of C2c, the carry fixes and the memory fix. Note: s28153 already failed §5.2 at t2
before its A2 stop, so fixing cause 2 alone would not have passed that tour.

Not shown by six tours (`INFERENCE`, D51 §3): a hold effect on core rotation (p = 0.12 at event level, 0.53 at tour
level; not significant). c1 turns also come close to the core-rotation limit (PR2 c1 max 1.52°, D10 c1 1.82°, i.e.
76 % and 91 % of the limit; D10's 1.82° was a -y half turn, the type in cause 5). The drift hold effect survives
tour-level clustering (p = 0.024).

### 2.1 Option-design numbers that may need revisiting

`OPTION_DESIGNS.md` (branch `g4-pr2-rca`, `f35af53`, read only, not edited here) was written before the review. The
items below rest on cause 1 as the driver of in-turn rotation, or on the k7 additive decomposition, and may need
revisiting (`INFERENCE`; none is shown wrong yet, the replays decide):

| OPTION_DESIGNS item | Number or claim | Why it may change |
|---|---|---|
| §0 fact 3, S5 | "the core re-seats mostly about A's pad normal" in 6 of 7 turns ≥ 1.5° | X3: none of the 7 is a pure re-seat; in the ±y half turns the pad-normal part moved away from square (cause 5), so calling it a re-seat assumes cause 1. |
| A1 "which failures it addresses", upper bound | t18 "yes"; removing every pad-plane re-seat leaves 3 turns ≥ 1.5° and 1 over 2.0° (vs 7 and 2) | Assumes squaring before the turn removes the in-turn face-axis rotation one for one. X3: the rotation along "back to square" is 0.8-1.9°, the part across it 1.0-1.6°; under cause 5 t18 keeps about 1.2-1.4°. |
| A1 in-tour test (c) | predicted t18 core rotation < 1.2° with the cage | Sits at the edge of cause 5's expected 1.2-1.4°; the pass line separates nothing between causes 1 and 5 unless set by X4 first. |
| A3 upper bound (S5) | removing every pad-normal re-seat leaves 1 turn ≥ 1.5° (t18, 1.81°) and none over 2.0° | Counts t18's -1.24° pad-normal rotation (away from square) as a removable re-seat; under cause 5 orthogonal receives plus a cage would not remove it. |
| A3 / A4 in-tour test | t2: pre-turn \|resA_y\| < 0.5° gives core rotation < 1.0° | Supported in t2's class by X1 (core rotation ≈ \|y0\| plus an overshoot), but the overshoot ranged up to 0.81° beyond \|y0\| in the six tours, so < 1.0° is optimistic. |
| A2 "what it should do" (S4) | k7 at about 55.83 mm; minimum straddle margin +0.35 mm | Uses the additive width-misalignment model; review F5 found it weak across straddle rows (slope -0.41, r = -0.38) and the k7 tail was the inherited cube-in-A offset, not the roll mismatch. |
| §2.2 "Cause 1 acts at c1 too" | the two c1 turns ≥ 1.5° (D10 s28145 t12, PR2 s28156 t10) | X3 classes both as having the cause-5 signature (ratio about 1, cosine 0.67), not a re-seat. |
| §2.2 A2 row | c1 margin "0.64 mm, about 10 sd" | 0.64 mm is from the c1 maximum; 10 sd is from the mean (1.01 mm). |
| §3.1 option E premise; §4 "Effect on G6" | "when it re-seats, both metrics read the re-seat as failure"; A gives "the largest reliability gain" | Rests on cause 1 (and cause 3) explaining the turn excesses, which is not established. |

## 3. The options

### 3.0 Numbers recomputed from PR2 final counts (`fill_brief.py`, 2026-12-20T16:26:07Z; `INFERENCE`)

These replace, for the decision, the numbers below that were computed from the interim 4 of 6 tours and 3/150 operations (the text below is unchanged). Independent tours and operations at one rate are an `ASSUMPTION`.

- Per-tour pass rate 7/10 = 70.0 %: P(10 of 10) = 0.03, P(30 of 30) = 2.3 × 10^-5, P(at least 16 of 20) = 0.24 (interim 4/6: 0.02, 5 × 10^-6, 0.15).
- From the per-operation rates over m = 28.3 ops per tour (mean planned ops + t0): any failure 1.51 % gives a tour pass probability 65.0 %, P(10 of 10) = 0.01, P(30 of 30) = 2.5 × 10^-6, P(at least 16 of 20) = 0.12; tour-ending only 0.38 % gives 89.9 %, P(10 of 10) = 0.34, P(30 of 30) = 0.04, P(at least 16 of 20) = 0.95 (interim: 0.568 / 0.83 per tour; 0.03 / 0.75 for 16 of 20).
- Option B (c1 only): tours 5/5 passed (P(10 of 10) at that rate 1.00; 5 tours cannot predict 10 of 10); per op 0/141, two-sided 95 % upper 2.6 % (one-sided 2.1 %); over 28.2 ops a tour passes 100.0 % at the point rate and 47.8 % at the two-sided upper bound; P(10 of 10) 1.00 at the point rate, 6.2 × 10^-4 at the upper bound. (Interim c1: 0/81, upper 4.5 %, 28 % per 28-op tour.)
- Straddle, for comparison: tours 2/5 passed (P(10 of 10) at that rate 1.0 × 10^-4; 5 tours cannot predict 10 of 10); per op 4/124, two-sided 95 % upper 8.1 % (one-sided 7.2 %); over 28.4 ops a tour passes 39.4 % at the point rate and 9.2 % at the two-sided upper bound; P(10 of 10) 9.0 × 10^-5 at the point rate, 4.4 × 10^-11 at the upper bound.
- G6 projections (S = (1 − p)^n): any failure 1.51 % gives a 10-move scramble (49.7 ops) 47.0 % [14.4 %, 81.4 %] and a full solve (98.4 ops) 22.4 % [2.2 %, 66.6 %]; tour-ending only 0.38 %: 82.9 % and 68.9 %. 80 % full-solve success needs p ≤ 0.227 %: the final rate is 6.7× too high (interval 1.8-16.9×). (Interim: 36.6 % / 13.7 %, 51.8 % tour-ending only, 8.8×.)
- `option_numbers.py` S6 normal-tail sketch, recomputed on the t10 tables (PR2 trials s28151-s28160, plus D10): c1 core rotation (PR2 + D10, n 45) P(10 of 10) = 0.75, P(30 of 30) = 0.43; straddle P(10 of 10) = 0.08; c1 drift P(10 of 10) = 1.00; A2 per-closure tail c1 8.11e-24, straddle 0.00721 (OPTION_DESIGNS at 6 of 10: 0.60, 0.21, 0.10).

Shared facts used below (`FACT` unless marked):
- PR2 tour wall time: 2.4-3.1 h per full tour (D10 measured 2.53 / 2.59 h; `docs/G4_SCORED_RUN_READINESS.md` on
  `g4-postpilot-prep`); a 10-tour pilot about 25-30 h (D51 §6).
- After a passing pilot, the freeze and scored run need about 69-89 h of machine time (3 h compile + 3 h provenance +
  3 h+ freeze tests + 55-74 h for the 30 scored tours + 5-6 h re-runs), plus D-3 fault smoke tours (5-8 h)
  (readiness doc, "Machine time and disk"). D45 stage 0 (P-201 (2)) is about 5.5-6 h quiet, 13-14 h loaded.
- The scored run passes only if **every one of its 30 trials passes** (rev-3 candidate §9, "PASS: every scored trial
  passes (zero tolerance)"). `INFERENCE` (independent tours, one rate): P(30 of 30) = p^30, which is 0.51 at a
  per-tour pass rate p = 0.978, 0.22 at 0.95, 0.04 at 0.90, 5 × 10⁻⁶ at PR2's interim 4/6.
- Calendar for the last fix cycle (`FACT`, decision log): D10 recorded as negative 2026-12-12 (P-193), PR2 launched
  2026-12-18 ~21:00 UTC. Development time for a controller fix is otherwise not measured (`ASSUMPTION`: of the same
  order).
- P-199 (2): any change under the frozen controller paths voids PR2 as the pilot of record. P-204 (1): whether freeze
  options E4A/E7A join the freeze set is decided together with this scope decision.

### Option A: fix, then a new pre-registered pilot under an amended P-193 (e) / P-199 (2)

- **What it is.** Address cause 1, and cause 2 if kept in scope, with the fix families of D51 §5: square the cube in
  A's grip before each turn or receive; compensate B's roll target at receives; and/or a planner cost that avoids
  handing a pad-normal error onto the turned face's axis (or exclude the worst edges, as edges 5 and 6 were,
  P-183 D1 / P-184 (1)). A per-hold A2 band (cause 2) is a threshold change: derived from development data only,
  it is post hoc for PR2 and must be stated as such. Added after the review: squaring the cube addresses cause 1 but,
  on X1-X3, probably not cause 5 (the ±y half-turn rotation), which needs a planner cost or exclusion for those edges
  or a changed grasp or roll there; X4 tells which is needed before any fix is built.
- **What it needs.**
  - Code: controller and/or planner changes under FROZEN_PATHS (P-199 (2): PR2 stops being the pilot of record);
    development runs on development seeds only (as P-193 (c) did for the carry fixes), with a regression showing the
    clean path is otherwise unchanged where possible.
  - Decision log: amend P-193 (e) (2-round cap) and P-199 (2) (no third round); a fresh, disjoint seed range
    committed before compile (P-193 (b); P-196 audited 28151-28199 as unused, PR2 compiled 28151-28162:
    `INFERENCE` that 28163-28199 remain usable, to be re-audited); a pass rule fixed before launch (as P-200);
    disclosure that PR2's interim results were seen (P-203).
  - Machine time: replays about 5 h (already prepared); development runs not measured (`ASSUMPTION`: at least one
    regression tour plus targeted turn replays, several hours); new pilot 25-30 h; then the 69-89 h freeze and scored
    path.
- **What it would let the project claim.** If the new pilot and the scored run pass: the G4 gate as pre-registered,
  both holds, with PR2 and D10 disclosed as negative pre-freeze rounds and a third round added after amending the cap.
  **Would not** let the project claim the fix was found without looking at PR2: the fix is designed from PR2's failures.
- **Risk of failing again** (`INFERENCE`). Core-rotation margins are thin in both holds (D51 §3). Unless the fix
  raises per-tour reliability a lot, an all-pass pilot is unlikely: at PR2's interim 4/6 per-tour rate, P(10 of 10)
  ≈ 2 %; passing 10 of 10 with 80 % probability needs p ≥ 0.978 (D51 §6). The scored run then needs 30 of 30.
- **Effect on G5/G6** (`INFERENCE`). The largest gain for G6: in PR2 the turn excesses decide most of the gap
  between about 14 % (all failures, 2.0 %/op) and about 52 % (tour-ending failures only, 0.67 %/op) projected
  full-solve success (G6 note §4.1-4.2). G6 and G5 merges wait for the G4 freeze (P-201 (3)), so they slip by the
  development time + about 25-30 h + the freeze path.

### Option B: narrow G4 to c1 holds

- **What it is.** Scored tours (and the pilot) use c1 receives only.
- **What it needs.**
  - Code: `FACT` (`g4-freeze-prep`): the hold of a scored trial follows its seed parity, rule R4 in
    `scored_list.py` (P-187 #12 a: even c1, odd straddle), and `run.py` checks hold balance. Both are frozen scoring
    or runner files, not controller paths; the D-3 fault smoke tours already use c1 only (P-188 D-3 a).
  - Decision log: amend P-183 D9 ("both holds, balanced") and D2 (10 per hold); amend P-193 (e) for a pilot round
    (a c1-only pilot is still a new round, D51 §6 (b)); seeds and pass rule as in A.
  - Machine time: a 10-tour pilot 25-30 h, then the 69-89 h path. No controller development if B is taken alone.
- **What it would let the project claim.** G4 for one-layer grips only; straddle documented as a limitation with D51's
  evidence. **Would not** remove causes 1 and 5 (core rotation): c1 turns reach 76-91 % of the core-rotation limit,
  and the high-rotation move types occur in both holds.
- **Risk of failing again** (`INFERENCE`). Removes the A2 straddle issue (c1 margin 1.01 mm from the c1 mean, about
  10 sd; 0.64 mm from the c1 maximum; corrected after review F10, which also notes two development c1 closures over
  the band, 56.73 and 56.69 mm, before the pad-axis fix) and the higher straddle drift. PR2 c1: 0 failures in 81
  operations, 3 of 3 tours. That bounds the c1 per-op rate only below 4.5 % (two-sided 95 % Clopper-Pearson upper;
  the one-sided bound is 3.6 %; G6 note §2.3); at that bound a 28-op tour passes 28 % of the time, at 0 % always.
  D10 c1 had 4 of 64 (before the carry and A7d fixes). Six c1 tours cannot predict 10 of 10 or 30 of 30.
- **Effect on G5/G6** (`INFERENCE`). G6 draws the hold by seed parity (draft v1); to rest on a c1-only G4 it would
  also need c1-only solves (a G6 pre-registration change). Timing as A without development time.

### Option C: a statistical pass bar fixed in advance, interim viewing disclosed

- **What it is.** Replace "every tour passes" by a pass rate with a confidence bound, for the next pilot and/or the
  scored run, fixed before any new data are seen. Example (D51 §6): 16 of 20 gives a 95 % lower bound of about 0.56
  (two-sided Clopper-Pearson; the one-sided 95 % bound is 0.60).
- **What it needs.**
  - Code: verdict rule changes in `verdict.py` / criteria aggregation (frozen scoring files; a freeze-time edit).
  - Decision log: a new row with the bar, N and the interval method; amend P-200 (1) for the next pilot and the
    rev-3 "PASS: every scored trial passes" rule; amend P-193 (e) if another pilot is run; state that PR2's interim
    results were seen at 6 of 10 (P-203) when the bar was chosen. PR2 itself cannot be re-judged under the new bar
    (`INFERENCE`: that would be post hoc; P-193 (a) did not re-judge D10 either).
  - Machine time: proportional to N (2.4-3.1 h per tour: 20 tours ≈ 48-62 h).
- **What it would let the project claim.** "G4 tours pass at rate x (95 % CI ...)", not "every tour passes". G4's gate
  text asks for "independent multi-move autonomous demonstrations with reproducible state traces"; whether a rate
  meets it is a reading for you to record.
- **Risk of failing again** (`INFERENCE`, binomial, independent tours). P(at least 16 of 20) is 0.15 at p = 0.667
  (PR2 interim), 0.03 at p = 0.568 (2.0 %/op over 28 ops), 0.75 at p = 0.83 (tour-ending failures only). A bar is
  only meaningful if fixed now, before tours 7-10 are read or before a new run, and the choice of bar is itself
  influenced by having seen 6 of 10.
- **Effect on G5/G6** (`INFERENCE`). Does not change executor reliability; G6 projections stay at about 14 % full
  solve / 37 % 10-move. G6's 80 % target would still need an 8.8× lower per-op rate (G6 note §0).

### Option D: stop G4 and record PR2 as a negative result

- **What it is.** Record PR2 (and D10) as negative pre-freeze results with D51's analysis, as P-193 (a) did for D10.
  No freeze, no scored run.
- **What it needs.**
  - Code: none.
  - Decision log: a row recording the result, that G4 is not signed off, and what happens to the branches waiting for
    the freeze (P-201 (3) order, the patch series of P-202 (2) / P-204, D-3 and D45 stage 0 approvals).
  - Machine time: none beyond optional replays (about 5 h) to document the mechanism.
- **What it would let the project claim.** A documented feasibility limit: physically simulated multi-move bimanual
  tours run end to end (7 of 10 PR2 tours passed every check), with named failure mechanisms and margins.
  **Would not** let the project claim the G4 gate, or a G6 result on a validated G4 executor.
- **Risk.** None of failing again; the risk is to scope (no G4 sign-off).
- **Effect on G5/G6** (`INFERENCE`). CLAUDE.md and the validation plan allow no phase advancement without a signed-off
  gate, so G6 (which executes through the G4 executor) is blocked unless you record a scope change. G5's offline
  perception work (D47) does not need G4 records; G5's items on injected manipulation failures would. The G5/G6
  merge order (P-201 (3), "after the G4 freeze") needs a new decision.

### Option E: a revised metric or limit, in a new pre-registration (D51 §5, cause 3)

- **What it is.** Measure non-target drift relative to the A-held layers instead of the core, and/or re-base the
  core-rotation limit for tours, with a rationale that does not depend on PR2.
- **What it needs.**
  - Evidence first: replay Q1 P1b (did the held layers move, or only the core?). Without an independent rationale this
    is post hoc (D51 §1, "Changing either limit or definition now would be post hoc").
  - Code: criteria and turn-audit changes (frozen scoring paths); the records store no per-cubie orientations
    (D51 §1), so a layer-relative drift needs a new recorded field (a controller-path change, `INFERENCE`).
  - Decision log: a new pre-registration section with the rationale; amend P-193 (e) for a pilot; disclose P-203.
  - Machine time: a pilot (25-30 h) and the 69-89 h path.
- **What it would let the project claim.** G4 under a changed metric, with the change and its timing disclosed.
  **Would not** let the project claim PR2 passed under it (post hoc).
- **Risk** (`INFERENCE`). Would remove only failures that are measurement artefacts. The A2 stop (cause 2) and real
  layer rotations remain. Reviewers may read it as moving the goalposts unless the rationale is independent.
- **Effect on G5/G6.** As A or C, depending on what is combined with it.

### Summary table (`INFERENCE`; details above)

| Option | Code under frozen paths | Decision-log changes | Machine time to a G4 verdict | Claim if it works | Risk it fails again |
|---|---|---|---|---|---|
| A fix + pilot | controller/planner | P-193 (e), P-199 (2), seeds, pass rule | dev (not measured) + 25-30 h + 69-89 h | G4 as registered, both holds | high unless per-tour p ≥ ~0.98 |
| B c1 only | scoring/runner only (R4 in `scored_list.py`, `run.py` hold balance) | P-183 D2/D9, P-193 (e), seeds, pass rule | 25-30 h + 69-89 h | G4 for c1 only | unknown (6 c1 tours); causes 1 and 5 remain |
| C statistical bar | verdict/scoring | new bar row, P-200-type rule, rev-3 PASS rule, P-193 (e) if a pilot | ∝ N (20 tours ≈ 48-62 h) | a rate with a CI | depends on bar; 0.15 for 16/20 at PR2 interim |
| D stop | none | negative-result row; G5/G6 path | 0 (replays optional, ~5 h) | feasibility limit only | n/a (scope risk) |
| E revised metric | criteria, maybe a new record field | new prereg section, P-193 (e) | pilot + 69-89 h | G4 under the changed metric | removes artefacts only |

## 4. Decisions you will be asked for (once the recommendation is written)

1. Which option (or combination).
2. If A, B, C or E: the amended round limit (P-193 (e), P-199 (2)), the seed range, the pass rule, and whether the
   replays run first.
3. E4A / E7A (P-204 (1)).
4. If D: what happens to the waiting branches and approvals (P-201, P-202 (2), P-204), and the G5/G6 path.

The reason-mapping patches (P-202 (2), P-204 (2)-(3)) change only reported failure reasons and apply only at a freeze;
they do not affect this choice.

## 5. Assistant recommendation (to be written after tours 7-10 and replays)

*(Intentionally empty.)*
