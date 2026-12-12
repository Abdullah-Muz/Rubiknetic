"""D40 carry RCA: compact event extraction for one carry phase of a D10 pilot record (numpy only, no MuJoCo).

For phase PH of seed S: A gripper-base speed, the cube's offset from its start position in A's frame, tip forces /
support, A aperture (monitor apA), B tracking error (monitor track_mm = |p_d - x_B|), B F/T change from the phase
start, the cube's world position. Prints first-crossing times and a 10 ms table over a window.
Usage: python -B carry_events.py SEED PHASE [T0 T1]
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
RES = ROOT / "experiments/E9_scored_g4/pilot_d10/run/results/D10"


def first(t, mask):
    i = np.flatnonzero(mask)
    return None if not len(i) else round(float(t[i[0]]), 4)


def analyse(seed, ph):
    z = np.load(RES / f"s{seed}.trace.npz")
    s = np.load(RES / f"s{seed}.signals.npz")
    P = [str(p) for p in z["phases"]]
    tr = z["tr"]
    T = tr[tr[:, 1] == P.index(ph)]
    t = T[:, 0]
    A = T[:, 19:22]
    vA = np.r_[0, np.linalg.norm(np.diff(A, axis=0), axis=1) / np.diff(t)] / 1e3          # m/s
    cin = T[:, 7:10]
    dcin = np.linalg.norm(cin - cin[0], axis=1)                                            # mm
    core = T[:, 25:28]
    sg = {k.split("|")[1]: s[k] for k in s.files if k.startswith(ph + "|")}
    st, apA, trk = sg["t"], sg["apA"], sg["track_mm"]
    fB = np.linalg.norm(sg["f"] - sg["f"][:20].mean(axis=0), axis=1)
    ev = {
        "seed": seed, "phase": ph, "t_start": round(float(t[0]), 4), "t_end": round(float(t[-1]), 4),
        "A_speed_max_mps": round(float(vA.max()), 3), "t_A_speed_max": round(float(t[np.argmax(vA)]), 4),
        "A_path_len_mm": round(float(np.linalg.norm(np.diff(A, axis=0), axis=1).sum()), 1),
        "A_start_end_mm": round(float(np.linalg.norm(A[-1] - A[0])), 1),
        "t_A_speed_gt_0p5": first(t, vA > 0.5), "t_A_speed_gt_1p0": first(t, vA > 1.0),
        "t_cin_shift_gt_1mm": first(t, dcin > 1), "t_cin_shift_gt_5mm": first(t, dcin > 5),
        "t_cin_shift_gt_50mm": first(t, dcin > 50), "cin_shift_max_mm": round(float(dcin.max()), 1),
        "t_support0": first(t, T[:, 2] == 0), "support_min": int(T[:, 2].min()),
        "tipA_min_N": round(float(T[:, 3:5].min()), 3),
        "t_apA_lt_50": first(st, apA < 50), "t_apA_lt_10": first(st, apA < 10), "apA_end": round(float(apA[-1]), 2),
        "apA_start": round(float(apA[0]), 2),
        "trkB_max_mm_200Hz": round(float(trk.max()), 2), "t_trkB_max": round(float(st[np.argmax(trk)]), 4),
        "t_trkB_gt_5": first(st, trk > 5), "fB_change_max_N": round(float(fB.max()), 2),
        "t_fB_change_max": round(float(st[np.argmax(fB)]), 4), "t_fB_change_gt_2": first(st, fB > 2),
        "apB_min": round(float(sg["apB"].min()), 2), "t_apB_min": round(float(st[np.argmin(sg["apB"])]), 4),
        "core_end_world_mm": np.round(core[-1], 1).tolist(),
        "core_start_world_mm": np.round(core[0], 1).tolist(),
    }
    return ev, (t, vA, dcin, T, st, apA, trk, fB, sg)


def main():
    seed, ph = int(sys.argv[1]), sys.argv[2]
    ev, (t, vA, dcin, T, st, apA, trk, fB, sg) = analyse(seed, ph)
    print(json.dumps(ev, indent=1))
    if len(sys.argv) > 3:
        t0, t1 = float(sys.argv[3]), float(sys.argv[4])
        dt = float(sys.argv[5]) if len(sys.argv) > 5 else 0.01
        last = -1
        for i in np.flatnonzero((t >= t0) & (t <= t1)):
            if t[i] - last < dt - 1e-9:
                continue
            last = t[i]
            j = int(np.argmin(np.abs(st - t[i])))
            print(f"t {t[i]:8.3f} vA {vA[i]:5.2f} m/s  sup {T[i,2]:.0f} fA {T[i,3]:5.1f} {T[i,4]:5.1f}  dcinA {dcin[i]:7.1f} mm"
                  f"  core {np.round(T[i,25:28],0)}  Abase {np.round(T[i,19:22],0)}  apA {apA[j]:5.1f}"
                  f"  trkB {trk[j]:5.1f}  |dfB| {fB[j]:5.2f}  apB {sg['apB'][j]:5.1f}  Bbody {np.round(T[i,22:25],1)}")


if __name__ == "__main__":
    main()
