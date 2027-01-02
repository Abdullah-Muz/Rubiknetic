# Reproducing Rubiknetic's recorded results

**What a reader can do with a public clone.** 35 files are not in the repository: 34 files of the robot model and 1 table
of magnet forces (§0.2). A release package with them is planned, not published.

| You want to | Possible today? | What you need | Section |
|---|---|---|---|
| **Check the results from the records** (G1, G2, G3, pilots D10, PR2, PR3 and PR4) | **Yes.** Two things stay open without the 35 files: whether these files are the original ones, and the overall "integrity holds" of the G4 pilots, which reads INVALID | Python 3.12 and the locked packages; 150 MB of memory, 2.1 GB for G1. For G2, G3 and G4 a clone of 1.8 GB is enough (§0.1) | §0.3, §0.6 to §0.9 |
| **Repeat a simulation of the cube alone** (G1) | In principle; not shown on a clean machine | the locked packages and the magnet table, rebuilt in about 8 min; equal physics is expected, equal bytes are not | §0.2, §5.3 |
| **Repeat a simulation with the robot arms** (G2, G4) | **Not with the clone alone** | the magnet table and the robot model | §5.1, §5.2 |
| **Rebuild the robot model** | In principle; **nobody has done it from scratch and compared the result** | two public UFACTORY sources at fixed versions, two packages outside the lock (trimesh, pycollada), two scripts of this repository | §1.4 |
| Measure the gripper or the cube CAD again | **No** | private or unlicensed CAD files; the measured numbers are committed | §0.4 |

**Status (2026-12-10):** groundwork for G7 ([`VALIDATION_PLAN.md`](VALIDATION_PLAN.md) §G7,
[`../phases/PHASE_7_EVALUATION.md`](../phases/PHASE_7_EVALUATION.md)). This is **not** a G7 pass. It covers the two
passed gates (G1 for M7, P-95; G2 128/128, P-144) and where the unscored development work since then is kept. Section 7
lists every command and whether it was run on 2026-12-10. Section 8 lists what still blocks a reproduction on a clean
machine. **Update (2026-12-19):** section 0 is a short guide for a release reader.
It covers the environment, what is and is not in git, the read-only verifiers `tools/verify_g1.py` and
`tools/verify_g2.py` with today's expected output, what the private CAD blocks, and the slim-archive tool.
**Update (2026-12-19, later the same day):** §0.3 and §4.3 add `tools/verify_g3.py`, a records-only re-check of the
numbers behind G3's closure (G3 is closed neutral, P-166; it has no gate verdict to re-check).
**Update (2026-12-19, G4 tooling):** §0.3 and §4.4 add `tools/verify_g4.py`, an independent records-only re-judge of
G4 tour records. **D10 development records only; scored G4 not yet run.** It has been run on the six D10 pilot
records (a smoke run, never a G4 verdict); nothing about G4 here is a gate result.
**Update (2026-12-20, PR2):** §0.6 reproduces the round-2 pilot's 7/10 (P-207) from a fresh public clone of main,
records only: criteria.py, the verdict code, `tools/verify_g4.py` and the D36 report. It also lists the git-ignored
artifacts a public clone lacks.
**Update (2026-12-22, G7 drafts):** §0.6 points to the release drafts in `docs/release/` (artifact bundle README,
third-party notices, checklist, citation draft; nothing released). §0.7 covers PR3 since
2026-12-24.

**Update (2026-12-24, stranger check):** every command of §0.3 and §0.6 that needs no simulation was run in a new public
clone of `main` `49cac47`. §7.1 has the results and the
corrections made here.
**Update (2027-01-01, G4 freeze):** G4's rules are frozen (P-312); the scored run has not been flown. §0.8 has the fourth
pilot and what the freeze changed in the printed output of the four pilots.
**Update (2027-01-01, second stranger check):** the steps without simulation for G1, G2, G3 and the four pilots were followed word for word in a new clone from GitHub.
Three things did not work as written and are corrected here: the small clone of §0.1 lacked a file that G4's judges read since 2026-12-27, the detour of §0.6 through a folder outside the clone,
and a folder missing for §0.7 and §0.8. New: §0.9, the frozen list of the scored tours and the number check of the technical report. **Not tried:** the creation of the environment (the project's existing one was used) and a second computer.

**Labels** (as in `CLAUDE.md`):
- `FACT`: read from a committed file or record, or measured on 2026-12-10 (sections 1-8) or 2026-12-19 (section 0) as
  stated.
- `INFERENCE`: a reading of those facts.
- `PROPOSAL`: a procedure that has not been run.
- `NOT MEASURED`: no record gives the number.

---

## 0. Quick guide for a reader of a release (DRAFT 2026-12-19, G7 groundwork; `PROPOSAL` until G7)

This section is the short path. Sections 1-8 below are the detailed reference, written on 2026-12-10/11; where they
disagree with this section, this section is newer.

What it does:
- It re-checks the two **passed** verdicts, G1 (M7, P-95) and G2 (128/128, P-144), from the committed records,
  without simulation.
- It re-counts the numbers behind G3's closure (B0 24/33, pilot 1 7/33 and 12/33, pilot 2 22/33, fixed/broken pairs,
  the P-155 Stop) from the committed G3 records, without simulation. G3 is closed neutral (P-166), not passed.
- It re-judges G4 tour records with its own code (`tools/verify_g4.py`). The committed G4 runner records are those
  of four pilots: D10 (6 smoke tours, P-193), PR2 (10, P-207; §0.6), PR3 (10, P-223; §0.7) and PR4 (10, P-287; §0.8): **unscored pilot records only; scored G4 not yet run.**
- Nothing about G3-G6 here is a gate result.

Checks behind this section (`FACT`, 2026-12-19, branch `g7-repro-guide` at `main` `da155ab`):
- Each command was checked against the code (argument parsers of `tools/verify_g1.py`, `tools/verify_g2.py`,
  `experiments/D8_alignment/d8_1b_checks.py`).
- The two verifiers were run in a fresh worktree that held only tracked files, with a guard that makes any MuJoCo
  model build or renderer raise. No build was attempted.
- The round-2 G4 pilot was running on the same host. Timings are therefore for a busy machine.

### 0.1 Environment

| Item | Record host (`FACT`, §1.1) | What a reader needs |
|---|---|---|
| OS | WSL2 Ubuntu 24.04 on Windows 11 | Ubuntu 24.04, native or WSL2. Clone to a path **outside OneDrive** (§2). |
| Python | system 3.12.3 (`/usr/bin/python3.12`) | Python 3.12 (`requires-python ==3.12.*`) |
| Packages | `uv.lock`; the record venv equals its Linux resolution (29 distributions) | uv 0.13.5, then `uv sync --locked` (§1.3). Core: `mujoco==4.0.1`, `numpy==2.5.4`, `scipy==1.18.1`; `pytest==9.2.0` in the default `dev` group. The `rl` group is needed for G3 work only. |
| Disk | – | a clone downloads about 2.0 GiB and takes 4.9 GB on disk with its files (2026-12-24). It took 16.5 min on 2026-12-20. An interrupted `git clone` starts again from zero. |
| RAM | 14.8 GB visible to WSL | about 2.1 GB free for the G1 re-check |
| `MUJOCO_GL` | `egl` for offscreen renders | **not needed** for the verdict re-checks or for re-simulation, which build no renderer. The scripts that render set `MUJOCO_GL=egl` themselves (`os.environ.setdefault`): `docs/media/make_gif.py`, `docs/media/render_scene.py`, `experiments/D21_camera_placement/camera_study.py`, `experiments/D27_colour_reader/render.py`. They need a working EGL driver; which system packages provide it on the record host was not recorded (`NOT MEASURED`). |

```bash
# Ubuntu 24.04 / WSL2; a clone outside OneDrive (PROPOSAL: §1.3 has not been run on a clean machine)
curl -LsSf https://astral.sh/uv/0.13.5/install.sh | sh
git clone https://github.com/Abdullah-Muz/Rubiknetic.git ~/src/Rubiknetic && cd ~/src/Rubiknetic
UV_PROJECT_ENVIRONMENT=~/.venvs/rubiknetic uv sync --locked --python /usr/bin/python3.12
PY=~/.venvs/rubiknetic/bin/python
```

`CI` (`.github/workflows/ci.yml`) runs `uv sync --locked` on GitHub's Ubuntu image. That is the existing evidence that
the lock installs cleanly (RELEASE_READINESS §2.2 item 3).

**Small clone, enough to check G2, G3 and G4** (`FACT`, tested 2026-12-24 at `main` `49cac47`): 0.7 GB instead of 4.9 GB
(history 333 MB, files 365 MB), 1 minute. **Since PR4's records are there: 1.8 GB, 3 minutes (2027-01-01).** It needs git 2.25 or newer (tested with 2.43).

```bash
git clone --filter=blob:none --no-checkout https://github.com/Abdullah-Muz/Rubiknetic.git ~/src/Rubiknetic && cd ~/src/Rubiknetic
git sparse-checkout set --no-cone '/*.*' /tools/ /src/ /docs/ '/experiments/*/*.py' /experiments/E8_scored_g2/ \
    /experiments/G3_env/ /experiments/E9_scored_g4/ /experiments/D28_g4_planner/results/ /experiments/D32_carry_slip/ \
    '/experiments/D8_alignment/results/d8_1b_checks*.json' /experiments/D42_carry_fixes/d10_rejudge.json /experiments/D50_verify_g4/ \
    '/experiments/D28_g4_planner/aim_numbers.*' /experiments/D36_pilot_report/ /experiments/D64_scored_plan_checks/results/
git checkout main
```

The last line is new since 2027-01-01. **If `verify_g4.py` or `g4_criteria_dump.py` ends with "No such file or directory: … `aim_numbers.sha256`", your clone was made by an older version of this page:** both judges read that file
since the robot aims (P-284). `git sparse-checkout add` with the three patterns of that line repairs it.

- `verify_g2.py --no-artifacts`, `verify_g3.py`, `g4_criteria_dump.py` and `verify_g4.py --compare` (D10 and PR2, git checks
  on) end with exit 0 and print the same lines as in the full clone, apart from folder names and times. Nothing more was
  downloaded during the checks.
- **Do not use `--depth 1`:** the checks compare with older commits, which such a clone does not have.
- **For G1 as well** (0.9 GB more on disk, 1 more minute):

  ```bash
  git sparse-checkout add /experiments/E7_scored_m7/ /experiments/D15_rounded_edges/results/r3/E1-7/
  ```

  `FACT` (2026-12-24): `verify_g1.py` in this clone gives PASS, 501 records, report equal, **exit 0**, 35.7 s, 2,021 MB. The
  second folder is needed: without it the same tool ended with exit 1, because 58 rows of the table "E1-7 against R3" showed
  "–" instead of the older result, without a warning that a folder was missing.
- **For `tools/check_readme_claims.py` as well** (0.14 GB more, a few seconds):

  ```bash
  git sparse-checkout add /experiments/D31_rl_qualification/results/ /experiments/D26_handoff_pilot/turn_pilot/ \
      /experiments/D42_carry_fixes/p1_scan.json /experiments/D43_a7d_options/results.json
  ```

  `FACT` (2026-12-26, new small clone of the branch `g7-integration`, `aa17f683`): without this line the tool ends with exit 2 and "INPUT MISSING"; with it 20 of 20, exit 0.
- Not enough for: the D36 report, the test suite, simulations. The D31 ledger needs three more folders (§7.2).
- The full clone is a single download of 2.0 GiB.

### 0.2 What is in git and what is not

| Material | In git? | How a reader gets it |
|---|---|---|
| Code (`src/`, `experiments/**/*.py`, `tools/`, `tests/`), pre-registrations, `docs/DECISION_LOG.md` | yes | the clone |
| G1 scored records and report (`experiments/E7_scored_m7/`: `results/`, `results_nomag/`, `RESULTS.md`, `MANIFEST.json`; about 894 MB) | yes | the clone |
| G2 scored records and verdict (`experiments/E8_scored_g2/`: `results/`, `VERDICT.md`, `verdict.json`; 5.6 MB) | yes | the clone |
| Robot model: `third_party_cad/robot/generated/xarm7_g2_1305+.xml`, its gripper calibration JSON, `g2_meshes/*_g2.stl`, and the Menagerie / xarm_ros2 meshes it references | **no** (git-ignored `third_party_cad/`) | Rebuild it from the BSD-3-Clause UFACTORY sources at the commits in `experiments/P2_robot_model/README.md`, with `convert_g2_meshes.py` (needs trimesh 5.2.1 and pycollada 0.9.3, **not in the lock**) and `build_model.py --revision 1305+` (§1.4). This has never been rebuilt from scratch and compared with the G2 manifest hashes. A bundle of the 35 G2 inputs is a pending decision (RELEASE_READINESS §5 D5). |
| Magnet near-field tables (`experiments/*/tables/*.npz`, e.g. `experiments/D8_alignment/results/tables/tilt_4x2_1.19T_s1_r8_h1.5_q16x48.npz`) | **no** (git-ignored caches; own work) | `$PY -B experiments/D8_alignment/d8_1b_checks.py --tables-only` builds the nominal 4×2 mm N35 tables into `experiments/D8_alignment/results/tables/` and stops (`d8_1b_checks.py` `main()`; about 8 min per the D8 README; it imports MuJoCo but builds no scene in this mode). Other sizes: `--size TAG --scale S`. A rebuilt `.npz` is probably not byte-identical to the manifest's (zip timestamps, `INFERENCE`). |
| **Private CAD:** UFACTORY G2 STEP zips, `third_party_cad/robot/g2_step_derived/` (`*.glb`, `step_measurements.json`); GrabCAD cube (`*.snapshot.*.zip`, `third_party_cad/Assembled_Rubiks_Cube.glb`, `m3_hulls_*.json`) | **no, and cannot be shipped** (STEP: no licence; GrabCAD: terms unverified; RELEASE_READINESS §1.1 rows 6-8) | not obtainable from this project |
| Development outputs (`runs/`, `logs/`, render frames; D28 `results/compiled/batch*/` until 2026-12-24, §7.3) | no (git-ignored) | regenerated by the experiment that wrote them |

