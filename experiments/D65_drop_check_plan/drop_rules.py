"""D65: forms of G4's release check on recorded releases, and how much worse the releases could be before each form fails (UNSCORED; offline; records only; no MuJoCo; 2026-12-26).

  python -B drop_rules.py --root ROOT        prints JSON

The check after arm A lets go (A7d with C2c, P-198): mean of arm B's vertical load over 0.15 s; 0.11 N or more is "ok"; below that it looks again if the load is reversed (under -0.11 N) or rising (over 2.5 N/s), otherwise it stops the tour;
after 0.6 s without "ok" it stops too. Forms compared here:
  present    as it is
  two looks  one more window before a stop ("d" of RELEASE_CHECK_RISK_2026-12-24.md)
  fingers    a low and flat window is looked at again as long as arm B's own finger sensor says that its fingers stand at the width of a cube ("e" there, "C2a" in D43)
The chance of a false stop is exact for the recorded motion: the simulated sensor adds independent noise of 0.1 N per sample, and one error of the zero point per tour (method of D58's rc.py, written anew here; a test compares the numbers).
SEEN DATA: D10 shaped the present rule, PR3 raised the question. Nothing here is a test of a form.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import numpy as np
from scipy.stats import norm

SD, LOW, SLOPE, PER, LOOKS, WEIGHT_N = 0.1, 0.11, 2.5, 30, 4, 0.884          # N, N, N/s, samples in 0.15 s, windows in 0.6 s, the cube's weight on the sensor
BAND = (54.68, 56.18)                                                        # mm, arm B's aperture with a cube in it (its grasp check, A2)
_x, _w = np.polynomial.hermite_e.hermegauss(41)
ZERO, W = _x * SD / np.sqrt(60), _w / _w.sum()
SETS = {"D10": "pilot_d10", "PR2": "pilot_r2", "PR3": "pilot_r3"}
FORMS = {"present": {}, "two looks": {"flat": 2}, "fingers": {"fingers": True}, "present with 1.5 N/s": {"slope": 1.5}}


def releases(root: Path) -> list:
    """Every one-layer A-to-B release of D10, PR2 and PR3: noise-free load of arm B on the check's instants, both apertures, the instant at which A's fingers are apart."""
    out = []
    for name, folder in SETS.items():
        for f in sorted((root / "experiments/E9_scored_g4" / folder / "run/results" / name).glob("s*.json")):
            rec = json.loads(f.read_bytes())
            if rec["hold"] != "c1":
                continue
            with np.load(f.with_name(f.stem + ".trace.npz")) as z:
                tr = z["tr"][:, [0, 16]]
            with np.load(f.with_name(f.stem + ".signals.npz")) as z:
                at = lambda t: np.clip(np.searchsorted(tr[:, 0], np.asarray(t) - 1e-6), 0, len(tr) - 1)  # noqa: E731,B023
                zero = tr[at(z["H0|t"][-60:]), 1].mean()
                names = list(rec["phases"])
                for ph in [p for p in names if re.fullmatch(r"H4_\d+", p)]:
                    t, apA = z[f"{ph}|t"], z[f"{ph}|apA"]
                    apart = np.flatnonzero(apA > (58.5 if z[f"{ph}|padA_z"][0] > 0.7 else 57.0))
                    before = [p.split("#")[0] for p in names[:names.index(ph)] if not p.startswith(("Z_", "P1", "H", "SQ"))]
                    log = [a for a in rec["A7d_log"] if a["k"] == int(ph[3:]) and a.get("mode") != "watch"]
                    out.append({"set": name, "tour": f.stem, "k": int(ph[3:]), "t": t, "load": tr[at(t), 1] - zero, "apB": z[f"{ph}|apB"], "start": int(apart[0]), "after_carry": bool(before) and before[-1].startswith(("C2", "C3")), "recorded": log[-1]["result"] if log else None})
    return out


def windows(r: dict) -> list:
    """The sample that closes a window is not used in the next one, as in the robot's program."""
    ws = [(r["start"] + PER * w + (w > 0), r["start"] + PER * (w + 1)) for w in range(LOOKS)]
    return [(a, b) for a, b in ws if b < len(r["t"])]


