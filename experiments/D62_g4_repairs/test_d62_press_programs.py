"""D62, pressing (P): the programs, rehearsed without a simulation step. MuJoCo is blocked. Real things used: the frozen tour's text, G4's own judge, records of rounds 2 and 3 (D61_PR3_ROOT), the cube's own
``Observation``, real forks, real files. Made up: arm B, the pressing's phases, all numbers of the pressing."""
import sys

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import ast  # noqa: E402
import copy  # noqa: E402
import hashlib  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import signal  # noqa: E402
from pathlib import Path  # noqa: E402
from types import SimpleNamespace as NS  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path[:0] = [str(HERE), str(REPO / "src")]
import press_files as F  # noqa: E402
import press_hooks as H  # noqa: E402
import press_read as Q  # noqa: E402
import press_replay as J  # noqa: E402
import press_rule as P  # noqa: E402

ROOT = Path(os.environ.get("D61_PR3_ROOT", "/mnt/c/dev/Rubiknetic"))
CALIB = {"calib_width_m": 0.057, "theta_at_calib_width_rad": 0.3383, "d_opening_d_theta_m_per_rad": -0.10285, "tendon_force_per_grip_N": 0.10285, "spring_tau_at_calib_Nm": 0.22817, "kp": 102.852}
FIXED = {"qcage": 0.30, "mass_kg": 0.0901, "sf": 3, "ways": {"+x": ["down", "up"], "+y": ["palm"], "-y": ["palm"]}}
CELL = {"name": "test", "hold_n": 6.0, "after_mm": 0.6}
ENV = {"calib": CALIB, "close_rate": 1.0, "drive_max": 0.8, "approach": 0.04, "depth": 0.025}


# ---- the tour's text --------------------------------------------------------------------------------------------------------------------------------------
def test_the_tour_is_the_frozen_one_with_nine_lines_added():
    old = (REPO / J.FROZEN).read_text(encoding="utf-8")
    assert J.blob((REPO / J.FROZEN).read_bytes()) == J.blobs()[J.FROZEN]
    new = J.inserted((HERE / "seq_tour_press.py").read_text(encoding="utf-8"), old)
    assert [x.split("#")[0].strip() for x in new] == ["PRESS = None", "if PRESS is not None:", 'rec["press"] = PRESS.describe()', "if PRESS is not None:",
                                                     "PRESS.before_turn((tag, arm, h, run_phase, set_B_pads, pBn, HO.HOLDS[hold], cube_from_A(nomA) - C), (phases, poses, pose_t))",
                                                     "if PRESS is not None:", "PRESS.after_turn(tag, out, (phases, poses, pose_t))", "if PRESS is not None:", 'rec["press_log"] = PRESS.log']


def test_a_changed_or_missing_line_is_noticed():
    old = "a\nb\nc\n"
    assert J.inserted("a\nx\nb\nc\n", old) == ["x"] and J.inserted("a\nB\nc\n", old) is None and J.inserted("a\nc\n", old) is None and J.inserted("b\na\nc\n", old) is None


