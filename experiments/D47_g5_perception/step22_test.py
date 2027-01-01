"""D47 step 22, stage 2 (DEVELOPMENT; UNSCORED; SYNTHETIC distances, no picture): does d5 refuse bad rigs and accept good ones? Rules: STEP22_D5_PROTOCOL.md version 2, section 5.
  python step22_test.py tune SECONDS FIRST-LAST KIND,KIND [FILE]     tuning seeds 3001-3040 only
  python step22_test.py count SECONDS                                 the counted rigs in their fixed order; refuses while code differs from the last commit; ends at the stop rule
  python step22_test.py show [FILE]"""
from __future__ import annotations

import json
import os
import resource
import sys
import time
from dataclasses import asdict, replace
from pathlib import Path

if __name__ == "__main__":                                               # as a program only: an import must not switch MuJoCo off for others
    sys.modules["mujoco"] = None
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402

import step18_rig_fit as RF  # noqa: E402
import step19_accept as AC  # noqa: E402
import step20_code_state as CS  # noqa: E402
import step20_forecast as FC  # noqa: E402
import step20_score_r1 as SC  # noqa: E402
import step21_blind as B  # noqa: E402
import step21_poses as PO  # noqa: E402
import step22_d5 as D5  # noqa: E402
from rubiknetic.perception import edge_pose as EP  # noqa: E402

COUNTED = ("slip", "poses", "narrow", "drift", "cam_sudden", "cam_slow", "cam_late", "cam_turn", "cam_two", "double")
ARMS = ("arm", "link", "joint")
KINDS = ("ok", *COUNTED, *ARMS)
GROUP_A = ("cam_sudden", "cam_slow", "cam_late")
N, TUNING, FIRST, ROUNDS, MOST = 80, range(3001, 3041), 4001, 20, 40
PLANNED = 0.18                                                           # d3 refuses below 0.15 found; protocol section 5.1
SMALL = -0.0018                                                          # edges as if the cube were this much smaller; the fitted size then comes out near R1's -0.25 %
# ranges of the sizes, set on the tuning rigs (all tried values: STEP22_D5_RESULTS.md)
SIZES = {"slip_mm": (0.8, 2.5), "drift_mm": (1.3, 4.0), "poses_share": (0.10, 0.5), "poses_mm": (1.0, 4.0), "narrow": (0.36, 0.45), "cam_mm": (0.6, 1.8), "cam_slow_mm": (1.3, 2.8), "cam_late_mm": (0.7, 1.6),
         "turn_deg": (0.05, 0.2), "two_mm": (0.4, 1.4), "arm_pct": (0.1, 0.5), "link_mm": (0.2, 1.0), "joint_deg": (0.03, 0.15), "small": (0.5, 1.2)}
COUNT = HERE / "results_step22_count.json"
BLANK = np.zeros((480, 640, 3), np.uint8)


class Edges(B.Edges):
    """As in step 21; the edges lie where a cube of size 1 + SMALL would have them."""

    def measure(self, e, rng_px, cfg, points):
        q = points - B.FACELETS[e["facelet"]]
        j = np.abs(q).argmax(1)
        err = self.err[e["facelet"] * 6 + 2 * j + (q[np.arange(len(q)), j] > 0)]
        d = ((self.true.project(((1 + SMALL) * points) @ self.R.T + self.t)[0] - e["uv"]) * e["n"]).sum(1) + e["n"] @ self.shift + err
        T = np.stack([-e["n"][:, 1], e["n"][:, 0]], 1)
        known = (np.abs(T @ e["n"].T) * (e["facelet"][:, None] == e["facelet"][None])).max(1) > 0.3
        ok = np.isfinite(d) & known
        d = np.where(ok, d, 0.0)
        return d, ok & (np.abs(d) <= rng_px)


