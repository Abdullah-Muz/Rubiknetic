"""D53 T-5: the seed-audit check for the G6 development sub-block 52000-52099 (UNSCORED; DRAFT; read-only).

Patch ``patches/0004_seed_registry_g6_dev_block.patch`` (APPLIED 2026-12-22 under P-215, G-7; status "reserved" as
P-215 states, use / source citing P-215; the patch file keeps its 2026-12-20 text as history) adds to the registry:
  seeds 52000-52099                          the development sub-block (G-7 (iii); S1 Part 2 = 52000-52002)
  draws 752000-752099 + 1000 r, r = 0..5     its draw images (draw = seed + 700000 + 1000 r)
``PROPOSED_ROWS`` below are the rows as applied (a test compares their spans, status and tag with the patch text).

This script runs, in one process and read-only, ``seed_audit.check_block`` (the P-196 method: every text file < 3 MB
and every file name of the checkout, every local branch and remote-tracking ref through git, the registry and the
inventory) for the sub-block, with the registry WITHOUT the proposed rows (is the sub-block free?), then states which
registry rows the sub-block touches WITH them (only the proposed rows may). Two deliberate differences from the D49
CLI, both stated in the output:
  * ``experiments/E9_scored_g4/pilot_r2`` is excluded entirely (the D49 tool excludes only its ``run`` folder): PR2
    is running and is not read by this lane; PR2's seeds 28151-28162 are registry rows already;
  * mentions inside ``experiments/D53_g6_s1_tools/`` (these tools and their tests) are listed as own hits, like the
    D49 tool's own folder, and are not counted against the block.

Usage (WSL, worktree root, PYTHONPATH=src):
  python -B experiments/D53_g6_s1_tools/t5_registry_check.py --json OUT.json [--git "/mnt/c/Program Files/Git/cmd/git.exe"]
After applying patch 0004 the D49 command ``seed_audit.py check --seeds 52000-52099 --offset 700000 --rmax 5`` reports
the block NOT clean by construction (its own registry rows); this script is the reading of record for T-5.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import asdict
from pathlib import Path

import d53_common as C
import seed_audit as SA  # noqa: E402

OWN_PREFIX = "experiments/D53_g6_s1_tools/"
EXTRA_FORBIDDEN = ("experiments/E9_scored_g4/pilot_r2",)
SRC = "P-215 (G-7); G6_RECOMMENDATIONS_2026-12-22.md G-7; D53 T-5"
# D49 F-1 (g6-offline-tools bfd7a36): the seven rows that register one G6 block share a block tag starting with
# seed_audit.G6_BLOCK_PREFIX, so the block's own draws are not collisions with its own rows.
BLOCK_TAG = "G6-dev-52000"
PROPOSED_ROWS = (
    SA.Entry(52000, 52099, "seed", "reserved", "G6 development sub-block of the G6 block 52000-52999 (G-7, P-215: draw "
             "offset 700000, r <= 5; first G6-runner runs, option (iii), via runner_seeds after the G4 sign-off; S1 pilot "
             "Part 2 = 52000-52002); status reserved as P-215 states: nothing runs under G6 before a G4 pass and freeze",
             "P-215 (G-7); G6_RECOMMENDATIONS_2026-12-22.md G-7; S1_PILOT_PLAN.md §1; D53 T-5", block=BLOCK_TAG),
    *(SA.Entry(752000 + 1000 * r, 752099 + 1000 * r, "draw", "reserved", f"r = {r} images of the G6 development "
               "sub-block 52000-52099 (G-7, P-215: draw = seed + 700000 + 1000 r; random_scramble(L, draw), L = 10 for "
               "S1 Part 2 (S1-1); scrambles unseen until a run is approved)", SRC, block=BLOCK_TAG) for r in range(6)),
)
BLOCK = SA.Block(C.DEV_SUB_BLOCK[0], C.DEV_SUB_BLOCK[1], C.DRAW_OFFSET, C.DRAW_STEP, C.RMAX)


def _is_proposed(e) -> bool:
    return "D53 T-5" in e.source


def registry_without_rows() -> tuple:
    return tuple(e for e in SA.REGISTRY if not _is_proposed(e))


def registry_hits(registry, block=BLOCK) -> list:
    out = []
    for e in registry:
        if e.lo <= block.seed_hi and block.seed_lo <= e.hi:
            out.append({**asdict(e), "hit_by": "block seeds"})
        if any(e.lo <= hi and lo <= e.hi for lo, hi in block.draw_ranges()):
            out.append({**asdict(e), "hit_by": "block draws"})
    return out


def split_own(res: dict) -> dict:
    """Moves D53-folder hits (tree and branches) to own_hits and recomputes ``clean`` as check_block does."""
    own = [h for h in res["tree_hits"] if OWN_PREFIX in h["where"]]
    res["tree_hits"] = [h for h in res["tree_hits"] if OWN_PREFIX not in h["where"]]
    ov_own = [w for w in res["inventory_overlap"] if OWN_PREFIX in w]
    res["inventory_overlap"] = [w for w in res["inventory_overlap"] if OWN_PREFIX not in w]
    br = res.get("branches")
    if br:
        own += [h for h in br["hits"] + br["name_hits"] if OWN_PREFIX in h["where"]]
        br["hits"] = [h for h in br["hits"] if OWN_PREFIX not in h["where"]]
        br["name_hits"] = [h for h in br["name_hits"] if OWN_PREFIX not in h["where"]]
    res["d53_own_hits"] = own + [{"where": w} for w in ov_own]
    res["clean"] = (not res["registry"] and not res["tree_hits"] and not res["name_hits_other_roots"]
                    and not (br or {}).get("hits") and not (br or {}).get("name_hits")
                    and not res["inventory_overlap"] and br is not None and not br["missing_required"])
    return res


def run_check(root: Path, git: str | None, max_bytes: int = SA.MAX_BYTES) -> dict:
    old_forbidden, old_reg = SA.FORBIDDEN_REL, SA.REGISTRY
    SA.FORBIDDEN_REL = tuple(old_forbidden) + EXTRA_FORBIDDEN
    try:
        SA.REGISTRY = registry_without_rows()
        t0 = time.time()
        inv = SA.inventory(root, max_bytes)
        res = SA.check_block(root, BLOCK, max_bytes, (), git, inv, require_branches=True)
        res = split_own(res)
        res["seconds"] = round(time.time() - t0, 1)
    finally:
        SA.FORBIDDEN_REL, SA.REGISTRY = old_forbidden, old_reg
    with_rows = registry_hits(registry_without_rows() + PROPOSED_ROWS)
    res["after_registration"] = {
        "registry_hits": with_rows,
        "only_proposed_rows": all("D53 T-5" in h["source"] for h in with_rows),
        "rows_applied_in_this_checkout": any(_is_proposed(e) for e in SA.REGISTRY)}
    res["deviations"] = [f"excluded entirely: {EXTRA_FORBIDDEN} (PR2 running; not read by this lane)",
                         f"own hits (not counted): {OWN_PREFIX}"]
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="D53 T-5 seed-audit check of 52000-52099 (read-only)")
    ap.add_argument("--root", type=Path, default=C.REPO)
    ap.add_argument("--git", default=SA.WINDOWS_GIT if Path(SA.WINDOWS_GIT).exists() else "git")
    ap.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    if a.json and a.json.exists():
        print(f"refused: {a.json} exists", file=sys.stderr)
        return 2
    res = run_check(a.root, a.git)
    if a.json:
        with open(a.json, "x", encoding="utf-8") as fh:
            fh.write(json.dumps(res, indent=1, default=SA._jsonable) + "\n")
    summary = {k: (len(v) if isinstance(v, list) else v) for k, v in res.items()
               if k not in ("branches", "after_registration", "deviations", "block", "draw_ranges")}
    summary["branches"] = None if not res["branches"] else {
        "n": len(res["branches"]["branches"]), "unique_blobs": res["branches"]["unique_blobs"],
        "hits": len(res["branches"]["hits"]), "name_hits": len(res["branches"]["name_hits"]),
        "missing_required": res["branches"]["missing_required"]}
    summary["after_registration_only_proposed_rows"] = res["after_registration"]["only_proposed_rows"]
    print(json.dumps(summary, indent=1))
    return 0 if res["clean"] and res["after_registration"]["only_proposed_rows"] else 1


if __name__ == "__main__":
    sys.exit(main())
