"""Second look, at 1029538d: stand-ins only, no MuJoCo, planner, compiler or simulation. The first file belongs to f29108c0; 14 of its tests fail here, as they should. "finding" passes as long as the weakness is there."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import copy  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

TOOLS = Path(os.environ.get("G6_TOOLS", "/mnt/c/dev/Rubiknetic_wt_g6_offline_tools")) / "experiments/D49_g6_offline"
sys.path[:0] = [str(TOOLS), str(TOOLS.parents[1] / "src")]
import g6_compile_long as L  # noqa: E402

ONE, G = L.ONE, L.GU
STORED = json.loads((L.REPO / ONE.STORED.format(528164)).read_text(encoding="utf-8"))
SPEC = {k: STORED[k] for k in ("meta", "steps", "plan_cost", "unrun_edges")}
RAW = L.planning_result(SPEC)
SAID = {"approval": "P-999", "input_sha256": hashlib.sha256(RAW).hexdigest(), "inside_sha256": G.CHILD_SHA256, "list_sha256": G.sha256(L.CS.LIST)}


def made(**change) -> dict:
    d, out = json.loads(RAW), {**copy.deepcopy(STORED), "meta": {k: STORED["meta"][k] for k in ("moves", "allowed")}}
    out["g6"] = {"status": "NOT_CHECKED", "reading_sha256": d["reading_sha256"], "plan_result_sha256": hashlib.sha256(RAW).hexdigest(), "search_limit_reached": False}
    out.update(change)
    return out


@pytest.fixture
def d(tmp_path, monkeypatch):
    for x, folder in ((L, tmp_path), (ONE, tmp_path)):
        monkeypatch.setattr(x, "RESULTS", folder)
        monkeypatch.setattr(x, "RAW", tmp_path / "raw")
    monkeypatch.setattr(L, "ready", lambda m, n: (None, RAW, {"mujoco": "4.0.1", "private": []}, {}, SPEC))
    monkeypatch.setattr(L.CS, "clean", lambda t, *a: t)
    return tmp_path


def begin(d, work, judge, step="compile-880021", n=1):
    name = f"{step}_{n}"
    out = d / f"g6_long_{name}.json"
    return L.attempt(step, dict(SAID), out, d / "raw" / f"{name}.json", work, judge, lambda t: t), json.loads(out.read_text())


def raising(e):
    def f(*_a, **_k):
        raise e
    return f


# ---- the findings of the first look -------------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("error, code", [(ONE.Stopped("SIGHUP"), 42), (KeyError("our own check"), 44)])
def test_a_finished_plan_is_judged_later_and_never_made_again(d, error, code):
    got, _ = begin(d, lambda tell: (made(), {"seconds": 5.0}), raising(error))
    assert got == code and L.unjudged("compile-880021") == "compile-880021_1" and "--kept" in L.tried_before("compile-880021", "P-999", True)[0]
    assert L.judge_kept("compile-880021_1", Path("/m")) == 0 and L.unjudged("compile-880021") is None
    plan, r = L.kept_plan(880021)
    assert r["result"] == "COMPILED" and r["judged_afterwards"] and r["plans"][0]["file"] == plan.name and L.step_problems("gaps-880021") == []


def test_the_same_after_a_hard_end_with_the_record_that_a_real_run_writes(d):
    seen = {}

    def judge(said, _a):
        seen["on disk"] = json.loads((d / "g6_long_compile-880021_1.json").read_text())
        return 0
    begin(d, lambda tell: (made(), {}), judge)
    r = seen["on disk"]                                                                      # what a power cut in this moment would leave
    assert r["result"] == "BEGUN, NO END" and L.todays(r) and ONE.kept_well(d / "raw/compile-880021_1.json", r["kept"]["sha256"])
    first = {k: v for k, v in r.items() if k != "kept"}                                      # or a moment earlier, before the checksum was written
    for x in (r, first):
        (d / "g6_long_compile-880021_1.json").write_text(json.dumps(x))
        assert L.unjudged("compile-880021") == "compile-880021_1"


@pytest.mark.parametrize("code", [52, 44, 43])
def test_trouble_with_the_gaps_comes_after_both_compiles(d, monkeypatch, code):
    asked = []
    monkeypatch.setattr(L, "approval_problems", lambda p: [])

    def start(argv):
        s = argv[argv.index("--step") + 1]
        asked.append(s)
        if s.startswith("compile"):
            (d / f"g6_long_{s}_1.json").write_text(json.dumps({**SAID, "exit_code": 0, "result": "COMPILED"}))
            return 0
        return code
    monkeypatch.setattr(L, "start_step", start)
    assert L.sequence(Path("/m"), "P-999") == code and asked == ["compile-880021", "compile-880020", "gaps-880021"]
    assert "d64" not in (TOOLS / "g6_compile_long.py").read_text(encoding="utf-8").lower()


def test_a_crash_is_ours_and_a_sent_signal_is_from_outside():
    for n, e in ((11, RuntimeError), (6, RuntimeError), (15, ONE.Stopped), (9, ONE.Stopped)):
        with pytest.raises(e):
            L.child([sys.executable, "-B", "-c", f"import os; os.kill(os.getpid(), {n})"], lambda *a: None, G.Limits(20, 300))


def test_a_kept_plan_of_the_other_cube_or_a_changed_one_is_refused(d):
    begin(d, lambda tell: (made(), {}), raising(KeyError()))
    f, k = d / "g6_long_compile-880021_1.json", d / "raw/compile-880021_1.json"
    r = json.loads(f.read_text())
    f.write_text(json.dumps({**r, "input_sha256": "0" * 64}))
    assert L.judge_kept("compile-880021_1", Path("/m")) == 43
    f.write_text(json.dumps(r))
    k.write_text(json.dumps(made(search=None)))
    assert L.judge_kept("compile-880021_1", Path("/m")) == 43 and L.unjudged("compile-880021") is None
    assert L.tried_before("compile-880021", "P-999", True)                                     # an error of ours is still no reason for a second compile


# ---- new ------------------------------------------------------------------------------------------------------------------------------------------------------------
def test_finding_a_stop_while_the_plan_is_being_written_loses_it_though_it_is_in_memory(d, monkeypatch):
    real, n = os.replace, [0]

    def replace(a, b):
        n[0] += 1
        if n[0] == 1:
            raise ONE.Stopped("SIGHUP")
        return real(a, b)
    monkeypatch.setattr(ONE.os, "replace", replace)
    code, r = begin(d, lambda tell: (made(), {}), None)
    assert code == 42 and r["kept"]["sha256"] and not (d / "raw/compile-880021_1.json").exists() and (d / "raw/compile-880021_1.json.part").exists()
    assert L.unjudged("compile-880021") is None and L.tried_before("compile-880021", "P-999", True) == []


def test_finding_a_second_window_takes_a_running_try_for_one_that_was_cut_off(d):
    """The search for other runs reads /proc/N/maps. The guarded process forbids that (no dump), so it is not seen; and a record "BEGUN, NO END" is also what a running try looks like."""
    p = subprocess.Popen([sys.executable, "-B", "-c", "import ctypes, time; ctypes.CDLL(None).prctl(4, 0, 0, 0, 0); print('x', flush=True); time.sleep(30)"], stdout=subprocess.PIPE)
    try:
        p.stdout.readline()
        with pytest.raises(OSError):
            Path(f"/proc/{p.pid}/maps").read_text()
    finally:
        p.kill(), p.wait(), p.stdout.close()
    seen = {}

    def work(tell):
        seen["long"] = L.tried_before("compile-880021", "P-999", True)                          # what a second window would ask while the first one works
        return made(), {}
    begin(d, work, lambda *a: 0)
    assert seen["long"] == []
    (d / "g6_compile_one_528163_1.json").write_text(json.dumps({"approval": "P-999", "result": "BEGUN, NO END"}))
    assert ONE.tried_before(528163, "P-999", True) == []
    source = (TOOLS / "g6_compile_long.py").read_text(encoding="utf-8") + (TOOLS / "g6_run_b.py").read_text(encoding="utf-8") + (TOOLS / "g6_compile_one.py").read_text(encoding="utf-8")
    assert "flock" not in source and "lockf" not in source


def test_finding_a_measuring_program_that_does_not_run_reads_gaps_bad(d):
    ours = {"complete": True, "plans": {"x": {"state": "NOT_MEASURED", "not_measured": ["the measuring program does not run: RuntimeError"]}}}
    code, _ = begin(d, lambda tell: (ours, {}), L.judge_for("gaps-880021", RAW, SPEC), "gaps-880021")
    assert code == L.GAPS_BAD == 52 and L.answer_of("gaps-880021")["exit_code"] == 52


def test_the_limits_added_up():
    n = sum(L.LIMITS.seconds if not s.startswith("gaps") else L.GAP_LIMITS.seconds for s in L.SEQUENCE) / 3600
    assert 20.0 < n < 20.3 and 25.0 < n + len(L.SEQUENCE) * L.PAUSE.longest_s / 3600 < 25.3 and 2 * ONE.LIMITS.seconds == 7200
    assert 400 * 1508 / 28 < L.LIMITS.seconds                                                  # 400 steps at the slowest pace of round 3
