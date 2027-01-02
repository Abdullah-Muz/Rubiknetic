"""Revisions 9 and 10: a table for another robot is refused (U1, V4), a gap in the way is not measured (U2), the upper lines, also without the table and in both scorers (U3, V1, V3), the blind test (V5, V6). No MuJoCo."""
from __future__ import annotations

import json

import numpy as np
import pytest

import blind_slide_test as B
import expected_slide as X
import fake_frames as FF
import fake_loop_executor as F
import loop_records as LR
import loop_rescore as RS
import loop_verdict as V
import registered_form as RF
import rescore_form as SF
import slip_interface as SI
import test_d59_loop as TL
import test_d59_revision7 as R7
from rubiknetic.perception import slip as SL
from test_d59_revision6 import planner  # noqa: F401

TABLE = json.loads(X.TABLE.read_text())
NOW = {k: v if not k.endswith("_blobs") else v[-1] for k, v in TABLE.items() if k in X.settings_now()}
ROBOT = {"file": TABLE["robot_model_file"], "sha256": TABLE["robot_model_sha256"]}


def test_the_table_fits_its_own_settings_and_no_others(monkeypatch):
    assert X.problems(TABLE, NOW) == [] and len(NOW) == 21
    for k, v in NOW.items():
        other = {**NOW, k: v + 1 if isinstance(v, (int, float)) else "0" * len(v)}
        assert len(X.problems(TABLE, other)) == 1 and len(X.problems(TABLE, {**NOW, k: None})) == 1 and len(X.problems({a: b for a, b in TABLE.items() if a != k}, NOW)) == 1, k
        monkeypatch.setattr(X, "settings_now", lambda robot=None, other=other: other)
        assert RF.slide_problems(ROBOT)                               # runner and verdict ask through here
    monkeypatch.setattr(X, "settings_now", lambda robot=None: NOW)
    assert RF.slide_problems(ROBOT) == [] and "does not say which robot" in RF.slide_problems(None)[0]


@pytest.fixture
def checkout(tmp_path):
    """The texts of today, with made-up robot files."""
    import hashlib
    for f in (*X.PROGRAMS.values(), *(p.relative_to(X.REPO).as_posix() for p in (X.REPO / X.CUBE).glob("*.py"))):
        (tmp_path / f).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / f).write_bytes((X.REPO / f).read_bytes())
    said = {**TABLE, "tour_git_blobs": json.loads((X.TABLE.parent / "slide_table_renewed.json").read_text())["tour_git_blobs"]}          # since 2026-12-31 the robot aims; only the renewed table names that program
    for k, f in (("robot_model_sha256", ".xml"), ("gripper_calibration_sha256", "_gripper_calibration.json")):
        p = tmp_path / (X.ROBOT + f)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(k)
        said[k] = hashlib.sha256(k.encode()).hexdigest()
    t = tmp_path / "experiments/D59_g5_closed_loop/results/expected_slide.json"
    t.parent.mkdir(parents=True)
    t.write_text(json.dumps(said))
    return tmp_path, said, X.robot_file(tmp_path / (X.ROBOT + ".xml"))


def test_the_table_in_use_refuses_the_robot_of_today():
    """On purpose (P-308, P-309): the renewed table takes its place only when it has passed its blind test. Until then no registered run can start."""
    now = X.settings_now(robot=ROBOT)["tour_git_blobs"]
    assert now not in TABLE["tour_git_blobs"] and now in json.loads((X.TABLE.parent / "slide_table_renewed.json").read_text())["tour_git_blobs"]
    assert any("another tour program" in x for x in RF.slide_problems(ROBOT))


def both(root, said, robot):
    """What the first and the second scorer say."""
    return X.problems(said, X.settings_now(root, robot)), SF._foreign_table(root, robot)


@pytest.mark.parametrize("f, old, new, key", [("tour_git_blobs", "CARRY_T = 6.0", "CARRY_T = 4.0", "carry_time_s"), ("trial_git_blobs", '"grip": 20.0', '"grip": 25.0', "grip_force_N"), ("trial_git_blobs", '"pad_mu": 0.8', '"pad_mu": 0.5', "pad_friction"),
                                              ("trial_git_blobs", "SIM_DT = 0.0005", "SIM_DT = 0.001", "timestep_s"), ("compiler_git_blobs", "import", "import ", None), ("signals_git_blobs", "import", "import ", None)])
def test_both_scorers_read_the_same_settings_from_the_texts(checkout, f, old, new, key):
    root, said, robot = checkout
    assert both(root, said, robot) == ([], [])
    p = root / X.PROGRAMS[f]
    s = p.read_text(encoding="utf-8")
    assert old in s
    p.write_text(s.replace(old, new, 1), encoding="utf-8")
    a, b = both(root, said, robot)
    assert len(a) == len(b) == (1 if key is None else 2) and (key is None or any(key in x for x in b)), (a, b)


