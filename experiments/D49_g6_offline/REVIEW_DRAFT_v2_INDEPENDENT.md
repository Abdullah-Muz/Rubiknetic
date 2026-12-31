# Independent review of the G6 pre-registration draft v2 (revision v2.1) (UNSCORED; REVIEW DRAFT)

Reviewer: independent; wrote none of the reviewed material. Date: 2026-12-22 (UTC). Reviewed: branch
`g6-offline-tools` at `dc60a69d`, `PHASE_6_G6_PREREGISTRATION_DRAFT_v2.md` ("v2", cited as `v2:line`), with the
recommendations, register, one-pager, STATUS, S1 plan, executor-integration, c1 planning and reliability documents.
Gate text and decision log read from `main`. PR3 was running; nothing under its `run/` or `logs/` was read except a
`test -e` on `PILOT_DONE` (absent). No simulation, compile, replay or test run.

**Earlier reviews.** v2 as a whole had no independent review. The two v1 reviews, the P-202 / P-204 review and the two
G-24 (iv) b reviews cover v1 and parts of the code; their closed findings are not repeated.

Labels: `FACT` (file, code or arithmetic on committed records), `INFERENCE`, `PROPOSAL`. Every solve projection is
`INFERENCE` and assumes independent operations with one rate. Arithmetic: `review_tests/recompute_review_v2.py`, which
imports nothing from D49, E9 or `rubiknetic` and uses its own thresholds.

## Verdict: WITH CHANGES

v2 is an honest draft and its bookkeeping is sound. It is **not ready to freeze**, and a full pass under it would not
close G6; the draft says the second part itself (`v2:348-354`). N1 and N2 should be settled first, because N2 may need
something added before the **G4** freeze.

| Id | Severity | Finding |
|---|---|---|
| N1 | High | The plan has no route to a G6 sign-off, yet its registered blocks cost about 10 to 21 machine-days |
| N2 | High | The solved state rests on one reading, and the stored data cannot re-derive it |
| N3 | High | As written, no G6 stage may start while the user's other project runs |
| N4 | Medium | The stop lines let stage R start at rates where it is nearly hopeless |
| N5 | Medium | The reliability basis is given for the wrong moment, and the unconditional chance is missing |
| N6 | Medium | Slow hosts turn into failed solves through the compute cap |
| N7 | Medium | An interrupted solve can be re-run up to five times and still count as "uninterrupted" |
| N8 | Medium | PR3 INCOMPLETE and a failed G4 scored run are not covered |
| N9 | Medium | Machine time is understated and never totalled |
| N10 | Medium | S2 tests almost nothing; the stage-R compile check was dropped |
| N11 | Low | Contradictions and stale text |

## 1. Does a pass establish each checklist item?

| G6 item | Established by a full pass? | Needs G5? |
|---|---|---|
| 1 legal scrambles, independent oracle | Yes: X recomputed from the draw, two cube models, re-scorer's own model | no |
| 2 observes, plans, executes by contact | **No** for "observes" (stated). Planning and contact execution: yes | **yes** |
| 3 everything traced | Mostly; the final cube state is a stored label, not data (N2) | no |
| 4 one uninterrupted, independently verified solve | Only as "colour-solved (recoloured start)"; "uninterrupted" is weak (N7), "independently" is weak (N2) | not as worded |
| 5 registered distribution | Yes, as k/N per stage | no |
| Pass line | **No** (stated, G-31) | in practice yes |

- **A system that never observes the cube passes every hypothesis H1-H8** (`FACT`). The draft discloses this.
- **A system that always aborts does not pass H1**, but it satisfies H3, H4, H5 and H8 and gets a REPORTED verdict with
  k = 0. G-29 then stops stage R. The draft has no table saying which box may be ticked for which k_S and k_R; for
  example, stage S 3/10 with stage R 0/30. `PROPOSAL`: add one.
- **A system that quietly restarts** is caught if it leaves a trace. A restart after an interruption is allowed (N7).

### N1 (High): no route to sign-off

