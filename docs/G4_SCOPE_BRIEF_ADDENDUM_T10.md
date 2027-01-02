# G4 scope brief, addendum T10: what tours 7-10 of PR2 changed (2026-12-20)

> **Status note (2026-12-22, docs-status-sync):** the scope decision this addendum fed was taken: P-208 (in principle), then P-209 to P-212 (PR2 failed 7/10 (P-207); P-209 raised the pre-freeze round cap to 3 and PR3 (10 fresh tours, c1 one-layer receives only, 10 of 10 to pass) is the final round (P-209 to P-212); the replays are deferred until after PR3.) Kept as written. **Update 2027-01-01:** rounds 3 and 4 passed 10 of 10 (unscored; round 3 only under an exception; P-223, P-287), and G4's rules and robot program are frozen (P-312). The scored run has not been flown; G4 is not passed.

**Status: analysis note for the coordinator and the user. Not a decision, no recommendation.** It sits beside
`docs/G4_SCOPE_DECISION_BRIEF_FILLED.md` (filled 2026-12-20T16:26:07Z by `fill_brief.py`; its page 1 and §2 are still
the 6-of-10 draft text) and `docs/G4_SCOPE_DECISION_BRIEF_DRAFT.md`; neither is edited. Numbers in §1.1a and §3.0 of
the filled brief are the final ones; this note says what they change in the rest of the brief.

Sources (all read only): the D36 final report
`C:\dev\Rubiknetic_wt_g4_pr2_report\experiments\D36_pilot_report\out_pr2_final\pr2_pilot_final.{json,md}`; the
offline RCA tables of all 10 tours `experiments/D51_pr2_rca_t10/tables/` (`turns.csv`, `turn_pose.csv`); the
prediction results `experiments/D51_pr2_rca_t10/results/predictions_T1_T4.json` and `predictions_T5_T7.json`; the
PR2 record `pilot_r2/run/results/PR2/s28157.json` (phase times and `turn_logs.t8` only; reading the records is allowed
since `PILOT_DONE`). The `tours` block of `experiments/D51_pr2_rca_t10/results/summary.json` is stale (hard-coded) and
is not used; tour counts come from the D36 report. No simulation, replay or compile was run for this note. Statistics
were computed with scipy from the committed tables (one script, not committed; every number below can be recomputed
from the two CSV files).

Labels: `FACT` (read in a record, report or committed table; source given), `INFERENCE` (computed or reasoned from
facts), `ASSUMPTION` (taken as given, not checked), `PROPOSAL` (an option or a prepared test; nothing chosen).
**Every hold comparison and every fit below is post hoc** (none was a pre-registered test of PR2).

---

## 1. Tours 7-10 in one table (`FACT`, D36 report sections a, g, h; filled brief §1.1a)

| Tour | Hold | Result | First cause | Ops |
|---|---|---|---|---|
| s28157 | straddle | FAIL | turn t8 (L2, op 15): core rotation 2.263° > 2.0°; drift 0.435° (limit 1.0°) | 26/26, final state correct, 1 missed detection |
| s28158 | c1 | PASS | | 30/30 |
| s28159 | straddle | PASS | | 27/27 |
| s28160 | c1 | PASS | | 28/28 |

Final count: **7 of 10 passed**, 3 failed (s28151, s28153, s28157), verdict FAIL under P-200 (1) (confirmed by the
user). Tours 1-6 are unchanged from the interim read (P-203).

## 2. s28157 t8: the third core-rotation excess

### 2.1 What the record and tables show (`FACT`)

- Turn: L2, a **half turn of the face on the +x side of A's grip** (B turns, A holds), op 15 of 26. Edge
  `COAX-p97:n-x:y+y | COAX-c1:n+x:y+y`: **the same A grasp and B grasp as s28153 t2** (R', the +x prime turn that
  failed at 2.155°) (`turns.csv`).
- Core residual in A's axes (x, y = A's pad normal, z = A's approach / face axis), `turn_pose.csv`:
  before the turn (end of TA_t8) (+0.346, **+1.014**, -0.015)°, |r0| = 1.072°;
  after it (end of TURN_t8) (+0.137, **-1.231**, -0.204)°.
  So the core went from 1.01° on one side of square about A's pad normal to 1.23° on the other side.
