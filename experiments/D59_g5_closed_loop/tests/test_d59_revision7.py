"""Revision 7: slip across moves of the gripper (C4, C5 / P1), and what the witness proves (T1, T2). Made-up tours and committed compiled plans, MuJoCo blocked."""
from __future__ import annotations

import json
import subprocess
import zlib

import numpy as np
import pytest

import fake_frames as FF
import fake_loop_executor as F
import loop_monitor as L
import loop_records as LR
import loop_rescore as RS
import pushed as P
import rescore_form as SF
import slip_interface as SI
import test_d59_loop as TL
import test_d59_monitor as TM
import witness as W
from rubiknetic.g5_motion import monitor as M
from rubiknetic.g5_motion.schedule import build_schedule, world_states
from test_d59_monitor import plan, sch, start  # noqa: F401  (fixtures)
from test_d59_revision6 import planner  # noqa: F401

QUARTER = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1.0]])


# ---------------------------------------------------------------------------------------------------------------- slip across a carry
class Slides(F.FakeEyes):
    """The cube slides ``mm`` in arm A's gripper in EVERY carry and stays where it is: what G4's records show (0.7 to 1.8 mm). ``late``: (check, mm) of one more slide while the gripper stands."""

    def __init__(self, mm, late=None, **kw):
        super().__init__(**kw)
        self.mm, self.late, self.steps = mm, late, []

    def look(self, tid, k, state, w):
        kinds = LR.required_points(self.steps)
        done = [self.steps[i]["kind"] for _, i in kinds[1:k + 1] if i is not None and self.steps[i]["kind"] == "reorient"] if k else []
        moved = self.mm * len(done) + (self.late[1] if self.late and k >= self.late[0] else 0.0)
        return super().look(tid, k, state, {**w, "slip": (w["slip"][0] + moved, w["slip"][1])})


def one_tour(planner, eyes, tid="S8b-C05"):
    class Tells:
        """The planner, which also tells the made-up world the steps of the tour."""
        def run(self, raw):
            out = planner.run(raw)
            eyes.steps = out["plan"]["steps"] if out["plan"] else []
            return out
    t = next(t for t in TL.make_list()["trials"] if t["tid"] == tid)
    return F.FakeLoopExecutor(Tells(), eyes=eyes).run_tour(t, t["hidden"])


def test_the_usual_slide_in_a_carry_does_not_stop_a_clean_tour(planner):
    """Before revision 7 a slide of 1.6 mm in a carry was a slip, was confirmed at the next check, and ended the tour."""
    for mm in (1.25, 1.6, 3.0):
        r = one_tour(planner, Slides(mm))
        rt = r["runtime"]
        assert rt["end"]["how"] == "PLAN_END" and rt["end"]["final_label"] == "CONFIRMED" and {p["slip"] for p in rt["points"]} == {"OK", "UNKNOWN"}
        assert sum(s["kind"] == "reorient" for s in rt["plan"]["plan"]["steps"]) >= 2


def test_a_slip_while_the_gripper_stands_is_found_as_before(planner):
    r = one_tour(planner, Slides(1.25))
    need = LR.slip_needed(r["runtime"])
    at = [k for k, p in enumerate(r["runtime"]["points"]) if p["kind"] == "post_turn"]
    assert at and all(need[k] for k in at)                                      # every turn is still compared, before and after it
    for k in at:
        x = one_tour(planner, Slides(1.25, late=(k, 1.6)))["runtime"]
        assert x["end"]["how"] == "SAFE_STOP" and len(x["points"]) == k + 1 and x["points"][k]["slip"] == "SLIP" and x["points"][k]["slip_mm"] == 1.6


def test_both_scorers_choose_the_same_references(planner):
    for tid in ("S8b-C05", "S8b-C01"):
        rt = one_tour(planner, Slides(1.3), tid)["runtime"]
        need, hand, steps = LR.slip_needed(rt), RS.holds(rt), rt["plan"]["plan"]["steps"]
        assert need == [k > 0 and hand[k] is not None and hand[k] == hand[k - 1] for k in range(len(need))]
        assert not any(need[k] for k, p in enumerate(rt["points"]) if p["kind"] == "unchanged" and steps[p["step"]]["kind"] == "reorient")
        assert all((p["slip"] in ("OK", "SLIP")) is n for p, n in zip(rt["points"], need)) and 3 < sum(need) < len(need) - 3


def test_a_run_with_a_second_view_passes_both_scorers(tmp_path, planner):
    """The whole way with frames: the re-scorer reads the pictures again and must choose the reference after the second view, as the runtime does."""
    c = TL.judge(*TL.tour(tmp_path, planner, eyes=F.FakeEyes(two_views={"S8b-C01", "S8b-CF4-2"})), planner)
    assert c["status"] == "LINES_PASS_NOT_A_RESULT" and not c["differences"], c["differences"]


