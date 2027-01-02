# README update draft after the PR2 result (2026-12-20)

> **Status note (2026-12-22, docs-status-sync):** superseded by `README_UPDATE_FINAL_2026-12-20.md` and then by the README on `main`. Its "second and last pre-freeze pilot" wording no longer holds: PR2 failed 7/10 (P-207); P-209 raised the pre-freeze round cap to 3 and PR3 (10 fresh tours, c1 one-layer receives only, 10 of 10 to pass) is the final round (P-209 to P-212); the replays are deferred until after PR3. **Update 2027-01-01:** rounds 3 and 4 passed 10 of 10 (unscored; round 3 only under an exception; P-223, P-287), and G4's rules and robot program are frozen (P-312). The scored run has not been flown; G4 is not passed.

> **DRAFT for the coordinator; not applied.** Exact replacement text for the sections of `main:README.md` (at
> `ddeab60`, identical to `41e2d56` for this file) that mention the G4 round-2 pilot (PR2). Apply to `main` only after
> review. Nothing here says G4 passed or that a scope option is chosen. Written on branch `g7-repro-guide`.
>
> Sources (the same as `docs/G7_TECH_REPORT_DRAFT.md` §4.4.3-4.4.5, commit `9ac2016`):
> - `d36:` the D36 report `experiments/D36_pilot_report/out_pr2_final/pr2_pilot_final.md` in the `g4-pr2-report`
>   worktree (HEAD `3399496`), **untracked, not committed**; SHA-256 `b3ee138decd88b49…` (`.json`
>   `25fffdc672720ca3…`);
> - `rca10:` branch `g4-pr2-rca` at `baeb035` (`experiments/D51_pr2_rca_t10/`, `docs/G4_SCOPE_DECISION_BRIEF_FILLED.md`);
> - `main:` `docs/DECISION_LOG.md`, `docs/G6_FEASIBILITY_AFTER_D10_2026-12-12.md` at `ddeab60`.
>
> Two conditions before applying (see "Checks before applying" at the end): the README must not link to the D36
> report or the RCA branch, which are not on `main`; and the sentence on the independent re-scoring stays out until
> its output is committed.

---

## 1. Status line (replaces `README.md:9`)

Old: `... G4 multi-move work in unscored development: second pre-freeze pilot cannot pass, root-cause analysis under way · No cube solve claimed**`

New (whole line):

```markdown
**Simulation research in progress · G1 cube physics passed · G2 two-arm contact turning passed (simulation) · G3 RL closed as a neutral comparison · G4 multi-move work in unscored development: second and last pre-freeze pilot failed (7 of 10 tours passed), scope decision pending · No cube solve claimed**
```

## 2. "Where each question stands": heading and rows 2 and 4 (replace `README.md:34`, `:39`, `:41`)

Heading (replaces `README.md:34`):

```markdown
### Where each question stands (2026-12-20, simulation only)
```

Row 2 (replaces `README.md:39`):

```markdown
| 2 | **Partly.** One fingertip design (30 × 30 mm flat stabiliser pad, 25 × 14 mm flat turner pad) is shown sufficient for holding the cube and turning one layer. Handoffs are not yet reliable enough: in the second pre-freeze pilot every one of 148 completed handoffs kept the cube within 1 mm / 2°, but one receive was rejected by a grip-width check, and three turns rotated the cube's core more than the 2° limit. The root-cause analysis points partly at the pads: two flat pads do not resist the cube twisting about the pad axis, so small offsets carry across handoffs. No comparison of different geometries has been made. | G2: 128/128 scored trials ([G2 report](experiments/E8_scored_g2/G2_REPORT.md)); G4 second pre-freeze pilot: 7 of 10 tours passed (unscored). |
```

Row 4 (replaces `README.md:41`):

