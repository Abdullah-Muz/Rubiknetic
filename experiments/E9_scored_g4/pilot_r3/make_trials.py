"""Writes the trial list of the round-3 G4 pre-freeze pilot PR3 (P-208 (2), variant B: c1 holds only; PROPOSAL until
the round-3 rows are recorded; UNSCORED, smoke mode of run.py).

Kit version of `pilot_r3/make_trials.py` (branch g4-round3-kit). It supersedes the file of the same name that patch
B01 (v1 `experiments/D56_g4_round3/patches/B01_c1_only_scoring.patch` and v2 `B01_c1_only_scoring_v2.patch`) would
create: apply B01 with
`--exclude=experiments/E9_scored_g4/pilot_r3/make_trials.py --exclude=tests/test_g4_pilot_r3_trials.py` (README
"Before launch" step 3; without the excludes `git apply` refuses, because this file exists). Same construction as
B01's builder and as round 2's (pilot_r2/make_trials.py, imported, not
copied, and never written): one clean tour per seed, r 0, draw seed = seed + 500000, plan = <plans>/seq_<draw>.json,
config as round 2 (min_free_mem_gb 2.0, min_free_disk_gb 5.0, void_policy "fail", workers 1). Differences:
- every trial's hold is "c1" (B's one-layer receive depth, handoff.HOLDS["c1"] = 14 mm); there is no hold option;
- seeds must lie in PR3_SEEDS = 28163-28172 (P-208 (2)); any other seed is refused, including the PR2 seeds
  28151-28162 and every seed round 2 refuses (checked first, so the refusal names the reason);
- the list must be the whole block 28163-28172 (parse_seeds sorts and de-duplicates), unless --partial is given (an
  uncommitted draft only), as B01 v2's builder (round-3 review m2; the pilot's list is the whole block, P-208 (2));
- the experiment label defaults to "PR3" (round 2 used "PR2"; "R3" is already a D41 replay preset, s28149);
- the output is never written inside pilot_d10/ or pilot_r2/, and an existing output is not overwritten without --force.

Usage (WSL, repo root):
  python -B experiments/E9_scored_g4/pilot_r3/make_trials.py --seeds 28163-28172 \
      --plans experiments/D28_g4_planner/results/compiled/pilot_r3 --out experiments/E9_scored_g4/pilot_r3/trials.json
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("pilot_r2_make_trials", HERE.parent / "pilot_r2" / "make_trials.py")
MT = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(MT)
R = MT.R

HOLD = "c1"
EXP = "PR3"
PR3_SEEDS = (28163, 28172)                                    # P-208 (2): 10 tours on fresh seeds 28163-28172
WHOLE_BLOCK = list(range(PR3_SEEDS[0], PR3_SEEDS[1] + 1))     # the pilot's list (B01 v2 m2 whole-block rule)
PR2_SEEDS = frozenset(range(28151, 28163))                    # P-196 compile range; 28151-28160 run (P-207)
USED_SEEDS = MT.USED_SEEDS | PR2_SEEDS
PILOT_R2 = (HERE.parent / "pilot_r2").resolve()


def build(seeds: list[int], plans: Path, exp: str = EXP, replace: dict | None = None) -> dict:
    doc = MT.build(seeds, plans, exp, "index", replace)       # the hold rule's choice is overwritten below
    for t in doc["trials"]:
        t["hold"] = HOLD
    return doc


def seed_problems(seeds: list[int]) -> list[str]:
    """Every reason a seed list is refused, in the order main() reports them (SEEDS_OK, used, outside PR3_SEEDS)."""
    ok = MT.seeds_ok()
    bad = [s for s in seeds if not any(lo <= s <= hi for lo, hi in ok)]
    if bad:
        return [f"seeds outside seq_tour.SEEDS_OK {ok}: {bad}"]
    used = [s for s in seeds if s in USED_SEEDS]
    if used:
        return [f"already-used seeds {used} (P-193 (b); PR2 28151-28162)"]
    lo, hi = PR3_SEEDS
    out = [s for s in seeds if not lo <= s <= hi]
    if out:
        return [f"seeds outside the PR3 range {lo}-{hi} (P-208 (2)): {out}"]
    return []


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seeds", required=True)
    ap.add_argument("--plans", required=True, type=Path)
    ap.add_argument("--exp", default=EXP)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--force", action="store_true", help="overwrite an existing --out (an uncommitted draft only)")
    ap.add_argument("--replace", default=None, help="as pilot_r2/make_trials.py --replace (SEED=R:REASON)")
    ap.add_argument("--partial", action="store_true",
                    help="allow a subset of 28163-28172 (an uncommitted draft only; the pilot list is the whole block)")
    a = ap.parse_args(argv)
    seeds = MT.parse_seeds(a.seeds)
    probs = seed_problems(seeds)
    if probs:
        raise SystemExit("refusing: " + "; ".join(probs))
    if seeds != WHOLE_BLOCK and not a.partial:
        raise SystemExit(f"refusing: {len(seeds)} of the {len(WHOLE_BLOCK)} PR3 seeds; the pilot list is the whole block "
                         f"{PR3_SEEDS[0]}-{PR3_SEEDS[1]} (P-208 (2); use --partial for an uncommitted draft)")
    plans = a.plans if a.plans.is_absolute() else (Path.cwd() / a.plans)
    out = (a.out if a.out.is_absolute() else Path.cwd() / a.out).resolve()
    if out.is_relative_to(MT.PILOT_D10) or out.is_relative_to(PILOT_R2):
        raise SystemExit(f"refusing: {out} is inside pilot_d10/ or pilot_r2/")
    if out.exists() and not a.force:
        raise SystemExit(f"refusing: {out} exists (use --force for an uncommitted draft)")
    doc = build(seeds, plans, a.exp, MT.parse_replace(a.replace))
    R.load_trials(doc)                                        # raises Refusal on any problem (prints its reason)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    print("ok", out, [(t["tid"], t["hold"], t["sequence"]) for t in doc["trials"]])
    print("seed_ranges", doc["config"]["seed_ranges"], "label", a.exp, "holds", sorted({t["hold"] for t in doc["trials"]}))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except R.Refusal as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        sys.exit(2)
