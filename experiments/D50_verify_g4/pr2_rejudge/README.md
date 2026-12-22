# PR2 independent re-judge (`tools/verify_g4.py`): 10 of 10 tours agree with criteria.py

Records-only re-judge of the round-2 pre-freeze pilot (PR2, UNSCORED smoke run; records committed on main
`c1a0584`, `experiments/E9_scored_g4/pilot_r2/run/results/`, read-only). No simulation, compile or render.

## Files

| file | what |
|---|---|
| `rejudge_original.sh` | the script of the first re-judge, verbatim (run 2026-12-20 06:22 UTC, WSL Ubuntu-24.04) |
| `pr2_criteria_dump.json` | its output: criteria.py's per-tour pass / failures / first failing / reason, made by `tools/g4_criteria_dump.py` in its own process (written 2026-12-20 06:22 UTC) |
| `rerun.sh` | the same two commands, re-run 2026-12-20 17:01 UTC with verify_g4's stdout kept (the first run printed it to the terminal only) |
| `rerun_utc.txt` | re-run time, main tree HEAD, dump comparison, verify_g4 exit code |
| `pr2_criteria_dump_rerun.json` | the re-run dump: byte-identical to `pr2_criteria_dump.json` |
| `verify_g4_stdout.txt` | verify_g4's full stdout of the re-run |

## Commands (from `rerun.sh`)

```
python -B tools/g4_criteria_dump.py --repo /mnt/c/dev/Rubiknetic --results <PR2>/run/results > pr2_criteria_dump_rerun.json
python -B tools/verify_g4.py --repo /mnt/c/dev/Rubiknetic --results <PR2>/run/results --trials <PR2>/trials.json \
  --compare pr2_criteria_dump.json --skip-git-check
```

`<PR2>` = `/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r2`. `python` = `/home/fwdev/.venvs/rubiknetic/bin/python`,
`OMP_NUM_THREADS=1`.

## Code

- `tools/verify_g4.py`, `tools/g4_criteria_dump.py`: branch `g7-repro-guide`; last change `bb87c1f` (verify_g4 F1-F3),
  merged at `d802c64`. `tools/` is identical at `d802c64` (the head when the first re-judge ran) and `99c979a` (the
  head at the re-run).
- criteria.py (read by the dump only): the main working tree; HEAD `28386d2` at the re-run. criteria.py has no commit
  on main on 2026-12-20, so the first run read the same file.

## Result (`FACT`, `verify_g4_stdout.txt`)

- verify_g4 exit 0; `G4 re-judge: OK (status NOT PASSED (smoke run: never a G4 verdict, rev3 §5.6))`; passes 7/10.
- `comparison with pr2_criteria_dump.json (criteria.py, separate process): 10 of 10 tours agree (pass, reason, first
  failing criterion, criterion-id set)`.
- Run-level checks OK; 51 of 51 manifest artifacts hashed and compared; kill-and-resume evidence: 2 starts, 1 orphan
  moved to `_interrupted/` and logged, 1 reconciled ledger line; no-write check of the results folder OK.
- Failing tours: s28151 (first 5.2 drift, WRONG_LAYER_TURN), s28153 (first 5.1 ops-recorded, OTHER), s28157 (first
  5.2 core-rot, CONTACT_SLIP); the other 7 pass. Same as the D36 report `pr2_pilot_final`.
- Re-run cost: 6.5 s wall and 54 MB peak RSS (verify_g4's own figures).

## Limits

- `--skip-git-check`: the "inputs committed / frozen paths since the manifest commit" check was not run here (it was
  not run against the main tree so that nothing touches its `.git`). The records are committed at `c1a0584`.
- verify_g4 does not re-implement the items listed on its `not re-implemented:` line (carry displacement / RCA
  trigger among them; that is D36 section e, re-measured on branch `g4-carry-path-fix`).
