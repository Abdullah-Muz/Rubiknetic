# Third-party licences: inventory (DRAFT)

**Status:** DRAFT, 2026-12-11. Groundwork for the G7 release check ([`REPRODUCE.md`](REPRODUCE.md) §8 item 8). This is
**not legal advice** and not a release sign-off. Nothing here changes a decision; the checklist at the end is a
`PROPOSAL` for the user.

**Labels** (as in `CLAUDE.md`): `FACT` (read from a file, from installed package metadata, or from a fetched page, as
stated), `INFERENCE`, `ASSUMPTION`, `PROPOSAL`, `UNKNOWN` (the metadata does not say; not guessed),
`BLOCKED/UNVERIFIED` (the source could not be read).

**Method (`FACT`).**
- Package licences were read on 2026-12-11 with `importlib.metadata` (fields `License`, `License-Expression`,
  `License-File`, and `License ::` classifiers, plus the licence files listed in each distribution's `RECORD`) in the
  WSL venvs `~/.venvs/rubiknetic`, `~/.venvs/cadtools` and `~/.venvs/drake` (all uv 0.13.5, Python 3.12.3). Nothing was
  installed. The upstream licence texts were **not** read for this draft, except where a row says so.
- "Outside the lock" imports: every tracked `*.py` file was parsed with `ast`; top-level imports that are not standard
  library, not a repository module and not a lock package are listed in §2.
- Where a column says "License field: text", the `License` metadata field holds a licence text, not an identifier;
  only its first line is quoted.

---

## 1. Packages in `uv.lock` (`FACT`, installed metadata in `~/.venvs/rubiknetic`)

29 distributions are installed; they equal the Linux resolution of `uv.lock` (REPRODUCE §1.2). Groups as in
`pyproject.toml`: core = `[project] dependencies` and their dependencies; `dev` = installed by a default `uv sync`;
`rl` = only with `--group rl`.

| Package | Lock version | Installed | Group | `License-Expression` | `License` field | Classifier | Licence files in the wheel |
|---|---|---|---|---|---|---|---|
| mujoco | 4.0.1 | 4.0.1 | core | Apache-2.0 | – | – | `LICENSE`, `LICENSES_THIRD_PARTY.md` |
| mujoco-core | 4.0.1 | 4.0.1 | core | Apache-2.0 | – | – | `LICENSE`, `LICENSES_THIRD_PARTY.md` |
| mujoco-studio | 4.0.1 | 4.0.1 | core | Apache-2.0 | – | – | `LICENSE`, `LICENSES_THIRD_PARTY.md` |
| mujoco-studio-wasm | 4.0.1 | 4.0.1 | core | Apache-2.0 | – | – | `LICENSE`, `LICENSES_THIRD_PARTY.md` |
| glfw | 2.11.0 | 2.11.0 | core | – | MIT | MIT License | `LICENSE.txt` |
| pyopengl | 3.1.10 | 3.1.10 | core | – | – | BSD License | bundled DLL licences (`freeglut_COPYING.txt`, `gle_COPYING`, …); no top-level licence file listed |
| websockets | 17.4 | 17.4 | core | BSD-3-Clause | – | – | `LICENSE` |
| numpy | 2.5.4 | 2.5.4 | core | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 | – | – | `LICENSE.txt` + bundled component licences |
| scipy | 1.18.1 | 1.18.1 | core | – | text: "Copyright (c) 2001-2002 Enthought, Inc. 2003, SciPy Developers." | BSD License | `LICENSE.txt` + bundled component licences |
| pytest | 9.2.0 | 9.2.0 | dev | MIT | – | – | `LICENSE` |
| iniconfig | 2.3.1 | 2.3.1 | dev | MIT | – | – | `LICENSE` |
| packaging | 26.3 | 26.3 | dev | Apache-2.0 OR BSD-2-Clause | – | – | `LICENSE`, `LICENSE.APACHE`, `LICENSE.BSD` |
| pluggy | 1.7.0 | 1.7.0 | dev | – | MIT | MIT License | `LICENSE` |
| pygments | 2.21.0 | 2.21.0 | dev | BSD-2-Clause | – | – | `LICENSE`, `AUTHORS` |
| colorama | 0.4.6 | **not installed** (lock: Windows only) | dev | **UNKNOWN** | – | – | not installed — unverified |
| stable-baselines3 | 2.9.2 | 2.9.2 | rl | – | MIT | – | `LICENSE`, `NOTICE` |
| gymnasium | 1.4.0 | 1.4.0 | rl | – | MIT License | MIT License | `LICENSE` |
| torch | 2.15.0 / 2.15.0+cpu (two lock entries, CPU index) | 2.15.0+cpu | rl | Apache-2.0 AND Apache-2.0 WITH LLVM-exception AND BSD-2-Clause AND BSD-3-Clause AND BSL-1.0 AND ISC AND MIT AND Zlib | – | – | `LICENSE` + `third_party/*/LICENSE` |
| cloudpickle | 3.1.3 | 3.1.3 | rl | BSD-3-Clause | – | – | `LICENSE` |
| farama-notifications | 0.0.6 | 0.0.6 | rl | – | – | MIT License | `LICENSE` |
| filelock | 4.3.2 | 4.3.2 | rl | MIT | – | – | `LICENSE` |
| fsspec | 2026.9.0 | 2026.9.0 | rl | BSD-3-Clause | – | – | `LICENSE` |
| jinja2 | 3.1.6 | 3.1.6 | rl | – | – | BSD License | `LICENSE.txt` |
| markupsafe | 3.0.4 | 3.0.4 | rl | BSD-3-Clause | – | – | `LICENSE.txt` |
| mpmath | 1.3.0 | 1.3.0 | rl | – | BSD | BSD License | `LICENSE` |
| networkx | 3.7 | 3.7 | rl | BSD-3-Clause | – | – | `LICENSE.txt` |
| setuptools | 84.2.1 | 84.2.1 | rl | MIT | – | – | `LICENSE` + vendored packages' licences |
| sympy | 1.14.0 | 1.14.0 | rl | – | BSD | BSD License | `LICENSE`, `AUTHORS` |
| typing-extensions | 4.16.0 | 4.16.0 | rl | PSF-2.0 | – | – | `LICENSE` |
| rubiknetic (this project, editable) | 0.0.0 | 0.0.0 | – | **none** | **none** | – | `LICENSE`, `NOTICE` (Apache-2.0, repository `LICENSE`) |

Notes:
- `FACT`: `pyproject.toml` has no `license` field, so the project's own metadata states no licence; the licence is
  only in the shipped `LICENSE`/`NOTICE` files.
- `FACT`: `docs/research/G3_DEPENDENCIES_2026-11-28.md` reviewed the `rl` group's licences on 2026-11-28 (MIT for
  stable-baselines3 and gymnasium, PyTorch's BSD-style licence, read from the upstream `LICENSE` files and wheel
  metadata). The table above agrees with it.
