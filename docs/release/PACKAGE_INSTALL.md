# Installing the robot model and the magnet table

> **Not available yet (2026-12-23).** There is no release and no download today. This page describes how it will work for release `v0.1.0`.

The repository lacks 35 files that the robot simulations need: the model of the robot arms and one table for the magnets. They are a separate download, because most of them come from other projects.
**You do not need them to check our committed results.** You need `git`, about 5 GB of disk space, and Python 3.10 or newer. Nothing else has to be installed.

## Steps

**1. Get the repository at the release** (about 2 GB):

```bash
git clone https://github.com/Abdullah-Muz/Rubiknetic.git
cd Rubiknetic
git checkout v0.1.0
```

Git then says "detached HEAD". That is normal.

**2. Download two files** from https://github.com/Abdullah-Muz/Rubiknetic/releases/tag/v0.1.0 into one folder, for example `Downloads`:
`rubiknetic-artifacts-v0.1.0.tar.gz` and `rubiknetic-artifacts-v0.1.0.tar.gz.sha256`. Do not unpack anything.

**3. See what is missing** (optional):

```bash
python3 tools/install_artifact_bundle.py --check
```

It prints `0 of 35 files are there` and a list of names. **This is expected.**

**4. Install:**

```bash
python3 tools/install_artifact_bundle.py ~/Downloads/rubiknetic-artifacts-v0.1.0.tar.gz
```

On Windows without WSL, in PowerShell: `py tools\install_artifact_bundle.py $HOME\Downloads\rubiknetic-artifacts-v0.1.0.tar.gz`

The program compares the download and every file with the checksums, then puts the files into their places. The end should read `35 of 35 files are there and correct.`

**5. Check:** `git status --short` prints nothing, because git ignores these folders. Please do not commit the files.

## If it does not work

| Message | What to do |
|---|---|
| `REFUSED, nothing installed` | The download is damaged, incomplete or not ours. Download both files again |
| `NOTHING INSTALLED: your clone already holds different files` | A file of the same name is there, or a link. Look at it, move it away, and start again. The program never overwrites |
| `WRITING FAILED` | The disk is full, or you may not write there. The message says whether something is left. Repair the cause and start again |
| `python3` not found | Try `python` or, on Windows, `py` |

## Afterwards

Simulations and the full check of the G2 results (`tools/verify_g2.py`) need the project's own Python set-up: [`../REPRODUCE.md`](../REPRODUCE.md), section 1.

**Sources and licences.** The file `BUNDLE_NOTICE.txt` in the archive says where each file comes from, what we changed, and what the sources say about licences. If you pass files on, pass on the whole archive.
