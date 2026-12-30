"""D-3: the gaps of the five plans, measured as for practice round 4 (its programs, unchanged) and joined by the same rule: touching, not measured, not reached or below 5 mm is named, and the work stops for the user. Static geometry; no simulation step.

  tools DIR                                            the three measuring programs of P-274 as they were at round 4's launch, taken from git: the freeze may bring newer ones, and these two halves must come from the same version
  measure  --tools DIR --out FILE                      needs MuJoCo: arm A's way to every turned target and what follows (pilot_r4/gaps_aimed.py)
  together --aimed FILE --paths FILE --out FILE        JSON only

Added here: a named gap that lies behind the operation at which the robot is to stop (TF2 to TF5) is marked "never flown"; it is named all the same.
NOT MEASURED: in the faulted turn of TF3 arm B goes in 25 mm instead of the planned 14 mm (seq_tour.py, TF3_INSERTION); that is the fault itself.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
R4 = HERE.parent / "pilot_r4"
D64 = "experiments/D64_scored_plan_checks"
PROGRAMS = ("gap_check.py", "gap_measure.py", "plan_table.py")
LAUNCH = "15f7ade005b271921b171b90ddaba53b8ac4451c"
PLANS = REPO / "experiments/D28_g4_planner/results/compiled/smoke_d3"
SEEDS = [28135, 28137, 28139, 28141, 28143]


def round4():
    """Round 4's program, set to the five plans."""
    spec = importlib.util.spec_from_file_location("d3_round4_gaps", R4 / "gaps_aimed.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.RL.PLANS, m.RL.SEEDS = PLANS, list(SEEDS)
    return m


def fetch(folder: Path, repo: Path = REPO) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for f in PROGRAMS:
        b = subprocess.run(["git", "--no-optional-locks", "-C", str(repo), "show", f"{LAUNCH}:{D64}/{f}"], capture_output=True, check=True).stdout
        (folder / f).write_bytes(b)
    check(folder)


def check(folder: Path) -> None:
    got = {f: hashlib.sha256((folder / f).read_bytes().replace(b"\r\n", b"\n")).hexdigest() for f in PROGRAMS}
    if hashlib.sha256(json.dumps(got, sort_keys=True, separators=(",", ":")).encode()).hexdigest() != round4().PATHS_PIN:
        raise SystemExit("REFUSED: these are not the measuring programs of P-274")


def measure(folder: Path, out: Path) -> int:
    check(folder)
    G = round4()
    import gaps_after
    gaps_after.D64 = folder.resolve()
    return G.measure(out)


def step_of(name: str, ops: list) -> int | None:
    """The operation that a named gap belongs to."""
    if m := re.search(r"step (\d+)", name):
        return int(m[1])
    if m := re.search(r"receive (\d+)", name):
        return [i for i, o in enumerate(ops) if o["op"] in ("a_receive", "b_receive")][int(m[1]) - 1]
    return None


def mark(doc: dict, trials: list, plan_of) -> dict:
    """Marks what lies behind the operation of the planned stop."""
    for t in trials:
        p, ops = doc["plans"][str(t["draw_seed"])], plan_of(t)["ops"]
        steps = {x: step_of(x, ops) for x in p["to_ask_about"]}
        p["never_flown_if_the_robot_stops_as_planned"] = [x for x, i in steps.items() if t["fault"] != "TF1" and i is not None and i > t["fault_op"]]
        p["fault"], p["fault_op"] = t["fault"], t["fault_op"]
    late = {f"{d}: {x}" for d, p in doc["plans"].items() for x in p.get("never_flown_if_the_robot_stops_as_planned", [])}
    doc["to_ask_about"] = [x + (" (behind the planned stop: never flown if the robot stops)" if x in late else "") for x in doc["to_ask_about"]]
    return doc


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["tools", "measure", "together"])
    ap.add_argument("folder", nargs="?", type=Path)
    for x in ("--tools", "--out", "--aimed", "--paths"):
        ap.add_argument(x, type=Path)
    a = ap.parse_args(argv)
    if a.what == "tools":
        fetch(a.folder)
        return 0
    if a.what == "measure":
        return measure(a.tools, a.out)
    G, read = round4(), lambda p: json.loads(p.read_bytes())
    doc = mark(G.together(read(a.aimed), read(a.paths)), read(HERE / "trials.json")["trials"], lambda t: read(REPO / t["plan"]))
    with open(a.out, "x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(doc, indent=1) + "\n")
    print("ALL GAPS IN ORDER" if not doc["to_ask_about"] else "STOP, THE USER DECIDES:\n  " + "\n  ".join(doc["to_ask_about"]))
    return 1 if doc["to_ask_about"] else 0


if __name__ == "__main__":
    sys.exit(main())
