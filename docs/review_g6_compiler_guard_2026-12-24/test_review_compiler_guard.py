"""Reviewer's own attempts, G6 compiler guard stage 1 and registration conditions (branch g6-offline-tools at 92176716). UNSCORED.
Run with G6_TREE pointing at that worktree. No MuJoCo; the real compiler is never started. A test named ``test_OPEN_...`` states a gap that exists today: it passes while the gap is there."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import copy  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

TREE = Path(os.environ["G6_TREE"])
for f in ("experiments/D53_g6_s1_tools", "experiments/D49_g6_offline", "src"):
    sys.path.insert(0, str(TREE / f))

import d53_common as C  # noqa: E402
import g6_camera_g5 as G5  # noqa: E402
import g6_camera_run as CR  # noqa: E402
import g6_camera_start as CS  # noqa: E402
import g6_compile as GC  # noqa: E402
import g6_guard as G  # noqa: E402
import g6_registered_list as RL  # noqa: E402
import test_d49_compiler_guard as TC  # noqa: E402
import test_d49_compiler_guard_data as TD  # noqa: E402
import test_d49_reading_compile as RC  # noqa: E402
import test_d53_registration_gaps as TG  # noqa: E402
import test_d53_whole_path as WP  # noqa: E402
from test_d49_compiler_guard_data import plan  # noqa: E402,F401
from test_d49_planned_code import six  # noqa: E402,F401
from test_d49_reading_compile import cb  # noqa: E402,F401
from test_d53_registration_gaps import reg  # noqa: E402,F401
from test_d53_whole_path import op  # noqa: E402,F401


# ---- question 2: a plan the guard did not check; a failure taken for a plan ------------------------------------------------------------
START = {"label": "KNOWN", "state": {"cp": [1, 0, 2, 3, 4, 5, 6, 7], "ep": list(range(12)), "co": [0] * 8, "eo": [0] * 12}, "legal": True}          # the state is not looked at here


@pytest.mark.parametrize("plan", TD.PLANS[1:2], indirect=True, ids=lambda p: p.stem)
def test_OPEN_the_connection_that_waits_does_not_ask(plan, tmp_path, monkeypatch):  # noqa: F811
    """A real plan of round 3, but compiled without the stand's limit. The static gate (the real one) finds that, when somebody asks it. ``g6_camera_g5.Side.compile_plan`` hands out the guard's
    reply as it is: connected today, this plan would be flown, and its own word says COMPILED."""
    stored, made = plan
    raw, bad = CR.canon(made), {**stored, "carry_stand_gate_mm": None}
    monkeypatch.setattr(G5, "run_guarded", G.RunGuarded(TD.program(tmp_path, bad), TC.LIMITS, lambda *a: None, None, None))
    out, sol = G5.Side().compile_plan(raw), made["result"]["solver"]["solution"]
    assert out["fail"] is None and out["g6"]["status"] == "COMPILED" and CS.start_outcome(START, sol, out, lambda a, b: True) == ("RUN", None)
    seen = GC.checked_outside(copy.deepcopy(out))
    assert "carry_stand_gate_mm" in str(seen["fail"]) and CS.start_outcome(START, sol, seen, lambda a, b: True) == ("FAILED", "plan_not_compiled")


def test_a_plan_for_other_turns_is_not_flown(cb, tmp_path):  # noqa: F811
    """``checked_outside`` compares the plan with its own words only; the start compares it with the solver's solution."""
    raw = CR.canon(RC.result(cb, 2))
    other = G.call("compile_plan", [CR.canon(RC.result(cb, 3, draw=880951))], TC.program(tmp_path), TC.LIMITS).reply
    assert GC.checked_outside(copy.deepcopy(other))["fail"] is None
    sol = json.loads(raw)["result"]["solver"]["solution"]
    assert CS.start_outcome(START, sol, other, lambda a, b: True) == ("FAILED", "plan_does_not_match_solution")


FRAME = "import hashlib, struct, sys\nR = b'{\"meta\":{\"moves\":\"\"},\"ops\":[],\"fail\":null}'\ndef put(b):\n    while b:\n        b = b[W(1, b, len(b)):]\ndef good():\n    return struct.pack('>Q', len(R)) + hashlib.sha256(R).digest() + R\n"


@pytest.mark.parametrize("late", ["put(good()[:-1] + b'}') or libc._exit(0)", "put(struct.pack('>Q', len(R)) + bytes(32) + R) or libc._exit(0)", "put(good()[:-5]) or libc._exit(0)", "put(good() + b'x') or libc._exit(0)",
                                  "libc._exit(0)", "libc.abort()", "ctypes.string_at(0)", "put(good()) or libc._exit(3)", "{'early': float('nan')}", "put(struct.pack('>Q', 1 << 62)) or libc._exit(0)"],
                         ids=["one letter other", "wrong hash", "cut", "one byte more", "nothing", "abort", "crash", "good reply and a bad end", "nan", "huge length"])
