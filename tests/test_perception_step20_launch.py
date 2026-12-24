"""D47 step 20 (DEVELOPMENT, UNSCORED): R1's launcher, its gate, and the render script to its very end with stand-ins for MuJoCo. Nothing is rendered."""
from __future__ import annotations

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
import step20_gate as G  # noqa: E402
import step20_pictures as PI  # noqa: E402
import step20_score_r1 as SC  # noqa: E402

CLOSED = "| P-228 | **PR3 (round-3 pre-freeze pilot) result recorded: PASS.** run state COMPLETE | **APPROVED (USER STANDING APPROVAL, P-214)** |\n"
ROW = "| P-240 | **R1 may run** `experiments/D47_g5_perception/run_r1.sh`, beside the other project | **APPROVED (USER DECISION 2026-12-25)** |\n"


@pytest.mark.parametrize("row,ok", [(ROW, True), (ROW.replace("USER DECISION 2026-12-25", "USER STANDING APPROVAL, P-214"), False), (ROW.replace("run_r1.sh", "run_other.sh"), False),
                                    (ROW.replace("**APPROVED (USER DECISION 2026-12-25)**", "DRAFT"), False), (ROW.replace("P-240", "P-241"), False), (ROW.replace("2026-12-25", "[date]"), False), ("", False)])
def test_only_the_users_own_yes_for_this_launcher_counts(row, ok):
    assert G.approval_row(CLOSED + row, "P-240") is ok
    assert not G.approval_row(CLOSED + row, "")


@pytest.fixture
def state(monkeypatch, tmp_path):
    """An empty experiment folder in which a file counts as committed as soon as it is written with ``put``."""
    files: set = set()
    (tmp_path / "out").mkdir()
    monkeypatch.setattr(G, "HERE", tmp_path)
    monkeypatch.setattr(G, "OUT", tmp_path / "out")
    monkeypatch.setattr(G, "committed", lambda n: n in files)

    def put(*names, status=None, commit=True):
        for n in names:
            (tmp_path / n).write_text(json.dumps({"status": status}))
            if commit:
                files.add(n)
    return put


def test_steps_follow_each_other_and_need_committed_files(state):
    a, ab, led = "out/step18_s1_R1_p0_nominal.json", "out/step18_s1_R1_p0+1_nominal.json", "out/step18_s1_ledger.jsonl"
    can = lambda: {s for s in G.STEPS if not G.order(s, True)}  # noqa: E731
    assert can() == {"trial"}
    state(*G.rendered("step18_T_p0"), "out/step20_trial_ok.json")
    assert can() == {"walk"}
    state("out/step20_walk_ok.json")
    assert can() == {"set-a"} and any("look at" in x for x in G.order("set-a", False))
    state(*G.rendered("step18_R1_p0"))
    assert can() == {"fit-a"}
    state(a, led, status="NOT_CALIBRATED", commit=False)                 # a verdict that is not committed opens nothing
    assert can() == set()
    state(a, led, status="NOT_CALIBRATED")
    assert can() == {"set-b"}
    state(*G.rendered("step18_R1_p1"))
    assert can() == {"fit-ab"}
    state(ab, status="CALIBRATED")
    assert can() == {"score"}
    state("results_step20_r1_score_nominal.json")
    assert can() == set()


def test_after_an_accepted_set_a_only_the_score_is_open(state):
    state(*G.rendered("step18_T_p0"), "out/step20_trial_ok.json", "out/step20_walk_ok.json", *G.rendered("step18_R1_p0"))
    state("out/step18_s1_R1_p0_nominal.json", "out/step18_s1_ledger.jsonl", status="CALIBRATED")
    assert {s for s in G.STEPS if not G.order(s, True)} == {"score"}


