"""Offline study for the two step limits of ``rubiknetic.g6.reading_solver`` (choice K; DEVELOPMENT, UNSCORED; symbolic only, no MuJoCo).

Draws: only the development block 885000-885999, checked with ``seed_audit.py`` before the first use (results/reading_solver_seed_audit_*.json).

Parts, one file of JSON lines each; a part is run in slices, ends after ``--seconds`` with a whole state, and goes on where it stopped:
  uniform   885100-885299  states drawn uniformly from all possible cubes; the rule with the PROPOSED limits, on states not used to choose them
  walk10    885400-885599  ten random turns; the same rule and limits
  walks     885600-885699  1 to 20 random turns; the same rule and limits
  six       885000-885059  uniform states; all six directions are searched, 500000 steps each. The first proposal was read off this part and walk10; its rows
                           do not depend on the limits and stand unchanged in the second study
  (tests:   885900-885999)

The study knows how a state was made; the solver gets the state and the limits. Every solution is checked with the geometric cube model
(``check``). Time is noted for information only; no result depends on it.

Usage (WSL, worktree root, PYTHONPATH=src): python -B experiments/D49_g6_offline/reading_solver_study.py run uniform --dir DIR
                                            python -B experiments/D49_g6_offline/reading_solver_study.py report --dir DIR --out FILE.json
"""
from __future__ import annotations

import argparse
import json
import resource
import sys
import time
from pathlib import Path

from rubiknetic.cube_logic import GeometricCube, geometric_to_cubie, invert, parse, random_scramble
from rubiknetic.g6 import reading_solver as RS
from rubiknetic.g6.cube import geometric_after, uniform_random_state

SHORT, LONG = 10_000_000, 12_000_000   # the PROPOSED limits since the review (READING_SOLVER_2026-12-24.md section 2); not registered. The first study used
#                                        3_000_000 and 6_000_000 (results/reading_solver_study_2026-12-24_SUPERSEDED.json)
SIX_SHARE = 500_000                    # steps per direction in part `six`
PARTS = {"uniform": (885100, 885299), "walk10": (885400, 885599), "walks": (885600, 885699), "six": (885000, 885059)}


def made(part: str, draw: int):
    """(state, the turns that made it or None)."""
    if part in ("uniform", "six"):
        return uniform_random_state(draw), None
    turns = random_scramble(10 if part == "walk10" else 1 + draw % 20, draw)
    return geometric_to_cubie(geometric_after(turns)), turns


def check(state, solution: str, turns=None) -> bool:
    """Independent check in the geometric model (integer positions and rotations of 26 pieces, no solver table): the turns that undo the solution,
    made on a solved cube, give the state that was read; if the turns that made the state are known, the solution also solves that cube."""
    sol = parse(solution)
    ok = geometric_to_cubie(GeometricCube().apply_all(invert(sol))) == state and len(sol) <= RS.LONG_TURNS
    return ok and (turns is None or geometric_after(turns).apply_all(sol).is_solved())


def run(part: str, folder: Path, seconds: float) -> None:
    lo, hi = PARTS[part]
    path = folder / f"{part}.jsonl"
    done = {json.loads(s)["draw"] for s in path.read_text().splitlines()} if path.exists() else set()
    RS.tables()
    t0 = time.perf_counter()
    with path.open("a") as f:
        for draw in range(lo, hi + 1):
            if draw in done:
                continue
            if time.perf_counter() - t0 > seconds:
                break
            state, turns = made(part, draw)
            t = time.perf_counter()
            if part == "six":
                row = {"directions": []}
                for d in range(RS.DIRECTIONS):
                    moves, used = RS._in_direction(state, d, SIX_SHARE)
                    sol = None if moves is None else " ".join(map(str, moves))
                    if sol is not None and not check(state, sol):
                        raise SystemExit(f"wrong solution at {draw}, direction {d}")
                    row["directions"].append([None if moves is None else len(moves), used])
            else:
                row = RS.solve_reading(state, SHORT, LONG).to_record()
                if row["solution"] is not None and not check(state, row["solution"], turns):
                    raise SystemExit(f"wrong solution at {draw}")
                if turns is not None:
                    row["turns_made"] = len(turns)
            f.write(json.dumps({"draw": draw, **row, "seconds": round(time.perf_counter() - t, 3)}) + "\n")
            f.flush()
            done.add(draw)
    print(part, len(done), "of", hi - lo + 1, round(time.perf_counter() - t0), "s", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024, "MB")


