"""D62, pressing (P), design version 4: how strong must arm B's push be? (PROPOSAL; UNSCORED; on paper; no MuJoCo; 2026-12-24)

  python -B press_forces.py ROOT        prints JSON. ROOT: a checkout with the records of D10, PR2 and PR3 (only read).

Two ways that do not use each other:
1. ``needed``: hand formulas. When does the cube turn in arm A's pads, when does it slide away as a whole?
2. ``press``: a small own model: the cube as one stiff body, dry friction and stiff springs at the points where the pads touch it, everything slow. It is NOT the project's simulation: no layers, no magnets, no arm that
   bends, B's pads exactly in line with A's. It shows directions and orders of size, not results.

Axes: arm A's (x across the pads, y pad normal, z approach), millimetres, newtons, origin at the cube's centre. ``FACT`` (project files): A's pads 30 x 30 mm, flush with the far face, so z from -28.4 to 1.6; B's tips 25 mm
wide and 14 mm deep, at two-layer depth 3.4 to 17.4 mm from the centre; friction 0.8 and 5 mm twist term; cube 90 g.
Side +x: B pushes along x (up and down), its tips lie at z 3.4 to 17.4 and y within 12.5. Sides +y, -y: B pushes along z (towards A's palm and away), its tips lie at x 3.4 to 17.4 and y within 12.5.
"""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import json  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

HALF, MU, TWIST, WEIGHT = 28.4, 0.8, 5.0, 0.0901 * 9.81
NEAR, FAR, WIDE = 3.4, 17.4, 12.5
CENTRE = -13.4                                  # middle of A's pads along the approach
SLOTS = ((-28.4, -9.6), (-9.4, 9.4), (9.6, 28.4))      # the three rows of pieces
KN = 50.0                                       # N/mm per pad, normal and sideways: 20 N press the pads about 0.4 mm into the cube (records: 0.35 to 0.53)


def corners(a: tuple, b: tuple) -> np.ndarray:
    """Touching points of a pad a x b: the corners of the part of every piece that it covers (P-167: 24 points on 6 pieces for A's pads)."""
    cut = lambda r: [(max(lo, r[0]), min(hi, r[1])) for lo, hi in SLOTS if min(hi, r[1]) > max(lo, r[0])]  # noqa: E731
    return np.array([(p, q) for i in cut(a) for j in cut(b) for p in i for q in j])


A_XZ = corners((-15, 15), (-28.4, 1.6))
LEVER = float(np.linalg.norm(A_XZ - A_XZ.mean(0), axis=1).mean())      # mm; P-167 measured 12.6 to 14.0
TURN = MU * LEVER + TWIST                                              # Nmm per N of holding force and pad, about the pad normal; P-167: 0.28 Nm at 18 N = 15.6


def needed(n: float, side: str) -> dict:
    """Push (N) on the cube held with ``n`` per pad: slides as a whole / turns about A's pad normal, pushed at B's far edge (straightens) or near edge (makes it crooked) / turns about the axis in A's pad plane."""
    slide = 2 * MU * n
    far, near = ((FAR - CENTRE, NEAR - CENTRE) if side == "+x" else (FAR, NEAR))
    normal = lambda a: 1 / np.hypot(1 / slide, a / (2 * TURN * n))  # noqa: E731    (ellipse of force and moment)
    return {"slides": slide, "straightens about the pad normal": normal(far), "makes crooked about the pad normal": normal(near), "straightens about the second axis": slide / (1 + WIDE / HALF),
            "levers_mm": [near, far, WIDE], "moment to turn about the pad normal, Nm": 2 * TURN * n / 1e3, "moment about it at the second-axis force, Nm": far * slide / (1 + WIDE / HALF) / 1e3,
            "weight along the push": WEIGHT if side == "+x" else 0.0, "holding force against weight, times": slide / WEIGHT}


