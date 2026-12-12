# G4 freeze-readiness proposal: every open item, a recommended resolution, and the critical path to a freeze

**Status: `PROPOSAL`, not in force, not a decision.** Written 2026-12-10 against `main` at `ef7d350` (draft revision 2,
`experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md`) and branch `p185-seqtour` at `ecdc647` (worktree
`C:\dev\Rubiknetic-p185`, not merged). Nothing here changes the draft, the code or the decision log. Every
recommendation needs the user's approval (user items) or is a mechanical fix to be done and reviewed (mechanical items).
No simulation was run for this file. No seed is chosen here beyond the ranges already assigned in
`docs/DECISION_LOG.md` (P-181, P-183 D3, P-183 D10); where a draft recommendation maps trials onto those ranges, it is
repeated as the draft's recommendation and marked as a user decision.

Labels as the draft: `FACT` (file:line, commit or command output given), `INFERENCE`, `ASSUMPTION`, `PROPOSAL`.
"Blocks" says whether an item blocks the **D10 pilot** (P-183 D10, run through `run.py` as smoke run and RSS measurement
per P-185 (1)), blocks the **freeze**, or **neither**.

## 0. Evidence gathered for this proposal (offline only)
- `FACT`: `pytest` in WSL (`~/.venvs/rubiknetic`, `OMP_NUM_THREADS=1`) on `main` `ef7d350`:
  `tests/test_g4_criteria.py tests/test_g4_handoff_pose.py tests/test_scored_g4_runner.py tests/test_g4_fault_analysis.py`
  → **354 passed, 0 skipped**, 15.9 s.
- `FACT`: `criteria.all_turns(rec, clean=True, before_op=fault.op)` and `criteria.tf5_latency` called ad hoc on the 19
  committed fault records (`seq_dev/faults/` 5, `seq_dev/faultpilot/` 10, `seq_dev/p184/faults/` 4): every record has
  exactly one pre-fault turn; **no pre-fault turn fails any §5.2 check** other than the P-185 (1) state field
  (`observed_state`), which records on `main` do not carry. TF5 last-contact latency: 28134 −1.745 s, 28144 −0.050 s,
  P-184 rerun of 28143 +0.040 s (all PASS); every P-184 TF5 rerun stopped by A7d (`"A7d: drop suspected"`), none by
  branch (ii). The pre-P-184 28143 record is NOT_CHECKABLE (no A7d drop; stopped "A2/I1 failed", KNOWN).
- `FACT`: `E9_scored_g4/handoff_pose_recorded.json` (`ef7d350`) summary: largest per-handoff core translation relative
  to the receiver over every committed record is **0.315 mm** (D26 tour 28125 straddle, receiver A) and **0.299 mm** on
  seq_tour records (28142 straddle TF4, receiver A), limit 1 mm; rotation NOT_CHECKABLE on every handoff (no orientation
  recorded); `d8_judgeable_on_seq_tour_records: false`. D26 single-handoff records' own stored rotation (not judged)
  reaches 0.913° (limit 2°).
- `FACT`: the six D10 plans (`D28_g4_planner/results/compiled/pilot_d10/seq_528145..528150.json`) have
  `meta.seed = s + 500000` and `meta.moves == " ".join(random_scramble(6, s + 500000))` for s = 28145-28150, `fail`
  None, so they pass `run.py` `load_trials`' plan checks (`run.py:249-260`) as written. Handoffs (b+a receives) 12-16,
  carries 2-8 per plan; the first B receive after the first turn is at op 1-7 and the second turn at op 4-9 (every plan
  has an eligible op for every fault under D7).
- `FACT` (observation in this session, 2026-12-10 11:09, `free -m` and `ps` in WSL; **not a repo record and not a peak**):
  WSL MemTotal 14823 MB, MemAvailable 6334 MB; the running P-184 `indep_check.py --mode poison` (D22 prefix to handoff 2)
  had RSS 595 MB after 14 min; the other project had four `pytest` processes of 1.13-1.67 GB started 1 min 55 s
  earlier, one training process 0.67 GB and a forkserver child 0.55 GB.
- `FACT`: `git diff --stat p185-seqtour...main` and `main...p185-seqtour` touch disjoint files (branch:
  `seq_tour.py`, `run.py`, `SEQ_TOUR_PATCH_PROPOSAL.md`, `tests/test_d28_seq_tour_static.py`; main since `3bcec6f`:
  `analyze_faults.py`, `criteria.py`, `handoff_pose.py(+json)`, the draft, `PHASE_5_G5_PLAN_DRAFT.md`, three test files).
  `INFERENCE`: the merge has no textual conflict.
- `FACT`: `seq_dev/p184/indep/indep_clean.json` (untracked, written 10:34): clean run 193,262 steps, no harness error,
  `state_matches_expected` true; the poison run was still running at 11:09 (`ps`). No comparison exists yet.

