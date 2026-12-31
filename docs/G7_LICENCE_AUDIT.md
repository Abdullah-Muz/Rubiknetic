# G7 licence and third-party audit (DRAFT, 2026-12-19)

> **Status note (2026-12-22, docs-status-sync):** The paper draft (`docs/paper/`) has been moved out of this public repository (commit `28386d2`); paths under `docs/paper/` here no longer resolve on `main`. The `docs/paper/` parts of A6 and A14, gap L3 (fonts in `docs/paper/main.pdf`) and §5.3 no longer apply to the public repository; they apply to the private copy.

> **DRAFT for G7 (release and reproducibility). Not legal advice and not a G7 pass.** Written on branch
> `g7-repro-guide` while the G4 round-2 pilot (PR2) was running. No file outside this document was changed; the
> `NOTICE` and `README.md` changes in §5 are **proposals as text only**. No simulation was run.
>
> Labels: `FACT` (checked today at the stated source or in the repository), `INFERENCE` (reasoned from facts),
> `ASSUMPTION`, `PROPOSAL`, `UNVERIFIED`/`BLOCKED` (the source could not be read).

It builds on two earlier audits and does not repeat their evidence where it still holds:
- `docs/THIRD_PARTY_LICENSES.md` (draft 2026-12-11; package metadata, robot-file SHA-256s, release checklist);
- `docs/RELEASE_READINESS_2026-12-18.md` §1 (14-row inventory, history audit, documentation inaccuracies).

New here:
- every licence was re-checked at its official source on 2026-12-19 (§1);
- the fonts embedded in `docs/paper/main.pdf` and its figure PDFs, and the font drawn into the GIF captions (§2.5);
- the BSD-3-Clause condition-text obligation for the robot renders (§3, gap L1);
- PyPI metadata for all 29 locked packages, which settles `colorama` (§2.3).

## 1. Method and sources (all accessed 2026-12-19)

`FACT`: fetched by a stdlib Python script (no project code, no MuJoCo; downloads kept in the scratchpad as data):

