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
    for f in ("aim_table.py", "aim_hand.py", "aim_replay.py", "aim_read.py", "RUN_CARD_AIM.md", "aim_table_step2.py"):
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

    def __init__(self, rec, aim, follow=(0.5, 0.85), end=0.123456, spoil=None, answer=None):
        self.rec, self.aim, self.follow, self.end_, self.spoil, self.turn_of, self.answer = rec, aim, follow, end, spoil, None, answer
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
                was = P["A"][1]
                P["A"] = (P["A"][0], H.small_turn(np.r_[0, self.end_, 0] if late else f) @ was)
                if self.answer and name in (f"TURN_{b['tag']}", f"TR_{b['tag']}"):                    # a made-up twist: ``answer`` gives it from the record's twist and the change of the start
                    a0, a1 = np.array(pe[f"TA_{b['tag']}"]["A"]["R"]), self.poses[f"TA_{b['tag']}"]["A"][1]
                    w = np.asarray(self.answer(Q.rotation(np.array(pe[f"TURN_{b['tag']}"]["A"]["R"]), a0), PQ.crooked(a1) - PQ.crooked(a0)))
                    P["A"] = (P["A"][0], H.small_turn(w) @ a1)
            self.phases[name], self.poses[name], self.pose_t[name] = copy.deepcopy(rec["phases"][name]), {**P, "res": 0.4}, t
            self.h.mon.online += copy.deepcopy(on.get(name, []))
            if name.startswith("TURN_") and b:
                self.turn_of = name[5:]
            if name.startswith("TR_"):
                out = copy.deepcopy(rec["turn_logs"][name[3:]])
                out["move"]["obs"] = observation()
                if b and any(b["hand_deg"]):
                    out["move"]["core_rot_deg"] = np.float64(0.987654321)
                    if self.answer:
                        out["move"]["core_rot_deg"] = np.float64(np.linalg.norm(Q.rotation(self.poses[f"TURN_{b['tag']}"]["A"][1], self.poses[f"TA_{b['tag']}"]["A"][1])))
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
                if d.role == "branch":                                                             # the tour is over and had no next handoff
                    A.finish_at_the_end(d, {"safe_stop": None, "phases": t.phases, "turn_logs": t.turns, "handoff_logs": t.logs, "carry_logs": {},
                                            "phase_end_core_pose": {p: {"t": t.pose_t[p], **{s: {"p_mm": (np.array(v[s][0]) * 1e3).tolist(), "R": np.array(v[s][1]).tolist()} for s in ("A", "B")}} for p, v in t.poses.items()}}, {})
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


# ---- step 2 --------------------------------------------------------------------------------------------------------------------------------------------------
def test_the_table_of_step_2_has_the_angles_of_the_page():
    import aim_table_step2 as T2
    two, page = json.loads(T2.TABLE.read_bytes()), json.loads((HERE / "results/aim_numbers_2026-12-24.json").read_bytes())["hand"]
    assert [(r["tour"], r["tag"]) for r in two["rows"]] == T2.AIMED and len(T2.AIMED) == 9 and two["row"] == "P-246" and SENTENCE in two["what"]
    for r in two["rows"]:
        o = page[f"{r['tour']} {r['tag']}"]
        assert np.allclose(np.round(r["hand_deg"][:2], 2), o["hand_across_and_about_pad_normal_deg"], atol=0.0101) and round(r["without_limit_deg"], 2) == o["without_the_limit_deg"] and (r["side"], r["move"]) == (o["side"], o["move"])
    trial = TABLE["rows"][0]
    assert {k: v for k, v in next(r for r in two["rows"] if (r["tour"], r["tag"]) == ("s28171", "t2")).items() if k != "step"} == {k: v for k, v in trial.items() if k != "step"}
    assert hashlib.sha256(T.TABLE.read_bytes()).hexdigest() == "d14ab6f510b64d9457d776e17e69722420a32056693cea5c72175dda0bf036f3" == two["fixed_numbers_from"]["sha256"]      # the table of step 1 is untouched


@need
def test_the_table_of_step_2_does_not_need_the_records_of_round_3(monkeypatch):
    import aim_table_step2 as T2
    read = Path.read_bytes

    def guarded(self):
        assert "run/results" not in str(self), self                                                 # not even those of D10 and PR2: the fixed numbers stand in the first table
        return read(self)
    monkeypatch.setattr(Path, "read_bytes", guarded)
    assert T.as_bytes(T2.make(ROOT)) == read(T2.TABLE)


