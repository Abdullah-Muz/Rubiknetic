# What the pre-registration still needs, with round 4 as the round of record

2026-12-30. **Used: every value and text below is in `PREREG_TEXT_R4_DRAFT.md`, made by `make_prereg_text.py`, which also lists what is still open. This page stays as the source of the numbers; where it says that something waits for the user, P-300 has answered it.** Line numbers: `PREREG_REV3_CANDIDATE.md` in the finished trial state (`apply_r4.sh` on `main` `59699025`), before anything is filled in. Revised after the second reader's points 4 to 6 and his closing check. Short forms: **R** = `experiments/D36_pilot_report/results/pr4_pilot_final.json`, **G** = `experiments/E9_scored_g4/pilot_r4/`. `FACT` unless marked.

## 1. Filled by the program: 11 of 11

`fill_rev3_pilot.py R --out NEW.md` was tried on a copy; run state COMPLETE, no place left over.

| Key | Line | Value |
|---|---|---|
| `run_summary` | 201, 280 | 10 of 10 records and tours; smoke status PASS; no failure |
| `starts` | 282 | 1: 2026-12-28T09:07:44Z; 2: 2026-12-28T11:09:43Z; both at `15f7ade` |
| `rank8_stand` | 398 | 0 rank-8 carries, 0 stand contacts outside carries |
| `d8` | 922 | 166 handoffs: 166 PASS; largest 0.239 mm and 0.73 deg |
| `carry` | 959 | 47 carries; 1.004 to 1.847 mm; drift after a carry at most 0.047 mm (trigger 0.10): 0 |
| `wall` | 1084 | 108 to 128 minutes per tour, 19.7 hours |
| `frozen_checks` | 1338 | 87 frozen paths, no difference, no refusal |
| `online_fires` | 1515 | 0 retries, 0 R2, 0 jam stops over 60 turns, 0 safe stops |
| `kill_resume` | 1879 | s28173 reconciled at start 2, not flown again |
| `d31_rows` | 2060 | turns 0 of 60, handoffs and carries as in R |

## 2. Filled by hand, numbers

