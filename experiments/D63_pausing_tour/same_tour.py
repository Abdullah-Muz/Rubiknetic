"""D63: are two tours the same, bit for bit? For the toy now, later for a pausing tour against a stored G4 record (PROPOSAL; UNSCORED; 2026-12-24)."""
from __future__ import annotations

import json

import numpy as np

# what a pause may change in a record: where the plan came from, and nothing about the tour
FREE = ("plan", "plan_meta", "moves", "wall_s")


def _bits(a) -> bytes:
    a = np.ascontiguousarray(a)
    return str((a.dtype, a.shape)).encode() + a.tobytes()


def differences(rec_a: dict, arrays_a: dict, rec_b: dict, arrays_b: dict, free=FREE) -> list[str]:
    """[] if both tours are the same. ``arrays``: {"trace": {...}, "signals": {...}} as ``seq_tour.split_arrays`` gives them: robot signals with their noise, forces, poses, phases."""
    out = []
    for part in sorted(arrays_a.keys() | arrays_b.keys()):
        a, b = arrays_a.get(part, {}), arrays_b.get(part, {})
        for k in sorted(a.keys() | b.keys()):
            if k not in a or k not in b:
                out.append(f"{part} {k}: only in one")
            elif _bits(np.asarray(a[k])) != _bits(np.asarray(b[k])):
                x, y = np.asarray(a[k]), np.asarray(b[k])
                n = min(len(x), len(y)) if x.ndim and y.ndim else 0
                first = next((i for i in range(n) if _bits(x[i]) != _bits(y[i])), n)
                out.append(f"{part} {k}: first difference at row {first} of {n}")
    text = lambda x: json.dumps(x, sort_keys=True, default=float)  # noqa: E731
    out += [f"record {k}" for k in sorted(rec_a.keys() | rec_b.keys()) if k not in free and text(rec_a.get(k, "missing")) != text(rec_b.get(k, "missing"))]
    return out
