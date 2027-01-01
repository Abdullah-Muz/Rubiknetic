"""D63: repairs of 2027-01-01 (review REVIEW_PAUSING_AIM_2026-12-31.md, M1 to M4). Stored plans and practice records of round 4, and G4's own text of the tour on the toy. No MuJoCo, no planner, no physics."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import copy  # noqa: E402
import hashlib  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import types  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import aim_gaps as AG  # noqa: E402
import keep as K  # noqa: E402
import pause as P  # noqa: E402
import paused_aim_check as C  # noqa: E402
import pausing_source as S  # noqa: E402
import toy_world as W  # noqa: E402
from test_d63_aim import SEEDS, STORED, aimed_pairs, paused_after, toy_plan  # noqa: E402
from test_d63_pausing import PAUSING, pauser, split, tour  # noqa: E402

E9 = HERE.parent / "E9_scored_g4"
copied = lambda x: json.loads(json.dumps(x))  # noqa: E731


def practice(n: int) -> tuple[dict, bytes]:
    """(record, plan file) of a real tour of round 4, flown without a pause."""
    return json.loads((E9 / f"pilot_r4/run/results/PR4/s{n}.json").read_bytes()), (HERE.parent / f"D28_g4_planner/results/compiled/pilot_r4/seq_5{n}.json").read_bytes()


def as_if_paused(n: int, places: list) -> tuple[dict, bytes]:
    """The same real record, written as the pausing tour would have written it with pauses at ``places`` of the whole list: first part as plan file, the rest in the pauses."""
    rec, raw = practice(n)
    ops, ends = json.loads(raw)["ops"], [*places[1:], None]
    first = json.dumps({"ops": [*ops[:places[0]], {"op": "pause"}]}).encode()
    whole, rec["pauses"] = [*ops[:places[0]], {"op": "pause"}], []
    for i, j in zip(places, ends):
        plan = {"ops": [*ops[i:j], *([] if j is None else [{"op": "pause"}])]}
        whole[i:i + 1] = plan["ops"]
        rec["pauses"].append({"op": i, "outcome": "PLAN", "plan": plan, "plan_sha256": C.canonical_sha256(plan), "angle_table": AG.gaps(whole)})
    rec["plan_sha256"] = hashlib.sha256(first).hexdigest()
    return rec, first


# ---- M1: what the angle table does not know --------------------------------------------------------------------------------------------------------------------
def test_the_gaps_of_round_4_are_those_the_reviewer_counted():
    g = [AG.gaps(STORED[n]["ops"]) for n in SEEDS]
    assert sum(x["carries"] for x in g) == 47 and sum(len(x["unknown_carries"]) for x in g) == 11 and sum(len(x["unknown_pairs"]) for x in g) == 0 and sum(x["pairs"] for x in g) > 50


@pytest.mark.parametrize("n", SEEDS)
def test_robots_and_judges_names_for_the_gaps_agree_and_count_as_zero(n, monkeypatch):
    ops = STORED[n]["ops"]
    g, (pairs, carries) = AG.gaps(ops), C.gaps(ops)
    assert [[x["op"], x["pair"]] for x in g["unknown_pairs"]] == pairs and [[x["op"], x["carry"]] for x in g["unknown_carries"]] == carries
    full = AG.AIM.numbers()
    more = {**full, "added_by_a_carry": {**full["added_by_a_carry"], **{x["carry"]: [0, 0, 0] for x in g["unknown_carries"]}}}
    before = AG.AIM.angles(ops)
    monkeypatch.setattr(AG.AIM, "numbers", lambda: more)
    assert AG.AIM.angles(ops) == before and AG.gaps(ops)["unknown_carries"] == []                # the names are those aim.py looks for, and unknown means zero


def test_an_unknown_pair_is_named():
    ops = copied(STORED[28176]["ops"])
    i = next(i for i, o in enumerate(ops) if o["op"] == "a_receive")
    ops[i]["A_gid"] = "COAX-p97:n+q:y+q"
    g = AG.gaps([{"op": "pause"}, *ops])
    assert [x["op"] for x in g["unknown_pairs"]][0] == i + 1 and g["unknown_pairs"][0]["pair"].endswith(" > n+q:y+q") and g["unknown_pairs"][0]["receive"] == 2
    assert "KeyError" in AG.note([{"op": "a_receive"}])["not_worked_out"]                      # never an exception


def at_the_third_turn(n):
    return [m for m, o in enumerate(STORED[n]["ops"]) if o["op"] == "turn"][2] + 1


_toy: dict = {}


def toy_paused(tmp_path, n=28176) -> tuple[dict, bytes]:
    """A stored plan on the toy with a pause after the third turn, and what a runner adds to its record."""
    if n not in _toy:
        first, rest = paused_after(toy_plan(n), at_the_third_turn(n))
        rec, *_ = tour(tmp_path, first, PAUSING, pauser(lambda _m: copied(rest)))
        raw = (tmp_path / "plan.json").read_bytes()
        rec["plan_sha256"] = hashlib.sha256(raw).hexdigest()
        _toy[n] = json.loads(json.dumps({k: v for k, v in rec.items() if not k.startswith("_")}, default=float)), raw
    return copy.deepcopy(_toy[n])


@pytest.mark.parametrize("n", [28176, 28178])
def test_the_pause_writes_the_gaps_into_its_entry(tmp_path, n):
    rec, _ = toy_paused(tmp_path, n)
    (e,) = rec["pauses"]
    assert rec["safe_stop"] is None and e["angle_table"] == AG.gaps(STORED[n]["ops"]) and e["angle_table"]["carries"] > 0


def test_a_plan_refused_for_its_angle_has_its_gaps_written_down_too(tmp_path):
    p = toy_plan(28176)
    first, rest = paused_after(p, aimed_pairs(p["ops"])[0])
    rec, *_ = tour(tmp_path, first, PAUSING, pauser(lambda _m: copied(rest)))
    assert rec["pauses"][0]["outcome"] == P.MISFIT and rec["pauses"][0]["angle_table"] == AG.gaps(p["ops"])


# ---- M2: the angles of a paused tour, looked at by the judge ------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("n", SEEDS)
def test_practice_records_without_a_pause_pass_as_with_g4s_judge(n):
    rec, raw = practice(n)
    assert C.problems(rec, raw) == [] and C.expected_of_record(rec, raw) == C.AC.expected(json.loads(raw)) == rec["aim"]["angles_deg"] != {}


@pytest.mark.parametrize("n", SEEDS)
def test_real_angles_pass_with_one_and_with_two_pauses(n):
    ops, tried = STORED[n]["ops"], 0
    good = [i for i in range(len(ops) + 1) if i not in aimed_pairs(ops)]
    for places in [[i] for i in good] + [[a, b] for a, b in zip(good[1::3], good[2::3])]:
        rec, raw = as_if_paused(n, places)
        assert C.problems(rec, raw) == [] and C.expected_of_record(rec, raw) == rec["aim"]["angles_deg"]
        tried += 1
    assert tried > len(good)


def test_g4s_judge_would_fail_that_good_tour():
    """Why this check exists: the plan file holds the first part only."""
    rec, raw = as_if_paused(28176, [at_the_third_turn(28176)])
    only_the_file = C.AC.expected({"ops": C.real(json.loads(raw)["ops"])})
    assert only_the_file != rec["aim"]["angles_deg"] and C.problems(rec, raw) == []


@pytest.mark.parametrize("paused", [False, True])
def test_a_wrong_angle_is_caught(paused):
    tried = 0
    for n in SEEDS:
        good, raw = as_if_paused(n, [at_the_third_turn(n)]) if paused else practice(n)
        for k, v in good["aim"]["angles_deg"].items():
            for wrong in ([v[0] + 0.0001, v[1], v[2]], [v[1], v[0], v[2]], [-v[0], -v[1], v[2]], [0.0, 0.0, 0.0], None):
                rec = copy.deepcopy(good)
                if wrong is None:
                    del rec["aim"]["angles_deg"][k]
                else:
                    rec["aim"]["angles_deg"][k] = wrong
                assert any(p.startswith(f"receive {k}: the record says") for p in C.problems(rec, raw)), (n, k, wrong)
                tried += 1
    assert tried == 27 * 5


def test_an_angle_that_only_the_first_part_would_give_is_caught():
    """The likeliest fault of the program: the angles are not worked out again after the pause."""
    rec, raw = as_if_paused(28178, [at_the_third_turn(28178)])
    rec["aim"]["angles_deg"] = C.AC.expected({"ops": C.real(json.loads(raw)["ops"])})
    assert C.problems(rec, raw) and all("the record says no angle" in p for p in C.problems(rec, raw))


@pytest.mark.parametrize("n", SEEDS)
def test_a_half_turn_whose_receive_was_flown_before_the_pause_is_caught(n):
    """The record shows the right angles for the whole list, but the hand went to the cube before anybody knew the half turn. This must not pass."""
    for i in aimed_pairs(STORED[n]["ops"]):
        rec, raw = as_if_paused(n, [i])
        k = sum(o["op"] in C.RECEIVES for o in STORED[n]["ops"][:i])
        assert [p for p in C.problems(rec, raw) if p.startswith(f"receive {k} was flown before pause 0 with no angle, the whole list needs [")]


SPOIL = {"no plan in the pause": (lambda r: r["pauses"][0].pop("plan"), "NOT_CHECKABLE: pause 0: its plan is not in the record"),
         "another plan in the pause": (lambda r: r["pauses"][0]["plan"]["ops"].pop(), "NOT_CHECKABLE: pause 0: its plan is not the one of its hash"),
         "another place": (lambda r: r["pauses"][0].update(op=1), "NOT_CHECKABLE: pause 0 is at place 1"),
         "no entry of the pause": (lambda r: r.update(pauses=[]), "NOT_CHECKABLE: the operations put together"),
         "a refused pause, but the tour went on": (lambda r: r["pauses"][0].update(outcome="MISFIT"), "NOT_CHECKABLE: pause 0 ended with 'MISFIT'"),
         "another list of operations": (lambda r: r["ops"].reverse(), "NOT_CHECKABLE: the operations put together"), "another plan file": (lambda r: r.update(plan_sha256="0" * 64), "NOT_CHECKABLE: the plan file"),
         "no angles": (lambda r: r.pop("aim"), "NOT_CHECKABLE: the record has no angles"), "another angle table": (lambda r: r["online_rules"].update(aim="0" * 64), "registered angle table"),
         "a half turn named as not aimed": (lambda r: r["aim"]["not_aimed"].update(t1="made up"), "named as not aimed"),
         "gaps not written down": (lambda r: r["pauses"][0].pop("angle_table"), "pause 0: what the angle table does not know"),
         "a gap left out": (lambda r: r["pauses"][0]["angle_table"]["unknown_carries"].pop(), "pause 0: what the angle table does not know"),
         "nonsense": (lambda r: r.update(pauses=[7]), "NOT_CHECKABLE: plan or record is not in the agreed form")}


@pytest.mark.parametrize("what", sorted(SPOIL))
def test_a_record_that_does_not_fit_together_never_passes(what):
    n = next(n for n in SEEDS if AG.gaps(STORED[n]["ops"])["unknown_carries"])
    rec, raw = as_if_paused(n, [at_the_third_turn(n)])
    assert C.problems(rec, raw) == []
    spoil, words = SPOIL[what]
    spoil(rec)
    p = C.problems(rec, raw)
    assert any(words in x for x in p), p
    assert all(not x.startswith("NOT_CHECKABLE: p") for x in p) or C.expected_of_record(rec, raw) is None


def test_the_record_that_the_pausing_tour_itself_writes_passes(tmp_path):
    rec, raw = toy_paused(tmp_path)
    assert C.problems(rec, raw) == [] and len(rec["aim"]["angles_deg"]) == len(aimed_pairs(STORED[28176]["ops"]))
    k = next(iter(rec["aim"]["angles_deg"]))
    rec["aim"]["angles_deg"][k][0] += 0.01
    assert C.problems(rec, raw)[0].startswith(f"receive {k}: the record says")


def test_a_tour_that_the_pause_stopped_is_checked_as_far_as_it_was_known(tmp_path):
    first, _ = paused_after(toy_plan(28176), at_the_third_turn(28176))
    rec, *_ = tour(tmp_path, first, PAUSING, pauser(lambda _m: None))
    raw = (tmp_path / "plan.json").read_bytes()
    rec["plan_sha256"] = hashlib.sha256(raw).hexdigest()
    assert rec["pauses"][0]["outcome"] == P.NO_PLAN and C.problems(rec, raw) == []


def test_the_check_imports_nothing_of_the_robot():
    text = (HERE / "paused_aim_check.py").read_text(encoding="utf-8")
    assert "aim_gaps" not in text.split('"""', 2)[2] and "import aim" not in text and "D28" not in text


