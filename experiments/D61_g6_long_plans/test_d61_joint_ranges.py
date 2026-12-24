"""D61: own kinematics and the question of the joint ranges. MuJoCo is blocked. Needs only files of this branch, except the last test (records; D61_PR3_ROOT)."""
import sys

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import json  # noqa: E402
import os  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import joint_kinematics as K  # noqa: E402
import joint_range_study as S  # noqa: E402

REACH = json.loads(S.REACH.read_bytes())
ROOT = Path(os.environ.get("D61_PR3_ROOT", "/mnt/c/dev/Rubiknetic"))


@pytest.mark.parametrize("arm,sensor_mm", [("A", 0.0), ("B", 35.0)])
def test_360_stored_poses_come_out(arm, sensor_mm):
    ps = list(S.poses(REACH, arm))
    k = K.Arm.from_pose(*ps[0][1:])
    assert len(ps) == 360 and np.allclose(k.tool_p * 1000, [0, 0, sensor_mm], atol=0.02)
    for _, q, p, R in ps:
        x, Rx = k.fk(q)
        assert np.linalg.norm(x - p) < 5e-5 and np.degrees(np.linalg.norm(K.rotvec(R @ Rx.T))) < 0.01


def test_solution_reaches_the_pose_and_respects_the_ranges():
    a = S.arm_a(REACH)
    for _, q, p, R in list(S.poses(REACH, "A"))[::40]:
        x, ep, er = a.solve(p, R, np.array(q) + 0.05, K.SPEC)
        assert not K.outside(x)[0] and (ep > K.IK_POS or np.linalg.norm(a.fk(x)[0] - p) < 1.1e-4)


def test_ranges_and_outside():
    assert np.degrees(K.SPEC[[1, 3, 5]]).round(6).tolist() == [[-117, 116], [-6, 225], [-97, 180]]
    q = np.zeros(7)
    assert not K.outside(q)[0]
    for j, v in ((1, 116.01), (1, -117.01), (3, -6.01), (5, 180.01)):
        x = q.copy()
        x[j] = np.radians(v)
        assert K.outside(x)[0]
    q[1] = np.radians(118)
    assert K.outside(q)[0] and not K.outside(q, K.URDF)[0]


def test_every_grasp_of_the_registered_steps_has_a_stored_solution_inside():
    used = {g for e in S.L.M.LP.FrozenPlanner().allowed for g in e[1:] if str(g).startswith("COAX")}
    for arm in "AB":
        for gid, q, _, _ in S.poses(REACH, arm):
            if gid in used:
                assert not K.outside(q)[0], gid


@pytest.mark.skipif(not (ROOT / "experiments/E9_scored_g4/pilot_r3/run/results/PR3").is_dir(), reason="the records are not here")
def test_records_and_corrected_carries():
    r = S.records(ROOT)
    assert [(r[k]["carries_outside"], r[k]["carries"], r[k]["arm_A"]["units_outside_1305"]["joint_2"]) for k in ("D10", "PR2", "PR3")] == [(2, 28, 2), (6, 53, 3), (9, 51, 5)]
    assert all(r[k][a]["units_outside_1305"][j] == 0 for k in ("D10", "PR2", "PR3") for a in ("arm_A", "arm_B") for j in ("joint_4", "joint_6"))
    c = S.corrected(ROOT)
    assert sum(x["uses"] for x in c["affected_solved_again"]) == 17 and all(x["solved_inside"] for x in c["affected_solved_again"])
