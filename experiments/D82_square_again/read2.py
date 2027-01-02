"""D82: opens the sealed copies once, after everything has ended, and gives the word of READING_RULES.md.

  python -B read2.py --out DIR
"""
from __future__ import annotations

import argparse
import itertools
import json
import sys
from pathlib import Path

import numpy as np

import square2 as S                                                     # first: it puts D78's folder on the path
import files as F
import read as D78R

PLAN, N = S.PLAN, len(S.WAITS)
TURNS = {f"{j} {t}": c for j, x in PLAN["jobs"].items() for t, c in x["tags"].items()}
HALF = [t for t, c in TURNS.items() if c["half"]]
QUARTER = [t for t, c in TURNS.items() if not c["half"]]
GROUPS = {"all half turns": HALF, "half turns at +y": [t for t in HALF if TURNS[t]["side"] == "+y"], "half turns at -y": [t for t in HALF if TURNS[t]["side"] == "-y"], "quarter turns": QUARTER}
SHARE, P_ALL, P_SIDE = 2 / 3, 0.05, 0.025                               # the sum of the squared drift at most this share; chance by sign swapping
LIMIT = {"drift": 1.0, "twist": 2.0}                                    # G4's own
WORSE = {"drift": 0.2, "twist": 0.3}                                    # as in D78
TWIST_MORE, QUARTER_MORE = 1.3, {"drift": 0.1, "twist": 0.2}
MEANS = {
    "NOT DECIDED": "It says nothing about straightening the hand; it stays out of the robot",
    "SQUARING DOES HARM": "Straightening stays out of the robot",
    "SQUARING HELPS": "Straightening is a tried candidate for the same repair; building it in needs the user's own yes",
    "SQUARING HELPS AT +Y": "Straightening at side +y only is a tried candidate for the same repair; building it in needs the user's own yes",
    "NOT SHOWN": "Straightening stays out of the robot",
}


def chance(diff) -> float:
    """Exact one-sided chance that swapping the signs of the differences at random gives at least this sum."""
    d = np.asarray(diff, float)
    sums = np.array(list(itertools.product((1.0, -1.0), repeat=len(d)))) @ np.abs(d)
    return float(np.mean(sums >= d.sum() - 1e-12))


def squares(v: list, k: str) -> float:
    return float(np.mean([x[k] ** 2 for x in v]))


def compare(waited: dict, squared: dict, turns: list, k: str = "drift") -> dict:
    """``waited``, ``squared``: turn -> its copies. Per turn the mean of the squares of its repeats."""
    w, q = (np.array([squares(v[t], k) for t in turns]) for v in (waited, squared))
    return {"waited": float(w.sum()), "squared": float(q.sum()), "share": float(q.sum() / w.sum()), "chance": chance(w - q)}


def harm(waited: dict, squared: dict) -> list:
    out = []
    for t in waited:
        w, q = waited[t], squared[t]
        out += [f"{t}: {x['broke']}" for x in q if x.get("broke")]
        if any(x.get("broke") for x in q):
            continue
        for what in sorted({f for x in q for f in x.get("fails", [])}):
            if sum(what in x.get("fails", []) for x in q) >= 2 + sum(what in x.get("fails", []) for x in w):
                out.append(f"{t}: {what}, in two copies more than when it only waited")
        if max(D78R.moved(a, b)[i] for a, b in zip(w, q) for i in (0, 1)) > 0.1 + 1e-9:
            out.append(f"{t}: squaring pushed the cube in arm A's hand")
        for k, m in LIMIT.items():
            x, y = float(np.mean([c[k] for c in w])), float(np.mean([c[k] for c in q]))
            if y > m + 1e-9 >= x and y > x + WORSE[k] + 1e-9:
                out.append(f"{t}: the mean {k} is above the limit, was not when it only waited, and is worse by more than {WORSE[k]:g}")
    if out:
        return out
    if (c := compare(waited, squared, HALF, "twist"))["share"] > TWIST_MORE + 1e-9:
        out.append(f"the sum of the squared twist of the half turns is {c['share']:.2f} times as large (at most {TWIST_MORE})")
    for k, more in QUARTER_MORE.items():
        c = compare(waited, squared, QUARTER, k)
        a, b = (float(np.sqrt(c[x] / len(QUARTER))) for x in ("waited", "squared"))
        if b > a + more + 1e-9:
            out.append(f"the {k} of the quarter turns is larger by {b - a:.2f} degrees (root mean square)")
    return out