# ---- M4: a disturbed tour keeps its record ---------------------------------------------------------------------------------------------------------------------------
def disturbed(tmp_path, ask=None, before=None):
    """(module of the pausing tour on the toy, arguments of scored_tour) for a tour whose third operation is followed by a pause in which something moves."""
    ho, _ = W.modules()
    first, rest = split("tbactybat", 5)
    there = []

    def state(arm, h):
        there[:] = [arm, h]
        return {**P.physics_state(arm.d, W.DATA), **P.controller_state(arm, h)}

    def moves(_m):
        there[0].step(1)
        return rest
    if before:
        before(ho)
    mod = S.load(ho, text=PAUSING, name="tour")
    mod.PAUSE = pauser(ask or moves, state)(ho)
    f = tmp_path / "plan.json"
    f.write_text(json.dumps(first))
    return mod, {"seed": 28163, "hold": "c1", "plan_path": str(f)}


def e9():
    spec = importlib.util.spec_from_file_location("d63_ro_e9_run", E9 / "run.py")
    m = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = m
    spec.loader.exec_module(m)
    return m


def job(R) -> dict:
    return {**dict.fromkeys(R.TRIAL_FIELDS), "plan_sha256": "0" * 64, "exp": "G5X", "tid": "x1", "seed": 28163, "hold": "c1", "scored": False, "commit": "c", "head": "h", "start_k": 1, "draw_seed": None, "r": 0,
            "failure_reason_map": {"harness_exception": "OTHER", "void_start": "OTHER"}}


