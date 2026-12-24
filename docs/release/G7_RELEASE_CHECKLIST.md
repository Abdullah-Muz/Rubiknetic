# G7 release checklist (DRAFT, 2026-12-22; package steps updated 2026-12-23)

> **`PROPOSAL`. Not a decision, not a G7 pass, not a release.** Branch `g7-repro-guide`. Nothing here has been
> tagged, uploaded or published, and no bundle has been built. Every step that publishes something (tag, GitHub
> release, asset upload, archive service, DOI) is done by the user, or on the user's explicit instruction naming the
> target account and repository (`CLAUDE.md`, "Repository, credit and change hygiene"). Decisions are recorded in
> `docs/DECISION_LOG.md` by the main session, not here.
>
> Inputs: P-213 (2026-12-20; approved in principle: the 35 git-ignored files ship as a separate release asset with
> licence notices, never committed), `../G7_ARTIFACT_DISTRIBUTION_PROPOSAL.md`, `../RELEASE_READINESS_2026-12-18.md`
> §4-5 (decisions D1-D9), `../THIRD_PARTY_LICENSES.md` §4, `ARTIFACT_BUNDLE_README.md`, `THIRD_PARTY_NOTICES.md`,
> `CITATION_DRAFT.cff`, `../REPRODUCE.md` §0.6-0.7.

## 1. Decisions the user must make

Status today: none of U-R1 to U-R12 is decided. P-214 (2026-12-22) makes a recommendation the assistant states in
the session count as approved unless the user objects, once it is recorded in `docs/DECISION_LOG.md`; the
recommendations below were written by a worker on this branch and have not been recorded, so none is in force.
Steps that need the user's own accounts (tag push, release, upload, DOI) stay with the user under P-214 and
`CLAUDE.md`.

| ID | Decision | Options | Recommendation (`PROPOSAL`) | Blocks |
|---|---|---|---|---|
| U-R1 | **Release channel** for the artifact bundle (P-213: not approved) | (a) GitHub release asset on the public repository; (b) an archive service with a DOI (e.g. Zenodo; its process is `UNVERIFIED` here); (c) both | (a), plus (b) only if a DOI is wanted for the paper. The asset is about 8.7 MB uncompressed, well within a release asset | steps 9-12 |
| U-R2 | **Version tag** and the commit it names (RELEASE_READINESS D8) | `v0.1.0`; `paper-g1g2-v1`; another | `v0.1.0`, annotated, on a `main` commit that contains this branch; decide whether the tag waits for the PR3 / scored-G4 outcome (U-R10) | steps 3-12 |
| U-R3 | **V1 check** (P-213: not approved): on a fresh clone at the release commit, unpack the bundle and run `pr2_verdict_ro.py` (default artifact check) and `verify_g4.py --require-artifacts`. Records only, no simulation | approve; skip | approve. Expected (`INFERENCE`): integrity holds, NOT PASSED 7/10; `verify_g4` exit 0. Record the result before publishing | step 8 |
| U-R4 | **V2 check** (P-213: not approved): regenerate the magnet table and the robot model in a scratch clone and compare SHA-256 (needs MuJoCo for the model, about 10 min; never while a pilot runs) | approve; skip | optional. Needed only if the release text claims the files are rebuildable byte for byte. Without V2, REPRODUCE keeps "rebuild not demonstrated" | step 8 (optional) |
| U-R5 | **+3 mm pad value** (P-213: not approved): the bundled MJCF `xarm7_g2_1305+.xml` contains the +3 mm distal-pad extension, measured on the UFACTORY STEP file (no licence), and the 85 mm open gap from the G2 user manual. Values, not STEP geometry | (a) ship as is; (b) ship and add a sentence to `BUNDLE_NOTICE.txt`; (c) do not ship the MJCF (then V1 fails: it is a manifest artifact) | (a) or (b). `INFERENCE`: a measured dimension is not a redistribution of the STEP; the user confirms | step 6 |
| U-R6 | **`BUNDLE_NOTICE.txt` text** (in `ARTIFACT_BUNDLE_README.md` §6.3; since 2026-12-23 it names the release version, the modified files and the +3 mm value) | approve; edit | approve. The README stays in the repository and is linked from the release notes | step 6 |
| U-R7 | **Archive format and name** | `rubiknetic-artifacts-<VERSION>.tar.gz`, made by the builder itself; another | as built, with its `.sha256` file | step 6 |
| U-R8 | **`CITATION.cff`** (RELEASE_READINESS D9) | adopt `CITATION_DRAFT.cff` at the root in the tagging commit; edit; skip | adopt after filling title, version and date; remove the superseded `docs/CITATION_DRAFT.cff` | step 4 |
| U-R9 | **Option B** (a reported artifact-skip mode) | `report.py` patch only (not a frozen path); also the `verdict.py` patch (G4 frozen; P-213: not approved) | at most the `report.py` patch; do **not** apply the `verdict.py` patch (it makes PR2 INVALID through `code_problems`; proposal §3 B) | none |
| U-R10 | **What the release reports** | PR2 only (unscored, FAIL 7/10, P-207); wait for PR3 (P-212) and/or scored G4 | decide before U-R2. If PR3 records are included, run the bundle dry run on PR3's manifest (step 3) and fill `../REPRODUCE.md` §0.7 | steps 3, 11 |
| U-R11 | **Paper and acknowledgments** (P-213 (3)): GrabCAD creator's name (NOTICE gap L2), acknowledgment wording | – | not needed for the bundle (no GrabCAD material); needed before the paper cites the release | none for the bundle |
| U-R12 | **Who publishes** | the user by hand; the assistant on explicit instruction with the account and repository named | the user | steps 9-12 |

## 2. Order of operations

