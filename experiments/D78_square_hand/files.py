"""D78: writing a file whole or not at all, and reading it back. ``plain``, ``write``, ``save``, ``load`` are taken word for word from D62's press_files.py (branch g4-repair-design), written after the first start of P-233 was lost to an object that JSON does not know."""
from __future__ import annotations

import dataclasses
import hashlib
import json
import os
from pathlib import Path

import numpy as np

LONG = 20000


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
