"""D62, aiming (P-243): angle table, hand, replay, saving, reading, without a simulation step. MuJoCo is blocked. Real: the frozen tour's text, G4's judge, the records and plans, the cube's own ``Observation``, forks, files.
Made up: how the cube answers to the turned hand."""
import sys

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import ast  # noqa: E402
import copy  # noqa: E402
import hashlib  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import signal  # noqa: E402
from pathlib import Path  # noqa: E402
from types import SimpleNamespace as NS  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path[:0] = [str(HERE), str(REPO / "src")]
import aim_hand as H  # noqa: E402
import aim_read as Q  # noqa: E402
import aim_replay as A  # noqa: E402
import aim_table as T  # noqa: E402
import press_files as F  # noqa: E402
import press_read as PQ  # noqa: E402
import press_replay as J  # noqa: E402

ROOT = Path(os.environ.get("D61_PR3_ROOT", "/mnt/c/dev/Rubiknetic"))
need = pytest.mark.skipif(not (ROOT / "experiments/E9_scored_g4/pilot_r3/run/results/PR3/s28163.json").is_file(), reason="the records are not here")
TABLE = json.loads(T.TABLE.read_bytes())
SENTENCE = "taken from the simulation's true cube pose in earlier runs (D10, PR2), not measured by a robot"


# ---- the table ------------------------------------------------------------------------------------------------------------------------------------------------
@need
def test_the_table_does_not_need_the_records_of_round_3(monkeypatch):
    seen, read = [], Path.read_bytes

    def guarded(self):
        seen.append(str(self))
        if "pilot_r3" in str(self) and "compiled" not in str(self):
            raise AssertionError(f"a record of round 3 was opened: {self}")
        return read(self)
    monkeypatch.setattr(Path, "read_bytes", guarded)
    data = T.as_bytes(T.make(ROOT))
    assert data == read(T.TABLE) and hashlib.sha256(data).hexdigest() == (HERE / "aim_table.sha256").read_text().split()[0]
    assert any("PR2/s28152.json" in s for s in seen) and not any("/PR3/" in s for s in seen)


def test_the_table_is_the_one_of_the_page():
    """Two programs that share nothing: this table, and the reviewer's scripts behind results/aim_numbers_2026-12-24.json."""
    old = json.loads((HERE / "results/aim_numbers_2026-12-24.json").read_bytes())
    for r in TABLE["rows"]:
        o = old["hand"][f"{r['tour']} {r['tag']}"]
        assert np.allclose(np.round(r["hand_deg"][:2], 2), o["hand_across_and_about_pad_normal_deg"]) and r["hand_deg"][2] == 0 and (r["side"], r["move"]) == (o["side"], o["move"]) and round(r["without_limit_deg"], 2) == o["without_the_limit_deg"]
    n, m = TABLE["fixed_numbers"], old["fixed_numbers_from_D10_and_PR2"]
    assert round(n["half_turn"]["slope"], 2) == m["slope_of_twist_on_crookedness"] and np.allclose(np.round(n["kept_through_a_pair"], 2), m["kept_through_a_pair_room_xyz"])
    assert all(np.linalg.norm(r["hand_deg"]) <= T.LIMIT + 1e-3 for r in TABLE["rows"]) and [(r["step"], r["tour"], r["tag"]) for r in TABLE["rows"]] == [("trial", "s28171", "t2"), ("step1", "s28164", "t2"), ("step1", "s28164", "t6"), ("step1", "s28163", "t4"), ("step1", "s28163", "t8")]


def test_every_text_carries_the_sentence():
    for f in ("aim_table.py", "aim_hand.py", "aim_replay.py", "aim_read.py", "RUN_CARD_AIM.md"):
        assert SENTENCE in " ".join((HERE / f).read_text(encoding="utf-8").split()), f
    assert SENTENCE in TABLE["what"] and SENTENCE in Q.SENTENCE


# ---- the hand -------------------------------------------------------------------------------------------------------------------------------------------------
def test_angle_zero_changes_not_a_bit():
    p, R = np.array([0.5, 0.1714993998, 0.3]), np.linalg.qr(np.random.default_rng(0).normal(size=(3, 3)))[0]
    a, b = H.turned(p, R, np.array([0.5001, 0.0002, 0.2999]), [0.0, 0.0, 0.0])
    assert a is p and b is R


