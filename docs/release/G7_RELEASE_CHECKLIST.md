# G7 release checklist (DRAFT, 2026-12-22)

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
| U-R6 | **`BUNDLE_NOTICE.txt` text**: today's first line says "(local; PROPOSAL, not a release)"; whether this README also travels inside the asset | approve the text in `ARTIFACT_BUNDLE_README.md` §6.3 with the first line replaced by the release name and version; keep README in the repository only | approve; README stays in the repository (linked from the release notes). The header change is a one-line commit to `tools/build_artifact_bundle.py` before step 6 | step 5 |
| U-R7 | **Archive format and name** | `rubiknetic-pr2-artifacts-<VERSION>.tar.gz` (deterministic GNU tar + `gzip -n`); `.zip` | `.tar.gz`, with a `.sha256` file beside it (README §3, §5.2) | step 7 |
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
| 3 | Pick the release commit `REL` on `main`. Check that nothing restricted is tracked: `git ls-files third_party_cad '*.snapshot.*.zip' '*.step' '*.STEP' '*.stp' '*.glb'` prints nothing. Dry run: `tools/build_artifact_bundle.py --repo <main tree> --manifest-rev $REL --tracked-rev $REL --list` (and with `--manifest <PR3 MANIFEST.json>` if U-R10 includes PR3) | empty `ls-files`; dry run exit 0, 35 OK, 8,730,218 bytes, 6 licence files OK (2026-12-22: as stated, against `main` `12eb1ab` and `da5b4ab`) |
| 4 | Repository-side text in one commit before the tag: `CITATION.cff` at the root (U-R8); `../REPRODUCE.md` §0.6 gains the bundle step (README §4) and, if PR3 is included, §0.7 is filled; README links to `docs/release/ARTIFACT_BUNDLE_README.md` and `THIRD_PARTY_NOTICES.md` | review of the diff; `git apply --check` clean; tests below |
| 5 | `NOTICE_TEXT` header line updated (U-R6), and the +3 mm sentence if U-R5 (b) | `tools/test_build_artifact_bundle.py` passes |
| 6 | Build: `--write --out <outside any git tree>/rubiknetic-pr2-artifacts-<VERSION>` from the main tree | exit 0; `BUNDLE_MANIFEST.json` lists 42 files; `manifest_sha256` equals `git show $REL:<PR2 manifest> \| sha256sum` |
| 7 | Archive (README §3) and `<archive>.sha256`; check that no path in the archive matches the DENY list: `tar -tzf <archive> \| grep -Ei '\.(step\|stp\|glb)$\|g2_step_derived\|ufactory_g2_step\|snapshot\|m3_hulls\|Assembled_Rubiks'` prints nothing | empty grep; `sha256sum -c` OK; 43 files in the archive (42 + `BUNDLE_MANIFEST.json`) |
| 8 | V1 (U-R3) on a fresh clone at `REL` with the archive (README §4 steps 1-6, then the two commands); V2 if U-R4. Record the log under `experiments/D50_verify_g4/` (new folder) and commit it | V1: integrity holds, NOT PASSED 7/10, `verify_g4 --require-artifacts` exit 0. Any other result stops the release |
| 9 | Tag `REL` (U-R2), annotated, by the user | `git tag -v`/`git show <tag>` |
| 10 | Create the release on the chosen channel (U-R1) with notes that link to `docs/release/ARTIFACT_BUNDLE_README.md` at the tag, state that the bundle is optional, BSD-3-Clause for 34 files and Apache-2.0 for 1, and that PR2 is an unscored pilot (FAIL 7/10) | release page |
| 11 | Upload the archive and its `.sha256` (user, or on explicit instruction) | asset list |
| 12 | Post-release check: download the asset from the channel into an empty folder, repeat step 7's checksum and README §4 steps 3-4 on the downloaded copy | same hashes as step 7 |
| 13 | DECISION_LOG row: tag, release URL, asset SHA-256, V1 (and V2) result; VALIDATION_PLAN G7 status updated by the gate process, not by this checklist | DECISION_LOG row |

## 3. Tests and checks available today

- `tools/test_build_artifact_bundle.py` (synthetic repositories, dry run and refusal paths only; outside pytest's
  `testpaths`, run by hand):
  `python -B -m pytest -q -p no:cacheprovider tools/test_build_artifact_bundle.py`. 2026-12-22, WSL Ubuntu-24.04,
  project venv: 39 passed, 2.9 s, 35 MB peak RSS.
- Real-manifest dry run, 2026-12-22 (read only, nothing copied): `main` `da5b4ab` (earlier the same day also
  `12eb1ab`, same result), 16 of 51 artifacts tracked, 35 untracked, 35 OK (8,730,218 bytes), 6 licence files OK,
  exit 0, 2.7 s, 22 MB peak RSS
  (`../../experiments/D50_verify_g4/artifact_bundle_dryrun/run_dry_2026-12-22.txt`).
- The licence texts quoted in `ARTIFACT_BUNDLE_README.md` §6.2 and `THIRD_PARTY_NOTICES.md` were compared with `cmp`
  against the files on disk after assembly: byte-identical.

## 4. Not covered

- `--write` on the real files, the archive step and the reader steps (none has been run).
- Upstream web checks of proposal §6 (raw-file hashes at the pinned commits, `.gitattributes`, the xarm_ros2 root
  licence page).
- Whether the slim archive of `../REPRODUCE.md` §0.5 (RELEASE_READINESS D4 (b)) is also released; it is a separate
  decision and a separate asset.
