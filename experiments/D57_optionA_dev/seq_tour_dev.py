"""D57 development runner (UNSCORED, PROPOSAL; NOT RUN): one seq_tour.py tour with one option-A candidate's hooks on.

  python -B seq_tour_dev.py --candidate A2 --param mode=ab -- --seed 29875 --hold straddle --plan P --out DIR --tag T
  python -B seq_tour_dev.py --candidate off -- <seq_tour arguments>      (no hooks: seq_tour.main exactly)

Everything after `--` goes to seq_tour.main unchanged (its own parser, outputs and seed guard). This wrapper only
  - refuses: a seed that is not a D57 development seed (dev_seeds.py), an A1S-block seed for a candidate other than
    A1 or A4 (the two sweeps; A4 added in revision 1, review M1), --fault (development tests never inject faults), an
    --out at or under experiments/E9_scored_g4/ of this worktree or of the main tree (review m2), and the E9 runner
    environment (seq_tour.RUNNER_ENV set: never inside a scored worker);
  - for a candidate other than "off", sets seq_tour.OPTA = opta_hooks.Hooks(cfg, env) before calling seq_tour.main.
A3p and A5 change plans only (dev_compile.py): their tours run with --candidate off on their recompiled plans.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
import dev_seeds as DS  # noqa: E402

CANDIDATES = ("off", "A1", "A2", "A4")


def parse_params(items: list[str]) -> dict:
    out = {}
    for it in items:
        if "=" not in it:
            raise SystemExit(f"REFUSED: --param {it!r} is not key=value")
        k, v = it.split("=", 1)
        if k in out:
            raise SystemExit(f"REFUSED: --param {k} given twice")
        out[k] = v
    return out


def check_tour_args(rest: list[str], candidate: str) -> dict:
    """The seq_tour arguments this wrapper must vet (seed, out, fault). Returns {"seed", "out"}."""
    p = argparse.ArgumentParser(add_help=False)
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--fault", default=None)
    a, _ = p.parse_known_args(rest)
    if a.fault is not None:
        raise SystemExit("REFUSED: development tests never inject faults (--fault)")
    try:
        DS.check_seed(a.seed)
    except ValueError as e:
        raise SystemExit(f"REFUSED: {e}")
    lo, hi = DS.BLOCKS["A1S"]
    if lo <= a.seed <= hi and candidate not in ("off",) + DS.SWEEP_CANDIDATES:
        raise SystemExit(f"REFUSED: seeds {lo}-{hi} are reserved for the A1 and A4 sweeps")
    out = Path(a.out).resolve()
    if DS.under_e9(out, REPO):
        raise SystemExit(f"REFUSED: --out {out} is at or under an experiments/E9_scored_g4 folder")
    return {"seed": a.seed, "out": str(out)}


def main(argv: list[str] | None = None, run_main=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if "--" not in argv:
        raise SystemExit("REFUSED: seq_tour arguments go after '--'")
    i = argv.index("--")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--candidate", required=True, choices=CANDIDATES)
    ap.add_argument("--param", action="append", default=[], help="key=value (no defaults; see opta_hooks.REQUIRED)")
    a = ap.parse_args(argv[:i])
    rest = argv[i + 1:]
    params = parse_params(a.param)
    if a.candidate == "off" and params:
        raise SystemExit("REFUSED: --candidate off takes no --param")
    check_tour_args(rest, a.candidate)
    sys.path.insert(0, str(REPO / "experiments" / "D28_g4_planner"))
    import seq_tour as ST                       # noqa: E402  (imports the simulator stack; no scene is built here)
    if os.environ.get(ST.RUNNER_ENV):
        raise SystemExit(f"REFUSED: {ST.RUNNER_ENV} is set (E9 runner worker)")
    if ST.OPTA is not None:
        raise SystemExit("REFUSED: seq_tour.OPTA is not None at import (expected the default)")
    if a.candidate != "off":
        import opta_hooks as OH                 # noqa: E402
        env = {"calib": ST.LY.calib(), "close_rate": ST.H.CLOSE_RATE, "drive_max": ST.bm.DRIVE_RANGE[1],
               "approach": float(ST.APPROACH), "arm_joints": list(ST.bm.ARM_JOINTS),
               "straddle_depth": ST.HO.HOLDS["straddle"]}
        try:
            ST.OPTA = OH.Hooks({"candidate": a.candidate, **params}, env)
        except OH.ConfigError as e:
            raise SystemExit(f"REFUSED: {e}")
    sys.argv = [str(Path(ST.__file__)), *rest]
    (run_main or ST.main)()
    return 0


if __name__ == "__main__":
    sys.exit(main())