def spread(v: list) -> dict:
    v = sorted(v)
    at = lambda q: v[min(len(v) - 1, int(q * len(v)))]  # noqa: E731
    return {"n": len(v), "median": at(.5), "p95": at(.95), "p99": at(.99), "max": v[-1]} if v else {"n": 0}


def hist(v: list) -> dict:
    return {str(k): v.count(k) for k in sorted(set(v))}


def report(folder: Path) -> dict:
    out = {"label": "DEVELOPMENT, UNSCORED; offline, symbolic only", "proposed_limits": [SHORT, LONG], "six_share": SIX_SHARE, "turns": [RS.SHORT_TURNS, RS.LONG_TURNS]}
    for part, (lo, hi) in PARTS.items():
        rows = [json.loads(s) for s in (folder / f"{part}.jsonl").read_text().splitlines()]
        if [r["draw"] for r in rows] != list(range(lo, hi + 1)):
            raise SystemExit(f"{part} is not complete")
        if part == "six":
            hit = [[d[1] if d[0] is not None else None for d in r["directions"]] for r in rows]
            shares = [25_000, 50_000, 100_000, 200_000, 300_000, 400_000, 500_000]
            out[part] = {"states": len(rows), "directions_that_solve": hist([sum(x is not None for x in h) for h in hit]),
                         "states_without_solution_by_share": {str(q): {"one_direction": sum(h[0] is None or h[0] > q for h in hit),
                                                                       "six_directions": sum(all(x is None or x > q for x in h) for h in hit)} for q in shares},
                         "best_direction_steps": spread([min(x for x in h if x is not None) for h in hit if any(x is not None for x in h)])}
        else:
            good = [r for r in rows if r["solution"] is not None]
            out[part] = {"states": len(rows), "without_solution": len(rows) - len(good), "lengths": hist([r["length"] for r in good]),
                         "found_by_first_search": sum(r["direction"] is None for r in good),
                         "directions": hist([r["direction"] for r in good if r["direction"] is not None]),
                         "first_search_limit_reached": sum(r["short_limit_reached"] for r in rows),
                         "first_search_steps_when_it_found": spread([r["short_steps"] for r in good if r["direction"] is None]),
                         "first_search_steps_when_it_looked_everywhere": spread([r["short_steps"] for r in rows if r["direction"] is not None or r["solution"] is None]),
                         "all_steps": spread([r["steps"] for r in rows]),
                         "steps_of_the_direction_that_found": spread([r["long_steps"] - r["direction"] * (LONG // RS.DIRECTIONS) for r in good if r["direction"] is not None])}
            if part == "walks":
                out[part]["longer_than_the_turns_made"] = sum(r["length"] > r["turns_made"] for r in good)
                out[part]["made_with_at_most_10_turns"] = [sum(r["turns_made"] <= 10 for r in rows), sum(r["turns_made"] <= 10 and r["direction"] is None and r["solution"] is not None for r in rows)]
        out[part]["seconds_information_only"] = spread([r["seconds"] for r in rows])
        out[part]["rows"] = rows
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("run", "report"))
    ap.add_argument("part", nargs="?", choices=tuple(PARTS))
    ap.add_argument("--dir", type=Path, required=True)
    ap.add_argument("--seconds", type=float, default=110)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    if a.what == "run":
        run(a.part, a.dir, a.seconds)
        return 0
    r = report(a.dir)
    with a.out.open("x") as f:
        f.write(json.dumps(r, separators=(",", ":")).replace('{"draw"', '\n{"draw"') + "\n")
    print(json.dumps({k: {x: y for x, y in v.items() if x != "rows"} if isinstance(v, dict) else v for k, v in r.items()}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