## 1. Summary
- **User decisions needed (top 5, details in §2-§4):**
  1. Q6 fault block sizes: **n = 2 per fault, one per hold (10 fault tours)**.
  2. Q7 seed sub-blocks and order (inside P-183 D3's 33000-33999): **clean 33000-33019, even seed c1 / odd straddle;
     faults 33500-33509 in the order TF1-TF5, c1 then straddle; §7.6 re-run = the first clean trial of each hold**.
  3. Q3 memory rule: **`min_free_mem_gb` = max(2.0, 1.5 × largest D10 peak RSS, rounded up to 0.5 GB)**, checked at
     every start and **before each tour by waiting (logged), not by interrupting**, because interruptions count against
     the 6-start cap; pilot runs with a provisional 2.0.
  4. D8: **judge the per-handoff pose change (≤ 1 mm / 2°)** in clean tours and in TF1's non-faulted handoffs, provided
     `phase_end_core_pose` is merged, `criteria.py` computes it, and the D10 pilot gives no NOT_CHECKABLE handoff; a D10
     FAIL returns to the user before the freeze.
  5. Q5 / TF5 restatement: **accept branch (ii) ("A2/I1 failed (A separated)", UNKNOWN) in S1/S5 and judge the 0.2 s
     latency against whichever rule stopped the tour**.
  Q1 (remove the stored-pass clause), Q2 (runner reasons `OTHER`, verdict table §2) and Q4 (pre-fault turns judged) can
  be approved as the draft recommends.
- **D10 pilot blockers (§4-§7; list in the report):** `p185-seqtour` not merged; P-185 (1)'s post-patch checks (bitwise regression 29899 and
  28129, static tests, `indep_check.py`) not run; no smoke trials file (its config needs `min_free_mem_gb`,
  `min_free_disk_gb`, `failure_reason_map`, `seed_ranges`); the in-progress P-184 `indep_check.py` should finish first
  (shared memory). Recommended but not strictly blocking: the runner changes of Q2/Q3 before the pilot, so the pilot is
  the smoke run of the final runner.
  - *Erratum 2026-12-11:* these blockers were cleared before the pilot: P-184 `indep_check` PASS (`ec99c3d`); merge
    `de6b231`; P-185 (1) post-merge regression, `indep_check` and tests PASS (`460cec1`); runner memory messages
    (`ff1a267`); smoke trials file with `min_free_mem_gb` 2.0, `min_free_disk_gb`, `failure_reason_map`, `seed_ranges`
    (`734e6ad`). The Q3 per-tour wait was not coded before the pilot: P-186 (3) (`5f61d85`) records it as added after
    the pilot, before the freeze.
- **Critical path (§8):** merge → post-merge checks → runner fixes + smoke trials file → D10 pilot (about 16.6 h
  serial, `INFERENCE`) with criteria/verdict code, scored compile and revision 3 written in parallel offline → pilot
  analysis and threshold → reviews → approval → freeze → selfcheck at the freeze commit.

