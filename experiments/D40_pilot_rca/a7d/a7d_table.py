"""D40 RCA: one row per A7d check (every A->B release) in a set of record folders. numpy/json only.
Usage: python a7d_table.py OUT.json DIR [DIR ...]   (DIR holds sNNNNN.json/.trace.npz/.signals.npz or tour_*.json etc.)"""
import json, sys, glob, os, numpy as np

def recs(dirpath):
    for j in sorted(glob.glob(os.path.join(dirpath, "*.json"))):
        b = os.path.basename(j)
        if b.startswith("s") and b[1:6].isdigit():
            tag = b[:-5]; tf, sf = os.path.join(dirpath, tag + ".trace.npz"), os.path.join(dirpath, tag + ".signals.npz")
        elif b.startswith("tour_"):
            tag = b[5:-5]; tf, sf = os.path.join(dirpath, f"trace_{tag}.npz"), os.path.join(dirpath, f"signals_{tag}.npz")
        else:
            continue
        if os.path.exists(tf) and os.path.exists(sf):
            yield j, tf, sf

def rows_for(j, tf, sf):
    r = json.load(open(j))
    if "phases" not in r:
        return []
    T = np.load(tf); tr = T["tr"] if "tr" in T.files else T[T.files[0]]
    phn = [str(x) for x in T["phases"]] if "phases" in T.files else None
    Z = np.load(sf); tare = Z["tare"]
    tt = tr[:, 0]
    a7 = {a["k"]: a for a in (r.get("A7d_log") or [])}
    ks = sorted({int(p.split("_")[1].split("#")[0]) for p in r["phases"] if p.startswith("H4_")})
    out = []
    for k in ks:
        ph = f"H4_{k}"
        if f"{ph}|t" not in Z.files or phn is None or ph not in phn:
            continue
        st, sf_, sap, spz = Z[f"{ph}|t"], Z[f"{ph}|f"], Z[f"{ph}|apA"], Z[f"{ph}|padA_z"] if f"{ph}|padA_z" in Z.files else None
        pz = float(spz[0]) if spz is not None else None
        sep = 58.5 if (pz is not None and pz > 0.7) else 57.0
        i = np.flatnonzero(sap > sep)
        a = a7.get(k)
        row = {"rec": os.path.basename(j), "seed": r.get("seed"), "k": k, "padA_z": pz, "sep_mm": sep}
        h4 = tr[tr[:, 1] == phn.index(ph)]
        if not len(h4):
            continue
        t0 = h4[0, 0]
        pre = tr[(tt >= t0 - 0.1) & (tt < t0)]
        row["fz_H3end_tr"] = float(np.mean(pre[:, 16] - tare[2])) if len(pre) else None
        row["tipA_H3end"] = pre[:, 3:5].mean(0).round(2).tolist() if len(pre) else None
        row["tipB_H3end"] = pre[:, 5:7].mean(0).round(2).tolist() if len(pre) else None
        # A contact loss: first trace row in H4 where both A tip forces < 0.05 N (and stay)
        lost = np.flatnonzero((h4[:, 3] < 0.05) & (h4[:, 4] < 0.05))
        tl = None
        for q in lost:
            if np.all((h4[q:q + 40, 3] < 0.05) & (h4[q:q + 40, 4] < 0.05)):
                tl = h4[q, 0]; break
        if tl is not None:
            jj = np.argmin(np.abs(st - tl)); row["apA_at_A_contact_loss"] = float(sap[jj])
        if len(i):
            ts = float(st[i[0]])
            w = (st >= ts - 1e-9) & (st < ts + 0.15 - 1e-9)
            wt = (tt >= ts - 1e-9) & (tt < ts + 0.15 - 1e-9)
            row["t_sep"] = ts
            row["mean_N_offline"] = float(np.mean(sf_[w, 2] - tare[2]))
            row["mean_N_noisefree"] = float(np.mean(tr[wt, 16] - tare[2]))
            row["tipA_at_sep"] = tr[np.argmin(np.abs(tt - ts)), 3:5].round(2).tolist()
            row["A_contact_after_sep_s"] = None if tl is None else float(tl - ts)
            i0 = np.argmin(np.abs(tt - ts))
            axA = tr[i0, 25:28] - tr[i0, 19:22]; axB = tr[i0, 25:28] - tr[i0, 22:25]
            row["A_approach"] = (axA / np.linalg.norm(axA)).round(2).tolist()
            row["B_approach"] = (axB / np.linalg.norm(axB)).round(2).tolist()
        if a is not None:
            row["mean_N_rec"], row["result"] = a.get("mean_N"), a.get("result")
        endw = h4[h4[:, 0] > h4[-1, 0] - 0.2]
        row["fz_H4end_tr"] = float(np.mean(endw[:, 16] - tare[2]))
        row["min_sup_H4"] = int(h4[:, 2].min())
        hl = (r.get("handoff_logs") or {}).get(str(k), {})
        row["fuse"] = hl.get("fuse"); row["B_target_offset_mm"] = hl.get("B_target_offset_mm")
        row["aperture_end_mm"] = (hl.get("attempts") or [{}])[-1].get("aperture_end_mm") if hl.get("attempts") else None
        pads = (r["phases"].get(f"P1_{k}") or {}).get("pads") or {}
        row["B_pad_normal"] = pads.get("pad_normal")
        row["B_comply_offset_mm"] = (r["phases"].get(f"H3_{k}") or {}).get("B_comply_offset_mm")
        nt = (r["phases"].get(f"H3_{k}") or {}).get("null_tau")
        row["null_tau0"] = None if not nt else nt.get("tau0")
        out.append(row)
    return out

if __name__ == "__main__":
    allrows = []
    for dp in sys.argv[2:]:
        for j, tf, sf in recs(dp):
            try:
                allrows += [dict(x, dir=dp) for x in rows_for(j, tf, sf)]
            except Exception as e:
                print("ERR", j, repr(e))
    json.dump(allrows, open(sys.argv[1], "w"), indent=1)
    for x in allrows:
        print(f"{x['rec'][:22]:22s} k={x['k']:2d} pz={x['padA_z'] if x['padA_z'] is None else round(x['padA_z'],2)} "
              f"Aax={x.get('A_approach')} Bpad={None if not x['B_pad_normal'] else [round(v,1) for v in x['B_pad_normal']]} "
              f"fzH3={x['fz_H3end_tr'] if x['fz_H3end_tr'] is None else round(x['fz_H3end_tr'],2)} "
              f"tipA@sep={x.get('tipA_at_sep')} Acont+={None if x.get('A_contact_after_sep_s') is None else round(x['A_contact_after_sep_s'],3)} "
              f"apA_loss={None if x.get('apA_at_A_contact_loss') is None else round(x['apA_at_A_contact_loss'],2)} "
              f"mN={None if x.get('mean_N_offline') is None else round(x['mean_N_offline'],3)} rec={x.get('result')}")
