"""D47 step 25 (DEVELOPMENT; UNSCORED; spent pictures): edges that know the side walls of the stickers, and what they change. STEP25_SIZE_PROTOCOL.md sections 3 and 4.

``edges(cam, design, R, t, cfg)`` is ``edge_pose.edge_points`` with one difference: where the camera sees the side wall of a sticker, the coloured area does not end at the edge of the upper surface but lower on the wall. The
calculated edge is moved down by WALL times the thickness of the sticker (a size of the cube product, which the fit may know). WALL stands for how bright walls are on average compared with the tops; it cannot be known
beforehand for a real cube and real light. It is taken from R1 only (results_step25_edges.json) and used unchanged for R5 and R6.
**This is not d5.** Nothing that R1, R5 or R6 used is changed; ``with walls():`` exchanges the function only inside this program.

  python step25_repair.py fit SET WALL     the calibration of a set again, with the same programs; WALL 0 has to give the stored one
  python step25_repair.py together         the cube read by all four cameras: as before, and with walls in calibration and reading
  python step25_repair.py cameras          places and focal lengths of the 20 cameras before and after
  python step25_repair.py alone            the cube seen by one camera alone, at the true cameras: error along its line of sight
Results: results_step25_repair.json, results_step25_alone.json, results_step25_together.json"""
from __future__ import annotations

import contextlib
import json
import sys
import time
from pathlib import Path

if __name__ == "__main__":                                               # as a program only: an import must not switch MuJoCo off for others
    sys.modules["mujoco"] = None
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402

from rubiknetic.perception import edge_pose as EP  # noqa: E402
from rubiknetic.perception.cube_model import place  # noqa: E402

WALL = 0.78                                                              # R1, native finder, sensor "nominal": 0.779 +- 0.018
_plain = EP.edge_points


def edges(cam, design, R, t, cfg, wall: float = WALL) -> dict | None:
    e = _plain(cam, design, R, t, cfg)
    if e is None or wall == 0:
        return e
    n3 = place(design, R, t)[1][e["facelet"]]
    seen = (EP._point_jac(cam, e["X"], e["n"]) * n3).sum(1) < 0           # going down the wall moves the edge outwards: the wall is in view
    X = e["X"] - np.where(seen, wall * design.sticker_t, 0.0)[:, None] * n3
    return {**e, "X": X, "uv": cam.project(X)[0]}


@contextlib.contextmanager
def walls(wall: float = WALL):
    """Inside, every part of the calibration that asks ``edge_pose`` for the calculated edges gets those with walls."""
    EP.edge_points = lambda cam, design, R, t, cfg: edges(cam, design, R, t, cfg, wall)
    try:
        yield
    finally:
        EP.edge_points = _plain


# ------------------------------------------------------------------------------------------------- the calibrations again
def along_and_across(est, true) -> list[list[float]]:
    """Per camera: error of its place along and across its line of sight (mm; along: positive = calculated too far from the cube)."""
    out = []
    for a, b in zip(est, true):
        v = 1e3 * (a.pos - b.pos)
        s = float(v @ b.forward)
        out.append([round(-s, 4), round(float(np.linalg.norm(v - s * b.forward)), 4)])
    return out


