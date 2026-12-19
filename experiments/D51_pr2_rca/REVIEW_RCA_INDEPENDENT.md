# Independent review of the D51 PR2 root-cause analysis

Status: UNSCORED review, 2026-12-19. Reviewed: branch `g4-pr2-rca` at `9ebb7fb`: `README.md`, the analysis scripts,
`check_predictions.py`, `replay_pr2.py` / `analyse_replay.py` (docstrings and checks), the tables, and
`docs/G4_SCOPE_DECISION_BRIEF_DRAFT.md`. Context read: decision-log rows P-169, P-195 and others on `main`.

What I did not do:
- I ran no MuJoCo simulation, replay, compile or rendering, and installed nothing.
- I edited no frozen file, wrote nothing under `pilot_r2/`, and did not read tours 7-10 or `pilot_r2/logs/`.
- The only PR2 records I read were `s28151`-`s28156` `.json`, plus the signals files that the D51 scripts open for
  those six trials. Their SHA-256 hashes are the same before and after.
- I wrote this file only.

Labels: `FACT` (I computed or read it), `INFERENCE`, `ASSUMPTION`, `PROPOSAL`. Every statistic below is
exploratory and post hoc, the same as the RCA's.

## 0. Reproduction (`FACT`)

- `run_offline.sh --out-name D51_pr2_rca_reviewrepro` (six trials, 24 s, 39 MB peak) reproduces all of the committed
  tables. They match **byte for byte except for line endings**: Python's csv module writes CRLF and git stores LF.
  `results/summary.json` is byte-identical. The copy folder was deleted and not committed.
- I recomputed these README figures and they hold:
  - corr(z0, dz) = -0.627; corr(|dz|, drift) = 0.747; corr(y0, dy) at +x = -0.885 (n = 17);
  - closure statistics by hold, and the 0.56 mm shift;
  - the t18 edge's 13 core rotations;
  - Fisher p = 0.20 and the Clopper-Pearson interval 0.223-0.957 for 4/6;
  - 0.8^0.1 = 0.978, (2/3)^10 = 0.017, and the p^30 values;
  - for 16/20: two-sided lower bound 0.563 (the one-sided 95 % bound is 0.599);
  - P(at least 16 of 20) = 0.152 / 0.027 / 0.756;
  - 0.98^98 = 0.138, (149/150)^98 = 0.519, 8.8×;
  - 0/81 gives a two-sided upper bound of 4.45 % (the one-sided bound is 3.63 %).

## 1. Verdicts per cause

| Rank | Cause (as stated by D51) | Verdict | One-line reason |
|---|---|---|---|
| 1 | Inherited offsets about pad normals, re-seated during turns, drive the core-rotation excess | **PLAUSIBLE as a contributor; WEAK as the stated driver** | Rotations do point back toward A's lattice (27 of 28 large turns). But the cited correlations are mostly a statistical artefact (F1). A pure re-seat cannot exceed 2° in either failure (F2). The offset size does not predict core rotation within half turns (F3). |
| 2 | B roll mismatch plus the stiff straddle clamp widen B's closure; the A2 band was never calibrated for straddle | **SUPPORTED** (hold shift; band calibration); **PLAUSIBLE** (mechanism) | The 0.56 mm shift is robust and reproduces in independent development data. At k7 the roll mismatch was ordinary; the tail was the inherited cube-in-A offset (F5). |
| 3 | Limits set outside the tour regime; drift is measured relative to the core | **PLAUSIBLE** | Drift ≈ 0.63·\|dz\| + 0.2° (r = 0.75), so drift mostly re-measures core motion. The pre-turn offset correlates with the cubie-lattice residual (r = 0.51), so part of the "offset" may be play between core and cubies (F12). Q1 P1b is needed. |
| 4 | Turn torque on the t18 edge | **WEAK** | Over all 56 turns, corr(FT τz, core rotation) = -0.08. Within the edge it is 0.55 (n = 13), with a narrow range of 0.44-0.60 N·m. Torque may be a consequence of the core moving, not its cause. |
| (new) | A move-class-specific rotation about A's pad normal in ±y half turns, largely independent of the inherited offset | **PLAUSIBLE** (exploratory, not ranked by D51) | Move class explains R² = 0.31 of core rotation, against 0.007 for \|z0\|. On t18's edge, cores starting near y0 ≈ 0 moved about -1.3° away from the lattice (F3). |

