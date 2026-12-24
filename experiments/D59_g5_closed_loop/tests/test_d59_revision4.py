"""Revision 4: conditions of a tour (sensor setting, calibration), times, true slip, witness, code list. Made-up tours, no MuJoCo.

Two made-up aids: pictures drawn as blocks of grey, so that the REAL sensor model can act on them and the made-up reader still finds the letters;
and readers that read only tours of "their" rig. Sensor values are 4 % and 10 % (the held-out ranges are used in the number rules only, never on a picture)."""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path

import numpy as np
import pytest

import camera_planner as CP
import fake_frames as FF
import fake_loop_executor as F
import frame_store as FS
import loop_combined as LC
import loop_records as LR
import loop_rescore as RS
import loop_runner as R
import loop_trials as LT
import loop_verdict as V
import offline_list as OL
import reading_log as RL
import reread as RD
import witness as W
from frozen_reader import Picture, Read
from rubiknetic.g5_scoring import attempts as A
from rubiknetic.g5_scoring import runio as IO

CODE = {"made": "up"}
NOMINAL = {"level": "nominal", "wb_error": [1.0, 1.0, 1.0], "corner_darkening": 0.0, "dark_offset_dn": 1.0}
TINTED = {"level": "nominal", "wb_error": [1.04, 1.0, 0.96], "corner_darkening": 0.1, "dark_offset_dn": 2.0}
HELD_OUT = {"level": "nominal", "wb_error": [1.12, 1.0, 0.87], "corner_darkening": 0.25, "dark_offset_dn": 5.0}


@pytest.fixture(scope="module")
def planner():
    return CP.PlanFromReading()


# ------------------------------------------------------------------------------------------------------------ made-up aids
def draw(raw: np.ndarray) -> np.ndarray:
    """The bytes of a made-up picture as 4 x 4 pixel blocks, dark or light grey."""
    bits = np.unpackbits(raw)
    bits = np.pad(bits, (0, -len(bits) % 512)).reshape(-1, 64)
    return np.repeat((60 + 120 * bits.repeat(4, 0).repeat(4, 1))[..., None], 3, -1).astype(np.uint8)


