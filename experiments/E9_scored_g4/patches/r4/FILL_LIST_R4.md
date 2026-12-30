# What the pre-registration still needs, with round 4 as the round of record

2026-12-30. **PROPOSAL: a list for whoever writes the text on the review branch. Nothing is filled in anywhere.** Line numbers: `PREREG_REV3_CANDIDATE.md` in the finished trial state (`apply_r4.sh`, `9e3f5e2a`). Short forms: **R** = `experiments/D36_pilot_report/results/pr4_pilot_final.json`, **G** = `experiments/E9_scored_g4/pilot_r4/`. `FACT` unless marked.

## 1. Filled by the program: 11 of 11

`fill_rev3_pilot.py R --out NEW.md` was tried on a copy; run state COMPLETE, no place left over.

| Key | Line | Value |
|---|---|---|
| `run_summary` | 203, 282 | 10 of 10 records and tours; smoke status PASS; no failure |
| `starts` | 282 | 1: 2026-12-28T09:07:44Z; 2: 2026-12-28T11:09:43Z; both at `15f7ade` |
| `rank8_stand` | 402 | 0 rank-8 carries, 0 stand contacts outside carries |
| `d8` | 926 | 166 handoffs: 166 PASS; largest 0.239 mm and 0.73 deg |
| `carry` | 963 | 47 carries; 1.004 to 1.847 mm; drift after a carry at most 0.047 mm (trigger 0.10): 0 |
| `wall` | 1088 | 108 to 128 minutes per tour, 19.7 hours |
| `frozen_checks` | 1342 | 87 frozen paths, no difference, no refusal |
| `online_fires` | 1519 | 0 retries, 0 R2, 0 jam stops over 60 turns, 0 safe stops |
| `kill_resume` | 1883 | s28173 reconciled at start 2, not flown again |
| `d31_rows` | 2064 | turns 0 of 60, handoffs and carries as in R |

## 2. Filled by hand, numbers

| Place | Value | Source |
|---|---|---|
| commit of the pilot results (204, 282, 1881) | `a731b61d` | `git log -- G/run/results` |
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
| N-R3-7, four-arm replay (2042) | "had not run at the freeze" | no row and no result found |
| gap result of the scored plans; draws replaced; scored list | **not there yet** | after the scored compile |
| `--rmax` of the seed search (690); freeze commit; dates | **not there yet** | at the freeze |

## 3. Commits that changed a frozen path after a pilot (353)

By the registered rule, `git log 2276c24..FREEZE -- <frozen paths>`; without merges on `main` `c1bdcc58`:

| Commit | Row | Can it raise the chance to pass? (`INFERENCE`) |
|---|---|---|
| `1c72db67` one-layer grips only | P-211, P-212 | yes; said so in P-211 |
| `3446904e` aiming, way 4, log of the turns, both judges | P-277, P-288 | yes; made for that |
| `1f773d88` judges stricter | P-277 | no |
| `4a097dc2` TF5, cube still touching at the end | P-295 | **yes** |
| the freeze's own (steps 1 to 5 of `APPLY_ORDER_R4.md`) | P-202, P-204, P-206, P-217, P-278 | no: reasons, checks and the plan rule; the rule for touching plans replaces a draw that would fail |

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
| still to be written | gap programs' checksum; fifth test process; compute cap; interruptions; stored states (P-214); freeze |

**The other open "DECISION_LOG row" places.** 625, 641, 689, 699, 869, 1052, 1095, 1211, 1439, 1787, 2074, `run.py` 242, `verdict.py` four times, `seed_search_ack.json`: `INFERENCE`: all belong to the set of `G4_FREEZE_EDITS_PROPOSAL.md` (E1C, E2A, E6A, E78A, E9A, R29A to R38A), approved by **P-202 (2)**; the freeze row names them one by one. 671 (at most one replaced draw): E10A, P-202 (2), and P-278. 348, 1053 (F1, F3): R32A, R34A, the same. 2085: P-188 with P-210 (3), and today P-290.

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

**D-3 (§0.15, l. 406; §10 item 11, l. 1908; §12 item 17, l. 2085; §2's file watcher).** The text puts D-3 before the freeze and has two places for its result; after P-290 they cannot be filled. `PROPOSAL`, to be shown to the user:

> §0.15 and §10 item 11: "The five planned-fault tours (28135 TF1, 28137 TF2, 28139 TF3, 28141 TF4, 28143 TF5; all c1) are flown **after** the freeze and before the scored run, at the frozen code (P-290, which changes the order of P-188 D-3). They had not been flown when this text was frozen. Their result stands in the decision log and in the G4 report, whatever it is. It changes no rule, no limit and no criterion of this text."
>
> §12 item 17: "Until then no fault tour has been flown with today's robot. The planned-fault tours fly one tour per fault, after the freeze; five of five would still fit a failure rate of up to 45 % per tour."
>
> §2: "The test that watches which files a real worker opens was to ride on these tours; it was not built. The test without a worker stays."

What follows if one of the five fails is not decided (question 4 in `FREEZE_READINESS_R4.md`); the text must not promise anything there.
