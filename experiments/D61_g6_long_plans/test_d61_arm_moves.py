"""D61, R1: the comparison of arm moves, on made-up compiled plans and records, and (if they can be read) on PR3's own. MuJoCo is blocked.

PR3's plans and records are not on this branch: the folder of the main checkout is read, never written (D61_PR3_ROOT names another one). Without it those tests are skipped."""
import sys

sys.modules["mujoco"] = None
sys.dont_write_bytecode = True

import copy  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import pytest  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arm_moves as A  # noqa: E402

ROOT = Path(os.environ.get("D61_PR3_ROOT", "/mnt/c/dev/Rubiknetic"))
PLANS, RECORDS = ROOT / "experiments/D28_g4_planner/results/compiled/pilot_r3", ROOT / "experiments/E9_scored_g4/pilot_r3/run/results/PR3"
needs_pr3 = pytest.mark.skipif(not (PLANS.is_dir() and RECORDS.is_dir()), reason="PR3's plans and records are not here")

Q0, Q1, Q2 = [0.0] * 7, [0.5, 0.2, 0.0, 1.0, 0.0, 0.3, 0.0], [1.0, 0.4, 0.0, 2.0, 0.0, 0.6, 0.0]
AX, AY, BX, BZ = "COAX-p97:n-x:y+y", "COAX-p97:n-y:y+z", "COAX-c1:n+x:y+y", "COAX-c1:n+x:y+z"


# ---- a made-up compiled plan: turn, carry, to B, back to A, turn on the side +y ----------------------------------------------------------------------
def made_up(q1=Q1, q2=Q2, b_grasp=BX, mid=None) -> dict:
    way1 = [Q0, mid or list(np.mean([Q0, q1], axis=0)), q1]
    steps = [{"kind": "turn", "move": "R", "face_dir": "+x", "edge": ["turn", AX, BX, 1]}, {"kind": "reorient", "edge": ["reorient", "A", AX, AY]}, {"kind": "handoff", "edge": ["handoff", "A", AY, "B", b_grasp]},
             {"kind": "handoff", "edge": ["handoff", "B", b_grasp, "A", AY]}, {"kind": "turn", "move": "B2", "face_dir": "+y", "edge": ["turn", AY, "COAX-c1:n+y:y+x", 2]}]
    fk = lambda q: {"kind": "fk", "q": q}  # noqa: E731
    ops = [{"op": "turn", "move": "R", "side": "+x", "A_gid": AX, "nomA": fk(Q0), "plan": {"chosen": {"q_grasp": Q0}}},
           {"op": "carry", "A_gid": AY, "nomA": fk(q1), "plan": {"chosen": {"waypoints": way1, "q_end": q1}}},
           {"op": "b_receive", "A_gid": AY, "B_gid": b_grasp, "nomA": fk(q1), "plan": {"ok": True}},
           {"op": "a_receive", "A_gid": AY, "B_gid": b_grasp, "nomA": fk(q2), "plan": {"qA_start": q1, "qA_retreat": q1, "chosen": {"waypoints": [q1, q2], "q_app": q2, "q_grasp": q2}}},
           {"op": "turn", "move": "B2", "side": "+y", "A_gid": AY, "nomA": fk(q2), "plan": {"chosen": {"waypoints": [Q0, Q1], "q_grasp": Q1}}}]
    return {"meta": {"moves": "R B2"}, "steps": steps, "ops": ops, "fail": None}


def made_up_record(plan: dict, raw: bytes, tid="s1") -> dict:
    g = {"ok": True, "shifted": False, "shift_rad": [0.0] * 7, "start_dev_rad": 0.001}
    roll = 90.0 if plan["steps"][2]["edge"][4] == BZ else 0.0
    pads = lambda r: {"pads": {"rolled_deg": r}}  # noqa: E731
    return {"trial_id": tid, "draw_seed": 1, "plan_sha256": hashlib.sha256(raw).hexdigest(), "hold": "c1", "ops_completed": 5, "ops": [0] * 5, "safe_stop": None,
            "state_matches_expected": True, "retries": 0, "fault": None, "handoff_logs": {"1": {}, "2": {"start_guard": g}}, "carry_logs": {"1": {"start_guard": copy.deepcopy(g)}},
            "phases": {"TP_t0": pads(0.0), "P1_1": pads(roll), "TP_t4": {}}, "turn_logs": {"t0": {}, "t4": pads(roll)}}


def known(*plans) -> dict:
    return {f"s{i}": A.moves(p) for i, p in enumerate(plans)}