def fit(name: str, wall: float) -> None:
    import step17_estimate as S
    import step18_rig_fit as RF
    import step19_accept as AC
    import step20_pictures as PI
    import step20_score_r1 as SC
    import step22_d5 as D5
    import step23_score as S23
    import step24_pictures as PN
    import step25_edges as E
    t0 = time.time()
    folder, stem, noise, pattern = E.SETS[name]
    run = "R2" if name.startswith("R6") else name
    p = [PN.load(folder, run, i, stem.format(i), 40, tuple(i if x is None else x for x in noise), pattern, AC.R.GAIN) for i in (0, 1)]
    inp = {"images": p[0]["images"] + p[1]["images"], "grippers": p[0]["grippers"] + p[1]["grippers"], **{k: p[0][k] for k in ("R_gt0", "t_gt0", "size")}}
    cfg = AC.config("d3")
    with walls(wall):
        d3 = RF.calibrate(inp, SC.DESIGN, S.COLOURS, cfg)
        g = d3["diagnostics"]
        est = d3["cams"] or [SC.Camera.from_dict(c) for c in g["rejected_cams"]]
        T = np.array(g["target"]["R"]), np.array(g["target"]["t"])
        H, b = D5.pulls(inp["images"], est, inp["grippers"], *T, SC.DESIGN, cfg.edges)
        size = D5.size_pct(H, b, np.array(g["response"]))
        q = D5.quarters(inp["images"], est, inp["grippers"], *T, SC.DESIGN, cfg.edges)
        mid = np.mean([R @ T[1] + t for R, t in inp["grippers"]], 0)
        sd, two = D5.at_the_cube(H, b, np.array(g["response"]), est, SC.DESIGN, inp["grippers"][0][0] @ T[0], mid)
    lab = [json.loads((folder / f"{stem.format(i)}_labels.json").read_text(encoding="utf-8")) for i in (0, 1)]
    true = [SC.Camera.from_dict(c) for c in lab[0]["cameras"]]
    grip = np.array(lab[0]["states"][0]["cube_in_gripper"]["t"])
    r = {"wall": wall, "size_pct": round(size, 4), "camera_errors": np.round([SC.camera_errors(x, y) for x, y in zip(est, true)], 4).tolist(), "place_along_across_mm": along_and_across(est, true),
         "cube_120_mm": round(S23.cube_error([c.to_dict() for c in est], lab[0]["cameras"], lab), 4), "cube_in_gripper_mm": round(1e3 * float(np.linalg.norm(T[1] - grip)), 4), "residual_px": round(g["rms_px_unrounded"], 4),
         "two_sd_cube_mm": np.round(sd, 4).tolist(), "sd_position_mm": [round(x[2], 4) for x in g["sd_per_camera"]], "quarters_px": np.round(q, 3).tolist(), "pose_mm": g["pose_mm"], "step_mm": g["step_mm"], "d3": d3["reasons"], "seconds": round(time.time() - t0),
         "cams": [c.to_dict() for c in est]}
    f = HERE / "results_step25_repair.json"
    d = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"status": "UNSCORED DEVELOPMENT (D47 step 25): calibrations of spent pictures made again; not d5, not a new reading of R1, R5 or R6"}
    d.setdefault(name, {})[str(wall)] = r
    f.write_text(json.dumps(d, indent=1), encoding="utf-8", newline="\n")
    print(name, json.dumps({k: v for k, v in r.items() if k != "cams"}))


# ------------------------------------------------------------------------------------------------- one camera alone
def alone(wall: float) -> dict:
    """Pose of the cube from one picture each, at the true cameras, from the edges kept by step25_edges.py. Error of its place along the line of sight (positive: too far) and across, in mm; middle over the pictures."""
    import step19_accept as AC
    import step20_score_r1 as SC
    import step25_edges as E
    cfg, out = AC.config("d3").edges, {}
    for name in E.SETS:
        r = np.load(E.OUT / f"step25_edges_{name}.npz")["rows"].astype(float)
        c = {k: r[:, i] for i, k in enumerate(E.COLS)}
        folder, stem, _, _ = E.SETS[name]
        lab = [json.loads((folder / f"{stem.format(p)}_labels.json").read_text(encoding="utf-8")) for p in (0, 1)]
        states, cams, err = [s for x in lab for s in x["states"]], [SC.Camera.from_dict(x) for x in lab[0]["cameras"]], []
        order = np.lexsort((np.arange(len(r)), c["camera"], c["pose"]))
        cut = np.flatnonzero(np.diff(c["pose"][order] * 4 + c["camera"][order])) + 1
        for m in np.split(order, cut):
            k, i = int(c["pose"][m[0]]), int(c["camera"][m[0]])
            R, t = (np.array(states[k]["cube_pose"][x]) for x in ("R", "t"))
            e0, e = _plain(cams[i], SC.DESIGN, R, t, cfg), edges(cams[i], SC.DESIGN, R, t, cfg, wall)
            d = c["nominal_native"][m] - ((e["uv"] - e0["uv"]) * e0["n"]).sum(1)
            ok = c["ok1"][m] > 0
            if ok.sum() < 20:
                continue
            Jp = EP._point_jac(cams[i], e["X"], e["n"])
            J = np.c_[Jp, np.cross(e["X"] - t, Jp)][ok]
            x, _, w = E.robust(J @ np.diag([1e-3] * 3 + [1 / 30] * 3), d[ok])
            v = (cams[i].pos - t) / np.linalg.norm(cams[i].pos - t)
            s = -float(x[:3] @ v)
            err.append((i, s, float(np.linalg.norm(x[:3] + s * v)), 1e3 * float(np.linalg.norm(cams[i].pos - t))))
        a = np.array(err)
        out[name] = {"pictures": len(a), "along_mm_median": round(float(np.median(a[:, 1])), 3), "along_mm_per_camera": [round(float(np.median(a[a[:, 0] == i, 1])), 3) for i in range(4)], "along_mm_90_pct": round(float(np.quantile(np.abs(a[:, 1]), 0.9)), 3),
                     "across_mm_median": round(float(np.median(a[:, 2])), 3), "distance_mm": round(float(a[:, 3].mean()))}
    return out


