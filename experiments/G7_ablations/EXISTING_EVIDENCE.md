# G7 ablations already answered by committed evidence: recomputed (2026-12-19)

**Status: analysis of committed records (UNSCORED; no simulation; no new seeds).** Written on branch `g7-repro-guide`
for `docs/G7_PLAN_DRAFT.md` §4 (rows A1-A5, A7, lines 75-81). Every number below is recomputed by
`experiments/G7_ablations/existing_evidence.py` from the committed record files (CSV / JSON), not copied from the
prose that cites them; where a committed summary exists the script cross-checks it. Labels as `CLAUDE.md`: `FACT`
(read from records), `INFERENCE`, `ASSUMPTION`, `PROPOSAL`.

Reproduce (any Python >= 3.10, standard library only; about 1 min wall on WSL over `/mnt/c`, peak RSS 76 MB):

```bash
python -B experiments/G7_ablations/existing_evidence.py --md            # the tables below
python -B experiments/G7_ablations/existing_evidence.py --out /tmp/g7_existing_evidence.json
python -B -m pytest -p no:cacheprovider -o addopts="" -q experiments/G7_ablations/test_existing_evidence.py   # 15 tests
```

Statistics: Wilson score and exact Clopper-Pearson 95 % intervals (two-sided); exact two-sided McNemar test on the
discordant pairs. **"Meets the G7 bar"** means G7's "equal evaluation conditions, seeds and confidence estimates"
(`docs/G7_PLAN_DRAFT.md` §4 header). None of these comparisons was designed as a G7 ablation.

## Summary (`INFERENCE` from the tables)

| # | Ablation | What the records show | Conditions equal? | Meets the G7 bar? |
|---|---|---|---|---|
| A1 | Residual RL "no room" | B1c 0/58 failures on S (CP upper 6.2 %); only stress cells reach 10 %; no D31 row passes R-3 | n/a: **there is no RL arm** | No (a negative screening result, not a comparison) |
| A2 | B0 vs B1c | S fresh paired 33/38 vs 38/38, discordant 5/0, McNemar p = 0.0625 | **Yes** on S fresh and on each stress cell (same seeds, frozen code, paired) | Partly: equal conditions and CIs, but n = 38 and p > 0.05; unscored |
| A3 | Magnets on/off (G1) | 184/184 vs 143/184 paired, discordant 41/0, McNemar p = 9e-13; failures are drift (E1-3, E1-4) and snap-back (E1-5s) | Seeds, sequences and commit equal; **the cube was tuned with magnets** and one criterion (E1-5s) tests a magnet function | Yes for "this magnet-tuned cube needs its magnets"; not for "magnets vs a cube tuned without them" |
| A4 | NoSlip on/off (G1 rests) | warm-up (off) 1/60 above 0.5 deg vs rest (on) 0/60; every rest below its warm-up | **No**: 10 s vs 60 s, warm-up always first, warm-up unjudged; no equal 60 s NoSlip-off rest exists | Partly; at the 0.5 deg criterion not significant (McNemar p = 1.0) |
| A5 | Timestep and piece gap | 0.75 ms fails both sequences on penetration; 0.1 mm gap fails sexy6 on drift | Yes (one override each, same seed) | No: one seed per setting (a screen) |
| A7 | Pad torsional friction | 0 verdict changes of 14 at 0.009 m, 1 of 14 at 0 m (marginal B0); B1c 5/5 at every value | **Yes** (same runs, one coefficient changed; identity runs exact) | Partly: equal conditions, n = 14, unscored |

---

## A1 Residual RL: "no room" (`docs/G7_PLAN_DRAFT.md:75`)

