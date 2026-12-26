# Third-party notices (DRAFT for a release)

> **Status: DRAFT, 2026-12-22, branch `g7-repro-guide`. Not legal advice and not a release sign-off.** Assembled from
> the licence files on disk, read on 2026-12-22. Each text below was inserted by concatenating the file named above
> it, so it is byte-for-byte that file; the SHA-256 and size given were computed on the same day. Upstream pages were
> not re-fetched. The package inventory (dependencies, tool venvs) is [`../THIRD_PARTY_LICENSES.md`](../THIRD_PARTY_LICENSES.md);
> this file covers only material that a release would actually carry: the repository archive and, if the user approves
> it (P-213 (2)), the separate PR2 artifact bundle ([`ARTIFACT_BUNDLE_README.md`](ARTIFACT_BUNDLE_README.md)).
>
> Path notation: `third_party_cad/...` paths are git-ignored; they were read in the main working tree
> (`C:\dev\Rubiknetic\third_party_cad\...`) and appear at the same repository-relative path inside the bundle.
> Other paths are tracked in git.

## Summary

| # | Material | Where a release carries it | Licence (as found on disk) | Licence file (path; bytes; SHA-256) |
|---|---|---|---|---|
| 1 | UFACTORY xArm7 model files from MuJoCo Menagerie `ufactory_xarm7` (9 arm meshes), and the derived robot MJCF + calibration | bundle only | BSD-3-Clause, Copyright (c) 2018, UFACTORY Inc. | `third_party_cad/robot/src/menagerie/ufactory_xarm7/LICENSE`; 1,522; `4fe659325706d0fc41592c8743d085a0bdf778056249f2a108943d22be916fb2`. Copy: `third_party_cad/robot/generated/LICENSE` (same bytes) |
| 2 | UFACTORY xarm_ros2 `xarm_description` meshes (16 xArm7 1305 meshes; G2 gripper `.dae` converted into 7 `.stl`) | bundle only | BSD-3-Clause, Copyright (c) 2018, UFACTORY Inc. | `third_party_cad/robot/src/xarm_ros2/LICENSE`; 1,538; `685e81e0cd30124e24e834ea2bf39bfead4efc9907d021bc9d1ae0f2dcea1431`. Copy: `third_party_cad/robot/g2_meshes/LICENSE` (same bytes) |
| 3 | Renders of the UFACTORY models (`docs/media/*.gif`, `experiments/D27_colour_reader/png/*.png`, `docs/media/fingertips_*.png`) | repository archive | BSD-3-Clause notice of 1 and 2 (credited in `NOTICE`) | as 1 and 2 |
| 4 | OpenAI robogym cube files (`experiments/D9_openai_baseline/robogym/rubik_perpendicular.xml`, `roundcube.msh`), unchanged | repository archive | MIT, Copyright (c) 2020 OpenAI | `experiments/D9_openai_baseline/robogym/LICENSE`; 1,063; `271d45b4b4594ff76b6209c12e7f8d183e8d51ea9ea67e63b97238d62f37335b` |
| 5 | Rubiknetic itself, including the project-generated magnet table in the bundle | repository archive; bundle (`REPOSITORY_LICENSE`, `REPOSITORY_NOTICE`) | Apache-2.0, "Copyright 2026 The Rubiknetic authors" | `LICENSE`; 11,358; `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30`. `NOTICE` on `main` (`12eb1ab`, unchanged at `da5b4ab`): 1,218; `d8444155e16f6391febeaf9d242ac89f0a79511b39545e154f03b63195378782` |

Not carried by any release (§6): the UFACTORY G2 STEP files and their derivatives, the GrabCAD cube and its
derivatives, and any dependency or tool venv.

## 1. MuJoCo Menagerie `ufactory_xarm7` (UFACTORY Inc.)

- Source (`FACT`, `third_party_cad/robot/SOURCES.md`, access 2026-11-13): https://github.com/google-deepmind/mujoco_menagerie,
  directory `ufactory_xarm7/`, repository HEAD `370c43965323c0944b433b202aac5058b5f907a9`.
- The licence name is stated in `third_party_cad/robot/src/menagerie/ufactory_xarm7/README.md` lines 31-33: `This
  model is released under a [BSD-3-Clause License](LICENSE).` (the link in this quotation means the licence file beside that README; its text is below). The Menagerie repository-root file
  `third_party_cad/robot/src/menagerie/LICENSE` repeats the text under the heading "License for contents in the
  directory 'ufactory_xarm7/'" (line 7600); that root file is a per-directory collection and is not shipped.
