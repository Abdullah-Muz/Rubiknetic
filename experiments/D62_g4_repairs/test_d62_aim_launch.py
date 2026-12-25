"""D62, aiming, step 2 (P-246): the launcher, with a stand-in for the replay and the reader. No simulation, MuJoCo is blocked."""
import sys

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import json  # noqa: E402
import os  # noqa: E402
import signal  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
import aim_launch as L  # noqa: E402

PLAN = json.loads((HERE / "aim_plan.json").read_bytes())
JOBS = PLAN["steps"]["step2"]
ROW = "| P-246 | **G4: aiming, step 2** Page `DESIGN_AIM_V2.md` | **APPROVED (USER DECISION 2026-12-25)** |"
STUB = """
import json, os, sys, time, pathlib
out = pathlib.Path(sys.argv[1]); what = sys.argv[2]; args = sys.argv[3:]
s = json.loads((out / 'script.json').read_text())
key = args[0] + (':' + args[args.index('--job') + 1] if '--job' in args else '')
with (out / 'calls.txt').open('a') as f: f.write(key + '\\n')
code, text = s.get(key, [0, '{"word": "NOT DECIDED"}' if key == 'step2' else 'complete: yes\\nhard stop: no'])
if args[0] == 'run':
    (out / args[args.index('--job') + 1]).mkdir(exist_ok=True)
    if s.get('branch'):                                   # a replay with a branch of its own, as aim_replay.py makes it
        sys.path.insert(0, s['here'])
        import aim_replay as A
        me = os.getpid()
        pid = os.fork()
        if pid == 0:
            A.die_with(me)
            (out / 'branch.pid').write_text(str(os.getpid()))
            time.sleep(60)
        os.waitpid(pid, 0)
    time.sleep(s.get('sleep', 0))
print(text); sys.exit(code)
"""


@pytest.fixture
def out(tmp_path, monkeypatch):
    """As step 1 has left it, with made-up files."""
    (tmp_path / "stub.py").write_text(STUB)
    (tmp_path / "script.json").write_text("{}")
    for j in PLAN["steps"]["trial"] + PLAN["steps"]["step1"]:
        (tmp_path / f"{j}.ok").write_text("x")
        (tmp_path / j).mkdir()
        for t in PLAN["jobs"][j]["tags"]:
            for e in (".json", ".npz"):
                (tmp_path / j / f"SEALED_{t}__aimed{e}").write_text("x")
    (tmp_path / "REPORT_step1.json").write_text('{"word": "REPORT"}')
    (tmp_path / "HOURS.jsonl").write_text('{"job": "trial", "begin": 0.0, "log": "trial.log"}\n{"job": "trial", "end": 1.0, "seconds": 11628, "code": 0}\n')
    monkeypatch.setattr(L.L, "others", lambda: [])
    monkeypatch.setattr(L.L, "available_mb", lambda: 9000)
    return tmp_path


@pytest.fixture
def x(out, monkeypatch):
    monkeypatch.setattr(L, "left_behind", lambda: [])
    return launcher(out)


def launcher(out):
    a = L.Launch(out, out, sys.executable, json.loads(json.dumps(PLAN)))
    a.python = lambda script, *args: [sys.executable, "-B", str(out / "stub.py"), str(out), script, *args]
    return a


def script(out, d):
    (out / "script.json").write_text(json.dumps({"here": str(HERE), **d}))


def calls(out):
    return (out / "calls.txt").read_text().split() if (out / "calls.txt").is_file() else []


@pytest.mark.parametrize("text, good", [(ROW, True), (ROW + "\n" + ROW, False), (ROW.replace("DESIGN_AIM_V2", "DESIGN_AIM_V1"), False), (ROW.replace("**APPROVED (USER DECISION 2026-12-25)**", "PROPOSED"), False), (ROW.replace("P-246", "P-243"), False),
                                        (ROW.replace("step 2", "step 1"), False), ("", False)])
def test_only_p246_opens_the_door(tmp_path, text, good):
    (tmp_path / "log.md").write_text(text + "\n")
    assert (L.approved("P-246", tmp_path / "log.md") is None) == good and L.approved("P-243", tmp_path / "log.md") and L.approved(None, tmp_path / "log.md")


