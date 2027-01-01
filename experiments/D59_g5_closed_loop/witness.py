"""D59 revision 7: the course of a run, written outside the run folder (review findings E2, N2 to N4; DEVELOPMENT; UNSCORED; 2026-12-24).

One JSON line per event in ``<registry>_witness.jsonl`` beside the attempt registry. Every line has the attempt, its time, and the SHA-256 of all bytes before it.

  start    a start of the runner: number, SHA-256 of the manifest and of the isolation report
  begin    a tour begins. Written BEFORE the tour, so that a tour which is stopped by hand leaves a line
  record   a tour is finished. Written BEFORE the record itself, so that no kill can leave a record without its line. ``record_sha256``: the whole
           content of the record; ``result_sha256``: the same without the number and the time of the start
  stopped  the tour ended without a record: reason, and what had been seen of it (checks, length and SHA-256 of the frames so far). After a kill the next start writes the
           line from the frames that are still there (``late``)
  network  one failed try to reach the remote: its number and the reason
  repair   half a line, left by a kill, was cut off at a start (its SHA-256 and length)
``late``: true if a later start had to add the line. A late line proves nothing about its record.

What the lines mean for a run (``compare``):
  * a record that is not the witnessed one, a witnessed record that is gone, a tour or start that only one side knows: INVALID
  * a tour that was begun more than once counts (plan section 5.3: same trial, same seeds) and is reported. If it had already been FINISHED once, the
    second result must be the same to the last bit, otherwise INVALID: nobody may choose between two results
  * a tour that was stopped begins with the same seeds, so its repeat must show the same pictures up to the stop, byte for byte, otherwise INVALID. If it had been
    seen to its end already, or nothing is known of it, the repeat proves nothing: ``doubtful``. What a doubtful tour counts is not decided
    (DESIGN_REVISION_6.md, section 3); until then registered data are INCOMPLETE
  * registered data: every record needs a line that is not late, on the remote branch (``pushed.py``)

**The local file alone proves nothing**, because whoever can change the run folder can change this file as well.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

from rubiknetic.g5_scoring import runio as IO

KINDS = {"start": {"k", "manifest_sha256", "isolation_sha256"}, "begin": {"tid", "start"}, "record": {"tid", "start", "record_sha256", "result_sha256"},
         "stopped": {"tid", "start", "reason", "checks", "frames_bytes", "frames_sha256"}, "network": {"number", "reason"}, "repair": {"cut_bytes", "cut_sha256"}}
COMMON = {"kind", "attempt_id", "time", "late", "prev_sha256"}


def path_of(registry: Path) -> Path:
    registry = Path(registry)
    return registry.with_name(registry.stem + "_witness.jsonl")


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def content_sha256(record: dict, without=()) -> str:
    """SHA-256 of a record's content, whatever its spaces and order. ``array_files`` is added by the file writer and is empty here."""
    return _sha(json.dumps({k: v for k, v in record.items() if k not in ("array_files", *without)}, sort_keys=True, separators=(",", ":")).encode())


def _content(record) -> dict:
    return record if isinstance(record, dict) else json.loads(Path(record).read_bytes())


def write(registry: Path, kind: str, attempt_id: str, late: bool = False, **fields) -> None:
    if set(fields) != KINDS[kind]:
        raise ValueError(f"witness line {kind}: {sorted(fields)}")
    p = path_of(registry)
    line = {"kind": kind, "attempt_id": attempt_id, "time": IO.now(), "late": late, "prev_sha256": _sha(p.read_bytes() if p.exists() else b""), **fields}
    with open(p, "ab") as f:
        f.write((json.dumps(line, sort_keys=True) + "\n").encode())
        f.flush()
        os.fsync(f.fileno())


def add(registry: Path, attempt_id: str, tid: str, record, start: int, late: bool = False) -> None:
    """The line of a finished tour; ``record``: its content or its file."""
    r = _content(record)
    write(registry, "record", attempt_id, late, tid=tid, start=start, record_sha256=content_sha256(r), result_sha256=content_sha256(r, ("start", "time")))


def repair(registry: Path, attempt_id: str) -> bool:
    """Cuts half a line at the end of the file and says so in a line of its own. Everything before it stays as it is."""
    p = path_of(registry)
    raw = p.read_bytes() if p.exists() else b""
    end = raw.rfind(b"\n") + 1
    if end == len(raw):
        return False
    with open(p, "r+b") as f:
        f.truncate(end)
        f.flush()
        os.fsync(f.fileno())
    write(registry, "repair", attempt_id, cut_bytes=len(raw) - end, cut_sha256=_sha(raw[end:]))
    return True


