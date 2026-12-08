"""P-181 R2 calibration (offline, recorded clean turns only): arm B's measured aperture while it holds a layer.

For every TURN_* phase in the given signal logs (D26 signals_*.npz, 200 Hz robot-side channels), take the closed
stretch (apB < CLOSED_MM continuously, the longest such run), drop TRIM_START_S after the close (grasp ringing) and
TRIM_END_S before the open, and report min / max of apB per turn. The kept stretch (~1.36 s) approximates the 1 s
quarter-turn roll plus its 0.3 s hold (`INFERENCE`: the roll start is not logged in these records). The R2 band is proposed from these values; no fault run is used.

Usage: python r2_calib.py <signals npz> ... [--json out.json]
"""
import argparse
import json
import re
from pathlib import Path

import numpy as np

CLOSED_MM, TRIM_START_S, TRIM_END_S = 60.0, 1.0, 0.4   # start trim skips grasp-close ringing (peaks sat there)


def closed_run(a: np.ndarray) -> tuple[int, int] | None:
    m = a < CLOSED_MM
    best, i = None, 0
    while i < len(m):
        if m[i]:
            j = i
            while j < len(m) and m[j]:
                j += 1
            if best is None or j - i > best[1] - best[0]:
                best = (i, j)
            i = j
        else:
            i += 1
    return best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--json", default=None)
    a_ = ap.parse_args()
    rows = []
    for f in a_.files:
        z = np.load(f)
        for key in z.files:
            mt = re.fullmatch(r"(TURN_t[^|]*)\|apB", key)
            if not mt:
                continue
            ph = mt.group(1)
            t, a = z[f"{ph}|t"], z[key]
            run = closed_run(a)
            if run is None:
                rows.append({"file": Path(f).name, "phase": ph, "closed": False})
                continue
            dt = float(np.median(np.diff(t)))
            seg = a[run[0] + int(round(TRIM_START_S / dt)): run[1] - int(round(TRIM_END_S / dt))]
            rows.append({"file": Path(f).name, "phase": ph, "closed": True, "n": int(seg.size),
                         "dur_s": round(seg.size * dt, 3), "min": round(float(seg.min()), 3),
                         "max": round(float(seg.max()), 3), "median": round(float(np.median(seg)), 3)})
    ok = [r for r in rows if r["closed"]]
    lo, hi = min(r["min"] for r in ok), max(r["max"] for r in ok)
    for r in rows:
        print(r)
    summ = {"turns": len(rows), "closed": len(ok), "apB_min_mm": lo, "apB_max_mm": hi,
            "median_of_medians_mm": round(float(np.median([r["median"] for r in ok])), 3),
            "closed_mm": CLOSED_MM, "trim_start_s": TRIM_START_S, "trim_end_s": TRIM_END_S}
    print("SUMMARY", json.dumps(summ))
    if a_.json:
        Path(a_.json).write_text(json.dumps({"summary": summ, "rows": rows}, indent=1))


if __name__ == "__main__":
    main()
