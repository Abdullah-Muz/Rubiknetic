"""D76, numbers of the second reader (INFERENCE from records; REVIEW_2027-01-01.md in D75).   python -X utf8 -B second_reading.py      writes results/second_reading.json

  turns      at least one turn above 1.0 (drift) or 2.0 degrees (twist): four curves weighted by how well they fit (AIC), fitted with scipy; range by drawing whole tours again. Input: D73's table of turns, which the
             reader had compared with the raw records. 32 half and 88 quarter turns in the 20 clean tours; with the planned-fault tours 37 half turns (registration, section 6) and about 105 quarter turns (estimate)
  grip       chance to pass by the spreads of chance.py, if arm A holds the cube from above in both, one or none of the two early-release tours: only from above can the cube fall on arm B's finger
  A06        read once by the second reader in D45's raw records, which are not in the repository; a constant here, not worked out again
  round 5    a practice round and then the scored run: the same unknown rates stand behind both, so they are multiplied draw by draw and not as two averages
"""
import json
from pathlib import Path

import numpy as np
from scipy import stats

HERE = Path(__file__).resolve().parent
D73 = HERE.parent / "D73_drift_margin/results"
CURVES = {"Weibull": stats.weibull_min, "gamma": stats.gamma, "lognormal": stats.lognorm, "Rayleigh": stats.rayleigh}
N, DRAWS = 400_000, 250


def above(x):
    """Chance of a value above 1, the curves weighted by their AIC."""
    p, a = [], []
    for c in CURVES.values():
        th = c.fit(x, floc=0)
        p.append(float(c.sf(1, *th)))
        a.append(2 * (len(th) - 1) - 2 * float(c.logpdf(x, *th).sum()))
    w = np.exp(-(np.array(a) - min(a)) / 2)
    return float((w / w.sum() * p).sum())


def once(h, q, n_half, n_quarter):
    return 1 - (1 - h) ** n_half * (1 - q) ** n_quarter


def turns():
    R = [r for r in json.loads((D73 / "turns.json").read_bytes())["turns"] if r["cell"] == "flown" and r["set"] != "DEV" and r["hold"] == "c1" and not r["faulted"]]
    half, quarter = [r for r in R if r["face"].endswith("2") and r["aimed"]], [r for r in R if not r["face"].endswith("2")]
    val = lambda S: np.array([max(r["drift"], r["twist"] / 2) for r in S])  # noqa: E731
    h, q = above(val(half)), above(val(quarter))
    names, rng, drawn = sorted({(r["set"], r["tour"]) for r in half + quarter}), np.random.default_rng(3), []
    by = [{n: [max(r["drift"], r["twist"] / 2) for r in S if (r["set"], r["tour"]) == n] for n in names} for S in (half, quarter)]
    for _ in range(DRAWS):
        pick = [names[i] for i in rng.integers(len(names), size=len(names))]
        a, b = (np.array([x for n in pick for x in d[n]]) for d in by)
        if len(a) >= 8:
            drawn.append(once(above(a), above(b), 32, 88))
    return {"half turns, quarter turns": [len(half), len(quarter)], "at least one, 20 clean tours": round(once(h, q, 32, 88), 3), "range 95 %": [round(float(x), 2) for x in np.quantile(drawn, [0.025, 0.975])],
            "at least one, with the turns of the planned-fault tours": round(once(h, q, 37, 105), 3)}


def chances():
    rng = np.random.default_rng(1)
    d = json.loads((D73 / "drift.json").read_text(encoding="utf-8"))["chance, today's robot (aimed half turns; all quarter turns with one layer)"]["either"]["best curve chosen anew in every draw"]
    p = np.interp(rng.uniform(size=N), [0, .025, .1, .5, .9, .975, 1], [0, *(d[k] for k in ("2.5 %", "10 %", "middle", "90 %", "97.5 %")), min(1, d["97.5 %"] + .15)])
    other, late, faults = rng.beta(.5, 35.5, N), rng.beta(1.5, 5.5, N) * rng.uniform(size=N), (1 - rng.beta(.5, 8.5, N)) ** 8
    run, five = (1 - p) ** (37 / 32) * (1 - other) ** 24, (1 - p) ** .5 * (1 - other) ** 10
    m = lambda x: round(float(x.mean()), 2)  # noqa: E731
    return {"chance to pass, without the eight other planned-fault tours": {f"arm A from above in {n}": {"as it is": m(run * (1 - late) ** k), "with the repair": m(run)} for n, k in (("both", 2), ("one", 1), ("none", 0))},
            "the same with all planned-fault tours": {f"arm A from above in {n}": {"as it is": m(run * (1 - late) ** k * faults), "with the repair": m(run * faults)} for n, k in (("both", 2), ("one", 1), ("none", 0))},
            "a practice round passes": m(five), "a practice round and then the scored run, repaired": m(five * run), "the scored run, once the practice round has passed": round(float((five * run).mean() / five.mean()), 2)}


if __name__ == "__main__":
    res = {"what": "numbers of D76's second reader; INFERENCE; UNSCORED", "turns": turns(), **chances(),
           "D45 trial A06, read from signals_29899_A06.npz, s after the parting of arm A's fingers": {"the program decides to stop": 0.3, "the release ends and the next movement begins": 2.04}}
    (HERE / "results/second_reading.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(res, indent=1))
