# PR2 reproduction from a fresh public clone of main (records only; 2026-12-20)

G7 groundwork (reproducibility). The round-2 pre-freeze pilot (PR2) is an UNSCORED smoke run, never a G4 verdict
(P-207: FAIL 7/10). Here its recorded result is re-derived from the committed records only. Nothing was simulated,
compiled, replayed or rendered, and no MuJoCo model was built: none of the code used imports MuJoCo for these steps.

`<SCRATCH>` in every file stands for the session scratch folder the run used. The scripts were run with the literal
path; only that prefix was replaced afterwards. The `Updating files` progress lines of the two checkouts were removed
from `01_clone.log` and `03_worktree.txt`. Host: WSL Ubuntu-24.04, `/home/fwdev/.venvs/rubiknetic/bin/python -B`,
`OMP_NUM_THREADS=1`, one Python process at a time, 9-10 GB available before each step.

## Steps and files

| step | script | outputs |
|---|---|---|
| clone | `01_clone.sh` | `01_clone_utc.txt`, `01_clone.log` |
| (a) verdict code, (b) independent re-judge | `02_verdict_rejudge.sh` (uses `pr2_verdict_ro.py`; `tools/verify_g1.py`, `verify_g4.py` and `g4_criteria_dump.py` copied from `g7-repro-guide` `04e22ba` into the scratch folder, not into the clone) | `02_run.txt`, `02a_*`, `02b_*` |
| (c) D36 report | `03_d36_report.sh` (uses `d36_compare.py`) | `03_run.txt`, `03_worktree.txt`, `03c1_*`, `03c2_*` |
| clean-up | `04_cleanup.sh` | `04_cleanup.txt`: clone and worktree deleted (2026-12-20 19:59 UTC) |

## Clone (`FACT`, `01_clone_utc.txt`)

- `git clone https://github.com/Abdullah-Muz/Rubiknetic.git`: anonymous, no credentials. 16 min 28 s on this host.
  HEAD = origin/main = `8a6273c`; 9,996 tracked files; `.git` 2.0 GB; working tree clean.
- The 34 PR2 record files are tracked (`experiments/E9_scored_g4/pilot_r2/run/results/`).
- `third_party_cad/` is absent, and so is `experiments/D8_alignment/results/tables/`. Both are git-ignored.

## (a) PR2 verdict with the clone's own criteria / verdict code

- `g4_criteria_dump.py` (criteria.py `evaluate_record`, `first_failing_criterion`, `failure_reason`): 7 of 10 pass.
  - s28151: 5.2 drift -> WRONG_LAYER_TURN.
  - s28153: 5.1 ops-recorded -> OTHER.
  - s28157: 5.2 core-rot -> CONTACT_SLIP.
  - The output is **byte-identical** to the committed re-judge dump (`../pr2_rejudge/pr2_criteria_dump.json`, `6a0f764`).
- `verdict.verdict()` with its defaults (`02a_verdict_stdout.txt`): **INVALID**.
  - Integrity lists 35 problems, all `artifact unreadable ... (FileNotFoundError)`: the 35 git-ignored manifest
    artifacts.
  - `criteria.aggregate` still judges every record: G4-1 n 10, pass 7. Under INVALID, `failed` and
    `failure_reasons` are not reported.
- `verdict.verdict(check_artifacts=False)` (`02a_verdict_noart_stdout.txt`): **NOT PASSED**, integrity holds,
  7/10. The per-tour reasons match the list above. This equals the committed D36 section a verdict.
- An earlier run of `pr2_verdict_ro.py` read the per-tour pass from the wrong key. It printed 10/10 under INVALID,
  which was a bug in that helper, not a result. The helper was fixed to read `records` and the whole step was re-run.
  Only the re-run is kept.

## (b) Independent re-judge `tools/verify_g4.py` (`02b_verify_g4_stdout.txt`)

- Exit 0: `G4 re-judge: OK (status NOT PASSED ...)`, passes 7/10.
- 10 of 10 tours agree with criteria.py's dump on pass, reason, first failing criterion and criterion-id set.
- Run-level checks OK. Kill-and-resume evidence: 2 starts, 1 orphan, 1 reconciled ledger line.
- The **git check ran** (an ordinary clone, so no `--skip-git-check`):
  - 45 input files tracked and unchanged at `8a6273c`;
  - frozen paths `2276c24` -> `8a6273c`: 0 changed;
  - no-write check OK.