`FACT`: `v2:353-354` says G6 cannot be signed off on this design alone; `v2:199` leaves the gate text unchanged. No section
says what would close the gate, and the outline's stage S4 "camera in the loop" does not appear in v2.
`INFERENCE`: adding G5 later does not repair it. With on-paper recolouring the camera would see a solved cube at the
start and a scrambled one at the end, so item 2 would still fail. The registered blocks would have to be run again.

`PROPOSAL` (options for the user):
- **(a)** Paint X on the simulated stickers when the model is built, as episode setup, instead of relabelling on paper.
  A camera would then see a scrambled cube that ends with one colour per face. `v2:343-344` already assumes the pieces are
  identical apart from colour, so contact would be unchanged. I did not check how the model carries sticker colours.
- **(b)** Keep the design, but run only stage S and a few stage-R solves before G5, and hold the registered stage R until
  a design exists that could close the gate.
- **(c)** Accept the cost for a partial result, and say so in the run-approval row.

### N2 (High): the solved state is one stored reading

`FACT`:
- `final_observed_state`, `state_matches_expected` and each turn's `observed_state` are written by the executor module
  `seq_tour.py` (lines 998, 1198-1206) from one `ro.observe(d)` reading.
- All three colour paths and both scorers start from those labels (`v2:183`, H4). The re-scorer reads no array.
- The stored trace has the core position only (`handoff.py:182-186`), and `phase_end_core_pose` is the core pose. No
  record or array holds the 26 other pieces' poses.

So nobody can recompute the final cube state from the published data, and a fault in that reading is invisible to both
scorers and to the bitwise re-run. The draft states "one oracle reading" but not that the raw poses are not kept.
`PROPOSAL`: store all piece poses at t0, after each turn and at the end, and let the re-scorer derive the state with its
own code. The executor is frozen with G4, so **decide before the G4 freeze** whether this is an audit-only record field
or a G6-side wrapper; a change under the controller paths would void PR3 as the pilot of record (P-210 (2)).

**Simulator state to the planner:** no forbidden route found (`FACT`, code read). The planner runs offline from the
solution, the executor call takes only seed, hold and plan (`seq_tour_adapter.py:140`), and stops use robot signals
(P-181 R1). The start state is simulator truth, disclosed.

## 2. Statistics

**Counts** (`FACT`, my own thresholds on the committed records): PR2 265 operations, 3 failing turns and 1 safe stop;
c1 141 operations, 30 turns, **0** failures, 0 retries; straddle 124 operations, 4 failures. This agrees with the draft. My
script does not re-judge the handoff-pose criterion.

| Basis | Rate, 95 % interval | Solve success, L_s = 10 (50.4 ops) | Solve success, random state (99.4 ops) |
|---|---|---|---|
| PR2, all holds, 4/265 | 1.51 % [0.41, 3.82] | 46.5 % [14.2, 81.2] | 22.2 % [2.1, 66.3] |
| PR2, c1, 0/141 | 0 % [0, 2.58]; one-sided 2.10 % | [26.9, 100]; one-sided ≥ 34.4 % | [7.5, 100]; one-sided ≥ 12.2 % |
| After a PR3 pass, 0/282 | one-sided 1.06 % | ≥ 58.6 % | ≥ 34.9 % |
| **After G4 sign-off, PR3 and 20 clean scored tours, 0/846** | one-sided 0.35 % | ≥ 83.7 % | ≥ 70.4 % |

The draft's table (`v2:499-508`) reproduces. The first, second and third rows are in it; the fourth is not.

### N5 (Medium): right numbers, wrong moment

- G6 cannot start after a PR3 pass; it starts after sign-off, which also needs 20 clean scored c1 tours (P-211 (a)). The
  relevant row is the fourth one. The draft's figures are therefore pessimistic once G6 is allowed to run.
- They are silent on whether G6 runs at all. `INFERENCE`, from PR2's c1 data, uniform / Jeffreys prior: PR3 passes
  **33 / 58 %**; PR3 and 20 clean scored tours pass **14 / 38 %** (P-211 (c) gives 11-13 % with the fault tours). "At
  least one stage-R solve", counted from today, is the same 14 / 38 %: almost all the risk is in G4. Once signed off,
  at least one pass in 30 stage-R solves is above 99 % under the model.
