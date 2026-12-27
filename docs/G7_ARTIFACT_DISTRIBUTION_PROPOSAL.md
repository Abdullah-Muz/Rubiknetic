# G7: distributing the 35 git-ignored PR2 artifacts (PROPOSAL, 2026-12-20)

> **Proposal only. Not legal advice, not a G7 pass, not a decision.** Written on branch `g7-repro-guide` (base
> `27c55d5`). Nothing was uploaded. No file from `third_party_cad/`, no GrabCAD file and no magnet table was copied
> into a repository or committed. No simulation, compile, render or table generation was run. Frozen files, the
> decision log and the master spec were not edited; the frozen-file change of option B is a patch file only.
>
> Labels: `FACT` (read today from a file on disk or from git), `INFERENCE`, `ASSUMPTION`, `PROPOSAL`, `UNVERIFIED`
> (needs a check that was not done; web checks are listed as URLs in §6 and were not fetched).

## 1. The problem (`FACT`)

- A fresh public clone of `main` reproduces PR2's 7/10 from the records, but `verdict.verdict()` with its default
  artifact check reads **INVALID**: 35 of the 51 artifacts in the PR2 manifest are git-ignored and absent
  (`experiments/D50_verify_g4/pr2_clean_clone/README.md`, `REPRODUCE.md` §0.6).
- The manifest is `experiments/E9_scored_g4/pilot_r2/run/results/MANIFEST.json` on `main` (SHA-256 `25eba314…`).
  Its other 16 artifacts (10 compiled plans, 6 D8 JSON records) are tracked.
- The 35 files are ignored by `.gitignore:75` (`third_party_cad/`) and `.gitignore:76` (`experiments/D8_alignment/
  results/tables/`).
- On this machine all 35 exist in the main working tree. All 35 match the manifest's SHA-256, checked read-only by
  `tools/build_artifact_bundle.py` (§5). Together they are 8,730,218 bytes, uncompressed.
- `integrity.artifact_problems` (`experiments/E9_scored_g4/integrity.py:358-366`) wants each file present **and**
  byte-equal to the manifest. A rebuilt file passes only if it is byte-identical.

## 2. The 35 artifacts: origin, generator, licence