def test_the_same_plan_is_known_and_each_move_was_made_once():
    r = A.report(A.moves(made_up()), known(made_up()))
    assert [(r[k]["moves"], r[k]["never"], r[k]["once"]) for k in ("arm_A_moves", "arm_A_stands", "arm_B_moves")] == [(2, 0, 2), (3, 0, 3), (3, 0, 1)]
    assert {k: r["arm_B_moves"][k] for k in ("made_before", "never", "cannot_be_compared")} == {"made_before": 1, "never": 0, "cannot_be_compared": 2}
    r = A.report(A.moves(made_up()), known(made_up(), made_up()))
    assert all(r[k]["never"] == r[k]["once"] == 0 and r[k]["list"] == [] for k in r)


def shifted(q, joint, by):
    q = list(q)
    q[joint] += by
    return q


@pytest.mark.parametrize("by,new", [(0.19, 0), (0.21, 2), (-0.21, 2)])
@pytest.mark.parametrize("joint", range(7))
def test_another_posture_makes_every_move_from_or_to_it_new(joint, by, new):
    """The posture between carry and receive differs: both moves of arm A and the stand in between are new."""
    r = A.report(A.moves(made_up(q1=shifted(Q1, joint, by))), known(made_up(), made_up()))
    assert r["arm_A_moves"]["never"] == new and [x["step"] for x in r["arm_A_moves"]["list"]] == [1, 3][:new]
    assert r["arm_A_stands"]["never"] == new // 2
    assert all(abs(x["nearest_rad"] - abs(by)) < 1e-3 for x in r["arm_A_moves"]["list"])


def test_another_way_between_the_same_postures_is_new_but_not_by_the_ends():
    p = made_up(mid=[0.25, 1.1, 0.0, 0.5, 0.0, 0.15, 0.0])
    r = A.report(A.moves(p), known(made_up(), made_up()))["arm_A_moves"]
    assert (r["never"], r["ends_only"]["never"], [x["step"] for x in r["list"]]) == (1, 0, [1])


@pytest.mark.parametrize("joint", range(7))
def test_a_whole_turn_is_another_posture_unless_ignored(joint):
    p = made_up(q1=shifted(Q1, joint, 2 * np.pi), q2=shifted(Q2, joint, 2 * np.pi), mid=shifted(Q0, joint, 1.0))
    p["ops"][1]["plan"]["chosen"]["waypoints"][0] = Q0
    r = A.report(A.moves(p), known(made_up(), made_up()))["arm_A_moves"]
    assert r["never"] == 2                                           # the receive is the same way one turn further round, the carry is really another way
    assert r["whole_turns_ignored"]["never"] == (1 if joint in A.TURNING else 2)


def test_more_or_fewer_points_on_the_same_way_change_nothing():
    a = A.way([Q0, Q1])
    b = A.way([Q0, *[list(np.array(Q1) * s) for s in (0.1, 0.15, 0.7)], Q1])
    assert A.apart(a, b) < 1e-12 and A.apart(a, A.way([Q1, Q0])) > 0.9
    assert np.array_equal(A.way([Q1]), A.way([Q1, Q1])) and np.array_equal(a[0], Q0) and np.array_equal(a[-1], Q1)


def test_a_new_move_that_comes_back_is_listed_each_time_but_counted_once():
    p = made_up(q1=shifted(Q1, 3, 1.0))
    back = {"kind": "reorient", "edge": ["reorient", "A", AY, AX]}
    old = p["ops"][1]["plan"]["chosen"]["waypoints"]
    op = {"op": "carry", "A_gid": AX, "plan": {"chosen": {"waypoints": old[::-1]}}}
    p["steps"][2:2], p["ops"][2:2] = [back, p["steps"][1]], [op, p["ops"][1]]
    r = A.report(A.moves(p), known(made_up()))["arm_A_moves"]
    assert (r["never"], r["different_never"]) == (4, 3) and [x["same_as_step"] for x in r["list"]] == [None, None, 1, None]


def test_arm_b_rolls_and_only_a_turn_brings_it_back():
    names = [m["name"].split(", ")[1] for m in A.moves(made_up(b_grasp=BZ))[2]]
    assert names == ["rolled 0", "rolled 90", "rolled 180"]
    r = A.report(A.moves(made_up(b_grasp=BZ)), known(made_up(), made_up()))["arm_B_moves"]
    assert (r["never"], [x["made_in_pr3"] for x in r["list"]], [x["nearest_rad"] for x in r["list"]]) == (2, [0, 0], [None, None])


@pytest.mark.parametrize("spoil", [lambda p: p.update(fail={"kind": "ik"}), lambda p: p.update(ops=[]), lambda p: p["ops"].pop(), lambda p: p["ops"].reverse(),
                                   lambda p: p["ops"][3]["plan"].update(qA_start=Q0, qA_retreat=Q0)])
def test_a_plan_that_is_not_compiled_or_jumps_is_refused(spoil):
    p = made_up()
    spoil(p)
    with pytest.raises(ValueError):
        A.moves(p)


