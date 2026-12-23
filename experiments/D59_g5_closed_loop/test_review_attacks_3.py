"""Closure check of D59 revision 3 (2026-12-23), by the reviewer: attacks on the saved frames and on what both scorers share (made-up data except
one test on saved step-2 pictures; MuJoCo blocked).

As before each test states what SHOULD hold, and a strict xfail marks a case that gets through today.
Run: [D59_STAND_IN_IMAGES=<folder with images.npz>] PYTHONPATH=src python -B -m pytest -p no:cacheprovider
     experiments/D59_g5_closed_loop/test_review_attacks_3.py
"""
from __future__ import annotations

from test_review_attacks import GOOD, hole, planner, st  # noqa: F401  (sets the paths and blocks MuJoCo)

import hashlib
import json
import os

import numpy as np
import pytest

import fake_frames as FF
import fake_loop_executor as F
import frame_store as FS
import loop_combined as LC
import loop_records as LR
import loop_rescore as RS
import loop_runner as R
import reading_log as RL
import reread as RD
import test_d59_loop as T
from test_d59_loop import good  # noqa: F401
from test_review_attacks_2 import invent


def entries(path):
    """[(line without prev, payload)] of a frame file."""
    return [({k: v for k, v in e.items() if k != "prev"}, bytes(p)) for e, p in RD.entries(path)]


def rewrite(out, tid, items, change=None):
    """A forger who knows every format: new frame file with a good chain, its hash in the record, ledger rebuilt. ``change``: edits the record."""
    path, h, raw = R.frames_path(out, tid), hashlib.sha256(), b""
    for e, p in items:
        x = (json.dumps({**e, "bytes": len(p), "prev": h.hexdigest()}, sort_keys=True) + "\n").encode() + p
        h.update(x)
        raw += x
    path.write_bytes(raw)

    def fn(d):
        d["frames"].update(sha256=h.hexdigest(), entries=len(items))
        if change:
            change(d)
    T.edit(out, tid, fn)


def refused(c, tid):
    """Both scorers refuse this tour, not only one."""
    assert c["status"] == "INVALID" and any(p.startswith(tid) for p in c["verdict"]["problems"]), (c["status"], c["verdict"]["problems"][:3])
    assert tid in c["rescore"]["refused"]


def looks(out, tid):
    """{check: [(entry, payload), ...]} of the frames, without the scene lines."""
    by = {}
    for e, p in entries(R.frames_path(out, tid)):
        if e["entry"] != "scene":
            by.setdefault(e["k"], []).append((e, p))
    return by


def put(out, tid, new):
    """The file with the pictures of some checks replaced: {check: [(entry, payload)]}; check numbers and times are made to fit."""
    items, done = [], set()
    for e, p in entries(R.frames_path(out, tid)):
        if e["entry"] == "scene":
            items.append((e, p))
            clock = e["sim_time"]
            if e["k"] in new:
                items += [({**x, "k": e["k"], "sim_time": clock}, q) for x, q in new[e["k"]]]
                done.add(e["k"])
        elif e["k"] not in new:
            items.append((e, p))
    assert done == set(new)
    return items


def turn_at(out, tid):
    d = json.loads(next(out.glob(f"*/{tid}.json")).read_bytes())
    return next(p["k"] for p in d["runtime"]["points"] if p["kind"] == "post_turn")


# ------------------------------------------------------------------------------------------------ frames swapped or replayed
def test_frames_swapped_between_two_looks_are_found(good, tmp_path, planner):  # noqa: F811
    doc, out, reg = T.copied(good, tmp_path)
    k, by = turn_at(out, "S8b-C02"), looks(out, "S8b-C02")
    rewrite(out, "S8b-C02", put(out, "S8b-C02", {k: by[k - 1], k - 1: by[k]}))
    refused(T.judge(doc, out, reg, planner), "S8b-C02")


def test_frames_swapped_between_two_tours_are_found(good, tmp_path, planner):  # noqa: F811
    """Files and hashes of two clean tours exchanged, both records sealed again."""
    doc, out, reg = T.copied(good, tmp_path)
    a, b = (entries(R.frames_path(out, x)) for x in ("S8b-C02", "S8b-C03"))
    rewrite(out, "S8b-C02", b)
    rewrite(out, "S8b-C03", a)
    c = T.judge(doc, out, reg, planner)
    refused(c, "S8b-C02")
    refused(c, "S8b-C03")


def test_a_look_replayed_with_its_reading_is_found(good, tmp_path, planner):  # noqa: F811
    """The pictures of the check before are shown again at a check where the cube has the same state, and the reading is made from them."""
    doc, out, reg = T.copied(good, tmp_path)
    d = json.loads(next(out.glob("*/S8b-C02.json")).read_bytes())
    s = d["audit"]["states"]
    k = next(i for i in range(2, len(s)) if s[i] == s[i - 1])
    by = looks(out, "S8b-C02")

    def change(r):
        r["runtime"]["readings"][k] = {**r["runtime"]["readings"][k - 1], "id": f"r{k}"}
    rewrite(out, "S8b-C02", put(out, "S8b-C02", {k: by[k - 1]}), change)
    refused(T.judge(doc, out, reg, planner), "S8b-C02")