# ------------------------------------------------------------------------------------------------- the cube read by all four cameras
def stored(name: str) -> list:
    """The four cameras as the finished tests judged them (d3's joint fit; d5 of 585c3edc)."""
    from rubiknetic.perception.camera import Camera
    f = {"R1": "step18_s1_R1_p0+1_nominal.json", "R5": "step18_s1_R5_p0+1_nominal.json"}.get(name) or f"R6/rig{name[-1]}/verdict_d5.json"
    d = json.loads((HERE / "out" / f).read_text(encoding="utf-8"))
    return [Camera.from_dict(c) for c in d.get("cams_judged") or d["cams"] or d["diagnostics"]["rejected_cams"]]


def together(name: str, cams: list | None, wall: float) -> dict:
    """The cube of every pose read from its four pictures: place and turn that fit the found edges best, with these cameras (None: the true ones) and edges with or without walls. Error against the labels. The found edges are
    those of step25_edges.py; only the calculated ones change."""
    import step19_accept as AC
    import step20_score_r1 as SC
    import step25_edges as E
    cfg = AC.config("d3").edges
    r = np.load(E.OUT / f"step25_edges_{name}.npz")["rows"].astype(float)
    c = {k: r[:, i] for i, k in enumerate(E.COLS)}
    folder, stem, _, _ = E.SETS[name]
    lab = [json.loads((folder / f"{stem.format(p)}_labels.json").read_text(encoding="utf-8")) for p in (0, 1)]
    states, true = [s for x in lab for s in x["states"]], [SC.Camera.from_dict(x) for x in lab[0]["cameras"]]
    use, err, corner = cams or true, [], []
    for k, s in enumerate(states):
        R, t, A, b = np.array(s["cube_pose"]["R"]), np.array(s["cube_pose"]["t"]), [], []
        for i in range(4):
            m = np.flatnonzero((c["pose"] == k) & (c["camera"] == i))
            e0 = _plain(true[i], SC.DESIGN, R, t, cfg)
            n3 = place(SC.DESIGN, R, t)[1][e0["facelet"]]
            seen = (EP._point_jac(true[i], e0["X"], e0["n"]) * n3).sum(1) < 0
            X = e0["X"] - np.where(seen, wall * SC.DESIGN.sticker_t, 0.0)[:, None] * n3
            ok = c["ok1"][m] > 0
            J = EP._point_jac(use[i], X, e0["n"])
            A.append(np.c_[J, np.cross(X - t, J)][ok])
            b.append((((e0["uv"] - use[i].project(X)[0]) * e0["n"]).sum(1) + c["nominal_native"][m])[ok])
        x, _, _ = E.robust(np.concatenate(A) @ np.diag([1e-3] * 3 + [1 / 30] * 3), np.concatenate(b))
        err.append(x[:3])
        corner.append(1e3 * EP.displacement(SC.DESIGN, EP.exp_so3(x[3:] / 30) @ R, t + 1e-3 * x[:3], R, t))
    err, corner = np.array(err), np.array(corner)
    n = np.linalg.norm(err, axis=1)
    return {"place_mm_median": round(float(np.median(n)), 4), "place_mm_largest": round(float(n.max()), 4), "place_mm_constant_part": np.round(np.median(err, 0), 4).tolist(), "corner_mm_median": round(float(np.median(corner)), 4),
            "corner_mm_largest": round(float(corner.max()), 4)}


