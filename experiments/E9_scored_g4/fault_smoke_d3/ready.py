"""D-3: do list, plans, plan gate, gaps and the robot's two switches fit together? JSON and text only; no MuJoCo.

  python -B ready.py --freeze COMMIT [--start P-NNN --go-on P-MMM [--also-log FILE]]     exit 0 READY, 1 NOT READY. --go-on: the user's row that accepts exactly these named gaps of exactly these plans (approval.py)
  python -B ready.py plans                             prints the plans' names

A named gap (touching, not reached, not measured, below 5 mm) stops the work; the user's own row is the one way on. A gap file that was made for another freeze or by other gap programs than those here, that does not belong to the plans, or in which a turned target or the paths after it are missing, no row can accept.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
import approval as A  # noqa: E402
import frozen_check as FC  # noqa: E402
import gaps_aimed as GA  # noqa: E402
import make_trials as M  # noqa: E402

LEAST_GAP_MM = 5.0
SWITCHES = ("AIM", "A7D_FINGERS")                                             # aiming and way 4, both on in round 4 and in every tour (P-281, P-284)


def read(p: Path):
    return json.loads(p.read_bytes())


def checksums(here: Path, repo: Path) -> tuple[str, str]:
    """(of the gap file, of the five plans together: "<name> <sha256>" per line, in the order of the list)."""
    plans = [t["plan"] for t in read(here / "trials.json")["trials"]]
    return M.AIMS.sha(here / "gaps.json"), hashlib.sha256("".join(f"{Path(p).name} {M.AIMS.sha(repo / p)}\n" for p in plans).encode()).hexdigest()


def look(here: Path = HERE, repo: Path = REPO, freeze: str = "") -> tuple[list, list]:
    """(what is not in order, the named gaps about which the user decides)."""
    bad, named = [f"seq_tour.py: {s} is not True" for s in SWITCHES if FC.constant((repo / "experiments/D28_g4_planner/seq_tour.py").read_text(encoding="utf-8"), s) is not True], []
    if not (here / "trials.json").is_file():
        return [*bad, "trials.json is missing (compile_plans.sh writes it)"], []
    try:
        doc = read(here / "trials.json")
        plans = (repo / doc["trials"][0]["plan"]).parent
        want, _, _ = M.build(plans, repo)
        if doc != want:
            bad.append("trials.json is not the list that the plans give (five seeds, one fault each, first possible operation after the first turn)")
        gate = read(here / "plan_check.json")["per_seed"]
        bad += [f"s{s}: the plan gate fails or was not run" for s in M.FAULT_BY_SEED if gate.get(str(s), {}).get("gates_failed") != []]
        doc_g = read(here / "gaps.json")
        gaps, again = doc_g["plans"], "; put it aside and measure again (measure_gaps.sh says how)"
        if doc_g.get("programs") != GA.GC.programs():
            bad.append("gaps.json was made by other gap programs than those that lie here" + again)
        if not freeze or doc_g.get("freeze") != freeze:
            bad.append(f"gaps.json was measured for the freeze {doc_g.get('freeze')}, not for {freeze or '(none was given)'}" + again)
        for t in doc["trials"]:
            g, plan = gaps.get(str(t["draw_seed"])), repo / t["plan"]
            if not g or g["plan_sha256"] != M.AIMS.sha(plan):
                bad.append(f"{t['tid']}: the gaps were not measured for this plan")
            elif sorted(g["with_the_angle"]) != sorted(M.AIMS.aims.expected(read(plan))):
                bad.append(f"{t['tid']}: a turned target was not measured")
            elif g["with_the_angle"] and not g["paths_after_an_aimed_receive"] and not any("NOT REACHED" in x for x in g["to_ask_about"]):
                bad.append(f"{t['tid']}: the paths after the aimed receives were not measured")
            else:
                low = [k for k, v in g["with_the_angle"].items() if v is None or v < LEAST_GAP_MM]
                if any(not any(f"turned target of receive {k}:" in x for x in g["to_ask_about"]) for k in low):
                    bad.append(f"{t['tid']}: the gap file contradicts itself: a turned target below {LEAST_GAP_MM:g} mm or not reached is not named")
                named += [f"{t['tid']}: {x}" for x in g["to_ask_about"]]
    except (M.Stop, SystemExit, OSError, KeyError, ValueError, TypeError) as e:
        bad.append(f"{type(e).__name__}: {e}")
    return bad, named


def problems(here: Path = HERE, repo: Path = REPO, start: str = "", go_on: str = "", today=None, also_log: Path | None = None, freeze: str = "") -> list:
    bad, named = look(here, repo, freeze)
    if bad or not named and not go_on:
        return bad
    if not named:
        return [f"{go_on} is given, but no gap has to be accepted"]
    g, p = checksums(here, repo)
    try:
        if not go_on:
            raise ValueError("no row accepts them")
        for log in (repo / "docs/DECISION_LOG.md", *([also_log] if also_log else [])):
            A.gaps_accepted(log.read_text(encoding="utf-8"), go_on, start, g, p, len(named), today)
    except (ValueError, OSError) as e:
        return [*named, f"touching, not reached, not measured or below {LEAST_GAP_MM:g} mm: the user decides ({e}). If he accepts them, his row begins: **D-3 may go on with its gaps as measured:** gap file `{g}`, plans `{p}`, {len(named)} named."]
    return []


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", nargs="?", choices=["plans"])
    ap.add_argument("--freeze", default="", help="the freeze commit, all 40 digits")
    ap.add_argument("--start", default="")
    ap.add_argument("--go-on", default="")
    ap.add_argument("--also-log", type=Path, help="the log on GitHub's main: the row has to hold there, too")
    a = ap.parse_args(argv)
    if a.what:
        print(" ".join(t["plan"] for t in read(HERE / "trials.json")["trials"]))
        return 0
    bad = problems(start=a.start, go_on=a.go_on, also_log=a.also_log, freeze=a.freeze)
    print("READY" + (f" ({a.go_on} accepts the named gaps)" if a.go_on else "") if not bad else "NOT READY:\n  " + "\n  ".join(bad if len(bad) <= 20 else [*bad[:19], bad[-1]]))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
