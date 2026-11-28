"""D27 step 1 (UNSCORED; G5 preparation): render the D21 three-camera rig on the G2 two-arm scene.

Per pilot seed (29800-29999 only):
  * the G2 scene (trials.configure with the seed's start draw: cube offset +-1 mm, layer misalignment +-1 deg), with
    stickers and the visual environment on (both physics-invariant, P-110 / D18);
  * VISUAL SCRAMBLE: the physical cubies start at home (the frozen scene builds a solved cube and no frozen file is
    edited). The sticker geoms are re-coloured so the cube SHOWS a reachable state: random_scramble(20, seed) applied
    to the logical cube; the sticker on cubie body h facing f gets the colour that the scrambled cube shows at slot
    (h, f). Stickers are visual only (no mass, no collision), so the physics is the same as the G2 scene;
  * snapshots: t0 (arm A holds, B open at its pre-grasp pose), after arm B's approach (B open at the grasp), after
    one physical U move (B open, rolled back);
  * three RGB 640x480 renders per snapshot (cameras from common.CAMERAS).

Outputs (not read by the estimator except images/):
  images/seed_<s>.npz  -- rgb[snapshot, camera, H, W, 3] uint8 and the snapshot names (ESTIMATOR INPUT)
  labels/seed_<s>.json -- ground truth from the simulator (LABELS ONLY): per snapshot the 54 facelet colours (from
                          sticker geom poses and the re-colour map), the logical expectation, and per camera the
                          visible fraction of every facelet's sticker (segmentation with and without the robots, as
                          D21). Segmentation and geom ids are never estimator input.
  png/                 -- a few PNGs for inspection.
Usage (WSL, repo root): MUJOCO_GL=egl python experiments/D27_colour_reader/render.py --seeds 29800-29809
"""
from __future__ import annotations

import argparse
import copy
import importlib.util
import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("MUJOCO_GL", "egl")
import mujoco  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import common as C  # noqa: E402

spec = importlib.util.spec_from_file_location("trials", HERE.parents[0] / "E8_scored_g2" / "trials.py")
T = importlib.util.module_from_spec(spec)
sys.modules["trials"] = T
spec.loader.exec_module(T)
from rubiknetic.cube_logic import GeometricCube, HOME_POSITIONS, parse, random_scramble, to_string  # noqa: E402
from rubiknetic.cube_physics.m1_model import cubie_name  # noqa: E402

SCRAMBLE_LEN = 20
FACE_RGBA = T.TA.FACE_RGBA


def recolour(m, g: GeometricCube) -> dict[int, str]:
    """Sticker geom on physical cubie body h facing f (at home) <- colour the scrambled state shows at slot (h, f)."""
    shown = dict(zip(C.FACELETS, C.logical_facelets(g)))
    colour = {}
    for h in HOME_POSITIONS:
        for f, n in C.FACE_NORMAL.items():
            if np.dot(h, n) != 1:
                continue
            gid = m.geom(f"{cubie_name(h)}_st{f}").id
            c = shown[(f, tuple(h))]
            m.geom_rgba[gid] = FACE_RGBA[c]
            colour[gid] = c
    return colour


