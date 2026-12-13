"""Writes the trial list of the round-2 G4 pre-freeze pilot (P-193 (b), (e); UNSCORED, smoke mode of run.py).

Same format and the same construction as `pilot_d10/make_trials.py` (which wrote the D10 list), with the seed list,
the plan folder, the experiment label and the hold rule as arguments instead of constants:
- one clean tour per seed (no fault), `r` 0, draw seed = seed + run.DRAW_OFFSET (500000; §3.3),
  sequence = run.scramble_string(draw seed) (cube_logic random_scramble(6, draw)),
- plan = <plans>/seq_<draw>.json, stored as a repository-relative POSIX path,
- hold by `--hold-rule`: `index` = alternate by trial index, even index c1, odd straddle (the D10 rule, draft §3.2);
  `parity` = by seed parity, even seed c1, odd seed straddle (the scored rule R4, P-187 #12 a),
- config as D10's (min_free_mem_gb 2.0, min_free_disk_gb 5.0 (P-189), void_policy "fail", failure_reason_map,
  workers 1) with `seed_ranges` = the seed list collapsed into contiguous [lo, hi] ranges,
- the document is checked by run.load_trials (raises on any problem: scramble, plan binding, meta, seed ranges).

Guards (this pilot's rules, not run.py's): every seed must lie in seq_tour.SEEDS_OK (read from the source text, no
import of the controller) because a smoke worker runs with scored_seeds=None; seeds already used (USED_SEEDS, the
audit in README.md) are refused unless --allow-used (only for the D10 reproduction test); the output is never
written inside pilot_d10/ and an existing output is not overwritten unless --force.

Usage (WSL, repo root):
  python -B experiments/E9_scored_g4/pilot_r2/make_trials.py --seeds <APPROVED LIST, e.g. 28151-28160> \
      --plans experiments/D28_g4_planner/results/compiled/pilot_r2 --exp R2 --hold-rule <index|parity> \
      --out experiments/E9_scored_g4/pilot_r2/trials.json
Reproduction test (must print "identical: True"):
  python -B experiments/E9_scored_g4/pilot_r2/make_trials.py --seeds 28145-28150 \
      --plans experiments/D28_g4_planner/results/compiled/pilot_d10 --exp D10 --hold-rule index --allow-used \
      --out /tmp/trials_d10_repro.json --compare experiments/E9_scored_g4/pilot_d10/trials.json
"""
from __future__ import annotations

import argparse
import ast
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
import run as R  # noqa: E402

SEQ_TOUR = REPO / "experiments" / "D28_g4_planner" / "seq_tour.py"
PILOT_D10 = (HERE.parent / "pilot_d10").resolve()
# Seeds of the guard ranges used before this pilot (README.md "Seed audit"; DECISION_LOG P-174, P-177, P-180, P-181,
# P-183 D10, P-193 (b)). 28100-28127 D26 steps 1-2 and the P-177 step-3 pilot; 28128-28129 3c; 28130-28134 fault
# development; 28135-28144 fault pilot (and the P-188 D-3 smoke seeds); 28145-28150 D10 pilot and D40/D41;
# 29875-29899 the D26 development reserve (all used, P-180).
USED_SEEDS = frozenset(range(28100, 28151)) | frozenset(range(29875, 29900))
CONFIG = {"min_free_mem_gb": 2.0, "min_free_disk_gb": 5.0, "void_policy": "fail",
          "failure_reason_map": {"harness_exception": "OTHER", "void_start": "OTHER"}, "workers": 1}


def seeds_ok() -> tuple:
    """seq_tour.SEEDS_OK, read from the source (an assignment of a literal tuple), without importing the controller."""
    for node in ast.parse(SEQ_TOUR.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "SEEDS_OK" for t in node.targets):
            return tuple(tuple(r) for r in ast.literal_eval(node.value))
    raise SystemExit(f"SEEDS_OK not found in {SEQ_TOUR}")


def parse_seeds(text: str) -> list[int]:
    """'28151-28160' or '28151,28153,28160-28162' -> sorted unique ints (order of the trial list = ascending seed)."""
    out = set()
    for part in text.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            lo, hi = (int(x) for x in part.split("-", 1))
            if lo > hi:
                raise SystemExit(f"bad range {part}")
            out.update(range(lo, hi + 1))
        else:
            out.add(int(part))
    if not out:
        raise SystemExit("no seeds")
    return sorted(out)


def ranges(seeds: list[int]) -> list[list[int]]:
    rs = []
    for s in seeds:
        if rs and s == rs[-1][1] + 1:
            rs[-1][1] = s
        else:
            rs.append([s, s])
    return rs


def hold_for(rule: str, i: int, seed: int) -> str:
    if rule == "index":
        return R.HOLDS[i % 2]
    if rule == "parity":
        return R.HOLDS[seed % 2]
    raise SystemExit(f"unknown hold rule {rule}")