| # | Source | URL | Result |
|---|---|---|---|
| S1 | MuJoCo licence at the locked tag | https://raw.githubusercontent.com/google-deepmind/mujoco/4.0.1/LICENSE | 200; Apache-2.0; SHA-256 `cfc7749b96f63bd3…`, equal to `main` and to this repository's own `LICENSE` |
| S2 | Menagerie `ufactory_xarm7/LICENSE` at the pinned commit `370c4396…` | https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/370c43965323c0944b433b202aac5058b5f907a9/ufactory_xarm7/LICENSE | 200; first line "Copyright (c) 2018, UFACTORY Inc."; SHA-256 `4fe659325706d0fc…`, equal to `THIRD_PARTY_LICENSES.md` |
| S3 | Menagerie `ufactory_xarm7/README.md`, same commit | …/ufactory_xarm7/README.md | 200; "This model is released under a [BSD-3-Clause License](LICENSE)." |
| S4 | Menagerie root `LICENSE`, same commit | …/370c4396…/LICENSE | 200; a per-directory collection; line 7600 "License for contents in the directory 'ufactory_xarm7/'" |
| S5 | `xarm_ros2/LICENSE` at the pinned commit `ac736c92…` | https://raw.githubusercontent.com/xArm-Developer/xarm_ros2/ac736c92b02de7ca7e0be6f737d77d46707464d8/LICENSE | 200; "Copyright (c) 2018, UFACTORY Inc."; SHA-256 `685e81e0cd30124e…`, equal to `THIRD_PARTY_LICENSES.md` |
| S6 | robogym `LICENSE` at the pinned commit `9ff1111f…` | https://raw.githubusercontent.com/openai/robogym/9ff1111fd557b1a01911d7d8c9d59a453071c96e/LICENSE | 200; "MIT License / Copyright (c) 2020 OpenAI"; SHA-256 `271d45b4b4594ff7…`, equal to the tracked `experiments/D9_openai_baseline/robogym/LICENSE` |
| S7 | GrabCAD model page | https://grabcad.com/library/rotatable-rubik-s-cube-3-x-3-x-3-1 | **403** (`BLOCKED`) |
| S8 | GrabCAD terms | https://grabcad.com/terms | **403** (`BLOCKED`) |
| S9 | GrabCAD help article 246 | https://help.grabcad.com/article/246-how-can-models-be-used-and-shared | 200; read in full (quotes in §2.4) |
| S10 | UFACTORY download page | https://www.ufactory.cc/download/ | 200; the only rights statement found is the footer "Copyright @ 2026 Ufactory All Rights Reserved." |
| S11 | PyPI JSON metadata for the 29 locked packages at their locked versions | `https://pypi.org/pypi/<name>/<version>/json` | 200 for all 29 (table in §2.3) |
| S12 | Pillow `ImageFont.load_default` at 13.0.0 | https://raw.githubusercontent.com/python-pillow/Pillow/13.0.0/src/PIL/ImageFont.py | 200; docstring line 1095: "load a version of Aileron Regular, https://dotcolon.net/fonts/aileron" |
| S13 | Aileron font page | https://dotcolon.net/fonts/aileron | 200; page metadata `"license":"https://creativecommons.org/publicdomain/zero/1.0/"` (CC0) |
| S14 | Matplotlib STIX font licence | https://raw.githubusercontent.com/matplotlib/matplotlib/main/LICENSE/LICENSE_STIX | 200; "This Font Software is licensed under the SIL Open Font License, Version 1.1." |
| S15 | CTAN `amsfonts` (Computer Modern / AMS Type 1) | https://ctan.org/json/2.0/pkg/amsfonts | 200; `"license":"ofl"`; "also includes the canonical Type 1 versions of the Computer Modern family" |
| S16 | CTAN `urw-base35` (Nimbus Roman No9 L, Nimbus Mono L) | https://ctan.org/json/2.0/pkg/urw-base35 | 200; `"license":"gpl"` |
| S17 | CTAN `urw/base35/README.base35` | https://mirrors.ctan.org/fonts/urw/base35/README.base35 | 200; "for distribution under the GNU General Public License. Each of these fonts is individually covered by the license" |
| S18 | GNU GPL FAQ, font exception | https://www.gnu.org/licenses/gpl-faq.html#FontException | 200; the optional exception text "if you create a document which uses this font, and embed this font … this font does not by itself cause the resulting document to be covered by the GNU General Public License" |
| S19 | CTAN `tex-gyre` | https://ctan.org/json/2.0/pkg/tex-gyre | 200; `"license":"gfl"` (GUST Font License) |
| S20 | CTAN `ieeetran` | https://ctan.org/json/2.0/pkg/ieeetran | 200; `"license":"lppl1.3"` |

Repository facts (`FACT`, branch `g7-repro-guide` at `47f2054`):
- `git ls-files` finds no tracked font file (`*.ttf`, `*.otf`, `*.pfb`, `*.woff*`) and no tracked robot mesh or MJCF
  apart from the two robogym files.
- Embedded fonts were listed with a stdlib script that reads `/BaseFont` and `/FontFile*` entries (raw and
  Flate-decoded streams):
  - `docs/paper/main.pdf`: Computer Modern (CMR, CMMI, CMSY, several sizes), NimbusRomNo9L (Regu, Medi, ReguItal,
    MediItal), NimbusMonL-Regu, STIXGeneral (Regular, Italic); all subset-embedded (`FontFile`, `FontFile2`);
  - `docs/paper/figs/fig_g2_moves.pdf` and `fig_margins.pdf`: STIXGeneral Regular and Italic only (subset,
    `FontFile2`), from Matplotlib's `mathtext.fontset = "stix"` (`make_figs.py:43`).
- `docs/media/make_gif.py:162-177` draws the captions with `ImageFont.load_default`.
- No tracked source file carries a third-party copyright header except the robogym `LICENSE` (search:
  `git grep -i -E "copyright \(c\)|SPDX-License|adapted from|ported from|copied from"`; every other hit is project
  text). `experiments/P2_robot_model/build_model.py` names the UFACTORY BSD-3 inputs in its docstring; it reads them at
  run time from the git-ignored `third_party_cad/` and writes its output there too.

## 2. Asset-by-asset status

### 2.1 Summary