- Files covered in the bundle: `third_party_cad/robot/src/menagerie/ufactory_xarm7/assets/*.stl` (9, unchanged) and,
  as a derived (modified) work together with §2, `third_party_cad/robot/generated/xarm7_g2_1305+.xml` and
  `xarm7_g2_1305+_gripper_calibration.json` (built by `experiments/P2_robot_model/build_model.py`; the MJCF header names
  both sources and this licence).

Text of `third_party_cad/robot/src/menagerie/ufactory_xarm7/LICENSE` (identical to `third_party_cad/robot/generated/LICENSE`):

```text
Copyright (c) 2018, UFACTORY Inc.

All rights reserved.

Redistribution and use in source and binary forms, with or without modification,
are permitted provided that the following conditions are met:

    * Redistributions of source code must retain the above copyright notice,
      this list of conditions and the following disclaimer.
    * Redistributions in binary form must reproduce the above copyright notice,
      this list of conditions and the following disclaimer in the documentation
      and/or other materials provided with the distribution.
    * Neither the name of the copyright holder nor the names of its contributors
      may be used to endorse or promote products derived from this software
      without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS
"AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT
LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR
A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR
CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL,
EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO,
PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR
PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF
LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING
NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS
SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
```

## 2. UFACTORY `xarm_ros2` (UFACTORY Inc.)

- Source (`FACT`, `SOURCES.md`): https://github.com/xArm-Developer/xarm_ros2, branch `humble`, HEAD
  `ac736c92b02de7ca7e0be6f737d77d46707464d8`.
- `FACT`: `third_party_cad/robot/src/xarm_ros2/xarm_description/package.xml` line 8 reads
  `<license>TODO: License declaration</license>`, so the repository-root `LICENSE` below is the only licence statement
  that covers `xarm_description/` (`INFERENCE` that it applies; the upstream root file was not re-fetched).
- Files covered in the bundle: `third_party_cad/robot/src/xarm_ros2/xarm_description/meshes/xarm7_1305/{visual,collision}/*`
  (16, unchanged) and, as a derived (modified) work, `third_party_cad/robot/g2_meshes/*_g2.stl` (7, converted from
  `xarm_description/meshes/gripper/xarm/*_g2.dae` by `experiments/P2_robot_model/convert_g2_meshes.py`), and the MJCF of
  §1.
- Same words as §1; this file differs only by trailing whitespace (line 16 holds six spaces, lines 17-26 end in one
  space; 16 bytes more).

Text of `third_party_cad/robot/src/xarm_ros2/LICENSE` (identical to `third_party_cad/robot/g2_meshes/LICENSE`):

```text
Copyright (c) 2018, UFACTORY Inc.

All rights reserved.

Redistribution and use in source and binary forms, with or without modification,
are permitted provided that the following conditions are met:

    * Redistributions of source code must retain the above copyright notice,
      this list of conditions and the following disclaimer.
    * Redistributions in binary form must reproduce the above copyright notice,
      this list of conditions and the following disclaimer in the documentation
      and/or other materials provided with the distribution.
    * Neither the name of the copyright holder nor the names of its contributors
      may be used to endorse or promote products derived from this software
      without specific prior written permission.
      
THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS 
"AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT 
LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR 
A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR 
CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, 
EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, 
PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR 
PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF 
LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING 
NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS 
SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
```

## 3. Renders of the UFACTORY models (repository archive)

`FACT` (`NOTICE` on `main`, line 12): `docs/media/*.gif`, `experiments/D27_colour_reader/png/*.png` and
`docs/media/fingertips_*.png` are renders of the UFACTORY xArm7 and gripper models from §1 and §2; `NOTICE` credits
UFACTORY's BSD-3-Clause notice for them, and the model files themselves are not in the repository. `INFERENCE`: a
repository archive that carries these images should carry this file or `NOTICE`, which reproduces the copyright line;
condition 2 of the licence asks for the notice "in the documentation and/or other materials". Note: the `NOTICE` on
branch `g7-repro-guide` (base `27c55d5`) still names `docs/paper/figs/fig_scene*.png`; `main` has the current wording
(quoted in §5), and the release is cut from `main`.

## 4. OpenAI robogym (MIT)

