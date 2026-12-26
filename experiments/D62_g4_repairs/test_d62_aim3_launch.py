"""D62, aiming step 3 (P-260): the launcher, with a stand-in for the simulation and the reading program. Real processes, real signals, no simulation, MuJoCo is blocked."""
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
import aim3_launch as L  # noqa: E402
import aim3_table as T3  # noqa: E402

ROOT = Path(os.environ.get("RUBIKNETIC_ROOT", "/mnt/c/dev/Rubiknetic"))
PLANS3 = ROOT / "experiments/D28_g4_planner/results/compiled/pilot_r3"
TEN = json.loads((HERE / "aim3_plan.json").read_bytes())["tours"]
ROW = "| P-260 | **G4, aiming step 3 approved: the same numbers** Page: `DRAFT_AIM_V3_NEW_TOURS_V2.md` | **APPROVED (USER DECISION 2026-12-26)** |"
STUB = """
import json, os, sys, time, pathlib, shutil
out = pathlib.Path(sys.argv[1]); script = sys.argv[2]; args = sys.argv[3:]
s = json.loads((out / 'script.json').read_text())
n = args[args.index('--number') + 1] if '--number' in args else ''
key = args[0] + (':' + n if n else '') + (':ended' if '--ended' in args else '')
with (out / 'calls.txt').open('a') as f: f.write(key + '\\n')
text = {'check': 'complete: yes\\nended early: no\\nSTOP: no', 'look': 'go on', 'report': '{"word": "NOT DECIDED"}'}.get(args[0], '')
code, text = s.get(key, [0, text])
if args[0] in ('tour', 'trial'):
    d = out / ('d' + n if n else 'trial'); d.mkdir()
    if s.get('branch'):                                   # a flight with a copy of its own, as replay_aim_tours.py makes it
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
    if code == 0: (d / 'flight.json').write_text(json.dumps({'sim_s': 500.0, 'copies_sim_s': {'t2': 50.0, 't4': 50.0}}))
if args[0] == 'plan' and code == 0:
    (out / 'plans').mkdir(exist_ok=True); shutil.copy(pathlib.Path(s['plans']) / f'seq_{n}.json', out / 'plans')
if args[0] == 'plan' and code == 3:
    (out / 'plans').mkdir(exist_ok=True); (out / 'plans' / f'none_{n}.json').write_text('{}')
if args[0] == 'gaps':
    (out / 'plans' / f'gaps_{n}.json').write_text(json.dumps(s.get('gap:' + n) or {'ok': True, 'least_mm': s['tags'][n]}))
print(text); sys.exit(code)
"""


@pytest.fixture
def out(tmp_path, monkeypatch):
    """Trial done, plans fixed (made up), nothing flown."""
    o = tmp_path / "out"
    o.mkdir()
    (o / "stub.py").write_text(STUB)
    (o / "script.json").write_text("{}")
    (o / "trial.ok").write_text("x")
    fixed = tmp_path / "fix/aim3_fixed.json"
    fixed.parent.mkdir()
    fixed.write_text(json.dumps({"tours": [{"number": n, "seconds": 500.0, "seconds_copies": {"t2": 50.0, "t4": 50.0}} for n in TEN]}))
    monkeypatch.setattr(T3, "FIXED", fixed)
    monkeypatch.setattr(T3, "PLANS", fixed.parent / "aim3_plans")
    monkeypatch.setattr(L.L, "others", lambda: [])
    monkeypatch.setattr(L.L, "available_mb", lambda: 9000)
    return o


def launcher(out):
    a = L.Launch(ROOT, out, sys.executable, patience=0.05)
    a.python = lambda script, *args: [sys.executable, "-B", str(out / "stub.py"), str(out), script, *args]
    return a


@pytest.fixture
def x(out, monkeypatch):
    monkeypatch.setattr(L, "left_behind", lambda: [])
    return launcher(out)


def script(out, d):
    (out / "script.json").write_text(json.dumps({"here": str(HERE), "plans": str(PLANS3), **d}))


def calls(out):
    return (out / "calls.txt").read_text().split() if (out / "calls.txt").is_file() else []


# ---- who may start --------------------------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("text, good", [(ROW, True), (ROW + "\n" + ROW, False), (ROW.replace("DRAFT_AIM_V3_NEW_TOURS_V2", "DRAFT_AIM_V3_NEW_TOURS"), False), (ROW.replace("**APPROVED (USER DECISION 2026-12-26)**", "PROPOSED"), False),
                                        (ROW.replace("P-260", "P-246"), False), (ROW.replace("aiming step 3 approved", "aiming step 3"), False), ("", False)])
