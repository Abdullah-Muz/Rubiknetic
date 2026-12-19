"""D54: phase expansion, visibility model and check-point scheduler on the compiled fixture plans (no simulation)."""
from __future__ import annotations

import copy
import json

import numpy as np
import pytest
from conftest import ROOT

from rubiknetic.cube_logic import GeometricCube, parse
from rubiknetic.perception.facelets import SLOTS, from_geometric
from rubiknetic.perception.hypothesis import predict_after
from rubiknetic.g5_motion import phases as PH
from rubiknetic.g5_motion import schedule as S
from rubiknetic.g5_motion import visibility as V

D47 = ROOT / "experiments" / "D47_g5_perception"


# ------------------------------------------------------------------------------------------------------- phases
def test_phase_names_unique_and_counts(plans):
    for name, plan in plans.items():
        ph = PH.expand(plan)
        names = [p.name for p in ph]
        assert len(names) == len(set(names)), name
        ops = [o["op"] for o in plan["ops"]]
        assert sum(p.family == "TURN" for p in ph) == ops.count("turn")
        assert sum(p.family == "H6" for p in ph) == ops.count("b_receive")
        assert sum(p.family == "R6" for p in ph) == ops.count("a_receive")
        assert sum(p.family == "C2" for p in ph) == ops.count("carry")
        assert names[0] == "H0" and names[-1] == "HOLD_end"
        assert all(S.rotation_check(p.R) for p in ph)


def test_phase_names_seq178000(plan178000):
    names = PH.phase_names(plan178000)
    assert names[:12] == ["H0", "Z_t0", "TP_t0", "TA_t0", "TURN_t0", "TR_t0", "C1_park", "C2_carry",
                          "Z_1", "P1_1", "H1_1", "H2_1"]
    assert "C1_park#2" in names and "C2_carry#2" in names
    # carry op 13 is followed by another carry (op 14): C3_unpark there, none before a b_receive
    assert names.count("C3_unpark") == 1
    assert "TP_t2" in names and "R6_2" in names and "H6_1" in names
    assert "HOLD_end" == names[-1]


def test_turn_tag_suffix_for_consecutive_turns(plan178000):
    plan = copy.deepcopy(plan178000)
    i = 0                                                   # first op: turn U' at +x; duplicate it (same A grasp)
    plan["ops"].insert(1, copy.deepcopy(plan["ops"][i]))
    plan["steps"].insert(1, copy.deepcopy(plan["steps"][i]))
    names = PH.phase_names(plan)
    assert "TP_t0" in names and "TP_t0+" in names and "TR_t0+" in names


def test_inconsistent_plan_rejected(plan178000):
    plan = copy.deepcopy(plan178000)
    plan["steps"][0]["orientation"] = "U-x/B+z"
    with pytest.raises(PH.PlanMismatch):
        PH.expand(plan)
    plan = copy.deepcopy(plan178000)
    plan["ops"][4]["A_gid"] = "COAX-p97:n+y:y+z"             # a turn with a grasp A does not have
    with pytest.raises(PH.PlanMismatch):
        PH.expand(plan)


def test_orientation_changes_only_in_carry(plans):
    for plan in plans.values():
        ph = PH.expand(plan)
        for a, b in zip(ph, ph[1:]):
            if a.R != b.R:
                assert b.family == "C2", (a.name, b.name)


# --------------------------------------------------------------------------------------------------- visibility
def test_cameras_match_d47_calibration():
    cal = json.loads((D47 / "calibration.json").read_text())
    got = {c["name"]: tuple(c["pos"]) for c in cal["cameras"]}
    assert got == V.OPTION_B_CAMERAS
    for c in cal["cameras"]:                                 # every camera looks at C
        p, f = np.array(c["pos"]), np.array(c["forward"])
        s = (V.C_WORLD[0] - p[0]) / f[0] if abs(f[0]) > 1e-6 else (V.C_WORLD[1] - p[1]) / f[1]
        assert np.allclose(p + s * f, V.C_WORLD, atol=1e-6)


def test_cube_centre_against_plan_grasps(plans):
    """a_receive nominal A poses: gripper base - C lies along the grasp's approach axis n (D22 world_grasps)."""
    n_checked = 0
    for plan in plans.values():
        for op in plan["ops"]:
            if op["op"] == "a_receive" and op["nomA"]["kind"] == "pose":
                d = np.array(op["nomA"]["p"]) - np.array(V.C_WORLD)
                n = V.parse_gid(op["A_gid"])["n"]
                assert np.linalg.norm(d - (d @ n) * n) < 1e-6 and d @ n > 0.1
                n_checked += 1
    assert n_checked > 20


