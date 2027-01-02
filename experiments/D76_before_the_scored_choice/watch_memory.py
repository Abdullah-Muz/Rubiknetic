"""D76 a): what if the watch began with the samples that the drop check has just looked at? Replay on stored load signals. UNSCORED; no simulation, nothing in the robot changed.

  python -X utf8 -B watch_memory.py --runs DIR --aim DIR2      writes results/watch_memory.json

DIR: raw records of D45 (not in the repository; checksums compared). DIR2: raw records of the ten aiming tours (not in the repository).

today    after an "ok" of the check the watch starts with an empty memory; its first answer comes 0.15 s later (seq_tour.py, watch_arm, "a7d_watch")
memory   the same watch, the same 0.15 s and 0.11 N, but its memory holds the 0.15 s before the "ok"; its first answer comes at once
The replay of "today" has to give the recorded time of every recorded watch, and the recorded mean load of every recorded check; otherwise the program stops.
"""
from __future__ import annotations

import argparse
import glob
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
_s = importlib.util.spec_from_file_location("d75_late_stop", EXP / "D75_early_release_margin/late_stop.py")
L = importlib.util.module_from_spec(_s)
_s.loader.exec_module(L)
WIN, LOAD = L.WIN, L.LOAD


def watch(ts, fz, t_ok, t_end, memory):
    """Time at which the watch stops, None if it does not up to t_end (seq_tour.py's own steps)."""
    t0 = t_ok - WIN if memory else t_ok
    i0 = int(np.searchsorted(ts, t0 - 1e-9))
    for j in range(int(np.searchsorted(ts, t_ok - 1e-9)), len(ts)):
        t = ts[j]
        if t > t_end + 1e-9:
            return None
        if t - t0 >= WIN - 1e-9:
            i = max(i0, int(np.searchsorted(ts, t - WIN + 1e-9)))
            if fz[i:j + 1].mean() < LOAD:
                return float(t)
    return None


def drops(runs: Path) -> list:
    out = []
    files = {k: [glob.glob(f"{runs}/{k}/{n}_*")[0] for n in ("tour", "trace", "signals")] for k in L.D45}
    want = dict(x.split()[::-1] for x in (EXP / "D45_drop_injection/results_stage0/SHA256_RECORDS.txt").read_text().splitlines() if x.strip())
    for k, f in files.items():
        for p in map(Path, f):
            if L.hashlib.sha256(p.read_bytes()).hexdigest() != want[f"runs/{k}/{p.name}"]:
                raise SystemExit(f"{p.name} is not the recorded file")
    files |= {k: [str(EXP / f"D28_g4_planner/seq_dev/{d}/{n}_{k}_{h}_TF5.{'json' if n == 'tour' else 'npz'}") for n in ("tour", "trace", "signals")] for k, (d, h) in L.OLD.items()}
    for k, (a, b, c) in files.items():
        r, tr, (ts, fz) = json.loads(Path(a).read_bytes()), np.load(b)["tr"], L.load(np.load(c))
        looks = [x for x in r["A7d_log"] if x["k"] == r["safe_stop"]["k"]]
        check, old = next(x for x in looks if x.get("mode") != "watch"), next((x for x in looks if x.get("mode") == "watch"), None)
        lc = L.last_touch(tr[:, 0], tr[:, 3:7], r["first_unsupported_t"])
        row = {"trial": k, "grip": "one layer" if r["hold"] == "c1" else "two layers", "stopped by": "watch" if check["result"] == "ok" else "check", "last touch, s after the parting": None if lc is None else round(lc - check["t_sep"], 3)}
        if check["result"] == "ok":
            t = watch(ts, fz, check["t_decision"], ts[-1], False)
            if t is None or abs(t - old["t_decision"]) > 1e-6:
                raise SystemExit(f"{k}: the replay gives {t}, the record {old['t_decision']}")
            new = watch(ts, fz, check["t_decision"], ts[-1], True)
            row |= {"today": {"stop_s": round(t - check["t_sep"], 3), "after the last touch": None if lc is None else round(t - lc, 3)}, "memory": {"stop_s": round(new - check["t_sep"], 3), "after the last touch": None if lc is None else round(new - lc, 3)}}
            w = fz[(ts >= check["t_sep"] - 1e-9) & (ts < check["t_sep"] + WIN - 1e-9)]
            row["latest stop after the last touch, had the cube left for good at any time within the first look"] = {m: worst(ts, fz, check["t_sep"], w, m == "memory") for m in ("today", "memory")}
        out.append(row)
    return out