Sources (`FACT`): `experiments/G3_env/diagnostics/squaring/fresh_check_b1c/paired_A.csv` (38 fresh S episodes),
`experiments/G3_env/diagnostics/squaring/offset_fix/dev_summary.txt` (block "full 3-move episodes", 20 dev S
episodes), `experiments/G3_env/diagnostics/stress_b1c/episodes.csv`, `oracle_dist57/phaseA.json`,
`oracle_dist80/phaseA.json`, `experiments/D31_rl_qualification/results/ledger_2026-12-10.json`,
`experiments/D36_pilot_report/results/d10_pilot_final_d31_ledger.json`. Decisions: `docs/DECISION_LOG.md:243` (P-164),
`:244` (P-165), `:245` (P-166), `:247` (P-168 R-3).

| Set | B1c failures | rate | Wilson 95 % | Clopper-Pearson 95 % | screen |
|---|---|---|---|---|---|
| S fresh 50500-50539 | 0/38 | 0.0 % | 0.0 to 9.2 % | 0.0 to 9.3 % | R-3 (>= 10 %, LB > 5 %): no |
| S dev 50300-50323 | 0/20 | 0.0 % | 0.0 to 16.1 % | 0.0 to 16.8 % | R-3 (>= 10 %, LB > 5 %): no |
| S pooled | 0/58 | 0.0 % | 0.0 to 6.2 % | 0.0 to 6.2 % | R-3 (>= 10 %, LB > 5 %): no |
| 10 N map (reachable failures) | 0/12 | 0.0 % | 0.0 to 24.2 % | 0.0 to 26.5 % | P-164 band 10-50 %: no |
| 20 N map (reachable failures) | 0/12 | 0.0 % | 0.0 to 24.2 % | 0.0 to 26.5 % | P-164 band 10-50 %: no |
| 40 N map (reachable failures) | 0/12 | 0.0 % | 0.0 to 24.2 % | 0.0 to 26.5 % | P-164 band 10-50 %: no |
| 80 N map (reachable failures) | 6/12 | 50.0 % | 25.4 to 74.6 % | 21.1 to 78.9 % | P-164 band 10-50 %: yes |
| 160 N map (reachable failures) | 10/12 | 83.3 % | 55.2 to 95.3 % | 51.6 to 97.9 % | P-164 band 10-50 %: no |
| 57 N Phase A (reachable failures) | 3/32 | 9.4 % | 3.2 to 24.2 % | 2.0 to 25.0 % | P-164 band 10-50 %: no |
| 80 N Phase A (reachable failures) | 23/37 | 62.2 % | 46.1 to 75.9 % | 44.8 to 77.5 % | P-164 band 10-50 %: no |
| 80 N pooled (map + Phase A) (reachable failures) | 29/49 | 59.2 % | 45.2 to 71.8 % | 44.2 to 73.0 % | P-164 band 10-50 %: no |

D31 R-3 ledgers, every row re-screened from its n and k (Wilson recomputed; 0 mismatches against the recorded
values in both files):
- `ledger_2026-12-10.json`: 42 rows (27 not pooled), **every row k = 0**; no row passes R-3.
- `d10_pilot_final_d31_ledger.json` (the same ledger rerun with the D10 pilot records): 52 rows (37 not pooled); no
  row passes R-3 on all failures. The rows with failures are all D10:

| skill | sub | source | scope | k/n | rate | Wilson 95 % | inside / undet. / outside |
|---|---|---|---|---|---|---|---|
| handoff | A->B | D10_pilot | all recorded edges | 4/34 | 11.8 % | 4.7 to 26.6 % | 0 / 3 / 1 |
| handoff | all | D10_pilot | all recorded edges | 4/64 | 6.2 % | 2.5 to 15.0 % | 0 / 3 / 1 |
| reorient | all | D10_pilot | all recorded edges | 1/22 | 4.5 % | 0.8 to 21.8 % | 0 / 0 / 1 |
| reorient | all | D10_pilot | allowed set (edges 5, 6 excluded: P-183 D1, P-184) | 1/22 | 4.5 % | 0.8 to 21.8 % | 0 / 0 / 1 |
| carry | all | D10_pilot | all recorded edges | 2/22 | 9.1 % | 2.5 to 27.8 % | 0 / 0 / 2 |
| carry | all | D10_pilot | allowed set (edges 5, 6 excluded: P-183 D1, P-184) | 2/22 | 9.1 % | 2.5 to 27.8 % | 0 / 0 / 2 |

