"""D40 RCA, coordinator lead (3): E_z releases, B pad axis / B and A pad forces / pre-sep Fz, D10 vs turn_pilot k5 vs tour_dev2 29890 k5."""
import json, os, numpy as np
P = "/mnt/c/dev/Rubiknetic/experiments/D40_pilot_rca/a7d/"
rows = json.load(open(P + "earlier_tour_rows.json")) + [dict(x, dir="/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_d10/run/results/D10") for x in json.load(open(P + "pilot_d10_rows.json"))]
want = lambda x: x.get("A_approach") and x["A_approach"][2] < -0.9 and (x["dir"].endswith(("D10", "turn_pilot", "tour_dev2", "turn_dev4", "c3")))
for x in rows:
    if not want(x): continue
    d, b = x["dir"], x["rec"]
    if b.startswith("tour_"):
        tag = b[5:-5]; T = np.load(f"{d}/trace_{tag}.npz"); Z = np.load(f"{d}/signals_{tag}.npz")
    else:
        T = np.load(f"{d}/{b[:-5]}.trace.npz"); Z = np.load(f"{d}/{b[:-5]}.signals.npz")
    tr, phn = T["tr"], [str(p) for p in T["phases"]]; tare = Z["tare"]; k = x["k"]
    h4 = tr[tr[:, 1] == phn.index(f"H4_{k}")]; ts = x["t_sep"]
    pre = h4[(h4[:, 0] >= ts - 0.2) & (h4[:, 0] < ts)]
    r = json.load(open(os.path.join(d, b)))
    pads = (r["phases"].get(f"P1_{k}") or {}).get("pads")
    print(f"{d.split('/')[-1]:10s} {b[:24]:24s} k={k:2d} mN={x['mean_N_offline']:+.3f} Bpad={None if not pads else pads.get('pad_normal')} "
          f"rolled={None if not pads else pads.get('rolled_deg')} tipB_H3end={x['tipB_H3end']} tipA_H3end={x['tipA_H3end']} "
          f"Fz mean last 0.2 s before sep={float(np.mean(pre[:,16]-tare[2])):+.2f} Fz_min_H4_pre={float((h4[h4[:,0]<ts,16]-tare[2]).min()):+.2f} "
          f"tipA mean last 0.2 s={pre[:,3:5].mean(0).round(2).tolist()} tipB={pre[:,5:7].mean(0).round(2).tolist()}")
