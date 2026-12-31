# Post-PR2 documentation fixes (PROPOSAL, 2026-12-19)

> **Status note (2026-12-22, docs-status-sync):** PR2 has ended (P-207). The paper draft (`docs/paper/`) has been moved out of this public repository (commit `28386d2`); paths under `docs/paper/` here no longer resolve on `main`. L5 (a diff against `docs/paper/main.tex` on `paper-draft3`) and the `docs/paper/` paths in the L1/L8 texts concern the private copy only. Kept as written.

**Status: `PROPOSAL`. Nothing here is applied.** Exact diffs for documentation on `main` that must not be touched while
the G4 round-2 pilot (PR2) runs from the main tree: the hinge correction found by the G7 technical-report claim audit
(`docs/G7_TECH_REPORT_DRAFT.md` §10, G1 row) and the licence gaps L1, L2, L4, L5, L7, L8 of `docs/G7_LICENCE_AUDIT.md`,
plus the L3 font research and the L6 / L9 decision items. Written on branch `g7-repro-guide`. Labels as `CLAUDE.md`:
`FACT`, `INFERENCE`, `ASSUMPTION`, `PROPOSAL`. **U** = user. None of these edits touches a G1-G4 frozen path
(`README.md`, `NOTICE`, `docs/`, `.github/`, new `LICENSES/`); `pyproject.toml` (L6) is frozen and is only a decision
item. The CI comment (L7) and the paper (L5) need U's approval as `G7_LICENCE_AUDIT.md` §3 says.

**How to apply (after PR2 ends and its records are committed).** Each diff below is preceded by
`<!-- patch: NAME base: REF -->`. Extract one exactly (the convention of `docs/G4_FREEZE_EDITS_PROPOSAL.md`):

```bash
awk -v n="L1_notice_readme_bsd3_text.patch" '$0 ~ "^<!-- patch: " n " " {f=1; next}
  f && /^````diff$/ {g=1; next}  g && /^````$/ {exit}  g' docs/POST_PR2_DOC_FIXES.md > /tmp/L1.patch
git apply --check /tmp/L1.patch && git apply /tmp/L1.patch
```

Order on `main`: H1, H2, L1, L2, L4, L7, L8 (L2 and L4 edit `NOTICE` next to L1's lines and are written on top of L1
and L1+L2; the others apply to `main` alone in any order). L5 is a diff against the local-only `paper-draft3` and is
text for U's edit there.

## 0. Validation record (`FACT`, 2026-12-19)

Throwaway sparse clone of the repository in the session scratchpad (`git clone --shared`, `core.autocrlf=false`;
only the touched files checked out), since deleted; no file in the main tree was read through its working copy or
changed (all reads with `git show` / `git grep` on refs).

| Patch | Base | `git apply --check` | Files |
|---|---|---|---|
| H1_writeup_centre_hinges | `main` `3a52572` | clean (exit 0) | `docs/writeup/G1_G2_DRAFT.md` |
| H2_readme_centre_hinges | `main` `3a52572` | clean (exit 0) | `README.md` |
| L1_notice_readme_bsd3_text | `main` `3a52572` | clean (exit 0) | `NOTICE`, `README.md`, new `LICENSES/UFACTORY-BSD-3-Clause.txt` |
| L2_notice_grabcad_credit | `main` + L1 | clean (exit 0) | `NOTICE` |
| L4_notice_trademark | `main` + L1 + L2 | clean (exit 0) | `NOTICE` |
| L7_ci_comment | `main` `3a52572` | clean (exit 0) | `.github/workflows/ci.yml` (comment only) |
| L8_third_party_licenses_refresh | `main` `3a52572` | clean (exit 0) | `docs/THIRD_PARTY_LICENSES.md` |
| all seven in the order above | `main` `3a52572` | each clean, all applied; 6 files, +46 / -16 lines | |
| L5_paper_licence_statement | `paper-draft3` `5ec86a5` | clean (exit 0) | `docs/paper/main.tex` (text for U) |