Caveats:
- **There is no RL arm**; this is a screen that found no qualifying region, not an RL-vs-classical comparison
  (`FACT`, P-166). It cannot meet G7's comparison bar.
- **The D10 A->B handoff row is the closest to qualifying** (11.8 %, above 10 %, but Wilson lower bound 4.7 % < 5 %,
  and 0 of 4 failures screened "inside" the residual's authority). The D10 failures were root-caused to code defects
  that were then fixed (P-193..P-195), so that row describes a superseded controller; the round-2 pilot (PR2) is not
  in any ledger yet (`INFERENCE`: R-3 should be re-run on PR2 before the "no room" statement is repeated for G4).
- S is the G3 P-148 distribution (U-family, 3-move episodes, B1c start), not the G4 tour; the dev 20 were used to
  develop pre1 (B1c), so only the 38 fresh episodes are independent of it. "Reachable" is a screening definition, not
  the CMA-ES oracle.
- The stress cells are designed widenings (`stress_b1c/FROZEN.md`), outside R-3's "natural task distribution"; the
  P-164 band applies to them. The 80 N map cell sat on the band edge (6/12) and failed the frozen Phase A gate on
  new seeds (23/37 > 50 %); 57 N failed it from below (3/32 < 10 %).

## A2 B0 (G2 start) vs B1c (start rule) (`docs/G7_PLAN_DRAFT.md:76`)

Sources (`FACT`): `paired_A.csv` and `verdict.json` in `squaring/fresh_check_b1c/` (P-162 set A; the script's counts
agree with `verdict.json`: paired_n 38, B0 33, B1c 38, McNemar 0.0625); `dev_summary.txt` lines 79-93;
`stress_b1c/episodes.csv`; both `phaseA.json`. Decisions: `docs/DECISION_LOG.md:241-242` (P-162, P-163).

| Set | pairs | B0 pass (Wilson 95 %) | B1c pass (Wilson 95 %) | B0 fail & B1c pass | B0 pass & B1c fail | exact McNemar p |
|---|---|---|---|---|---|---|
| S fresh (P-162 set A) | 38 | 33/38 (72.7 to 94.2 %) | 38/38 (90.8 to 100.0 %) | 5 | 0 | 0.0625 |
| stress dist10 (10 N) | 12 | 8/12 (39.1 to 86.2 %) | 12/12 (75.8 to 100.0 %) | 4 | 0 | 0.1250 |
| stress dist20 (20 N) | 12 | 8/12 (39.1 to 86.2 %) | 12/12 (75.8 to 100.0 %) | 4 | 0 | 0.1250 |
| stress dist40 (40 N) | 12 | 7/12 (32.0 to 80.7 %) | 12/12 (75.8 to 100.0 %) | 5 | 0 | 0.0625 |
| stress dist80 (80 N) | 12 | 4/12 (13.8 to 60.9 %) | 6/12 (25.4 to 74.6 %) | 2 | 0 | 0.5000 |
| stress dist160 (160 N) | 12 | 0/12 (0.0 to 24.2 %) | 0/12 (0.0 to 24.2 %) | 0 | 0 | - |
| stress mis7 | 3 | 0/3 (0.0 to 56.1 %) | 3/3 (43.9 to 100.0 %) | 3 | 0 | 0.2500 |
| stress mis8 | 1 | 1/1 (20.7 to 100.0 %) | 1/1 (20.7 to 100.0 %) | 0 | 0 | - |
| Phase A dist57 | 32 | 27/33 (valid) | 29/32 (valid) | 3 | 0 | 0.2500 |
| Phase A dist80 | 37 | 9/37 (valid) | 14/37 (valid) | 5 | 0 | 0.0625 |

- Dev set (seeds 50300-50323, full 3-move, non-void; unpaired counts only, the committed summary has no per-seed
  outcome): B0 17/20 (64.0 to 94.8 %), B1c (pre1) 20/20 (83.9 to 100.0 %).
- Per-trial maximum per-move core rotation on S fresh: B0 median 0.526 deg, max 4.224; B1c median 0.301, max 0.721.
- Pooled over S fresh, every stress cell and both Phase A sets, the discordant pairs are 31 to 0 in B1c's favour
  (`INFERENCE`: summed from the rows above; the sets are not independent draws of one distribution, so no pooled test
  is given).

Caveats:
- **Correction to the plan:** `docs/G7_PLAN_DRAFT.md:76` says the 58-episode B1c bank "has no matched B0 arm of
  equal size". `FACT`: 38 of the 58 (the fresh set) are matched one-to-one with B0 on the same seeds under the same
  frozen code (P-162 set A), and the other 20 (dev) have a B0 arm on the same seeds, reported only as counts.
- Conditions are equal within each row (same seeds, same code, paired). Across rows they differ (distribution S vs
  external pushes vs misalignment slices). mis7 and mis8 are mostly void (B0 9/12 and 11/12 void), so their pairs are
  tiny.
- No row reaches p < 0.05; B1c never broke a B0 pass (0 discordant the other way in every row). The dev set was used
  to develop pre1, so it favours B1c by selection.
- Unscored; G3 environment (U-family turns), not a G4 tour.

## A3 Magnets on vs off, G1 (`docs/G7_PLAN_DRAFT.md:77`)

Sources (`FACT`): `experiments/E7_scored_m7/results/<exp>/*.json` (scored magnet arm) and
`experiments/E7_scored_m7/results_nomag/<exp>/*.json` (pre-registered no-magnet arm E1-6n, reported only), paired by
file name; every pair has the same seed, sequence and `source_commit` (`2708ba4…`) and `integrity_ok` in both arms;
`experiments/E7_scored_m7/RESULTS.md:75-87` (E1-6n table, which these counts reproduce); E1-7 screen records
`results/E1-7/{nominal,magnet=none}__{6move,sexy6}.json`.

| Experiment | pairs | magnets pass | no magnets pass (Wilson 95 %) | mag pass & no-mag fail | reverse | exact McNemar p | no-magnet failure flags |
|---|---|---|---|---|---|---|---|
| E1-2 | 24 | 24/24 | 24/24 (86.2 to 100.0 %) | 0 | 0 | - | - |
| E1-3 | 22 | 22/22 | 11/22 (30.7 to 69.3 %) | 11 | 0 | 0.0010 | ok_drift: 11 |
| E1-4 | 40 | 40/40 | 22/40 (39.8 to 69.3 %) | 18 | 0 | 7.6e-06 | ok_drift: 18 |
| E1-5 | 42 | 42/42 | 42/42 (91.6 to 100.0 %) | 0 | 0 | - | - |
| E1-5s | 20 | 20/20 | 8/20 (21.9 to 61.3 %) | 12 | 0 | 0.0005 | E1-5s &#124;U error after 1 s&#124;: 7, E1-5s &#124;U error after 1 s&#124;+M1 criteria: 5 |
| E1-6 (a, b, c) | 20 | 20/20 | 20/20 (83.9 to 100.0 %) | 0 | 0 | - | - |
| E1-6t | 16 | 16/16 | 16/16 (80.6 to 100.0 %) | 0 | 0 | - | - |
| all listed | 184 | 184/184 | 143/184 (71.2 to 83.1 %) | 41 | 0 | 9.1e-13 | - |

E1-7 one-seed screen (seed 17000): `magnet=none` passes both 6move and sexy6, as does `nominal`.

Caveats:
- Seeds, sequences, code and criteria are equal. **The cube's other settings (gap 0.05 mm, NoSlip 10, rounded edges
  R 2.5 mm, arm L0) were chosen with magnets on** (`G1_REPORT_M7.md:99` "Post-hoc choices"), so the no-magnet arm is
  "this cube with its magnets removed", not a cube tuned without magnets.