## 2. Open questions of draft §9.2 (`experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md:485-513`)
| # | Item | Status (evidence) | Recommended resolution | Alternatives | Blocks | Who |
|---|---|---|---|---|---|---|
| Q1 | §5.6 "stored pass differs from the recomputation" | No producer: `seq_tour.py` and `run.py` write no `pass`; `criteria.py:1010-1011` compares one if present; `tests/test_g4_criteria.py:730` tests it | (a) remove the clause from §5.6; in `criteria.aggregate` replace the comparison by "a record carrying a `pass` key is INVALID" (guards against a second verdict path); update the test | (b) runner stores a pass (second verdict path; not recommended) | Freeze | User (then mechanical) |
| Q2 | Failure reasons; no void-start category in `docs/VALIDATION_PLAN.md:115-117` | `run.py:34, 278-283, 380-383` set reasons only for harness exception and void start, mapped by `failure_reason_map` (required, unset); G2 had no per-record taxonomy reason (no `failure_reason` in `E8_scored_g2/`) | `failure_reason_map = {"harness_exception": "OTHER", "void_start": "OTHER"}` (a static map cannot tell a numerical error from a code bug; the traceback and `void_reasons` stay in the record). Verdict assigns the reason of every failing record from the **first failing criterion id** in the order 5.1 → 5.2 → 5.3 → 5.4 → 5.5 → 8, by a fixed table registered before the freeze: 5.1 numerical → `SIM_NUMERICAL_ERROR`; other 5.1 (harness, edit/model audit, magnets, t0, pre-t0, ops-recorded) → `OTHER`; 5.2 oracle, drift → `WRONG_LAYER_TURN`; 5.2 state, 5.4 final-state → `ILLEGAL_CUBE_STATE`; 5.2 turn-error, rollback, 5.4 residual-end → `INCOMPLETE_FACE_TURN`; any penetration → `CUBIE_PENETRATION`; 5.2 causality, drive → `CONSTRAINT_IMPULSE`; any contacts → `ROBOT_COLLISION`; 5.2 core-slip, core-rot → `CONTACT_SLIP`; 5.2 guard → `EXCESS_FORCE`; 5.3 support, retries, A7d-drop, handoff-pose, 5.4 ops-completed, safe-stop → `HANDOFF_FAILURE`; 5.4 sequence, 5.5 any, 8 → `OTHER`. The reason is **reported only**, never part of pass/fail; all failing criterion ids are listed beside it | `SIM_NUMERICAL_ERROR` for harness exceptions (mislabels code bugs); no taxonomy reason at all (G2 precedent) | D10: needs a map value (provisional `OTHER` suffices). Freeze: table | User (table), mechanical (code) |
| Q3 | `min_free_mem_gb` and when it is checked | Required, unset (`run.py:31, 97, 737-745`); checked once per start (`run.py:756`); messages stale (`run.py:740, 744`); no peak RSS recorded for any G4 executor (§4) | See §4: pilot provisional 2.0 GB; scored = max(2.0, ⌈1.5 × P⌉₀.₅ GB), P = largest `peak_rss_mb`/1024 over the D10 records (formula registered before the pilot); check at every start (as now) and before each tour submission: if below, **wait** polling every 60 s, logged, wait time recorded in the record, up to 6 h, then interrupt (exit 3) | Interrupt at once (draft's recommendation; each one consumes one of `MAX_STARTS = 6` starts, `run.py:86, 771-773`); start-only check (no code change) | D10: provisional value. Freeze: final value and code | User (rule), mechanical (value, code) |
| Q4 | §5.2 for pre-fault turns of fault tours | `criteria.py:137-138` TBD; reported only (`criteria.py:895-896, 928-929`); `tests/test_g4_criteria.py:696` asserts None. §0: 19 committed fault records, 1 pre-fault turn each, 0 failures apart from the P-185 field | Judged (`FAULT_PREFAULT_TURNS_JUDGED = True`); a failure there fails the fault trial; update the test | Reported only (weakens the claim that every turn is correct) | Freeze | User (then mechanical) |
| Q5 | TF5 latency for branch (ii); TF5 expected decision | `analyze_faults.py:76-77` expects A7d only; `analyze_faults.py:131-132` maps any "A2/I1…" reason to `A2/I1`, so S5 (`:436-439`) expects KNOWN, while `seq_tour.py:400, 878` (main) labels "A2/I1 failed (A separated)" UNKNOWN; `criteria.tf5_latency` (`criteria.py:830-859`) looks only for an A7d decision, so a branch-(ii) stop is NOT_CHECKABLE (fails) under either answer. No recorded tour stopped by branch (ii) (§0) | Yes: latency judged for whichever rule stopped the tour (branch (ii) decision time = the failing H2_k online decision, as `analyze_faults.decision_time:224-227`); S1 accepts A7d or "A2/I1 failed (A separated)"; S5 expects UNKNOWN for the latter; code and synthetic branch-(ii) tests in `analyze_faults.py` (criteria loads it from source) and `criteria.tf5_latency` | Branch (ii) passes S1 with latency reported only (weaker than HD's 0.2 s) | Freeze | User (then mechanical) |
| Q6 | Fault block sizes | `criteria.py:132` TBD (used only in a report note, `:1040-1041`; counts are enforced by the registered trial list in `integrity.py`); draft §4 sizing rule n ≥ 2 | n = 2 per fault, one per hold, 10 fault tours (step-4 pilot size, P-181 Q4); margins: TF4 R2 0.075-0.080 s after B's opening; TF5 worst +0.04 s against +0.2 s. `INFERENCE`: about 14 h (2 TF1 tours run to the end, ~3 h each; 8 stopped tours, ~0.5-1 h each, draft §6) | n = 3 or 4 (more instances, +7-14 h); still not a detection rate | Freeze | User |
| Q7 | Seed sub-blocks; hold order; §7.6 re-run trials | Block decided (P-183 D3, `DECISION_LOG.md:262`); sub-blocks proposed (draft §3.4, §9.2 Q7); "alternated by trial index" (§3.2) does not say which hold comes first; §7.6 says "2 pre-listed scored trials (one clean per hold)" without naming them | As the draft: clean 33000-33019 in trial order, **even seed c1, odd seed straddle**; faults 33500-33509: TF1 c1, TF1 straddle, TF2 c1, … TF5 straddle; replacements only by §3.3's draw rule. §7.6 re-run: the first clean trial of each hold (33000 c1, 33001 straddle). Preview (not the recorded freeze search): `git grep` for 33xxx in tracked `.md/.py/.sh/.txt` finds only the draft, `criteria.py`, its tests, P-183 and a negative test string (`tests/test_scored_g4_runner.py:193`) | Odd/even swapped; re-run trials drawn by a pre-registered rule | Freeze (scored list) | User |

## 3. `criteria.py` TBD constants (`experiments/E9_scored_g4/criteria.py:131-145`)
| Constant | Status (evidence) | Recommended value / change | Alternatives | Blocks | Who |
|---|---|---|---|---|---|
| `N_FAULT_PER_TF` | None; comment says "[pending step-4 results]" (`:132, :141`), the draft now says "[pending: §9.2 Q6]" | `2` (Q6); fix the comment | 3 or 4 | Freeze | User (Q6) |
| `JUDGE_HANDOFF_POSE` | None. If set True today, `criteria.py:617-619` fails **every** clean record ("not computable"); it does not call `handoff_pose.py`. The rotation field `phase_end_core_pose` exists only on `p185-seqtour` (`ecdc647`; `seq_tour.py:94-105, 967` there); `handoff_pose.py:27-30, 290-300` reads it if present | `True`, after (1) the merge, (2) `criteria.py` loads `handoff_pose.analyse(rec, trace, phase_names)` from source after an import check (as it does `analyze_faults.py`, `criteria.py:157-183`), with the trace's `phases` array passed beside `tr`, (3) the TF1 rule below, (4) the D10 pilot gives PASS on every handoff with both components. Decide the rule now, before the pilot: a D10 NOT_CHECKABLE means the field is not working (mechanical fix, rerun); a D10 FAIL goes to the user (draft §8 rule) | Reported only (P-183 D8's fallback; no code change; weaker §5.3) | Freeze | User (D8 reading), mechanical (code) |
| `TF5_EXPECTED_RESTATED` | None; only adds an info note (`criteria.py:930-931`); setting it alone changes nothing | Replace by code: branch (ii) accepted in `analyze_faults` S1/S5 and `criteria.tf5_latency` (Q5), with tests; then drop the TBD | Keep A7d-only (contradicts approved P-184 (2) and draft §4.1) | Freeze | User (Q5), mechanical |
| `FAULT_PREFAULT_TURNS_JUDGED` | None; reported only (`:895-896, :928-929`) | `True` (Q4); update `tests/test_g4_criteria.py:696, 716, 752-756` | Reported only | Freeze | User (Q4) |

`FACT`: `tests/test_g4_criteria.py:752-756` asserts exactly these four TBDs and that all are None; it must be rewritten
with the resolutions (test that `unresolved()` is empty and `aggregate()["final"]` is True).

## 4. `run.py` required and unset settings (`experiments/E9_scored_g4/run.py`)
All five required config values live in the trials file (`run.py:29-38, 97`); the scored file
`E9_scored_g4/scored_trials.json` (`run.py:66`) does not exist yet; `FROZEN = False` (`run.py:71`).

| Setting | Status | Recommended value (derivation) | Alternatives | Blocks | Who |
|---|---|---|---|---|---|
| `min_free_mem_gb` | Required, unset; message cites "x workers" and "no other WSL jobs" (`:740, :744`) against P-185 (3) | See the derivation below. Pilot: **2.0** (provisional). Scored: **max(2.0, ⌈1.5 × P⌉₀.₅)** | Pilot-measured P + 50 % with no floor (draft Q3); a fixed 4.0 | D10 (provisional), freeze (final) | User (rule), mechanical |
| `min_free_disk_gb` | Required, unset; G2 used 2.0 GB of **disk** (`E8_scored_g2/run.py:66, 613-615`) | **5.0**. `FACT`: a full 3c tour's files are 19.2 MB (28128 c1: trace 13.0, signals 6.1, record 0.08 MB) and 18.4 MB (28129); scored plans need up to 18 handoffs (`results/coverage_x56_533000.json`); C: has 707 GB free (`df`, this session). `INFERENCE`: ≤ about 35 MB per tour, ≈ 1.1 GB for 30 tours + 2 re-runs; 5.0 gives > 4× headroom | 2.0 (G2) | D10, freeze | Mechanical |
| `void_policy` | Required | `"fail"` (P-183 D5; the only implemented policy, `run.py:286`) | – | D10, freeze | Decided |
| `failure_reason_map` | Required | `{"harness_exception": "OTHER", "void_start": "OTHER"}` (Q2) | Q2 alternatives | D10 (provisional ok), freeze | User (Q2) |
| `seed_ranges` | Required | Scored: `[[33000, 33999]]` (P-183 D3). Smoke (D10): `[[28145, 28150]]` (P-183 D10). `FACT`: `seq_tour.SEEDS_OK` (`seq_tour.py:72` on the branch) contains 28100-28199, and smoke mode passes no scored seeds (`run.py:793`), so the pilot seeds pass the executor's guard | – | D10, freeze | Decided (ranges); mechanical (file) |
| `workers` | Optional, default 1 | `1` (P-183 D11) | 2 only if 2 × P + threshold fits and the user agrees (D11) | – | Decided |
| `FROZEN_PATHS` | "PROVISIONAL" (`run.py:72-85`) | Set by the coverage test (draft §10 item 3). `FACT` today it lacks: `D28_g4_planner/analyze_faults.py`, which `criteria.py` executes at verdict time (`criteria.py:55, 172-183`); `E9_scored_g4/handoff_pose.py` (if D8 is judged); the modules `fresh_run.py` imports (`G3_env/diagnostics/squaring/sq_run.py`, `offset_fix/of_run.py`, `G3_env/residual/residual_arm.py`, `trials`; `handoff.py:56-57`, `fresh_run.py:32-33`); the tests that must be rerun at the frozen code (`tests/test_d28_seq_tour_static.py`, `test_g4_fault_analysis.py`, `test_g4_handoff_pose.py`) | – | Freeze | Mechanical |
| `FROZEN` | False | True in the freeze commit only (as P-141) | – | Freeze | User approval |
| Scored trials file | Missing | Written from the compiled scored list (§8 step 8) with the Q6/Q7 answers, D7 fault ops, `skipped_draws` | – | Freeze | Mechanical |
| Smoke trials file (D10) | Missing | `mode: "smoke"`, 6 trials 28145-28150, `exp` e.g. `D10`, `tid` = seed + hold, hold alternating (28145 c1, 28146 straddle, …), `plan` = `experiments/D28_g4_planner/results/compiled/pilot_d10/seq_<s+500000>.json`, `draw_seed = s + 500000`, `r = 0`, fault None, config as above. `FACT` (§0): these plans pass `load_trials`' checks | 4 tours (2 per hold) instead of 6 (saves about 5-6 h; fewer RSS and D8 samples) | D10 | Mechanical (count: user, within P-183 D10's 4-6) |

