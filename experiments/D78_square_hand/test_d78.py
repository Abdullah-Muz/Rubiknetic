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
        self.rolled, self.held, self.more = 0.0, 180.0, {}                                # told roll of the move; where the robot's second stop holds it; values of the move that differ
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
        for k in range(1, 51):
            self.rolled = deg(min(self.held if abs(off) < 1 else 180.0, 180 * (0.5 - 0.5 * np.cos(np.pi * np.clip((k - 5) / 40, 0, 1)))))                  # still at both ends: this roll is four times as fast as the real one
            self.step(self.secs(0.01))
        self.acc["rolling"], self.rolled = False, 0.0
        self.step(self.secs(0.1))
        return {"obs": object(), "nontarget_drift_deg": 0.1 + 0.1 * abs(off) + 0.3 * abs(lean), "core_rot_deg": 0.5 + 0.1 * abs(off), "core_slip_mm": 0.1, "turn_error_deg": 0.05, "ft_tau_z_max_Nm": 0.4, "pen_pad_mm": 1.0, "jam_stop": None, "pen_cubie_mm": 0.1, "rollback_rot_deg": 0.01, "rollback_state_unchanged": True, **{f"{k}_max": 0 for k in RD.TOUCHES}, **(self.more if abs(off) < 1 else {})}


class FakeHands:
    def __init__(self, arm):
        self.arm = arm

    def from_joints(self):
        return self.arm.hand()

    def state(self):
        a = self.arm
        return {"t": a.d.time, "q7": a.d.qpos[6], "q7_told": a.cmd + a.rolled, "ctrl_gB": 0.0, "rolling": float(a.acc["rolling"]), "R_A": np.eye(3), "p_A": np.zeros(3), "R_B": a.hand(), "p_B": np.zeros(3), "R_cube": a.cube.copy(), "p_cube": np.zeros(3), "pieces": np.array([np.eye(3)] * 26)}

    def turn_cube(self, R):
        self.arm.cube = R
        self.arm.sim.violations.append(S.BY_HAND)
        return {"pressed_before_mm": 0.4, "pressed_after_mm": 0.5}


ALL = ["waited", "squared", "no_lean", "both"]


def fly(folder, tags=("t2",), arm=None, same=True, after=True, job="s28173"):
    tags = dict(tags) if isinstance(tags, dict) else {t: ALL for t in tags}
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
    d = S.Director(tags, {t: {"R_grasp": PLAN_R.tolist()} for t in tags}, lambda h, t: {"same": same}, lambda h, t, o: {"same": after}, folder, {"job": job}, hands=FakeHands, leave=leave)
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
    assert names == sorted(f"SEALED_{t}__{c}.json" for t in ("t2", "t14") for c in ("flown", *ALL))
    v = {c: RD.one(tmp_path / "j", f"SEALED_t2__{c}") for c in ("flown", *ALL)}
    assert all(x["counts"] for x in v.values()), v
    assert v["flown"]["hand_left_deg"]["when the roll begins"] == pytest.approx(6.5) and abs(v["squared"]["hand_left_deg"]["when the roll begins"]) < 1e-6
    assert v["squared"]["last_joint"]["by_deg"] == pytest.approx(6.5) and RD.moved(v["waited"], v["squared"]) == (0.0, 0.0)
    assert [round(v[c]["drift"], 6) for c in ("flown", *ALL)] == [1.05, 1.05, 0.4, 0.75, 0.1]
    assert v["no_lean"]["crooked"]["when the move begins"][2] == pytest.approx(0, abs=1e-9) and "DIAGNOSTIC_STATE_EDIT" in v["no_lean"]["cube_by_hand"]["disclosure"]
    assert arm.zero == -6.5 and arm.cmd == 0.0 and not arm.sim.violations and arm.step == arm.real_step                 # the main line knows nothing of the copies


def test_the_main_line_takes_exactly_the_steps_of_the_tour(tmp_path):
    a = Arm()
    a.h = NS(k=0, trace=[], phase="TURN_t2", mon=NS(samples={}))
    a.move(NS(quarter_turns=2))
    _, arm, _ = fly(tmp_path / "j")
    assert [r[0] for r in arm.h.trace][-len(a.h.trace):] != [] and arm.h.k == 2 * a.h.k                                   # t0 and t2, nothing in between


