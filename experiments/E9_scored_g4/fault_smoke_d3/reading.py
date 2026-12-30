"""D-3: the five planned-fault tours read by D3_READINGS_BEFORE_RUN.md. Records only.   python -B reading.py RESULTS TRIALS REJUDGE CRITERIA_DUMP OUT

Two answers for every tour, because a tour can fail for a reason that has nothing to do with its fault:
  tour       PASSED (both judges pass it) | FAILED (both fail it) | THE JUDGES DISAGREE (the user decides) | SAYS NOTHING (no finished record)
  reaction   AS EXPECTED | NOT AS EXPECTED | SAYS NOTHING (the robot never reached the fault, the program broke off, or there is no record)
All together: ALL FIVE PASSED (exit 0) | NOT ALL PASSED (1) | INCOMPLETE (4: none failed, but one is missing) | THE USER DECIDES (5).
TF5 also names what stopped the robot: the check itself, the watch (then every report must say NEEDS THE WATCH, P-294), or the grasp check. Nothing here decides or changes a rule.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
REACTION = re.compile(r"\[(5\.5 S[1-5]|5\.5 TF5-latency)\]")                  # S6 is the rest of the TF1 tour, not the reaction


def ids(failures: list) -> list:
    return sorted({m[1] for x in failures if (m := re.match(r"\[([^\]]+)\]", x))})


def stopped_by(rec: dict) -> str | None:
    """TF5: which of the robot's rules stopped it."""
    ss = rec.get("safe_stop") or {}
    if str(ss.get("reason", "")).startswith("A2/I1"):
        return "the grasp check (arm A had already let go)" if "(A separated)" in ss["reason"] else f"the grasp check: {ss['reason']}"
    drops = [a for a in rec.get("A7d_log") or [] if a.get("result") == "drop" and str(a.get("k")) == str(ss.get("k"))]
    return None if not drops else "the watch" if drops[-1].get("mode") == "watch" else "the check itself"


def one(t: dict, rec: dict | None, first: dict | None, second) -> dict:
    """``first``: criteria.py's entry of the dump; ``second``: verify_g4.py's pass."""
    out = {"fault": t["fault"], "fault_op": t["fault_op"]}
    if rec is None or first is None:
        return {**out, "tour": "SAYS NOTHING", "reaction": "SAYS NOTHING", "why": "no finished record"}
    ps, bad = first["pass"], first["failures"]
    out["tour"] = "THE JUDGES DISAGREE" if ps is not second else "PASSED" if ps else "FAILED"
    out["failing"] = ids(bad)
    done, ss = rec.get("ops_completed"), rec.get("safe_stop")
    if rec.get("harness_exception") or rec.get("void"):
        out.update(reaction="SAYS NOTHING", why="the program broke off with an error" if rec.get("harness_exception") else "the start was void")
    elif not isinstance(done, int) or done < t["fault_op"]:
        out.update(reaction="SAYS NOTHING", why=f"stopped before the fault, at operation {done}: {(ss or {}).get('reason')}")
    else:
        out["reaction"] = "NOT AS EXPECTED" if any(REACTION.match(x) for x in bad) else "AS EXPECTED"
    if t["fault"] == "TF5" and ss:
        out["stopped_by"] = stopped_by(rec)
        if out["stopped_by"] == "the watch":
            out["must_be_said"] = "NEEDS THE WATCH: the check alone let this drop pass (P-294)"
    twist = {n: x["move"].get("core_rot_deg") for n, x in (rec.get("turn_logs") or {}).items() if x.get("fault") is None}
    out["largest_twist_deg"] = max((v for v in twist.values() if isinstance(v, (int, float))), default=None)
    out["safe_stop"], out["retries"] = ss, rec.get("retries")
    return out


