"""D47 steps 18 and 19 (DEVELOPMENT, UNSCORED): render lists, dry run and refusals of R1-R4. Nothing is rendered; MuJoCo is never imported."""
from __future__ import annotations

import ast
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
D47 = ROOT / "experiments" / "D47_g5_perception"
sys.path.insert(0, str(D47))
import step18_render_plan as P  # noqa: E402

ALL = ("T", "R1", "R2", "R3", "R4")


def test_counts_match_the_protocol():
    n = P.check({r: P.plan(r) for r in ALL})
    assert n == {"T": 4, "R1": 320, "R2": 480, "R3": 288, "R4": 640} and sum(n.values()) == 1732


def test_only_development_seeds():
    assert set(P.SEEDS) == set(range(34722, 34740))
    assert {x["seed"] for r in ALL for x in P.plan(r)} == set(P.SEEDS)
    for s in (34721, 34740, 54000, 55000, 55999, 29800):
        with pytest.raises(ValueError):
            P.rng_for(s, "R1")


def test_check_refuses_a_bad_list():
    for change in ({"seed": 55000}, {"frames": [("cam4", "e0.4")]}, {"frames": [("cam0", "e0.4")] * 9}, {"part": 7}):
        p = P.plan("R1")
        p[0] = {**p[0], **change}
        with pytest.raises(ValueError):
            P.check({"R1": p})


def test_draws_stay_in_the_protocol_ranges():
    ang = lambda R: np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1)))  # noqa: E731
    assert len(P.plan("R1")) == 80 and {f for x in P.plan("R1") + P.plan("R2") for _, f in x["frames"]} == {f"e{P.S1_EXPOSURE}"}
    for k in range(40):
        for a in range(P.CANDIDATES):
            t, R = P.arm_target(34722, "R1", k, a)
            assert np.abs(t).max() <= 0.12 and ang(R) <= 35.001
    for s in P.SEEDS[1:4]:
        assert (np.abs(P.rig_move(s)) <= [1.5, 1.5, 0.015]).all()
    pairs = {x["pair"]: x for x in P.plan("R4")}
    kind = lambda x: x["kind"].split("_")[0]  # noqa: E731
    count = {(c, k): sum(x["carry_deg"] == c and kind(x) == k for x in pairs.values()) for c in (0, 120, 180) for k in ("none", "allowed", "harmful")}
    assert count == {(0, "none"): 0, (0, "allowed"): 8, (0, "harmful"): 8, **{(c, k): 4 for c in (120, 180) for k in ("none", "allowed", "harmful")}}
    for x in P.plan("R4"):
        a, b = (P.grasp_pose(n, np.zeros(3), 0.17)[0] for n in P.CARRY.get(x["carry_deg"], (x["grasp"],) * 2))
        assert abs(ang(b @ a.T) - x["carry_deg"]) < 1e-6 and np.linalg.det(a) > 0.99
    for x in pairs.values():
        t, R = P.slip(x["seed"], x["k"], x["kind"])
        mm, deg = 1e3 * np.linalg.norm(t), ang(R)
        assert {"none": mm == 0 and deg < 1e-6, "allowed": mm <= 1.0001 and deg <= 2.0001, "harmful": 2 <= mm <= 4 or 4 <= deg <= 8}[kind(x)]
    assert len({(x["seed"], x["k"]) for x in pairs.values()}) == 40


def test_dry_run_lists_everything_without_mujoco():
    r = subprocess.run([sys.executable, "-B", "-c", "import sys; sys.argv = ['x', 'all', '--dry-run']; "
                        f"sys.path.insert(0, {str(D47)!r}); import render_step18 as R; R.main(); "
                        "assert not [m for m in sys.modules if m.startswith('mujoco')]"],
                       capture_output=True, text=True, cwd=ROOT, env={"PYTHONPATH": str(ROOT / "src"), "OMP_NUM_THREADS": "1"})
    assert r.returncode == 0, r.stderr
    lines = r.stdout.strip().splitlines()
    end = json.loads(lines[-1])
    assert len(lines) - 1 == 1 + 80 + 120 + 36 + 80
    assert sum(ln.count(":e0") + ln.count(":exposed") + ln.count(":meter") for ln in lines[:-1]) == end["total_at_most"] == 1732
    assert end["seeds"] == list(P.SEEDS) and not end["mujoco_imported"] and end["processes"] == 12


P207 = "| P-207 | **PR2 (round-2 pre-freeze pilot) result recorded: FAIL, 7 of 10.** run state COMPLETE. | **APPROVED (USER DECISION 2026-12-20)** |"
CLOSED = "| P-230 | **PR3 (round-3 pre-freeze pilot) result recorded: PASS, 10 of 10.** Text, run state COMPLETE. | **APPROVED (USER DECISION 2026-12-24)** |"


@pytest.mark.parametrize("row,want", [
    (P207, None), (CLOSED, "P-230"), (CLOSED.replace("PASS, 10 of 10", "FAIL, 9 of 10"), "P-230"),
    (CLOSED.replace("run state COMPLETE", "run state INCOMPLETE"), None),
    (CLOSED.replace("run state COMPLETE", "run state INCOMPLETE, abandoned by the user, pilot closed"), "P-230"),
    (CLOSED.replace("**APPROVED (USER DECISION 2026-12-24)**", "DRAFT"), None),
    (CLOSED.replace("| P-230 |", "| P-2xx |"), None),
    ("| P-218 | **PR3 runs alongside the user's other project** PR2 result recorded, run state COMPLETE | **APPROVED (USER)** |", None),
    ("| P-212 | **G4 round 3 (PR3) design fixed before compile** the PR3 result recorded later, pilot closed | **APPROVED (USER)** |", None), ("", None)])
