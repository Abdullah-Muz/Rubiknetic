"""Independent review of g6-offline-tools c171a31d..2fc5daaf: the reviewer's cases. MuJoCo blocked, stand-ins and a made-up compiler only.
``open_``: strict expected failure, the behaviour asked for. See ../D49_g6_offline/REVIEW_G6_SINCE_C171A31D_2026-12-24.md."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import json  # noqa: E402
import re  # noqa: E402
import subprocess  # noqa: E402

import d53_common as C  # noqa: E402
import pytest  # noqa: E402

import g6_camera_g5 as G5  # noqa: E402
import g6_camera_run as CR  # noqa: E402
import g6_camera_start as CS  # noqa: E402
import g6_compile as G  # noqa: E402
import g6_exec as X  # noqa: E402
import g6_go as GO  # noqa: E402
import test_d49_interruptions as T  # noqa: E402
from test_d49_camera_run import cam  # noqa: E402,F401
from test_d49_compile import fake_compile_module  # noqa: E402
from test_d49_interruptions import fixture_list  # noqa: E402,F401
from test_d49_reading_compile import result  # noqa: E402

from rubiknetic.g6 import g4_freeze as FZ  # noqa: E402

LAUNCHER = (C.D49 / "s1_compile.sh").read_text(encoding="utf-8")
RULE = LAUNCHER[LAUNCHER.index("AGREED="):LAUNCHER.index("\n}\n", LAUNCHER.index("signoff_of() {")) + 3]
LOOP = LAUNCHER[LAUNCHER.index('SIGNOFF=""'):LAUNCHER.index("\ndone\n", LAUNCHER.index('SIGNOFF=""')) + 6]
SHA = "0123456789abcdef0123456789abcdef01234567"                                # made up


def open_(what):
    return pytest.mark.xfail(strict=True, raises=(AssertionError, pytest.fail.Exception), reason=f"REVIEW_G6_SINCE_C171A31D_2026-12-24 {what}")


# ---- 1. sign-off -------------------------------------------------------------------------------------------------------------------------
def agreed() -> str:
    """The row of FREEZE_COMMIT_EDITS.md section 2.10 as it stands on g4-freeze-r3 (acacdb5f), only number, commit and date filled in."""
    raw = subprocess.run(["git", "--no-optional-locks", "-c", "safe.directory=*", "-C", str(C.REPO), "show", "acacdb5f:experiments/E9_scored_g4/patches/FREEZE_COMMIT_EDITS.md"],
                         capture_output=True).stdout
    if not raw:
        pytest.skip("acacdb5f is not in this repository, or git cannot read the worktree")
    (row,) = re.findall(rb"^(\| P-NNN \| \*\*G4 signed off;.*\|)$", raw, re.M)
    return row.decode().replace("P-NNN", "P-900").replace("FULL-40-CHARACTER-COMMIT", SHA).replace("yyyy-mm-dd", "2027-01-01")


def launcher(texts: list[str]) -> list[bool]:
    s = RULE + "".join(f"\nT=$(cat <<'END_{i}_X' | tr -d '\\r'\n{t}\nEND_{i}_X\n)\nS=$(signoff_of <<< \"$T\" 2> /dev/null); [ -n \"$S\" ] && echo 1 || echo 0" for i, t in enumerate(texts))
    return [x == "1" for x in subprocess.run(["bash"], input=s.encode(), capture_output=True, timeout=120).stdout.decode().split()]


def three(texts: list[str]) -> list[tuple]:
    """(builder and start of a camera list, freeze pin, launcher) for each log."""
    return [(C.signed_off([("log", t)], "G4"), not FZ.signoff_problems(t, "G4", "P-900", SHA), ok) for t, ok in zip(texts, launcher(texts), strict=True)]


def test_the_agreed_row_passes_and_no_single_character_can_be_dropped_or_changed():
    row = agreed()
    assert three([row]) == [(True, True, True)]
    n = row.index("900")                                                         # another number is another honest row
    near = [row[:i] + new + row[i + 1:] for i, ch in enumerate(row) for new in {"", ch.swapcase(), "~"} - {ch} if not (n <= i < n + 3 and new == "")]
    near += [row + " ", " " + row, row.replace("signed off;", "signed\toff;"), row + "\n" + row, row + "\n| P-900 | another row |", row + "\n| P-901 | **G4 SIGNED OFF: FAIL** |"]
    got = three(near)
    assert len(got) > 600 and [t for t, g in zip(near, got) if any(g)] == []


@open_("F1: the launcher also takes the row of ``main`` when the present commit has changed it; the other two read only the present commit")
def test_F1_a_row_changed_in_the_present_commit_is_taken_back_for_the_launcher_too():
    row = agreed()
    void = row.replace("with the limitations", "(void) with the limitations")
    assert three([void]) == [(False, False, False)]
    s = f"""{RULE}