- 14/14 random-state solves, given sign-off: about 42 / 65 %, not the 17-41 % of `v2:537`.
- **Missing disclosure:** in D10, with an older controller, c1 was the *worse* hold: 4/64 against 2/52
  (`RELIABILITY_UPDATE_PR2_FINAL.md:112`). v2 gives D10 by operation type only (`v2:140-142`). State it beside 0/141.
- **Margins.** The 30 clean c1 turns in PR2 reach 1.56° of core rotation against a limit of 2.0° (mean 0.75, s.d. 0.46).
  A fitted tail gives 0.3 % (normal) to 1.8 % (gamma) per turn above the limit, so 20 turns all pass with 94 % to 70 %.
  This is a rough, post hoc fit, but it uses data the 0/141 count discards, and it points the pessimistic way.

**Honesty about "at least one solve" and 100 trials.** Good on ranges and on "no rate claim". The 100-trial figure is a
target only, correctly. At mid-range the 95 % interval is about ± 19 points for 30 solves and ± 10 for 100.

**Where the plan becomes pointless** (`INFERENCE`, 30 random-state solves):

| True rate per operation | Expected passes in 30 | P(at least one) | Length at which one solve has a 10 % chance |
|---|---|---|---|
| 1.51 % | 6.6 | > 99 % | 151 ops |
| 2.10 % | 3.7 | 98 % | 108 ops |
| 3.82 % | 0.6 | 48 % | 59 ops |
| 5.17 % (D10) | 0.2 | 15 % | 43 ops |

Below about 2 % per operation both stages make sense. Near 4 % stage R (about 100 operations) is pointless and only
stage S is worth running. Longer tours than 32 operations have never been run, so any effect that grows with length is
outside all of these numbers.

### N4 (Medium): the stop lines do not protect stage R

- The S1 line (`v2:262-267`) allows continuing up to 4.53 %. At that rate a stage-R solve succeeds 1 % of the time and 30 give
  0.3 passes. If the true rate is D10's 5.17 %, the line stops the pilot only 66 % of the time (at 150 operations; a
  failed solve ends early, so real power is lower).
- G-29 (at least one stage-S pass) stops stage R with probability 22 % at 3.82 % and 48 % at 5.17 %. The draft says it guards only
  against a broken executor (`v2:541`). That is true, and nothing else guards 8 to 16 days of machine time.
- `PROPOSAL`: before the freeze, add a stop inside stage R: end it if the first 10 solves all fail. The rest then count
  as failures (G-27), so it cannot raise a rate. It would stop wrongly 8 % of the time at 1.51 % and 27 % at 2.10 %, and
  saves about 5 to 10 days. Also require one passing stage-R preparation solve (S3b) before stage R is registered.

## 3. Machine time

`FACT`: the ten PR2 tours took 22.7 h of wall time for 4,988 simulated seconds: speed 0.0610, range 0.048-0.074. **No PR2
tour reached the draft's "quiet" 0.0837.** The simulated-time model holds (recorded / predicted 0.91-1.07 over 11 complete
tours). `INFERENCE`, at one process; the last two columns are the quiet speed divided by 1.3 and 1.9:

| Stage | Quiet | PR2 average | × 1.3 | × 1.9 |
|---|---|---|---|---|
| One solve, stage S / stage R | 3.3 / 6.4 h | 4.5 / 8.8 h | 4.2 / 8.4 h | 6.2 / 12.2 h |
| S1 part 2: 3 solves + re-run | 13 h | 18 h | 17 h | 25 h |
| S3b, one stage-R solve | 6 h | 9 h | 8 h | 12 h |
| Block P, 3-5 stage-S solves | 10-16 h | 13-22 h | 13-21 h | 19-31 h |
| Stage S, 10-20 solves + re-run | 36-68 h | 49-94 h | 47-89 h | 68-130 h |
| Stage R, 30 solves + re-run | 8.3 d | 11.4 d | 10.8 d | 15.8 d |
| Stage R, 100 solves + re-run | 27 d | 37 d | 35 d | 51 d |
| **All stages, smallest sizes, R = 30** | **11 d** | **15 d** | **14 d** | **21 d** |