- `INFERENCE`: every licence named for the lock packages is a permissive licence (Apache-2.0, BSD, MIT, PSF-2.0, ISC,
  Zlib, BSL-1.0, 0BSD, CC0-1.0). The repository does not vendor any of these packages; it declares them. Their
  notices matter only if a release ships the packages themselves (a wheelhouse, container image or frozen venv).
- `UNKNOWN`: the exact SPDX identifier for pyopengl, jinja2, mpmath, sympy, scipy and farama-notifications (the metadata
  gives only "BSD"/"BSD License"/"MIT License" or a licence text). Not resolved here.

---

## 2. Packages used outside the lock

`FACT`: third-party imports in tracked `*.py` files that are not in `uv.lock`, with the venv in which the package is
installed on this machine. `~/.venvs/cadtools` and `~/.venvs/drake` are tool venvs outside the repository; they are
not locked and were not created from a committed file.

| Import (distribution) | Tracked files that import it | Installed in | Version | Licence metadata (`FACT`) |
|---|---|---|---|---|
| `trimesh` (trimesh) | 11: `experiments/P2_robot_model/convert_g2_meshes.py`, `D3_m3_prototype/tools/{decompose_cad,kdop_clip}.py`, `D4_drake_feasibility/t1_bearing.py`, `D5_follower_cube/tools/cad_layout.py`, `ER4_core_magnet_fit/er4_fit_geometry.py`, `ER9_anchored_core_layouts/side_checks/realfit/*.py` (5) | cadtools, drake | 5.2.1 | License field: text, "The MIT License (MIT)"; classifier MIT License; `LICENSE.md` |
| (pycollada; loaded by trimesh for `.dae`, not imported directly) | `convert_g2_meshes.py` (per its docstring and the P2 README) | cadtools | 0.9.3 | License "BSD"; `COPYING`, `AUTHORS.md` |
| (cascadio; not imported in a tracked file, named in docstrings) | `experiments/P2_robot_model/measure_g2_step.py` inputs; `D3_m3_prototype/tools/decompose_cad.py` | cadtools | 0.1.1 | License field: text, "The MIT License (MIT)"; one licence file, `LICENSE-cascadio.md`. `UNKNOWN`: licences of any CAD kernel bundled in the wheel (no other licence file is listed) |
| `coacd` (coacd) | `experiments/D3_m3_prototype/tools/decompose_cad.py` | cadtools | 1.0.14 | License "MIT"; classifier MIT License; `LICENSE` |
| (python-fcl; named in `decompose_cad.py` docstring; the FCL geometry check of `docs/research/CUBE_MECHANISM_FINDINGS.md` §3 used a scratchpad script) | – | cadtools | 0.7.0.11 | License "BSD"; classifier BSD License; `LICENSE` |
| `matplotlib` (matplotlib) | 3: `experiments/G3_env/diagnostics/rca_core_physics/{plot_axis,rca_plot}.py`, `G3_env/diagnostics/squaring/sq_plot.py` ("drake venv" per its docstring) | drake | 3.11.2 | License field: text, "License agreement for matplotlib versions 1.3.0 and later"; classifier Python Software Foundation License; `LICENSE`, font licences `LICENSE_DEJAVU`, `LICENSE_STIX` |
| `PIL` (pillow) | `docs/media/make_gif.py` (encode stage) | drake (13.0.0). The GIFs were encoded in a throwaway `/tmp/giftools` venv with Pillow 13.0.0 (`docs/media/README.md` line 50); that venv was not inspected | 13.0.0 | `License-Expression` MIT-CMU; `LICENSE` |
| `pydrake` (drake) | `experiments/D4_drake_feasibility/t1_bearing.py` | drake | 1.58.0 | License "Various"; classifiers BSD License **and** Other/Proprietary License; 124 licence files under `pydrake/doc/` (not reviewed) |
| (Mosek; not imported by the repository; installed alongside drake) | – | drake | 11.1.2 | License field: "https://mosek.com/products/license-agreement"; no licence file; **proprietary** (`INFERENCE` from the field; agreement not read) |

