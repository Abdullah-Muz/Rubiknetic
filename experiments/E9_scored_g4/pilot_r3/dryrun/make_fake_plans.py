"""SYNTHETIC plans for the PR3 kit dry run (REHEARSAL ONLY; stands in for compile_plans.sh, which is not run).

For seed 28163+i (i = 0..9) it copies the committed PR2 plan seq_<528151+i>.json and rebinds it to the PR3 draw
528163+i: meta.seed = draw, meta.moves = run.scramble_string(draw), the six turn ops take the draw's six moves in
order, meta.note says SYNTHETIC. Everything else (handoffs, carries, joint paths, gate fields) is the PR2 plan's, so
pilot_r2/check_plans.py's static gate sees real compiled structure. The plans are kinematically meaningless for the
new moves: they exist only inside a throwaway clone and are never run by an executor (the stand-in reads only their
op list). Refuses to write into the real repository or over an existing folder.

  python -B experiments/E9_scored_g4/pilot_r3/dryrun/make_fake_plans.py <out dir inside the clone>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO / "experiments" / "E9_scored_g4"))
import run as R  # noqa: E402

PR2_PLANS = REPO / "experiments" / "D28_g4_planner" / "results" / "compiled" / "pilot_r2"
REAL = (Path("/mnt/c/dev/Rubiknetic"), Path("C:/dev/Rubiknetic"))


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    if any(REPO.resolve() == r.resolve() for r in REAL if r.exists()):
        print("REFUSED: this is the real repository; synthetic plans are written only in a throwaway clone", file=sys.stderr)
        return 2
    out = Path(argv[0]).resolve()
    if out.exists():
        print(f"REFUSED: {out} exists", file=sys.stderr)
        return 2
    out.mkdir(parents=True)
    for i in range(10):
        src = PR2_PLANS / f"seq_{528151 + i}.json"
        plan = json.loads(src.read_text(encoding="utf-8"))
        draw = 528163 + i
        moves = R.scramble_string(draw).split()
        turns = [o for o in plan["ops"] if o.get("op") == "turn"]
        if len(turns) != len(moves):
            print(f"REFUSED: {src.name} has {len(turns)} turns, draw {draw} has {len(moves)} moves", file=sys.stderr)
            return 2
        for o, m in zip(turns, moves):
            o["move"] = m
        plan["meta"].update({"seed": draw, "moves": " ".join(moves),
                             "note": f"SYNTHETIC (PR3 kit dry run): PR2 plan {src.name} rebound to draw {draw}; never executed"})
        plan["synthetic"] = True
        (out / f"seq_{draw}.json").write_text(json.dumps(plan, indent=1) + "\n", encoding="utf-8")
        print(f"seq_{draw}.json <- {src.name}: {' '.join(moves)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
