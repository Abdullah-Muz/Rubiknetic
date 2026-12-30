"""What do G4's records say about the chance of a whole solve? (UNSCORED; offline; stored records and plans only. No claim rests on it.)

  python -B chance.py --data FOLDER [--out FILE]      FOLDER as for forecast.py, and spec_938000.json to spec_938009.json (ten short plans, ten turns each; g6-offline-tools)

Counted are the one-layer tours flown since round 2, by G4's own rules: round 2 (its five one-layer tours), round 3, aiming step 3, round 4. One tour failed: 887114 of step 3, at the half turn t16.
ASSUMPTION everywhere: operations of one kind fail alike and independently of one another. Half turns are taken in two groups, early and late (from six handoff pairs on), because the records differ there (forecast.py; seen first, then asked)."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np

import coverage as C
import forecast as F

LATE = 6
FAILED = {("AIM3", "late half turn"): 1}
KINDS = ("handoff", "carry", "quarter turn", "early half turn", "late half turn")


def count(ops: list) -> dict:
    n = dict.fromkeys(KINDS, 0)
    n["handoff"], n["carry"] = sum(o["op"].endswith("receive") for o in ops), sum(o["op"] == "carry" for o in ops)
    for t in F.expected(ops):
        n["quarter turn" if not t["half"] else "late half turn" if t["pairs"] >= LATE else "early half turn"] += 1
    return n


def add(rows: list) -> dict:
    return {k: sum(r[k] for r in rows) for k in KINDS}


def below(k: int, n: int, p: float) -> float:
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))


def bound(k: int, n: int, level: float) -> float:
    """Largest rate at which k or fewer failures in n still have the chance ``level`` (exact, Clopper-Pearson)."""
    lo, hi = 0.0, 1.0
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if below(k, n, mid) > level else (lo, mid)
    return hi


def lower(k: int, n: int, level: float) -> float:
    return 0.0 if k == 0 else 1 - bound(n - k, n, level)


def mean_power(k: int, n: int, m: float, prior: float) -> float:
    """Mean of (1 - p)^m after k failures in n, with the prior Beta(prior, prior)."""
    a, b = prior + k, prior + n - k
    return math.exp(math.lgamma(b + m) + math.lgamma(a + b) - math.lgamma(b) - math.lgamma(a + b + m))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    D = C.D28 / "results/compiled"
    load = lambda f: json.loads(Path(f).read_text(encoding="utf-8"))  # noqa: E731
    flown = {"PR2": [count(load(D / f"pilot_r2/seq_{n}.json")["ops"]) for n in (528152, 528154, 528156, 528158, 528160)], "PR3": [count(load(f)["ops"]) for f in sorted((D / "pilot_r3").glob("seq_*.json"))],
             "AIM3": [count(load(f)["ops"]) for f in sorted((a.data / "aim3").glob("seq_*.json"))], "PR4": [count(load(f)["ops"]) for f in sorted((D / "pilot_r4").glob("seq_*.json"))]}
    know = C.learnt([p for p in (load(f) for f in D.glob("*/seq_*.json")) if p.get("fail") is None and p.get("ops")])
    solve = {"short solve (ten made-up plans of ten turns, mean)": [count(C.rebuilt(load(a.data / f"spec_{n}.json")["steps"], know)) for n in range(938000, 938010)], "long solve 880021 (19 turns)": [count(C.rebuilt(load(a.data / "spec_880021.json")["steps"], know))],
             "long solve 880020 (20 turns)": [count(C.rebuilt(load(a.data / "spec_880020.json")["steps"], know))]}
    need = {k: {q: v / len(r) for q, v in add(r).items()} for k, r in solve.items()}
    out = {"operations of a solve": need, "records": {}, "chance": {}}
    print("operations of a solve:")
    for k, v in need.items():
        print(f"  {k}: {({q: round(x, 1) for q, x in v.items()})}, together {sum(v.values()):.0f}")
    for name, sets in (("round 4 alone (today's robot, ten tours)", ("PR4",)), ("aimed tours: step 3 and round 4 (20)", ("AIM3", "PR4")), ("all one-layer tours since round 2 (35)", ("PR2", "PR3", "AIM3", "PR4"))):
        n, k = add([r for s in sets for r in flown[s]]), {q: sum(FAILED.get((s, q), 0) for s in sets) for q in KINDS}
        N, K = sum(n.values()), sum(k.values())
        rec = {q: {"failed": k[q], "of": n[q], "rate at most (one-sided 95 %)": round(bound(k[q], n[q], 0.05), 4), "95 % range": [round(lower(k[q], n[q], 0.025), 4), round(bound(k[q], n[q], 0.025), 4)]} for q in KINDS}
        rec["one turn of any kind"] = {"failed": K, "of": n["quarter turn"] + n["early half turn"] + n["late half turn"]}
        rec["one turn of any kind"]["rate at most (one-sided 95 %)"] = round(bound(K, rec["one turn of any kind"]["of"], 0.05), 4)
        rec["any operation"] = {"failed": K, "of": N, "rate at most (one-sided 95 %)": round(bound(K, N, 0.05), 5)}
        out["records"][name], out["chance"][name] = rec, {}
        print(f"\n{name}")
        for q, v in rec.items():
            print(f"  {q:<22}{v['failed']:>3} of {v['of']:<5} at most {100 * v['rate at most (one-sided 95 %)']:.2f} %")
        for s, m in need.items():
            M = sum(m.values())
            c = {"passes with at least, one rate for all (one-sided 95 %)": (1 - bound(K, N, 0.05)) ** M, "mean, one rate for all: uniform and Jeffreys prior": [mean_power(K, N, M, 1.0), mean_power(K, N, M, 0.5)],
                 "mean, by kind of operation: uniform and Jeffreys prior": [math.prod(mean_power(k[q], n[q], m[q], pr) for q in KINDS) for pr in (1.0, 0.5)],
                 "the late half turns alone: at the seen rate, and at its 95 % ends": [(1 - k["late half turn"] / n["late half turn"]) ** m["late half turn"], *((1 - e) ** m["late half turn"] for e in rec["late half turn"]["95 % range"])]}
            out["chance"][name][s] = c = {q: [round(x, 3) for x in v] if isinstance(v, list) else round(v, 3) for q, v in c.items()}
            print(f"    {s}")
            for q, v in c.items():
                print(f"      {q}: {v}")
    # how much of this is the prior and the cut into groups; and what 20 more tours like those of round 4 would change, if none fails
    n, k = add([r for s in ("AIM3", "PR4") for r in flown[s]]), {q: FAILED.get(("AIM3", q), 0) for q in KINDS}
    rng, draws = np.random.default_rng(20261230), 200000
    draw = lambda f, of, m, pr: (1 - rng.beta(pr + f, pr + of - f, draws)) ** m  # noqa: E731
    out["what still fits: mean and 95 % range"] = {}
    print("\naimed tours: mean, and the range that still fits (95 %), for each way of counting")
    for s, m in need.items():
        got = {}
        for name, pr in (("uniform", 1.0), ("Jeffreys", 0.5)):
            five = np.prod([draw(k[q], n[q], m[q], pr) for q in KINDS], 0)
            two = draw(sum(k[q] for q in KINDS[2:]), sum(n[q] for q in KINDS[2:]), sum(m[q] for q in KINDS[2:]), pr) * draw(0, sum(n[q] for q in KINDS[:2]), sum(m[q] for q in KINDS[:2]), pr)
            for way, v in (("five kinds", five), ("two groups", two)):
                got[f"{way}, {name} prior"] = [round(float(v.mean()), 2), round(float(np.quantile(v, 0.025)), 2), round(float(np.quantile(v, 0.975)), 2)]
        out["what still fits: mean and 95 % range"][s] = got
        print(f"  {s}: {got}")
    more = add(flown["PR4"])
    out["the same records, cut otherwise (uniform and Jeffreys prior)"], out["after 20 more tours like round 4's without a failure"] = {}, {}
    print("\naimed tours, cut otherwise; and after 20 more tours like round 4's without a failure (uniform and Jeffreys prior)")
    turns, handling = KINDS[2:], KINDS[:2]
    for s, m in need.items():
        two = [mean_power(sum(k[q] for q in turns), sum(n[q] for q in turns), sum(m[q] for q in turns), pr) * mean_power(0, sum(n[q] for q in handling), sum(m[q] for q in handling), pr) for pr in (1.0, 0.5)]
        never = [math.prod(mean_power(0, n[q], m[q], pr) for q in KINDS if not k[q]) for pr in (1.0, 0.5)]
        N2 = {q: n[q] + 2 * more[q] for q in KINDS}
        then = [math.prod(mean_power(k[q], N2[q], m[q], pr) for q in KINDS) for pr in (1.0, 0.5)]
        out["the same records, cut otherwise (uniform and Jeffreys prior)"][s] = a1 = {"all turns one group, all handling one group": [round(v, 3) for v in two], "the four kinds that never failed, alone": [round(v, 3) for v in never]}
        out["after 20 more tours like round 4's without a failure"][s] = a2 = {"mean, by kind of operation": [round(v, 3) for v in then], "late half turns alone, at least (one-sided 95 %)": round((1 - bound(k["late half turn"], N2["late half turn"], 0.05)) ** m["late half turn"], 3)}
        print(f"  {s}: {a1}; then: {a2}")
    # by the size of the twist and not by counting: late half turns with the angle
    R = [r for r in F.rows(a.data) if r["half"] and r["set"] in ("AIM3", "PR4") and r["pairs"] >= LATE]
    t2 = np.array([r["twist"] ** 2 for r in R])
    out["late aimed half turns, twist in degrees"] = sorted(round(r["twist"], 2) for r in R)
    out["chance of more than 2 degrees by a curve through the mean square (2 and 3 directions)"] = curve = [round(math.exp(-4 / t2.mean()), 4), round(math.erfc(math.sqrt(6 / t2.mean())) + math.sqrt(24 / (math.pi * t2.mean())) * math.exp(-6 / t2.mean()), 4)]
    print(f"\nlate aimed half turns, twists: {out['late aimed half turns, twist in degrees']}\nby a curve through their mean square ({t2.mean():.2f} deg2): more than 2 degrees with chance {curve}; counted: 1 of {len(R)}")
    for s, m in need.items():
        print(f"  {s}: all late half turns below 2 degrees with {[round((1 - c) ** m['late half turn'], 2) for c in curve]}")
    if a.out:
        a.out.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
