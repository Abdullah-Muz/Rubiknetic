# Rehearsal after PR3, part 2: the changed steps only (2026-12-22 evening; `PROPOSAL`; UNSCORED; nothing applied)

Written after PR3 launched (17:16:02Z, `main` `49cac47`) and before any PR3 record was read. It repeats, for the steps
changed in answer to `docs/REHEARSAL_AFTER_PR3_2026-12-22.md` (branch `g4-r3-rehearsal`, `4253a8a7`, sections 5.1, 6
and 7), what part 1 did for the whole path. Inputs: `main` `49cac47`; `g4-post-pr3-plan` `ca6dc7cc`; `g4-freeze-r3`
`3d289a5a`; `g4-freeze-prep` `0f0258a`, `g4-d45-inject` `d086e72`, `g4-tour-gif` `e67d2a6`, `g4-postpilot-prep`
`3c04385`, `g7-techreport-update` `e1ebe86d`; `g4-pr2-rca` `4bbb499a` (queue only). Labels: `FACT`, `INFERENCE`.

**Conditions (`FACT`).** Throwaway clones made with Windows git under the session scratchpad (`--shared`, push URL
set to an invalid value: `git push --dry-run` fails), deleted afterwards. Every Python process ran in WSL with
`OMP_NUM_THREADS=1`, `-B`, at least 4 GB available before it started (10-11 GB seen), and a `sitecustomize.py` guard
that refuses and logs any `import mujoco` (log: 0 blocked imports in every run). Python processes ran one at a time,
with one exception stated in section 6. Nothing under `pilot_r3/run` or `pilot_r3/logs` was read; the clones contain
neither folder. The seed searches ran only on the fake block 34000-34009 (draws 534000-539009), never on 33000-33999.

## 1. Merge 2 with SC1_01 (rows M2, T1-T3, SC1a)

- `49cac47` + `--no-ff` merges of `g4-post-pr3-plan`, `g4-freeze-prep`, `g4-d45-inject`, `g4-tour-gif`,
  `g4-postpilot-prep`, `g4-freeze-r3`: no conflict.
- T1, T2, T3: SHA-256 as `APPLY_ORDER_VARIANT_B.md`, `--check` then `--index`, one commit each.
- SC1a: `SC1_01` SHA-256 `04f70eeb…` ok, applies, own commit. Then `g7-techreport-update` merged last: no conflict.
- `experiments/E9_scored_g4/test_fill_scored_trials.py` at this state: **23 passed** (part 1: 2 failed from merge 2
  until SC1_01).
- FC2 applied to the work tree at this state (before S, `FROZEN_PATHS` 82):
  `test_rejudge_with_the_real_tools_on_the_d10_records` **passes**.

## 2. Series S after SC1_01, and the old order

- `apply_freeze_patches.sh --check --selfcheck-key PR3/s28163` after SC1a: exit 0, 9 × `check OK`; without `--check`:
  exit 0. S touches neither file of SC1_01.
