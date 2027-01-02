# README update, final text after the PR2 result (2026-12-20)

> **Status note (2026-12-22, docs-status-sync):** overtaken. The README on `main` was updated after P-209 to P-212 (`1489cd0`, `b1a8616`); the patch's "Next: this was the last pilot round ... No option is chosen yet" no longer holds: PR2 failed 7/10 (P-207); P-209 raised the pre-freeze round cap to 3 and PR3 (10 fresh tours, c1 one-layer receives only, 10 of 10 to pass) is the final round (P-209 to P-212); the replays are deferred until after PR3. The paper draft (`docs/paper/`) has been moved out of this public repository (commit `28386d2`); paths under `docs/paper/` here no longer resolve on `main`. **Update 2027-01-01:** rounds 3 and 4 passed 10 of 10 (unscored; round 3 only under an exception; P-223, P-287), and G4's rules and robot program are frozen (P-312). The scored run has not been flown; G4 is not passed.

> **For the coordinator; not applied to `main`.** Final replacement text for `main:README.md` (blob `c128df69`,
> unchanged from `ddeab60` through `28386d2`) as a unified diff:
> [`README_UPDATE_FINAL_2026-12-20.patch`](README_UPDATE_FINAL_2026-12-20.patch). It replaces the draft
> `README_UPDATE_DRAFT_2026-12-20.md` (commit `99c979a`), which was written before the PR2 records, the D36 report and
> decision P-207 reached `main`. Written on branch `g7-repro-guide`.
>
> Nothing in the patch says G4 passed, that a scope option is chosen, or that c1-only holds are shown to work: the
> hold split is stated as found after the fact and possibly chance.

## How to apply

```bash
git -C <main checkout> apply --check docs/README_UPDATE_FINAL_2026-12-20.patch   # from this branch's file
git -C <main checkout> apply docs/README_UPDATE_FINAL_2026-12-20.patch
```

`git apply --check` passed on 2026-12-20 against a fresh clone of `main` at `28386d2`; applying it there gave a
README byte-identical to the intended text (new blob `5ad2b3a`). The clone was deleted afterwards.

## What changed against the draft

- The README now links the D36 report on `main` (`experiments/D36_pilot_report/results/pr2_pilot_final.md`, committed
  in `c1a0584`) and names decision **P-207** (`docs/DECISION_LOG.md:286`, `c51348c`). Draft checks 1-3 (report not
  committed, no decision row, re-scoring not committed) are resolved: the report and P-207 are on `main`, and P-207
  records the independent re-judge's 10/10 agreement, so the re-scoring sentence is in.
- **Hold definition corrected.** `main`'s README (line 193) and the draft called "straddle" "arm A holding across two
  layers". The c1-only planning study (development branch `g6-offline-tools`, `fcff316`,
  `experiments/D49_g6_offline/C1_ONLY_PLANNING_STUDY.md:21-23`, `:29`, `:36-41`) reads the code: the hold is **arm
  B's insertion depth when B receives the cube**, c1 = 14 mm (one layer), straddle = 25 mm (two layers); turns are
  always held by A and turned by B at the one-layer depth. The patch uses that definition.
- Q4 row and the failure bullet state the hold split as post hoc with its Fisher p-value (addendum T10).
- Carry slip: the D36 report's section e failed on a path error; the patch cites the development-branch re-measure.
- "Not yet done": the 9-fold figure (from the interim 2.0 %) becomes about 7-fold (final 1.51 %).
- Removed from the draft: "a pass rate with a confidence bound fixed in advance" in the options list (kept to the
  three options the draft and `main` already named plus "a revised check"); "Seven predictions" corrected to "seven
  held and two could not be decided" (nine predictions: T1-T4, T5a-c, T6, T7).
- `docs/paper/`: `main`'s README has no reference to it (checked with grep on `main:README.md`); nothing to remove.

## Sections the patch changes (line numbers of `main:README.md`)

| # | Section | Lines |
|---|---|---|
| 1 | Status line | 9 |
| 2 | "Where each question stands" heading; rows 2 and 4 | 34, 39, 41 |
| 3 | Development phases, Phase 4 row | 67 |
| 4 | "Current status" heading | 97 |
| 5 | Phase 4 status: second pre-freeze pilot, root-cause analysis, Next | 184-204 |
| 6 | "Not yet done" last sentence | 221 |

## Every number in the patch, with its source

Prefixes: `main:` = file on `main` (HEAD `28386d2`); `d36:` = `main:experiments/D36_pilot_report/results/pr2_pilot_final.md`
(committed `c1a0584`; SHA-256 `b3ee138d…34ef`, the same file the tech report cites as `d36:`); `DL:` =
`main:docs/DECISION_LOG.md`; development branches are named with their commit.

