# G4 pre-registration draft, revision 3: proposed text changes

**Status: `PROPOSAL`, not in force, not a decision.** Written 2026-12-10 against `main` `9f8bd1a`. Target:
`experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md`, revision 2a (`e3f58f0`), 644 lines. **The draft is not edited by
this file.** The draft is a frozen path of the D10 pilot runner (`experiments/E9_scored_g4/run.py` `FROZEN_PATHS`, line
78), so these changes are applied **after the D10 pilot**, unless the user says otherwise (N-R3-5). No simulation, test
or git write was run for this file. Every commit hash cited was checked with `git log --no-walk` on 2026-12-10.

**Labels** as the draft: `FACT` (source given), `INFERENCE`, `ASSUMPTION`, `PROPOSAL`. Nothing here is decided unless
`docs/DECISION_LOG.md` says so. The log's last entry is P-185. **No answer from the roadmap brief has been recorded
yet.**

**Abbreviations.**
- "Brief #n": answer-sheet item n of `docs/ROADMAP_DECISION_BRIEF_2026-12-10.md` §4 (`3a114f0`).
- "FRP": `experiments/E9_scored_g4/FREEZE_READINESS_PROPOSAL.md`, including its addendum (`90abc34`, `df310eb`).
- "N-R3-n": a new question raised here; it is not in the brief (§3).
- "L123": a line of the draft at revision 2a.

**Status column.**
- `MECHANICAL`: brings the text in line with committed code, records or decisions already made. Nothing is decided by
  applying it.
- `DECISION brief #n` or `DECISION N-R3-n`: the text depends on the user's answer. The proposed text shows the
  **recommended** answer. Substitutions for the other answers are marked `[if #n b: ...]`.
- `CONFIRM`: the text records a reading that the code already implements but that no user decision states.

**Count:** 46 changes (R3-01 to R3-46): 25 `MECHANICAL`, 20 `DECISION` and 1 `CONFIRM` (R3-20, which becomes
`DECISION N-R3-1`). Some changes have a mechanical part and a decision part; each is counted once, by its decision
status.

---

## 1. Evidence since revision 2a (`FACT`, `git log --oneline -40` on 2026-12-10)

| Commit | What | Used in |
|---|---|---|
| `de6b231` | P-185 (1) merged: seq_tour runner interface, seed guard, audit-only fields (branch commits `c8f1eaa`, `ecdc647`) | R3-09, R3-16, R3-27, R3-28 |
| `ec99c3d` | P-184 `indep_check.py` PASS (193,262 steps, 7/7 decisions) | R3-03, R3-35, R3-39 |
| `90abc34` | `analyze_faults` S5 expects UNKNOWN for "A2/I1 failed (A separated)"; FRP written | R3-15 |
| `ff1a267` | `run.py` memory messages follow P-185 (3) and D11 | R3-30, R3-40 |
| `734e6ad` | D10 trial list (6 tours, provisional config: `min_free_mem_gb` 2.0, `min_free_disk_gb` 5.0, map → `OTHER`) | R3-30, R3-39 |
| `3a114f0` | Roadmap decision brief (46 open decisions, answer sheet) | §2 |
| `df310eb` | Full-suite test-order failures diagnosed (FRP addendum) | R3-36 |
| `e3f58f0` | Revision 2a. `FROZEN_PATHS` +35 and a static coverage test; D8 computed in `criteria.py`; TF1 handoff rule; D10 launcher `pilot_d10/run_pilot.sh` | R3-10, R3-20, R3-31 |
| `19579f0` | `verdict.py` (FRP N1) and `selfcheck.py` (FRP 10.3c, N2); 39 tests and 1 real-simulation test skipped by design | R3-25, R3-33, R3-34, R3-36 |
| `04a9baf` | D31 RL-qualification ledger: no skill qualifies; carry displacement 1.00-1.83 mm found | R3-05, R3-17, R3-43 |
| `460cec1` | P-185 (1) verification at `de6b231` PASS; D28 README core-slip wording corrected | R3-03, R3-09, R3-17, R3-19 |
| `a49d119` | G2 frozen path `cube_logic` restored (`solver.py`, `facelets.py` moved to `cube_solve`); CI runs `test_scored_m7.py` in its own process; `docs/REPRODUCE.md` | R3-10, R3-36 |
| `5510530` | `REPRODUCE.md`: the rule "new modules go outside frozen paths" | R3-10 |
| `9f8bd1a` | D32 carry slip: driver not gravity, not identified; Options A/B/C; recommendation A plus a 0.10 mm RCA trigger | R3-05, R3-21, R3-42 |

Other `FACT`s used below:
- The D10 pilot has not run. `experiments/E9_scored_g4/pilot_d10/` holds `make_trials.py`, `run_pilot.sh` and
  `trials.json`; there is no `run/` folder.
- `run.py` checks free memory once per start only (`memory_problems`, called at `run.py:803`).
- `run.py` `FROZEN_PATHS` (lines 77-122) does not list `verdict.py`, `selfcheck.py`, `tests/test_g4_verdict.py` or
  `tests/test_g4_selfcheck.py`.
- `tests/test_g4_selfcheck.py:352-357`: `test_real_rerun_of_a_recorded_smoke_trial` is skipped unless
  `G4_SELFCHECK_REAL_SIM=1`. The default target is the D10 record `D10/s28145`, about 3 h.
- `selfcheck.py` docstring (lines 25-38) and `plan_rerun` (lines 252-258): a scored re-run is refused unless
  `--as-runner-worker` is given. That flag sets `RUNNER_ENV=<scratch folder>` for one worker and passes only that
  trial's seed. The docstring says the flag needs the user's approval, recorded in the decision log.
- `seq_tour.py:74` comment: "set by experiments/E9_scored_g4/run.py in its workers only". The guard is a truthiness
  check (`seq_tour.py:1023`).
- `verdict.py` (lines 7-18, 152-155, 182-183): runs `integrity` twice and returns `RERUN_REQUIRED` if the two runs
  disagree. A verdict is `final` only if it is scored, `run.py` is FROZEN and nothing is unresolved; otherwise it is
  PROVISIONAL. Counts of excluded and compile-failed draws come from the command line (`--excluded`,
  `--compile-failures`). A trace is loaded for TF5 records only (line 106).
- `integrity.py:279-284`: the frozen-code check runs in scored mode only. Applying revision 3 after the pilot therefore
  does not make a smoke verdict on the pilot records INVALID.

---

## 2. Decisions this revision needs (map to the brief's answer sheet)

| Brief # | Question (short) | Changes that depend on it | Needed before |
|---|---|---|---|
| 1 | D10 size (6 or 4) | R3-04, R3-39 (text only; the trial list already has 6, `734e6ad`) | D10 |
| 2 | Memory formula for `min_free_mem_gb` | R3-30 | D10 (rule), freeze (value) |
| 3 | Low memory before a tour: wait or interrupt | R3-30 | D10 (code) |
| 4 | D8 pose change judged | R3-19 (with N-R3-1) | D10 analysis rule |
| 5 | Launch in the foreground of the user's WSL terminal | R3-31 | D10 |
| 6 | Full-state dump in G4 records | R3-28 (one sentence), R3-46 | D10 |
| 7 | Drop the stored-pass clause | R3-24 | freeze |
| 8 | Failure reasons | R3-29 | freeze |
| 9 | Pre-fault turns judged | R3-18 | freeze |
| 10 | TF5 branch (ii) | R3-15 | freeze |
| 11 | Fault tours per fault | R3-14 | freeze |
| 12 | Seed sub-blocks; §7.6 re-run trials 33000/33001 | R3-13, R3-34 | freeze |
| 13 | No eligible fault op → counted skip | R3-11 | freeze |
| 14 | Zero-diff rule for regression and `indep_check` | R3-35, R3-39 (with N-R3-6) | freeze |
| 15 | Scored concurrency | R3-32 | freeze |
| 16 | "0 skipped" = one process per frozen G1/G2 test file | R3-36 (with N-R3-4) | freeze |
| 17 | Phase-4 tasks 1 and 7 moved to G6 | R3-44 | freeze |
| 18 | G4 compute cap of about 5 machine-days | R3-26 | scored run |
| 19 | RL's home (tier 3) | R3-43 states only that it is open; G4 does not need the answer | — |