- Artifacts: 16 of 51 hashed and compared; 35 absent (not hashed). 8.5 s wall, 54 MB peak RSS.
- With `--require-artifacts` (`02b_verify_g4_require_artifacts_stdout.txt`): exit 2, `INPUTS MISSING`, 35 of 51
  artifacts absent.

## (c) D36 report (`03_run.txt`, `03c2_compare.txt`, `03c1_compare.txt`)

The committed report `experiments/D36_pilot_report/results/pr2_pilot_final.*` was made by the PR2-aware `report.py`
of branch `g4-pr2-report`, which adds section h (`round2.py`). Its section b records `head_now` =
`33994962`, that branch's head. Main's `report.py` has no section h. On that branch, `criteria.py`, `verdict.py`,
`integrity.py`, `handoff_pose.py`, `ledger.py` and `carry_slip.py` are byte-identical to main's.

**(c2) `g4-pr2-report` `3399496`**, run from a detached worktree of the clone at `origin/g4-pr2-report` (public
branch), against the clone's records. Exit 0; 45.7 s; 140 MB. The JSON was compared with the committed one after
normalisation (repository roots replaced, runtimes and timestamps dropped):

| section | result |
|---|---|
| meta, status, decisions, pilot | equal |
| a | per-trial rows and `verdict.records` / `blocks` (G4-1 10, pass 7) equal; run-level status **INVALID** here vs NOT PASSED committed, from the 35 missing artifacts only (same as (a) above) |
| b | equal except `PILOT_DONE` mtime (git does not keep mtimes: checkout time here) |
| c, d | equal |
| e | not reproducible: section error "robot MJCF ... absent". The committed section e also has no carry data, because a path error in `carry_slip.analyse_record` stopped it. The carry re-measure lives on `g4-carry-path-fix` (`72c9527`) |
| f | ledger rows equal. The D31 ledger file: 8 of 8 entries equal. The only difference is `stdout_tail`, a fixed-length tail of text that contains paths: the reproduced tail is a suffix of the committed one |
| g, h | equal |

Markdown: 43 differing lines after root replacement. They are the generation time; the INVALID line with the problem lines the
report prints (15 integrity and 10 verdict lines); the PILOT_DONE time; section e; the ledger output folder and time;
and the section runtimes.

**(c1) main's `report.py` `8a6273c`** from the clone: exit 0, 42.4 s, 139 MB. It reports D10 wording (decisions,
section d highlight, section c P-193 note absent) and has no `pilot` or section h. Only section g is equal after
normalisation. So a main-only clone cannot regenerate the committed report; it needs the public `g4-pr2-report`
branch.

## Artifact gaps for a public clone (G7 release question)

- **Robot model (34 files):** `third_party_cad/robot/generated/xarm7_g2_1305+.xml`, its gripper calibration JSON, 7
  `g2_meshes/*_g2.stl`, 9 Menagerie xArm7 STL and 16 xarm_ros2 `xarm7_1305` meshes.
  - git-ignored, so not obtainable from the clone;
  - rebuildable in principle from the BSD-3-Clause UFACTORY sources (REPRODUCE.md section 0.2). That rebuild has never
    been demonstrated, and the mesh tools are not in the lock.
- **Magnet table (1 file):** `experiments/D8_alignment/results/tables/tilt_4x2_1.19T_s1_r8_h1.5_q16x48.npz`.
  - git-ignored;
  - rebuildable with `d8_1b_checks.py --tables-only` (about 8 min), probably not byte-identical (`INFERENCE`), so its
    manifest hash would still fail.
- **What they block:**
  - `verdict.verdict()` with its default artifact check: INVALID;
  - the D36 report's section a run-level status: INVALID;
  - D36 section e: needs the MJCF only;
  - `verify_g4.py --require-artifacts`: exit 2.
- **What they do not block:** the per-tour results (7/10, reasons) through criteria.py, verify_g4 and D36 sections
  a (per-trial), b-d, f-h.
- A release reader can reproduce PR2's 7/10 without the artifacts. They cannot reproduce the run-level "integrity
  holds" without them, or without passing `check_artifacts=False`, for which `verdict.py` has no command-line flag.
