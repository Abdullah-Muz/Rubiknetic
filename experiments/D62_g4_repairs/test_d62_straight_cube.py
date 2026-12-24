"""D62: the prepared straight-cube test, checked with stand-ins only. No MuJoCo, nothing replayed."""
import os
import sys

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import json  # noqa: E402
import subprocess  # noqa: E402
from pathlib import Path  # noqa: E402
from types import SimpleNamespace  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ["D62_DIAGNOSTIC_IMPORT_OK"] = "1"
import straight_cube_tests as SC  # noqa: E402
from straight_cube_rule import reading  # noqa: E402

os.environ.pop("D62_DIAGNOSTIC_IMPORT_OK")
if not SC.X_FILE.is_file():
    pytest.skip("the worktree with D51's program is not here", allow_module_level=True)
X = SC.load_x()


def test_refuses_import_and_other_versions(tmp_path):
    r = subprocess.run([sys.executable, "-B", "-c", "import straight_cube_tests"], cwd=HERE, capture_output=True, text=True)
    assert r.returncode and "DIAGNOSTIC ONLY" in r.stderr
    (tmp_path / "x.py").write_text(SC.X_FILE.read_text() + "\n# changed\n")
    with pytest.raises(SystemExit):
        SC.load_x(tmp_path / "x.py")


@pytest.mark.parametrize("factor, left", [(1.0, 0.0), (2.0, -1.0), (0.0, 1.0)])
def test_edits_do_what_they_say(factor, left):
    rng = np.random.default_rng(5)
    for _ in range(50):
        RA = X.expm_rotvec(rng.normal(size=3))
        w = np.radians(rng.uniform(0.2, 1.7)) * (lambda v: v / np.linalg.norm(v))(rng.normal(size=3))
        q = X.mat_to_quat(RA @ X.expm_rotvec(w))
        spin = rng.normal(size=3)
        q2, spin2, info = SC.turned(X, factor)(q, spin, RA)
        after, _ = X.lattice_residual(RA.T @ X.quat_to_mat(q2))
        assert np.allclose(after, left * w, atol=1e-9) and np.allclose(info["residual_before_deg"], np.degrees(w), atol=1e-7)
        assert np.allclose(X.quat_to_mat(q2) @ spin2, X.quat_to_mat(q) @ spin, atol=1e-9)          # the cube's spin in the room stays


def write(folder: Path, copies: dict, record=1.4, own=None, identical=True, force=39.8, forces=None, crooked=None):
    """A made-up result folder in D51's format; ``copies`` maps each copy to its twist."""
    X.set_target("t4")
    own = record if own is None else own
    names = [X.FORK_PHASE, X.STOP_PHASE_END]
    for v, rot in {"control": own, **copies}.items():
        d = folder / v
        d.mkdir(parents=True)
        same = {"trace_identical": identical, "signals_identical": identical}
        start = {"control": 1.0, "c5_sq": 0.0, "mirror": -1.0, "zero": 1.0, "x6_px": 1.0}[v] if crooked is None or v not in crooked else crooked[v]
        (d / "summary.json").write_text(json.dumps({"role": v, "exception": None, "stop": "", "edit": None if v == "control" else {"residual_after_edit_deg": [0, 0, 0], "max_cubie_robot_penetration_after_mm": 0.6},
                                                    "moves_after_fork": [{"move": {"core_rot_deg": rot, "nontarget_drift_deg": 0}}], "audited_sim_violations": [], "prefix_bit_identity": same, "bit_identity": same,
                                                    "modules": {"differs": []}}))
        R0 = X.expm_rotvec(np.radians([start, 0, 0]))
        R1 = X.expm_rotvec(np.radians([0, rot, 0])) @ R0
        np.savez(d / "rows.npz", phase_names=np.array(names), phase=np.array([[0], [1]]), baseA_R=np.array([np.eye(3).ravel()] * 2), core_R=np.array([R0.ravel(), R1.ravel()]))
        f = (forces or {}).get(v, force)
        np.savez(d / "grip.npz", t_padforces_N=np.array([[9.9, f / 2, f / 2], [10.0, f / 2, f / 2], [10.5, 0, 0]]), edit_t=8.0)
    return folder


GOOD = {"c5_sq": 0.3, "mirror": 1.3, "zero": 1.4, "x6_px": 1.41}
REC = {"deg": 1.4, "t": 10.0}


def turn(tmp_path, name="a", **k):
    copies = {**GOOD, **k.pop("copies", {})}
    return SC.read_turn(X, "t4", write(tmp_path / name, copies, **k), REC)


def test_a_good_turn_counts_and_every_fault_does_not(tmp_path):
    r = turn(tmp_path)
    assert r["counts"], r.get("why")
    assert r["twist_deg"]["c5_sq"] == 0.3 and abs(r["pad_force_before_the_turn_N"]["control"] - 39.8) < 1e-9
    for name, k, why in [("b", {"own": 1.4001}, "did not repeat"), ("c", {"identical": False}, "did not repeat"), ("d", {"copies": {"zero": 1.5}}, "angle zero"), ("e", {"copies": {"x6_px": 1.8}}, "jumps"),
                         ("f", {"forces": {"c5_sq": 36.0}}, "grip force"), ("g", {"crooked": {"c5_sq": 0.4}}, "turned the straight cube"), ("h", {"crooked": {"mirror": 0.2}}, "did not stay crooked")]:
        r = turn(tmp_path, name, **k)
        assert not r["counts"] and why in r["why"], (name, r)
    p = write(tmp_path / "i", GOOD)
    (p / "mirror" / "summary.json").unlink()
    assert "mirror is missing" in SC.read_turn(X, "t4", p, REC)["why"]
    assert SC.read_turn(X, "t4", tmp_path / "none", REC)["why"] == "not run"


