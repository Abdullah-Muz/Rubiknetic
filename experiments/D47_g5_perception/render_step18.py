"""D47 step 18 renders R1-R4, changed in step 19 (DEVELOPMENT; UNSCORED). WRITTEN BUT NOT RUN: the rendering part was never executed.

Kinematics only (mj_forward, never mj_step). The lists come from ``step18_render_plan.py``. Refuses, at the start
and before every state, unless the decision log on main closes PR3, no runner of this project is alive and 6 GB are available. One process renders one part (at most 160).

  python render_step18.py T --check                        READY, or the reasons why not; MuJoCo is not imported
  python render_step18.py all --dry-run                    lists every state, seed, camera and frame; MuJoCo is not imported
  python render_step18.py T --part 0                       trial: one state, never fitted or scored (STEP20 section 9.2)
  python render_step18.py R1|R2 --part P                   S1 target set (R2: three moved rigs)
  python render_step18.py R1b --part P                     second try of R1 with 160 chosen poses, parts 0 to 3 (STEP21_R1B_PROTOCOL.md)
  python render_step18.py T5 --part 0; R5 --part P; R5M --part 0      the trial state once more; successor of R1, parts 0 to 2; one camera moved on purpose (STEP23_R5_PROTOCOL.md)
  python render_step18.py R3|R4 --part P --calibration F   pose test / slip pairs; F = calibration made by step18_s1_from_renders.py

Outputs in out/: step18_<R>_p<P>_images.npz (not committed), ..._inputs.json (estimator side) and ..._labels.json (scoring side:
true cube pose matrix, camera poses and intrinsics, cube-in-gripper transform). Inputs name the cameras cam0-cam3 only.
R1 and R2 also write ..._robot_labels.npz (scoring side: the drawn robot shapes and their world pose in every state, for the silhouette line).
R1 part 0 is set A, part 1 is set B; B is rendered only after d3 refused A (STEP20_R1_PROTOCOL.md). R2 to R4 need a good R1 score.
..._render_log.txt keeps every start, picture checksum and stop; a repeated part must give the same pictures.
Run in WSL from the worktree root with LP_NUM_THREADS=1 MUJOCO_GL=egl OMP_NUM_THREADS=1 PYTHONPATH=src.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from dataclasses import replace
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import step18_render_plan as P  # noqa: E402
import step20_code_state as CS  # noqa: E402

RUNS = ("T", "R1", "R2", "R3", "R4")
SCORE = HERE / "results_step20_r1_score_nominal.json"


def dry_run(runs) -> dict:
    plans = {r: P.plan(r) for r in runs}
    n = P.check(plans)
    for r in runs:
        for x in plans[r]:
            extra = {k: v for k, v in x.items() if k not in ("id", "part", "seed", "state", "frames")}
            print(x["id"], "part", x["part"], "seed", x["seed"], x["state"], extra, "frames",
                  " ".join(f"{c}:{f}" for c, f in x["frames"]))
    tot = sum(n.values())
    out = {"dry_run": True, "renders_at_most": n, "total_at_most": tot, "processes": sum(P.PARTS[r] for r in runs),
           "minutes": [round(tot * s / 60, 1) for s in P.S_PER_RENDER],
           "seeds": sorted({x["seed"] for p in plans.values() for x in p}), "mujoco_imported": sys.modules.get("mujoco") is not None}
    print(json.dumps(out))
    return out


def good_r1(score: Path = SCORE) -> dict:
    """The R1 score, or SystemExit unless d3 accepted and every line was met."""
    r = json.loads(score.read_text(encoding="utf-8")) if score.exists() else {}
    if r.get("d3") != "CALIBRATED" or r.get("good") is not True or r.get("level") != "nominal" or r.get("decides") is not True:
        raise SystemExit("R2 to R4 need an R1 that was accepted and scored good at the nominal sensor")
    return r


def load_s1_calibration(path: str | None, score: Path = SCORE):
    """The camera file made from images, if it is the one that was scored good. The simulator's design file is refused."""
    if not path:
        raise SystemExit("R3 and R4 need --calibration with a file made by stage S1")
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    if d.get("made_by") != "step18_rig_fit" or d.get("status") != "CALIBRATED" or len(d.get("cams") or []) != 4:
        raise SystemExit("not a valid stage S1 calibration file")
    if d.get("run") != "R1" or d.get("level") != "nominal" or d.get("parts") not in ([0], [0, 1]) or d.get("settings") != "d3":
        raise SystemExit("R3 and R4 use the unmoved rig: only an R1 result at the nominal sensor with settings d3 is accepted")
    if good_r1(score).get("s1_file_sha256") != hashlib.sha256(Path(path).read_bytes()).hexdigest():
        raise SystemExit("this is not the calibration file that was scored")
    from rubiknetic.perception.camera import Camera
    return [Camera.from_dict(c) for c in d["cams"]]


