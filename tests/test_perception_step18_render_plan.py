"""D47 step 18 (DEVELOPMENT, UNSCORED): render lists, dry run and refusals of R1-R4. Nothing is rendered; MuJoCo is never imported."""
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

ALL = ("R1", "R2", "R3", "R4")


def test_counts_match_the_protocol():
    n = P.check({r: P.plan(r) for r in ALL})
    assert n == {"R1": 160, "R2": 480, "R3": 288, "R4": 640} and sum(n.values()) == 1568


def test_only_development_seeds():
    assert set(P.SEEDS) == set(range(34722, 34740))
    assert {x["seed"] for r in ALL for x in P.plan(r)} == set(P.SEEDS)
    for s in (34721, 34740, 54000, 55000, 55999, 29800):
        with pytest.raises(ValueError):
            P.rng_for(s, "R1")


def test_check_refuses_a_bad_list():
    for change in ({"seed": 55000}, {"frames": [("cam4", "e1.0")]}, {"frames": [("cam0", "e1.0")] * 9}, {"part": 7}):
        p = P.plan("R1")
        p[0] = {**p[0], **change}
        with pytest.raises(ValueError):
            P.check({"R1": p})


def test_draws_stay_in_the_protocol_ranges():
    ang = lambda R: np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1)))  # noqa: E731
    for k in range(20):
        for a in range(P.CANDIDATES):
            t, R = P.arm_target(34722, "R1", k, a)
            assert np.abs(t).max() <= 0.06 and ang(R) <= 25.001
    for s in P.SEEDS[1:4]:
        assert (np.abs(P.rig_move(s)) <= [1.5, 1.5, 0.015]).all()
    pairs = {x["pair"]: x for x in P.plan("R4")}
    kinds = [x["kind"] for x in pairs.values()]
    assert kinds.count("allowed") == 20 and kinds.count("harmful_move") == 10 and kinds.count("harmful_turn") == 10
    for kind in ("allowed", "harmful"):
        assert sum(x["gripper_moves"] for x in pairs.values() if x["kind"].startswith(kind)) == 10
    for x in pairs.values():
        t, R = P.slip(x["seed"], x["k"], x["kind"])
        mm, deg = 1e3 * np.linalg.norm(t), ang(R)
        assert (mm <= 1.0001 and deg <= 2.0001) if x["kind"] == "allowed" else (2 <= mm <= 4 or 4 <= deg <= 8)
    assert len({(x["seed"], x["k"]) for x in pairs.values()}) == 40


def test_dry_run_lists_everything_without_mujoco():
    r = subprocess.run([sys.executable, "-B", "-c", "import sys; sys.argv = ['x', 'all', '--dry-run']; "
                        f"sys.path.insert(0, {str(D47)!r}); import render_step18 as R; R.main(); "
                        "assert not [m for m in sys.modules if m.startswith('mujoco')]"],
                       capture_output=True, text=True, cwd=ROOT, env={"PYTHONPATH": str(ROOT / "src"), "OMP_NUM_THREADS": "1"})
    assert r.returncode == 0, r.stderr
    lines = r.stdout.strip().splitlines()
    end = json.loads(lines[-1])
    assert len(lines) - 1 == 20 + 60 + 36 + 80
    assert sum(ln.count(":e") + ln.count(":meter") for ln in lines[:-1]) == end["total_at_most"] == 1568
    assert end["seeds"] == list(P.SEEDS) and not end["mujoco_imported"] and end["processes"] == 10


def _proc(tmp, pid, cmd, maps):
    d = tmp / str(pid)
    d.mkdir(parents=True)
    (d / "cmdline").write_bytes(cmd.replace(" ", "\0").encode())
    if maps is not None:
        (d / "maps").write_text(maps)


def test_refusals(tmp_path):
    done, mem = tmp_path / "PILOT_DONE", tmp_path / "meminfo"
    mem.write_text("MemAvailable: 9000000 kB\n")
    proc = tmp_path / "proc"
    proc.mkdir()
    assert any("PR3" in w for w in P.refusals(done, proc, mem))
    done.write_text("")
    assert P.refusals(done, proc, mem) == []
    _proc(proc, 11, "/home/x/polypanda/python train.py", "libmujoco.so")          # the user's other project
    _proc(proc, 12, "/home/x/rubiknetic/bin/python tests.py", "libc.so")          # ours, without MuJoCo
    assert P.refusals(done, proc, mem) == []
    _proc(proc, 13, "/home/x/rubiknetic/bin/python run.py", "libmujoco.so.3")
    assert any("another MuJoCo job" in w for w in P.refusals(done, proc, mem))
    mem.write_text("MemAvailable: 3000000 kB\n")
    assert any("GB available" in w for w in P.refusals(done, proc, mem))


def test_render_stops_before_mujoco_when_refused(monkeypatch):
    import render_step18 as R
    monkeypatch.setattr(P, "refusals", lambda: ["PR3 is not finished"])
    with pytest.raises(SystemExit, match="REFUSED"):
        R.render("R1", 0, None)
    assert sys.modules.get("mujoco") is None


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
