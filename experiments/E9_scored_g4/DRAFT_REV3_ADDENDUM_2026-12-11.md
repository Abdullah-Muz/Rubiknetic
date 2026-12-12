# G4 pre-registration revision 3: addendum from the pre-review and P-186 (R3-47 to R3-79)

**Status: `PROPOSAL`, not in force, not a decision.** Written 2026-12-11 (PST) against `main`
`e3fa63bd6e673b7a10ad7506314fd49247cb27b7`. That commit is also the D10 pilot's start commit (`FACT`:
`pilot_d10/run/results/STARTS.txt` k=1, `head` `e3fa63b…`, 2026-12-12T04:50:25Z). The pilot is running from this working
tree, so **nothing here is applied**. The draft, `run.py` and every other `FROZEN_PATHS` entry stay unchanged until the
pilot can no longer resume (`run.py:645-649`). This file is the only file written. No simulation, compile, test or git
write was run for it: static reading only, plus `git show` / `git diff` / `git log` and one read-only `python -c` that
printed the keys of a pilot plan JSON.

**What it adds to Rev3** (`experiments/E9_scored_g4/DRAFT_REV3_PROPOSAL.md`, R3-01..R3-46, N-R3-1..9, written at
`9f8bd1a`, with a §5 erratum dated 2026-12-11):
- §1: corrections of Rev3 items that P-186 (`5f61d85`) has since decided or contradicts.
- §2: one change per pre-review finding that Rev3 does not cover fully (for a partly covered finding, only the missing
  part).
- §3: every open decision, with no answer given here.
- §4: the order in which to apply everything after the pilot.
- §5: pre-review findings I think are wrong, overstated or understated.

Once R3-01..R3-79 are applied, revision 3 is complete.

**Sources and abbreviations.**
- PR: `docs/G4_PREREVIEW_2026-12-11.md` (`e3fa63b`; it reviewed `5f61d85`).
- Rev3 as above.
- L<n>: a line of `experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md`. The draft is unchanged since `5f61d85`
  (`git diff --stat 5f61d85 HEAD`).
- Code lines are at `e3fa63b`. `run.py`, `criteria.py`, `integrity.py` and `verdict.py` are also unchanged since
  `5f61d85`, so PR's line numbers still hold.
- LW: branch `g4-lowmem-wait` (`5d0b43c`, `7060f9e`, based on `5f61d85`; read with `git show`).
- PF: branch `g4-prereview-fixes`. At writing it points at `7060f9e` and has no commit of its own, so the B1, B2 and B4
  fixes are **pending**.
- Brief: `docs/ROADMAP_DECISION_BRIEF_2026-12-10.md`. Sheet: `docs/G4_FREEZE_STATUS_2026-12-11.md`, including its evening
  update (`8ae2050`).
- Labels as `CLAUDE.md`: `FACT`, `INFERENCE`, `ASSUMPTION`, `PROPOSAL`.

**Status column.**
- `MECHANICAL`: follows from code, records or recorded decisions.
- `CORRECTION`: amends a Rev3 item.
- `DECISION <id>`: depends on an item of §3. Options are shown as `[<id> x: …]`; no option is pre-selected unless the
  source recommends it, and then the source is named.

---

## 1. Corrections of Rev3 items (P-186 and the pre-review)

**R3-47. Rev3 R3-30, first bullet (memory rule): wording of P-186 (2). `CORRECTION`.**
- Old (Rev3 L513-516): "`min_free_mem_gb` = max(2.0, ⌈1.5 × P⌉ rounded up to 0.5 GB) … **Rule (decided, P-<n>,
  registered before the pilot)**".
- New:
  ```text
  - The runner refuses to start (first start and every resume; exit 2, no start used) when free memory
    (`MemAvailable`) is below `min_free_mem_gb`. **Rule (decided, P-186 (2)):** `min_free_mem_gb` = max(2.0, 1.5 P),
    rounded up to a multiple of 0.5 GB, where P is the largest `peak_rss_mb`/1024 over the D10 pilot records; one
    worker (P-183 D11). [pending D10: P = <x> GB -> <y> GB.] The pilot ran at the provisional 2.0 GB (`734e6ad`).
    The rule was recorded after a first pilot start that wrote no record and before the restart (§0 item 13). The
    2.0 GB floor is an `ASSUMPTION` chosen for G4, not a G2 precedent (G2's 2.0 GB was a disk check, FRP §4).
  ```
- Reason:
  - "⌈1.5 × P⌉ rounded up to 0.5 GB" can be read as first taking the ceiling to a whole GB: 1.5 P = 2.2 gives 3.0 GB,
    not 2.5 GB. P-186 (2) has no ⌈ ⌉.
  - `FACT`: both readers convert kB with /1024 (`run.py:393` `mem_available_gb`, `:403` `peak_rss_mb`), so P and the
    threshold are in the same unit: GiB, labelled GB.
  - The exit code 2 is `run.py:144-148` (`Refusal(SystemExit)`, code 2).
- Code: none. The value goes in the scored config.

**R3-48. Rev3 R3-30, second bullet (wait before a tour): replaced by the LW author's text. `CORRECTION` (P-186 (3);
PR R9).**
- Old (Rev3 L517-520): "**Before each tour** the runner checks again; below the threshold it **waits** … [#3 b …; #3 c
  …] `FACT`: today `run.py` checks only at the start (`run.py:803`) …".