def test_the_controller_stays_blind():
    """G4's own static test on the new tour, and its list of forbidden names on everything in the pressing."""
    spec = importlib.util.spec_from_file_location("d28_static", REPO / "tests/test_d28_seq_tour_static.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.SRC = HERE / "seq_tour_press.py"
    for name in ("test_controller_functions_never_name_cube_state", "test_stop_decisions_use_robot_signals_only", "test_turn_stop_reads_jam_stop_and_r2_only", "test_online_rules_read_monitor_samples_and_b_encoder_only",
                 "test_p184_a_separated_reads_monitor_sample_only", "test_p185_audit_helpers_called_only_on_existing_readings", "test_p185_nothing_steps_after_the_end_reading"):
        getattr(m, name)()
    assert not m._names(ast.parse((HERE / "press_hooks.py").read_text(encoding="utf-8"))) & (m.FORBIDDEN | m.AUDIT_VERDICTS | {"mj_contactForce", "sensordata", "trace"})


# ---- arm B's push on a made-up cube -----------------------------------------------------------------------------------------------------------------------
class Places:
    """The places of the bodies: only the two grippers may be asked for."""

    def __init__(self, values):
        self.values = values

    def __getitem__(self, k):
        if k not in self.values:
            raise AssertionError(f"the controller asked for body {k}")
        return self.values[k]


class World:
    """Arm B follows its target with a lag (joint friction). During the push a cube face stands ``wall`` metres away in every direction and gives way under more than ``yields`` newtons."""

    def __init__(self, approach, normal, wall=0.002, yields=8.0, lag=0.002):
        R = np.stack([np.cross(normal, approach), normal, approach], 1).astype(float)
        self.wall, self.yields, self.lag, self.calls, self.k = wall, yields, lag, [], 0
        self.d = NS(xmat=Places({"A": R.ravel()}), xpos=Places({"B": np.array([0.6, 0, 0.3])}), ctrl={"gA": 0.8, "gB": 0.05}, qpos={3: 0.336})
        self.arm = NS(d=self.d, m=NS(opt=NS(timestep=0.0005)), baseA="A", bodyB="B", gA="gA", gB="gB", p_d=np.array([0.6, 0, 0.3]), integ=True, th_open=0.0458, secs=lambda s: int(round(s / 0.0005)))
        self.h = NS(phase="", mon=NS(samples={}, every=10), step=self.step, secs=self.arm.secs, qgA=3)
        self.rng = np.random.default_rng(1)

    def step(self, n=1):
        for _ in range(n):
            self.k += 1
            pushing = self.h.phase.startswith("SQ4")
            hand = self.d.xpos.values["B"]
            err = self.arm.p_d - hand
            size = np.linalg.norm(err)
            hand = hand + err * max(0.0, 1 - (self.lag if pushing else 0.0) / max(size, 1e-12)) * 0.05
            force = np.zeros(3)
            for s in self.faces if pushing else ():
                deep = float((hand - self.middle) @ np.array(s)) - self.faces[s]
                if deep > 0:
                    f = min(deep * 20000, self.yields)
                    self.faces[s] += max(0.0, deep - f / 20000)
                    force = -f * np.array(s)
            self.d.xpos.values["B"] = hand
            if self.k % 10 == 0:
                self.h.mon.samples.setdefault(self.h.phase, []).append({"f": force + np.array([0.3, -0.2, 9.0]) + self.rng.normal(0, 0.1, 3)})

    def run_phase(self, name, fn):
        self.calls.append(name)
        self.h.phase = name
        self.middle, self.faces = self.arm.p_d.copy(), {tuple(s): self.wall for s in np.vstack([np.eye(3), -np.eye(3)])}
        fn()

    def press(self, p, tag="t4"):
        p.before_turn(tag, self.arm, self.h, self.run_phase, lambda axis: self.calls.append(axis) or {"pads": axis}, np.array([0.56, 0, 0.3]), 0.014, np.array([0, 0.001, 0]))
        return p.log[tag]


SIDES = {"+x": ((1, 0, 0), (0, 1, 0), "z"), "+y": ((0, 1, 0), (0, 0, 1), "y"), "-y": ((0, -1, 0), (0, 0, 1), "y")}


@pytest.mark.parametrize("side", SIDES)
def test_the_pressing_from_start_to_end(side):
    """Arm A holds from the side opposite to the turn, so on the turn's side its approach points towards that side."""
    a, n, pads = SIDES[side]
    w = World(a, n)
    lg = w.press(H.Press(CELL, FIXED, ENV))
    assert w.calls == ["SQ1_t4", pads, "SQ2_t4", "SQ3_t4", "SQ4_t4", "SQ5_t4", "SQ6_t4"] and lg["side"] == side and lg["b_pads"] == pads
    assert len(lg["pushes"]) == (2 if side == "+x" else 1) and lg["contact"]
    for p, name in zip(lg["pushes"], FIXED["ways"][side]):
        assert np.allclose(p["way"], H.way(name, a)) and p["end"] == "went the way" and abs(p["felt_at_mm"] - 2.0) < 0.3 and 0.6 <= p["after_mm"] < 0.75 and 6 < p["most_n"] < 9
    assert w.d.ctrl["gA"] == pytest.approx(0.8) and w.d.ctrl["gB"] == pytest.approx(0.0458) and w.arm.integ                       # arm A holds firmly again, B is open
    assert abs(lg["a_holds_n"] - 6.0) < 1e-6 and w.arm.p_d[0] == pytest.approx(0.56 - 0.011 + 0.04)


def test_no_contact_is_seen_and_ends_at_the_reach():
    a, n, _ = SIDES["-y"]
    lg = World(a, n, wall=0.02).press(H.Press(CELL, FIXED, ENV))
    p = lg["pushes"][0]
    assert p["end"] == "no contact" and p["felt_at_mm"] is None and not lg["contact"] and 4.9 < p["went_mm"] < 5.6


def test_the_push_does_not_need_to_know_where_the_cube_is():
    a, n, _ = SIDES["-y"]
    for wall in (0.0005, 0.002, 0.004):
        p = World(a, n, wall=wall).press(H.Press(CELL, FIXED, ENV))["pushes"][0]
        assert abs(p["felt_at_mm"] - wall * 1e3) < 0.3 and 0.6 <= p["after_mm"] < 0.75


@pytest.mark.parametrize("cell, fixed", [({"hold_n": 0.5}, {}), ({"after_mm": 0}, {}), ({"after_mm": 2.6}, {}), ({"more": 1}, {}), ({}, {"qcage": 0.2}), ({}, {"ways": {"+x": ["palm"], "+y": ["palm"], "-y": ["palm"]}}),
                                         ({}, {"ways": {"+x": [], "+y": ["palm"], "-y": ["palm"]}})])
def test_wrong_settings_are_refused(cell, fixed):
    with pytest.raises(H.ConfigError):
        H.Press({**CELL, **cell}, {**FIXED, **fixed}, ENV)


# ---- a made-up tour that goes through the real branching, saving and reading --------------------------------------------------------------------------------
need = pytest.mark.skipif(not (ROOT / "experiments/E9_scored_g4/pilot_r3/run/results/PR3/s28163.json").is_file(), reason="the records are not here")


@pytest.fixture(scope="module")
def C():
    return Q.criteria(ROOT)


def observation():
    from rubiknetic.cube_logic.geometric import GeometricCube
    from rubiknetic.cube_logic.observe import observe
    c = GeometricCube()
    return observe(c.positions + 0.003, c.rotations.astype(float))


def about(axis, deg):
    from joint_kinematics import about as rot
    return rot(np.array(axis, float), np.radians(deg))


CLEAN = {"unsupported_steps": 0, "robot_cube_nonpad": 0, "arm_arm": 0, "robot_table": 0, "robot_stand": 0, "robot_block": 0, "cube_stand": 0, "pen_cubie": np.float64(0.1)}


class Tour:
    """Plays a recorded tour back phase by phase with the record's own places, and asks ``PRESS`` as the real tour does. ``turned``: degrees by which the pressing turns the cube about A's pad normal."""

    def __init__(self, rec, press, turned=0.3, shift=0.2, spoil=None):
        self.rec, self.press, self.turned, self.shift, self.spoil = rec, press, turned, shift, spoil
        self.h = NS(trace=[], d=NS(time=np.float64(0)), phase="", arm=NS(sim=NS(violations=[], numerical_failures=[])))
        self.phases, self.poses, self.pose_t, self.turn_logs = {}, {}, {}, {}

    def set(self, name, p, R, phase, seconds=1.0, b=None):
        for _ in range(5):
            self.h.d.time += seconds / 5
            x = np.zeros(28)
            x[0], x[3:7], x[7:10] = self.h.d.time, (19.0, 18.0, 0, 0), p
            self.h.trace.append(x)
        self.phases[name], self.pose_t[name] = phase, float(self.h.d.time)
        self.poses[name] = {"A": (np.array(p) * 1e-3, np.array(R)), "B": (np.array(b["p_mm"]) * 1e-3, np.array(b["R"])) if b else (np.array(p) * 1e-3, np.array(R)), "res": 0.4}

    def pressing(self, tag, log):
        last = list(self.poses)[-1]
        p, R = np.array(self.poses[last]["A"][0]) * 1e3, self.poses[last]["A"][1]
        for i in range(1, 7):
            on = i >= 4
            self.set(f"SQ{i}_{tag}", p + (np.array([self.shift, 0, 0]) if on else 0), about([0, 1, 0], self.turned) @ R if on else R, dict(CLEAN), 2.0)
        log[tag] = {"side": "-y", "b_pads": "y", "pushes": [{"way": [0, 1, 0], "felt_at_mm": 2.0, "most_n": 7.0, "went_mm": 2.6, "after_mm": 0.6, "end": "went the way"}], "contact": True, "a_holds_n": 6.0}
        if self.spoil:
            self.spoil(self, tag)

    def play(self):
        pe = self.rec["phase_end_core_pose"]
        for name in self.rec["phases"]:
            if name.startswith("TP_"):
                self.press.before_turn((name[3:], self.h.arm, self.h, None, None, None, None, None), (self.phases, self.poses, self.pose_t))
            self.set(name, pe[name]["A"]["p_mm"], pe[name]["A"]["R"], copy.deepcopy(self.rec["phases"][name]), b=pe[name]["B"])
            if name.startswith("TR_"):
                tag = name[3:]
                out = copy.deepcopy(self.rec["turn_logs"][tag])
                out["move"]["obs"], out["move"]["core_rot_deg"] = observation(), np.float64(out["move"]["core_rot_deg"])                # real object types of a turn
                self.turn_logs[tag] = out
                self.press.after_turn(tag, out, (self.phases, self.poses, self.pose_t))


class FakePress:
    def __init__(self, cell, tour):
        self.cell, self.tour, self.log = cell, tour, {}

    def describe(self):
        return {"cfg": self.cell}

    def before_turn(self, tag, *_):
        self.tour().pressing(tag, self.log)


def rehearse(tmp: Path, job: str, spoil=None, same=True, **kw):
    """Runs one job of a small plan in a process of its own, as the launcher would; returns its exit code."""
    j = J.job_of(job, tmp)
    rec, folder, box = Q.record(ROOT, j["round"], j["tour"]), tmp / job, {}
    pid = os.fork()
    if pid == 0:
        code = 99
        try:
            d = J.Director(lambda cell: FakePress(cell, lambda: box["t"]), j["cells"], j.get("tags"), j.get("with_turn", True), lambda h, tag, audit: {"same": same}, folder,
                           {"job": job, "round": j["round"], "tour": j["tour"], "unscored": True, "plan_sha256": rec["plan_sha256"]})
            t = box["t"] = Tour(rec, d, spoil=spoil, **kw)
            try:
                t.play()
                pe = {k: {"t": t.pose_t[k], **{s: {"p_mm": [float(x) * 1e3 for x in v[s][0]], "R": np.asarray(v[s][1]).tolist()} for s in ("A", "B")}} for k, v in t.poses.items()}
                logs = {k: {**v, "move": {a: b for a, b in v["move"].items() if a != "obs"}} for k, v in t.turn_logs.items()}
                F.save(folder, "tour", {**rec, "phases": t.phases, "phase_end_core_pose": pe, "turn_logs": logs, "press": d.describe(), "press_log": d.log, "identity": d.identity, "failed": None, "cell": j["cells"][0],
                                        "tour": j["tour"]}, {"tr": np.array(t.h.trace), "phases": np.array(["x"])})
            except J.StopTour:
                F.write(folder / "replay.json", b"{}\n")
            code = 0
        finally:
            os._exit(code)
    return os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])