| # | Asset | Licence (verified today) | Redistributed by the repo? | Obligations if redistributed | Status / gap |
|---|---|---|---|---|---|
| A1 | Rubiknetic code, docs, records | Apache-2.0 (S1: `LICENSE` byte-equal to the official text) | yes (own work) | keep `LICENSE`, `NOTICE` | OK |
| A2 | MuJoCo 4.0.1 (`mujoco`, `mujoco-core`, `mujoco-studio`, `mujoco-studio-wasm`) | Apache-2.0 (S1, S11; wheels list `LICENSE` and `LICENSES_THIRD_PARTY.md`) | **no**: a declared dependency (`pyproject.toml`, `uv.lock`) | none unless wheels or an environment image are shipped; then the wheels' `LICENSE` and `LICENSES_THIRD_PARTY.md` travel with them | OK; cited in the paper (`main.tex:113`) |
| A3 | Menagerie `ufactory_xarm7` MJCF and STL meshes | BSD-3-Clause, Copyright (c) 2018, UFACTORY Inc. (S2-S4) | **no**: in ignored `third_party_cad/` | n/a for the files | OK for the files |
| A4 | `xarm_ros2` (joint limits, 1305 meshes, G2 `.dae`) | BSD-3-Clause, same notice (S5) | **no** | n/a | OK |
| A5 | Generated robot model (`xarm7_g2_*.xml`, calibration JSON, `g2_meshes/*_g2.stl`) | derived from A3+A4, so BSD-3-Clause (`INFERENCE`) | **no** (ignored) | if ever shipped: both licence texts | OK while ignored |
| A6 | Renders of the robot: `docs/media/*.gif` (2), `experiments/D27_colour_reader/png/*.png` (9), `docs/paper/figs/fig_scene.png`, `fig_scene_closeup.png`, and `docs/paper/main.pdf` which embeds them | derived from A3+A4 (`INFERENCE`) | **yes** | BSD-3-Clause condition 2 (S2): redistributions "in binary form must reproduce the above copyright notice, this list of conditions and the following disclaimer in the documentation and/or other materials" | **gap L1**: `NOTICE` names all four groups and gives the copyright line, but the conditions and disclaimer text are not in the repository (§3) |
| A7 | UFACTORY Gripper G2 STEP zips and files derived from them (`g2_step_derived/*.glb`, `step_measurements.json`) | **no licence**; S10 footer "All Rights Reserved" | **no** (ignored) | must not be redistributed | OK while ignored; numbers measured from it are discussed in `THIRD_PARTY_LICENSES.md` |
| A8 | GrabCAD "Rotatable Rubik's Cube 3 x 3 x 3" (snapshot zip, `.glb`, hulls) | **UNVERIFIED** (S7, S8 403); S9 says downloads are "generally for private use" | **no** (ignored; history audit in `RELEASE_READINESS` §1 found none pushed) | must not be redistributed | OK while ignored |
| A9 | Numbers measured from A8 (`magnets.py:153` `REAL_RADIUS`, `ER4`, `ER9/side_checks`, `CUBE_MECHANISM_FINDINGS.md` §3) | facts, not the model (`INFERENCE`) | yes (numbers only) | S9: for "non-commercial public use … attribute the model's original creator, and include a web link to the original model" | **gap L2**: no credit line in `NOTICE` or the paper; creator name `UNVERIFIED` (S7 403) |
| A10 | OpenAI robogym `rubik_perpendicular.xml`, `roundcube.msh` | MIT, Copyright (c) 2020 OpenAI (S6) | **yes** (vendored, unchanged) | keep the copyright and permission notice | OK: `LICENSE` byte-equal to upstream, `SOURCE.md`, `NOTICE` entry |
| A11 | Magnet near-field tables (`experiments/*/tables/*.npz`) | project-generated (`d8_1b_checks.py --tables-only`, generic N35 parameters) | **no** (ignored cache) | – | OK; a release that ships them ships own work |
| A12 | The other 25 locked Python packages | all permissive (§2.3) | **no** (declared only) | only if a wheelhouse, venv or image is shipped | OK; `colorama` now resolved (BSD) |
| A13 | Tool venvs outside the lock (trimesh, pycollada, cascadio, coacd, matplotlib, Pillow, drake, **Mosek, proprietary**) | per `THIRD_PARTY_LICENSES.md` §2 (installed metadata; not re-fetched today) | **no** | never ship a drake/Mosek venv | OK; unchanged |
| A14 | Fonts embedded in `docs/paper/main.pdf` and the figure PDFs | Computer Modern/AMS: OFL (S15); STIX: OFL (S14); Nimbus Roman No9 L / Nimbus Mono L: GPL (S16, S17) | **yes**, as subsets inside tracked PDFs | OFL: fonts may be "bundled, embedded" (S14); GPL fonts: see §2.5 | **gap L3** (low): GPL-licensed Nimbus subsets in a tracked PDF; font exception not verified for these files |
| A15 | Font drawn into the GIF captions | Aileron Regular via Pillow `load_default` (S12), CC0 (S13) | rasterised pixels only, no font file | none | OK |
| A16 | Matplotlib plots (`experiments/G3_env/**/plots`, `analysis_*` PNGs; paper figure PDFs) | own work; raster PNGs contain no font file; the PDFs embed STIX (A14) | yes | none beyond A14 | OK |
| A17 | IEEEtran class (`main.tex:8`) | LPPL 1.3 (S20) | **no** (not tracked; used to build) | none for the output PDF (`ASSUMPTION`, not checked against the LPPL text) | OK |
| A18 | "Rubik's Cube" name; UFACTORY and Google DeepMind names | trademarks / names | – | descriptive use, no endorsement | README disclaimer exists (`README.md:197`); **gap L4**: not in `NOTICE` or the paper |

