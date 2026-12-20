# D55 — parallel-throughput benchmark harness (UNSCORED; never run for real)

Harness for the one-day scaling test that D48 recommends (D-1, gap C13): the unchanged G4 tour executor on one fixed
development workload at 1, 2, 3, 4 concurrent workers (6 optional), two ABBA repetitions. Design, gates and analysis
rule: [`PROTOCOL.md`](PROTOCOL.md).

| File | What |
|---|---|
| `PROTOCOL.md` | pre-registered protocol (seed 29899 c1, plan `d22_tour.json`, `--stop-after 2`, levels, abort rules, analysis) |
| `bench.py` | launcher: gates, workers as separate `seq_tour.py` processes, `/proc` sampling, `os.wait4` peak RSS / CPU, `runs/<entry>/result.json` + `samples.jsonl`, `summary.json`, resume per entry |
| `run_bench.sh` | WSL wrapper (venv python, thread pins, `PYTHONPATH`), runs `analyse.py` after a successful run |
| `analyse.py` | speedup curve, efficiency, interval over repetitions, recommended c under a memory cap, G6 calendar |
| `tests/` | 34 tests: fake workers (`fake_worker.sh`, bash, no MuJoCo) for refusals, sampling, abort, timeout, resume; synthetic data for the analysis |

## Launch (user's WSL terminal, after the G4 PR2 pilot has ended)

`FACT`: the executor is the one in the tree you run from. Run it from a tree whose HEAD holds the executor the G6
estimate should describe (this branch is `main` `3b9dfaf` + D55; after merging D55, `main`).

```bash
tmux new -s d55                     # or prefix the run command with nohup
cd /mnt/c/dev/Rubiknetic_wt_g6_scaling
bash experiments/D55_scaling_bench/run_bench.sh --dry-run     # plan, estimate, blockers, memory; starts nothing
bash experiments/D55_scaling_bench/run_bench.sh               # the run; re-run the same line to resume
```

- **Estimate** (printed by `--dry-run`; `INFERENCE` from `ASSUMPTION`s, PROTOCOL §6): **3.5 / 4.5 / 6.3 h**
  (optimistic / middle / pessimistic scaling) for the registered design; `--reps 1` 1.8-3.2 h. Time cap 7.5 h.
- Refusals: exit 3 if a G4 runner or any `seq_tour` process is alive (the dry run on 2026-12-19 23:34 UTC listed the
  live PR2 runner, its spawned worker and its resource tracker, so the check works on the real process table);
  exit 4 if MemAvailable < 8 GB; exit 5 on a resume with a changed design / commit / executor / plan; exit 6 if
  another bench holds the folder.
- Results: `experiments/D55_scaling_bench/results/run1/` (`manifest.json`, `summary.json`, `analysis.json`,
  `runs/r<rep>_c<c>/{result.json,samples.jsonl,w*/}`). The executor's `.npz` arrays are deleted after reading
  (sizes kept) unless `--keep-arrays`.
- If the bench process is killed hard (SIGKILL), its workers keep running as orphans and the next start refuses;
  stop them with `pkill -f 'seq_tour.py.*d55_'`, then resume.
- Re-analyse with other memory figures:
  `python -B experiments/D55_scaling_bench/analyse.py experiments/D55_scaling_bench/results/run1 --mem-available-gb 11`.

## Tests

```bash
cd /mnt/c/dev/Rubiknetic_wt_g6_scaling
OMP_NUM_THREADS=1 PYTHONPATH=$PWD/src /home/fwdev/.venvs/rubiknetic/bin/python -B -m pytest -p no:cacheprovider \
  -o addopts="" -q experiments/D55_scaling_bench/tests
```

34 passed (2026-12-20, after the G4-block test; 33 on 2026-12-19; WSL Ubuntu-24.04, Python 3.12.3, pytest 9.2.0; one Python process, workers are
bash scripts).

## What has never run for real (as of 2026-12-19)

- **No benchmark entry, no `seq_tour.py` worker, no MuJoCo step** has been launched by this harness. The command
  line it builds (`default_worker_argv`) is unit-tested as a string only.
- The `/proc` sampler and `os.wait4` accounting ran only on bash test workers; the blocker scan and provenance
  (git HEAD, SHA-256s) ran read-only on the real machine; the analysis ran only on synthetic data.
- The 96.6 s window, the 0.068 planning RTF and every time figure are inferences from earlier records (D46, D42),
  not measurements of this harness.