- New (verbatim, written by the branch author, `PROPOSAL`):
  ```text
  - **Before each tour** the runner checks again, with the same reading and threshold. Tours are handed to the worker
    one at a time, each after its check, and none is queued in advance. Below the threshold it **waits** with no tour
    running: it re-reads every 60 s and logs one line per reading (time, free memory, threshold, time waited), for at
    most 6 h. If memory recovers, the tour starts and the wait is recorded in its record (`mem_wait`). Otherwise the
    run stops as an interruption (exit 3). That start counts against the 6-start cap, no record is written for the
    tour, and no tour is left running. The start-time check stays a refusal (exit 2, no start used) (P-186 (3)).
  ```
  - Then add: "`FACT`: coded after the pilot (P-186 (3)) on `g4-lowmem-wait` (`5d0b43c`, `7060f9e`), merged at
    `<commit>`."
  - [#15 b only: add "With more than one worker, a low reading while tours run defers the next tour (logged) until one
    ends." This is how the code already behaves (LW `run.py` docstring, "defers the next submission").]
- Code: on LW.
  - `wait_for_memory`, `MEM_POLL_S` = 60, `MEM_WAIT_MAX_S` = 6 h.
  - Tours are submitted one at a time, with at most `workers` in flight.
  - `mem_wait` is added to the record in `run_job`.
  - 11 new tests: `tests/test_scored_g4_runner.py` `test_mem_wait_*`, `test_no_wait_when_memory_is_ample`.
  - Not merged. `run.py` and its test are pilot `FROZEN_PATHS` (`run.py:78-79`), so the merge waits for §4 step B.

**R3-49. Rev3 R3-20 against P-186 (4). `CORRECTION` → `DECISION N-R3-1` (PR R3).**
- `FACT`:
  - Rev3 R3-20's main text implements N-R3-1 (b): the faulted handoff's pose is judged after its retry.
  - P-186 (4) records #4 a: "judged in clean tours and in TF1's **non-faulted** handoffs".
  - The code applies (a): it skips the faulted handoff (`criteria.py:674-690`).
- New: apply R3-20 with its "[N-R3-1 a: …]" text, unless the user approves (b) **as an amendment of P-186 (4)**,
  recorded in a new DECISION_LOG row.
- Code:
  - Under (a): none.
  - Under (b): `handoffs_judged_for_pose` stops skipping the faulted handoff, with a test. R3-38's §9.1 line also names
    the amendment.

**R3-50. Fill Rev3 placeholders from P-186 (1), (4), (5), (6). `CORRECTION` (`MECHANICAL`).**
- **R3-01 / R3-02:** "P-<n> (brief items <list>)" → "P-186 (brief #1-#6) and P-<n> (tier 2 / N-R3 items answered)".
- **R3-04:** delete "[#1 b: 4]" and cite P-186 (1).
- **R3-19:** "P-<n>" → "P-186 (4)"; delete "[#4 b: …]".
- **R3-28 (last sentence) and R3-46:** unconditional, citing P-186 (6). Delete R3-46's "(only with brief #6 a)".
- **R3-31:** "P-<n>" → "P-186 (5)".
- **R3-38:**
  - §9.1 gains brief #1-#6 as decided (P-186).
  - §9.2 Q3 (= #2 + #3) closes.
  - The new Q8-Q13 list drops #1, #4, #5 and #6.
- **R3-39:**
  - Item 3: "per-tour memory wait in `run.py` (brief #3; before the pilot if #3 a)" → "per-tour memory wait (P-186 (3):
    after the pilot; `g4-lowmem-wait` `5d0b43c`, `7060f9e`)".
  - Item 7: "the run [<commit>]" → "the run (restarted at `e3fa63b`, 2026-12-12T04:50:25Z, after a first start at
    `4c8a818` that wrote no record)".

**R3-51. Rev3 R3-36, the freeze test split. `CORRECTION` → `DECISION #16` and `D-5` (PR R12, extended).**
- `FACT`: R12's two files.
  - `tests/test_g3_screen.py:123` and `tests/test_g3_train.py:20-22` `importorskip` the `rl` group.
  - Process (4) in Rev3 would therefore skip them.
- `FACT` (grep at `e3fa63b`): environment-gated skips that Rev3 does not set.
  - `G3_SLOW`: `test_g3_env.py:37`, `test_g3_residual.py:35`, `test_g3_magnets.py:37`. The files' own estimates are
    "~10 min each" and "~25 min measured".
  - `RUBIKNETIC_SLOW`: `test_cube_logic_solver.py:26`.
  - `RUBIKNETIC_VERIFY_G2`: `test_verify_tools.py:204`.
  - `G2_REQUIRE_SCENE`: `test_g4_frames.py:39` and the `test_g3_*` files.
  - `G4_SELFCHECK_REAL_SIM`: `test_g4_selfcheck.py:353`.
- New, replacing R3-36's (3) and (4):
  ```text
  (3) every `tests/test_g3_*.py`, with the `rl` group installed and `G2_REQUIRE_SCENE=1` [D-5 a: and `G3_SLOW=1`];
  (4) every other test file, with `G2_REQUIRE_SCENE=1` and `G4_SELFCHECK_REAL_SIM=1` (plus `G4_SELFCHECK_RESULTS`/
  `G4_SELFCHECK_KEY` naming a D10 record) [D-5 a: and `RUBIKNETIC_SLOW=1`, `RUBIKNETIC_VERIFY_G2=1`].
  [D-5 b: tests gated by `G3_SLOW`, `RUBIKNETIC_SLOW` or `RUBIKNETIC_VERIFY_G2` are listed by node id as skipped by
  design, with the reason, in the freeze log; any other skip fails the freeze.]
  ```