def test_the_words_of_step_2_are_the_published_ones():
    """The slope and its range are the function that the page's numbers were made with, line for line; so are the limits."""
    def body(file, name):
        f = next(n for n in ast.parse((HERE / file).read_text(encoding="utf-8")).body if isinstance(n, ast.FunctionDef) and n.name == name)
        return ast.dump(ast.Module(f.body, []))
    assert body("aim_read.py", "slope") == body("aim_numbers_v2.py", "slope")
    old = (HERE / "aim_numbers_v2.py").read_text(encoding="utf-8")
    assert "WEAKEST = -0.4 " in old and 'BIG = [("s28169", "t18"), ("s28164", "t6"), ("s28169", "t2")]' in old and "CLIP, NEED, SLOW, USUAL = 1.0, 0.25, 22, 15" in (HERE / "aim_numbers.py").read_text(encoding="utf-8")
    assert (Q.NEEDED, Q.NOTHING, Q.WEAKEST) == (0.25, 0.10, -0.4) and set(Q.BIG) == {("s28169", "t18"), ("s28164", "t6"), ("s28169", "t2")}
    p, steps = A.plan(), ("step1", "step2")
    assert [(p["jobs"][j]["tour"], t) for s in steps for j in p["steps"][s] for t in p["jobs"][j]["tags"]] == [("s28164", "t2"), ("s28164", "t6"), ("s28163", "t4"), ("s28163", "t8"), ("s28167", "t2"), ("s28166", "t4"), ("s28171", "t2"), ("s28171", "t10"),
                                                                                                        ("s28171", "t14"), ("s28169", "t2"), ("s28169", "t6"), ("s28169", "t16"), ("s28169", "t18")]


def made_up(change_of_twist, sizes=None):
    """13 half turns with made-up numbers: twist, change of the start, and what the twist does."""
    rng, P, X = np.random.default_rng(4), {}, {}
    for t, tags in (("s28164", ("t2", "t6")), ("s28163", ("t4", "t8")), ("s28167", ("t2",)), ("s28166", ("t4",)), ("s28171", ("t2", "t10", "t14")), ("s28169", ("t2", "t6", "t16", "t18"))):
        for g in tags:
            w = rng.normal(0, 1, 2) * (sizes or {}).get((t, g), 1.0)
            dc = 0.6 * w / 1.2 + rng.normal(0, 0.05, 2)                                                       # the aim points against the twist
            dw = change_of_twist(w, dc)
            P[(t, g)], X[(t, g)] = (float(np.linalg.norm(w)), float(np.linalg.norm(w + dw))), (dc, dw)
    return P, X


@pytest.mark.parametrize("f, word", [(lambda w, dc: -1.2 * dc, "LESS TWIST IN SEEN TOURS"), (lambda w, dc: 0 * dc, "DOES NOT HELP"), (lambda w, dc: 0.5 * w, "DOES NOT HELP"), (lambda w, dc: -0.3 * dc, "NOT DECIDED")])
def test_words_after_step_2(f, word):
    r = Q.word2(*made_up(f))
    assert r["word"] == word and r["both_ways_of_drawing_agree"] and len(r["G_without_one_tour"]) == 6


def test_every_condition_can_hold_the_word_back():
    P, X = made_up(lambda w, dc: -1.2 * dc)
    assert all(Q.word2(P, X)["conditions"].values())
    turned = {k: (dc[::-1] * [1, -1], dw) for k, (dc, dw) in X.items()}                                         # sizes as before, but the change does not answer the direction of the aim
    r = Q.word2(P, turned)
    assert r["word"] == "NOT DECIDED" and [k for k, v in r["conditions"].items() if not v] == ["slope below -0.4 with its whole 95 % range"]
    three = {k: (v if k in Q.BIG else (v[0], v[0] * 1.02)) for k, v in P.items()}
    three = {k: ((9.0, 1.0) if k in Q.BIG else v) for k, v in three.items()}
    r = Q.word2(three, X)
    assert r["word"] == "NOT DECIDED" and not r["conditions"]["G without the three largest recorded turns above 0"] and r["G"] > 0.25
    one = {k: ((9.0, 1.0) if k == ("s28169", "t16") else (v[0], v[0] * 1.02)) for k, v in P.items()}
    assert not Q.word2(one, X)["conditions"]["G above 0 whichever tour is left out"]


STEP2 = ("step2_s28167", "step2_s28166", "step2_s28171", "step2_s28169")


