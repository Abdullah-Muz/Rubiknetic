# Option-B readiness: patches that would switch G6 to c1-only holds (0001-0003, 0005 APPLIED 2026-12-22; 0004 SUPERSEDED)

**Update 2026-12-22 (twenty-first session; `FACT`).** The option-B decision rows now exist on `main`: P-208 (2)
(round 3 = variant B, c1 holds only) and P-211 (a) ("Every PR3 tour and every scored trial uses hold c1"; P-209,
P-210, P-212 with it). Applied on `g6-offline-tools` (each passed `git apply --check` on the branch head `23bfd20`
first; no regeneration was needed): **0001, 0002, 0003, 0005**. None depends on the G4 freeze: they set G6's own
hold constant, its integrity check, the S1 trial-list builder and the c1 study's audit; none touches a G4 frozen path
(`OPTION_B_PATCHES` §2), and P-211 fixes c1 whatever PR3 shows (if PR3 fails, G6 has no executor of record and
nothing runs, P-210 (2)). The two code comments on the constant now cite P-211 (a) and draft v2 §3.2 (same lines).
**0004 was not applied:** it edits draft v1, which stays unchanged and hash-frozen; its content (the c1 rule, the
withdrawn parity rule, the §5.4 INVALID wording) is in `PHASE_6_G6_PREREGISTRATION_DRAFT_v2.md` §3.2 / §5.4 with
⟦P-NNN⟧ filled as P-211. The user's own G6 hold decision (register U-2) stays open; reverting is one commit. Items
that do wait for the G4 freeze are listed in draft v2 §10 item 9 (the scope phrase in `REPORT_WORDING`, the threshold
table, the freeze commit, the PR3 exposure). The text below is the 2026-12-20 record, unchanged.

**Status (2026-12-20).** Prepared 2026-12-20 on `g6-offline-tools` at `fcff316`. Nothing here is applied on any branch. The patches
are for the case that the user chooses G4 scope option B (narrow G4 to c1 holds) after PR2 (P-207). That decision is
pending; nothing here presumes it. Apply only after a DECISION_LOG row for option B exists, and then replace the
`⟦P-NNN⟧` placeholder in draft v1 §3.2 with that row's id. Labels: `FACT`, `INFERENCE`, `PROPOSAL`.

## 1. What changes (`FACT`, the diffs)

