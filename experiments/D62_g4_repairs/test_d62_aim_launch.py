"""D62, aiming (P-243): the launcher, with a stand-in for the replay and the reader. No simulation, MuJoCo is blocked."""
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
ROW = "| P-243 | **G4: aiming instead of pressing, step 1 only** Page `DESIGN_AIM_V2.md` | **APPROVED (USER DECISION 2026-12-24)** |"
STUB = """
import json, sys, time, pathlib
out = pathlib.Path(sys.argv[1]); what = sys.argv[2]; args = sys.argv[3:]
s = json.loads((out / 'script.json').read_text())
key = args[0] + (':' + args[args.index('--job') + 1] if '--job' in args else '')
with (out / 'calls.txt').open('a') as f: f.write(key + '\\n')
code, text = s.get(key, [0, '{"word": "REPORT"}' if key == 'step1' else 'complete: yes\\nhard stop: no'])
if args[0] == 'run':
    (out / args[args.index('--job') + 1]).mkdir(exist_ok=True)
    time.sleep(s.get('sleep', 0))
print(text); sys.exit(code)
"""


@pytest.fixture
def x(tmp_path, monkeypatch):
    (tmp_path / "stub.py").write_text(STUB)
    a = L.Launch(tmp_path, tmp_path, sys.executable, json.loads(json.dumps(PLAN)))
    a.python = lambda script, *args: [sys.executable, "-B", str(tmp_path / "stub.py"), str(tmp_path), script, *args]
    monkeypatch.setattr(L.L, "others", lambda: [])
    monkeypatch.setattr(L.L, "available_mb", lambda: 9000)
    a.script = lambda d: (tmp_path / "script.json").write_text(json.dumps(d))
    a.calls = lambda: (tmp_path / "calls.txt").read_text().split() if (tmp_path / "calls.txt").is_file() else []
    a.script({})
    return a


@pytest.mark.parametrize("text, good", [(ROW, True), (ROW + "\n" + ROW, False), (ROW.replace("DESIGN_AIM_V2", "DESIGN_AIM_V1"), False), (ROW.replace("**APPROVED (USER DECISION 2026-12-24)**", "PROPOSED"), False), (ROW.replace("P-243", "P-234"), False), ("", False)])
def test_only_p243_opens_the_door(tmp_path, text, good):
    (tmp_path / "log.md").write_text(text + "\n")
    assert (L.approved("P-243", tmp_path / "log.md") is None) == good and L.approved("P-234", tmp_path / "log.md") and L.approved(None, tmp_path / "log.md")


@pytest.mark.parametrize("args", [["--step", "trial"], ["--step", "trial", "--approval", "P-243"], ["--step", "trial", "--approval", "P-243", "--reviewed", "0" * 16], ["--step", "step2", "--approval", "P-243", "--reviewed", "SUM"],
                                  ["--step", "step1", "--approval", "P-243", "--reviewed", "SUM"], ["--step", "trial", "--approval", "P-234", "--reviewed", "SUM"]])
def test_every_other_start_is_refused(tmp_path, args, capsys):
    (tmp_path / "log.md").write_text(ROW + "\n")
    args = [L.checksum() if a == "SUM" else a for a in args]
    assert L.main([*args, "--out", str(tmp_path / "out"), "--decisions", str(tmp_path / "log.md")]) == 2
    assert "REFUSED" in capsys.readouterr().out and not (tmp_path / "out").exists()


def test_a_changed_program_changes_the_checksum(tmp_path):
    (tmp_path / "h" / "x").mkdir(parents=True)
    (tmp_path / "D61_g6_long_plans").mkdir()
    for f in L.FILES:
        (tmp_path / "h" / f).write_bytes((HERE / f).read_bytes())
    assert L.checksum(tmp_path / "h") == L.checksum()
    (tmp_path / "h/aim_hand.py").write_bytes((HERE / "aim_hand.py").read_bytes() + b"#\n")
    assert L.checksum(tmp_path / "h") != L.checksum()


def test_trial_then_step_1_then_the_end(x, tmp_path, capsys):
    assert x.before("trial") is None and "trial is not complete" in x.before("step1") and "step 2" in x.before("step2")
    assert x.go("trial") == 0 and x.calls() == ["run:trial", "check:trial"] and x.before("step1") is None
    assert x.go("step1") == 0 and x.calls()[2:] == ["run:step1_s28164", "check:step1_s28164", "run:step1_s28163", "check:step1_s28163", "step1"]
    assert json.loads((tmp_path / "REPORT_step1.json").read_bytes())["machine_hours"] >= 0 and "work stops here" in x.before("step1") and "Step 2 needs the user's own word" in capsys.readouterr().out
    n = len(x.calls())
    assert x.go("trial") == 0 and len(x.calls()) == n


@pytest.mark.parametrize("job, step", [("trial", "trial"), ("step1_s28164", "step1")])
def test_a_hard_stop_ends_everything(x, tmp_path, job, step):
    x.script({f"check:{job}": [3, "complete: yes\nhard stop: YES: a foreign contact"]})
    if step == "step1":
        (tmp_path / "trial.ok").write_text("x")
    assert x.go(step) == 6 and x.before("trial") == x.before("step1") == "a hard stop has ended the work" and "step1" not in x.calls() and not (tmp_path / "REPORT_step1.json").exists()