def executor(run):
    nothing = staticmethod(lambda: None)
    return types.SimpleNamespace(reset_phase=nothing, simulation_started=lambda: True, teardown=lambda: None, run_tour=lambda trial, seeds: run())


def test_g4s_runner_alone_loses_the_record_and_with_keep_it_is_saved(tmp_path):
    R = e9()
    mod, how = disturbed(tmp_path)
    _, rec, arrays = R.run_job(job(R), executor(lambda: mod.scored_tour(**how)))
    assert "NotStill" in rec["harness_exception"] and "pauses" not in rec and "ops" not in rec and arrays == {}                                # the finding M4
    mod, how = disturbed(tmp_path)
    _, rec, arrays = R.run_job(job(R), executor(lambda: K.tour(mod, tmp_path / "kept", "x1", **how)))
    assert "NotStill" in rec["harness_exception"] and "pauses" not in rec                                                                      # G4's runner is as it was ...
    d = tmp_path / "kept" / "x1_1"
    assert sorted(f.name for f in d.iterdir()) == ["broken.json", "record_so_far.json", "signals_so_far.npz", "trace_so_far.npz"]              # ... and the record is there
    kept, b = json.loads((d / "record_so_far.json").read_text()), json.loads((d / "broken.json").read_text())
    assert kept["pauses"][0]["outcome"] == P.NOT_STILL and kept["pauses"][0]["detail"] and kept["ops"][:5] and kept["aim"] and kept["program"]["name"] == S.NAME
    assert b["disturbed_during_a_pause"] and b["no_result"] and b["record_kept"] and b["pauses_finished"] == 0
    with np.load(d / "trace_so_far.npz") as z:
        assert len(z["tr"]) > 0 and len(z["phases"]) > 0


