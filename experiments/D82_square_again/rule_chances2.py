"""D82: how often the rules of READING_RULES.md would give which word, reckoned before anything is flown. Uses read2.py's own functions.

Level of each turn: the recorded drift and twist of round 4 (--records: the run folder's PR4). Each copy = level (times the case's factor) plus chance.
    python -B rule_chances2.py --records ../E9_scored_g4/pilot_r4/run/results/PR4
"""
import argparse
import json
from pathlib import Path

import numpy as np

import read2 as R

CASES = {"nothing changes": lambda s, h: (1, 0), "every drift 40 % smaller": lambda s, h: (0.6, 0), "+y: drift to 0.12, -y unchanged": lambda s, h: (0.12, 0) if s == "+y" else (1, 0),
         "+y: drift half, -y unchanged": lambda s, h: (0.5, 0) if s == "+y" else (1, 0), "drift 40 % smaller, twist +0.3": lambda s, h: (0.6, 0.3)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--records", required=True, type=Path)
    ap.add_argument("--draws", type=int, default=1000)
    a = ap.parse_args()
    rec = {t: json.loads((a.records / f"{t.split()[0]}.json").read_bytes())["turn_logs"][t.split()[1]]["move"] for t in R.TURNS}
    level = {t: {"drift": m["nontarget_drift_deg"], "twist": m["core_rot_deg"]} for t, m in rec.items()}
    rng, out = np.random.default_rng(20270102), {}
    still = {"crooked": {"when the move begins": [0, 0, 0]}, "cube_place_mm": [0, 0, 0], "counts": True, "fails": []}
    for sd in ((0.05, 0.15), (0.08, 0.20), (0.12, 0.30)):
        for name, f in CASES.items():
            n = {}
            for _ in range(a.draws):
                def copies(changed):
                    v = {}
                    for t, c in R.TURNS.items():
                        k, more = f(c["side"], c["half"]) if changed else (1, 0)
                        d = k if changed and k == 0.12 else level[t]["drift"] * k
                        v[t] = [{**still, "drift": abs(d + rng.normal(0, sd[0])), "twist": abs(level[t]["twist"] + more + rng.normal(0, sd[1]))} for _ in range(R.N)]
                    return v
                w = R.word({t: {"counts": True} for t in R.TURNS}, copies(False), copies(True))["word"]
                n[w] = n.get(w, 0) + 1
            out[f"chance of one copy {sd[0]} / {sd[1]}: {name}"] = {k: round(100 * v / a.draws, 1) for k, v in sorted(n.items())}
    for k, v in out.items():
        print(k, v)


if __name__ == "__main__":
    main()