- E1-5s (snap-back) tests a magnet function directly (U error 1 s after a partial turn); all 12 no-magnet failures
  fail that criterion (5 of them also fail "M1 criteria"). E1-3 and E1-4 fail only on non-target drift.
- The no-magnet arm was pre-registered as "reported only", not a gate; the magnet arm is the scored one.
- The pooled "all listed" row mixes experiments of different kinds (rests, turns, sequences, abuse trials) and is
  given only as a count; the per-experiment rows are the readable ones. The one-seed E1-7 `magnet=none` pass shows the
  drift failures are seed-dependent, not universal.
- Two-arm (G2) runs without magnets exist only as a disclosed defect (`docs/G7_PLAN_DRAFT.md:77`), not recomputed here.

## A4 NoSlip on/off, G1 rests (`docs/G7_PLAN_DRAFT.md:78`)

Sources (`FACT`): each `experiments/E7_scored_m7/results/{E1-1,REST-X}/rest_*.json` record's
`warmup_10s.rest_rotation_deg` (10 s, rounded edges, **no NoSlip**, unjudged) and `rest_rotation_deg` (60 s, NoSlip 10,
judged); also the 15 E1-7 `*__rest60.json` records; `RESULTS.md:128-136`; `G1_REPORT_M7.md:74-78`.

