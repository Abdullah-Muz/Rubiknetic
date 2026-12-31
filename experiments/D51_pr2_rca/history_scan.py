"""D51 (UNSCORED; records only, no simulation): history of B's closure aperture at B receives and of per-turn core
rotation / non-target drift, by hold, over every committed development record that names its hold.

Walks the json records under experiments/D26_handoff_pilot and experiments/D28_g4_planner of THIS worktree (committed
development data; read only) plus the D10 pilot records, and collects
  - every dict with `aperture_end_mm` and band [54.68, 56.18] (B's A2 band since dev1): one B closure (online A2
    decision, or the offline `A2_H2` statistic of handoff.py records); duplicates (same seed, hold and value to 1e-9,
    e.g. prefix reruns of a deterministic simulation) are dropped;
  - every dict with both `core_rot_deg` and `nontarget_drift_deg` (one G2-style turn), deduplicated the same way.
PR2 records are NOT walked here (extract_tables.py reads the six finished ones explicitly).

Usage (WSL): python -B history_scan.py      -> tables/history_b_closure.csv, tables/history_turns.csv
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
WT = HERE.parents[1]
ROOTS = [WT / "experiments/D26_handoff_pilot", WT / "experiments/D28_g4_planner",
         Path("/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_d10/run/results/D10")]
BAND_B = [54.68, 56.18]


def walk(o, path, out_ap, out_turn):
    if isinstance(o, dict):
        if "aperture_end_mm" in o and isinstance(o.get("band"), list) and \
                [round(x, 2) for x in o["band"]] == BAND_B and isinstance(o["aperture_end_mm"], (int, float)):
            out_ap.append((path, o))
        if "core_rot_deg" in o and "nontarget_drift_deg" in o:
            out_turn.append((path, o))
        for k, v in o.items():
            walk(v, path + "/" + str(k), out_ap, out_turn)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            walk(v, path + f"[{i}]", out_ap, out_turn)


def main():
    files = []
    for r in ROOTS:
        files += sorted(p for p in r.rglob("*.json") if "pilot_r2" not in p.parts)
    ap_rows, turn_rows, seen_ap, seen_t = [], [], set(), set()
    for f in files:
        try:
            with open(f, "r", encoding="utf-8") as fh:
                rec = json.load(fh)
        except Exception:
            continue
        if not isinstance(rec, dict) or rec.get("hold") not in ("c1", "straddle"):
            continue
        aps, turns = [], []
        walk(rec, "", aps, turns)
        src = str(f.relative_to(WT)) if WT in f.parents else str(f)
        for path, o in aps:
            if "/online_decisions" not in path and "A2_H2" not in path:
                continue                      # one value per closure: online decision or the offline A2_H2 stat
            if o.get("rule") == "I1":
                continue                      # I1 repeats A2's aperture
            key = (rec.get("seed"), rec["hold"], round(o["aperture_end_mm"], 9))
            if key in seen_ap:
                continue
            seen_ap.add(key)
            ap_rows.append({"src": src, "seed": rec.get("seed"), "hold": rec["hold"], "fault": rec.get("fault"), "path": path,
                            "aperture_end_mm": o["aperture_end_mm"], "margin_hi_mm": BAND_B[1] - o["aperture_end_mm"]})
        for path, o in turns:
            key = (rec.get("seed"), rec["hold"], round(o["core_rot_deg"], 9), round(o["nontarget_drift_deg"], 9))
            if key in seen_t:
                continue
            seen_t.add(key)
            turn_rows.append({"src": src, "seed": rec.get("seed"), "hold": rec["hold"], "fault": rec.get("fault"), "path": path,
                              "move": o.get("move"), "core_rot_deg": o["core_rot_deg"],
                              "drift_deg": o["nontarget_drift_deg"], "ok_all": o.get("ok_all")})
    (HERE / "tables").mkdir(exist_ok=True)
    for name, rows in (("history_b_closure", ap_rows), ("history_turns", turn_rows)):
        with open(HERE / "tables" / f"{name}.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
    print(f"{len(files)} files; {len(ap_rows)} B closures, {len(turn_rows)} turns")


if __name__ == "__main__":
    main()
