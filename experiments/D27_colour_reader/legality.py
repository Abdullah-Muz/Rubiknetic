"""D27 cube legality and constrained state resolution (written in-house; no GPL code copied).

A state is described cubie by cubie: every corner and edge SLOT holds one cubie (identified by its home position, i.e.
its colour set) at one of the integer rotations that carry the cubie's home position to the slot. Centres are fixed
(face turns never move them, and the core's orientation in arm A's grip is the nominal layout).

Legality (the cube group's invariants for reachable states):
  * every cubie exactly once (so every colour appears nine times);
  * corner twist sum = 0 (mod 3): twist = index, in the slot's right-handed cyclic order of normals starting with the
    slot's U/D normal, of the normal that now shows the cubie's U/D colour;
  * edge flip sum = 0 (mod 2): an edge's reference colour is its U/D colour, else its F/B colour; a slot's reference
    normal likewise; flip = 0 iff the cubie's reference colour is on the slot's reference normal;
  * corner permutation parity = edge permutation parity.
`selftest.py` checks these definitions against the project's oracle (`rubiknetic.cube_logic`) on random scrambles.

`resolve(cost)` finds the lowest-cost legal state for a (54, 6) cost table (cost of facelet i showing colour k), for
corners and edges separately and per permutation parity: Murty's k-best linear assignments (scipy's Hungarian solver)
on the cheapest-orientation costs give a lower bound in non-decreasing order; each permutation is completed by an exact
orientation dynamic programme (twist sum 0 mod 3, flip sum 0 mod 2); enumeration stops when the bound passes the best
found. The two kinds are then joined with equal parity. Exact unless the enumeration cap is hit (flagged).
"""
from __future__ import annotations

import itertools

import numpy as np
from scipy.optimize import linear_sum_assignment

from common import FACE_NORMAL, FACELET_INDEX, FACES, NORMAL_FACE

COL = {f: i for i, f in enumerate(FACES)}


def _rotations() -> list[np.ndarray]:
    out = []
    for perm in itertools.permutations(range(3)):
        for signs in itertools.product((1, -1), repeat=3):
            R = np.zeros((3, 3), int)
            for i, (j, s) in enumerate(zip(perm, signs)):
                R[i, j] = s
            if round(np.linalg.det(R)) == 1:
                out.append(R)
    assert len(out) == 24
    return out


ROTS = _rotations()
POS = [(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1)]
CORNERS = [p for p in POS if np.count_nonzero(p) == 3]
EDGES = [p for p in POS if np.count_nonzero(p) == 2]


def _normals(p) -> list[np.ndarray]:
    return [np.eye(3, dtype=int)[a] * p[a] for a in range(3) if p[a] != 0]


def _ordered_corner_normals(p) -> list[np.ndarray]:
    """The slot's three normals: U/D normal first, then the right-handed cyclic order."""
    nz = np.array([0, 0, p[2]])
    others = [n for n in _normals(p) if n[2] == 0]
    a, b = others
    if round(np.linalg.det(np.column_stack([nz, a, b]))) != 1:
        a, b = b, a
    return [nz, a, b]


def _edge_ref(p) -> np.ndarray:
    for axis in (2, 1, 0):                         # U/D first, then F/B (y), then (never for a legal edge) R/L
        if p[axis] != 0:
            return np.eye(3, dtype=int)[axis] * p[axis]
    raise ValueError(p)


