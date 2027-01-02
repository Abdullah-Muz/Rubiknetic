"""Reviewer's own checks of G6 run B and of the two long plans at f29108c0, with stand-ins only: no MuJoCo, planner, compiler or simulation. G6_TOOLS names the worktree that is read.
A test that is called "finding" passes as long as the weakness is there."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import copy  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

TOOLS = Path(os.environ.get("G6_TOOLS", "/mnt/c/dev/Rubiknetic_wt_g6_offline_tools")) / "experiments/D49_g6_offline"
sys.path[:0] = [str(TOOLS), str(TOOLS.parents[1] / "src")]
import g6_compile_long as L  # noqa: E402

ONE, G = L.ONE, L.GU
STORED = json.loads((L.REPO / ONE.STORED.format(528164)).read_text(encoding="utf-8"))
SPEC = {k: STORED[k] for k in ("meta", "steps", "plan_cost", "unrun_edges")}
RAW = L.planning_result(SPEC)
NAME = "528163_20261226T000000Z.json"


def made(**change) -> dict:
    d, out = json.loads(RAW), {**copy.deepcopy(STORED), "meta": {k: STORED["meta"][k] for k in ("moves", "allowed")}}
    out["g6"] = {"status": "NOT_CHECKED", "reading_sha256": d["reading_sha256"], "plan_result_sha256": hashlib.sha256(RAW).hexdigest(), "search_limit_reached": False}
    out.update(change)
    return out


@pytest.fixture
def b(tmp_path, monkeypatch):
    (tmp_path / "raw").mkdir()
    monkeypatch.setattr(ONE, "RESULTS", tmp_path)
    monkeypatch.setattr(ONE, "RAW", tmp_path / "raw")
    begun = {"approval": "P-999", "input_sha256": hashlib.sha256(b"x").hexdigest(), "result": "BEGUN, NO END"}
    (tmp_path / f"g6_compile_one_{NAME}").write_text(json.dumps(begun))
    return tmp_path, begun


# ---- run B ------------------------------------------------------------------------------------------------------------------------------------------------------
def test_finding_a_half_written_kept_plan_blocks_the_plan_for_good(b):
    d, _ = b
    (d / "raw" / NAME).write_text('{"ops": [')
    assert "compare the kept plan" in ONE.tried_before(528163, "P-999", True)[0]
    with pytest.raises(ValueError):                                                        # main catches only Refused, OSError and SubprocessError
        ONE.compare_kept(NAME, b"x", {"private": [], "mujoco": ""}, {}, 528163, d)


def test_finding_a_kept_plan_that_was_changed_is_not_noticed(b, monkeypatch):
    d, begun = b
    (d / f"g6_compile_one_{NAME}").write_text(json.dumps({**begun, "exit_code": 44, "made_plan_sha256": "0" * 64}))
    (d / "raw" / NAME).write_text("{}")
    monkeypatch.setattr(ONE, "judge", lambda *a: 0)
    monkeypatch.setattr(ONE.CS, "clean", lambda t, *a: t)
    assert ONE.compare_kept(NAME, b"x", {}, {}, 528163, d) == 0


def test_three_tries_in_all_not_three_repeats(b):
    d, begun = b
    assert ONE.tried_before(528163, "P-999", True) == [] != ONE.tried_before(528163, "P-999", False)
    (d / "g6_compile_one_528163_2.json").write_text(json.dumps(begun))
    assert ONE.tried_before(528163, "P-999", True) == []
    (d / "g6_compile_one_528163_3.json").write_text(json.dumps(begun))
    assert ONE.tried_before(528163, "P-999", True) == ["cut off 3 times already"]


def test_a_plan_kept_before_the_cut_is_not_compiled_again(b):
    d, begun = b
    (d / "raw" / NAME).write_text("{}")
    for r in (begun, {**begun, "result": "NOT FINISHED", "exit_code": 42, "kind": "stopped"}):
        (d / f"g6_compile_one_{NAME}").write_text(json.dumps(r))
        assert "no new compile" in ONE.tried_before(528163, "P-999", True)[0]


# ---- long plans ---------------------------------------------------------------------------------------------------------------------------------------------------
def one_attempt(d, work, judge, step="compile-880021"):
    name = f"{step}_x"
    out = d / f"g6_long_{name}.json"
    return L.attempt(step, {"approval": "P-999"}, out, d / "raw" / f"{name}.json", work, judge, lambda t: t), json.loads(out.read_text())


@pytest.fixture
def long_(tmp_path, monkeypatch):
    monkeypatch.setattr(L, "RESULTS", tmp_path)
    monkeypatch.setattr(L, "RAW", tmp_path / "raw")
    return tmp_path


@pytest.mark.parametrize("error, code", [(ONE.Stopped("SIGHUP"), 42), (KeyError("our own check"), 44)])
def test_finding_a_finished_long_plan_has_no_way_back(long_, error, code):
    def judge(_s, _a):
        raise error
    got, r = one_attempt(long_, lambda tell: ({"fail": None}, {}), judge)
    assert got == code and (long_ / "raw" / r["kept"]["file"]).is_file()                      # hours of work, kept
    assert L.answer_of("compile-880021") is None and L.kept_plan(880021) is None
    assert L.tried_before("compile-880021", "P-999", True)                                      # and neither judged again nor made again
    assert not hasattr(L, "judge_kept") and "--kept" not in (TOOLS / "g6_compile_long.py").read_text(encoding="utf-8")


def test_finding_a_long_plan_kept_before_a_hard_end_is_made_again(long_):
    (long_ / "raw").mkdir()
    (long_ / "raw/compile-880021_x.json").write_text(json.dumps(made()))
    (long_ / "g6_long_compile-880021_x.json").write_text(json.dumps({"approval": "P-999", "result": "BEGUN, NO END"}))
    assert L.tried_before("compile-880021", "P-999", True) == []


@pytest.mark.parametrize("number", [11, 6])
def test_finding_a_crash_outside_counts_as_ended_from_outside(long_, number):
    code, r = one_attempt(long_, lambda tell: L.child([sys.executable, "-B", "-c", f"import os; os.kill(os.getpid(), {number})"], tell, G.Limits(20, 300)), None, "outside-880021")
    assert code == 42 and r["kind"] == "stopped" and L.tried_before("outside-880021", "P-999", True) == []


def test_finding_d64_can_cost_our_own_gap_result(long_, monkeypatch):
    def child(argv, tell, limits):
        if "-c" in argv:
            raise G.GuardFailed("time", "D64 took too long")
        Path(argv[argv.index("--out") + 1]).write_text(json.dumps({"complete": True, "plans": {"x": {"state": "OK"}}}))
        return {"code": 0, "last_line": "", "seconds": 1.0, "peak_mb": 1}
    monkeypatch.setattr(L, "child", child)
    code, r = one_attempt(long_, L.gaps(Path("/m"), Path("/p"), Path("/r"), Path("/d"), long_ / "w"), lambda s, a: L.judge_gaps(s, a["ours"], a["d64"]), "gaps-880021")
    assert code == 42 and "gap_check" not in r


@pytest.mark.parametrize("code, begun", [(52, 2), (44, 2), (43, 2)])
def test_finding_trouble_with_the_gaps_keeps_the_second_plan_from_being_compiled(long_, monkeypatch, code, begun):
    asked = []
    r = {"exit_code": 0, "inside_sha256": G.CHILD_SHA256, "list_sha256": G.sha256(L.CS.LIST), "result": "COMPILED"}
    monkeypatch.setattr(L, "approval_problems", lambda p: [])
    monkeypatch.setattr(L, "d64_problems", lambda p: [])

    def start(argv):
        s = argv[argv.index("--step") + 1]
        asked.append(s)
        if s.startswith("compile"):
            (long_ / f"g6_long_{s}_1.json").write_text(json.dumps(r))
            return 0
        return code
    monkeypatch.setattr(L, "start_step", start)
    assert L.sequence(Path("/m"), Path("/d"), "P-999") == code and asked == ["compile-880021", "gaps-880021"]


@pytest.mark.parametrize("wrong", [{"carry_stand_gate_mm": None}, {"carry_stand_gate_mm": 5.0}])
def test_finding_a_wrong_setting_of_ours_reads_no_plan(wrong):
    said = {}
    assert L.judge_compile(said, made(**wrong), RAW, SPEC) == L.NO_PLAN and said["no_plan"]["reason"] == "static check"


def test_a_compiler_that_breaks_is_never_no_plan(long_):
    for e in (G.GuardFailed("program", "KeyError"), G.GuardFailed("barrier", "SIGSEGV: x"), G.GuardFailed("reply", "x")):
        def work(tell, e=e):
            raise e
        code, _ = one_attempt(long_, work, None)
        (long_ / "g6_long_compile-880021_x.json").unlink()
        assert code == 44
    for broken in ({"steps": []}, {"meta": {"moves": "U"}}):
        with pytest.raises(Exception):
            L.judge_compile({}, made(**broken), RAW, SPEC)


def test_no_plan_with_every_reason_is_kept_apart():
    for fail, limit, reason in (({"step": 70, "kind": "carry", "why": "no IK"}, False, "no way"), ({"step": 70, "kind": "turn", "why": "x"}, True, "limit"), ({"step": None, "op": 3, "kind": "continuity", "why": "x"}, True, "jump")):
        m, said = made(fail=fail), {}
        m["g6"].update(status="COMPILE_FAILED", search_limit_reached=limit)
        assert L.judge_compile(said, m, RAW, SPEC) == 51 and said["no_plan"]["reason"] == reason


def test_nothing_is_left_behind_when_a_limit_ends_the_ordinary_process(tmp_path):
    f = tmp_path / "pid"
    with pytest.raises(G.GuardFailed):
        L.child([sys.executable, "-B", "-c", f"import os, time; open({str(f)!r}, 'w').write(str(os.getpid())); time.sleep(60)"], lambda *a: None, G.Limits(2, 300))
    assert not Path(f"/proc/{f.read_text()}").exists()


def test_finding_a_grandchild_is_not_ended(tmp_path):
    f = tmp_path / "pid"
    with pytest.raises(G.GuardFailed):
        L.child([sys.executable, "-B", "-c", f"import subprocess, time; p = subprocess.Popen(['sleep', '20']); open({str(f)!r}, 'w').write(str(p.pid)); time.sleep(60)"], lambda *a: None, G.Limits(2, 300))
    time.sleep(0.2)
    p = Path(f"/proc/{f.read_text()}")
    there = p.exists()
    if there:
        assert (p / "comm").read_text().strip() == "sleep"
        os.kill(int(p.name), 9)                                                          # started by this test
    assert there


def test_the_two_inputs_are_taken_and_hold_nothing_of_a_compiled_plan():
    import g6_compile as GC
    for draw, turns, ops in ((880021, 19, 95), (880020, 20, 104)):
        s = L.spec_of(draw)
        p = GC.read_reading_plan(L.planning_result(s))
        assert len(p["solution"].split()) == turns and len(p["steps"]) == ops and "ops" not in s


def test_the_slowest_pace_does_not_reach_400_steps_in_the_time():
    B = L.B
    folder = Path("/mnt/c/dev/Rubiknetic/experiments/D28_g4_planner/results/compiled/pilot_r3")
    if not (folder / "seq_528172.json").is_file():
        pytest.skip("round 3's plans are not here")
    pace = {s: t / json.loads((folder / f"seq_{s}.json").read_text())["search"]["expansions"] for s, t in B.ROUND_3_S.items()}
    print({s: round(v, 1) for s, v in pace.items()})
    assert max(pace.values()) * B.PACE * 400 > L.LIMITS.seconds                           # even in the guard's own, faster pace