### 0.3 Re-check the verdicts (no simulation; read-only)

Both tools write nothing:
- a Python audit hook refuses writes under the repository;
- the gate folder is listed before and after the run;
- git is used read-only.

Run them from the repository root, with `PY` set as in §0.1. What each needs: `verify_g3.py` only Python 3.12, no
package at all; `verify_g4.py` also numpy; `verify_g1.py` and `verify_g2.py` the whole environment of §0.1.
`verify_g1.py` needs about 2.1 GB of free memory and has no low-memory mode; for the others 150 MB is enough.

```bash
$PY -B tools/verify_g1.py                    # G1 (M7)
$PY -B tools/verify_g2.py --no-artifacts     # G2, on a clone without the 35 git-ignored inputs
$PY -B tools/verify_g2.py                    # G2 with the artifact SHA-256 check (needs those inputs)
```

Options (`FACT`, the argument parsers): `--repo PATH`, `--skip-git-check` (for a tree without usable git, e.g. an
extracted archive), `--full` (print the whole report), `--max-diff N`. `verify_g2.py` also has `--no-artifacts`.
Exit codes: 0 identical to the committed verdict; 1 different (or a write attempt or a frozen-path difference for G2);
2 an input is missing.

`verify_g1.py` and `verify_g2.py` import the MuJoCo package, because the committed runner modules they load import it.
They build no model and simulate nothing. `verify_g3.py` and `verify_g4.py` run without MuJoCo.

**Expected output (`FACT`, 2026-12-19, tracked files only).**

The expected outputs were made at older commits. In your output `HEAD` is your own commit. The verdict, the counts
and the "equal to committed" lines must be the same.

`verify_g1.py`: exit 0, 85.7 s wall, 2,031 MB peak RSS. The output:
```
G1 verdict (Option A, quantitative/categorical): PASS
records: 501; manifest trials: 501; registered not run: 2; violations: 0; missing: 0
regenerated report equal to committed experiments/E7_scored_m7/RESULTS.md: True
frozen-path check: manifest commit 2708ba4272ef vs HEAD da155abd6e92, 25 pathspecs
  changed between manifest commit and HEAD: 5
    pyproject.toml
    src/rubiknetic/cube_solve/__init__.py
    src/rubiknetic/cube_solve/facelets.py
    src/rubiknetic/cube_solve/solver.py
    uv.lock
  uncommitted or untracked: 0
no-write check of experiments/E7_scored_m7: OK, nothing changed
```
The five changed paths are the additive drift of §8 item 3. G1 has no code check, so they are reported and do not
change the exit code. Accepting them is an open decision (RELEASE_READINESS §5 D6).

`verify_g2.py --no-artifacts`: exit 0, 14.7 s wall, 120 MB peak RSS. The output:
```
scored 128, reported only 10; turn trials 100, failures 0
artifact SHA-256 check: SKIPPED (--no-artifacts)
result equal to committed experiments/E8_scored_g2/verdict.json: True
report text equal to committed experiments/E8_scored_g2/VERDICT.md: True
frozen-path check: manifest commit a3e4c9830656 vs HEAD da155abd6e92, 26 pathspecs
  changed between manifest commit and HEAD: 0
no-write check of experiments/E8_scored_g2: OK, nothing changed
```

`verify_g2.py` without the flag: on a clone it gives **exit 2** in about 2 s. The message is "git-ignored inputs
missing ... `third_party_cad/robot/generated/xarm7_g2_1305+.xml`". This is expected on every public clone and is not a fault. With the original inputs it passed on the record
host (RELEASE_READINESS §2.1: 41/41 artifact hashes match).

When you report a G2 re-check made with `--no-artifacts`, say that the artifact check was not done.

**G3 closure numbers (`tools/verify_g3.py`; added 2026-12-19).** G3 has no gate verdict: it was closed as a neutral
comparison (P-166) after two UNSCORED single-seed SAC pilots were judged against B0 under P-155. The tool re-counts
those numbers from the per-episode records with its own code (details and limits in §4.3).

```bash
$PY -B tools/verify_g3.py                    # G3 closure numbers, with the read-only git check of the inputs
$PY -B tools/verify_g3.py --skip-git-check   # e.g. an extracted archive, or a worktree whose .git WSL cannot open
```

Options (`FACT`, the argument parser): `--repo PATH`, `--skip-git-check`, `--full` (a per-seed pass/fail/void table for
all eight arms). Exit codes: 0 every check passes; 1 any number not reproduced, a record inconsistency, a committed
summary that differs, a changed document quote, an uncommitted or untracked input, or a write attempt; 2 an input is
missing, or git cannot run when the check is not skipped (the last line then says INCOMPLETE, not FAIL).

**Expected output (`FACT`, 2026-12-19, branch `g7-repro-guide` at `c1578b5`, WSL, while the G4 pilot ran).**
`verify_g3.py --skip-git-check`: exit 0 in two runs, 7.0 s and 12.3 s wall (records read over `/mnt/c`), 19 MB peak
RSS (no MuJoCo import). The output, abridged (the
53 `[OK]` claim lines and the 15 `[OK]` summary lines are omitted):
```
records (40 starts per arm, seeds 50000-50039):
  B0            scored 33, void 7, unreadable 0; recorded G2 pass 24, judged pass (P-156 (4)) 24; flags re-derived for 0; problems 0
  ...
  pilot2_final  scored 33, void 7, unreadable 0; recorded G2 pass 22, judged pass (P-156 (4)) 22; flags re-derived for 33; problems 0
  void-start seeds identical in all arms: True [50004, 50005, 50006, 50020, 50024, 50036, 50038]
  episode specification identical to B0's for every seed and arm: True
recount, paired with B0 by seed (a both pass, b B0 failures fixed, c B0 passes broken, d both fail):
  B0            24/33 [55.8, 84.9]; failures [50001, 50002, 50003, 50010, 50027, 50030, 50032, 50033, 50034]
  pilot1_30k    12/33 [22.2, 53.4]; pairs 33: a 12, b 0, c 12, d 9; McNemar p 0.000488; P-155 rule: Stop
  pilot1_50k    7/33 [10.7, 37.8]; pairs 33: a 7, b 0, c 17, d 9; McNemar p 1.53e-05; P-155 rule: Stop
  pilot2_10k    18/33 [38.0, 70.2]; pairs 33: a 18, b 0, c 6, d 9; McNemar p 0.0312; P-155 rule: Stop
  pilot2_20k    13/33 [24.7, 56.3]; pairs 33: a 12, b 1 [50003], c 12, d 8; McNemar p 0.00342; P-155 rule: Stop
  pilot2_30k    11/33 [19.8, 50.4]; pairs 33: a 11, b 0, c 13, d 9; McNemar p 0.000244; P-155 rule: Stop
  pilot2_40k    13/33 [24.7, 56.3]; pairs 33: a 13, b 0, c 11, d 9; McNemar p 0.000977; P-155 rule: Stop
  pilot2_final  22/33 [49.6, 80.2]; pairs 33: a 22, b 0, c 2 [50007, 50018], d 9; McNemar p 0.5; P-155 rule: Stop
  53 of 53 documented numbers reproduced
P-155 verdict for the judged model (pilot2_final, P-156 (4)): Stop; documented (P-158): Stop -> reproduced
document anchors: 22 of 22 quotes found (docs/DECISION_LOG.md, docs/writeup/G3_DRAFT.md, experiments/G3_env/b0_rate/README.md)
git check of the inputs: SKIPPED (--skip-git-check)
no-write check of experiments/G3_env: OK, nothing changed
G3 closure re-check: PASS
```
Without `--skip-git-check` in that worktree, from WSL: exit 2 ("INCOMPLETE"), because the worktree's `.git` file
names a Windows path that WSL's git cannot open. The same check done with Windows git (`git status --porcelain` and
`git ls-files` over the inputs): all 339 input files tracked and unchanged. On an ordinary clone the tool's own git
check runs (tested on a throw-away repository, `tests/test_verify_g3.py`).

**G4 tour records (`tools/verify_g4.py`; added 2026-12-19). D10 development records only; scored G4 not yet run.**
The tool re-judges a G4 run folder from its records with its own code, written from the pre-registration text
(revision-3 candidate on `g4-freeze-prep`); it never imports `criteria.py`, `verdict.py`, `integrity.py` or the
executor (details and limits in §4.4). Default input: the D10 pilot (`experiments/E9_scored_g4/pilot_d10/`).

```bash
$PY -B tools/verify_g4.py                               # the D10 pilot records (default folder and trials file)
$PY -B tools/g4_criteria_dump.py > /tmp/crit_d10.json   # criteria.py's per-tour output, in its own process
$PY -B tools/verify_g4.py --compare /tmp/crit_d10.json  # add --skip-git-check only for a tree without usable git
$PY -B tools/verify_g4.py --results DIR --trials FILE   # another run folder (e.g. the scored run, once it exists)
```

Options (`FACT`, the argument parser): `--repo PATH`, `--results DIR`, `--trials FILE`, `--compare FILE`,
`--skip-git-check`, `--require-artifacts` (exit 2 if a manifest artifact is absent; by default absent git-ignored
artifacts are listed and not hashed), `--full` (every failure of every tour). Exit codes: 0 every run-level check passes
and the re-judge agrees with every comparison given; 1 an INVALID cause, a disagreement with criteria.py's output, an
uncommitted or untracked input, or a write attempt; 2 an input is missing, or git cannot run when its check is not
skipped. The re-judged status itself (PASS / NOT PASSED / INCOMPLETE) does not set the exit code.

**Expected output on the D10 records (`FACT`, 2026-12-19, branch `g7-repro-guide` at `69a6bb0`, WSL, while the G4
pilot ran).** `verify_g4.py --skip-git-check --compare <dump>`: exit 0, 2.6 s wall, 50 MB peak RSS; the dump itself
exit 0. On an ordinary clone run it without `--skip-git-check`: 30 input files
unchanged, 13 frozen paths changed since the pilot (reported only), exit 0 (2027-01-01). Since the freeze each stopped tour also shows a second reason, "(stopped clean tour, P-202 (2))", and the run list has 97 paths instead of 82 (§0.8). The output, abridged (the per-failure detail lines are omitted):
```
mode: smoke (manifest commit e3fa63bd6e673b7a10ad7506314fd49247cb27b7+smoke); 6 registered trials, 6 records, 2 start(s)
kill-and-resume evidence: 2 starts; orphans moved to _interrupted/ and logged: 1; reconciled ledger lines: 1
artifacts: 12 of 47 hashed and compared; 35 absent here (not hashed)
  note: start 2 ran at HEAD 44f2bd0873a4, not the manifest commit e3fa63bd6e67
  note: s28145: written by start 1, ledgered by start 2 (reconciled at a resume)
run-level checks (§5.6, §7.1, §7.3): OK
  s28145 c1       clean PASS; handoff pose max 0.076 mm / 0.534 deg over 14
  s28146 straddle clean PASS; handoff pose max 0.330 mm / 0.342 deg over 16
  s28147 c1       clean FAIL; first 5.1 ops-recorded -> OTHER; ids 5.1 ops-recorded, 5.3 contacts, 5.3 A7d-drop, 5.4 ops-completed, 5.4 safe-stop, 5.4 final-state
  s28148 straddle clean FAIL; first 5.1 ops-recorded -> OTHER; ids 5.1 ops-recorded, 5.3 A7d-drop, 5.4 ops-completed, 5.4 safe-stop, 5.4 final-state
  s28149 c1       clean FAIL; first 5.1 ops-recorded -> OTHER; ids 5.1 ops-recorded, 5.3 support, 5.3 contacts, 5.3 retries, 5.4 ops-completed, 5.4 safe-stop, 5.4 final-state
  s28150 straddle clean FAIL; first 5.1 ops-recorded -> OTHER; ids 5.1 ops-recorded, 5.3 A7d-drop, 5.4 ops-completed, 5.4 safe-stop, 5.4 final-state
re-judged status: NOT PASSED (smoke run: never a G4 verdict, rev3 §5.6); passes 2/6
comparison with experiments/D42_carry_fixes/d10_rejudge.json (committed; criteria.py pass and reason): 6 of 6 tours agree (pass, reason)
comparison with <dump> (criteria.py, separate process): 6 of 6 tours agree (pass, reason, first failing criterion, criterion-id set)
frozen-path list: manifest frozen_paths (52) differ from experiments/E9_scored_g4/run.py FROZEN_PATHS (82) read as text (smoke run: reported only)
no-write check of .../pilot_d10/run/results: OK, nothing changed
G4 re-judge: OK (status NOT PASSED (smoke run: never a G4 verdict, rev3 §5.6))
```
Without `--skip-git-check` in this worktree, from WSL: exit 2 ("INCOMPLETE"), as for `verify_g3.py` (the worktree's
`.git` file names a Windows path). The same check with Windows git: all 30 input files (22 in the results folder, the
trials file, the 6 compiled plans, the D42 re-judge) tracked and unchanged; 12 manifest frozen paths changed between
the manifest commit `e3fa63b` and HEAD, which a smoke run reports and does not judge (later G4 work, P-193 to P-199).

