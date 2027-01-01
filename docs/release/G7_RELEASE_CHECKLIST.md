# G7 release checklist

**State of 2026-12-24, the blockers brought up to 2026-12-27 (P-275). A draft: nothing is decided, tagged, built, uploaded or published.** This first part is the whole picture; the parts below are for the person who makes the release. A release is not the G7 gate. The gate asks for more: see "Still missing for the gate".

**Ready**

| What | State |
|---|---|
| A stranger can check our results | G1, G2, G3 and the G4 pilots D10, PR2 and PR3 end as documented in a new public clone, PR4 in a local clone at the freeze; same laptop, existing Python environment ([`../REPRODUCE.md`](../REPRODUCE.md) §0.7, §0.8, §7.1) |
| Small download | 1.2 GB for G2, G3 and G4 instead of more than 5 GB; tested; about 1.1 GB more with G1 (§0.1 there) |
| Files that were missing without a reason | 255 compiled plans and 1,329 G3 records are committed; stated counts repeated from a clone (§7.3 there) |
| Package tools for the 35 files | built and reviewed three times, last findings K1 to K7 repaired: 296 tests passed and dry run 35 of 35 on 2026-12-24. **Never run for real** |
| Notices, install page, citation file | drafts in this folder |

**What still blocks a release**

| # | Blocker | Who |
|---|---|---|
| 1 | **G4 has no outcome.** Round 3 is accepted as a passed practice round under exception V8 and committed (P-223); the straight-cube test is read (P-233, corrected in P-238) and aiming arm A's hand was **not decided** on recorded turns (P-256) and gave less twist in ten new development tours; 9 of 10 whole tours would have passed G4's own rules (P-271; the size of the gain is uncertain, P-275). With aiming and a more patient drop check round 4 passed 10 of 10 (P-287, unscored), and rules and robot program are frozen since 2027-01-01 (P-312). The planned-fault practice tours and the scored run have not been flown (U-R10) | user |
| 2 | ~~The branches `g7-repro-guide` and `g7-stranger-test` are not on `main`.~~ Done with the merge that brought this page to `main`: plans, records, the corrected guide and the link in the README | – |
| 3 | **Licence questions,** below | user |
| 4 | **Channel, version name, notice text, trial of the package** (U-R1, U-R2, U-R6, U-R3) | user |
| 5 | Then the work: the install page says "Released" instead of "Not available yet", package built, tried in a fresh clone (V1), tag, upload | assistant prepares, user publishes |

**Still missing for the gate** (the six points of [`../VALIDATION_PLAN.md`](../VALIDATION_PLAN.md) §G7 and what comes before them; a release can be made earlier, labelled "not a G7 pass", if the user wants that: G7-3 in [`../G7_PLAN_DRAFT.md`](../G7_PLAN_DRAFT.md) §7)

| The gate asks for | Today | Still missing | Who |
|---|---|---|---|
| Before it: G4, G5 and G6 have an outcome ([phase plan](../../phases/PHASE_7_EVALUATION.md): "G6 integrated solver evaluated") | **G4:** four practice rounds, rules frozen (P-312), nothing scored, no sign-off. **G5 and G6:** development only, not started as gates; no solve was ever tried | the scored runs and the user's sign-off of each gate. If G7 is to be judged without G5 or G6, the plan must be changed first | user |
| Locked versions, documented environment and hardware | lock file, guide (`../REPRODUCE.md` §0.1, §1); the automatic tests install from the lock | the two mesh tools for the robot model are outside the lock | assistant |
| **Demonstration and commands tried from a clean environment** | the commands that check results ran in new public clones, on this laptop only. **No demonstration can run from a clone:** it needs the 35 files | the package, after the licence answer; then the demonstration, the checks and one simulation on a clean installation or a second computer (G7-5) | user for licence and computer, assistant for the rest |
| **Classical control compared with learning under equal conditions** | **there is no trained and evaluated policy.** G3 closed as neutral (P-166), because no tested task left the improved classical controller enough failures to learn from | the user's decision how this point is met (**G7-1**): change the point to "compare where a skill qualifies, otherwise report the screening and the neutral result" (recommended there), train on a new task, or leave it open | user |
| No graphics card needed; limits of speed reported | everything runs on the processor; numbers for G1 to G4 are in the report | numbers for G5 and G6; how several runs at once slow each other down (G7-7) | assistant, after those gates |
| Licences and the puzzle's name | audit and drafts done | the questions below | user |
| Report with negative and uncertain results | draft up to P-275 | results of G4, G5 and G6; a reading by a person (all reviews so far were made by AI assistants) | assistant, then user |

**Licence questions still open for the user**

