"""D33: print the README tables from results/precheck.json (read-only).

Usage: python experiments/D33_edge_precheck/summ.py [results/precheck.json]
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
r = json.loads(Path(sys.argv[1] if len(sys.argv) > 1 else HERE / "results" / "precheck.json").read_text(encoding="utf-8"))
mm = lambda v: "n/a" if v is None else f"{v * 1e3:.1f}"  # noqa: E731


def short(e):
    return " ".join(x.replace("COAX-", "") for x in e[1:])


print("## meta")
print({k: r["meta"][k] for k in ("runtime_s", "vm_hwm_mb", "standscene_equivalence_max_abs_diff_m",
                                  "standscene_equivalence_cases", "stand_box")})
print("harvest", r["harvest"])
print("recorded allowed minima", {k: mm(v) for k, v in r["recorded_allowed_minima"].items()})

print("\n## rank 1 (Compiler.transit)")
for x in r["rank1"]["results"]:
    ch = x.get("chosen") or {}
    comp = x.get("completion_extra") or {}
    cmin = min(((k, kk, vv["min_m"], vv["class"]) for k, v in comp.items() for kk, vv in v.items() if vv),
               key=lambda t: t[2], default=None)
    print(f"uses {x['start_uses']:4d} ok {x['compile_ok']} score {mm(ch.get('score_m'))} clear {mm(ch.get('clear_m'))} "
          f"path {ch.get('path')} near {ch.get('near')} margin {ch.get('margin_deg') and round(ch['margin_deg'], 1)} "
          f"branches {x['n_passing_branches']} end_known {x.get('end_matches_known_branch')} "
          f"completion_min {cmin and (cmin[0], cmin[1], mm(cmin[2]), cmin[3])} t {x['runtime_s']:.0f}s")
print("counterpart recorded", json.dumps(r["rank1"]["counterpart_recorded"]))
for k, v in r["rank1"]["a_receive_completion_run_edges"].items():
    print("  run-edge completion", k, [(e["uses"], mm(e["min_m"])) for e in v])

print("\n## rank 2 (Compiler.b_receive)")
for nm in ("results", "recomputed_mirror_run_edge", "recomputed_G2_run_edge"):
    for x in r["rank2"][nm]:
        lm = x["line_min"] or {}
        print(nm, f"uses {x['start_uses']:4d} ok {x['compile_ok']} line_min {mm(x['line_min_m'])}",
              {k: {c: mm(v) for c, v in d.items() if c in ('arm_arm', 'robot_cube', 'self_B')} for k, d in lm.items()},
              "completion_min", mm(x["completion_min_m"]))
print("counterpart recorded", json.dumps(r["rank2"]["counterpart_recorded"]))

print("\n## carries")
for nm, c in r["carries"].items():
    print(f"-- {nm} {short(c['edge'])} rot {c['rotation_deg']:.0f} deg; Qc matches graph {c['Qc_matches_graph']}; "
          f"start branches {c['starts_total_branches']}; recorded {c['recorded']}")
    for x in c["results"]:
        ch = x["chosen"] or {}
        ss = [s for s in x["senses"] if s["ik"]]
        print(f"   uses {x['start_uses']:4d} ok {x['compile_ok']} clear {mm(ch.get('clear_m'))} ({ch.get('worst_class')}) "
              f"step {ch.get('max_step_rad') and round(ch['max_step_rad'], 3)} margin_end {ch.get('margin_end_deg') and round(ch['margin_end_deg'], 1)} "
              f"end_known {x.get('end_matches_known_branch')} senses_ik {len(ss)}/{len(x['senses'])}")
        for s in ss:
            st = s["stand"]
            print(f"      sense {s['sense']} axis {s['axis']} chosen {s['is_chosen']} stand_A {mm(st['robot_stand_A_m'])} "
                  f"no_hull {mm(st['robot_stand_A_no_hull_m'])} ({st['nearest_A_body_no_hull']} @ {st['at_fraction_no_hull']}) "
                  f"cube_stand {mm(st['cube_stand_m'])} fine_block {mm(st['fine_blocking_min_m'])} {st['fine_blocking_class']}")

print("\n## downstream (branch continuity)")
for d in r["downstream"]:
    print(d["gid"], d["from"], "uses", d["uses"], "known", d["known_branch"])
    for o in d["ops"]:
        print("   ", short(o["edge"]), "ok", o["ok"], o.get("fail"), "relaxed_ok", o.get("relaxed_ok"),
              {k: mm(o.get(k)) for k in ("line_min_m", "sweep_min_m", "path_score_m", "fine_blocking_min_m",
                                         "robot_stand_A_m", "robot_stand_A_no_hull_m") if o.get(k) is not None})

if "sim_carries" in r:
    print("\n## simulated carries (records) vs static stand clearance of the executed planned path")
    agg = defaultdict(list)
    for x in r["sim_carries"]:
        agg[short(x["edge"])].append(x)
    for k, v in sorted(agg.items()):
        st = [x["static_stand"] for x in v]
        tr = [x["trace"] for x in v if x.get("trace")]
        print(f"{k}: runs {len(v)} (c1 {sum(x['hold'] == 'c1' for x in v)}, straddle {sum(x['hold'] == 'straddle' for x in v)}); "
              f"robot_stand>0 in {sum((x['robot_stand'] or 0) > 0 for x in v)}; "
              f"static stand_A min {mm(min(s['robot_stand_A_m'] for s in st))} no_hull min {mm(min(s['robot_stand_A_no_hull_m'] for s in st))} "
              f"max {mm(max(s['robot_stand_A_no_hull_m'] for s in st))}; "
              f"grip dev max {max((t['gripper_dev_from_plan_max_mm'] for t in tr), default=float('nan')):.2f} mm; "
              f"core off max {max((t['core_offset_from_C_max_mm'] for t in tr), default=float('nan')):.2f} mm")
        for x in v:
            t = x.get("trace") or {}
            print(f"    {x['record']} {x['phase']} hold {x['hold']} stand {x['robot_stand']} static_no_hull "
                  f"{mm(x['static_stand']['robot_stand_A_no_hull_m'])} dev {t.get('gripper_dev_from_plan_max_mm', float('nan')):.2f} "
                  f"p95 {t.get('gripper_dev_p95_mm', float('nan')):.2f} core {t.get('core_offset_from_C_max_mm', float('nan')):.2f}")
if "compiled_carry_stand_by_edge" in r:
    print("\n## every distinct compiled carry path, by edge")
    for k, v in sorted(r["compiled_carry_stand_by_edge"].items(), key=lambda kv: kv[1]["robot_stand_A_no_hull_min_m"]):
        print(f"{k.replace('COAX-', '')}: paths {v['distinct_paths']} stand_A {mm(v['robot_stand_A_min_m'])}..{mm(v['robot_stand_A_max_m'])} "
              f"no_hull min {mm(v['robot_stand_A_no_hull_min_m'])} cube_stand min {mm(v['cube_stand_min_m'])} {v['nearest_bodies']}")
if "d26_carry_static_stand" in r:
    print("D26 carry", [(mm(s["robot_stand_A_m"]), mm(s["robot_stand_A_no_hull_m"])) for s in r["d26_carry_static_stand"]])
