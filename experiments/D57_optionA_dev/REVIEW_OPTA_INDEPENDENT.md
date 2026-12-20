# D57 option-A development harness: independent review

Reviewed 2026-12-20 (UTC). Branch `g4-optionA-dev`, commit `15db6f2` (parent `g4-pr2-rca` `d028661`). The reviewer did
not write the harness. Nothing was simulated, compiled, replayed or rendered. Offline checks that ran (WSL, one
process, 9 GB available):
- the 98 D57 tests (`pytest -p no:cacheprovider`): 98 passed, worktree clean afterwards;
- `flag_off_identity.py`, output to a scratch file: PASS;
- `git rev-parse`: `seq_tour.py` blob at 2276c24 = d028661 = `6d77ad2e…`; `git diff --numstat d028661 15db6f2`: 20
  lines added, 0 removed; no non-.py input (`D28 results/`, `D22`, `D8`, `src/`) differs from 2276c24;
- a code-object comparison (Python `compile()` only) of the PR2 `seq_tour.py` and this branch's;
- a seed grep over all 78 local and remote branches.

Labels: `FACT` (checked here), `INFERENCE`, `PROPOSAL`.

## Verdict

**SOUND WITH CHANGES.**
- No serious finding.
- The flag-OFF identity claim holds (`FACT`, static).
- No candidate breaks P-16.
- Seven medium findings should be fixed before the first candidate tour runs. Five of them concern the decision
  table, the seeds and the evaluation rules, which have to be fixed before any replay result is read. The other two
  concern the launcher.

## 1. Flag-OFF identity (checked)

- `FACT`: the only assignment of `OPTA` is `seq_tour.py:136`. The only code that sets it is `seq_tour_dev.py:89`,
  after it refuses `RUNNER_ENV` (`:79`) and a non-None default (`:81`). A grep of every .py, .sh and .conf file in the
  worktree finds nothing else. The E9 runner imports the main tree's `seq_tour.py`, which has no `OPTA`. The branch
  is never merged.
- `FACT`: with `OPTA` None, each guard does one global load and one `is not None` test:
  - no call, no RNG draw, no step, no exception path;
  - no yield, so no function becomes a generator;
  - no record field (`optA` and `optA_log` are only written inside guards, `:311`, `:1233`).
  - No control logic reads wall time. `time.perf_counter` appears only in `main`, for `wall_s`.
- `FACT` (code objects): the static proof's wording "name resolution unchanged" is slightly too strong, but nothing
  observable changes:
  - `a_receive`'s `k` becomes a cell variable, because the guard in `r1` (`:740`) refers to it;
  - `r1`, `b_receive` and `do_turn` gain free variables (`k`; `roll_B`; `C, arm, cube_from_A, h, hold, pBn, run_phase,
    set_B_pads`);
  - the values and the floating-point arithmetic are the same;
  - the line numbers after line 136 shift, so a `harness_error` traceback text would differ (minor m1).
- So deleting the 20 lines to get the PR2 blob is sufficient for the controller's Python behaviour. It does not
  cover the git-ignored artifacts (minor m12). The dynamic regression in `DECISION_TABLE.md` §1 is still NOT RUN.

## 2. P-16 / physics integrity, per candidate

All hooks (`opta_hooks.py`) write only robot commands:
- the gripper actuators' `d.ctrl[gA|gB]`;
- A's joint targets, through `h.move_A`;
- B's impedance target `arm.p_d` and its controller flag `arm.integ`;
- B's J7 command, through `roll_B`.

`FACT`: no hook writes `qpos`, `qvel`, `xfrc_applied` or a model parameter. None reads the cube pose; this is checked
against `FORBIDDEN` in `test_d57_hooks.py`. None reads the target face, the solver state or the oracle. The scope
decisions (`a4_in_scope`, `b_axis_orthogonal`) use the gripper's FK only, and `op` is only logged. `dev_eval.py` reads
audit cube poses after the run and feeds nothing back.

| Candidate | Assessment |
|---|---|
| A2 | Legitimate. It uses encoder FK (`d.xmat` of the gripper bodies, `d.xaxis` of J7) and commands J7 and A's IK target. |
| A1 | Legitimate. The squaring is by pad contact. The giver's grip is lowered through a position target (`_soften` `:229-238`), not through `actuator_forcerange`, which is consistent with P-168 D-4's letter. It is a runtime alignment step: allowed by D-8 since PR2 exceeded 1°, but it must be pre-registered before any scored use. |
| A4 | Legitimate, for the same reasons as A1. The extra B grasp is real contact manipulation, with no state edit and no target-aware force. Its own core rotation is audited (A4-4). |
| A5 | Legitimate. It changes the planner's allowed set, with no physics involvement. Its edges were chosen from PR2's failing turns, which is a forking-paths issue for any scored use, not a P-16 one. |
| A3p | Legitimate. It changes the planner cost only. Its tours run with A1. |

