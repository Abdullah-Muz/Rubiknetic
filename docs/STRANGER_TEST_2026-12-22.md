# Stranger test for G7, 2026-12-22

> **Record of 2026-12-22/23, kept as written; read it with these changes:**
> - `verify_g1.py` and `verify_g2.py --no-artifacts` were run in public clones on 2026-12-24 and pass ([`REPRODUCE.md`](REPRODUCE.md) §7.1).
> - The third pilot has ended: 10 of 10 tours, passed only under an exception (P-223). It repeats from a clone (§0.7 there).
> - The D31 ledger repeats since four missing plan files are committed (§7.2 there).
> - "This branch" means `g7-stranger-test`. Its README corrections are on `main`; the line on perception was replaced by a newer one (P-268).
> - Section 4 (order of the merges) is overtaken.

**Status:** G7 groundwork on branch `g7-stranger-test`. This is **not** a G7 pass, not a release and not a sign-off.
G7 asks that "a reader can reproduce claims without privileged information omitted from docs"
([`VALIDATION_PLAN.md`](VALIDATION_PLAN.md) §G7). This document records how far that holds for the public repository
today. No simulation, rendering, plan compile or replay was run. MuJoCo was blocked in every Python process.

**Labels** (as in `CLAUDE.md`): `FACT`, `INFERENCE`, `ASSUMPTION`, `PROPOSAL`. Results below are `FACT` (run or read on
2026-12-22/23) unless marked.

## 1. Continuous integration on `main`

**CI is green** at `main` `49cac47`: run 51116622272, conclusion `success`, 2026-12-22 16:59 to 17:05 UTC.

| Step | Result | Time |
|---|---|---|
| All tests except the G1, G2 and G3 files | 1,833 passed, 10 skipped, 1 warning | 150 s |
| `tests/test_scored_m7.py` (G1 runner) | 34 passed, 1 deselected (`test_counts`, needs the magnet tables) | 120 s |
| `tests/test_scored_g2.py` | 59 passed, 4 skipped (robot model absent) | 2 s |
| `tests/test_g3_residual.py`, `tests/test_g3_env.py` | 5 passed, 10 skipped (no `gymnasium`; robot model absent; long simulations) | 1 s |

What green does **not** show:
- The scene tests that need the robot model never run in CI, and `rl`-group tests are skipped. No G2 or G4 trial runs.
- The verdict re-checks (`tools/verify_g1.py`, `verify_g2.py`) are not CI steps on the committed records.
- The entries marked `cancelled` in the run list come from `cancel-in-progress: true`: a later push replaced them. They
  are not failures. The commit directly before the current head (`612fa6c`) has only a cancelled run; the head contains it.

## 2. Stranger test

**Status: done, except `verify_g1.py` and `verify_g2.py`.** Both import MuJoCo, which this session may not load. All other
documented commands that need no simulation were run on 2026-12-23 in a public clone.

How: anonymous `git clone` from GitHub (2.0 GB of history, 10,203 files, `main` `49cac47`, clean tree). The first checkout
was stopped by hand during a memory shortage; the fetched history was then copied to the WSL file system and checked out
there (`git fsck --connectivity-only` exit 0). The environment was a new one, made by `uv sync` with an empty cache. The
shared project environment was not used. A guard made any MuJoCo import fail. One Python process ran at a time.
Host: the record host (WSL Ubuntu 24.04), so this is not a second machine.

Version followed: `README.md` and `docs/REPRODUCE.md` of `main` `49cac47`. `REPRODUCE.md` is on `main`; branch
`g7-repro-guide` adds only the bundle drafts and the PR3 skeleton (58 added lines), and no command a reader can run today.

### 2.1 What a stranger could not have known (by reading)