| Question | Recommendation |
|---|---|
| 25 of the 35 files come from a UFACTORY package whose licence entry says "TODO". Publish, or ask first? | ask first; [the question is drafted](QUESTION_TO_UFACTORY_DRAFT.md), not posted |
| One length, +3 mm on the finger pads, was measured on a UFACTORY drawing without a licence. Ship the number? (U-R5) | yes, with the sentence that is in the notice |
| Our robot pictures name UFACTORY's copyright, but not the full licence text (L1 of [the audit](../G7_LICENCE_AUDIT.md)) | point `NOTICE` to `THIRD_PARTY_NOTICES.md`, which holds the text |
| GrabCAD credit for a few measured cube numbers (L2): the creator's name must be read while logged in | read it, then one line in `NOTICE` |
| "Not connected with Rubik's or UFACTORY" stands only in the README (L4) | repeat it in `NOTICE` |

**Not blocking, but to be said in the release:** nobody has rebuilt the robot model from scratch or repeated a simulation on another machine; the installation was not tried on a clean one; four replay files (199 MB) could go with the package (`../REPRODUCE.md` §7.3).

---

# Details for the person who makes the release

> **`PROPOSAL`.** Every step that publishes something (tag, GitHub release, upload, archive service, DOI) is done by the user, or on the user's explicit instruction naming the target account and repository (`CLAUDE.md`). Decisions are recorded in `docs/DECISION_LOG.md` by the main session, not here.
> Inputs: P-213 (approved in principle: the 35 git-ignored files ship as a separate release asset with licence notices, never committed), `../G7_ARTIFACT_DISTRIBUTION_PROPOSAL.md`, `../RELEASE_READINESS_2026-12-18.md` §4-5 (decisions D1-D9), `../THIRD_PARTY_LICENSES.md` §4,
> `ARTIFACT_BUNDLE_README.md`, `THIRD_PARTY_NOTICES.md`, `CITATION_DRAFT.cff`, `../REPRODUCE.md` §0.6-0.7.

## 1. Decisions the user must make

Status today: none of U-R1 to U-R12 is decided. P-214 (2026-12-22) makes a recommendation the assistant states in
the session count as approved unless the user objects, once it is recorded in `docs/DECISION_LOG.md`; the
recommendations below were written by a worker on this branch and have not been recorded, so none is in force.
Steps that need the user's own accounts (tag push, release, upload, DOI) stay with the user under P-214 and
`CLAUDE.md`.

| ID | Decision | Options | Recommendation (`PROPOSAL`) | Blocks |
|---|---|---|---|---|
| U-R1 | **Release channel** for the artifact bundle (P-213: not approved) | (a) GitHub release asset on the public repository; (b) an archive service with a DOI (e.g. Zenodo; its process is `UNVERIFIED` here); (c) both | (a), plus (b) only if a DOI is wanted for the paper. The asset is about 8.7 MB uncompressed, well within a release asset | steps 9-12 |
| U-R2 | **Version tag** and the commit it names (RELEASE_READINESS D8) | `v0.1.0`; `paper-g1g2-v1`; another | `v0.1.0`, annotated, on a `main` commit that contains this branch; decide whether the tag waits for the scored-G4 outcome (U-R10) | steps 3-12 |
| U-R3 | **V1 check** (P-213: not approved): on a fresh clone at the release commit, unpack the bundle and run `pr2_verdict_ro.py` (default artifact check) and `verify_g4.py --require-artifacts`. Records only, no simulation | approve; skip | approve. Expected (`INFERENCE`): integrity holds, NOT PASSED 7/10; `verify_g4` exit 0. Record the result before publishing | step 8 |
| U-R4 | **V2 check** (P-213: not approved): regenerate the magnet table and the robot model in a scratch clone and compare SHA-256 (needs MuJoCo for the model, about 10 min; never while a pilot runs) | approve; skip | optional. Needed only if the release text claims the files are rebuildable byte for byte. Without V2, REPRODUCE keeps "rebuild not demonstrated" | step 8 (optional) |
| U-R5 | **+3 mm pad value** (P-213: not approved): the bundled MJCF `xarm7_g2_1305+.xml` contains the +3 mm distal-pad extension, measured on the UFACTORY STEP file (no licence), and the 85 mm open gap from the G2 user manual. Values, not STEP geometry | (a) ship as is; (b) ship and add a sentence to `BUNDLE_NOTICE.txt`; (c) do not ship the MJCF (then V1 fails: it is a manifest artifact) | (a) or (b). `INFERENCE`: a measured dimension is not a redistribution of the STEP; the user confirms | step 6 |
| U-R6 | **`BUNDLE_NOTICE.txt` text** (in `ARTIFACT_BUNDLE_README.md` §6.3; since 2026-12-23 it names the release version, the modified files and the +3 mm value) | approve; edit | approve. The README stays in the repository and is linked from the release notes | step 6 |
| U-R7 | **Archive format and name** | `rubiknetic-artifacts-<VERSION>.tar.gz`, made by the builder itself; another | as built, with its `.sha256` file | step 6 |
| U-R8 | **`CITATION.cff`** (RELEASE_READINESS D9) | adopt `CITATION_DRAFT.cff` at the root in the tagging commit; edit; skip | adopt after filling title, version and date; remove the superseded `docs/CITATION_DRAFT.cff` | step 4 |
| U-R9 | **Option B** (a reported artifact-skip mode) | `report.py` patch only (not a frozen path); also the `verdict.py` patch (G4 frozen; P-213: not approved) | at most the `report.py` patch; do **not** apply the `verdict.py` patch (it makes PR2 INVALID through `code_problems`; proposal §3 B) | none |
| U-R10 | **What the release reports** | the pilots only (all unscored: D10 2/6; PR2 FAIL 7/10, P-207; PR3 10/10, PASS only under exception V8, accepted on these terms, P-223; PR4 10/10, P-287); or wait for scored G4 | wait for G4's outcome; decide before U-R2. If PR3 records are included, run the bundle dry run on PR3's manifest (step 3) and fill `../REPRODUCE.md` §0.7 | steps 3, 11 |
| U-R11 | **Paper and acknowledgments** (P-213 (3)): GrabCAD creator's name (NOTICE gap L2), acknowledgment wording | – | not needed for the bundle (no GrabCAD material); needed before the paper cites the release | none for the bundle |
| U-R12 | **Who publishes** | the user by hand; the assistant on explicit instruction with the account and repository named | the user | steps 9-12 |