- Run time under (a): `NOT ESTIMATED` beyond the test files' docstrings.

---

## 2. New changes for pre-review findings

Each change gives: the draft section; the text; the code (file, and whether it is on a branch); the source.

**R3-52 (B1). A scored verdict can become final. `MECHANICAL`; values from #7-#12, N-R3-3, N-R3-8.**
- Draft: §5.6, extending R3-25's PROVISIONAL bullet.
  ```text
  A scored verdict is final when `run.py` FROZEN is True, `criteria.py` has no TBD constant and the driver's list of
  unresolved inputs is empty. Each input has a code path that clears it: `plan_counts` by the manifest's registered
  `skipped_draws` (§3.3 (6)); `failure_reasons` by the registered table (§7.1, Appendix A); `stored_pass` by the guard
  of §5.6 (a record with a `pass` key is INVALID); `selfcheck` by an identical result for every registered re-run key
  (§7.6). A test drives a complete, frozen, fully decided synthetic run to `final: true`.
  ```
- Code:
  - `verdict.py:57-66, 175-183`. Today only `plan_counts` is ever removed (`:179-180`), and `selfcheck` is reworded
    but kept (`:176-178`).
  - `criteria.py:141-157`: set `JUDGE_HANDOFF_POSE = True` (P-186 (4)) and `FAULT_PREFAULT_TURNS_JUDGED`,
    `TF5_EXPECTED_RESTATED`, `N_FAULT_PER_TF` from #9, #10 and #11.
  - Test in `tests/test_g4_verdict.py`.
  - PF: pending.

**R3-53 (B2). Bind each fault record to its manifest entry and plan. `MECHANICAL`.**
- Draft: §5.6 INVALID list (L332-335), appended:
  ```text
  a record whose `fault` (`id`, `op`) differs from its manifest entry's `fault` / `fault_op`, whose `ops` differ from
  the hashed plan's operations, or whose `plan` does not name the manifest plan;
  ```
- Draft: §7.5 (L441-451), appended:
  ```text
  The block of a scored trial is its manifest experiment; a record whose kind (clean or fault id) does not match its
  block fails.
  ```
- Code:
  - `integrity.record_problems` (`integrity.py:212-235`).
  - `criteria.aggregate` / `block_of` (`criteria.py:1106-1117, 1123-1146`; kind at `:1039`).
  - Record `ops` are strings of the form `op[:move]` (`seq_tour.py:149`), so the plan's ops must be formatted the
    same way before comparing.
  - Tamper tests: `fault: null` in G4-4; a wrong `fault.op`; edited `ops`; a foreign `plan`.
  - PF: pending.

