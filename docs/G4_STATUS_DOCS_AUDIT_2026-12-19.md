# Audit of two G4 status documents against P-192..P-200 (2026-12-19): proposed update list

**Status: `PROPOSAL`. Nothing here is decided, and neither audited document nor `docs/DECISION_LOG.md` was edited.**
Written on branch `g4-postpilot-prep` (from `main` `da155ab`) by static reading and read-only git while PR2 was running;
no PR2 result was read. Audited: `docs/G4_FREEZE_STATUS_2026-12-11.md` (the "sheet"; last update "2026-12-12 evening")
and `docs/G4_OPEN_DECISIONS_2026-12-12.md` (the "brief", `10c611d`). For each item still shown as open or pending, the
table gives the decision or commit that settles it (`FACT`, cited) or says it is still open. Labels as `CLAUDE.md`.

**Proposed form of the update (`PROPOSAL`):** add one dated "Update 2026-12-2x (after PR2)" section at the top of each
document, as their earlier updates did (old text kept as written), listing the rows below; or mark both documents
"superseded by `docs/G4_POST_PR2_DECISION_BRIEF_TEMPLATE.md` and `docs/G4_FREEZE_OPEN_ITEMS_2026-12-18.md`" in one line
each. The second is less work and avoids a third copy of the same status; the user chooses.

## 1. `docs/G4_FREEZE_STATUS_2026-12-11.md`

### 1.1 "Update 2026-12-12 evening" — open decisions and fix-path status

| Sheet item | Shown as | Settled by (`FACT`) | Proposed text |
|---|---|---|---|
| Open decision 1: A7d latency vs false alarms | open, after the D41 replays | P-198 (C2c re-check rule, S = 2.5 N/s, fail-safe 0.6 s; D41 replays bit-identical; D43 0/193 clean false positives, 5/6 drops) | decided P-198; the watch-rule question that remains is O-1 (open) |
| Open decision 2: next pilot's seed range and size | open | P-196 (28151-28199 audited fresh, inside `SEEDS_OK`; option C, 10 tours + E_z top-up rule); 21 E_z releases, no top-up (`pilot_r2/README.md` status) | decided P-196 |
| Open decision 3a: does the new pilot re-derive `min_free_mem_gb` | open | P-200 (2) (max(2.0, 1.5 P) rounded up to 0.5 GB, P from PR2 peak RSS) | decided P-200 (2); value after PR2 |
| Open decision 3b: does the new pilot / D41 count against the ~5 machine-day cap | open | not decided | still open: O-5 (`G4_FREEZE_OPEN_ITEMS_2026-12-18.md`) |
| Open decision 3c: what follows if round 2 fails | open | P-199 (2) (no third round; RCA; scope decision to the user) | decided P-199 (2) |
| Open decision 3d: which record the freeze selfcheck uses | open (N-R3-4 a names D10) | P-200 (3) (lowest-seed PR2 trial with a ledger line) | decided P-200 (3) |
| Fix path: `g4-carry-fixes` "in progress", D41 "not run", A7d code "after a decision", new pilot "not started" | in progress | P-194/P-195 (F1/F2, carry fixes, merge after the bit-identical regression; `04365de`), P-197, P-198; all merged to `main` in `6b520cf` (tests `aea37cc`); PR2 inputs `420fdef`; PR2 launched at `2276c24` (2026-12-18T20:33:15Z) | done up to the PR2 launch; PR2 result pending |
| Zero-diff base "moves to the next pilot's commit" | rule | P-193 (d) + P-196: base = PR2 launch commit `2276c24` | base `2276c24` |
| (new) PR2 pass/fail rule | not mentioned | P-200 (1) | add |
| (new) report-branch merge timing and freeze-run coverage of the PR2 tests | not mentioned | P-200 (4) | add |
| (new) D42 fields required in scored records; D42 stops stay category OTHER | not mentioned | P-197 | add |
| (new) review 1 NR1/NR2 | in the "decisions since" list | P-192 (as listed) | no change |

### 1.2 §2 critical path (steps 1-14)

