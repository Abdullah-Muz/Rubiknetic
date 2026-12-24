"""D62, pressing (P): saving, reading back and checking the files of a branch or a whole tour (PROPOSAL; UNSCORED; 2026-12-24). No MuJoCo, no judgement: names of what is missing, never a value.

The straight-cube test lost its first start because an object that JSON does not know was in a turn's result. ``plain`` writes everything; every file is read back by the same functions that the reading uses.
"""
from __future__ import annotations

import dataclasses
import hashlib
import json
import os
from pathlib import Path

import numpy as np

LONG = 20000
SQ = tuple(f"SQ{i}" for i in range(1, 7))
TURN = ("TP", "TA", "TURN", "TR")
TRACE_COLS = 28                               # handoff.py's trace: 0 time, 1 phase, 3 and 4 force on arm A's pads, 5 and 6 on B's, 7 to 9 the cube in A's grip (mm)


def plain(x, above: tuple = ()):
    """Anything as what JSON knows; numbers stay the same to the last bit; nothing raises."""
    if x is None or isinstance(x, (bool, str)):
        return x
    if isinstance(x, (int, float)):
        return x if type(x) in (int, float) else float(x) if isinstance(x, float) else int(x)
    if isinstance(x, np.generic):
        return plain(x.item(), above) if not isinstance(x.item(), np.generic) else str(x)
    if id(x) in above or len(above) > 40:
        return "<seen above>"
    up = (*above, id(x))
    if isinstance(x, np.ndarray):
        return plain(x.tolist(), up) if x.size <= LONG else {"array": list(x.shape), "sha256": hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest()}
    if isinstance(x, dict):
        return {k if isinstance(k, str) else str(plain(k)): plain(v, up) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [plain(v, up) for v in x]
    if isinstance(x, (set, frozenset)):
        return [plain(v, up) for v in sorted(x, key=repr)]
    if dataclasses.is_dataclass(x) and not isinstance(x, type):
        return {"type": type(x).__name__, **{f.name: plain(getattr(x, f.name, None), up) for f in dataclasses.fields(x)}}
    try:
        return {"type": type(x).__name__, "text": str(x)[:300]}
    except Exception:  # noqa: BLE001
        return {"type": type(x).__name__}


def write(path: Path, data: bytes) -> None:
    """All or nothing: a file under its final name is complete. An existing one is never replaced."""
    if path.exists():
        raise FileExistsError(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    with open(part, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(part, path)


def save(folder: Path, name: str, record: dict, arrays: dict) -> None:
    import io
    buf = io.BytesIO()
    np.savez_compressed(buf, **arrays)
    write(folder / f"{name}.npz", buf.getvalue())
    write(folder / f"{name}.json", (json.dumps(plain(record), indent=1) + "\n").encode())


def load(folder: Path, name: str) -> tuple[dict, dict]:
    with np.load(folder / f"{name}.npz") as z:
        arrays = {k: z[k] for k in z.files}
    return json.loads((folder / f"{name}.json").read_bytes()), arrays


def _finite(x) -> bool:
    try:
        return bool(np.size(x)) and bool(np.isfinite(np.asarray(x, float)).all())
    except (TypeError, ValueError):
        return False


def lacks(folder: Path, name: str) -> list[str]:
    """What a branch's files lack. A simulation that failed by itself (``failed``) is complete: that is its result."""
    try:
        r, z = load(folder, name)
    except Exception as e:  # noqa: BLE001  (a broken file fails in many ways)
        return [f"{name}: {type(e).__name__}"]
    if r.get("failed"):
        return []
    tag, out = r.get("tag"), []
    names = [f"{p}_{tag}" for p in SQ + (TURN if r.get("with_turn") else ())]
    out += [f"phase {n}" for n in names if not isinstance((r.get("phases") or {}).get(n), dict)]
    for n in [r.get("start")] + names:
        p = (r.get("poses") or {}).get(n, {}).get("A", {})
        if not (_finite(p.get("p_mm")) and np.shape(p.get("R")) == (3, 3) and _finite(p.get("R"))):
            out.append(f"place of the cube after {n}")
    lg = r.get("log") or {}
    if lg.get("side") not in ("+x", "+y", "-y") or not lg.get("pushes") or not all("end" in p for p in lg["pushes"]) or not isinstance(lg.get("contact"), bool):
        out.append("arm B's own log of the pushes")
    if r.get("with_turn"):
        m = (r.get("turn") or {}).get("move")
        out += [f"turn: {k}" for k in ("core_rot_deg", "nontarget_drift_deg", "core_slip_mm", "turn_error_deg") if not (isinstance(m, dict) and _finite(m.get(k)))]
        if not isinstance((r.get("turn") or {}).get("R2"), dict):
            out.append("turn: R2")
    t = z.get("trace")
    if t is None or t.ndim != 2 or t.shape[1] != TRACE_COLS or not len(t) or not np.isfinite(t[:, [0, 3, 4, 7, 8, 9]]).all():
        out.append("trace")
    if not _finite(r.get("sim_s")) or not isinstance(r.get("identity"), dict) or not isinstance(r.get("cell"), dict):
        out.append("sim_s, identity or cell")
    return out


def lacks_tour(folder: Path) -> list[str]:
    try:
        r, z = load(folder, "tour")
    except Exception as e:  # noqa: BLE001
        return [f"tour: {type(e).__name__}"]
    if r.get("failed"):
        return []
    out = [k for k in ("phases", "phase_end_core_pose", "turn_logs", "press", "press_log", "ops", "ops_completed", "identity", "sim_time_s") if r.get(k) in (None, {}, [])]
    out += [f"pressing before {t}" for t in (r.get("turn_logs") or {}) if t not in (r.get("press_log") or {}) or f"SQ6_{t}" not in (r.get("phases") or {})]
    return out + ([] if "tr" in z and len(z["tr"]) else ["trace"])