def cross(w, p):
    return np.stack([w[:, 1:2] * p[None, :, 2] - w[:, 2:3] * p[None, :, 1], w[:, 2:3] * p[None, :, 0] - w[:, 0:1] * p[None, :, 2], w[:, 0:1] * p[None, :, 1] - w[:, 1:2] * p[None, :, 0]], 2)


class Held:
    """Many cubes at once, each held by A with ``n`` per pad and crooked by ``w0`` (degrees)."""

    def __init__(self, side: str, n: float, w0: np.ndarray, grip_of_b: float = MU):
        self.mu_b = grip_of_b
        self.n, self.side, self.w0, B = n, side, np.radians(w0), len(w0)
        self.pa = np.array([(x, s * HALF, z) for s in (1, -1) for x, z in A_XZ])
        half = len(A_XZ)
        self.ga = np.repeat([0, 1], half)
        self.ax = 0 if side == "+x" else 2                                           # the push's direction in A's axes
        deep = corners((-WIDE, WIDE), (NEAR, FAR))                                   # (y, depth)
        q = lambda s: np.array([(s * HALF, y, d) if side == "+x" else (d, y, s * HALF) for y, d in deep])  # noqa: E731
        self.pb = {1: q(-1), -1: q(1)}                                               # pushing towards + touches the face at -
        self.u = np.zeros((B, 6))                                                    # shift and turn since the start
        self.sa, self.sb = np.zeros((B, 2 * half, 3)), {k: np.zeros((B, len(deep), 3)) for k in (1, -1)}
        self.twist = np.zeros((B, 2))
        self.weight = np.array([WEIGHT, 0, 0]) if side == "+x" else np.array([0, -WEIGHT, 0])
        self.settle(400, {1: None, -1: None})

    def forces(self, u, plates):
        """Forces and moments on the cube for a trial position, and the friction springs after it."""
        k = KN / (len(self.ga) / 2)
        w = u[:, 3:]
        step = u - self.u
        # arm A
        tilt = cross(w + self.w0, self.pa)[:, :, 1] * np.sign(self.pa[None, :, 1])      # how far each point stands out against its pad
        fn = np.empty_like(tilt)
        for g in (0, 1):
            t = tilt[:, self.ga == g]
            f = np.maximum(self.n / t.shape[1] + k * (t - t.mean(1, keepdims=True)), 0)
            fn[:, self.ga == g] = f * self.n / f.sum(1, keepdims=True)
        move = step[:, None, :3] + cross(step[:, 3:], self.pa)
        sa = self.sa - k * move
        sa[:, :, 1] = 0
        size, cap = np.linalg.norm(sa, axis=2), MU * fn
        sa = sa * np.minimum(1, cap / np.maximum(size, 1e-12))[:, :, None]
        f = sa.copy()
        f[:, :, 1] = -fn * np.sign(self.pa[None, :, 1])
        tw = np.clip(self.twist - 60 * k * step[:, 4:5], -TWIST * self.n, TWIST * self.n)
        F, M = f.sum(1), np.cross(self.pa[None], f).sum(1)
        F[:, 1] -= 2 * KN * u[:, 1]                                                     # the two fingers keep the middle
        M[:, 1] += tw.sum(1)
        F = F + self.weight
        # arm B: a flat plate per direction at the given place along the push
        push, sb = np.zeros(len(u)), {}
        kb = KN / len(self.pb[1])
        for s, at in plates.items():
            if at is None:
                sb[s] = np.zeros_like(self.sb[s])
                continue
            d = (u[:, None, :3] + cross(w + self.w0, self.pb[s]))[:, :, self.ax]
            fb = kb * np.maximum(s * (at[:, None] - d), 0)
            t = self.sb[s] - kb * (step[:, None, :3] + cross(step[:, 3:], self.pb[s]))
            t[:, :, self.ax] = 0
            t = t * np.minimum(1, self.mu_b * fb / np.maximum(np.linalg.norm(t, axis=2), 1e-12))[:, :, None]
            sb[s] = t
            g = t.copy()
            g[:, :, self.ax] = s * fb
            F, M = F + g.sum(1), M + np.cross(self.pb[s][None], g).sum(1)
            push = push + fb.sum(1)
        return np.hstack([F, M]), sa, tw, sb, push

    def settle(self, rounds, plates):
        """The place of the cube at which all forces cancel: small steps against the left-over force, with the stiffness of touching pads that do not slip."""
        K = np.zeros((6, 6))
        for P, k, free in [(self.pa, KN / (len(self.ga) / 2), 1)] + [(self.pb[s], KN / len(self.pb[1]), self.ax) for s, at in plates.items() if at is not None]:
            for p in P:
                G = np.hstack([np.eye(3), -np.array([[0, -p[2], p[1]], [p[2], 0, -p[0]], [-p[1], p[0], 0]])])
                K += k * G.T @ G
        K[4, 4] += 120 * KN / (len(self.ga) / 2)
        inv, u = np.linalg.inv(K), self.u.copy()
        for _ in range(rounds):
            r, sa, tw, sb, push = self.forces(u, plates)
            du = r @ inv.T
            u = u + 1.2 * du
            if np.abs(r[:, :3]).max() < 0.01 and np.abs(r[:, 3:]).max() < 0.3:
                break
        self.left = np.abs(r[:, :3]).max()
        r, sa, tw, sb, push = self.forces(u, plates)
        self.u, self.sa, self.twist, self.sb = u, sa, tw, sb
        return push

    def crooked(self) -> np.ndarray:
        return np.degrees(self.w0 + self.u[:, 3:])