def worst(ts, fz, t_sep, window, memory):
    """The load as recorded up to x, then nothing: the longest time from x to the stop over all x in the first look (x = 0 to 0.15 s)."""
    sel = (ts >= t_sep - 1e-9) & (ts < t_sep + 1.0)
    t, f, top = ts[sel] - t_sep, fz[sel], 0.0
    for x in np.arange(0, WIN + 1e-9, 0.005):
        g = np.where(t < x - 1e-9, f, 0.0)
        ok = g[:len(window)].mean() >= LOAD
        stop = watch(t, g, t[len(window)], 1.0, memory) if ok else t[len(window)]
        top = max(top, stop - x)
    return round(float(top), 3)


def good(aim: Path) -> dict:
    """Every stored release in which the cube was held: was the watch ever armed, and would it have stopped if somebody had armed it there?"""
    sets = {"D10": "E9_scored_g4/pilot_d10/run/results/D10/s*.json", "PR2": "E9_scored_g4/pilot_r2/run/results/PR2/s*.json", "PR3": "E9_scored_g4/pilot_r3/run/results/PR3/s*.json", "PR4": "E9_scored_g4/pilot_r4/run/results/PR4/s*.json",
            "development": "D28_g4_planner/seq_dev/**/tour_*.json", "aiming tours": None}
    res = {}
    for name, p in sets.items():
        c = Counter()
        for a in sorted(glob.glob(str(EXP / p), recursive=True) if p else glob.glob(f"{aim}/d*/SEALED_tour.json")):
            r = json.loads(Path(a).read_bytes())
            f = a[:-5] + ".signals.npz" if Path(a[:-5] + ".signals.npz").is_file() else str(Path(a).with_name(Path(a).stem.replace("tour_", "signals_") + ".npz"))
            log = r.get("A7d_log") or []
            if not log or not Path(f).is_file() or (isinstance(r.get("fault"), dict) and r["fault"]["id"] == "TF5"):
                c["tours without a usable log or signal"] += 1
                continue
            sig = np.load(f)
            ts, fz = L.load(sig)
            for x in log:
                if x.get("mode") == "watch":
                    c["watch armed"] += 1
                    continue
                if x["result"] != "ok" or not isinstance(x.get("t_sep"), float):
                    c["stopped by the check itself (false alarms of D10)" if x["result"] == "drop" else "without a parting"] += 1
                    continue
                t1 = x["t_decision"]
                again = len(x.get("windows") or []) > 1               # a further look begins behind the sample that closed the one before
                w = fz[(ts > x["windows"][-1]["t0"] + 1e-9 if again else ts >= x["t_sep"] - 1e-9) & (ts < t1 - 1e-9)]
                if abs(w.mean() - x["mean_N"]) > 1e-6:
                    raise SystemExit(f"{a} handoff {x['k']}: the replay has a mean load of {w.mean()}, the record {x['mean_N']}")
                c["of them looked at more than once"] += again
                end = float(sig[next(n for n in sig.files if n.endswith("|t") and n.startswith("H4") and sig[n][0] - 1e-9 <= t1 <= sig[n][-1] + 1e-9)][-1])
                c["good releases replayed"] += 1
                c["would stop if armed, today's watch"] += watch(ts, fz, t1, end, False) is not None
                c["would stop if armed, with memory"] += watch(ts, fz, t1, end, True) is not None
        res[name] = dict(c)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--aim", type=Path, required=True)
    a = ap.parse_args()
    res = {"drops": drops(a.runs), "good releases": good(a.aim)}
    tot = Counter()
    for v in res["good releases"].values():
        tot.update(v)
    res["good releases"]["all"] = dict(tot)
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results/watch_memory.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n")
    for r in res["drops"]:
        print(r)
    for k, v in res["good releases"].items():
        print(k, v)
    return 0


if __name__ == "__main__":
    sys.exit(main())