## 3. New questions not in the brief (`PROPOSAL`; each needs the user's answer)

| ID | Question | Options | Recommendation (basis) | Changes |
|---|---|---|---|---|
| **N-R3-1** | **TF1 handoff rule for D8 (confirm).** Revision 2a's code applies §5.3's pose criterion in a TF1 tour to every completed handoff **except the faulted one**, pre-fault handoffs included (`criteria.py:674-690`, `e3f58f0`). That is a reading of §5.5 S6, not a decision. Brief #4 a says "TF1's non-faulted handoffs", which matches it. Open point: is the faulted handoff's pose judged **after its successful retry**? | a) as coded: faulted handoff never pose-judged (S1/S2 only); b) also judge the faulted handoff: the window already starts at the **last** close attempt (`H2_k#n`, `criteria.py:693-697`), so the failed attempt is outside it; c) only handoffs after the fault (the pre-2a `handoff_pose.py` rule) | **b**: S6 says the tour continues as a clean tour after the retry, and D4 already judges a clean tour that had a retry. `INFERENCE`: (b) is stricter than (a). No TF1 record has `phase_end_core_pose` yet: the P-185 verification ran TF2 28131 only (`460cec1`). (a) is acceptable if the user prefers to keep the code as it is | R3-20 |
| **N-R3-2** | **Carry displacement** (D32, `9f8bd1a`). The core moves 0.77-1.83 mm in A's grip per carry, and 2.71 mm over two carries in one holding segment. The driver is not identified. No criterion covers it today | A) report only, keeping the 3c rule; B) judged carry limit (about 2.5 mm per carry, 3.7 mm per segment); C) judged no-ongoing-slip criterion: post-carry static drift ≤ 0.10 mm (from the end of C2_carry to B's first fingertip contact); plus, for A: C's value used as a **pre-registered RCA trigger** at > 0.10 mm, not a pass/fail item | **A with the 0.10 mm RCA trigger**, as D32 §3. Reject B (a limit fitted to 5 reorient edges, with no mechanism). A trigger means: the value is reported per carry, and a trip requires a trace RCA, reported with the result before any G4 claim. The verdict does not change. Either value is chosen after seeing data and must be disclosed (R3-06) | R3-06, R3-21, R3-22, R3-42 |
| **N-R3-3** | **Seed guard for the §7.6 scored re-runs.** `selfcheck.py` refuses scored re-runs unless `--as-runner-worker` is given (line 252). That flag relies on the guard's truthiness check, against `seq_tour.py:74`'s comment that only `run.py` sets the marker. Brief #12 names the re-run trials but not how they are re-run | a) approve `--as-runner-worker` as written: one worker, that trial's seed only, marker = the scratch path. No frozen code changes. Recorded in DECISION_LOG and disclosed in §7.6; b) add a `rerun` mode to `run.py` (FRP N2's original form; changes the frozen runner before the freeze, with new tests); c) no re-run of scored seeds: re-run D10 pilot trials instead (weakens the pass line "reproducible state traces" to development seeds) | **a**: it needs no change to any frozen path, its seed list is narrower than `run.py`'s, and the marker value keeps a resume from treating the worker as a leftover (`selfcheck.py:33-36`). The comment in `seq_tour.py` stays as it is; editing it would change a controller path (brief #14). Disclose the mismatch | R3-34 |
| **N-R3-4** | **"0 skipped" vs the real-simulation selfcheck test** (`tests/test_g4_selfcheck.py:352-357`, skipped unless `G4_SELFCHECK_REAL_SIM=1`). Draft L568 asks for "all tests with 0 skipped" | a) run it at the freeze commit with `G4_SELFCHECK_REAL_SIM=1` on a D10 pilot record (about 3 h). It then also serves as the pre-freeze selfcheck of §7.6 second bullet (physics identity at the frozen commit); b) list it as skipped by design and cite a separate selfcheck run; c) move it out of `tests/` into a documented procedure | **a**: one run settles both items, and "0 skipped" stays literal. Combined with brief #16 a: one process per frozen G1/G2 test file, one for the G3 RL tests, one for the rest, and the real-simulation test in the G4 process with the variable set | R3-34, R3-36 |
| **N-R3-5** | **When to apply revision 3** | a) after the D10 pilot (the draft is a frozen path of the pilot runner); b) the `MECHANICAL` changes before the pilot, committed before its first start (FRP N7: the pilot starts from a clean HEAD), the rest after; c) everything before the pilot, after the tier-1 and tier-2 answers | **a**, unless the user wants the pilot to run against revision 3's text. `FACT`: the pilot's integrity in smoke mode does not check frozen code (`integrity.py:279-284`), so applying it afterwards does not invalidate the pilot records. (b) delays the pilot by one commit and a review | all |
| **N-R3-6** | **"Final code" for D10 (P-183 D10) vs the freeze commit.** After the pilot, `run.py` (brief #3 wait loop, if coded later), `criteria.py`, `analyze_faults.py` (S1 and `tf5_latency` for #10), `verdict.py`, the draft and `FROZEN_PATHS` will change | a) "final" means the **controller paths** (brief #14's list: `seq_tour`, `handoff`, `signals`, `tour`, `two_arm`, `layout`, `fresh_run` and its imports, `src/rubiknetic`). `git diff --name-only <pilot commit> <freeze commit> -- <list>` must be empty and is recorded. Runner, criteria and verdict code may change, and the pilot records are re-judged with `verdict.py --mode smoke` at the freeze commit; b) any frozen-path change after the pilot needs a second pilot | **a**: the pilot tests physics and controllers. Runner and criteria code are tested offline (the 392+ G4 tests) and by re-judging the pilot records | R3-39 |
| **N-R3-7** | **D32's four-arm replay** (gravity only; motion only; CARRY_T doubled; rigid pads) to identify the carry driver. This is a simulation, so it needs the user's authorisation. It needs no new seeds: it replays a recorded carry pose | a) authorise it after the D10 pilot, when machine time allows, not blocking the freeze; b) not before the scored run; report "driver unidentified" | Either is defensible; **a** if machine time allows. Compute is `NOT ESTIMATED` (D32 gives none). The scored claim does not depend on it under N-R3-2 A | R3-42 |
| **N-R3-8** | **Skipped-draw vocabulary and where the D6 counts come from.** `verdict.py` takes the excluded and compile-failure counts from the command line. The manifest's `skipped_draws` reasons have no registered vocabulary (`verdict.py:60-61`) | a) register the reasons `not_plannable`, `compile_failure`, `no_eligible_fault_op` (brief #13); the verdict derives the D6 counts from the manifest, and the command-line flags become a cross-check only; b) keep the command-line inputs | **a**: the counts then come from a hashed artifact, not from typed input | R3-12 |
| **N-R3-9** | **D31 ledger in the G4 report.** D31 §6 proposes re-running the R-3 ledger with the D10 pilot and the scored G4 run as separate sources | a) the G4 report includes the ledger update as a reported-only analysis. It is not part of the G4 verdict, and G4 data is never pooled without a label; b) leave it out of the G4 report | **a**: it is the evidence R-3 needs (point 6) and costs about 20 s offline. Brief #19 decides what follows from it | R3-43 |

---

## 4. Proposed changes, in draft order

Format per change: **section / lines**; **current** (excerpt); **proposed** (exact text); **reason** (source);
**status**.

### Header and status

**R3-01. Status block, after L3.**
- Current (L4): "- **2026-12-10 (latest), revision 2a (mechanical; no decision changed):** see the change note below. ..."
- Proposed: insert before L4, and drop "(latest)" from L4:
  ```text
  - **<date> (latest), revision 3:** see the change note below. Mechanical updates since revision 2a (P-185 merge and
    verification, P-184 indep_check, verdict.py and selfcheck.py, D31/D32 disclosures) and the answers recorded in
    docs/DECISION_LOG.md P-<n> (brief items <list>). Items not answered stay open in §9.2. Still not in force.
  ```
