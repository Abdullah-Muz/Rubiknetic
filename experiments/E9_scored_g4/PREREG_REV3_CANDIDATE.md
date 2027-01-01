# Phase 4 (G4) Pre-registration DRAFT: multi-move bimanual autonomy on random six-move sequences

> **Candidate note (delete this block and Appendices Y and Z when applying).** This file is the candidate text of
> revision 3. It was written 2026-12-11 (PST) by static reading only, at `main` `379904c`, while the D10 pilot runs
> from this working tree. The draft itself (`experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md`, revision 2a, `e3f58f0`)
> is a frozen path of the pilot and was not edited. No simulation, test, compile or git write was run for it.
> **Updated 2026-12-12 (about 07:05 UTC)** for P-188 (`3c22213`) and P-189 (`2b2991b`), again by static reading only,
> at `main` `2b2991b`, with the pilot still running (its results folder held only `MANIFEST.json` and `STARTS.txt`):
> every `OPEN` marker those rows decide is replaced by the decided text; the G-1-dependent alternatives keep only
> variant c; Appendices Y and Z are updated.
> **Updated 2026-12-12 (later)** for G4 review round 1 (`docs/G4_REVIEW1_2026-12-12.md`, `342f953`) findings NR3, NR4
> and NR5, again by static reading only, with the pilot still running: every code-status `FACT` is brought up to branch
> `g4-prereview-fixes` at `27a0f2d` ("PF", read with `git show`; it contains the P-187 and P-188 branches, P-189,
> P-190 and the G-1 c gate); review-1 code fixes still in progress are cited as pending, on branch
> `g4-review1-verdict` (`2bbb0b5`: NB2 item 1, NB3, NR1), branch `g4-review1-runner` (no commit of its own when read)
> or branch `g4-plan-provenance` (`f693bb7`, `eeef734`: NR2); P-190 and P-191 are folded in (§0.12, §0.13, §5.3, §7.8,
> §9.1, Appendix Z item 18); the placeholder types are corrected (`field_presence` and `post_pilot_changes` are `FILL`
> markers, the N-R3-7 result is a `RESULT` marker). Line numbers cited "at PF" are those of `27a0f2d`.
> **Updated 2026-12-12 (evening)** for P-192 (`docs/DECISION_LOG.md`; review 1 NR1 a, NR2 a) and P-193 (`0d94393`),
> by static reading only at `main` `0d94393` (no simulation, test of the G4 code, compile or git write; the fill
> helper's own tests were run). **The D10 pilot failed** (`FACT`, P-193; `experiments/D36_pilot_report/results/
> d10_pilot_final.md`, records `e522e44`): it is recorded as a negative pre-freeze feasibility result, round 1 of at
> most 2 fix-and-re-pilot rounds (P-193 (e)), §0.16. From here on **"the pre-freeze pilot of record"** means the next
> pre-freeze pilot (round 2), on a fresh seed range committed before it runs (P-193 (b)); every `PILOT` marker now
> refers to that pilot's D36 report, and the zero-diff base is that pilot's commit (P-193 (d)), not `e3fa63b`. D10's
> own numbers are written in as `FACT` next to each marker. The `mem_rule` marker is filled (2.0 GB, P-193; §7.3,
> §10 item 6), so `PILOT` markers go from 13 to 11 and keys from 11 to 10 (`fill_rev3_pilot.py` and its test
> updated). The carry fixes P1/P2/P4 and the open A7d decision are pending code items (§10 item 3, §11 items 28-31,
> Appendix Y U-12..U-17). PF has moved to `67a8405` (review-1 branches and P-192 merged); the code-status `FACT`s
> below still cite PF `27a0f2d` and were **not** re-read for this update. Where an older rule below names "the D10
> pilot" for a freeze step (re-judging, real-simulation selfcheck record, D-3 timing, P-186 (4)'s D8 consequence),
> applying it to the pilot of record is an `INFERENCE`, listed in Appendix Z items 23-27, not a decision.
> **Updated 2026-12-18** for P-192 (NR1 text of §5.6 and the NR2 code status, both left open by the evening update,
> Appendix Y U-17) and P-194 to P-198 (`docs/DECISION_LOG.md` rows read in full), by static reading only at `main`
> `aea37cc` (no simulation, compile, test of the G4 code or git write; only the fill helper's own test was run).
> `FACT` (`git log`): `g4-carry-fixes` (P-194/P-195/P-197; merge `30c7a7c`), the C2c branch (P-198, `002e3a9`) and
> the rest of PF were merged into `main` in `6b520cf` (2026-12-13), after the P-194 regression (`04365de`) and the
> D46 C2c checks (`3d5f039`) came out bit-identical / as designed; code-status `FACT`s touched by this update cite
> `main` `aea37cc` (= `6b520cf` plus documentation and D36-test commits); other code-status `FACT`s still cite PF
> `27a0f2d` and were not all re-read (Appendix Y U-24). The pre-freeze pilot of record is now designed (P-196: round 2,
> label `PR2`, seeds 28151-28160 with an E_z top-up of 28161/28162) and is the **last** allowed round (P-193 (e)).
> The A7d change is decided (C2c, P-198), so "the A7d decision" is no longer open. No `PILOT` key, `RESULT` marker or
> `field_presence` / `post_pilot_changes` marker was added, renamed or removed (`fill_rev3_pilot.py` and its test
> unchanged); new `FILL` markers are listed in Appendix Y. Where the decision log and the code differ, the text
> follows the decision log and the difference is listed in the DISCREPANCIES block below.
> **Updated 2026-12-18 (later)** on branch `g4-freeze-prep` (based on `main` `b585661`), by static reading and the
> G4 unit tests only (no simulation, no compile; the round-2 pilot PR2 was running from the main tree): P-199
> (`63212ad`) folded in (§0.12, §0.15, §0.17 (c), §3.4, §8, §9.1, §9.2, §10 items 2, 7b, 11, Appendix Z item 25);
> the round-2 inputs commit `420fdef` cited as `FACT` (12/12 plans, `check_plans` 0 failing, 21 E_z releases in
> 28151-28160, so no top-up; the core-only `FILL` is therefore filled); each DISCREPANCIES item classified and,
> where allowed under P-199, resolved (`experiments/E9_scored_g4/DISCREPANCY_RESOLUTION_2026-12-18.md`; code commit
> `c5edce0`: D-4 verdict finality, D-6 docstrings, D-7 `SKELETON_CONFIG` 2.0 GB). Items needing the user are in
> `docs/G4_FREEZE_OPEN_ITEMS_2026-12-18.md`. No `PILOT` key or `RESULT` marker changed.
>
> **Applying** (P-187 N-R3-5 a; `DRAFT_REV3_ADDENDUM_2026-12-11.md` §4 step G): once the pre-freeze pilot of record is
> closed (its D36 report's `status.run_state` is `COMPLETE`) and can no longer resume,
> copy this file over the draft; replace every marker; delete the bracketed options not chosen; delete this note and
> Appendices Y-Z (Appendix A stays). `PILOT` markers can be filled from the D36 report with
> `experiments/E9_scored_g4/fill_rev3_pilot.py` (it writes a new file and lists the markers it cannot fill; it refuses
> unless the report's `status.run_state` is `COMPLETE`, P-188 O-2, except with `--draft`). `FILL` and `RESULT` markers
> are filled by hand from the source each one names; the helper never touches them. For round 2 the report is the D36
> run on `pilot_r2/run/results` (`pilot_r2/README.md` "Close"); the helper's output guard covers `pilot_d10/` only
> (`PILOT_DIR`), so do not write its output inside `pilot_r2/` (§11 item 35).
>
> **Markers.**
> - `⟦OPEN: <id> — <options>; source⟧`: a decision none of P-186 to P-191 makes. The user decides it (a DECISION_LOG
>   row) before the freeze; the text then keeps the chosen option only. None is left in this text.
> - `⟦PILOT:<key> — <what>; from D36 report section x⟧`: a value from the pre-freeze pilot of record (round 2, not
>   D10; P-193; experiment `PR2`, folder `experiments/E9_scored_g4/pilot_r2/`, P-196) that the D36 report gives
>   mechanically (`experiments/D36_pilot_report/report.py`; sections a-g as in its README). `<key>` is the stable key
>   the fill helper maps to report fields; one key may appear more than once (same value).
> - `⟦FILL: <what>⟧`: a value written by hand when the text is applied, from the source the marker names: a mechanical
>   value (date, merge commit, results commit); the outcome of an authorised pre-freeze run other than the pilot of record
>   (the P-188 D-3 smoke tours); or a value no D36 report field gives, read by the stated read-only procedure from the
>   pilot records (`field_presence`) or by the stated rule from `docs/DECISION_LOG.md` (`post_pilot_changes`).
> - `⟦RESULT: <id> — <what>; source⟧`: the outcome of an authorised run that does not block the freeze, not a
>   decision. At application it is replaced by the run's committed result if the run has finished, otherwise by the
>   "had not run at the freeze" text the marker gives. One marker: the N-R3-7 four-arm replay (§12 item 10).
>
> **Sources.** Draft revision 2a; `E9_scored_g4/DRAFT_REV3_PROPOSAL.md` ("Rev3", R3-01..R3-46, with its §5 erratum of
> 2026-12-11); `E9_scored_g4/DRAFT_REV3_ADDENDUM_2026-12-11.md` ("addendum", R3-47..R3-79); `docs/DECISION_LOG.md`
> P-186 to P-189; `docs/G4_OPEN_DECISIONS_2026-12-12.md` ("open-decisions brief", `10c611d`; P-188 approved its §5
> answer sheet as recommended); `experiments/D35_stand_gate/README.md` (D35, `7528df2`); branch `g4-lowmem-wait`
> (`7060f9e`) and branch `g4-prereview-fixes` (`8cf86da` when first written), read with `git show`. Branches
> `g4-p187-criteria` and `g4-p187-list` had no commit of their own when this was first written, so they are cited by
> name only, for what P-187 decides. The P-188 code (G-1 c gate, D-2, D-4, D-5) was written on branches
> `g4-p188-gate` (`dc8c66c`), `g4-p188-criteria` (`cda7de9`) and `g4-p188-runner` (`415f163`, `e3afed0`); all three
> are merged into PF (`27a0f2d`, `fc2748b`, `34dd8ee`), as are `g4-p187-criteria` (`b304ab6`, merge `182c236`),
> `g4-p187-list` (`b5f5058`, `f29a547`, merge `ed36222`), X-1 a (`d5db8b0`), P-189 (`4153c80`), P-190 (`691ef48`) and
> `g4-verdict-notes` (`1c46e01`, merge `d7e1c01`). Since 2026-12-18 also P-192 to P-198, `experiments/D42_carry_fixes/
> README.md` (D42), `experiments/D46_c2c_check/README.md` (D46), `experiments/E9_scored_g4/pilot_r2/README.md`,
> `experiments/D45_drop_injection/DESIGN.md` (D45, design only) and the code on `main` `aea37cc`: `seq_tour.py`
> (`a7d_window_decision`, `A7D_*`, P2/P4 constants), `criteria.py` (`_a7d_c2c_failures`, `d42_online_failures`),
> `integrity.py`, `scored_list.py`, `plan_provenance.py`, `run.py` `FROZEN_PATHS`, `compile.py` `CONTINUITY_TOL`.

> **DISCREPANCIES (for the user; found 2026-12-18; delete when applying).** Each item quotes the decision log and the
> code (or the other source); the text follows the decision log. None changes a number of the decision log.
> **Classified 2026-12-18 (later)** in `DISCREPANCY_RESOLUTION_2026-12-18.md` as (a) documentation fix, (b) scoring /
> report code fix allowed under P-199, (c) user decision or (d) controller change (not allowed without voiding the
> round-2 pilot): D-1 (c, confirm as coded), D-2 (c, confirm as coded), D-3 (c; a change would be (d)), D-4 (b, done
> `c5edce0`), D-5 (a, done), D-6 (a, done `c5edce0`), D-7 (b, done `c5edce0`), D-8 (a, settled by P-199 (1) and
> `420fdef`: no top-up), D-9 (c), D-10 (a, done), D-11 (a, done), D-12 (a, done; the selfcheck-record question is (c)).
> - **D-1 A7d C2c fail-safe.** P-198: "still unresolved 0.6 s after the window start -> SAFE_STOP (fail-safe)".
>   Code (`seq_tour.py`): "still unresolved A7D_HORIZON_S after the separation point -> drop (fail-safe)", tested when
>   a window closes (`s["t"] >= a["t_sep"] + A7D_HORIZON_S`); the first window starts at `t_sep`, so the horizon
>   agrees if "the window start" is the first window's. The code adds a second fail-safe that P-198 does not name:
>   `a7d_finish` makes a release that is still re-checking when the release (and its settle) ends a drop ("P-198:
>   still re-checking when the release ends: unresolved -> drop (fail-safe)"), and `criteria._a7d_c2c_failures`
>   accepts it ("re-check at or after t_sep + A7D_HORIZON_S, or at the end of the release"). It acts in the fail-safe
>   direction. Text (§8): P-198's horizon, plus the release-end drop stated as code behaviour; to be confirmed.
> - **D-2 `A7d_c2c` required in scored records.** P-198 says only that "the criteria's A7d consistency checks and the
>   TF5 latency rule are updated to the re-check decisions"; P-197 (1) lists the D42 fields only. Code
>   (`criteria.thresholds_in_force`): "P-198 (as P-197 (1)): a scored record without them fails" (NOT_CHECKABLE
>   under "8 thresholds" when `online_rules["A7d_c2c"]` is absent). Text (§5.1, §8) states it as code behaviour;
>   no DECISION_LOG row records it.
> - **D-3 The A7d watch keeps the old rule.** P-198 does not mention the P-184 (3) watch. Code: the watch still
>   fires on any 0.15 s window mean < 0.11 N, with no re-check (`seq_tour.py` watch branch; `criteria.py` watch
>   check unchanged). Text (§4.1, §8) states it; open question in §9.2.
> - **D-4 NR1 trigger.** P-192 NR1 a: "a scored run that stops (start cap, compute cap or abandonment) after one or
>   more scored records have failed is NOT PASSED, final once every other pending input is resolved". Code
>   (`criteria.aggregate`, `FAILED_WHILE_INCOMPLETE_RULE = "not_passed"`): NOT PASSED whenever a judged scored record
>   fails while a trial still lacks a record, whether or not the run has stopped; `final` = no unresolved item. Same
>   outcome for a verdict run after the run has stopped; a verdict run while the run continues would already say NOT
>   PASSED. Text (§5.6) follows P-192.
> - **D-5 A's residual pad force in the E_z release.** P-193: "A's opening pads still pressed about 3 N at the 57.0 mm
>   aperture separation point"; P-198: "A normal force about 2 N per pad there"; the candidate's §0.16 (from D40
>   `a7d/REPORT.md`): "about 1.4-2.5 N per pad". Different quantities or readings (sum vs per pad, release vs
>   replay) are likely (`INFERENCE`); §0.16 now quotes all three. No number of a rule depends on them.
> - **D-6 Stale code comments after P-192.** `scored_list.py` R10 ("PROPOSAL until the user records it") and the
>   `plan_provenance.py` docstring ("PROPOSAL until the user records the freeze step in docs/DECISION_LOG.md") predate
>   P-192, which records both. Text (§3.3 (2), §3.4) treats them as decided.
> - **D-7 Stale memory comment.** `scored_list.py` `SKELETON_CONFIG["min_free_mem_gb"]` is None with the comment
>   "P-186 (2): max(2.0, 1.5 P) from the D10 pilot's peak RSS; set at the freeze"; P-193 recorded 2.0 GB. Text (§7.3)
>   follows P-193; the skeleton value is filled at the compile step.
> - **D-8 Which tours give the `PILOT` values.** P-196: "the ten-seed core remains representative for the rev3 PILOT
>   values"; `fill_rev3_pilot.py` and D36 read every record of the pilot folder, so 28161/28162, if added by the E_z
>   floor, enter every `PILOT` value. P-196 does not say whether "representative" means "computed over the core only".
>   Text (§3.4) keeps the helper's reading (all run tours) and adds a `FILL` for the core-only figures; open in §9.2.
> - **D-9 Continuity of scored plans.** P-195: "P1 compiler continuity tolerance 0.2 rad on every joint (a violation
>   is a compile failure, kind 'continuity')" (`compile.py` `CONTINUITY_TOL = 0.2`). The candidate said every scored
>   plan passes "this continuity check as a gate (§3.3 (2))"; FACT: no scored-list rule, `run.py` check or
>   `plan_provenance.py` step re-checks continuity, and R10's `COMPILE_ARGS` does not record the tolerance (it is a
>   compiler constant covered by the compiler commit); `pilot_r2/check_plans.py` (G4/G5) is a pilot gate only. Text
>   (§3.3 (2)) corrected; whether scored plans also get an independent gate is open (§9.2).
> - **D-10 Carry speed cap (candidate text corrected).** The candidate's P2 text said "carry segments get the transit
>   speed limit (TRANSIT_RATE)"; P-195 and the code: TRANSIT_RATE (0.8 rad/s) on the first carry segment only and
>   3.0 rad/s (`CARRY_RATE_MAX`) on planned segments. Text follows P-195.
> - **D-11 Stale pilot README.** `pilot_r2/README.md` still says "Status: PROPOSAL ... not authorised to run yet",
>   "Nothing in this folder is committed" and that seed list and size are placeholders; P-196 decided them and the
>   folder is tracked (`788bdee`, `f263c1d`). Not edited (outside this task).
> - **D-12 Appendix Z item 24's inference weakened.** It said a D10 re-run at the freeze commit "would no longer be
>   bit-identical" after P2; P-194 (`04365de`) and D46 (`3d5f039`) show the merged executor bit-identical on a
>   continuous-path prefix whose releases resolve in the first window. Item 24 updated; still not decided.

**Status: DRAFT PROPOSAL — NOT IN FORCE; needs the open items of §9.2, the code of §10, reviews and a freeze (as G2).**
- **⟦FILL: date of application⟧ (latest), revision 3:** see the change note below. Mechanical updates since revision 2a
  (P-185 merge and verification, P-184 `indep_check.py`, `verdict.py` and `selfcheck.py`, the D31/D32 disclosures, the
  pre-review `docs/G4_PREREVIEW_2026-12-11.md`) and the answers recorded in `docs/DECISION_LOG.md` P-186 (brief #1-#6)
  and P-187 (brief #7-#18, N-R3-1..9, G-3, scored-list formats), P-188 (D-1..D-6, R3-79, G-1 c, G-4 a, MEM a, X-1..X-3,
  T-split, F-order, O-2), P-189 (`min_free_disk_gb` 5.0), P-190 (the D36 pilot-report tests in the freeze test run)
  and P-191 (TF2-TF5 pre-fault handoffs pose-judged), P-192 (review 1 NR1 a, NR2 a) and P-193 (D10 pilot recorded
  as a negative pre-freeze result; scored `min_free_mem_gb` 2.0 GB; fresh seeds and at most 2 fix-and-re-pilot
  rounds; carry fixes P1/P2/P4 approved; zero-diff base moved to the next pilot), P-194 (memory fixes F1/F2), P-195
  (carry-fix settings and stop labels), P-196 (round-2 pilot design), P-197 (D42 fields required in scored records;
  failure category OTHER) and P-198 (A7d detector C2c; D45 injection tests after the pilot, before the freeze) and
  P-199 (round-2 counting rule, failure path, D-3 smoke tours after the round-2 pilot). Applied after the
  pre-freeze pilot of record (P-187 N-R3-5 a, as re-pointed by P-193; §0.16). Items not answered stay open in §9.2.
  Still not in force.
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
- Nothing here is scored. Everything marked `PROPOSAL` needs the user's decision. Placeholders marked **[pending]**
  cannot be filled yet; each says what it waits for.
- Before it can be in force (as G2, `experiments/PHASE_2_G2_PREREGISTRATION.md` status block): the open items of
  §9.2 answered; the code of §10 written, reviewed, merged and tested; review rounds until "ACCEPTABLE AS IS"; the
  user's approval recorded in `docs/DECISION_LOG.md`; a freeze commit.
- Gate: `docs/VALIDATION_PLAN.md` G4 (lines 74-82). **Pass line:** "independent multi-move autonomous demonstrations
  with reproducible state traces." RL is not part of this gate (P-168 R-3; `experiments/PHASE_4_G4_RL_PLAN_PROPOSAL.md`).
- **Labels:** `FACT` (from a record, code or approved decision; source path given), `INFERENCE`, `ASSUMPTION`,
  `PROPOSAL`. No number below is a validated result.

**Change note, revision 3 (⟦FILL: date of application⟧).** What changed against revision 2a (`e3f58f0`; the draft
file is unchanged from `e3f58f0` to the pilot commit `e3fa63b`):
1. Status text brought up to date: P-185 (1) merged (`de6b231`) and verified (`460cec1`); P-184 `indep_check.py`
   PASS (`ec99c3d`); `analyze_faults.py` S5 for branch (ii) (`90abc34`); runner memory messages (`ff1a267`); D10
   trial list (`734e6ad`); the D10 pilot (restarted at `e3fa63b`; results `e522e44`), a negative pre-freeze result,
   2 of 6 tours passed (P-193; §0.16); the carry and memory fixes and the A7d change C2c that followed it (P-194,
   P-195, P-197, P-198; merged into `main` in `6b520cf`; §0.17, §10 item 3); the
   pre-freeze pilot of record (round 2) and its result ⟦PILOT:run_summary — pilot result in
   one line (run state, complete tours, smoke verdict, PASS count, failures by criterion id); from D36 report sections
   a and b⟧, committed in ⟦FILL: commit of the pilot results⟧.
2. Verdict driver `verdict.py` and reproducibility re-run `selfcheck.py` (`19579f0`) described in §7.4 and §7.6;
   scored-list rules `scored_list.py` and the registered list `scored_trials.json` (§3.4); low-memory wait (§7.3).
3. Disclosures §0.10-§0.15 (post-hoc D31/D32 analyses; carry values chosen after seeing data; pilot results seen
   before the freeze; tier-1 answers recorded after an abandoned first start, tier-2 answers and P-188/P-189 recorded
   while the pilot ran; rank 8 excluded by a carry stand gate decided before any pilot record; fault smoke tours on
   used seeds); P-190 and P-191 recorded before the first pilot record (§0.13).
4. Answers recorded in P-186 to P-198 folded into §0, §2, §3.1-§3.4, §4,
   §4.1, §5.1-§5.6, §6, §7.1,
   §7.3, §7.4, §7.6, §7.8, §8, §10, §12 and Appendix A; §9.1 lists them; §9.2 keeps only the items still open.
5. Pre-review findings (`docs/G4_PREREVIEW_2026-12-11.md`) answered in §2, §3.3, §3.4, §5.1, §5.3, §5.5, §5.6, §6,
   §7.3, §7.5-§7.7, §8, §10 item 11 (addendum R3-52 to R3-79).
6. §10 and §11 updated; new gaps §11 items 19-36; limitations §12 items 10-16 (revision 2a's "TF2-TF5 tours are not
   judged under §5.3" is withdrawn by P-188 D-2 a; item 15 is the two-round pre-freeze pilot history of P-193).
7. D10 pilot recorded as a negative pre-freeze result and its root causes (D40) disclosed (§0.16); pilot seeds and
   RCA seeds become development data, fresh range for the pilot of record (§3.4); zero-diff base moved (§10 item 5).
8. Changes after D10 (P-194 to P-198): memory fixes F1/F2 (§7.3); carry fixes P1 (compiler continuity), P2 (start
   guard, carry speed caps), P4 (carry-loss rule, "A empty") with their stop labels (§2, §3.3, §8); D42 fields
   required in scored records, failure category OTHER (§5.1, §7.1, Appendix A; reason rule amended by P-202 (2));
   A7d detector C2c (§4.1, §5.5, §8);
   round-2 pilot design, seeds 28151-28160 (+28161/28162), the last allowed round (§3.4, §10 item 7b); all chosen
   after seeing the D10 records and disclosed as such, with the partial-load drop gap and the deferred D45 injection
   tests (§0.17, §12 item 16).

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
   development and fault pilot (P-181, P-182, P-184), and the D10 pre-freeze pilot (P-183 D10, item 12 below). Only
   the scored block of §3.4 would be independent of the design.
2. **The evidence for random planner sequences is two full tours** (`FACT`, D28 README "3c result";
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
   then "A2/I1 failed"). It is round 1 of at most 2 fix-and-re-pilot rounds (P-193 (e)); its root causes are in §0.16.
   The **pre-freeze pilot of record** is the next pre-freeze pilot (round 2, the last allowed; P-193 (e), P-196),
   experiment `PR2`, on the fresh, disjoint seeds 28151-28160, topped up with 28161 and then 28162 only if the ten
   plans hold fewer than 15 E_z releases, holds by seed parity, with the deliberate stop after the first record and one
   resume repeated (decided, P-196; §3.4), at the merged code with the carry fixes and C2c (§0.17):
   ⟦PILOT:run_summary — pilot result in
   one line (run state, complete tours, smoke verdict, PASS count, failures by criterion id); from D36 report sections
   a and b⟧; starts: ⟦PILOT:starts — every start k with its head commit and UTC time; from D36 report section b⟧;
   results committed in ⟦FILL: commit of the pilot results⟧. It counts as closed only on the D36 report's
   `status.run_state` = `COMPLETE` (every trial with a record and a ledger line; `logs/PILOT_DONE` alone does not mean
   complete; if `INCOMPLETE`, the user chooses a manual resume or abandonment; decided for D10 by P-188 O-2,
   `INFERENCE`: applied in the same way to the pilot of record, Appendix Z item 23). It runs at the controller code of
   the freeze (§10 item 5; P-187 N-R3-6 a; base moved to its commit by P-193 (d); "the pilot's launch commit becomes
   the zero-diff baseline", P-196). Both pilots are development data: neither is part of any scored block, and both
   are reported (P-193 (e)).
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
12. **The D10 pilot's results were seen before the freeze** (`FACT` once it has run): controllers, thresholds and
    criteria were ⟦FILL: post_pilot_changes — written by hand at application, by this rule: "not changed after it" if
    no `docs/DECISION_LOG.md` entry committed after the first D10 record (written 2026-12-12T07:28:38Z, §0.13) changes a
    controller path, a threshold or a criterion of this text; otherwise "changed as follows, with the user's approval
    (P-<n>): …", one item per such entry with the pilot result (D36 report section) it followed; source: the
    DECISION_LOG entries with their commit times, and the D36 report⟧ (rule §8).
    P-188 (G-1, G-4, D-1..D-6, R3-79, X-1..X-3, T-split, F-order, O-2, the MEM rule), P-189 (`min_free_disk_gb`), P-190
    (freeze test scope) and P-191 (scope of D-2 a) were recorded while the pilot ran and before it had written any
    record (§0.13, §0.14), so none of their choices followed a pilot result; the scored `min_free_mem_gb` value is read
    mechanically from the pilot (P-188 MEM a, §7.3), not chosen. Choices made after the pilot results were seen are
    listed here: ⟦FILL: every DECISION_LOG entry
    recorded after the first D10 record that changes this text, each with its P-number and the pilot result it
    followed (addendum §4 step C), or "none"; and likewise every entry recorded after the first record of the
    pre-freeze pilot of record⟧.
    **Decided (self-review 2026-12-18 F1, ⟦FILL: DECISION_LOG row⟧):** because the two lists above are keyed on
    DECISION_LOG entries, a commit that changes scoring, verdict, runner or list code without its own entry (for
    example `c5edce0` on branch `g4-freeze-prep`, which changed when an NR1 NOT PASSED is final) would not appear; so
    this text also lists every commit from the pilot of record's launch commit (`2276c24`) to the freeze commit that
    touches a `FROZEN_PATHS` file, from `git log --format="%h %cI %s" 2276c24..FREEZE -- <FROZEN_PATHS>`, each with
    the DECISION_LOG row or discrepancy item it implements and whether it can raise P(PASS): ⟦FILL: post_pilot_commits
    — written at application by this rule⟧.
    `FACT` (already known, to be carried into that list): P-192 (NR1 a, NR2 a; scored runs only; the user approved
    before either the user or the assistant had seen a pilot result, but the assistant had read the tail of
    `start2.log`, showing safe stops, before writing the row; P-192's own timing note) and **P-193**, recorded after the D10 results and the D40 RCA
    were seen: the D10 result is recorded as negative; the scored `min_free_mem_gb` = 2.0 GB (read by the rule, not
    chosen); D10 and RCA seeds become development data; carry fixes P1/P2/P4 approved (`INFERENCE` from D40's
    proposals: P2/P4 change `seq_tour.py`, a controller path, and P1 the compiler, a scored-path file); the A7d change is deferred to a separate decision after the D41 replays; the
    zero-diff base moves to the next pilot's commit; at most 2 fix-and-re-pilot rounds (§0.16). Likewise recorded
    after the D10 results were seen, and before any round-2 record (`FACT`: DECISION_LOG dates 2026-12-12/13; no
    round-2 record exists when this text is written): **P-194** (memory fixes F1/F2; controller files, accepted only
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
    already excluded by G-1 c. Pilot of record (plans compiled with the gate, so `INFERENCE`: no rank-8 carry):
    ⟦PILOT:rank8_stand — rank-8 carries executed and their `robot_stand` counts over C1_park/C2_carry/C3_unpark, and
    any stand contact outside carries; from D36 report section d⟧. Disclosed as for edges 5 and 6 (§0.4).
15. **Fault smoke tours on used seeds** (decided, P-188 D-3 a): a new simulation, no new seeds. One fault-kind smoke
    tour each runs through `run.py smoke` at the code to be frozen, on the c1 seeds of the fault pilot (28135 TF1,
    28137 TF2, 28139 TF3, 28141 TF4, 28143 TF5; in `SEEDS_OK`), with plans recompiled with the final allowed set of
    §3.1 (not the edge-6 plans the fault pilot used), then `verdict.py --mode smoke`. They run after the D10 pilot and
    before the freeze, about 5-8 h serial (`INFERENCE`, open-decisions brief §2.3), outside the P-187 #18 cap (§6).
    These seeds were simulated before (fault pilot, P-184 reruns), so the tours are development data, not part of any
    scored block. Result: ⟦FILL: D-3 smoke result (records, `verdict.py --mode smoke` outcome per fault, commit)⟧.
    `INFERENCE` (P-188 D-3 a says "at the code to be frozen"): after P-193 that is the code with the carry fixes and
    the A7d change; both are decided (P-195, P-198) and merged into `main` (`6b520cf`), so these tours can run at that
    code. **Order (decided, P-199 (3)):** they run after the round-2 pilot of record, on the code to be frozen
    (Appendix Z item 25, resolved). Their plans are recompiled with the P1 compiler (plans compiled before P1 are not
    used, P-195). `FACT`: compile script, trial builder and launcher are prepared and committed, not run
    (`fault_smoke_d3/`, `f34b3b7`); the launcher refuses until the round-2 pilot has ended and while any frozen path
    differs from the round-2 launch commit. `INFERENCE` (P-199 (2)): a fault-path bug found by these tours cannot be
    fixed under a frozen controller path without voiding the round-2 pilot as the pilot of record; it is a finding for
    the user.
16. **The D10 pilot failed and the system was revised before the pilot of record** (`FACT`, P-193; D36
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
    requiring a new pre-freeze pilot after merge; the A7d change waits for the D41 replays and a separate user
    decision (latency against false alarms; since decided: C2c, P-198, §0.17); (d) the zero-diff base moves from `e3fa63b` to the commit of the
    pilot of record (§10 item 5); (e) at most 2 fix-and-re-pilot rounds before the freeze, D10 being round 1; every
    pilot, passing or failing, is reported. `INFERENCE`: because the fixes follow a seen pilot failure, the pilot of
    record is the first test of the revised system on seeds not used to design it; a zero-failure pilot bounds little
    (one-sided 95 %, rule of three; `docs/research/HANDOFF_DROP_DETECTION_PRACTICE_2026-12-12.md` P3.5): for the
    P-196 size, `pilot_r2/README.md` estimates (`INFERENCE`, handoffs within a tour correlated, so optimistic) about
    170 handoffs (bound about 1.8 % per handoff), at least 15 E_z releases (about 12-15 % on an A7d false alarm per
    E_z release) and about 50-60 carries (about 5-6 % on a P2/P4 false stop) for 10-12 tours, against about 9 % per
    handoff for a six-tour pilot of D10's size. The pilot is a feasibility check, not a reliability estimate.
17. **Changes chosen after seeing the D10 records; the last pilot round; a known detector gap** (`FACT` unless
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
    carries; C2c: 0 of 193 clean false positives, 5 of 6 recorded drops detected with unchanged latency, clean
    decisions at 0.15 s (max 0.30 s). Dynamic checks (development seeds): the P-194 regression (29899 c1 to handoff
    5, all of F1/F2/P1/P2/P4) is bit-identical (`04365de`); D46 (`3d5f039`): the C2c executor is bit-identical on the
    same prefix, and D10 tour s28148 no longer stops at k7 (window 1 mean −0.648 N, slope 10.6 N/s → re-check;
    window 2 mean +0.585 N → ok, 0.30 s after the separation point) and completes 8 handoffs with the expected state.
    `INFERENCE`: these show the fixes do what they were designed to do on the records that motivated them, not that
    they generalise; the pilot of record is their first test on unseen draws. (c) **Round 2 is the last allowed
    pilot round** (P-193 (e), P-196): there is no third fix-and-re-pilot round before the freeze under the decisions
    in force. **Decided (P-199 (2)):** if round 2 fails, no third round follows automatically; a root-cause analysis is
    done and the next step returns to the user as a scope decision. If round 2 passes, only scoring, report and
    documentation changes may follow without a new pilot; any change under the frozen controller paths voids the
    round-2 pilot as the pilot of record. (d) **Known detector gap, disclosed (P-198):**
    partial-load drops of the 28143 type (an E_z early release onto B's open lower fingertip, so B carries part of the
    load) are missed by C2c as by the previous rule V0 (28143: window mean +0.507 N, slope −7.1 N/s, so "ok", D45
    `DESIGN.md` §1); a real drop whose first window is reversed or rising would be delayed 0.15 s per re-check (none
    recorded). No recorded E_z drop exists, so C2c's detection in the E_z geometry is untested. The D45 stage 0
    injection tests run after the round-2 pilot and before the freeze, subject to a separate approval of machine time
    and the `inject.py` wrapper (P-198): ⟦FILL: D45 stage 0 result — if approved and run before the freeze: trials,
    drops detected / missed by C2c per injection type (including the 28143-type partial load), latencies against
    last contact + 0.2 s, results commit, and the DECISION_LOG row that records it; otherwise "D45 had not run at the
    freeze" with the reason; source: D45 results and `docs/DECISION_LOG.md`⟧.

## 1. Question and mapping to VALIDATION_PLAN G4
**Question (`PROPOSAL`):** with the classical controllers frozen at the step-4 configuration as amended by P-184, does
the bimanual system execute randomly drawn six-move sequences, planned over D22's checked grasp graph and compiled
offline, with every turn, handoff and reorient correct and traced, and does it answer injected faults with a bounded
retry or a safe stop decided from robot signals only?

| G4 item (`docs/VALIDATION_PLAN.md` lines 76-80) | Measurement / criterion (`PROPOSAL`) | Evidence today (`FACT`) |
|---|---|---|
| 1. Unique cube/orientation/arm frames; no ambiguous notation | `tests/test_g4_frames.py` frozen and run with 0 skipped; every scored turn's observed move equals the commanded move (§5.2) | 26 tests (commit `dcc9db0`); they pin D22 and D26 `tour.py` tables, not `compile.py` output (§11 item 7) |
| 2. Planner generates only feasible, collision-checked actions | every op of every scored plan passes `compile.py`'s static checks (recorded clearances, checked in scored mode, §3.3 (2)); executed with no judged contact (§5.2, §5.3); plan and compile failures counted and reported (§3.3) | 1000/1000 scored draws plannable with the allowed set (`results/coverage_x56_533000.json`); D10 pilot plans compiled 6/6 (`a01ce92`); scored plans not yet compiled; static only |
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
  only because the 29899 c1 regression to handoff 5 is bit-identical, `04365de`). `FACT`: all merged into `main` in
  `6b520cf` (`g4-carry-fixes` merge `30c7a7c`; C2c `002e3a9`). Grip 20 N, G2 fingertips, magnets on and counted per step.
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
  a hashed artifact). `FACT` (revision 2a): the runner holds a frozen-path list (`run.py`, still PROVISIONAL); a
  static coverage test (`tests/test_scored_g4_runner.py`, ast scan, nothing imported) checks that it covers every repo
  module `run.py`, `criteria.py` and `integrity.py` may load. The scan is conservative (modules reached only inside
  functions count), and it reaches far beyond the G4 files: through `layout.py` → D17 `hold.py` → D16 `grip_probe.py`
  the G4 worker loads E7's runner and with it the E4/E5/E1 runners and D8/D10/D11/D13/ER7/ER9 modules (all listed).
  Opened data files are covered by the manifest's artifact hashes and by a runtime test: one smoke worker with
  `sys.addaudithook` logs every `open`, and every repository or data path opened after import must be in
  `FROZEN_PATHS` or in `run.artifacts()` (`run.py` `artifact_paths`, "to be completed by the opened-files coverage
  test"; `FACT`: not written at PF `27a0f2d`, review 1 NB2 item 3; on `main` the test `tests/test_g4_opened_files.py`
  runs the offline scored path with a fake executor; addendum R3-59, R3-61 planned the real-worker run to ride on the
  pre-freeze fault smoke runs of §10 item 11 (P-188 D-3 a), but `FACT` (`fault_smoke_d3/README.md` item 5): no hook
  mechanism for a real worker exists in `run.py` or `seq_tour.py`, so that run is not prepared and is open, §9.2 O-8).
- The verdict driver `E9_scored_g4/verdict.py` and the re-run tool `E9_scored_g4/selfcheck.py` (`19579f0`), with
  `tests/test_g4_verdict.py` and `tests/test_g4_selfcheck.py`, are added to `FROZEN_PATHS` at the freeze. The coverage
  scan's roots are extended to both scripts. Also frozen: `tests/test_g4_frames.py` (§1 row 1),
  `experiments/D28_g4_planner/indep_check.py` (§7.7), `experiments/D28_g4_planner/compile.py` and `planner.py` (§2)
  and the stand check it calls (P-188 G-1 c; addendum R3-58), and the scored-list files of §3.4.
  `FACT` (PF `27a0f2d`): `scored_list.py`, `scored_trials.json` and `tests/test_g4_scored_list.py` are in
  `FROZEN_PATHS` (since `8cf86da`; `scored_trials.json` listed in `WRITTEN_AT_FREEZE`: it does not exist before the
  freeze and a scored start is refused while it is missing); the other files of this bullet, `compile.py`,
  `planner.py` and the D33 stand-check module included, were in no list at PF (`run.py:103-153` at PF; review 1 NB2
  item 2 and NB1). `FACT` (`run.py` `FROZEN_PATHS` at `aea37cc`): they are listed now (`verdict.py`, `selfcheck.py`,
  their tests, `tests/test_g4_opened_files.py`, `tests/test_g4_frames.py`, `indep_check.py`, `compile.py`,
  `planner.py`, `compile_batch.py`, `D33_edge_precheck/precheck.py`, the stand-gate tests), with `plan_provenance.py`
  and `tests/test_g4_plan_provenance.py` (P-192 NR2 a) and the D42 test files and the data they read
  (`tests/test_d42_carry_fixes.py`, `tests/test_d42_memory_fixes.py`, `D42_carry_fixes/fixtures/carry_signals.npz`,
  the folder `D28_g4_planner/results/compiled/pilot_d10`, `fresh_check_b1c/sha256_frozen.txt`; P-195 "add the new
  test and evidence files to FROZEN_PATHS"); the list is still marked PROVISIONAL until the freeze review. The scored list records each plan's compile provenance
  (compiler commit, allowed-set label, compile arguments) and each skipped draw's evidence for its reason (review 1
  NR2). `FACT`: at PF the list has no place for them (`run.py` `load_trials` refuses any trial field outside
  `TRIAL_FIELDS`) and the pilot plans carry `meta.allowed = "k8-x56"` and no compile commit
  (`results/compiled/pilot_d10/seq_528146.json` meta keys `moves`, `allowed`, `seed`, `note`); gated plans record
  `carry_stand_gate_mm` (above). Decided (P-192 NR2 a) and on `main` (`FACT`, merged with PF in `6b520cf`):
  `scored_list.py` rule R10 (§3.4) and the freeze tool `plan_provenance.py` (§3.3 (2)); their docstrings cite
  P-192 NR2 a since `c5edce0` (branch `g4-freeze-prep`; DISCREPANCIES D-6, resolved).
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

### 3.2 Holds and grasps (decided, P-183 D9; parity P-187 #12 a)
- Coax grasp families only (P-179 (1)).
- Both of B's receive holds, c1 (14 mm insertion) and straddle (25 mm) (`handoff.py` `HOLDS`), balanced: each hold
  gets exactly half of each block (P-187, format of `g4-prereview-fixes` `8cf86da`, `scored_list.py` rule R3), and the
  hold follows the seed's parity: even seed c1, odd seed straddle (P-187 #12 a; rule R4). With the consecutive seeds of
  §3.4 this alternates the holds by trial index. Every block size of §4 is even, so no rounding rule is needed.

### 3.3 Drawing and compiling sequences (`PROPOSAL`; stop rule decided by P-183 D6)
1. Trial i with seed s_i draws its sequence as `random_scramble(6, s_i + 500000)` (independent symbolic generator,
   `src/rubiknetic/cube_logic/scramble.py`, NumPy `default_rng`; the offset mirrors G2's `default_rng(seed + 500000)`).
   The start offset and misalignment come from `TR.start_draw(s_i)` as in the development tours.
2. **All scored plans are planned and compiled before the freeze** (static kinematics only; no simulation of a scored
   plan before the scored run). Each compiled plan becomes a hashed artifact in the manifest with its seed, sequence,
   cost, chosen branches and minimum clearances. `FACT`: not yet done for the scored list (§10 item 4). **Plan checks
   at the freeze step (⟦FILL: DECISION_LOG row⟧; with the continuity gate below):** `pilot_r2/check_plans.py` (a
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
   **Independent gate at the freeze step (decided, O-4 A, ⟦FILL: DECISION_LOG row⟧; DISCREPANCIES D-9):** the JSON
   gate `pilot_r2/check_plans.py` (G1-G5: plan binding, allowed tag and stand gate, excluded edges, no 2π wrap at an A
   receive, A-chain continuity <= 0.2 rad; written from the D40/D42 definitions, not by importing the compiler), used
   for the pilot of record (P-196), runs with its defaults on every hashed scored plan and every compiled skipped draw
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
   15.7 min wall, peak RSS 569 MB. One draw does not show determinism on every draw; the freeze-time run checks each.
3. A draw that the restricted planner cannot plan is **excluded** (outside the eligible set). A draw that plans but
   fails to compile is a **compile failure** (taxonomy `PLANNER_FAILURE`). Neither is silently replaced: the trial
   takes the next draw `s_i + 500000 + 1000·r` (r = 1, 2, ...), and every skipped draw is listed in the manifest with
   its reason. Both counts are reported (P-183 D6: counted, listed and reported, not gate failures). A fault trial whose
   draw has no operation of the fault's kind after the first completed turn (D7) is skipped in the same way: reason
   `no_eligible_fault_op`, next draw r + 1, listed, counted toward D6's 5 % (P-187 #13 a; how it is counted, (6)).
   `FACT`: all six D10 plans have an eligible operation for every fault (FRP §0).
4. **Stop rule (P-183 D6):** if more than **5 %** of the draws needed for the scored list are excluded or fail to
   compile, the pre-registration does not freeze; the result is reported to the user. `INFERENCE`: the planner-only
   result above (0/1000 excluded) predicts few or none; compile failures are not yet known for the allowed set.
   **What this means for 30 trials (`FACT`, `scored_list.py` R8):** the fraction is D6-counted skips (excluded +
   compile failures + `no_eligible_fault_op`) over draws = trials + skipped draws; one skip gives 1/31 = 3.2 % (the
   list can freeze), two give 2/32 = 6.25 % (it cannot). So the rule admits **at most one** skipped draw in the whole
   list; stated before any scored draw is compiled (⟦FILL: DECISION_LOG row confirming the reading⟧).
5. Compile cost (`FACT`, D28 README 3b): median 799 s per plan on 11 workers.
6. **Skipped-draw reasons (registered, P-187 N-R3-8 a):** `not_plannable` (excluded), `compile_failure`
   (`PLANNER_FAILURE`), `no_eligible_fault_op` (P-187 #13 a; counted in D6's "excluded" count, its reason still listed
   separately; decided, P-188 X-1 a; `scored_list.py` reason table on branch `g4-prereview-fixes`). Entry format
   `{seed, r, reason[, draw_seed]}` with draw_seed = seed + 500000 + 1000 r (P-187, format of `g4-prereview-fixes`
   `8cf86da`, `scored_list.py` R7), plus `compile` (provenance) and `evidence` (of the reason) per R10 (decided,
   P-192 NR2 a; on `main`). The verdict derives the excluded and compile-failure counts and n_draws from the
   manifest's `skipped_draws`. Counts given on the command line
   (`verdict.py --excluded/--compile-failures`) are a cross-check only; a mismatch is reported and keeps the verdict
   from being final (`verdict.pending_inputs`, `8cf86da`; `D6_COUNT_SOURCE = "manifest"` and the reason table set by
   P-187 in `b5f5058`, X-1 a in `d5db8b0`; both in PF).

### 3.4 Seeds (block decided by P-183 D3; sub-blocks decided by P-187 #12 a)
- **Scored block: 33000-33999** (sequence draws 533000-533999, +1000·r for replacements), decided by P-183 D3 after
  the unused-seed search below is **repeated and recorded** at the freeze (not yet done).
  **Repeat at the freeze (⟦FILL: DECISION_LOG row⟧):** `E9_scored_g4/seed_search.py` over 33000-33999 (draw offset
  500000, step 1000, `--rmax` ⟦FILL⟧), all branches, with `--ack E9_scored_g4/seed_search_ack.json` and `--own` for
  the list's own artifacts; JSON record in the freeze log. Acknowledged in advance (before the search is run): the
  two built-in uses named below (`coverage_x56_533000.json`, `tests/test_g4_criteria.py`) and the planner-only D35
  cost file `D35_stand_gate/results/gate_cost.json` (draws 533000-533999, cited in §3.1; not a simulation start).
  Any other STRONG hit fails the search and goes to the user; REVIEW hits are read by hand and listed in the record.
- **Sub-blocks (decided, P-187 #12 a):** clean tours 33000-33019 in trial order, even seed c1, odd seed straddle;
  fault tours 33500-33509 in the order TF1 c1, TF1 straddle, TF2 c1, ..., TF5 straddle (so G4-2 33500-33501, G4-3
  33502-33503, G4-4 33504-33505, G4-5 33506-33507, G4-6 33508-33509); replacements only by §3.3's draw rule (the seed
  stays, the draw changes). §7.6 re-run trials: 33000 (c1) and 33001 (straddle).
- **Registered seed list (⟦FILL: DECISION_LOG row⟧):** the input of the list writer is the JSON that
  `scored_list.py --skeleton` prints at the list's compile commit: every seed, block, hold, fault and re-run key comes
  from the frozen constants of `scored_list.py` (R1-R9), so it is not stored as a separate file; the filler
  (`fill_scored_trials.py --seed-list`) refuses a seed list whose fixed fields differ from `scored_list.skeleton()` and
  fills only `sequence`, `plan`, `fault_op` (and `r` / `draw_seed` for a skipped draw) from the compile. The skeleton
  printed for the list is kept in the freeze log with its SHA-256.
- **Registered list:** `E9_scored_g4/scored_trials.json` is a frozen path, written at the freeze. Its rules are
  `E9_scored_g4/scored_list.py` (frozen; rules R1-R9 at PF `27a0f2d`: written in `8cf86da`, parameters set by P-187
  in `b5f5058`, X-1 a in `d5db8b0`; R10 decided by P-192 NR2 a, on `main` since `6b520cf`): R1 every seed in 33000-33999 (P-183 D3); R2 the six blocks G4-1..G4-6,
  N_CLEAN = 20, n = 2
  per fault (§4); R3 each hold gets exactly half of each block; R4 hold by seed parity; R5 the sub-block ranges above;
  R6 each fault op is the first eligible op (P-183 D7); R7 every skipped draw is listed with a registered reason
  (§3.3 (6)), and nothing else; R8 D6's 5 % stop rule; R9 the §7.6 re-run trials named in `selfcheck_rerun`; R10
  (review 1 NR2; decided, P-192 NR2 a; the code's stale "PROPOSAL" note was corrected in `c5edce0`, DISCREPANCIES
  D-6) every trial has an entry in a top-level
  `compile_provenance` map keyed `<exp>/<tid>` (trial fields stay `TRIAL_FIELDS`) and every skipped draw has `compile`
  and `evidence`; all share one compiler commit, the label "P-184(1) k8 minus ranks 5,6,8; carry stand gate 10 mm
  (P-188 G-1 c)" and one set of compile arguments (k 8, excluded ranks 5, 6, 8, six moves, gate 10.0 mm, plus the
  `allowed_tag` and `note` strings), and each plan's `meta` and `carry_stand_gate_mm` agree with them. In scored
  mode `run.py` refuses a start (first start and every resume) while a rule parameter is undecided or a rule is broken.
  At verdict time `verdict.py` re-checks the registered list (a broken rule makes the run INVALID; an undecided
  parameter keeps the verdict PROVISIONAL), and `integrity.py` makes INVALID a manifest whose `config` or
  `skipped_draws` differ from the registered file's, not only its `trials`. `FACT`: the verdict-time check runs the
  same code as the start check; it is not an independent implementation (`scored_list.py` docstring); each
  resume already compared `mode`, `trials`, `config` and `skipped_draws` with the file (`run.py:633-637` at
  `e3fa63b`).
- **Checked (2026-12-08):**
  - `docs/DECISION_LOG.md` ranges: 28100-28199 (P-174, P-180; 28124-28127 step-3 pilot; 28128-28129 3c; 28130-28134
    fault development; 28135-28144 fault pilot; 28145-28150 D10 pilot; since P-196, 28151-28162 the pilot of record
    (compiled; 28151-28160 run, 28161/28162 only by the E_z floor); the whole block is "not eligible for the G4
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
  28148), the P-194 regression (`04365de`: 29899); D42/D43/D44 are offline on committed records. D45 (design only,
  `bdc6d49`) plans injection trials on development seeds only.
- **Pre-freeze pilot of record (round 2 of at most 2, the last; decided, P-196, approving option C of
  `experiments/E9_scored_g4/pilot_r2/README.md`, `788bdee`):**
  - **Seeds:** the fresh range 28151-28199, "confirmed unused by a full audit (records, plans, trial lists,
    manifests, all branches, analyses; FACT) and inside the existing `SEEDS_OK` guard, so no controller change; these
    count as fresh under P-193 (b)" (P-196). Disjoint from the scored block 33000-33999 and its draws, and from the
    G3 and B1c reserved ranges.
  - **Size (option C; rule fixed before any compile):** compile draws 528151-528162 (plan draw = seed + 500000); run
    28151-28160; if those ten plans together contain fewer than 15 E_z releases (A→B handoffs whose A grasp is `n+z`,
    counted statically from plan content), add 28161, then 28162, until the total reaches 15 (at most 12 tours). The
    pilot's E_z share is reported against the batch base rate (about 28 %). `FACT` (`420fdef`, committed before
    launch; `pilot_r2/plan_check.json`, `pilot_r2/trials.json`, `pilot_r2/README.md` "Status 2026-12-18"): 12/12
    plans compiled (528151-528162), `check_plans.py` 0 failing; the ten core plans hold 21 E_z releases (>= 15), so
    28161/28162 are not added (their plans stay committed, unused); `trials.json` lists the 10 tours 28151-28160
    (experiment `PR2`, parity holds); `run.py smoke --dry-run` exit 0. Seeds run and E_z count:
    ⟦FILL: pilot-of-record seeds — the seeds run (28151-28160 plus 28161 and/or 28162 if the E_z floor added them),
    the static E_z release count of the ten core plans and of the plans run, and the E_z share against the batch's
    about 28 %; any draw replaced under §3.3 (3) with its reason; source: `pilot_r2/plan_check.json` and
    `pilot_r2/trials.json` as committed before launch⟧.
  - **Which tours give the `PILOT` values (decided, P-199 (1)):** every round-2 tour that runs counts for the pilot's
    pass/fail and its `PILOT` values, including 28161/28162 had the E_z top-up added them; the 10-seed core figures are
    reported alongside. Core-only figures: no top-up seed ran (`FACT`, `420fdef`: 21 E_z releases in the core), so the
    tours run are the core and no separate figures arise (DISCREPANCIES D-8, settled).
  - **Holds:** by seed parity, even c1, odd straddle, as the scored rule R4. **Label:** experiment `PR2`.
    **Kill-and-resume:** the deliberate stop after the first record and one resume are repeated (P-196: "run.py's
    resume path changed since e3fa63b").
  - **Preconditions before compile/launch (P-196):** `g4-carry-fixes` merged after the bit-identical P-194 regression
    (`FACT`: `04365de`, merge `30c7a7c`); the A7d change decided and merged (`FACT`: P-198, `002e3a9`); everything
    merged into `main` (`FACT`: `6b520cf`); plans compiled with the merged compiler (`--k 8 --exclude-ranks 5,6,8`,
    10 mm gate, P1 continuity) and passing `pilot_r2/check_plans.py`; `trials.json` and plans committed before launch;
    compile only when no other MuJoCo job runs. `FACT`: compile, plan gate, trial list and plans committed before
    launch in `420fdef` (above); the launcher logged `launch_utc 2026-12-18T20:33:15Z`, `head 2276c24`,
    `kill_resume 1` (`pilot_r2/logs/HEAD_at_launch.txt` in the main tree, untracked, read only); the pilot was running
    when this was written and no round-2 record or log line beyond that file was read for this text.
  - The pilot's launch commit becomes the zero-diff baseline (P-196, P-193 (d); §10 item 5).

## 4. Conditions and blocks (decided where marked)
| ID | Trials | Seeds | Kind | Scored |
|---|---|---|---|---|
| G4-1 | 20 random six-move tours, full plan, 10 c1 / 10 straddle (**decided, P-183 D2**) | 33000-33019 (P-187 #12 a) | clean tour | yes |
| G4-2 | TF1 x 2 (one c1, one straddle): first-attempt receiver miss at a B receive after >= 1 turn; tour continues to the end of the plan | 33500-33501 | fault | yes |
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
- **Fault block sizes (decided, P-187 #11 a): n = 2 per fault, one per hold (10 fault tours).** Basis (revision 2's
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
  not detected by C2c's window and relies on branch (ii) or the watch (§0.17 (d)).

## 5. Criteria (stated before any scored data; `PROPOSAL`)
The worker records raw values; the independent verdict script (`criteria.py`, §7.5) recomputes every criterion from
them with its own copy of the limits. **A trial passes only if all apply.** Zero tolerance wherever G2 used it.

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
  `a7d_entries_missing`). Checked first on the D10 records, before that change is merged (review 1 NR5):
  ⟦FILL: field_presence — for each complete pilot record listed in `pilot_d10/run/results/LEDGER.txt`, whether the
  key `online_decisions` is present with a list value, and, if the record completed a handoff, whether `A7d_log` or
  any `handoff_logs[*].A7d` is present; read-only (`json.load` of each `D10/<tid>.json`, no write); written by hand as
  "present in n of 6 records" with every record that lacks one; not a D36 report field⟧.
- **D42 and C2c fields in scored records (decided, P-197 (1)):** a scored record (`scored: true`) that carries none
  of the D42 fields (`carry_logs`, `online_rules` `carry_loss` / `start_guard_rad` / `a_empty_mm`, or a D42 stop
  reason) fails: NOT_CHECKABLE under "8 thresholds" (missing fails, as for other scored fields). Smoke records and the
  D10 pilot records (written without them) are judged as before. A record that carries any D42 field must carry all
  three settings, a `carry_logs` entry with its start guard (and, if the guard let it move, its carry-rule entry) for
  every executed carry and a start guard for every executed A receive (P-195 registration; `FACT`,
  `criteria.d42_record`, `d42_online_failures`). **Decided (O-3 A, ⟦FILL: DECISION_LOG row⟧; P-197 (1)'s rule
  extended):** a scored record without `online_rules["A7d_c2c"]` = [2.5, 0.6] fails NOT_CHECKABLE under "8
  thresholds", and every A7d release of a C2c record must carry its `windows` (`FACT`, code since P-198:
  `criteria.thresholds_in_force`, `_a7d_c2c_failures`).
  `FACT` (D42 `d10_rejudge.json`): the six D10 records give the same verdict, failures and reasons with and without the
  D42 registration (no D10 record is a D42 record).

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
  values), the pre-freeze pilot of record (⟦PILOT:d8 — D8 outcome: number of handoffs, max mm /
  max °, PASS / FAIL / NOT_CHECKABLE counts; from D36 report section a (its D8 column)⟧) and the P-185 verification prefixes
  (`460cec1`: 29899 c1 and 28129 straddle; `FACT`: both carry the field, 58 and 60 phase entries, 5 handoffs each; D36's
  example report on them (`1f41221`, `example_p185_regress.md`) gives 10/10 PASS, 0 NOT_CHECKABLE, max 0.262 mm /
  0.608°). A D10 NOT_CHECKABLE is a mechanical fault to be fixed and the pilot rerun; a D10 FAIL goes back to the user
  (P-186 (4); `INFERENCE`: the same consequence applies to the pilot of record, Appendix Z item 23; whether a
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
  wrap defect, §0.16). Pre-freeze pilot of record: ⟦PILOT:carry — per-carry displacement range, segment maximum and post-carry
  static drift against the 0.10 mm trigger (trips, if any); from D36 report section e⟧. `FACT` (PF; `b304ab6`):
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
- reported only: TF5's latency from the first unsupported step (0.98, 2.58, 0.204 s on the same records); TF3's
  `jam_stop` time from TURN start; TF4's R2 time from B's opening.
- `FACT` (code): `analyze_faults.py` S1 (TF3/TF4 "audit confirms turn failed") and S6 (later turns) read the stored
  `ok_oracle`/`ok_all` flags. `criteria.py` (`fault_signals`) replaces both checks by raw recomputation; the scored
  verdict is `criteria.py`'s (§7.5), `analyze_faults.py` remains the development checker.

### 5.6 Verdict (as G2 §4.4)
- **INVALID**: any G2 §4.4 cause (no manifest, unparsable record, ledger mismatch, unlogged or foreign files, any
  `*.json.tmp`, inconsistent start log, frozen path differing from the manifest commit or dirty, trial list differing
  from the registered list, artifact SHA-256 mismatch incl. every compiled plan, record metadata mismatch), plus a
  failed reproducibility re-run (§7.6); a manifest `config` or `skipped_draws` differing from the registered list's, or
  a registered list breaking a decided rule of §3.4; a record whose `fault` (`id`, `op`) differs from its manifest
  entry's `fault` / `fault_op`, whose `ops` differ from the hashed plan's operations, or whose `plan` does not name the
  manifest plan; a record whose kind (clean or fault id) does not match its registered block. `FACT`: these binding
  checks are `integrity.binding_problems` (record ops compared in seq_tour's `op[:move]` encoding) and the block/kind
  check in `criteria.aggregate`, on `g4-prereview-fixes` (`8cf86da`, pre-review B2, with tamper tests).
- G2's further cause "stored pass differing from the independent recomputation" does not apply (decided, P-187 #7
  a): the runner stores no pass and `criteria.py` is the only verdict path. A record that carries a `pass` key is
  INVALID (guard against a second verdict path; `criteria.py` `STORED_PASS_RULE = "invalid_if_present"`, mechanism
  `8cf86da`, value `b304ab6`, PF).
- **INCOMPLETE**: a manifest trial without a record; after the last allowed start, NOT PASSED. **Exception (decided,
  P-192 NR1 a):** a scored run that stops (start cap, compute cap or abandonment) after one or more scored records
  have failed is **NOT PASSED**, final once every other pending input is resolved; the missing records are reported.
  `FACT` (`main` `aea37cc`; `g4-review1-verdict` `2bbb0b5`, merged): `criteria.FAILED_WHILE_INCOMPLETE_RULE =
  "not_passed"`; `criteria.aggregate` reports the case as `failed_while_incomplete` (failed and missing trials) and
  sets NOT PASSED. The code gives NOT PASSED as soon as a judged scored record fails while a trial lacks a record
  (PASS is then unreachable); since `c5edce0` (branch `g4-freeze-prep`; DISCREPANCIES D-4) `verdict.py` keeps that
  NOT PASSED non-final (pending input `run_stopped`, so PROVISIONAL) until the run has stopped: the start cap is used
  (read from `STARTS.txt`) or the operator states the stop with `--run-stopped abandoned`, recorded in
  the verdict. **Decided (F2, ⟦FILL: DECISION_LOG row⟧):** a scored run that stops (compute cap or abandonment,
  stated with `--run-stopped`) with trials lacking a record and **no** failed record is **NOT PASSED**, final once
  every other pending input is resolved; the missing records are reported, and no pass rate is reported for it
  (`verdict.py` `stopped_incomplete`, ⟦FILL: commit⟧). The verdict of record is the
  **first** verdict run after the run has stopped with no pending input (decided, F3, ⟦FILL: DECISION_LOG row⟧);
  the report lists every file in `verdict_runs/` with its status, inputs and flags, and two runs after the stop with
  the same inputs and different statuses are reported and make the result INVALID pending review. (Before NR1, at PF `27a0f2d`, INCOMPLETE took precedence over a failing record, so such a run was not
  final until six starts were used; review 1 NR1.)
- **PASS**: every scored trial passes (zero tolerance).
- **NOT PASSED**: otherwise.
- **RERUN_REQUIRED (not a verdict):** the verdict driver runs the integrity checks twice; if they disagree, no verdict
  is given and the driver is run again (§7.4, "a file-read INVALID must reproduce", as G2 §6).
- **PROVISIONAL:** a verdict is final only in scored mode, with `run.py` `FROZEN = True`, no TBD constant left in
  `criteria.py` and the driver's list of pending inputs empty; any other verdict is labelled PROVISIONAL. A smoke run
  (the D10 pilot) is never a G4 verdict. Each pending input clears only on its own condition
  (`verdict.pending_inputs`, `g4-prereview-fixes` `8cf86da`, pre-review B1): `list_rules` when no `scored_list.py`
  parameter is undecided (§3.4); `plan_counts` when the D6 counts come from the manifest's registered `skipped_draws`
  (§3.3 (6)) and agree with any command-line counts; `selfcheck` when every registered re-run key has an identical
  full-mode result (§7.6). The stored-pass guard (above) and the failure-reason table (§7.1, Appendix A) are
  `criteria.py` constants (`STORED_PASS_RULE`, `FAILURE_REASON_TABLE`, set by P-187 in `b304ab6`; `FACT`: at PF
  `criteria.TBD` has no constant left at None). A test drives a complete, frozen, fully decided synthetic run to `final:
  true`
  (`tests/test_g4_verdict.py`, `8cf86da`).
- **Reported:** one-sided 95 % Clopper-Pearson upper bound on the per-tour failure rate of G4-1 (G2's form:
  `E8_scored_g2/G2_REPORT.md` reports 0/100 as 3.0 %); per-turn and per-handoff maxima; the excluded and
  compile-failure counts; G4-7; the failure reason of every failing record (§7.1, report only).

## 6. Sample size and compute
**Basis (`FACT`):**
- measured wall per full six-move tour: 134-135 min (3c, two tours in parallel, 10 handoffs each);
  `D26_handoff_pilot` step-3 pilot 95-102 min (fixed tour, two at a time); D10 pilot (one at a time, 6 tours;
  `FACT`, `d10_pilot_final.md` section c): 1746-9320 s per tour, 8.95 h in total, against 8820-11820 s modelled for
  all planned ops; four tours stopped early, so only s28145 (9099 s) and s28146 (9320 s) are full-tour times;
  pre-freeze pilot of record (one at a time; `INFERENCE`, `pilot_r2/README.md`: about 20-35 h for 10-12 gated
  tours, about 1.9-2.0 h per full tour on a quiet host, 2.7-3.0 h busy, plus about 1.2-1.6 h of compile):
  ⟦PILOT:wall — measured wall per tour (min-max) against the D28 model's per-plan values (D10: 16.6 h for its 6
  plans); from D36 report section c⟧;
- wall model (`INFERENCE`, D28 README: 375 s per handoff or reorient, 470 s per turn): with rank 8 excluded (G-1 c;
  17.26 handoffs, 5.22 reorients, 6 turns): 375 s × (17.262 + 5.216) + 470 s × 6 = 11,249 s, about 187 min per tour
  (D35 §4 (a): 3.125 modelled h per draw, +0.21 h against rank 8 kept, where the means 14.57 / 5.87 gave about 175
  min); the earlier figure (mean 163 min, range 128-191 min) was over the 100 compiled plans with edges 5 and 6;
- runs one at a time since 2026-12-08 for memory (`logs/s4_faults_seq.sh`); the laptop is shared with another project
  whose WSL jobs keep running (P-185 (3)); G2 pilot 4 had ENOMEM retries with other WSL jobs (G2 §6); the fault pilot
  was stopped once by Claude Code's memory-pressure reaper (D28 README);
- P-168 R-5 caps classical G4 pilots and RCA at about 5 compute days. **Cap for the D10 pilot plus the scored run
  (P-187 #18 a, amended by ⟦FILL: cap row⟧ before the freeze): 120 h of wall time including resumes**, a
  machine-time trigger, not a target and never a result: when it is exceeded the user is told the hours only, and the
  run continues (below).
  `INFERENCE` (brief §1, updated for G-1 c): about 99 h modelled (D10 about 16.6 h; clean block about 62 h with rank 8
  excluded, about 58 h with it kept; faults about 14 h; re-runs about 6 h). The P-188 D-3 fault smoke tours (about 5-8
  h, §0.15), the scored compile, the freeze selfcheck and the D-5 slow tests are outside the cap (open-decisions brief
  §4). `FACT`: D10 used 8.95 h wall. **Decided (O-5 A, ⟦FILL: DECISION_LOG row⟧, as P-187 #18 a reads):** only the
  D10 pilot and the scored run count against the cap; the pre-freeze pilot of record (round 2), the D41 replays, the
  D46 checks, the P-194 regression, the D-3 smoke tours and the D45 injection tests (if approved) are reported with
  their wall time but not counted. `run.py` `COMPUTE_CAP_H` = 120.0, `D10_COMPUTE_H` = 8.95 (⟦FILL: freeze
  commit⟧), `compute_line`: a scored start logs "compute used" = `D10_COMPUTE_H` plus the summed `wall_s` of the
  run's records over all starts (tours lost to an interruption and time between tours are not counted, so a lower
  bound) against 120 h, at the start and after each record; above the cap the line reads REPORT-AND-CONTINUE: the
  operator tells the user the hours used, never a per-tour result, and the run continues to 30 tours (and the §7.6
  re-runs), without an exception (P-300, rule 6); the runner does not stop itself. Only a real stop with tours missing is
  stated to the verdict: `--run-stopped abandoned` (F2). With the result, the report also gives the elapsed time
  from the first STARTS line to the last record (reported only). Budget left for the scored run: the cap minus D10's
  8.95 h of record wall time, against about 82 h modelled (`INFERENCE`).

**Zero-failure design:** PASS requires 0 failures in N_clean tours. With 0/N the one-sided 95 % upper bound on the
per-tour failure rate is 1 − 0.05^(1/N) (rule of three: 3/N). Per-turn and per-handoff bounds would assume
independence that tours do not have (shared cube, shared start, one F/T guard-noise stream, §11 item 9); they are
reported as descriptive counts only.

| Option | N_clean (c1 / straddle) | Upper bound 0/N (rule of 3) |
|---|---|---|
| A | 10 (5/5) | 25.9 % (30 %) |
| **B (decided, P-183 D2)** | **20 (10/10)** | **13.9 % (15 %)** |
| C | 30 (15/15) | 9.5 % (10 %) |

- `INFERENCE`: with an independent per-tour failure probability p over the 30 scored tours (20 clean + 10 fault,
  P-187 #11 a), P(PASS) = (1 - p)^30: 0.74 at p = 1 %, 0.40 at 3 %, 0.21 at 5 %. Per hold (10 clean tours) the 0/10
  upper bound is 25.9 %.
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
  `missed_detections`. Required in scored records as §5.1 states (P-197 (1); DISCREPANCIES D-2). The trace and signal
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
  interruption, never a failing record. After it: MemoryError, OSError, a broken pool are interruptions (exit 3); any
  other exception is a failing record.
- At most 5 resumes (6 starts); still INCOMPLETE after that is NOT PASSED. A code fix needs a new revision, review,
  freeze and a fresh run in an empty folder.
- Before a resume, leftover workers are stopped; in-flight temporary files of manifest trials move to `_interrupted/`;
  records without a ledger line are reconciled; every start logs the records present.
- Each STARTS line carries the SHA-256 of `MANIFEST.json` and of the previous STARTS content. `STARTS.txt`,
  `LEDGER.txt` and `MANIFEST.json` are committed after the run, as G2's results were. **Launch and logs
  (⟦FILL: DECISION_LOG row⟧):** every start is made by `E9_scored_g4/run_scored.sh` with
  `G4_FREEZE_COMMIT` = the freeze commit named in the freeze row (the launcher refuses a start whose frozen paths
  differ from it); each start's output goes to `E9_scored_g4/scored_logs/start<k>.log` (last line `start<k> exit N`),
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
    expected to be lower than D10's, which makes the 2.0 GB floor more conservative for the code that runs. Whether
    the pilot of record's peak RSS re-derives the value is not decided (§9.2). `FACT` (`c5edce0`): the scored list's
    skeleton config (`scored_list.SKELETON_CONFIG`) carries `min_free_mem_gb` = 2.0 (it was `None` with a stale "set
    at the freeze" comment, DISCREPANCIES D-7); `run.py` has no default and refuses a list without it. The D10 pilot ran at the provisional 2.0 GB (`734e6ad`). The rule was recorded after a first pilot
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
    the pilot of record runs the merged runner, so its records carry `mem_wait`.
  - Recorded per record (`FACT`, `run.py`): load average and free memory at the tour's start, peak RSS of the worker,
    and `mem_wait`.
  - Interruptions caused by memory pressure, including Claude Code's background-shell memory reaper stopping a run,
    are handled by the rules above (resume, at most 6 starts) and by the cause rules below; a tour lost this way is
    re-run, never scored as failed. Exception, unchanged: after the first control step an error that is neither
    `MemoryError` nor `OSError` is a failing record (above). A broken line in `STARTS.txt` or `LEDGER.txt` stays
    INVALID (§7.4); there is no repair.
  - **Limitation (stated with any result):** the run shares CPU and memory with unrelated jobs. `INFERENCE`: this can
    change wall time, real-time factor (G4-7) and the number of interruptions; the physics is single-process and
    deterministic per seed, which §7.6's bitwise re-run tests.
- **Cause of an interruption (decided before the freeze, ⟦FILL: crash rules row⟧; written after PR3's start 2 was
  ended by another job's memory use, `PR3_CRASH_EXCEPTION_BEFORE_READING.md`).** Every start that ends without
  `exit 0` is classed by the assistant before any resume, from the evidence only: the recorder's file (written
  outside the results folder while the run and the §7.6 re-runs go on, ⟦FILL: recorder commit⟧), the kernel and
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
    The run is then **always** resumed, within the 6 starts, whatever has been recorded so far: there is no choice,
    so no result can influence it (rule 1).
  - *Inside*: a python crash line of the run, or the worker above 1.5 GB of its own memory when it was ended. The run
    is then stopped, and the stop is stated with `--run-stopped abandoned`. Plainly: **one crash of our own code
    ends the scored run as NOT PASSED** (F2, §5.6), where it was a resumable interruption before (rule 2).
  - *Not shown*: anything else, including Ctrl-C, a closed terminal and a kill by a person, which are never
    "outside". The run may be resumed after **one** such interruption **per run**, and the lost tour is marked "cause
    not shown" in the report. A second "not shown" interruption anywhere in the run applies rule 2: counted per run,
    not per tour, so that a fault of our own that comes and goes cannot hit different tours and still end in PASS
    (rule 3).
  - A `MEMWAIT` stop (the runner gave up waiting for memory before a tour; its log says "low memory before tour")
    loses no tour and is resumed like rule 1.
  - **Every tour lost in flight is re-run once after the scored run** by §7.6's procedure and compared bit by bit
    with its record, besides 33000 and 33001 (rule 4). A tour is lost in flight when a start ended without `exit 0`
    after the tour had been handed to the worker and before its record was written: the first trial in list order
    without a record when that start ended (the next start's `present` list), unless that start ended in a `MEMWAIT`
    stop. If it is 33000 or 33001, one re-run serves both rules (a second is refused). After an inside stop the lost
    tour has no record and is not re-run. These re-runs are made before those of 33000 and 33001.
  - **A re-run that is lost** (of a lost tour or of 33000/33001) is classed by the same rules. Outside: made again
    (`selfcheck.py` allows a new attempt for a key without a result and lists the aborted one). Not shown: it counts
    toward the same one per run as the scored starts; within it, made again; beyond it, rule 2. Inside (a crash line
    of the re-run's worker, or it above 1.5 GB): **G4 is not passed**, as for a crash of our own in the run. All
    records exist by then, so `--run-stopped` cannot express this and the verdict tool may still print PASS; the
    report states NOT PASSED with this rule, beside the verdict tool's output. Before the first verdict after the stop,
    `tools/check_lost_tour_reruns.py` (not frozen, ⟦FILL: recorder commit⟧) must exit 0: every lost tour has an
    identical result for this manifest. `FACT` (`verdict.py`, `main` `49cac47`): the verdict is held pending only for
    the registered keys, so it does not notice a missing re-run of a lost tour, but it reads every attempt and a
    non-identical one makes the run INVALID. Cost (`INFERENCE`, PR2's walls): about 2.4 h per lost tour, at most
    about 17 h for five; not in `compute_line`, reported.
  - The report lists every interruption with its class, its evidence, the tour lost, its re-run and the time lost.
- **Launch procedure (P-186 (5)):** the D10 pilot and the scored run are started in the foreground of the user's own
  WSL terminal (Ubuntu-24.04, `~/.venvs/rubiknetic`, repository `/mnt/c/dev/Rubiknetic`), not from a Claude Code
  background shell and not detached with `setsid`/`nohup` (`docs/REPRODUCE.md` §2.2). `FACT`: Claude Code's
  memory-pressure reaper stopped G4 development runs three times: 28131 (fault development wave), 28141 (fault pilot),
  and the first P-185 verification chain during 28129 (D28 README lines 198-199, 235-236, 325-326); the chain rerun
  from the user's own WSL terminal completed (`460cec1`). The pilot launcher `pilot_d10/run_pilot.sh` (`e3f58f0`)
  makes start 1 stop itself after the first record is linked (`--stop-after 1 --stop-point after_link`), resumes once
  automatically, and leaves any later interruption for review (`FACT`, D10: start 1 stopped after the first record,
  start 2 resumed, reconciled the orphan and did not re-run it, `d10_pilot_final.md` section b). The pilot of record
  has its own launcher and folder (`FACT`: `experiments/E9_scored_g4/pilot_r2/run_pilot.sh`, `788bdee`; it repeats the
  deliberate stop after the first record and one resume by default, `R2_KILL_RESUME=0` turns it off; it refuses unless
  `trials.json` and every plan are committed and unchanged, no other MuJoCo job runs and the dry run passes; P-196
  keeps the kill-and-resume). The pilot of record starts from a clean, committed HEAD (FRP N7):
  ⟦PILOT:frozen_checks — the frozen-path checks of every pilot start (independent git diff over the manifest's
  frozen paths from the manifest commit to each start head; the runner's own resume check; `integrity.code_problems`);
  from D36 report section b⟧. `FACT`: the runner at `e3fa63b` does not log `git status --porcelain` per start (the
  pilot's STARTS line has the keys `free_mem_gb`, `head`, `k`, `loadavg`, `orphans`, `present`, `reconciled`,
  `stopped_workers`, `time`; D-4 below is new code), so the D10 pilot's per-start porcelain is not recorded; the tree was
  clean on frozen paths at 06:16 UTC (open-decisions brief header and §2.4). The pilot of record runs the merged
  runner, which logs `frozen_porcelain` and the STARTS hash chain on every start (`FACT`, `run.py`/`integrity.py` at
  `aea37cc`: `CHAIN_KEYS`, `starts_tree_notes`).
- In smoke mode each STARTS line records `git status --porcelain -- FROZEN_PATHS`, and a start or resume with a dirty
  frozen path is refused (decided, P-188 D-4 a; `FACT`: coded in `415f163`, merged in PF `34dd8ee`: `run.py` refuses
  every start, smoke and scored, first and resume, with a dirty frozen path, and each STARTS line logs
  `frozen_porcelain`; the verdict shows it per start, report only, `1c46e01`). Smoke records (the D10 pilot, the
  D-3 runs) are re-judged as evidence for the frozen code (P-187 N-R3-6 a), so they need scored mode's clean-tree
  guarantee; development runs that need a dirty tree use the `seq_tour` command line. `FACT` (`run.py` at `e3fa63b`):
  a smoke run's commit is `head + "+smoke"` with no clean-tree check (`:989`); resume compares commits only
  (`:645-649`); a scored start already refuses a dirty tree (`require_clean_commit`, `:937-940`).
- `run.py` and `selfcheck.py` set `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS` and `MKL_NUM_THREADS` to 1 before any
  worker is spawned; the values are recorded in the manifest's `environment` and compared on resume. `FACT`: today the
  pin is set only in `pilot_d10/run_pilot.sh:6`; `ENV_COMPARED` is at `run.py:69` and `environment()` at `:910`
  (`e3fa63b`); unchanged at PF `27a0f2d` (`ENV_COMPARED` at `run.py:95`; review 1 NB2 item 5). On `main` (`FACT`,
  `aea37cc`): `run.py` `THREAD_VARS` pinned to `THREAD_PIN` = "1" and `"threads"` in `ENV_COMPARED`; `selfcheck.py`
  not re-read for this. `INFERENCE`: the pilot records ran with the same values, so re-judging them is
  unaffected.
- `run.py` and `selfcheck.py` refuse to run when `sys.flags.optimize` is set: `FACT` (`seq_tour.py`), `python -O` would
  strip the seed guard (`:133`) and the plan and fault-op asserts (`:135-137, 151-155`); the `RUNNER_ENV` check
  (`:1022-1024`) is a `raise` and is not affected. `FACT`: no such refusal in PF `27a0f2d` (review 1 NB2 item 5); on
  `main` `run.py` refuses in both modes when `sys.flags.optimize` is set (exit 2; `aea37cc`); `selfcheck.py` not
  re-read for this.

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
5. Unresolved items (TBD constants in `criteria.py`, pending inputs of the driver, undecided `scored_list.py`
   parameters) are listed. Any of them makes the verdict PROVISIONAL (§5.6).
Every run is kept as `verdict_runs/VERDICT_<UTC %Y%m%dT%H%M%S.%fZ>.md/.json` in exclusive-create mode; there is no
"latest" file. Command: `python experiments/E9_scored_g4/verdict.py RESULTS_DIR --mode scored [--selfcheck FILE ...]`
(smoke: `--mode smoke --trials FILE`). Exit 0 PASS, 1 NOT PASSED / INCOMPLETE, 4 INVALID / RERUN_REQUIRED.

### 7.5 Independent analysis
- The verdict script is `experiments/E9_scored_g4/criteria.py` (`a1c2a7e`; `tests/test_g4_criteria.py`). `FACT`: it
  imports nothing from the executor (`seq_tour`, `handoff`, `signals`, `two_arm`), holds its own copy of every limit
  (a test checks each copy against the executor's or `analyze_faults.py`'s value, or lists it as documented-only),
  recomputes each criterion from raw record values (never the stored `ok_*` flags), and recomputes the expected final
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
- After the scored run, the pre-listed trials 33000 (c1) and 33001 (straddle) (§3.4, P-187 #12 a) are re-run with
  `experiments/E9_scored_g4/selfcheck.py rerun RESULTS_DIR EXP/TID --scratch DIR --as-runner-worker` (`19579f0`;
  `tests/test_g4_selfcheck.py`) at the frozen commit, each in one fresh spawned worker through `run.run_job`, into a
  separate scratch folder, with `run.py`'s own file writer. The trace and every signal array must be bitwise equal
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
  on branch `g4-review1-verdict` (`2bbb0b5`), on `main` since `6b520cf` (`FACT`: `selfcheck.py` and `verdict.py` name
  `selfcheck_runs` / `SELFCHECK_RUNS`; behaviour not re-read in detail): every attempt goes to the fixed folder `RESULTS_DIR/../selfcheck_runs`
  with an append-only, hash-chained `SELFCHECK_RUNS.txt`; a second attempt for a key that has a result is refused; the
  verdict reads every attempt there; a non-identical result or an unreconciled folder is INVALID and clears the
  input, so that INVALID can be final; `--selfcheck` files become a cross-check only.
- Every tour lost in flight (§7.3, rule 4) is re-run the same way, before 33000 and 33001;
  `tools/check_lost_tour_reruns.py` checks that none is missing before the first verdict after the stop.
- **Seed guard (P-187 N-R3-3 a):** scored seeds are in no development range, so `seq_tour` admits them only inside a
  runner worker. `--as-runner-worker` sets the worker marker `RUNNER_ENV` to the scratch path for that one worker and
  passes only that trial's seed. **Disclosed:** `seq_tour.py:74`'s comment says only `run.py` sets the marker; the
  guard checks only that it is set; the comment is left unchanged because `seq_tour.py` is a controller path.
- Before the freeze: physics identity of the merged code against committed development records with
  `selfcheck.py compare --mode prefix` (cmp_prefix.py's rules, verified equal on 9 cases; runner and command-line file
  names are both accepted), as the step-4 regression (29899 vs turn_dev4, 28129 vs 3c), and one real re-run of a D10
  pilot record at the freeze commit (`G4_SELFCHECK_REAL_SIM=1`, §7.8; P-187 N-R3-4 a; whether a record of the pilot of
  record replaces it is open, §9.2, Appendix Z item 24). `FACT`: the same 29899 c1 prefix was bit-identical after
  F1/F2/P1/P2/P4 (`04365de`, P-194) and after C2c (`3d5f039`, D46).

### 7.7 No hidden reset (evidence)
- edit audit and model audit per record (§5.1); magnet step counting (§5.1). **Disclosed (waived,
  ⟦FILL: DECISION_LOG row⟧; review 1 NB2 item 8):** no test checks that the scored worker's `arm.sim` is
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
installed, one pytest process each for the four groups below (the separate G3 process is a clarification of P-187 #16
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
`G4_SELFCHECK_RESULTS`/`G4_SELFCHECK_KEY` naming a D10 pilot record (or a record of the pilot of record; which one is
open, §9.2, Appendix Z item 24), so that the real re-run test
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
(review 1 NM3). Each process must report 0 failed, 0 errors, 0 skipped; outputs are kept in the
freeze log.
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
  replays) and the P2/P4 rows are new (P-195); all are tested dynamically only on development seeds (P-194
  regression, D46) before the pilot of record (§0.17). The pre-freeze pilot of record had
  ⟦PILOT:online_fires — number of online-rule fires (A2/I1 retries, R2, `jam_stop`, A7d drop, SAFE_STOP) over its
  clean tours; from D36 report section g⟧. C2c re-checks and the D42 rules in the same pilot (no D36 field gives
  them): ⟦FILL: c2c_d42_fires — over the pilot of record's records, read-only (`json.load` of each record): the number
  of A7d releases, how many re-checked (windows > 1) with each one's outcome (ok after n windows, drop, fail-safe drop)
  and time from separation to decision, split E_z / other; P2 start-guard shifts and stops; P4 carry-rule fires; "A
  empty" stops; carry audits in `missed_detections`; written by hand with the record ids⟧.
- `criteria.py`'s copies of the I1 witness 0.3 N, `JAM_FT_N` and `JAM_STALL_HOLD_S` are documented only: no record
  field carries them. `R2_N` is checked only as the recorded rule setting (`online_rules["R2"]`), not per firing
  (`FACT`: `criteria.py:118-124`, `:437-441` at `e3fa63b`).
- **Rule (`PROPOSAL`):** nothing in this table, in the controller settings of §2 or in the criteria of §5 is changed
  after the freeze. A false alarm or miss in the scored run is a result. Changes found necessary in the D10 pilot
  need the user's approval and a new revision before the freeze (§0 item 12); after P-193 these are the carry fixes
  P1/P2/P4 (P-195), the memory fixes F1/F2 (P-194) and the A7d change C2c (P-198), all approved, merged and run by the
  new pre-freeze pilot (P-193 (c), P-196). Round 2 being the last allowed round (P-193 (e)), any further change
  after the pilot of record has no pre-freeze pilot to test it under the decisions in force. **Decided (P-199 (2)):**
  after a passing round 2 only scoring, report and documentation changes may follow without a new pilot; any change
  under the frozen controller paths (this table's online rules, the controller settings of §2, the compiler) voids
  the round-2 pilot as the pilot of record; after a failing round 2 the next step is the user's scope decision.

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
2. **D2 — Sample size.** Options A/B/C of §6. **Recommended and decided: B (20 clean tours, 10 per hold).**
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
9. **D9 — Holds.** **Decided: both holds, balanced.**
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
- D-3 a (P-188): fault-kind smoke tours through `run.py smoke` at the code to be frozen, seeds 28135 TF1, 28137 TF2,
  28139 TF3, 28141 TF4, 28143 TF5, plans recompiled with the final allowed set, then `verdict.py --mode smoke`; after
  the D10 pilot, before the freeze, outside the P-187 #18 cap (§0.15, §2, §10 item 11, §12 item 14).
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
  handoff before the fault op is pose-judged, as in a clean tour; the faulted op and later ops are not (§5.3;
  Appendix Z item 18).

**Answers recorded in P-192 (review 1 NR1, NR2; approved before any pilot result was seen, see P-192's timing note
and §0.12) and P-193
(2026-12-12, after the D10 results and the D40 RCA):**
- P-192 NR1 a: a scored run that stops after one or more scored records have failed is NOT PASSED, final once every
  other pending input is resolved; missing records are reported (`criteria.FAILED_WHILE_INCOMPLETE_RULE =
  "not_passed"`; §5.6). Folded into §5.6 on 2026-12-18 (Appendix Y U-18).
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
- P-199 (3): the P-188 D-3 fault smoke tours run after the round-2 pilot, on the code to be frozen (§0.15, §10 item
  11).

### 9.2 Open items (each needs the user's decision before the freeze)
- No decision item of revisions 2a-3 is open after P-188 to P-199. NR1 (review 1) is decided by P-192 NR1 a.
- **Decided since the evening update** (removed from this list): the A7d change (C2c, P-198; it replaced the V1-V3
  variants of D40, which detected drops only at about 0.5-0.9 s), the pilot of record's seed range and size
  (28151-28160 with the E_z top-up, P-196; the seeds lie inside `SEEDS_OK`, so §11 item 31 needs no change), and
  (P-199) what follows a failed or passing round 2, which tours give the `PILOT` values (D-8) and the D-3 order.
- **Still open (not decided; no marker, so the fill helper's checks are unaffected).** Each has a decision brief with
  options and a recommendation in `docs/G4_FREEZE_OPEN_ITEMS_2026-12-18.md` (items O-1..O-8) or
  `experiments/E9_scored_g4/DISCREPANCY_RESOLUTION_2026-12-18.md`:
  - **The A7d watch and C2c** (DISCREPANCIES D-3; O-1): whether the P-184 (3) watch keeps its V0 rule (as coded) or
    takes the C2c re-check. `FACT` (read-only scan of the committed records): the watch armed in no clean tour record
    (D10: 33 A7d releases, 0 watch entries; D46: 7, 0), only in the two TF5 28143 reruns (P-184). A change would be
    a controller change and would void the round-2 pilot (P-199 (2)).
  - **The release-end fail-safe** (DISCREPANCIES D-1; O-2): code behaviour not named in P-198; confirm, or record in
    a DECISION_LOG row. (The scored `A7d_c2c` requirement, D-2 / O-3, is decided: §5.1.)
  - **Compute and wall-time cap** (O-5): whether the pilot of record, the D41 replays, the D46 checks, the P-194
    regression and the D45 injection tests count against the P-187 #18 a cap, and how the scored run's wall time is
    accounted (§6).
  - **Which pilot record the freeze's real-simulation selfcheck uses** (O-6; P-187 N-R3-4 a names "a D10 pilot
    record"; Appendix Z item 24).
  - **Whether the pilot of record re-derives the scored `min_free_mem_gb`** (O-7) by the P-186 (2) rule from its own
    peak RSS, or 2.0 GB (P-193) stands (§7.3; `INFERENCE`: after P-194 its peak RSS is expected to be lower, so
    re-deriving would give 2.0 GB again unless a tour peaks above 1.333 GB).
  - **D-3 fault smoke details** (O-8; `fault_smoke_d3/README.md` "Open questions"): hold (c1 as P-188 names, against
    the scored parity rule), when to compile, a replacement rule for a failed compile or no eligible fault op, whether
    the tours carry the R3-59 real-worker audit hook, trial order and label, and whether D-3 runs if round 2 fails.
  - **D45 stage 0** (P-198): approval of machine time and the `inject.py` wrapper; what a D45 result changes if C2c
    misses or delays injected E_z drops (P-198 records no consequence; under P-199 (2) any change to §8 after the
    pilot of record voids it).
  - **Scope of P-199 (2) for non-controller code** (O-9): whether runner, integrity, selfcheck and freeze-tool
    changes (neither controller paths nor plainly "scoring/report") may follow a passing round 2 under the
    controller zero-diff and a bitwise regression, as P-187 N-R3-6 a suggests.
- **Pilot-derived values** (not decisions): the D8 outcome (§5.3) from the pilot of record's D36 report. A
  NOT_CHECKABLE or FAIL goes back as P-186 (4) says (stated for D10; `INFERENCE` for the pilot of record); an
  `INCOMPLETE` pilot goes back to the user under P-188 O-2. The scored `min_free_mem_gb` is set (2.0 GB, P-193).
- **Results, not decisions:** the D-3 smoke tours (§0.15); the freeze-time plan provenance recompile (§3.3 (2));
  the D45 stage 0 injection tests, if approved (§0.17 (d), a `FILL` marker); and, if it runs before the freeze,
  D32's four-arm replay (§12 item 10, a `RESULT` marker).
- Not needed by G4: brief #19 (RL's home, tier 3; §12 item 11).

## 10. To be finished before a freeze (status ⟦FILL: date of application⟧)
1. Step-4 fault development and pilot. **Done** (`3e973f6`, `1a78321`; P-184 `68d6b97`). Fault block sizes decided
   (P-187 #11 a).
2. D1-D11. **Done** (P-183 `5a62bf9`; edge-5 note `8f16997`). Brief #1-#18, N-R3-1..9, G-3: **done** (P-186,
   P-187). D-1..D-6, R3-79, G-1, G-4, MEM rule, X-1..X-3, T-split, F-order, O-2: **done** (P-188 `3c22213`);
   `min_free_disk_gb`: **done** (P-189 `2b2991b`). NR1, NR2: **done** (P-192). D10 outcome, MEM value, seeds, carry
   fixes, zero-diff base, round limit: **done** (P-193 `0d94393`). F1/F2: **done** (P-194). Carry-fix settings and
   labels: **done** (P-195, `47b25e3`). Pilot of record design: **done** (P-196, `f263c1d`). D42 fields in scored
   records, category OTHER: **done** (P-197, `0c4a053`). A7d change C2c: **done** (P-198, `27a0e8a`). Round-2 counting
   rule, failure path, D-3 order: **done** (P-199, `63212ad`). **Open:** the items of §9.2 (watch rule; release-end
   fail-safe and scored `A7d_c2c`; scored continuity gate; cap; selfcheck record; MEM re-derivation; D-3 details; D45
   approval and consequence) and the pilot-derived values of §9.2.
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
   **Moved to the freeze step** (review 1 NB1, NB2 item 7; ⟦FILL: DECISION_LOG row⟧): plan checks of clearances and
   excluded edges, `check_plans.py` G3 and G6 (§3.3 (2)). **Waived** (NB2 item 8): the `AuditedSim` test, disclosed
   in §7.7. **Open:** the
   final frozen-path list at the freeze review; tests per §7.8 (D-5 a); review of everything merged since PF
   `27a0f2d`.
   **Done on branch `g4-freeze-prep` (`c5edce0`, not merged; scoring/report code and docstrings only, allowed under
   P-199 (2)):** the stale `PROPOSAL` docstrings of `scored_list.py` R10 and `plan_provenance.py` (D-6);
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
   - **Pilot of record (P-196):** seed list and trial list committed before it runs (§3.4); plans compiled with the
     final allowed set, the G-1 c gate and P1, gated by `pilot_r2/check_plans.py`; launcher `pilot_r2/run_pilot.sh`
     and results folder `pilot_r2/run/` (D10's `pilot_d10/` is not reused); `fill_rev3_pilot.py` refuses outputs inside
     `pilot_d10/` only (`PILOT_DIR`), so the same guard for `pilot_r2/` is a small pending change (§11 item 35); D36
     `report.py`, `tools/post_pilot_check.py` and the fill helper default to `pilot_d10` and are given `pilot_r2`
     explicitly (`pilot_r2/README.md`). **Done:** compile, plan gate, trial list and commit (`420fdef`); launch
     (`FACT`: head `2276c24`, 2026-12-18T20:33:15Z, `pilot_r2/logs/HEAD_at_launch.txt`). **Open:** close, D36 report.
4. Scored plans compiled and hashed. **Partly:** draws 533000-533999 plan 1000/1000, planner only (`a01ce92`); with
   rank 8 excluded they still plan 1000/1000, planner only (D35 §4 (a)). **Open:** compile the 30 draws (533000-533019
   and 533500-533509, plus replacements) with the final allowed set (§3.1, the G-1 c gate) and compiler (§2, atol
   1e-6, G-4 a, P1 continuity 0.2 rad, P-195), about 2.3 h on 3 workers (FRP 10.4; `INFERENCE`: gated P1 compiles
   take 16-20 min and about 0.66 GB per plan per process, D39/D42, so about 3-3.5 h); D6 5 % check (continuity
   failures count as `compile_failure`, §3.3 (2)); D7 fault ops;
   `scored_trials.json` with the re-run keys and R10's compile provenance and skip evidence; it must pass §3.4's rules
   and §3.3 (2)'s plan checks; the freeze-time recompile of every scored and skipped draw (`plan_provenance.py`,
   §3.3 (2); `INFERENCE`: about 32 compiles at about 15-20 min and 0.6 GB each (D39 and the one-draw check), about
   3.5 h on 3 workers);
   §3.4 seed search repeated and recorded (with §11 item 8).
5. `indep_check.py` and the regression at the final code. **Done** at the P-184 code (`874558e`, `ec99c3d`) and at
   the merged P-185 code (`460cec1`). **Rule (P-187 #14 a, N-R3-6 a):** these results stand for the frozen code if
   `git diff --name-only <base> <freeze commit> -- <controller paths>` is empty, recorded in the freeze log; otherwise
   both are rerun at the freeze commit. Base and path set (decided, P-188 R3-79 a; **base moved by P-193 (d)**):
   base = ⟦FILL: commit of the pre-freeze pilot of record (its manifest's run code commit)⟧, no longer `e3fa63b` (the D10
   pilot commit), with `src/rubiknetic` meaning the entries listed in `FROZEN_PATHS` (`__init__.py`, `cube_physics`,
   `cube_logic`). P-196: "The pilot's launch commit becomes the zero-diff baseline" (`pilot_r2/README.md` step 6: the
   commit of `trials.json`, the plan check, the plans and the compile log, HEAD at launch, logged by the launcher).
   `FACT` (2026-12-18): the launcher logged head `2276c24`; the plans and trial list it runs were committed in
   `420fdef`, an ancestor. `git diff --name-only 2276c24 <this branch>` over the controller paths is empty (checked on
   `g4-freeze-prep`, `DISCREPANCY_RESOLUTION_2026-12-18.md` §3). The marker's "manifest's run code commit" and P-196's
   "launch commit" should be the same commit; the application step checks that `pilot_r2/run/results/MANIFEST.json`'s
   commit equals `2276c24` (or names the difference) before filling the marker.
   The `de6b231` → freeze diff over the same list is also recorded for P-187 #14 a. `FACT`: P2, P4, C2c and F1 change
   `seq_tour.py` and F2 changes D26 `handoff.py`, both controller paths, after `de6b231` (merged `6b520cf`), so that
   diff is not empty: by P-187 #14 a's "otherwise both are rerun", `indep_check.py` and the bitwise regression are
   rerun at the freeze commit (about +2 h; the 29899 c1 regression was already bit-identical after these changes,
   `04365de`, `3d5f039`, but `indep_check.py` has not been rerun on them); the pilot-of-record → freeze diff must
   still be empty (N-R3-6 a).
   `FACT` (addendum; open-decisions brief §2.7): `git diff --name-only de6b231 e3fa63b` over the controller paths with
   all of `src/rubiknetic` lists only `src/rubiknetic/cube_solve/{__init__,facelets,solver}.py` (`a49d119`, additive,
   off the scored path, P-187 G-3); over the three `FROZEN_PATHS` entries it lists nothing. Controller paths (brief
   #14): `seq_tour.py`, D26 `handoff.py`, `signals.py`, `tour.py`, `two_arm.py`, `layout.py`, `fresh_run.py` and its
   imports (G3_env diagnostics and squaring), `src/rubiknetic` (its `FROZEN_PATHS` entries, as above). Every diff of
   a controller path since `de6b231` is listed (from `e3fa63b`: P2/P4/C2c/F1 in `seq_tour.py`, F2 in `handoff.py`). The selfcheck runs at the freeze commit in any case (§7.8).
6. Peak memory per tour and threshold. **Done** (P-193): from the D10 records (`peak_rss_mb`) by the rule of §7.3,
   read mechanically from the D36 report (P-188 MEM a): P = 1.111 GB (1138 MB), scored `min_free_mem_gb` = **2.0 GB**,
   six-move tours only (§7.3 caveat). **Open:** whether the pilot of record re-derives it (§9.2).
   `min_free_disk_gb` = 5.0 (P-189; §7.3).
7. D10 pilot and report. **Done, negative** (P-193 (a)): trial list (`734e6ad`), plans (`a01ce92`), launcher
   (`e3f58f0`); the run (restarted at `e3fa63b`, 2026-12-12T04:50:25Z, after a first start at `4c8a818` that wrote no
   record): COMPLETE, 2 of 6 tours passed; kill and resume worked; results and D36 report `e522e44`
   (`d10_pilot_final.md`); RCA D40 (§0.16). Its smoke verdict at `e3fa63b` stands as recorded (P-193 (a)).
   **7b. Pre-freeze pilot of record (round 2 of at most 2, the last; P-193 (e), P-196).** **Decided:** design
   (P-196; §3.4); code merged (item 3); compile, plan gate, trial list and commit (`420fdef`, §3.4); launched
   2026-12-18T20:33:15Z at `2276c24`. **Open:** the run:
   ⟦PILOT:kill_resume — run state (COMPLETE / INCOMPLETE), starts and the kill-and-resume audit (if the launcher
   again stops start 1 after the first linked record: the automatic resume moved the orphan, reconciled the ledger and
   did not re-run or skip the interrupted trial wrongly); from D36 report sections b and status⟧; results committed in ⟦FILL: commit of the
   pilot results⟧. Closed only on `status.run_state` = `COMPLETE` (P-188 O-2; §0.2). **Open:**
   `verdict.py --mode smoke` on its records, re-judged at the freeze commit (N-R3-6 a); the D36 report; the D8 gate
   (§5.3); carry values (N-R3-2 A, §5.3); D31 ledger update (N-R3-9 a, §12 item 11); D32's four-arm replay when machine
   time allows, not blocking the freeze (N-R3-7 a); the C2c/D42 fire counts (§8 `FILL`). If round 2 fails, it is
   reported like D10 (P-193 (e)); no third round follows automatically: RCA, then the user's scope decision (P-199
   (2)).
   **7c. D45 stage 0 injection tests (deferred by P-198):** after the round-2 pilot and before the freeze; needs a
   separate approval of machine time and the `inject.py` wrapper; result in §0.17 (d) (`FILL`). `INFERENCE` (D45
   `DESIGN.md`): about 130 trials, about 42 h on a quiet host, development seeds only.
8. Reviews (one reviewer per round, as G2) until "ACCEPTABLE AS IS"; approval in DECISION_LOG; freeze commit
   (`FROZEN = True`). **Open.**
9. P-184 TF5 changes verified. **Done:** reruns (`49c989a`, `0e77962`), regression (`874558e`), `indep_check.py`
   (`ec99c3d`), S5 label (`90abc34`); S1 and `tf5_latency` for branch (ii) (P-187 #10 a; `b304ab6`, PF, synthetic
   tests only: no recorded tour has stopped by branch (ii)).
10. TF5 latency from last contact. **Done** (P-185 (2), `ff6148d`).
11. **Fault smoke tours (authorised, P-188 D-3 a; §0.15).** After the round-2 pilot of record (P-199 (3)) and before
    the freeze, one record of each fault kind runs through `run.py smoke` at the code to be frozen, on the c1 seeds of
    the fault pilot: 28135 TF1, 28137 TF2, 28139 TF3, 28141 TF4, 28143 TF5 (inside `SEEDS_OK`, `seq_tour.py:90`; no
    new seed), with plans recompiled with the final allowed set and the P1 compiler (§3.1, after G-1 c; the edge-6
    plans of the fault pilot are not reused), and `verdict.py --mode smoke` judges them. The TF1 record is the first
    TF1 record with `phase_end_core_pose`, so the N-R3-1 b pose rule meets a real record. `INFERENCE` (open-decisions
    brief §2.3; `fault_smoke_d3/README.md`): compile about 0.4-0.6 h; TF1 about 1.9-3.0 h; TF2-TF5 about 0.5-1 h each;
    about 4-8 h serial, outside the P-187 #18 cap. `FACT`: the D10 and round-2 trial lists hold clean tours only, so
    these are the runner's first fault runs. `FACT` (`f34b3b7`): compile script, trial builder (fault op derived from
    each compiled plan by `scored_list.first_eligible_fault_op`) and launcher are committed, not run; the launcher
    refuses until `pilot_r2/logs/PILOT_DONE` exists and while a frozen path differs from the round-2 launch commit.
    **Open:** the run itself, and the details listed in §9.2 (O-8); result ⟦FILL: D-3 smoke result (records,
    `verdict.py --mode smoke` outcome per fault, commit)⟧. Their seeds were simulated before and stay development data.
    **Corrections (2026-12-18, later; `fault_smoke_d3/README.md` items 3 and 5, `FACT`):** (1) the earlier text said
    "the same run carries §2's audit-hook worker"; neither `run.py` nor `seq_tour.py` has a hook for it
    (`sys.addaudithook` appears only in `tests/test_g4_opened_files.py`, with a fake executor), so the real-worker
    opened-files run needs new code and is open (O-8; a runner change, allowed under P-199 (2) only if it leaves the
    controller paths untouched). (2) The earlier text said 28143's D-3 tour exercises the watch / branch (ii) path
    because 28143 was the partial-load case; the D-3 plan for 28143 is a new draw (528143), not the fault pilot's plan,
    so a 28143-type partial load recurs only if its faulted `b_receive` is again an E_z release (`INFERENCE`;
    `make_trials.py` reports `fault_op_is_e_z_release`). `FACT` (D42 README): the P2 guard leaves continuous
    waypoints bit-identical (tested).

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
    coverage scan's roots were `run.py`, `criteria.py` and `integrity.py` only (§2). Still so at PF `27a0f2d` (review 1
    NB2 item 2; pending).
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
    record; the calibration basis is still small (C2c "rests on 3 FP + 5 drops", D43 commit `76927e6`), no E_z drop is
    recorded, and the injection tests (D45) are deferred to after the pilot (§0.17, §11 item 32).
29. (2026-12-12, D10; D40 `carry_s28149`) The compiler's static checks did not catch the 2π J3 wrap mismatch between
    `q_app` and `q_grasp` (`compile.py` unwinds both by the same 2π multiple; the next op chains from `q_grasp`), and
    R10's provenance recompile (§3.3 (2)) checks only that a plan is reproduced byte-identically, so it would reproduce
    such a plan. **Since P-195:** P1 makes a continuity violation a compile failure (merged `6b520cf`); the pilot of
    record's plans also pass `pilot_r2/check_plans.py`. Still: R10 and `plan_provenance.py` do not re-check continuity
    on the hashed scored plans (§3.3 (2); DISCREPANCIES D-9; open in §9.2).
30. (2026-12-12, D10) No carry-loss rule existed: the cube left A's grip in carry 3 of s28149 at about 280.18 s, and
    the tour stopped only at the next handoff, by "A2/I1 failed", about 24 s later (`d10_pilot_final.md`: safe stop
    t = 304.24 s); A2/I1 treated an empty closed gripper as holding (P-193). **Resolved in code (P-195, merged
    `6b520cf`):** P4 carry-loss rule and "A2/I1 failed (A empty)" (§8); offline it fires on s28149 at 280.0555 s (D42).
31. (2026-12-12) `seq_tour.py`'s seed guard admits only `SEEDS_OK` (29875-29899, 28100-28199) unless the runner
    passes scored seeds inside a worker (`seq_tour.py:72, :133, :1019-1025`); a smoke run passes none (D41 README). A
    fresh pilot range outside 28100-28199 (§3.4) therefore needs either a `SEEDS_OK` change (a controller path, so it
    must land before the pilot of record's commit) or a runner change; neither is decided. **Resolved (P-196):** the
    pilot of record uses 28151-28162, inside `SEEDS_OK`; no guard change.
32. (2026-12-18; P-198, D43, D45) **Partial-load drops are not detected by A7d's window.** A 28143-type drop (E_z
    early release onto B's open lower fingertip) leaves B with part of the load, so the window mean stays above
    0.11 N (28143: +0.507 N, slope −7.1 N/s); V0 and C2c both read "ok". In the recorded TF5 case the P-184 watch /
    branch (ii) path stopped the tour (§4.1). No recorded E_z drop exists, so C2c's E_z detection is untested;
    D45 stage 0 (deferred, needs approval) is the planned test (§0.17 (d), §12 item 16).
33. (2026-12-18) The A7d watch (P-184 (3)) keeps the V0 window rule with no re-check (DISCREPANCIES D-3);
    `INFERENCE`: a reversed window during the watch (the D10 false-alarm signature) would stop the tour at once. The
    watch arms only when A separates before B's A2/I1 check has passed; how often that happened in clean recorded
    handoffs was not checked for this text. Open (§9.2).
34. (2026-12-18) Code comments stale after P-192/P-193 (`scored_list.py` R10 and `plan_provenance.py` "PROPOSAL until
    recorded"; `SKELETON_CONFIG["min_free_mem_gb"]` "from the D10 pilot ... set at the freeze"; DISCREPANCIES D-6, D-7);
    `pilot_r2/README.md` still says "not authorised to run yet" (D-11). Documentation only. **Resolved 2026-12-18
    (later):** docstrings and the skeleton value in `c5edce0`; the README header points to its 2026-12-18 status
    section (branch `g4-freeze-prep`).
35. (2026-12-18) `fill_rev3_pilot.py` refuses outputs inside `pilot_d10/` only (`PILOT_DIR`); D36 `report.py`, the
    helper and `tools/post_pilot_check.py` default to `pilot_d10`, and D36 text still names D10 in fixed strings
    (rank-8 highlight, "6 records"; `pilot_r2/README.md` "Close"). The round-2 values must be read from the `pilot_r2`
    report with those strings read as disclosure, not as round-2 numbers.
36. (2026-12-18) No scored-mode plan check of clearances and allowed edges (§3.3 (2)) and no `AuditedSim` test (§7.7)
    was found on `main` `aea37cc` (grep); both remain open review-1 items (§10 item 3).

## 12. Limitations (to be stated with any G4 result)
1. Simulation only; every `ASSUMPTION` of §0.6 applies.
2. Arm A always holds and arm B always turns (D28 README); the role swap shown is the holder swap (P-168 D-6). Turner /
   stabiliser swap not demonstrated.
3. Coax grasps and six-move sequences only; uniform over `random_scramble` restricted to the eligible set (§3.1), not
   solves (G6). Edges 5 and 6 excluded (P-183 D1, P-184 (1)), their causes not fixed. Rank 8 excluded by the 10 mm
   carry stand gate, decided before any D10 record on static evidence only (P-188 G-1 c; §0.14, §3.1); it costs about
   2.7 handoffs and 0.21 modelled h per draw (D35 §4 (a)).
4. The planner's checks are static; dynamics are tested only by execution.
5. No camera state; recovery after an UNKNOWN state is out of scope (G5). No replanning after a failure.
6. Faults are injected early in the tour (first eligible operation, D7), n = 2 per fault (P-187 #11 a); detection on
   n instances is not a detection rate.
7. Controllers and monitor thresholds were set on development and pilot seeds; margins (A5-tau on straddle at
   0.103-0.104 N·m against 0.1 log-only; TF5 +0.04 s against +0.2 s in 28143) are stated, not guaranteed. The
   thinnest judged margins on allowed edges: core rotation 1.389° against 2.0° (28128 t10, D31); handoff translation
   0.315 mm against 1 mm (FRP §0). The A7d C2c rule and the P2/P4 thresholds were chosen after seeing the D10
   records (§0.17); their offline margins (C2c clean decisions within 0.30 s; P4 0.588/0.618 mm on aperture, 0.554 N
   against 5 N, 3.255 mm against 10 mm on 100 held carries; "A empty" 55.107 mm against 45 mm) are stated, not
   guaranteed.
8. TF5's latency reference (last contact) was chosen after seeing the TF5 records (§0.8); the first-unsupported
   latency is reported beside it. The exception for a cube that still touches a finger at the end of the recording was
   made after D45 (P-294, P-295); without it one of five one-layer and three of
   five two-layer drops there would have failed.
9. The run shares the machine with another project's jobs (P-185 (3)); wall time and real-time factor are affected.
10. During every carry the cube slides about 1-2 mm in arm A's grip (0.77-1.83 mm per carry; 2.71 mm over two
    consecutive carries in one holding segment), along A's approach axis and in the pad plane, in this simulation's
    contact model. It is reported, not judged (§5.3), and it is removed when A releases at the next handoff. Its driver
    is not identified: not gravity on compliant pads (net motion against gravity in 67/68 carries, D32). D32's four-arm
    replay is authorised after the pilot, not blocking the freeze (P-187 N-R3-7 a): ⟦RESULT: N-R3-7 four-arm replay —
    "the four-arm replay found <…>" (with its results commit) if it ran before the freeze, else "the four-arm replay
    had not run at the freeze"; Rev3 R3-42⟧. `INFERENCE`: a real gripper may behave differently.
11. RL is not part of this gate (P-168 R-3). The R-3 ledger (D31, `04a9baf`) finds no skill that qualifies for RL
    under the best classical controller (e.g. handoffs 0/284 pooled unscored, Wilson [0, 1.3 %]; G2 turns 0/360).
    It is updated with the D10 pilot, the pre-freeze pilot of record and this run as separate, labelled sources
    (reported only; P-187 N-R3-9 a); the D10 rows are in `d10_pilot_final_d31_ledger.json` (`e522e44`; D10's
    failures included: `INFERENCE`, the pooled "0/284 handoffs" no longer holds once D10 is added); the pilot of
    record's rows: ⟦PILOT:d31_rows — D31 ledger rows of the pilot of record's source (handoffs, turns, sequences);
    from D36 report section f⟧.
    Where RL goes for v1 is open (brief #19, tier 3; not needed by G4).
12. Phase-4 tasks 1 (solver integration) and 7 (naive vs manipulation-aware planning comparison) are outside the G4
    gate and moved to G6 (P-187 #17 a; G6 draft §8.1 options A vs B; brief #37, #38). Replanning after a failure is
    not part of G4: the VALIDATION_PLAN item "bounded retry/replan/stop" is met by retry (TF1) and stop (TF2-TF5) (§1).
13. The records keep no full simulator state (P-186 (6)); later camera re-rendering (G5) depends on deterministic
    re-simulation, shown so far by bitwise regressions on development prefixes (`874558e`, `460cec1`).
14. The per-tour low-memory wait (§7.3) was coded after the D10 pilot (P-186 (3)); brief #3 a had asked for it before
    the pilot. It is tested with fake executors (`5d0b43c`, `7060f9e`) and, if it waits, in the pilot of record (the
    merged runner, P-196) and the pre-freeze fault smoke run (P-188 D-3 a, §10 item 11) (addendum R3-75).
15. **Two pre-freeze pilot rounds** (P-193, P-196): the first (D10) failed, 2 of 6 tours (three A7d false alarms, one
    cube loss from a compiler wrap defect; §0.16); after seeing it the compiler (P1), the carry execution (P2, P4),
    the A7d decision (C2c) and the tour memory use (F1/F2) were changed (P-194, P-195, P-198), and the pilot of record
    (round 2, the last allowed) ran on fresh seeds 28151-28160 with an E_z top-up rule (§3.4). Both pilots are
    reported with any G4 result, with the number of rounds (2 of at most 2) and every change between them. The A7d
    change and the carry fixes were tested on one pilot of record of ⟦FILL: number of tours and handoffs of the pilot of record⟧ only.
16. **A7d detector limits** (P-198): partial-load drops of the 28143 type are missed by C2c's window, as by the earlier
    rule; a real drop whose first window is reversed or rising is delayed 0.15 s per re-check (up to the 0.6 s
    fail-safe), which can exceed TF5's 0.2 s; no E_z drop has been recorded, so detection in that geometry rests on
    the D45 injection tests if they run before the freeze (§0.17 (d)), otherwise on no test. C2c's calibration rests
    on 3 false positives and 5 detected drops (D43). The P-184 (3) watch (A separated before B's check) keeps the earlier
    rule, a drop on any 0.15 s window mean below 0.11 N with no re-check (`seq_tour.py:367-376`; P-198 does not change it;
    open, §9.2 O-1); `FACT` (committed records, read-only scan 2026-12-18): it armed in no clean record (D10: 33 A7d
    releases, D46: 7) and only in the two TF5 28143 reruns of P-184.
17. **Fault paths at the frozen code** (P-188 D-3 a; O-8 (2) a, ⟦FILL: DECISION_LOG row⟧; P-210 (3), P-211 (a)): the
    pre-freeze D-3 fault smoke ran one tour per fault, on B's c1 hold, at the code to be frozen before the scored
    run; every scored fault tour also uses c1 (c1 one-layer receives only, narrowed after PR2).
18. **The cube states are stored readings** (⟦FILL: stored-state row⟧; decided under P-214 after the G6 closure
    review, `experiments/D49_g6_offline/REVIEW_DRAFT_v3_CLOSURE.md` §2 (d)): the cube states in the records (at the
    start, after each turn, at the end) are labels read by the simulator's oracle, which the controller does not use.
    The poses behind them are not saved, so the states can be checked against the moves but not recomputed; for that
    the tour has to be run again (§7.6).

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
order, Appendix Z item 9); at PF `27a0f2d` (`b304ab6`) it takes the first failing criterion id
(`first_failing_criterion`) and maps it by the first row whose regex fully matches it, which is the decided rule. The
rows of this table are `criteria.FAILURE_REASON_TABLE` (`b304ab6`). Within a section the code took the first id in the
record's failure list until `criteria.CRITERION_ORDER` (the §5.x text order, as `tools/verify_g4.py`) made it follow
the order stated here (`docs/G4_REASON_MAPPING_PROPOSAL.md` part B); a failure list holding an id not named in §5.x
(another gate's addition) keeps the list order within its sections.

## Appendix Y. Change map (application aid; delete when applying)
Status: **APPLIED** (text in place, no `OPEN` or `PILOT` marker; it may carry a `FILL` or `RESULT` marker),
**APPLIED-WITH-PLACEHOLDER** (text in place with at least one `OPEN` or `PILOT` marker), **NOT APPLIED** (reason
given). Variant choices follow P-186 to P-191 (updated 2026-12-12 for P-188 and P-189, and later for review 1, P-190
and P-191); "PF" = `g4-prereview-fixes` (`8cf86da` in the notes written before review 1; `27a0f2d` since), "LW" =
`g4-lowmem-wait` `7060f9e`.

| Change | Landed in | Status | Note |
|---|---|---|---|
| R3-01 | Status block, first bullet | APPLIED | P-186/P-187 named (R3-50); P-188/P-189 added; FILL date; "(latest)" moved off revision 2a |
| R3-02 | Change note, revision 3 | APPLIED-WITH-PLACEHOLDER | rewritten to cover the addendum and P-188/P-189; PILOT `run_summary` (D36 a, b); FILL results commit |
| R3-03 | §0.5 | APPLIED | |
| R3-04 | §0.2 | APPLIED-WITH-PLACEHOLDER | "[#1 b: 4]" deleted, P-186 (1) cited (R3-50); PILOT `run_summary`, `starts` (D36 a, b); FILL results commit; O-2 close rule (P-188) |
| R3-05 | §0.10 | APPLIED | |
| R3-06 | §0.11 | APPLIED | N-R3-2 A text (P-187); B and C brackets deleted; "B rejected" added from P-187 |
| R3-07 | §0.12 | APPLIED | FILL `post_pilot_changes` with its rule and source (was PILOT; review 1 NR5); P-188 to P-191 stated as recorded before any pilot record; FILL list of post-pilot choices |
| R3-08 | §1 table rows 5 and pass line | APPLIED | n = 2 (P-187 #11 a) |
| R3-09 | §2 bullet 1 | APPLIED | |
| R3-10 | §2 frozen-path bullet | APPLIED | code still pending (not in `FROZEN_PATHS` on PF) |
| R3-11 | §3.3 (3); §4 placement bullet | APPLIED | P-187 #13 a; its D6 category is X-1 a (P-188) in §3.3 (6) |
| R3-12 | §3.3 (6) | APPLIED | N-R3-8 a; entry format from P-187 (PF); X-1 a (P-188) |
| R3-13 | §3.4 sub-blocks; §3.2; §4 table seeds; G4-8 row | APPLIED | P-187 #12 a; per-block ranges derived from the registered order |
| R3-14 | §4 fault block sizes | APPLIED | P-187 #11 a; basis text kept |
| R3-15 | §4.1 bullets; §5.5 S1 and TF5 latency | APPLIED | #10 a; Rev3's `criteria.py:959-971` line citation dropped (not re-verified) |
| R3-16 | §5.1 `FACT` bullet | APPLIED | |
| R3-17 | §5.2 after the table | APPLIED | |
| R3-18 | §5.2 last bullet | APPLIED | #9 a; constant set in `b304ab6` (PF) |
| R3-19 | §5.3 D8 bullet | APPLIED-WITH-PLACEHOLDER | P-186 (4) (R3-50); "[#4 b]" deleted; PILOT `d8` (D36 a); merged with R3-77; scope extended to TF2-TF5 pre-fault handoffs by D-2 a (Z item 18) |
| R3-20 | §5.3 TF1 bullet; §5.5 S6 | APPLIED | variant b (P-187 N-R3-1 b); PF implements it (`b304ab6`) |
| R3-21 | §5.3 carry bullet | APPLIED-WITH-PLACEHOLDER | N-R3-2 A; B/C brackets deleted; PILOT `carry` (D36 e, per addendum §4 B) |
| R3-22 | §5.4 reported list | APPLIED | |
| R3-23 | §5.4 last bullet | APPLIED | |
| R3-24 | §5.6 stored-pass bullet | APPLIED | #7 a; mechanism `8cf86da`, value `b304ab6` |
| R3-25 | §5.6 RERUN_REQUIRED / PROVISIONAL | APPLIED | extended by R3-52 |
| R3-26 | §6 basis bullets | APPLIED-WITH-PLACEHOLDER | #18 a; PILOT `wall` (D36 c); totals for G-1 c (P-188), D35 §4 (a) |
| R3-27 | §7.1 executor interface | APPLIED | |
| R3-28 | §7.1 record schema | APPLIED | last sentence unconditional, P-186 (6) (R3-50) |
| R3-29 | §7.1 failure reason; Appendix A | APPLIED | #8 a; FRP Q2 table registered as Appendix A; order F-order a (P-188) |
| R3-30 | §7.3 shared machine | APPLIED | applied as replaced by R3-47 (first bullet) and R3-48 (second bullet); PILOT `mem_rule` filled with 2.0 GB (P-193, 2026-12-12 evening) |
| R3-31 | §7.3 launch procedure | APPLIED-WITH-PLACEHOLDER | P-186 (5) (R3-50); PILOT `frozen_checks` (D36 b); porcelain per start not recorded by the pilot runner (`FACT`) |
| R3-32 | §7.3 first bullet | APPLIED | #15 a; "[#15 b]" deleted |
| R3-33 | §7.4 | APPLIED | item 2 carry traces (N-R3-2 A); item 3 counts (N-R3-8 a); item 4 points to §7.6 (R3-60) |
| R3-34 | §7.6 bullets 1-3 | APPLIED | N-R3-3 a, #12 a, N-R3-4 a; "passed to --selfcheck" sentence replaced by R3-60 |
| R3-35 | §7.7 `indep_check` bullet | APPLIED | #14 a |
| R3-36 | §7.8 | APPLIED | (3)/(4) as corrected by R3-51; D-5 a and T-split (P-188) |
| R3-37 | §8 `FACT` bullet | APPLIED-WITH-PLACEHOLDER | PILOT `online_fires` (D36 g) |
| R3-38 | §9.1, §9.2 | APPLIED | answered items moved to §9.1; §9.2 = open items only (R3-50) |
| R3-39 | §10 | APPLIED-WITH-PLACEHOLDER | R3-50 edits to items 3 and 7; PILOT `kill_resume` in item 7b (`mem_rule` in item 6 filled, P-193); R3-79 a in item 5 (P-188; base moved by P-193 (d), P-196; FILL base commit); FILL results commit; merge commit filled (`6b520cf`, 2026-12-18) |
| R3-40 | §11 items 5, 6, 15, 17 | APPLIED | |
| R3-41 | §11 items 19-27 | APPLIED | dated 2026-12-10 (Rev3's date); resolutions noted where P-187 settles them |
| R3-42 | §12 item 10 | APPLIED | N-R3-7 a; RESULT "N-R3-7 four-arm replay" (a result, not a decision; was OPEN, review 1 NR5) |
| R3-43 | §12 item 11 | APPLIED-WITH-PLACEHOLDER | N-R3-9 a; PILOT `d31_rows` (D36 f, per addendum §4 B) |
| R3-44 | §12 item 12; §11 item 10 | APPLIED | #17 a |
| R3-45 | §12 item 7 | APPLIED | |
| R3-46 | §12 item 13 | APPLIED | unconditional (R3-50, P-186 (6)) |
| R3-47 | §7.3 first shared-machine bullet | APPLIED | P-186 (2) wording; MEM a (P-188); PILOT `mem_rule` filled: 2.0 GB from D10 (P-193), with the six-move-only caveat |
| R3-48 | §7.3 second shared-machine bullet | APPLIED | LW text verbatim; merge commit filled (`6b520cf`, was FILL); "[#15 b only]" bracket deleted (#15 a) |
| R3-49 | §5.3 TF1 bullet; §9.1 | APPLIED | resolved by P-187 N-R3-1 b ("extends P-186 (4)"), i.e. option (b) with the amendment recorded |
| R3-50 | status, §0.2, §5.3, §7.1, §7.3, §9, §10, §12 | APPLIED | |
| R3-51 | §7.8 (3), (4) | APPLIED | #16 a + N-R3-4 a; D-5 a, T-split (P-188) |
| R3-52 | §5.6 PROVISIONAL bullet; §7.5 last bullet | APPLIED | text follows PF's mechanism (inputs `list_rules`, `plan_counts`, `selfcheck`; stored pass and reasons as `criteria.py` constants) (Z item 6) |
| R3-53 | §5.6 INVALID; §7.5 | APPLIED | PF `integrity.binding_problems`, `criteria.aggregate` |
| R3-54 | §0.3, §0.14, §3.1 (allowed set, means), §6 (three places), §12 item 3 | APPLIED-WITH-PLACEHOLDER | G-1 c (P-188); only the c variant kept, D35 figures; PILOT `rank8_stand` (D36 d) in §0.14, reported only |
| R3-55 | §3.4 "Registered list" | APPLIED | follows PF (verdict re-checks the rules; integrity compares config/skipped_draws) (Z item 7) |
| R3-56 | §5.5 S6 | APPLIED | D-1 a (P-188); TF1 stricter than a clean tour, disclosed |
| R3-57 | §5.3 TF2-TF5 bullet; §12 item 15 | APPLIED | D-2 a (P-188); §12 item 15 (variant b) deleted |
| R3-58 | §2 frozen-path bullet | APPLIED | G-1 c (P-188): stand check frozen; PF state stated as `FACT` |
| R3-59 | §2 coverage bullet | APPLIED | test text applied; real-worker run rides on the D-3 a smoke runs (P-188) |
| R3-60 | §7.6 bullet 1 | APPLIED | X-2 b (P-188): PROVISIONAL; PF behaviour stated |
| R3-61 | §10 item 11; §0.15 | APPLIED | D-3 a (P-188): seeds 28135/28137/28139/28141/28143; FILL result |
| R3-62 | §7.3 smoke dirty-tree bullet | APPLIED | D-4 a (P-188); code `415f163` (PF) |
| R3-63 | — | NOT APPLIED | applies only under #15 b; P-187 chose #15 a ("Under #15 a: nothing") |
| R3-64 | §7.3 thread-pin bullet | APPLIED | |
| R3-65 | §3.3 (2); §1 row 2 | APPLIED | edge list = §3.1, itself G-1-dependent |
| R3-66 | §7.7 first bullet | APPLIED | |
| R3-67 | §5.1 `FACT` bullet | APPLIED | FILL `field_presence` with its read-only procedure (was PILOT; not a D36 report field; review 1 NR5); code pending on `g4-review1-verdict` |
| R3-68 | §8 second bullet | APPLIED | |
| R3-69 | §7.3 STARTS bullet | APPLIED | |
| R3-70 | §0.13 | APPLIED | extended with P-187 and P-188/P-189 timing (`FACT`); X-3 (P-188) |
| R3-71 | §6 after the table | APPLIED | D-6 a (P-188) |
| R3-72 | §0.6 | APPLIED | |
| R3-73 | §7.7 third bullet | APPLIED | |
| R3-74 | §0.8; §7.3 `-O` bullet | APPLIED | |
| R3-75 | §12 item 14 | APPLIED | D-3 a (P-188) |
| R3-76 | §7.1 runner fields | APPLIED | code (scored-only requirement) not in PF `27a0f2d` (review 1 NB2 item 4; pending) |
| R3-77 | §5.3 D8 bullet | APPLIED-WITH-PLACEHOLDER | PILOT `d8`; 28129 bracket resolved as `FACT` (field present; D36 example `1f41221`) |
| R3-78 | §2 compiler bullet | APPLIED | G-4 a (P-188); the G-1 c gate added beside it |
| R3-79 | §10 item 5 | APPLIED | R3-79 a (P-188) |

**Counts:** 79 changes. APPLIED 67; APPLIED-WITH-PLACEHOLDER 11; NOT APPLIED 1 (R3-63) (unchanged by the
2026-12-18 update: no R3 row gained or lost a `PILOT` marker; R3-39 and R3-48 had their merge-commit `FILL` filled).
**Updates outside the R3 list:** 25 (U-1..U-25); APPLIED 22, APPLIED-WITH-PLACEHOLDER 3 (U-4, U-12, U-16); U-18..U-25
are new on 2026-12-18 (before it: 17, APPLIED 14, APPLIED-WITH-PLACEHOLDER 3). Before the P-193 update
(2026-12-12 evening): APPLIED 65, APPLIED-WITH-PLACEHOLDER 13 (R3-30 and R3-47 moved to APPLIED: their `mem_rule`
marker was filled). The other `PILOT` markers stay and now refer to the pre-freeze pilot of record. Before the review-1 update:
APPLIED 62, APPLIED-WITH-PLACEHOLDER 16 (R3-07, R3-42 and R3-67 moved to APPLIED: their markers became `FILL` or
`RESULT`, review 1 NR5). Before the P-188/P-189 update: APPLIED 47, APPLIED-WITH-PLACEHOLDER 31. Moved to APPLIED by
P-188: R3-12, R3-36, R3-51, R3-56, R3-57, R3-58,
R3-59, R3-60, R3-61, R3-62, R3-70, R3-71, R3-75, R3-78, R3-79 (15). R3-26, R3-30, R3-39, R3-47 and R3-54 lost their
`OPEN` markers but keep a `PILOT` marker.

**Updates outside the R3 list (P-188/P-189; none carries an `OPEN` marker):**

| Update | Landed in | Status | Note |
|---|---|---|---|
| U-1 | §0.15 | APPLIED | D-3 a disclosure (used seeds, after the pilot, before the freeze, outside the #18 cap); FILL result |
| U-2 | §7.3 free-disk bullet | APPLIED | P-189 `min_free_disk_gb` = 5.0 (none of the earlier sources set it in the text) |
| U-3 | §9.1 P-188/P-189 list; §9.2 | APPLIED | §9.2 keeps only pilot-derived values and results |
| U-4 | §10 items 2-4, 6-7, 11 | APPLIED-WITH-PLACEHOLDER | P-188 branches by name; PILOT `mem_rule`, `kill_resume` (shared with R3-39) |
| U-5 | Candidate note | APPLIED | update stamp; `PILOT` key syntax; fill helper `fill_rev3_pilot.py` |
| U-6 | Appendix A order note | APPLIED | F-order a (P-188); PF code now takes the first failing criterion |
| U-7 | Candidate note; §2-§7.8, §10, §11 items 13, 19, 25; Appendix A, Y, Z | APPLIED | review 1 NR3: code-status `FACT`s brought to PF `27a0f2d`, commits cited; review-1 fixes in progress cited as pending on their branches |
| U-8 | §0.12, §0.13, §7.8 (4), §9.1 | APPLIED | P-190 (review 1 NR4): D36 tests in the freeze run, other `experiments/` tests listed, not run; timing disclosed |
| U-9 | §0.12, §0.13, §5.3, §9.1, Z item 18 | APPLIED | P-191 (review 1 NR4): TF2-TF5 pre-fault handoffs pose-judged; timing disclosed; Z item 18 RESOLVED |
| U-10 | Candidate note (markers); §0.12; §5.1; §12 item 10 | APPLIED | review 1 NR5: `field_presence`, `post_pilot_changes` are FILL markers with source and rule; N-R3-7 is a RESULT marker, defined in the note |
| U-11 | §2 frozen-path bullet; §3.3 (2), (6); §3.4; §9.2; §10 item 4 | APPLIED | review 1 NR2 text: R10 provenance and the freeze-time recompile (code pending on `g4-plan-provenance`); list writer sees the plans, disclosed; one-draw determinism check (528146 byte-identical) |
| U-12 | Candidate note; status block; change note items 1, 4, 6, 7; §0.2; §0.16 (new) | APPLIED-WITH-PLACEHOLDER | P-193 (a), (e): D10 recorded as a negative pre-freeze result (`FACT`, D36 `d10_pilot_final.md`, `e522e44`), root causes from D40; "the pilot" re-pointed to the pre-freeze pilot of record (round 2); PILOT `run_summary`, `starts` kept for it |
| U-13 | §3.4 pilot-seed bullets; §9.2; §11 item 31 | APPLIED | P-193 (b): D10 and D40/D41 seeds are development data; fresh disjoint range committed before the pilot of record; range and size open; `SEEDS_OK` guard gap (`FACT`, `seq_tour.py:72`) |
| U-14 | §7.3 first shared-machine bullet; §10 item 6; §9.1; §9.2 | APPLIED | P-193 MEM: `mem_rule` filled, 2.0 GB, six-move-only caveat (G6 brief §2.1); re-derivation from the pilot of record open |
| U-15 | §10 item 3 (pending code after D10); §8; §11 items 28-30 | APPLIED | P-193 (c): carry fixes P1/P2/P4 pending on `g4-carry-fixes` (no commit of its own when read; merge into PF in progress); A7d code waits for the D41 replays and a user decision; pilot-of-record launcher, trial list and fill-helper guard pending (text superseded on 2026-12-18 by U-21, U-22, U-24: code merged, C2c decided, launcher written; fill-helper guard still pending) |
| U-16 | §9.1 R3-79 line; §10 item 5; §10 items 7/7b, 11; §0.12; §0.14; §0.15; §5.3 (D8, carry); §6; §8; §12 items 11, 15 | APPLIED-WITH-PLACEHOLDER | P-193 (d), (e): zero-diff base = FILL commit of the pilot of record; D10 numbers as `FACT` beside each kept PILOT marker; `indep_check`/regression rerun expected (`INFERENCE`); limitation 15 (two rounds) with a FILL for the pilot of record's size |
| U-17 | §9.1; §9.2; §0.12 | APPLIED | P-192 NR1 a, NR2 a listed as decided; §9.2's "NR1 not yet put to the user" withdrawn. §5.6's NR1 text was left for a later update (done 2026-12-18, U-18); PF code-status `FACT`s partly brought to `main` (U-24) |
| U-18 | §5.6 INCOMPLETE; §7.5; §9.1 | APPLIED | P-192 NR1 a written into §5.6 (NOT PASSED after a stop with failed records, final once other inputs resolve); code `FAILED_WHILE_INCOMPLETE_RULE = "not_passed"`; DISCREPANCIES D-4 |
| U-19 | §2 frozen-path and R10 bullets; §3.3 (2), (6); §3.4 R10; §11 item 34 | APPLIED | P-192 NR2 a: R10 and `plan_provenance.py` decided and on `main`; both in `FROZEN_PATHS`; stale `PROPOSAL` docstrings (D-6) |
| U-20 | §2 controller bullet; §7.3 memory caveat; §9.1; §10 items 2, 3, 5 | APPLIED | P-194 F1/F2; acceptance regression bit-identical (`04365de`); expected lower peak RSS (`INFERENCE`, D44) |
| U-21 | §2 compiler bullet; §3.3 (2); §4.1; §5.3; §5.4; §5.5 S5; §7.1; §7.5; §8 (four new rows); §9.1; §10 items 3, 4; §11 items 29, 30; §12 item 7 | APPLIED | P-195 settings (P1 0.2 rad continuity, P2 guard 0.2 rad and speed caps, P4 2 samples / 5 N / 10 mm / 20-sample reference, A empty < 45 mm, state labels); D-9, D-10 |
| U-22 | §0.2; §0.16; §3.4 pilot-of-record and "Checked" bullets; §6; §7.3 launch; §9.1; §9.2; §10 items 5, 7b; §11 item 31; §12 item 15 | APPLIED | P-196 design (seeds 28151-28160 + E_z top-up 28161/28162, parity holds, `PR2`, kill-and-resume, preconditions, base = launch commit, last round); FILL `pilot-of-record seeds` and `core-only figures`; D-8, D-11 |
| U-23 | §5.1 (new bullet); §7.1 record schema and failure reason; Appendix A; §9.1 | APPLIED | P-197 (1) scored records need D42 fields; (2) category OTHER, table unchanged; D-2 for the code's `A7d_c2c` requirement |
| U-24 | §0.12; §0.16; §0.17 (new); §4.1; §5.3; §5.5; §8 A7d and watch rows; §9.1; §9.2; §10 items 3, 7c, 11; §11 items 28, 32, 33; §12 items 7, 16; candidate note; code-status `FACT`s of §2, §3.3, §5.1, §7.1, §7.3, §7.6, §7.7 brought to `main` `aea37cc` (merge `6b520cf`) where they concern items merged with PF | APPLIED | P-198 C2c (re-check on mean < −0.11 N or slope > 2.5 N/s; 0.6 s fail-safe), disclosures (chosen after D10, partial-load gap, D45 deferred, last round); FILL `c2c_d42_fires` (§8) and `D45 stage 0 result` (§0.17); merge FILL filled; D-1, D-3, D-5, D-12. **Not done:** line-number citations into `seq_tour.py`, `run.py`, `criteria.py` and the PF test counts were not re-checked against `aea37cc` |
| U-25 | Candidate note (DISCREPANCIES block, new) | APPLIED | 12 items D-1..D-12 for the user; delete when applying |
| U-26 | Candidate note; DISCREPANCIES classification; §0.12; §0.15; §0.17 (c); §2 coverage and R10 bullets; §3.4 (R10, pilot-of-record bullets); §5.6; §7.3; §8 rule; §9.1; §9.2; §10 items 2, 3, 7b, 11; §11 item 34; Appendix Z item 25 | APPLIED | P-199 (1)-(3) folded in; `420fdef` and the launch log cited; core-only `FILL` filled; D-4, D-6, D-7 code `c5edce0`; §10 item 11 corrections (audit hook not prepared; 28143 plan is a new draw); 2026-12-18 (later), branch `g4-freeze-prep` |

**Placeholder index.**
- `OPEN`: none. The 12 decision ids of the first version (G-1, G-4, D-1..D-6, R3-79, X-1, X-2, X-3) are all decided by
  P-188 and replaced; the N-R3-7 marker held a result and is now a `RESULT` marker (review 1 NR5).
- `RESULT` (1): N-R3-7 four-arm replay (§12 item 10; filled from the run's committed result, or "had not run at the
  freeze").
- `PILOT` (11 markers, 10 keys, all for the **pre-freeze pilot of record**, round 2, not D10 (P-193);
  `fill_rev3_pilot.py` maps each key to D36 report fields): `run_summary` (change note item 1; §0.2) (D36 status, a,
  c); `starts` (§0.2) (b); `rank8_stand` (§0.14) (d); `d8` (§5.3) (a); `carry` (§5.3) (e); `wall` (§6) (c);
  `frozen_checks` (§7.3) (b); `online_fires` (§8) (g); `kill_resume` (§10 item 7b) (status, b); `d31_rows` (§12 item
  11) (f). `mem_rule` (§7.3; §10 item 6) was filled by hand on 2026-12-12 with the value P-193 recorded from D10 (2.0
  GB); the key stays in the helper's `FIELDS` (unused by the candidate). D10's values for the other keys are written
  beside each marker as `FACT` from `d10_pilot_final.md`. The first version's §3.1 rank-8 marker went with the G-1 a
  variant; `post_pilot_changes` and `field_presence` were PILOT keys until review 1 (NR5).
- `FILL`: date of application (status block, change note, §10 heading); commit of the pilot results (change note,
  §0.2, §10 item 7b; the pilot of record's results); the zero-diff base = the pilot of record's launch commit (§10
  item 5, P-193 (d), P-196); `post_pilot_changes` (§0.12; by hand, rule and source in the marker, now covering D10
  and the pilot of record) and the list of post-pilot choices (§0.12); `field_presence` (§5.1; by hand, read-only
  procedure in the marker); the D-3 smoke result (§0.15, §10 item 11); the pilot of record's number of tours and
  handoffs (§12 item 15). **Added 2026-12-18 (4):** `D45 stage 0 result` (§0.17 (d); the D45 outcome if approved
  and run before the freeze, else "had not run"); `pilot-of-record seeds` (§3.4; seeds run, E_z counts and share,
  from `plan_check.json` / `trials.json`); `core-only figures` (§3.4; **filled 2026-12-18 (later)** by P-199 (1) and `420fdef`: no top-up seed ran, so the
  marker is gone); `c2c_d42_fires`
  (§8; C2c re-checks and D42 rule fires, read-only from the records). **Filled 2026-12-18:** the merge commit of PF
  into main (§7.3, §10 item 3) = `6b520cf` (`FACT`, `git log`), so that marker (2 occurrences) is gone. The new
  markers are `FILL`, not `PILOT` (the fill helper's `FIELDS` and its test's 11-marker / 10-key count stay valid) and
  not `RESULT` (its test requires exactly one).
- Outside the text: none. The DECISION_LOG entry that addendum R3-70 asked for (X-3) is P-188.

## Appendix Z. Contradictions found (draft rev 2a, Rev3, addendum, P-186 to P-189, branch code; delete when applying)
Updated 2026-12-12 for P-188/P-189: an item a decision settles is marked **RESOLVED (decision id)**; the text above it is
kept as the record. Items 18-21 are new. Resolved by P-188: items 2, 3, 4, 5, 9, 15, 16, 21 (and 11 settled); still
open or documentation only: 6, 7, 8, 10, 12, 13, 14, 17, 18, 19, 20 (item 1 was resolved by P-187 N-R3-1 b).
Updated later on 2026-12-12 for review 1 and P-191: item 18 **RESOLVED (P-191)**; items 1, 5, 8 and 20 carry a code
note at PF `27a0f2d`; item 22 is new (documentation).
1. **TF1 faulted handoff (N-R3-1).** Rev3 R3-20's main text is option (b); P-186 (4) says "TF1's **non-faulted**
   handoffs" (= a); the code at `e3f58f0` and on PF skips the faulted handoff (PF's `JUDGE_HANDOFF_POSE` comment:
   "not judged here"). P-187 N-R3-1 b decides (b) and says it "extends P-186 (4)", which is the amendment the addendum
   (R3-49) asked for. The PF code still implements (a) until `g4-p187-criteria` changes it. **Code:** PF implements (b)
   since `b304ab6`.
2. **Freeze test split.** P-187 #16 a (brief wording): "one pytest process per frozen G1/G2 test file plus one for the
   rest". N-R3-4 a's recommendation (also approved in P-187), Rev3 R3-36 and addendum R3-51 add a separate G3 process.
   The candidate uses the four-process split; the user may want to confirm that #16 a's "one for the rest" allows it.
   **RESOLVED (P-188 T-split):** the separate G3 process is a clarification of #16 a (four processes; §7.8).
3. **Zero-diff base (#14 a, N-R3-6 a, R3-39, R3-79).** #14 a speaks of the "merge-commit" (`de6b231`) results; N-R3-6
   a names "`<pilot commit>`"; Rev3 R3-39 writes "`<de6b231 or the pilot commit>`". With `src/rubiknetic` as a whole,
   the diff from `de6b231` is already non-empty (`cube_solve`, `a49d119`). P-187 G-3 keeps `cube_solve` out of every
   G4 frozen path, which points at R3-79's path set, yet P-187 lists R3-79 as open. **RESOLVED (P-188 R3-79 a):** base
   `e3fa63b`, `src` = the `FROZEN_PATHS` entries; the `de6b231` → freeze diff over the same list is also recorded
   (§10 item 5).
4. **`no_eligible_fault_op` and D6 (X-1).** #13 a counts it toward D6's 5 %, but D6 reports two counts (excluded,
   compile failures) and `scored_list.py` `D6_CATEGORIES` has only "excluded", "compile_failure" and None.
   **RESOLVED (P-188 X-1 a):** counted in "excluded", reason listed separately (§3.3 (6); `scored_list.py` on branch
   `g4-prereview-fixes` maps `no_eligible_fault_op` to "excluded").
5. **§7.6 results (X-2).** Addendum R3-60: results in a fixed folder, a missing registered key → INCOMPLETE. Rev3
   R3-34/R3-33 and PF: results passed with `--selfcheck`; on PF a missing key keeps the `selfcheck` input pending →
   PROVISIONAL, and `selfcheck.py` writes into the scratch folder. **RESOLVED (P-188 X-2 b):** a missing key keeps
   the verdict PROVISIONAL; a non-identical result is INVALID (§7.6). R3-60's fixed results folder is still code to
   write (§10 item 3); it is mechanical, not a decision (open-decisions brief §3). **Code:** not in PF `27a0f2d`;
   pending on branch `g4-review1-verdict` (`2bbb0b5`, review 1 NB3), which also makes a non-identical result's
   INVALID final.
6. **Verdict inputs (R3-52 vs PF).** R3-52 lists `failure_reasons` and `stored_pass` as driver inputs with clearing
   paths; PF moved both into `criteria.py` constants (`STORED_PASS_RULE`, `FAILURE_REASON_TABLE`) and added a
   `list_rules` input. Same effect; the candidate follows PF.
7. **Who rejects a bad list (R3-55 vs PF).** R3-55: "`integrity.py` makes INVALID a list that breaks a registered
   rule". On PF, `verdict.py` re-runs `scored_list.py` (broken rule → INVALID, undecided → PROVISIONAL);
   `integrity.py` compares `config` and `skipped_draws` only. PF's docstring states the verdict-time check is the same
   code, not an independent implementation.
8. **Code the text needs that is on no branch** (as read at `8cf86da`): `mem_wait` required in scored mode (R3-76);
   `verdict.py`, `selfcheck.py`, their tests, `test_g4_frames.py`, `indep_check.py`, `compile.py`, `planner.py` in
   `FROZEN_PATHS` (R3-10, R3-58); the opened-files audit-hook test (R3-59); thread pins (R3-64); scored plan checks
   (R3-65); `AuditedSim` test (R3-66); NOT_CHECKABLE for absent `online_decisions`/A7d (R3-67); STARTS hash chain
   (R3-69); `-O` refusal (R3-74); traces for clean and TF1 records in `verdict.entries` (R3-21/R3-33; PF still loads
   them for TF5 only); S1 and `tf5_latency` for branch (ii) (#10 a; `TF5_EXPECTED_RESTATED` still TBD on PF). P-188
   adds the D-2 a criteria change, the D-4 a smoke-mode refusal and the G-1 c gate, being written on branches
   `g4-p188-criteria`, `g4-p188-runner` and `g4-p188-gate`; not checked here. **At PF `27a0f2d`** (review 1 NB1, NB2,
   NR3): done are the clean/TF1 traces and carry values and branch (ii) (`b304ab6`), D-2 a (`cda7de9`), D-4 a
   (`415f163`) and the G-1 c gate (`dc8c66c`); still missing are `mem_wait` in scored mode, the `FROZEN_PATHS`
   additions (now also the D33 stand-check module), the audit-hook test, thread pins, scored plan checks, the
   `AuditedSim` test, the STARTS hash chain and the `-O` refusal (runner side, pending, `g4-review1-runner`), and the
   NOT_CHECKABLE rule for absent `online_decisions`/A7d (pending, `g4-review1-verdict` `2bbb0b5`).
9. **Failure-reason order.** FRP Q2 (adopted by #8 a) assigns the reason of the **first failing criterion id** in
   section order; PF's `criteria.failure_reason` returns the **first table row** that matches any failing id. With
   "any penetration" and "any contacts" rows spanning sections, the two can disagree (e.g. 5.2 core-slip with 5.3
   penetration). Report-only, but the registered table must be ordered so that both agree. **RESOLVED (P-188 F-order
   a):** section order, as FRP Q2 / #8 a; `FACT`: `criteria.failure_reason` on branch `g4-prereview-fixes` now maps
   the first failing criterion id (`first_failing_criterion`) by the first matching row (Appendix A).
10. **D36 labels are stale after P-186/P-187.** D36 shows D8 as "REPORTED ONLY (`JUDGE_HANDOFF_POSE` is None)" and the
    0.10 mm trigger as "D32 PROPOSAL, not approved". The pilot runs at `e3fa63b`, where `criteria.py` still has None,
    so section a's label reflects the pilot code, not the decision; the D8 gate must be read from the values.
11. **Memory-rule notation.** D36 (`report.py`) writes the candidate as "max(2.0, ceil(1.5 P) to 0.5 GB)", the notation
    R3-47 calls ambiguous; its code computes ceil(1.5 P / 0.5) × 0.5, which is P-186 (2)'s reading. No numerical
    conflict. **Settled (P-188 MEM a):** the value is taken as is from `c_resources.memory_rule_candidates_gb.a`.
12. **Stale branch state in the addendum.** Its header says PF "points at `7060f9e` … B1, B2 and B4 fixes are
    pending"; PF now has `8cf86da` with B1, B2, B4. Rev3's header ("the log's last entry is P-185; no answer recorded")
    is likewise stale; Rev3 §5's "D33 does not bear on the G4 text" is corrected by its own erratum (rank 8 → G-1).
13. **28129's `phase_end_core_pose` (R3-77).** The addendum leaves it `UNVERIFIED`; `FACT`:
    `D28_g4_planner/seq_dev/p185/regress/tour_28129_straddle.json` has 60 phase entries and 5 handoffs, and D36's
    example report (`1f41221`) judges D8 on it (5/5 PASS, max 0.262 mm / 0.208°).
14. **Timing against the brief.** The brief wanted #1-#6 before the pilot and #3 a's wait coded before it; P-186 was
    recorded after an abandoned first start and deferred the wait code past the pilot; P-187 was recorded while the
    restarted pilot ran (no record yet). All three are disclosed (§0.13, §12 item 14); none is a contradiction of a
    decision, but the pilot does not smoke-test the wait. P-188 and P-189 were also recorded while the pilot ran,
    before any record (G-1 at about 06:31 UTC, disclosed in P-188 and §0.14); disclosed in §0.13.
15. **P-168 R-2 supersession (X-3).** The addendum's R3-70 text says P-186 (6) "replaces" P-168 R-2's state-keeping
    clause, but no DECISION_LOG row states the supersession. **RESOLVED (P-188 X-3):** P-188 states it (§0.13).
16. **Asymmetry left by #9 a and D-2.** Pre-fault **turns** are judged in every fault tour (#9 a), while pre-fault
    **handoffs and reorients** in TF2-TF5 tours are judged only if D-2 a is chosen; revision 2a's "TF2-TF5 tours are
    not judged under §5.3" stands until then. **RESOLVED (P-188 D-2 a):** judged (§5.3); see item 18 for its scope.
17. **Holds.** Revision 2a's "alternated by trial index" and P-187's seed-parity rule agree only because the sub-block
    seeds are consecutive and a replacement keeps its seed (§3.3 (3)); the candidate states the parity rule as primary.
18. **Scope of D-2 a against P-186 (4) (new; RESOLVED, P-191).** The open-decisions brief §2.2 asks whether
    pre-fault handoffs and reorients in TF2-TF5 are judged under §5.3 "(support, contacts, retries)"; P-188 records
    "judged under §5.3 (as pre-fault turns)". §5.3 also holds the D8 pose criterion and the A7d-drop check, and P-186
    (4) names only clean tours and TF1 for the pose criterion (N-R3-1 b says it "extends P-186 (4)"; P-188 does not).
    `FACT` (commit message on branch `g4-p188-criteria`): the D-2 code also pose-judges those handoffs and checks
    A7d there, "extending P-186 (4) / N-R3-1 b". The candidate follows the literal "under §5.3" (pose included,
    §5.3 D8 bullet); the user may want to confirm that P-188 D-2 a extends P-186 (4) in this way. **RESOLVED (P-191,
    option a):** "judged under §5.3" includes the pose criterion; every completed TF2-TF5 handoff before the fault op
    is pose-judged; the faulted op and later ops are not (§5.3, §9.1). Code: `cda7de9` (PF).
19. **O-2's field path (new, documentation).** P-188 O-2 says "`status.run_state` is `COMPLETE`"; `FACT`
    (`experiments/D36_pilot_report/report.py` `run_state`): D36 writes `status.run_state` as an object
    `{state, why[, pilot_done]}`, so the value is `status.run_state.state`. `fill_rev3_pilot.py` accepts either form.
    No decision is affected.
20. **Allowed-set label of the gated plans (new, mechanical).** The pilot plans carry `meta.allowed = "k8-x56"`
    (§2); the label of plans compiled with the G-1 c gate is not named in any source read here. It is set by the gate
    code (branch `g4-p188-gate`) and recorded in the scored list (§3.4, §10 item 4). **At PF `27a0f2d`:** the gate
    code does not set the label: `compile_batch --allowed-tag` is free text (D39 used `k8-x568-sg10`), and each plan
    records `carry_stand_gate_mm` = 10.0. Pending on branch `g4-plan-provenance` (review 1 NB1, NR2): R10 registers the
    label "P-184(1) k8 minus ranks 5,6,8; carry stand gate 10 mm (P-188 G-1 c)" and the compile arguments, and checks
    every plan's `meta.allowed` against the list's `allowed_tag` and its `carry_stand_gate_mm` against 10.0 (§3.4).
21. **D-3 seeds (new, resolved).** The first version of §9.2/§10 item 11 named "used seeds 28131-28144"; P-188 D-3 a
    fixes the c1 seeds of the fault pilot, 28135/28137/28139/28141/28143. **RESOLVED (P-188 D-3 a).**
22. **Where the compile provenance sits (new, documentation; review 1 NR2).** The review proposes `compile_commit` and
    `allowed` at the list's top level; the text (§2) said "per plan". `run.py` `load_trials` refuses any trial field
    outside `TRIAL_FIELDS`, so R10 (pending) keeps the trials unchanged and adds a top-level `compile_provenance` map
    with one entry per trial (`<exp>/<tid>`), plus `compile` and `evidence` per skipped draw, and requires one compiler
    commit, one label and one set of arguments across all of them. Both forms record one commit and one label; R10
    also lets the freeze tool recompile each draw from its own entry.

Updated 2026-12-12 (evening) for P-193: items 23-27 are new. Each records a rule written for "the D10 pilot" that
P-193 does not explicitly re-point; the candidate applies it to the pre-freeze pilot of record as an `INFERENCE`. None
is decided; each can be confirmed with the open items of §9.2.
23. **Rules naming D10 (P-186 (4), P-188 O-2, P-187 N-R3-5 a / N-R3-6 a).** P-186 (4)'s D8 consequence ("a D10
    NOT_CHECKABLE means a mechanical fix and a pilot rerun"), O-2's closing condition, N-R3-5 a (revision 3 applied
    "after the D10 pilot") and N-R3-6 a ("final code for D10") are written for D10. P-193 (d) moves only the zero-diff
    base explicitly. The candidate applies all four to the pilot of record (§0.2, §5.3, §10 item 5, candidate note).
    Also: D10's D36 report marks 4 handoffs NOT_CHECKABLE because their tours had stopped (not completed, not judged)
    and still gives the D8 gate PASS; whether such entries trigger P-186 (4) is not stated.
24. **Real-simulation selfcheck record (P-187 N-R3-4 a, §7.8).** It names "a D10 pilot record"; PF's
    `tools/freeze_groups.py` defaults to `pilot_d10/run/results`, key `D10/s28145` (runbook step 13). After P2 changes
    `seq_tour.py`, a re-run of a D10 record at the freeze commit would no longer be bit-identical (`INFERENCE`), so the
    selfcheck needs a record of the pilot of record. Not decided. **Updated 2026-12-18 (DISCREPANCIES D-12):** the
    P-194 regression (`04365de`) and D46 (`3d5f039`) show the merged executor bit-identical on a prefix whose paths
    are continuous and whose releases resolve in the first window, so a D10 record such as s28145 might still re-run
    bit-identically (`INFERENCE`, not checked; whether `selfcheck.py`'s full-mode array comparison is affected by the
    D42 executor's record changes was not checked). A record of the pilot of record runs the frozen code by
    construction (zero diff, §10 item 5). Still not decided (§9.2).
25. **D-3 smoke timing (P-188 D-3 a).** "After the D10 pilot, before the freeze, at the code to be frozen": after P-193
    the code to be frozen includes the carry fixes and the A7d outcome, so the D-3 tours wait for them (§0.15, §10 item
    11). Whether they run before or after the pilot of record is not stated. **Updated 2026-12-18:** both are decided
    (P-195, P-198) and merged (`6b520cf`), so the D-3 tours no longer wait on code; the order against the pilot of
    record is still not stated. **RESOLVED (P-199 (3)):** after the round-2 pilot.
26. **Compute cap (P-187 #18 a).** "About 5 machine-days for D10 plus scored G4"; the pilot of record and the D41
    replays are not mentioned (§6, §9.2). Since then also the D46 checks, the P-194 regression and, if approved, the
    D45 injection tests (about 42 h, `INFERENCE`); none of P-194 to P-198 mentions the cap.
27. **D-3 seed 28143 and P-193 (b).** P-193 (b) bars every seed used in the D40/D41 analyses from "a scored or
    pre-freeze pilot"; D40's A7d variant test read the TF5 record 28143 (`a7d/REPORT.md`), and P-188 D-3 a runs a TF5
    smoke tour on 28143. `INFERENCE`: no conflict, because the D-3 tours are smoke runs on used seeds, not a pilot, and
    were already development data (§0.15); listed for confirmation.

Updated 2026-12-18 for P-192 (NR1 text) and P-194 to P-198: items 24-26 carry an update note; item 23's D10-named
rules are re-pointed explicitly for the zero-diff base by P-196 ("the pilot's launch commit becomes the zero-diff
baseline"), the other three (P-186 (4), O-2, N-R3-5 a / N-R3-6 a) remain `INFERENCE`s. The discrepancies found
between the decision log and the code (or other sources) for P-192 to P-198 are listed once, as D-1..D-12, in the
DISCREPANCIES block after the candidate note, not repeated here.
