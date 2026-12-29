"""Practice round 4 (PR4), proof run A: aiming tour 887114 of step 3, flown again with the round's program, both switches on. DEVELOPMENT; UNSCORED.

At its first release the check is told ONCE "no load", so that the more patient drop check (way 4) must act. Everything else must be step 3's flight bit for bit. That shows in one run: the program turns the hand exactly as step 3's program did
(its angles come from the program itself, not from a list); a look that waits changes no motion; and the new log of the turns changes nothing either.

  dry   --step3 DIR              every input, no simulation, MuJoCo is not loaded
  run   --step3 DIR --out DIR    the flight (about 2.4 hours), saved, then compared; writes RESULT.json beside this file
  read  --step3 DIR --out DIR    only the comparison, from saved files
Exit codes: 0 EQUAL; 1 DIFFERENT (no round: main stays as it is, back to the coordinator and the user); 2 refused; 5 the program broke off.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
import round_list as RL  # noqa: E402

NUMBER, PLAN = 887114, HERE / "proof_a/seq_887114.json"
RECORD = {"SEALED_tour.json": "328f239de742d323e5323f17ec428e307a50d8ede8e1c371bd8dc0f3bb1d3742", "SEALED_tour.trace.npz": "19f5dbe6be6f479df12f2c62d6f17cec6010783639842dc2405ee65cc3d9d947",
          "SEALED_tour.signals.npz": "4f88bd0edb4bb3e140e5fd547e30e45338d795b33b9040d9ed2b9d9e6117dffc"}
NOT_FLOWN = {"plan", "failure_reason", "tid", "number", "draw_seed", "row", "unscored", "plan_sha256", "table_sha256", "aimed_at", "scored", "smoke", "experiment", "trial_id", "wall_s", "peak_rss_mb", "aim", "turn_places"}   # names, times, and what only one of the two writes down
MAX_DIFFERENCES = 20


def same(a, b, where="", out=None) -> list:
    """Every difference between two records, as places."""
    out = [] if out is None else out
    if len(out) >= MAX_DIFFERENCES:
        return out
    if isinstance(a, dict) and isinstance(b, dict):
        out += [f"{where}/{k}: only in one of them" for k in sorted(set(a) ^ set(b))]
        for k in sorted(set(a) & set(b)):
            same(a[k], b[k], f"{where}/{k}", out)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            out.append(f"{where}: {len(a)} and {len(b)} entries")
        for i, (x, y) in enumerate(zip(a, b)):
            same(x, y, f"{where}[{i}]", out)
    elif type(a) is not type(b) or not (a == b or a != a and b != b):
        out.append(f"{where}: {str(a)[:60]} and {str(b)[:60]}")
    return out


def releases(rec: dict, first: int) -> tuple[dict, list]:
    """(the record without the first release's look and the new entries, that release's entries)."""
    rec = json.loads(json.dumps(rec))
    mine = [a for a in rec["A7d_log"] if a["k"] == first]
    rec["A7d_log"] = [a for a in rec["A7d_log"] if a["k"] != first]
    rec["handoff_logs"][str(first)].pop("A7d", None)
    for a in rec["A7d_log"] + [x for h in rec["handoff_logs"].values() for x in h.get("A7d", [])]:
        a.pop("present_rule", None)
    for k in ("A7d_fingers", "aim"):
        rec["online_rules"].pop(k, None)
    return {k: v for k, v in rec.items() if k not in NOT_FLOWN}, mine


def judges_say(rec: dict, first: int) -> list:
    """Both G4 judges read the record that the new program has written; what they may refuse was fixed before the flight, everything else is a difference.
      5.2 core-rot, 5.4 missed-detections   turn t16 (F2) twists the cube by 2.12 degrees, as in step 3
      8 thresholds, at the first release    the check was told something false there: its answer does not fit its numbers
      5.4 sequence (second judge)           a development number: the draw is the number itself, not seed + 500000"""
    sys.path[:0] = [str(REPO), str(REPO / "src"), str(REPO / "tools")]
    C, V = RL.load("pr4_criteria", RL.E9 / "criteria.py"), RL.load("pr4_verify_g4", REPO / "tools/verify_g4.py")
    t = {"exp": "PROOF_A", "tid": f"d{NUMBER}", "seed": NUMBER, "draw_seed": NUMBER, "r": 0, "hold": "c1", "sequence": RL.read(PLAN)["meta"]["moves"], "plan": PLAN.relative_to(REPO).as_posix(), "fault": None, "fault_op": None, "scored": False}
    a = C.evaluate_record(rec, draw_seed=NUMBER, expected_moves=t["sequence"], aim_angles=RL.aims.expected_of_file(PLAN), exp="PROOF_A")["failures"]
    b = [f"[{i}] {x}" for i, x in V.judge_record(rec, t, "smoke", None, V.aim_of_trial(REPO, t))["failures"]]
    may = {"5.2 core-rot": "t16", "5.4 missed-detections": "'t16'", "8 thresholds": f"A7d k={first}"}                          # followed by a colon or a space, so that 1 is not 11
    bad = []
    for who, said, allowed in (("criteria.py", a, may), ("verify_g4.py", b, {**may, "8 thresholds": f"A7d at handoff {first}", "5.4 sequence": f"draw seed {NUMBER} != {NUMBER} + 500000"})):
        ids = {x[1:].split("]")[0] for x in said}
        bad += [f"{who} refuses: {x[:150]}" for x in said if (w := allowed.get(x[1:].split("]")[0])) is None or not (x.split("] ", 1)[1].startswith((f"{w}:", f"{w} ")) if w.startswith("A7d") else w in x)]
        bad += [f"{who} should have refused {i} and did not" for i in allowed if i not in ids]
    return bad


def compare(old: dict, new: dict, old_arrays: dict, new_arrays: dict) -> list:
    bad, first = [], old["A7d_log"][0]["k"]
    a, was = releases(old, first)
    b, now = releases(new, first)
    bad += same(a, b)
    if (new.get("aim") or {}).get("angles_deg") is None or {f"t{k}": [x + 0.0 for x in v] for k, v in new["aim"]["angles_deg"].items()} != {k: [x + 0.0 for x in v] for k, v in old["aimed_at"].items()}:
        bad.append("the program's own angles are not step 3's")
    w = (now[0].get("windows") or [{}]) if now else [{}]
    if not (now and now[0].get("result") == "ok" and now[0].get("fingers_waited") == 1 and (now[0].get("present_rule") or {}).get("result") == "drop" and len(w) == len(was[0]["windows"]) + 1
            and w[0].get("decision") == "recheck" and all(w[0].get(k) == was[0]["windows"][0][k] for k in ("t0", "t1", "mean_N", "slope_N_s", "apB_mm"))):
        bad.append(f"release {first}: the check did not wait once and then say ok")
    elif not (w[-1].get("decision") == "ok" and w[-1].get("mean_N", 0) >= 0.11 and now[0].get("mean_N") == w[-1]["mean_N"]):                # P-198: at least 0.11 N
        bad.append(f"release {first}: the second look said ok without a load of 0.11 N: {w[-1]}")
    if new["online_rules"].get("A7d_fingers") is not True or new["online_rules"].get("aim") != RL.aims.REGISTERED:
        bad.append("the two switches are not named with the registered values")
    if set((new.get("aim") or {}).get("not_aimed") or {}) != not_aimed(new["ops"]):
        bad.append("the half turns without an angle are not named rightly")
    then = {a["k"]: a for a in old["A7d_log"]}
    for a in new["A7d_log"] + [x for h in new["handoff_logs"].values() for x in h.get("A7d") or [] if isinstance(x, dict)]:
        o = then.get(a["k"])                                                  # step 3 flew the old rule: its answer is what the new record must call the old rule's
        if a["k"] != first and o and a.get("mode") != "watch" and o.get("mode") != "watch" and not o.get("failsafe") and a.get("present_rule") != {"result": o["result"], "t": o["t_decision"]}:
            bad.append(f"release {a['k']}: the old rule's answer {a.get('present_rule')} is not step 3's {o['result']}, {o['t_decision']}")
    for name in old_arrays:
        x, y = old_arrays[name], new_arrays.get(name, {})
        bad += [f"{name}/{k}: not equal" for k in sorted(set(x) | set(y)) if k not in x or k not in y or x[k].shape != y[k].shape or x[k].dtype != y[k].dtype or x[k].tobytes() != y[k].tobytes()]
    for tag, log in new["turn_logs"].items():
        p = (new.get("turn_places") or {}).get(f"TURN_{tag}")
        n = 8 if log["face"].endswith("2") else 4
        want = ["before the grip", "gripped", *[f"rolled {22.5 * i:g}" for i in range(1, n + 1)], "before opening"]
        if not p or list(p) != want:
            bad.append(f"log of turn {tag}: {list(p or [])}")
        elif p["before the grip"]["cube_R"] != new["phase_end_core_pose"][f"TA_{tag}"]["A"]["R"]:
            bad.append(f"log of turn {tag}: its first place is not the one noted at the end of TA")
        elif not all(len(x["axis_B"]) == 3 and all(np.isfinite(x["axis_B"])) for x in p.values()):
            bad.append(f"log of turn {tag}: arm B's axis is missing")
    return bad[:MAX_DIFFERENCES]


def not_aimed(ops: list) -> set:
    """The half turns without a receive of arm A directly before them."""
    k, out, seen = 0, set(), set()
    for i, o in enumerate(ops):
        k += o in ("a_receive", "b_receive")
        if o.startswith("turn:"):
            tag = f"t{k}"
            while tag in seen:
                tag += "+"
            seen.add(tag)
            if o.endswith("2") and (not i or ops[i - 1] != "a_receive"):
                out.add(tag)
    return out


def arrays_of(folder: Path, stem: str) -> dict:
    out = {}
    for name in ("trace", "signals"):
        with np.load(folder / f"{stem}.{name}.npz") as z:
            out[name] = {k: z[k] for k in z.files}
    return out


def inputs(step3: Path) -> list:
    bad = [f"{n} of step 3 is missing or differs" for n, s in RECORD.items() if not (step3 / n).is_file() or hashlib.sha256((step3 / n).read_bytes()).hexdigest() != s]
    if not bad and json.loads((step3 / "SEALED_tour.json").read_bytes())["plan_sha256"] not in (hashlib.sha256(PLAN.read_bytes()).hexdigest(), RL.sha(PLAN)):
        bad.append("the plan is not the one of step 3")
    if not bad and {f"t{k}": v for k, v in RL.aims.expected(RL.read(PLAN)).items()} != {k: [x + 0.0 for x in v] for k, v in json.loads((step3 / "SEALED_tour.json").read_bytes())["aimed_at"].items()}:
        bad.append("the angles worked out from the plan are not step 3's")
    return bad


def told_once(rule):
    """The drop check's answer, once turned from "ok" into "no load"; the numbers it saw stay in the record."""
    said = []

    def answer(ts, fz):
        dec, mean, slope = rule(ts, fz)
        if not said and dec == "ok":
            said.append(ts[0])
            dec = "drop"
        return dec, mean, slope
    return answer