- Reason: `e3f58f0` convention for revision lines.
- Status: `MECHANICAL` (the P-number and list are filled from the log).

**R3-02. New change note "revision 3", inserted before L30.**
- Current: none (L30 starts the revision 2a note).
- Proposed:
  ```text
  **Change note, revision 3 (<date>).** What changed against revision 2a (`e3f58f0`):
  1. Status text brought up to date: P-185 (1) merged (`de6b231`) and verified (`460cec1`); P-184 `indep_check.py`
     PASS (`ec99c3d`); `analyze_faults.py` S5 for branch (ii) (`90abc34`); runner memory messages (`ff1a267`); D10
     trial list (`734e6ad`) [and, if applied after the pilot: D10 pilot result, <commit>].
  2. Verdict driver `verdict.py` and reproducibility re-run `selfcheck.py` (`19579f0`) described in §7.4 and §7.6.
  3. Disclosures §0.10-§0.12 (post-hoc D31/D32 analyses; carry displacement; pilot results seen before the freeze).
  4. Answers recorded in P-<n> folded into §3.3, §3.4, §4, §4.1, §5.2, §5.3, §5.5, §5.6, §6, §7.1, §7.3, §7.6, §7.8 and
     §12; §9.2 keeps only unanswered items.
  5. §10 and §11 updated; new gaps §11 items 19-27; limitations §12 items 10-13.
  ```
- Status: `MECHANICAL` (items 3-4 follow the answers).

### §0 Disclosure

**R3-03. §0.5, L80-84.**
- Current: "5. **Step 4 is finished; its fixes are being verified** ... An `indep_check.py` run at the P-184 code was in
  progress on 2026-12-10; its result is not recorded here."
- Proposed:
  ```text
  5. **Step 4 is finished and its fixes are verified** (`FACT`): fault pilot 28135-28144, checker 8 PASS / 2 FAIL
     (`1a78321`): 28136 failed S6 on edge 6's stand contact, 28143 failed S1 because A7d read "ok" while the dropped cube
     rested on B's open fingertip. P-184 changed the TF5 handling (`e521af9`, `9fa5483`); the 28143, 28134 and 28144
     reruns pass (`49c989a`, `0e77962`), the clean-path regression is bitwise prefix-equal (`874558e`) and
     `indep_check.py` at the P-184 code passes (poisoned d.ctrl hash equal to clean on 193,262 steps, 7/7 decisions;
     `ec99c3d`). After the P-185 (1) merge (`de6b231`) the same checks pass again (`460cec1`, §7.7).
  ```
- Reason: `ec99c3d`, `460cec1`; D28 README lines 308-337.
- Status: `MECHANICAL`.

**R3-04. §0.2, L66-71, appended sentence.**
- Current ends: "The fault pilot (28135-28144) ran random plans only up to the fault or to `stop_after`."
- Proposed append:
  ```text
  The D10 pre-freeze pilot (28145-28150, P-183 D10) [pending: D10 pilot | ran 6 [#1 b: 4] tours through `run.py`
  smoke mode: <n>/<n> verdict PASS by `verdict.py --mode smoke`, <commit>]. It ran at the controller code of the
  freeze (§10 item 5; N-R3-6) and is development data: it is not part of any scored block.
  ```
- Reason: P-183 D10; P-185 (1).
- Status: `DECISION brief #1` (count only) + `N-R3-6`; the result is filled from the pilot report.

**R3-05. §0, new item 10, after L95.**
- Proposed:
  ```text
  10. **Post-hoc analyses of development records after revision 2** (`FACT`): D31 (`04a9baf`, the P-168 R-3 RL ledger)
      and D32 (`9f8bd1a`, carry displacement) read only committed development, fault and verification records. Neither
      reads a scored record, and none exists. D31 found that over every carry the core moves 1.00-1.83 mm in arm A's
      gripper frame (22 of 23 rate carries > 1.0 mm). It also found that the D28 README's "0.32 mm over 56 clean turns"
      included two guard-stopped `turn_dev1` turns; the clean figure is 0.262 mm over 50 turns (corrected in
      `460cec1`). D32 showed that the displacement accrues only while A moves, persists until A releases, accumulates
      over consecutive carries (2.71 mm over two carries in 28128), points along +z of A's approach axis in 68/68
      carries, and moves against gravity in 67/68. So gravity on compliant pads is not the driver. The driver is not
      identified.
  ```
- Reason: D31 README §4 items 2 and 5; D32 README §2.2-§2.7.
- Status: `MECHANICAL`.

**R3-06. §0, new item 11, after the new item 10.**
- Proposed (for N-R3-2 A):
  ```text
  11. **Carry values chosen after seeing data** (`FACT`, P-<n>): the carry displacement is reported only (§5.3). Its
      0.10 mm post-carry static-drift RCA trigger was chosen after seeing the D32 records (observed 0.001-0.043 mm in
      40 clean carries). It is not a pass/fail criterion.
      [if N-R3-2 C: "... is a judged criterion (§5.3), chosen after seeing the D32 records; it was checked on every
      recorded clean carry with the field before the freeze (as D8)."]
      [if N-R3-2 B: "... the per-carry limit 2.5 mm and segment limit 3.7 mm are observed maxima × 1.35, fitted after
      seeing the data."]
  ```
- Reason: D32 README §3; the precedent of draft §0.8 (TF5 reference chosen after data).
- Status: `DECISION N-R3-2`.

**R3-07. §0, new item 12.**
- Proposed:
  ```text
  12. **The D10 pilot's results were seen before the freeze** (`FACT` once it has run): controllers, thresholds and
      criteria were [not changed after it | changed as follows, with the user's approval (P-<n>): ...] (rule §8).
  ```
- Reason: draft §8 rule (L487-489); P-183 D10.
- Status: `MECHANICAL` (content from the pilot report).

### §1 Question and mapping

**R3-08. §1 table, rows 5 and "Pass line", L109-110 (evidence column).**
- Current row 5 evidence: "fault pilot 8/10 PASS (`1a78321`); after P-184, reruns of 28143, 28134, 28144 PASS
  (`49c989a`, `0e77962`); fault block sizes **[pending: §9.2 Q6]**"
- Proposed row 5 evidence:
  ```text
  fault pilot 8/10 PASS (`1a78321`); after P-184, reruns of 28143, 28134, 28144 PASS (`49c989a`, `0e77962`);
  `indep_check.py` PASS at the P-184 code (`ec99c3d`) and after the P-185 merge (`460cec1`); fault block sizes
  n = 2 per fault [#11] (P-<n>)
  ```
- Current pass-line evidence: "clean-path prefix regression bitwise equal (`cmp_prefix.py`; at the P-184 code `874558e`)"
- Proposed:
  ```text
  clean-path prefix regression bitwise equal at the P-184 code (`874558e`) and at the merged P-185 code (`460cec1`);
  re-run tool `selfcheck.py` (`19579f0`; §7.6)
  ```
- Status: `MECHANICAL` (the n is `DECISION brief #11`, see R3-14).

### §2 System under test

**R3-09. §2 bullet 1, L115-120.**
- Current: "`FACT` (2026-12-10): the P-185 (1) patch is committed on branch `p185-seqtour` (`c8f1eaa`), not merged to main
  (`3bcec6f`); its controller must be unchanged (bitwise clean-path regression, static tests, `indep_check.py`; pending
  per that commit)."
- Proposed:
  ```text
  `FACT`: the P-185 (1) patch (`c8f1eaa`, `ecdc647`) is merged to main (`de6b231`). Its checks pass at the merged code
  (`460cec1`): 29899 c1 and 28129 straddle bitwise prefix-equal to the P-184 regression (407/407 and 421/421 signal
  arrays), TF2 28131 prefix-equal (120/120), `indep_check.py` poison = clean on 193,262 steps with ctrl hashes identical
  to the P-184 clean run, static and runner tests exit 0.
  ```
