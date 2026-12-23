"""Tests of replay_pr3.py: the preset built from (seed, plan, window), the dry run and the refusals, on SYNTHETIC
folders in tmp_path only. Nothing loads D41's replay.py or MuJoCo (execute() is never called: every --execute case
here stops in execute_checks), no record is opened, nothing is written outside tmp_path. Run (WSL, repo root):

  python -B -m pytest -p no:cacheprovider -o addopts="" -q experiments/D58_pr3_rca/tools/test_replay_pr3.py
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import importlib.util  # noqa: E402
import json  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("replay_pr3", HERE / "replay_pr3.py")
RP = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(RP)

COMMIT = "a" * 40
PLAN = "experiments/D28_g4_planner/results/compiled/pilot_r3/seq_528165.json"


@pytest.fixture
def w(tmp_path, monkeypatch):
    code = tmp_path / "code"
    (code / RP.PILOT_REL).mkdir(parents=True)
    (code / RP.PILOT_REL / "trials.json").write_text(json.dumps({"trials": [
        {"exp": "PR3", "tid": "s28165", "seed": 28165, "hold": "c1", "plan": PLAN},
        {"exp": "PR3", "tid": "s28166", "seed": 28166, "hold": "c1", "plan": PLAN.replace("528165", "528166")}]}))
    records = tmp_path / "main" / "experiments" / "E9_scored_g4" / "pilot_r3" / "run" / "results" / "PR3"
    records.mkdir(parents=True)
    ps = tmp_path / "ps.txt"
    ps.write_text("PID PPID COMMAND\n1 0 /sbin/init\n")
    (tmp_path / "main" / "docs").mkdir(parents=True)                  # the synthetic repository's decision log
    (tmp_path / "main" / "docs" / "DECISION_LOG.md").write_text("| P-219 | ended |\n| P-230 | concurrent |\n")
    # guard: the D41 loader must never run in these tests
    monkeypatch.setattr(RP, "execute", lambda a, info: pytest.fail("execute() reached"))
    (tmp_path / "proc").mkdir()                                        # a fabricated, empty /proc (ruling V8)
    return {"tmp": tmp_path, "code": code, "records": records, "ps": ps, "proc": tmp_path / "proc",
            "marker": tmp_path / "main" / "experiments" / "E9_scored_g4" / "pilot_r3" / "logs" / "PILOT_DONE"}


def args(w, *extra, seed="28165", plan=PLAN, window=("--window-phase", "TA_t8"), stop=("--stop-phase-end", "TURN_t8")):
    return ["--seed", seed, "--plan", plan, *window, *stop, "--code", str(w["code"]), "--pilot-commit", COMMIT,
            "--records", str(w["records"]), "--manifest", str(w["records"].parent / "MANIFEST.json"),
            "--out", str(w["tmp"] / "out"), *extra]


def run(w, argv, capsys):
    rc = RP.main(argv, ps_cmd=("cat", str(w["ps"])), proc=str(w["proc"]))
    o = capsys.readouterr()
    return rc, o.out, o.err


def test_build_preset_phase_and_time():
    assert RP.build_preset(28165, "TA_t8", None, "TURN_t8", None) == {
        "tid": "s28165", "window_phase": "TA_t8", "stop_phase_end": "TURN_t8"}
    assert RP.build_preset(28172, None, 12.5, None, 20.0) == {"tid": "s28172", "window_time": 12.5, "stop_time": 20.0}
    assert RP.build_preset(28163, "H1_7", None, "H2_7#2", None)["stop_phase_end"] == "H2_7#2"
    assert RP.default_tag({"tid": "s28165", "window_phase": "H2_7#2"}) == "P3_s28165_H2_7-2"
    assert RP.default_tag({"tid": "s28165", "window_time": 12.5}) == "P3_s28165_t12.5"


@pytest.mark.parametrize("call", [
    lambda: RP.build_preset(28151, "TA_t8", None, "TURN_t8", None),          # a PR2 seed
    lambda: RP.build_preset(28173, "TA_t8", None, "TURN_t8", None),
    lambda: RP.build_preset(28165, None, None, "TURN_t8", None),             # no window
    lambda: RP.build_preset(28165, "TA_t8", 1.0, "TURN_t8", None),           # two windows
    lambda: RP.build_preset(28165, "TA_t8", None, None, None),               # no stop
    lambda: RP.build_preset(28165, "TA t8", None, "TURN_t8", None),          # bad phase name
    lambda: RP.build_preset(28165, None, 5.0, None, 4.0),                    # stop before window
    lambda: RP.check_tag("Q2"),                                              # a D51 preset name
    lambda: RP.check_tag("R1"),                                              # a D41 preset name
    lambda: RP.check_tag("a/b"),
])
def test_pure_refusals(call):
    with pytest.raises(RP.Refused):
        call()


def test_dry_run_prints_preset_and_d41_paths(w, capsys):
    rc, out, err = run(w, args(w), capsys)
    assert rc == 0, err
    doc = json.loads(out[:out.rindex("}") + 1])
    assert doc["mode"] == "dry-run" and doc["tag"] == "P3_s28165_TA_t8"
    assert doc["preset"] == {"P3_s28165_TA_t8": {"tid": "s28165", "window_phase": "TA_t8", "stop_phase_end": "TURN_t8"}}
    assert doc["plan_matches_trials_json"] is True
    assert doc["marker"] == str(w["marker"]) and doc["marker_exists"] is False
    assert doc["d41_module_paths"]["PILOT_COMMIT"] == "aaaaaaa"
    assert doc["d41_module_paths"]["PILOT"] == str(w["code"] / RP.PILOT_REL)
    assert doc["d41_argv"] == ["--preset", "P3_s28165_TA_t8", "--out", str(w["tmp"] / "out"), "--min-free-gb", "3.0"]
    assert "DRY RUN" in out
    assert not (w["tmp"] / "out").exists()


def test_dry_run_time_window_and_tag(w, capsys):
    rc, out, _ = run(w, args(w, "--tag", "P3_custom", window=("--window-time", "10"), stop=("--stop-time", "12.5")),
                     capsys)
    assert rc == 0
    doc = json.loads(out[:out.rindex("}") + 1])
    assert doc["preset"] == {"P3_custom": {"tid": "s28165", "window_time": 10.0, "stop_time": 12.5}}


@pytest.mark.parametrize("extra,kw,msg", [
    ((), {"plan": PLAN.replace("528165", "528166")}, "differs from the trial's plan"),
    ((), {"seed": "28167"}, "has 0 entries"),
    ((), {"seed": "28151"}, "not a PR3 seed"),
    ((), {"plan": "/abs/plan.json"}, "repository-relative"),
    (("--tag", "Q4"), {}, "preset name"),
    (("--out", "/x/pilot_r3/out"), {}, "lies under"),
    (("--records", "/x/pilot_r2/run/results/PR2"), {}, "not under a pilot_r3"),
])
def test_dry_run_refusals(w, capsys, extra, kw, msg):
    rc, _, err = run(w, args(w, *extra, **kw), capsys)
    assert rc == 2 and msg in err, err


def test_bad_commit_refused(w, capsys):
    a = args(w)
    a[a.index("--pilot-commit") + 1] = "abc123"
    rc, _, err = run(w, a, capsys)
    assert rc == 2 and "40 lowercase hex" in err


def test_execute_refused_without_marker(w, capsys):
    rc, _, err = run(w, args(w, "--execute", "--blobs", str(w["ps"])), capsys)
    assert rc == 2 and "PR3 has not ended" in err


def test_execute_refused_while_pilot_runs(w, capsys):
    _done(w)
    w["ps"].write_text("PID PPID COMMAND\n9 1 python -B run.py --pilot PR3\n")
    rc, _, err = run(w, args(w, "--execute", "--blobs", str(w["ps"])), capsys)
    assert rc == 2 and "alive" in err


def test_execute_refused_on_commit_mismatch_and_missing_files(w, capsys):
    _done(w)
    rc, _, err = run(w, args(w, "--execute"), capsys)
    assert rc == 2 and "--blobs" in err
    (w["marker"].parent / "HEAD_at_launch.txt").write_text(f"launch_utc x\nhead {'b' * 40}\n")
    rc, _, err = run(w, args(w, "--execute", "--blobs", str(w["ps"])), capsys)
    assert rc == 2 and "differs from" in err
    (w["marker"].parent / "HEAD_at_launch.txt").write_text(f"launch_utc x\nhead {COMMIT}\n")
    rc, _, err = run(w, args(w, "--execute", "--blobs", str(w["ps"])), capsys)
    assert rc == 2 and "D41_rca_replay/replay.py not found" in err     # the synthetic checkout has no D41


def test_dry_run_imports_no_simulation_module():
    for m in ("mujoco", "numpy", "d41_replay"):
        assert m not in RP.__dict__
    src = (HERE / "replay_pr3.py").read_text()
    assert "import mujoco" not in src and "import numpy" not in src


# ---- review finding 14 and the run-ended route (finding 8); added 2026-12-22 after PR3 launched, before any PR3
# record was read
def _done(w):
    """PR3 ended: PILOT_DONE, the highest start log with its exit line (ruling V8), no runner in the fake /proc."""
    w["marker"].parent.mkdir(parents=True, exist_ok=True)
    w["marker"].write_text("DONE\n")
    (w["marker"].parent / "start1.log").write_text("start1 exit 3\n")
    (w["marker"].parent / "start2.log").write_text("start2 exit 0\n")


def test_execute_refused_without_head_file_or_on_any_differing_head(w, capsys):
    _done(w)
    rc, _, err = run(w, args(w, "--execute", "--blobs", str(w["ps"])), capsys)
    assert rc == 2 and "HEAD_at_launch.txt does not exist" in err
    (w["marker"].parent / "HEAD_at_launch.txt").write_text(f"head {COMMIT}\nkill_resume 1\nhead {'b' * 40}\n")
    rc, _, err = run(w, args(w, "--execute", "--blobs", str(w["ps"])), capsys)
    assert rc == 2 and "differs from" in err and "b" * 40 in err
    (w["marker"].parent / "HEAD_at_launch.txt").write_text("launch_utc x\n")
    rc, _, err = run(w, args(w, "--execute", "--blobs", str(w["ps"])), capsys)
    assert rc == 2 and "no `head` line" in err


@pytest.mark.parametrize("line,msg", [
    ("7 1 python -B experiments/D41_rca_replay/replay.py --preset R1", "MuJoCo job of this project"),
    ("7 1 bash seq_tour_wrapper.sh", "MuJoCo job of this project"),
    ("7 1 python -B tools/render_tour_gif.py", "MuJoCo job of this project"),
    ("7 1 /home/u/.venvs/pp/bin/python -m polypanda_integ.train", "another MuJoCo job"),
    ("7 1 python run_mujoco_bench.py", "another MuJoCo job"),
])
def test_execute_refused_while_another_mujoco_job_runs(w, capsys, line, msg):
    _done(w)
    (w["marker"].parent / "HEAD_at_launch.txt").write_text(f"head {COMMIT}\n")
    w["ps"].write_text(f"PID PPID COMMAND\n{line}\n")
    rc, _, err = run(w, args(w, "--execute", "--blobs", str(w["ps"])), capsys)
    assert rc == 2 and msg in err


def test_allow_concurrent_needs_a_row_and_covers_other_projects_only(w, capsys):
    _done(w)
    (w["marker"].parent / "HEAD_at_launch.txt").write_text(f"head {COMMIT}\n")
    w["ps"].write_text("PID PPID COMMAND\n7 1 python -m polypanda_integ.train\n")
    rc, _, err = run(w, args(w, "--execute", "--blobs", str(w["ps"]), "--allow-concurrent", "yes"), capsys)
    assert rc == 2 and "decision-log row" in err
    rc, _, err = run(w, args(w, "--execute", "--blobs", str(w["ps"]), "--allow-concurrent", "P-999"), capsys)
    assert rc == 2 and "no such row" in err                                       # second review, finding 2
    rc, _, err = run(w, args(w, "--execute", "--blobs", str(w["ps"]), "--allow-concurrent", "P-230"), capsys)
    assert rc == 2 and "D41_rca_replay/replay.py not found" in err               # past the process checks
    w["ps"].write_text("PID PPID COMMAND\n9 1 python -B run.py --pilot PR3\n")
    rc, _, err = run(w, args(w, "--execute", "--blobs", str(w["ps"]), "--allow-concurrent", "P-230"), capsys)
    assert rc == 2 and "of this project" in err


def test_execute_accepts_a_valid_run_ended_declaration(w, capsys):
    (w["marker"].parent).mkdir(parents=True)
    (w["marker"].parent / "HEAD_at_launch.txt").write_text(f"launch_utc 2026-12-22T17:16:02Z\nhead {COMMIT}\n")
    decl = w["tmp"] / "pr3_run_ended.json"
    rc, _, err = run(w, args(w, "--execute", "--blobs", str(w["ps"]), "--run-ended", str(decl)), capsys)
    assert rc == 2 and "--run-ended is not valid" in err
    sys.path.insert(0, str(HERE))
    import run_ended
    d = run_ended.declare(w["marker"].parent, "P-219", "2026-12-23T00:00:00Z")
    decl.write_text(json.dumps(d))
    rc, _, err = run(w, args(w, "--execute", "--blobs", str(w["ps"]), "--run-ended", str(decl)), capsys)
    assert rc == 2 and "declaration" in err and "D41_rca_replay/replay.py not found" in err
    (w["marker"].parent / "start3.log").write_text("a later manual resume\n")      # second review, finding 2
    rc, _, err = run(w, args(w, "--execute", "--blobs", str(w["ps"]), "--run-ended", str(decl)), capsys)
    assert rc == 2 and "the run moved after the declaration" in err


def test_execute_refused_when_ps_fails(w, capsys):
    _done(w)
    (w["marker"].parent / "HEAD_at_launch.txt").write_text(f"head {COMMIT}\n")
    rc = RP.main(args(w, "--execute", "--blobs", str(w["ps"])), ps_cmd=("false",), proc=str(w["proc"]))
    assert rc == 2 and "process list could not be read" in capsys.readouterr().err          # second review, finding 8


# ---- ruling V8 (added 2026-12-23 after PR3's start 2 was killed and before any PR3 record was opened): PILOT_DONE
# from start 2 stays while the manual resume (start 3) runs; --execute needs the ended test too.
def test_v8_execute_refused_while_start3_runs_or_a_runner_lives(w, capsys):
    _done(w)
    (w["marker"].parent / "HEAD_at_launch.txt").write_text(f"head {COMMIT}\n")
    (w["marker"].parent / "start2.log").write_text("INTERRUPTED after 17170 s: BrokenProcessPool: x\nstart2 exit 3\n")
    (w["marker"].parent / "start3.log").write_text("start 3 commit 49cac47f\n")
    rc, _, err = run(w, args(w, "--execute", "--blobs", str(w["ps"])), capsys)
    assert rc == 2 and "has not ended (ruling V8)" in err and "start3.log has no 'start3 exit N' line" in err
    (w["marker"].parent / "start3.log").write_text("start 3\nstart3 exit 0\n")
    d = w["proc"] / "77"
    d.mkdir()
    (d / "cmdline").write_bytes(b"python\0-c\0from multiprocessing.spawn import spawn_main\0")
    (d / "stat").write_text("77 (python) S 1 77 77 0\n")
    (d / "cwd").symlink_to(w["tmp"] / "main")                     # an orphan worker in the repository
    rc, _, err = run(w, args(w, "--execute", "--blobs", str(w["ps"])), capsys)
    assert rc == 2 and "runner processes are alive" in err and "'77'" in err
    (d / "cwd").unlink()
    (d / "cwd").symlink_to(w["tmp"])                              # not this repository: not a PR3 worker
    rc, _, err = run(w, args(w, "--execute", "--blobs", str(w["ps"])), capsys)
    assert rc == 2 and "D41_rca_replay/replay.py not found" in err                # past every ended check
    rc, _, err = run(w, args(w, "--execute", "--blobs", str(w["ps"]), "--run-ended", "x.json"), capsys)
    assert rc == 2 and "--run-ended is not valid" in err and "exists" in err      # V8 review H2: always checked
