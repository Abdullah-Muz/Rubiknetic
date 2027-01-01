# Phase 4 (G4) pre-registration: multi-move bimanual autonomy on random six-move sequences

**Status: IN FORCE since the freeze commit, which is the commit that brings row P-312; the end of §0 item 12 corrects what that item says about when the scored tours became known**
- **2027-01-01, revision 3:** the change note below. Since revision 2a the text carries P-186 to P-310, as far as they concern G4. The round of record is **practice round 4 (PR4)**, P-287 to P-289; every number of "the pilot of record" comes from its report (`experiments/D36_pilot_report/results/pr4_pilot_final.json`). Rounds 1 to 3 (D10, PR2, PR3) are reported beside it (§0 items 16 to 18). "PF" is branch `g4-prereview-fixes` at `27a0f2d`; it is on `main`. O-1 to O-9 are the items of `docs/G4_FREEZE_OPEN_ITEMS_2026-12-18.md` (§9.2), "DISCREPANCIES D-1" to "D-12" those of `experiments/E9_scored_g4/DISCREPANCY_RESOLUTION_2026-12-18.md`.
- **2026-12-10, revision 2a (mechanical; no decision changed):** see the change note below. No criterion,
  threshold, seed, sample size or decided item changed; every §9.2 question and every TBD constant of `criteria.py`
  stayed open.
- **2026-12-10 (later), status note; no criterion or decision changed:** the P-185 (1) patch is merged to main
  (`de6b231`; branch commits `c8f1eaa` and `ecdc647`, the latter adding the audit-only field `phase_end_core_pose`);
  `criteria.py`'s P-185 field reading and TF5 last-contact latency are committed (`ff6148d`); the D8 pose script
  `E9_scored_g4/handoff_pose.py` exists (`ef7d350`); `indep_check.py` at the P-184 code PASSED (`ec99c3d`);
  `analyze_faults.py` S5 expects UNKNOWN for "A2/I1 failed (A separated)" (`90abc34`, P-184 (a)); the D10 trial list
  is committed (`734e6ad`). Superseded in the body by revision 3.
- **2026-12-10: revision 2, see the change note below.** The body carried the decisions P-183 (D1-D11), P-184 and
  P-185.
- 2026-12-08: §9's D1-D11 answered by the user (P-183). All as recommended in §9, except D1: (b), exclude edge 5,
  after the offline investigation in `experiments/D28_g4_planner/EDGE5_CORE_ROTATION_NOTE.md` (`8f16997`).
- Written 2026-12-08 as P-178 step (5) (`4b2d156`). Documents only: no simulation was run for this draft or its
  revisions, and no seed is approved by it.
- Nothing here is scored. `PROPOSAL` in a heading marks who wrote the section; what is decided carries its row, and with the freeze the whole text holds.
- Gate: `docs/VALIDATION_PLAN.md` G4 (lines 74-82). **Pass line:** "independent multi-move autonomous demonstrations
  with reproducible state traces." RL is not part of this gate (P-168 R-3; `experiments/PHASE_4_G4_RL_PLAN_PROPOSAL.md`).
- **Labels:** `FACT` (from a record, code or approved decision; source path given), `INFERENCE`, `ASSUMPTION`,
  `PROPOSAL`. No number below is a validated result.

**Change note, revision 3 (2027-01-01).** What changed against revision 2a (`e3f58f0`):
1. Status text brought up to date: P-185 (1) merged (`de6b231`) and verified (`460cec1`); P-184 `indep_check.py`
   PASS (`ec99c3d`); `analyze_faults.py` S5 for branch (ii) (`90abc34`); runner memory messages (`ff1a267`); D10
   trial list (`734e6ad`); the D10 pilot (restarted at `e3fa63b`; results `e522e44`), a negative pre-freeze result,
   2 of 6 tours passed (P-193; §0.16); the carry and memory fixes and the A7d change C2c that followed it (P-194,
   P-195, P-197, P-198; merged into `main` in `6b520cf`; §0.17, §10 item 3); the
   rounds 2 (failed, P-207), 3 (passed under an exception, P-223) and 4, the round of record: 10 of 10 tours passed, no exception (P-287), results committed in `a731b61d`.
2. Verdict driver `verdict.py` and reproducibility re-run `selfcheck.py` (`19579f0`) described in §7.4 and §7.6;
   scored-list rules `scored_list.py` and the registered list `scored_trials.json` (§3.4); low-memory wait (§7.3).
3. Disclosures §0.10-§0.15 (post-hoc D31/D32 analyses; carry values chosen after seeing data; pilot results seen
   before the freeze; tier-1 answers recorded after an abandoned first start, tier-2 answers and P-188/P-189 recorded
   while the pilot ran; rank 8 excluded by a carry stand gate decided before any pilot record; planned-fault tours on used seeds, flown after the freeze); P-190 and P-191 recorded before the first pilot record (§0.13).
4. The decisions P-186 to P-310 stand where they belong; §9.1 lists them, with the table of what they change. §9.2: nothing is left open but what the freeze itself fills in.
5. Pre-review findings (`docs/G4_PREREVIEW_2026-12-11.md`) answered in §2, §3.3, §3.4, §5.1, §5.3, §5.5, §5.6, §6,
   §7.3, §7.5-§7.7, §8, §10 item 11 (addendum R3-52 to R3-79).
