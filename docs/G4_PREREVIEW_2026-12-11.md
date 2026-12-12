# G4 pre-registration: review 0 (pre-review), 2026-12-11

**Status: UNSCORED review 0, `PROPOSAL`.** It is not a formal review round, not a decision and not a sign-off.
- Commit reviewed: `5f61d850bee5da7aedbd25782a4b5f1c78896fef` (HEAD, P-186).
- Date: 2026-12-11.
- Reviewer: one independent reviewer agent, read-only. The only file it wrote is this one.

**Scope.** The draft (revision 2a, cited as `L<n>`), Rev3, FRP; `E9_scored_g4/{run,criteria,integrity,verdict,
selfcheck,handoff_pose}.py`; `D28_g4_planner/{seq_tour,analyze_faults}.py`, the five named tests and the G3/B1c start
modules `seq_tour` loads; DECISION_LOG P-168 and P-173..P-186, VALIDATION_PLAN G4, D33/D35/D38.

**Method.** Static reading only. No simulation, model build, plan compile or test run. Two short read-only scripts
printed plan and JSON structure. Labels as `CLAUDE.md`: `FACT` (file:line given), `INFERENCE`, `PROPOSAL`. Anything I
could not confirm is marked `UNVERIFIED`.

## VERDICT: REQUIRES CHANGES

**Counts:** 4 blocking, 12 required, 10 minor.

As things stand, the verdict cannot be final. The task distribution is not fixed. A fault trial could pass without its
fault being checked. And the registered trial list is neither frozen nor validated against §3-§4.

---

## Findings (ordered by severity)

### BLOCKING

**B1. Under the current `verdict.py`, a scored G4 verdict can never be final.**
- Location: `verdict.py:57-66, 175-183`; `criteria.py:141-161`; draft §5.6 (L331-345), §7.5 (L450-451).
- Problem (`FACT`):
  - `UNRESOLVED_INPUTS` has four entries.
  - Only `plan_counts` is ever removed (`:179-180`).
  - `selfcheck` is replaced by another "coverage cannot be confirmed" string but stays pending (`:176-178`).
  - `failure_reasons` and `stored_pass` are never removed.
  - So `final` (`:182-183`) is always False, and every scored verdict is labelled PROVISIONAL.
  - Separately, the four TBD constants (`criteria.py:141-148`) keep `unresolved()` non-empty. P-186 (4) has now
    decided one of them (`JUDGE_HANDOFF_POSE`); the code still says None.
- Why it matters: the pre-registration has no defined route to a final PASS or NOT PASSED. A reviewer cannot sign off
  a verdict rule that cannot complete.
