"""TEST SUPPORT ONLY (not used by any runner, verdict or tool). Since REVIEW2 C1 (2026-12-22) every G6 run logs the
SHA-256s of each record it writes in the attempt registry, and the verdict checks them. Several tests emulate "the
runner wrote a different record" by editing a record and its LEDGER line consistently; ``relog`` completes that
emulation by rewriting the run's record lines in the registry to the record files' current SHA-256s, then rebuilding
the hash chain and the heads file. It is exactly the consistent registry rewrite that the files cannot reveal
(``g6_integrity.LIMIT``), so it must never be called outside tests. Folder anchors (STARTS line 1) of attempts
declared AFTER a changed line are not updated: use it only where the run is the last declaration that matters."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import g6_integrity as GI  # noqa: E402


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _attempt_id(out: Path):
    raw = (Path(out) / "STARTS.txt").read_text(encoding="utf-8").splitlines()
    return json.loads(raw[0]).get("attempt_id") if raw else None


def find_registry(out: Path, registry=None) -> Path:
    """The registry declaring ``out``'s attempt: ``registry`` if given, else the plan-root default of a folder above
    ``out`` or of a sibling folder of one of them (tests keep their plans beside the run folder)."""
    if registry is not None:
        return Path(registry)
    aid = _attempt_id(out)
    for p in list(Path(out).resolve().parents)[:3]:
        for root in [p] + sorted(x for x in p.iterdir() if x.is_dir()):
            reg = GI.registry_path(root)
            if reg.exists() and any(x.get("attempt_id") == aid for x in GI.read_registry(reg)):
                return reg
    raise FileNotFoundError(f"no attempt registry declares {out}")


def relog(out: Path, registry=None) -> Path:
    out = Path(out)
    reg = find_registry(out, registry)
    aid = _attempt_id(out)
    lines = [json.loads(x) for x in reg.read_text(encoding="utf-8").splitlines() if x.strip()]
    for x in lines:
        if x.get("kind") in GI.RECORD_EVENT_KINDS and x.get("of_attempt") == aid:
            p = out / str(x["exp"]) / f"{x['tid']}.json"
            if not p.is_file():
                continue
            x["record_sha256"] = _sha(p.read_bytes())
            x["arrays"] = {n: _sha((out / str(x["exp"]) / f"{x['tid']}.{n}.npz").read_bytes())
                           for n in (x.get("arrays") or {})
                           if (out / str(x["exp"]) / f"{x['tid']}.{n}.npz").is_file()}
    raw, heads = b"", b""
    for i, x in enumerate(lines, 1):
        line = (json.dumps({**x, "prev_attempt_sha256": _sha(raw)}, sort_keys=True) + "\n").encode("utf-8")
        raw += line
        heads += (json.dumps({"n_lines": i, "registry_sha256": _sha(raw), "line_sha256": _sha(line),
                              "prev_head_sha256": _sha(heads)}, sort_keys=True) + "\n").encode("utf-8")
    reg.write_bytes(raw)
    GI.heads_path(reg).write_bytes(heads)
    return reg
