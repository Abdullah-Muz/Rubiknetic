"""D47 (UNSCORED): two separately written facelet -> legality implementations must agree.

A = rubiknetic.perception.facelets.validate (new, judged by cube_logic's own checks).
B = experiments/D27_colour_reader/legality.py (D27, in-house, written separately; its own facelet order).
Both index facelets by (face, slot position), which is used to map between their orders.
Cases: N random reachable scrambles (legal), and from each: a corner twist, an edge flip, a single edge swap
(parity), a two-sticker swap on a corner (mirrored / impossible), and a random single-facelet recolour.
Run (WSL): PYTHONPATH=src python -B experiments/D47_g5_perception/crosscheck_legality.py [N]
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[0] / "D27_colour_reader"))
import common as D27C  # noqa: E402
import legality as D27L  # noqa: E402

from rubiknetic.cube_logic import GeometricCube, random_scramble  # noqa: E402
from rubiknetic.perception import facelets as FL  # noqa: E402

TO_D27 = [FL.SLOT_INDEX[s] for s in D27C.FACELETS]       # d27 index k <- our index TO_D27[k]


def legal_d27(f: list[str]) -> bool:
    cols = [f[i] for i in TO_D27]
    cub = D27L.from_facelets(cols)
    return bool(cub is not None and D27L.check(*cub)["legal"])


def variants(f: list[str], rng) -> dict[str, list[str]]:
    out = {}
    g = list(f)
    g[8], g[9], g[20] = f[9], f[20], f[8]                 # URF corner: cyclic sticker shift (twist)
    out["twist"] = g
    g = list(f)
    g[7], g[19] = f[19], f[7]                             # UF edge flip
    out["flip"] = g
    g = list(f)
    g[7], g[5], g[19], g[10] = f[5], f[7], f[10], f[19]   # UF <-> UR swap (parity)
    out["edge_swap"] = g
    g = list(f)
    g[8], g[9] = f[9], f[8]                               # two stickers of one corner swapped (mirror)
    out["mirror"] = g
    g = list(f)
    i = int(rng.choice([k for k in range(54) if k not in FL.CENTRE_INDICES]))
    g[i] = str(rng.choice([c for c in "URFDLB" if c != f[i]]))
    out["recolour"] = g
    return out


def main() -> None:
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    rng = np.random.default_rng(4700)
    disagree, counts = [], {}
    for s in range(n):
        f = FL.from_geometric(GeometricCube().apply_all(random_scramble(25, 470000 + s)))
        cases = {"scramble": f, **variants(f, rng)}
        for name, g in cases.items():
            a, b = FL.validate(g).legal, legal_d27(g)
            counts.setdefault(name, [0, 0])
            counts[name][0] += a
            counts[name][1] += 1
            if a != b:
                disagree.append((s, name, a, b))
    print("case: legal by A / total (B agrees unless listed)")
    for k, (la, tot) in counts.items():
        print(f"  {k:10s} {la}/{tot}")
    print("disagreements:", len(disagree), disagree[:5])
    assert not disagree


if __name__ == "__main__":
    main()
