"""D40 RCA: group A7d rows by release geometry (A approach axis, B pad normal, A pad axis vertical) and compare the
D10 pilot with earlier tour runs. numpy/json only."""
import json, numpy as np, collections
P = "/mnt/c/dev/Rubiknetic/experiments/D40_pilot_rca/a7d/"
E = json.load(open(P + "earlier_tour_rows.json")); N = json.load(open(P + "pilot_d10_rows.json"))
def geo(x):
    a = x.get("A_approach"); b = x.get("B_pad_normal")
    if a is None: return "no_sep"
    ax = "xyz"[int(np.argmax(np.abs(a)))]; s = "+" if a[int(np.argmax(np.abs(a)))] > 0 else "-"
    bp = None if not b else "xyz"[int(np.argmax(np.abs(b)))]
    return f"Aapp{s}{ax}|Apad{'V' if (x['padA_z'] or 0) > 0.7 else 'H'}|Bpad{bp}"
def role(x):
    d = x["dir"]
    for k in ("faults", "faultpilot", "p184_v1", "tour_dev2", "tour_dev4", "turn_dev1", "regress"):
        if d.rstrip("/").endswith(k): return k
    return "rate"
def show(rows, name):
    g = collections.defaultdict(list)
    for x in rows: g[geo(x)].append(x)
    print(f"== {name}: n={len(rows)}")
    for k, v in sorted(g.items()):
        m = [x["mean_N_offline"] for x in v if x.get("mean_N_offline") is not None]
        ta = [max(x["tipA_at_sep"]) for x in v if x.get("tipA_at_sep")]
        cl = [x["A_contact_after_sep_s"] for x in v if x.get("A_contact_after_sep_s") is not None]
        al = [x["apA_at_A_contact_loss"] for x in v if x.get("apA_at_A_contact_loss") is not None]
        fz = [x["fz_H3end_tr"] for x in v if x.get("fz_H3end_tr") is not None]
        print(f"  {k:24s} n={len(v):3d} mean_N min={min(m) if m else None!s:.6} med={np.median(m) if m else None!s:.6} "
              f"n<0.11={sum(1 for q in m if q < 0.11)} n<0.4={sum(1 for q in m if q < 0.4)} | maxA_tip@sep max={max(ta) if ta else None!s:.5} med={np.median(ta) if ta else None!s:.5} "
              f"| A contact after sep max={max(cl) if cl else None!s:.5} | apA_loss max={max(al) if al else None!s:.6} med={np.median(al) if al else None!s:.6}")
rate = [x for x in E if role(x) == "rate"]
show(rate, "earlier tours, role rate (D26 tour_dev/3/5/6, pilot_tour, turn_smoke/dev3/dev4/pilot, D28 c3, s4_regress, p184/regress)")
show([x for x in E if role(x) != "rate"], "earlier tours, other roles (defect/rerun/fault)")
show(N, "D10 pilot")
# the -z / Bpad z cases, listed
print("== A approach -z releases, all sources")
for x in E + [dict(y, dir="D10") for y in N]:
    if geo(x).startswith("Aapp-z"):
        print(f"  {x['dir'].split('/')[-1]:12s} {x['rec'][:24]:24s} k={x['k']:2d} mN={x['mean_N_offline']:+.3f} tipA@sep={x['tipA_at_sep']} "
              f"Acont+={x['A_contact_after_sep_s']} apA_loss={x.get('apA_at_A_contact_loss')} fzH3={x['fz_H3end_tr']:+.2f} "
              f"fuse={(x.get('fuse') or {}).get('new_minus_old_mm')} pnmg={(x.get('fuse') or {}).get('pad_nominal_minus_giver_mm')} "
              f"Btgt={x.get('B_target_offset_mm')} apEnd={x.get('aperture_end_mm')}")
# correlation in the pilot + earlier rate: mean_N vs max A tip at sep for horizontal-pad A
allr = [x for x in rate + N if x.get("tipA_at_sep") and x.get("mean_N_offline") is not None and (x["padA_z"] or 0) < 0.7]
for gk in ("Aapp-z", "Aapp+x"):
    s = [x for x in allr if geo(x).startswith(gk)]
    if len(s) > 2:
        a = np.array([max(x["tipA_at_sep"]) for x in s]); b = np.array([x["mean_N_offline"] for x in s])
        print(gk, "n", len(s), "corr(maxA_tip@sep, mean_N) =", round(float(np.corrcoef(a, b)[0, 1]), 3),
              "slope N/N =", round(float(np.polyfit(a, b, 1)[0]), 3))
