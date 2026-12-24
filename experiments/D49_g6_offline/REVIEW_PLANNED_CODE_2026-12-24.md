# Independent review of the six planned items (`5defc433..403f4cfe`) (UNSCORED; REVIEW DRAFT)

Branch `g6-offline-tools`. By reading and by my own tests (`test_d49_review_planned_code.py`). MuJoCo blocked; no process was crashed or killed; nothing under `pilot_r3/run` or `pilot_r3/logs` was read; `main`, the author's code, the
specification and the decision log are unchanged. Labels: `FACT` (test or code read), `INFERENCE`, `PROPOSAL`.

## Verdict: READY WITH CHANGES

The counts, the stop of stage R, the wording and the pinned files do what draft v3.1 says. One commit broke the verdict command (F1), and "done" is too early for the seed status (F2). Nothing can run by mistake: four planned items are still open and the
first list stays refused.

## Findings

| Id | Severity | Where | Finding | Smallest repair (`PROPOSAL`) |
|---|---|---|---|---|
| **F1** | **High** | `g6_exec.py:1324` and below | `FACT`: the new stop functions stand **below** `if __name__ == "__main__"`. Run as a program, `g6_exec.py verdict` ends with `NameError: stage_r_stop_report`. Its exit code is then 1, the same as "INCOMPLETE". The tests import the file, so none noticed. Runs started through `real_start.py` and the combined verdict are not affected | Move the block above the main guard; keep my test |
| **F2** | Medium | `g6_go.py:75`, `s1_trial_list.py:53`, `:75-83` | `FACT`: the seed item is marked True, but the list builder refuses every preparation seed of the draft. 52000-52003: status "reserved" is not accepted. 52100-52102: outside the block it knows. The author's limit 3 names only the first half. A later edit of `seed_audit.py` changes pinned code | Let the builder accept the final "reserved" rows with a decision number, and the pilot block; or set the item back to False |
| **F3** | Medium | `s1_compile.sh` (now pinned), draft §4.1 | `FACT`: the draft compiles ten short **and two long** plans (draws 880020, 880021). The launcher holds only the ten. It must still be edited, and this edit is not in `PLANNED` | Add the two plans now, or add the item to `PLANNED` |
| **F4** | Medium, before G-32 is built | `g6_interruptions.py`, `cause` | `FACT`: a solve that our runner ends counts as an *outside* crash if memory is below 1 GB at that moment, or if its pauses add up to six hours. A hanging solve would then be started again | Give the time limit its own cause: always our own, never a restart |
| **F5** | Low | `g6_rerun.py:1131`, `:1141`; draft §5.3 | `FACT`: the draft says nobody can state the stop by hand. `g6_rerun.py stop --reason stage_r_first_10_failed` records it without a check. An honest run is then INVALID for good. It can never improve a result | Leave this reason out of the choices of that command |
| **F6** | Low | `g6_exec.py`, `stage_r_stop_applies` | `FACT`: lists of ten or fewer stage-R solves never stop, so 3 x 10 avoids the rule. A list that mixes stages would count short solves among "the first ten" | One line in the freeze check: one list, one stage, 30 solves |
| **F7** | Low | `G6_TWO_DECISIONS_G32_G9.md` | The retry rate is given without its uncertainty (see 5) | Add the upper limit |

## The six questions

1. **k1 and started trials: sound.** The scorers count from different code; attempts come from `BEGUN.txt` in both, so a wrong `BEGUN.txt` would mislead both (the integrity check guards it). `FACT`: k1 is a subset of k. A solve restarted after an outside crash is in k only; one that
   crashed twice is a failure; each solve is counted once as started. The started line has no rate and says that k of N is the result. k1 has a rate over the same N, as the draft asks. It is not easily mistaken.
2. **Stop of stage R: correct.** `FACT`: exactly ten, in list order; nine do not trigger it, a pass among the ten prevents it, an eleventh result does not matter. An edited record is found before a resume and by the verdict, so it can only void the run. I found no honest way to
   INVALID, except F5. **The author's warning is confirmed:** with rule a the re-run may choose a solve that never ran, and the run stays without a final verdict (two times in three, `INFERENCE`: 20 of 30 never ran). With rule b the same run became final and "reproduced". **Least change:
   switch on rule b of G-24 (iv)**; it is one of the five freeze switches and needs no new code, only its decision-log row.
3. **Freeze and seeds.** `FACT`: setting all five switches does not count as a change of the code. No row of the seed table reads as an approval; the new rows say the opposite. For the first preparation list see F2. The comment above `PIN_WHEN_PRESENT` still says that the list
   moves at the freeze; doing that would void the preparation solves, so the comment should go.