def test_facing_reproduces_d47_view_table_pattern():
    """FACT check: at the G2 pose the facing test gives a camera a world face iff D47's view table shows accepted
    facelets there (design §2.2; fixed cameras only)."""
    table = json.loads((D47 / "view_faces.json").read_text())["table"]
    dirs = {"+x toward B": "+x", "-x toward A": "-x", "+y gripped": "+y", "-y gripped": "-y", "+z top": "+z",
            "-z bottom": "-z"}
    R = np.array(PH.RC_G2)
    facing = V.camera_facing(R)
    wf = V.world_face_of(R)
    face_at = {v: k for k, v in wf.items()}
    for ci, cam in enumerate(V.OPTION_B_CAMERAS):
        for label, d in dirs.items():
            f = face_at[d]
            n_model = int(sum(facing[ci, i] for i in range(54) if SLOTS[i][0] == f))
            assert (n_model > 0) == (max(table[cam][label]) > 0), (cam, label, n_model)


def test_pad_coverage_counts():
    R = np.array(PH.RC_G2)
    assert V.pad_covered("COAX-p97:n-x:y+y", R).sum() == 4
    assert V.pad_covered("COAX-c1:n+x:y+y", R).sum() == 2
    cov = V.pad_covered("COAX-p97:n-x:y+y", R)
    P, N = V.facelet_frames(R)
    assert np.all(np.abs(N[cov] @ np.array([0, 1.0, 0])) > 0.99)       # only on the +-y (pad) faces
    with pytest.raises(ValueError):
        V.parse_gid("SIDE-p97:n-x:x+y:e+y")


# ----------------------------------------------------------------------------------------------------- schedule
def _apply_all(moves: str) -> str:
    g = GeometricCube()
    for m in parse(moves):
        g = g.apply(m)
    return "".join(from_geometric(g))


def test_schedule_deterministic(plans):
    for plan in plans.values():
        assert S.build_schedule(plan).digest() == S.build_schedule(plan).digest()


def test_expected_beliefs_follow_the_oracle(plans):
    for plan in plans.values():
        sch = S.build_schedule(plan)
        fin = [c for c in sch.candidates if c.kind == "final"][0]
        assert fin.expected == _apply_all(plan["meta"]["moves"])
        for c in sch.candidates:
            if c.kind == "post_turn":
                assert c.expected == predict_after(c.pre_turn, c.commanded)
        h0 = sch.candidates[0]
        assert h0.phase == "H0" and h0.expected == S.SOLVED and h0.turns_before == 0


def test_o_points_all_possible_on_fixtures(plans):
    for name, plan in plans.items():
        sch = S.build_schedule(plan)
        ops = [o["op"] for o in plan["ops"]]
        o = sch.o_points()
        cnt = lambda k: sum(p.o_point == k for p in o)                 # noqa: E731
        assert cnt("O0") == 1 and cnt("O5") == 1, name
        assert cnt("O1") == cnt("O2") == ops.count("turn"), name
        assert cnt("O3") == ops.count("b_receive") + ops.count("a_receive"), name
        assert cnt("O4") == ops.count("carry"), name
        assert all(p.min_discriminating >= 2 for p in o)
        for p in sch.candidates:                            # contact phases are never candidates
            assert p.family not in ("TURN", "H2", "H3", "H4", "R2", "R3", "R4")


def test_settle_and_visibility_thresholds_bite(plan178000):
    sch = S.build_schedule(plan178000, cfg=S.ScheduleConfig(min_settle_s=0.6))
    assert all(not p.possible for p in sch.candidates if p.family in ("Z", "P1", "C1", "TR"))
    assert all(p.possible for p in sch.candidates if p.family in ("H6", "R6", "C2"))
    sch2 = S.build_schedule(plan178000, cfg=S.ScheduleConfig(min_visible=60))
    assert not sch2.points


def test_world_states_override_changes_only_after_the_turn(plan178000):
    j = next(i for i, o in enumerate(plan178000["ops"]) if o["op"] == "turn" and i > 0)
    base = S.world_states(plan178000)
    faulted = S.world_states(plan178000, moves={j: "none"})
    ph = PH.expand(plan178000)
    onset = next(p.index for p in ph if p.family == "TURN" and p.op_index == j)
    for p in ph:
        assert (base[p.name] == faulted[p.name]) == (p.index < onset)