`LICENSES/UFACTORY-BSD-3-Clause.txt` in L1 is a byte copy of
https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/370c43965323c0944b433b202aac5058b5f907a9/ufactory_xarm7/LICENSE
fetched 2026-12-19 (HTTP 200, 1,522 bytes, SHA-256 `4fe659325706d0fc41592c8743d085a0bdf778056249f2a108943d22be916fb2`,
equal to the audit's S2). The xarm_ros2 licence at `ac736c92…` (S5, SHA-256 `685e81e0…`) was fetched too: the same
text, differing only in whitespace, which the NOTICE sentence says.

---

## 1. Hinge correction: centre cubies are on hinges

**What the code does (`FACT`, `src/rubiknetic/cube_physics/m1_model.py` on `main`, unchanged since `ce95b2b`):**
- `build_m1_xml` loops over the 26 home positions (`cube_logic/geometric.py:18-24`, the origin excluded). A cubie with
  one non-zero coordinate (a face centre, 6) gets `type="hinge"` with `axis` = its home direction, i.e. its face normal
  (`:188-189`); every other cubie (8 corners, 12 edges) gets `type="ball"` (`:193`). All 26 bodies have their frame at
  the cube centre and are children of the body `core` (`:262`).
- A radial `slide` joint is added to corners and edges only when `radial_preload > 0` (`:195-201`); M4-M7 set it to 0
  (`experiments/E5_scored_m5/run.py:97`, `experiments/D17_real_holder_m7/hold.py:93`), so the M7 cube has no slide.
- The core has no joint in the G1 test rig (fixed to the world, docstring `:14-15`) and gets a `freejoint`
  `core_free` in the arm scenes (`experiments/D18_two_arm_m7/two_arm.py:290-294`, `D17_real_holder_m7/hold.py:133`).
- No cubie joint is actuated. The G1 rig's turners are separate hinged bodies with pads that act through contact
  (`:211-239`); the arm scenes build the cube with `rig=False` (`hold.py:93`).
- The module docstring (`:5-10`) and `docs/paper/main.tex:121-122` (main; `:124-125` on `paper-draft3`) state this
  correctly; `docs/paper/NUMBER_CHECK.md` row 13 checks it (`nq - nv = 21` = 20 ball joints + 1 free joint).

**Fixed on this branch:** `docs/G7_TECH_REPORT_DRAFT.md` §2.1 (the statement and the code citation) and its §10 G1
row.

**H1 (`docs/writeup/G1_G2_DRAFT.md:124`, the statement the tech report had copied):**

<!-- patch: H1_writeup_centre_hinges.patch base: main 3a52572 -->
````diff
diff --git a/docs/writeup/G1_G2_DRAFT.md b/docs/writeup/G1_G2_DRAFT.md
index b74b7e2..b813136 100644
--- a/docs/writeup/G1_G2_DRAFT.md
+++ b/docs/writeup/G1_G2_DRAFT.md
@@ -121,7 +121,9 @@ re-cited. A systematic literature search has not been done
 ### 3.1 The cube mechanism M7 and its abstraction (G1)
 From `G1_REPORT_M7.md` §1–§2 and `experiments/PHASE_1_M7_PREREGISTRATION.md` §1:
 - **Contact cube (B1).**
-  - 26 convex rigid cubies at 19 mm pitch, each on a ball joint at the cube centre at fixed radius.
+  - 26 convex rigid cubies at 19 mm pitch, each retained at fixed radius about the cube centre: the 20 corner and
+    edge cubies each on a ball joint at the centre, the 6 centre cubies each on a hinge about its face normal; no
+    joint is actuated (`src/rubiknetic/cube_physics/m1_model.py:186-194`).
   - Piece gap 0.05 mm.
   - Layers rotate only through contact forces between cubies and with whatever touches them.
   - No constraint is switched at runtime, no weld is used, and nothing writes cubie state. An edit audit on every trial
````

**H2 (`README.md:41`, the public summary table):**

<!-- patch: H2_readme_centre_hinges.patch base: main 3a52572 -->
````diff
diff --git a/README.md b/README.md
index b0936cf..a458928 100644
--- a/README.md
+++ b/README.md
@@ -38,7 +38,7 @@ The final system aims to infer cube state from **simulated cameras**, execute it
 | Physics engine | MuJoCo 4 / MJCF, CPU-first headless operation (WSL2 Ubuntu) |
 | Arms | 2 × UFACTORY xArm7, revision 1305+ (MuJoCo Menagerie model + UFACTORY xarm_ros2 limits and meshes) |
 | End effectors | UFACTORY Gripper G2 with passive custom fingertips: a 30 × 30 mm flat stabiliser pad and a 25 × 14 mm flat turner pad (C1); a shouldered turner (C2) is the contingency |
-| Cube | **M7**: 26 cubies on fixed-radius ball joints with 48 modelled N35 magnets, 2.5 mm rounded piece edges, 0.05 mm clearance; layers turn only through contact forces (no switched constraints, no hidden actuator) |
+| Cube | **M7**: 26 cubies retained at fixed radius about the cube centre (corners and edges on ball joints, centres on unactuated hinges) with 48 modelled N35 magnets, 2.5 mm rounded piece edges, 0.05 mm clearance; layers turn only through contact forces (no switched constraints, no hidden actuator) |
 | Low-level control | Cartesian target tracking with impedance/force-aware safeguards |
 | Learning | Hierarchical task execution + bounded residual RL (SAC candidate; PPO comparison) |
 | Coordination | One classical stabilizer and one classical turning arm (residual RL was piloted in Phase 3 and not adopted; see Current status); handoffs in development; role switching planned |
````

**Every other place found** (`git -C /c/dev/Rubiknetic grep -n -i -E 'ball[ -]joint|every cubie|each cubie|all cubies|all 26|hinge'`
over `*.md`, `*.tex`, `*.txt` on `main` `3a52572`, and the same over `docs/paper` on `paper-draft3` `5ec86a5`, the only
folder where that branch differs from `main`; read 2026-12-19). Status: **fix** = diff above; **record** = dated
record, left as written, correction proposed as a note for U; **imprecise** = says "cubies/pieces on ball joints"
while discussing corners/edges or the B1 abstraction in general, not wrong about what it discusses, left;
**correct**; **other model** = about another project's cube.

| Place | What it says | Status |
|---|---|---|
| `docs/writeup/G1_G2_DRAFT.md:124` | "26 convex rigid cubies … each on a ball joint at the cube centre" | **wrong**; fix H1 |
| `README.md:41` | "26 cubies on fixed-radius ball joints" | **wrong**; fix H2 |
| `docs/G7_TECH_REPORT_DRAFT.md:39` (this branch) | "26 convex rigid cubies … on ball joints" | **wrong**; fixed in this commit |
| `experiments/E7_scored_m7/G1_REPORT_M7.md:16`, `:52` | "26 cubies on fixed-radius ball joints about a fixed core"; "Each cubie is a convex rigid body on a ball joint" | **wrong**; signed G1 report: **record**. `PROPOSAL`: a dated erratum line under §2 ("the six centre cubies are on hinges about their face normals, `m1_model.py:188-189`; no result changes") with a DECISION_LOG row, at U's decision |
| `docs/writeup/G1_G2_FACTCHECK_2026-11-28.md:60` | row D32 marks "ball joint at centre" CORRECT | **wrong** check; dated fact-check: **record**; superseded by `docs/paper/NUMBER_CHECK.md` row 13 |
| `docs/research/PAPER_NOVELTY_SEARCH_2026-12-18.md:79-82`, `:220` | "No hinge joint defines any layer axis … all 26 cubies, centres included, are on ball joints" (conditional: "If the code confirms this") | **wrong**; the code does not confirm it (tech report §10 already says so): **record**. `PROPOSAL`: one dated note under §1.3 withdrawing that distinction |
| `docs/research/MECHANICAL_FEASIBILITY_ASSESSMENT.md:119` | "ball joints anchoring every cubie at the center" | **imprecise** (Phase 0, before implementation; the M1 design in `CUBE_MECHANICS_LITERATURE_REVIEW.md:83` has hinged centres) |
| `docs/research/G2_STEP2_GRIPPER_FINGERTIP_PROPOSAL.md:85` | "cubies on their ball joints" | **imprecise** |
| `experiments/D1_corner_twist_diagnostic/README.md:43` | "Each cubie sits on its own 3-degree-of-freedom ball joint" (corner twist context) | **imprecise** |
| `experiments/ER1_rest_slip_review/REVIEW.md:93` | "Each B1 piece is a free ball joint" | **imprecise** |
| `experiments/ER9_anchored_core_layouts/proposals/REVIEW_F_G_ER10_2026-11-21.md:215` | "B1 pieces only rotate about the centre (ball joints …)" | **imprecise** |
| `experiments/ER9_anchored_core_layouts/side_checks/u8_cross_type/README.md:58` | "each piece body frame sits at the cube centre (ball joint at the origin)" | **imprecise** (the pose statement holds for centres too) |
| `experiments/D9_openai_baseline/PROTOCOL.md:54` | "M1 has ball joints + 1 N preload" | **imprecise** (retention of corners/edges compared with OpenAI's) |
| `experiments/D26_handoff_pilot/README.md:265` | "the cubies follow on their ball joints" | **imprecise** |
| `docs/DECISION_LOG.md` P-76, P-77 | "the ball-joint abstraction", "B1 ball-joint pieces' angular play" (turning-layer corners) | **imprecise**; decision log, not edited |
| `docs/paper/main.tex:3`, `:121-122` (main); `:5`, `:124-125` (paper-draft3) | corners/edges ball, centres hinge | **correct** |
| `docs/paper/NUMBER_CHECK.md:66` (both); `docs/paper/REVIEW_DRAFT3.md:22` (paper-draft3) | ball 20 / hinge 6; "centres are on hinges as in OpenAI's model" | **correct** |
| `docs/research/CUBE_MECHANICS_LITERATURE_REVIEW.md:83`; `G3_CORE_ROTATION_PREVENTION_RESEARCH_2026-11-30.md:25`; `CUBE_MECHANISM_FINDINGS.md:53`; `experiments/E1-0_calibration/README.md:22`; `D13_rest_slip_mechanism/PROTOCOL.md:45`; `ER9…/proposals/D13_SLIP_DIAGNOSTIC_DRAFT.md:71`; `D32_carry_slip/README.md:110`; `D17_real_holder_m7/README.md:34`; `D8_alignment/D8_1b_DESIGN_PROPOSAL.md:28` | hinged centres, or only edges/corners on ball joints | **correct** |
| `docs/research/G4_BIMANUAL_REGRASP_LITERATURE_2026-11-28.md:504`, `:506`; `G3_CORE_ROTATION_PREVENTION_RESEARCH_2026-11-30.md:91`; `M7_NOVELTY_LITERATURE_SEARCH_2026-11-26.md:26`; `PAPER_NOVELTY_SEARCH_2026-12-18.md:38`, `:54`, `:131`; `docs/G7_TECH_REPORT_DRAFT.md:321` | Li et al., Zakka `mujoco_cube`, manip-rubiks, MuJoCo cube | **other model** |

Hits on "every cubie" / "each cubie" about misalignment limits or per-cubie signals (for example
`PREREG_REV3_CANDIDATE.md:914`, `G3_CREDIT_ASSIGNMENT_REWARD_RESEARCH_2026-11-29.md:32`) are not joint statements and
are not listed.

---

## 2. L1: BSD-3-Clause conditions and disclaimer for the robot renders

`G7_LICENCE_AUDIT.md` §3 L1: the renders (`docs/media/*.gif`, D27 PNGs, `docs/paper/figs/fig_scene*.png`,
`docs/paper/main.pdf`) are binary redistributions of material derived from the BSD-3-Clause UFACTORY models, and
condition 2 asks that the notice, the conditions and the disclaimer be reproduced "in the documentation and/or other
materials". The patch adds the licence text as `LICENSES/UFACTORY-BSD-3-Clause.txt` (byte copy, section 0), names
`main.pdf` in `NOTICE`, and replaces the README licence paragraph with the audit's §5.2 text (linking the new file).
The paper's figure credit is in L5.

<!-- patch: L1_notice_readme_bsd3_text.patch base: main 3a52572 -->
````diff
diff --git a/LICENSES/UFACTORY-BSD-3-Clause.txt b/LICENSES/UFACTORY-BSD-3-Clause.txt
new file mode 100644
index 0000000..2ac5228
--- /dev/null
+++ b/LICENSES/UFACTORY-BSD-3-Clause.txt
@@ -0,0 +1,27 @@
+Copyright (c) 2018, UFACTORY Inc.
+
+All rights reserved.
+
+Redistribution and use in source and binary forms, with or without modification,
+are permitted provided that the following conditions are met:
+
+    * Redistributions of source code must retain the above copyright notice,
+      this list of conditions and the following disclaimer.
+    * Redistributions in binary form must reproduce the above copyright notice,
+      this list of conditions and the following disclaimer in the documentation
+      and/or other materials provided with the distribution.
+    * Neither the name of the copyright holder nor the names of its contributors
+      may be used to endorse or promote products derived from this software
+      without specific prior written permission.
+
+THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS
+"AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT
+LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR
+A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR
+CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL,
+EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO,
+PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR
+PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF
+LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING
+NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS
+SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
diff --git a/NOTICE b/NOTICE
index 9f71b47..c6cd965 100644
--- a/NOTICE
+++ b/NOTICE
@@ -9,10 +9,14 @@ This repository includes third-party material that keeps its own licence:
   robogym repository (https://github.com/openai/robogym), MIT License, Copyright (c) 2020 OpenAI. The licence text is
   in experiments/D9_openai_baseline/robogym/LICENSE; provenance in SOURCE.md in the same folder.
 
-- docs/media/*.gif, experiments/D27_colour_reader/png/*.png and docs/paper/figs/fig_scene*.png: renders of the UFACTORY xArm7 and gripper models
-  from MuJoCo Menagerie (ufactory_xarm7, https://github.com/google-deepmind/mujoco_menagerie) and UFACTORY xarm_ros2
-  (https://github.com/xArm-Developer/xarm_ros2), BSD-3-Clause, Copyright (c) 2018, UFACTORY Inc. The model files
-  themselves are not in this repository; see docs/THIRD_PARTY_LICENSES.md.
+- docs/media/*.gif, experiments/D27_colour_reader/png/*.png, docs/paper/figs/fig_scene*.png and the figures of
+  docs/paper/main.pdf that show the robot: renders of the UFACTORY xArm7 and Gripper G2 models from MuJoCo Menagerie
+  (ufactory_xarm7, https://github.com/google-deepmind/mujoco_menagerie) and UFACTORY xarm_ros2
+  (https://github.com/xArm-Developer/xarm_ros2), BSD-3-Clause, Copyright (c) 2018, UFACTORY Inc. The licence text,
+  including its conditions and disclaimer, is in LICENSES/UFACTORY-BSD-3-Clause.txt (a byte copy of
+  ufactory_xarm7/LICENSE in MuJoCo Menagerie at commit 370c43965323c0944b433b202aac5058b5f907a9; the xarm_ros2
+  LICENSE at commit ac736c92b02de7ca7e0be6f737d77d46707464d8 has the same text, differing only in whitespace).
+  The model files themselves are not in this repository; see docs/THIRD_PARTY_LICENSES.md.
 
 Third-party CAD used during development (for example from GrabCAD) is not part of this repository and is not covered
 by this licence. Dependencies installed from pyproject.toml / uv.lock (MuJoCo, NumPy, SciPy and others) are under their
diff --git a/README.md b/README.md
index b0936cf..ca3347a 100644
--- a/README.md
+++ b/README.md
@@ -190,7 +190,13 @@ would have to fall about 23-fold from that pilot's 5.2 %.
 
 ## License
 
-Licensed under the [Apache License, Version 2.0](LICENSE). Third-party material keeps its own licence and attribution; see [NOTICE](NOTICE) (for example, the OpenAI robogym cube files under `experiments/D9_openai_baseline/robogym/` are MIT-licensed). Third-party CAD used during development is not included in this repository.
+Licensed under the [Apache License, Version 2.0](LICENSE). Third-party material keeps its own licence and
+attribution; see [NOTICE](NOTICE). The repository vendors two MIT-licensed OpenAI robogym cube files
+(`experiments/D9_openai_baseline/robogym/`) and includes renders of the BSD-3-Clause UFACTORY xArm7 and Gripper G2
+models ([licence](LICENSES/UFACTORY-BSD-3-Clause.txt)). The robot model files, the gripper STEP files and the
+GrabCAD cube CAD used during development are not included; [docs/REPRODUCE.md](docs/REPRODUCE.md) explains how to
+fetch the robot files from their sources. Python dependencies are installed from `uv.lock` under their own licences
+([docs/THIRD_PARTY_LICENSES.md](docs/THIRD_PARTY_LICENSES.md)).
 
 ## Credits and naming
 
````

## 3. L2: GrabCAD credit for the measured cube dimensions

GrabCAD's help article (audit S9) asks, for non-commercial public use, to "attribute the model's original creator, and
include a web link to the original model". The model page still returns HTTP 403 to automated access, so the
creator's name and the model's title are `UNVERIFIED`; the patch gives the link only and does not repeat the title
taken from the URL. **U:** read the page in a logged-in browser and add "by <creator>" after the URL (same for the
paper, L5). Applies on top of L1.

<!-- patch: L2_notice_grabcad_credit.patch base: main 3a52572 + L1 -->
````diff
diff --git a/NOTICE b/NOTICE
index c6cd965..9db99ad 100644
--- a/NOTICE
+++ b/NOTICE
@@ -18,6 +18,10 @@ This repository includes third-party material that keeps its own licence:
   LICENSE at commit ac736c92b02de7ca7e0be6f737d77d46707464d8 has the same text, differing only in whitespace).
   The model files themselves are not in this repository; see docs/THIRD_PARTY_LICENSES.md.
 
-Third-party CAD used during development (for example from GrabCAD) is not part of this repository and is not covered
-by this licence. Dependencies installed from pyproject.toml / uv.lock (MuJoCo, NumPy, SciPy and others) are under their
-own licences.
+Some cube dimensions used in the simulation (for example REAL_RADIUS in src/rubiknetic/cube_physics/magnets.py)
+were measured from a GrabCAD community model, https://grabcad.com/library/rotatable-rubik-s-cube-3-x-3-x-3-1. The
+model itself is not part of this repository and is not covered by this licence. Other third-party CAD used during
+development (the UFACTORY Gripper G2 STEP files) is not part of this repository either.
+
+Dependencies installed from pyproject.toml / uv.lock (MuJoCo, NumPy, SciPy and others) are under their own
+licences; see docs/THIRD_PARTY_LICENSES.md.
````

## 4. L4: trademark and no-endorsement line in `NOTICE`

The README already has the line (`README.md:197`); the patch repeats it in `NOTICE` (paper text in L5). Applies on top
of L1 + L2.

<!-- patch: L4_notice_trademark.patch base: main 3a52572 + L1 + L2 -->
````diff
diff --git a/NOTICE b/NOTICE
index 9db99ad..85110b2 100644
--- a/NOTICE
+++ b/NOTICE
@@ -25,3 +25,6 @@ development (the UFACTORY Gripper G2 STEP files) is not part of this repository
 
 Dependencies installed from pyproject.toml / uv.lock (MuJoCo, NumPy, SciPy and others) are under their own
 licences; see docs/THIRD_PARTY_LICENSES.md.
+
+"Rubik's Cube" is a trademark of its owner and is used descriptively. This project is not affiliated with or
+endorsed by the owners of the Rubik's Cube brand, UFACTORY or Google DeepMind.
````

## 5. L5: paper licence statement (text for `paper-draft3`; not committed there)

`paper-draft3` is local-only and not touched here. The diff below, checked with `git apply --check` against
`paper-draft3` `5ec86a5` in the throwaway clone, is the proposed text: the figure credit for the BSD-3 renders (L1) in
"Tools", and in "Reproducibility" the licence statement (L5), the GrabCAD credit (L2) and the trademark sentence (L4),
keeping a TODO for the repository URL, the release tag and the GrabCAD creator. In words:

> The xArm7 and Gripper G2 models are BSD-3-Clause, Copyright (c) 2018 UFACTORY Inc.; the rendered robot figures are
> derived from them. … Code and records are released under the Apache License 2.0; third-party material keeps its own
> licence (repository NOTICE). Some cube dimensions used in the model were measured from a GrabCAD community model
> (URL). "Rubik's Cube" is a trademark of its owner and is used descriptively; this work is not affiliated with or
> endorsed by the owners of the brand, UFACTORY or Google DeepMind.

<!-- patch: L5_paper_licence_statement.patch base: paper-draft3 5ec86a5 -->
````diff
diff --git a/docs/paper/main.tex b/docs/paper/main.tex
index 4c38a1a..5e7d59b 100644
--- a/docs/paper/main.tex
+++ b/docs/paper/main.tex
@@ -113,7 +113,8 @@ child--robot interaction studies in one review~\cite{spitale2023reproducibility}
 papers and code~\cite{liang2023llmfeedback,bai2026mechevalagent}, but their recall on real errors is
 low~\cite{son2025spot}. We apply these practices together to one simulated object and report what they caught.
 
-\textbf{Tools.} We use MuJoCo~\cite{todorov2012mujoco} and the UFACTORY xArm7 model from MuJoCo Menagerie~\cite{menagerie2022github}.
+\textbf{Tools.} We use MuJoCo~\cite{todorov2012mujoco} and the UFACTORY xArm7 model from MuJoCo Menagerie~\cite{menagerie2022github}. The xArm7 and Gripper G2 models are
+BSD-3-Clause, Copyright (c) 2018 UFACTORY Inc.; the rendered robot figures are derived from them.
 Sources were searched on 2026-12-18 across arXiv, publisher pages and code repositories; the search log is kept with the
 project records.
 
@@ -462,7 +463,13 @@ this work, and instances of it performed the protocol reviews described in Sec.~
 Code, pre-registrations, scored records, verdict scripts and the decision log are kept in the project repository
 (MuJoCo 4.0.1, Python 3.12.3, NumPy 2.5.4). Generated inputs (the robot model built from BSD-3-licensed sources, and the
 magnet near-field tables) are rebuilt by scripts; their hashes are recorded in each run manifest.
-% TODO before submission: public repository URL, release tag, and licence statement.
+Code and records are released under the Apache License 2.0; third-party material keeps its own licence (repository
+\path{NOTICE}). Some cube dimensions used in the model were measured from a GrabCAD community model
+(\url{https://grabcad.com/library/rotatable-rubik-s-cube-3-x-3-x-3-1}). ``Rubik's Cube'' is a trademark of its
+owner and is used descriptively; this work is not affiliated with or endorsed by the owners of the brand,
+UFACTORY or Google DeepMind.
+% TODO before submission: public repository URL and release tag; the GrabCAD model's creator (GrabCAD asks for
+% the creator's name; the page needs a logged-in browser).
 
 \bibliographystyle{IEEEtran}
 \bibliography{refs}
````

## 6. L7: CI comment

`.github/workflows/ci.yml:62` says the G2 scene tests need `third_party_cad/` "(GrabCAD terms)". The input they need is
the generated robot model (`tools/freeze_groups.py` PRECONDITIONS: `third_party_cad/robot/generated/xarm7_g2_1305+.xml`),
built from the BSD-3-Clause UFACTORY files; the near-field tables are a separate input named on the line above.
Comment only; no CI behaviour changes. CI files are shared: U's approval needed.

<!-- patch: L7_ci_comment.patch base: main 3a52572 -->
````diff
diff --git a/.github/workflows/ci.yml b/.github/workflows/ci.yml
index e3d1f83..04296ae 100644
--- a/.github/workflows/ci.yml
+++ b/.github/workflows/ci.yml
@@ -59,7 +59,8 @@ jobs:
       #
       # Not run on CI (git-ignored inputs; they run locally before any freeze or scored run):
       # - tests/test_scored_m7.py::test_counts needs the near-field tables (experiments/D8_alignment/results/tables/);
-      # - the four G2 scene tests need third_party_cad/ (GrabCAD terms); they skip themselves when it is absent.
+      # - the four G2 scene tests need the generated robot model in third_party_cad/robot/generated/ (built from the
+      #   BSD-3-Clause UFACTORY robot files, which are not redistributed); they skip themselves when it is absent.
       - name: Run tests (all but G2)
         env:
           UV_PROJECT_ENVIRONMENT: ${{ runner.temp }}/venv
````

## 7. L8: `docs/THIRD_PARTY_LICENSES.md` refresh

The three stale places named by the audit (`colorama` `UNKNOWN`, now "BSD License" from PyPI metadata at 0.4.6; the
render list without the paper figures and `main.pdf`; "NOTICE does not mention UFACTORY or Menagerie today") and the
L3 font finding (section 8). The new §3.1 sentence refers to `LICENSES/UFACTORY-BSD-3-Clause.txt`, so apply after L1.

<!-- patch: L8_third_party_licenses_refresh.patch base: main 3a52572 -->
````diff
diff --git a/docs/THIRD_PARTY_LICENSES.md b/docs/THIRD_PARTY_LICENSES.md
index 6b3b06f..5ddfe7f 100644
--- a/docs/THIRD_PARTY_LICENSES.md
+++ b/docs/THIRD_PARTY_LICENSES.md
@@ -1,6 +1,7 @@
 # Third-party licences: inventory (DRAFT)
 
-**Status:** DRAFT, 2026-12-11. Groundwork for the G7 release check ([`REPRODUCE.md`](REPRODUCE.md) §8 item 8). This is
+**Status:** DRAFT, 2026-12-11; three stale entries and a font note updated 2026-12-19 from
+`docs/G7_LICENCE_AUDIT.md` (gaps L3, L8). Groundwork for the G7 release check ([`REPRODUCE.md`](REPRODUCE.md) §8 item 8). This is
 **not legal advice** and not a release sign-off. Nothing here changes a decision; the checklist at the end is a
 `PROPOSAL` for the user.
 
@@ -42,7 +43,7 @@ stated), `INFERENCE`, `ASSUMPTION`, `PROPOSAL`, `UNKNOWN` (the metadata does not
 | packaging | 26.3 | 26.3 | dev | Apache-2.0 OR BSD-2-Clause | – | – | `LICENSE`, `LICENSE.APACHE`, `LICENSE.BSD` |
 | pluggy | 1.7.0 | 1.7.0 | dev | – | MIT | MIT License | `LICENSE` |
 | pygments | 2.21.0 | 2.21.0 | dev | BSD-2-Clause | – | – | `LICENSE`, `AUTHORS` |
-| colorama | 0.4.6 | **not installed** (lock: Windows only) | dev | **UNKNOWN** | – | – | not installed — unverified |
+| colorama | 0.4.6 | **not installed** (lock: Windows only) | dev | – | – | BSD License (PyPI JSON metadata at 0.4.6, read 2026-12-19; `G7_LICENCE_AUDIT.md` §2.3) | not installed |
 | stable-baselines3 | 2.9.2 | 2.9.2 | rl | – | MIT | – | `LICENSE`, `NOTICE` |
 | gymnasium | 1.4.0 | 1.4.0 | rl | – | MIT License | MIT License | `LICENSE` |
 | torch | 2.15.0 / 2.15.0+cpu (two lock entries, CPU index) | 2.15.0+cpu | rl | Apache-2.0 AND Apache-2.0 WITH LLVM-exception AND BSD-2-Clause AND BSD-3-Clause AND BSL-1.0 AND ISC AND MIT AND Zlib | – | – | `LICENSE` + `third_party/*/LICENSE` |
@@ -128,10 +129,19 @@ Notes:
 - **In the repository (`FACT`):** none of these files is tracked (`.gitignore`: `third_party_cad/`).
   `experiments/P2_robot_model/build_model.py` writes the licence into each generated XML's header (lines 299–301).
 - **Tracked derivatives (`FACT`):** renders that show the robot meshes: `docs/media/g2_two_arm_u_turn.gif`,
-  `docs/media/g2_u_turn_closeup.gif` (whitelisted in `.gitignore`), and `experiments/D27_colour_reader/png/*.png`
-  (9 files). `INFERENCE`: renders of BSD-3-Clause meshes; BSD-3-Clause asks that binary redistributions reproduce the
+  `docs/media/g2_u_turn_closeup.gif` (whitelisted in `.gitignore`), `experiments/D27_colour_reader/png/*.png`
+  (9 files), `docs/paper/figs/fig_scene.png`, `docs/paper/figs/fig_scene_closeup.png`, and `docs/paper/main.pdf`,
+  which embeds the two figures. `INFERENCE`: renders of BSD-3-Clause meshes; BSD-3-Clause asks that binary redistributions reproduce the
   notice "in the documentation and/or other materials", so crediting UFACTORY's notice next to them is the cautious
-  reading. `NOTICE` does not mention UFACTORY or Menagerie today (the README "not affiliated" line names them).
+  reading. `NOTICE` names UFACTORY, Menagerie and xarm_ros2 for these renders and points to the licence text in
+  `LICENSES/UFACTORY-BSD-3-Clause.txt` (G7 licence audit, gap L1).
+- **Fonts in `docs/paper/main.pdf` (`FACT`, 2026-12-19, G7 licence audit gap L3):** besides Computer Modern / AMS
+  and STIX (OFL), the PDF embeds subsets of URW NimbusRomNo9L (Regu, Medi, ReguItal, MediItal) and NimbusMonL-Regu,
+  version 1.05, GPL. Each embedded font program's header carries URW's exception: "As a special exception,
+  permission is granted to include this font program in a Postscript or PDF file that consists of a document that
+  contains text to be displayed or printed using this font, regardless of the conditions or license applying to
+  the document itself." (the same text is in CTAN `fonts/urw/base35/pfb/utmr8a.pfb` and the other four files).
+  The PDF's own licence is therefore not affected by the embedded fonts.
 
 ### 3.2 UFACTORY Gripper G2 STEP files: no licence
 - **Sources (`FACT`, `SOURCES.md`):** `https://www.ufactory.cc/upfiles/download/202606/U65XVZIBKT24.zip` ("3D With
````

## 8. L3: GPL Nimbus font subsets in `docs/paper/main.pdf` (research; `PROPOSAL`)

Question (audit §2.5): `main.pdf` embeds subsets of URW NimbusRomNo9L and NimbusMonL, which CTAN lists as GPL; does an
embedding exception cover them, or must the fonts be replaced?

Sources (all accessed 2026-12-19):

| # | Source | URL | What it establishes (`FACT`) |
|---|---|---|---|
| F1 | CTAN `urw-base35` README | https://mirrors.ctan.org/fonts/urw/base35/README.base35 (redirected to the mirror https://ctan.mirror.rafal.ca/fonts/urw/base35/README.base35) | "for distribution under the GNU General Public License. Each of these fonts is individually covered by the license"; fonts are version 1.05, "the same fonts as supplied with, e.g., GNU Ghostscript 7.06"; the README itself does not mention an exception |
| F2 | The font programs themselves (licensor's statement in each file), CTAN | https://mirrors.ctan.org/fonts/urw/base35/pfb/utmr8a.pfb (NimbusRomNo9L-Regu 1.05, SHA-256 `2ef9d47303d25f3c…`); `utmb8a.pfb`, `utmri8a.pfb`, `utmbi8a.pfb`, `ucrr8a.pfb` (Medi, ReguItal, MediItal, NimbusMonL-Regu) | each header and each `/Notice` say: "See the file COPYING (GNU General Public License) for license conditions. As a special exception, permission is granted to include this font program in a Postscript or PDF file that consists of a document that contains text to be displayed or printed using this font, regardless of the conditions or license applying to the document itself." |
| F3 | The embedded fonts of `docs/paper/main.pdf` (`main` `3a52572`, read with `git show`; stdlib script, Flate-decoded font streams) | – | all five embedded Nimbus programs (NimbusRomNo9L Regu, Medi, ReguItal, MediItal; NimbusMonL-Regu) are version 1.05 and carry the same exception sentence and GPL reference in their cleartext header |
| F4 | Artifex `urw-base35-fonts`, `LICENSE` (the publisher's current repository, commit `3c0ba3b`, 2023-05-03; read with `gh api`) | https://github.com/ArtifexSoftware/urw-base35-fonts/blob/master/LICENSE | the 2017+ release (renamed families such as NimbusRoman) is AGPL-3.0 "with the following exemption", the same sentence as F2; so the exception is the publisher's standing term, not only a 1999 header |
| F5 | GNU GPL FAQ, font exception (audit S18) | https://www.gnu.org/licenses/gpl-faq.html#FontException | the GNU project's model exception with the same purpose (embedding a GPL font does not by itself make the document GPL-covered) |

**Conclusion (`INFERENCE` from F2-F4; not legal advice):** the Nimbus subsets embedded in `main.pdf` are covered by
URW's explicit embedding exception, carried inside every embedded font program; the PDF is a document that contains
text printed with those fonts, which is exactly what the exception permits "regardless of the conditions or license
applying to the document itself". So the embedded fonts impose no GPL terms on the paper PDF, and **no font
substitution is needed**. The audit's "font exception not verified" is closed.

**Fix (`PROPOSAL`):**
1. Record the finding: the L8 diff adds it to `docs/THIRD_PARTY_LICENSES.md` §3.1 (nothing else changes).
2. Keep one release-checklist line for G7: if the paper is rebuilt on another TeX installation, rerun the embedded-font
   check (F3's method); a newer URW release (AGPL with the same exemption, F4) or TeX Gyre Termes (GUST Font License,
   audit S19) would also be fine. Switching to TeX Gyre Termes / `newtxtext` is an option only if U prefers no
   copyleft font in the PDF at all; it may change the layout and needs a rebuild, so it is not proposed.

## 9. Decision items only

- **L6 (`pyproject.toml` declares no licence).** `pyproject.toml` is a G1 frozen path. Options: (a) leave it, since
  `LICENSE` and `NOTICE` carry the licence and the package is not published to PyPI; (b) at the G7 release, add
  `license = "Apache-2.0"` and `license-files = ["LICENSE", "NOTICE", "LICENSES/*"]` with its own DECISION_LOG row
  (a frozen-path change after the freezes; it does not change any code path). `INFERENCE`: (a) until every gate that
  freezes it is signed off, then (b) if G7 ships a wheel or sdist. **U decides.** No diff written.
- **L9 (no distribution-level notice for a container or wheelhouse).** Nothing to change today. If G7 ships an image
  or wheelhouse: include each wheel's licence files (MuJoCo `LICENSES_THIRD_PARTY.md`, the NumPy and torch bundled
  licences, stable-baselines3 `NOTICE`) and never a drake/Mosek venv (audit A13). **U decides** whether G7 ships one.
