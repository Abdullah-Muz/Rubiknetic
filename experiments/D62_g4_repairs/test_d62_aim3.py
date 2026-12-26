"""D62, aiming step 3 (P-260): plans' data, flight, saving, reading, words and stops, with recorded tours of round 3 played back and made-up twists. No simulation step, MuJoCo is blocked.

Real here: aim3_table, the whole of ``replay_aim_tours.tour`` with its forks and files, the reading program, G4's judge, round 3's writer. Stand-in: the tour program itself (``Play`` gives back a record phase by phase)."""
import sys

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import ast  # noqa: E402
import copy  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
from pathlib import Path  # noqa: E402
from types import SimpleNamespace as NS  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
import aim3_read as R  # noqa: E402
import aim3_table as T3  # noqa: E402
import aim_hand as H  # noqa: E402
import aim_replay as A  # noqa: E402
import aim_table as T  # noqa: E402
import press_read as Q  # noqa: E402
import replay_aim_tours as W  # noqa: E402

ROOT = Path(os.environ.get("RUBIKNETIC_ROOT", "/mnt/c/dev/Rubiknetic"))
OLD = ROOT / "experiments/E9_scored_g4/pilot_r3/run/results/PR3"
PLANS3 = ROOT / "experiments/D28_g4_planner/results/compiled/pilot_r3"
TEN = list(range(528163, 528173))                                                       # round 3's tours by the numbers of their moves
pytestmark = pytest.mark.skipif(not (OLD / "s28163.json").is_file(), reason="the records are not here")


# ---- plans, angles, seconds ------------------------------------------------------------------------------------------------------------------------------
def test_the_ten_numbers_are_the_first_that_fit_and_the_page_has_them():
    P, page = T3.plan(), (HERE / "DESIGN_AIM_V3.md").read_text(encoding="utf-8")
    assert [n for n in range(887101, 887118) if T3.fits(n)] == P["tours"] and P["next_number"] == 887118
    assert all(f"| {n} | {T3.moves(n)} |" in page for n in P["tours"])


def test_angles_by_the_same_rule_as_in_steps_1_and_2():
    known = {(r["tour"], r["tag"]): r for f in ("aim_table.json", "aim_table_step2.json") for r in json.loads((HERE / f).read_bytes())["rows"]}
    got = {(f"s{n - 500000}", r["tag"]): r for n in TEN for r in T3.rows(json.loads((PLANS3 / f"seq_{n}.json").read_bytes()), n)}
    assert len(known) == 13 and len(got) == 19
    assert all(all(got[k][x] == v[x] for x in ("hand_deg", "receive", "side", "move", "without_limit_deg")) for k, v in known.items())


def test_the_seconds_of_a_plan_are_those_of_its_tour():
    """All 16 one-layer tours that were flown to the end: within 2 of about 550 seconds; copies within 1.2."""
    n = 0
    for name, folder in {**T.LEARN, "PR3": "pilot_r3"}.items():
        for f in sorted((ROOT / "experiments/E9_scored_g4" / folder / "run/results" / name).glob("s*.json")):
            r = json.loads(f.read_bytes())
            if r["hold"] != "c1" or r["safe_stop"]:
                continue
            s, pe, n = T3.seconds(T.plan_of(ROOT, folder, r["seed"])), r["phase_end_core_pose"], n + 1
            end = max(v["t"] for v in pe.values())
            assert abs(s["tour"] - end) < 2, f.stem
            for tag, v in s["copies"].items():
                k = int(tag.strip("t+"))
                assert abs(v - ((pe.get(f"H6_{k + 1}") or {"t": end})["t"] - pe[f"T1_{k}"]["t"])) < 1.2, (f.stem, tag)
    assert n == 16


def test_what_the_page_does_not_cover_is_not_decided_by_the_program():
    p = json.loads((PLANS3 / "seq_528171.json").read_bytes())
    i = next(i for i, o in enumerate(p["ops"]) if o["op"] == "turn" and o["move"].endswith("2"))
    twice = copy.deepcopy(p)
    twice["ops"].insert(i, copy.deepcopy(p["ops"][i]))
    with pytest.raises(T3.NotCovered, match="same grip"):
        T3.rows(twice, 1)
    q = json.loads((PLANS3 / "seq_528163.json").read_bytes())
    between = copy.deepcopy(p)
    between["ops"].insert(i, copy.deepcopy(next(o for o in q["ops"] if o["op"] == "carry")))
    with pytest.raises(T3.NotCovered, match="carry"):
        T3.rows(between, 1)


