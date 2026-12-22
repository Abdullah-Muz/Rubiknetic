#!/usr/bin/env python3
"""Slim release archive of one commit (G7 groundwork; PROPOSAL, docs/RELEASE_READINESS_2026-12-18.md §5 D4 (b)).

D4 (b): "the tag as is, plus a slim archive (code + G1/G2 records + docs, about 0.9 GB) as a release asset". This tool
selects that file set from a commit and, only with --write, builds a deterministic .tar.gz from git's object store.
It never uploads anything, has no network code, and never reads the working folder: every byte comes from
`git cat-file` at the given commit, so git-ignored and never-tracked files (third_party_cad/, near-field tables, runs/,
logs/, the private UFACTORY STEP and GrabCAD files) cannot enter the archive (RELEASE_READINESS §3: "Build any archive
with `git archive <tag>`, never from a working folder").

Selection (applied to `git ls-tree -r -l <commit>`; first matching rule wins):
  1. DENY    a tracked path matching the private/secret patterns of RELEASE_READINESS §3 (third_party_cad/,
             *.snapshot.*.zip, *.step/*.stp, *.glb, *.dae, .claude/, .env, *.pem, *.key): the tool REFUSES (exit 2).
  2. KEEP    everything outside experiments/ (root files, src/, tools/, tests/, docs/, phases/, .github/);
             the scored gate folders experiments/E7_scored_m7/ (G1) and experiments/E8_scored_g2/ (G2): records,
             manifests, verdicts;
             every other experiments/ file that is code or text (CODE_EXT), whatever its size;
             every other experiments/ file up to --small-bytes (default 256 KiB): configs, summaries, small records.
  3. DROP    larger development data elsewhere in experiments/ (traces, .npz, .gz, bulky JSON). It stays in the tagged
             repository; the archive's ARCHIVE_MANIFEST.json says so and lists the counts.
The archive holds the selected files under <prefix>/ plus <prefix>/ARCHIVE_MANIFEST.json (commit, rules, every file
with its size and git blob id). Entries are sorted, with mtime = the commit time, uid/gid 0, mode 0644 or 0755, and a
gzip header with mtime 0, so the same commit and options give the same bytes.

Usage (any shell with git; the default is a dry run that writes nothing):
  python -B tools/make_release_archive.py [--commit REF] [--repo PATH] [--small-bytes N] [--list]
  python -B tools/make_release_archive.py --commit v0.1.0 --write --out /some/folder/rubiknetic-v0.1.0-slim.tar.gz
Exit codes: 0 ok; 1 refused (bad arguments, output exists or lies inside the repository); 2 a DENY path is tracked
at the commit, or git failed.
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse  # noqa: E402
import fnmatch  # noqa: E402
import gzip  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import subprocess  # noqa: E402
import tarfile  # noqa: E402
from collections import Counter  # noqa: E402
from pathlib import Path, PurePosixPath  # noqa: E402

DEFAULT_REPO = Path(__file__).resolve().parents[1]
SMALL_BYTES = 256 * 1024
GATE_DIRS = ("experiments/E7_scored_m7/", "experiments/E8_scored_g2/")       # G1 (M7) and G2 scored folders
CODE_EXT = {".py", ".sh", ".md", ".toml", ".cfg", ".ini", ".yml", ".yaml", ".tex", ".bib", ".xml", ".msh", ".cff",
            ".txt", ".csv"}
DENY_GLOBS = ("third_party_cad/*", "*.snapshot.*.zip", "*.step", "*.STEP", "*.stp", "*.STP", "*.glb", "*.dae",
              ".claude/*", "*/.claude/*", ".env", ".env.*", "*/.env", "*.pem", "*.key")
MANIFEST_NAME = "ARCHIVE_MANIFEST.json"


class Refused(Exception):
    """Exit 1."""


class Denied(Exception):
    """Exit 2: a private/secret path is tracked at the commit."""


def git(repo: Path, *args: str, binary: bool = False, inp: bytes | None = None):
    r = subprocess.run(["git", "--no-optional-locks", "-C", str(repo), *args], capture_output=True, input=inp)
    if r.returncode:
        raise RuntimeError(f"git {' '.join(args[:3])} failed: {r.stderr.decode(errors='replace').strip()}")
    return r.stdout if binary else r.stdout.decode()


def tree_entries(repo: Path, commit: str) -> list[dict]:
    """Every blob at the commit: path, mode, blob id, size (git ls-tree -r -l -z)."""
    out = []
    for rec in git(repo, "ls-tree", "-r", "-l", "-z", commit, binary=True).split(b"\0"):
        if not rec:
            continue
        meta, path = rec.split(b"\t", 1)
        mode, typ, oid, size = meta.decode().split()
        if typ != "blob":                                 # submodules (commit entries) are not archived
            continue
        out.append({"path": path.decode("utf-8", "surrogateescape"), "mode": mode, "oid": oid, "size": int(size)})
    return out


def denied(path: str) -> bool:
    return any(fnmatch.fnmatchcase(path, g) for g in DENY_GLOBS)


def classify(path: str, size: int, small_bytes: int = SMALL_BYTES) -> str:
    """'keep:<reason>' or 'drop:<reason>' (DENY is checked separately, before this)."""
    if not path.startswith("experiments/"):
        return "keep:outside experiments/"
    if path.startswith(GATE_DIRS):
        return "keep:G1/G2 scored folder"
    if PurePosixPath(path).suffix.lower() in CODE_EXT:
        return "keep:experiment code or text"
    if size <= small_bytes:
        return "keep:small experiment file"
    return "drop:large development data (in the tagged repository)"


def select(entries: list[dict], small_bytes: int = SMALL_BYTES) -> dict:
    bad = sorted(e["path"] for e in entries if denied(e["path"]))
    if bad:
        raise Denied("private or secret paths are tracked at this commit (RELEASE_READINESS §3): " + ", ".join(bad[:20]))
    keep, drop = [], []
    for e in entries:
        c = classify(e["path"], e["size"], small_bytes)
        (keep if c.startswith("keep") else drop).append({**e, "rule": c})
    return {"keep": sorted(keep, key=lambda e: e["path"]), "drop": sorted(drop, key=lambda e: e["path"])}


def summary(sel: dict) -> dict:
    def agg(items):
        by_rule = Counter()
        bytes_rule = Counter()
        for e in items:
            by_rule[e["rule"]] += 1
            bytes_rule[e["rule"]] += e["size"]
        return {"files": len(items), "bytes": sum(e["size"] for e in items),
                "by_rule": {r: {"files": by_rule[r], "bytes": bytes_rule[r]} for r in sorted(by_rule)}}
    return {"keep": agg(sel["keep"]), "drop": agg(sel["drop"])}


def top_folders(items: list[dict], n: int = 12) -> list[tuple[str, int, int]]:
    c, b = Counter(), Counter()
    for e in items:
        parts = e["path"].split("/")
        key = "/".join(parts[:2]) if parts[0] == "experiments" and len(parts) > 2 else parts[0]
        c[key] += 1
        b[key] += e["size"]
    return sorted(((k, c[k], b[k]) for k in c), key=lambda x: -x[2])[:n]


def manifest(commit_sha: str, commit_time: int, small_bytes: int, sel: dict) -> dict:
    return {"what": "Rubiknetic slim release archive (RELEASE_READINESS_2026-12-18 §5 D4 (b))",
            "commit": commit_sha, "commit_time_unix": commit_time,
            "rules": {"gate_dirs": list(GATE_DIRS), "code_ext": sorted(CODE_EXT), "small_bytes": small_bytes,
                      "deny_globs": list(DENY_GLOBS),
                      "dropped": "larger development data under experiments/ outside the gate folders; it is in the "
                                 "git repository at this commit"},
            "summary": summary(sel),
            "files": [{"path": e["path"], "size": e["size"], "git_blob": e["oid"]} for e in sel["keep"]]}


def write_archive(repo: Path, out: Path, prefix: str, commit_time: int, sel: dict, man: dict) -> int:
    """Deterministic tar.gz from git blobs (git cat-file --batch). Returns the archive size in bytes."""
    keep = sel["keep"]
    proc = subprocess.Popen(["git", "--no-optional-locks", "-C", str(repo), "cat-file", "--batch"],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    tmp = out.with_name(out.name + ".partial")
    try:
        with open(tmp, "xb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz, \
                tarfile.open(fileobj=gz, mode="w|", format=tarfile.PAX_FORMAT) as tar:
            def add(name: str, data_reader, size: int, mode: int):
                ti = tarfile.TarInfo(f"{prefix}/{name}")
                ti.size, ti.mtime, ti.mode, ti.uid, ti.gid, ti.uname, ti.gname = size, commit_time, mode, 0, 0, "", ""
                tar.addfile(ti, data_reader)
            for e in keep:
                proc.stdin.write(f"{e['oid']}\n".encode())
                proc.stdin.flush()
                header = proc.stdout.readline().decode().split()
                if len(header) != 3 or header[1] != "blob" or int(header[2]) != e["size"]:
                    raise RuntimeError(f"git cat-file: unexpected header {header} for {e['path']}")
                data = proc.stdout.read(e["size"])
                proc.stdout.read(1)                                  # the newline after each object
                add(e["path"], io.BytesIO(data), e["size"], 0o755 if e["mode"] == "100755" else 0o644)
            mb = (json.dumps(man, indent=1, sort_keys=True) + "\n").encode()
            add(MANIFEST_NAME, io.BytesIO(mb), len(mb), 0o644)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
    finally:
        proc.stdin.close()
        proc.wait()
    tmp.rename(out)
    return out.stat().st_size


def fmt_bytes(n: int) -> str:
    return f"{n / 1e6:,.1f} MB" if n < 1e9 else f"{n / 1e9:,.2f} GB"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Slim release archive of one commit (dry run by default; never uploads)")
    ap.add_argument("--commit", default="HEAD", help="commit, tag or branch (default HEAD)")
    ap.add_argument("--repo", type=Path, default=DEFAULT_REPO)
    ap.add_argument("--small-bytes", type=int, default=SMALL_BYTES,
                    help=f"keep other experiments/ data files up to this size (default {SMALL_BYTES})")
    ap.add_argument("--list", action="store_true", help="print every kept file with its size")
    ap.add_argument("--list-dropped", action="store_true", help="print every dropped file with its size")
    ap.add_argument("--write", action="store_true", help="build the archive (otherwise a dry run: nothing is written)")
    ap.add_argument("--out", type=Path, help="archive path for --write (.tar.gz; must not exist; outside the repo)")
    ap.add_argument("--prefix", help="top folder inside the archive (default rubiknetic-<short sha>)")
    a = ap.parse_args(argv)
    repo = a.repo.resolve()
    try:
        if a.write and a.out is None:
            raise Refused("--write needs --out")
        if a.out is not None and not a.write:
            raise Refused("--out applies to --write only (the default is a dry run)")
        sha = git(repo, "rev-parse", "--verify", f"{a.commit}^{{commit}}").strip()
        ctime = int(git(repo, "show", "-s", "--format=%ct", sha).strip())
        sel = select(tree_entries(repo, sha), a.small_bytes)
        prefix = a.prefix or f"rubiknetic-{sha[:12]}"
        if not prefix or "/" in prefix or "\\" in prefix or prefix in (".", ".."):
            raise Refused(f"--prefix {prefix!r} must be one plain folder name")
        out = None
        if a.write:
            out = a.out.resolve()
            if out.exists() or out.with_name(out.name + ".partial").exists():
                raise Refused(f"{out} (or its .partial) exists; nothing is overwritten")
            if out == repo or repo in out.parents:
                raise Refused(f"{out} lies inside the repository; write the archive outside it")
            if not out.name.endswith(".tar.gz"):
                raise Refused("--out must end in .tar.gz")
            if not out.parent.is_dir():
                raise Refused(f"{out.parent} does not exist")
    except Refused as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 1
    except Denied as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    except RuntimeError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    s = summary(sel)
    print(f"commit {sha} ({a.commit}); prefix {prefix}/; small-bytes {a.small_bytes}")
    for side in ("keep", "drop"):
        print(f"{side}: {s[side]['files']} files, {fmt_bytes(s[side]['bytes'])}")
        for r, v in s[side]["by_rule"].items():
            print(f"  {r}: {v['files']} files, {fmt_bytes(v['bytes'])}")
    print("largest kept folders:")
    for k, n, b in top_folders(sel["keep"]):
        print(f"  {k}: {n} files, {fmt_bytes(b)}")
    if a.list:
        for e in sel["keep"]:
            print(f"KEEP {e['size']:>12} {e['path']}")
    if a.list_dropped:
        for e in sel["drop"]:
            print(f"DROP {e['size']:>12} {e['path']}")
    if not a.write:
        print("DRY RUN: nothing written (use --write --out FILE.tar.gz to build; nothing is ever uploaded)")
        return 0
    try:
        size = write_archive(repo, out, prefix, ctime, sel, manifest(sha, ctime, a.small_bytes, sel))
    except (RuntimeError, OSError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    print(f"wrote {out}: {fmt_bytes(size)} compressed, {s['keep']['files']} files + {MANIFEST_NAME}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