Compile, in addition: 10 prepared plans 3.4-4.5 CPU-h; stage S 3.4-9.0; stage R (30) 20-27; 100 plans 67-89.

- **Feasible on one laptop:** everything through stage S. Stage R with 30 solves is possible but takes 1 to 2 weeks without a
  break. **100 solves (4 to 7 weeks) is not realistic** at one process, and scored mode allows only one.
- **Cheapest stage that would stop the project first:** PR3, already paid for. After it, the S1 compile (about 1.3 to 3.2 h on
  three workers); but all recent plans compiled, so it rarely stops anything. The first stage with real stopping power is
  **one stage-S solve plus its bitwise re-run, about 7 to 12 h**: it tests length, memory and determinism together.

### N9 (Medium): the draft never adds this up

The draft's "busy" speed (0.057) equals 1.47 times slower, so its 11.8 / 39 days (`v2:458-459`) miss the 1.9 case. The
registered plans' compile time (23 to 36 CPU-h for both stages) has no cap: G-11 caps only S1. Block P does not say which
stage it runs. `PROPOSAL`: add one total table and a compile cap.

### N3 (High): the one-job rule blocks every stage today

`FACT`: P-201 (3) allows one MuJoCo job at a time. P-218 lifts it **for PR3 only**. The user will not stop the other project
(P-218). S1 plan rule S-8 (`S1_PILOT_PLAN.md:89`) says the runner is not started if any other MuJoCo job runs, while
the code only looks for this project's own script names (`g6_compile.py:347`, `s1_compile.sh` R4). Text and code differ,
and by the text nothing can start. `PROPOSAL`: a G6 row like P-218, with the slowdown it assumes and the memory gate.

### N6 (Medium): a slow host creates failures

`FACT`: the runner stops before a trial whose **busy** estimate would cross the cap (`v2:470`), and trials never begun then
count as failures (`v2:434-436`). `INFERENCE`: a cap sized for 30 stage-R solves at the busy speed lets only 23 start at
1.9 times slower; 7 solves would be recorded as failures because the laptop was shared. This never flatters the result,
but it mixes host load into a robot success rate. `PROPOSAL`: size the cap at the slowest accepted speed, and always
report k over trials begun beside k/N.

### N10 (Medium): S2 and the missing long compile

`FACT`: S2 runs about 12 operations through the `seq_tour.py` command line. Every complete PR2 tour already ran 22 to 32
operations through that code, and the command line bypasses the G6 adapter, so `G6_RECOMMENDATIONS_2026-12-22.md:354`
("checks plan, adapter and record") is wrong about the adapter. The outline ran S2 on a stage-R plan and compiled
stage-R plans in S1; v2 uses a stage-S plan and compiles stage S only. The first 100-operation compile would come late.
`PROPOSAL`: drop S2 or make it a prefix longer than 32 operations, and add 2 stage-R compiles to S1 (about 1.3 to
1.8 CPU-h, inside the 9 CPU-h cap).

## 4. Denominator and failure taxonomy

Sound (`FACT`, code read): each registered trial is counted exactly once or the verdict is INVALID; trials without a record and
never-started trials are failures; memory, load and harness failures keep a label; repeat attempts over one list are
INVALID and listed; an INVALID run still lists its failed trials. I found no way for a failure to vanish inside one list.

### N7 (Medium): restarts

`FACT`: `v2:563` says "a begun trial without a record is a failed solve". That holds only once the run has ended. On a resume,
`g6_exec.execute` runs the trial again from t0 (docstring, "re-run from t0 at the next start"; `todo` = trials without a
record), up to 6 starts. A pass on the sixth start counts in k/N and in H1. Attempts are listed for H1 passes; k/N has
no separate count. If solves are deterministic a restart cannot change the outcome, but determinism at this length is
an `ASSUMPTION` (`v2:656`), and running out of memory is more likely in long solves.
`PROPOSAL`: correct §7.3; report k on first attempts beside k; allow the item 4 claim only for a solve that passed on its
first attempt.

**Across lists.** Repeats are policed per registered list. The draft should also say that any later block with fresh seeds
is reported together with every earlier block, and that all preparation solves (S1, S3, P) are reported with their
k, whatever the outcome.

