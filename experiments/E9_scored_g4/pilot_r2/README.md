# G4 pre-freeze pilot, round 2 of at most 2 (UNSCORED; authorised by P-196, launched 2026-12-18)

> **Current status:** see "Status 2026-12-18" at the end of this file. Authorised by P-196 (option C), counting rule
> and failure path by P-199; inputs committed in `420fdef` (12/12 plans, `check_plans` 0 failing, 21 E_z releases
> in 28151-28160, so no top-up; `trials.json` 10 tours); the launcher logged head `2276c24` at 2026-12-18T20:33:15Z.
> The text below is the 2026-12-12 proposal, kept as written; its "not authorised", "nothing committed" and
> "placeholder" statements are superseded.

**Status: `PROPOSAL`, prepared 2026-12-12 against `main` `47b25e3` by static reading, read-only git and JSON-only
scripts (no MuJoCo, no simulation, no compile, no git write).** Nothing in this folder is committed. The seed list and
the pilot size are **placeholders until the user decides them** (runbook N6). Labels as `CLAUDE.md`: `FACT`,
`INFERENCE`, `PROPOSAL`.

## Purpose and decisions it rests on

- `FACT` P-193: the D10 pilot (28145-28150, run code `e3fa63b`) is a negative pre-freeze feasibility result (2 of 6
  tours passed; three A7d false "drop suspected" stops on the A-from-above A->B release E_z; one carry loss from a
  compiler 2*pi J3 wrap mismatch). It is **round 1 of at most 2** (P-193 (e)); every pilot is reported.
- P-193 (b): D10 seeds and every D40/D41 seed are development data; this pilot uses a **fresh, disjoint seed range
  committed before it runs**. P-193 (d): the zero-diff base moves to **this pilot's commit**.
- P-193 (c), P-194, P-195: the carry fixes P1 (compiler continuity, 0.2 rad), P2 (executor start guard, carry speed
  caps), P4 (carry-loss rule, A-empty), the memory fixes F1/F2, and (pending N4/N5) the A7d change must be in the code
  this pilot runs. Plans compiled before P1 are not used (P-195).
- P-188 G-1 c: plans are compiled with the 10 mm carry stand gate and rank 8 out of the allowed set
  (`compile_batch --k 8 --exclude-ranks 5,6,8`). P-188 O-2: the pilot is closed only by a D36 `COMPLETE` run state.
- What this pilot is for (`INFERENCE`, research brief §E, Leon et al. 2011): feasibility of the code to be frozen on
  draws nobody has seen, not an estimate of the scored success rate. Its records also fill revision 3's `PILOT`
  markers (D8 outcome, memory, wall time) as "the pilot of record".

## Seed audit (`FACT`, 2026-12-12)

Method: a scan of every file name in the main tree and 13 worktrees, of every text file < 3 MB in the main tree
(content, whole-number tokens), `git grep` of every local branch for 28151-28199 and draws 528151-528199, and a
file-name search of `Rubiknetic_private_handoff` and the three G3 worktrees; then the hits were read by hand.

| Seeds | Use (evidence) |
|---|---|
| 29875-29899 | all used: D26 development reserve (`D26_handoff_pilot/dev_runs*`, `tour_dev*`, `turn_dev*`; 29899 also the bitwise regression seed of p184/p185/s4 and P-194); P-180 "29875-29899 all used" |
| 28100-28119 | D26 step 1-2 records (`D26_handoff_pilot/pilot_next`), P-174 |
| 28120-28123 | D26 step 2 tours (`pilot_tour`), P-175/P-176 |
| 28124-28127 | P-177 step-3 pilot (`turn_pilot`) |
| 28128-28129 | P-179 3c tours (`seq_dev/c3`, plans `dev/seq_178000`, `seq_178046`); 28129 also the p184/p185 regressions |
| 28130-28134 | fault development (`seq_dev/faults`, `p184`, `p185`; plans `dev/seq_178000`) |
| 28135-28144 | fault pilot (`seq_dev/faultpilot`; plans `batch/seq_178001`-`178011`, `results/faults/pilot_selection.json`); 28135/37/39/41/43 also named for the P-188 D-3 smoke tours |
| 28145-28150 | D10 pilot (`pilot_d10/`, plans `pilot_d10/seq_5281xx`), D40 RCA, D41 replays (R1 s28148, R2 s28150, R2c s28147, R3 s28149) |
| **28151-28199** | **never used**: no record, log, plan, trial list or manifest names them; no compiled draw 528151-528199 (or 529151+, r = 1) exists |