def test_another_robot_is_noticed_by_what_was_really_loaded(checkout):
    """Way II as a new file beside the old one (V4)."""
    root, said, robot = checkout
    new = root / X.FOLDER / "way_II.xml"
    new.write_text("the new robot")
    loaded = X.robot_file(new)
    a, b = both(root, said, loaded)                                     # layout.py still names the old one: the executor's word counts
    assert len(a) == len(b) == 2 and any("robot model file" in x for x in a) and any("robot_model_file" in x for x in b), (a, b)
    layout = root / X.PROGRAMS["layout_git_blobs"]
    layout.write_text(layout.read_text(encoding="utf-8").replace("xarm7_g2_1305+.xml", "way_II.xml"), encoding="utf-8")
    said = {**said, "layout_git_blobs": [X.settings_now(root)["layout_git_blobs"]]}                 # somebody "adds the version openly": the robot check still refuses
    (root / "experiments/D59_g5_closed_loop/results/expected_slide.json").write_text(json.dumps(said))
    a, b = both(root, said, loaded)
    assert len(a) == len(b) == 2 and len(X.problems(said, X.settings_now(root))) == 2, (a, b)
    for got in both(root, said, None):                                  # nothing was said about the robot: the scorers do not guess
        assert got
    cube = next((root / X.CUBE).glob("magnets.py"))
    cube.write_text(cube.read_text(encoding="utf-8") + "\n# changed\n", encoding="utf-8")
    assert len(both(root, said, loaded)[0]) == 3 == len(both(root, said, loaded)[1])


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

    def say(mm, way=R8.WAY):
        d = SI.Step18Detector()
        d.new_grasp(0, "A")
        pose = lambda g, R, x: (g[0] @ R, g[1] + g[0] @ (ref[1] + 1e-3 * x))  # noqa: E731
        d.step(SI.SlipPoint(0, "A", way[0], pose(way[0], np.eye(3), 0 * out), ("0",)))
        for n, g in enumerate(way[1:-1]):
            d.step(SI.SlipPoint(0, "A", g, None, (f"m{n}",)))
        return d.step(SI.SlipPoint(0, "A", way[-1], pose(way[-1], usual[0], mm * out), ("9",))), d.whole[0], d.last
    assert say(3.9)[0] == SI.OK and say(4.1)[0] == SI.SLIP and say(4.1)[1] == pytest.approx(4.1) and say(4.1)[2][0] < 1.5      # 1.1 mm beside the usual place, 4.1 mm from where it was gripped
    unknown = [R8.WAY[0], None, R8.WAY[2]]                                                                                      # no answer of the table: below the line UNKNOWN, above it a slip (V1)
    assert say(3.9, unknown)[0] == SI.UNKNOWN and say(4.1, unknown)[0] == SI.SLIP and say(4.1, unknown)[2] is None


def point(**kw):
    p = {"k": 1, "sim_time": 1.0, "kind": "unchanged", "step": 0, "expected": None, "evidence": "ABSTAIN", "slip": "OK", "slip_mm": 0.1, "slip_deg": 0.1, "whole_mm": 1.5, "whole_deg": 0.2, "decision": "CONTINUE",
         "state": None, "named": None}
    return LR._point_problems(1, {**p, **kw})


def test_the_verdict_in_the_record_fits_both_numbers():
    none = {"slip_mm": None, "slip_deg": None}
    assert point() == [] == point(slip="SLIP", slip_mm=1.6) == point(slip="SLIP", whole_mm=4.1) == point(slip="SLIP", whole_mm=4.1, **none) == point(slip="UNKNOWN", **none) == point(slip="UNKNOWN", whole_mm=None, whole_deg=None, **none)
    assert point(slip=None, whole_mm=None, whole_deg=None, **none) == []
    for bad in ({"whole_mm": 4.1}, {"slip_mm": 1.6}, {"slip": "SLIP"}, {"slip": "UNKNOWN"}, {"whole_mm": None}, {"slip_deg": None}, {"whole_mm": -1.0}, {"slip": "UNKNOWN", "whole_deg": 4.1, **none}, {"slip": None, "whole_mm": 4.1, **none}):
        assert point(**bad), bad