@pytest.mark.parametrize("same,after,copies", [(False, True, 0), (True, False, 4)])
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
W7 = {"s28173 t2": (0.62, 0.68), "s28173 t10": (0.15, 0.89), "s28173 t14": (0.97, 1.71), "s28178 t4": (0.68, 0.39), "s28178 t8": (0.19, 1.18), "s28178 t10": (0.18, 0.89), "s28178 t16": (0.43, 0.47)}
WAITED = {t: {"drift": d, "twist": w} for t, (d, w) in W7.items()}
BIG = "s28173 t14"


def scaled(f, g=1.0, **other):
    """Every turn's drift x f and twist x g; ``other``: s28173_t14={...}."""
    return {t: {"drift": v["drift"] * f, "twist": v["twist"] * g, **other.get(t.replace(" ", "_"), {})} for t, v in WAITED.items()}


def say(squared, waited=WAITED, flown=WAITED):
    return RD.word(flown, waited, squared)


def test_the_turns_are_the_chosen_ones():
    assert list(RD.TURNS) == list(W7) and RD.GOOD == ("s28173 t10", "s28178 t8", "s28178 t10") and RD.LARGEST == BIG
    assert all(c[:2] == ["waited", "squared"] for c in RD.TURNS.values()) and sum(map(len, RD.TURNS.values())) == 17
    T = {f"{t['tour']} {t['tag']}": t for t in json.loads((HERE.parent / "D77_turn_rca/results/turns.json").read_bytes())["turns"]}
    for n, (d, w) in W7.items():
        assert (round(T[n]["drift"], 2), round(T[n]["twist"], 2)) == (d, w) and T[n]["face"].endswith("2") and T[n]["side"] != "+x"
        assert (d > 0.4) is (n not in RD.GOOD)


def test_every_word():
    assert say(scaled(0.6))["word"] == "SQUARING HELPS" and say(scaled(1.0))["word"] == "SQUARING DOES NOT HELP" and say(scaled(0.6, 1.2))["word"] == "SQUARING DOES HARM"
    assert say({**scaled(0.6), "s28178 t8": None})["word"] == "NOT DECIDED"
    assert set(RD.WORDS) == {"SQUARING HELPS", "SQUARING DOES NOT HELP", "SQUARING DOES HARM", "NOT DECIDED"}


@pytest.mark.parametrize("which", ["flown", "waited", "squared"])
@pytest.mark.parametrize("turn", list(W7))
def test_any_missing_copy_is_not_decided_even_beside_harm(which, turn):
    k = {"flown": WAITED, "waited": WAITED, "squared": scaled(0.6, s28173_t2={"broke": "the robot stopped the turn"})}
    k[which] = {**k[which], turn: None}
    r = say(k["squared"], k["waited"], k["flown"])
    assert r["word"] == "NOT DECIDED" and f"{turn} {which}" in r["why"]


def test_a_turn_that_breaks_while_it_only_waits_decides_nothing_and_squared_is_harm():
    b = {"broke": "the robot stopped the turn"}
    assert say(scaled(0.6), {**WAITED, "s28178 t4": {**WAITED["s28178 t4"], **b}})["word"] == "NOT DECIDED"
    r = say({**scaled(0.6), "s28178 t4": {"counts": True, "broke": "the simulation came apart"}})
    assert r["word"] == "SQUARING DOES HARM" and r["why"] == ["s28178 t4: the simulation came apart"]


def test_waiting_alone_must_change_little():
    w = lambda d, t: {n: {"drift": v["drift"] + d, "twist": v["twist"] + t} for n, v in WAITED.items()}  # noqa: E731
    for d, t, word in ((0.1, 0.25, "SQUARING DOES NOT HELP"), (0.101, 0, "NOT DECIDED"), (-0.101, 0, "NOT DECIDED"), (0, 0.251, "NOT DECIDED")):
        assert say(w(d, t), w(d, t))["word"] == word, (d, t)


