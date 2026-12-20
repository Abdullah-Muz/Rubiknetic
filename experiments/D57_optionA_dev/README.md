# D57: option-A development harness (UNSCORED, PROPOSAL; branch g4-optionA-dev only; NOTHING RUN IN MUJOCO)

P-208 (3): option A's fix is developed in parallel, on development seeds only. This folder lets a candidate fix be
tried within about a day once the D51 replays name the dominant cause. Start with `DECISION_TABLE.md`.

| File | What |
|---|---|
| `DECISION_TABLE.md` | replay outcome → first candidate; development pass/fail rules; seeds; flag-OFF evidence and the regression command (not run) |
| `opta_hooks.py` | A1, A2, A4 behind `seq_tour.OPTA` (default `None`); pure helpers and the force basis |
| `seq_tour_dev.py` | one tour with a candidate on (`--candidate off` = seq_tour.main exactly); refuses non-development seeds, faults, outputs under E9, the runner environment |
| `dev_compile.py` | A5 / A3p plans; `--candidate off` = compile_batch's code path with PR2's settings; offline coverage mode |
| `dev_eval.py` | the pre-stated rules, ON vs OFF on the same seeds |
| `dev_seeds.py` | blocks D1 29875-29880, A1S 29881-29886, D2 29887-29898 |
| `flag_off_identity.py` | static proof that `seq_tour.py` with `OPTA None` is the PR2 controller byte for byte (result in `results/`) |
| `run_candidate.sh` | launcher: one job at a time, memory and process guards, resumable |
| `test_*.py` | 98 tests with fakes (no MuJoCo) |

Controller change on this branch (`experiments/D28_g4_planner/seq_tour.py`): one module line `OPTA = None` and nine
`if OPTA is not None:` insertions (20 lines). Nothing else in the repository's 2276c24 blob table differs.
Run outputs go to `out/` (git-ignored).