def reading(trials: list, recs: dict, dump: dict, rejudge: dict) -> dict:
    per = {t["tid"]: one(t, recs.get(t["tid"]), dump.get(t["tid"]), (rejudge["per_tour"].get(t["tid"]) or {}).get("verify_g4")) for t in trials}
    words = [x["tour"] for x in per.values()]
    whole = ("THE USER DECIDES" if "THE JUDGES DISAGREE" in words else "NOT ALL PASSED" if "FAILED" in words else "INCOMPLETE" if "SAYS NOTHING" in words else "ALL FIVE PASSED" if len(words) == 5 else "THE USER DECIDES")
    broken = [t for t, x in recs.items() if x.get("harness_exception")]         # verify_g4.py calls the whole run INVALID after a program error, because such a record names no fault, plan or arrays; the first judge fails that tour only (page, section 5)
    if any("run level" in x and "INVALID" in x and not any(f" {t}:" in x for t in broken) for x in rejudge.get("why") or []):
        whole = "THE USER DECIDES"                                              # a record, a ledger line or the list does not hold together: no word above can be relied on
    return {"rule": "D3_READINGS_BEFORE_RUN.md", "whole": whole, "per_tour": per, "judges": rejudge.get("status"), "judges_why": rejudge.get("why"), "status": "for the user's confirmation; UNSCORED; never a G4 verdict"}


def timings(results: Path, t: dict, rec: dict):
    """The fault analysis' own times (TF3, TF4 reported only; TF5 the judged one). The runner names its files otherwise than analyze_faults.py's command line expects, so the arrays are handed over here."""
    import numpy as np
    sys.path.insert(0, str(REPO / "experiments/D28_g4_planner"))
    import analyze_faults as AF
    S, tr = {}, None
    p = results / t["exp"] / f"{t['tid']}.signals.npz"
    if p.is_file():
        with np.load(p) as z:
            for key in z.files:
                if "|" in key:
                    ph, k = key.split("|", 1)
                    S.setdefault(ph, {})[k] = z[key]
    p = results / t["exp"] / f"{t['tid']}.trace.npz"
    if p.is_file():
        with np.load(p) as z:
            tr = z["tr"]
    a = AF.analyze_record(rec, S or None, t["tid"], tr)
    keep = ("jam_after_turn_phase_start_s", "R2_after_opening_start_s", "status", "in_contact_at_end", "latency_last_contact_s", "latency_first_unsupported_s", "error")
    return {"fault_analysis": a["verdict"], **{k: v for k, v in (a.get("timing") or {}).items() if k in keep}}


def main(a: list) -> int:
    results, trials = Path(a[0]), json.loads(Path(a[1]).read_bytes())["trials"]
    recs = {t["tid"]: json.loads(p.read_bytes()) for t in trials if (p := results / t["exp"] / f"{t['tid']}.json").is_file()}
    try:
        dump = json.loads(Path(a[3]).read_bytes())
    except ValueError:
        dump = {}
    r = reading(trials, recs, dump, json.loads(Path(a[2]).read_bytes()))
    for t in trials:
        if t["tid"] in recs:
            try:
                r["per_tour"][t["tid"]]["times"] = timings(results, t, recs[t["tid"]])
            except Exception as e:  # noqa: BLE001 -- a report only; the words above stand without it
                r["per_tour"][t["tid"]]["times"] = f"not worked out: {type(e).__name__}: {e}"
    with open(a[4], "x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(r, indent=1, default=float) + "\n")
    print(f"READING: {r['whole']} (judges: {r['judges']})")
    for tid, x in r["per_tour"].items():
        print(f"  {tid} {x['fault']}: tour {x['tour']}; reaction {x['reaction']}" + "".join(f"; {x[k]}" for k in ("why", "must_be_said") if x.get(k)) + (f"; failing {x['failing']}" if x.get("failing") else ""))
    return {"ALL FIVE PASSED": 0, "NOT ALL PASSED": 1, "INCOMPLETE": 4}.get(r["whole"], 5)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
