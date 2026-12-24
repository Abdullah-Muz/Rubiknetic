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
import straight_cube_rule as Rule  # noqa: E402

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


@pytest.mark.parametrize("factor, left", [(1.0, 0.0), (2.0, -1.0), (0.0, 1.0), (0.5, 0.5), (1.5, -0.5)])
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


T = np.array([-1.2, 0.7, -0.3])
KEY = "s28156_t4"
REC = {"deg": float(np.linalg.norm(T)), "t": 10.0}
DOSE = {**Rule.DOSE, "control": 1.0, "zero": 1.0, "x6_px": 1.0}


def write(folder: Path, share=1.0, twist=None, crooked=None, moving=(), force=None, crash=(), identical=True, own=T, pen=0.6, push=None):
    """A made-up result folder in D51's format: the crooked cube makes ``share`` of the twist T."""
    X.set_target(KEY)
    same = {"trace_identical": identical, "signals_identical": identical}
    w0 = np.array([0.4, -0.85, 0.1])
    for v in ("control", *SC.TURNS[KEY][3]):
        if v in crash:
            continue
        d = folder / v
        d.mkdir(parents=True)
        rot = own if v == "control" else (twist or {}).get(v, (1 - share) * T + DOSE[v] * share * T + (0 if push is None else push))
        w = (crooked or {}).get(v, DOSE[v]) * w0
        (d / "summary.json").write_text(json.dumps({"role": v, "exception": None, "stop": "", "edit": None if v == "control" else {"max_cubie_robot_penetration_after_mm": pen},
                                                    "moves_after_fork": [{"move": {"core_rot_deg": float(np.linalg.norm(rot)), "nontarget_drift_deg": 0}}], "audited_sim_violations": [], "prefix_bit_identity": same,
                                                    "bit_identity": same, "modules": {"differs": []}, "children_exit": {}}))
        R0 = X.expm_rotvec(np.radians(w))
        before = X.expm_rotvec(np.radians([0.1 if v in moving else 0.0, 0, 0])) @ R0
        R1 = X.expm_rotvec(np.radians(rot)) @ R0
        np.savez(d / "rows.npz", phase_names=np.array([X.FORK_PHASE, X.STOP_PHASE_END]), phase=np.array([[0], [0], [0], [1]]), t=np.array([[9.0], [9.5], [10.0], [18.0]]), baseA_R=np.array([np.eye(3).ravel()] * 4),
                 core_R=np.array([before.ravel(), before.ravel(), R0.ravel(), R1.ravel()]))
        f = (force or {}).get(v, 39.8)
        np.savez(d / "grip.npz", t_padforces_N=np.array([[9.9, f / 2, f / 2], [10.0, f / 2, f / 2], [10.5, 0, 0]]), edit_t=8.0)
    return folder


def test_the_share_is_found(tmp_path):
    for share in (0.0, 0.3, 0.5, 0.7, 1.0):
        r = SC.read_turn(X, KEY, write(tmp_path / str(share), share), REC)
        assert r["counts"] and not r["left_out"], r
        assert abs(r["fit"]["share"] - share) < 1e-6 and abs(r["fit"]["push_share"] - (1 - share)) < 1e-6 and r["fit"]["ss"] < 1e-10


def test_what_does_not_count(tmp_path):
    def turn(name, **k):
        return SC.read_turn(X, KEY, write(tmp_path / name, **k), REC)
    assert "did not repeat" in turn("a", identical=False)["why"] and "did not repeat" in turn("b", own=T * 1.0001)["why"]
    assert "program error" in turn("c", twist={"zero": 1.1 * T})["why"] and SC.read_turn(X, KEY, tmp_path / "none", REC)["why"] == "not run"
    for name, k, copy, why in [("d", {"crash": ("half",)}, "half", "crashed"), ("e", {"moving": ("mirror",)}, "mirror", "still moving"), ("f", {"crooked": {"minus_half": 0.0}}, "minus_half", "did not stay"),
                               ("g", {"force": {"half": 5.0}}, "half", "lost its grip")]:
        r = turn(name, **k)
        assert r["counts"] and why in r["left_out"][copy] and abs(r["fit"]["share"] - 1) < 1e-6, (name, r)
    assert not turn("h", crash=("c5_sq",))["counts"] and not turn("i", crash=("half", "mirror"))["counts"] and not turn("j", pen=1.4)["counts"]
    r = turn("k", moving=("control", "mirror"))                       # the control moves as well: not the edit's doing
    assert not r["left_out"]