Hits for 28151-28199 that are not seed uses (read by hand): `range(28145, 28151)` (exclusive end) in
`pilot_d10/make_trials.py`, `test_fill_rev3_pilot.py`, `tools/test_post_pilot_check.py`; the text "28151-28199" in
`PREREG_REV3_CANDIDATE.md`; "28128-28199"/"28100-28199" range text (DECISION_LOG P-174/P-180, `SEEDS_OK`, proposals);
G3 training CSVs (times 28154.3, 28185.8; step 28192); a SHA-256 substring (…a15d28162c…) in two G3 episode files.

Seed-to-plan mapping (`FACT`): since P-183 the plan of tour seed s is draw s + 500000 + 1000 r
(`run.py` `DRAW_OFFSET`, `DRAW_STEP`; 28145 -> `seq_528145`). Before P-183 tour seeds and plan draws were independent:
3c, fault development and fault pilot tours used D28 planning draws 178000-178099 (`results/compiled/{dev,batch}`),
chosen by `select_dev.py` / `select_faultpilot.py`. Draws 178xxx are offline planner draws, not tour seeds.

**Free set in the guard ranges: 28151-28199 (49 seeds). 29875-29899: none free.** All 49 lie inside
`seq_tour.SEEDS_OK` (`(29875, 29899), (28100, 28199)`, `seq_tour.py:72`), so no controller-path guard change is needed;
they lie inside the unscored development block of P-174/P-180, which was approved for development use but never
simulated in this range. Whether that counts as "fresh" under P-193 (b) is the user's call (cand. §3.4). They are
disjoint from the scored block 33000-33999 and its draws 533000-533999, and from the G3/B1c reserved ranges.
`INFERENCE`: replacement draws r >= 2 of these seeds (530151+) would repeat scrambles of the 5301xx draw space that G2
used near 530320-530339; harmless (a scramble, not a tour seed) and unlikely to be needed.

## Size (`PROPOSAL`; the user decides)