The licence files were read on disk today. They live in the git-ignored folder `C:\dev\Rubiknetic\third_party_cad\
robot\`, which was opened read-only. Each file's text is the BSD 3-clause licence ("Redistribution and use in source
and binary forms, with or without modification, are permitted provided that…", three conditions, then the
disclaimer), headed "Copyright (c) 2018, UFACTORY Inc.". The name "BSD-3-Clause" itself is stated in
`src/menagerie/ufactory_xarm7/README.md:31-33`: "This model is released under a BSD-3-Clause License".

| # | Group (files) | Origin (`FACT`; source: `third_party_cad/robot/SOURCES.md`, access 2026-11-13) | Generator | Licence file on disk (path, SHA-256, licence) | Public redistribution |
|---|---|---|---|---|---|
| G1 | Menagerie arm meshes (9): `third_party_cad/robot/src/menagerie/ufactory_xarm7/assets/{end_tool,link1..link7,link_base}.stl` | https://github.com/google-deepmind/mujoco_menagerie, sparse clone, HEAD `370c43965323c0944b433b202aac5058b5f907a9`; unchanged | none (downloaded) | `third_party_cad/robot/src/menagerie/ufactory_xarm7/LICENSE` (1,522 B, `4fe65932…`): BSD-3-Clause, (c) 2018 UFACTORY Inc. The Menagerie root `LICENSE` repeats it under "License for contents in the directory 'ufactory_xarm7/'" (line 7600) | **allowed** (`INFERENCE` from the licence text). Conditions: keep the copyright notice, the conditions and the disclaimer; no endorsement claim |
| G2 | xarm_ros2 1305 meshes (16): `third_party_cad/robot/src/xarm_ros2/xarm_description/meshes/xarm7_1305/{visual/*.stl, collision/*.obj}`, 8 each | https://github.com/xArm-Developer/xarm_ros2, branch `humble`, HEAD `ac736c92b02de7ca7e0be6f737d77d46707464d8`; unchanged | none (downloaded) | `third_party_cad/robot/src/xarm_ros2/LICENSE` (1,538 B, `685e81e0…`): BSD-3-Clause text, (c) 2018 UFACTORY Inc. Note (`FACT`): `xarm_description/package.xml:8` reads `<license>TODO: License declaration</license>`, so only the repository-root licence covers the package | **allowed** (`INFERENCE`; it rests on the root licence covering `xarm_description/`. Worth one look at the URL in §6) |
| G3 | G2 gripper meshes (7): `third_party_cad/robot/g2_meshes/{base_link,left/right_finger,left/right_inner_knuckle,left/right_outer_knuckle}_g2.stl` | derived from xarm_ros2 `xarm_description/meshes/gripper/xarm/*_g2.dae` (same commit) | `experiments/P2_robot_model/convert_g2_meshes.py`, cadtools venv (trimesh 5.2.1, pycollada 0.9.3; not in `uv.lock`) | `third_party_cad/robot/g2_meshes/LICENSE` (1,538 B, `685e81e0…`, byte copy of the xarm_ros2 file): BSD-3-Clause | **allowed** as a modified (converted) work, under the same conditions (`INFERENCE`) |
| G4 | Robot MJCF (1): `third_party_cad/robot/generated/xarm7_g2_1305+.xml` | derived from Menagerie `xarm7.xml`, xarm_ros2 YAML and meshes, and G3. Its header (lines 1-11) names both sources and the BSD-3-Clause licence. It references exactly the 32 meshes of G1-G3 | `experiments/P2_robot_model/build_model.py` (MuJoCo 4.0.1; a G4 frozen path) | `third_party_cad/robot/generated/LICENSE` (1,522 B, `4fe65932…`, byte copy of the Menagerie file) | **allowed**, derived work (`INFERENCE`). Two numbers in it (85 mm open gap, +3 mm pad) come from the G2 user manual and from a measurement of the UFACTORY STEP file. They are values, not STEP geometry (`THIRD_PARTY_LICENSES.md` §3.2). `INFERENCE`: this is not redistribution of the STEP. The user confirms (§7) |
| G5 | Gripper calibration (1): `third_party_cad/robot/generated/xarm7_g2_1305+_gripper_calibration.json` | computed from G4 by MuJoCo (16 numbers) | `build_model.py` (`calibrate_gripper`) | same as G4 | **allowed** (`INFERENCE`: these numbers are computed by project code from a BSD-3 model) |
| G6 | Near-field magnet table (1): `experiments/D8_alignment/results/tables/tilt_4x2_1.19T_s1_r8_h1.5_q16x48.npz` (39,192 B) | project-generated. NumPy only, from `MagnetParams()` defaults (4x2 mm, N35, Br 1.19 T); no third-party input | `experiments/D8_alignment/d8_1b_checks.py --tables-only` → `src/rubiknetic/cube_physics/magnets.py` `near_field_tables()` (lines 311-349) | none of its own: project work under the repository `LICENSE` (Apache-2.0, 11,358 B, `cfc7749b…`) and `NOTICE` | **allowed** (own work; `THIRD_PARTY_LICENSES.md` §3.5) |

Not among the 35, and kept out by the tool's DENY rule (`FACT`):
- the UFACTORY G2 STEP zips and `g2_step_derived/` ("No licence text", footer "All Rights Reserved", `SOURCES.md`);
- the GrabCAD cube (`*.snapshot.*.zip`, `Assembled_Rubiks_Cube.glb`, `m3_hulls_*.json`). Its licence and its
  creator's name are still `UNVERIFIED`: the page returns 403 to automated access (`G7_LICENCE_AUDIT.md` S7). No
  PR2 artifact depends on it.

### 2.1 Per-source licence table

| Source | Licence as found on disk | Status |
|---|---|---|
| MuJoCo Menagerie `ufactory_xarm7` | BSD-3-Clause, (c) 2018 UFACTORY Inc. (`…/ufactory_xarm7/LICENSE`, README states the name) | **verified on disk** |
| UFACTORY `xarm_ros2` | BSD 3-clause text, (c) 2018 UFACTORY Inc. (`…/src/xarm_ros2/LICENSE`); `package.xml` licence field is "TODO" | **verified on disk** (root file). Package-level field: `UNVERIFIED` intent |
| Derived G3-G5 | the two files above, copied into `g2_meshes/` and `generated/` | **verified on disk** (byte copies) |
| Magnet table G6 | project, Apache-2.0 (`LICENSE`) | **verified** (own work) |
| UFACTORY G2 STEP (not bundled) | none; "All Rights Reserved" | must not be shipped |
| GrabCAD cube (not bundled) | unknown | `UNVERIFIED`. Never ship |

## 3. Options

### (A) Ship a bundle (a release asset, never a git commit)

- **Content.** The 35 files at their repository-relative paths (unpack at the clone root), plus:
  - 4 licence files: Menagerie, xarm_ros2, and the `g2_meshes/` and `generated/` copies;
  - the repository `LICENSE` and `NOTICE` as `REPOSITORY_LICENSE` / `REPOSITORY_NOTICE` (for the table);
  - `BUNDLE_NOTICE.txt`: attribution, "modified" for G3-G5, and a no-endorsement line (BSD condition 3);
  - `BUNDLE_MANIFEST.json`: path, size and SHA-256 of every file.
- **Size.** 35 artifacts, 8,730,218 bytes, plus 6 licence files of 18,696 bytes. The compressed size was not
  measured.
- **Hashes.** Appendix A. They equal the PR2 manifest.
- **Pros:**
  - restores the default verdict (integrity holds) and D36 sections a (run level) and e, with no code change;
  - BSD-3 permits it, and the 35 files contain nothing restricted.
- **Cons:**
  - it is a third-party redistribution: the notices must travel with it, and a release channel is needed (GitHub
    release asset or an archive service);
  - the user must approve it;
  - the 3 mm STEP-measured value in G4 needs the user's explicit OK (§2, G4);
  - the claim that it makes integrity hold is `INFERENCE` until it is tested (§4, V1).

### (B) A reported skip mode (`--skip-artifact-check`)

The code already has `verdict.verdict(check_artifacts=…)`, and `integrity.py --no-artifacts` is already a
command-line flag. What is missing is a flag for `verdict.py` and for the D36 `report.py`. Two patches, each checked
today against `main` `53c4b7b` with `git apply --cached --check` on a temporary index; neither was applied:
- `docs/G7_skip_artifact_check_report.patch` touches `experiments/D36_pilot_report/report.py`, which is **not** a
  frozen path. It is not in the PR2 manifest's `frozen_paths`, and it is a `REST` test group in
  `tools/freeze_groups.py`. It passes `check_artifacts=False` and records `meta.check_artifacts` and
  `a_verdict_criteria.artifact_check`. Section a then prints "artifact SHA-256 check SKIPPED …".
- `docs/G7_skip_artifact_check_verdict.patch` touches `experiments/E9_scored_g4/verdict.py`, a **G4 frozen path**
  (it is in the PR2 manifest's `frozen_paths`). It adds the flag. It also sets `res["check_artifacts"]` and adds
  `artifact_check_note`. And it forces `final = False` in skip mode, so the head says PROVISIONAL.

**Blocking finding (`FACT`, `integrity.py:195-209`).** `code_problems` reports "frozen paths differ between the
manifest commit and HEAD" for any frozen path changed since the run's manifest commit.
- So the `verdict.py` patch, once committed, would turn PR2 (and every run whose manifest freezes `verdict.py`) from
  "35 artifact problems" into "1 code problem". That is still INVALID under the default `check_code=True`.
- It would also need a G4 freeze-change decision (DECISION_LOG entry, VALIDATION_PLAN G4 status), and new runs would
  need a new manifest commit.
- `INFERENCE`: not worth it for this purpose.

The `report.py` patch alone, or a records-only wrapper outside the frozen paths (as
`experiments/D50_verify_g4/pr2_clean_clone/pr2_verdict_ro.py` already does), gives the same reported mode without
touching frozen code.
- **Pros:** cheap, honest (the skip is written into the output), and needs no redistribution.
- **Cons:**
  - the run-level "integrity holds" is weaker, because the artifact hashes are not checked;
  - D36 section e still needs the MJCF;
  - a reader may misread a skip-mode NOT PASSED as a full verdict.

### (C) Rebuild instructions

Nothing was run for this option; all statements are `INFERENCE` from the code.

- **G1, G2 (25 upstream files).** Fetch them at the pinned commits, for example from the raw URLs in §6.
  - A git blob served raw is the committed bytes, so a match with the manifest is likely.
  - Risks: Git LFS pointers, and line-ending conversion of the text `.obj` files on a Windows checkout with
    `core.autocrlf`. Use Linux/WSL or the raw URLs.
  - `UNVERIFIED` until the hashes are compared.
- **G3 (7 STL).** `convert_g2_meshes.py` with trimesh 5.2.1 / pycollada 0.9.3.
  - These are not locked; only the versions are recorded.
  - Byte identity depends on trimesh's binary-STL writer (header bytes, float32 rounding) staying the same.
  - Likely on identical versions. Never demonstrated.
- **G4, G5.** `build_model.py --revision 1305+`. The XML is serialised by ElementTree and has no timestamp in its
  header (`HEADER`, lines 297-307). The gripper gains and the calibration JSON come from MuJoCo computations
  (`calibrate_gripper`).
  - Byte identity needs the same MuJoCo build (4.0.1 is locked) and probably the same CPU and libm behaviour.
  - Plausible on the same platform, uncertain across platforms.
  - The rebuild has never been demonstrated (`D50 …/README.md`).
- **G6 (magnet table)**, `d8_1b_checks.py --tables-only` (about 8 min):
  - Container `FACT` (read in the WSL venv): numpy 2.5.4 `np.savez` writes each member through `zipf.open(fname,
    'w', force_zip64=True)` (`numpy/lib/_npyio_impl.py:785`). That creates `ZipInfo(name)`
    (`/usr/lib/python3.12/zipfile/__init__.py:1636-1638`), whose default `date_time` is `(1980,1,1,0,0,0)` (line
    403). There is no wall-clock timestamp, and the key order is fixed (`rho, z, h_deg, quad, C0, Cp, Cm, Ct`).
  - So the file bytes are a pure function of the float64 arrays, the `.npy` header format, and the zip layout of
    this Python/NumPy.
  - Arithmetic: deterministic loop order, but it uses `np.polynomial.legendre.leggauss` (an eigenvalue solve through
    NumPy's bundled LAPACK/OpenBLAS), `np.sin`/`np.cos`, `np.sum` (pairwise, SIMD) and `einsum` (SIMD). Any of these
    may round differently across CPU feature sets (AVX2 / AVX-512 dispatch) or NumPy versions.
  - `INFERENCE`: byte-identical on the same machine with the same wheel is likely. Across machines it is not
    guaranteed.
  - Every copy found on this machine (main tree and 6 worktrees, all `c2ff0fcc…`) carries the original 2026-11-15
    mtime or is a copy of it. None is an independent regeneration, so the question has never been tested.
  - The NumPy version used on 2026-11-15 is `UNVERIFIED`.
- **Pros:** no redistribution at all.
- **Cons:**
  - needs network access, the cadtools venv (outside the lock) and about 10 minutes;
  - the hash match is unproven for 10 of the 35 files (G3-G6);
  - a mismatch still reads INVALID ("artifact SHA-256 differs").

### (D) Document INVALID as the expected public result

- `REPRODUCE.md` §0.6 already explains it:
  - the per-tour 7/10 and the reasons reproduce through `criteria.py`, `verify_g4.py` (exit 0, 16/51 artifacts
    hashed) and D36 sections a (per trial), b-d and f-h;
  - only the run-level status needs the artifacts.
- **Pros:** zero cost, nothing to approve, true.
- **Cons:**
  - the word INVALID in a release reproduction is easy to misread;
  - D36 section e cannot be reproduced;
  - a reviewer cannot check the robot model the results depend on.

## 4. Recommendation (`PROPOSAL`)

1. **Now: D.** Keep §0.6 as the documented public result. Add one sentence: "INVALID here means only that 35
   git-ignored inputs are absent; it is not a run fault."
2. **For the G7 release: A.** Ship a separate opt-in bundle as a release asset (never committed), built by
   `tools/build_artifact_bundle.py --write`:
   - outside any repository;
   - from a working folder whose files match the manifest;
   - with the BSD-3 licence files and `BUNDLE_NOTICE.txt`.
   - Validation V1 (records only, no simulation; `PROPOSAL`): on a fresh clone, unpack the bundle and run
     `pr2_verdict_ro.py` with the default artifact check. Expected: integrity holds, NOT PASSED 7/10;
     `verify_g4.py --require-artifacts` exit 0.
3. **C as documented fallback**, chiefly the pinned upstream URLs for G1/G2.
   - Do not promise byte identity for G3-G6 until a regeneration is compared (V2: regenerate the table and the model
     in a scratch clone, then compare SHA-256; if they differ, report the largest array difference).
4. **B: only the `report.py` patch, if wanted.** Do not apply the `verdict.py` patch. It changes a G4 frozen path and
   makes PR2 INVALID through `code_problems` (§3 B).

## 5. Tool: `tools/build_artifact_bundle.py`

- Stdlib only. It has no network code and never writes inside a git working tree: `--out` and `--json` are refused
  there before any work.
- It reads the manifest (default `git show main:<PR2 manifest>`) and drops the artifacts tracked at `--tracked-rev`.
  It classifies the rest as DENY (STEP, GrabCAD, secrets → exit 2), ALLOW group (G1-G6 above), or UNCLASSIFIED (exit
  2).
- It checks every file against the manifest SHA-256, and every licence file against its recorded SHA-256 (else
  BLOCKED).
- Dry run by default. `--write --out DIR` copies the files and re-hashes each copy, then writes `BUNDLE_NOTICE.txt`
  and `BUNDLE_MANIFEST.json`.

Test, dry run only (`FACT`; `experiments/D50_verify_g4/artifact_bundle_dryrun/run_dry.{sh,txt}`; WSL venv, 10 GB
available, 2.1 s, 21.7 MB peak RSS). The working-folder files were read in place.

| Test | Result |
|---|---|
| T1: real PR2 manifest | 16 tracked, 35 untracked, **35 OK** (8,730,218 B), 6 licence files OK, exit 0, nothing copied |
| T2: fake manifest listing `g2_step_derived/step_measurements.json`, `Assembled_Rubiks_Cube.glb` and an unknown `.stl` | 2 DENY, 1 UNCLASSIFIED, exit 2 |
| T3: `--write --out` inside the worktree | refused, exit 1, no folder made |
| T4: `--write` without `--out` | refused, exit 1 |

`--write` was not exercised, by instruction. The two patch files were also checked for syntax (`ast.parse` of the
patched copies).

## 6. Web checks needed (`UNVERIFIED`; not fetched)

> Update 2026-12-23: done for the two robot sources (all 25 files equal upstream, both licence files equal; no `.gitattributes`). Still open: whether the root licence
> covers `xarm_description/`, and the GrabCAD page. See `release/ARTIFACT_BUNDLE_README.md` §2.5. The tool changed that day too: it now writes the archive itself (section 5 is history).

- https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/370c43965323c0944b433b202aac5058b5f907a9/ufactory_xarm7/assets/link1.stl
  (and the other 8 `assets/*.stl`): bytes equal to the manifest (Appendix A).
- https://raw.githubusercontent.com/xArm-Developer/xarm_ros2/ac736c92b02de7ca7e0be6f737d77d46707464d8/xarm_description/meshes/xarm7_1305/visual/link1.stl
  (and the other 15 `visual/*.stl` and `collision/*.obj`): bytes equal to the manifest.
- https://github.com/xArm-Developer/xarm_ros2/blob/ac736c92b02de7ca7e0be6f737d77d46707464d8/.gitattributes and
  https://github.com/google-deepmind/mujoco_menagerie/blob/370c43965323c0944b433b202aac5058b5f907a9/.gitattributes:
  LFS or end-of-line rules.
- https://github.com/xArm-Developer/xarm_ros2/blob/ac736c92b02de7ca7e0be6f737d77d46707464d8/LICENSE: the root
  licence, to confirm it covers `xarm_description/` (its `package.xml` says "TODO").
- https://grabcad.com/library/rotatable-rubik-s-cube-3-x-3-x-3-1: the creator's name for `NOTICE`. This needs a
  logged-in browser (403 to automated access). It is not needed for the bundle.

## 7. What the user must decide or provide

1. Choose among A / B (`report.py` patch only) / C / D. The recommendation is D now, A at G7, C as fallback.
2. If A:
   - approve redistributing the BSD-3 robot files as a release asset (not a commit) and the release channel;
   - confirm the STEP-measured +3 mm pad value in the MJCF is acceptable to ship;
   - approve the `BUNDLE_NOTICE.txt` text;
   - approve running V1.
3. If B: accept or reject the `report.py` patch. The `verdict.py` patch needs a G4 freeze-change decision and is not
   recommended.
4. Authorise V2 (the scratch regeneration test) if byte identity of a rebuild matters.
5. Still open from the licence audit: the GrabCAD creator's name (§6), for `NOTICE` gap L2.

## Appendix A. The 35 artifacts (SHA-256 = PR2 manifest = files on disk today)

| Path | Bytes | SHA-256 |
|---|---|---|
| experiments/D8_alignment/results/tables/tilt_4x2_1.19T_s1_r8_h1.5_q16x48.npz | 39192 | c2ff0fcc4443419c8fa06b43cbbae24f5d541843ac9500a1b75bb378ffd2481f |
| third_party_cad/robot/g2_meshes/base_link_g2.stl | 2506534 | 498cc0960eec6ba2cd535f064bf75f07e1ee21dd39420ed79b309af0ff1d2c33 |
| third_party_cad/robot/g2_meshes/left_finger_g2.stl | 242684 | 0dcdb9546d41e5adc9e42e8ec1ca3c376bf9174da5683c563a1e0ca0c455cdfd |
| third_party_cad/robot/g2_meshes/left_inner_knuckle_g2.stl | 366284 | ce9fdbb2256eb218aa5f87f4062c8d85731436324334cb66ec1b81a2a2a9cdfb |
| third_party_cad/robot/g2_meshes/left_outer_knuckle_g2.stl | 22284 | 5b075219e3bb72d4619e234c166fc5f71ee45a0d94b0d2a6ba91b3e08102191b |
| third_party_cad/robot/g2_meshes/right_finger_g2.stl | 242684 | 530ca99d2c01c512cd0e8ae17ca98dba7510331665c4026a94ea1db9113f414b |
| third_party_cad/robot/g2_meshes/right_inner_knuckle_g2.stl | 366284 | 4b5b5b0b3cb04bc7beb0be4d1d10b4470de7b62a61ee7a4b434c5ff0d0729603 |
| third_party_cad/robot/g2_meshes/right_outer_knuckle_g2.stl | 22284 | 37665db1aeacfbd95bc1e64ee19e5db8e67f1b78b60b93ca1d3700b0faefde33 |
| third_party_cad/robot/generated/xarm7_g2_1305+.xml | 15610 | a7a031b4811c7c01d1138286b9489478620fef3b041d7512fafc4c8e6e8097da |
| third_party_cad/robot/generated/xarm7_g2_1305+_gripper_calibration.json | 649 | 2c55021f99e7f32b5dd6a3357d4a6244c8a099c84ae1c793ec32047ad1d36896 |
| third_party_cad/robot/src/menagerie/ufactory_xarm7/assets/end_tool.stl | 13084 | e06112781cdd615b7df536569f50addb445a6f4b4acced6d53b0742018b6c768 |
| third_party_cad/robot/src/menagerie/ufactory_xarm7/assets/link1.stl | 184184 | 34b541122df84d2ef5fcb91b715eb19659dc15ad8d44a191dde481f780265636 |
| third_party_cad/robot/src/menagerie/ufactory_xarm7/assets/link2.stl | 225584 | 61e641cd47c169ecef779683332e00e4914db729bf02dfb61bfbe69351827455 |
| third_party_cad/robot/src/menagerie/ufactory_xarm7/assets/link3.stl | 237084 | 9e2798e7946dd70046c95455d5ba96392d0b54a6069caba91dc4ca66e1379b42 |
| third_party_cad/robot/src/menagerie/ufactory_xarm7/assets/link4.stl | 243684 | c757fee95f873191a0633c355c07a360032960771cabbd7593a6cdb0f1ffb089 |
| third_party_cad/robot/src/menagerie/ufactory_xarm7/assets/link5.stl | 229084 | 715ad5787c5dab57589937fd47289882707b5e1eb997e340d567785b02f4ec90 |
| third_party_cad/robot/src/menagerie/ufactory_xarm7/assets/link6.stl | 399384 | 85b320aa420497827223d16d492bba8de091173374e361396fc7a5dad7bdb0cb |
| third_party_cad/robot/src/menagerie/ufactory_xarm7/assets/link7.stl | 231684 | 97115d848fbf802cb770cd9be639ae2af993103b9d9bbb0c50c943c738a36f18 |
| third_party_cad/robot/src/menagerie/ufactory_xarm7/assets/link_base.stl | 304784 | cf52275a913a0977595f5d12373f06583513e26fe18b8cf2827c74da94a4f0be |
| third_party_cad/robot/src/xarm_ros2/xarm_description/meshes/xarm7_1305/collision/link1.obj | 148213 | aa269f7379ea559fe744eb70112e784632268d6fcd0d39c7690846adb832a44b |
| third_party_cad/robot/src/xarm_ros2/xarm_description/meshes/xarm7_1305/collision/link2.obj | 89590 | 50fab87b0c4c054da8c5c839c6d1033e6b74f128b7ae37c3589a8904f97c8c2c |
| third_party_cad/robot/src/xarm_ros2/xarm_description/meshes/xarm7_1305/collision/link3.obj | 87687 | 31ad8e2cf2dac7276a7f3223505c3129c59f3da80065d1c11e155e9a6a180630 |
| third_party_cad/robot/src/xarm_ros2/xarm_description/meshes/xarm7_1305/collision/link4.obj | 108958 | f68f76b787a1d36797d157c8cc92a65825b4b1f3b8fac9011cbbb35d000f6210 |
| third_party_cad/robot/src/xarm_ros2/xarm_description/meshes/xarm7_1305/collision/link5.obj | 74058 | 033f5b027de7d1eec614270b39a1b21c65ffc9be1229d367795efbc45fc91b41 |
| third_party_cad/robot/src/xarm_ros2/xarm_description/meshes/xarm7_1305/collision/link6.obj | 137606 | b0c995fec942f63983444b7278144e9f32898d06f537cd5cb9e182bc73cbb393 |
| third_party_cad/robot/src/xarm_ros2/xarm_description/meshes/xarm7_1305/collision/link7.obj | 66328 | 6af85f65f81897ac003c2dda095d2242f8d84d61f5b37cff2e725996b9a56615 |
| third_party_cad/robot/src/xarm_ros2/xarm_description/meshes/xarm7_1305/collision/link_base.obj | 124061 | a3c5a181d32b52915442dbf0940f226c58dcc85fca49ffd3047ca50cf2e6b011 |
| third_party_cad/robot/src/xarm_ros2/xarm_description/meshes/xarm7_1305/visual/link1.stl | 270984 | 8b6621cd3371670b77773db07dea9d7af3bc24c9c6b09ad2a7ae9242c1cb8b4f |
| third_party_cad/robot/src/xarm_ros2/xarm_description/meshes/xarm7_1305/visual/link2.stl | 210584 | 4eb7dd3c4444940af9e0b9ce54cb29720eb86ee19d4dd08a5ee7fbc28f9a063b |
| third_party_cad/robot/src/xarm_ros2/xarm_description/meshes/xarm7_1305/visual/link3.stl | 118984 | 890b340654579243f381694cffa149998e823adcee2a42d97907cf8c00d3e0ae |
| third_party_cad/robot/src/xarm_ros2/xarm_description/meshes/xarm7_1305/visual/link4.stl | 244184 | d56738276a5d3484c733af4d7b69e63087e4e340756d67d17354b6c82dc0b4d8 |
| third_party_cad/robot/src/xarm_ros2/xarm_description/meshes/xarm7_1305/visual/link5.stl | 239884 | 8ca41d66bcf38d6f12af70a9d8a4c5aafccd0ce541b011853f44a97490f830e4 |
| third_party_cad/robot/src/xarm_ros2/xarm_description/meshes/xarm7_1305/visual/link6.stl | 563584 | e0681550ce667f134988f297df6d6d3f026677ea9e57b38dae236be3e333d36b |
| third_party_cad/robot/src/xarm_ros2/xarm_description/meshes/xarm7_1305/visual/link7.stl | 202384 | 7604bde7881dc09ce16db57007bfc03e3885abe9d12da18e63b91cb1569d6d4f |
| third_party_cad/robot/src/xarm_ros2/xarm_description/meshes/xarm7_1305/visual/link_base.stl | 150084 | 80c82de2d3429765c97f9f8a17c107c3b830869fe1d8a8c681b2593f4fe21fc4 |

Licence files in the bundle: the Menagerie `LICENSE` and the `generated/LICENSE` copy (1,522 B, `4fe659325706d0fc
41592c8743d085a0bdf778056249f2a108943d22be916fb2`); the xarm_ros2 `LICENSE` and the `g2_meshes/LICENSE` copy
(1,538 B, `685e81e0cd30124e24e834ea2bf39bfead4efc9907d021bc9d1ae0f2dcea1431`); repository `LICENSE` (11,358 B,
`cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30`); repository `NOTICE` (main working tree, 1,218 B;
`d8444155e16f6391febeaf9d242ac89f0a79511b39545e154f03b63195378782`; read by the tool from `--repo`).
