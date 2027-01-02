"""D76 c): the chance of passing as it is, danger by danger, and with the longer memory of the watch. INFERENCE from records; nothing is measured here.   python -X utf8 -B chance.py      writes results/chance.json

Every danger is a spread, not a number. Spreads are multiplied as if the dangers were independent.
  turns     at least one turn above 2.0 (twist) or 1.0 degrees (drift) in the 20 clean tours: D73's spread (best curve chosen anew in every draw), raised from 32 to the 37 half turns that are flown
            without a fault of their own, the ten planned-fault tours included (registration, section 6)
  late      at least one of the two early-release tours stopped too late: quick slides 1 of 6 (Jeffreys), and of these an unknown share between none and all is late (D75); as if arm A came from above in both
  other     any other failure of a tour without a planned fault, a false stop of the drop check among them: 0 in 35 new one-layer tours (5 in PR2, 10 in PR3, 10 in PR4, 10 aiming tours), Jeffreys,
            for 24 tours' worth of flying (20 clean, two TF1 to their end, eight up to their fault, about a quarter each)
  faults    the other eight planned-fault tours: 0 failures in 8 flights with one layer (28130 to 28133, 28135, 28137, 28139, 28141), all with older robots, none of today's; Jeffreys
"""
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
N = 400_000


def main():
    rng = np.random.default_rng(76)
    d = json.loads((HERE.parent / "D73_drift_margin/results/drift.json").read_text(encoding="utf-8"))["chance, today's robot (aimed half turns; all quarter turns with one layer)"]["either"]["best curve chosen anew in every draw"]
    at = [0, .025, .10, .50, .90, .975, 1]
    p = np.interp(rng.uniform(size=N), at, [0, d["2.5 %"], d["10 %"], d["middle"], d["90 %"], d["97.5 %"], min(1, d["97.5 %"] + .15)])
    turns = 1 - (1 - p) ** (37 / 32)
    late = 1 - (1 - rng.beta(1.5, 5.5, N) * rng.uniform(size=N)) ** 2
    other = 1 - (1 - rng.beta(.5, 35.5, N)) ** 24
    faults = 1 - (1 - rng.beta(.5, 8.5, N)) ** 8

    round5 = (1 - p) ** (16 / 32) * (1 - rng.beta(.5, 35.5, N)) ** 10         # ten tours with about 16 half turns, no planned faults

    def say(x):
        return {"mean": round(float(x.mean()), 2), "middle": round(float(np.median(x)), 2), "8 of 10 lie between": [round(float(v), 2) for v in np.percentile(x, [10, 90])], "95 % range": [round(float(v), 2) for v in np.percentile(x, [2.5, 97.5])]}
    ways = {"known dangers only (turns, late stop)": (1 - turns) * (1 - late), "the same with the longer memory": 1 - turns, "and anything else in the tours without a fault": (1 - turns) * (1 - late) * (1 - other),
            "that with the longer memory": (1 - turns) * (1 - other), "and the other planned faults by their few flights": (1 - turns) * (1 - late) * (1 - other) * (1 - faults), "that, with the longer memory": (1 - turns) * (1 - other) * (1 - faults)}
    res = {"at least one failure by": {k: say(v) for k, v in (("turns", turns), ("late", late), ("other", other), ("faults", faults))}, "chance to pass": {k: say(v) for k, v in ways.items()}, "a practice round of ten tours passes": say(round5),
           "cross-check by counting whole tours": {"new one-layer tours with today's aiming and limits": "19 of 20 good (PR4 10 of 10, aiming tours 9 of 10)", "20 clean tours good, at that share": round(.95 ** 20, 2),
                                                  "the same, rate unknown (uniform prior)": round(20 * 21 / (40 * 41), 2), "exact 95 % range of the failure rate of a tour": [0.001, 0.249], "20 clean tours good, at its ends": [round(.751 ** 20, 3), round(.9987 ** 20, 2)]}}
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results/chance.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
