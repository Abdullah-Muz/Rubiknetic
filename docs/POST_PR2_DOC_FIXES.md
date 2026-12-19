# Post-PR2 documentation fixes (PROPOSAL, 2026-12-19)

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

The licence-gap sections (L1-L9) follow in the next commit.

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
