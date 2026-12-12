"""D43 exploration: distribution of A's free-gripper effort level and of u when A's audit contact ends, per source."""
import numpy as np
from common import *
rows = load()
grp = lambda r: "D10" if r["src"] == "D10" else ("D26single" if r["kind"] == "clean_single" else ("tours" if r["kind"] == "clean_tour" else "drop"))
out = {}
for r in rows:
    u = effort_mrad(r); u2 = 1e3 * (ctrl_cmd(r) - r["qgA"])
    t = r["t"]; ce = a_contact_end(r)
    late = (t > (ce or r["t_sep"]) + 0.1) & (t < (ce or r["t_sep"]) + 0.6) & np.isfinite(u)
    a = r["truth_tips"][:, :2].sum(1)
    i1 = np.flatnonzero((a < 1.0) & (t > r["t_h4"] + 0.2))
    g = out.setdefault(grp(r), {"ufree": [], "u_at_1N": [], "ufree_nodamp": [], "late_rate": []})
    if late.sum() > 5:
        g["ufree"].append(np.median(u[late])); g["ufree_nodamp"].append(np.median(u2[late]))
        g["late_rate"].append(np.median(np.gradient(r["apA"], t)[late]))
    if len(i1): g["u_at_1N"].append(u[i1[0]])
for k, g in out.items():
    for kk, v in g.items():
        v = np.array(v)
        if len(v): print(k, kk, "n", len(v), "min %.2f p5 %.2f med %.2f p95 %.2f max %.2f" % (v.min(), *np.percentile(v, [5, 50, 95]), v.max()))
