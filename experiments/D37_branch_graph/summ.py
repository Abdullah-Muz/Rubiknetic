"""D37: print the summary tables from results/graph.json, validate.json and rescore.json (no computation)."""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

R = Path(__file__).resolve().parent / "results"


def main():
    g = json.loads((R / "graph.json").read_text(encoding="utf-8"))
    m = g["meta"]
    print("## graph")
    print("meta", {k: m.get(k) for k in ("history_plans", "expanded", "runtime_s", "vm_hwm_mb", "stopped", "frontier")})
    cls = g["classes"]
    for gid, cs in cls.items():
        print(f"  {gid}: classes {len(cs)} (history {sum(c['origin'] == 'history' for c in cs)}, closure "
              f"{sum(c['origin'] == 'closure' for c in cs)}), expanded {sum(bool(c.get('expanded')) for c in cs)}")
    print("  unexpanded:", m.get("unexpanded"))
    print("  calls:", g["calls"])
    # per edge: classes from which the step passes (strict / relaxed) and number of distinct landing classes
    per = {}
    for cid, node in g["nodes"].items():
        for k, r in node["steps"].items():
            d = per.setdefault(k, Counter())
            d["from"] += 1
            d["ok"] += bool(r["ok"])
            if "relaxed" in r:
                d["relaxed_ok"] += bool(r["relaxed"]["ok"])
                d["gate_fail"] += not r["gate_ok"]
                for c in r["relaxed"]["alt_cls"]:
                    d["land:" + c] += 1
        for k, r in node["transit"].items():
            d = per.setdefault(k + " (transit from " + cid[0] + ")", Counter())
            d["from"] += 1
            d["ok"] += bool(r["ok"])
            d["ok_nonnear"] += any(not a["near"] for a in r["alts"])
            d["alts"] += len(r["alts"])
            for c in r["alt_cls"]:
                d["land:" + c] += 1
    print("## per edge (from = expanded classes evaluated)")
    for k in sorted(per):
        d = per[k]
        lands = sorted({x[5:] for x in d if x.startswith("land:")})
        print(f"  {k}: " + ", ".join(f"{x} {d[x]}" for x in ("from", "ok", "relaxed_ok", "gate_fail", "ok_nonnear", "alts")
                                     if x in d) + f"; landing classes {len(lands)}")
    for name in ("validate", "rescore"):
        p = R / f"{name}.json"
        if not p.exists():
            continue
        d = json.loads(p.read_text(encoding="utf-8"))
        print(f"## {name}")
        if name == "validate":
            for gm in ("exact_gate", "rep_gate"):
                for k, v in d["step_level"][gm].items():
                    print(f"  step {gm} {k}: {v}")
            print("  step disagreements:", d["step_disagreement_count"], d["step_disagreement_by_edge"][:12])
            print("  step unknown by class:", d["step_unknown_by_cls"][:20], "outside:", d["step_outside"])
            print("  class homogeneity:", d["class_homogeneity"]["pairs"], "pairs; mixed",
                  d["class_homogeneity"]["mixed_outcome_pairs"][:10])
            print("  posture residual:", d["posture_residual"])
            print("  graph landing residual <= 1e-6:", d["graph_landing_residual_le_1e-6"])
            for gm, v in d["plan_level"].items():
                for ver, x in v.items():
                    print(f"  plan {gm} {ver}: {x}")
            print("  rank3 downstream:")
            for r in d["rank3_downstream"]:
                print("   ", r["from"], "->", r["land_cls"], f"resid {r['land_residual']:.2e}", r["rank3_strict_ok"],
                      {k.split('|')[-1]: (v["strict_path_gate"], v["relaxed"]) for k, v in r["next"].items()})
        else:
            for k, v in d["summary"].items():
                print(f"  {k}: {v}")
            for m_, v in d["rerank"].items():
                print(f"  rerank {m_}: base {v['base_dev']} / {v['base_heldout']} order {v['order']}")
                for s in v["steps"]:
                    print(f"     +rank {s['added_d30_rank']}: dev {s['dev']} heldout {s['heldout']}")
            print("  meta", {k: d["meta"].get(k) for k in ("runtime_s", "vm_hwm_mb")})


if __name__ == "__main__":
    sys.exit(main())
