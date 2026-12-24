"""D47 step 21, R1b (DEVELOPMENT; UNSCORED; no render): 160 new poses, chosen by a rule from planned geometry only.

Candidates: draws k = 0..79 of the R1 stream (attempt 0) of four new seeds, 34728-34731; a draw that arm A does not reach is left out. For every candidate the
forecast of step 20 says which sticker edges each camera would see (covering by arm, fingers and stand counted) and what they tell about the cameras. Rule: start
from nothing, add the candidate that lowers the worst value (two s.d. over the line, all cameras and values, corrected by R1's factor) most, until 160; then
exchange while an exchange helps. No picture, no unknown grip offset and no random choice enters.
  python step21_poses.py geometry      resumable, about 1.5 s a candidate, stops after 140 s: repeat until "all done"
  python step21_poses.py choose        writes results_step21_poses.json"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

if __name__ == "__main__":                                               # as a program only: an import must not switch MuJoCo off for others
    sys.modules["mujoco"] = None
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402

import step18_render_plan as P  # noqa: E402
import step19_accept as AC  # noqa: E402
import step19_arm as A  # noqa: E402
import step20_forecast as FC  # noqa: E402
import step20_score_r1 as SC  # noqa: E402
from rubiknetic.perception import edge_pose as EP  # noqa: E402
from rubiknetic.perception.camera import Camera  # noqa: E402

SEEDS, PER_SEED, N = (34728, 34729, 34730, 34731), 80, 160
LINES = np.array([0.25, 0.5, 1.0, 2.0, 0.5])
STATE = HERE / "out" / "step21_geometry_state.npz"
KEYS = 54 * 6                                                            # sticker edge: facelet, axis, side


def edge_key(e: dict, Rc, tc) -> np.ndarray:
    q = (e["X"] - tc) @ Rc - SC.DESIGN.facelet_frames()[0][e["facelet"]]
    j = np.abs(q).argmax(1)
    return e["facelet"] * 6 + 2 * j + (q[np.arange(len(q)), j] > 0)


def setting():
    arm, lab = A.Arm(), json.loads((HERE / "out/step18_T_p0_labels.json").read_text())
    z = np.load(HERE / "out/step18_T_p0_robot_labels.npz")
    d = json.loads((HERE / "out/step18_T_p0_inputs.json").read_text())["nominal_cube_in_gripper"]
    return arm, [Camera.from_dict(c) for c in lab["cameras"]], FC.movable(arm, z, np.array(lab["states"][0]["joints_A"])), np.array(d["R"]), np.array(d["t"])


def information(cams, i, e, w, Rg, tg, tgt) -> np.ndarray:
    J = np.zeros((len(w), 42))
    J[:, 9 * i:9 * i + 7], J[:, 9 * i + 7:9 * i + 9] = EP._cam_jac(cams[i], e["X"], e["n"]), e["n"]
    Jg = EP._point_jac(cams[i], e["X"], e["n"]) @ Rg
    J[:, 36:39], J[:, 39:] = Jg, np.cross((e["X"] - tg) @ Rg - tgt, Jg)
    return J.T @ (w[:, None] * J)


def geometry() -> None:
    t0 = time.time()
    arm, cams, shapes, Rgt, tgt = setting()
    cfg, ik = AC.config("d3"), A.stored()
    qA, bp = np.array(ik["A"]["q"]), A.b_away_points(arm)
    (R0, p0), _ = arm.fk(qA)
    C0 = p0 + A.HOLD_M * R0[:, 2]
    s = dict(np.load(STATE)) if STATE.exists() else {"id": np.zeros((0, 2), int), "q": np.zeros((0, 7)), "H": np.zeros((0, 42, 42), np.float32), "flag": np.zeros((0, 4, KEYS), np.uint8),
                                                     "n": np.zeros((0, 4)), "tried": np.zeros((0, 2), int)}
    done, new = {tuple(x) for x in s["tried"].tolist()}, []
    for seed in SEEDS:
        for k in range(PER_SEED):
            if (seed, k) in done or time.time() - t0 > 135:
                continue
            dc, dR = P.arm_target(seed, "R1", k, 0)
            sol, _ = A.solve(arm, dR @ R0, C0 + dc + dR @ (p0 - C0), [qA, *[np.array(ik["A"]["q"]) + d for d in (0.3, -0.3)]], bp)
            if sol is None:
                new.append(((seed, k), None))
                continue
            fr = FC.frames(arm, sol[0])
            Rg, tg = fr[-1]
            Rc, tc = Rg @ Rgt, Rg @ tgt + tg
            H, flag, n = np.zeros((42, 42)), np.zeros((4, KEYS), np.uint8), np.zeros(4)
            for i, x in enumerate(FC.one_pose(cams, shapes, fr, Rc, tc, cfg)):
                if x is None:
                    continue
                w, free, known, e = x
                key = edge_key(e, Rc, tc)
                flag[i, key[free]] = 1                                    # 1: free, inside a face; 2: free, at the rim
                cen = EP.place(SC.DESIGN, Rc, tc)[0][e["facelet"]]
                rim = ((cen - tc) * (e["X"] - cen)).sum(1) / SC.DESIGN.sticker_half > 0.5 * SC.DESIGN.pitch
                flag[i, key[free & rim]] = 2
                n[i] = w.sum()
                H += information(cams, i, e, w, Rg, tg, tgt)
            new.append(((seed, k), (sol[0], H, flag, n)))
    good = [(a, b) for a, b in new if b is not None]
    if good:
        s["id"] = np.r_[s["id"], [a for a, _ in good]]
        for j, name in enumerate(("q", "H", "flag", "n")):
            s[name] = np.concatenate([s[name], np.array([b[j] for _, b in good], s[name].dtype)])
    if new:
        s["tried"] = np.r_[s["tried"], [a for a, _ in new]]
        np.savez_compressed(STATE, **s)
    left = len(SEEDS) * PER_SEED - len(s["tried"])
    print("all done" if not left else f"{left} left", "reached", len(s["id"]), "of", len(s["tried"]), round(time.time() - t0), "s")


def two_sd(H: np.ndarray) -> np.ndarray:
    """Two s.d. over the line, (camera, value), by the forecast's formula."""
    H = H / FC.SIGMA ** 2 + 1e-9 * np.eye(42)
    s = 1 / np.sqrt(np.diag(H))
    C = np.linalg.inv(H * s[:, None] * s[None]) * s[:, None] * s[None] / FC.RESPONSE
    v = np.diag(C)[:36].reshape(4, 9)
    return 2 * np.stack([np.degrees(np.sqrt(v[:, 0] + v[:, 1])), np.degrees(np.sqrt(v[:, 2])), 1e3 * np.sqrt(v[:, 3:6].sum(1)), np.sqrt(v[:, 7] + v[:, 8]), 100 * np.sqrt(v[:, 6])], 1) / LINES