@pytest.mark.parametrize("script, end", [({"run:trial": [4, ""]}, 4), ({"run:trial": [5, ""]}, 5), ({"run:trial": [7, ""]}, 7), ({"check:trial": [7, "complete: NO: phase R3_2"]}, 7), ({"check:trial": [1, ""]}, 7)])
def test_other_ends(x, tmp_path, script, end):
    x.script(script)
    assert x.go("trial") == end and not (tmp_path / "trial.ok").exists()


def test_real_files_through_the_real_reader_to_the_report(x, tmp_path, monkeypatch, capsys):
    """Everything from the saved branches on is the real thing; only the simulation is played back from the records."""
    import test_d62_aim as T
    if not (T.ROOT / "experiments/E9_scored_g4/pilot_r3/run/results/PR3/s28163.json").is_file():
        pytest.skip("the records are not here")
    out = tmp_path / "real"
    a = L.Launch(T.ROOT, out, sys.executable, json.loads(json.dumps(PLAN)))
    a.simulate = lambda job: T.rehearse(out, job)
    assert a.go("trial") == 0 and a.go("step1") == 0
    text, r = capsys.readouterr().out, json.loads((out / "REPORT_step1.json").read_bytes())
    assert text.count("complete: yes") == 3 and text.count("hard stop: no") == 3 and r["word"] == "REPORT" and len(r["branches"]) == 4 and r["row"] == "P-243" and "0.98765" not in json.dumps(r) + text


def test_a_report_that_fails_is_no_report(x, tmp_path):
    (tmp_path / "trial.ok").write_text("x")
    x.script({"step1": [7, ""]})
    assert x.go("step1") == 7 and not (tmp_path / "REPORT_step1.json").exists()


def test_the_cap_counts_from_the_trial_and_counts_failures(x, tmp_path):
    assert x.hours.used() == pytest.approx(0)
    assert sum(j["sim_s"] for j in PLAN["jobs"].values()) * 22 / 3600 < 5.0 == PLAN["cap_hours"]
    x.hours.add(job="trial", begin=0.0, log="trial.log", at="")
    x.hours.add(job="trial", end=1.0, seconds=3600 * 3.1, code=5, at="")
    assert x.hours.used() == pytest.approx(3.1) and x.ready("step1_s28164") is None
    x.hours.add(job="trial", begin=0.0, log="trial.log", at="")
    x.hours.add(job="trial", end=1.0, seconds=3600 * 0.2, code=5, at="")
    assert "above 5 hours" in x.ready("step1_s28164") and x.ready("trial") is None


def test_a_job_is_stopped_when_the_hours_are_used_up(x, tmp_path):
    x.script({"sleep": 30})
    x.hours.add(job="trial", begin=0.0, log="trial.log", at="")
    x.hours.add(job="trial", end=1.0, seconds=3600 * 5.0 - 2, code=5, at="")
    x.plan["jobs"]["trial"]["sim_s"] = 0
    t = time.time()
    assert x.go("trial") == 2 and time.time() - t < 15 and not (tmp_path / "trial.ok").exists()


def test_three_interruptions_pause(x, tmp_path):
    for i in range(3):
        (tmp_path / f"trial__interrupted_{i}.log").write_text("x")
    assert "interrupted 3 times" in x.ready("trial")


def test_stopped_from_outside_and_started_again(x, tmp_path):
    x.script({"sleep": 30})
    (tmp_path / "go.py").write_text(f"""
import sys, json
sys.path.insert(0, {str(HERE)!r})
import aim_launch as L
from pathlib import Path
L.L.others, L.L.available_mb = (lambda: []), (lambda: 9000)
out = Path({str(tmp_path)!r})
x = L.Launch(out, out, sys.executable, json.loads((Path({str(HERE)!r}) / 'aim_plan.json').read_bytes()))
x.python = lambda script, *args: [sys.executable, '-B', str(out / 'stub.py'), str(out), script, *args]
sys.exit(x.go('trial'))
""")
    p = subprocess.Popen([sys.executable, "-B", str(tmp_path / "go.py")], stdout=subprocess.PIPE, text=True)
    for _ in range(200):
        if (tmp_path / "trial").is_dir():
            break
        time.sleep(0.05)
    p.send_signal(signal.SIGTERM)
    out, _ = p.communicate(timeout=20)
    assert p.returncode == 3 and "STOPPED FROM OUTSIDE" in out and not (tmp_path / "trial.ok").exists()
    time.sleep(0.3)
    left = []
    for d in Path("/proc").glob("[0-9]*"):
        try:
            left += [d.name] if str(tmp_path / "stub.py").encode() in (d / "cmdline").read_bytes() else []
        except OSError:
            pass
    assert left == []
    x.script({})
    assert x.go("trial") == 0 and list(tmp_path.glob("trial__interrupted_*Z")) and list(tmp_path.glob("trial__interrupted_*Z.log")) and os.path.exists(tmp_path / "trial.ok")