def all_13(tmp, answer, trial=False, **kw):
    for j in (("trial",) if trial else ()) + ("step1_s28164", "step1_s28163") + STEP2:
        assert rehearse(tmp, j, answer=answer, **kw) == 0, j
        (tmp / f"{j}.ok").write_text("x")


@need
@pytest.mark.parametrize("answer, word", [(lambda w, dc: w - 1.18 * np.r_[dc[:2], 0], "LESS TWIST IN SEEN TOURS"), (lambda w, dc: 0.8 * w, "NOT DECIDED"), (lambda w, dc: w, "DOES NOT HELP")])
def test_step_2_from_the_branches_to_the_word(tmp_path, C, answer, word, monkeypatch, capfd):
    all_13(tmp_path, answer, trial=True, follow=(0.8, 1.1))
    for j in STEP2:
        assert Q.check(C, ROOT, tmp_path, j) == ([], [])
    raw = json.loads((tmp_path / "step2_s28169/SEALED_t18__aimed.json").read_bytes())
    assert raw["ended"] == "with the tour" and raw["stop"] is None and not any(p.startswith("H6_") for p in raw["phases"])
    capfd.readouterr()
    monkeypatch.setattr(sys, "argv", ["aim_read.py", "step2", "--code", str(ROOT), "--out", str(tmp_path)])
    assert Q.main() == 0
    r = json.loads(capfd.readouterr().out)
    assert r["word"] == word and ("always_with_it" in r) == word.startswith("LESS") and SENTENCE in r["what"] and r["row"] == "P-246" and r["s28171_t2_as_in_the_trial"] is True
    assert len(r["branches"]) == 13 and r["half_turns_with_less_twist"][1] == 13 and all("twist_deg" in b for b in r["branches"])
    t = r["mean_square_across_the_approach_deg2"]
    assert [v["half_turns"] for v in t.values()] == [13, 13, 13, 12]
    if word == "NOT DECIDED":
        assert r["G"] == pytest.approx(0.36, abs=1e-6) and not r["conditions"]["slope below -0.4 with its whole 95 % range"] and t["twist in the turn"]["aimed"] == pytest.approx(0.64 * t["twist in the turn"]["record"], rel=1e-4)
    if word.startswith("LESS"):
        assert r["slope"] == pytest.approx(-1.18, abs=0.01)


@need
def test_step_2_is_not_read_before_all_is_complete_or_after_a_hard_stop(tmp_path, C, monkeypatch, capsys):
    all_13(tmp_path, lambda w, dc: 0.8 * w)
    (tmp_path / "step2_s28169.ok").unlink()
    monkeypatch.setattr(sys, "argv", ["aim_read.py", "step2", "--code", str(ROOT), "--out", str(tmp_path)])
    assert Q.main() == 7 and capsys.readouterr().out == ""
    (tmp_path / "step2_s28169.ok").write_text("x")
    f = tmp_path / "step2_s28166/SEALED_t4__aimed.json"
    f.write_text(json.dumps({**json.loads(f.read_text()), "violations": ["x"]}))
    r = Q.step2(C, ROOT, tmp_path)
    assert r["word"] == "STOP" and "twist" not in json.dumps(r).replace(r["what"], "") and "G" not in r


@need
def test_a_job_of_step_2_shows_nothing_sealed(tmp_path, monkeypatch, capfd):
    assert rehearse(tmp_path, "step2_s28169", answer=lambda w, dc: 0.8 * w) == 0
    monkeypatch.setattr(sys, "argv", ["aim_read.py", "check", "--job", "step2_s28169", "--code", str(ROOT), "--out", str(tmp_path)])
    assert Q.main() == 0
    text = "".join(capfd.readouterr())
    assert not re.search(r"\d\.\d", text) and "complete: yes\nhard stop: no\n" in text


@need
def test_the_records_are_checked_against_the_ledger(tmp_path):
    base = ROOT / "experiments/E9_scored_g4/pilot_r3"
    assert all(A.ledger_ok(base, t) == [] for t in ("s28163", "s28164", "s28166", "s28167", "s28169", "s28171"))
    (tmp_path / "run/results/PR3").mkdir(parents=True)
    (tmp_path / "run/results/LEDGER.txt").write_bytes((base / "run/results/LEDGER.txt").read_bytes())
    (tmp_path / "run/results/PR3/s28167.json").write_bytes(b"{}")
    assert len(A.ledger_ok(tmp_path, "s28167")) == 3 and A.ledger_ok(tmp_path, "s99999")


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
