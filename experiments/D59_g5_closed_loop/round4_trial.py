"""D59: trial of the blind-test tool on round 4, and the renewed table of the usual slide (user, 2026-12-31, P-308: way 1; points B2, B4, B5 of BLIND_TEST_SLIDE_CHOICE_DRAFT.md). DEVELOPMENT; UNSCORED. No MuJoCo;
records are only read. This program was committed before it was run for the first time.

  PYTHONPATH=src python -B round4_trial.py --repo MAIN [--write]        MAIN: checkout with the records of D10, PR2, PR3 and PR4 and with the robot model

  1. the old numbers (2026-12-24) against round 4, through the tool itself: only its three names for the run (mode, block, tours) are set to round 4
  2. the same with a made-up slide of 0.6 mm in one grasp of one tour, along each axis of the gripper: must be FAIL
  3. rule for joining (B5): is any carry of a known kind more than 0.5 mm or 0.5 degrees beside the old table? Then nothing is joined and nothing is written: back to the user
  4. the old table must come out again, number by number, from D10, PR2 and PR3
  5. the renewed table from D10, PR2, PR3 and PR4 by the same functions; --write saves results/slide_table_renewed.json
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path

sys.modules["mujoco"] = None
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402

import blind_slide_test as B  # noqa: E402
import carry_slide_study as C  # noqa: E402
import expected_slide as X  # noqa: E402

E9 = "experiments/E9_scored_g4"
ROUNDS = {"D10": "pilot_d10", "PR2": "pilot_r2", "PR3": "pilot_r3", "PR4": "pilot_r4"}
numbers = lambda kinds: hashlib.sha256(json.dumps(kinds, sort_keys=True, separators=(",", ":")).encode()).hexdigest()  # noqa: E731


def folder(repo: Path, name: str) -> Path:
    return repo / E9 / ROUNDS[name] / "run/results" / name


def rows_of(repo: Path, names) -> tuple[list, list, dict]:
    tours, sums = {}, {}
    for n in names:
        for f in sorted(folder(repo, n).glob("s*.json")):
            raw = f.read_bytes()
            rec = json.loads(raw)
            plan = (repo / "experiments" / rec["plan"].split("/experiments/", 1)[1]).read_bytes()
            if "plan_sha256" in rec and hashlib.sha256(plan).hexdigest() != rec["plan_sha256"]:
                raise SystemExit(f"{f.stem}: another plan than the one that was flown")
            tours[rec["trial_id"]], sums[f.stem] = C.looks(rec, json.loads(plan)), hashlib.sha256(raw).hexdigest()
    return [r for r in C.slides(tours) if not r["lost"]], sorted(tours), sums


def shifted(axis: int, tour: str):
    """The reader of the tool, but in one tour the cube lies 0.6 mm further in the hand from the first carry on, as long as this grasp lasts."""
    real = B.carries_of

    def read(rec, plan):
        if rec["trial_id"] == tour:
            rec = copy.deepcopy(rec)
            grasp = next(g for g in C.looks(rec, plan) if any(x["carried"] for x in g))
            for x in grasp[next(n for n, x in enumerate(grasp) if x["carried"]):]:
                rec["phase_end_core_pose"][x["phase"]]["A"]["p_mm"][axis] += 0.6
        return real(rec, plan)
    return read


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    records = folder(a.repo, "PR4")
    man = json.loads((records.parent / "MANIFEST.json").read_text())
    B.MODE, B.BLOCK, B.SEEDS = "smoke", "PR4", tuple(sorted(x["seed"] for x in man["trials"]))
    out = {"1_old_numbers_against_round_4": B.test_of(records, a.repo, B.BESIDE)}
    real, made_up = B.carries_of, {}
    for axis in range(3):
        B.carries_of = shifted(axis, "s28176")
        r = B.test_of(records, a.repo, B.BESIDE)
        made_up["xyz"[axis]] = {k: r.get(k) for k in ("result", "beside_the_line", "most_mm", "why")}
        B.carries_of = real
    out["2_made_up_slide_of_0.6_mm"] = made_up
    old = json.loads(B.BESIDE[0].read_text())
    t = X.Table(old["kinds"])
    rows4, tours4, sums4 = rows_of(a.repo, ["PR4"])
    off = [(float(np.linalg.norm(r["mm"] - t.rows[r["kind"]][0])), float(np.linalg.norm(r["deg"] - t.rows[r["kind"]][1])), r["tour"], r["phase"], r["kind"]) for r in rows4 if r["kind"] in t.rows]
    join = bool(off) and all(x[0] <= 0.5 and x[1] <= 0.5 for x in off)
    out["3_joining"] = {"carries": len(rows4), "of_a_known_kind": len(off), "mm_median_most": [round(float(f([x[0] for x in off])), 3) for f in (np.median, max)], "deg_median_most": [round(float(f([x[1] for x in off])), 3) for f in (np.median, max)],
                        "farthest": [max(off)[2:], max(off, key=lambda x: x[1])[2:]], "joined": join}
    rows, tours, sums = rows_of(a.repo, ["D10", "PR2", "PR3"])
    same = numbers(C.table(rows)) == numbers(old["kinds"]) and sums == old["records_sha256"]
    out["4_old_table_comes_out_again"] = same
    good = same and join and all(x["result"] == "FAIL" for x in made_up.values()) and out["1_old_numbers_against_round_4"]["result"] in ("PASS", "FAIL")
    if good:
        kinds = C.table(rows + rows4)
        now = X.settings_now(a.repo)
        why = X.problems(old, now)
        new = {**{k: old[k] for k in now}, "records_sha256": {**sums, **sums4}, "note": "usual slide of the cube in arm A's gripper in a carry, gripper frame; from the records of D10, PR2, PR3 and PR4; DEVELOPMENT; blind test: P-308",
               "tours": sorted(tours + tours4), "kinds": kinds}
        raw = (json.dumps(new, indent=1) + "\n").encode()
        moved = {k: [round(float(np.linalg.norm(np.subtract(kinds[k][f], old["kinds"][k][f]))), 3) for f in ("slide_mm", "turn_deg")] if k in old["kinds"] else "new" for k in kinds}
        out["5_renewed_table"] = {"other_robot_or_program": why, "file_sha256": hashlib.sha256(raw).hexdigest(), "numbers_sha256": numbers(kinds), "carries_and_tours": {k: [v["carries"], v["tours"]] for k, v in kinds.items()},
                                  "used": sorted(X.Table(kinds).rows), "moved_mm_deg": moved, "farthest_from_mean_mm_deg": {k: v["farthest_from_mean_mm_deg"] for k, v in kinds.items()}}
        if a.write and not why:
            B.DECIDES[0].write_bytes(raw)
        good = not why
    print(json.dumps(out, indent=1))
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
