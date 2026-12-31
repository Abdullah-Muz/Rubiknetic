# Release readiness check (G7 groundwork), 2026-12-18

> **Status note (2026-12-22, docs-status-sync):** The paper draft (`docs/paper/`) has been moved out of this public repository (commit `28386d2`); paths under `docs/paper/` here no longer resolve on `main`. Kept as written.

**Status:** groundwork for G7 ([`VALIDATION_PLAN.md`](VALIDATION_PLAN.md) §G7). This is **not** a G7 pass, not a release
sign-off and not legal advice. It changes no decision. Sections 4 and 5 are `PROPOSAL`s for the user.

**Scope.** (1) Licence and redistribution audit. (2) Can a fresh clone reproduce the G1 and G2 verdicts from committed
records, without simulation? It builds on [`THIRD_PARTY_LICENSES.md`](THIRD_PARTY_LICENSES.md) (draft, 2026-12-11) and
[`REPRODUCE.md`](REPRODUCE.md) (2026-12-10/11). It re-checks their claims and adds what has changed since then.

**Where it was done.** Branch `g7-release-prep`, worktree `C:\dev\Rubiknetic_wt_g7_release_prep`, at main `b585661`.
`git status --ignored` was empty in that worktree. It therefore holds exactly the tracked files, as a fresh clone would,
with none of the git-ignored inputs. No simulation was run.

**Labels** (as in `CLAUDE.md`):
- `FACT`: read from a file, from git, or from a fetched page, as stated.
- `INFERENCE`: a reading of those facts.
- `PROPOSAL`: not done; needs the user's decision.
- `UNVERIFIED`: could not be checked.

---

## 0. The most important fact: the repository is already public

- `FACT` (`gh repo view`, 2026-12-18): `Abdullah-Muz/Rubiknetic` has `"visibility": "PUBLIC"`. GitHub detects its
  licence as Apache-2.0. GitHub reports a disk usage of 1,844,162 KB.
- `INFERENCE`: so "public or private for the paper" is no longer an open question for anything already pushed. Every
  tracked file, and the whole history of `main`, is already published. That includes the paper draft
  `docs/paper/main.pdf`, whose README says "Not for submission or circulation without the author's approval"
  (see §5 D1).
- **History audit** (`FACT`):
  - Every path ever added on any branch (`git log --all --diff-filter=A`, 9,965 paths) was scanned.
  - No CAD or mesh file was found (`.step .stp .stl .glb .gltf .dae .obj .iges .zip .7z`).
  - None of these was ever added either: `third_party_cad/`, a `*.snapshot.*` archive, `SOURCES.md`, `.claude/`,
    `settings.local*`, keys or `.env` files, model checkpoints.
  - So the private CAD has never been pushed.

---

## 1. Licence and redistribution audit

### 1.1 Inventory

