"""Dry tests for make_tour_gif.py (no MuJoCo, no simulation, no rendering).

Run: python -B -m pytest -q experiments/D50_tour_gif/test_make_tour_gif.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_tour_gif as G  # noqa: E402


def test_tour_is_the_pr2_c1_tour_s28158():
    assert (G.SEED, G.HOLD) == (28158, "c1")
    assert G.SEED % 2 == 0                                  # P-196 parity: even seed = c1 hold
    assert G.PLAN == G.REPO / "experiments/D28_g4_planner/results/compiled/pilot_r2/seq_528158.json"


def test_plan_present_matches_record_sha_and_moves():
    G.plan_check()                                          # file present, SHA-256 = PR2 record plan_sha256
    plan = json.loads(G.PLAN.read_text(encoding="utf-8"))
    assert plan["meta"]["moves"] == G.EXPECTED_MOVES
    ops = [o["op"] for o in plan["ops"]]
    assert len(ops) == 30
    assert ops.count("b_receive") + ops.count("a_receive") == 18 and ops.count("carry") == 6


def test_unrun_and_round3_seeds_refused():
    for s in (28161, 28162, 28163, 28172, 28199):
        assert s in G.BLOCKED_SEEDS
    for s in (28152, 28154, 28156, 28158, 28160):
        assert s not in G.BLOCKED_SEEDS


def test_labels_unchanged():
    assert G.label("TURN_t1", "R'") == "Arm B turns a layer by finger contact (R')"
    assert G.label("H3_x", None).startswith("Handoff:")
    assert G.label("C2_x", None).startswith("Carry:")