def test_only_an_approved_closing_row_opens_the_guard(row, want):
    assert P.pr3_closing_row("# log\n\n| ID | Text | Status |\n|---|---|---|\n" + P207 + "\n" + row + "\n") == want


def test_the_row_must_be_committed_on_main(tmp_path):
    git = lambda *a: subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=x", "-c", "user.email=x@x", *a], check=True, capture_output=True)  # noqa: E731
    git("init", "-b", "main")
    (tmp_path / "docs").mkdir()
    log = tmp_path / "docs" / "DECISION_LOG.md"
    log.write_text(P207)
    git("add", "-A")
    git("commit", "-m", "a")
    log.write_text(P207 + "\n" + CLOSED)                                 # written, not committed
    assert P.pr3_closing_row(P.main_decision_log(tmp_path)) is None
    git("checkout", "-b", "other")
    git("commit", "-am", "b")                                            # committed on another branch
    assert P.pr3_closing_row(P.main_decision_log(tmp_path)) is None
    git("branch", "-f", "main", "other")
    assert P.pr3_closing_row(P.main_decision_log(tmp_path)) == "P-230"
    assert P.main_decision_log(tmp_path / "docs" / "nothing") == ""


def _proc(proc, pid, cmd, cwd="/tmp", ppid=1):
    d = proc / str(pid)
    d.mkdir(parents=True)
    (d / "cmdline").write_bytes("\0".join(cmd).encode() + b"\0")
    (d / "stat").write_text(f"{pid} (x) S {ppid} 0")
    if cwd:
        (d / "cwd").symlink_to(cwd)


def test_refusals(tmp_path):
    mem, proc = tmp_path / "meminfo", tmp_path / "proc"
    mem.write_text("MemAvailable: 9000000 kB\n")
    proc.mkdir()
    ask = lambda log=CLOSED: P.refusals(tmp_path, proc, mem, log)  # noqa: E731
    (tmp_path / "PILOT_DONE").write_text("")                             # an end marker opens nothing
    assert any("not closed" in w for w in ask(P207)) and any("not closed" in w for w in P.refusals(tmp_path, proc, mem))
    assert ask() == []
    _proc(proc, 11, ["/home/x/polypanda/.venv/bin/python", "train.py"], "/home/x/polypanda")
    _proc(proc, 12, ["bash", "-c", "while pgrep -f D47/evaluate.py; do sleep 9; done"], "/mnt/c/dev/Rubiknetic")     # a stale watcher
    assert ask() == []
    mem.write_text("MemAvailable: 5900000 kB\n")
    assert len(ask()) == 1 and "GB available" in ask()[0]


@pytest.mark.parametrize("cmd,cwd", [
    (["/home/x/.venvs/rubiknetic/bin/python", "-u", "experiments/E9_scored_g4/run.py"], "/tmp"),     # a runner, MuJoCo loaded or not
    (["python3", "run.py"], "/mnt/c/dev/Rubiknetic"),
    (["bash", "run_pilot.sh"], "/mnt/c/dev/Rubiknetic/experiments"),                                 # between two processes
    (["bash", "-c", "cd /mnt/c/dev/Rubiknetic; sleep 60; exec python run.py"], "/"),
    (["nohup", "/home/x/.venvs/rubiknetic/bin/python", "x.py"], "/")])
def test_any_live_runner_refuses(tmp_path, cmd, cwd):
    _proc(tmp_path, 13, cmd, cwd)
    assert len(P.live_runners(tmp_path)) == 1


def test_own_parents_are_no_other_runner(tmp_path):
    _proc(tmp_path, 20, ["bash", "/mnt/c/dev/Rubiknetic/step18_run.sh"])
    _proc(tmp_path, 21, ["/home/x/.venvs/rubiknetic/bin/python", "render_step18.py"], ppid=20)
    assert P.live_runners(tmp_path, me=21) == [] and len(P.live_runners(tmp_path, me=99)) == 2


def test_no_end_marker_and_no_pilot_folder_is_read():
    src = (D47 / "step18_render_plan.py").read_text(encoding="utf-8")
    assert "PILOT_DONE" not in src and "E9_scored_g4" not in src


def test_render_stops_before_mujoco_when_refused(monkeypatch):
    import render_step18 as R
    monkeypatch.setattr(P, "refusals", lambda: ["PR3 is not closed"])
    monkeypatch.setitem(sys.modules, "mujoco", None)                     # an import would be an ImportError, not a SystemExit
    with pytest.raises(SystemExit, match="REFUSED"):
        R.render("T", 0, None)                                          # R1 asks for the passed trial first (step 20)


def test_design_calibration_is_refused(tmp_path):
    import render_step18 as R
    with pytest.raises(SystemExit):
        R.load_s1_calibration(str(D47 / "calibration.json"))
    f = tmp_path / "c.json"
    f.write_text(json.dumps({"made_by": "step18_rig_fit", "status": "NOT_CALIBRATED", "cams": None}))
    for x in (None, str(f)):
        with pytest.raises(SystemExit):
            R.load_s1_calibration(x)


def test_labels_and_inputs_are_separate():
    """Static: nothing that is only known to the simulator enters the inputs record of render_step18.py."""
    src = (D47 / "render_step18.py").read_text(encoding="utf-8")
    call = next(n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Call) and ast.unparse(n.func) == "inputs.append")
    names = {n.id for n in ast.walk(call) if isinstance(n, ast.Name)}
    assert not names & {"R_true", "t_true", "off", "s", "ta", "move", "cams", "attempt", "labels"}
    text = ast.unparse(call)
    assert "kind" not in text and "seed" not in text and "truth" not in text
    assert "mj_step" not in {n.attr for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Attribute)}