- Reason: D28 README lines 323-337; `460cec1`.
- Status: `MECHANICAL`.

**R3-10. §2 frozen-path bullet, L131-137, appended.**
- Proposed append:
  ```text
  The verdict driver `E9_scored_g4/verdict.py` and the re-run tool `E9_scored_g4/selfcheck.py` (`19579f0`), with
  `tests/test_g4_verdict.py` and `tests/test_g4_selfcheck.py`, are added to `FROZEN_PATHS` at the freeze. The coverage
  scan's roots are extended to both scripts. `FACT`: they are not in the list today (`run.py:77-122`). Rule followed
  since `a49d119` / `5510530` (`docs/REPRODUCE.md` §4.2): nothing new is added under a frozen path of a signed-off gate;
  new modules go in new packages or folders.
  ```
- Reason: draft §2 L131 ("every loaded module ... frozen"); `verdict.py` executes `criteria.py` and `integrity.py`;
  `selfcheck.py` executes `run.run_job`.
- Status: `MECHANICAL` (code change after the pilot, since `run.py` is a frozen path of the pilot runner).

### §3 Task distribution

**R3-11. §3.3 (3), L168-171, appended.**
- Proposed append:
  ```text
  A fault trial whose draw has no operation of the fault's kind after the first completed turn (D7) is skipped in
  the same way: reason `no_eligible_fault_op`, next draw r + 1, listed, counted toward D6's 5 % (P-<n>). `FACT`: all
  six D10 plans have an eligible operation for every fault (FRP §0).
  ```
- Reason: FRP N5.
- Status: `DECISION brief #13`.

**R3-12. §3.3, new item 6, after L175.**
- Proposed:
  ```text
  6. **Skipped-draw reasons (registered):** `not_plannable` (excluded), `compile_failure` (`PLANNER_FAILURE`),
     `no_eligible_fault_op`. The verdict derives the excluded and compile-failure counts and n_draws from the
     manifest's `skipped_draws`. Counts given on the command line (`verdict.py --excluded/--compile-failures`) are a
     cross-check only; a mismatch is reported.
  ```
- Reason: `verdict.py:60-61, 169-173`.
- Status: `DECISION N-R3-8`.

**R3-13. §3.4 sub-blocks, L180.**
- Current: "- **Sub-blocks (`PROPOSAL`, §9.2 Q7):** clean tours from 33000, fault tours from 33500."
- Proposed:
  ```text
  - **Sub-blocks (decided, P-<n>):** clean tours 33000-33019 in trial order, even seed c1, odd seed straddle; fault
    tours 33500-33509 in the order TF1 c1, TF1 straddle, TF2 c1, ..., TF5 straddle; replacements only by §3.3's draw
    rule. §7.6 re-run trials: 33000 (c1) and 33001 (straddle).
  ```