def set_b_allowed(out: Path = HERE / "out") -> None:
    f = out / "step18_s1_R1_p0_nominal.json"
    if not f.exists() or json.loads(f.read_text(encoding="utf-8"))["status"] != "NOT_CALIBRATED":
        raise SystemExit("set B of R1 is rendered only after d3 refused set A at the nominal sensor")


def render(run: str, part: int, calibration: str | None) -> None:
    if run in ("R1", "R1b", "R5", "R5M"):
        import step20_gate as G
        if G.trial_problems():                                               # also without the launcher a stopped trial cannot be passed over
            raise SystemExit(f"{run} is not rendered: " + "; ".join(G.trial_problems()))
    if run in ("R5", "R5M") and not (HERE / "out/step23_trial_ok.json").exists():
        raise SystemExit("R5 is not rendered before its trial has passed")
    if run == "R5M" and not (HERE / "out/step18_s1_R5_p0+1_nominal.json").exists():
        raise SystemExit("the moved camera is rendered only after the verdict on R5")
    if run == "R1" and part == 1:
        set_b_allowed()
    if run in ("R2", "R3", "R4"):
        good_r1()
    why = P.refusals()
    if why:
        raise SystemExit("REFUSED: " + "; ".join(why))
    P.check({r: P.plan(r) for r in ((run,) if run in ("R1b", "R5", "T5", "R5M") else RUNS)})
    items = [x for x in P.plan(run) if x["part"] == part]
    if not items:
        raise SystemExit("no such part")
    stem = HERE / "out" / f"step18_{run}_p{part}"
    if stem.with_name(stem.name + "_inputs.json").exists():
        raise SystemExit("this part exists already")
    est_cams = load_s1_calibration(calibration) if run in ("R3", "R4") else None
    log = P.RenderLog(stem.with_name(stem.name + "_render_log.txt"))
    try:
        code = CS.code_state()
        log.write(commit=code["commit"], clean=code["clean"])
        if not code["clean"]:
            raise SystemExit(f"no render with uncommitted code: {code['differs']}")
        _render(run, part, items, stem, est_cams, log)
    except BaseException as e:
        log.write(stopped=f"{type(e).__name__}: {e}"[:300])
        raise
    log.write(finished=log.n)


