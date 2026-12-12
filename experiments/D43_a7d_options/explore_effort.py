"""D43 exploration: A's reconstructed servo effort vs A's audit tip forces; apA rate; apB at drops."""
import numpy as np
from common import *
rows = load()
pairs = []
for r in rows:
    u = effort_mrad(r); a = r["truth_tips"][:, :2].sum(1)
    ok = np.isfinite(u) & (r["t"] - r["t_h4"] > 0.15)
    pairs.append((u[ok], a[ok]))
U = np.concatenate([p[0] for p in pairs]); A = np.concatenate([p[1] for p in pairs])
print("corr(u, A tip sum) all", np.corrcoef(U, A)[0, 1].round(3), "n", len(U))
for lo, hi in [(-9, -1), (-1, 0), (0, 0.5), (0.5, 1), (1, 2), (2, 4), (4, 8), (8, 30)]:
    m = (U >= lo) & (U < hi)
    if m.sum(): print(f"u in [{lo},{hi}) mrad: n {m.sum()} A sum median {np.median(A[m]):.2f} N, p95 {np.percentile(A[m],95):.2f}, p5 {np.percentile(A[m],5):.2f}")
# per class: u at t_sep, A contact end vs sep
for r in rows:
    if r["kind"] == "drop" or (r["src"] == "D10" and r["A_from_above"]):
        u = effort_mrad(r); ts = r["t_sep"]; i = np.searchsorted(r["t"], ts)
        ce = a_contact_end(r)
        print(r["src"][-10:], r["rec"][:22], r["ph"], "A_above", r["A_from_above"], f"u@sep {u[i]:+.2f} mrad", "Acontact_end-sep",
              None if ce is None else round(ce - ts, 3), "fu-sep", None if r["first_unsupported_t"] is None else round(r["first_unsupported_t"] - ts, 3),
              f"apB@sep {r['apB'][i]:.2f}", f"apB range {r['apB'].min():.1f}-{r['apB'].max():.1f}")
for r in rows:
    if r["kind"] == "drop":
        u = effort_mrad(r); ts = r["t_sep"]
        print("---", r["rec"], r["ph"])
        for k in range(0, len(r["t"]), 10):
            dt = r["t"][k] - ts
            if -1.0 < dt < 0.5:
                print(f"{dt:+.3f} apA {r['apA'][k]:.2f} apB {r['apB'][k]:.2f} fz {r['fz'][k]:+.2f} u {u[k]:+.2f} tipsA {r['truth_tips'][k,0]:.2f} {r['truth_tips'][k,1]:.2f} tipsB {r['truth_tips'][k,2]:.2f} {r['truth_tips'][k,3]:.2f} sup {r['truth_sup'][k]}")
