# G4 scored-run readiness: ordered steps from the freeze to a kept verdict (2026-12-19)

**Status: `PROPOSAL` (procedure and gap list), not a decision.** Written on branch `g4-postpilot-prep` while the
round-2 pilot PR2 (seeds 28151-28160, launched from the main tree at `2276c24`) was still running. Nothing in the main
tree was edited; nothing under `experiments/E9_scored_g4/pilot_r2/run/` or `logs/` was read; no MuJoCo model was built;
**no scored seed list, draw list or trial list was drawn, generated or written** (that is a pre-registration act for
the freeze, with the user). Labels as `CLAUDE.md`: `FACT`, `INFERENCE`, `ASSUMPTION`, `PROPOSAL`. **U** = user,
**A** = assistant.

**Update 2026-12-19 (later the same day):** the tools for gaps G1, G3 and G4 are written and tested on synthetic
inputs only (fake seed block 990000-990999; **untested on real data**; no real seed list, draw list or trial list was
drawn): `seed_search.py` (`3bf489b`), `fill_scored_trials.py` (`095256a`), `run_scored.sh` (`1cc966b`). G2 and G5-G8
are decisions or freeze-time edits; each is restated with its exact file:line in "Gap status after the tooling work"
at the end. The step text below is kept as written; where it says "not written" for G1/G3/G4, the end section
supersedes it.