def test_exit_codes_and_reasons_of_the_gate(state, monkeypatch):
    monkeypatch.setattr(G.CS, "code_state", lambda: {"clean": True, "differs": []})
    monkeypatch.setattr(G, "robot_files", lambda root: {"a": "1"})
    monkeypatch.setattr(G, "robot_root", lambda: None)
    monkeypatch.setattr(P, "live_runners", lambda: [])
    monkeypatch.setattr(P, "available_gb", lambda: 8.0)
    go = lambda log=CLOSED + ROW: G.gate("trial", "P-240", False, log)  # noqa: E731
    assert go()[0] == 4                                                   # no checksums of the robot model yet
    (G.HERE / G.ROBOT_LIST.name).write_text(json.dumps({"files": {"a": "1"}}))
    monkeypatch.setattr(G, "ROBOT_LIST", G.HERE / G.ROBOT_LIST.name)
    old = G.committed
    monkeypatch.setattr(G, "committed", lambda n: n in (G.ROBOT_LIST.name, "run_r1.sh") or old(n))
    assert go() == (0, [])
    assert go(ROW)[0] == 4 and go(CLOSED)[0] == 4                         # PR3 open; no yes
    monkeypatch.setattr(G, "robot_files", lambda root: {"a": "2"})
    assert go()[0] == 4 and "not the recorded one" in go()[1][0]
    monkeypatch.setattr(G, "robot_files", lambda root: {"a": "1"})
    for gb, want in ((5.5, 3), (6.1, 0)):                                # a render needs the 6 GB of the protocol ...
        monkeypatch.setattr(P, "available_gb", lambda gb=gb: gb)
        assert go()[0] == want
    monkeypatch.setattr(P, "live_runners", lambda: ["7: python run.py"])
    assert go()[0] == 3 and "active" in go()[1][0]


def test_the_other_project_is_counted_but_never_a_reason(tmp_path):
    for i, c in enumerate(("/home/x/polypanda_v43/.venv/bin/python\0train.py", "bash\0x.sh")):
        (tmp_path / str(i + 1)).mkdir()
        (tmp_path / str(i + 1) / "cmdline").write_bytes(c.encode())
    assert G.other_project(tmp_path) == 1 and P.live_runners(tmp_path) == []


def test_launcher_text():
    s = (D47 / "run_r1.sh").read_text(encoding="utf-8")
    assert "\r" not in s and not [x for x in ("kill", "setsid", "nohup", "disown", "rm ") if x in s] and "timeout --foreground" in s
    assert not [x for x in s.splitlines() if x.rstrip().endswith("&")]
    assert "flock -n 9" in s and all(f"  {x})" in s for x in G.STEPS)
    assert subprocess.run(["bash", "-n", str(D47 / "run_r1.sh")]).returncode == 0


@pytest.mark.parametrize("key", ["ctrl-c", None])
def test_ctrl_c_ends_a_running_step(tmp_path, key):
    """The real launcher in a terminal of its own; only its paths and its Python are replaced by a harmless sleeping program."""
    import os
    import pty
    import time
    (tmp_path / "D/out").mkdir(parents=True)
    fake = tmp_path / "py"
    fake.write_text(f"#!/bin/bash\ncase \"$*\" in *step20_gate*) exit 0;; esac\necho RUNNING\nexec {sys.executable} -c 'import time; time.sleep({30 if key else 0.2})'\n")
    fake.chmod(0o755)
    s = (D47 / "run_r1.sh").read_text(encoding="utf-8")
    for a, b in (("ROOT=/mnt/c/dev/Rubiknetic_wt_g5_perception_kickoff", f"ROOT={tmp_path}"), ("D=experiments/D47_g5_perception", "D=D"),
                 ("PY=/home/fwdev/.venvs/rubiknetic/bin/python", f"PY={fake}"), ("/tmp/rubiknetic_g5_r1.lock", str(tmp_path / "lock"))):
        assert s.count(a) == 1
        s = s.replace(a, b)
    (tmp_path / "r.sh").write_text(s)
    pid, fd = pty.fork()
    if pid == 0:
        os.execvp("bash", ["bash", str(tmp_path / "r.sh"), "fit-a"])
    text, t0 = b"", time.time()
    while b"RUNNING" not in text and time.time() - t0 < 20:
        text += os.read(fd, 1000)
    if key:
        time.sleep(0.5)
        os.write(fd, b"\x03")
    try:
        while True:
            text += os.read(fd, 1000)
    except OSError:
        pass                                                             # the terminal closes when nobody uses it any more: no process is left
    code = os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])
    log = (tmp_path / "D/out/step20_run_log.txt").read_text()
    assert time.time() - t0 < 15
    assert (code != 0 and b"STOPPED" in text and "END fit-a exit 0" not in log and "END fit-a exit" in log) if key else (code == 0 and "END fit-a exit 0" in log), (code, text)