| # | Where | Problem | Fixed on this branch? |
|---|---|---|---|
| 1 | `README.md` | No install or reproduce section, and no link to `docs/REPRODUCE.md` or to the verifiers. A reader finds the guide only by browsing `docs/` | yes: "Reproduce the verdicts" |
| 2 | `README.md` "Watch it" | The command uses `~/.venvs/rubiknetic`, which the README never creates. It also needs the robot model, which is not in the repository, so it cannot work on a clone | yes: both stated |
| 3 | `REPRODUCE.md` §0.6 | Tells the reader to take three tools from branch `g7-repro-guide`. They have been on `main` since 2026-12-20. `pr2_verdict_ro.py` cannot run in place, because it looks for `verify_g1.py` in its own folder | yes: text corrected |
| 4 | `REPRODUCE.md` §3 | The test table (1,183 tests in 32 files) is out of date: CI ran 1,931 passing tests on 2026-12-22. The guide also said CI might hit a test-order failure; CI has a separate process for that file and is green | yes |
| 5 | `REPRODUCE.md` §3 | The documented `test_scored_m7.py` command should give one failure on a clone, because `test_counts` needs the magnet tables (`INFERENCE`) | yes: stated |
| 6 | `REPRODUCE.md` §1.4 | The exact source URLs and hashes of the robot files are in `third_party_cad/robot/SOURCES.md`, which is not in the repository. Only shortened commit ids are in the P2 README. The full ids are in `docs/G7_LICENCE_AUDIT.md` (S2, S5) | no: named here |
| 7 | `REPRODUCE.md` §0.3 | Expected outputs name older commits, so a reader's `HEAD` and drift lines will differ | no: harmless |
| 8 | `docs/G7_TECH_REPORT_DRAFT.md` | Cites `docs/REPRODUCE.md` by line number. Those lines have moved | no: the report's own branch should cite sections |

### 2.2 Commands

"Appeared" says whether the documented result appeared.

| Step as documented | Exit code | Appeared? | Time, peak memory; note |
|---|---|---|---|
| `uv sync --locked --python /usr/bin/python3.12` | 0 | yes | 8 s. 15 packages, versions equal to the recorded environment without its `rl` group |
| `tools/verify_g1.py` | **NOT RUN** | – | It loads `E5_scored_m5/run.py` and `E4_scored_m4/run.py`, which import MuJoCo. Last recorded run: exit 0, PASS (2026-12-19, tracked files only) |
| `tools/verify_g2.py --no-artifacts` | **NOT RUN** | – | One try ended with exit 1 at `import mujoco` (`two_arm.py:35`). The session's guard caused this; it is not a fault of the clone. Last recorded run: exit 0, 128 scored, 0 failures (2026-12-19) |
| `tools/verify_g2.py` | 2 | yes | documented: the robot model is absent. It stops before MuJoCo is needed |
| `tools/verify_g3.py` (git check on) | 0 | yes | 1.4 s, 19 MB; PASS |
| `tools/verify_g4.py --skip-git-check` (first pilot) | 0 | yes | 1.5 s, 56 MB; 2/6, 6 of 6 tours agree |
| `tools/g4_criteria_dump.py` (first pilot), then `verify_g4.py --compare` with the git check on | 0, 0 | yes | 6 of 6 tours agree; 30 inputs tracked and unchanged |
| `tools/g4_criteria_dump.py` (second pilot) | 0 | yes | byte-identical to the committed dump |
| `verify_g4.py --compare` (second pilot, git check on) | 0 | yes | 7/10; 10 of 10 tours agree; 35 of 51 artifacts absent. 5 frozen paths changed since the pilot (documented: 0): the approved c1-only scoring change |
| `verify_g4.py --require-artifacts` | 2 | yes | documented: 35 artifacts absent |
| `pr2_verdict_ro.py` in place | 1 | no | `No module named 'verify_g1'`; it must be copied beside `verify_g1.py`, as §0.6 says |
| `pr2_verdict_ro.py` from folder `T` | 0 | yes | INVALID (artifacts absent), 7/10; 14 s, 135 MB |
| the same with `--no-artifacts` | 0 | yes | NOT PASSED, integrity holds, 7/10 |
| D36 report with `main`'s `report.py` | 0 | mostly | 21 s, 149 MB. Per-tour rows and sections c, d, g and h equal the committed report, and f except its output path. Section a is INVALID (artifacts) and shows the c1-only registration; b names today's commit; e needs the robot model |
| D31 `ledger.py --out` | 0 | **no** | Documented as identical. All rate rows are equal, but the "edge-6 check" lists 1 carry instead of 6: it reads compiled plans that are git-ignored, and says nothing when they are absent |
| `make_release_archive.py` (dry run) | 0 | yes | nothing written |

Not in the guide, run for the claim table: `existing_evidence.py --md` exit 0; `analyze_faults.py` exit 0 (5 of 5 PASS) and
exit 0 on the fault pilot (8 PASS, 2 FAIL); the tech report's number check exit 0 (51 checks, 0 mismatches).

