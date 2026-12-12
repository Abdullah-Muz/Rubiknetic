"""D44 live measurement (development seed 29899, plan d22_tour.json, as logs/p185_chain.sh): runs seq_tour.run in
this process, unmodified, for a short prefix (killed by SIGINT from `timeout`), while a sampler thread records every
SAMPLE_S wall seconds: VmRSS, simulated time, and the lengths of the three per-sample containers
(rca_run.RCAArm.log, handoff.Handoff.trace, signals.Monitor.samples). On SIGINT the containers' deep sizes are taken.
Observation only: the thread reads; the only patch is a wrapper on Handoff.__init__ that keeps a reference to the
instance (no simulation call, no RNG draw), so the trajectory is the same as a plain run."""
import json
import sys
import threading
import time
from pathlib import Path

import numpy as np

REPO = Path("/mnt/c/dev/Rubiknetic")
sys.path.insert(0, str(REPO / "experiments" / "D28_g4_planner"))
import seq_tour as ST  # noqa: E402

HO = ST.HO
OUT = Path(sys.argv[1])
SAMPLE_S = 5.0
SEED = 29899
assert SEED in HO.SEEDS_OK
held = {}
_init = HO.Handoff.__init__


def _wrapped(self, arm):
    _init(self, arm)
    held["h"], held["arm"] = self, arm


HO.Handoff.__init__ = _wrapped


def rss_mb():
    for line in open("/proc/self/status"):
        if line.startswith("VmRSS:"):
            return int(line.split()[1]) / 1024.0


def counts():
    h, arm = held.get("h"), held.get("arm")
    if arm is None:
        return {}
    n_sig = sum(len(v) for v in h.mon.samples.values()) if h is not None and h.mon is not None else 0
    return {"sim_t": float(arm.d.time), "rca_log_n": len(arm.log["t"]), "trace_n": len(h.trace) if h else 0,
            "signals_n": n_sig}


def deep(o, seen=None):
    seen = set() if seen is None else seen
    if id(o) in seen:
        return 0
    seen.add(id(o))
    s = sys.getsizeof(o)                  # an ndarray that owns its data includes the data buffer
    if isinstance(o, dict):
        s += sum(deep(k, seen) + deep(v, seen) for k, v in o.items())
    elif isinstance(o, (list, tuple)):
        s += sum(deep(x, seen) for x in o)
    return s


rows = []
stop = threading.Event()


def sampler():
    t0 = time.time()
    while not stop.is_set():
        r = {"wall_s": time.time() - t0, "rss_mb": rss_mb(), **counts()}
        rows.append(r)
        with open(OUT.with_suffix(".jsonl"), "a") as f:
            f.write(json.dumps(r) + "\n")
        stop.wait(SAMPLE_S)


threading.Thread(target=sampler, daemon=True).start()
end = "finished"
try:
    ST.run(SEED, "c1", str(REPO / "experiments" / "D28_g4_planner" / "results" / "compiled" / "d22_tour.json"), 5)
except KeyboardInterrupt:
    end = "SIGINT (time box)"
stop.set()
h, arm = held["h"], held["arm"]
final = {"end": end, "rss_mb": rss_mb(), **counts(),
         "deep_bytes": {"rca_log": deep(arm.log), "handoff_trace": deep(h.trace), "monitor_samples": deep(h.mon.samples)},
         "rca_log_types": {k: type(v[-1]).__name__ + (str(getattr(v[-1], "shape", ""))) for k, v in arm.log.items() if v},
         "trace_row_types": sorted({type(x).__name__ for x in h.trace[-1]}),
         "timestep": float(arm.m.opt.timestep)}
final["deep_bytes_per_entry"] = {"rca_log": final["deep_bytes"]["rca_log"] / max(1, final["rca_log_n"]),
                                 "handoff_trace": final["deep_bytes"]["handoff_trace"] / max(1, final["trace_n"]),
                                 "monitor_samples": final["deep_bytes"]["monitor_samples"] / max(1, final["signals_n"])}
OUT.write_text(json.dumps({"samples": rows, "final": final}, indent=1))
print(json.dumps(final, indent=1))
