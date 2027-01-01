"""Independent review of revision 4 (e9c6f253..69524514): the reviewer's cases. Made-up tours only, MuJoCo blocked, no picture with a held-out sensor value.
Revision 5: all twelve strict expected failures are normal tests. What was asked for is asserted as before; where the set-up itself relied on a gap that is closed now,
the change is marked "revision 5". See REVIEW_REVISION_4_2026-12-24.md and DESIGN_REVISION_5.md."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

sys.modules["mujoco"] = None
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent / "tests")]

import numpy as np  # noqa: E402
import pytest  # noqa: E402

import fake_frames as FF  # noqa: E402
import fake_loop_executor as F  # noqa: E402
import frame_store as FS  # noqa: E402
import loop_rescore as RS  # noqa: E402
import loop_runner as R  # noqa: E402
import loop_trials as LT  # noqa: E402
import loop_verdict as V  # noqa: E402
import offline_list as OL  # noqa: E402
import reading_log as RL  # noqa: E402
import registered_aid as RA  # noqa: E402
import test_d59_revision4 as T  # noqa: E402
import witness as W  # noqa: E402
from test_d59_revision4 import planner  # noqa: E402,F401


def sound(c):
    """Both scorers accept every tour."""
    return c["status"] == "REPORTED" and not c["differences"] and c["verdict"]["counts"]["completed"] == 4


@pytest.fixture(scope="module")
def plain(tmp_path_factory, planner):  # noqa: F811
    return T.run(tmp_path_factory.mktemp("plain"), F.FakeLoopExecutor(planner), {})


# ---- E5: sensor -----------------------------------------------------------------------------------------------------------------------------
class Keys(T.OtherSensor):
    pass


@pytest.mark.parametrize("gone", ["level", "frame_key", "pattern_key"])
def test_a_frame_with_a_missing_key_never_reaches_a_verdict(tmp_path, planner, gone):  # noqa: F811
    ex = Keys(planner, eyes=T.BlockEyes(), reader=T.BlockReader(), wrong=lambda s, n, c: {k: v for k, v in s.items() if k != gone} if n == 9 else s)
    doc, out, reg = T.run(tmp_path, ex, {"S7-C01": {"sensor": T.NOMINAL}})
    c = T.judge(doc, out, reg, planner, T.BlockReader())
    assert not sound(c) and c["verdict"]["counts"]["void"] == ["S7-C01"] and not c["differences"]


def test_zeros_at_the_end_of_a_key_give_the_same_noise():
    im = np.full((32, 32, 3), 120, np.uint8)
    a, *rest = (FS.deliver(im, {"level": "nominal", "frame_key": k, "pattern_key": [5]}) for k in ([886300, 7], [886300, 7, 0], [886300, 7, 0, 0]))
    assert all(np.array_equal(a, b) for b in rest)


def test_N1_noise_used_twice_under_another_spelling(tmp_path, planner):  # noqa: F811
    wrong5 = lambda s, n, c: {**s, "frame_key": [886300, 7] + [0] * n}  # noqa: E731
    doc, out, reg = T.run(tmp_path, Keys(planner, eyes=T.BlockEyes(), reader=T.BlockReader(), wrong=wrong5), {"S7-C01": {"sensor": T.NOMINAL}})
    assert not sound(T.judge(doc, out, reg, planner, T.BlockReader()))


def test_N1_two_tours_with_the_same_noise(tmp_path, planner):  # noqa: F811
    old = lambda s, n, c: {**s, "frame_key": [886300, n], "pattern_key": [886300, 0, RL.CAMERAS.index(c)]}  # noqa: E731  (revision 5: what the made-up executor did before)
    doc, out, reg = T.run(tmp_path, Keys(planner, eyes=T.BlockEyes(), reader=T.BlockReader(), wrong=old), {"S7-C01": {"sensor": T.NOMINAL}, "S7-C02": {"sensor": T.NOMINAL}})
    keys = [{json.dumps(e["sensor"]["frame_key"]) for e, _ in T.RD.entries(R.frames_path(out, t)) if e["entry"] == "frame"} for t in ("S7-C01", "S7-C02")]
    assert keys[0] & keys[1]
    assert not sound(T.judge(doc, out, reg, planner, T.BlockReader()))


# ---- E7: calibration ------------------------------------------------------------------------------------------------------------------------
def test_a_calibration_changed_between_two_tours_and_put_back_is_found(tmp_path, planner):  # noqa: F811
    """Changed after the start, for one tour only."""
    class Swap(F.FakeLoopExecutor):
        def run_tour(self, t, hidden):
            p = Path(t["calibration"])
            old = p.read_bytes()
            if t["tid"] == "S7-C02":
                p.write_bytes((p.parent / "one.json").read_bytes())
            try:
                return super().run_tour(t, hidden)
            finally:
                p.write_bytes(old)
    named = T.files(tmp_path / "s1")
    doc, out, reg = T.run(tmp_path, Swap(planner, readers=T.RigReaders()), {t["tid"]: {"calibration": named[T.rig_of(t["tid"])]} for t in LT.rows("S7")}, tmp_path / "s1")
    T.refused(T.judge(doc, out, reg, planner, T.RigReaders()), "S7-C02", "did not load")


def test_two_calibration_files_swapped_before_and_after_the_start(tmp_path, planner):  # noqa: F811
    named = T.files(tmp_path / "s1")
    cond = {t["tid"]: {"calibration": named[T.rig_of(t["tid"])]} for t in LT.rows("S7")}
    a, b = tmp_path / "s1/one.json", tmp_path / "s1/two.json"
    x, y = a.read_bytes(), b.read_bytes()
    a.write_bytes(y), b.write_bytes(x)
    with pytest.raises(R.Refusal, match="not the registered file"):
        T.run(tmp_path, F.FakeLoopExecutor(planner, readers=T.RigReaders()), cond, tmp_path / "s1")
    a.write_bytes(x), b.write_bytes(y)
    doc, out, reg = T.run(tmp_path, F.FakeLoopExecutor(planner, readers=T.RigReaders()), cond, tmp_path / "s1")
    d = R.calibrations_dir(out)
    (d / "one.json").write_bytes(y), (d / "two.json").write_bytes(x)
    c = T.judge(doc, out, reg, planner, T.RigReaders())
    assert c["status"] == "INVALID" and len(c["verdict"]["problems"]) == 2


# ---- E2: witness ---------------------------------------------------------------------------------------------------------------------------------
@pytest.fixture
def registered(tmp_path, planner, monkeypatch):  # noqa: F811
    """A list in the registered FORM, written by hand with development seeds. Not a registered list. Revision 5: such a run needs a pinned form and a remote
    branch, so the fixture makes both (``registered_aid``); before, any executor could make it."""
    w = RA.World(tmp_path, planner, monkeypatch)
    w.run()
    return w


def test_N2_the_local_file_is_no_pushed_copy(registered, planner):  # noqa: F811
    w = registered
    v = V.judge(w.out, w.doc, w.reg, planner=planner, reader=RA.Readers(), isolation=w.iso, outside=W.path_of(w.reg))
    assert v["status"] == "INCOMPLETE"


class Killed(BaseException):
    pass


def killed():
    raise Killed


def test_N3_a_late_line_does_not_prove_a_record(tmp_path, planner):  # noqa: F811
    ex = F.FakeLoopExecutor(planner, change=lambda tid, b: (b["audit"].update(g4_clean_ok=tid != "S7-C03"), b)[1])
    with pytest.raises(Killed):
        T.run(tmp_path, ex, {}, stop_after=3, stop_point="after_ledger", kill=killed)
    T.seal(tmp_path / "run", "S7-C03", lambda d: d["audit"].update(g4_clean_ok=True))
    ex.change = None
    # revision 5: the line is written before the record, so no late line can arise; the changed record is refused at the next start and by the verdict
    with pytest.raises(R.Refusal, match="S7-C03: the record is not the one that was witnessed"):
        T.run(tmp_path, ex, {})
    doc, out, reg = LT.build("S7", OL.MADE_UP, OL.written_sequences(12), {}), tmp_path / "run", tmp_path / "registry.jsonl"
    c = T.judge(doc, out, reg, planner, FF.FakeReader(), outside=W.path_of(reg))
    assert c["status"] == "INVALID" and "S7-C03" in c["verdict"]["problems"][0]
    assert not sound(c)


def test_N3_a_stopped_tour_leaves_a_line(tmp_path, planner):  # noqa: F811
    class Stop(F.FakeLoopExecutor):
        bad = True

        def run_tour(self, t, hidden):
            body = super().run_tour(t, hidden)
            if t["tid"] == "S7-C02" and self.bad:
                self.bad = False
                raise OSError("stopped by hand after the tour was seen")
            return body
    ex = Stop(planner)
    with pytest.raises(R.Interrupted):
        T.run(tmp_path, ex, {})
    doc, out, reg = T.run(tmp_path, ex, {})
    c = T.judge(doc, out, reg, planner, FF.FakeReader())
    assert sound(c) and c["verdict"]["counts"]["begun_more_than_once"] == {"S7-C02": 2}
    assert len(W.path_of(reg).read_bytes().splitlines()) > 12


def test_N4_half_a_line_is_repaired_at_the_next_start(tmp_path, planner):  # noqa: F811
    ex = F.FakeLoopExecutor(planner)
    with pytest.raises(Killed):
        T.run(tmp_path, ex, {}, stop_after=3, stop_point="after_ledger", kill=killed)
    with open(W.path_of(tmp_path / "registry.jsonl"), "ab") as f:
        f.write(b'{"attempt_id": "')
    doc, out, reg = T.run(tmp_path, ex, {})
    assert sound(T.judge(doc, out, reg, planner, FF.FakeReader()))


# ---- E3, E4, E1, E6 ---------------------------------------------------------------------------------------------------------------------------------
class Store(F.FakeLoopExecutor):
    """``times(k, t)`` for the frames, ``truth(tid, slip)`` for the simulator's slip."""

    def __init__(self, *a, times=None, truth=None, **kw):
        super().__init__(*a, **kw)
        self.times, self.truth, self.tid = times, truth, None

    def run_tour(self, t, hidden):
        self.tid = t["tid"]
        return super().run_tour(t, hidden)

    def open_frames(self, store):
        check, frame = store.new_check, store.frame
        if self.truth:
            store.new_check = lambda time, data, truth=None: check(time, data, {"slip": self.truth(self.tid, truth["slip"])})
        if self.times:
            store.frame = lambda v, cam, kind, time, im, sensor=None: frame(v, cam, kind, self.times(time), im, sensor=sensor)
        super().open_frames(store)