**`min_free_mem_gb` derivation (Q3).**
- `FACT` (recorded in the repo): no committed record, log or README gives a peak RSS for a G4 executor process
  (`seq_tour.py`, D26 `tour.py`/`handoff.py`, `two_arm.py`); searched: tracked `.md/.py/.sh/.txt/.log` files and the
  D26/D28/E8 records for "rss", "maxrss", "resident". From the next run on, `run.py` records `peak_rss_mb`
  (`ru_maxrss` of the one-tour worker, `run.py:357-362, 425`) and `free_mem_gb_start`, `loadavg_start` per record.
- `FACT` (nearest recorded figures, other workloads): `experiments/G3_env/env/README.md:14-15`: "each child is a MuJoCo
  process of ~0.5 GB resident … WSL has ~15 GB"; `experiments/ER9_anchored_core_layouts/PART_G_NUMBER_SOURCES.md:52`:
  110-125 MB (cube-only processes).
- `FACT` (memory events on this machine): G2 pilot 4, 3 × `ENOMEM` before the first step with another project running
  (`PHASE_2_G2_PREREGISTRATION.md:359-362`); D28 step 4: a two-at-a-time wave stopped by Claude Code's memory-pressure
  reaper while "another project's training jobs were using most of the RAM" (`D28_g4_planner/README.md:195-197`), and the
  one-at-a-time fault pilot stopped once by the same reaper (`README.md:232-234`); D26 host memory pressure
  (`D26_handoff_pilot/README.md:384, 912`). P-185 (3): the other project keeps running.
- `FACT` (one observation, this session; not a peak, not in the repo): see §0 (595 MB RSS for a running seq_tour-family
  process; the other project's use changed by about 5.8 GB within 2 minutes).
- `INFERENCE`: one tour needs well under the 2.0 GB floor, but this is unmeasured until the pilot; the real risk is the
  other project's growth during a 2-3 h tour, which no start-time threshold prevents. Hence the floor (headroom for
  growth) and the per-tour wait (no start consumed).