| # | Material | Licence (how verified) | Tracked in git? | Redistributable publicly? | Attribution needed |
|---|---|---|---|---|---|
| 1 | Rubiknetic code, docs and records | Apache-2.0. `FACT`: `LICENSE` SHA-256 `cfc7749b…` equals the official text fetched from apache.org today. User's decision of 2026-11-23 (commit `117d536`) | yes | yes | `NOTICE` |
| 2 | MuJoCo Menagerie `ufactory_xarm7` (arm MJCF and STLs) | BSD-3-Clause, "Copyright (c) 2018, UFACTORY Inc." `FACT`: fetched `ufactory_xarm7/LICENSE` via the GitHub API today. Its SHA-256 `4fe65932…` equals the local copy. The model README says "released under a BSD-3-Clause License". The repository root licence shows as `NOASSERTION` (a per-directory collection) | **no** (`third_party_cad/`, ignored) | yes, with the licence text and notice | yes, if vendored or rendered |
| 3 | UFACTORY `xarm_ros2` (`humble`): joint limits, 1305 meshes, G2 `.dae` | BSD-3-Clause, same notice. `FACT`: fetched `LICENSE@humble` today; SHA-256 `685e81e0…` equals the local copy; GitHub SPDX is `BSD-3-Clause` | **no** | yes, with the licence | yes |
| 4 | Generated robot model: `generated/xarm7_g2_1305+.xml`, `_gripper_calibration.json`, `g2_meshes/*_g2.stl` | derived from #2 and #3, so BSD-3-Clause applies. `FACT`: `build_model.py` writes the notice into the XML header | **no** | yes, with both licences | yes |
| 5 | Renders of the robot | derived from #2 and #3 (`INFERENCE`) | yes: `docs/media/*.gif` (2), `experiments/D27_colour_reader/png/*.png` (9), **`docs/paper/figs/fig_scene.png`, `fig_scene_closeup.png`**, and `docs/paper/main.pdf`, which embeds them | yes | **gap:** `NOTICE` names the GIFs and the D27 PNGs but not the paper figures (added in `2276c24`, after the `NOTICE` update in `8b37d1d`) |
| 6 | UFACTORY Gripper G2 STEP zips ("3D With/Without Fingers") | **no licence.** `FACT`, re-fetched today: `ufactory.cc/download/` states no terms; its footer reads "Copyright @ 2026 Ufactory All Rights Reserved"; its "Legal Notice" link goes to `/privacy-policy`, which has no IP or redistribution terms (automated page summary, wording may not be verbatim) | **no** | **no** | – |
| 7 | Files derived from the STEP geometry (`g2_step_derived/*.glb`, `step_measurements.json`) | as #6 | **no** | **no** | – |
| 8 | GrabCAD "Rotatable Rubik's Cube 3 x 3 x 3" (the snapshot zip, `Assembled_Rubiks_Cube.glb`, `m3_hulls_*.json`) | **unknown.** `FACT`: the model page still returns HTTP 403 to automated access (today), so its author and terms are `UNVERIFIED`. GrabCAD's help article 246 (fetched today, summary): downloads are "generally for private use"; local changes are allowed "as long as those changes remain local"; non-commercial public showing must "attribute the model's original creator" and link the model; it does not address redistributing files | **no** | **no** | – |
| 9 | Numbers measured from #8 | `INFERENCE`: measured dimensions are facts, not the model. Because the terms are unknown, this stays a review item. Tracked in `src/rubiknetic/cube_physics/magnets.py:153` (`REAL_RADIUS` 22.04/21.95 mm), `experiments/ER4_core_magnet_fit/`, `ER9_anchored_core_layouts/side_checks/`, `docs/research/CUBE_MECHANISM_FINDINGS.md` §3 | yes (numbers only) | `INFERENCE`: yes | `PROPOSAL`: credit "GrabCAD model *Rotatable Rubik's Cube 3 x 3 x 3* (URL)" in `NOTICE`. This follows GrabCAD's attribution expectation for public non-commercial use |
| 10 | OpenAI robogym `rubik_perpendicular.xml`, `roundcube.msh` | MIT, "Copyright (c) 2020 OpenAI". `FACT`: fetched upstream `LICENSE` and both files at the pinned commit `9ff1111f…` via the GitHub API today; all three SHA-256s equal `SOURCE.md` and the tracked copies | yes | yes | yes; already in `NOTICE`, with `LICENSE` and `SOURCE.md` alongside |
| 11 | Magnet near-field tables (`experiments/*/tables/*.npz`) | Project-generated by `d8_1b_checks.py --tables-only` from generic N35 parameters (Br 1.19 T). Supplier pages are cited only for checks (supermagnete S-04-02-N in `D8_1b_DESIGN_PROPOSAL.md`) | **no** (ignored cache) | yes (own work) | – |
| 12 | Python packages in `uv.lock` (29 on Linux) | all permissive (Apache-2.0, BSD, MIT, PSF-2.0 and others), per `THIRD_PARTY_LICENSES.md` §1. Update: `colorama`, `UNKNOWN` there, is `BSD-3-Clause` (`FACT`, GitHub API `tartley/colorama`, today) | declared only, not vendored | n/a (not shipped) | only if a wheelhouse, image or venv is shipped |
| 13 | Tool venvs outside the lock (trimesh, pycollada, cascadio, coacd, matplotlib, Pillow, drake + **Mosek, proprietary**) | per `THIRD_PARTY_LICENSES.md` §2 (installed metadata) | not vendored | n/a | never ship a drake/Mosek venv |
| 14 | "Rubik's Cube" name | trademark; README already disclaims affiliation | – | – | keep the disclaimer; `PROPOSAL`: repeat it in `NOTICE` and in the paper |