D51's X4, C5 and C5b are diagnostic state edits. D57 does not use them.

## 3. Medium findings

**M1. The pre-stated A4 sweep cannot be run.**
- `DECISION_TABLE.md:182-183`: "If A4 is first and A1 has not been swept, the same sweep runs with `--candidate A4`."
- But `run_candidate.sh:95` refuses block A1S for any candidate other than A1 or off, and so does
  `seq_tour_dev.py:53-55`.
- The sweep's `--stop-after 2` may also contain no turn at all, which makes A4-0 UNDECIDABLE.
- A4 is "First" in R5, R6, R7, R8 and R13. Choosing its parameters later would be post hoc.
- Fix: pre-state A4's sweep now:
  - its block (allow A4 in A1S, or add a separate block);
  - a stop-after that includes at least one in-scope turn;
  - the selection rule.

**M2. Row S1 contradicts D51's revised reading.**
- D51 says k7's tail was "the inherited cube-in-A offset, not B's roll mismatch. A2 corrects only the roll mismatch,
  so it may not bring k7 under 55.95 mm" (`D51_pr2_rca/OPTION_DESIGNS.md:52`).
- D51's cause-2 fixes are "per-hold band; square the cube before receives; c1-only receives"
  (`README.md:374`). Roll matching is not among them.
- So "rigid" (the mechanism stands) points to A1 `sides=B` first. Choosing A2 first (`DECISION_TABLE.md:139`) is a
  new choice that D51 does not support.
- Fix: make A1 `sides=B` first, or state the reason for overriding D51.

**M3. No priority across turns.**
- Rows for t18 (X4), t4 (C5), t8 (C5b, Q4) and t2 (Q3) can fire together with different "First" candidates. For
  example, R1 picks A1, R4 picks A5 `ym2` and R7 picks A4.
- The priority list (`DECISION_TABLE.md:144-147`) orders checks only within a turn ("X4 over C5 for t18" even
  though C5 is a different turn).
- This leaves the choice of first candidate open after the results are known.
- Fix: pre-state a fixed order now, for example by the number of PR2 excess turns a candidate addresses, with
  ties broken A5 → A4 → A1.

**M4. Launcher concurrency gaps.**
- The `flock` is per `$OUT` (`run_candidate.sh:107,188-189`), so launchers on D1 and on A1S, or on different
  `--stop-after` values, do not exclude each other.
- The process gate (`:156-160`) sees only live processes. The pattern `replay(_pr2)?\.py` misses `replay_pr2_t2.py`
  and `x_t18_variants.py`; the libmujoco check covers them while they run. But in the gap between two jobs it sees
  neither another `run_candidate.sh` nor D51's `after_pilot_queue.sh` / `option_test.sh`, and the D51 replays are
  the expected neighbour.
- Two queues can therefore start MuJoCo jobs at the same time.
- Fix: one machine-wide lock held around every heavy job and shared with `after_pilot_queue.sh`. Also add the
  queue scripts to the pattern.

**M5. D2 is not held out.**
- Seeds 29875-29899 were used to develop the very controller that serves as OFF:
  - D26 README:105 (signal-versus-truth checks of the monitor thresholds on 29878-29880) and :137 (seeds used:
    29878-29888);
  - `seq_tour.py:567` and `:812` (29889, 29899);
  - P-173 and P-180 ("all used");
  - plan draws 529875-529899 were used by P-183.
- `DECISION_TABLE.md:88` "never used to tune" holds only for the candidate.
- `FACT`: no overlap with PR2/R3/reserve 28151-28199, 28100-28150, G4 scored 33000-33999, G5 34700-34739, G6
  52000-52999 or the D55 bench's 29899. No pending allocation of 29875-29898 was found on any branch.
- Fix: state "reused development seeds; not held out" in §2, in §4 "Verdict use", and in any later V-A row that
  cites D2.

