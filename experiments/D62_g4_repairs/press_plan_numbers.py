"""D62, design version 3: hours, order of the tours, what the go-on rule would do, and P-233 beside the claim about side -y (PROPOSAL; UNSCORED; on paper; no MuJoCo; 2026-12-24).

  python -B press_plan_numbers.py ROOT READING        prints JSON
ROOT: a checkout with the records of D10, PR2 and PR3 (only read). READING: results/straight_cube_reading_2026-12-24.json of branch g5-plan-from-camera.
"""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import json  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p_first_numbers as N  # noqa: E402
import press_rule as P  # noqa: E402

# simulated seconds of one pressing with its rolls of the pads: 11 to 14 by adding up D57's phases (guess); seconds of computing per simulated second: 13.4 to 20.9 in PR2 and PR3, 10 to 14 in the straight-cube test
PRESS_S, SPEED = 14.0, 15.0
SETTINGS = ("s28158", "s28165")                     # each has turns on all three sides and only one half turn
PLACES = {"s28158": ("t4", "t6", "t8", "t12"), "s28165": ("t6", "t8", "t10")}
WHOLE = ("s28164", "s28169", "s28166", "s28154")      # whole tours with P before every turn; the first one before the test of the twist
FOLDER = {"PR2": "pilot_r2/run/results/PR2", "PR3": "pilot_r3/run/results/PR3"}


def times(root: Path, rows: list) -> dict:
    """Per one-layer tour of PR2 and PR3: whole length and, per turn, start of its first phase and end of TURN (simulated seconds)."""
    out = {}
    for rd, folder in FOLDER.items():
        for r in (x for x in rows if x["set"] == rd and x["hold"] == "c1"):
            t = f"s{str(r['tour']).lstrip('s')}"
            if t not in out:
                rec = json.loads((root / "experiments/E9_scored_g4" / folder / f"{t}.json").read_bytes())
                out[t] = {"round": rd, "length": rec["sim_time_s"], "hours": rec["wall_s"] / 3600, "pe": rec["phase_end_core_pose"], "turns": []}
            pe = out[t]["pe"]
            ph = list(pe)
            start = pe[ph[ph.index(f"TP_{r['tag']}") - 1]]["t"]
            out[t]["turns"].append({"tag": r["tag"], "side": r["side"], "half": r["q"] == 2, "start": start, "takes": pe[f"TURN_{r['tag']}"]["t"] - start, "deg": r["rot"], "seen": r["seen"]})
    return out


def branch_cost(t: dict) -> tuple:
    """Simulated seconds for one replay up to the last half turn, with a branch (pressing and turn) at every turn on the way; (seconds, half turns, quarter turns)."""
    halves = [i for i, x in enumerate(t["turns"]) if x["half"]]
    if not halves:
        return 0.0, 0, 0
    way = t["turns"][:halves[-1] + 1]
    end = way[-1]["start"] + way[-1]["takes"]
    return end + sum(PRESS_S + x["takes"] for x in way), len(halves), len(way) - len(halves)


def plan(T: dict) -> dict:
    test = {k: branch_cost(t) for k, t in T.items() if k not in SETTINGS and branch_cost(t)[1]}
    order = sorted(test, key=lambda k: (-test[k][1] / test[k][0], k))                     # most half turns per hour first; by the plan's length, not by any twist
    settings = 0.0
    for k in SETTINGS:
        L = [x for x in T[k]["turns"] if x["tag"] in PLACES[k]]
        settings += L[-1]["start"] + len(L) * len(P.CELLS) * PRESS_S
    whole = {k: T[k]["length"] + PRESS_S * len(T[k]["turns"]) for k in WHOLE}
    steps = {"1 settings": settings, "2 first whole tour": whole[WHOLE[0]], "3 twist, first six tours": sum(test[k][0] for k in order[:6]), "4 twist, the other tours": sum(test[k][0] for k in order[6:]),
             "5 three more whole tours": sum(whole[k] for k in WHOLE[1:])}
    hours = {k: {"usual": round(v * SPEED / 3600, 1), "slow machine": round(v * P.SLOW / 3600, 1)} for k, v in steps.items()}
    hours["together"] = {w: round(sum(steps.values()) * f / 3600, 1) for w, f in (("usual", SPEED), ("slow machine", P.SLOW))}
    pressings = {"settings, per cell": sum(map(len, PLACES.values())), "twist": sum(sum(test[k][1:]) for k in order), "whole tours": sum(len(T[k]["turns"]) for k in WHOLE)}
    n = pressings["twist"] + pressings["whole tours"]
    return {"order": [{"tour": k, "half_turns": test[k][1], "quarter_turns": test[k][2], "sides_of_half_turns": [x["side"] for x in T[k]["turns"] if x["half"]], "hours": round(test[k][0] * SPEED / 3600, 2)} for k in order],
            "hours": hours, "half_turns": {"first six": sum(test[k][1] for k in order[:6]), "all": sum(test[k][1] for k in order)}, "quarter_turns": sum(test[k][2] for k in order),
            "half_turns_by_side": {s: sum(x["side"] == s for k in order for x in T[k]["turns"] if x["half"]) for s in P.REACHED},
            "pressings_with_the_chosen_setting": pressings, "drop_rate_not_excluded_if_none_drops": round(3 / n, 3),
            "whole_tours": {k: {"half": sum(x["half"] for x in T[k]["turns"]), "sides": [x["side"] for x in T[k]["turns"]]} for k in WHOLE}}


