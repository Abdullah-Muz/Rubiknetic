"""G5 -> G6 interface adapter (UNSCORED; D47 step 11 item 2, 2026-12-19; DRAFT PROPOSAL, not in force).

What it does: turns a G5 reading (``estimator.Estimate`` or ``fusion.FusedReading``: anything with ``label``,
``state`` and ``reason_code``) into the representation the G6 offline tools use (branch ``g6-offline-tools``,
``src/rubiknetic/g6/cube.py`` and ``recolour.py``, read there, never imported here):

  * a cubie record ``{"cp", "co", "ep", "eo"}`` (lists; the format of G6 ``cube.cubie_record`` and of the oracle
    fields ``t0_observed_state`` / ``move.observed_state`` / ``final_observed_state``);
  * a 54-letter facelet string in the G6 / ``cube_solve.facelets`` layout (Kociemba URFDLB net), from this module's
    OWN copy of that order (``G6_FACELET_ORDER``; tested against a fixture generated from the G6 worktree);
  * under G6 recolouring (D48 D-3 a: the cube is physically home, the scramble X is applied by relabelling), the
    camera sees the PHYSICAL colours, so a KNOWN reading is the physical state P and the logical state is X * P
    (``CubieCube.multiply``: apply X, then P), colour-solved iff X * P == identity (G6 ``recolour.recolour_record``).

UNKNOWN rule (the interface contract; PROPOSAL):
  U1 Only a reading with label KNOWN and a full 54-letter state that ``facelets.validate`` (the independent oracle)
     judges legal becomes a KNOWN G6 input. Everything else is UNKNOWN: label UNKNOWN, a missing state, any "?" or
     non-face letter, a malformed length, an illegal state.
  U2 The adapter never completes, guesses or repairs a state: it calls no legality completion and fills no facelet.
     An UNKNOWN reading with one unread facelet and a unique legal completion stays UNKNOWN here (completion is the
     estimator's decision, bounded by its cap and reported as ``completed_by_legality``).
  U3 UNKNOWN propagates as ``None`` in the G6 state fields (G6's parser maps None to "oracle reading invalid: state
     unknown"; ``recolour_record`` then returns NOT_CHECKABLE), and ``solve_gate`` returns STOP: an UNKNOWN reading
     must stop a solve (SAFE_STOP / re-observe), never be guessed. ``G6StateInput.require_known`` raises
     ``UnknownStateError``.

Nothing here reads simulator state or images; it only converts a reading.
"""
from __future__ import annotations

from dataclasses import dataclass

from rubiknetic.cube_logic.cubie import SOLVED, CubieCube

from .facelets import SLOTS, UNKNOWN, validate

SCHEMA = "d47-g5-to-g6-v1"
KNOWN, UNKNOWN_LABEL = "KNOWN", "UNKNOWN"
FACE_LETTERS = frozenset("URFDLB")

#: The G6 / cube_solve facelet order (Kociemba URFDLB net): (face letter, lattice slot in the cube frame, +x R,
#: +y B, +z U). Own copy; ``tests/test_perception_g6_adapter.py`` checks it against the fixture made from the G6 code.
G6_FACELET_ORDER: tuple[tuple[str, tuple[int, int, int]], ...] = (
    ("U", (-1, 1, 1)), ("U", (0, 1, 1)), ("U", (1, 1, 1)), ("U", (-1, 0, 1)), ("U", (0, 0, 1)), ("U", (1, 0, 1)),
    ("U", (-1, -1, 1)), ("U", (0, -1, 1)), ("U", (1, -1, 1)),
    ("R", (1, -1, 1)), ("R", (1, 0, 1)), ("R", (1, 1, 1)), ("R", (1, -1, 0)), ("R", (1, 0, 0)), ("R", (1, 1, 0)),
    ("R", (1, -1, -1)), ("R", (1, 0, -1)), ("R", (1, 1, -1)),
    ("F", (-1, -1, 1)), ("F", (0, -1, 1)), ("F", (1, -1, 1)), ("F", (-1, -1, 0)), ("F", (0, -1, 0)), ("F", (1, -1, 0)),
    ("F", (-1, -1, -1)), ("F", (0, -1, -1)), ("F", (1, -1, -1)),
    ("D", (-1, -1, -1)), ("D", (0, -1, -1)), ("D", (1, -1, -1)), ("D", (-1, 0, -1)), ("D", (0, 0, -1)),
    ("D", (1, 0, -1)), ("D", (-1, 1, -1)), ("D", (0, 1, -1)), ("D", (1, 1, -1)),
    ("L", (-1, 1, 1)), ("L", (-1, 0, 1)), ("L", (-1, -1, 1)), ("L", (-1, 1, 0)), ("L", (-1, 0, 0)), ("L", (-1, -1, 0)),
    ("L", (-1, 1, -1)), ("L", (-1, 0, -1)), ("L", (-1, -1, -1)),
    ("B", (1, 1, 1)), ("B", (0, 1, 1)), ("B", (-1, 1, 1)), ("B", (1, 1, 0)), ("B", (0, 1, 0)), ("B", (-1, 1, 0)),
    ("B", (1, 1, -1)), ("B", (0, 1, -1)), ("B", (-1, 1, -1)),
)
assert len(set(G6_FACELET_ORDER)) == 54
_PERCEPTION_INDEX = {s: i for i, s in enumerate(SLOTS)}
#: G6 index -> perception index of the same physical facelet
G6_FROM_PERCEPTION = tuple(_PERCEPTION_INDEX[s] for s in G6_FACELET_ORDER)