New tools, tested in the clone: `check_readme_claims.py` exit 0 (20 of 20); `g4_verdict_ro.py` exit 0 (NOT PASSED 7/10
with `--no-artifacts`, INVALID without, 2/6 on the first pilot) and exit 2 on a missing folder.

The ledger's silent gap is not fixed: `ledger.py` is a G4 frozen path. `docs/REPRODUCE.md` §6 now states it.

**Not run by rule (they need MuJoCo), with the check of their inputs in a public clone:**

| Step | Inputs in a public clone? |
|---|---|
| `two_arm.py --view`, the G2 self-check, one G2 trial, any G4 tour | **No.** The robot model (34 files) and the magnet table are absent |
| The G1 self-check | **No.** The magnet tables are absent; `d8_1b_checks.py --tables-only` rebuilds them (about 8 min) |
| The four G2 scene tests | **No** (they skip themselves) |
| The rest of the test suite | Yes: CI runs it on a clean clone |

## 3. Claim table

Classes: **R** reproducible from a public clone without simulation. **B** needs the unreleased artifact bundle (35
files). **S** needs simulation hours, and the bundle as well. **T** text only: committed prose states the number, but
the records behind it are not on `main`. **N** not supported as written. Where a claim has two parts, both classes are
given.

`tools/check_readme_claims.py` (new, standard library only) recomputes 20 README numbers from committed records. In the
public clone, 2026-12-23: with this branch's README exit 0, 20 of 20; with `main`'s README exit 1, 19 of 20 (the memory
sentence corrected below). The class R for G1 and G2 rests on the recorded verifier runs of 2026-12-19, not on a run today
(2.2).

### 3.1 `README.md` (`main` `49cac47`)

| Claim | Evidence and command | Class |
|---|---|---|
| G1: 204/204 scored trials, zero tolerance, cross-axis sequences, rests, controls | `experiments/E7_scored_m7/`; `verify_g1.py` | R |
| G1: rig grip never above about 11.5 N; 12 limitations | `G1_REPORT_M7.md` §3 | T |
| G2: 128/128; 100 turn trials, 360 moves; error ≤ 0.41°, drift ≤ 0.31°; 3 % bound; holds ≤ 0.16 mm | `experiments/E8_scored_g2/results/`; `verify_g2.py --no-artifacts`, `check_readme_claims.py` | R; the input-integrity step is B |
| G2: every trial proves the magnets acted at every step | same records; `verify_g2.py` | R |
| The controllers never read the cube's state | a scene test in `tests/test_scored_g2.py`, skipped on a clone; the code can be read | B |
| Physics bit-identical with and without stickers | `experiments/D18_two_arm_m7/README.md` | S |
| Pre-registration reviewed seven times (by AI assistants, as the README says) | seven committed `G2_PREREGISTRATION_REVIEW*` files | R |
| G3: 22/33 against 24/33 | `verify_g3.py` | R |
| G3: 0 failures in 58 episodes | 38 from `fresh_check_b1c/verdict.json`; the 20 development episodes only from a report | R for 38, T for 20 |
| Handoff pilot: 0 mechanical failures in 55 | D31 ledger; same rows in the clone's own rebuild (2.2) | R |
| Four tours, 10 handoffs and 6 turns each, 24 turns correct | `D26_handoff_pilot/turn_pilot/` | R |
| 1,000/1,000 sequences planned | `D28_g4_planner/results/feasibility.json` (stored count; planning again takes 3 h) | R |
| 5/5 development faults; fault pilot 8 passed, 2 failed | records in `D28_g4_planner/seq_dev/`; `analyze_faults.py` gave 5 PASS, and 8 PASS with 2 FAIL | R |
| First pilot: 2/6; 24 turns; 60 handoffs | `verify_g4.py` | R |
| "Exact replays of the pilot tours … confirmed it" | `D41_rca_replay/`: only two of the three false-alarm tours (s28148, s28150) were replayed to their stop | **N** as written; corrected |
| 13 % of plans had the joint mismatch; 199 releases, 0 false alarms, 5 of 6 drops | `D42_carry_fixes/p1_scan.json`, `D43_a7d_options/results.json` | R |
| "about 1.3 GB per tour instead of about 2.7 GB" | The records give at most 727 MiB (second pilot) and 1,138 MiB (first pilot) per tour. 2.7 GB and 1.3 GB are estimates for a **complete solve** (D44, D48) | **N**; corrected |
| Second pilot: 7/10 per tour; 56 turns; 148 handoffs, largest 0.34 mm / 0.60° | `verify_g4.py`, `check_readme_claims.py` | R per tour; the run-level "integrity holds" is B |
| Carry slip: 0 of 50 over the trigger, largest 0.053 mm | public branch `g4-carry-path-fix`, not on `main`; the check reads the robot model | B |
| 4 of 265 operations (1.5 %, 0.4 to 3.8 %); p = 0.08; seven predictions held, two undecided | records; `D51_pr2_rca_t10/results/` | R |
| About 23-fold and 7-fold improvement needed | arithmetic on 98 modelled operations per solve | R (the 98 is a model) |
| Perception: "no confident wrong reading in any test"; 22 of 22 | public branch `g5-perception-kickoff`, not on `main`. No wrong cube **state** was reported, but single stickers were read wrongly in several tests | **N** as written; corrected |
| Perception: "mostly answers unknown" under realistic noise | True for one view (25 of 78 read). Two fused views read 63 of 66 since step 13 | out of date; corrected |