def test_only_p260_opens_the_door(tmp_path, text, good):
    (tmp_path / "log.md").write_text(text + "\n")
    assert (L.approved("P-260", tmp_path / "log.md") is None) == good and L.approved("P-246", tmp_path / "log.md") and L.approved(None, tmp_path / "log.md")


def test_the_real_row_opens_it():
    log = ROOT / "docs/DECISION_LOG.md"
    if not log.is_file():
        pytest.skip("the log is not here")
    assert L.approved("P-260", log) is None


def test_the_reader_must_agree_to_exactly_these_programs():
    now, page = L.checksum(), "docs/REVIEW_AIM_V3_PROGRAMS.md"
    say = lambda text: lambda code, *a: text.encode() if a == ("show", f"g4-decision-audit:{page}") else None  # noqa: E731
    assert L.agreed(ROOT, now, say(f"# Review\n\nAGREED {now}\n")) is None and L.agreed(ROOT, now, say(f"**AGREED {now}**\n")) is None
    assert "not the checksum" in L.agreed(ROOT, "0" * 16, say(f"AGREED {now}")) and "not the checksum" in L.agreed(ROOT, None, say(f"AGREED {now}"))
    for text in ("AGREED " + "0" * 16, f"NOT AGREED {now}", f"I would say AGREED {now} if", now, ""):
        assert "has no line" in L.agreed(ROOT, now, say(text)), text
    assert "has no line" in L.agreed(ROOT, now, lambda *a: None)


def test_every_program_file_is_in_the_checksum(tmp_path):
    (tmp_path / "h" / "results").mkdir(parents=True)
    (tmp_path / "D61_g6_long_plans").mkdir()
    for f in L.FILES:
        (tmp_path / "h" / f).write_bytes((HERE / f).read_bytes().replace(b"\r\n", b"\n"))
    assert L.checksum(tmp_path / "h") == L.checksum()
    for f in L.FILES:
        keep = (tmp_path / "h" / f).read_bytes()
        (tmp_path / "h" / f).write_bytes(keep + b"\n")
        assert L.checksum(tmp_path / "h") != L.checksum(), f
        (tmp_path / "h" / f).write_bytes(keep)
    import re                                                                                    # what the programs import from this folder is in the list
    names = {p.stem for p in HERE.glob("*.py")}
    todo, seen = ["aim3_launch", "aim3_read", "aim3_table", "replay_aim_tours"], set()
    while todo:
        m = todo.pop()
        if m in seen:
            continue
        seen.add(m)
        todo += [n for n in re.findall(r"^\s*(?:import|from) (\w+)", (HERE / f"{m}.py").read_text(encoding="utf-8"), re.M) if n in names]
    seen -= {"aim_table_step2", "press_hooks"}                                                   # reached only by functions that are not called here (checks of step 2; the pressing)
    assert {f"{m}.py" for m in seen} <= set(L.FILES), {f"{m}.py" for m in seen} - set(L.FILES)


def test_tours_need_the_committed_plans(out, tmp_path, monkeypatch):
    fixed = T3.FIXED
    monkeypatch.setattr(L, "HERE", fixed.parent)
    T3.PLANS.mkdir()
    for n in TEN:
        (T3.PLANS / f"seq_{n}.json").write_text(f'{{"n": {n}}}\n')
    sum_ = T3.sha(fixed.read_bytes())
    stored = {f"{L.BRANCH}:{L.FOLDER}/{f.relative_to(fixed.parent).as_posix()}": L.J.blob(f.read_bytes()) for f in (fixed, *T3.PLANS.iterdir())}
    ask = lambda code, what, name: (stored[name] + "\n").encode() if name in stored else None  # noqa: E731
    assert L.committed(ROOT, sum_, ask) is None
    assert "not the sha256" in L.committed(ROOT, None, ask) and "not the sha256" in L.committed(ROOT, "0" * 64, ask)
    (T3.PLANS / f"seq_{TEN[4]}.json").write_text("{}\n")
    assert f"seq_{TEN[4]}.json is not committed" in L.committed(ROOT, sum_, ask)
    assert "aim3_fixed.json is not committed" in L.committed(ROOT, sum_, lambda *a: None)
    fixed.unlink()
    assert "missing" in L.committed(ROOT, sum_, ask)