Other distributions in the tool venvs (dependencies, not imported by tracked code), `FACT` from metadata:
cadtools: Cython 3.3.1 (Apache-2.0), networkx 3.7 (BSD-3-Clause), numpy 2.5.4, scipy 1.18.1 (as §1), pypdf 7.0.1
(BSD-3-Clause), python-dateutil 4.0.0 (BSD-3-Clause), rtree 1.4.1 (MIT), tzdata 2026.6 (Apache-2.0). drake:
contourpy 1.4.0 (BSD-3-Clause), cycler 0.12.1 (classifier BSD License), fonttools 4.68.0 (MIT), kiwisolver 1.5.1
(classifier BSD License), packaging 26.3, pydot 4.0.1 (MIT), pyparsing 3.3.3 (MIT), PyYAML 6.0.3 (MIT),
python-dateutil 4.0.0, tzdata 2026.6, networkx/numpy/scipy/trimesh as above.

Notes:
- `FACT`: none of these is needed for the G1/G2 verdicts, the test suite or any scored run (REPRODUCE §1.2). They are
  needed to regenerate the robot meshes (trimesh, pycollada), to measure the G2 STEP (cascadio), for M3/D3–D5/ER4/ER9
  CAD side checks, for three G3 diagnostic plots, for the media GIFs, and for the D4 Drake feasibility probe.
