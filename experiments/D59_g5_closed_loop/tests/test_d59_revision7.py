"""Revisions 7 and 8: slip across moves of the gripper (C4, C5 / P1), and what the witness proves (T1, T2). Made-up tours and committed compiled plans, MuJoCo blocked."""
from __future__ import annotations

import json
import subprocess
import zlib

import numpy as np
import pytest

import expected_slide as X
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
from rubiknetic.g5_motion.schedule import build_schedule
from test_d59_revision6 import planner  # noqa: F401

# ---------------------------------------------------------------------------------------------------------------- slip across a carry (revision 8)
class Slides(F.FakeEyes):
    """The cube slides ``mm`` in arm A's gripper in EVERY carry and stays there, as in G4's records. ``late``: (check, mm): one more slide, seen from that check on."""

    def __init__(self, mm, late=None, **kw):
        super().__init__(**kw)
        self.mm, self.late, self.steps = mm, late, []

    def look(self, tid, k, state, w):
        done = sum(i is not None and self.steps[i]["kind"] == "reorient" for _, i in LR.required_points(self.steps)[1:k + 1]) if k else 0
        moved = self.mm * done + (self.late[1] if self.late and k >= self.late[0] else 0.0)
        return super().look(tid, k, state, {**w, "slip": (w["slip"][0] + moved, w["slip"][1])})


class Usual(FF.FakeReader):
    """A reader that knows the usual slide of the made-up carries."""
    usual_mm = 1.25


def one_tour(planner, eyes, tid="S8b-C05", reader=None):
    class Tells:
        """The planner, which also tells the made-up world the steps of the tour."""
        def run(self, raw):
            out = planner.run(raw)
            eyes.steps = out["plan"]["steps"] if out["plan"] else []
            return out
    t = next(t for t in TL.make_list()["trials"] if t["tid"] == tid)
    return F.FakeLoopExecutor(Tells(), eyes=eyes, reader=reader or Usual()).run_tour(t, t["hidden"])


def checks(r, kind):
    steps = r["runtime"]["plan"]["plan"]["steps"]
    return [k for k, p in enumerate(r["runtime"]["points"]) if p["kind"] == "unchanged" and steps[p["step"]]["kind"] == kind]


def test_the_usual_slide_does_not_stop_a_clean_tour_but_would_without_the_table(planner):
    r = one_tour(planner, Slides(1.25))
    rt, need = r["runtime"], LR.slip_needed(r["runtime"])
    assert rt["end"]["how"] == "PLAN_END" and rt["end"]["final_label"] == "CONFIRMED" and len(checks(r, "reorient")) >= 2
    assert all(need[k] and rt["points"][k]["slip"] == "OK" for k in checks(r, "reorient"))              # the look after every carry is a needed check, and it was measured
    assert one_tour(planner, Slides(1.6), reader=FF.FakeReader())["runtime"]["end"]["how"] == "SAFE_STOP"


def test_a_harmful_slip_in_a_carry_or_at_any_other_look_stops_the_tour(planner):
    good = one_tour(planner, Slides(1.25))
    need = [k for k, n in enumerate(LR.slip_needed(good["runtime"])) if n]
    assert set(checks(good, "reorient")) <= set(need)
    for k in need:
        for mm in (2.0, -2.0):                                                  # with the usual slide and against it
            x = one_tour(planner, Slides(1.25, late=(k, mm)))["runtime"]
            assert x["end"]["how"] == "SAFE_STOP" and len(x["points"]) == k + 1 and x["points"][k]["slip"] == "SLIP" and x["points"][k]["slip_mm"] == 2.0


def test_both_scorers_choose_the_same_references(planner):
    for tid in ("S8b-C05", "S8b-C01"):
        rt = one_tour(planner, Slides(1.25), tid)["runtime"]
        need, hand = LR.slip_needed(rt), RS.holds(rt)
        assert need == [k > 0 and hand[k] is not None and hand[k] == hand[k - 1] for k in range(len(need))]
        assert all((p["slip"] in ("OK", "SLIP")) is n for p, n in zip(rt["points"], need)) and 3 < sum(need) < len(need) - 3


@pytest.mark.parametrize("fallback", [False, True])
def test_a_run_with_a_second_view_passes_both_scorers(tmp_path, planner, monkeypatch, fallback):
    """The whole way with frames, with the usual slide and with the switched-off fallback."""
    monkeypatch.setattr(X, "NEW_REFERENCE_AFTER_CARRY", fallback)
    monkeypatch.setattr(RS, "CARRY_BEGINS_ANEW", fallback)
    c = TL.judge(*TL.tour(tmp_path, planner, eyes=F.FakeEyes(two_views={"S8b-C01", "S8b-CF4-2"})), planner)
    assert c["status"] == "LINES_PASS_NOT_A_RESULT" and not c["differences"], c["differences"]