def test_the_hand_turns_about_the_believed_centre_and_the_cube_lies_the_other_way():
    R, C = np.array([[1.0, 0, 0], [0, 0, 1], [0, -1, 0]]), np.array([0.5003, -0.0004, 0.3002])
    p, h = np.array([0.5, -0.1715, 0.3]), np.array([0.6, -0.8, 0.0])
    p1, R1 = H.turned(p, R, C, h)
    assert np.allclose(R1.T @ (C - p1), R.T @ (C - p), atol=1e-12) and np.linalg.norm(p1 - p) < 3.1e-3          # the centre stays where it was in the hand; the hand's base moves by 3 mm at most
    cube = np.eye(3)
    assert np.allclose(Q.rotation(R1.T @ cube, R.T @ cube), -h, atol=1e-6)                                       # a cube that does not move lies by minus the angle in the turned hand


@pytest.mark.parametrize("bad", [[1.1, 0, 0], [0.8, 0.8, 0], [0, 0, 0.3], [float("nan"), 0, 0], [0.1, 0.1]])
def test_wrong_angles_are_refused(bad):
    with pytest.raises(ValueError):
        H.turned(np.zeros(3), np.eye(3), np.zeros(3), bad)


def test_the_tour_is_the_frozen_one_with_nine_lines_added():
    new = J.inserted((HERE / A.TOUR).read_text(encoding="utf-8"), (REPO / J.FROZEN).read_text(encoding="utf-8"))
    assert [x.split("#")[0].strip() for x in new] == ["AIM = None", "if AIM is not None:", "p1, R1 = AIM.hand(k, p1, R1, C + off)", "if AIM is not None:", "AIM.before_receive(k)", "if AIM is not None:",
                                                     "AIM.audit(h, phases, poses, pose_t, turns, logs, carry_logs)", "if AIM is not None:", "AIM.after_b_receive(k, stop)"]


def test_the_controller_stays_blind():
    spec = importlib.util.spec_from_file_location("d28_static", REPO / "tests/test_d28_seq_tour_static.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.SRC = HERE / A.TOUR
    for name in [n for n in dir(m) if n.startswith("test_") and n not in ("test_p185_runner_interface_in_subprocess",)]:
        if not getattr(m, name).__code__.co_argcount:
            try:
                getattr(m, name)()
            except (FileNotFoundError, ModuleNotFoundError):
                assert "subprocess" in getattr(m, name).__code__.co_names, name
    names = m._names(ast.parse((HERE / "aim_hand.py").read_text(encoding="utf-8")))
    assert not names & (m.FORBIDDEN | m.AUDIT_VERDICTS | {"d", "qpos", "xpos", "xmat", "sensordata", "contact", "samples"})
    hand = next(n for n in ast.walk(ast.parse((HERE / "aim_replay.py").read_text(encoding="utf-8"))) if isinstance(n, ast.FunctionDef) and n.name == "hand")
    assert not m._names(hand) & (m.FORBIDDEN | m.AUDIT_VERDICTS | {"h", "identity", "same", "trace", "places", "logs"})


# ---- a recorded tour played back through the real branching, saving and reading ---------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def C():
    return PQ.criteria(ROOT)


def observation():
    from rubiknetic.cube_logic.geometric import GeometricCube
    from rubiknetic.cube_logic.observe import observe
    c = GeometricCube()
    return observe(c.positions + 0.003, c.rotations.astype(float))


class Tour:
    """Plays a record phase by phase and asks ``AIM`` where the real tour does. In a branch the cube follows the turned hand by ``follow`` (across, normal), and the turn ends ``end`` degrees elsewhere."""

    def __init__(self, rec, aim, follow=(0.5, 0.85), end=0.123456, spoil=None):
        self.rec, self.aim, self.follow, self.end_, self.spoil, self.turn_of = rec, aim, follow, end, spoil, None
        self.h = NS(trace=[], d=NS(time=np.float64(0)), mon=NS(online=[]), arm=NS(sim=NS(violations=[], numerical_failures=[])))
        self.phases, self.poses, self.pose_t, self.turns, self.logs = {}, {}, {}, {}, {}

    def play(self):
        rec, pe, plan = self.rec, self.rec["phase_end_core_pose"], json.loads((ROOT / self.rec["plan"].split("Rubiknetic/", 1)[1]).read_bytes())
        z = np.load(ROOT / f"experiments/E9_scored_g4/pilot_r3/run/results/PR3/{rec['trial_id']}.trace.npz")["tr"]
        on = {}
        for o in rec["online_decisions"]:
            on.setdefault(o["phase"], []).append(o)
        self.aim.audit(self.h, self.phases, self.poses, self.pose_t, self.turns, self.logs, {})
        i = 0
        for name in rec["phases"]:
            t = pe[name]["t"]
            self.h.d.time = np.float64(t)
            n = int(np.searchsorted(z[:, 0], t + 1e-9))
            self.h.trace += list(z[i:n])
            i = n
            P = {s: (np.array(pe[name][s]["p_mm"]) * 1e-3, np.array(pe[name][s]["R"])) for s in ("A", "B")}
            b = self.aim.now if self.aim.role == "branch" else None
            if b and any(b["hand_deg"]) and not name.startswith("T1"):
                f = np.r_[self.follow, 0] * -np.array(b["hand_deg"])
                late = name.startswith(("TURN_", "TR_", "H", "P1", "Z_")) and self.turn_of
                P["A"] = (P["A"][0], H.small_turn(np.r_[0, self.end_, 0] if late else f) @ P["A"][1])
            self.phases[name], self.poses[name], self.pose_t[name] = copy.deepcopy(rec["phases"][name]), {**P, "res": 0.4}, t
            self.h.mon.online += copy.deepcopy(on.get(name, []))
            if name.startswith("TURN_") and b:
                self.turn_of = name[5:]
            if name.startswith("TR_"):
                out = copy.deepcopy(rec["turn_logs"][name[3:]])
                out["move"]["obs"] = observation()
                if b and any(b["hand_deg"]):
                    out["move"]["core_rot_deg"] = np.float64(0.987654321)
                self.turns[name[3:]] = out
            if (m := re.fullmatch(r"T1_(\d+)", name)):
                self.aim.before_receive(int(m[1]))
                p, R = np.array([0.5, 0.17, 0.3]), np.eye(3)
                q = self.aim.hand(int(m[1]), p, R, np.array([0.5, 0, 0.3]))
                turned = q[0] is not p
                assert turned == bool(self.aim.role == "branch" and self.aim.now["k"] == int(m[1]) and any(self.aim.now["hand_deg"]))
            if (m := re.fullmatch(r"([HR])6_(\d+)", name)):
                k = int(m[2])
                self.logs[k] = copy.deepcopy(rec["handoff_logs"][str(k)])
                if self.spoil and self.aim.role == "branch":
                    self.spoil(self, k)
                if m[1] == "H":
                    self.aim.after_b_receive(k, None)
        del plan


def rehearse(tmp: Path, job: str, same=True, whole=True, **kw) -> int:
    j = A.job_of(job)
    rec = PQ.record(ROOT, "PR3", j["tour"])
    pid = os.fork()
    if pid == 0:
        code = 99
        try:
            d = A.Director(j["rows"], j["cells"], lambda h, tag, audit: {"same": same}, tmp / job, {"job": job, "round": "PR3", "tour": j["tour"], "unscored": True, "plan_sha256": rec["plan_sha256"]}, whole_same=lambda h: whole)
            t = Tour(rec, d, **kw)
            try:
                t.play()
            except J.StopTour:
                F.write(tmp / job / "replay.json", b"{}\n")
                code = 0
        finally:
            os._exit(code)
    return os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])