### 0.4 What cannot be reproduced without the private CAD, and what needs other inputs

| Task | Needs | Reproducible by a reader? |
|---|---|---|
| G1 and G2 verdicts from the records (§0.3) | the clone | **yes** (the G2 artifact step only with the 35 inputs) |
| G3 closure numbers from the records (§0.3, §4.3) | the clone | **yes** (nothing git-ignored is read) |
| G2 artifact check; any G2/G4 simulation; G2 scene tests (`G2_REQUIRE_SCENE=1`) | the robot model (BSD-3-Clause sources, rebuilt as in §0.2) and a near-field table | yes in principle, by rebuilding. **Never demonstrated end to end**, and the mesh tools are not locked. |
| G1/M7 self-check and simulations with magnets; `tests/test_scored_m7.py::test_counts` | near-field tables (`--tables-only`) | yes (rebuild; byte identity unlikely, physics expected equal: `INFERENCE`) |
| Re-measuring the gripper pad geometry (`experiments/P2_robot_model/measure_g2_step.py`) | the UFACTORY G2 STEP files | **no**. `build_model.py` does not read them; the measured offsets are constants in its source (`FACT`). |
| Re-deriving the cube dimensions from the GrabCAD model: D3 M3 prototype (`experiments/D3_m3_prototype/run.py`, `tools/decompose_cad.py`, `tools/kdop_clip.py`), ER4 fit (`experiments/ER4_core_magnet_fit/er4_fit_geometry.py`), ER9 side checks (`side_checks/realfit/`) | the GrabCAD cube files | **no**. The measured numbers are committed (`src/rubiknetic/cube_physics/magnets.py` `REAL_RADIUS`, the ER4/ER9 records). |
| Bit-identical re-simulation on other hardware | – | not claimed: shown on one host only (§8 item 4) |

`INFERENCE`:
- No gate verdict and no gate simulation depends on the private CAD. It was used for measurements whose results are
  committed.
- What a reader cannot repeat is those measurements themselves.

### 0.5 Slim archive (`PROPOSAL`, RELEASE_READINESS §5 D4 (b))

`tools/make_release_archive.py` selects code, docs, the G1/G2 scored folders and the small experiment files of one
commit. It takes them from git's object store only, so git-ignored and private files cannot enter.
- It refuses if a private pattern is tracked.
- It is a dry run by default.
- With `--write --out FILE.tar.gz` it builds a deterministic archive with an `ARCHIVE_MANIFEST.json`.
- It never uploads anything.
- Tests: `tools/test_make_release_archive.py` (synthetic repository; run by hand).

Dry run at `main` `da155ab` (`FACT`, 2026-12-19): 9,000 files, 1.01 GB kept, of which the G1/G2 folders are 1,105
files and 899.9 MB. It drops 962 files, 1.79 GB of larger development data, which stays in the tagged repository.

Built once with `--write` into a scratch folder outside the repository:
- 254.6 MB compressed, 978 MB extracted; 286 s to build.
- In the extracted tree, `tools/verify_g2.py --skip-git-check --no-artifacts` gave exit 0 (10.6 s, 120 MB), identical
  to the committed verdict.
- `tools/verify_g1.py --skip-git-check` gave exit 0, PASS 501/501, report identical (75.7 s, 2,020 MB).
- So the slim archive is enough to re-check both verdicts (`FACT`). `--skip-git-check` is needed there because the
  archive has no `.git`. The archive was deleted afterwards; nothing was uploaded.

**G3 inputs in the archive (`FACT`, 2026-12-19, dry run with `--list` at `g7-repro-guide` `c1578b5`; no archive built).**
- The dry run selects 9,011 files, 1.01 GB (drops 962 files, 1.79 GB); 2.4 s, 81 MB peak RSS.
- Every file `tools/verify_g3.py` reads is kept: 339 of 339 (its `input_paths()`: 320 episode records, 8 eval / B0
  `summary.json`, 7 analysis `summary.json`, the B0 README, `docs/DECISION_LOG.md`, `docs/writeup/G3_DRAFT.md`,
  `experiments/E8_scored_g2/trials.py`), plus `tools/verify_g3.py`, `tools/verify_g1.py` and
  `tests/test_verify_g3.py`. Those inputs total 9.0 MB; `experiments/G3_env/` as a whole keeps 983 files, 14.6 MB.
- The records are kept by the size rule (`small experiment file`, up to 256 KiB), not by an explicit gate-folder rule;
  the largest is 53 KB (`train/pilot2/eval_ck10000/ep_50025.json`). `PROPOSAL`: add `experiments/G3_env/` record
  folders to `GATE_DIRS`, or a test that asserts `verify_g3`'s inputs are kept, so a later, larger record cannot drop
  out silently.
- No full archive was built for this check: the G4 pilot shared the machine. `INFERENCE`: the tool needs only those
  files, because `tests/test_verify_g3.py` runs it with exit 0 on a temporary folder that holds exactly
  `input_paths()` and nothing else (`--skip-git-check`, as in an extracted archive).
- The dry run was made from WSL with `GIT_DIR` set to the worktree's git directory, because WSL's git cannot follow
  the worktree's Windows `.git` path; the tool reads git's object store only.

### 0.6 PR2 reproduction from a fresh public clone (`FACT`, 2026-12-20; records only)

The round-2 pre-freeze pilot (PR2, seeds 28151-28160) is an UNSCORED smoke run, never a G4 verdict (P-207: FAIL
7/10). Its result was re-derived from a fresh anonymous clone of `main` (`8a6273c`), with nothing simulated, compiled,
replayed or rendered, and no MuJoCo model built. Scripts, outputs and the full comparison are in
`experiments/D50_verify_g4/pr2_clean_clone/`. The clone was deleted afterwards.

Host: WSL Ubuntu-24.04, `PY=~/.venvs/rubiknetic/bin/python`, `OMP_NUM_THREADS=1`, one Python process at a time.

```bash
git clone https://github.com/Abdullah-Muz/Rubiknetic.git C && cd C          # 16.5 min here; 9,996 files, .git 2.0 GB
R=$PWD/experiments/E9_scored_g4/pilot_r2
# (a) criteria.py per tour, and the run-level verdict code (verdict.verdict(); nothing is kept)
$PY -B tools/g4_criteria_dump.py --results $R/run/results > /tmp/pr2_dump.json
$PY -B tools/g4_verdict_ro.py                  # verdict.verdict() defaults (artifact check on)
$PY -B tools/g4_verdict_ro.py --no-artifacts   # verdict.verdict(check_artifacts=False)
# (b) independent re-judge (git check on: an ordinary clone)
$PY -B tools/verify_g4.py --results $R/run/results --trials $R/trials.json --compare /tmp/pr2_dump.json
# (c) D36 report: that branch is merged, so main's report.py now has section h (checked 2026-12-23, no worktree needed)
$PY -B experiments/D36_pilot_report/report.py $R/run/results --logs $R/logs --trials $R/trials.json \
    --name pr2_pilot_final --out-dir experiments/D36_pilot_report/out_repro
```

*Changed on 2027-01-01:* this page used to copy the tools into a folder outside the clone. `verify_g4.py` no longer runs from there: it reads the checksum of the aiming numbers from the clone it lies in. Run it from the clone's own `tools/`.

Results of 2026-12-20; on 2027-01-01 the same, except that s28153 now reads CONTACT_SLIP and 18 frozen paths have changed (§0.8):

| check | result |
|---|---|
| (a) `g4_criteria_dump.py` | 7/10 pass. s28151 5.2 drift -> WRONG_LAYER_TURN; s28153 5.1 ops-recorded -> OTHER; s28157 5.2 core-rot -> CONTACT_SLIP. **Byte-identical** to the committed re-judge dump (`pr2_rejudge/pr2_criteria_dump.json`). 1.4 s, 39 MB |
| (a) `verdict.verdict()`, defaults | **INVALID**: 35 integrity problems, all `artifact unreadable` (the git-ignored manifest artifacts). The records are still judged: G4-1 n 10, pass 7. About 16 s, 127 MB |
| (a) `verdict.verdict(check_artifacts=False)` | **NOT PASSED**, integrity holds, 7/10, same three reasons: equal to the committed D36 section a |
| (b) `verify_g4.py --compare` | exit 0, NOT PASSED 7/10. 10 of 10 tours agree with criteria.py (pass, reason, first failing criterion, criterion-id set). Git check of 45 inputs OK; frozen paths `2276c24` -> `8a6273c` 0 changed (at `49cac47`: 5 changed, the approved c1-only scoring change; reported only); 16 of 51 artifacts hashed, 35 absent. 8.5 s, 54 MB |
| (b) `verify_g4.py --require-artifacts` | exit 2 (INPUTS MISSING: 35 of 51 artifacts absent) |
| (c) D36, `g4-pr2-report` `3399496` | exit 0, 45.7 s, 140 MB. JSON vs committed, with roots, timestamps and runtimes normalised: meta, status, decisions, pilot, **c, d, g, h equal**. **a**: per-trial rows, records and blocks equal; run-level status INVALID instead of NOT PASSED (the 35 artifacts). **b**: equal except the `PILOT_DONE` mtime (checkout time). **f**: rows equal, the D31 ledger file 8/8 entries equal; only the fixed-length `stdout_tail` window is shifted by path lengths. **e**: not reproducible (robot MJCF absent); the committed e holds no carry data either (path error) |
| (c) D36, main's `report.py` *(on 2026-12-20; the branch is merged since, see the comment in the commands)* | runs (exit 0) but with D10 wording and no `pilot` / section h. Only section g is equal, so the committed report needs the public `g4-pr2-report` branch |

`report.py` writes `experiments/D36_pilot_report/out_repro/` into the clone (untracked; it may be deleted). Its last line
"sections with errors: ['e_carry_slip']" is expected without the robot model.

Artifact gaps (G7 release question):
- **Robot model, 34 files** (`third_party_cad/robot/generated/xarm7_g2_1305+.xml`, its gripper calibration JSON,
  the G2 / Menagerie / xarm_ros2 meshes). git-ignored, so not in a public clone. Rebuildable in principle as in §0.2;
  that rebuild has never been demonstrated.
- **Magnet table, 1 file** (`experiments/D8_alignment/results/tables/tilt_4x2_1.19T_s1_r8_h1.5_q16x48.npz`).
  git-ignored. It can be rebuilt with `--tables-only`, probably not byte-identical (`INFERENCE`), so its manifest
  hash would still not match.
- Without them a reader reproduces PR2's 7/10 and every per-tour reason (criteria.py, verify_g4, D36 a per-trial, b-d,
  f-h). The reader does not reproduce the run-level "integrity holds". `verdict.py` and `report.py` have no flag to
  skip the artifact check; only the Python call `check_artifacts=False` does.
- `PROPOSAL` for G7 (a user decision):
  - ship the 35 inputs as a release bundle (RELEASE_READINESS §5 D5); or
  - add an explicit, reported artifact-skip option to the verdict for release readers; or
  - document INVALID-by-missing-artifacts as the expected public-clone result.
- Update 2026-12-22: P-213 (user, 2026-12-20) approved the first option in principle (a separate release asset with
  the licence notices, never committed); channel, the +3 mm pad value and the V1/V2 checks are still open. Drafts:
  [`release/ARTIFACT_BUNDLE_README.md`](release/ARTIFACT_BUNDLE_README.md) (contents, unpacking, checksums, licences),
  [`release/THIRD_PARTY_NOTICES.md`](release/THIRD_PARTY_NOTICES.md),
  [`release/G7_RELEASE_CHECKLIST.md`](release/G7_RELEASE_CHECKLIST.md). Until a bundle is released, INVALID in (a)
  means only that the 35 git-ignored inputs are absent; it is not a run fault.

### 0.7 PR3 reproduction from a fresh public clone (`FACT`, 2026-12-24; records only)

The round-3 pre-freeze pilot (PR3: ten tours, seeds 28163-28172, one-layer receives c1 only) is an UNSCORED smoke run, never a G4 verdict. **It passed 10 of 10, but only under an exception (V8)** that was decided after launch and before any result was seen; the user accepted
it on these terms (P-223; exception P-222; disclosure P-224). Records, logs and report are on `main` since `4b5c2d7d`. Everything below was run in a new small clone of `main` `876bc59e` (command of §0.1 plus `/experiments/D36_pilot_report/`); nothing was simulated.

```bash
R=$PWD/experiments/E9_scored_g4/pilot_r3; C=experiments/D36_pilot_report/results/pr3_pilot_final_v8
# (a) criteria.py per tour
$PY -B tools/g4_criteria_dump.py --results $R/run/results > /tmp/pr3_dump.json && cmp /tmp/pr3_dump.json ${C}_criteria_dump.json
# (b) independent re-judge, git check on
$PY -B tools/verify_g4.py --results $R/run/results --trials $R/trials.json --compare /tmp/pr3_dump.json
# (c) the D36 report (writes experiments/D36_pilot_report/out_repro/, untracked, may be deleted)
$PY -B experiments/D36_pilot_report/report.py $R/run/results --logs $R/logs --trials $R/trials.json --name pr3_check --out-dir experiments/D36_pilot_report/out_repro
# (d) the statements written before PR3; checker and its stored output are still on a branch
T=$(mktemp -d); mkdir -p $T/experiments/D58_pr3_rca
git show origin/g4-post-pr3-plan:experiments/D58_pr3_rca/check_pr3_readings.py > $T/experiments/D58_pr3_rca/check_pr3_readings.py
$PY -B $T/experiments/D58_pr3_rca/check_pr3_readings.py --records $R/run/results/PR3 --pr3-results-exist --pilot-done $R/logs/PILOT_DONE --plan-root $PWD --out $T/readings.json
```

