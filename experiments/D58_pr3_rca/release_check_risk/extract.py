"""Release-check risk, step 1: collect every recorded one-layer (c1) A->B release (phase H4_k) and every recorded real
drop into one cache file (argument 1, outside the repository). Read-only on the records. Usage: extract.py CACHE GROUP
with GROUP one of dev d10 pr2 pr3 straddle drops; each call writes CACHE.GROUP.npz + .json."""
import glob, hashlib, json, os, re, sys
import numpy as np
R = "/mnt/c/dev/Rubiknetic/experiments/"
D43 = {(r["path"], r["ph"]) for r in json.load(open(R + "D43_a7d_options/cache_rows.json"))}
D26, D28, E9 = R + "D26_handoff_pilot/", R + "D28_g4_planner/seq_dev/", R + "E9_scored_g4/"
out, grp = sys.argv[1], sys.argv[2]
g = lambda *p: sorted(x for q in p for x in glob.glob(q))
SRC = {"dev": [("dev_single", j) for j in g(D26 + "dev_runs[456]/handoff_*.json", D26 + "pilot_runs/handoff_*.json", D26 + "pilot_next/handoff_*.json")]
       + [("dev_tour", j) for j in g(D26 + "tour_dev[56]/tour_*.json", D26 + "turn_*/tour_*.json", D26 + "pilot_tour/tour_*.json", D28 + "c3/tour_*.json",
                                     D28 + "*regress/tour_*.json", D28 + "p18*/regress/tour_*.json")]
       + [("dev_fault", j) for j in g(D28 + "faults/tour_*.json", D28 + "faultpilot/tour_*.json")],
       "d10": [("D10", j) for j in g(E9 + "pilot_d10/run/results/D10/s*.json")], "pr2": [("PR2", j) for j in g(E9 + "pilot_r2/run/results/PR2/s*.json")],
       "pr3": [("PR3", j) for j in g(E9 + "pilot_r3/run/results/PR3/s*.json")],
       "straddle": [("D10s", j) for j in g(E9 + "pilot_d10/run/results/D10/s*.json")] + [("PR2s", j) for j in g(E9 + "pilot_r2/run/results/PR2/s*.json")],
       "drops": [("drop", j) for j in [D26 + "dev_runs3/handoff_29887_F5.json", D26 + "pilot_runs/handoff_29873_F5_F5.json", D26 + "pilot_runs/handoff_29874_F5_F5.json",
                 D28 + "faults/tour_28134_c1_TF5.json", D28 + "p184/faults/tour_28143_c1_TF5.json", D28 + "p184/faults/tour_28144_straddle_TF5.json"]]}[grp]
rows, arr, seen, skipped = [], {}, set(), []
def arrays(j):
    d, b = os.path.split(j)
    if re.match(r"s\d{5}\.json", b): return j[:-5] + ".trace.npz", j[:-5] + ".signals.npz"
    t = b.split("_", 1)[1][:-5]
    return f"{d}/trace_{t}.npz", f"{d}/signals_{t}.npz"