@need
def test_trial_from_the_branch_to_the_last_program(tmp_path, C, monkeypatch, capsys):
    assert rehearse(tmp_path, "trial") == 0
    assert sorted(f.name for f in (tmp_path / "trial").iterdir()) == ["SEALED_t2__aimed.json", "SEALED_t2__aimed.npz", "SEALED_t2__zero.json", "SEALED_t2__zero.npz", "replay.json"]
    assert Q.check(C, ROOT, tmp_path, "trial") == ([], [])
    raw = json.loads((tmp_path / "trial/SEALED_t2__aimed.json").read_bytes())
    assert raw["turn"]["move"]["obs"]["type"] == "Observation" and raw["start"] == "T1_2" and list(raw["phases"])[-1] == "H6_3" and raw["hand_deg"] == TABLE["rows"][0]["hand_deg"]
    zero = json.loads((tmp_path / "trial/SEALED_t2__zero.json").read_bytes())
    assert zero["hand_deg"] == [0, 0, 0] and zero["equal_to_the_record_to_the_end"] is True
    monkeypatch.setattr(sys, "argv", ["aim_read.py", "check", "--job", "trial", "--code", str(ROOT), "--out", str(tmp_path)])
    assert Q.main() == 0 and capsys.readouterr().out == "complete: yes\nhard stop: no\n"


def both(tmp, **kw):
    for j in ("step1_s28164", "step1_s28163"):
        assert rehearse(tmp, j, **kw) == 0


def numbers(x) -> list:
    return [x] if isinstance(x, float) else [v for q in x.values() for v in numbers(q)] if isinstance(x, dict) else [v for q in x for v in numbers(q)] if isinstance(x, list) else []


