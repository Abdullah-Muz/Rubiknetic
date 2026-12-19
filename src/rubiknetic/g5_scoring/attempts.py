"""G5 run-attempt registry, anchored outside its own file (DRAFT PROPOSAL; NOT IN FORCE).

Design copied in idea from the G6 tools after their review finding F2 (``g6_integrity.py`` on ``g6-offline-tools``;
nothing imported): a hash chain inside one file can be recomputed by anyone who drops a line, so

  1. every registry append also appends one hash-chained line to the HEADS file beside it (``X.jsonl`` ->
     ``X.heads.jsonl``: n_lines, SHA-256 of the whole registry after the append, the line's SHA-256); at verdict
     time every head must still match the registry's prefix and the last head must count every line;
  2. the runner writes the declaration's anchor (its position, its SHA-256 and the SHA-256 of the registry up to and
     including it) into STARTS line 1 of the run folder; at every resume and at verdict time it must still match.

G5 rule (``PROPOSAL``): an attempt is DECLARED by an explicit operator step (``run_g5_scored.py declare``) before the
first start; the runner refuses to start a folder without a declaration for (registered list SHA-256, folder); a
scored list can be declared once (a second scored declaration is refused: no best-of); a smoke list may be declared
again, and the verdict states every attempt over the list (a repeat is INVALID as a result).
``INFERENCE`` (as G6): someone who rewrites the registry, its heads file AND every later run folder's STARTS chain
consistently is not detected by files alone; committing the registry after each declaration adds a third anchor
(``PROPOSAL``, not automated).
"""
from __future__ import annotations

import json
import os
import uuid
from pathlib import Path

from .runio import sha

HEADS_SUFFIX = ".heads"
DEFAULT_REGISTRY = "experiments/D52_g5_scored/results/G5_RUN_ATTEMPTS.jsonl"   # relative to the repository root


def heads_path(path: Path) -> Path:
    p = Path(path)
    return p.with_name(p.stem + HEADS_SUFFIX + p.suffix)


def _append_fsync(path: Path, raw: bytes) -> None:
    with open(path, "ab") as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())


def read_registry(path: Path, probs: list[str] | None = None) -> list[dict]:
    probs = probs if probs is not None else []
    path = Path(path)
    out, prefix = [], b""
    for n, raw in enumerate(path.read_bytes().splitlines(keepends=True) if path.exists() else [], 1):
        if not raw.strip():
            prefix += raw
            continue
        try:
            obj = json.loads(raw)
        except ValueError:
            obj = None
        if not isinstance(obj, dict) or obj.get("prev_registry_sha256") != sha(prefix):
            probs.append(f"attempt registry line {n}: hash chain broken or unparsable")
        if isinstance(obj, dict):
            out.append(obj)
        prefix += raw
    return out


def _append(path: Path, obj: dict) -> dict:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    before = path.read_bytes() if path.exists() else b""
    line = {**obj, "prev_registry_sha256": sha(before)}
    raw = (json.dumps(line, sort_keys=True) + "\n").encode("utf-8")
    _append_fsync(path, raw)
    hp = heads_path(path)
    hb = hp.read_bytes() if hp.exists() else b""
    head = {"n_lines": sum(1 for x in (before + raw).splitlines() if x.strip()), "registry_sha256": sha(before + raw),
            "line_sha256": sha(raw), "prev_head_sha256": sha(hb)}
    _append_fsync(hp, (json.dumps(head, sort_keys=True) + "\n").encode("utf-8"))
    return line


def declare_problems(lines: list[dict], list_sha: str, mode: str, folder: Path) -> list[str]:
    folder = str(Path(folder).resolve())
    probs = []
    same = [x for x in lines if x.get("registered_list_sha256") == list_sha]
    if any(x.get("folder") == folder for x in lines):
        probs.append(f"folder {folder} is already declared (one declaration per folder)")
    if mode == "scored" and same:
        probs.append(f"registered list {list_sha[:12]} already has {len(same)} declared attempt(s): a scored re-attempt "
                     "needs a new revision and a fresh registered seed block (no best-of)")
    return probs


def declare_attempt(path: Path, list_sha: str, mode: str, stage: str, folder: Path, time: str,
                    note: str = "") -> dict:
    """Appends one declaration (hash-chained, heads line, fsync). Raises ValueError on a declare problem."""
    lines = read_registry(path)
    probs = declare_problems(lines, list_sha, mode, folder)
    if probs:
        raise ValueError("; ".join(probs))
    return _append(path, {"seq": len(lines) + 1, "attempt_id": uuid.uuid4().hex, "registered_list_sha256": list_sha,
                          "mode": mode, "stage": stage, "folder": str(Path(folder).resolve()), "time": time,
                          "note": note})


