"""D59 revision 5: the re-scorer's own look at registered data (DEVELOPMENT; UNSCORED; 2026-12-24).

Same questions as ``registered_form`` and ``pushed``, written again from the design; it imports neither them nor any other module of the project.
``refusals(folder, manifest, reader)`` returns what forbids a judgement; an empty list for made-up data. The witness is taken from the remote with a
fresh copy of the branch in a temporary folder, not from anything that lies beside the run.
"""
from __future__ import annotations

import calendar
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PINNED = Path(__file__).resolve().parent / "registered_form.json"
SLACK_S = 5.0


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _type(x) -> str | None:
    """module:name of an object's class, or of a function; None for nothing."""
    if x is None:
        return None
    x = x if hasattr(x, "__qualname__") else type(x)
    return x.__module__ + ":" + x.__qualname__


def _pinned_file(name: str | None, code: dict) -> bool:
    """The module of ``module:name`` was loaded from one of the pinned files."""
    if name is None:
        return True
    f = getattr(sys.modules.get(name.split(":")[0]), "__file__", None)
    return f is not None and any(Path(f).resolve() == (ROOT / c).resolve() for c in code)


def refusals(folder: Path, manifest: dict, reader) -> list[str]:
    doc = manifest["list"]
    if doc["data"] == "MADE_UP":
        return []
    try:
        raw = PINNED.read_bytes()
        pin = json.loads(raw)
        if _sha(raw) != doc["form"]:
            return ["the pinned form is not the one of the list"]
        out = [f"{f} is not the pinned file" for f, h in pin["code"].items() if _sha((ROOT / f).read_bytes().replace(b"\r\n", b"\n")) != h]
        if manifest["code"] != pin["code"]:
            out.append("the run was made with other code")
        if manifest["executor"] != pin["executor"]["name"]:
            out.append("the run was made with another executor")
        want = pin["reader"]
        if (_type(reader), getattr(reader, "settings", None), _type(getattr(reader, "parts_of", None))) != (want["class"], want["settings"], want["robot_mask"]):
            out.append("the reader is not the pinned one")
        if not _pinned_file(want["class"], pin["code"]) or not _pinned_file(want["robot_mask"], pin["code"]):
            out.append("the reader does not come from the pinned files")
        return out + [f"witness: {x}" for x in _witness(folder, pin["witness"])]
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        return [f"the pinned form or the witness cannot be used ({type(e).__name__}: {e})"[:300]]


def _versions(where: dict) -> list[tuple[int, bytes]]:
    """(time of the commit, file) of every commit on the branch, oldest first, straight from the remote."""
    with tempfile.TemporaryDirectory() as d:
        def git(*a):
            r = subprocess.run(["git", *a], capture_output=True, cwd=d, timeout=120, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
            if r.returncode:
                raise OSError(f"git {a[0]} failed")
            return r.stdout
        git("clone", "--quiet", "--bare", "--single-branch", "--branch", where["branch"], where["url"], d + "/w")
        told = git("ls-remote", where["url"], "refs/heads/" + where["branch"]).split()[0].decode()
        rows = [x.split() for x in git("--git-dir", d + "/w", "log", "--first-parent", "--format=%H %ct", "refs/heads/" + where["branch"]).decode().splitlines()]
        if rows[0][0] != told:
            raise OSError("the branch moved while it was read")
        return [(int(t), git("--git-dir", d + "/w", "show", f"{c}:{where['file']}")) for c, t in reversed(rows)]


def _clock(text: str) -> int:
    return calendar.timegm(time.strptime(text, "%Y-%m-%dT%H:%M:%SZ"))


def _witness(folder: Path, where: dict) -> list[str]:
    """Every record of the run must have been announced on the branch, after its tour's beginning had been there."""
    versions = _versions(where)
    attempt = json.loads((folder / "STARTS.txt").read_text().splitlines()[0])["attempt_id"] if (folder / "STARTS.txt").exists() else None
    if attempt is None:
        return ["the run has no start"]
    old, clock, first, told = b"", 0, {}, {}
    for n, (when, now) in enumerate(versions):
        if now[:len(old)] != old or when < clock:
            return ["the branch does not only grow"]
        at = len(old)
        for part in now[len(old):].splitlines(keepends=True):
            x = json.loads(part)
            if x["prev_sha256"] != _sha(now[:at]):
                return ["a line does not follow from the lines before it"]
            at += len(part)
            if x["attempt_id"] != attempt:
                continue
            if _clock(x["time"]) > when + SLACK_S:
                return ["a commit is older than a line in it"]
            if x["kind"] == "begin":
                first[x["tid"], x["start"]] = (n, when)
            if x["kind"] == "record":
                b = first.get((x["tid"], x["start"]))
                told.setdefault(x["tid"], []).append((x["record_sha256"], x["result_sha256"], not x["late"] and b is not None and b[0] < n and b[1] <= _clock(x["time"]) + SLACK_S))
        old, clock = now, when
    out, files = [], {p.stem: p for p in folder.glob("*/*.json") if p.parent.name in ("clean", "fault", "reserve")}
    for tid, p in sorted(files.items()):
        r = json.loads(p.read_bytes())
        whole = _sha(json.dumps({k: v for k, v in r.items() if k != "array_files"}, sort_keys=True, separators=(",", ":")).encode())
        lines = told.pop(tid, [])
        if not lines or not lines[-1][2]:
            out.append(f"{tid} was not announced in time")
        elif lines[-1][0] != whole or len({x[1] for x in lines}) > 1:
            out.append(f"{tid} is not the record that was announced")
    return out + [f"{tid} was announced and is gone" for tid in sorted(told)]