@pytest.mark.parametrize("args", [["--step", "tours"], ["--step", "tours", "--approval", "P-260"], ["--step", "trial", "--approval", "P-260", "--reviewed", "SUM"], ["--step", "plans", "--approval", "P-246", "--reviewed", "SUM"], ["--step", "all", "--approval", "P-260", "--reviewed", "SUM"]])
def test_nothing_starts_without_all_keys(out, tmp_path, args, capsys, monkeypatch):
    (tmp_path / "log.md").write_text(ROW + "\n")
    (out / "trial.ok").unlink()
    monkeypatch.setattr(L, "git", lambda *a: None)
    monkeypatch.setattr(L.agreed, "__defaults__", (lambda *a: None,))
    assert L.main([*[L.checksum() if a == "SUM" else a for a in args], "--out", str(out), "--decisions", str(tmp_path / "log.md")]) == 2
    assert "REFUSED" in capsys.readouterr().out and not (out / "HOURS.jsonl").exists() and calls(out) == []


# ---- the course ------------------------------------------------------------------------------------------------------------------------------------------------
def test_the_whole_course(x, out, capsys):
    assert x.before("tours") is None and x.go("tours") == 0
    want = []
    for i, n in enumerate(TEN):
        want += [f"tour:{n}", f"check:{n}"] + (["look"] if i == 4 else [])
    text = capsys.readouterr().out
    r = json.loads((out / "REPORT.json").read_bytes())
    assert calls(out) == want + ["report"] and r["word"] == "NOT DECIDED" and len(r["starts"]) == 10 and "NOT DECIDED" not in text and "go on" in (out / "TIME_CHECK").read_text()
    assert "after 3 tours" in text and "the look after five tours: go on" in text and "done and reported" in x.before("tours")


def test_the_look_may_end_it(x, out):
    script(out, {"look": [0, "end"]})
    assert x.go("tours") == 0 and calls(out)[-2:] == ["look", "report:ended"] and len([c for c in calls(out) if c.startswith("tour")]) == 5 and (out / "REPORT.json").is_file()


@pytest.mark.parametrize("look", [[7, ""], [0, "G 0.12"], [0, ""]])
def test_a_look_that_says_anything_else_ends_the_command(x, out, look):
    script(out, {"look": look})
    assert x.go("tours") == 7 and not (out / "LOOK").exists() and not (out / "REPORT.json").exists()
    script(out, {})
    n = len(calls(out))
    assert x.go("tours") == 0 and calls(out)[n] == "look" and f"tour:{TEN[0]}" not in calls(out)[n:]                 # nothing is flown again


def test_a_stop_ends_everything(x, out, capsys):
    script(out, {f"check:{TEN[1]}": [3, "complete: yes\nended early: no\nSTOP: YES: a turn above 2.0 degrees"]})
    assert x.go("tours") == 6 and calls(out)[-1] == f"check:{TEN[1]}" and x.before("tours") == "a STOP has ended the test" and (out / "STOP").read_text() == f"d{TEN[1]}: a turn above 2.0 degrees\n" and not (out / "REPORT.json").exists()


def test_a_disturbed_main_line_is_a_stop(x, out):
    script(out, {f"tour:{TEN[0]}": [6, ""]})
    assert x.go("tours") == 6 and "disturb" in (out / "STOP").read_text()


@pytest.mark.parametrize("code, end", [(4, 4), (5, 5), (7, 7), (2, 2)])
def test_other_ends_of_a_flight(x, out, code, end, monkeypatch):
    script(out, {f"tour:{TEN[0]}": [code, ""]})
    assert x.go("tours") == end and not (out / f"d{TEN[0]}.ok").exists()
    why = x.before("tours")
    assert (why is not None and "program error" in why) == (code in (5, 7))                                          # not again under the same programs
    monkeypatch.setattr(L, "checksum", lambda: "f" * 16)
    assert x.before("tours") is None                                                                                 # but after a repair


def test_a_report_that_fails_can_be_made_again(x, out):
    script(out, {"report": [7, ""]})
    assert x.go("tours") == 7 and not (out / "REPORT.json").exists()
    script(out, {})
    n = len(calls(out))
    assert x.go("tours") == 0 and calls(out)[n:] == ["report"]