| Rests | n | warm-up > 0.5 deg (Wilson 95 %) | warm-up max | rest > 0.5 deg | rest max | rest < warm-up |
|---|---|---|---|---|---|---|
| E1-1 | 20 | 0/20 (0.0 to 16.1 %) | 0.2717 | 0/20 | 0.0035 | 20/20 |
| REST-X | 40 | 1/40 (0.4 to 12.9 %) | 0.5412 | 0/40 | 0.0028 | 40/40 |
| E1-7 rests | 15 | 0/15 (0.0 to 20.4 %) | 0.3117 | 0/15 | 0.0329 | 15/15 |

Scored E1-1 + REST-X (60 pairs): warm-up above the limit 1/60, rest 0/60, exact McNemar p = 1.0 on the 0.5 deg
criterion; magnitudes: every rest below its own warm-up (exact sign test p = 1.7e-18). E1-7 screen (seed 17000):
`noslip=0`, `5`, `20` pass both sequences; `noslip=0` has **no rest60 record** (not run), `noslip=5` rest 0.0329 deg.

Caveats (**conditions are not equal; said plainly**):
- **Durations differ:** 10 s without NoSlip against 60 s with it. The longer window works against the NoSlip arm, so
  this bias does not explain the difference, but it is not a matched comparison.
- **Order is fixed:** the warm-up always runs first, right after setup; the judged rest starts from the warm-up's end
  state. Settling transients fall in the warm-up. `INFERENCE`: part of the magnitude difference may be order, not
  NoSlip; the records cannot separate them.
- **No equal-duration NoSlip-off rest exists in the G1 records** (E1-7 `noslip=0` ran sequences only). An equal
  comparison needs new runs.
- At the pre-registered 0.5 deg criterion the difference is 1 vs 0 of 60 (not significant); the strong signal is in
  the magnitudes, which are confounded as above.
- Each record's `timeseries.rot_deg` is a different quantity (8 values per face per sample; its maximum differs from
  `rest_rotation_deg`), so no equal-window recomputation from the time series is attempted.
- Two-arm outcomes without NoSlip: none (P-146 design §1 chose no NoSlip-off surrogate).

## A5 Timestep and piece gap (`docs/G7_PLAN_DRAFT.md:79`)