def test_N5_the_pictures_are_made_at_the_time_of_the_check(tmp_path, planner):  # noqa: F811
    doc, out, reg = T.run(tmp_path, Store(planner, times=lambda t: t + 9.0), {})
    assert not sound(T.judge(doc, out, reg, planner, FF.FakeReader()))


def test_N6_the_true_slip_of_the_slip_tour_fits_its_audit(tmp_path, planner):  # noqa: F811
    doc, out, reg = T.run(tmp_path, Store(planner, truth=lambda tid, s: [0.0, 0.0]), {})
    c = T.judge(doc, out, reg, planner, FF.FakeReader())
    assert c["verdict"]["counts"]["faults"]["CF4"]["injected"] == 1
    assert not sound(c)


@pytest.mark.parametrize("bad", [float("nan"), -3.0])
def test_N6_the_true_slip_is_a_number(tmp_path, planner, bad):  # noqa: F811
    doc, out, reg = T.run(tmp_path, Store(planner, truth=lambda tid, s: [bad, bad]), {})
    assert not sound(T.judge(doc, out, reg, planner, FF.FakeReader()))


def test_a_true_harmful_slip_that_the_reader_hides_costs_the_clean_tour_in_both(tmp_path, planner, monkeypatch):  # noqa: F811
    monkeypatch.setattr(V, "SLIP_COSTS_COMPLETION", True), monkeypatch.setattr(RS, "SLIP_COSTS_COMPLETION", True)      # revision 5: off by default
    doc, out, reg = T.run(tmp_path, Store(planner, truth=lambda tid, s: [2.5, 0.0] if tid == "S7-C01" else s), {})
    c = T.judge(doc, out, reg, planner, FF.FakeReader())
    assert c["status"] == "REPORTED" and not c["differences"] and c["verdict"]["counts"]["completed"] == 3 and c["rescore"]["completed"] == 3
    assert list(c["verdict"]["counts"]["harmful_slip_not_flagged"]) == ["S7-C01"]


def test_N7_the_monitor_is_in_the_code_list():
    assert {f"experiments/D59_g5_closed_loop/{f}.py" for f in ("loop_monitor", "slip_interface")} <= set(R.CODE)


# ---- new ways to a false pass ---------------------------------------------------------------------------------------------------------------------------
def test_N8_registered_data_need_the_real_reader_and_code(registered, planner, monkeypatch):  # noqa: F811
    """Revision 5: the same folder, first with the pins of the test, then with the form of this repository, which is not filled."""
    w = registered
    for reader, code in ((T.BlockReaders(), {"made": "up"}), (T.BlockReaders(), None), (RA.Readers(), {"made": "up"})):
        v = V.judge(w.out, w.doc, w.reg, code=code, planner=planner, reader=reader, isolation=w.iso)
        assert v["status"] == "INVALID" and v["evidence"] != "closed loop", v
    monkeypatch.undo()
    v = V.judge(w.out, w.doc, w.reg, planner=planner, reader=RA.Readers(), isolation=w.iso)
    assert v["status"] != "REPORTED" and v["evidence"] != "closed loop" and "not pinned yet" in v["problems"][0]