def undraw(im: np.ndarray) -> np.ndarray:
    blocks = im.astype(float).mean(-1).reshape(im.shape[0] // 4, 4, 64, 4)[:, 1:3, :, 1:3].mean((1, 3))
    return np.frombuffer(np.packbits((blocks > 105).astype(np.uint8)).tobytes().rstrip(b"\0"), np.uint8)


class BlockEyes(F.FakeEyes):
    def look(self, tid, k, state, w):
        return {v: {c: None if im is None else draw(im) for c, im in made.items()} for v, made in super().look(tid, k, state, w).items()}


class BlockReader(FF.FakeReader):
    def read(self, pics, scene):
        return super().read({c: None if p is None else Picture(undraw(p.image), p.sha256) for c, p in pics.items()}, scene)


class RigReader(FF.FakeReader):
    """Reads only the tours of the rig that its calibration file names."""

    def __init__(self, rig):
        self.rig = rig

    def read(self, pics, scene):
        r = super().read(pics, scene)
        if r.raw is not None and rig_of(r.raw["tag"][0]) != self.rig:
            cams = {c: None if p is None else {"sha256": p.sha256, "samples": 0} for c, p in pics.items()}
            return Read(RL.view("UNKNOWN", "camera_fault", None, "?" * 54, "estimate", cams), None, pics, scene)
        return r


class RigReaders:
    name = "MADE-UP readers, one per rig"

    def for_calibration(self, path):
        return RigReader(json.loads(Path(path).read_text())["rig"])


class BlockReaders:
    name = "MADE-UP reader for drawn pictures"

    def for_calibration(self, path):
        return BlockReader()


def rig_of(tid: str) -> str:
    return {"S7-C01": "one", "S7-C02": "two"}.get(tid, "base")


def files(folder: Path) -> dict:
    """{rig: {"file", "sha256"}} of three made-up calibration files."""
    folder.mkdir(exist_ok=True)
    out = {}
    for rig in ("base", "one", "two"):
        raw = json.dumps({"rig": rig}).encode()
        (folder / f"{rig}.json").write_bytes(raw)
        out[rig] = {"file": f"{rig}.json", "sha256": hashlib.sha256(raw).hexdigest()}
    return out


def run(tmp_path, ex, conditions, calibrations=None, stage="S7", doc=None, **kw):
    doc = doc or LT.build(stage, OL.MADE_UP, OL.written_sequences(len(LT.rows(stage))), conditions)
    reg, out = tmp_path / "registry.jsonl", tmp_path / "run"
    if not reg.exists():
        A.declare_attempt(reg, LT.sha256(doc), "smoke", doc["stage"], out, "t")
    R.execute(out, doc, ex, reg, commit="c", tree=lambda: [], memory=lambda: 64.0, code=CODE, calibrations=calibrations, **kw)
    return doc, out, reg


def judge(doc, out, reg, planner, reader, **kw):
    return LC.combined(out, doc, reg, code=CODE, planner=planner, reader=reader, **kw)


def seal(out: Path, tid: str, change, reg=None):
    """Changes a record and its frames' hash and rebuilds the ledger and, if ``reg``, the witness: a forger who can reach every file."""
    p = next(out.glob(f"*/{tid}.json"))
    d = json.loads(p.read_bytes())
    change(d)
    p.write_bytes(json.dumps(d, indent=1, sort_keys=True).encode())
    rows, b = IO.read_lines(out / IO.LEDGER), b""
    for x in rows:
        x["sha256"] = IO.sha((out / x["cell"] / f"{x['tid']}.json").read_bytes())
        b += (json.dumps({**x, IO.CHAIN_KEY[IO.LEDGER]: IO.sha(b)}, sort_keys=True) + "\n").encode()
    (out / IO.LEDGER).write_bytes(b)
    if reg is not None:
        w = W.path_of(reg)
        old = [json.loads(x) for x in w.read_text().splitlines()]
        w.unlink()
        for x in old:
            W.add(reg, x["attempt_id"], x["tid"], next(out.glob(f"*/{x['tid']}.json")), x["start"], x["late"])


def refused(c, tid, why):
    assert c["status"] == "INVALID" and any(p.startswith(tid) and why in p for p in c["verdict"]["problems"]), c["verdict"]["problems"][:4]
    assert tid in c["rescore"]["refused"], c["rescore"]


# ----------------------------------------------------------------------------------------------- E5: the setting in the format
def test_a_setting_acts_on_the_picture_and_both_scorers_make_it_again():
    im = np.full((64, 64, 3), 120, np.uint8)
    keys = {"frame_key": [1], "pattern_key": [2]}
    plain, tinted = ({**s, **keys} for s in (NOMINAL, TINTED))
    a, b = FS.deliver(im, plain), FS.deliver(im, tinted)
    r = b[24:40, 24:40].mean((0, 1)) / a[24:40, 24:40].mean((0, 1))
    assert r[0] > 1.02 and r[2] < 0.99 and abs(r[1] - 1) < 0.02 and b[:4, :4].mean() < 0.96 * b[24:40, 24:40].mean()
    for s in (plain, tinted, {"level": "nominal", **keys}, {"level": "low", "corner_darkening": 0.04, **keys}):
        assert np.array_equal(FS.deliver(im, s), RS.with_noise(im, s))
    assert np.array_equal(a, FS.deliver(im, {"level": "nominal", **keys}))           # written out or left out: the same


def test_two_spellings_of_one_setting_are_the_same_for_both_scorers():
    keys = {"frame_key": [1], "pattern_key": [2]}
    same = [{"level": "nominal", **keys}, {**NOMINAL, **keys}, {"level": "nominal", "wb_error": (1, 1, 1), **keys}]
    other = [None, {"level": "low", **keys}, *({**NOMINAL, k: v, **keys} for k, v in (("wb_error", [1.0, 1.0, 1.01]), ("corner_darkening", 0.01), ("dark_offset_dn", 1.5)))]
    assert all(FS.setting_of(s) == NOMINAL and RS.whole_setting(s) == RS.whole_setting(NOMINAL) for s in same)
    assert all(FS.setting_of(s) != NOMINAL and RS.whole_setting(s) != RS.whole_setting(NOMINAL) for s in other)


def test_the_store_refuses_a_setting_that_is_not_registered(tmp_path):
    im = np.zeros((8, 8, 3), np.uint8)
    s = FS.FrameStore(tmp_path / "x.frames", TINTED)
    s.new_check(1.0, {}, {"slip": [0, 0]})
    s.frame(1, RL.CAMERAS[0], "exposed", 1.0, im, sensor={**TINTED, "frame_key": [1], "pattern_key": [2]})
    for bad in (None, {**NOMINAL, "frame_key": [3], "pattern_key": [2]}, {**TINTED, "level": "low", "frame_key": [3], "pattern_key": [2]}):
        with pytest.raises(ValueError, match="registered"):
            s.frame(1, RL.CAMERAS[0], "exposed", 1.0, im, sensor=bad)
    with pytest.raises(ValueError, match="where they differ"):
        s.frame(1, RL.CAMERAS[0], "exposed", 1.0, im, sensor={**TINTED, "gain": 2, "frame_key": [3], "pattern_key": [2]})
    s.close()


def shape(stage="S8b"):
    """A list as a registered one would have to look: numbers only, nothing is run with it."""
    rows = LT.rows(stage)
    c = lambda n: {"file": f"{n}.json", "sha256": hashlib.sha256(str(n).encode()).hexdigest()}  # noqa: E731
    return [{**t, "sensor": dict(HELD_OUT if t["setting"] == "sensor" else NOMINAL),
             "calibration": c(t["replaces"] or t["tid"]) if t["setting"] == "camera_placement" else c("base")} for t in rows]


def test_the_rules_for_a_registered_list():
    assert LT.condition_problems(shape(), True) == [] and LT.condition_problems(shape("S7"), True) == []
    at = lambda setting, n=0: [i for i, t in enumerate(shape()) if t["setting"] == setting][n]  # noqa: E731
    s, p, a = at("sensor"), at("camera_placement"), at("scene_appearance")
    cases = {
        "no sensor": (a, {"sensor": None}), "another level": (a, {"sensor": {**NOMINAL, "level": "low", "dark_offset_dn": 1.0}}),
        "held-out sensor in another group": (a, {"sensor": HELD_OUT}), "plain sensor in the sensor group": (s, {"sensor": NOMINAL}),
        "same direction": (s, {"sensor": {**HELD_OUT, "wb_error": [1.12, 1.0, 1.12]}}), "green": (s, {"sensor": {**HELD_OUT, "wb_error": [1.12, 1.01, 0.88]}}),
        "too small": (s, {"sensor": {**HELD_OUT, "wb_error": [1.09, 1.0, 0.88]}}), "too large": (s, {"sensor": {**HELD_OUT, "wb_error": [1.16, 1.0, 0.88]}}),
        "corners": (s, {"sensor": {**HELD_OUT, "corner_darkening": 0.31}}), "offset": (s, {"sensor": {**HELD_OUT, "dark_offset_dn": 3.0}}),
        "a field left out": (s, {"sensor": {k: v for k, v in HELD_OUT.items() if k != "wb_error"}}),
        "no calibration": (a, {"calibration": None}), "a path as file": (a, {"calibration": {"file": "../x.json", "sha256": "0" * 64}}),
        "no hash": (a, {"calibration": {"file": "x.json", "sha256": "0"}}),
        "one file with two hashes": (a, {"calibration": {"file": "base.json", "sha256": "0" * 64}}),
        "a second common calibration": (a, {"calibration": {"file": "x.json", "sha256": "0" * 64}}),
        "a rig with the common calibration": (p, {"calibration": shape()[a]["calibration"]}),
        "two rigs with one calibration": (p, {"calibration": shape()[at("camera_placement", 1)]["calibration"]})}
    for name, (i, change) in cases.items():
        t = shape()
        t[i].update(change)
        assert LT.condition_problems(t, True), name


# ---------------------------------------------------------------------------------------- E5: a whole run with sensor noise
@pytest.fixture(scope="module")
def noisy(tmp_path_factory, planner):
    """S7 with drawn pictures; two tours have sensor noise, one of them a white-balance error, dark corners and another offset."""
    d = tmp_path_factory.mktemp("noisy")
    return run(d, F.FakeLoopExecutor(planner, eyes=BlockEyes(), reader=BlockReader()), {"S7-C01": {"sensor": NOMINAL}, "S7-CF1-1": {"sensor": TINTED}})


def test_a_run_with_sensor_noise_is_read_again_by_both_scorers(noisy, planner):
    doc, out, reg = noisy
    c = judge(doc, out, reg, planner, BlockReader())
    assert c["status"] == "REPORTED" and not c["differences"] and c["verdict"]["counts"]["completed"] == 4, (c["differences"], c["verdict"]["problems"][:3])
    lines = [e for e, _ in RD.entries(R.frames_path(out, "S7-CF1-1")) if e["entry"] == "frame"]
    assert all(e["sensor"]["corner_darkening"] == 0.1 and e["clean_sha256"] != e["seen_sha256"] for e in lines) and len(lines) > 20


class OtherSensor(F.FakeLoopExecutor):
    """An executor that does not do what the list says; ``wrong(sensor, n)`` gives what frame n of S7-C01 gets. The store's own refusal is switched off."""

    def __init__(self, *a, wrong, **kw):
        super().__init__(*a, **kw)
        self.wrong = wrong

    def open_frames(self, store):
        store.registered = FS.NOT_CHECKED
        real, n = store.frame, [0]

        def frame(v, cam, kind, time, im, sensor=None):
            n[0] += 1
            return real(v, cam, kind, time, im, sensor=self.wrong(sensor, n[0], cam) if sensor else None)
        store.frame = frame
        super().open_frames(store)


@pytest.mark.parametrize("what,why", [("no noise at all", "another sensor setting"), ("another level", "another sensor setting"), ("one frame", "another sensor setting"),
                                      ("noise used twice", "noise of an earlier frame"), ("a pattern that changes", "another fixed pattern"),
                                      ("one pattern for all cameras", "the same fixed pattern")])
def test_a_tour_with_another_sensor_than_the_registered_one_is_refused(tmp_path, planner, what, why):
    """The reviewer's point: before, a real run without sensor noise would have passed every line."""
    wrong = {"no noise at all": lambda s, n, c: None, "another level": lambda s, n, c: {**s, "level": "low"},
             "one frame": lambda s, n, c: {**s, "corner_darkening": 0.05} if n == 9 else s,
             "noise used twice": lambda s, n, c: {**s, "frame_key": [886300, max(1, n - (n == 9))]},
             "a pattern that changes": lambda s, n, c: {**s, "pattern_key": [886301, 0, RL.CAMERAS.index(c)]} if n > 40 else s,
             "one pattern for all cameras": lambda s, n, c: {**s, "pattern_key": [886300, 0, 0]}}[what]
    doc, out, reg = run(tmp_path, OtherSensor(planner, eyes=BlockEyes(), reader=BlockReader(), wrong=wrong), {"S7-C01": {"sensor": NOMINAL}})
    refused(judge(doc, out, reg, planner, BlockReader()), "S7-C01", why)


# ------------------------------------------------------------------------------------------------ E7: one calibration per rig
def rigs(tmp_path, planner, **kw):
    named = files(tmp_path / "s1")
    cond = {t["tid"]: {"calibration": named[rig_of(t["tid"])]} for t in LT.rows("S7")}
    ex = F.FakeLoopExecutor(planner, readers=RigReaders(), **kw)
    return run(tmp_path, ex, cond, tmp_path / "s1")


def test_several_calibrations_in_one_run(tmp_path, planner):
    doc, out, reg = rigs(tmp_path, planner)
    c = judge(doc, out, reg, planner, RigReaders())
    assert c["status"] == "REPORTED" and not c["differences"] and c["verdict"]["counts"]["completed"] == 4, (c["differences"], c["verdict"]["problems"][:3])
    m = json.loads((out / IO.MANIFEST).read_bytes())
    assert set(m["calibrations"]) == {"base.json", "one.json", "two.json"} == {p.name for p in R.calibrations_dir(out).iterdir()}
    d = json.loads((out / "clean/S7-C02.json").read_bytes())
    assert d["runtime"]["calibration"] == d["calibration"]["sha256"] == m["calibrations"]["two.json"]
    # one fixed reader for such a run: refused, not every tour INVALID for a wrong reason
    v = V.judge(out, doc, reg, code=CODE, planner=planner, reader=RigReader("base"))
    assert v["status"] == "INVALID" and "one fixed calibration" in v["problems"][0]
    assert set(RS.rescore(out, RigReader("base"))["refused"]) == {t["tid"] for t in doc["trials"]}
    # a calibration changed after the run
    p = R.calibrations_dir(out) / "two.json"
    p.write_bytes(p.read_bytes() + b" ")
    c = judge(doc, out, reg, planner, RigReaders())
    assert c["status"] == "INVALID" and c["verdict"]["problems"] == ["calibration two.json is not the registered file"]
    assert RS.rescore(out, RigReaders())["refused"] == ["S7-C02"]


class MixedUp(F.FakeLoopExecutor):
    """The runtime loads the calibration of rig one in the tour of rig two; ``admits``: and says so."""
    admits = True

    def run_tour(self, t, hidden):
        if t["tid"] != "S7-C02":
            return super().run_tour(t, hidden)
        right, self.readers = self.readers, type("Wrong", (), {"for_calibration": lambda s, p: RigReader("one")})()
        try:
            body = super().run_tour(t, hidden)
        finally:
            self.readers = right
        if self.admits:
            body["runtime"]["calibration"] = hashlib.sha256((Path(t["calibration"]).parent / "one.json").read_bytes()).hexdigest()
        return body


@pytest.mark.parametrize("admits,why", [(True, "did not load the calibration registered"), (False, "is not what the frames give")])
def test_a_mix_up_of_two_rigs_is_found(tmp_path, planner, admits, why):
    named = files(tmp_path / "s1")
    ex = MixedUp(planner, readers=RigReaders())
    ex.admits = admits
    doc, out, reg = run(tmp_path, ex, {t["tid"]: {"calibration": named[rig_of(t["tid"])]} for t in LT.rows("S7")}, tmp_path / "s1")
    refused(judge(doc, out, reg, planner, RigReaders()), "S7-C02", why)


def test_two_tours_with_exchanged_calibrations_are_found(tmp_path, planner):
    """The record says what the list says of the other tour, and everything is sealed again."""
    doc, out, reg = rigs(tmp_path, planner)
    one, two = (json.loads((out / f"clean/S7-C0{n}.json").read_bytes())["runtime"]["calibration"] for n in (1, 2))
    seal(out, "S7-C01", lambda d: d["runtime"].update(calibration=two), reg)
    seal(out, "S7-C02", lambda d: d["runtime"].update(calibration=one), reg)
    c = judge(doc, out, reg, planner, RigReaders())
    refused(c, "S7-C01", "did not load")
    refused(c, "S7-C02", "did not load")


def test_no_start_with_a_missing_or_another_calibration_file(tmp_path, planner):
    named = files(tmp_path / "s1")
    cond, ex = {"S7-C01": {"calibration": named["one"]}}, F.FakeLoopExecutor(planner, readers=RigReaders())
    with pytest.raises(R.Refusal, match="one.json is missing"):
        run(tmp_path, ex, cond)
    (tmp_path / "s1/one.json").write_bytes(b"{}")
    with pytest.raises(R.Refusal, match="not the registered file"):
        run(tmp_path, ex, cond, tmp_path / "s1")
    assert not (tmp_path / "run").exists() and ex.calls == []


# ------------------------------------------------------------------------------------------------------------------- E1 to E4
@pytest.fixture(scope="module")
def plain(tmp_path_factory, planner):
    d = tmp_path_factory.mktemp("plain")
    return run(d, F.FakeLoopExecutor(planner), {})


def test_a_turn_in_no_time_is_found_even_if_record_and_frames_agree(tmp_path, planner):
    class Fast(F.FakeLoopExecutor):
        def open_frames(self, store):
            real = store.new_check
            store.new_check = lambda time, data, truth=None: real(time / 100, data, truth)
            frame = store.frame
            store.frame = lambda v, cam, kind, time, im, sensor=None: frame(v, cam, kind, time / 100, im, sensor=sensor)
            super().open_frames(store)

    def change(tid, b):
        for p in b["runtime"]["points"]:
            p["sim_time"] /= 100
        return b
    doc, out, reg = run(tmp_path, Fast(planner, change=change), {})
    refused(judge(doc, out, reg, planner, FF.FakeReader()), "S7-C01", "a turn in less than 1 s")


def test_true_slip_is_reported_beside_the_measured_one(plain, planner):
    doc, out, reg = plain
    c = judge(doc, out, reg, planner, FF.FakeReader())["verdict"]["counts"]
    assert c["harmful_slip_not_flagged"] == {} and c["largest_slip_error_mm_deg"] == {} and c["old_pictures"] == {}
    truth = [x["truth"]["slip"] for x in RD.load(R.frames_path(out, "S7-CF4-1"))]
    assert truth[-1] == [3.0, 1.0] and truth[0] == [0.0, 0.0]
    pts = [{"slip": s, "slip_mm": m, "slip_deg": 0.0} for s, m in (("OK", 0.4), ("SLIP", 1.6))]
    assert V.slip_error({"points": pts}, [[0.5, 0.2], [2.6, 0.0]]) == [1.0, 0.2]


def test_the_true_slip_never_reaches_the_reader(plain, planner):
    seen = []

    class Curious(FF.FakeReader):
        def read(self, pics, scene):
            seen.append(json.dumps(scene))
            return super().read(pics, scene)
    doc, out, reg = plain
    judge(doc, out, reg, planner, Curious())
    assert seen and not any("slip" in s or "truth" in s for s in seen)


def test_the_witness(tmp_path, planner):
    class Killed(BaseException):
        pass

    def kill():
        raise Killed
    ex = F.FakeLoopExecutor(planner)
    with pytest.raises(Killed):
        run(tmp_path, ex, {}, stop_after=3, stop_point="after_ledger", kill=kill)
    doc, out, reg = run(tmp_path, ex, {})
    w = W.path_of(reg)
    c = judge(doc, out, reg, planner, FF.FakeReader())
    assert c["status"] == "REPORTED" and c["verdict"]["witness"] == {"lines": 12, "missing": [], "late": ["S7-C03"], "from": "beside the registry"}
    pushed = tmp_path / "pushed.jsonl"
    pushed.write_bytes(w.read_bytes())
    seal(out, "S7-C01", lambda d: d["audit"].update(g4_clean_ok=False))
    v = judge(doc, out, reg, planner, FF.FakeReader())["verdict"]
    assert v["status"] == "INVALID" and v["problems"] == ["S7-C01: the record is not the one that was witnessed"]
    seal(out, "S7-C01", lambda d: d["audit"].update(g4_clean_ok=False), reg)                # the forger changes the witness beside the registry as well
    assert judge(doc, out, reg, planner, FF.FakeReader())["status"] == "REPORTED"          # KNOWN LIMIT: only the pushed copy shows it
    v = judge(doc, out, reg, planner, FF.FakeReader(), outside=pushed)["verdict"]
    assert v["status"] == "INVALID" and "S7-C01" in v["problems"][0] and v["witness"]["from"] == "outside"
    w.write_bytes(b"".join(w.read_bytes().splitlines(keepends=True)[1:]))
    assert "chain is broken" in judge(doc, out, reg, planner, FF.FakeReader())["verdict"]["problems"][0]


def test_a_list_in_the_registered_form_needs_the_pushed_witness(tmp_path, planner):
    """No registered list can be built yet; this one is written by hand (development seeds), so that the branch for registered data runs once."""
    named = files(tmp_path / "s1")
    doc = LT.build("S7", OL.MADE_UP, OL.written_sequences(12), {t["tid"]: {"sensor": NOMINAL, "calibration": named["base"]} for t in LT.rows("S7")})
    doc["data"] = OL.REGISTERED
    for n, t in enumerate(doc["trials"]):
        t["seed"] = 886310 + n
    assert LT.problems(doc) == []
    doc, out, reg = run(tmp_path, F.FakeLoopExecutor(planner, eyes=BlockEyes(), readers=BlockReaders()), None, tmp_path / "s1", doc=doc)
    v = V.judge(out, doc, reg, code=CODE, planner=planner, reader=BlockReaders())
    assert (v["status"], v["problems"]) == ("INCOMPLETE", ["no outside witness for every record"])
    v = V.judge(out, doc, reg, code=CODE, planner=planner, reader=BlockReaders(), outside=W.path_of(reg))
    assert v["status"] == "REPORTED" and v["witness"]["missing"] == [] and v["counts"]["completed"] == 4


def test_the_code_list_follows_every_import():
    """E6: from the listed files on, every module of the project that is imported anywhere, also inside functions, is listed as well."""
    listed, todo = set(R.code_sha256()), [f for f in R.code_sha256() if f.endswith(".py")]
    folders = ("experiments/D59_g5_closed_loop", "experiments/D47_g5_perception", "experiments/D22_face_reach")
    found = set()
    while todo:
        f = todo.pop()
        if f in found:
            continue
        found.add(f)
        for n in ast.walk(ast.parse((R.REPO / f).read_text(encoding="utf-8"))):
            names = []
            if isinstance(n, ast.Import):
                names = [a.name for a in n.names]
            elif isinstance(n, ast.ImportFrom):
                base = ".".join(Path(f).with_suffix("").parts[1:-n.level]) if n.level else ""
                base = ".".join(x for x in (base, n.module) if x)
                names = [base] + [f"{base}.{a.name}" for a in n.names]
            for x in names:
                todo += [p for p in (f"src/{x.replace('.', '/')}.py", f"src/{x.replace('.', '/')}/__init__.py", *(f"{d}/{x}.py" for d in folders)) if (R.REPO / p).is_file()]
    empty = {p for p in found if p.endswith("__init__.py") and not (R.REPO / p).read_text(encoding="utf-8").strip()}
    assert found - listed - empty == set(), sorted(found - listed - empty)


def test_the_new_fields_of_the_record_are_checked(plain):
    _, out, _ = plain
    d = json.loads((out / "clean/S7-C01.json").read_bytes())
    body = {"runtime": d["runtime"], "audit": d["audit"]}
    assert LR.problems(body) == []
    for change in (lambda r: r.update(calibration="base.json"), lambda r: r.pop("calibration"), lambda r: r["points"][2].update(sim_time=None),
                   lambda r: r["points"][2].pop("sim_time"), lambda r: r["points"][2].update(sim_time=-1.0)):
        b = json.loads(json.dumps(body))
        change(b["runtime"])
        assert LR.problems(b)


# --------------------------------------------------------------------- cases that otherwise only test_d59_loop.py would run in the new format
@pytest.mark.parametrize("point", IO.STOP_POINTS[2:])
def test_a_run_killed_anywhere_gets_one_witness_line_per_record(tmp_path, planner, point):
    class Killed(BaseException):
        pass

    def kill():
        raise Killed
    ex = F.FakeLoopExecutor(planner)
    with pytest.raises(Killed):
        run(tmp_path, ex, {}, stop_after=3, stop_point=point, kill=kill)
    doc, out, reg = run(tmp_path, ex, {})
    c = judge(doc, out, reg, planner, FF.FakeReader())
    w = c["verdict"]["witness"]
    assert c["status"] == "REPORTED" and not c["differences"] and w["lines"] == 12 and w["missing"] == [] and set(w["late"]) <= {"S7-C03"}, c["verdict"]["problems"]


def test_a_mixed_run_in_the_new_format(tmp_path, planner):
    """A void tour, a tour planned after view 2, a lost camera that is tolerated, two frozen cameras without a registered fault."""
    ice = RL.CAMERAS[2:]

    class Ice(F.FakeEyes):
        first = None

        def look(self, tid, k, state, w):
            now = super().look(tid, k, state, w)
            if tid == "S7-C02":
                self.first = self.first or now
                now = {v: {c: self.first[1][c] if c in ice else im for c, im in made.items()} for v, made in now.items()}
            return now
    ex = F.FakeLoopExecutor(planner, eyes=Ice(two_views={"S7-C01"}), boom={"S7-C03"}, measures={"S7-CF7-1": {"cameras": [RL.CAMERAS[0]], "way": "dead"}})
    c = judge(*run(tmp_path, ex, {}), planner, FF.FakeReader())
    v = c["verdict"]
    assert c["status"] == "REPORTED" and not c["differences"], c["differences"] or v["problems"]
    assert v["counts"]["void"] == ["S7-C03"] and v["tours"]["S7-C01"]["class"] == "completed" and v["tours"]["S7-CF7-1"]["class"] == "tolerated"
    old = v["counts"]["old_pictures"]
    assert set(old) == {"S7-C02"} and len(old["S7-C02"]) == c["rescore"]["tours"]["S7-C02"]["old_pictures"] > 20