class Base:
    def __init__(self):
        self.arm, self.cams, self.shapes, self.Rgt, self.tgt = PO.setting()
        s = np.load(PO.STATE)
        self.q, self.flag = s["q"], s["flag"]
        self.shapes = [(V[:: max(1, len(V) // 250)], k) for V, _, k in self.shapes]
        self.q0 = np.array(PO.A.stored()["A"]["q"])
        self.share = np.zeros((len(self.q), 4))                          # planned share of a picture's edges that the finder will find, from geometry only
        cfg = AC.config("d3").edges
        for k, q in enumerate(self.q):
            (R, t), _ = self.arm.fk(q)
            for i, c in enumerate(self.cams):
                e = EP.edge_points(c, SC.DESIGN, R @ self.Rgt, R @ self.tgt + t, cfg)
                if e is not None:
                    f = self.flag[k, i][D5.key(e, R @ self.Rgt, R @ self.tgt + t, SC.DESIGN)]
                    T = np.stack([-e["n"][:, 1], e["n"][:, 0]], 1)
                    known = (np.abs(T @ e["n"].T) * (e["facelet"][:, None] == e["facelet"][None])).max(1) > 0.3
                    self.share[k, i] = (np.where(f == 2, FC.RATE["rim"], np.where(f == 1, FC.RATE["inner"], 0.0)) * known).mean()

    def draw(self, rng) -> np.ndarray:
        """A list of N poses; drawn anew while a camera's planned median share is below PLANNED (protocol section 5.1)."""
        while True:
            pick = rng.choice(len(self.q), N, replace=False)
            if np.median(self.share[pick], 0).min() >= PLANNED:
                return pick


def log_even(rng, lo_hi) -> float:
    return float(np.exp(rng.uniform(*np.log(lo_hi))))


def turned(c, w, v):
    """Camera turned by ``w`` (rad, camera axes) and moved by ``v`` (m, world)."""
    c = EP.move_camera(c, np.r_[w, np.zeros(4)])
    return replace(c, pos=c.pos + v)


def rig(seed: int, kind: str, b: Base) -> dict:
    rng = np.random.default_rng([47, seed, 22, KINDS.index(kind)])
    pick = b.draw(rng)
    pick = np.r_[pick, pick[:D5.REPEAT]]
    n, q, flag = len(pick), b.q[pick], b.flag[pick]
    when = np.arange(n) / (n - 1)
    Rgt, tgt = B.SY.random_rotation(rng, float(rng.uniform(0.5, 2.0))) @ b.Rgt, b.tgt + rng.uniform(-1.5e-3, 1.5e-3, 3)
    true = [b.arm.fk(x)[0] for x in q]
    if kind == "narrow":
        f = log_even(rng, SIZES["narrow"])
        C = np.array([R @ b.tgt + t for R, t in true])
        R0 = true[int(np.linalg.norm(C - C.mean(0), axis=1).argmin())][0]
        turn = [EP.exp_so3(f * RF.Rotation.from_matrix(R @ R0.T).as_rotvec()) @ R0 for R, _ in true]
        true = [(R, C.mean(0) + f * (c - C.mean(0)) - R @ b.tgt) for R, c in zip(turn, C)]
    rec, off = list(true), np.zeros((n, 3))
    cams = [list(b.cams) for _ in range(n)]
    notes = [f"shrunk to {f:.2f}"] if kind == "narrow" else []
    v = lambda mm: mm * 1e-3 * B.unit(rng)  # noqa: E731
    at = float(rng.uniform(0.1, 0.9))
    parts = {"double": list(rng.choice(["slip", "drift", "poses", "cam_sudden"], 2, replace=False))}.get(kind, [kind])
    small = kind == "double"
    for p in parts:
        size = lambda name: log_even(rng, SIZES[name]) if not small else log_even(rng, SIZES["small"])  # noqa: E731, B023
        if p == "slip":
            mm = size("slip_mm")
            off[when >= at] += v(mm)
            notes.append(f"slip {mm:.2f} mm at {at:.2f}")
        elif p == "drift":
            mm = size("drift_mm")
            off += when[:, None] * v(mm)
            notes.append(f"drift {mm:.2f} mm")
        elif p == "poses":
            share, mm = float(rng.uniform(*SIZES["poses_share"])), size("poses_mm")
            for k in rng.choice(n, int(share * n), replace=False):
                rec[k] = (rec[k][0], rec[k][1] + v(mm))
            notes.append(f"{share:.2f} of poses {mm:.2f} mm wrong")
        elif p.startswith("cam"):
            i, w, x = int(rng.integers(4)), np.zeros(3), np.zeros(3)
            which = [i]
            if p == "cam_turn":
                deg = log_even(rng, SIZES["turn_deg"])
                w, at = np.radians(deg) * B.unit(rng), float(rng.uniform(0.05, 1 - 4 / n))
                notes.append(f"camera {i} turns {deg:.2f} deg at {at:.2f}")
            elif p == "cam_two":
                mm = log_even(rng, SIZES["two_mm"])
                x, which = v(mm), [i, (i + 1 + int(rng.integers(3))) % 4]
                notes.append(f"cameras {which} move {mm:.2f} mm at {at:.2f}")
            else:
                mm = size({"cam_sudden": "cam_mm", "cam_slow": "cam_slow_mm", "cam_late": "cam_late_mm"}[p])
                x = v(mm)
                if p == "cam_late":
                    at = float(rng.uniform(0.9 * N / n, (N + 4) / n))
                notes.append(f"camera {i} moves {mm:.2f} mm " + ("slowly" if p == "cam_slow" else f"at {at:.2f}"))
            for k in range(n):
                part = when[k] if p == "cam_slow" else float(when[k] >= at)
                for j in which:
                    cams[k][j] = turned(cams[k][j], part * w, part * x)
    model, told = b.arm, None
    if kind in ARMS:
        import copy
        model = copy.deepcopy(b.arm)
        sign = rng.choice([-1, 1])
        if kind == "arm":
            s = sign * log_even(rng, SIZES["arm_pct"]) / 100
            model.links, model.tool = [(R, t * (1 + s)) for R, t in model.links], (model.tool[0], model.tool[1] * (1 + s))
            notes.append(f"lengths {100 * s:+.3f} %")
            fk = model.fk
        elif kind == "link":
            long = [j for j, (_, t) in enumerate(model.links) if np.linalg.norm(t) > 0.02]
            j, mm = int(rng.choice(long)), sign * log_even(rng, SIZES["link_mm"])
            R, t = model.links[j]
            model.links[j] = (R, t * (1 + 1e-3 * mm / np.linalg.norm(t)))
            notes.append(f"link {j + 1} {mm:+.2f} mm")
            fk = model.fk
        else:
            j, a = int(rng.integers(1, 6)), sign * log_even(rng, SIZES["joint_deg"])
            fk = lambda x: b.arm.fk(np.asarray(x) + np.radians(a) * np.eye(7)[j])  # noqa: E731
            notes.append(f"joint {j + 1} {a:+.3f} deg")
        rec = [fk(x)[0] for x in q]
        # the plate: a square of 0.3 m round the middle of the poses, touched with the point where the hand holds the cube
        mid = np.mean([R @ b.tgt + t for R, t in true], 0)
        marks = mid + np.array([(x, y, 0) for x in (-0.15, 0.15) for y in (-0.15, 0.15)])
        told = []
        for m in marks:
            x, ep, _ = b.arm.ik(true[0][0], m - true[0][0] @ b.tgt, b.q0)
            if ep > 1e-4:                                                # turned less far from the stored grasp
                R0 = b.arm.fk(b.q0)[0][0]
                x, ep, _ = b.arm.ik(R0, m - R0 @ b.tgt, b.q0)
            if ep > 1e-4:
                raise RuntimeError("mark out of reach")
            (R, t), _ = fk(x)
            told.append(R @ b.tgt + t + rng.normal(0, 1e-4, (4, 3)))
        told = D5.plate(marks + rng.normal(0, 5e-5, (4, 3)), np.array(told))
    repeat = B.REPEAT[:, None] * B.heavy(rng, (4, PO.KEYS))
    var = B.COMMON * B.TOTAL ** 2
    rest = np.sqrt(B.TOTAL ** 2 - B.REPEAT ** 2 - var)
    lost = rng.random((N, 4, PO.KEYS))                                   # the same pose finds the same edges again, nearly
    images = []
    for k in range(n):
        Rg, tg = true[k]
        row = []
        for i in range(4):
            x = B.heavy(rng, PO.KEYS)
            r = np.where(flag[k, i] == 2, FC.RATE["rim"], np.where(flag[k, i] == 1, FC.RATE["inner"], 0.0))
            found = (lost[k % N, i] if k < N else np.where(rng.random(PO.KEYS) < 0.1, rng.random(PO.KEYS), lost[k - N, i])) < r
            row.append(Edges(BLANK, cams[k][i], Rg @ Rgt, Rg @ (tgt + off[k]) + tg, np.where(found, B.MEAN + repeat[i] + rest[i] * x, np.nan), rng.normal(size=2) * np.sqrt(var[i])))
        images.append(row)
    head = {"R_gt0": b.Rgt, "t_gt0": b.tgt, "size": (640, 480)}
    return {"input": {"images": images[:N], "grippers": rec[:N], **head}, "late": {"images": images[N:], "grippers": rec[N:]}, "start": b.cams, "cams": cams[-1], "arm": told or "exact in the simulation",
            "R_gt": Rgt, "t_gt": tgt, "true": true, "rec": rec, "q": q, "model": model if kind in ("arm", "link") else None, "fk": fk if kind in ARMS else None, "note": "; ".join(notes), "rng": rng}


def truth(cams, d: dict, b: Base) -> dict:
    """Errors of the calibration against the cameras after the last picture. In rigs with a wrong arm everything is judged in the measure of that arm."""
    lab, D = d["cams"], SC.DESIGN
    pairs = []                                                           # (true place of the cube, the same in the arm's own measure)
    for (Rt, tt), (Rr, tr) in list(zip(d["true"], d["rec"]))[:N:8] if d["fk"] else []:
        W = Rr @ Rt.T
        R, t = Rt @ d["R_gt"], Rt @ d["t_gt"] + tt
        pairs.append(((R, t), (W @ R, W @ (t - tt) + tr)))
    mid = np.mean([R @ d["t_gt"] + t for R, t in d["true"][:N]], 0)
    if not pairs:
        R = d["true"][0][0] @ d["R_gt"]
        pairs = [((R, mid + p),) * 2 for p in D5.PLACES]
    cube, world, shift, rest = [], [], [], []
    for (R, t), (Ra, ta) in pairs:
        dR, dt = seen_at(cams, lab, R, t)
        cube.append(1e3 * EP.displacement(D, dR, dt, Ra, ta))
        world.append(1e3 * EP.displacement(D, dR, dt, R, t))
        for e, c in zip(cams, lab):
            cen, nor, _, _ = SC.place(D, R, t)
            v = c.pos - cen
            f = (nor * v).sum(1) / np.linalg.norm(v, axis=1) >= SC.FACING
            x = e.project(SC.place(D, Ra, ta)[0][f])[0] - c.project(cen[f])[0]
            shift.append(float(np.linalg.norm(x.mean(0))))
            rest.append(float(np.linalg.norm(x - x.mean(0), axis=1).max()))
    line = [[] for _ in lab]
    for x, (Rt, tt), (Rr, tr) in list(zip(d["q"], d["true"], d["rec"]))[:N:16]:
        real = FC.frames(b.arm, x)
        told = FC.frames(d["model"], x) if d["model"] else [(R, t) for R, t in real]
        if d["fk"] and not d["model"]:                                   # joint zero: the shapes where the wrong angles put them, taken from the hand
            told = real[:-1] + [(Rr, tr)]
        for V, k in b.shapes:
            X, Y = (V, V) if k < 0 else (V @ real[k][0].T + real[k][1], V @ told[k][0].T + told[k][1])
            C = Rt @ d["t_gt"] + tt
            for i, (e, c) in enumerate(zip(cams, lab)):
                p, z = c.project(X)
                m, _ = c.project(C[None])
                reach = SC.NEAR * float(np.linalg.norm(c.project(EP.cube_corners(D, Rt @ d["R_gt"], C))[0] - m[0], axis=1).max())
                near = (z > 0.05) & (np.linalg.norm(p - m[0], axis=1) <= reach) & (p >= 0).all(1) & (p < [c.width, c.height]).all(1)
                if near.any():
                    line[i].append(np.linalg.norm(e.project(Y[near])[0] - p[near], axis=1))
    outline = max(float(np.percentile(np.concatenate(x), 99)) if x else 0.0 for x in line)
    per = np.array(AC.R.errors(cams, lab)["per_camera"])
    v = {"cube_mm": max(cube), "world_mm": max(world), "shift_px": max(shift), "rest_px": max(rest), "outline_px": outline}
    worst = max(v["cube_mm"] / 0.35, v["shift_px"] / 3, v["rest_px"] / 0.5, v["outline_px"] / 2)
    return {**{k: round(x, 4) for k, x in v.items()}, "worst": round(worst, 4), "camera_position_mm": per[:, 2].round(3).tolist(), "plan_camera_lines_met": bool((per <= np.array(RF.RigConfig().lines[:5])).all())}


def seen_at(est, lab, R, t):
    """Pose of the cube that fits the estimated cameras best when the true cameras see it at (R, t)."""
    P0 = EP.cube_corners(SC.DESIGN, R, t)
    uv, R1, t1 = [c.project(P0)[0] for c in lab], np.array(R), np.array(t)
    for _ in range(12):
        X, A, y = EP.cube_corners(SC.DESIGN, R1, t1), [], []
        for c, q in zip(est, uv):
            r = q - c.project(X)[0]
            for k, E in enumerate((RF.E1, RF.E2)):
                J = EP._point_jac(c, X, np.repeat(E, 8, 0))
                A.append(np.concatenate([J, np.cross(X - t1, J)], 1))
                y.append(r[:, k])
        x = np.linalg.lstsq(np.concatenate(A), np.concatenate(y), rcond=None)[0]
        t1, R1 = t1 + x[:3], EP.exp_so3(x[3:]) @ R1
    return R1, t1


def one(seed: int, kind: str, b: Base, cfg=D5.D5()) -> dict:
    d, c3 = rig(seed, kind, b), AC.config("d3")
    d3 = B.decide({"rng": d["rng"], "cams": d["start"], "input": d["input"]}, c3)
    r = D5.judge(d["input"], d["late"], d3, SC.DESIGN, c3.edges, d["arm"], cfg)
    g = d3["diagnostics"]
    cams = d3["cams"] or [AC.Camera.from_dict(c) for c in g.get("rejected_cams", [])]
    x = {"seed": seed, "kind": kind, "note": d["note"], "d5": r["status"], "reasons": r["reasons"], "d3": d3["status"], "values": r["values"], "pose_mm": g.get("pose_mm"), "step_mm": g.get("step_mm"), "bad_images": g.get("bad_images")}
    x["truth"] = truth(cams, d, b) if cams else None
    x["without_plate"] = "NOT_CALIBRATED" if [w for w in r["reasons"] if not w.startswith("arm lengths")] else "CALIBRATED"
    return x


# ------------------------------------------------------------------------------------------- counting
def bad(x) -> bool:
    return x["truth"] is not None and x["truth"]["worst"] > 1.0


def near(x) -> bool:
    return bad(x) and x["truth"]["worst"] <= 2.0


def stop(rows) -> str:
    """Stop rule of the protocol."""
    w = [x for x in rows if x["kind"] in COUNTED and x["d5"] == "CALIBRATED" and bad(x)]
    if any(x["truth"]["worst"] > 1.5 for x in w) or len(w) >= 2:
        return "accepted bad rigs: " + "; ".join(f"{x['seed']} {x['kind']} {x['note']}: {x['truth']['worst']}" for x in w)
    r = [x for x in rows if x["kind"] == "ok" and x["d5"] != "CALIBRATED" and not bad(x)]
    return f"{len(r)} undisturbed good rigs refused" if len(r) >= 4 else ""


def plan(rows):
    """The next rig of the fixed order, or None when enough. Looks only at which rigs exist and how many are near."""
    done = {(x["seed"], x["kind"]) for x in rows}
    for r in range(MOST):
        if r >= ROUNDS and all((FIRST + r - 1, k) in done for k in COUNTED):
            a = [x for x in rows if x["kind"] in COUNTED and near(x)]
            if len(a) >= 59 and sum(x["kind"] in GROUP_A for x in a) >= 30:
                return None
        todo = [(FIRST + r, k) for k in COUNTED]
        if r < ROUNDS:
            todo = [(FIRST + 3 * r + j, "ok") for j in range(3)] + todo + [(FIRST + r, k) for k in ARMS]
        for x in todo:
            if x not in done:
                return x
    return None


def upper(k: int, n: int) -> float:
    """One-sided 95 % limit of a rate, k of n."""
    from scipy.stats import beta
    return 1.0 if n == 0 or k >= n else float(beta.ppf(0.95, k + 1, n - k))


def show(rows) -> None:
    print(f"{'kind':11s} rigs | good: accepted | near: accepted | above 1.5: accepted | above 2 | no fit | d3 accepts bad")
    for name, ks in [*[(k, (k,)) for k in KINDS], ("ALL COUNTED", COUNTED), ("group A", GROUP_A)]:
        r = [x for x in rows if x["kind"] in ks]
        if not r:
            continue
        acc = lambda s: sum(x["d5"] == "CALIBRATED" for x in s)  # noqa: E731
        good, nr, far, two = [x for x in r if x["truth"] and not bad(x)], [x for x in r if near(x)], [x for x in r if bad(x) and x["truth"]["worst"] > 1.5], [x for x in r if bad(x) and x["truth"]["worst"] > 2]
        print(f"{name:11s} {len(r):4d} | {len(good):3d}: {acc(good):3d} | {len(nr):3d}: {acc(nr):2d} (<= {100 * upper(acc(nr), len(nr)):.1f} %) | {len(far):3d}: {acc(far):2d} (<= {100 * upper(acc(far), len(far)):.1f} %) | {len(two):3d} | {sum(x['truth'] is None for x in r)} |",
              sum(x["d3"] == "CALIBRATED" and bad(x) for x in r))
    print("stop rule:", stop(rows) or "not met")


def line(x) -> str:
    v, t = x["values"], x["truth"] or {}
    return (f"{x['seed']} {x['kind']:10s} {x['note'][:60]:60s} {'ACC' if x['d5'] == 'CALIBRATED' else 'ref'} worst {t.get('worst')} cube {t.get('cube_mm')} out {t.get('outline_px')} | q {max(v.get('quarters_px', [0]))} "
            f"again {max(v.get('again_px', [0]))} 2sd {max(v.get('two_sd_cube_mm', [0]))} two {v.get('two_sd_between_places_mm')} size {v.get('size_pct')} pose {x['pose_mm']} step {x['step_mm']} {v.get('plate', '')} {[w[:28] for w in x['reasons']]}")


def save(f: Path, d: dict) -> None:
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(d), encoding="utf-8")
    os.replace(tmp, f)


def main() -> None:
    what, t0 = sys.argv[1], time.time()
    if what == "show":
        return show(json.loads((HERE / sys.argv[2] if len(sys.argv) > 2 else COUNT).read_text())["rows"])
    f = COUNT if what == "count" else HERE / (sys.argv[5] if len(sys.argv) > 5 else "results_step22_tuning.json")
    head = {"status": "UNSCORED DEVELOPMENT, SYNTHETIC distances (D47 step 22): not evidence about rendered pictures", "purpose": what, "config": asdict(D5.D5()), "sizes": SIZES}
    if what == "count":
        code = CS.code_state()
        if not code["clean"]:
            raise SystemExit(f"no counting with uncommitted code: {code['differs']}")
        head["commit"] = code["commit"]
    d = json.loads(f.read_text()) if f.exists() else {**head, "rows": []}
    if what == "count" and (d["config"] != head["config"] or json.dumps(d["sizes"]) != json.dumps(head["sizes"])):
        raise SystemExit("settings changed since the first counted rig")
    b = Base()
    if what == "tune":
        a, z = map(int, sys.argv[3].split("-"))
        assert a in TUNING and z in TUNING
        done = {(x["seed"], x["kind"]) for x in d["rows"]}
        todo = iter([(s, k) for s in range(a, z + 1) for k in sys.argv[4].split(",") if (s, k) not in done])
    while time.time() - t0 < float(sys.argv[2]):
        if what == "count" and stop(d["rows"]):
            print("STOP RULE MET:", stop(d["rows"]))
            break
        nxt = plan(d["rows"]) if what == "count" else next(todo, None)
        if nxt is None:
            print("ALL DONE")
            break
        x = one(*nxt, b)
        d["rows"].append(x)
        save(f, d)
        print(line(x), flush=True)
    print(len(d["rows"]), "rigs", round(time.time() - t0), "s, rss MB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024)


if __name__ == "__main__":
    main()