@pytest.mark.skipif("D59_STAND_IN_IMAGES" not in os.environ, reason="saved step-2 images not given")
def test_a_replayed_clean_frame_with_new_sensor_noise_is_seen_as_old(tmp_path):
    """Real saved pictures: the same clean frames twice, with two noise draws, so that all delivered hashes are new."""
    import measure_reread as MR
    s = MR.stand_ins([0])[0]
    store = FS.FrameStore(tmp_path / "x.frames")
    shas = []
    for k in range(2):
        store.new_check(1.0 + k, s["scene"])
        shas += [store.frame(1, c, "exposed", 1.0 + k, im, pixel_format="BayerRG8", sensor=MR.noise(0, n, draw=k))[1]
                 for n, (c, im) in enumerate(s["images"].items())]
    info = store.close()
    assert len(set(shas)) == 8

    class NoReader(FF.FakeReader):
        def read(self, pics, scene):
            return FF.Read(RL.view("UNKNOWN", "camera_fault", None, "?" * 54, "estimate", {c: {"sha256": p.sha256, "samples": 0} for c, p in pics.items()}),
                           None, pics, scene)
    pts = [{"kind": kind, "step": None, "expected": None, "evidence": "ABSTAIN", "slip": None, "slip_mm": None, "slip_deg": None}
           for kind in ("start", "final")]
    reads = [RL.make(f"r{k}", RL.view("UNKNOWN", "camera_fault", None, "?" * 54, "estimate",
                                      {c: {"sha256": h, "samples": 0} for c, h in zip(RL.CAMERAS, shas[4 * k:4 * k + 4])})) for k in range(2)]
    rec = {"runtime": {"points": pts, "readings": reads, "plan": None, "commanded": []}, "frames": info, "audit": {}}
    a, b = RD.reread(rec, tmp_path / "x.frames", NoReader()), RS.frames_agree(rec, tmp_path / "x.frames", NoReader())
    old = {(1, c) for c in RL.CAMERAS}
    assert a == {"problems": [], "stale": [set(), old]} and b == (True, [set(), old])


@hole("E1: a frozen camera in a clean tour is known to both scorers (stale), but no report names it")
def test_two_cameras_frozen_in_a_clean_tour_are_reported(tmp_path, planner):  # noqa: F811
    """Two of four cameras show the start picture for ever, without a registered fault. The tour completes with the other two."""
    ice = RL.CAMERAS[2:]

    class Ice(F.FakeEyes):
        first = None

        def look(self, tid, k, state, w):
            now = super().look(tid, k, state, w)
            if tid == "S8b-C03":
                self.first = self.first or now
                now = {v: {c: self.first[1][c] if c in ice else im for c, im in made.items()} for v, made in now.items()}
            return now
    c = T.judge(*T.tour(tmp_path, planner, eyes=Ice()), planner)
    if c["status"] == GOOD:
        rest = {k: v for k, v in c["verdict"]["counts"].items() if k not in ("slip_measured", "completed_by_setting")}
        assert "S8b-C03" in json.dumps(rest)


# --------------------------------------------------------------------------------------------- frames, hashes and record together
@hole("E2: files alone cannot show it. The hash of the frames has no witness outside the run folder")
def test_a_failed_run_cannot_be_repaired_afterwards(tmp_path, planner):  # noqa: F811
    """A run with one wrong KNOWN reading fails. Later somebody replaces the pictures of that check, their hashes, the reading and the seals."""
    eyes = F.FakeEyes(wrong_at={("S8b-C01", 3): st("L2 F")})
    mon = lambda p, s, b: (LR.CONTINUE, None, None) if p["k"] == 3 else F.good_monitor(p, s, b)  # noqa: E731
    doc, out, reg = T.tour(tmp_path, planner, eyes=eyes, monitor=mon)
    assert T.judge(doc, out, reg, planner)["status"] == "FAIL"
    s = json.loads(next(out.glob("*/S8b-C01.json")).read_bytes())["runtime"]["points"][3]["expected"]
    made = FF.pictures(("invented", "S8b-C01", 3), "KNOWN", "all_facelets_read_legal", s, s)
    store = FS.FrameStore(tmp_path / "new.frames")
    store.new_check(1.0, {})
    for c, im in made.items():
        store.frame(1, c, "metering", 1.0, im)
    store.close()
    new = [x for x in entries(tmp_path / "new.frames") if x[0]["entry"] == "frame"]

    def change(d):
        invent(d, "S8b-C01", 3)
        if d["runtime"]["points"][3]["slip"] == "OK":
            d["runtime"]["points"][3].update(slip_mm=0.0, slip_deg=0.0)
    rewrite(out, "S8b-C01", put(out, "S8b-C01", {3: new}), change)
    c = T.judge(doc, out, reg, planner)
    assert c["status"] not in (GOOD,), c["status"]