- `INFERENCE`: as for §1, nothing here is vendored; the drake/Mosek proprietary terms matter only if those packages or
  a venv containing them were distributed, which no release plan proposes.

---

## 3. Non-code assets

### 3.1 Robot model sources (MuJoCo Menagerie, UFACTORY xarm_ros2): BSD-3-Clause
- **Sources (`FACT`, `third_party_cad/robot/SOURCES.md`, git-ignored, access date 2026-11-13):**
  - MuJoCo Menagerie `ufactory_xarm7`, https://github.com/google-deepmind/mujoco_menagerie, repo HEAD
    `370c43965323c0944b433b202aac5058b5f907a9` (2026-11-10); path's last commit `71f066ad0be9` (2026-07-04, per
    RM-01, not re-verifiable from the depth-1 clone).
  - xArm-Developer `xarm_ros2`, https://github.com/xArm-Developer/xarm_ros2, branch `humble`, HEAD
    `ac736c92b02de7ca7e0be6f737d77d46707464d8` (2026-10-20); G2 support in `74c98d4b92`, effort update `edf9418cd9`.
  - The short hashes also appear in the tracked [`../experiments/P2_robot_model/README.md`](../experiments/P2_robot_model/README.md)
    line 138 (`370c4396…`, `ac736c92…`) and in [`REPRODUCE.md`](REPRODUCE.md) §1.4. Source register:
    [`research/PHASE_0_SOURCE_REGISTER.md`](research/PHASE_0_SOURCE_REGISTER.md) S19.
- **Licence (`FACT`, local copies read 2026-12-11):** `third_party_cad/robot/src/menagerie/ufactory_xarm7/LICENSE` and
  `third_party_cad/robot/src/xarm_ros2/LICENSE` are BSD-3-Clause texts, "Copyright (c) 2018, UFACTORY Inc." (SHA-256
  `4fe65932…` and `685e81e0…`). The Menagerie model README says "This model is released under a BSD-3-Clause
  License". The derived folders carry copies: `generated/LICENSE` (same SHA-256 as the Menagerie file) and
  `g2_meshes/LICENSE` (same as the xarm_ros2 file). Menagerie's repository-root `LICENSE` is a per-directory
  collection, not this model's licence. The upstream pages were **not** re-fetched for this draft.
- **In the repository (`FACT`):** none of these files is tracked (`.gitignore`: `third_party_cad/`).
  `experiments/P2_robot_model/build_model.py` writes the licence into each generated XML's header (lines 299–301).
- **Tracked derivatives (`FACT`):** renders that show the robot meshes: `docs/media/g2_two_arm_u_turn.gif`,
  `docs/media/g2_u_turn_closeup.gif` (whitelisted in `.gitignore`), and `experiments/D27_colour_reader/png/*.png`
  (9 files). `INFERENCE`: renders of BSD-3-Clause meshes; BSD-3-Clause asks that binary redistributions reproduce the
  notice "in the documentation and/or other materials", so crediting UFACTORY's notice next to them is the cautious
  reading. `NOTICE` does not mention UFACTORY or Menagerie today (the README "not affiliated" line names them).

