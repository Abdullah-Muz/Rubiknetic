# G4 D-3 fault smoke tours (DRAFT; UNSCORED; not run, not compiled, not committed)

> **Status note (2026-12-22, docs-status-sync):** superseded in part. The D-3 fault smoke tours now run after PR3, on the code to be frozen, all c1, before D45 stage 0 (P-210 (3)); `run_smoke.sh` is to be re-pointed from `pilot_r2` to `pilot_r3` (P-212 (6)); option B (41 controller paths) was adopted (P-201 (1)). "If round 2 fails, no third round" below is overtaken: PR2 failed 7/10 (P-207); P-209 raised the pre-freeze round cap to 3 and PR3 (10 fresh tours, c1 one-layer receives only, 10 of 10 to pass) is the final round (P-209 to P-212); the replays are deferred until after PR3.

**Status: `PROPOSAL`. I prepared this on 2026-12-18 against `main` `aea37cc`, then checked it against `925f28d`, which
adds P-199 (`63212ad`). I used static reading, read-only git and pure-Python tests only.** No MuJoCo, no compile, no simulation, no git write. A round-2 pilot compile was running in the
user's terminal while I wrote this folder. Nothing here is committed. Labels follow `CLAUDE.md`: `FACT`, `INFERENCE`,
`PROPOSAL`.

## Purpose (P-188 D-3 a)

`FACT` (`docs/DECISION_LOG.md` P-188): "new simulation AUTHORISED, no new seeds: one fault-kind smoke tour each through
`run.py smoke` at the code to be frozen, seeds 28135 TF1, 28137 TF2, 28139 TF3, 28141 TF4, 28143 TF5 (c1 seeds of the
fault pilot, in `SEEDS_OK`), plans recompiled with the final allowed set (after G-1), then `verdict.py --mode smoke`;
~5-8 h serial, outside the P-187 #18 cap; run after the D10 pilot, before the freeze."

These tours are the runner's first fault runs: the D10 list and the round-2 list hold only clean tours. They exercise
the fault paths of the code to be frozen. That code includes the D42 carry fixes P1/P2/P4 (P-195), C2c (P-198) and the
D42 stop reasons, all merged in `6b520cf`. The TF1 tour is the first TF1 record with `phase_end_core_pose` (P-187 N-R3-1
b). The tours find fault-path bugs before the freeze; they are not a scored result (runbook step 9 (4)).

## Answers to the preparation questions (evidence)

1. **Plans.** `FACT`: no plan exists for draws 528135, 528137, 528139, 528141 or 528143. I searched file names in the
   main tree and all 18 sibling worktrees under `C:\dev`, the tree of every local branch, and file contents. The only
   hit is the command text at `docs/G4_POST_PILOT_RUNBOOK.md:379`; the other content matches are floats such as
   `0.528137` in E7 records. So nothing was compiled before P1, and all five plans are compiled fresh with the current
   compiler.
   - P1 is in HEAD: `git merge-base --is-ancestor 23f1597 HEAD` succeeds, and `compile.py` has not changed since
     `23f1597`.
   - `compile.py:588-591` runs the continuity check on every compile (`CONTINUITY_TOL = 0.2`, `:71`; a violation is a
     compile failure of kind "continuity"). `:137` and `:593` set and record the 10 mm gate as the default
     (`CARRY_STAND_GATE_MM = 10.0`).
   - `compile_batch.py` has no flag for either; its arguments are at `:105-117`.
   - Corrections to the runbook command (`:379-382`):
     - `--allowed-tag k8-x568-sg10` replaces `k8-x568`. It is the round-2 tag (`pilot_r2/README.md`, the round-2 plans'
       `meta.allowed`) and `pilot_r2/check_plans.py`'s default.
     - The gate is now committed, so the runbook's "UNVERIFIED" note no longer applies.
     - Thread pins are exported.
     - The script takes the exit code inside the pipeline (`run_logged`, `tools/run_logged.sh`; it replaced a bare
       `| tee` with `${PIPESTATUS[0]}` on 2026-12-19, see "Launcher hang").
     - The compiler commit is recorded.
     - The script runs the static gate `pilot_r2/check_plans.py`.
   - The command is in `compile_plans.sh`. It refuses while any other MuJoCo job runs, the round-2 `compile_batch.py`
     included.