def word(flown: dict, waited: dict, squared: dict) -> dict:
    gone = [f"{t} {n}" for n, v in (("waited", waited), ("squared", squared)) for t in TURNS if len(v.get(t, [])) != N or not all(x.get("counts") for x in v[t])]
    gone += [f"{t} flown" for t in TURNS if not (flown.get(t) or {}).get("counts")]
    gone += [f"{t} {n}: {x['broke']}" for n, v in (("waited", waited), ("flown", {t: [x] for t, x in flown.items()})) for t, l in v.items() for x in l if x.get("broke")]
    if gone:
        return {"word": "NOT DECIDED", "why": gone}
    if (h := harm(waited, squared)):
        return {"word": "SQUARING DOES HARM", "why": h}
    c = {g: compare(waited, squared, T) for g, T in GROUPS.items()}
    say = lambda g: f"{g}: squared drift {c[g]['share']:.2f} of what waiting gives, chance {c[g]['chance']:.4f}"        # noqa: E731
    helps = lambda g, p: c[g]["share"] <= SHARE + 1e-9 and c[g]["chance"] <= p + 1e-12                                   # noqa: E731
    w = "SQUARING HELPS" if helps("all half turns", P_ALL) else "SQUARING HELPS AT +Y" if helps("half turns at +y", P_SIDE) else "NOT SHOWN"
    return {"word": w, "why": [say(g) for g in GROUPS]}


def unrest(v: dict, k: str) -> float:
    """How much the repeats of one turn differ among themselves (pooled standard deviation)."""
    return float(np.sqrt(np.mean([np.var([x[k] for x in l], ddof=1) for l in v.values()])))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, type=Path)
    out = ap.parse_args().out
    if not (out / "ENDED").is_file() or (out / "REPORT.json").exists():
        print("REFUSED: not ended, or already read")
        return 2
    gone = [j for j in PLAN["jobs"] if not (out / j / "main_line.json").is_file()]
    if gone:
        rep = {"word": "NOT DECIDED", "why": [f"not flown to the end, or not equal to the record: {', '.join(gone)}. No sealed file was opened"]}
    else:
        get = lambda t, c: D78R.one(out / t.split()[0], f"SEALED_{t.split()[1]}__{c}")        # noqa: E731
        flown = {t: get(t, "flown") for t in TURNS}
        waited, squared = ({t: [get(t, f"{kind}_{i}") for i in range(N)] for t in TURNS} for kind in ("waited", "squared"))
        rep = word(flown, waited, squared)
        if rep["word"] != "NOT DECIDED":
            rep["groups"] = {g: {k: compare(waited, squared, T, k) for k in ("drift", "twist")} for g, T in GROUPS.items()}
            rep["unrest of the repeats"] = {k: {"waited": unrest(waited, k), "squared": unrest(squared, k)} for k in ("drift", "twist")}
        rep["turns"] = {t: {**TURNS[t], "flown": flown[t], "waited": waited[t], "squared": squared[t]} for t in TURNS}
        for t in TURNS:
            f = lambda l, k: " ".join(f"{x[k]:.2f}" if k in x else "--" for x in l)        # noqa: E731
            print(f"{t:11s} {TURNS[t]['side']} {TURNS[t]['move']:3s} drift: flown {f([flown[t]], 'drift')} | waited {f(waited[t], 'drift')} | squared {f(squared[t], 'drift')}   twist: {f([flown[t]], 'twist')} | {f(waited[t], 'twist')} | {f(squared[t], 'twist')}")
    rep["means"] = MEANS[rep["word"]]
    rep["ended"] = (out / "ENDED").read_text(encoding="utf-8").strip()
    F.write(out / "REPORT.json", (json.dumps(F.plain(rep), indent=1) + "\n").encode())
    print("WORD:", rep["word"], *map(str, rep["why"]), rep["means"], sep="\n  ")
    return 0


if __name__ == "__main__":
    sys.exit(main())