4. **`PLANNED`.** Built and tested: k1, started trials, stop, wording, pinned files. The seed item is only half done (F2). The four False items are open. `FACT`: the first list is refused.
5. **The two decisions.**
   - **Limits:** 3 x 6.2 h and 3 x 12.2 h give 18.6 and 36.6 h, so 19 h and 37 h are right. **Retry table:** recomputed, all 20 values agree.
   - **G-9, keep 3: sound,** mainly because it leaves the frozen controller alone. The evidence is thin: one retry in 149 handoffs is 0.67 per 100, not 0.5, and the 95 % upper limit is 3.1. At that limit about 12 % of the long solves would be lost. The planned second look is therefore needed.
   - **G-32, runner ends the solve: sound, with conditions.** F4 first. The user should also know: (a) every ended solve stops the run and uses one of its six starts, so after about five hanging solves the rest never start and count as failures; (b) wall time becomes a criterion, against
     draft §6.3 ("no pass criterion uses wall time"), and a slow machine could make a re-run "not reproduced"; the loose limit makes this unlikely. (c) The go rule counts an ended solve as one failure and asks for another solve. (d) The stop of stage R counts it correctly, at the next start.
6. **Go rule: no gap reopened** (`FACT`): all 32 earlier attack tests pass, among them R1 and R2, which were still open at my last check.

## Tests, exact counts

One process at a time, `nice -n 15`, at least 12,230 MB available, each command under three minutes.

| Files | Passed | Other |
|---|---|---|
| `test_d49_review_planned_code.py` (mine) | 10 | 5 strict expected failures: F1, F2, F3, F4 twice |
| `planned_code`, `futility`, `rescore` | 69 | |
| `go` | 40 | |
| `review_go`, `review_go2`, `test_review_go3`, `test_review_go4` | 32 | |
| `interruptions`, `seed_audit`, `prereg_draft_v31` | 61 | 1 skipped |
| **Together** | **212** | **0 failed** |

## Not checked

The author's total of 881 (I ran 12 of the files); `test_d49_review_v31_code.py`, by order; a real start, compile or shell launcher; the stop with ten real solves (the end-to-end tests use three of six replayed tours, the number ten only on made-up results); the four open items; PR3.

---

# Addendum: closing check of the repairs (`63715152..37ac9aa9`, 2026-12-24)

Same limits. **Verdict: READY WITH CHANGES.** F1 to F7 are closed. The repair of F6 broke one narrow path (C1), and I found an older gap that would stop the plan at stage R (C2). Neither can turn a bad result into a good one.

## 1. The findings

| Finding | State | My new attempt (`FACT` unless marked) |
|---|---|---|
| F1 | CLOSED | the verdict runs as a program; the author's check covers every command file |
| F2 | CLOSED | missing, partial, reordered, wrong and withdrawn rows are refused. **Low:** three loose rows still pass: "to be approved ... OPEN", "52002 and 52003", and a second row with the same number that says REFUSED. The real start asks for a further row with the SHA-256 of the list, but reads it with the same loose word check |
| F3 | CLOSED | the twelve plans are pinned; the launcher tests pass |
| F4 | CLOSED | a stop for time stays our own fault even if memory was short at that moment; a real outside kill stays outside; a segmentation fault during a memory stop stays our own; a stop without a reason proves nothing |
| F5 | CLOSED | neither `stop` nor `run --original-stopped` takes the reason any more. **The expected-failure mark was fair.** I rewrote the case; it now passes |
| F6 | CLOSED, **but see C1** | preparation lists are never asked; the first re-run is exempt. (A mixed list was already refused by G-29; that half of my finding was not needed) |
| F7 | CLOSED | the figures agree with mine |

Removing the marks of F1 to F4 was fair: my assertions are unchanged.

### Still open

- **C1, Medium.** `g6_rerun.py`, `run_reattempt` (the call of `execute`): the one allowed second re-run (P-204 (4)(b)) is not exempt from "stage R needs 30 solves". `FACT`: a one-solve list of stage R is refused there. The declaration has already been written, so the only second try is used up. Smallest
  repair: exempt it as the first re-run is, by `reattempt is not None`.
- **C2, High for the plan.** `real_start.py` and `g6_exec.py`, `main`: `FACT`: stage R may start only with the combined verdict of stage S (G-29), but **no command passes one on**. So stage R and its re-run would always be refused. This gap is older than these commits. Its repair changes pinned
  code, so after the preparation solves it would void them. It is not in `PLANNED`. Smallest repair: an option `--stage-s-verdict FILE`, handed on by both real start paths, now.

## 2. Seeds for the machine checks

**A small problem. No pinned code must change.** `FACT`: `s1_trial_list.py` is not pinned, and the seed table already holds 52000-52099 and 52100-52199 for G6. `PROPOSAL`: name one short solve in draft §10, for example seed 52010, and a second tuple `MACHINE_CHECK_SEEDS` in the builder.
One seed is enough: the same solve is run with the log, without the log, and with a pause; machine checks may repeat a seed. The builder also needs options for `pose_log: false`, because its command always writes `true`. Do both before the first machine check.