@pytest.fixture
def small(tmp_path, monkeypatch):
    """The plan of the page, cut down: one settings job, one twist job, one whole tour."""
    full = json.loads((HERE / "press_plan.json").read_bytes())
    p = {**full, "cells": full["cells"][-2:], "jobs": {"trial": full["jobs"]["trial"], "settings": {"kind": "settings", "round": "PR2", "tour": "s28158", "tags": ["t4", "t6"], "cells": "all", "with_turn": False, "sim_s": 10},
                                                       "twist": {"kind": "twist", "round": "PR2", "tour": "s28154", "tags": ["t4", "t6", "t8"], "cells": "chosen", "with_turn": True, "sim_s": 10},
                                                       "whole": {"kind": "whole", "round": "PR3", "tour": "s28164", "cells": "chosen", "sim_s": 10}}}
    f = tmp_path / "press_plan.json"
    f.write_text(json.dumps(p))
    monkeypatch.setattr(J, "PLAN", f)
    return tmp_path


def choose_first(tmp: Path) -> None:
    (tmp / "CHOSEN.json").write_text(json.dumps({"name": J.plan()["cells"][0]["name"], "plan_sha256": hashlib.sha256(J.PLAN.read_bytes()).hexdigest()}))


@need
def test_a_branch_is_saved_read_and_judged(small, C):
    assert rehearse(small, "trial") == 0
    assert Q.check(C, ROOT, small, "trial") == ([], [])
    (r,) = Q.branches(C, ROOT, small, "trial")
    old = Q.record(ROOT, "PR2", "s28158")["turn_logs"][r["tag"]]["move"]["core_rot_deg"]
    assert r["press_deg"] == pytest.approx(0.3) and r["shift_mm"] == pytest.approx(0.2) and r["turn_deg"] == old == r["without_deg"] and P.faults(r) == [] and r["smallest_force_n"] == 18.0
    raw = json.loads((small / "trial" / f"{r['tag']}__{r['cell']}.json").read_bytes())
    assert raw["turn"]["move"]["obs"]["type"] == "Observation" and raw["identity"] == {"same": True} and raw["start"].startswith("Z_")