class Kind:
    """Options for one cubie kind (corners or edges): option[s][c] = list of (rotation, facelet idx, colour idx)."""

    def __init__(self, slots):
        self.slots = slots
        self.n = len(slots)
        self.options = []
        for s in slots:
            row = []
            for c in slots:                       # cubies are identified by their home slot
                opts = []
                for R in ROTS:
                    if tuple(R @ np.array(c)) != tuple(s):
                        continue
                    fac, colr = [], []
                    for n in _normals(s):
                        fac.append(FACELET_INDEX[(NORMAL_FACE[tuple(n)], tuple(s))])
                        colr.append(COL[NORMAL_FACE[tuple(R.T @ n)]])
                    opts.append((R, np.array(fac), np.array(colr)))
                row.append(opts)
            self.options.append(row)
        self.n_orient = len(self.options[0][0])

    def option_costs(self, cost: np.ndarray) -> np.ndarray:
        """(slot, cubie, orientation) -> summed facelet cost."""
        out = np.zeros((self.n, self.n, self.n_orient))
        for s in range(self.n):
            for c in range(self.n):
                for o, (_, fac, colr) in enumerate(self.options[s][c]):
                    out[s, c, o] = cost[fac, colr].sum()
        return out

    def orientation(self, s: int, c: int, o: int) -> int:
        R = self.options[s][c][o][0]
        cub = self.slots[c]
        slot = self.slots[s]
        if self.n_orient == 3:
            ud = R @ np.array([0, 0, cub[2]])
            return next(k for k, n in enumerate(_ordered_corner_normals(slot)) if np.array_equal(n, ud))
        return 0 if np.array_equal(R @ _edge_ref(cub), _edge_ref(slot)) else 1


CK, EK = Kind(CORNERS), Kind(EDGES)


def parity(perm) -> int:
    perm = list(perm)
    seen, par = [False] * len(perm), 0
    for i in range(len(perm)):
        if seen[i]:
            continue
        j, L = i, 0
        while not seen[j]:
            seen[j] = True
            j = perm[j]
            L += 1
        par += L - 1
    return par % 2


def state_facelets(corner, edge, centres=True) -> list[str]:
    """Facelet colours (common.FACELETS order) of a state given as (perm, orient-option index) per kind."""
    out = [None] * 54
    for kind, (perm, ori) in ((CK, corner), (EK, edge)):
        for s in range(kind.n):
            _, fac, colr = kind.options[s][perm[s]][ori[s]]
            for f, k in zip(fac, colr):
                out[f] = FACES[k]
    for f in FACES:
        n = FACE_NORMAL[f]
        out[FACELET_INDEX[(f, n)]] = f
    return out


def check(corner, edge) -> dict:
    """Legality invariants of a state (perm, orient-option index per slot)."""
    cp, co = corner
    ep, eo = edge
    tw = sum(CK.orientation(s, cp[s], co[s]) for s in range(8)) % 3
    fl = sum(EK.orientation(s, ep[s], eo[s]) for s in range(12)) % 2
    return {"perm_ok": sorted(cp) == list(range(8)) and sorted(ep) == list(range(12)),
            "twist": tw, "flip": fl, "parity_ok": parity(cp) == parity(ep),
            "legal": sorted(cp) == list(range(8)) and sorted(ep) == list(range(12)) and tw == 0 and fl == 0
            and parity(cp) == parity(ep)}


def from_facelets(colours: list[str]):
    """Facelet colours -> (corner, edge) cubie description, or None if a slot's colours fit no cubie."""
    res = []
    for kind in (CK, EK):
        perm, ori = [], []
        for s in range(kind.n):
            hit = None
            for c in range(kind.n):
                for o, (_, fac, colr) in enumerate(kind.options[s][c]):
                    if all(colours[f] == FACES[k] for f, k in zip(fac, colr)):
                        hit = (c, o)
            if hit is None:
                return None
            perm.append(hit[0])
            ori.append(hit[1])
        res.append((perm, ori))
    return tuple(res)


BIG = 1e9


def _lsap(A):
    r, c = linear_sum_assignment(A)
    cost = float(A[r, c].sum())
    return (cost, list(c)) if cost < BIG / 2 else (np.inf, None)