def fly(out: Path) -> None:
    sys.path.insert(0, str(REPO / "experiments/D28_g4_planner"))
    E = RL.load("pr4_runner", RL.E9 / "run.py")
    import seq_tour as ST
    if Path(ST.__file__).resolve() != REPO / "experiments/D28_g4_planner/seq_tour.py" or not (ST.AIM is True and ST.A7D_FINGERS is True):
        raise SystemExit("REFUSED: not this clone's program, or a switch is off")
    ST.SEEDS_OK = (*ST.SEEDS_OK, (NUMBER, NUMBER))                        # the development tour's number, in this process only
    ST.a7d_window_decision = told_once(ST.a7d_window_decision)
    ST.reset_phase()
    t0 = time.perf_counter()
    try:
        rec, arrays = ST.scored_tour(seed=NUMBER, hold="c1", plan_path=str(PLAN))
    finally:
        ST.TR.MagnetSystem.uninstall()
    rec = json.loads(json.dumps(rec, default=E._jd))
    rec.update(experiment="PROOF_A", wall_s=time.perf_counter() - t0, peak_rss_mb=E.peak_rss_mb(), unscored=True)
    for name, v in arrays.items():
        (out / f"tour.{name}.npz").write_bytes(E.npz_bytes(v))
    (out / "tour.json").write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8", newline="\n")