- Source (`FACT`, `../THIRD_PARTY_LICENSES.md` §3.4 and `experiments/D9_openai_baseline/robogym/SOURCE.md`):
  https://github.com/openai/robogym at `9ff1111fd557b1a01911d7d8c9d59a453071c96e`, files copied unchanged, tracked.

Text of `experiments/D9_openai_baseline/robogym/LICENSE`:

```text
MIT License

Copyright (c) 2020 OpenAI

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## 5. Rubiknetic (Apache-2.0)

- `LICENSE` is the Apache License, Version 2.0 text (11,358 bytes, SHA-256 `cfc7749b…`); it is not reproduced here.
- The project-generated magnet table in the bundle
  (`experiments/D8_alignment/results/tables/tilt_4x2_1.19T_s1_r8_h1.5_q16x48.npz`) is project work under this licence;
  the bundle carries `LICENSE` and `NOTICE` as `REPOSITORY_LICENSE` and `REPOSITORY_NOTICE`.
- The Apache-2.0 licence does not cover the material of §1, §2 and §4, which keeps its own licence.

Text of `NOTICE` on `main` (`git show main:NOTICE` at `12eb1ab`; unchanged at `da5b4ab`):

```text
Rubiknetic
Copyright 2026 The Rubiknetic authors

Licensed under the Apache License, Version 2.0 (see LICENSE).

This repository includes third-party material that keeps its own licence:

- experiments/D9_openai_baseline/robogym/ (rubik_perpendicular.xml, roundcube.msh): copied unchanged from OpenAI's
  robogym repository (https://github.com/openai/robogym), MIT License, Copyright (c) 2020 OpenAI. The licence text is
  in experiments/D9_openai_baseline/robogym/LICENSE; provenance in SOURCE.md in the same folder.

- docs/media/*.gif, experiments/D27_colour_reader/png/*.png and docs/media/fingertips_*.png: renders of the UFACTORY xArm7 and gripper models
  from MuJoCo Menagerie (ufactory_xarm7, https://github.com/google-deepmind/mujoco_menagerie) and UFACTORY xarm_ros2
  (https://github.com/xArm-Developer/xarm_ros2), BSD-3-Clause, Copyright (c) 2018, UFACTORY Inc. The model files
  themselves are not in this repository; see docs/THIRD_PARTY_LICENSES.md.

Third-party CAD used during development (for example from GrabCAD) is not part of this repository and is not covered
by this licence. Dependencies installed from pyproject.toml / uv.lock (MuJoCo, NumPy, SciPy and others) are under their
own licences.
```

## 6. Not distributed

| Material | Why | Status |
|---|---|---|
| UFACTORY Gripper G2 STEP zips (`third_party_cad/robot/src/ufactory_g2_step/`) and everything derived from their geometry (`third_party_cad/robot/g2_step_derived/`) | no licence text in the download; page footer "All Rights Reserved" (`../THIRD_PARTY_LICENSES.md` §3.2) | must not be shipped; refused by `tools/build_artifact_bundle.py` (DENY) |
| GrabCAD "Rotatable Rubik's Cube 3 x 3 x 3" (`*.snapshot.*.zip`, `third_party_cad/Assembled_Rubiks_Cube.glb`, `third_party_cad/m3_hulls_*.json`) | licence and creator `UNVERIFIED` (page returns HTTP 403 to automated access; `../THIRD_PARTY_LICENSES.md` §3.3); the creator's name for acknowledgments is still open (P-213 (3)) | never shipped; DENY in the tool |
| Python dependencies (`uv.lock`) and the tool venvs (cadtools, drake incl. proprietary Mosek) | not vendored; installed by the user under their own licences (`NOTICE`, last paragraph) | inventory in `../THIRD_PARTY_LICENSES.md` §1-2 |

Two numbers in the bundled MJCF come from UFACTORY documents (85 mm open gap from the G2 user manual; +3 mm distal-pad
extension measured on the STEP file). They are values, not STEP geometry (`../THIRD_PARTY_LICENSES.md` §3.2);
whether shipping the +3 mm value is acceptable is an open user decision (P-213; `G7_RELEASE_CHECKLIST.md` U-R5).

## 7. How this file was checked

- Each fenced text was compared with `cmp` against its source file after assembly (all byte-identical, 2026-12-22).
- SHA-256 and sizes: `sha256sum` and `wc -c` on the files named, 2026-12-22.
- Not checked: the upstream pages (proposal §6 lists the URLs), UFACTORY's Legal Notice page, the GrabCAD page.