Inputs (`FACT` unless marked): gated plans have about 17 handoffs (D10 mean 14.33 + 2.69 from the gate, D35; the two
D39 gated plans have 18), about half A->B; E_z A->B releases (b_receive whose A grasp is `n+z`, A from above; the
static rule matches D40's recorded A approach on all 34 D10 A->B rows) average 1.89 per plan over the 100 batch plans
(histogram 0:7, 1:26, 2:42, 3:21, 4:4); 3 of the 8 executed D10 E_z releases fired A7d. D10 full tours took 500-544
simulated s; wall 12 s per simulated s on a quiet host, 17-18 s busy (D36 report). `INFERENCE`: a full gated tour is
about 560-600 simulated s, i.e. about 1.9-2.0 h quiet, 2.7-3.0 h busy. A gated compile takes 16-20 min per plan per
process, 659 MB (D39, D42); 3 workers.

What n tours can show (`INFERENCE`; one-sided 95 % bound with zero failures, 1 - 0.05^(1/n); handoffs within a tour
are correlated, so the handoff rows are optimistic):

| | 6 tours | 10 tours | 12 tours (10 + E_z floor) |
|---|---|---|---|
| tour failure bound if 0/n fail | 39 % | 26 % | 22 % |
| handoffs (~17/tour) and bound | ~102, 2.9 % | ~170, 1.8 % | ~204, 1.5 % |
| E_z releases and bound on A7d false alarm per E_z | ~11, 24 % | ~19, 15 % | >= 15 guaranteed, ~23, 12 % |
| P(0 E_z fires) if D10's 3/8 rate were unchanged | 0.6 % | 0.01 % | < 0.1 % |
| carries (~5/tour) and bound on P2/P4 false stops | ~30, 9.5 % | ~50, 5.8 % | ~60, 4.9 % |
| wall, one job, quiet / busy | ~12 h / ~17 h | ~20 h / ~29 h | ~24 h / ~35 h |
| compile, 3 workers | ~0.7 h | ~1.2 h | ~1.2-1.6 h |

What no size here can show: a scored success rate, a handoff failure rate below about 2 % (needs about 149
consecutive successes), or the A7d detection probability on real E_z drops (no E_z drop exists; that needs injected
faults, D43 item 3). Six tours would detect a still-present D10-sized E_z problem, but would bound a new false-alarm
rate only at about 24 %.

**Options.**
- **A. 6 consecutive tours (28151-28156)** — mirrors D10; about 12-17 h. Least machine time; weakest coverage of the
  fixed failure classes in the last allowed round.
- **B. 10 consecutive tours (28151-28160)** — about 20-29 h; representative (no selection), so its MEM, D8 and
  wall-time values serve the rev3 `PILOT` markers without caveat.
- **C. B plus a pre-stated E_z floor (recommended)** — compile 28151-28162 together; run 28151-28160; if those ten
  plans hold fewer than 15 E_z A->B releases in total, add 28161, then 28162, in that order, until the total is at least
  15 (at most 12 tours). The rule depends only on static plan content, is fixed before any compile, and is reported.
  About 20-35 h. Stratifying toward a geometry that failed is allowed in a pilot if stated in advance (it is a
  feasibility test, not an estimate; research brief §E and P3.3 ask that pilot draws be compared with the calibration
  distribution, so the E_z share is reported next to the batch's 28 %). Option C keeps B's representative core and
  only tops up the class the A7d change targets.

Not proposed: selecting the ten "hardest" plans from a larger pool (it would make the pilot unrepresentative for the
`PILOT` markers and invites the selection-after-viewing problem the provenance rule R10 discloses).

**Holds (`PROPOSAL`):** by seed parity, even c1, odd straddle (`--hold-rule parity`), the scored rule R4
(P-187 #12 a), so pilot tours are built like scored tours; D10 alternated by index (`--hold-rule index`). Either
balances holds on consecutive seeds. Experiment label `PR2` (pilot round 2; not `R2`, which is a D41 replay preset).

## Before launch (all required, in this order)

1. **Decisions (user, DECISION_LOG row):** seed list and size (N6), hold rule, kill-and-resume yes/no, whether
   28151-28199 count as fresh, A7d option (N4). Commit the row.
2. **Code merged** (runbook N2, N5, N7): `g4-carry-fixes` merged into `g4-prereview-fixes` only after the P-194
   regression (29899 c1 to handoff 5) is bit-identical (P-195); the A7d branch after N4; then the merge set into
   `main`, with tests. Controller paths may change until the pilot commit and not after it.
3. **Compile** on the merged `main` (user, foreground, WSL; nothing else running; `free -g` >= 4 GB available).
   Command below.
4. **Plan gate** (A, seconds, JSON only): `check_plans.py` must exit 0 (G1 binding, G2 `allowed` tag and 10 mm gate,
   G3 no rank 5/6/8 edge, G4 no 2*pi wrap mismatch at any A receive, G5 A-chain continuity <= 0.2 rad). It reports
   E_z, handoffs, carries and the wall model per plan (option C's floor is evaluated from its output). A plan that
   fails to compile takes the next draw (§3.3 (3), `--replace SEED=R:compile_failure`, listed in `skipped_draws`); a
   plan that compiles but fails the gate goes back to the user (a P1 defect, not a draw to skip).
   `FACT` (tested on existing plans): the gate flags D10's `seq_528149` (wrap J3 at ops 13/20, carry op 14 off by
   6.2832 rad, the s28149 loss) and `seq_528146` (wrap at op 28, no later A motion), passes D42's P1 recompiles of
   528145 and 528149, and flags D39's gated pre-P1 `seq_528146` (three wraps, three carry discontinuities).
5. **Trial list:** `make_trials.py` (below); then `run.py smoke --trials ... --dry-run`.
6. **Commit** `trials.json`, `plan_check.json`, the plans `D28_g4_planner/results/compiled/pilot_r2/`, the compile
   summary and log, this folder. That commit (HEAD at launch, logged by the launcher) is the zero-diff base (P-193 (d)).
7. **Tool defaults:** D36 `report.py`, `tools/post_pilot_check.py` and `fill_rev3_pilot.py` default to `pilot_d10`;
   pass this folder explicitly (commands below); `fill_rev3_pilot.py`'s output guard covers `pilot_d10/` only
   (runbook step 8, a small pending change).

## Commands

Compile (option C seeds shown; replace by the approved list):

```bash
cd /mnt/c/dev/Rubiknetic/experiments/D28_g4_planner && free -g
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
~/.venvs/rubiknetic/bin/python -B compile_batch.py \
    --seeds 528151,528152,528153,528154,528155,528156,528157,528158,528159,528160,528161,528162 \
    --k 8 --exclude-ranks 5,6,8 --allowed-tag k8-x568-sg10 --workers 3 \
    --keep results/compiled/pilot_r2 --out results/compile_pilot_r2_k8x568.json \
    --note "G4 pre-freeze pilot round 2 (P-193 (b),(e)); allowed = run + greedy ranks 1-4,7; 10 mm carry stand gate (P-188 G-1 c); P1 continuity 0.2 rad (P-195)" \
    2>&1 | tee -a results/compile_pilot_r2.log
echo "compile exit ${PIPESTATUS[0]}"
```

Gate and trial list (repo root):

```bash
cd /mnt/c/dev/Rubiknetic && P=~/.venvs/rubiknetic/bin/python
$P -B experiments/E9_scored_g4/pilot_r2/check_plans.py --seeds 28151-28162 \
    --plans experiments/D28_g4_planner/results/compiled/pilot_r2 --out experiments/E9_scored_g4/pilot_r2/plan_check.json
# then, with the seeds option C's floor selected (e.g. 28151-28160):
$P -B experiments/E9_scored_g4/pilot_r2/make_trials.py --seeds 28151-28160 \
    --plans experiments/D28_g4_planner/results/compiled/pilot_r2 --exp PR2 --hold-rule parity \
    --out experiments/E9_scored_g4/pilot_r2/trials.json
$P -B experiments/E9_scored_g4/run.py smoke --trials experiments/E9_scored_g4/pilot_r2/trials.json \
    --smoke-dir experiments/E9_scored_g4/pilot_r2/run --dry-run
```

`make_trials.py` writes the D10 format exactly: run with `--seeds 28145-28150 --plans
experiments/D28_g4_planner/results/compiled/pilot_d10 --exp D10 --hold-rule index --allow-used --compare
experiments/E9_scored_g4/pilot_d10/trials.json` it reproduces `pilot_d10/trials.json` byte for byte (`FACT`,
2026-12-12: SHA-256 `e45a28b8…` both). It refuses used seeds, seeds outside `SEEDS_OK`, output inside `pilot_d10/`,
and overwriting.

Launch (user, foreground in their own WSL terminal, after step 6; one MuJoCo job at a time):

```bash
cd /mnt/c/dev/Rubiknetic && bash experiments/E9_scored_g4/pilot_r2/run_pilot.sh
```

The launcher refuses unless trials.json and every plan are committed and unchanged, no other MuJoCo job runs and the
dry run passes; it logs HEAD, tees each start to `logs/start<k>.log` with a final `start<k> exit N` line (the format
D36 parses) and writes `logs/PILOT_DONE` at the end whatever the exit code. The runner itself refuses a dirty frozen
path (P-188 D-4 a) and waits for `min_free_mem_gb` before each tour.

**Launcher hang (`FACT`, 2026-12-19) and fix (branch `g4-launcher-fix`; merge only after this pilot has ended).** The
version that launched PR2 piped run.py straight into `tee -a`. Start 1's deliberate stop is `os._exit(3)`, which skips
the pool shutdown. An idle spawn worker and the resource_tracker survived as orphans holding the pipe, so `tee` never
saw EOF. The script hung for 2 h 20 min before its `start1 exit` line until the worker was killed by hand; then start 2
resumed correctly. Each start now runs through `run_logged` (`tools/run_logged.sh`, tests
`tools/test_run_logged.py`, no MuJoCo). It still tees, takes the exit code inside the pipeline, and writes the same
`start<k> exit N` line. Once run.py has exited, it stops any process still carrying the launch tag in its environment
and lists them in the log on `launcher:` lines. A Ctrl-C ends the launcher after the current `start<k> exit N` line
(exit 130, no `PILOT_DONE`; before, it killed `tee` and the launcher at once). The body is one `{ ...; exit; }` group,
so editing the file while it runs cannot change the running launcher. Manual commands: never pipe run.py (or
`compile_batch.py`) into `tee` by hand. Use `. tools/run_logged.sh; run_logged LOG <command>`, or `>> LOG 2>&1` with a
separate `tail -f LOG`. If a piped command still hangs after the runner has ended, look for leftover
`multiprocessing.spawn` / `resource_tracker` processes and stop them.

## Kill and resume (`PROPOSAL`: repeat it)

D10 showed the deliberate stop and resume work at `e3fa63b`. Since then `run.py` changed by 382 inserted lines on the
branch to be merged (P-188 D-4 a frozen-path refusal on every resume, STARTS hash chain, low-memory wait, thread pins;
`git diff e3fa63b g4-carry-fixes -- experiments/E9_scored_g4/run.py`). The resume path of the runner to be frozen has
unit tests only. The stop costs no simulation (start 1 stops right after record 1 is linked; start 2 reconciles the
ledger and does not re-run it) and one of the six allowed starts, so the launcher repeats it by default
(`R2_KILL_RESUME=0` turns it off). If the launcher itself is interrupted during start 1 before the deliberate stop,
a rerun treats the next start as the scripted resume (as D10's script did); any later interruption is never resumed by
the script.

## Close (P-188 O-2; runbook N10)

```bash
cd /mnt/c/dev/Rubiknetic && ps -eo pid,etime,args | grep -E 'E9_scored_g4/run.py|run_pilot.sh' | grep -v grep   # nothing
~/.venvs/rubiknetic/bin/python -B tools/post_pilot_check.py experiments/E9_scored_g4/pilot_r2
OMP_NUM_THREADS=1 ~/.venvs/rubiknetic/bin/python -B experiments/D36_pilot_report/report.py \
    experiments/E9_scored_g4/pilot_r2/run/results --logs experiments/E9_scored_g4/pilot_r2/logs \
    --trials experiments/E9_scored_g4/pilot_r2/trials.json --name pr2_pilot_final
```

- Closed only when the report's `status.run_state.state` is `COMPLETE` (every trial has a record and a ledger line);
  `PILOT_DONE` alone closes nothing. `INCOMPLETE`: the user chooses a manual resume (the `run.py smoke` command of
  `run_pilot.sh`, by hand, foreground, logged through `run_logged` rather than a bare `| tee` (see "Launcher hang"),
  only while no frozen path differs from the pilot commit) or abandonment.
- Report the result whatever it is (P-193 (e)); commit records, logs and report as D10's `e522e44`; the DECISION_LOG
  row needs the user's approval. If round 2 fails, it goes back to the user: what follows is not decided (cand. §9.2).
- D36 text still names D10 in fixed strings (rank-8 highlight, "6 records"); read them as disclosure, not as this
  pilot's numbers.

## Files

- `make_trials.py` — trial-list builder (tested: reproduces `pilot_d10/trials.json`).
- `check_plans.py` — static plan gate and E_z/handoff counts (tested on D10, D39 and D42 plans).
- `run_pilot.sh` — launcher (syntax-checked; tested only for its refusal without `trials.json`; its start invocation,
  `tools/run_logged.sh`, is tested by `tools/test_run_logged.py`).

## Status 2026-12-18 (supersedes "not authorised" / "nothing committed" above)

- Authorised by P-196, counting rule and failure path by P-199; preconditions met: carry fixes (P-195), memory fixes
  (P-194) and C2c (P-198) merged into main (`6b520cf`, tests fixed `aea37cc`).
- Compiled 528151-528162 on 2026-12-18: 12/12 ok (`results/compile_pilot_r2_k8x568.json`, log
  `results/compile_pilot_r2.log`), compiler at `aea37cc`+.
- `check_plans.py` on all 12: 0 failing (`plan_check.json`).
- P-196 E_z rule: seeds 28151-28160 contain 21 E_z A-to-B releases (>= 15), so 28161/28162 are **not** added; their
  plans stay committed, unused. Pilot of record = PR2, 10 tours, parity holds (odd straddle, even c1).
- `trials.json` built with `make_trials.py --seeds 28151-28160 --exp PR2 --hold-rule parity`; `run.py smoke --dry-run`
  exit 0. Planner wall-time model for the 10 tours: about 30 h.