for src, j in SRC:
    r = json.load(open(j)); rel = j.replace(R, "")
    want = "straddle" if grp == "straddle" else "c1"
    if grp != "drops" and r.get("hold") != want: continue
    ft = r.get("fault"); fid = ft.get("id") if isinstance(ft, dict) else ft
    if grp == "dev" and src == "dev_single" and fid: skipped.append((rel, "fault single")); continue
    a, b = arrays(j)
    if not (os.path.exists(a) and os.path.exists(b)): skipped.append((rel, "no arrays")); continue
    Z = np.load(b); T = None
    phs = [p for p in r["phases"] if re.match(r"H4(_\d+)?$", p)]
    if grp == "drops": phs = phs[-1:]
    elif fid == "TF5": phs = phs[:-1]
    if not phs: continue
    z = np.load(a); T = z["tr"]
    if T.shape[1] < 28:                     # early format (29887): no world positions of A and the cube
        if grp != "drops": skipped.append((rel, f"{T.shape[1]} trace columns")); continue
        T = np.hstack([T, np.full((len(T), 28 - T.shape[1]), np.nan)]); T[:, 27] = T[:, 13]
    tr_t, fzt = T[:, 0], T[:, 16]
    if "tare" not in Z.files or np.isnan(Z["tare"]).any(): skipped.append((rel, "no tare")); continue
    h0t = Z["H0|t"][-60:] if "H0|t" in Z.files else None
    if h0t is None: skipped.append((rel, "no H0")); continue
    ix = lambda t: np.clip(np.searchsorted(tr_t, np.asarray(t) - 1e-6), 0, len(tr_t) - 1)
    chk = float(np.abs(Z["H0|f"][-60:].mean(0) - Z["tare"]).max())
    tare0 = float(fzt[ix(h0t)].mean())
    ops = r.get("ops"); P = None
    if r.get("plan"):
        pp = r["plan"].replace("\\", "/"); pp = pp if os.path.exists(pp) else R + pp.split("experiments/")[-1]
        try: P = json.load(open(pp))["steps"]
        except Exception: P = None
    for ph in phs:
        if f"{ph}|t" not in Z.files: skipped.append((rel, ph + " no signals")); continue
        k = int(ph.split("_")[1]) if "_" in ph else 1
        t = Z[f"{ph}|t"]; i = ix(t)
        if np.abs(tr_t[i] - t).max() > 1e-6: skipped.append((rel, ph + " trace and signals not on the same instants")); continue
        f0 = fzt[i] - tare0; fs = Z[f"{ph}|f"][:, 2] - Z["tare"][2]
        key = hashlib.sha256(np.round(f0, 9).tobytes()).hexdigest()
        if key in seen and grp != "drops":     # a fallen cube leaves the same (zero) force in every drop
            skipped.append((rel, ph + " bit-identical repeat")); continue
        seen.add(key)
        pz = float(Z[f"{ph}|padA_z"][0]) if f"{ph}|padA_z" in Z.files else None
        i0 = i[0]; ax = T[i0, 25:28] - T[i0, 19:22]; ax = ax / np.linalg.norm(ax)
        op = None; edge = prev = None; ncar = nturn = 0
        if P:
            kk = 0
            for n, s in enumerate(P):
                if s["kind"] == "handoff":
                    kk += 1
                    if kk == k: op = n; edge = s["edge"]; prev = [q["kind"] + (":" + str(q.get("face_dir")) if q["kind"] == "turn" else "") for q in P[max(0, n - 3):n]]; break
        e3 = (r.get("phase_end_core_pose") or {}).get(ph.replace("H4", "H3"))
        n = len(rows)
        rows.append(dict(i=n, src=src, rec=rel, seed=r.get("seed"), hold=r.get("hold"), k=k, ph=ph, fault=fid, padA_z=pz, axA=ax.round(4).tolist(), edge=edge, op=op, prev=prev,
                         used_D43=(rel, ph) in D43, tare_check=chk, R_A=(e3 or {}).get("A", {}).get("R"), R_B=(e3 or {}).get("B", {}).get("R"),
                         safe_stop=str(r.get("safe_stop"))[:120], n_h4=len(phs)))
        for q, v in (("t", t), ("f0", f0), ("fs", fs), ("apA", Z[f"{ph}|apA"]), ("apB", Z[f"{ph}|apB"]), ("tips", T[i, 3:7]), ("pB", T[i, 10:13]), ("pA", T[i, 7:10]), ("cz", T[i, 27]), ("qgA", T[i, 17]), ("fxy", T[i, 14:16])):
            arr[f"{n}|{q}"] = np.asarray(v)
np.savez(f"{out}.{grp}.npz", **arr); json.dump(rows, open(f"{out}.{grp}.json", "w"))
from collections import Counter
print(grp, "releases", len(rows), Counter(x["src"] for x in rows), "used in D43", sum(x["used_D43"] for x in rows), "records", len({x["rec"] for x in rows}))
print(" max tare mismatch", max([x["tare_check"] for x in rows] or [0])); print(" skipped", Counter(re.sub(r"^H4(_\d+)? ", "", s[1]) for s in skipped))
