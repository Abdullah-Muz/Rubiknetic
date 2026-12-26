"""D62, aiming step 3 (P-260, page DESIGN_AIM_V3.md): from a compiled plan to the angles, the simulated seconds and the one file that fixes everything before the first flight (DEVELOPMENT; UNSCORED). It needs no MuJoCo; it does not block it either, because replay_aim_tours.py uses it.

Arm A receives the cube with a small angle worked out beforehand. The angle comes from fixed numbers that were taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot;
it is meant to make the twist during a half turn smaller, it does not make the cube lie straighter.

  python -B aim3_table.py check --code CODE        aim3_fixed.json made again from the plans: the same or not

The fixed numbers (aim_table.json) and the rule (aim_table.reckon) are used as they are. The tours' numbers are used directly: plan seq_887101.json, moves random_scramble(6, 887101).
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import aim_table as T
import numpy as np

HERE = Path(__file__).resolve().parent
PLAN, FIXED, PLANS = HERE / "aim3_plan.json", HERE / "aim3_fixed.json", HERE / "aim3_plans"
NUMBERS = "d14ab6f510b64d9457d776e17e69722420a32056693cea5c72175dda0bf036f3"                     # aim_table.json, as reviewed for steps 1 and 2


def plan() -> dict:
    return json.loads(PLAN.read_bytes())


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def moves(number: int) -> str:
    sys.path.insert(0, str(HERE.parents[1] / "src"))
    from rubiknetic.cube_logic.scramble import random_scramble
    return " ".join(map(str, random_scramble(plan()["compiler"]["length"], number)))


def fits(number: int) -> bool:
    return sum(m.endswith("2") for m in moves(number).split()) >= plan()["half_turns_at_least"]


def numbers() -> dict:
    data = T.TABLE.read_bytes()
    if sha(data) != NUMBERS:
        raise ValueError("aim_table.json is not the reviewed one")
    return json.loads(data)["fixed_numbers"]


class NotCovered(ValueError):
    """The page does not say what to do; nothing is decided here."""


def rows(p: dict, number: int, N: dict | None = None) -> list:
    """The half turns that count, with their angle: every half turn with a receive of arm A before it."""
    out = []
    for tag, r in T.reckon(p["ops"], N or numbers()).items():
        if r.get("carry_after"):
            raise NotCovered(f"{number} {tag}: a carry lies between the receive and the half turn")
        if any(x["receive"] == r["receive"] for x in out):
            raise NotCovered(f"{number} {tag}: a second half turn in the same grip")
        out.append({"tour": number, "tag": tag, "move": r["move"], "side": r["side"], "receive": r["receive"], "hand_deg": [round(float(x), 4) for x in r["hand"]], "without_limit_deg": round(r["without_limit"], 4)})
    return out


# ---- simulated seconds from the plan alone (constants: phases of the 18 one-layer tours, equal in all of them; tested against their records) ----------------------------------------------
TRANSIT, B_PATH = 0.8, 0.6                                                                        # rad/s, seq_tour.py
RECEIVE_A = 2.4 + 4.9 + 1.908 + 0.5 + 3.94 + 1.3 + 1.0                                            # Z, R1 to R6
RECEIVE_B = 2.4 + 1.3 + 2.0 + 1.908 + 0.63 + 3.929 + 1.3 + 1.0                                    # Z, P1, H1 to H6; H3 is the mean
ROLL, START = 2.0, 6.9                                                                           # arm B turns its fingers by 90 degrees, always the same way round; time before the first phase


def _path(W, rate: float) -> float:
    W = np.asarray(W, float)
    return float(sum(max(0.3, np.abs(b - a).max() / rate) for a, b in zip(W[:-1], W[1:])))


def seconds(p: dict) -> dict:
    """{"tour": main line from start to end (the simulation's clock), "copies": {half turn: from after arm A's way to the receive until after the next handoff}}."""
    t, k, pads, quarters, at, ends, tags = START + 0.5, 0, "y", 0, {}, {}, {}
    ops = p["ops"]
    for i, o in enumerate(ops):
        ch = (o.get("plan") or {}).get("chosen") or {}
        if o["op"] == "a_receive":
            k += 1
            way = 0.3 + _path(ch["waypoints"], TRANSIT) + 0.5
            t += 2.4 + way
            at[k] = t
            t += RECEIVE_A - 2.4
        elif o["op"] == "b_receive":
            k += 1
            quarters += o["pad_axis"] != pads
            t += RECEIVE_B + ROLL * (o["pad_axis"] != pads)
            pads = o["pad_axis"]
        elif o["op"] == "carry":
            t += 1.8 + 6.994 + 1.8 * (i + 1 < len(ops) and ops[i + 1]["op"] != "b_receive")
        else:
            tag = f"t{k}"
            while tag in tags:
                tag += "+"
            tags[tag] = k
            turn = 4.808 + o["move"].endswith("2")
            quarters += pads != "y"
            roll = ROLL * (pads != "y")
            pads = "y"
            if o["side"] == "+x":
                t += 2.4 + 1.3 + roll + 2.0 + turn + 1.3
                quarters = 0                                                                      # the turn itself ends with the last joint where it was at the start of the tour
            else:
                way = _path(ch["waypoints"], B_PATH)
                t += 2.4 + roll + max(0.3, quarters * np.pi / 2 / B_PATH) + way + 0.5 + 2.5 + turn + 1.5 + 0.3 + way + 0.5
                quarters = 0                                                                      # its last joint is back where the plan has it
        ends[k] = t
    return {"tour": t + 5.0, "copies": {tag: ends.get(q + 1, t + 5.0) - at[q] for tag, q in tags.items() if q in at}}


# ---- the static gate of round 2 and 3 --------------------------------------------------------------------------------------------------------------------------------------------------
def gate(code: Path, number: int, p: dict) -> list[str]:
    """Round 3's own check of a compiled plan (check_plans.py), with this number in place of seed + 500000."""
    sys.path.insert(0, str(code / "src"))
    spec = importlib.util.spec_from_file_location("g4_check_plans", code / "experiments/E9_scored_g4/pilot_r2/check_plans.py")
    G = importlib.util.module_from_spec(spec)
    sys.modules["g4_check_plans"] = G
    spec.loader.exec_module(G)
    c = plan()["compiler"]
    old = sorted(G.D10_PLANS.glob("seq_*.json"))
    q = G.start_postures(old)
    if len(q) != 1:
        return ["arm A's start is not the same in all old plans"]
    a = argparse.Namespace(allowed_tag=c["allowed_tag"], gate_mm=c["carry_stand_gate_mm"], tol=0.2)
    return G.check_plan(p, number, next(iter(q)), a, G.excluded_edges(c["exclude_ranks"]))["gates_failed"]


