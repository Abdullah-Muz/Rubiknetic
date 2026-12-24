"""Revision 9: a table for another robot is refused (U1), a gap in the way is not measured (U2), two upper lines (U3), the blind test. No MuJoCo, no made-up tours: runs in seconds."""
from __future__ import annotations

import json

import numpy as np
import pytest

import blind_slide_test as B
import expected_slide as X
import registered_form as RF
import rescore_form as SF
import slip_interface as SI
from rubiknetic.perception import slip as SL

TABLE = json.loads(X.TABLE.read_text())
NOW = {k: v if not k.endswith("_blobs") else v[-1] for k, v in TABLE.items() if k in X.settings_now()}


def test_the_table_fits_its_own_settings_and_no_others(monkeypatch):
    assert X.problems(TABLE, NOW) == [] and len(NOW) == 14
    for k, v in NOW.items():
        other = {**NOW, k: v + 1 if isinstance(v, (int, float)) else "0" * len(v)}
        assert len(X.problems(TABLE, other)) == 1 and len(X.problems(TABLE, {**NOW, k: None})) == 1 and len(X.problems({a: b for a, b in TABLE.items() if a != k}, NOW)) == 1, k
        monkeypatch.setattr(X, "settings_now", lambda other=other: other)
        assert RF.slide_problems() and RF.code_problems({"code": {}}, {}) == RF.slide_problems()             # runner and verdict ask through here
    monkeypatch.setattr(X, "settings_now", lambda: NOW)
    assert RF.slide_problems() == []


@pytest.fixture
def checkout(tmp_path):
    """The texts of today, with made-up robot files."""
    import hashlib
    for f in X.PROGRAMS.values():
        (tmp_path / f).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / f).write_bytes((X.REPO / f).read_bytes())
    said = dict(TABLE)
    for k, f in (("robot_model_sha256", ".xml"), ("gripper_calibration_sha256", "_gripper_calibration.json")):
        p = tmp_path / (X.ROBOT + f)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(k)
        said[k] = hashlib.sha256(k.encode()).hexdigest()
    now = X.settings_now(tmp_path)
    for k in X.PROGRAMS:
        said[k] = [now[k]]
    t = tmp_path / "experiments/D59_g5_closed_loop/results/expected_slide.json"
    t.parent.mkdir(parents=True)
    t.write_text(json.dumps(said))
    return tmp_path, said


@pytest.mark.parametrize("f, old, new, key", [("tour_git_blobs", "CARRY_T = 6.0", "CARRY_T = 4.0", "carry_time_s"), ("trial_git_blobs", '"grip": 20.0', '"grip": 25.0', "grip_force_N"),
                                              ("trial_git_blobs", "SIM_DT = 0.0005", "SIM_DT = 0.001", "timestep_s"), ("compiler_git_blobs", "import", "import ", None)])
def test_both_scorers_read_the_same_settings_from_the_texts(checkout, f, old, new, key):
    root, said = checkout
    assert X.problems(said, X.settings_now(root)) == [] == SF._foreign_table(root)
    p = root / X.PROGRAMS[f]
    s = p.read_text(encoding="utf-8")
    assert old in s
    p.write_text(s.replace(old, new, 1), encoding="utf-8")
    a, b = X.problems(said, X.settings_now(root)), SF._foreign_table(root)
    assert len(a) == len(b) == (1 if key is None else 2) and (key is None or any(key in x for x in b)), (a, b)


def test_another_robot_or_none_is_refused_by_both(checkout):
    root, said = checkout
    p = root / (X.ROBOT + ".xml")
    p.write_text("way II")
    assert len(X.problems(said, X.settings_now(root))) == 1 == len(SF._foreign_table(root))
    p.unlink()
    assert "missing today" in X.problems(said, X.settings_now(root))[0]
    with pytest.raises(OSError):                                    # ``refusals`` turns it into a refusal
        SF._foreign_table(root)


def test_a_look_without_a_gripper_pose_is_a_gap_for_reader_and_detector():
    import test_review_revision8 as R8
    t, way = X.Table.load(), R8.WAY
    ref = (np.eye(3), R8.HOLD)
    now = t.moved_reference(ref, way)
    assert t.slip(ref, now, way, SL.change)[0] < 1e-9 and t.slip(ref, now, [way[0], None, way[2]], SL.change) is None and t.slip(ref, ref, [way[0], None, way[0]], SL.change) is None
    d = SI.Step18Detector()
    d.new_grasp(0, "A")
    pt = lambda g, n: SI.SlipPoint(0, "A", g, (way[0][0], way[0][1] + way[0][0] @ R8.HOLD), (f"i{n}",))  # noqa: E731
    assert [d.step(pt(g, n)) for n, g in enumerate((way[0], way[0], None, way[0]))] == [SI.UNKNOWN, SI.OK, SI.UNKNOWN, SI.UNKNOWN]


def test_the_two_upper_lines():
    row = lambda mm: {"+y+z>+x+y": {"carries": 9, "tours": 9, "slide_mm": [0, 0, mm], "turn_deg": [0, 0, 0]}}  # noqa: E731
    assert X.Table(row(1.99)).rows and not X.Table(row(2.0)).rows
    import test_review_revision8 as R8
    t, ref = X.Table.load(), (np.eye(3), R8.HOLD)
    usual = t.moved_reference(ref, R8.WAY)
    most = 1e3 * (usual[1] - ref[1])
    assert 2.9 < np.linalg.norm(most) < 3.2 and t.slip(ref, usual, R8.WAY, SL.change)[0] < 1e-9          # two usual carries are no slip
    out = most / np.linalg.norm(most)
    at = lambda mm: t.slip(ref, (usual[0], ref[1] + 1e-3 * mm * out), R8.WAY, SL.change)[0]  # noqa: E731
    assert at(3.9) < 1.5 and at(4.1) == pytest.approx(4.1)                                                  # 1.1 mm beside the usual place, but 4.1 mm from where it was gripped


def test_the_rule_of_the_blind_test():
    t = X.Table.load()
    kinds = sorted(t.rows)
    rows = [{"kind": kinds[i % 5], "mm": t.rows[kinds[i % 5]][0] + [0.3, 0, 0], "deg": t.rows[kinds[i % 5]][1], "tour": "x", "phase": "y"} for i in range(45)]
    assert B.judge(rows, 10, t)["result"] == "PASS" and B.judge(rows, 9, t)["result"] == B.judge(rows[:39], 10, t)["result"] == "INCOMPLETE"
    far = [*rows[:-1], {**rows[-1], "mm": rows[-1]["mm"] + [0.3, 0, 0]}]
    strange = [{**r, "kind": "+x+y>+z+y"} if i < 3 else r for i, r in enumerate(rows)]
    assert B.judge(far, 10, t)["result"] == "FAIL" == B.judge(strange, 10, t)["result"]
    import hashlib
    assert hashlib.sha256(X.TABLE.read_bytes().replace(b"\r\n", b"\n")).hexdigest() == B.FROZEN