def parse(raw: bytes, attempt_id: str) -> tuple[list[dict], list[str]]:
    """(lines of one attempt, problems) of a witness file."""
    rows, before = [], hashlib.sha256()
    for n, part in enumerate(raw.splitlines(keepends=True), 1):
        try:
            x = json.loads(part)
            ok = part.endswith(b"\n") and x["prev_sha256"] == before.hexdigest() and set(x) == COMMON | KINDS[x["kind"]] and type(x["late"]) is bool
        except (ValueError, KeyError, TypeError):
            ok = False
        if not ok:
            return rows, [f"witness line {n}: the chain is broken" if part.endswith(b"\n") else f"witness line {n} is cut off; the next start repairs it"]
        before.update(part)
        if x["attempt_id"] == attempt_id:
            rows.append(x)
    return rows, []


def of(rows: list[dict], kind: str) -> list[dict]:
    return [x for x in rows if x["kind"] == kind]


def read(p: Path, attempt_id: str) -> tuple[list[dict], list[str]]:
    return parse(Path(p).read_bytes() if Path(p).exists() else b"", attempt_id)


def frames_of(out: Path, tid: str) -> Path:
    return Path(out).with_name(Path(out).name + "_frames") / f"{tid}.frames"


def pictures_in(raw: bytes) -> int:
    """Number of whole pictures at the beginning of a frame file (``frame_store``: a JSON line, then ``bytes`` bytes)."""
    n = at = 0
    while (end := raw.find(b"\n", at)) >= 0:
        try:
            x = json.loads(raw[at:end])
            at = end + 1 + x["bytes"]
        except (ValueError, KeyError, TypeError):
            break
        if at > len(raw):
            break
        n += x.get("entry") == "frame"
    return n


def stop(registry: Path, attempt_id: str, tid: str, start: int, reason: str, frames: Path | None, late: bool = False) -> None:
    """``frames``: the file as it is now; None: the tour had not begun to look. A file without a single whole picture says nothing about what was seen, so it is entered
    like a file that is gone (T2)."""
    raw = b"" if frames is None else frames.read_bytes() if frames.exists() else None
    if frames is not None and raw is not None and pictures_in(raw) == 0:
        raw = None
    n = None if raw is None else raw.count(b'"entry": "scene"')
    write(registry, "stopped", attempt_id, late, tid=tid, start=start, reason=reason, checks=n, frames_bytes=None if raw is None else len(raw), frames_sha256=None if raw is None else _sha(raw))


def seen_before(rows: list[dict], begun: set, out: Path | None) -> tuple[dict, list[str], list[str]]:
    """({tour: [its earlier runs]}, doubtful tours, problems). ``seen``: part / all / nothing known / other pictures / finished.
    A beginning without a whole picture is a beginning of every tour, so it proves nothing: nothing known (T2). Only the runner itself, in time, may say that a tour had not begun to look."""
    ends = {(x["tid"], x["start"]): x for x in [*of(rows, "stopped"), *of(rows, "record")]}
    stops, doubt, probs = {}, [], []
    for tid in sorted({t for t, _ in begun}):
        runs = sorted(k for t, k in begun if t == tid)
        last = frames_of(out, tid) if out is not None else None
        raw = last.read_bytes() if last is not None and last.exists() else None
        for k in runs[:-1]:
            x = ends.get((tid, k))
            if x is not None and x["kind"] == "record":
                seen = "finished"
            elif x is None or x["frames_bytes"] is None or raw is None or (x["frames_bytes"] == 0 and x["late"]) or (x["frames_bytes"] and not pictures_in(raw[:x["frames_bytes"]])
                                                                                                                        and _sha(raw[:x["frames_bytes"]]) == x["frames_sha256"]):
                seen = "nothing known"
            elif _sha(raw[:x["frames_bytes"]]) != x["frames_sha256"]:
                seen = "other pictures"
                probs.append(f"{tid}: the repeat does not show what was seen before the stop of start {k}")
            else:
                seen = "all" if x["frames_bytes"] == len(raw) else "part"
            stops.setdefault(tid, []).append({"start": k, "reason": x["reason"] if x is not None and x["kind"] == "stopped" else None, "late": bool(x and x["late"]),
                                              "checks": x["checks"] if x is not None and x["kind"] == "stopped" else None, "seen": seen})
            if seen in ("all", "nothing known") and tid not in doubt:
                doubt.append(tid)
    return stops, doubt, probs