| Place | Value | Source |
|---|---|---|
| commit of the pilot results (203, 283, 1881) | `a731b61d` | `git log -- G/run/results` |
| base of the zero-difference check (1847) | `15f7ade005b271921b171b90ddaba53b8ac4451c` | G`logs/HEAD_at_launch.txt` |
| `pilot-of-record seeds` (763) | 28173 to 28182, draws 528173 to 528182, all c1; no draw replaced; releases over the edge 20 of 83 (24.1 %) | G`plan_check.json` (`totals`), G`trials.json` |
| tours and handoffs (2076) | 10 tours, 166 judged handoffs | R |
| `c2c_d42_fires` (1517) | 83 releases (20 over the edge); looked at twice 2: s28176 handoff 13, s28179 handoff 9, both ok after 0.30 s; 0 drops; fingers' rule acted in 0; start guard 0 shifts, 0 stops; carry rule 0; "A empty" 0 | the program prints it from R |
| aiming (new text) | 27 half turns, all aimed; numbers sha256 `d2afdcef...`; largest twist 1.78 deg (limit 2), mean square 0.73 deg2 | `D28_g4_planner/aim_numbers.sha256`, `results/pr4_pilot_final_turns.json`, P-287 |
| "prevented a real false alarm: number in PR4" (`CLAIM_ROUND4.md`) | 0 | P-287 |
| failure rate that still fits | 0 to 31 % per tour (exact, two-sided 95 %) | R, `h_round2.counting` |
| `field_presence` (861) | all six D10 records have `online_decisions` as a list and `A7d_log` | read from the six records, 2026-12-30 |
| scored `min_free_mem_gb` | 2.0, unchanged: PR4 709 MB, PR3 751, PR2 727 | R `c_resources`; `pr3_pilot_final_v8_mem_threshold.json` |
| self-check record | `PR4/s28173`; `G4_SELFCHECK_RESULTS=`G`run/results` (tried: key derived, record found) | G`run/results/LEDGER.txt` |
| D45 (476) | 20 trials, 10 drops, all stopped; one-layer early release: the check alone saw 0 of 5, the watch stopped 5 of 5; arm B too short: no drop. **"NEEDS THE WATCH" must be said** | `experiments/D45_drop_injection/RESULT_STAGE0_2026-12-30.md`, commit `dbad8334`, P-294 |
| recorder commit (1279 and 1319; only with RW7) | `e01518be` (`tools/scored_run_recorder.py`, `tools/check_lost_tour_reruns.py`; with the merge of `g4-freeze-r3`, its merge commit) | `git log -1 -- tools/scored_run_recorder.py` |
| N-R3-7, four-arm replay (2042) | "had not run at the freeze" | no row and no result found |
| gap result of the scored plans | 3,632 paths, 50 turned receives; 0 touch, 0 unmeasured, 0 out of reach, 0 below 5 mm; smallest 9.6 mm (carry, cube to stand, draw 533004); known fingertip 2.2 mm; 23 below the planner's limit (20 ways to the turn, 3 transits); sha256 `1b97864a1e1e77e3e561f85ffdf1e611ae827e42f382b78797db8664b915e1fd` (second measurement, every gap equal; the first is kept as `scored_g4_gaps_1.json`, `2e194078...`) | P-307, P-310; counted from the file |
| draws replaced | none: 30 needed, 30 first draws, share 0.0 | `scored_trials.json` `skipped_draws`; P-307 |
| scored list | sha256 `cc990053f9c203e4286caedfed27dd4a9c48cf145dbd27823300c5a25535a27d`, `7a1307bc` | the file; P-310 |
| scored plans | compiler commit `40235ea2`, 2026-12-31, 7.7 hours, 30 draws, `d384f228` | `compile_scored_g4_k8x568sg10_1.json` to `_6.json` (`runtime_s`, sum 27,679) |
| scored carries | joint 2 beyond 116 degrees in 6 of 153 carries, 5 of 30 tours, largest 120.0; joint 4 of arm A stays inside the sheet | block 5 of `RUN_CARD_PLANS_R4.md`, run again on 2026-12-31: the same |
| carries that the aiming counts as zero | 41 of 153; 34 of 50 angles by at most 0.14 degrees; at most 0.16 degrees more twist | `experiments/D69_g6_after_round4/SCORED_CARRIES_2026-12-31.md` |
| stored cube states | P-305 | the log |
| `--rmax` of the seed search (690); freeze commit; dates | **not there yet** | at the freeze |

## 3. What was changed after results were seen

**(a) `post_pilot_changes` (336), the most important place for honesty.** The registered rule: every row after the first D10 record (2026-12-12T07:28:38Z) that changes a controller path, a threshold or a criterion, with the result it followed. `PROPOSAL` for the text:

> "changed as follows, with the user's approval. **Robot:** carry fixes and a guard at the start of a carry (P-194, P-195, after D10: 2 of 6 passed); a second look of the drop check (P-198, after D10); arm A aims, and the drop check is more patient (P-277, P-281, P-288, after round 3 had passed; made to lower the very twist that is judged). **Scope:** one-layer grips only (P-211, after round 2: 7 of 10, all three failures with the other grip). **Criteria:** a planned-fault stop counts as in time while the cube still touches a finger at the end of a whole recording (P-295, P-296, after D45 trial A11 had shown a tour that would fail). **Rounds:** two were allowed at most, then three (P-209), then a fourth (P-277). **Limits of the judged quantities:** none was changed. **Plans:** a drawn tour that touches is replaced (P-278, before any scored plan existed)." *Added only if the user says yes:* going on after 120 hours; the rules for interruptions; replacing a tour with a target out of reach; Y3a, Y3b, Y6 (`after_yes/TEXTS.md`).

The list at 345 ("every DECISION_LOG entry that changes this text") needs the same rows one by one, with those of part 4.

**(b) `post_pilot_commits` (354).** Not written by hand any more: `python -B frozen_commits.py --repo STATE` makes the table from git over the 95 frozen paths and exits 1 if a commit has no judgement. Today 17 commits; run it again at the freeze commit. The first version of this page missed `c5edce06`, `11eb92d8`, `f984f1c4` and the eight of D64, and said "no" where it is "yes":

**What can raise the chance to pass:** one-layer grips (P-211); aiming and the patient drop check (P-277); the exception for planned faults (P-295); **replacing a drawn tour that touches** (P-278: flown as it is, it would very likely fail); and, each only after the user's yes, **going on after 120 hours** (stopped there, the run would be NOT PASSED) and replacing a tour with a target out of reach. RW7 works both ways: an interruption from outside is always resumed, but one crash of our own ends the run.