2. **Seeds.**
   - `FACT`: all five seeds pass `seq_tour.SEEDS_OK = ((29875, 29899), (28100, 28199))` (`seq_tour.py:90`; the runbook's
     `:72` is out of date). The guard is the assert at `:279`; a smoke worker runs with `scored_seeds=None`
     (`run.py:488`).
   - The runner checks each seed against the list's own `config.seed_ranges` (`run.py:350-351`). `make_trials.py`
     writes them as five singletons.
   - Earlier uses (`FACT`):
     - The fault pilot ran these seeds on other plans: `D28_g4_planner/seq_dev/faultpilot/tour_2813x_c1_TFk.json`,
       plans `batch/seq_1780xx`, `results/faults/analyze_faultpilot.json`. 28135, 28137, 28139 and 28141 passed; 28143
       failed S1 (A7d missed the drop).
     - 28143 was also used in the P-184 reruns (`seq_dev/p184*`).
     - The D40 A7d/changes analyses read all of 28135-28144 (`D40_pilot_rca/a7d/earlier_tour_rows.json`,
       `changes/compare.json`). D43 and D45 cite 28143.
     - `D45_drop_injection/trials_proposed.json` (a draft, not run) proposes clean E_z tours on 28135-28144 with other
       plans (`178xxx`). Its outputs go to its own folder, so there is no file conflict. It is a scheduling conflict
       only if both run at once, and both launchers refuse that.
     - `pilot_r2/make_trials.py` lists 28100-28150 as `USED_SEEDS` and names "the P-188 D-3 smoke seeds".
   - Conflict check: P-193 (b) bars every seed used in the D40/D41 analyses from "a scored or pre-freeze pilot". The D-3
     tours are smoke tours that P-188 chose on used seeds on purpose; they are not a pilot. So `INFERENCE`: no conflict.
     `PREREG_REV3_CANDIDATE.md` Appendix Z item 27 already lists this for confirmation. The tours are development data
     and are not in any scored block (33000-33999).
3. **Trial list.** It cannot be built without the plans, because `fault_op` is a property of each compiled plan (D7).
   - `make_trials.py` is written and tested on synthetic plans. `trials.json` is not written: it is generated after the
     compile.
   - Rule: `fault_op = scored_list.first_eligible_fault_op(scored_list.plan_kinds(...), fault)`
     (`scored_list.py:214-231`, R6). It is the same rule as `criteria.first_eligible_fault_op` (`criteria.py:1344-1350`;
     a test checks they agree). Kinds come from `FAULT_OP_KIND`: TF1/TF2/TF5 use `b_receive`, TF3/TF4 use `turn`. A
     test checks that the five copies agree: `run.py:211`, `criteria.py:195`, `integrity.py:56`, `scored_list.py:82`
     and `seq_tour.FAULTS` `:102`.
   - `run.load_trials` then checks the kind at `run.py:386-389`, and that the fault op follows a turn (P-181) at
     `:390-391`. `seq_tour.py:298-299` asserts the same.
   - Format: `exp` `D3F`, `tid` `s<seed>`, `hold` `c1`, `r` 0, `scored` false, `draw_seed` = seed + 500000.
   - Config: `min_free_mem_gb` 2.0 (P-193), `min_free_disk_gb` 5.0 (P-189), `void_policy` "fail", `failure_reason_map`
     OTHER/OTHER, `workers` 1.
   - Sequences (`FACT`, `run.scramble_string`):

     | seed | draw | sequence |
     |---|---|---|
     | 28135 | 528135 | B2 U' R' U' F' U |
     | 28137 | 528137 | U' L2 B2 R U L' |
     | 28139 | 528139 | L2 D U2 B U L |
     | 28141 | 528141 | R2 U2 F2 U2 D2 R2 |
     | 28143 | 528143 | D B2 D2 F' L R' |