## 3. Hanging solves: option c or a?

**I would choose a (mark only).** Option c is sound in principle, but not as written, and it guards against something nobody has seen.

**Why a:**
- `FACT` (code read): the tour program has no open-ended loop. Every operation has a fixed number of steps, and a handoff is tried at most twice. A real hang could come only from the operating system or from inside MuJoCo. I know of no hanging tour in the records I have read.
- Option c needs new code in two pinned files, a new channel between worker and runner, and brings a new way to fail a good solve. Its gain is at most about a day of machine time per hang.
- With a, one rule should be written down now: a person may end a solve only after three times its expected time on a slow machine (19 h or 37 h), without looking at its results. It then counts as failed ("unproven"), and the run goes on.

**What would have to change in c:**

| Point | Finding |
|---|---|
| Noticing a turn | The pose log lives in the worker; the runner cannot see it. A signal between them is missing. Only a **new, completed** turn may count, never more than planned. The signal must also come when the pose log fails or is switched off (the run without the log would otherwise look dead). If the signal itself fails, the solve must only be marked |
| Honest long gaps | `FACT`: in the twelve planned solves the longest stretch between two turns is about 200 simulated seconds, 1.25 h on a slow machine. So 6 h is about five times the longest planned gap, not nine. Retries add little. Loading before and packing after the last turn take minutes (`INFERENCE`), but no turn finishes there, so they need their own handling |
| Camera route | The second view turns the whole cube, not a face. Reading, solving, planning and compiling then take up to about 1.7 h on a slow machine (`INFERENCE`), with no turn at all. This phase needs its own signal |
| Looping program | A loop without completed turns is caught. A program that finishes one turn every 5 h is not: at worst 22 x 6 h. A second limit for the whole solve would be needed, which is option b again |
| Sleep of the laptop | Do not trust the clock: how the WSL clock behaves during sleep was not measured. Count the runner's own 30-second readings and never add more than one interval per reading. Pauses are then left out in the same way |
| Six starts | Every ended solve still uses one |
| Interruption rule, go rule, stage R stop | Fit: own fault, one failure, a replacement solve in preparation; counted by the stop at the next start |
| Re-run | A re-run ended this way is "not reproduced", for good. Stage R then never starts |

**Tests that must exist before c is switched on:** a slow but honest solve with the longest planned gap at five times slower; retries at every handoff; start and end phases; the camera phase; a memory pause and a jump of the clock; a lost, failing and switched-off signal; a repeated or false
turn signal; the limit reached while the record is being written; an ended original, re-run and preparation solve; and one bitwise comparison of a real tour with and without the signal.

## Tests, exact counts

One process at a time, `nice -n 15`, at least 12,320 MB available. Mine: `test_d49_review_planned_code.py` 23 passed, 2 expected failures (C1, C2). `planned_code` and `s1_compile` together 64 passed. D53 `trial_list`, `registry`, `executor` 50 passed. `interruptions` and `rerun` 75 passed. **Together
212 passed, 2 expected failures, 0 failed.**

## Not checked

The author's total of 909 (I ran 8 of the files); `test_d49_review_v31_code.py`, by order; a real start or compile; the clock during sleep; whether MuJoCo itself can hang; PR3.

---

# Addendum: last check of the repairs 6994b207..56eba662

**Verdict: READY WITH CHANGES.** No loosened check lets a false pass through in anything I tried. One check should move forward to the start (L1). The rest are small.
C1, C2 and the three loose rows are closed (`FACT`, tested). My tests: `../D53_g6_s1_tools/test_d53_review_last_check.py`.

## Open findings