## 4. Rows the text must name

| Row | For |
|---|---|
| P-193, P-207 | D10 and PR2 failed |
| P-209, P-277 | three rounds at most, then a fourth |
| P-211, P-212 | c1 only; what round 3 was |
| P-222 to P-228 | round 3 passed under an exception; the two risks |
| P-256, P-271, P-275 | aiming tried: not decided, then less twist; what was left out |
| **P-282** | words of the pass sentence |
| **P-283** | today's angle table, a better rule for quarter turns known and not used |
| P-284, P-281, P-286 | what changed in the robot; round 4's rules |
| **P-287**, P-288, P-289 | round 4's result, its confirmation, on `main` |
| P-278 | plans that touch or come too close |
| P-290 | D45, freeze, D-3, scored run |
| P-292, P-293, **P-294** | D45 |
| **P-295, P-296** | the exception for TF5, made after a result was seen; narrower than its words |
| P-299, P-300, P-303, P-305 to P-307, P-310 | gap programs' checksum; cap, interruptions and the other rules; the words; stored states; the 30 scored plans |
| still to be written | the two more test processes (six instead of four, `LOG_ROWS_DRAFT_R4.md`); freeze |

**The other open "DECISION_LOG row" places.** 625, 641, 689, 699, 869, 1052, 1095, 1211, 1439, 1787, 2074, `run.py` (the comment behind the cap), `verdict.py` four times, `seed_search_ack.json`: `INFERENCE`: all belong to the set of `G4_FREEZE_EDITS_PROPOSAL.md` (E1C, E2A, E6A, E78A, E9A, R29A to R38A), approved by **P-202 (2)**; the freeze row names them one by one. 671 (at most one replaced draw): E10A, P-202 (2), and P-278. 348, 1053 (F1, F3): R32A, R34A, the same. 2085: P-188 with P-210 (3), and today P-290. **Two more in `run.py`, "cap row": P-300, rule 6** (not named here before). Command 4b of `FREEZE_PROCEDURE_R4.md` fills all eight.

## 5. Texts that are wrong today

The candidate names neither PR3's result nor PR4 nor aiming. The edits P1 to P13 of `FREEZE_COMMIT_EDITS.md` stay, read with round 4:

| Edit | Now |
|---|---|
| P1, P6, P10, P13 | round of record = round 4, `PR4`, `pilot_r4/`, seeds 28173 to 28182; round 3 follows as recorded result of its own, with its exception |
| P2, P9 | base `15f7ade0`; a change of the robot's program would void PR4 (P-210 (2)) |
| P3 | "Round 3 is the last (P-209)" becomes: called the last, and a fourth was allowed (P-277) |
| P4, P5, P7 | c1 for every trial, as planned there |
| P8 | rounds PR2, PR3 and PR4 do not count against the cap |
| P14 | memory: `max(PR2, PR3, PR4)`; source as in part 2 |
| E2 (runbook) | the memory value is read from a file that names round 3; make one for round 4 with `pr2_mem_threshold.py` |
| new item in §10 | "The controller was changed after PR3, for the quantity that is scored": text in `experiments/D67_g4_round4/CLAIM_ROUND4.md`, section 1 |
| §8, §4.1 | way 4: the robot looks again while arm B's fingers stand at a cube's width; the registered settings `A7d_fingers`, `aim` |
| §3.3 (3), (4), (6) | the rule of P-278, with turned targets |
| §12 | limits of round 4 as in P-287: no comparison without aiming; way 4 never acted |
| §12 item 7 (2036): "thinnest judged margins ... core rotation 1.389 deg" | wrong since round 3: **1.776 deg of 2.0** (PR4, s28181, turn t18, L2), next 1.708 (s28173, t14); round 3 had 1.751 and D10 1.817 (P-227). It is the thinnest margin of all |
| §12 item 10 (2048), §5.3 (954): "0.77-1.83 mm per carry; 2.71 mm over two" | round 4: up to **1.847 mm** per carry, **3.119 mm** over one holding stretch (R, `e_carry_slip.summary`) |
| wherever gaps are named | the gaps are those of the places the robot is sent to; what the arms miss them by (round 4: up to 0.95 mm at aimed turns, 1.7 mm at others, along x) is not in them |
| §3.4 (705): the scored list is "written at the freeze" | it is committed with its plans and gaps shortly **before** the freeze commit, and not changed by it (`FREEZE_PROCEDURE_R4.md`, steps 4 and 7) |

