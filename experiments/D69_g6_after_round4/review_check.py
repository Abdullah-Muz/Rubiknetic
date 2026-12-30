"""Second reading of 9b2f5b23: can the bookkeeping of crooked.py produce the records it was fitted on, robot by robot; what would one long flight say; how wide is the chance of a long solve? (UNSCORED; offline; arithmetic on stored records and plans only)

  python -B review_check.py --data FOLDER --step3 FOLDER      --data as for crooked.py; --step3 = experiments/D62_g4_repairs of the branch g4-repair-design with its local out/aim3 (the ten aiming tours are not in git)"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

import coverage as C
import crooked as K

RNG = np.random.default_rng(20261230)
GROUPS = ((1, 1), (2, 3), (4, 5), (6, 7), (8, 12))
N = 3000


def made_up(T: dict, ops: list, n: int, aim: bool, start) -> list:
    """As crooked.one_flight, but from the tour's own start and with every pair kept: [(pair, n values)]."""
    m, asked, k, out = np.tile(start, (n, 1)), C.AM.angles(ops)[0] if aim else {}, 0, []
    more = lambda V: RNG.multivariate_normal(np.zeros(3), V, n)  # noqa: E731
    for o, f in zip(ops, K.kinds(ops)):
        k += o["op"].endswith("receive")
        if f is None:
            continue
        kind, name, W, W1, pair, _ = f
        if kind == "pair":
            m = (m @ W.T @ T["keep"].T + T["add"].get(name, np.zeros(3)) + more(T["chance, pair"])) @ W1 - np.array(asked.get(k, np.zeros(3)), float)
            out.append((pair, np.sum(m ** 2, 1)))
        elif kind == "carry":
            m = m + T["carry"] + more(T["chance, carry"])
        else:
            slope, push, chance = T["turn"][name]
            m = m + m @ slope.T + push + more(chance)
    return out


def says(v) -> str:
    return f"levels off {np.mean(v <= K.LIMITS[0]):.2f}, not decided {np.mean((v > K.LIMITS[0]) & (v < K.LIMITS[1])):.2f}, keeps growing {np.mean(v >= K.LIMITS[1]):.2f}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--step3", type=Path, required=True)
    a = ap.parse_args()
    load = lambda f: json.loads(Path(f).read_text(encoding="utf-8"))  # noqa: E731
    X = K.records(("PR3", "PR4"))
    O = {k: load(C.D28 / f"results/compiled/pilot_{'r3' if k[0] == 'PR3' else 'r4'}/seq_{500000 + int(k[1][1:])}.json")["ops"] for k in X}
    for d in sorted((a.step3 / "out/aim3").glob("d??????")):
        rec = load(d / "SEALED_tour.json")
        rec["aim"] = {"angles_deg": {t.strip("t+"): v for t, v in rec["aimed_at"].items()}}
        O["AIM3", d.name] = load(a.step3 / f"aim3_plans/seq_{d.name[1:]}.json")["ops"]
        X["AIM3", d.name] = K.steps(rec, O["AIM3", d.name])
    comp = [load(f) for f in (C.D28 / "results/compiled").glob("*/seq_*.json")]
    flight = C.rebuilt(load(a.data / "spec_880021.json")["steps"], C.learnt([p for p in comp if p.get("fail") is None and p.get("ops")]))
    for name, sets in (("rounds 3 and 4 (the page)", ("PR3", "PR4")), ("round 3, not aimed", ("PR3",)), ("round 4, aimed", ("PR4",)), ("step 3, aimed", ("AIM3",)), ("the 20 aimed tours", ("PR4", "AIM3")), ("all 30", ("PR3", "PR4", "AIM3"))):
        Y = {k: v for k, v in X.items() if k[0] in sets}
        q = np.array([(z["f"][4], z["c1"] @ z["c1"]) for t in Y.values() for z in t if z["f"][0] == "pair"])
        T = K.fit([z for t in Y.values() for z in t])
        v = [x for k in Y for x in made_up(T, O[k], N, k[0] != "PR3", Y[k][0]["c0"])]
        p, V = np.array([n for n, _ in v]), np.array([x for _, x in v])
        mean = lambda P, W, lo, hi: W[(P >= lo) & (P <= hi)].mean(0)  # noqa: E731
        slope = lambda P, W, lo: ((P[P >= lo] - P[P >= lo].mean()) @ W[P >= lo]) / np.sum((P[P >= lo] - P[P >= lo].mean()) ** 2)  # noqa: E731
        s, r, at = q[:, 0], q[:, 1], lambda f, o: round(float(np.mean(f >= o)), 4)
        b, c = np.polyfit(s, r, 1)
        line = float(np.mean([c + b * n for n in range(20, 30)]))
        f = np.mean([x for _, x in made_up(T, flight, 2 * N, True, np.zeros(3))[-K.LAST:]], 0)
        print(f"\n{name}: records {[round(float(mean(s, r, *g)), 2) for g in GROUPS]}, bookkeeping {[round(float(mean(p, V, *g).mean()), 2) for g in GROUPS]} at pairs {GROUPS}\n"
              f"  share of made-up sets of tours at least as extreme as the records: slope over all pairs {at(slope(p, V, 0), slope(s, r, 0))}, slope from the 4th pair {at(slope(p, V, 4), slope(s, r, 4))}, pairs 8+ against 4 to 7 {at(mean(p, V, 8, 12) / mean(p, V, 4, 7), mean(s, r, 8, 12) / mean(s, r, 4, 7))}\n"
              f"  one long flight: bookkeeping {f.mean():.2f} ({says(f)}); straight line {b:.3f} per pair, {line:.2f} at the last ten ({says(f * line / f.mean())})")
    print("\nflights of 24 pairs, all at 6 deg2:", K.word_of_flight([6.0] * 24)["word"], "| 19 pairs at 1.0, then ten at 1.55:", K.word_of_flight([1.0] * 19 + [1.55] * 10)["word"])
    seen = {"handoff": (0, 338), "carry": (0, 91), "quarter": (0, 66), "early": (0, 27), "late": (1, 27)}                            # chance.py, the 20 aimed tours
    print("\nchance of a long solve: mean, and the range in which it lies with 95 % (posterior; the same counts and priors as chance.py)")
    for turns, need in (("19 turns", (58, 18, 11, 1, 7)), ("20 turns", (62, 22, 9, 2, 9))):
        for prior, x in (("uniform", 1.0), ("Jeffreys", 0.5)):
            draw = lambda k, n, m: (1 - RNG.beta(x + k, x + n - k, 200000)) ** m  # noqa: B023, E731
            five = np.prod([draw(*seen[k], m) for k, m in zip(seen, need)], 0)
            two = draw(1, 120, sum(need[2:])) * draw(0, 429, sum(need[:2]))
            print(f"  {turns}, {prior}: " + "; ".join(f"{n} {v.mean():.2f} ({np.quantile(v, 0.025):.2f} to {np.quantile(v, 0.975):.2f})" for n, v in (("five kinds", five), ("two groups", two))))


if __name__ == "__main__":
    main()
