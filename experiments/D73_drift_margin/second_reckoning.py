"""D73, second reckoning: the chance of at least one turn beyond the limit of drift or twist in the 20 clean scored tours, worked out again (UNSCORED; records only; no MuJoCo).

Shares no code and no intermediate file with extract.py and drift.py: it opens the raw records itself, sorts the turns by the records' own fields, fits with scipy's general optimiser instead of formulas of its own,
draws tours again with another generator, and adds two ways that drift.py does not have:
  apart      drift and twist each with its own best curve, put together as if they were independent (drift.py puts one curve through the larger share of a turn)
  averaged   no best value: the Weibull chance averaged over all shapes and sizes, each weighed by how well it explains the turns (flat in the logarithm of both)

  python -B second_reckoning.py --aim-records DIR [--root ROOT] [--draws 400]      writes results/second_reckoning.json

The same author wrote both programs; it is a check of the reckoning, not of the choice of the question or of the inputs.
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np
from scipy import stats

HERE = Path(__file__).resolve().parent
N_HALF, N_QUARTER = 32, 88                                             # pre-registration section 0 item 12
SHAPES = {"weibull": stats.weibull_min, "rayleigh": stats.rayleigh, "gamma": stats.gamma, "lognormal": stats.lognorm}


def read(root: Path, aim: Path):
    """[(tour, half turn?, aimed?, drift, twist)] of every completed turn with the one-layer grip in the four rounds and the ten aiming tours."""
    out = []
    files = [p for d in ("pilot_d10", "pilot_r2", "pilot_r3", "pilot_r4") for p in sorted((root / "experiments/E9_scored_g4" / d / "run/results").glob("*/s2????.json"))]
    files += sorted((aim / "aim3").glob("d??????/SEALED_tour.json"))
    for p in files:
        rec = json.loads(p.read_text(encoding="utf-8"))
        if rec["hold"] != "c1":
            continue
        own = rec.get("aimed_at") or (rec.get("aim") or {})
        text = json.dumps(own)
        for tag, log in rec["turn_logs"].items():
            m, q = log["move"], log["face"].endswith("2")
            angle = q and (f'"{tag}"' in text or f'"{tag[1:]}"' in text)          # the record names the turn, or the receive before it, with its angle
            out.append((str(p), q, angle, float(m["nontarget_drift_deg"]), float(m["core_rot_deg"])))
    return out


def one(dist, x):
    """(chance above 1, AIC) of a curve through 0, by scipy's own fit."""
    par = dist.fit(x, floc=0)
    return float(dist.sf(1.0, *par)), 2 * (len(par) - 1) - 2 * float(np.sum(dist.logpdf(x, *par)))


def best(x, names=SHAPES):
    return min((one(SHAPES[n], x) + (n,) for n in names), key=lambda v: v[1])


def put_together(ph, pq):
    return 1 - (1 - ph) ** N_HALF * (1 - pq) ** N_QUARTER


def averaged(x, n):
    """Chance of none above 1 in n further turns, averaged over Weibull shapes and sizes weighed by the likelihood (flat in log shape and log size)."""
    k = np.exp(np.linspace(math.log(0.6), math.log(6), 220))[:, None]
    s = np.exp(np.linspace(math.log(x.mean() / 2), math.log(x.mean() * 2.5), 220))[None, :]
    ll = len(x) * (np.log(k) - k * np.log(s)) + (k - 1) * np.log(x).sum() - sum((v / s) ** k for v in x)
    w = np.exp(ll - ll.max())
    return float((w * (1 - np.exp(-((1 / s) ** k))) ** n).sum() / w.sum())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=HERE.parents[1])
    ap.add_argument("--aim-records", type=Path, required=True)
    ap.add_argument("--draws", type=int, default=400)
    a = ap.parse_args()
    T = read(a.root, a.aim_records)
    tour = np.array([t[0] for t in T])
    half, aimed = (np.array([t[i] for t in T], bool) for i in (1, 2))
    drift, twist = np.array([t[3] for t in T]), np.array([t[4] for t in T]) / 2.0
    X = {"drift": drift, "twist": twist, "either": np.maximum(drift, twist)}
    H, Q = half & aimed, ~half
    out = {"what": "D73, second reckoning; UNSCORED", "turns": {"all": len(T), "aimed half": int(H.sum()), "other half": int((half & ~aimed).sum()), "quarter": int(Q.sum())}, "ways": {}}
    for w, x in X.items():
        bh, bq = best(x[H]), best(x[Q])
        out["ways"][w] = {"each curve": {n: put_together(one(d, x[H])[0], one(d, x[Q])[0]) for n, d in SHAPES.items()}, "best-fitting curve": put_together(bh[0], bq[0]), "best curves (half, quarter)": [bh[2], bq[2]],
                          "averaged over all Weibull shapes": 1 - averaged(x[H], N_HALF) * averaged(x[Q], N_QUARTER), "seen above the limit": int((x[H] > 1).sum() + (x[Q] > 1).sum())}
    W = out["ways"]
    W["either"]["apart, each limit with its best curve"] = 1 - (1 - W["drift"]["best-fitting curve"]) * (1 - W["twist"]["best-fitting curve"])
    rng, names, got = np.random.Generator(np.random.PCG64(20270101)), np.unique(tour), {w: [] for w in X}
    where = {n: np.flatnonzero(tour == n) for n in names}
    for _ in range(a.draws):
        i = np.concatenate([where[n] for n in rng.choice(names, len(names))])
        for w, x in X.items():
            got[w].append(put_together(best(x[i][H[i]])[0], best(x[i][Q[i]])[0]))
    for w in X:
        W[w]["best curve in every draw: middle, 95 % range"] = np.quantile(got[w], [0.5, 0.025, 0.975]).tolist()
    out["draws"] = a.draws
    out = json.loads(json.dumps(out), parse_float=lambda v: float(f"{float(v):.4g}"))
    with open(HERE / "results/second_reckoning.json", "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