@need
def test_the_report_after_step_1_and_what_it_must_not_show(tmp_path, C, monkeypatch, capfd):
    both(tmp_path)
    assert all(Q.check(C, ROOT, tmp_path, j) == ([], []) for j in ("step1_s28164", "step1_s28163"))
    monkeypatch.setattr(sys, "argv", ["aim_read.py", "step1", "--code", str(ROOT), "--out", str(tmp_path)])
    assert Q.main() == 0
    text = "".join(capfd.readouterr())
    r = json.loads(text[text.index("{\n"):])
    assert r["word"] == "REPORT" and r["followed_part_per_axis"]["across the pads"] == pytest.approx(0.5, abs=0.01) and r["followed_part_per_axis"]["about the pads' normal"] == pytest.approx(0.85, abs=0.01) and len(r["branches"]) == 4
    for b in r["branches"]:
        assert set(b) == {"tour", "turn", "angle", "hand_turned_deg", "hard_stops", "after arm B has left", "before the turn", "handoffs", "checks_at_the_next_handoff", "foreign_contacts"}
        assert 54 < b["handoffs"]["A receives"]["record"]["grip_width_mm"] < 58 and b["handoffs"]["next: B receives"]["with the angle"]["smallest_force_on_a_pad_N"] > 5
    out = [abs(v) for v in numbers(r)]
    for tour, tags in (("s28164", ("t2", "t6")), ("s28163", ("t4", "t8"))):                                   # neither the record's nor the branch's twist, nor where the cube lay after the turn or the next handoff
        old = PQ.record(ROOT, "PR3", tour)
        for tag in tags:
            raw = json.loads((tmp_path / f"step1_{tour}/SEALED_{tag}__aimed.json").read_bytes())
            k = raw["receive"]
            hidden = [old["turn_logs"][tag]["move"]["core_rot_deg"], raw["turn"]["move"]["core_rot_deg"]]
            for rec, P in ((old, old["phase_end_core_pose"]), (raw, raw["poses"])):
                for p, s in ((f"TURN_{tag}", "A"), (f"TR_{tag}", "A"), (f"H6_{k + 1}", "B"), (f"H6_{k + 1}", "A")):
                    hidden += list(PQ.crooked(np.array(P[p][s]["R"])))
                hidden += list(PQ.twist(P, f"TA_{tag}", f"TURN_{tag}"))
            for v in map(abs, hidden):
                assert v < 1e-6 or not any(abs(v - o) < 1e-6 * max(1, v) for o in out), (tour, tag, v)
    assert "0.98765" not in text and "core_rot" not in text and "twist" in r["not_shown"]


@need
@pytest.mark.parametrize("follow, word", [((0.2, 0.2), "THE HAND DOES NOT CARRY THE CUBE: end"), ((-0.5, -0.5), "THE HAND DOES NOT CARRY THE CUBE: end"), ((0.1, 1.0), "REPORT")])
def test_words_after_step_1(tmp_path, C, follow, word):
    both(tmp_path, follow=follow)
    r = Q.step1(C, ROOT, tmp_path)
    assert r["word"] == word and (follow != (0.1, 1.0) or r["axes_that_hardly_follow"] == ["across the pads"])


def last(t):
    return [p for p in t.phases if p.startswith("H4_")][-1]


SPOIL = {"the re-centring gave up": lambda t, k: [v.update(skipped="error above RECENTRE_MAX") for p, v in t.phases.items() if p == f"Z_t{k - 1}"],
         "the cube was not held": lambda t, k: t.phases[last(t)].update(unsupported_steps=3) if any(p.startswith("H4_") for p in t.phases) else None,
         "a foreign contact": lambda t, k: t.phases[list(t.phases)[-1]].update(arm_arm=1),
         "a turn above 2.0 degrees": lambda t, k: [v["move"].update(core_rot_deg=2.1) for v in t.turns.values()],
         "a receive or release check decided otherwise than in the record": lambda t, k: t.logs[k].update(A7d=[{**t.logs[k]["A7d"][0], "result": "drop"}]) if t.logs[k].get("A7d") else None,
         "the simulation's own audit complains": lambda t, k: t.h.arm.sim.violations.append("x"),
         "the cube moved too far in a handoff": lambda t, k: t.poses.__setitem__(f"R6_{k}", {**t.poses[f"R6_{k}"], "A": (t.poses[f"R6_{k}"]["A"][0] + 0.002, t.poses[f"R6_{k}"]["A"][1])}) if f"R6_{k}" in t.poses else None}


