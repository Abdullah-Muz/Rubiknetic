"""Which stored plans hold a handoff pair or a carry that the table of the aiming (aim_numbers.json) does not know, and does an angle depend on it?

Asks G4's own reckoning (aim_check.expected) and writes down what it looks up in vain. "Depends": the angles change if the missing entry is 0.1 degrees
in every direction instead of zero. Reading only, no planner, no simulation.
Usage: python -B experiments/D69_g6_after_round4/unknown_steps.py"""
import collections
import copy
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "src"), str(REPO / "experiments" / "D49_g6_offline")]
import d49_readonly as RO  # noqa: E402
import g6_verdict as V  # noqa: E402

A = RO.aim_check()
TABLES = {"added_by_a_pair": "handoff pair", "added_by_a_carry": "carry"}


def look(plan: dict) -> tuple[list, list]:
    """(steps that are not in the table, those of them on which an angle depends)."""
    N, unknown = A.fixed_numbers(), []
    for t, kind in TABLES.items():
        N[t] = V._Noting(N[t], kind, unknown)
    angles, matters = A.expected(plan, N), []
    for t, kind in TABLES.items():
        for x in unknown:
            if x.startswith(kind + " "):
                M = copy.deepcopy(A.fixed_numbers())
                M[t][x[len(kind) + 1:]] = [0.1, 0.1, 0.1]
                if A.expected(plan, M) != angles:
                    matters.append(x)
    return unknown, matters


if __name__ == "__main__":
    c = collections.defaultdict(lambda: [0, 0, 0])
    for f in sorted((REPO / "experiments/D28_g4_planner/results/compiled").glob("*/seq_*.json")):
        p = json.loads(f.read_text(encoding="utf-8"))
        if p.get("fail") is None and p.get("ops"):
            u, m = look(p)
            for k in (f.parent.name, "all"):
                c[k] = [a + b for a, b in zip(c[k], (1, bool(u), bool(m)))]
    print("folder: plans, with a step the table does not know, with an angle that depends on it")
    for k, v in c.items():
        print(f"{k}: {v[0]}, {v[1]}, {v[2]}")
