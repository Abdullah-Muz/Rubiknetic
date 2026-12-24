"""D47 step 20 (DEVELOPMENT; UNSCORED; SCORING SIDE, trial files only): why were so few sticker edges found in the four trial pictures? Every edge that the check
expects is tested against the drawn robot shapes (rays from the label camera), then the finder's own reasons for refusing it are read. No MuJoCo.
Changes nothing. Writes results_step20_trial_look.json."""
from __future__ import annotations

import inspect
import json
import sys
from collections import Counter
from pathlib import Path

if __name__ == "__main__":                                               # as a program only: an import must not switch MuJoCo off for others
    sys.modules["mujoco"] = None
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402

import step18_rig_fit as RF  # noqa: E402
import step19_accept as AC  # noqa: E402
import step19_native as NA  # noqa: E402
import step20_pictures as PI  # noqa: E402
import step20_score_r1 as SC  # noqa: E402
from rubiknetic.perception import edge_pose as EP  # noqa: E402
from rubiknetic.perception.camera import Camera  # noqa: E402


def detailed():
    """The unchanged finder that also returns what it decides on."""
    src = inspect.getsource(NA.NativeCrop.measure)
    end = "        return np.where(np.isfinite(d), d, 0.0), ok & np.isfinite(d)"
    assert src.count(end) == 1
    ns = dict(vars(NA))
    exec("class X:\n" + src.replace(end, "        return d, ok & np.isfinite(d), dict(known=known, cnt=cnt, contrast=a - b, inside=a, border=b, chi=chi)"), ns)  # noqa: S102
    return ns["X"].measure


def near_triangles(path: Path, cam: Camera, mid, reach: float):
    """(A, B, C, shape index) in the world of all robot triangles that may lie in front of the cube."""
    z = np.load(path)
    out = []
    for i in range(len(z["vert_start"]) - 1):
        V = z["vert"][z["vert_start"][i]:z["vert_start"][i + 1]].astype(float) @ z["mat"][0, i].T + z["pos"][0, i]
        T = V[z["face"][z["face_start"][i]:z["face_start"][i + 1]]]
        p, d = cam.project(T.reshape(-1, 3))
        p, d = p.reshape(-1, 3, 2), d.reshape(-1, 3)
        k = (d > 0.02).all(1) & (p.max(1) > mid - reach).all(1) & (p.min(1) < mid + reach).all(1)
        out.append((T[k], np.full(k.sum(), i)))
    T, i = np.concatenate([t for t, _ in out]), np.concatenate([i for _, i in out])
    return T, i, z["name"]


def first_hit(eye, X, T) -> np.ndarray:
    """Index of a triangle between ``eye`` and every point of X, or -1."""
    e1, e2, s = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0], eye - T[:, 0]
    q = np.cross(s, e1)
    out = np.full(len(X), -1)
    for k, x in enumerate(X):
        d = x - eye
        h = np.cross(d, e2)
        a = (e1 * h).sum(1)
        with np.errstate(divide="ignore", invalid="ignore"):
            u, v, t = (s * h).sum(1) / a, (q @ d) / a, (e2 * q).sum(1) / a
        hit = np.flatnonzero((np.abs(a) > 1e-18) & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0) & (t < 0.999))
        if len(hit):
            out[k] = hit[np.argmin(t[hit])]
    return out


def old_share(im, c, Rc, tc, T) -> list[int]:
    """[found, uncovered] edge points of the finder of step 17 (5 points per edge), for comparison."""
    e = EP.edge_points(c, SC.DESIGN, Rc, tc, AC.R.scaled_edges())
    _, ok = EP.measure(im.im.astype(np.float32) / 255.0, e, 1.5, AC.R.scaled_edges())
    free = first_hit(c.pos, e["X"], T) < 0
    return [int((ok & free).sum()), int(free.sum())]