**Rule G-24 (iv) b** (checked only for how it is stated): §7.6 (`v2:603-617`) states it as reviewed twice, with C1-C3
built and off until a decision-log row; the code agrees (`g6_rerun.py:110`, `"rerun_required"`). Five other places are
stale and still say a review is pending: `v2:60`, `v2:432`, `v2:601`, `v2:714`, `v2:765`. While it is off, a selected stage-S trial
without a record leaves stage S non-final for good, which also blocks stage R (G-29 needs a FINAL verdict). The switch
must therefore be settled before the freeze.

## 5. What each PR3 outcome does

| PR3 | In the draft? | Effect |
|---|---|---|
| PASS | yes (`v2:775`, §10 item 9) | G4 freeze, then the 20 + 10 scored tours, sign-off, G-9 / G-33, the S1 row |
| FAIL | yes (`v2:775`, P-210 (2)) | the draft stops; the scope returns to the user |
| UNDECIDABLE / INCOMPLETE | **no**, only in the register (U-5) | by P-210 (2) the same as FAIL unless the user resumes it |

**N8 (Medium).** Add the INCOMPLETE line, and add the case the draft never mentions: PR3 passes but the G4 **scored** run fails.
From today's data, given a PR3 pass, that has a 57 % (uniform) or 35 % (Jeffreys) chance. Say also that the 4.53 %
line stays fixed whatever PR3 shows; that is in `v2:264-265` already, so only an outcome table is missing.

## 6. Seeds

`FACT`, documents, lists and a text search of branches: no overlap found. G6 52000-52999 with draws 752000-757999; G4 PR2 / PR3 / reserve
28151-28199; G4 scored 33000-33999; G5 development 34700-34739; G5 draft v2.1 54000-55999. G5 and the G4 option-A tools both exclude
52000-52999. **Gap (Low):** the registry lists only 52000-52099 (`seed_audit.py:158`); the pilot and registered blocks
52100-52999 are protected by P-215 alone, as the G5 review also noted. `PROPOSAL`: reserve the whole block now. S2 would
re-use one spent G4 development seed, which is disclosed. The search did not finish on every remote branch.

## 7. N11 (Low): contradictions and stale text

1. **G5 against G6.** The verdict text says "the executor receives X and its solution" (`v2:350`, `recolour.py:66`). The
   adapter never passes X, and G5 draft v2.1 §2.5 requires that runtime code never gets X. Correct the G6 sentence and
   adopt the G5 rule.
2. **S1 launcher.** `v2:702` relies on "refuses before `PILOT_DONE`", but `s1_compile.sh:64` tests the **PR2** marker, which
   exists. That guard no longer protects anything; the approval row still does. Point it at the G4 sign-off.
3. `v2:621` and `v2:594` cite `g6_rerun.py:91` and `:92`; §13 correctly has 97 and 98.
4. `G6_FOR_THE_USER.md` calls G-24 (iv) "still open" in its decision table and "P-215" elsewhere, and still leads with
   D10's 0.5 % success figure.
5. The draft agrees with P-202, P-204, P-205, P-208 to P-212 and P-215 wherever I compared them. P-217 and P-218 are
   later than its text and are not reflected (N3).

## 8. Decisions for the user

1. N1: paint the scramble on the model, wait for G5, or accept a result that cannot close G6.
2. N2: whether piece poses are recorded, before the G4 freeze.
3. N3: whether G6 may run beside the other project.
4. N4: the stop inside stage R; and N_R = 30 or fewer.
5. Switching on G-24 (iv) b.

## 9. Not checked

- PR3 data; the G4 scored list; anything needing a simulation, compile or replay; the test suites.
- The handoff-pose criterion in my recount, and whether sticker colours can be set in the model (N1 a).
- Whether 50 to 100 operations re-run bit for bit, and memory at that length: nobody has data.

Reproduce (one process, a few seconds): extract the PR2 records from `main` and the D10 records to two folders, then
`python -B review_tests/recompute_review_v2.py --pr2 DIR --d10 DIR --study results/cost_aware_solve_study_2026-12-20.json`.
