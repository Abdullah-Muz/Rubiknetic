"""D44: shapes/dtypes of the D10 pilot .trace.npz / .signals.npz and per-record sim_time_s, peak_rss_mb (read-only)."""
import json
import sys
from pathlib import Path

import numpy as np

D = Path("/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_d10/run/results/D10")
out = {}
for js in sorted(D.glob("s*.json")):
    tag = js.stem
    r = json.loads(js.read_text())
    e = {"sim_time_s": r.get("sim_time_s"), "peak_rss_mb": r.get("peak_rss_mb"), "wall_s": r.get("wall_s"),
         "magnet_steps": (r.get("magnets") or {}).get("steps")}
    z = np.load(D / f"{tag}.trace.npz")
    e["trace"] = {k: [list(z[k].shape), str(z[k].dtype)] for k in z.files}
    s = np.load(D / f"{tag}.signals.npz")
    n_sig = 0
    nkeys = 0
    nbytes = 0
    phases = set()
    for k in s.files:
        a = s[k]
        nbytes += a.nbytes
        if k.endswith("|t"):
            n_sig += a.shape[0]
            phases.add(k.split("|")[0])
        nkeys += 1
    e["signals"] = {"n_keys": nkeys, "n_phases": len(phases), "n_samples": n_sig, "nbytes": nbytes}
    e["trace_rows"] = int(z["tr"].shape[0])
    e["trace_cols"] = int(z["tr"].shape[1])
    if e["sim_time_s"]:
        e["trace_rows_per_s"] = e["trace_rows"] / e["sim_time_s"]
        e["signal_samples_per_s"] = n_sig / e["sim_time_s"]
        if e["magnet_steps"]:
            e["steps_per_s"] = e["magnet_steps"] / e["sim_time_s"]
    out[tag] = e
print(json.dumps(out, indent=1))
Path(sys.argv[1]).write_text(json.dumps(out, indent=1))