## 2. Order of operations

Each step names its evidence. Stop at the first failure and report it; never work around a refusal of the tool.

| # | Step | Evidence / pass condition |
|---|---|---|
| 0 | No G4 compile, pilot or scored run is writing to the machine when steps 6-8 run (they only read files, but the main tree must be stable) | `pgrep -fa` shows no runner; `free -g` ≥ 5 GB |
| 1 | User decisions U-R1..U-R12 recorded in `docs/DECISION_LOG.md` (main session) | a DECISION_LOG row citing this checklist |
| 2 | `g7-repro-guide` and the parts of `g7-stranger-test` that are still valid, merged into `main` (one branch, `g7-integration`) | `git merge-base --is-ancestor <g7 head> main` |
| 3 | Pick the release commit `REL` on `main`. Check that nothing restricted is tracked: `git ls-files third_party_cad '*.snapshot.*.zip' '*.step' '*.STEP' '*.stp' '*.glb'` prints nothing. Dry run of `tools/build_artifact_bundle.py` with `--manifest-rev $REL --tracked-rev $REL --list` (`PACKAGE_MAINTAINER.md` §1) | empty `ls-files`; exit 0, 35 OK, 8,730,218 bytes, 6 licence files OK (2026-12-23: as stated, against `main` `49cac47f`) |
| 4 | Repository-side text in one commit before the tag: `CITATION.cff` at the root (U-R8); `../REPRODUCE.md` §0.6 gains the bundle step (README §4) and, if PR3 is included, §0.7 is filled; in `PACKAGE_INSTALL.md` the line `**Released: <version>**` replaces the note "Not available yet", and the commit is pushed to `main` (the builder refuses otherwise); README links to `docs/release/ARTIFACT_BUNDLE_README.md` and `THIRD_PARTY_NOTICES.md`; `NOTICE` lines for L1, L2 and L4; the CI comment of L7 | review of the diff; `git apply --check` clean; tests below |
| 5 | Tests of the builder and the installer; the user has approved the notice text (U-R5, U-R6) | the six test files of section 3 pass |
| 6 | Build (`PACKAGE_MAINTAINER.md` §1) from `REL`: `--write --version <VERSION> --out <outside any git tree>` | exit 0; `BUNDLE_MANIFEST.json` lists 42 files; `manifest_sha256` equals `git show $REL:experiments/E8_scored_g2/results/MANIFEST.json \| sha256sum` |
| 7 | Look at the archive (`PACKAGE_MAINTAINER.md` §2) | `sha256sum -c` OK; 43 files; no name with `step`, `glb`, `snapshot`, `m3_hulls` or `Rubiks` |
| 8 | V1 (U-R3) on a fresh clone at `REL`: `tools/install_artifact_bundle.py <archive>`, then the two commands of README §4; V2 if U-R4. Record the log under `experiments/D50_verify_g4/` (new folder) and commit it | installer: 35 of 35, exit 0. V1: integrity holds, NOT PASSED 7/10, `verify_g4 --require-artifacts` exit 0. Any other result stops the release |
| 9 | Tag `REL` (U-R2), annotated, by the user | `git tag -v`/`git show <tag>` |
| 10 | Create the release on the chosen channel (U-R1) with notes that link to `docs/release/ARTIFACT_BUNDLE_README.md` at the tag, state that the bundle is optional, BSD-3-Clause for 34 files and Apache-2.0 for 1, and that PR2 is an unscored pilot (FAIL 7/10) | release page |
| 11 | Upload the archive and its `.sha256` (user, or on explicit instruction) | asset list |
| 12 | Post-release check: download both files from the channel into an empty folder and install them into a fresh clone (`PACKAGE_INSTALL.md`) | same SHA-256 as step 6; 35 of 35 |
| 13 | DECISION_LOG row: tag, release URL, asset SHA-256, V1 (and V2) result; VALIDATION_PLAN G7 status updated by the gate process, not by this checklist | DECISION_LOG row |

