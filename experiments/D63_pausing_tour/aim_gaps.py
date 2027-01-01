"""D63, M1: which hand-over pairs and carries of a plan the aiming rule has no number for (PROPOSAL; UNSCORED; 2027-01-01). No MuJoCo.

G4's ``aim.py`` counts a pair or a carry that is not in ``aim_numbers.json`` as zero and says nothing. That is G4's registered rule and stays as it is. After a pause, though, a plan comes in that nobody has
looked at, so the pause writes the gaps into its own entry (``pause.Pause.resume``, field ``angle_table``). The names are made by ``aim.py``'s own functions, so they are exactly those it looks for.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np

_spec = importlib.util.spec_from_file_location("d63_ro_aim", Path(__file__).resolve().parents[1] / "D28_g4_planner" / "aim.py")
AIM = importlib.util.module_from_spec(_spec)                 # G4's file, unchanged, under a name of its own
_spec.loader.exec_module(AIM)


def gaps(ops: list) -> dict:
    """``ops``: the whole list of the tour, pauses included; "op" is the place in it, as everywhere in the record. Every unknown one is counted as zero by the rule."""
    N, real = AIM.numbers(), [(i, o) for i, o in enumerate(ops) if o["op"] != "pause"]
    out, given, k = {"pairs": 0, "carries": 0, "unknown_pairs": [], "unknown_carries": []}, None, 0
    for (W, W1), (i, o) in zip(AIM._hands([o for _, o in real], np.array(N["start_direction_of_the_hand"])), real):
        k += o["op"] in ("a_receive", "b_receive")
        if o["op"] == "b_receive":
            given = AIM._grasp(o)
        elif o["op"] == "a_receive":
            name = f"{given} > {AIM._grasp(o)}"
            out["pairs"] += 1
            if name not in N["added_by_a_pair"]:
                out["unknown_pairs"].append({"op": i, "receive": k, "pair": name})
        elif o["op"] == "carry":
            name = f"{AIM._direction(W)} > {AIM._direction(W1)}"
            out["carries"] += 1
            if name not in N["added_by_a_carry"]:
                out["unknown_carries"].append({"op": i, "carry": name})
    return out


def note(ops: list) -> dict:
    """For the record. It must never end a tour: what goes wrong here is written down instead."""
    try:
        return gaps(ops)
    except Exception as e:  # noqa: BLE001
        return {"not_worked_out": f"{type(e).__name__}: {e}"[:300]}
