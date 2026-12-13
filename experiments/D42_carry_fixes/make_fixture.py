"""D42: test fixture for tests/test_d42_carry_fixes.py (recorded monitor samples, robot signals only; numpy only).
From the D10 pre-freeze pilot records (main working tree, read-only; records committed at e522e44):
- s28149 C2_carry#3 (the lost carry), its first 200 samples (1 s: the rule fires at sample 30);
- the held D10 carries that set each clean extreme of p4_offline.json (A's aperture min and max, B's F/T change max,
  B's tracking error max), every sample.
Written to fixtures/carry_signals.npz: per carry "<name>|t", "|apA", "|f", "|track_mm" (float64, as recorded).
"""
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
D10 = Path("/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_d10/run/results/D10")


def main():
    rows = [x for x in json.loads((HERE / "p4_offline.json").read_text(encoding="utf-8"))["carries"]
            if x["group"] == "D10" and x["held"]]
    pick = {"apA_min": min(rows, key=lambda x: x["apA_min"]), "apA_max": max(rows, key=lambda x: x["apA_max"]),
            "dF_max": max(rows, key=lambda x: x["dF_max_N"]), "track_max": max(rows, key=lambda x: x["track_max_mm"])}
    want = {"lost_s28149_c3": ("s28149", "C2_carry#3", 200)}
    for k, x in pick.items():
        want.setdefault(f"held_{x['record'][:-5]}_{x['carry_phase']}", (x["record"][:-5], x["carry_phase"], None))
    out, meta = {}, {}
    for name, (rec, ph, n) in want.items():
        s = np.load(D10 / f"{rec}.signals.npz")
        for key in ("t", "apA", "f", "track_mm"):
            a = s[f"{ph}|{key}"]
            out[f"{name}|{key}"] = a[:n] if n else a
        meta[name] = {"record": rec, "phase": ph, "samples": int(len(out[f"{name}|t"]))}
    out["meta"] = np.array(json.dumps({"carries": meta, "picked_for": {k: v["record"] + " " + v["carry_phase"]
                                                                      for k, v in pick.items()}}))
    (HERE / "fixtures").mkdir(exist_ok=True)
    np.savez_compressed(HERE / "fixtures" / "carry_signals.npz", **out)
    print(json.dumps(meta, indent=1))


if __name__ == "__main__":
    main()