- SC1_02 applies after S; 15 files staged, +1004/-115 (S's +971/-112 and SC1_02).
- **Byte identity with the old order:** S's nine patches, then SC1_01, then SC1_02 applied with `git apply --cached`
  to a temporary index from the T3 commit give tree `854e3090…`, the same tree as the new order (SC1_01 at merge 2,
  then S, then SC1_02).

## 3. FC1 and FC2 (freeze state, `FROZEN = True`)

- Without FC1, `tests/test_g4_verdict.py`: **2 failed** (the two tests of part 1 section 5.1), 55 passed. With FC1:
  **57 passed**. The verdict code is unchanged: with `FROZEN = True` and every TBD decided after S, `final` is the
  registered rule (`verdict.py` l. 470-471).
- FC2: the D10 re-judge test passes at 85 (and at 82, section 1).
- Both patch files: SHA-256 as listed (`bca57a74…`, `81e20802…`), `--check` then `--index` after SC1_02.

## 4. The rewrite on a review branch that carries S, and the copy (FREEZE_COMMIT_EDITS.md 2.0, 2.8)

- Review branch `g4-rev3-rewrite` from the merge-2 state: S (script), SC1_02, FC1, FC2, committed as RB `d5c5575a`.
- Round 1: the one-line P9 edit (`… (P-199 (2)) and PR3 (P-210 (2)).`, §9.2 l. 1655), which part 1 found makes S
  refuse when made before S. Last round: the candidate copied over `experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md`.
- On the main-like branch: S by the script, SC1_02, FC1, FC2 staged; `git diff --cached --quiet RB --` exit 0 (the
  staged tree equals RB); `git diff --stat RB g4-rev3-rewrite` lists only the two PREREG files; after `git checkout
  g4-rev3-rewrite -- <the two files>` the staged tree equals the review branch's tip. 17 files staged.

## 5. Fill markers and the checker (FREEZE_COMMIT_EDITS.md 2.6)

- `fill_check.py` on that state: exit 1, listing `run.py` l. 228, `verdict.py` l. 19, 104, 426, 495,
  `seed_search_ack.json` l. 4 (L1-L6) and 47 marker lines of the copied draft.
- After L1-L6 (placeholder text "P-000 (rehearsal placeholder: …)", no bracket): exit 1, only the 47 draft lines.
  The draft's own fills are the rewrite's work and were not written here.
- `tools/freeze_groups.py` names no `fault_smoke_d3` or `test_post_pr2` path: the D-3 pin and the 82 pin of
  `test_post_pr2.py` are in no freeze-test group (runbook G-6 corrected).

- **Freeze-state tests** (this state, `FROZEN = True`, one pytest process, guard log 0,
  `test_collection_guard_blocks_model_building` deselected because it loads MuJoCo on purpose): `tests/test_g4_verdict.py`,
  `test_verify_g4.py`, `test_freeze_groups.py`, `test_g4_scored_list.py`, `test_g4_check_plans.py`,
  `test_g4_criteria.py`, `test_scored_g4_runner.py`; `experiments/E9_scored_g4/test_fill_scored_trials.py`;
  `tools/test_apply_freeze_patches.py`, `test_freeze_patch_03r.py`; `freeze_commit/test_fill_check.py`; and
  `tools/test_post_pr2.py::test_rejudge_with_the_real_tools_on_the_d10_records`: **751 passed, 0 failed, 0 skipped**
  (356 s, peak RSS 139 MB).

## 6. Seed search: reading 1 with the acknowledged entry from 01R, reading 2 with every own artifact

- The `awk` line of runbook P9 extracts `seed_search_ack.json` from patch 01R; `git hash-object` gives
  `fe53489a35317620daffb94e3f0a462abf73b070`, the blob the patch names.
- Reading-1 form at the merge-2 state (`--ack` the extracted file, no `--own`, `--no-branches`): **exit 0, PASS**,
  0 STRONG, 16 REVIEW, acknowledged list of 3 entries (2 built in + the file's one); 251 s, 43 MB.
- Reading-2 form at the freeze state, with marked stand-ins on the fake block (`scored_trials.json`, ten plans
  `seq_534000.json`-`seq_534009.json`, a compile summary `compile_scored_g4_k8x568sg10.json`) and the committed
  `seed_search_ack.json`:
  - `--own` the list and the plans only (part 1's form): **exit 1, FAIL**, 1 STRONG not acknowledged, exactly the
    compile summary's draws 534000-534009; 22 acknowledged;
  - adding `--own` the compile summary (runbook P13): **exit 0, PASS**, 0 STRONG not acknowledged, 23 acknowledged,
    16 REVIEW; 155 s, 41 MB.
- `--no-branches` was used because WSL git cannot read the clones' object store (alternates on a Windows path); the
  branch scan is not a changed step. The `--git '/mnt/c/Program Files/Git/cmd/git.exe'` path of the runbook exists
  (`git version 2.55.0.windows.5`).

## 7. Launchers beside another project (`docs/PROPOSAL_LAUNCHER_PROJECT_SCOPE.md`)

- `tools/launcher_scope/SHA256SUMS`: 4 × OK. LS1-LS3 `git apply --check` on the merge-2 state: OK. `bash -n` on the
  four patched scripts: OK.
- `experiments/E9_scored_g4/test_run_scored.py` with LS3 applied: 25 passed (its test mode filters only when
  `RS_PROC` is set, so the existing tests are unchanged; the filter itself is tested through the helper).
- `tools/test_project_jobs.py` (helper, synthetic proc folder): 3 passed.
- LS4 from the committed file on `g4-pr2-rca` `4bbb499a`: applies; `tools/test_after_pilot_queue.py` **111 passed**
  (105 existing, unchanged, + 6 new).

## 8. post_pr3.sh

`tools/test_post_pr3.py` (synthetic repositories): 53 passed. It checks the new merge2 order (SC1_01 after T3, before
E4A; `g7-techreport-update` last; `FREEZE_COMMIT_EDITS.md section 4`; the zero-diff base read as the launch commit),
the d3 text (line 298, no freeze-test group, D-3 before S), and the freeze order (review branch, S, SC1_02, FC1, FC2,
the RB check, the PREREG checkout, `fill_check.py`, reading 2 with `--ack` and the compile summary as `--own`, then the
freeze tests).

## 9. Not rehearsed, and deviations

- Not rehearsed: E4A/E7A and E1-E3 (unchanged), D-3, D45, compiles, the freeze tests themselves, the real scored
  list, the real `post_pr3.sh` walk (it refuses while PR3 runs), merges in the main tree, the launcher filters against
  live processes (only synthetic proc folders: starting a fake process named like a replay could have made PR3's own
  launcher refuse a scripted start).
- `run_smoke.sh --pilot-of-record PR3` was not run: the launcher changes to the main tree and reads its PR3 logs.
- Deviations (`FACT`): (1) about 20:24Z a one-second Python edit script (it rewrote the four launcher copies in a
  clone) may have started while the queue test process was still running, so two Python processes (both under
  50 MB) may have overlapped for a few seconds; no result depends on it. (2) A `bash -n` call lost its file argument
  through `wsl` and waited on standard input. **Corrected 2026-12-22 (review of the freeze fixes, finding 8):** only
  its `bash -n` child was stopped after about 2.5 minutes; the shell around it, WSL processes 2590070 and 2602138,
  stayed alive, waiting, from 20:27:42Z until the coordinator stopped them at about 21:45Z. Their command line named
  `run_smoke.sh`, `compile_plans.sh` and `D45_drop_injection`, so while they lived the D-3 and scored launchers would
  have refused (fail safe); nothing was launched then, and PR3 and `post_pr3.sh` were not affected. (3) The first launch of the
  freeze-state tests failed on an output path before starting; nothing ran, and it was relaunched.
