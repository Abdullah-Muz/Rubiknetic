# D57: option-A development harness (UNSCORED, PROPOSAL; branch g4-optionA-dev only; NOTHING RUN IN MUJOCO)

P-208 (3): option A's fix is developed in parallel, on development seeds only. This folder lets a candidate fix be
tried within about a day once the D51 replays name the dominant cause. Start with `DECISION_TABLE.md` (revision 1,
answering `REVIEW_OPTA_INDEPENDENT.md`; responses in `REVIEW_OPTA_RESPONSES.md`).

| File | What |
|---|---|
| `DECISION_TABLE.md` | replay outcome → order of candidates; development pass/fail rules; seeds and the D2 rule; sweeps; flag-OFF evidence and the regression command (not run); changelog (§6) |
| `decide.py` | §3 as code: gates, one governing row per event, the fixed cross-event order (review M3) |
| `opta_hooks.py` | A1, A2, A4 behind `seq_tour.OPTA` (default `None`); pure helpers and the force basis |
| `seq_tour_dev.py` | one tour with a candidate on (`--candidate off` = seq_tour.main exactly); refuses non-development seeds, A1S seeds except for A1 / A4, faults, outputs at or under this worktree's or the main tree's E9, the runner environment |
| `dev_compile.py` | A5 / A3p plans; `--candidate off` = compile_batch's code path (`_one`) with PR2's settings; offline coverage mode |
| `dev_eval.py` | the pre-stated rules, ON vs OFF on the same seeds, events matched by plan identity (review M6); held-out status per record (M5) |
| `sweep.py` | the A1 / A4 sweeps on A1S: per-seed stop with an in-scope turn (A4), pre-stated cell selection (review M1) |
| `dev_seeds.py` | blocks D1 29875-29880, A1S 29881-29886 (A1 and A4 sweeps), D2 29887-29898 (reused development seeds, not held out) |
| `flag_off_identity.py` | static proof that `seq_tour.py` with `OPTA None` is the PR2 controller byte for byte (result in `results/`); optional `--manifest` artifact sha256 check (m12) |
| `run_candidate.sh` | launcher: one job at a time, a machine-wide lock shared with `tools/after_pilot_queue.sh`, memory and process guards, code version per job, resumable |
| `NOTE_FOR_QUEUE_BRANCH.md` | what the queue side (branch `g4-pr2-rca`, not edited here) could add for the shared lock |
| `opta_evidence.py`, `results/opta_evidence_2026-12-22.json` | records only (2026-12-22): per PR2/D10 failure and near event, what each candidate would have had to change; A5 excluded-turn counts; A3p receive changes in the 20 compiled plans (planner only, MuJoCo import blocked); timing basis; `decide.py` scenarios |
| `OPTION_A_PLAN_AFTER_PR3.md` | ranked development plan for after PR3 (PROPOSAL): steps, seed blocks, machine time, the unchanged pass lines, what the replays could overturn |
| `test_*.py` | 146 tests (+ 7 in `test_d57_opta_evidence.py`) with fakes (no MuJoCo) |

Controller change on this branch (`experiments/D28_g4_planner/seq_tour.py`): one module line `OPTA = None` and nine
`if OPTA is not None:` insertions (20 lines). Nothing else in the repository's 2276c24 blob table differs.
Run outputs go to `out/` (git-ignored).