- Rotation axis in A's axes (-0.094, -0.992, -0.086): almost pure pad-normal rotation (`turns.csv` `axisA_TA_TURN`).
- T7 descriptors (`predictions_T5_T7.json`): ratio |r1|/|r0| = 1.17, cosine with "back to square" 0.968, rotation
  across "back to square" 0.57°.
- Drift 0.435° (44 % of its limit). Torque was not unusual: wrist F/T τz ranks 54th and tool torque on the layer 58th
  of 80 PR2 + D10 turns (s28151 t18 is still 1st of 80 on both, and on drive impulse).
- Record times (`s28157.json` `phase_end_core_pose`): TP_t8 ends 255.729 s, TA_t8 ends 257.729 s, TURN_t8 ends
  263.538 s.

### 2.2 How it fits causes 1 and 5 (`INFERENCE`; D51 ids: cause 1 = offsets carried through handoffs and re-seated in
the next turn; cause 5 = move type, ±y half turns rotate the core more, independent of the offset)

- **Cause 1 fits.** The pre-turn offset lies along the turn's rotation axis (cosine 0.97), the rotation is about A's
  pad normal (the axis a two-pad grip does not correct), and the core went past square, as in s28153 t2 (same edge;
  t2 went -1.35° → +0.71°). t8 is the second cause-1 excess on this edge. Like t2 and t18, it started below 2°
  (|r0| = 1.07°), so re-seating alone cannot explain an excess: the overshoot is the larger part (1.23° past square).
- **Cause 5 as stated does not fit.** Cause 5 is about ±y half turns and a rotation *across* "back to square"; t8 is
  a +x turn and its across-square part is only 0.57° (T7's 1.0° line applies to ±y half turns only, so T7 is silent
  on t8). T7's rule also does not class t8 as a "pure re-seat" (ratio 1.17 > 0.5): it is an overshooting re-seat.
- **But the move type matters on +x too** (post hoc, small n). Over the 9 +x half turns of PR2 and D10 (t0
  excluded), the change of the pad-normal offset follows dy = -0.55° - 1.53·y0 (r = -0.96); over the 15 +x prime
  turns dy = -0.13° - 1.28·y0 (r = -0.92). Read literally: on +x half turns the core is pushed about 0.5° towards
  -y and overshoots square by about half its offset, more than on +x prime turns. t8 had the largest positive y0 of
  the 9 (+1.01°), where the push and the overshoot add. Fitted on the other 8 turns only, the line predicts
  dy = -1.99° for t8; observed -2.25°. So t8 is not an outlier of its turn type; it is the turn type's worst case for
  this sign of offset. Mean core rotation by type (PR2 + D10): +x half 1.23° (n 9), -y half 1.30° (7), +y half
  0.99° (14), +x prime 0.93° (15), +y quarter 0.39° (16).
- Reading (`INFERENCE`): t8 is a cause-1 excess amplified by a turn-type bias on +x half turns, which is a cause-5-like
  effect *about the pad normal*, not the across-square signature cause 5 was defined by. The fit was made after
  seeing t8 and rests on 9 turns; it is a hypothesis for C5b (§5), not a finding.
- Consequence for fixes (`INFERENCE`, not a recommendation): squaring the cube in A's grip before the turn would, on
  the fitted line, leave about 0.5° (the push) instead of 2.26° for t8; C5b tests exactly that.

### 2.3 T4 held, by 0.037°

