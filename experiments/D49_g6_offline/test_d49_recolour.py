"""D49 backlog 2: recolouring adapter (rubiknetic.g6.recolour) on synthetic records and on the six committed D10
records (read in place, never modified), and its hook in the C5 verdict."""
from __future__ import annotations

import copy
import json
import random

import pytest

import d49_readonly as RO
import g6_verdict as V
from rubiknetic.cube_logic import SOLVED, invert, parse, random_scramble, to_string
from rubiknetic.g6 import recolour as RCL
from rubiknetic.g6.cube import cubie_record, inverse, uniform_random_state

D10 = RO.REPO / "experiments" / "E9_scored_g4" / "pilot_d10" / "run" / "results" / "D10"
TIDS = ("s28145", "s28146", "s28147", "s28148", "s28149", "s28150")


def _synthetic(moves_executed: str, t0_home: bool = True) -> dict:
    """A minimal record shape: the oracle fields the adapter reads (FACT, G4 record layout, P-185)."""
    mv = parse(moves_executed) if moves_executed else []
    tl, p = {}, SOLVED
    for j, m in enumerate(mv):
        p = p.apply_all([m])
        tl[f"t{j}"] = {"move": {"move": str(m), "observed_move": str(m), "observed_state": cubie_record(p)}}
    return {"t0_solved": t0_home, "t0_observed_state": cubie_record(SOLVED if t0_home else SOLVED.apply_all(
        parse("R"))), "turn_logs": tl, "final_observed_state": cubie_record(p)}


@pytest.fixture(scope="module")
def d10():
    assert "pilot_r2" not in str(D10)
    return {t: json.loads((D10 / f"{t}.json").read_text(encoding="utf-8")) for t in TIDS}


def test_synthetic_short_scramble_colour_solved_by_three_paths():
    rnd = random.Random(3)
    for k in range(12):
        sc = random_scramble(10, 880900 + k)
        x = SOLVED.apply_all(sc)
        sol = to_string(invert(sc))
        b = RCL.recolour_record(_synthetic(sol), x, to_string(sc), sol)
        assert b["status"] == "COLOUR_SOLVED" and b["colour_solved"], b["notes"]
        assert b["colour_solved_paths"] == {"cubie": True, "facelets": True, "geometric": True}
        assert b["physical_final_is_expected"] and b["observed_equals_solution"] and b["geometric_matches_final"]
        assert b["logical_distance_final"]["pieces_wrong"] == 0
        # the physical cube's own colours end scrambled (never home) unless X = identity
        assert b["physical_final"] == cubie_record(inverse(x)) != cubie_record(SOLVED)
        # trajectory: logical distance reaches 0 only at the last turn
        d = [t["logical_distance"]["pieces_wrong"] for t in b["trajectory"]]
        assert d[-1] == 0 and all(v > 0 for v in d[:-1])
        # truncated execution (stopped one turn early): not colour-solved, distance > 0, paths agree
        cut = " ".join(sol.split()[:-1])
        c = RCL.recolour_record(_synthetic(cut), x, to_string(sc), sol)
        assert c["status"] == "NOT_COLOUR_SOLVED" and not c["colour_solved"]
        assert set(c["colour_solved_paths"].values()) == {False} and c["logical_distance_final"]["pieces_wrong"] > 0
        assert c["observed_equals_solution"] is False
        _ = rnd


def test_synthetic_uniform_state_and_wrong_scramble():
    from rubiknetic.cube_solve.solver import solve
    x = uniform_random_state(880950)
    r = solve(x, max_length=30, timeout_s=30.0)
    sol = to_string(r.moves)
    xm = to_string(invert(r.moves))
    ok = RCL.recolour_record(_synthetic(sol), x, xm, sol)
    assert ok["status"] == "COLOUR_SOLVED"
    no_moves = RCL.recolour_record(_synthetic(sol), x, None, sol)               # paint from facelets only
    assert no_moves["status"] == "COLOUR_SOLVED"
    other = uniform_random_state(880951)
    bad = RCL.recolour_record(_synthetic(sol), other, None, sol)                 # same tour, another X
    assert bad["status"] == "NOT_COLOUR_SOLVED" and not bad["physical_final_is_expected"]


def test_start_not_home_missing_final_and_inconsistent_oracle():
    sc = random_scramble(6, 880960)
    x, sol = SOLVED.apply_all(sc), to_string(invert(sc))
    assert RCL.recolour_record(_synthetic(sol, t0_home=False), x, None, sol)["status"] == "START_NOT_HOME"
    r = _synthetic(sol)
    r["t0_solved"] = None
    assert RCL.recolour_record(r, x, None, sol)["status"] == "START_NOT_HOME"
    r = _synthetic(sol)
    r["final_observed_state"] = None
    assert RCL.recolour_record(r, x, None, sol)["status"] == "NOT_CHECKABLE"
    r = _synthetic(sol)
    del r["turn_logs"]["t0"]["move"]["observed_move"]                           # geometric path missing
    b = RCL.recolour_record(r, x, None, sol)
    assert b["status"] == "NOT_CHECKABLE" and b["colour_solved_paths"]["geometric"] is None
    r = _synthetic(sol)
    r["final_observed_state"] = cubie_record(SOLVED.apply_all(parse(sol + " U")))  # oracle final != observed moves
    b = RCL.recolour_record(r, x, None, sol)
    # G-26 option (c) (P-202): the geometric-path case is the cube-state discontinuity of G-28, not PATHS_DISAGREE
    assert b["status"] == "STATE_DISCONTINUITY" and b["geometric_matches_final"] is False
    assert b["colour_solved"] is False


