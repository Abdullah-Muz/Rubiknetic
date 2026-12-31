"""Recolouring adapter: executor record + registered scramble X -> "colour-solved for X" (D49 backlog 2; D48 D-3 a).

UNSCORED; DRAFT PROPOSAL; pure Python; reads ``rubiknetic.cube_logic`` (G2-frozen) and ``cube_solve.facelets``
read-only.

Situation (FACT, D48 D-3 a / ``cube.Recolouring``): a G6 solve starts from the G4 home assembly (``t0_solved``), and
the registered scramble X is realised only *logically*: the cube's stickers are taken to be painted so that the home
cube reads as X. The executor and the oracle know nothing of X; the oracle records the *physical* cubie state
(``t0_observed_state``, per turn ``move.observed_state``, ``final_observed_state``; FACT, G4 records, P-185). This
module maps those physical states to the logical (colour) state

    L = X * P      (``CubieCube.multiply``: apply X, then the physical permutation P)

and decides "colour-solved for X" iff L = SOLVED, i.e. P = inverse(X), by three separately written paths that must
agree:

  1. cubie model:  X.multiply(P) == SOLVED;
  2. facelets:     ``cube_solve.facelets.cubie_to_facelets(L)`` shows one colour per face (third code path);
  3. geometry:     the physical ``GeometricCube`` rebuilt from the observed moves of the turn logs (it must equal P
                   through ``convert.geometric_to_cubie``), carrying the sticker paint of X
                   (``cube.paint_from_geometric`` / ``paint_from_facelets``), shows one colour per face.

It also reports, per recorded turn and at the end, how far the logical state is from solved (misplaced / twisted
corners, misplaced / flipped edges), which is the honest "progress" measure for a failed solve under recolouring.

What it does NOT do: judge any physical criterion (turn quality, handoffs, integrity: the G4 criteria do that,
``g6_verdict``); prove that the cube was painted (it was not: recolouring is a relabelling, see ``REPORT_WORDING``).
"""
from __future__ import annotations

from ..cube_logic.convert import geometric_to_cubie
from ..cube_logic.cubie import SOLVED, CubieCube
from ..cube_logic.geometric import GeometricCube
from ..cube_logic.notation import parse, to_string
from .cube import (Recolouring, colour_solved_geometric, cubie_from_record, cubie_record, inverse)

SCHEMA = "d49-g6-recolour-v1"

# Exact text every G6 report (paper, gate report, README, figure caption) must carry when a result rests on a
# recoloured start (PROPOSAL; D48 D-3 a; outline Q-13). Keys: where it goes.
REPORT_WORDING = {
    "claim_term": "colour-solved (recoloured start)",
    "method_sentence": (
        "Each solve starts from the solved home assembly; the registered scramble X is applied logically by "
        "relabelling the stickers (recolouring), not by physically scrambling the cube. A solve counts as "
        "colour-solved when the oracle's final physical cubie state P satisfies X * P = identity (equivalently "
        "P = X^-1), checked by the cubie model, a facelet model and a geometric sticker model."),
    "what_it_shows": (
        "The robots executed, through contact only, every face turn, handoff and regrasp of the registered "
        "solution of X, and the cube ended in the permutation P = X^-1, which would show one colour per face had "
        "its stickers been painted as X."),
    "what_it_does_not_show": (
        "It is not a solve of a physically scrambled assembly: the physical pieces start at home and end at X^-1, "
        "not at home; the physical cube's own colours end scrambled. No perception of a scrambled cube is involved "
        "unless G5's camera checks are reported separately. Physical differences between a home start and a "
        "scrambled start (piece-specific friction, magnets, wear) are not modelled because the simulated pieces are "
        "identical apart from colour (ASSUMPTION; disclose it)."),
    "forbidden_phrases": ("solved a scrambled cube", "physically scrambled", "unscrambled the cube",
                          "returned the cube to its solved state"),
    "per_result_fields": ("scramble X (cubie record and, if any, its move sequence)", "draw rule and draw",
                          "solution executed", "final physical state P", "logical state X * P",
                          "colour_solved by each of the three paths", "physical_start_home"),
    # decision G-31 (DECIDED, P-202, 2026-12-19): stated in every G6 document and report; VALIDATION_PLAN unchanged
    "gate_status": (
        "This design does NOT meet the VALIDATION_PLAN G6 gate as written (decision G-31, P-202). Item 2 (\"system "
        "observes\") is not met: no scrambled cube is observed. X is used beforehand to compute the plan; the executor "
        "never receives X. It gets the compiled plan and simulator-truth state. The Pass line (\"independently verified solved states\") is not met literally: the "
        "physical cube ends at X^-1 and is verified by the simulator's own oracle and a second scorer by the same "
        "team. A result is evidence towards items 1, 3, 4 and 5, reported as \"colour-solved (recoloured start)\"; "
        "G6 cannot be signed off on this design alone. The gate text is amended only if the user later asks."),
}


