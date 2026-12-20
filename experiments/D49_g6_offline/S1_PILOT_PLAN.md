# S1 short-scramble pilot plan (DRAFT; PROPOSAL; not approved; nothing here has run on MuJoCo)

**Gate.** This is the first real G6 activity *proposed* for after G4 sign-off. It may start only when all hold:

1. **G4 signed off** (a DECISION_LOG row) and its freeze commit known; P-201's post-PR2 queue finished (D36 report,
   P-200 verdict, merges, D-3 smoke tours, D45 stage 0); one MuJoCo job at a time.
2. The decisions of `G6_DECISIONS_SHEET.md` **section A** (G-12, G-25, G-2, G-4, G-19, G-20, G-11 S1 cap) for Part 1,
   and **section B** (G-9, G-33, G-32, G-7, G-13, G-14, G-10, G-11 S2-S3 cap) for Part 2, each logged.
3. A user approval row for the machine time of each part (the launcher checks Part 1's row, `--approval P-NNN`).
4. The tool gaps of §2 closed, each reviewed and tested. Labels: `FACT`, `INFERENCE`, `ASSUMPTION`, `PROPOSAL`.

## 1. What the pilot is (`PROPOSAL`)

- **Part 1, S1 compile (feasibility only).** Compile the 10 prepared stage-S plan specs (L_s = 10, draws
  938000-938009, registered "offline planning only"; these plans are never simulated for G6, review IR-9) with the
  prepared launcher. Purpose: the first measurement of compile time, failure rate and memory at solve length
  (46-55 ops; never compiled so far).
- **Part 2, three short-scramble solves.** N = 3 trials, fixed in advance, from the development sub-block
  52000-52002 of the proposed block (draws 752000-752002, G-7 option (iii): `runner_seeds` after sign-off), stage S,
  through the G6 runner at c = 1 (smoke mode, unscored, labelled "G6 preparation", G-14), then the R10 re-run of the
  one trial the fixed rule selects (G-24), then the verdict and the combined verdict. Purpose: the first G6 records,
  the first check that a ~50-op solve re-runs bit for bit, and measured wall / memory / disk per solve.
- Not in the pilot: stage R, any registered block, an S2 partial solve (G-13: `seq_tour.py` command line; it needs a
  seed inside `SEEDS_OK`, so it cannot use 52000-52099 without option (iv); decide under G-7 / G-13 whether S2
  precedes Part 2).

## 2. Tool gaps to close first (`FACT`, code at HEAD)

| # | Gap | Evidence | Needed |
|---|---|---|---|
| T-1 | The runner has no real path | `REAL_EXECUTION_ENABLED = False`; a real start raised "real execution path not wired in D49" (until the D53 merge, below) | wire `SeqTourG6Executor` into `execute` (`REAL_EXECUTOR_INTEGRATION.md` §2) after sign-off; tests |
| T-2 | No pin of the G4 freeze | dirty-tree check only (G-33 b) | G-33 a: record the freeze commit, refuse otherwise; re-run `test_d49_adapter_contract.py` there |
| T-3 | The S1 launcher pins the 10 S0 spec hashes | `s1_compile.sh` R7 | Part 2's 3 new specs: an approved launcher variant with their hashes, or `g6_compile.py --confirm-compile` (it checks other G4 jobs itself) |
| T-4 | No command builds a G6 trial list for dev seeds from compiled plans | `s0_dryrun.py` builds lists only for "S0 offline" registry rows | a small builder (trial fields, plan / spec / summary hashes, config with `compute_cap_h`, `per_solve_wall_cap_h`, `seed_guard = "runner_seeds"`) with tests |
| T-5 | 52000-52099 not registered | `seed_audit.REGISTRY` has no G6 block | G-7 row; `seed_audit.py check` re-run and committed |
| T-6 | Adapter never checked on a current-executor record | D10 records predate D42 (`carry_logs` missing) | one current-executor record through `contract_report` (`REAL_EXECUTOR_INTEGRATION.md` §5) |

2026-12-20 (branch `g6-s1-tools` merged into `g6-offline-tools`): each gap T-1..T-6 has a D53 tool (`experiments/D53_g6_s1_tools/README.md` §1). Patches 0002, 0001 and 0003 are applied: the two D53 package modules are in `CODE_FILES`, and `g6_exec.py smoke` / `scored` and `g6_rerun.py run` take `--approval` and, past the unchanged `REAL_EXECUTION_ENABLED` refusal, go through the D53 gates (approval row, G4 freeze pin, real adapter). `REAL_EXECUTION_ENABLED` stays False, so every real start is still refused. Patch 0004 (T-5 registry rows, status reserved, block tag G6-dev-52000) is not applied: it waits for G-7. These gaps are closed in code only: nothing has run for real.

## 3. Commands and their fake-mode dry run (recorded 2026-12-19)

Every command below was run in the mode that is safe today by `s1_pilot_dryrun.sh` (one process at a time, about
50 s wall in WSL, no MuJoCo, no compile, no simulation); transcript: `s1_pilot_dryrun/transcript_2026-12-19.txt`
(paths shortened to `<worktree>` / `$OUT`). `OUT_S1`, `OUT_P2` are new, empty folders outside git.
2026-12-20 (D53 F-4): the Part-2 commands carry `--base OUT_P2` (the trial list's spec and plan paths are relative to it). With or without `--base`, the command-line tools now use the repository's attempt registry (`G6_RUN_ATTEMPTS.jsonl` under `experiments/D49_g6_offline/results/` of the worktree), never one under `--base`; `--attempt-registry` names another one (the fake-mode steps 8, 11a, 11b, 12, 14 and 15 of `s1_pilot_dryrun.sh` point it at their synthetic folder). The 2026-12-19 transcript predates this change.

| Step | Real command (WSL, worktree root, `PYTHONPATH=src`, `OMP_NUM_THREADS=1`) | Fake-mode run (transcript step: exit, result) |
|---|---|---|
| 1.1 S1 compile | `bash experiments/D49_g6_offline/s1_compile.sh --approval P-NNN --confirm-compile OUT_S1` | 1: exit 2, refusal R1 without `--confirm-compile`; 2: exit 2, refusal R2 for an unknown approval (stops before the PILOT_DONE check); 3: exit 0 in a FAKE checkout with a fake G6 row and a fake compile command (the launcher's test-only path) |
| 1.2 its preflight | `python -B experiments/D49_g6_offline/g6_compile.py --dry-run --specs <10 S0 specs> --keep OUT_S1/plans --out OUT_S1/summary.json --workers 3` (run by 1.1) | 4: exit 0, 10 plans, 480 ops, 3.23-4.29 CPU-h, 1.26-1.68 h wall on 3 workers, RSS about 1.98 GB, no problem |
| 2.1 specs | `python -B experiments/D49_g6_offline/g6_pipeline.py spec --seed 52000 --kind random_moves --length 10 --offset 700000 --target 10 --out OUT_P2/specs/spec_752000.json` (and 52001, 52002); then `g6_pipeline.py verify` each | 5: exit 0, `verify` of one S0 spec OK. The three dev draws were **not** planned: their scrambles stay unseen until the G-7 row exists |
| 2.2 compile | `g6_compile.py --dry-run ...` then `g6_compile.py --specs <3 specs> --keep OUT_P2/plans --out OUT_P2/compile_summary.json --workers 3 --confirm-compile` (or the T-3 launcher) | 4 (same driver, `--dry-run`) |
| 2.3 trial list | T-4 builder (no command today) | 10: the synthetic D10 list (compiled FIXTURE plans) stands in |
| 2.4 runner dry run | `python -B experiments/D49_g6_offline/g6_exec.py smoke --trials OUT_P2/trials.json --base OUT_P2 --out OUT_P2/run --dry-run` | 6: exit 0 (skeleton, uncompiled list, budget 31.7 / 46.5 h for 10); 7: exit 2, the runner refuses an uncompiled list (correct); 12: exit 0 on the compiled fixture list (dry-run report, `real_execution_enabled: false`) |
| 2.5 run | `python -B experiments/D49_g6_offline/g6_exec.py smoke --trials OUT_P2/trials.json --base OUT_P2 --out OUT_P2/run --workers 1` | 8: exit 2, refused (`REAL_EXECUTION_ENABLED = False`) |
| 2.6 verdict | `python -B experiments/D49_g6_offline/g6_exec.py verdict --out OUT_P2/run --trials OUT_P2/trials.json --base OUT_P2 --keep` | 10: exit 0, FAKE executor end to end in process (runner bookkeeping, verdict, re-scorer, combined REPORTED, 2/6); 11a: exit 4, the CLI form on that folder is INVALID as expected (its synthetic manifest commit is not a git commit) |
| 2.7 R10 | `python -B experiments/D49_g6_offline/g6_rerun.py select --trials OUT_P2/trials.json`; `... run --out OUT_P2/run --rerun-out OUT_P2/r10 --trials OUT_P2/trials.json --base OUT_P2`; `... compare` (same arguments) | 9, 13: exit 0, one trial per stage by SHA-256 rank; 14: exit 2, re-run refused (`REAL_EXECUTION_ENABLED = False`); 15: exit 4, compare without a re-run folder = NOT_REPRODUCED |
| 2.8 combined | `python -B experiments/D49_g6_offline/g6_combined.py --out OUT_P2/run --trials OUT_P2/trials.json --base OUT_P2 --rerun-out OUT_P2/r10` | 11b: exit 4, INVALID as in 11a (synthetic commit) |

## 4. Machine time, memory, disk (`INFERENCE` unless marked; all extrapolated from six-move D10 tours)

| Item | Estimate | Source |
|---|---|---|
| Part 1 compile, 10 plans (480 ops) | 3.23-4.29 CPU-h; 1.26-1.68 h wall on 3 workers; about 1.98 GB RSS (3 × `COMPILE_RSS_GB = 0.66`) | README:455; transcript step 4; `CPU_S_PER_OP` 24.2-32.2 s per op (D48 §1.1, 3 compile summaries, `FACT`) |
| Part 2 compile, 3 plans (≈ 147 ops) | ≈ 1.0-1.3 CPU-h; ≈ 0.4-0.5 h wall on 3 workers | 147 × 24.2-32.2 s |
| One stage-S solve, one process | 2.97-3.46 h quiet / 4.36-5.08 h busy | README:457 |
| 3 solves at c = 1 + 1 R10 re-run | ≈ 11.9-13.8 h quiet / 17.4-20.3 h busy | 4 × the line above |
| Peak RSS per tour | 754-1,034 MiB; the runner's memory gate asks peak + in-flight growth + `MEM_FLOOR_GB = 2.0`, i.e. ≈ 3.0 GB free at c = 1 | README:458; `g6_exec.memory_threshold_gb` (`FACT`, code) |
| Disk per solve | 42-49 MB (≈ 0.2 GB for 4 records) | README:459 |
| **Whole pilot** | ≈ 4.2-5.6 CPU-h of compile + ≈ 14-16 h quiet / 19-22 h busy wall | sums of the above |

Within the proposed caps (G-11): compile ≤ 9 CPU-h, S2-S3 ≤ 60 machine-h. Proposed runner config for Part 2:
`compute_cap_h` 25, `per_solve_wall_cap_h` 8 (flag only, G-32 a), `min_free_mem_gb` 4.0, `workers` 1.

## 5. Stop rules (fixed before the start; `PROPOSAL`)

- **S-1** Any refusal of the launcher, compiler or runner: stop; fix the cause; nothing is retried around a refusal.
- **S-2** Part 1 reading per G-25 (code: `S1_PASS_RULE = "all"`): any plan that fails to compile or fails the G6
  gate means RCA, and Part 2 does not start.
- **S-3** Part 1 above 9 CPU-h, or measured CPU per op outside 24.2-32.2 s by more than 50 %: stop and re-estimate.
- **S-4** Part 2: integrity INVALID, RERUN_REQUIRED, a harness exception, a begun trial without a record, any H3 /
  hidden-reset finding, an out-of-memory kill or a memory-gate refusal: stop after the current trial; RCA. An R10
  mismatch makes the run INVALID (G-24 (iii), decided P-202). A cube-state discontinuity is not a stop by itself: the
  solve fails and the run is flagged for review (G-28 c, decided P-202); its RCA follows the pilot.
- **S-5** A solve over `per_solve_wall_cap_h` (flag only, G-32 a): let it finish, then stop and re-budget.
- **S-6** The runner stops itself before a trial whose busy estimate would cross `compute_cap_h`.
- **S-7** N = 3 is fixed; a failed solve is **not** a stop reason (no outcome-dependent stopping). The R10 trial is the
  one the fixed rule selects, whatever its outcome; if it left no record, G-24 (iv) applies.
- **S-8** Any other MuJoCo job (P-201): the launcher and the compile driver refuse; the runner is not started.

## 6. What would justify continuing (to stage-S preparation at scale, block P; `PROPOSAL`)

Continue only if **all** hold:

1. Part 1 reads PASS under the G-25 option chosen (every plan compiles and passes the G6 gate under option a).
2. Every Part 2 record is complete and the run is VALID: integrity clean, primary and re-scorer agree (combined
   REPORTED), and the R10 trial is **REPRODUCED bit for bit** (the first evidence that a ~50-op solve is
   deterministic; the whole R10 design rests on it, `ASSUMPTION` until then).
3. Measured CPU per op, wall per solve, peak RSS and disk per solve within 1.5 × of §4 (otherwise re-budget first).
4. The adapter contract holds on these current-executor records (T-6; `carry_logs` and the D42 fields mapped).

**A pass is not required to continue the tooling path.** At D10's per-op rate (6/116 = 5.17 %) a 49-op solve
succeeds with ≈ 7.4 %: expected 0.22 passes in 3, P(≥ 1 pass) ≈ 21 % (`INFERENCE`, brief §7.2 arithmetic). A 0/3
result is expected, reported with its reasons, and does not stop this pilot; whether stage R may follow is G-29
(decided P-202: only after ≥ 1 stage-S pass; the runner refuses a scored stage-R start otherwise). Every report of this
pilot also states that the design does not meet the G6 gate as written (G-31, decided P-202). **Do not continue** to any larger stage if item 2 fails (RCA of
determinism or scoring), or if the observed per-op failure rate is clearly worse than D10's (e.g. above 3 × 5.17 %):
then the limit is executor reliability, which is a G4 question, not more G6 machine time.