def side_and_share(rows: list, reading: dict) -> dict:
    """P-233's turns with their side, and what P reaches of each. ``ASSUMPTION``: crookedness about one of A's axes twists the cube about the same axis (the fitted rule and the geometry of the roll say so)."""
    out, exact = {}, []
    for key, t in reading["turns"].items():
        tid, tag = key.split("_")
        r = next(x for x in rows if x["set"] == "PR2" and str(x["tour"]).lstrip("s") == tid[1:] and x["tag"] == tag)
        rec, push, part = (np.array(v) for v in (t["twist"]["control"], t["fit"]["push"], t["fit"]["crooked_part"]))
        away = np.where(np.isin(range(3), P.REACHED[r["side"]]), part, 0.0)
        if r["q"] == 2:
            exact.append((r["side"], t["fit"]["share"], float(away @ rec / (rec @ rec))))
        out[key] = {"move": r["move"], "side": r["side"], "half": r["q"] == 2, "record_deg": round(float(np.linalg.norm(rec)), 2), "crooked_about_x_y_z": r["in_A"].round(2).tolist(),
                    "straight_copy_deg": round(float(np.linalg.norm(t["twist"]["c5_sq"])), 2), "share": round(t["fit"]["share"], 2), "share_that_P_reaches": round(float(away @ rec / (rec @ rec)), 2),
                    "expected_with_P_deg": round(float(np.linalg.norm(push + part - away)), 2)}
    for i, k in ((1, "share"), (2, "share_that_P_reaches")):
        out.setdefault("half_turns_mean_share", {})[k] = round(float(np.mean([e[i] for e in exact])), 2)
        out.setdefault("part_of_the_share_from_side_-y", {})[k] = round(sum(e[i] for e in exact if e[0] == "-y") / sum(e[i] for e in exact), 2)
    return out


def with_p(v: np.ndarray, share: float, sigma: float, rng) -> np.ndarray:
    """The twist with P, from the same start. If push and crooked part are independent and equally spread about x and y, then for a known twist v the push is (1 - share) v plus a scatter; its mean square is
    (1 - share) times today's."""
    return (1 - share) * v + np.array([*rng.normal(0, np.sqrt(share * (1 - share)) * sigma, 2), 0.0])


def shuffled(v: np.ndarray, u: float, sigma: float, rng) -> np.ndarray:
    """P changes every twist but makes none smaller in the mean."""
    return (1 - u) * v + np.array([*rng.normal(0, np.sqrt(u * (2 - u)) * sigma, 2), 0.0])


def play(T: dict, order: list, draws: int = 1000, seed: int = 886011) -> dict:
    """How often the rule says what: tours drawn anew from the planned ones, look after six, then after all."""
    rng, out = np.random.default_rng(seed), {}
    V = {k: [x["seen"] for x in T[k]["turns"] if x["half"]] for k in order}
    sigma = float(np.sqrt(np.mean([v[:2] @ v[:2] for t in V.values() for v in t]) / 2))
    cases = {f"P removes {s:g}": (lambda v, s=s: with_p(v, s, sigma, rng)) for s in (0.0, 0.1, 0.18, 0.25, 0.3, 0.4, 0.5)}
    cases["P only shuffles"] = lambda v: shuffled(v, 0.5, sigma, rng)
    for name, f in cases.items():
        n, early = dict.fromkeys(("HELPS ENOUGH", "NOT DECIDED", "GIVE UP", "STOP"), 0), 0
        for _ in range(draws):
            pairs = [[(float(np.linalg.norm(v)), float(np.linalg.norm(f(v)))) for v in V[order[i]]] for i in rng.integers(0, len(order), len(order))]
            stop = lambda q: ["turn"] if max(b for t in q for _, b in t) > P.TURN_MAX else []  # noqa: E731
            w = P.verdict(pairs[:6], [], stop(pairs[:6]), False, 400)["word"]
            if w == "NOT DECIDED":
                w = P.verdict(pairs, [], stop(pairs), True, 400)["word"]
            else:
                early += 1
            n[w] += 1
        out[name] = {**{k: round(100 * v / draws) for k, v in n.items()}, "ended after six tours": round(100 * early / draws)}
    out["scatter_of_the_single_share_the_model_expects_at_0.53"] = round(float(np.sqrt(0.53 * 0.47) * sigma / 1.49), 2)
    return out


def main() -> None:
    root, reading = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_bytes())
    rows = N.C.turns(root)
    T = times(root, rows)
    p = plan(T)
    print(json.dumps({"P-233": side_and_share(rows, reading), "plan": p, "rule_percent": play(T, [x["tour"] for x in p["order"]])}, indent=1))


if __name__ == "__main__":
    main()
