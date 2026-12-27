"""D49 G-22: an INDEPENDENT second implementation of the G6 verdict (UNSCORED; DRAFT PROPOSAL; not in force).

Purpose (draft PH-22, decision brief G-22 option b): re-score a G6 run folder without sharing code with the primary
verdict (``g6_verdict.py``, ``g6_integrity.py``, ``g6_exec.run_verdict``, ``src/rubiknetic/g6``), the G4 criteria
(``criteria.py``, ``integrity.py``) or the cube oracle (``rubiknetic.cube_logic``). It shares only the FILES it reads
(the registered trials file, MANIFEST.json, LEDGER.txt, BEGUN.txt, STARTS.txt, the records) and the documented record
format. Imports: the Python standard library and numpy (numpy only to reproduce the registered draw rules, which are
defined in terms of ``numpy.random.default_rng``). A static test enforces this (``test_d49_rescore.py``).

What is written independently here (``FACT`` = code below; every part is cross-checked by tests against the primary):
  * cube model: a 54-sticker facelet model whose face turns are DERIVED from 3-D geometry (each sticker = position +
    outward normal; a clockwise quarter turn = rotation by -90 deg about the face normal), not typed-in tables;
    cubie records ({cp, co, ep, eo}, Kociemba slot order, "is replaced by" form) are converted to sticker
    permutations from the slot NAMES (URF, UFL, ...) and geometry; geometric records ({positions, rotations}) are
    converted from geometry (home position = R^T * position); a state is a tuple s with s[j] = the home sticker now at
    position j; colour-solved under recolouring X (the cube painted at home so that it reads X) means
    face(s_X[s_P[j]]) = face(j) for every sticker j;
  * draw rules (the published definitions, re-implemented): random_moves = the G4 random-walk scramble
    (default_rng(draw); face = FACES[integers(6)], no repeat of the last face, no X Y X with Y opposite X; quarter
    turns integers(1, 4)), inverse_of_g4_draw = its inverse, uniform_state = permutation(8), permutation(12), parity
    fix (swap ep[10], ep[11]), integers(0, 3, 7) twists, integers(0, 2, 11) flips, last of each from the sum rule;
  * per-solve criteria over the families in RESCORE_SCOPE (5.1 harness ... 5.4 final-state; list below), written from
    the G4 rev3 / G6 draft definitions with their own copies of the thresholds (a test compares each copy with the
    frozen source by a static parse, never by import);
  * run bookkeeping: manifest trials = registered trials (fields), LEDGER SHA-256 of every record, no record without
    a ledger line or outside the registered list, BEGUN hash chain, STARTS numbering, record bound to its trial;
  * the denominator, from the REGISTERED trials file itself (coordinator finding C-1): N = trials with a record +
    begun-without-record trials + (once the run has ended) never-started trials;
  * exact Clopper-Pearson bounds by bisection on an exact binomial tail computed in log space (no scipy).

NOT re-scored here (``FACT``; the primary alone judges them; ``compare`` treats a primary failure confined to these
families as outside the re-scorer's scope, never as agreement on a pass): ``8 thresholds`` (online settings and
decisions), ``5.1 hidden-reset`` (time monotonicity), ``5.3 handoff-pose`` (pose matrices), per-op attribution and
exposure counts, the recolouring adapter's three-path status beyond colour-solved, the skipped-draw rule
(``g6_draws``), code / artifact / frozen-path hashes, foreign files, ``_interrupted/``. A run the primary finds
INVALID stays INVALID whatever this scorer says.

Combined verdict (``compare``; G1/G2 precedent: an independent re-check that disagrees forces a re-run): any
disagreement on a compared field makes the combined verdict RERUN_REQUIRED.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path

import numpy as np

LABEL = "UNSCORED independent G6 re-score (D49 g6_rescore.py, G-22); not a registered verdict"

# ------------------------------------------------------------------------------------- thresholds (own copies)
# Values from the G4 rev3 registration as frozen in experiments/E9_scored_g4/criteria.py; a test re-reads that file as
# text (ast) and compares every copy. Nothing is imported from it.
TURN_ERROR_MAX_DEG = 2.0
NONTARGET_DRIFT_MAX_DEG = 1.0
PEN_CUBIE_MAX_MM = 0.5
ROLLBACK_ROT_MAX_DEG = 1.0
CORE_SLIP_MOVE_MAX_MM = 1.0
CORE_ROT_MOVE_MAX_DEG = 2.0
RESIDUAL_END_MAX_DEG = 4.0
MAGNET_TILT_MAX_DEG = 5.0
STAND_DROP_SHIFT_MAX_MM = 1.0
T0_OFFSET_MAX_MM = 3.0
SIM_DT_S = 0.0005
RETRY_MAX_HANDOFF = 1
RETRY_MAX_TOUR = 3
CONTACT_KEYS = ("robot_cube_nonpad", "arm_arm", "robot_table", "robot_stand", "robot_block", "cube_stand")
START_CONTACT_KEYS = ("robot_cube_nonpad", "arm_arm", "robot_table", "robot_stand", "robot_block")
MODEL_AUDIT_KEYS = ("actuators_on_cube", "equalities_on_cube", "tendons_on_cube", "gravcomp_on_cube")
FAULTS_WITH_ALLOWED_STOP = ("TF2", "TF3", "TF4", "TF5")
MAX_STARTS = 6
RUN_STOP_REASONS = ("compute_cap", "abandoned", "stage_r_first_10_failed")
CONF = 0.95
# Review IR-3: k/N per stage, never pooled. Stage = the registered trial's draw-rule kind (copy of
# g6_verdict.STAGE_KEY; a test compares the two).
STAGE_KEY = ("draw_rule", "kind")
POOLED_NOTE = "never: k/N, intervals and colour-solved counts are per stage only (per_stage; review IR-3)"

RESCORE_SCOPE = frozenset({
    "5.1 harness", "5.1 numerical", "5.1 edit-audit", "5.1 model-audit", "5.1 magnets", "5.1 magnet-validity",
    "5.1 t0-solved", "5.1 pre-t0", "5.1 start-contacts", "5.1 ops-recorded",
    "5.2 oracle", "5.2 fields", "5.2 turn-error", "5.2 drift", "5.2 penetration", "5.2 causality", "5.2 drive",
    "5.2 rollback", "5.2 contacts", "5.2 core-slip", "5.2 core-rot", "5.2 guard", "5.2 state",
    "5.3 support", "5.3 contacts", "5.3 penetration", "5.3 retries", "5.3 A7d-drop",
    "5.4 ops-completed", "5.4 safe-stop", "5.4 missed-detections", "5.4 residual-end", "5.4 scramble",
    "5.4 sequence", "5.4 final-state", "5.4 camera-start", "5.6 parse", "5.1 record-format", "5.1 pose-log"})
OUT_OF_SCOPE = ("8 thresholds", "5.1 hidden-reset", "5.3 handoff-pose")
# Decision G-28 / G-26 option (c) (P-202, 2026-12-19; copy of g6_integrity.H3_DISCONTINUITY_RULE, a test compares the
# two): a cube-state discontinuity fails that solve (5.2 state / 5.4 final-state below) and flags the run for review;
# it is not a run-level cause. "invalid_run" (superseded option a) would make it one.
H3_DISCONTINUITY_RULE = "fail_solve_and_flag"

# ============================================================================================= independent cube model
FACES = "URFDLB"
NORMAL = {"U": (0, 0, 1), "R": (1, 0, 0), "F": (0, -1, 0), "D": (0, 0, -1), "L": (-1, 0, 0), "B": (0, 1, 0)}
# sticker grid of each face as drawn in the standard net: (right, down) unit vectors in the cube frame
_GRID = {"U": ((1, 0, 0), (0, -1, 0)), "R": ((0, 1, 0), (0, 0, -1)), "F": ((1, 0, 0), (0, 0, -1)),
         "D": ((1, 0, 0), (0, 1, 0)), "L": ((0, -1, 0), (0, 0, -1)), "B": ((-1, 0, 0), (0, 0, -1))}
CORNER_SLOTS = ("URF", "UFL", "ULB", "UBR", "DFR", "DLF", "DBL", "DRB")      # cubie-record slot order (format)
EDGE_SLOTS = ("UR", "UF", "UL", "UB", "DR", "DF", "DL", "DB", "FR", "FL", "BL", "BR")


def _add(*vs):
    return tuple(sum(c) for c in zip(*vs))


def _mul(k, v):
    return tuple(k * c for c in v)


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


STICKERS = []                                     # index -> (position of its piece, outward normal)
for _f in FACES:
    _r, _d = _GRID[_f]
    for _row in range(3):
        for _col in range(3):
            STICKERS.append((_add(NORMAL[_f], _mul(_col - 1, _r), _mul(_row - 1, _d)), NORMAL[_f]))
INDEX = {s: i for i, s in enumerate(STICKERS)}
IDENTITY = tuple(range(54))


def face_of(i: int) -> str:
    return FACES[i // 9]


def _quarter(n, v):
    """Clockwise quarter turn seen from outside the face with outward normal n: rotation by -90 deg about n."""
    c = _cross(n, v)
    return _add(_mul(-1, c), _mul(_dot(n, v), n))


def _move_perm(face: str) -> tuple:
    n = NORMAL[face]
    dest = list(range(54))
    for i, (p, m) in enumerate(STICKERS):
        if _dot(p, n) == 1:
            dest[i] = INDEX[(_quarter(n, p), _quarter(n, m))]
    return tuple(dest)


QUARTER = {f: _move_perm(f) for f in FACES}
_TOKEN = re.compile(r"^([URFDLB])(|'|2|2')$")


def parse_moves(seq) -> list[tuple[str, int]] | None:
    """'R U2 F'' -> [(face, quarter turns 1/2/3)]; None if any token is not a face turn."""
    if not isinstance(seq, str):
        return None
    out = []
    for tok in seq.split():
        m = _TOKEN.match(tok)
        if not m:
            return None
        out.append((m.group(1), {"": 1, "'": 3, "2": 2, "2'": 2}[m.group(2)]))
    return out


def moves_text(mv) -> str:
    return " ".join(f + {1: "", 2: "2", 3: "'"}[q] for f, q in mv)


def one_move(s) -> str | None:
    """Normal form of a single recorded move ('R', "R'", 'R2'), or None."""
    mv = parse_moves(s) if isinstance(s, str) else None
    return moves_text(mv) if mv is not None and len(mv) == 1 else None


def norm_seq(s) -> str | None:
    mv = parse_moves(s) if isinstance(s, str) else None
    return None if mv is None else moves_text(mv)


def apply(state, mv) -> tuple:
    s = list(state)
    for f, q in mv:
        d = QUARTER[f]
        for _ in range(q % 4):
            t = [0] * 54
            for i in range(54):
                t[d[i]] = s[i]
            s = t
    return tuple(s)


def invert_moves(mv):
    return [(f, 4 - q) for f, q in reversed(mv)]


def inverse_state(s) -> tuple:
    out = [0] * 54
    for j, h in enumerate(s):
        out[h] = j
    return tuple(out)


def colour_solved(x_state, p_state) -> bool:
    """Recolouring: home sticker h carries the colour that X shows at position h, i.e. face(x_state[h]); the cube
    reads solved when every position j shows face(j)."""
    return all(face_of(x_state[p_state[j]]) == face_of(j) for j in range(54))


def _slot_facelets(name):
    pos = _add(*[NORMAL[c] for c in name])
    return tuple(INDEX[(pos, NORMAL[c])] for c in name)


CF = tuple(_slot_facelets(n) for n in CORNER_SLOTS)
EF = tuple(_slot_facelets(n) for n in EDGE_SLOTS)


def _parity(p) -> int:
    seen, par = [False] * len(p), 0
    for i in range(len(p)):
        if not seen[i]:
            j, c = i, 0
            while not seen[j]:
                seen[j] = True
                j = p[j]
                c += 1
            par ^= (c - 1) & 1
    return par


def cubie_problem(d) -> str | None:
    """Why a recorded {cp, co, ep, eo} is not a reachable cube state (None if it is)."""
    if not isinstance(d, dict):
        return "not an object"
    try:
        cp, co, ep, eo = ([int(v) if not isinstance(v, bool) else None for v in d[k]] for k in ("cp", "co", "ep", "eo"))
    except (KeyError, TypeError, ValueError) as e:
        return f"unreadable ({type(e).__name__})"
    if sorted(cp) != list(range(8)) or sorted(ep) != list(range(12)):
        return "cp / ep not permutations"
    if len(co) != 8 or len(eo) != 12 or any(v not in (0, 1, 2) for v in co) or any(v not in (0, 1) for v in eo):
        return "co / eo out of range"
    if sum(co) % 3 or sum(eo) % 2:
        return "twist / flip sum rule violated"
    if _parity(cp) != _parity(ep):
        return "corner and edge permutation parities differ"
    return None