def _parse_state(x) -> tuple[CubieCube | None, str | None]:
    if x is None:
        return None, "None (oracle reading invalid: state unknown)"
    try:
        return cubie_from_record(x), None
    except (ValueError, TypeError, KeyError, IndexError) as e:
        return None, f"not a valid cubie state: {e}"


def logical_distance(c: CubieCube) -> dict:
    """How far a (logical) state is from solved: pieces out of place and pieces in place but mis-oriented."""
    cm = sum(c.cp[i] != i for i in range(8))
    ct = sum(c.cp[i] == i and c.co[i] != 0 for i in range(8))
    em = sum(c.ep[i] != i for i in range(12))
    ef = sum(c.ep[i] == i and c.eo[i] != 0 for i in range(12))
    return {"corners_misplaced": cm, "corners_twisted_in_place": ct, "edges_misplaced": em,
            "edges_flipped_in_place": ef, "pieces_wrong": cm + ct + em + ef, "solved": c == SOLVED}


def facelets_uniform(c: CubieCube) -> bool:
    """Path 2: every face of ``cubie_to_facelets(c)`` shows one colour, equal to its centre."""
    from ..cube_solve.facelets import cubie_to_facelets
    fl = cubie_to_facelets(c)
    if len(fl) != 54:
        raise ValueError("unexpected facelet string length")
    return all(len(set(fl[9 * f:9 * f + 9])) == 1 and fl[9 * f + 4] == fl[9 * f] for f in range(6))


def _observed_moves(rec: dict) -> tuple[list[str] | None, list[tuple[str, dict]]]:
    """(observed moves of every turn log in execution order, or None if any is missing; [(tag, move log)])."""
    tls = rec.get("turn_logs") or {}
    items = list(tls.items()) if isinstance(tls, dict) else [(str(i), t) for i, t in enumerate(tls)]
    out, logs = [], []
    for tag, tl in items:
        pm = tl.get("move") if isinstance(tl, dict) and isinstance(tl.get("move"), dict) else {}
        logs.append((str(tag), pm))
        m = pm.get("observed_move")
        if out is not None:
            if not isinstance(m, str) or not m.strip():
                out = None
            else:
                try:
                    out.append(to_string(parse(m)))
                except (ValueError, IndexError):
                    out = None
    return out, logs