@need
def test_the_trial_says_whether_the_force_model_held_and_shows_no_value(small, monkeypatch, capsys):
    assert rehearse(small, "trial") == 0                                                  # the made-up push of 7 N lies outside the forecast
    monkeypatch.setattr(sys, "argv", ["press_read.py", "check", "--job", "trial", "--code", str(ROOT), "--out", str(small)])
    assert Q.main() == 0
    assert capsys.readouterr().out.splitlines() == ["complete: yes", "force model: REFUTED"]
    (f,) = (small / "trial").glob("*__*.json")
    f.write_text(f.read_text().replace('"most_n": 7.0', '"most_n": 12.0'))
    assert Q.main() == 0 and capsys.readouterr().out.splitlines()[1] == "force model: held"


@need
def test_settings_choice_and_its_file(small, C, monkeypatch, capsys):
    assert rehearse(small, "settings") == 0 and Q.check(C, ROOT, small, "settings") == ([], [])
    res = Q.settings(C, ROOT, small)
    assert res["word"].startswith(("CHOSEN", "STOP")) and len(res["rows"]) == 4
    monkeypatch.setattr(sys, "argv", ["press_read.py", "read", "--step", "settings", "--code", str(ROOT), "--out", str(small)])
    monkeypatch.setattr(P, "STRAIGHTENS", 99.0)
    Q.main()
    assert json.loads(capsys.readouterr().out)["word"] == "CHOSEN" and J.job_of("twist", small)["cells"][0]["name"] == json.loads((small / "CHOSEN.json").read_bytes())["name"]