@need
@pytest.mark.parametrize("kind", SPOIL)
def test_every_hard_stop_is_seen_and_named_without_a_value(tmp_path, C, kind, monkeypatch, capsys):
    assert rehearse(tmp_path, "step1_s28164", spoil=SPOIL[kind]) == 0
    bad, kinds = Q.check(C, ROOT, tmp_path, "step1_s28164")
    assert bad == [] and kind in kinds
    monkeypatch.setattr(sys, "argv", ["aim_read.py", "check", "--job", "step1_s28164", "--code", str(ROOT), "--out", str(tmp_path)])
    assert Q.main() == 3
    text = capsys.readouterr().out
    assert text.startswith("complete: yes\nhard stop: YES: ") and not re.search(r"\d\.\d", text.replace("2.0 degrees", ""))
    assert Q.verdict(Q.rows_of(C, ROOT, tmp_path, "step1_s28164"))["word"] == "STOP"


@need
def test_a_tour_that_stops_itself_and_a_simulation_that_comes_apart(tmp_path, C):
    for n, (kind, word) in enumerate((("stop", "the tour stopped itself"), ("failed", "the simulation came apart"))):
        rec, j = PQ.record(ROOT, "PR3", "s28164"), A.job_of("step1_s28164")
        out = tmp_path / kind
        for tag in ("t2", "t6"):
            left = []
            d = A.Director(j["rows"], ["aimed"], None, out / "step1_s28164", {"tour": "s28164"}, leave=left.append)
            row = next(r for r in j["rows"] if r["tag"] == tag)
            d.role, d.h, d.identity = "branch", NS(trace=[np.zeros(28)] * 3, d=NS(time=9.0), mon=NS(online=[]), arm=NS(sim=NS(violations=[], numerical_failures=[]))), {tag: {"same": True}}
            names = list(rec["phases"])
            d.now = {"k": row["receive"], "tag": tag, "cell": "aimed", "hand_deg": row["hand_deg"], "t0": 1.0, "row0": 0, "first": names.index(f"T1_{row['receive']}"), "online0": 0, "wall0": 0.0}
            if kind == "failed":
                d.end(({}, {}, {}), {"turns": {}, "handoffs": {}, "carries": {}}, failed="NumericalFailure")
            else:
                cut = names[:names.index(f"R6_{row['receive']}") + 1]
                r2 = {**rec, "safe_stop": {"reason": "x"}, "phases": {p: rec["phases"][p] for p in cut}, "phase_end_core_pose": {p: rec["phase_end_core_pose"][p] for p in cut}, "handoff_logs": {int(q): v for q, v in rec["handoff_logs"].items()}}
                A.finish_at_the_end(d, r2, {})
            assert left == [0]
        F.write(out / "step1_s28164/replay.json", b"{}\n")
        bad, kinds = Q.check(C, ROOT, out, "step1_s28164")
        assert bad == [] and word in kinds, (n, bad, kinds)


@need
def test_unequal_killed_unsaved(tmp_path):
    assert rehearse(tmp_path, "trial", same=False) == A.BROKEN and not (tmp_path / "trial").exists()
    assert rehearse(tmp_path, "trial", whole=False) == A.BROKEN                                                  # the zero branch did not repeat the record
    assert rehearse(tmp_path / "b", "trial", spoil=lambda t, k: os.kill(os.getpid(), signal.SIGKILL)) == A.KILLED
    assert rehearse(tmp_path / "c", "trial", spoil=lambda t, k: t.poses.pop(f"R3_{k}", None)) == A.NOT_SAVED


@need
def test_broken_and_lacking_files_are_named(tmp_path, C):
    assert rehearse(tmp_path, "trial") == 0
    f = tmp_path / "trial/SEALED_t2__aimed.json"
    good = f.read_text()

    def lack(**kw):
        f.write_text(json.dumps({**json.loads(good), **kw}))
        return Q.check(C, ROOT, tmp_path, "trial")[0]
    assert lack() == [] and all(lack(**{k: v}) for k, v in (("turn", None), ("poses", {}), ("phases", {}), ("sim_s", None), ("identity", None), ("hand_deg", None), ("online", []), ("handoffs", {}), ("receive", None)))
    f.write_text(good[:-40])
    assert Q.check(C, ROOT, tmp_path, "trial")[0]
    f.write_text(good)
    f.with_suffix(".npz").write_bytes(b"PK")
    assert Q.check(C, ROOT, tmp_path, "trial")[0]


def test_an_error_is_reported_by_kind_and_place_only():
    try:
        raise ValueError("core rotation 1.2345")
    except ValueError as e:
        assert A.where(e).startswith("ValueError in test_d62_aim.py:") and "1.2345" not in A.where(e)