def test_the_check_after_the_third_tour(x, out, capsys):
    for i, n in enumerate(TEN[:3]):
        (out / f"d{n}").mkdir()
        (out / f"d{n}/flight.json").write_text(json.dumps({"sim_s": 500.0, "copies_sim_s": {"t2": 100.0}}))
        (out / f"d{n}.ok").write_text("x")
        x.hours.add(job=f"d{n}", begin=0.0, at="")
        x.hours.add(job=f"d{n}", seconds=3600 * 4.0, code=0, at="")
    x.hours.add(job="plan_1", seconds=3600 * 8.1, code=0, at="")                                                      # 12 + 28 + 8.1: just too much
    assert x.go("tours") == 8 and calls(out) == [] and "do not fit" in capsys.readouterr().out and "NOT_COMPLETE" in {f.name for f in out.iterdir()} and "the test is over" in x.before("tours")


def test_the_check_uses_the_seconds_of_the_other_seven(x, out, monkeypatch):
    f = json.loads(T3.FIXED.read_bytes())
    for i, t in enumerate(f["tours"]):
        t["seconds"] = 500.0 if i < 3 else 640.0
    T3.FIXED.write_text(json.dumps(f))
    for n in TEN[:3]:
        (out / f"d{n}").mkdir()
        (out / f"d{n}/flight.json").write_text(json.dumps({"sim_s": 500.0, "copies_sim_s": {"t2": 100.0}}))
        x.hours.add(job=f"d{n}", seconds=3600 * 4.0, code=0, at="")
    x.hours.add(job="plans", seconds=3600 * 6.0, code=0, at="")                                                       # the mean of the three would say 46 hours
    assert x.time_check(f["tours"]) == 8


# ---- hours ------------------------------------------------------------------------------------------------------------------------------------------------------
def test_everything_counts_and_a_flight_is_ended_at_48_hours(x, out, capsys):
    script(out, {"branch": True})
    x.hours.add(job="plan_1", seconds=3600 * 40.0, code=0, at="")
    x.hours.add(job="trial", seconds=3600 * 8.0 - 4, code=5, at="")
    t = time.time()
    assert x.go("tours") == 8 and time.time() - t < 25 and x.hours.used() >= 48 and gone(int((out / "branch.pid").read_text())) and "48 hours were used up" in (out / "NOT_COMPLETE").read_text()
    assert "report" not in calls(out) and x.hours.open_job() is None


def test_sleep_of_the_computer_does_not_count(x, out, monkeypatch):
    script(out, {"sleep": 1.0})
    monkeypatch.setattr(L, "PULSE", 0.2)
    real, jump = time.time, [0.0]

    def clock():
        if jump[0] == 0.0 and calls(out):
            jump[0] = 7200.0
        return real() + jump[0]
    monkeypatch.setattr(L.time, "time", clock)
    assert x.run(f"d{TEN[0]}", "tour", "--number", str(TEN[0])) == 0
    monkeypatch.undo()
    e = Hours(out).lines()[-1]
    assert e["slept_s"] >= 7200 and e["seconds"] < 5


Hours = L.Hours


def test_memory_and_other_simulations(x, out, monkeypatch, capsys):
    monkeypatch.setattr(L.L, "available_mb", lambda: 4999)
    assert x.go("tours") == 2 and calls(out) == [] and "NOT NOW: only 4999 MB" in capsys.readouterr().out             # at the start: refused at once
    answers = iter([9000, 3000, 3000])
    monkeypatch.setattr(L.L, "available_mb", lambda: next(answers, 9000))
    assert x.go("tours") == 0                                                                                         # between flights: it waits until there is room, uncounted
    text = capsys.readouterr().out
    assert "waiting (not counted): only 3000 MB" in text and x.hours.used() < 0.1
    monkeypatch.setattr(L.L, "others", lambda: ["123 python run.py"])
    assert "another simulation" in x.busy()


def test_waiting_has_an_end(x, out, monkeypatch, capsys):
    x.plan = {**x.plan, "wait_minutes_between_flights": 0.005}
    answers = iter([9000])
    monkeypatch.setattr(L.L, "available_mb", lambda: next(answers, 100))
    assert x.go("tours") == 2 and calls(out) == [f"tour:{TEN[0]}", f"check:{TEN[0]}"] and "Nothing is lost" in capsys.readouterr().out


# ---- interruptions ------------------------------------------------------------------------------------------------------------------------------------------------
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