### 3.2 `docs/G7_TECH_REPORT_DRAFT.md` (branch `g7-techreport-update`, `e1ebe86`)

The report has its own 51-row number check (appendix B). Repeated in the public clone, 2026-12-23: exit 0, 51 checks, 0
mismatches. Its two arguments and six export commands are only in the script's header, not in the report.

| Section | Claims | Class |
|---|---|---|
| 4.1 G1, 4.2 G2 | verdicts and maxima | R (G2 input integrity: B) |
| 4.2 | self-checks "3/3 physics-identical", G1 17/17 | S (committed logs only) |
| 4.3 G3 | 53 numbers through `verify_g3.py`; 38/38 against 33/38 | R |
| 4.3 G3 | 0/58; training time | R for 38 of 58, otherwise T |
| 4.4.1 | planner and compiler counts (1000/1000, 36 and 100 of 100) | R as stored counts |
| 4.4.1 | control hash identical over 193,262 steps | S |
| 4.4.2, 4.4.3 | first pilot 2/6, second pilot 7/10, turns, handoff poses | R per tour; run-level integrity: B |
| 4.4.3 | carry slip re-measured | B, on an unmerged branch |
| 4.4.4 | cause ranking, T1 to T7 | R for the values; the ranking is labelled `INFERENCE` |
| 4.4.8 | readings committed before any round-3 record | R for the commit time; the absence of records rests on the author's statement |
| 4.4.9 | round-3 result | placeholder, no claim |
| 5 | ablation counts | R (`existing_evidence.py --md`: exit 0 in the clone) |
| 7 | throughput and run times | T: measured on one host; a reader's machine will differ. Full-solve cost is labelled an estimate |
| 10 | related work and novelty | outside this test; the report says the searches were not systematic |

Problems in the report (`FACT` unless marked):
- 4.4.5 says the launcher fix "is on that branch, which is not merged into `main`". It has been merged.
- 4.4.1 says the `verify_g4` fixes F1 to F3 "are being fixed". They have been merged, as 4.7 of the report says.
- No sim-to-real, first-ever or solved-cube overclaim was found.

### 3.3 README text changed on this branch

| Place | Old | New |
|---|---|---|
| Phase 4, memory | "(about 1.3 GB per tour instead of about 2.7 GB)" | "(about 0.7 GB per tour at most instead of about 1.1 GB, second against first pilot)" |
| Phase 4, false alarms | "Exact replays of the pilot tours (bit-identical to the records) confirmed it" | "Exact replays of two of the three tours (bit-identical to the records) confirmed it" |
| Phase 5 | "It gave no confident wrong reading in any test so far, and fusing two camera views read 22 of 22 test states, but under a realistic colour-camera noise model it mostly answers "unknown"; that is being worked on." | "It reported no wrong cube state in any test so far (single stickers were misread in some tests; those states were reported "unknown"). Fusing two camera views read 22 of 22 test states without noise and 63 of 66 under a realistic colour-camera noise model; a single view under that model still mostly answers "unknown" (25 of 78 read)." |
| Research question 5 | "it has given no confident wrong reading so far, but under a realistic camera-noise model it mostly answers "unknown"." | "it has reported no wrong cube state so far; under a realistic camera-noise model a single view mostly answers "unknown" (25 of 78 read), two fused views read 63 of 66." |

