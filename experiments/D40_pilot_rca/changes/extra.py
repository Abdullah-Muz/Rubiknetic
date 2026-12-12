"""D40 changes: carry-edge exposure and an exact rank test on the E_z A7d loads (numpy/json only; post-hoc)."""
import itertools
import json
import re
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
D28 = REPO / "experiments" / "D28_g4_planner"
D = json.loads((HERE / "compare.json").read_text(encoding="utf-8"))
S = json.loads((HERE / "summary.json").read_text(encoding="utf-8"))
EARLIER = ("D26_pilot", "D26_dev", "D28_dev")
out = {}

# ---- carry edges executed per tour record (plan op order; D26 tour.py records: D22 plan, INFERENCE) ------------------
carries = {}
for r in D["records"]:
    if r["role"] not in ("rate", "rerun", "fault"):
        continue
    rec = json.loads((REPO / r["file"]).read_text(encoding="utf-8"))
    p = rec.get("plan") or "results/compiled/d22_tour.json"
    if r["file"].startswith("experiments/D26"):
        p = "results/compiled/d22_tour.json"
    cand = [D28 / p, REPO / p, Path(p)]
    plan = next((json.loads(c.read_text(encoding="utf-8")) for c in cand if c.exists()), None)
    if plan is None:
        continue
    plan_carries = [o for o in plan["ops"] if o["op"] == "carry"]
    executed = [n for n in rec["phases"] if re.match(r"^C2_carry(#\d+)?$", n)]
    for j, n in enumerate(executed):
        if j >= len(plan_carries):
            break
        o = plan_carries[j]
        pl = o.get("plan") or {}
        key = f"{str(pl.get('from'))[5:]} > {str(pl.get('to'))[5:]} br{pl.get('branch')}/{pl.get('n_branches')}"
        ph = rec["phases"][n]
        bad = bool(ph.get("unsupported_steps")) or bool(ph.get("arm_arm"))
        grp = "pilot" if r["source"] == "D10_pilot" else ("earlier_" + r["role"])
        g = carries.setdefault(key, {})
        g.setdefault(grp, [0, 0])
        g[grp][0] += 1
        g[grp][1] += int(bad)
print("== carry edges executed (count, unsupported/arm_arm in C2): by group; records of all roles, NOT deduplicated")
for k, v in sorted(carries.items()):
    print(f"  {k:55s} {v}")
out["carries"] = carries

# ---- exact one-sided rank-sum test: pilot E_z A7d loads lower than earlier E_z loads (rate/rerun, dedup) ---------------
ez = [x for x in S["E_z"] if x["mean_N"] is not None]
seen, e_vals = set(), []
for x in reversed(ez):
    if x["source"] in EARLIER and x["role"] in ("rate", "rerun"):
        key = (x["seed"], x["hold"], x["k"], x["entry"].split("_")[0] if False else None)
        k2 = (x["seed"], x["hold"], x["k"], tuple(x["ctx"]))
        if k2 in seen:
            continue
        seen.add(k2)
        e_vals.append(x["mean_N"])
p_vals = [x["mean_N"] for x in ez if x["source"] == "D10_pilot"]
allv = np.array(e_vals + p_vals)
ranks = allv.argsort().argsort() + 1.0
n1 = len(p_vals)
obs = ranks[len(e_vals):].sum()
cnt = tot = 0
for comb in itertools.combinations(range(len(allv)), n1):
    tot += 1
    cnt += ranks[list(comb)].sum() <= obs + 1e-9
out["E_z_rank_sum"] = {"label": "POST-HOC exact permutation test (one-sided: pilot lower); earlier = rate/rerun "
                                "records deduplicated by seed/hold/k/context",
                       "earlier_n": len(e_vals), "earlier_sorted": sorted(round(v, 3) for v in e_vals),
                       "pilot_n": n1, "pilot_sorted": sorted(round(v, 3) for v in p_vals),
                       "p_one_sided": cnt / tot, "below_0p11": [sum(v < 0.11 for v in e_vals), sum(v < 0.11 for v in p_vals)]}
from math import comb
k_p, n_p, k_e, n_e = sum(v < 0.11 for v in p_vals), n1, sum(v < 0.11 for v in e_vals), len(e_vals)
out["E_z_fisher_below_0p11"] = {"pilot": [k_p, n_p], "earlier": [k_e, n_e],
                                "p_one_sided": sum(comb(k_p + k_e, x) * comb(n_p + n_e - k_p - k_e, n_p - x)
                                                   for x in range(k_p, min(k_p + k_e, n_p) + 1)) / comb(n_p + n_e, n_p)}
print(json.dumps({k: v for k, v in out.items() if k != "carries"}, indent=1))
(HERE / "extra.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