def test_the_fallback_is_off():
    assert X.NEW_REFERENCE_AFTER_CARRY is False and RS.CARRY_BEGINS_ANEW is False and SI.Step18Detector().new_reference is False


# ---- the real detector on the table made from the records
TABLE = X.Table.load()
HOLD = 0.1727                                                                   # m, from arm A's gripper to the middle of the cube (records)
CARRY_LINE = 0.10                                                               # mm: constant error of the cameras that the proposed S1 line allows


def gripper(name: str):
    axis = lambda s: np.eye(3)["xyz".index(s[1])] * (1 if s[0] == "+" else -1)  # noqa: E731
    z, y = axis(name[:2]), axis(name[2:])
    R = np.column_stack([np.cross(y, z), y, z])
    return R, np.array([0.5, 0, 0.3]) - R @ np.array([0, 0, HOLD])


def looks(kind, slip_mm=(0, 0, 0), slip_deg=(0, 0, 0), error=0.0, usual=1.0):
    """Three looks: before the carry, after it, and once more at the same place. ``error``: constant error of the cameras (mm), in the direction that the carry turns most."""
    (Ra, ta), (Rb, tb) = map(gripper, kind.split(">"))
    e = 1e-3 * error * np.linalg.svd(Rb.T - Ra.T)[2][0]
    slide, turn = TABLE.rows[kind]
    a = (np.eye(3), np.array([0, 0, HOLD]))
    b = (X.rotation(slip_deg) @ X.rotation(usual * turn) @ a[0], a[1] + 1e-3 * (usual * slide + np.array(slip_mm, float)))
    see = lambda R, t, c: ((R, t), (R @ c[0], t + R @ c[1] + e))  # noqa: E731
    return [SI.SlipPoint(0, "A", *see(*g, c), (f"i{n}",)) for n, (g, c) in enumerate((((Ra, ta), a), ((Rb, tb), b), ((Rb, tb), b)))]


def ask(points, **kw):
    d = SI.Step18Detector(**kw)
    d.new_grasp(0, "A")
    return [d.step(p) for p in points]


def test_the_table_holds_the_kinds_that_g4_uses():
    assert sorted(TABLE.rows) == ["+x+y>-z-y", "+x-y>-z+y", "+y+z>+x+y", "+y+z>-z-y", "+y-z>-z+y"]
    assert all(s[2] > 0.5 and 0.7 < np.linalg.norm(s) < 1.8 for s, _ in TABLE.rows.values())             # outward in every kind


@pytest.mark.parametrize("kind", sorted(TABLE.rows))
def test_the_usual_slide_is_ok_and_a_harmful_slip_is_found_along_each_axis(kind):
    assert ask(looks(kind)) == ask(looks(kind, error=CARRY_LINE)) == [SI.UNKNOWN, SI.OK, SI.OK]
    for axis in np.vstack([np.eye(3), -np.eye(3)]):
        assert ask(looks(kind, slip_mm=2.0 * axis, error=CARRY_LINE)) == [SI.UNKNOWN, SI.SLIP, SI.SLIP], (kind, axis)
        assert ask(looks(kind, slip_deg=4.0 * axis, error=CARRY_LINE)) == [SI.UNKNOWN, SI.SLIP, SI.SLIP], (kind, axis)
        assert ask(looks(kind, slip_mm=1.0 * axis, error=CARRY_LINE)) == [SI.UNKNOWN, SI.OK, SI.OK], (kind, axis)      # allowed by the plan
        mon = L.LoopMonitor(SI.Step18Detector())                                # the second look before the handoff names it
        mon.new_grasp(0, "A")
        for k, p in enumerate(looks(kind, slip_mm=2.0 * axis)):
            mon.step(TM.cp_(k), TM.see(TM.SOLVED, TM.cp_(k)), p)
        assert mon.stopped["named"] == "slip"


def test_a_cube_that_does_not_slide_at_all_is_no_slip_of_two_millimetres():
    """The usual slide is subtracted, so a carry without any slide reads as its size: 0.8 to 1.7 mm. Only the kind with the largest slide would be flagged. It never happened in 122 carries."""
    got = {k: ask(looks(k, usual=0.0))[1] for k in TABLE.rows}
    assert {k for k, v in got.items() if v == SI.SLIP} == {"+x+y>-z-y"}


