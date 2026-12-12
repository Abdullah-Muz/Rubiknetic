"""D40 RCA: A's approach axis and A7d-style window mean in D26 single-handoff runs (start grasp), where trace+signals exist."""
import glob, json, os, sys, numpy as np
for d in sys.argv[1:]:
    n = 0; geos = {}; ms = []
    for j in sorted(glob.glob(d + "/handoff_*.json")):
        tag = os.path.basename(j)[8:-5]
        tf, sf = f"{d}/trace_{tag}.npz", f"{d}/signals_{tag}.npz"
        if not (os.path.exists(tf) and os.path.exists(sf)):
            continue
        T = np.load(tf); Z = np.load(sf)
        tr = T["tr"] if "tr" in T.files else T[T.files[0]]; tare = Z["tare"]
        if "H4|t" not in Z.files or np.isnan(tare).any():
            continue
        st, sf_, sap = Z["H4|t"], Z["H4|f"], Z["H4|apA"]
        pz = float(Z["H4|padA_z"][0]) if "H4|padA_z" in Z.files else None
        i = np.flatnonzero(sap > (58.5 if (pz or 0) > 0.7 else 57.0))
        if not len(i): continue
        ts = st[i[0]]; w = (st >= ts) & (st < ts + 0.15 - 1e-9)
        i0 = np.argmin(np.abs(tr[:, 0] - ts)); ax = tr[i0, 25:28] - tr[i0, 19:22]; ax /= np.linalg.norm(ax)
        g = ("+-"[int(ax[np.argmax(np.abs(ax))] < 0)] + "xyz"[np.argmax(np.abs(ax))], pz is not None and pz > 0.7, pz is None)
        geos[g] = geos.get(g, 0) + 1; ms.append(float(np.mean(sf_[w, 2] - tare[2]))); n += 1
    print(d.split("/")[-1], "n", n, "A approach/padV/padA_z-missing:", geos, "mean_N min", None if not ms else round(min(ms), 3))