**M6. Pairing across different plans.**
- For A5 and A3p, ON runs other plans than OFF.
- Two rules still compare by index: S2 compares `safe_stop` by `op` index (`dev_eval.py:93`), and A1-2 compares
  retries by handoff `k` (`:218-222`).
- These indices do not refer to the same events, so the verdicts are uninterpretable and lean toward spurious FAIL.
- Fix: unpaired forms for plan-changing candidates: no SAFE_STOP at all, no A2/I1 retry at all, or matching by
  edge.

**M7. No code-version pin per job.**
- `.ok` records only the command (`run_candidate.sh:240-242`), and `identity.ok` is reused on every resume.
- The OFF baselines are shared across candidates and days.
- An edit to `opta_hooks.py`, `a2_match.py`, `dev_eval.py` or `seq_tour.py` between jobs would mix versions without
  any sign. Git does not work in WSL for this Windows-created worktree (`FACT`).
- Fix: record `sha1sum` of these files in every `.ok` and refuse to resume on a mismatch.

## 4. Minor findings

- **m1** Guard insertions change line numbers, so `harness_error` traceback text differs. Add "no `harness_error`"
  to the dynamic acceptance rule, and fix the "name resolution unchanged" wording (§1 above).
- **m2** The E9 refusal in `seq_tour_dev.py:56-59` and `dev_compile.py:124` checks the worktree's E9 folder, not the
  main tree's `pilot_r2`. `dev_compile` checks only parents, so `--keep` equal to E9 would pass. The launcher is safe
  because `OUT` is fixed; direct invocation is not.
- **m3** The `pilot_r2` check (`run_candidate.sh:239`) silently does nothing if `PR2DIR` is missing. Check that it
  exists at start.
- **m4** The process and libmujoco gate covers the whole machine, not "this project": it blocks on unrelated MuJoCo
  jobs, and one was running during this review. Windows-side processes and the host's memory are not seen. This is
  conservative, but the documentation should say so.
- **m5** The time estimate "`--n 4` gives about 10-12 h" (`DECISION_TABLE.md:195`) counts ON only. A first candidate
  needs OFF as well: about 20-25 h.
- **m6** The A1 and A4 push leaves the cube displaced by about `excess_mm` along B's pad normal, and the in-grip
  estimate is not updated. For A4 this happens before B's turn grasp. Log the displacement, or re-centre.
- **m7** `_soften` and `_restore` ramp over a fixed 0.2 s. The ctrl starts at 0.85 rad, about 0.51 rad past contact,
  and the force stays saturated until the last ~9 %. So the grip drops from 50 N to `f_hold` in about 19 ms, about
  5 times faster than a `CLOSE_RATE` close. Restoring is equally fast. The realized pad force is neither logged nor
  checked against `f_hold`: dF/dθ is about 1 N/mrad, so 1 mrad of encoder or contact change moves the hold by
  about 1 N.
- **m8** The table has no row for: Q3 "mixed", Q4 UNDECIDABLE, other P1b outcomes, and the flagged X4 E3 band
  0.3-0.5°. State "no row → no candidate from that check".
- **m9** `dev_compile.py:145` calls `_one_inner` directly, so one exception kills the whole compile job without a
  record. `compile_batch._one` records it instead.
- **m10** The A1 sweep runs `seq_tour --stop-after 2`. OPTION_DESIGNS §1.2 A1 (b) described a single
  `--start extended` handoff. State the deviation.
- **m11** The sweep tunes `sides=B` only, while R1 and S3 run `sides=AB`. The A-side push (through A's IK) is first
  exercised on D1.
- **m12** The identity checks cover .py blobs only. The linked robot model, the calibration JSON and the magnet
  table are not hashed against the PR2 manifest. REF and NEW link the same files, so the dynamic regression cannot
  see drift in these artifacts either. Reuse D41's `artifact_check`.
- **m13** (`INFERENCE`) A1's force basis considers torsional pad friction only. In a parallel receive, B's pad normal
  is along A's pad normal, so the push acts against A's opposite pad and A's stiff arm, not against friction. Say
  which receive geometry the sweep covers.

## 5. What is right

- The insertion discipline is tight: whole-line guards, no `else`, an AST check and a blob check, all tested.
- Required parameters have no defaults, and there is a drop-floor check.
- The fault, seed, runner-environment and E9 refusals are in place.
- The pre-stated rules are coded in `dev_eval.py` and match `DECISION_TABLE.md` §4.
- A FAIL or VOID result is kept.
- The memory watchdog and resumable records work. The tests use fakes only.