def made_up(shares, sigma=0.0, seed=1, push=0.0):
    rng, fits = np.random.default_rng(seed), []
    for s in shares:
        t = rng.normal(size=3)
        t *= 1.5 / np.linalg.norm(t)
        side = np.cross(t, rng.normal(size=3))
        side *= push * 1.5 / np.linalg.norm(side)
        fits.append(Rule.fit(t, {n: (1 - s) * t + side + x * s * t + sigma * rng.normal(size=3) for n, x in Rule.DOSE.items()}))
    return fits


def test_letters_are_ranges_of_the_share():
    for share, letter in [(0.0, "B"), (0.2, "B"), (0.35, "C"), (0.5, "C"), (0.65, "C"), (0.8, "A"), (1.0, "A")]:
        r = Rule.together(made_up([share] * 4, 0.01))
        assert r["reading"] == letter and abs(r["share"] - share) < 0.02, r
    assert sum(" or " in Rule.together(made_up([0.7] * 4, 0.05, seed=i))["reading"] for i in range(100)) >= 88      # on a border both letters are named
    assert Rule.together(made_up([1.0] * 4, 0.01, push=1.0))["reading"] == "C"           # the crooked part goes, but as much twist stays in another direction


def test_the_review_case_of_a_share_between_30_and_70_percent():
    """Review 0247a6b4, S1: the first version read shares of 30 and 40 % as "the turn itself"."""
    for share in (0.4, 0.5, 0.6):
        assert Rule.together(made_up([share] * 4, 0.05))["reading"] == "C"


def test_range_holds_the_truth_and_edited_copies_only():
    hit = sum(r["range_95"][0] <= 0.5 <= r["range_95"][1] for r in (Rule.together(made_up([0.5] * 4, 0.3, seed=i)) for i in range(400)))
    assert 0.92 * 400 <= hit <= 0.98 * 400
    t = np.array([1.5, 0, 0])
    f = Rule.fit(t, {n: np.array([0.4 + 0.5 * x, 0, 0]) for n, x in Rule.DOSE.items()})       # the recorded turn has 0.6 more than push and crooked part explain
    assert abs(f["share"] - 1 / 3) < 1e-9 and abs(f["left_over"] - 0.4) < 1e-9


def test_only_half_turns_give_the_reading():
    def rows(half, quarter, out=()):
        fits = dict(zip((*SC.HALF, SC.QUARTER), made_up([*half, quarter], 0.01)))
        return {k: {"counts": k not in out, "why": "x", "fit": f} for k, f in fits.items()}
    r = SC.reading(rows([0.1] * 4, 1.0))
    assert r["reading"] == "B" and r["quarter_turn_beside"]["reading"] == "A"
    assert SC.reading(rows([0.9] * 4, 0.0))["reading"] == "A" and SC.reading(rows([0.9] * 4, 0.0, out=SC.HALF[:1]))["turns"] == 3
    assert SC.reading(rows([0.9] * 4, 0.9, out=SC.HALF[:2]))["reading"].startswith("none: only 2")
    r = rows([0.9] * 4, 0.9, out=("s28160_t8",))
    r["s28160_t8"]["why"] = "not run"
    assert SC.reading(r)["waiting"] == ["s28160_t8"]


def test_outcome_of_a_job(tmp_path):
    ok, bad = {"trace_identical": True, "signals_identical": True}, {"trace_identical": False, "signals_identical": True}
    (tmp_path / "control").mkdir()
    assert SC.outcome(2, tmp_path) == 2
    for same, children, rc in [(ok, {"mirror": 1}, 0), (ok, {"mirror": -9}, 4), (bad, {}, 1)]:
        (tmp_path / "control" / "summary.json").write_text(json.dumps({"exception": None, "prefix_bit_identity": same, "bit_identity": same, "modules": {"differs": []}, "children_exit": children}))
        assert SC.outcome(1, tmp_path) == rc


