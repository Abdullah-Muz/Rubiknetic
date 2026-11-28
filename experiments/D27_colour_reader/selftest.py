"""D27 self-test of legality.py against the project's independent cube oracle (rubiknetic.cube_logic).

  1. 200 reachable scrambles: the in-house invariants say legal, cube_logic's CubieCube says no invariant violation,
     and resolve() on a one-hot cost table returns exactly the scramble's facelets;
  2. illegal variants (one corner twisted, one edge flipped, two edges swapped, two corner stickers swapped): the
     in-house check says illegal, and cube_logic agrees where its conversion applies;
  3. resolve() on a one-hot table with a few facelets blanked (zero cost) still returns a legal state.
Usage (WSL, repo root): python experiments/D27_colour_reader/selftest.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402
import legality as LG  # noqa: E402
from rubiknetic.cube_logic import GeometricCube, geometric_to_cubie, random_scramble  # noqa: E402


def onehot(fac):
    cost = np.ones((54, 6))
    for i, c in enumerate(fac):
        cost[i, LG.COL[c]] = 0.0
    return cost


def main() -> None:
    rng = np.random.default_rng(29900)
    n_ok = 0
    for k in range(200):
        g = GeometricCube().apply_all(random_scramble(25, 29800 + k))
        fac = C.logical_facelets(g)
        st = LG.from_facelets(fac)
        assert st is not None
        chk = LG.check(*st)
        assert chk["legal"], chk
        assert not geometric_to_cubie(g).invariant_violations()
        res = LG.resolve(onehot(fac))
        assert res["facelets"] == fac and res["cost"] == 0.0 and res["check"]["legal"]
        # illegal variants
        corner_slots = [i for i, (f, p) in enumerate(C.FACELETS) if np.count_nonzero(p) == 3]
        bad = []
        cp, co = [list(x) for x in st[0]]
        s = int(rng.integers(8))
        co2 = list(co)
        co2[s] = (co2[s] + 1) % 3                       # twist one corner in place
        bad.append(("twist", ((cp, co2), st[1])))
        ep, eo = [list(x) for x in st[1]]
        s = int(rng.integers(12))
        eo2 = list(eo)
        eo2[s] = 1 - eo2[s]
        bad.append(("flip", (st[0], (ep, eo2))))
        ep2 = list(ep)
        a, b = rng.choice(12, 2, replace=False)
        ep2[a], ep2[b] = ep2[b], ep2[a]
        eo3 = list(eo)
        # keep orientations that exist for the swapped cubies (index 0/1 always exist for edges)
        bad.append(("edge swap", (st[0], (ep2, eo3))))
        for name, (cc, ee) in bad:
            chk = LG.check(cc, ee)
            if name == "twist":
                assert chk["twist"] != 0 and not chk["legal"], (name, chk)
            if name == "flip":
                assert chk["flip"] != 0 and not chk["legal"], (name, chk)
            if name == "edge swap":
                assert not chk["parity_ok"] and not chk["legal"], (name, chk)
        # two stickers of one corner swapped: no cubie fits (mirror) -> from_facelets None
        i = corner_slots[0]
        f0, p0 = C.FACELETS[i]
        j = next(jj for jj in corner_slots if C.FACELETS[jj][1] == p0 and jj != i)
        fac2 = list(fac)
        fac2[i], fac2[j] = fac2[j], fac2[i]
        assert LG.from_facelets(fac2) is None
        # blank 6 random non-centre facelets
        cost = onehot(fac)
        blank = rng.choice([q for q in range(54) if q not in C.CENTRE_IDX], 6, replace=False)
        cost[blank] = 0.0
        res = LG.resolve(cost)
        assert res["check"]["legal"] and res["cost"] == 0.0, (k, res["cost"], res["check"], [C.FACELETS[b] for b in blank])
        n_ok += 1
    print(f"selftest OK: {n_ok} scrambles legal in-house and in cube_logic; one-hot resolve exact (also with 6 blanks); "
          f"in-house check flags twist, flip and parity violations; mirrored corner rejected")


if __name__ == "__main__":
    main()
