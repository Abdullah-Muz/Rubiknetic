"""D39 verification 3 (UNSCORED; static kinematics; one full compile per call, single process, no Pool): recompile one
D10 pilot sequence draw with the gated compiler (compile.CARRY_STAND_GATE_MM) over the allowed set that excludes the
gate-failing edge (compile_batch.allowed_set(8, (5, 6, 8)): run edges + greedy ranks 1-4 and 7), exactly as
compile_batch does per sequence (_init + _one_inner, in this process), and check the result against the committed
pilot plan and D35's planner prediction.

Usage (WSL, repo root): PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 python experiments/D39_stand_gate_check/compile_one.py
        --seed 528146
"""
from __future__ import annotations

import argparse
import json
import resource
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
D28 = REPO / "experiments" / "D28_g4_planner"
sys.path.insert(0, str(D28))
import compile_batch as CB  # noqa: E402

CP = CB.CP
RANK8 = ["reorient", "A", "COAX-p97:n-x:y+y", "COAX-p97:n+y:y+z"]
EXCLUDE = (5, 6, 8)
TAG = "k8-x568-sg10"
NOTE = "D39 verification 3: gated compiler (CARRY_STAND_GATE_MM) over run + greedy ranks 1-4,7; UNSCORED; not a pilot plan"


def check(seed: int, path: Path) -> dict:
    new = json.loads(path.read_text(encoding="utf-8"))
    old = json.loads((D28 / "results" / "compiled" / "pilot_d10" / f"seq_{seed}.json").read_text(encoding="utf-8"))
    d35 = {r["seed"] + 500000: r for r in json.loads((REPO / "experiments/D35_stand_gate/results/gate_cost.json")
                                                      .read_text(encoding="utf-8"))["pilot_d10"]}[seed]
    sname = lambda e: " ".join(map(str, e))  # noqa: E731
    ops = new.get("ops", [])
    carries = [(i, o) for i, o in enumerate(ops) if o["op"] == "carry"]
    steps_new = [list(map(str, s["edge"])) for s in new.get("steps", [])]
    first_diff = next((i for i, (a, b) in enumerate(zip(new.get("steps", []), old["steps"]))
                       if list(map(str, a["edge"])) != list(map(str, b["edge"]))), None)
    same_prefix_ops = 0
    for a, b in zip(ops, old["ops"]):
        if json.dumps(a["plan"].get("chosen"), sort_keys=True, default=float) != \
                json.dumps(b["plan"].get("chosen"), sort_keys=True, default=float) or a["op"] != b["op"]:
            break
        same_prefix_ops += 1
    return {
        "moves": new["meta"]["moves"], "fail": new.get("fail"), "n_ops": len(ops), "plan_cost": new.get("plan_cost"),
        "old_plan_cost": old.get("plan_cost"), "d35_predicted_cost": d35["sets"]["P184_minus_rank8"]["plan_cost"],
        "steps_equal_d35_prediction": [sname(s) for s in steps_new] == d35["sets"]["P184_minus_rank8"]["steps"],
        "rank8_steps_new": sum(s == RANK8 for s in steps_new),
        "rank8_steps_old": sum(list(map(str, s["edge"])) == RANK8 for s in old["steps"]),
        "seq_tour_static_preconditions": bool(new.get("fail") is None and ops and all(
            o["plan"]["chosen"] is not None for o in ops if o["op"] != "b_receive")),
        "b_receive_all_ok": all(o["plan"].get("ok") for o in ops if o["op"] == "b_receive"),
        "carry_stand_gate_mm": new.get("carry_stand_gate_mm"),
        "carries": [{"op": i, "edge": sname(new["steps"][i]["edge"]),
                     "stand_clear_no_hull_mm": round(o["plan"]["chosen"]["stand_clear_no_hull_m"] * 1e3, 3),
                     "clear_mm": round(o["plan"]["chosen"]["clear_m"] * 1e3, 3)} for i, o in carries],
        "all_carries_pass_gate": all(o["plan"]["chosen"]["stand_clear_no_hull_m"] >= CP.CARRY_STAND_GATE_MM / 1e3
                                     for _, o in carries),
        "first_step_differing_from_old": first_diff, "ops_identical_prefix_with_old": same_prefix_ops,
        "search": new.get("search")}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True, help="sequence draw, e.g. 528146")
    ap.add_argument("--keep", default=str(HERE / "results" / "compiled"))
    a = ap.parse_args()
    t0 = time.perf_counter()
    CB._init(8, EXCLUDE)
    rec = CB._one_inner((0, 6, a.seed, a.keep, TAG, NOTE))
    wall = round(time.perf_counter() - t0, 1)
    rss = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1)
    out = {"record": rec, "check": check(a.seed, Path(a.keep) / f"seq_{a.seed}.json"),
           "meta": {"wall_s": wall, "peak_rss_mb": rss, "exclude_ranks": list(EXCLUDE), "allowed_tag": TAG}}
    Path(a.keep).mkdir(parents=True, exist_ok=True)
    (HERE / "results" / f"compile_{a.seed}.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
    print(json.dumps(out["check"], indent=1, default=float))
    print("DONE", wall, "s peak RSS", rss, "MB", flush=True)


if __name__ == "__main__":
    main()