### 2.2 MuJoCo, Menagerie, xarm_ros2 (A2-A6)

`FACT`:
- S1: the MuJoCo licence at tag `4.0.1` and at `main` are the same Apache-2.0 text, byte-equal to this repository's
  `LICENSE` (SHA-256 `cfc7749b…`).
- S11: all four MuJoCo wheels at 4.0.1 declare `license_expression = 'Apache-2.0'` and ship `LICENSE` and
  `LICENSES_THIRD_PARTY.md`.
- S2, S5: the robot licence files at the pinned commits are byte-equal to those recorded in
  `THIRD_PARTY_LICENSES.md` (SHA-256 `4fe65932…`, `685e81e0…`), so nothing changed upstream at those commits.
- S3, S4: the Menagerie model README states BSD-3-Clause; the Menagerie root licence is a per-directory collection
  with its own section for `ufactory_xarm7/`.

`INFERENCE`: the repository does not redistribute MuJoCo or the robot files, so their obligations bite only on the
renders (A6, gap L1) and on any future release that ships the generated model or a container image.

### 2.3 Locked Python packages (A2, A12): PyPI metadata at the locked versions (S11)

`FACT` (field shown: `license_expression` where set, else `license`, else the trove classifier):

| Package | Version | Licence | Package | Version | Licence |
|---|---|---|---|---|---|
| cloudpickle | 3.1.3 | BSD-3-Clause | networkx | 3.7 | BSD-3-Clause |
| colorama | 0.4.6 | BSD License (classifier) | numpy | 2.5.4 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 |
| farama-notifications | 0.0.6 | MIT (classifier) | packaging | 26.3 | Apache-2.0 OR BSD-2-Clause |
| filelock | 4.3.2 | MIT | pluggy | 1.7.0 | MIT |
| fsspec | 2026.9.0 | BSD-3-Clause | pygments | 2.21.0 | BSD-2-Clause |
| glfw | 2.11.0 | MIT | pyopengl | 3.1.10 | BSD License (classifier) |
| gymnasium | 1.4.0 | MIT | pytest | 9.2.0 | MIT |
| iniconfig | 2.3.1 | MIT | scipy | 1.18.1 | BSD License (classifier) |
| jinja2 | 3.1.6 | BSD License (classifier) | setuptools | 84.2.1 | MIT |
| markupsafe | 3.0.4 | BSD-3-Clause | stable-baselines3 | 2.9.2 | MIT (ships a `NOTICE`) |
| mpmath | 1.3.0 | BSD | sympy | 1.14.0 | BSD |
| mujoco, mujoco-core, mujoco-studio, mujoco-studio-wasm | 4.0.1 | Apache-2.0 | torch | 2.15.0 | Apache-2.0 AND Apache-2.0 WITH LLVM-exception AND BSD-2-Clause AND BSD-3-Clause AND BSL-1.0 AND ISC AND MIT AND Zlib |
| typing-extensions | 4.16.0 | PSF-2.0 | websockets | 17.4 | BSD-3-Clause |

