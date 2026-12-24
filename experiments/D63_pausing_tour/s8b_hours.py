"""D63: how many machine-hours do G5's stages S7 and S8b need, now that the hidden part must end at the start grasp? (INFERENCE; UNSCORED; 2026-12-24). No MuJoCo; reads records, changes nothing.

  python -B s8b_hours.py --records DIR      DIR: ten records ``s*.json`` of round 3 (PR3); prints JSON

  1. simulated seconds of a turn, a handoff and a carry: from the phases of the ten round-3 tours; checked on each tour
  2. operations of a G5 tour: 100 made-up three-turn hidden parts that end at the start (``return_home.py``, arm B unrolled), and G4's plan for undoing them. Three hidden turns are undone by at most
     three; the draft's "six face turns" are three hidden and three solving (v2.1 section 2.3)
  3. wall time for one simulated second: means of the three G4 pilots (15.9, 16.4, 17.6), one tour per process
  4. compiling: 24 to 45 s per operation; pictures and reading: 0.1 h per tour (v2.1 section 6.3: 9-12 h for 48 tours with the second plan; the plan taken off)
A fault tour ends at its fault at the earliest: here at the second turn after the pause. "Fault not caught" is the same tour to its end.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.modules["mujoco"] = None
    sys.dont_write_bytecode = True

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
WALL_PER_SIM, COMPILE_S, CAMERA_H = (15.9, 17.6), (24, 45), 0.1
B, A, T, C = ("P1", "H1", "H2", "H3", "H4", "H5", "H6"), ("T1", "R1", "R2", "R3", "R4", "R5", "R6"), ("TP", "TA", "TURN", "TR"), ("C1", "C2", "C3")
KIND = {"turn": "turn", "carry": "carry", "b_receive": "handoff", "a_receive": "handoff"}


def phase_kind(name: str) -> str:
    p = name.split("#")[0].split("_")[0]
    return "handoff" if p in A + B else "turn" if p in T or (p == "Z" and "_t" in name) else "carry" if p in C else "handoff" if p == "Z" else "rest"


def seconds(records: list) -> tuple[dict, list]:
    """({kind: simulated seconds per operation, "rest": per tour}, error of that model for each tour in per cent)."""
    tot, n = dict.fromkeys(("turn", "handoff", "carry", "rest"), 0.0), dict.fromkeys(("turn", "handoff", "carry"), 0)
    for r in records:
        for name, p in r["phases"].items():
            tot[phase_kind(name)] += p["sim_s"]
        for o in r["ops"]:
            n[KIND[o.split(":")[0]]] += 1
    s = {**{k: tot[k] / n[k] for k in n}, "rest": tot["rest"] / len(records)}
    return s, [100 * ((s["rest"] + sum(s[KIND[o.split(":")[0]]] for o in r["ops"])) / r["sim_time_s"] - 1) for r in records]


def parts(n: int = 100) -> list:
    """[(steps of the hidden part, of the second plan, of the second plan up to its second turn)]."""
    from return_home import HomePlanner

    from rubiknetic.cube_logic import invert, random_scramble
    p, out = HomePlanner(), []
    for seed in range(886000, 886000 + n):
        m = random_scramble(3, seed)
        a, b = p.plan(m, unrolled=True)["steps"], p.f.plan(invert(m), list(p.f.starts)[0])["steps"]
        second = [i for i, s in enumerate(b) if s["kind"] == "turn"][:2][-1]
        out.append((a, b, b[:second + 1]))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--records", type=Path, required=True)
    recs = [json.loads(f.read_bytes()) for f in sorted(ap.parse_args().records.glob("s*.json"))]
    s, err = seconds(recs)
    of = lambda steps: sum(s[{"turn": "turn", "handoff": "handoff", "reorient": "carry"}[x["kind"]]] for x in steps)  # noqa: E731
    P = parts()
    clean = s["rest"] + float(np.mean([of(a) + of(b) for a, b, _ in P]))
    fault = s["rest"] + float(np.mean([of(a) + of(e) for a, _, e in P]))
    ops = float(np.mean([len(a) + len(b) for a, b, _ in P]))
    beside = [ops * c / 3600 + CAMERA_H for c in COMPILE_S]                            # per tour, compiling both parts and pictures

    def hours(n_clean: int, n_fault: int, caught: bool) -> list:
        sim = n_clean * clean + n_fault * (fault if caught else clean)
        return [round(sim * w / 3600 + (n_clean + n_fault) * b) for w, b in zip(WALL_PER_SIM, beside)]
    print(json.dumps({
        "records": len(recs), "operations_in_them": round(float(np.mean([len(r["ops"]) for r in recs])), 1), "simulated_seconds": {k: round(v, 1) for k, v in s.items()},
        "error_of_this_model_per_tour_percent": [round(min(err), 1), round(max(err), 1)],
        "operations": {"hidden": round(float(np.mean([len(a) for a, *_ in P])), 1), "second_plan": round(float(np.mean([len(b) for _, b, _ in P])), 1), "together": round(ops, 1),
                       "most": max(len(a) + len(b) for a, b, _ in P), "hidden_parts_over_25": sum(len(a) > 25 for a, *_ in P)},
        "simulated_seconds_per_tour": {"to_the_end": round(clean), "to_the_fault": round(fault), "round_3": round(float(np.mean([r["sim_time_s"] for r in recs])))},
        "hours_per_tour_without_compiling": [round(clean * w / 3600, 2) for w in WALL_PER_SIM], "compiling_and_pictures_per_tour_h": [round(b, 2) for b in beside],
        "hours": {name: {"every_fault_stops_the_tour": hours(c, f, True), "no_tour_stops_early": hours(c, f, False)} for name, c, f in
                  (("S7: 4 clean + 8 fault", 4, 8), ("S8b: 12 clean + 24 fault", 12, 24), ("S7 and S8b", 16, 32), ("24 replaced fault tours", 0, 24), ("all of it", 16, 56))}}, indent=1))


if __name__ == "__main__":
    main()
