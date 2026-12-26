"""The program for the two long plans (g6_compile_long.py), with stand-ins for compiler, planner, MuJoCo and both gap programs. Nothing is compiled or measured. Where a genuine plan is needed, a stored one of
round 3 with six turns takes the place of the long one."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import copy  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import signal  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

import g6_compile_long as L  # noqa: E402

ONE, CS, G = L.ONE, L.CS, L.GU
CHECKOUT = Path("/mnt/c/dev/Rubiknetic")
MODEL = pytest.mark.skipif(not (CHECKOUT / f"{CS.MODEL}.xml").is_file(), reason="the robot model is not on this machine")
STORED = json.loads((L.REPO / ONE.STORED.format(528164)).read_text(encoding="utf-8"))
SPEC = {k: STORED[k] for k in ("meta", "steps", "plan_cost", "unrun_edges")}
RAW = L.planning_result(SPEC)
SAME_CLEAN = lambda t: t  # noqa: E731


@pytest.fixture(autouse=True)
def alone(tmp_path, monkeypatch):
    """No lock of a real window is asked for, and what else runs on this machine does not matter here (test_d49_one_window.py)."""
    monkeypatch.setattr(ONE, "LOCKS", tmp_path)
    monkeypatch.setattr(ONE, "other_programs", lambda: [])


def made(**change) -> dict:
    """What the guarded compiler would hand out for this input."""
    d = json.loads(RAW)
    out = {**copy.deepcopy(STORED), "meta": {"moves": STORED["meta"]["moves"], "allowed": STORED["meta"]["allowed"]}}
    out["g6"] = {"status": "NOT_CHECKED", "reading_sha256": d["reading_sha256"], "plan_result_sha256": hashlib.sha256(RAW).hexdigest(), "search_limit_reached": False}
    out.update(copy.deepcopy(change))
    if out["fail"] is not None:
        out["g6"]["status"] = "COMPILE_FAILED"
    return out


# ---- the two draws ------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def test_the_two_draws_are_those_of_s1_and_are_used_up_for_development():
    import g6_compile as GC
    import seed_audit as SA
    text = (L.HERE / "s1_compile.sh").read_text(encoding="utf-8")
    for draw, turns, ops in ((880021, 19, 95), (880020, 20, 104)):
        assert f"spec_{draw}.json {L.PLANS[draw]}" in text
        s = L.spec_of(draw)
        assert len(s["meta"]["moves"].split()) == turns and len(s["steps"]) == ops and "never to be reused as a G6 trial draw" in s["g6"]["label"]
        assert any(e.lo <= draw <= e.hi and e.space == "draw" and e.status == "used" for e in SA.REGISTRY) and not any(e.lo <= draw <= e.hi and e.status == "reserved" for e in SA.REGISTRY)
        p = GC.read_reading_plan(L.planning_result(s))                         # the compiler's own check of its input takes it, 20 turns included
        assert p["solution"] == s["meta"]["moves"] and p["steps"] == s["steps"] and p["reading_sha256"] == L.NOBODY
    assert set(L.PLANS) == {880020, 880021} and L.SEQUENCE[0] == "compile-880021"


def test_a_changed_spec_is_refused(monkeypatch):
    monkeypatch.setitem(L.PLANS, 880021, "0" * 64)
    with pytest.raises(ONE.Refused, match="not the file fixed"):
        L.spec_of(880021)


# ---- what an answer means ----------------------------------------------------------------------------------------------------------------------------------------------------------------
def test_a_good_plan_is_compiled(monkeypatch):
    said = {}
    assert L.judge_compile(said, made(), RAW, SPEC) == 0 and said["check_outside"] == "COMPILED" and said["whole"] is True and said["operations"] == 25 and said["choices"]["in_all"] > 5


@pytest.mark.parametrize("fail, search, limit, reason", [
    ({"step": 70, "kind": "carry", "why": "no IK"}, {"expansions": 112, "dead_ends": 40}, False, "no way"), ({"step": 70, "kind": "carry", "why": "no IK"}, {"expansions": 400, "dead_ends": 300}, True, "limit"),
    ({"step": None, "op": 61, "kind": "continuity", "why": "op 61 ... differ by 6.28 rad on J3"}, {"expansions": 99, "dead_ends": 3}, False, "jump")])
def test_no_plan_is_an_answer_with_a_reason(fail, search, limit, reason):
    m, said = made(fail=fail, search=search), {}
    m["g6"]["search_limit_reached"] = limit
    assert L.judge_compile(said, m, RAW, SPEC) == L.NO_PLAN == 51 and said["no_plan"]["reason"] == reason and said["no_plan"]["compiler_says"]["why"] == fail["why"] and said["no_plan"]["search"] == search


@pytest.mark.parametrize("wrong", [{"carry_stand_gate_mm": None}, {"carry_stand_gate_mm": 5.0}])
def test_a_static_check_that_contradicts_the_compiler_is_no_missing_plan(wrong):
    """Review 00312fa5, B5: a wrong setting of ours read "NO PLAN"."""
    said = {}
    assert L.judge_compile(said, made(**wrong), RAW, SPEC) == L.DISAGREE == 53 and "no_plan" not in said and "carry_stand_gate_mm" in str(said["static_check_says"])


def test_a_plan_that_is_not_whole_is_our_error():
    said = {}
    assert L.judge_compile(said, made(), RAW, {**SPEC, "steps": SPEC["steps"] + SPEC["steps"][:1]}) == 44 and "not one operation for each step" in said["whole"]


def test_outside_is_compared_to_the_last_digit():
    assert L.judge_outside({}, copy.deepcopy(STORED), made()) == 0
    m = made()
    m["ops"][0]["plan"]["chosen"]["clear_m"] += 1e-12
    said = {}
    assert L.judge_outside(said, copy.deepcopy(STORED), m) == 41 and said["comparison"]["places_that_differ"] == {"ops": 1}
    failed = {"fail": {"step": 3, "kind": "carry", "why": "x"}}
    assert L.judge_outside({}, {**copy.deepcopy(STORED), **failed}, made(**failed)) == 0                      # two plans that fail in the same way are the same as well


@pytest.mark.parametrize("state, complete, code", [("OK", True, 0), ("BELOW", True, 0), ("NEAR", True, 52), ("TOUCHES", True, 52), ("NOT_MEASURED", True, 54), ("OK", False, 54)])
def test_what_the_gap_check_says_decides(state, complete, code):
    ours = {"complete": complete, "plans": {"x": {"state": state, "paths": 300, "least": None, "touches": [], "near": [], "below": [], "not_measured": [], "rows": [1]}}}
    said = {}
    assert L.judge_gaps(said, ours) == code and said["gap_check"]["state"] == state and "rows" not in said["gap_check"]


# ---- one step -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def step(tmp_path, work, judge=lambda s, a: 0, name="compile-880021", clean=SAME_CLEAN):
    out, keep = tmp_path / "out.json", tmp_path / "raw/kept.json"
    code = L.attempt(name, {"approval": "P-999"}, out, keep, work, judge, clean)
    return code, json.loads(out.read_text()), keep


def test_a_step_writes_its_result_whatever_happens(tmp_path, monkeypatch, capsys):
    def raising(e):
        def work(tell):
            assert json.loads((tmp_path / "out.json").read_text())["result"] == "BEGUN, NO END"                # the trace of the try is there before the work begins
            raise e
        return work
    monkeypatch.setattr(ONE.time, "sleep", lambda s: None)
    code, r, keep = step(tmp_path, lambda tell: ({"a": 1}, {"seconds": 5.0, "peak_mb": 600}))
    assert code == 0 and r["result"] == "COMPILED" and r["kept"] == {"file": "kept.json", "sha256": hashlib.sha256(keep.read_bytes()).hexdigest()} and r["peak_mb"] == 600
    for e, code, word in ((G.GuardFailed("time", "x"), 42, "NOT FINISHED"), (G.GuardFailed("memory", "x"), 42, "NOT FINISHED"), (G.GuardFailed("barrier", "SIGKILL: ended"), 42, "NOT FINISHED"), (G.GuardFailed("barrier", "SIGSYS: x"), 44, "PROGRAM ERROR"),
                          (ONE.Stopped("SIGHUP"), 42, "NOT FINISHED"), (KeyboardInterrupt(), 42, "NOT FINISHED"), (ValueError("x"), 44, "PROGRAM ERROR")):
        (tmp_path / "out.json").unlink()
        got, r, _ = step(tmp_path, raising(e))
        assert got == code and r["result"] == word and r["exit_code"] == code, r
    (tmp_path / "out.json").unlink()
    code, r, keep = step(tmp_path, lambda tell: ({"a": 2}, {}), lambda s, a: 1 / 0)                              # an error in our own check: the answer is kept
    assert code == 44 and json.loads(keep.read_text()) == {"a": 2} and r["kept"]["sha256"]
    with pytest.raises(FileExistsError):
        step(tmp_path, lambda tell: ({}, {}))


def test_the_disk_and_the_minutes(tmp_path, monkeypatch, capsys):
    real, n = os.replace, [0]

    def refuse(old, new):
        n[0] += Path(new).name == "kept.json"
        if Path(new).name == "kept.json" and n[0] < 3:
            raise OSError(28, "full")
        return real(old, new)
    monkeypatch.setattr(ONE.os, "replace", refuse)
    monkeypatch.setattr(ONE.time, "sleep", lambda s: None)

    def work(tell):
        tell(60.0, 540.0, False), tell(120.0, 541.0, True)
        return {"a": 1}, {}
    code, r, keep = step(tmp_path, work)
    log = keep.with_suffix(".log").read_text().splitlines()
    assert code == 0 and r["kept"]["written"] == "at a later try" and keep.is_file() and r["peak_mb"] == 541 and len(log) == 2 and "compile-880021, 1 min" in log[0] and "halted: memory is short" in log[1]


# ---- the ordinary process outside ------------------------------------------------------------------------------------------------------------------------------------------------------------
def py(text: str) -> list:
    return [sys.executable, "-B", "-c", text]


def test_the_ordinary_process_has_limits_and_a_reason(tmp_path, monkeypatch):
    r = L.child(py("import os; print('one'); print('last', os.environ.get('OMP_NUM_THREADS'), 'HOME' in os.environ)"), lambda *a: None, G.Limits(20, 300))
    assert r["code"] == 0 and r["last_line"] == "last 1 False" and r["halts"] == 0
    r = L.child(py("import shutil; print(shutil.which('git'), __import__('os').environ['PATH'])"), lambda *a: None, G.Limits(20, 300))
    assert r["last_line"].endswith(os.environ["PATH"])                       # gap_check.py finds git.exe as it does from a shell
    r = L.child(py("raise RuntimeError('the reason')"), lambda *a: None, G.Limits(20, 300))
    assert r["code"] == 1 and r["last_line"] == "RuntimeError: the reason"
    with pytest.raises(G.GuardFailed, match="more than 2 s, outside the guard"):
        L.child(py("while True: pass"), lambda *a: None, G.Limits(2, 300))
    with pytest.raises(G.GuardFailed, match="more than 100 MB"):
        L.child(py("x = bytearray(200 << 20)\nfor i in range(0, len(x), 4096): x[i] = 1\nwhile True: pass"), lambda *a: None, G.Limits(20, 100))
    for number, error, says in ((15, ONE.Stopped, "SIGTERM"), (1, ONE.Stopped, "SIGHUP"), (9, ONE.Stopped, "SIGKILL"), (11, RuntimeError, "crashed with signal 11"), (6, RuntimeError, "crashed with signal 6")):
        with pytest.raises(error, match=says):                                # a crash is our error, not somebody's wish (review B6)
            L.child(py(f"import os; os.kill(os.getpid(), {number})"), lambda *a: None, G.Limits(20, 300))
    f = tmp_path / "pid"
    with pytest.raises(G.GuardFailed):                                        # what it started itself ends too
        L.child(py(f"import subprocess, time; p = subprocess.Popen(['sleep', '30']); open({str(f)!r}, 'w').write(str(p.pid)); time.sleep(60)"), lambda *a: None, G.Limits(1.5, 300))
    time.sleep(0.2)
    assert not Path(f"/proc/{f.read_text()}").exists() or "State:\tZ" in Path(f"/proc/{f.read_text()}/status").read_text()
    begin = time.monotonic()
    monkeypatch.setattr(G, "_available_mb", lambda: 2000 if 1.0 < time.monotonic() - begin < 3.0 else 9000)
    r = L.child(py("n = 0\nfor i in range(60_000_000): n += i\nprint(n)"), lambda *a: None, G.Limits(60, 300))
    assert r["halts"] == 1 and r["halted_s"] > 1.0 and r["last_line"] == str(sum(range(60_000_000)))


def test_the_ordinary_process_ends_with_its_caller(tmp_path):
    code = ("import sys\nsys.modules['mujoco'] = None\nimport g6_compile_long as L\nprint('begun', flush=True)\nL.child([sys.executable, '-B', '-c', 'import time; time.sleep(60)'], lambda *a: None, L.GU.Limits(50, 300))\n")
    p = subprocess.Popen(py(code), cwd=L.HERE, stdout=subprocess.PIPE, env={**os.environ, "PYTHONPATH": str(L.REPO / "src")})
    child = None
    try:
        assert p.stdout.readline() == b"begun\n"
        end = time.monotonic() + 10
        while child is None:
            assert time.monotonic() < end
            got = Path(f"/proc/{p.pid}/task/{p.pid}/children").read_text().split()
            child = int(got[0]) if got else None
        time.sleep(0.5)
        p.kill()
        p.wait()
        while Path(f"/proc/{child}").exists() and Path(f"/proc/{child}/stat").read_text().rpartition(")")[2].split()[0] not in "ZX":
            assert time.monotonic() < end, "left behind"
            time.sleep(0.02)
    finally:
        if p.poll() is None:
            p.kill()
        p.stdout.close()


# ---- the two small programs inside the file, with stand-ins for what they load --------------------------------------------------------------------------------------------------------------------
def test_the_way_outside_asks_for_round_3s_settings(tmp_path, monkeypatch):
    """The real ``g6_compile.py`` says what the settings are; only ``_init`` and ``_compile_one_inner`` are stand-ins."""
    here = tmp_path / "experiments/D49_g6_offline"
    here.mkdir(parents=True)
    (tmp_path / "experiments/P2_robot_model").mkdir()
    (tmp_path / "experiments/P2_robot_model/build_model.py").write_text("from pathlib import Path\nOUT_DIR = Path(__file__).resolve().parents[2] / 'third_party_cad/robot/generated'\n")
    (here / "g6_compile.py").write_text("import json\nfrom collections import namedtuple\nfrom pathlib import Path\nTask = namedtuple('Task', 'j moves seed keep tag note g6', defaults=(None,))\nG4_R2 = {'k': 8, 'exclude_ranks': [5, 6, 8], 'allowed_tag': 'k8-x568-sg10'}\n"
                                        "SEEN = []\ndef _init(k, excl):\n    SEEN.append([k, excl])\ndef _compile_one_inner(t):\n    import build_model as bm\n    Path(t.keep).mkdir(parents=True)\n"
                                        "    (Path(t.keep) / f'seq_{t.seed}.json').write_text(json.dumps({'moves': t.moves, 'tag': t.tag, 'init': SEEN, 'model': str(bm.OUT_DIR)}))\n")
    monkeypatch.setattr(L, "HERE", here)
    monkeypatch.setattr(L, "REPO", tmp_path)
    (tmp_path / L.SPEC.format(880021)).parent.mkdir(parents=True)
    (tmp_path / L.SPEC.format(880021)).write_text(json.dumps(SPEC))
    a, figures = L.outside(tmp_path / "checkout", 880021, tmp_path / "keep")(lambda *x: None)
    assert a == {"moves": STORED["meta"]["moves"], "tag": "k8-x568-sg10", "init": [[8, [5, 6, 8]]], "model": str(tmp_path / "checkout/third_party_cad/robot/generated")} and set(figures) == set(L.FIGURES)
    (here / "g6_compile.py").write_text("raise RuntimeError('no compiler here')\n")
    with pytest.raises(RuntimeError, match="no compiler here"):
        L.outside(tmp_path / "checkout", 880021, tmp_path / "keep2")(lambda *x: None)
    real = (L.REPO.__class__(CS.REPO) / "experiments/D49_g6_offline/g6_compile.py").read_text(encoding="utf-8")
    assert "def _compile_one_inner(task: Task)" in real and "def _init(k: int, exclude_ranks)" in real and '"exclude_ranks": [5, 6, 8], "allowed_tag": "k8-x568-sg10"' in real


def test_our_gap_check_is_asked_in_the_right_way(tmp_path, monkeypatch):
    here = tmp_path / "here"
    here.mkdir()
    (here / "gap_check.py").write_text("import json, sys\na = sys.argv\nout = a[a.index('--out') + 1]\nassert '--counted' in a and json.load(open(a[a.index('--known') + 1]))['plans']\n"
                                       "open(out, 'w').write(json.dumps({'complete': True, 'plans': {'x': {'state': 'OK'}}}))\nsys.exit(11)\n")
    (tmp_path / "result.json").write_text(json.dumps({"plans": [1]}))
    monkeypatch.setattr(L, "HERE", here)
    a, f = L.gaps(tmp_path, tmp_path / "plan.json", tmp_path / "result.json", tmp_path / "work")(lambda *x: None)
    assert a["plans"]["x"]["state"] == "OK" and set(f) == set(L.FIGURES)
    (here / "gap_check.py").write_text("raise RuntimeError('ours does not run')\n")
    with pytest.raises(RuntimeError, match="ours does not run"):
        L.gaps(tmp_path, tmp_path / "plan.json", tmp_path / "result.json", tmp_path / "work3")(lambda *x: None)


def test_the_compile_result_is_a_list_that_our_gap_check_takes(tmp_path):
    import gap_check as GAP
    plan = tmp_path / "compile-880021_x.json"
    plan.write_text(json.dumps(made(), sort_keys=True))
    raw = plan.read_bytes()
    (tmp_path / "r.json").write_text(json.dumps({"commit": "a" * 40, "plans": [{"file": plan.name, "sha256": hashlib.sha256(raw).hexdigest(), "moves": STORED["meta"]["moves"]}]}))
    known, lists = GAP.known_plans([tmp_path / "r.json"]), GAP.origin([tmp_path / "r.json"])
    assert GAP.meant(plan, raw, GAP.read_plan(raw), known) == [] == GAP.not_tied(plan.name, known, lists) and GAP.whole(GAP.read_plan(raw)) == []


def test_nothing_of_d64_is_in_the_run():
    """Its files change; its part comes afterwards, by a command of its own (review B1, B7)."""
    text = (L.HERE / "g6_compile_long.py").read_text(encoding="utf-8")
    assert "d64" not in text.lower() and "gapcheck" not in text
    compile(L.ORDINARY, "small", "exec")


# ---- before a start, and the sequence ------------------------------------------------------------------------------------------------------------------------------------------------------------
@pytest.fixture
def desk(tmp_path, monkeypatch, capsys):
    log = {"text": "| P-999 | **G6: draws 880021 and 880020; a step that was cut off may begin again after a stop** | **APPROVED (USER DECISION 2026-12-27)** |\n"}
    ran = []
    answers = {"rev-parse": "a" * 40, "status": "", "branch": "  origin/g6-offline-tools\n", "ls-files": "x"}
    monkeypatch.setattr(ONE, "git", lambda *a: log["text"] if a[0] == "show" else answers[a[0]])
    monkeypatch.setattr(L, "ready", lambda m, n: (None, RAW, {"mujoco": "4.0.1", "private": []}, {}, SPEC))
    monkeypatch.setattr(CS, "rehearse", lambda d, f: ([], {}))
    monkeypatch.setattr(CS, "busy", lambda: None)
    for n, v in (("windows_free_mb", lambda: 9000), ("window", lambda: True), ("idle_shares", lambda s: {3: 0.95}), ("give_processor", lambda n: None)):
        monkeypatch.setattr(ONE, n, v)
    monkeypatch.setattr(L, "RESULTS", tmp_path)
    monkeypatch.setattr(L, "RAW", tmp_path / "raw")
    monkeypatch.setattr(L, "attempt", lambda s, *a: ran.append(s) or 0)
    return tmp_path, log, ran, capsys


def put(d: Path, step: str, code: int, n: int = 1, **more) -> dict:
    kept = json.dumps(made()).encode()
    (d / "raw").mkdir(exist_ok=True)
    (d / f"raw/{step}_{n}.json").write_bytes(kept)
    r = {"input_sha256": hashlib.sha256(RAW).hexdigest(), "exit_code": code, "result": L.WORD.get(code, "x"), "approval": "P-999", "inside_sha256": G.CHILD_SHA256, "list_sha256": G.sha256(CS.LIST), "seconds": 3000.0, "kept": {"file": f"{step}_{n}.json", "sha256": hashlib.sha256(kept).hexdigest()}, **more}
    (d / f"g6_long_{step}_{n}.json").write_text(json.dumps({k: v for k, v in r.items() if v is not None}))
    return r


def ask(step, *more, pid="P-999"):
    return L.main(["--model", "/nowhere", "--step", step, "--approval", pid, *more])


def test_a_step_begins_only_if_everything_fits(desk, monkeypatch):
    d, log, ran, capsys = desk
    assert ask("compile-880021") == 0 and ran == ["compile-880021"]
    assert ask("gaps-880021") == 43 and ask("outside-880021") == 43 and "no compiled plan of 880021" in capsys.readouterr().out
    put(d, "compile-880021", 0)
    assert ask("gaps-880021") == 0 and ask("outside-880021") == 0 and ask("compile-880021") == 43                 # one try for each step
    (d / "raw/compile-880021_1.json").write_text("{}")                                                                # the kept plan was changed
    assert ask("gaps-880021") == 43
    put(d, "compile-880021", 51)
    assert ask("gaps-880021") == 43 and ask("outside-880021") == 0                                                  # no plan is compared too, but has no gaps
    ran.clear()
    yes = log["text"]
    for bad in (yes.replace("880020", "another"), yes.replace("APPROVED (USER DECISION 2026-12-27)", "PROPOSAL"), yes.replace("APPROVED", "NOT APPROVED"), "", yes + yes):
        log["text"] = bad
        assert ask("compile-880020") == 43
    log["text"] = yes
    assert ask("compile-880020", pid="P-1") == 43
    for name, v in (("window", lambda: False), ("windows_free_mb", lambda: None), ("idle_shares", lambda s: {3: 0.2})):
        with monkeypatch.context() as m:
            m.setattr(ONE, name, v)
            assert ask("compile-880020") == 43
    with monkeypatch.context() as m:
        m.setattr(CS, "busy", lambda: "another simulation of this project runs")
        assert ask("compile-880020") == 43 and ran == []
    with monkeypatch.context() as m:
        m.setattr(CS, "rehearse", lambda *a: (["x is missing"], {}))
        assert ask("compile-880020") == 43 and "x is missing" in capsys.readouterr().out and ran == []
    assert L.main(["--model", "/nowhere"]) == L.DRY == 45 and "compile-880020: " in capsys.readouterr().out and ran == []      # the dry run names the next step


def test_only_a_step_that_was_cut_off_may_begin_again(desk):
    d, log, ran, _ = desk
    cut = {"approval": "P-999", "result": "BEGUN, NO END"}
    for n in (1, 2):
        (d / f"g6_long_compile-880021_{n}.json").write_text(json.dumps(cut))
    assert ask("compile-880021") == 0
    (d / "g6_long_compile-880021_3.json").write_text(json.dumps({"approval": "P-999", "exit_code": 42, "kind": "stopped"}))
    assert ask("compile-880021") == 43
    (d / "g6_long_compile-880021_3.json").write_text(json.dumps({"approval": "P-999", "exit_code": 43}))
    assert ask("compile-880021") == 0
    (d / "g6_long_compile-880021_3.json").write_text(json.dumps({"approval": "P-999", "exit_code": 42, "kind": "time"}))
    assert ask("compile-880021") == 43                                        # four hours were not enough: that is an answer
    (d / "g6_long_compile-880021_3.json").unlink()
    log["text"] = log["text"].replace(ONE.AGAIN, "is lost")
    assert ask("compile-880021") == 43


STUB = """
import json, sys
from pathlib import Path
d = Path(%r)
s = sys.argv[sys.argv.index("--step") + 1]
with open(d / "asked", "a") as f: f.write(s + "\\n")
code = json.loads((d / "todo.json").read_text()).get(s, 0)
if code != 43:
    (d / f"g6_long_{s}_9.json").write_text(json.dumps({"exit_code": code, "result": "x", "inside_sha256": %r, "list_sha256": %r, "seconds": 60.0, "kept": {"file": "x", "sha256": "0"}, **({"no_plan": {"reason": "jump"}} if code == 51 else {})}))
