"""D57 development seed block (UNSCORED, PROPOSAL). Pure constants and checks; no simulation.

Source: the D49 seed registry (`experiments/D49_g6_offline/seed_audit.py`, branch g6-offline-tools 00eafa0,
results/seed_audit_inventory_2026-12-19.md), read 2026-12-20:
  29000-29999 seed "used": ... G4 handoff dev 29810-29899 (P-116..P-180); draws 529875-529899 "used: G4 dev seeds
  29875-29899 + 500000" (P-183). FACT: inside seq_tour.SEEDS_OK ((29875, 29899), (28100, 28199)), so no seed-guard edit.
Excluded on purpose (FACT, read in the named files):
  28151-28199  PR2 / G4 R3 / G4 reserve (P-196; G4_ROUND3_PROPOSAL_DRAFT.md §(c)); the task's no-overlap rule.
  28100-28150  G4 development, but G6 v1 §3.4 names them as its fallback preparation seeds (ii), and G5 records
               seed 28146 (G5_OPEN_DECISIONS.md R01): not taken.
  29899        D55 scaling bench (g6-scaling-bench, PROTOCOL.md) and the P-185 / P-194 bitwise regression workload.
  29881-29886  reserved for the A1 mechanism sweep that OPTION_DESIGNS.md §1.2 A1 (b) names; used only for A1 here.
Blocks (PROPOSAL):
  D1  29875-29880  the one-day development test of a candidate (paired ON / OFF), 3 c1 + 3 straddle by parity
  A1S 29881-29886  the A1 and A4 parameter sweeps only (OPTION_DESIGNS A1 (b) named them for A1; A4 added in
                   revision 1, review M1)
  D2  29887-29898  confirmation block, opened only after a candidate passed on D1. Reused development seeds, NOT held
                   out (review M5): 29878-29899 were used to develop the OFF controller (D26 README:105, :137;
                   seq_tour.py:567, :812; P-173, P-180; draws used by P-183). Held out from the candidate only.
Hold by seed parity, as P-187 #12 a / P-196: even c1, odd straddle. Plan draw = seed + 500000 (P-183).
"""
from __future__ import annotations

from pathlib import Path

BLOCKS = {"D1": (29875, 29880), "A1S": (29881, 29886), "D2": (29887, 29898)}
SWEEP_CANDIDATES = ("A1", "A4")                     # the only candidates allowed on A1S (besides the OFF baseline)
HELD_OUT = {"D1": "development block (tuning allowed only through the pre-stated rules)",
            "A1S": "sweep block (parameters are chosen on it)",
            "D2": "candidate only: reused development seeds, not held out from the OFF controller"}
# E9 output roots refused for any development output (review m2): this worktree's and the main tree's
MAIN_TREE_E9 = (Path("/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4"), Path("C:/dev/Rubiknetic/experiments/E9_scored_g4"))
FORBIDDEN_RANGES = ((28100, 28199), (29899, 29899), (33000, 33999), (34000, 34999), (52000, 52999))
DRAW_OFFSET = 500000


def block_seeds(name: str) -> list[int]:
    lo, hi = BLOCKS[name]
    return list(range(lo, hi + 1))


def all_dev_seeds() -> list[int]:
    return sorted(s for b in BLOCKS for s in block_seeds(b))


def hold_for(seed: int) -> str:
    return "c1" if seed % 2 == 0 else "straddle"


def draw_for(seed: int) -> int:
    return seed + DRAW_OFFSET


def check_seed(seed: int, block: str | None = None) -> None:
    """Raises ValueError unless seed is a D57 development seed (and in `block` when given)."""
    if any(lo <= seed <= hi for lo, hi in FORBIDDEN_RANGES):
        raise ValueError(f"seed {seed} lies in a forbidden range")
    if block is not None:
        lo, hi = BLOCKS[block]
        if not lo <= seed <= hi:
            raise ValueError(f"seed {seed} is not in block {block} {BLOCKS[block]}")
    elif seed not in all_dev_seeds():
        raise ValueError(f"seed {seed} is not a D57 development seed {BLOCKS}")


def block_of(seed: int) -> str | None:
    return next((b for b, (lo, hi) in BLOCKS.items() if lo <= seed <= hi), None)


def held_out_status(seeds: list) -> dict:
    """The held-out status of an evaluation's seeds (recorded in every dev_eval record)."""
    blocks = sorted({block_of(s) for s in seeds} - {None})
    return {"blocks": blocks, "held_out": {b: HELD_OUT[b] for b in blocks}}


def e9_roots(repo: Path) -> list:
    return [(Path(repo) / "experiments" / "E9_scored_g4").resolve(), *MAIN_TREE_E9]


def under_e9(path, repo: Path) -> bool:
    """True if path is an E9 root (this worktree's or the main tree's) or lies under one."""
    p = Path(path).resolve()
    return any(p == r or r in p.parents for r in e9_roots(repo))
