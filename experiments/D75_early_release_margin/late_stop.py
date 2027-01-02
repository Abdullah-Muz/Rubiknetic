"""D75: how long after the last touch of a fingertip does the robot stop when arm A lets go too early (TF5)? UNSCORED; stored records only, no simulation, nothing fitted.

  python -X utf8 -B late_stop.py --runs DIR      writes results/late_stop.json

DIR: the raw records of D45 stage 0 (experiments/D45_drop_injection/runs of the checkout in which they were flown; not in the repository). Each file is compared with its SHA-256 in
results_stage0/SHA256_RECORDS.txt. The other records are committed. No scored plan is read.

Words
  check      the drop check: first look from the moment arm A's fingers are seen to part, 0.15 s long (mean vertical load on arm B at least 0.11 N: "ok")
  watch      after an "ok" of the check: stops as soon as the mean of the last 0.15 s is below 0.11 N; it begins with nothing and needs a full 0.15 s of its own first
  left_s     last touch of any fingertip, counted from the parting (judges' rule: the first time from which all four stay below 0.05 N for 0.1 s)
  after_s    stop minus last touch; limit 0.2 s
  late_if    had the cube left for good at a time in this span, the load so far would still have made the check say "ok", and the stop (0.30 s) would have come more than 0.2 s later
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
WIN, LOAD, LIMIT, TOUCH, GONE = 0.15, 0.11, 0.2, 0.05, 0.1
D45 = ("A03", "A04", "A05", "A06", "A07", "A08", "A09", "A10", "A11", "A12")
OLD = {"28134": ("p184/faults", "c1"), "28143": ("p184/faults", "c1"), "28144": ("p184/faults", "straddle")}
F5 = {"29887": "dev_runs3/{}_29887_F5", "29873": "pilot_runs/{}_29873_F5_F5", "29874": "pilot_runs/{}_29874_F5_F5"}
FROM_ABOVE = {*D45, "28143", "28144"}             # arm A holds the cube from above (edge E_z); in the others its pads stand upright


def last_touch(t, tips, t0):
    """First time from t0 on from which every fingertip stays below 0.05 N for 0.1 s (criteria.tf5_last_contact_t)."""
    start = None
    for x, f in zip(t, tips):
        if x < t0 - 1e-9:
            continue
        if f.max() >= TOUCH:
            start = None
        else:
            start = x if start is None else start
            if x - start >= GONE - 1e-9:
                return float(start)
    return None


def pauses(t, tips, t0, t1):
    """Spans without any fingertip contact between t0 and t1 that ended with a new touch: [(length, begin)]."""
    out, start = [], None
    for x, f in zip(t, tips):
        if x < t0 - 1e-9 or x > t1 + 1e-9:
            continue
        if f.max() < TOUCH:
            start = x if start is None else start
        elif start is not None:
            out.append((float(x - start), float(start)))
            start = None
    return out


def load(sig):
    """(times, vertical load on arm B without its tare) of the whole recording."""
    t = np.concatenate([sig[n] for n in sig.files if n.endswith("|t")])
    f = np.concatenate([sig[n[:-2] + "|f"][:, 2] for n in sig.files if n.endswith("|t")]) - sig["tare"][2]
    o = np.argsort(t, kind="stable")
    return t[o], f[o]


def stop_if_left_at(x, window):
    """Time of the stop after the parting, had the cube left for good x seconds after it: the load up to x counts, nothing after it. Without noise and without a second look."""
    n = len(window)
    return WIN if window[:int(round(x / WIN * n))].sum() / n < LOAD else 2 * WIN


def late_if(window):
    step = WIN / len(window)
    xs = [i * step for i in range(len(window) + 1) if stop_if_left_at(i * step, window) - i * step > LIMIT + 1e-9]
    return [round(xs[0], 3), round(xs[-1], 3)] if xs else None


def one(name, rec, tr, sig, t_dec_old=None):
    t, tips = tr[:, 0], tr[:, 3:7]
    if "A7d_log" in rec:
        k = rec["safe_stop"]["k"]
        looks = [x for x in rec["A7d_log"] if x["k"] == k]
        check = next(x for x in looks if x.get("mode") != "watch")
        watch = next((x for x in looks if x.get("mode") == "watch"), None)
        t_sep, lost = check["t_sep"], rec["first_unsupported_t"]
        by = "check" if check["result"] == "drop" else "watch"
        stop = (check if by == "check" else watch)["t_decision"]
    else:                                         # single handoffs of D26, flown before the check could stop: times of D43's offline reading
        stop, lost, by, t_sep = t_dec_old["first"]["t_dec"], t_dec_old["first"]["t_dec"] - t_dec_old["lat_vs_first_unsupported"], "check", t_dec_old["first"]["t_dec"] - WIN
    lc = last_touch(t, tips, lost)
    ts, fz = load(sig)
    w = fz[(ts >= t_sep - 1e-9) & (ts < t_sep + WIN - 1e-9)]
    p = pauses(t, tips, lost, stop)
    r = {"trial": name, "grip": {"c1": "one layer", "straddle": "two layers"}.get(rec.get("hold"), "not recorded"), "held from above": name in FROM_ABOVE, "stopped by": by, "stop_s": round(stop - t_sep, 3), "left_s": None if lc is None else round(lc - t_sep, 3),
         "after_s": None if lc is None else round(stop - lc, 3), "first look, N": round(float(w.mean()), 3), "late_if": late_if(w) if by == "watch" else None,
         "longest pause without touch before the stop, s": round(max([x for x, _ in p], default=0.0), 3)}
    if "A7d_log" in rec and check.get("windows"):
        r["arm B's opening at the first look, mm"] = round(check["windows"][0]["apB_mm"], 1)      # the more patient check waits only between 54.68 and 56.18 mm
    if lc is not None and lc - t_sep < 2 * WIN:       # when would the last touch have been without the final one?
        last = [(a, b) for a, b in p if b < lc]
        if last:
            a, b = last[-1]
            r["without the final touch"] = {"left_s": round(b - t_sep, 3), "after_s": round(stop - b, 3), "the touch lasted, s": round(lc - (a + b), 3), "pause before it, s": round(a, 3)}
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, required=True)
    a = ap.parse_args()
    want = dict(x.split()[::-1] for x in (EXP / "D45_drop_injection/results_stage0/SHA256_RECORDS.txt").read_text().splitlines() if x.strip())
    rows = []
    for k in D45:
        f = {n: Path(glob.glob(f"{a.runs}/{k}/{n}_*")[0]) for n in ("tour", "trace", "signals")}
        for p in f.values():
            if hashlib.sha256(p.read_bytes()).hexdigest() != want[f"runs/{k}/{p.name}"]:
                raise SystemExit(f"{p.name} is not the recorded file")
        rows.append(one(k, json.loads(f["tour"].read_bytes()), np.load(f["trace"])["tr"], np.load(f["signals"])))
    for k, (d, h) in OLD.items():
        b = EXP / "D28_g4_planner/seq_dev" / d
        rows.append(one(k, json.loads((b / f"tour_{k}_{h}_TF5.json").read_bytes()), np.load(b / f"trace_{k}_{h}_TF5.npz")["tr"], np.load(b / f"signals_{k}_{h}_TF5.npz")))
    d43 = next(v for n, v in json.loads((EXP / "D43_a7d_options/results.json").read_bytes())["candidates"].items() if "C2c" in n)["rows"]["drops"]
    for k, p in F5.items():
        b = EXP / "D26_handoff_pilot"
        rows.append(one(k, json.loads((b / (p.format("handoff") + ".json")).read_bytes()), np.load(b / (p.format("trace") + ".npz"))["tr"], np.load(b / (p.format("signals") + ".npz")), next(x for x in d43 if k in x["rec"])))
    c1 = [r for r in rows if r["grip"] == "one layer" and r["held from above"]]
    n, late = len(c1), sum((r["after_s"] or 0) > LIMIT for r in c1)
    up = 1 - 0.05 ** (1 / n)                      # exact, one-sided 95 %, none seen
    quick = sum(r["left_s"] is not None and r["left_s"] < WIN for r in c1)
    q = quick / n
    chance = {"one-layer early releases, held from above": n, "stopped too late": late, "slid off within the first look": quick, "a rate of up to this still fits (one-sided 95 %)": round(up, 3), "at least one of two tours, at that rate": round(1 - (1 - up) ** 2, 3),
              "at least one of two tours, if quick slides come as often as seen and every one of them were late": round(1 - (1 - q) ** 2, 3)}
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results/late_stop.json").write_text(json.dumps({"rows": rows, "chance": chance}, indent=1) + "\n", encoding="utf-8", newline="\n")
    for r in rows:
        print(r)
    print(chance)


if __name__ == "__main__":
    main()
