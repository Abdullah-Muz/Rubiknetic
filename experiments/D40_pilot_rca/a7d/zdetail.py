"""D40 RCA: detail on the A-from-above (A approach -z, A pads horizontal, B pads vertical) releases, all sources:
pre-sep F/T trajectory, A grip at H3 end, lattice residual at the stage before the handoff, turns before it."""
import json, os, numpy as np
P = "/mnt/c/dev/Rubiknetic/experiments/D40_pilot_rca/a7d/"
E = json.load(open(P + "earlier_tour_rows.json")); N = json.load(open(P + "pilot_d10_rows.json"))
D10 = "/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_d10/run/results/D10"
out = []
seen = set()
for x in E + [dict(y, dir=D10) for y in N]:
    a = x.get("A_approach")
    if a is None or a[2] > -0.9:
        continue
    key = (x["rec"], x["k"], x.get("mean_N_offline"))
    if key in seen:       # identical reruns / the same record in several folders
        continue
    seen.add(key)
    d = x["dir"]; b = x["rec"]
    j = os.path.join(d, b); r = json.load(open(j))
    if b.startswith("tour_"):
        tag = b[5:-5]; T = np.load(os.path.join(d, f"trace_{tag}.npz")); Z = np.load(os.path.join(d, f"signals_{tag}.npz"))
    else:
        T = np.load(j[:-5] + ".trace.npz"); Z = np.load(j[:-5] + ".signals.npz")
    tr, phn = T["tr"], [str(p) for p in T["phases"]]; tare = Z["tare"]
    k = x["k"]; h4 = tr[tr[:, 1] == phn.index(f"H4_{k}")]
    ts = x["t_sep"]
    pre = h4[h4[:, 0] < ts]
    i_s = np.argmin(np.abs(tr[:, 0] - ts))
    st = Z[f"H4_{k}|t"]; sap = Z[f"H4_{k}|apA"]
    # A's aperture at H4 start; tip A at H4 start; fz min before sep
    stages = r.get("stages") or []
    res = None
    for s_ in stages:
        if str(s_.get("k")) == f"z{k}":
            res = s_.get("residual_max_deg")
    ops = r.get("ops") or []
    # number of turns before this handoff: count turn ops before the k-th handoff op
    nh, nt = 0, 0
    for o in ops:
        if o.startswith("turn"):
            nt += 1
        elif o in ("b_receive", "a_receive"):
            nh += 1
            if nh == k:
                break
    row = {"src": d.split("/")[-1] if "pilot_d10" not in d else "D10", "rec": b, "k": k, "mean_N": round(x["mean_N_offline"], 3),
           "apA_H4_0": round(float(sap[0]), 2), "tipA_H3end": x["tipA_H3end"], "tipA@sep": x["tipA_at_sep"],
           "fz_H3end": round(x["fz_H3end_tr"], 2), "fz_min_pre_sep": round(float((pre[:, 16] - tare[2]).min()), 2),
           "fz_at_sep": round(float(tr[i_s, 16] - tare[2]), 2), "dfz_H3_to_sep": round(float(tr[i_s, 16] - tare[2] - x["fz_H3end_tr"]), 2),
           "apA_loss": round(x.get("apA_at_A_contact_loss") or float("nan"), 2), "Acont_after_sep_s": round(x["A_contact_after_sep_s"], 3),
           "residual_z_deg": None if res is None else round(res, 3), "turns_before": nt,
           "coreW_z_rise_pre_sep_mm": round(float(pre[:, 27].max() - h4[0, 27]), 3)}
    out.append(row)
    print(json.dumps(row))
json.dump(out, open(P + "aapp_minus_z_detail.json", "w"), indent=1)
m = np.array([r["mean_N"] for r in out])
for f in ("fz_at_sep", "dfz_H3_to_sep", "apA_loss", "Acont_after_sep_s", "residual_z_deg", "turns_before", "coreW_z_rise_pre_sep_mm"):
    v = np.array([np.nan if r[f] is None else r[f] for r in out], float); ok = ~np.isnan(v)
    print(f, "corr with mean_N:", round(float(np.corrcoef(v[ok], m[ok])[0, 1]), 3), "n", int(ok.sum()))
