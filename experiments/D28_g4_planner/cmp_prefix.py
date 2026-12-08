"""Bitwise prefix comparison of two seq_tour runs (trace_*.npz, signals_*.npz): the NEW run (shorter, e.g.
--stop-after 5) must equal the REFERENCE run's first rows in every array it has. P-181 step 4: the modified executor's
clean path must reproduce 19abe86 / turn_dev4 bit for bit.

Usage: python cmp_prefix.py NEW_DIR REF_DIR TAG    (TAG e.g. 29899_c1; files trace_TAG.npz, signals_TAG.npz)
"""
import json
import sys
from pathlib import Path

import numpy as np


def cmp(new: Path, ref: Path) -> dict:
    a, b = np.load(new, allow_pickle=True), np.load(ref, allow_pickle=True)
    rows, ok = {}, True
    for k in a.files:
        x = a[k]
        if k == "phases" or x.dtype.kind not in "fiub":          # phase-name list: names may be appended (step 4)
            continue
        if k not in b.files:
            rows[k] = "missing in reference"
            ok = False
            continue
        y = b[k]
        if x.ndim == 0 or y.ndim == 0:
            same = np.array_equal(x, y)
        else:
            n = len(x)
            same = x.shape[1:] == y.shape[1:] and n <= len(y) and np.array_equal(x, y[:n])
        if not same:
            ok = False
            m = min(len(x), len(y)) if x.ndim and y.ndim else 0
            first = None
            if m and x.shape[1:] == y.shape[1:]:
                d = np.flatnonzero(np.any((x[:m] != y[:m]).reshape(m, -1), axis=1))
                first = int(d[0]) if d.size else None
            rows[k] = {"new": list(x.shape), "ref": list(y.shape), "first_diff_row": first}
    return {"file": new.name, "arrays_compared": sum(1 for k in a.files if k != "phases"), "diffs": rows,
            "prefix_equal": ok}


def main() -> None:
    new, ref, tag = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    out = [cmp(new / f"{p}_{tag}.npz", ref / f"{p}_{tag}.npz") for p in ("trace", "signals")]
    res = {"tag": tag, "new": str(new), "ref": str(ref), "results": out, "pass": all(r["prefix_equal"] for r in out)}
    print("CMP_PREFIX", json.dumps(res))


if __name__ == "__main__":
    main()