The rival "this week's fixes caused it" is **not supported**: I agree with D51 §4.
- PR2 and D10 core rotation differ by 0.145° (permutation p = 0.33).
- D10, which ran before the fixes, has the same patterns, including the c1 1.82° turn.
- The roughly -6.5° B roll about the face axis at +y turn approaches is present in D10 as well.

Simulation numerical sensitivity can be neither supported nor excluded from the records. V1 (bit-identical replay)
tests determinism, not sensitivity; see check X6.

## 2. Findings

Severity: HIGH means it changes what the RCA or the brief may claim. MEDIUM means it weakens a claim or a test.
LOW means wording or presentation.

### F1 (HIGH): the correlations cited for cause 1 are what a model with no re-seat would give

`FACT` (my `rev1.py`, run on the reproduced `turn_pose.csv`):
- For any x0 and x1, corr(x0, x1 - x0) is negative unless x1 tracks x0 exactly. If x1 were independent of x0, the
  expected value is -sd0/√(sd0² + sd1²).
- Here that independence null is **-0.78**: 20 000 permutations of z1 give a median of -0.777, 5-95 % [-0.83, -0.72].
- The observed -0.63 is **less** negative than this null. In fact corr(z0, z1) = +0.92, and the slope of z1 on z0
  is 0.75: offsets mostly **persist** through a turn, shrinking by about 25 % on average.
- At +x: observed corr(y0, dy) = -0.885, against an independence null of -0.82.
- corr(|dz|, drift) = 0.75 is close to a definition. Drift is measured in the core's frame, so a core rotation of dz
  about the face axis is itself drift. The README says as much in §1.

`INFERENCE`: these three numbers are not evidence for re-seating. They would appear under almost any model except
exact persistence. The README rates cause 1 "moderate-strong" on these correlations, and the brief (page 1 and §2)
calls them "fairly strong correlations". Both ratings should be withdrawn.

What would support cause 1:
- the direction of rotation: 27 of 28 turns with core rotation ≥ 0.8° and |r0| ≥ 0.3° rotate with a positive
  cosine against -r0 (0.46-0.92);
- the within-class dependence in F3.

### F2 (HIGH): a re-seat of the inherited offset cannot by itself exceed 2°, and t18 did not end square

`FACT`, using the README's own vectors and my `rev4.py`:
- Pre-turn misalignment of the core in A's frame: |r0| = **1.58°** for t18 and **1.41°** for s28153 t2. Both are
  below the 2.0° limit.
- t18 went from [-0.07, -0.29, +1.55]° to [-0.06, -1.53, -0.26]°. In norm that is **1.58° → 1.55°**: the core
  rotated 2.19° and ended as far from square as it started.
  - The face-axis component did re-seat.
  - The pad-normal component moved 1.24° **away** from the lattice.
- t2: |r0| went 1.41° → 1.17°. The pad-normal component overshot, from -1.35° to +0.71°.

`INFERENCE`: in both failures the excess beyond 2° needs at least 0.6° of rotation **beyond** squaring, and cause 1
does not explain it.

The brief's page 1 says "the cube's core snaps back towards square. The check sees that snap as too much core
rotation". **That is contradicted for t18 and incomplete for t2.**

The README's "B's turn re-seated the core about the face axis, by roughly the inherited offset" is true only for the
z component.

### F3 (HIGH/MEDIUM): move class, not offset size, explains most of the core-rotation variance

`FACT` (`rev1.py`, `rev2.py`, `rev3.py`; 56 turns, PR2 + D10):
- **Mean core rotation by quarter type:** single quarter turns 0.49°, half turns 1.07°, prime turns 1.02°.
- **Variance explained (R²):**
  - core rotation ~ |z0|: 0.007 (corr 0.08);
  - ~ side × quarter class: 0.31;
  - ~ class + |r0|: 0.43 (coefficient 0.49° per degree of offset).
- **Within +x R' turns (n = 11):** corr(core rotation, |y0|) = **0.96**. This strongly supports an offset effect in
  t2's class. One caveat: all large y0 values there are negative, so the data cannot separate "re-seat toward 0"
  from "drag to a fixed +y stop".
- **Within half turns (n = 24):** corr(core rotation, |r0|) = **0.10**. No support in t18's class.
- **On t18's edge (13 runs):**
  - The two largest |z0| values (-1.76° and -1.70°) gave the smallest rotations (0.44° and 0.57°): z hardly moved.
  - Runs starting near y0 ≈ 0 moved about -1.3° about A's pad normal, away from the lattice:
    0.07 → -1.32 (s28154 t6, c1), -0.06 → -1.33 (s28155 t8), -0.29 → -1.53 (t18), +0.46 → -0.97 (s28146 t16).