## 3. Tests and checks available today

- `tools/test_build_artifact_bundle.py`, `tools/test_install_artifact_bundle.py` and the reviewer's `tools/test_review_package_tools.py`, `_2.py`, `_3.py` and `_4.py`: made-up files only (whole archives included); outside pytest's `testpaths`, run by hand:
  `python -B -m pytest -q -p no:cacheprovider -o addopts= tools/test_build_artifact_bundle.py tools/test_install_artifact_bundle.py tools/test_review_package_tools.py tools/test_review_package_tools_2.py tools/test_review_package_tools_3.py tools/test_review_package_tools_4.py`.
  2026-12-24, WSL Ubuntu-24.04, project venv: 296 passed, 1 skipped (Windows junction), 4 expected failures (explained in the tests), 77 s, 47 MB peak RSS.
- Dry run on the real files, 2026-12-23 (read only, nothing written), `main` `49cac47f`: 35 on the list, 35 OK (8,730,218 bytes), equal in the scored G2 manifest and both pilot manifests,
  6 licence files OK, exit 0, 3.3 s, 29 MB. An earlier dry run (2026-12-22, older tool) is in `../../experiments/D50_verify_g4/artifact_bundle_dryrun/`.
- The licence texts quoted in `ARTIFACT_BUNDLE_README.md` §6.2 and `THIRD_PARTY_NOTICES.md` were compared with `cmp` against the files on disk: byte-identical. On 2026-12-23 both
  licence files were also fetched from the pinned upstream commits: equal.

## 4. Not covered

- `--write` and the installer on the real files; the junction test on Windows.
- A look by a second person at the repairs of K1 to K7 (`REVIEW_PACKAGE_TOOLS_2026-12-23.md`, section C).
- The licence of the meshes in xarm_ros2 (`package.xml` says "TODO"; `ARTIFACT_BUNDLE_README.md` §2.5).
- Whether the slim archive of `../REPRODUCE.md` §0.5 (RELEASE_READINESS D4 (b)) is also released; it is a separate
  decision and a separate asset.

## 5. The `g7-*` branches (looked through on 2027-01-01)

Compared file by file with the state after the freeze (`git merge-base`, `git cherry`, blob hashes); where a file differs, the one here was changed later, and the differences were not read line by line. **Nothing that is still right was missing but one sentence,** which is now in `../REPRODUCE.md` §7.3 (row D35). No branch may be deleted: pages on them are cited by name.

| Branch, head | State | What is not on `main`, and why |
|---|---|---|
| `g7-integration` `b0fa0ac3` | on `main` (P-276) | – |
| `g7-repro-guide` `529a798d` | on `main` | – |
| `g7-package-review` `a11eca3e` | on `main` | – |
| `g7-verify-fixes` `908c511e` | on `main` | – |
| `g7-techreport-update` `a6e3c234` | its content is on `main` through `g7-integration`; superseded | the number check of 2026-12-26 (`verify_rows_p229_p267_2026-12-26.py` and its output), replaced by `verify_rows_p229_p275_2026-12-27.py` |
| `g7-stranger-test` `f716ed50` | what still holds is on `main` through `g7-integration`; the rest is superseded | ten working pages and one draft patch with its builder, 2026-12-22 to 24: questions to the user that have been answered since (P-219 to P-312), merge rehearsals of merges that are done, limits that now stand in the pre-registration §12. Kept as history: the log, D45, D62 and the freeze texts cite some of them on this branch |