### 3.2 UFACTORY Gripper G2 STEP files: no licence
- **Sources (`FACT`, `SOURCES.md`):** `https://www.ufactory.cc/upfiles/download/202606/U65XVZIBKT24.zip` ("3D With
  Fingers", zip SHA-256 `74f0b074…`) and `https://www.ufactory.cc/upfiles/download/202606/1P5NSZWKZHX1.zip` ("3D
  Without Fingers", `75ffdafc…`), listed on https://www.ufactory.cc/download/.
- **Terms (`FACT`):** `SOURCES.md` records "No licence text in the zip or on the page" and the user's authorisation of
  2026-11-13 ("its fine to use them") for measurements; also
  [`research/G2_STEP1_MODEL_SOURCE_STATUS_2026-11-26.md`](research/G2_STEP1_MODEL_SOURCE_STATUS_2026-11-26.md)
  lines 14 and 48 ("Not redistributed unless UFACTORY gives a licence").
- **Re-checked 2026-12-11 (`FACT`, fetched https://www.ufactory.cc/download/ through an automated page summary, so
  the wording may not be verbatim):** the page states no licence or redistribution terms for the 3D files; the footer
  reads "Copyright @ 2026 Ufactory All Rights Reserved"; "Gripper G2 → 3D With Fingers / 3D Without Fingers" are
  listed. The site's "Legal Notice" page was **not** read (`BLOCKED/UNVERIFIED`).
- **Derived files (`FACT`):** `third_party_cad/robot/g2_step_derived/*.glb` and `step_measurements.json`
  (git-ignored). Tracked: only numbers (P2 README §3: fingertip span, fasteners, mount), and the two model choices they
  informed (85 mm open gap from the user manual, 3 mm pad extension). No STEP geometry is in the MJCF (P2 README §3).

### 3.3 GrabCAD cube "Rotatable Rubik's Cube 3 x 3 x 3": licence unknown
- **Source (`FACT`, [`research/CUBE_MECHANISM_FINDINGS.md`](research/CUBE_MECHANISM_FINDINGS.md) §3, lines 58–80):**
  https://grabcad.com/library/rotatable-rubik-s-cube-3-x-3-x-3-1. The page returned HTTP 403 to automated access, so
  the author and the model's terms were **never read** (`BLOCKED/UNVERIFIED`). The document's rule: "Do not commit
  the CAD, or meshes derived from it, to the public repo until the author's terms are confirmed."
- **GrabCAD general terms, re-checked 2026-12-11:**
  - https://help.grabcad.com/article/246-how-can-models-be-used-and-shared (fetched through an automated page
    summary; wording may not be verbatim). `FACT` as summarised: downloaded models are "generally for private use";
    local changes and prints are allowed "as long as those changes remain local"; non-commercial public showcasing
    should attribute the original creator and link the original model; commercial use needs the designer's explicit
    permission. The page does not address redistributing the model files.
  - https://grabcad.com/terms returned HTTP 403 (`BLOCKED/UNVERIFIED`).
- **Local files (`FACT`, all git-ignored):** `rotatable-rubik-s-cube-3-x-3-x-3-1.snapshot.54.zip` at the repository root
  (2.57 MB; `.gitignore` `*.snapshot.*.zip`), `third_party_cad/Assembled_Rubiks_Cube.glb`,
  `third_party_cad/m3_hulls_t0.01.json`, `m3_hulls_t0.03.json`, `m3_hulls_t0.03_kdop.json` (derived hulls).
- **Tracked derivatives (`FACT`):** numbers only: `experiments/ER4_core_magnet_fit/results/*.json` and `REPORT.md`,
  `experiments/ER9_anchored_core_layouts/side_checks/` ("only numbers are kept", its README line 31),
  `CUBE_MECHANISM_FINDINGS.md` §3. `INFERENCE`: measured dimensions are facts rather than the model itself, but the
  model's terms are unknown, so this is a review item, not a cleared one.

### 3.4 OpenAI robogym cube files: MIT (vendored, tracked)
- `FACT`: `experiments/D9_openai_baseline/robogym/rubik_perpendicular.xml` and `roundcube.msh`, copied unchanged from
  https://github.com/openai/robogym at `9ff1111fd557b1a01911d7d8c9d59a453071c96e` (downloaded 2026-11-14), with the
  MIT `LICENSE` ("Copyright (c) 2020 OpenAI") and `SOURCE.md` (SHA-256 per file) in the same folder. `NOTICE` names
  them. This is the only third-party material tracked in the repository found by this inventory (search: tracked files
  containing a copyright line or SPDX tag, and tracked mesh/model/image extensions).