- Required change:
  - Each `UNRESOLVED_INPUTS` entry gets a code path that clears it:
    - the reason table (#8) and the stored-pass guard (#7) in `criteria.py`;
    - a registered list of the §7.6 re-run keys in the frozen scored list, which `verdict.py` checks for coverage
      (see R6).
  - Set every TBD constant from a recorded decision.
  - Add a test showing that a complete, frozen, fully-decided fake run gives `final: true`.
- Rev3 coverage: partly (R3-24, R3-29, R3-34, R3-39 item 3 name the code changes; none says the driver's pending
  list must become empty).

**B2. Nothing binds a fault trial's record to the fault its manifest entry registers, so a fault trial can pass as a
clean tour.**
- Location: `verdict.py:104-105` (block = manifest `exp`); `criteria.py:1037-1046` (kind = the record's own `fault`);
  `integrity.py:212-235`.
- Problem (`FACT`):
  - `record_problems` compares the runner's metadata and `spec`. `spec` is the runner's own copy of the manifest, so
    it matches by construction (`run.py:420`).
  - It never compares the tour-written `rec["fault"] = {"id", "op", "op_kind"}` (`seq_tour.py:157`) with the
    manifest's `fault` / `fault_op`.
  - It also never compares `rec["plan"]` and `rec["ops"]` with the hashed plan file.
  - So a G4-4 (TF3) entry whose record has `fault: null` is evaluated as kind `clean` and can pass.
  - `aggregate` then counts it as a G4-4 pass (`criteria.py:1142, 1164-1166`).
  - No test covers a mismatch between block and kind (`tests/test_g4_verdict.py:136, 320-322` test the smoke and TF5
    paths only).
- Why it matters: the verdict's independence is meant not to rely on the executor honouring its inputs. Today a
  failure to inject a fault would score as a pass of that fault block.
- Required change: in `integrity.record_problems` (scored and smoke), make each of the following INVALID:
  - the record's `fault.id` / `fault.op` differ from the manifest's `fault` / `fault_op`;
  - the record's `ops` differ from the hashed plan's ops;
  - `plan` does not resolve to the manifest plan.
  - In `criteria.aggregate`, a disagreement between block and kind is a failure.
  - Add tamper tests for each.
- Rev3 coverage: not covered.

**B3. The eligible task distribution is not settled: the rank-8 carry edge is undecided.**
- Location: draft §3.1 (L140-154); Rev3 §5 (L783-784, "D33 … not read"); status sheet row G-1; D33 README:36-49;
  D35 README:51, 76-77, 121, 163-169; P-186 ("the rank-8 carry … stay open").
- Problem (`FACT`):
  - Allowed greedy rank 8 (A `p97:n-x:y+y → n+y:y+z`) has 0.9-1.2 mm static stand clearance. That is the same margin
    as excluded edge 6, which touched the stand in 4 of 6 runs (P-184 (1)).
  - The D10 pilot plans use rank 8 three times (`seq_528146` ops 4 and 12, `seq_528147` op 4), on left-knuckle paths
    never simulated before.
  - Excluding rank 8 changes the mean handoffs per scored draw from 14.57 to 17.26 (D35:121). That changes §3.1, §6
    and §12.
  - Rev3 has no change for it.
- Why it matters:
  - The scored list cannot be compiled (§3.3 (2)) until the allowed set is final.
  - Whatever is chosen after seeing the pilot is a data-driven exclusion, like edges 5 and 6, and must be disclosed.
  - `INFERENCE`: if rank 8 is kept, a stand contact in a scored carry is a plausible single-failure route to NOT
    PASSED (0/14 runs, Wilson upper bound about 22 %, D35:165).
- Required change:
  - The user decides G-1 before the scored list is compiled.
  - The draft records the outcome in §3.1 (allowed-set label and edge list), §6 (wall model), §0/§12 (disclosed as
    chosen after the pilot, with the pilot's rank-8 contact counts) and §3.4 (compiler version).
- Rev3 coverage: not covered.

**B4. The registered scored list is not frozen and is not checked against §3.2-§4.**
- Location: `run.py:66, 77-123, 215-304`; `integrity.py:113-115, 267-269`; draft §3.2 (L158-159), §3.4 (L180), §4
  (L201-216).
- Problem (`FACT`):
  - `E9_scored_g4/scored_trials.json` is the reference that both resume and the verdict compare against, but it is
    not in `FROZEN_PATHS`.
  - `integrity.registered_trials` reads only `trials`. The registered `config` and `skipped_draws` are never compared
    with the manifest at verdict time.
  - `load_trials` checks only that `fault_op` has the right kind and comes after some turn (`run.py:293-298`). It
    does not check that it is the **first** eligible op (P-183 D7). `criteria.first_eligible_fault_op` is reported
    only (`criteria.py:1054`).
  - It does not check: the block sizes (N_CLEAN = 20, n per fault), hold balance and parity (§3.2, R3-13), the seed
    sub-blocks, or that every scored seed lies in 33000-33999.
- Why it matters: every scored plan is compiled before the freeze, so the person writing the list can see the plans.
  Today they could pick a later fault op or an unbalanced list, and the verdict would still say PASS.
- Required change:
  - Add `scored_trials.json` to `FROZEN_PATHS`.
  - In scored mode, `load_trials` and `integrity` refuse or invalidate a list that breaks any registered rule:
    - D7 first eligible op;
    - per-block counts;
    - hold by seed parity;
    - sub-block ranges;
    - D3 range;
    - `skipped_draws` reasons from the registered vocabulary (N-R3-8).
  - Compare the registered `config` and `skipped_draws` with the manifest at verdict time.
- Rev3 coverage: partly (R3-11, R3-13, R3-14 and N-R3-8 define the content; nothing freezes or enforces it).

### REQUIRED

**R1. TF1: the text allows a successful retry at another handoff, the code fails it.**
- Location: draft §5.5 S6 (L316) with §5.3 D4 (a) (L279-281); `analyze_faults.py:475-476`; `criteria.py:913-933`,
  `:1021-1023`; `tests/test_g4_fault_analysis.py:99` (`test_tf1_fail_second_retry_elsewhere`).
- Problem (`FACT`):
  - S6 says that after the faulted handoff "the rest of the tour passes every §5.2-§5.4 criterion". Under D4 (a),
    §5.3 allows a successful retry.
  - `criteria.py` keeps analyze_faults' `no_retry_elsewhere` and `rec_retries_eq_1` checks, so such a TF1 tour
    fails.
  - Its own §5.3 path (`handoff_criteria(clean=True)`) passes the same tour.
- Why it matters: one criterion has two implementations with opposite results, and the same retry passes in a clean
  tour but fails in a TF1 tour.
- Required change: the user chooses one rule. The text, S6 in `criteria.py` (override the two checks or keep them)
  and the test then follow it.
- Rev3 coverage: not covered (R3-20's new S6 text is silent on retries elsewhere).

**R2. In TF2-TF5 tours the handoffs, reorients and carries before the fault are not judged.**
- Location: draft §5.3 (L290-292, "TF2-TF5 tours are not judged under §5.3"), §5.5 (L307-318); `criteria.py:991-1026`.
- Problem (`FACT`):
  - For TF2-TF5 only fault-definition, S1-S6, penetration and TF5 latency are judged.
  - So a robot-stand or arm-arm contact, or an unsupported step, in a carry or handoff before the faulted op passes.
    S4 checks support only after the decision.
- Why it matters: these operations are ordinary clean-path operations, the same ones brief #9 asks to judge for turns.
- Required change: extend #9 to §5.3 for every operation before the faulted op in TF2-TF5 tours, or record that they
  are unjudged and disclose it.
- Rev3 coverage: not covered (R3-18 covers turns only).

**R3. N-R3-1 (b) contradicts P-186 (4).**
- Location: Rev3 §3 N-R3-1 and R3-20; DECISION_LOG P-186 (4).
- Problem (`FACT`):
  - P-186 (4) records #4 a: pose "judged in clean tours and in TF1's **non-faulted** handoffs".
  - N-R3-1's recommended option (b) also judges the faulted handoff, and R3-20 would change `criteria.py` to do so.
- Why it matters: applying (b) would quietly amend a decision that was just recorded.
- Required change: close N-R3-1 as (a), which is what P-186 already records, or present (b) explicitly as an
  amendment of P-186 (4).
- Rev3 coverage: not covered (Rev3 predates P-186).

**R4. `FROZEN_PATHS` leaves out files the draft relies on as frozen evidence.**
- Location: `run.py:77-123`; draft §1 row 1 (L105), §2 (L127-128), §7.7 (L466-470).
- Problem (`FACT`): not listed:
  - `tests/test_g4_frames.py` (§1 says "frozen and run with 0 skipped");
  - `D28_g4_planner/indep_check.py` (rerun "at the frozen code");
  - `scored_trials.json` (B4);
  - `verdict.py`, `selfcheck.py` and their tests;
  - `compile.py` / `planner.py`, which §2 names as the system under test. Their output is hashed, but no compiler
    version is recorded with the scored list.
- Required change:
  - Add these to the list.
  - Record the compile commit and the allowed-set label (plan `meta.allowed`) of each scored plan in the scored list.
  - Extend the coverage-test roots to `verdict.py` and `selfcheck.py`.
- Rev3 coverage: partly (R3-10 adds the verdict and selfcheck files only).

**R5. Nothing tests the "every opened file is frozen or a hashed artifact" claim.**
- Location: draft §2 (L131, L137); `run.py:383-389` ("to be completed by the opened-files coverage test").
- Problem (`FACT`): the AST test covers modules only. The artifact list is hand-made: the model XML, calibration,
  meshes, magnet table, D8 checks and plans.
- Why it matters: G2's standard (review 1 item 5) was "every module a trial loads (tested), and data".
- Required change: one smoke worker with `sys.addaudithook` recording `open` events. Every repo or data path opened
  after import must be in `FROZEN_PATHS` or in `artifacts()`. This can run on the D10 pilot or on a short development
  prefix.
- Rev3 coverage: not covered (FRP 10.3e names it).

**R6. The §7.6 re-run can be selected by the operator.**
- Location: `verdict.py:112-133, 176-178`; Rev3 R3-33 item 4 and R3-34.
- Problem (`FACT`):
  - Selfcheck results are any files named on the command line. Files for other manifests or other modes are
    "ignored".
  - The re-run keys are not registered in any machine-read form.
  - So the operator could leave out a non-identical result, or re-run until one is identical.
- Required change:
  - Register the re-run keys in the frozen scored list.
  - `selfcheck.py` writes its results to a fixed folder beside the results with exclusive create.
  - `verdict.py` reads every result there for the manifest:
    - any non-identical result makes the run INVALID;
    - a missing registered key makes the run INCOMPLETE.
- Rev3 coverage: partly (N-R3-3 covers the seed guard; R3-34 names the trials).

**R7. No fault tour has ever run through `run.py` at the merged code, and no TF1 record has `phase_end_core_pose`.**
- Location: `pilot_d10/trials.json` (6 clean tours); Rev3 N-R3-1 ("the P-185 verification ran TF2 28131 only").
- Problem (`FACT`): the scored run would be the first time these run through the runner:
  - TF1, TF3, TF4 and TF5, with trace loading for TF5 (`verdict.py:106-107`);
  - the TF1 pose rule;
  - the stop paths of `_ops_recorded`.
- Required change (`PROPOSAL`): before the freeze, run one record of each fault kind through `run.py smoke` on the
  already-used fault seeds 28131-28144. They are in `SEEDS_OK`, so no new seeds are needed. Then run
  `verdict.py --mode smoke` on them.
- Rev3 coverage: not covered.

**R8. In smoke mode, uncommitted changes to frozen paths are not detected at start or at resume.**
- Location: `run.py:989` (`head + "+smoke"`, no clean check), `:645-649` (resume compares commits only); FRP N7;
  R3-31.
- Problem (`FACT`):
  - A dirty frozen file during the pilot would be used by later workers and leave no trace.
  - N-R3-6 (a) ("final code" = no controller-path diff between the pilot commit and the freeze commit) assumes a clean
    tree throughout the pilot.
  - The status sheet's claim that the resume "refuses" on frozen-path changes holds for commits only.
- Required change: in smoke mode, log `git status --porcelain -- FROZEN_PATHS` in every STARTS line, and refuse (or
  at least flag in integrity) a dirty frozen path at any start.
- Rev3 coverage: partly (R3-31 checks a clean HEAD at the first start only).

**R9. The P-186 (3) per-tour memory wait does not fit the runner's job submission.**
- Location: `run.py:875` (all futures submitted at once), `:885` (`shutdown(wait=True, cancel_futures=True)`).
- Problem:
  - `FACT`: every tour is submitted up front, so the parent cannot check memory "before each tour".
  - `INFERENCE` (CPython `ProcessPoolExecutor` queues up to `max_workers + 1` items as running): on an `Interrupted`
    raised from a worker exception, `shutdown(wait=True)` lets the already-queued tour run to completion, up to about
    3 h, and then throws its result away. That is an unrecorded outcome plus lost wall time.
- Required change:
  - Specify the design before coding: submit one tour at a time and check memory in the parent before each submit.
  - On `Interrupted`, terminate the workers and do not wait for them.
  - Test both with fake executors.
- Rev3 coverage: partly (R3-30 states the rule only).

**R10. Thread-count settings, which the determinism claim depends on, are not pinned or recorded by the runner.**
- Location: `pilot_d10/run_pilot.sh:6` (`OMP/OPENBLAS/MKL_NUM_THREADS=1`); `run.py:69, 910-924`; draft §7.3
  (L433-435), §7.6.
- Problem:
  - `FACT`: the pin lives only in the pilot launcher. The scored command in the draft and the R3-31 procedure do not
    set it, and `environment()` / `ENV_COMPARED` do not record it.
  - `INFERENCE`: BLAS results can depend on thread count, so a resumed tour or a §7.6 re-run under different settings
    may not reproduce.
- Required change: set the three variables in `run.py` before the workers spawn, and record them in `environment` and
  in `ENV_COMPARED`. Do the same in `selfcheck.py`.
- Rev3 coverage: not covered.

**R11. The plan-level claims in §1 have no implementation.**
- Location: draft §1 row 2 (L106: "every op of every scored plan passes `compile.py`'s static checks (recorded
  clearances)"), §3.1; `run.py:287-298`.
- Problem (`FACT`):
  - `load_trials` checks only that the plan did not fail, has ops, and has matching meta.
  - No code checks the recorded clearances (`chosen.clear_m`, `per_class_min`) against the 15 mm transit / 10 mm
    carry limits.
  - No code checks that every op uses only the allowed edge set (edges 5 and 6, and rank 8 if excluded).
- Required change: add a static plan check in `load_trials` (scored) or in `criteria`, run over the hashed plans, with
  one id per claim.
- Rev3 coverage: not covered.

**R12. The freeze test split in R3-36 would leave RL tests skipped.**
- Location: Rev3 R3-36 (3); `tests/test_g3_screen.py`, `tests/test_g3_train.py` (they import RL dependencies);
  `pyproject.toml:17-20`.
- Problem (`FACT`): process (3) names only `test_g3_residual.py` and `test_g3_env.py`. Process (4) ("every other test
  file") would run the other two without the `rl` group, so "0 skipped" fails.
- Required change: name every test that needs the `rl` group in process (3), or define process (3) as all `test_g3_*`.
- Rev3 coverage: the error is in R3-36 itself.

### MINOR

**M1. Two audit fields default to "no failures" when their attribute is missing.**
- Location: `seq_tour.py:128, 164, 974` (`getattr(arm.sim, "violations"/"numerical_failures", [])`).
- Problem: a missing attribute would read as no edit-audit violations or no numerical failures.
- Required change: add a static or runtime test that `two_arm`'s sim is `AuditedSim` with both attributes
  (`rig.py:50-51`).
- Rev3 coverage: partly (FRP N8 covers `numerical_failures` only).

**M2. Some criteria pass silently when their input is missing.**
- Location: `criteria.py:444, 482-486, 625-627`.
- Problem: if `online_decisions` or `A7d_log` is absent, the §8 consistency checks and the clean-tour A7d-drop check
  pass with nothing to check. That breaks the draft's "missing is never a pass" rule (L256).
- Required change: treat an absent field as NOT_CHECKABLE.

**M3. §8 copies some thresholds that are never checked against recorded decisions.**
- Location: `criteria.py:118-124` vs `:443-452`.
- Problem: the I1 witness 0.3 N, `JAM_FT_N`, `JAM_STALL_HOLD_S` and `R2_N` are copied, but no recorded decision is
  checked against them.
- Required change: check them, or mark them as documented-only.

**M4. The start cap can be reset without detection.**
- Location: `run.py:817-829`; `integrity.py:153-179`.
- Problem: deleting `STARTS.txt` when every record comes from start 1 resets the cap with nothing to show for it, and
  `MANIFEST.json` is hashed nowhere.
- Required change: chain each STARTS line to the SHA-256 of the manifest and of the previous STARTS content, and
  commit `STARTS.txt` after the run (as the G2 results were).

**M5. Two recorded decisions are not reflected where they should be.**
- Location: P-186 (6) vs P-168 R-2; Rev3 R3-07.
- Problem:
  - P-186 (6) ("no full-state dump") replaces P-168's "keep state to re-render camera views … after each handoff"
    but does not say so (brief C7 asked for this to be logged).
  - P-186's disclosure (tier-1 answers recorded after an aborted first pilot start) is missing from R3-07 / §0.
- Required change: state the supersession in P-186 or in the draft, and add the disclosure to §0.

**M6. The draft states an upper bound but not the pass probability or what follows a NOT PASSED.**
- Location: draft §6 (L359-369).
- Problem:
  - Only the upper bound is stated, not the operating characteristic. `INFERENCE`: P(PASS) = (1 − p)^30 over 30
    scored tours: 0.74 at p = 1 %, 0.40 at 3 %, 0.21 at 5 %.
  - Nothing says what follows a NOT PASSED: a new revision, and which seeds.
- Required change: state both. Also report the per-hold bound (10 tours: 25.9 %).

**M7. Robot kinematics are read without noise, and this assumption is not listed.**
- Location: draft §0.6 (L85-88); `seq_tour.py:282-285, 614-616`.
- Problem: the controller reads robot link poses from `d.xpos`/`d.xmat`, which is exact FK with noise-free encoders.
- Required change: add this as an `ASSUMPTION` in §0.6.

**M8. The status sheet is stale.**
- Location: `docs/G4_FREEZE_STATUS_2026-12-11.md:3-6, 20-24, 32-33`.
- Problem: it says "log ends at P-185", "pilot running since 09:58" and "nothing answered". These are superseded by
  `d123c84`, `b93cef0` and P-186. Context only, not the draft.
- Required change: none for the draft. Use P-186 as the current record.

**M9. The scope of the controller-blindness test is not stated.**
- Location: `tests/test_d28_seq_tour_static.py:39-43`.
- Problem: the pre-t0 B1c start (`sq_run.SquareArm.step`, `of_run.Cage2Arm`) is outside the test. I found it
  open-loop for `cand = "cage"` (`sq_run.py:144-158, 215-223`), with core reads used only for audit or trace
  (`:72, 102, 121, 130`).
- Required change: state in §7.7 that the start is a setup procedure outside the test, or extend the test.

**M10. Two pre-registration safeguards are weaker than they look.**
- Location: draft §0.8 (L90-93); `seq_tour.py:133, 1022-1024`.
- Problem:
  - The draft does not explain why the post-hoc change of the TF5 latency reference complies with VALIDATION_PLAN's
    threshold policy (development records only; final set not yet evaluated).
  - The seed guard is an `assert`, which `python -O` strips. `INFERENCE`: low risk.
- Required change:
  - Add the threshold-policy reasoning to §0.8.
  - Have `run.py` refuse when `sys.flags.optimize` is set.

---

## Mapping to revision 3 (R3-xx / N-R3-x)

| Finding | Existing item | Coverage |
|---|---|---|
| B1 final never true / TBDs | R3-24 (#7), R3-29 (#8), R3-34 (#12), R3-39 item 3 | partly |
| B2 fault/plan binding | – | not covered |
| B3 rank-8 / eligible set | – (status sheet G-1; Rev3 §5 says D33 not read) | not covered |
| B4 scored list frozen/validated | R3-11, R3-13, R3-14, N-R3-8 | partly |
| R1 TF1 retry elsewhere | R3-20 (S6 text) | not covered |
| R2 pre-fault §5.3 in TF2-TF5 | R3-18 (turns only) | not covered |
| R3 N-R3-1 vs P-186 (4) | N-R3-1, R3-20 | not covered (conflict) |
| R4 FROZEN_PATHS gaps | R3-10 | partly |
| R5 opened-file coverage | – (FRP 10.3e) | not covered |
| R6 selfcheck selection | N-R3-3, R3-33, R3-34 | partly |
| R7 fault tours via runner | N-R3-1 (notes the gap) | not covered |
| R8 smoke dirty tree | R3-31, FRP N7 | partly |
| R9 per-tour wait design | R3-30 (#3) | partly |
| R10 thread env | – | not covered |
| R11 plan-level checks | – | not covered |
| R12 test split | R3-36 | error in the item |
| M1 | FRP N8 | partly |
| M5 | R3-07, R3-28, R3-46 | partly |
| M2-M4, M6-M10 | – | not covered |

What Rev3 misses because it predates later records:
- D35 and rank 8 (B3).
- P-186 (R3, M5).
- The fault-trial binding (B2) and the list validation (B4), which are not in the FRP either.

## Checked and found sound

1. **Limits match the draft text.** `criteria.py`'s own copies of the §5 and §8 limits match it (2°/1°/0.5 mm/1 mm/
   2.0°, 4°, 5° tilt, 1 mm/3 mm pre-t0, 1/3 retries, R2 58.5 mm × 2, A7d 0.15 s/0.11 N, TF5 0.05 N/0.1 s/0.2 s).
   - Inclusive comparisons follow "≤" throughout.
   - The TF5 latency rule (`criteria.py:936-988`) matches §5.5, including "a decision before last contact passes" and
     NOT_CHECKABLE → fail.
2. **Missing data fails** in §5.1, §5.2, §5.4, D8 and TF5 (`observed_cube`, `need`, `first_unsupported_t` "missing"
   sentinel, `safe_stop` "missing"). The exception is M2.
3. **Clopper-Pearson.** The closed form for k = 0 (`criteria.py:1091-1092`) and the §6 table (25.9 / 13.9 / 9.5 %)
   are correct.
4. **Draw rule.** `random_scramble(6, s + 500000 + 1000 r)` is recomputed independently in `run.load_trials` and
   `criteria.sequence_and_final_state`. The final state is recomputed from the move string with `cube_logic`.
5. **Run integrity.**
   - Covered: ledger and array SHA-256s; temporary and foreign files; `_interrupted/` logging; STARTS numbering;
     reconciled lines; the "present" records left unchanged.
   - The checks run twice (RERUN_REQUIRED).
   - Verdict runs are written in exclusive-create mode.
   - The load-error rule keys on `simulation_started()`.
   - Each tour runs in its own spawned worker.
   - A tour record cannot overwrite runner fields (`run.py:465-469`).
6. **The controller uses robot signals only.**
   - `seq_tour` reads robot FK, encoders, F/T and apertures (`seq_tour.py:278-301, 603-650`, `signals.py:114-159`).
   - Core reads are audit only (`:320-321, 877`, `turn_audit`).
   - Stop decisions use `jam_stop`, R2, A2/I1 and A7d only (`:911-915, 936-942`).
   - The B1c cage start is open-loop (M9).
   - The environment variables read by `of_run.py:77-82` are discarded by `SQR.SQ.clear()` (`seq_tour.py:137-138`).
7. **No forbidden physics shortcut found** on the scored path.
   - State writes occur only on scratch `MjData` copies used for FK/IK (`seq_tour.py:653-657`, `handoff.py:155, 171`).
   - `install_whole_cube_rotation` (a logged pre-t0 setup write) is not called by `seq_tour`.
   - Faults change controller targets or parameters only (`seq_tour.py:150-155`).
8. **The static module-closure test** (`tests/test_scored_g4_runner.py:197-401`) is careful: it follows `sys.path`,
   source loaders and reviewed sites, and has positive and synthetic controls.
9. **Rev3 citations spot-checked and correct:** R3-10 `run.py:77-122`, R3-15 `criteria.py:959-971`, R3-20
   `criteria.py:674-697`, R3-21 `verdict.py:106`, R3-24 `criteria.py:1144-1145`, R3-30 `run.py:803`, R3-34
   `test_g4_selfcheck.py:352-357`.
10. **P-186 matches Rev3's recommended text** for #1, #2, #5 and #6 (R3-04, R3-30, R3-31, R3-28). For #3 and #4 see
    R9 and R3.

`UNVERIFIED`:
- whether every module in the G3 start chain keeps `arm.sim` as `AuditedSim` (assumed from `two_arm.py:411`);
- the CPython queueing detail in R9;
- whether the D10 pilot is running at the time of this review: `pilot_d10/` holds no `run/` or `logs/` folder at
  `5f61d85`.
