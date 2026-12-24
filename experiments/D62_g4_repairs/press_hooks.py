"""D62, pressing (P): what the two arms do before a turn (PROPOSAL; UNSCORED; development on branch g4-repair-design only; never run so far, 2026-12-24).

Arm A holds the cube, arm B comes in from +x two layers deep with its fingers open around the cube, arm A holds more loosely, arm B pushes the cube with one fingertip, arm A closes again, arm B leaves. The turn follows unchanged.

Taken over from D57 ``opta_hooks.py`` (branch g4-optionA-dev, 86d374b2) and written anew here, so that neither D57 nor D52 is needed: the way in and out, the rolls of the pads, the loosening by a position target from
arm A's own finger angle (P-168 D-4). **New:** the push. D57 pushed a fixed way past where the cube is believed to be. Here arm B moves until its own wrist sensor feels the cube, and then a fixed way further, measured
by its own joints. So the push does not depend on where the controller believes the cube to be, and "no contact" is seen.

Everything here reads only: both grippers' places from the joint angles, the finger angles, arm B's wrist force sensor (samples of the monitor, with noise, 200 per second), the plan. It gets no place of the cube:
``cube_off`` is the controller's own estimate, as for a turn. Only commands to the robots; the cube is moved by contact alone.
"""
from __future__ import annotations

import numpy as np

T_MOVE, T_SETTLE, T_GRIP, T_REST = 1.0, 0.3, 0.2, 0.1          # s, as in D57
PAD_MU, G = 0.8, 9.81
SPEED = 0.003                                                    # m/s of arm B's target during the push
FEEL_N, FEEL_SAMPLES, BASE_SAMPLES = 1.0, 3, 40                  # contact: at least 1 N more than before the push, three samples running; the sensor's noise is 0.1 N
REACH = 0.005                                                    # m: arm B's hand goes at most this far from its middle place in one push
LEAD = 0.008                                                     # m: arm B's target is at most this far ahead of its hand (32 N at 4 N/mm, joint friction swallows 10 to 13 N of it)
NEEDS = ("hold_n", "after_mm")                                   # per setting; the rest is the same for all
FIXED = ("qcage", "mass_kg", "sf", "ways")
WAYS = ("down", "up", "palm", "out")


class ConfigError(ValueError):
    pass


def soft_target(theta: float, hold_n: float, calib: dict) -> float:
    """Finger target that holds with about ``hold_n`` per pad at the measured finger angle (D57's relation, from the gripper's calibration)."""
    return float(theta + (hold_n * calib["tendon_force_per_grip_N"] - calib["spring_tau_at_calib_Nm"]) / calib["kp"])


def pad_axis(nA, aA) -> str:
    """Arm B's pads lie across arm A's."""
    n = np.abs(np.asarray(nA, float))
    if n[1] > 0.99:
        return "z"
    if n[2] > 0.99:
        return "y"
    raise ConfigError("arm A's pads lie along arm B's way in")


def side_of(aA) -> str:
    """Arm A holds from the side opposite to the turn: its approach along +x means a turn on +x."""
    a = np.asarray(aA, float)
    return "+x" if a[0] > 0.99 else "+y" if a[1] > 0.99 else "-y" if a[1] < -0.99 else "none"


def way(name: str, aA) -> np.ndarray:
    """Direction of a push in the world: down, up; towards arm A's palm, away from it."""
    return {"down": np.array([0, 0, -1.0]), "up": np.array([0, 0, 1.0]), "palm": -np.asarray(aA, float), "out": np.asarray(aA, float)}[name]


