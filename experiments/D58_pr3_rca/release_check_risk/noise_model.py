"""Release-check risk, step 2: is the recorded F/T noise exactly what the code says? Re-creates the generator
numpy default_rng([seed, 26]) and compares |recorded force - noise-free trace force| with |draw| for every sample
(the recorded force is rotated to the world frame, which keeps the length). Read-only."""
import glob, json, os
import numpy as np
R = "/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/"
print("record: samples, max | |noise| - |draw| | N, sd per axis, lag-1 autocorrelation of the z noise, H3 nulling steps")
for j in sorted(glob.glob(R + "pilot_r*/run/results/PR*/s*.json") + glob.glob(R + "pilot_d10/run/results/D10/s*.json")):
    r = json.load(open(j)); 
    if r["hold"] != "c1": continue
    S = np.load(j[:-5] + ".signals.npz"); T = np.load(j[:-5] + ".trace.npz")["tr"]
    ph = [k[:-2] for k in S.files if k.endswith("|t")]; t = np.concatenate([S[p + "|t"] for p in ph]); f = np.concatenate([S[p + "|f"] for p in ph])
    o = np.argsort(t, kind="stable"); t, f = t[o], f[o]
    i = np.clip(np.searchsorted(T[:, 0], t - 1e-6), 0, len(T) - 1); assert np.abs(T[i, 0] - t).max() < 1e-6
    d = f - T[i, 14:17]; g = np.random.default_rng([r["seed"], 26]); n = np.empty((len(t), 3))
    for q in range(len(t)):
        n[q] = g.normal(0, .1, 3); g.normal(0, 1., 3)
    e = np.abs(np.linalg.norm(d, axis=1) - np.linalg.norm(n, axis=1)).max(); z = d[:, 2]
    nul = [len((h.get("null_tau") or {}).get("steps_deg", [])) for q, h in r["phases"].items() if q.startswith("H3_")]
    print(os.path.basename(j)[:-5], len(t), f"{e:.1e}", d.std(0).round(4), round(float(np.corrcoef(z[1:], z[:-1])[0, 1]), 4), sum(nul), "of", len(nul), "releases")
