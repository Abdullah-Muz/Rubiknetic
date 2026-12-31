"""Written down during every turn, read by nothing in the robot (P-277; asked for by D66, RCA_G4.md section 10 item 1).

THIS READS THE SIMULATION'S TRUTH (the cube's pose). It belongs to the audit, like seq_tour's phase_end_core_pose. seq_tour hands the finished step function in and gets one back that does the same steps and, between them, copies poses into
``places``. It returns nothing to the controller, changes no value of the simulation and calls no function of it. No control function may name ``places`` or this module (tests/test_g4_round4.py).

Per turn (name of the phase) up to eleven moments: "before the grip" (end of TA), "gripped" (the last state before the roll), every 22.5 degrees of the commanded roll, "before opening" (the last state before arm B's fingers open). A quarter
turn's quarter, half and three quarters are the moments at 22.5, 45 and 67.5; a half turn's 45, 90 and 135. Each: time; the cube in arm A's hand (R, p in mm); arm B's roll axis (its approach) in arm A's hand; arm B's roll as commanded since
the grip, in degrees.
"""
from __future__ import annotations

import numpy as np

EVERY_DEG = 22.5


def moment(h, arm, rolled_deg: float) -> dict:
    p, R = h.rel(arm.baseA)
    A, B = (h.d.xmat[b].reshape(3, 3) for b in (arm.baseA, arm.bodyB))
    return {"t": float(h.d.time), "cube_R": [[float(x) for x in r] for r in R], "cube_p_mm": [float(x) * 1e3 for x in p], "axis_B": [float(x) for x in A.T @ B[:, 2]], "rolled_deg": rolled_deg}


def with_log(h, arm, step, places: dict):
    """``step`` with the log around it."""
    now = {"turn": None}

    def rolled() -> float:
        return abs(float(np.degrees(arm.roll_cmd() - now["from"])))

    def logged(n: int = 1) -> None:
        name = str(h.phase)
        if not name.startswith("TURN_"):
            return step(n)
        if now["turn"] != name:
            now.update(turn=name, part="grip", next=EVERY_DEG)
            now["from"] = arm.roll_cmd()
            places[name] = {"before the grip": moment(h, arm, 0.0)}
        rolling = bool(arm.acc.get("rolling"))
        if rolling and now["part"] == "grip":                        # the roll's first command is set already, its first step is not made
            now.update(part="roll", closed=float(h.d.ctrl[arm.gB]))
            places[name]["gripped"] = moment(h, arm, 0.0)
        elif now["part"] == "roll" and not rolling and float(h.d.ctrl[arm.gB]) != now["closed"]:
            now["part"] = "over"
            places[name]["before opening"] = moment(h, arm, rolled())
        step(n)
        if rolling and rolled() >= now["next"] - 1e-6:
            places[name][f"rolled {now['next']:g}"] = moment(h, arm, rolled())
            now["next"] += EVERY_DEG
        return None
    return logged