def commands():
    got = []
    for d in Path("/proc").glob("[0-9]*"):
        try:
            got.append((d / "cmdline").read_bytes())
        except OSError:
            pass
    return got


def start(out):
    (out / "go.py").write_text(f"""
import sys, json
sys.path.insert(0, {str(HERE)!r})
import aim3_launch as L, aim3_table as T3
from pathlib import Path
L.L.others, L.L.available_mb, L.left_behind, L.PULSE = (lambda: []), (lambda: 9000), (lambda: []), 0.5
T3.FIXED = Path({str(T3.FIXED)!r})
out = Path({str(out)!r})
x = L.Launch(out, out, sys.executable)
x.python = lambda script, *args: [sys.executable, '-B', str(out / 'stub.py'), str(out), script, *args]
sys.exit(x.go('tours'))
""")
    p = subprocess.Popen([sys.executable, "-B", str(out / "go.py")], stdout=subprocess.PIPE, text=True)
    for _ in range(300):
        if (out / "branch.pid").is_file() and (out / "branch.pid").read_text():
            break
        time.sleep(0.05)
    return p, int((out / "branch.pid").read_text())


@pytest.mark.parametrize("sig", [signal.SIGTERM, signal.SIGINT, signal.SIGHUP])
def test_asked_to_stop_or_the_window_closed(x, out, sig):
    script(out, {"branch": True})
    p, branch = start(out)
    p.send_signal(sig)
    text, _ = p.communicate(timeout=25)
    assert p.returncode == 3 and "STOPPED FROM OUTSIDE" in text and gone(branch) and x.hours.open_job() is None and x.hours.used() > 0


def test_a_killed_launcher_leaves_nothing_running_and_its_time_is_counted(x, out, capsys):
    script(out, {"branch": True})
    p, branch = start(out)
    time.sleep(2.2)
    p.kill()
    p.communicate(timeout=10)
    assert gone(branch), "the copy goes on without its launcher"
    time.sleep(0.3)
    assert not any(str(out / "stub.py").encode() in c for c in commands()), "the flight goes on without its launcher"
    e = x.hours.open_job()
    assert e["job"] == f"d{TEN[0]}" and 1.5 <= x.hours.used() * 3600 - L.PULSE < 6
    before = x.hours.used()
    script(out, {})
    assert x.go("tours") == 0 and "was cut off" in capsys.readouterr().out                                              # the same command goes on
    assert calls(out).count(f"tour:{TEN[0]}") == 2 and calls(out).count(f"tour:{TEN[1]}") == 1 and list(out.glob(f"d{TEN[0]}__interrupted_*Z.log")) and [d for d in out.glob(f"d{TEN[0]}__interrupted_*Z") if d.is_dir()]
    assert before <= x.hours.used() < before + 0.02 and any(q.get("note", "").startswith("cut off") for q in x.hours.lines())


def test_killed_after_the_flight_but_before_the_check_it_is_not_flown_again(x, out):
    n = TEN[0]
    (out / f"d{n}").mkdir()
    (out / f"d{n}/flight.json").write_text(json.dumps({"sim_s": 500.0, "copies_sim_s": {"t2": 50.0, "t4": 50.0}}))
    x.hours.add(job=f"d{n}", begin=0.0, at="")
    x.hours.alive(f"d{n}", 7000.0)
    assert x.go("tours") == 0 and calls(out)[0] == f"check:{n}" and f"tour:{n}" not in calls(out) and x.hours.of(f"d{n}") * 3600 == pytest.approx(7000 + L.PULSE)


def test_the_third_interruption_pauses(x, out, capsys):
    script(out, {f"tour:{TEN[0]}": [4, ""]})
    ends = []
    for _ in range(4):
        ends.append(x.go("tours"))
        time.sleep(1.1)                                                                        # the renamed files carry the second in their names
    assert ends == [4, 4, 4, 2] and "PAUSE" in capsys.readouterr().out and calls(out) == [f"tour:{TEN[0]}"] * 3 and len(list(out.glob("*__interrupted_*.log"))) == 2


def test_a_flight_that_was_left_behind_is_not_overlooked(out, capsys):
    (out / "replay_aim_tours.py").write_text("import time; time.sleep(60)")
    p = subprocess.Popen([sys.executable, "-B", str(out / "replay_aim_tours.py"), "tour", "--number", "1"])
    try:
        time.sleep(0.3)
        assert str(p.pid) in L.left_behind() and launcher(out).go("tours") == 2 and str(p.pid) in capsys.readouterr().out and calls(out) == []
    finally:
        p.kill()
        p.wait()
    assert str(p.pid) not in L.left_behind()