RECORD_FAULTS = {
    "another plan file": lambda r: r.update(plan_sha256="0" * 64), "hold": lambda r: r.update(hold="straddle"), "not completed": lambda r: r.update(ops_completed=4),
    "retry or fault": lambda r: r.update(retries=1),
    "arm A was shifted by a whole turn or began elsewhere": lambda r: r["carry_logs"]["1"]["start_guard"].update(shifted=True, shift_rad=[6.283185, 0, 0, 0, 0, 0, 0]),
    "arm B rolled otherwise than worked out": lambda r: r["phases"]["P1_1"]["pads"].update(rolled_deg=-90.0)}


@pytest.mark.parametrize("b_grasp", [BX, BZ])
def test_only_tours_that_carried_out_their_plan_count(tmp_path, b_grasp):
    (tmp_path / "plans").mkdir()
    plan = made_up(b_grasp=b_grasp)
    raw = json.dumps(plan).encode()
    (tmp_path / "plans/seq_1.json").write_bytes(raw)
    for i, name in enumerate([None, *RECORD_FAULTS]):
        rec = made_up_record(plan, raw, f"s{i}")
        if name:
            RECORD_FAULTS[name](rec)
        (tmp_path / f"s{i}.json").write_text(json.dumps(rec))
    good, bad = A.load(tmp_path / "plans", tmp_path)
    assert list(good) == ["s0"] and list(bad.values()) == [[k] for k in RECORD_FAULTS]


# ---- PR3 -------------------------------------------------------------------------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def pr3():
    return A.load(PLANS, RECORDS)


@needs_pr3
def test_all_ten_tours_can_be_used(pr3):
    good, bad = pr3
    assert len(good) == 10 and bad == {}
    assert [sum(len(v[k]) for v in good.values()) for k in range(3)] == [133, 142, 142]      # 82 receives and 51 carries; 82 receives of B and 60 turns


@needs_pr3
def test_the_reviewers_count_comes_out_by_another_way(pr3):
    """Review R1: 10 of 39 different moves occurred only once, found by grouping end postures. Here: each move against the other nine tours, over the whole way.
    The review groups all tours, so a move made twice in one tour only is no "once" there; here it would be new for the other nine."""
    t = A.among_themselves(pr3[0])
    assert t["arm_A_moves, way"]["0.2"] == {"moves": 133, "made_before": 123, "never": 10, "cannot_be_compared": 0, "once": 29}
    assert t["arm_A_moves, ends"]["0.2"]["never"] == 10
    assert (t["arm_A_stands, way"]["0.2"]["never"], t["arm_B_moves, way"]["0.2"]["never"]) == (11, 3)
    b = t["arm_B_moves, way"]["0.2"]
    assert b["made_before"] + b["never"] + b["cannot_be_compared"] == b["moves"] == 142 and b["made_before"] <= 142 - 117


@needs_pr3
def test_a_pr3_plan_given_as_a_new_plan_holds_nothing_new_and_a_bent_one_does(pr3):
    f = sorted(PLANS.glob("seq_*.json"))[0]
    p = json.loads(f.read_bytes())
    r = A.report(A.moves(p), pr3[0])
    assert [r[k]["never"] for k in r] == [0, 0, 0]
    i = next(i for i, o in enumerate(p["ops"]) if o["op"] == "a_receive")
    for w in p["ops"][i]["plan"]["chosen"]["waypoints"][5:9]:
        w[3] += 0.7                                                  # joint 4 bends further in the middle of the way
    r = A.report(A.moves(p), pr3[0])["arm_A_moves"]
    assert [x["step"] for x in r["list"] if x["made_in_pr3"] == 0] == [i] and r["ends_only"]["never"] == 0


def test_an_unknown_step_of_arm_b_is_new_even_without_joint_angles():
    r = A.report(A.moves(made_up(b_grasp=BZ)), known(made_up()))["arm_B_moves"]
    assert (r["made_before"], r["never"], r["cannot_be_compared"]) == (0, 2, 1)


@pytest.mark.parametrize("i,key", [(0, "move"), (0, "side"), (0, "A_gid"), (1, "A_gid"), (2, "A_gid"), (2, "B_gid"), (3, "A_gid"), (3, "B_gid"), (4, "move")])
def test_every_name_of_an_operation_must_fit_its_step(i, key):
    for spoil in (lambda o: o.update({key: "other"}), lambda o: o.pop(key)):
        p = made_up()
        spoil(p["ops"][i])
        with pytest.raises(ValueError, match="name different things"):
            A.moves(p)


def test_the_largest_distance_that_counted_is_reported():
    r = A.report(A.moves(made_up(q1=shifted(Q1, 3, 0.15))), known(made_up()))["arm_A_moves"]
    assert r["never"] == 0 and r["largest_counted_as_the_same_rad"] == 0.15
