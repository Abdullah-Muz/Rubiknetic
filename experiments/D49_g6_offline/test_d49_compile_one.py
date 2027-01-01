"""Run A's program (g6_compile_one.py) and the halting of the guarded process, with a toy in the place of the compiler. Neither MuJoCo, planner nor compiler is loaded, here or in the guard; no plan is compiled."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import copy  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import signal  # noqa: E402
import subprocess  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

import g6_compile_one as ONE  # noqa: E402
import g6_compiler_start as CS  # noqa: E402
import g6_guard as G  # noqa: E402

BARRIERS = pytest.mark.skipif(bool(G.barriers_missing()), reason="this machine does not give the barriers")
CHECKOUT = Path("/mnt/c/dev/Rubiknetic")
MODEL = pytest.mark.skipif(not (CHECKOUT / f"{CS.MODEL}.xml").is_file(), reason="the robot model is not on this machine")
FILE = ONE.REPO / ONE.STORED.format(ONE.RUN_A)
STORED = json.loads(FILE.read_text(encoding="utf-8"))
D = {"private": [{"name": "private_01", "sha256": "0" * 64}], "mujoco": "4.0.1", "files": {}}
TOY = '''
import hashlib, json, os
from pathlib import Path
P = json.loads(Path("/program/toy.json").read_text())
def compile_plan(raw):
    d = json.loads(raw)
    out = {**P, "meta": {"moves": d["result"]["solver"]["solution"], "allowed": P["meta"]["allowed"], "note": "another"}, "steps": d["result"]["plan"]["steps"]}
    out["g6"] = {"status": "NOT_CHECKED", "reading_sha256": d["reading_sha256"], "plan_result_sha256": hashlib.sha256(raw).hexdigest()}
    %s
    return out
def prepare():
    return {"compile_plan": compile_plan, "loaded": lambda: {"loaded": True}}
'''


@pytest.fixture(autouse=True)
def alone(tmp_path, monkeypatch):
    """No lock of a real window is asked for, and what else runs on this machine does not matter here (test_d49_one_window.py)."""
    monkeypatch.setattr(ONE, "LOCKS", tmp_path)
    monkeypatch.setattr(ONE, "other_programs", lambda: [])


@pytest.fixture
def go(tmp_path, monkeypatch, capsys):
    def run(body="pass", limits=G.Limits(30, 400)):
        model = tmp_path / "checkout"
        f = model / ONE.STORED.format(ONE.RUN_A)
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(FILE.read_bytes())
        (tmp_path / "toy.py").write_text(TOY % body)
        (tmp_path / "toy.json").write_bytes(FILE.read_bytes())
        monkeypatch.setattr(ONE, "LIMITS", limits)
        n = len(list(tmp_path.glob("out*.json")))
        out, keep = tmp_path / f"out{n}.json", tmp_path / f"raw/{n}.json"
        p = G.Program("toy", G.pinned(["toy.py", "toy.json"], tmp_path), disk=True)
        code = ONE.run(p, ONE.planning_result(STORED), D, ONE.RUN_A, model, {"commit": "c", "approval": "P-999"}, out, keep)
        text = out.read_text()
        assert text.strip() in capsys.readouterr().out and str(tmp_path) not in text
        return code, json.loads(text), keep
    return run


# ---- the outcomes -------------------------------------------------------------------------------------------------------------------------------------------------------------------
@BARRIERS
def test_same_is_same_to_the_last_digit_and_only_with_the_check_outside(go, monkeypatch):
    code, r, keep = go()
    assert code == 0 == r["exit_code"] and r["result"] == "SAME" and r["comparison"]["same"] and r["comparison"]["places_that_differ"] == {} and r["check_outside"] == "COMPILED", r
    assert r["comparison"]["values_compared"] > 3000 and json.loads(keep.read_text())["ops"] == STORED["ops"] and r["peak_mb"] < 400 and r["halts"] == 0
    import g6_compile as GC
    monkeypatch.setattr(GC, "gate_compiled", lambda *a: {"gates_failed": ["made up"]})
    code, r, _ = go()
    assert code == ONE.PROGRAM_ERROR == 44 and r["comparison"]["same"] and r["check_outside"]["fail"].count("made up") == 1


@BARRIERS
@pytest.mark.parametrize("body, field, decisions, size", [
    ("w = out['ops'][0]['plan']['chosen']; w['clear_m'] = __import__('math').nextafter(w['clear_m'], 9.0)", "ops", 0, 1e-15),
    ("out['ops'].pop()", "ops", 1, 0.0), ("out['search'] = {**out['search'], 'expansions': 26}", "search", 1, 0.0), ("out['plan_cost'] = [float(x) for x in out['plan_cost']]", "plan_cost", 2, 0.0),
    ("out['meta']['allowed'] = 'k8'", "meta: moves, allowed", 1, 0.0), ("out['new'] = 1", "new", 1, 0.0), ("del out['carry_stand_gate_mm']", "carry_stand_gate_mm", 1, 0.0),
    ("out['fail'], out['g6']['status'] = {'kind': 'ik'}, 'COMPILE_FAILED'", "fail", 1, 0.0)],
    ids=["one last digit", "an operation less", "another search", "1.0 for 1", "other edges allowed", "a new field", "a field less", "no plan found"])
def test_any_difference_is_different(go, body, field, decisions, size):
    code, r, _ = go(body)
    c = r["comparison"]
    assert code == ONE.DIFFERENT == 41 and list(c["places_that_differ"]) == [field] and c["decisions_differ"] == decisions and (c["largest_difference"] == 0 if size == 0 else 0 < c["largest_difference"] < size), r


@BARRIERS
def test_not_finished_and_program_error_are_told_apart(go):
    code, r, _ = go("while True: pass", G.Limits(3, 400))
    assert code == ONE.NOT_FINISHED == 42 and r["kind"] == "time" and r["seconds_in_all"] < 20 and "comparison" not in r
    code, r, _ = go("x = [bytearray(1 << 20) for _ in range(2000)]", G.Limits(30, 200))
    assert code in (42, 44) and r["kind"] in ("memory", "barrier", "program")
    code, r, _ = go("raise ValueError('Error opening /home/somebody/third_party_cad/robot/x.stl')")
    assert code == 44 and r["kind"] == "program" and "somebody" not in json.dumps(r) and "third_party" not in json.dumps(r) and "ValueError" in r["text"]


@BARRIERS
def test_an_error_in_the_comparison_is_no_difference(go, monkeypatch):
    monkeypatch.setattr(ONE, "compare", lambda a, b: 1 / 0)
    code, r, keep = go()
    assert code == 44 and r["kind"] == "comparison" and keep.is_file()             # the plan is kept, so the comparison can be made again without a new run


@BARRIERS
def test_a_run_whose_output_nobody_reads_goes_on(go, tmp_path, monkeypatch, capsys):
    """Review 3108b781, C2: the compile was ended by a closed output. The lines of the log go on."""
    real = G.call

    def minute_at_once(*a, tell=None, **k):
        for _ in range(3):
            tell(60.0, 100.0, False)
        return real(*a, tell=tell, **k)

    class Closed:
        def write(self, s):
            raise BrokenPipeError(32, "Broken pipe")
        flush = lambda self: self.write("")  # noqa: E731
    monkeypatch.setattr(ONE.GU, "call", minute_at_once)
    monkeypatch.setattr(ONE, "print", lambda *a, **k: Closed().write(""), raising=False)
    keep_out = sys.stdout
    try:
        with pytest.raises(AssertionError):                                   # ``go`` looks for the text on the output, and there is none
            go()
    finally:
        sys.stdout = keep_out
    r = json.loads((tmp_path / "out0.json").read_text())
    log = (tmp_path / "raw/0.log").read_text().splitlines()
    assert r["result"] == "SAME" and len(log) == 3 and "1 min, at most 100 MB" in log[0] and "MB available" in log[0]


@BARRIERS
@pytest.mark.parametrize("sig", [signal.SIGKILL, signal.SIGTERM, signal.SIGHUP])
def test_a_process_ended_from_outside_is_not_finished(go, monkeypatch, sig):
    """Review C4: SIGTERM was called PROGRAM ERROR."""
    popen, kept = subprocess.Popen, []
    monkeypatch.setattr(G.subprocess, "Popen", lambda *a, **k: kept.append(popen(*a, **k)) or kept[-1])
    t = threading.Timer(3.0, lambda: os.kill(kept[0].pid, sig))
    t.start()
    code, r, _ = go("while True: pass", G.Limits(30, 400))
    assert code == 42 and sig.name in r["text"], r


# The program itself in a process of its own, with a terminal of its own, as in a window. A toy compiles for ever.
DRIVER = '''
import json, sys
sys.modules["mujoco"] = None
from pathlib import Path
import g6_compile_one as ONE, g6_guard as G, test_d49_compile_one as T
d = Path(sys.argv[1])
(d / "toy.py").write_text(T.TOY % "while True: pass")
(d / "toy.json").write_bytes(T.FILE.read_bytes())
ONE.LIMITS = G.Limits(100, 400)
p = G.Program("toy", G.pinned(["toy.py", "toy.json"], d), disk=True)
print("begun", ONE.window(), flush=True)
sys.exit(ONE.run(p, ONE.planning_result(T.STORED), T.D, ONE.RUN_A, d, {"approval": "P-999"}, d / "out.json", d / "raw/x.json"))
'''


def family(pid: int) -> list[int]:
    try:
        own = [int(x) for x in Path(f"/proc/{pid}/task/{pid}/children").read_text().split()]
    except OSError:
        return []
    return own + [y for x in own for y in family(x)]


def there(pid: int) -> bool:
    try:
        return states(pid) not in "ZX"
    except OSError:
        return False


@BARRIERS
@pytest.mark.parametrize("how", ["window closed", "ended", "Ctrl-C", "killed"])
def test_closing_the_window_or_ending_the_program_leaves_no_process_behind(tmp_path, how):
    import pty
    pid, terminal = pty.fork()
    if pid == 0:                                                              # as ``wsl -- bash script``: a shell, and the program below it
        os.chdir(ONE.HERE)
        os.environ["PYTHONPATH"] = f"{ONE.REPO / 'src'}:{ONE.HERE}"
        (tmp_path / "driver.py").write_text(DRIVER)
        os.execv("/bin/bash", ["bash", "-c", f"{sys.executable} -B {tmp_path / 'driver.py'} {tmp_path}; echo over"])
    everybody = []
    try:
        end, text = time.monotonic() + 40, b""
        while b"begun" not in text:
            assert time.monotonic() < end, text
            text += os.read(terminal, 4096)
        assert b"begun True" in text                                          # it knows its window
        while len(family(pid)) < 2:                                           # program and guarded process
            assert time.monotonic() < end
            time.sleep(0.05)
        time.sleep(2.0)
        program, guarded = everybody = family(pid)
        assert states(guarded) in "RS"
        if how == "window closed":
            os.close(terminal)
            terminal = None
        elif how == "Ctrl-C":
            os.write(terminal, b"\x03")
        else:
            os.kill(program, signal.SIGTERM if how == "ended" else signal.SIGKILL)
        end = time.monotonic() + 5
        while any(map(there, everybody)):
            assert time.monotonic() < end, f"left behind after '{how}': {[(p, states(p)) for p in everybody if there(p)]}"
            time.sleep(0.05)
        r = json.loads((tmp_path / "out.json").read_text())
        if how == "killed":                                                   # nobody could write an end; the trace is a used try
            assert r["result"] == "BEGUN, NO END"
        else:
            assert r["exit_code"] == 42 and r["kind"] == "stopped" and {"window closed": "SIGHUP", "ended": "SIGTERM", "Ctrl-C": "SIGINT"}[how] in r["text"]
    finally:
        for p in everybody:
            if there(p):
                os.kill(p, signal.SIGKILL)
        if terminal is not None:
            os.close(terminal)
        os.waitpid(pid, 0)


@BARRIERS
def test_a_window_that_vanished_without_a_signal_ends_the_run_at_the_next_minute(go, monkeypatch):
    answers = iter([True, True, False])
    monkeypatch.setattr(ONE, "window", lambda: next(answers))
    monkeypatch.setattr(ONE.GU, "call", lambda *a, tell=None, **k: [tell(60.0 * i, 100.0, False) for i in (1, 2)])
    code, r, _ = go()
    assert code == 42 and "the window is gone" in r["text"]


@BARRIERS
def test_a_planner_that_plans_something_else_is_named_as_a_difference(go):
    """Review C6: 44, because the compiler refuses its input; but the result says how to read it. The words are those of g6_compile.py."""
    text = (ONE.HERE / "g6_compile.py").read_text(encoding="utf-8")
    for words in ONE.PLANNER_DIFFERS:
        assert words in text
        code, r, _ = go(f"raise ValueError({words!r})")
        assert code == 44 and r["read_as"].startswith("DIFFERENT, the planner's part")


# ---- halting when memory is short ------------------------------------------------------------------------------------------------------------------------------------------------------
SMALL = "import json\ndef prepare():\n    def work(raw):\n        n = 0\n        for i in range(%d): n += i\n        return {'meta': {'moves': ''}, 'ops': [], 'fail': None, 'n': n}\n    return {'compile_plan': work, 'loaded': lambda: {'loaded': True}}\n"


def small(d, n=20_000_000):
    (d / "small.py").write_text(SMALL % n)
    return G.Program("small", G.pinned(["small.py"], d), disk=True)


def states(pid) -> str:
    return Path(f"/proc/{pid}/stat").read_text().rpartition(")")[2].split()[0]


@BARRIERS
def test_it_is_halted_and_goes_on_and_the_halt_is_not_counted(tmp_path, monkeypatch):
    begin, seen, sent = time.monotonic(), [], []
    monkeypatch.setattr(G, "_available_mb", lambda: 900 if 1.5 < time.monotonic() - begin < 5.5 else 9000)
    kill = os.kill

    def watched(pid, sig):
        kill(pid, sig)
        time.sleep(0.05)
        sent.append((sig, states(pid)))
    monkeypatch.setattr(G.os, "kill", watched)
    a = G.call("compile_plan", [b"{}"], small(tmp_path, 120_000_000), G.Limits(60, 300), pause=G.Pause(1000, 2000, 100, 60), tell=lambda *x: seen.append(x))
    assert [s for s, _ in sent] == [signal.SIGSTOP, signal.SIGCONT] and sent[0][1] == "T" and sent[1][1] != "T"                                   # really halted, really going on
    assert a.pauses == 1 and 3.0 < a.halted < 6.5 and a.reply["n"] == sum(range(120_000_000)) and a.seconds < time.monotonic() - begin - 3.0


@BARRIERS
def test_it_is_not_halted_before_it_is_bound_to_its_caller(tmp_path, monkeypatch):
    """Memory is short from the first moment, and the program needs three seconds to load: no halt before "ready"."""
    (tmp_path / "small.py").write_text("n = 0\nfor i in range(40_000_000): n += i\nprint(n)\n" + SMALL % 10**11)
    at = []
    kill = os.kill
    monkeypatch.setattr(G.os, "kill", lambda pid, sig: (at.append((sig, G._filters(pid))), kill(pid, sig)))
    monkeypatch.setattr(G, "_available_mb", lambda: 900)
    with pytest.raises(G.GuardFailed, match="halted for more than"):
        G.call("compile_plan", [b"{}"], G.Program("small", G.pinned(["small.py"], tmp_path), disk=True), G.Limits(60, 300), pause=G.Pause(1000, 2000, 100, 1.0))
    assert at == [(signal.SIGSTOP, 2), (signal.SIGKILL, 2)]                   # halted once, with both filters up, so past "ready"; then ended


@BARRIERS
@pytest.mark.parametrize("mb, longest, says", [(900, 2.0, "halted for more than 2 s"), (50, 60.0, "only 50 MB were left")])
def test_too_long_or_far_too_little_ends_it(tmp_path, monkeypatch, mb, longest, says):
    monkeypatch.setattr(G, "_available_mb", lambda: mb)
    with pytest.raises(G.GuardFailed, match=says) as e:
        G.call("compile_plan", [b"{}"], small(tmp_path, 10**10), G.Limits(60, 300), pause=G.Pause(1000, 2000, 100, longest))
    assert e.value.kind == "memory"


@BARRIERS
def test_without_a_pause_nobody_looks_at_the_memory(tmp_path, monkeypatch):
    monkeypatch.setattr(G, "_available_mb", lambda: pytest.fail("asked"))
    a = G.call("compile_plan", [b"{}"], small(tmp_path, 1000), G.Limits(20, 300))
    assert a.pauses == 0 and a.halted == 0


@BARRIERS
def test_a_halted_process_ends_with_its_caller(tmp_path):
    """P-229: nothing may be left without an owner, also not a halted process."""
    small(tmp_path, 10**11)
    code = ("import sys, g6_guard as G\nfrom pathlib import Path\nd = Path(sys.argv[1])\nG._available_mb = lambda: 900\nprint('begun', flush=True)\n"
            "G.call('compile_plan', [b'{}'], G.Program('small', G.pinned(['small.py'], d), disk=True), G.Limits(60, 300), pause=G.Pause(1000, 2000, 100, 60))\n")
    p = subprocess.Popen([sys.executable, "-B", "-c", code, str(tmp_path)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=ONE.HERE)
    child = None
    try:
        assert p.stdout.readline() == b"begun\n"
        end = time.monotonic() + 15
        while child is None or states(child) != "T":
            assert time.monotonic() < end and p.poll() is None
            got = Path(f"/proc/{p.pid}/task/{p.pid}/children").read_text().split()
            child = int(got[0]) if got else None
            time.sleep(0.02)
        p.kill()
        p.communicate(timeout=5)
        end = time.monotonic() + 2
        while Path(f"/proc/{child}").exists() and states(child) not in "ZX":
            assert time.monotonic() < end, "the halted process has outlived its caller"
            time.sleep(0.02)
    finally:
        if p.poll() is None:
            p.kill()
        if child and Path(f"/proc/{child}").exists():
            try:
                os.kill(child, signal.SIGKILL)
            except OSError:
                pass


# ---- the stored plan stays outside ----------------------------------------------------------------------------------------------------------------------------------------------------------
def test_the_input_holds_no_number_of_the_stored_operations_and_the_search_would_see_one():
    raw = ONE.planning_result(STORED)
    assert ONE.told(raw, STORED, {}) == [] and G.input_problems("compile_plan", [raw]) == [] and len(raw) < 6000 < len(FILE.read_bytes())
    d = json.loads(raw)
    one = next(x for x in ONE.numbers(STORED["ops"]) if len(repr(x)) > 14)
    d["result"]["plan"]["cost"] = [one]
    assert ONE.told(json.dumps(d).encode(), STORED, {}) == ["1 numbers of the stored operations stand in the input"]
    assert ONE.told(raw, STORED, {"x.json": ("", ONE.PLANS[ONE.RUN_A])}) and ONE.told(raw, STORED, {"a/compiled/b.json": ("", "0")}) and ONE.told(raw, {**STORED, "ops": []}, {})
    import g6_compile as GC
    p = GC.read_reading_plan(raw)                                                                                                                 # the compiler's own check of its input takes it
    assert p["solution"] == STORED["meta"]["moves"] and p["steps"] == STORED["steps"]


def test_the_switch_is_on_in_the_start_file_only():
    assert "READING_COMPILE_ENABLED = False" in (ONE.HERE / "g6_compile.py").read_text(encoding="utf-8")
    text = (ONE.REPO / ONE.START_FILE).read_text(encoding="utf-8")
    assert "G.READING_COMPILE_ENABLED = True" in text and "return I.prepare()" in text
    users = [f.name for f in ONE.HERE.glob("g6_*.py") if "g6_compile_one_inside" in f.read_text(encoding="utf-8")]
    assert sorted(users) == ["g6_compile_long_inside.py", "g6_compile_one.py"]                                                                      # the two programs that may turn it on, and no third one (review A1)


# ---- before the run ----------------------------------------------------------------------------------------------------------------------------------------------------------------------
@MODEL
def test_the_dry_run_with_the_real_files_starts_nothing(monkeypatch, capsys):
    monkeypatch.setattr(ONE.GU, "call", lambda *a, **k: pytest.fail("a guarded process was started"))
    monkeypatch.setattr(ONE, "windows_free_mb", lambda: 9000)
    monkeypatch.setattr(ONE, "IDLE_S", 0.2)
    assert ONE.main(["--model", str(CHECKOUT)]) == ONE.DRY == 45              # not the code of SAME (review C5)
    out = capsys.readouterr().out
    assert "DRY RUN: nothing was compiled" in out and "--approval P-NNN is needed" in out and "holds no number" in out
    p, raw, d, files = ONE.ready(CHECKOUT, ONE.RUN_A)
    assert p.module == "g6_compile_one_inside" and p.disk and set(files) - set(CS.program(d, CHECKOUT).files) == {ONE.START_FILE} and not [n for n in files if "compiled" in n]
    for seed in ONE.PLANS:                                                    # all ten stored plans are there and give an input
        ONE.ready(CHECKOUT, seed)


@pytest.fixture
def desk(tmp_path, monkeypatch):
    """Everything fits, and a run is only noted down."""
    log, ran = {"text": "| P-999 | **run A: seq_528164** | **APPROVED (USER DECISION 2026-12-26)** |\n"}, []
    answers = {"rev-parse": "a" * 40, "status": "", "branch": "  origin/g6-offline-tools\n", "ls-files": "x"}
    monkeypatch.setattr(ONE, "git", lambda *a: log["text"] if a[0] == "show" else answers[a[0]])
    monkeypatch.setattr(ONE, "ready", lambda m, s: (None, b"{}", D, {"a": ("a", "b")}))
    monkeypatch.setattr(CS, "rehearse", lambda d, f: ([], {}))
    monkeypatch.setattr(CS, "busy", lambda: None)
    monkeypatch.setattr(ONE, "windows_free_mb", lambda: 9000)
    monkeypatch.setattr(ONE, "RESULTS", tmp_path)
    monkeypatch.setattr(ONE, "window", lambda: True)
    monkeypatch.setattr(ONE, "idle_shares", lambda s: {0: 0.2, 5: 0.95})
    monkeypatch.setattr(ONE, "give_processor", lambda n: ran.append(f"processor {n}"))
    monkeypatch.setattr(ONE, "run", lambda *a: ran.append(a[3]) or 0)
    return log, answers, ran, tmp_path


def ask(*more):
    return ONE.main(["--model", "/nowhere", "--run", *more])


def test_a_run_needs_a_yes_that_names_the_plan(desk, capsys):
    log, _, ran, _ = desk
    assert ask() == 43 and ask("--approval", "yes") == 43 and ask("--approval", "P-998") == 43 and ran == []
    yes = log["text"]
    for bad in (yes.replace("seq_528164", "a plan"), yes.replace("APPROVED (USER DECISION 2026-12-26)", "PROPOSAL, not approved"), yes.replace("APPROVED (USER", "NOT APPROVED (USER"), yes + yes):
        log["text"] = bad
        assert ask("--approval", "P-999") == 43 and ran == []
    log["text"] = yes
    assert ask("--approval", "P-999") == 0 and ran == ["processor 5", 528164]


def test_other_reasons_to_refuse(desk, monkeypatch, capsys):
    _, answers, ran, _ = desk
    for change, says in ((("status", " M x.py"), "are changed"), (("branch", ""), "not on the server"), (("ls-files", ""), "is not in git")):
        keep = answers[change[0]]
        answers[change[0]] = change[1]
        assert ask("--approval", "P-999") == 43 and says in capsys.readouterr().out
        answers[change[0]] = keep
    for free in (None, 4999):
        monkeypatch.setattr(ONE, "windows_free_mb", lambda free=free: free)
        assert ask("--approval", "P-999") == 43 and "Windows has" in capsys.readouterr().out
    monkeypatch.setattr(ONE, "windows_free_mb", lambda: 9000)
    monkeypatch.setattr(ONE, "idle_shares", lambda s: {0: 0.2, 5: 0.6})
    assert ask("--approval", "P-999") == 43 and "all processors are busy: the best one, 5" in capsys.readouterr().out
    monkeypatch.setattr(ONE, "idle_shares", lambda s: {0: 0.2, 5: 0.95})
    monkeypatch.setattr(ONE, "window", lambda: False)
    assert ask("--approval", "P-999") == 43 and "needs a window of its own" in capsys.readouterr().out
    monkeypatch.setattr(ONE, "window", lambda: True)
    monkeypatch.setattr(CS, "busy", lambda: "another simulation of this project runs (process 1)")
    assert ask("--approval", "P-999") == 43 and ran == []


def test_one_try_for_each_plan_and_yes_and_the_others_wait_for_run_A(desk, monkeypatch, capsys):
    log, _, ran, d = desk
    f = d / "g6_compile_one_528164_1.json"
    for r, code in (({"exit_code": 43, "approval": "P-999"}, 0), ({"exit_code": 42, "approval": "P-999"}, 43), ({"result": "BEGUN, NO END", "approval": "P-999"}, 43), ({"exit_code": 41, "approval": "P-998"}, 0)):
        f.write_text(json.dumps(r))
        assert ask("--approval", "P-999") == code, r
    f.write_text("{")                                                          # a torn file is a try
    assert ask("--approval", "P-999") == 43
    log["text"] = log["text"].replace("seq_528164", "seq_528165")
    f.write_text(json.dumps({"exit_code": 41}))
    assert ask("--approval", "P-999", "--plan", "528165") == 43 and "run A" in capsys.readouterr().out
    same = {"exit_code": 0, "inside_sha256": G.CHILD_SHA256, "list_sha256": G.sha256(CS.LIST), "approval": "P-900"}
    f.write_text(json.dumps({**same, "list_sha256": "0"}))
    assert ask("--approval", "P-999", "--plan", "528165") == 43
    f.write_text(json.dumps(same))
    ran.clear()
    assert ask("--approval", "P-999", "--plan", "528165") == 0 and ran == ["processor 5", 528165]


RUN_A_START_FILE = "ef0a10296e33fc632339f688739d9d4722e821b9dc6b0afd5f7edbc27cfc74dc"      # g6_compile_one_inside.py in cd592e40, the commit of run A; its result does not name this file


def test_run_A_still_counts_because_its_process_would_load_the_same_bytes():
    """If this fails, something that the guarded compiler loads, or the guard itself, was changed: then run A is to be made again (a question to the user), and not this test to be changed.
    It happened on 2026-12-31: a function for the judge was added to d49_readonly.py, which is on the list (D69, REVIEW_WHOLE_PATH_2027-01-01.md)."""
    a = json.loads((ONE.HERE / "results/g6_compile_one_528164_20261226T084949Z.json").read_text(encoding="utf-8"))
    assert a["result"] == "SAME" and a["commit"].startswith("cd592e40")
    assert (a["list_sha256"], a["inside_sha256"], a["guard_sha256"]) == (G.sha256(CS.LIST), G.CHILD_SHA256, G.sha256(Path(G.__file__)))
    d = json.loads(CS.LIST.read_text(encoding="utf-8"))
    for n, h in {**d["files"], ONE.START_FILE: RUN_A_START_FILE}.items():
        assert G.sha256(CS.INSTEAD if n == CS.GENERATOR else ONE.REPO / n) == h, n
    assert ONE.run_a_problems(528163) == []


def test_what_only_the_judge_needs_is_not_in_a_file_of_the_compiler():
    import g6_verdict as V
    files = json.loads(CS.LIST.read_text(encoding="utf-8"))["files"]
    assert V.AIM_CHECK_PATH.is_file() and V.AIM_CHECK_PATH.relative_to(ONE.REPO).as_posix() not in files and "experiments/D49_g6_offline/g6_verdict.py" not in files
    assert [n for n in files if n.endswith(".py") and "aim_check" in (ONE.REPO / n).read_text(encoding="utf-8")] == []


def test_the_comparison_by_hand():
    a = {"meta": {"moves": "R", "allowed": "k", "seed": 1}, "ops": [{"x": 1.0, "y": [1, 2.5, None]}], "fail": None}
    assert ONE.compare(a, {**copy.deepcopy(a), "g6": {}, "meta": {"moves": "R", "allowed": "k"}})["same"]
    b = copy.deepcopy(a)
    b["ops"][0]["y"][1], b["ops"][0]["x"] = 2.75, 1
    c = ONE.compare(a, b)
    assert not c["same"] and c["places_that_differ"] == {"ops": 2} and c["largest_difference"] == 0.25 and c["decisions_differ"] == 1 and c["first_places"][0] == ["ops[0].x", 1.0, 1, None]


def test_every_value_of_the_stored_plan_is_compared():
    """Taken over from the review 3108b781: each value is changed once, by the smallest step or the kind of number, and every change is seen."""
    import math

    def places(x, at=()):
        if isinstance(x, (dict, list)):
            for k in x if isinstance(x, dict) else range(len(x)):
                yield from places(x[k], (*at, k))
        else:
            yield at
    m, n = copy.deepcopy(STORED), 0
    for at in list(places({k: v for k, v in STORED.items() if k != "meta"})):
        a, b = STORED, m
        for i, k in enumerate(at[:-1]):
            a, b = a[k], b[k]
            if i == (1 if at[0] == "ops" else 0):
                part = (a, b)                                                 # the operation or field it lies in; the walk through the others is the same
        old = b[at[-1]]
        b[at[-1]] = {float: lambda: math.nextafter(old, 9e9), int: lambda: float(old), bool: lambda: int(old), str: lambda: old + " ", type(None): lambda: False}[type(old)]()
        assert len(ONE.differences(*part)) == 1 if len(at) > 1 else not ONE.compare(STORED, m)["same"], at
        b[at[-1]], n = old, n + 1
    assert n == 4803 and ONE.compare(STORED, m)["same"]


# ---- the processor --------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def test_the_idlest_processor_is_chosen_and_its_neighbour_counts(monkeypatch, tmp_path):
    monkeypatch.setattr(ONE, "neighbour", lambda n: {n ^ 1})
    assert ONE.best_processor({0: 0.1, 1: 0.9, 2: 0.92, 3: 0.95}) == (2, 0.92)          # 1 to 3 are nearly equal; the neighbour of 1 is busy
    assert ONE.best_processor({0: 1.0, 1: 1.0}) == (0, 1.0) and ONE.best_processor({4: 0.3}) == (4, 0.3)
    shares = ONE.idle_shares(0.3)
    assert set(shares) == os.sched_getaffinity(0) and all(0 <= v <= 1 for v in shares.values())


@BARRIERS
def test_the_guarded_process_gets_the_chosen_processor_and_no_other(tmp_path):
    """Without a change of the guard: it takes the lowest one that its caller may use. A process of its own, so that this one keeps its processors."""
    code = ("import sys, g6_guard as G, g6_compile_one as ONE, os\nfrom pathlib import Path\nd, n = Path(sys.argv[1]), int(sys.argv[2])\nONE.give_processor(n)\n"
            "seen, real = set(), G._peak_mb\ndef look(pid):\n    t = Path(f'/proc/{pid}/status').read_text() if Path(f'/proc/{pid}/status').exists() else ''\n"
            "    if G._filters(pid) == 2: seen.add(t.split('Cpus_allowed_list:')[1].split()[0])\n    return real(pid)\nG._peak_mb = look\n"
            "G.call('compile_plan', [b'{}'], G.Program('small', G.pinned(['small.py'], d), disk=True), G.Limits(60, 300))\nprint(seen, min(os.sched_getaffinity(0)))\n")
    small(tmp_path, 10_000_000)
    for n in (sorted(os.sched_getaffinity(0))[0], sorted(os.sched_getaffinity(0))[-1]):
        p = subprocess.run([sys.executable, "-B", "-c", code, str(tmp_path), str(n)], cwd=ONE.HERE, capture_output=True, text=True, timeout=60, env={**os.environ, "PYTHONPATH": str(ONE.REPO / "src")})
        assert p.stdout.strip() == f"{{'{n}'}} {n}", p.stderr[-500:]


def test_the_start_script_asks_for_one_run_with_the_given_yes():
    text = (ONE.HERE / "g6_run_a_window.sh").read_text(encoding="utf-8")
    assert text.count("--run") == 1 and '--approval "$1"' in text and '--plan "${2:-528164}"' in text and "setsid" not in text and "nohup" not in text and "&\n" not in text and "\r" not in text


# ---- before run B: nothing finished may be lost (review ef438732) ---------------------------------------------------------------------------------------------------------------------------
@BARRIERS
@pytest.mark.parametrize("refusals, plan_there, note", [(0, True, None), (2, True, "written at a later try"), (99, False, "could not be written (OSError)")])
def test_a_disk_that_refuses_the_plan_does_not_cost_the_comparison(go, monkeypatch, refusals, plan_there, note):
    real, n = os.replace, [0]

    def refuse(old, new):
        if Path(new).parent.name == "raw":
            n[0] += 1
            if n[0] <= refusals:
                raise OSError(28, "No space left on device")
        return real(old, new)
    monkeypatch.setattr(ONE.os, "replace", refuse)
    monkeypatch.setattr(ONE.time, "sleep", lambda s, _s=time.sleep: _s(min(s, 0.05)))
    code, r, keep = go()
    assert code == 0 and r["result"] == "SAME" and r.get("kept_plan") == note and keep.is_file() is plan_there
    if plan_there:
        assert ONE.hashlib.sha256(keep.read_bytes()).hexdigest() == r["made_plan_sha256"]


def test_a_result_that_cannot_be_written_stands_on_the_screen(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(ONE, "write_down", lambda path, text, tries=1, wait_s=0: "OSError" if path.name == "out.json" else None)
    monkeypatch.setattr(ONE.GU, "call", lambda *a, **k: (_ for _ in ()).throw(G.GuardFailed("time", "more than 3600 s")))
    p = G.Program("toy", {}, disk=True)
    assert ONE.run(p, b"{}", D, ONE.RUN_A, tmp_path, {"approval": "P-999"}, tmp_path / "out.json", tmp_path / "raw/x.json") == 42
    out = capsys.readouterr().out
    assert "COULD NOT BE WRITTEN" in out and '"NOT FINISHED"' in out


@BARRIERS
def test_a_kept_plan_is_compared_afterwards_without_a_compile(go, tmp_path, monkeypatch, capsys):
    code, r, keep = go()
    raw, res = tmp_path / "raw", tmp_path / "res"
    res.mkdir()
    name = "528164_20261226T000000Z.json"
    keep.rename(raw / name)
    begun = {**{k: r[k] for k in ("begun", "approval", "input_sha256", "list_sha256", "inside_sha256")}, "result": "BEGUN, NO END"}
    (res / f"g6_compile_one_{name}").write_text(json.dumps(begun))
    monkeypatch.setattr(ONE, "RAW", raw)
    monkeypatch.setattr(ONE, "RESULTS", res)
    monkeypatch.setattr(ONE.GU, "call", lambda *a, **k: pytest.fail("compiled again"))
    assert ONE.tried_before(ONE.RUN_A, "P-999", True) == [f"g6_compile_one_{name} was cut off after its plan was finished: compare the kept plan (--kept), no new compile"]
    ask = lambda: ONE.compare_kept(name, ONE.planning_result(STORED), D, {}, ONE.RUN_A, tmp_path / "checkout")  # noqa: E731
    assert ask() == 0
    made = json.loads((res / f"g6_compile_one_{name[:-5]}_compared.json").read_text())
    assert made["result"] == "SAME" and made["approval"] == "P-999" and "nothing was compiled" in made["what"]
    assert ONE.tried_before(ONE.RUN_A, "P-999", True) == [f"a try with this approval was made already: g6_compile_one_{name[:-5]}_compared.json"]
    plan = json.loads((raw / name).read_text())
    plan["ops"].pop()
    (raw / name).write_text(json.dumps(plan))
    assert ask() == 41
    (res / f"g6_compile_one_{name}").write_text(json.dumps({**begun, "input_sha256": "0"}))
    with pytest.raises(ONE.Refused, match="another input"):
        ask()


def test_only_a_try_that_was_cut_off_may_begin_again_and_only_if_the_row_says_so(desk, monkeypatch):
    log, _, ran, d = desk
    monkeypatch.setattr(ONE, "RAW", d / "raw")
    monkeypatch.setattr(ONE, "run_a_problems", lambda s: [])
    row = "| P-999 | **run B: seq_528163, seq_528170; a plan that was cut off %s** | **APPROVED (USER DECISION 2026-12-26)** |\n"
    files = [d / f"g6_compile_one_528163_{i}.json" for i in range(3)]
    cut = [{"approval": "P-999", "result": "BEGUN, NO END"}, {"approval": "P-999", "exit_code": 42, "kind": "stopped"}, {"approval": "P-999", "result": "BEGUN, NO END"}]
    go_b = lambda plan="528163": ask("--approval", "P-999", "--plan", plan)  # noqa: E731
    files[0].write_text(json.dumps(cut[0]))
    log["text"] = row % "is lost"
    assert go_b() == 43 and go_b("528170") == 0
    log["text"] = row % ONE.AGAIN
    assert go_b() == 0
    files[1].write_text(json.dumps(cut[1]))
    assert go_b() == 0
    files[2].write_text(json.dumps(cut[2]))
    assert go_b() == 43                                                       # three times at most
    files[2].unlink()
    files[1].write_text(json.dumps({"approval": "P-999", "exit_code": 42, "kind": "time"}))
    assert go_b() == 43                                                       # a limit of its own is an outcome, not a cut
    log["text"] = row.replace("seq_528163", "seq_528164") % ONE.AGAIN
    (d / "g6_compile_one_528164_0.json").write_text(json.dumps(cut[0]))
    assert ask("--approval", "P-999") == 43                                   # run A had one try, whatever a row says
    assert ONE.approval_problems("P-999", 52816) == ["P-999 does not name seq_52816"]


def test_a_torn_kept_plan_does_not_block_its_plan_and_a_changed_one_is_not_taken(desk, monkeypatch):
    """Review 00312fa5, A4 and A5."""
    log, _, ran, d = desk
    monkeypatch.setattr(ONE, "RAW", d / "raw")
    name, begun = "528163_1.json", {"approval": "P-999", "result": "BEGUN, NO END", "input_sha256": ONE.hashlib.sha256(b"x").hexdigest()}
    old = d / f"g6_compile_one_{name}"
    old.write_text(json.dumps(begun))
    (d / "raw").mkdir()
    (d / "raw" / name).write_text('{"ops": [')
    assert ONE.tried_before(528163, "P-999", True) == []                      # it may begin again
    keep = lambda: ONE.compare_kept(name, b"x", D, {}, 528163, d)  # noqa: E731
    with pytest.raises(ONE.Refused, match="torn"):
        keep()
    (d / "raw" / name).write_text("{}")
    assert "no new compile" in ONE.tried_before(528163, "P-999", True)[0]
    old.write_text(json.dumps({**begun, "made_plan_sha256": "0" * 64}))
    with pytest.raises(ONE.Refused, match="checksum"):
        keep()
    assert ONE.tried_before(528163, "P-999", True) == []


def test_a_file_is_whole_or_not_there(tmp_path, monkeypatch):
    f = tmp_path / "a.json"
    f.write_text("old")
    monkeypatch.setattr(ONE.os, "replace", lambda a, b: (_ for _ in ()).throw(OSError(5, "off")))
    assert ONE.write_down(f, "new" * 1000) == "OSError" and f.read_text() == "old"
    monkeypatch.undo()
    assert ONE.write_down(f, "new") is None and f.read_text() == "new" and [p.name for p in tmp_path.iterdir()] == ["a.json"]


@BARRIERS
def test_after_a_hard_end_the_checksum_of_the_kept_plan_is_written_down(go, tmp_path, monkeypatch):
    class Off(BaseException):
        pass

    def off(*a):
        raise Off
    monkeypatch.setattr(ONE, "judge", off)                                    # the computer goes off between the kept plan and the comparison
    with pytest.raises(Off):
        go()
    r = json.loads((tmp_path / "out0.json").read_text())
    assert r["result"] == "BEGUN, NO END" and ONE.kept_well(tmp_path / "raw/0.json", r["made_plan_sha256"])


@BARRIERS
def test_a_signal_while_the_finished_plan_is_written_does_not_lose_it(go, monkeypatch):
    """Review 8a0f205d, N3: a closed window in that moment; the plan is written once more from memory."""
    real, n = os.replace, [0]

    def replace(a, b):
        n[0] += 1
        if n[0] == 1:
            os.kill(os.getpid(), signal.SIGHUP)                               # the real signal, in the middle of the writing
        return real(a, b)
    monkeypatch.setattr(ONE.os, "replace", replace)
    code, r, keep = go()
    assert code == 42 and r["kind"] == "stopped" and r["kept_plan"] == "written at a later try" and ONE.kept_well(keep, r["made_plan_sha256"])


def test_other_programs_of_this_project_stand_in_the_way(desk, monkeypatch, capsys):
    log, _, ran, _ = desk
    monkeypatch.setattr(ONE, "other_programs", lambda: ["another program of this project runs: aim3_launch.py (process 7)"])
    assert ask("--approval", "P-999") == 43 and "aim3_launch.py" in capsys.readouterr().out and ran == []
