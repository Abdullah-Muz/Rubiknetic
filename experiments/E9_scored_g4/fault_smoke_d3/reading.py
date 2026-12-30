"""D-3: the five planned-fault tours read by D3_READINGS_BEFORE_RUN.md. Records only.   python -B reading.py RESULTS TRIALS REJUDGE CRITERIA_DUMP STARTS OUT

Two answers for every tour, because a tour can fail for a reason that has nothing to do with its fault:
  tour       PASSED (both judges pass it) | FAILED (both fail it) | THE JUDGES DISAGREE | NOT JUDGED (a record is there, but a judge gave no word) | BROKE OFF (no record, and at least one break was not clearly from outside) | SAYS NOTHING (no record otherwise)
  reaction   AS EXPECTED | NOT AS EXPECTED | THE JUDGES DISAGREE | NOT JUDGED | SAYS NOTHING (the robot never reached the fault, the program broke off, or there is no record)
All together, the first that fits: THE USER DECIDES (5: the files of the run do not hold together) | NOT ALL PASSED (1: a tour has failed, whatever else) | THE USER DECIDES (5: judges disagree, or a record is not judged) | BROKEN OFF FROM INSIDE (6) | INCOMPLETE (4) | ALL FIVE PASSED (0).
TF5 also names what stopped the robot: the check itself, the watch (then every report must say NEEDS THE WATCH, P-294), or the grasp check. Nothing here decides or changes a rule.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
REACTION = re.compile(r"5\.5 (S[1-5]|TF5-latency)")                            # S6 is the rest of the TF1 tour, not the reaction
MISSED = "[5.5 S1] FAIL: ['no_missed_detections']"                             # criteria.py's words when a turn or carry broke a limit unnoticed: S1 asks that of the whole tour


def ids(failures: list) -> list:
    return sorted({m[1] for x in failures if (m := re.match(r"\[([^\]]+)\]", x))})


def of_the_reaction(failures: list, rec: dict, fault_op: int) -> list:
    """criteria.py's failures that speak of the reaction to the fault. An S1 whose one failing check is a missed detection at ANOTHER operation (seq_tour.py writes every twist above the limit down as one) does not."""
    elsewhere = bool(rec.get("missed_detections")) and all(x.get("op") != fault_op for x in rec["missed_detections"])
    return [x for x in failures if REACTION.fullmatch((ids([x]) or [""])[0]) and not (x == MISSED and elsewhere)]


def stopped_by(rec: dict) -> str | None:
    """TF5: which of the robot's rules stopped it."""
    ss = rec.get("safe_stop") or {}
    if str(ss.get("reason", "")).startswith("A2/I1"):
        return "the grasp check (arm A had already let go)" if "(A separated)" in ss["reason"] else f"the grasp check: {ss['reason']}"
    drops = [a for a in rec.get("A7d_log") or [] if a.get("result") == "drop" and str(a.get("k")) == str(ss.get("k"))]
    return None if not drops else "the watch" if drops[-1].get("mode") == "watch" else "the check itself"


def one(t: dict, rec: dict | None, first: dict | None, second, second_ids: list | None = None, breaks=()) -> dict:
    """``first``: criteria.py's entry of the dump; ``second``: verify_g4.py's word in the comparison (True/False), ``second_ids`` its criteria; ``breaks``: causes of the starts that broke off in this tour."""
    out = {"fault": t["fault"], "fault_op": t["fault_op"], "breaks": list(breaks)}
    if rec is None:
        inside = any(c in ("inside", "not known") for c in breaks)              # the words of pilot_r4/starts.py
        return {**out, "tour": "BROKE OFF" if inside else "SAYS NOTHING", "reaction": "SAYS NOTHING", "why": "no finished record; " + (f"starts that broke off in it: {', '.join(breaks)}" if breaks else "never begun")}
    judged = isinstance((first or {}).get("pass"), bool)
    if not judged or not isinstance(second, bool):
        return {**out, "tour": "NOT JUDGED", "reaction": "NOT JUDGED", "why": f"a record is there, but {'verify_g4.py' if judged else 'criteria.py'} gave no word"}
    ps, bad = first["pass"], first["failures"]
    out["tour"] = "THE JUDGES DISAGREE" if ps is not second else "PASSED" if ps else "FAILED"
    out["failing"], out["failing_verify_g4"] = ids(bad), second_ids
    done, ss = rec.get("ops_completed"), rec.get("safe_stop")
    if rec.get("harness_exception") or rec.get("void"):
        out.update(reaction="SAYS NOTHING", why="the program broke off with an error" if rec.get("harness_exception") else "the start was void")
    elif not isinstance(done, int) or done < t["fault_op"]:
        out.update(reaction="SAYS NOTHING", why=f"stopped before the fault, at operation {done}: {(ss or {}).get('reason')}")
    else:
        a = bool(of_the_reaction(bad, rec, t["fault_op"]))
        b = a if second_ids is None else any(REACTION.fullmatch(x) for x in second_ids)
        out["reaction"] = "THE JUDGES DISAGREE" if a is not b else "NOT AS EXPECTED" if a else "AS EXPECTED"
    if t["fault"] == "TF5" and ss:
        out["stopped_by"] = stopped_by(rec)
        if out["stopped_by"] == "the watch":
            out["must_be_said"] = "NEEDS THE WATCH: the check alone let this drop pass (P-294)"
    twist = {n: x["move"].get("core_rot_deg") for n, x in (rec.get("turn_logs") or {}).items() if x.get("fault") is None}
    out["largest_twist_deg"] = max((v for v in twist.values() if isinstance(v, (int, float))), default=None)
    out["safe_stop"], out["retries"] = ss, rec.get("retries")
    return out