def main() -> None:
    out, stem, cfg, find = HERE / "out", "step18_T_p0", AC.config("d3"), detailed()
    lab = json.loads((out / f"{stem}_labels.json").read_text())
    cams, s = [Camera.from_dict(c) for c in lab["cameras"]], lab["states"][0]
    Rc, tc = np.array(s["cube_pose"]["R"]), np.array(s["cube_pose"]["t"])
    res = []
    for level in ("none", "nominal"):
        pic = PI.load("T", [0], level, AC.R.GAIN, out, n_poses=1)["images"][0]
        for i, c in enumerate(cams):
            e = EP.edge_points(c, SC.DESIGN, Rc, tc, cfg.edges)
            d, ok, g = find(pic[i], e, cfg.edges.ranges_px[-1], cfg.edges)
            mid = c.project(tc[None])[0][0]
            reach = float(np.linalg.norm(c.project(EP.cube_corners(SC.DESIGN, Rc, tc))[0] - mid, axis=1).max())
            T, own, name = near_triangles(out / f"{stem}_robot_labels.npz", c, mid, reach)
            # nine points per edge: middle and +-35 % along it; 2.5 mm inside the sticker, on the edge, 2 mm out on the border
            cen, _, a1, a2 = EP.place(SC.DESIGN, Rc, tc)
            f = e["facelet"]
            o = (e["X"] - cen[f]) / SC.DESIGN.sticker_half                      # unit vector out of the sticker
            along = np.where((np.abs((o * a1[f]).sum(1)) > 0.5)[:, None], a2[f], a1[f])
            hid = np.stack([first_hit(c.pos, e["X"] + 0.35 * 0.013 * u * along + v * o, T) for u in (-1, 0, 1) for v in (-0.0025, 0.0, 0.002)], 1)
            n_hid = (hid >= 0).sum(1)
            rim = (np.abs(((cen[f] - tc) * o).sum(1)) > 0.5 * SC.DESIGN.pitch) & (((cen[f] - tc) * o).sum(1) > 0)      # edge at the rim of the cube's face
            who = Counter(str(name[own[h]]).split("/")[0] for h in hid[hid >= 0])
            r = cfg.edges
            why = []
            for k in range(len(f)):
                if ok[k]:
                    why.append("found")
                elif n_hid[k]:
                    why.append("covered")
                elif not g["known"][k]:
                    why.append("no crossing edge: sticker seen too flat")
                elif g["cnt"][k] < 7:
                    why.append("too few native pixels")
                elif g["contrast"][k] < r.contrast_min:
                    why.append("too dark")
                elif g["border"][k] > r.border_ratio * g["inside"][k]:
                    why.append("border not dark enough")
                elif g["chi"][k] > 0.10 * g["contrast"][k]:
                    why.append("shape of the step")
                else:
                    why.append("other")
            why = np.array([w + (", rim of the face" if rim[k] and w not in ("found", "covered", "no crossing edge: sticker seen too flat") else "") for k, w in enumerate(why)])
            free = n_hid == 0
            row = {"level": level, "camera": i, "cube_px": round(2 * reach), "expected": len(f), "free": int(free.sum()), "partly_covered": int(((n_hid > 0) & (n_hid < 9)).sum()),
                   "fully_covered": int((n_hid == 9).sum()), "covered_by": dict(who.most_common(4)), "found": int(ok.sum()), "found_free": int((ok & free).sum()),
                   "found_covered": int((ok & ~free).sum()),
                   "free_known_inner": [int((ok & free & g["known"] & ~rim).sum()), int((free & g["known"] & ~rim).sum())],
                   "free_known_rim": [int((ok & free & g["known"] & rim).sum()), int((free & g["known"] & rim).sum())],
                   "free_flat": int((free & ~g["known"]).sum()), "old_finder_found_free_share": old_share(pic[i], c, Rc, tc, T), "reasons": dict(Counter(why.tolist())),
                   "inside_level_free": np.round(np.percentile(g["inside"][free], [5, 50, 95]), 3).tolist() if free.any() else None,
                   "contrast_limit": round(r.contrast_min, 3), "sd_found_free_px": round(float(np.std(d[ok & free])), 3) if (ok & free).any() else None,
                   "border_px": np.round(np.percentile(e["border_px"], [5, 50, 95]), 2).tolist(), "inside_px": np.round(np.percentile(e["inside_px"], [5, 50, 95]), 1).tolist(),
                   "mean_px_found": round(float(d[ok].mean()), 3) if ok.any() else None}
            res.append(row)
            print(json.dumps(row))
    (HERE / "results_step20_trial_look.json").write_text(json.dumps({"status": "UNSCORED DEVELOPMENT (D47 step 20), trial pictures only", "rows": res}), encoding="utf-8")


if __name__ == "__main__":
    main()
