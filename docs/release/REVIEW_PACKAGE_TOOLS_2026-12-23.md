# Independent review of the release package tools (`74cec067`)

2026-12-23. The reviewer is an AI assistant that did not write the tools. Read: builder, installer, file list, how-to, package README, checklist, tests. No archive was
made from the real files; nothing under `third_party_cad/` was changed; no MuJoCo; nothing of the running round 3 was opened. This is not legal advice.

## 1. Result

- **The 35 real files are clean and correct today.** The builder cannot pack another file or another version by accident.
- **The installer writes nothing wrong and overwrites nothing.** One way out of the clone exists on Windows, and only if the owner has made a folder junction there.
- **Main gaps:** the search for private names is weaker than its description; a full disk is reported wrongly; the notice text leaves things out; a stranger
  cannot follow the page alone.

## 2. Tests (`FACT`, WSL, made-up files only)

| File | Result |
|---|---|
| `tools/test_build_artifact_bundle.py` + `tools/test_install_artifact_bundle.py` (author) | **78 passed**, 0 failed |
| `tools/test_review_package_tools.py` (mine, new) | **23 passed, 15 expected failures** (six findings: P1, P2, P3, I1, I2, I3). Each was also run with `--runxfail` and fails at its own check |

The junction case (I4) needs Windows and was run once by hand with made-up files; it is not in the test file.

## 3. Can the builder pack something it should not?