def made(folder, monkeypatch, tens=TEN):
    """A fixed file made from round 3's plans, in a folder of its own."""
    plans = folder / "aim3_plans"
    plans.mkdir(parents=True)
    for n in tens:
        shutil.copy(PLANS3 / f"seq_{n}.json", plans)
    P = {**T3.plan(), "tours": tens}
    monkeypatch.setattr(T3, "plan", lambda: P)
    gaps = {n: {"ok": True, "least_mm": {r["tag"]: 12.0 for r in T3.rows(json.loads((plans / f"seq_{n}.json").read_bytes()), n)}} for n in tens}
    monkeypatch.setattr(T3, "PLANS", plans)
    monkeypatch.setattr(T3, "FIXED", folder / "aim3_fixed.json")
    T3.FIXED.write_bytes(T3.as_bytes(T3.make(plans, gaps, [[{"number": n, "why": None}] for n in tens])))
    return folder


def same():
    return T3.same_again(ROOT)


def test_the_fixed_file_notices_every_change(tmp_path, monkeypatch):
    made(tmp_path / "fix", monkeypatch)
    assert same() == []
    f = json.loads(T3.FIXED.read_bytes())
    for i, change in enumerate((lambda x: x["rows"][0]["hand_deg"].__setitem__(0, 0.5), lambda x: x["rows"].pop(), lambda x: x["tours"][0].__setitem__("seconds", 1.0), lambda x: x["tours"][1].__setitem__("moves", "U2"),
                                lambda x: x["tours"].pop(), lambda x: x["tours"].reverse(), lambda x: x["tours"][0]["least_gap_mm"].__setitem__("t4", 9.9))):
        x = copy.deepcopy(f)
        change(x)
        T3.FIXED.write_bytes(T3.as_bytes(x))
        assert same(), i
    T3.FIXED.write_bytes(T3.as_bytes(f))
    p = T3.PLANS / "seq_528165.json"
    p.write_bytes(p.read_bytes().replace(b"0.1", b"0.2", 1))
    assert same() == ["528165: the plan is missing or changed"]


def test_only_the_next_number_may_take_a_place():
    a = T3.next_after([])
    b = T3.next_after([a])
    assert a == next(n for n in range(887118, 887200) if T3.fits(n)) and b > a and T3.fits(b) and T3.tried_in_order(2) == [a, b]
    with pytest.raises(T3.NotCovered):
        T3.next_after([887199])


