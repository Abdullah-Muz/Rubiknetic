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
| 2.1 specs | (since 2026-12-24 `s1p2_preflight.py specs`, which uses the solver rule of the stage; the command here refuses G6 seeds) `python -B experiments/D49_g6_offline/g6_pipeline.py spec --seed 52000 --kind random_moves --length 10 --offset 700000 --target 10 --out OUT_P2/specs/spec_752000.json` (and 52001, 52002); then `g6_pipeline.py verify` each | 5: exit 0, `verify` of one S0 spec OK. The three dev draws were **not** planned: their scrambles stay unseen until the G-7 row exists |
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
`compute_cap_h` 25, `per_solve_wall_cap_h` 8 (flag only, G-32 a), `min_free_mem_gb` 4.0, `workers` 1. (Draft v3.1 §6 replaced them: 60, 19 and 6.0.)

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

## 7. Update 2026-12-20: the final PR2 numbers (added; §1-§6 above are unchanged and predate them)

Nothing here is decided. The pilot still waits for the gate at the top (G4 signed off in some form), and the user's
G4 scope decision (options A fix, B c1-only, E revised check, D stop) is pending. Under option D the pilot does not
run at all (draft v1 requires G4 sign-off). Labels as above.

### 7.1 Inputs

- `FACT` (`RELIABILITY_UPDATE_PR2_FINAL.md`, summary and §4): PR2 ended FAIL 7/10; 4 operation failures in 265
  operations (1 tour-ending, 3 turn limit excesses); any failure 1.51 % [0.41, 3.82]; c1 tours 0/141, straddle tours
  4/124 (a post hoc split). Pooled with D10: 2.62 %.
- `INFERENCE` (that report, §4.1; independent op failures `ASSUMPTION`): projected solve success at the planner op
  counts of the cost-aware study (`COST_AWARE_SOLVE_STUDY.md`; 30 scrambles per length, development draws). "First"
  is the D49 stage solve, which is what the runner would execute today; "cost-chosen" is the P-205 (3) layer, still
  DEVELOPMENT and not in force. The 47.9 % / 56.8 % figures are the cost-chosen ones.
- `INFERENCE` (budget): wall, RSS, disk and compile per solve from the D48 / D10 budget model of `g6_runner.py`
  (per-op-kind simulated seconds, RTF 0.0837 quiet / 0.057 busy, 24.2-32.2 CPU-s per op compiled) applied to the
  study's mean handoff, carry and turn counts. Check: the same model gives 955 simulated s and 3.17 / 4.65 h for the
  S0 list's mean of 49.0 ops, as in the S0 dry run.

### 7.2 Scramble length for the first pilot: L_s = 8 or L_s = 10 (trade-off; no decision)

| Per solve | L_s = 8 | L_s = 10 |
|---|---|---|
| Ops incl. t0, first → cost-chosen (`FACT`, planner) | 39.0 → 37.3 (31-46) | 50.4 → 48.5 (41-57) |
| Success at PR2 1.51 %, first / cost-chosen [cost-chosen at the CP ends] | 55.3 % / **56.8 %** [23.6, 85.7] | 46.5 % / **47.9 %** [15.3, 81.8] |
| Pooled PR2 + D10 2.62 %, cost-chosen | 37.3 % | 27.6 % |
| Option B view: c1 at its one-sided 95 % upper bound 2.10 % (0/141; no point estimate exists) | 45.4 % | 35.8 % |
| Option E view: tour-ending failures only, 0.38 % | 86.9 % | 83.2 % |
| Option A view | unknown: the fixed executor's rate exists only after its own pilot | same |
| P(all 3 pass) / P(≥ 1 of 3) at the cost-chosen PR2 point | 18.3 % / 91.9 % | 11.0 % / 85.9 % |
| Wall, one process, quiet / busy (first; cost-chosen) | 2.51 / 3.69 h (2.42 / 3.55 h) | 3.25 / 4.78 h (3.14 / 4.61 h) |
| Compile per plan (first) | 0.26-0.35 CPU-h | 0.34-0.45 CPU-h |
| Peak RSS (first) / disk | 718-892 MiB / ≈ 36 MB | 778-1,003 MiB / ≈ 46 MB |
| Specs prepared | none at L_s = 8 | the 10 S0 specs (Part 1) are L_s = 10; Part 2's dev specs are not drawn yet |

For **L_s = 8** (`INFERENCE`): about 9 points more chance per solve; about 23 % less machine time per solve; a first
PASS (the first real end-to-end PASS record through runner, verdict and re-scorer) is more likely in a small N.

For **L_s = 10** (`INFERENCE`): it is the stage-S length that G-2's recommendation (c) names and that Part 1 compiles,
so Part 1 and Part 2 would measure the same length and nothing has to be extrapolated from 8 to 10; the R10
bit-for-bit check runs on a longer op sequence (48-50 ops against 37-39), closer to stage R's 90-100; the S0 budget
numbers already exist for it. Choosing L_s = 8 for the pilot only is a pilot deviation from the G-2 recommendation;
choosing it for stage S would change G-2's L_s (and "nontrivial" stays the user's call either way).

Common to both (`INFERENCE`): the 9-point gap is small next to the interval of either figure (15-82 % against
24-86 %), and a pilot of 3 cannot tell the two apart; with 3 solves the exact 95 % interval of k/3 is at least
0.71 wide in every case (0/3: 0-0.71; 1/3: 0.01-0.91; 2/3: 0.09-0.99; 3/3: 0.29-1.00). The length choice is
therefore about what the pilot should measure (the planned stage-S length, or the best chance of a first PASS), not
about the rate it will estimate.