| No. | Severity | Finding | Where | Repair (`PROPOSAL`) |
|---|---|---|---|---|
| **L1** | Medium | `FACT`: a registered list that the freeze does not pin **starts**. The pin is asked only by the verdict, which then says INVALID, and the list cannot be started again. This costs up to the whole machine time of the stage (36 to 380 h) and its seeds, but gives no false pass. A freeze with `RESUME_ENABLED` still off starts too; its first interruption then ends the run for good | `g6_exec.py:378-380` | one line in `execute`, for a scored list that is not a re-run: `GI.pin_problems(...)`; and refuse a scored start while `RESUME_ENABLED` is off |
| **L2** | Low | `FACT`: a second re-run that was interrupted from outside says "Resume with the same command", and that command (`reattempt`) is refused. The ordinary `run` command with the same folder does continue it, and the verdict accepts it | `real_start.py:301-303`, `g6_rerun.py:1100` | name the right command in the message and the README |
| **L3** | Low | The person's rule does not say that "without looking at its results" cannot be checked by anybody. It also does not say that ending a **re-run** means "not reproduced" for good, so stage R never starts. `FACT`: in the preparation, a solve with five failed operations counts five; ended by hand it counts one, and the replacement solve adds good operations | `G6_TWO_DECISIONS_G32_G9.md:10-31`, draft §6.2, `g6_go_rule.py:56` | three sentences: it rests on trust; not for a re-run without the user; any preparation solve ended by hand is shown to the user before the go is used |
| **L4** | Low | Rows that still pass `approval_problems`: "APPROVED (USER STANDING APPROVAL, P-214)", "(conditional)", "IN PRINCIPLE", "APPROVED unless ..."; and a row without a status cell that says "approved" anywhere. A withdrawal written as a new row with its own number is not seen. `s1_compile.sh` does not ask for the last cell, although the status file says it is the same rule | `d53_common.py:127-128`, `s1_compile.sh:122-125` | ask for "APPROVED (USER DECISION yyyy-mm-dd)", as `g6_go.py` does; write down that a withdrawal is made in the row itself. **The user decides whether P-214 is enough for a machine run** |
| **L5** | Low | The status file's list "not walked for real" is too short. Also made up in the walk: the code hashes, the pose check (always "no failure"), the G4 clean-tree check, the go rule's limits (99 failures allowed), `PLANNED` (empty) and the worker process | `V31_CODE_STATUS.md`, `test_d53_whole_path.py:112-140` | add them to the sentence |

## The seven questions

1. **Start after the freeze.** Refused, tested: before `G6_FROZEN`, without the result of the go rule, without announcement, with changed code. By reading only: the approval row must quote the SHA-256 of the list, and the G4 pin must fit. Open: L1.
2. **Pin of the re-run.** It cannot be borrowed. The one-solve list is computed again from the pinned list; another solve, setting, base list or a "smoke" copy gives NOT_REPRODUCED (four cases).
3. **Verdict of stage S.** Refused: stale, replaced, edited, foreign, provisional, written before the re-run, INVALID, or with a changed log line. A later copy does not spoil the re-run of stage R. `FACT`: a hand-made verdict **with a hand-made log line** is accepted.
   The chain shows that it was written, not that it is true. Somebody who can write the registry could do this; it stays visible, and anybody can compute stage S again from its folder. No repair needed, but "checked and not trusted" in the code says a little too much.
4. **Second re-run.** At most one, for the same solve, declared before it begins. A refused start runs nothing, so nothing can be learned from it. A wrong cause or a real difference in the first re-run is refused.
5. **Rows.** Of the 100 rows on `main` whose last cell says APPROVED, 63 would pass and 37 would be refused, mostly for "open", "proposal" or "pending" in the text. This costs nothing: the refusal names the word, and a short row with a new number solves it. Loose rows: L4.
6. **Ending a solve by hand.** It cannot hide a solve: it stands in every verdict as "unproven" and failed, and two such cases ask for a cause analysis. It can lower the number of failures in the go rule (L3).
7. **The walk.** The command lines, the registry, git and push, the announcement, the go file, the handing on of the verdict and the comparison of the re-run are real. It proves that the commands fit together. It proves nothing about a real solve (L5).

**The changes to my test file were fair:** two marks removed because the tests pass, one mark added to a test that recorded a defect now repaired. No assertion was changed.

## Overall judgement

**Ready to wait for G4 and G5:** the plan (draft r9), the runner, the interruption rule, the go rule, both scorers, the re-run, the verdicts and the hand-over between the stages. L1 should be done now, because it is one line in pinned code; L2 to L5 can go with it.

**Not ready, and known:** the camera route, the command that builds the registered lists, the compile launcher for the other seeds, the two decisions of the user (G-32, G-9), and everything only a real tour can show.

**Another round now is not worth it.** The findings of this round cost time or concern wording; none could produce a false pass. The camera route will change the code anyway. The next useful checks are the machine checks with seed 52010 and the one review of the
final code that the draft already plans (§10 step 4). L1 needs only the author's own test: my strict expected failures turn red when it is repaired.

## Tests, exact counts

One process at a time, `nice -n 15`, at least 11,462 MB available. Mine: `test_d53_review_last_check.py` 26 passed, 4 expected failures (L1 three, L2 one); `test_d49_review_planned_code.py` 22 passed, 3 expected failures. The author's: whole path and trial list 28,
planned code 31, go and `s1_compile` 82, futility and interruptions 57, re-run 39. **Together 285 passed, 7 expected failures, 0 failed.** My first two runs had three failures and one failure; all came from mistakes in my own new tests, now corrected.

## Not checked

The author's total of 940 (I ran 8 of his files and mine); `test_d49_review_v31_code.py` and `test_d59_loop.py`, by order; a real start, compile or signal; the real approval and pin gate together with the walk; PR3.