def validate(cell: dict, fixed: dict, calib: dict) -> dict:
    lack, extra = [k for k in NEEDS if k not in cell] + [k for k in FIXED if k not in fixed], sorted(set(cell) - set(NEEDS) - {"name"}) + sorted(set(fixed) - set(FIXED))
    if lack or extra:
        raise ConfigError(f"missing {lack}, unknown {extra}")
    c = {k: float(cell[k]) for k in NEEDS} | {k: float(fixed[k]) for k in ("qcage", "mass_kg", "sf")}
    c["ways"] = {s: list(fixed["ways"][s]) for s in ("+x", "+y", "-y")}
    if any(not w or set(w) - set(WAYS) for w in c["ways"].values()) or set(c["ways"]["+x"]) - {"down", "up"} or (set(c["ways"]["+y"]) | set(c["ways"]["-y"])) - {"palm", "out"}:
        raise ConfigError(f"ways {c['ways']}")
    if not 0 < c["after_mm"] <= 2.0:
        raise ConfigError("after_mm must be in (0, 2]")
    floor = c["mass_kg"] * G * c["sf"] / (2 * PAD_MU)
    if c["hold_n"] < floor:
        raise ConfigError(f"hold_n {c['hold_n']} is below {floor:.2f} N (weight times {c['sf']:g})")
    gap = (calib["d_opening_d_theta_m_per_rad"] * (c["qcage"] - calib["theta_at_calib_width_rad"])) / 2
    if not 0.0005 <= gap <= 0.004:
        raise ConfigError(f"gap of {gap * 1e3:.2f} mm per side")
    if gap * 1e3 + c["after_mm"] + 0.5 > REACH * 1e3:
        raise ConfigError("the push would not fit into arm B's reach")
    return c | {"gap_mm": gap * 1e3}


def cosine(n: int):
    return [0.5 - 0.5 * np.cos(np.pi * i / n) for i in range(1, n + 1)]