# ---------------------------------------------------------------------------------------------------- readings without a frame
@pytest.mark.parametrize("what", ["no_entries", "three_cameras", "no_check", "one_check_more"])
def test_a_reading_without_a_frame_is_found(good, tmp_path, planner, what):  # noqa: F811
    doc, out, reg = T.copied(good, tmp_path)
    items, k = entries(R.frames_path(out, "S8b-C02")), 4
    if what == "no_entries":
        items = [x for x in items if x[0]["k"] != k or x[0]["entry"] == "scene"]
    elif what == "three_cameras":
        items.remove(next(x for x in items if x[0]["k"] == k and x[0]["entry"] == "frame"))
    elif what == "no_check":
        items = [({**e, "k": e["k"] - (e["k"] > k)}, p) for e, p in items if e["k"] != k]
    else:
        n = items[-1][0]["k"] + 1
        items.append(({"entry": "scene", "k": n, "sim_time": 1e6, "data": {}}, b""))
    rewrite(out, "S8b-C02", items)
    refused(T.judge(doc, out, reg, planner), "S8b-C02")


@hole("E3: the record has no time for its check points, so the time of a frame is compared with nothing")
def test_the_time_of_a_look_has_to_fit_the_tour(good, tmp_path, planner):  # noqa: F811
    """All looks of a tour of hours within one thousandth of a second."""
    doc, out, reg = T.copied(good, tmp_path)
    items = [({**e, "sim_time": 1.0 + 1e-5 * e["k"]}, p) for e, p in entries(R.frames_path(out, "S8b-C02"))]
    rewrite(out, "S8b-C02", items)
    assert T.judge(doc, out, reg, planner)["status"] != GOOD


# ------------------------------------------------------------------------------------------------- two scorers, one or two files
@pytest.mark.parametrize("what", ["frames", "frames_and_record"])
def test_a_file_that_changes_between_the_two_scorers_is_no_pass(good, tmp_path, planner, monkeypatch, what):  # noqa: F811
    doc, out, reg = T.copied(good, tmp_path)
    real = LC.V.judge

    def judge(*a, **k):
        v = real(*a, **k)
        by = looks(out, "S8b-C02")
        i = turn_at(out, "S8b-C02")
        items = put(out, "S8b-C02", {i: by[i - 1], i - 1: by[i]})
        if what == "frames":
            p = R.frames_path(out, "S8b-C02")
            p.write_bytes(p.read_bytes()[:-1] + b"x")
        else:
            rewrite(out, "S8b-C02", items)
        return v
    monkeypatch.setattr(LC.V, "judge", judge)
    c = T.judge(doc, out, reg, planner)
    assert c["verdict"]["status"] == GOOD and c["status"] == "DISAGREEMENT"


@hole("E4: runtime and both scorers use one reader. The audit part has no true slip, so nothing else can show this error")
def test_an_error_of_the_shared_reader_is_found(tmp_path, planner, monkeypatch):  # noqa: F811
    """The slip measure answers 0.4 mm for every slip below 2.6 mm. All clean tours slip by 2.5 mm (harmful by the plan) after the first check; the CF4
    tours slip by 3 mm and are caught."""
    real = FF.FakeReader.slip

    def wrong(self, reference, now):
        x = real(self, reference, now)
        return x if x is None or x[0] >= 2.6 else (min(x[0], 0.4), x[1])

    class Slipping(F.FakeEyes):
        def look(self, tid, k, state, w):
            return super().look(tid, k, state, {**w, "slip": (2.5 * (k % 2), 0.0)} if "-C0" in tid or "-C1" in tid else w)
    monkeypatch.setattr(FF.FakeReader, "slip", wrong)
    c = T.judge(*T.tour(tmp_path, planner, eyes=Slipping()), planner)
    assert c["status"] != GOOD


# ------------------------------------------------------------------------------------------------ what the format cannot hold yet
@hole("E5: SENSOR_KEYS has the level only, so the held-out sensor setting of S8b (4 clean and 8 fault tours) cannot be saved")
def test_the_store_can_hold_a_sensor_with_white_balance_error_and_corner_darkening(tmp_path):
    s = FS.FrameStore(tmp_path / "x.frames")
    s.new_check(1.0, {})
    try:
        s.frame(1, RL.CAMERAS[0], "exposed", 1.0, np.zeros((8, 8, 3), np.uint8),
                sensor={"level": "nominal", "frame_key": [1], "pattern_key": [2], "wb_error": [1.04, 1.0, 0.96], "corner_darkening": 0.1})
    finally:
        s.close()


@hole("E6: a change in one of these modules after the run is not noticed by the code hashes")
def test_the_code_list_names_every_module_of_the_reader():
    need = {f"src/rubiknetic/perception/{m}.py" for m in ("camera", "colour", "cube_model", "edge_pose", "exposure", "occlusion", "slip")}
    assert need <= set(R.CODE), sorted(need - set(R.CODE))
