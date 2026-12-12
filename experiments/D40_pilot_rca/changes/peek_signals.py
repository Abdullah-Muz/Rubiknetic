"""Read-only peek at signals npz layout (pilot vs earlier tour)."""
import numpy as np, json
R = "/mnt/c/dev/Rubiknetic/experiments/"
for f in ["E9_scored_g4/pilot_d10/run/results/D10/s28150.signals.npz",
          "D26_handoff_pilot/turn_pilot/signals_28124_c1.npz",
          "D28_g4_planner/seq_dev/c3/signals_28128_c1.npz"]:
    z = np.load(R + f, allow_pickle=False)
    print("==", f, len(z.files))
    for k in z.files[:40]:
        print("   ", k, z[k].shape, z[k].dtype)