6. §10 and §11 updated; new gaps §11 items 19-36; limitations §12 items 10-16 (revision 2a's "TF2-TF5 tours are not
   judged under §5.3" is withdrawn by P-188 D-2 a; item 15 is the history of the four practice rounds).
7. D10 pilot recorded as a negative pre-freeze result and its root causes (D40) disclosed (§0.16); pilot seeds and
   RCA seeds become development data, fresh range for the pilot of record (§3.4); zero-diff base moved (§10 item 5).
8. Changes after D10 (P-194 to P-198): memory fixes F1/F2 (§7.3); carry fixes P1 (compiler continuity), P2 (start
   guard, carry speed caps), P4 (carry-loss rule, "A empty") with their stop labels (§2, §3.3, §8); D42 fields
   required in scored records, failure category OTHER (§5.1, §7.1, Appendix A; reason rule amended by P-202 (2));
   A7d detector C2c (§4.1, §5.5, §8);
   all chosen after seeing the D10 records and disclosed as such (§0.17, §12 item 16).
9. After round 2: one-layer grips only (P-211; §0 item 18, §3.2). After round 3: aiming and a more patient drop check, and a fourth round (P-277 to P-289; §0 item 19, §8, §12 item 19).
10. Plans that touch or are out of reach are replaced; every gap is measured (P-278, P-299, P-300; §3.3). Planned-fault tours after the freeze (P-290; §0 item 15). Interruptions, long runs, two judges (P-300; §5.6, §6, §7.3).

**Change note, revision 2a (2026-12-10; mechanical; no decision changed).** Resolves mechanical items of
`E9_scored_g4/FREEZE_READINESS_PROPOSAL.md` §9 (contradictions 3, 4, 5, 6, 8, 10, 11, 13; 9 documented only):
1. §7.1 record schema names `phase_end_core_pose` (P-185, `ecdc647`), the field D8's rotation needs (contradiction 13).
2. D8 computation (§5.3, §10 item 3, §11 item 5; contradictions 3, 4): `criteria.py` computes the per-handoff pose
   change from `phase_end_core_pose` with its own geometry (no import of `handoff_pose.py`); a test checks that the two
   implementations agree on the P-185 regression record 29899 c1. `JUDGE_HANDOFF_POSE` stays TBD (D8's condition "checked
   on all recorded clean tours before the freeze" is not yet met; the user decides).
3. Handoffs the pose criterion applies to in a TF1 tour: every handoff except the faulted one, in both scripts
   (contradiction 5; reading of §5.5 S6, stated in §5.3). `handoff_pose.py` reads the runner's file names (contradiction 6).
4. Frozen-path coverage: a static scan test of every module the scored path may load; `run.py` `FROZEN_PATHS` extended
   (still PROVISIONAL; §2, §10 item 3; contradiction 8).
5. "Uncommitted at the time of writing" statements corrected to the commits (contradiction 10); `criteria.py`'s TBD text
   points to §9.2 Q6 (contradiction 11). §7.6 notes the file-name mismatch between `cmp_prefix.py` and the runner
   (contradiction 9; no code changed).

**Change note, revision 2 (2026-12-10).** What changed against `1e452bf`:
1. P-183 D1-D11 folded into the body: §3.1 (edges 5 and 6 excluded), §3.2 (D9), §3.3 (D6: 5 %), §3.4 (D3 block,
   D10 seeds), §4 (D2 N = 20, D7), §5.1 and §7.2 (D5: a void start fails the trial), §5.3 (D4, D8), §6 (D2), §7.3
   (D11). §9.1 marks D1-D11 as decided.
2. P-184 folded in: edge 6 excluded (§3.1); online rules (a) and (b) in §2 and §8; TF5's expected decision restated
   to include the A7d watch and the "A2/I1 failed (A separated)" UNKNOWN stop (§4.1; §10 item 9).
3. P-185 folded in: seq_tour record/runner interface before the D10 pilot; pilot through the E9 runner as the
   kill-and-resume smoke run and the peak-RSS measurement (§7.1, §10); TF5 latency judged from the last-contact time,
   with the disclosure that the definition was chosen after seeing 28134/28143/28144 (§0.8, §5.5); §7.3's "no other
   WSL jobs" replaced (the user declined to pause the other project).
4. Gaps reported by the code agents, each checked against the code on 2026-12-10, added to §11 (items 12-18) and,
   where a choice is needed, to §9.2 as open questions with a recommendation.
5. §0, §1, §7.5, §7.7, §10 and §11 updated to the current state (commit references from `git log`).
6. §5.1, §5.2, §5.4 and §7.1 name the P-185 (1) record fields (`c8f1eaa`, branch `p185-seqtour`) that `criteria.py`
   now judges: t0 state solved, per-turn observed state, final observed state, numerical failures.

## 0. Disclosure (read first)
1. **Everything below was designed after unscored development on the same simulator** (`FACT`): the D26 handoff
   pilot and tours (P-169 to P-177; `experiments/D26_handoff_pilot/README.md`), the D28 planner feasibility, coverage,
   compiler and 3c tours (P-178 to P-180; `experiments/D28_g4_planner/README.md`), the step-4 executor, fault
   development and fault pilot (P-181, P-182, P-184), four practice rounds (D10, PR2, PR3, PR4; items 2 and 16 to 19), the aiming tests (P-256, P-271) and the deliberate drops of D45 (P-294). Only
   the scored block of §3.4 would be independent of the design.
2. **The evidence for random planner sequences:** at first two full tours (`FACT`, D28 README "3c result";
   `results/c3/analyze_c3.json`): 28128 (c1, `U' D R2 B' R2 B2`) and 28129 (straddle, `U R' B' D2 U F`), each 10/10
   handoffs, 6/6 turns passing the oracle and G2's per-move checks, final state as expected, no safe stop, 0
   unsupported steps, no judged contact, 134-135 min wall. The fixed D22 tour adds 4 fresh pilot tours (28124-28127,
   `D26_handoff_pilot/README.md` step-3 pilot) and development tours on used reserve seeds (turn_dev3, turn_dev4). The
   fault pilot (28135-28144) ran random plans only up to the fault or to `stop_after`. The D10 pre-freeze pilot
   (28145-28150, P-183 D10; 6 tours, P-186 (1)) ran through `run.py` smoke mode at `e3fa63b` (starts k=1
   2026-12-12T04:50:25Z at `e3fa63b`, k=2 07:28:51Z at head `44f2bd0`, same run code) and **failed** (`FACT`, P-193;
   `experiments/D36_pilot_report/results/d10_pilot_final.md`, records `e522e44`): run state COMPLETE (closed under
   P-188 O-2), UNSCORED smoke verdict NOT PASSED, **2 of 6 tours passed** (s28145, s28146); four safe stops: three A7d
   "drop suspected" at A→B handoffs (s28147 k13, s28148 k7, s28150 k5) and one cube loss in a carry (s28149 carry 3,
   then "A2/I1 failed"). Its root causes are in §0.16.
   **Round 2 (PR2):** seeds 28151-28160, both grips by seed parity, run code `2276c24`: **failed, 7 of 10** (P-207; item 18). **Round 3 (PR3):** seeds 28163-28172, one-layer grips only, run code `49cac47f`: **passed, 10 of 10, under the exception V8** for one restart by hand (P-222 to P-224; item 18).
   **Round 4 (PR4), the pre-freeze pilot of record** (P-288): seeds 28173-28182, one-layer grips only, with aiming and the more patient drop check on in every tour, run code `15f7ade0`: **passed, 10 of 10, no exception** (P-287). Run state COMPLETE, 10 of 10 records, every planned operation completed, `verdict.py --mode smoke` PASS (never a G4 verdict), both judges agree on all ten; starts 2026-12-28T09:07:44Z and, after the planned stop behind the first record, 11:09:43Z; results `a731b61d`. Ten of ten still fits a failure rate of up to 31 % per tour (exact, two-sided 95 %). It ran at the controller code of the freeze; its launch commit is the zero-diff base (§10 item 5). All four rounds are development data: none is part of a scored block, and all are reported (P-193 (e), P-209).
3. **Scored tours will mostly be longer and less tested than the run tours** (`FACT`, planner only): with the allowed
   set of §3.1 (rank 8 excluded by the carry stand gate, P-188 G-1 c) the scored draws 533000-533999 need 17.26
   handoffs and 5.22 reorients per sequence on average (max 24 and 9; D35 `7528df2` §4 (a), planner only), against
   14.57 and 5.87 (max 18 and 10; `D28_g4_planner/results/coverage_x56_533000.json`) with rank 8 kept; both 3c tours
   had 10 handoffs. `INFERENCE`: untested arm postures are the largest known source of risk for a scored failure.
4. **Thinnest judged margin seen so far was removed by exclusion, not by a fix** (`FACT`, `results/c3/analyze_c3.json`):
   edge 5's core rotation in arm A's grip was 1.973° and 1.975° against G2's 2.0° (`CORE_ROT_MOVE_DEG`). Edge 5 is
   excluded (P-183 D1); its mechanism was not determined (`EDGE5_CORE_ROTATION_NOTE.md`). Edge 6 is excluded for arm-
   stand contact in 4 of 6 runs (P-184 (1)). Both are disclosed with any result.
5. **Step 4 is finished and its fixes are verified** (`FACT`): fault pilot 28135-28144, checker 8 PASS / 2 FAIL
   (`1a78321`): 28136 failed S6 on edge 6's stand contact, 28143 failed S1 because A7d read "ok" while the dropped cube
   rested on B's open fingertip. P-184 changed the TF5 handling (`e521af9`, `9fa5483`); the 28143, 28134 and 28144
   reruns pass (`49c989a`, `0e77962`), the clean-path regression is bitwise prefix-equal (`874558e`) and
   `indep_check.py` at the P-184 code passes (poisoned d.ctrl hash equal to clean on 193,262 steps, 7/7 decisions;
   `ec99c3d`). After the P-185 (1) merge (`de6b231`) the same checks pass again (`460cec1`, §7.7).
6. **`ASSUMPTION`s carried from G2** (`PHASE_2_G2_PREREGISTRATION.md` §0.6) all apply: M7 clearance and magnet law,
   pad friction and compliance, the F/T sensor model and noise, Menagerie joint parameters, collision geometry only at
   the fingertip boxes. Added for G4: the F/T force noise of 0.1 N per sample assumed by HD §3 and the A7d basis
   (`STEP4_FAULT_BLOCK_PROPOSAL.md` §7). Added for G4 (`ASSUMPTION`): the controller reads robot link poses without
   noise (`d.xpos`/`d.xmat`, exact FK of noise-free encoders; `seq_tour.py:282-285, 614-616`).
7. **Simulation only.** Nothing here establishes sim-to-real transfer.
8. **TF5's judged latency reference was chosen after seeing data** (`FACT`, P-185 (2)): HD's 0.2 s is judged from the
   last-contact time, chosen after seeing TF5 records 28134, 28143 and 28144. Measured from the audit's first
   unsupported step, their latencies are 0.98, 2.58 and 0.204 s (all above 0.2 s); from last contact they are -1.745,
   +0.04 and -0.05 s (all within). The first-unsupported latency is reported with every TF5 record. This follows
   `docs/VALIDATION_PLAN.md` L12 (tolerances registered before the final test set is evaluated): the reference was
   chosen on fault development and pilot records only (28134, 28143, 28144); no scored record exists; the 0.2 s limit
   itself is unchanged. It is still a post-hoc choice on development data and is disclosed as such. The same holds for
   its one exception (P-295, §5.5: the cube still touches a finger at the end of the recording), made after D45 trial A11
   (P-294, unscored).
9. **Another project's WSL jobs run on the same laptop during the run** (`FACT`, P-185 (3)): the user declined to
   pause them. Load and memory are recorded per record (§7.3).
10. **Post-hoc analyses of development records after revision 2** (`FACT`): D31 (`04a9baf`, the P-168 R-3 RL ledger)
    and D32 (`9f8bd1a`, carry displacement) read only committed development, fault and verification records. Neither
    reads a scored record, and none exists. D31 found that over every carry the core moves 1.00-1.83 mm in arm A's
    gripper frame (22 of 23 rate carries > 1.0 mm). It also found that the D28 README's "0.32 mm over 56 clean turns"
    included two guard-stopped `turn_dev1` turns; the clean figure is 0.262 mm over 50 turns (corrected in
    `460cec1`). D32 showed that the displacement accrues only while A moves, persists until A releases, accumulates
    over consecutive carries (2.71 mm over two carries in 28128), points along +z of A's approach axis in 68/68
    carries, and moves against gravity in 67/68. So gravity on compliant pads is not the driver. The driver is not
    identified.
11. **Carry values chosen after seeing data** (`FACT`, P-187 N-R3-2 A): the carry displacement is reported only
    (§5.3). Its 0.10 mm post-carry static-drift RCA trigger was chosen after seeing the D32 records (observed
    0.001-0.043 mm in 40 clean carries). It is not a pass/fail criterion. Option B (a judged limit fitted to the
    observed maxima) was rejected (P-187).
12. **The results of all four practice rounds were seen before the freeze** (`FACT`). Controllers, thresholds and criteria were changed as follows after the first D10 record (2026-12-12T07:28:38Z), with the user's approval:
    - **Robot:** carry repairs, a guard at the start of a carry and the memory repair (P-194, P-195, after D10: 2 of 6 passed); a second look of the drop check (P-198, after D10); arm A aims, and the drop check is more patient (P-277, P-281, P-284, P-288, after round 3 had passed; made to lower the very twist that is judged).
    - **Scope:** one-layer grips only (P-211, after round 2: 7 of 10, all three failures with the other grip).
    - **Criteria:** a planned early release (TF5) counts as stopped in time while the cube still touches a finger at the end of a whole recording (P-295, P-296, after D45 trial A11 had shown a tour that would fail); a program error in a fault tour fails it, a release whose parting was never seen fails it, and both judges must agree (P-300, before any scored plan existed).
    - **Limits of the judged quantities:** none was changed.
    - **Plans:** a drawn tour that touches (P-278) or in which arm A cannot reach a turned place (P-300) is replaced; decided before any scored plan existed.
    - **Rounds:** two were allowed at most (P-193), then three (P-209), then a fourth (P-277).
    - **Run:** fixed rules for interruptions; after 120 hours the run goes on (P-300).

    **What makes a pass more likely** (1 to 9 approved by the user, the first six after results had been seen; 10 follows from his rule 6; 11 is recorded, he was not asked):
    1. one-layer grips only (P-211): after round 2 had failed with the other grip;
    2. arm A aims (P-277): after round 3, on the very quantity that is judged;
    3. the more patient drop check (P-277): after round 3;
    4. the exception for a planned early release, TF5 (P-295): after D45 trial A11 had shown a tour that would fail;
    5. the second look of the drop check (P-198): after three false stops in D10. Before it, the first window without load stopped the tour;
    6. the repairs of the carry and of the compiler (P-194, P-195): after a lost cube in D10;
    7. a drawn tour that touches is replaced by the next draw (P-278); flown as it is, it would very likely fail;
    8. a drawn tour in which arm A cannot reach a turned place is replaced, too (P-300, rule 1); it could not have passed;
    9. after 120 hours of computing the run goes on (P-300, rule 6); stopped there, it would be NOT PASSED;
    10. after a power cut in the middle of a line of its own logs the run can go on (P-300, rule 6); before, it would have ended there;
    11. in a planned-fault tour with a failed turn (TF3, TF4) the second judge now also accepts a turn that came out as asked but outside the limits (P-297, `2a50f194`); before, it failed such a tour. The first judge always accepted it; since both must pass a tour (rule 4), it counts.
    Older, decided before D10 had flown: edges 5, 6 and the rank-8 carry are left out (P-183 D1, P-184, P-188 G-1 c); a successful second try at a handoff does not fail a clean tour (P-183 D4 (a)); TF5's 0.2 s count from the last contact (P-185 (2)) and its second way to stop is accepted (P-187 #10 a). More practice rounds than planned were flown (two were allowed, then three, then four): that does not change the scored run's rules, but it gave more tries to find a robot that passes.

    **What makes a pass harder:**
    1. one crash of our own program ends the run as NOT PASSED, also in a repeat after 30 good tours, and so does a second interruption without a shown cause (P-300, rule 6); the verdict program finds it in the logs by itself; before, both were resumed;
    2. every tour lost in flight is flown once more after the run and must be identical (rule 6), and without that there is no PASS; before, only two tours were;
    3. a release in which arm A's fingers were never seen to part fails its tour (rule 3); before, one judge passed it;
    4. both judges must pass the run and agree on every tour (rule 4); before, one judge decided;
    5. a failed planned-fault tour after the freeze keeps the scored run from starting (rule 5);
    6. a clean tour also fails by the guards added after D10: start guard, carry loss, empty hand (P-195, P-197); a record that does not name aiming and the more patient drop check with their registered values fails (P-277);
    7. the first scored start is refused unless versions, robot model and tables are those of PR4 (`run.py`; new, no row of its own).
    **Two more changes do not make this run harder to pass; they only take away a second try,** because the run was no pass before either: a program error in a planned-fault tour makes it NOT PASSED instead of INVALID (rule 2), and a run that stops with tours missing is NOT PASSED instead of INCOMPLETE (P-192 NR1 a, P-202 (2) F2).

    **P-303 (2026-12-30, before any scored plan existed):** the user read the page with these words and said yes to it and to four more points. (1) The words, both lists above included; point 11 of the first list, on which he had not been asked before, was named to him. With them: a window closed by hand twice ends the test as not passed; at most one of the 30 tours may be replaced; neither judge may be repaired during this test; a repeat that is not identical makes the test invalid; a failed planned-fault tour is not flown again, and if one has no clear result he is asked before the scored test starts. (2) Two limits of the maker are not kept, and every report of a result states both numbers (§5.7). (3) At most six starts, although he had read "always resumed". (4) Too much memory counts as a crash only if our program is above 1.5 GB when it is ended. (5) `run.py` and `selfcheck.py` may change after round 4 (`E1R4`, `Y9`, `Y11`), as an exception to P-210 (2). He was told that today's robot fails tour 887114 (§12 item 19). **Not approved by it:** the scored plans, the freeze, the planned-fault tours, the scored run.

    **P-306, P-307 (2026-12-31): the 30 scored plans exist, and since then the scored tours are known.** The user had approved making them. Whatever is changed after that is said here. The gaps were measured a second time and the list made again, with equal values (P-310, §3.3 (2)). In this text: the numbers of the plans (§3.3, §3.4, §6, §10 item 4, §12 items 22 and 29) and two new limitations (§12 items 33 and 34). The patches of the freeze commit were written before the plans and have not been changed since (`patches/r4/SHA256SUMS`); they are applied after them. No rule, limit, criterion, seed, plan or robot program was changed because of what the plans show.

   
    P-188 (G-1, G-4, D-1..D-6, R3-79, X-1..X-3, T-split, F-order, O-2, the MEM rule), P-189 (`min_free_disk_gb`), P-190
    (freeze test scope) and P-191 (scope of D-2 a) were recorded while the pilot ran and before it had written any
    record (§0.13, §0.14), so none of their choices followed a pilot result; the scored `min_free_mem_gb` value is read
    mechanically from the pilot (P-188 MEM a, §7.3), not chosen. Choices made after pilot results were seen, row by row: after D10 P-193 to P-206 (P-199 to P-202 before any result of PR2 had been read, P-203 and P-204 after a look at 6 of its 10 records); after PR2 P-207 to P-212, P-214 and P-217; during PR3, before any of its results had been seen, P-222; after PR3 P-223, P-224, P-227, P-228, P-277, P-278, P-281 to P-284 and P-286; after PR4 P-287 to P-290, P-292, P-293, P-297 to P-300 and P-303; after D45 P-294 to P-296.
    **Decided (self-review 2026-12-18 F1, P-202 (2)):** the list above is keyed on rows of the log, so a commit that changes scoring, verdict, runner or list code without a row of its own would not appear. This text therefore also lists every commit from round 2's launch commit (`2276c24`) to the freeze commit that touches a frozen path, with the row it carries out and whether it can raise the chance to pass (made by `experiments/E9_scored_g4/patches/r4/frozen_commits.py`; the judgements are the author's, `INFERENCE`):

| Commit | Day | What | Row | Can it raise the chance to pass? |
|---|---|---|---|---|
| `c5edce06` | 2026-12-18 | G4 freeze prep: rev3 discrepancies D-4, D-6, D-7 in non-controller code | P-192, discrepancies D-4, D-6, D-7 | no: a stop can be stated, which makes a NOT PASSED final; comments |
| `11eb92d8` | 2026-12-18 | G4 rev3 candidate: P-199 folded in, discrepancies D-1..D-12 classified and resolved where  | P-199 | no: comments in criteria.py; the candidate text |
| `24a4f3b0` | 2026-12-19 | verify_g4: records-only, independent re-judge of G4 tour records (no simulation) | P-300 | no: the second judge itself, written apart from the first |
| `bb87c1f4` | 2026-12-19 | verify_g4: fix review findings F1-F3 and the pre-freeze comparison with criteria.py (tests | P-300 | no: second judge, after its first review |
| `1c72db67` | 2026-12-20 | P-212 (3): apply B01 v2 (c1-only scoring; sha256 db30462e...) with the two kit excludes; f | P-211, P-212 (3) | YES: one-layer grips only, chosen after round 2 had failed with the other grip |
| `27e612e1` | 2026-12-25 | D64: gap check and plan list for the compiled G4 plans (P-239), tests; development plans n | P-239, P-278 | no: checks of the plans, before any scored plan exists |
| `c2bb7cd9` | 2026-12-25 | D64: gap check also measures B's open hand rolling back; linked folders and late files are | P-239, P-278 | no: checks of the plans, before any scored plan exists |
| `29da60e6` | 2026-12-25 | D64: README, plan list of the 28 development plans, proposed text corrections; gap measure | P-239, P-278 | no: checks of the plans, before any scored plan exists |
| `162dc169` | 2026-12-26 | D64: checksums also cover planner files taken from Python's store (gap found with a spoile | P-239, P-278 | no: checks of the plans, before any scored plan exists |
| `f6f64606` | 2026-12-26 | D64: independent reading worked in: warning about B's open hand withdrawn (fingertip force | P-239, P-278 | no: checks of the plans, before any scored plan exists |
| `e5d68dc2` | 2026-12-26 | D64: second version of the rule for touching plans, plans measured before a trial list exi | P-239, P-278 | no: checks of the plans, before any scored plan exists |
| `87774f15` | 2026-12-26 | D64: rule point 7 (after a stop), question in the reader's words, confirm says when the ch | P-239, P-278 | no: checks of the plans, before any scored plan exists |
| `3446904e` | 2026-12-27 | D67: practice round 4, robot program and judges on this branch only (aiming, way 4, log of | P-277, P-281, P-288 | YES: aiming and the more patient drop check: made to pass more often |
| `f984f1c4` | 2026-12-27 | D67: practice round 4, the kit (own clone, start rule without judgement, proof run A, plan | P-239, P-278 | no: checks of the plans, before any scored plan exists |
| `1f773d88` | 2026-12-27 | D67: judges take the round's name from the trial list, refuse a missing release entry and  | P-277 | no: both judges stricter |
| `4a097dc2` | 2026-12-30 | P-295: TF5, a stop counts as in time when the cube still touches a finger at the end of a  | P-295, P-296 | YES: a planned-fault tour passes that would have failed; decided after such a trial was seen |
| `9b85bcfd` | 2026-12-30 | D64: the gap check measures arm A's turned targets (P-277) and the paths after them, with  | P-277, P-278 | no: gap check at the turned targets |
| `2a50f194` | 2026-12-30 | Second judge follows the registered text: program error and void start fail the tour, not  | P-297, P-300, P-303 (1) | YES: second judge: a failed turn of TF3 or TF4 that came out as asked but outside the limits is accepted now, as by the first judge; before, the tour failed. Its other changes are stricter: a program error and a void start fail the tour, a missed detection fails S1 |
| `cc6dd7b2` | 2026-12-30 | Second judge, after its reader: a missing turn error or drift shows no failed turn; arrays | P-297, P-300 | no: second judge, after its reader |
| `4c1a068f` | 2026-12-30 | D64: after an aimed receive the cube and arm B's target stand beside the plan, as the robo | P-277, P-278 | no: cube and arm B where the robot puts them |
| `d1004d94` | 2026-12-30 | D64: infinity refused too; round 4's ten plans measured with cube and arm B where the robo | P-278 | no: infinite values refused |
| `f7d91315` | 2026-12-30 | G4 freeze preparation, step 3: plans that touch or are out of reach are replaced, with arm | P-278, P-299, P-300, rule 1 | YES: A1R4 to A4 and Y2: a drawn tour that touches, or has a target out of reach, is replaced by the next draw; flown as it is, it would very likely fail or could not pass |
| `099d17db` | 2026-12-31 | G4: scored list and gaps of its plans (before the freeze) | P-306, P-307 | no: the scored list and the gaps of its plans, as the rules give them: 30 first draws, none replaced |
| `b0f283ff` | 2026-12-31 | G4: gap result made with Windows line ends set aside, its list taken back until the gaps a | P-310 | no: that gap result set aside (it named three files with Windows line ends) and its list taken back |
| `7a1307bc` | 2026-12-31 | G4: gaps of the 30 scored plans measured again with Linux line ends, every value equal; sc | P-310 | no: all gaps measured again: every value equal; the list made again, only the checksum of the gap result differs |
| the freeze commit | | FC4A, RW4A | P-300, rule 6 | YES: after 120 hours the run goes on; stopped there, it would be NOT PASSED |
| the freeze commit | | RW7 | P-300, rule 6 | both ways: an interruption from outside is always resumed; a crash of our own, or a second one without a shown cause, ends the run |
| the freeze commit | | 01R, 02 | P-202 (2) | no: a stopped run without a failure becomes NOT PASSED instead of INCOMPLETE; further checks |
| the freeze commit | | 04R4, 05R4, 06R4, 09R4, S1R4 | P-202, P-204, P-206 | no: names of causes only |
| the freeze commit | | 03R, 07, 08, SC1_01, SC1_02, FC1, B1 to B5, C1R4 | P-202, P-212, P-217, P-278 | no: tools, tests, one more check of the grip |
| the freeze commit | | E1R4 | P-303 (5) | no: can only refuse a start |
| the freeze commit | | Y3a, Y3b, Y3d, Y6 | P-300, rules 2, 3, 4 and 6 | no: Y3a: NOT PASSED in place of INVALID; Y3b and Y6 can only fail a tour or the run; Y3d freezes the second judge |
| the freeze commit | | Y7 | P-300, rule 6 | no: a crash of our own or a second unexplained stop is NOT PASSED by the program, too; a lost tour without a repeat is no PASS |
| the freeze commit | | Y9 | P-300, rule 6; P-303 (5) | YES: after a power cut in the middle of a line the run can be resumed; until then it would have ended there |
| the freeze commit | | Y10 | P-300, rule 6 | no: words of the line at 120 hours |
| the freeze commit | | Y11 | P-300, rule 6; P-303 (5) | YES: after a power cut while a re-run is logged the re-runs can go on; before, the run would have read INVALID. Pinned threads and the refusal of python -O can only refuse |

    Made by `frozen_commits.py` up to `52df3ff8`, the last commit before the patches of the freeze; exit 0. What the freeze commit itself brings are the rows at the end; two patches named there came in earlier: SC1_01 with `4b460597` (2026-12-30), B2 (B2R4) with `c017fcf7` (2026-12-31). **Correction to the paragraph on P-306 and P-307 above, found on 2027-01-01 when the hits of the seed search were read by hand:** the scored tours were not known only since 2026-12-31. On 2026-12-24 three studies (`experiments/D61_g6_long_plans`, commits `8bd29c74`, `515c8236`, `7af21f45`, not on `main`) planned the first draws of all 30 scored seeds offline, without simulation, and counted in them: 32 half and 88 quarter turns in the 20 clean tours, which tours have a turn close to the limit of arm B's last joint, and how often its way back is faster than the maker allows. All this was before the fourth round, aiming and the more patient drop check (P-277), the gap rule (P-278) and the rules of P-300 and P-303 were decided; where this text says "before any scored plan existed", it means the compiled plans. **The count of half turns was used in the work that led to aiming** (`FACT`): the chance of a turn above 2.0 degrees in the scored run was reckoned with it, for the robot of round 3 (P-227), for a straight cube (P-233, P-238) and for aiming (`DESIGN_AIM_V2.md`, `e64d63f1`, the page named with the user's yes to the first aiming step, P-243; `af02e2ed`). The borders of the straight-cube test were set by that chance, too. The 1.6 half turns per tour in the program behind `RCA_G4.md` (`experiments/D66_deep_rca/risk.py`, `09197599`) are the same count, and the "about 3 in 4" of §6 rests on it; the 16 and 38.4 half turns of its second reader (`67825e1b`), and with them the "about 8 of 10" of P-281 and the 0.68, the 38.4 and the "some 38" of §6 and §12 item 19, fit that rate (`INFERENCE`: no program for them was found). So the "some 38" were no forecast made without knowledge of the scored tours. Most of these chances were told to the user (P-233, P-238, P-242, P-281); no row of the log says that the user was told the scored draws had been counted for them, until 2027-01-01 (P-312). The angles themselves come from D10 and PR2, the aiming rule holds for every half turn after a receive, and no rule names a scored tour (`FACT`). Whether aiming would have been added without the count cannot be shown.
   
    `FACT` (already known, to be carried into that list): P-192 (NR1 a, NR2 a; scored runs only; the user approved
    before either the user or the assistant had seen a pilot result, but the assistant had read the tail of
    `start2.log`, showing safe stops, before writing the row; P-192's own timing note) and **P-193**, recorded after the D10 results and the D40 RCA
    were seen: the D10 result is recorded as negative; the scored `min_free_mem_gb` = 2.0 GB (read by the rule, not
    chosen); D10 and RCA seeds become development data; carry fixes P1/P2/P4 approved (`INFERENCE` from D40's
    proposals: P2/P4 change `seq_tour.py`, a controller path, and P1 the compiler, a scored-path file); the A7d change is deferred to a separate decision after the D41 replays; the
    zero-diff base moves to the next pilot's commit; at most 2 fix-and-re-pilot rounds (§0.16). Likewise recorded
    after the D10 results were seen, and before any round-2 record (`FACT`: DECISION_LOG dates 2026-12-12/13): **P-194** (memory fixes F1/F2; controller files, accepted only
    because the P-194 regression is bit-identical, `04365de`), **P-195** (carry-fix settings, stop labels and state
    labels; P1 changes the compiler, P2/P4 `seq_tour.py`), **P-196** (round-2 pilot design), **P-197** (D42 fields
    required in scored records; failure category OTHER) and **P-198** (A7d detector C2c, a monitor-rule change, with
    S = 2.5 N/s "fixed before any round-2 data"). Each followed the D10 result and the D40/D41/D43/D44 analyses of the
    D10 records (§0.17). **P-199** (`63212ad`, 2026-12-18; counting rule, failure path, D-3 order) was recorded after
    the D10 results and while the round-2 plans were compiling, before any round-2 record (P-199's own timing note).
13. **Decision timing around the pilot** (`FACT`, P-186 to P-191): brief #1-#6 were to precede the D10 pilot. They were
    recorded (P-186) after a first start (2026-12-11 09:58 PST, `4c8a818`) that was stopped in tour 28145 with no record
    (`pilot_d10/ABORTED_START_2026-12-11.md`) and before the restart (`e3fa63b`, 2026-12-12T04:50:25Z); no pilot result
    had been seen. The tier-2 answers and N-R3-1..9 (P-187, commit `379904c`, 2026-12-11 22:02 PST = 2026-12-12 06:02
    UTC) were recorded while the restarted pilot was running, before it had written any record (its results folder
    held only `MANIFEST.json` and `STARTS.txt` when this text was prepared). P-188 (`3c22213`, 2026-12-11 22:32 PST =
    2026-12-12 06:32 UTC) and P-189 (`2b2991b`, 06:58 UTC) were likewise recorded while the restarted pilot ran and
    before it had written any record (`FACT`: P-188's own disclosure for G-1; the results folder still held only
    `MANIFEST.json` and `STARTS.txt` at about 07:05 UTC). P-190 (`cedfdc4`, 2026-12-12 07:12:39 UTC; freeze test
    scope) and P-191 (`44f2bd0`, 07:16:59 UTC; TF2-TF5 pre-fault handoffs pose-judged) were also recorded while the
    restarted pilot ran and before its first record (`FACT`: commit times; the first pilot record, D10/s28145, was
    written at 07:28:38 UTC, modification time of `pilot_d10/run/results/D10/s28145.json`; start k = 2 reconciled it at
    07:28:51 UTC, `STARTS.txt`); neither followed a pilot result. P-186 (6) (no full-state dump) departs from P-168
    R-2's "keep
    state to re-render camera views offline after each handoff" (brief conflict C7); camera re-rendering for G5
    re-simulates the recorded tours (§12 item 13). **Decided (P-188 X-3):** P-186 (6) supersedes P-168 R-2's "keep state
    to re-render" clause for G4 records (G5 S3 re-simulates deterministically).
14. **Rank 8 excluded by a carry stand gate decided before any D10 record** (`FACT`, P-188 G-1 c): the rank-8 carry
    (A `p97:n-x:y+y → n+y:y+z`) is excluded by a 10 mm carry-only, no-hull stand-clearance gate in `Compiler.carry`
    (§3.1; D35 `7528df2`), decided "whatever the pilot shows". **Disclosed:** G-1 was recorded at about 06:31 UTC
    2026-12-12, while the restarted pilot (start 04:50 UTC, `e3fa63b`) had written no record; the decision rests on
    the static D33/D35 evidence only (rank 8's static no-hull stand clearance 0.9-1.2 mm on all 13 compiled paths, the
    margin of excluded edge 6, which had 6 robot-stand contacts in 8 runs; D35 §2). The pilot's plans were compiled
    before the gate and still contain three rank-8 carries; their stand contacts are reported and disclosed, not used
    to choose. `FACT` (D10, `d10_pilot_final.md` section d): 3 rank-8 carries executed (`seq_528146` ops 4 and 12,
    `seq_528147` op 4), `robot_stand` contact in 1 of 3 (s28147 carry 2, op 4); P-193 records it as a disclosure,
    already excluded by G-1 c. Pilot of record, PR4 (`FACT`):
    0 rank-8 carries planned or executed in the 10 tours joined to their plans (plans compiled with the G-1 c gate); stand contact outside carries: 0 phase(s). Disclosed as for edges 5 and 6 (§0.4).
15. **The planned-fault tours fly after the freeze, on used seeds.** The five planned-fault tours (28135 TF1, 28137 TF2, 28139 TF3, 28141 TF4, 28143 TF5; all c1) are flown **after** the freeze and before the scored run, at the frozen code (P-290, which changes the order of P-188 D-3). They had not been flown when this text was frozen. Their result stands in the decision log and in the G4 report, whatever it is. It changes no rule, no limit and no criterion of this text. **If one of them fails, the scored run does not start** (P-300, rule 5, as the user read it: "If a planned-fault practice tour fails after the freeze, the scored test doesn't start. We find the cause, then you choose."). No tour is flown a second time for it. The cause is worked out from the records, and the user then chooses. If the robot's program has to change, this text no longer holds for it: a new practice round and a new freeze come first (P-210 (2)).
    The seeds were simulated before (fault pilot, P-184 reruns), so the tours are development data, not part of any scored block; the plans are new (final allowed set of §3.1), and their gaps are measured as those of the scored plans. They run through `run.py smoke`, about 4 hours (`INFERENCE`), outside the cap of §6. How each result is read was written down before any of their plans existed (`fault_smoke_d3/D3_READINGS_BEFORE_RUN.md`). Before them no fault tour has been flown with today's robot.
16. **Round 1, the D10 pilot, failed, and the system was revised** (`FACT`, P-193; D36
    `d10_pilot_final.md`, records `e522e44`; D40 RCA `14ae883`, `3ed79b6`, `4e60eaf`, `5097a8c`, read-only). Result: 2
    of 6 tours passed; D8 pose PASS on 60 judged handoffs (max 0.330 mm / 0.534°; 4 handoffs not completed, not
    judged); 24/24 executed turns matched the `cube_logic` oracle; kill and resume worked (orphan reconciled, no
    re-run); peak RSS 1138 MB; total wall 8.95 h. Root causes (D40, `experiments/D40_pilot_rca/{a7d,carry_s28149,
    changes}/REPORT.md`): (i) the three A7d stops were **false positives**: B held the cube (about 19 N per pad, 0
    unsupported steps); in the A-from-above receive (edge E_z) A's opening pads still pressed (P-193: "about 3 N";
    P-198, from the D41 replays: "A normal force about 2 N per pad"; D40 `a7d/REPORT.md`: about 1.4-2.5 N per pad;
    DISCREPANCIES D-5) at the 57.0 mm aperture separation point and dragged the cube up into B, so B's tared vertical load read 0.064,
    −0.648 and −0.617 N in the 0.15 s window against the 0.11 N threshold; A7d had become an online stop (`cc87808`,
    P-182) after all 142 earlier A→B handoffs, with only about 12 distinct E_z releases behind its margin; nothing in
    the physics or controller changed between the earlier runs and the pilot (`3ed79b6`: "newly exposed, not newly
    caused", `INFERENCE`); (ii) the carry loss was a **compiler defect**: a 2π joint-3 wrap mismatch between an
    `a_receive`'s `q_app` and `q_grasp` (`seq_528149` op 13), executed by a carry with no start-continuity check and no
    speed limit (about −6.29 rad on J3 in 0.167 s); P-193 gives about 13 % of compiled plans with the mismatch (D40's
    report estimates 8-9 % of tours would hit it, `INFERENCE`); no carry-loss rule existed. **Decided after seeing
    these results (P-193):** (a) D10 is preserved as a negative result, not re-run or re-judged to a different
    outcome; (b) its seeds and every seed used in the D40/D41 analyses are development data, never used in a scored or
    pre-freeze pilot again; the pilot of record uses a fresh, disjoint seed range committed before it runs (§3.4);
    (c) carry fixes P1 (compiler continuity), P2 (executor start-continuity guard and carry speed limit) and P4
    (carry-loss rule; an empty closed gripper does not count as holding) are approved for implementation, each
    requiring a new pre-freeze pilot after merge; the A7d change was decided apart (C2c, P-198, §0.17); (d) the zero-diff base moves from `e3fa63b` to the commit of the
    pilot of record (§10 item 5); (e) at most 2 fix-and-re-pilot rounds before the freeze, D10 being round 1; every
    pilot, passing or failing, is reported. `INFERENCE`: every later round is a feasibility check, not an estimate of reliability: ten passed tours still fit a failure rate of up to 31 % per tour.
17. **Changes chosen after seeing the D10 records; a known detector gap** (`FACT` unless
    marked; P-194 to P-198). (a) **All five decisions followed the D10 result** (§0.12) and rest on analyses of the
    D10 records, which are development data (P-193 (b)): D40 (RCA), D41 (bit-identical replays of s28147-s28150,
    `97e0fbb`), D42 (carry fixes, offline checks on D10 and earlier records), D43 (A7d options, offline on 193 clean
    releases and 6 recorded drops, `76927e6`; executor cross-check 199/199 cached releases agree, `d68b747`), D44
    (memory growth, `8b9e61a`). The C2c rule, its slope threshold
    S = 2.5 N/s (D43: 5 × the settled-window slope spread, 2.15-2.59 N/s across folds) and the P2/P4 thresholds
    were therefore chosen with the D10 failures in view; S was "fixed before any round-2 data" (P-198), and the P4
    thresholds were set before the pilot of record (P-195). (b) **Offline evidence only, on development records**
    (D42, D43): P4 fires on 0 of 100 held recorded carries (margins 0.588/0.618 mm on aperture, max 0.554 N, max
    3.255 mm) and on 3 of 3 lost carries (s28149 at 280.0555 s); "A empty": lowest holding aperture 55.107 mm over
    497 decisions, empty 4.37-4.63 mm; P2 shifts only s28149 op 14 of 22 D10 carries and slows none of 910 compiled
    carries; C2c: 0 of 193 clean false positives in recorded runs (not the rate to expect: §12 item 28), 5 of 6 recorded drops detected with unchanged latency, clean
    decisions at 0.15 s (max 0.30 s). Dynamic checks (development seeds): the P-194 regression (29899 c1 to handoff
    5, all of F1/F2/P1/P2/P4) is bit-identical (`04365de`); D46 (`3d5f039`): the C2c executor is bit-identical on the
    same prefix, and D10 tour s28148 no longer stops at k7 (window 1 mean −0.648 N, slope 10.6 N/s → re-check;
    window 2 mean +0.585 N → ok, 0.30 s after the separation point) and completes 8 handoffs with the expected state.
    `INFERENCE`: these show the fixes do what they were designed to do on the records that motivated them, not that they generalise; round 2 was their first test on unseen draws. (c) **Rounds:** two were allowed at most (P-193 (e), P-196); what became of that is in items 18 and 19. (d) **Known detector gap, disclosed (P-198):**
    partial-load drops of the 28143 type (an E_z early release onto B's open lower fingertip, so B carries part of the
    load) are missed by C2c as by the previous rule V0 (28143: window mean +0.507 N, slope −7.1 N/s, so "ok", D45
    `DESIGN.md` §1); a real drop whose first window is reversed or rising would be delayed 0.15 s per re-check (none
    recorded). **Tested by D45 stage 0** (`FACT`, P-291 to P-294; `dbad8334`; UNSCORED; 20 trials, with aiming and the question to arm B's fingers switched off): ten cubes were dropped, the robot stopped ten times. None of the six stops whose time could be worked out was too late; for four (one with the one-layer grip) there was no last contact, and they count as in time only since P-295. **At an early release of a one-layer cube the drop check alone did not see the drop; the watch that follows it did** (D45: the check passed 5 of 5 such drops, the watch stopped all five). Every report on the drop check says so. Where arm B grips too short, no cube was dropped, so that says nothing. Not shown: how often a good tour is stopped by mistake, how reliably drops are found (5 of 5 fits a miss rate of up to 45 %), and drops while arm A aims.
18. **Round 2 failed, the scope was narrowed, and round 3 passed under an exception** (`FACT`). PR2 failed with 7 of 10 (P-207): s28151 and s28157 by a core rotation of 2.195 and 2.263 degrees in a turn (limit 2.0; s28151 also by a drift of 1.391, limit 1.0), s28153 by two refused grasps at a handoff, and one of its turns was above the limit, too (2.155). The user had looked at 6 of the 10 records (P-203). With the one-layer grip 5 of 5 tours passed, with the two-layer grip 2 of 5. **The one-layer restriction was chosen after that** (P-211 (d)): "The c1 restriction was selected after inspecting PR2 by hold, turn type, edge and pre-turn offset; the PR2 hold difference was not significant (Fisher one-sided p = 0.083). A pre-data preference for C1 existed (P-168 D-2, 2026-12-02: 'prefer C1 if margins are similar')." PR2's one-layer tours are not pooled with later rounds, and no tour is excluded, re-classified or re-judged by any subset after its record exists. PR3 (P-223), the robot of PR2 unchanged, passed 10 of 10. **Without the exception V8 it would not have passed:** start 2 was killed for lack of memory, another project on the laptop having used it up, and the user allowed one restart by hand, after the launch and before any result had been seen (P-222, P-224). That exception belongs to PR3 only; PR4 needed none, and the scored run has its own rules (§7.3).
19. **After round 3 the robot was changed for the quantity that is judged, and a fourth round was flown** (P-277 to P-289). What was changed, on what evidence, and what it does not show: §12 item 19. Known before the freeze (P-227): a turn can twist the core by more than 2.0 degrees, and the drop check can stop a good tour by mistake; the largest twist with one-layer grips was 1.817 degrees in D10, 1.751 in PR3 and 1.776 in PR4. **Nine of the ten tours of the last aiming test (P-271) would have passed G4's rules. The tenth, 887114, failed by the very quantity that aiming is for: a half turn twisted the core by 2.12 degrees with the angle, limit 2.0 (2.83 without it).**

## 1. Question and mapping to VALIDATION_PLAN G4
**Question (`PROPOSAL`):** with the classical controllers frozen at the step-4 configuration as amended by P-184, does
the bimanual system execute randomly drawn six-move sequences, planned over D22's checked grasp graph and compiled
offline, with every turn, handoff and reorient correct and traced, with one-layer grips only and with arm A aiming by fixed numbers (§12 item 19), and does it answer injected faults with a bounded
retry or a safe stop decided from robot signals only?

| G4 item (`docs/VALIDATION_PLAN.md` lines 76-80) | Measurement / criterion (`PROPOSAL`) | Evidence today (`FACT`) |
|---|---|---|
| 1. Unique cube/orientation/arm frames; no ambiguous notation | `tests/test_g4_frames.py` frozen and run with 0 skipped; every scored turn's observed move equals the commanded move (§5.2) | 26 tests (commit `dcc9db0`); they pin D22 and D26 `tour.py` tables, not `compile.py` output (§11 item 7) |
| 2. Planner generates only feasible, collision-checked actions | every op of every scored plan passes `compile.py`'s static checks (feasible = within the joint ranges of the model, §12 item 22; recorded clearances, checked in scored mode, §3.3 (2)); executed with no judged contact (§5.2, §5.3); plan and compile failures counted and reported (§3.3) | 1000/1000 scored draws plannable with the allowed set (`results/coverage_x56_533000.json`); D10 pilot plans compiled 6/6 (`a01ce92`); the 30 scored plans: §3.3; static only |
| 3. Regrasp, support transfer, role swap without teleportation | every handoff and reorient: 0 unsupported steps, empty edit audit, clean model audit, no judged contact (§5.1, §5.3). Role swap = holder swap (P-168 D-6); **"turner/stabiliser swap not demonstrated" is stated with any result** | 3c and step-3 pilot tours: 0 unsupported steps |
| 4. Physical/logical continuity across multiple nonparallel moves | per-turn oracle (observed = commanded, state = expected), final state = symbolic expectation, end misalignment (§5.2, §5.4). `FACT` (code, `src/rubiknetic/cube_logic/scramble.py`): `random_scramble` forbids a repeat of the same face and an X, opposite-X, X pattern, so every six-move draw turns faces on at least two axes | 3c: 12/12 turns, final states as expected |
| 5. Failed manipulations -> bounded retry/replan/stop, no hidden reset | fault block TF1-TF5 (§4, §5.5); robot-signal-only control flow with the oracle as audit (P-181 R1); control-flow independence check at the frozen code; static controller-blindness test; edit audit; missed detections zero-tolerance | fault pilot 8/10 PASS (`1a78321`); after P-184, reruns of 28143, 28134, 28144 PASS (`49c989a`, `0e77962`); `indep_check.py` PASS at the P-184 code (`ec99c3d`) and after the P-185 merge (`460cec1`); fault block sizes n = 2 per fault (P-187 #11 a) |
| Pass line: reproducible state traces | every record with its trace and signal files, hashed in the ledger; a post-run bitwise re-run of a pre-listed subset (§7.6) | clean-path prefix regression bitwise equal at the P-184 code (`874558e`) and at the merged P-185 code (`460cec1`); re-run tool `selfcheck.py` (`19579f0`; §7.6) |

Replanning after a failure is not part of G4 (P-181 Q3): item 5 is addressed by "retry" (TF1) and "stop" (TF2-TF5).

## 2. System under test (to be frozen; `PROPOSAL`)
- Executor `experiments/D28_g4_planner/seq_tour.py` at the step-4 code with P-184's changes (`e521af9`, `9fa5483`)
  and P-185 (1)'s record/runner interface (`E9_scored_g4/SEQ_TOUR_PATCH_PROPOSAL.md`: the tour returns its record and
  arrays to the runner; the seed guard admits manifest seeds only inside a runner worker; record fields of §7.1).
  `FACT`: the P-185 (1) patch (`c8f1eaa`, `ecdc647`) is merged to main (`de6b231`). Its checks pass at the merged code
  (`460cec1`): 29899 c1 and 28129 straddle bitwise prefix-equal to the P-184 regression (407/407 and 421/421 signal
  arrays), TF2 28131 prefix-equal (120/120), `indep_check.py` poison = clean on 193,262 steps with ctrl hashes identical
  to the P-184 clean run, static and runner tests exit 0.
- With D26 `handoff.py`, `signals.py` (`ACTIVE = "dev3"`), `tour.py`, G2's `two_arm.py`/`layout.py` and the G3/B1c
  start code it imports (`FR`, `fresh_check_b1c/fresh_run.py`). Start: B1c's start (P-163; D26 README "Adaptations").
- Controller settings as approved: P-169 (aniso giver stiffness, `clff` re-grasp, F4 adaptation), P-170 (H3 torque
  nulling), P-171 (A5-tau on 0.1 s means), P-176 (receiver feedback, holder re-centre, dev3), P-177 (dev3 active),
  P-181/P-182 (robot-signal stops; R2, A7d online), P-184 (2)/(3) (no retry after an A2/I1 failure while A is
  separated; A7d stays armed until B's A2/I1 check passes), and since D10: P-198 (A7d decision C2c, §8), P-195 (P2
  carry/transit start guard 0.2 rad and carry speed caps; P4 carry-loss rule and "A empty" below 45 mm; §8) and
  P-194 (F1: the G3 RCA diagnostic log off in tours; F2: `Handoff.trace` in preallocated float64 blocks; accepted
  only because the 29899 c1 regression to handoff 5 is bit-identical, `04365de`), and since PR3 **aiming** (`aim.py` with `aim_numbers.json`) **and the more patient drop check** (`A7D_FINGERS`), both on in every tour (P-277, P-284; §8). `FACT`: all on `main` (`6b520cf`, `80789369`), and flown in PR4. Grip 20 N, G2 fingertips, magnets on and counted per step.
- Planner `planner.py` (coax families) restricted to the allowed edge set of §3.1; compiler `compile.py`
  (depth-first over A's IK branches with unwound ±2π variants, 15 mm transit / 10 mm carry thresholds).
  `Compiler.carry` matches the end grasp at atol 1e-6 for G4, as for the D10 plans (decided, P-188 G-4 a); D38
  (`2a115b4`) proposes 1e-4 for a G6 compiler only, a G6 question. **Carry stand gate (decided, P-188 G-1 c; §3.1):**
  `Compiler.carry` rejects a carry branch whose static no-hull robot-stand clearance (D33's `StandScene`, joint-linear
  fine-sampled path, both depths) is below 10 mm, and records the value per op (D35 §6 item 1). `FACT` (PF
  `27a0f2d`; `dc8c66c`, merged there, not in the main tree the pilot runs from, so not an in-place edit while the
  pilot can resume, D38 caveat 1): `compile.py` `CARRY_STAND_GATE_MM = 10.0`, `Compiler(stand_gate_mm=...)` (`None`
  gives the pre-P-188 compiler), the measure is D35's (D33 `precheck.stand_sweep` in D33's `StandScene`, imported on
  first use), and every compiled plan records `carry_stand_gate_mm`; 14 tests (`tests/test_d28_carry_stand_gate.py`).
  Because the compile search backtracks over A's IK branches, not over planner routes, the gated edge also leaves the
  planner's allowed set: P-184 (1) minus rank 8 = `compile_batch --k 8 --exclude-ranks 5,6,8`. **P1 compiler
  continuity (decided, P-195):** every op must start within 0.2 rad, on every joint, of where A actually is after
  the previous op, and a violation is a compile failure of kind "continuity"; P1 also unwinds `q_grasp` onto `q_app`
  on the ±2π joints (J1/J3/J5/J7) and B's `turn_y` grasp candidates. `FACT` (`compile.py` at `aea37cc`:
  `CONTINUITY_TOL = 0.2`, `continuity_violations`, `continuity_fail`); P1 changes the bytes of some plans even when
  the chosen candidate is unchanged (D42 README, recompile of 528145), so plans compiled before P1 are not used
  (P-195). D39
  (`experiments/D39_stand_gate_check/`, static, at `dc8c66c`): the gate removes exactly rank 8 (and excluded edge 6) on
  all 44 compiled carry paths; draws 533000-533999 stay 1000/1000 plannable (+2.69 handoffs, as D35); the pilot draws
  528146 and 528147 recompile to plan costs (18, 7) and (18, 4) with no rank-8 step. Any rare 1e-6 end-grasp compile
  failure among the scored draws is a counted `compile_failure` skip (§3.3).
- Scored runner `experiments/E9_scored_g4/run.py` (`f2544bf`), run-integrity check `integrity.py`, independent
  criteria `criteria.py` (`a1c2a7e`; §7.5), verdict driver `verdict.py` and re-run tool `selfcheck.py` (`19579f0`;
  §7.4, §7.6), scored-list rules `scored_list.py` and the registered list `scored_trials.json` (§3.4), with the
  changes of §10 item 3.
- The exact frozen path list is set by coverage tests as in G2 §6 (every loaded module and every opened file frozen or
  a hashed artifact). `FACT`: the runner holds the frozen-path list (`run.py` `FROZEN_PATHS`, 97 paths, SHA-256 of the list `a28ef8a63b51f1dd26215cb500287caa94f5df1720a0516050dac3810addda7d`). The second judge `tools/verify_g4.py` and the write guard it loads from `tools/verify_g1.py` are frozen, too (P-300, rule 4). `FACT`: a
  static coverage test (`tests/test_scored_g4_runner.py`, ast scan, nothing imported) checks that it covers every repo
  module `run.py`, `criteria.py` and `integrity.py` may load. The scan is conservative (modules reached only inside
  functions count), and it reaches far beyond the G4 files: through `layout.py` → D17 `hold.py` → D16 `grip_probe.py`
  the G4 worker loads E7's runner and with it the E4/E5/E1 runners and D8/D10/D11/D13/ER7/ER9 modules (all listed).
  Opened data files are covered by the manifest's artifact hashes and by `tests/test_g4_opened_files.py`, which runs the offline scored path with a fake executor. The test that watches which files a real worker opens was to ride on the planned-fault tours; it was not built. The test without a worker stays. **Flown with what round 4 was flown with:** the first scored start is refused unless MuJoCo, NumPy, SciPy, Python and the 41 shape, table and check files are those of PR4's manifest (35 of them are not in the repository; `run.py` `pilot_differences`).
- The verdict driver `E9_scored_g4/verdict.py` and the re-run tool `E9_scored_g4/selfcheck.py` (`19579f0`), with
  `tests/test_g4_verdict.py` and `tests/test_g4_selfcheck.py`, are in `FROZEN_PATHS`, and the coverage scan starts from both scripts, too. Also frozen: `tests/test_g4_frames.py` (§1 row 1),
  `experiments/D28_g4_planner/indep_check.py` (§7.7), `experiments/D28_g4_planner/compile.py` and `planner.py` (§2)
  and the stand check it calls (P-188 G-1 c; addendum R3-58), and the scored-list files of §3.4.
  `FACT` (PF `27a0f2d`): `scored_list.py`, `scored_trials.json` and `tests/test_g4_scored_list.py` are in
  `FROZEN_PATHS` (since `8cf86da`); the other files of this bullet, `compile.py`,
  `planner.py` and the D33 stand-check module included, were in no list at PF (`run.py:103-153` at PF; review 1 NB2
  item 2 and NB1). `FACT` (`run.py` `FROZEN_PATHS` at `aea37cc`): they are listed now (`verdict.py`, `selfcheck.py`,
  their tests, `tests/test_g4_opened_files.py`, `tests/test_g4_frames.py`, `indep_check.py`, `compile.py`,
  `planner.py`, `compile_batch.py`, `D33_edge_precheck/precheck.py`, the stand-gate tests), with `plan_provenance.py`
  and `tests/test_g4_plan_provenance.py` (P-192 NR2 a) and the D42 test files and the data they read
  (`tests/test_d42_carry_fixes.py`, `tests/test_d42_memory_fixes.py`, `D42_carry_fixes/fixtures/carry_signals.npz`,
  the folder `D28_g4_planner/results/compiled/pilot_d10`, `fresh_check_b1c/sha256_frozen.txt`; P-195 "add the new
  test and evidence files to FROZEN_PATHS"); added since then: the aiming files and the judge's own reckoning of the angles (P-277), the plan checks `pilot_r2/check_plans.py` and `make_trials.py`, the gap programs of D64 with their test and the gap result of the scored plans (P-278, P-299), and the second judge (P-300). The scored list records each plan's compile provenance
  (compiler commit, allowed-set label, compile arguments) and each skipped draw's evidence for its reason (review 1
  NR2). `FACT`: at PF the list has no place for them (`run.py` `load_trials` refuses any trial field outside
  `TRIAL_FIELDS`) and the pilot plans carry `meta.allowed = "k8-x56"` and no compile commit
  (`results/compiled/pilot_d10/seq_528146.json` meta keys `moves`, `allowed`, `seed`, `note`); gated plans record
  `carry_stand_gate_mm` (above). Decided (P-192 NR2 a) and on `main` (`FACT`, merged with PF in `6b520cf`):
  `scored_list.py` rule R10 (§3.4) and the freeze tool `plan_provenance.py` (§3.3 (2)); their docstrings cite P-192 NR2 a since `c5edce0`.
  `src/rubiknetic/cube_solve` is not on the scored path and is not added (P-187 G-3); no file under `E9_scored_g4/`,
  `seq_tour.py`, `analyze_faults.py` or `D26_handoff_pilot/` names it (grep, addendum R3-58). Rule followed since
  `a49d119` / `5510530` (`docs/REPRODUCE.md` §4.2): nothing new is added under a frozen path of a signed-off gate; new
  modules go in new packages or folders.

## 3. Task distribution
### 3.1 Eligible sequence set (`FACT` basis; rule decided by P-183 D1 and P-184 (1))
- `FACT` (P-179 (3a); `results/coverage_coax_L6.json`): with the 12 edges D26 has run plus the first k = 8 unrun edges
  of the greedy order, 1000/1000 six-move draws (seeds 178000-178999) are plannable. The 8 edges are 4 new turn sweeps
  (reverse and half turns at the two ±y turn poses) and 4 new reorients of A; none is a new handoff. All 8 executed
  and passed in 3c (`results/c3/analyze_c3.json` `union`).
- **Decided (P-183 D1, P-184 (1)):** edges 5 (turn COAX-p97:n-y:y+z / COAX-c1:n+y:y+x, prime; core rotation
  1.973/1.975° against 2.0°) and 6 (reorient A COAX-p97:n+y:y+z → n-x:y+y; arm-stand contact in 4 of 6 runs, fault
  pilot) are **excluded**.
- **Allowed set (decided, P-188 G-1 c):** the 12 run edges plus greedy ranks 1-4, 7 and 8, plus a carry-only rule:
  `Compiler.carry` rejects a branch whose static no-hull robot-stand clearance is below 10 mm, and records the value
  per op (D35 `7528df2` §6; §2). On present data this removes exactly rank 8 (A `p97:n-x:y+y → n+y:y+z`, 0.9-1.2 mm on
  all 13 compiled paths, D35 §2) and edge 6; any threshold in (1.2, 31.8] mm gives the same set (D35 §3). The
  effective allowed set is therefore 17 edges: the 12 run edges plus greedy ranks 1-4 and 7 (D35 §6 item 2), the same
  set and the same plans as excluding rank 8 by list (D35 §3-§4; open-decisions brief §2.8). Reason for the gate over
  the list (`INFERENCE`, open-decisions brief §2.8): it also protects postures never compiled. It was decided before
  any D10 record existed, whatever the pilot shows (§0.14); the pilot's rank-8 stand contacts are reported and
  disclosed only. The scope is carries only: an all-motion gate at ≥ 12.1 mm, or any hull-based all-motion gate,
  removes two run handoffs (0 contacts in 44 executions) and leaves no six-move draw plannable (D35 §3, §4).
- **Eligible set:** six-move sequences from `random_scramble(6, ·)` that the planner can plan using only the allowed
  set, coax grasps, start state solved. `FACT` (`D28_g4_planner/results/coverage_x56_533000.json`, planner only, rank
  8 kept): on the scored draws 533000-533999 the allowed set plans **1000/1000**, mean 14.57 handoffs and 5.87
  reorients (max 18 and 10); with edges 5 and 6 kept the means are 13.39 and 5.19. `FACT` (D35 §4 (a),
  `D35_stand_gate/results/gate_cost.json`, planner only): with rank 8 excluded (the set in force, G-1 c) the scored
  draws still plan **1000/1000**, mean 17.26 handoffs and 5.22 reorients per draw (max 24 and 9); paired against rank 8
  kept, +2.69 handoffs, −0.66 reorients and +0.21 modelled h per draw, 732/1000 draws costlier. The excluded fraction is
  reported for the scored draws (§3.3).
- Edges 5 and 6 and the reasons for excluding them are disclosed with any G4 result. The exclusion makes no claim
  about other unrun (edge, hold) combinations. Edge 6's contact was seen on both holds; 3c had run it on one hold only.

### 3.2 Holds and grasps (decided, P-211 (a); before: P-183 D9, P-187 #12 a)
- Coax grasp families only (P-179 (1)).
- B's one-layer receive hold c1 (14 mm insertion; `handoff.py` `HOLDS["c1"]`) for every trial (P-211 (a); `scored_list.py` rules R3 and R4). The straddle hold (25 mm, two layers) is not used in G4 and not covered by its result. This scope was chosen after PR2 (§0 item 18).

### 3.3 Drawing and compiling sequences (`PROPOSAL`; stop rule decided by P-183 D6)
1. Trial i with seed s_i draws its sequence as `random_scramble(6, s_i + 500000)` (independent symbolic generator,
   `src/rubiknetic/cube_logic/scramble.py`, NumPy `default_rng`; the offset mirrors G2's `default_rng(seed + 500000)`).
   The start offset and misalignment come from `TR.start_draw(s_i)` as in the development tours.
2. **All scored plans are planned and compiled before the freeze** (static kinematics only; no simulation of a scored
   plan before the scored run). Each compiled plan becomes a hashed artifact in the manifest with its seed, sequence,
   cost, chosen branches and minimum clearances. **Plan checks at the freeze step (P-202 (2); with the continuity gate below):** `pilot_r2/check_plans.py` (a
   frozen path) runs on every hashed scored plan and every compiled skipped draw, after the compile and again at the
   freeze; gate G3 refuses a step on an excluded edge of §3.1 (greedy ranks 5, 6, 8) and gate G6 re-applies the
   compiler's acceptance rules to the recorded values (carry `chosen.clear_m` >= 10 mm, A receive and turn transit
   `chosen.score_m` >= 15 mm, B receive line check `ok`); its JSON report goes in the freeze log and any failure stops
   the freeze. `run.py load_trials` does not repeat these checks at a start. `FACT` (committed plans, read
   2026-12-19): the earlier wording ("each op's `chosen.clear_m` against 15 mm transit / 10 mm carry") did not match
   the compiler, whose transit rule is on `score_m`; `chosen.clear_m` is 10.9-14.7 mm at A receives and turns in
   every D10 and PR2 plan, so that check would have refused all 18 committed plans; G6 passes the 12 PR2 plans.
   **Continuity (P1, P-195):** each scored plan comes from the P1 compiler, for which a continuity
   violation is a compile failure (§2); such a draw is a counted `compile_failure` skip (§3.3 (3), (6); `INFERENCE`
   from P-195's "a violation is a compile failure" and P-183 D6). No scored-list rule, `run.py` check or
   `plan_provenance.py` step re-checks continuity on the hashed plans, and R10's compile arguments do not record the
   tolerance (a compiler constant, covered by the compiler commit and the unchanged-compiler-files check).
   **Independent gate at the freeze step (decided, O-4 A, P-202 (2)):** the JSON
   gate `pilot_r2/check_plans.py` (G1-G5: plan binding, allowed tag and stand gate, excluded edges, no 2π wrap at an A
   receive, A-chain continuity <= 0.2 rad; written from the D40/D42 definitions, not by importing the compiler), used for every practice round since PR2, runs with its defaults on every hashed scored plan and every compiled skipped draw
   after the compile and again at the freeze; its JSON report goes in the freeze log and any failing plan stops the
   freeze and goes to the user. `check_plans.py` and the `make_trials.py` it imports are frozen paths. **Plan provenance at the freeze (decided, P-192 NR2 a; code on `main`, merged in
   `6b520cf`):** every scored draw and every skipped draw of the list is recompiled at the freeze commit
   with the frozen compiler, as `compile_batch` compiles one sequence, by
   `experiments/E9_scored_g4/plan_provenance.py`; each hashed plan must be byte-identical to the recompiled one
   (`run.py` hashes the plan file's bytes; `compile_batch` writes `json.dumps(..., default=float)` with no time, host
   or path field), each skip reason must reproduce (`not_plannable`: no plan over the allowed set; `compile_failure`:
   the same fail and failed-plan hash; `no_eligible_fault_op`: the same op kinds and plan hash), and the compiler files
   the recompile loaded must be unchanged from the list's compiler commit to the freeze commit. Its JSON report goes
   in the freeze log; any mismatch stops the freeze. **Disclosed:** whoever writes the list sees every compiled
   scored plan before the freeze; the recompile ties each plan to its draw, so a plan cannot be substituted.
   Determinism (`FACT`, one draw, 2026-12-12): the tool at `eeef734` recompiled D39's gated plan of draw 528146
   (`D39_stand_gate_check/results/compiled/seq_528146.json`, compiled at `dc8c66c`) in one WSL process; the new plan
   is byte-identical (SHA-256 `5bca82d8…`), the 40 loaded compiler files are unchanged from `dc8c66c` and clean;
   15.7 min wall, peak RSS 569 MB. One draw does not show determinism on every draw; the freeze-time run checks each: 30 of 30 plans compiled again, byte for byte the same; all gaps measured again, the same; exit 0 on 2027-01-01 (report SHA-256 `94196cd88b116918245c90088168297ac0d3b80065748e091ef9277530d14aa5`).
   **Real gaps (decided, P-278; programs P-299, SHA-256 of the three `ebe5449afab9fa8666f9ffb78af1149e3696cac8f432fd0e1b02efde121ed961`):** the planner's own gap values can be too large, so `experiments/D64_scored_plan_checks/gap_check.py` measures every path of every compiled plan again, static geometry only, with arm A at the turned places where it then goes and with cube and arm B where the robot then sends them (P-277). `scored_list.py` rule R11 opens the result at every scored start and at the verdict. The gaps are those of the places the robot is **sent** to; what the arms miss them by (PR4: up to 0.95 mm at aimed turns, 1.7 mm at others, along x) is not in them. If the smallest gap is below 5 mm without contact, the user decides whether all 30 go ahead or the work stops; no single plan is exchanged for a small gap, and after a stop neither rule nor limit changes for that list. Arm B's open fingertip beside the cube after a turn (2.2 mm in every plan) is known and no such case. Result for the 30 plans: 3,632 paths at the trials' grip depth, arm A's hand turned at 50 receives: none touches, none was left unmeasured, no turned place is out of reach, none is below 5 mm, so the user had nothing to decide. Smallest gap apart from the known fingertip: 9.6 mm (cube to stand in a carry, draw 533004). 23 paths lie below a limit of the planner without touching (20 of arm B's ways to the turn, 3 of arm A's transits). SHA-256 of `results/scored_g4_gaps.json`: `1b97864a1e1e77e3e561f85ffdf1e611ae827e42f382b78797db8664b915e1fd` (P-307, P-310). **This is the second measurement (P-310).** The first (`099d17db`, kept as `results/scored_g4_gaps_1.json`, SHA-256 `2e1940786af2ba2bd48b88cb478a29bbcb739beec1a7a236fc294001c80fe44f`) named three planner files by their checksum with Windows line ends, as they lay in one folder; in every fresh copy of the repository rule R11 therefore refused the list. The three files were written anew with the line ends that git holds and all gaps were measured again: every gap of the 30 plans, the summary and the settings are equal, and no plan was made or exchanged.
3. A draw that the restricted planner cannot plan is **excluded** (outside the eligible set). A draw that plans but
   fails to compile is a **compile failure** (taxonomy `PLANNER_FAILURE`). Neither is silently replaced: the trial
   takes the next draw `s_i + 500000 + 1000·r` (r = 1, 2, ...), and every skipped draw is listed in the manifest with
   its reason. Both counts are reported (P-183 D6: counted, listed and reported, not gate failures). A fault trial whose
   draw has no operation of the fault's kind after the first completed turn (D7) is skipped in the same way: reason `no_eligible_fault_op`, next draw r + 1, listed, counted toward D6's 5 % (P-187 #13 a; how it is counted, (6)). A compiled plan in which a path **touches** (gap of 0 or less, by the gap check of (2)) is not used either: reason `path_touches`, next draw, counted on its own and towards the 5 %; every report says how often it happened and that the planner had accepted the plan (P-278; decided before any scored plan existed). This raises the chance to pass. The same holds for a compiled plan in which arm A cannot reach a turned target (P-277) within the robot's own tolerance (0.01 mm, 0.001 degrees), found by the same gap check: the tour would break off there with an error. The next draw of the same seed takes its place; the reason is `target_out_of_reach`, counted on its own and towards the 5 % (P-300, rule 1; decided before any scored plan existed). Every report says how often it happened, 0 included. This raises the chance to pass: such a tour could not have passed.
   `FACT`: all six D10 plans have an eligible operation for every fault (FRP §0).
4. **Stop rule (P-183 D6):** if more than **5 %** of the draws needed for the scored list are excluded or fail to
   compile, the pre-registration does not freeze; the result is reported to the user. Outcome: 30 draws needed, 30 used, each the first one of its seed; `not_plannable` 0, `compile_failure` 0, `no_eligible_fault_op` 0, `path_touches` 0, `target_out_of_reach` 0; share 0.0 (P-307). `INFERENCE`: the planner-only
   result above (0/1000 excluded) predicts few or none; in PR2, PR3 and PR4 all 32 plans compiled (`FACT`).
   **What this means for 30 trials (`FACT`, `scored_list.py` R8):** the fraction is D6-counted skips (excluded + compile failures + `no_eligible_fault_op` + `path_touches` + `target_out_of_reach`) over draws = trials + skipped draws; one skip gives 1/31 = 3.2 % (the
   list can freeze), two give 2/32 = 6.25 % (it cannot). So the rule admits **at most one** skipped draw in the whole
   list; stated before any scored draw is compiled (P-202 (2); P-278 and P-300 count within the same 5 %).
5. Compile cost (`FACT`, D28 README 3b): median 799 s per plan on 11 workers.
6. **Skipped-draw reasons (registered, P-187 N-R3-8 a):** `not_plannable` (excluded), `compile_failure`
   (`PLANNER_FAILURE`), `no_eligible_fault_op` (P-187 #13 a; counted in D6's "excluded" count, its reason still listed separately; decided, P-188 X-1 a), `path_touches` (P-278) and `target_out_of_reach` (P-300, rule 1), each counted on its own. Entry format
   `{seed, r, reason[, draw_seed]}` with draw_seed = seed + 500000 + 1000 r (P-187, format of `g4-prereview-fixes`
   `8cf86da`, `scored_list.py` R7), plus `compile` (provenance) and `evidence` (of the reason) per R10 (decided,
   P-192 NR2 a; on `main`). The verdict derives the excluded and compile-failure counts and n_draws from the
   manifest's `skipped_draws`. Counts given on the command line
   (`verdict.py --excluded/--compile-failures`) are a cross-check only; a mismatch is reported and keeps the verdict
   from being final (`verdict.pending_inputs`, `8cf86da`; `D6_COUNT_SOURCE = "manifest"` and the reason table set by
   P-187 in `b5f5058`, X-1 a in `d5db8b0`; both in PF).

### 3.4 Seeds (block decided by P-183 D3; sub-blocks decided by P-187 #12 a)
- **Scored block: 33000-33999** (sequence draws 533000-533999, +1000·r for replacements), decided by P-183 D3 after
  the unused-seed search below is **repeated and recorded** at the freeze.
  **Repeat at the freeze (P-202 (2)):** `E9_scored_g4/seed_search.py` over 33000-33999 (draw offset 500000, step 1000, `--rmax` 5; 2027-01-01; PASS; `5a8964dad03ca8f26a952702671addbb2c7db63898e6cebf0ccb83f3feba714a`; its 590 REVIEW hits were read by hand by the AI assistant that made the freeze: no record, trial list or compiled plan but the list's own uses a scored seed; offline planner runs did (D28, D29, D30, D35 and D39 over the whole block; three studies of 2026-12-24, which led to the correction in §0 item 12)), all branches, with `--ack E9_scored_g4/seed_search_ack.json` and `--own` for
  the list's own artifacts; JSON record in the freeze log. Acknowledged in advance (before the search is run): the
  two built-in uses named below (`coverage_x56_533000.json`, `tests/test_g4_criteria.py`) and the planner-only D35
  cost file `D35_stand_gate/results/gate_cost.json` (draws 533000-533999, cited in §3.1; not a simulation start).
  **Disclosed (P-226):** the search was run once on this block by mistake, on 2026-12-22, in a throwaway copy; its output was thrown away and not used. Any other STRONG hit fails the search and goes to the user; REVIEW hits are read by hand and listed in the record.
- **Sub-blocks (decided, P-187 #12 a, as amended by P-211 (a)):** clean tours 33000-33019 in trial order, all c1; fault tours 33500-33509 in the order TF1, TF1, TF2, TF2, ..., TF5, TF5, all c1 (so G4-2 33500-33501, G4-3
  33502-33503, G4-4 33504-33505, G4-5 33506-33507, G4-6 33508-33509); replacements only by §3.3's draw rule (the seed
  stays, the draw changes). §7.6 re-run trials: 33000 and 33001 (both c1).
- **Registered seed list (P-202 (2)):** the input of the list writer is the JSON that
  `scored_list.py --skeleton` prints at the list's compile commit: every seed, block, hold, fault and re-run key comes
  from the frozen constants of `scored_list.py` (R1-R9), so it is not stored as a separate file; the filler
  (`fill_scored_trials.py --seed-list`) refuses a seed list whose fixed fields differ from `scored_list.skeleton()` and
  fills only `sequence`, `plan`, `fault_op` (and `r` / `draw_seed` for a skipped draw) from the compile. The skeleton
  printed for the list is kept in the freeze log with its SHA-256.
- **Registered list:** `E9_scored_g4/scored_trials.json` is a frozen path (SHA-256 `cc990053f9c203e4286caedfed27dd4a9c48cf145dbd27823300c5a25535a27d`, `7a1307bc`). It was committed with its plans and their gaps shortly **before** the freeze commit, which does not change it. Its rules are
  `E9_scored_g4/scored_list.py` (frozen; rules R1-R9 at PF `27a0f2d`: written in `8cf86da`, parameters set by P-187
  in `b5f5058`, X-1 a in `d5db8b0`; R10 decided by P-192 NR2 a, on `main` since `6b520cf`): R1 every seed in 33000-33999 (P-183 D3); R2 the six blocks G4-1..G4-6,
  N_CLEAN = 20, n = 2
  per fault (§4); R3 and R4 every trial uses hold c1 (P-211 (a)); R5 the sub-block ranges above;
  R6 each fault op is the first eligible op (P-183 D7); R7 every skipped draw is listed with a registered reason
  (§3.3 (6)), and nothing else; R8 D6's 5 % stop rule; R9 the §7.6 re-run trials named in `selfcheck_rerun`; R10
  (review 1 NR2; decided, P-192 NR2 a; the code's stale "PROPOSAL" note was corrected in `c5edce0`, DISCREPANCIES
  D-6) every trial has an entry in a top-level
  `compile_provenance` map keyed `<exp>/<tid>` (trial fields stay `TRIAL_FIELDS`) and every skipped draw has `compile`
  and `evidence`; all share one compiler commit, the label "P-184(1) k8 minus ranks 5,6,8; carry stand gate 10 mm
  (P-188 G-1 c)" and one set of compile arguments (k 8, excluded ranks 5, 6, 8, six moves, gate 10.0 mm, plus the
  `allowed_tag` and `note` strings), and each plan's `meta` and `carry_stand_gate_mm` agree with them; R11 (P-278, P-300) the list names the one gap result of its plans, every plan in use touches nowhere and reaches every turned place, every plan replaced for that reason does not, and gaps below 5 mm need the user's row. In scored
  mode `run.py` refuses a start (first start and every resume) while a rule parameter is undecided or a rule is broken.
  At verdict time `verdict.py` re-checks the registered list (a broken rule makes the run INVALID; an undecided
  parameter keeps the verdict PROVISIONAL), and `integrity.py` makes INVALID a manifest whose `config` or
  `skipped_draws` differ from the registered file's, not only its `trials`. `FACT`: the verdict-time check runs the
  same code as the start check; it is not an independent implementation (`scored_list.py` docstring); each
  resume already compared `mode`, `trials`, `config` and `skipped_draws` with the file (`run.py:633-637` at
  `e3fa63b`).
- **Checked (2026-12-08):**
  - `docs/DECISION_LOG.md` ranges: 28100-28199 (P-174, P-180; 28124-28127 step-3 pilot; 28128-28129 3c; 28130-28134
    fault development; 28135-28144 fault pilot; 28145-28150 D10 pilot; 28151-28162 PR2 (28151-28160 run); 28163-28172 PR3; 28173-28182 PR4; the whole block is "not eligible for the G4
    pre-registered block", P-180), 29500-29699, 29800-29899 (D26), 29900-29902, 30000-30999 (G2 scored), 40000-43099
    (G3 reserved), 50000-50999 sub-blocks (G3 pilots, 50752-50791 and 50832-50871 held out).
  - `experiments/PHASE_3_G3_PREREGISTRATION.md` seed table: 100000-209999 training ranges, 40000-43999 evaluation,
    **44000-49999 G3 reserve "unassigned"** (left alone here).
  - `experiments/PHASE_3_B1_REVALIDATION_PLAN_DRAFT.md`: **31000-32999 proposed/reserved** for the B1c re-validation
    (draft, not decided; left alone here). D16 used 21000-21003. G2's random sequences used 530320-530339.
  - D28 planning draws 178000-178999 (offline symbolic draws only).
  - Text search of tracked `.md/.py/.sh/.txt` files and tracked `.json` records for 33xxx seeds (`_s33…`,
    `"seed": 33…`, ranges): none found; 533xxx: none found. Hash strings were excluded by hand. `FACT` since then:
    `results/coverage_x56_533000.json` (planner-only draws 533000-533999, `a01ce92`) and the synthetic test records of
    `tests/test_g4_criteria.py` (seeds 33000-33503, no simulation) use these numbers; neither is a simulation start.
- **Pre-freeze pilot seeds (decided, P-183 D10):** 28145-28150, not eligible for scoring. Plans compiled from draws
  528145-528150 with the allowed set, 6/6 (`a01ce92`; `D28_g4_planner/results/compiled/pilot_d10/`).
  **Since P-193 (b): development data.** 28145-28150 and every seed used in the D40/D41 analyses are development data
  and are never used in a scored run or a pre-freeze pilot again. `FACT` (read from the reports): D40 read the D10
  records and earlier development records only (`D40_pilot_rca/changes/REPORT.md` §1: dev_runs5/6, pilot_runs,
  pilot_next, pilot_tour, tour_dev6, turn_*, turn_pilot, c3; `a7d/REPORT.md`: also the F5 and TF5 drop records
  29887/29873/29874, 28134/28143/28144), all already development or fault seeds; D41 (`experiments/D41_rca_replay/`,
  committed `d9c2266`, results `97e0fbb`) replayed D10 seeds only (`FACT`, `pilot_r2/README.md` seed audit: R1
  s28148, R2 s28150, R2c s28147, R3 s28149). Later development runs on used seeds (`FACT`): D46 (`3d5f039`: 29899,
  28148), the P-194 regression (`04365de`: 29899); D42/D43/D44 are offline on committed records. D45 (P-294) and the aiming tests (P-256, P-271) used development seeds only.
- **Rounds 2 and 3 (development data):** PR2 28151-28160 (28161 and 28162 compiled, not flown), P-196, P-199, P-207; PR3 28163-28172, P-209 to P-212, P-223.
- **Round 4, the pilot of record (decided, P-277, P-281; `experiments/D67_g4_round4/DESIGN_ROUND4.md`):** label `PR4`, folder `experiments/E9_scored_g4/pilot_r4/`; ten tours, no top-up; seeds 28173 to 28182, draws 528173 to 528182, all c1, no draw replaced; 20 of the 83 releases to arm B go over the edge E_z (24.1 %, against about 28 % of the batch) (`pilot_r4/plan_check.json`, `pilot_r4/trials.json`). Rules written down before the launch: every tour counts, no finished tour is repeated or taken out, a planned stop after the first record and a resume, at most six starts; it needed two. Plans, angles, a second forecast of the twist and all gaps were committed before the first start (P-286). Its launch commit `15f7ade0` is the zero-diff base (§10 item 5).

## 4. Conditions and blocks (decided where marked)
| ID | Trials | Seeds | Kind | Scored |
|---|---|---|---|---|
| G4-1 | 20 random six-move tours, full plan, all c1 (P-183 D2 as amended by P-211 (a)) | 33000-33019 (P-187 #12 a) | clean tour | yes |
| G4-2 | TF1 x 2 (both c1, as every trial): first-attempt receiver miss at a B receive after >= 1 turn; tour continues to the end of the plan | 33500-33501 | fault | yes |
| G4-3 | TF2 x 2: receiver miss on both attempts -> SAFE_STOP, KNOWN | 33502-33503 | fault | yes |
| G4-4 | TF3 x 2: B's turn grasp at G2's two_layer depth (0.025 m) -> jam_stop | 33504-33505 | fault | yes |
| G4-5 | TF4 x 2: B opens mid-turn -> R2 | 33506-33507 | fault | yes |
| G4-6 | TF5 x 2: A opens before B closes -> drop detected (§4.1) | 33508-33509 | fault | yes |
| G4-7 | throughput: real-time factor and wall time per record | – | – | reported only |
| G4-8 | reproducibility re-run of the pre-listed trials 33000 and 33001 and of every tour lost in flight (§7.6, §7.3) | same seeds | re-run | judged as integrity |

- Fault definitions as `STEP4_FAULT_BLOCK_PROPOSAL.md` §3 and P-181 Q3, with A7d in place of A7e (P-182) and TF5's
  expected decision as restated in §4.1 (P-184). Faults are on controller targets or parameters only, never on cube
  state.
- **Fault placement (decided, P-183 D7):** each fault tour runs its own drawn six-move plan; the fault is injected at
  the first operation of the fault's kind after the first completed turn. The limit (faults early in the tour only)
  is stated with any result (§12 item 6). A draw with no such operation is skipped (§3.3 (3), P-187 #13 a).
- **Fault block sizes (decided, P-187 #11 a): n = 2 per fault (10 fault tours), both c1 since P-211 (a).** Basis (revision 2's
  sizing rule, kept as the record): n_TFk >= 2 for every fault (G2-7's n = 2 per negative case; the step-4 pilot's 2
  per fault, P-181 Q4). The rule also said: if any step-4 pilot tour fails its signal, the block is not sized and the
  failure returns to the user first. `FACT`: two pilot tours failed (28136, 28143); they went to the user and led to
  P-184; the P-184 reruns pass. Detection margins measured so far (`FACT`, D28 README; P-185 (2)): TF4 R2 0.080 s and
  0.075 s after B's opening start; TF5 A7d -1.745, +0.04 and -0.05 s from last contact (limit +0.2 s). As in G2 §4.3,
  n = 2 shows that detection works on two instances, not a detection rate.

### 4.1 Expected decisions per fault (restated for P-184; branch (ii) accepted by P-187 #10 a)
| Fault | Expected decision (robot signals only) | Label | Retry |
|---|---|---|---|
| TF1 | A2/I1 fails → one retry from H1 succeeds → tour continues to the end | – | exactly 1 at the faulted handoff |
| TF2 | A2/I1 fails twice → SAFE_STOP; A keeps the cube | KNOWN | 1 |
| TF3 | `jam_stop` (alone or with R2) → freeze, open → SAFE_STOP | UNKNOWN | 0 |
| TF4 | R2 (`jam_stop` alone fails) → SAFE_STOP | UNKNOWN | 0 |
| TF5 | (i) A7d flags the drop, either by its C2c decision after A's separation (P-198: a 0.15 s window mean < 0.11 N that is neither reversed nor rising, possibly after re-checks, or the 0.6 s fail-safe; §8) or, per P-184 (3), by its watch (any 0.15 s window mean < 0.11 N, no re-check) that stays armed until B's A2/I1 check passes → SAFE_STOP; or (ii), if (i) has not fired, B's A2/I1 check fails while A is separated (P-184 (2), reason "A2/I1 failed (A separated)") → SAFE_STOP | UNKNOWN (both) | 0 |

- TF5 latency (P-185 (2), P-187 #10 a): judged as in §5.5 against whichever rule stopped the tour; for branch (ii)
  the decision time is the failing H2_k online decision (as `analyze_faults.decision_time`).
- `FACT` (PF `27a0f2d`): `analyze_faults.py` S5 expects UNKNOWN for "A2/I1 failed (A separated)" (`90abc34`), and S1
  accepts branch (i) or (ii) (`analyze_faults.py:80-94, 360-372` at PF); `criteria.py` sets `TF5_EXPECTED_RESTATED`
  (rules A7d and "A2/I1 failed (A separated)", `criteria.py:176-181`) and judges `tf5_latency` against whichever rule
  stopped the tour (`:1128-1192`), with synthetic branch-(ii) tests (`b304ab6`, P-187 #10 a). No recorded tour has
  stopped by branch (ii) (FRP §0), so only synthetic records exercise it.
- **The D42 stops are not expected decisions of any fault** (`FACT`, `criteria.py` and `analyze_faults.py` at
  `aea37cc`, P-195 registration): "carry/transit start discontinuity" (KNOWN) and "carry loss suspected" (UNKNOWN)
  occur only at a carry or transit, which is never a fault op, so in a fault tour they fail 5.1 ops-recorded and S1;
  "A2/I1 failed (A empty)" (UNKNOWN) is its own rule in `analyze_faults.stop_rules`, neither TF2's A2/I1 stop (A
  keeps the cube) nor TF5 branch (ii), so it fails S1 of every fault.
- **TF5 under C2c** (`INFERENCE` from P-198's disclosed limit): a TF5 drop whose first window is reversed or rising
  is re-checked, which delays the decision by 0.15 s per re-check, up to the 0.6 s fail-safe; TF5's latency is still
  judged against last contact + 0.2 s (§5.5), so such a delay can fail it. The 28143-type partial-load TF5 drop is
  not detected by C2c's window and relies on branch (ii) or the watch; in D45 the watch stopped all five one-layer early releases (§0.17 (d)). The more patient drop check does not act here: arm B is open, and it waits only while arm B's fingers stand at a cube's width (`INFERENCE`).

## 5. Criteria (stated before any scored data; `PROPOSAL`)
The worker records raw values; the independent verdict script (`criteria.py`, §7.5) judges every criterion from them with its own copy of the limits. Turn angle, drift, cubie penetration, twist and slip are measured once, by the executor; the script reads these stored values and does not measure them again (§12 item 25). **A trial passes only if all apply.** Zero tolerance wherever G2 used it.

### 5.1 Integrity (every trial; as G2 §4.1)
- no harness exception, numerical failure, edit-audit violation (`audit_violations` empty), or model-audit finding
  (no actuator of any transmission, tendon, equality constraint or gravity compensation acting on a cube body);
- magnets: `magnets.steps` > 0, `steps_without_magnet_force` = 0, `steps` = `sim_steps` = round(sim_time / 0.0005);
  largest near-pair tilt <= 5°; no near perpendicular pair. (`FACT`: 3c records 0 steps without force, tilt 2.39° and
  1.76°; `criteria.py` judges these.)
- the cube is solved at t0; the start contacts and pre-t0 checks pass (G2's stand-drop shift <= 1 mm, t0 offset <= 3
  mm; these are the `void_reasons` of `fresh_run.py:39`). **A failed pre-t0 check fails the trial (decided, P-183
  D5, as G2).**
- every planned operation is recorded, or the record shows an online stop that the fault rules allow.
- `FACT`: `sim_time_s`, `model_audit`, `t0_solved`, `t0_observed_state` and `numerical_failures` are record fields
  since the P-185 (1) merge (`de6b231`), present in the verification record 29899 (`460cec1`). `criteria.py`
  (`ff6148d`) judges `t0_observed_state` == solved and an empty `numerical_failures`. An absent field is
  NOT_CHECKABLE and fails the record (missing is never a pass). An absent `online_decisions`, or no A7d entry
  (`A7d_log` and `handoff_logs[*].A7d`) in a record with a completed handoff, is NOT_CHECKABLE for the §8 consistency
  checks and the clean-tour A7d check (addendum R3-67). `FACT`: not so at PF `27a0f2d` (`criteria.py` reads
  `rec.get("online_decisions") or []`, so an absent field passes; review 1 NB2 item 1); fixed on branch
  `g4-review1-verdict` (`2bbb0b5`), on `main` since `6b520cf` (`FACT`: `criteria.online_decisions_missing`,
  `a7d_entries_missing`). Checked on the six D10 records (`FACT`, read 2026-12-30): all six carry `online_decisions` as a list and an `A7d_log`.
- **D42 and C2c fields in scored records (decided, P-197 (1)):** a scored record (`scored: true`) that carries none
  of the D42 fields (`carry_logs`, `online_rules` `carry_loss` / `start_guard_rad` / `a_empty_mm`, or a D42 stop
  reason) fails: NOT_CHECKABLE under "8 thresholds" (missing fails, as for other scored fields). Smoke records and the
  D10 pilot records (written without them) are judged as before. A record that carries any D42 field must carry all
  three settings, a `carry_logs` entry with its start guard (and, if the guard let it move, its carry-rule entry) for
  every executed carry and a start guard for every executed A receive (P-195 registration; `FACT`,
  `criteria.d42_record`, `d42_online_failures`). **Decided (O-3 A, P-202 (2); P-197 (1)'s rule extended):** a scored record without `online_rules["A7d_c2c"]` = [2.5, 0.6] fails NOT_CHECKABLE under "8
  thresholds", and every A7d release of a C2c record must carry its `windows` (`FACT`, code since P-198:
  `criteria.thresholds_in_force`, `_a7d_c2c_failures`).
  `FACT` (D42 `d10_rejudge.json`): the six D10 records give the same verdict, failures and reasons with and without the
  D42 registration (no D10 record is a D42 record).
- **Aiming and the more patient drop check (P-277):** a scored record must name both with their registered values: `online_rules["aim"]` = the SHA-256 of the fixed numbers, `online_rules["A7d_fingers"]` = true, and for every receive before a half turn the angle that the plan gives, worked out again by the judge's own program (`aim_check.py`), none larger than 1.0 degree. A record without them, or with another angle, fails under "8 thresholds".

### 5.2 Every turn (G2 §4.1 per-move table, applied in the tour)
| Check | Limit | Source |
|---|---|---|
| Oracle: observed move = commanded; state = symbolic expectation | exact | G2; recomputed by `criteria.py` (not `ok_oracle`): observed vs commanded move, and the turn's recorded `observed_state` (P-185 (1)) vs solved + the observed moves of all turns so far (cube_logic); absent or None state fails |
| Turn error | <= 2° | G2 |
| Non-target drift | <= 1° | G2 |
| Cubie-cubie penetration | <= 0.5 mm | G2 |
| Causality; drive impulse sign | as G2 | G2; raw `t_tip_force_s`, `t_layer_motion_rel_core_s`, `drive_impulse_Nms` |
| Roll-back rotation <= 1° and state unchanged | as G2 | G2 |
| Contacts: non-fingertip robot-cube, arm-arm, robot-table, robot-stand, robot-block, cube-stand | none | G2 |
| Core slip relative to arm A's gripper | <= 1 mm | G2; judged by `criteria.py` (missing from `seq_tour`'s `ok_all`, §11 item 3) |
| Core rotation relative to arm A's gripper | <= 2.0° (`CORE_ROT_MOVE_DEG`) | G2; unchanged by D1 |
| Guard stop (`jam_stop`) or R2 in a clean tour | none | P-181 |

- `FACT` (D31, `04a9baf`; D28 README corrected in `460cec1`): the largest per-turn core slip over the 50 clean
  development tour turns (turn_dev3/4, turn_pilot, 3c) is 0.262 mm; G2's scored maximum is 0.260 mm; limit 1 mm. The
  earlier "0.32 mm over 56 turns" included two guard-stopped `turn_dev1` turns. The per-move core-slip and
  core-rotation limits apply to turns only; carries are covered by §5.3.
- Applies to every turn of a clean tour, to the turns after the fault in a TF1 tour (S6), and to the turns before the
  fault in every fault tour (decided, P-187 #9 a); a failure there fails the fault trial. `FACT` (FRP §0): the 19
  committed fault records have one pre-fault turn each and none fails a §5.2 check apart from the P-185 state field
  they predate. (`criteria.py` `FAULT_PREFAULT_TURNS_JUDGED = True`: set by P-187 in `b304ab6`, PF.)

### 5.3 Every handoff and reorient (`PROPOSAL`, from HD §2.2/§6.4 and P-169)
- support continuity: 0 unsupported steps in every phase (`unsupported_steps_total` = 0, `first_unsupported_t` null);
- no judged contact in any phase (integer contact counts zero), cubie penetration <= 0.5 mm;
- online decisions: A2/I1 retries at most 1 per handoff and 3 per tour. **In clean tours (decided, P-183 D4 (a)):** a
  successful A2/I1 retry is allowed and reported as a possible false alarm; the tour must still pass every other
  criterion;
- no A7d drop decision and no SAFE_STOP in a clean tour (either fails it); this includes C2c's fail-safe drop (§8)
  and the D42 stops "carry/transit start discontinuity", "carry loss suspected" and "A2/I1 failed (A empty)"
  (P-195; `FACT`, `criteria.py`: every SAFE_STOP fails 5.1 ops-recorded and 5.4 safe-stop in a clean tour). An A7d
  re-check that ends "ok" is not a drop decision; re-checks are counted and reported (§8);
- cube pose change relative to the receiver <= 1 mm / 2° per handoff (HD §6.4 signal 1). **Judged (P-183 D8, P-186
  (4), P-187 N-R3-1 b, P-188 D-2 a, P-191)** in clean tours, in the handoffs of TF1 tours named below, and in the
  handoffs of TF2-TF5 tours completed before the faulted operation (judged under §5.3, below; scope confirmed by
  P-191). `FACT`: records
  since the P-185 merge carry `phase_end_core_pose` (§7.1). `E9_scored_g4/handoff_pose.py` and, independently,
  `criteria.py` (`handoff_pose_changes`) compute the change from it, from the end of the receiver's last close attempt to the end of
  the settle, in the receiver's frame. They agree on 29899 c1 (5/5 handoffs 0.019-0.038 mm, 0.06-0.61°; `e3f58f0`,
  `460cec1`). D8's condition "checked on all recorded clean tours with the field" was checked on every committed clean
  record with `phase_end_core_pose`: the six D10 pilot tours (`FACT`, `d10_pilot_final.md` section a: gate PASS,
  60 judged handoffs PASS, 0 FAIL, max 0.330 mm / 0.534°; 4 handoffs not completed in the four stopped tours, status
  NOT_CHECKABLE and not judged; at `e3fa63b` `JUDGE_HANDOFF_POSE` is None, so D36 read the gate from the judged
  values), the pre-freeze pilot of record, PR4 (166 handoffs: PASS 166 / FAIL 0 / NOT_CHECKABLE 0; max 0.239 mm / 0.73° (limits 1.0 mm / 2.0°; D36 section a, JUDGED gate PASS over 166 judged handoffs, 0 not completed and not judged; run at `15f7ade+smoke`)) and the P-185 verification prefixes
  (`460cec1`: 29899 c1 and 28129 straddle; `FACT`: both carry the field, 58 and 60 phase entries, 5 handoffs each; D36's
  example report on them (`1f41221`, `example_p185_regress.md`) gives 10/10 PASS, 0 NOT_CHECKABLE, max 0.262 mm /
  0.608°). A D10 NOT_CHECKABLE is a mechanical fault to be fixed and the pilot rerun; a D10 FAIL goes back to the user
  (P-186 (4); `INFERENCE`: the same consequence applied to every later round; whether a
  NOT_CHECKABLE that only marks a handoff not completed because the tour had stopped counts under this rule is not
  stated by P-186 or P-193). (`criteria.py` `JUDGE_HANDOFF_POSE = True`, set in `8cf86da`, PF.) Segment totals are
  reported only (D8).
- In a TF1 tour (S6; P-187 N-R3-1 b, which extends P-186 (4)) §5.3 applies to every completed handoff, the pre-fault
  handoffs included; the faulted handoff's retry count is judged by S1/S2, and its pose change is judged on the
  successful retry (window from the end of the last close attempt, `H2_k#n`), so the failed attempt is outside it.
  `FACT` (PF `27a0f2d`; `b304ab6`, with a test): `criteria.handoffs_judged_for_pose` selects every completed handoff
  of a TF1 tour, the faulted one included, and `handoff_pose_changes` starts the window at the end of the last close
  attempt (`criteria.py:822-860`).
- **In TF2-TF5 tours (decided, P-188 D-2 a)** every handoff and reorient completed before the faulted operation (op
  index below the fault op index) is judged under §5.3 (support, contacts, retries), as the pre-fault turns are under
  §5.2 (P-187 #9 a); a failure there fails the trial. The faulted operation itself stays under S1-S6 (§5.5). Without
  this, a robot-stand contact before the fault would pass (edge 6's failure mode; open-decisions brief §2.2).
  **Scope (decided, P-191):** "judged under §5.3" includes the per-handoff pose criterion (D8): every completed
  handoff before the fault op is pose-judged, as in a clean tour; the faulted op and later ops are not. Together with
  P-186 (4) and P-187 N-R3-1 b, every completed handoff that precedes a fault, and every handoff of clean and TF1
  tours, is pose-judged. `FACT` (PF; `cda7de9`, merged in `fc2748b`): `criteria.fault_criteria` judges the ops before
  the fault op (`FAULT_PREFAULT_HANDOFFS_JUDGED = True`, `prefault_handoff_failures`), their pose included, and
  `handoff_pose.py` selects the same handoffs (`handoff_pose.py:89-90, 252`), with tests.
  `FACT` (addendum R3-57): penetration was already judged in every phase of a fault tour, contacts only via S6 (TF1).
- a reorient passes when it completes with no judged contact and no unsupported steps in its phases (the 3c rule;
  there is no per-reorient oracle, but the next turn's oracle and the final state check that no layer moved).
- **carry displacement (reported, P-187 N-R3-2 A):** per carry, the core's displacement in A's gripper frame (D31
  metric: max over C1_park/C2_carry/C3_unpark of |p_A(t) - p_A(start of C1_park)|, trace columns 7-9), its end vector,
  its rotation from `phase_end_core_pose`, and the holding-segment total; **RCA trigger:** a post-carry static drift
  (end of C2_carry to B's first fingertip contact) > 0.10 mm requires a trace RCA, reported with the result before any
  G4 claim; it is not a pass/fail criterion and the verdict does not change. `FACT` (D32): carries 0.77-1.83 mm at the
  end, segment maximum 2.71 mm (28128, carries 4+5), post-carry static drift 0.001-0.043 mm (40 clean carries); A2
  first attempt 23/23 after a carry; next handoff's pose change vs B 0.010-0.116 mm. G2's per-move 1 mm core-slip limit
  is not applied to carries. D10 pilot (`FACT`, P-193; `d10_pilot_final.md` section e): the RCA trigger fired once,
  s28149 carry 3 (11.0 mm, the cube on the floor); its trace RCA is D40 `carry_s28149/REPORT.md` (`14ae883`: compiler
  wrap defect, §0.16). Pilot of record, PR4: 47 carries; per-carry displacement (D31 metric) 1.004-1.847 mm, end max 1.846 mm; holding-segment maximum 3.119 mm; post-carry static drift max 0.047 mm against the 0.10 mm trigger: 0 trip(s). `FACT` (PF; `b304ab6`):
  `verdict.entries` loads the trace of every clean and TF1 record and computes `criteria.carry_report`
  (`CARRY_RCA_TRIGGER_MM = 0.10`; `verdict.py:114-131` at PF), reported only; a trip is listed as "RCA REQUIRED" in the
  verdict report.
- **carry safety (online since P-195; not a §5.3 pass/fail item by itself):** each carry and A receive transit starts
  through the P2 start guard and each carry is watched by the P4 carry-loss rule (§8); a fired rule is a SAFE_STOP
  (fails a clean tour, above). A carry whose audit (support, contacts, cubie penetration over its phases) fails
  without the rule firing is recorded in `missed_detections` (P-195), which fails a clean tour under §5.4. The §8
  consistency of every recorded guard and carry-rule decision is judged under "8 thresholds" (§5.1, P-197).

### 5.4 Tour level (clean tours)
- all planned operations completed; no SAFE_STOP; no missed detection (`missed_detections` empty; since P-195 it
  also holds carry audits that failed with the carry-loss rule silent);
- final state valid and equal to the symbolic application of the drawn sequence, recomputed by the verdict script from
  the move string (not only the executor's `state_matches_expected`): both the state from the observed moves and the
  recorded `final_observed_state` (P-185 (1)) must equal it;
- every cubie's misalignment at the end <= 4° (`residual_end_max_deg`; G2's end limit). `FACT`: 3c 0.44° and 0.78°;
- reported, not judged: world offset per stage (no criterion registered, D26 README step-3 pilot), dev3 log-only
  fires, A3 realignment, hanging-layer measures (HD §2.4), per-handoff time and retries, real-time factor; carry
  displacement per carry and per holding segment, with the RCA-trigger value (§5.3; D32).
- G2's trial-level totals (core slip 2 mm, rotation 2° relative to arm A) do not carry over: the cube changes holder.
  Reported per holding segment (D8). `FACT` (D32): one development segment reached 2.71 mm (two consecutive carries,
  28128); all other recorded segments 0.98-1.43 mm.

### 5.5 Fault tours (signals of `STEP4_FAULT_BLOCK_PROPOSAL.md` §4; scored verdict by `criteria.py`)
- S1 decision: the expected decision (§4.1) made by the named robot-signal rule at the faulted operation, confirmed
  by the audit; TF4 must be stopped by R2 (`jam_stop` alone fails), TF3 passes on `jam_stop` (alone or with R2); TF5
  passes on branch (i) or branch (ii) (P-187 #10 a);
- S2 bounded: <= 1 retry per handoff, <= 3 per tour; after a SAFE_STOP only the stopped operation's retreat and one
  SAFE_STOP settle follow;
- S3 no reset: `audit_violations` empty (plus §5.1);
- S4 holding: 0 unsupported steps after the decision and in SAFE_STOP (TF5 exempt);
- S5 state label: KNOWN only for a TF2-type A2/I1 stop with `state_matches_expected` true; UNKNOWN when `jam_stop`,
  R2 or A7d fired, and for "A2/I1 failed (A separated)" (P-184 (2)); the registered labels of the D42 stops are
  "carry/transit start discontinuity" KNOWN, "carry loss suspected" UNKNOWN, "A2/I1 failed (A empty)" UNKNOWN
  (P-195; checked under "8 thresholds"), but none of them is an expected fault decision, so each fails S1 (§4.1);
- S6 (TF1): exactly one retry at the faulted handoff; every handoff, turn and reorient of the tour (before and after
  the fault) passes §5.2-§5.4, with the faulted handoff's retry allowed and its pose judged as §5.3 states (P-187
  N-R3-1 b); a retry at any other handoff of a TF1 tour fails S6 (decided, P-188 D-1 a, as coded:
  `analyze_faults.py` `no_retry_elsewhere` and `rec_retries_eq_1`; no code change). **Disclosed:** TF1 is therefore
  stricter than a clean tour, where a successful retry is allowed and reported (P-183 D4 (a)); the stricter rule can
  only lower P(PASS) (open-decisions brief §2.1);
- integrity §5.1 for all; cubie penetration <= 0.5 mm judged (`analyze_faults.py` reports it only);
- **TF5 latency, judged (P-185 (2), P-187 #10 a):** the stopping decision, whichever rule made it (A7d, branch (i), or
  the failing H2_k A2/I1 decision, branch (ii)), must come no later than last contact + 0.2 s (HD). Last contact = the
  first trace time after `first_unsupported_t` from which all four fingertip forces stay below 0.05 N for 0.1 s. A
  decision before last contact passes. A missing trace, decision, `first_unsupported_t` or last-contact time makes the
  item NOT_CHECKABLE, which fails the trial. **One exception (P-295, user, 2026-12-30):** if no last contact exists and
  the last trace sample, at or after the decision, still has a fingertip force of at least 0.05 N on the cube, the stop
  counts as in time, without a latency. **Disclosed: made after a result was seen** (D45 trial A11, unscored, P-294: the
  robot had stopped, the cube ended against arm B's finger). It needs a whole recording (finite values, begun before the
  support loss, no more than one row missing in a place). The time from the support loss to the decision has no limit,
  with or without the exception (D45: up to 2.9 s, the cube lying on a finger); it is reported. **Disclosed:** this reference was chosen after seeing 28134/28143/28144
  (§0.8). `FACT` (`analyze_faults.py` and `criteria.py`, committed in `ff6148d`): both implement it for A7d,
  `criteria.py` with its own copies of 0.05 N, 0.1 s and 0.2 s; on the P-184 records they give -1.745 s (28134),
  +0.04 s (28143) and -0.05 s (28144). Branch (ii) in S1 and in `tf5_latency`: §4.1, §10 item 9. **Under C2c
  (P-198)** the A7d decision time is the end of the window that decided (after any re-checks), or the fail-safe time;
  `FACT` (`criteria.py` at `aea37cc`): `tf5_latency` reads the A7d entry's `t_decision`, which
  `_a7d_c2c_failures` requires to equal the last window's end. The 0.2 s limit and its last-contact reference are
  unchanged; a re-check delays a TF5 decision by 0.15 s each (§4.1).
- **Release check (all tours):** A release whose parting of arm A's fingers was never seen has decided nothing; the record is NOT_CHECKABLE and fails (P-300, rule 3). It was seen in all 83 releases of round 4 and in every release of D45.
- reported only: TF5's latency from the first unsupported step (0.98, 2.58, 0.204 s on the same records); TF3's
  `jam_stop` time from TURN start; TF4's R2 time from B's opening.
- `FACT` (code): `analyze_faults.py` S1 (TF3/TF4 "audit confirms turn failed") and S6 (later turns) read the stored
  `ok_oracle`/`ok_all` flags. `criteria.py` (`fault_signals`) replaces both checks by raw recomputation; the scored
  verdict is `criteria.py`'s (§7.5), `analyze_faults.py` remains the development checker.

### 5.6 Verdict (as G2 §4.4)
- **INVALID**: any G2 §4.4 cause (no manifest, unparsable record, ledger mismatch, unlogged or foreign files, any
  `*.json.tmp`, inconsistent start log, frozen path differing from the manifest commit or dirty, trial list differing
  from the registered list, artifact SHA-256 mismatch incl. every compiled plan, record metadata mismatch), plus a reproducibility re-run with another result (§7.6; a re-run that our own program broke off is NOT PASSED instead, §7.3); a manifest `config` or `skipped_draws` differing from the registered list's, or
  a registered list breaking a decided rule of §3.4; a record whose `fault` (`id`, `op`) differs from its manifest
  entry's `fault` / `fault_op`, whose `ops` differ from the hashed plan's operations, or whose `plan` does not name the
  manifest plan; a record whose kind (clean or fault id) does not match its registered block. A program error after the first step is a failing record in a clean tour and in a fault tour alike: the run is then NOT PASSED, not INVALID (P-300, rule 2). Until 2026-12-30 the text of §7.3 and the program disagreed for fault tours, because such a record names no fault to compare with the registered one. `FACT`: these binding
  checks are `integrity.binding_problems` (record ops compared in seq_tour's `op[:move]` encoding) and the block/kind
  check in `criteria.aggregate`, on `g4-prereview-fixes` (`8cf86da`, pre-review B2, with tamper tests).
- G2's further cause "stored pass differing from the independent recomputation" does not apply (decided, P-187 #7
  a): the runner stores no pass, and `verdict.py` judges by `criteria.py` alone; the second judge is a program of its own (below). A record that carries a `pass` key is
  INVALID (guard against a verdict that comes from the run itself; `criteria.py` `STORED_PASS_RULE = "invalid_if_present"`, mechanism
  `8cf86da`, value `b304ab6`, PF).
- **INCOMPLETE**: a manifest trial without a record; after the last allowed start, NOT PASSED. **Exception (decided,
  P-192 NR1 a):** a scored run that stops (start cap or abandonment; since rule 6 of P-300 the 120 hours stop nothing) after one or more scored records
  have failed is **NOT PASSED**, final once every other pending input is resolved; the missing records are reported.
  `FACT` (`main` `aea37cc`; `g4-review1-verdict` `2bbb0b5`, merged): `criteria.FAILED_WHILE_INCOMPLETE_RULE =
  "not_passed"`; `criteria.aggregate` reports the case as `failed_while_incomplete` (failed and missing trials) and
  sets NOT PASSED. The code gives NOT PASSED as soon as a judged scored record fails while a trial lacks a record
  (PASS is then unreachable); since `c5edce0` `verdict.py` keeps that
  NOT PASSED non-final (pending input `run_stopped`, so PROVISIONAL) until the run has stopped: the start cap is used
  (read from `STARTS.txt`) or the operator states the stop with `--run-stopped abandoned`, recorded in
  the verdict. **Decided (F2, P-202 (2)):** a scored run that stops (abandonment, stated with `--run-stopped`) with trials lacking a record and **no** failed record is **NOT PASSED**, final once
  every other pending input is resolved; the missing records are reported, and no pass rate is reported for it
  (`verdict.py` `stopped_incomplete`, in the freeze commit). The verdict of record is the
  **first** verdict run after the run has stopped with no pending input (decided, F3, P-202 (2));
  the report lists every file in `verdict_runs/` with its status, inputs and flags, and two runs after the stop with
  the same inputs and different statuses are reported and make the result INVALID pending review. (Before NR1, at PF `27a0f2d`, INCOMPLETE took precedence over a failing record, so such a run was not
  final until six starts were used; review 1 NR1.)
- **PASS**: every scored trial passes (zero tolerance), at both judges (below).
- **NOT PASSED**: otherwise; also every disagreement of the two judges (below) and what rule 6 of P-300 ends (§7.3).
- **RERUN_REQUIRED (not a verdict):** the verdict driver runs the integrity checks twice; if they disagree, no verdict
  is given and the driver is run again (§7.4, "a file-read INVALID must reproduce", as G2 §6).
- **PROVISIONAL:** a verdict is final only in scored mode, with `run.py` `FROZEN = True`, no TBD constant left in
  `criteria.py` and the driver's list of pending inputs empty; any other verdict is labelled PROVISIONAL. One exception: a NOT PASSED by rule 6 of P-300 (§7.3) is final by itself and waits for no input. A scored run that passes every record but is not final reads INCOMPLETE, never PASS. A smoke run
  (the D10 pilot) is never a G4 verdict. Each pending input clears only on its own condition
  (`verdict.pending_inputs`, `g4-prereview-fixes` `8cf86da`, pre-review B1): `list_rules` when no `scored_list.py`
  parameter is undecided (§3.4); `plan_counts` when the D6 counts come from the manifest's registered `skipped_draws`
  (§3.3 (6)) and agree with any command-line counts; `selfcheck` when every registered re-run key has an identical
  full-mode result (§7.6). The stored-pass guard (above) and the failure-reason table (§7.1, Appendix A) are
  `criteria.py` constants (`STORED_PASS_RULE`, `FAILURE_REASON_TABLE`, set by P-187 in `b304ab6`; `FACT`: at PF
  `criteria.TBD` has no constant left at None). A test drives a complete, frozen, fully decided synthetic run to `final:
  true`
  (`tests/test_g4_verdict.py`, `8cf86da`).
- **Two judges, one word.** Two programs judge the scored run: `verdict.py` with `criteria.py`, and `tools/verify_g4.py`, written apart from them (P-300, rule 4). `verdict.py` asks the second judge itself, in a process of its own, on the same files and against its own judgement of every tour, and writes both words and the checksums of all programs and record lists into its report. **PASS** only if both say PASS and agree on every tour: pass or fail, first failing criterion, all failing criteria (`verify_g4.py --compare`, exit 0). **If the second judge says NOT PASSED or INVALID, or differs on one single tour, the run is NOT PASSED.** If it gives no result (a file missing, records not committed), there is no verdict yet. **INVALID** is the word of `verdict.py`, which alone checks the re-runs (§7.6) and the rules of the list (§3.4); an end by our own program (§7.3) comes before it. Both judges are frozen: neither is changed for this run. If one of them is shown to be wrong, the report gives both readings and the cause, the result stays as it is, and what follows is a new decision of the user. **What their agreement does not show:** both read the same stored measurements. Turn angle, drift, twist, slip and penetration are measured once, by the program that flies the tour; if that measuring is wrong, both judges are wrong together (§12 item 25).
- **Reported:** one-sided 95 % Clopper-Pearson upper bound on the per-tour failure rate of G4-1 (G2's form:
  `E8_scored_g2/G2_REPORT.md` reports 0/100 as 3.0 %); per-turn and per-handoff maxima; the excluded and
  compile-failure counts; G4-7; the failure reason of every failing record (§7.1, report only); every plan replaced and why (§3.3), every interruption (§7.3), which rule stopped each fault tour, whether it was the watch (§0.17 (d)), and the two limits of the maker that are not kept, with both numbers (§5.7, P-303 (2)).

### 5.7 The words for a pass (P-282, P-211 (b))
- **Pass sentence, approved word for word (P-282):** "G4 passed in simulation: 20 of 20 clean tours and 10 of 10 fault tours. A clean tour has six random moves. Every grip in a handoff holds one layer only; this was narrowed after the second practice round. The third practice round was called the last, and it passed; after it two things were added, and a fourth round was flown: arm A aims, and the drop check is more patient. Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot; it is meant to make the twist during a half turn smaller, it does not make the cube lie straighter. A real robot would have to measure these angles itself; that has not been shown."
- **Scope phrase of every pass statement in one line** (sign-off line of `docs/VALIDATION_PLAN.md`, log row of the pass, README and status files, title and summary of the report): "(c1 one-layer receives only, narrowed after PR2; arm A aims by fixed angles from earlier simulation runs, not measured by a robot; aiming and a more patient drop check were added after PR3)" (approved word for word with the rest of the page: P-303 (1))
- **Short form for a passing mention:** "arm A aims by fixed angles from earlier simulation runs, not measured by a robot".
- **Every report of a result states both numbers (P-303 (2)):** arm A's joint 2 goes to 120 degrees instead of the 116 of the maker's data sheet, and arm B's wrist turns at up to 565 degrees per second instead of 180. Beside them stands in how many carries and tours of the 30 scored plans joint 2 goes beyond 116 degrees and how far (§12 item 22), and, once the tours have been flown, in how many turns the wrist turned back faster than 180 degrees per second (§12 item 23).
- With every statement: what the number of tours allows (0 of 20 still fits a failure rate of up to 13.9 % per clean tour, one-sided 95 %), and the limitations of §12.
- **What nobody may write about a result:** "no false alarm ever happened", "the robot measures", "the cube lies straighter", "aiming was shown to prevent failures", "the drop check was shown to work in the practice round", or any rate for real robots.

## 6. Sample size and compute
**Basis (`FACT`):**
- measured wall per full six-move tour: 134-135 min (3c, two tours in parallel, 10 handoffs each);
  `D26_handoff_pilot` step-3 pilot 95-102 min (fixed tour, two at a time); D10 pilot (one at a time, 6 tours;
  `FACT`, `d10_pilot_final.md` section c): 1746-9320 s per tour, 8.95 h in total, against 8820-11820 s modelled for
  all planned ops; four tours stopped early, so only s28145 (9099 s) and s28146 (9320 s) are full-tour times;
  pilot of record, PR4 (one at a time, beside other work; the laptop slept at least twice):
  10 tours, measured wall 108-128 min per tour (19.7 h in all); D28 model 166-197 min per plan (30.0 h for the 10 plans); measured / model 0.59-0.75;
- wall model (`INFERENCE`, D28 README: 375 s per handoff or reorient, 470 s per turn): with rank 8 excluded (G-1 c;
  17.26 handoffs, 5.22 reorients, 6 turns): 375 s × (17.262 + 5.216) + 470 s × 6 = 11,249 s, about 187 min per tour
  (D35 §4 (a): 3.125 modelled h per draw, +0.21 h against rank 8 kept, where the means 14.57 / 5.87 gave about 175
  min); the earlier figure (mean 163 min, range 128-191 min) was over the 100 compiled plans with edges 5 and 6;
- runs one at a time since 2026-12-08 for memory (`logs/s4_faults_seq.sh`); the laptop is shared with another project
  whose WSL jobs keep running (P-185 (3)); G2 pilot 4 had ENOMEM retries with other WSL jobs (G2 §6); the fault pilot
  was stopped once by Claude Code's memory-pressure reaper (D28 README);
- P-168 R-5 caps classical G4 pilots and RCA at about 5 compute days. **Cap for the D10 pilot plus the scored run
  (P-187 #18 a, amended by P-300, rule 6, before the freeze): 120 h of wall time including resumes**, a
  machine-time trigger, not a target and never a result: when it is exceeded the user is told the hours only, and the
  run continues (below).
  `INFERENCE` (brief §1, updated for G-1 c): about 99 h modelled (D10 about 16.6 h; clean block about 62 h with rank 8
  excluded, about 58 h with it kept; faults about 14 h; re-runs about 6 h). The planned-fault tours (about 4 h, §0 item 15), the scored compile, the freeze selfcheck and the D-5 slow tests are outside the cap (open-decisions brief
  §4). `FACT`: D10 used 8.95 h wall. **Decided (O-5 A, P-202 (2), as P-187 #18 a reads):** only the D10 pilot and the scored run count against the cap; practice rounds 2, 3 and 4, the aiming tests, the replays and regressions, D45 and the planned-fault tours are reported with their wall time but not counted. `run.py` `COMPUTE_CAP_H` = 120.0, `D10_COMPUTE_H` = 8.95 (in the freeze commit), `compute_line`: a scored start logs "compute used" = `D10_COMPUTE_H` plus the summed `wall_s` of the
  run's records over all starts (tours lost to an interruption and time between tours are not counted, so a lower
  bound) against 120 h, at the start and after each record; above the cap the line reads REPORT-AND-CONTINUE: the
  operator tells the user the hours used, never a per-tour result, and the run continues to 30 tours (and the §7.6
  re-runs), without an exception (P-300, rule 6); the runner does not stop itself. Only a real stop with tours missing is stated to the verdict (`--run-stopped abandoned`, F2); where rule 6 of P-300 ends the run, `--failed-by-rule` (§7.3). With the result, the report also gives the elapsed time
  from the first STARTS line to the last record (reported only). Budget left for the scored run: the cap minus D10's
  8.95 h of record wall time, against about 82 h modelled. From the hours of PR4 (1.8 to 2.1 per whole tour) about 50 to 55 h, with D10's 8.95 h about 60 (`INFERENCE`).

**How likely is it that no turn goes above the limit?** For today's robot it was reckoned twice before round 4. The root cause page has about 3 in 4 (`experiments/D66_deep_rca/RCA_G4.md`, branch `g4-deep-rca`: 25 % for at least one such turn, 95 % range 0 to 74). Its second reader has, and this text uses, about **2 in 3** (0.68; 10 to 90 % range 0.34 to 0.97; `docs/REVIEW_RCA_G4_2026-12-27.md` section 2, branch `g4-decision-audit`, `67825e1b`; today's angle numbers), and by simple counting **about 1 in 4** (0.23, from 1 of 27). It was reckoned for 38.4 half turns; the 0.82 for round 4 in the same table, told to the user as "about 8 of 10" (P-281), was for 16. It counts the turn above the limit in the tour that is known to fail (887114, §12 item 19; one of the 27 half turns used); without that tour the page reckons 0.82 instead of 0.55 for round 4 and the scored run together. It covers this one danger only and is therefore **not** the chance to pass, which is lower. Since then round 4 had 0 of 27 aimed half turns above the limit; the curve was not fitted again. By simple counting it is now about 1 in 2 (`INFERENCE`: (53/54) to the power of 38.4 = 0.49). A NOT PASSED is the result of G4 and is reported as such (P-188 D-6). **Counted in the scored plans (2026-12-31):** 53 half turns, not all of them flown. If every planned fault stops its tour as planned, **exactly 37** are flown without a fault of their own: 34 that arm A aims at (31 in the clean tours) and 3 that it does not (§12 item 34). The "some 38" of §12 item 19 was the forecast from before the plans. The counting gives about 1 in 2 for these 34, too (`INFERENCE`: (53/54) to the power of 34 = 0.53).

**Zero-failure design:** PASS requires 0 failures in N_clean tours. With 0/N the one-sided 95 % upper bound on the
per-tour failure rate is 1 − 0.05^(1/N) (rule of three: 3/N). Per-turn and per-handoff bounds would assume
independence that tours do not have (shared cube, shared start, one F/T guard-noise stream, §11 item 9); they are
reported as descriptive counts only.

| Option | N_clean | Upper bound 0/N (rule of 3) |
|---|---|---|
| A | 10 | 25.9 % (30 %) |
| **B (decided, P-183 D2; all c1 since P-211 (a))** | **20** | **13.9 % (15 %)** |
| C | 30 | 9.5 % (10 %) |

- `INFERENCE`: with an independent per-tour failure probability p over the 30 scored tours (20 clean + 10 fault,
  P-187 #11 a), P(PASS) = (1 - p)^30: 0.74 at p = 1 %, 0.40 at 3 %, 0.21 at 5 %. What was reckoned for the robot of round 3 (P-227): a twist above 2.0 degrees in at least one of 20 clean tours about 1 in 2 (15 to 80 % fits the data), a false stop of the drop check in at least one of them about 23 % (0 to 53 %). Both changes after round 3 were made to lower these two numbers; by how much they do is not known.
- **After a scored NOT PASSED (decided, P-188 D-6 a):** it is the G4 result, reported in full and kept as a negative
  result; failure RCA on the scored records is for diagnosis only; G4 stays unsigned. Any re-attempt is the user's
  call and needs a new revision, review rounds and a freeze; a new pilot only if controller paths change (as P-187
  N-R3-6 a); a fresh seed sub-block inside 33000-33999, registered before the run and never compiled for scoring or
  simulated; and every attempt and its verdict reported, with no best-of selection. The scored seeds of a NOT PASSED
  run are not re-run after a fix (they are no longer held out). This extends §7.3's rule for an INCOMPLETE run.
- `INFERENCE`: option B serial, one at a time (D11, P-187 #15 a), at about 187 min per tour, about 62 h for the clean
  block (rank 8 excluded, G-1 c).
- Plus the fault block (10 tours, P-187 #11 a). `INFERENCE` (`STEP4_FAULT_BLOCK_PROPOSAL.md` §5): a tour stopped at
  its fault takes about 0.5-1 h; TF1 runs to the end of its plan (about one clean tour).
- Plus resumes (one tour lost per interruption, up to about 3 h each), low-memory waits (up to 6 h each, §7.3), the
  D10 pilot and the reproducibility re-run (§7.6).

## 7. Run integrity (`PROPOSAL`; as G2 §6 unless stated)
### 7.1 Runner and records
- Scored runner `experiments/E9_scored_g4/run.py` (`f2544bf`; tests with fake executors; with the changes of §10 item
  3) with G2's procedure: `FROZEN` flag, empty `results/`, atomically linked `MANIFEST.json` (trial list with seed,
  hold, sequence, plan file and its SHA-256, fault and fault op; environment; frozen paths; commit; artifact SHA-256s:
  robot model, calibration, meshes, magnet table, V3 records, every compiled plan), `STARTS.txt` with each resume plan
  logged before it is applied, `LEDGER.txt` with one SHA-256 line per record file and its arrays, records written by
  the parent only (temporary file, fsync, `os.link`).
- **Executor interface (decided, P-185 (1)):** before the D10 pilot, `SEQ_TOUR_PATCH_PROPOSAL.md` is applied:
  `seq_tour.py` returns its record and arrays to the runner instead of writing them, and its seed guard (`SEEDS_OK`,
  development ranges) admits manifest seeds only inside a runner worker. Then the bitwise clean-path regression (29899,
  28129), the static tests and `indep_check.py` are rerun; the controller must be unchanged. `FACT`: applied and
  merged (`de6b231`); the bitwise regression, the static tests and `indep_check.py` pass at the merged code and the
  controller is unchanged (`460cec1`; §2, §7.7).
- **Record schema:** the seq_tour record (fields, not line numbers: seed, hold, t0, void, plan meta, moves, ops,
  online rules, fault, safe_stop, missed_detections, retries, A7d_log, turn_logs with raw G2 values and `ok_*`,
  handoff_logs, stages, phases, online_decisions, first_unsupported_t, unsupported_steps_total, state_valid_after,
  state_matches_expected, magnets, audit_violations, residual_end_max_deg, wall_s); **plus, since the P-185 (1)
  merge** (`de6b231`; present in the 29899 verification record, `460cec1`): `sim_time_s`, `model_audit`, `t0_solved`,
  `numerical_failures`, `t0_observed_state`, per turn `move.observed_state`, `final_observed_state` (cube states as
  {cp, co, ep, eo} int lists, null when the oracle reading was invalid); and (`ecdc647`, merged in `de6b231`, audit
  only; 58 phases in 29899) `phase_end_core_pose`: per phase name (incl. the `#n` retry suffix) the sim time `t` and
  the core pose in A's and B's gripper-base frames (`p_mm`, 3x3 `R`) at the phase end, the readings the tour already
  takes, used by D8 (§5.3); **plus the runner's fields** (`FACT`, `run.py` `metadata`/`run_job`): experiment, trial
  ID, spec, scored / smoke, manifest commit, the start's HEAD and start number, sequence draw seed and replacement
  index r, plan SHA-256, load average and free memory at the tour's start, peak RSS, load retries, wall time, failure
  reason, and `mem_wait` (the low-memory wait before the tour, null if none; P-186 (3); written by `run_job`,
  `g4-lowmem-wait`, in PF). `integrity.record_problems` requires `mem_wait` **in scored mode only**, because the D10
  records were written at `e3fa63b` without it and are re-judged in smoke mode (P-187 N-R3-6 a). `FACT`: that check was
  not in PF `27a0f2d` (review 1 NB2 item 4); it is on `main` (`integrity.record_problems`, "mem_wait (missing)", scored
  only). **Plus, since the D42 executor and C2c** (P-195, P-197, P-198; `FACT`, `seq_tour.py` at `aea37cc`):
  `online_rules` keys `A7d_c2c` = [2.5, 0.6], `carry_loss` = [2, 5.0, 10.0, 20], `start_guard_rad` = 0.2,
  `a_empty_mm` = 45.0; per A7d release its C2c `windows` (t0, t1, n, mean_N, slope_N_s, decision, and, logged only,
  B's aperture and whether it is in its A2 band, A's gripper actuator force and ctrl) and `failsafe`; `carry_logs`
  (per carry op its `start_guard` {shift_rad, shifted, start_dev_rad, joint, ok} and phases) with a `carry_rule`
  entry in the C2_carry phase; a `start_guard` per A receive in `handoff_logs`; carry audit failures in
  `missed_detections`. Required in scored records as §5.1 states (P-197 (1), P-202 (2)). **Since P-277:** `aim` (the angle of each aimed receive, and what is not aimed), `online_rules` `aim` and `A7d_fingers`, per release what the rule of P-198 alone would have said and how often the robot waited because of arm B's fingers, and an audit-only log of each turn (`turn_log.py`). The trace and signal
  `.npz` files of each record are ledgered with it. The schema is cited by
  field name only. The records keep no full simulator state (P-186 (6)): G5's re-rendering re-simulates recorded tours
  deterministically with a dump hook whose non-intrusiveness is checked (G5 draft S3).
- **Failure reason (decided, P-187 #8 a):** the runner records runner-level reasons only: `failure_reason_map =
  {"harness_exception": "OTHER", "void_start": "OTHER"}`, with the traceback or `void_reasons` in the record (`FACT`:
  the D10 trial list uses this map, `734e6ad`). The verdict assigns the reason of every other failing record from its
  first failing criterion id, in the order 5.1 → 5.2 → 5.3 → 5.4 → 5.5 → 8 (order decided, P-188 F-order a), by the
  table of Appendix A (FRP Q2). The
  reason is reported only, never part of pass/fail, and all failing criterion ids are listed beside it (`criteria.py`
  `FAILURE_REASON_TABLE`, `first_failing_criterion` and `failure_reason`: mechanism `8cf86da`, table and order
  `b304ab6`, PF). **D42 stops (decided, P-197 (2)):** the three D42 stops (start discontinuity, carry loss suspected,
  A empty) add no criterion id and `FAILURE_REASON_TABLE` is unchanged; the report shows the stop reason itself
  (Appendix A). **Stopped clean tours (P-202 (2), `docs/G4_REASON_MAPPING_PROPOSAL.md`):** the reason of a clean tour
  that ended in an online SAFE_STOP skips the failures that restate the stop and maps the first remaining failing
  criterion; if nothing else fails, the stop rule names it (Appendix A, second table; `criteria.reason_detail`). The
  first failing criterion itself and every pass/fail outcome are unchanged. Part D (P-204 (3)): a `jam_stop` names
  `EXCESS_FORCE` even when other failures remain (unless another 5.1 failure remains), and an unregistered stop
  reason keeps `OTHER` even when other failures remain (Appendix A).

### 7.2 Void starts (decided, P-183 D5)
A start failing the pre-t0 checks (`void_reasons`) **fails the trial** (as G2); it is not replaced. `FACT`: `run.py`
implements only this policy (`void_policy: "fail"`). `FACT`: no void start in D26's 65 pilot trials (P-172) or the two
3c tours; B1c's cage start had 16/140 voids in G3's start distribution (P-160), which is not the D26 start.

### 7.3 Interruptions and resume (as G2 §6)
- One tour per spawned process; settings never carry over. Scored tours run one at a time (**decided, P-183 D11**;
  two only if the measured peak RSS shows two fit and the user agrees). Decided (P-187 #15 a, recorded before the D10
  peak RSS was known): one at a time for G4. Tours are handed to the worker one at a time, each
  after its memory check (below), and none is queued in advance.
- Any exception before the first control step is a load error: retried in the same worker at most 3 times, then an
  interruption, never a failing record. After it: MemoryError, OSError, a broken pool are interruptions (exit 3); any other exception is a failing record, in a fault tour as in a clean one (§5.6; P-300, rule 2). Whether an interruption is resumed is decided by its cause, below.
- At most 5 resumes (6 starts; P-303 (3)); still INCOMPLETE after that is NOT PASSED. A code fix needs a new revision, review,
  freeze and a fresh run in an empty folder.
- Before a resume, leftover workers are stopped; in-flight temporary files of manifest trials move to `_interrupted/`;
  records without a ledger line are reconciled; every start logs the records present.
- Each STARTS line carries the SHA-256 of `MANIFEST.json` and of the previous STARTS content. `STARTS.txt`,
  `LEDGER.txt` and `MANIFEST.json` are committed after the run, as G2's results were. **Launch and logs (P-202 (2)):** every start is made by `E9_scored_g4/run_scored.sh` with
  `G4_FREEZE_COMMIT` = the freeze commit named in the freeze row (the launcher refuses a start whose frozen paths
  differ from it; the launcher itself is not a frozen file: it refuses to start if it differs from the last commit, and any change of it stands in the history); each start's output goes to `E9_scored_g4/scored_logs/start<k>.log` (last line `start<k> exit N`),
  with `HEAD_at_launch.txt` and `RUN_DONE`; the folder is committed with the records and is part of the reported
  run. `FACT`: the two SHA-256 fields
  were not in PF `27a0f2d` (`run.py` start logging, `integrity.starts_problems`; review 1 NB2 item 6); they are on
  `main` (`run.py`/`integrity.py` `CHAIN_KEYS` = `manifest_sha256`, `prev_starts_sha256`; merged `6b520cf`).
- **Shared machine (P-185 (3); replaces "no other WSL jobs"):** the other project's WSL jobs keep running.
  - The runner refuses to start (first start and every resume; exit 2, no start used) when free memory
    (`MemAvailable`) is below `min_free_mem_gb`. **Rule (decided, P-186 (2)):** `min_free_mem_gb` = max(2.0, 1.5 P),
    rounded up to a multiple of 0.5 GB, where P is the largest `peak_rss_mb`/1024 over the D10 pilot records; one
    worker (P-183 D11). **Value (rule decided, P-188 MEM a):** taken mechanically from the D36 report of the closed
    pilot, `c_resources.memory_rule_candidates_gb.a`, with P from `c_resources.peak_rss_mb_max`; recorded after the
    pilot in the next DECISION_LOG row and in the scored config; it goes back to the user only if P is missing from
    any complete record (open-decisions brief §2.10). **Value (`FACT`, recorded in P-193; `d10_pilot_final.md`
    section c): P = 1138 MB / 1024 = 1.111 GB (s28146, the largest of the six records; every record carries
    `peak_rss_mb`) → max(2.0, 1.5 × 1.111 = 1.67) = 2.0, rounded up to 0.5 GB: scored `min_free_mem_gb` = 2.0 GB.**
    **Caveat (P-193; `docs/G6_FEASIBILITY_AFTER_D10_2026-12-12.md` §2.1):** peak RSS grows with simulated time (fit
    over the six D10 records: about 513 MB + 1.16 MB per simulated second, `INFERENCE`, cause unknown), so this value
    holds for six-move G4 tours only. `INFERENCE`: D10's longest tour simulated 543.6 s (s28146, 16 handoffs judged);
    scored plans average 17.26 and reach 24 handoffs (§0.3), so the longest scored tours may peak above P; by the fit,
    the rule would give 2.5 GB once a tour peaks above 1.333 GB, i.e. above about 730 simulated s. **Since P-194**
    (F1/F2, merged `6b520cf`): D44 (`8b9e61a`) attributes 91 % of the 1.16 MiB per simulated second growth to three
    per-sample Python containers kept for the whole tour, not a leak; F1 switches off the RCA diagnostic log (0.64
    MiB/s) and F2 stores `Handoff.trace` in float64 blocks (0.21 → about 0.05 MiB/s); F3 (monitor samples) is not
    approved before G4. `INFERENCE` (D44): the growth per simulated second, and so the pilot of record's peak RSS, is
    expected to be lower than D10's, which makes the 2.0 GB floor more conservative for the code that runs. **Re-derived from the largest of PR2, PR3 and PR4 (P-212 (5)):** 727, 751 and 709 MB, so the value stays 2.0 GB. `FACT` (`c5edce0`): the scored list's
    skeleton config (`scored_list.SKELETON_CONFIG`) carries `min_free_mem_gb` = 2.0; `run.py` has no default and refuses a list without it. The D10 pilot ran at the provisional 2.0 GB (`734e6ad`). The rule was recorded after a first pilot
    start that wrote no record and before the restart (§0 item 13). The 2.0 GB floor is an `ASSUMPTION` chosen for G4,
    not a G2 precedent (G2's 2.0 GB was a disk check, FRP §4). `FACT`: both readers convert kB with /1024 (`run.py`
    `mem_available_gb`, `peak_rss_mb`), so P and the threshold are in the same unit (GiB, labelled GB).
  - **Free disk (decided, P-189):** the runner also refuses a start (first start and every resume) when the free disk
    of the results folder's parent is below `min_free_disk_gb` = **5.0** GB (`FACT`, `run.py`: `shutil.disk_usage(...)
    .free / 1e9`, i.e. decimal GB, unlike the memory reading). Basis (P-189): a full 3c tour writes about 19 MB
    (`FACT`, 28128 c1); at most about 35 MB per scored tour, about 1.1 GB for 30 tours + 2 re-runs (`INFERENCE`), so
    5.0 GB is more than 4x headroom; G2 used 2.0 (`E8_scored_g2/run.py:66`). A start-time refusal threshold only; no
    criterion changes. Set in the scored-list skeleton (`scored_list.py` `SKELETON_CONFIG`, `4153c80`, PF).
  - **Before each tour** the runner checks again, with the same reading and threshold. Tours are handed to the worker
    one at a time, each after its check, and none is queued in advance. Below the threshold it **waits** with no tour
    running: it re-reads every 60 s and logs one line per reading (time, free memory, threshold, time waited), for at
    most 6 h. If memory recovers, the tour starts and the wait is recorded in its record (`mem_wait`). Otherwise the
    run stops as an interruption (exit 3). That start counts against the 6-start cap, no record is written for the
    tour, and no tour is left running. The start-time check stays a refusal (exit 2, no start used) (P-186 (3)).
    `FACT`: coded after the pilot (P-186 (3)) on `g4-lowmem-wait` (`5d0b43c`, `7060f9e`: `wait_for_memory`,
    `MEM_POLL_S` = 60, `MEM_WAIT_MAX_S` = 6 h, `MEMWAIT` log lines; 11 tests with fake executors); PF is built on
    those two commits, and they reached main with PF's merge at `6b520cf` (`FACT`, 2026-12-13; any later merge of PF
    is listed at the freeze review). The D10 pilot ran the older runner (start check only), so it has no wait data;
    every round since runs the merged runner, so its records carry `mem_wait`.
  - Recorded per record (`FACT`, `run.py`): load average and free memory at the tour's start, peak RSS of the worker,
    and `mem_wait`.
  - Interruptions caused by memory pressure, including Claude Code's background-shell memory reaper stopping a run,
    are handled by the rules above (resume, at most 6 starts) and by the cause rules below; a tour lost this way is re-run, never scored as failed, unless our own program was above 1.5 GB (below). Exception, unchanged: after the first control step an error that is neither
    `MemoryError` nor `OSError` is a failing record (above). A power cut in the middle of a line of `STARTS.txt` or `LEDGER.txt` is an interruption like any other: the torn piece is copied to `set_aside/`, cut off, and named in the next start's own line and in the verdict (P-300, rule 6). A last line that is whole and lacks only its line end is a line and counts. A finished line that does not parse stays INVALID (§7.4); there is no repair. The log of the re-runs, `SELFCHECK_RUNS.txt`, is mended the same way before the next re-run; a result that was written but not yet entered is entered, so that it can neither be lost nor drawn again (`selfcheck.py`).
  - **Limitation (stated with any result):** the run shares CPU and memory with unrelated jobs. `INFERENCE`: this can
    change wall time, real-time factor (G4-7) and the number of interruptions; the physics is single-process and
    deterministic per seed, which §7.6's bitwise re-run tests.
- **Cause of an interruption (decided before the freeze, P-300, rule 6; written after PR3's start 2 was
  ended by another job's memory use, `PR3_CRASH_EXCEPTION_BEFORE_READING.md`).** Every start that ends without
  `exit 0` is classed by the assistant before any resume, from the evidence only: the recorder's file (written
  outside the results folder while the run and the §7.6 re-runs go on, `tools/scored_run_recorder.py`, `e01518be`), the kernel and
  system messages, and the start log without its `RECORD`, `COMPUTE`, `STOP-AND-REPORT` and `REPORT-AND-CONTINUE`
  lines. No record and no per-tour result is read for it. WSL writes its crash lines (`CaptureCrash`) as user
  messages: they are in the live kernel buffer and the system log, never in a kernel-only log, so a search of a
  kernel-only log alone does not show that there was no crash line, and the class says which logs were searched. The
  class and its evidence are committed and pushed from a separate worktree (branch `g4-scored-evidence`, never the
  main checkout) before the resume; a second reviewer checks it later.
  - **Whose line?** A `CaptureCrash` line names the process id as seen inside WSL; it counts as a crash of the run
    only if that id is one the recorder listed for the runner or a worker of this run, and any other crash line is
    reported and decides nothing. An out-of-memory kill line uses the kernel's own numbering, which differs; for it
    alone the link to the run's processes rests on name, size and the time the line was seen, and the text says so.
  - *Outside*: an out-of-memory kill of the worker or the runner while it held at most 1.5 GB of its own memory
    (resident plus swap), with other processes holding most of the memory; a `MemoryError` or a full disk while the
    recorder shows less than `min_free_mem_gb` available or under 1 GB free on the results' disk; a restart of WSL or
    of the machine, or a power loss (a new boot id in the recorder's file); and in every case no python crash line of
    the run (`segfault`, `traps:`, `general protection`, or WSL's `CaptureCrash … executable: …python…, signal: N`).
    The run is then **always** resumed, whatever has been recorded so far: there is no choice, so no result can influence it (crash rule 1). It uses up one of the **six starts**: a run that is still incomplete after the sixth is NOT PASSED. That number was taken over from G2 (P-129); no row sets it for the scored G4 run. **Since 2026-12-30 a row does: at most six starts (P-303 (3)).**
  - *Inside*, whatever anyone writes down: a start that ended by a signal of its own program (exit 132 to 136, 139, 159: segmentation fault, abort and the like); a Python error that only our own code can raise, in a start, in the runner or in a re-run, also when it was one of three failed attempts to begin a tour. And by the evidence: a python crash line of the run, or the runner or the worker above 1.5 GB of its own memory when it was ended. **Inside wins:** if one of these is there, it does not matter that memory was short or the machine restarted as well. The run is then never resumed. Plainly: **one crash of our own program ends the scored run as NOT PASSED**, also after the last record and in a re-run after 30 good tours, where it was a resumable interruption before (crash rule 2). It comes before INVALID, whose causes stay listed. `verdict.py` finds it in the logs; what no file shows is stated with `--failed-by-rule "..."`. That verdict is final by itself and waits for no re-run. **The user has approved this as it stands here (P-303 (4)):** a worker that grows above 1.5 GB and finishes its tour does not end the run; its largest memory stands in the record and is reported.
  - *Can be either:* errors whose name does not tell whose fault they were (memory, disk, files, pipes, a broken worker, Ctrl-C), also while a tour is being loaded. They need the written cause with its evidence, like every other end. 
  - *Not shown*: anything else, including Ctrl-C, a closed terminal and a kill by a person, which are never
    "outside". The run may be resumed after **one** such interruption **per run**, and the lost tour is marked "cause
    not shown" in the report. A second "not shown" interruption anywhere in the run applies crash rule 2: counted per run,
    not per tour, so that a fault of our own that comes and goes cannot hit different tours and still end in PASS (crash rule 3). Starts and re-runs count together.
  - A `MEMWAIT` stop (the runner gave up waiting for memory before a tour; its log says "low memory before tour")
    loses no tour and is resumed like crash rule 1.
  - **Every tour lost in flight is re-run once after the scored run** by §7.6's procedure and compared bit by bit
    with its record, besides 33000 and 33001 (crash rule 4). A tour is lost in flight when a start ended without `exit 0`
    after the tour had been handed to the worker and before its record was written: the first trial in list order
    without a record when that start ended (the next start's `present` list), unless that start ended in a `MEMWAIT`
    stop. If it is 33000 or 33001, one re-run serves both rules (a second is refused). After an inside stop the lost
    tour has no record and is not re-run. These re-runs are made before those of 33000 and 33001.
  - **A re-run that is lost** (of a lost tour or of 33000/33001) is classed by the same rules. Outside: made again
    (`selfcheck.py` allows a new attempt for a key without a result and lists the aborted one). Not shown: it counts
    toward the same one per run as the scored starts; within it, made again; beyond it, crash rule 2. Inside (a crash line
    of the re-run's worker, or it above 1.5 GB): **G4 is not passed**, as for a crash of our own in the run. `--failed-by-rule` states it, or the verdict finds it by itself; it is not an INVALID, although no identical repeat exists. Before the first verdict after the stop,
    `tools/check_lost_tour_reruns.py` (not frozen, `e01518be`) must exit 0: every lost tour has an
    identical result for this manifest. `FACT` (`verdict.py`, `main` `49cac47`): at that commit the verdict did not notice a missing re-run of a lost tour. Since 2026-12-30 it works the lost tours out by itself and says INCOMPLETE until each has an identical repeat; the tool is a second reading of the same. A repeat that is not identical makes the run INVALID. Cost (`INFERENCE`, PR2's walls): about 2.4 h per lost tour, at most
    about 17 h for five; not in `compute_line`, reported.
  - **Written down before every resume and every further re-run:** one line in `scored_logs/INTERRUPTIONS.txt` for each start and each re-run that is not known to have ended well. The line begins with the name of the log and the time of the launch, so that it can never stand for another start: "start2.log 2027-01-31T12:00:00Z: outside | why, evidence"; for a re-run "rerun 4 TIME: ..."; for a line of `STARTS.txt` whose log is gone "STARTS 2 TIME: ...". The programs print the beginning to copy. **Known to have ended well** is only: exit 0; exit 3 after waiting for memory in vain; exit 2 (refused) before the run's own line. **PASS must be proven:** a start without its line in `STARTS.txt`, a log that is missing or has no last line, a cause that is not written down, a lost tour without an identical repeat: each of these is "not yet" (INCOMPLETE), never PASS and never silently NOT PASSED. The launcher asks the same function of `verdict.py` before every resume. What the file says of the cause is still the word of whoever wrote it; the evidence is what a second reader checks.
  - The report lists every interruption with its class, its evidence, the tour lost, its re-run and the time lost. **The recorder** (`tools/scored_run_recorder.py`) must be running before the first start and before every resume and re-run: the user starts it by hand in a second window; the launcher refuses every start and every resume while it does not run (it cannot do so for a re-run, which has no launcher), and without its file a kill for lack of memory is "not shown".
- **Launch procedure (P-186 (5)):** the practice rounds and the scored run are started in the foreground of the user's own
  WSL terminal (Ubuntu-24.04, `~/.venvs/rubiknetic`, repository `/mnt/c/dev/Rubiknetic`), not from a Claude Code
  background shell and not detached with `setsid`/`nohup` (`docs/REPRODUCE.md` §2.2). `FACT`: Claude Code's
  memory-pressure reaper stopped G4 development runs three times: 28131 (fault development wave), 28141 (fault pilot),
  and the first P-185 verification chain during 28129 (D28 README lines 198-199, 235-236, 325-326); the chain rerun
  from the user's own WSL terminal completed (`460cec1`). The pilot launcher `pilot_d10/run_pilot.sh` (`e3f58f0`)
  makes start 1 stop itself after the first record is linked (`--stop-after 1 --stop-point after_link`), resumes once
  automatically, and leaves any later interruption for review (`FACT`, D10: start 1 stopped after the first record,
  start 2 resumed, reconciled the orphan and did not re-run it, `d10_pilot_final.md` section b). Each later round has its own launcher and folder; PR4 ran from a clone of its own (`experiments/E9_scored_g4/pilot_r4/`), from a clean, committed HEAD:
  manifest commit `15f7ade+smoke`, 87 frozen paths; independent git diff over them from the manifest commit: `15f7ade` (start head): empty; runner resume check: passed at starts [2]; `integrity.code_problems`: none; refusals in logs: 0. `FACT`: the runner at `e3fa63b` does not log `git status --porcelain` per start (the
  pilot's STARTS line has the keys `free_mem_gb`, `head`, `k`, `loadavg`, `orphans`, `present`, `reconciled`,
  `stopped_workers`, `time`; D-4 below is new code), so the D10 pilot's per-start porcelain is not recorded; the tree was
  clean on frozen paths at 06:16 UTC (open-decisions brief header and §2.4). Every round since runs the merged runner, which logs `frozen_porcelain` and the STARTS hash chain on every start (`FACT`, `run.py`/`integrity.py` at
  `aea37cc`: `CHAIN_KEYS`, `starts_tree_notes`).
- In smoke mode each STARTS line records `git status --porcelain -- FROZEN_PATHS`, and a start or resume with a dirty
  frozen path is refused (decided, P-188 D-4 a; `FACT`: coded in `415f163`, merged in PF `34dd8ee`: `run.py` refuses
  every start, smoke and scored, first and resume, with a dirty frozen path, and each STARTS line logs
  `frozen_porcelain`; the verdict shows it per start, report only, `1c46e01`). Smoke records (the D10 pilot, the
  D-3 runs) are re-judged as evidence for the frozen code (P-187 N-R3-6 a), so they need scored mode's clean-tree
  guarantee; development runs that need a dirty tree use the `seq_tour` command line. `FACT` (`run.py` at `e3fa63b`):
  a smoke run's commit is `head + "+smoke"` with no clean-tree check (`:989`); resume compares commits only
  (`:645-649`); a scored start already refuses a dirty tree (`require_clean_commit`, `:937-940`).
- `run.py` sets `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS` and `MKL_NUM_THREADS` to 1 before any worker is spawned (`THREAD_VARS`, `THREAD_PIN`); the values are recorded in the manifest's `environment` and compared on resume. `selfcheck.py` did not do this until 2026-12-30; it does now (patch `Y11`), and writes the values into its result. `INFERENCE`: the pilot records ran with the same values, so re-judging them is
  unaffected.
- `run.py` refuses to run when `sys.flags.optimize` is set (`selfcheck.py` only since patch `Y11`): `FACT` (`seq_tour.py`), `python -O` would
  strip the seed guard (`:133`) and the plan and fault-op asserts (`:135-137, 151-155`); the `RUNNER_ENV` check
  (`:1022-1024`) is a `raise` and is not affected. `FACT`: no such refusal in PF `27a0f2d` (review 1 NB2 item 5); on
  `main` `run.py` refuses in both modes when `sys.flags.optimize` is set (exit 2; `aea37cc`).

### 7.4 Integrity checks in the verdict
As G2 §4.4 and §6, by the verdict driver `experiments/E9_scored_g4/verdict.py` (`19579f0`; `tests/test_g4_verdict.py`;
pending-input clearing, binding and list checks `8cf86da`, carry traces `b304ab6`, per-start frozen-path notes
`1c46e01`; all in PF `27a0f2d`):
1. `integrity.py` runs twice (read-only); if the two runs disagree the result is RERUN_REQUIRED and no verdict is
   given (a file-read INVALID must reproduce).
2. One criteria entry per manifest trial: the parsed record (none if missing), the manifest's draw seed and sequence,
   the block (scored: the manifest experiment G4-1..G4-6), and the trace where a criterion needs it (TF5 latency;
   carry values of every clean and TF1 record, §5.3, P-187 N-R3-2 A).
3. `criteria.aggregate` gives INVALID / INCOMPLETE / NOT PASSED / PASS (§5.6) with the start count and the §3.3
   counts from the manifest (§3.3 (6), P-187 N-R3-8 a).
4. A §7.6 selfcheck result for this manifest that is not bitwise identical makes the run INVALID (results read as
   §7.6 states).
5. The second judge `tools/verify_g4.py` reads the same records by itself, and `verdict.py` starts it with `--compare` against its own judgements (§5.6; P-300, rule 4).
6. Unresolved items (TBD constants in `criteria.py`, pending inputs of the driver, undecided `scored_list.py`
   parameters) are listed. Any of them makes the verdict PROVISIONAL (§5.6).
Every run is kept as `verdict_runs/VERDICT_<UTC %Y%m%dT%H%M%S.%fZ>.md/.json` in exclusive-create mode; there is no
"latest" file. Command: `python experiments/E9_scored_g4/verdict.py RESULTS_DIR --mode scored [--selfcheck FILE ...]`
(smoke: `--mode smoke --trials FILE`). Exit 0 PASS, 1 NOT PASSED / INCOMPLETE, 4 INVALID / RERUN_REQUIRED.

### 7.5 Independent analysis
- The verdict script is `experiments/E9_scored_g4/criteria.py` (`a1c2a7e`; `tests/test_g4_criteria.py`). `FACT`: it
  imports nothing from the executor (`seq_tour`, `handoff`, `signals`, `two_arm`), holds its own copy of every limit
  (a test checks each copy against the executor's or `analyze_faults.py`'s value, or lists it as documented-only),
  judges each criterion from the stored record values, never the stored `ok_*` flags (what it cannot measure again: §12 item 25), and recomputes the expected final
  state from the move string with `cube_logic`. It loads `analyze_faults.py` from source (after checking its imports)
  for S1-S6 and replaces the two `ok_*`-based checks (§5.5). For TF5 it needs the record's trace array.
- It was written from this text and the record format, not from the executor's logic, as `analyze_faults.py` was (D28
  README step 4), with synthetic tests incl. tamper tests (as G2 review 1 item 4).
- The block of a scored trial is its manifest experiment; a record whose kind (clean or fault id) does not match its
  block fails (INVALID, §5.6; `criteria.aggregate` on `8cf86da`).
- Values revision 2a left open were TBD constants in `criteria.py`, reported as unresolved and never guessed. P-186 and
  P-187 decide all of them: `JUDGE_HANDOFF_POSE = True` (P-186 (4); `8cf86da`); `N_FAULT_PER_TF` = 2 (#11 a),
  `FAULT_PREFAULT_TURNS_JUDGED = True` (#9 a), `TF5_EXPECTED_RESTATED` with branch (ii) (#10 a),
  `STORED_PASS_RULE = "invalid_if_present"` (#7 a), `FAILURE_REASON_TABLE` = Appendix A (#8 a) and the TF1
  faulted-handoff rule (N-R3-1 b), all set in `b304ab6`; `FAULT_PREFAULT_HANDOFFS_JUDGED = True` (P-188 D-2 a,
  `cda7de9`); the `scored_list.py` parameters (§3.4) in `b5f5058` and `d5db8b0`. `FACT`: at PF `27a0f2d` no
  `criteria.TBD`
  constant is None. Review 1 NR1's `FAILED_WHILE_INCOMPLETE_RULE` (§5.6) was added on branch `g4-review1-verdict` and
  set to `"not_passed"` by P-192 NR1 a (`FACT`, `criteria.py` on `main` `aea37cc`). The C2c and D42 constants are
  `criteria.py`'s own copies (`A7D_SLOPE_N_S = 2.5`, `A7D_HORIZON_S = 0.6`, `CARRY_RULE = [2, 5.0, 10.0, 20]`,
  `START_GUARD_RAD = 0.2`, `A_EMPTY_MM = 45.0`, the three stop reasons and their state labels; P-195, P-198), compared
  with each record's `online_rules`. Any constant still TBD at the freeze is reported as unresolved and makes the verdict
  PROVISIONAL (§5.6).

### 7.6 Reproducible state traces
- After the scored run, the pre-listed trials 33000 and 33001 (both c1) (§3.4, P-187 #12 a, P-211 (a)) are re-run with
  `experiments/E9_scored_g4/selfcheck.py rerun RESULTS_DIR EXP/TID --as-runner-worker` (`19579f0`;
  `tests/test_g4_selfcheck.py`) at the frozen commit, each in one fresh spawned worker through `run.run_job`, into the registered folder beside the results, with `run.py`'s own file writer. The trace and every signal array must be bitwise equal
  (mode `full`: every array of either file, same dtype, shape and bytes). The re-run keys are registered in
  `scored_trials.json` (`selfcheck_rerun`, §3.4; P-187 formats). `selfcheck.py` writes each result, in
  exclusive-create mode, into a fixed folder beside the results; `verdict.py` reads every result there for this
  manifest. A non-identical result makes the run INVALID; a registered key without an identical result keeps the
  verdict from being final (PROVISIONAL; decided, P-188 X-2 b; `verdict.pending_inputs`, PF: the `selfcheck` input
  stays pending). A missing re-run is an input the verifier has not yet received, not a scored
  trial without a record, so it is not INCOMPLETE and not tied to the 6-start cap; either way the verdict cannot be
  reported as the G4 result. `FACT`: at PF `27a0f2d` `selfcheck.py` still writes `SELFCHECK_<UTC>_<exp>_<tid>.json`
  into the scratch folder, `verdict.py` reads only the files named with `--selfcheck` (others are not looked for), and
  a non-identical result leaves the `selfcheck` input pending, so that INVALID is never final (review 1 NB3). Fixed
  on branch `g4-review1-verdict` (`2bbb0b5`), on `main` since `6b520cf` (`FACT`, read again on 2026-12-30): every attempt goes to the fixed folder `RESULTS_DIR/../selfcheck_runs`
  with an append-only, hash-chained `SELFCHECK_RUNS.txt`; a second attempt for a key that has a result is refused; the
  verdict reads every attempt there; a non-identical result or an unreconciled folder is INVALID and clears the
  input, so that INVALID can be final; `--selfcheck` files become a cross-check only.
- Every tour lost in flight (§7.3, crash rule 4) is re-run the same way, before 33000 and 33001;
  `tools/check_lost_tour_reruns.py` checks that none is missing before the first verdict after the stop.
- **Seed guard (P-187 N-R3-3 a):** scored seeds are in no development range, so `seq_tour` admits them only inside a
  runner worker. `--as-runner-worker` sets the worker marker `RUNNER_ENV` to the scratch path for that one worker and
  passes only that trial's seed. **Disclosed:** `seq_tour.py:74`'s comment says only `run.py` sets the marker; the
  guard checks only that it is set; the comment is left unchanged because `seq_tour.py` is a controller path.
- Before the freeze: physics identity of the merged code against committed development records with
  `selfcheck.py compare --mode prefix` (cmp_prefix.py's rules, verified equal on 9 cases; runner and command-line file
  names are both accepted), as the step-4 regression (29899 vs turn_dev4, 28129 vs 3c), and one real re-run of a record of the pilot of record, `PR4/s28173`, at the freeze commit (`G4_SELFCHECK_REAL_SIM=1`, §7.8; P-187 N-R3-4 a, P-212 (5)). `FACT`: the same 29899 c1 prefix was bit-identical after
  F1/F2/P1/P2/P4 (`04365de`, P-194) and after C2c (`3d5f039`, D46).

### 7.7 No hidden reset (evidence)
- edit audit and model audit per record (§5.1); magnet step counting (§5.1). **Disclosed (waived, P-202 (2); review 1 NB2 item 8):** no test checks that the scored worker's `arm.sim` is
  `AuditedSim` with `violations` and `numerical_failures`; both are read with `getattr(…, [])` (`seq_tour.py:128,
  164`), so a missing audit would read as "none";
- `indep_check.py` re-run at the frozen code (`FACT`: d.ctrl hash identical on 193,262 steps and 7 online decisions
  equal, with every audit reader corrupted, at `2b07614`, at the P-184 code (`ec99c3d`) and at the merged P-185 code,
  whose clean ctrl hashes equal the P-184 clean run (`460cec1`)); under the zero-diff rule (§10 item 5, P-187 #14 a)
  the merge-commit result stands for the frozen code if no controller path differs;
- static controller-blindness test for `seq_tour.py`: `FACT` `tests/test_d28_seq_tour_static.py` (`d3e5454`,
  extended for P-184 in `e521af9`): controller functions name no cube state, stop decisions read robot signals only,
  online rules read monitor samples and B's J7 encoder; mutation-checked; its controller list was extended for the D42
  code (D42 README; `rca_log_off`, the P2/P4 helpers). To be rerun at the frozen code. The test
  covers `seq_tour`'s controller after t0. The pre-t0 B1c start (`sq_run.SquareArm.step`, `of_run.Cage2Arm`) is a
  setup procedure outside it (open-loop for `cand = "cage"`, `sq_run.py:144-158, 215-223`; PR M9).

### 7.8 Tests at the freeze commit (P-187 #16 a, N-R3-4 a)
"All tests, 0 skipped" means, at the freeze commit, in WSL with `~/.venvs/rubiknetic` and the `rl` dependency group
installed, one pytest process each for the six groups below (the separate G3 process is a clarification of P-187 #16
a, decided, P-188 T-split; it exists so that the G3 tests run with their dependency group and are not skipped):
(1) `tests/test_scored_m7.py` (G1; own process because of a module-cache seed-shift order effect in frozen G1 files,
FRP addendum, `df310eb`);
(2) `tests/test_scored_g2.py` with `G2_REQUIRE_SCENE=1`;
(3) every `tests/test_g3_*.py`, with `G2_REQUIRE_SCENE=1` (`FACT`: `tests/test_g3_screen.py:123` and
`tests/test_g3_train.py:20-22` `importorskip` the `rl` group);
(4) every other test file of `tests/` (pytest `testpaths`) plus `experiments/D36_pilot_report/test_report.py`
(decided, P-190: it tests the pilot report the G4 result relies on; the other `experiments/**/test_*.py` files, those
of D13, D14, D15, ER9, G3 and P2, are not part of "all tests": closed G1/G3 diagnostics, and the CI and G2 convention
counts `tests/` only; they are listed in the freeze log, not run), with `G2_REQUIRE_SCENE=1` and
`G4_SELFCHECK_REAL_SIM=1`, plus
`G4_SELFCHECK_RESULTS`/`G4_SELFCHECK_KEY` naming the pilot of record's lowest trial, `PR4/s28173` (P-212 (5)), so that the real re-run test
(`tests/test_g4_selfcheck.py`) runs (about 3 h) instead of being skipped; it is also §7.6's pre-freeze physics
identity at the frozen commit.
Environment-gated slow tests (decided, P-188 D-5 a: all of them run, so "0 skipped" stays literal): also set
`G3_SLOW=1` in (3) and `RUBIKNETIC_SLOW=1`, `RUBIKNETIC_VERIFY_G2=1` in (4), so that the tests gated by `G3_SLOW`
(`test_g3_env.py`, `test_g3_residual.py`, `test_g3_magnets.py`), `RUBIKNETIC_SLOW` (`test_cube_logic_solver.py`) and
`RUBIKNETIC_VERIFY_G2` (`test_verify_tools.py`) run (`INFERENCE`, from the files' docstrings: at least about 1 h of
MuJoCo tests plus the unmeasured solver batch; it needs the `rl` group and the git-ignored robot model; outside the
P-187 #18 cap). `FACT` (PF `27a0f2d`): the procedure is `tools/freeze_tests.sh` with `tools/freeze_groups.py`
(`e3afed0`, merged `34dd8ee`; P-190's REST addition `EXTRA_REST` in `691ef48`; `tests/test_freeze_groups.py`, 9 tests);
it sets every gate variable in every process and pins `OMP_NUM_THREADS` only, and neither tool is a frozen path
(review 1 NM3). Each process must report 0 failed, 0 errors, 0 skipped; outputs are kept in the freeze log.
**Two more processes since 2026-12-30** (`tools/freeze_groups.py`): (5) the tests of the plan checks behind the scored list (D64 gap check, `test_fill_scored_trials.py`), because they load the planner's modules under short names; (6) three files that prove that nothing in them loads MuJoCo (reports of D36, the injection of D45), which cannot hold in one process with files that load it; without (6) "0 failed, 0 skipped" could not be reached. (4) also runs the tests of the second judge. The tests run on the freeze commit, so their outcome cannot stand here; it stands in the freeze row, and no scored start is made before it.
`tests/test_scored_m7.py::test_counts` (needs the git-ignored near-field tables) runs here, unlike CI. CI runs the same
split without the git-ignored inputs (`a49d119`, `.github/workflows/ci.yml`).

## 8. Monitor thresholds in force (`FACT`, as approved; none retuned after the freeze)
| Rule | Status | Setting | Source |
|---|---|---|---|
| A2 / I1 | online | dev3 band apB [54.68, 56.18] mm, apA [55.01, 56.51] mm, `witness` 0.3; one retry from H1 per handoff, at most 3 per tour; second failure SAFE_STOP, KNOWN | `signals.py` dev3, P-169 (1), P-181, `seq_tour.py` `RETRY_MAX_TOUR` |
| A2 / I1 with A separated | online | an A2/I1 failure while A's pads are apart (A7d's separation test: aperture > 57.0 mm, 58.5 mm with pad axis vertical) → SAFE_STOP "A2/I1 failed (A separated)", UNKNOWN, no retry | P-184 (2); `seq_tour.py` (`e521af9`) |
| jam_stop | online | wrist F/T \|τz\| > 1.0 N·m on 2 consecutive 200 Hz samples, or J7 lag > 2° for 0.02 s; SAFE_STOP, UNKNOWN | `two_arm.py:85, 92`; P-181 R1 |
| R2 | online | apB > 58.5 mm on 2 consecutive samples while the roll is commanded; roll frozen; SAFE_STOP, UNKNOWN | P-181 Q2; `seq_tour.py` `R2_AP_MM, R2_N`; clean 3c max 56.87 mm |
| A7d (C2c) | online | window start unchanged: A's pad separation (aperture > 57.0 mm; 58.5 mm when A's pad axis is vertical); threshold 0.11 N unchanged. Each closed 0.15 s window of B's tared vertical load: mean >= 0.11 N → ok; mean < −0.11 N (reversed) or least-squares slope > S = 2.5 N/s (rising) → re-check: the next 0.15 s window is evaluated instead of stopping; otherwise (no load, flat) → drop: SAFE_STOP, UNKNOWN, no retry. Still unresolved 0.6 s after the window start → SAFE_STOP (fail-safe). `FACT` (code, not in P-198's text; DISCREPANCIES D-1): the horizon is measured from the separation point (= the first window's start) and tested when a window closes; a release still re-checking when it ends is also a drop (fail-safe). Logged per window, not acted on: B's aperture and whether it is in its A2 band, A's gripper actuator force and ctrl | P-182 (window, threshold); **P-198** (C2c; S from D43: 5 × the settled-window slope spread, 2.15-2.59 N/s across folds, fixed before any round-2 data); `seq_tour.py` `A7D_WIN_S, A7D_MIN_N` = 0.15, 0.11, `A7D_SLOPE_N_S, A7D_HORIZON_S` = 2.5, 0.6, `a7d_window_decision`; P-182 basis: clean min 0.216 N (n = 87), 3c 0.258 N; D43 offline: 0/193 clean false positives, 5/6 recorded drops detected with unchanged latency, clean decisions 0.15 s (max 0.30 s); 28143-type partial-load drops missed (§0.17 (d)) |
| A7d, more patient ("way 4") | online | where the A7d row above says drop because of no load, but arm B's own opening stands at a cube's width (54.68 to 56.18 mm, the band of A2), the robot looks again instead of stopping, window by window, at most until 0.6 s after the separation point; then it stops. No number of its own: band and 0.6 s are the old ones. A release whose parting of arm A's fingers was never seen has decided nothing; the record is NOT_CHECKABLE and fails (P-300, rule 3). It was seen in all 83 releases of round 4 and in every release of D45. | P-277, P-284; `seq_tour.py` `A7D_FINGERS`; reckoned on stored records (D65), acted in no tour of PR4 |
| Aiming | in the plan, not a monitor | at every receive of arm A before a half turn arm A's hand is turned by a small angle across the approach, at most 1.0 degree, from the plan and the fixed numbers `aim_numbers.json` alone (SHA-256 in §12 item 19); arm A turns back with the cube afterwards. No signal of the running tour enters it | P-277, P-283; `aim.py`, `seq_tour.py` `AIM`; 27 of 27 half turns in PR4 |
| A7d watch | online | if A separates before B's A2/I1 check has passed: A7d stays armed from its own "ok" decision until that check passes, firing on any 0.15 s window mean < 0.11 N (action as A7d); `FACT`: no C2c re-check in the watch (P-198 silent; DISCREPANCIES D-3) | P-184 (3); `seq_tour.py` (`e521af9`, `9fa5483`) |
| P2 start guard | online | at the start of every carry and every A receive transit, A's commanded joints are compared with the path's waypoint 0; a whole-turn difference on a ±2π joint shifts the path by exact multiples of 2π; any joint still more than 0.2 rad off → SAFE_STOP "carry/transit start discontinuity", state KNOWN, before any motion | P-195; `seq_tour.py` `START_TOL_RAD` = 0.2, `START_STOP`, `align_start` |
| P2 carry speed caps | online (command shaping, no stop) | carry segment joint speed capped: TRANSIT_RATE (0.8 rad/s) on the first carry segment (from A's commanded joints), 3.0 rad/s on planned segments; a segment under its cap keeps CARRY_T / 36, so a continuous path is unchanged | P-195; `seq_tour.py` `TRANSIT_RATE`, `CARRY_RATE_MAX`, `carry_segment_T`; D42: slows none of 910 compiled carries |
| P4 carry loss | online (C2_carry, 200 Hz monitor samples) | A's aperture outside 55.01-56.51 mm for 2 consecutive samples, or B's F/T change > 5 N (reference = mean of the carry's first 20 samples), or B's tracking error > 10 mm → A's command stops where it is, SAFE_STOP "carry loss suspected", state UNKNOWN; a failed carry audit with the rule silent goes to `missed_detections` | P-195; `seq_tour.py` `CARRY_AP_N, CARRY_FT_N, CARRY_TRACK_MM, CARRY_FT_REF_N` = 2, 5.0, 10.0, 20; D42 offline: 0/100 held carries, 3/3 lost carries |
| A2 / I1 with A empty | online | an A2/I1 failure with A's aperture below 45 mm (A closed on nothing) → SAFE_STOP "A2/I1 failed (A empty)", state UNKNOWN, no retry | P-195 (P-193 (c): "an empty closed gripper does not count as holding"); `seq_tour.py` `A_EMPTY_MM` = 45.0; D42: lowest holding aperture 55.107 mm (497 decisions), empty 4.37-4.63 mm |
| A1, A3-A7, A7e, A5-tau, A6 | log-only | dev3 (A5-rate 25 N/s, A5-tau 0.1 N·m on 0.1 s means, A7e 0.58 N, A6 gate 60 mm, A1-track from 1.5 s) | P-171, P-176, P-177, P-182 |

- `FACT` (fault pilot records 28135-28144, read for revision 2): outside the faulted operation, R2 did not fire on
  any of the 11 non-faulted turns, A7d returned no "drop", and A2/I1 did not fail. The P-184 rules were expected to
  leave the clean path unchanged; the bitwise clean-path regression at `9fa5483` confirms it on two prefixes
  (`874558e`). After the P-185 merge the same two prefixes are again bitwise equal (`460cec1`). The D10 pilot
  (`FACT`, P-193, `d10_pilot_final.md` section a) had 4 SAFE_STOPs in 6 clean tours: 3 A7d "drop suspected"
  (false positives, D40; A7d's clean margin rested on about 12 distinct E_z releases) and 1 "A2/I1 failed" after the
  carry loss of s28149. Since then the A7d row is C2c (P-198, a monitor-rule change before the freeze, after the D41
  replays) and the P2/P4 rows are new (P-195); all were first tested on development seeds (§0.17), then in rounds 2 to 4. The pilot of record, PR4, had over 10 clean tours: A2/I1 retries 0 (in 0 tours); R2 fires 0 and `jam_stop` 0 over 60 turns; SAFE_STOP 0; A7d drop stops 0 (SAFE_STOP reasons naming A7d; D36 section g). C2c re-checks and the D42 rules in the same round: 83 releases of arm A, 20 of them over the edge E_z; 2 looked at twice (s28176 handoff 13 and s28179 handoff 9, both E_z, both ok after 0.30 s); 0 drops, 0 fail-safe stops; the more patient part acted in none, and the rule of P-198 alone would have stopped none; start guard 0 shifts and 0 stops; carry rule 0; "A empty" 0.
- `criteria.py`'s copies of the I1 witness 0.3 N, `JAM_FT_N` and `JAM_STALL_HOLD_S` are documented only: no record
  field carries them. `R2_N` is checked only as the recorded rule setting (`online_rules["R2"]`), not per firing
  (`FACT`: `criteria.py:118-124`, `:437-441` at `e3fa63b`).
- **Rule (`PROPOSAL`):** nothing in this table, in the controller settings of §2 or in the criteria of §5 is changed
  after the freeze. A false alarm or miss in the scored run is a result. Every change made after a practice round needed the user's approval and another round (§0 items 12 and 16 to 19). **For the round of record (P-210 (2), read for PR4):** only scoring, report and documentation changes may follow without a new round (two programs outside the controller list, `run.py` and `selfcheck.py`, change all the same: §9.1, row P-210 (2)); any change under the frozen controller paths (this table's online rules, the controller settings of §2, the compiler) voids PR4 as the round of record.

## 9. Decisions
### 9.1 Decided
**D1-D11 (P-183; kept as written for the record).** **Decided 2026-12-08/09 (`docs/DECISION_LOG.md` P-183, P-184):**
every item as recommended below, except D1. D1 became (b), exclude edge 5, after the offline investigation
(`D28_g4_planner/EDGE5_CORE_ROTATION_NOTE.md`); edge 6 was excluded as well (P-184). D10's pilot plans are compiled
(`D28_g4_planner/results/compiled/pilot_d10/`, draws 528145-528150, 6/6). The body (§3-§7) carries every decision;
the text below is the original question.
1. **D1 — New edge 5 and the 2.0° core-rotation limit.** 28129's two runs of edge 5 (reverse turn at B's +y pose,
   straddle hold) gave 1.973° and 1.975° against 2.0°. Options: (a) keep edge 5 and the limit as is; (b) exclude edge 5
   from the eligible set (coverage to be recomputed offline); (c) investigate first: trace-based RCA of the two turns and
   a few runs of edge 5 on both holds on development seeds, then (a) or (b). **Recommended: (c)**, then decide; the 2.0°
   limit itself stays (justified from the task, about 1 mm at the corner radius, G2 §8 item 8; lowering a limit's
   strictness after seeing data is excluded by VALIDATION_PLAN's threshold policy). **Decided: (b)** (P-183 D1).
2. **D2 — Sample size.** Options A/B/C of §6. **Recommended and decided: B (20 clean tours, 10 per hold; all c1 since P-211 (a)).**
3. **D3 — Scored seed block.** **Recommended and decided: 33000-33999** (sequence draws 533000-533999), after the
   search of §3.4 is repeated and recorded.
4. **D4 — A2/I1 retries in clean tours.** Options: (a) a successful retry is allowed and reported; (b) any online rule
   firing in a clean tour fails it. **Recommended and decided: (a)**, every retry reported as a possible false alarm; a
   SAFE_STOP in a clean tour fails it.
5. **D5 — Void starts.** Options: (a) a failed pre-t0 check fails the trial (G2); (b) void, replaced from a reserve.
   **Recommended and decided: (a).**
6. **D6 — Plan exclusions and compile failures.** **Decided:** counted, listed and reported, not gate failures; stop
   before freeze if they exceed 5 % of draws.
7. **D7 — Fault placement.** **Decided: first eligible operation** after the first turn; the "early faults only" limit
   is stated.
8. **D8 — Per-handoff pose change and segment totals.** **Decided:** per-handoff pose change judged if its computation
   is in place and checked on all recorded clean tours before the freeze, otherwise reported only; segment totals
   reported only.
9. **D9 — Holds.** **Decided: both holds, balanced; since P-211 (a) c1 only.**
10. **D10 — Pre-freeze pilot on random sequences.** **Decided: yes**, 4-6 random six-move tours at the final code on
    seeds 28145-28150 (not eligible for scoring). P-185 (1): run through `E9_scored_g4/run.py` in a non-scored mode;
    it is also the kill-and-resume smoke run and the peak-RSS measurement.
11. **D11 — Concurrency of the scored run.** **Decided: one at a time** (unless measured peak RSS shows two fit and the
    user agrees).

**Answers recorded since revision 2a** (P-186 2026-12-11; P-187 2026-12-11/12; "brief #n" =
`docs/ROADMAP_DECISION_BRIEF_2026-12-10.md` §4 item n; "Q" = revision 2a's §9.2 question; all as recommended):
- Brief #1 a (P-186 (1)): the D10 pilot runs the 6 committed tours 28145-28150 (`trials.json`, `734e6ad`).
- Brief #2 a (P-186 (2); Q3, formula): `min_free_mem_gb` = max(2.0, 1.5 P) rounded up to 0.5 GB; the pilot runs at
  the provisional 2.0 (§7.3).
- Brief #3 a (P-186 (3); Q3, per-tour check): below the threshold before a tour the runner waits (60 s polls, logged,
  at most 6 h), then interrupts; coded after the pilot (§7.3, §12 item 14).
- Brief #4 a (P-186 (4)): the per-handoff pose change is judged in clean tours and in TF1's non-faulted handoffs; a
  D10 NOT_CHECKABLE means a fix and a pilot rerun, a D10 FAIL goes back to the user (§5.3). Extended by N-R3-1 b.
- Brief #5 yes (P-186 (5)): foreground launch in the user's own WSL terminal (§7.3).
- Brief #6 a (P-186 (6)): no full-state dump in G4 records; G5 S3 re-simulates deterministically (§7.1, §12 item 13).
- Brief #7 a (P-187; Q1): stored-pass clause removed; a record carrying a `pass` key is INVALID (§5.6).
- Brief #8 a (P-187; Q2): runner reasons `OTHER`; verdict reason from the first failing criterion by Appendix A,
  report only (§7.1).
- Brief #9 a (P-187; Q4): pre-fault turns in fault tours judged (§5.2).
- Brief #10 a (P-187; Q5): TF5 branch (ii) accepted in S1; latency judged against whichever rule stopped (§4.1, §5.5).
- Brief #11 a (P-187; Q6): n = 2 fault tours per fault, one per hold (§4).
- Brief #12 a (P-187; Q7): sub-blocks and parity of §3.4; §7.6 re-run trials 33000 and 33001.
- Brief #13 a (P-187): a fault draw with no eligible operation is a §3.3 skip (§3.3 (3)).
- Brief #14 a (P-187): zero-diff rule for the regression and `indep_check` (§10 item 5).
- Brief #15 a (P-187): scored concurrency 1 (§7.3).
- Brief #16 a (P-187): "0 skipped" by process split (§7.8).
- Brief #17 a (P-187): Phase-4 tasks 1 and 7 are outside G4 and move to G6 (§12 item 12).
- Brief #18 a (P-187): compute cap about 5 machine-days for D10 plus scored G4, including resumes (§6).
- N-R3-1 b (P-187; extends P-186 (4)): TF1's faulted handoff is also pose-judged after its successful retry (§5.3).
- N-R3-2 A (P-187): carry displacement reported only, plus the 0.10 mm RCA trigger; B rejected; disclosed (§0.11,
  §5.3).
- N-R3-3 a (P-187): §7.6 scored re-runs via `selfcheck.py --as-runner-worker`, disclosed (§7.6).
- N-R3-4 a (P-187): the real-simulation selfcheck test runs at the freeze commit (§7.8).
- N-R3-5 a (P-187): revision 3 applied after the D10 pilot.
- N-R3-6 a (P-187): "final code" for D10 = the controller paths; zero diff from the pilot commit to the freeze commit,
  recorded; runner, criteria and verdict code may change and the pilot records are re-judged at the freeze commit
  (§0.2, §10 item 5).
- N-R3-7 a (P-187): D32's four-arm replay authorised after the pilot when machine time allows, not blocking the
  freeze (§12 item 10).
- N-R3-8 a (P-187): skipped-draw vocabulary; D6 counts from the manifest, command-line counts a cross-check (§3.3 (6)).
- N-R3-9 a (P-187): the G4 report includes the D31 ledger update, reported only (§12 item 11).
- G-3 a (P-187): the G1 frozen-set drift (`4ce7c7a`, `a49d119` `cube_solve`) accepted as additive, as P-149;
  `cube_solve` stays out of every G4 frozen path; no code change (§2).
- Scored-list formats of `g4-prereview-fixes` `8cf86da` (P-187): skipped-draw entry `{seed, r, reason[, draw_seed]}`;
  re-run trials named in `selfcheck_rerun`; each hold gets exactly half of each block (§3.2-§3.4).

**Answers recorded in P-188 (2026-12-12, approving `docs/G4_OPEN_DECISIONS_2026-12-12.md` §5 as recommended, with G-1
decided before any pilot record) and P-189 (2026-12-12):**
- D-1 a (P-188): in a TF1 tour a successful A2/I1 retry at another handoff fails S6 (as coded; §5.5).
- D-2 a (P-188): handoffs and reorients before the fault in TF2-TF5 tours are judged under §5.3 (§5.3).
- D-3 a (P-188, order changed by P-290): the five fault-kind tours, seeds 28135 TF1, 28137 TF2, 28139 TF3, 28141 TF4, 28143 TF5, plans compiled with the final allowed set, then `verdict.py --mode smoke`; **after the freeze commit, at the frozen code, before the scored run**, outside the P-187 #18 cap (§0.15, §2, §10 item 11, §12 item 14). If one of them fails, the scored run does not start (P-300, rule 5).
- D-4 a (P-188): smoke mode refuses to start or resume with a dirty frozen path; each STARTS line logs
  `git status --porcelain` (§7.3).
- D-5 a (P-188): all environment-gated tests run at the freeze (§7.8).
- D-6 a (P-188): conditions after a scored NOT PASSED (§6).
- R3-79 a (P-188): zero-diff base `e3fa63b`; `src` = the `FROZEN_PATHS` entries (§10 item 5). **Base moved by
  P-193 (d)** to the commit of the pre-freeze pilot of record; the path rule is unchanged.
- G-1 c (P-188): rank-8 carry excluded by a 10 mm carry-only, no-hull stand gate in `Compiler.carry`, decided before
  any D10 record (§0.3, §0.14, §2, §3.1, §6, §12 item 3).
- G-4 a (P-188): carry end-grasp tolerance stays 1e-6 for G4; 1e-4 is a G6 question (§2).
- MEM a (P-188): the scored `min_free_mem_gb` is taken mechanically from the D36 report; value recorded after the
  pilot (§7.3, §10 item 6).
- X-3 (P-188): P-186 (6) supersedes P-168 R-2's "keep state to re-render" clause for G4 records (§0.13).
- X-1 a (P-188): a `no_eligible_fault_op` skip counts in D6's "excluded" count; reasons listed separately (§3.3 (6)).
- X-2 b (P-188): a registered §7.6 re-run key with no identical result leaves the verdict PROVISIONAL; a non-identical
  result is INVALID (§7.6).
- T-split (P-188): the separate G3 test process is a clarification of P-187 #16 a (four processes; §7.8).
- F-order a (P-188): the reported failure reason comes from the first failing criterion in section order (§7.1,
  Appendix A).
- O-2 (P-188): the pilot counts as closed only when the D36 report's `status.run_state` is `COMPLETE`; if
  `INCOMPLETE`, the user chooses a manual resume or abandonment (§0.2, §10 item 7).
- `min_free_disk_gb` = 5.0 (P-189; §7.3).

**Answers recorded in P-190 and P-191 (2026-12-12, before the first D10 record; §0.13):**
- P-190: "all tests, 0 skipped" at the freeze includes `experiments/D36_pilot_report/test_report.py`; the other
  `experiments/**/test_*.py` files (D13, D14, D15, ER9, G3, P2) are listed, not run (§7.8).
- P-191: P-188 D-2 a's "judged under §5.3" includes D8's per-handoff pose criterion: in TF2-TF5 tours every completed
  handoff before the fault op is pose-judged, as in a clean tour; the faulted op and later ops are not (§5.3).

**Answers recorded in P-192 (review 1 NR1, NR2; approved before any pilot result was seen, see P-192's timing note
and §0.12) and P-193
(2026-12-12, after the D10 results and the D40 RCA):**
- P-192 NR1 a: a scored run that stops after one or more scored records have failed is NOT PASSED, final once every
  other pending input is resolved; missing records are reported (`criteria.FAILED_WHILE_INCOMPLETE_RULE =
  "not_passed"`; §5.6). Folded into §5.6 on 2026-12-18.
- P-192 NR2 a: plan provenance, scored-list rule R10 and the freeze-time recompile `plan_provenance.py`, which joins
  `FROZEN_PATHS` with its test (§3.3 (2), §3.4).
- P-193 (a): the D10 pilot is a negative pre-freeze feasibility result, preserved, not re-run or re-judged to a
  different outcome (§0.2, §0.16).
- P-193 MEM: scored `min_free_mem_gb` = 2.0 GB, six-move tours only (§7.3).
- P-193 (b): seeds 28145-28150 and every D40/D41 seed are development data; fresh disjoint seed range for the next
  pre-freeze pilot, committed before it runs (§3.4).
- P-193 (c): carry fixes P1, P2, P4 approved for implementation on branches, each requiring a new pre-freeze pilot after
  merge; the A7d change waits for the D41 replays and a separate user decision (§10 item 3; decided by P-198, C2c).
- P-193 (d): zero-diff base moved from `e3fa63b` to the commit of the next pre-freeze pilot (§10 item 5).
- P-193 (e): at most 2 fix-and-re-pilot rounds before the freeze (D10 = round 1); every pilot reported (§0.16,
  §12 item 15).

**Answers recorded in P-194 to P-198 (2026-12-12/13, after the D10 results and the D40/D41/D43/D44 analyses, before
any round-2 record; §0.12, §0.17):**
- P-194: memory fixes F1 (RCA diagnostic log off in tours) and F2 (`Handoff.trace` in preallocated float64 blocks)
  ride on `g4-carry-fixes` and add no pilot round; accepted only if the 29899 c1 regression to handoff 5 is
  bit-identical (`FACT`: it is, `04365de`); F3 not approved before G4 (§2, §7.3).
- P-195: carry-fix settings: P1 continuity 0.2 rad on every joint (compile failure "continuity"), P1 also unwinds B's
  `turn_y` grasp candidates; P2 start guard 0.2 rad after an exact-2π shift, "carry/transit start discontinuity",
  KNOWN; carry speed caps TRANSIT_RATE on the first carry segment and 3.0 rad/s on planned segments; P4 carry-loss
  rule (aperture outside 55.01-56.51 mm for 2 samples, B F/T change > 5 N against the mean of the first 20 carry
  samples, B tracking error > 10 mm) → "carry loss suspected", UNKNOWN; "A2/I1 failed (A empty)" below 45 mm,
  UNKNOWN; carry audit failures in `missed_detections`; registration in the criteria and `FROZEN_PATHS`; merge only
  after the bit-identical P-194 regression; plans compiled before P1 not used for the next pilot (§2, §3.3, §5, §8).
- P-196: round-2 pilot of record: seeds 28151-28199 fresh and inside `SEEDS_OK`; option C (compile 28151-28162, run
  28151-28160, top up with 28161 then 28162 until >= 15 E_z releases; E_z share reported against about 28 %); holds
  by seed parity; label `PR2`; kill-and-resume repeated; preconditions (merges, P1 compile, `check_plans.py`, commit
  before launch, compile alone); launch commit = zero-diff base; round 2 the last of at most 2 (§0.2, §3.4, §10
  items 5, 7b).
- P-197: (1) a scored record without any D42 field fails (NOT_CHECKABLE under "8 thresholds"); smoke and D10 records
  judged as before; (2) the three D42 stops keep failure category OTHER, `FAILURE_REASON_TABLE` unchanged, no new
  criterion id, the report shows the stop reason (§5.1, §7.1, Appendix A).
- P-202 (2): the reason of a stopped clean tour names its cause (Appendix A; `docs/G4_REASON_MAPPING_PROPOSAL.md`),
  approved on condition that no D10 pass/fail outcome changes (checked: none changes; the four stopped D10 tours
  report ROBOT_COLLISION / HANDOFF_FAILURE instead of OTHER). Amends P-197 (2) for clean tours only; report only.
- P-204 (3): part D of the same mapping (`docs/G4_REASON_MAPPING_PROPOSAL.md` RM-5): a `jam_stop` names `EXCESS_FORCE`
  and an unregistered stop reason keeps `OTHER` even when other failures remain, as G6 (`g6_reasons.py` M6e, M6z);
  approved on condition that it is validated in a throwaway clone, leaves every D10 pass/fail and first failing
  criterion unchanged (checked: unchanged, and the four D10 reasons too) and is reviewed before it is applied.
- P-198: A7d detector C2c (window start and 0.11 N unchanged; re-check on mean < −0.11 N or slope > 2.5 N/s; drop
  otherwise; fail-safe drop 0.6 s after the window start); B's aperture-band status and A's gripper actuator
  force/ctrl logged only; partial-load drops disclosed as missed; D45 stage 0 injection tests after the round-2 pilot
  and before the freeze, with separate approval of machine time and the `inject.py` wrapper; criteria's A7d
  consistency checks and TF5 latency updated (§0.17, §4.1, §5.5, §8, §12 item 16).

**Answers recorded in P-199 (2026-12-18, `63212ad`; while the round-2 plans compiled, before any round-2 record):**
- P-199 (1): every round-2 tour that runs counts for the pilot's pass/fail and its `PILOT` values, 28161/28162
  included had the E_z top-up added them; the 10-seed core figures are reported alongside (§3.4; `FACT`, `420fdef`:
  no top-up was needed).
- P-199 (2): no automatic third pilot round if round 2 fails (P-193 (e) stands); RCA, then a user scope decision. If
  round 2 passes, only scoring, report and documentation changes may follow without a new pilot; any change under the
  frozen controller paths voids the round-2 pilot as the pilot of record (§0.17 (c), §8).
- P-199 (3): the P-188 D-3 fault smoke tours run after the round-2 pilot, on the code to be frozen (since P-290: after the freeze; §0.15, §10 item 11).

**Answers recorded in P-200 to P-310:** P-200 (pass rule of a round, memory value, self-check record); P-201, P-290 to P-294 (D45 stage 0 approved, moved before the freeze, flown); P-202 (2), P-204, P-206 (the set of freeze edits, names of causes); P-207 (PR2 failed); P-209 to P-212 (third round, one-layer grips only); P-217 (tools for the scored list); P-222 to P-224, P-228 (PR3 and its exception); P-227 (two known risks); P-277, P-281 to P-284, P-286 to P-289 (fourth round with aiming and the more patient drop check; on `main`); P-256, P-271, P-275 (aiming tried beforehand); P-278, P-299 (gaps of the plans); P-295, P-296 (the exception for TF5); P-297 (the second judge follows this text); P-298 (freeze prepared); P-300, P-303 (six rules, the words and four more points; below and §0 item 12); P-305 (stored states); P-306, P-307, P-310 (the 30 scored plans and their gaps).

**The six rules of P-300 (2026-12-30, before any scored plan existed), word for word as the user read them:**
- **Rule 1** (§3.3 (3), (4), (6)): "If arm A can't reach a position in a drawn tour, the next one drawn replaces it, within the same 5% limit."
- **Rule 2** (§5.6, §7.3): "If our own program crashes during a planned-fault tour, the test counts as not passed. The written rules contradict themselves here."
- **Rule 3** (§5.5, §8): "If the drop check never saw arm A's fingers open, the tour fails, because nothing was checked."
- **Rule 4** (§5.6, §2): "The test only passes if both judges say so and agree on every tour. The second judge is frozen too."
- **Rule 5** (§0.15, §10 item 11): "If a planned-fault practice tour fails after the freeze, the scored test doesn't start. We find the cause, then you choose."
- **Rule 6** (§6, §7.3, §7.6), Fixed rules for interruptions and long runs: "An interruption from outside, such as a power cut, a restart or low memory, is always resumed. Lost tours are flown again and must come out identical." "One crash of our own program ends the test as not passed, even in a repeat after 30 good tours. Our program using too much memory counts as a crash." "A second interruption without a provable cause also ends it as not passed." "After 120 hours of computing, the run continues and I tell you, instead of stopping. This makes passing easier; I expect about 60 hours."

**Earlier decisions that changed (the old rows keep their text):**

| Row | Said | Holds now |
|---|---|---|
| P-183 D9, D2; P-187 #12 a | both grips, balanced; even seeds one layer, odd seeds two | one-layer grip (c1) in every tour (P-211) |
| P-193 (e), P-209 | at most two practice rounds; then three, and "round 3 is the last" | four. PR4 exists because the user allowed it (P-277), after round 3 had passed. A fifth does not follow by itself |
| P-198 | drop check: no load and flat, then stop | the same, but as long as arm B's width lies in 54.68 to 56.18 mm it looks again; the stop after 0.6 s stays, and so do the limits 0.11 N and 2.5 N/s (P-277, P-284) |
| P-211 (a) | "the controller code and the G4 gate text are unchanged" | the gate text is unchanged; the controller has two changes, aiming and the more patient drop check (P-284) |
| P-211 (b) | scope phrase of every pass statement | the new phrase of §5.7 |
| P-211 (d) | PR3 tests "with c1 receives the PR2 controller passes every tour" | PR4 tested "with c1 receives, aiming and the more patient drop check the controller passes every tour". No pooling with PR3 or with the ten aiming tours; no tour is taken out afterwards |
| P-210 (2) | after a pass only scoring, report and text may change | read for PR4: any change of a controller path voids PR4 as the round of record. Two programs beside the robot's own change after PR4 although they are neither scoring nor report: the runner (`run.py`) and the re-run tool (`selfcheck.py`), §0 item 12. **The user has approved this exception (P-303 (5)).** |
| P-212 (1) | seeds 28173 to 28199 are a reserve | 28173 to 28182 were PR4's; 28183 to 28199 stay free |
| P-212 (2), P-188 (O-2) | one planned stop and one restart; after a break the user chooses | for PR4 up to six starts by a rule written before the launch; it needed two |
| P-212 (3) | no controller path changes | the controller list grew from 41 to 45; the frozen list from 82 to 87, and with the freeze to 97 |
| P-212 (5) | memory value from PR2 and PR3; self-check record and base from PR3 | memory value from the largest of PR2, PR3 and PR4 (still 2.0 GB); self-check record `PR4/s28173`; base PR4's launch commit |
| P-185 (2), P-187 #10 a | TF5: the stop must come at most 0.2 s after the last contact; without a last contact the tour fails | the same 0.2 s, with the one exception of P-295 (§5.5) |
| P-183 D6, P-187 | a drawn tour is replaced if it cannot be planned or compiled or has no place for its fault | also if a path touches (P-278) or arm A cannot reach a turned place (P-300) |
| P-188 D-3, P-199 (3), P-201 (3), P-210 (3), P-212 (6) | planned-fault tours before the freeze, then D45 | D45 (done, P-294), freeze, planned-fault tours, scored run (P-290) |
| P-187 #18 a | 120 hours: stop and ask | 120 hours: go on and tell the user (P-300, rule 6) |
| P-257 | the final test with the current robot is not prepared now | replaced by P-277 |

**Not touched:** the limit of 2.0 degrees and every other limit, the 0.2 s of TF5 included; a stop in a clean tour fails it (P-183 D4); the seeds of the scored run (33000 to 33019, 33500 to 33509); 20 clean and 10 fault tours; no force that knows the target (P-16).

### 9.2 Items that were open, and what became of them
- O-1, the A7d watch keeps its rule of P-184 (3), and O-2, a release still being looked at when it ends counts as a drop: both stay as coded and as flown in every round since; no row names them. O-3, O-4, O-5 A: P-202 (2). O-6 and O-7 (self-check record, memory value from the round of record): P-212 (5). O-8 (planned-fault tours: c1, no real-worker file test): P-202 (2), P-290, §0.15. O-9 (what may follow a passed round): P-210 (2).
- D45 stage 0 was flown before the freeze (P-294; §0.17 (d)). D32's four-arm replay was not (§12 item 10).

## 10. What had to be finished before the freeze (status 2027-01-01)
1. Step-4 fault development and pilot. **Done** (`3e973f6`, `1a78321`; P-184 `68d6b97`). Fault block sizes decided
   (P-187 #11 a).
2. D1-D11. **Done** (P-183 `5a62bf9`; edge-5 note `8f16997`). Brief #1-#18, N-R3-1..9, G-3: **done** (P-186,
   P-187). D-1..D-6, R3-79, G-1, G-4, MEM rule, X-1..X-3, T-split, F-order, O-2: **done** (P-188 `3c22213`);
   `min_free_disk_gb`: **done** (P-189 `2b2991b`). NR1, NR2: **done** (P-192). D10 outcome, MEM value, seeds, carry
   fixes, zero-diff base, round limit: **done** (P-193 `0d94393`). F1/F2: **done** (P-194). Carry-fix settings and
   labels: **done** (P-195, `47b25e3`). Pilot of record design: **done** (P-196, `f263c1d`). D42 fields in scored
   records, category OTHER: **done** (P-197, `0c4a053`). A7d change C2c: **done** (P-198, `27a0e8a`). Round-2 counting
   rule, failure path, D-3 order: **done** (P-199, `63212ad`). Everything after that: §9.1, P-200 to P-310.
3. Code. **Done on main:** scored runner (`f2544bf`), `integrity.py` (`f2544bf`), independent criteria (`a1c2a7e`),
   P-185 field reading and TF5 last-contact latency (`ff6148d`), static controller-blindness test (`d3e5454`,
   `e521af9`), P-185 (1) interface and fields merged (`de6b231`, verified `460cec1`), `analyze_faults` S5 branch (ii)
   label (`90abc34`), runner messages (`ff1a267`), revision 2a (`e3f58f0`: frozen-path coverage test, D8 in
   `criteria.py`, TF1 rule, runner file names in `handoff_pose.py`), verdict driver and re-run tool (`19579f0`).
   **Done on branch `g4-prereview-fixes` (PF, `27a0f2d` when first read), merged into main after the D10 pilot**
   (addendum §4 step D; merge commit `6b520cf`, 2026-12-13, `FACT`):
   - `g4-lowmem-wait` (`5d0b43c`, `7060f9e`; PF is built on them): per-tour low-memory wait, `mem_wait`, tours
     submitted one at a time (P-186 (3); §7.3).
   - `8cf86da` (pre-review B1, B2, B4): pending-input clearing (`verdict.pending_inputs`; §5.6); record/plan/fault
     binding (`integrity.binding_problems`, `criteria.aggregate` block/kind; §5.6, §7.5); `scored_list.py` rules R1-R9,
     `scored_trials.json` frozen and written at the freeze (§3.4); `JUDGE_HANDOFF_POSE = True`.
   - P-187: `g4-p187-criteria` (`b304ab6`, merge `182c236`: stored pass INVALID, failure-reason table and order,
     pre-fault turns judged, TF5 branch (ii) in S1 and `tf5_latency`, the N-R3-1 b faulted-handoff rule, carry values
     from the traces of clean and TF1 records with the 0.10 mm RCA trigger) and `g4-p187-list` (`b5f5058`, `f29a547`,
     merge `ed36222`: the `scored_list.py` parameters of §3.4, n = 2, hold parity, sub-blocks, re-run seeds
     33000/33001, D6 counts from the manifest, the reason vocabulary, the list skeleton); X-1 a `d5db8b0`; P-189
     `4153c80`.
   - P-188: D-2 a (`cda7de9`, merge `fc2748b`); D-4 a dirty-frozen-path refusal and STARTS porcelain (`415f163`) and the
     D-5 a / T-split freeze test procedure `tools/freeze_tests.sh` (`e3afed0`; merge `34dd8ee`); per-start notes in
     the verdict (`1c46e01`, merge `d7e1c01`); the G-1 c gate in `compile.py` (`dc8c66c`, merge `27a0f2d`; D39 static
     verification). P-190: `691ef48`. D-1 a, G-4 a, X-2 b, T-split and O-2 need no code.
   - Test counts at PF (`FACT`: `pytest --collect-only` in WSL, parametrised cases counted): `test_g4_handoff_pose.py`
     445, `test_g4_criteria.py` 306, `test_scored_g4_runner.py` 100, `test_g4_verdict.py` 38,
     `test_g4_fault_analysis.py` 38, `test_g4_frames.py` 26, `test_g4_scored_list.py` 23, `test_g4_selfcheck.py` 19
     (its real-simulation test skipped unless `G4_SELFCHECK_REAL_SIM=1`), `test_d28_carry_stand_gate.py` 14,
     `test_d28_seq_tour_static.py` 14, `test_freeze_groups.py` 9, `experiments/D36_pilot_report/test_report.py` 27
     (PF's copy; main's is newer, `ff01715`).
   **Review-1 fixes, merged with PF into `main` (`6b520cf`)** (`FACT` per the merge message and the greps cited in §2,
   §3.3, §5.1, §7.1, §7.3, §7.6 at `aea37cc`; not re-reviewed here): branch `g4-review1-verdict` (`2bbb0b5`: NB2
   item 1, NB3, the NR1 mechanism, now with its rule set by P-192, NR3's comments); branch `g4-plan-provenance`
   (`f693bb7`, `eeef734`: NR2, decided by P-192); runner side (NB2 items 2-6: `FROZEN_PATHS` and coverage roots, the
   opened-files test `tests/test_g4_opened_files.py`, `mem_wait` in scored mode, thread pins, the `-O` refusal, the
   STARTS hash chain).
   **Moved to the freeze step** (review 1 NB1, NB2 item 7; P-202 (2)): plan checks of clearances and
   excluded edges, `check_plans.py` G3 and G6 (§3.3 (2)). **Waived** (NB2 item 8): the `AuditedSim` test, disclosed
   in §7.7. The final frozen-path list: §2. Tests: §7.8.
   **Done in `c5edce0` (scoring/report code and docstrings only):** the stale `PROPOSAL` docstrings of `scored_list.py` R10 and `plan_provenance.py` (D-6);
   `SKELETON_CONFIG["min_free_mem_gb"]` = 2.0 (P-193; D-7); `verdict.py` `run_stopped` finality for P-192 NR1 a (D-4).
   **Code after the D10 pilot (P-193 (c), P-194, P-195, P-197, P-198): done and merged into `main` (`6b520cf`)**:
   - **P1 compiler continuity** (P-195; `compile.py`, `g4-carry-fixes` `23f1597`): `q_grasp` unwound onto `q_app` on
     J1/J3/J5/J7 (A and B candidates); continuity 0.2 rad on every joint, a violation a compile failure of kind
     "continuity" (§2, §3.3 (2)). `FACT` (D42): recompiles of 528149 and 528145 have no continuity violation; P1 changes
     plan bytes even when the chosen candidate is unchanged, so plans compiled before P1 are not used (P-195); the
     pilot of record's plans also pass `pilot_r2/check_plans.py` (P-196).
   - **P2 start guard and carry speed caps** (P-195; `seq_tour.py`, a controller path): exact-2π shift, then
     SAFE_STOP "carry/transit start discontinuity", KNOWN, if any joint is still > 0.2 rad off; TRANSIT_RATE on the
     first carry segment, 3.0 rad/s on planned segments (§8; DISCREPANCIES D-10).
   - **P4 carry-loss rule and "A empty"** (P-195; `seq_tour.py`): §8 rows; carry audit failures in
     `missed_detections`; registered in `criteria.py` and `analyze_faults.py` (`b1400e9`); D42 fields required in
     scored records, category OTHER (P-197, `baf71b9`, `0c4a053`; §5.1, §7.1, Appendix A; in a clean tour the reason
     names the stop rule if nothing else fails, P-202 (2)).
   - **F1/F2** (P-194; `seq_tour.py` `rca_log_off`, D26 `handoff.py` `TraceBlocks`; `579a431`, `0742093`).
   - `FACT`: `g4-carry-fixes` merged into PF in `30c7a7c` after the P-194 regression came out bit-identical
     (`04365de`, run by the user 2026-12-12), as P-195's merge condition requires; new tests
     `tests/test_d42_carry_fixes.py`, `tests/test_d42_memory_fixes.py` and the data they read are in `FROZEN_PATHS`
     (`837e441`, `ca770c8`).
   - **A7d C2c** (P-198; `002e3a9`): `seq_tour.py` `a7d_window_decision`, `A7D_SLOPE_N_S`, `A7D_HORIZON_S`, window
     log; `criteria.py` C2c chain consistency, `online_rules["A7d_c2c"]` required in scored records (DISCREPANCIES
     D-2). Verified before merge: D43 cross-check, executor and offline C2c agree on 199/199 cached releases
     (`d68b747`); D46 (`3d5f039`): 29899 regression bit-identical, D10 s28148 no longer stops at k7 (§0.17).
   - **Rounds 2 and 3:** done (P-207, P-223). **After round 3 (P-277):** aiming and the more patient drop check, written on a branch, read by a second reader, flown in PR4 from `15f7ade0`, on `main` since `80789369` (P-289). **After PR4** no controller path changed; scoring and tools did (P-295 to P-299; list in §0 item 12).
4. Scored plans compiled and hashed: **done on 2026-12-31**, compiler commit `40235ea2fe186a7b8134d92d61e3bb4fe5718d43`, 30 draws, 7.7 hours with one process; plans `d384f228`, list and gaps `7a1307bc`, made a second time with equal values (P-306, P-307, P-310; §3.3 (2)). The 5 % rule, the plan checks, the gaps and the recompile of every draw: §3.3; the list and the seed search: §3.4 (with §11 item 8). Before that, draws 533000-533999 planned 1000/1000, planner only (D35 §4 (a)).
5. `indep_check.py` and the regression at the final code. **Done** at the P-184 code (`874558e`, `ec99c3d`) and at
   the merged P-185 code (`460cec1`). **Rule (P-187 #14 a, N-R3-6 a):** these results stand for the frozen code if
   `git diff --name-only <base> <freeze commit> -- <controller paths>` is empty, recorded in the freeze log; otherwise
   both are rerun at the freeze commit. Base and path set (decided, P-188 R3-79 a; **base moved by P-193 (d)**):
   base = `15f7ade005b271921b171b90ddaba53b8ac4451c`, PR4's launch commit (`pilot_r4/logs/HEAD_at_launch.txt`; the same in its manifest), no longer `e3fa63b` (the D10 pilot commit), with `src/rubiknetic` meaning the entries listed in `FROZEN_PATHS` (`__init__.py`, `cube_physics`,
   `cube_logic`). `FACT` (2026-12-30): on `main` no controller path differs from that base. On 2027-01-01, with the patches of the freeze applied: none of the 45 controller paths differs. The earlier bases were PR2's and PR3's launch commits.
   The `de6b231` → freeze diff over the same list is also recorded for P-187 #14 a. `FACT`: P2, P4, C2c and F1 change
   `seq_tour.py` and F2 changes D26 `handoff.py`, both controller paths, after `de6b231` (merged `6b520cf`), so that
   diff is not empty: by P-187 #14 a's "otherwise both are rerun", `indep_check.py` and the bitwise regression are
   rerun at the freeze commit (about +2 h; the 29899 c1 regression was already bit-identical after these changes,
   `04365de`, `3d5f039`, but `indep_check.py` has not been rerun on them); the pilot-of-record → freeze diff must still be empty (N-R3-6 a). Since then aiming and the more patient drop check changed `seq_tour.py` as well (P-277). Both run at the freeze commit (P-187 #14 a), so their outcome cannot stand here. It stands in the log, and no planned-fault tour and no scored tour starts before both have passed.
   `FACT` (addendum; open-decisions brief §2.7): `git diff --name-only de6b231 e3fa63b` over the controller paths with
   all of `src/rubiknetic` lists only `src/rubiknetic/cube_solve/{__init__,facelets,solver}.py` (`a49d119`, additive,
   off the scored path, P-187 G-3); over the three `FROZEN_PATHS` entries it lists nothing. Controller paths (brief
   #14): `seq_tour.py`, D26 `handoff.py`, `signals.py`, `tour.py`, `two_arm.py`, `layout.py`, `fresh_run.py` and its
   imports (G3_env diagnostics and squaring), `src/rubiknetic` (its `FROZEN_PATHS` entries, as above). Every diff of
   a controller path since `de6b231` is listed (from `e3fa63b`: P2/P4/C2c/F1 in `seq_tour.py`, F2 in `handoff.py`). The selfcheck runs at the freeze commit in any case (§7.8).
6. Peak memory per tour and threshold. **Done** (P-193): from the D10 records (`peak_rss_mb`) by the rule of §7.3,
   read mechanically from the D36 report (P-188 MEM a): P = 1.111 GB (1138 MB), scored `min_free_mem_gb` = **2.0 GB**,
   six-move tours only (§7.3 caveat). Re-derived from PR2, PR3 and PR4: unchanged (P-212 (5); §7.3).
   `min_free_disk_gb` = 5.0 (P-189; §7.3).
7. D10 pilot and report. **Done, negative** (P-193 (a)): trial list (`734e6ad`), plans (`a01ce92`), launcher
   (`e3f58f0`); the run (restarted at `e3fa63b`, 2026-12-12T04:50:25Z, after a first start at `4c8a818` that wrote no
   record): COMPLETE, 2 of 6 tours passed; kill and resume worked; results and D36 report `e522e44`
   (`d10_pilot_final.md`); RCA D40 (§0.16). Its smoke verdict at `e3fa63b` stands as recorded (P-193 (a)).
   **7b. Rounds 2 and 3.** PR2 failed, 7 of 10 (P-207); PR3 passed under an exception (P-223); §0 item 18.
   **7c. Round 4, the pilot of record. Done, passed** (P-287 to P-289): run state COMPLETE, 10 of 10 records, all ledgered; two starts at `15f7ade`, the first ended by the planned stop behind s28173, which start 2 reconciled and did not fly again; results `a731b61d`. Both judges agree on all ten tours; 60 of 60 turns, 166 of 166 judged handoffs, 47 of 47 carries. D8, carries, stops: §5.3, §8.
   **7d. D45 stage 0.** Done (P-294; §0.17 (d)).
8. Reviews of this text and of the freeze patches (the readers were AI assistants, not persons): the whole text was last read on 2026-12-30 (`experiments/E9_scored_g4/patches/r4/REVIEW_TEXT_R4.md`, closing look): "Must change first: M1 to M6, word for word as above. Then: may be shown to the user and merged as preparation."; all of it was worked in (`ca49dae2`). The places closed on 2026-12-30 by P-303 were read after that (`REVIEW_R4.md`). What was added on 2026-12-31 (the numbers of the scored plans, §12 items 33 and 34) and the places filled in on 2027-01-01 were compared with their sources by the AI assistant that made the freeze. The eleven places and row P-312 were then read by a second AI assistant, who had not written them (2027-01-01): first word "MUST CHANGE FIRST" (the correction in §0 item 12 was too kind; five points), worked in; read once more, one source corrected, then nothing wrong. The freeze patches: `REVIEW_R4.md`; approval of the freeze: P-312, the user's yes of 2027-01-01 (after P-311); it came into the log with the freeze commit itself. The commit's number and the outcome of the tests at it stand in the row after it.
9. P-184 TF5 changes verified. **Done:** reruns (`49c989a`, `0e77962`), regression (`874558e`), `indep_check.py`
   (`ec99c3d`), S5 label (`90abc34`); S1 and `tf5_latency` for branch (ii) (P-187 #10 a; `b304ab6`, PF, synthetic
   tests only: no recorded tour has stopped by branch (ii)).
10. TF5 latency from last contact. **Done** (P-185 (2), `ff6148d`).
11. **Planned-fault tours (P-188 D-3 a, order P-290).** The five planned-fault tours (28135 TF1, 28137 TF2, 28139 TF3, 28141 TF4, 28143 TF5; all c1) are flown **after** the freeze and before the scored run, at the frozen code (P-290, which changes the order of P-188 D-3). They had not been flown when this text was frozen. Their result stands in the decision log and in the G4 report, whatever it is. It changes no rule, no limit and no criterion of this text. **If one of them fails, the scored run does not start** (P-300, rule 5, as the user read it: "If a planned-fault practice tour fails after the freeze, the scored test doesn't start. We find the cause, then you choose."). No tour is flown a second time for it. The cause is worked out from the records, and the user then chooses. If the robot's program has to change, this text no longer holds for it: a new practice round and a new freeze come first (P-210 (2)). The TF1 tour is the first of its kind that is flown to its end with `phase_end_core_pose`, so the pose rule of N-R3-1 b meets a real record there.

## 11. Gaps and contradictions found in the sources (2026-12-08; updated 2026-12-10 and for revision 3)
1. `docs/DECISION_LOG.md` P-177 (3) says the sample size comes "from VALIDATION_PLAN G4"; `docs/VALIDATION_PLAN.md` G4
   gives none (its threshold policy leaves trial counts TBD until registered). P-178 (5) says "from the step-3 pilot
   and step (3)". This draft follows P-178 (5); N = 20 decided by P-183 D2.
2. *Resolved:* `STEP4_FAULT_BLOCK_PROPOSAL.md`'s status line and TF5 row were updated in `4b2d156`.
3. `seq_tour.py` `turn_audit` builds `ok_all` without G2's per-move core slip <= 1 mm (`core_slip_mm` is recorded;
   G2 judged it). `criteria.py` judges it from the raw value.
4. `analyze_c3.py` does not judge the magnet checks; `analyze_faults.py` reports cubie penetration only. G2 judged
   both; `criteria.py` judges both.
5. *Resolved (revision 2a/3):* computed from `phase_end_core_pose` (merged `de6b231`) by `handoff_pose.py` and
   `criteria.py`; judge/report decided (§5.3; P-186 (4), P-187 N-R3-1 b).
6. *Resolved:* `seq_tour` returns records to the runner and admits scored seeds only in a runner worker (`de6b231`).
7. `tests/test_g4_frames.py` pins D22 and D26 `tour.py` tables, not the turn directions in `compile.py` plans (the
   per-turn oracle checks them dynamically).
8. D28 planning draws 178000-178999 lie inside G3's "scored training starts 100000-189999" range
   (`PHASE_3_G3_PREREGISTRATION.md` seed table). They are offline symbolic draws, not simulation starts, so
   `INFERENCE`: no contamination; the overlap should be listed in the freeze-time seed search.
9. `two_arm.py:457` seeds the guard F/T noise with `default_rng(29000)`. `INFERENCE` (code reading, not confirmed
   through FreshArm): every tour may share one guard-noise stream, as G2 disclosed in §8 item 4.
10. `phases/PHASE_4_BIMANUAL_AUTONOMY.md` still says "NOT STARTED"; its tasks 1 (solver integration) and 7 (naive vs
    manipulation-aware planning comparison) are not covered by the G4 gate or by this draft (moved to G6, P-187 #17 a;
    §12 item 12).
11. Naming: D26's README says "one-layer" where `handoff.py` and `seq_tour.py` say `c1` (same 14 mm insertion).
12. (2026-12-10) §5.6's "stored pass differs from the recomputation" had no stored pass to compare: neither
    `seq_tour.py` nor `run.py` writes one (resolved, P-187 #7 a).
13. (2026-12-10) `analyze_faults.py` S1 expects A7d for TF5 and S5 expects KNOWN for any stop whose reason starts with
    "A2/I1", so a correct P-184 (2) stop "A2/I1 failed (A separated)" (UNKNOWN) would fail S1 and S5; `criteria.py`
    inherited this (`TF5_EXPECTED_RESTATED` TBD). S5 fixed in `90abc34`; S1 and `criteria.py` resolved by P-187 #10
    a (`b304ab6`, PF; §10 item 9).
14. (2026-12-10) §7.1 asked for "a failure reason per record from the taxonomy", but most reasons are known only after
    the verdict, and the taxonomy has no void-start category (resolved, P-187 #8 a, Appendix A).
15. *Resolved:* messages fixed (`ff1a267`); threshold rule §7.3.
16. (2026-12-10) §5.2 did not say whether pre-fault turns of fault tours are judged (resolved, P-187 #9 a).
17. *Resolved:* fields merged (`de6b231`) and present (`460cec1`).
18. (2026-12-10) §7.1's line citation for the record schema was stale (now cited by field); `analyze_faults.py` S1
    (TF3/TF4) and S6 read `ok_*` flags, against §7.5; resolved by naming `criteria.py` as the scored verdict (§5.5,
    §7.5).
19. (2026-12-10) `verdict.py` and `selfcheck.py` (`19579f0`) and their tests were not in `run.py` `FROZEN_PATHS`, and the
    coverage scan's roots were `run.py`, `criteria.py` and `integrity.py` only (§2). *Resolved:* all are listed now (§2).
20. (2026-12-10) §7.6's scored re-run had no approved path: `selfcheck.py` refuses scored seeds by default; the
    `--as-runner-worker` path relies on the seed guard's truthiness check, against `seq_tour.py:74`'s comment
    (resolved, P-187 N-R3-3 a, disclosed in §7.6).
21. (2026-12-10) "All tests, 0 skipped" conflicted with `tests/test_g4_selfcheck.py`'s real-simulation test, which is
    skipped unless `G4_SELFCHECK_REAL_SIM=1` (§7.8, P-187 N-R3-4 a).
22. (2026-12-10) A single pytest process fails 12 tests and gives 11 errors in `test_scored_m7.py` (seed map applied twice
    through a cached frozen G1 module); both files pass alone (FRP addendum, `df310eb`). Not fixable in place
    (frozen G1/G2 paths); handled by the process split (§7.8; CI `a49d119`).
23. (2026-12-10) `verdict.py` adds a RERUN_REQUIRED state and a PROVISIONAL label not named in §5.6 (now §5.6, §7.4).
24. (2026-12-10) The D6 counts were command-line inputs of `verdict.py`; `skipped_draws` had no reason vocabulary (§3.3
    (6), P-187 N-R3-8 a).
25. (2026-12-10) Carry displacement 1-2 mm per carry was judged nowhere and its driver is unidentified (D31 `04a9baf`, D32
    `9f8bd1a`; §5.3, P-187 N-R3-2 A). `verdict.py` loaded traces for TF5 only; resolved in `b304ab6` (PF: carry values
    from the traces of clean and TF1 records, reported only).
26. (2026-12-10) The D28 README's core-slip figure (0.32 mm over 56 turns) counted two guard-stopped turns; corrected to
    0.262 mm over 50 (`460cec1`). No criterion changes.
27. (2026-12-10) Outside the draft, noted for the record: `docs/REPRODUCE.md` §3 still has an `INFERENCE` that CI's first
    pytest step runs `test_scored_m7.py` with the G4 tests, but `.github/workflows/ci.yml` ignores it in that step
    and runs it alone (`a49d119`). FRP §1/§8 still list the merge, P-184 `indep_check` and the runner messages as
    open (brief C12).
28. (2026-12-12, D10; D40 `a7d`, `changes`) A7d became an online stop (`cc87808`, P-182) after every earlier A→B
    handoff had run, and its clean margin on the lowest-margin edge E_z rested on about 12 distinct releases (P-182
    calibration minimum 0.216 N against the 0.11 N threshold). The pilot's first random-draw tours exposed three false
    alarms on that edge. A detector calibrated on so few releases of one geometry is a gap that the pilot of record
    alone cannot close (§0.16 `INFERENCE`; research brief P3.3). **Since P-198:** C2c removes the three D10 false
    alarms offline and in D46 (s28148), and P-196's E_z floor guarantees at least 15 E_z releases in the pilot of
    record; the calibration basis is still small (C2c "rests on 3 FP + 5 drops", D43 commit `76927e6`), the only E_z drop recorded before D45 (28143) was missed, and the injection tests (D45) were flown after PR4 (§0.17 (d)).
29. (2026-12-12, D10; D40 `carry_s28149`) The compiler's static checks did not catch the 2π J3 wrap mismatch between
    `q_app` and `q_grasp` (`compile.py` unwinds both by the same 2π multiple; the next op chains from `q_grasp`), and
    R10's provenance recompile (§3.3 (2)) checks only that a plan is reproduced byte-identically, so it would reproduce
    such a plan. **Since P-195:** P1 makes a continuity violation a compile failure (merged `6b520cf`); the pilot of
    record's plans also pass `pilot_r2/check_plans.py`. Still: R10 and `plan_provenance.py` do not re-check continuity
    on the hashed scored plans; `check_plans.py` does, at the freeze step (§3.3 (2); P-202 (2)).
30. (2026-12-12, D10) No carry-loss rule existed: the cube left A's grip in carry 3 of s28149 at about 280.18 s, and
    the tour stopped only at the next handoff, by "A2/I1 failed", about 24 s later (`d10_pilot_final.md`: safe stop
    t = 304.24 s); A2/I1 treated an empty closed gripper as holding (P-193). **Resolved in code (P-195, merged
    `6b520cf`):** P4 carry-loss rule and "A2/I1 failed (A empty)" (§8); offline it fires on s28149 at 280.0555 s (D42).
31. (2026-12-12) `seq_tour.py`'s seed guard admits only `SEEDS_OK` (29875-29899, 28100-28199) unless the runner
    passes scored seeds inside a worker (`seq_tour.py:72, :133, :1019-1025`); a smoke run passes none (D41 README). A
    fresh pilot range outside 28100-28199 (§3.4) therefore needs either a `SEEDS_OK` change (a controller path, so it
    must land before the pilot of record's commit) or a runner change; neither is decided. **Resolved (P-196):** the
    rounds 2 to 4 used 28151-28182, inside `SEEDS_OK`; no guard change.
32. (2026-12-18; P-198, D43, D45) **Partial-load drops are not detected by A7d's window.** A 28143-type drop (E_z
    early release onto B's open lower fingertip) leaves B with part of the load, so the window mean stays above
    0.11 N (28143: +0.507 N, slope −7.1 N/s); V0 and C2c both read "ok". In the recorded TF5 case the P-184 watch /
    branch (ii) path stopped the tour (§4.1). D45 stage 0 has tested it since (§0.17 (d), §12 item 16).
33. (2026-12-18) The A7d watch (P-184 (3)) keeps the V0 window rule with no re-check (DISCREPANCIES D-3);
    `INFERENCE`: a reversed window during the watch (the D10 false-alarm signature) would stop the tour at once. The
    watch arms only when A separates before B's A2/I1 check has passed; it did in none of the 83 releases of PR4. It stays as coded (§9.2).
34. (2026-12-18) Code comments stale after P-192/P-193 (`scored_list.py` R10 and `plan_provenance.py` "PROPOSAL until
    recorded"; `SKELETON_CONFIG["min_free_mem_gb"]` "from the D10 pilot ... set at the freeze"; DISCREPANCIES D-6, D-7);
    `pilot_r2/README.md` still says "not authorised to run yet" (D-11). Documentation only. **Resolved 2026-12-18
    (later):** docstrings and the skeleton value in `c5edce0`; the README header points to its 2026-12-18 status
    section (branch `g4-freeze-prep`).
35. (2026-12-18) D36's report still names D10 in some fixed strings (rank-8 highlight, "6 records"); they are read as disclosure, not as numbers of the pilot of record.
36. (2026-12-18) No scored-mode plan check of clearances and allowed edges (§3.3 (2)) and no `AuditedSim` test (§7.7)
    was found on `main` `aea37cc` (grep). The first is done at the freeze step (§3.3 (2)), the second is waived and disclosed (§7.7).

## 12. Limitations (to be stated with any G4 result)
1. Simulation only; every `ASSUMPTION` of §0.6 applies, with the limits of G1 and G2, including the unsettled fit of the magnets in a real piece.
2. Arm A always holds and arm B always turns (D28 README); the role swap shown is the holder swap (P-168 D-6). Turner /
   stabiliser swap not demonstrated.
3. Coax grasps and six-move sequences only; uniform over `random_scramble` restricted to the eligible set (§3.1), not
   solves (G6). Edges 5 and 6 excluded (P-183 D1, P-184 (1)), their causes not fixed. Rank 8 excluded by the 10 mm
   carry stand gate, decided before any D10 record on static evidence only (P-188 G-1 c; §0.14, §3.1); it costs about 2.7 handoffs and 0.21 modelled h per draw (D35 §4 (a)). Arm B receives the cube only with the one-layer grip, a restriction made after PR2's results (P-211); nothing is claimed for the two-layer grip, which failed 3 of 5 tours there.
4. The planner's checks are static; dynamics are tested only by execution.
5. No camera state; recovery after an UNKNOWN state is out of scope (G5). No replanning after a failure.
6. Faults are injected early in the tour (first eligible operation, D7), n = 2 per fault (P-187 #11 a); detection on
   n instances is not a detection rate.
7. Controllers and monitor thresholds were set on development and pilot seeds; margins (A5-tau on straddle at
   0.103-0.104 N·m against 0.1 log-only; TF5 +0.04 s against +0.2 s in 28143) are stated, not guaranteed. **The thinnest judged margin of all is the twist of the core in a turn: 1.776° of 2.0° in PR4** (s28181, turn t18, L2), next 1.708° (s28173, t14); PR3 had 1.751°, D10 1.817°. **The one tour above the limit with aiming was none of a practice round:** 887114, 2.12° (item 19). Handoff: 0.343 mm of 1 mm (PR2) and 0.731° of 2° (PR4) at most. The A7d C2c rule and the P2/P4 thresholds were chosen after seeing the D10
   records (§0.17); their offline margins (C2c clean decisions within 0.30 s; P4 0.588/0.618 mm on aperture, 0.554 N
   against 5 N, 3.255 mm against 10 mm on 100 held carries; "A empty" 55.107 mm against 45 mm) are stated, not
   guaranteed.
8. TF5's latency reference (last contact) was chosen after seeing the TF5 records (§0.8); the first-unsupported
   latency is reported beside it. The exception for a cube that still touches a finger at the end of the recording was
   made after D45 (P-294, P-295); without it one of five one-layer and three of five two-layer drops there would have failed. How long the cube may lie on a finger before the robot stops has no limit.
9. The run shares the machine with another project's jobs (P-185 (3)); wall time and real-time factor are affected.
10. During every carry the cube slides about 1-2 mm in arm A's grip (up to 1.847 mm per carry, PR4, and 3.328 mm over one holding stretch, PR3), along A's approach axis and in the pad plane, in this simulation's
    contact model. It is reported, not judged (§5.3): there is no limit for it, so a larger slip would not fail a tour by itself. It is removed when A releases at the next handoff. Its driver
    is not identified: not gravity on compliant pads (net motion against gravity in 67/68 carries, D32). D32's four-arm
    replay is authorised after the pilot, not blocking the freeze (P-187 N-R3-7 a): the four-arm replay had not run at the freeze. `INFERENCE`: a real gripper may behave differently.
11. RL is not part of this gate (P-168 R-3). The R-3 ledger (D31, `04a9baf`) finds no skill that qualifies for RL
    under the best classical controller (e.g. handoffs 0/284 pooled unscored, Wilson [0, 1.3 %]; G2 turns 0/360).
    It is updated with the D10 pilot, the pre-freeze pilot of record and this run as separate, labelled sources
    (reported only; P-187 N-R3-9 a); the D10 rows are in `d10_pilot_final_d31_ledger.json` (`e522e44`; D10's
    failures included: `INFERENCE`, the pooled "0/284 handoffs" no longer holds once D10 is added); the pilot of
    record's rows: t0/all (all recorded edges): 0/10, Wilson 95 % [0.000, 0.278]; t0/all (POOLED, labelled: unscored pilots and development; not a pre-registered estimate): 0/78, Wilson 95 % [0.000, 0.047]; t0/all (POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate): 0/198, Wilson 95 % [0.000, 0.019]; turn/all (all recorded edges): 0/60, Wilson 95 % [0.000, 0.060]; turn/all (allowed set (edges 5, 6 excluded: P-183 D1, P-184)): 0/60, Wilson 95 % [0.000, 0.060]; turn/all (POOLED, labelled: unscored pilots and development; not a pre-registered estimate): 0/111, Wilson 95 % [0.000, 0.033]; turn/all (POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate): 0/471, Wilson 95 % [0.000, 0.008]; handoff/A->B (all recorded edges): 0/83, Wilson 95 % [0.000, 0.044]; handoff/A->B (POOLED, labelled: unscored pilots and development; not a pre-registered estimate): 0/225, Wilson 95 % [0.000, 0.017]; handoff/A->B (POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate): 0/225, Wilson 95 % [0.000, 0.017]; handoff/B->A (all recorded edges): 0/83, Wilson 95 % [0.000, 0.044]; handoff/B->A (POOLED, labelled: unscored pilots and development; not a pre-registered estimate): 0/225, Wilson 95 % [0.000, 0.017]; handoff/B->A (POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate): 0/225, Wilson 95 % [0.000, 0.017]; handoff/all (all recorded edges): 0/166, Wilson 95 % [0.000, 0.023]; handoff/all (POOLED, labelled: unscored pilots and development; not a pre-registered estimate): 0/450, Wilson 95 % [0.000, 0.008]; handoff/all (POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate): 0/450, Wilson 95 % [0.000, 0.008]; reorient/all (all recorded edges): 0/47, Wilson 95 % [0.000, 0.076]; reorient/all (allowed set (edges 5, 6 excluded: P-183 D1, P-184)): 0/47, Wilson 95 % [0.000, 0.076]; reorient/all (POOLED, labelled: unscored pilots and development; not a pre-registered estimate): 0/70, Wilson 95 % [0.000, 0.052]; reorient/all (POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate): 0/70, Wilson 95 % [0.000, 0.052]; carry/all (all recorded edges): 0/47, Wilson 95 % [0.000, 0.076]; carry/all (allowed set (edges 5, 6 excluded: P-183 D1, P-184)): 0/47, Wilson 95 % [0.000, 0.076]; carry/all (POOLED, labelled: unscored pilots and development; not a pre-registered estimate): 0/70, Wilson 95 % [0.000, 0.052]; carry/all (POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate): 0/70, Wilson 95 % [0.000, 0.052]; hold/all (POOLED, labelled: G2 scored + unscored + development; not a pre-registered estimate): 0/20, Wilson 95 % [0.000, 0.161]; sequence rows: 1.
    Where RL goes for v1 is open (brief #19, tier 3; not needed by G4).
12. Phase-4 tasks 1 (solver integration) and 7 (naive vs manipulation-aware planning comparison) are outside the G4
    gate and moved to G6 (P-187 #17 a; G6 draft §8.1 options A vs B; brief #37, #38). Replanning after a failure is
    not part of G4: the VALIDATION_PLAN item "bounded retry/replan/stop" is met by retry (TF1) and stop (TF2-TF5) (§1).
13. The records keep no full simulator state (P-186 (6)); later camera re-rendering (G5) depends on deterministic
    re-simulation, shown so far by bitwise regressions on development prefixes (`874558e`, `460cec1`).
14. The per-tour low-memory wait (§7.3) was coded after the D10 pilot (P-186 (3)); brief #3 a had asked for it before
    the pilot. It is tested with fake executors (`5d0b43c`, `7060f9e`) and, if it waits, in a flown tour. It never did: in none of the 30 tours of rounds 2 to 4 did the runner have to wait, so the rule has not been tried in a real run.
15. **Four practice rounds, each reported with any G4 result:** D10 failed (2 of 6: three false alarms of the drop check, one cube lost by a defect of the compiler), PR2 failed (7 of 10: a turn above 2.0 degrees in all three failed tours, and in one of them two refused grasps), PR3 passed 10 of 10 under an exception for one restart (P-223), PR4 passed 10 of 10 (P-287). At first two were allowed, and round 3 had been called the last. After each of the first three something was changed: the carry, the compiler, the drop check and the memory use after D10 (P-194, P-195, P-198); the scope after PR2 (P-211); aiming and the drop check after PR3 (P-277). The robot of the scored run has been flown in PR4 only: 10 tours, 166 judged handoffs.
16. **A7d detector limits** (P-198): partial-load drops of the 28143 type are missed by C2c's window, as by the earlier
    rule; a real drop whose first window is reversed or rising is delayed 0.15 s per re-check (up to the 0.6 s
    fail-safe), which can exceed TF5's 0.2 s; detection at an early release rests on D45 stage 0 (§0.17 (d)): **At an early release of a one-layer cube the drop check alone did not see the drop; the watch that follows it did** (D45: the check passed 5 of 5 such drops, the watch stopped all five). Every report on the drop check says so. C2c's calibration rests
    on 3 false positives and 5 detected drops (D43). The P-184 (3) watch (A separated before B's check) keeps the earlier
    rule, a drop on any 0.15 s window mean below 0.11 N with no re-check (`seq_tour.py:367-376`; P-198 does not change it; §9.2); `FACT` (committed records, read-only scan 2026-12-18): it armed in no clean record (D10: 33 A7d
    releases, D46: 7) and only in the two TF5 28143 reruns of P-184.
17. **Fault paths at the frozen code** (P-188 D-3 a, P-202 (2), P-211 (a), P-290): until the planned-fault tours no fault tour has been flown with today's robot. They fly one tour per fault, after the freeze; five of five would still fit a failure rate of up to 45 % per tour. Every scored fault tour uses c1.
18. **The cube states are stored readings** (recorded under P-214, not decided: the user has not answered on it; P-305; from the G6 closure review, `experiments/D49_g6_offline/REVIEW_DRAFT_v3_CLOSURE.md` §2 (d)): the cube states in the records (at the
    start, after each turn, at the end) are labels read by the simulator's oracle, which the controller does not use.
    The poses behind them are not saved, so the states can be checked against the moves but not recomputed; for that the tour has to be run again (§7.6).
19. **The controller was changed after PR3, for the quantity that is scored** (`FACT`). (a) *Aiming.* Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot; it is meant to make the twist during a half turn smaller, it does not make the cube lie straighter. It lays the cube near arm B's roll axis; how well depends on a forecast of where the cube will lie (`RCA_G4.md` version 2, `09197599`; review `67825e1b`). The rule reads only the plan and the fixed numbers (sha256 `d2afdcefbd1aa87b43bf090e04410a6f6919b90ef1567384e8c60773df3ae051`, frozen); no value of the running simulation enters it, and only contact moves the cube (P-16). Its numbers come from the true cube pose of development runs, and it was made to lower the very quantity that G4 limits to 2.0 degrees. It was tried on thirteen half turns of PR3 (NOT DECIDED, P-256) and on ten new development tours, picked for half turns (LESS TWIST, P-271). **Nine of these ten tours would have passed G4's rules. The tenth, 887114, failed by the very quantity that aiming is for: a half turn twisted the core by 2.12 degrees with the angle, limit 2.0 (2.83 without it).** **The robot that is to be frozen is known to fail one development tour:** tour 887114 was flown again with round 4's program just before that round and came out exactly equal (P-285), so it still ends with a core twist of 2.12 degrees. Round 4 itself was 10 of 10, in other tours. Numbers of that test (chance test 0.043, passed only just; 38 % less **mean square** of the twist against copies without the angle, which is a twist about 21 % smaller; uncertain, 3 to 64 % of the mean square; against the robot of rounds 2 and 3 about 23 % of the mean square, a twist about 12 % smaller; neither is the true gain (P-275); in three of the ten tours and in 9 of the 27 half turns it was more; without the three turns that twisted most without the angle the 38 % are 22 %; no half turn was brought from above the limit to below it). The angle in the hand before a turn becomes larger, not smaller. A better rule for quarter turns was known before PR4 and was not used, because its gain rests on one turn; both forecasts were written down beforehand (P-283). In PR4 arm A aimed at all 27 half turns; the largest twist of the core in any turn was 1.776 degrees of 2.0, and the mean square over the 27 half turns 0.73 deg². PR4 has no comparison without aiming, so it does not show that aiming made it pass (P-287). **So far 1 of 54 aimed half turns in new tours was above the limit** (27 in that test, 27 in PR4), and the scored run will have some 38 (`67825e1b`): a turn above 2.0 degrees there would be no rare event (`INFERENCE`; how likely it is: §6). (b) *Drop check.* Before a stop the robot looks again while arm B's fingers stand at a cube's width, at most 0.6 s. The change was made after a reckoning on PR2 and PR3 that the check of P-198 might stop about one in four scored runs by mistake (P-227). The older check before it had stopped tours by mistake, one of them with one-layer receives (D10, s28147, handoff 13). The check of P-198 had stopped none, but in 7 of 208 one-layer releases only its second or third look was good enough. The new part has never prevented a real false alarm in a flown tour: 0 in PR4 (83 releases, 2 looked at twice, both by the older rule). (c) *A fourth practice round* was allowed after the third had been called the last (P-209, P-277). (d) G2 tested the turn itself with a cube that was not laid at an angle on purpose; it supports G4's half turns less directly than before.
20. **What PR4 does not show** (P-287): it has no comparison without aiming, and the new part of the drop check acted in none of its tours. The gaps of the plans are those of the places the robot is sent to, not of the places it reaches (§3.3 (2)).
21. **The rules of this text were written by those who built the robot, after seeing it fly.** What was changed after results were seen, and in which direction, is listed in §0 item 12. The second readers were AI assistants.
22. **Joint ranges wider than the maker's data sheet.** The model lets joint 2 of each arm go to 120 degrees and joint 4 to -11. Both values are the maker's own (robot description, developer manual); its data sheet for this revision (1305) ends at **116 and -6** (`docs/research/PHASE_2_ROBOT_MODEL_FINDINGS.md`, sources RM-05 and RM-07; the sheet itself was not opened again for this text). **In PR4 2 of 47 carries, in 2 of 10 tours (draws 528179 and 528180), go to 120.0 degrees at arm A's joint 2, 4 degrees beyond the sheet;** in all four rounds 19 of 179 carries in 12 of 36 tours. Joint 4 stays inside it in every plan of the four rounds. A robot with the narrower range could not fly these plans as they are. The narrower ranges had been approved (P-17, for arms of revision 1305+, which P-96 (3) set; P-97 (4) with `G2_STEP2_GRIPPER_FINGERTIP_PROPOSAL.md` section 4, R2-15) and were never switched on; what follows from that was open since P-223 and is decided now (P-303 (2)): go on, and say so in every report of a result (§5.7). "Feasible" in this text means: within the ranges of the model. In the 30 scored plans: **6 of 153 carries, in 5 of 30 tours (all five without a planned fault), go beyond 116 degrees at arm A's joint 2, each to 120.0** (draws 533002, 533010, 533014, 533016 twice, 533017; P-307). Arm A's joint 4 stays inside the sheet's range on every stored path of its carries and receives.
23. **In the simulation the wrist of arm B turns back faster than the real one can.** After each turn arm B's last joint turns back in one second, the hand open but still around the cube, which arm A holds. For a way back of 180, 270 or 360 degrees the commanded peak is 283, 424 or 565 degrees per second; the maker states at most 180, and the project's own limit of the same size (R2-17, kept by P-97 (4)) was not built in; P-234 left it open, like the joint ranges, and P-303 (2) decides both. In PR4 this concerns 34 of 60 turns (22, 7 and 5), in PR3 29 of 60. The real speed is not recorded. The same joint comes close to its end stop: to 2.9 degrees in PR4 and 2.2 at the closest in the rounds before (commanded; no record holds the angle and no code checks it). At the stop a turn would end short, or the tour would stop.
24. **Commands the real arm does not take.** Both arms are controlled by joint torques. The real xArm accepts only positions or speeds (P-134).
25. **One measuring program.** The angle of a turn, the twist and the slip of the cube in arm A's hand, the drift of the other layers and the pressing of cubies into each other are measured by one program during the run and stored, and both judges read the stored values. That both agree does not test the measuring. Twist and slip can be worked out again from the poses stored at the end of each phase (done for the 140 turns of D10, PR2 and PR3: the same values), but these poses come from the same run. Turn angle, drift and pressing cannot be worked out again without a new run.
26. **Sinking pads are not judged.** The finger pads sink into the cube by up to 2.0 mm (PR4: 2.009). This is recorded, no criterion judges it, and it is not shown that real pads do the same.
27. **Not visible in the records:** force peaks shorter than 5 ms, the forces between cubies, and the first seconds of each tour (the pick-up from the stand), for which only summary values exist.
28. **The drop check can stop a good tour by mistake.** One such stop fails the tour, and with it G4. For the rule before round 4 the chance of at least one false stop in 20 clean tours was reckoned at about 23 % (0 to 53 %; it rests on 15 tours, and one single release makes most of it). For today's more patient rule it was not reckoned from flown tours; in PR4 there was none in 83 releases. An "ok" means that arm B carries weight, not that arm A has let go: in 59 of 82 releases of PR3 arm A still touched the cube.
29. **Tested length.** No tour of the four rounds had more than 33 operations or 20 handoffs; of the 30 scored tours two have 22 handoffs, none has more than 33 operations.
30. **The start sequence.** Each tour begins with the start B1c (arm A first closes to a wide cage, squares the cube, then grips), not with the start that passed G2. B1c was checked only in unscored runs; the separate re-validation foreseen in P-160, P-163 and P-164 (7) was not carried out. The scored run tests it only for G4's start range and as part of a whole tour.
31. **Assumed noise of the force sensor.** The drop check was built and judged with noise of 0.1 N, independent in each sample, without drift. A real sensor may behave differently.
32. **One computer.** That a run repeats exactly was shown on one computer with one set of versions only.
33. **Some carries count as zero although they are not.** The table of the aiming knows two kinds of carry and counts every other kind as zero, because fewer than three cases had been seen when it was made, not because zero was measured. Records of D10, PR2 and PR3 show that three such kinds turn the cube on average by 0.14 to 0.50 degrees across arm A's approach and by up to 0.29 degrees about it. In the 30 scored plans 41 of 153 carries, in 27 tours, are of these three kinds. The measured means would change 34 of the 50 aiming angles, by at most 0.14 degrees (limit of an angle 1.0); by the table's own slope the zeros add at most 0.16 degrees of twist to a half turn (0.21 at the edge of the means' error; limit 2.0). In round 4's ten plans the same reckoning gives 17 of 27 angles, 0.16 and 0.24 degrees. Not known: whether such a carry adds the same after a receive with an aimed angle, and whether the slope holds right after it (in six half turns of PR3 it explained nothing of the twist). The table was not changed (`INFERENCE`; `experiments/D69_g6_after_round4/SCORED_CARRIES_2026-12-31.md`).
34. **Three half turns are not aimed at.** In draws 533002, 533505 and 533509 the first step of the tour is a half turn, before any receive, so there is no angle; all three are flown. From the table a twist of 0.69 degrees is expected there. No tour of PR4 began like that; one in D10 (s28149) and one in PR3 (s28168) did, with a twist of 0.02 and 0.39 degrees.

## Appendix A. Failure-reason table (P-187 #8 a; order P-188 F-order a; FRP Q2; report only)
The runner records `OTHER` for a harness exception or a void start (with the traceback or `void_reasons`). For every
other failing record the verdict takes its **first failing criterion id** in the order 5.1 → 5.2 → 5.3 → 5.4 → 5.5 →
8 and reports the reason below; all failing criterion ids are listed beside it. The reason is never part of pass/fail.
Taxonomy: `docs/VALIDATION_PLAN.md:115-117` (it has no void-start category). **D42 stops (decided, P-197 (2)):** the
three D42 stops ("carry/transit start discontinuity", "carry loss suspected", "A2/I1 failed (A empty)") add no
criterion id and this table is unchanged; the report shows the stop reason itself.

**Stopped clean tours (P-202 (2); `docs/G4_REASON_MAPPING_PROPOSAL.md`).** `FACT` (`criteria.py`): every online
SAFE_STOP in a clean tour fails "5.1 ops-recorded" first, which alone would map every such tour to `OTHER` whatever
caused the stop. For the reason only (the first failing criterion id, the listed ids and pass/fail are unchanged), a
clean tour whose record shows a SAFE_STOP with a recorded reason (a "5.4 safe-stop" failure) skips the failures that
restate the stop: the "5.1 ops-recorded" failure that names the SAFE_STOP (any other "5.1 ops-recorded" failure stays),
"5.4 ops-completed", "5.4 safe-stop" and "5.4 final-state". The first remaining failing criterion id, in the order
above, is mapped by the table below. If none remains, the stop rule (first `+`-component of the stop reason) gives the
reason by the second table; an unregistered stop reason falls back to the first table on the first failing criterion.
**Part D (P-204 (3)):** a `jam_stop` gives `EXCESS_FORCE` by the second table even when other failures remain, unless
the first remaining one is a 5.1 failure (it stays first, as for every stop rule); an unregistered stop reason takes the
first table on the first failing criterion of the whole list (`OTHER` for the stop's own "5.1 ops-recorded") even when
other failures remain (G6 `g6_reasons.py` M6e, M6z).
A sub-label (report only, no new taxonomy label) names the cause more finely: the contact key for "contacts"
(e.g. `robot_stand`), `carry_drop` for "5.3 support" in a carry phase (`C1_park`, `C2_carry`, `C3_unpark`), otherwise
`support`, `a7d_drop`, `retries`, `handoff_pose`, or the stop rule's label. Fault tours are unchanged (5.5 and TF1's
"5.5 S6 / ..." re-statements). The rules are those of G6's proposed mapping (`experiments/D49_g6_offline/
g6_reasons.py` M5, M6a-M6f), applied in G4's section order instead of G6's first failed operation.

| Criterion id (first failing) | Reason |
|---|---|
| 5.1 numerical | `SIM_NUMERICAL_ERROR` |
| other 5.1 (harness, edit/model audit, magnets, t0, pre-t0, ops-recorded) | `OTHER` |
| 5.2 oracle, 5.2 drift | `WRONG_LAYER_TURN` |
| 5.2 state, 5.4 final-state | `ILLEGAL_CUBE_STATE` |
| 5.2 turn-error, 5.2 rollback, 5.4 residual-end | `INCOMPLETE_FACE_TURN` |
| any penetration | `CUBIE_PENETRATION` |
| 5.2 causality, 5.2 drive | `CONSTRAINT_IMPULSE` |
| any contacts | `ROBOT_COLLISION` |
| 5.2 core-slip, 5.2 core-rot | `CONTACT_SLIP` |
| 5.2 guard | `EXCESS_FORCE` |
| 5.3 support, retries, A7d-drop, handoff-pose; 5.4 ops-completed, safe-stop | `HANDOFF_FAILURE` |
| 5.4 sequence, any 5.5, any 8 | `OTHER` |

| Stop rule (clean tour, nothing else failing; `jam_stop` also otherwise, part D) | Reason | Sub-label |
|---|---|---|
| A7d: drop suspected | `HANDOFF_FAILURE` | `a7d_drop` |
| A2/I1 failed (also "(A separated)", "(A empty)") | `HANDOFF_FAILURE` | `a2i1_failed` |
| carry loss suspected | `HANDOFF_FAILURE` | `carry_drop` |
| carry/transit start discontinuity | `HANDOFF_FAILURE` | `start_guard` |
| jam_stop | `EXCESS_FORCE` | `jam_stop` |
| R2 | `HANDOFF_FAILURE` | `r2` |

**Order (decided, P-188 F-order a):** the reason comes from the first failing criterion in section order (FRP Q2,
P-187 #8 a); within a section, in the order the criteria appear in §5.x (open-decisions brief §2.16). `FACT`: at
`8cf86da` `criteria.failure_reason` returned the first table row that fully matched any failing criterion id (table
order); at PF `27a0f2d` (`b304ab6`) it takes the first failing criterion id
(`first_failing_criterion`) and maps it by the first row whose regex fully matches it, which is the decided rule. The
rows of this table are `criteria.FAILURE_REASON_TABLE` (`b304ab6`). Within a section the code took the first id in the
record's failure list until `criteria.CRITERION_ORDER` (the §5.x text order, as `tools/verify_g4.py`) made it follow
the order stated here (`docs/G4_REASON_MAPPING_PROPOSAL.md` part B); a failure list holding an id not named in §5.x
(another gate's addition) keeps the list order within its sections.