# ---- the launcher, with a made-up /proc and a stand-in for Python ------------------------------------------------------------------------------------
@pytest.fixture
def bench(tmp_path):
    fake = tmp_path / "python"
    fake.write_text(f'#!/bin/bash\necho "$*" >> {tmp_path}/calls\ncase "$*" in *run*--turn\\ ${{FAIL:-none}}*) exit ${{STUB_RC:-1}};; esac\nexit 0\n')
    fake.chmod(0o755)
    (tmp_path / "proc").mkdir()
    (tmp_path / "log.md").write_text("| P-900 | **C5 and X4 may run** | APPROVED |\n| P-901 | **The straight-cube test may run** | made up |\n")

    def process(pid, cmd, cwd, maps=""):
        d = tmp_path / "proc" / str(pid)
        d.mkdir()
        (d / "cmdline").write_text(cmd.replace(" ", "\0"))
        (d / "maps").write_text(maps)
        (d / "status").write_text("PPid:\t1\n")
        (d / "cwd").symlink_to(cwd)

    def start(*args, mb=9000, **env):
        r = subprocess.run(["bash", str(HERE / "run_straight_cube_tests.sh"), *args], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60,
                           env={**os.environ, "SC_PY": str(fake), "SC_LOGS": str(tmp_path / "logs"), "SC_PROC": str(tmp_path / "proc"), "SC_DECISIONS": str(tmp_path / "log.md"), "SC_FREE": f"echo Mem: 1 1 1 1 1 {mb}", **env})
        calls = (tmp_path / "calls").read_text().splitlines() if (tmp_path / "calls").exists() else []
        (tmp_path / "calls").unlink(missing_ok=True)
        return SimpleNamespace(rc=r.returncode, out=r.stdout + r.stderr, runs=[c.split("--turn ")[1] for c in calls if " run " in c], calls=calls)
    return SimpleNamespace(process=process, start=start)


GO = ("--straight", "--approval", "P-901")
ORDER = ["s28156_t4", "s28160_t8", "s28154_t4", "s28154_t6", "s28156_t2"]


def test_launcher_needs_the_right_row(bench):
    assert bench.start().rc == 2 and bench.start("--with-c5").rc == 2
    for wrong in (["--straight"], ["--straight", "--approval"], ["--straight", "--approval", "P-900"], ["--straight", "--approval", "P-90"], ["--straight", "--approval", "yes"]):
        r = bench.start(*wrong)
        assert r.rc == 2 and r.calls == [], (wrong, r.out)


def test_launcher_order_and_resume(bench):
    r = bench.start(*GO, FAIL="s28154_t4")
    assert r.rc == 1 and r.runs == ORDER[:3], r.out
    r = bench.start(*GO, "--x4")
    assert r.rc == 0 and r.runs == [*ORDER[2:], "x4"] and r.calls[-1].endswith("analyse"), r.out


def test_a_killed_copy_gets_one_more_try_and_blocks_nothing(bench):
    r = bench.start(*GO, FAIL="s28160_t8", STUB_RC="4")
    assert r.rc == 0 and r.runs == ORDER and "ONE MORE TRY" in r.out, r.out
    r = bench.start(*GO, FAIL="s28160_t8", STUB_RC="4")
    assert r.rc == 0 and r.runs == ["s28160_t8"] and "ONE MORE TRY" not in r.out, r.out
    assert bench.start(*GO).runs == []


def test_launcher_refuses_our_runs_only(bench):
    bench.process(50, "/home/u/projects/other/.venv/bin/python scripts/train.py", "/tmp", "libmujoco.so")
    bench.process(49, "/home/u/.venvs/rubiknetic/bin/python -B -m pytest test_x.py", "/tmp")            # a unit test without MuJoCo does not block
    r = bench.start("--dry-run")
    assert r.rc == 0 and "other project, ignored" in r.out and "READY" in r.out and r.runs == [], r.out
    assert bench.start(*GO, mb=4000).rc == 2
    bench.process(51, "/home/u/.venvs/rubiknetic/bin/python run.py", "/tmp")
    r = bench.start(*GO)
    assert r.rc == 2 and "OURS 51" in r.out and r.runs == [], r.out


@pytest.mark.parametrize("cmd, maps", [("python -c x", "libmujoco.so"), ("bash tools/after_pilot_queue.sh", ""), ("python -B x_t18_variants.py run", "")])
def test_launcher_knows_every_kind_of_run(bench, tmp_path, cmd, maps):
    cwd = tmp_path / "Rubiknetic_wt"
    cwd.mkdir()
    bench.process(60, cmd, cwd, maps)
    r = bench.start(*GO)
    assert r.rc == 2 and "OURS 60" in r.out