class Press:
    """One setting. ``env``: calib, close_rate, drive_max, approach, depth (two layers) from the tour's own constants."""

    def __init__(self, cell: dict, fixed: dict, env: dict):
        self.cfg, self.env, self.log = validate(cell, fixed, env["calib"]), env, {}
        self.name = cell.get("name", "")

    def describe(self) -> dict:
        return {"name": self.name, "cfg": self.cfg, "module": "experiments/D62_g4_repairs/press_hooks.py", "speed_m_s": SPEED, "feel_n": FEEL_N, "reach_m": REACH, "lead_m": LEAD}

    # ---- robot primitives ------------------------------------------------------------------------------------------------------------------------------
    @staticmethod
    def _line(arm, h, to, T):
        p0 = arm.p_d.copy()
        for f in cosine(arm.secs(T)):
            arm.p_d = p0 + f * (to - p0)
            h.step(1)

    def _fingers(self, arm, h, act, target, rest=T_SETTLE):
        c0 = float(arm.d.ctrl[act])
        n = arm.secs(max(T_GRIP, abs(target - c0) / self.env["close_rate"]))
        for i in range(1, n + 1):
            arm.d.ctrl[act] = c0 + (target - c0) * i / n
            h.step(1)
        h.step(arm.secs(rest))

    @staticmethod
    def _force(h, last: int = 1) -> np.ndarray:
        """Mean of the wrist sensor's last samples in this phase (world axes)."""
        S = h.mon.samples.get(h.phase, [])[-last:]
        return np.mean([s["f"] for s in S], axis=0) if S else np.full(3, np.nan)

    def push(self, arm, h, n) -> dict:
        """One push along ``n`` from the middle and back. Ends when the hand has gone ``after_mm`` past the place where the sensor felt the cube, or at the reach."""
        hand = lambda: arm.d.xpos[arm.bodyB].copy()  # noqa: E731    (own joint angles)
        dt, every = float(arm.m.opt.timestep), int(h.mon.every)
        middle = arm.p_d.copy()
        h.step(arm.secs(T_SETTLE))
        base = self._force(h, BASE_SAMPLES) @ n
        lg = {"way": np.round(n, 3).tolist(), "felt_at_mm": None, "most_n": 0.0, "went_mm": 0.0, "after_mm": None, "end": "reach"}
        arm.integ, run, felt = True, 0, None
        for _ in range(int((REACH + LEAD) / (SPEED * dt * every)) + 1):
            for _ in range(every):
                if (arm.p_d - hand()) @ n < LEAD:
                    arm.p_d = arm.p_d + SPEED * dt * n
                h.step(1)
            f, went = abs(self._force(h) @ n - base), float((hand() - middle) @ n)          # from the middle place, not from where joint friction left the hand
            lg["most_n"], lg["went_mm"] = max(lg["most_n"], float(f)), max(lg["went_mm"], went * 1e3)
            run = run + 1 if f >= FEEL_N else 0
            if felt is None and run >= FEEL_SAMPLES:
                felt = went
                lg["felt_at_mm"] = went * 1e3
            if felt is not None and (went - felt) * 1e3 >= self.cfg["after_mm"]:
                lg["end"] = "went the way"
                break
            if went >= REACH:
                break
        if felt is not None:
            lg["after_mm"] = lg["went_mm"] - lg["felt_at_mm"]
        else:
            lg["end"] = "no contact"
        arm.integ, arm.p_d = False, hand()
        h.step(arm.secs(T_REST))
        arm.integ = True
        self._line(arm, h, middle, T_MOVE / 2)
        h.step(arm.secs(T_SETTLE))
        return lg

    # ---- the whole pressing ----------------------------------------------------------------------------------------------------------------------------
    def before_turn(self, tag, arm, h, run_phase, set_B_pads, pBn, depth_hold, cube_off) -> None:
        d, ex, key = arm.d, np.array([1.0, 0, 0]), f"{tag}"
        RA = d.xmat[arm.baseA].reshape(3, 3)
        nA, aA = RA[:, 1].copy(), RA[:, 2].copy()
        axis, side = pad_axis(nA, aA), side_of(aA)
        if side == "none":
            raise ConfigError("arm A's approach is not along an axis of the table")
        target = pBn + (depth_hold - self.env["depth"]) * ex + np.asarray(cube_off, float)
        before = target + self.env["approach"] * ex
        lg = self.log[key] = {"side": side, "b_pads": axis, "pushes": []}
        qgA = int(h.qgA)

        def sq1():
            self._line(arm, h, before, T_MOVE)
            h.step(arm.secs(T_SETTLE))
            return {"pads": set_B_pads(axis)}

        def sq2():
            self._line(arm, h, target, T_MOVE)
            h.step(arm.secs(T_SETTLE))
            self._fingers(arm, h, arm.gB, self.cfg["qcage"])
            return {}

        def sq3():
            lg["a_closed_ctrl"] = float(d.ctrl[arm.gA])
            lg["a_soft_ctrl"] = min(soft_target(float(d.qpos[qgA]), self.cfg["hold_n"], self.env["calib"]), self.env["drive_max"])
            self._fingers(arm, h, arm.gA, lg["a_soft_ctrl"])
            c = self.env["calib"]
            lg["a_holds_n"] = (c["kp"] * (float(d.ctrl[arm.gA]) - float(d.qpos[qgA])) + c["spring_tau_at_calib_Nm"]) / c["tendon_force_per_grip_N"]
            return {}

        def sq4():
            for w in self.cfg["ways"][side]:
                lg["pushes"].append(self.push(arm, h, way(w, aA)))
            return {}

        def sq5():
            self._fingers(arm, h, arm.gA, lg["a_closed_ctrl"])
            return {}

        def sq6():
            self._fingers(arm, h, arm.gB, arm.th_open)
            arm.integ = True
            self._line(arm, h, before, T_MOVE)
            h.step(arm.secs(T_SETTLE))
            return {}

        for i, f in enumerate((sq1, sq2, sq3, sq4, sq5, sq6), 1):
            run_phase(f"SQ{i}_{tag}", f)
        lg["contact"] = all(p["felt_at_mm"] is not None for p in lg["pushes"])