def test_the_same_error_goes_on_with_the_list_of_what_was_kept_and_nothing_is_overwritten(tmp_path):
    for n in (1, 2):
        mod, how = disturbed(tmp_path)
        with pytest.raises(P.NotStill) as e:
            K.tour(mod, tmp_path / "kept", "x1", **how)
        k = e.value.kept
        assert k["folder"] == str(tmp_path / "kept" / f"x1_{n}") and len(k["files"]) == 4
        for name, sha in k["files"].items():
            assert hashlib.sha256((Path(k["folder"]) / name).read_bytes()).hexdigest() == sha


def test_another_error_after_a_pause_is_kept_too_and_a_good_tour_leaves_no_folder(tmp_path):
    def ask(_m):
        return split("tbactybat", 5)[1]

    def breaks(ho):
        real = ho.Handoff.step
        ho.Handoff.step = lambda self, *a, **k: real(self, *a, **k) if not getattr(mods[0].PAUSE, "log", []) else (_ for _ in ()).throw(MemoryError("made up"))
    mods = [types.SimpleNamespace(PAUSE=None)]
    mod, how = disturbed(tmp_path, ask, breaks)
    mods[0] = mod
    with pytest.raises(MemoryError) as e:
        K.tour(mod, tmp_path / "kept", "x1", **how)
    assert len(e.value.kept["files"]) == 4 and json.loads((tmp_path / "kept/x1_1/record_so_far.json").read_text())["pauses"][0]["outcome"] == P.PLAN
    mod, how = disturbed(tmp_path, ask)
    rec, arrays = K.tour(mod, tmp_path / "none", "x1", **how)
    assert rec["safe_stop"] is None and rec["pauses"][0]["outcome"] == P.PLAN and set(arrays) == {"trace", "signals"} and not (tmp_path / "none").exists()