Each step names its evidence. Stop at the first failure and report it; never work around a refusal of the tool.

| # | Step | Evidence / pass condition |
|---|---|---|
| 0 | No G4 compile, pilot or scored run is writing to the machine when steps 6-8 run (they only read files, but the main tree must be stable) | `pgrep -fa` shows no runner; `free -g` ≥ 5 GB |
| 1 | User decisions U-R1..U-R12 recorded in `docs/DECISION_LOG.md` (main session) | a DECISION_LOG row citing this checklist |
| 2 | `g7-repro-guide` merged into `main` (P-212 (3) already lists it among the merges before the PR3 compile) | `git merge-base --is-ancestor <g7 head> main` |
| 3 | Pick the release commit `REL` on `main`. Check that nothing restricted is tracked: `git ls-files third_party_cad '*.snapshot.*.zip' '*.step' '*.STEP' '*.stp' '*.glb'` prints nothing. Dry run of `tools/build_artifact_bundle.py` with `--manifest-rev $REL --tracked-rev $REL --list` (`PACKAGE_MAINTAINER.md` §1) | empty `ls-files`; exit 0, 35 OK, 8,730,218 bytes, 6 licence files OK (2026-12-23: as stated, against `main` `49cac47f`) |
| 4 | Repository-side text in one commit before the tag: `CITATION.cff` at the root (U-R8); `../REPRODUCE.md` §0.6 gains the bundle step (README §4) and, if PR3 is included, §0.7 is filled; the note "Not available yet" is taken out of `PACKAGE_INSTALL.md` (the builder refuses otherwise); README links to `docs/release/ARTIFACT_BUNDLE_README.md` and `THIRD_PARTY_NOTICES.md` | review of the diff; `git apply --check` clean; tests below |
| 5 | Tests of the builder and the installer; the user has approved the notice text (U-R5, U-R6) | the five test files of section 3 pass |
| 6 | Build (`PACKAGE_MAINTAINER.md` §1) from `REL`: `--write --version <VERSION> --out <outside any git tree>` | exit 0; `BUNDLE_MANIFEST.json` lists 42 files; `manifest_sha256` equals `git show $REL:experiments/E8_scored_g2/results/MANIFEST.json \| sha256sum` |
| 7 | Look at the archive (`PACKAGE_MAINTAINER.md` §2) | `sha256sum -c` OK; 43 files; no name with `step`, `glb`, `snapshot`, `m3_hulls` or `Rubiks` |
| 8 | V1 (U-R3) on a fresh clone at `REL`: `tools/install_artifact_bundle.py <archive>`, then the two commands of README §4; V2 if U-R4. Record the log under `experiments/D50_verify_g4/` (new folder) and commit it | installer: 35 of 35, exit 0. V1: integrity holds, NOT PASSED 7/10, `verify_g4 --require-artifacts` exit 0. Any other result stops the release |
| 9 | Tag `REL` (U-R2), annotated, by the user | `git tag -v`/`git show <tag>` |
| 10 | Create the release on the chosen channel (U-R1) with notes that link to `docs/release/ARTIFACT_BUNDLE_README.md` at the tag, state that the bundle is optional, BSD-3-Clause for 34 files and Apache-2.0 for 1, and that PR2 is an unscored pilot (FAIL 7/10) | release page |
| 11 | Upload the archive and its `.sha256` (user, or on explicit instruction) | asset list |
| 12 | Post-release check: download both files from the channel into an empty folder and install them into a fresh clone (`PACKAGE_INSTALL.md`) | same SHA-256 as step 6; 35 of 35 |
| 13 | DECISION_LOG row: tag, release URL, asset SHA-256, V1 (and V2) result; VALIDATION_PLAN G7 status updated by the gate process, not by this checklist | DECISION_LOG row |

## 3. Tests and checks available today

- `tools/test_build_artifact_bundle.py`, `tools/test_install_artifact_bundle.py` and the reviewer's `tools/test_review_package_tools.py`, `tools/test_review_package_tools_2.py` and `tools/test_review_package_tools_3.py`: made-up files only (whole archives included); outside pytest's `testpaths`, run by hand:
  `python -B -m pytest -q -p no:cacheprovider -o addopts= tools/test_build_artifact_bundle.py tools/test_install_artifact_bundle.py tools/test_review_package_tools.py tools/test_review_package_tools_2.py tools/test_review_package_tools_3.py`.
  2026-12-24, WSL Ubuntu-24.04, project venv: 229 passed, 1 skipped (Windows junction), 4 expected failures (explained in the tests), 66 s, 46 MB peak RSS.
- Dry run on the real files, 2026-12-23 (read only, nothing written), `main` `49cac47f`: 35 on the list, 35 OK (8,730,218 bytes), equal in the scored G2 manifest and both pilot manifests,
  6 licence files OK, exit 0, 3.3 s, 29 MB. An earlier dry run (2026-12-22, older tool) is in `../../experiments/D50_verify_g4/artifact_bundle_dryrun/`.
- The licence texts quoted in `ARTIFACT_BUNDLE_README.md` §6.2 and `THIRD_PARTY_NOTICES.md` were compared with `cmp` against the files on disk: byte-identical. On 2026-12-23 both
  licence files were also fetched from the pinned upstream commits: equal.

## 4. Not covered

- `--write` and the installer on the real files; the junction test on Windows.
- A look at the repairs made after sections B1 to B6 of `REVIEW_PACKAGE_TOOLS_2026-12-23.md`.
- The licence of the meshes in xarm_ros2 (`package.xml` says "TODO"; `ARTIFACT_BUNDLE_README.md` §2.5).
- Whether the slim archive of `../REPRODUCE.md` §0.5 (RELEASE_READINESS D4 (b)) is also released; it is a separate
  decision and a separate asset.