log_HEAD=$(cat <<'END_H'\n{void}\nEND_H\n)\nlog_main=$(cat <<'END_M'\n{row}\nEND_M\n)
stub() {{ case "$2" in HEAD:*) echo "$log_HEAD";; main:*) echo "$log_main";; esac; }}
GIT=(stub)\n{LOOP}\n[ -n "$SIGNOFF" ] && echo "accepted from $SIGNOFF_SRC" || echo refused"""
    assert subprocess.run(["bash"], input=s.encode(), capture_output=True, timeout=60).stdout.decode().strip() == "refused"


@open_("F6: a few odd characters are read differently by Python and by the shell")
@pytest.mark.parametrize("change", [lambda r: r.replace("2027", "\u0662\u0660\u0662\u0667"), lambda r: r + "\n| P-901 | **G4\u00a0signed off again** |"])
def test_F6_the_three_checks_agree_on_odd_characters(change):
    assert len(set(three([change(agreed())])[0])) == 1


# ---- 2. the go rule ------------------------------------------------------------------------------------------------------------------------------
@open_("F2: the draw's length is not looked at, so a practice solve of a one-turn scramble counts as one of the six short ones")
def test_F2_a_short_practice_solve_is_a_ten_turn_draw():
    t = {"solution": None, "draw_rule": {"kind": "random_moves", "length": 1}}
    assert GO.length_class(t, {"ops": ["turn:R"]}) != "short"


def test_the_length_reaches_neither_solver_limits_nor_the_reader():
    src = "".join((C.D49 / f).read_text(encoding="utf-8") for f in ("g6_camera_start.py", "g6_camera_run.py", "g6_camera_g5.py"))
    assert "length_class" not in src and "KIND_LENGTH" not in src and "short_limit" not in src
    assert CS.REQUEST_KEYS == ("ticket", "views", "calibration_sha256", "robot_joints", "robot_belief")


# ---- 4. the second way into the compile driver -----------------------------------------------------------------------------------------------------
@pytest.fixture
def cb(monkeypatch):
    mod = G.load_compile_batch(fake_compile_module(), name="t_review2_cb")
    monkeypatch.setattr(G, "gate_compiled", lambda plan, moves, qA0=None: {"gates_failed": []})
    monkeypatch.setattr(G, "_CB", {"mod": mod})
    G._init(G.G4_R2["k"], list(G.G4_R2["exclude_ranks"]))
    return mod


@pytest.mark.parametrize("name", ["scramble", "Scrambled_by", "drawn", "trialid", "seeds", "STAGE", "recolouring", "r", "exp", "length"])
@pytest.mark.parametrize("where", ["", "result", "result.solver", "result.plan", "result.files", "result.plan.counts"])
def test_a_telling_name_is_refused_at_every_depth(cb, name, where):
    d = o = result(cb, 6)
    for k in where.split(".") if where else ():
        o = o[k]
    if (where, name) == ("result.solver", "length"):
        return
    o[name] = 1
    with pytest.raises(G.ReadingPlanRefused, match="could know"):
        G.compile_from_reading(CR.canon(d))
    o.pop(name)
    d["result"]["plan"]["steps"][0][name] = 1                                    # in one step of the plan
    with pytest.raises(G.ReadingPlanRefused):
        G.compile_from_reading(CR.canon(d))


FREE = [("solver", "status"), ("solver", "direction"), (None, "used"), (None, "reason"), (None, "read_state"), ("plan", "cost"), ("plan", "counts"), ("plan", "unrun_edges")]


@pytest.mark.parametrize("part, key", FREE)
def test_FACT_a_scramble_under_an_innocent_name_changes_nothing_that_is_compiled(cb, part, key):
    d = result(cb, 6)
    a = G.compile_from_reading(CR.canon(d))
    (d["result"][part] if part else d["result"])[key] = "R U2 F'"
    b = G.compile_from_reading(CR.canon(d))
    a["g6"].pop("plan_result_sha256"), b["g6"].pop("plan_result_sha256")
    assert a == b and "R U2 F'" not in json.dumps(b)


@open_("F3: names are checked, values are not: a scramble as the solver's status, or wrong counts, are accepted")
@pytest.mark.parametrize("part, key", FREE)
def test_F3_values_outside_their_closed_lists_are_refused(cb, part, key):
    d = result(cb, 6)
    (d["result"][part] if part else d["result"])[key] = "R U2 F'"
    with pytest.raises(G.ReadingPlanRefused):
        G.compile_from_reading(CR.canon(d))


@open_("F3: a field given twice is accepted; the first one is dropped without a word")
def test_F3_a_field_given_twice_is_refused(cb):
    raw = CR.canon(result(cb, 6)).replace(b'"reason":', b'"reason":"R U2 F\'","reason":', 1)
    with pytest.raises(G.ReadingPlanRefused):
        G.compile_from_reading(raw)


@open_("F4: the switch no longer refuses once the first way in has loaded its compiler in the same process")
def test_F4_the_switch_holds_whatever_was_loaded_before(monkeypatch):
    mod = G.load_compile_batch(fake_compile_module(), name="t_review2_switch")
    monkeypatch.setattr(G, "gate_compiled", lambda plan, moves, qA0=None: {"gates_failed": []})
    monkeypatch.setattr(G, "_CB", {})
    monkeypatch.setattr(G, "load_compile_batch", lambda *a, **k: mod)            # what the first way in does by itself
    G._init(G.G4_R2["k"], list(G.G4_R2["exclude_ranks"]))
    raw = CR.canon(result(mod, 6))
    assert G.READING_COMPILE_ENABLED is False
    with pytest.raises(G.ReadingPlanRefused, match="switched off"):
        G.compile_from_reading(raw)


# ---- 5. and 6. stops and plans that do not compile ---------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("said, reason", sorted(CS.PLANNER_STOPS.items()))
def test_every_stop_is_a_failed_solve_in_both_checks_and_in_the_verdict(cam, said, reason):  # noqa: F811
    tid, cam.side.fault = cam.one(), f"says {said}: words"
    assert cam.run() == 1
    v = cam.verdict()
    p = v["primary"]["trials"][tid]
    assert v["combined_status"] == "REPORTED" and (p["pass"], p["reason_g6"]["sub_label"]) == (False, reason) and v["rescore"]["camera_starts"][tid][1] == reason


@pytest.mark.parametrize("error", [G.ReadingPlanRefused("made up"), ValueError("made up"), RuntimeError("made up")])
def test_an_error_while_planning_or_compiling_fails_the_solve_and_is_never_tried_again(cam, monkeypatch, error):  # noqa: F811
    def broken(raw):
        raise error
    tid = cam.one()
    monkeypatch.setattr(cam.side, "compile_plan", broken)
    assert cam.run() == 1 and len(list(cam.start(tid).parent.glob("*__attempt*"))) == 1
    v = cam.verdict()
    assert v["primary"]["trials"][tid]["pass"] is False and v["primary"]["trials"][tid].get("status") != "NOT_STARTED"


@pytest.mark.parametrize("error", [MemoryError("made up"), OSError("made up")])
def test_a_memory_or_file_error_while_compiling_is_our_own_fault_and_the_solve_is_not_started_again(cam, monkeypatch, error):  # noqa: F811
    def broken(raw):
        raise error
    tid = cam.one()
    monkeypatch.setattr(cam.side, "compile_plan", broken)
    for _ in range(2):
        try:
            cam.run()
        except X.Interrupted:
            cam.machine()
    v = cam.verdict()["primary"]
    p, attempts = v["trials"][tid], [f.name for f in cam.start(tid).parent.glob("*__attempt*")]
    assert p.get("pass") is not True and len(attempts) == 1 and v["interruptions"]["attempts"][0]["cause"] == "internal", (p, attempts, v["interruptions"], v["aggregate"])


# ---- 7. nothing can start ------------------------------------------------------------------------------------------------------------------------------
def test_four_items_are_open_and_every_switch_is_off():
    assert len([k for k, done in GO.PLANNED.items() if not done]) == 4
    assert (X.REAL_EXECUTION_ENABLED, X.RESUME_ENABLED, G.READING_COMPILE_ENABLED) == (False, False, False)
    assert len(G5.missing()) == len(G5.PARTS) == 6 and T.CODE is not None