def false_stop(r: dict, flat=1, fingers=False, slope=SLOPE) -> np.ndarray:
    """Chance of a stop, per possible error of the zero point."""
    ws, state, stop = windows(r), {0: np.ones_like(ZERO)}, np.zeros_like(ZERO)
    if not ws:
        return np.ones_like(ZERO)
    for i, (a, b) in enumerate(ws):
        y, x = r["load"][a:b], r["t"][a:b] - r["t"][a:b].mean()
        m, s, sm, ss = y.mean() - ZERO, (x * y).sum() / (x * x).sum(), SD / np.sqrt(len(y)), SD / np.sqrt((x * x).sum())
        ok, rev = norm.sf((LOW - m) / sm), norm.cdf((-LOW - m) / sm)
        low = 1 - ok - rev
        again, plain = rev + low * norm.sf((slope - s) / ss), low * norm.cdf((slope - s) / ss)
        if fingers and BAND[0] <= r["apB"][b] <= BAND[1]:
            again, plain = again + plain, 0 * plain
        new = {}
        for c, q in state.items():
            if i == len(ws) - 1:
                stop = stop + q * (again + plain)
                continue
            new[c] = new.get(c, 0) + q * again
            if c + 1 >= flat:
                stop = stop + q * plain
            else:
                new[c + 1] = new.get(c + 1, 0) + q * plain
        state = new
    return stop


def worse(r: dict, longer=1.0, deeper=1.0) -> dict:
    """The same release with A's fingers helping ``longer`` and ``deeper``: what the load lacks of the cube's weight after the fingers are apart lasts longer and is larger."""
    t, i = r["t"], r["start"]
    lack = WEIGHT_N - np.interp(t[i] + (t[i:] - t[i]) / longer, t, r["load"])
    return {**r, "load": np.r_[r["load"][:i], WEIGHT_N - deeper * lack]}


def tours(R: list, sets, **form) -> dict:
    T = {}
    for r in R:
        if r["set"] in sets:
            T[(r["set"], r["tour"])] = T.get((r["set"], r["tour"]), np.ones_like(ZERO)) * (1 - false_stop(r, **form))
    return {k: float(1 - (W * v).sum()) for k, v in T.items()}


def twenty(q: list, draws=20000) -> dict:
    """From chances per tour: at least one false stop in 20 new tours; 95 % range from drawing tours. The lower end is too low: it arises when the few bad tours are not drawn."""
    q, rng = np.array(q), np.random.default_rng(1)
    m = q[rng.integers(0, len(q), (draws, len(q)))].mean(1)
    f = lambda p, n=20: float(1 - (1 - p) ** n)  # noqa: E731
    return {"per tour": round(float(q.mean()), 5), "in 10": round(f(q.mean(), 10), 3), "in 20": round(f(q.mean()), 3), "range_95_in_20": [round(f(v), 3) for v in np.percentile(m, [2.5, 97.5])]}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", type=Path, required=True)
    R = releases(ap.parse_args().root)
    new = ("PR2", "PR3")
    out = {"releases": {s: sum(r["set"] == s for r in R) for s in SETS}, "forms": {}, "worse": {}}
    for n, form in FORMS.items():
        out["forms"][n] = {"PR2 and PR3": twenty(list(tours(R, new, **form).values())), "PR3 alone": twenty(list(tours(R, ("PR3",), **form).values())), "all three rounds": twenty(list(tours(R, SETS, **form).values()))}
    for longer, deeper in ((1.0, 1.0), (1.25, 1.0), (1.5, 1.0), (2.0, 1.0), (1.0, 1.25), (1.0, 1.5), (1.5, 1.25), (2.0, 1.5)):
        S = [worse(r, longer, deeper) for r in R if r["set"] in new]
        out["worse"][f"{longer:g} times as long, {deeper:g} times as deep"] = {n: twenty(list(tours(S, new, **form).values()))["in 20"] for n, form in FORMS.items()}
    last = [(float(r["load"][a:b].mean()), r) for r in R for a, b in windows(r)[-1:]]
    first = [(float(r["load"][a:b].mean()), r) for r in R for a, b in windows(r)[:1]]
    m, r = min(last, key=lambda x: x[0])
    out["load at the last look"] = {"looks": sorted({len(windows(x)) for x in R}), "smallest_N": round(m, 3), "where": f"{r['tour']} k{r['k']}", "needed_N": LOW}
    lowest = [x for m, x in first if m < 0.216]
    out["low at the first look"] = {"releases": len(lowest), "after a carry": sum(x["after_carry"] for x in lowest), "all after a carry": sum(x["after_carry"] for x in R), "arm B's fingers at the width of a cube at every look": sum(all(BAND[0] <= x["apB"][b] <= BAND[1] for _, b in windows(x)) for x in R)}
    p = list(tours(R, new).values())
    out["the repair would have been used at least once"] = {"in 10 tours": twenty(p)["in 10"], "in 20 tours": twenty(p)["in 20"], "note": "in all other tours a changed form decides exactly as the present one"}
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
