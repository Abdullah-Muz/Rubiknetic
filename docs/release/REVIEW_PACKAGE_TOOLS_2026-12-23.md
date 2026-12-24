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

---

# Addendum: closing review of the repairs (`d2d48e10..431812ee`), 2026-12-23

Same reviewer, same limits: made-up files, no real archive, nothing published, nobody contacted, no MuJoCo, nothing of round 3 opened. Private names are not repeated here.

## A1. Result

**READY WITH CHANGES for a real build.** All findings of the first part are closed. Today's 35 files are clean, the notice is now complete and correct, and the installer did well on
a full walk. Two things should change first, because they concern what the archive says or how it fails: the name search builds even when it knows no name (Q1), and the
open licence entry is not said by the builder nor in `BUNDLE_MANIFEST.json` (L1, L2).

## A2. Tests (`FACT`, WSL, made-up files)

| Files | Result |
|---|---|
| the three files of `tools/` (author's two and my first) | **127 passed, 1 skipped, 1 expected failure**: as the author says. The skipped one is the Windows junction |
| `tools/test_review_package_tools_2.py` (new) | **7 passed, 22 expected failures**, each checked with `--runxfail` |
| junction case, run by hand on Windows (Python 3.14.7) | closed: `differs`, nothing written outside |
| dry run on the real files (`main` `49cac47f`), Windows login given as `--refuse-name` | 35 of 35, 8,730,218 bytes, 6 licence files OK, nothing written |

## A3. The 15 cases

14 hold now without a changed assertion. The 15th (full disk) was solved in another way: the run removes what it wrote and ends with code 3. That is better than what I had asked for.
**Can this clean-up harm a file that was there before?**

| Situation | Result |
|---|---|
| full disk or Ctrl-C in a second run over a half filled copy | files, times and even empty folders of the owner stay as they were; the next run finishes |
| crash or power cut | no clean-up happens. The next run stops and names the half-written file; it does not touch it |
| file changed or replaced *while* the installer runs | **J2 (low):** the clean-up removes by name, so a file that the owner put there in these seconds is lost |
| two installs at once | **J1 (low):** the second reports 35 of 35, then the first one stops and removes the files that the second had counted. The copy is left with gaps after a "success" |

`install_artifact_bundle.py:170-177`. *Fix for both:* if a file is already there with the right content, go on; before removing, compare the content with what was written.
**So: a file that was there before the start is never removed or changed.** The sentence "never overwrites or deletes a file of yours" is true apart from J2.

## A4. Privacy: ways around the search

**The real files, checked more strictly than the tool does it** (every part of every private name known here, without word borders, also as UTF-16 and inside the table; more path forms):
**0 finds in 39 files.** The contents are fixed by checksum, so a build today cannot leak through them. Archive owners and times are neutral. A found name is never shown.

The gaps concern the next list of files, and the claim that the tool stops when in doubt:

- **Q1 (medium). It does not fail closed** (`build_artifact_bundle.py:194`, `:201`, `:455`). If login, computer name and git names cannot be read, it searches for **0** names and builds. A build without
  `--refuse-name` does not say that the Windows login was not searched for. *Fix:* `--write` needs at least one `--refuse-name`, and refuses if login or git name is unknown.
- **Q2 (medium).** An automatic name of fewer than four letters is left out without a word (`:207`). A short `--refuse-name` is refused, which is right.
- **Q3 (medium).** First name or family name alone is not found, only both together (`:210`).
- **Q4 (low).** Names with letters outside a-z: other letter case, Latin-1 and UTF-16 are missed.
- **Q5 (low).** A digit or letter directly beside the name hides it.
- **Q6 (low).** Gzip content and a zip inside a zip are passed without a word. Compressed text in pictures would be too (by reading); the list has no picture.
- **Q7 (low).** Times and owner numbers inside an `.npz` are not looked at. In the real table they are neutral (1980, none).
- **Q8 (low).** `/users/…` in small letters, `/media/…`, `/Volumes/…`, `/c/dev/…`, `C:\name` are not known as local paths (`:89`).

## A5. Licences: what the sources show (accessed 2026-12-23)

- **The notice covers all 35 files** (25 unchanged, 9 modified, 1 own), names every modified file, both commits and the open entry. Findings N1-N4 are closed.
- **The list of changes is right.** I compared the generated model with Menagerie's `xarm7.xml` at the pinned commit, element by element: every difference is in the notice. The conversion report
  confirms 159 fragments and 300 faces for `base_link_g2.stl` and none for the other six.
- `package.xml` on branch `humble` still says `TODO: License declaration`. The root `LICENSE` is the only licence file in the tree.
- **No STEP or GrabCAD material is included.** Whether the 25 files that depend on `xarm_description` (16 unchanged, 7 converted, the model with its calibration) and the 3 mm may be passed on is
  **not answered by the sources**. That is a decision of the user.
- **L1 (medium). The builder does not stop for this and does not mention it.** It is said only in the notice inside the archive and in row 4 of the maintainer's page, which speaks of 16 files, not 25. *Fix:* a
  switch such as `--licence-entry-open-accepted`, without which `--write` refuses and prints the point.
- **L2 (low).** `BUNDLE_MANIFEST.json` in the archive gives plain "BSD-3-Clause" for these groups (`:106` ff.), without the open point.

## A6. The reader's page, walked with a made-up package

Steps 3 to 5 work word for word in WSL with the system's `python3`: 0 of 35, then 35 of 35, then an empty `git status`. The messages for a foreign file and a damaged download are those of the
table. A download that the browser renamed to `… (1).gz` works too. **A stranger can follow the page**, with two repairs:

- **W1 (medium, before the tag).** The page says "Not available yet … no release and no download today". Nothing reminds the maintainer to remove this before tagging, so readers of the release would see it.
- **W2 (low).** "About 5 GB": the tracked files are 3.0 GB and the packed history 2.0 GB here, so 5 GB is the bare minimum. Say 6 GB.

Not walked: step 1 and 2 (no release exists) and the PowerShell line.

## A7. The question to UFACTORY

Accurate: the quoted entry, the branch, the root licence and both folder names are right today. It holds no name, address, project name or link. The remark that the posting account is visible is correct.
It has not been posted, and I contacted nobody.

## A8. Order

1. **Before a real build:** Q1, L1, L2.
2. **Before the tag:** W1, W2, Q2, Q3.
3. **When convenient:** J1, J2, Q4-Q8.

**Not checked:** a real archive and its size; the PowerShell line; an install into a real copy; macOS; rebuilding the 10 files made by the project; the G2 manual; `verify_g2.py`; real parallel processes
(J1 was shown inside one process).

**READY WITH CHANGES**

---

# Check of the last repairs (`d8e84e85..4a1dd3fa`), 2026-12-23

Same reviewer. Made-up files and names only; no package of the real files, nothing published, nobody contacted, nothing repaired, nothing of round 3 opened. The licence
points and the publication are decisions of the user; nothing here decides them. Labels: `FACT` (run or read), `INFERENCE`, `ASSUMPTION`, `PROPOSAL`.

## B1. Result

**READY for a real build of today's 35 files once the user's decisions are made, if the manual is followed in a clean shell.** `FACT`: the 35 contents are fixed by checksum and
were searched more strictly than the tool does it (A4); the manual was walked command by command (B6).
**The two rules "fails closed" and "cannot be gone around" are not fully met.** Five small gaps (G1, G2, N1, N2, N3) should be closed first; each needs a few lines (`PROPOSAL`).

## B2. Tests (`FACT`, WSL)

| Files | Result |
|---|---|
| the four older files | **178 passed, 1 skipped, 1 expected failure**, as the author says |
| `tools/test_review_package_tools_3.py` (new, 40 cases, run in three parts) | **21 passed, 19 expected failures**; each of the 19 was also run with `--runxfail` |

## B3. Findings of the closing review

| Finding | State |
|---|---|
| J1 two installs | **closed** for the reported case. A gap stays and is stated by the author: the first run fails for another reason (full disk) after the second one has reported success |
| J2 file exchanged meanwhile | **closed**; small remainders I5, I6 |
| Q1 fails closed | **partly**: without `--refuse-name`, or with an unknown login or computer name, nothing is written. N1, N2, N3 stay |
| Q2, Q3, Q5, Q6, Q8 | **closed** |
| Q4 letters and encodings | **closed** for UTF-8, Latin-1, UTF-16, all letter cases (25 ways inside a mesh). N4 stays |
| Q7 times and owners in the table | **closed**; remainder N5 |
| L1, L2 licence points | **closed**: refused without the switch, printed every time, stated in the archive's manifest. Ways around: G1-G3 |
| W1 reader's page | **closed** for the present wording; G4 stays |

## B4. Can the licence point or the reader's page be gone around?

**No** (`FACT`): other switches, a variable named like the switch, an edited list file, a dry run with or without `--json`. A dry run never writes an archive.
**Yes:**

- **G1 (medium, `FACT`).** Switches can be shortened: `--lic` is accepted as the owner's decision. *`PROPOSAL`:* `allow_abbrev=False`.
- **G2 (medium, `FACT`).** With `GIT_DIR` set in the shell, every question to git goes to another repository: page, manifests, licence, names, time. The builder then wrote a (made-up) archive although the
  page of its own repository held the note. No switch shows it. *`PROPOSAL`:* remove all `GIT_*` variables before calling git (`git_bytes`, line 160).
- **G3 (low, `FACT`).** `--repo` may be any repository; the same effect, but visible in the command. *`PROPOSAL`:* not with `--write`.
- **G4 (low, `FACT`).** The note is found in one spelling only. Small letters, a line break or a bold word inside it, or removing only the first of its sentences ("There is no release and no download today" stays) let the
  build pass.

`INFERENCE`: somebody who edits the tool itself can remove every check. The manual's `git status` line guards against doing so by accident.

## B5. Names

- **N1 (medium, `FACT`).** `--refuse-name "<Windows login>"`, the place holder of the manual left as it is, counts as a name. With both place holders the build stops, but by luck: the word "name" stands in the notice.
  *`PROPOSAL`:* refuse `<` and `>` in a name.
- **N2 (medium, `FACT`).** The login comes from the variables `LOGNAME`, `USER`, `LNAME`, `USERNAME`, if one is set (line 244). With another value the real login is neither searched for nor reported.
  *`PROPOSAL`:* ask `pwd` as well.
- **N3 (medium, `FACT`).** Names of old commits count as "the git name" (lines 255-256). If the person who builds has no `user.name`, nothing is said.
- **N4 (low, `FACT`).** Missed: letters written as escapes (`ö` in JSON, `&#246;` in XML) and other encodings (cp1251). Only names with letters outside a-z are concerned.
- **N5 (low, `FACT`).** A zip member that the index does not name, and the time in a member's own header, are not looked at.

`FACT`: a found name is not shown. `ASSUMPTION`: the names given with `--refuse-name` are the right ones; the tool cannot know.

## B6. The installer's clean-up, and the manual

**Can it remove or overwrite a file it did not make?** Overwrite: no (`FACT`). A file that was there before the start: no (`FACT`). For files that appear *while* it runs:

- **I5 (low, `FACT`).** A file counts as its own if it is a beginning of the right content. So an empty file, put in the place of an installed one, is removed.
- **I6 (low, `FACT`).** The clean-up does not look for links on the way again (line 182). If a folder is exchanged for a link in these seconds, an equal file at the other end is removed, outside the clone.
- **I7 (low, `FACT`).** A second Ctrl-C ends the clean-up; the files that stay are not named. The next run finds the finished ones correct.

**Links and junctions.** `FACT`: a junction that is there before the start is recognised (Windows, Python 3.14.7, run again today). **Still needs a real test:** a whole installation in PowerShell; a junction made during the
run; a clone in a cloud folder (OneDrive), on a mapped or `subst` drive, or reached by a short 8.3 name. `INFERENCE`: these could make the comparison in `stays_inside()` fail, which refuses and harms nothing.

**`PACKAGE_MAINTAINER.md`, command by command.** `FACT`: with a made-up project all commands of sections 1 and 2 do what the page says: 35 OK, `DRY RUN`, the stop without the licence switch, the archive with it, `OK`, 43 lines,
owner 0/0, the notice. On the real files the first command gives 35 of 35 (8,730,218 bytes) and nothing under "NOT SEARCHED FOR". Two differences:

- **M1 (low, `FACT`).** The tool's introduction says that a dry run tells what is missing. It does not mention the reader's page; the owner learns it only at `--write`.
- **M2 (low, `FACT`).** The tool calls the 3 mm value an open point. Row 2 of section 5 recommends "yes" and, unlike row 4, does not say that it is not decided.

## B7. Not checked

A package of the real files; PowerShell; the cases named under "real test"; macOS; real parallel processes; step 3 of the manual (GitHub); the licence question itself.

**READY for these 35 files after the user's decisions; close G1, G2, N1, N2 and N3 first (`PROPOSAL`).**

---

# Check of the repairs after B1 to B6 (`2e34234a..e3215615`), 2026-12-24

Another reader, also an AI assistant, who wrote none of the tools. Made-up files and names in all tests; no package of the real files, nothing published, nobody contacted,
nothing repaired. The licence points and the publication are decisions of the project owner; none of them has been made, and nothing here decides them. `FACT` unless marked.

## C1. Result

**All findings that were to be closed are closed: G1 to G4, N1 to N3, N5, I5 to I7, M1, M2.** N4 stays as a limit that the tool and the manual state.
**READY for these 35 files after the owner's decisions,** as before. Seven small gaps remain; K5 and K1 are the ones worth closing first (`PROPOSAL`).

## C2. New findings

| No. | Severity | Finding | Repair (`PROPOSAL`) |
|---|---|---|---|
| **K1** | Low | Git can hand out a replacement for an object (`refs/replace`). With one for the reader's page the build passes, although everybody else gets the page with its note. This repository has no such entry today | call git with `--no-replace-objects` |
| **K2** | Low | The note is not found if a link or an invisible sign stands inside it, or as "Not yet available" | look for a positive line instead, such as "Released: v0.1.0" |
| **K3** | Low | `--tracked-rev` may name an older commit whose page has no note. The build passes and does not say that this is not the present commit. The switch is visible in the command, and the manual uses the present commit | say it, or refuse it with `--write` |
| **K4** | Low | A place holder in git's own settings ("Firstname Lastname") counts as the name of the person who builds. "Your Name" is refused only by luck, because the word "name" stands in the notice | the list of place holders for git's names too |
| **K5** | Low to medium | One `--refuse-name` is enough. Whoever gives only the own name is no longer told that the Windows login was not searched for. Paths such as `C:\Users\…` are found all the same | always print the sentence about other user names |
| **K6** | Low | A computer name with a domain is searched for only as a whole; its first part alone is not found | search for the first part too |
| **K7** | Low | Place holders are known in their exact words only: `Windows-Login`, `your login` and `[Windows login]` count as names | compare without punctuation; refuse any name with "login" |

## C3. The two stops

- **Licence stop:** no way around found. Tried: shortened, differently written and `=no` forms of the switch, a variable, an edited list, a dry run, another repository.
- **"Not available yet":** K1, K2 and K3. Closed: seven `GIT_*` variables, another work tree in the repository's own settings, other letters, line breaks, bold, HTML signs and comments, a remaining sentence.
- `INFERENCE`: whoever edits the tool can remove every check. Only the first command of the manual guards against doing that by accident.

## C4. Names: does it fail closed?

**Yes, in every setup tried.** Nothing is written if the login, the computer name, git's name or e-mail address, or git itself is missing; with another home folder; as administrator; with `localhost`; with an
empty or useless `--refuse-name`. The exceptions are wrong names that look right (K4, K7).
Dry runs on this computer: WSL; WSL with an empty environment; WSL with `GIT_DIR` set elsewhere; Windows Python 3.14.7. All four searched for the same kinds of names. A worktree that git in WSL cannot read is refused.

## C5. The two pages against the programs

- **Maintainer's page:** the first command of section 1 was run on the real files and prints what the page says. The other commands of sections 1 and 2 were compared with the code and with the tests on made-up files: no contradiction. M1 and M2 are closed: the dry run names
  the reader's page, and both open points are marked "Not decided today".
- **Reader's page:** the messages in the table are those of the program. `--check` also lists missing licence files; the page speaks of 35 names only (harmless).

## C6. Dry run on the 35 real files

35 of 35, 8,730,218 bytes, six licence files OK, no private name and no local path found. It says `NOT READY for --write`, because the reader's page still holds its note. Nothing was written.

## C7. Tests (WSL)

| Files | Result |
|---|---|
| `tools/test_review_package_tools_4.py` (new) | **32 passed, 11 expected failures** (K1 one, K2 three, K3 to K6 one each, K7 three), each looked at with `--runxfail` |
| the author's two and the three older review files | 229 passed, 1 skipped (Windows junction), 4 expected failures (three N4, one I1 solved in another way) |

**Not checked:** a package of the real files, the junction case on Windows, a whole installation in PowerShell, step 3 of the manual (GitHub), macOS, the licence question itself.
