# PR2 D36 report, section e (carry slip) re-measured: 2026-12-20

UNSCORED pilot report. No simulation, compile or render: the D36 report was re-run on the committed PR2 records
(main `c1a0584`, `experiments/E9_scored_g4/pilot_r2/run/results/`, read-only).

## Why

The committed report `experiments/D36_pilot_report/results/pr2_pilot_final.json` (main; sha256 `25fffdc6...f686`)
was generated from the worktree `Rubiknetic_wt_g4_pr2_report` against records and plans in the main working tree.
Section e failed on all 10 records with `ValueError: '<record>' is not in the subpath of '<worktree>'`:
`experiments/D32_carry_slip/carry_slip.py` labels files with `Path.relative_to(REPO)`, REPO being its own checkout
(lines 178, 184, 290, 488). Its `n_carries 0` and `n_rca_required 0` were not a measurement.

`carry_slip.py` is listed in `experiments/E9_scored_g4/run.py` FROZEN_PATHS (line 143), so it was **not edited**.
`run_remeasure.py` (this folder) instead loads the main tree's `carry_slip.py` (sha256 `055a647a...108c`, byte-identical
to this checkout's; `D31_rl_qualification/ledger.py` also checked identical) into `report.py`'s module cache, so
carry_slip's REPO is the checkout that holds the records and plans. No code was changed.

## Command

Code: branch `g4-carry-path-fix` from `g4-pr2-report` at `3399496` (the code of the committed report). WSL
Ubuntu-24.04, `OMP_NUM_THREADS=1`, `GIT_DIR` / `GIT_WORK_TREE` exported for this worktree. The 35 git-ignored
artifacts the integrity check hashes (third_party_cad meshes and MJCF, one D8 table) were copied from the main tree
(identical to those in the worktree that made the committed report); without them section a reports INVALID.

```
python -B experiments/D36_pilot_report/out_pr2_carry_remeasure/run_remeasure.py \
  /mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/run/results \
  --logs /mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/logs \
  --trials /mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2/trials.json \
  --out-dir experiments/D36_pilot_report/out_pr2_carry_remeasure --name pr2_pilot_final_carry_remeasure
```

Exit 0, 3 min 44 s wall, 140 MB peak RSS, no section with errors.

## Section e result (`FACT`, from `pr2_pilot_final_carry_remeasure.json`)

| quantity | value |
|---|---|
| carries analysed (10 records, all complete, all before any fault) | 50 |
| errors | 0 |
| D31 carry displacement, max | 1.830 mm (s28157 carry 3, `COAX-p97:n-x:y+y -> COAX-p97:n+z:y-y`) |
| end displacement, max | 1.830 mm |
| static drift after carry, max | 0.053 mm |
| carries over the 0.10 mm RCA trigger (P-187 N-R3-2 A) / n_rca_required | 0 / 0 |
| holding-segment max | 3.365 mm |
| rank-8 highlight edge carries | 0 |
| criteria.py carry_report: n_rca_required; max abs difference vs D32 static (50 compared) | 0; 0.0 mm |

For comparison (`FACT`, D32 reference in the same section): the D31 rate set's max D31 displacement is 1.826 mm and
the D32 non-fault static-after-carry max is 0.043 mm (n 40). PR2's 1.830 mm and 0.053 mm are slightly above both;
neither has a pre-registered limit other than the 0.10 mm RCA trigger, which no carry reached.

## Other sections unchanged

Every key of sections a-d and f-h, and of meta/status/decisions/pilot, is equal to the committed report except:
`meta.generated_utc`, `meta.runtime_s`, `meta.peak_rss_mb`, the `*_runtime_s` keys, `f_d31_ledger.output` and the
output path in `f_d31_ledger.stdout_tail`. The D31 ledger JSON is equal key by key. criteria.py's own carry_report
rows (already present in the committed report) are equal; only their D32 column is now filled.
