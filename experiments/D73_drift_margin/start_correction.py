"""D73, correction of 2027-01-01: how far off may the cube lie after the pick-up in the scored run? Records only, no simulation.   python -X utf8 -B start_correction.py      writes results/start_correction.json

The 181 starts of extract.py mix two start ranges. 23 of them are development starts of D26 whose cube was set up to 2 mm off per axis on purpose ("extended"); the scored run, every practice round and the
aiming tours draw up to 1 mm per axis (E8_scored_g2/trials.py, start_draw). Only the second kind says something about the scored run.
The ten aiming tours are not in the repository and are left out here (their largest start: see margins.json). No scored seed is used.
"""
import glob
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
LIMIT = 3.0


def draw(seed: int) -> np.ndarray:
    """The registered start of a seed: cube offset in mm, uniform in +-1 per axis (the first three numbers of start_draw)."""
    return np.random.default_rng(seed).uniform(-1.0, 1.0, 3)


def starts(known: dict) -> dict:
    out = {}
    for p in ("E9_scored_g4/pilot_*/run/results/*/s*.json", "D28_g4_planner/seq_dev/**/tour_*.json", "D26_handoff_pilot/**/*.json"):
        for f in sorted(glob.glob(str(EXP / p), recursive=True)):
            r = json.loads(Path(f).read_bytes())
            if not isinstance(r, dict) or not isinstance(r.get("t0"), dict) or "t0_offset_world_mm" not in r["t0"]:
                continue
            k = str(r.get("seed"))
            if k in known and k not in out and abs(r["t0"]["start"]["core_offset_from_nominal_mm"] - known[k][0]) < 0.01:
                out[k] = {"mm": r["t0"]["t0_offset_world_mm"], "extended": r.get("start_mode") == "extended", "tour": "ops" in r}
    return out


def reckon(keys: list, st: dict, n: int = 400_000) -> dict:
    """Offset = constant + slope times the draw, axis by axis, plus the scatter seen; then made-up draws, and the worst corner with the worst scatter."""
    d, v = np.array([draw(int(k)) for k in keys]), np.array([st[k]["mm"] for k in keys])
    A = np.c_[np.ones(len(d)), d]
    c = np.linalg.lstsq(A, v, rcond=None)[0].T
    e = v - A @ c.T
    rng = np.random.default_rng(1)
    x = np.linalg.norm(c[:, 0] + rng.uniform(-1, 1, (n, 3)) @ c[:, 1:].T + e[rng.integers(0, len(e), n)], axis=1)
    corner = np.abs(c[:, 0]) + np.abs(c[:, 1:]).sum(1) + np.abs(e).max(0)
    return {"starts": len(keys), "largest, mm": round(float(np.linalg.norm(v, axis=1).max()), 3), "constant, mm": c[:, 0].round(2).tolist(), "slope along x and z": [round(float(c[0, 1]), 2), round(float(c[2, 3]), 2)],
            "scatter (sd), mm": e.std(0).round(3).tolist(), "made-up draws": n, "of them above 3.0 mm": int((x > LIMIT).sum()), "largest of them, mm": round(float(x.max()), 2),
            "worst corner of the draw with the worst scatter of every axis, mm": round(float(np.linalg.norm(corner)), 2)}


def main():
    known = json.loads((HERE / "results/turns.json").read_text(encoding="utf-8"))["starts, seed: [mm off, void]"]
    st = starts(known)
    ext, reg = [k for k in st if st[k]["extended"]], [k for k in st if not st[k]["extended"]]
    size = {k: float(np.linalg.norm(st[k]["mm"])) for k in st}
    res = {"starts of D73": len(known), "found here": len(st), "extended starts (up to 2 mm per axis)": {"starts": len(ext), "largest, mm": round(max(size[k] for k in ext), 3)},
           "registered range (up to 1 mm per axis)": reckon(reg, st), "of these, whole tours": reckon([k for k in reg if st[k]["tour"]], st), "the three largest": {k: [round(size[k], 2), "extended" if st[k]["extended"] else "registered range"] for k in sorted(size, key=size.get)[::-1][:3]}}
    (HERE / "results/start_correction.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