def truth_facelets(m, d, colour: dict[int, str], geom: dict) -> list[str]:
    """Ground truth (simulator, labels only): the colour now at every facelet slot, from sticker geom poses."""
    core = m.body("core").id
    Rc, pc = d.xmat[core].reshape(3, 3), d.xpos[core]
    hh = (geom["pitch"] - geom["gap"]) / 2 + geom["sticker_t"] / 2
    at = {}
    for gid, c in colour.items():
        v = Rc.T @ (d.geom_xpos[gid] - pc)
        Rg = d.geom_xmat[gid].reshape(3, 3)
        ax = Rc.T @ Rg[:, int(np.argmin(m.geom_size[gid]))]
        n = np.round(ax * np.sign(ax @ v)).astype(int)
        p = np.round((v - n * hh) / geom["pitch"]).astype(int)
        key = (C.NORMAL_FACE[tuple(n)], tuple(int(x) for x in p))
        assert key not in at, key
        at[key] = c
    return [at[k] for k in C.FACELETS]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="29800-29809")
    ap.add_argument("--png", type=int, default=1, help="write PNGs for the first N seeds")
    a = ap.parse_args()
    lo, hi = (int(x) for x in a.seeds.split("-"))
    assert 29800 <= lo <= hi <= 29999, "pilot seeds 29800-29999 only"
    (HERE / "images").mkdir(exist_ok=True)
    (HERE / "labels").mkdir(exist_ok=True)
    (HERE / "png").mkdir(exist_ok=True)
    geom = C.cube_geometry()
    for k, seed in enumerate(range(lo, hi + 1)):
        t_wall = time.perf_counter()
        T.configure({}, T.start_draw(seed))
        T.TA.STICKERS, T.TA.ENV = True, True
        r = T.TA.TwoArm(T.L, T.HC, T.DEFAULTS["grip"])
        m, d = r.m, r.d
        scramble = random_scramble(SCRAMBLE_LEN, seed)
        g0 = GeometricCube().apply_all(scramble)
        colour = recolour(m, g0)
        snaps = [("t0", d.qpos.copy(), g0)]
        r.approach()
        snaps.append(("approach", d.qpos.copy(), g0))
        pm = r.move(parse("U")[0])
        snaps.append(("after_U", d.qpos.copy(), g0.apply(parse("U")[0])))
        T.MagnetSystem.uninstall()

        # renderers: RGB; segmentation with and without the robots (labels only)
        robot_roots = {m.body("link_base").id, m.body("B_link_base").id}
        root = lambda gg: m.body_rootid[m.geom_bodyid[gg]]  # noqa: E731
        m_hidden = copy.copy(m)
        for gg in range(m.ngeom):
            if root(gg) in robot_roots:
                m_hidden.geom_group[gg] = 5
        opt = mujoco.MjvOption()
        for gi in range(6):
            opt.geomgroup[gi] = 1 if gi < 5 else 0
        ren = mujoco.Renderer(m, C.H, C.W)
        seg = mujoco.Renderer(m, C.H, C.W)
        seg_h = mujoco.Renderer(m_hidden, C.H, C.W)
        seg.enable_segmentation_rendering()
        seg_h.enable_segmentation_rendering()
        dd = mujoco.MjData(m)
        fovy = float(m.vis.global_.fovy)
        cams = []
        for az, el in C.CAMERAS:
            cam = mujoco.MjvCamera()
            cam.type = mujoco.mjtCamera.mjCAMERA_FREE
            cam.lookat[:] = C.LOOKAT
            cam.distance, cam.azimuth, cam.elevation = C.DIST, az, el
            cams.append(cam)
        rgb = np.zeros((len(snaps), len(cams), C.H, C.W, 3), np.uint8)
        lab = {"seed": seed, "scramble": to_string(scramble), "start_draw": T.start_draw(seed), "fovy_deg": fovy,
               "u_move_record": {k: pm.get(k) for k in ("turn_error_deg", "ok_all", "jam_stop")} if isinstance(pm, dict)
               else None, "snapshots": [], "camera_check": []}
        for si, (name, q, glog) in enumerate(snaps):
            dd.qpos[:] = q
            mujoco.mj_forward(m, dd)
            truth = truth_facelets(m, dd, colour, geom)
            logical = C.logical_facelets(glog)
            # slot -> sticker geom now there (labels only)
            slot_geom = {}
            core = m.body("core").id
            Rc, pc = dd.xmat[core].reshape(3, 3), dd.xpos[core]
            hh = (geom["pitch"] - geom["gap"]) / 2 + geom["sticker_t"] / 2
            for gid in colour:
                v = Rc.T @ (dd.geom_xpos[gid] - pc)
                ax = Rc.T @ dd.geom_xmat[gid].reshape(3, 3)[:, int(np.argmin(m.geom_size[gid]))]
                n = np.round(ax * np.sign(ax @ v)).astype(int)
                p = np.round((v - n * hh) / geom["pitch"]).astype(int)
                slot_geom[C.FACELET_INDEX[(C.NORMAL_FACE[tuple(n)], tuple(int(x) for x in p))]] = gid
            vis = []
            centroids = []
            for ci, cam in enumerate(cams):
                ren.update_scene(dd, camera=cam)
                rgb[si, ci] = ren.render()
                if si == 0:
                    gl = ren.scene.camera[0]
                    lab["camera_check"].append({"pos": list(map(float, gl.pos)), "forward": list(map(float, gl.forward)),
                                                "up": list(map(float, gl.up)),
                                                "frustum": [float(gl.frustum_near), float(gl.frustum_bottom),
                                                            float(gl.frustum_top), float(gl.frustum_center),
                                                            float(gl.frustum_width)]})
                seg.update_scene(dd, camera=cam, scene_option=opt)
                seg_h.update_scene(dd, camera=cam, scene_option=opt)
                s1, s2 = seg.render(), seg_h.render()
                gmask1 = s1[..., 1] == int(mujoco.mjtObj.mjOBJ_GEOM)
                gmask2 = s2[..., 1] == int(mujoco.mjtObj.mjOBJ_GEOM)
                ids1 = np.where(gmask1, s1[..., 0], -1)
                ids2 = np.where(gmask2, s2[..., 0], -1)
                n1 = np.bincount(ids1[ids1 >= 0].ravel(), minlength=m.ngeom)
                n2 = np.bincount(ids2[ids2 >= 0].ravel(), minlength=m.ngeom)
                vf, cen = [], []
                for fi in range(54):
                    gid = slot_geom[fi]
                    vf.append([int(n1[gid]), int(n2[gid])])
                    if n2[gid] > 0 and si == 0:
                        rr, cc = np.nonzero(ids2 == gid)
                        cen.append([fi, float(cc.mean() + 0.5), float(rr.mean() + 0.5)])
                vis.append(vf)
                centroids.append(cen)
            lab["snapshots"].append({"name": name, "truth": truth, "logical": logical,
                                     "truth_matches_logical": truth == logical,
                                     "sticker_pixels_with_without_robots": vis,
                                     **({"sticker_centroids_no_robots": centroids} if si == 0 else {})})
        np.savez_compressed(HERE / "images" / f"seed_{seed}.npz", rgb=rgb,
                            snapshots=np.array([s[0] for s in snaps]), cameras=np.array(C.CAMERAS))
        lab["wall_s"] = time.perf_counter() - t_wall
        (HERE / "labels" / f"seed_{seed}.json").write_text(json.dumps(lab))
        if k < a.png:
            for si, (name, _, _) in enumerate(snaps):
                for ci, (az, el) in enumerate(C.CAMERAS):
                    C.write_png(HERE / "png" / f"seed{seed}_{name}_az{az}_el{el}.png", rgb[si, ci])
        print(seed, name, "truth==logical", [s["truth_matches_logical"] for s in lab["snapshots"]],
              f"{lab['wall_s']:.0f} s", flush=True)
        for rr_ in (ren, seg, seg_h):
            rr_.close()


if __name__ == "__main__":
    main()
