"""D44: pilot RSS fit vs the per-sample sizes measured by synthetic_sizes.py (RSS mode) and, if present, live_29899.json."""
import json
from pathlib import Path

import numpy as np

H = Path(__file__).resolve().parent
P = json.loads((H / "npz_inspect.json").read_text())
x = np.array([v["sim_time_s"] for v in P.values()])
y = np.array([v["peak_rss_mb"] for v in P.values()])
b, a = np.polyfit(x, y, 1)
fit = {"intercept_MiB": a, "slope_MiB_per_sim_s": b, "max_abs_resid_MiB": float(np.abs(y - (a + b * x)).max())}
rate_trace = float(np.mean([v["trace_rows_per_s"] for v in P.values()]))     # handoff trace rows / sim s
rate_sig = float(np.mean([v["signal_samples_per_s"] for v in P.values()]))   # monitor samples / sim s
rate_rca = 200.0                                                              # every 10 control steps at dt 0.5 ms
S = {}
for line in (H / "synthetic_sizes.jsonl").read_text().splitlines():
    r = json.loads(line)
    S.setdefault(r["which"], {})[r["mode"]] = r
items = {
    "rca_run.RCAArm.log (24 lists, never read in a tour)": S["rca"]["rss"]["rss_bytes_per_sample"] * rate_rca,
    "handoff.Handoff.trace (28-element lists)": S["trace"]["rss"]["rss_bytes_per_sample"] * rate_trace,
    "signals.Monitor.samples (7-key dicts)": S["signals"]["rss"]["rss_bytes_per_sample"] * rate_sig,
    "end of tour: np.array(trace) + export() copies alive at the peak": (224 * rate_trace + 88 * rate_sig),
}
items = {k: v / 2**20 for k, v in items.items()}
out = {"pilot_fit": fit, "rates_per_sim_s": {"trace": rate_trace, "signals": rate_sig, "rca_log": rate_rca},
       "MiB_per_sim_s": items, "sum_MiB_per_sim_s": sum(items.values()),
       "explained_fraction": sum(items.values()) / b}
lv = H / "live_29899.json"
if lv.exists():
    L = json.loads(lv.read_text())
    s = [r for r in L["samples"] if r.get("sim_t") is not None and r.get("rca_log_n", 0) > 0]
    if len(s) >= 2:
        t = np.array([r["sim_t"] for r in s])
        out["live"] = {"rss_slope_MiB_per_sim_s": float(np.polyfit(t, [r["rss_mb"] for r in s], 1)[0]),
                       "rca_log_per_sim_s": float(np.polyfit(t, [r["rca_log_n"] for r in s], 1)[0]),
                       "trace_per_sim_s": float(np.polyfit(t, [r["trace_n"] for r in s], 1)[0]),
                       "signals_per_sim_s": float(np.polyfit(t, [r["signals_n"] for r in s], 1)[0]),
                       "sim_span_s": float(t[-1] - t[0]), "final": L["final"]}
(H / "reconcile.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
