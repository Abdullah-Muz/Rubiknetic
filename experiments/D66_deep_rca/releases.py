"""D66: why arm B feels too little weight at a release, and what else moved the cube in arm A's hand (UNSCORED; records only; no MuJoCo). Writes results/releases.json."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

import tables as T
from margins import tours

HERE, LOW, WEIGHT, LOOK = Path(__file__).resolve().parent, 0.216, 0.884, 30           # N, N, samples of 5 ms in one look


def releases(rec: dict, tr: np.ndarray, s, name: str) -> list:
    at = lambda t: np.clip(np.searchsorted(tr[:, 0], np.asarray(t) - 1e-6), 0, len(tr) - 1)  # noqa: E731
    zero, names, pe, out = tr[at(s["H0|t"][-60:]), 16].mean(), list(rec["phases"]), rec["phase_end_core_pose"], []
    for ph in (p for p in names if p.startswith("H4_") and "#" not in p):
        t, i = s[f"{ph}|t"], names.index(ph)
        apart = np.flatnonzero(s[f"{ph}|apA"] > (58.5 if s[f"{ph}|padA_z"][0] > 0.7 else 57.0))
        if not len(apart):
            continue
        j, before = int(apart[0]), [p.split("_")[0] for p in names[:i] if not p.startswith(("Z_", "P1", "H", "SQ"))]
        load, tips = tr[at(t), 16][j:] - zero, tr[at(t)][j:, 3:5]
        touch = np.flatnonzero(tips.max(1) > 0)
        c = T.crooked(pe[names[i - 1]]["A"]["R"])
        out.append({"tour": name, "k": int(ph[3:]), "after": {"C2": "carry", "C3": "carry", "TR": "turn", "R6": "handoff"}.get(before[-1] if before else "", "start"), "level": bool(s[f"{ph}|padA_z"][0] <= 0.7), "load": float(load[:LOOK].mean()), "looks": [round(float(load[LOOK * w + (w > 0):LOOK * (w + 1)].mean()), 2) for w in range(4)],
                    "press": float(tips[0].sum()), "touch_s": float(t[j + touch[-1]] - t[j]) if len(touch) else 0.0, "below_0.11_s": float(t[j + np.flatnonzero(load < 0.11)[-1]] - t[j]) if (load < 0.11).any() else 0.0, "crooked": c.tolist(), "width": float(s[f"{ph}|apA"][0])})
    return out


def main() -> None:
    R, moved = [], []
    for s, name, rec, path in tours():
        if rec["hold"] != "c1":
            continue
        with np.load(f"{path}.trace.npz") as z:
            tr = z["tr"]
        with np.load(f"{path}.signals.npz") as z:
            R += [{"set": s, **r} for r in releases(rec, tr, z, name)]
        names, pe = list(rec["phases"]), rec["phase_end_core_pose"]
        gone = names.index("C2_carry#3") if name == "s28149" else len(names)
        for a, b in zip(names[:gone], names[1:gone]):
            if b.split("_")[0] in ("TP", "TA", "P1", "H1", "R6", "C1") and a in pe and b in pe:
                moved.append((round(float(np.linalg.norm(T.vec(np.array(pe[b]["A"]["R"]) @ np.array(pe[a]["A"]["R"]).T))), 2), round(float(np.linalg.norm(T.crooked(pe[a]["A"]["R"]))), 2), name, b))
    C = [r for r in R if r["after"] == "carry"]
    corr = lambda a, b: round(float(np.corrcoef(a, b)[0, 1]), 2)  # noqa: E731
    z = np.array([abs(r["crooked"][2]) for r in C])
    low = np.array([r["load"] < LOW for r in C])
    out = {"releases": len(R), "low at the first look": {k: f"{sum(r['load'] < LOW for r in R if r['after'] == k)} of {sum(r['after'] == k for r in R)}" for k in ("carry", "turn", "handoff", "start")},
           "after a carry": {"load against the force with which arm A still presses": corr([r["load"] for r in C], [r["press"] for r in C]), "that force against the crookedness about x, y, z of the hand": [corr([r["press"] for r in C], [abs(r["crooked"][i]) for r in C]) for i in range(3)],
                             "low if crooked by more than 0.75 deg about the approach": f"{int(low[z > .75].sum())} of {int((z > .75).sum())}", "low otherwise": f"{int(low[z <= .75].sum())} of {int((z <= .75).sum())}"},
           "crookedness about the approach before a release after a carry, root mean square": {s: round(float(np.sqrt(np.mean([r["crooked"][2] ** 2 for r in C if r["set"] == s]))), 2) for s in ("PR2", "PR3", "AIM3")}, "low after a carry by round": {s: f"{sum(r['load'] < LOW for r in C if r['set'] == s)} of {sum(r['set'] == s for r in C)}" for s in ("D10", "PR2", "PR3", "AIM3")},
           "longest time below 0.11 N": [{k: r[k] for k in ("tour", "k", "below_0.11_s", "looks", "touch_s")} for r in sorted(R, key=lambda r: -r["below_0.11_s"])[:4]], "s28166 handoff 13": next(r for r in R if r["tour"] == "s28166" and r["k"] == 13),
           "cube turned in arm A's hand while nobody touches it: number, largest (deg, crooked before, tour, phase)": [len(moved), sorted(moved, reverse=True)[:4]]}
    (HERE / "results/releases.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