- Reason: FRP Q7; brief #12.
- Status: `DECISION brief #12` (the 33500-33509 range assumes #11 a).

### §4 Conditions

**R3-14. §4 fault block sizes, L216-221.**
- Current: "- **Fault block sizes: [pending: §9.2 Q6].** Sizing rule (`PROPOSAL`): ..."
- Proposed first sentence: "- **Fault block sizes (decided, P-<n>): n = 2 per fault, one per hold (10 fault tours).**"
  [#11 b: n = 3; c: n = 4]. Keep the remaining text of L216-221 as the record of the basis.
- Reason: FRP Q6; brief #11.
- Status: `DECISION brief #11`.

**R3-15. §4.1, L232-237.**
- Current: "- TF5 latency (P-185 (2)): judged as in §5.5. Whether it also applies to a TF5 stop by branch (ii) is **open
  (§9.2 Q5)**." and the `FACT` paragraph saying `analyze_faults.py` S1/S5 accept branch (i) only.
- Proposed:
  ```text
  - TF5 latency (P-185 (2), P-<n>): judged as in §5.5 against whichever rule stopped the tour; for branch (ii) the
    decision time is the failing H2_k online decision (as `analyze_faults.decision_time`). [#10 b: "for branch (ii) the
    latency is reported only."]
  - `FACT` (code): `analyze_faults.py` S5 expects UNKNOWN for "A2/I1 failed (A separated)" (`90abc34`). S1 accepts
    A7d only and `criteria.tf5_latency` looks for an A7d decision only (`criteria.py:959-971`), so a branch-(ii) stop
    is NOT_CHECKABLE today. Both are changed with synthetic branch-(ii) tests before the freeze (§10 item 9). No
    recorded tour has stopped by branch (ii) (FRP §0).
  ```
- Reason: P-184 (2); FRP Q5 and contradictions 1-2; `90abc34`.
- Status: `DECISION brief #10`.

### §5 Criteria

**R3-16. §5.1 `FACT` bullet, L253-256.**
- Current: "`sim_time_s`, `model_audit`, `t0_solved`, `t0_observed_state` and `numerical_failures` are not fields of the
  records on main; P-185 (1) adds them (committed on branch `p185-seqtour`, `c8f1eaa`, not yet merged)."
- Proposed:
  ```text
  - `FACT`: `sim_time_s`, `model_audit`, `t0_solved`, `t0_observed_state` and `numerical_failures` are record fields
    since the P-185 (1) merge (`de6b231`), present in the verification record 29899 (`460cec1`). `criteria.py`
    (`ff6148d`) judges `t0_observed_state` == solved and an empty `numerical_failures`. An absent field is
    NOT_CHECKABLE and fails the record (missing is never a pass).
  ```
- Status: `MECHANICAL`.

**R3-17. §5.2, after the table (after L270), new `FACT` line.**
- Proposed:
  ```text
  - `FACT` (D31, `04a9baf`; D28 README corrected in `460cec1`): the largest per-turn core slip over the 50 clean
    development tour turns (turn_dev3/4, turn_pilot, 3c) is 0.262 mm; G2's scored maximum is 0.260 mm; limit 1 mm. The
    earlier "0.32 mm over 56 turns" included two guard-stopped `turn_dev1` turns. The per-move core-slip and
    core-rotation limits apply to turns only; carries are covered by §5.3.
  ```
- Status: `MECHANICAL`.

**R3-18. §5.2 pre-fault turns, L272-274.**
- Current: "**Whether it applies to the turns before the fault in a fault tour is open (§9.2 Q4); recommended: judged.**
  `FACT`: `criteria.py` reports them and does not judge them while `FAULT_PREFAULT_TURNS_JUDGED` is TBD."
- Proposed:
  ```text
  It also applies to the turns before the fault in every fault tour (decided, P-<n>); a failure there fails the fault
  trial. `FACT` (FRP §0): the 19 committed fault records have one pre-fault turn each and none fails a §5.2 check
  apart from the P-185 state field they predate. (`criteria.py` `FAULT_PREFAULT_TURNS_JUDGED = True`.)
  ```
- Status: `DECISION brief #9`.

**R3-19. §5.3 D8 bullet, L283-290 (up to "`JUDGE_HANDOFF_POSE` TBD).").**
- Proposed:
  ```text
  - cube pose change relative to the receiver <= 1 mm / 2° per handoff (HD §6.4 signal 1). **Judged (P-183 D8, P-<n>)**
    in clean tours and in the handoffs of TF1 tours named below. `FACT`: records since the P-185 merge carry
    `phase_end_core_pose` (§7.1). `E9_scored_g4/handoff_pose.py` and, independently, `criteria.py`
    (`handoff_pose_changes`) compute the change from it, from the end of the receiver's last close attempt to the end
    of the settle, in the receiver's frame. They agree on 29899 c1 (5/5 handoffs 0.019-0.038 mm, 0.06-0.61°;
    `e3f58f0`, `460cec1`). D8's condition "checked on all recorded clean tours with the field" was met by the D10
    pilot [pending: D10: <n> handoffs, max <x> mm / <y>°, 0 NOT_CHECKABLE]. A D10 NOT_CHECKABLE was a mechanical fault
    to be fixed and rerun; a D10 FAIL went back to the user (P-<n>).
    [#4 b: "reported only (P-183 D8 fallback); `JUDGE_HANDOFF_POSE = False`."]
  ```
- Reason: FRP §3 `JUDGE_HANDOFF_POSE`; brief #4.
- Status: `DECISION brief #4`.

**R3-20. §5.3 TF1 sentence, L290-292, and §5.5 S6, L316.**
- Current (§5.3): "Reading of §5.5 S6 used by both scripts: in a TF1 tour the criterion applies to every handoff except
  the faulted one (judged by S1/S2); TF2-TF5 tours are not judged under §5.3."
- Current (§5.5 S6): "- S6 (TF1): exactly one retry at the faulted handoff, then the rest of the tour passes every
  §5.2-§5.4 criterion;"
- Proposed §5.3:
  ```text
  In a TF1 tour (S6, P-<n>) §5.3 applies to every completed handoff, the pre-fault handoffs included; the faulted
  handoff's retry count is judged by S1/S2, and its pose change is judged on the successful retry (window from the
  end of the last close attempt), so the failed attempt is outside it. TF2-TF5 tours are not judged under §5.3.
  [N-R3-1 a: "... every completed handoff except the faulted one (judged by S1/S2 only) ..."]
  ```
- Proposed §5.5 S6:
  ```text
  - S6 (TF1): exactly one retry at the faulted handoff; every handoff, turn and reorient of the tour (before and after
    the fault) passes §5.2-§5.4, with the faulted handoff's retry allowed and its pose judged as §5.3 states;
  ```
- Reason: `e3f58f0` implemented the reading "all but the faulted handoff" (`criteria.py:674-690`); FRP N3 and
  contradiction 5; brief #4 a's wording.
- Status: `CONFIRM` → `DECISION N-R3-1`. Under N-R3-1 b, `criteria.handoffs_judged_for_pose` must stop skipping the
  faulted handoff (a code change with a test). Under a, the text records the code as is.

**R3-21. §5.3 reorient bullet, L293-294.**
- Current: "- a reorient passes when it completes with no judged contact and no unsupported steps in its phases (the 3c
  rule; there is no per-reorient oracle, but the next turn's oracle and the final state check that no layer moved)."
- Proposed (N-R3-2 A):
  ```text
  - a reorient passes when it completes with no judged contact and no unsupported steps in its phases (the 3c rule;
    there is no per-reorient oracle, but the next turn's oracle and the final state check that no layer moved).
  - **carry displacement (reported, P-<n>):** per carry, the core's displacement in A's gripper frame (D31 metric:
    max over C1_park/C2_carry/C3_unpark of |p_A(t) - p_A(start of C1_park)|, trace columns 7-9), its end vector, its
    rotation from `phase_end_core_pose`, and the holding-segment total; **RCA trigger:** a post-carry static drift
    (end of C2_carry to B's first fingertip contact) > 0.10 mm requires a trace RCA reported with the result; it is
    not a pass/fail criterion. `FACT` (D32): carries 0.77-1.83 mm at the end, segment maximum 2.71 mm (28128, carries
    4+5), post-carry static drift 0.001-0.043 mm (40 clean carries); A2 first attempt 23/23 after a carry; next
    handoff's pose change vs B 0.010-0.116 mm. G2's per-move 1 mm core-slip limit is not applied to carries.
  ```
  [N-R3-2 C: the second bullet becomes "**carry grip (judged):** post-carry static drift <= 0.10 mm ..., checked on
  every recorded clean carry with the trace before the freeze; everything else reported".]
  [N-R3-2 B: "**carry limit (judged):** <= 2.5 mm per carry and <= 3.7 mm per holding segment ...".]
- Reason: D32 §3 Options A/B/C and its recommendation; D31 §4 item 5.
- Status: `DECISION N-R3-2`. Code: `verdict.py` loads traces only for TF5 (line 106), so the trigger (A or C) needs
  the trace for every clean and TF1 record. That is a `verdict.py` / `criteria.py` change with tests.

**R3-22. §5.4 "reported, not judged" list, L302-303.**
- Current: "- reported, not judged: world offset per stage (...), dev3 log-only fires, A3 realignment, hanging-layer
  measures (HD §2.4), per-handoff time and retries, real-time factor."
- Proposed: append "; carry displacement per carry and per holding segment, with the RCA-trigger value (§5.3; D32)".
- Status: `MECHANICAL`. All three options of N-R3-2 report these values; the change is withdrawn only if the user
  declines reporting.

**R3-23. §5.4 G2 trial totals, L304-305.**
- Current: "- G2's trial-level totals (core slip 2 mm, rotation 2° relative to arm A) do not carry over: the cube changes
  holder. Reported per holding segment (D8)."
- Proposed append: "`FACT` (D32): one development segment reached 2.71 mm (two consecutive carries, 28128); all other
  recorded segments 0.98-1.43 mm."
- Status: `MECHANICAL`.

**R3-24. §5.6 stored-pass clause, L336-339.**
- Current: "G2's further cause "stored pass differing from the independent recomputation" has nothing to compare in G4
  ... **Open (§9.2 Q1); recommended: remove the clause** ..."
- Proposed:
  ```text
  - G2's further cause "stored pass differing from the independent recomputation" does not apply (decided, P-<n>):
    the runner stores no pass and `criteria.py` is the only verdict path. A record that carries a `pass` key is
    INVALID (guard against a second verdict path; `criteria.aggregate`, test updated).
  ```
- Reason: FRP Q1 and contradiction 12; `criteria.py:1144-1145`.
- Status: `DECISION brief #7`.

**R3-25. §5.6, new bullets after L342.**
- Proposed:
  ```text
  - **RERUN_REQUIRED (not a verdict):** the verdict driver runs the integrity checks twice; if they disagree, no verdict
    is given and the driver is run again (§7.4, "a file-read INVALID must reproduce", as G2 §6).
  - **PROVISIONAL:** a verdict is final only in scored mode, with `run.py` `FROZEN = True`, no unresolved TBD in
    `criteria.py` and no unresolved input of the driver; any other verdict is labelled PROVISIONAL. A smoke run (the
    D10 pilot) is never a G4 verdict.
  ```
- Reason: `verdict.py:7-18, 152-155, 182-187`; G2 pre-registration L390-393.
- Status: `MECHANICAL`.

### §6 Sample size and compute

**R3-26. §6 basis bullet, L357, and the compute tail, L373-374.**
- Current (L357): "- P-168 R-5 caps classical G4 pilots and RCA at about 5 compute days (the scored run is not named
  there)."
- Proposed:
  ```text
  - P-168 R-5 caps classical G4 pilots and RCA at about 5 compute days. **Cap for the D10 pilot plus the scored run
    (decided, P-<n>): about 5 machine-days including resumes**, a stop-and-report trigger, not a target. `INFERENCE`
    (brief §1): about 95 h modelled (D10 about 16.6 h; clean block about 58 h; faults about 14 h; re-runs about 6 h).
    [pending D10: measured wall per tour <x>-<y> min against the model's <z> min.]
  ```
- Reason: brief conflict C6, #18; FRP 10.7.
- Status: `DECISION brief #18`.

### §7 Run integrity

**R3-27. §7.1 executor interface, L384-388.**
- Current: "... `FACT`: committed on branch `p185-seqtour` (`c8f1eaa`), not merged; the reruns are pending."
- Proposed last sentence: "`FACT`: applied and merged (`de6b231`); the bitwise regression, the static tests and
  `indep_check.py` pass at the merged code and the controller is unchanged (`460cec1`; §2, §7.7)."
- Status: `MECHANICAL`.

**R3-28. §7.1 record schema, L389-401.**
- Current: "... **plus, under P-185 (1)** (`c8f1eaa` field names): ... (The earlier citation `seq_tour.py:86-99, 823-836`
  was stale: ... and the P-185 patch moves them again.)"
- Proposed: replace "**plus, under P-185 (1)** (`c8f1eaa` field names)" with "**plus, since the P-185 (1) merge**
  (`de6b231`; present in the 29899 verification record, `460cec1`)". Replace "(`ecdc647`, audit only)" with "(`ecdc647`,
  merged in `de6b231`, audit only; 58 phases in 29899)". Delete the parenthesis "(The earlier citation ... moves them
  again.)" and end with:
  ```text
  The schema is cited by field name only. The records keep no full simulator state (P-<n>): G5's re-rendering
  re-simulates recorded tours deterministically with a dump hook whose non-intrusiveness is checked (G5 draft S3).
  ```
- Reason: D28 README lines 334-337; brief #6 and conflict C7.
- Status: `MECHANICAL`, except the last sentence: `DECISION brief #6`. Under #6 b, a new audit-only field is added
  before the pilot, and step 0 is rerun.

**R3-29. §7.1 failure reason, L402-408.**
- Current: "- **Failure reason (`PROPOSAL`, §9.2 Q2):** ... Recommended: the runner records only runner-level reasons
  ... registered before the freeze."
- Proposed:
  ```text
  - **Failure reason (decided, P-<n>):** the runner records runner-level reasons only: `failure_reason_map =
    {"harness_exception": "OTHER", "void_start": "OTHER"}`, with the traceback or `void_reasons` in the record (`FACT`:
    the D10 trial list uses this map, `734e6ad`). The verdict assigns the reason of every other failing record from
    its first failing criterion id, in the order 5.1 → 5.2 → 5.3 → 5.4 → 5.5 → 8, by the table of FRP Q2 (registered
    here as Appendix A at the freeze). The reason is reported only, never part of pass/fail, and all failing criterion
    ids are listed beside it.
  ```
- Reason: FRP Q2; brief #8; `verdict.py` UNRESOLVED_INPUTS "failure_reasons" (line 62).
- Status: `DECISION brief #8`.

**R3-30. §7.3 shared machine, L425-435.**
- Current (L427-429): "**`PROPOSAL`:** `min_free_mem_gb` = the largest peak RSS per tour measured in the D10 pilot ...
  The margin, and whether the check is also made before each tour, are **open (§9.2 Q3)**."
- Proposed:
  ```text
  - The runner refuses to start (first start and every resume) when free memory (`MemAvailable`) is below
    `min_free_mem_gb`. **Rule (decided, P-<n>, registered before the pilot):** `min_free_mem_gb` = max(2.0,
    ⌈1.5 × P⌉ rounded up to 0.5 GB), P = the largest `peak_rss_mb`/1024 over the D10 records; one worker (D11).
    [pending D10: P = <x> GB → <y> GB.] The pilot ran with the provisional 2.0 GB (`734e6ad`). The 2.0 GB floor is an
    `ASSUMPTION` chosen for G4, not a G2 precedent (G2's 2.0 GB was a disk check, FRP §4).
  - **Before each tour** the runner checks again; below the threshold it **waits**, polling every 60 s, logged, with
    the wait time recorded in the record, up to 6 h, then stops as an interruption (exit 3) (P-<n>).
    [#3 b: "stops at once as an interruption (exit 3)"; #3 c: "no per-tour check".] `FACT`: today `run.py` checks
    only at the start (`run.py:803`); its messages follow P-185 (3) and D11 (`ff1a267`).
  ```
- Reason: FRP Q3, N6, §4; brief #2, #3.
- Status: `DECISION brief #2, #3`.

**R3-31. §7.3, new sub-bullet "Launch procedure", after L435.**
- Proposed:
  ```text
  - **Launch procedure (P-<n>):** the D10 pilot and the scored run are started in the foreground of the user's own
    WSL terminal (Ubuntu-24.04, `~/.venvs/rubiknetic`, repository `/mnt/c/dev/Rubiknetic`), not from a Claude Code
    background shell and not detached with `setsid`/`nohup` (`docs/REPRODUCE.md` §2.2). `FACT`: Claude Code's
    memory-pressure reaper stopped G4 development runs three times: 28131 (fault development wave), 28141 (fault
    pilot), and the first P-185 verification chain during 28129 (D28 README lines 198-199, 235-236, 325-326); the
    chain rerun from the user's own WSL terminal completed (`460cec1`). The pilot launcher
    `pilot_d10/run_pilot.sh` (`e3f58f0`) makes start 1 stop itself after the first record is linked (`--stop-after 1
    --stop-point after_link`), resumes once automatically, and leaves any later interruption for review. The pilot
    starts from a clean, committed HEAD (`git status --porcelain` empty, recorded in the pilot report; FRP N7).
  ```
- Reason: brief #5 (whose recommendation corrects FRP §4's `setsid nohup`); REPRODUCE.md §2.
- Status: `DECISION brief #5`.

**R3-32. §7.3 first bullet, L416-417.**
- Current: "Scored tours run one at a time (**decided, P-183 D11**; two only if the measured peak RSS shows two fit and
  the user agrees)."