```markdown
| 4 | **Open.** A planner exists, and unscored hints suggest the hold type matters: in the second pre-freeze pilot, "c1" holds passed 5 of 5 tours and "straddle" holds 2 of 5. An after-the-fact finding from the first six tours is that half turns rotate the cube core more; the check of it written down before the last four tours could not be decided (too few such turns). Ten tours are too few to conclude anything. A solution choice that minimises handoffs is planned (decision P-205), not built. | [D28 planner](experiments/D28_g4_planner/README.md): 1,000/1,000 random six-move sequences planned; G4 pilot records (unscored). |
```

## 3. Development phases table, Phase 4 row (replaces `README.md:67`)

```markdown
| **4 — Bimanual autonomy** | Task/motion planning, regrasp and handoff | Legal, coordinated multi-turn sequences and state continuity | **In progress** (since 2026-12-02): unscored; first pre-freeze pilot failed (2/6, 2026-12-12); fixes merged; second and last pilot round failed (7 of 10 tours passed against a 10-of-10 rule, 2026-12-18/20); root-cause analysis from the records done, replays not run; scope decision pending; pre-registration not in force; no scored result |
```

## 4. "Current status" heading (replaces `README.md:97`)

```markdown
## Current status (2026-12-20)
```

## 5. Second pre-freeze pilot, root-cause analysis and next step (replaces `README.md:184-204`, from "- **Second pre-freeze pilot" through "no replanning.")

```markdown
- **Second pre-freeze pilot failed (2026-12-18/20, negative result kept).** Ten unscored tours on fresh random
  sequences (seeds 28151–28160), with fresh plans that all passed an independent plan check. The pass rule, fixed
  before any result existed, was 10 of 10 tours. The owner chose to look at the first six results early (recorded in
  the decision log before reading; the pilot was not changed, and the first six results did not change at the end).
  **Final: 7 of 10 tours passed, so the round failed its rule.**
  - What held: all 56 turns matched the independent cube-state oracle; every tour that ran to the end (9 of 10) had
    the expected final cube state; all 148 completed handoffs kept the cube within 1 mm / 2° (largest 0.34 mm /
    0.60°); no false drop alarm and no cube lost in 50 carries; a deliberate kill-and-resume of the runner worked.
  - What failed: three tours, all with the "straddle" hold (arm A holding across two layers); the five "c1" tours
    all passed. In each failing tour one turn reached the correct state but rotated the cube's core more than the
    2.0° limit (2.2°, 2.2° and 2.3°). In one of them the turned layer also drifted 1.4° (limit 1.0°); another then
    stopped safely at a handoff when arm B's grip-width check rejected the receive.
  - Operation failures: 4 of 265 (1.5 %, 95 % interval 0.4–3.8 %), against 5.2 % in the first pilot; only one of
    the four ended a tour.
- **Root-cause analysis (from records only, all ten tours).** It points to small orientation offsets carried across
  handoffs, to the type of move, and to the grip-width check never having been calibrated for straddle holds. An
  independent review found that part of the first evidence was a statistical artefact; the analysis was revised.
  Seven predictions written down before the last four tours were read either held or could not be decided; the two
  that would tell the leading causes apart could not be decided, because the last four tours had too few of the
  relevant turns. No cause is established. Replays that would separate the causes are prepared and not run.
- **Next:** this was the last pilot round the decision log allows before the pre-registration freeze, so the owner
  now chooses the scope (for example fix and re-pilot, c1 holds only, a pass rate with a confidence bound fixed in
  advance, a revised check in a new pre-registration, or stop G4 and keep the negative result). No option is chosen
  yet. The G4 [pre-registration](experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md) is a draft, not frozen or in force.
  Limits so far: only arm A holds for turns and only arm B turns (no turner/stabiliser swap); no replanning.
```

Optional sentence, **only after the re-judge output is committed** (insert after "so the round failed its rule."):

```markdown
  An independent re-scoring from the records agreed on all ten tours.
```

## 6. "Not yet done" (replaces `README.md:217-221`)

