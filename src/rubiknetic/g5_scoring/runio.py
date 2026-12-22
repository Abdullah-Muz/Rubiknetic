"""Run-folder file primitives for the G5 scored runner (DRAFT PROPOSAL; NOT IN FORCE).

Ideas from the G4 runner (``experiments/E9_scored_g4/run.py`` on main, G4-frozen; nothing imported) and the G6
runner (``g6_exec.py`` on ``g6-offline-tools``; nothing imported):

  run folder layout   MANIFEST.json, STARTS.txt, BEGUN.txt, LEDGER.txt, <cell>/<tid>.json (+ <tid>.<array>.npz),
                      _interrupted/ (in-flight temporary files and orphan arrays moved there at a resume)
  hash chains         every line of STARTS / BEGUN / LEDGER carries prev_<name>_sha256 = SHA-256 of every byte of the
                      file before it; STARTS lines also carry manifest_sha256. A changed, removed or inserted earlier
                      line breaks every later line. A cut tail is caught by cross-checks (records vs ledger, ledger
                      vs BEGUN) and by the attempt registry's heads file, not by the chain itself.
  record files        arrays first, then the record (listing the arrays' SHA-256), then one LEDGER line; each file is
                      written to a temporary name (exclusive create, fsync) and os.link-ed to its final name (fails
                      if it exists: a record is never overwritten).
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

MANIFEST, STARTS, BEGUN, LEDGER, INTERRUPTED = "MANIFEST.json", "STARTS.txt", "BEGUN.txt", "LEDGER.txt", "_interrupted"
CHAIN_KEY = {STARTS: "prev_starts_sha256", BEGUN: "prev_begun_sha256", LEDGER: "prev_ledger_sha256"}
STOP_POINTS = ("after_array_tmp", "after_array_link", "after_tmp", "after_link", "after_ledger")


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _fsync_dir(d: Path) -> None:
    try:
        fd = os.open(d, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(fd)
    except OSError:
        pass
    finally:
        os.close(fd)


def append_chained(path: Path, obj: dict) -> dict:
    """Appends one JSON line with the file's chain key (fsync); returns the line as written."""
    path = Path(path)
    before = path.read_bytes() if path.exists() else b""
    line = {**obj, CHAIN_KEY[path.name]: sha(before)}
    with open(path, "ab") as f:
        f.write((json.dumps(line, sort_keys=True) + "\n").encode("utf-8"))
        f.flush()
        os.fsync(f.fileno())
    return line


def read_lines(path: Path) -> list[dict]:
    path = Path(path)
    if not path.exists():
        return []
    out = []
    for x in path.read_text(encoding="utf-8").splitlines():
        if x.strip():
            try:
                out.append(json.loads(x))
            except ValueError:
                out.append({"_unparsable": x})
    return out


def chain_problems(path: Path, manifest_bytes: bytes | None = None) -> list[str]:
    """Hash-chain problems of STARTS / BEGUN / LEDGER (STARTS: also manifest_sha256 on every line)."""
    path = Path(path)
    key = CHAIN_KEY[path.name]
    probs, prefix, n = [], b"", 0
    for raw in path.read_bytes().splitlines(keepends=True) if path.exists() else []:
        if not raw.strip():
            prefix += raw
            continue
        n += 1
        try:
            obj = json.loads(raw)
        except ValueError:
            obj = None
        if not isinstance(obj, dict) or obj.get(key) != sha(prefix):
            probs.append(f"{path.name} line {n}: hash chain broken or unparsable (an earlier line was changed, removed "
                         "or inserted)")
        elif path.name == STARTS and manifest_bytes is not None and obj.get("manifest_sha256") != sha(manifest_bytes):
            probs.append(f"{STARTS} line {n}: manifest_sha256 is not the SHA-256 of {MANIFEST}")
        prefix += raw
    return probs


def record_path(out: Path, t: dict) -> Path:
    return Path(out) / t["cell"] / f"{t['tid']}.json"


def array_path(out: Path, t: dict, name: str) -> Path:
    return Path(out) / t["cell"] / f"{t['tid']}.{name}.npz"


