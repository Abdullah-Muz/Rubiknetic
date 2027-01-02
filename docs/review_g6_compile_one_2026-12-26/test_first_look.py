"""Reviewer's tests of g6_compile_one.py at 56e35b7a (first look). At cd592e40 two of them fail, as they should: SIGTERM and the code of a dry run were repaired. UNSCORED. The author's toy takes the compiler's place; no MuJoCo, no planner, no compile."""
import sys
sys.modules["mujoco"] = None
import copy, json, os, signal, subprocess, threading, time
from pathlib import Path
import pytest
TREE = Path(os.environ["G6_TREE"])
sys.path[:0] = [str(TREE / "experiments/D49_g6_offline"), str(TREE / "src")]
import g6_compile_one as ONE
import g6_compiler_start as CS
import g6_guard as G
import test_d49_compile_one as T
from test_d49_compile_one import go, desk  # noqa: F401
CHECKOUT = Path("/mnt/c/dev/Rubiknetic")


def places(x, at=()):
    if isinstance(x, dict):
        for k in x:
            yield from places(x[k], (*at, k))
    elif isinstance(x, list):
        for i in range(len(x)):
            yield from places(x[i], (*at, i))
    else:
        yield at


def test_every_single_value_of_the_stored_plan_is_compared():
    s, m = T.STORED, copy.deepcopy(T.STORED)
    all_ = [p for p in places({k: v for k, v in s.items() if k != "meta"})]
    assert len(all_) > 4800 and ONE.compare(s, m)["same"]
    missed = []
    for p in all_:
        o = m
        for k in p[:-1]:
            o = o[k]
        old = o[p[-1]]
        o[p[-1]] = {float: lambda: __import__("math").nextafter(old, 1e9), int: lambda: float(old), bool: lambda: int(old), str: lambda: old + " ", type(None): lambda: False}[type(old)]()
        a, b = s[p[0]], m[p[0]]
        for k in p[1:4 if p[0] == 'ops' else 1]:                              # only the branch that was changed: the walk goes the same way
            if isinstance(a[k], (dict, list)):
                a, b = a[k], b[k]
            else:
                break
        d = ONE.differences(a, b)
        if len(d) != 1:
            missed.append(p)
        o[p[-1]] = old
    assert missed == [] and ONE.compare(s, m)["same"]


def test_what_stands_only_in_the_new_plans_meta_is_not_looked_at_and_everything_else_new_is():
    m = copy.deepcopy(T.STORED)
    m["meta"].update(hold="straddle", note="x")
    m["g6"] = {"status": "x"}
    assert ONE.compare(T.STORED, m)["same"]
    m["ops"][3]["extra"] = 1
    assert not ONE.compare(T.STORED, m)["same"]


def test_OPEN_a_closed_output_ends_the_run_and_uses_the_try(go, monkeypatch):
    """The line of every minute goes to standard output. If whoever reads it has gone, the compile is ended and called PROGRAM ERROR."""
    monkeypatch.setattr(G, "HALT_S", 1.0)
    real = G.call

    def call(*a, tell=None, **k):
        def broken(*x):
            raise BrokenPipeError(32, "Broken pipe")
        n = [0]
        class C(G._Clock):
            def used(self):
                return super().used() + 59.5                                  # the first minute comes at once
        monkeypatch.setattr(G, "_Clock", C)
        return real(*a, tell=broken, **k)
    monkeypatch.setattr(ONE.GU, "call", call)
    code, r, _ = go("n = 0\n    for i in range(200_000_000): n += i", G.Limits(100, 400))
    assert code == 44 and "BrokenPipeError" in r["text"]


@pytest.mark.parametrize("sig, code", [(signal.SIGKILL, 42), (signal.SIGTERM, 44)])
def test_ended_from_outside(go, monkeypatch, sig, code):
    """OPEN for SIGTERM: the usual way in which somebody ends a process is called PROGRAM ERROR, not NOT FINISHED."""
    pop, kept = subprocess.Popen, []
    monkeypatch.setattr(G.subprocess, "Popen", lambda *a, **k: kept.append(pop(*a, **k)) or kept[-1])
    t = threading.Timer(3.0, lambda: os.kill(kept[-1].pid, sig))
    t.start()
    got, r, _ = go("while True: pass", G.Limits(30, 400))
    assert got == code, r


def test_OPEN_the_code_of_a_dry_run_is_that_of_SAME(desk, capsys):
    assert ONE.main(["--model", "/nowhere"]) == ONE.SAME == 0 and "would be refused" in capsys.readouterr().out


def test_the_yes_is_asked_from_the_real_log():
    assert "is not a yes of the user" in ONE.approval_problems("P-258", 528164)[0]         # names the plan as a proposal
    assert ONE.approval_problems("P-253", 528164) == ["P-253 does not name seq_528164"]
    assert ONE.approval_problems("P-214", 528164) != [] and ONE.approval_problems("P-99999", 528164) == ["P-99999 stands 0 times on main"]


def test_cleaning_twice_is_cleaning_once_and_a_good_result_is_not_touched():
    """If a second cleaning changed the text of a run without a comparison, the program would stop before it has written its outcome."""
    d = json.loads(CS.LIST.read_text())
    files = CS.places(d, CHECKOUT)
    hidden = {x["sha256"] for x in d["private"]}
    names = [Path(n).name for n, (_, h) in files.items() if h in hidden]
    c = lambda t: CS.clean(t, d, files, CHECKOUT)  # noqa: E731
    bad = 0
    for n in names:
        for t in (f"Error opening file '/program/third_party_cad/x/{n}'", f"mesh {Path(n).stem} at {CHECKOUT}/a b/{n}, {n}", n):
            once = json.dumps({"text": c(t)}, indent=1)
            bad += c(once) != once or n in once
    assert len(names) == 34 and bad == 0
    r = json.dumps({"result": "SAME", "check_outside": "COMPILED", "places": {}, "what": "plan seq_528164 of round 3 compiled in the guarded process"})
    assert c(r) == r


def test_the_processor_that_it_gets(tmp_path):
    """The guard binds its process to the first allowed processor. With nice 15 it gets what others leave there. FACT only, printed."""
    (tmp_path / "burn.py").write_text("def prepare():\n    def f():\n        n = 0\n        for i in range(150_000_000): n += i\n        return {'loaded': True, 'n': n}\n    return {'loaded': f}\n")
    pop, kept, seen = subprocess.Popen, [], []
    G.subprocess.Popen, old = (lambda *a, **k: kept.append(pop(*a, **k)) or kept[-1]), G.subprocess.Popen
    f = G._processor_s
    G._processor_s = lambda pid: seen.append((time.monotonic(), f(pid), open(f"/proc/{pid}/status").read().split("Cpus_allowed_list:")[1].split()[0] if os.path.exists(f"/proc/{pid}/status") else "")) or 0.0
    try:
        G.call("loaded", [], G.Program("burn", G.pinned(["burn.py"], tmp_path), disk=True), G.Limits(90, 300))
    finally:
        G.subprocess.Popen, G._processor_s = old, f
    s = [x for x in seen if x[1] > 0.3]
    print(f"processor(s) {s[-1][2]}; share of it that the process got: {(s[-1][1] - s[0][1]) / (s[-1][0] - s[0][0]):.2f} over {s[-1][0] - s[0][0]:.0f} s; load {os.getloadavg()[0]:.1f}")
    assert s[-1][2].isdigit()
