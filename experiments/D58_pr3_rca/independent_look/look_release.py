"""PR3 independent look, part 4: how close the release check (A7d, C2c) came to a FALSE stop. The trace holds the
noise-free wrist force at the same 200 Hz instants; the online check used it with 0.1 N noise per axis (one draw per
tour seed). Here the noise is drawn again (window samples and tare) and the rule applied. Arithmetic on recorded
data; no simulation; assumes the motion itself does not depend on this noise before the decision."""
import json
from pathlib import Path
import numpy as np
R = Path("/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r3/run/results/PR3"); rng = np.random.default_rng(20261224)
N = 20000; out = []; diffs = []
for sd in range(28163, 28173):
    r = json.loads((R / f"s{sd}.json").read_bytes()); z = np.load(R / f"s{sd}.trace.npz", allow_pickle=False); sg = np.load(R / f"s{sd}.signals.npz", allow_pickle=False)
    tr = z["tr"]; T = tr[:, 0]; fz = tr[:, 16]
    h0 = sg["H0|t"][-60:]; at = lambda t: np.searchsorted(T, t - 1e-6)
    assert np.abs(T[at(h0)] - h0).max() < 1e-6
    tare = fz[at(h0)].mean()
    for L in r["A7d_log"]:
        t = sg[f"H4_{L['k']}|t"]; i0 = int(np.argmin(np.abs(t - L["t_sep"]))); f0 = fz[at(t)] - tare
        diffs.append(np.std(sg[f"H4_{L['k']}|f"][:, 2] - sg["H0|f"][-60:, 2].mean() - f0))
        tn = rng.normal(0, .1 / np.sqrt(60), N); alive = np.ones(N, bool); drop = np.zeros(N, bool); first = None
        for w in range(4):
            a, b = i0 + 30 * w + (w > 0), i0 + 30 * (w + 1)
            x = t[a:b] - t[a]; y = f0[a:b] + rng.normal(0, .1, (N, b - a)) - tn[:, None]
            m = y.mean(1); s = ((y - m[:, None]) * (x - x.mean())).sum(1) / ((x - x.mean()) ** 2).sum()
            if w == 0: first = (f0[a:b].mean(), np.polyfit(x, f0[a:b], 1)[0])
            ok = m >= .11; rec = ~ok & ((m < -.11) | (s > 2.5)); d = ~ok & ~rec
            drop |= alive & (d | (rec & (w == 3))); alive &= rec
        out.append((drop.mean(), f"s{sd}", L["k"], first, L["windows"][0]["mean_N"], len(L["windows"])))
p = np.array([o[0] for o in out]); print("noise sd check (N):", round(float(np.median(diffs)), 4))
print("releases", len(out), "| recorded first-window mean below 0.216 N (the clean minimum of P-182):", sum(o[4] < .216 for o in out))
print("false-stop probability per release: largest"); [print("  ", round(float(o[0]), 4), o[1], "k", o[2], "noise-free mean N, slope N/s", [round(float(v), 3) for v in o[3]], "recorded", round(o[4], 3), "windows", o[5]) for o in sorted(out, reverse=True)[:8]]
print("expected false stops in these 82 releases:", round(float(p.sum()), 4), "| chance of at least one in the 10 tours:", round(float(1 - np.prod(1 - p)), 4))
