# The package with the robot model and the magnet table: what you do

**Status 2026-12-23: tools ready, nothing built, nothing published.** The real files were only listed and checked (35 of 35 correct). Your yes to the
points at the end comes first. Details and licence texts: [`ARTIFACT_BUNDLE_README.md`](ARTIFACT_BUNDLE_README.md); whole release: [`G7_RELEASE_CHECKLIST.md`](G7_RELEASE_CHECKLIST.md).

**What it is.** 35 files (8.7 MB before packing) that the public copy lacks: 34 for the robot model, 1 table for the magnets. They become a download on the release page. They are
never committed.

## 1. Build (WSL, before the version tag is published)

```bash
cd /mnt/c/dev/Rubiknetic && git status --short --untracked-files=no      # must print nothing
V=v0.1.0; REL=$(git rev-parse HEAD); OUT=~/rubiknetic_release; PY=~/.venvs/rubiknetic/bin/python    # HEAD = the commit that gets the tag
$PY -B tools/build_artifact_bundle.py --manifest-rev $REL --tracked-rev $REL --list                              # only looks
$PY -B tools/build_artifact_bundle.py --manifest-rev $REL --tracked-rev $REL --write --version $V --out $OUT     # builds
```

- The first command must end with `OK: 35 (8,730,218 bytes)` near the top and `DRY RUN` at the bottom.
- `REFUSED` means: stop, and pass the message on. Never change the list or a file to get past it.

## 2. Look at it before you publish

```bash
cd $OUT && sha256sum -c rubiknetic-artifacts-$V.tar.gz.sha256            # OK
tar -tzvf rubiknetic-artifacts-$V.tar.gz                                 # 43 lines, owner 0/0, no name of yours
tar -xzOf rubiknetic-artifacts-$V.tar.gz rubiknetic-artifacts-$V/BUNDLE_NOTICE.txt     # the text everybody will see
```

- In the list: only `third_party_cad/robot/…`, one `.npz` table, four `LICENSE` files and four notes at the top. Nothing named `step`, `glb`, `Rubiks` or `snapshot`.
- Try it like a stranger: make a fresh public copy at that commit and do section 4 there. **Publish only if this works.**

## 3. Attach it to the release (your GitHub account)

1. On the repository page: *Releases*, *Draft a new release*, new tag `v0.1.0` on exactly that commit.
2. Drag **both** files into the box for attachments: the `.tar.gz` and the `.tar.gz.sha256`.
3. Put this into the text: "Optional download: robot model (BSD-3-Clause, Copyright (c) 2018, UFACTORY Inc., partly modified by us) and magnet table (Apache-2.0). Install with
   `python3 tools/install_artifact_bundle.py <file>`." Add the SHA-256 line.
4. *Save draft*, read it once more, then *Publish*.

## 4. Check it afterwards (this is also what a stranger does)

Download both files from the release page into an empty folder. In a fresh public copy at the tag:

```bash
python3 tools/install_artifact_bundle.py --check                         # says: 0 of 35 there
python3 tools/install_artifact_bundle.py /path/to/rubiknetic-artifacts-v0.1.0.tar.gz     # says: 35 of 35 there and correct
git status --short                                                       # prints nothing
```

The installer never overwrites a file. If one differs, it installs nothing and names it. Last, the full check of the G2 results: `tools/verify_g2.py`, without `--no-artifacts`. It loads
MuJoCo, so not while a run is going on.

**If something is wrong after publishing:** delete the two attachments, do not replace them silently, and publish a new version number.

## 5. Your decisions first

| # | Question | Recommendation |
|---|---|---|
| 1 | Publish these files as an attachment on GitHub (U-R1)? | yes; an archive with a DOI only if the paper needs it |
| 2 | One length in our robot model, +3 mm on the finger pads, was measured on a UFACTORY drawing file that has **no licence**. Ship the number (U-R5)? | yes; the note in the package says so. The drawing itself is refused by the tool |
| 3 | Is the text of `BUNDLE_NOTICE.txt` right (U-R6)? | yes |
| 4 | May the package be tried in a fresh public copy before publishing (U-R3)? | yes |
| 5 | Version name (U-R2) | `v0.1.0`, once G4 has an outcome |