- `FACT` (`predictions_T1_T4.json`): T4 ("any new §5.2 core-rotation or drift failure has a pre-turn offset ≥ 1.0°
  along its rotation axis") **HELD** with |r0·a| = **1.037°** for s28157 t8, the only new failure.
- `INFERENCE`: the margin is 0.037°, 3.7 % of the line. An offset 4 % smaller would have falsified the one
  prediction that the review (F6) found to have power. Rounding of the tables (4 decimals) moves the value by less
  than 0.001°, so the result is not a rounding artefact. Other readings of "offset" give the same side of the line,
  equally close: |r0| = 1.072°, the pad-normal part alone |y0| = 1.014°. On the six-tour data t18 was a similar near
  miss (1.114°).
- `INFERENCE`: how much it says. 9 of the 56 PR2 turns (16 %) have an offset ≥ 1.0° along their own rotation axis;
  among the 9 PR2 turns over 1.5°, 5 do. If excesses happened regardless of offset, a new failure would meet T4 with
  probability about 0.16, so a hold is evidence for cause 1, but one event, at the edge of the line.

### 2.4 Record time against the prediction commits (review F7, check X9; `FACT`)

File modification times (UTC, `ls -l` in WSL; `ASSUMPTION`: each record was written once): s28157.json
2026-12-19T22:07:32Z, s28158.json 2026-12-20T01:35:49Z, s28159.json 04:00:03Z, s28160.json 06:18:46Z. T1-T4 were
committed at `515dda3` 2026-12-19T21:58:33Z (s28157 written 9 min later); T5-T7 were stated at `c770783`
2026-12-19T23:42:06Z (after s28157 was written) and their checker and readings at `658833e` 2026-12-20T03:13:11Z
(after s28158). As the brief says, the protection is that the records were not read, not that they did not exist.
This is the X9 disclosure the filled brief (§1.1a, last bullet) leaves to be added by hand.

## 3. Straddle against c1, final counts (`INFERENCE`; exact two-sided 95 % Clopper-Pearson; post hoc)

| | c1 | straddle | Fisher exact, c1 vs straddle |
|---|---|---|---|
| Tours passed | 5/5, [47.8, 100] % | 2/5, 40 % [5.3, 85.3] % | one-sided p = 0.083, two-sided 0.167 |
| Ops with any failure | 0/141, [0, 2.58] % | 4/124, 3.23 % [0.89, 8.05] % | two-sided p = 0.047 (treats ops as independent: they are not, within a tour) |
| Tour-ending ops | 0/141 | 1/124, 0.81 % [0.02, 4.41] % | |
| Turns over the 2.0° limit | 0/30, [0, 11.6] % | 3/26, 11.5 % [2.4, 30.2] % | two-sided p = 0.094 |
| Turns over 1.5° | 2/30 | 7/26 | |
| Largest core rotation | 1.563° (s28160 t8, a +x half turn; 78 % of the limit) | 2.263° | |

- The hold comparison was not a pre-registered test; the hold split was chosen as a reading after the interim
  results (interim: 3/3 vs 1/3, one-sided p = 0.20). The tour-level test, the one that matches the pass rule, is not
  significant at 0.05 in either direction. The op-level p = 0.047 ignores clustering within tours and should not be
  quoted as significant.
- c1 still comes close to the core-rotation limit: its largest PR2 rotation is a +x half turn of the same type as
  t8 (s28160 t8, 1.56°, y0 +0.40°, overshoot to -0.68°), and D10 c1 reached 1.82° on a -y half turn.

## 4. Per-operation rates, final (`FACT` counts from the filled brief §1.1a; `INFERENCE` intervals)

- All 10 tours: any failure **4/265 = 1.51 %** [0.41, 3.82] %; tour-ending only 1/265 = 0.38 % [0.01, 2.08] %
  (interim at 6 of 10: 3/150 = 2.0 %, 1/150).
- Of the 4: 1 tour-ending (s28153 k7 A2/I1), 3 §5.2 limit excesses on turns that completed (s28151 t18, s28153 t2,
  s28157 t8), 0 handoff retries.
- Per kind: A→B handoff 1/75 [0.0, 7.2] %; B→A handoff 0/74 [0.0, 4.9] %; **turn 3/56 = 5.4 % [1.1, 14.9] %**;
  carry 0/50 [0.0, 7.1] %; t0 0/10. The turn is the operation that fails; all three turn failures are core rotation,
  all on straddle tours, two of them on the same +x edge.

## 5. What in page 1 (and the rest of the draft text) is now outdated

Page 1 of the filled brief is the 6-of-10 draft text. Outdated statements (`FACT` that they are outdated; the
replacement numbers are the filled brief's §1.1a / §3.0 or this note):

| Where | Says (6 of 10) | Now (10 of 10) |
|---|---|---|
| Header, lines 5-11 | "Everything about PR2 below comes from the six finished tours"; "nothing under `pilot_r2/` was read" | tours 7-10 are in §1.1a; the RCA read the records after `PILOT_DONE` (allowed) |
| Page 1 "What happened" | 4 passed, 2 failed; both failures straddle; three c1 tours passed; "chance alone could give this split" | 7 passed, 3 failed, all straddle; c1 5/5; Fisher one-sided p = 0.083 (post hoc): chance still could |
| Page 1 "Why the two tours failed" | two failed tours, two core-rotation excesses | three; s28157 t8 (2.263°) is a cause-1 excess on t2's edge, amplified on a +x half turn (§2.2) |
| Page 1 cause 2 (D51 cause 5) | "Half turns on the ±y faces rotate the core about twice as much as quarter turns (about 1.1° against 0.5°)" | the worst PR2 turn is a +x half turn; +x half turns average 1.23° (n 9), as high as ±y half turns. The "a third of the variation" figure was not recomputed on 10 tours |
| Page 1 "What it means for later gates" | about 2 % per op; full solve about 14 %, 10-move scramble about 37 % | 1.51 % per op: full solve 22.4 % [2.2, 66.6] %, 10-move 47.0 % [14.4, 81.4] %; 80 % full-solve needs a 6.7× lower rate (1.8-16.9×), not 8.8× |
| Page 1, last paragraphs | recommendation after "tours 7-10 are read and the replays have run"; "Still to come: tours 7-10 ..., the four replays, the four predictions ..., three more" | tours read; predictions scored (T1-T4 HELD; T5b, T6, T7 HELD; T5a, T5c UNDECIDABLE: only 2 new ±y half turns); **no replay has run** |
| §1.1 bullets | interim 4/6, CI 0.22-0.96; c1 3/3 vs straddle 1/3 (p = 0.20); 3/150 per op | 7/10 [34.8, 93.3] %; 5/5 vs 2/5; 4/265 |
| §2 cause 4 (torque) | "t18 had the highest of 56 turns" | still highest of 80; t8 ranks 54th (F/T τz): torque does not explain t8 |
| §2, "Not shown by six tours" | PR2 c1 max 1.52° (76 % of the limit) | PR2 c1 max 1.563° (78 %); the event- and tour-level hold tests were not recomputed |
| Option A risk | "at PR2's interim 4/6 per-tour rate, P(10 of 10) ≈ 2 %" | at 7/10: 0.03 |
| Option A G5/G6 | "about 14 % (all failures, 2.0 %/op) and about 52 % (tour-ending only, 0.67 %/op)" | 22.4 % (1.51 %/op) and 68.9 % (0.38 %/op) |
| Option B risk | "PR2 c1: 0 failures in 81 operations, 3 of 3 tours ... below 4.5 % ... a 28-op tour passes 28 %" | 0/141, 5/5; upper 2.6 % (one-sided 2.1 %); 47.8 % at the upper bound |
| Option C risk / G6 | "P(at least 16 of 20) is 0.15 at p = 0.667"; "G6 ... about 14 % / 37 %", "8.8× lower" | 0.24 at 0.70 (0.12 from the per-op any rate, 0.95 from tour-ending only); 22.4 % / 47.0 %; 6.7× |
| Shared facts | "5 × 10⁻⁶ at PR2's interim 4/6" | P(30 of 30) = 2.3 × 10⁻⁵ at 7/10 |
| Summary table, C | "0.15 for 16/20 at PR2 interim" | 0.24 at 7/10 |
| §2.1 (OPTION_DESIGNS S6 sketch) | c1 core rotation P(10/10) 0.60, P(30/30) 0.21; straddle 0.10 | 0.75, 0.43; straddle 0.08 (§3.0 last bullet) |

Not outdated: the options A-E themselves, the decision-log rows they cite, the machine-time figures, and §1.3 (still
"not run").

## 6. Option numbers that moved (`INFERENCE`; from the filled brief §3.0; independent tours and ops at one rate are an
`ASSUMPTION`)

| Quantity | Interim (6 of 10) | Final (10 of 10) |
|---|---|---|
| Per-tour pass rate | 4/6 = 0.667 | 7/10 = 0.70 [0.35, 0.93] |
| P(10 of 10) at that rate | 0.02 | 0.03 |
| P(30 of 30) | 5 × 10⁻⁶ | 2.3 × 10⁻⁵ |
| P(at least 16 of 20) | 0.15 | 0.24 |
| Per-op any failure | 3/150 = 2.0 % | 4/265 = 1.51 % [0.41, 3.82] % |
| Tour pass from per-op any (28.3 ops) | 0.568 | 0.650 |
| Tour pass from tour-ending only | 0.83 | 0.899 |
| P(≥ 16 of 20), per-op any / tour-ending only | 0.03 / 0.75 | 0.12 / 0.95 |
| G6 full solve (98.4 ops), any failure | 13.7 % | 22.4 % [2.2, 66.6] % |
| G6 10-move scramble (49.7 ops), any failure | 36.6 % | 47.0 % [14.4, 81.4] % |
| G6 full solve, tour-ending only | 51.8 % | 68.9 % |
| Factor to 80 % full-solve (p ≤ 0.227 %) | 8.8× | 6.7× (1.8-16.9×) |
| Option B: c1 per-op upper bound (two-sided) | 4.5 % (0/81) | 2.6 % (0/141) |
| Option B: c1 tour pass at that bound | 28 % | 47.8 % |
| Option B: P(10 of 10) at that bound | not given | 6.2 × 10⁻⁴ |
| Straddle per-op (comparison) | not given | 3.23 % [0.89, 8.05] %; tour 39.4 % at the point rate |
| S6 sketch, c1 core rotation P(10/10) / P(30/30) | 0.60 / 0.21 | 0.75 / 0.43 |
| S6 sketch, straddle core rotation P(10/10) | 0.10 | 0.08 |

## 7. What each option now looks like (one line each; `INFERENCE`; no option is preferred here)

| | Option | Now |
|---|---|---|
| A | Fix + new pilot | Needs per-tour p ≥ 0.978 against an observed 0.70 [0.35, 0.93]; two of the three excesses (t2, t8) are cause-1 overshoots on the same +x edge and t18 is cause 1 plus cause 5, so squaring before turns addresses part of every excess, and the A2 stop is separate; X4 and C5b say how much squaring would leave. |
| B | c1 only | c1 5/5 tours, 0/141 ops (upper 2.6 %, a tour passes ≥ 47.8 % at that bound); c1 still reaches 78 % of the core-rotation limit on the t8 turn type, so B removes the straddle failures seen but not the mechanism. |
| C | Statistical bar | At 7/10, P(≥ 16 of 20) = 0.24 (0.12 to 0.95 depending on which per-op rate is used); the bar would be chosen having seen all 10 PR2 tours, which must be disclosed. |
| D | Stop | Claims 7 of 10 tours passing every check, 3 named failures (all straddle, all on turns or a straddle receive), and the mechanisms; no G4 sign-off, G6 blocked without a recorded scope change. |
| E | Revised metric | t8 is within the drift limit (0.435°), so a layer-relative drift changes nothing for t8; only a re-based core-rotation limit would, which needs the replay evidence (Q1 P1b, Q3 P3a; none run) for a rationale not taken from PR2. |

## 8. Prepared, not run (`PROPOSAL`; machine time `INFERENCE`)

- **Q4** (replay of s28157, TA_t8 start 255.73 s to the end of TURN_t8 263.54 s; about 53-79 min): disabled entries
  `replay_Q4` and `q4_analyse` in `tools/after_pilot_option_tests.conf`; pre-stated checks V1, V2, P4a (timing, about
  A's pad normal), P4b (reported only) in `experiments/D51_pr2_rca/analyse_replay.py`. Named Q4 because Q3 is
  already the s28153 t2 replay (`replay_pr2_t2.py`, `out/Q3`).
- **C5b** (the X4 squaring edit on s28157 t8; DIAGNOSTIC-ONLY STATE EDIT, disclosed, never scored; about 55-80 min):
  disabled entries `c5b_s28157_squared` and `c5b_analyse`; pre-stated verdicts in the docstring of
  `experiments/D51_pr2_rca/x_t18_variants.py`.
