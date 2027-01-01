"""D47 step 20 (DEVELOPMENT; UNSCORED): the trial files through the whole chain, saving included. STEP20_R1_PROTOCOL.md section 10.5. **No fit and no score of
the trial:** the one real state is copied into a separate folder, the fit program must refuse it for lack of motion and save that, and the scoring gets
the label cameras moved by a known 0.5 mm and must return this number and write its report.
  python step20_walk.py [FOLDER WITH THE TRIAL FILES]     writes step20_walk_ok.json there; exit 1 if anything is not as expected"""
from __future__ import annotations

import json
import math
import resource
import shutil
import sys
import time
from pathlib import Path

if __name__ == "__main__":                                               # as a program only: an import must not switch MuJoCo off for others
    sys.modules["mujoco"] = None
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402

import step17_estimate as S  # noqa: E402  (sizes and colours only)
import step18_rig_fit as RF  # noqa: E402
import step18_s1_from_renders as S1  # noqa: E402
import step19_accept as AC  # noqa: E402
import step20_pictures as PI  # noqa: E402
import step20_score_r1 as SC  # noqa: E402

KNOWN_MM = 0.5


def strict(path: Path) -> dict:
    """The file read back as plain JSON; NaN and Infinity are refused."""
    def bad(x):
        raise ValueError(f"{path.name} holds {x}")
    return json.loads(path.read_text(encoding="utf-8"), parse_constant=bad)


def copies(out: Path, to: Path, n: int) -> None:
    """The trial state n times, in the form of set A. One corner pixel tells the pictures apart."""
    a = "step18_T_p0"
    rgb = np.load(out / f"{a}_images.npz")["rgb"]
    big = np.concatenate([rgb] * n)
    for k in range(len(big)):
        big[k, 0, 0] = (k % 251, k // 251, 7)
    np.savez_compressed(to / "step18_R1_p0_images.npz", rgb=big)
    d = strict(out / f"{a}_inputs.json")
    st = []
    for k in range(n):
        s = json.loads(json.dumps(d["states"][0]))
        s["pose"] = k
        s["rows"] = {c: {e: r + 4 * k for e, r in v.items()} for c, v in s["rows"].items()}
        st.append(s)
    (to / "step18_R1_p0_inputs.json").write_text(json.dumps({**d, "run": "R1", "states": st}))
    lab = strict(out / f"{a}_labels.json")
    (to / "step18_R1_p0_labels.json").write_text(json.dumps({**lab, "run": "R1", "states": lab["states"] * n}))
    z = np.load(out / f"{a}_robot_labels.npz")
    np.savez_compressed(to / "step18_R1_p0_robot_labels.npz", **{k: np.concatenate([z[k]] * n) if k in ("pos", "mat") else z[k] for k in z.files})


def edge_fit_ends(folder: Path, lab: dict, k: int = 13) -> bool:
    """Start values, edge fit and uncertainty on the real pictures: do they run to their end, and can the result be saved? One state cannot give a
    calibration, so the numbers mean nothing: **none is returned, printed or kept** (protocol section 10.9). Errors of the program come through."""
    from dataclasses import replace

    from rubiknetic.perception.camera import Camera
    inp = PI.load("R1", [0], "nominal", AC.R.GAIN, folder)
    inp.pop("facts")
    inp["images"], inp["grippers"] = inp["images"][:k], inp["grippers"][:k]
    cfg = replace(AC.config("d3"), min_tilt_deg=0.0, min_move_mm=0.0)     # only here: otherwise the lack of motion ends it at once
    whole = RF.calibrate(inp, SC.DESIGN, S.COLOURS, cfg)
    g = lab["states"][0]["cube_in_gripper"]
    fit = RF.fit_rig_edges(inp["images"], [Camera.from_dict(c) for c in lab["cameras"]], inp["grippers"], SC.DESIGN, np.array(g["R"]), np.array(g["t"]), cfg)
    R0, t0 = (np.array(lab["states"][0]["cube_pose"][x]) for x in ("R", "t"))
    sd = RF.leave_one_out_sd(fit, SC.DESIGN, R0, t0)
    text = json.dumps(S1.plain([{"cams": whole["cams"] and [c.to_dict() for c in whole["cams"]], "reasons": whole["reasons"], "diagnostics": whole["diagnostics"]}, sd,
                                RF.pose_shifts(fit).tolist(), [c.to_dict() for c in fit["cams"]]]), allow_nan=False)
    return whole["status"] in ("CALIBRATED", "NOT_CALIBRATED") and len(text) > 0


def walk(out: Path) -> dict:
    t0, home, n = time.time(), out / "step20_walk", PI.N_POSES
    shutil.rmtree(home, ignore_errors=True)
    tests, sec = {}, {}
    # ---- scoring with a known answer
    s = home / "score"
    s.mkdir(parents=True)
    copies(out, s, n)
    lab = strict(s / "step18_R1_p0_labels.json")
    cams = [dict(c, pos=[p + 1e-3 * KNOWN_MM * f for p, f in zip(c["pos"], c["forward"])]) for c in lab["cameras"]]
    (s / "step18_s1_R1_p0_nominal.json").write_text(json.dumps(
        {"status": "CALIBRATED", "reasons": [], "cams": cams, "note": "MADE UP: label cameras moved by a known distance",
         "diagnostics": {"rms_px": 0.1, "sd_per_camera": np.ones((4, 5)).tolist(), "target": lab["states"][0]["cube_in_gripper"]}}))
    SC.save(SC.score("nominal", s), s / "report.json")
    r = strict(s / "report.json")
    tests["the score returns the known 0.5 mm"] = math.isclose(r["values"]["position_mm"], KNOWN_MM, abs_tol=1e-3)
    tests["all ten lines are measured"] = set(r["values"]) == set(SC.LINES) and None not in r["values"].values()
    tests["edges at the true cameras are reported"] = len(r["edges_at_true_cameras"]) == 4
    tests["cube in the gripper is read right"] = r["cube_in_gripper_error"]["mm"] < 1e-3
    sec["score"] = round(time.time() - t0)
    t1 = time.time()
    tests["start values, edge fit and uncertainty run to their end (no value shown)"] = edge_fit_ends(s, lab, min(n, 13))
    sec["edge fit"] = round(time.time() - t1)
    # ---- the fit program; last, because its guard then blocks labels in this process
    t1, f = time.time(), home / "fit"
    f.mkdir()
    for x in ("images.npz", "inputs.json"):
        shutil.copy(s / f"step18_R1_p0_{x}", f)
    print("walk-through: the refusal below is expected and says nothing about R1")
    S1.main(["R1", "0", "nominal"], f)
    r = strict(f / "step18_s1_R1_p0_nominal.json")
    tests["the fit refuses one repeated state for lack of motion and saves that"] = r["status"] == "NOT_CALIBRATED" and "tilts too small" in " ".join(r["reasons"])
    tests["commit and picture checksum are saved"] = len(r["code"]["commit"]) == 40 and len(r["pictures_sha256"]["0"]) == 64
    tests["the ledger has the verdict"] = [x.get("verdict") for x in S1.ledger(f)][-1] == "NOT_CALIBRATED"
    sec["fit program"] = round(time.time() - t1)
    return {"ok": all(tests.values()), "tests": tests, "seconds": sec, "rss_mb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024}


def main() -> int:
    out = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE / "out"
    r = walk(out)
    print(json.dumps(r, indent=1))
    if r["ok"]:
        (out / "step20_walk_ok.json").write_text(json.dumps(r), encoding="utf-8")
    print("WALK-THROUGH OK" if r["ok"] else "WALK-THROUGH FAILED - stop, do not render set A")
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
