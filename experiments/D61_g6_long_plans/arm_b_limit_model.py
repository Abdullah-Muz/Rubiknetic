"""D61: what would arm B's last joint do at its limit? A model of this ONE joint (DEVELOPMENT; UNSCORED; 2026-12-24).      python -B arm_b_limit_model.py

NOT the simulator and no replacement for it. The controller is ``two_arm.j7_control`` with the constants of the frozen file, the roll and roll-back those of ``two_arm.move``.
The joint: damping 2, friction 1, armature 0.1 (named in two_arm.py), plus the inertia of the hand, which is not in the repository's text: it is chosen so that the largest
torque of turns with a roll-back over 270 and 360 degrees comes out as recorded. (Over 90 and 180 degrees the records show about 2.2 N.m whatever the angle. That
is the controller's cap at rest; the model gives less there, so something it leaves out, such as closing the gripper, must reach the cap for a moment.) The limit is MuJoCo's documented joint limit with its default values (``ASSUMPTION``: the
robot model sets no others for the arm joints). The cube is left out: the records show at most 0.6 N.m about this axis.
"""
from __future__ import annotations

import json
from math import cos, degrees, pi, radians, sin, tanh

DT = 0.0005
KP, KV, D, F, ARM, U, BUDGET = 800.0, 80.0, 2.0, 1.0, 0.1, 0.2, 2.0      # two_arm.py: J7_KP, J7_KV, J7_D_M, J7_F_M, J7_ARM_M, U_MODEL, FT_BUDGET
STALL_DEG, STALL_S = 2.0, 0.02
LIMIT = 6.28319
TC, DMIN, DMAX, WIDTH = 0.02, 0.9, 0.95, 0.001                           # MuJoCo's default solref / solimp


class Joint:
    def __init__(self, inertia: float, q: float):
        self.i, self.q, self.v, self.used = inertia, q, 0.0, 0.0

    def step(self, qc: float, vc: float) -> None:
        loss = D * self.v
        ff = loss + F * tanh(vc / 0.02)
        b = BUDGET + U * (abs(loss) + F)
        tau = min(max(ff + KP * (qc - self.q) + KV * (vc - self.v), ff - b), ff + b)
        self.used = max(self.used, abs(tau - ff))
        free = self.v + DT * (tau - D * self.v) / self.i                 # then friction takes away at most F
        lost = DT * F / self.i
        a = ((0.0 if abs(free) <= lost else free - lost * (1 if free > 0 else -1)) - self.v) / DT
        r = self.q - LIMIT
        if r > 0:
            d = DMIN + (DMAX - DMIN) * min(1.0, r / WIDTH)
            want = -2 / (DMAX * TC) * self.v - r / (DMAX * TC) ** 2
            a = min(a, (1 - d) * a + d * want)
        self.v += DT * a
        self.q += DT * self.v


def ramp(j: Joint, start: float, way: float, seconds: float, watch: bool = False):
    """Half a cosine, as in ``move``. With ``watch``: the stall rule; returns (command at the end, largest lag in degrees, time of the stop or None)."""
    n, over, lag = round(seconds / DT), 0, 0.0
    for k in range(1, n + 1):
        ph = pi * k / n
        qc = start + way * (0.5 - 0.5 * cos(ph))
        j.step(qc, way * pi / (2 * seconds) * sin(ph))
        now = abs(degrees(qc - j.q))
        lag = max(lag, now)
        over = over + 1 if now > STALL_DEG else 0
        if watch and over >= round(STALL_S / DT):
            return j.q, lag, k * DT
    return start + way, lag, None


def turn(inertia: float, start_deg: float, way_deg: float, back_to_deg: float) -> dict:
    j = Joint(inertia, radians(start_deg))
    qc, lag, stop = ramp(j, j.q, radians(way_deg), abs(way_deg) / 90, watch=True)
    for _ in range(round(0.6 / DT)):                                     # held 0.3 s, gripper opens 0.3 s
        j.step(qc, 0.0)
    top, roll = degrees(j.q), j.used
    _, lag_back, _ = ramp(j, qc, radians(back_to_deg) - qc, 1.0)
    return {"sent_to_deg": round(start_deg + way_deg, 2), "ended_at_deg": round(top, 2), "short_by_deg": round(start_deg + way_deg - top, 2), "lag_deg": round(lag, 2),
            "stall_stop_at_s": stop and round(stop, 3), "torque_roll_Nm": round(roll, 2), "torque_all_Nm": round(j.used, 2), "lag_roll_back_deg": round(lag_back, 2)}


def main() -> None:
    pre = degrees(-0.0598)
    recorded = {90: 2.213, 180: 2.24, 270: 2.599, 360: 4.541}            # largest torque in the records, by angle of the roll-back (arm_b_last_joint.py)
    cases = {90: (pre, 90), 180: (pre, 180), 270: (pre + 180, 90), 360: (pre + 180, 180)}
    fit = {}
    for hand in (0.0, 0.002, 0.004, 0.006, 0.008, 0.01, 0.015, 0.02):
        got = {k: turn(ARM + hand, s, w, pre)["torque_all_Nm"] for k, (s, w) in cases.items()}
        fit[hand] = {"torque_Nm": got, "worst_difference": round(max(abs(got[k] - recorded[k]) for k in (270, 360)), 3)}
    best = min(fit, key=lambda h: fit[h]["worst_difference"])
    past = {e: turn(ARM + best, pre + 180 + (360 - 356.57) + e, 180, pre) for e in (-3.43, -2.5, 0.0, 0.5, 1.0, 1.9, 2.1, 3.0, 5.07, 9.32)}
    print(json.dumps({"recorded_torque_Nm": recorded, "hand_inertia_tried": fit, "chosen": best, "command_past_the_limit_by_deg": past}, indent=1))


if __name__ == "__main__":
    main()
