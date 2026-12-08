"""P-179 3c: choose the fewest compiled sequences (results/compile_batch_k8_L6.json) that together use every enabled
new edge (coverage greedy_order[:8]) at least once; ties broken by the wall model (375 s per handoff or reorient,
470 s per turn). Static selection; UNSCORED."""
import itertools, json
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
B = json.loads((HERE / "results" / "compile_batch_k8_L6.json").read_text())
cov = json.loads((HERE / "results" / "coverage_coax_L6.json").read_text())
new8 = [tuple(map(str, e)) for e, _ in cov["greedy_order"][:8]]
recs = [r for r in B["records"] if r["fail"] is None]
uses = {r["j"]: {tuple(e) for e in r["unrun_edges"]} & set(new8) for r in recs}
wall = {r["j"]: 375 * (r["cost"][0] + r["cost"][1]) + 470 * 6 for r in recs}
print("compiled", len(recs), "/", B["meta"]["n"], "| search expansions max", max(r["search"]["expansions"] for r in recs),
      "| compile s median", np.median([r["s"] for r in recs]), "max", max(r["s"] for r in recs))
print("min pose clearances over all (m):", {k: min(r["min_pose_clear_m"].get(k, 1) for r in recs) for k in recs[0]["min_pose_clear_m"]})
print("sequences using each new edge:", [sum(e in u for u in uses.values()) for e in new8])
for k in range(1, 6):
    best = None
    for combo in itertools.combinations(sorted(uses), k):
        if set().union(*(uses[j] for j in combo)) >= set(new8):
            w = sum(wall[j] for j in combo)
            if best is None or w < best[0]:
                best = (w, combo)
    if best:
        print("k =", k, "wall model h", round(best[0] / 3600, 2))
        for j in best[1]:
            r = next(x for x in recs if x["j"] == j)
            print("   j", j, "seq", B["meta"]["seed0"] + j, r["moves"], "cost (handoffs, reorients)", r["cost"],
                  "new edges", sorted(new8.index(e) + 1 for e in uses[j]), "wall h", round(wall[j] / 3600, 2))
        out = {"meta": {"note": "P-179 3c selection; static; UNSCORED"}, "new_edges": new8,
               "selected": [{"j": j, "seq_seed": B["meta"]["seed0"] + j,
                             "moves": next(x for x in recs if x["j"] == j)["moves"],
                             "new_edge_idx": sorted(new8.index(e) + 1 for e in uses[j])} for j in best[1]]}
        (HERE / "results" / "dev_selection.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
        break
