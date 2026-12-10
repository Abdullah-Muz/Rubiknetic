"""G4 item 1 (VALIDATION_PLAN): unique cube / orientation / arm frames; no ambiguous move notation (P-178 step 1).

One source of truth is `rubiknetic.cube_logic.notation` (cube frame: +x -> R, +y -> B, +z -> U; X = clockwise seen from
outside X). These tests pin every other place that names faces, cube orientations or arm frames to it:

- face normals: D22's planner (graph.py) and the face lists in other experiment scripts equal the notation module's;
  the frame is right-handed; the simulator imports its normals from the notation module;
- move notation: all 18 moves round-trip; malformed tokens are rejected; the one alias (X2' = X2) is pinned;
- cube orientations: the 24 proper rotations have 24 distinct labels, each label names exactly one rotation, and
  every orientation puts exactly one face in each world direction;
- the D26 tour's hand-written turn tables (TURN_OK, TURN_SIDE) equal what D22's checked FIXED-coax tour implies, and
  each planned turn direction holds the named face under the planned orientation;
- scene (needs the git-ignored robot model): the simulator's cube orientation, cube centre and both arm bases equal
  the frames the planner assumes.
Fast except the scene test (~5 s model build).
"""
from __future__ import annotations

import ast
import json
import os
import sys
from pathlib import Path

import numpy as np
import pytest

from rubiknetic.cube_logic import notation as N

REPO = Path(__file__).resolve().parents[1]
EXP = REPO / "experiments"
D22 = EXP / "D22_face_reach"
sys.path.insert(0, str(D22))
import graph as G  # noqa: E402  (D22 planner; numpy-only at import)

GRAPH_JSON = D22 / "results" / "graph.json"
TOUR_PY = EXP / "D26_handoff_pilot" / "tour.py"
ROBOT_XML = REPO / "third_party_cad" / "robot" / "generated" / "xarm7_g2_1305+.xml"
NEEDS_SCENE = pytest.mark.skipif(not ROBOT_XML.exists() and os.environ.get("G2_REQUIRE_SCENE") != "1",
                                 reason="git-ignored robot model absent (clean clone, e.g. CI)")


def _literal(path: Path, name: str):
    """Module-level literal assigned to `name` (plain or annotated assignment), read without importing the module."""
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return ast.literal_eval(node.value)
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id == name:
            return ast.literal_eval(node.value)
    raise KeyError(f"{name} not found in {path}")


def _rot_from_label(label: str) -> np.ndarray:
    """Inverse of graph.oname: 'U+x/B+z' -> the cube->world rotation with U at +x and B at +z."""
    u, b = label.split("/")
    assert u[0] == "U" and b[0] == "B", label
    cu, cb = np.array(G.AXES[u[1:]], float), np.array(G.AXES[b[1:]], float)
    nu, nb = np.array(N.FACE_NORMAL["U"], float), np.array(N.FACE_NORMAL["B"], float)
    src = np.column_stack([nu, nb, np.cross(nu, nb)])
    dst = np.column_stack([cu, cb, np.cross(cu, cb)])
    return dst @ src.T


def _fixed_coax_tour() -> list[dict]:
    g = json.loads(GRAPH_JSON.read_text(encoding="utf-8"))
    (run,) = [r for r in g["runs"] if r["scenario"] == "FIXED" and r["families"] == "coax"]
    return run["tour"]


# ---- face normals: one source -------------------------------------------------------------------------------------
def test_planner_face_normals_equal_notation():
    assert {f: tuple(v) for f, v in G.FACE_NORMAL.items()} == N.FACE_NORMAL
    assert set(G.FACES) == set(N.FACES) and len(G.FACES) == 6


@pytest.mark.parametrize("rel", ["D14_noslip_rest_rehearsal/d14s2_run.py", "D27_colour_reader/common.py"])
def test_other_face_lists_equal_notation(rel):
    assert tuple(_literal(EXP / rel, "FACES")) == N.FACES


def test_frame_right_handed_and_opposites():
    n = {f: np.array(v) for f, v in N.FACE_NORMAL.items()}
    assert np.array_equal(np.cross(n["R"], n["B"]), n["U"])            # +x, +y -> +z
    for f, o in N.OPPOSITE.items():
        assert np.array_equal(n[f], -n[o]) and N.OPPOSITE[o] == f
    assert sorted(map(tuple, n.values())) == sorted(map(tuple, np.vstack([np.eye(3), -np.eye(3)]).astype(int)))


@pytest.mark.parametrize("rel", ["D18_two_arm_m7/two_arm.py", "D26_handoff_pilot/tour.py",
                                 "D26_handoff_pilot/handoff.py"])
def test_sim_code_defines_no_own_face_normals(rel):
    """Simulator and tour code take face normals from the notation module only (no local FACE_NORMAL)."""
    tree = ast.parse((EXP / rel).read_text(encoding="utf-8"))
    assigned = {t.id for node in ast.walk(tree) if isinstance(node, (ast.Assign, ast.AnnAssign))
                for t in (node.targets if isinstance(node, ast.Assign) else [node.target]) if isinstance(t, ast.Name)}
    assert "FACE_NORMAL" not in assigned


# ---- move notation ------------------------------------------------------------------------------------------------
def test_all_moves_round_trip_and_are_distinct():
    strs = [str(m) for m in N.ALL_MOVES]
    assert len(strs) == len(set(strs)) == 18
    assert N.parse(" ".join(strs)) == list(N.ALL_MOVES)


