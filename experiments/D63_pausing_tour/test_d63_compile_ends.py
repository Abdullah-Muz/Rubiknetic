"""D63: another start and a demanded end for G4's compiler. G4's own ``compile``, ``_dfs``, ``_dead`` and the P1 check run here, cut out of compile.py; the geometry is made up. No MuJoCo."""
from __future__ import annotations

import sys

sys.modules["mujoco"] = None

import ast  # noqa: E402
import types  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compile_ends as CE  # noqa: E402

SOURCE = HERE.parent / "D28_g4_planner/compile.py"
HOME = np.array([0.1, 0.2, -0.1, 0.4, 0.0, 0.3, 0.2])


def cut_out():
    """A module with G4's search and a made-up arm: every receive and carry has three ways, which end at the grasp's own posture, half a radian beside it, and a whole turn round."""
    tree, keep = ast.parse(SOURCE.read_text(encoding="utf-8")), []
    for n in tree.body:
        if isinstance(n, ast.FunctionDef) and n.name in ("unwind_to", "continuity_violations", "continuity_fail"):
            keep.append(n)
        if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) in ("WRAP_JOINTS", "CONTINUITY_TOL", "MAX_EXPANSIONS"):
            keep.append(n)
        if isinstance(n, ast.ClassDef) and n.name == "Compiler":
            n.body = [f for f in n.body if isinstance(f, ast.FunctionDef) and f.name in ("compile", "_dfs", "_dead")]
            assert len(n.body) == 3
            keep.append(n)
    mod = types.ModuleType("compile_cut")
    mod.np = np
    exec(compile(ast.Module(keep, []), str(SOURCE), "exec"), mod.__dict__)
    posture = lambda gid: HOME + {"home": 0.0, "p": 1.0, "r": 2.0}[gid]  # noqa: E731

    class Toy(mod.Compiler):
        def __init__(self, order=(0.5, 0.0, 2 * np.pi)):
            self.sol, self.stand_gate_mm, self.order = {"A": {"q": HOME.copy()}}, None, order

        def ways(self, q0, gid, key):
            alts = []
            for o in self.order:
                q = posture(gid) + [o, 0, 0, 0, 0, 0, 0]
                alts.append({"waypoints": [np.asarray(q0).tolist(), q.tolist()], "q_app": q.tolist(), key: q.tolist(), "p_grasp": [0, 0, 0], "R_grasp": np.eye(3).tolist()})
            return {"qA_start": np.asarray(q0).tolist(), "chosen": alts[0], "alts": alts, "fail": None}

        def transit(self, q, a_gid, b_gid):
            return self.ways(q, a_gid, "q_grasp")

        def carry(self, q, g1, g2, Qc):
            return self.ways(q, g2, "q_end")

        def turn_x(self, q, gid, n):
            return {"chosen": {"q_grasp": [0]}, "fail": None}

        def b_receive(self, q, gid):
            return {"ok": True, "pad_axis": "y"}
    mod.Compiler = Toy
    return mod


def steps(*what):
    out = []
    for w in what:
        out.append({"b": {"kind": "handoff", "edge": ["handoff", "A", "x", "B", "g"]}, "t": {"kind": "turn", "move": "R", "face_dir": "+x", "edge": ["turn", "x", "g", 1]}}.get(w)
                   or ({"kind": "handoff", "edge": ["handoff", "B", "g", "A", w[2:]]} if w[0] == "a" else {"kind": "reorient", "edge": ["reorient", "A", "x", w[2:]], "R_before": np.eye(3).tolist(), "R_after": np.eye(3).tolist()}))
    return out


def last(res):
    c = res["ops"][-1]["plan"]["chosen"]
    return np.array(c.get("q_grasp", c.get("q_end")))


def test_without_ends_it_is_g4s_compiler():
    m = cut_out()
    s = steps("t", "b", "a:p", "c:r", "t", "b", "a:home")
    ref = m.Compiler().compile(s)
    got = CE.with_ends(m)().compile_between(s)
    assert CE.with_ends(m)().compile(s) == ref and {k: v for k, v in got.items() if k != "ends"} == ref and set(got) - set(ref) == {"ends"}


def test_the_demanded_end_chooses_another_way():
    m = cut_out()
    s = steps("t", "b", "a:p", "t", "b", "a:home")
    free, held = CE.with_ends(m)().compile_between(s), CE.with_ends(m)().compile_between(s, q_end=HOME)
    assert abs(last(free) - HOME).max() == 0.5 and np.array_equal(last(held), HOME) and held["fail"] is None                    # G4 takes the first way, half a radian beside the start posture
    other = CE.with_ends(m)
    r = other((0.5, 2 * np.pi)).compile_between(s, q_end=HOME)                                                                    # no way ends there; a whole turn round does not count
    assert r["fail"]["kind"] == "end" and "rad away" in r["fail"]["why"]


def test_another_start_and_g4s_own_check_of_the_joints():
    m, q = cut_out(), HOME + 1.0
    s = steps("t", "b", "a:home")
    r = CE.with_ends(m)().compile_between(s, q_start=q, q_end=HOME)
    assert r["fail"] is None and r["ops"][0]["nomA"] == {"kind": "fk", "q": q.tolist()} and m.continuity_violations(r["ops"], q) == [] and m.continuity_violations(r["ops"], HOME) != []
    c = CE.with_ends(m)()
    c.compile_between(s, q_start=q)
    assert np.array_equal(c.sol["A"]["q"], HOME) and c.compile(s)["ops"][0]["nomA"]["q"] == HOME.tolist()                         # nothing stays behind