def test_what_cannot_be_saved_does_not_hide_the_error(tmp_path):
    (tmp_path / "kept").write_text("a file, no folder")
    mod, how = disturbed(tmp_path)
    with pytest.raises(P.NotStill) as e:
        K.tour(mod, tmp_path / "kept", "x1", **how)
    assert set(e.value.kept) == {"not_saved"}


def test_an_error_before_the_first_pause_leaves_its_text_only(tmp_path):
    """A limit, written down in REPAIRS_2027-01-01.md: the record hangs on the pause."""
    mod, how = disturbed(tmp_path)
    with pytest.raises((OSError, FileNotFoundError)) as e:
        K.tour(mod, tmp_path / "kept", "x1", **{**how, "plan_path": str(tmp_path / "no such plan")})
    assert list(e.value.kept["files"]) == ["broken.json"]


# ---- M3: a second plan that begins with a half turn -----------------------------------------------------------------------------------------------------------------------
def test_the_count_over_the_plans_of_round_4():
    import first_turns as FT
    c = FT.count([STORED[n]["ops"] for n in SEEDS])
    assert c["first_operation"] == {"b_receive": 7, "carry": 2, "turn": 1} and c["half_turns_after"] == {"a_receive": 27} and c["faces_turned_at_once"] == {"U on +x": 1} and c["last_operation"] == {"turn": 10}
    ops = STORED[28176]["ops"]
    i = aimed_pairs(ops)[0]
    assert FT.count([ops[i:]])["first_operation"] == {"half turn": 1} and FT.count([ops[i:]])["half_turns_after"]["the start"] == 1


def test_the_stored_count_says_what_the_page_says():
    c = json.loads((HERE / "results/first_turns_2027-01-01.json").read_bytes())
    half = {k: v["first_operation"].get("half turn", 0) for k, v in c.items()}
    assert (c["together"]["plans"], half["together"], half["scored"], half["round4"]) == (168, 8, 3, 0) and c["scored"]["plans"] == 30
    assert c["together"]["faces_turned_at_once"] == {"U on +x": 28} and c["together"]["same_faces_first_but_not_turned_at_once"] == 0 and c["together"]["half_turns_after"] == {"a_receive": 318, "the start": 8}
    assert c["together"]["ways_round"]["shortest"] == 6 and set(c["together"]["ways_round"]["the_shortest_ones"]) == {"chhchh", "hhcchh"}
    import first_turns as FT
    w = FT.ways_round([p["steps"] for p in STORED.values()])
    assert w["shortest"] == 8 and sum(w["into_the_start_grasp_by"].values()) > 10


