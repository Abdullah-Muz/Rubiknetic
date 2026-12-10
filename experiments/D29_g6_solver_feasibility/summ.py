import json, sys
from collections import Counter
import numpy as np
import os
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results") + os.sep
def st(a):
    a = np.asarray(a, float)
    return {"mean": round(a.mean(), 2), "p50": float(np.percentile(a, 50)), "p95": round(float(np.percentile(a, 95)), 2), "min": float(a.min()), "max": float(a.max())}
if sys.argv[1] == "m":
    r = json.load(open(D + "measure_601000.json"))
    print(r["meta"])
    for k in ("first", "t22_10s", "t20_30s"):
        rows = [x[k] for x in r["rows"]]
        print(k, "solved", sum(x["status"] == "solved" for x in rows), "verified", sum(x["verified"] for x in rows),
              "timed_out", sum(x["timed_out"] for x in rows))
        print("  len", st([x["len"] for x in rows]), sorted(Counter(x["len"] for x in rows).items()))
        print("  time", st([x["s"] for x in rows]))
        print("  p1", st([x["p1"] for x in rows]))
else:
    r = json.load(open(D + "plan_602000.json"))
    print(r["meta"]); print(r["repro_533000"])
    rows = r["rows"]
    for k in ("first", "t22", "t20"):
        xs = [x[k] for x in rows]
        print(k, "planned", sum(x["cost"] is not None for x in xs), "/", len(xs))
        ok = [x for x in xs if x["cost"]]
        print("  len", st([x["len"] for x in ok]))
        print("  handoffs", st([x["cost"][0] for x in ok]), " reorients", st([x["cost"][1] for x in ok]))
        print("  h/move", st([x["cost"][0] / x["len"] for x in ok]))
        print("  wall_h", st([x["wall_h"] for x in ok]))
    xs = [x["t22"]["cost_unrestricted"] for x in rows]
    print("t22 unrestricted handoffs", st([c[0] for c in xs if c]), "reorients", st([c[1] for c in xs if c]))
    b = [x["best_handoffs"] for x in rows if x["best_handoffs"]]
    print("alts", st([x["n_alternatives"] for x in rows]), "planned", st([x["n_alt_planned"] for x in rows]))
    print("best_h len", st([x["len"] for x in b]), "handoffs", st([x["cost"][0] for x in b]), "reor", st([x["cost"][1] for x in b]), "wall", st([x["wall_h"] for x in b]))
    w = [x["best_wall"] for x in rows if x["best_wall"]]
    print("best_wall len", st([x["len"] for x in w]), "handoffs", st([x["cost"][0] for x in w]), "wall", st([x["wall_h"] for x in w]))
    # paired: best-of-alternatives vs t22 (same scramble); and vs t20
    d22 = [x["best_wall"]["wall_h"] - x["t22"]["wall_h"] for x in rows if x["best_wall"]]
    d20 = [x["best_wall"]["wall_h"] - x["t20"]["wall_h"] for x in rows if x["best_wall"]]
    dh = [x["t20"]["cost"][0] - x["t22"]["cost"][0] for x in rows]
    print("best_wall - t22 wall_h", st(d22)); print("best_wall - t20 wall_h", st(d20)); print("t20 - t22 handoffs", st(dh))
    mn = [min(x["t20"]["wall_h"], x["best_wall"]["wall_h"]) for x in rows if x["best_wall"]]
    print("min(t20,best_wall) wall", st(mn))
    # handoffs vs length regression
    L = np.array([x[k]["len"] for x in rows for k in ("first","t22","t20")]); H = np.array([x[k]["cost"][0] for x in rows for k in ("first","t22","t20")])
    print("fit H = a*L + b", np.polyfit(L, H, 1))