@pytest.mark.parametrize("bad", ["u", "U3", "R'2", "UR", "X", "2", "U''", "U2''", "R-", "F '"])
def test_malformed_tokens_rejected(bad):
    with pytest.raises(ValueError):
        N.parse(bad)


def test_documented_alias_only():
    """X2' is accepted as X2 (a half turn has no direction); no other alias exists."""
    for f in N.FACES:
        assert N.parse(f + "2'") == N.parse(f + "2")


def test_turn_direction_convention():
    """X is clockwise seen from outside X = -90 deg about X's outward normal (right-hand rule); X' is +90 deg."""
    assert N.Move("U", 1).inverse() == N.Move("U", 3)
    assert N.parse("U'") == [N.Move("U", 3)] and N.parse("U") == [N.Move("U", 1)]
    assert "clockwise" in N.__doc__ and "-90 degrees" in N.__doc__


# ---- cube orientations ----------------------------------------------------------------------------------------------
def test_24_orientations_with_unique_labels():
    rots = G.cube_rots()
    assert len(rots) == 24
    for R in rots:
        assert np.allclose(R @ R.T, np.eye(3)) and np.isclose(np.linalg.det(R), 1.0)
    assert len({R.round().astype(int).tobytes() for R in rots}) == 24
    labels = [G.oname(R) for R in rots]
    assert len(set(labels)) == 24
    for R, lab in zip(rots, labels):
        assert np.allclose(_rot_from_label(lab), R)                     # the label names exactly this rotation


def test_each_orientation_one_face_per_direction():
    for R in G.cube_rots():
        faces = [G.face_at(R, d) for d in G.AXES]
        assert sorted(faces) == sorted(N.FACES)


def test_g2_orientation_matches_recorded_face_directions():
    g = json.loads(GRAPH_JSON.read_text(encoding="utf-8"))
    dirs = {f: G.dname(G.RC_G2 @ np.array(N.FACE_NORMAL[f], float)) for f in N.FACES}
    assert dirs == g["g2_face_directions"]
    assert G.oname(G.RC_G2) == "U+x/B+z"


# ---- D26 tour tables vs D22's checked plan ------------------------------------------------------------------------
def test_tour_turn_tables_match_d22_plan():
    turn_ok, turn_side = _literal(TOUR_PY, "TURN_OK"), _literal(TOUR_PY, "TURN_SIDE")
    k, ok, side = 0, {}, {}
    for s in _fixed_coax_tour():
        if s["step"] == "handoff":
            k += 1
        else:
            assert s["step"] in ("start", "reorient"), s["step"]
        if s["turnable"]:
            ok[k], side[k] = s["turnable"], s["turn"]["face_dir"]
    assert k == 10
    assert ok == turn_ok and side == turn_side
    assert sorted(ok.values()) == sorted(N.FACES)                       # one turn per face


def test_planned_turn_direction_holds_named_face():
    for s in _fixed_coax_tour():
        if s["turnable"]:
            label = s["state"].split("; cube ")[1].split(" ")[0]
            assert G.face_at(_rot_from_label(label), s["turn"]["face_dir"]) == s["turnable"], s["state"]


# ---- scene: simulator frames equal the planner's ------------------------------------------------------------------
@NEEDS_SCENE
def test_scene_frames_match_planner(monkeypatch):
    import mujoco
    sys.path.insert(0, str(EXP / "D18_two_arm_m7"))
    import two_arm as TA
    # the nominal scene: E8 trials.py sets the module global TA.CUBE_OFF (a start offset) and an earlier test in the
    # same process can leave it set (found 2026-12-10: 0.39/0.26/-0.14 mm in a full-suite run)
    monkeypatch.setattr(TA, "CUBE_OFF", np.zeros(3))
    meta = json.loads(GRAPH_JSON.read_text(encoding="utf-8"))["meta"]
    L, H = meta["L"], meta["H"]
    m = TA.build(L, H, TA.PAD_MU)[0]
    d = mujoco.MjData(m)
    mujoco.mj_forward(m, d)
    pose = {b: (d.xpos[m.body(b).id].copy(), d.xmat[m.body(b).id].reshape(3, 3).copy())
            for b in ("core", "link_base", "B_link_base", "xarm_gripper_base_link", "B_xarm_gripper_base_link")}
    pc, Rc = pose["core"]
    assert np.allclose(Rc, G.RC_G2, atol=1e-9)                          # cube U at world +x (to B), B up
    assert np.allclose(pc, meta["cube_centre"], atol=1e-9) and np.allclose(pc, [L / 2, 0, H], atol=1e-9)
    pa, Ra = pose["link_base"]
    pb, Rb = pose["B_link_base"]
    assert np.allclose(pa[:2], [0, 0]) and np.allclose(Ra, np.eye(3))  # arm A at the world origin, unrotated
    assert np.allclose(pb[:2], [L, 0]) and np.isclose(pb[2], pa[2])     # arm B at x = L, same height
    assert np.allclose(Rb, np.diag([-1.0, -1.0, 1.0]))                  # arm B yawed 180 deg (faces A)
    ga, gb = pose["xarm_gripper_base_link"][0], pose["B_xarm_gripper_base_link"][0]
    assert ga[0] < pc[0] < gb[0]                                        # A on -x ("to A"), B on +x ("to B")
    assert G.DIRNAME["+x"].endswith("(to B)") and G.DIRNAME["-x"].endswith("(to A)")