@pytest.mark.parametrize("args", [["--step", "step2"], ["--step", "step2", "--approval", "P-246"], ["--step", "step2", "--approval", "P-246", "--reviewed", "437f9f6e74e5d6f3"], ["--step", "step2", "--approval", "P-243", "--reviewed", "SUM"],
                                  ["--step", "trial", "--approval", "P-246", "--reviewed", "SUM"], ["--step", "step1", "--approval", "P-246", "--reviewed", "SUM"], ["--step", "step1", "--approval", "P-243", "--reviewed", "SUM"], ["--step", "step3", "--approval", "P-246", "--reviewed", "SUM"]])
def test_every_other_start_is_refused(out, args, capsys):
    (out / "log.md").write_text(ROW + "\n")
    args = [L.checksum() if a == "SUM" else a for a in args]
    assert L.main([*args, "--out", str(out), "--decisions", str(out / "log.md")]) == 2
    assert "REFUSED" in capsys.readouterr().out and not (out / "HOURS_step2.jsonl").exists() and calls(out) == []


def test_step_1_must_be_complete_and_reported(x, out):
    assert x.before("step2") is None
    for f in ("step1_s28163.ok", "trial.ok", "REPORT_step1.json"):
        keep = (out / f).read_text()
        (out / f).unlink()
        assert "not complete and reported" in x.before("step2")
        (out / f).write_text(keep)
    (out / "REPORT_step1.json").write_text('{"word": "THE HAND DOES NOT CARRY THE CUBE: end"}')
    assert "was not REPORT" in x.before("step2")
    (out / "REPORT_step1.json").write_text('{"word": "REPORT"}')
    (out / "step1_s28164/SEALED_t6__aimed.npz").write_text("")
    assert "sealed file" in x.before("step2")


def test_a_changed_program_changes_the_checksum(tmp_path):
    (tmp_path / "h" / "results").mkdir(parents=True)
    (tmp_path / "D61_g6_long_plans").mkdir()
    for f in L.FILES:
        (tmp_path / "h" / f).write_bytes((HERE / f).read_bytes())
    assert L.checksum(tmp_path / "h") == L.checksum() != "437f9f6e74e5d6f3"
    for f in ("aim_hand.py", "aim_table_step2.json", "aim_plan.json"):
        keep = (HERE / f).read_bytes()
        (tmp_path / "h" / f).write_bytes(keep + b"\n")
        assert L.checksum(tmp_path / "h") != L.checksum(), f
        (tmp_path / "h" / f).write_bytes(keep)


def test_the_order_and_the_end(x, out, capsys):
    assert JOBS == ["step2_s28167", "step2_s28166", "step2_s28171", "step2_s28169"]
    assert x.go("step2") == 0 and calls(out) == [c for j in JOBS for c in (f"run:{j}", f"check:{j}")] + ["step2"]
    r = json.loads((out / "REPORT_step2.json").read_bytes())
    text = capsys.readouterr().out
    assert r["machine_hours_of_step_2"] < 0.1 and "NOT DECIDED" not in text and "done and reported" in x.before("step2")
    assert (out / "HOURS.jsonl").read_text().count("\n") == 2                                                 # step 1's hours are not touched


def test_a_hard_stop_ends_everything_and_nothing_is_read(x, out):
    script(out, {"check:step2_s28166": [3, "complete: yes\nhard stop: YES: a foreign contact"]})
    assert x.go("step2") == 6 and calls(out)[-1] == "check:step2_s28166" and x.before("step2") == "a hard stop has ended the work" and not (out / "REPORT_step2.json").exists()


@pytest.mark.parametrize("s, end", [({"run:step2_s28167": [4, ""]}, 4), ({"run:step2_s28167": [5, ""]}, 5), ({"run:step2_s28167": [7, ""]}, 7), ({"check:step2_s28167": [7, "complete: NO: phase R3_2"]}, 7), ({"check:step2_s28167": [1, ""]}, 7)])
def test_other_ends(x, out, s, end):
    script(out, s)
    assert x.go("step2") == end and not (out / "step2_s28167.ok").exists() and "step2" not in calls(out)