def test_the_score_is_saved_whole_or_not_at_all(tmp_path):
    f = tmp_path / "r.json"
    SC.save({"a": np.float64(1.5), "b": [True, None]}, f)
    assert json.loads(f.read_text()) == {"a": 1.5, "b": [True, None]}
    for bad in ({"a": float("nan")}, {"a": np.arange(3)}):
        with pytest.raises((ValueError, TypeError)):
            SC.save(bad, tmp_path / "x.json")
        assert not (tmp_path / "x.json").exists()


def test_render_script_trial_check_and_walk_through_to_the_end(tmp_path, monkeypatch):
    """Everything after the render, saving included, on what ``_render`` itself wrote."""
    import step19_arm as A
    import step20_rehearsal as RH
    import step20_trial_check as TC
    import step20_walk as WK
    try:
        A.Arm()
    except StopIteration:
        pytest.skip("robot model file not present (third_party_cad is not in git)")
    out = RH.render_trial(tmp_path / "x", False, monkeypatch.setitem, monkeypatch.setattr)
    lab = WK.strict(out / "step18_T_p0_labels.json")
    assert len(lab["cameras"]) == 4 and lab["states"][0]["seed"] == P.TRIAL_SEED
    z = np.load(out / "step18_T_p0_robot_labels.npz")                    # no pickled objects: loads with the default settings
    assert z["pos"].shape == (1, 3, 3) and z["name"].shape == (3,)
    log = [json.loads(x) for x in (out / "step18_T_p0_render_log.txt").read_text().splitlines()]
    assert log[-1] == {"finished": 4} and sum("picture" in x for x in log) == 4
    r = TC.check(out)
    assert r["ok"], r
    monkeypatch.setattr(PI, "N_POSES", 13)
    monkeypatch.setattr(PI.load, "__defaults__", (PI.OUT, 13))
    # the walk ends with the fit program, whose guard cannot be taken back: a child process
    code = (f"import sys; sys.path[:0] = [{str(ROOT / 'src')!r}, {str(D47)!r}]\nimport step20_pictures as PI\nPI.N_POSES = 13\nPI.load.__defaults__ = (PI.OUT, 13)\n"
            f"import json, step20_walk as W\nfrom pathlib import Path\nprint('RESULT' + json.dumps(W.walk(Path({str(out)!r}))))\n")
    p = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, cwd=ROOT)
    assert p.returncode == 0, p.stderr[-1500:]
    r = json.loads(p.stdout.split("RESULT")[1])
    assert r["ok"] and len(r["tests"]) == 8, r


def test_a_stop_in_the_middle_is_logged_and_saves_nothing(tmp_path, monkeypatch):
    import step19_arm as A
    import step20_rehearsal as RH
    try:
        A.Arm()
    except StopIteration:
        pytest.skip("robot model file not present (third_party_cad is not in git)")
    real = RH.P.RenderLog.picture

    def stop(self, im):
        real(self, im)
        if self.n == 2:
            raise SystemExit("made-up stop")
    monkeypatch.setattr(RH.P.RenderLog, "picture", stop)
    with pytest.raises(SystemExit, match="made-up stop"):
        RH.render_trial(tmp_path / "x", False, monkeypatch.setitem, monkeypatch.setattr)
    out = tmp_path / "x" / "out"
    assert [p.name for p in out.iterdir()] == ["step18_T_p0_render_log.txt"]
    monkeypatch.setattr(RH.P.RenderLog, "picture", real)
    RH.RS.render("T", 0, None)                                            # the same command again: same pictures, now complete
    log = [json.loads(x) for x in (out / "step18_T_p0_render_log.txt").read_text().splitlines()]
    assert [x["start"] for x in log if "start" in x] == [1, 2] and any("made-up stop" in x.get("stopped", "") for x in log) and log[-1] == {"finished": 4}
    assert sum("picture" in x for x in log) == 4