def test_ties_keep_the_rule_and_a_hair_more_breaks_it():
    hair = 1 + 1e-6
    f = np.sqrt(2 / 3)
    assert say(scaled(f))["word"] == "SQUARING HELPS" and say(scaled(f * hair))["why"] == ["the sum of the squared drift is not a third smaller"]
    g = np.sqrt(1.3)
    small = {t: {"drift": v["drift"] * 0.5, "twist": v["twist"] * 0.5} for t, v in WAITED.items()}                          # far from the limits
    rule = lambda k: RD.judge(small, {t: {"drift": v["drift"] * 0.5, "twist": v["twist"] * k} for t, v in small.items()})["harm"]  # noqa: E731
    assert rule(g) == [] and rule(g * hair) == ["the sum of the squared twist is more than 30 % larger"]
    for d, harm in ((0.1, []), (0.1001, ["the good turns drift more, by more than 0.1 degrees on average"])):
        assert RD.judge(WAITED, {t: {**v, "drift": v["drift"] + d * (t in RD.GOOD)} for t, v in WAITED.items()})["harm"] == harm
    for m, n in (((0.1, 0.1), 0), ((0.1001, 0), 1), ((0, 0.1001), 1)):
        assert len(RD.judge(WAITED, scaled(0.6, s28178_t4={"moved": m}))["harm"]) == n


def test_a_limit_counts_only_if_the_turn_is_clearly_worse():
    for k, v, harm in (("drift", 1.0, 0), ("drift", 1.16, 0), ("drift", 1.18, 1), ("twist", 2.0, 0), ("twist", 2.009, 0), ("twist", 2.02, 1)):
        assert len(RD.judge(WAITED, scaled(0.6, s28173_t14={k: v}))["harm"]) == harm, (k, v)
    over = {**WAITED, BIG: {"drift": 1.1, "twist": 2.1}}
    assert RD.judge(over, {**scaled(0.6), BIG: {"drift": 1.05, "twist": 2.45}})["harm"] == []                               # above it already while it only waited


def test_less_drift_with_more_twist_is_harm_and_says_that_the_drift_helped():
    r = say({t: {"drift": v["drift"] * 0.5, "twist": v["twist"] + 0.3} for t, v in WAITED.items()})
    assert r["word"] == "SQUARING DOES HARM" and any("twist" in w for w in r["why"]) and r["the drift alone"] == "would help"


def test_one_large_turn_alone_does_not_make_the_word():
    r = say(scaled(1.0, s28173_t14={"drift": 0.0}))
    assert r["word"] == "SQUARING DOES NOT HELP" and r["why"] == ["without s28173 t14 it is not a fifth smaller", "fewer than three of the four bad turns drift less"]


def test_exactly_one_word_whatever_comes():
    """Every mixture of missing, broken, pushed, better and worse copies has one of the four words, and the reason is never empty except for a help."""
    rng = np.random.default_rng(7)
    seen = set()
    for _ in range(4000):
        def turn(t, wild):
            x = rng.random()
            if x < 0.01:
                return None
            v = {"drift": abs(WAITED[t]["drift"] * (rng.choice([0.5, 1, 1.4]) if wild else 1) + rng.normal(0, 0.04)), "twist": abs(WAITED[t]["twist"] + rng.normal(0, 0.1))}
            return {**v, "broke": "x"} if x < 0.02 else {**v, "moved": (0.0, rng.choice([0.0, 0.0, 0.0, 0.2]))} if wild else v
        r = RD.word(WAITED, {t: turn(t, False) for t in WAITED}, {t: turn(t, rng.random() < 0.7) for t in WAITED})
        assert r["word"] in RD.WORDS and (r["why"] or r["word"] == "SQUARING HELPS")
        seen.add(r["word"])
    assert seen >= {"NOT DECIDED", "SQUARING DOES HARM", "SQUARING DOES NOT HELP"}


def whole(tmp, **kw):
    for j, x in S.plan()["jobs"].items():
        fly(tmp / j, x["tags"], job=j, **kw)


def read(tmp):
    return subprocess.run([sys.executable, "-B", str(HERE / "read.py"), "--out", str(tmp)], capture_output=True, text=True)