def test_a_report_that_fails_is_no_report_and_can_be_made_again(x, out):
    script(out, {"step2": [7, ""]})
    assert x.go("step2") == 7 and not (out / "REPORT_step2.json").exists()
    script(out, {})
    n = len(calls(out))
    assert x.go("step2") == 0 and calls(out)[n:] == ["step2"]                                                  # no job is flown again


def test_the_cap_is_step_2s_own_and_counts_failures(x, out):
    assert x.hours.used() == pytest.approx(0) and x.cap == 10.0 and PLAN["cap_hours"] == {"step1": 5.0, "step2": 10.0}
    assert sum(PLAN["jobs"][j]["sim_s"] for j in JOBS) * 22 / 3600 < 10.0
    x.hours.add(job="step2_s28167", begin=0.0, log="step2_s28167.log", at="")
    x.hours.add(job="step2_s28167", end=1.0, seconds=3600 * 5.4, code=5, at="")
    assert x.hours.used() == pytest.approx(5.4) and x.ready("step2_s28169") is None
    x.hours.add(job="step2_s28167", begin=0.0, log="step2_s28167.log", at="")
    x.hours.add(job="step2_s28167", end=1.0, seconds=3600 * 0.2, code=5, at="")
    assert "above 10 hours" in x.ready("step2_s28169") and x.ready("step2_s28167") is None


def test_a_job_is_ended_cleanly_when_the_hours_are_used_up(x, out, capsys):
    script(out, {"branch": True})
    x.hours.add(job="step2_s28167", begin=0.0, log="step2_s28167.log", at="")
    x.hours.add(job="step2_s28167", end=1.0, seconds=3600 * 10.0 - 6, code=5, at="")
    x.plan["jobs"]["step2_s28167"]["sim_s"] = 0
    t = time.time()
    assert x.go("step2") == 2 and time.time() - t < 25 and not (out / "step2_s28167.ok").exists() and "hours are used up" in capsys.readouterr().out
    assert gone(int((out / "branch.pid").read_text())) and L.left_behind.__name__ == "<lambda>" and x.hours.used() >= 10.0 and x.hours.open_job() is None and "step2" not in calls(out)


def test_three_interruptions_pause(x, out):
    for i in range(3):
        (out / f"step2_s28167__interrupted_{i}.log").write_text("x")
    assert "interrupted 3 times" in x.ready("step2_s28167")


def gone(pid, wait=5.0):
    t = time.time()
    while time.time() - t < wait:
        try:
            if (Path("/proc") / str(pid) / "stat").read_text().rsplit(")", 1)[1].split()[0] == "Z":
                return True
        except OSError:
            return True
        time.sleep(0.05)
    return False


def start(out):
    (out / "go.py").write_text(f"""
import sys, json
sys.path.insert(0, {str(HERE)!r})
import aim_launch as L
from pathlib import Path
L.L.others, L.L.available_mb, L.left_behind, L.PULSE = (lambda: []), (lambda: 9000), (lambda: []), 0.5
out = Path({str(out)!r})
x = L.Launch(out, out, sys.executable, json.loads((Path({str(HERE)!r}) / 'aim_plan.json').read_bytes()))
x.python = lambda script, *args: [sys.executable, '-B', str(out / 'stub.py'), str(out), script, *args]
sys.exit(x.go('step2'))
""")
    p = subprocess.Popen([sys.executable, "-B", str(out / "go.py")], stdout=subprocess.PIPE, text=True)
    for _ in range(200):
        if (out / "branch.pid").is_file() and (out / "branch.pid").read_text():
            break
        time.sleep(0.05)
    return p, int((out / "branch.pid").read_text())


@pytest.mark.parametrize("sig", [signal.SIGTERM, signal.SIGINT, signal.SIGHUP])
def test_asked_to_stop(x, out, sig):
    script(out, {"branch": True})
    p, branch = start(out)
    p.send_signal(sig)
    text, _ = p.communicate(timeout=25)
    assert p.returncode == 3 and "STOPPED FROM OUTSIDE" in text and gone(branch) and x.hours.open_job() is None and x.hours.used() > 0