def declaration_for(lines: list[dict], list_sha: str, folder: Path) -> list[dict]:
    folder = str(Path(folder).resolve())
    return [x for x in lines if x.get("folder") == folder and x.get("registered_list_sha256") == list_sha]


def registry_anchor(path: Path, attempt_id) -> dict | None:
    path = Path(path)
    prefix, n = b"", 0
    for raw in path.read_bytes().splitlines(keepends=True) if path.exists() else []:
        prefix += raw
        if not raw.strip():
            continue
        n += 1
        try:
            obj = json.loads(raw)
        except ValueError:
            continue
        if isinstance(obj, dict) and attempt_id is not None and obj.get("attempt_id") == attempt_id:
            return {"seq": n, "line_sha256": sha(raw), "prefix_sha256": sha(prefix)}
    return None


def heads_problems(path: Path) -> list[str]:
    path, hp = Path(path), heads_path(path)
    data = path.read_bytes() if path.exists() else b""
    ends, prefix = [], b""
    for raw in data.splitlines(keepends=True):
        prefix += raw
        if raw.strip():
            ends.append(prefix)
    if not hp.exists():
        return [f"attempt registry has {len(ends)} line(s) but no heads file {hp.name}"] if ends else []
    probs, hprefix, last = [], b"", None
    for k, raw in enumerate(hp.read_bytes().splitlines(keepends=True), 1):
        if not raw.strip():
            hprefix += raw
            continue
        try:
            h = json.loads(raw)
        except ValueError:
            h = None
        if not isinstance(h, dict) or h.get("prev_head_sha256") != sha(hprefix):
            probs.append(f"attempt registry heads line {k}: hash chain broken or unparsable")
        hprefix += raw
        if not isinstance(h, dict):
            continue
        n = h.get("n_lines")
        if not isinstance(n, int) or not 1 <= n <= len(ends) or sha(ends[n - 1]) != h.get("registry_sha256"):
            probs.append(f"attempt registry heads line {k}: the registry's first {n!r} line(s) no longer match the head "
                         "written when they were appended (a line was removed, changed or inserted)")
        last = h
    if (last or {}).get("n_lines") != len(ends):
        probs.append(f"attempt registry has {len(ends)} line(s) but its heads file counts {(last or {}).get('n_lines')!r}"
                     " (a line was removed or appended without the registry code)")
    return probs


def attempt_problems(registry: Path, list_sha: str, folder: Path, starts: list[dict]) -> tuple[list[str], dict]:
    """(problems, info) for a run folder: STARTS line 1 names a declared attempt for this list and folder, declared
    once; the registry chain and heads are intact; the STARTS anchor still matches; repeat attempts over the list are
    a problem (INVALID as a result) and every attempt is listed in ``info``."""
    probs: list[str] = []
    lines = read_registry(registry, probs)
    probs += heads_problems(registry)
    s1 = starts[0] if starts and isinstance(starts[0], dict) else {}
    aid = s1.get("attempt_id")
    mine = [x for x in lines if aid is not None and x.get("attempt_id") == aid]
    same = [x for x in lines if x.get("registered_list_sha256") == list_sha]
    ordinal = None
    if aid is None:
        probs.append("run folder carries no attempt id in STARTS line 1 (not started by the declaring runner)")
    elif len(mine) != 1:
        probs.append(f"run attempt {aid} is declared {len(mine)} times in the attempt registry (must be once)")
    elif mine[0].get("registered_list_sha256") != list_sha:
        probs.append(f"run attempt {aid} was declared over another registered list")
    elif mine[0].get("folder") != str(Path(folder).resolve()):
        probs.append(f"run attempt {aid} was declared for folder {mine[0].get('folder')}, not this folder")
    else:
        ordinal = same.index(mine[0]) + 1
        anchor, cur = s1.get("registry_anchor"), registry_anchor(registry, aid)
        if anchor != cur:
            probs.append(f"attempt registry rewritten after this folder's first start (STARTS anchor {anchor} != "
                         f"registry now {cur})")
        if ordinal > 1:
            probs.append(f"repeat attempt {ordinal} of {len(same)} over registered list {list_sha[:12]}: not a "
                         "registered result (no best-of); reported beside the first")
    info = {"attempt_id": aid, "ordinal": ordinal, "count": len(same),
            "attempts": [{"seq": x.get("seq"), "attempt_id": x.get("attempt_id"), "folder": x.get("folder"),
                          "time": x.get("time"), "this": x.get("attempt_id") == aid} for x in same],
            "registry": str(registry)}
    return probs, info