# ---- the one file ----------------------------------------------------------------------------------------------------------------------------------------------------------------------
def next_after(used: list) -> int:
    P = plan()
    n = max([P["next_number"] - 1, *used]) + 1
    while not fits(n):
        n += 1
    if n > P["last_number"]:
        raise NotCovered("no numbers are left")
    return n


def make(plans: Path, gaps: dict, history: list) -> dict:
    """``history``: per place in the list of ten the numbers tried, the last one stays; every other one with its reason. ``gaps``: number -> result of the reach and gap check."""
    P, tours, table = plan(), [], []
    for place in history:
        n = place[-1]["number"]
        data = (plans / f"seq_{n}.json").read_bytes()
        p = json.loads(data)
        R, s, g = rows(p, n), seconds(p), gaps[n]
        if not g["ok"] or sorted(g["least_mm"]) != sorted(r["tag"] for r in R) or min([99.0, *g["least_mm"].values()]) < P["gap_at_least_mm"]:
            raise ValueError(f"{n}: reach or gap")
        tours.append({"number": n, "moves": moves(n), "plan_sha256": sha(data.replace(b"\r\n", b"\n")), "seconds": round(s["tour"], 1), "seconds_copies": {r["tag"]: round(s["copies"][r["tag"]], 1) for r in R}, "least_gap_mm": g["least_mm"]})
        table += R
    return {"what": "Aiming step 3: ten tours, their angles and simulated seconds, fixed before the first flight. " + json.loads(T.TABLE.read_bytes())["what"], "row": P["row"], "page": "DESIGN_AIM_V3.md", "fixed_numbers_sha256": NUMBERS, "limit_deg": T.LIMIT,
            "tours": tours, "replaced": [{"number": x["number"], "why": x["why"], "by": place[i + 1]["number"]} for place in history for i, x in enumerate(place[:-1])], "rows": table}


def as_bytes(x: dict) -> bytes:
    return (json.dumps(x, indent=1) + "\n").encode()


def same_again(code: Path) -> list[str]:
    """What does not fit between the fixed file, the plans on disk and the rule."""
    fixed, plans = FIXED, PLANS
    if not fixed.is_file():
        return ["aim3_fixed.json is missing: the plans are not made yet"]
    f, bad = json.loads(fixed.read_bytes()), []
    listed, tried, places = plan()["tours"], [], [t["number"] for t in f["tours"]]
    back = {r["by"]: r["number"] for r in f["replaced"]}
    for n, first in zip(places, listed):
        while n in back:
            tried.append(n)
            n = back[n]
        if n != first:
            bad.append(f"{first}: not in its place")
    if len(places) != len(listed) or sorted(tried) != tried_in_order(len(tried)):
        bad.append("the replacements are not the next numbers")
    table = []
    for t in f["tours"]:
        n, file = t["number"], plans / f"seq_{t['number']}.json"
        if not file.is_file() or sha(file.read_bytes().replace(b"\r\n", b"\n")) != t["plan_sha256"]:
            bad.append(f"{n}: the plan is missing or changed")
            continue
        p = json.loads(file.read_bytes())
        s = seconds(p)
        R = rows(p, n)
        table += R
        if t["moves"] != moves(n) or gate(code, n, p):
            bad.append(f"{n}: moves or round 3's gate")
        if abs(s["tour"] - t["seconds"]) > 0.06 or any(abs(s["copies"][r["tag"]] - t["seconds_copies"].get(r["tag"], -1)) > 0.06 for r in R):
            bad.append(f"{n}: seconds")
        if sorted(t["least_gap_mm"]) != sorted(r["tag"] for r in R) or min([99.0, *t["least_gap_mm"].values()]) < plan()["gap_at_least_mm"]:
            bad.append(f"{n}: gaps")
    if not bad and table != f["rows"]:
        bad.append("the angles are not what the rule gives")
    return bad


def tried_in_order(count: int) -> list:
    out = []
    for _ in range(count):
        out.append(next_after(out))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["check"])
    ap.add_argument("--code", type=Path, required=True)
    a = ap.parse_args()
    bad = same_again(a.code)
    print("the same" if not bad else "NOT THE SAME:\n  " + "\n  ".join(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