### 7.3 How many solves (no decision)

Machine time counts the solves plus the one R10 re-run (G-24, one per stage), at c = 1, first-solution op counts;
compile counts the Part 2 plans only (Part 1 is the separate 3.2-4.3 CPU-h compile of the 10 S0 specs).

| N | Expected passes, L_s = 8 / 10 (cost-chosen, PR2 point) | P(0 passes), 8 / 10 (same) | P(0 passes) at the pessimistic CP end, 8 / 10 | Wall quiet / busy, L_s = 8 | Wall quiet / busy, L_s = 10 | Part 2 compile, 8 / 10 |
|---|---|---|---|---|---|---|
| 3 | 1.70 / 1.44 | 8.1 % / 14.1 % | 44.6 % / 60.8 % | 10.0 / 14.8 h | 13.0 / 19.1 h | 0.8-1.0 / 1.0-1.4 CPU-h |
| 5 | 2.84 / 2.40 | 1.5 % / 3.8 % | 26.0 % / 43.6 % | 15.1 / 22.1 h | 19.5 / 28.7 h | 1.3-1.7 / 1.7-2.3 CPU-h |
| 10 | 5.68 / 4.79 | < 0.1 % / 0.1 % | 6.8 % / 19.0 % | 27.6 / 40.6 h | 35.8 / 52.6 h | 2.6-3.5 / 3.4-4.5 CPU-h |

- Every row fits the proposed caps (G-11: S2-S3 ≤ 60 machine-h; compile ≤ 9 CPU-h) except that N = 10 at L_s = 10
  busy (52.6 h) leaves little margin (`INFERENCE`).
- §1 proposes N = 3. The old §6 arithmetic (D10's 5.17 % per op: 7.4 % per solve, P(≥ 1 pass in 3) ≈ 21 %) is
  superseded by the PR2 figures above: P(≥ 1 pass in 3) ≈ 86 % (L_s = 10) or 92 % (L_s = 8) at the point
  (`INFERENCE`). The pilot's purposes in §1 (first records, R10 determinism, measured cost) do not need more than 3;
  N = 5 raises the expected passes from 1.4-1.7 to 2.4-2.8 and cuts P(0 passes) to 1.5-3.8 %; N = 10 is a small
  stage S, not a pilot.
- §6's "do not continue" line (an observed per-op rate above 3 × D10's 5.17 %) was written at D10's rate. At PR2's
  1.51 % the same multiple would be 4.5 %. Which reference applies is not changed here (`PROPOSAL` for the user: state
  it against PR2, or against the option-A pilot's rate if option A is chosen).

### 7.4 What the G-29 futility rule does at these rates

G-29 (DECIDED, P-202: b, m = 1; scored lists only, P-204 (4)(a)) lets a scored stage R start only after a stage-S run
with ≥ 1 PASS. The S1 pilot is a preparation (smoke) run, so the rule does not bind it. For the later scored stage S
(N_S proposed 10-20 under G-5 / G-11), the chance that stage S gives 0 PASS and stage R is abandoned (`INFERENCE`):

| Per-op rate (cost-chosen) | L_s = 8; stage-S size 10 / 14 / 20 | L_s = 10; stage-S size 10 / 14 / 20 |
|---|---|---|
| PR2 point 1.51 % | < 0.1 % / < 0.1 % / < 0.1 % | 0.1 % / < 0.1 % / < 0.1 % |
| Pooled 2.62 % | 0.9 % / 0.1 % / < 0.1 % | 4.0 % / 1.1 % / 0.2 % |
| PR2 CP upper end 3.82 % | 6.8 % / 2.3 % / 0.5 % | 19.0 % / 9.8 % / 3.6 % |

`INFERENCE`: at the PR2 rate the m = 1 rule almost never stops stage R; it stops it with a fair chance only if the
true rate is near the pessimistic end of the PR2 interval or worse. It guards against a broken executor, not against
a low stage-R success rate (uniform states project to 25.7 %, cost-chosen, at the PR2 point). This is a description of
a decided rule, not a proposal to change it.

## 8. Update 2026-12-22: c1 receives only (P-209..P-212; §1-§7 above are unchanged)

`FACT` (DECISION_LOG on `main`): G4 round 3 (PR3) runs PR2's controller with c1 receives only; a G4 pass carries
"(c1 one-layer receives only, narrowed after PR2)" (P-211 (b)). The pilot therefore runs with hold c1 for every
solve (the D53 trial-list builder now writes `g6_runner.DECLARED_HOLD`, option-B patch 0003), and waits for a PR3
pass and the G4 freeze instead of "G4 signed off in some form"; if PR3 fails it does not run (P-210 (2)).
`INFERENCE`: the planning rate is PR2's c1 exposure, 0/141 operations, which gives ranges only
(`PHASE_6_G6_PREREGISTRATION_DRAFT_v2.md` §6.4, `results/reliability_c1_2026-12-22.json`). At L_s = 10 with 3 solves:
P(≥ 1 PASS) 94.4 % (uniform prior) to 97.9 % (Jeffreys), expected passes 2.21-2.58; at L_s = 8, 96.6-98.7 %. The
§7.2 / §7.3 trade-offs are unchanged in kind: 3 solves at L_s = 10 stays the proposal (register S1-1, S1-2), and the
§6 "do not continue" reference is restated in the register as S1-3 (`G6_OPEN_DECISIONS.md` §1.1).
