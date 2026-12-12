"""D40 RCA (OFFLINE, PROPOSAL evaluation only; nothing here acts on any run): A7d window variants re-evaluated on recorded
B-receive releases. Clean releases: D10 pilot (all), earlier tours with padA_z recorded, D26 single handoffs (clean
blocks). Drops: D26 F5 (dev 29887, pilot 29873/29874) and TF5 tours (28134, 28143, 28144; the first, released-early
release of the faulted handoff). Signals are the recorded noisy 200 Hz samples (as online), tare as recorded.
Variants (threshold 0.11 N unless stated):
  V0  current: sep 57.0 mm (58.5 with A's pad axis vertical), mean over 0.15 s
  V1  sep 58.5 mm for every pad orientation, 0.15 s
  V2  sep as V0, window 0.15 s starting 0.35 s after sep
  V3  sep as V0, fire only if every 0.15 s window mean (sliding, 5 ms) over [sep, sep + 0.6 s] is < 0.11 N (persistence)
  (V3 reports the first sliding-window mean that reaches the threshold, not a minimum.)
Latency for drops: decision time - first unsupported time (trace sup == 0), the TF5 / HD 0.2 s reference."""
import glob, json, os, numpy as np
R = "/mnt/c/dev/Rubiknetic/experiments/"
THR = 0.11

def load_pair(j):
    d, b = os.path.dirname(j), os.path.basename(j)
    if b.startswith("s") and b[1:6].isdigit():
        return np.load(j[:-5] + ".trace.npz"), np.load(j[:-5] + ".signals.npz")
    tag = b.split("_", 1)[1][:-5]
    return np.load(f"{d}/trace_{tag}.npz"), np.load(f"{d}/signals_{tag}.npz")

def variants(st, fz, ap, pz):
    vert = pz is not None and pz > 0.7
    out = {}
    def first(sep):
        i = np.flatnonzero(ap > sep); return None if not len(i) else float(st[i[0]])
    def wmean(t0, T=0.15):
        w = (st >= t0 - 1e-9) & (st < t0 + T - 1e-9)
        return (float(np.mean(fz[w])), t0 + T) if w.sum() >= int(T * 200) - 1 else (None, None)
    s0 = first(58.5 if vert else 57.0)
    if s0 is None:
        return None
    m, td = wmean(s0); out["V0"] = (m, td)
    s1 = first(58.5); out["V1"] = wmean(s1) if s1 is not None else (None, None)
    out["V2"] = wmean(s0 + 0.35)
    ms = []
    for t0 in np.arange(s0, s0 + 0.45 + 1e-9, 0.005):
        mm, _ = wmean(t0)
        if mm is None: break
        ms.append(mm)
        if mm >= THR: break
    out["V3"] = (max(ms) if ms else None, s0 + 0.6 if ms and max(ms) < THR else None)
    out["sep"] = s0
    return out

rows = []
def add(src, kind, j, ph, k=None):
    T, Z = load_pair(j)
    if f"{ph}|t" not in Z.files: return
    tare = Z["tare"]
    if np.isnan(tare).any(): return
    st, f, ap = Z[f"{ph}|t"], Z[f"{ph}|f"], Z[f"{ph}|apA"]
    # continue into the next phase(s) if the window runs past the phase end (as analyze_c3 does for H5)
    nxt = [p for p in (ph.replace("H4", "H5"), ph.replace("H4", "H1") + "#2", ph.replace("H4", "H2")) if f"{p}|t" in Z.files]
    for p in nxt[:1]:
        st = np.concatenate([st, Z[f"{p}|t"]]); f = np.concatenate([f, Z[f"{p}|f"]]); ap = np.concatenate([ap, Z[f"{p}|apA"]])
    pz = float(Z[f"{ph}|padA_z"][0]) if f"{ph}|padA_z" in Z.files else None
    if pz is None and kind == "clean_tour":
        return                                   # separation point not recoverable (as P-182)
    v = variants(st, f[:, 2] - tare[2], ap, pz)
    if v is None: return
    tr = T["tr"]; phn = [str(p) for p in T["phases"]] if "phases" in T.files else None
    fu = None
    if kind == "drop":
        z = np.flatnonzero((tr[:, 2] == 0) & (tr[:, 0] >= v["sep"] - 2.0))
        fu = float(tr[z[0], 0]) if len(z) else None
    i0 = np.argmin(np.abs(tr[:, 0] - v["sep"]))
    ax = (tr[i0, 25:28] - tr[i0, 19:22]) if tr.shape[1] >= 28 else np.array([np.nan] * 3)   # older trace layout: unknown
    rows.append({"src": src, "kind": kind, "rec": os.path.basename(j), "ph": ph, "padA_z": pz,
                 "A_from_above": None if np.isnan(ax[2]) else bool(ax[2] / np.linalg.norm(ax) < -0.9), "first_unsupported_t": fu,
                 **{k_: {"mean_N": v[k_][0], "t_dec": v[k_][1]} for k_ in ("V0", "V1", "V2", "V3")}, "t_sep": v["sep"]})

