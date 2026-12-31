"""D-3: the gaps of the five plans, measured by the gap programs of the freeze (D64_scored_plan_checks/gap_check.py, which knows the turned hand, P-277) and read by round 4's rule: touching, not measured, out of reach or below 5 mm is named, and the work stops for the user. No simulation step. ``together`` loads the scene once (MuJoCo, under a minute) to compare it with the measured one; so it has to run in the folder of the measurement.

  programs --freeze COMMIT             exit 0: the three measuring programs that lie here are those of the freeze commit
  together --freeze COMMIT --paths FILE --out FILE     gap_check.py's result of the five plans -> gaps.json, which ready.py reads; exit 1: something is named, 2: refused

Besides round 4's rule: a named gap that lies behind the operation at which the robot is to stop (TF2 to TF5) is marked "never flown"; it is named all the same.
NOT MEASURED: in the faulted turn of TF3 arm B goes in 25 mm instead of the planned 14 mm (seq_tour.py, TF3_INSERTION); that is the fault itself.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
D64 = "experiments/D64_scored_plan_checks"
sys.path.append(str(REPO / D64))
import gap_check as GC  # noqa: E402

LEAST_GAP_MM = GC.NEAR_MM
NAMED = (GC.TOUCH, GC.NOT, GC.OUT)


def programs(freeze: str, repo: Path = REPO) -> list:
    """What differs from the freeze commit."""
    if not re.fullmatch(r"[0-9a-f]{40}", freeze):                              # without it git would compare with its own index, and find nothing
        return ["no freeze commit was given (all 40 digits)"]
    bad = []
    for f in GC.TOOL:
        r = subprocess.run(["git", "--no-optional-locks", "-C", str(repo), "show", f"{freeze}:{D64}/{f}"], capture_output=True)
        if r.returncode or r.stdout.replace(b"\r\n", b"\n") != (repo / D64 / f).read_bytes().replace(b"\r\n", b"\n"):
            bad.append(f"{D64}/{f} is not the version of the freeze commit {freeze[:12]}")
    return bad


def named_of(p: dict, jump: float) -> list:
    """Every path of a plan that stops the work, with its step."""
    out = []
    for r in p["paths"]:
        a = r.get("aim") or {}
        who = {GC.G.TURNED: f"turned target of receive {a.get('receive')}: ", None: ""}.get(a.get("arm_A"), f"after receive {a.get('receive')}, arm A {a.get('arm_A')}: ")
        step = f"{who}step {r['op']}, {r['path']}: "
        if r["word"] == GC.OUT:
            out.append(f"{step}NOT REACHED")
        elif r["word"] in NAMED:
            out.append(step + r["word"])
        elif r.get("start_jump_rad", 0) > jump:
            out.append(f"{step}{GC.NOT}: the way to its first posture")
        elif r["below_5_mm"]:
            out.append(f"{step}{r['word']}, {min(x['mm'] for x in r['below_5_mm'])} mm")
    return out


def inputs_here(repo: Path) -> dict:
    """What a measurement would rest on if it were made here and now: scene, shapes, planner files, programs, versions."""
    return GC.begin(repo, False, True)[2]


def together(body: dict, trials: list, repo: Path, here: dict, freeze: str) -> dict:
    """Refuses (SystemExit) a result that is not a complete measurement of exactly these plans with the programs, scene, shapes, planner files and angles that lie here. ``here``: inputs_here."""
    refuse = lambda why: SystemExit(f"REFUSED: {why}")  # noqa: E731
    if body["kind"] != GC.KIND or body["inputs"]["programs"] != GC.programs():
        raise refuse("the paths were measured by other programs than those that lie here")
    if body["settings"].get("aim") is not True or body["inputs"].get("aim_numbers_sha256") != GC.judges_angles().REGISTERED:
        raise refuse("the paths were not measured with the robot's turned targets (P-277)")
    files, now = body["inputs"].get("planner_files") or {}, here["planner_files"]
    mine = {x for x in now if x.startswith(HERE.relative_to(REPO).as_posix() + "/")}                    # this program itself, loaded beside the planner
    if not files or files != {k: v for k, v in now.items() if k not in mine}:
        raise refuse("the planner's files that lie here are not the ones measured with")
    for k, what in (("scene_sha256", "the scene is another one, or the measurement was made in another folder"), ("files_outside_the_repository", "the robot's shapes are not the ones measured with"), ("versions", "Python, MuJoCo, NumPy or SciPy is another version")):
        if body["inputs"].get(k) != here[k]:
            raise refuse(what)
    if set(body["plans"]) != {t["plan"] for t in trials}:
        raise refuse("the result does not hold exactly the five plans of the list")
    out, ask = {}, []
    for t in trials:
        p, data = body["plans"][t["plan"]], (repo / t["plan"]).read_bytes()
        d, plan = str(t["draw_seed"]), json.loads(data)
        if p["plan_sha256"] != GC.T.sha(data) or str(p["draw"]) != d or p["grip_depth_of_the_trial"] != t["hold"]:
            raise refuse(f"plan {d} was not measured, or is another plan")
        if (bad := GC.aim_problems(p, plan, t["hold"])):
            raise refuse(f"plan {d}: {bad[0]}")
        rows = [r for r in p["paths"] if r["grip_depth"] in (None, t["hold"])]                             # as gap_check.py state_at; what a row says about its use decides nothing
        if len(rows) != len(p["paths"]) or any(r["used_by_trial"] is not True for r in rows):
            raise refuse(f"plan {d}: has paths that are said to belong to no trial; D-3 measures only the grip depth of its tours (--grip-depths trial)")
        if (odd := sorted({str(r["word"]) for r in rows} - set(GC.WORDS))):
            raise refuse(f"plan {d}: unknown words: {', '.join(odd)}")
        named = named_of({"paths": rows}, body["settings"]["jump_named_from_rad"])
        at = lambda k: [r for r in rows if (r.get("aim") or {}).get("receive") == int(k) and r["aim"]["arm_A"] == GC.G.TURNED]  # noqa: E731,B023
        far = lambda k: None if any(r["word"] in (GC.OUT, GC.NOT) for r in at(k)) else min(r["nearest"]["mm"] for r in at(k))  # noqa: E731,B023
        late = {x for x in named if t["fault"] != "TF1" and step_of(x) > t["fault_op"]}
        told = {"below_the_planners_own_limit": [f"step {r['op']}, {r['path']}: {r['nearest']['mm']} mm" for r in rows if r["word"] == GC.BELOW],
                "arm_Bs_open_fingertip_beside_the_cube_mm": min((r["known_open_hand_mm"] for r in rows if r.get("known_open_hand_mm")), default=None)}
        out[d] = {"plan_sha256": p["plan_sha256"], "fault": t["fault"], "fault_op": t["fault_op"], "with_the_angle": {k: far(k) for k in p["aimed_receives"]},
                  "paths_after_an_aimed_receive": sum((r.get("aim") or {}).get("arm_A") in (GC.G.BACK, GC.G.STILL) for r in rows), "named_but_no_reason_to_stop": told,
                  "to_ask_about": named, "never_flown_if_the_robot_stops_as_planned": [x for x in named if x in late]}
        ask += [f"{d}: {x}" + (" (behind the planned stop: never flown if the robot stops)" if x in late else "") for x in named]
    return {"rule": f"touching, not measured, not reached or below {LEAST_GAP_MM:g} mm: the work stops, the user decides; no plan is replaced", "freeze": freeze, "programs": body["inputs"]["programs"], "measured_at_commit": body["commit"], "to_ask_about": ask, "plans": out}


def step_of(name: str) -> int:
    """The operation that a named gap belongs to."""
    return int(re.search(r"step (\d+),", name)[1])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["programs", "together"])
    ap.add_argument("--freeze")
    for x in ("--out", "--paths"):
        ap.add_argument(x, type=Path)
    a = ap.parse_args(argv)
    bad = programs(a.freeze or "")
    if bad or a.what == "programs":
        print("REFUSED:\n  " + "\n  ".join(bad) if bad else "The gap programs are those of the freeze.")
        return 2 if bad else 0
    doc = together(GC.read_result(a.paths), json.loads((HERE / "trials.json").read_bytes())["trials"], REPO, inputs_here(REPO), a.freeze)
    with open(a.out, "x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(doc, indent=1) + "\n")
    print("ALL GAPS IN ORDER" if not doc["to_ask_about"] else "STOP, THE USER DECIDES:\n  " + "\n  ".join(doc["to_ask_about"]))
    return 1 if doc["to_ask_about"] else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except GC.Refused as e:
        print(f"REFUSED: {e}")
        sys.exit(2)