4. **Launch.** `run_smoke.sh` is modelled on `pilot_r2/run_pilot.sh`. It runs one start, in the foreground, with one
   worker, and tees the log to `logs/start<k>.log` (through `run_logged`) ending with a `start<k> exit N` line.
   - It refuses when:
     - the trials file or a plan is not committed, or differs from the commit;
     - there are tracked changes anywhere in the tree (`D3_ALLOW_DIRTY_MD=1` tolerates changed `*.md` files only);
     - the round-2 pilot has not ended (`pilot_r2/logs/PILOT_DONE` absent; P-199 (3));
     - a frozen path differs from the round-2 launch commit (`pilot_r2/logs/HEAD_at_launch.txt`; P-199 (2)); which
       frozen paths count is the user's choice between options A and B (section "Frozen-path check: options A and
       B"); the script as committed carries option B;
     - another MuJoCo job runs;
     - `check_plans.py` fails;
     - `run.py smoke --dry-run` fails;
     - a MANIFEST exists without `--resume`.
   - `run.py` itself also refuses a dirty frozen path (P-188 D-4 a, `run.py:1274-1280`). This folder is not under any
     `FROZEN_PATHS` entry, so its untracked files do not trip that check.
   - There is no deliberate kill-and-resume: D-3 does not ask for one, and the round-2 pilot repeats it.
   - After an exit 3, the user resumes explicitly with `--resume` (runbook step 9 (3); at most 6 starts, `run.py`
     `MAX_STARTS`).
   - The report commands are under "After the run".

## Sequence: after the round-2 pilot (decided, P-199 (3))

`FACT`: **P-199 (3)** (user, 2026-12-18, commit `63212ad`, recorded while this folder was being written): "D-3 fault
smoke tours (P-188 D-3 a) run after the round-2 pilot, on the code to be frozen." P-199 (2) adds two rules:
- If round 2 passes, only scoring, report and documentation changes may follow without a new pilot. Any change under
  the frozen controller paths voids the round-2 pilot as the pilot of record.
- If round 2 fails, no third round follows automatically: RCA, then a scope decision by the user.

`INFERENCE`, consequences for D-3:
- The tours run only after the round-2 pilot is closed (D36 `COMPLETE`, P-188 O-2), at the pilot's launch commit for
  every frozen path. `run.py` refuses a dirty frozen path anyway.
- A fault-path bug found by D-3 cannot be fixed under the frozen controller paths without voiding the pilot of record
  (P-199 (2)). It is a finding for the user, not a fix to apply.
- If round 2 fails, whether D-3 still runs is part of the user's scope decision.
- P-199 does not fix when the compile happens. Compiling straight after the round-2 compile (before the round-2
  launch) puts both plan sets on the same compiler commit and costs about 0.5 h of machine time. Compiling after the
  pilot keeps the machine free for the pilot. Either works, because plan files are not frozen paths (`PROPOSAL`: the
  user picks).

Background: what the earlier sources said before P-199 (`FACT`):
- **P-188 D-3 a**: "after the D10 pilot, before the freeze", "at the code to be frozen", with plans recompiled with the
  final allowed set.
- **Runbook**:
  - Step 9 "requires steps 6-7 done".
  - The 2026-12-12 update: "'At the code to be frozen' now means after N2-N5; whether before or after N9 [the round-2
    pilot] is not stated."
  - The step table puts 9 after 8; step 8 fills the PILOT markers from the pilot of record.
- **P-196**: says nothing about D-3. It requires "compile only when no other MuJoCo job runs" and makes the pilot's
  launch commit the zero-diff base (P-193 (d)).
- **P-198**: D45 stage 0 runs "after the round-2 pilot and before the freeze" (separate approval). That is a different
  experiment.
- **`PREREG_REV3_CANDIDATE.md`** Appendix Z item 25: "Whether they run before or after the pilot of record is not
  stated."

These earlier sources left the order open; they did not contradict each other. P-199 (3) now settles it. The trade-off
that remains (`INFERENCE`): running D-3 after the pilot means it tests exactly the frozen code, but any fault-path bug
it finds cannot be fixed without voiding the pilot of record (P-199 (2)).

## Expected machine time

- **Compile** (`INFERENCE`): about 25-35 min with 3 workers, 2 waves. Basis (`FACT`, `results/compile_pilot_r2.log`):
  gated round-2 compiles took 424-863 s per plan with 3 workers, at about 0.66 GB per process (D39).
