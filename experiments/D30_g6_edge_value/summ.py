"""D30: print markdown tables from results/evaluate.json and results/ranking_*.json (no computation beyond means).
Usage: python experiments/D30_g6_edge_value/summ.py"""
import json
import os

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results") + os.sep
ev = json.load(open(D + "evaluate.json"))
PL_S = 0.54        # planner.plan() s per full solution, allowed set (crosscheck.json live mean, rounded)


def e(x):
    return " ".join(x[1:]) if x[0] != "turn" else " ".join(x)


for rn in ev["meta"]["rankings"]:
    r = json.load(open(D + f"ranking_{rn}.json"))
    print(f"\n### Ranking optimised for `{rn}` (dev); greedy steps")
    print("| Rank | Edge | Step kind | Dev objective after (h) |")
    print("|---|---|---|---|")
    for c in r["curve"][1:]:
        print(f"| {c['k']} | {c['added'][0]} {e(c['added'])} | | {c['wall_h_mean']} |")
    for name in ("dev", "heldout"):
        s = ev["sets"][name]
        print(f"\n#### Curve, ranking `{rn}`, {name} (N={s['n']}, seeds {s['seed0']}+)")
        print("| k | t20: h | t20: handoffs | t20: reorients | t20: saving vs k=0 (mean, min-max) | best of all: h | best of all: handoffs | best of all: reorients | best of all: saving vs k=0 |")
        print("|---|---|---|---|---|---|---|---|---|")
        rows = [(0, s["k0_allowed"])] + [(c["k"], c["policies"]) for c in s["curves"][rn]]
        for k, P in rows:
            a, b = P["t20"], P["pool_all"]
            sa = a.get("saving_vs_k0_h"); sb = b.get("saving_vs_k0_h")
            f = lambda x: "-" if not x else f"{x['mean']:.2f} ({x['min']:.2f} to {x['max']:.2f})"  # noqa: E731
            print(f"| {k} | {a['wall_h']['mean']:.2f} | {a['handoffs']['mean']:.2f} | {a['reorients']['mean']:.2f} | {f(sa)} | "
                  f"{b['wall_h']['mean']:.2f} | {b['handoffs']['mean']:.2f} | {b['reorients']['mean']:.2f} | {f(sb)} |")
        c = s["ceiling_all_but_5_6"]
        print(f"| ceiling (all {ev['meta']['ceiling_edges']} edges but 5, 6) | {c['t20']['wall_h']['mean']:.2f} | {c['t20']['handoffs']['mean']:.2f} | "
              f"{c['t20']['reorients']['mean']:.2f} | - | {c['pool_all']['wall_h']['mean']:.2f} | {c['pool_all']['handoffs']['mean']:.2f} | "
              f"{c['pool_all']['reorients']['mean']:.2f} | - |")

# solution choice table
rn0 = list(ev["meta"]["rankings"])[0]
for name in ("dev", "heldout"):
    s = ev["sets"][name]
    print(f"\n### Solution choice, {name} (N={s['n']})")
    ks = [3, 4, 8]
    hdr = "| Policy | solutions planned (mean) | solver s (mean, max) | planner.plan s (INFERENCE) | k=0: h | k=0: handoffs | k=0: reorients | k=0: moves | " + \
          " | ".join(f"k={k} ({rn0}): h" for k in ks) + " | ceiling: h |"
    print(hdr)
    print("|" + "---|" * (hdr.count("|") - 1))
    for pol in ev["meta"]["policies"]:
        P0 = s["k0_allowed"][pol]; rt = s["runtime"][pol]
        n = rt["n_solutions_planned"]["mean"]
        cells = [f"{s['curves'][rn0][k - 1]['policies'][pol]['wall_h']['mean']:.2f}" for k in ks]
        print(f"| {pol} | {n:.1f} | {rt['solver_s']['mean']:.1f}, {rt['solver_s']['max']:.1f} | {n * PL_S:.1f} | "
              f"{P0['wall_h']['mean']:.2f} | {P0['handoffs']['mean']:.2f} | {P0['reorients']['mean']:.2f} | {P0['moves']['mean']:.2f} | "
              + " | ".join(cells) + f" | {s['ceiling_all_but_5_6'][pol]['wall_h']['mean']:.2f} |")
    print("pool sizes", s["pool_sizes"], "fast s/solution allowed", s["fast_plan_s_per_solution_allowed"],
          "ceiling", s["fast_plan_s_per_solution_ceiling"])
    print("t22 unrestricted (incl. 5, 6)", s["t22_unrestricted_incl_5_6"])
print("\nmeta", {k: ev["meta"][k] for k in ("runtime_s", "peak_rss_mb")})