def kbest(A: np.ndarray):
    """Murty's k-best linear assignments: yields (cost, perm) in non-decreasing cost order."""
    import heapq
    n = A.shape[0]
    A = np.where(np.isfinite(A), A, BIG)
    c0, p0 = _lsap(A)
    if p0 is None:
        return
    heap = [(c0, 0, p0, (), frozenset())]
    tick = 1
    while heap:
        cost, _, perm, inc, exc = heapq.heappop(heap)
        yield cost, perm
        fixed = list(inc)
        free = [s for s in range(n) if s not in dict(inc)]
        for s in free:
            exc2 = exc | {(s, perm[s])}
            M = A.copy()
            for (i, j) in fixed:
                keep = M[i, j]
                M[i, :] = BIG
                M[:, j] = BIG
                M[i, j] = keep
            for (i, j) in exc2:
                M[i, j] = BIG
            c, p = _lsap(M)
            if p is not None:
                heapq.heappush(heap, (c, tick, p, tuple(fixed), exc2))
                tick += 1
            fixed.append((s, perm[s]))


def _orient_dp(kind, oc, perm):
    """Exact cheapest orientation per slot with the orientation sum = 0 (mod 3 corners, mod 2 edges)."""
    mod = 3 if kind.n_orient == 3 else 2
    best = {0: (0.0, [])}
    for s in range(kind.n):
        nxt = {}
        for t, (c, ori) in best.items():
            for o in range(kind.n_orient):
                v = kind.orientation(s, perm[s], o)
                cc = c + oc[s, perm[s], o]
                t2 = (t + v) % mod
                if t2 not in nxt or cc < nxt[t2][0]:
                    nxt[t2] = (cc, ori + [o])
        best = nxt
    return best.get(0, (np.inf, None))


def _solve_kind(kind, oc, max_enum=5000):
    """Exact best legal (perm, ori) of one kind for each permutation parity: k-best assignments on the
    min-over-orientation costs (a lower bound), each completed by the orientation DP, until the bound passes the best
    found for both parities (or max_enum assignments; then the result is flagged inexact)."""
    A = oc.min(2)
    best = {0: (np.inf, None, None), 1: (np.inf, None, None)}
    n_enum, exact = 0, True
    for lb, perm in kbest(A):
        if lb >= max(best[0][0], best[1][0]):
            break
        n_enum += 1
        if n_enum > max_enum:
            exact = False
            break
        par = parity(perm)
        if lb >= best[par][0]:
            continue
        c, ori = _orient_dp(kind, oc, perm)
        if c < best[par][0]:
            best[par] = (c, perm, ori)
    return best, n_enum, exact


def resolve(cost: np.ndarray, forbid=None) -> dict:
    """Lowest-cost legal state for cost (54, 6) (exact up to the enumeration cap).
    forbid = ("C"|"E", slot, cubie, orient): that option is excluded."""
    occ, oce = CK.option_costs(cost), EK.option_costs(cost)
    if forbid is not None:
        tag, s, c, o = forbid
        (occ if tag == "C" else oce)[s, c, o] = np.inf
    bc, nc, xc = _solve_kind(CK, occ)
    be, ne, xe = _solve_kind(EK, oce)
    best = None
    for par in (0, 1):
        if bc[par][1] is None or be[par][1] is None:
            continue
        tot = bc[par][0] + be[par][0]
        if best is None or tot < best["cost"]:
            best = {"cost": float(tot), "corner": (bc[par][1], bc[par][2]), "edge": (be[par][1], be[par][2])}
    centre_cost = sum(cost[FACELET_INDEX[(f, FACE_NORMAL[f])], COL[f]] for f in FACES)
    best["cost"] += float(centre_cost)
    best["facelets"] = state_facelets(best["corner"], best["edge"])
    best["check"] = check(best["corner"], best["edge"])
    best["enumerated"] = [nc, ne]
    best["exact"] = bool(xc and xe)
    return best


def second_best(cost: np.ndarray, best: dict) -> list[dict]:
    """For every slot, the best legal state that does NOT use the best state's option there. The cheapest of them is
    the second-best legal state (every other legal state differs from the best in at least one slot)."""
    out = []
    for tag, kind, (perm, ori) in (("C", CK, best["corner"]), ("E", EK, best["edge"])):
        for s in range(kind.n):
            out.append(resolve(cost, (tag, s, perm[s], ori[s])))
    return out