SKIP_REASONS = ("not_plannable", "compile_failure")     # draft §3.3 (6) reasons that apply to a clean tour


def parse_replace(text: str | None) -> dict:
    """'28153=1:compile_failure,28160=2:not_plannable' -> {seed: (r, reason)}: draws r' < r of that seed were skipped
    for that reason (draft §3.3 (3): the seed stays, the draw changes, every skipped draw is listed)."""
    out = {}
    for part in (text or "").split(","):
        part = part.strip()
        if not part:
            continue
        s, rest = part.split("=", 1)
        r, reason = rest.split(":", 1)
        if reason not in SKIP_REASONS or int(r) < 1:
            raise SystemExit(f"bad --replace entry {part!r} (r >= 1, reason in {SKIP_REASONS})")
        out[int(s)] = (int(r), reason)
    return out


def build(seeds: list[int], plans: Path, exp: str, hold_rule: str, replace: dict | None = None) -> dict:
    rel = plans.resolve().relative_to(REPO.resolve()).as_posix()
    replace = replace or {}
    if set(replace) - set(seeds):
        raise SystemExit(f"--replace names seeds not in the list: {sorted(set(replace) - set(seeds))}")
    trials, skipped = [], []
    for i, s in enumerate(seeds):
        r, reason = replace.get(s, (0, None))
        skipped += [{"seed": s, "r": k, "reason": reason, "draw_seed": s + R.DRAW_OFFSET + R.DRAW_STEP * k}
                    for k in range(r)]
        d = s + R.DRAW_OFFSET + R.DRAW_STEP * r
        trials.append({"exp": exp, "tid": f"s{s}", "seed": s, "hold": hold_for(hold_rule, i, s),
                       "sequence": R.scramble_string(d), "plan": f"{rel}/seq_{d}.json",
                       "fault": None, "fault_op": None, "scored": False, "draw_seed": d, "r": r})
    cfg = {k: CONFIG[k] for k in ("min_free_mem_gb", "min_free_disk_gb", "void_policy", "failure_reason_map")}
    cfg["seed_ranges"] = ranges(seeds)
    cfg["workers"] = CONFIG["workers"]
    return {"mode": "smoke", "config": cfg, "skipped_draws": skipped, "trials": trials}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seeds", required=True)
    ap.add_argument("--plans", required=True, type=Path, help="compiled plan folder (seq_<draw>.json), in the repo")
    ap.add_argument("--exp", default="R2")
    ap.add_argument("--hold-rule", required=True, choices=["index", "parity"])
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--compare", type=Path, help="byte-compare the written file with this one")
    ap.add_argument("--allow-used", action="store_true", help="accept already-used seeds (reproduction test only)")
    ap.add_argument("--force", action="store_true", help="overwrite an existing --out")
    ap.add_argument("--replace", default=None,
                    help="SEED=R:REASON[,...]: the seed's draws r' < R were skipped (draft §3.3 (3)); REASON "
                         "not_plannable or compile_failure, as recorded by compile_batch")
    a = ap.parse_args(argv)

    seeds = parse_seeds(a.seeds)
    ok = seeds_ok()
    bad = [s for s in seeds if not any(lo <= s <= hi for lo, hi in ok)]
    if bad:
        raise SystemExit(f"refusing: seeds outside seq_tour.SEEDS_OK {ok}: {bad} (a smoke worker would assert; a guard "
                         f"change is a controller-path change, runbook N6)")
    used = [s for s in seeds if s in USED_SEEDS]
    if used and not a.allow_used:
        raise SystemExit(f"refusing: already-used (development) seeds {used} (P-193 (b)); see README 'Seed audit'")
    plans = a.plans if a.plans.is_absolute() else (Path.cwd() / a.plans)
    out = (a.out if a.out.is_absolute() else Path.cwd() / a.out).resolve()
    if out.is_relative_to(PILOT_D10):
        raise SystemExit(f"refusing: {out} is inside {PILOT_D10}")
    if out.exists() and not a.force:
        raise SystemExit(f"refusing: {out} exists (use --force to overwrite a draft list that is not committed)")

    doc = build(seeds, plans, a.exp, a.hold_rule, parse_replace(a.replace))
    R.load_trials(doc)                                   # raises Refusal on any problem (prints its reason)
    text = json.dumps(doc, indent=1) + "\n"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print("ok", out, [(t["tid"], t["hold"], t["sequence"]) for t in doc["trials"]])
    print("seed_ranges", doc["config"]["seed_ranges"], "used seeds accepted:", used if used else "none")
    if a.compare:
        ref = a.compare if a.compare.is_absolute() else Path.cwd() / a.compare
        same = ref.read_bytes() == out.read_bytes()
        print("identical:", same, "with", ref)
        return 0 if same else 1
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except R.Refusal as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        sys.exit(2)