def of_the_broken_record(t: dict, rec: dict) -> set:
    """What verify_g4.py calls INVALID in the run merely because this tour ended with a program error or a void start (such a record has no arrays, and after an error none of the tour's own fields): its exact words and nothing else (page, section 5, case 4)."""
    tid = t["tid"]
    if not (rec.get("harness_exception") or rec.get("void")) or rec.get("array_files"):
        return set()
    out = {f"{tid}: {n} array missing" for n in ("trace", "signals")}
    if rec.get("harness_exception"):
        out |= {f"{tid}: record seed 'None' != manifest/ledger '{t['seed']}'", f"{tid}: record hold 'None' != manifest/ledger '{t['hold']}'", f"{tid}: record moves None != registered sequence", f"{tid}: record fault None != registered ({t['fault']}, {t['fault_op']})",
                f"{tid}: record plan None does not name the manifest plan", f"{tid}: record ops differ from the hashed plan's operations", f"{tid}: record kind does not match its registered block"}
    return out


def reading(trials: list, recs: dict, dump: dict, rejudge: dict, invalid=(), second_ids: dict | None = None, breaks: dict | None = None) -> dict:
    """``invalid``: ALL run-level causes of verify_g4.py (its printout stops after 30)."""
    word = lambda tid: ((rejudge.get("per_tour") or {}).get(tid) or {}).get("verify_g4")  # noqa: E731
    per = {t["tid"]: one(t, recs.get(t["tid"]), dump.get(t["tid"]), word(t["tid"]), (second_ids or {}).get(t["tid"]), (breaks or {}).get(t["tid"], ())) for t in trials}
    words = [x["tour"] for x in per.values()]
    excused = set().union(*(of_the_broken_record(t, recs[t["tid"]]) for t in trials if t["tid"] in recs))
    real = [x for x in invalid if x not in excused]
    also = {w: n for w in ("THE JUDGES DISAGREE", "NOT JUDGED", "BROKE OFF", "SAYS NOTHING") if (n := [k for k, x in per.items() if w in (x["tour"], x["reaction"])])}
    whole = ("THE USER DECIDES" if real or len(trials) != 5 else "NOT ALL PASSED" if "FAILED" in words else "THE USER DECIDES" if {"THE JUDGES DISAGREE", "NOT JUDGED"} & also.keys() else "BROKEN OFF FROM INSIDE" if "BROKE OFF" in words
             else "INCOMPLETE" if "SAYS NOTHING" in words else "ALL FIVE PASSED")
    return {"rule": "D3_READINGS_BEFORE_RUN.md", "whole": whole, "also": also, "files_do_not_hold_together": real, "invalid_only_because_of_a_broken_record": sorted(set(invalid) & excused), "per_tour": per, "judges": rejudge.get("status"), "judges_why": rejudge.get("why"),
            "status": "for the user's confirmation; UNSCORED; never a G4 verdict"}


def causes(starts: Path) -> dict:
    """{tour: [causes]} of every start that broke off (pilot_r4/starts.py; written before a record was opened)."""
    out: dict = {}
    for x in (json.loads(y) for y in starts.read_text(encoding="utf-8").splitlines() if y.strip()) if starts.is_file() else ():
        if x.get("what") == "closed" and x["cause"] not in ("complete", "planned") and x.get("tour"):
            out.setdefault(x["tour"], []).append(x["cause"])
    return out


def second_judge(results: Path, trials_file: Path, trials: list, recs: dict) -> tuple[list, dict]:
    """verify_g4.py's whole list of INVALID causes and its criteria per tour, from its functions: the printout is cut."""
    sys.path[:0] = [str(REPO / "tools"), str(REPO / "src")]
    import verify_g4 as V
    run = V.check_run(REPO, results.resolve(), trials_file.resolve(), False)
    return [*run["invalid"], *(f"missing: {x}" for x in run["missing_inputs"])], {t["tid"]: V.judge_record(recs[t["tid"]], t, "smoke", V.load_trace_fn(results, t["exp"], t["tid"]), V.aim_of_trial(REPO, t))["ids"] for t in trials if t["tid"] in recs}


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
    except (ValueError, OSError):
        dump = {}                                                             # the first judge broke off: every record is NOT JUDGED
    try:
        invalid, second = second_judge(results, Path(a[1]), trials, recs)
    except Exception as e:  # noqa: BLE001 -- a second judge that cannot be asked is never silence
        invalid, second = [f"verify_g4.py could not be asked: {type(e).__name__}: {e}"], {}
    r = reading(trials, recs, dump, json.loads(Path(a[2]).read_bytes()), invalid, second, causes(Path(a[4])))
    for t in trials:
        if t["tid"] in recs:
            try:
                r["per_tour"][t["tid"]]["times"] = timings(results, t, recs[t["tid"]])
            except Exception as e:  # noqa: BLE001 -- a report only; the words above stand without it
                r["per_tour"][t["tid"]]["times"] = f"not worked out: {type(e).__name__}: {e}"
    with open(a[5], "x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(r, indent=1, default=float) + "\n")
    print(f"READING: {r['whole']} (judges: {r['judges']})" + "".join(f"\n  also {k}: {', '.join(v)}" for k, v in r["also"].items()) + "".join(f"\n  does not hold together: {x}" for x in r["files_do_not_hold_together"][:10]))
    for tid, x in r["per_tour"].items():
        print(f"  {tid} {x['fault']}: tour {x['tour']}; reaction {x['reaction']}" + "".join(f"; {x[k]}" for k in ("why", "must_be_said") if x.get(k)) + (f"; failing {x['failing']}" if x.get("failing") else ""))
    return {"ALL FIVE PASSED": 0, "NOT ALL PASSED": 1, "INCOMPLETE": 4, "BROKEN OFF FROM INSIDE": 6}.get(r["whole"], 5)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
