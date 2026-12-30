"""D-3: do list, plans, plan gate, gaps and the robot's two switches fit together? JSON and text only; no MuJoCo.   python -B ready.py [plans]      exit 0 READY, 1 NOT READY; "plans" prints the plans' names"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
import frozen_check as FC  # noqa: E402
import make_trials as M  # noqa: E402

LEAST_GAP_MM = 5.0
SWITCHES = ("AIM", "A7D_FINGERS")                                             # aiming and way 4, both on in round 4 and in every tour (P-281, P-284)


def read(p: Path):
    return json.loads(p.read_bytes())


def problems(here: Path = HERE, repo: Path = REPO) -> list:
    bad = [f"seq_tour.py: {s} is not True" for s in SWITCHES if FC.constant((repo / "experiments/D28_g4_planner/seq_tour.py").read_text(encoding="utf-8"), s) is not True]
    if not (here / "trials.json").is_file():
        return [*bad, "trials.json is missing (compile_plans.sh writes it)"]
    try:
        doc = read(here / "trials.json")
        plans = (repo / doc["trials"][0]["plan"]).parent
        want, _, _ = M.build(plans, repo)
        if doc != want:
            bad.append("trials.json is not the list that the plans give (five seeds, one fault each, first possible operation after the first turn)")
        gate = read(here / "plan_check.json")["per_seed"]
        bad += [f"s{s}: the plan gate fails or was not run" for s in M.FAULT_BY_SEED if gate.get(str(s), {}).get("gates_failed") != []]
        gaps = read(here / "gaps.json")["plans"]
        for t in doc["trials"]:
            g, plan = gaps.get(str(t["draw_seed"])), repo / t["plan"]
            if not g or g["plan_sha256"] != M.AIMS.sha(plan):
                bad.append(f"{t['tid']}: the gaps were not measured for this plan")
            elif sorted(g["with_the_angle"]) != sorted(M.AIMS.aims.expected(read(plan))):
                bad.append(f"{t['tid']}: a turned target was not measured")
            elif g["with_the_angle"] and not g["paths_after_an_aimed_receive"]:
                bad.append(f"{t['tid']}: the paths after the aimed receives were not measured")
            elif g["to_ask_about"] or any(v is None or v < LEAST_GAP_MM for v in g["with_the_angle"].values()):
                bad.append(f"{t['tid']}: a contact, an unmeasured path or a gap below {LEAST_GAP_MM:g} mm: the user decides")
    except (M.Stop, SystemExit, OSError, KeyError, ValueError, TypeError) as e:
        bad.append(f"{type(e).__name__}: {e}")
    return bad


def main(a: list) -> int:
    if a == ["plans"]:
        print(" ".join(t["plan"] for t in read(HERE / "trials.json")["trials"]))
        return 0
    bad = problems()
    print("READY" if not bad else "NOT READY:\n  " + "\n  ".join(bad[:20]))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