- `PROPOSAL` (procedure): launch the pilot and the scored run in the foreground of the user's own WSL terminal, not
  from a Claude Code background shell (corrected 2026-12-11: `setsid nohup` launched from Claude Code was reaped too;
  see the decision brief). An interruption is still handled by §7.3.
- `PROPOSAL`: G3's §6.7 cites G2's `MIN_FREE_GB` 2.0 as a free-memory floor; in `E8_scored_g2/run.py:613-615` it is a
  free-**disk** check. The 2.0 GB memory floor above is therefore an `ASSUMPTION` chosen here, not a G2 precedent.

## 5. Draft §10 items (`PHASE_4_G4_PREREGISTRATION_DRAFT.md:515-543`)
| # | Item | Status (evidence) | Recommended resolution | Alternatives | Blocks | Who |
|---|---|---|---|---|---|---|
| 10.1 | Step-4 fault development and pilot | Done (`3e973f6`, `1a78321`, P-184 reruns `49c989a`, `0e77962`); sizes open | Q6 | – | Freeze (sizes only) | User |
| 10.2 | D1-D11 answers | Done (P-183) | – | – | Neither | – |
| 10.3a | seq_tour record/runner interface, seed guard (P-185 (1)) | On `p185-seqtour` (`c8f1eaa`, `ecdc647`), not merged; main's `seq_tour` lacks `scored_tour`, so `run.py` would hit a load error and interrupt (`run.py:304-307`) | Merge (disjoint files, §0) | – | **D10** | Mechanical (git op on the user's standing authorisation) |
| 10.3b | Post-patch checks: bitwise regression 29899 c1 and 28129 straddle (`cmp_prefix.py`), static tests, `indep_check.py` | Pending on the branch ("Bitwise regression and indep_check pending", `c8f1eaa` message) | Run at the merge commit, one at a time (`INFERENCE` from logs: regression about 70 min for both in parallel, `logs/s4_regress*`; `indep_check` clean 1779 s per `indep_clean.json`) | – | **D10** (P-185 (1) "then") | Mechanical |
| 10.3c | `selfcheck` (draft §7.6) | Not written | Define it as the same `cmp_prefix` regression (29899 vs turn_dev4, 28129 vs 3c) run at the freeze commit; a thin wrapper, no new physics | A separate selfcheck script as G2 | Freeze | Mechanical |
| 10.3d | D8 per-handoff pose computation | `handoff_pose.py` exists (`ef7d350`, 70 tests); field on the branch; not wired into `criteria.py` | §3 `JUDGE_HANDOFF_POSE` | Report only | Freeze (if judged) | User + mechanical |
| 10.3e | Frozen-path coverage tests | Not written | Coverage test as G2 §6 (every loaded module and opened file frozen or a hashed artifact); then fix `FROZEN_PATHS` (§4) | – | Freeze | Mechanical |
| 10.3f | Kill-and-resume smoke run | To be the D10 pilot (P-185 (1)) | `--stop-after 1 --stop-point after_link` (G2's P-140 stop point: leaves a linked record without a ledger line and its temporary file), then resume **at once**: `FACT` the stop-point kill is `os._exit(3)` in the parent (`run.py:483`), so the spawned worker of the next tour keeps running until the resume stops it (`run.py:780`, `leftover_workers`) | `--stop-point after_ledger` (no reconciliation exercised) | **D10** (procedure) | Mechanical |
| 10.3g | All tests with 0 skipped (`G2_REQUIRE_SCENE=1`) | Not done at a final commit | At the freeze commit | – | Freeze | Mechanical |
| 10.3h | Code following §9.2's answers | Open | §2, §3, plus §7 N1-N4 | – | Freeze (runner parts: D10 recommended) | Mechanical |
| 10.4 | Scored plans compiled and hashed; exclusions listed | Planner-only 1000/1000 (`results/coverage_x56_533000.json`); not compiled | After Q6/Q7: compile the 30 draws 533000-533019 and 533500-533509 (hold-independent: `compile.py:5-12` checks both hold depths); D6 5 % rule; D7 fault ops; replacements +1000 r; `INFERENCE` about 2.3 h on 3 workers (6 plans took 1598 s on 3 workers, `results/compile_pilot_d10_k8x56.json`) | – | Freeze | Mechanical (user approves the list) |
| 10.5 | `indep_check.py` and regression at the final code | P-184 regression done (`874558e`); P-184 `indep_check` running (§0); after P-185 pending | Let the running P-184 check finish and record it (P-184 (4)); run both again at the merge commit (10.3b). `PROPOSAL` to save a rerun: if `git diff --name-only <merge> <freeze> --` the controller paths (seq_tour, handoff, signals, tour, two_arm, layout, fresh_run and its imports, `src/rubiknetic`) is empty, the merge-commit results stand for "at the frozen code"; the selfcheck (10.3c) still runs at the freeze commit | Rerun both at the freeze commit (+ about 2 h) | D10 (post-patch run), freeze | User (the zero-diff proposal), mechanical |
| 10.6 | Peak memory per tour; threshold | Not measured | D10 pilot records → §4 formula | – | Freeze | Mechanical (rule: user) |
| 10.7 | D10 pilot and report | Plans compiled (`a01ce92`); not run | 6 tours, one at a time (`INFERENCE`: about 16.6 h from the D28 wall model 375 s per handoff or carry and 470 s per turn over the six plans; the model gave 147 min for 28128, which took 135 min) | 4 tours | Freeze | Mechanical (count: user) |
| 10.8 | Reviews, approval, freeze commit | Open | One reviewer per round as G2 (G2 needed rounds up to 7, P-141); start a code/text round on revision 3 while the pilot runs, final round after the pilot analysis | – | Freeze | User |
| 10.9 | P-184 TF5 verified | Reruns pass; `indep_check` running; branch (ii) code open | 10.5; Q5 | – | Freeze | Mechanical |
| 10.10 | TF5 latency from last contact | Done and **committed** (`ff6148d`, `analyze_faults.py:560-660`, `criteria.py:807-859`); the draft still says "uncommitted" | Fix the text in revision 3 | – | Neither | Mechanical |

## 6. Draft §11 gaps (`PHASE_4_G4_PREREGISTRATION_DRAFT.md:545-584`)
| # | Gap | Status | Recommended resolution | Alternatives | Blocks | Who |
|---|---|---|---|---|---|---|
| 1 | P-177 vs P-178 on the sample-size source | Settled by P-183 D2 | Keep as disclosure | – | Neither | – |
| 2 | STEP4 proposal status line | Resolved (`4b2d156`) | – | – | Neither | – |
| 3 | `ok_all` lacks core slip | `criteria.py:76` judges raw `core_slip_mm` | None needed | – | Neither | – |
| 4 | Magnets / penetration not judged in dev checkers | `criteria.py` judges both | None needed | – | Neither | – |
| 5 | Pose change not a record field | Field on branch (`ecdc647`); `handoff_pose.py` | Merge; §3 `JUDGE_HANDOFF_POSE` | Report only | Freeze (if judged) | User + mechanical |
| 6 | seq_tour writes records, dev seed guard | Fixed on branch | Merge (10.3a) | – | **D10** | Mechanical |
| 7 | `test_g4_frames.py` pins D22/D26 tables, not compiled plans | Open | Keep the dynamic per-turn oracle (observed = commanded) as the check; state the limit | Add a static test over the 30 compiled scored plans' turn ops | Neither | Mechanical (optional) |
| 8 | Planning draws 178000-178999 inside G3's training range | Open | List the overlap in the recorded freeze-time seed search (offline symbolic draws, `INFERENCE` no contamination) | – | Freeze (seed search) | Mechanical |
| 9 | Shared guard F/T noise stream (`two_arm.py:457`, `default_rng(29000)`) | `INFERENCE` from code reading | Disclose as G2 §8 item 4 did; per-tour bounds stay descriptive (draft §6) | Confirm by an offline code trace through `FreshArm` (no simulation) | Neither | Mechanical |
| 10 | `phases/PHASE_4_BIMANUAL_AUTONOMY.md` "NOT STARTED"; its tasks 1 (solver integration) and 7 (naive vs manipulation-aware planning) not covered | Open | State in §12 that tasks 1 and 7 are outside the G4 gate; update the phase file's status separately (not a frozen path) | Add a planner comparison (more scope, not recommended now) | Neither | User (scope statement) |
| 11 | "one-layer" vs `c1` | Open | One glossary line | – | Neither | Mechanical |
| 12 | Stored pass | Q1 | Q1 | – | Freeze | User |
| 13 | TF5 branch (ii) in S1/S5 | Q5 | Q5 | – | Freeze | User |
| 14 | Failure reasons | Q2 | Q2 | – | D10 (map value), freeze | User |
| 15 | "x workers" / "no other WSL jobs" in `run.py:740, 744` | Open | Fix the messages with the Q3 code change | – | Neither strictly; do before D10 | Mechanical |
| 16 | Pre-fault turns | Q4 | Q4 | – | Freeze | User |
| 17 | P-185 fields missing on main | On branch | Merge | – | **D10** | Mechanical |
| 18 | Stale citations; `analyze_faults` S1/S6 read `ok_*` | `criteria.fault_signals` recomputes both (`criteria.py:781-804`) | None beyond revision 3 text | – | Neither | – |

## 7. Further gaps found for this proposal (not in the draft)
| # | Gap (evidence) | Recommended resolution | Blocks | Who |
|---|---|---|---|---|
| N1 | **No end-to-end verdict driver.** `criteria.aggregate()` is called only in tests (`tests/test_g4_criteria.py:714-730`); `integrity.py main` (`:374-392`) prints run integrity only. Nothing loads `<exp>/<tid>.json` + `<tid>.trace.npz`, passes the manifest's `draw_seed`/`sequence`/block, the start count and the plan exclusion counts, and keeps the combined verdict under `verdict_runs/` | A small `verdict.py` (or `criteria.py main`): `integrity.check_reproduced` → `criteria.aggregate(entries, integrity_problems, n_starts, excluded, compile_failures, n_draws)` with traces and phase names from the ledgered `.npz`, `--mode smoke` for the pilot; tests with the runner's fake executor output. Use it on the D10 records | Freeze (wanted for the pilot analysis) | Mechanical |
| N2 | **§7.6's re-run has no execution path.** Smoke mode passes no scored seeds (`run.py:793`); `seq_tour.run` asserts `seed in SEEDS_OK or SCORED_SEEDS` (`seq_tour.py:133`, branch); 33xxx is in neither, so a re-run of 33000/33001 in a separate folder is a load error, interrupted. `cmp_prefix.py` expects `trace_TAG.npz` names (`cmp_prefix.py:4`), the runner writes `<tid>.trace.npz` | Add a `rerun` mode to `run.py`: reads the scored `MANIFEST.json`, admits only its listed re-run trials' seeds (worker marker as now), writes to a separate folder; a name adapter for `cmp_prefix.py`; tests | Freeze | Mechanical |
| N3 | **D8 and TF1.** `handoff_pose.clean_handoff_count` (`handoff_pose.py:204-212`) excludes every handoff from the fault op on, while §5.5 S6 requires TF1's rest of the tour to pass every §5.3 criterion (and `criteria.py:892-894` applies §5.3 to the whole TF1 record) | For TF1 exclude only the faulted handoff (pose judged on all others); tests | Freeze (if D8 judged) | Mechanical |
| N4 | **`handoff_pose.py` file loader vs runner names.** `trace_path` maps `tour_X.json` → `trace_X.npz` (`handoff_pose.py:351-356`); runner records are `<tid>.json` / `<tid>.trace.npz` (`run.py:442-447`) | Verdict calls `handoff_pose.analyse(rec, tr, names)` directly (N1); optionally teach `trace_path` the runner naming | Freeze (if D8 judged) | Mechanical |
| N5 | **A fault draw with no eligible op of its kind** after the first turn has no rule (D7 + §3.3) | Treat as a §3.3 skip with reason "no eligible fault op", take r + 1, list it, count it toward D6's 5 %. `FACT` (§0): all six D10 plans have eligible ops for every fault | Freeze | User (one line) |
| N6 | **Memory interruptions consume starts** (`MAX_STARTS = 6`, `run.py:86, 771-773`; at about 72 h of serial run time, draft §6) | Q3: per-tour wait instead of interrupt | Freeze | User |
| N7 | **"Final code" for the pilot.** Smoke runs record `head + "+smoke"` without a clean-tree check (`run.py:942`) | Start the pilot from a clean, committed HEAD (record `git status --porcelain` empty in the pilot report) | D10 (procedure) | Mechanical |
| N8 | `audit_end_fields` reads `getattr(arm.sim, "numerical_failures", [])` (`seq_tour.py:128`, branch): a missing attribute would read as "no failures". `AuditedSim` has it today (`src/rubiknetic/cube_physics/rig.py:51`) | Add a static test that the attribute exists on `two_arm`'s sim class | Neither (freeze nice-to-have) | Mechanical |
| N9 | `SEQ_TOUR_PATCH_PROPOSAL.md` on the branch: new status line "APPLIED" above the old "NOT APPLIED" / "`PROPOSAL`, not applied" (branch file lines 1-5) | Trim the old lines when merging | Neither | Mechanical |
| N10 | `D28_g4_planner/README.md:224-226` says TF5 timing is "reported only … no verdict changes", superseded by P-185 (2) | One-line note in the README | Neither | Mechanical |

## 8. Critical path to a freeze (ordered; parallel work marked ∥)
1. **User, one message** (can be sent now): Q1-Q7 (§2), the D8 rule (§3), the memory rule incl. wait-vs-interrupt (§4),
   N5, pilot size (6 or 4), the zero-diff proposal (10.5).
2. **Let the running P-184 `indep_check.py` finish**; run its `--compare`; record it (P-184 (4), §10 items 5 and 9).
3. **Merge `p185-seqtour`** into main (disjoint files; trim N9). Run the 354 offline tests plus
   `tests/test_d28_seq_tour_static.py` at the merge commit.
4. **Post-merge physics checks, one at a time**: bitwise regression 29899 c1 and 28129 straddle (`cmp_prefix.py`),
   `indep_check.py` clean + poison + compare. Controller must be unchanged (P-185 (1)).
5. **Runner changes before the pilot** (so the pilot is the final runner's smoke run): per-tour memory wait (Q3), message
   fixes (§11 item 15), Q2's map; `rerun` mode (N2) may come here too; runner tests. Write the smoke trials file (§4).
   *Erratum 2026-12-11:* steps 2-4 are done (`ec99c3d`; merge `de6b231`; checks PASS `460cec1`). Of step 5, the
   message fixes (`ff1a267`) and the smoke trials file (`734e6ad`) are done; the per-tour memory wait is moved after
   the pilot by P-186 (3), and no `rerun` mode was added (`selfcheck.py`, `19579f0`, instead). Step 1: tier-1 items
   (pilot size, memory rule, wait, D8 rule, launch, state dump) are recorded as P-186 (`5f61d85`); the rest is open.
   Step 6: P-186 (5) fixes the launch as the foreground of the user's own WSL terminal; the first start (`4c8a818`)
   was abandoned with no record (`pilot_d10/ABORTED_START_2026-12-11.md`) and the pilot restarts from scratch
   (`b93cef0`).
6. **D10 pilot** through `run.py smoke`, launched outside a Claude Code background shell, `--stop-after 1
   --stop-point after_link`, then resume at once (10.3f). About 16.6 h for 6 tours (`INFERENCE`).
   ∥ offline, no simulation: `criteria.py` changes (§3, Q1, Q5), `analyze_faults.py` branch (ii), D8 wiring (N3, N4),
   verdict driver (N1), frozen-path coverage test and `FROZEN_PATHS`, failure-reason table (Q2), selfcheck wrapper
   (10.3c), draft revision 3 text.
   ∥ static compile of the 30 scored draws (10.4) only when free memory allows next to the pilot (it runs worker
   processes; otherwise after the pilot).
7. **Pilot analysis**: `integrity.py --mode smoke`, the verdict driver on the pilot records (expect PASS per §5 with no
   NOT_CHECKABLE), `handoff_pose` on the pilot (D8 gate), `peak_rss_mb` → `min_free_mem_gb`; a pilot report. Any
   controller or threshold change found necessary goes to the user and a new revision (draft §8 rule).
8. **Scored list**: compiled plans hashed, D6 5 % check, D7 fault ops, `skipped_draws`, `scored_trials.json`; the
   §3.4 unused-seed search repeated and recorded (incl. §11 item 8).
9. **Revision 3** of the draft with every answer, the contradictions of §9 fixed, §10/§11 updated; **reviews** (one
   reviewer per round) until "ACCEPTABLE AS IS"; the user's approval recorded in `docs/DECISION_LOG.md`.
10. **Freeze commit** (`FROZEN = True`, status line); all tests with 0 skipped (`G2_REQUIRE_SCENE=1`); selfcheck at the
    freeze commit; then the scored run.

## 9. Contradictions found between the draft, `criteria.py`, `run.py`, `handoff_pose.py`, `analyze_faults.py` and the decision log
1. **TF5 branch (ii) label**: `analyze_faults.py:131-132, 436-439` expects KNOWN for any stop reason starting "A2/I1";
   P-184 (2), draft §4.1/§5.5 and `seq_tour.py:400, 878` give UNKNOWN for "A2/I1 failed (A separated)". S1 also accepts
   A7d only (`analyze_faults.py:76-77, 328-335`). (Known as draft §11 item 13.)
2. **TF5 latency only from A7d**: `criteria.tf5_latency` (`criteria.py:824-859`) needs an A7d drop decision, so a
   branch-(ii) stop is NOT_CHECKABLE whatever Q5 decides; draft §4.1 makes branch (ii) a correct TF5 decision.
3. **D8 code path**: `criteria.py:617-619` (with `JUDGE_HANDOFF_POSE` True) fails every record as "not computable",
   and its docstring/TBD text (`:19, :133-134, :142, :1055`) says "no record field today", while `handoff_pose.py`
   (`ef7d350`) computes the quantity and `phase_end_core_pose` exists on `p185-seqtour` (`ecdc647`).
4. **Draft §5.3 (lines 254-257) and §11 item 5** say the pose change is "not computed by any script"; `handoff_pose.py`
   computes it (translation now, rotation once the field is merged). Draft §10 item 3 still lists it as open code.
5. **`handoff_pose.py` vs S6**: fault records count only handoffs before the fault op (`handoff_pose.py:204-212`); S6
   and `criteria.py:892-894` judge TF1's whole remaining tour under §5.3.
6. **`handoff_pose.py` file naming vs `run.py`**: `trace_X.npz` (`handoff_pose.py:351-356`) vs `<tid>.trace.npz`
   (`run.py:13, 446-447`).
7. **`run.py` memory messages vs P-185 (3)**: "(§7.3: measured peak RSS x workers + margin)" and "(§7.3: no other WSL
   jobs)" (`run.py:740, 744`) vs P-185 (3) and draft §7.3 (one worker, other project running). (Known, §11 item 15.)
8. **`FROZEN_PATHS` vs draft §2 / §7.5**: the draft requires every loaded module frozen and says `criteria.py` loads
   `analyze_faults.py` from source; `run.py:75-85` does not list `analyze_faults.py` (nor `fresh_run.py`'s imports or
   the tests §7.7 reruns).
9. **Draft §7.6 vs `run.py` / `seq_tour.py`**: the draft requires a post-run re-run of scored trials in a separate
   folder; the runner's smoke mode cannot admit scored seeds (`run.py:793`; `seq_tour.py:133` on the branch).
10. **"Uncommitted" in the draft vs git**: draft lines 226, 287-288, 522, 541-542 and §11 item 17 say the `criteria.py`
    P-185 field reading and TF5-latency code are uncommitted; they are committed in `ff6148d` (the same commit as
    revision 2).
11. **Stale TBD text**: `criteria.py:132, 141` "[pending step-4 results]" vs draft §4 "[pending: §9.2 Q6]".
12. **Stored-pass check**: `criteria.py:1010-1011` and `tests/test_g4_criteria.py:730` vs draft §5.6 / Q1 (no producer).
    (Known, §11 item 12.)
13. **Draft §7.1 record schema** names the `c8f1eaa` fields but not `phase_end_core_pose` (`ecdc647`), which D8 needs.
14. **P-184 (4) / draft §10 item 5 vs the repo**: `indep_check.py` at the P-184 code is required; only its clean half
    exists (untracked `seq_dev/p184/indep/indep_clean.json`); the poison run and comparison were still running.
15. Outside the five files, for the record: `D28_g4_planner/README.md:224-226` (TF5 timing "reported only") vs
    P-185 (2) (judged); G3 pre-registration §6.7 calls G2's disk-space floor (`E8_scored_g2/run.py:613-615`) a
    free-memory floor; `SEQ_TOUR_PATCH_PROPOSAL.md` on the branch carries both "APPLIED" and "NOT APPLIED" status lines.

No contradiction was found between the decision log (P-168, P-181-P-185) and the draft's decided items (D1-D11, edge
exclusions, TF5 last-contact rule, shared-machine rule): the draft text carries them as recorded. P-168 R-5's compute
cap (about 5 days for classical G4 pilots and RCA) is not affected by the D10 pilot's about 0.7 day (`INFERENCE`); the
scored run is not named there (draft §6).