def refusals(registry: Path, attempt_id: str, records: dict) -> list[str]:
    """What forbids a further start: a broken file, or a record that is not the witnessed one."""
    probs = read(path_of(registry), attempt_id)[1]
    return probs or [p for p in compare(path_of(registry), attempt_id, records)[0] if "the one that was witnessed" in p]


def catch_up(registry: Path, attempt_id: str, out: Path, records: dict, k: int) -> None:
    """At start ``k``: adds the lines that a kill has prevented, marked ``late``."""
    rows = read(path_of(registry), attempt_id)[0]
    known = {x["k"] for x in of(rows, "start")}
    for s in IO.read_lines(Path(out) / IO.STARTS):
        if s["k"] not in known and s["k"] < k:
            write(registry, "start", attempt_id, late=True, k=s["k"], manifest_sha256=s["manifest_sha256"], isolation_sha256=None)
    known = {(x["tid"], x["start"]) for x in of(rows, "begin")}
    for b in IO.read_lines(Path(out) / IO.BEGUN):
        if (b["tid"], b["start"]) not in known:
            write(registry, "begin", attempt_id, late=True, tid=b["tid"], start=b["start"])
    ended = {(x["tid"], x["start"]) for x in [*of(rows, "record"), *of(rows, "stopped")]}
    for b in IO.read_lines(Path(out) / IO.BEGUN):
        if (b["tid"], b["start"]) not in ended and b["tid"] not in records:
            stop(registry, attempt_id, b["tid"], b["start"], "no word: killed, or the power failed", frames_of(out, b["tid"]), late=True)
    known = {x["tid"] for x in of(rows, "record")}
    for tid, p in records.items():
        if tid not in known:
            add(registry, attempt_id, tid, p, _content(p)["start"], late=True)


def compare(p, attempt_id: str, records: dict, out: Path | None = None) -> tuple[list[str], dict]:
    """``p``: the file, or its bytes; ``records``: {tour: path}; ``out``: the run folder, whose lists of starts and begun tours are compared as well.
    A file without any line of this attempt is reported (every record is ``missing``), not refused."""
    rows, probs = parse(p, attempt_id) if isinstance(p, bytes) else read(p, attempt_id)
    done: dict[str, list] = {}
    for x in of(rows, "record"):
        done.setdefault(x["tid"], []).append(x)
    for tid, lines in done.items():
        if tid not in records:
            probs.append(f"{tid}: the witness knows a record that is gone")
        elif content_sha256(_content(records[tid])) != lines[-1]["record_sha256"]:
            probs.append(f"{tid}: the record is not the one that was witnessed")
        elif len({x["result_sha256"] for x in lines}) > 1:
            probs.append(f"{tid}: a finished tour was run again and gave another result")
    begun = {(x["tid"], x["start"]) for x in of(rows, "begin")}
    if rows and out is not None:
        there = {(b.get("tid"), b.get("start")) for b in IO.read_lines(Path(out) / IO.BEGUN)}
        probs += [f"{t}: start {k} of this tour stands only in the {'witness' if (t, k) in begun else 'run folder'}" for t, k in sorted(begun ^ there, key=str)]
        starts, man = {x["k"]: x for x in of(rows, "start")}, _sha((Path(out) / IO.MANIFEST).read_bytes())
        n = len(IO.read_lines(Path(out) / IO.STARTS))
        if sorted(starts) != list(range(1, n + 1)) or len(of(rows, "start")) != n or any(x["manifest_sha256"] != man for x in starts.values()):
            probs.append("the starts in the witness are not those of the run folder")
    times: dict[str, int] = {}
    for tid, _ in begun:
        times[tid] = times.get(tid, 0) + 1
    stops, doubt, more = seen_before(rows, begun, out) if out is not None else ({}, [], [])
    probs += more
    return probs, {"lines": len(done), "missing": sorted(set(records) - set(done)), "late": sorted(t for t, x in done.items() if x[-1]["late"]),
                   "restarted": {t: n for t, n in sorted(times.items()) if n > 1}, "finished_twice": sorted(t for t, x in done.items() if len(x) > 1),
                   "stops": stops, "doubtful": doubt, "network_failures": len(of(rows, "network")), "repaired": len(of(rows, "repair"))}