def test_paths_disagree_means_cubie_and_facelet_paths_disagree(monkeypatch):
    """G-26 option (c) (P-202): PATHS_DISAGREE is reserved for a cubie / facelet code inconsistency."""
    sc = parse("R U F' L2 D")
    x, sol = SOLVED.apply_all(sc), to_string(invert(sc))
    assert RCL.recolour_record(_synthetic(sol), x, None, sol)["status"] == "COLOUR_SOLVED"
    real = RCL.facelets_uniform
    monkeypatch.setattr(RCL, "facelets_uniform", lambda c: not real(c))
    b = RCL.recolour_record(_synthetic(sol), x, None, sol)
    assert b["status"] == "PATHS_DISAGREE" and b["colour_solved"] is False


def test_logical_distance_counts():
    d = RCL.logical_distance(SOLVED.apply_all(parse("R")))
    assert d == {"corners_misplaced": 4, "corners_twisted_in_place": 0, "edges_misplaced": 4,
                 "edges_flipped_in_place": 0, "pieces_wrong": 8, "solved": False}
    assert RCL.logical_distance(SOLVED)["solved"] and RCL.facelets_uniform(SOLVED)
    assert not RCL.facelets_uniform(SOLVED.apply_all(parse("U")))


def test_d10_records_with_x_inverse_of_sequence(d10):
    """D10 tours (cube home at t0, six moves S executed) read as solves of X = S^-1: colour-solved exactly when the
    tour completed its turns correctly; the D10 outcome (2/6 passed; 3 safe stops before the last turn, s28149
    completed every op but failed a G4 criterion) is reproduced on the colour side."""
    got = {}
    for t, rec in d10.items():
        s = parse(rec["moves"])
        x = SOLVED.apply_all(invert(s))
        b = RCL.recolour_record(rec, x, to_string(invert(s)), rec["moves"])
        assert b["physical_start_home"] is True
        assert b["status"] in ("COLOUR_SOLVED", "NOT_COLOUR_SOLVED"), (t, b["notes"])
        assert b["geometric_matches_final"] is True                             # oracle final == observed moves
        got[t] = b
        n_turns = len(rec["turn_logs"])
        assert b["colour_solved"] == (n_turns == len(s) and b["observed_equals_solution"]), t
    solved = sorted(t for t, b in got.items() if b["colour_solved"])
    assert {"s28145", "s28146"} <= set(solved)
    for t in ("s28147", "s28148"):                                               # stopped before the last turn
        assert not got[t]["colour_solved"] and got[t]["logical_distance_final"]["pieces_wrong"] > 0
    # the same records against an unrelated X are never colour-solved
    for t, rec in d10.items():
        y = uniform_random_state(880970)
        assert RCL.recolour_record(rec, y, None, rec["moves"])["status"] == "NOT_COLOUR_SOLVED"


def test_verdict_hook_on_adapted_d10(d10):
    res = {t: V.evaluate_solve(V.adapt_g4_record(r), flown_as="D10") for t, r in d10.items()}
    for t, r in res.items():
        c = r["colour"]
        assert c and c["physical_start_home"] is True and c["status"] in ("COLOUR_SOLVED", "NOT_COLOUR_SOLVED")
        if r["pass"]:
            assert c["colour_solved"], t                                         # PASS implies colour-solved
    agg = V.aggregate(list(res.values()))
    rc = agg["recolouring"]
    assert rc["claim_term"] == "colour-solved (recoloured start)"
    assert rc["pass_but_not_colour_solved"] == [] and rc["colour_solved"] >= agg["k_success"]
    # record without a g6 block: the trial entry supplies X
    rec = copy.deepcopy(d10["s28145"])
    g = V.adapt_g4_record(rec)["g6"]
    assert V.colour_block(rec) is None
    assert V.colour_block(rec, trial=g)["status"] == "COLOUR_SOLVED"
    # a cube-state discontinuity at the end (oracle final != observed moves) fails the solve through the hook
    bad = V.adapt_g4_record(d10["s28145"])
    bad["final_observed_state"] = cubie_record(SOLVED.apply_all(parse(bad["moves"] + " U")))
    out = V.evaluate_solve(bad, flown_as="D10")
    assert not out["pass"] and out["colour"]["status"] == "STATE_DISCONTINUITY"
    assert any("STATE_DISCONTINUITY" in f for f in out["failures"])


def test_report_wording_is_complete():
    w = RCL.REPORT_WORDING
    assert w["claim_term"] == "colour-solved (recoloured start)"
    for k in ("method_sentence", "what_it_shows", "what_it_does_not_show"):
        assert len(w[k]) > 80
    assert "X * P = identity" in w["method_sentence"] and "not by physically scrambling" in w["method_sentence"]
    for phrase in w["forbidden_phrases"]:
        assert phrase not in w["method_sentence"].lower() and phrase not in w["what_it_shows"].lower()


def test_g31_gate_statement_is_in_the_report_wording():
    """Decision G-31 (P-202, 2026-12-19): recoloured simulator-truth solves do NOT meet the G6 gate as written; every
    report carries the statement (the gate text is amended only if the user later asks)."""
    g = RCL.REPORT_WORDING["gate_status"]
    assert g.startswith("This design does NOT meet the VALIDATION_PLAN G6 gate as written")
    for needle in ("observes", "solved states", "cannot be signed off", "P-202"):
        assert needle in g, needle