| Patch text | Value as written | Source value | Source (file:line) |
|---|---|---|---|
| tours passed | 7 of 10 | 7 pass, 3 fail; "passed 7" | `d36:26-35`, `d36:234`; `DL:286` (P-207) |
| pass rule | 10 of 10 | "every tour that runs ... passes" | `DL:279` (P-200 (1)) |
| pilot dates | 2026-12-18/20 | first record 23:03 UTC 2026-12-18; PILOT_DONE 2026-12-20 06:19 UTC | `DL:279`; `DL:286` |
| seeds | 28151–28160 | seeds [28151 ... 28160] | `d36:11` |
| re-scoring agreed | all ten tours | "10 of 10 tours agree" | `DL:286`; development branch `g7-repro-guide` `6a0f764`, `experiments/D50_verify_g4/pr2_rejudge/verify_g4_stdout.txt:34` |
| turns matched oracle | 56 | turns 56, turns_state_match 56 | `d36:212` |
| tours run to the end | 9 of 10 | "complete 9"; 9 rows with all ops | `d36:234`, `d36:216-225` |
| handoffs within 1 mm / 2° | 148 | "PASS over 148 judged handoffs"; limits 1.0 mm / 2.0° | `d36:57` |
| largest handoff offset | 0.34 mm / 0.60° | 0.343 mm / 0.596° | `d36:57` |
| carries, none lost | 50 | carries_executed 50, carry_rule_fires 0, a_empty_stops 0; drops 0, fail-safe 0 | `d36:234`, `d36:285` |
| kill-and-resume | worked | PASS | `d36:253` |
| carry-slip section failed | path error | n_carries 0; ValueError on each record | `d36:168-175` |
| carries over trigger | 0 of 50, 0.10 mm | 0 / 0 (n_rca_required), trigger 0.10 mm, 50 carries | development branch `g4-carry-path-fix` `72c9527`, `experiments/D36_pilot_report/out_pr2_carry_remeasure/README.md:40-45` |
| largest slip after a carry | 0.053 mm | 0.052885... mm | same, `README.md:44`; `pr2_pilot_final_carry_remeasure.md:169` |
| failing tours | three, all straddle | s28151, s28153, s28157; holds odd seeds straddle | `d36:26-35`, `d36:239-248` |
| c1 tours passed | all five | c1 5 tours, all pass | `d36:232`, `d36:240-248` |
| straddle tours passed | 2 of 5 | s28155, s28159 pass | `d36:239-247` |
| hold depths | 25 mm two-layer, 14 mm one-layer | `{"c1": 0.014, "straddle": 0.025}` m, B's insertion depth when receiving | development branch `g6-offline-tools` `fcff316`, `experiments/D49_g6_offline/C1_ONLY_PLANNING_STUDY.md:29`, `:21-23` |
| hold split could be chance | one-sided p = 0.08 | one-sided p = 0.083 (post hoc) | development branch `g4-pr2-rca` `0c7ade5`, `docs/G4_SCOPE_BRIEF_ADDENDUM_T10.md:105`, `:111-114` |
| core-rotation limit | 2.0° | "> 2.0" | `d36:39`, `:44`, `:54` |
| core-rotation excesses | 2.2°, 2.2°, 2.3° | 2.195°, 2.155°, 2.263° | `d36:39`, `d36:44`, `d36:54` |
| layer drift | 1.4° (limit 1.0°) | 1.391° > 1.0 | `d36:38` |
| grip-width stop | one receive rejected | SAFE_STOP k7 op 11 "A2/I1 failed" | `d36:43`, `d36:48`, `d36:241` |
| operation failures | 4 of 265, 1.5 %, 0.4–3.8 % | 4/265 = 1.51 % [0.41, 3.82] | development branch `g6-offline-tools` `36298ce`, `experiments/D49_g6_offline/RELIABILITY_UPDATE_PR2_FINAL.md:20-21`, `:27`; also `g4-pr2-rca` `baeb035`, `docs/G4_SCOPE_DECISION_BRIEF_FILLED.md:139` |
| tour-ending | one of the four | 1/265 (D36: 1/255, without the 10 t0 ops) | same, `RELIABILITY_UPDATE_PR2_FINAL.md:21`, `:24-25`; `d36:234` |
| first pilot | 5.2 % | 6/116 = 5.2 % | `main:docs/G6_FEASIBILITY_AFTER_D10_2026-12-12.md:26` |
| predictions | seven held, two undecided | T1-T4, T5b, T6, T7 HELD; T5a, T5c UNDECIDABLE | `DL:286` |
| replays | prepared, not run | "next: the replays" | `DL:286`; `g4-pr2-rca` `baeb035`, `docs/G4_SCOPE_DECISION_BRIEF_FILLED.md:178-181` |
| first-pilot result | 2/6, 2026-12-12 | unchanged text of `main` | `main:README.md:67`, `:163` |
| half turns, first six tours | one cube axis | cause 5: ±y half turns rotate the core more | `g4-pr2-rca` `0c7ade5`, `docs/G4_SCOPE_BRIEF_ADDENDUM_T10.md:55-56`; `main:README.md:41` |
| about 23-fold | 23 | "about 23×" (unchanged text) | `main:docs/G6_FEASIBILITY_AFTER_D10_2026-12-12.md:26` |
| about 7-fold | 7 | 6.7× (full solve 98.4 ops, p ≤ 0.227 %); 6.7× uniform first | `g4-pr2-rca` `baeb035`, `docs/G4_SCOPE_DECISION_BRIEF_FILLED.md:246`; `g6-offline-tools` `36298ce`, `RELIABILITY_UPDATE_PR2_FINAL.md:157` |

Unsourced numbers: none. Note: P-207 (`DL:286`) says the re-judge was on branch `g7-repro-guide` `d802c64`; the
committed re-judge record is `6a0f764` on the same branch (`d802c64` is the verify_g4 code it ran).

## Not in the patch (by design)

- No statement that G4 passed, that a scope option is chosen, or that c1-only holds work.
- No link to development branches; the README says "development branch" for the carry-slip re-measure only. The
  RCA, the addendum and the G6 reliability note are not linked.
- The README's Phase 6 paragraph is unchanged (the G6 reliability update is on a development branch).