@pytest.mark.parametrize("seen", [True, False])
def test_both_scorers_report_a_cube_over_the_line_that_was_missed(planner, tmp_path, seen):
    """V3: the cube sits 4.5 mm from where it was gripped, 0.75 mm beside the usual place. The simulator's log knows it; the camera sees it, or it does not."""
    import frame_store as FS
    import reread as RD
    t = next(t for t in TL.make_list()["trials"] if t["tid"] == "S8b-C05")

    class Usual(FF.FakeReader):
        usual_mm = 3.75

    class Blind(Usual):
        def whole(self, a, b):
            x = super().whole(a, b)
            return None if x is None else (min(x[0], 3.0), x[1])

        def slip(self, a, b, between=()):
            x = super().slip(a, b, between)
            return None if x is None else (min(x[0], 0.4), x[1])
    reader = Usual() if seen else Blind()
    eyes = R7.Slides(4.5)
    p = tmp_path / "x.frames"
    store = FS.FrameStore(p)
    planner_ = type("Tells", (), {"run": lambda self, raw: (lambda out: (setattr(eyes, "steps", out["plan"]["steps"]), out)[1])(planner.run(raw))})()
    ex = F.FakeLoopExecutor(planner_, eyes=eyes, reader=reader)
    ex.open_frames(store)
    body = ex.run_tour(t, t["hidden"])
    rec = {**t, "void": False, "frames": store.close(), **body}
    pts = rec["runtime"]["points"]
    k = next(i for i, x in enumerate(FF_truth(p)) if x["whole"][0] > 4)
    a = RD.reread(rec, p, reader, t)
    notes: dict = {}
    b, _ = RS.frames_agree(rec, p, reader, None, notes)
    assert a["problems"] == [] and b, a["problems"]
    hidden = V.hidden_slips(rec["runtime"], a["truth"], a["whole"])
    assert V.hidden_slips(rec["runtime"], a["truth"]) == [] and (pts[k]["slip"] == "SLIP") is seen and (hidden == []) is seen
    if seen:
        assert rec["runtime"]["end"]["how"] == "SAFE_STOP" and pts[k]["slip_mm"] == 0.75 and pts[k]["whole_mm"] == 4.5 and V.slip_error(rec["runtime"], a["truth"])[0] <= 0.001
    else:
        assert k in hidden
        d = RS.score(t, rec, p, reader) if RS.score.__code__.co_argcount == 4 else None
        assert d is None or d["hidden_slip"] == len(hidden)


def FF_truth(p):
    import reread as RD
    return [c["truth"] for c in RD.load(p)]


def test_the_rule_of_the_blind_test():
    t = X.Table.load()
    kinds = sorted(t.rows)
    rows = [{"kind": kinds[i % 5], "mm": t.rows[kinds[i % 5]][0] + [0.3, 0, 0], "deg": t.rows[kinds[i % 5]][1], "tour": "x", "phase": "y"} for i in range(45)]
    assert B.judge(rows, 10, t)["result"] == "PASS" and B.judge(rows, 9, t)["result"] == B.judge(rows[:39], 10, t)["result"] == "INCOMPLETE"
    far = [*rows[:-1], {**rows[-1], "mm": rows[-1]["mm"] + [0.3, 0, 0]}]
    strange = [{**r, "kind": "+x+y>+z+y"} if i < 3 else r for i, r in enumerate(rows)]
    assert B.judge(far, 10, t)["result"] == "FAIL" == B.judge(strange, 10, t)["result"]
    lost = B.judge([*rows, {"tour": "s1", "phase": "C2_carry", "kind": None, "lost": True}], 10, t)
    assert lost["result"] == "FAIL" and lost["cube_lost_in"] == [("s1", "C2_carry")] and lost["carries"] == 46 and B.judge([{"tour": "s1", "phase": "x", "kind": None, "lost": True}], 1, t)["result"] == "FAIL"
    carry = {"trial_id": "s1", "ops": ["turn:R", "carry"], "safe_stop": {"op": 1, "state": "UNKNOWN", "reason": "x"}}
    assert B.stopped_carry(carry)["lost"] and B.stopped_carry({**carry, "safe_stop": {"op": 1, "state": "KNOWN"}}) is None and B.stopped_carry({**carry, "safe_stop": None}) is None
    man = {"commit": "abc+smoke"}
    ok = {"trial_id": "s9", "hold": "c1", "fault": None, "manifest_commit": "abc+smoke"}
    assert B.not_counted(ok, b"", TABLE, man) == [] and all(len(B.not_counted({**ok, **x}, b"", TABLE, man)) == 1 for x in ({"hold": "straddle"}, {"fault": {"id": "TF4"}}, {"manifest_commit": "def"}, {"trial_id": "s28163"}))
    import hashlib
    for path, want in (B.BESIDE, B.DECIDES):                                          # two tables since 2026-12-31 (P-308); the second is None until it is made
        assert want is None and not path.exists() or hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest() == want
    assert json.loads(B.BESIDE[0].read_text())["kinds"] == json.loads(X.TABLE.read_text())["kinds"]
