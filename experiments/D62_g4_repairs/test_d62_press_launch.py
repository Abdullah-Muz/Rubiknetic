"""D62, pressing (P): the launcher, with stand-ins for the two programs that it starts. No simulation, MuJoCo is blocked."""
import sys

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import json  # noqa: E402
import os  # noqa: E402
import signal  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402
from types import SimpleNamespace as NS  # noqa: E402

import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
import press_hooks as H  # noqa: E402
import press_launch as L  # noqa: E402
import press_rule as P  # noqa: E402

PLAN = {"jobs": {k: {"sim_s": 10, "kind": k} for k in ("trial", "settings", "whole", "twist")}, "steps": {"trial": ["trial"], "settings": ["settings"], "whole-1": ["whole"], "twist-1": ["twist"]},
        "read_after": {"settings": "settings", "twist-1": "all"}}
ROW = "| P-999 | **Pressing.** Page `DESIGN_V4.md` | **APPROVED (USER DECISION 2026-12-25)** |"
STUB = """
import json, sys, time, pathlib
out = pathlib.Path(sys.argv[1]); what = sys.argv[2]; args = sys.argv[3:]
s = json.loads((out / 'script.json').read_text())
key = 'run' if what == 'press_replay.py' else args[0]
job = args[args.index('--job' if '--job' in args else '--step') + 1]
with (out / 'calls.txt').open('a') as f: f.write(f"{key}:{job}\\n")
code, text = s.get(f"{key}:{job}", [0, ''])
if key == 'run':
    (out / job).mkdir(exist_ok=True)
    time.sleep(s.get('sleep', 0))
print(text); sys.exit(code)
"""


@pytest.mark.parametrize("text, good", [(ROW, True), (ROW + "\n" + ROW, False), (ROW.replace("DESIGN_V4", "DESIGN_V3"), False), (ROW.replace("**APPROVED (USER DECISION 2026-12-25)**", "PROPOSED"), False),
                                        (ROW.replace("Page", "not approved: Page"), False), (ROW.replace("Page", "<words> Page"), False), ("", False)])
def test_only_an_approved_row_starts_anything(tmp_path, text, good):
    (tmp_path / "log.md").write_text(text + "\n")
    assert (L.approved("P-999", tmp_path / "log.md") is None) == good
    assert L.approved(None, tmp_path / "log.md") and L.approved("P-9", tmp_path / "log.md")


def test_without_a_row_the_program_refuses(tmp_path, capsys):
    (tmp_path / "log.md").write_text(ROW.replace("**APPROVED (USER DECISION 2026-12-25)**", "PROPOSED") + "\n")
    for extra in ([], ["--approval", "P-999"]):
        assert L.main(["--step", "trial", "--out", str(tmp_path / "out"), "--decisions", str(tmp_path / "log.md"), *extra]) == 2
        assert "REFUSED" in capsys.readouterr().out and not (tmp_path / "out").exists()


@pytest.fixture
def launch(tmp_path, monkeypatch):
    (tmp_path / "stub.py").write_text(STUB)
    x = L.Launch(NS(out=tmp_path, code=tmp_path, python=sys.executable), json.loads(json.dumps(PLAN)))
    x.python = lambda script, *args: [sys.executable, "-B", str(tmp_path / "stub.py"), str(tmp_path), script, *args]
    monkeypatch.setattr(L, "others", lambda: [])
    monkeypatch.setattr(L, "available_mb", lambda: 9000)
    x.script = lambda d: (tmp_path / "script.json").write_text(json.dumps(d))
    x.calls = lambda: (tmp_path / "calls.txt").read_text().split() if (tmp_path / "calls.txt").is_file() else []
    x.script({})
    return x


READ = json.dumps({"word": "CHOSEN"})


def test_steps_go_in_order_and_finished_jobs_are_skipped(launch, tmp_path):
    assert launch.before("settings") and launch.before("trial") is None
    assert launch.go("trial") == 0 and launch.before("settings") is None and launch.before("whole-1")
    launch.script({"read:settings": [0, READ]})
    assert launch.go("settings") == 0 and (tmp_path / "READ_settings.json").is_file() and launch.before("whole-1") is None
    n = len(launch.calls())
    assert launch.go("trial") == 0 and len(launch.calls()) == n
    assert launch.calls() == ["run:trial", "check:trial", "run:settings", "check:settings", "read:settings"]


def test_the_reading_or_a_hard_stop_ends_the_work_and_no_value_is_shown(launch, tmp_path, capsys):
    launch.script({"read:settings": [0, json.dumps({"word": "STOP: no setting", "after": 0.123})]})
    launch.go("trial")
    assert launch.go("settings") == 6 and launch.before("whole-1") and "0.123" not in capsys.readouterr().out
    (tmp_path / "READ_settings.json").write_text(READ)
    launch.script({"check:whole": [3, "complete: yes\nhard stop: YES"], "read:all": [0, json.dumps({"word": "STOP"})]})
    assert launch.go("whole-1") == 6 and (tmp_path / "HARD_STOP").is_file() and launch.before("twist-1")


def test_a_refuted_force_model_pauses_before_the_settings(launch, tmp_path):
    launch.script({"check:trial": [0, "complete: yes\nforce model: REFUTED"]})
    assert launch.go("trial") == 0 and "refuted" in launch.before("settings")
    (tmp_path / "PAUSE").rename(tmp_path / "PAUSE_LOOKED_AT")
    assert launch.before("settings") is None