def test_two_launchers_at_once(out, tmp_path, monkeypatch, capsys):
    import fcntl
    (tmp_path / "log.md").write_text(ROW + "\n")
    monkeypatch.setattr(L, "agreed", lambda *a: None)
    with open(out / ".lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        assert L.main(["--step", "trial", "--approval", "P-260", "--reviewed", "x", "--out", str(out), "--decisions", str(tmp_path / "log.md")]) == 2
    assert "already running" in capsys.readouterr().out and calls(out) == []


# ---- trial and plans ------------------------------------------------------------------------------------------------------------------------------------------------
def test_the_trial_comes_first(x, out):
    (out / "trial.ok").unlink()
    assert x.before("tours") == "the trial is not done" and x.before("trial") is None and x.go("trial") == 0 and (out / "trial.ok").is_file() and x.before("tours") is None and x.go("trial") == 0 and calls(out) == ["trial"]


def test_a_trial_that_differs_ends_it(x, out):
    (out / "trial.ok").unlink()
    script(out, {"trial": [5, ""]})
    assert x.go("trial") == 5 and not (out / "trial.ok").exists() and "program error" in x.before("trial")


@pytest.fixture
def few(x, out, monkeypatch):
    """Three places instead of ten, with round 3's plans; the next numbers are round 3's too."""
    if not PLANS3.is_dir():
        pytest.skip("the plans are not here")
    T3.FIXED.unlink()
    P, spare = {**T3.plan(), "tours": [528163, 528164, 528165]}, [528166, 528167, 528169]
    monkeypatch.setattr(T3, "plan", lambda: P)
    monkeypatch.setattr(T3, "next_after", lambda used: spare[len(used)])
    x.plan = P
    tags = {str(n): {r["tag"]: 12.0 for r in T3.rows(json.loads((PLANS3 / f"seq_{n}.json").read_bytes()), n)} for n in (528163, 528164, 528165, *spare)}
    return tags


def test_plans_are_made_checked_and_fixed_once(few, x, out, capsys):
    script(out, {"tags": few})
    assert x.before("plans") is None and x.go("plans") == 0
    assert calls(out) == [c for n in (528163, 528164, 528165) for c in (f"plan:{n}", f"gaps:{n}")]
    f = json.loads(T3.FIXED.read_bytes())
    assert [t["number"] for t in f["tours"]] == [528163, 528164, 528165] and f["replaced"] == [] and T3.same_again(ROOT) == [] and T3.sha(T3.FIXED.read_bytes()) in capsys.readouterr().out
    assert "never made twice" in x.before("plans")


def test_replacements(few, x, out, capsys):
    script(out, {"tags": few, "plan:528163": [3, ""], "gap:528166": {"ok": False, "least_mm": {}}, "gaps:528166": [3, ""], "gap:528165": {"ok": False, "least_mm": {"t20": 9.4}}, "gaps:528165": [3, ""]})
    assert x.go("plans") == 0
    f = json.loads(T3.FIXED.read_bytes())
    assert [t["number"] for t in f["tours"]] == [528167, 528164, 528169]
    assert f["replaced"] == [{"number": 528163, "why": "no plan", "by": 528166}, {"number": 528166, "why": "a target is out of reach or a gap below 10 mm", "by": 528167}, {"number": 528165, "why": "a target is out of reach or a gap below 10 mm", "by": 528169}]
    assert T3.same_again(ROOT) == []


def test_plans_go_on_after_an_interruption(few, x, out):
    script(out, {"tags": few, "plan:528164": [4, ""]})
    assert x.go("plans") == 4 and not T3.FIXED.exists()
    script(out, {"tags": few})
    n = len(calls(out))
    assert x.go("plans") == 0 and calls(out)[n:] == ["plan:528164", "gaps:528164", "plan:528165", "gaps:528165"]


def test_a_program_error_in_the_compiler_is_no_missing_plan(few, x, out):
    script(out, {"tags": few, "plan:528163": [5, ""]})
    assert x.go("plans") == 5 and calls(out) == ["plan:528163"] and not T3.FIXED.exists()


def test_environment_is_linux_with_the_kernels_help():
    assert os.name == "posix" and sys.platform == "linux"