### 1.2 Tracked files to review before any further publicity (paths only)

No secret was found:
- `FACT`: `git grep` found no matches for token or key patterns (`ghp_`, `github_pat_`, `sk-…`, `AKIA…`, private-key
  headers).
- No `.env`, `.pem` or `.key` file is tracked.
- No hostname or user field appears in the record JSON. Record `environment` blocks hold only OS, CPU, Python and
  package versions.
- Commit identity is the GitHub noreply address on all 559 commits.
- No AI co-author trailer is in the history.

**Low-severity personal information** (`FACT`): the Windows user name and local tool-scratch paths
(`C:\Users\<name>\…`, `/mnt/c/Users/<name>/…`) appear in 17 tracked files:
- `docs/DECISION_LOG.md`, `docs/G6_FEASIBILITY_AFTER_D10_2026-12-12.md`
- `experiments/D8_alignment/results/diag_m4_2026-11-15/scripts/{diag_an,diag_caus,diag_drift,diag_rest,diag_rest2,diag_size,drift_stats,gap_an,hist}.py`
- `experiments/D8_alignment/results/rehearsal_gap0.05mm/log.txt`, `rehearsal_gap0.1mm/log.txt`
- `experiments/ER9_anchored_core_layouts/side_checks/realfit/main_session_spotcheck.py`
- `experiments/M5_PREREGISTRATION_REVIEW{6,7,8}_2026-11-16.md`

`INFERENCE`: these files are harmless, and they are already public in the history. Editing them would also change
committed evidence. Recommendation: leave them as they are.