def test_no_damaged_end_is_a_plan(tmp_path, late):
    with pytest.raises(G.GuardFailed) as e:
        TC.small(tmp_path, FRAME, late)
    assert e.value.kind in ("reply", "program", "refused", "barrier")


# ---- question 1: ways that need no real compiler ---------------------------------------------------------------------------------------
OWN_FILTER = '''
import struct
import __main__ as M
def own():
    """One more filter that allows everything: the kernel then counts three, and the guard's own second filter is left out."""
    raw = ctypes.create_string_buffer(struct.pack("HBBI", 6, 0, 0, 0x7FFF0000))
    prog = ctypes.create_string_buffer(struct.pack("HxxxxxxP", 1, ctypes.addressof(raw)))
    assert libc.prctl(22, 2, prog, 0, 0) == 0
M.close_files = own
B, P = ctypes.create_string_buffer(100), {%s}
def look2(p):                                  # everything made beforehand: the checks in Python forbid ctypes later, a program can prepare for that
    n = R(O(P[p], 0), B, 100)
    return bytes(B)[:n].decode("latin1") if n >= 0 else None
'''


def test_the_count_from_outside_can_be_met_by_a_program_that_means_harm_but_it_gains_little(tmp_path):
    """The page says so (section 3, item 3). Here it is done. What is gained: its own pinned files stay open to it. Nothing of the caller is there."""
    secret = tmp_path / "trials.json"
    secret.write_text("R U")
    names = ["/program/data.txt", str(secret), "/proc/self/environ", "/etc/passwd"]
    early = OWN_FILTER % ", ".join(f"{n!r}: ctypes.c_char_p({n.encode()!r})" for n in names)
    assert TC.small(tmp_path, early, f"[look2(n) for n in {names!r}]")["late"] == ["pinned", None, None, None]


@pytest.mark.parametrize("early, late, says", [("import ctypes.util", "None", ""), ("", "__import__('scipy')", "import"), ("libc.syscall(56, 0x11, 0, 0, 0, 0)", "None", "SIGSYS"), ("", "__import__('threading').Thread(target=print).start()", "SIGSYS"), ("libc.syscall(435, 0, 0)", "None", "SIGSYS"),
                                               ("", "open('/program/data.txt').read()", ""), ("NAME = ctypes.c_char_p(b'MUJOCO_LOG.TXT')", "O(NAME, 0o2101, 0o600)", "SIGSYS"), ("c_open('MUJOCO_LOG.TXT', 0o2101)", "None", "SIGSYS")],
                         ids=["module not named", "late import", "clone early", "Python thread late", "clone3 early", "listed file from memory", "MuJoCo's log late", "MuJoCo's log early"])
def test_what_the_real_compiler_may_do_and_what_happens_then(tmp_path, early, late, says):
    """Each ends with a name, or works. MuJoCo writes every warning into MUJOCO_LOG.TXT in the working folder (name found in the installed library); threads: ``usethread`` is there too."""
    try:
        r = TC.small(tmp_path, early, late)
        assert late.startswith("open") and r["late"] == "pinned"
    except G.GuardFailed as e:
        assert not late.startswith("open") and says in str(e), str(e)


# ---- question 3: registration ----------------------------------------------------------------------------------------------------------
def test_swapped_rows_of_two_different_tours_are_found(reg):  # noqa: F811
    d, _, _, step = reg
    a, b = d["plans"]["seq_528163"], d["plans"]["seq_528164"]
    a["rows"], b["rows"] = b["rows"], a["rows"]
    assert step(d)[0]


def test_swapped_names_and_hashes_are_found(reg):  # noqa: F811
    d, _, _, step = reg
    a, b = d["plans"]["seq_528163"], d["plans"]["seq_528164"]
    a["sha256"], b["sha256"] = b["sha256"], a["sha256"]
    assert step(d)[0]


def test_two_trials_with_one_plan_and_a_renamed_plan(reg, tmp_path):  # noqa: F811
    d, trials, _, step = reg
    t = copy.deepcopy(trials)
    t[1]["plan"], t[1]["plan_sha256"] = t[0]["plan"], t[0]["plan_sha256"]
    assert "another cube" in " ".join(step(d, t)[0])
    os.rename(tmp_path / trials[1]["plan"], tmp_path / "seq_000001.json")        # another name, same bytes and same turns: rightly the same plan
    t = copy.deepcopy(trials)
    t[1]["plan"] = "seq_000001.json"
    assert step(d, t)[0] == []


def moved(plan):
    """The same tour, but one point of one transit lies somewhere else: a plan nobody measured."""
    p = copy.deepcopy(plan)
    o = next(o for o in p["ops"] if o["op"] == "a_receive")
    o["plan"]["chosen"]["waypoints"][9][3] += 0.5
    return p