def test_what_counts_as_the_same_pose_of_the_gripper():
    I, z = np.eye(3), np.zeros(3)
    turn = lambda deg: np.array([[np.cos(np.radians(deg)), -np.sin(np.radians(deg)), 0], [np.sin(np.radians(deg)), np.cos(np.radians(deg)), 0], [0, 0, 1]])  # noqa: E731
    assert not SI.gripper_moved((I, z), (I, z + [0.0027, 0, 0]))                # the largest re-centring in 20 pilot tours
    assert not SI.gripper_moved((I, z), (turn(1.9), z + [0.0049, 0, 0]))
    assert SI.gripper_moved((I, z), (I, z + [0.0051, 0, 0])) and SI.gripper_moved((I, z), (turn(2.1), z)) and SI.gripper_moved((I, z), (np.diag([1.0, -1, -1]), z))


def test_the_detector_forgets_the_old_reference_even_if_the_cube_is_not_seen_after_the_move():
    d, I, z = SI.Step18Detector(), np.eye(3), np.zeros(3)
    d.new_grasp(0, "A")
    pt = lambda R, x, n, seen=True: SI.SlipPoint(0, "A", (R, z), (R, z + np.array([x * 1e-3, 0, 0])) if seen else None, (f"i{n}",))  # noqa: E731
    got = [d.step(pt(I, 0, 0)), d.step(pt(QUARTER, 0, 1, seen=False)), d.step(pt(I, 5, 2)), d.step(pt(I, 5.2, 3)), d.step(pt(I, 7, 4))]
    assert got == [SI.UNKNOWN, SI.UNKNOWN, SI.UNKNOWN, SI.OK, SI.SLIP]


def test_the_frozen_reader_does_not_compare_across_a_move(monkeypatch):
    from types import SimpleNamespace

    import frozen_reader as FR
    r = object.__new__(FR.FrozenReader)
    monkeypatch.setattr(r, "_in_gripper", lambda read: read.pose, raising=False)
    see = lambda R, x: SimpleNamespace(pose=(np.eye(3), np.array([x * 1e-3, 0, 0])), scene={"gripper_pose_from_joints": {"R": R.tolist(), "t": [0, 0, 0]}})  # noqa: E731
    assert r.slip(see(np.eye(3), 0), see(np.eye(3), 1.6)) == (1.6, 0.0) and r.slip(see(np.eye(3), 0), see(QUARTER, 1.6)) is None
    assert r.slip(see(np.eye(3), 0), SimpleNamespace(pose=None, scene={})) is None


@pytest.mark.parametrize("p", TM.PLANS, ids=lambda p: p.stem)
def test_a_flag_after_a_turn_is_settled_before_the_carry_begins(p):
    """In the real schedule arm B parks (C1_park) while arm A still stands: there the second look is taken. So a slip in a turn that a carry follows is still confirmed and named."""
    plan_ = json.loads(p.read_text())
    turns = [o["move"] for o in plan_["ops"] if o["op"] == "turn"]
    from rubiknetic.cube_logic import parse
    state = TM.OL.facelets_after([m.inverse() for m in reversed(parse(" ".join(turns)))])
    s = build_schedule({"ops": plan_["ops"], "steps": plan_["steps"], "fail": None}, state)
    names = [x.name for x in s.phases]
    carries = [i for i, n in enumerate(names) if n.startswith("C2_carry")]
    rows = [r for r in L.confirm_points(s) if r["holder"] == "A" and not r["sets_reference"]]
    assert rows and sum(r["next_any"] is None for r in rows) == 1                # only the last check of the tour
    seen, world = 0, world_states(plan_, state)
    for r in rows:
        after = [i for i in carries if i > names.index(r["phase"])]
        if r["next_any"] is None or not after or not r["phase"].startswith("TR_"):
            continue
        assert names.index(r["next_any"]) < after[0]
        if names.index(r["next_any"]) + 1 == after[0]:                          # the carry follows at once
            hit, seen = r["phase"], seen + 1
            wrong = lambda cp, g, h, hit=hit: SI.SlipPoint(g, h, (np.eye(3), np.zeros(3)), (np.eye(3), np.array([0.0016 if names.index(cp.phase) >= names.index(hit) else 0, 0, 0])), (cp.phase,))  # noqa: E731
            mon = L.LoopMonitor(SI.Step18Detector())
            out = L.run_loop(s, lambda cp: TM.see(world[cp.phase], cp), wrong, mon)
            assert out["stopped"]["named"] == "slip" and out["stopped"]["phase"] == r["next_any"]
    test_a_flag_after_a_turn_is_settled_before_the_carry_begins.seen = getattr(test_a_flag_after_a_turn_is_settled_before_the_carry_begins, "seen", 0) + seen


def test_that_case_does_occur():
    assert getattr(test_a_flag_after_a_turn_is_settled_before_the_carry_begins, "seen", 1) > 0