def cubie_state(d) -> tuple | None:
    """Sticker permutation of a cubie record (None if it is not a reachable state). Slot i holds piece cp[i] with
    twist co[i]: piece j's n-th facelet sits on slot i's facelet (n + twist) mod 3 (Kociemba's facelet construction,
    here carrying sticker identities instead of colours)."""
    if cubie_problem(d) is not None:
        return None
    s = list(range(54))
    for i in range(8):
        j, o = int(d["cp"][i]), int(d["co"][i])
        for n in range(3):
            s[CF[i][(n + o) % 3]] = CF[j][n]
    for i in range(12):
        j, o = int(d["ep"][i]), int(d["eo"][i])
        for n in range(2):
            s[EF[i][(n + o) % 2]] = EF[j][n]
    return tuple(s)


def geometric_state(d) -> tuple | None:
    """Sticker permutation of a geometric record {positions (26x3), rotations (26x3x3)} (None if not an assembled
    cube): a piece with rotation R at position p came from home position R^T p; its sticker with home normal n is now
    at (p, R n)."""
    try:
        P, Rs = d["positions"], d["rotations"]
        if len(P) != 26 or len(Rs) != 26:
            return None
        s, used = [None] * 54, set()
        for p, R in zip(P, Rs):
            p = tuple(int(v) for v in p)
            R = [[int(v) for v in row] for row in R]
            if any(len(row) != 3 for row in R) or len(p) != 3:
                return None
            if any(_dot(R[a], R[b]) != (a == b) for a in range(3) for b in range(3)):
                return None
            det = (R[0][0] * (R[1][1] * R[2][2] - R[1][2] * R[2][1]) - R[0][1] * (R[1][0] * R[2][2] - R[1][2] * R[2][0])
                   + R[0][2] * (R[1][0] * R[2][1] - R[1][1] * R[2][0]))
            if det != 1:
                return None
            home = tuple(sum(R[r][c] * p[r] for r in range(3)) for c in range(3))      # R^T p
            if home in used or all(v == 0 for v in home):
                return None
            used.add(home)
            for a in range(3):
                if home[a]:
                    n = tuple((home[a] if b == a else 0) for b in range(3))
                    rn = tuple(sum(R[r][c] * n[c] for c in range(3)) for r in range(3))
                    j, h = INDEX[(p, rn)], INDEX[(home, n)]
                    if s[j] is not None:
                        return None
                    s[j] = h
        return tuple(s) if None not in s else None
    except (KeyError, TypeError, ValueError, IndexError):
        return None


# ============================================================================================ draw rules (re-written)
_OPP = {"U": "D", "D": "U", "R": "L", "L": "R", "F": "B", "B": "F"}


def g4_random_walk(length: int, seed: int) -> list[tuple[str, int]]:
    rng = np.random.default_rng(seed)
    mv: list[tuple[str, int]] = []
    while len(mv) < length:
        f = FACES[int(rng.integers(6))]
        if mv and mv[-1][0] == f:
            continue
        if len(mv) >= 2 and mv[-1][0] == _OPP[f] and mv[-2][0] == f:
            continue
        mv.append((f, int(rng.integers(1, 4))))
    return mv


def uniform_cubie(seed: int) -> dict:
    rng = np.random.default_rng(seed)
    cp = [int(x) for x in rng.permutation(8)]
    ep = [int(x) for x in rng.permutation(12)]
    if _parity(cp) != _parity(ep):
        ep[10], ep[11] = ep[11], ep[10]
    co = [int(x) for x in rng.integers(0, 3, size=7)]
    co.append((-sum(co)) % 3)
    eo = [int(x) for x in rng.integers(0, 2, size=11)]
    eo.append(sum(eo) % 2)
    return {"cp": cp, "co": co, "ep": ep, "eo": eo}


def draw_state(rule: dict, draw: int) -> tuple:
    """(sticker state of the draw, move text or None). Raises ValueError for an unknown or malformed rule."""
    kind = rule.get("kind")
    if kind in ("random_moves", "inverse_of_g4_draw"):
        L = rule.get("length")
        if not (isinstance(L, int) and L > 0):
            raise ValueError(f"{kind} needs a positive length")
        mv = g4_random_walk(L, draw)
        if kind == "inverse_of_g4_draw":
            mv = invert_moves(mv)
        return apply(IDENTITY, mv), moves_text(mv)
    if kind == "uniform_state":
        return cubie_state(uniform_cubie(draw)), None
    raise ValueError(f"unknown draw rule kind {kind!r}")


# ======================================================================================== exact binomial intervals
def _log_pmf(i, n, p):
    if p <= 0.0:
        return 0.0 if i == 0 else -math.inf
    if p >= 1.0:
        return 0.0 if i == n else -math.inf
    return (math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * math.log(p)
            + (n - i) * math.log1p(-p))


def binom_cdf(k: int, n: int, p: float) -> float:
    """P(X <= k), X ~ Bin(n, p), summed in log space."""
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    terms = [_log_pmf(i, n, p) for i in range(k + 1)]
    m = max(terms)
    return 0.0 if m == -math.inf else min(1.0, math.exp(m) * sum(math.exp(t - m) for t in terms))


def _solve_decreasing(f, target: float) -> float:
    """p in [0, 1] with f(p) = target for f decreasing in p (bisection to float resolution)."""
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if f(mid) > target:
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-15:
            break
    return (lo + hi) / 2


def cp_two_sided(k: int, n: int, conf: float = CONF) -> tuple[float, float]:
    a = 1.0 - conf
    lo = 0.0 if k == 0 else _solve_decreasing(lambda p: binom_cdf(k - 1, n, p), 1.0 - a / 2)
    hi = 1.0 if k == n else _solve_decreasing(lambda p: binom_cdf(k, n, p), a / 2)
    return lo, hi


def cp_lower_one_sided(k: int, n: int, conf: float = CONF) -> float:
    return 0.0 if k == 0 else _solve_decreasing(lambda p: binom_cdf(k - 1, n, p), conf)


# ================================================================================================ per-solve criteria
def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _int(x) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def _F(cid: str, msg: str) -> str:
    return f"[{cid}] {msg}"


def cid_of(failure: str) -> str:
    return failure.split("]", 1)[0].lstrip("[")


def _kinds(rec):
    return [str(o).split(":")[0] for o in (rec.get("ops") or [])]


def _turn_ops(rec):
    return [(i, str(o).split(":", 1)[1] if ":" in str(o) else "") for i, o in enumerate(rec.get("ops") or [])
            if str(o).split(":")[0] == "turn"]


def _n_handoffs(kinds):
    return sum(k in ("b_receive", "a_receive") for k in kinds)


# Review IR-11 (own copy of the documented record format, not imported): the execution order of these objects is the
# list g6.execution_order[field]; JSON object key order is never used. A test compares these copies with the primary's.
ORDER_SCHEMA = "d49-g6-execution-order-v1"
ORDERED_FIELDS = ("phases", "phase_end_core_pose", "turn_logs", "handoff_logs")


def order_problems(rec) -> list[str]:
    """Why the record's execution order is not established by g6.execution_order ([] = it is)."""
    if not isinstance(rec, dict):
        return []
    g = rec.get("g6") if isinstance(rec.get("g6"), dict) else {}
    eo = g.get("execution_order")
    present = [f for f in ORDERED_FIELDS if isinstance(rec.get(f), dict)]
    if eo is None:
        nonempty = [f for f in present if rec[f]]
        return [f"record format: no g6.execution_order for {nonempty} (old format; key order is not used)"] \
            if nonempty else []
    if not isinstance(eo, dict) or eo.get("schema") != ORDER_SCHEMA:
        return ["record format: g6.execution_order not an object of schema " + ORDER_SCHEMA]
    out = []
    if any(k != "schema" and k not in ORDERED_FIELDS for k in eo):
        out.append("record format: g6.execution_order has unknown keys")
    for f in ORDERED_FIELDS:
        lst = eo.get(f)
        if f not in present:
            if lst is not None:
                out.append(f"record format: order list for absent {f}")
            continue
        if not isinstance(lst, list) or len(lst) != len(set(map(str, lst))) or \
                sorted(map(str, lst)) != sorted(map(str, rec[f])) or not all(isinstance(x, str) for x in lst):
            out.append(f"record format: g6.execution_order.{f} is not a permutation of the {f} keys")
    return out


def _in_order(rec, field):
    """[(key, value)] of an ordered object in g6.execution_order order; [] when the order is not established."""
    obj = rec.get(field)
    if not isinstance(obj, dict) or order_problems(rec):
        return []
    lst = ((rec.get("g6") or {}).get("execution_order") or {}).get(field)
    return [] if lst is None else [(k, obj[k]) for k in lst]


def _turns(rec):
    """(op index, commanded move, tag, log): turn logs in execution order (g6.execution_order.turn_logs; review
    IR-11) matched to the plan's turn ops in order."""
    tops, out = _turn_ops(rec), []
    for j, (tag, tl) in enumerate(_in_order(rec, "turn_logs")):
        i, mv = tops[j] if j < len(tops) else (None, None)
        out.append((i, mv, tag, tl if isinstance(tl, dict) else {}))
    return out


def _state_field(d, key):
    """(state, None) or (None, why) for a recorded cubie state d[key]."""
    if not isinstance(d, dict) or key not in d:
        return None, f"NOT_CHECKABLE: {key} not recorded"
    if d[key] is None:
        return None, f"{key} is None (oracle reading invalid)"
    why = cubie_problem(d[key])
    return (None, f"{key}: {why}") if why else (cubie_state(d[key]), None)


def _a7d_entries(rec):
    log = rec.get("A7d_log")
    ents = [a for a in (log if isinstance(log, list) else []) if isinstance(a, dict)]
    hl = rec.get("handoff_logs")
    for h in (hl.values() if isinstance(hl, dict) else []):
        a7 = h.get("A7d") if isinstance(h, dict) else None
        for a in (a7 if isinstance(a7, list) else []):
            if isinstance(a, dict) and a not in ents:
                ents.append(a)
    return ents


def crit_51(rec) -> list[str]:
    out = []
    if rec.get("fault") is not None:
        out.append(_F("5.1 harness", f"fault {rec.get('fault')} in a G6 solve"))
    for k in ("harness_exception", "harness_error", "aborted"):
        if rec.get(k):
            out.append(_F("5.1 harness", f"{k} set"))
    if "numerical_failures" not in rec:
        out.append(_F("5.1 numerical", "numerical_failures not recorded"))
    elif rec["numerical_failures"]:
        out.append(_F("5.1 numerical", "numerical failures recorded"))
    if not isinstance(rec.get("audit_violations"), list) or rec["audit_violations"]:
        out.append(_F("5.1 edit-audit", f"audit_violations = {str(rec.get('audit_violations'))[:80]}"))
    ma = rec.get("model_audit")
    if not isinstance(ma, dict):
        out.append(_F("5.1 model-audit", "model_audit not recorded"))
    else:
        for k in MODEL_AUDIT_KEYS:
            if k not in ma or ma[k]:
                out.append(_F("5.1 model-audit", f"{k} = {ma.get(k, 'not recorded')}"))
    mg = rec.get("magnets")
    if not isinstance(mg, dict):
        out.append(_F("5.1 magnets", "magnets not recorded"))
    else:
        st = mg.get("steps")
        if not (_int(st) and st > 0):
            out.append(_F("5.1 magnets", f"steps {st}"))
        if mg.get("steps_without_magnet_force") != 0:
            out.append(_F("5.1 magnets", "steps without magnet force"))
        if mg.get("sim_steps") != st:
            out.append(_F("5.1 magnets", "sim_steps != steps"))
        t = rec.get("sim_time_s")
        if not _num(t):
            out.append(_F("5.1 magnets", "sim_time_s not recorded"))
        elif _int(st) and st != round(t / SIM_DT_S):
            out.append(_F("5.1 magnets", "steps != sim_time_s / dt"))
        tilt = mg.get("max_near_tilt_deg")
        if not _num(tilt) or tilt > MAGNET_TILT_MAX_DEG:
            out.append(_F("5.1 magnet-validity", f"tilt {tilt}"))
        if mg.get("near_perpendicular") != 0:
            out.append(_F("5.1 magnet-validity", "near_perpendicular"))
    if rec.get("t0_solved") is not True:
        out.append(_F("5.1 t0-solved", f"t0_solved = {rec.get('t0_solved')}"))
    s0, why = _state_field(rec, "t0_observed_state")
    if s0 is None or s0 != IDENTITY:
        out.append(_F("5.1 t0-solved", why or "t0_observed_state not solved"))
    # pre-t0
    if rec.get("void") is not False:
        out.append(_F("5.1 pre-t0", f"void = {rec.get('void')}"))
    t0 = rec.get("t0")
    if not isinstance(t0, dict):
        out.append(_F("5.1 pre-t0", "t0 block not recorded"))
    else:
        vr = t0.get("void_reasons")
        if not isinstance(vr, list) or vr:
            out.append(_F("5.1 pre-t0", f"void_reasons {vr}"))
        start = t0.get("start") if isinstance(t0.get("start"), dict) else {}
        v = start.get("stand_drop_shift_mm")
        if not _num(v) or v > STAND_DROP_SHIFT_MAX_MM:
            out.append(_F("5.1 pre-t0", f"stand drop {v}"))
        v = start.get("core_offset_from_nominal_mm")
        if not _num(v) or v > T0_OFFSET_MAX_MM:
            out.append(_F("5.1 pre-t0", f"t0 offset {v}"))
        sc = t0.get("start_contacts")
        if not isinstance(sc, dict):
            out.append(_F("5.1 start-contacts", "start_contacts not recorded"))
        else:
            for k in START_CONTACT_KEYS:
                if sc.get(k) != 0:
                    out.append(_F("5.1 start-contacts", f"{k} = {sc.get(k)}"))
            v = sc.get("pen_cubie")
            if not _num(v) or v > PEN_CUBIE_MAX_MM:
                out.append(_F("5.1 start-contacts", f"pen_cubie {v}"))
    out += _ops_recorded(rec)
    return out


