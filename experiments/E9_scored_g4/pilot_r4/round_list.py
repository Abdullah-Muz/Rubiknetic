"""Practice round 4 (PR4): the list of the ten tours, and the checks before the first start. JSON only; no MuJoCo.

  make   --seeds 28173-28182     writes trials.json (refused if it exists): c1 in every tour, no fault, plan seq_<seed + 500000>.json
  beside                         writes beside/angles.json: the second forecast of every aimed turn; NOT READ BY THE ROBOT
  ready  --seeds 28173-28182     exit 0 only if list, plans, angles, gaps and proof run A fit together
  plans                          prints the plans' names
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
E9 = HERE.parent


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


LABEL, HOLD, SEEDS = "PR4", "c1", list(range(28173, 28183))
PLANS = REPO / "experiments/D28_g4_planner/results/compiled/pilot_r4"
LEAST_GAP_MM = 5.0
aims = load("pr4_aim_check", E9 / "aim_check.py")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def read(p: Path):
    return json.loads(p.read_bytes())


def make(seeds: list) -> dict:
    MT = load("pilot_r2_make_trials", E9 / "pilot_r2/make_trials.py")
    if seeds != SEEDS:
        raise SystemExit(f"REFUSED: the list is the whole block {SEEDS[0]}-{SEEDS[-1]}")
    if set(seeds) & (MT.USED_SEEDS | set(range(28151, 28173))) or not all(any(a <= s <= b for a, b in MT.seeds_ok()) for s in seeds):
        raise SystemExit("REFUSED: a seed is used or not allowed")
    doc = MT.build(seeds, PLANS, LABEL, "index", None)
    for t in doc["trials"]:
        t["hold"] = HOLD
    MT.R.load_trials(doc)
    return doc


def beside() -> dict:
    N = read(HERE / "beside/numbers_quarter_turns.json")["fixed_numbers"]
    out = {}
    for s in SEEDS:
        p = read(PLANS / f"seq_{s + 500000}.json")
        out[f"s{s}"] = {"plan_sha256": sha(PLANS / f"seq_{s + 500000}.json"), "flown": aims.expected(p), "second forecast": aims.expected(p, N)}
    return {"what": "NOT READ BY THE ROBOT. 'flown' are the angles of the round, 'second forecast' those of the swinging axis for quarter turns (beside/numbers_quarter_turns.json); degrees in arm A's hand",
            "numbers_sha256": sha(HERE / "beside/numbers_quarter_turns.json"), "aim_numbers_sha256": aims.REGISTERED, "tours": out}


def problems(seeds: list) -> list:
    bad, T = [], HERE / "trials.json"
    if not T.is_file():
        return ["trials.json is missing"]
    ts = read(T)["trials"]
    if [t["seed"] for t in ts] != seeds or seeds != SEEDS:
        bad.append("not the whole block of seeds in order")
    for t in ts:
        want = {"exp": LABEL, "hold": HOLD, "fault": None, "scored": False, "draw_seed": t["seed"] + 500000, "r": 0, "tid": f"s{t['seed']}", "plan": f"{PLANS.relative_to(REPO).as_posix()}/seq_{t['seed'] + 500000}.json"}
        bad += [f"{t['tid']}: {k} is {t.get(k)!r}" for k, v in want.items() if t.get(k) != v]
    try:
        if read(HERE / "beside/angles.json") != beside():
            bad.append("beside/angles.json does not follow from plans and numbers")
        gate = read(HERE / "plan_check.json")["per_seed"]
        bad += [f"round 3's gate fails or was not run: {s}" for s in seeds if gate.get(str(s), {}).get("gates_failed") != []]
        gaps = read(HERE / "gaps.json")["plans"]
        for t in ts:
            g, plan = gaps.get(str(t["draw_seed"])), REPO / t["plan"]
            if not g or g["plan_sha256"] != sha(plan):
                bad.append(f"{t['tid']}: the gaps were not measured for this plan")
            elif sorted(g["with_the_angle"]) != sorted(aims.expected(read(plan))):
                bad.append(f"{t['tid']}: a turned target was not measured")
            elif g["with_the_angle"] and not g["paths_after_an_aimed_receive"]:
                bad.append(f"{t['tid']}: the paths after the aimed receives were not measured")
            elif g["to_ask_about"] or any(v is None or v < LEAST_GAP_MM for v in g["with_the_angle"].values()):
                bad.append(f"{t['tid']}: a contact or a gap below {LEAST_GAP_MM:g} mm: the user decides")
        a = read(HERE / "proof_a/RESULT.json")
        if a["word"] != "EQUAL" or a["programs"] != programs():
            bad.append("proof run A is not EQUAL, or it was flown with other programs")
    except (OSError, KeyError, ValueError, TypeError) as e:
        bad.append(f"{type(e).__name__}: {e}")
    return bad


def programs() -> dict:
    """Checksums of the files that move the robot, as listed in tools/post_pilot_check.py."""
    C = load("pr4_controller", REPO / "tools/post_pilot_check.py").CONTROLLER_PATHS
    out = {}
    for c in C:
        p = REPO / c
        for f in (sorted(x for x in p.rglob("*.py")) if p.is_dir() else [p]):
            out[f.relative_to(REPO).as_posix()] = sha(f)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["make", "beside", "ready", "plans"])
    ap.add_argument("--seeds", default="28173-28182")
    a = ap.parse_args()
    lo, hi = (int(x) for x in a.seeds.split("-"))
    if a.what == "plans":
        print(" ".join(t["plan"] for t in read(HERE / "trials.json")["trials"]))
        return 0
    if a.what == "ready":
        bad = problems(list(range(lo, hi + 1)))
        print("READY" if not bad else "NOT READY:\n  " + "\n  ".join(bad[:20]))
        return 1 if bad else 0
    out, doc = (HERE / "trials.json", make(list(range(lo, hi + 1)))) if a.what == "make" else (HERE / "beside/angles.json", beside())
    with open(out, "x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(doc, indent=1) + "\n")
    print("written:", out.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