Today G6 takes its hold from the seed: even seed c1, odd seed straddle (`HOLD_BY_SEED_PARITY = ("c1", "straddle")` in
`g6_runner.py` and `g6_integrity.py`, as G4 P-187 #12 a; checked under review R7). The hold sets gripper B's receive
depth: c1 14 mm, straddle 25 mm (`C1_ONLY_PLANNING_STUDY.md`). The patches replace the parity rule by one declared
hold, `DECLARED_HOLD = "c1"`, for every solve.

| Patch | Files | Change |
|---|---|---|
| `0001-runner-declared-hold.patch` | `g6_runner.py`; tests `test_d49_runner.py`, `test_d49_exec.py`, `test_d49_d53_findings.py` | constant `DECLARED_HOLD = "c1"` replaces `HOLD_BY_SEED_PARITY` on the same line; the dry-run check becomes "hold != c1 (declared hold, R7)": a problem in scored mode, a warning in smoke mode (as before); the check no longer needs an integer seed |
| `0002-integrity-declared-hold.patch` | `g6_integrity.py`; tests `test_d49_integrity.py`, `test_d49_docs_consistency.py` | same constant on the same line (121, so every `g6_integrity.py:121` citation still holds); `hold_parity_problems` renamed `declared_hold_problems` (one caller, in `integrity()`), still a scored-mode INVALID cause; docstring; the anchor table entry for line 121 names the new constant |
| `0003-trial-list-declared-hold.patch` | `experiments/D53_g6_s1_tools/s1_trial_list.py`; test `test_d53_trial_list.py` | the T-4 builder writes `hold = g6_runner.DECLARED_HOLD` for every trial |
| `0004-prereg-v1-section-3-2.patch` | `PHASE_6_G6_PREREGISTRATION_DRAFT_v1.md` | §3.2: one declared hold c1, citing the option-B decision (`⟦P-NNN⟧`), the parity rule withdrawn, planning unchanged (C1 study); §5.4 INVALID list: "a hold other than the declared hold (c1)". §3.2 keeps its two lines, so no later `v1:NNN` citation moves |
| `0005-c1-study-reads-declared-hold.patch` | `c1_only_planning.py`; test `test_d49_c1_only_planning.py` | the study's static audit reads `DECLARED_HOLD` from the runner; the committed result (2026-12-20, before option B) keeps its `g6_HOLD_BY_SEED_PARITY` entry, and the test checks it as the pre-B record and everything else as before |

Order: 0001 before 0003 (0003 uses `g6_runner.DECLARED_HOLD`); the files of the five patches are disjoint, so each
also applies alone, but the suites pass only with all five.

## 2. What stays the same (`FACT`, code; `INFERENCE` where marked)

- **Planning and plans.** The D28 planner has no hold dimension; the c1-only allowed set equals the current one (0 of
  17 edges removed); 110/110 development solutions plan identically (`C1_ONLY_PLANNING_STUDY.md`). No spec, plan or
  compile changes. The compiler still checks both depths (G4 code, frozen, untouched).
- **G4 files.** Nothing under a G4 frozen path, `scored_list.py` (G4's own `HOLD_BY_SEED_PARITY`) or the G4 runner is
  touched. `R4.HOLDS` stays `("c1", "straddle")`, so "straddle" is still a known hold value; it is just not the
  declared one (a straddle trial is a problem in scored mode, a warning in smoke mode).
- **Record binding (R3).** Each record's `seed` and `hold` must still equal its manifest trial; the executor and the
  `seq_tour` adapter pass the trial's hold through unchanged.
- **Historical inputs, deliberately not patched:** `s0_dryrun.py` and its committed `s0_dryrun/trials_uncompiled.json`
  (S0, offline planning only, odd seeds straddle: under the patches a smoke-mode dry run warns on those 5 trials); the
  fake executor's D10 replays (D10 holds: 3 c1, 3 straddle; the fixture test now expects 3 declared-hold warnings
  instead of 6 parity warnings); the wording "hold parity (R7)" in `g6_adapter_contract.py`, because it is stored in
  the committed `results/adapter_contract_d10_2026-12-19.json` that a test regenerates (change both when that report
  is next regenerated); history text (draft v1 change-log row 10, README §19 / §24, `RELIABILITY_UPDATE_PR2_FINAL.md`,
  `C1_ONLY_PLANNING_STUDY.md`, `S1_PILOT_PLAN.md` §7) that describes the parity rule as it was.
- **Test count.** No test is added or removed: four tests change (one renamed in each of `test_d49_runner.py` and
  `test_d49_integrity.py`), so the per-file and suite counts quoted in STATUS stay valid.

## 3. Tests that change (`FACT`)

| Test | Before | After |
|---|---|---|
| `test_d49_runner.py::test_hold_follows_seed_parity` → `test_hold_is_the_declared_hold` | swaps the c1 / straddle holds of seeds 100 / 101; expects "seed parity" | the fixture holds are c1 for both; sets trial 0 to straddle; expects "hold straddle != c1 (declared hold" as a problem (scored) and a warning (smoke) |
| `test_d49_integrity.py::test_hold_parity_is_a_scored_integrity_cause` → `test_declared_hold_is_a_scored_integrity_cause` | seed 34000 straddle flagged, 34001 straddle not | 34000 straddle flagged, 34001 c1 not; plus `GI.DECLARED_HOLD == RN.DECLARED_HOLD == "c1"` and in `R4.HOLDS` |
| `test_d49_exec.py::test_fixture_trials_validate_with_replan` | 12 warnings, 6 "seed parity" | 9 warnings, 3 "declared hold" (the D10 straddle tours) |
| `test_d49_c1_only_planning.py::test_hold_enters_only_as_b_insertion_depth_and_g6_rule`, `::test_committed_result_static_part_recomputes` | parity tuple from the runner; committed result equals the live audit | `DECLARED_HOLD == "c1"`; committed result equals the live audit except the G6-rule entry (pre-B record vs live) |
| `test_d49_d53_findings.py` (helper), `test_d53_trial_list.py` | hold from parity | hold = `DECLARED_HOLD` |
| `test_d49_docs_consistency.py` anchor table | line 121 = `HOLD_BY_SEED_PARITY` | line 121 = `DECLARED_HOLD` |

## 4. Validation (`FACT`, throwaway clone, 2026-12-20; no MuJoCo, compile or rendering)

- Clone of `g6-offline-tools` at `fcff316` (WSL git, scratch folder, deleted afterwards). The 12 edited files were reset
  to HEAD; each of the five patches passed `git apply --check` on its own; all five then applied in order; the
  resulting diff of the 12 files had the same SHA-256 as the edited state the patches were cut from.
- Suites with all five applied (WSL, `/home/fwdev/.venvs/rubiknetic`, `OMP_NUM_THREADS=1`, one process at a time,
  ≥ 9 GB available before each run): `experiments/D49_g6_offline` **510 passed, 4 skipped** (unchanged counts; the
  skips are the opt-in slow test and the 3 pilot_r2 readers); `experiments/D53_g6_s1_tools` **99 passed, 1 skipped**.
  An earlier iteration failed 6 tests, all fixed in these patches: the D10 fixture warning count, the c1 study's
  committed-result check, the stored adapter-contract wording (reverted, §2), and two `v1:NNN` citations that a
  longer §3.2 had moved (§3.2 now keeps its line count).
- Patch SHA-256 (as committed): 0001 `2e52d8db…dc7d`, 0002 `c60a2cb3…8e34`, 0003 `3b4140ab…4311`, 0004
  `ea07f81d…7b07`, 0005 `450f6ca2…8e65`.
- **Branch `g6-s1-tools` (`4beb9ef`):** only 0003 applies there textually; 0001, 0002 and 0004 do not (that branch's
  D49 files predate the D53 merge and later sessions) and 0005's files do not exist there. 0003 alone would not run
  there (it needs `DECLARED_HOLD` from 0001). `INFERENCE`: no separate patch is needed, because the D53 tools were
  merged into `g6-offline-tools` (README §31) and continue there; the trial-list builder is identical on both
  branches, and this set patches it on `g6-offline-tools`.

## 5. How to apply (after the option-B decision row exists)

From the worktree root, on a clean tree: `git apply --check` each patch, then `git apply` 0001 to 0005 in order;
replace `⟦P-NNN⟧` in draft v1 §3.2; run both suites (`experiments/D49_g6_offline`, `experiments/D53_g6_s1_tools`);
update STATUS and README; commit. If the branch has moved, regenerate the patches rather than forcing them.
