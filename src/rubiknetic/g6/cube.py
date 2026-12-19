"""Cube-level helpers for G6 (D49; UNSCORED; DRAFT PROPOSAL).

Reads ``rubiknetic.cube_logic`` (G2-frozen) and ``rubiknetic.cube_solve.facelets`` read-only.

1. ``uniform_random_state(seed)``: a state drawn uniformly from the reachable cube group (4.3e19 states). The oracle
   has no such sampler (``scramble.random_scramble`` is a random walk, not uniform over states; G6 draft Q5).
   Method (FACT, standard group structure): the reachable group is exactly the set of (cp, co, ep, eo) with
   sum(co) = 0 mod 3, sum(eo) = 0 mod 2 and parity(cp) = parity(ep). Draw cp uniform in S8 and ep uniform in S12;
   if their parities differ, swap ep's last two entries (a bijection between the two parity classes, so ep stays
   uniform given the parity); draw 7 twists and 11 flips uniformly and set the last one from the sum rule.
2. ``inverse(c)``: group inverse in ``CubieCube``'s "is replaced by" form (c * inverse(c) = SOLVED).
3. Two-model records: ``cubie_record`` / ``geometric_record`` and back; ``geometric_after(moves)``.
4. ``Recolouring`` (D48 D-3 a, G6 draft §8.3 (i)): the cube is physically assembled at home (``t0_solved``) and its
   stickers are *painted* so that it reads as the logical state X at t0. With P the physical state reached by the
   executed turns, the logical (colour) state is X * P (``CubieCube.multiply``: apply X, then P), so the cube is
   colour-solved iff P == inverse(X). Two independent checks are provided:
     - cubie model: ``logical_state(P) == SOLVED``;
     - geometry: every physical sticker carries a painted colour (``paint``, built from a GeometricCube realisation
       of X), the physical GeometricCube moves the stickers, and every face must show one colour equal to its centre
       (``colour_solved_geometric``). ``paint_from_facelets`` builds the same paint through
       ``cube_solve.facelets.cubie_to_facelets`` (a third, separately written code path); tests require equality.
   The claim this supports is "colour-solved" only (D48 D-3): the physical pieces end at the permutation inverse(X)
   of their home slots, not at home.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ..cube_logic.convert import geometric_to_cubie
from ..cube_logic.cubie import SOLVED, CubieCube, _parity
from ..cube_logic.geometric import HOME_POSITIONS, GeometricCube
from ..cube_logic.notation import FACE_NORMAL, FACES, Move, parse, to_string

_FACE_OF = {tuple(v): f for f, v in FACE_NORMAL.items()}
_HOME_INDEX = {p: i for i, p in enumerate(HOME_POSITIONS)}
CENTRE_INDICES = tuple(i for i, h in enumerate(HOME_POSITIONS) if np.count_nonzero(h) == 1)


# ---------------------------------------------------------------------------------------------------------------- states
def uniform_random_state(seed: int) -> CubieCube:
    """A reachable state drawn uniformly at random (method in the module docstring). Deterministic in ``seed``."""
    rng = np.random.default_rng(seed)
    cp = [int(x) for x in rng.permutation(8)]
    ep = [int(x) for x in rng.permutation(12)]
    if _parity(tuple(cp)) != _parity(tuple(ep)):
        ep[10], ep[11] = ep[11], ep[10]
    co = [int(x) for x in rng.integers(0, 3, size=7)]
    co.append((-sum(co)) % 3)
    eo = [int(x) for x in rng.integers(0, 2, size=11)]
    eo.append(sum(eo) % 2)
    c = CubieCube(tuple(cp), tuple(co), tuple(ep), tuple(eo))
    bad = c.invariant_violations()
    if bad:                                    # cannot happen by construction; never return an unreachable state
        raise AssertionError(f"sampler produced an unreachable state: {bad}")
    return c


def inverse(c: CubieCube) -> CubieCube:
    """Group inverse: c.multiply(inverse(c)) == inverse(c).multiply(c) == SOLVED."""
    cp, co = [0] * 8, [0] * 8
    for i in range(8):
        cp[c.cp[i]] = i
    for i in range(8):
        co[i] = (-c.co[cp[i]]) % 3
    ep, eo = [0] * 12, [0] * 12
    for i in range(12):
        ep[c.ep[i]] = i
    for i in range(12):
        eo[i] = (-c.eo[ep[i]]) % 2
    return CubieCube(tuple(cp), tuple(co), tuple(ep), tuple(eo))


def cubie_record(c: CubieCube) -> dict:
    return {"cp": list(c.cp), "co": list(c.co), "ep": list(c.ep), "eo": list(c.eo)}


def cubie_from_record(d: dict) -> CubieCube:
    """Rebuild a CubieCube from {cp, co, ep, eo}; raises ValueError for a malformed or unreachable state."""
    try:
        c = CubieCube(**{k: tuple(int(v) for v in d[k]) for k in ("cp", "co", "ep", "eo")})
    except (TypeError, KeyError) as e:
        raise ValueError(f"not a cubie record: {e}") from e
    if len(c.cp) != 8 or len(c.co) != 8 or len(c.ep) != 12 or len(c.eo) != 12:
        raise ValueError("cubie record has wrong lengths")
    bad = c.invariant_violations()
    if bad:
        raise ValueError(f"cubie record is not in the cube group: {bad}")
    return c


def geometric_after(moves: list[Move] | str) -> GeometricCube:
    if isinstance(moves, str):
        moves = parse(moves)
    return GeometricCube().apply_all(list(moves))


def geometric_record(g: GeometricCube) -> dict:
    return {"positions": g.positions.astype(int).tolist(), "rotations": g.rotations.astype(int).tolist()}


def geometric_from_record(d: dict) -> GeometricCube:
    g = GeometricCube(np.array(d["positions"], dtype=int), np.array(d["rotations"], dtype=int))
    if g.positions.shape != (26, 3) or g.rotations.shape != (26, 3, 3):
        raise ValueError("geometric record has wrong shapes")
    bad = g.check_legal_assembly()
    if bad:
        raise ValueError("geometric record is not an assembled cube: " + "; ".join(bad))
    return g


def state_record(moves: list[Move] | str | None, state: CubieCube | None = None) -> dict:
    """The scramble state in BOTH models. With ``moves`` the cubie state is computed by model B (tables) and the
    geometric state by model A (geometry), and they must agree through ``convert.geometric_to_cubie``. With only
    ``state`` (no move sequence) the geometric record is omitted (model A needs a move sequence)."""
    if moves is None:
        if state is None:
            raise ValueError("need moves or state")
        return {"moves": None, "cubie": cubie_record(state), "geometric": None, "models_agree": None}
    mv = parse(moves) if isinstance(moves, str) else list(moves)
    cub = SOLVED.apply_all(mv)
    geo = geometric_after(mv)
    agree = geometric_to_cubie(geo) == cub
    if state is not None and state != cub:
        raise ValueError("state does not match the moves")
    if not agree:
        raise AssertionError("cube models disagree on the scramble (oracle inconsistency)")
    return {"moves": to_string(mv), "cubie": cubie_record(cub), "geometric": geometric_record(geo),
            "models_agree": True}


# ----------------------------------------------------------------------------------------------------------- recolouring
def _outward_dirs(pos) -> list[tuple[int, int, int]]:
    out = []
    for a in range(3):
        if pos[a]:
            d = [0, 0, 0]
            d[a] = int(np.sign(pos[a]))
            out.append(tuple(d))
    return out


def paint_from_geometric(gx: GeometricCube) -> dict[int, dict[str, str]]:
    """Paint of the physically-home cube so that it reads as the logical state realised by ``gx``:
    {physical cubie index (HOME_POSITIONS order): {outward face letter at home: colour (face letter)}}.
    At home, physical cubie i occupies slot p = HOME_POSITIONS[i] with identity rotation, so its sticker facing
    direction f must show what the logical cube shows at facelet (p, f): the logical cubie j at p has rotation R_j and
    its sticker on body direction R_j^T f carries the standard colour of that direction."""
    at = {tuple(int(v) for v in gx.positions[j]): j for j in range(26)}
    paint: dict[int, dict[str, str]] = {}
    for i, p in enumerate(HOME_POSITIONS):
        j = at[p]
        rj = gx.rotations[j]
        paint[i] = {_FACE_OF[f]: _FACE_OF[tuple(int(v) for v in rj.T @ np.array(f))] for f in _outward_dirs(p)}
    return paint


def paint_from_facelets(x: CubieCube) -> dict[int, dict[str, str]]:
    """The same paint as ``paint_from_geometric``, built from the cubie state through
    ``cube_solve.facelets.cubie_to_facelets`` (independent code path, used as a cross-check)."""
    from ..cube_solve.facelets import FACELET_INDEX, cubie_to_facelets
    fl = cubie_to_facelets(x)
    paint: dict[int, dict[str, str]] = {}
    for i, p in enumerate(HOME_POSITIONS):
        paint[i] = {_FACE_OF[f]: fl[FACELET_INDEX[(_FACE_OF[f], p)]] for f in _outward_dirs(p)}
    return paint


def facelet_colours(g: GeometricCube, paint: dict[int, dict[str, str]]) -> dict[tuple[str, tuple], str]:
    """Colour shown at every facelet (face letter, slot position) of the physical cube ``g`` carrying ``paint``."""
    out = {}
    for i, h in enumerate(HOME_POSITIONS):
        r = g.rotations[i]
        pos = tuple(int(v) for v in g.positions[i])
        for d in _outward_dirs(h):
            face_now = _FACE_OF[tuple(int(v) for v in r @ np.array(d))]
            out[(face_now, pos)] = paint[i][_FACE_OF[d]]
    if len(out) != 54:
        raise ValueError("physical cube is not an assembled cube (facelets overlap)")
    return out


def colour_solved_geometric(g: GeometricCube, paint: dict[int, dict[str, str]]) -> bool:
    """Every face shows a single colour, equal to its centre's colour."""
    col = facelet_colours(g, paint)
    for f in FACES:
        centre = col[(f, FACE_NORMAL[f])]
        if any(c != centre for (ff, _), c in col.items() if ff == f):
            return False
    return True