def r1_factor() -> np.ndarray:
    """d3's own two s.d. in the joint fit of R1 over the forecast for the same 80 poses."""
    r = np.concatenate([np.load(HERE / f"out/step20_options_state_{w}.npz")["rows"].astype(float) for w in "AB"])
    rest, stand, known, rim, J = r[:, 2] > 0, r[:, 3] > 0, r[:, 4] > 0, r[:, 5] > 0, r[:, 6:]
    w = np.where(rest & stand & known, np.where(rim, FC.RATE["rim"], FC.RATE["inner"]), 0.0)
    g = json.loads((HERE / "out/step18_s1_R1_p0+1_nominal.json").read_text())["diagnostics"]
    return 2 * np.array(g["sd_per_camera"]) / LINES / two_sd(J.T @ (w[:, None] * J))


def choose() -> None:
    s, fac = np.load(STATE), r1_factor()
    H, n = s["H"].astype(float), s["n"]
    worst = lambda S: float((two_sd(S) * fac).max())  # noqa: E731
    mean = H.mean(0)
    left, got = list(range(len(H))), []
    S = 1e-3 * mean                                                      # a trace of the average pose, so that the first choices are defined
    while len(got) < N:
        v = [worst(S + H[c]) for c in left]
        c = left.pop(int(np.argmin(v)))
        got.append(c)
        S = S + H[c]
    S = H[got].sum(0)
    for _ in range(60):                                                  # exchange: best newcomer for the least useful member
        out = min(got, key=lambda c: worst(S - H[c]))
        inn = min(left, key=lambda c: worst(S - H[out] + H[c]))
        if worst(S - H[out] + H[inn]) >= worst(S) - 1e-6:
            break
        got.remove(out)
        left.remove(inn)
        got.append(inn)
        left.append(out)
        S = H[got].sum(0)
    got = sorted(got, key=lambda c: tuple(s["id"][c]))
    first = list(range(min(N, len(H))))
    see3 = list(np.argsort(-n[:, 3])[:N])
    table = {}
    for name, c in (("chosen by the rule", got), ("the first 160 reached, no choice", first), ("the 160 in which camera 3 sees most", see3)):
        v = two_sd(H[c].sum(0)) * fac
        table[name] = {"worst_over_line": round(float(v.max()), 3), "position_two_sd_mm": v[:, 2].round(2).tolist(), "all": v.round(2).tolist(), "mean_edges_per_camera": n[c].mean(0).round(1).tolist(),
                       "poses_without_edges": (n[c] < 0.5).sum(0).tolist()}
        print(name, table[name])
    pos = np.array([P.arm_target(int(a), "R1", int(b), 0)[0] for a, b in s["id"][got]])
    out = {"status": "UNSCORED DEVELOPMENT (D47 step 21): poses of R1b, chosen from planned geometry after R1's result was seen; no picture exists", "seeds": SEEDS, "candidates_tried": len(s["tried"]),
           "candidates_reached": len(H), "factor_from_R1": fac.round(2).tolist(), "forecast": table, "centre_mm_min_max": (1e3 * np.array([pos.min(0), pos.max(0)])).round(0).tolist(),
           "poses": [{"seed": int(a), "k": int(b), "q": s["q"][c].round(7).tolist()} for c, (a, b) in zip(got, s["id"][got])]}
    (HERE / "results_step21_poses.json").write_text(json.dumps(out), encoding="utf-8")


if __name__ == "__main__":
    {"geometry": geometry, "choose": choose}[sys.argv[1]]()