def test_reading_waits_and_reads_once(tmp_path):
    whole(tmp_path)
    r = read(tmp_path)
    assert r.returncode == 2 and "stay closed" in r.stdout and not (tmp_path / "REPORT.json").exists()
    (tmp_path / "ENDED").write_text("x")
    r = read(tmp_path)
    rep = json.loads((tmp_path / "REPORT.json").read_text())
    assert r.returncode == 0, r.stderr
    assert rep["word"] == "SQUARING HELPS" and sum(map(len, rep["turns"].values())) == 24 and read(tmp_path).returncode == 2
    assert rep["what it means for the choice"] == RD.WORDS["SQUARING HELPS"] and rep["the lean, no word"]["s28173 t14"]["both"]["drift"] == pytest.approx(0.1)
    assert rep["sums of squares"]["the three good"]["squared"]["drift"] == pytest.approx(3 * 0.16) and rep["what waiting alone changed (waited minus flown)"]["s28178 t8"] == {"drift": 0.0, "twist": 0.0}


@pytest.mark.parametrize("name,word", [("s28173/SEALED_t14__no_lean", "SQUARING HELPS"), ("s28173/SEALED_t14__both", "SQUARING HELPS"), ("s28178/SEALED_t8__squared", "NOT DECIDED"), ("s28178/SEALED_t8__waited", "NOT DECIDED"), ("s28173/SEALED_t2__flown", "NOT DECIDED")])
def test_a_missing_or_spoilt_file_has_a_word_and_the_lean_never_touches_it(tmp_path, name, word):
    whole(tmp_path)
    (tmp_path / "ENDED").write_text("x")
    p = tmp_path / f"{name}.json"
    p.write_text(p.read_text()[:400])
    r = read(tmp_path)
    assert r.returncode == 0, r.stderr
    rep = json.loads((tmp_path / "REPORT.json").read_text())
    assert rep["word"] == word and "cannot be read" in json.dumps(rep)


@pytest.mark.parametrize("arm,word,why", [
    ({"held": 120.0}, "SQUARING DOES HARM", "the robot stopped the turn"), ({"held": 179.0}, "SQUARING DOES HARM", "the robot stopped the turn"),
    ({"more": {"arm_arm_max": 1}}, "SQUARING DOES HARM", "a touch that is not allowed (arm_arm)"), ({"more": {"turn_error_deg": -2.1}}, "SQUARING DOES HARM", "the layer did not end"),
    ({"more": {"pen_cubie_mm": 0.6}}, "SQUARING DOES HARM", "pressed into each other"), ({"more": {"rollback_state_unchanged": False}}, "SQUARING DOES HARM", "on its way back"),
    ({"more": {"jam_stop": {"by": "ft"}}}, "SQUARING DOES HARM", "the robot stopped the turn"), ({}, "SQUARING HELPS", "")])
def test_both_stops_of_the_robot_and_g4s_other_checks_are_harm(tmp_path, arm, word, why):
    """The second stop only holds the roll: the move itself reports nothing. Before the closing reading such a turn could count as a help."""
    for j, x in S.plan()["jobs"].items():
        a = Arm()
        a.__dict__.update(arm)                                                                                          # only a turn with a square hand is different: the stand-in asks
        fly(tmp_path / j, x["tags"], arm=a, job=j)
    (tmp_path / "ENDED").write_text("x")
    assert read(tmp_path).returncode == 0
    rep = json.loads((tmp_path / "REPORT.json").read_text())
    assert rep["word"] == word and why in " ".join(rep["why"]) and (not why or len(rep["why"]) == 7 or "only waited" in rep["why"][0])


def test_a_whole_half_turn_is_never_taken_for_a_stopped_one():
    told = np.degrees([q for q, _, _ in M.profile(0.0, np.pi, 4000, 2.0)])                       # the move's own half cosine, two seconds for a half turn; a state every 40 steps
    assert min(told[3999 - b] - told[a] for a in range(40) for b in range(40)) > 180 - RD.SHORT_DEG / 4


def test_a_failed_check_counts_only_if_it_was_kept_while_waiting():
    f = {"fails": ["a touch that is not allowed (arm_arm)"]}
    both = {**WAITED, "s28178 t4": {**WAITED["s28178 t4"], **f}}
    assert say(scaled(0.6, s28178_t4=f), both)["word"] == "SQUARING HELPS" and say(scaled(0.6, s28178_t4=f))["word"] == "SQUARING DOES HARM"
    fine = {"turn_error_deg": 2.0, "pen_cubie_mm": 0.5, "rollback_rot_deg": 1.0, "rollback_state_unchanged": True, **{f"{k}_max": 0 for k in RD.TOUCHES}}
    assert RD.fails(fine, {"pen_pad": 1.0, "arm_arm": 0}) == [] and RD.fails(fine, {"arm_arm": 1}) == ["a touch that is not allowed (arm_arm)"]