def all_together() -> None:
    import step25_edges as E
    from rubiknetic.perception.camera import Camera
    new = json.loads((HERE / "results_step25_repair.json").read_text(encoding="utf-8"))
    out = {"status": "UNSCORED DEVELOPMENT (D47 step 25): the cube read by four cameras, spent pictures"}
    for name in E.SETS:
        out[name] = {"true cameras, edges as before": together(name, None, 0.0), "true cameras, edges with walls": together(name, None, WALL), "calibrated and read as before": together(name, stored(name), 0.0)}
        if "cams" in new.get(name, {}).get(str(WALL), {}):
            cams = [Camera.from_dict(x) for x in new[name][str(WALL)]["cams"]]
            out[name]["calibrated and read with walls"] = together(name, cams, WALL)
        for k, v in out[name].items():
            print(name, k, v, flush=True)
    f = HERE / "results_step25_together.json"
    f.write_text(json.dumps({**(json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}), **out}, indent=1), encoding="utf-8", newline="\n")


def cameras() -> None:
    """All 20 cameras of the five sets, as judged and with walls: place along and across the line of sight, focal length, place of the cube within 120 mm (key cameras_along_across_mm)."""
    import step20_score_r1 as SC
    import step23_score as S23
    import step25_edges as E
    from rubiknetic.perception.camera import Camera
    new, res, a, b = json.loads((HERE / "results_step25_repair.json").read_text(encoding="utf-8")), {}, [], []
    for name in E.SETS:
        folder, stem, _, _ = E.SETS[name]
        lab = [json.loads((folder / f"{stem.format(p)}_labels.json").read_text(encoding="utf-8")) for p in (0, 1)]
        true, old = [Camera.from_dict(c) for c in lab[0]["cameras"]], stored(name)
        neu = [Camera.from_dict(c) for c in new[name][str(WALL)]["cams"]]
        row = [np.c_[np.array(along_and_across(e, true)), [100 * (x.f / y.f - 1) for x, y in zip(e, true)]] for e in (old, neu)]
        a.append(row[0])
        b.append(row[1])
        res[name] = {"before": row[0][:, :2].tolist(), "after": row[1][:, :2].tolist(), "focal_pct_before": row[0][:, 2].round(4).tolist(), "focal_pct_after": row[1][:, 2].round(4).tolist(),
                     "cube_120_before": round(S23.cube_error([c.to_dict() for c in old], lab[0]["cameras"], lab), 4), "cube_120_after": new[name][str(WALL)]["cube_120_mm"]}
    rms = lambda v: round(float(np.sqrt((v ** 2).mean())), 3)  # noqa: E731
    res["all_20_cameras"] = {k: {"rms_place_mm": round(float(np.sqrt((v[:, :2] ** 2).sum(1).mean())), 3), "rms_along": rms(v[:, 0]), "mean_along": round(float(v[:, 0].mean()), 3), "rms_across": rms(v[:, 1]), "rms_focal_pct": rms(v[:, 2]),
                                 "largest_focal_pct": round(float(np.abs(v[:, 2]).max()), 3)} for k, v in (("before", np.concatenate(a)), ("after", np.concatenate(b)))}
    f = HERE / "results_step25_together.json"
    f.write_text(json.dumps({**json.loads(f.read_text(encoding="utf-8")), "cameras_along_across_mm": res}, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps(res["all_20_cameras"]))


if __name__ == "__main__":
    if sys.argv[1] == "together":
        all_together()
    elif sys.argv[1] == "cameras":
        cameras()
    elif sys.argv[1] == "fit":
        fit(sys.argv[2], float(sys.argv[3]))
    else:
        d = {"status": "UNSCORED DEVELOPMENT (D47 step 25), one picture at a time, true cameras, spent pictures", **{str(w): alone(w) for w in (0.0, WALL)}}
        (HERE / "results_step25_alone.json").write_text(json.dumps(d, indent=1), encoding="utf-8", newline="\n")
        for w in ("0.0", str(WALL)):
            for k, v in d[w].items():
                print(w, k, v)