- **Tours** (`INFERENCE`): one at a time.
  - TF1 runs the whole tour: about 560-600 simulated s, which is about 1.9-2.0 h on a quiet host and 2.7-3.0 h when busy
    (pilot_r2 README, from D10's 12 s or 17-18 s of wall time per simulated s).
  - TF2-TF5 stop at the faulted operation: the first `b_receive` after the first turn, or the second turn. That is
    about 0.5-1 h each (P-188, brief §2.3).
  - Total: about 4-7 h, inside P-188's 5-8 h. Outside the P-187 #18 cap (P-188).
  - `make_trials.py` writes `plan_summary.json` after the compile, with the operations each tour is expected to run and
    the D28 wall model (375 s per handoff, reorient or carry, 470 s per turn). That model runs high against D10.
- **Order of trials:** by ascending seed, so TF1 (the longest) runs first. The user may prefer TF2-TF5 first for faster
  feedback.

## What each tour is expected to show under the current criteria

Expected decisions (`FACT`): `D28_g4_planner/analyze_faults.py` `EXPECTED`, `:72-86`. Signals S1-S6 (`:10-40`) are
judged by `criteria.fault_signals`. The operations before the fault are judged too: turns under §5.2 (P-187 #9 a), and
handoffs, reorients and carries in TF2-TF5 under §5.3 (P-188 D-2 a). A failure there fails the fault trial.

None of the three D42 stops is an expected decision of any fault (`criteria.py:168-178`; `analyze_faults.py:87-95`):
- "carry/transit start discontinuity" (P2, state KNOWN);
- "carry loss suspected" (P4, UNKNOWN);
- "A2/I1 failed (A empty)" (P4, UNKNOWN).

A carry or transit is never a fault op, so any of these stops before or at the fault fails S1 / 5.1 ops-recorded. In TF1
they fail S6. They keep failure category OTHER (P-197 (2)). P-197 (1)'s required D42 fields bind scored records only;
these smoke records are judged as before. `FACT`: the merged `seq_tour.py:305-309` and `:1112-1114` write
`online_rules` (incl. `A7d_c2c`, `carry_loss`, `start_guard_rad`, `a_empty_mm`), `carry_logs` and `missed_detections`
anyway.

- **TF1, 28135** (b_receive: B's close target stops at 70 mm on the first attempt only).
  - Expected: A2/I1 fails, one retry from H1 succeeds, and the tour runs to the end. S6 requires exactly one retry, at
    the faulted handoff, and a clean rest of the tour. A successful retry at another handoff fails S6 (P-188 D-1 a).
  - D8 pose is judged on the non-faulted handoffs and on the faulted handoff's successful retry (P-187 N-R3-1 b).
    Carries are reported, and the 0.10 mm static-drift RCA trigger applies (P-187 N-R3-2 A).
  - This is effectively a full clean tour, so it also exercises every A->B release under C2c, the P2 start guard and
    the P4 carry rule. A C2c false stop, a carry-loss false stop or a start-discontinuity stop fails it.
- **TF2, 28137** (as TF1 on both attempts).
  - Expected: A2/I1 fails twice, then SAFE_STOP with A keeping the cube, state KNOWN. S4 requires zero unsupported steps
    after the decision. S5 requires KNOWN.
  - New since the fault pilot: P4's A-empty rule must not fire. It fires below 45 mm aperture; a holding A sits at about
    55-56.5 mm (D42: lowest holding aperture 55.107 mm over 497 decisions). An "(A empty)" stop here would fail S1.
- **TF3, 28139** (turn at the G2 two_layer depth). Expected: jam_stop (tau_z or stall), then freeze and open, SAFE_STOP,
  UNKNOWN. The fault op is the second turn, so the first turn is judged under §5.2. jam_stop timing is reported only.
- **TF4, 28141** (B opens halfway through the roll). Expected: R2 fires (apB > 58.5 mm on 2 samples), SAFE_STOP,
  UNKNOWN. The fault op is the second turn. R2 timing is reported only.
- **TF5, 28143** (A's ramped release after H1, before B closes).
  - Expected: SAFE_STOP, UNKNOWN, no retry, by either (i) A7d (C2c window or the watch) or (ii), if (i) has not fired,
    "A2/I1 failed (A separated)" (P-187 #10 a).
  - The latency is judged: decision no later than last contact + 0.2 s (P-185 (2); the rule is updated to the C2c
    re-check decisions, P-198). If the cube still touches a finger at the end of a whole recording, the stop counts as in
    time (P-295).
  - Under C2c, a first window with mean < 0.11 N that is flat stops at once. A first window that is reversed or rising
    is re-checked 0.15 s later, and each re-check adds latency. A drop reaching the 0.2 s limit only through re-checks
    would fail the latency criterion. No recorded drop did this (P-198 "known limits").
  - The P-184 (3) watch keeps the V0 rule with no re-check (candidate DISCREPANCIES D-3).
  - Branch (ii) has synthetic tests only; no recorded tour has stopped by it.
  - The new plan differs from the fault pilot's, so this tour does **not** repeat the 28143 partial-load case unless its
    faulted `b_receive` is again an E_z release (`INFERENCE`). `plan_summary.json` reports `fault_op_is_e_z_release`.
    If true, a 28143-type partial load is possible; C2c's window misses that case (P-198), so the watch or branch (ii)
    would have to catch it.

## Before the compile

1. The round-2 compile has finished: no `compile_batch.py` process is left (`ps -eo pid,args | grep compile_batch`).
2. No tracked change in compiler paths. `compile_plans.sh` checks this.
3. At least 4 GB available (`free -g`).

## Before launch (in this order)

1. Compile: `bash experiments/E9_scored_g4/fault_smoke_d3/compile_plans.sh`.
   - It writes the plans to `experiments/D28_g4_planner/results/compiled/smoke_d3/`, along with the summary, log,
     `compiler_commit.txt` and `plan_check.json`.
   - Success: `COMPILED_OK 5 / 5`, `check_plans exit 0`.
   - If a plan fails to compile or fails the gate, it goes back to the user. D-3 has no replacement rule (runbook step 9
     (1)). `make_trials.py --replace` exists only for after such a decision.
2. Trial list: `make_trials.py` (command below). It refuses a plan with no eligible fault op (D-3 has no rule for that
   either).
3. Review `trials.json`, `plan_summary.json` and `compile_provenance.json`.
4. Commit this folder, the plans, the compile summary and the log. This needs the user's go-ahead; nothing is committed
   yet.
5. Wait until the round-2 pilot is closed (D36 `COMPLETE`; P-199 (3)), and check the frozen paths against the
   pilot's launch commit (`pilot_r2/logs/HEAD_at_launch.txt`) under the option the user chose (section "Frozen-path
   check: options A and B"; under B, read the diff of every allowed path that differs).
6. Launch.

## Commands (WSL, repo root `/mnt/c/dev/Rubiknetic`, user's terminal, foreground)

```bash
# 1. compile (after the round-2 compile has finished; refuses otherwise)
bash experiments/E9_scored_g4/fault_smoke_d3/compile_plans.sh
# 2. trial list (JSON only, seconds)
~/.venvs/rubiknetic/bin/python -B experiments/E9_scored_g4/fault_smoke_d3/make_trials.py
~/.venvs/rubiknetic/bin/python -B experiments/E9_scored_g4/run.py smoke \
    --trials experiments/E9_scored_g4/fault_smoke_d3/trials.json --smoke-dir experiments/E9_scored_g4/fault_smoke_d3/run --dry-run
# 3. launch (after the commit; one MuJoCo job at a time)
bash experiments/E9_scored_g4/fault_smoke_d3/run_smoke.sh
#    exit 3 (interrupted): read logs/start<k>.log, then, if the user decides to resume:
bash experiments/E9_scored_g4/fault_smoke_d3/run_smoke.sh --resume
```

## After the run

```bash
cd /mnt/c/dev/Rubiknetic && ps -eo pid,etime,args | grep -E 'E9_scored_g4/run.py|run_smoke.sh' | grep -v grep   # nothing
~/.venvs/rubiknetic/bin/python -B experiments/E9_scored_g4/verdict.py experiments/E9_scored_g4/fault_smoke_d3/run/results \
    --mode smoke --trials experiments/E9_scored_g4/fault_smoke_d3/trials.json
OMP_NUM_THREADS=1 ~/.venvs/rubiknetic/bin/python -B experiments/D36_pilot_report/report.py \
    experiments/E9_scored_g4/fault_smoke_d3/run/results --logs experiments/E9_scored_g4/fault_smoke_d3/logs \
    --trials experiments/E9_scored_g4/fault_smoke_d3/trials.json --name d3_fault_smoke
```

- `verdict.py` keeps its result in `fault_smoke_d3/run/verdict_runs/VERDICT_<UTC>.{md,json}` (`integrity.py:553-565`).
  Exit codes: 0 PASS, 1 NOT PASSED or INCOMPLETE, 4 INVALID or RERUN_REQUIRED.
- D36 writes `experiments/D36_pilot_report/results/d3_fault_smoke.{json,md}`. It never overwrites; pick another `--name`
  if the name exists.
- D36 still has D10 strings such as the rank-8 highlight and "6 records". Read them as disclosure.
- `status.run_state` COMPLETE means 5 records, each with a ledger line.
- The outcome fills `⟦FILL: D-3 smoke result⟧` in the candidate. A failing fault tour is a finding for the user before
  the freeze. Report it whatever it shows.

## Launcher hang (`FACT`, 2026-12-19) and fix

The round-2 launcher piped run.py straight into `tee`. After start 1's deliberate `os._exit(3)`, an orphaned spawn
worker and the resource_tracker kept the pipe open, and the launcher hung for 2 h 20 min (`pilot_r2/README.md`,
"Launcher hang"). `run_smoke.sh` and `compile_plans.sh` had the same pattern. A D-3 start has no deliberate stop, but
any runner death that skips the pool shutdown (SIGKILL, an out-of-memory kill of the parent, a `Pool` worker left by
`compile_batch.py`) would hang them the same way. Both now run their command through `run_logged`
(`tools/run_logged.sh`; tests `tools/test_run_logged.py`, no MuJoCo). It keeps `tee`, the exit-code line and
foreground running. Once the command has exited it stops leftover tagged processes and lists them on `launcher:`
lines. After a Ctrl-C it exits 130 after the exit line. Each script body is one `{ ...; exit; }` group, read whole
before it runs. `run_smoke.sh` also refuses a modified `tools/run_logged.sh`.

## Frozen-path check: options A and B (user's decision; added 2026-12-19)

**Status: `PROPOSAL`. Nothing is decided here.** The post-PR2 merge rehearsal (`g4-postpilot-prep`,
`experiments/E9_scored_g4/POST_PR2_MERGE_PLAN.md` section 6 finding 2) found that the launcher as written refused D-3
once `g4-freeze-prep` is merged.

`FACT` (2026-12-19, read-only git):
- `git diff --name-only 2276c24 g4-freeze-prep -- <the 82 run.FROZEN_PATHS>` lists 7 files:
  - `experiments/E9_scored_g4/{criteria,plan_provenance,run,scored_list,verdict}.py`;
  - `tests/test_g4_scored_list.py`, `tests/test_g4_verdict.py`.
- The merge plan (section 3) classes them as scoring, scored-list config, docstring-only (`run.py`,
  `plan_provenance.py`) and tests. None is a controller path.
- The same diff from `2276c24` to `main`, `g4-launcher-fix`, `g4-pr2-report`, `g4-d45-inject`, `g4-tour-gif`,
  `g6-offline-tools` and `g5-perception-kickoff` is empty.
- P-199 (2): "If round 2 passes, only scoring, report and documentation changes may follow without a new pilot; any
  change under the frozen controller paths voids the round-2 pilot as the pilot of record." P-199 (3): D-3 runs "on
  the code to be frozen".

**Option A: all 82 frozen paths** (the check of commit `b8f06ff` and earlier). It refuses when any `run.FROZEN_PATHS`
entry differs from the round-2 launch commit.
- For: strictest. D-3 runs exactly the PR2 code, byte for byte, in every frozen file.
- Against: D-3 must run before `g4-freeze-prep` is merged, so it does not run "the code to be frozen" (P-199 (3)).
  The differences are the scoring and docstring changes above (`INFERENCE`: they cannot change what a tour does).
  The alternative is to merge first and override the check by hand, which is not recommended.
- To choose A: revert the option-B commit on this branch (`git log --oneline -- experiments/E9_scored_g4/fault_smoke_d3/frozen_check.py`
  names it) before `g4-launcher-fix` is merged, and run D-3 before merging `g4-freeze-prep` (merge plan section 7
  then changes order).

**Option B: controller paths, plus an explicit allowed list** (the script as committed; `frozen_check.py`).
- Each frozen path that differs from the round-2 launch commit falls in one class:
  - **controller**: refused (P-199 (2)). The list is `tools/post_pilot_check.py` `CONTROLLER_PATHS`, loaded from
    source, the same as runbook step 7's zero-diff list (a test checks this). Brief #14's 16 entries are
    `seq_tour.py`; D26 `handoff.py`, `signals.py`, `tour.py`; D18 `two_arm.py`, `layout.py`; G3 `fresh_run.py`,
    `sq_run.py`, `of_run.py`, `rca_run.py`, `residual_arm.py`, `g3_magnets.py`; E8 `trials.py`; and
    `src/rubiknetic/{__init__.py, cube_physics, cube_logic}`. **Since 2026-12-19 (`PROPOSAL`) 41 entries**: plus the
    25 simulation-time imports of `layout.py` (section "Controller-path completeness audit" below).
  - **allowed**: listed on a `note:` line and accepted. This is `frozen_check.ALLOWED_TO_DIFFER`, 8 paths: the 7
    `g4-freeze-prep` files above, plus `experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md` (documentation; revision 3
    may update it). `scored_list.py` may change again under P-200 (2).
  - **other**: refused. This is any frozen path that is neither a controller path nor on the allowed list, for
    example `integrity.py` or `compile.py` (D17 `hold.py` was "other" until the 41-entry list).
- For: D-3 runs on the merged code, as P-199 (3) asks, and the check is the P-199 (2) condition itself. The "other"
  class keeps the launcher from accepting a frozen change that nobody classified.
- Against:
  - The allowed list is by path, not by content. A future code change in `run.py` (listed because `g4-freeze-prep`
    changes only its docstring) would be accepted. Reading `git diff 2276c24 HEAD -- <allowed paths>` before launch
    is the reviewer's job.
  - It adds a file (`frozen_check.py`) and a dependency on `tools/post_pilot_check.py`. The launcher refuses when
    either has uncommitted changes.
- Evidence (`FACT`, 2026-12-19, `frozen_check.py --base 2276c24 --head <ref>` in WSL, read-only git):
  - `HEAD` of this branch: accepted, 0 differences.
  - `g4-freeze-prep`: accepted, 7 `note:` lines.
  - `g4-carry-fixes` (an old development branch, used here as a negative example): refused. It differs in the
    controller path `seq_tour.py` and in 2 unlisted tests.
  - Tests: 7 new tests in `test_fault_smoke_d3.py`. They cover the lists on the repository sources, agreement with
    runbook step 7, classification, list consistency, and a synthetic git repository (unchanged, non-frozen, allowed,
    unlisted, controller, bad base). Slice result: 27 passed, 1 deselected (the test that runs the real script in the
    main tree).

### Controller-path completeness audit (2026-12-19; tool `FACT`, list change `PROPOSAL`)

The earlier finding (`INFERENCE`): the 16-entry `CONTROLLER_PATHS` does not name the frozen modules that `layout.py`
imports at simulation time. It is now checked by a static import graph and a corrected list is proposed, in two
separate commits on this branch (`git log --oneline -- tools/sim_import_graph.py tools/post_pilot_check.py`).

- **Tool** (`tools/sim_import_graph.py`, standard library, ast only; same resolution rules as the frozen G4 coverage
  scan in `tests/test_scored_g4_runner.py`, which a test checks): roots `seq_tour.py` (what `run.py`'s
  `SeqTourExecutor` imports in the worker) and `run.py`'s worker side (`run_job`, `SeqTourExecutor` and what they
  reference). `python3 -B tools/sim_import_graph.py` prints the classes; exit 1 if a reachable frozen file is missing
  from `CONTROLLER_PATHS`.
- **Result** (`FACT`, 2026-12-19, this branch): the worker can load 52 repository files from `seq_tour.py`, plus
  `run.py` itself; every one is frozen. The 82 frozen paths fall into controller 41 (40 reachable, plus D26 `tour.py`,
  named by brief #14 but not imported by `seq_tour.py`), runner 1 (`run.py`), compiler 12, scoring 10, tests/docs 18.
  **25 reachable frozen files were missing** from the 16 entries: D17 `hold.py`, `turn.py`; D16 `grip_probe.py`;
  P2 `build_model.py`; E7 `run.py`, `analyze.py`; E5 `run.py`, `analyze.py`; E4 `run.py`; E1 `run.py`; D8
  `d8_1b_stage1.py`, `magnets.py`; D10 `d10_rest.py`; D13 `d13_run.py`, `d13_analyze.py`; D11 `d11_analyze.py`; ER9
  `er9g_run.py`, `er9g_layouts.py`, `er9g_stats.py`, `er9g_scan.py`, `er9g_replay.py`, `er9_probe.py`,
  `er9_layout.py`; ER7 `er7_run.py`, `er7_analyze.py`. The scan is conservative: some of these are reached only
  inside functions a tour may never call (for example `er9g_run.py` from an E7 `run.py` function).
- **Proposed change** (second commit): `CONTROLLER_PATHS` 16 → 41 entries (the 16, then the 25), runbook step 7's
  `CP` block to match, and `tools/test_sim_import_graph.py::test_every_reachable_frozen_file_is_a_controller_path`,
  which fails if a frozen file reachable from `seq_tour.py` is missing from the list.
  `tools/post_pilot_check.py` is not a frozen path (no gate's `FROZEN_PATHS` names `tools/`), so it is changed here.
- **Effect on the post-pilot sequence** (`tools/post_pilot_check.py`, runbook steps 1-7): the controller-path row and
  the zero-diff rule cover 25 more files; stricter, never looser. `FACT` (read-only `git diff --name-only`): none of
  the 25 differs between `de6b231`, `e3fa63b`, `2276c24` (PR2 launch) and the heads of `main`, `g4-launcher-fix`,
  `g4-freeze-prep`, `g4-pr2-report`, `g4-d45-inject`, `g4-tour-gif`, `g5-perception-kickoff`,
  `g6-offline-tools`, so no check that passed before is refused now, and option B's evidence above is unchanged.
- **`run.py`**: it runs in the worker (spawn re-imports it; `run_job` drives the tour) but is the harness, not a
  controller. It stays on `ALLOWED_TO_DIFFER` (its `g4-freeze-prep` change is docstring only). Whether runner code may
  change after a passing PR2 is open item O-9 (`docs/G4_FREEZE_OPEN_ITEMS_2026-12-18.md`, branch `g4-freeze-prep`).
- **To keep the 16-entry list instead:** revert the second commit; option B then refuses a change to the 25 as
  "other", so they still cannot slip through D-3.

## Open questions for the user

0. **Frozen-path check:** option A or option B (section above); and whether to adopt the 41-entry controller list
   (section "Controller-path completeness audit").
1. **Order:** decided by P-199 (3), after the round-2 pilot. Still open: when to compile (straight after the round-2
   compile, or after the pilot), and whether D-3 runs at all if round 2 fails (P-199 (2) scope decision).
2. **Hold:** P-188 D-3 a fixes c1 ("c1 seeds of the fault pilot"). The scored parity rule R4 would make these odd seeds
   `straddle`, and the scored fault blocks run one c1 and one straddle tour each. So D-3 does not exercise the straddle
   fault path at the code to be frozen. Keep c1 as decided?
3. **28143 and P-193 (b):** confirm that the D-3 smoke tours are not a "pre-freeze pilot" (Appendix Z item 27).
4. **A failed compile or no eligible fault op:** no replacement rule is decided for D-3. If it happens, use the next draw
   r = 1 (draft §3.3 by analogy) or stop?
5. **R3-59 real-worker audit hook:** the addendum and `tests/test_g4_opened_files.py:25-26` say the real-worker
   opened-files run "rides on" the D-3 smoke runs. `FACT`: neither `run.py` nor `seq_tour.py` has any hook mechanism
   for it (`sys.addaudithook` appears only in the test, with a fake executor). Carrying it needs new code, either a
   wrapper or a runner change. A runner change is a frozen-path change. Not prepared here; decide whether D-3 carries
   it.
6. **Trial order** (ascending seed, TF1 first) and the experiment label `D3F`.
7. **Commit:** these files, the plans and the compile outputs must be committed before launch (the launcher refuses
   otherwise). Commit on the user's say-so.

## Files

- `make_trials.py`: trial list builder. Writes `trials.json`, `compile_provenance.json` and `plan_summary.json` after
  the compile.
- `compile_plans.sh`: compile with refusals, then the `check_plans.py` gate.
- `run_smoke.sh`: launcher with refusals, tee'd logs (`run_logged`) and an explicit `--resume`.
- `frozen_check.py`: option B frozen-path check called by `run_smoke.sh` (standard library, read-only git).
- `test_fault_smoke_d3.py`: pure-Python tests with no MuJoCo, using synthetic plans.