New text, not a result: the "Reproduce the verdicts" section and a note above the "Watch it" command.

## 4. Integration rehearsal

`PROPOSAL`: order and timing only. **These merges happen after a G4 freeze, not now.** The rehearsal was made in the
scratch clone's object store with `git merge-tree`, without a working tree. No test was run on the merged result.

Order: `g7-repro-guide` (`66ea534`), `g7-techreport-update` (`e1ebe86`), `g6-s1-tools` (`4beb9ef`), `g6-offline-tools`
(`dc60a69`), `g6-scaling-bench` (`310604b`), `g5-perception-kickoff` (`71ecb71`), `g5-s2-harness` (`dcdc86e`),
`g5-s3-motion` (`89799a9`).

| Check | Result |
|---|---|
| Conflicts | **0** in all eight merges |
| Size of the change | 517 paths: 515 new, 2 changed (`docs/REPRODUCE.md`, `docs/G7_TECH_REPORT_DRAFT.md`), none deleted; 16.5 MB |
| G4 frozen paths (82 entries) and G2 frozen paths (26) | 0 hits |
| G1 frozen paths (25 entries, all of `src/`) | 45 hits, all new files in `src/rubiknetic/{g5_motion,g5_scoring,g6,perception}`. `verify_g1.py` will list 50 changed paths instead of 5; its verdict and exit code do not depend on them |
| Duplicated folder numbers | **D52**: `experiments/D52_receive_squaring` (on `main`) and `experiments/D52_g5_scored` (branch `g5-s2-harness`). `PROPOSAL`: at merge time renumber the unmerged one, to `D60_g5_scored`. It is cited in 8 files of its own branch and 2 of `g5-perception-kickoff`; the other is on `main` and cited there. D53 to D59 are taken on `main` or on branches. Nothing is renamed now. Outside this set, `D50_tour_gif` (branch `g4-tour-gif`) would collide with `D50_verify_g4`. D51 has two folders on `main` on purpose |
| Files over 5 MB | none new (153 already on `main`); the largest new file is 1.2 MB |
| Git-ignored or private material | none found: no CAD, mesh, archive, magnet table, key or e-mail address. One log holds a local scratch path, as other tracked files do |
| Licence notice | 26 new images in `experiments/D47_g5_perception/png/` are not named in `NOTICE`. If they show the UFACTORY robot, `NOTICE` needs that path (BSD-3-Clause) in the merge that brings them |

`g6-s1-tools` is fully contained in `g6-offline-tools`, so merging the second alone gives the same files (`INFERENCE`:
the merge base of the two is the tip of the first).

## 5. Gap list for G7

"Agent" work is offline work; times are estimates (`INFERENCE`) unless a record is named.

| Item in the validation plan | Missing | Who | Estimate |
|---|---|---|---|
| Locked dependencies, environment | `uv sync --locked` works for a new environment on the record host and in CI (2.2); a second machine is untested; a lock for the two mesh tools | agent; user for a second machine | under 1 h |
| Commands tested from a clean environment | `verify_g1` and `verify_g2` from a public clone (they import MuJoCo, not allowed in this session); the artifact bundle (approved in principle, P-213; not built); a rebuild of the robot model, never demonstrated | agent; **user** for channel, tag and upload | the two runs about 2 min; rebuild about 10 min plus set-up |
| A runnable demonstration | "Watch it" cannot run on a clone without the bundle | as above | with the bundle |
| Classical/RL ablations under equal conditions | no RL arm exists (P-166); decision G7-1 on how the item is met | **user** decision; then possibly simulation | open |
| GPU optional, CPU throughput | reported for G1 to G4 pilots; G5 and G6 have no scored run | simulation | after those gates |
| Licences and names | `NOTICE` for new renders; the GrabCAD terms could not be read (403) | agent; **user** for GrabCAD | under 1 h |
| Technical report | round-3 and later results; stale statements in 3.2; human review | agent after each gate; **user** for reviewers | after each gate |
| Prerequisite: G4, G5 and G6 evaluated | all three | simulation and user sign-offs | open |

**README status line (note for the main session).** The line on the third pre-freeze pilot, including any interruption and
resume of that run, is to be updated only after the pilot has ended. This branch does not change it.
