"""Read-only loaders for frozen modules used by D49 (UNSCORED; DRAFT PROPOSAL).

The D28 planner (``experiments/D28_g4_planner/planner.py``), the G4 criteria (``experiments/E9_scored_g4/criteria.py``),
the G4 runner (``experiments/E9_scored_g4/run.py``) and the G4 run-integrity step (``experiments/E9_scored_g4/
integrity.py``) are under G4 FROZEN_PATHS. They are loaded from source under
private module names, with bytecode writing switched off during the load, so that nothing (not even a ``__pycache__``
entry) is written next to a frozen file. Nothing is patched or monkey-patched in them.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
PLANNER_PATH = REPO / "experiments" / "D28_g4_planner" / "planner.py"
CRITERIA_PATH = REPO / "experiments" / "E9_scored_g4" / "criteria.py"
RUNNER_PATH = REPO / "experiments" / "E9_scored_g4" / "run.py"
INTEGRITY_PATH = REPO / "experiments" / "E9_scored_g4" / "integrity.py"
AIM_CHECK_PATH = REPO / "experiments" / "E9_scored_g4" / "aim_check.py"
COVERAGE_PATH = REPO / "experiments" / "D28_g4_planner" / "results" / "coverage_coax_L6.json"
_CACHE: dict[str, object] = {}


def load_frozen(path: Path, name: str):
    if name in _CACHE:
        return _CACHE[name]
    prev = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location(name, str(path))
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = prev
    _CACHE[name] = mod
    return mod


def planner():
    """D28 planner.py (pure Python over D22's static grasp graph; imports D22 graph.py, also frozen)."""
    return load_frozen(PLANNER_PATH, "d49_ro_d28_planner")


def criteria():
    """G4 criteria.py (imports only cube_logic at module level)."""
    return load_frozen(CRITERIA_PATH, "d49_ro_g4_criteria")


def g4_runner():
    """G4 run.py (standard library only at module level; nothing is executed)."""
    return load_frozen(RUNNER_PATH, "d49_ro_g4_run")


def g4_integrity():
    """G4 integrity.py (standard library only; imports neither the executor nor the runner; reads run.py's
    FROZEN_PATHS by parsing its source)."""
    return load_frozen(INTEGRITY_PATH, "d49_ro_g4_integrity")


def aim_check():
    """G4 aim_check.py: the judge's own reckoning of the aiming angles (P-277; standard library and the registered numbers only)."""
    return load_frozen(AIM_CHECK_PATH, "d49_ro_g4_aim_check")
