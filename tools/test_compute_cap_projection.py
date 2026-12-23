"""Tests of tools/compute_cap_projection.py: the committed PR2 records (read only) and synthetic PR3 folders in tmp_path.
Nothing under the real pilot_r3/ is read or listed (the PR3 tests use a synthetic repository)."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("ccp", Path(__file__).with_name("compute_cap_projection.py"))
CCP = importlib.util.module_from_spec(spec)
spec.loader.exec_module(CCP)
REPO = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def fake_proc(tmp_path, monkeypatch):
    """Ruling V8: the runner-process check reads a fabricated, empty /proc (never the machine's)."""
    p = tmp_path / "proc"
    p.mkdir()
    monkeypatch.setattr(CCP, "PROC", str(p))
    return p


def test_committed_pr2_records_reproduce_the_review_figures(capsys):
    assert CCP.main(["--pilot", "PR2", "--repo", str(REPO)]) == 0
    out = dict(ln.split(": ", 1) for ln in capsys.readouterr().out.splitlines())
    assert out["n_full_tours"] == "9"                        # s28153 stopped at op 11 of 30
    assert out["mean_full_wall_h"] == "2.416"                # 8697.7 s, pr2_pilot_final.md section c
    assert out["ratio_to_pr2_mean"] == "1.0"
    assert out["scored_projection_h"] == "[56.55, 58.85]"    # review question 7: 56.6-58.9 h
    assert out["total_with_d10_h"] == "[65.5, 67.8]"         # 65.5-67.8 h
    assert out["keep_120"] == "True" and out["cap_h"] == "120.0"


def _pr3(tmp_path, wall_s=8697.7, done=True, seeds=range(28163, 28173), exp="PR3", stopped=(), start_k_28165=3,
         start3_exit=True):
    repo = tmp_path / "repo"
    d = repo / "experiments/E9_scored_g4/pilot_r3"
    rd = d / "run/results/PR3"
    rd.mkdir(parents=True)
    (d / "logs").mkdir()
    if done:
        (d / "logs/PILOT_DONE").write_text("")
    (d / "logs/start1.log").write_text("start1 exit 3\n")                    # the V8 case: start 2 killed, start 3
    (d / "logs/start2.log").write_text("INTERRUPTED after 17170 s: BrokenProcessPool: x\nstart2 exit 3\n")
    (d / "logs/start3.log").write_text("start 3\n" + ("start3 exit 0\n" if start3_exit else ""))
    for s in seeds:
        stop = s in stopped
        k = 1 if s == 28163 else 2 if s == 28164 else start_k_28165 if s == 28165 else 3
        rec = {"experiment": exp, "trial_id": f"s{s}", "wall_s": wall_s, "ops": [{}] * 30, "start_k": k,
               "ops_completed": 11 if stop else 30, "safe_stop": {"op": 11} if stop else None}
        (rd / f"s{s}.json").write_text(json.dumps(rec))
    return repo


def test_pr3_is_refused_while_pilot_done_is_absent(tmp_path, capsys):
    repo = _pr3(tmp_path, done=False)
    assert CCP.main(["--pilot", "PR3", "--repo", str(repo)]) == 2
    assert "PILOT_DONE does not exist" in capsys.readouterr().err


def test_pr3_at_pr2_speed_keeps_120(tmp_path, capsys):
    assert CCP.main(["--pilot", "PR3", "--repo", str(_pr3(tmp_path, stopped=(28165,)))]) == 0
    out = dict(ln.split(": ", 1) for ln in capsys.readouterr().out.splitlines())
    assert out["n_full_tours"] == "9" and out["keep_120"] == "True" and out["cap_h"] == "120.0"


def test_pr3_slow_enough_gives_the_higher_cap(tmp_path, capsys):
    j = tmp_path / "proj.json"
    assert CCP.main(["--pilot", "PR3", "--repo", str(_pr3(tmp_path, wall_s=4.2 * 3600)), "--json", str(j)]) == 0
    res = json.loads(j.read_text())
    # scored high = 22 x 4.2 + 5.7 x 4.2 / 2.416 = 102.31 h; total 111.26 h >= 100; 8.95 + 1.5 x 102.31 = 162.4 -> 170
    assert res["scored_projection_h"][1] == pytest.approx(102.31, abs=0.01)
    assert res["keep_120"] is False and res["cap_h"] == 170.0


def test_threshold_is_on_the_high_total(tmp_path):
    # total high just under 100 h: keep; a little above: the higher cap (never below 120)
    for wall_h, keep in ((3.70, True), (3.80, False)):
        res = CCP.projection([wall_h * 3600] * 10)
        assert res["keep_120"] is keep, res
        assert res["cap_h"] == 120.0 if keep else res["cap_h"] >= 150.0


@pytest.mark.parametrize("case", ["extra", "missing", "wrong_experiment", "nan_wall", "all_stopped"])
def test_anything_but_the_pilots_own_records_is_refused(tmp_path, case, capsys):
    kw = {"extra": {"seeds": range(28163, 28174)}, "missing": {"seeds": range(28163, 28172)},
          "wrong_experiment": {"exp": "PR2"}, "nan_wall": {"wall_s": float("nan")},
          "all_stopped": {"stopped": range(28163, 28173)}}[case]
    assert CCP.main(["--pilot", "PR3", "--repo", str(_pr3(tmp_path, **kw))]) == 2
    assert "REFUSED" in capsys.readouterr().err


def test_json_output_under_a_pilot_folder_is_refused(tmp_path, capsys):
    repo = _pr3(tmp_path)
    out = repo / "experiments/E9_scored_g4/pilot_r3/proj.json"
    assert CCP.main(["--pilot", "PR3", "--repo", str(repo), "--json", str(out)]) == 2
    assert not out.exists()


def test_the_unrounded_total_is_printed_and_decides(tmp_path):
    # closure check of the review: a printed 100.0 could come with "keep 120" when the exact total was 99.996 h
    for wall_h in (3.80, 3.70):
        res = CCP.projection([wall_h * 3600] * 10)
        assert res["total_high_unrounded_h"] == pytest.approx(res["total_with_d10_h"][1], abs=0.005)
        assert res["keep_120"] is (res["total_high_unrounded_h"] < 100.0)
    # a wall whose exact total is just under 100 h but rounds to 100.0
    lo, hi = 3.0, 4.0
    for _ in range(60):
        m_h = (lo + hi) / 2
        t = CCP.projection([m_h * 3600] * 10)["total_high_unrounded_h"]
        lo, hi = (m_h, hi) if t < 99.996 else (lo, m_h)
    res = CCP.projection([lo * 3600] * 10)
    assert res["total_with_d10_h"][1] == 100.0 and res["total_high_unrounded_h"] < 100.0 and res["keep_120"] is True


# ---- ruling V8 (added 2026-12-23 after PR3's start 2 was killed and before any PR3 record was opened) -------------
def test_v8_pilot_done_from_start2_while_start3_runs_is_refused(tmp_path, capsys):
    repo = _pr3(tmp_path, start3_exit=False)
    assert CCP.main(["--pilot", "PR3", "--repo", str(repo)]) == 2
    err = capsys.readouterr().err
    assert "has not ended (ruling V8)" in err and "start3.log has no 'start3 exit N' line" in err


def test_v8_live_runner_is_refused(tmp_path, capsys, fake_proc):
    repo = _pr3(tmp_path)
    d = fake_proc / "88"
    d.mkdir()
    (d / "cmdline").write_bytes(b"bash\0experiments/E9_scored_g4/pilot_r3/run_pilot.sh\0")
    (d / "stat").write_text("88 (bash) S 1 88 88 0\n")
    assert CCP.main(["--pilot", "PR3", "--repo", str(repo)]) == 2
    assert "runner processes are alive" in capsys.readouterr().err


@pytest.mark.parametrize("k", [None, 1, 2])
def test_v8_s28165_must_be_the_rerun(tmp_path, capsys, k):
    assert CCP.main(["--pilot", "PR3", "--repo", str(_pr3(tmp_path, start_k_28165=k))]) == 2
    assert "s28165.json: start_k" in capsys.readouterr().err


def test_v8_lost_attempt_is_not_counted_and_said(tmp_path, capsys):
    j = tmp_path / "proj.json"
    assert CCP.main(["--pilot", "PR3", "--repo", str(_pr3(tmp_path)), "--json", str(j)]) == 0
    res = json.loads(j.read_text())
    assert res["n_full_tours"] == 10                    # ten records, ten walls: the lost attempt has none
    assert "first attempt lost when start 2 was killed" in res["lost_attempts"]["s28165"]
    assert "is not counted" in res["lost_attempts"]["s28165"]
    assert "lost_attempts" in capsys.readouterr().out
