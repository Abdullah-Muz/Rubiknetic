"""D43 (OFFLINE): print the H4 timeline of selected releases: robot signals (signals.npz) next to audit truth (trace)."""
import json, sys, numpy as np
R = "/mnt/c/dev/Rubiknetic/experiments/"
cases = [("E9_scored_g4/pilot_d10/run/results/D10/s28148", "H4_7"), ("E9_scored_g4/pilot_d10/run/results/D10/s28146", "H4_1"),
         ("D28_g4_planner/seq_dev/faults/tour_28134_c1_TF5", None)]
for base, ph in cases:
    if base.split("/")[-1].startswith("s"):
        T, Z = np.load(R + base + ".trace.npz"), np.load(R + base + ".signals.npz")
    else:
        d, b = base.rsplit("/", 1); tag = b.split("_", 1)[1]
        T, Z = np.load(f"{R}{d}/trace_{tag}.npz"), np.load(f"{R}{d}/signals_{tag}.npz")
    keys = sorted(Z.files)
    if ph is None:
        ph = [k.split("|")[0] for k in keys if k.startswith("H4_")][-1]
    print("====", base, ph, "signal keys sample:", [k for k in keys if k.startswith(ph + "|")], "tare", Z["tare"])
    print("trace shape", T["tr"].shape, "phases", list(T["phases"])[:12] if "phases" in T.files else None)
    st, f, apA, apB = Z[ph + "|t"], Z[ph + "|f"][:, 2] - Z["tare"][2], Z[ph + "|apA"], Z[ph + "|apB"]
    tr = T["tr"]
    i = np.flatnonzero(apA > 57.0); ts = st[i[0]] if len(i) else st[-1]
    print("H4 start", st[0], "t_sep", ts, "dur", st[-1] - st[0])
    for k in range(0, len(st), 10):
        j = np.argmin(np.abs(tr[:, 0] - st[k]))
        print(f"{st[k]-ts:+.3f} apA {apA[k]:.2f} apB {apB[k]:.2f} fz {f[k]:+.2f} | qgA {tr[j,17]:+.4f} qgB {tr[j,18]:+.4f} padsA {tr[j,3]:.2f} {tr[j,4]:.2f} padsB {tr[j,5]:.2f} {tr[j,6]:.2f} sup {tr[j,2]:.0f} ftz {tr[j,16]:+.2f}")