@dataclass(frozen=True)
class Recolouring:
    """The cube is physically at home and logically relabelled to ``logical_t0`` (X). Data structure only: nothing
    here touches a simulation. ``scramble_moves`` (optional) is a legal move sequence realising X, used to build the
    geometric paint (model A); without it only the cubie / facelet paths are available."""

    logical_t0: CubieCube
    scramble_moves: str | None = None

    def __post_init__(self):
        bad = self.logical_t0.invariant_violations()
        if bad:
            raise ValueError(f"logical_t0 is not reachable: {bad}")
        if self.scramble_moves is not None and SOLVED.apply_all(parse(self.scramble_moves)) != self.logical_t0:
            raise ValueError("scramble_moves do not realise logical_t0")

    def logical_state(self, physical: CubieCube) -> CubieCube:
        return self.logical_t0.multiply(physical)

    def colour_solved(self, physical: CubieCube) -> bool:
        return self.logical_state(physical) == SOLVED

    def expected_physical_final(self) -> CubieCube:
        return inverse(self.logical_t0)

    def paint(self) -> dict[int, dict[str, str]]:
        if self.scramble_moves is None:
            return paint_from_facelets(self.logical_t0)
        return paint_from_geometric(geometric_after(self.scramble_moves))

    def colour_solved_after(self, physical_moves: list[Move] | str) -> dict:
        """Both checks after the physical cube (home at t0) executed ``physical_moves``."""
        mv = parse(physical_moves) if isinstance(physical_moves, str) else list(physical_moves)
        p_cub = SOLVED.apply_all(mv)
        p_geo = GeometricCube().apply_all(mv)
        return {"cubie": self.colour_solved(p_cub), "geometric": colour_solved_geometric(p_geo, self.paint()),
                "physical_models_agree": geometric_to_cubie(p_geo) == p_cub}

    def to_record(self) -> dict:
        return {"logical_t0": cubie_record(self.logical_t0), "scramble_moves": self.scramble_moves,
                "expected_physical_final": cubie_record(self.expected_physical_final()),
                "claim": "colour-solved (cube physically home at t0, stickers relabelled to logical_t0; D48 D-3 a)"}

    @classmethod
    def from_record(cls, d: dict) -> "Recolouring":
        r = cls(cubie_from_record(d["logical_t0"]), d.get("scramble_moves"))
        if "expected_physical_final" in d and cubie_from_record(d["expected_physical_final"]) != \
                r.expected_physical_final():
            raise ValueError("expected_physical_final is not inverse(logical_t0)")
        return r