**Documentation inaccuracies found:**
- `.github/workflows/ci.yml` line 62 says the G2 scene tests need `third_party_cad/` "(GrabCAD terms)". `FACT` from the
  G2 manifest: those inputs are the BSD-3-Clause robot files (#2 to #4) and one near-field table. No GrabCAD file is
  among them.
- `THIRD_PARTY_LICENSES.md` §3.1 says "`NOTICE` does not mention UFACTORY or Menagerie today". That became stale with
  `8b37d1d`.
- `THIRD_PARTY_LICENSES.md` §3.1 lists the renders without the paper figures (row 5 above).

**Release size** (`FACT`):
- Tracked tree: 9,952 files, **2.80 GB**. Of that, 896 MB is `.gz` (3,482 files), 861 MB is `.npz` (421 files) and
  1,016 MB is `.json` (4,691 files).
- The largest folders are `E7_scored_m7` (894 MB), `D26_handoff_pilot` (527 MB), `D15_rounded_edges` (316 MB),
  `D28_g4_planner` (218 MB), `D14` (164 MB) and `D13` (149 MB).
- 134 files are over 5 MB. None is over 50 MB.
- Pack size is 1.74 GiB, which is about what a fresh clone downloads.
- GitHub guidance (`FACT`, docs.github.com, fetched today): "ideally less than 1 GB, and less than 5 GB is strongly
  recommended"; a warning at 50 MiB per file and a block at 100 MiB.
- `INFERENCE`: the repository is within the hard limits but above the ideal size. A paper reader cloning it gets
  1.7 GB, most of it unscored development traces.

---

## 2. Reproducibility audit: G1 and G2 verdicts from committed records

### 2.1 Commands run today (pure analysis; WSL Ubuntu-24.04)

Setup for every command:
- interpreter `/home/fwdev/.venvs/rubiknetic/bin/python -B`;
- working directory: the worktree;
- `PYTHONPATH=$PWD/src`, so the worktree's package was imported, not the editable install of the main tree. The tool
  printed "rubiknetic imported from: …/Rubiknetic_wt_g7_release_prep/src/rubiknetic".

| Command | Result (`FACT`) |
|---|---|
| `tools/verify_g2.py --skip-git-check --no-artifacts` | **exit 0.** G2 **PASS**, 128 scored and 10 reported only; 100 turn trials, 0 failures. Equal to the committed `verdict.json` and `VERDICT.md`. No-write check OK. 8.5 s, 124 MB |
| `tools/verify_g2.py --skip-git-check` (with the artifact check) | **exit 2**, as designed: `third_party_cad/robot/generated/xarm7_g2_1305+.xml` is missing. **A fresh clone cannot pass the G2 artifact check** |
| `tools/verify_g1.py --skip-git-check` | **exit 0.** G1 **PASS**: 501 records, 501 manifest trials, 2 registered not run, 0 violations, 0 missing. The regenerated report equals the committed `RESULTS.md`. No-write check OK. 87 s, **2.07 GB peak RSS** |
| Frozen-path check (Git Bash; WSL git cannot follow this worktree's Windows `gitdir`): `git diff --name-only <manifest commit> HEAD -- <manifest frozen_paths>` | G2 (`a3e4c98`, 26 paths): **empty**. G1 (`2708ba4`, 25 paths): `pyproject.toml`, `uv.lock`, `src/rubiknetic/cube_solve/{__init__,facelets,solver}.py`. This is the additive drift already recorded in REPRODUCE §8 item 3; whether to accept it is still an open user decision |
| Main-tree check, read-only: SHA-256 of the 41 G2 manifest artifacts and the 4 G1 manifest tables | 41/41 and 4/4 match. The 35 git-ignored G2 artifacts total **8.7 MB**; each G1 table is 40 KB |

`INFERENCE`: the G1 verdict reproduces from a fresh clone with no extra input. The G2 verdict logic reproduces, but its
input-integrity (artifact) step cannot run without 35 files that are not in the repository. All 35 are either
BSD-3-Clause (34) or project-generated (1).

### 2.2 Gaps for a clean-machine reproduction

1. **No install or reproduce section in `README.md`.** `docs/REPRODUCE.md` exists, but the README never links to it,
   to `tools/verify_g1.py` or `tools/verify_g2.py`, or to `uv sync`.
2. **The G2 artifact inputs are not obtainable from the repository** (§2.1).
   - Rebuilding them needs two third-party downloads at the stated commits, plus a mesh-conversion venv (trimesh
     5.2.1, pycollada 0.9.3) that is not locked.
   - The provenance file `third_party_cad/robot/SOURCES.md` is itself git-ignored; only the commit hashes are in the
     P2 README.
   - Nobody has rebuilt them from scratch and compared the result with the manifest hashes.
   - A rebuilt `.npz` is probably not byte-identical, because zip entries carry timestamps (`INFERENCE`, REPRODUCE
     §4.2).
3. **The environment was not created fresh.**
   - Today's checks used the existing venv. REPRODUCE §1.2 records that it equals the Linux resolution of `uv.lock`.
   - REPRODUCE §1.3's `uv sync --locked` on a clean machine has still not been run.
   - CI does run `uv sync --locked` on GitHub's Ubuntu image, and passes at `b585661` (`FACT`, `gh run list`). This is
     the best existing evidence that the lock installs cleanly.
4. **G1's verifier needs about 2.1 GB RAM**, and reads 860 MB of records. State this in the README.
5. **WSL git and Windows worktrees.**
   - A worktree created from Windows git has a `C:/…` `gitdir` that WSL git cannot read. The verifiers' frozen-path
     check then fails, and `--skip-git-check` is needed.
   - This does not affect a normal clone. It is a note for whoever repeats this check.
6. **`pyproject.toml` declares no licence** and its version is `0.0.0`.
   - `pyproject.toml` is a G1 frozen path, so any edit is a user decision. It already shows drift (§2.1).
7. **Bit-identity of re-simulation** has been shown on one host only (REPRODUCE §8 item 4). This is out of scope for a
   verdict-only reproduction, but the paper must not imply more.
8. **The paper's Reproducibility paragraph** (`docs/paper/main.tex` lines 403–407) says the generated inputs "are
   rebuilt by scripts; their hashes are recorded in each run manifest".
   - The hashes part is `FACT`: the G2 manifest has `artifacts`, and the G1 manifest has `tables`.
   - "Rebuilt by scripts" is only partly true (gap 2), and has never been demonstrated end to end.

---

## 3. What the release must contain, strip or keep private

**Keep private (never in git, in a release asset or in an archive):**
- `third_party_cad/robot/g2_step_derived/` and the UFACTORY STEP zips;
- the GrabCAD snapshot zip, `third_party_cad/Assembled_Rubiks_Cube.glb` and `m3_hulls_*.json`;
- any drake/Mosek venv;
- `.claude/`.

Build any archive with `git archive <tag>`, never from a working folder. The working folders hold the files above.

**Pre-tag check** (`FACT`: empty today):
`git ls-files third_party_cad '*.snapshot.*.zip' '*.step' '*.STEP' '*.glb' '*.dae'`

**Already public and fine to keep:**
- code, pre-registrations, decision log, scored records (G1 860 MB, G2 5.6 MB), verdict tools;
- robogym files, with their `LICENSE`;
- renders, once `NOTICE` covers the paper figures.

---

## 4. Release checklist (`PROPOSAL`)

1. **`NOTICE`:**
   - add `docs/paper/figs/fig_scene*.png` (and `main.pdf`, which embeds them) to the UFACTORY BSD-3-Clause render
     line;
   - add a GrabCAD credit line for the measured dimensions (row 9);
   - add a "Rubik's Cube" trademark line.
2. **README:**
   - add a "Reproduce the verdicts" section: environment (Ubuntu 24.04 or WSL2, Python 3.12, uv 0.13.5,
     `uv sync --locked`); the two commands `python -B tools/verify_g1.py` (about 2.1 GB RAM, about 1.5 min) and
     `python -B tools/verify_g2.py --no-artifacts` (or without the flag once the inputs bundle exists); expected
     output; a link to `docs/REPRODUCE.md`;
   - add a "Cite" section;
   - state that the protocol reviews were by language-model assistant instances, as the paper's Acknowledgment and
     Evaluation Protocol do. The README says "independently reviewed" and "seven-times independently reviewed" without
     that caveat. `INFERENCE`: a reader will assume human reviewers.
3. **G2 inputs bundle** (makes the G2 artifact check pass on a clone): one of
   - (a) a release asset `rubiknetic-g2-inputs-<tag>.tar.gz`. It holds the 35 manifest files at their manifest paths,
     both BSD-3-Clause `LICENSE` files, a `SOURCES.md` provenance copy and a SHA-256 list. Size about 9 MB. The
     repository tree does not change;
   - (b) un-ignore exactly those paths (for example `!third_party_cad/robot/src/…`), with the licences;
   - (c) commit the 4 G1 tables (160 KB) and the G2 table, and document the robot rebuild only.

   Recommendation: (a). It is small, keeps the GrabCAD and STEP ignore rules simple, and BSD-3-Clause allows it with
   the notice. Under (a) or (b), also commit a copy of `SOURCES.md` (own text, only URLs, hashes and dates) to
   `experiments/P2_robot_model/`.
4. **Pin the mesh tools** for the rebuild path: record trimesh 5.2.1 and pycollada 0.9.3 (for example in a
   `[dependency-groups] robot-model` group, or in a documented `requirements-robot-model.txt`). The first changes
   `pyproject.toml`/`uv.lock`, which are G1-frozen, so it is a user decision. Then run the rebuild once from scratch
   and compare with the manifest hashes. Expect the `.npz` to differ in timestamps only.
5. **Citation:** add `CITATION.cff` at the root. A draft is in
   [`CITATION_DRAFT.cff`](CITATION_DRAFT.cff). It is deliberately not at the root, so GitHub does not show it yet.
6. **Tag:**
   - an annotated tag on the commit the paper cites. Proposed name `v0.1.0`, message "G1 (M7) and G2 verdicts,
     paper draft N".
   - Alternatively `paper-g1g2-v1`, if a paper-specific tag is preferred to semantic versioning.
   - Record the tag, the commit and the two verdict commits (`a3e4c98` manifest for G2, `2708ba4` for G1) in
     `docs/DECISION_LOG.md`.
   - Optional: archive the tag through the GitHub–Zenodo integration for a DOI. Zenodo's process and limits are
     `UNVERIFIED` here: its help page returned 404 today. Check before relying on it.
7. **The paper's Reproducibility section must say:**
   - the repository URL and the exact tag/commit;
   - the licence (Apache-2.0; third-party files under their own licences, see `NOTICE`);
   - the commands that re-check G1 and G2 from the committed records, with expected output and resources;
   - that the robot model is generated from BSD-3-Clause UFACTORY/Menagerie sources at stated commits, and how to get
     the inputs bundle;
   - that the UFACTORY STEP and GrabCAD CAD were used only for measurements and are not distributed;
   - that re-simulation bit-identity was shown on one host (CPU, OS, Python stated) and is not claimed elsewhere;
   - that "rebuilt by scripts" should be dropped unless checklist item 4 has been done.
8. **Paper PDF in the public repository:** see decision D1.
9. **Pre-tag checks:**
   - the empty `git ls-files` check (§3);
   - `tools/verify_g1.py` exits 0 and `tools/verify_g2.py` exits 0 (with the bundle) on a fresh clone in a fresh
     `uv sync --locked` venv;
   - CI green on the tag commit.
10. **Fix the CI comment** (`ci.yml` line 62, "GrabCAD terms" should say "BSD-3-Clause robot model, not vendored").
    Also refresh `THIRD_PARTY_LICENSES.md` §1 (colorama) and §3.1 (NOTICE, paper figures).

---

## 5. Decisions for the user (with recommendations)

| # | Decision | Options | Recommendation (`PROPOSAL`) |
|---|---|---|---|
| D1 | The paper draft (`docs/paper/main.pdf`, `main.tex`) is public today, although its README says not for circulation | (a) keep it public as a dated draft; (b) remove it from `main` going forward (history keeps it); (c) move paper sources to a private repository | **(a) or (b)**: the draft is already in public history. If double-blind review is planned at the venue, decide **before** submission: a public, named repository that matches the paper defeats anonymity. Some venues accept an anonymised mirror. Check the venue's rules (`UNVERIFIED` here) |
| D2 | Repository visibility for the paper | keep public; a separate slim "paper release" repository | **Keep this repository public**, and tag the cited commit. A slim mirror is optional, only if clone size matters (D4) |
| D3 | Licence | keep Apache-2.0 (decided 2026-11-23); change | **Keep Apache-2.0.** It is compatible with the BSD-3/MIT third-party material. Optionally declare `license = "Apache-2.0"` in `pyproject.toml` (a G1-frozen path: needs an explicit OK) |
| D4 | Records in the release | (a) all, as now (2.8 GB tree); (b) the tag as is, plus a slim archive (code + G1/G2 records + docs, about 0.9 GB) as a release asset; (c) prune development traces from `main` going forward | **(a) for the tag, plus (b) if a DOI archive is wanted.** Do not rewrite history. Scored G1/G2 records must stay; they are the evidence |
| D5 | G2 artifact inputs | §4 item 3 (a), (b), (c) | **(a) release-asset bundle** |
| D6 | Accept G1 frozen-path drift (`pyproject.toml`, `uv.lock`, `src/rubiknetic/cube_solve/`) as additive | accept and record; re-check in a worktree at `2708ba4` | **Accept and record in `DECISION_LOG.md`.** Today's check shows the G1 report regenerates identically at HEAD |
| D7 | Keep `CLAUDE.md` and other AI-workflow files in the public repository | keep; remove going forward | **Keep.** They are consistent with the paper's AI-use acknowledgment, and removing them would look like concealment. The paper's Acknowledgment TODO (naming the system, per IEEE) is still open |
| D8 | Tag naming | `v0.1.0`; `paper-g1g2-v1` | **`v0.1.0`** with a descriptive annotation |
| D9 | `CITATION.cff` | adopt the draft at the root; edit it; skip | **Adopt it after filling `version` and `date-released`** at tagging time |

---

## 6. Not done
- No simulation; no fresh `uv sync` on a clean machine; no from-scratch robot-model rebuild.
- GrabCAD model page and terms (HTTP 403); Zenodo help (404); the UFACTORY pages were read through an automated summary
  only.
- Upstream licence texts of the packages outside the lock, and of components bundled in the cascadio and drake wheels.
- No file other than this report and `CITATION_DRAFT.cff` was changed. `NOTICE`, `README.md`, `ci.yml` and
  `THIRD_PARTY_LICENSES.md` are left for the user's approval.