def _ops_recorded(rec) -> list[str]:
    cid = "5.1 ops-recorded"
    ops = rec.get("ops")
    if not isinstance(ops, list) or not ops:
        return [_F(cid, "plan ops not recorded")]
    kinds, out = _kinds(rec), []
    oc, ss, fault, sa = rec.get("ops_completed"), rec.get("safe_stop"), rec.get("fault"), rec.get("stop_after")
    if sa is not None and (not _int(sa) or sa < _n_handoffs(kinds)):
        out.append(_F(cid, f"stop_after {sa} cuts the plan"))
    if not _int(oc):
        return out + [_F(cid, f"ops_completed = {oc}")]
    stopped_turn = 0
    if ss:
        sop = ss.get("op") if isinstance(ss, dict) else None
        allowed = (isinstance(fault, dict) and fault.get("id") in FAULTS_WITH_ALLOWED_STOP and _int(sop)
                   and sop == fault.get("op"))
        if not allowed:
            out.append(_F(cid, f"SAFE_STOP {ss} without an allowing fault"))
        if oc != sop:
            out.append(_F(cid, f"ops_completed {oc} != stopped op {sop}"))
        if _int(sop) and 0 <= sop < len(kinds) and kinds[sop] == "turn":
            stopped_turn = 1
    elif oc != len(ops):
        out.append(_F(cid, f"ops_completed {oc} of {len(ops)}, no SAFE_STOP"))
    n_turns = kinds[:oc].count("turn") + stopped_turn
    tl = rec.get("turn_logs")
    if not isinstance(tl, dict):
        out.append(_F(cid, "turn_logs not recorded"))
    elif len(tl) != n_turns:
        out.append(_F(cid, f"{len(tl)} turn logs for {n_turns} executed turns"))
    else:
        for i, mv, tag, t in _turns(rec):
            if t.get("face") != mv:
                out.append(_F(cid, f"turn log {tag} face {t.get('face')} != commanded {mv}"))
    if rec.get("handoffs_completed") != _n_handoffs(kinds[:oc]):
        out.append(_F(cid, "handoffs_completed != handoff ops completed"))
    return out


def _turn(tl, commanded, tag) -> list[str]:
    p = f"{tag} {commanded}: "
    pm = tl.get("move")
    if not isinstance(pm, dict):
        return [_F("5.2 oracle", p + "turn record missing")]
    out = []
    mv, obs = pm.get("move"), pm.get("observed_move")
    if one_move(commanded) is None:
        out.append(_F("5.2 oracle", p + "no commanded turn"))
    elif one_move(mv) != one_move(commanded):
        out.append(_F("5.2 oracle", p + f"executed {mv}"))
    if one_move(obs) is None or one_move(obs) != one_move(mv):
        out.append(_F("5.2 oracle", p + f"observed {obs}"))

    def val(key):
        v = pm.get(key)
        if not _num(v):
            out.append(_F("5.2 fields", p + f"{key} not recorded"))
            return None
        return v

    for key, lim, cid, absval in (("turn_error_deg", TURN_ERROR_MAX_DEG, "5.2 turn-error", True),
                                  ("nontarget_drift_deg", NONTARGET_DRIFT_MAX_DEG, "5.2 drift", False),
                                  ("pen_cubie_mm", PEN_CUBIE_MAX_MM, "5.2 penetration", False)):
        v = val(key)
        if v is not None and (abs(v) if absval else v) > lim:
            out.append(_F(cid, p + f"{key} {v}"))
    if "t_tip_force_s" not in pm or "t_layer_motion_rel_core_s" not in pm:
        out.append(_F("5.2 causality", p + "timing not recorded"))
    else:
        tf, tm = pm["t_tip_force_s"], pm["t_layer_motion_rel_core_s"]
        if tm is not None and not (_num(tf) and _num(tm) and tf <= tm):
            out.append(_F("5.2 causality", p + "layer moved before tip force"))
    if "jam_stop" not in pm:
        out.append(_F("5.2 fields", p + "jam_stop not recorded"))
    jam = pm.get("jam_stop")
    v = val("drive_impulse_Nms")
    if v is not None and not (v > 0.0 or jam is not None):
        out.append(_F("5.2 drive", p + "drive impulse not positive"))
    v = val("rollback_rot_deg")
    if v is not None and v > ROLLBACK_ROT_MAX_DEG:
        out.append(_F("5.2 rollback", p + f"rollback {v}"))
    if pm.get("rollback_state_unchanged") is not True:
        out.append(_F("5.2 rollback", p + "rollback changed the state"))
    for k in CONTACT_KEYS:
        if pm.get(k + "_max") != 0:
            out.append(_F("5.2 contacts", p + f"{k}_max = {pm.get(k + '_max')}"))
    for key, lim, cid in (("core_slip_mm", CORE_SLIP_MOVE_MAX_MM, "5.2 core-slip"),
                          ("core_rot_deg", CORE_ROT_MOVE_MAX_DEG, "5.2 core-rot")):
        v = val(key)
        if v is not None and v > lim:
            out.append(_F(cid, p + f"{key} {v}"))
    if jam is not None:
        out.append(_F("5.2 guard", p + "jam_stop fired"))
    r2 = tl.get("R2")
    if not isinstance(r2, dict) or "fired" not in r2:
        out.append(_F("5.2 guard", p + "R2 log not recorded"))
    elif r2["fired"] is not None:
        out.append(_F("5.2 guard", p + "R2 fired"))
    return out


def crit_52(rec) -> list[str]:
    out, exp, chain = [], IDENTITY, True
    for i, mv, tag, tl in _turns(rec):
        pm = tl.get("move") if isinstance(tl.get("move"), dict) else {}
        obs = one_move(pm.get("observed_move"))
        if chain and obs is not None:
            exp = apply(exp, parse_moves(obs))
        else:
            chain = False
        out += _turn(tl, mv, tag)
        got, why = _state_field(pm, "observed_state")
        if got is None:
            out.append(_F("5.2 state", f"{tag}: {why}"))
        elif not chain:
            out.append(_F("5.2 state", f"{tag}: expected state not computable"))
        elif got != exp:
            out.append(_F("5.2 state", f"{tag}: observed_state != home + observed moves"))
    return out


def _is_phase(name, base):
    return name == base or re.fullmatch(re.escape(base) + r"#\d+", name) is not None


def crit_53(rec) -> list[str]:
    out = []
    if rec.get("unsupported_steps_total") != 0:
        out.append(_F("5.3 support", "unsupported_steps_total != 0"))
    if rec.get("first_unsupported_t", "missing") is not None:
        out.append(_F("5.3 support", "first_unsupported_t set"))
    P = rec.get("phases")
    if not isinstance(P, dict) or not P:
        return out + [_F("5.3 support", "phases not recorded")]
    for name, ph in P.items():
        ph = ph if isinstance(ph, dict) else {}
        if ph.get("unsupported_steps") != 0:
            out.append(_F("5.3 support", f"phase {name} unsupported"))
        for k in CONTACT_KEYS:
            if ph.get(k) != 0:
                out.append(_F("5.3 contacts", f"phase {name}: {k}"))
        v = ph.get("pen_cubie")
        if not _num(v) or v > PEN_CUBIE_MAX_MM:
            out.append(_F("5.3 penetration", f"phase {name}: pen_cubie {v}"))
    # retries
    hnums, kk = [], 0
    for kd in _kinds(rec):
        if kd in ("b_receive", "a_receive"):
            kk += 1
            hnums.append(kk)
    names, HL, tot = list(P), rec.get("handoff_logs") or {}, 0
    for k in sorted(set(hnums)):
        n_ph = sum(_is_phase(str(n), f"H1_{k}") for n in names)
        hl = HL.get(str(k)) if isinstance(HL, dict) else None
        att = hl.get("attempts") if isinstance(hl, dict) else None
        if hl is None and n_ph == 0:
            continue
        r = max(n_ph - 1, 0)
        tot += r
        if att is not None and max(len(att) - 1, 0) != r:
            out.append(_F("5.3 retries", f"handoff {k}: attempts log disagrees with H1 phases"))
        if r > RETRY_MAX_HANDOFF:
            out.append(_F("5.3 retries", f"handoff {k}: {r} retries"))
        last_ok = None if not att else (isinstance(att[-1], dict) and att[-1].get("A2_ok") is True
                                        and att[-1].get("I1_ok") is True)
        if r and last_ok is not True:
            out.append(_F("5.3 retries", f"handoff {k}: retry without a passing attempt"))
    if tot > RETRY_MAX_TOUR:
        out.append(_F("5.3 retries", f"{tot} retries in the tour"))
    if rec.get("retries") != tot:
        out.append(_F("5.3 retries", "rec.retries != H1 phase count"))
    # A7d (clean tour)
    if not isinstance(rec.get("online_decisions"), list):
        out.append(_F("5.3 A7d-drop", "NOT_CHECKABLE: online_decisions"))
    hc = rec.get("handoffs_completed")
    ents = _a7d_entries(rec)
    if not _int(hc) or (hc >= 1 and not ents):
        out.append(_F("5.3 A7d-drop", "NOT_CHECKABLE: A7d entries"))
    if any(a.get("result") == "drop" for a in ents):
        out.append(_F("5.3 A7d-drop", "A7d drop decision"))
    return out


def colour_info(rec) -> bool:
    """Colour-solved as the report counts it: the start was the solved home assembly (t0_solved and
    t0_observed_state), the final_observed_state colour-solves the scramble X under recolouring, and the observed moves
    reproduce that final state (every observed move readable). False when anything is missing."""
    g = rec.get("g6") if isinstance(rec.get("g6"), dict) else None
    sc = (g or {}).get("scramble") if isinstance((g or {}).get("scramble"), dict) else {}
    x = cubie_state(sc.get("cubie"))
    if x is None or rec.get("t0_solved") is not True or _state_field(rec, "t0_observed_state")[0] != IDENTITY:
        return False
    fin = _state_field(rec, "final_observed_state")[0]
    obs = [one_move(((tl.get("move") if isinstance(tl.get("move"), dict) else {}) or {}).get("observed_move"))
           for _, _, _, tl in _turns(rec)]
    if fin is None or any(o is None for o in obs):
        return False
    return colour_solved(x, fin) and apply(IDENTITY, parse_moves(" ".join(obs))) == fin


