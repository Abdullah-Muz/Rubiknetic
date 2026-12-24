"""Review of D59 revision 9 (2026-12-24; DEVELOPMENT; UNSCORED). Strict expected failures are open findings V1 to V6 of REVIEW_REVISION_4_2026-12-24.md. No MuJoCo, no records."""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace as NS

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import blind_slide_test as B  # noqa: E402
import carry_slide_study as C  # noqa: E402
import expected_slide as X  # noqa: E402
import slip_interface as SI  # noqa: E402
from test_review_revision8 import HOLD, WAY, gripper, seen  # noqa: E402

hole = lambda why: pytest.mark.xfail(strict=True, raises=AssertionError, reason=why)  # noqa: E731


def verdicts(*looks):
    det = SI.Step18Detector()
    det.new_grasp(0, "A")
    return [det.step(SI.SlipPoint(0, "A", g, c, (f"i{n}",))) for n, (g, c) in enumerate(looks)]


@pytest.mark.parametrize("way", [
    pytest.param([WAY[0], gripper("+z", "+x")], id="kind not in the table"),
    pytest.param([WAY[0], None, WAY[0]], id="a gap in the way")])
@hole("V1: the 4 mm line needs no table, but it is not asked when the table has no answer")
def test_V1_the_upper_line_holds_without_the_table(way):
    looks = [(way[0], seen(way[0], [0, 0, 0]))] + [(g, None if g is None else seen(g, [0, 0, 8.0])) for g in way[1:]]
    assert verdicts(*looks)[-1] == SI.SLIP


@hole("V2: 1 mm is 'allowed' by the plan; after two usual carries it is named slip, with perfect cameras")
def test_V2_an_allowed_slip_after_two_carries_is_no_slip():
    usual = X.Table.load().moved_reference((np.eye(3), HOLD), WAY)
    d = 1e3 * (usual[1] - HOLD)
    d = d * (1 + 1.0 / np.linalg.norm(d))
    assert verdicts((WAY[0], seen(WAY[0], [0, 0, 0])), (WAY[1], None), (WAY[2], seen(WAY[2], d, usual[0])))[-1] == SI.OK


@hole("V4: the robot model is looked up under a fixed name, not under the one that the tour loads (layout.robot_path)")
def test_V4_another_robot_file_is_noticed(tmp_path):
    for f in (*X.PROGRAMS.values(), "experiments/D18_two_arm_m7/layout.py"):
        (tmp_path / f).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / f).write_bytes((X.REPO / f).read_bytes())
    for end in (".xml", "_gripper_calibration.json"):
        p = tmp_path / (X.ROBOT + end)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("the old robot")
    before = X.settings_now(tmp_path)
    p.with_name("way_II.xml").write_text("the new robot")
    f = tmp_path / "experiments/D18_two_arm_m7/layout.py"
    text = f.read_text(encoding="utf-8")
    assert "xarm7_g2_1305+.xml" in text, "the case no longer fits layout.py"
    f.write_text(text.replace("xarm7_g2_1305+.xml", "way_II.xml"), encoding="utf-8")
    assert X.settings_now(tmp_path) != before


@hole("V5: a carry in which the cube is lost is left out of the blind test without a word")
def test_V5_a_lost_cube_is_counted(monkeypatch):
    names = ["P1", "C2_carry"]
    monkeypatch.setattr(C, "build_schedule", lambda *a: NS(candidates=[NS(phase=n, o_point=1) for n in names], phases=[NS(name=n) for n in names]))
    monkeypatch.setattr(C.L, "grasp_numbers", lambda s: {n: (0, "A") for n in names})
    at = lambda *p: {"A": {"R": np.eye(3).tolist(), "p_mm": list(p)}}  # noqa: E731
    plan = {"ops": [], "steps": [{"kind": "reorient", "R_after": np.eye(3).tolist()}]}
    held = {"phase_end_core_pose": {"P1": at(0, 0, 170), "C2_carry": at(0, 0, 171)}}
    lost = {"phase_end_core_pose": {"P1": at(0, 0, 170), "C2_carry": at(280, 1271, -4838)}}
    assert len(C.slides({"t": C.looks(held, plan)})) == 1, "the made-up tour does not fit the code"
    assert len(C.slides({"t": C.looks(lost, plan)})) == 1


@hole("V6: checkout, hold and fault are taken on trust; a tour that is not one of the counted ones passes")
def test_V6_the_tool_reads_hold_fault_and_commit_from_the_record():
    text = Path(B.__file__).read_text(encoding="utf-8")
    assert all(x in text for x in ('"hold"', '"fault"', '"manifest_commit"'))