SIGN = {"+x": {"down": 1, "up": -1}, "y": {"out": 1, "palm": -1}}        # in A's axes: gravity is +x when A holds from -x; +z leads away from A's palm


def press(side: str, n: float, w0: np.ndarray, ways: tuple, after: float | None = None, beyond: float | None = None, off: np.ndarray | None = None, grip_of_b: float = MU) -> dict:
    """One pressing with one push after another. ``after``: B goes this many mm further once it feels 1 N (version 4). ``beyond``: B goes this far past where the cube is believed to be, whatever it feels (D57);
    ``off``: how much further away (along the push) the cube really is."""
    c = Held(side, n, w0, grip_of_b)
    c0, most = c.crooked(), np.zeros(len(w0))
    off = np.zeros(len(w0)) if off is None else off
    for name in ways:
        s = SIGN[side][name]
        first = (s * (c.u[:, None, :3] + cross(c.u[:, 3:] + c.w0, c.pb[s]))[:, :, c.ax]).min(1)          # where the plate touches first, along the push
        at, felt = first.copy(), np.full(len(w0), np.nan)
        for _ in range(400):
            push = c.settle(60, {s: s * at, -s: None})
            most = np.maximum(most, push)
            felt = np.where(np.isnan(felt) & (push >= 1.0), at, felt)
            going = (np.isnan(felt) | (at < felt + after - 1e-9)) if beyond is None else at < beyond - off - 1e-9
            if not going.any():
                break
            at = at + 0.03 * going
        c.settle(200, {1: None, -1: None})
    return {"before": c0, "after": c.crooked(), "shift": np.linalg.norm(c.u[:, :3], axis=1), "most": most}


def summary(res: dict, side: str) -> dict:
    ax = [1, 2] if side == "+x" else [0, 1]
    rms = lambda w: round(float(np.sqrt((w[:, ax] ** 2).sum(1).mean())), 2)  # noqa: E731
    one = lambda k: [round(float(np.sqrt((res[t][:, k] ** 2).mean())), 2) for t in ("before", "after")]  # noqa: E731
    return {"before": rms(res["before"]), "after": rms(res["after"]), "about the pad normal": one(1), "about the second axis": one(2 if side == "+x" else 0),
            "shift_mm": [round(float(np.median(res["shift"])), 2), round(float(res["shift"].max()), 2)], "largest_push_n": round(float(res["most"].max()), 1)}