def crit_54(rec, trial) -> tuple[list[str], dict]:
    """G6 tour level. Returns (failures, info)."""
    out, info = [], {}
    ops = rec.get("ops") or []
    kinds = _kinds(rec)
    if rec.get("ops_completed") != len(ops) or not ops:
        out.append(_F("5.4 ops-completed", "not every op completed"))
    if rec.get("handoffs_completed") != _n_handoffs(kinds):
        out.append(_F("5.4 ops-completed", "not every handoff completed"))
    if rec.get("safe_stop", "missing") is not None:
        out.append(_F("5.4 safe-stop", f"safe_stop = {rec.get('safe_stop', 'not recorded')}"))
    md = rec.get("missed_detections")
    if not isinstance(md, list) or md:
        out.append(_F("5.4 missed-detections", f"{md}"))
    v = rec.get("residual_end_max_deg")
    if not _num(v) or v > RESIDUAL_END_MAX_DEG:
        out.append(_F("5.4 residual-end", f"{v}"))
    g = rec.get("g6")
    if not isinstance(g, dict):
        return out + [_F("5.4 scramble", "g6 block not recorded")], info
    sc = g.get("scramble") if isinstance(g.get("scramble"), dict) else {}
    x = cubie_state(sc.get("cubie"))
    rc = g.get("recolouring") if isinstance(g.get("recolouring"), dict) else None
    lt0 = cubie_state(rc.get("logical_t0")) if rc else None
    if x is None or lt0 is None:
        out.append(_F("5.4 scramble", "scramble / recolouring unreadable"))
        out.append(_F("5.4 final-state", "colour state not computable"))
        return out, info
    if lt0 != x:
        out.append(_F("5.4 scramble", "recolouring logical_t0 != scramble"))
    if sc.get("moves") is not None:
        smv = parse_moves(sc.get("moves"))
        if smv is None or apply(IDENTITY, smv) != x:
            out.append(_F("5.4 scramble", "scramble moves do not realise the scramble state"))
        if geometric_state(sc.get("geometric") or {}) != x:
            out.append(_F("5.4 scramble", "geometric scramble state != cubie state"))
    try:
        rule = g["draw_rule"]
        r = g.get("r", 0)
        draw = int(g["trial_seed"]) + int(rule["offset"]) + int(rule.get("step", 1000)) * int(r)
        if r < 0 or draw != sc.get("draw") or draw != g.get("draw_seed"):
            out.append(_F("5.4 scramble", "draw seed != draw rule value"))
        elif draw_state(rule, draw)[0] != x:
            out.append(_F("5.4 scramble", "scramble != state recomputed from the draw rule"))
    except (KeyError, TypeError, ValueError) as e:
        out.append(_F("5.4 scramble", f"draw rule not recomputable: {e}"))
    if trial is not None and (cubie_state((trial.get("scramble") or {}).get("cubie")) != x
                              or trial.get("draw_seed") != g.get("draw_seed")):
        out.append(_F("5.4 scramble", "record scramble / draw != registered trial"))
    sol = parse_moves(g.get("solution")) if isinstance(g.get("solution"), str) else None
    if not sol:
        out.append(_F("5.4 sequence", "solution not a move sequence"))
        out.append(_F("5.4 final-state", "colour state not computable"))
        return out, info
    s_txt = moves_text(sol)
    if norm_seq(rec.get("moves")) != s_txt:
        out.append(_F("5.4 sequence", "record moves != solution"))
    if trial is not None and trial.get("solution") is not None and norm_seq(trial["solution"]) != s_txt:      # null: ``_camera``
        out.append(_F("5.4 sequence", "solution != registered trial"))
    if [one_move(m) for _, m in _turn_ops(rec)] != [moves_text([m]) for m in sol]:
        out.append(_F("5.4 sequence", "plan turn ops != solution"))
    if apply(x, sol) != IDENTITY:
        out.append(_F("5.4 sequence", "scramble then solution is not the identity"))
    expected = inverse_state(x)                      # physical final state that colour-solves X
    if apply(IDENTITY, sol) != expected:
        out.append(_F("5.4 final-state", "solution does not end at inverse(scramble)"))
    obs = [one_move(((tl.get("move") if isinstance(tl.get("move"), dict) else {}) or {}).get("observed_move"))
           for _, _, _, tl in _turns(rec)]
    if any(o is None for o in obs) or len(obs) != len(sol):
        out.append(_F("5.4 final-state", "observed moves do not form the solution"))
    else:
        p_obs = apply(IDENTITY, parse_moves(" ".join(obs)))
        if p_obs != expected or not colour_solved(x, p_obs):
            out.append(_F("5.4 final-state", "observed moves do not colour-solve the cube"))
    fin, why = _state_field(rec, "final_observed_state")
    if fin is None:
        out.append(_F("5.4 final-state", why))
    else:
        if fin != expected or not colour_solved(x, fin):
            out.append(_F("5.4 final-state", "final_observed_state does not colour-solve the cube"))
    for k in ("state_valid_after", "state_matches_expected"):
        if rec.get(k) is not True:
            out.append(_F("5.4 final-state", f"{k} = {rec.get(k)}"))
    return out, info


def discontinuities(rec) -> list[str]:
    """The cube's physical state may change only through observed moves: each turn's observed_state and the
    final_observed_state must equal home + the observed moves so far (checked while every observed move so far is
    readable and the recorded state is a valid cube state; otherwise the solve fails on 5.2 / 5.4 instead)."""
    out, st = [], IDENTITY
    for _i, mv, tag, tl in _turns(rec):
        pm = tl.get("move") if isinstance(tl.get("move"), dict) else {}
        om = one_move(pm.get("observed_move"))
        if om is None:
            return out
        st = apply(st, parse_moves(om))
        got = _state_field(pm, "observed_state")[0]
        if got is not None and got != st:
            out.append(f"cube-state discontinuity at {tag} {mv}")
    fin = _state_field(rec, "final_observed_state")[0]
    if fin is not None and fin != st:
        out.append("cube-state discontinuity at the end (final_observed_state)")
    return out


def score_record(rec, trial=None) -> dict:
    """One solve: failures within RESCORE_SCOPE, pass_in_scope, colour_solved."""
    if not isinstance(rec, dict):
        return {"pass_in_scope": False, "failures": [_F("5.6 parse", "record is not an object")],
                "failure_ids": ["5.6 parse"], "colour_solved": False}
    fmt = order_problems(rec) or _failed_start(rec)
    if fmt:                                            # review IR-11: rejected, nothing judged from key order
        fails = [x if x.startswith("[") else _F("5.1 record-format", x) for x in fmt]
        return {"pass_in_scope": False, "failures": fails, "failure_ids": sorted({cid_of(f) for f in fails}),
                "colour_solved": False}
    fails = crit_51(rec)
    void = bool(rec.get("void") or any(rec.get(k) for k in ("harness_exception", "harness_error", "aborted")))
    cs = colour_info(rec)
    if not void:
        fails += crit_52(rec) + crit_53(rec)
        fails += crit_54(rec, trial)[0]
        if isinstance(rec.get("g6"), dict) and not cs and not any(cid_of(f) == "5.4 final-state" for f in fails):
            fails.append(_F("5.4 final-state", "not colour-solved by every path (start, final state, observed moves)"))
    return {"pass_in_scope": not fails, "failures": fails, "failure_ids": sorted({cid_of(f) for f in fails}),
            "colour_solved": cs}


# ===================================================================================================== run folder
def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _jsonl(path: Path, name: str, probs: list) -> list:
    if not path.exists():
        return []
    out = []
    for n, raw in enumerate(path.read_bytes().splitlines(), 1):
        try:
            obj = json.loads(raw)
        except ValueError:
            probs.append(f"{name} line {n} unparsable")
            continue
        out.append(obj)
    return out


TRIAL_COMPARED = ("exp", "tid", "seed", "hold", "draw_rule", "draw_seed", "r", "scramble", "solution", "plan",
                  "plan_sha256", "plan_spec", "plan_spec_sha256")


def stage_of(t) -> str:
    x = t
    for k in STAGE_KEY:
        x = x.get(k) if isinstance(x, dict) else None
    return str(x)