| Check | Result on 2026-12-24 |
|---|---|
| (a) `g4_criteria_dump.py` | exit 0, 1 s, 40 MB; 10 of 10 pass; `cmp` prints nothing: byte-identical |
| (b) `verify_g4.py --compare` | exit 0, 1.5 s, 57 MB. PASS 10/10; 10 of 10 tours agree; 45 input files tracked and unchanged; 0 frozen paths changed since the launch commit `49cac47f` (since the freeze 18, reported only, §0.8); 16 of 51 artifacts hashed, 35 absent |
| (b) with `--require-artifacts` | exit 2, 35 of 51 artifacts absent (expected without the release package) |
| (c) D36 report | exit 0, 12 s, 160 MB. The ten tour results and the **FAIL of the kill-and-resume check** are as in the committed report. The run-level status reads INVALID instead of PASS, because the 35 files are absent; no section e for the same reason |
| (d) statements before PR3 | exit 0, 0.4 s. No failure event; P1, P2, P5, P6 held; P3 not tested; **P4 and P7 falsified.** Equal to the committed `pr3_pilot_final_v8_readings.json` (`g4-post-pr3-plan`, `4c450fbf`) except for folder names |

- **What these commands do not say:** `verify_g4.py` and `criteria.py` judge the tours and know nothing of the exception. That PR3 passes *only* under V8 follows from (c), section h, together with P-222: under the rules in force at the crash the run would have failed.
- **In a small clone the tables of (c) that pool PR3 with older runs are smaller,** because the older records are missing; the report does not warn. The rows for PR3 alone are right.
- The 35 absent files are the ones of §0.2, with the same SHA-256 as for PR2 and PR4: one release package serves all four pilots.
- That the files `PILOT_DONE` and the three start logs exist does not show when the run ended; see the end line in `start3.log`.

### 0.8 PR4, and the four pilots since the freeze (`FACT`, 2027-01-01; records only)

The fourth pilot (PR4: ten tours, seeds 28173-28182, one-layer receives only) is an UNSCORED smoke run, never a G4 verdict. It passed 10 of 10 without an exception (P-287, P-288). Run in a local clone at the freeze commit `caa08d32`, and again the same day in a new small clone from GitHub (§0.1); nothing was simulated. **The same robot fails the development tour 887114** (P-271, P-285); that tour is not among these records.

```bash
R=$PWD/experiments/E9_scored_g4/pilot_r4
$PY -B tools/g4_criteria_dump.py --results $R/run/results > /tmp/pr4_dump.json && cmp /tmp/pr4_dump.json experiments/D36_pilot_report/results/pr4_pilot_final_criteria_dump.json
$PY -B tools/verify_g4.py --results $R/run/results --trials $R/trials.json --compare /tmp/pr4_dump.json
# the reading by the round's own pass rule, the table of all turns, and the D36 report
C=experiments/D36_pilot_report/results/pr4_pilot_final; T=$(mktemp -d)
$PY -B $R/reading.py $C.json $R/trials.json ${C}_rejudge.json $T/reading.json && cmp $T/reading.json ${C}_reading.json
$PY -B $R/turn_reading.py $R/run/results $R/trials.json --out $T/turns.json && cmp $T/turns.json ${C}_turns.json
$PY -B experiments/D36_pilot_report/report.py $R/run/results --logs $R/logs --trials $R/trials.json --name pr4_check --out-dir experiments/D36_pilot_report/out_repro
```

| Check | Result on 2027-01-01, small clone from GitHub |
|---|---|
| `criteria.py` per tour | `cmp` prints nothing: byte-identical |
| `verify_g4.py --compare` | exit 0, PASS 10/10, 10 of 10 tours agree; 45 input files tracked and unchanged; 16 of 51 artifacts hashed, 35 absent; 1 s, 59 MB |
| `reading.py` | "READING: PASS"; `cmp` prints nothing. It reads the two committed reports, not the records |
| `turn_reading.py` | 27 aimed half turns; `cmp` prints nothing |
| D36 report | exit 0, 12 s, 163 MB. Status, resources, turns and the round's own section are equal. The run-level status reads INVALID because the 35 files are absent; no section e for the same reason; tables that pool older rounds are smaller in a small clone, without a warning |

**What the freeze changed in the output** (the same commands for D10, PR2 and PR3, same clone: exit 0, the same tours pass, both programs agree):
- The frozen list has 97 paths; 13 (D10), 18 (PR2, PR3) and 16 (PR4) of a pilot's own list have changed since its launch. A pilot reports that and does not judge it.
- A tour that stopped is now also given the cause behind the stop (P-202 (2)). So PR2's s28153 reads CONTACT_SLIP instead of OTHER, and the dump of PR2 is no longer byte-identical to the one of §0.6; only this word differs. PR3's dump is unchanged.

### 0.9 The 30 scored tours and the number check of the report (`FACT`, 2027-01-01; nothing flown, nothing simulated)

The scored run of G4 has not been flown. Its rules, the list of its 30 tours and the distances of their plans are public since before the run, so a reader can check later that nothing was exchanged.

```bash
D=experiments/D64_scored_plan_checks
$PY -B experiments/E9_scored_g4/scored_list.py                       # the list against its rules
$PY -B $D/gap_check.py confirm --code $PWD --result $D/results/scored_g4_gaps.json --list experiments/E9_scored_g4/scored_trials.json \
    --pin ebe5449afab9fa8666f9ffb78af1149e3696cac8f432fd0e1b02efde121ed961      # checksum of the measuring programs, P-299
# the numbers of the technical report against their sources (needs seven more folders, a few MB)
git sparse-checkout add '/experiments/*.md' /experiments/G7_techreport_checks/ /experiments/D45_drop_injection/ /experiments/D67_g4_round4/ \
    /experiments/D73_drift_margin/ /experiments/D75_early_release_margin/ /experiments/D76_before_the_scored_choice/
V=experiments/G7_techreport_checks
python3 -I $V/verify_rows_p276_p312_2027-01-01.py docs/G7_TECH_REPORT_DRAFT.md . README.md > /tmp/rows_new.md; echo $?
python3 -I $V/verify_rows_p229_p275_2026-12-27.py docs/G7_TECH_REPORT_DRAFT.md . README.md > /tmp/rows_old.md; echo $?
```

- `scored_list.py`: "undecided: none", "problems: none", exit 0. Without the folder `D64_scored_plan_checks/results/` it reports two problems (rule R11) and exit 1.
- `gap_check.py confirm`: 30 plans, 0 touches, 0 not measured, 0 out of reach, exit 0. It compares stored distances with the plans and the list. **It measures nothing again:** that needs the robot model (35 files).
- The two number checks end with 0 and "0 mismatches". They read older commits with `git show`; in a small clone git fetches those few files by itself, so a network connection is needed.
- **Not possible from a clone:** to compile the plans again (the planner needs the robot model).

---

## 1. Environment

### 1.1 Recorded environment (`FACT`)
Every record and manifest under `experiments/E7_scored_m7/results*` (G1, 504 JSON files) and
`experiments/E8_scored_g2/results` (G2, 139 JSON files) carries the same environment block:

| Item | Value |
|---|---|
| OS | WSL2 Ubuntu 24.04 (`Linux-6.18.58.1-microsoft-standard-WSL2-x86_64-with-glibc2.39`) on Windows 11 |
| CPU | AMD Ryzen 7 250 w/ Radeon 780M Graphics, 16 logical CPUs (G2 records `n_cpu: 16`) |
| Python | 3.12.3 |
| MuJoCo | 4.0.1 |
| NumPy | 2.5.4 |
| SciPy | 1.18.1 |

RAM visible to WSL on 2026-12-10: 14.8 GB, plus 4 GB swap.

The records name only these four packages. Runners compare them on resume (`ENV_COMPARED`: mujoco, numpy, scipy,
python, cpu). They do not record pytest or any other package.

### 1.2 Dependency lock (`FACT`)
- The lock is **`pyproject.toml` + `uv.lock`** (uv lock format revision 5, `requires-python ==3.12.*`).
- CI ([`.github/workflows/ci.yml`](../.github/workflows/ci.yml)) installs with uv **0.13.5** and `uv sync --locked`.
- There is no `requirements*.txt` and none was added: `uv.lock` is the single source.
  - `PROPOSAL`: if a pip-only path is ever wanted, generate the file from the lock with
    `uv export --locked --format requirements-txt`. This was not run.

**The venv the records were produced in, `~/.venvs/rubiknetic` (WSL), inspected read-only on 2026-12-10:**
- `pyvenv.cfg`: created by uv 0.13.5 from `/usr/bin` (the Ubuntu 24.04 system Python 3.12.3).
- It has no pip. The packages were listed with `importlib.metadata`.
- 29 distributions are installed. **They equal the Linux resolution of `uv.lock` exactly.** `colorama` is the one
  package in the lock that is not installed; the lock lists it for Windows only.
- `rubiknetic` is an editable install pointing at `file:///mnt/c/dev/Rubiknetic`.
- Install dates in `site-packages` (`FACT`) and their reading:
  - 2026-11-12: the core and dev packages.
  - 2026-11-28: the `rl` group (P-149: `uv sync --locked --group rl --inexact`) and the re-installed editable
    `rubiknetic`.
  - `INFERENCE`: the G1 run (2026-11-26) and the G2 run had the core and dev packages only. The RL packages were added
    afterwards and are not imported by the G1/G2 code paths.

| Group | Packages (pinned in `uv.lock`) | Needed for |
|---|---|---|
| core (`[project] dependencies`) | `mujoco==4.0.1` (pulls `mujoco-core`, `mujoco-studio`, `mujoco-studio-wasm` 4.0.1, `glfw` 2.11.0, `pyopengl` 3.1.10, `websockets` 17.4), `numpy==2.5.4`, `scipy==1.18.1` | every simulation, every runner and verdict script, D26–D31 analysis |
| `dev` (installed by a default `uv sync`) | `pytest==9.2.0` (`iniconfig` 2.3.1, `packaging` 26.3, `pluggy` 1.7.0, `pygments` 2.21.0; `colorama` 0.4.6 on Windows only) | the test suite |
| `rl` (only with `--group rl`) | `stable-baselines3==2.9.2`, `gymnasium==1.4.0`, `torch==2.15.0+cpu` (CPU index), with `cloudpickle` 3.1.3, `farama-notifications` 0.0.6, `filelock` 4.3.2, `fsspec` 2026.9.0, `jinja2` 3.1.6, `markupsafe` 3.0.4, `mpmath` 1.3.0, `networkx` 3.7, `setuptools` 84.2.1, `sympy` 1.14.0, `typing-extensions` 4.16.0 | G3 only (`experiments/G3_env`, `tests/test_g3_*`) |
| **not in the lock** | `trimesh` 5.2.1, `pycollada` 0.9.3 (robot G2 mesh conversion); `cascadio` 0.1.1 (gripper STEP measurement); `matplotlib`, `trimesh` and others in some early diagnostics (D3, D4, D5, ER4, ER9 side checks, a G3 plot) | regenerating the robot model (§1.4); old diagnostics. **Not needed for the G1/G2 verdicts or the tests** |

The analysis and verdict scripts for G1, G2 and D31 import only numpy, scipy and the standard library, plus
repository code.

### 1.3 Creating the environment on a clean machine (`PROPOSAL`; not run, since nothing may be installed)
Ubuntu 24.04 (native or WSL2). Clone to a path that is **not** inside a OneDrive folder.

```bash
# uv 0.13.5, the version CI and the existing venv use
curl -LsSf https://astral.sh/uv/0.13.5/install.sh | sh

cd ~/src/Rubiknetic                   # a clone outside OneDrive
# core + dev (pytest), from the committed lock, with the system Python 3.12.3 as on the record host
UV_PROJECT_ENVIRONMENT=~/.venvs/rubiknetic uv sync --locked --python /usr/bin/python3.12
# only if G3 work is to be reproduced:
UV_PROJECT_ENVIRONMENT=~/.venvs/rubiknetic uv sync --locked --group rl --python /usr/bin/python3.12
```

- **Warning:** `uv sync` is exact by default. A later plain `uv sync --locked` against a venv that has the `rl` group
  **uninstalls** the RL packages. Add `--group rl` (or `--inexact`, as P-149 did) to keep them.
- Every command below uses `~/.venvs/rubiknetic/bin/python` from the repository root in WSL.