```markdown
**Not yet done:** any scored G4 run, camera-based state (Phase 5), complete solves (Phase 6) and the evaluation
release (Phase 7). No autonomous cube solve is claimed. A
[feasibility estimate](docs/G6_FEASIBILITY_AFTER_D10_2026-12-12.md) shows why: a complete solve needs about 100 robot
operations, and for an 80 % solve rate the per-operation failure rate would have to fall about 23-fold from the first
pilot's 5.2 % (about 7-fold from the second pilot's 1.5 %).
```

---

## Source for every number above

| Text | Value | Source |
|---|---|---|
| tours passed | 7 of 10 | `d36:26-35`, `:234` |
| run state, seeds | COMPLETE; 28151-28160, no top-up | `d36:3`, `:11`, `:233` |
| holds | c1 5/5, straddle 2/5 | `d36:232`, `:239-248` |
| core rotation excesses | 2.195°, 2.155°, 2.263° (shown as 2.2°, 2.2°, 2.3°) | `d36:39`, `:44`, `:54` |
| drift | 1.391° (shown as 1.4°) | `d36:38` |
| grip-width stop | s28153 k7 SAFE_STOP "A2/I1 failed" | `d36:43`, `:48` |
| oracle | 56 of 56 turns | `d36:212` |
| tours that ran to the end, final state | 9 of 10, all expected | `d36:216-225`, `:234` ("complete 9") |
| handoff pose | 148 judged, max 0.343 mm / 0.596° | `d36:57` |
| drop alarms, carries | 0 drops, 0 fail-safe; 50 carries, 0 carry-rule fires, 0 "A empty" | `d36:234`, `:285` |
| kill-and-resume | PASS | `d36:253-263` |
| tours 1-6 unchanged | same as at 6 of 10 | `rca10:docs/G4_SCOPE_DECISION_BRIEF_FILLED.md:135` |
| operation failures | 4/265 = 1.51 % [0.41, 3.82] %; 1 tour-ending | `rca10:docs/G4_SCOPE_DECISION_BRIEF_FILLED.md:139` |
| first pilot | 6/116 = 5.2 % | `main:docs/G6_FEASIBILITY_AFTER_D10_2026-12-12.md:26` |
| about 7-fold | 6.7× (needs p ≤ 0.227 %) | `rca10:docs/G4_SCOPE_DECISION_BRIEF_FILLED.md:246` |
| predictions | T1-T4, T5b, T6, T7 HELD; T5a, T5c UNDECIDABLE | `rca10:experiments/D51_pr2_rca_t10/results/predictions_T1_T4.json`, `predictions_T5_T7.json` |
| replays | not run | `rca10:docs/G4_SCOPE_DECISION_BRIEF_FILLED.md:178-181` |
| options | A-E, none chosen | `rca10:docs/G4_SCOPE_DECISION_BRIEF_FILLED.md:72-80`, `:395-397` |
| pass rule | every tour passes | `main:docs/DECISION_LOG.md:279` (P-200) |

## Checks before applying

1. The D36 report is not committed on any branch. Commit it (or cite the commit that holds it) before the README
   states its numbers on `main`.
2. No decision-log row records the P-200 (1) FAIL verdict yet (the last row on `main` is P-206). The README text
   above does not claim one; add a row before or with the README change (`CLAUDE.md`: no phase change without a
   decision-log update).
3. The re-scoring sentence stays out until its output is committed.
4. The README's Q4 "half turns rotate the core more" now comes from the six-tour RCA (post hoc); it is worded as
   after the fact.

---

## What PR2 showed, in plain words (for the project owner)

The second practice run of the multi-move test ran ten tours of six random face turns each, with the arms handing the
cube back and forth. Seven tours passed every check; three did not, so the round failed its rule that all ten must
pass. Much worked: every turn produced the right cube state, every handoff kept the cube in place within 1 mm, no cube
was dropped or thrown, and the runner survived a deliberate crash. All three failures happened when the holding arm
gripped across two layers ("straddle"), and in each the cube's core twisted slightly more than the 2° limit during
one turn; one tour also stopped safely on a grip-width check. Small tilts carried between handoffs and the type of
turn are the likely causes, but the evidence cannot yet say which matters more. What to do next is your decision.