**Update 2026-12-19 (evening):** a scored-run rehearsal on synthetic records reached a final PASS end to end
(`docs/G4_SCORED_RUN_REHEARSAL_2026-12-19.md`); the status of every gap G1-G8 is in "Gap status, 2026-12-19 evening"
and a machine-time and disk estimate from measured D10 data in "Machine time and disk for the scored run" (both at
the end; they supersede the summary table's time column where they differ).

It continues `docs/G4_POST_PR2_DECISION_BRIEF_TEMPLATE.md` (Part A, "start2 exit" to a user decision) from the point
where PR2 has **passed** (P-200 (1)) and the merges of `experiments/E9_scored_g4/POST_PR2_MERGE_PLAN.md` §7 are done.
On a PR2 FAIL none of this runs (P-199 (2): RCA, then U's scope decision).

Sources (read-only): `docs/DECISION_LOG.md` P-185..P-200; `docs/G4_POST_PILOT_RUNBOOK.md` steps 10-14 (branch
`g4-launcher-fix`, `b8f06ff`/`2a7e8ae`); `experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md` §3.3, §3.4, §6, §7.3,
§9.2, §10 and `scored_list.py`, `run.py`, `verdict.py`, `plan_provenance.py` (branch `g4-freeze-prep`, `0f0258a`);
`selfcheck.py`, `pilot_r2/make_trials.py`, `pilot_r2/check_plans.py`, `tools/freeze_tests.sh`, `tools/freeze_groups.py`
(this branch, = `main` `da155ab`).

Conventions as the runbook: WSL Ubuntu-24.04, `cd /mnt/c/dev/Rubiknetic`, `P=~/.venvs/rubiknetic/bin/python`,
`export OMP_NUM_THREADS=1`; **one MuJoCo job at a time** (P-196); every long job started by U in the foreground of
U's own terminal (P-186 (5)) and logged through `run_logged` (`. tools/run_logged.sh`), never `CMD | tee`.

---

## Summary table

| # | Step | Needs from U | Machine time (`INFERENCE` unless `FACT`) | Tool exists? |
|---|---|---|---|---|
| 0 | Preconditions: PR2 PASS recorded, merges, D-3, open items O-1..O-9 / F1-F3 | decisions (brief B1 #1-#14, #20) | D-3: ~0.4 h compile + 5-8 h | yes |
| 1 | P-200 (2) memory value and P-200 (3) selfcheck key | approve the DECISION_LOG row | seconds | **yes, new**: `pr2_mem_threshold.py` (this branch); D36 report |
| 2 | Scored seed list and draws as registered (§3.3, §3.4) + unused-seed search repeated | approve the act; approve the search record | none (offline); search ~4-6 min | skeleton yes; seed search: `seed_search.py` (tooling ready, untested on real data) |
| 3 | Compile the 30 scored draws (+ replacements) | U runs; choose `--allowed-tag`; workers | ~2.3-3.5 h (3 workers) | yes (`compile_batch.py`) |
| 4 | Plan checks on the compiled plans | O-4 decision (independent gate) | seconds | `check_plans.py` yes; **scored-mode clearance / allowed-edge check in `run.py`: not written** |
| 5 | Write `scored_trials.json` and check R1-R10 | approve the list (frozen path) | seconds | rules yes; filler: `fill_scored_trials.py` (tooling ready, untested on real data) |
| 6 | Revision 3 applied; review rounds | approve diff; reviewer per round | none | – |
| 7 | Freeze commit; plan provenance recompile; freeze tests incl. selfcheck P-200 (3); zero-diff | approve freeze row; U runs tests | provenance ~3.3 h (3 workers) / ~10 h serial; freeze tests ~3 h+ | yes |
| 8 | `run.py scored --dry-run` (after the freeze only) | – | seconds | yes |
| 9 | Memory and disk gate at each start | keep other WSL jobs below the margin | – | yes (runner) |
| 10 | Scored launch through `run_logged` | U launches, watches | **~78-84 h serial (~3.3-3.5 days)**, cap ~5 machine-days (120 h) | command yes; launcher: `run_scored.sh` (tooling ready, untested on real data; needs `tools/run_logged.sh` merged) |
| 11 | Interruptions: kill-and-resume | U decides each resume (≤ 6 starts) | ≤ ~3 h lost per interruption; low-memory waits ≤ 6 h | yes (runner) |
| 12 | §7.6 re-runs 33000, 33001 | U runs | ~2 × 3 h | yes (`selfcheck.py rerun`) |
| 13 | Verdict and report; DECISION_LOG row | approve row wording | minutes (UNVERIFIED runtime) | yes (`verdict.py`) |

Total machine time after the freeze decision (`INFERENCE`, sum of the rows, serial): about 3 h compile + 3 h
provenance + 3 h+ freeze tests + 78-84 h scored + 6 h re-runs ≈ **93-100 h (about 4 days)**, more with interruptions
or low-memory waits; D-3 (5-8 h) precedes it.

---

## 0. Preconditions (before any scored-list work)

- `FACT` (P-200 (1)): PR2 passed only if every tour that ran passes with zero tolerance, run state COMPLETE,
  kill-and-resume PASS and D8 PASS. The brief template A4 has the field checks.
- Merges of `POST_PR2_MERGE_PLAN.md` §7 (U approves the set); zero-diff of the controller paths against `2276c24`
  empty (runbook step 7; P-193 (d)).
- D-3 fault smoke (P-188 D-3 a, after PR2 by P-199 (3)); needs U's choice on merge-plan finding 2 (`run_smoke.sh`
  refuses once `g4-freeze-prep` is merged) before it runs.
- U's decisions on the open items of candidate §9.2 / brief B1: O-1 (A7d watch), O-2 (release-end fail-safe), O-3
  (`A7d_c2c` required), O-4 (independent continuity gate for scored plans; step 4 below), O-5 (compute cap), O-8
  (D-3 details), O-9 (scope of P-199 (2) for runner/tool code), F1-F3 (self-review). O-6 and O-7 are decided by
  P-200 (3) and (2) and only need their values recorded (step 1).

## 1. Record the P-200 values (A computes; U approves the DECISION_LOG row)

**Memory threshold (P-200 (2)).** `min_free_mem_gb` = max(2.0, 1.5 P) rounded up to 0.5 GB, P = max PR2
`peak_rss_mb` / 1024.

```bash
$P -B experiments/E9_scored_g4/pr2_mem_threshold.py experiments/E9_scored_g4/pilot_r2/run/results \
    --out /tmp/pr2_mem_threshold.json      # exit 0 value; 2 refused (run state not COMPLETE, a record without
                                           # peak_rss_mb, a record differing from its LEDGER SHA-256); 3 tool error
```

- `FACT`: the tool calls the D36 report's `discover` / `records` / `run_state` / `memory_rule` read-only, computes the
  rule independently as well and stops if the two differ; it refuses unless the run state is COMPLETE. 27 tests
  (`experiments/E9_scored_g4/test_pr2_mem_threshold.py`, synthetic folders and the committed D10 records).
- `FACT` (illustration only, **not** the P-200 value): on the committed D10 records
  (`pilot_d10/run/results/D10`) it gives P = 1138.05 MB / 1024 = 1.111 GB (record `D10/s28146`), 1.5 P = 1.667 GB,
  `min_free_mem_gb` = **2.0**, equal to `d10_pilot_final.json` `c_resources.memory_rule_candidates_gb.a`.
- Its value must equal the PR2 D36 report's `c_resources.memory_rule_candidates_gb.a` (brief A5). If it is above 2.0,
  `scored_list.SKELETON_CONFIG["min_free_mem_gb"]` changes (scoring config; allowed under P-199 (2)) with the row.
  Either way the stale `g4-freeze-prep` comment "re-derivation still open (P-199)" is replaced by "P-200 (2)".

**Selfcheck record (P-200 (3)).** The lowest-seed PR2 trial with a LEDGER line (expected `PR2/s28151`); used at
step 7. Read from `pilot_r2/run/results/LEDGER.txt` after PR2 ends.

## 2. Scored seeds and draws as registered (no tool run; U approves the act)

`FACT` (candidate §3.3 (1), §3.4; `scored_list.py` R1-R9): nothing is chosen at this step; the registered rules fix
every seed and draw:

- clean block G4-1: seeds 33000-33019 (even c1, odd straddle); fault blocks G4-2..G4-6: 33500-33509 in the order TF1
  c1, TF1 straddle, ..., TF5 straddle; §7.6 re-run trials 33000 and 33001;
- sequence of trial i = `random_scramble(6, s_i + 500000)` (`cube_logic/scramble.py`; `run.scramble_string`);
  start offset and misalignment from `TR.start_draw(s_i)`;
- a draw that does not plan (`not_plannable`), fails to compile (`compile_failure`) or (fault trials) has no
  operation of the fault's kind after the first turn (`no_eligible_fault_op`) is skipped: next draw
  s_i + 500000 + 1000 r, r = 1, 2, ...; every skipped draw listed with its reason and R10 evidence; **more than 5 %
  D6-counted skips stops the freeze** (P-183 D6) and goes to U.

`FACT` (§3.4): the scored block was decided "after the unused-seed search ... is **repeated and recorded** at the
freeze (not yet done)". The 2026-12-08 search was a text search by hand. **Gap G1:** no script repeats it.
`PROPOSAL`: a small read-only script (git grep over all branches for 33xxx/533xxx in records, plans, trial lists,
manifests, as `pilot_r2/README.md` "Seed audit") so the record is reproducible; or U accepts a hand search again.

**Seed-search command (G1 closed as tooling, 2026-12-19 evening; the record itself is U's act).** Run it twice if U
wants both readings: before the compile (no artifact of the block exists yet, so no `--own`), and at the freeze, when
the block's own registration artifacts exist and must be named, or the search fails on the registration itself
(`FACT`, scored-run rehearsal `docs/G4_SCORED_RUN_REHEARSAL_2026-12-19.md` section 3, and freeze rehearsal section
5.1):

```bash
$P -B experiments/E9_scored_g4/seed_search.py --seeds 33000-33999 --rmax <U> \
    --ack experiments/E9_scored_g4/seed_search_ack.json \                 # E9A file (Appendix B), if adopted
    --own experiments/E9_scored_g4/scored_trials.json \
    --own 'experiments/D28_g4_planner/results/compiled/scored_g4/*' \     # the scored plans (step 3 --keep folder)
    --own '<compile summary JSON(s) of step 3, if kept inside the repository>' \
    --out <freeze log dir>/seed_search.json                                # exit 0 PASS, 1 FAIL
```

`skeleton()` prints the expected list with the fields to fill (`sequence`, `plan`, `fault_op`; R10
`compiler_commit`, `allowed_tag`, `note`); it writes nothing:
`$P -B experiments/E9_scored_g4/scored_list.py --skeleton > /tmp/g4_scored_skeleton.json` (stdlib only).

## 3. Compile the scored plans (U runs; ~2.3-3.5 h)

Command: runbook step 10 (`compile_batch.py --seeds <33000-33019, 33500-33509 + 500000> --k 8 --exclude-ranks 5,6,8
--allowed-tag <tag> --workers 3 --keep results/compiled/scored_g4`, through `run_logged`).

- **U decides** the allowed-set tag: `k8-x568` (runbook text) or `k8-x568-sg10` (the D-3 and round-2 compiles;
  `check_plans.py`'s default accepts it). `PROPOSAL`: `k8-x568-sg10`. Runbook UNVERIFIED item 1.
- Time (`INFERENCE`): FRP 10.4 measured ~2.3 h on 3 workers; D39 / `plan_provenance.py` docstring give 18-20 min per
  compile, so 30 draws on 3 workers ≈ 10 rounds × 20 min ≈ 3.3 h; each replacement draw adds ~20 min. Memory ≈ 3 ×
  0.62 GB + parent ≈ 2.2 GB; start only with ≥ 4 GB available and no other MuJoCo job (runbook step 10).
- Disclosed (§3.3 (2)): whoever writes the list sees every compiled scored plan before the freeze; no scored plan is
  simulated before the scored run.

## 4. Plan checks (A; seconds)

1. Independent JSON gate (O-4; `PROPOSAL` A in the open-items brief):
   `$P -B experiments/E9_scored_g4/pilot_r2/check_plans.py --seeds <scored seeds> --plans
   experiments/D28_g4_planner/results/compiled/scored_g4 --out <file>` (G1-G5: plan binding, tag and gate, excluded
   edges, 2π wrap at A receives, A-chain continuity ≤ 0.2 rad). `ASSUMPTION`: it accepts the scored seed list
   unchanged (it takes `--seeds` and `--plans`; not run here). Whether its failure skips the draw or stops the
   freeze is part of O-4.
2. **Gap G2 (`FACT`):** candidate §3.3 (2) and §10 item 3 require `run.py load_trials` in scored mode to check each
   op's `chosen.clear_m` against the 15 mm transit / 10 mm carry thresholds and each op's edge against the allowed
   set; `git grep clear_m` finds no reader in `experiments/E9_scored_g4/*.py` on `g4-freeze-prep` (review 1 NB1/NB2,
   still open). `run.py` is a frozen path: writing it is a runner change before the freeze; under O-9 (A) it is
   allowed after a passing PR2, under O-9 (B) not. **U decides** whether to write it or to strike the claim from §3.3.
3. `AuditedSim` test (§7.7) also listed as open in §10 item 3 (`FACT`: not found by grep); same decision.

## 5. Trial list `scored_trials.json` (A writes after U's approval; frozen path, registered at the freeze)

- Fill the skeleton: per trial `sequence`, `plan` (repository-relative), `fault_op` (= `scored_list.
  first_eligible_fault_op`, P-183 D7), `r`/`draw_seed` for a replaced draw; `skipped_draws` with reasons and R10
  `compile` + `evidence`; `compile_provenance` per trial; `config.min_free_mem_gb` from step 1.
- **Gap G3 (`FACT`):** no filler exists (runbook step 10 and UNVERIFIED item 4; grep of all `g4-*` branches: only
  `run.py`, `scored_list.py`, `verdict.py` and tests mention `scored_trials`). Models: `pilot_r2/make_trials.py`
  (scramble and plan binding checked through `run.load_trials`), `scored_list.skeleton()` and
  `first_eligible_fault_op`. `PROPOSAL`: a filler that only copies from the compile summary and the plans, writes to a
  new file, and ends by running the check below; written and tested on synthetic plans before step 3.
- Check: `$P -B experiments/E9_scored_g4/scored_list.py experiments/E9_scored_g4/scored_trials.json` must exit 0
  (R1-R10, D6 ≤ 5 %). `run.py scored --dry-run` is not usable yet (`FACT`: the FROZEN refusal precedes the dry-run
  branch; runbook step 10).

## 6. Revision 3 and reviews

Runbook steps 11-12: fill the rev-3 candidate (`fill_rev3_pilot.py` output from the brief A8 plus the hand `FILL`s),
U approves the diff; review rounds until "ACCEPTABLE AS IS" (G2 took 7 rounds). A compiler change voids step 3; a
controller-path change voids PR2 (P-199 (2)).

## 7. Freeze (U approves the freeze row; A commits; U runs the tests)

1. Freeze commit: `FROZEN = True`; final `FROZEN_PATHS`; `scored_trials.json` registered; **`D10_COMPUTE_H` set**
   (`FACT`: `None` in `run.py` on `g4-freeze-prep`; 8.95 h by `d10_pilot_final.md` section c) and how PR2 and the
   other runs count (O-5).
2. Plan provenance (P-192 NR2 a): `$P -B experiments/E9_scored_g4/plan_provenance.py --workers 3 --out <freeze log
   dir>/plan_provenance.json` recompiles every scored draw and every skipped draw; byte identity required. Time
   (`INFERENCE`): 18-20 min per compile; 30+ compiles ≈ 3.3 h on 3 workers (~10 h serial); 3 × 0.62 GB.
3. Freeze tests: `bash tools/freeze_tests.sh --dry-run && G4_SELFCHECK_RESULTS=experiments/E9_scored_g4/pilot_r2/
   run/results G4_SELFCHECK_KEY=PR2/s<step 1 key> bash tools/freeze_tests.sh` (P-200 (3); the default is still
   `D10/s28145`, `tools/freeze_groups.py:60`; `PROPOSAL` brief A6: change the non-frozen defaults). "About 3 h or
   more", including the ~3 h real-simulation selfcheck; `FREEZE TESTS RESULT: PASS` needs 0 failed, 0 skipped.
   `FACT`: `tools/test_run_logged.py` and `tools/test_post_pilot_check.py` are in no freeze group (run by hand);
   P-200 (4) adds the three PR2-report tests to `EXTRA_REST`.
4. Zero-diff with HEAD = the freeze commit (runbook step 7 commands); both empty.

## 8. Dry run (A; after the freeze)

`$P -B experiments/E9_scored_g4/run.py scored --dry-run`. `FACT` (`run.py:1311-1335` on `g4-freeze-prep`): it
refuses while `FROZEN = False`; otherwise it runs `load_trials` (scramble, plan binding, meta, seed ranges) and the
`scored_list.py` rules, prints the per-block counts and returns before any git, memory, disk or frozen-path check and
before any worker or simulation. So it does not replace steps 7.4 and 9.

## 9. Memory and disk gate (runner; U keeps headroom)

- `FACT` (`run.py`): a start refuses when MemAvailable < `config.min_free_mem_gb` or free disk < 5.0 GB (P-189); before
  each tour the runner waits for memory (polls; `MEMWAIT` lines) up to 6 h (P-186 (3)), then stops with an
  interruption (exit 3). Value: step 1.
- U: `free -g` before each start; other WSL jobs (the other project, P-185 (3)) must leave the margin; one tour at a
  time (P-187 #15 a).

## 10. Scored launch (U; ~78-84 h)

Runbook step 14 command (`run_logged "$LOG" $P -u experiments/E9_scored_g4/run.py scored`; exit 3 = interrupted).

- Time (`INFERENCE`): ~187 min per clean tour by the D28 wall model with rank 8 excluded → ~62 h for 20 clean tours;
  ~14 h for the 10 fault tours; the runbook's "~78 h serial ... at most +6.4 h from the gate" (sheet step 14). PR2's
  measured per-tour wall (D36 section c) should replace the model before launch (`PROPOSAL`).
- Cap (`FACT`, `run.py`): `COMPUTE_CAP_H` = 120 h; the "compute used" line turns STOP-AND-REPORT above it; the runner
  does not stop itself, U does (P-187 #18 a).
- **Gap G4:** no `run_scored.sh` launcher (runbook step 14 `PROPOSAL`: modelled on `fault_smoke_d3/run_smoke.sh`, with
  refusals, `start<k>.log` and an explicit resume). The bare command works; the launcher would remove operator
  error (wrong log file, missing exit line). Not a frozen path.

## 11. Interruptions and resume

- `FACT` (`run.py:1309` on `g4-freeze-prep`): `--stop-after` is smoke only, so the scored run has **no deliberate
  kill-and-resume**; that check was PR2's (P-196, P-200 (1)). A scored resume happens only after a real interruption.
- Resume = the same command; at most 6 starts (`MAX_STARTS`); each resume checks the manifest, the registered list and
  the frozen paths against the first start (`resume_problems`, D-4 a dirty-path refusal). One tour (≤ ~3 h) is lost
  per interruption. `PROPOSAL` (§7.3, verdict docstring step 4): commit `STARTS.txt`, `LEDGER.txt` and
  `SELFCHECK_RUNS.txt` after each start.
- An INCOMPLETE run after 6 starts, or a stop for the cap / abandonment, is handled by `verdict.py --run-stopped`
  (P-192 NR1 a; F2 open).

## 12. §7.6 re-runs (U; ~6 h)

`$P -B experiments/E9_scored_g4/selfcheck.py rerun experiments/E9_scored_g4/results G4-1/s33000 --as-runner-worker`
and the same for `G4-1/s33001` (P-187 N-R3-3 a); results go to the registered `selfcheck_runs/` folder, hash-chained.
`INFERENCE`: about one tour each (~3 h).

## 13. Verdict (A; minutes)

`$P -B experiments/E9_scored_g4/verdict.py experiments/E9_scored_g4/results --mode scored` (integrity twice,
criteria, registered-list re-check, selfcheck folder). Exit 0 PASS, 1 NOT PASSED / INCOMPLETE, 4 INVALID /
RERUN_REQUIRED; "final" only with FROZEN, nothing unresolved. A NOT PASSED is the G4 result (P-188 D-6 a). Runtime on
30 full records UNVERIFIED (runbook UNVERIFIED item 3). Then records, verdict file and logs committed, and the G4
DECISION_LOG row (U approves wording).

---

## Gaps found (tools or decisions missing; none fixed here)

| # | Gap | Blocks | Who | `PROPOSAL` |
|---|---|---|---|---|
| G1 | No script repeats the §3.4 unused-seed search | the scored-block record at the freeze | A writes, U approves | read-only git-grep script over all branches |
| G2 | Scored-mode plan checks (clearance, allowed edges) in `run.py load_trials` not written, though §3.3 (2) claims them; `AuditedSim` test (§7.7) also open | rev-3 text vs code agreement | U (O-9; write or strike) | decide with O-9; if written, before step 3 |
| G3 | No `scored_trials.json` filler | step 5 | A writes after U's go | copy-only filler + synthetic tests before step 3 |
| G4 | No `run_scored.sh` launcher | nothing (bare command works) | A writes, U approves | modelled on `run_smoke.sh` |
| G5 | `D10_COMPUTE_H` = None; PR2 and other runs' accounting (O-5) | the cap line | U | set at the freeze commit |
| G6 | Selfcheck defaults still D10 (`freeze_groups.py:60`, `freeze_tests.sh` comment) | nothing if env vars are passed | A | change non-frozen defaults (brief A6) |
| G7 | Allowed-set tag for the scored compile undecided | step 3 | U | `k8-x568-sg10` |
| G8 | `scored_list.py` comment on `min_free_mem_gb` stale after P-200 | text only | A | replace with "P-200 (2)" (scoring change) |
| – | Done here: P-200 (2) threshold tool | – | – | `experiments/E9_scored_g4/pr2_mem_threshold.py` |

(Table as first written; G1, G3 and G4 are now tooling ready, see the next section.)

---

## Gap status after the tooling work (2026-12-19; `FACT` unless marked)

Line numbers: `run.py`, `scored_list.py` and `PREREG_REV3_CANDIDATE.md` at `g4-freeze-prep` `0f0258a` (the
versions to be frozen); `tools/` at this branch (= `main` `da155ab`); runbook and `check_plans.py` at
`g4-launcher-fix` `2a7e8ae`. Test counts are pytest runs in WSL (`OMP_NUM_THREADS=1`, `PYTHONPATH=src`), all exit 0.

### Tooling ready (untested on real data)

| Gap | Tool (commit) | Tests | What it refuses / how it decides | Still needs |
|---|---|---|---|---|
| G1 | `experiments/E9_scored_g4/seed_search.py` (`3bf489b`) | `test_seed_search.py`, 22 (synthetic trees and git repo, fake block 990000-990999) | Never opens `pilot_r2/run` or `pilot_r2/logs` (tree or branches; refuses a root or report inside them); PR2 counted from its committed `trials.json`. PASS = no STRONG hit (record/plan file name, JSON seed/draw field, tid or plan reference, LEDGER/STARTS line, PR2 trial) outside the acknowledged list; REVIEW hits (text, DECISION_LOG approvals with row id) listed with file:line for the hand reading. Built-in acknowledged: the two uses §3.4 names (`coverage_x56_533000.json`, `tests/test_g4_criteria.py`) | U approves running it on 33000-33999 (offset 500000, step 1000, `--rmax` chosen by U) and the record; U decides any `--ack` entry (`INFERENCE`: planner-only uses of draws 533xxx cited in §3.1, e.g. `D35_stand_gate/results/gate_cost.json`, are not on §3.4's list and may report as STRONG); in a Windows-git worktree pass `--git ".../git.exe"`. Smoke on this worktree with a fake block: PASS, 3 min 42 s, 137 MB, 32 branches, 164 files > 3 MB not read (listed) |
| G3 | `experiments/E9_scored_g4/fill_scored_trials.py` (`095256a`) | `test_fill_scored_trials.py`, 19 (fake seeds, synthetic plans); also 19 passed against `g4-freeze-prep` `run.py` / `scored_list.py` | Copies, never chooses: the seed-list file must equal `scored_list.skeleton()` field by field (holds by parity, §3.2 / P-187 #12 a / R4; nothing else assigns a hold); skips in draw order with R10 provenance and evidence; harness failures, inconsistent plans (scramble, meta, gate, fail), differing compile args/tag/note refused; a missing replacement draw stops with exit 3 and names the draws; never writes the registered path or over a file; fake block refused outside test mode. Validation: `run.load_trials` + `scored_list` R1-R10 (the checks `run.py scored --dry-run` makes; the dry-run itself does not simulate, `run.py:1327-1334`, but refuses while `FROZEN = False`, `run.py:1311-1312`, and reads only the registered path, `run.py:1317-1319`) | U: whether the `--skeleton` JSON is the "registered seed list" input (`PROPOSAL`: yes); the `min_free_mem_gb` value (P-200 (2)); approving the list. `FACT` from the code: with 30 trials D6 admits **one** skipped draw (1/31 = 3.2 %); two (2/32 = 6.25 %) stop the freeze (`scored_list.py:364-370`) |
| G4 | `experiments/E9_scored_g4/run_scored.sh` (`1cc966b`) | `test_run_scored.py`, 24 (fake `$P` with a spawn-pool + `os._exit(3)` stand-in, synthetic git repo, `RUN_SCORED_TEST=1`; the real repository is refused in test mode) | One start per invocation through `run_logged` (sourced from `tools/run_logged.sh`). Refuses: `FROZEN` not True; `G4_FREEZE_COMMIT` unset/unknown/not an ancestor, a FROZEN_PATHS entry differing from it, dirty or untracked; list/plan/launcher/`run_logged.sh` uncommitted or changed; any tracked change; another MuJoCo job or launcher; memory gate P-200 (2) (value ≥ 2.0, multiple of 0.5, equal to `G4_MEM_THRESHOLD_JSON` when given, MemAvailable ≥ it) and disk (P-189); a failing `run.py scored --dry-run` (run first); stdin not a terminal (P-186 (5)). Never restarts: `RUN_DONE` ends it; a MANIFEST needs U's `--resume` (refused without a MANIFEST, after an exit-0 start, at 6 starts) | `tools/run_logged.sh` on the branch it runs from (g4-launcher-fix merge; until then its tests skip; the `RUN_LOGGED_SH` override was removed, merge rehearsal 2); U approves the launcher, the new operator input `G4_FREEZE_COMMIT`, and the log folder `scored_logs/` (runbook step 14 names `scored_run_log.txt` for the bare command, `docs/G4_POST_PILOT_RUNBOOK.md:568` on `g4-launcher-fix`) |

### Decisions or freeze-time edits (no tool can close them)

| Gap | Where (file:line) | Kind | Who / when |
|---|---|---|---|
| G2 | Claim: `PREREG_REV3_CANDIDATE.md:620-629` (§3.3 (2): scored-mode `load_trials` checks `chosen.clear_m` against 15 mm / 10 mm and each op's edge against the allowed set) and `:1686-1687` (§10 item 3 "Open"); code: `run.py:306-398` (`load_trials`; its scored branch `:357-361` checks only the condition and fault), no `clear_m` reader in `experiments/E9_scored_g4/*.py`. `AuditedSim` test: `PREREG_REV3_CANDIDATE.md:1340-1343` (§7.7), not in `tests/` | decision (O-9): write the check in the frozen `run.py` before the freeze (allowed after a passing PR2 under O-9 (A)), or strike the claim from §3.3 (2) and §10 item 3 | U, before step 3 (the check, if written, must exist before the plans are judged) |
| G5 | `run.py:223` `D10_COMPUTE_H = None` (counted as 0 in the compute line, `run.py:1016-1028`); value 8.95 h by `d10_pilot_final.md` section c; how PR2 and the other runs count toward `COMPUTE_CAP_H` (`run.py:221`) is O-5 | freeze-time edit of a frozen path + decision O-5 | U decides O-5; A sets the value in the freeze commit |
| G6 | `tools/freeze_groups.py:54` and `:136` (default `G4_SELFCHECK_KEY` = `D10/s28145`), `:53`/`:135` (default results = the D10 pilot); `tools/freeze_tests.sh:11-12` (comment) | non-frozen default change to the P-200 (3) record (`PR2/s<lowest seed with a ledger line>`), or pass the env vars at the freeze run | A after the P-200 (3) value is read (brief A6); not blocking if the env vars are passed |
| G7 | Allowed-set tag: runbook `docs/G4_POST_PILOT_RUNBOOK.md:495` (`--allowed-tag k8-x568` in the scored compile) vs `:431`/`:501` and `pilot_r2/check_plans.py:141` (`k8-x568-sg10`); `scored_list.py:137` (`COMPILE_ARGS_FREE`: chosen at the compile step, recorded in every plan's meta) | decision | U before step 3 (`PROPOSAL`: `k8-x568-sg10`, so `check_plans.py`'s default and the filler's same-tag check agree) |
| G8 | `scored_list.py:511-512` (comment "re-derivation from the round-2 pilot of record is open (P-199)") and the docstring `:62-65` (same text); on `main` the value itself is `None` (`scored_list.py` SKELETON_CONFIG on `da155ab`) | freeze-time text edit (P-200 (2) decided the rule); value change only with the DECISION_LOG row if PR2 gives > 2.0 | A in the freeze commit (or with the P-200 (2) value row) |

---

## Gap status, 2026-12-19 evening (one row per gap; supersedes the two tables above where they differ)

Work of this session: every gap was either closed as a plain engineering item in non-frozen files (test first) or
kept as a decision item whose options and exact diffs are in `docs/G4_FREEZE_EDITS_PROPOSAL.md` (Appendix A option
diffs, Appendix B recommended set, Appendix C tests). **Re-validation today (`FACT`)**: in a throwaway clone (push
disabled, deleted) holding the merge-plan 9.6 tree (main `3a52572` + `g4-launcher-fix` `f8510f7` + `g4-pr2-report`
`3399496` + the P-200 (4) patch + `g4-freeze-prep` `0f0258a` + `g4-d45-inject` `d086e72` + `g4-tour-gif` `a8fc89c` +
`g4-postpilot-prep` `1fec356` + `g7-repro-guide` `4d05233`), every option diff named below `git apply --check`s clean on
the merged tree (E1A, E1B, E1C, E2A, E2B, E2C, E3A, E4A, E4B, E5A, E7A, Appendix B; Appendix C on B), and B, C, E3A,
E4A, E7A applied in sequence were the freeze state of the scored-run rehearsal
(`docs/G4_SCORED_RUN_REHEARSAL_2026-12-19.md`), which reached a final PASS on synthetic records. No frozen file was
edited in a real worktree.

| Gap | Status | What closes it / what is left | Evidence |
|---|---|---|---|
| G1 seed search | **closed (tooling)**; the record is U's act | `seed_search.py` (`3bf489b`); the freeze-time command with `--own` is now written in step 2 (rehearsal M4). Left: U approves the run on 33000-33999, `--rmax`, any `--ack` (E9A / E9B) and the record | rehearsal: fake block PASS with `--own` (2 min 43 s, 83 MB); freeze rehearsal 5.1: FAIL without `--own` on a used block |
| G2 scored plan checks / `AuditedSim` | **decision item** (U, O-9) | options E1A (run.py run-time check), E1B (strike the claim), E1C (freeze-step gate G6 in `check_plans.py`, waive `AuditedSim`); recommendation **C** with R-30 A (in Appendix B). All three apply on the merged tree | E1C's G6: 12/12 committed PR2 plans PASS (rerun today on the committed plans, JSON only); synthetic plans fail G6 by construction (rehearsal SR-8) |
| G3 filler | **closed (tooling)** | `fill_scored_trials.py` (`095256a`); rehearsal: skip -> exit 3 with the draw to compile -> replacement -> exit 0, `scored_list.py` check exit 0. Left: U approves the list; the hand copy to the registered path at the freeze commit (rehearsal M2, now written in step 5 below) | rehearsal section 2 |
| G4 launcher | **closed (tooling)**; one bug fixed today | `run_scored.sh` through a SIGKILL, an interruption and completion; refusals fired. Fixed (test first): a start killed by a signal is named (exit 128+N) instead of only the exit-3 text (rehearsal SR-3; this branch). `tools/run_logged.sh` dependency is met by merge 1 (launcher-fix). Left: U approves the launcher, `G4_FREEZE_COMMIT`, `scored_logs/` (E7A / E78A); the commit-after-each-start interaction (rehearsal SR-4, `PROPOSAL`) | rehearsal section 2; `test_run_scored.py` 25 passed in the merged clone |
| G5 compute cap | **decision item** (U, O-5) | E2A (`D10_COMPUTE_H = 8.95`, D10 + scored only; recommended, in Appendix B), E2B (every G4 run), E2C (elapsed limit) | E2A's line seen in the rehearsal: "compute used 8.9 h of the 120 h cap" at start 1 (cosmetic rounding, SR-10) |
| G6 selfcheck defaults | **decision / after PR2** (A applies E3A once the key is read) | E3A (non-frozen `tools/`): applies on the merged tree; the key must be read from PR2's `LEDGER.txt` (`post_pr2.sh derive` prints it). Until then pass the env vars (E3 option B) | applied in the rehearsal clone; `freeze_groups.py list` exit 0 |
| G7 compile tag | **decision item** (U) | E4A (`k8-x568-sg10`, recommended) / E4B (`k8-x568` + `--allowed-tag` on every gate run); both apply on the merged tree (runbook on `g4-launcher-fix`) | rehearsal used `k8-x568-sg10`: filler's one-tag R10 check and `check_plans.py`'s default agree |
| G8 stale comment | **freeze-time edit** (A, in the freeze commit) | E5A (in Appendix B); a value change only if PR2's rule value is above 2.0 (with its DECISION_LOG row) | applied in the rehearsal clone |
| new: SR-5 carry trigger | **decision item** (frozen `criteria.py`) | exact diff + test in the rehearsal record section 5.1 (report only) | validated in a clean clone worktree; D10 records unchanged |
| new: SR-6, SR-7 | **decision items** (U) | SR-6: does `--run-stopped` need the §7.6 re-runs for a final NOT PASSED; SR-7: a committed `tools/verify_g4.py` | rehearsal section 5 |

Step 5 addition (rehearsal M2, `FACT` from the tool): the filler never writes the registered path; at the freeze
commit `cp <approved list> experiments/E9_scored_g4/scored_trials.json`, and commit it in the same commit as the
compiled plans folder (`run_scored.sh` refuses an uncommitted plan; run.py hashes plans by repository path).

---

## Machine time and disk for the scored run (estimate, 2026-12-19; no new simulation)

Sources (`FACT` unless marked): the six committed D10 records (`pilot_d10/run/results/D10/*.json`: `wall_s`,
`ops_completed`, `peak_rss_mb`, file sizes; read today); the D28 wall model (375 s per handoff or carry, 470 s per
turn; `pilot_r2/check_plans.py` docstring), applied to the 12 committed PR2 plans and the 6 D10 plans (run today, JSON
only); `d10_pilot_final.md` section c (8.95 h total, as cited in the proposal E2); the scored-run rehearsal (launcher
and verdict mechanics only; synthetic timings are not tour times). PR2's own per-tour wall (D36 section c of the PR2
report) does not exist yet and must replace these numbers before the launch (`PROPOSAL`, as step 10). The partial PR2
report committed on `g4-pr2-report` (2026-12-18 21:04Z) holds 0 records.

**Per tour (`FACT`, D10).** Full tours: s28145 22 ops 2.53 h, s28146 30 ops 2.59 h (model 2.45 h and 3.28 h: measured
/ model = 1.03 and 0.79). Safe-stopped tours: 0.48-1.57 h at ops 7-22 (measured / model to the stop op 0.56-0.63). Peak
RSS 683-1138 MB. Record + arrays 23.6 MB (22 ops) and 25.7 MB (30 ops) for full tours, 6.9-22.3 MB for stopped ones.

**Scored run (`INFERENCE`).** The PR2 plans (22-32 ops, model 2.45-3.49 h, mean 3.00 h over the core ten) stand in for
the scored plans (same compiler, tag and gate).

| Part | Count | Per tour | Total |
|---|---|---|---|
| G4-1 clean, full tours | 20 | 3.00 h model x 0.79-1.03 = 2.4-3.1 h | 47-62 h |
| G4-2 TF1 (retry, then full tour) | 2 | as clean | 4.7-6.2 h |
| G4-3 / G4-6 TF2, TF5 (stop at the first B receive after the first turn) | 4 | model to the fault op 0.23-0.76 h (mean 0.49) x 0.6-1.0 | 1.2-2.0 h |
| G4-4 / G4-5 TF3, TF4 (stop at the second turn) | 4 | model 0.57-1.09 h (mean 0.92) x 0.6-1.0 | 2.2-3.7 h |
| **scored run, no interruption** | 30 | | **55-74 h (2.3-3.1 days)** |
| §7.6 re-runs (step 12) | 2 | as clean | 4.8-6.2 h |
| per interruption | | one tour lost (<= 3.5 h) + resume overhead (< 1 min, rehearsal) | |
| low-memory wait | | at most 6 h per tour (P-186 (3)) | |

This is below the earlier 78-84 h (runbook sheet; D28 model without the measured/model factor); the upper end
(74 h) is the model alone. With the cap rule of E2A the compute line starts at 8.95 h and stays below 120 h even with
two interruptions (8.95 + 74 + 7 = 90 h). Before the run: compile ~3.3 h (31 draws incl. one replacement, 3 workers),
plan provenance ~3.3 h, freeze tests ~3 h+ (step 7), seed search ~3-4 min (2 min 43 s in a 2-branch clone, 3 min 42 s
in this 32-branch worktree), verdict and re-score minutes (9 s on the 30 synthetic records; real records are ~25 MB, so
`INFERENCE` 1-4 min; the D36 report took 45-203 s on ten PR2-shaped records built from the D10 data, freeze rehearsal section 3). Whole chain from the freeze decision: about
3 + 3 + 3 + 55-74 + 5-6 = **69-89 h**, plus D-3 (5-8 h) and interruptions.

**Disk (`INFERENCE` from the D10 sizes).** 22 full tours x ~26 MB (PR2 plans average 27 ops) ≈ 0.57 GB; 8 stopped
fault tours x ~7-10 MB ≈ 0.07 GB; 2 re-runs ≈ 0.05 GB; logs, manifest, verdict files < 10 MB; 31 compiled plans
≈ 4 MB (the 12 PR2 plans are 1.5 MB). Results ≈ **0.7 GB**, and about the same again in `.git` once committed (`.npz`
are already compressed) ≈ **1.4 GB** total, inside the P-189 gate of 5.0 GB free (P-189's own figure: ~1.1 GB for 30
tours + 2 re-runs). `FACT` today: C: has 632 GB free (`df -h /c`).

**Two runs in parallel (`INFERENCE`; not allowed by the recorded decisions).** P-196 (one MuJoCo job at a time) and
P-187 #15 a (`SCORED_WORKERS = 1`; run.py refuses another worker count in scored mode) exclude it today; it would be a
decision plus a frozen runner change. Memory rule used for the question: each concurrent tour is budgeted at 1.5 P
(P = largest measured tour peak RSS, D10 1.14 GB -> 1.7 GB, the P-200 (2) factor) and MemAvailable must stay at or
above `min_free_mem_gb` (2.0 GB) after all budgets. `FACT` today: WSL has 14 GB total and 8.0 GB available with PR2's
one tour running (`free -g`, 18:43Z). With PR2 ended about 8.0 + 1.1 = 9.1 GB would be available; two scored tours
budgeted at 2 x 1.7 GB leave ≈ 5.7 GB >= 2.0 GB. So memory would
allow two concurrent tours (and 16 CPU threads are available); the wall time of the scored run would fall to about
28-37 h plus a contention penalty that has never been measured (`ASSUMPTION`: 10-20 % per tour). The same rule says a
G6 or D45 job beside the scored run fits in memory, but P-196 forbids it as well.
