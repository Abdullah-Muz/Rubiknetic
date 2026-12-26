"""D65: rough chances that neither known danger strikes G4's scored run, with the ten fault tours, and what a round for the drop check alone would bring (INFERENCE; UNSCORED; on paper; 2026-12-26).

  python -B whole_way.py --root ROOT        prints JSON; ROOT is only needed for the drop check's behaviour in shorter and longer releases

The twist part is the reckoning of the aiming page (AIM_NEXT_FOR_THE_USER_V2.md, af02e2ed), written anew: Weibull-shaped tail, 32 half turns in 20 tours, 3 of 100 from quarter turns.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import drop_rules as D
import numpy as np

ALARM = 0.01307                                       # per tour, PR2 and PR3 (drop_rules.py)
LEFT = 1 - 0.95 ** (1 / 20)                           # ASSUMPTION: way 4 leaves 5 per cent in 20 tours
FAULT = 4                                             # the ten fault tours count as four full ones: most of them end at their fault (RELEASE_CHECK_RISK_2026-12-24.md: 30 tours as 24)
QUARTER, SHAPE = 0.03, 1.85


def twist_ok(today: float, gone: float, tours: float) -> float:
    half = 1 - (1 - today) / (1 - QUARTER)
    lo, hi = 0.2, 5.0
    for _ in range(80):
        s = (lo + hi) / 2
        lo, hi = (s, hi) if 1 - (1 - np.exp(-(2 / s) ** SHAPE)) ** 32 < half else (lo, s)
    share = tours / 20
    return float((1 - np.exp(-(2 / (s * np.sqrt(1 - gone))) ** SHAPE)) ** (32 * share) * (1 - QUARTER) ** share)


def quiet(p: float, tours: float) -> float:
    return (1 - p) ** tours


def ways(today=0.5, less=0.55, gone=0.45, fault=FAULT, back=True) -> dict:
    """``fault``: full tours that the ten fault tours count for, for BOTH dangers: turns before the fault are judged too (P-187 #9 a). ``back``: after a failed practice round today's robot flies the scored run all the same."""
    n = 20 + fault
    t, a = twist_ok(today, 0, n), twist_ok(today, gone, n)
    now = t * quiet(ALARM, n)
    one = t * (quiet(ALARM, 20) + 20 * ALARM * quiet(ALARM, 19)) * quiet(ALARM, fault)

    def after(round_, scored, other):
        return round_ * scored + (1 - round_) * (other if back else 0.0)
    r4 = twist_ok(today, 0, 10) * quiet(LEFT, 10)
    ra, rb = twist_ok(today, gone, 10) * quiet(ALARM, 10), twist_ok(today, gone, 10) * quiet(LEFT, 10)
    return {"1 leave it": now, "2 allow one": one, "4 alone, with a round": after(r4, t * quiet(LEFT, n), now), "4 alone, without a round": t * quiet(LEFT, n), "aiming, 1 leave it": less * after(ra, a * quiet(ALARM, n), now) + (1 - less) * now,
            "aiming and 4 in one round": less * after(rb, a * quiet(LEFT, n), now) + (1 - less) * now, "the round for 4 alone passes": r4, "the round for aiming and 4 passes": rb}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", type=Path, required=True)
    R, new = D.releases(ap.parse_args().root), ("PR2", "PR3")
    tidy = lambda d: {k: round(v, 2) for k, v in d.items()}  # noqa: E731
    out = {"at least one false alarm": {f"{n} full tours": round(1 - quiet(ALARM, n), 3) for n in (20, 20 + FAULT, 30)},
           "chances": {"with the fault tours": tidy(ways()), "20 clean tours only": tidy(ways(fault=0)), "with the fault tours, a failed round ends it": tidy(ways(back=False)), "20 clean tours only, a failed round ends it": tidy(ways(fault=0, back=False)),
                       "today's twist risk 0.15": tidy(ways(today=0.15)), "today's twist risk 0.80": tidy(ways(today=0.80))}, "longer or shorter": {}}
    for f in (0.75, 0.9, 1.0, 1.1, 1.25):
        S = [D.worse(r, f) for r in R if r["set"] in new]
        rest = [r for r in S if (r["tour"], r["k"]) != ("s28166", 13)]
        k = next(r for r in S if (r["tour"], r["k"]) == ("s28166", 13))
        out["longer or shorter"][f"{f:g}"] = {"in 20 tours": D.twenty(list(D.tours(S, new).values()))["in 20"], "without s28166 handoff 13": D.twenty(list(D.tours(rest, new).values()))["in 20"], "s28166 handoff 13 alone": round(float((D.W * D.false_stop(k)).sum()), 3)}
    low = [r for r in R if r["load"][slice(*D.windows(r)[0])].mean() < 0.216]
    out["way 4 with a constant error of arm B's finger sensor, sum of chances over the low releases"] = {f"{e:+g} mm": round(sum(float((D.W * D.false_stop({**r, "apB": r["apB"] + e}, fingers=True)).sum()) for r in low), 4) for e in (-0.6, -0.5, -0.3, 0.0, 0.75, 1.0)}
    span = [float(r["t"][-1] - r["t"][r["start"]]) for r in R]
    out["seconds from the parting of arm A's fingers to the end of the release, when the robot acts"] = [round(min(span), 2), round(max(span), 2)]
    out["arm B's finger width at all looks (mm)"] = [round(float(f(r["apB"][b] for r in R for _, b in D.windows(r))), 2) for f in (min, max)]
    out["tours that could hold a release that troubles way 4, by count alone (0 of 15, 95 % bound)"] = round(1 - 0.05 ** (1 / 15), 3)
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