def test_the_limits_are_g4s_own():
    text = (HERE.parents[1] / "src/rubiknetic/cube_physics/scored.py").read_text(encoding="utf-8")
    assert f'"turn_error_deg": {RD.G4_TURN_DEG},' in text and f'"penetration_mm": {RD.G4_PRESS_MM},' in text and f'"nontarget_drift_deg": {RD.LIMITS["drift"][0]},' in text


@pytest.mark.parametrize("done,counts", [({"squared": {"refused": "the angle is too large"}}, False), ({"squared": {"refused": None, "left_deg": 0.6}}, False), ({"squared": {"refused": None, "left_deg": 0.4}}, True), ({}, True)])
def test_a_hand_that_was_not_squared_does_not_count_even_if_the_turn_broke(done, counts):
    v = RD.values({"failed": "NumericalFailure", "done": done, "copy": "squared"}, {})
    assert v["counts"] is counts and ("broke" in v) is counts


def test_the_pieces_before_the_turn_are_told_beside_the_core():
    one = np.array([np.eye(3)] * 26)
    core = M.turn(deg([0, 0, 1.0]))
    straight = np.array([core.T @ np.eye(3)] * 26)                                                                       # the core leans by 1, the pieces lie straight in the hand
    after = np.array([rz(180) @ p for p in straight[:8]] + list(straight[8:]))
    z = {"row_R_A": np.array([np.eye(3)] * 2), "row_R_cube": np.array([core, core]), "row_pieces": np.array([straight, after])}
    p = RD.layers(z, 0, 1)
    assert p["core stands before"] == pytest.approx(1.0) and p["stand before"]["count"] == 18 and abs(p["stand before"]["largest"]) < 1e-9
    z["row_pieces"] = np.array([one, one])                                                                               # the cube leans as a whole
    assert RD.layers(z, 0, 1)["stand before"]["smallest"] == pytest.approx(1.0)


def test_reading_opens_nothing_if_a_flight_is_missing(tmp_path):
    fly(tmp_path / "s28173")
    (tmp_path / "ENDED").write_text("x")
    for p in (tmp_path / "s28173").glob("SEALED*"):
        p.chmod(0)
    assert read(tmp_path).returncode == 0
    rep = json.loads((tmp_path / "REPORT.json").read_text())
    assert rep["word"] == "NOT DECIDED" and "turns" not in rep and "s28178" in rep["why"][0]


def test_the_chances_on_the_page_are_the_reckoned_ones():
    o = json.loads((HERE / "results/rule_chances.json").read_bytes())
    assert {n: [round(v["drift"], 2), round(v["twist"], 2)] for n, v in WAITED.items()} == {n: [round(a, 2), round(b, 2)] for n, (a, b) in o["turns"].items()}
    page = (HERE / "READING_RULES.md").read_text(encoding="utf-8")
    order = ("NOT DECIDED", "SQUARING DOES HARM", "SQUARING HELPS", "SQUARING DOES NOT HELP")
    for noise, short in (("drift 0.02, twist 0.05", "0.02, 0.05"), ("drift 0.05, twist 0.10", "0.05, 0.10"), ("drift 0.05, twist 0.15", "0.05, 0.15"), ("drift 0.09, twist 0.30", "0.09, 0.30")):
        cells = [" / ".join(f"{o['words'][c][noise][w]:.0f}" for w in order) for c in ("nothing changes", "every drift 40 % smaller", "only s28173 t14 gets better (0.3)", "every drift 40 % smaller, every twist 0.3 larger")]
        assert f"| {short} | " + " | ".join(cells) + " |" in page, cells
    line = o["twist line, percent broken although no twist changes"]
    assert [round(x["1.05"]) for x in line.values()][0] == 19 and max(x["1.05"] for x in line.values()) < 44 and [round(x["1.3"]) for x in list(line.values())[:3]] == [0, 1, 5]