### 3.5 Project-generated data
- `FACT`: the magnet near-field tables (`experiments/*/tables/`, `D8_alignment/results/tables/`) are git-ignored
  caches produced by repository code (`d8_1b_checks.py --tables-only`); no third-party terms apply to them as far as
  this inventory found. All other tracked records, plots and renders are produced by repository code (subject to §3.1
  for renders that show the robot).

---

## 4. Release checklist (`PROPOSAL`, for the user's decision)

**Must stay out of a public release (`FACT` that no licence permits redistribution):**
1. UFACTORY G2 STEP zips and everything derived from their geometry (`g2_step_derived/*.glb`,
   `step_measurements.json`).
2. The GrabCAD cube: the `*.snapshot.*.zip`, `third_party_cad/Assembled_Rubiks_Cube.glb`, `m3_hulls_*.json`, and any
   mesh derived from it, until the model's author and terms are confirmed.
3. Any tool venv, wheelhouse or container that contains drake/Mosek (proprietary component) — none is planned.
4. Check before tagging: `git ls-files third_party_cad '*.snapshot.*.zip' '*.step' '*.STEP' '*.glb'` is empty
   (today: empty, `FACT`), and a release archive is built from `git archive`, not from the working folder (the working
   folder holds the files above).

**May be shipped, with attribution, or regenerated by the user (`INFERENCE` from BSD-3-Clause):**
5. The robot model (Menagerie `ufactory_xarm7`, xarm_ros2 G2 meshes, the generated `xarm7_g2_1305+.xml` and
   `g2_meshes/*.stl`). Either (a) do not ship them and document the regeneration (REPRODUCE §1.4, with the commit
   hashes in §3.1 above and a committed copy of the provenance now only in the git-ignored `SOURCES.md`), or (b) vendor
   them with both BSD-3-Clause licence files and a `NOTICE` entry. Either choice needs the user's approval; a
   regeneration path also needs the mesh-conversion tools (trimesh 5.2.1, pycollada 0.9.3) pinned somewhere.
6. Add a `NOTICE` entry crediting UFACTORY's BSD-3-Clause notice for the tracked renders
   (`docs/media/*.gif`, `experiments/D27_colour_reader/png/*.png`).
7. Keep the robogym `LICENSE` and `SOURCE.md` with the two vendored files (already done).

**Metadata and documentation:**
8. Declare the project licence in `pyproject.toml` (`license = "Apache-2.0"` and `license-files`). Note that
   `pyproject.toml` and `uv.lock` are G1 frozen paths (already changed since the G1 manifest commit), so this needs the
   user's decision like any frozen-path edit.
9. Resolve the `UNKNOWN` SPDX identifiers in §1 from each project's upstream `LICENSE` file if a release ships
   dependencies; otherwise state that dependencies are installed from PyPI / the PyTorch CPU index under their own
   licences (as `NOTICE` already says).
10. Re-read the GrabCAD model page (needs a browser login; automated access gets HTTP 403) and the UFACTORY Legal
    Notice page, and record the outcome in `docs/DECISION_LOG.md`.
11. Record a `NOTICE`/README line for "Rubik's Cube" trademark use (README line 167 already disclaims affiliation).

## 5. Items not verified in this draft
- Upstream licence texts of the §1/§2 packages (only installed metadata was read).
- The GrabCAD model's author and licence; `https://grabcad.com/terms` (HTTP 403).
- UFACTORY's Legal Notice page; whether UFACTORY grants any CAD licence on request.
- The `/tmp/giftools` venv used to encode the GIFs (only its documented Pillow version).
- Licences of components bundled inside the cascadio and drake wheels (not reviewed).
- The Mosek licence agreement (not read).