## Addendum 2026-12-10: full-suite test-order failures (`FACT`)
A full `pytest tests/` run at `02d101b` (log `experiments/D28_g4_planner/logs/fullsuite_2026-12-10.log`, not tracked)
gave 12 failed and 11 errors in two files that pass on their own (`test_scored_m7.py` 35/35, `test_g4_frames.py` 26/26):
- `test_g4_frames.py::test_scene_frames_match_planner`: `E8_scored_g2/trials.py:84` sets the module global
  `TA.CUBE_OFF` and an earlier test leaves it set, so the scene is built with a start offset. Fixed in the test
  (monkeypatch to zero). No effect on runs: every tour runs in its own process.
- `test_scored_m7.py` (11 failed, 11 errors, `('rest_s24000', 24000)`): `E7_scored_m7/run.py` caches its M4 module in
  `sys.modules` and takes "M5's" seed values from it at import; when `E8_scored_g2/run.py` has already loaded E7's
  runner, the cached module is already shifted and the +7000 seed map is applied twice. Not fixed: both files are
  frozen G1 paths. Workaround: run `tests/test_scored_m7.py` in its own pytest process. `PROPOSAL`: §10 item 3's
  "all tests with 0 skipped" is checked as one process per frozen G1/G2 test file plus one for the rest.