# ---- the launcher ----------------------------------------------------------------------------------------------------------------------------------------------------------------------
def test_a_row_with_another_checksum_is_refused(tmp_path):
    f = tmp_path / "log.md"
    f.write_text(ROW.replace(" | APPROVED", f"; commit {'a1' * 20} | APPROVED"))
    assert L.approved("P-900", f) is None                                          # a commit's 40 signs are no checksum of 16
    for other in (ROW.replace(L.programs(), "0123456789abcdef"), ROW.replace(" | APPROVED", " and 0123456789abcdef | APPROVED")):
        f.write_text(other)
        assert "another checksum" in L.approved("P-900", f)


@pytest.mark.parametrize("instead", ["", "<checksum>", "a1" * 20])
def test_a_row_without_a_checksum_is_refused(tmp_path, instead):
    f = tmp_path / "log.md"
    f.write_text(ROW.replace(L.programs(), instead))
    assert ("unfilled" if "<" in instead else "no checksum") in L.approved("P-900", f)


def test_only_the_run_clone_flies(tmp_path):
    assert "not the run clone" in L.right_place(tmp_path)
    (tmp_path / ".git").write_text("gitdir: elsewhere")
    assert L.right_place(tmp_path)
    (tmp_path / ".git").unlink()
    (tmp_path / ".git").mkdir()
    for head, ok in (("ref: refs/heads/main", False), (f"ref: refs/heads/{L.BRANCH}", True)):
        (tmp_path / ".git/HEAD").write_text(head + "\n")
        assert (L.right_place(tmp_path) is None) is ok
    assert f"--branch {L.BRANCH} " in (HERE / "make_clone.sh").read_text()


@pytest.mark.parametrize("busy,tried,code", [(None, ["dry", "load"], 0), ("another program of this project is running: 77 run.py", ["dry"], 2)])
def test_check_loads_no_mujoco_while_something_flies(tmp_path, capsys, busy, tried, code):
    done = []
    assert L.check(Path("x.py"), tmp_path, lambda: busy, lambda: busy, lambda cmd, **_: done.append(cmd[3]) or NS(stdout="", stderr="", returncode=0)) == code
    out = capsys.readouterr().out
    assert done == tried and ("NOT COMPLETE" in out) is bool(busy) and L.programs() in out


ROW = f"| P-900 | **Copies.** rules `experiments/D78_square_hand/READING_RULES.md`, programs {L.programs()} | APPROVED by the user 2027-01-02 |\n"


def test_approval(tmp_path):
    f = tmp_path / "log.md"
    f.write_text(ROW)
    assert L.approved("P-900", f) is None and "needs" in L.approved(None, f) and "exactly one" in L.approved("P-901", f)
    for bad in (ROW.replace("APPROVED by the user 2027-01-02", "RECORDED"), ROW.replace("READING_RULES", "RULES"), ROW.replace("Copies.", "<date>"), ROW + ROW):
        f.write_text(bad)
        assert L.approved("P-900", f)


def test_the_drafted_row_with_the_question_as_asked_passes(tmp_path):
    page = (HERE / "LOG_ROW_DRAFT.md").read_text(encoding="utf-8")
    asked = "May I run the 4.5-hour simulation test of the straightened hand on this laptop, after tonight's practice tours have been evaluated?"
    row = next(x for x in page.splitlines() if x.startswith("| P-"))
    assert f'"{asked}"' in page
    for a, b in (("<number>", "900"), ("<date>", "2027-01-01"), ("<the question as asked>", asked), ("<the answer, word for word>", "Yes"), ("<what and when>", "seven turns instead of five, 2027-01-01"), ("<checksum>", L.programs()), ("<yyyy-mm-dd>", "2027-01-01")):
        assert row.count(a) == 1, a
        row = row.replace(a, b)
    f = tmp_path / "log.md"
    f.write_text(row + "\n")
    assert L.approved("P-900", f) is None


def test_the_card_names_the_checksum():
    assert f"**`{L.programs()}`**" in (HERE / "RUN_CARD.md").read_text(encoding="utf-8")


def start(monkeypatch, out, *more):
    monkeypatch.setattr(L, "OUT", out)
    monkeypatch.setattr(L, "right_place", lambda: None)
    monkeypatch.setattr(L, "approved", lambda row: None)
    monkeypatch.setattr(L, "not_now", lambda: "a stand-in says no")
    monkeypatch.setattr(L.Launch.__init__, "__defaults__", (out, *L.Launch.__init__.__defaults__[1:]))
    monkeypatch.setattr(L.alone, "__defaults__", (out,))
    monkeypatch.setattr(sys, "argv", ["launch.py", "--approval", "P-900", "--programs", L.programs(), *more])
    return L.main()


