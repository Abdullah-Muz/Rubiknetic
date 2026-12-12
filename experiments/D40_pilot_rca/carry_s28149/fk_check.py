"""D40 carry RCA: static FK check of the J3 wrap hypothesis (one MuJoCo model load, mj_kinematics only, no mj_step).

Arm A's base is the world origin in the two-arm scene (two_arm.py: A is the parent spec), so A's gripper-base FK on
the arm-only model is directly comparable with the trace's A gripper-base world position (columns 19-21).
H1 (wrap): at carry start A's joints are q_rt = q_grasp unwound to q_app (J3 = q_grasp J3 + 2 pi); the first carry
segment commands q_rt -> wp1, i.e. J3 through -2 pi. Prediction: the trace's A positions in 279.91..280.7 s lie near
the FK curve of q_rt + s (wp1 - q_rt), s in [0, 1] (a closed loop returning to the start).
H0 (no wrap): A starts at q_grasp (= wp0); the first segment is a < 0.1 rad step; A moves < ~30 mm in 0.17 s.
"""
import json
from pathlib import Path

import mujoco
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
XML = ROOT / "third_party_cad/robot/generated/xarm7_g2_1305+.xml"
PLAN = ROOT / "experiments/D28_g4_planner/results/compiled/pilot_d10/seq_528149.json"
RES = ROOT / "experiments/E9_scored_g4/pilot_d10/run/results/D10"
ARM = [f"joint{i}" for i in range(1, 8)]

m = mujoco.MjModel.from_xml_path(str(XML))
d = mujoco.MjData(m)
qa_adr = [m.jnt_qposadr[m.joint(j).id] for j in ARM]
b = m.body("xarm_gripper_base_link").id


def fk(q):
    d.qpos[:] = 0
    d.qpos[qa_adr] = q
    mujoco.mj_kinematics(m, d)
    return d.xpos[b].copy() * 1e3


ops = json.loads(PLAN.read_text(encoding="utf-8"))["ops"]
c13 = ops[13]["plan"]["chosen"]
qg, qa = np.array(c13["q_grasp"]), np.array(c13["q_app"])
w = np.array(ops[14]["plan"]["chosen"]["waypoints"])
q_rt = qg.copy()
for j in (0, 2, 4, 6):
    q_rt[j] += 2 * np.pi * np.round((qa[j] - qg[j]) / (2 * np.pi))

z = np.load(RES / "s28149.trace.npz")
P = [str(p) for p in z["phases"]]
tr = z["tr"]
T = tr[tr[:, 1] == P.index("C2_carry#3")]
win = T[(T[:, 0] >= 279.91) & (T[:, 0] <= 280.70)]
A = win[:, 19:22]

out = {"q_grasp": qg.round(4).tolist(), "q_app": qa.round(4).tolist(), "q_runtime_inferred": q_rt.round(4).tolist(),
       "wp0": w[0].round(4).tolist(), "wp1": w[1].round(4).tolist(),
       "fk_q_grasp_mm": fk(qg).round(2).tolist(), "fk_q_rt_mm": fk(q_rt).round(2).tolist(),
       "trace_A_at_carry_start_mm": T[0, 19:22].round(2).tolist()}
for name, q0 in (("H1_wrap", q_rt), ("H0_nowrap", qg)):
    s = np.linspace(0, 1, 721)
    curve = np.array([fk(q0 + si * (w[1] - q0)) for si in s])
    dist = np.array([np.min(np.linalg.norm(curve - a, axis=1)) for a in A])
    out[name] = {"curve_extent_mm": float(np.max(np.linalg.norm(curve - curve[0], axis=1)).round(1)),
                 "trace_to_curve_dist_mm": {"median": float(np.median(dist).round(1)), "p90": float(np.percentile(dist, 90).round(1)),
                                            "max": float(dist.max().round(1))}}
out["trace_A_extent_mm_279.91_280.70"] = float(np.max(np.linalg.norm(A - A[0], axis=1)).round(1))
(Path(__file__).parent / "fk_check.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
print(json.dumps(out, indent=1))