**D-3 (§0.15, l. 406; §9.1, D-3 a, l. 1610 to 1612 (on `main` 1465 to 1468); §10 item 11, l. 1908; §12 item 14, l. 2065 (on `main` 1883); §12 item 17, l. 2085; §2's file watcher, l. 553).** The text puts D-3 before the freeze and has two places for its result; after P-290 they cannot be filled. `PROPOSAL`, to be shown to the user:

> §0.15 and §10 item 11: "The five planned-fault tours (28135 TF1, 28137 TF2, 28139 TF3, 28141 TF4, 28143 TF5; all c1) are flown **after** the freeze and before the scored run, at the frozen code (P-290, which changes the order of P-188 D-3). They had not been flown when this text was frozen. Their result stands in the decision log and in the G4 report, whatever it is. It changes no rule, no limit and no criterion of this text."
>
> §12 item 17: "Until then no fault tour has been flown with today's robot. The planned-fault tours fly one tour per fault, after the freeze; five of five would still fit a failure rate of up to 45 % per tour."
>
> §9.1, D-3 a (it says "at the code to be frozen" and "after the D10 pilot, before the freeze"): "D-3 a (P-188, order changed by P-290): the five fault-kind tours, seeds 28135 TF1, 28137 TF2, 28139 TF3, 28141 TF4, 28143 TF5, plans compiled with the final allowed set, then `verdict.py --mode smoke`; **after the freeze commit, at the frozen code, before the scored run**, outside the P-187 #18 cap (§0.15, §2, §10 item 11, §12 item 14)."
>
> §12 item 14 (it names "the pre-freeze fault smoke run" as a place where the wait for memory is tested): "... and, if it waits, in the pilot of record; the fault tours fly after the freeze (P-290) and prove nothing for this text."
>
> §2: "The test that watches which files a real worker opens was to ride on these tours; it was not built. The test without a worker stays."

What follows if one of the five fails is not decided (question 4 in `FREEZE_READINESS_R4.md`); the text must not promise anything there.

## 5. The open places that are left, and the words to be used (2026-12-31)

Eleven marks, nine different ones. **Four of them ask for something "at the freeze commit", but they must be filled before that commit exists** (`fill_check.py` refuses it otherwise). So the text can only say what was done just before, or that the outcome stands in the log. **These words are used, with the values put in; if something came out otherwise, the words say what happened.**

| Mark | When | Words |
|---|---|---|
| STATUS | with the user's yes (step 12) | "IN FORCE since the freeze commit, which is the commit that brings row P-NNN" |
| FREEZE ROW | the same | "P-NNN, the user's yes of `<day>`; it came into the log with the freeze commit itself. The commit's number and the outcome of the tests at it stand in the row after it" |
| DATE (three times) | step 12 | the day |
| COMMIT LIST | step 12 | "Made by `frozen_commits.py` up to `<RB^>`, the last commit before the patches of the freeze; exit 0. What the freeze commit itself brings are the rows at the end." |
| PROVENANCE | after step 10 | "30 of 30 plans compiled again, byte for byte the same; all gaps measured again, the same; exit 0 on `<day>`" |
| SEED SEARCH | step 9 | "5; `<day>`; PASS; `<sha256>`" and, if there is one, every hit that was read by hand |
| ZERO DIFF | step 9 | "On `<day>`, with the patches of the freeze applied: none of the 45 controller paths differs." Command, before the commit: `git diff --cached --name-only 15f7ade0 -- <CONTROLLER_PATHS of tools/post_pilot_check.py>` prints nothing (`FACT`, tried on the trial state) |
| REGRESSION | **step 13, after the commit** | "Both run at the freeze commit (P-187 #14 a), so their outcome cannot stand here. It stands in the log, and no planned-fault tour and no scored tour starts before both have passed." No program holds a start back for this: steps 15 and 16 of the procedure have it as their condition (command 7) |
| REVIEWS | step 12 | the last reader of this text and his word |