def recolour_record(rec: dict, x: CubieCube, scramble_moves: str | None = None,
                    solution: str | None = None) -> dict:
    """Map a record's oracle states to the logical state of scramble X and decide colour-solved.

    Status: ``COLOUR_SOLVED`` (all three paths agree it is) / ``NOT_COLOUR_SOLVED`` (all agree it is not) /
    ``START_NOT_HOME`` (t0 not recorded as the solved home assembly: recolouring does not apply) /
    ``NOT_CHECKABLE`` (final state missing or invalid) / ``STATE_DISCONTINUITY`` (the geometric cube rebuilt from
    the observed moves differs from final_observed_state while the cubie and facelet paths agree: a cube-state
    discontinuity such as an unobserved slip, decision G-26 option (c) / G-28, P-202; never a pass) /
    ``PATHS_DISAGREE`` (the cubie and facelet paths disagree: an oracle-model or code inconsistency; never a pass)."""
    rc = Recolouring(x, scramble_moves)
    out = {"schema": SCHEMA, "label": "UNSCORED DRAFT (D49 recolouring adapter)",
           "claim": REPORT_WORDING["claim_term"], "scramble": cubie_record(x), "scramble_moves": scramble_moves,
           "expected_physical_final": cubie_record(rc.expected_physical_final()), "notes": []}
    t0, why0 = _parse_state(rec.get("t0_observed_state"))
    home = rec.get("t0_solved") is True and t0 == SOLVED
    out["physical_start_home"] = home
    if not home:
        out["notes"].append(f"t0_solved = {rec.get('t0_solved')!r}; t0_observed_state "
                            f"{'== solved' if t0 == SOLVED else (why0 or '!= solved')}")
        out["status"] = "START_NOT_HOME"
        return out
    # per-turn logical trajectory
    traj = []
    obs, logs = _observed_moves(rec)
    for tag, pm in logs:
        p, why = _parse_state(pm.get("observed_state"))
        traj.append({"tag": tag, "observed_move": pm.get("observed_move"),
                     "logical_distance": None if p is None else logical_distance(x.multiply(p)),
                     "note": why})
    out["trajectory"] = traj
    if solution is not None:
        out["solution"] = to_string(parse(solution))
        out["observed_equals_solution"] = obs is not None and " ".join(obs) == out["solution"]
    pf, whyf = _parse_state(rec.get("final_observed_state"))
    if pf is None:
        out["status"] = "NOT_CHECKABLE"
        out["notes"].append(f"final_observed_state {whyf}")
        return out
    lf = x.multiply(pf)
    out["physical_final"] = cubie_record(pf)
    out["logical_final"] = cubie_record(lf)
    out["logical_distance_final"] = logical_distance(lf)
    out["physical_final_is_expected"] = pf == rc.expected_physical_final()
    paths = {"cubie": rc.colour_solved(pf), "facelets": facelets_uniform(lf), "geometric": None}
    if obs is None:
        out["notes"].append("geometric path not computable: an observed move is missing")
    else:
        g = GeometricCube().apply_all(parse(" ".join(obs)) if obs else [])
        if geometric_to_cubie(g) != pf:
            out["notes"].append("geometric cube from the observed moves != final_observed_state")
            paths["geometric"] = None
            out["geometric_matches_final"] = False
        else:
            out["geometric_matches_final"] = True
            paths["geometric"] = colour_solved_geometric(g, rc.paint())
    out["colour_solved_paths"] = paths
    vals = {v for v in paths.values() if v is not None}
    if len(vals) > 1:
        out["status"] = "PATHS_DISAGREE"            # cubie / facelet (or geometric) paths disagree: code fault
    elif out.get("geometric_matches_final") is False:
        out["status"] = "STATE_DISCONTINUITY"       # G-26 (c): the physical event of G-28, not a code fault
    elif vals == {True}:
        out["status"] = "COLOUR_SOLVED" if paths["geometric"] is not None else "NOT_CHECKABLE"
        if paths["geometric"] is None:
            out["notes"].append("cubie and facelet paths say colour-solved; the geometric path is missing")
    else:
        out["status"] = "NOT_COLOUR_SOLVED"
    out["colour_solved"] = out["status"] == "COLOUR_SOLVED"
    return out


def scramble_from_g6_block(g: dict) -> tuple[CubieCube, str | None]:
    """X and its move sequence from a record's / plan spec's / trial's ``g6``-style block (``scramble.cubie``,
    ``scramble.moves``); the recolouring record, if present, must agree."""
    sc = g.get("scramble") or {}
    x = cubie_from_record(sc["cubie"])
    mv = sc.get("moves")
    if mv is not None and SOLVED.apply_all(parse(mv)) != x:
        raise ValueError("scramble moves do not realise the scramble state")
    if g.get("recolouring") is not None:
        r = Recolouring.from_record(g["recolouring"])
        if r.logical_t0 != x:
            raise ValueError("recolouring.logical_t0 != scramble state")
    return x, mv


def summary(block: dict) -> dict:
    """The short form for a verdict / report table."""
    d = block.get("logical_distance_final") or {}
    return {"status": block.get("status"), "colour_solved": block.get("colour_solved", False),
            "physical_start_home": block.get("physical_start_home"),
            "pieces_wrong_final": d.get("pieces_wrong"), "paths": block.get("colour_solved_paths")}


__all__ = ["REPORT_WORDING", "SCHEMA", "facelets_uniform", "inverse", "logical_distance", "recolour_record",
           "scramble_from_g6_block", "summary"]