Notes:
- `FACT`: `colorama` was `UNKNOWN` in `THIRD_PARTY_LICENSES.md`; PyPI's classifier is "BSD License", matching the
  BSD-3-Clause found from GitHub in `RELEASE_READINESS` row 12.
- `FACT`: the lock pins `torch 2.15.0+cpu` from the PyTorch CPU index; the PyPI metadata above is for `2.15.0`.
  `INFERENCE`: the CPU build is the same project under the same licence; not checked separately.
- `INFERENCE`: no copyleft licence appears in the locked set; none is redistributed by the repository.

### 2.4 GrabCAD cube (A8, A9)

`FACT`:
- S7 and S8 return HTTP 403 today, as on 2026-12-11 and 2026-12-18. The model's author and licence stay `UNVERIFIED`.
- S9 (read in full today) says:
  - downloaded models are "generally for private use";
  - local changes are welcome "as long as those changes remain local to your computer";
  - for "non-commercial public use … Please make sure to attribute the model's original creator, and include a web
    link to the original model that inspired your design";
  - it does not address redistributing the files.

`INFERENCE`: the repository keeps the CAD out (correct). A paper or release that uses numbers measured from it is a
public, non-commercial showing, so the attribution GrabCAD asks for should be given (gap L2). The creator's name
needs a logged-in browser read of S7 (a user action).

### 2.5 Fonts (A14, A15)

`FACT`:
- `main.pdf` embeds subsets of Computer Modern (OFL per S15), STIXGeneral (OFL per S14, via the figure PDFs), and
  NimbusRomNo9L and NimbusMonL (URW base35, GPL per S16 and S17).
- S14 (OFL 1.1): fonts "can be bundled, embedded, redistributed and/or sold with any software", provided each copy
  of the Font Software carries the copyright notice and licence. A subset embedded in a document is not distributed
  as Font Software on its own (`INFERENCE`, the usual reading of the OFL FAQ; the FAQ itself was not opened).
- S18: the GNU project offers an optional font exception so that embedding a GPL font does not by itself make the
  document GPL-covered. Whether the URW base35 files carry that exception was **not verified**: S17 does not mention
  it, and the font files were not opened.
- The Times-like text font comes from IEEEtran's default font set-up (`main.tex:8-9`; `\usepackage[T1]{fontenc}`, no
  explicit font package).

`INFERENCE`: embedding Nimbus subsets in PDFs is near-universal practice for IEEE-style papers, and the risk is low.
It is still the one place where a copyleft-licensed work is inside a tracked file, so it is listed as gap L3. A
zero-effort route exists: TeX Gyre Termes (GUST Font License, S19) is a Times-like replacement; whether
`\usepackage{newtxtext}` or `tgtermes` changes the paper's layout was not tested (no rebuild was run).

A15: `FACT` (S12, S13): Pillow's default font is Aileron Regular, CC0. The GIFs contain only pixels.

## 3. Gaps (ranked)