def test_a_power_cut_during_the_reading_is_read_at_the_second_start(tmp_path, monkeypatch, capsys):
    for j in S.plan()["jobs"]:
        fly(tmp_path / j, S.plan()["jobs"][j]["tags"], job=j)
    (tmp_path / "ENDED").write_text("first reason\n")
    (tmp_path / "REPORT.json.part").write_text("{")
    assert start(monkeypatch, tmp_path) == 0
    rep = json.loads((tmp_path / "REPORT.json").read_text())
    assert rep["word"] == "SQUARING HELPS" and rep["ended"] == "first reason" and not (tmp_path / "HOURS.jsonl").exists()
    assert start(monkeypatch, tmp_path) == 2 and "it has ended and is read" in capsys.readouterr().out


@pytest.mark.parametrize("more", [(), ("--end", "why")])
def test_a_second_window_is_refused_and_counts_nothing(tmp_path, monkeypatch, capsys, more):
    a = L.Launch(tmp_path)
    a.note(job="s28173", begin=0)
    first = L.alone(tmp_path)
    assert first and start(monkeypatch, tmp_path, *more) == 2 and "another window" in capsys.readouterr().out
    assert len(a.lines()) == 1 and not (tmp_path / "ENDED").exists()
    first.close()
    assert start(monkeypatch, tmp_path) == 2 and "stand-in says no" in capsys.readouterr().out and len(a.lines()) == 2


def test_practice_tours_go_first(tmp_path):
    logs = tmp_path / "kit/logs"
    assert "not there" in L.tours_open(logs)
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
    assert a.go() == 4 and a.finished("s28173") and not a.finished("s28178")
    assert a.go() == 0 and [(a.out / f"tries_{i}").read_text() for i in range(3)] == ["s28173", "s28178", "s28178"]
    rep = json.loads((a.out / "REPORT.json").read_text())
    assert rep["word"] == "NOT DECIDED" and "s28173 t2 flown" in rep["why"]                                                 # the stand-in writes no sealed file
    text = (a.out / "PROGRESS.txt").read_text()
    assert text.count("start") == 3 and "drift" not in text and "twist" not in text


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
    a.note(job="s28173", begin=0)
    (a.out / "s28173.alive").write_text("7200")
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
    for w in (*RD.WORDS, "at most 2/3", "at most 0.8", "at least three of the four bad turns", "more than 1.3 times as large", "more than 0.10 or the twist by more than 0.25", "worse by more than 0.2 degrees of drift (limit 1.0) or 0.3 of twist (limit 2.0)", "more than 0.1 degrees or 0.1 mm", "more than 0.1 degrees on average", "more than 0.5 degrees are left", "9.0 hours", *(f"{t}" for t in ("s28173 t2, s28173 t14, s28178 t4, s28178 t16", "s28173 t10, s28178 t8, s28178 t10"))):
        assert w in page, w
    assert (RD.DRIFT_SHARE, RD.WITHOUT_LARGEST, RD.FEWER_TURNS, RD.TWIST_SHARE, RD.GOOD_DRIFT, RD.LIMITS, RD.RESTLESS, RD.MOVED_DEG, RD.MOVED_MM, RD.LEFT_DEG, S.plan()["cap_h"]) == (2 / 3, 0.8, 3, 1.3, 0.1, {"drift": (1.0, 0.2), "twist": (2.0, 0.3)}, {"drift": 0.10, "twist": 0.25}, 0.1, 0.1, 0.5, 9.0)
    for old in ("THE LEAN IS THE CAUSE", "ONLY BOTH TOGETHER", "NEITHER"):
        assert old not in page and old not in (HERE / "read.py").read_text(encoding="utf-8")


def test_the_hours_on_the_card():
    sim = sum(x["sim_s"] for x in S.plan()["jobs"].values())
    assert sim == 1109 and round(sim * 13.5 / 3600, 1) == 4.2 and "1,109 | **4.2**" in (HERE / "RUN_CARD.md").read_text(encoding="utf-8")