| Step | Shown as | Now (`FACT` unless marked) |
|---|---|---|
| 1 D10 pilot | restarted, pending | done, negative (P-193); PR2 is the pilot of record (P-196) and is running |
| 2 D36 report | pending | done for D10 (`d10_pilot_final`, `e522e44`); PR2: `g4-pr2-report` merged after PR2 (P-200 (4)) |
| 3 Tier-1 answers | recorded P-186 | unchanged; #3 a wait is now on `main` (`g4-lowmem-wait` merged via `6b520cf`) |
| 4 Rank-8 carry | pending pilot data | decided G-1 c, P-188 (10 mm carry-only stand gate; `g4-p188-gate`, merged) |
| 5 Tier-2, N-R3, G-3, D38 | pending | decided P-187 (tier 2, N-R3-1..9, G-3) and P-188 (G-4 a: 1e-6 for G4) |
| 6 Code following the answers | pending | merged to `main` (`6b520cf`, `aea37cc`); freeze-prep fixes D-4/D-6/D-7 on `g4-freeze-prep`, merge after PR2 |
| 7 Scored list compile | pending | pending (runbook step 10; open: O-4 continuity gate, allowed-set tag `k8-x568-sg10` vs `k8-x568`, `INFERENCE`) |
| 8 Revision 3 applied | pending | pending; candidate updated with P-199 and discrepancies (`g4-freeze-prep` `11eb92d`); PILOT values from PR2 via `fill_rev3_pilot.py` |
| 9 `FROZEN_PATHS` final | PROVISIONAL | list now has 82 entries incl. `verdict.py`, `selfcheck.py`, their tests, `plan_provenance.py` (P-192) and the D42 files (P-195); `FROZEN = False` (`run.py:110`) |
| 10 Review rounds | pending | review 1 done (P-192); further rounds pending on revision 3 |
| 11 Scored seeds | pending (#12) | decided P-187 #12 a (clean 33000-33019, faults 33500-33509, re-runs 33000/33001) |
| 12 Freeze commit | pending | pending; "0 skipped" covers env-gated tests (P-188 D-5 a), four processes (T-split), D36 + PR2 tests (P-190, P-200 (4)) |
| 13 Selfcheck real-sim run | D10 record | PR2 record by P-200 (3); passed via `G4_SELFCHECK_RESULTS`/`G4_SELFCHECK_KEY` (no frozen-file change needed) |
| 14 Scored launch | pending | pending; log through `run_logged` (runbook fix, `g4-launcher-fix`) |

### 1.3 §3 decisions table and §5 risks

| Item | Shown as | Now |
|---|---|---|
| §3 #1-#6 | decided P-186 | no change |
| §3 #7-#18, N-R3-1..9, G-2, G-3 | recommendations | all decided as recommended, P-187 |
| §3 G-1 | recommendation c | decided c, P-188 |
| §3 G-4 | decision open | decided a, P-188 (1e-6 for G4; 1e-4 a G6 question) |
| §3 G-5 (D37 resume) | not on the G4 path | unchanged |
| §5 "Shared WSL memory": "no per-tour wait" | risk | superseded: per-tour wait coded (P-186 (3), on `main`); scored threshold from PR2 (P-200 (2)) |
| §5 "Pilot resume integrity" (frozen-path commits break a resume) | risk | still true for PR2 until closed; hence `g4-freeze-prep` merges only after A4 COMPLETE (`POST_PR2_MERGE_PLAN.md` §3) |
| §5 "Start cap: each memory interruption uses one unless #3 a is coded" | risk | #3 a coded; a 6 h wait without recovery still interrupts and uses a start (`run.py` docstring) |
| §5 (new) launcher pipe hang | not listed | add: 2026-12-19 PR2 start 1 hung 2 h 20 min on `tee` after `os._exit(3)`; fixed by `tools/run_logged.sh` (`g4-launcher-fix`) |
| §5 "Claude Code memory reaper" | risk | unchanged (foreground launches, P-186 (5)) |

## 2. `docs/G4_OPEN_DECISIONS_2026-12-12.md`

| Brief item | Shown as | Settled by (`FACT`) | Note |
|---|---|---|---|
| D-1, D-2, D-4, D-5, D-6, R3-79, G-1, G-4, X-1, X-2, X-3, T-split, F-order | open, recommendations | P-188 ("approved", answer sheet as recommended; G-1 decided c) | all decided as recommended |
| D-2 scope (D8 pose-judging of pre-fault handoffs) | implied | P-191 | decided |
| D-3 fault smoke | open | P-188 D-3 a; order P-199 (3) (after PR2, at the code to be frozen) | prepared in `fault_smoke_d3/` (`f34b3b7`, launcher fix `b8f06ff`); details O-8 open; `run_smoke.sh` refuses after `g4-freeze-prep` (merge plan finding 2) |
| R3-79 base `e3fa63b` | decided P-188 | moved by P-193 (d) to the next pilot's commit; P-196: PR2 launch commit `2276c24` | text outdated |
| MEM | rule now, value after | P-188 MEM a (rule), P-193 (2.0 GB from D10), P-200 (2) (re-derived from PR2) | value after PR2 |
| O-2 pilot closure | after pilot | applied to D10 (P-193: COMPLETE); for PR2 part of the P-200 (1) pass rule (run state COMPLETE) | – |
| §4 machine-time table (D10 "about 17 h", total ~101 h) | estimate | D10 used 8.95 h wall (`d10_pilot_final.md` §c); PR2 modelled ~30 h (`pilot_r2/README.md`); accounting still open (O-5) | replace estimate by recorded values once PR2's wall time is known |

## 3. Items that neither document lists and that are still open (`FACT`: no decision row)

O-1 (A7d watch V0 vs C2c), O-2 (release-end fail-safe), O-3 (scored `A7d_c2c` requirement), O-4 (independent
continuity gate), O-5 (compute-cap accounting), O-8 (D-3 details), O-9 (scope of P-199 (2) for runner/tool code),
self-review F1-F3, D45 stage 0 approval, the `run_smoke.sh` frozen-path check (merge plan finding 2). All are in the
decision table of `docs/G4_POST_PR2_DECISION_BRIEF_TEMPLATE.md` Part B.