@pytest.mark.parametrize("code, end", [(4, 4), (5, 5), (7, 7)])
def test_what_a_job_can_end_with(launch, tmp_path, code, end):
    launch.script({"run:trial": [code, ""]})
    assert launch.go("trial") == end and not (tmp_path / "trial.ok").exists() and launch.calls() == ["run:trial"]


def test_an_unreadable_result_stops(launch, tmp_path):
    launch.script({"check:trial": [7, "complete: NO: phase SQ4_t4"]})
    assert launch.go("trial") == 7 and not (tmp_path / "trial.ok").exists()


def test_old_files_are_renamed_and_the_third_interruption_pauses(launch, tmp_path):
    (tmp_path / "trial").mkdir()
    (tmp_path / "trial.log").write_text("x")
    launch.aside("trial")
    assert not (tmp_path / "trial").exists() and len(list(tmp_path.glob("trial__interrupted_*Z.log"))) == 1 and launch.ready("trial") is None
    for i in (1, 2):
        (tmp_path / f"trial__interrupted_{i}.log").write_text("x")
    assert "interrupted 3 times" in launch.ready("trial")


def test_hours_count_failed_and_cut_off_starts(launch, tmp_path):
    h = launch.hours
    h.add(job="a", begin=1000.0, log="a.log", at="")
    h.add(job="a", end=4600.0, seconds=3600.0, code=5, at="")
    assert h.used() == pytest.approx(1.1)
    (tmp_path / "b.log").write_text("x")
    os.utime(tmp_path / "b.log", (20000, 20000))
    h.add(job="b", begin=12800.0, log="b.log", at="")                                       # the computer went off: no end
    assert h.used() == pytest.approx(1.1 + 7260 / 3600)
    h.add(job="c", begin=50000.0, log="c.log", at="")
    h.add(job="c", end=50000.0 + 3600 * 56.8, seconds=3600 * 56.8, code=0, at="")
    assert launch.ready("trial") is None
    launch.plan["jobs"]["trial"]["sim_s"] = 60
    assert "above 60 hours" in launch.ready("trial")


def test_stopped_from_outside_in_the_middle_and_started_again(launch, tmp_path):
    """A real launcher process and a real signal."""
    launch.script({"sleep": 30})
    (tmp_path / "go.py").write_text(f"""
import sys, json
sys.path.insert(0, {str(HERE)!r})
import press_launch as L
from types import SimpleNamespace as NS
from pathlib import Path
L.others, L.available_mb = (lambda: []), (lambda: 9000)
out = Path({str(tmp_path)!r})
x = L.Launch(NS(out=out, code=out, python=sys.executable), {PLAN!r})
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
    assert left == []                                                                       # nothing goes on running unseen
    used = launch.hours.used()
    assert used > L.PART_1_H
    launch.script({})
    assert launch.go("trial") == 0 and (tmp_path / "trial.ok").is_file() and launch.hours.used() > used and list(tmp_path.glob("trial__interrupted_*"))


def test_other_runs_of_this_project_are_seen_and_other_projects_left_alone(tmp_path):
    def proc(n, cmd, maps="", parent=1):
        d = tmp_path / str(n)
        d.mkdir()
        (d / "cmdline").write_bytes(cmd.replace(" ", "\0").encode())
        (d / "status").write_text(f"Name: x\nPPid: {parent}\n")
        (d / "maps").write_text(maps)
    proc(10, "python press_launch.py /mnt/c/dev/Rubiknetic")
    proc(11, "python -m pytest /mnt/c/dev/Rubiknetic/tests")
    proc(12, "python /home/x/other/run.py", "libmujoco.so")
    assert L.others(tmp_path, me=10) == []
    proc(13, "python /mnt/c/dev/Rubiknetic/experiments/x/seq_tour.py")
    proc(14, "python /mnt/c/dev/Rubiknetic/experiments/x/some.py", "libmujoco.so")
    assert sorted(x.split()[0] for x in L.others(tmp_path, me=10)) == ["13", "14"]


def test_the_plan_fits_its_own_programs_and_the_cap():
    p = json.loads((HERE / "press_plan.json").read_bytes())
    calib = {"calib_width_m": 0.057, "theta_at_calib_width_rad": 0.3383, "d_opening_d_theta_m_per_rad": -0.10285, "tendon_force_per_grip_N": 0.10285, "spring_tau_at_calib_Nm": 0.22817, "kp": 102.852}
    env = {"calib": calib, "close_rate": 1.0, "drive_max": 0.8, "approach": 0.04, "depth": 0.025}
    assert [j for s in p["steps"].values() for j in s] == list(p["jobs"]) and len(p["cells"]) <= 6 and len({c["name"] for c in p["cells"]}) == len(p["cells"])
    for c in p["cells"]:
        H.Press(c, p["fixed"], env)
    for n, j in p["jobs"].items():
        assert j["cells"] in ("all", "chosen") or j["cells"] in {c["name"] for c in p["cells"]}
        assert (j["kind"] == "whole") == ("tags" not in j) and j["sim_s"] > 0
    assert set(p["read_after"]) <= set(p["steps"]) and L.PART_1_H * 3600 + sum(j["sim_s"] for j in p["jobs"].values()) * P.SLOW <= P.CAP_H * 3600