def link_new(final: Path, data: bytes, kill=None, at_tmp=False, at_link=False) -> None:
    tmp = final.parent / f".{final.name}.tmp"
    with open(tmp, "xb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    if at_tmp:
        kill()
    os.link(tmp, final)
    if at_link:
        kill()
    os.unlink(tmp)
    _fsync_dir(final.parent)


def write_record_files(out: Path, t: dict, rec: dict, arrays: dict, start_k: int, stop_point: str | None = None,
                       kill=None) -> dict:
    """Arrays, then the record (with array_files), then one chained LEDGER line. ``kill`` simulates a crash at
    ``stop_point`` (tests); default os._exit(3)."""
    kill = kill or (lambda: os._exit(3))
    rp = record_path(out, t)
    rp.parent.mkdir(parents=True, exist_ok=True)
    if rp.exists():
        raise FileExistsError(rp)
    files = {}
    names = sorted(arrays)
    for i, name in enumerate(names):
        last = i == len(names) - 1
        ap = array_path(out, t, name)
        link_new(ap, arrays[name], kill, stop_point == "after_array_tmp" and last,
                 stop_point == "after_array_link" and last)
        files[name] = {"file": ap.name, "sha256": sha(arrays[name])}
    data = json.dumps({**rec, "array_files": files}, indent=1, sort_keys=True).encode("utf-8")
    link_new(rp, data, kill, stop_point == "after_tmp", stop_point == "after_link")
    line = append_chained(Path(out) / LEDGER, {"start": start_k, "tid": t["tid"], "cell": t["cell"],
                                               "sha256": sha(data), "arrays": {n: f["sha256"] for n, f in files.items()},
                                               "reconciled": False, "begun_sha256": file_sha(Path(out) / BEGUN)})
    if stop_point == "after_ledger":
        kill()
    return line


def ledger_problems(out: Path, trials: list[dict]) -> list[str]:
    """Duplicate keys, keys without a record or outside the list, record / array bytes differing from the ledger."""
    by_tid = {t["tid"]: t for t in trials}
    probs, seen = [], {}
    for x in read_lines(Path(out) / LEDGER):
        tid = x.get("tid")
        seen[tid] = seen.get(tid, 0) + 1
        t = by_tid.get(tid)
        if t is None:
            probs.append(f"ledger line for {tid!r}: not a trial of the list")
            continue
        if x.get("cell") != t["cell"]:
            probs.append(f"ledger line for {tid}: cell {x.get('cell')!r} != {t['cell']!r}")
        rp = record_path(out, t)
        if not rp.exists():
            probs.append(f"ledger line for {tid}: the record is missing")
            continue
        if sha(rp.read_bytes()) != x.get("sha256"):
            probs.append(f"record {tid}: SHA-256 differs from the ledger")
        for n, h in (x.get("arrays") or {}).items():
            ap = array_path(out, t, n)
            if not ap.exists() or sha(ap.read_bytes()) != h:
                probs.append(f"record {tid}: array {n} missing or differs from the ledger")
    probs += [f"ledger has {k} lines for {tid}" for tid, k in seen.items() if k > 1]
    return probs


def is_inflight_tmp(rel: str, trials: list[dict]) -> bool:
    """The only temporary files the procedure leaves: <cell>/.<tid>.json.tmp and <cell>/.<tid>.<name>.npz.tmp."""
    parts = Path(rel).parts
    if len(parts) != 2 or not parts[1].startswith(".") or not parts[1].endswith(".tmp"):
        return False
    stem = parts[1][1:-4]
    for t in trials:
        if parts[0] == t["cell"] and (stem == f"{t['tid']}.json" or (stem.startswith(f"{t['tid']}.")
                                                                     and stem.endswith(".npz"))):
            return True
    return False


def orphan_arrays(out: Path, trials: list[dict]) -> list[Path]:
    """Array files of a trial whose record was never linked (a crash between array and record)."""
    found = []
    for t in trials:
        if record_path(out, t).exists():
            continue
        d = Path(out) / t["cell"]
        if d.is_dir():
            found += sorted(p for p in d.glob(f"{t['tid']}.*.npz"))
    return found


def foreign_files(out: Path, trials: list[dict], starts: list[dict]) -> list[str]:
    """Files the procedure never writes (each makes the run INVALID): anything but the four control files, the
    trials' records / arrays, in-flight temporaries, and _interrupted/ files logged in a STARTS line."""
    out = Path(out)
    logged = {o.get("moved_to") for s in starts for o in s.get("orphans", []) or []}
    cells = {t["cell"] for t in trials}
    allowed = {record_path(out, t) for t in trials}
    tids = {(t["cell"], t["tid"]) for t in trials}
    bad = []
    for p in sorted(out.iterdir()) if out.is_dir() else []:
        if p.is_file():
            if p.name not in (MANIFEST, STARTS, BEGUN, LEDGER):
                bad.append(p.name)
        elif p.name == INTERRUPTED:
            bad += [f.relative_to(out).as_posix() for f in sorted(p.rglob("*"))
                    if f.is_file() and f.relative_to(out).as_posix() not in logged]
        elif p.name not in cells:
            bad.append(f"{p.name}/ (not a cell of the list)")
        else:
            for f in sorted(p.iterdir()):
                rel = f.relative_to(out).as_posix()
                if f in allowed or is_inflight_tmp(rel, trials):
                    continue
                if f.name.endswith(".npz") and (p.name, f.name.split(".")[0]) in tids:
                    continue
                bad.append(rel)
    return bad


def plan_resume(out: Path, trials: list[dict], start_k: int) -> dict:
    """What a resume does before it runs anything: in-flight temporaries and orphan arrays -> _interrupted/; a record
    without a ledger line is reconciled (a ledger line with reconciled true) if its arrays match it."""
    out = Path(out)
    orphans, reconciled, probs = [], [], []
    tmps = sorted(p for p in out.glob("*/.*.tmp") if is_inflight_tmp(p.relative_to(out).as_posix(), trials))
    for f in tmps + orphan_arrays(out, trials):
        dest = out / INTERRUPTED / f"k{start_k}__{f.parent.name}__{f.name}"
        orphans.append({"path": f.relative_to(out).as_posix(), "moved_to": dest.relative_to(out).as_posix(),
                        "sha256": sha(f.read_bytes())})
    ledgered = {x.get("tid") for x in read_lines(out / LEDGER)}
    for t in trials:
        rp = record_path(out, t)
        if rp.exists() and t["tid"] not in ledgered:
            data = rp.read_bytes()
            try:
                rec = json.loads(data)
            except ValueError:
                probs.append(f"record {t['tid']} without a ledger line does not parse")
                continue
            arr = {}
            for n, f in (rec.get("array_files") or {}).items():
                ap = array_path(out, t, n)
                if f.get("file") != ap.name or not ap.exists() or sha(ap.read_bytes()) != f.get("sha256"):
                    probs.append(f"record {t['tid']}: array {n} missing or differs from the record")
                arr[n] = f.get("sha256")
            reconciled.append({"tid": t["tid"], "cell": t["cell"], "sha256": sha(data), "arrays": arr})
    return {"orphans": orphans, "reconciled": reconciled, "problems": probs}


def apply_resume(out: Path, plan: dict, start_k: int) -> None:
    out = Path(out)
    for o in plan["orphans"]:
        src, dest = out / o["path"], out / o["moved_to"]
        dest.parent.mkdir(parents=True, exist_ok=True)
        os.link(src, dest)
        os.unlink(src)
    for r in plan["reconciled"]:
        append_chained(out / LEDGER, {"start": start_k, "tid": r["tid"], "cell": r["cell"], "sha256": r["sha256"],
                                      "arrays": r["arrays"], "reconciled": True, "begun_sha256": file_sha(out / BEGUN)})


def file_sha(path: Path) -> str:
    path = Path(path)
    return sha(path.read_bytes() if path.exists() else b"")


def prefix_hashes(path: Path) -> list[str]:
    """SHA-256 of every prefix of the file that ends at a line boundary (the empty prefix first)."""
    path = Path(path)
    out, prefix = [sha(b"")], b""
    for raw in path.read_bytes().splitlines(keepends=True) if path.exists() else []:
        prefix += raw
        if raw.strip():
            out.append(sha(prefix))
    return out


def cross_link_problems(out: Path) -> list[str]:
    """Cross-file links that also cover the LAST line of a file (a chain cannot): every BEGUN line's starts_sha256 is
    the STARTS.txt prefix that ends with the line of its start; every LEDGER line's begun_sha256 is a BEGUN.txt
    prefix at a line boundary, the same or a later one than the previous ledger line's."""
    out = Path(out)
    probs = []
    sp = prefix_hashes(out / STARTS)
    for n, b in enumerate(read_lines(out / BEGUN), 1):
        k = b.get("start")
        if not isinstance(k, int) or not 1 <= k < len(sp) or b.get("starts_sha256") != sp[k]:
            probs.append(f"{BEGUN} line {n}: starts_sha256 is not the {STARTS} content up to its start {k!r} (a "
                         f"{STARTS} line was changed, removed or inserted)")
    bp = prefix_hashes(out / BEGUN)
    pos = {h: i for i, h in enumerate(bp)}
    last = 0
    for n, x in enumerate(read_lines(out / LEDGER), 1):
        i = pos.get(x.get("begun_sha256"))
        if i is None or i < last:
            probs.append(f"{LEDGER} line {n}: begun_sha256 is not a {BEGUN} prefix in order (a {BEGUN} line was "
                         "changed, removed or inserted)")
        else:
            last = i
    return probs


def write_manifest(out: Path, body: dict) -> bytes:
    """Atomic first-start manifest (os.link fails if one exists: one first start only)."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    data = json.dumps({**body, "created": now()}, indent=1, sort_keys=True).encode("utf-8")
    tmp = out.parent / f".{out.name}.{MANIFEST}.tmp"
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.link(tmp, out / MANIFEST)
    os.unlink(tmp)
    return data