### 1.4 Inputs that are not in the repository (git-ignored; `FACT` from `.gitignore` and the files named)
| Input | Used by | How to obtain |
|---|---|---|
| `third_party_cad/robot/generated/xarm7_g2_1305+.xml` and `_gripper_calibration.json`, the `g2_meshes/*_g2.stl`, and the Menagerie and xarm_ros2 meshes the XML references | every G2 trial; 4 scene tests in `tests/test_scored_g2.py`; the G2 verdict's artifact check | Sources: MuJoCo Menagerie `ufactory_xarm7` (HEAD `370c43965323…`) and xArm-Developer `xarm_ros2` branch `humble` (HEAD `ac736c92b02d…`); BSD-3-Clause © UFACTORY. Steps: convert the G2 `.dae` meshes with `experiments/P2_robot_model/convert_g2_meshes.py` (needs trimesh/pycollada, not locked), then run `experiments/P2_robot_model/build_model.py --revision 1305+`. The exact URLs, revisions and hashes are in `third_party_cad/robot/SOURCES.md`, which is itself git-ignored, so a reader does not have it. The commit hashes also appear in [`../experiments/P2_robot_model/README.md`](../experiments/P2_robot_model/README.md); the full ids and source addresses are in [`G7_LICENCE_AUDIT.md`](G7_LICENCE_AUDIT.md), rows S2 and S5. The UFACTORY G2 STEP files have no licence; they were used for measurements only and must not be redistributed. |
| `experiments/D8_alignment/results/tables/tilt_4x2_1.19T_s1_r8_h1.5_q16x48.npz` (magnet near-field table) | every M7 trial with magnets (G1, G2, D26, D28); `tests/test_scored_m7.py::test_counts` | `python experiments/D8_alignment/d8_1b_checks.py --tables-only` rebuilds the nominal 4×2 N35 tables. The D8 README gives about 8 min. Other sizes use `--size TAG --scale S`. |
| `third_party_cad/*.glb`, `m3_hulls_*.json`, `*.snapshot.*.zip` (GrabCAD cube) | M3 prototype work only (D3) | GrabCAD terms; not redistributable. Not needed for M7, G1 or G2 (`INFERENCE`: no G1/G2 frozen path or artifact names them). |

The G2 manifest (`experiments/E8_scored_g2/results/MANIFEST.json`, key `artifacts`) stores the SHA-256 of 41 files.
35 of them are these git-ignored inputs; the other 6 are the committed `experiments/D8_alignment/results/d8_1b_checks*.json`.
Check a rebuilt copy against it (§4.2).

---

## 2. WSL launch rules (from incidents recorded in the project)
1. **Use a repository path outside OneDrive.** The G1/G2 runners refuse to start if any path they read or write
   resolves into a folder named `OneDrive…`, or if `rubiknetic` is imported from another checkout (`location_problems`
   in `E5_scored_m5/run.py` and `E8_scored_g2/run.py`). The working copy is `C:\dev\Rubiknetic`, which is
   `/mnt/c/dev/Rubiknetic` in WSL. The OneDrive copy is stale.
2. **Run long jobs in the foreground of your own WSL terminal.** Do not run them in a Claude Code background shell:
   - D28 lost runs 28131, 28141 and 28129 to Claude Code's memory-pressure reaper (`D28_g4_planner/README.md`, lines
     198, 236, 326).
   - The rest of those runs went through from the user's own WSL terminal.
   - Do not detach with `setsid`/`nohup` either. That is the current rule, although `D26` `turn_dev3` once used
     `setsid nohup`, and `D28`'s `run_feasibility.sh` says "detached".
   - A process started from a `wsl ... &` call ends when that call ends (D26 README, line 914).
3. **From Git Bash, prefix `MSYS_NO_PATHCONV=1`** so `/mnt/...` arguments are not rewritten into Windows paths. Put
   multi-line logic in a script file rather than inline `bash -c` with escaped `$` variables, for example:
   `MSYS_NO_PATHCONV=1 wsl -d Ubuntu-24.04 -- bash /mnt/c/path/to/script.sh`.
4. **Memory is shared with everything else in WSL and Windows.**
   - Pilot 4 of G2 had three `OSError: [Errno 12] Cannot allocate memory` while another project ran.
   - D26's pilot was interrupted once by Windows memory pressure.
   - The G2 runner refuses to start with less than 2 GB free memory. The G1 runner refuses with less than 3 GB of free
     disk.
   - The scored G1 and G2 runs were made with other WSL jobs stopped (P-93; G2 pre-registration §6).
   - P-185 (2026-12-10) lets other WSL jobs keep running for G4 work.

---

## 3. Test suite

**Collection (`FACT`, 2026-12-10, `pytest --collect-only -q`):** 1,183 tests in 32 files; 16 s wall, 338 MB peak RSS.
**The table below is that count and is out of date.** CI on `main` `49cac47` (2026-12-22, a clean clone) ran the same
four processes: 1,833 passed and 10 skipped; G1 runner 34 passed (1 deselected); G2 59 passed and 4 skipped; G3 5 passed
and 10 skipped; about 5 min of test time in all.

| File | Tests | File | Tests | File | Tests |
|---|---|---|---|---|---|
| test_cube_logic | 59 | test_g3_residual | 14 | test_m2_harness | 18 |
| test_cube_logic_facelets | 52 | test_g3_screen | 9 | test_magnets | 9 |
| test_cube_logic_solver | 73 | test_g3_train | 17 | test_magnets_composite | 17 |
| test_d12 | 77 | test_g4_criteria | 217 | test_rl_ledger | 27 |
| test_d26_handoff | 16 | test_g4_fault_analysis | 33 | test_scored_g2 | 63 |
| test_d28_compile_batch_allowed | 4 | test_g4_frames | 26 | test_scored_g4_runner | 58 |
| test_d28_seq_tour_static | 14 | test_g4_handoff_pose | 84 | test_scored_harness | 6 |
| test_edge_profile | 13 | test_g4_selfcheck | 19 | test_scored_m4 | 17 |
| test_g3_env | 27 | test_g4_verdict | 21 | test_scored_m5 | 83 |
| test_g3_magnets | 6 | test_m1_physics_smoke | 5 | test_scored_m6 | 45 |
| test_g3_pilot_analysis | 19 | | | test_scored_m7 | 35 |

**Known test-order issue (`FACT`, `experiments/E9_scored_g4/FREEZE_READINESS_PROPOSAL.md`, addendum 2026-12-10):**
- A single `pytest tests/` run at `02d101b` gave 12 failed and 11 errors in `test_scored_m7.py`.
- Cause: when `E8_scored_g2/run.py` has already loaded E7's runner, the cached M4 module is already seed-shifted, and
  the +7000 seed map is applied twice.
- The file passes on its own (35/35).
- It cannot be fixed in place, because the modules involved are frozen G1/G2 paths.
- **Run `tests/test_scored_m7.py` in its own process.**

Commands (WSL, repository root; one process each):
```bash
PY=~/.venvs/rubiknetic/bin/python
$PY -m pytest tests/test_scored_m7.py                      # G1 runner; own process (order issue)
G2_REQUIRE_SCENE=1 $PY -m pytest -rs tests/test_scored_g2.py   # G2; own process; needs third_party_cad (§1.4)
$PY -m pytest -rs tests/test_g3_residual.py tests/test_g3_env.py   # own process, as CI; needs the rl group
$PY -m pytest --ignore=tests/test_scored_m7.py --ignore=tests/test_scored_g2.py \
              --ignore=tests/test_g3_residual.py --ignore=tests/test_g3_env.py
```

| Command | Expected | Runtime / memory |
|---|---|---|
| `test_scored_g2.py` with `G2_REQUIRE_SCENE=1` | 63 passed, 0 skipped (freeze evidence) | `FACT`: 191 s and 197 s (`rev7_evidence_2026-11-28.log`, `freeze_check_2026-11-28.log`); memory `NOT MEASURED` |
| `test_scored_m7.py` alone | 35 passed (addendum) | `NOT MEASURED` |
| the rest | `NOT MEASURED` at HEAD | `NOT MEASURED` (the only full-suite log, `D28_g4_planner/logs/fullsuite_2026-12-10.log`, is untracked and has no timing line) |