# ---- the programs themselves -------------------------------------------------------------------------------------------------------------------------------
def test_the_controllers_part_stays_blind():
    """The turned hand is all that differs from the frozen robot; that part sees neither the cube nor a verdict nor a copy."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("d28_static", HERE.parents[1] / "tests/test_d28_seq_tour_static.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    hand = next(n for n in ast.walk(ast.parse((HERE / "replay_aim_tours.py").read_text(encoding="utf-8"))) if isinstance(n, ast.FunctionDef) and n.name == "hand")
    assert not m._names(hand) & (m.FORBIDDEN | m.AUDIT_VERDICTS | {"h", "identity", "same", "trace", "places", "logs", "copies", "marks"})
    assert A.TOUR == "seq_tour_aim.py"


def test_other_launchers_recognise_the_program():
    import press_launch as PL
    cmd = "nice -n 15 python -B -u /mnt/c/dev/Rubiknetic_wt_d62_design/experiments/D62_g4_repairs/replay_aim_tours.py tour --number 887101"
    text = (ROOT / "experiments/E9_scored_g4/pilot_r3/compile_plans.sh").read_text(encoding="utf-8")
    assert PL.RUNS.search(cmd) and re.search(re.search(r"PR3_RE='([^']*)'", text)[1], cmd)


def test_the_simulation_program_can_reach_mujoco():
    """A helper that blocks MuJoCo for its own sake would stop every real start; the other tests would not notice, because they block it themselves. Asked in a process of its own, without loading it."""
    import subprocess
    code = f"import sys; sys.path.insert(0, {str(HERE)!r}); import replay_aim_tours; print(sys.modules.get('mujoco', 'free'))"
    assert subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, stdin=subprocess.DEVNULL).stdout.strip() == "free"


def test_the_numbers_are_admitted_only_in_this_process():
    st = NS(SEEDS_OK=((1, 2),))
    W.admit(st, json.loads((HERE / "aim3_plan.json").read_bytes()))
    assert st.SEEDS_OK == ((1, 2), (887101, 887199)) and "887101" not in (HERE / "seq_tour_aim.py").read_text(encoding="utf-8")


# ---- a recorded tour played back through the real flight ------------------------------------------------------------------------------------------------------
def twist(rec, tag, size):
    """The recorded turn with its twist made ``size`` degrees, places and log alike."""
    pe, log = rec["phase_end_core_pose"], rec["turn_logs"][tag]["move"]
    a0 = np.array(pe[f"TA_{tag}"]["A"]["R"])
    w = R.R2.rotation(pe[f"TURN_{tag}"]["A"]["R"], a0)
    pe[f"TURN_{tag}"]["A"]["R"] = (H.small_turn(w * size / np.linalg.norm(w)) @ a0).tolist()
    log["core_rot_deg"] = float(np.linalg.norm(R.R2.rotation(pe[f"TURN_{tag}"]["A"]["R"], a0)))


class Play:
    """Stands in for the tour program. ``a``, ``b``: twist of the counted half turns without and with the angle, made from the recorded one; ``spoil(record, is_copy, trace)`` changes what "happens";
    ``until``, ``copy_until``: (phase, reason) after which the controller stops; ``apart``, ``copy_apart``: phase in which the simulation comes apart."""

    def __init__(self, b=lambda x: 0.5 * x, a=lambda x: x, spoil=None, until=None, apart=None, copy_until=None, copy_apart=None):
        self.b, self.a, self.spoil, self.until, self.apart, self.copy_until, self.copy_apart = b, a, spoil, until, apart, copy_until, copy_apart
        self.AIM, self.TR = None, NS(MagnetSystem=NS(uninstall=lambda: None))
        self.SEEDS_OK = ()

    def reset_phase(self):
        pass

    def scored_tour(self, seed, hold, plan_path):
        aim, tid = self.AIM, f"s{seed - 500000}"
        rec, z, s = json.loads((OLD / f"{tid}.json").read_bytes()), *({k: v for k, v in np.load(OLD / f"{tid}.{x}.npz").items()} for x in ("trace", "signals"))      # whole, before any fork: an open file is shared with a copy
        for k in ("experiment", "trial_id", "spec", "scored", "smoke", "wall_s", "peak_rss_mb", "failure_reason", "draw_seed", "plan_sha256"):
            rec.pop(k, None)                                                                     # what round 3's runner added
        tr, tags = z["tr"], [r["tag"] for r in aim.rows.values()]
        for tag in tags:
            twist(rec, tag, self.a(rec["turn_logs"][tag]["move"]["core_rot_deg"]))
        main = copy.deepcopy(rec)
        for tag in tags:
            twist(main, tag, self.b(rec["turn_logs"][tag]["move"]["core_rot_deg"]))
        trc, trm = tr.copy(), tr.copy()
        if self.spoil:
            self.spoil(main, False, trm)
            self.spoil(rec, True, trc)
        h = NS(trace=[], d=NS(time=np.float64(0)), mon=NS(online=[]), arm=NS(sim=NS(violations=[], numerical_failures=[])))
        phases, poses, pose_t, turns, logs = {}, {}, {}, {}, {}
        aim.audit(h, phases, poses, pose_t, turns, logs, {})
        i, stop = 0, None
        for name in list(rec["phases"]):
            copy_ = aim.role == "branch"
            now, rows = (rec, trc) if copy_ else (main, trm)
            if (self.copy_apart if copy_ else self.apart) == name:
                raise type("NumericalFailure", (Exception,), {})("0.123456")
            pe = now["phase_end_core_pose"][name]
            h.d.time, n = np.float64(pe["t"]), int(np.searchsorted(tr[:, 0], pe["t"] + 1e-9))
            h.trace += list(rows[i:n])
            i = n
            phases[name], pose_t[name] = copy.deepcopy(now["phases"][name]), pe["t"]
            poses[name] = {s: (np.array(pe[s]["p_mm"]) * 1e-3, np.array(pe[s]["R"])) for s in ("A", "B")}
            h.mon.online += [o for o in rec["online_decisions"] if o["phase"] == name]
            if name.startswith("TR_"):
                turns[name[3:]] = copy.deepcopy(now["turn_logs"][name[3:]])
            if (m := re.fullmatch(r"T1_(\d+)", name)):
                k = int(m[1])
                aim.before_receive(k)
                p, Rm = np.array([0.5, 0.17, 0.3]), np.eye(3)
                turned = aim.hand(k, p, Rm, np.array([0.5, 0, 0.3]))[0] is not p
                assert turned == (aim.role != "branch" and k in aim.rows and any(aim.rows[k]["hand_deg"]))
            if (m := re.fullmatch(r"([HR])6_(\d+)", name)):
                logs[int(m[2])] = copy.deepcopy(now["handoff_logs"][m[2]])
                if m[1] == "H":
                    aim.after_b_receive(int(m[2]), None)
            end = self.copy_until if aim.role == "branch" else self.until
            if end and name == end[0]:
                stop = end[1]
                break
        now, rows = (rec, trc) if aim.role == "branch" else (main, trm)
        if stop:
            t1 = float(h.d.time) + 1.0
            h.trace += list(rows[i:int(np.searchsorted(tr[:, 0], t1))])
            h.d.time = np.float64(t1)
            now["safe_stop"] = {"k": int(re.search(r"_t?(\d+)", name)[1]), "op": 0, "reason": stop, "t": t1 - 1.0, "state": "UNKNOWN"}
            now["phase_end_core_pose"] = {**{p: now["phase_end_core_pose"][p] for p in phases}, "SAFE_STOP": {**now["phase_end_core_pose"][name], "t": t1}}
            now["phases"], now["turn_logs"], now["handoff_logs"], now["ops_completed"] = {**phases, "SAFE_STOP": copy.deepcopy(phases[name])}, turns, logs, 0
        return now, {"trace": {"tr": np.array(h.trace), "phases": z["phases"]}, "signals": {k: s[k] for k in s if k == "tare" or k.split("|")[0] in now["phases"]}}


def fly(out, number, monkeypatch, **kw) -> int:
    monkeypatch.setattr(W, "ready_module", lambda code: (Play(**kw), None, []))
    return W.tour(NS(code=str(ROOT), out=str(out), number=number))


@pytest.fixture(scope="module")
def C():
    return Q.criteria(ROOT)


@pytest.fixture(scope="module")
def ten(tmp_path_factory):
    """All ten tours once, every twist halved by the angle. The tests work on copies."""
    mp, base = pytest.MonkeyPatch(), tmp_path_factory.mktemp("ten")
    made(base / "fix", mp)
    for n in TEN:
        assert fly(base / "out", n, mp) == 0, n
        (base / "out" / f"d{n}.ok").write_text("x")
    mp.undo()
    return base


@pytest.fixture
def flown(ten, tmp_path, monkeypatch):
    shutil.copytree(ten, tmp_path / "x")
    P = {**T3.plan(), "tours": TEN}
    monkeypatch.setattr(T3, "plan", lambda: P)
    monkeypatch.setattr(T3, "PLANS", tmp_path / "x/fix/aim3_plans")
    monkeypatch.setattr(T3, "FIXED", tmp_path / "x/fix/aim3_fixed.json")
    return tmp_path / "x/out"


def edit(out, change):
    """Changes the sealed values of all pairs: ``change(a, b)`` gives the new two."""
    for n in TEN:
        t = R.Tour(out, n)
        for r in t.rows:
            raw = t.copies[r["tag"]]
            a, b = change(raw["turn"]["move"]["core_rot_deg"], t.rec["turn_logs"][r["tag"]]["move"]["core_rot_deg"])
            twist(t.rec, r["tag"], b)
            twist({"phase_end_core_pose": raw["poses"], "turn_logs": {r["tag"]: raw["turn"]}}, r["tag"], a)
            (t.folder / f"SEALED_{r['tag']}__without.json").write_text(json.dumps(raw))
        (t.folder / "SEALED_tour.json").write_text(json.dumps(t.rec))


def read(monkeypatch, capfd, *args) -> tuple:
    capfd.readouterr()
    monkeypatch.setattr(sys, "argv", ["aim3_read.py", *map(str, args)])
    code = R.main()
    o = capfd.readouterr()
    return code, o.out, o.err


def test_ten_tours_to_the_word(flown, C, monkeypatch, capfd):
    for n in TEN:
        assert read(monkeypatch, capfd, "check", "--number", n, "--code", ROOT, "--out", flown)[:2] == (0, "complete: yes\nended early: no\nSTOP: no\n")
    assert read(monkeypatch, capfd, "look", "--code", ROOT, "--out", flown)[:2] == (0, "go on\n")
    code, text, err = read(monkeypatch, capfd, "report", "--code", ROOT, "--out", flown)
    assert code == 0, err
    r = json.loads(text)
    assert r["word"] == "LESS TWIST IN NEW TOURS" and r["G"] == pytest.approx(0.75) and r["pairs"] == 19 and r["left_out"] == [] and r["chance_test"] <= 0.05
    assert r["whole tours"] == "10 of 10 whole tours would have passed G4's own rules"                                          # as round 3 itself did
    assert list(r)[list(r).index("word"):][:3] == ["word", "ended_at_the_look", "whole tours"]
    old = {f"s{p['tour'] - 500000} {p['turn']}": p["without the angle"] for p in r["pairs_deg"]}
    rep = {f"{b['tour']} {b['turn']}": b["twist_deg"]["record"] for b in json.loads((HERE / "results/REPORT_aim_step2_2026-12-26.json").read_bytes())["branches"]}
    assert all(old[k] == pytest.approx(v, abs=1e-4) for k, v in rep.items())                                                    # the copy's twist is the recorded one
    assert r["smaller"] == [19, 19] and r["ended_early"] == {} and R.R2.SENTENCE == r["what"] and "Not a practice round" in r["always_with_it"]
    assert r["mean_square_across_the_approach_deg2"]["after the next handoff"]["turns"] < 19 and r["false_alarm_chance"]["per tour"]["528166"] == pytest.approx(0.17, abs=0.01)
    assert not re.search(r"[A-Z]:\\|/mnt/|/home/", text)


@pytest.mark.parametrize("change, word", [(lambda a, b: (a, a), "DOES NOT HELP"), (lambda a, b: (a, 0.89 * a), "NOT DECIDED"), (lambda a, b: (min(a, 0.6), min(a, 0.6)), "NOT DECIDED: too few large turns"), (lambda a, b: (min(a, 0.6), 0.9), "DOES NOT HELP")])
def test_the_other_words(flown, C, change, word):
    edit(flown, change)
    assert R.report(C, ROOT, flown, False)["word"] == word


def test_the_look_and_the_report_after_it(flown, C):
    assert R.look([R.Tour(flown, n) for n in TEN[:5]]) == "go on"
    with pytest.raises(RuntimeError):
        R.report(C, ROOT, flown, True)
    edit(flown, lambda a, b: (a, 1.2 * a))
    assert R.look([R.Tour(flown, n) for n in TEN[:5]]) == "end"
    for n in TEN[5:]:
        shutil.rmtree(flown / f"d{n}")
        (flown / f"d{n}.ok").unlink()
    r = R.report(C, ROOT, flown, True)
    assert r["word"] == "DOES NOT HELP" and r["ended_at_the_look"] and "of 5 whole tours" in r["whole tours"] and r["chance_test"] is None
    with pytest.raises(RuntimeError):
        R.report(C, ROOT, flown, False)


def test_nothing_is_read_before_the_end(flown, monkeypatch, capfd):
    (flown / f"d{TEN[-1]}.ok").unlink()
    code, text, err = read(monkeypatch, capfd, "report", "--code", ROOT, "--out", flown)
    assert code == 7 and text == "" and err.startswith("cannot be read: RuntimeError") and not re.search(r"\d\.\d", err)


def test_too_few_pairs(flown, C):
    for n in TEN[:2]:
        for f in (flown / f"d{n}").glob("SEALED_t*__without.json"):
            f.write_text(json.dumps({**json.loads(f.read_bytes()), "failed": "NumericalFailure"}))
    r = R.report(C, ROOT, flown, False)
    assert r["pairs"] == 14 and r["word"] == "NOT DECIDED: too few pairs" and len(r["left_out"]) == 5 and all("the copy did not finish" in x for x in r["left_out"])


# ---- what may happen in a tour (page, section 6) ----------------------------------------------------------------------------------------------------------------
N = 528171                                                                                       # half turns t2, t10, t14 count; quarter turns between them


def one(tmp_path, monkeypatch, C, **kw):
    made(tmp_path / "fix", monkeypatch)
    assert fly(tmp_path, N, monkeypatch, **kw) == 0
    assert R.lacks(tmp_path, N) == []
    t = R.Tour(tmp_path, N)
    return t, R.stops(C, t), R.pairs(t)


def phase(field, value, name, where=("main",)):
    def f(rec, is_copy, tr):
        if ("copy" if is_copy else "main") in where:
            rec["phases"][name][field] = value
    return f


BOTH = ("main", "copy")
CASES = {
    "above 2.0 only with the angle": (dict(b=lambda x: 2.3), ["a turn above 2.0 degrees"]),
    "above 2.0 with and without": (dict(b=lambda x: 2.3, a=lambda x: 2.1), []),
    "above 2.0 only without": (dict(a=lambda x: 2.1), []),
    "a foreign contact": (dict(spoil=phase("arm_arm", 1, "R1_10")), ["a foreign contact"]),
    "the same foreign contact in the copy": (dict(spoil=phase("arm_arm", 1, "R1_10", BOTH)), []),
    "a foreign contact where no copy flies": (dict(spoil=phase("arm_arm", 1, "R1_6", BOTH)), ["a foreign contact"]),
    "pieces pressed into each other": (dict(spoil=phase("pen_cubie", 0.6, "R4_2")), ["the cube's pieces press into each other"]),
    "the cube was not held": (dict(spoil=phase("unsupported_steps", 3, "R5_2")), ["the cube was not held"]),
    "the re-centring gives up": (dict(spoil=phase("skipped", "error above RECENTRE_MAX", "Z_t2")), ["the re-centring gave up"]),
}


@pytest.mark.parametrize("name", list(CASES))
def test_stops(tmp_path, monkeypatch, C, name):
    kw, want = CASES[name]
    _, kinds, (good, left) = one(tmp_path, monkeypatch, C, **kw)
    assert kinds == want and len(good) == 3 and left == []


def test_other_limits_of_a_counted_turn_stop_as_in_step_2(tmp_path, monkeypatch, C):
    def drift(rec, is_copy, tr):
        if not is_copy:
            rec["turn_logs"]["t10"]["move"]["nontarget_drift_deg"] = 9.0
    assert one(tmp_path, monkeypatch, C, spoil=drift)[1] == ["G4 limit 5.2 drift in a counted half turn"]


def test_a_quarter_turn_above_the_limits_is_only_reported(tmp_path, monkeypatch, C):
    def quarter(rec, is_copy, tr):
        tag = next(g for g in rec["turn_logs"] if g not in ("t2", "t10", "t14"))
        rec["turn_logs"][tag]["move"].update(core_rot_deg=2.4, nontarget_drift_deg=9.0)
    t, kinds, _ = one(tmp_path, monkeypatch, C, spoil=quarter)
    v = C.evaluate_record(t.rec, draw_seed=N, expected_moves=t.about["moves"], trace=t.trace, trace_phases=t.names)
    assert kinds == [] and not v["pass"] and {C.criterion_id(x) for x in v["failures"]} == {"5.2 core-rot", "5.2 drift"}


def test_a_cube_moved_too_far_in_a_handoff(tmp_path, monkeypatch, C):
    def moved(rec, is_copy, tr):
        if not is_copy:
            rec["phase_end_core_pose"]["R6_6"]["A"]["p_mm"][0] += 1.5
    assert one(tmp_path, monkeypatch, C, spoil=moved)[1] == ["the cube moved too far in a handoff"]


def test_a_simulation_that_comes_apart(tmp_path, monkeypatch, C, capfd):
    _, kinds, (good, _) = one(tmp_path, monkeypatch, C, apart="TURN_t10")
    assert kinds == ["the simulation came apart"] and good == [] and "0.123456" not in "".join(capfd.readouterr())


def test_a_copy_that_comes_apart_costs_only_its_pair(tmp_path, monkeypatch, C):
    _, kinds, (good, left) = one(tmp_path, monkeypatch, C, copy_apart="TURN_t10")
    assert kinds == [] and [p["tag"] for p in good] == ["t2", "t14"] and left == [f"d{N} t10: the copy did not finish the turn"]


ALARM = ("H4_11", "A7d: drop suspected")                                                          # the handoff after the half turn t10


def finger(rec, is_copy, tr):
    """One of arm B's pads loses the cube for 5 ms, half a second before the alarm's phase ends."""
    if not is_copy:
        tr[int(np.searchsorted(tr[:, 0], rec["phase_end_core_pose"]["H4_11"]["t"] - 0.5)) if "H4_11" in rec["phase_end_core_pose"] else 0, 5] = 0.0


def test_a_drop_alarm_with_the_cube_held_ends_only_the_tour(tmp_path, monkeypatch, C):
    t, kinds, (good, left) = one(tmp_path, monkeypatch, C, until=ALARM)
    assert kinds == [] and [p["tag"] for p in good] == ["t2", "t10"] and left == [f"d{N} t14: the tour ended before it"] and R.held(t.rec, t.trace) and R.own_stop(t.rec["safe_stop"]["reason"]) == "a drop alarm"
    assert not C.evaluate_record(t.rec, draw_seed=N, expected_moves=t.about["moves"], trace=t.trace, trace_phases=t.names)["pass"]


def test_a_drop_alarm_without_proof_that_the_cube_was_held_is_a_stop(tmp_path, monkeypatch, C):
    assert one(tmp_path, monkeypatch, C, until=ALARM, spoil=finger)[1] == ["a drop alarm, and the records do not show that the cube was held"]


def test_unless_the_copy_ends_the_same_way_at_the_same_place(tmp_path, monkeypatch, C):
    assert one(tmp_path, monkeypatch, C, until=ALARM, spoil=finger, copy_until=ALARM)[1] == []


def test_a_refused_receive(tmp_path, monkeypatch, C):
    _, kinds, (good, _) = one(tmp_path, monkeypatch, C, until=("H1_7", "A2/I1 failed"))
    assert kinds == [] and [p["tag"] for p in good] == ["t2"]


def test_a_tour_that_stops_itself_in_a_turn_is_a_stop(tmp_path, monkeypatch, C):
    _, kinds, (_, left) = one(tmp_path, monkeypatch, C, until=("TR_t10", "jam_stop"))
    assert kinds == ["the tour stopped itself in a turn"] and left == [f"d{N} t10: the main line did not finish the turn", f"d{N} t14: the tour ended before it"]


def test_the_names_of_the_controllers_own_stops():
    text = (HERE / "seq_tour_aim.py").read_text(encoding="utf-8")
    start, carry = (re.search(rf'^{x} = "([^"]*)"', text, re.M)[1] for x in ("START_STOP", "CARRY_STOP"))
    assert R.own_stop(start) == "a failed start check" and R.own_stop(carry) == "a failed carry check" and R.own_stop("jam_stop+R2") is None
    assert all(R.own_stop(x) for x in re.findall(r'return out, "([^"]+)"', text)) and R.own_stop("A2/I1 failed (A empty)") == "a refused receive"


def test_main_line_and_copy_must_not_disturb_each_other(tmp_path, monkeypatch):
    made(tmp_path / "fix", monkeypatch)
    real, calls = W.state_of, []

    def state(h):
        calls.append(1)
        return real(h) + ("x" if len(calls) == 2 and os.getpid() == pid_of_main[0] else "")
    pid_of_main = [0]
    monkeypatch.setattr(W, "state_of", state)
    monkeypatch.setattr(W, "ready_module", lambda code: (Play(), None, []))
    pid = os.fork()
    if pid == 0:
        pid_of_main[0] = os.getpid()
        os._exit(W.tour(NS(code=str(ROOT), out=str(tmp_path), number=N)))
    assert os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]) == W.DISTURBED


def test_a_second_start_and_a_changed_plan_are_refused(flown, monkeypatch, capsys):
    assert fly(flown, TEN[0], monkeypatch) == W.REFUSED and "exists" in capsys.readouterr().out
    shutil.rmtree(flown / f"d{TEN[0]}")
    p = T3.PLANS / f"seq_{TEN[3]}.json"
    p.write_bytes(p.read_bytes() + b" ")
    assert fly(flown, TEN[0], monkeypatch) == W.REFUSED and not (flown / f"d{TEN[0]}").exists()


@pytest.mark.parametrize("spoil", ["SEALED_tour.json", "SEALED_tour.trace.npz", "SEALED_t2__without.json", "SEALED_t10__without.npz", "flight.json"])
def test_a_missing_or_broken_file_is_noticed_without_a_value(flown, monkeypatch, capfd, spoil):
    f = flown / f"d{N}" / spoil
    if spoil == "flight.json":
        f.unlink()
    else:
        f.write_bytes(f.read_bytes()[:200])
    code, text, _ = read(monkeypatch, capfd, "check", "--number", N, "--code", ROOT, "--out", flown)
    assert code == 7 and (text.startswith("complete: NO: ") or text == "") and not re.search(r"\d\.\d", text)


@pytest.mark.parametrize("before, copy_same, main_same, want", [(True, True, True, 0), (False, True, True, 5), (True, False, True, 5), (True, True, False, 5)])
def test_the_trial_compares_before_and_after_the_copy(tmp_path, before, copy_same, main_same, want):
    pid = os.fork()
    if pid == 0:
        me = os.getpid()
        d = W.Flight([{"receive": 2, "tag": "t2", "hand_deg": [0.0, 0.0, 0.0]}], tmp_path / "trial", {"job": "trial", "tour": "s28171", "round": "PR3", "unscored": True},
                     trial=lambda *a: before, whole_same=lambda h: main_same if os.getpid() == me else copy_same)
        try:
            W.fly(Play(b=lambda x: x), d, 528171, tmp_path / "none")
            os._exit(99)
        except W.J.StopTour:
            os._exit(0)
    assert os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]) == want


def test_the_chance_of_a_false_alarm_is_the_published_one():
    """RELEASE_CHECK_RISK_2026-12-24.md, section 1: 16.5, 2.9 and 0.24 per cent; the tours 17 and 3 per cent."""
    for tid, want in (("s28166", {"H4_13": 0.165, "tour": 0.17}), ("s28170", {"H4_7": 0.029, "H4_5": 0.0024, "tour": 0.03}), ("s28169", {"tour": 0.0})):
        with np.load(OLD / f"{tid}.trace.npz") as z:
            tr = z["tr"]
        with np.load(OLD / f"{tid}.signals.npz") as z:
            s = {k: z[k] for k in z.files}
        got = R.alarms(tr, s)
        assert all(got[k] == pytest.approx(v, abs=0.0051 if k == "tour" else 0.0006) for k, v in want.items()), got


def test_the_page_has_the_rules_of_the_draft_letter_for_letter():
    page, draft = ((HERE / f).read_text(encoding="utf-8") for f in ("DESIGN_AIM_V3.md", "DRAFT_AIM_V3_NEW_TOURS_V2.md"))
    assert "P-260" in page and "NOT APPROVED" not in page and "DRAFT." not in page and R.R2.SENTENCE in page and "FINAL PAGE" in draft.splitlines()[4]

    def cut(t, a, b):
        return t[t.index(a):t.index(b)]
    for a, b in (("## 2. What stays", "## 3. Tours"), ("## 4. Flight", "## 5. Measured"), ("## 5. Measured value and words", "## 6. Stops"), ("## 6. Stops", "## 7. Hours")):
        assert cut(page, a, b) == cut(draft, a, b), a
