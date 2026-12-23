#!/usr/bin/env python3
"""Put the robot model and the magnet table (35 files) into a clone, or check which of them are there.

The public repository lacks 35 files that the robot simulations need. They are a separate download on the release page:
rubiknetic-artifacts-<version>.tar.gz. From the root of your clone (Python 3.10+, nothing to install):

  python3 tools/install_artifact_bundle.py /path/to/rubiknetic-artifacts-v0.1.0.tar.gz     # check, then install
  python3 tools/install_artifact_bundle.py --check                                         # only say what is there

What it does, in this order:
  1. If <archive>.sha256 lies beside the archive (or --sha256 is given), the archive must match it.
  2. Every file in the archive must be one of the 35, one of the licence files, or one of the four notes of the package.
     Anything else, a link, or an unsafe path stops the installation.
  3. Every file must have the size and SHA-256 written in YOUR clone (tools/artifact_bundle_files.json, compared with the
     manifest of the scored G2 run). What the archive says about itself is not trusted.
  4. A file that is already there and equal is left alone. If one differs, NOTHING is installed and it is named.
  5. The missing files are written, and all 35 are checked again.
It never overwrites or deletes a file of yours, has no network code and runs nothing from the archive.

Options: --repo PATH  the clone (default: the one this file is in);  --sha256 HEX  the archive's published checksum
Exit codes: 0 all 35 files are there and correct; 1 the archive or the call was refused, nothing installed;
2 files are missing, or one differs.
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import tarfile  # noqa: E402
import zlib  # noqa: E402
from pathlib import Path  # noqa: E402

LIST_REL = "tools/artifact_bundle_files.json"
SCORED_MANIFEST = "experiments/E8_scored_g2/results/MANIFEST.json"
NOTES = ("BUNDLE_MANIFEST.json", "BUNDLE_NOTICE.txt", "REPOSITORY_LICENSE", "REPOSITORY_NOTICE")
NOTE_MAX = 200_000                          # bytes; the notes are not installed
ROBOT = "third_party_cad/robot/"


class Refused(Exception):
    """Exit 1: nothing was installed."""


def sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def expected(repo: Path) -> tuple[dict, dict]:
    """({path: entry} of the 35 files, the same for the licence files), from the clone."""
    try:
        doc = json.loads((repo / LIST_REL).read_text(encoding="utf-8"))
        run = json.loads((repo / SCORED_MANIFEST).read_text(encoding="utf-8"))["artifacts"]
    except (OSError, ValueError, KeyError) as e:
        raise Refused(f"{repo} does not look like a complete Rubiknetic clone ({type(e).__name__}: {e})") from None
    files = {f["path"]: f for f in doc["files"]}
    bad = [p for p, f in files.items() if run.get(p) != f["sha256"]]
    if bad:
        raise Refused(f"your clone contradicts itself: {LIST_REL} and {SCORED_MANIFEST} differ for {bad}")
    return files, {f["path"]: f for f in doc["licences"]}


def state(repo: Path, rel: str, want: dict) -> str:
    """'ok', 'missing' or 'differs' for one file of the clone. A link anywhere on the way counts as 'differs'."""
    p = repo
    for part in rel.split("/")[:-1]:
        p = p / part
        if p.is_symlink() or (p.exists() and not p.is_dir()):
            return "differs"
    p = repo / rel
    if p.is_symlink():
        return "differs"
    if not p.exists():
        return "missing"
    if not p.is_file() or p.stat().st_size != want["size"]:
        return "differs"
    return "ok" if sha256(p.read_bytes()) == want["sha256"] else "differs"


def read_archive(archive: Path, wanted: dict) -> dict:
    """{path: bytes} of the wanted files. Refuses anything unexpected; tarfile extracts nothing to disk."""
    out: dict = {}
    top = None
    try:
        with tarfile.open(archive, mode="r:gz") as t:
            for m in t:
                head, _, rel = m.name.partition("/")
                top = top or head
                if head != top or head in ("", ".", "..") or not m.isreg():
                    raise Refused(f"unexpected entry in the archive: {m.name!r}")
                if rel in out:
                    raise Refused(f"the archive holds {rel!r} twice")
                if rel in NOTES:
                    if m.size > NOTE_MAX:
                        raise Refused(f"{rel} is too large")
                    out[rel] = b""
                    continue
                w = wanted.get(rel)
                if w is None:
                    raise Refused(f"the archive holds a file that does not belong in it: {rel!r}")
                if m.size != w["size"]:
                    raise Refused(f"{rel} in the archive has {m.size} bytes, expected {w['size']}")
                b = t.extractfile(m).read()
                if sha256(b) != w["sha256"]:
                    raise Refused(f"{rel} in the archive has the wrong SHA-256")
                out[rel] = b
    except (tarfile.TarError, zlib.error, EOFError, OSError) as e:
        raise Refused(f"cannot read the archive: {type(e).__name__}: {e}") from None
    missing = sorted(set(wanted) - set(out))
    if missing:
        raise Refused(f"the archive is incomplete, it lacks {len(missing)} file(s): {', '.join(missing)}")
    return {r: b for r, b in out.items() if r not in NOTES}


def check_archive_sum(archive: Path, given: str | None) -> None:
    side = Path(f"{archive}.sha256")
    want = given
    if want is None and side.is_file():
        words = side.read_text(encoding="utf-8", errors="replace").split()
        want = words[0] if words else ""
    if want is None:
        print("note: no .sha256 file beside the archive, so the archive as a whole is not checked (each file is)")
        return
    if sha256(archive.read_bytes()) != want.strip().lower():
        raise Refused("the archive does not match its published SHA-256: download it again")
    print("archive: SHA-256 as published")


def install(repo: Path, data: dict, st: dict) -> int:
    """Write the missing files. Mode 'x' never overwrites; a file that failed half way is removed again."""
    n = 0
    for rel in sorted(r for r, s in st.items() if s == "missing"):
        p = repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("xb") as f:
            try:
                f.write(data[rel])
            except BaseException:
                f.close()
                p.unlink()
                raise
        n += 1
    return n


def report(st: dict) -> int:
    """Plain words about the 35 files; returns the exit code."""
    miss, diff = (sorted(r for r, s in st.items() if s == k) for k in ("missing", "differs"))
    print(f"{len(st) - len(miss) - len(diff)} of {len(st)} files are there and correct.")
    for word, names in (("MISSING", miss), ("DIFFERENT from the file used for the results", diff)):
        if names:
            print(f"{word} ({len(names)}):")
            for r in names:
                print(f"  {r}")
    bad = miss + diff
    if not bad:
        print("The robot simulations and the full input check (tools/verify_g2.py) have all their files.")
        return 0
    if any(r.startswith(ROBOT) for r in bad):
        print("Without the complete robot model the robot simulations do not run, or not as published. The committed "
              "results can still be checked: tools/verify_g2.py --no-artifacts.")
    if any(not r.startswith(ROBOT) for r in bad):
        print("Without this magnet table a simulation computes its own, which may differ in the last digits, and the "
              "full input check fails.")
    if miss:
        print("Get the package from the release page and run this program with it.")
    if diff:
        print("This program does not change files that differ. Look at them, move them away, and run it again.")
    return 2


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("archive", nargs="?", type=Path)
    ap.add_argument("--check", action="store_true", help="only report what is there; writes nothing")
    ap.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument("--sha256", help="published SHA-256 of the archive")
    a = ap.parse_args(argv)
    repo = a.repo.resolve()
    try:
        if a.check == (a.archive is not None):
            raise Refused("give either the archive or --check")
        files, licences = expected(repo)
        if a.check:
            return report({r: state(repo, r, w) for r, w in files.items()})
        if not a.archive.is_file():
            raise Refused(f"no such file: {a.archive}")
        wanted = {**files, **licences}
        check_archive_sum(a.archive, a.sha256)
        data = read_archive(a.archive, wanted)
        print(f"archive: {len(files)} files and {len(licences)} licence files, all with the expected SHA-256")
        st = {r: state(repo, r, w) for r, w in wanted.items()}
        if "differs" in st.values():
            print("NOTHING INSTALLED: your clone already holds different files at these places.")
            for r in sorted(r for r in licences if st[r] == "differs"):
                print(f"  licence file: {r}")
            report({r: st[r] for r in files})
            return 2
        n = install(repo, data, st)
        print(f"installed {n} file(s); {len(wanted) - n} were there already. Git ignores these folders; "
              "do not commit them.")
        st = {r: state(repo, r, w) for r, w in wanted.items()}
        return max(report({r: st[r] for r in files}), 0 if all(st[r] == "ok" for r in licences) else 2)
    except Refused as e:
        print(f"REFUSED, nothing installed: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
