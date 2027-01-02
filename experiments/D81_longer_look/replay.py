"""D81: the drop check of the release, replayed on recorded releases with a longer last look.

Reads records only; no simulation, no MuJoCo. UNSCORED.

    python -B experiments/D81_longer_look/replay.py --records C:/dev/Rubiknetic     (the folder that holds the records)

The rule (``decide``) is seq_tour's (P-198, P-277) sample by sample; ``finger_horizon`` is the one new number: how long a
release may be looked at while arm B's fingers stand at a cube's width. With finger_horizon = HORIZON_S it is today's rule.
"""
from __future__ import annotations

import argparse
import glob
import json
import os

import numpy as np

WIN_S, MIN_N, SLOPE_N_S, HORIZON_S = 0.15, 0.11, 2.5, 0.6             # seq_tour.py: A7D_*
BAND = (54.68, 56.18)                                                  # signals.py dev3, B's aperture with a cube in it
NEW_HORIZON_S = 1.2                                                    # eight looks; the shortest recorded release goes on for 1.32 s
CLEAN = {"D10": "pilot_d10/run/results/D10", "PR2": "pilot_r2/run/results/PR2", "PR3": "pilot_r3/run/results/PR3",
         "PR4": "pilot_r4/run/results/PR4", "D3": "fault_smoke_d3/run/results/D3F"}


def decide(t, fz, apB, t_sep, finger_horizon=HORIZON_S) -> dict:
    """fz: tared vertical force at B's wrist. Returns decision, its time after the separation, and the windows."""
    t0, wt, wf, wins = t_sep, [], [], []
    for x, f, b in zip(t, fz, apB):
        if x < t_sep - 1e-12:
            continue
        if x < t0 + WIN_S - 1e-9:
            wt.append(x)
            wf.append(f)
            continue
        m = float(np.mean(wf))
        s = float(np.polyfit(np.asarray(wt) - wt[0], wf, 1)[0]) if len(wt) >= 2 and wt[-1] > wt[0] else 0.0
        held = BAND[0] <= b <= BAND[1]
        d = "ok" if m >= MIN_N else "recheck" if (m < -MIN_N or s > SLOPE_N_S or held) else "drop"
        last = finger_horizon if held else HORIZON_S
        if d == "recheck" and x >= t_sep + last - 1e-9:
            d = "drop"
        wins.append(round(m, 3))
        if d != "recheck":
            return {"decision": d, "after_s": round(float(x - t_sep), 3), "means_N": wins}
        t0, wt, wf = x, [], []
    return {"decision": "drop" if wins else None, "after_s": None, "means_N": wins}


def releases(root):
    for lab, d in CLEAN.items():
        for p in sorted(glob.glob(os.path.join(root, "experiments/E9_scored_g4", d, "s*.json"))):
            if not os.path.exists(p[:-5] + ".signals.npz"):
                continue
            with open(p, encoding="utf-8") as fh:
                rec = json.load(fh)
            z = np.load(p[:-5] + ".signals.npz")
            for a in rec.get("A7d_log", []):
                h = f"H4_{a['k']}"
                if a.get("t_sep") is None or h + "|t" not in z.files:
                    continue
                early = lab == "D3" and a["k"] == 5 and p.endswith("s28143.json")      # TF5: arm A lets go on purpose, B open
                yield lab, os.path.basename(p)[:-5], a, z, h, early


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--records", required=True)
    root = ap.parse_args().records
    rows, off = [], []
    for lab, tour, a, z, h, early in releases(root):
        t, f, b = z[h + "|t"], z[h + "|f"][:, 2], z[h + "|apB"]
        i = t >= a["t_sep"] - 1e-9
        zero = float(z["tare"][2])
        if a.get("windows"):                                            # the recorded number must come out again
            off.append(abs(decide(t, f - zero, b, a["t_sep"])["means_N"][0] - a["windows"][0]["mean_N"]))
        old, new = (decide(t, f - zero, b, a["t_sep"], x) for x in (HORIZON_S, NEW_HORIZON_S))
        rows.append({"set": lab, "tour": tour, "k": a["k"], "early": early, "recorded": a["result"], "old": old, "new": new,
                     "goes_on_s": float(t[-1] - a["t_sep"]), "apB": (float(b[i].min()), float(b[i].max())),
                     "last_look_N": float((f[i] - zero)[(t[i] >= a["t_sep"] + 1.05) & (t[i] < a["t_sep"] + 1.2)].mean())})
    print("largest difference to a recorded first look: %.4f N (%d compared)" % (max(off), len(off)))
    for lab in CLEAN:
        x = [r for r in rows if r["set"] == lab]
        print(f"{lab}: {len(x)} releases; recorded stops {sum(r['recorded'] == 'drop' for r in x)}, today's rule {sum(r['old']['decision'] == 'drop' for r in x)}, longer look {sum(r['new']['decision'] == 'drop' for r in x)}")
    held = [r for r in rows if not r["early"]]
    print("held cubes: shortest time the release goes on %.3f s; B's fingers %.2f to %.2f mm (band %.2f to %.2f)" % (min(r["goes_on_s"] for r in held), min(r["apB"][0] for r in held), max(r["apB"][1] for r in held), *BAND))
    print("held cubes, mean 1.05 to 1.20 s after the separation: smallest %.3f N (needs %.2f)" % (min(r["last_look_N"] for r in held), MIN_N))
    print("decisions that differ from today's rule, or need more than one look:")
    for r in rows:
        if r["old"] != r["new"] or len(r["new"]["means_N"]) > 1 or r["old"]["decision"] != r["recorded"]:
            print("  ", r["set"], r["tour"], "k", r["k"], "recorded", r["recorded"], "| old", r["old"]["decision"], r["old"]["after_s"], "| new", r["new"]["decision"], r["new"]["after_s"], r["new"]["means_N"])
    print("the planned early release (B open):", [(r["tour"], r["old"], r["new"]) for r in rows if r["early"]])


if __name__ == "__main__":
    main()