def test_a_move_that_is_not_known_gives_no_answer_until_the_grasp_ends():
    a, b, c = (gripper(n) for n in ("+x+y", "+y-z", "+x-y"))
    pt = lambda g, n: SI.SlipPoint(0, "A", g, (g[0], g[1] + g[0] @ np.array([0, 0, HOLD])), (f"i{n}",))  # noqa: E731
    assert ask([pt(a, 0), pt(b, 1), pt(b, 2), pt(b, 3)]) == [SI.UNKNOWN] * 4 and ask([pt(b, 0), pt(c, 1)]) == [SI.UNKNOWN] * 2          # the second kind was seen twice only: too seldom
    assert ask([pt(a, 0), pt(b, 1), pt(b, 2)], new_reference=True) == [SI.UNKNOWN, SI.UNKNOWN, SI.OK]                                     # the fallback goes on
    lifted = (a[0], a[1] + np.array([0, 0, 0.06]))
    assert ask([pt(a, 0), pt(lifted, 1)]) == [SI.UNKNOWN] * 2                   # moved without a turn: no carry
    far = gripper("-z-y")
    assert ask([pt(a, 0), pt((far[0], far[1] + np.array([0.06, 0, 0])), 1)]) == [SI.UNKNOWN] * 2      # a known turn, but the cube was taken elsewhere


def test_a_look_that_does_not_show_the_cube_does_not_lose_the_way():
    first, second = "+y+z>+x+y", "+x+y>-z-y"
    s = TABLE.rows[first][0] + TABLE.rows[second][0]
    a, b, c = gripper("+y+z"), gripper("+x+y"), gripper("-z-y")
    cube = lambda g, t: (g[0], g[1] + g[0] @ (np.array([0, 0, HOLD]) + 1e-3 * np.asarray(t, float)))  # noqa: E731
    way = lambda extra: [SI.SlipPoint(0, "A", a, cube(a, [0, 0, 0]), ("0",)), SI.SlipPoint(0, "A", b, None, ("1",)), SI.SlipPoint(0, "A", c, cube(c, s + extra), ("2",))]  # noqa: E731
    assert np.linalg.norm(s) > 2.5 and ask(way(np.zeros(3))) == [SI.UNKNOWN, SI.UNKNOWN, SI.OK] and ask(way(np.array([0, 2.0, 0])))[2] == SI.SLIP


def test_what_counts_as_the_same_pose_of_the_gripper():
    E, z = np.eye(3), np.zeros(3)
    assert not SI.gripper_moved((E, z), (E, z + [0.0027, 0, 0]))                # the largest re-centring in 20 pilot tours
    assert not SI.gripper_moved((E, z), (X.rotation([0, 0, 1.9]), z + [0.0049, 0, 0]))
    assert SI.gripper_moved((E, z), (E, z + [0.0051, 0, 0])) and SI.gripper_moved((E, z), (X.rotation([0, 0, 2.1]), z)) and SI.gripper_moved((E, z), (np.diag([1.0, -1, -1]), z))
    assert X.direction(X.rotation([0, 0, 9]) @ gripper("+x+y")[0]) == "+x+y" and X.direction(X.rotation([0, 0, 11]) @ gripper("+x+y")[0]) is None


def test_the_frozen_reader_measures_beyond_the_usual_slide(monkeypatch):
    from types import SimpleNamespace

    import frozen_reader as FR
    r = object.__new__(FR.FrozenReader)
    r.slides = TABLE
    monkeypatch.setattr(r, "_in_gripper", lambda read: read.pose, raising=False)
    a, b, slide = gripper("+x-y"), gripper("-z+y"), TABLE.rows["+x-y>-z+y"]
    scene = lambda g: {"gripper_pose_from_joints": {"R": g[0].tolist(), "t": g[1].tolist()}}  # noqa: E731
    see = lambda g, R, mm: SimpleNamespace(pose=(R, np.array([0, 0, HOLD]) + 1e-3 * np.asarray(mm, float)), scene=scene(g))  # noqa: E731
    before, after = see(a, np.eye(3), [0, 0, 0]), see(b, X.rotation(slide[1]), slide[0])
    assert r.slip(before, after) == (0.0, 0.0) == r.slip(before, after, [scene(a), scene(b)])
    assert r.slip(before, see(b, X.rotation(slide[1]), slide[0] + [0, 2, 0])) == (2.0, 0.0)
    assert r.slip(before, see(gripper("+y-z"), np.eye(3), [0, 0, 0])) is None and r.slip(before, SimpleNamespace(pose=None, scene={})) is None


@pytest.mark.parametrize("p", TM.PLANS, ids=lambda p: p.stem)
def test_every_look_after_a_carry_has_a_second_look_before_the_handoff(p):
    s = build_schedule(json.loads(p.read_text()), TM.SOLVED)
    names = [x.name for x in s.phases]
    rows = [r for r in L.confirm_points(s) if r["phase"].startswith("C2_carry")]
    assert rows
    for r in rows:
        assert not r["sets_reference"] and r["next_any"] is not None
        handoff = next(i for i, x in enumerate(s.phases) if i > names.index(r["phase"]) and x.family in L.APPROACH)
        assert names.index(r["next_any"]) < handoff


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