# clean: D10 pilot
for j in sorted(glob.glob(R + "E9_scored_g4/pilot_d10/run/results/D10/s*.json")):
    r = json.load(open(j))
    for p in r["phases"]:
        if p.startswith("H4_"): add("D10", "clean", j, p)
# clean: earlier tours (role rate, padA_z recorded; duplicates of the same seed/run in several folders are kept once)
seen = set()
for d in ["D26_handoff_pilot/" + x for x in ("tour_dev5", "tour_dev6", "turn_smoke", "turn_dev3", "turn_dev4", "turn_pilot", "turn_dev1")] + \
         ["D28_g4_planner/seq_dev/" + x for x in ("c3", "s4_regress", "p184/regress", "regress")]:
    for j in sorted(glob.glob(R + d + "/tour_*.json")):
        r = json.load(open(j))
        for p in r.get("phases", {}):
            if p.startswith("H4_"):
                n0 = len(rows); add(d, "clean_tour", j, p)
                if len(rows) > n0:
                    key = (rows[-1]["rec"], p, round(rows[-1]["V0"]["mean_N"] or 0, 6))
                    if key in seen: rows.pop()
                    else: seen.add(key)
# clean: D26 single handoffs (no padA_z: A approach +x, pads horizontal, so sep 57.0 is the dev3 point)
for d in ("dev_runs5", "dev_runs6", "pilot_runs", "pilot_next"):
    for j in sorted(glob.glob(R + f"D26_handoff_pilot/{d}/handoff_*.json")):
        b = os.path.basename(j)
        if "_F" in b: continue
        try: add("D26_" + d, "clean_single", j, "H4")
        except FileNotFoundError: pass
# drops
for j in [R + "D26_handoff_pilot/dev_runs3/handoff_29887_F5.json"] + sorted(glob.glob(R + "D26_handoff_pilot/pilot_runs/handoff_*_F5_F5.json")):
    if os.path.exists(j):
        try: add("D26_F5", "drop", j, "H4")
        except FileNotFoundError: pass
for j in [R + "D28_g4_planner/seq_dev/faults/tour_28134_c1_TF5.json", R + "D28_g4_planner/seq_dev/p184/faults/tour_28143_c1_TF5.json",
          R + "D28_g4_planner/seq_dev/p184/faults/tour_28144_straddle_TF5.json"]:
    r = json.load(open(j)); k = r["fault"]["op"]
    hk = [p for p in r["phases"] if p.startswith("H4_")]
    # the faulted handoff is the last H4 in a TF5 record (released early, after H1)
    add("TF5", "drop", j, hk[-1])
json.dump(rows, open(R + "D40_pilot_rca/a7d/variants_rows.json", "w"), indent=1)
for V in ("V0", "V1", "V2", "V3"):
    cl = [x for x in rows if x["kind"] != "drop" and x[V]["mean_N"] is not None]
    dr = [x for x in rows if x["kind"] == "drop" and x[V]["mean_N"] is not None]
    fp = [x for x in cl if x[V]["mean_N"] < THR]
    tp = [x for x in dr if x[V]["mean_N"] < THR]
    lat = [x[V]["t_dec"] - x["first_unsupported_t"] for x in tp if x["first_unsupported_t"] is not None and x[V]["t_dec"]]
    lat_sep = [x[V]["t_dec"] - x["t_sep"] for x in cl if x[V]["t_dec"]]
    print(f"{V}: clean n={len(cl)} min={min(x[V]['mean_N'] for x in cl):+.3f} fires={len(fp)} "
          f"[{', '.join(x['src'].split('/')[-1] + ':' + x['rec'][:12] + ':' + x['ph'] for x in fp)}] | "
          f"A-from-above clean n={sum(1 for x in cl if x['A_from_above'])} min={min(x[V]['mean_N'] for x in cl if x['A_from_above']):+.3f} | "
          f"drops n={len(dr)} max={max(x[V]['mean_N'] for x in dr):+.3f} detected={len(tp)} latency vs first unsupported (s)={[round(q, 3) for q in lat]} | "
          f"decision - sep (clean) median {np.median(lat_sep):.3f} s")
for x in rows:
    if x["kind"] == "drop":
        print("drop", x["src"], x["rec"], x["ph"], "t_sep", round(x["t_sep"], 3), "first_unsup", x["first_unsupported_t"],
              {V: round(x[V]["mean_N"], 3) if x[V]["mean_N"] is not None else None for V in ("V0", "V1", "V2", "V3")})