def test_OPEN_rows_are_not_compared_with_the_plan_itself(reg, tmp_path):  # noqa: F811
    """The rows carry a copy of the plan's own values (``stored``) and are compared with that copy, not with the plan. If a file names a plan's hash over the rows of another plan of the same form, nothing notices."""
    d, trials, _, step = reg
    p = json.loads((tmp_path / trials[1]["plan"]).read_bytes())
    q = moved(p)
    for o in q["ops"]:                                                          # and every value of the compiler is another one
        ch = o["plan"].get("chosen") or {}
        if "clear_m" in ch:
            ch["clear_m"] = 0.0
    (tmp_path / trials[1]["plan"]).write_text(json.dumps(q))
    t = copy.deepcopy(trials)
    t[1]["plan_sha256"] = d["plans"]["seq_528164"]["sha256"] = C.sha256_file(tmp_path / t[1]["plan"])
    assert step(d, t)[0] == []


def test_OPEN_two_entries_for_one_plan_the_last_one_wins(reg):  # noqa: F811
    d, _, _, step = reg
    bad = copy.deepcopy(d["plans"]["seq_528164"])
    next(r for r in bad["rows"] if r["path"] == "transit" and r["hold"] == "c1")["real_mm"]["arm_arm"] = -0.5
    good = d["plans"].pop("seq_528164")
    d["plans"].update(first=bad, second=good)
    assert step(d)[0] == []                                                     # one of the two says TOUCHES
    del d["plans"]["first"], d["plans"]["second"]
    d["plans"].update(first=good, second=bad)
    assert "TOUCHES" in step(d)[0][0]


def test_OPEN_a_name_twice_in_the_file(reg):  # noqa: F811
    d, _, _, step = reg
    text = json.dumps({**d, "hold": "straddle"})
    assert "not measured for hold c1" in step(text)[0][0]
    assert step(text[:-1] + ', "hold": "c1"}')[0] == []


def test_OPEN_the_result_does_not_say_which_check_and_which_robot(reg):  # noqa: F811
    """``tools`` holds the two programs of D62. Not in the file: gap_check.py itself, the commit or hashes of --code (robot model, D28, D22), MuJoCo's version. A result with another folder passes."""
    d, _, _, step = reg
    assert set(d["tools"]) == {"clearance_remeasure", "clearance_report"} and not [k for k in d if k in ("gap_check", "code_sha256", "code_commit", "mujoco", "versions")]
    d["code"] = "/somewhere/else"
    assert step(d)[0] == []


# ---- question 4: from the gap to "no list" ---------------------------------------------------------------------------------------------
def to_go(p):
    for i, s in enumerate(WP.PREP):
        f = p.list(f"prep{i}", (s,), "smoke")
        p.announce(f)
        assert p.start("smoke", f, f"prep{i}_run") == 0
    assert WP.GO.main(["--trials", str(p.tmp / "prep0.json"), str(p.tmp / "prep1.json"), "--base", str(p.d)]) == 0
    p.push()


def ask(p, name, *gaps):
    return RL.main(["--stage", "S", "--choices", "P-960", "--out", str(p.tmp / name), "--base", str(p.d), "--specs", ",".join(str(p.d / f"spec_{s}.json") for s in WP.S_LIST),
                    "--summary", str(p.d / "compile_summary.json"), "--plans", str(p.d / "plans"), *gaps])


def test_a_gap_problem_reaches_the_command_and_no_list_is_written(op, monkeypatch, capsys):  # noqa: F811
    """What test_d53_whole_path.py no longer shows since the gap question is a stand-in there."""
    to_go(op)
    gaps = ("--gaps", str(op.d / "gaps.json"))
    monkeypatch.setattr(RL, "gap_problems", lambda *a: (["t: TOUCHES: made up"], []))
    capsys.readouterr()
    assert ask(op, "S1.json", *gaps) == 2 and "TOUCHES: made up" in capsys.readouterr().err and not (op.tmp / "S1.json").exists()


def test_the_real_question_at_the_command_line(op, monkeypatch, capsys):  # noqa: F811
    """With the real ``gap_problems``: no file, an empty file, no word --gaps."""
    to_go(op)
    monkeypatch.setattr(RL, "gap_problems", REAL_QUESTION)
    capsys.readouterr()
    assert ask(op, "S1.json") == 2 and "--gaps" in capsys.readouterr().err
    assert ask(op, "S1.json", "--gaps", str(op.d / "none.json")) == 2 and "cannot be used" in capsys.readouterr().err
    (op.d / "gaps.json").write_text(json.dumps({**TG.REAL, "known": RL.GAP.origin([op.d / "compile_summary.json"])}))
    assert ask(op, "S1.json", "--gaps", str(op.d / "gaps.json")) == 2 and "NOT_MEASURED: its plan is not in gaps.json" in capsys.readouterr().err
    assert not (op.tmp / "S1.json").exists()


REAL_QUESTION = RL.gap_problems