class UnknownStateError(RuntimeError):
    """Raised when a solve would start from an UNKNOWN camera state (U3)."""


def cubie_record(c: CubieCube) -> dict:
    return {"cp": list(c.cp), "co": list(c.co), "ep": list(c.ep), "eo": list(c.eo)}


def cubie_from_record(d: dict) -> CubieCube:
    c = CubieCube(**{k: tuple(int(v) for v in d[k]) for k in ("cp", "co", "ep", "eo")})
    bad = c.invariant_violations()
    if bad:
        raise ValueError(f"cubie record is not in the cube group: {bad}")
    return c


def to_g6_facelets(perception_facelets: str) -> str:
    """Reorder a 54-letter string from the perception order (``facelets.SLOTS``) to the G6 order."""
    if len(perception_facelets) != 54:
        raise ValueError("expected 54 facelets")
    return "".join(perception_facelets[i] for i in G6_FROM_PERCEPTION)


@dataclass(frozen=True)
class G6StateInput:
    status: str                    # KNOWN / UNKNOWN
    cubie: dict | None             # G6 cubie record of the camera state (physical state P), None if UNKNOWN
    facelets_g6: str | None        # 54 letters, G6 layout, None if UNKNOWN
    reason: str                    # the G5 reason code, or the adapter's own reason for UNKNOWN
    source: str = ""               # e.g. "estimate", "fused", "view2_only"

    def require_known(self) -> dict:
        if self.status != KNOWN or self.cubie is None:
            raise UnknownStateError(f"camera state UNKNOWN ({self.reason}): stop, do not solve")
        return self.cubie

    def record_fields(self) -> dict:
        """Fields for a G6-style record: None where the state is unknown (G6 treats None as 'state unknown')."""
        return {"schema": SCHEMA, "camera_status": self.status, "camera_reason": self.reason,
                "camera_source": self.source, "camera_observed_state": self.cubie,
                "camera_facelets_g6": self.facelets_g6}


def from_reading(reading) -> G6StateInput:
    """U1/U2: a G5 reading -> G6 input. Never completes or guesses."""
    label = getattr(reading, "label", None)
    state = getattr(reading, "state", None)
    code = str(getattr(reading, "reason_code", "") or "")
    source = str(getattr(reading, "source", "estimate"))
    if label != KNOWN:
        return G6StateInput(UNKNOWN_LABEL, None, None, code or "unknown", source)
    if not isinstance(state, str) or len(state) != 54:
        return G6StateInput(UNKNOWN_LABEL, None, None, "known_label_without_full_state", source)
    if UNKNOWN in state or any(ch not in FACE_LETTERS for ch in state):
        return G6StateInput(UNKNOWN_LABEL, None, None, "known_label_with_unread_facelets", source)
    val = validate(state)
    if not val.legal or val.state is None:
        return G6StateInput(UNKNOWN_LABEL, None, None, "known_label_illegal_state", source)
    return G6StateInput(KNOWN, cubie_record(val.state), to_g6_facelets(state), code, source)


def solve_gate(inp: G6StateInput) -> dict:
    """U3: SOLVE only from a KNOWN camera state; otherwise STOP (SAFE_STOP / re-observe), never a guess."""
    if inp.status == KNOWN and inp.cubie is not None:
        return {"action": "SOLVE", "state": inp.cubie, "reason": inp.reason}
    return {"action": "STOP", "state": None, "reason": f"camera state UNKNOWN ({inp.reason})"}


def recoloured_logical_state(inp: G6StateInput, scramble_x: dict) -> dict:
    """Under G6 recolouring: logical state L = X * P from the camera's physical state P; None if UNKNOWN (U3)."""
    x = cubie_from_record(scramble_x)
    if inp.status != KNOWN or inp.cubie is None:
        return {"status": "NOT_CHECKABLE", "logical_state": None, "colour_solved": None,
                "reason": f"camera state UNKNOWN ({inp.reason})"}
    p = cubie_from_record(inp.cubie)
    lg = x.multiply(p)
    return {"status": "COLOUR_SOLVED" if lg == SOLVED else "NOT_COLOUR_SOLVED", "logical_state": cubie_record(lg),
            "colour_solved": lg == SOLVED, "reason": ""}