@need
def test_twist_and_whole_tour_to_the_last_word(small, C):
    choose_first(small)
    for j in ("twist", "whole"):
        assert rehearse(small, j) == 0 and Q.check(C, ROOT, small, j) == ([], []), j
        (small / f"{j}.ok").write_text("x")
    res = Q.reading(C, ROOT, small, True)
    assert res["pressings"] == 9 and res["word"] == "GIVE UP" and res["G"] == 0 and res["stops"] == [] and res["whole_tours"] == [1, 1]           # the played-back turns are the record's own
    json.dumps(F.plain(res))


def bad_phase(**kw):
    return lambda t, tag: t.phases[f"SQ4_{tag}"].update(kw)


@need
@pytest.mark.parametrize("spoil, kw, word", [(bad_phase(unsupported_steps=3), {}, "phase check"), (bad_phase(arm_arm=1), {}, "phase check"), (bad_phase(pen_cubie=0.51), {}, "phase check"), (None, {"turned": 2.1}, "more than 2.0"),
                                             (None, {"shift": 1.1}, "more than 1.0 mm")])
def test_every_hard_stop_of_the_pressing(small, C, spoil, kw, word):
    choose_first(small)
    assert rehearse(small, "twist", spoil=spoil, **kw) == 0
    bad, stops = Q.check(C, ROOT, small, "twist")
    assert bad == [] and any(word in s for s in stops)
    (small / "twist.ok").write_text("x")
    assert Q.reading(C, ROOT, small, True)["word"] == "STOP"


