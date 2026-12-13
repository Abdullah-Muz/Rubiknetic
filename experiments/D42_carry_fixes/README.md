# D42: carry fixes P1/P2/P4 (D40 carry RCA) and memory fixes F1/F2 (P-194) (UNSCORED; branch `g4-carry-fixes`)

Base `67a8405` (g4-prereview-fixes). No dynamic simulation was run for this work: static scans, offline replays of
recorded signals, two single-process recompiles (static kinematics only) and tests without MuJoCo stepping.

## Code

| Item | File | What |
|---|---|---|
| P1 | `experiments/D28_g4_planner/compile.py` | `unwind_to`, `_grasp_continuous_with_app` (q_grasp unwound onto q_app on J1/J3/J5/J7, A and B candidates), `continuity_violations` / `continuity_fail` (0.2 rad, every joint; a compile failure of kind `continuity`) |
| P2 | `experiments/D28_g4_planner/seq_tour.py` | `align_start` (exact 2 pi shift, else SAFE_STOP "carry/transit start discontinuity") at the start of each carry and A receive transit; `carry_segment_T` (TRANSIT_RATE on the first segment, 3.0 rad/s on planned segments) |
| P4 | `experiments/D28_g4_planner/seq_tour.py` | `carry_loss_update` (A aperture out of band 2 samples, B F/T change > 5 N, B tracking > 10 mm; SAFE_STOP UNKNOWN "carry loss suspected"); `a_empty` in the A2/I1 stop; `carry_audit` into `missed_detections` |
| F1 | `experiments/D28_g4_planner/seq_tour.py` | `rca_log_off(arm)` right after `FR.FreshArm(...)` in `run()` (rca_run.py / fresh_run.py are frozen and not edited) |
| F2 | `experiments/D26_handoff_pilot/handoff.py` | `TraceBlocks`: `Handoff.trace` in float64 blocks of 4096 rows; `np.array(h.trace)` unchanged |

Tests: `tests/test_d42_carry_fixes.py` (P1/P2/P4), `tests/test_d42_memory_fixes.py` (F1/F2),
`tests/test_d28_seq_tour_static.py` (controller list extended). Run: `bash tests.sh` (G4, D28 and D42 test files).

## Evidence in this folder

- `p1_scan.py` / `p1_scan.json`: P1 continuity check over every compiled plan (main tree `results/compiled`).
- `p2_check.py` / `p2_check.json`: P2 guard and speed cap on the D10 carries and transits and on every compiled carry.
- `p4_offline.py` / `p4_offline.json`, `make_fixture.py`, `fixtures/carry_signals.npz`: the carry-loss rule and the
  A-empty test replayed on recorded monitor signals (D10, D26, D28 dev, fault pilot).
- `recompile.py`, `recompile_528149.json`, `recompile_528145.json`, `recompiled/nogate/`: the two recompiles
  (gate off, i.e. the pre-P-188 compiler, so they compare with the committed D10 plans after removing the gate keys).
  - seq_528149 (1061 s): compiles, same 22 ops, `continuity_violations` [], carry first steps 0.0505 / 0.0522 /
    0.0517 / 0.0522 rad. Not byte-identical (expected): op 13 q_grasp J3 +2 pi, op 14 carry waypoints J3 +2 pi, op 16
    transit start follows (J3 travel 5.769 -> 0.566 rad), op 20 q_grasp J3 +2 pi, op 21 turn qA.
  - seq_528145 (1091 s): compiles, same ops, same chosen candidates and top5 everywhere, `continuity_violations` [];
    the only difference to the committed plan is op 14's `n_candidates` 88 (new) vs 72. `INFERENCE`: transit()'s
    "near" variants (q_grasp and q_app shifted by whole turns towards the retreat posture) are now built from a
    continuous q_grasp, so some candidates whose q_grasp was wrapped away from q_app gain a "near" variant; they rank
    below the chosen one. So P1 changes the bytes of any plan with an A receive whose candidate set contains a wrapped
    grasp, even when the chosen candidate is unchanged (P-192 provenance: such plans must be recompiled).
- `rejudge_d10.py` / `rejudge_d10.sh`, `verdict_copy.sh`, `d10_rejudge.json` (P-195 follow-up): the six D10 records
  judged with the base code (67a8405) and with this branch's criteria (D42 stops and carry rule registered):
  identical (status NOT PASSED both, same failures per record, same reasons, same blocks, maxima and carries; no
  D10 record is a D42 record). s28147 as the D42 executor would record it (C2_carry#2 carry audit
  `ok_no_stand_block` in missed_detections) gains one `5.4 missed-detections` failure; its first failing criterion
  (5.1 ops-recorded) and reason (OTHER) are unchanged.
- `run.sh` (WSL wrapper for the scripts), `tests.sh`, `t_one.sh` (pytest on named files).

## P-194 acceptance: bitwise prefix regression (NOT run here; for the user)

Seed 29899 c1, plan `d22_tour.json`, to handoff 5, with everything on this branch (P1/P2/P4 + F1 + F2), compared with
the P-185 regression record (which is bitwise equal to `D26_handoff_pilot/turn_dev4`). Check `free -g` first
(>= 5 GB available); the run took about 35-70 min before (logs/s4_regress, logs/p185_reg_29899.log on main). In WSL:

```bash
WT=/mnt/c/dev/Rubiknetic_wt_carryfix
cd $WT/experiments/D28_g4_planner
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=$WT/src
P=/home/fwdev/.venvs/rubiknetic/bin/python
mkdir -p $WT/experiments/D42_carry_fixes/regress
$P -u seq_tour.py --seed 29899 --hold c1 --plan results/compiled/d22_tour.json --stop-after 5 \
   --out $WT/experiments/D42_carry_fixes/regress --tag c1 > $WT/experiments/D42_carry_fixes/regress/reg_29899.log 2>&1
$P cmp_prefix.py $WT/experiments/D42_carry_fixes/regress seq_dev/p185/regress 29899_c1
$P cmp_prefix.py $WT/experiments/D42_carry_fixes/regress ../D26_handoff_pilot/turn_dev4 29899_c1
```

Pass: `"pass": true` on both lines (trace `tr` and every signal array bitwise equal to the reference prefix). Tours
in this worktree need two git-ignored links into the main tree (never committed): `third_party_cad` and
`experiments/D8_alignment/results/tables` (the magnet near-field tables; the tour refuses to start without them). If it fails, the same command at commit
`23f1597` (P1/P2/P4 only, before F1/F2) separates the two: P-194 says F1/F2 are then dropped and the result recorded.
Why P1/P2/P4 are expected to leave this run unchanged (`INFERENCE` from the static checks, not a run): the plan is
used as committed (P1 is a compiler change); d22_tour's one carry is continuous with a modelled first step of 0.0746 rad
under the 0.1333 rad first-segment cap and no planned step over 3.0 rad/s (`p2_check.json`); the guard leaves
continuous waypoints bit-identical (tested); the carry rule stays silent on this seed's recorded carry in turn_dev4 and
the p184 / p185 / s4 regressions (`p4_offline.json`); A's apertures at A2/I1 there are about 55 mm (A-empty is < 45 mm).
