"""D47 step 20 (DEVELOPMENT; UNSCORED): writes MADE-UP R1 files (ray-cast pictures of step 18, not renders) into a scratch folder, to try the whole chain
fit -> verdict -> scoring before R1 exists. Refuses the real output folder.
  python step20_made_up.py make FOLDER PART | fit FOLDER 0|0+1 | score FOLDER | refuse FOLDER     (refuse: marks set A as refused, for the joint fit)"""
from __future__ import annotations

import json
import resource
import sys
import time
from pathlib import Path

if __name__ == "__main__":                                               # as a program only: an import must not switch MuJoCo off for others
    sys.modules["mujoco"] = None
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402


def make(out: Path, part: int, run: str = "R1", n: int = 40) -> None:
    import step18_render_plan as P
    import step18_synth as SY
    rng = np.random.default_rng([47, 20, 1])
    cams = SY.true_rig(rng)
    w, dt = SY.random_rotation(rng, 1.3), rng.uniform(-1.5e-3, 1.5e-3, 3)
    light = np.array([0.3, -0.2, 0.93])
    grip = SY.gripper_poses(np.random.default_rng([47, 20, 2, part]), n, 0.12, 35.0)
    rgb, st, lb, pos, mat = [], [], [], [], []
    v = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float)
    f = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])
    boxes = [(np.array(a), np.array(b)) for a, b in SY.FINGERS]
    for k, (Rg, tg) in enumerate(grip):
        R, t = Rg @ w @ SY.R_GT0, Rg @ (SY.T_GT0 + dt) + tg
        rows = {}
        for i, c in enumerate(cams):
            rows[P.CAMS[i]] = {"e0.4": len(rgb)}
            rgb.append(SY.cast(c, R, t, Rg @ SY.R_GT0, Rg @ SY.T_GT0 + tg, light, gain=P.S1_EXPOSURE))
        st.append({"pose": k, "rows": rows, "exposure": {c: [P.S1_EXPOSURE] for c in P.CAMS}, "gripper_pose": {"R": Rg.tolist(), "t": tg.tolist()}})
        lb.append({"truth_facelets": "".join(f for f, _ in SY.SLOTS), "cube_pose": {"R": R.tolist(), "t": t.tolist()}, "cube_in_gripper": {"R": (Rg.T @ R).tolist(), "t": (Rg.T @ (t - tg)).tolist()}})
        F = Rg @ SY.R_GT0
        mat.append([F] * len(boxes))
        pos.append([F @ ((a + b) / 2) + Rg @ SY.T_GT0 + tg for a, b in boxes])
    out.mkdir(parents=True, exist_ok=True)
    stem = f"step18_{run}_p{part}"
    np.savez_compressed(out / f"{stem}_images.npz", rgb=np.stack(rgb))
    np.savez_compressed(out / f"{stem}_robot_labels.npz", vert=np.concatenate([v * (b - a) / 2 for a, b in boxes]).astype(np.float32),
                        face=np.concatenate([f] * len(boxes)).astype(np.int32), vert_start=8 * np.arange(len(boxes) + 1), face_start=12 * np.arange(len(boxes) + 1),
                        pos=np.array(pos), mat=np.array(mat), name=np.array(["made up"] * len(boxes)))
    head = {"status": "MADE UP", "run": run, "part": part}
    (out / f"{stem}_labels.json").write_text(json.dumps({**head, "cameras": [c.to_dict() for c in cams], "states": lb}))
    (out / f"{stem}_inputs.json").write_text(json.dumps(
        {**head, "nominal_cube_in_gripper": {"R": SY.R_GT0.tolist(), "t": SY.T_GT0.tolist()}, "states": st}))


def main() -> None:
    t0, what, out = time.time(), sys.argv[1], Path(sys.argv[2]).resolve()
    if HERE in (out, *out.parents):
        raise SystemExit("made-up files never go into the experiment folder")
    if what == "make":
        make(out, int(sys.argv[3]))
    elif what == "fit":
        import step18_s1_from_renders as S1
        S1.main(["R1", sys.argv[3], "nominal"], out)
    elif what == "refuse":
        f = out / "step18_s1_R1_p0_nominal.json"
        f.write_text(json.dumps({**json.loads(f.read_text()), "status": "NOT_CALIBRATED", "reasons": ["MADE UP"]}))
    elif what == "score":
        import step20_score_r1 as SC
        r = SC.score("nominal", out)
        print(json.dumps({k: v for k, v in r.items() if k not in ("lines", "per_camera")}))
    print(what, round(time.time() - t0), "s, rss MB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024)


if __name__ == "__main__":
    main()