| ID | Gap | Evidence | Severity (`INFERENCE`) | Fix (`PROPOSAL`) |
|---|---|---|---|---|
| L1 | Robot renders (A6) are redistributed with the UFACTORY copyright line but without the BSD-3-Clause conditions and disclaimer | S2 condition 2; `NOTICE` lines for `docs/media`, D27 PNGs, paper figures | medium: easy to cure, and the only licence condition currently unmet | add the UFACTORY BSD-3-Clause text as a tracked file (proposed path `LICENSES/UFACTORY-BSD-3-Clause.txt`, byte copy of S2, SHA-256 `4fe65932…`) and point `NOTICE` at it (§5.1); add one credit sentence to the paper's figure captions or acknowledgements |
| L2 | No GrabCAD credit for the measured numbers (A9) | S9; `RELEASE_READINESS` row 9 | low-medium: GrabCAD asks for it for public non-commercial use | `NOTICE` line (§5.1) once the creator's name is read from S7 by the user; until then the URL alone |
| L3 | GPL-licensed Nimbus font subsets embedded in `docs/paper/main.pdf` | §2.5 | low | either confirm the URW font exception (user reads the `.pfb` headers or the TeX Live `urw-base35` docs) or rebuild with TeX Gyre Termes / newtx; record the choice |
| L4 | Trademark/no-endorsement line is only in the README | `README.md:197` | low | repeat it in `NOTICE` (§5.1) and the paper (`main.tex:410` TODO) |
| L5 | Paper licence statement missing | `main.tex:410` "TODO before submission: public repository URL, release tag, and licence statement" | low (pre-submission item) | add with the release tag at G7 |
| L6 | `pyproject.toml` declares no licence | `RELEASE_READINESS` §1; `pyproject.toml` is a G1-frozen path | low (metadata only; the package is not published to PyPI) | leave unchanged while frozen; record in the G7 checklist |
| L7 | `.github/workflows/ci.yml:62` says the G2 scene tests need `third_party_cad/` "(GrabCAD terms)"; the inputs are BSD-3 robot files and one near-field table | `RELEASE_READINESS` §1.2 | low (wrong comment, no licence effect) | change "(GrabCAD terms)" to "(BSD-3-Clause UFACTORY robot files; not redistributed)" — a separate small commit, user approval needed because CI files are shared |
| L8 | `THIRD_PARTY_LICENSES.md` is stale in three places: `colorama` `UNKNOWN`; §3.1 "NOTICE does not mention UFACTORY or Menagerie today"; §3.1 render list without the paper figures | §2.3; `RELEASE_READINESS` §1.2 | low | update that file at G7 (not done here, to keep this branch's change to one new document) |
| L9 | No distribution-level notice for a future container or wheelhouse | A2, A12, A13 | none today | if G7 ships an image: include each wheel's licence files (MuJoCo `LICENSES_THIRD_PARTY.md`, numpy and torch bundled licences, stable-baselines3 `NOTICE`) and never the drake/Mosek venv |

Items that are **not** gaps (`FACT` unless marked):
- the CAD and robot model files are not tracked (`.gitignore:75`: `third_party_cad/`) and, per the
  `RELEASE_READINESS` history audit, were never pushed;
- the magnet tables are git-ignored (`.gitignore:76-81`);
- the robogym files have their licence and provenance next to them;
- the README and `NOTICE` describe the GrabCAD CAD as not in the repository.

**Follow-up (2026-12-19, later):** exact diffs for L1, L2, L4, L5 (paper text), L7 and L8, each `git apply --check`
clean, the L3 research (the embedded Nimbus 1.05 programs carry URW's PDF-embedding exception; no font substitution
needed) and the L6 / L9 decision items are in `docs/POST_PR2_DOC_FIXES.md` §2-§9, to apply after PR2.

## 4. Comparison with `NOTICE` and `RELEASE_READINESS_2026-12-18.md`

`FACT` (current `NOTICE` at `47f2054`):
- it credits robogym (MIT) with paths, URL, copyright, licence location;
- it credits UFACTORY (BSD-3-Clause, copyright line) for `docs/media/*.gif`, the D27 PNGs and, since `03e7f44`,
  `docs/paper/figs/fig_scene*.png`;
- it says GrabCAD CAD is not in the repository and dependencies keep their own licences.

Against `RELEASE_READINESS` §1:
- row 5 gap (paper figures missing from `NOTICE`): **closed** by `03e7f44`;
- row 9 proposal (GrabCAD credit): **still open** (L2);
- row 12 (`colorama`): confirmed again from PyPI (S11);
- row 14 proposal (trademark line in `NOTICE` and paper): **still open** (L4);
- §1.2 CI comment: **still open** (L7);
- new here: L1 (BSD-3 conditions text), L3 (fonts), L5 (paper licence TODO), L9 (distribution notices).

`RELEASE_READINESS` row 5 also lists `main.pdf` as embedding the renders. `NOTICE` covers the PNGs by path, not the
PDF. `INFERENCE`: the proposed wording in §5.1 names `docs/paper/main.pdf` explicitly so a reader of the PDF alone is
covered.

## 5. Proposed text (`PROPOSAL`; not applied)

### 5.1 `NOTICE` (full proposed replacement)

```text
Rubiknetic
Copyright 2026 The Rubiknetic authors

Licensed under the Apache License, Version 2.0 (see LICENSE).

This repository includes third-party material that keeps its own licence:

- experiments/D9_openai_baseline/robogym/ (rubik_perpendicular.xml, roundcube.msh): copied unchanged from OpenAI's
  robogym repository (https://github.com/openai/robogym), MIT License, Copyright (c) 2020 OpenAI. The licence text is
  in experiments/D9_openai_baseline/robogym/LICENSE; provenance in SOURCE.md in the same folder.

- docs/media/*.gif, experiments/D27_colour_reader/png/*.png, docs/paper/figs/fig_scene*.png and the figures of
  docs/paper/main.pdf that show the robot: renders of the UFACTORY xArm7 and Gripper G2 models from MuJoCo Menagerie
  (ufactory_xarm7, https://github.com/google-deepmind/mujoco_menagerie) and UFACTORY xarm_ros2
  (https://github.com/xArm-Developer/xarm_ros2), BSD-3-Clause, Copyright (c) 2018, UFACTORY Inc. The licence text,
  including its conditions and disclaimer, is in LICENSES/UFACTORY-BSD-3-Clause.txt. The model files themselves are
  not in this repository; see docs/THIRD_PARTY_LICENSES.md.

- Some cube dimensions used in the simulation (for example src/rubiknetic/cube_physics/magnets.py, REAL_RADIUS) were
  measured from the GrabCAD model "Rotatable Rubik's Cube 3 x 3 x 3"
  (https://grabcad.com/library/rotatable-rubik-s-cube-3-x-3-x-3-1)[, by <creator, to be read from the model page>].
  The model itself is not part of this repository and is not covered by this licence.

Other third-party CAD used during development (UFACTORY Gripper G2 STEP files) is not part of this repository.
Dependencies installed from pyproject.toml / uv.lock (MuJoCo, NumPy, SciPy and others) are under their own licences;
see docs/THIRD_PARTY_LICENSES.md.

"Rubik's Cube" is a trademark of its owner and is used descriptively. This project is not affiliated with or
endorsed by the owners of the Rubik's Cube brand, UFACTORY or Google DeepMind.
```

The new file `LICENSES/UFACTORY-BSD-3-Clause.txt` would be a byte copy of S2 (SHA-256 `4fe65932…`, 1,522 bytes).
`INFERENCE`: S2 and S5 differ in size (1,522 vs 1,538 bytes) but carry the same copyright line; one copy of S2 plus a
sentence naming both sources is enough, or both can be copied if the user prefers byte-exact coverage for each source.

### 5.2 `README.md` (replace the "License" paragraph at line 193)

```text
Licensed under the [Apache License, Version 2.0](LICENSE). Third-party material keeps its own licence and
attribution; see [NOTICE](NOTICE). The repository vendors two MIT-licensed OpenAI robogym cube files
(`experiments/D9_openai_baseline/robogym/`) and includes renders of the BSD-3-Clause UFACTORY xArm7 model
([licence](LICENSES/UFACTORY-BSD-3-Clause.txt)). The robot model files, the gripper STEP files and the GrabCAD cube CAD
used during development are not included; `docs/REPRODUCE.md` explains how to fetch the robot files from their
sources. Python dependencies are installed from `uv.lock` under their own licences
([docs/THIRD_PARTY_LICENSES.md](docs/THIRD_PARTY_LICENSES.md)).
```

`ASSUMPTION`: `docs/REPRODUCE.md` remains the fetch guide; if the G7 reproduction guide on this branch replaces it,
the link changes.

### 5.3 Paper (`docs/paper/main.tex`, for the user's edit at G7)

- Line 113, after the Menagerie citation: "The xArm7 and gripper models are BSD-3-Clause, Copyright (c) 2018
  UFACTORY Inc.; the rendered figures are derived from them."
- Line 410 TODO: repository URL, tag, "Code and records: Apache-2.0; third-party material: see NOTICE."
- Acknowledgements or footnote: the GrabCAD model credit (L2) and the trademark sentence (L4).
- L3 decision (keep Nimbus with a confirmed font exception, or switch to TeX Gyre Termes / newtx).

## 6. What the user must do (cannot be done by an automated fetch)

1. Read the GrabCAD model page (S7) in a logged-in browser: creator's name and any licence shown; fill the bracket
   in §5.1.
2. Decide L1 (add `LICENSES/UFACTORY-BSD-3-Clause.txt`), L3 (fonts), L4 and L7 wording.
3. Approve the `NOTICE` and `README.md` text, and the `THIRD_PARTY_LICENSES.md` refresh (L8), at G7.
