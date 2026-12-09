"""Static tests of experiments/D28_g4_planner/compile_batch.py's allowed edge set (P-184 (1)): the defaults reproduce
P-179 3b's set (run edges + greedy ranks 1-8 of coverage_coax_L6.json) and --exclude-ranks 5,6 drops exactly ranks 5 and
6 (edge 5, P-183 D1; carry edge 6, P-184). No simulation; skipped if the planner or its data files are unavailable."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
D28 = REPO / "experiments" / "D28_g4_planner"
COV = D28 / "results" / "coverage_coax_L6.json"
GRAPH = REPO / "experiments" / "D22_face_reach" / "results" / "graph.json"

if not (COV.exists() and GRAPH.exists()):
    pytest.skip("planner data files missing", allow_module_level=True)
sys.path.insert(0, str(D28))
try:
    import compile_batch as CB  # noqa: E402
except Exception as ex:  # noqa: BLE001  (mujoco / D22 modules unavailable)
    pytest.skip(f"compile_batch not importable: {ex!r}", allow_module_level=True)

EDGE5 = ("turn", "COAX-p97:n-y:y+z", "COAX-c1:n+y:y+x", 3)
EDGE6 = ("reorient", "A", "COAX-p97:n+y:y+z", "COAX-p97:n-x:y+y")


def _greedy():
    cov = json.loads(COV.read_text(encoding="utf-8"))
    return [tuple(int(x) if x.isdigit() else x for x in e) for e, _ in cov["greedy_order"]]


def test_ranks_5_and_6_are_edges_5_and_6():
    g = _greedy()
    assert g[4] == EDGE5 and g[5] == EDGE6


def test_default_args_unchanged():
    a = CB.build_parser().parse_args([])
    assert (a.k, a.exclude_ranks, a.seeds, a.allowed_tag, a.note, a.out) == (8, None, None, "k8", None, None)
    assert (a.n, a.seed0, a.length) == (100, 178000, 6)


def test_default_allowed_is_run_plus_greedy_8():
    run = CB.PL.run_edges()
    assert CB.allowed_set(8) == run | set(_greedy()[:8])
    assert CB.allowed_set(8, CB._ints(None)) == CB.allowed_set(8)


def test_exclude_5_6_drops_exactly_those():
    run = CB.PL.run_edges()
    full, x56 = CB.allowed_set(8), CB.allowed_set(8, CB._ints("5,6"))
    assert EDGE5 not in run and EDGE6 not in run
    assert full - x56 == {EDGE5, EDGE6}
    assert x56 == run | {e for r, e in enumerate(_greedy()[:8], 1) if r not in (5, 6)}