def read(step3: Path, out: Path) -> int:
    new = json.loads((out / "tour.json").read_bytes())
    bad = compare(json.loads((step3 / "SEALED_tour.json").read_bytes()), new, arrays_of(step3, "SEALED_tour"), arrays_of(out, "tour"))
    bad += judges_say(new, new["A7d_log"][0]["k"])
    doc = {"what": "proof run A: tour 887114 of aiming step 3 with the program of round 4; the first release was told once 'no load'", "word": "DIFFERENT" if bad else "EQUAL", "differences": bad, "wall_s": new["wall_s"], "peak_rss_mb": new["peak_rss_mb"],
           "tour_sha256": {n: hashlib.sha256((out / n).read_bytes()).hexdigest() for n in ("tour.json", "tour.trace.npz", "tour.signals.npz")}, "programs": RL.programs()}
    with open(HERE / "proof_a/RESULT.json", "x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(doc, indent=1) + "\n")
    print(doc["word"] + ("" if not bad else ":\n  " + "\n  ".join(bad)))
    return 1 if bad else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["dry", "run", "read"])
    ap.add_argument("--step3", type=Path, required=True)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    if a.what == "dry":
        sys.modules.setdefault("mujoco", None)
    bad = inputs(a.step3)
    if (HERE / "proof_a/RESULT.json").exists():
        bad.append("proof_a/RESULT.json exists; it is not written over")
    if a.what == "run" and (a.out is None or a.out.exists()):
        bad.append("--out must name a new folder")
    if bad:
        print("REFUSED: " + "; ".join(bad))
        return 2
    if a.what == "dry":
        print("DRY RUN: all inputs are ready; nothing was simulated")
        return 0
    if a.what == "run":
        a.out.mkdir(parents=True)
        try:
            fly(a.out)
        except Exception as e:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            print(f"the program broke off: {type(e).__name__}")
            return 5
    return read(a.step3, a.out)


if __name__ == "__main__":
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    sys.exit(main())