@need
@pytest.mark.parametrize("change, word", [({"core_rot_deg": 2.01}, "2.0 degrees"), ({"nontarget_drift_deg": 1.2}, "drift"), ({"arm_arm_max": 2}, "contacts"), ({"jam_stop": {"t": 1.0}}, "guard"), ({"core_slip_mm": None}, "fields")])
def test_every_hard_stop_of_a_turn(C, change, word):
    old = Q.record(ROOT, "PR3", "s28164")
    tag, log = next(iter(old["turn_logs"].items()))
    new = copy.deepcopy(log)
    new["move"].update(change)
    f = P.faults({"press_deg": 0.1, "shift_mm": 0.1, "phase_failures": [], "turn_deg": new["move"]["core_rot_deg"], "turn_failures": Q.judge_turn(C, new, log["face"], tag, old["phases"], old)})
    assert f and any(word in x for x in f)
    assert Q.judge_turn(C, log, log["face"], tag, old["phases"], old) == []


@need
@pytest.mark.parametrize("change, word", [({"safe_stop": {"k": 3, "op": 5, "reason": "A7d: drop suspected"}}, "safe-stop"), ({"handoffs_completed": 3}, "ops-completed"), ({"unsupported_steps_total": 4}, "support"),
                                          ({"residual_end_max_deg": 4.5}, "residual")])
def test_every_hard_stop_of_a_whole_tour(small, C, change, word):
    choose_first(small)
    assert rehearse(small, "whole") == 0
    r, z = F.load(small / "whole", "tour")
    for f in (small / "whole").iterdir():
        f.unlink()
    F.save(small / "whole", "tour", {**r, **change}, z)
    bad, stops = Q.check(C, ROOT, small, "whole")
    assert bad == [] and any(word in s for s in stops)


@need
def test_files_that_are_broken_or_lack_something(small, C):
    assert rehearse(small, "trial") == 0
    folder = small / "trial"
    (name,) = [f.stem for f in folder.glob("*__*.json")]
    good = (folder / f"{name}.json").read_text()
    tag = json.loads(good)["tag"]

    def lack(**kw):
        (folder / f"{name}.json").write_text(json.dumps({**json.loads(good), **kw}))
        return Q.check(C, ROOT, small, "trial")[0]
    assert lack() == [] and all(lack(**{k: v}) for k, v in (("log", None), ("turn", None), ("poses", {}), ("phases", {}), ("sim_s", None), ("identity", None)))
    p = json.loads(good)["poses"]
    p[f"SQ6_{tag}"]["A"]["R"][0][0] = float("nan")
    assert lack(poses=p)
    assert lack(failed="NumericalFailure: x") == []                                       # a simulation that came apart is a complete result
    (folder / f"{name}.json").write_text(good[:-50])
    assert Q.check(C, ROOT, small, "trial")[0]
    (folder / f"{name}.json").write_text(good)
    (folder / f"{name}.npz").write_bytes(b"PK")
    assert Q.check(C, ROOT, small, "trial")[0]
    (folder / f"{name}.npz").unlink()
    assert Q.check(C, ROOT, small, "trial")[0]


@need
def test_a_replay_that_differs_a_killed_and_an_unsaved_branch(small):
    assert rehearse(small, "trial", same=False) == J.BROKEN and not (small / "trial").exists()
    assert rehearse(small, "trial", spoil=lambda t, tag: os.kill(os.getpid(), signal.SIGKILL)) == J.KILLED

    def half(t, tag):
        del t.poses[f"SQ3_{tag}"]
    assert rehearse(small, "trial", spoil=half) == J.NOT_SAVED


def test_an_existing_file_is_never_replaced(tmp_path):
    F.write(tmp_path / "a.json", b"1")
    with pytest.raises(FileExistsError):
        F.write(tmp_path / "a.json", b"2")
    assert [f.name for f in tmp_path.iterdir()] == ["a.json"]
