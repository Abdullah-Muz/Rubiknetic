"""D44 (no simulation): bytes per sample of the three per-sample Python structures found by code reading, built with
the same element types and shapes as the code that fills them (numpy scalars where the code unpacks arrays), measured
two ways: tracemalloc (allocated bytes, incl. numpy data buffers) and the RSS delta (VmRSS) for N samples.

  A  handoff.Handoff.trace          one 28-element Python list per TRACE_EVERY=10 steps (200 Hz)
  B  signals.Monitor.samples        one dict of 7 entries (2 ndarray(3), 5 floats) per 200 Hz sample
  C  rca_run.RCAArm.log             24 parallel lists, one entry each per EVERY=10 control steps (200 Hz)
"""
import gc
import json
import sys
import tracemalloc

import numpy as np

N = int(sys.argv[2]) if len(sys.argv) > 2 else 20000      # 20000 samples = 100 simulated seconds at 200 Hz
rng = np.random.default_rng(0)


def rss_kb():
    for line in open("/proc/self/status"):
        if line.startswith("VmRSS:"):
            return int(line.split()[1])


def mk_trace(n):                     # handoff.py:138
    out = []
    for i in range(n):
        f = rng.normal(size=4)
        pA, pB, ft, x1, x2, x3 = (rng.normal(size=3) for _ in range(6))
        out.append([float(i * 0.005), 3, 2, *f, *(pA * 1e3), *(pB * 1e3), float(x3[2] * 1e3), *ft,
                    float(rng.normal()), float(rng.normal()), *(x1 * 1e3), *(x2 * 1e3), *(x3 * 1e3)])
    return out


def mk_signals(n):                   # signals.py Monitor.sample/tick
    S = {}
    for i in range(n):
        R = rng.normal(size=(3, 3))
        f = rng.normal(size=3) + rng.normal(0, 0.1, 3)
        t = rng.normal(size=3) + rng.normal(0, 0.1, 3)
        s = {"t": float(i * 0.005), "f": R @ f, "tau": np.array(t), "apA": float(rng.normal()),
             "apB": float(rng.normal()), "track_mm": float(np.linalg.norm(rng.normal(size=3)) * 1e3),
             "padA_z": float(abs(rng.normal()))}
        S.setdefault(f"P{i // 700}", []).append(s)        # ~700 samples per phase (98744 samples / 148 phases)
    return S


KEYS = ("t", "move", "phase", "core_rv", "cub_rv", "padA_rv", "padA_dp", "tauH", "tauU_padB", "tauU_padA", "FnA",
        "FnB", "uq", "uqd", "j7", "j7tau", "ftz", "nU", "core_w", "tauCube_padA", "tauCube_padB", "tauCube_grav",
        "act", "coreU_vs_Baxis_deg")


def mk_rca(n):                       # rca_run.py RCAArm._sample
    L = {k: [] for k in KEYS}
    A0 = rng.normal(size=(3, 3))
    a = np.zeros(6)
    for i in range(n):
        L["t"].append(float(i * 0.005))
        L["move"].append(i // 4000)
        L["phase"].append(-1)
        L["core_rv"].append(A0.T @ rng.normal(size=3))
        L["cub_rv"].append(np.array([A0.T @ rng.normal(size=3) for _ in range(26)]))
        L["padA_rv"].append(np.array([A0.T @ rng.normal(size=3) for _ in range(2)]))
        L["padA_dp"].append(np.array([A0.T @ rng.normal(size=3) * 1e3 for _ in range(2)]))
        L["nU"].append(9)
        L["tauH"].append(np.array([A0.T @ rng.normal(size=3) for _ in range(10)]))
        for k in ("tauU_padB", "tauU_padA", "tauCube_padA", "tauCube_padB", "tauCube_grav", "core_w"):
            L[k].append(A0.T @ rng.normal(size=3))
        f6 = rng.normal(size=6)
        L["FnA"].append(0.0 + f6[0])          # np.float64 when a pad contact exists (+= f6[0])
        L["FnB"].append(0.0 + f6[1])
        for k in ("uq", "uqd", "j7", "j7tau", "ftz", "coreU_vs_Baxis_deg"):
            L[k].append(float(rng.normal()))
        L["act"].append(a.copy())
    return L


out = {"python": sys.version, "numpy": np.__version__, "N": N}
which = sys.argv[1]
fn = {"trace": mk_trace, "signals": mk_signals, "rca": mk_rca}[which]
TM = len(sys.argv) > 3 and sys.argv[3] == "tm"    # tracemalloc inflates RSS: RSS is measured in a run without it
fn(200)                                            # warm-up (imports, numpy caches)
gc.collect()
r0 = rss_kb()
s0 = s1 = 0
if TM:
    tracemalloc.start()
    s0 = tracemalloc.get_traced_memory()[0]
obj = fn(N)
if TM:
    s1 = tracemalloc.get_traced_memory()[0]
    tracemalloc.stop()
gc.collect()
r1 = rss_kb()
out.update({"which": which, "mode": "tracemalloc" if TM else "rss", "tracemalloc_bytes_per_sample": (s1 - s0) / N, "rss_bytes_per_sample": (r1 - r0) * 1024 / N,
            "MB_per_sim_s_at_200Hz_tracemalloc": (s1 - s0) / N * 200 / 2**20,
            "MB_per_sim_s_at_200Hz_rss": (r1 - r0) * 1024 / N * 200 / 2**20})
# the same data as float64 arrays (what the .npz stores)
if which == "trace":
    out["array_bytes_per_sample"] = np.array(obj).nbytes / N
elif which == "signals":
    out["array_bytes_per_sample"] = 11 * 8
else:
    out["array_bytes_per_sample"] = sum(np.asarray(v).nbytes for v in obj.values()) / N
print(json.dumps(out))