**Wrong file or version: no.** The list names each file; list, scored manifest and both pilot manifests must agree; two exchanged files are refused; the bytes that were
checked are the bytes that are packed.
**STEP and GrabCAD: no.** All 11 such files on the maintainer's disk are in the tool's list of forbidden contents (compared by SHA-256), and none of the 35 is.
**Owner names, file times, archive header:** none (author's test, and read in the code). The only time is that of the release commit, which is public.

**The 35 real files, headers and text read (read-only):**

| Files | What stands in them |
|---|---|
| 7 `g2_meshes` STL, 8 of 9 Menagerie STL | empty header |
| Menagerie `end_tool.stl` | `dilos link7 - ` and the Chinese word for "copy" (GBK bytes `B8 B1 B1 BE`) |
| 8 xarm_ros2 STL | `solid 1305xarm7_P01-95`, `…_P02` to `…_P07`, `solid 1305Xarm6-P07` (part names) |
| 8 OBJ | the comment `# mm_gid 0` and the group name `mmGroup0` |
| XML | a comment with script name, sources, licence and changes |
| calibration JSON, `.npz` | numbers only; the table's inner times are 1980-01-01 |

**No user name, local path, computer name, e-mail address or author field.** All STL files have the exact length and empty attribute bytes, so nothing is appended. The odd strings
are in the unchanged upstream files, which are public already.

**Findings:**

- **P1 (medium). The search for private names is weak** (`leak()`). It looks for the login name of the shell only, and not at all in a file with a zero byte, so in no mesh. In WSL
  that login is not the Windows user name, the git name or the e-mail address. *It does no harm today,* because the contents are fixed by checksum and were read above. It matters for the
  next list of files. The text "a file that contains a local path or the name of the user who builds" promises more.
- **P2 (low).** Not recognised as local paths: `D:/…`, `C:/dev/…`, `E:\…`, `\\server\share`, `/root/…`, UTF-16 text, and anything inside the packed table.
- **P3 (low).** `--write` accepts `--manifest <any file>` and then compares with no committed manifest. A list with a wrong checksum could be packed; the installer would refuse it.
  Allow `--manifest` for dry runs only.

## 4. Can the installer do harm?

**Refused, nothing written:** other upper and lower case, backslashes, a dot, blank or `:x` at the end, double slashes, `./`, drive and network names, absolute names, `..` also in an extended
(pax) header, hard and soft links, devices, unknown or repeated files. 400 archives with damaged headers: no wrong write and no Python error. It never overwrites.

- **I4 (medium, Windows). A folder junction is followed.** `FACT` (Windows, Python 3.14.7): with `clone\third_party_cad` as a junction, `state()` says `missing`, the file is written into the other folder,
  and the check then says `ok`. The code says that a link anywhere on the way counts as `differs`; `is_symlink()` does not see junctions. An archive cannot create one, so
  only the owner's own set-up is concerned. *Fix:* compare `p.resolve()` with the clone, which also works in Python 3.10.
- **I1 (medium). A full disk is reported wrongly.** After 4 of 39 files the program ends with a Python error and exit code 1. The help says that 1 means "nothing installed". Running it again
  repairs it, but nobody says so.
- **I2 (low).** `--check` says 35 of 35 and exit 0 although a licence text beside the files is missing.
- **I3 (low).** Paths in the clone's own list are not checked. The clone is trusted, so this is a second line of defence only.

**Success with a wrong or missing file among the 35:** not found.

## 5. Checksums

`FACT`: all 35 files on disk and the 4 licence files have the listed size and SHA-256. The 35 values are equal, 35 of 35, in every committed manifest I compared (`main`):

- **scored G2 run:** `experiments/E8_scored_g2/results/MANIFEST.json` (run commit `a3e4c983`; changed by one commit only, `8fe341bc`, which recorded the result; SHA-256 `098a4635…`);
- G4 pilots: `E9_scored_g4/pilot_d10/run/results/` and `E9_scored_g4/pilot_r2/run/results/`;
- `E8_scored_g2/pilot2_rev2`, `pilot3_rev3`, `pilot4_magnets`, `smoke_3_kill_resume`; `D24_b0_stress_map/results` and `followup/results`. Round 3 was left out.

The single G2 trial records do not repeat these checksums; the manifest is the only place. No scored G4 record exists yet.
The 25 upstream files have the git ids that GitHub shows at the two pinned commits: 25 of 25.

## 6. Licences: what the sources show (accessed 2026-12-23)

| Source | What it shows |
|---|---|
| https://github.com/google-deepmind/mujoco_menagerie at `370c4396…`, `ufactory_xarm7/LICENSE` and `README.md` | BSD-3-Clause text, "Copyright (c) 2018, UFACTORY Inc.", equal to our copy. The README says: "This model is released under a BSD-3-Clause License", derived from UFACTORY's `xarm_ros` |
| https://github.com/xArm-Developer/xarm_ros2 at `ac736c92…`, `LICENSE` | the same licence text, equal to our copy; GitHub labels the repository BSD-3-Clause. It is the only licence file in the tree |
| same, `xarm_description/package.xml` | `<license>TODO: License declaration</license>`; description also "TODO" |
| same, `ReadMe.md` | no line with "licence", "copyright" or "BSD" |
| https://www.ufactory.cc/download/ | offers "3D With Fingers" and "3D Without Fingers"; footer "Copyright @ 2026 Ufactory All Rights Reserved."; no licence text for these files on the page |
| `build_model.py`, lines 81-84 | the 3 mm are described as measured on that STEP file |

The sources do **not** say whether the root licence covers the meshes, or whether the 3 mm may be published. The author marks both as open; that is correct.

**The notice text (`BUNDLE_NOTICE.txt`).** File counts (9, 16, 7, 2, 1), sources, copyright holder, licence paths and "unchanged" are correct. The 9 files are marked as modified. Missing:

- **N1 (medium).** `TODO` in `package.xml` is told in the README of the repository, not to the person who holds the package. One sentence of fact would do.
- **N2 (low).** *What* was changed in the 9 files is told only for two lengths. Missing: seven meshes converted from `.dae` to `.stl`; the model with other force limits, arm meshes, joints and added
  points (its own header says so); the JSON is computed.
- **N3 (low).** "Two lengths … come from UFACTORY documents": the model's header also names a third value, the 10-50 N grip range. Say "among them".
- **N4 (low).** The two upstream commits stand in `BUNDLE_MANIFEST.json`, not in the notice.

## 7. Can a stranger follow the how-to?

**The maintainer: yes, with one gap. A stranger: no.** `PACKAGE_HOWTO.md` is written for the owner; the stranger's part is section 4 of it.

- **H1 (medium).** No line says how to get a copy at the tag (`git clone …`, `git checkout v0.1.0`), where the release page is, or what "a fresh public copy" means.
- **H2 (medium).** Section 1 works only after the branch is merged. The tools are not on `main` today; only the checklist says so.
- **H3 (low).** `--check` in an empty copy prints 35 file names and ends with exit code 2. I ran it: correct, but it looks like an error. The page should say that this is expected.
- **H4 (low).** `python3` often does not exist on Windows (`py`); the page names no Windows command. `verify_g2.py` needs the project's Python set-up, which is not mentioned there.
- **H5 (low).** The commands hold the owner's folder names (`/mnt/c/dev/Rubiknetic`, `~/.venvs/rubiknetic`). No personal name.

*Proposal:* a page of its own for the reader, ten lines: what it is, clone, download, install, what you see, what to do if it fails.

## 8. What to change

1. **Before a package is built:** N1-N4 in the notice (its text is inside the archive); H2; P3.
2. **Before it is published:** I1, I4, H1, H3; then one trial with the real package in a fresh clone, as the checklist plans.
3. **When convenient:** P1, P2 (or describe the search as it is), I2, I3, H4, H5.

The user's decisions of the checklist (release channel, the 3 mm value, the notice text) stay open.

**Not checked:** an archive from the real files and its size; whether the 9 modified files and the table can be made again; the G2 user manual (85 mm, 10-50 N); publishing on GitHub; the full
`verify_g2.py`; macOS; `THIRD_PARTY_NOTICES.md` line by line.

**READY WITH CHANGES**