- Proposed append: "Decided after the D10 measurement (P-<n>): one at a time for G4 [#15 b: two, since 2 × P +
  `min_free_mem_gb` = <x> GB fits]."
- Status: `DECISION brief #15`.

**R3-33. §7.4, L437-439.**
- Current: "As G2 §4.4 and §6: read-only (`integrity.py`), deterministic, may be re-run; a file-read INVALID must
  reproduce; every verdict run kept as `verdict_runs/VERDICT_<UTC time, microseconds>.md/.json` in exclusive-create
  mode."
- Proposed:
  ```text
  As G2 §4.4 and §6, by the verdict driver `experiments/E9_scored_g4/verdict.py` (`19579f0`; `tests/test_g4_verdict.py`):
  1. `integrity.py` runs twice (read-only); if the two runs disagree the result is RERUN_REQUIRED and no verdict is
     given (a file-read INVALID must reproduce).
  2. One criteria entry per manifest trial: the parsed record (none if missing), the manifest's draw seed and sequence,
     the block (scored: the manifest experiment G4-1..G4-6), and the trace where a criterion needs it (TF5 latency;
     carry values, §5.3).
  3. `criteria.aggregate` gives INVALID / INCOMPLETE / NOT PASSED / PASS (§5.6) with the start count and the §3.3
     counts from the manifest (§3.3 (6)).
  4. A supplied §7.6 selfcheck result for this manifest that is not bitwise identical makes the run INVALID.
  5. Unresolved items (TBD constants in `criteria.py`, inputs the driver cannot settle) are listed. Any of them makes
     the verdict PROVISIONAL (§5.6).
  Every run is kept as `verdict_runs/VERDICT_<UTC %Y%m%dT%H%M%S.%fZ>.md/.json` in exclusive-create mode; there is no
  "latest" file. Command: `python experiments/E9_scored_g4/verdict.py RESULTS_DIR --mode scored [--selfcheck FILE ...]`
  (smoke: `--mode smoke --trials FILE`). Exit 0 PASS, 1 NOT PASSED / INCOMPLETE, 4 INVALID / RERUN_REQUIRED.
  ```
- Reason: `verdict.py` docstring lines 1-31 and 237.
- Status: `MECHANICAL` (item 2's carry part depends on N-R3-2; item 3's counts depend on N-R3-8).

**R3-34. §7.6, L453-462.**
- Current: "- `PROPOSAL`: after the scored run, re-run 2 pre-listed scored trials ... `cmp_prefix.py` opens
  `<dir>/trace_<TAG>.npz` ... the re-run needs a name adapter (or a runner re-run mode) before it can use
  `cmp_prefix.py` (freeze-readiness proposal N2; not changed here)." and "`FACT`: no G4 `selfcheck` exists yet (§10
  item 3)."