def test_reading_over_the_turns():
    def rows(sq, mi, small=(0.3, 0.3), out=(), reserve=None):
        r = {k: {"counts": k not in out, "why": "x", "twist_deg": {"c5_sq": sq, "mirror": mi, "control": 1.4}} for k in SC.LARGE}
        r["small"] = {"counts": small is not None, "why": "y", "twist_deg": {"control": small[0], "c5_sq": small[1]} if small else {}}
        r["reserve"] = {"counts": reserve is not None, "why": "not run", "twist_deg": {"c5_sq": reserve, "mirror": mi}}
        return SC.together(r, reading)
    assert rows(0.4, 1.3) == "A" and rows(1.2, 1.3) == "B" and rows(0.9, 0.95) == "B" and rows(0.6, 0.7) == "C" and rows(0.9, 1.4) == "C"
    assert rows(0.4, 1.3, small=(0.3, 0.9)).startswith("C: large turns fall") and "without the counter-check" in rows(0.4, 1.3, small=None)
    assert rows(0.4, 1.3, out=("t2",)).endswith("run the reserve turn") and rows(0.4, 1.3, out=("t2",), reserve=0.5) == "A"
    assert rows(0.4, 1.3, out=("t2", "t4"), reserve=0.5).startswith("undecided")


# ---- the launcher, with a made-up /proc and a stand-in for Python ------------------------------------------------------------------------------------
@pytest.fixture
def bench(tmp_path):
    fake = tmp_path / "python"
    fake.write_text(f'#!/bin/bash\necho "$*" >> {tmp_path}/calls\ncase "$*" in *run*--turn\\ ${{FAIL:-none}}*) exit 1;; esac\nexit 0\n')
    fake.chmod(0o755)
    (tmp_path / "proc").mkdir()

    def process(pid, cmd, cwd, maps=""):
        d = tmp_path / "proc" / str(pid)
        d.mkdir()
        (d / "cmdline").write_text(cmd.replace(" ", "\0"))
        (d / "maps").write_text(maps)
        (d / "status").write_text("PPid:\t1\n")
        (d / "cwd").symlink_to(cwd)

    def start(*args, mb=9000, **env):
        r = subprocess.run(["bash", str(HERE / "run_straight_cube_tests.sh"), *args], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60,
                           env={**os.environ, "SC_PY": str(fake), "SC_LOGS": str(tmp_path / "logs"), "SC_PROC": str(tmp_path / "proc"), "SC_FREE": f"echo Mem: 1 1 1 1 1 {mb}", **env})
        calls = (tmp_path / "calls").read_text().splitlines() if (tmp_path / "calls").exists() else []
        (tmp_path / "calls").unlink(missing_ok=True)
        return SimpleNamespace(rc=r.returncode, out=r.stdout + r.stderr, runs=[c.split("--turn ")[1] for c in calls if " run " in c], calls=calls)
    return SimpleNamespace(process=process, start=start)


def test_launcher_order_and_resume(bench):
    assert bench.start().rc == 2 and bench.start("--with-c5").rc == 2 and bench.start("--straight", "--nonsense").runs == []
    r = bench.start("--straight", FAIL="small")
    assert r.rc == 1 and r.runs == ["t2", "t4", "small"], r.out
    r = bench.start("--straight", "--x4")
    assert r.rc == 0 and r.runs == ["small", "t8", "x4"] and r.calls[-1].endswith("analyse"), r.out


def test_launcher_refuses_our_runs_only(bench):
    bench.process(50, "/home/u/projects/other/.venv/bin/python scripts/train.py", "/tmp", "libmujoco.so")
    bench.process(49, "/home/u/.venvs/rubiknetic/bin/python -B -m pytest test_x.py", "/tmp")            # a unit test without MuJoCo does not block
    r = bench.start("--dry-run")
    assert r.rc == 0 and "other project, ignored" in r.out and "READY" in r.out and r.runs == [], r.out
    assert bench.start("--straight", mb=4000).rc == 2
    bench.process(51, "/home/u/.venvs/rubiknetic/bin/python run.py", "/tmp")
    r = bench.start("--straight")
    assert r.rc == 2 and "OURS 51" in r.out and r.runs == [], r.out


@pytest.mark.parametrize("cmd, maps", [("python -c x", "libmujoco.so"), ("bash tools/after_pilot_queue.sh", ""), ("python -B x_t18_variants.py run", "")])
def test_launcher_knows_every_kind_of_run(bench, tmp_path, cmd, maps):
    cwd = tmp_path / "Rubiknetic_wt"
    cwd.mkdir()
    bench.process(60, cmd, cwd, maps)
    assert bench.start("--straight").rc == 2
