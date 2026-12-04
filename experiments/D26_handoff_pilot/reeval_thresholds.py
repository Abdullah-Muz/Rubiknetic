"""D26 monitor recalibration (P-175 (3)): re-evaluates every logged robot-signal export under the active threshold set
(dev2) and the proposal (dev3), and counts the rules that fire per group:
- dev_* / pilot_*: single-handoff runs (reserve seeds / pilot seeds), clean or with a fault (F1-F5);
- *_handoffs: tour handoffs (tour_dev2: code before the pad-axis fix, handoffs 1-7 only; tour_dev3: current code;
  pilot_tour: fresh pilot seeds, check only).
Exports recorded before the padA_z sample key are evaluated with A's NOMINAL pad axis at the grasp (D22 plan).
dev3 was set on reserve-seed data only; pilot rows are a check, not a fit. Usage: python reeval_thresholds.py
"""
import sys, json, numpy as np
from pathlib import Path
from collections import Counter
D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
import signals as SG
plan = json.loads((D / "results/tour_plan.json").read_text())
Rz = lambda j: abs(np.array(plan["transits"][j]["chosen"]["R_grasp"])[2][1])
PADZ = {1: 0.0, 3: Rz(0), 5: 0.0, 7: Rz(2), 9: Rz(3)}     # nominal A grasp before each B receive (G2, t0, carry, t2, t3)
res = {}
def add(grp, name, ev):
    res.setdefault(grp, {}).setdefault(name, Counter())
    for f in {x["rule"] for x in ev["fires"]}: res[grp][name][f] += 1
    res[grp][name]["_n"] += 1
for d in ("dev_runs3", "dev_runs4", "dev_runs5", "dev_runs6", "pilot_runs", "pilot_next"):
    for f in sorted((D / d).glob("signals_*.npz")):
        tag = f.stem[8:]
        rec = json.loads((D / d / f"handoff_{tag}.json").read_text())
        if rec.get("void"): continue
        S, tare = SG.samples_from_export(np.load(f))
        grp = ("pilot" if d.startswith("pilot") else "dev") + ("_fault_" + rec["fault"] if rec.get("fault") else "_clean")
        for name in ("dev2", "dev3"):
            add(grp, name, SG.evaluate(S, tare, SG.THRESHOLDS[name], padA_z=0.0))
for d in ("tour_dev2", "tour_dev3", "pilot_tour"):
    for f in sorted((D / d).glob("signals_*.npz")):
        S, tare = SG.samples_from_export(np.load(f))
        for k in range(1, 11):
            if d == "tour_dev2" and k > 7: continue
            if f"H2_{k}" in S:
                m = {p: S[f"{p}_{k}"] for p in ("H1", "H2", "H3", "H4", "H5") if f"{p}_{k}" in S}
            elif f"R2_{k}" in S:
                m = {p: S[f"{p}_{k}"] for p in ("R2", "R3", "R4", "R5") if f"{p}_{k}" in S}
            else: continue
            grp = {"tour_dev2": "dev_tour2_before_fix", "tour_dev3": "dev_tour3", "pilot_tour": "pilot_tour"}[d] + "_handoffs"
            for name in ("dev2", "dev3"):
                add(grp, name, SG.evaluate(m, tare, SG.THRESHOLDS[name], padA_z=PADZ.get(k)))
print("PADZ", PADZ)
for g in sorted(res):
    for name in ("dev2", "dev3"):
        c = res[g][name]; n = c.pop("_n")
        print(f"{g:22s} {name}: n={n} fires {dict(sorted(c.items()))}")
