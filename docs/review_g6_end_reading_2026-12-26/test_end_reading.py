"""Reviewer's own cases for the reading at the end of a solve, branch g6-end-reading at 14f27ff4. Stand-ins only: no MuJoCo, planner, compiler or simulation. "finding" passes as long as the weakness is there."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import copy  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import shutil  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

TOOLS = Path(os.environ.get("G6_END", "/mnt/c/dev/Rubiknetic_wt_g6_endread")) / "experiments/D49_g6_offline"
sys.path[:0] = [str(TOOLS), str(TOOLS.parents[1] / "src")]
import test_d49_camera_end_joined as J  # noqa: E402
from test_d49_camera_end_joined import cam, finished, fixture_list  # noqa: E402,F401

CE, CR, RS, RR, X, GI, T = J.CE, J.CR, J.RS, J.RR, J.X, J.GI, J.T
GOOD, OTHER = J.GOOD, J.OTHER


def end_only(monkeypatch, fail):
    """``write_new`` fails for the files of the end only. ``fail(name)``: "before" or "after" the file is there, or None."""
    real = CR.write_new

    def write(path, raw):
        how = fail(path.name) if "_camera_end" in str(path) else None
        if how == "before":
            raise OSError(28, "No space left on device")
        real(path, raw)
        if how == "after":                                                    # link done, then the error: removing the temporary file or closing fails
            raise OSError(5, "Input/output error")
    monkeypatch.setattr(CR, "write_new", write)


NAMES = ["request_1.json", "picture_1_1.txt", "picture_1_2.txt", "request_2.json", "picture_2_1.txt", "picture_2_2.txt", "reading.json", "END.json"]


@pytest.mark.parametrize("name", NAMES)
def test_a_full_disk_at_any_file_leaves_a_valid_run(cam, monkeypatch, name):  # noqa: F811
    cam.one()
    cam.side.views_needed = 2
    cam.ex = {"pose": True, "end": {"shows": GOOD}}
    end_only(monkeypatch, lambda n: "before" if n == name else None)
    assert cam.run() == 1
    v = cam.verdict()
    assert J.record(cam)["g6"]["camera_end"]["word"] == "NOT_READ" and v["combined_status"] == "REPORTED" and T.passed(v) == [J.PASSES], v["primary"]["integrity_problems"]


@pytest.mark.parametrize("name", ["reading.json", "END.json"])
def test_finding_an_error_after_the_file_is_there_makes_the_whole_run_invalid(cam, monkeypatch, name):  # noqa: F811
    cam.one()
    cam.ex = {"pose": True, "end": {"shows": GOOD}}
    end_only(monkeypatch, lambda n: "after" if n == name else None)
    assert cam.run() == 1
    v = cam.verdict()
    assert v["combined_status"] == "INVALID" and any("camera end" in str(p) for p in v["primary"]["integrity_problems"])


def test_finding_a_new_run_without_any_word_about_the_end_passes_as_an_old_one(finished, tmp_path):  # noqa: F811
    r = J.Run(finished, tmp_path)
    J.silent(r)
    shutil.rmtree(CE.folder(r.out))
    assert r.first() == [] == r.second() and CE.verdict_report(r.recs, {}) is None       # both checks and the report are silent
    assert "experiments/D49_g6_offline/g6_camera_end.py" in GI.PIN_WHEN_PRESENT           # the manifest's own list of pinned code could tell


def test_finding_the_whole_verdict_does_not_miss_the_end_either(cam):  # noqa: F811
    """A program that forgets the field in every record: nothing says that the cameras were to look."""
    cam.one()
    cam.ex = {"pose": True}
    real, X.CR.block_now = X.CR.block_now, lambda j: {k: v for k, v in j["camera"]["session"].block.items()}
    try:
        assert cam.run() == 1
    finally:
        X.CR.block_now = real
    v = cam.verdict()
    assert v["combined_status"] == "REPORTED" and "camera_ends" not in v["primary"] and CE.OPEN not in v["primary"]["unresolved"]


@pytest.mark.parametrize("change", [{"word": "SEEN_NOT_SOLVED"}, {"word": "NOT_READ", "read_state": None, "kept": False}, {"views": 2}])
def test_finding_another_word_in_the_repeat_run_is_a_mismatch(cam, change):  # noqa: F811
    """"It decides nothing", but R10 compares it, and a genuine mismatch there makes the combined verdict INVALID (g6_combined)."""
    cam.one()
    cam.ex = {"pose": True, "end": {"shows": GOOD}}
    assert cam.run() == 1
    a = J.record(cam)
    b = copy.deepcopy(a)
    b["g6"]["camera_end"].update(change)
    assert RR.leaf_diffs(RR.comparable(a), RR.comparable(b))
    assert RR.RERUN_MISMATCH_RULE and "INVALID" in (TOOLS / "g6_combined.py").read_text(encoding="utf-8")


@pytest.mark.parametrize("e", [KeyboardInterrupt(), SystemExit(1)])
def test_what_is_no_exception_still_costs_the_record(cam, e):  # noqa: F811
    def shots(_n):
        raise e
    cam.one()
    cam.ex = {"end": {"shows": GOOD, "shots": shots}}
    with pytest.raises(BaseException) as got:
        cam.run()
    assert not (cam.out / "G6fake" / f"{J.PASSES}.json").exists(), got


def test_a_foreign_record_does_not_break_the_verdict(cam):  # noqa: F811
    cam.one()
    cam.ex = {"pose": True, "end": {"shows": GOOD}}
    assert cam.run() == 1
    f = cam.out / "G6fake" / f"{J.PASSES}.json"
    (f.parent / "g6f_99999.json").write_bytes(f.read_bytes().replace(b"g6f_28145", b"g6f_99999"))
    assert cam.verdict()["combined_status"] == "INVALID"


# ---- cases that neither the code nor its tests name: what do the two checks say? ----------------------------------------------------------------------------------------------------
def two_views(r):
    q = r.load("request_1.json")
    for i, v in enumerate(q["views"], 1):
        shutil.copy(r.d / f"picture_1_{i}.txt", r.d / f"picture_2_{i}.txt")
    r.put("request_2.json", {**q, "views": [{**v, "view": 2} for v in q["views"]]})
    x = r.load("reading.json")
    r.put("reading.json", {**x, "pictures": x["pictures"] * 2})
    r.bind(pictures=r.e["pictures"] * 2, moments=[r.e["moments"][0]] * 2)
    r.b["views"] = 2


def second_view_is_the_start(r):
    two_views(r)
    s = CR.attempt_folder(r.out, r.k, 1)
    for f in s.glob("picture_1_*"):
        shutil.copy(f, r.d / f.name.replace("picture_1", "picture_2"))
    q, names = r.load("request_2.json"), [v["sha256"] for v in json.loads((s / "request_1.json").read_bytes())["views"]]
    r.put("request_2.json", {**q, "views": [{**v, "sha256": h} for v, h in zip(q["views"], names)]})
    pics = r.e["pictures"][:2] + names
    r.put("reading.json", {**r.load("reading.json"), "pictures": pics})
    r.bind(pictures=pics)


def both_views_called_one(r):
    two_views(r)
    q = r.load("request_2.json")
    r.put("request_2.json", {**q, "views": [{**v, "view": 1} for v in q["views"]]})
    r.bind()


def stand_in_denied(r):
    r.b["stand_in"] = r.e["stand_in"] = False
    r.bind()


def time_far_away(r):
    r.moment(time=1e9)


def steps_backwards(r):
    r.moment(steps=-5)


def words_as_text(r):
    x = r.load("reading.json")
    s = x["fields"]["camera_observed_state"]
    x["fields"]["camera_observed_state"] = r.b["read_state"] = {k: [str(v) for v in s[k]] for k in s}
    r.put("reading.json", x)
    r.bind()


def reader_says_no_but_word_unread(r):
    (r.d / "reading.json").unlink()
    r.e.update(word="NOT_READ", reading_sha256=None, error="RuntimeError: x")
    r.put("END.json", r.e)
    r.b.update(end_sha256=CR.sha((r.d / "END.json").read_bytes()), word="NOT_READ", reading_sha256=None, read_state=None, error="RuntimeError: x")


CASES = {"two good views": (two_views, False, False), "the second view shows the start": (second_view_is_the_start, False, False), "both views are called 1": (both_views_called_one, None, None),
         "a stand-in that denies it": (stand_in_denied, True, True), "a look long after the tour": (time_far_away, False, False), "steps of the simulation that cannot be": (steps_backwards, False, False),
         "numbers as text": (words_as_text, None, None), "a reading taken away with an excuse": (reader_says_no_but_word_unread, False, False)}


@pytest.mark.parametrize("name", CASES)
def test_own_cases_in_both_checks(finished, tmp_path, name):  # noqa: F811
    r = J.Run(finished, tmp_path)
    do, one, two = CASES[name]
    do(r)
    a, b = r.first(), r.second()
    print(f"\n{name}: first {a or 'nothing'} | second {b or 'nothing'}")
    assert (one is None or bool(a) is one) and (two is None or bool(b) is two), (a, b)
