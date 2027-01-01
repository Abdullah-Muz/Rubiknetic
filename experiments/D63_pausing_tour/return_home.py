"""D63, W-14: a plan whose last operation leaves the cube in arm A's START grasp, turned as at the start (PROPOSAL; UNSCORED; offline; 2026-12-24). No MuJoCo; no G4 file changed.

``HomePlanner().plan(moves)``: G4's planner (D28 ``planner.py``, reached through D59's adapter, both unchanged) looks for the cheapest way to make the turns and does not care where it
ends (planner.py line 72, 85). Here the same states, neighbours, costs and allowed steps are searched, but the goal is "all turns made AND the state of the start". With ``unrolled``
arm B's last joint must also be back: it rolls 90 degrees each time its pads change between y and z and only a turn undoes it, so the second plan would otherwise begin with a joint that
the compiler and D61's limit of 180 degrees do not know about. Steps come out in the same layout, so that ``compile.py`` could take them.

  python -B return_home.py [N]      made-up sequences of three turns (development draws): how much longer does the hidden part of a G5 tour become?  prints JSON
"""
from __future__ import annotations

import heapq
import json
import sys
from collections import Counter
from pathlib import Path

if __name__ == "__main__":
    sys.modules["mujoco"] = None
    sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
for p in (HERE.parent / "D59_g5_closed_loop",):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from planner_adapter import FrozenPlanner  # noqa: E402


def same_state(a, b) -> bool:
    return tuple(a) == tuple(b)


def begins_unaimed(steps: list) -> bool:
    """Is the first turn a half turn without a receive of arm A directly before it in these steps?"""
    n = next((n for n, s in enumerate(steps) if s["kind"] == "turn"), None)
    return n is not None and str(steps[n]["move"]).endswith("2") and not (n and steps[n - 1]["kind"] == "handoff" and steps[n - 1]["edge"][3] == "A")


class HomePlanner:
    def __init__(self, frozen: FrozenPlanner | None = None):
        self.f = frozen or FrozenPlanner()
        self.PL, self.GR = self.f._mod, self.f._mod.GR
        self.home = self.f._start

    def plan(self, moves: list, home: bool = True, unrolled: bool = False, aimed: bool = False) -> dict | None:
        """Least cost over the allowed steps; ``home=False`` is G4's own goal (for the comparison).

        ``aimed`` (M3, 2027-01-01; PROPOSAL, off as delivered, not decided and never run with the real graph): for a plan that comes out of a pause. If its first turn is a half turn, it must follow directly on
        a receive of arm A that belongs to THIS plan, so that the hand can be turned for it. Every other plan is the one without the rule, step for step."""
        got = self._search(moves, home, unrolled, False)
        return self._search(moves, home, unrolled, True) if aimed and got and begins_unaimed(got["steps"]) else got

    def _search(self, moves: list, home: bool, unrolled: bool, aimed: bool) -> dict | None:
        B, G, n = self.f._B, self.f._G, len(moves)
        first = (self.home, 0, "y", 0) + ((False,) if aimed else ())      # planner state, turns made, arm B's pads, its roll in degrees; with the rule also: arm A has just received
        dist, prev, todo, k = {first: 0}, {}, [(0, 0, first)], 0
        while todo:
            c, _, node = heapq.heappop(todo)
            if c > dist[node]:
                continue
            s, i, pads, roll = node[:4]
            if i == n and (not home or (same_state(s, self.home) and not (unrolled and roll))):
                steps = self.PL._steps(B, prev, node)
                kinds = Counter(x["kind"] for x in steps)
                return {"cost": (kinds["handoff"], kinds["reorient"]), "steps": steps}
            f, t = self.GR.turnable(B, G, s)
            nxt = []
            if i < n and f == moves[i].face and (moves[i].quarter_turns != 2 or t["half_ok"]) and not (aimed and i == 0 and moves[0].quarter_turns == 2 and not node[4]):
                nxt.append((0, ("turn", (moves[i], t)), (s, i + 1, "y", 0)))
            for w, how, s2 in self.GR.neighbours(B, G, s):
                axis = how[1]["recv_grasp"][-1] if how[0] == "handoff" and how[1]["receiver"] == "B" else pads
                nxt.append((w, how, (s2, i, axis, roll + 90 * (axis != pads) if unrolled else 0)))
            for w, how, new in nxt:
                if aimed:
                    new += (new[1] == 0 and how[0] == "handoff" and how[1]["receiver"] == "A",)
                if new[3] <= 180 and self.PL.edge_key(B, s, how, new[0]) in self.f.allowed and c + w < dist.get(new, 1 << 60):
                    dist[new], prev[new], k = c + w, (node, how), k + 1
                    heapq.heappush(todo, (c + w, k, new))
        return None


def rolls_at_the_end(steps: list) -> int:
    """How far arm B's last joint is rolled at the end (degrees): it rolls 90 each time its pads change between y and z, and only a turn undoes it (D61 arm_moves.rolls_of_b)."""
    pads, rolled = "y", 0
    for s in steps:
        e = s["edge"]
        if s["kind"] == "reorient" or (s["kind"] == "handoff" and e[1] != "A"):
            continue
        axis = "y" if s["kind"] == "turn" else e[4][-1]
        rolled += 90 * (axis != pads)
        pads = axis
        if s["kind"] == "turn":
            rolled = 0
    return rolled


def main() -> None:
    from rubiknetic.cube_logic import random_scramble
    P, n = HomePlanner(), int(sys.argv[1]) if len(sys.argv) > 1 else 60
    out = {"sequences": n, "seeds": [886000, 886000 + n - 1], "turns": 3}
    goals = {"G4's goal (anywhere)": {"home": False}, "start grasp": {}, "start grasp, arm B unrolled": {"unrolled": True}}
    for name, kw in goals.items():
        rows = []
        for seed in range(886000, 886000 + n):
            m = random_scramble(3, seed)
            p = P.plan(m, **kw)
            if not kw.get("home", True):
                assert tuple(P.f.plan(m, list(P.f.starts)[0])["cost"]) == p["cost"]          # the same cost as G4's planner
            rows.append(p)
        ok = [p for p in rows if p]
        out[name] = {"found": len(ok), "operations_mean": round(sum(len(p["steps"]) for p in ok) / len(ok), 1), "operations_most": max(len(p["steps"]) for p in ok),
                     "handoffs_mean": round(sum(p["cost"][0] for p in ok) / len(ok), 1), "carries_mean": round(sum(p["cost"][1] for p in ok) / len(ok), 1),
                     "arm_B_roll_at_the_end_deg": {str(k): v for k, v in sorted(Counter(rolls_at_the_end(p["steps"]) for p in ok).items())}}
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
