"""Reviewer's tests of version 3 of the R6 programs, g5-perception-kickoff at c7b92d46 (2026-12-25). DEVELOPMENT; UNSCORED. Run with G5_TREE from the project's folder; G5_WINDOWS: a scratch folder on the Windows disk.
Stand-in programs only; no MuJoCo, no picture, no verdict that counts."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import itertools  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import shutil  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

TREE = Path(os.environ["G5_TREE"])
D47 = TREE / "experiments/D47_g5_perception"
for f in (TREE / "tests", D47, TREE / "src"):
    sys.path.insert(0, str(f))

import step24_plan as PL  # noqa: E402
import step24_run as RN  # noqa: E402
import step24_verdict as V  # noqa: E402
import test_perception_step24_rigs as T  # noqa: E402

SC = T.SC
rows = lambda b, e: RN.Journal(b.trial.folder / "journal.jsonl").of(e)  # noqa: E731


@pytest.fixture
def windows():
    """A new folder on the Windows disk, where the real trial writes; the rehearsal and the author's tests write to WSL's own disk."""
    d = Path(os.environ["G5_WINDOWS"]) / f"t{os.getpid()}"
    d.mkdir(parents=True)
    yield d
    shutil.rmtree(d)


# ---- 2. scoring before the end ------------------------------------------------------------------------------------------------------------------------------------------------
def test_never_a_second_verdict_or_score_and_never_a_score_before_its_verdict(tmp_path):
    """90 trials: a trouble in the verdict or the score of the last or middle setup, followed by another start with old or new code, or by closing. Counted from what the stand-in programs wrote down when they ran."""
    i = 0
    for o, n, step, what, then in itertools.product((("PASS",) * 3, ("PASS", "SERIOUS", "PASS"), ("FAIL", "PASS", "SERIOUS")), (1, 2), ("verdict", "score"), ("die", "die after", "bad"), ("same", "new", "close")):
        if "SERIOUS" in o[:n]:
            continue
        i += 1
        d = tmp_path / str(i)
        d.mkdir()
        b = T.Bench(d, o, plan={(n, step): [what]}, max_starts=1)
        try:
            b.run()
        except RN.Stop:
            try:
                if then == "close":
                    RN.Runner(b.trial, "", b.command, beat=0.05).close(SC.summary, because="x")
                else:
                    b.run("aaaaaaa" if then == "same" else "bbbbbbb")
            except RN.Stop:
                pass
        ran = b.ran()
        for r in range(3):
            seen = {s: [k for k, x in enumerate(ran) if x == f"{r} {s}"] for s in ("verdict", "score")}
            again = {s: len(seen[s]) - (1 if (r, s) == (n, step) and what != "die after" else 0) for s in seen}
            assert again["verdict"] <= 1 and again["score"] <= 1, (o, n, step, what, then, ran)
            assert not seen["score"] or seen["verdict"][-1] < seen["score"][0]
            assert len([x for x in rows(b, "done") if (x["rig"], x["step"]) == (r, "verdict")]) <= 1 and len([x for x in rows(b, "done") if (x["rig"], x["step"]) == (r, "score")]) <= 1
        assert len(rows(b, "end")) <= 1
    assert i == 90


def test_the_score_is_never_made_again_when_it_exists(tmp_path):
    b = T.Bench(tmp_path, ("PASS", "PASS", "SERIOUS"), plan={(2, "score"): ["die after"]}, max_starts=1)
    assert b.run()["outcome"] == "SERIOUS" and b.ran().count("2 score") == 1


def test_the_hours_are_a_firm_end_although_not_now_costs_no_start(tmp_path):
    b = T.Bench(tmp_path, plan={(0, "pictures-0"): ["later"] * 50}, max_starts=1, max_hours=1.0)
    for _ in range(3):
        b.stops(RN.LATER)
    RN.Journal(b.trial.folder / "journal.jsonl").write(event="later", rig=0, step="pictures-0", seconds=3600.0)
    b.stops(RN.LIMIT, match="hours")
    assert rows(b, "end")[0]["outcome"] == "NOT FINISHED"


def test_a_closing_score_that_hangs_is_ended_too(tmp_path):
    """No limit of the trial stops the closing score, but its own ten minutes do."""
    b = T.Bench(tmp_path, ("PASS", "PASS", "SERIOUS"), plan={(2, "score"): ["die", "slow"]}, max_starts=1)
    b.stops(RN.LATER)
    b.stops(RN.FAILED, match="longer than 1 s", seconds={**RN.SECONDS, "score": 1})
    assert not rows(b, "end")


# ---- 3. repeated attempts, on the disk where the trial writes ------------------------------------------------------------------------------------------------------------------
def test_all_kinds_of_writing_work_on_the_windows_disk(windows):
    b = T.Bench(windows, ("PASS", "FAIL", "PASS"), plan={(1, "verdict"): ["die"]})
    b.stops(RN.LATER)
    assert b.run()["outcome"] == "MIXED"
    f = windows / "verdict_d5.json"
    V.write_once(f, {"a": 1})                                            # a hard link: not every disk has them
    with pytest.raises(FileExistsError):
        V.write_once(f, {"a": 2})
    assert json.loads(f.read_text()) == {"a": 1}
    r = RN.Runner(b.trial, "", look=True)
    for i in range(300):                                                 # about the number of signs of life of the whole trial
        r.sign(float(i))
        if i % 50 == 0:
            assert json.loads(r.alive.read_text())["seconds"] == i


@pytest.mark.parametrize("times", [1, 3])
def test_a_held_file_gives_no_doubled_and_no_half_line(tmp_path, monkeypatch, times):
    """Every opening of the journal is refused ``times`` times before it works."""
    import builtins
    real, left = builtins.open, {"n": times}

    def held(f, mode="r", *a, **k):
        if str(f).endswith("journal.jsonl") and mode == "ab":
            if left["n"]:
                left["n"] -= 1
                raise PermissionError(13, "held")
            left["n"] = times
        return real(f, mode, *a, **k)
    monkeypatch.setattr(PL.time, "sleep", lambda s: None)
    monkeypatch.setattr(builtins, "open", held)
    j = RN.Journal(tmp_path / "journal.jsonl")
    for i in range(20):
        j.write(event="x", i=i)
    monkeypatch.undo()
    assert [x["i"] for x in RN.Journal(tmp_path / "journal.jsonl").rows] == list(range(20))


def test_a_verdict_whose_file_is_held_is_written_once_and_whole(tmp_path, monkeypatch):
    real, n = os.link, iter([1, 1, 0])

    def held(a, b):
        if next(n):
            raise PermissionError(13, "held")
        return real(a, b)
    monkeypatch.setattr(PL.time, "sleep", lambda s: None)
    monkeypatch.setattr(V.os, "link", held)
    V.write_once(tmp_path / "v.json", {"a": 1})
    assert json.loads((tmp_path / "v.json").read_text()) == {"a": 1} and [x.name for x in tmp_path.iterdir()] == ["v.json"]


def test_a_file_held_for_long_stops_the_watcher_and_loses_nothing(tmp_path, monkeypatch):
    """Longer than the repeated attempts: the journal cannot note a finished verdict. The next start finds the verdict and takes it."""
    b, real = T.Bench(tmp_path), RN.Journal.write

    def held(self, **x):
        if x["event"] == "done" and x["step"] == "verdict" and not flag:
            flag.append(1)
            raise PermissionError(13, "held")
        return real(self, **x)
    flag = []
    monkeypatch.setattr(RN.Journal, "write", held)
    with pytest.raises(PermissionError):
        b.run()
    assert b.run()["outcome"] == "ALL ACCEPTED AND GOOD" and b.ran().count("0 verdict") == 1