def test_a_killed_launcher_leaves_nothing_running_and_its_time_is_counted(x, out, capsys):
    """What happened on 2026-12-24: the launcher was killed without a chance to say goodbye. Real processes, a real SIGKILL."""
    script(out, {"branch": True})
    p, branch = start(out)
    time.sleep(2.2)
    p.kill()
    p.communicate(timeout=10)
    assert gone(branch), "the branch goes on without its launcher"
    assert not any(str(out / "stub.py").encode() in c for c in commands()), "the replay goes on without its launcher"
    e = x.hours.open_job()
    assert e["job"] == "step2_s28167" and 2.0 <= x.hours.used() * 3600 - L.PULSE < 6
    before = x.hours.used()
    script(out, {})
    assert x.go("step2") == 0 and "was cut off" in capsys.readouterr().out                                      # the same command goes on
    assert calls(out).count("run:step2_s28167") == 2 and calls(out).count("run:step2_s28166") == 1 and list(out.glob("step2_s28167__interrupted_*Z.log"))
    lines = [json.loads(q) for q in x.hours.file.read_text().splitlines()]
    assert lines[1]["note"].startswith("cut off") and before <= x.hours.used() < before + 0.01 and sum("begin" in q for q in lines) == sum("seconds" in q for q in lines) == 5


def commands():
    out = []
    for d in Path("/proc").glob("[0-9]*"):
        try:
            out.append((d / "cmdline").read_bytes())
        except OSError:
            pass
    return out


def test_finished_jobs_are_not_flown_again(x, out):
    script(out, {"run:step2_s28171": [4, ""]})
    assert x.go("step2") == 4
    script(out, {})
    n = len(calls(out))
    assert x.go("step2") == 0 and calls(out)[n:] == ["run:step2_s28171", "check:step2_s28171", "run:step2_s28169", "check:step2_s28169", "step2"]


def test_a_replay_that_was_left_behind_is_not_overlooked(out):
    """A real process with the replay's name. The start is refused, and its time goes on counting."""
    (out / "aim_replay.py").write_text("import time; time.sleep(60)")
    p = subprocess.Popen([sys.executable, "-B", str(out / "aim_replay.py"), "run", "--job", "step2_s28167"])
    try:
        x = launcher(out)
        x.hours.add(job="step2_s28167", begin=time.time() - 1000, log="step2_s28167.log", at="")
        time.sleep(0.3)
        assert str(p.pid) in L.left_behind()
        why = x.ready("step2_s28167")
        assert "left behind" in why and str(p.pid) in why and x.hours.used() * 3600 == pytest.approx(1000 + L.PULSE, abs=5)
    finally:
        p.kill()
        p.wait()
    assert str(p.pid) not in L.left_behind()


def test_real_files_through_the_real_reader_to_the_report(x, out, monkeypatch, capsys):
    """Everything from the saved branches on is the real thing; only the simulation is played back, with made-up twists."""
    import test_d62_aim as T
    if not (T.ROOT / "experiments/E9_scored_g4/pilot_r3/run/results/PR3/s28163.json").is_file():
        pytest.skip("the records are not here")
    o = out / "real"
    for j in PLAN["steps"]["trial"] + PLAN["steps"]["step1"]:
        assert T.rehearse(o, j, answer=lambda w, dc: 0.8 * w) == 0
        (o / f"{j}.ok").write_text("x")
    (o / "REPORT_step1.json").write_text('{"word": "REPORT"}')
    a = L.Launch(T.ROOT, o, sys.executable, json.loads(json.dumps(PLAN)))
    a.simulate = lambda job: T.rehearse(o, job, answer=lambda w, dc: 0.8 * w)
    assert a.before("step2") is None
    capsys.readouterr()
    assert a.go("step2") == 0
    text, r = capsys.readouterr().out, json.loads((o / "REPORT_step2.json").read_bytes())
    assert text.count("complete: yes") == 4 and text.count("hard stop: no") == 4 and r["word"] == "NOT DECIDED" and r["G"] == pytest.approx(0.36) and len(r["branches"]) == 13 and "NOT DECIDED" not in text and "0.36" not in text


def test_environment_is_linux_with_the_kernels_help():
    assert os.name == "posix" and sys.platform == "linux"