Notes:
- Without the git-ignored inputs, the four G2 scene tests skip themselves; with `G2_REQUIRE_SCENE=1` they fail.
- `tests/test_scored_m7.py::test_counts` needs the near-field tables; CI deselects it.
- The resume tests resolve earlier commits by hash, so they need the full git history (CI uses `fetch-depth: 0`).
- On a clean clone, expect `test_scored_m7.py` to give 34 passed and 1 failed (`test_counts`, no tables) unless you add
  `--deselect tests/test_scored_m7.py::test_counts`, as CI does (`INFERENCE` from CI's deselection).
- CI runs `test_scored_m7.py` in its own process, so the order issue above does not apply there (`FACT`, `ci.yml`).

---

## 4. Re-checking the G1 and G2 verdicts and the G3 closure numbers from committed records (no simulation)

### 4.1 G1 (M7): `experiments/E7_scored_m7/analyze.py`
- The script reads records only; it never re-runs a trial.
- Without `--print` it **rewrites the committed `RESULTS.md`**. Use `--print` and compare the output instead:

```bash
~/.venvs/rubiknetic/bin/python -B experiments/E7_scored_m7/analyze.py --print > /tmp/g1.md
diff experiments/E7_scored_m7/RESULTS.md /tmp/g1.md      # expected: only one extra trailing blank line from print()
```

- **Verified (`FACT`, 2026-12-10, `/mnt/c/dev/Rubiknetic`):** exit 0.
  - The output equals the committed `RESULTS.md` apart from that trailing newline.
  - Verdict "Option A … PASS"; 501 trials, 2 registered not run.
  - 1 min 34 s wall, **2.08 GB peak RSS**. It reads 819 MB of records in `results/`.
- Per the M5 verdict script's docstring (`FACT`), the git-ignored near-field tables are never read. `INFERENCE`: the
  G1 re-check should therefore work on a clean clone. It passed on tracked files only (2026-12-19, §0.3); and
  in a downloaded clone (2026-12-24, exit 0, §7.1).

### 4.2 G2: `experiments/E8_scored_g2/analyze.py`
The documented command is `python experiments/E8_scored_g2/analyze.py`. Two cautions before running it:
- **It writes** `VERDICT.md`, `verdict.json` and a new `verdict_runs/VERDICT_<time>.{md,json}` pair next to `results/`.
  Those are committed files.
- **It checks that the frozen code is unchanged.** It runs `git diff` between the manifest commit `a3e4c98` and HEAD,
  and `git status`, over `run.FROZEN_PATHS`. Those paths include the whole of `src/rubiknetic/cube_logic`.
  - 2026-12-10: `solver.py` and `facelets.py` had been added to `src/rubiknetic/cube_logic` after the G2 freeze, so
    this check would have reported INVALID at HEAD. Fixed in `a49d119`: both moved to `src/rubiknetic/cube_solve/`.
    `git diff --name-only a3e4c98 HEAD -- <every G2 FROZEN_PATHS entry>` is empty at `a49d119` (`FACT`).
  - Rule for future work: add nothing under a frozen path of a signed-off gate; new modules go in new packages.
  - If HEAD ever differs on a frozen path, use a separate worktree at the manifest commit
    (`git worktree add ../rubiknetic-g2 a3e4c98`, outside OneDrive). Copy the §1.4 inputs into it and set
    `PYTHONPATH=$PWD/src` so that worktree's package is imported, not the editable install.

**On a public clone use `tools/verify_g2.py --no-artifacts` (§0.3) instead of the program below:** the program asks for
the artifact check and stops there with a `FileNotFoundError` (2026-12-24).

**Read-only re-check used on 2026-12-10.**
- It calls the verdict functions without `main()`, so nothing is written.
- It skips only the git check, `check_code=False`, a parameter `verdict()` already has.
- Save it **outside the repository** (for example `~/g2_verdict_check.py`) and run it from the repository root:
  `~/.venvs/rubiknetic/bin/python -B ~/g2_verdict_check.py "$PWD"`.

```python
import json, sys
from pathlib import Path
REPO = Path(sys.argv[1]).resolve(); E8 = REPO / "experiments" / "E8_scored_g2"
sys.path.insert(0, str(E8))
import analyze as A
res = A.verdict(A.R.OUT, "scored", check_artifacts=True, check_code=False)
text = A.report(res); print(text)
print("equal to verdict.json:", json.loads(json.dumps(res, default=list)) == json.loads((E8 / "verdict.json").read_text()))
print("equal to VERDICT.md:", (E8 / "VERDICT.md").read_text(encoding="utf-8") == text + "\n")
```

- **Verified (`FACT`, 2026-12-10):** exit 0; **PASS**, 128 scored and 10 reported only; 100 turn trials, 0 failures.
  - The result dict equals the committed `verdict.json`, and the report text equals `VERDICT.md`.
  - The artifact SHA-256 check passed against this machine's git-ignored files.
  - 12 s wall, 122 MB peak RSS.
- **On a clean clone the artifact check needs the 35 git-ignored files with the manifest's SHA-256s.**
  - `artifacts()` reads them and fails if they are missing.
  - `INFERENCE`: a rebuilt `.npz` table will probably not match byte for byte, because NumPy's `savez` writes zip
    entries with the current time.
  - Without the original files, run with `check_artifacts=False`, and state that the artifact check was not done.

### 4.3 G3 closure numbers: `tools/verify_g3.py` (added 2026-12-19)
G3 has no scored verdict script to re-run: it was closed as a neutral comparison (P-166) after two UNSCORED pilots.
Pilot 2 was judged under the P-155 rule (fixed before launch) and recorded as **Stop** (P-158). `tools/verify_g3.py`
re-counts the numbers behind that closure. Command, expected output and runtime: §0.3.

**Independence (`FACT`, the tool's imports).**
- It imports nothing from `experiments/G3_env/`. The original analysis (`pilot_analysis/analyze_pilot.py`,
  `b0_rate/run_b0_rate.py`, `train/eval_policy.py`) is neither imported nor called.
- It reads the per-episode records `ep_<seed>.json` and does its own classification, pairing, exact McNemar, Wilson
  interval and P-155 rule.
- The original outputs (`eval_*/summary.json`, `analysis_*/summary.json`, `b0_rate/results/summary.json`) are read only
  to compare with the recount.
- From `tools/verify_g1.py` it shares only the read-only helpers (write guard, before/after listing, git wrapper).

**What it checks.**
1. Records: 8 arms, 40 starts each (seeds 50000-50039). The arms are B0, pilot 1 at 30k and 50k, and pilot 2 at the
   10k-40k checkpoints and the final model.
   - Seed fields agree. Each record is a void start or a scored episode. The judged model path is the expected one
     (B0: `policy` `zero`).
   - Void-start seeds and every episode specification are identical in all arms, so pairing by seed is valid.
   - `g2_pass` agrees with `fail_reasons`. Every number printed in a fail reason is beyond its G2 limit.
2. Re-derivation for pilot 2 (its records carry G2's per-move flags and trial totals):
   - The move- and trial-level fail reasons are re-derived with G2's limits. Those limits are re-read as text from
     `experiments/E8_scored_g2/trials.py`: 1 mm per-move slip, 2 mm and 2 deg trial totals, 4 deg end misalignment.
   - The re-derived reasons must equal the recorded ones.
   - The environment hook's per-move flags must equal G2's.
3. P-156 (4) judging: a truncated, void-in-episode, flag-mismatch or non-finite episode counts as a failure. There were
   none.
4. Counts and comparisons:
   - Per arm: passes and Wilson 95 % intervals.
   - Paired with B0: a/b/c/d, the fixed and broken seeds, exact McNemar p.
   - The P-155 verdict per arm.
   - Each is compared with 53 documented numbers (DECISION_LOG P-155/P-158, `docs/writeup/G3_DRAFT.md`,
     `experiments/G3_env/b0_rate/README.md`) and with the committed summaries.
5. Document anchors: every documented number is tied to an exact quote in its source, 22 quotes in all, including
   P-155's rule text. If a quote changes, the tool fails until its expectation is reviewed.

**Result on the committed records (`FACT`, 2026-12-19).** Every number reproduced; no number failed. Record sources
are under `experiments/G3_env/`.

| Number | Recount | Record source | Documented in |
|---|---|---|---|
| B0 | 24/33 pass, 7 void (seeds 50004-50006, 50020, 50024, 50036, 50038); failures all core rotation, 50010 trial total only | `b0_rate/results/ep_*.json` | P-155, P-158; B0 README; G3 draft |
| Pilot 1, 30k | 12/33; a 12, b 0, c 12, d 9; p 4.9e-4 | `train/pilot1/eval_sac30k/` | P-155; G3 draft pilot-1 table |
| Pilot 1, 50k (final) | 7/33; a 7, b 0, c 17, d 9; p 1.5e-5; 4 guard stops | `train/pilot1/eval_sac50k/` | P-155; G3 draft |
| Pilot 2, 10k / 20k / 30k / 40k | 18 / 13 / 11 / 13 of 33; fixed 0 / 1 (50003) / 0 / 0; broken 6 / 12 / 13 / 11 | `train/pilot2/eval_ck*/` | G3 draft checkpoint table |
| Pilot 2, final (judged) | 22/33; a 22, b 0, c 2 (50007, 50018), d 9; p 0.5; every per-move failure `ok_core_rot` | `train/pilot2/eval_final/` | P-158; G3 draft G3.7 |
| P-155 verdict | Stop for the pilot-2 final model; also Stop for pilot 1 (the draft's `INFERENCE`) | the recount above | P-158; G3 draft G3.6 |
| Committed summaries | 15 of 15 equal to the recount, per seed for the analyses | `*/summary.json` | – |

**Limits (`FACT`).**
- B0 and pilot-1 records carry only G2's verdict and fail reasons, not the per-move flags. For them pass/fail is G2's
  recorded classification, checked for consistency, not re-derived.
- G2's integrity, magnet and start checks are not stored in any G3 record, so for pilot 2 the re-derivation covers the
  per-move and trial parts of G2's rule only.
- The models themselves are not re-evaluated (that would be simulation). `train/pilot*/model_sha256.txt` names their
  hashes, but the model files are not in the repository.
- G3's later B1c and stress-region numbers (P-162-P-166) are outside this tool.

### 4.4 G4 tour records: `tools/verify_g4.py` (added 2026-12-19; pilot records only; scored G4 not yet run)
G4 has no verdict yet: the pre-registration is in force since 2027-01-01 (P-312), the scored run has not started. The
committed G4 runner records are the pilots PR2, PR3 and PR4 (10 smoke tours each, §0.6 to §0.8) and the D10 pre-freeze pilot (6 smoke tours 28145-28150 at `e3fa63b`, recorded as a
negative feasibility result, P-193). `tools/verify_g4.py` is the records-only re-check that SR-7 of
`docs/G4_SCORED_RUN_REHEARSAL_2026-12-19.md` (branch `g4-postpilot-prep`) found missing. Command, expected output and
runtime: §0.3.

**Independence (`FACT`, the tool's imports; checked by an AST test in `tests/test_verify_g4.py`).**
- Imports: the standard library, `numpy` (to read a TF5 trace), `tools/verify_g1.py`'s read-only helpers (write
  guard, before/after listing, git wrapper, frozen-path diff) and `rubiknetic.cube_logic` (state arithmetic). Nothing
  from `experiments/E9_scored_g4/`, `analyze_faults.py` or the executor; no `importlib`.
- Every limit is the tool's own copy, written from the pre-registration text (revision-3 candidate,
  `experiments/E9_scored_g4/PREREG_REV3_CANDIDATE.md` on `g4-freeze-prep`); each check names its section.
- criteria.py's output is only compared with, and is produced in a separate process by `tools/g4_criteria_dump.py`
  (it calls `criteria.evaluate_record` as `verdict.py` does and prints JSON). For the default folder the tool also
  compares with the committed D42 re-judge `experiments/D42_carry_fixes/d10_rejudge.json` (criteria.py's pass and
  reason per record).

**What it re-implements.**
1. Per tour, §5.1-§5.5 and §8: integrity (harness, numerical failures, edit and model audit, magnets, t0 solved,
   pre-t0, ops recorded); every turn (oracle and state against `cube_logic`, turn error, drift, penetration, G2's
   causality rule, drive sign, roll-back, contacts, core slip and rotation, guard); every handoff (support, contacts and
   penetration per phase, retries, A7d drop in a clean tour, the D8 pose change from `phase_end_core_pose`); tour level
   (completion, safe stop, missed detections, the drawn sequence recomputed with `random_scramble`, final state, end
   misalignment); fault tours (D7 placement, S1-S6 from the §4.1 table, penetration, TF5 latency from the trace, the
   pre-fault turns and ops); §8 settings and decisions (A2 bands, A7d windows incl. C2c and the P-184 watch, the P2
   start guard, SAFE_STOP labels, D42 / C2c fields required in scored records). Failure reason: Appendix A's table on
   the first failing criterion in section order.
2. Run level (§5.6, §7.1, §7.3; G2 §4.4): manifest vs registered trials; ledger SHA-256 recomputed for every record
   and array; foreign, temporary and unlogged files; starts 1..K (K <= 6), present / reconciled lists, the STARTS hash
   chain where recorded, every `_interrupted/` file logged with its SHA-256 (kill-and-resume evidence); record metadata
   and binding (spec, commit, start, scored / smoke, draw seed, plan SHA-256, fault, ops = the hashed plan's ops); plan
   and artifact hashes; no stored `pass`; frozen paths (INVALID in a scored run, reported in a smoke run). Status:
   INVALID > NOT PASSED for a failed record while trials lack one (P-192 NR1 a) > INCOMPLETE > PASS / NOT PASSED.

**Result on the D10 records (`FACT`, 2026-12-19).** Run-level checks OK (one orphan moved to `_interrupted/` and
logged by start 2, its record reconciled; start 2 ran at `44f2bd0`, a smoke run's note). 2 of 6 tours pass (s28145
c1, s28146 straddle). The four others fail with first failing criterion `5.1 ops-recorded` (a SAFE_STOP in a clean
tour), Appendix A reason `OTHER`:

| Tour | Stop | Failing criterion ids (independent re-judge) |
|---|---|---|
| s28147 c1 | A7d "drop suspected" at handoff 13 | 5.1 ops-recorded; 5.3 contacts (robot-stand contact in `C2_carry#2`); 5.3 A7d-drop; 5.4 ops-completed, safe-stop, final-state |
| s28148 straddle | A7d "drop suspected" at handoff 7 | 5.1 ops-recorded; 5.3 A7d-drop; 5.4 ops-completed, safe-stop, final-state |
| s28149 c1 | "A2/I1 failed" at handoff 9, after the cube was lost in carry 3 | 5.1 ops-recorded; 5.3 support (`C2_carry#3` and later phases), contacts (arm-arm in `C2_carry#3`), retries; 5.4 ops-completed, safe-stop, final-state |
| s28150 straddle | A7d "drop suspected" at handoff 5 | 5.1 ops-recorded; 5.3 A7d-drop; 5.4 ops-completed, safe-stop, final-state |

- Agreement with criteria.py: 6 of 6 tours on pass/fail, reason, first failing criterion and the set of failing
  criterion ids; 6 of 6 with the committed D42 re-judge. No disagreement.
- D8 pose change: 60 handoffs judged, all within 1 mm / 2 deg, maximum 0.330 mm / 0.534 deg, the same numbers as P-193
  and `experiments/D36_pilot_report/results/d10_pilot_final.md`.
- `INFERENCE`: Appendix A labels all four failures `OTHER` because the stop fails 5.1 first. The causes the D40 RCA and
  G6's proposed mapping (`g6_reasons.py`, branch `g6-offline-tools`) name are visible in the criterion ids: the
  stand contact in s28147 (`5.3 contacts`, ROBOT_COLLISION in G6's rule), the A7d stops of s28148 / s28150
  (`5.3 A7d-drop`), the carry drop of s28149 (`5.3 support` in a carry phase).
- Cross-check on other committed records (scratch run, not a test): on the 14 committed fault-development records
  (`experiments/D28_g4_planner/seq_dev/faultpilot/`, `p184/faults/`) the tool and criteria.py give the same failing
  criterion ids, first criterion and reason, including S1-S6 and the TF5 latencies -1.745, +0.04 and -0.05 s of
  P-185 (2); those records predate the P-185 fields and fail 5.1 in both.

**Limits (`FACT`).**
- Not re-implemented: the P4 carry-loss rule's per-sample decisions (no record field holds the samples), the I1 witness
  decision (no threshold field), the reported-only carry displacement and RCA trigger, per-turn and per-handoff
  maxima, the §3.4 list rules (`scored_list.py`), and the §7.6 bitwise re-run (simulation).
- Written from the revision-3 candidate. It was brought in line with the final text before the freeze and is frozen with it, as the second judge (P-297, P-300 (4)).
- Fault-tour checks have been exercised only on synthetic tampers and on development fault records that fail 5.1
  anyway; no runner fault record exists yet.
- 35 of the 47 D10 manifest artifacts are git-ignored and absent from this worktree, so they were not hashed.

---

## 5. Re-running simulations

**None of these was run for this document.** Each one uses MuJoCo and several GB of shared memory over hours. Run them
only from your own WSL terminal (§2), with other jobs accounted for.

### 5.1 G2 self-check (documented: pre-registration §7, `experiments/E8_scored_g2/selfcheck.py`)
```bash
~/.venvs/rubiknetic/bin/python experiments/E8_scored_g2/selfcheck.py --jobs 3
```
- **What it does:** re-runs three **pilot-4** trials: `P4-U/U_s29500`, `P4-neg/jam_s29610` and
  `P4-rand/rand10_s29660`.
- **What it compares:** the "physics identity" against the committed `pilot4_magnets/results/` records. That is the
  final qpos SHA-256, the magnet step counts, the start sequence, and each move's observed move, guard stop and F/T
  peak.
- **Expected output** (freeze check at `5aab69d`, `freeze_check_2026-11-28.log`): `IDENTICAL` three times, with
  qpos SHA prefixes `b84094de2cb6`, `2cea5024d1a4` and `1dfd1ff91b97`, then `self-check: 3/3 physics-identical`, exit
  0.
- It prints HEAD and whether the frozen paths are clean. At today's HEAD it reports uncommitted or changed frozen
  paths if §4.2's inference holds.
  - *Erratum 2026-12-11:* the sentence above is stale. §4.2's drift was resolved in `a49d119` (every G2 `FROZEN_PATHS`
    entry equals `a3e4c98`; §8 item 3, corrected in `e8b3907`). The self-check's check is `git status --porcelain`
    over `R.FROZEN_PATHS` (`experiments/E8_scored_g2/selfcheck.py:65-68`): it reports uncommitted changes only, not
    committed differences from the manifest commit. `tools/verify_g2.py` (`926a99f`) checks the latter read-only.
- It writes no files.
- **Runtime:** `NOT MEASURED` for the self-check itself.
  - `FACT`: the reference records took 292 s, 221 s and 2,429 s wall.
  - `INFERENCE`: with 3 workers, expect about 40 min, set by `rand10`.
- **Memory:** `NOT MEASURED`.

### 5.2 One scored G2 trial (`PROPOSAL`)
The pre-registration documents the self-check (5.1), not a re-run of a scored trial. The scored records carry the same
physics-identity fields (`final_qpos_sha256`, `per_move`, `start`, `trial.magnets`), so the self-check's comparison
applies unchanged.
- Run it in a worktree at the manifest commit `a3e4c98` with the §1.4 inputs and `PYTHONPATH=$PWD/src` (§4.2).
- One trial per spawned process, as the runner does.
- Write the new record **outside** `results/`. A stray file there makes the G2 verdict INVALID ("foreign or orphan
  file").

```python
# ~/g2_rerun_one.py  (outside the repository); run from the worktree root:
#   PYTHONPATH=$PWD/src ~/.venvs/rubiknetic/bin/python ~/g2_rerun_one.py G2-2 U_s30100 ~/U_s30100_rerun.json
import json, multiprocessing, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path.cwd() / "experiments" / "E8_scored_g2"))
import run as R, selfcheck as SC
if __name__ == "__main__":
    key, out = (sys.argv[1], sys.argv[2]), Path(sys.argv[3])
    job = {R.key_of(j): j for j in R.build_jobs()}[key]
    job["smoke"] = True                                   # never a scored record
    with ProcessPoolExecutor(1, mp_context=multiprocessing.get_context("spawn"), max_tasks_per_child=1) as ex:
        _, rec = ex.submit(R.run_job, job).result()
    new = json.loads(json.dumps(rec, default=list))
    ref = json.loads((R.OUT / key[0] / f"{key[1]}.json").read_text())
    d = SC.diff(SC.physics(ref, ref), SC.physics(new, ref))
    print("IDENTICAL" if not d else "DIFFERS", *d[:10], sep="\n")
    print("pass", new.get("pass"), "| committed pass", ref.get("pass"))
    out.write_text(json.dumps(new, indent=1))
```

- **Pass criterion:** `IDENTICAL`, as for the self-check. The volatile fields (`wall_s`, `loadavg_start`,
  `source_commit`, `environment`, `smoke`, `scored`) are expected to differ.
- `INFERENCE`: bit-identity has been shown only on the record host's CPU and kernel. On different hardware, a
  `DIFFERS` with a passing trial is a portability finding, not a refutation of G2.
- **Expected wall time per trial** (`FACT`, G2 records, 8 trials in parallel; median, min–max):

  | Experiment | Median | Range |
  |---|---|---|
  | G2-1 hold | 1,229 s | 1,156–1,276 s |
  | G2-2 U/U′ | 233 s | 219–247 s |
  | G2-3 U2 | 267 s | 256–278 s |
  | G2-4 sequences | 1,022 s | 750–1,580 s |
  | G2-6 | 763 s | 581–786 s |
  | G2-7 | 187 s | 166–228 s |

  A single process on an idle host is probably faster (`INFERENCE`).
- **Memory per trial process:** `NOT MEASURED`.

### 5.3 G1 self-check (documented: `experiments/E7_scored_m7/run.py selfcheck`)
- Re-runs 17 trials on rehearsal seeds and compares them with the committed D15 rehearsal records. The committed run
  is `results_selfcheck/selfcheck.json`: pass, 17 trials, at `1b5c758`.
- **It overwrites `results_selfcheck/selfcheck.json`**, so run it in a separate worktree:
  `~/.venvs/rubiknetic/bin/python experiments/E7_scored_m7/run.py selfcheck --jobs 6`.
- Runtime and memory: `NOT MEASURED`. The G1 records give 11–600 s per trial depending on kind (60 s rests about
  250 s).

### 5.4 Full scored batteries (reference only)
- **G1:** `run.py all --jobs 6` wrote 501 records in 9,789 s, about 2.7 h (`run_log.txt`, P-93).
- **G2:** `run.py all --jobs 8` wrote 138 records in 11,519 s, about 3.2 h (`G2_REPORT.md` §5).
- **Throughput** (E1-8, `results_E1-8/bench.json`): M7 turning runs at 645 steps/s, real-time factor 0.32, in one
  process. The G2 two-arm trials ran at a median real-time factor of 0.043 per process.
- **Re-running a battery is not a supported reproduction path with the current tooling:**
  - the runners write to the committed `results/` folders, where a manifest means "resume";
  - they refuse scored starts with uncommitted frozen paths.
- A rerun would need its own pre-registered procedure. Not attempted.

---

## 6. Unscored development results (where they live; none is a gate result)
| Folder | What | Results | Re-run notes (`FACT` from each README unless marked) |
|---|---|---|---|
| [`experiments/D26_handoff_pilot/`](../experiments/D26_handoff_pilot/README.md) | G4 handoff pilot, tours, turns (P-168 to P-179) | `dev_runs*/`, `pilot_runs/`, `pilot_next/`, `pilot_tour/`, `tour_dev*/`, `turn_dev*/`, `turn_pilot/`, `turn_smoke/`, `results/*_plan.json`; `logs/` | Simulation. About 4–5 min per handoff trial (slice 1). About 700 s per pilot trial. Tours take hours. Shell scripts `*.sh`. Memory `NOT MEASURED`. |
| [`experiments/D28_g4_planner/`](../experiments/D28_g4_planner/README.md) | G4 sequence planner (static kinematics), compiler/executor, development tours, fault block | `results/` (`feasibility.json`, `coverage_*.json`, `c3/`, `faults/`, …). Git-ignored: `*.log`; `results/compiled/batch*/` was until 2026-12-24 (§7.3) | `planner.py --n 1000 --lengths 6,8,10 --seed0 178000`: 3.0 h, single thread. `coverage.py`: 2 min on 12 workers. Tours are simulation (hours). The README's wall-time model is an `INFERENCE`. |
| [`experiments/D29_g6_solver_feasibility/`](../experiments/D29_g6_solver_feasibility/README.md) | Two-phase solver and full-solve planning; no MuJoCo | `results/measure_601000.json`, `plan_602000.json`, `measure.log` | Commands in the README table (`measure.py 100 601000 OUT.json`, `plan_solves.py 50 602000 20 OUT.json 1000`). Runtime and memory `NOT MEASURED` in the README. |
| [`experiments/D30_g6_edge_value/`](../experiments/D30_g6_edge_value/README.md) | Edge value and solution choice for full solves; planner only | `results/*.json` with `.log`s | Single process each, peak RSS ≤ 97 MB (README). Hours in the README are modelled, not measured. |
| [`experiments/D31_rl_qualification/`](../experiments/D31_rl_qualification/README.md) | RL-qualification ledger over committed records (P-168 R-3) | `results/ledger_2026-12-10.json` | `python -B experiments/D31_rl_qualification/ledger.py --out OUT.json`. **Verified 2026-12-10** with `--out` in a scratch folder: identical to the committed JSON; 17 s, 64 MB. **On a public clone (2026-12-23) one entry differs:** the "edge-6 check" lists 1 carry instead of 6, because it reads compiled plans in the git-ignored `D28_g4_planner/results/compiled/batch*/`. The tool gives no warning. All rate rows are equal. |

Two more places to look:
- G4's scored test is frozen and not flown (`experiments/E9_scored_g4/`, P-312). Its pilot folders `pilot_*/` hold no
  gate result.
- G3 was closed as a neutral comparison (P-166). Its records are under `experiments/G3_env/`.
  `tools/verify_g3.py` re-counts the closure numbers from them (§4.3).
- `tools/verify_g4.py` re-judges G4 runner records (§4.4); the D10, PR2, PR3 and PR4 pilot records are committed.

---

## 7. Verification log for this document (2026-12-10, WSL Ubuntu-24.04, `~/.venvs/rubiknetic`, `/mnt/c/dev/Rubiknetic`)
| Command | Status | Result |
|---|---|---|
| `python -V`; package list via `importlib.metadata` (no pip in the venv); `pyvenv.cfg` | **verified** | Python 3.12.3; 29 distributions equal to `uv.lock` (Linux); uv 0.13.5 |
| Scan of every `environment` block in E7/E8 records | **verified** | one block per gate, equal to §1.1 |
| `pytest --collect-only -q -p no:cacheprovider` | **verified** | 1,183 tests, 32 files, 16 s, 338 MB |
| `E7_scored_m7/analyze.py --print` + diff with `RESULTS.md` | **verified** | identical except the trailing newline; PASS; 94 s, 2.08 GB |
| G2 read-only wrapper (§4.2), `check_code=False` | **verified** | PASS 128/128; equal to `verdict.json` and `VERDICT.md`; 12 s, 122 MB |
| `E8_scored_g2/analyze.py` as documented | **not run** | it writes committed files and calls git |
| `D31_rl_qualification/ledger.py --out <scratch>` | **verified** | identical to the committed ledger; 17 s, 64 MB |
| any pytest execution; `selfcheck.py`; `run.py selfcheck`; §5.2 | **not run** | simulations and the suite were out of scope |
| §1.3 environment creation | **not run** | nothing was installed |

### 7.1 Stranger check of 2026-12-24 (public clone of `main` `49cac47`; records only, nothing simulated)

How: a new clone from GitHub on the Linux disk, 10,203 files, clean tree, an environment with `HOME` and `PATH` only, one
process at a time. Three things were not as for a real stranger: the machine is the record host; its existing Python
environment was used (packages of §1.2); and the clone was made with `git clone --filter=blob:none` and its files were
fetched in portions, because a plain `git clone` was stopped at a time limit of 280 s with 1.7 GiB received.

| Command | Ends as the page says? | Result against the signed-off report | Time, peak memory |
|---|---|---|---|
| `verify_g1.py`, full clone (run separately, same day) | yes, exit 0 | PASS, 501 records, report equal to `RESULTS.md` | 39.7 s, 2,069 MB |
| `verify_g1.py`, small clone, 1.8 GB, command of §0.1 (run separately) | yes, exit 0 | PASS, 501 records, report equal to `RESULTS.md` | 35.7 s, 2,021 MB |
| `verify_g1.py`, small clone without the folder of R3 | **no**, exit 1 (§0.1) | PASS, 501 records, 0 violations; 58 rows of a reported-only table differ | 36.3 s, 2,069 MB |
| G1 records counted by a small separate program (not in the repository, not the verdict rule) | – | equal to `G1_REPORT_M7.md` §1: 501 records, all SHA-256 in the ledger; E1-1 to E1-6t 20, 24, 22, 40, 42, 20, 6, 6, 8, 16, all with the stored flag "pass" (204 / 204); 1,376 / 1,376 moves; 0 slip events; largest drift 0.761°, penetration 0.293 mm, turn error 0.372°, torque 0.191 N·m. Not compared: the 0.0035° rest value | 24 s, 140 MB |
| `verify_g2.py --no-artifacts` | yes, exit 0 | 128 scored, 10 reported only, 100 turn trials, 0 failures; equal to `verdict.json` and `VERDICT.md`; 0 frozen paths changed | 2.4 s, 125 MB |
| `verify_g2.py` | yes, exit 2 | names the first missing file, the robot model | 0.2 s |
| `verify_g3.py`, git check on | yes, exit 0 | 53 of 53 numbers, 22 of 22 quotes; also with Ubuntu's own Python and no package | 0.9 s, 19 MB |
| `g4_criteria_dump.py`, then `verify_g4.py --compare`, D10 | yes, exit 0 | 2/6; 6 of 6 tours agree, with and without the git check | 0.6 s, 52 MB |
| the same for PR2 | yes, exit 0 | 7/10; dump byte-identical to the committed one; 10 of 10 tours agree | 1.0 s, 56 MB |
| `verify_g4.py --require-artifacts`, PR2 | yes, exit 2 | 35 of 51 artifacts absent | 0.7 s |
| `pr2_verdict_ro.py`, both ways | yes, exit 0 | INVALID (35 files absent) and NOT PASSED with integrity holding; 7 of 10 both times | 8 s, 130 MB |
| D36 `report.py`, PR2 | yes, exit 0 | the ten tour results equal the committed report; INVALID and no section e for lack of the 35 files | 16 s, 142 MB |
| D31 `ledger.py --out` | **no** (page corrected in §6) | one block differs: 1 carry instead of 6 | 4 s, 66 MB |
| `make_release_archive.py`, dry run | yes, exit 0 | 9,213 files, 1.01 GB kept (the page's 9,000 was at an older commit) | 0.5 s, 132 MB |
| the program in §4.2 | **no**, exit 1 (page corrected) | `FileNotFoundError`, robot model | 2 s |

What a stranger needs: git, curl, Python 3.12, uv, and the 15 packages that `uv sync --locked` installs. Which files are
missing is said clearly in §0.2 and §0.6: 34 robot model files and 1 magnet table.

Corrected on this page on 2026-12-24:

| Where | It said | It says now |
|---|---|---|
| §0.1 | download 1.7 GiB; nothing on time | 2.0 GiB, 4.9 GB on disk, 16.5 min, an interrupted clone starts again |
| §0.3 | nothing on what each check needs | memory and packages per check; G1 and G2 load MuJoCo but simulate nothing |
| §0.3 | exit 2 of `verify_g2.py` without saying whether that is a fault | expected on every public clone |
| §0.3 | G4 commands with `--skip-git-check` | without it on an ordinary clone |
| §0.3 | outputs of older commits, not explained | which lines must be equal |
| §0.6 | three tools "from g7-repro-guide"; a second worktree for the report | all on `main`; no worktree |
| §0.6 | 0 frozen paths changed | 5 at `49cac47`, reported only |
| §0.6 | nothing on the folder that the report writes, or on its error line | both named |
| §1.4 | sources in a file that a reader does not have | also in `G7_LICENCE_AUDIT.md` |
| §3, §8 | old test counts; a possible failure in CI | counts of 2026-12-22; no such failure |
| §4.2 | a program that cannot end on a clone, without a warning before it | use `verify_g2.py --no-artifacts` |
| §4.4, §6 | only D10 records exist | PR2's are committed too |
| §6 | D31 ledger identical | one block differs on a clone |

Since then `README.md` links to this page (section "Check the results yourself").

### 7.2 The D31 ledger on a clone: gap found and closed (2026-12-24)

**State:** the four plans below are committed (`31e0c94c`), the other 251 of §7.3 as well (`19031bcd`). They came to `main` with the merge of the branch `g7-repro-guide`. **With them the ledger
can be repeated from a clone.** `FACT`: tested on 2026-12-24 in a new clone of that branch, ledger **byte-identical**, 4.4 s, 66 MB. A clone of an older `main`
(for example `49cac47`) still shows the difference.

```bash
# in the small clone of §0.1: 0.8 GB more, 2 minutes
git sparse-checkout add /experiments/D26_handoff_pilot/ /experiments/D28_g4_planner/ /experiments/D31_rl_qualification/
$PY -B experiments/D31_rl_qualification/ledger.py --out /tmp/ledger.json
cmp /tmp/ledger.json experiments/D31_rl_qualification/results/ledger_2026-12-10.json      # prints nothing
```

- **Cause (`FACT`):** `experiments/D28_g4_planner/.gitignore` excludes `results/compiled/batch*/`. These plans had never been
  committed. The ledger looks into a plan to see on which carry edge a recorded carry ran. Without the plan it counts
  that carry nowhere in its "edge 6" block, and says nothing. Only the run 28128 remains, because its plan is committed.
- **Repair (`FACT`):** four plans are enough:

  | File in `experiments/D28_g4_planner/results/compiled/batch/` | For the run | Bytes | SHA-256 |
  |---|---|---|---|
  | `seq_178003.json` | 28136, two carries | 120,432 | `84cd59ce8b3e136feabb50822e0940cd7b87d7beed08b3916e06bb76c650f256` |
  | `seq_178008.json` | 28140 | 128,644 | `ac5012305af46631234486b2fb0585578b2c23799f2dfd6678741f1c201d1629` |
  | `seq_178009.json` | 28142 | 105,557 | `4578e7b2ab1c5c1778a934b37240046fae2855fae95593a0fbcbcc72f1e0f915` |
  | `seq_178010.json` | 28143 | 109,914 | `e72467bfb2f089dad04e846a4af6f3e1316ae3d7126d7f4145bc93710214450f` |

  Privacy: no user name, path, address or e-mail; they hold moves, grasp names, joint angles and timings, in the same form as
  the plans in `compiled/dev/` that are public already.
- **What rests on the 6 (`FACT`):** the statement "edge 6 touched the stand in 4 of 6 runs": P-184 (1), D28 and D30
  READMEs, D31 README, the G4 plan drafts, the technical report. Without the plans the four contacts themselves can be read in
  the records, and `results/compile_batch_k8_L6.json` shows that all four plans use edge 6. That these carries, and six in
  all, ran on it can be checked only with the plans.
- **What does not rest on it:** the ruling on reinforcement learning (P-168 R-3). All rates and flags of the ledger are equal
  on a clone; the edge-6 block is marked "NOT a rate". No gate result uses it.
- `ledger.py` is unchanged; it is on the list of G4's frozen files. It still says nothing when a plan is missing.

### 7.3 The same kind of gap elsewhere (search of 2026-12-24)

How: every ignore rule under `experiments/`, the ignored files of the record host, and all scripts of D26 to D59 on `main`
that read them; the folders and files that the technical report cites. Read, not run. The 35 files of §0.2 are not repeated here. **Privacy:** the 251 plans
hold no name, path or address (searched). 22 log files of D26 and D28 hold local paths and should not be committed as they are. The other files
are arrays and records of the project's own runs; they were not searched one by one.

**The large gap is closed: 255 compiled plans, 22.2 MB.** `experiments/D28_g4_planner/results/compiled/`: `batch` (100 files, 10.9 MB),
`batch_greedy` (100 files, 6.8 MB), `batch_dfs_nowrap_partial` (55 files, 4.5 MB). They were git-ignored from 2026-12-07 to 2026-12-24, while five
READMEs (D33, D35, D37, D38, D39) called them "committed"; those now carry a correction. Committed in `31e0c94c` and `19031bcd` (merged with the branch `g7-repro-guide`). **A clone of an older `main` lacks
them**, and the scripts below then count fewer plans **without a warning**.

Repeated on 2026-12-24 in a new clone of `g7-repro-guide` (1.6 GB with the folders needed), without MuJoCo:

| Read by | Stated number | Repeated? |
|---|---|---|
| D35 `stand_clear.py`, `analyze.py`; D39 `check_gate.py` | **"rank 8: 0.9 to 1.2 mm on all 13 compiled paths"**, the reason for the 10 mm stand gate (P-188 G-1 c; G4 plan draft) | **the count yes:** 264 plans, 5,107 operations, 242 different motions, 13 rank-8 paths and 7 of edge 6, each with the same uses as in the committed table. `analyze.py` writes `edges.json` byte-identical. **The clearances no:** 0.865 to 1.226 mm (edge 6: 1.203 to 1.232) are read from the committed `stand_clear.json` (P-239: the contact list behind them can miss near pairs; measured again in D10's plans, rank 8 has 0.6 mm); measuring them again needs MuJoCo and the robot model. The committed plans alone would have given 3 of the 13 paths |
| D33 `precheck.py` | 109 plans, 553 carry paths | the counts yes; the clearances need MuJoCo |
| D38 | 264 plans, 1,133 carries, 47 different inputs, 5 edges | the counts yes; "changes no carry that already passed" needs MuJoCo |
| D45 `list_handoffs.py`, `select_trials.py` | the choice of the drop-test trials | **yes:** all five output files byte-identical (25 s, 81 MB), with the fixed path in both scripts replaced |
| D28 `select_faultpilot.py` | the choice of the ten fault tours | **yes,** `pilot_selection.json` byte-identical |
| D28 `analyze_batch.py` | why the first compiler failed: 36 carries, 28 receives by arm A | **yes,** 27 + 9 and 24 + 3 + 1 |
| D34, D37, D42 `p1_scan.py` | 4 of D34's 10 plans; 267 plans; the continuity check over every plan | not repeated (they load MuJoCo); the plans are there now |

How: the counts of D33, D35 and D38 were made with the scripts' own functions, taken from their source, because the scripts load MuJoCo when they start.

**The G3 diagnostics' single-run records are committed too:** 1,329 `.json` files, 5.6 MB (`e4db7f8f`, 2026-12-24; git-ignored until then). Repeated in a new clone of
`g7-repro-guide` (36 MB with `/experiments/G3_env/` and `/tools/` only), without MuJoCo; each command is run in its folder under `experiments/G3_env/diagnostics/`:

| Command | Stated result | Repeated? |
|---|---|---|
| `squaring/fresh_check_b1c`: `fresh_analyze.py` | P-163: HOLDS; void starts **12 of 140** for B0 and 12 of 140 for B1c; pairs 33 and 38 of 38 passed | **yes,** `verdict.json` byte-identical |
| `squaring/fresh_check`: `fresh_analyze.py` | P-160: HOLDS; void starts 14 of 140 for B0 and 16 of 140 for the cage; 4 of 36 pairs fixed, 0 broken | **yes,** the same |
| `stress_b1c`: `stress_analyze.py` | P-165: the stress map selects dist80 | **yes,** `map.json` byte-identical |
| `oracle_dist80`: `oracle_driver.py --phase A` | P-165: gate failed, 23 of 37 = 0.62 | **yes,** `phaseA.json` byte-identical |
| `oracle_dist57`: the same | gate failed, 3 of 32 = 0.09 | **yes,** the same |

The six `.csv` files that these programs write are equal too, but get Windows line ends; `git diff` shows no difference. The records come from simulations and were not made again.

**What remains**

| Files | Size | Private? | What rests on them | State or proposal |
|---|---|---|---|---|
| G3 diagnostics: 22 `.npz` traces (9 in `rca_core_physics/runs`, 9 in `rca_torsion/runs`, 4 in `rca_dist`) | 31.1 MB | arrays, not opened | plots and cause analysis; the tables are committed | **cannot be repeated from a clone.** New runs need the robot model. Said in `RCA_PHYSICS_REPORT.md` and the `rca_torsion` README |
| D41 `out/R1`, `R2`, `R2c`, `R3`: `audit.npz` | 53,223,571 + 55,936,145 + 48,674,458 + 40,761,647 bytes = 199 MB | arrays, not opened | the per-step analysis of the replays, cited by the technical report; `summary.json` and `analysis.json` of the runs are committed | **the only upload still proposed: with the release package, not in git.** SHA-256 in D41's README. New runs take about 3 h with the robot model |
| D41 `out/smoke/audit.npz` | 31.5 MB | arrays | nothing but a size | left out |
| D43 `cache.npz`, `cache_rows.json` | 11.1 MB | no | the comparison of drop-check options | nothing to upload: rebuilt from committed records in 18 s; then `evaluate.py` gives `results.json` and `evaluate_out.txt` byte-identical (tested 2026-12-24, fixed path replaced) |
| D27 `images/` | 6.6 MB | rendered pictures of the simulated cube | colour reading, `results.json` | its README tells how to rebuild; needs a simulation and a graphics driver |
| D23 `results/*_trace.npz` | 21.2 MB | arrays | time traces; the metrics are committed | its README tells how to rebuild; needs the robot model |
| D14 `diag_catch/raw/` | 166 MB | not searched | `catch_summary.json` | its README tells how to rebuild; the size there is corrected. Needs the magnet table |
| `logs/` of D18, D22, D23, D26, D28 | below 1 MB | **22 files hold local paths** | some run times and exit codes | left out; notes in the READMEs of D18, D22, D23 and D28 say so |

- **Technical report:** no file that it cites by name is git-ignored. What it takes from D41's replays rests on ignored arrays.
- **Fixed paths:** at least 10 scripts of D40, 6 of D42, 4 of D43, 2 of D44 and 2 of D45 read from `/mnt/c/dev/Rubiknetic…` directly. In another folder replace the path in a copy, for example
  `sed "s#/mnt/c/dev/Rubiknetic/experiments/#$PWD/experiments/#g" SCRIPT.py > COPY.py`, with the copy in the same folder. Not on the list: the verifiers of §0.3 and D36.
- Not looked at: files outside the repository, other branches' own ignored outputs.

---

## 8. Gaps that block a clean-machine reproduction (input for G7)
1. **The robot model and its meshes are not in the repository.**
   - Rebuilding them needs two third-party downloads at the stated commits and a mesh-conversion venv (trimesh 5.2.1,
     pycollada 0.9.3) that is not locked.
   - The provenance file `third_party_cad/robot/SOURCES.md` is itself git-ignored. Only the commit hashes survive in
     the P2 README.
   - Nobody has rebuilt the model from scratch and compared it with the manifest SHA-256s.
2. **The near-field tables are git-ignored caches.** Rebuilding them is documented (about 8 min). Byte identity with
   the G2 manifest SHA-256 is unlikely (`INFERENCE`, §4.2), so a clean-machine G2 verdict needs either the original
   files or a documented `check_artifacts=False`.
3. **Frozen-path drift at HEAD** (updated 2026-12-11):
   - G2: resolved in `a49d119` (solver/facelets moved to `src/rubiknetic/cube_solve`); every G2 `FROZEN_PATHS` entry
     equals `a3e4c98`, and `tools/verify_g2.py` checks it read-only.
   - G1: its frozen set covers all of `src/`, `pyproject.toml` and `uv.lock`, so `src/rubiknetic/cube_solve` and the
     P-149 lock change (`4ce7c7a`) show as drift. G1's `analyze.py` has no code check; `tools/verify_g1.py` reports the
     drift only. Whether to accept it as additive (like P-149) is an open user decision.
   - If a frozen path ever differs, use a worktree at the manifest commit with the `PYTHONPATH` step (editable install).
4. **Bit-identity has been shown on one host only** (AMD Ryzen 7 250, WSL2 kernel 6.18.58.1, system Python 3.12.3). It
   has not been tested on another CPU, OS or Python build. The documented environment creation (§1.3) has not been
   run on a clean machine.
5. **Memory per trial process was never recorded** for G1, G2 or D26/D28. The G4 draft plans a peak-RSS measurement
   (P-185).
6. **Test suite:**
   - Order-dependent failures need several processes (§3).
   - Full-suite runtime has never been recorded.
   - Resolved in CI: `test_scored_m7.py` has its own process, and CI is green at `49cac47` (2026-12-22).
7. **Verdict scripts write into committed folders** when run as documented: G1 `RESULTS.md`; G2 `VERDICT.md`,
   `verdict.json`, `verdict_runs/`; G1 self-check `results_selfcheck/`. A release needs read-only re-check commands.
   §4 gives workarounds. Resolved 2026-12-11: `tools/verify_g1.py` and `tools/verify_g2.py` re-check both verdicts
   read-only (exit 0 identical, 1 different, 2 inputs missing; verified G1 PASS 501, G2 PASS 128/128).
8. **Licences (G7 item; inventory draft in `docs/THIRD_PARTY_LICENSES.md`):**
   - The GrabCAD cube and the UFACTORY STEP files are not redistributable.
   - The Menagerie and xarm_ros2 material is BSD-3-Clause and would need its notice if vendored.
   - The packages outside the lock (§1.2) have not had a licence review.
