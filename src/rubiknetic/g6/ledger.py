"""C11 record-array ledger (D49; UNSCORED; DRAFT PROPOSAL -- see experiments/D49_g6_offline/STORAGE_POLICY_PROPOSAL.md).

Large record arrays (``*.trace.npz``, ``*.signals.npz``; about 90 MB per full solve, D48 §1.2) live in an archive
directory outside git. A small JSON ledger with the SHA-256 and byte size of every archived file is committed. Anyone
holding the archive can check it against the committed ledger; the records' own ``array_files[*].sha256`` (written by
the G4 runner, FACT: present in the D10 records) are a second, independent source that ``check-records`` compares.

Usage (WSL, repo root, PYTHONPATH=src):
  python -m rubiknetic.g6.ledger build  ARCHIVE_DIR --out LEDGER.json [--pattern '*.npz' ...]
  python -m rubiknetic.g6.ledger verify ARCHIVE_DIR --ledger LEDGER.json
  python -m rubiknetic.g6.ledger check-records RECORDS_DIR --ledger LEDGER.json
  python -m rubiknetic.g6.ledger sha256sum --ledger LEDGER.json      # coreutils `sha256sum -c` format, to stdout
Exit codes: 0 ok, 1 verification failed, 2 usage error. The archive is only read, never modified.
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

LEDGER_VERSION = 1
CHUNK = 1 << 20
DEFAULT_PATTERNS = ("*.npz",)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(CHUNK), b""):
            h.update(block)
    return h.hexdigest()


def _matches(rel: str, patterns) -> bool:
    name = rel.rsplit("/", 1)[-1]
    return any(fnmatch.fnmatch(name, p) for p in patterns)


def archive_files(root: Path, patterns=DEFAULT_PATTERNS) -> list[str]:
    """Relative POSIX paths of the regular files under ``root`` matching ``patterns`` (sorted). Symlinks are refused:
    an archive entry must be the bytes themselves."""
    root = Path(root)
    out = []
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root).as_posix()
        if p.is_symlink():
            raise ValueError(f"symlink in archive: {rel}")
        if p.is_file() and _matches(rel, patterns):
            out.append(rel)
    return out


def build_ledger(root: Path, patterns=DEFAULT_PATTERNS, note: str = "") -> dict:
    root = Path(root)
    if not root.is_dir():
        raise ValueError(f"not a directory: {root}")
    files = {}
    for rel in archive_files(root, patterns):
        p = root / rel
        files[rel] = {"sha256": sha256_file(p), "bytes": p.stat().st_size}
    return {"ledger_version": LEDGER_VERSION, "algorithm": "sha256", "patterns": list(patterns),
            "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "note": note,
            "n_files": len(files), "total_bytes": sum(v["bytes"] for v in files.values()), "files": files}


def dumps(ledger: dict) -> str:
    """Canonical text (sorted keys, one file per line in git diffs)."""
    return json.dumps(ledger, indent=1, sort_keys=True) + "\n"


def load_ledger(path: Path) -> dict:
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    problems = ledger_problems(d)
    if problems:
        raise ValueError("malformed ledger: " + "; ".join(problems))
    return d


def ledger_problems(d) -> list[str]:
    if not isinstance(d, dict):
        return ["ledger is not an object"]
    out = []
    if d.get("ledger_version") != LEDGER_VERSION:
        out.append(f"ledger_version {d.get('ledger_version')} != {LEDGER_VERSION}")
    if d.get("algorithm") != "sha256":
        out.append(f"algorithm {d.get('algorithm')} != sha256")
    files = d.get("files")
    if not isinstance(files, dict):
        return out + ["files is not an object"]
    for rel, v in files.items():
        if rel.startswith("/") or ".." in rel.split("/"):
            out.append(f"{rel}: not a relative path inside the archive")
        if not isinstance(v, dict) or not isinstance(v.get("sha256"), str) or len(v["sha256"]) != 64:
            out.append(f"{rel}: no sha256")
        elif not isinstance(v.get("bytes"), int) or v["bytes"] < 0:
            out.append(f"{rel}: no byte size")
    if d.get("n_files") != len(files):
        out.append(f"n_files {d.get('n_files')} != {len(files)} entries")
    return out


def verify(root: Path, ledger: dict, patterns=None) -> dict:
    """Compare an archive with a ledger. Every ledger entry must exist with the same size and SHA-256; files in the
    archive matching the ledger's patterns but absent from the ledger are reported as ``extra`` (also a failure: an
    unledgered array cannot be attributed to a record)."""
    root = Path(root)
    pats = patterns or ledger.get("patterns") or DEFAULT_PATTERNS
    present = set(archive_files(root, pats)) if root.is_dir() else set()
    missing, mismatched, size_mismatch, ok = [], [], [], []
    for rel, v in sorted(ledger["files"].items()):
        p = root / rel
        if rel not in present:
            missing.append(rel)
            continue
        if p.stat().st_size != v["bytes"]:
            size_mismatch.append(rel)
            continue
        if sha256_file(p) != v["sha256"]:
            mismatched.append(rel)
        else:
            ok.append(rel)
    extra = sorted(present - set(ledger["files"]))
    good = not (missing or mismatched or size_mismatch or extra) and root.is_dir()
    return {"ok": good, "n_ok": len(ok), "missing": missing, "sha256_mismatch": mismatched,
            "size_mismatch": size_mismatch, "extra": extra, "archive_exists": root.is_dir()}


def check_records(records_dir: Path, ledger: dict) -> dict:
    """Cross-check every ``*.json`` record's ``array_files`` {name: {file, sha256}} against the ledger (matched by
    file name; the ledger may hold the arrays in sub-folders). Records without ``array_files`` are listed."""
    by_name: dict[str, list[str]] = {}
    for rel, v in ledger["files"].items():
        by_name.setdefault(rel.rsplit("/", 1)[-1], []).append(v["sha256"])
    problems, checked, no_arrays = [], 0, []
    for rp in sorted(Path(records_dir).glob("*.json")):
        try:
            rec = json.loads(rp.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            problems.append(f"{rp.name}: unreadable ({e})")
            continue
        af = rec.get("array_files") if isinstance(rec, dict) else None
        if not isinstance(af, dict) or not af:
            no_arrays.append(rp.name)
            continue
        for kind, ent in af.items():
            fn, sha = (ent or {}).get("file"), (ent or {}).get("sha256")
            cands = by_name.get(fn, [])
            if not cands:
                problems.append(f"{rp.name}: {kind} {fn} not in the ledger")
            elif len(cands) > 1:
                problems.append(f"{rp.name}: {kind} {fn} appears {len(cands)} times in the ledger (ambiguous)")
            elif cands[0] != sha:
                problems.append(f"{rp.name}: {kind} {fn} sha256 in record != ledger")
            else:
                checked += 1
    return {"ok": not problems, "arrays_checked": checked, "problems": problems, "records_without_arrays": no_arrays}


def sha256sum_lines(ledger: dict) -> str:
    return "".join(f"{v['sha256']}  {rel}\n" for rel, v in sorted(ledger["files"].items()))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m rubiknetic.g6.ledger", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("archive")
    b.add_argument("--out", required=True)
    b.add_argument("--pattern", action="append")
    b.add_argument("--note", default="")
    v = sub.add_parser("verify")
    v.add_argument("archive")
    v.add_argument("--ledger", required=True)
    c = sub.add_parser("check-records")
    c.add_argument("records")
    c.add_argument("--ledger", required=True)
    s = sub.add_parser("sha256sum")
    s.add_argument("--ledger", required=True)
    try:
        a = ap.parse_args(argv)
    except SystemExit as e:
        return 2 if e.code else 0
    try:
        if a.cmd == "build":
            out = Path(a.out)
            if out.exists():
                print(f"refused: {out} exists (a ledger is never overwritten)", file=sys.stderr)
                return 2
            led = build_ledger(Path(a.archive), tuple(a.pattern or DEFAULT_PATTERNS), a.note)
            out.write_text(dumps(led), encoding="utf-8")
            print(f"ledger {out}: {led['n_files']} files, {led['total_bytes']} bytes")
            return 0
        led = load_ledger(Path(a.ledger))
        if a.cmd == "verify":
            r = verify(Path(a.archive), led)
        elif a.cmd == "check-records":
            r = check_records(Path(a.records), led)
        else:
            sys.stdout.write(sha256sum_lines(led))
            return 0
    except (ValueError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(json.dumps(r, indent=1))
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
