"""Tests for D78 with stand-ins: no MuJoCo, no simulation. Real forks, real files, real processes."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace as NS

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import files as F  # noqa: E402
import launch as L  # noqa: E402
import moves as M  # noqa: E402
import read as RD  # noqa: E402
import replay_square as S  # noqa: E402

pytestmark = pytest.mark.skipif(not hasattr(os, "fork"), reason="needs Linux")
deg = np.radians


def rz(a):
    return M.turn([0, 0, deg(a)])


# ---- moves.py -----------------------------------------------------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("off", [-6.5, -2.3, 0.0, 1.1, 9.0])
def test_the_last_joint_turns_the_hand_to_the_plan(off):
    plan = np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0]], float)
    hand = plan @ rz(off)
    by, axis = M.angle(hand, plan)
    assert by == pytest.approx(-off, abs=1e-9) and axis < 1e-5
    assert np.allclose(hand @ rz(by), plan)                                      # the joint's axis is the hand's axis: turning it by ``by`` is turning the hand about its own z


def test_refusals():
    assert M.refused(6.5, 0.5, 42.5, 180) is None and M.refused(-2.5, 0.5, 138, -180) is None
    assert "too large" in M.refused(10.1, 0, 0, 180) and "axis" in M.refused(1, 3.1, 0, 180)
    assert "limit" in M.refused(5, 0, 171, 180) and "limit" in M.refused(-5, 0, -172, -180) and "missing" in M.refused(float("nan"), 0, 0, 0)


def test_profile_is_smooth_and_slow():
    p = np.array(list(M.profile(0.2, deg(7), 2000, 1.0)))
    assert p[-1][0] == pytest.approx(0.2 + deg(7)) and abs(p[-1][1]) < 1e-12 and np.degrees(abs(p[:, 1]).max()) < 11.1
    assert np.allclose(np.diff(p[:, 0]) * 2000, p[1:, 1], atol=1e-3)


def test_lean_goes_and_tilt_stays():
    square = np.array([[0, 0, -1], [0, 1, 0], [1, 0, 0]], float)
    A = M.turn([0.3, -1.1, 2.0])
    cube = A @ M.turn(deg([0.52, -0.13, 1.09])) @ square
    new = M.without_lean(A, cube)
    assert np.allclose(M.crooked(A, cube), [0.52, -0.13, 1.09], atol=1e-9) and np.allclose(M.crooked(A, new), [0.52, -0.13, 0], atol=1e-9)
    assert np.allclose(M.from_quat(M.to_quat(new)), new, atol=1e-9)


# ---- a stand-in for the arm and the cube ---------------------------------------------------------------------------------------------------------------------------------------------
PLAN_R = np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0]], float)


class Arm:
    """Hand B at ``off`` degrees about its axis, a cube that leans; drift = 0.1 + 0.1 |off| + 0.3 |lean|."""

    def __init__(self, off=-6.5, lean=1.0, fails=None):
        self.m, self.qB, self.roll_sign, self.acc, self.fails = NS(opt=NS(timestep=0.0005)), np.arange(7), -1.0, {"rolling": False}, fails
        self.d = NS(qpos=np.zeros(7), time=10.0, ctrl=np.zeros(1))
        self.zero, self.cmd, self.roll0, self.sim = off, 0.0, 0.0, NS(violations=[])
        self.cube = M.turn(deg([0.5, -0.1, lean])) @ np.eye(3)
        self.h = None
        self.step = self.real_step

    def secs(self, s):
        return max(1, round(s / 0.0005))

    def set_roll(self, q, qd=0.0, qdd=0.0):
        self.cmd = q

    def roll_cmd(self):
        return self.cmd

    def hand(self):
        return PLAN_R @ rz(self.zero) @ rz(np.degrees(self.d.qpos[6]))

    def real_step(self, n=1):
        for _ in range(n):
            self.d.time += 0.0005
            self.d.qpos[6] = self.cmd
            self.h.k += 1
            if self.h.k % 10 == 0:
                self.h.trace.append([self.d.time, 0, 2, 19.0, 20.0, 18.0, 18.0, *[0.0] * 21])
                self.h.mon.samples.setdefault(self.h.phase, []).append({"t": self.d.time, "f": np.zeros(3), "tau": np.zeros(3), "apA": 55.8, "apB": 55.2 + abs(M.angle(self.hand(), PLAN_R)[0]) * 0.15 if not self.acc["rolling"] else 56.0})

    def move(self, mv):
        off, lean = M.angle(self.hand(), PLAN_R)[0], M.crooked(np.eye(3), self.cube)[2]
        self.step(self.secs(0.3))
        if self.fails == "NumericalFailure" and abs(off) < 1:
            raise type("NumericalFailure", (RuntimeError,), {})()
        if self.fails == "bug" and abs(off) < 1:
            raise ValueError("drift 0.123")
        self.acc["rolling"] = True
        self.step(self.secs(0.5))
        self.acc["rolling"] = False
        self.step(self.secs(0.1))
        return {"obs": object(), "nontarget_drift_deg": 0.1 + 0.1 * abs(off) + 0.3 * abs(lean), "core_rot_deg": 0.5 + 0.1 * abs(off), "core_slip_mm": 0.1, "turn_error_deg": 0.05, "ft_tau_z_max_Nm": 0.4, "pen_pad_mm": 1.0, "jam_stop": None}


class FakeHands:
    def __init__(self, arm):
        self.arm = arm

    def from_joints(self):
        return self.arm.hand()

    def state(self):
        a = self.arm
        return {"t": a.d.time, "q7": a.d.qpos[6], "q7_told": a.cmd, "ctrl_gB": 0.0, "rolling": float(a.acc["rolling"]), "R_A": np.eye(3), "p_A": np.zeros(3), "R_B": a.hand(), "p_B": np.zeros(3), "R_cube": a.cube.copy(), "p_cube": np.zeros(3), "pieces": np.array([np.eye(3)] * 26)}

    def turn_cube(self, R):
        self.arm.cube = R
        self.arm.sim.violations.append(S.BY_HAND)
        return {"pressed_before_mm": 0.4, "pressed_after_mm": 0.5}


def fly(folder, tags=("t2",), arm=None, same=True, after=True, job="s28176"):
    arm = arm or Arm()
    h = NS(k=0, trace=[], phase="", mon=NS(samples={}), arm=arm)
    arm.h = h
    left = []

    def leave(c):
        if os.getpid() != me:
            os._exit(c)
        left.append(c)
        raise SystemExit(c)
    me = os.getpid()
    d = S.Director(list(tags), list(S.plan()["copies"]), {t: {"R_grasp": PLAN_R.tolist()} for t in tags}, lambda h, t: {"same": same}, lambda h, t, o: {"same": after}, folder, {"job": job}, hands=FakeHands, leave=leave)
    d.h = h
    try:
        for t in ("t0", *tags, "t99"):
            h.phase = f"TURN_{t}"
            d.move(Arm.move, arm, NS(quarter_turns=2))
    except S.StopTour:
        F.write(folder / "main_line.json", b"{}\n")
    except SystemExit:
        pass
    return d, arm, left


def test_a_flight_with_its_copies(tmp_path):
    d, arm, left = fly(tmp_path / "j", ("t2", "t14"))
    assert not left and d.passed == ["t2", "t14"]
    names = sorted(p.name for p in (tmp_path / "j").glob("SEALED*.json"))
    assert names == sorted(f"SEALED_{t}__{c}.json" for t in ("t2", "t14") for c in ("flown", "squared", "no_lean", "both"))
    v = {c: RD.one(tmp_path / "j", f"SEALED_t2__{c}") for c in ("flown", "squared", "no_lean", "both")}
    assert all(x["counts"] for x in v.values()), v
    assert v["flown"]["hand_left_deg"]["when the roll begins"] == pytest.approx(6.5) and abs(v["squared"]["hand_left_deg"]["when the roll begins"]) < 1e-6
    assert v["squared"]["last_joint"]["by_deg"] == pytest.approx(6.5) and v["squared"]["squaring_moved_the_cube"]["deg"] < 1e-9
    assert [round(v[c]["drift"], 6) for c in ("flown", "squared", "no_lean", "both")] == [1.05, 0.4, 0.75, 0.1]
    assert v["no_lean"]["crooked"]["when the move begins"][2] == pytest.approx(0, abs=1e-9) and "DIAGNOSTIC_STATE_EDIT" in v["no_lean"]["cube_by_hand"]["disclosure"]
    assert arm.zero == -6.5 and arm.cmd == 0.0 and not arm.sim.violations and arm.step == arm.real_step                 # the main line knows nothing of the copies


def test_the_main_line_takes_exactly_the_steps_of_the_tour(tmp_path):
    a = Arm()
    a.h = NS(k=0, trace=[], phase="TURN_t2", mon=NS(samples={}))
    a.move(NS(quarter_turns=2))
    _, arm, _ = fly(tmp_path / "j")
    assert [r[0] for r in arm.h.trace][-len(a.h.trace):] != [] and arm.h.k == 2 * a.h.k                                   # t0 and t2, nothing in between


@pytest.mark.parametrize("same,after,copies", [(False, True, 0), (True, False, 3)])
def test_not_equal_to_the_record_stops_everything(tmp_path, capfd, same, after, copies):
    _, _, left = fly(tmp_path / "j", same=same, after=after)
    assert left == [S.BROKEN] and len(list((tmp_path / "j").glob("SEALED*.json"))) == copies and not (tmp_path / "j/main_line.json").exists()
    assert "NOT equal to its record" in capfd.readouterr().out


def test_a_simulation_that_comes_apart_is_a_result_and_a_bug_is_not(tmp_path, capfd):
    _, _, left = fly(tmp_path / "a", arm=Arm(fails="NumericalFailure"))
    assert not left and RD.one(tmp_path / "a", "SEALED_t2__squared") == {"counts": True, "broke": "the simulation came apart"}
    _, _, left = fly(tmp_path / "b", arm=Arm(fails="bug"))
    out = capfd.readouterr().out
    assert left == [S.BROKEN] and "ValueError in" in out and "0.123" not in out


def test_an_angle_too_large_is_not_turned(tmp_path):
    fly(tmp_path / "j", arm=Arm(off=-12))
    v = RD.one(tmp_path / "j", "SEALED_t2__squared")
    assert not v["counts"] and "too large" in v["why"] and v["last_joint"]["by_deg"] == pytest.approx(12)


def test_nothing_of_a_value_is_printed(tmp_path, capfd):
    fly(tmp_path / "j")
    out = capfd.readouterr().out
    assert "complete" in out and not any(ch == "." and out[i - 1].isdigit() for i, ch in enumerate(out))


def test_lacks(tmp_path):
    fly(tmp_path / "j")
    p = tmp_path / "j/SEALED_t2__squared.json"
    r = json.loads(p.read_text())
    r["move"].pop("nontarget_drift_deg")
    p.write_text(json.dumps(r))
    assert S.lacks(tmp_path / "j", "SEALED_t2__squared") == ["move: nontarget_drift_deg"]
    assert S.lacks(tmp_path / "j", "SEALED_t2__none")[0].endswith("FileNotFoundError")


def test_order_and_numbers_against_the_record():
    ops = [{"op": "turn", "side": s, "move": m, "plan": {"chosen": {"R_grasp": i}}} for i, (s, m) in enumerate((("-y", "L2"), ("+y", "R2")))]
    assert S.chosen(ops, {"t2": 0, "t14": 0})["t14"]["R_grasp"] == 1
    assert S.moves_equal({"obs": object(), "a": np.float64(0.1), "b": True}, {"a": 0.1, "b": True, "ok_all": True}) == [] and S.moves_equal({"a": 0.1}, {"a": 0.1 + 1e-16 + 1e-15}) == ["a"]


# ---- the word --------------------------------------------------------------------------------------------------------------------------------------------------------------------------
T5 = ["a", "b", "c", "d", "e"]
FLOWN = {t: {"drift": d, "twist": w} for t, d, w in zip(T5, (0.61, 0.68, 0.43, 0.62, 0.97), (0.56, 0.39, 0.47, 0.68, 1.71))}


def scaled(f, g=1.0, **other):
    return {t: {"drift": v["drift"] * f, "twist": v["twist"] * g, **other.get(t, {})} for t, v in FLOWN.items()}


def say(q, n=None, b=None):
    return RD.word(FLOWN, {"squared": q, "no_lean": n, "both": b})["word"]


def test_every_word():
    good, same = scaled(0.5), scaled(1.0)
    assert say(good, same, good) == "THE ROLLED HAND IS A CAUSE" == say(good)
    assert say(same, good, good) == "THE LEAN IS THE CAUSE" and say(same, same, good) == "ONLY BOTH TOGETHER HELP" and say(same, same, same) == "NEITHER"
    assert say(None, good, good) == "NOT DECIDED" == say({**good, "c": None}, good, good) and say(same, None, same) == "SQUARING IS NO REMEDY"


def test_ties_keep_the_rule_and_a_hair_more_breaks_it():
    f = np.sqrt(2 / 3)
    assert RD.helps(FLOWN, scaled(f))[0] and not RD.helps(FLOWN, scaled(f * (1 + 1e-6)))[0]
    assert RD.helps(FLOWN, scaled(0.5, np.sqrt(1.05)))[0] and not RD.helps(FLOWN, scaled(0.5, np.sqrt(1.05) * (1 + 1e-6)))[0]
    assert RD.helps(FLOWN, scaled(0.5, c={"drift": 0.53}))[0] and not RD.helps(FLOWN, scaled(0.5, c={"drift": 0.5301}))[0]


def test_less_drift_with_more_twist_is_no_remedy():
    ok, why = RD.helps(FLOWN, scaled(0.4, 1.3))
    assert not ok and any("twist" in w for w in why)
    ok, why = RD.helps(FLOWN, scaled(0.4, b={"twist": 0.70}))
    assert not ok and "b: twist worse by more than 0.3" in why
    ok, why = RD.helps(FLOWN, scaled(0.4, 0.5, e={"twist": 2.0001, "drift": 0.1}))
    assert not ok and "e: twist now above the limit" in why


def test_one_large_turn_alone_does_not_make_the_word():
    c = scaled(1.0, e={"drift": 0.0})
    assert sum(v["drift"] ** 2 for v in c.values()) < 2 / 3 * sum(v["drift"] ** 2 for v in FLOWN.values())
    assert RD.helps(FLOWN, c) == (False, ["fewer than three turns have less drift"])


def test_a_stopped_or_broken_turn_does_not_help():
    assert RD.helps(FLOWN, scaled(0.3, c={"broke": "the robot stopped the turn"})) == (False, ["c: the robot stopped the turn"])


def whole(tmp, **kw):
    for j, x in S.plan()["jobs"].items():
        fly(tmp / j, x["tags"], job=j, **kw)


def test_reading_waits_and_reads_once(tmp_path):
    run = lambda: subprocess.run([sys.executable, "-B", str(HERE / "read.py"), "--out", str(tmp_path)], capture_output=True, text=True)  # noqa: E731
    whole(tmp_path)
    r = run()
    assert r.returncode == 2 and "stay closed" in r.stdout and not (tmp_path / "REPORT.json").exists()
    (tmp_path / "ENDED").write_text("x")
    r = run()
    rep = json.loads((tmp_path / "REPORT.json").read_text())
    assert r.returncode == 0, r.stderr
    assert rep["word"] == "THE ROLLED HAND IS A CAUSE" and len(rep["turns"]) == 20 and run().returncode == 2


def test_reading_opens_nothing_if_a_flight_is_missing(tmp_path):
    fly(tmp_path / "s28176")
    (tmp_path / "ENDED").write_text("x")
    for p in (tmp_path / "s28176").glob("SEALED*"):
        p.chmod(0)
    subprocess.run([sys.executable, "-B", str(HERE / "read.py"), "--out", str(tmp_path)], check=True)
    rep = json.loads((tmp_path / "REPORT.json").read_text())
    assert rep["word"] == "NOT DECIDED" and "turns" not in rep


# ---- the launcher ----------------------------------------------------------------------------------------------------------------------------------------------------------------------
ROW = "| P-900 | **Copies.** rules `experiments/D78_square_hand/READING_RULES.md` | APPROVED by the user 2027-01-02 |\n"


def test_approval(tmp_path):
    f = tmp_path / "log.md"
    f.write_text(ROW)
    assert L.approved("P-900", f) is None and "needs" in L.approved(None, f) and "exactly one" in L.approved("P-901", f)
    for bad in (ROW.replace("APPROVED by the user 2027-01-02", "RECORDED"), ROW.replace("READING_RULES", "RULES"), ROW.replace("Copies.", "<date>"), ROW + ROW):
        f.write_text(bad)
        assert L.approved("P-900", f)


def test_practice_tours_go_first(tmp_path):
    logs = tmp_path / "kit/logs"
    assert L.tours_open(logs) is None
    logs.parent.mkdir()
    assert "not ended" in L.tours_open(logs)
    logs.mkdir()
    (logs / "PILOT_DONE").write_text("")
    assert L.tours_open(logs) is None


@pytest.mark.parametrize("cmd,found", [("python\0/mnt/c/dev/Rubiknetic_d3_run/experiments/E9_scored_g4/run.py\0smoke", True), ("bash\0/x/Rubiknetic/run_smoke.sh", True), ("python\0/x/rubiknetic/compile_batch.py", True), ("python\0-m\0pytest\0/x/rubiknetic/test_a.py", False), ("python\0/x/other/run.py", False)])
def test_other_programs(tmp_path, cmd, found):
    (tmp_path / "77").mkdir()
    (tmp_path / "77/cmdline").write_bytes(cmd.encode() + b"\0")
    (tmp_path / "77/maps").write_text("")
    assert bool(L.others(tmp_path, 1)) is found


def stand_in(tmp_path, body):
    p = tmp_path / "stand_in.py"
    p.write_text("import sys, os, time, json\nfrom pathlib import Path\njob, out = sys.argv[3], Path(sys.argv[7])\nn = len(list(out.glob('tries_*')))\n(out / f'tries_{n}').write_text(job)\n" + body + "\n(out / job).mkdir()\n(out / job / 'main_line.json').write_text('{}')\n")
    return L.Launch(tmp_path / "out", tmp_path, p, pulse=0.1)


def test_launcher_goes_through_and_goes_on_after_a_kill(tmp_path):
    a = stand_in(tmp_path, "if n == 1: os.kill(os.getpid(), 9)")
    a.out.mkdir()
    assert a.go() == 4 and a.finished("s28176") and not a.finished("s28173")
    assert a.go() == 0 and [(a.out / f"tries_{i}").read_text() for i in range(4)] == ["s28176", "s28173", "s28173", "s28178"]
    rep = json.loads((a.out / "REPORT.json").read_text())
    assert rep["word"] == "NOT DECIDED" and "flown turn" in rep["means"]                                                 # the stand-in writes no sealed file
    text = (a.out / "PROGRESS.txt").read_text()
    assert text.count("start") == 4 and "drift" not in text and "twist" not in text


def test_launcher_stops_at_an_error_and_reads_nothing(tmp_path):
    a = stand_in(tmp_path, "sys.exit(5)")
    a.out.mkdir()
    assert a.go() == 5 and (a.out / "BROKEN").exists() and not (a.out / "ENDED").exists() and len(a.lines()) == 2


def test_launcher_pauses_after_three_breaks_and_waits_for_others(tmp_path):
    a = stand_in(tmp_path, "os.kill(os.getpid(), 9)")
    a.out.mkdir()
    assert a.go(lambda: "the practice tours have not ended") == 2 and not a.lines()
    assert [a.go(), a.go(), a.go(), a.go()] == [4, 4, 4, 2]


def test_launcher_counts_lost_time_and_ends_at_the_cap(tmp_path, monkeypatch):
    a = stand_in(tmp_path, "time.sleep(60)")
    a.out.mkdir()
    a.note(job="s28176", begin=0)
    (a.out / "s28176.alive").write_text("7200")
    a.close()
    assert a.used() == pytest.approx(2.0, abs=0.01)
    monkeypatch.setitem(L.PLAN, "cap_h", a.used() + 0.5 / 3600)
    t = time.time()
    assert a.go() == 0 and time.time() - t < 20 and json.loads((a.out / "REPORT.json").read_text())["word"] == "NOT DECIDED"


def test_program_sum_covers_the_rules():
    assert "READING_RULES.md" in L.PROGRAMS and len(L.programs()) == 16


def test_the_log_row_has_no_word_that_ends_the_other_approval():
    row = next(x for x in (HERE / "LOG_ROW_DRAFT.md").read_text(encoding="utf-8").splitlines() if x.startswith("| P-"))
    low = row.lower()
    for w in ("d-3", "planned fault", "planned-fault", "fault tours", "practice tours", "28135", "28137", "28139", "28141", "28143", "tf1", "tf2", "tf3", "tf4", "tf5", "caa08d3", "p-315"):
        assert w not in low, w
    assert "experiments/D78_square_hand/READING_RULES.md" in row


def test_the_roll_is_not_in_the_plan_and_shows_three_ways():
    r, q = (json.loads((HERE / f"results/{f}.json").read_bytes()) for f in ("roll_check", "posture_from_torque"))
    assert r["1 plan"]["turns"] == 112 and max(r["1 plan"]["largest roll of the planned hand against the planned grasp, approach place and grasp"]) < 1e-3
    rows = {(x["side"], x["side visited last"]): x for x in r["3 law against records"]}
    assert sum(x["turns"] for x in rows.values()) == 152
    far = {k: abs(x["at the grip, measured"] - x["reckoned at the grip"]) for k, x in rows.items()}
    assert far.pop(("-y", "+y")) > 1.5 and max(far.values()) < 1.1                                    # the one case that does not fit is named on the page
    for v in (v for k, v in q.items() if k != "what"):
        assert len(v["postures that fit the torques"]) == 1 and abs(v["postures that fit the torques"][0]["hand rolled, from the torques"] - v["hand rolled, measured with the cube in both hands"]) < 0.35
    assert q["s28154 t6"]["postures that fit the torques"][0]["elbow away from the plan, mm"] == 64.8


def test_the_rules_on_the_page_are_those_of_the_program():
    page = (HERE / "READING_RULES.md").read_text(encoding="utf-8")
    for w in ("THE ROLLED HAND IS A CAUSE", "THE LEAN IS THE CAUSE", "ONLY BOTH TOGETHER HELP", "NEITHER", "SQUARING IS NO REMEDY", "NOT DECIDED", "at most 2/3", "at most 1.05 times", "more than 0.1 degrees more drift or more than 0.3 degrees more twist", "9.0 hours"):
        assert w in page, w
    assert (RD.DRIFT_SHARE, RD.TWIST_SHARE, RD.FEWER_TURNS, RD.WORSE_DRIFT, RD.WORSE_TWIST, S.plan()["cap_h"]) == (2 / 3, 1.05, 3, 0.1, 0.3, 9.0)
