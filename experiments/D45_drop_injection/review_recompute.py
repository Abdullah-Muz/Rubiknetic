"""Reviewer's own small calculation (REVIEW_STAGE0_READINGS_2026-12-24.md). Shares no code with score_options.py, inject.py or one_more_look.py. Read-only, no MuJoCo.

  python -B review_recompute.py EXPERIMENTS_FOLDER     the experiments folder that holds the recorded runs
"""
from __future__ import annotations

import glob
import json
import re
import sys
from pathlib import Path

import numpy as np

DROPS = {"29887": "D26_handoff_pilot/dev_runs3/{}_29887_F5", "29873": "D26_handoff_pilot/pilot_runs/{}_29873_F5_F5", "29874": "D26_handoff_pilot/pilot_runs/{}_29874_F5_F5",
         "28134": "D28_g4_planner/seq_dev/p184/faults/{}_28134_c1_TF5", "28143": "D28_g4_planner/seq_dev/p184/faults/{}_28143_c1_TF5",
         "28144": "D28_g4_planner/seq_dev/p184/faults/{}_28144_straddle_TF5"}


def look(t, load, ap, sep, once_more=False):
    """(answer, time, number of windows). A window is 0.15 s; the sample that closes it belongs to no window, so the first holds 30 samples, the later ones 29."""
    first = int(np.argmax(ap > sep))
    if not ap[first] > sep:
        return None, None, 0
    begin, size, n, spare, end = first, 30, 0, once_more, None
    while begin + size < len(t):
        x, y, end, n = t[begin:begin + size], load[begin:begin + size], begin + size, n + 1
        slope = ((x - x.mean()) * (y - y.mean())).sum() / ((x - x.mean()) ** 2).sum()
        if y.mean() >= 0.11:
            return "ok", t[end], n
        again = y.mean() < -0.11 or slope > 2.5
        if t[end] >= t[first] + 0.6 - 1e-9 or not (again or spare):
            return "drop", t[end], n
        spare = spare and again
        begin, size = end + 1, 29
    return ("drop", t[end], n) if n else (None, None, 0)


def release(S, p):
    ap_limit = 58.5 if p + "|padA_z" in S.files and S[p + "|padA_z"][0] > 0.7 else 57.0
    return S[p + "|t"], S[p + "|f"][:, 2] - S["tare"][2], S[p + "|apA"], ap_limit


def gone(T, start):
    """First sample from ``start`` on that opens 0.1 s without any fingertip at 0.05 N or more."""
    free = T[:, 3:7].max(axis=1) < 0.05
    for i in np.flatnonzero((T[:, 0] >= start) & free):
        j = np.searchsorted(T[:, 0], T[i, 0] + 0.1 - 1e-9)
        if j < len(T) and free[i:j + 1].all():
            return float(T[i, 0])
    return None


def fallen(T, start, end=np.inf):
    """The added height rule, written again: 0.1 s without a supporting gripper, more than 5 mm below the height at the start."""
    q = T[(T[:, 0] >= start - 1e-9) & (T[:, 0] < end)]
    low = ~((q[:, 3] > 0.5) & (q[:, 4] > 0.5)) & ~((q[:, 5] > 0.5) & (q[:, 6] > 0.5)) & (q[0, 13] - q[:, 13] > 5.0)
    since = None
    for t, x in zip(q[:, 0], low):
        since = (t if since is None else since) if x else None
        if since is not None and t - since >= 0.1 - 1e-9:
            return True
    return False


def main(root: Path) -> None:
    out = {"drops": {}, "clean": {}}
    for name, stem in DROPS.items():
        rec = next(p for p in (root / (stem.format(x) + ".json") for x in ("handoff", "tour")) if p.exists())
        r = json.loads(rec.read_text())
        S, T = np.load(root / (stem.format("signals") + ".npz")), np.load(root / (stem.format("trace") + ".npz"))["tr"]
        p = [x for x in r["phases"] if re.fullmatch(r"H4(_\d+)?", x)][-1]
        a, last = release(S, p), gone(T, float(r["first_unsupported_t"]))
        (d, t, n), (d2, t2, _) = look(*a), look(*a, once_more=True)
        out["drops"][name] = {"present": d, "after_last_contact_s": round(float(t - last), 4), "one_more_look": d2, "one_more_after_s": round(float(t2 - last), 4),
                              "height_rule": fallen(T, float(a[0][0]))}
    for tag, pat in {"D10": "E9_scored_g4/pilot_d10/run/results/D10/s*.json", "PR2": "E9_scored_g4/pilot_r2/run/results/PR2/s*.json", "PR3": "E9_scored_g4/pilot_r3/run/results/PR3/s*.json"}.items():
        for f in sorted(glob.glob(str(root / pat))):
            r = json.loads(Path(f).read_text())
            q = out["clean"].setdefault(f"{tag} {r['hold']}", {"tours": 0, "releases": 0, "ok": 0, "same_with_one_more_look": 0, "same_as_recorded": 0, "height_rule_says_drop": 0})
            S, T = np.load(f[:-5] + ".signals.npz"), np.load(f[:-5] + ".trace.npz")
            T, q["tours"] = T["tr"], q["tours"] + 1
            log = {f"H4_{x['k']}": x for x in r["A7d_log"] if x.get("mode") != "watch"}
            for p in [x for x in r["phases"] if re.fullmatch(r"H4_\d+", x)]:
                a = release(S, p)
                d, t, n = look(*a)
                q["releases"] += 1
                q["ok"] += d == "ok"
                q["same_with_one_more_look"] += look(*a, once_more=True) == (d, t, n)
                q["same_as_recorded"] += p in log and log[p]["result"] == d and abs(log[p].get("t_decision", t) - t) < 1e-9
                q["height_rule_says_drop"] += fallen(T, float(a[0][0]), float(a[0][-1]) + 5.0)
    print(json.dumps(out, indent=1, default=lambda x: x.item()))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
