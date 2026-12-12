"""Tests of the P-194 memory fixes (D44 memory growth; D42 branch). Fast: no simulation, no MuJoCo model, and the tour
modules are not imported (their sources are parsed and the small pieces under test are executed from the source text).

- F1 (experiments/D28_g4_planner/seq_tour.py rca_log_off): the G3 RCA diagnostic log is switched off on the tour arm
  right after it is built; the class default in rca_run.RCAArm stays on (file unchanged against its G3 freeze hash);
  RCAArm._sample is read-only (no RNG, no writes to MuJoCo data, controls or controller state).
"""
from __future__ import annotations

import ast
import hashlib
import types
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
SEQ = REPO / "experiments" / "D28_g4_planner" / "seq_tour.py"
RCA = REPO / "experiments" / "G3_env" / "diagnostics" / "rca_core_physics" / "rca_run.py"
FRESH = REPO / "experiments" / "G3_env" / "diagnostics" / "squaring" / "fresh_check_b1c" / "fresh_run.py"
SHA_G3 = REPO / "experiments" / "G3_env" / "diagnostics" / "squaring" / "fresh_check_b1c" / "sha256_frozen.txt"


def _src_tree(p: Path):
    s = p.read_text(encoding="utf-8")
    return s, ast.parse(s)


def _func(tree, name, cls=None):
    body = tree.body
    if cls is not None:
        body = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == cls).body
    return next(n for n in body if isinstance(n, ast.FunctionDef) and n.name == name)


def _exec_defs(src: str, nodes, ns: dict | None = None) -> dict:
    ns = {"np": np} if ns is None else ns
    for n in nodes:
        exec(compile(ast.Module(body=[n], type_ignores=[]), "<extracted>", "exec"), ns)   # noqa: S102
    return ns


# ---- F1 ---------------------------------------------------------------------------------------------------------------
def test_f1_rca_log_off_clears_the_switch_on_the_instance():
    s, t = _src_tree(SEQ)
    ns = _exec_defs(s, [_func(t, "rca_log_off")], {})
    arm = types.SimpleNamespace(_rca_on=True)
    ns["rca_log_off"](arm)
    assert arm._rca_on is False
    fn = _func(t, "rca_log_off")
    stmts = [n for n in fn.body if not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant))]
    assert len(stmts) == 1 and ast.unparse(stmts[0]) == "arm._rca_on = False"      # nothing else is touched


def test_f1_tour_arm_has_the_log_off_right_after_construction():
    s, t = _src_tree(SEQ)
    run = _func(t, "run")
    body = run.body
    i = next(k for k, n in enumerate(body) if isinstance(n, ast.Assign) and ast.unparse(n.targets[0]) == "arm"
             and "FreshArm(" in ast.unparse(n.value))
    assert ast.unparse(body[i + 1]) == "rca_log_off(arm)"
    # the arm is built once in run(), and nowhere else in seq_tour
    assert s.count("FR.FreshArm(") == 1
    # nothing in the tour reads the RCA log (code only; docstrings and comments may name it)
    attrs = {(ast.unparse(n.value), n.attr) for n in ast.walk(t) if isinstance(n, ast.Attribute)}
    assert ("arm", "log") not in attrs
    assert not any(a in ("arrays", "_k_rca", "_sample") for _, a in attrs)
    assert [v for v, a in attrs if a == "_rca_on"] == ["arm"]                      # set in rca_log_off only


def test_f1_default_stays_on_in_rca_run_and_the_g3_frozen_files_are_unchanged():
    s, t = _src_tree(RCA)
    init = _func(t, "__init__", cls="RCAArm")
    last = [ast.unparse(n) for n in init.body[-2:]]
    assert last == ["self._rca_on = True", "self._sample()"]
    step = _func(t, "ctrl_step", cls="RCAArm")
    assert any(isinstance(n, ast.If) and ast.unparse(n.test) == "self._rca_on" for n in ast.walk(step))
    # rca_run.py and fresh_run.py are hashed in the G3 fresh-check freeze (P-162); F1 must not edit them
    want = {}
    for line in SHA_G3.read_text(encoding="utf-8").splitlines():
        h, f = line.split(maxsplit=1)
        want[f.lstrip("*")] = h
    for p in (RCA, FRESH):
        rel = p.relative_to(REPO).as_posix()
        lf = p.read_bytes().replace(b"\r\n", b"\n")
        got = {hashlib.sha256(lf).hexdigest(), hashlib.sha256(lf.replace(b"\n", b"\r\n")).hexdigest()}
        assert want[rel] in got, rel             # the P-162 hashes were taken on a CRLF checkout for two files


def test_f1_rca_sample_is_read_only():
    s, t = _src_tree(RCA)
    fn = _func(t, "_sample", cls="RCAArm")
    for n in ast.walk(fn):
        # no assignment to anything but local names and local containers (L is self.log: appended to only)
        if isinstance(n, (ast.Assign, ast.AugAssign, ast.AnnAssign)):
            tgts = n.targets if isinstance(n, ast.Assign) else [n.target]
            for tg in tgts:
                for e in ast.walk(tg):
                    if isinstance(e, ast.Attribute):
                        raise AssertionError(f"attribute write in _sample: {ast.unparse(n)}")
                root = tg
                while isinstance(root, (ast.Subscript, ast.Attribute)):
                    root = root.value
                if isinstance(root, ast.Name) and isinstance(tg, ast.Subscript):
                    assert root.id in {"tH", "tC"}, ast.unparse(n)                    # local dicts built in _sample
        if isinstance(n, ast.Call):
            c = ast.unparse(n.func)
            assert "rng" not in c.lower() and "random" not in c.lower(), c
            assert not c.startswith("mujoco.mj_") or c == "mujoco.mj_contactForce", c     # read-only MuJoCo call
            if c == "np.add.at":
                assert ast.unparse(n.args[0]) == "fr_dof"                               # local array
            if isinstance(n.func, ast.Attribute) and n.func.attr in ("append", "update", "extend", "clear", "pop"):
                assert ast.unparse(n.func.value).startswith('L['), c                    # only the log is appended to
    # the init sample is unchanged: RCAArm still samples once at construction (one log row; not used by tours)
    assert "self._sample()" in ast.unparse(_func(t, "__init__", cls="RCAArm"))