**R3-54 (B3). Rank-8 carry: the allowed set and what follows from it. `DECISION G-1`.**
- Draft §3.1 (L147), allowed set.
  - [G-1 a, keep]: "… greedy ranks 1-4, 7 and 8 (18 edges, plan label `k8-x56`). Rank 8 (A `p97:n-x:y+y →
    n+y:y+z`) has 0.9-1.2 mm static no-hull stand clearance (D35 `7528df2` §2), the margin of edge 6. It was kept
    after the D10 pilot (P-<n>). Its carries touched the stand in <c>/3 pilot carries and in <c>/14 of all recorded
    carries (D33: 11 runs, 0 contacts, on one right-knuckle path)."
  - [G-1 b, exclude by list]: "… greedy ranks 1-4 and 7 (17 edges). Rank 8 is excluded after the D10 pilot (P-<n>),
    as edges 5 and 6."
  - [G-1 c, D35 gate]: "… plus a carry-only rule: `Compiler.carry` rejects a branch whose static no-hull robot-stand
    clearance is below 10 mm, and records the value per op (D35 §6). On present data this removes exactly rank 8 and
    edge 6; any threshold in (1.2, 31.8] mm gives the same set (D35 §3)."
- §0, new item 14 (b or c): "Rank 8 excluded after seeing the D10 pilot's rank-8 carries (<counts>); disclosed as for
  edges 5 and 6 (§0.4)."
- §0.3 and §3.1 means (b or c): "17.26 handoffs and 5.22 reorients per draw on average (max 24 and 9)" (D35 §4 (a)),
  replacing 14.57 and 5.87.
- §6 (L351-353, L370), b or c:
  - About 187 min per tour instead of about 175. `INFERENCE` from the D28 model: 375 s × (17.262 + 5.216) + 470 s × 6
    = 11,249 s; D35 gives +0.21 h per draw.
  - About 62 h for the clean block instead of about 58 h.
- §12 item 3 (L633-634): add rank 8 under b or c.
- Code:
  - Under a or b: no change in `compile.py`. Under b, the planner's allowed list changes.
  - Under c: the `Compiler.carry` gate and tests (D35 §6 item 1). The scored plans are compiled after it (§4 step F).
- Source: PR B3; sheet G-1.

**R3-55 (B4). The registered scored list is frozen and checked. `MECHANICAL`; values from #11, #12, #13, N-R3-8.**
- Draft: §3.4 (after L180), appended:
  ```text
  `E9_scored_g4/scored_trials.json` is a frozen path. In scored mode `run.py` refuses, and `integrity.py` makes
  INVALID, a list that breaks a registered rule: the fault op is the first eligible op (P-183 D7); block counts
  (N_CLEAN = 20; n per fault, §4); hold by seed parity and the sub-block ranges (§3.4); every seed in 33000-33999
  (P-183 D3); every `skipped_draws` reason from §3.3 (6). At verdict time the manifest's `config` and `skipped_draws`
  must equal the registered file's, not only its `trials`.
  ```
- Code:
  - `run.py:77-123` (`FROZEN_PATHS`).
  - `load_trials` (`:215-304`). Today it checks only the op kind and "after some turn" (`:293-298`).
  - `integrity.registered_trials` (`:113-115`) and the trial-list comparison (`:268`).
  - PF: pending.
- `FACT` (narrows B4): each resume already compares `mode`, `trials`, `config` and `skipped_draws` with the file
  (`run.py:633-637`).

**R3-56 (R1). TF1: a retry at another handoff. `DECISION D-1`.**
- Draft: §5.5 S6 (L316) and Rev3 R3-20's S6 text.
  - [D-1 a, as coded]: "… exactly one retry in the TF1 tour, at the faulted handoff; a retry at any other handoff
    fails S6."
  - [D-1 b, as a clean tour]: "… exactly one retry at the faulted handoff. Elsewhere a successful retry is allowed and
    reported, as in a clean tour (P-183 D4 (a)); the bounds ≤ 1 per handoff and ≤ 3 per tour apply."
- Code:
  - a: none. Today `analyze_faults.py:475-476` `no_retry_elsewhere` and `rec_retries_eq_1` fail such a tour.
  - b: `criteria.fault_signals` (`:910-933`) overrides those two S6 checks, with a criteria test.
    `tests/test_g4_fault_analysis.py:99` tests the development checker and stays as it is.

**R3-57 (R2). Operations before the fault in TF2-TF5 tours. `DECISION D-2`.**
- Old (L291-292): "TF2-TF5 tours are not judged under §5.3."
  - [D-2 a]: "In TF2-TF5 tours every handoff and reorient completed before the faulted operation is judged under §5.3
    (support, contacts, retries)."
  - [D-2 b]: "… are not judged under §5.3; stated in §12 (new item 15)."
- `FACT`: penetration is already judged in every phase of a fault tour (`criteria.py:1012-1020`). Contacts are judged
  only via S6 (TF1) (`analyze_faults.py:467-482`; `criteria.py:1021-1023`).
- Code: a: `criteria.fault_criteria` (`:991-1027`) judges phases of ops before the fault op, with a test.

**R3-58 (R4). `FROZEN_PATHS` gaps not covered by R3-10. `MECHANICAL` (the label depends on G-1, the tolerance on
G-4).**
- Draft: §2 (L131-137), appended after R3-10's text:
  ```text
  Also frozen: `tests/test_g4_frames.py` (§1 row 1), `experiments/D28_g4_planner/indep_check.py` (§7.7),
  `experiments/E9_scored_g4/scored_trials.json` (§3.4), `experiments/D28_g4_planner/compile.py` and `planner.py`
  (§2) [G-1 c: and the stand check it calls]. The scored list records, per plan, the compile commit and the
  allowed-set label (`meta.allowed`). `src/rubiknetic/cube_solve` is not on the scored path and is not added (G-3).
  ```
- `FACT`:
  - The pilot plans carry `meta.allowed = "k8-x56"` and no compile commit (`results/compiled/pilot_d10/seq_528146.json`
    meta keys `moves`, `allowed`, `seed`, `note`).
  - No file under `E9_scored_g4/`, `seq_tour.py`, `analyze_faults.py` or `D26_handoff_pilot/` names `cube_solve`
    (grep).
- Code: `run.py:77-123`; coverage roots in `tests/test_scored_g4_runner.py` extended to `verdict.py` and
  `selfcheck.py`.

**R3-59 (R5). Coverage of opened files. `MECHANICAL` (the test); the real-worker run is `DECISION D-3`.**
- Old (L137): "Opened data files are covered by the manifest's artifact hashes, not by this test."
- New: "… and a runtime test checks it: one smoke worker with `sys.addaudithook` logs every `open`. Every repository or
  data path opened after import must be in `FROZEN_PATHS` or in `run.artifacts()`."
- Code:
  - New test.
  - `run.py:383-389` (`artifact_paths`, "to be completed by the opened-files coverage test").

**R3-60 (R6). The operator cannot choose the §7.6 re-runs. `MECHANICAL`; values from #12, N-R3-3.**
- Draft: §7.6, replacing Rev3 R3-34's sentence "Each result is kept as `SELFCHECK_…` and passed to `verdict.py
  --selfcheck`":
  ```text
  The re-run keys are registered in `scored_trials.json` (§3.4). `selfcheck.py` writes each result, in exclusive-create
  mode, into a fixed folder beside the results; `verdict.py` reads every result there for this manifest. A non-identical
  result makes the run INVALID; a registered key without an identical result leaves it INCOMPLETE.
  ```
- Code:
  - `selfcheck.py:9, 296` (today it writes into the scratch folder).
  - `verdict.py:112-133, 175-178` (today it uses whatever files are named on the command line; others are "ignored").

**R3-61 (R7). Fault kinds run through the runner before the freeze. `DECISION D-3`.**
- Draft: §10, new item 11.
  ```text
  11. Before the freeze, one record of each fault kind TF1-TF5 runs through `run.py smoke` at the code to be frozen,
      on already-used fault seeds from 28131-28144 (inside `SEEDS_OK`, `seq_tour.py:72`), and `verdict.py --mode
      smoke` judges them. The TF1 record is the first TF1 record with `phase_end_core_pose`.
  ```
- `FACT`: the D10 trial list has 6 clean tours (`pilot_d10/trials.json`).
- `INFERENCE` (L371-372): about 0.5-1 h per stopped fault tour, and about one clean tour for TF1.
- Code: none beyond the other changes. The same run can carry R3-59's audit hook.

**R3-62 (R8). Smoke mode and a dirty tree. `DECISION D-4`.**
- Draft: §7.3, new bullet.
  ```text
  - In smoke mode each STARTS line records `git status --porcelain -- FROZEN_PATHS`, and [D-4 a: a start with a dirty
    frozen path is refused | D-4 b: a dirty frozen path is an integrity finding].
  ```
- `FACT`:
  - A smoke run's commit is `head + "+smoke"` with no clean-tree check (`run.py:989`).
  - Resume compares commits only (`:645-649`).
  - A scored start already refuses a dirty tree (`require_clean_commit`, `:937-940`).
- For the running pilot: the pilot report records `git status --porcelain` at each start by hand.

**R3-63 (R9, remainder). Interruption with two workers. `DECISION #15` (only if #15 b).**
- `FACT`:
  - Under one worker, LW leaves nothing queued or running when the wait times out.
  - On a worker exception with a second tour in flight, LW's `finally` still calls `ex.shutdown(wait=True,
    cancel_futures=True)`. The other tour then runs to its end and its result is discarded.
- [#15 b: §7.3 adds "On an interruption the runner terminates in-flight workers without waiting", with code and a
  fake-executor test.] Under #15 a: nothing.

**R3-64 (R10). Thread settings pinned and recorded. `MECHANICAL`.**
- Draft: §7.3, new bullet.
  ```text
  - `run.py` and `selfcheck.py` set `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS` and `MKL_NUM_THREADS` to 1 before any
    worker is spawned; the values are recorded in the manifest's `environment` and compared on resume.
  ```
- `FACT`: today the pin is set only in `pilot_d10/run_pilot.sh:6`; `ENV_COMPARED` is at `run.py:69` and
  `environment()` at `:910`.
- `INFERENCE`: the pilot records ran with the same values, so re-judging them is unaffected.

**R3-65 (R11). Static plan checks for the §1 row-2 claims. `MECHANICAL`; the edge list depends on G-1.**
- Draft: §3.3 (2) (L165-167), appended:
  ```text
  In scored mode `load_trials` checks every hashed plan: each op's recorded clearance (`chosen.clear_m`, per class)
  against `compile.py`'s 15 mm transit / 10 mm carry thresholds (§2), and each op's edge (`plan.from`/`plan.to`) against
  the allowed set of §3.1; one check id per claim.
  ```
- `FACT`: carry and receive ops in the pilot plans carry `chosen.clear_m`, `per_class` / `per_class_min`, `from` and
  `to`; `b_receive` ops have `plan.chosen` = None (printed from `seq_528146.json`).
- Code: `run.py:287-298`.

**R3-66 (M1). The audit fields cannot silently default to "none". `MECHANICAL`.**
- §7.7: "A test checks that the scored worker's `arm.sim` is `AuditedSim` with `violations` and
  `numerical_failures`."
- `FACT`: both are read with `getattr(…, [])` (`seq_tour.py:128, 164`).

**R3-67 (M2). Missing fields are never a pass. `MECHANICAL`, after one check on the pilot records.**
- §5.1 (L256), appended: "An absent `online_decisions`, or no A7d entry (`A7d_log` and `handoff_logs[*].A7d`) in a
  record with a completed handoff, is NOT_CHECKABLE for the §8 consistency checks and the clean-tour A7d check."
- Code: `criteria.py:444, 481-488, 625-627`.
- First confirm on the D10 records (D36) that the fields are always present in complete tours.

**R3-68 (M3). Which copied §8 values are documented only. `MECHANICAL`.**
- §8, appended: "`criteria.py`'s copies of the I1 witness 0.3 N, `JAM_FT_N` and `JAM_STALL_HOLD_S` are documented only:
  no record field carries them. `R2_N` is checked only as the recorded rule setting (`online_rules["R2"]`), not per
  firing."
- `FACT`: `criteria.py:118-124`; `R2_N` is compared at `:437-441` (see §5).

**R3-69 (M4). The start cap is tamper-evident. `MECHANICAL`.**
- §7.3, appended: "Each STARTS line carries the SHA-256 of `MANIFEST.json` and of the previous STARTS content.
  `STARTS.txt`, `LEDGER.txt` and `MANIFEST.json` are committed after the run, as G2's results were."
- Code: `run.py` start logging (`:817-829`); `integrity.starts_problems` (`:153-179`).

**R3-70 (M5; P-186 disclosure and supersession). `MECHANICAL`.**
- Draft: §0, new item 13.
  ```text
  13. **Tier-1 answers recorded after an aborted pilot start** (`FACT`, P-186): brief #1-#6 were to precede the D10
      pilot. They were recorded after a first start (2026-12-11 09:58 PST, `4c8a818`) that stopped in tour 28145 with
      no record (`pilot_d10/ABORTED_START_2026-12-11.md`) and before the restart (`e3fa63b`); no pilot result had been
      seen. P-186 (6) (no full-state dump) replaces P-168 R-2's "keep state to re-render camera views … after each
      handoff" (brief conflict C7); camera re-rendering for G5 re-simulates the recorded tours (§12 item 13).
  ```
- Also: the next DECISION_LOG entry should state the supersession. This is the user's log and is not written here.

**R3-71 (M6). Operating characteristic, and what follows a NOT PASSED. `MECHANICAL`, plus `DECISION D-6`.**
- §6, after the table (L369):
  ```text
  - `INFERENCE`: with an independent per-tour failure probability p over the 30 scored tours (20 clean + 10 fault,
    #11 a), P(PASS) = (1 - p)^30: 0.74 at p = 1 %, 0.40 at 3 %, 0.21 at 5 %. Per hold (10 clean tours) the 0/10 upper
    bound is 25.9 %. [D-6: after a NOT PASSED: <rule>.]
  ```
- The numbers check: 0.99^30 = 0.740; 0.97^30 = 0.401; 0.95^30 = 0.215; 1 − 0.05^0.1 = 0.259.

**R3-72 (M7). Noise-free robot kinematics is listed as an assumption. `MECHANICAL`.**
- §0.6 (L85-88), appended: "Added for G4 (`ASSUMPTION`): the controller reads robot link poses without noise
  (`d.xpos`/`d.xmat`, exact FK of noise-free encoders; `seq_tour.py:282-285, 614-616`)."

**R3-73 (M9). Scope of the controller-blindness test. `MECHANICAL`.**
- §7.7 (L468-470), appended: "The test covers `seq_tour`'s controller after t0. The pre-t0 B1c start
  (`sq_run.SquareArm.step`, `of_run.Cage2Arm`) is a setup procedure outside it (open-loop for `cand = "cage"`,
  `sq_run.py:144-158, 215-223`; PR M9)."

**R3-74 (M10). Threshold-policy reasoning; refuse optimised Python. `MECHANICAL`.**
- §0.8 (L90-93), appended:
  ```text
  This follows `docs/VALIDATION_PLAN.md` L12 (tolerances registered before the final test set is evaluated): the
  reference was chosen on fault development and pilot records only (28134, 28143, 28144); no scored record exists;
  the 0.2 s limit itself is unchanged. It is still a post-hoc choice on development data and is disclosed as such.
  ```
- Code: `run.py` and `selfcheck.py` refuse when `sys.flags.optimize` is set.
  - `FACT`: `-O` would strip the seed guard (`seq_tour.py:133`) and the plan and fault-op asserts (`:135-137,
    151-155`).
  - The `RUNNER_ENV` check (`:1022-1024`) is a `raise` and is not affected.

**R3-75 (P-186 (3)). Disclosure: the wait was not smoke-tested. `MECHANICAL`.**
- §12, new item 14: "The per-tour low-memory wait (§7.3) was coded after the D10 pilot (P-186 (3)); brief #3 a had
  asked for it before the pilot. It is tested with fake executors only (`5d0b43c`, `7060f9e`) [D-3: and in the
  pre-freeze fault smoke run, if it waits]."

**R3-76 (P-186 (3)). The `mem_wait` record field. `MECHANICAL`.**
- §7.1 runner fields (L397-399): add "`mem_wait` (the low-memory wait before the tour, null if none; P-186 (3))".
- Code: `integrity.record_problems` (`:230-232`) requires the key **in scored mode only**.
  - Reason: the D10 records were written at `e3fa63b`, without the field, and are re-judged in smoke mode (N-R3-6 a).
  - Not on LW.

**R3-77 (P-186 (4)). D8: the set of records checked. `MECHANICAL` (values from the D36 report).**
- Rev3 R3-19, "[pending: D10 …]" →
  ```text
  checked on every committed clean record with `phase_end_core_pose`: the six D10 pilot tours (<n> handoffs, max <x> mm
  / <y>°, <k> NOT_CHECKABLE) and the P-185 verification records (`460cec1`: 29899 c1, agreement test `e3f58f0`; 28129
  straddle prefix [checked: <…> | `UNVERIFIED` whether it carries the field]).
  ```
- `INFERENCE`: P-183 D8 says "all recorded clean tours with the field", which includes the `460cec1` records, not only
  the pilot.

**R3-78 (G-4). Compiler end-grasp tolerance for G4. `DECISION G-4`.**
- §2 compiler bullet (L127-128), appended:
  - [G-4 a]: "`Compiler.carry` matches the end grasp at atol 1e-6 for G4, as for the D10 plans; D38 (`2a115b4`)
    proposes 1e-4 for a G6 compiler only."
  - [G-4 b]: "… at `CARRY_END_ATOL` = 1e-4 (about 0.006-0.010°, D38), recorded in each plan's meta, after a plan-level
    recompile regression of the batch and D10 plans (D38 caveat 2)."
- Code under b: a new compiler version, never an in-place edit while the pilot can resume (D38 caveat 1).

**R3-79 (N-R3-6). The base commit of the zero-diff rule. `MECHANICAL` (if N-R3-6 a and #14 a).**
- Rev3 R3-39 item 5, "`git diff --name-only <de6b231 or the pilot commit> <freeze commit> -- <controller paths>`" →
  "`git diff --name-only e3fa63b <freeze commit> -- <controller paths>`, where `src/rubiknetic` means the entries
  listed in `FROZEN_PATHS` (`__init__.py`, `cube_physics`, `cube_logic`)".
- `FACT`: `git diff --name-only de6b231 e3fa63b -- seq_tour.py, D26 handoff/signals/tour, two_arm.py, layout.py,
  G3_env/diagnostics/squaring, src/rubiknetic` lists only `src/rubiknetic/cube_solve/{__init__,facelets,solver}.py`
  (`a49d119`, additive). So the rule as Rev3 words it is already non-empty from `de6b231`. This ties to G-3.

---

## 3. Decisions for the user (none taken here)

"Rec." is the existing recommendation (`PROPOSAL`) and its source; "–" means no source recommends an option.
"Changes" lists the dependent R3 items (Rev3 and this file).

| ID | Question | Options | Rec. (source) | Changes |
|---|---|---|---|---|
| #7 | Drop the stored-pass clause | yes / no | yes (brief §2) | R3-24, R3-52 |
| #8 | Failure reasons | a OTHER + criterion table / b SIM_NUMERICAL_ERROR / c none | a (brief) | R3-29, R3-52 |
| #9 | Pre-fault turns judged | yes / no | yes (brief) | R3-18, R3-52 |
| #10 | TF5 branch (ii) | a latency judged / b reported | a (brief) | R3-15, R3-52 |
| #11 | Fault n per kind | a 2 / b 3 / c 4 | a (brief) | R3-08, R3-13, R3-14, R3-55, R3-71 |
| #12 | Seed sub-blocks; re-run trials 33000/33001 | a / b parity swapped / c drawn | a (brief) | R3-13, R3-34, R3-55, R3-60 |
| #13 | No eligible fault op → counted skip | yes / no | yes (brief) | R3-11, R3-55 |
| #14 | Zero-diff rule for regression and `indep_check` | yes / no | yes (brief) | R3-35, R3-39, R3-79 |
| #15 | Scored concurrency (after pilot P) | a 1 / b 2 if it fits | a (brief) | R3-32, R3-48 bracket, R3-63 |
| #16 | "0 skipped" by process split | yes / no | yes (brief) | R3-36, R3-51 |
| #17 | Phase-4 tasks 1 and 7 → G6 | yes / no | yes (brief) | R3-44 |
| #18 | About 5 machine-day cap (D10 + scored) | yes / no | yes (brief) | R3-26 |
| N-R3-1 | Pose-judge TF1's faulted handoff after its retry | a as coded = P-186 (4) / b also judge (amends P-186 (4)) / c post-fault only | Rev3: b; PR R3: close as a, or b as an explicit amendment. **Conflict, open** | R3-20, R3-49 |
| N-R3-2 | Carry displacement | A report + 0.10 mm RCA trigger / B judged limit / C judged drift | A (Rev3, D32 §3) | R3-06, R3-21, R3-22, R3-33 item 2, R3-42 |
| N-R3-3 | §7.6 scored re-run path | a `--as-runner-worker` / b `run.py rerun` / c dev seeds | a (Rev3) | R3-34, R3-60 |
| N-R3-4 | Real-sim selfcheck test at the freeze | a run it (~3 h) / b skipped by design / c procedure | a (Rev3) | R3-34, R3-36, R3-51 |
| N-R3-5 | When to apply revision 3 | a after D10 / b mechanical before / c all before | a (Rev3); b and c are moot now that the pilot has started | all (§4) |
| N-R3-6 | "Final code" = controller paths, zero diff pilot → freeze | a / b any change → second pilot | a (Rev3) | R3-04, R3-39, R3-76, R3-79 |
| N-R3-7 | D32 four-arm replay (simulation) | a after the pilot, not blocking / b not before scored | a if machine time allows (Rev3) | R3-42 |
| N-R3-8 | Skipped-draw vocabulary; D6 counts from the manifest | a / b CLI counts | a (Rev3) | R3-12, R3-33, R3-52, R3-55 |
| N-R3-9 | D31 ledger update in the G4 report | a reported only / b omit | a (Rev3) | R3-43 |
| G-1 | Rank-8 carry (B3) | a keep, disclosed / b exclude by edge list / c 10 mm carry-only no-hull stand gate in `Compiler.carry` | c; final call after the D36 stand-contact section (sheet G-1; D35 §6). D33 §PROPOSAL 2 also suggests a gate | R3-54, R3-58, R3-65 |
| G-3 | G1 frozen-set drift (`4ce7c7a` lock change; `cube_solve`, `a49d119`) | a accept as additive, log entry like P-149 / b move `cube_solve` out of `src` / c leave open (reported by `tools/verify_g1.py`) | a (sheet G-3) | none in the draft; R3-58 (not added), R3-79 (path list) |
| G-4 | D38 end-grasp tolerance | a keep 1e-6 for G4 / b 1e-4 in a G4 compiler version | do not change for G4 unless a recompile regression shows the plans unchanged (sheet G-4); D38: 1e-4 for G6 only | R3-58, R3-78 |
| D-1 | TF1 retry at another handoff (PR R1) | a fails S6 (as coded) / b allowed as in a clean tour | – (PR: "the user chooses one rule") | R3-56 |
| D-2 | Pre-fault handoffs/reorients in TF2-TF5 (PR R2) | a judged under §5.3 / b unjudged and disclosed | – (PR gives both) | R3-57 |
| D-3 | Authorise pre-freeze smoke runs through `run.py`: one record per fault kind on used seeds 28131-28144, plus the audit-hook worker (PR R5, R7) | a yes, at the code to be frozen / b no; disclose that the scored run is the runner's first fault run | a (PR R7 `PROPOSAL`) | R3-59, R3-61, R3-75 |
| D-4 | Smoke-mode dirty frozen path (PR R8) | a refuse / b flag in integrity | PR: "refuse (or at least flag)" | R3-62 |
| D-5 | Environment-gated tests at the freeze (new, §1 R3-51) | a run all (`G3_SLOW`, `RUBIKNETIC_SLOW`, `RUBIKNETIC_VERIFY_G2`) / b list as skipped by design | – | R3-51 |
| D-6 | What follows a NOT PASSED (PR M6) | e.g. new revision + new seed block / report only | – | R3-71 |

Total: 30 items (#7-#18, N-R3-1..9, G-1, G-3, G-4, D-1..D-6). G-5 (D37 resume) is not on the G4 path (sheet G-5).

---

## 4. Application order after the pilot

**A. While the pilot can resume (now).**
- No commit touches a `FROZEN_PATHS` entry: the resume check would refuse (`run.py:645-649`).
- Code goes on branches only. LW is done; PF (B1, B2, B4) is pending.
- `INFERENCE`: `run_pilot.sh` resumes automatically once (`:14-17`); a later interruption is "left for review".

**B. Pilot closed.** Either `logs/PILOT_DONE` exists (`run_pilot.sh:18`) and the user declares no further resume, or the
user abandons the pilot. Then run the D36 report (sheet step 2). It fills:

| Pilot result (D36) | Fills | Decision it informs |
|---|---|---|
| Max `peak_rss_mb` = P | R3-47 value; R3-32 (2P + threshold) | #15 |
| D8 per-handoff pose (6 tours), plus the `460cec1` records | R3-19, R3-77; `JUDGE_HANDOFF_POSE` | NOT_CHECKABLE → fix and rerun the pilot; FAIL → user (P-186 (4)) |
| `robot_stand` in C2_carry of `seq_528146` ops 4 and 12 and `seq_528147` op 4 | R3-54 counts | G-1 |
| Wall time per tour | R3-26; R3-54's §6 numbers | #18 |
| `verdict.py --mode smoke` result; kill-and-resume audit | R3-04, R3-07 | – |
| Online-rule fires outside faults | R3-37 | – |
| Carry slip against the 0.10 mm trigger | R3-21 | N-R3-2 |
| D31 ledger rerun | R3-43 | N-R3-9 |
| `online_decisions` / A7d fields present in every record | R3-67 | – |

**C. User answers** the §3 items. G-1 and #11-#13 are needed before step F; G-4 before step F.

**D. Code, one reviewed batch, with tests.**
- Merge LW (R3-48) and PF (R3-52, R3-53, R3-55).
- Then R3-58, R3-60, R3-62 to R3-69, R3-74 and R3-76.
- Then the `criteria.py` TBDs (R3-52) and the code that follows from the answers (Rev3 R3-15, R3-21, R3-24, R3-29).
- Then the stand gate if G-1 c, and the compiler version if G-4 b.
- Every diff of a controller path since `e3fa63b` is listed (R3-79).

**E. If D-3 a:** fault smoke runs and the audit-hook worker at step D's code, then `verdict.py --mode smoke`.

**F. Compile the scored list** (about 2.3 h on 3 workers, FRP 10.4):
- with the final allowed set (R3-54);
- `scored_trials.json` with the re-run keys (R3-60), the compile commit and the allowed label (R3-58);
- it must pass R3-55 and R3-65;
- record the §3.4 seed search.

**G. Apply the text in one commit:**
- R3-01..R3-46 as corrected by R3-47 to R3-51;
- then R3-52 to R3-79 with the P-numbers filled in;
- delete every bracket whose option was not chosen.

**H. Then:** review rounds → the freeze tests (R3-51) → the freeze commit → the selfcheck real-sim run (sheet steps
10-13).

---

## 5. Pre-review findings I think are wrong, overstated or understated

1. **B1 is overstated as "no defined route".**
   - `verdict.py:56` says each input "is cleared only by the input named". Rev3 names those inputs (R3-12, R3-24,
     R3-29, R3-34).
   - The real code gaps are narrower. `selfcheck` cannot be cleared even with every input supplied (`:176-178`), and
     `failure_reasons` and `stored_pass` have no clearing code.
   - It blocks the freeze, not the design.
2. **B4 is narrower than stated.**
   - Each resume compares the manifest's `mode`, `trials`, `config` and `skipped_draws` with the registered file
     (`run.py:633-637`).
   - The gaps are the first start (any well-formed list is accepted), the verdict-time `config`/`skipped_draws`
     comparison, and the missing content rules.
3. **R9's "unrecorded outcome" is overstated.**
   - A discarded tour has no record and is re-run at resume with the same seed. The physics is deterministic per seed
     (L434-435, tested by §7.6), so this costs wall time (up to about 3 h) and does not select outcomes.
   - Its CPython queueing detail stays `UNVERIFIED`. For one worker it is moot after `7060f9e`.
4. **M3 is partly wrong.** `R2_N` is compared with the recorded `online_rules["R2"]` (`criteria.py:437-441`). Only the
   I1 witness, `JAM_FT_N` and `JAM_STALL_HOLD_S` are copied with no check.
5. **M10 is understated.** `-O` strips the plan and fault-op asserts as well (`seq_tour.py:135-137, 151-155`), not only
   the seed guard (`:133`). The proposed fix covers all of them.
6. **R12 is understated.** "0 skipped" also needs `G3_SLOW`, `RUBIKNETIC_SLOW` and `RUBIKNETIC_VERIFY_G2` (R3-51).
7. **R7 needs authorisation.** "No new seeds are needed" is true (`seq_tour.py:72`), but it is still a new simulation
   and needs the user's authorisation (D-3).
8. **R1 rests on one reading of S6.** S6's "exactly one retry at the faulted handoff" (L316) can also be read as "one
   retry in the tour". The inconsistency is real, but "the text allows" a retry elsewhere only under one reading.
9. **Outdated since the pre-review.**
   - M8: the sheet's evening update (`8ae2050`, sheet lines 3-50) supersedes the stale lines it cites.
   - The `UNVERIFIED` pilot status: the pilot has been running since 2026-12-12T04:50:25Z at `e3fa63b` (STARTS k=1).
