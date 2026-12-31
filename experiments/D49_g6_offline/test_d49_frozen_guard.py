"""D49: nothing added by D49 lies under any gate's FROZEN_PATHS, and loading the frozen modules writes no bytecode."""
from __future__ import annotations

import ast
import time
from pathlib import Path

import d49_readonly as RO

D49_PATHS = ("experiments/D49_g6_offline", "src/rubiknetic/g6")


def _frozen_lists() -> list[str]:
    """Every string in a FROZEN_PATHS / *_FROZEN_PATHS list literal of experiments/*/run.py and
    experiments/*/*/run.py (static parse)."""
    out = []
    for p in sorted(RO.REPO.glob("experiments/*/run.py")) + sorted(RO.REPO.glob("experiments/*/*/run.py")):
        tree = ast.parse(p.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id.endswith("FROZEN_PATHS")
                                                    for t in node.targets):
                for c in ast.walk(node.value):
                    if isinstance(c, ast.Constant) and isinstance(c.value, str):
                        out.append(c.value.rstrip("/"))
    return out


def test_no_d49_file_under_a_frozen_path():
    frozen = _frozen_lists()
    assert "src/rubiknetic/cube_logic" in frozen and "experiments/E9_scored_g4/criteria.py" in frozen
    for d in D49_PATHS:
        for f in (RO.REPO / d).rglob("*"):
            rel = f.relative_to(RO.REPO).as_posix()
            for fp in frozen:
                assert not (rel == fp or rel.startswith(fp + "/")), f"{rel} is under frozen path {fp}"
            for fp in frozen:                                   # and no frozen path lies inside a D49 folder
                assert not fp.startswith(d + "/")


G4_TREATED_AS_FROZEN = ("experiments/D28_g4_planner/compile.py", "experiments/D28_g4_planner/compile_batch.py",
                        "experiments/D28_g4_planner/seq_tour.py", "experiments/E9_scored_g4")


def test_g4_files_used_by_d49_are_frozen_or_treated_so():
    """The compile driver's inputs are on the G4 list (or treated as frozen: everything under E9_scored_g4)."""
    frozen = _frozen_lists()
    for fp in G4_TREATED_AS_FROZEN[:3]:
        assert fp in frozen, fp
    for d in D49_PATHS:
        assert not d.startswith(G4_TREATED_AS_FROZEN[3])


def test_loading_frozen_modules_writes_no_bytecode():
    t0 = time.time() - 1.0
    for name, path in (("x_planner", RO.PLANNER_PATH), ("x_criteria", RO.CRITERIA_PATH),
                       ("x_run", RO.RUNNER_PATH)):
        RO._CACHE.pop(name, None)
        RO.load_frozen(path, name)
        for d in (path.parent / "__pycache__", RO.REPO / "experiments" / "D22_face_reach" / "__pycache__"):
            if d.is_dir():
                assert not [p for p in d.iterdir() if p.stat().st_mtime > t0], f"bytecode written in {d}"