Sources (`FACT`): `experiments/E7_scored_m7/results/E1-7/{nominal,timestep=*,gap=*}__{6move,sexy6}.json` (each
record's `spec.overrides` names the one changed value); `RESULTS.md:89-122`; `G1_REPORT_M7.md:79-84, 97-98`.
Nominal = 0.5 ms, gap 0.05 mm; M1 limits penetration 0.5 mm, non-target drift 1 deg.

| Setting / sequence | pass | max penetration (mm) | max non-target drift (deg) | failing moves | flags |
|---|---|---|---|---|---|
| timestep=0.00025/6move | True | 0.196 | 0.483 | - | - |
| timestep=0.00025/sexy6 | True | 0.198 | 0.552 | - | - |
| nominal/6move | True | 0.285 | 0.433 | - | - |
| nominal/sexy6 | True | 0.288 | 0.622 | - | - |
| timestep=0.00075/6move | False | 0.536 | 0.589 | all 6 | ok_penetration |
| timestep=0.00075/sexy6 | False | 0.536 | 0.546 | 22 of 24 | ok_penetration |
| gap=2.5e-05/6move | True | 0.282 | 0.243 | - | - |
| gap=2.5e-05/sexy6 | True | 0.285 | 0.279 | - | - |
| gap=0.0001/6move | True | 0.289 | 0.777 | - | - |
| gap=0.0001/sexy6 | False | 0.285 | 1.131 | moves 3, 7, 11, 19, 23 | ok_drift |

Caveats: **one seed (17000) per setting**, a screen (`G1_REPORT_M7.md:103`), no interval is meaningful at n = 1. Equal
conditions otherwise (one override each). The rest60 records at every setting pass. The direction is consistent
(penetration grows with timestep, drift with gap), but the thresholds 0.75 ms and 0.1 mm are single observations.

## A7 Pad torsional friction (`docs/G7_PLAN_DRAFT.md:81`)

Sources (`FACT`): `experiments/G3_env/diagnostics/rca_torsion/torsion_summary.json` (each run's `new` result against
its committed `ref` record at 0.005 m); `rca_torsion/README.md:18-75` (0.009 m), `:77-100` (0 m);
`docs/DECISION_LOG.md:245-246` (P-166 (2), P-167).

| torsion (m) | runs | verdict changes | identical to record | B1c on S pass | max core rot change (min..max) |
|---|---|---|---|---|---|
| 0.005 (identity) | 2 | 0 | 2 | (not re-run) | 0 % |
| 0.009 | 14 | 0 | 0 | 5/5 | -15 % .. +17 % |
| 0 | 14 | 1 | 0 | 5/5 | -32 % .. +28 % |

The one change: at 0 m, B0 seed 50534 fail -> pass (max per-move core rotation 2.01 -> 1.64 deg; its record failed by
0.01 deg on move 0 and 0.06 deg on total rotation, README).

Caveats: equal conditions (same seeds, same code, only the fingertip coefficient changed; the two 0.005 m identity
runs reproduce their records exactly in every compared field). n = 14 per value (4 probe pushes, B0's 5 S failures,
B1c on the same 5 seeds), unscored; the 5 B0 seeds were selected because they failed, so the set is not a random
sample. The ranges above mix B0, B1c and push runs; per run see the JSON (`runs[*].rel_change`).

---

## What this changes in `docs/G7_PLAN_DRAFT.md` §4 (`PROPOSAL`; plan not edited here)

1. A2: replace "no matched B0 arm of equal size" with "38 of 58 matched (McNemar p = 0.0625, discordant 5/0); 20
   dev with an unpaired B0 arm".
2. A1: add that the D10 rerun of the D31 ledger has one row above 10 % (A->B handoffs 4/34, lower bound 4.7 %,
   0 inside), on a superseded controller; R-3 to be re-run on PR2.
3. A4: state that no equal-duration NoSlip-off rest exists, and that order and duration are confounded.
4. A3: add that the cube was tuned with magnets and that E1-5s tests the magnet function itself.

Nothing in the main tree or under `pilot_r2/run` / `logs` was read or touched; no simulation was run.
