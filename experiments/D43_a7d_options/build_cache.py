"""D43 (OFFLINE, read-only on records): extract every release used by D40 variants.py (same sets, same dedup rule) into
a compact cache. Robot signals (online-available): signals.npz t, f (B wrist F/T, world, noisy), tau, apA, apB,
padA_z; A's gripper encoder angle qgA (trace col 17, = d.qpos, the same quantity the monitor turns into apA).
Audit truth (evaluation only, never used by a candidate): tip forces A1 A2 B1 B2 (trace cols 3-6), support (col 2).
Window kept: H4 start .. H4 start + 6 s (plus the next phase, as variants.py)."""
import glob, json, os, numpy as np
R = "/mnt/c/dev/Rubiknetic/experiments/"
OUT = R + "D43_a7d_options/cache.npz"

def load_pair(j):
    d, b = os.path.dirname(j), os.path.basename(j)
    if b.startswith("s") and b[1:6].isdigit():
        return np.load(j[:-5] + ".trace.npz"), np.load(j[:-5] + ".signals.npz")
    tag = b.split("_", 1)[1][:-5]
    return np.load(f"{d}/trace_{tag}.npz"), np.load(f"{d}/signals_{tag}.npz")

rows, arrs, seen = [], {}, set()
def add(src, kind, j, ph):
    T, Z = load_pair(j)
    if f"{ph}|t" not in Z.files: return
    tare = Z["tare"]
    if np.isnan(tare).any(): return
    t0_h4 = float(Z[f"{ph}|t"][0])
    keys = ("t", "f", "apA", "apB", "tau")
    S = {k: Z[f"{ph}|{k}"] for k in keys}
    nxt = [p for p in (ph.replace("H4", "H5"), ph.replace("H4", "H1") + "#2", ph.replace("H4", "H2")) if f"{p}|t" in Z.files]
    for p in nxt[:1]:
        S = {k: np.concatenate([S[k], Z[f"{p}|{k}"]]) for k in keys}
    pz = float(Z[f"{ph}|padA_z"][0]) if f"{ph}|padA_z" in Z.files else None
    if pz is None and kind == "clean_tour": return
    vert = pz is not None and pz > 0.7
    i = np.flatnonzero(S["apA"] > (58.5 if vert else 57.0))
    if not len(i): return
    tsep = float(S["t"][i[0]])
    keep = S["t"] <= tsep + 2.5
    S = {k: v[keep] for k, v in S.items()}
    tr = T["tr"]
    sel = (tr[:, 0] >= t0_h4 - 0.6) & (tr[:, 0] <= tsep + 2.6)
    trw = tr[sel]
    idx = np.clip(np.searchsorted(trw[:, 0], S["t"] - 1e-7), 0, len(trw) - 1)
    fu = None
    if kind == "drop":
        z = np.flatnonzero((tr[:, 2] == 0) & (tr[:, 0] >= tsep - 2.0))
        fu = float(tr[z[0], 0]) if len(z) else None
    i0 = np.argmin(np.abs(tr[:, 0] - tsep))
    ax = (tr[i0, 25:28] - tr[i0, 19:22]) if tr.shape[1] >= 28 else np.array([np.nan] * 3)
    key = (os.path.basename(j), ph, round(float(np.mean(S["f"][:, 2])), 6))
    if kind == "clean_tour":
        if key in seen: return
        seen.add(key)
    n = len(rows)
    rows.append({"i": n, "src": src, "kind": kind, "rec": os.path.basename(j), "path": j.replace(R, ""), "ph": ph,
                 "padA_z": pz, "A_from_above": None if np.isnan(ax[2]) else bool(ax[2] / np.linalg.norm(ax) < -0.9),
                 "t_h4": t0_h4, "t_sep": tsep, "first_unsupported_t": fu, "tare": tare.tolist()})
    arrs[f"{n}|t"] = S["t"]; arrs[f"{n}|fz"] = (S["f"][:, 2] - tare[2]).astype(np.float32)
    arrs[f"{n}|fxy"] = (S["f"][:, :2] - tare[:2]).astype(np.float32)
    arrs[f"{n}|tau"] = S["tau"].astype(np.float32)
    arrs[f"{n}|apA"] = S["apA"]; arrs[f"{n}|apB"] = S["apB"].astype(np.float32)
    arrs[f"{n}|qgA"] = trw[idx, 17]; arrs[f"{n}|tr_t"] = trw[idx, 0]
    arrs[f"{n}|truth_tips"] = trw[idx, 3:7].astype(np.float32); arrs[f"{n}|truth_sup"] = trw[idx, 2].astype(np.int8)
    arrs[f"{n}|truth_ftz"] = (trw[idx, 16] - tare[2]).astype(np.float32)

for j in sorted(glob.glob(R + "E9_scored_g4/pilot_d10/run/results/D10/s*.json")):
    r = json.load(open(j))
    for p in r["phases"]:
        if p.startswith("H4_"): add("D10", "clean", j, p)
for d in ["D26_handoff_pilot/" + x for x in ("tour_dev5", "tour_dev6", "turn_smoke", "turn_dev3", "turn_dev4", "turn_pilot", "turn_dev1")] + \
         ["D28_g4_planner/seq_dev/" + x for x in ("c3", "s4_regress", "p184/regress", "regress")]:
    for j in sorted(glob.glob(R + d + "/tour_*.json")):
        r = json.load(open(j))
        for p in r.get("phases", {}):
            if p.startswith("H4_"): add(d, "clean_tour", j, p)
for d in ("dev_runs5", "dev_runs6", "pilot_runs", "pilot_next"):
    for j in sorted(glob.glob(R + f"D26_handoff_pilot/{d}/handoff_*.json")):
        if "_F" in os.path.basename(j): continue
        try: add("D26_" + d, "clean_single", j, "H4")
        except FileNotFoundError: pass
for j in [R + "D26_handoff_pilot/dev_runs3/handoff_29887_F5.json"] + sorted(glob.glob(R + "D26_handoff_pilot/pilot_runs/handoff_*_F5_F5.json")):
    if os.path.exists(j):
        try: add("D26_F5", "drop", j, "H4")
        except FileNotFoundError: pass
for j in [R + "D28_g4_planner/seq_dev/faults/tour_28134_c1_TF5.json", R + "D28_g4_planner/seq_dev/p184/faults/tour_28143_c1_TF5.json",
          R + "D28_g4_planner/seq_dev/p184/faults/tour_28144_straddle_TF5.json"]:
    r = json.load(open(j))
    add("TF5", "drop", j, [p for p in r["phases"] if p.startswith("H4_")][-1])
np.savez_compressed(OUT, **arrs)
json.dump(rows, open(R + "D43_a7d_options/cache_rows.json", "w"), indent=0)
from collections import Counter
print(len(rows), Counter(r["kind"] for r in rows), "A_from_above clean", sum(1 for r in rows if r["kind"] != "drop" and r["A_from_above"]))
