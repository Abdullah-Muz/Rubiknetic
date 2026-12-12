"""D40 changes: summary tables from compare.json (numpy/json only). Writes changes/summary.json and prints tables."""
import json
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
D = json.loads((HERE / "compare.json").read_text(encoding="utf-8"))
EARLIER = ("D26_pilot", "D26_dev", "D28_dev")
rows = D["ab_rows"]


def mn(r):
    a = r.get("a7d") or {}
    return a.get("mean_N")


def nrm(v):
    return None if v is None else float(np.linalg.norm(v))


out = {}
# (a) by edge and IK branch: earlier (rate/rerun, deduplicated by file name + k, latest wins) vs pilot
ded, seen = [], set()
for r in reversed(rows):
    if r["source"] in EARLIER and r["role"] not in ("rate", "rerun"):
        continue
    if r["source"] not in EARLIER + ("D10_pilot",):
        continue
    key = (r["source"] == "D10_pilot", r["seed"], r["hold"], r["k"], r["file"].split("/")[-1])
    if key in seen:
        continue
    seen.add(key)
    ded.append(r)
ded.reverse()
fault_pre = [r for r in rows if r["role"] == "fault" and r["completed"] and mn(r) is not None
             and not (r.get("safe_stop_k") == r["k"])]
edges = {}
for r in ded:
    if mn(r) is None:
        continue
    e = (r["A_gid"][5:] if r["A_gid"] else None, r["pad_axis"], r["q_branch"])
    g = edges.setdefault(e, {"earlier": [], "pilot": [], "pilot_stops": 0})
    g["pilot" if r["source"] == "D10_pilot" else "earlier"].append(round(mn(r), 3))
    g["pilot_stops"] += int(r["stopped_here"])
print("== A->B handoff edges (A grasp, B pad axis, A IK branch): offline/online A7d mean load (N)")
print("edge | earlier n, min, median | pilot n, min, median, stops")
for e, g in sorted(edges.items(), key=lambda x: str(x[0])):
    E, P = g["earlier"], g["pilot"]
    print(e, "|", len(E), min(E) if E else None, float(np.median(E)) if E else None, "|", len(P),
          min(P) if P else None, float(np.median(P)) if P else None, g["pilot_stops"])
out["edges"] = {str(k): v for k, v in edges.items()}
out["q_branches"] = D["q_branches"]

# (b) every n+z:y-y receive (edge E_z) in every record incl. fault-run prefixes
print("\n== E_z = b_receive A COAX-p97:n+z:y-y -> B COAX-c1:n+x:y+z, pads z (all records, all roles)")
ez = []
for r in rows:
    if not (r["A_gid"] or "").endswith("n+z:y-y"):
        continue
    a = r.get("a7d") or {}
    ez.append({"source": r["source"], "entry": r["entry"], "role": r["role"], "seed": r["seed"], "hold": r["hold"],
               "k": r["k"], "t_sep": a.get("t_sep"), "q": r["q_branch"], "ctx": r["ctx"], "mean_N": mn(r),
               "min_0p5s_N": a.get("min_0p5s_N"), "pre_sep_mean_N": a.get("pre_sep_mean_N"),
               "B_target_offset_mm": nrm(r["B_target_offset_mm"]), "fuse_mm": nrm(r["fuse_new_minus_old_mm"]),
               "core_in_A_before": r["core_in_A_minus_nominal_mm_before"],
               "est_minus_core_before": r["estimate_minus_core_mm_before"],
               "residual_before_deg": r["residual_before_deg"], "stopped": r["stopped_here"]})
for x in ez:
    f = lambda v, n=3: "-" if v is None else (f"{v:.{n}f}" if isinstance(v, float) else str(v))
    print(f"{x['entry']:12s} {x['role']:6s} {x['seed']} {x['hold']:8s} k={x['k']:2d} t={f(x['t_sep'],1):>6s} "
          f"{x['q']} mean={f(x['mean_N'])} min0.5={f(x['min_0p5s_N'])} pre={f(x['pre_sep_mean_N'])} "
          f"Btgt={f(x['B_target_offset_mm'],2)} cinA={x['core_in_A_before']} {'STOP' if x['stopped'] else ''}"
          f"\n      ctx={x['ctx']}")
out["E_z"] = ez