class MadeUpPlanner:
    """A graph of five states instead of the real one: arm A in the start grasp with U (or, after one way round, F) on its free side; a way round is a carry and two handoffs. No G4 file is asked."""
    _B = _G = None
    _start = ("A", "home", 0)

    def __init__(self, without=()):
        def neighbours(_B, _G, s):
            arm, g, o = s
            h = lambda a, b: ("handoff", {"holder": arm, "hold_grasp": g, "receiver": a, "recv_grasp": b})  # noqa: E731
            yield from {("A", "home"): [(1, ("reorient", None), ("A", "up", 1 - o))], ("A", "up"): [(100, h("B", "bz"), ("B", "bz", o))], ("B", "bz"): [(100, h("A", "home"), ("A", "home", o))]}[arm, g]

        def steps(_B, prev, node):
            out = []
            while node in prev:
                p, (kind, info) = prev[node]
                out.append({"turn": lambda: {"kind": "turn", "move": str(info[0]), "edge": ("turn", p[0][1], "x", info[0].quarter_turns)},
                            "handoff": lambda: {"kind": "handoff", "edge": ("handoff", info["holder"], info["hold_grasp"], info["receiver"], info["recv_grasp"])},
                            "reorient": lambda: {"kind": "reorient", "edge": ("reorient", "A", p[0][1], node[0][1])}}[kind]())
                node = p
            return out[::-1]
        GR = types.SimpleNamespace(neighbours=neighbours, turnable=lambda _B, _G, s: (("U", "F")[s[2]], {"half_ok": True}) if s[:2] == ("A", "home") else (None, None))
        self._mod = types.SimpleNamespace(GR=GR, _steps=steps, edge_key=lambda _B, s, how, s2: (how[0], s[1]))
        self.allowed = {(k, g) for k in ("turn", "handoff", "reorient") for g in ("home", "up", "bz")} - set(without)


def kinds(p):
    return "".join({"turn": "t", "handoff": "h", "reorient": "c"}[s["kind"]] for s in p["steps"])


def test_the_rule_for_the_second_plan_on_a_made_up_graph():
    import return_home as RH
    from rubiknetic.cube_logic import parse
    plan = lambda moves, f=None, **kw: RH.HomePlanner(f or MadeUpPlanner()).plan(parse(moves), home=False, **kw)  # noqa: E731
    assert kinds(plan("U2")) == "t" and kinds(plan("U2", aimed=True)) == "chhchht"                       # off: as today. On: once round, as the shortest way in the stored plans
    assert RH.begins_unaimed(plan("U2")["steps"]) and not RH.begins_unaimed(plan("U2", aimed=True)["steps"])
    for moves in ("U", "U'", "F2", "F", "F2 U2", "U F2 U2", "U' F2"):                                    # not the case: the same plan with and without
        assert plan(moves, aimed=True) == plan(moves) and plan(moves) is not None
    assert kinds(plan("U2 F U2", aimed=True)) == "chhchht" + "chht" * 2 and kinds(plan("U2 F U2")) == "t" + "chht" * 2
    assert plan("U2", MadeUpPlanner(without=[("handoff", "up")]), aimed=True) is None                       # no way: no plan, never one without an angle
    p = RH.HomePlanner(MadeUpPlanner()).plan(parse("U2"), unrolled=True, aimed=True)
    assert p is not None and not RH.begins_unaimed(p["steps"])


def test_the_rule_is_off_as_delivered():
    import inspect

    import return_home as RH
    assert inspect.signature(RH.HomePlanner.plan).parameters["aimed"].default is False and S.ENABLED is False
    assert not [f.name for f in HERE.glob("*.py") if not f.name.startswith("test_") and "aimed=True" in f.read_text(encoding="utf-8")]