sys.exit(code)
"""


@pytest.mark.parametrize("todo, code, asked, says", [
    ({}, 0, ["compile-880021", "compile-880020", "gaps-880021", "gaps-880020", "outside-880021"], "EVERY STEP HAS ITS ANSWER"),
    ({"compile-880021": 51}, 0, ["compile-880021", "compile-880020", "gaps-880020", "outside-880021"], "no plan, nothing to measure"),
    ({"compile-880021": 51, "compile-880020": 51}, 0, ["compile-880021", "compile-880020", "outside-880021"], "x: jump"),
    ({"compile-880021": 42}, 42, ["compile-880021"], "STOPPED at compile-880021: NOT FINISHED"), ({"compile-880020": 53}, 53, ["compile-880021", "compile-880020"], "STOPPED at compile-880020: CHECKS DISAGREE"), ({"gaps-880021": 52}, 52, ["compile-880021", "compile-880020", "gaps-880021"], "STOPPED at gaps-880021: GAPS BAD"),
    ({"compile-880020": 43}, 43, ["compile-880021", "compile-880020"], "REFUSED"), ({"outside-880021": 41}, 41, ["compile-880021", "compile-880020", "gaps-880021", "gaps-880020", "outside-880021"], "DIFFERENT")])
def test_the_sequence_goes_on_after_an_answer_and_ends_at_anything_else(desk, monkeypatch, todo, code, asked, says):
    d, _, _, capsys = desk
    (d / "stub.py").write_text(STUB % (str(d), G.CHILD_SHA256, G.sha256(CS.LIST)))
    (d / "todo.json").write_text(json.dumps(todo))
    monkeypatch.setattr(L, "COMMAND", [sys.executable, "-B", str(d / "stub.py")])
    go = lambda: L.main(["--sequence", "--model", "/nowhere", "--approval", "P-999"])  # noqa: E731
    assert go() == code and (d / "asked").read_text().split() == asked and says in capsys.readouterr().out
    if code == 0:
        assert go() == 0 and (d / "asked").read_text().split() == asked       # nothing is made twice
    if code in (41, 52, 53):
        assert go() == code and (d / "asked").read_text().split() == asked    # it does not go past a bad answer
    assert L.main(["--status"]) == 45


def test_the_sequence_asks_for_the_yes_before_the_first_hour(desk, monkeypatch):
    monkeypatch.setattr(L, "start_step", lambda a: pytest.fail("begun"))
    assert L.main(["--sequence", "--model", "/nowhere", "--approval", "P-1"]) == 43


# ---- a finished answer is never lost (review 00312fa5, B2) --------------------------------------------------------------------------------------------------------------------------------------------
NAME = "compile-880021_20261227T000000Z"


def cut_off(d: Path, plan: dict | None, **more) -> Path:
    """As if the run had ended in the seconds after the compile."""
    (d / "raw").mkdir(exist_ok=True)
    keep = d / f"raw/{NAME}.json"
    if plan is not None:
        keep.write_text(json.dumps(plan, sort_keys=True))
    r = {"step": "compile-880021", "approval": "P-999", "commit": "a" * 40, "input_sha256": hashlib.sha256(RAW).hexdigest(), "inside_sha256": G.CHILD_SHA256, "list_sha256": G.sha256(CS.LIST), "result": "BEGUN, NO END", "seconds": 3000.0, **more}
    (d / f"g6_long_{NAME}.json").write_text(json.dumps({k: v for k, v in r.items() if v is not None}))
    return keep


JUDGE = ["--model", "/nowhere", "--kept", NAME]


@pytest.mark.parametrize("end", [{}, {"result": "NOT FINISHED", "exit_code": 42, "kind": "stopped"}, {"result": "PROGRAM ERROR", "exit_code": 44, "kind": "program", "text": "KeyError"}], ids=["computer off", "window closed", "our own check failed"])
def test_a_kept_plan_is_judged_and_not_made_again(desk, end):
    d, _, ran, capsys = desk
    keep = cut_off(d, made())
    end = {**end, "kept": {"file": keep.name, "sha256": hashlib.sha256(keep.read_bytes()).hexdigest()}} if end else end
    cut_off(d, made(), **end)
    assert L.unjudged("compile-880021") == NAME and ask("compile-880021") == 43 and f"--kept {NAME}" in capsys.readouterr().out and ran == []
    assert L.main(JUDGE) == 0
    r = L.answer_of("compile-880021")
    assert r["result"] == "COMPILED" and r["judged_afterwards"] and r["seconds"] == 3000.0 and r["from"] == f"g6_long_{NAME}.json" and "text" not in r and L.unjudged("compile-880021") is None
    assert L.kept_plan(880021)[0] == keep and ask("gaps-880021") == 0                                       # everything after it goes on as usual
    import gap_check as GAP
    known = GAP.known_plans([r["file"]])
    assert GAP.meant(keep, keep.read_bytes(), GAP.read_plan(keep.read_bytes()), known) == []


def test_a_kept_answer_must_be_whole_and_the_one_that_was_written_down(desk):
    d, _, ran, capsys = desk
    cut_off(d, None)
    (d / f"raw/{NAME}.json").write_text('{"ops": [')                          # torn: it may be made again
    assert L.unjudged("compile-880021") is None and L.main(JUDGE) == 43 and "torn" in capsys.readouterr().out and ask("compile-880021") == 0
    cut_off(d, made(), kept={"file": f"{NAME}.json", "sha256": "0" * 64})
    assert L.unjudged("compile-880021") is None and L.main(JUDGE) == 43
    for wrong in ({"input_sha256": "0"}, {"inside_sha256": "0"}, {"list_sha256": "0"}):
        cut_off(d, made(), **wrong)
        assert L.main(JUDGE) == 43 and "another" in capsys.readouterr().out
    assert L.unjudged("compile-880021") is None                               # from another list: it does not stand in the way of a new row
    assert L.main(["--model", "/nowhere", "--kept", "something_x"]) == 43


def test_if_our_check_is_wrong_it_can_be_repaired_and_asked_again(desk, monkeypatch):
    d, _, ran, _ = desk
    cut_off(d, made())
    good = L.judge_compile
    monkeypatch.setattr(L, "judge_compile", lambda *a: 1 / 0)
    assert L.main(JUDGE) == 44 and L.unjudged("compile-880021") == NAME and ask("compile-880021") == 43 and ran == []
    monkeypatch.setattr(L, "judge_compile", lambda *a: L.DISAGREE)
    assert L.main(JUDGE) == 53 and L.answer_of("compile-880021")["result"] == "CHECKS DISAGREE"
    monkeypatch.setattr(L, "judge_compile", good)
    assert L.main(JUDGE) == 0 and L.answer_of("compile-880021")["result"] == "COMPILED"


def test_the_sequence_judges_a_kept_plan_instead_of_making_it_again(desk, monkeypatch):
    d, *_ = desk
    cut_off(d, made())
    asked = []

    def start(argv):
        asked.append(argv[argv.index("--model") + 2:][:2])
        if "--kept" in argv:
            return L.judge_kept(argv[-1], Path("/nowhere"))
        return 43
    monkeypatch.setattr(L, "start_step", start)
    assert L.main(["--sequence", "--model", "/nowhere", "--approval", "P-999"]) == 43
    assert asked == [["--kept", NAME], ["--step", "compile-880020"]]


def test_the_time_is_enough_for_the_answer_limit():
    """400 tried steps at the slowest pace of round 3, by the stored plans."""
    folder = CHECKOUT / "experiments/D28_g4_planner/results/compiled/pilot_r3"
    if not (folder / "seq_528172.json").is_file():
        pytest.skip("round 3's plans are not here")
    pace = max(t / json.loads((folder / f"seq_{s}.json").read_text())["search"]["expansions"] for s, t in L.B.ROUND_3_S.items())
    assert 53 < pace < 55 and 1.05 < L.LIMITS.seconds / (400 * pace) < 1.15


def test_a_signal_is_handed_on_to_the_step(tmp_path):
    (tmp_path / "s.py").write_text("import signal, sys, time\nfrom pathlib import Path\nsignal.signal(15, lambda *a: sys.exit(42))\nPath(%r).write_text('x')\ntime.sleep(60)\n" % str(tmp_path / "waits"))
    code = f"import sys\nsys.modules['mujoco'] = None\nimport g6_compile_long as L\nsys.exit(L.start_step([sys.executable, '-B', {str(tmp_path / 's.py')!r}]))\n"
    p = subprocess.Popen(py(code), cwd=L.HERE, env={**os.environ, "PYTHONPATH": str(L.REPO / "src")})
    try:
        end = time.monotonic() + 20
        while not (tmp_path / "waits").exists():
            assert time.monotonic() < end and p.poll() is None
            time.sleep(0.02)
        p.send_signal(signal.SIGHUP)
        assert p.wait(timeout=10) == 42
    finally:
        if p.poll() is None:
            p.kill()


# ---- the real files -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
@MODEL
def test_the_real_files_fit_and_nothing_is_started(monkeypatch, capsys):
    monkeypatch.setattr(G, "call", lambda *a, **k: pytest.fail("a guarded process was started"))
    monkeypatch.setattr(L, "child", lambda *a: pytest.fail("a process was started"))
    monkeypatch.setattr(ONE, "windows_free_mb", lambda: 9000)
    monkeypatch.setattr(ONE, "IDLE_S", 0.2)
    p, raw, d, files, spec = L.ready(CHECKOUT, 880020)
    assert p.module == "g6_compile_long_inside" and p.disk and set(L.START_FILES) <= set(files) and len(files) == len(CS.program(d, CHECKOUT).files) + 2 and len(spec["steps"]) == 104 and G.input_problems("compile_plan", [raw]) == []
    assert L.main(["--model", str(CHECKOUT)]) == 45
    out = capsys.readouterr().out
    assert "compile-880021: " in out and "95 operations are planned" in out and "DRY RUN: nothing was started" in out and "--approval P-NNN is needed" in out


def test_the_start_files_and_the_window():
    text = (L.HERE / "g6_compile_long_inside.py").read_text(encoding="utf-8")
    assert "from g6_compile_one_inside import prepare" in text and "READING_COMPILE_ENABLED = False" in (L.HERE / "g6_compile.py").read_text(encoding="utf-8")
    script = (L.HERE / "g6_long_window.sh").read_bytes()
    assert b"\r" not in script and b"--sequence" in script and b'--approval "$1"' in script and b"setsid" not in script and b"nohup" not in script


@pytest.mark.parametrize("state, complete, code", [("OK", True, 0), ("BELOW", True, 0), ("TOUCHES", True, 52), ("NEAR", True, 52), ("NEAR", False, 52), ("NOT_MEASURED", True, 54), ("OK", False, 54), ("a new word", True, 54)])
def test_not_measured_says_nothing_about_the_plan(state, complete, code):
    """Review 8a0f205d, N2."""
    said = {}
    assert L.judge_gaps(said, {"complete": complete, "plans": {"x": {"state": state, "not_measured": ["RuntimeError"]}}}) == code and said["gap_check"]["not_measured"] == ["RuntimeError"]


def test_not_measured_is_no_answer_and_is_not_repeated_by_itself(desk):
    d, _, ran, _ = desk
    put(d, "compile-880021", 0)
    put(d, "gaps-880021", 54)
    assert L.WORD[54] == "NOT MEASURED" and L.answer_of("gaps-880021") is None is L.unjudged("gaps-880021") and ask("gaps-880021") == 43 and ran == []


def test_a_signal_while_the_finished_answer_is_written_does_not_lose_it(tmp_path, monkeypatch):
    """Review 8a0f205d, N3."""
    monkeypatch.setattr(L, "RESULTS", tmp_path)
    monkeypatch.setattr(L, "RAW", tmp_path / "raw")
    real, n = os.replace, [0]

    def replace(a, b):
        n[0] += 1
        if n[0] == 1:
            os.kill(os.getpid(), signal.SIGHUP)
        return real(a, b)
    monkeypatch.setattr(ONE.os, "replace", replace)
    name = "compile-880021_1"
    said = {"approval": "P-999", "inside_sha256": G.CHILD_SHA256, "list_sha256": G.sha256(CS.LIST)}
    code = L.attempt("compile-880021", said, tmp_path / f"g6_long_{name}.json", tmp_path / f"raw/{name}.json", lambda tell: (made(), {}), None, lambda t: t)
    assert code == 42 and L.unjudged("compile-880021") == name and json.loads((tmp_path / f"raw/{name}.json").read_text()) == made() and "--kept" in L.tried_before("compile-880021", "P-999", True)[0]