# (c) time / handoff-index trend of the A7d load
def corr(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if len(a) < 3:
        return None
    ra, rb = a.argsort().argsort(), b.argsort().argsort()
    return float(np.corrcoef(ra, rb)[0, 1])


tr = {}
for lab, sel in (("pilot", [r for r in ded if r["source"] == "D10_pilot" and mn(r) is not None]),
                 ("earlier", [r for r in ded if r["source"] in EARLIER and mn(r) is not None])):
    for sub, f in (("all", lambda r: True), ("E_z", lambda r: (r["A_gid"] or "").endswith("n+z:y-y")),
                   ("not E_z", lambda r: not (r["A_gid"] or "").endswith("n+z:y-y"))):
        s = [r for r in sel if f(r)]
        tr[f"{lab} {sub}"] = {"n": len(s), "spearman_mean_vs_t_sep": corr([mn(r) for r in s],
                                                                           [r["a7d"]["t_sep"] for r in s]),
                              "spearman_mean_vs_k": corr([mn(r) for r in s], [r["k"] for r in s]),
                              "t_sep_max": max((r["a7d"]["t_sep"] for r in s), default=None),
                              "k_max": max((r["k"] for r in s), default=None),
                              "below_0p35_N": sum(mn(r) < 0.35 for r in s)}
print("\n== trend (Spearman rank correlation; descriptive only)")
for k, v in tr.items():
    print(k, v)
out["trend"] = tr

# (d) record-level field comparison
recs = D["records"]
fld = {}
for r in recs:
    grp = "pilot" if r["source"] == "D10_pilot" else (r["role"] + ":" + r["source"])
    g = fld.setdefault(grp, {})
    for k in ("signals_thresholds", "online_rules", "stop_mode", "rezero", "recentre", "fuse", "model_audit",
              "runner"):
        g.setdefault(k, set()).add(json.dumps(r.get(k), sort_keys=True))
    for k in ("max_near_tilt_deg",):
        g.setdefault("max_near_tilt_deg_max", 0.0)
        g["max_near_tilt_deg_max"] = max(g["max_near_tilt_deg_max"], (r["magnets"] or {}).get(k) or 0.0)
    for k in ("steps_without_magnet_force", "near_perpendicular", "clamped_z"):
        g.setdefault(k + "_sum", 0)
        g[k + "_sum"] += (r["magnets"] or {}).get(k) or 0
    g.setdefault("sim_time_s", []).append(r["sim_time_s"])
    g.setdefault("handoffs_completed", []).append(r["handoffs_completed"])
    g.setdefault("fuse_new_minus_old_max_mm", []).append(r["fuse_new_minus_old_max_mm"])
    g.setdefault("B_target_offset_max_mm", []).append(r["B_target_offset_max_mm"])
print("\n== record fields by group")
for grp, g in fld.items():
    print("--", grp)
    for k, v in g.items():
        if isinstance(v, set):
            v = sorted(v)
        if isinstance(v, list) and v and isinstance(v[0], (int, float, type(None))):
            vv = [x for x in v if x is not None]
            v = f"n={len(v)} min={min(vv) if vv else None} max={max(vv) if vv else None}"
        print("  ", k, ":", v if not isinstance(v, list) else [x[:160] for x in v])
out["fields"] = {g: {k: (sorted(v) if isinstance(v, set) else v) for k, v in d.items()} for g, d in fld.items()}

# (e) environment of the pilot records
print("\n== pilot environment per record")
for r in recs:
    if r["source"] == "D10_pilot":
        print(r["seed"], "start_k", r["start_k"], "head", (r["start_head"] or "")[:7], "load", r["loadavg_start"],
              "free_GB", round(r["free_mem_gb_start"] or 0, 2), "rss_MB", round(r["peak_rss_mb"] or 0),
              "wall_s", round(r["wall_s"] or 0), "sim_s", r["sim_time_s"], "sim/wall", round(r["sim_per_wall"] or 0, 4),
              "stop", (r["safe_stop"] or {}).get("reason"))
others = [r for r in recs if r["source"] != "D10_pilot" and r.get("sim_per_wall")]
spw = [r["sim_per_wall"] for r in others]
print("earlier sim/wall: n", len(spw), "min", round(min(spw), 4), "median", round(float(np.median(spw)), 4),
      "max", round(max(spw), 4))
out["earlier_sim_per_wall"] = {"n": len(spw), "min": min(spw), "median": float(np.median(spw)), "max": max(spw)}
(HERE / "summary.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