`INFERENCE`: t18 is roughly the vector sum of two rotations:
- a face-axis re-seat of the inherited +1.55° (cause 1), alone about 1.8°;
- a pad-normal rotation of about 1.2-1.3° that recurs on this edge whatever the offset (an unranked candidate).

Neither alone exceeds 2° (√(1.81² + 1.24²) = 2.19°). So for t18, "cause 1 drives it" and "plan/edge geometry
drives it" are about equally consistent with the records. For t2, cause 1 is the better-supported explanation.

### F4 (MEDIUM): move mix confounds the "PR2 is 2.7× G2" and "PR2 above D10" comparisons

`FACT`:
- PR2 has 18 of 32 turns in the two high-rotation classes (+x R' 9, +y half turn 9).
- D10 has 6 of 24 (2 and 4). G2's moves are all at +x from a fresh grasp.

`INFERENCE`: the 2.7× ratio and PR2's higher mean are partly a sequence-mix effect of the seed draws. P-195 says P1
changed no chosen plan. These ratios should not be used as evidence that inherited offsets have grown.

### F5 (MEDIUM): at k7 the B-versus-A mismatch was ordinary; the tail was the cube-in-A offset

`FACT` (`receive_pose_decomp.csv`, 36 straddle closures):

| Component at k7 | Value | Straddle mean ± sd | z-score | Rank |
|---|---|---|---|---|
| B-versus-A mismatch about B's approach axis | +1.80° | +1.52 ± 0.38° | +0.74 | below the maximum of 1.88° |
| Cube-in-A component | -1.60° | -0.20 ± 0.55° | -2.55 | minimum of the 36 |

- "Two tails adding in the same direction" (README §2) is therefore overstated. One component was a tail; the other
  was typical.
- The decomposition 3.40 ≈ 1.60 + 1.80 needs A's approach axis to map onto minus B's approach axis. The README writes
  "-1.60° ... +1.80°" without saying this.
- As a general additive model it does not hold well across the straddle rows: the regression of (resB_z - misBA_z)
  on resA_z has slope -0.41 and r = -0.38.
- The straddle intercept at zero misalignment (55.40 mm, against 55.04 mm for c1) is a **0.36 mm hold offset that
  roll mismatch does not explain**: contact geometry or clamp.
- Without the two k7 rows the straddle correlation is still 0.74 (slope 0.18), so T2's premise does not rest on k7.

`INFERENCE`:
- Causes 1 and 2 are not independent. The A2 stop was mostly an inherited 1.6° cube offset (cause-1 class) on top of
  a straddle baseline the band never covered.
- The fix family "per-hold A2 band" would also hide a 1.6° inherited offset.
- The brief's "an over-strict width check" frames as a threshold problem what was also the most misaligned cube of
  36.

### F6 (MEDIUM): T1-T4 are fixed, but only T4 has real power against the rivals

`FACT`:
- **History:** T1-T4 appear in README §7 at `515dda3` (2026-12-19 21:58Z). `git diff 515dda3 9ebb7fb` leaves the
  table unchanged; the later commits only added cross-references. `check_predictions.py` (`a1973d4`, 22:58Z) copies
  the same thresholds. Its row selection and its "new tours only" `ASSUMPTION` are declared in the code. It refuses to
  overwrite, refuses any output under `pilot_r2/`, and refuses badly formed lists.
- **T3:** under the "z1 independent of z0" null, P(corr(z0, dz) < -0.3) = 1.000 and P(corr(y0, dy) < -0.5) = 1.000
  (permutation). T3 fails only if offsets persist almost exactly. It cannot tell re-seating apart from random
  post-turn offsets.
- **T1:** it re-tests a shift already established as `FACT` (0.56 mm; development data 0.45 mm). It says nothing
  about which mechanism causes the shift.
- **T2:** the slope range 0.1-0.35 mm/° includes c1's slope (0.10), so T2 cannot test the "doubled slope under
  straddle" claim.
- **T4** has teeth. Of the 22 turns with core rotation > 1°, 17 had an offset along the rotation axis below 1°.
  It is partly constrained by construction, though: |r0·a| ≥ core_rot - |r1·a|, and |r1·a| has p95 1.10°.
  For a > 2° failure, T4 fails only if the core ends more than about 1° past the lattice. In t18 it ended 1.08° past
  (|r0·a| = 1.114 against the 1.0 threshold): a near miss on the existing data.
- No prediction tests cause 1's central claim: that offset size drives core rotation **within** a move class.

### F7 (MEDIUM): "fixed before tours 7-10 can be read" rests on procedure, not on the records being absent

`FACT`:
- s28156's record has an mtime of 2026-12-19 14:24 -0500 (19:24Z).
- PR2 tours took 1-10 h of wall time (record mtimes of s28151-s28156).
- Tour 7 (s28157) may therefore have finished before 21:58Z (T1-T4) or 22:58Z (`check_predictions.py`). I did not
  check, because doing so would mean touching a tour-7 file.
- What protects the predictions: they were not read; `run_offline.sh` refuses the new trials while `PILOT_DONE` is
  absent; and the prediction table has not changed since. That is a credible safeguard, but the brief should not
  imply the records did not yet exist.

`PROPOSAL`: after `PILOT_DONE`, record s28157.json's mtime against 21:58Z in the disclosure.

### F8 (MEDIUM): the straddle A2 exceedance rate is probably understated

The README estimates about 0.5 % per closure and about 5 % per "ten-receive straddle tour", from a normal tail
fitted to 35 first closures.

`FACT`:
- The empirical rate is 1 of 35 = 2.9 % (Clopper-Pearson 95 % 0.07-14.9 %). That is about 16 % per tour at 6
  closures, with a very wide interval.
- PR2 + D10 straddle tours had 3-10 first B closures; only s28151 had 10.
- The width depends linearly on a misalignment whose tail is driven by inherited offsets (F5), so a normal tail is
  not a safe model.

`INFERENCE`: report the empirical rate with its interval next to the normal-model figure.

### F9 (LOW/MEDIUM): no replay outcome, as stated in advance, can refute cause 1

`FACT` (`analyse_replay.py` checks):
- **P1a** (drag during the roll, or not) and **P1b** (layer static, or A's grip slipped) are worth running. But each
  of their outcomes is compatible with cause 1. They tell timing and metric artefact (cause 3) apart from grip slip;
  they do not test whether the offset drives the excess.
- **P2c** ("the retry has the same misalignment within 0.3°") is already known from the records: 3.40° against 3.39°
  at H1 end.
- **P2b** (rigid against twist) does discriminate. But the README does not say which outcome its own mechanism
  predicts. "A misaligned cube can only align by rotating as a whole" predicts **rigid**.

`PROPOSAL`: before running, state that Q2 "twist" refutes the stated straddle mechanism. Add the counterfactual
variants X4-X6.

### F10 (LOW): wording in the brief that goes beyond the RCA

- **Page 1**, "snaps back towards square": contradicted by F2.
- **Page 1 and §2**, "fairly strong correlations" and "moderate to strong": see F1.
- **Page 1**, "Most of that gap comes from the turn excesses (cause 1)": the G6 note's gap comes from turn excesses.
  That cause 1 explains them is not established (F3).
- **Page 1, cause 2 heading**, "An over-strict width check": evaluative, and it hides the 1.6° inherited offset (F5).
  Suggested: "A width band never calibrated for two-layer grips, plus an unusually misaligned cube".
- **Option B**, "c1 margin 0.64 mm, more than 6 sd": this mixes the c1 maximum (55.54 mm) with the sd. From the mean
  the margin is 1.01 mm, about 10 sd.
  - The development history includes two c1 closures over the band: 56.73 and 56.69 mm (`tour_dev2` 29878, 29899).
    These were runs before the pad-axis fix, with the handoff-8 slip (D26 README).
  - They are in D51's development statistics (c1 sd 0.21 mm, max 56.73) but are not mentioned. Excluding or
    footnoting them would be more transparent.
- **Option B / §2:** "removes the elevated straddle drift" is fair. The drift hold effect survives clustering: an
  exact tour-level permutation, 6 straddle against 6 c1 tours (PR2 + D10), gives p = 0.024. Core rotation by hold at
  tour level gives p = 0.53.
- **Option C, "16 of 20 gives a 95 % lower bound of about 0.56":** this is the two-sided Clopper-Pearson bound. Name
  the method; the one-sided bound is 0.60.
- **Option B, "below 4.5 % (95 % upper)":** this is the two-sided Clopper-Pearson bound; the one-sided bound is
  3.6 %.
- All other numbers in the options text match the RCA or recompute correctly (§0).

### F11 (LOW): an unexplained systematic B roll at +y approaches

`FACT`: at the TA end of every +y turn (PR2 and D10), B is rolled -6.1° to -6.9° about the face axis relative to the
core lattice. It is about +1° to +2.4° at -y and +x. It persists to the TURN end (rB about -6°).

`INFERENCE`: this is probably a planned pre-roll or overshoot (the rollback afterwards brings the turn error back to
0.1°). Because it is constant, it cannot explain variation between turns. It is worth confirming in the code that it
is intended, since it is about the axis of the observed z re-seat.

### F12 (LOW): part of the "inherited offset" may be play between core and cubies

`FACT`: |r0| correlates with the stage cubie-lattice residual `pre_residual_deg` (r = 0.51, n = 56). Core rotation
does not (r = 0.02). `closure_pose.py`'s docstring notes that the core frame carries the centre caps and that outer
cubies may sit up to the lattice residual away from it.

`INFERENCE`: the offset is partly the core's position within the cubie assembly, not only the whole cube's
orientation in A's grip. This supports cause 3's reading and makes Q1 P1b the key replay check.

## 3. Proposed extra checks (`PROPOSAL`; none run except where marked)

Abbreviations in the table:
- H1 = cause 1 (inherited offsets re-seated).
- Hmc = move-class rotation about A's pad normal (geometry).
- H3 = core-versus-cubie play or metric artefact.
- Hns = numerical sensitivity.

| # | Check (cost) | Under H1 | Under the rival |
|---|---|---|---|
| X1 | Records only, tours 7-10 with the same tables: regress core rotation on class dummies + \|r0\|; separately, corr(core rotation, \|r0\|) within half turns. Seconds. | \|r0\| coefficient ≥ 0.3° per degree, and within-half-turn corr ≥ 0.3 | Hmc: coefficient about 0 and corr about 0 in half turns (as now: 0.10) |
| X2 | Records only: persistence slope of z1 on z0 and sd(z1)/sd(z0), replacing T3. Seconds. | slope ≤ 0.8 and the sd ratio < 1 (now 0.75 and 0.81) | Exact persistence: slope ≈ 1. No relation: slope ≈ 0 with an sd ratio near 1. |
| X3 | Records only: for every turn > 1.5°, \|rA\| before and after, and the cosine of the rotation axis against -r0 (computed here on six + six tours: cos 0.46-0.92). Seconds. | \|rA1\| ≤ 0.5·\|rA0\| and cos ≥ 0.8 | Hmc: cos about 0.5 and \|rA1\| ≈ \|rA0\| (as t18 now) |
| X4 | Replay variant Q1-sq from a state snapshot at TA_t18, with the core squared in A's grip. This is a diagnostic-only state edit, outside any evaluation; disclose it under CLAUDE.md. About 15 min of sim from the snapshot, if the replay can save one. | core rotation ≤ 0.5° | Hmc: about 1.2-1.4°, mostly about A's pad normal |
| X5 | Replay variant Q1-mir: as X4, with z0 mirrored to -1.55°. | dz ≈ +1.5° (a symmetric re-seat) | One-sided drag to a stop (as s28156 t14 with z0 = -1.70°, dz = -0.01°): dz ≈ 0 |
| X6 | Perturbation replays: three runs from the TA_t18 snapshot with a 1e-9 m perturbation of the cube position (or doubled solver iterations). | spread < 0.1° | Hns: spread > 0.3°; then the 2.19° is not a stable mechanistic quantity |
| X7 | Replay variant Q2-sq: square the cube in A's grip before H1_7 (diagnostic only). | Under H1 with cause 2 (F5): A2 ≈ 55.40 + 0.21 × 1.8 ≈ 55.78 mm, a pass | Hold geometry alone: still ≥ 56.18 mm |
| X8 | State P2b's direction now: "twist" refutes cause 2's stated mechanism. Free. | (cause 2 as stated) rigid | inter-layer twist |
| X9 | After `PILOT_DONE`: record s28157.json's mtime against 21:58Z (F7). Free. | | |

X1-X3 can be added now as extra predictions, still before tours 7-10 are read, if the user agrees. This should be
labelled as added after T1-T4.

## 4. Statistical honesty: what may be said

- **c1 3/3 against straddle 1/3.** Only "no tour-level evidence either way" may be said: Fisher one-sided p = 0.20,
  and the pass-rate interval 0.22-0.96. Both the README and the brief say this correctly.
- **Supported, exploratory:**
  - straddle closures sit about 0.56 mm higher: robust, and seen in independent development data;
  - straddle drift is higher: it survives tour-level clustering, p = 0.024.
- **Not supported:**
  - a hold effect on core rotation (tour level p = 0.53);
  - any claim that rests on corr(z0, dz) or corr(y0, dy) (F1).
- **Projections:** P(10/10) and P(30/30) assume independent tours with one pass rate. They are arithmetic, not
  forecasts. The brief labels them `INFERENCE`.
