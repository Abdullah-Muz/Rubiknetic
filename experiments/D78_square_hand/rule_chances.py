"""D78: how often each word comes by chance, with read.py's own rules (UNSCORED; numpy; fixed before any flight).

  python -B rule_chances.py      writes results/rule_chances.json

The seven recorded turns with made-up changes. ``noise``: how much drift and twist of ONE copy change for no reason (standard deviation, degrees); it hits the copy "waited" and the copy "squared", each for itself. Nobody has measured it for copies of the same turn:
what is known are 40 pairs of copies that differed in arm A's aim (drift 0.09, twist 0.5 to 0.6), which is more than a wait of 1.3 s should do. Therefore four sizes.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import numpy as np

import read as RD

HERE = Path(__file__).resolve().parent
N = 20000
NOISE = {"drift 0.02, twist 0.05": (0.02, 0.05), "drift 0.05, twist 0.10": (0.05, 0.10), "drift 0.05, twist 0.15": (0.05, 0.15), "drift 0.09, twist 0.30": (0.09, 0.30)}


def cases(d: np.ndarray, w: np.ndarray, good: np.ndarray, largest: np.ndarray) -> dict:
    return {"nothing changes": (d, w), "every drift 40 % smaller": (0.6 * d, w), "only the four bad drift 40 % less": (np.where(good, d, 0.6 * d), w), "every drift 20 % smaller": (0.8 * d, w), "only s28173 t14 gets better (0.3)": (np.where(largest, 0.3, d), w),
            "every drift 40 % smaller, every twist 0.2 larger": (0.6 * d, w + 0.2), "every drift 40 % smaller, every twist 0.3 larger": (0.6 * d, w + 0.3), "the three good turns drift 0.2 more": (d + 0.2 * good, w)}


def main() -> None:
    T = {f"{t['tour']} {t['tag']}": t for t in json.loads((HERE.parent / "D77_turn_rca/results/turns.json").read_bytes())["turns"]}
    names = list(RD.TURNS)
    flown = {n: {k: T[n][k] for k in ("drift", "twist")} for n in names}
    d, w = (np.array([T[n][k] for n in names]) for k in ("drift", "twist"))
    good, largest = np.array([n in RD.GOOD for n in names]), np.array([n == RD.LARGEST for n in names])
    rng, out = np.random.default_rng(78), {"what": "share of each word, percent; " + str(N) + " draws each", "turns": {n: [round(float(a), 3), round(float(b), 3)] for n, a, b in zip(names, d, w)}, "words": {}, "twist line, percent broken although no twist changes": {}}
    for noise, (sd, st) in NOISE.items():
        broken = {share: 0.0 for share in (1.05, 1.15, 1.25, 1.3, 1.4)}
        a, b = (((w + rng.normal(0, st, (100000, 7))) ** 2).sum(1) for _ in "wq")
        out["twist line, percent broken although no twist changes"][noise] = {str(s): round(float((b > s * a).mean()) * 100, 1) for s in broken}
        for case, (d2, w2) in cases(d, w, good, largest).items():
            n = Counter()
            D, W, D2, W2 = (np.abs(x + rng.normal(0, s, (N, 7))) for x, s in ((d, sd), (w, st), (d2, sd), (w2, st)))
            for i in range(N):
                n[RD.word(flown, {t: {"drift": D[i, j], "twist": W[i, j]} for j, t in enumerate(names)}, {t: {"drift": D2[i, j], "twist": W2[i, j]} for j, t in enumerate(names)})["word"]] += 1
            out["words"].setdefault(case, {})[noise] = {k: round(n[k] / N * 100, 1) for k in RD.WORDS}
    (HERE / "results/rule_chances.json").write_bytes((json.dumps(out, indent=1) + "\n").encode())
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