def _render(run: str, part: int, items: list[dict], stem: Path, est_cams, log) -> None:
    target_set, stream = run in ("T", "T5", "R1", "R1b", "R5", "R5M", "R2"), "R1" if run in ("T", "T5", "R1b") else run       # T, T5, R1b: poses of the R1 kind
    os.environ.setdefault("MUJOCO_GL", "egl")
    import mujoco

    import render_probe as RP
    import robot_fk as FK
    from rubiknetic.cube_logic import GeometricCube, random_scramble
    from rubiknetic.perception import colour as C
    from rubiknetic.perception import exposure as X
    from rubiknetic.perception import facelets as FL
    from rubiknetic.perception.camera import free_camera, free_camera_params
    from rubiknetic.perception.cube_model import CubeDesign

    late = CS.code_state()                                                  # now the simulator side is loaded too
    if not late["clean"]:
        raise SystemExit(f"no render with uncommitted code: {late['differs']}")
    t_all = time.time()
    ik0 = json.loads(RP.RECORD.read_text())["scene"]["ik"]
    m, p, info, _, _, _ = RP.TA.build(1.0, 0.30, 0.8)
    fk = FK.RobotFK(m)
    d, d_ik = mujoco.MjData(m), mujoco.MjData(m)
    design = CubeDesign(float(p.pitch), float(p.gap), float(RP.TA.STICKER_HALF), float(RP.TA.STICKER_T))
    model = C.ColourModel(tuple("URFDLB"), np.array([RP.TA.FACE_RGBA[k][:3] for k in "URFDLB"], float))
    fovy = float(m.vis.global_.fovy)
    th = float(RP.TA.LY.calib()["theta_at_calib_width_rad"])
    core_adr = m.jnt_qposadr[m.joint("core_free").id]
    C0 = np.array(info["cube_centre"], float)
    mujoco.mj_forward(m, d)
    R_nom = d.xmat[m.body("core").id].reshape(3, 3).copy()
    ARM = RP.TA.bm.ARM_JOINTS
    base = m.body("xarm_gripper_base_link").id
    lo, hi = m.jnt_range[[m.joint(j).id for j in ARM]].T
    a_root, cube_root = m.body("link_base").id, m.body("core").id
    fingers = {m.body(f"{x}_{y}").id for x in ("left", "right") for y in ("finger", "outer_knuckle", "inner_knuckle")}
    light0 = (m.light_diffuse.copy(), m.light_specular.copy(), m.light_ambient.copy(), m.vis.headlight.diffuse.copy(),
              m.vis.headlight.ambient.copy(), m.vis.headlight.specular.copy())

    def expose(e: float) -> None:
        m.light_diffuse[:], m.light_specular[:], m.light_ambient[:] = light0[0] * e, light0[1] * e, light0[2] * e
        m.vis.headlight.diffuse[:], m.vis.headlight.ambient[:], m.vis.headlight.specular[:] = (
            light0[3] * e, light0[4] * e, light0[5] * e)

    def pose_robot(js: dict) -> None:
        d.qpos[:] = m.qpos0
        for name, val in js.items():
            d.qpos[m.jnt_qposadr[m.joint(name).id]] = val

    def joints(arm_b: str, qa=None) -> dict:
        js = FK.robot_joint_state(arm_b, ik0, th, fk.b_qpos0(), 0.6)
        if qa is not None:
            js.update({j: float(q) for j, q in zip(ARM, qa)})
        return js

    def robot_contacts() -> set:
        """Contacting body pairs with arm A or the cube; the cube against itself and against the fingers that hold it is left out."""
        out = set()
        for i in range(d.ncon):
            b = [int(m.geom_bodyid[g]) for g in (d.contact[i].geom1, d.contact[i].geom2)]
            roots = [int(m.body_rootid[x]) for x in b]
            held = cube_root in roots and (roots[0] == roots[1] or fingers & set(b))
            if (a_root in roots or cube_root in roots) and not held:
                out.add(tuple(sorted(b)))
        return out

    js_a = lambda js: [js[j] for j in ARM]  # noqa: E731

    pose_robot(joints("B_away"))
    d.qpos[core_adr:core_adr + 3] = C0
    d.qpos[core_adr + 3:core_adr + 7] = RP.quat(R_nom)
    mujoco.mj_forward(m, d)
    contacts0 = robot_contacts()
    Rg0, pg0 = d.xmat[base].reshape(3, 3).copy(), d.xpos[base].copy()

    plan = json.loads((HERE / "results_step19_reach.json").read_text(encoding="utf-8"))
    hold = float(np.linalg.norm(C0 - pg0))

    def place(R, t, seeds):
        """Joint angles of arm A for a gripper pose, or None if it is not reached or touches something."""
        q, ep, er = RP.TA.LY.ik(m, d_ik, "xarm_gripper_base_link", t, R, [np.array(s) for s in seeds])
        if ep > 1e-5 or er > 1e-3 or np.degrees(np.minimum(q - lo, hi - q).min()) < 2.0:
            return None
        pose_robot(joints("B_away", q))
        d.qpos[core_adr:core_adr + 3] = t + R @ Rg0.T @ (C0 - pg0)
        d.qpos[core_adr + 3:core_adr + 7] = RP.quat(R @ Rg0.T @ R_nom)
        mujoco.mj_forward(m, d)
        return q if robot_contacts() <= contacts0 else None

    def reach(x: dict):
        """Joint angles of arm A for a pose: the draw found by step19_arm.py or step21_poses.py, or the first later draw without contact."""
        seed, k = x["seed"], x.get("draw", x["pose"])
        known = {"attempt": 0, "q": x["q"]} if run in ("R1b", "R5", "R5M") else plan["poses"][f"{'T' if run == 'T5' else run}/{seed}"][k]
        for a in range(known["attempt"], P.CANDIDATES):
            dc, dR = P.arm_target(seed, stream, k, a)
            q = place(dR @ Rg0, C0 + dc + dR @ (pg0 - C0), [known["q"], ik0["A"]["q"]])
            if q is not None:
                return q, a
        raise RuntimeError(f"pose {k}: no reachable draw in {P.CANDIDATES}")

    def carry_grasp(name: str):
        q = place(*P.grasp_pose(name, C0, hold), [plan["carries"][name]["q"]])
        if q is None:
            raise RuntimeError(f"grasp {name} is not reached without contact")
        return q

    move = P.rig_move(items[0]["seed"]) if run == "R2" else np.zeros((4, 3))
    cams = [free_camera(P.CAMS[i], RP.LOOKAT, RP.DIST * (1 + move[i, 2]), az + move[i, 0], el + move[i, 1], RP.W, RP.H, fovy)
            for i, (az, el) in enumerate(RP.FIXED.values())]
    if run == "R5M":                                                        # shifted across its line of sight, not turned
        i, mm = P.MOVED
        cams[i] = replace(cams[i], pos=cams[i].pos + 1e-3 * mm * cams[i].right)
    ren = mujoco.Renderer(m, RP.H, RP.W)
    images: list[np.ndarray] = []
    limit = sum(len(x["frames"]) for x in items)

    def shoot(i: int, e: float) -> int:
        if len(images) >= limit:
            raise RuntimeError("render budget exceeded")
        cp = free_camera_params(cams[i].pos, cams[i].pos + 0.4 * cams[i].forward)
        cam = mujoco.MjvCamera()
        cam.type = mujoco.mjtCamera.mjCAMERA_FREE
        cam.lookat[:] = cp["lookat"]
        cam.distance, cam.azimuth, cam.elevation = cp["distance"], cp["azimuth"], cp["elevation"]
        expose(e)
        ren.update_scene(d, camera=cam)
        images.append(ren.render().copy())
        expose(1.0)
        log.picture(images[-1])
        return len(images) - 1

    rots = P.lattice_rotations()
    inputs, labels = [], []
    shape_pos, shape_mat = [], []                                           # world poses of the drawn robot shapes, scoring side
    for x in items:
        for wait in range(21):                                           # at most 10 minutes for memory; anything else stops at once
            why = P.refusals()
            if not why:
                break
            if wait == 20 or any("GB available" not in w for w in why):
                raise SystemExit(f"STOPPED before {x['id']} after {len(images)} renders, nothing saved: " + "; ".join(why))
            time.sleep(30)
        seed, qa, attempt = x["seed"], None, 0
        if target_set:
            qa, attempt = reach(x)
            cube, O = GeometricCube(), np.eye(3)
            off = P.grip_offset(P.R1_SEEDS[0] if run == "R1" else P.plan(run)[0]["seed"] if run in ("R1b", "R5", "R5M") else seed, stream)     # one grasp per rig; all parts of R1, and of R1b, share it
        else:
            cube, O = GeometricCube().apply_all(list(random_scramble(25, seed))), rots[x["orientation"]]
            off = P.grip_offset(seed, run, x["view"]) if run == "R3" else P.grip_offset(seed, run, x["k"])
            if run == "R4":
                if x["check"] == 1:
                    s = P.slip(seed, x["k"], x["kind"])
                    off = (off[0] + s[0], s[1] @ off[1])
                if x["carry_deg"]:
                    qa = carry_grasp(x["grasp"])
        js = joints(x["arm_B"], qa)
        pose_robot(js)
        mujoco.mj_forward(m, d)
        Rg, pg = d.xmat[base].reshape(3, 3).copy(), d.xpos[base].copy()     # from joint angles
        W = Rg @ Rg0.T                                                      # turn of the gripper from its nominal pose
        R_cmd, t_cmd = W @ O @ R_nom, pg + W @ (C0 - pg0)
        R_true, t_true = W @ off[1] @ O @ R_nom, t_cmd + W @ off[0]
        d.qpos[core_adr:core_adr + 3] = t_true
        d.qpos[core_adr + 3:core_adr + 7] = RP.quat(R_true)
        RP.set_cubies(m, d, cube)
        mujoco.mj_forward(m, d)
        ta, tb, tc = RP.labels_from_cubies(m, d, design.pitch), RP.labels_from_stickers(m, d, design), FL.from_geometric(cube)
        assert ta == tb == tc, "label routes disagree"
        if target_set:
            shape_pos.append(d.geom_xpos[fk.geoms].copy())
            shape_mat.append(d.geom_xmat[fk.geoms].reshape(-1, 3, 3).copy())
        rows, ex = {}, {}
        for i, c in enumerate(P.CAMS):
            if target_set:
                rows[c] = {f"e{P.S1_EXPOSURE}": shoot(i, P.S1_EXPOSURE)}
                ex[c] = [P.S1_EXPOSURE]
            else:
                r0 = shoot(i, 1.0)
                e, _ = X.choose_exposure(images[r0], est_cams[i], design, R_cmd, t_cmd, model, 1.0)
                rows[c] = {"meter": r0, "exposed": shoot(i, e) if e < 1.0 else None}
                ex[c] = [1.0, float(e)]
        inputs.append({"id": x["id"], "rows": rows, "exposure": ex, "commanded_cube_pose": {"R": R_cmd.tolist(), "t": t_cmd.tolist()},
                       "robot_joint_state": js, "gripper_pose": {"R": Rg.tolist(), "t": pg.tolist()},
                       **{k: x[k] for k in ("pose", "view", "pair", "check") if k in x}})
        labels.append({**{k: v for k, v in x.items() if k != "frames"}, "attempt": attempt, "truth_facelets": "".join(ta),
                       "cube_pose": {"R": R_true.tolist(), "t": t_true.tolist()},
                       "joints_A": js_a(js), "cube_in_gripper": {"R": (Rg.T @ R_true).tolist(), "t": (Rg.T @ (t_true - pg)).tolist()},
                       "arm_moved": bool(qa is not None)})
        print(x["id"], "renders", len(images), flush=True)
    ren.close()
    img = np.stack(images)
    np.savez_compressed(stem.with_name(stem.name + "_images.npz"), rgb=img)
    head = {"status": "UNSCORED DEVELOPMENT (D47 step 18)", "run": run, "part": part}
    # nominal place of the cube in the gripper: grasp design, not a label
    nominal = {"R": (Rg0.T @ R_nom).tolist(), "t": (Rg0.T @ (C0 - pg0)).tolist()}
    if shape_pos:
        nv, nf = ([0, *np.cumsum([len(x[j]) for x in fk.local])] for j in (0, 1))
        np.savez_compressed(stem.with_name(stem.name + "_robot_labels.npz"), vert=np.concatenate([v for v, _ in fk.local]).astype(np.float32),
                            face=np.concatenate([f for _, f in fk.local]).astype(np.int32), vert_start=np.array(nv), face_start=np.array(nf),
                            pos=np.array(shape_pos), mat=np.array(shape_mat), name=np.array(fk.part_names))
    stem.with_name(stem.name + "_labels.json").write_text(json.dumps(
        {**head, "note": "TEST LABELS ONLY; never estimator input", "cameras": [c.to_dict() for c in cams],
         "rig_move_deg_deg_rel": move.tolist(), "states": labels}), encoding="utf-8")
    (HERE / f"step18_{run}_p{part}_manifest.json").write_text(json.dumps(
        {**head, "renders": len(images), "wall_s": round(time.time() - t_all, 1), "mujoco_version": mujoco.__version__,
         "seeds": sorted({x["seed"] for x in items}), "images_sha256": hashlib.sha256(img.tobytes()).hexdigest()}), encoding="utf-8")
    # last: this file says that the part is complete
    stem.with_name(stem.name + "_inputs.json").write_text(json.dumps(
        {**head, "note": "estimator side", "nominal_cube_in_gripper": nominal, "states": inputs}), encoding="utf-8")

def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("run", choices=(*RUNS, "R1b", "R5", "T5", "R5M", "all"))
    ap.add_argument("--part", type=int)
    ap.add_argument("--calibration")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--check", action="store_true", help="only say whether rendering is allowed now")
    a = ap.parse_args(argv)
    if a.dry_run:
        dry_run(RUNS if a.run == "all" else (a.run,))
        return
    if a.check:
        why = P.refusals()
        print("READY" if not why else "NOT READY: " + "; ".join(why))
        raise SystemExit(1 if why else 0)
    if a.run == "all" or a.part is None:
        raise SystemExit("render one run and one part per process")
    render(a.run, a.part, a.calibration)


if __name__ == "__main__":
    main()
