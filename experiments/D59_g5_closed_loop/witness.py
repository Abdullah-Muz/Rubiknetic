"""D59 revision 4: hashes of finished records outside the run folder (review finding E2; DEVELOPMENT; UNSCORED; 2026-12-24).

One line per finished tour in ``<registry>_witness.jsonl`` beside the attempt registry: attempt, tour, SHA-256 of the record (which holds the
hash of the frames), and the hash of all lines before. The runner writes it right after the record. A record that is changed later no longer fits.

**The file alone proves nothing**, because whoever can change the run folder can change this file as well. It becomes a witness only when it is
pushed after every tour to a place that the operator cannot rewrite. That is a duty of the run, not of this code: for registered data the verdict
wants the PUSHED copy (``outside``). A line that a later start had to add, because the run was killed between record and line, is marked ``late``.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path


def path_of(registry: Path) -> Path:
    registry = Path(registry)
    return registry.with_name(registry.stem + "_witness.jsonl")


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def add(registry: Path, attempt_id: str, tid: str, record: Path, start: int, late: bool = False) -> None:
    p = path_of(registry)
    before = p.read_bytes() if p.exists() else b""
    line = {"attempt_id": attempt_id, "tid": tid, "start": start, "record_sha256": _sha(Path(record).read_bytes()), "late": late,
            "prev_sha256": _sha(before)}
    with open(p, "ab") as f:
        f.write((json.dumps(line, sort_keys=True) + "\n").encode())
        f.flush()
        os.fsync(f.fileno())


def read(p: Path, attempt_id: str) -> tuple[dict, list[str]]:
    """({tour: line}, problems) of one attempt."""
    rows, probs, before = {}, [], b""
    for n, raw in enumerate(Path(p).read_bytes().splitlines(keepends=True) if Path(p).exists() else [], 1):
        try:
            x = json.loads(raw)
            ok = x["prev_sha256"] == _sha(before) and {"attempt_id", "tid", "record_sha256", "late"} <= set(x)
        except (ValueError, KeyError, TypeError):
            ok = False
        if not ok:
            return rows, probs + [f"witness line {n}: the chain is broken"]
        before += raw
        if x["attempt_id"] == attempt_id:
            if x["tid"] in rows:
                probs.append(f"witness: {x['tid']} stands there twice")
            rows[x["tid"]] = x
    return rows, probs


def compare(p: Path, attempt_id: str, records: dict) -> tuple[list[str], dict]:
    """``records``: {tour: path}. Problems (a record that is not the witnessed one, a witnessed tour without a record) and a report."""
    rows, probs = read(p, attempt_id)
    for tid, x in rows.items():
        if tid not in records:
            probs.append(f"{tid}: the witness knows a record that is gone")
        elif _sha(Path(records[tid]).read_bytes()) != x["record_sha256"]:
            probs.append(f"{tid}: the record is not the one that was witnessed")
    return probs, {"lines": len(rows), "missing": sorted(set(records) - set(rows)), "late": sorted(t for t, x in rows.items() if x["late"])}