- Proposed:
  ```text
  - After the scored run, the pre-listed trials 33000 (c1) and 33001 (straddle) (§3.4, P-<n>) are re-run with
    `experiments/E9_scored_g4/selfcheck.py rerun RESULTS_DIR EXP/TID --scratch DIR --as-runner-worker` (`19579f0`;
    `tests/test_g4_selfcheck.py`) at the frozen commit, each in one fresh spawned worker through `run.run_job`, into a
    separate scratch folder, with `run.py`'s own file writer. The trace and every signal array must be bitwise equal
    (mode `full`: every array of either file, same dtype, shape and bytes). Each result is kept as
    `SELFCHECK_<UTC>_<exp>_<tid>.json` (exclusive create) and passed to `verdict.py --selfcheck`. A non-identical result
    makes the run INVALID.
  - **Seed guard (P-<n>):** scored seeds are in no development range, so `seq_tour` admits them only inside a runner
    worker. `--as-runner-worker` sets the worker marker `RUNNER_ENV` to the scratch path for that one worker and passes
    only that trial's seed. **Disclosed:** `seq_tour.py:74`'s comment says only `run.py` sets the marker; the guard
    checks only that it is set; the comment is left unchanged because `seq_tour.py` is a controller path.
    [N-R3-3 b: "`run.py rerun` mode reads the scored manifest and admits only the pre-listed re-run seeds ..."]
  - Before the freeze: physics identity of the merged code against committed development records with
    `selfcheck.py compare --mode prefix` (cmp_prefix.py's rules, verified equal on 9 cases; runner and command-line file
    names are both accepted), as the step-4 regression (29899 vs turn_dev4, 28129 vs 3c), and one real re-run of a D10
    pilot record at the freeze commit (`G4_SELFCHECK_REAL_SIM=1`, §7.8; N-R3-4).
  ```
- Reason: `selfcheck.py` docstring lines 1-47; FRP N2 and contradiction 9 (resolved for smoke, open for scored); brief
  #12.
- Status: `DECISION N-R3-3` (also brief #12, N-R3-4). Mechanical parts: the description of `selfcheck.py` and the removal
  of the stale "no selfcheck exists" text.

**R3-35. §7.7 `indep_check` bullet, L466-467.**
- Current: "- `indep_check.py` re-run at the frozen code (`FACT` at `2b07614`: d.ctrl hash identical on 193,262 steps, 7
  online decisions equal, with every audit reader corrupted);"
- Proposed:
  ```text
  - `indep_check.py` re-run at the frozen code (`FACT`: d.ctrl hash identical on 193,262 steps and 7 online decisions
    equal, with every audit reader corrupted, at `2b07614`, at the P-184 code (`ec99c3d`) and at the merged P-185 code,
    whose clean ctrl hashes equal the P-184 clean run (`460cec1`)); under the zero-diff rule (§10 item 5, P-<n>) the
    merge-commit result stands for the frozen code if no controller path differs;
  ```
- Status: `MECHANICAL` (the last clause is `DECISION brief #14`, see R3-39).

**R3-36. New §7.8 "Freeze test procedure", after L470.**
- Proposed:
  ```text
  ### 7.8 Tests at the freeze commit (P-<n>)
  "All tests, 0 skipped" means, at the freeze commit, in WSL with `~/.venvs/rubiknetic`, one pytest process each for:
  (1) `tests/test_scored_m7.py` (G1; own process because of a module-cache seed-shift order effect in frozen G1 files,
  FRP addendum, `df310eb`); (2) `tests/test_scored_g2.py` with `G2_REQUIRE_SCENE=1`; (3) the G3 RL tests
  (`test_g3_residual.py`, `test_g3_env.py`; `rl` group); (4) every other test file, with `G4_SELFCHECK_REAL_SIM=1`
  and `G4_SELFCHECK_RESULTS`/`G4_SELFCHECK_KEY` naming a D10 pilot record, so that the real re-run test
  (`tests/test_g4_selfcheck.py`) runs (about 3 h) instead of being skipped. Each process must report 0 failed, 0
  errors, 0 skipped; outputs are kept in the freeze log. `tests/test_scored_m7.py::test_counts` (needs the git-ignored
  near-field tables) runs here, unlike CI. CI runs the same split without the git-ignored inputs (`a49d119`,
  `.github/workflows/ci.yml`).
  ```
- Reason: FRP addendum; brief #16; `a49d119`; `docs/REPRODUCE.md` §3; `tests/test_g4_selfcheck.py:352-357`.
- Status: `DECISION brief #16` + `N-R3-4`.

### §8 Monitor thresholds

**R3-37. §8 `FACT` bullet, L483-486, appended.**
- Proposed append: "After the P-185 merge the same two prefixes are again bitwise equal (`460cec1`) [and the D10 pilot
  had <k> online-rule fires outside a faulted operation]."
- Status: `MECHANICAL`.

### §9 Decisions

**R3-38. §9.1 / §9.2, L491-553.**
- Proposed structure:
  - §9.1 heading becomes "Decided (P-183, P-184, P-185, P-<n>)". Add one line per answered brief item, in the form
    "Brief #n (draft Q.. / FRP ..): <answer> (P-<n>)".
  - §9.2 keeps only unanswered items. Each existing question gets its brief number: Q1 = #7, Q2 = #8, Q3 = #2 + #3,
    Q4 = #9, Q5 = #10, Q6 = #11, Q7 = #12.
  - Add as Q8-Q13 the G4 items of the brief that are not in revision 2a: #1, #4, #5, #6, #13, #14-#18. Add N-R3-1 to
    N-R3-9 from this file.
- Reason: brief §2 deduplication; CLAUDE.md "no phase advancement without DECISION_LOG".
- Status: `MECHANICAL` (structure; the content follows the answers).

### §10 To be finished before a freeze

**R3-39. §10, L555-585: replace the status text of each item.**
- Proposed:
  ```text
  ## 10. To be finished before a freeze (status <date>)
  1. Step-4 fault development and pilot. **Done** (`3e973f6`, `1a78321`; P-184 `68d6b97`). Fault block sizes
     [decided P-<n> | open: brief #11].
  2. D1-D11. **Done** (P-183 `5a62bf9`; edge-5 note `8f16997`).
  3. Code. **Done:** scored runner (`f2544bf`), `integrity.py` (`f2544bf`), independent criteria (`a1c2a7e`),
     P-185 field reading and TF5 last-contact latency (`ff6148d`), static controller-blindness test (`d3e5454`,
     `e521af9`), P-185 (1) interface and fields merged (`de6b231`, verified `460cec1`), `analyze_faults` S5 branch (ii)
     label (`90abc34`), runner messages (`ff1a267`), revision 2a (`e3f58f0`: frozen-path coverage test, D8 in
     `criteria.py`, TF1 rule, runner file names in `handoff_pose.py`), verdict driver and re-run tool (`19579f0`).
     **Open:** per-tour memory wait in `run.py` (brief #3; before the pilot if #3 a); `criteria.py` TBDs set from the
     answers (`N_FAULT_PER_TF`, `JUDGE_HANDOFF_POSE`, `FAULT_PREFAULT_TURNS_JUDGED`; `TF5_EXPECTED_RESTATED` replaced by
     code); stored-pass guard (#7); S1 and `tf5_latency` for branch (ii) (#10); failure-reason table (#8); TF1
     faulted-handoff rule (N-R3-1); carry reporting and RCA trigger with traces in the verdict (N-R3-2); skipped-draw
     vocabulary (N-R3-8); `verdict.py`/`selfcheck.py` and their tests in `FROZEN_PATHS` and the coverage roots
     (§2); the final frozen-path list at the freeze review; tests per §7.8.
  4. Scored plans compiled and hashed. **Partly:** draws 533000-533999 plan 1000/1000, planner only (`a01ce92`).
     **Open:** compile the 30 draws after #11/#12; D6 5 % check; D7 fault ops; `scored_trials.json`; §3.4 seed search
     repeated and recorded (with §11 item 8).
  5. `indep_check.py` and the regression at the final code. **Done** at the P-184 code (`874558e`, `ec99c3d`) and at
     the merged P-185 code (`460cec1`). **Rule (P-<n>, brief #14; N-R3-6):** these results stand for the frozen code if
     `git diff --name-only <de6b231 or the pilot commit> <freeze commit> -- <controller paths>` is empty, recorded in
     the freeze log; otherwise both are rerun at the freeze commit. The selfcheck runs at the freeze commit in any
     case (§7.8).
  6. Peak memory per tour and threshold. **Open:** from the D10 records (`peak_rss_mb`) by the rule of §7.3.
  7. D10 pilot and report. **Done:** trial list (`734e6ad`), plans (`a01ce92`), launcher (`e3f58f0`). **Open:** the
     run [<commit>], `verdict.py --mode smoke` on its records, `handoff_pose` (D8 gate), carry values (N-R3-2), D31
     ledger update (N-R3-9), pilot report.
  8. Reviews (one reviewer per round, as G2) until "ACCEPTABLE AS IS"; approval in DECISION_LOG; freeze commit
     (`FROZEN = True`). **Open.**
  9. P-184 TF5 changes verified. **Done:** reruns (`49c989a`, `0e77962`), regression (`874558e`), `indep_check.py`
     (`ec99c3d`), S5 label (`90abc34`). **Open:** S1 and `tf5_latency` for branch (ii) (#10).
  10. TF5 latency from last contact. **Done** (P-185 (2), `ff6148d`).
  ```