# ---------------------------------------------------------------------------------------------------------------- T1
def remote(tmp_path, *contents):
    url = tmp_path / "remote.git"
    subprocess.run(["git", "init", "--quiet", "--bare", str(url)], check=True)
    r = P.Remote({"url": str(url), "branch": "w", "file": "f"}, tmp_path / "store.git")
    for c in contents:
        r.publish(c)
    return P.Remote({"url": str(url), "branch": "w", "file": "f"}, tmp_path / "store.git")                   # nothing remembered


@pytest.mark.parametrize("way", ["a graft", "a shortened history", "a replaced commit"])
def test_no_trick_in_the_bare_folder_hides_a_version(tmp_path, way):
    r = remote(tmp_path, b"a\n", b"a\nb\n", b"a\nb\nc\n")
    want = [x[2] for x in r.read()["versions"]]
    assert want == [b"a\n", b"a\nb\n", b"a\nb\nc\n"]
    commits = [x[0] for x in r.read()["versions"]]
    if way == "a graft":
        (r.store / "info").mkdir(exist_ok=True)
        (r.store / "info/grafts").write_text(commits[2] + "\n")
    elif way == "a shortened history":
        (r.store / "shallow").write_text(commits[2] + "\n")
    else:
        tree = r.git("rev-parse", commits[2] + "^{tree}").decode().strip()
        r.git("replace", commits[2], r.git("commit-tree", tree, "-m", "alone").decode().strip())
    again = P.Remote({"url": r.url, "branch": "w", "file": "f"}, r.store)
    try:
        assert [x[2] for x in again.read()["versions"]] == want
    except P.RemoteError:
        assert way == "a shortened history"                                      # git itself refuses the folder: also good, nothing is hidden


def test_a_changed_object_file_is_refused(tmp_path):
    r = remote(tmp_path, b"true\n")
    blob = r.git("rev-parse", f"{r.read()['commit']}:f").decode().strip()
    f = r.store / "objects" / blob[:2] / blob[2:]
    f.chmod(0o644)
    f.write_bytes(zlib.compress(b"blob 5\0lies\n"))
    with pytest.raises(P.RemoteError):
        P.Remote({"url": r.url, "branch": "w", "file": "f"}, r.store).read()


# ---------------------------------------------------------------------------------------------------------------- T2
def film(tmp_path, checks=2):
    from frame_store import FrameStore
    p = W.frames_of(tmp_path / "run", "S7-C02")
    s = FrameStore(p)
    for k in range(checks):
        s.new_check(float(k), {"note": "made up"}, {"slip": [0.0, 0.0]})
        s.frame(1, FF.RL.CAMERAS[0], "metering", float(k), np.zeros((4, 4, 3), np.uint8) + k)
    s.close()
    return p


@pytest.mark.parametrize("left, proves", [("nothing", False), ("half a line", False), ("the first line only", False), ("a picture cut in half", False), ("one whole picture", True)])
@pytest.mark.parametrize("late", [True, False])
def test_a_beginning_without_a_whole_picture_proves_nothing(tmp_path, left, proves, late):
    p = film(tmp_path)
    raw = p.read_bytes()
    one = raw.index(b"\n") + 1
    head = json.loads(raw[one:raw.index(b"\n", one)])
    whole = raw.index(b"\n", one) + 1 + head["bytes"]
    p.write_bytes(raw[:{"nothing": 0, "half a line": 20, "the first line only": one, "a picture cut in half": whole - 3, "one whole picture": whole}[left]])
    reg = tmp_path / "registry.jsonl"
    W.write(reg, "begin", "a", tid="S7-C02", start=1)
    W.stop(reg, "a", "S7-C02", 1, "x", p, late=late)
    size, begun = p.stat().st_size, {("S7-C02", 1), ("S7-C02", 2)}
    p.write_bytes(raw)
    rows = W.read(W.path_of(reg), "a")[0]
    stops, doubt, probs = W.seen_before(rows, begun, tmp_path / "run")
    assert (doubt == []) is proves and not probs and stops["S7-C02"][0]["seen"] == ("part" if proves else "nothing known")
    assert SF._shows_nothing(raw[:size], late) is (not proves and not (size == 0 and not late))
    forged = [{**x, "frames_bytes": size, "frames_sha256": W._sha(raw[:size])} if x["kind"] == "stopped" else x for x in rows]                  # a line written by hand
    assert (W.seen_before(forged, begun, tmp_path / "run")[1] == []) is (proves or (size == 0 and not late))


def test_the_runner_itself_may_say_that_a_tour_had_not_begun_to_look(tmp_path):
    p, reg = film(tmp_path), tmp_path / "registry.jsonl"
    W.write(reg, "begin", "a", tid="S7-C02", start=1)
    W.stop(reg, "a", "S7-C02", 1, "network, before the tour began", None)
    assert p.exists() and W.seen_before(W.read(W.path_of(reg), "a")[0], {("S7-C02", 1), ("S7-C02", 2)}, tmp_path / "run")[1] == []


assert M is not None