PLACES = {("PR3", "s28165"): ("t6", "t8", "t10"), ("PR3", "s28172"): ("t6", "t8", "t10")}      # as in press_plan_numbers.py
TRIAL = ("PR2", "s28158", "t4")
BAND = 0.25                                                                # the trial refutes the friction in this model if the largest push differs from the forecast by more than this part


def main() -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import p_first_numbers as N
    import press_rule as P
    grid = json.loads((Path(__file__).resolve().parent / "press_grid.json").read_bytes())
    rows = [r for r in N.C.turns(Path(sys.argv[1])) if r["hold"] == "c1"]
    key = lambda r: "+x" if r["side"] == "+x" else "y"  # noqa: E731
    W = {s: np.array([r["in_A"] for r in rows if key(r) == s]) for s in ("+x", "y")}
    out = {"lever_of_the_pad_points_mm": round(LEVER, 1), "Nmm_per_N_and_pad": round(TURN, 1), "needed": {}, "crookedness_about_the_pad_normal_by_sign": {}, "push_past_the_believed_place": {}, "new_push": {}}
    for s in W:
        for n in (4.0, 6.0, 8.0, 16.0):
            out["needed"][f"{s}, {n:g} N"] = {k: ([round(float(x), 2) for x in v] if isinstance(v, list) else round(float(v), 2)) for k, v in needed(n, s).items()}
        y = W[s][:, 1]
        out["crookedness_about_the_pad_normal_by_sign"][s] = {"turns": len(y), "above +0.2": int((y > 0.2).sum()), "below -0.2": int((y < -0.2).sum()), "mean": round(float(y.mean()), 2)}
        for n in (4.0, 8.0):
            for w in SIGN[s]:
                for e in (0.5, 1.0, 2.0, 3.0):
                    out["push_past_the_believed_place"][f"{s}, {n:g} N, {w}, {e:g} mm"] = summary(press(s, n, W[s], (w,), beyond=e), s)
        for c in grid["cells"]:
            out["new_push"][f"{s}, {c['name']}"] = summary(press(s, c["hold_n"], W[s], tuple(grid["fixed"]["ways"]["+x" if s == "+x" else "-y"]), after=c["after_mm"]), s)
    # forecast before any run: what the rule would say about the six places
    rec = {(r["set"], f"s{str(r['tour']).lstrip('s')}", r["tag"]): r for r in rows}
    made = []
    for (rd, t), tags in PLACES.items():
        for tag in tags:
            r = rec[(rd, t, tag)]
            for c in grid["cells"]:
                x = press(key(r), c["hold_n"], r["in_A"][None], tuple(grid["fixed"]["ways"][r["side"]]), after=c["after_mm"])
                made.append({"cell": c["name"], "place": f"{t} {tag}", "side": r["side"], "before": x["before"][0].tolist(), "after": x["after"][0].tolist(), "press_deg": float(np.linalg.norm(x["after"][0] - x["before"][0])),
                             "shift_mm": float(x["shift"][0]), "phase_failures": [], "contact": True, "smallest_force_n": float("nan")})
    ch = P.choose(made, grid["cells"])
    out["forecast_for_the_settings"] = {"word": ch["word"], "answer_about": ch.get("answer_about"), "chosen": ch["chosen"], "cells": {k: {q: (round(v[q], 2) if isinstance(v.get(q), float) else v.get(q)) for q in ("before", "after", "moved", "largest_shift_mm", "out")}
                                                                                                                                       for k, v in ch["cells"].items()}}
    r = rec[TRIAL]
    c = next(x for x in grid["cells"] if x["name"] == grid["trial"])
    x = press(key(r), c["hold_n"], r["in_A"][None], tuple(grid["fixed"]["ways"][r["side"]]), after=c["after_mm"])
    most = float(x["most"][0])
    out["forecast_for_the_trial"] = {"cell": c["name"], "largest_push_n": round(most, 1), "refuted_outside_n": [round(most * (1 - BAND), 1), round(most * (1 + BAND), 1)], "crooked_before": x["before"][0].round(2).tolist(),
                                     "crooked_after": x["after"][0].round(2).tolist()}
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