- Reason: `git log`; FRP §5 and §8; brief §1.
- Status: `MECHANICAL` (the "Rule" sentence of item 5 is `DECISION brief #14` + `N-R3-6`).

### §11 Gaps

**R3-40. §11 existing items 5, 6, 15, 17, L596-601, L619-624.**
- Proposed:
  - Item 5: "*Resolved (revision 2a/3):* computed from `phase_end_core_pose` (merged `de6b231`) by `handoff_pose.py` and
    `criteria.py`; judge/report decided (§5.3)."
  - Item 6: "*Resolved:* `seq_tour` returns records to the runner and admits scored seeds only in a runner worker
    (`de6b231`)."
  - Item 15: "*Resolved:* messages fixed (`ff1a267`); threshold rule §7.3."
  - Item 17: "*Resolved:* fields merged (`de6b231`) and present (`460cec1`)."
- Status: `MECHANICAL`.

**R3-41. §11, new items 19-27, after L627.**
- Proposed:
  ```text
  19. (<date>) `verdict.py` and `selfcheck.py` (`19579f0`) and their tests were not in `run.py` `FROZEN_PATHS`, and the
      coverage scan's roots were `run.py`, `criteria.py` and `integrity.py` only (§2).
  20. (<date>) §7.6's scored re-run had no approved path: `selfcheck.py` refuses scored seeds by default; the
      `--as-runner-worker` path relies on the seed guard's truthiness check, against `seq_tour.py:74`'s comment
      (N-R3-3).
  21. (<date>) "All tests, 0 skipped" conflicted with `tests/test_g4_selfcheck.py`'s real-simulation test, which is
      skipped unless `G4_SELFCHECK_REAL_SIM=1` (§7.8, N-R3-4).
  22. (<date>) A single pytest process fails 12 tests and gives 11 errors in `test_scored_m7.py` (seed map applied twice
      through a cached frozen G1 module); both files pass alone (FRP addendum, `df310eb`). Not fixable in place
      (frozen G1/G2 paths); handled by the process split (§7.8; CI `a49d119`).
  23. (<date>) `verdict.py` adds a RERUN_REQUIRED state and a PROVISIONAL label not named in §5.6 (now §5.6, §7.4).
  24. (<date>) The D6 counts were command-line inputs of `verdict.py`; `skipped_draws` had no reason vocabulary (§3.3
      (6), N-R3-8).
  25. (<date>) Carry displacement 1-2 mm per carry was judged nowhere and its driver is unidentified (D31 `04a9baf`, D32
      `9f8bd1a`; §5.3, N-R3-2). `verdict.py` loads traces for TF5 only, so any carry value needs a code change.
  26. (<date>) The D28 README's core-slip figure (0.32 mm over 56 turns) counted two guard-stopped turns; corrected to
      0.262 mm over 50 (`460cec1`). No criterion changes.
  27. (<date>) Outside the draft, noted for the record: `docs/REPRODUCE.md` §3 still has an `INFERENCE` that CI's first
      pytest step runs `test_scored_m7.py` with the G4 tests, but `.github/workflows/ci.yml` ignores it in that step
      and runs it alone (`a49d119`). FRP §1/§8 still list the merge, P-184 `indep_check` and the runner messages as
      open (brief C12).
  ```
- Status: `MECHANICAL`.

### §12 Limitations

**R3-42. §12, new item 10.**
- Proposed:
  ```text
  10. During every carry the cube slides about 1-2 mm in arm A's grip (0.77-1.83 mm per carry; 2.71 mm over two
      consecutive carries in one holding segment), along A's approach axis and in the pad plane, in this simulation's
      contact model. It is reported, not judged (§5.3), and it is removed when A releases at the next handoff. Its driver
      is not identified: not gravity on compliant pads (net motion against gravity in 67/68 carries, D32). [N-R3-7 a:
      "the four-arm replay found <...>".] `INFERENCE`: a real gripper may behave differently.
  ```
- Reason: D32 §2.2-§2.7 and §3 recommendation ("state in §12").
- Status: `MECHANICAL` (bracket: `DECISION N-R3-7`).

**R3-43. §12, new item 11.**
- Proposed:
  ```text
  11. RL is not part of this gate (P-168 R-3). The R-3 ledger (D31, `04a9baf`) finds no skill that qualifies for RL
      under the best classical controller (e.g. handoffs 0/284 pooled unscored, Wilson [0, 1.3 %]; G2 turns 0/360).
      [N-R3-9 a: "It is updated with the D10 pilot and this run as separate, labelled sources (reported only)."] Where
      RL goes for v1 is open (brief #19).
  ```
- Status: `MECHANICAL` (bracket: `DECISION N-R3-9`).

**R3-44. §12, new item 12.**
- Proposed:
  ```text
  12. Phase-4 tasks 1 (solver integration) and 7 (naive vs manipulation-aware planning comparison) are outside the G4
      gate and moved to G6 (P-<n>; G6 draft §8.1 options A vs B). Replanning after a failure is not part of G4: the
      VALIDATION_PLAN item "bounded retry/replan/stop" is met by retry (TF1) and stop (TF2-TF5) (§1).
  ```
- Reason: draft §11 item 10; brief #17 and conflicts C3, C10.
- Status: `DECISION brief #17`.

**R3-45. §12 item 7, L639-640, appended.**
- Current: "7. Controllers and monitor thresholds were set on development and pilot seeds; margins (...) are stated, not
  guaranteed."
- Proposed append: "The thinnest judged margins on allowed edges: core rotation 1.389° against 2.0° (28128 t10, D31);
  handoff translation 0.315 mm against 1 mm (FRP §0)."
- Status: `MECHANICAL`.

**R3-46. §12, new item 13 (only with brief #6 a).**
- Proposed:
  ```text
  13. The records keep no full simulator state; later camera re-rendering (G5) depends on deterministic
      re-simulation, shown so far by bitwise regressions on development prefixes (`874558e`, `460cec1`).
  ```
- Status: `DECISION brief #6`.

---

## 5. Not proposed here
- No change to criteria thresholds, seeds, sample sizes, monitor settings, controller code or the edge set.
- Not covered: D30 (`609eebe`, G6 edge value) and the untracked `experiments/D33_edge_precheck/` (not committed; not
  read). Neither bears on the G4 text.
  - *Erratum 2026-12-11:* D33 was committed as `bb72068` (2026-12-10 19:43:58 -0800), 8 s before this file
    (`685af52`, 19:44:06), so it was tracked but not read here. D33 does bear on the G4 text: it found that allowed
    greedy rank 8 (A `p97:n-x:y+y → n+y:y+z`) has edge 6's ≈ 1 mm stand margin and is used 3 times by the D10 pilot
    plans; D35 (`7528df2`) quantifies a 10 mm carry-only stand gate. This proposal has no R3 change for either; the
    rank-8 decision is open (P-186 `5f61d85` leaves it open; `docs/G4_FREEZE_STATUS_2026-12-11.md` §3 G-1).
- No text is proposed for G5/G6 drafts; brief tiers 3-5 do not change the G4 draft beyond R3-43 and R3-44.