def rescore(out, trials, run_stopped: str | None = None, conf: float = CONF, pose: dict | None = None, registry=None) -> dict:  # noqa: E501
    """Independent re-score of a G6 run folder against the registered trials document (path or dict)."""
    out, probs = Path(out), []
    reg = json.loads(Path(trials).read_text(encoding="utf-8")) if isinstance(trials, (str, Path)) else trials
    if _no_evidence(out, reg): return {"label": LABEL, "status": "INVALID", "trials": {}, "problems": [f"records not opened, evidence needed: {_no_evidence(out, reg)}"]}  # noqa: E501,E701
    rtr = reg.get("trials") if isinstance(reg, dict) else None
    if not isinstance(rtr, list) or not rtr or not all(isinstance(t, dict) for t in rtr):
        return {"label": LABEL, "status": "INVALID", "problems": ["registered trials list unreadable or empty"]}
    if run_stopped is not None and run_stopped not in RUN_STOP_REASONS:
        raise ValueError(f"run_stopped {run_stopped!r} not in {RUN_STOP_REASONS}")
    keys = [(t.get("exp"), t.get("tid")) for t in rtr]
    if len(set(keys)) != len(keys):
        probs.append("registered trials list has duplicate (exp, tid)")
    byk = dict(zip(keys, rtr))
    # manifest
    try:
        man = json.loads((out / "MANIFEST.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"label": LABEL, "status": "INVALID", "problems": ["manifest missing or unparsable"]}
    mtr = man.get("trials") if isinstance(man, dict) else None
    if not isinstance(mtr, list) or [(t.get("exp"), t.get("tid")) for t in mtr if isinstance(t, dict)] != keys:
        probs.append("manifest trial list != registered trial list")
    else:
        for t, m in zip(rtr, mtr):
            for f in TRIAL_COMPARED:
                if t.get(f) != m.get(f):
                    probs.append(f"{t.get('tid')}: manifest {f} != registered")
    # ledger and records
    ledger = _jsonl(out / "LEDGER.txt", "LEDGER.txt", probs)
    lk = {}
    for ln in ledger:
        k = (ln.get("exp"), ln.get("tid")) if isinstance(ln, dict) else None
        if k is None or k in lk:
            probs.append(f"ledger line {k} duplicated or malformed")
            continue
        lk[k] = ln
        if k not in byk:
            probs.append(f"ledger line for unregistered trial {k}")
    recs = {}
    for k, ln in lk.items():
        p = out / str(k[0]) / f"{k[1]}.json"
        if not p.is_file():
            probs.append(f"ledger line without record {k}")
            continue
        b = p.read_bytes()
        if _sha(b) != ln.get("sha256"):
            probs.append(f"record {k} SHA-256 != ledger")
            continue
        try:
            recs[k] = json.loads(b)
        except ValueError:
            probs.append(f"record {k} unparsable")
    exps = {str(k[0]) for k in keys}
    for e in sorted(exps):
        d = out / e
        for p in (sorted(d.glob("*.json")) if d.is_dir() else []):
            if (e, p.stem) not in lk:
                probs.append(f"record {e}/{p.name} has no ledger line")
    # binding: the record belongs to its registered trial (harness-exception records carry no tour fields)
    for k, rec in recs.items():
        t = byk.get(k) or {}
        if not isinstance(rec, dict):
            continue
        if rec.get("harness_exception"):
            continue
        if rec.get("seed") != t.get("seed") or rec.get("hold") != t.get("hold"):
            probs.append(f"{k[1]}: record seed / hold != registered trial")
        g = rec.get("g6") if isinstance(rec.get("g6"), dict) else {}
        for f in ("draw_rule", "draw_seed", "r", "solution", "plan", "plan_sha256", "plan_spec", "plan_spec_sha256"):
            if g.get(f) != t.get(f) and not (reg.get("start_source") == "camera" and t.get(f) is None):      # those follow from the reading: ``_camera``
                probs.append(f"{k[1]}: record g6.{f} != registered trial")
        gs, ts = g.get("scramble") or {}, t.get("scramble") or {}
        if not isinstance(gs, dict) or not isinstance(ts, dict) or any(gs.get(f) != ts.get(f) for f in ts):
            probs.append(f"{k[1]}: record g6.scramble != registered trial")
        if g.get("trial_seed") != t.get("seed"):
            probs.append(f"{k[1]}: record g6.trial_seed != registered seed")
    # run-level evidence of a hidden state edit (H3; draft section 1.1: a violation makes the run INVALID) and a stored
    # pass flag (as G4 P-187 #7 a); void and harness-exception records carry no tour data. A cube-state discontinuity
    # is positive evidence of nothing but a changed state: it fails the solve and flags the run (G-28 (c), P-202)
    flagged = []
    for k, rec in recs.items():
        if not isinstance(rec, dict):
            continue
        if "pass" in rec:
            probs.append(f"{k[1]}: record stores a pass key")
        fmt = order_problems(rec)
        if fmt:                                        # review IR-11: the run is INVALID; no H3 from key order
            probs += [f"{k[1]}: {x}" for x in fmt]
            continue
        if rec.get("void") or rec.get("harness_exception") or not (rec.get("phases") or rec.get("turn_logs")):
            continue                                   # no tour data (review IR-13: aborted records WITH data checked)
        if isinstance(rec.get("audit_violations"), list) and rec["audit_violations"]:
            probs.append(f"{k[1]}: H3: edit-audit violations recorded")
        ma = rec.get("model_audit")
        if isinstance(ma, dict) and any(ma.get(x) for x in MODEL_AUDIT_KEYS):
            probs.append(f"{k[1]}: H3: model audit finding")
        disc = discontinuities(rec)
        if disc and H3_DISCONTINUITY_RULE == "invalid_run":
            probs += [f"{k[1]}: H3: {x}" for x in disc]
        elif disc:
            flagged.append(k[1])
    # BEGUN (hash chain over the bytes before each line) and STARTS
    begun, prefix = [], b""
    bp = out / "BEGUN.txt"
    for n, raw in enumerate(bp.read_bytes().splitlines(keepends=True) if bp.exists() else [], 1):
        try:
            obj = json.loads(raw)
        except ValueError:
            obj = None
        if not isinstance(obj, dict) or obj.get("prev_begun_sha256") != _sha(prefix):
            probs.append(f"BEGUN.txt line {n}: hash chain broken or unparsable")
        else:
            begun.append(obj)
            if (obj.get("exp"), obj.get("tid")) not in byk:
                probs.append(f"BEGUN.txt line {n}: unregistered trial")
        prefix += raw
    starts = _jsonl(out / "STARTS.txt", "STARTS.txt", probs)
    for n, s in enumerate(starts, 1):
        if not isinstance(s, dict) or s.get("k") != n:
            probs.append(f"STARTS.txt line {n}: numbering")
    if len(starts) > MAX_STARTS:
        probs.append(f"{len(starts)} starts > {MAX_STARTS}")
    begun_keys = {(b.get("exp"), b.get("tid")) for b in begun}
    for k in recs:
        if k not in begun_keys:
            probs.append(f"{k[1]}: record without a BEGUN line")
    irule = _interruptions(out, man, reg, registry, begun, starts, set(recs), set(keys)); probs += irule["problems"]; cam = _camera(out, reg, man, registry, begun, starts, recs, byk); probs += cam["problems"] + _planner_data(reg, man); ends = _camera_ends(out, reg, man, begun, recs, byk); probs += ends["problems"]; run_ended = len(starts) >= MAX_STARTS or run_stopped is not None or irule["ended"]  # noqa: E702,E501
    # per trial
    per, no_rec, never = {}, [], []
    for k in keys:
        tid = k[1]
        if k in recs:
            s = _with_pose(score_record(recs[k], byk[k]), (pose or {}).get(k))
            per[tid] = {"status": "RECORD", **s}
        elif k in begun_keys:
            no_rec.append(tid)
            per[tid] = {"status": "NO_RECORD", "pass_in_scope": False}
        else:
            never.append(tid)
            per[tid] = {"status": "NOT_STARTED", "pass_in_scope": False}
    probs += _stage_r_stop(keys, per, run_stopped); n = sum(v["status"] == "RECORD" for v in per.values()) + len(no_rec) + (len(never) if run_ended else 0)
    status = "INVALID" if probs else ("INCOMPLETE" if (no_rec or never) and not run_ended else "REPORTED")
    stage = {k[1]: stage_of(byk[k]) for k in keys}
    for tid, v in per.items():
        v["stage"] = stage[tid]
    per_stage = {}
    for st in dict.fromkeys(stage.values()):              # registered order of first appearance
        tids = [t for t in stage if stage[t] == st]
        rec_t = [t for t in tids if per[t]["status"] == "RECORD"]
        nr_s, nv_s = [t for t in no_rec if stage[t] == st], [t for t in never if stage[t] == st]
        n_s = len(rec_t) + len(nr_s) + (len(nv_s) if run_ended else 0)
        k_s = sum(bool(per[t].get("pass_in_scope")) for t in rec_t)
        inc = bool(nr_s or nv_s) and not run_ended
        b = {"n": n_s, "k_in_scope": k_s, "colour_solved": sum(bool(per[t].get("colour_solved")) for t in rec_t),
             "status": "INVALID" if probs else ("INCOMPLETE" if inc else "REPORTED")}; _attempt_counts(b, rec_t, per, begun, n_s, conf); b["started"] = sum(1 for t in tids if any(x.get("tid") == t for x in begun))  # noqa: E702,E501
        if b["status"] == "REPORTED" and n_s:            # no interval while INCOMPLETE (review IR-8) or INVALID
            lo, hi = cp_two_sided(k_s, n_s, conf)
            b["interval_in_scope"] = {"point": k_s / n_s, "two_sided": [lo, hi],
                                      "lower_one_sided": cp_lower_one_sided(k_s, n_s, conf)}
        per_stage[st] = b
    res = {"label": LABEL, "status": status, "problems": probs, "n_registered": len(keys), "starts": len(starts),
           "run_ended": run_ended, "trials": per, "no_record": no_rec, "never_started": never, "n": n,
           "per_stage": per_stage, "stage_key": ".".join(STAGE_KEY), "state_discontinuities": sorted(flagged),
           "flag_for_review": bool(flagged) and H3_DISCONTINUITY_RULE == "fail_solve_and_flag",
           "camera_starts": cam["rows"], "camera_guard_failures": _guard_failures(reg, recs), "camera_leftovers": cam["leftovers"], **({"camera_ends": _end_rows(ends, per)} if ends["words"] is not None else {}), "interruptions": irule["attempts"], "scope": sorted(RESCORE_SCOPE), "out_of_scope": list(OUT_OF_SCOPE)}
    if len(per_stage) == 1:
        only = next(iter(per_stage.values()))
        res.update({q: only[q] for q in ("k_in_scope", "colour_solved", "k1_in_scope")})
        if "interval_in_scope" in only:
            res["interval_in_scope"] = only["interval_in_scope"]
    else:
        res["pooled"] = POOLED_NOTE
    return res


# ======================================================================================== comparison (both verdicts)
TOL = 1e-9


def compare(primary: dict, rs: dict, conf: float = CONF) -> dict:
    """Field-by-field comparison of the primary verdict (g6_exec.run_verdict output, which must carry per-trial
    failure_ids) with this re-score. Combined status: the primary's INVALID / RERUN_REQUIRED stands; otherwise any
    disagreement -> RERUN_REQUIRED; otherwise the primary status."""
    dis, notes, compared = [], [], []
    pa = primary.get("aggregate") or {}
    pst, qst = pa.get("status"), rs.get("status")

    def check(name, a, b, ok=None):
        compared.append(name)
        if not (ok if ok is not None else a == b):
            dis.append(f"{name}: primary {a!r} != re-score {b!r}")

    if pst in ("INVALID", "RERUN_REQUIRED"):
        if qst != "INVALID":
            notes.append("primary run-level status "
                         f"{pst}; the re-scorer found no run-level cause (its checks are a subset): the run stays {pst}")
        return {"combined_status": pst, "agree": qst == "INVALID", "disagreements": [], "notes": notes,
                "compared": ["status"], "primary_status": pst, "rescore_status": qst}
    if qst == "INVALID":
        dis.append(f"status: re-scorer INVALID ({'; '.join(rs.get('problems', [])[:5])}), primary {pst}")
        return {"combined_status": "RERUN_REQUIRED", "agree": False, "disagreements": dis, "notes": notes,
                "compared": ["status"], "primary_status": pst, "rescore_status": qst}
    check("status", pst, qst)
    check("n_registered", pa.get("n_registered"), rs.get("n_registered"))
    check("run_ended", pa.get("run_ended"), rs.get("run_ended"))
    if primary.get("interruptions") is not None or rs.get("interruptions") is not None:       # draft v3.1
        check("interruptions", sorted([str(x.get("tid")), x.get("attempt"), x.get("cause"), x.get("decision")] for x in (
            primary.get("interruptions") or {}).get("attempts") or []), rs.get("interruptions"))
    if primary.get("camera_starts") is not None or rs.get("camera_starts") is not None:       # draft v3.1 §3.2
        check("camera_starts", {t: [v["outcome"], v["reason"], v["reading"]] for t, v in ((primary.get("camera_starts") or {}).get("solves") or {}).items()},
              rs.get("camera_starts"))
        check("camera_guard_failures", (primary.get("camera_starts") or {}).get("guard_failures"), rs.get("camera_guard_failures"))
        check("camera_leftovers", (primary.get("camera_starts") or {}).get("leftovers"), rs.get("camera_leftovers"))
    if primary.get("camera_ends") is not None or rs.get("camera_ends") is not None:           # the reading at the end, beside the verdict: a difference is noted and changes no status
        a, b = primary.get("camera_ends") or {}, rs.get("camera_ends") or {}
        for what, p, q in (("words", {t: [v["word"], v["reading"]] for t, v in (a.get("solves") or {}).items()}, b.get("solves")), ("void readings", sorted(a.get("void") or {}), sorted(b.get("void") or {})),
                           ("seen as solved but not solved", a.get("seen_solved_but_not_solved"), b.get("seen_solved_but_not_solved")), ("how it counts", a.get("rule"), b.get("rule"))):
            if p != q:
                notes.append(f"READING AT THE END: the two scorers disagree on {what}: primary {p!r}, re-score {q!r}. No status changes; do not use these readings")
    check("no_record", sorted(pa.get("no_record") or []), sorted(rs.get("no_record") or []))
    check("never_started", sorted(pa.get("never_started") or []), sorted(rs.get("never_started") or []))
    # G-28 (c) (P-202): both scorers flag the same trials for a cube-state discontinuity
    check("state_discontinuities", sorted(str(r.get("tid")) for r in (primary.get("state_discontinuities") or {}).get(
        "trials") or []), sorted(rs.get("state_discontinuities") or []))
    pt, qt = primary.get("trials") or {}, rs.get("trials") or {}
    check("trial ids", sorted(pt), sorted(qt))
    k_exp, failed = 0, []
    for tid in sorted(set(pt) & set(qt)):
        p, q = pt[tid], qt[tid]
        if q.get("status") != "RECORD":
            check(f"{tid}.status", p.get("status"), q.get("status"))
            continue
        if "failure_ids" not in p:
            dis.append(f"{tid}: primary verdict carries no failure_ids (cannot compare)")
            continue
        pid = set(p["failure_ids"])
        check(f"{tid}.pass_consistent", p.get("pass"), not pid, ok=bool(p.get("pass")) == (not pid))
        check(f"{tid}.failure_ids_in_scope", sorted(pid & RESCORE_SCOPE), q.get("failure_ids"))
        outside = sorted(pid - RESCORE_SCOPE)
        if outside and q.get("pass_in_scope"):
            notes.append(f"{tid}: primary FAIL only on criteria outside the re-scorer's scope {outside}")
        if q.get("pass_in_scope") and not outside:
            k_exp += 1
        else:
            failed.append(tid)
        check(f"{tid}.colour_solved", p.get("colour_solved"), q.get("colour_solved"))
    counted = list(rs.get("no_record") or []) + (list(rs.get("never_started") or []) if rs.get("run_ended") else [])
    n = rs.get("n")
    check("n_started", pa.get("n_started"), n)
    check("failed_tids", sorted(pa.get("failed_tids") or []), sorted(failed + counted))
    # review IR-3: k/N, intervals and colour-solved counts per stage; never pooled across stages
    pps, qps = pa.get("per_stage") or {}, rs.get("per_stage") or {}
    check("stages", sorted(pps), sorted(qps))
    ok_t = {tid for tid in set(pt) & set(qt) if (qt[tid].get("status") == "RECORD" and tid not in failed)}

    def rate(prefix, ss, k_s, n_s, want, name="solve_success"):
        if not want:                                  # INCOMPLETE / no trial: no rate may be reported (IR-8)
            check(f"{prefix}{name}.absent", ss is None, True)
            return
        lo, hi = cp_two_sided(k_s, n_s, conf)
        lb = cp_lower_one_sided(k_s, n_s, conf)
        c = int(conf * 100)
        if not isinstance(ss, dict):
            dis.append(f"{prefix}{name}: missing in the primary")
            return
        pp = ss.get(f"cp{c}_two_sided") or [None, None]
        check(f"{prefix}{name}.point", ss.get("point"), k_s / n_s,
              ok=_num(ss.get("point")) and abs(ss["point"] - k_s / n_s) <= TOL)
        check(f"{prefix}{name}.two_sided", pp, [lo, hi],
              ok=all(_num(a) for a in pp) and abs(pp[0] - lo) <= TOL and abs(pp[1] - hi) <= TOL)
        pl = ss.get(f"lower_one_sided_{c}")
        check(f"{prefix}{name}.lower_one_sided", pl, lb, ok=_num(pl) and abs(pl - lb) <= TOL)

    for st in sorted(set(pps) & set(qps)):
        P, Q = pps[st] or {}, qps[st] or {}
        k_s = sum(1 for tid in ok_t if qt[tid].get("stage") == st)
        check(f"[{st}].status", P.get("status"), Q.get("status"))
        check(f"[{st}].n_started", P.get("n_started"), Q.get("n"))
        check(f"[{st}].k_success", P.get("k_success"), k_s)
        check(f"[{st}].colour_solved", (P.get("recolouring") or {}).get("colour_solved"), Q.get("colour_solved"))
        rate(f"[{st}].", P.get("solve_success"), k_s, Q.get("n"), Q.get("status") == "REPORTED" and bool(Q.get("n")))
        O = P.get("over_started") or {}
        check(f"[{st}].over_started", (O.get("k"), O.get("started"), O.get("not_started")), (k_s, Q.get("started"), sum(
            1 for v in qt.values() if v.get("stage") == st and v.get("status") == "NOT_STARTED")))
        first = sorted(tid for tid in ok_t if qt[tid].get("stage") == st and qt[tid].get("attempts") == 1)       # draft v3.1 §5.2
        F1 = P.get("first_attempt") or {}
        check(f"[{st}].k1", (F1.get("k1"), F1.get("of"), sorted(F1.get("tids") or [])), (len(first), Q.get("n"), first))
        rate(f"[{st}].", F1.get("interval"), len(first), Q.get("n"), Q.get("status") == "REPORTED" and bool(Q.get("n")), "first_attempt.interval")
    if len(qps) == 1:                                 # one stage: the run-level fields are that stage's
        check("k_success", pa.get("k_success"), k_exp)
        check("colour_solved", (pa.get("recolouring") or {}).get("colour_solved"), rs.get("colour_solved"))
        rate("", pa.get("solve_success"), k_exp, n, rs.get("status") == "REPORTED" and bool(n))
        for x in ("first_attempt", "over_started"):
            check(f"{x} at run level", pa.get(x), next(iter(pps.values()), {}).get(x))
    else:                                             # several stages: nothing pooled may appear
        check("pooled k/N absent", [x for x in ("k_success", "solve_success", "per_op", "first_attempt", "over_started") if x in pa], [])
    agree = not dis
    return {"combined_status": pst if agree else "RERUN_REQUIRED", "agree": agree, "disagreements": dis,
            "notes": notes, "compared": compared, "primary_status": pst, "rescore_status": qst}


def _with_pose(s: dict, text: str | None) -> dict:
    """N2 (draft v3.1): ``pose`` = {(exp, tid): text} of the solves whose pose log is missing, incomplete or contradicts the
    record (g6_pose_rescore.run_failures, handed in by g6_combined so that this file imports no project code)."""
    if not text:
        return s
    return {**s, "pass_in_scope": False, "failures": list(s["failures"]) + [_F("5.1 pose-log", text)],
            "failure_ids": sorted(set(s["failure_ids"]) | {"5.1 pose-log"})}


def _outside_cause(f: dict) -> bool:
    """Draft v3.1 §5.4 as revised, written again here: do the facts the live runner logged show an outside cause?"""
    if f["python_error"] or f["verdict_was_run"] or not f["seen_by_runner"] or f["exit_signal"] in (3, 4, 5, 6, 7, 8, 11, 31):
        return False
    plan, own = f["planned_peak_gb"], f["own_peak_gb"]
    if plan is not None and own is not None and own / plan > 1.5:
        return False
    free = [x for x in f["free_log_gb"] if x is not None]
    if f["runner_stop"]:
        why = f.get("stop_reason")                    # a stop for time, or without a reason, is never an outside cause
        return why == "memory" and bool(free) and free[-1] < 1.0 or why == "pause" and f["paused_s"] >= 6 * 3600
    minute = f["window"]
    if f["begun"]["boot_id"] != f["now"]["boot_id"] or not f["killed"] or f["exit_signal"] != 9 or not minute or plan is None:
        return False
    before = [x["oom_kill"] for x in minute if x["oom_kill"] is not None]
    last = minute[-1]["free_gb"]
    return (last is not None and last < 2.0 and bool(before) and f["now"]["oom_kill"] > min(before)
            and any(x["own_gb"] is not None for x in minute))


def _interruptions(out: Path, man: dict, reg: dict, registry, begun: list, starts: list, recs: set, keys: set) -> dict:
    """Second implementation of the memory and restart rule, from the files alone: the attempt registry, BEGUN.txt and the evidence
    files beside the run folder. {"problems", "ended", "attempts": sorted [tid, attempt, cause, decision] or None}."""
    if not any(isinstance(d, dict) and (d.get("config") or {}).get("interruption_rule") == "v3.1" for d in (man, reg)):
        return {"problems": [], "ended": False, "attempts": None}
    if registry is None:
        return {"problems": ["interruption rule: no attempt registry given"], "ended": False, "attempts": []}
    p, rows, aid = [], [], (starts[0] if starts else {}).get("attempt_id")
    mine = [x for x in _jsonl(Path(registry), "attempt registry", p) if isinstance(x, dict) and aid and x.get("of_attempt") == aid]
    side = out.with_name(out.name + "_interruptions")
    tries = {k: [b for b in begun if (b.get("exp"), b.get("tid")) == k] for k in keys}
    saw = {(x.get("exp"), x.get("tid"), x.get("attempt")): x for x in mine if x.get("kind") == "run_ended"}
    # the memory file: every hash logged at the end of a solve must be found at its place
    mem = (side / "memory.jsonl").read_bytes().splitlines(keepends=True) if (side / "memory.jsonl").exists() else []
    for x in mine:
        if x.get("kind") in ("run_memory", "run_ended") and x.get("n_lines"):
            if x["n_lines"] > len(mem) or _sha(b"".join(mem[:x["n_lines"]])) != x.get("file_sha256"):
                p.append(f"interruption rule: the memory file is missing or not what was logged when {x.get('tid')} ended")
    proof: dict = {}
    for i, x in enumerate(mine):
        if x.get("kind") != "run_interruption":
            continue
        k, n = (x.get("exp"), x.get("tid")), x.get("attempt")
        try:
            raw = (side / str(x.get("file"))).read_bytes()
            ev = json.loads(raw)
            line = tries[k][n - 1]
            same = [ev["exp"], ev["tid"], ev["attempt"], ev["start"], ev["begun"], ev["of_attempt"]] == [
                k[0], k[1], n, line["start"], line["machine"], aid]
            seen = saw.get((k[0], k[1], n))
            fits = (seen is None and not ev["seen_by_runner"]) or seen is not None and all(
                ev[q] == v for q, v in seen["facts"].items()) and ev["now"] == seen["now"]
            outside = _outside_cause(ev)
            if _sha(raw) != x.get("evidence_sha256") or not same or not fits or not ev["sources"] or (k, n) in proof or n < 1:
                p.append(f"interruption rule: evidence of {k[1]} attempt {n} was altered, doubled or belongs to another attempt")
        except (OSError, ValueError, KeyError, IndexError, TypeError):
            p.append(f"interruption rule: evidence of {k[1]} attempt {n} is missing or unreadable")
            continue
        if outside != (x.get("cause") == "external") or ev["cause"] != x.get("cause"):
            p.append(f"interruption rule: the cause stated for {k[1]} attempt {n} does not follow from its evidence")
        want = "restart" if outside and n == 1 else "failed"
        if x.get("decision") != want:
            p.append(f"interruption rule: the decision for {k[1]} attempt {n} should be {want!r}")
        if len(tries[k]) > n and not any(y.get("kind") == "run_begun" and (y.get("exp"), y.get("tid")) == k for y in mine[i + 1:]):
            p.append(f"interruption rule: evidence of {k[1]} attempt {n} was written after the restart")
        proof[(k, n)] = want
        rows.append([str(k[1]), n, x.get("cause"), x.get("decision")])
    for k, t in tries.items():
        logged: list = []
        for x in mine:
            if (x.get("exp"), x.get("tid")) == k and x.get("kind") == "run_begun":
                logged.append(x.get("start"))
            elif (x.get("exp"), x.get("tid")) == k and x.get("kind") == "run_not_begun":
                logged = logged[:-1] if logged and logged[-1] == x.get("start") else logged + ["?"]
        if logged != [b.get("start") for b in t]:
            p.append(f"interruption rule: attempts of {k[1]} differ between BEGUN.txt and the attempt registry")
        need = len(t) - (1 if k in recs else 0)
        if len(t) > 2 or {n for (q, n) in proof if q == k} != set(range(1, need + 1)):
            p.append(f"interruption rule: {k[1]} has {len(t)} attempts and evidence for {sum(q == k for q, _ in proof)}, "
                     f"{need} needed")
        elif len(t) == 2 and proof[(k, 1)] != "restart":
            p.append(f"interruption rule: {k[1]} was started again without a proven outside cause")
    open_ = keys - recs
    lost = {k for (k, _n), want in proof.items() if want == "failed"}
    return {"problems": p, "ended": bool(open_) and open_ <= lost, "attempts": sorted(rows)}


def _no_evidence(out: Path, reg) -> list[str]:
    """Review B6: names of begun solves with neither a record nor an evidence file, seen from file names only. While there are any,
    nothing of the run is scored."""
    try:
        man = json.loads((out / "MANIFEST.json").read_text(encoding="utf-8"))
        if not any((d.get("config") or {}).get("interruption_rule") == "v3.1" for d in (man, reg) if isinstance(d, dict)):
            return []
        tries: dict = {}
        for x in _jsonl(out / "BEGUN.txt", "BEGUN.txt", []):
            tries[(x.get("exp"), x.get("tid"))] = tries.get((x.get("exp"), x.get("tid")), 0) + 1
    except (OSError, ValueError, AttributeError):
        return []
    side = out.with_name(out.name + "_interruptions")
    return [f"{k[1]} attempt {n}" for k, m in tries.items() for n in range(1, m + 1)
            if not (n == m and (out / str(k[0]) / f"{k[1]}.json").is_file()) and not (side / f"{k[0]}__{k[1]}__attempt{n}.json").is_file()]


def _attempt_counts(b: dict, rec_t: list, per: dict, begun: list, n_s: int, conf: float) -> None:
    """Draft v3.1 §5.2, counted here from BEGUN.txt alone: how often each solve was begun, and the passes on the first attempt."""
    for t in rec_t:
        per[t]["attempts"] = sum(1 for x in begun if x.get("tid") == t)
    b["k1_in_scope"] = sum(1 for t in rec_t if per[t].get("pass_in_scope") and per[t]["attempts"] == 1)
    if b["status"] == "REPORTED" and n_s:
        lo, hi = cp_two_sided(b["k1_in_scope"], n_s, conf)
        b["k1_interval_in_scope"] = {"point": b["k1_in_scope"] / n_s, "two_sided": [lo, hi],
                                     "lower_one_sided": cp_lower_one_sided(b["k1_in_scope"], n_s, conf)}


STAGE_R_FIRST = 10


def _stage_r_stop(keys: list, per: dict, run_stopped) -> list[str]:
    """Draft v3.1 §5.3, second check: a run stopped because its first ten solves failed holds exactly those ten, all begun. Whether each one failed
    is compared solve by solve (``compare``); a pass on a criterion this scorer does not cover is not held against the stop."""
    if run_stopped != RUN_STOP_REASONS[2]:
        return []
    begun = [k[1] for k in keys if per[k[1]]["status"] != "NOT_STARTED"]
    return [] if begun == [k[1] for k in keys[:STAGE_R_FIRST]] and len(keys) > STAGE_R_FIRST else [
        f"stage R stop: recorded, but the solves begun are not the first {STAGE_R_FIRST} of the list ({len(begun)} begun)"]


# ==================================================================================== draft v3.1 §3: the start of a camera solve, second check
def _failed_start(rec: dict) -> list[str]:
    return [_F("5.4 camera-start", f"no tour: {rec['start_failed']}")] if rec.get("start_failed") else []


def _letters(s) -> str:
    """The 54 letters that a cube in state ``s`` shows, in the order of the standard net."""
    return "".join(FACES[i // 9] for i in s)


_STOPS = {**dict.fromkeys(("malformed_g6_record", "malformed_reading", "state_unknown", "fields_differ_from_logged_reading", "cube_read_as_solved"), "planner_refused_reading"), "planner_files_changed": "planner_files_changed",
          "start_after_second_view_not_supported": "second_view_not_supported",
          **dict.fromkeys(("no_solution_within_limit", "no_solution"), "no_solution"), **dict.fromkeys(("malformed_solution", "solution_longer_than_20_turns"), "solution_refused"),
          "solution_does_not_solve_reading": "solution_does_not_solve_reading", "hold_not_covered_by_g4": "hold_not_covered", "no_plan": "no_plan",
          **dict.fromkeys(("plan_turns_differ_from_solution", "plan_check_failed"), "plan_check_failed")}      # own copy; a test compares it with the first check
_KNOWN = r"(request|ask|logged)_[12]\.json|reading\.json|plan_result\.json|plan\.json|START\.json"
_SHOT = r"picture_[12]_([1-9]|1[0-6])\.(png|txt)"


def _first_turn_at(out: Path, k: tuple):
    """(times, state hashes) of the pose log's readings up to the last one before the first turn; None without a pose log."""
    f = out / str(k[0]) / f"{k[1]}.trace.npz"
    if not f.is_file():
        return None
    with np.load(f, allow_pickle=False) as z:
        if "cubepose_t" not in z.files or "cubepose_state_sha256" not in z.files:
            return None
        t, h = [float(v) for v in z["cubepose_t"]], [str(s) for s in z["cubepose_state_sha256"]]
    last = 2 + (len(t) - 2) % 3                          # start readings, then three for each turn, one at the end
    return t[:last], h[:last]


def _camera_attempt(out: Path, d: Path, k: tuple, n: int, trial: dict, rec, log: list, recorded: int | None, whole: list) -> tuple[list[str], list | None]:
    """One attempt, from its files and its lines in the registry (``log``: [(place, line)] in order). Returns (problems, [outcome, reason, reading])."""
    p, files = [], {f.name: f.read_bytes() for f in d.iterdir()} if d.is_dir() else {}
    half = {f for f in files if rec is None and re.fullmatch(rf"\.({_KNOWN}|{_SHOT})\.tmp", f)}      # cut off while writing; only without a record
    if any(f not in half and not re.fullmatch(f"{_KNOWN}|{_SHOT}", f) for f in files):
        p.append("a file that the procedure does not write")
    docs = {f: json.loads(b) for f, b in files.items() if f.endswith(".json") and f not in half}
    # the kept pictures: view by view, in the order of the request, each with the hash the request gives
    kept = {f.rsplit(".", 1)[0]: _sha(b) for f, b in files.items() if re.fullmatch(_SHOT, f)}
    named = {f"picture_{q}_{i}": v["sha256"] for q in (1, 2) for i, v in enumerate((docs.get(f"request_{q}.json") or {}).get("views") or [], 1)}
    if any(named.get(f) != h for f, h in kept.items()) or (set(named) != set(kept) and (rec is not None or "START.json" in files)):
        p.append("the kept pictures are not the ones that were read")
    steps = [x["kind"] for _, x in log]
    while steps[1:2] == ["run_begun"]:
        steps = steps[1:]
    full = ["run_begun", "camera_reading", "camera_start"]
    broke = isinstance(rec, dict) and bool(rec.get("harness_exception"))
    if steps != full[:len(steps)] or (rec is not None and not broke and steps != full):
        p.append(f"steps in the registry are {steps}, not {full}")
    if recorded is not None and any(i > recorded for i, _ in log):
        p.append("read or planned after its record")
    for _, x in log:
        f = {"camera_reading": "reading.json", "camera_start": "START.json"}.get(x["kind"])
        if f and (x.get("file") != f"{d.name}/{f}" or _sha(files.get(f, b"")) != x.get("sha256")):
            p.append(f"{f} is missing or not the one that was logged")
    if "camera_start" not in steps:
        if "START.json" in files and rec is not None:
            p.append("a start that nobody logged")
        return p, None
    s, r = docs["START.json"], docs["reading.json"]
    if any(f.endswith(".txt") for f in files) and s["stand_in"] is not True:
        p.append("a picture that is no picture file")
    asked = [docs[f] for f in sorted(files) if f.startswith("request_")]
    seen = [v["sha256"] for q in asked for v in q["views"]]
    whole.append((tuple(seen), k))
    if s["requests"] != [_sha(files[f]) for f in sorted(files) if f.startswith("request_")] or not asked or len(asked) > 2 or len(s["moments"]) != len(asked):
        p.append("requests, views and moments do not fit together")
    if not seen or r["pictures"] != seen or s["pictures"] != seen or any(q["ticket"] != s["ticket"] for q in asked):
        p.append("the reading does not belong to its pictures")
    secret = [json.dumps(v, separators=(",", ":")) for v in trial["scramble"]["cubie"].values()] + [json.dumps(trial["scramble"].get("moves") or "\0")]
    if any(w.encode() in files[f] for w in secret for f in files if f.startswith("request_")):
        p.append("the request holds the scramble")
    if any(m["state_before"] != m["state_after"] for m in s["moments"]):
        p.append("the simulation went on during the reading")
    if (s["exp"], s["tid"], s["attempt"]) != (*k, n) or s["reading_sha256"] != _sha(files["reading.json"]):
        p.append("the start names another solve or another reading")
    for q, f in (("plan_result_sha256", "plan_result.json"), ("plan_sha256", "plan.json")):
        if (s[q] is not None) != (f in files) or (f in files and _sha(files[f]) != s[q]):
            p.append(f"{f} is missing or not the one the start names")
    # what must follow from the reading, worked out again
    f = r["fields"]
    cube = cubie_state(f["camera_observed_state"]) if f["camera_observed_state"] is not None else None
    pr, plan = docs.get("plan_result.json"), docs.get("plan.json")
    sol = (((pr or {}).get("result") or {}).get("solver") or {}).get("solution") or None
    turns = [str(o.get("move")) for o in (plan or {}).get("ops") or [] if o.get("op") == "turn"]
    if f["camera_status"] != "KNOWN" or f["camera_observed_state"] is None:
        want = "start_not_read"
    elif cube is None or _letters(cube) != f["camera_facelets_g6"]:
        want = "start_reading_illegal"
    elif cube == IDENTITY:                               # this check is about the start; at the end of a solve a solved cube is the success
        want = "start_read_as_solved"
    elif pr and pr["result"].get("action") != "PLAN":
        want = _STOPS.get(str(pr["result"].get("reason") or "").partition(":")[0].strip(), "planner_stop_not_known")
    elif pr and (pr["result"].get("plan") or {}).get("hold", "c1") != "c1":
        want = "hold_not_covered"
    elif sol is None:
        want = "no_solution"
    elif parse_moves(sol) is None or apply(cube, parse_moves(sol)) != IDENTITY:
        want = "solution_does_not_solve_reading"
    elif plan is None:
        want = "no_plan"
    elif plan.get("fail") is not None or not plan.get("ops"):
        want = "plan_not_compiled"
    elif turns != sol.split() or (plan.get("meta") or {}).get("moves") != sol:
        want = "plan_does_not_match_solution"
    elif (plan.get("g6") or {}).get("status") != "COMPILED":
        want = "plan_not_compiled"
    else:
        want = None
    if want in ("start_not_read", "start_reading_illegal", "start_read_as_solved") and (pr or plan):
        p.append("planned without a readable state")
    if pr and pr["reading_sha256"] != s["reading_sha256"] or plan and plan.get("made_from") != {"reading_sha256": s["reading_sha256"],
                                                                                             "plan_result_sha256": s["plan_result_sha256"]}:
        p.append("the plan does not come from this reading")
    before = d.with_name(d.name[:-len(str(n))] + str(n - 1)) / "reading.json"
    other = False
    if n > 1 and before.is_file():                       # both readings of a solve that began twice, side by side
        old = json.loads(before.read_bytes())["fields"]
        other = old["camera_status"] != f["camera_status"] or old["camera_observed_state"] != f["camera_observed_state"]
        if other and s["outcome"] != "FAILED":
            p.append("run although the second reading shows another cube than the first")
    changed = s["reason"] == "reading_changed_after_restart" and want is None and other
    if s["solution"] != sol or not changed and (s["reason"], s["outcome"]) != (want, "RUN" if want is None else "FAILED") or changed and s["outcome"] != "FAILED":
        p.append(f"the start says {s['outcome']} / {s['reason']}, the reading gives {want}")
    turns_log = _first_turn_at(out, k) if isinstance(rec, dict) and not broke and s["outcome"] == "RUN" else None
    if turns_log is not None:                            # review L4: the views lie in this tour, before its first turn
        t, h = turns_log
        first = s["moments"][0]
        if any(m["time"] > t[-1] or m["steps"] != round(m["time"] / 0.0005) for m in s["moments"]) or (first["time"], first["state_before"]) not in list(zip(t, h))[:2]:
            p.append("a view lies after the first turn, or does not belong to this tour")
    if isinstance(rec, dict) and not broke:
        g = rec.get("g6") or {}
        c = g.get("camera") or {}
        if (g.get("solution"), g.get("plan_sha256"), g.get("plan_spec_sha256")) != (s["solution"], s["plan_sha256"], s["plan_result_sha256"]) or (
                c.get("attempt"), c.get("start_sha256"), c.get("reading_sha256"), c.get("read_state")) != (
                n, _sha(files["START.json"]), s["reading_sha256"], f["camera_observed_state"]) or c.get("stand_in") is not s["stand_in"]:
            p.append("the record names another start")
        if (rec.get("start_failed") or None) != (s["reason"] if s["outcome"] == "FAILED" else None):
            p.append("the record and the start disagree")
        ops = [o["op"] + (f":{o['move']}" if o["op"] == "turn" else "") for o in (plan or {}).get("ops") or []]
        if rec.get("ops") != ops if s["outcome"] == "RUN" else bool(rec.get("ops") or rec.get("phases") or rec.get("turn_logs")):
            p.append("the tour is not the one that was planned")
    return p, [s["outcome"], s["reason"], "none" if f["camera_observed_state"] is None else "right" if cube == cubie_state(trial["scramble"]["cubie"]) else "wrong"]


def _camera(out: Path, reg: dict, man: dict, registry, begun: list, starts: list, recs: dict, byk: dict) -> dict:
    """Own reading of the files of every camera start: {"problems", "rows": {tid: [outcome, reason, reading]} or None, "leftovers": half-written files}."""
    side, on = out.with_name(out.name + "_camera"), reg.get("start_source") == "camera"
    p, rows, whole, aid = [], {}, [], (starts[0] if starts else {}).get("attempt_id")
    if man.get("start_source") != reg.get("start_source"):
        p.append("camera start: manifest and registered list have different routes")
    lines = [x for x in _jsonl(Path(registry), "attempt registry", []) if isinstance(x, dict)] if registry is not None else []
    mine = [(i, x) for i, x in enumerate(lines) if aid and x.get("of_attempt") == aid and x.get("kind") in (
        "run_begun", "camera_reading", "camera_start", "run_record", "r10_record")]
    if not on:
        return {"problems": p + (["camera start: found for a list of compiled plans"] if side.exists() or any("camera" in x["kind"] for _, x in mine) else []), "rows": None, "leftovers": None}
    names = set()
    for k, t in byk.items():
        m = sum(1 for b in begun if (b.get("exp"), b.get("tid")) == k)
        for n in range(1, m + 1):
            d = side / f"{k[0]}__{k[1]}__attempt{n}"
            names.add(d.name)
            rec = recs.get(k) if n == m else None
            log = [(i, x) for i, x in mine if (x.get("exp"), x.get("tid"), x.get("attempt")) == (*k, n)]
            done = [i for i, x in mine if x["kind"].endswith("record") and (x.get("exp"), x.get("tid")) == k]
            try:
                q, row = _camera_attempt(out, d, k, n, t, rec, log, done[0] if done and rec is not None else None, whole)
            except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError) as e:
                q, row = [f"cannot be read ({type(e).__name__}: {e})"], None
            p += [f"camera start: {k[1]} attempt {n}: {x}" for x in q]
            if row is not None and rec is not None and not rec.get("harness_exception"):
                rows[k[1]] = row
    if side.is_dir():
        p += [f"camera start: {x.name} belongs to no begun solve" for x in side.iterdir() if x.name not in names]
    p += [f"camera start: a line for {x.get('tid')} attempt {x.get('attempt')}, which was never begun" for _, x in mine if "camera" in x["kind"]
          and f"{x.get('exp')}__{x.get('tid')}__attempt{x.get('attempt')}" not in names]
    p += [f"camera start: {a[1][1]} and {b[1][1]} were read from the same pictures" for i, a in enumerate(whole) for b in whole[i + 1:] if a[0] == b[0] and a[1] != b[1]]
    left = sorted(f"{f.parent.name}/{f.name}" for f in side.glob("*/.*.tmp")) if side.is_dir() else []
    return {"problems": p, "rows": rows, "leftovers": left}


# ---- the planner's data files, own copy of the values and own reading of the files ---------------------------------------------------------------
_DATA_ROOT = Path(__file__).resolve().parents[2]
_DATA = {
    "experiments/D22_face_reach/results/reach.json": "dbb0487d56293899778700a963515e0a15bd6591f927ac128ffe783cd8efdcb2",
    "experiments/D22_face_reach/results/graph.json": "444b7c53b46f11bdd38562b902496decd11086d8fd470b47480a88e400492e28",
    "experiments/D28_g4_planner/results/coverage_coax_L6.json": "65149d0ba7a2594be9cb33ca546addc025dfa440087be6dfc9ebd3e4e7c18bed"}


def _planner_data(reg: dict, man: dict) -> list[str]:
    p, code = [], man.get("g6_code_sha256") if isinstance(man.get("g6_code_sha256"), dict) else {}
    for f, sha in _DATA.items():
        try:
            now = _sha((_DATA_ROOT / f).read_bytes().replace(b"\r\n", b"\n"))
        except OSError:
            now = None
        if now != sha or code.get(f, sha) != sha:
            p.append(f"planner data file {f}: another one than planned with")
    a, b = reg.get("planner_data_sha256"), man.get("planner_data_sha256")
    if a != b or a != _DATA and not (a is None and reg.get("start_source") == "camera"):
        p.append("planner data: list or manifest does not name the pinned files")
    return p


def _guard_failures(reg: dict, recs: dict) -> dict | None:
    """Solves that the guarded process of the camera route ended, with its kind of failure. Own reading of the stored error."""
    if reg.get("start_source") != "camera":
        return None
    out, begin, kinds = {}, "GuardFailed: guarded process: ", {"refused", "barrier", "time", "memory", "program", "reply", "input", "not_available"}
    for (_, tid), rec in recs.items():
        for line in str(rec.get("harness_exception") or "").split("\n"):
            module, found, rest = line.partition(begin)
            if found and re.fullmatch(r"([A-Za-z0-9_]+\.)*", module):
                kind = rest.split(":")[0]
                out[tid] = kind if kind in kinds else "not_known"
                break
    return out


# ==================================================================================== the reading at the end of a camera solve, second check
# Written from the page G6_END_READING_2026-12-26.md, not from g6_camera_end.py; no code is shared.
_END_NAMES = r"request_[12]\.json|reading\.json|END\.json|" + _SHOT


def _end_attempt(out: Path, d: Path, k: tuple, n: int, trial: dict, rec: dict, said: dict) -> list[str]:
    """One recorded solve: its block in the record (``said``) against the files."""
    if sorted(said) != ["end_sha256", "error", "kept", "read_state", "reading_sha256", "stand_in", "views", "word"]:
        return ["the record's words about the end have another form"]
    files = {f.name: f.read_bytes() for f in d.iterdir()} if d.is_dir() else {}
    p: list = []
    if said["kept"] is not True:
        if (said["word"], said["end_sha256"], said["reading_sha256"], said["read_state"]) != ("NOT_READ", None, None, None):
            p.append("something was seen, but nothing kept")
        if "END.json" in files or files and said["views"] == 0:
            p.append("files that the record knows nothing of")
        return p
    if "END.json" not in files:
        return ["no END.json"]
    end = json.loads(files["END.json"])
    if _sha(files["END.json"]) != said["end_sha256"]:
        p.append("another END.json than the record's")
    if (end["exp"], end["tid"], end["attempt"]) != (*k, n) or end["schema"] != "g6-camera-end-v1" or len(end) != 12:
        p.append("END.json is not of this attempt")
    if (end["word"], end["reading_sha256"], end["error"], end["stand_in"], len(end["requests"])) != (said["word"], said["reading_sha256"], said["error"], said["stand_in"], said["views"]):
        p.append("record and END.json say different things")
    if any(not re.fullmatch(rf"{_END_NAMES}|\.({_END_NAMES})\.tmp", f) for f in files):
        p.append("a file that the procedure does not write at the end")
    order = sorted(f for f in files if re.fullmatch(r"request_[12]\.json", f))
    asked = [json.loads(files[f]) for f in order]
    if [_sha(files[f]) for f in order] != end["requests"]:
        p.append("the requests at the end are not the ones named")
    shown = {f"picture_{i}_{q}": v["sha256"] for i, r in enumerate(asked, 1) for q, v in enumerate(r["views"], 1)}
    kept = {f.partition(".")[0]: _sha(files[f]) for f in files if re.fullmatch(_SHOT, f)}
    if any(shown.get(f) != h for f, h in kept.items()) or end["error"] is None and set(shown) != set(kept) or not end["stand_in"] and any(f.endswith(".txt") for f in files):
        p.append("the pictures of the end are not the ones named")
    if any(sorted(r) != ["calibration_sha256", "robot_belief", "robot_joints", "ticket", "views"] or any(sorted(v) != ["camera", "sha256", "view"] for v in r["views"]) for r in asked):
        p.append("the request at the end has another form than a request at the start")
    if any(r["ticket"] != end["ticket"] for r in asked):
        p.append("two tickets at the end")
    secret = [json.dumps(v, separators=(",", ":")) for v in trial["scramble"]["cubie"].values()] + [json.dumps(trial["scramble"].get("moves") or "\0")]
    if any(w.encode() in files[f] for w in secret for f in order):
        p.append("the request at the end holds the scramble")
    r = json.loads(files["reading.json"]) if "reading.json" in files else None
    if (_sha(files["reading.json"]) if r else None) != end["reading_sha256"]:
        p.append("the reading at the end is not the one named")
    if r and (r["pictures"] != end["pictures"] or r["pictures"] != list(shown.values())):
        p.append("the reading at the end does not belong to its pictures")
    # the word, worked out again
    want, seen = "NOT_READ", None
    if r:
        seen = r["fields"]["camera_observed_state"]
        cube = cubie_state(seen) if seen is not None else None
        if r["fields"]["camera_status"] == "KNOWN" and seen is not None:
            want = "ILLEGAL" if cube is None or _letters(cube) != r["fields"]["camera_facelets_g6"] else "SEEN_SOLVED" if cube == IDENTITY else "SEEN_NOT_SOLVED"
    if end["word"] != want or r and end["error"] is not None or not r and end["error"] is None:
        p.append(f"END.json says {end['word']}, the reading gives {want}")
    if said["read_state"] != seen:
        p.append("the record names a state that was not read")
    # when the cameras looked
    if len(end["moments"]) > len(order) or r and len(end["moments"]) != len(order):
        p.append("looks and moments at the end do not fit together")
    if any(m["state_before"] != m["state_after"] for m in end["moments"]):
        p.append("the simulation went on during the reading at the end")
    if any(abs(m["steps"] * 0.0005 - m["time"]) > 0.00025 for m in end["moments"]):
        p.append("steps and time at the end are not those of one simulation")
    if any([v["view"] for v in r["views"]] != [i] * len(r["views"]) for i, r in enumerate(asked, 1)):
        p.append("the views at the end are not numbered as they were taken")
    if seen is not None and not all(isinstance(a, int) for part in seen.values() for a in part):
        p.append("the state read at the end holds something else than whole numbers")
    last = _last_pose(out, k) if not rec.get("harness_exception") else None
    if end["moments"] and last is not None:
        looks = [m["time"] for m in end["moments"]]
        if last[1] != end["moments"][0]["state_before"] or min(looks) < last[0]:
            p.append("the end was not read in the last state of this tour")
        if looks[0] - last[0] > 60:
            p.append("more than a minute between the tour and the look at its end")
    begin = out.with_name(out.name + "_camera") / d.name / "START.json"
    if begin.is_file() and end["moments"] and end["pictures"]:
        s = json.loads(begin.read_bytes())
        old = [m["state_before"] for m in s["moments"]]
        if any(h in s["pictures"] and m["state_before"] not in old for i, m in enumerate(end["moments"], 1) for f, h in shown.items() if f.startswith(f"picture_{i}_")):
            p.append("the end shows the pictures of the start")
    return p


def _last_pose(out: Path, k: tuple):
    """(time, state) of the last reading of the pose log, or None."""
    log = out / str(k[0]) / f"{k[1]}.trace.npz"
    if not log.is_file():
        return None
    with np.load(log, allow_pickle=False) as z:
        return (float(z["cubepose_t"][-1]), str(z["cubepose_state_sha256"][-1])) if {"cubepose_t", "cubepose_state_sha256"} <= set(z.files) else None


def _camera_ends(out: Path, reg: dict, man: dict, begun: list, recs: dict, byk: dict) -> dict:
    """{"problems": what makes the run INVALID, "words": {tid: word} or None, "void": {tid: [reason]}, "other": [text]}. A faulty reading at the end is void, no more; only a fault that touches the tour's own evidence is a problem of
    the run. None: this run does not read at the end, by its records, its folder and the pinned files of its manifest: as every run from before this was built."""
    side = out.with_name(out.name + "_camera_end")
    speaks = {k for k, r in recs.items() if "camera_end" in (r.get("g6") or {})}
    code = man.get("g6_code_sha256")
    ought = reg.get("start_source") == "camera" and isinstance(code, dict) and any(f.endswith("/g6_camera_end.py") for f in code)
    if not speaks and not side.exists() and not ought:
        return {"problems": [], "words": None, "void": {}, "other": []}
    if reg.get("start_source") != "camera":
        return {"problems": ["end of a solve: read by cameras in a list of compiled plans"], "words": None, "void": {}, "other": []}
    p, words, void, other, names, tickets = [], {}, {}, [], set(), {}
    for k, t in byk.items():
        m = sum(1 for b in begun if (b.get("exp"), b.get("tid")) == k)
        for n in range(1, m + 1):
            d, rec = side / f"{k[0]}__{k[1]}__attempt{n}", recs.get(k) if n == m else None
            names.add(d.name)
            broke, q = bool(rec and rec.get("harness_exception")), []
            try:
                if rec is None:
                    if d.is_dir() and any(not re.fullmatch(rf"\.?({_END_NAMES})(\.tmp)?", f.name) for f in d.iterdir()):
                        other.append(f"{d.name}: left over, with a file that is not of the procedure")
                elif k not in speaks:
                    q = [] if broke and not d.exists() else ["the record is silent about the end"]
                else:
                    q = _end_attempt(out, d, k, n, t, rec, rec["g6"]["camera_end"])
                    if not broke and (d / "END.json").is_file():
                        looks, last = json.loads((d / "END.json").read_bytes())["moments"], _last_pose(out, k)
                        if any(x["state_before"] != x["state_after"] for x in looks) and (last is None or last[1] != looks[0]["state_before"]):
                            p.append(f"end of {k[1]} attempt {n}: the simulation went on during the reading, and the tour's last state was not yet written")
            except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError) as e:
                q = [f"cannot be read ({type(e).__name__}: {e})"]
            for f in (out.with_name(out.name + "_camera") / d.name / "START.json", d / "END.json"):
                if f.is_file():
                    found = re.search(rb'"ticket":"([^"]*)"', f.read_bytes())
                    if tickets.setdefault(found.group(1) if found else b"", f) != f and f.name == "END.json":
                        q.append("the same ticket stands in two files")
            if q:
                void.setdefault(k[1], []).extend(q)
            if rec is not None and not broke:
                words[k[1]] = "NOT_READ" if q else (rec["g6"].get("camera_end") or {}).get("word")
    if side.is_dir():
        other += [f"{x.name} belongs to no begun solve" for x in side.iterdir() if x.name not in names]
    return {"problems": p, "words": words, "void": void, "other": other}


def _end_rows(ends: dict, per: dict) -> dict:
    """Beside the score, never in it. Truth is this scorer's own finding on the colours."""
    rows = {}
    for tid, w in ends["words"].items():
        solved = bool(per[tid].get("colour_solved"))
        rows[tid] = [w, {"SEEN_SOLVED": "right" if solved else "WRONG", "SEEN_NOT_SOLVED": "WRONG" if solved else "right"}.get(w, "not read")]
    bad = sorted(t for t, (w, r) in rows.items() if (w, r) == ("SEEN_SOLVED", "WRONG"))
    return {"solves": rows, "seen_solved_but_not_solved": bad, "void": ends["void"], "other": ends["other"], "rule": "reported beside the verdict",
            "statement": f"Cameras at the end, second scorer (reported beside; how it counts is open): {rows}. Seen as solved but not solved: {bad or 'none'}. {len(ends['void'])} readings at the end are void: {ends['void'] or 'none'}."}
