"""D40 carry RCA, s28149 carry 3 (READ-ONLY on pilot data; numpy only, no MuJoCo).

Reads the committed D10 pilot trace/signals (e522e44) and prints a timeline across C1_park#3 / C2_carry#3 / Z_9.
Trace columns (handoff.Handoff.step, every 10 steps = 5 ms):
 0 t | 1 phase idx | 2 support | 3-6 tip normal forces A0 A1 B0 B1 (N) | 7-9 core in A gripper-base frame (mm) |
 10-12 core in B frame (mm) | 13 core z world (mm) | 14-16 B F/T force world | 17 qgA | 18 qgB |
 19-21 A gripper base world (mm) | 22-24 B body world (mm) | 25-27 core world (mm)
Usage: python -B trace_timeline.py SEED PHASE_PREFIX_LIST (e.g. 28149 'C1_park#3,C2_carry#3,Z_9')
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
RES = ROOT / "experiments/E9_scored_g4/pilot_d10/run/results/D10"


def load(seed):
    z = np.load(RES / f"s{seed}.trace.npz")
    s = np.load(RES / f"s{seed}.signals.npz")
    r = json.loads((RES / f"s{seed}.json").read_text(encoding="utf-8"))
    return z["tr"], [str(p) for p in z["phases"]], s, r


def main():
    seed = int(sys.argv[1])
    names = sys.argv[2].split(",")
    step = float(sys.argv[3]) if len(sys.argv) > 3 else 0.1
    tr, P, s, r = load(seed)
    for nm in names:
        pi = P.index(nm)
        m = tr[:, 1] == pi
        T = tr[m]
        print(f"=== {nm}: {T[0,0]:.4f}..{T[-1,0]:.4f} s, {len(T)} rows; support min {T[:,2].min():.0f}")
        sig = {k.split("|")[1]: s[k] for k in s.files if k.startswith(nm + "|")}
        last = -1e9
        for row in T:
            if row[0] - last < step - 1e-9 and row is not T[-1]:
                continue
            last = row[0]
            j = np.argmin(np.abs(sig["t"] - row[0])) if sig else None
            ex = ""
            if sig:
                ex = (f" apA {sig['apA'][j]:6.2f} apB {sig['apB'][j]:6.2f} trkB {sig['track_mm'][j]:6.2f}"
                      f" fB {np.round(sig['f'][j] - s['tare'], 2)}")
            print(f"t {row[0]:8.3f} sup {row[2]:.0f} fA {row[3]:6.2f} {row[4]:6.2f} fB {row[5]:5.2f} {row[6]:5.2f}"
                  f" cinA {np.round(row[7:10], 1)} core {np.round(row[25:28], 1)} Abase {np.round(row[19:22], 1)}"
                  f" Bbody {np.round(row[22:25], 1)} qgA {row[17]:.3f}{ex}")


if __name__ == "__main__":
    main()
