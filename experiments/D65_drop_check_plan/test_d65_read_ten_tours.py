"""D65: the reading of the ten aiming tours, tried on round 3's tours laid out like an aiming run, and on made-up releases. No aiming file is opened."""
import json
import os
import shutil
import sys
from pathlib import Path

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import numpy as np  # noqa: E402
import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import drop_rules as D  # noqa: E402
import read_ten_tours as T  # noqa: E402

OLD = Path(os.environ.get("RUBIKNETIC_ROOT", "/mnt/c/dev/Rubiknetic")) / "experiments/E9_scored_g4/pilot_r3/run/results/PR3"
REPORT = {"word": "NOT DECIDED", "whole tours": "3 of 3 whole tours would have passed G4's own rules"}


def made(load, held=True, apB=55.5, k=3, noise=0.0):
    t = np.arange(400) * 0.005
    y = np.array([load(max(0.0, x - 0.5)) for x in t])
    return {"tour": "d1", "k": k, "t": t, "load": y, "noisy": y + noise, "apB": np.full(400, apB), "start": 100, "held": held}


FINE = made(lambda s: 0.884)
HARD = made(lambda s: 0.0 if s < 0.2 else 0.884, k=5)                            # the present rule is in doubt, both ways are not
WORDS = lambda R: [v["word"] for v in T.read(R)["ways"].values()]  # noqa: E731


def test_the_words():
    assert WORDS([FINE]) == ["NOT TESTED"] * 2 and T.read([FINE])["present rule, only reported"]["releases with a chance above 1 per cent"] == {}
    assert WORDS([FINE, HARD]) == ["HOLDS ON THESE TOURS"] * 2
    assert WORDS([FINE, made(lambda s: 0.0 if s < 0.4 else 0.884)]) == ["DOES NOT HOLD", "HOLDS ON THESE TOURS"]
    assert WORDS([FINE, HARD, made(lambda s: 0.0 if s < 0.7 else 0.884, k=7)]) == ["DOES NOT HOLD"] * 2


def test_a_cube_that_was_not_held():
    gone = made(lambda s: 0.0, held=False, apB=86.8)                              # arm B open: way 4 decides as today, way 3 one look later
    r = T.read([FINE, HARD, gone])
    assert [v["word"] for v in r["ways"].values()] == ["DOES NOT HOLD", "HOLDS ON THESE TOURS"] and r["not shown as held"] == ["d1 handoff 3"]
    assert WORDS([HARD, made(lambda s: 0.0, held=False)]) == ["DOES NOT HOLD"] * 2                      # fingers at the cube's width: way 4 later as well
    assert WORDS([FINE, made(lambda s: 0.884, held=False)]) == ["NOT TESTED"] * 2                        # nobody stops: no difference between the ways


def test_a_release_without_a_decision_is_named():
    r = T.read([FINE, {**HARD, "start": None}])
    assert r["releases without a decision"] == ["d1 handoff 5"] and [v["word"] for v in r["ways"].values()] == ["NOT TESTED"] * 2


@pytest.fixture
def run(tmp_path):
    """Three tours of round 3 in the form of an aiming run, with a report."""
    if not (OLD / "s28166.json").is_file():
        pytest.skip("the records are not here")
    for tid in ("s28164", "s28166", "s28170"):
        d = tmp_path / f"d5{tid[1:]}"
        d.mkdir()
        for a, b in ((".json", "json"), (".trace.npz", "trace.npz"), (".signals.npz", "signals.npz")):
            shutil.copyfile(OLD / f"{tid}{a}", d / f"SEALED_tour.{b}")
        (d / "SEALED_t2__without.json").write_text("a copy, never opened")
        (tmp_path / f"{d.name}.ok").write_text("x")
    (tmp_path / "REPORT.json").write_text(json.dumps(REPORT))
    return tmp_path


def ask(run, monkeypatch, capsys, stored=True):
    data = (run / "REPORT.json").read_bytes() if stored and (run / "REPORT.json").is_file() else b"other"
    monkeypatch.setattr(T.subprocess, "run", lambda *a, **k: type("R", (), {"returncode": 0, "stdout": data})())
    monkeypatch.setattr(sys, "argv", ["x", "read", "--run", str(run), "--git-dir", "g", "--report", "abc:REPORT.json"])
    code = T.main()
    o = capsys.readouterr()
    return code, json.loads(o.out) if o.out else o.err


def test_round_3s_tours_laid_out_like_the_ten(run, monkeypatch, capsys):
    code, r = ask(run, monkeypatch, capsys)
    assert code == 0 and r["tours"] == 3 and r["held"] == r["releases"] and len(r["files"]) == 9 and r["program"] == T.checksum()
    hard = r["present rule, only reported"]["releases with a chance above 1 per cent"]
    assert hard == {"d528166 handoff 13": pytest.approx(0.165, abs=6e-4), "d528170 handoff 7": pytest.approx(0.029, abs=6e-4)} and [v["word"] for v in r["ways"].values()] == ["HOLDS ON THESE TOURS"] * 2


def test_the_robots_own_decision_comes_out_again(run):
    for d in ("d528164", "d528166", "d528170"):
        rec = json.loads((run / d / "SEALED_tour.json").read_bytes())
        log = {a["k"]: (a["result"], len(a["windows"])) for a in rec["A7d_log"]}
        assert {r["k"]: T.decision(r) for r in T.one_tour(run / d)} == log


@pytest.mark.parametrize("what", ["STOP", "NOT_COMPLETE", "no report", "not committed", "other word"])
def test_nothing_is_opened_unless_the_report_is_there_and_committed(run, monkeypatch, capsys, what):
    if what in ("STOP", "NOT_COMPLETE"):
        (run / what).write_text("x")
    elif what == "no report":
        (run / "REPORT.json").unlink()
    elif what == "other word":
        (run / "REPORT.json").write_text(json.dumps({**REPORT, "word": "NOT DECIDED: not complete"}))
    monkeypatch.setattr(T, "one_tour", lambda f: pytest.fail("a sealed file was opened"))
    code, r = ask(run, monkeypatch, capsys, stored=what != "not committed")
    assert code == 2 and r["word for every way"] == "NOT TESTED" and "ways" not in r


def test_a_missing_tour_is_no_reading(run, monkeypatch, capsys):
    (run / "d528164.ok").unlink()
    assert ask(run, monkeypatch, capsys)[0] == 7


def test_the_page_names_this_program():
    page = (HERE / "READING_RULE_TEN_TOURS.md").read_text(encoding="utf-8")
    assert T.checksum() in page and all(w in page for w in ("HOLDS ON THESE TOURS", "DOES NOT HOLD", "NOT TESTED", "main line only"))
