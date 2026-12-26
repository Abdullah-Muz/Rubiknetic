# The package with the robot model and the magnet table: for the maintainer

**Status 2026-12-24: tools ready, nothing built, nothing published.** The real files were only listed and checked (35 of 35 correct). For readers there is
[`PACKAGE_INSTALL.md`](PACKAGE_INSTALL.md). Details: [`ARTIFACT_BUNDLE_README.md`](ARTIFACT_BUNDLE_README.md); the whole release: [`G7_RELEASE_CHECKLIST.md`](G7_RELEASE_CHECKLIST.md).

**What it is.** 35 files (8.7 MB before packing) that the public repository lacks: 34 for the robot model, 1 table for the magnets. They become a download on the release page and are never committed.

**Before you start:** branch `g7-repro-guide` is merged into `main` (the tools are not there today), no simulation is running, and the points of section 5 are decided. **Then change
[`PACKAGE_INSTALL.md`](PACKAGE_INSTALL.md):** take the whole note "Not available yet" out and put this line in its place, alone on its line, with the version of the release:

```
**Released: v0.1.0**
```

Commit that and **push it to `main`; this commit gets the tag.** The builder refuses while the line is missing, names another version, or any sentence of the note is left. From this push until section 3 is done the page promises a download that is
not there yet, so do sections 1 to 3 in one go.

## 1. Build (WSL, before the version tag is published)

```bash
cd <your main folder> && git status --short --untracked-files=no         # must print nothing
git fetch origin && git status -sb | head -1                             # must say: ## main...origin/main (nothing behind it)
V=v0.1.0; REL=$(git rev-parse HEAD); OUT=~/rubiknetic_release            # HEAD = the commit that gets the tag
PY=<Python of the project>                                               # any Python 3.10 or newer works
look() { $PY -B tools/build_artifact_bundle.py --manifest-rev $REL --tracked-rev $REL --refuse-name "<Windows login>" --refuse-name "<first and family name>" "$@"; }
look --list                                                              # only looks
look --write --version $V --out $OUT                                     # builds, or says what is missing
```

- `look --list` must print `OK: 35 (8,730,218 bytes)` near the top and `DRY RUN` at the end.
- **Private names.** The tool looks for local paths, the login, the computer name and the git names in every file. It cannot know other names: give each with its own `--refuse-name`. At least one is
  required, and the texts in `<...>` have to be replaced. They are neither shown nor stored in the package. `NOT SEARCHED FOR` tells you what the tool could not do; with a very short name it asks you to look yourself first.
- **Licence points.** The tool prints two open points and stops. Only if you have decided (section 5, questions 2 and 4) to publish all the same, add `--licence-entry-open-accepted`. The package says in
  any case that the points are open.
- **Git has to know you.** If the first command says `NOT SEARCHED FOR: the git name`, set `git config user.name` and `git config user.email` in WSL. Names in old commits do not replace them.
- `NOT READY for --write` names what is still wrong with the reader's page or with the commit: the package is made only from the commit that is checked out, and `origin/main` must hold it.
- `NOT KNOWN: whether the Windows login is among the names` comes every time in WSL. Compare it with what you typed; the login is the name of your folder under `C:\Users`.
- Write every switch out in full, and leave `--repo` away.
- `REFUSED` means: stop, and pass the message on. Never change the list or a file to get past it.

**What the name search cannot see:** a name nobody gave it; a part of a name inside a longer word or under four letters; exchanged letters (ue for ü); letters outside a-z written as escapes in JSON or XML, or in
encodings other than UTF-8, Latin-1 and UTF-16; packed content that does not stand at the beginning of a file; text inside pictures. Today's 35 files were read by a reviewer, and their content is fixed by checksum.

**What the other checks cannot see:** whether `origin/main` is up to date (they use no network and believe this copy, hence `git fetch`); a remark such as "not yet available" in other words on a page that also has the line `Released` (whoever writes that line answers for the page);
whether the Windows login was really among the names; and a change of the tool itself, which can remove every check.

## 2. Look at it before you publish

```bash
cd $OUT && sha256sum -c rubiknetic-artifacts-$V.tar.gz.sha256            # OK
tar -tzvf rubiknetic-artifacts-$V.tar.gz                                 # 43 lines, owner 0/0, no name of yours
tar -xzOf rubiknetic-artifacts-$V.tar.gz rubiknetic-artifacts-$V/BUNDLE_NOTICE.txt     # the text everybody will see
```

- In the list: only `third_party_cad/robot/…`, one `.npz` table, four `LICENSE` files and four notes at the top. Nothing named `step`, `glb`, `Rubiks` or `snapshot`.
- **Try it like a stranger:** follow [`PACKAGE_INSTALL.md`](PACKAGE_INSTALL.md) in an empty folder, with your two files instead of the download, and with `git checkout <the commit>` instead of the tag.
  Publish only if this works.

## 3. Attach it to the release (your GitHub account)

1. On the repository page: *Releases*, *Draft a new release*, new tag `v0.1.0` on exactly that commit.
2. Drag **both** files into the box for attachments: the `.tar.gz` and the `.tar.gz.sha256`.
3. Text: "Optional download: robot model and magnet table (35 files). Sources, licence texts and our changes are in BUNDLE_NOTICE.txt inside. How to install: docs/release/PACKAGE_INSTALL.md." Add the SHA-256 line.
4. *Save draft*, read it once more, then *Publish*.

## 4. Afterwards

Follow `PACKAGE_INSTALL.md` once more from the first line, now with the real download. **If something is wrong:** delete the two attachments, do not replace them silently, and publish a new version number.

## 5. Your decisions first (none of them has been made)

| # | Question | Recommendation |
|---|---|---|
| 1 | Publish these files as an attachment on GitHub (U-R1)? | yes; an archive with a DOI only if the paper needs it |
| 2 | One length in our robot model, +3 mm on the finger pads, was measured on a UFACTORY drawing file for which we found no licence. Ship the number (U-R5)? | possible, because the notice says where it comes from; the drawing itself is refused by the tool. The tool counts this as an open point. **Not decided today** |
| 3 | Is the text of `BUNDLE_NOTICE.txt` right (U-R6)? | yes |
| 4 | 25 of the 35 files depend on a UFACTORY package whose licence entry says "TODO" (16 unchanged meshes, 7 converted ones, our robot model and its calibration). Publish all the same, or ask first? | ask first: [`QUESTION_TO_UFACTORY_DRAFT.md`](QUESTION_TO_UFACTORY_DRAFT.md). Whether to wait for the answer is your choice. **Not decided today** |
| 5 | May the package be tried in a fresh copy before publishing (U-R3)? | yes |
| 6 | Version name (U-R2) | `v0.1.0`, once G4 has an outcome |
