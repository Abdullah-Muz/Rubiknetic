"""D58 (UNSCORED; records only, NO simulation): the rulings R1-R7 applied beside the pre-stated checker's readings.

WRITTEN 2026-12-22 AFTER PR3 LAUNCHED (17:16:02Z, main 49cac47) AND BEFORE ANY PR3 RECORD WAS READ. It implements the
rulings of PR3_RULINGS_BEFORE_READING.md (f526cb5; made after launch, before any record was read), which take the
stricter or less conclusive option on seven points of PR3_PRESTATED_READINGS.md. Neither that file nor
check_pr3_readings.py (SHA-256 dc57851b..., b5c5f14) is changed: this script reads the checker's UNCHANGED output and
writes a SECOND file with the checker's reading and the ruled reading side by side and every difference listed.

Inputs (read only):
  --readings FILE   check_pr3_readings.py's output (its checker_sha256 must be the pre-stated one)
  --report FILE     the D36 report (R5: the failing tours = its a_verdict_criteria.per_trial rows with a record and
                    pass_ not true)
  the records of the readings' records_dir (or --records), only for R3 (the failing attempt's own H1 pose) and R4
  (a non-finite first-closure aperture); the checker's own functions are used for the geometry (imported, unchanged)

The rulings as implemented (each ruled item says which ruling changed it):
  R1  TURN_CORE and TURN_DRIFT events of one turn are one event. It is read by its F2 label when the core limit is
      exceeded or the core rotation is >= 1.5 deg (F3's "with core motion"); NONE is not explained. A drift failure
      with a finite core rotation below 1.5 deg stays DRIFT_WITHOUT_CORE (not explained).
  R2  FLAG_MISMATCH events are not failure events: listed for a hand check; a set with no other event reads
      NO_FAILURE_EVENT_IN_RECORDS.
  R3  An A2/I1 safe stop whose first failing A2 decision is a retry (phase H2_<k>#<n>) is classified with misB_z from
      that attempt's own H1 pose (H1_<k>#<n>); both values are reported. A missing pose reads not decidable (R7).
  R4  P1 is UNDECIDABLE if any c1 first-closure aperture is non-finite (NaN or infinite) or absent (null).
  R5  The failing tours without any failure event are listed beside F6; if there is one, an EXPLAINED set becomes
      PARTLY_EXPLAINED and a NO_FAILURE_EVENT set becomes NOT_EXPLAINED_BY_PR2_MECHANISMS (failures not explained).
  R6  If a record is missing or F6 (checker's or ruled) is NOT_DECIDABLE_FROM_RECORDS, a HELD or FALSIFIED P1-P7
      outcome is PROVISIONAL (the value on the records present is kept beside it); never quoted as HELD.
  R7  UNSCORABLE, DRIFT_UNSCORABLE, A2_UNKNOWN, A2_WIDE_UNKNOWN_POSE, A2_IN_BAND and DRIFT_WITHOUT_CORE from a
      non-finite core value read NOT_DECIDABLE, never "a new mechanism"; one such event makes the ruled set reading
      NOT_DECIDABLE_FROM_RECORDS (INFERENCE from "never read as a new mechanism": neither explained nor unexplained).

Ruling A1 (addendum, 18:13Z): beside the deciding (first failing) A2 decision, EVERY A2 attempt of that receive is
reported (phase, aperture, band, ok, misB_z from its own H1 pose); the checker's a2_attempts give every attempt the
first attempt's pose, so the own-pose values are computed here (second review, finding 4).

Guards (as the checker's G1-G3, tightened after the second review, findings 3 and 5): a PR3 set (readings is_pr3_set, a
pilot_r3/PR3 path or a PR3 trial id) is refused without --pr3-results-exist; with it,
  * the process list must be readable and show no run.py / seq_tour / run_pilot.sh process (other than this one's
    ancestors): the run must not be alive (PILOT_DONE stays in place during a manual resume, and so does a declaration);
  * --pilot-done must be one of two fixed paths and pass its check: the main tree's pilot_r3/logs/PILOT_DONE (it must
    exist; existence only), or for an interrupted or abandoned run the main tree's
    experiments/D36_pilot_report/results/pr3_run_ended.json, validated by tools/run_ended.py against that logs folder
    (row in docs/DECISION_LOG.md, launch commit and time, no start since it was declared). Default: the PILOT_DONE path.
A record that is a PR3 record is refused without the flag (G2). A trial of the readings without a record file is
refused unless the checker listed it in missing_records (finding 5: never a silent skip). For a PR3 set read with an
explicit trial list (an exception record the checker cannot read; runbook F4), the PR3 trials left out are listed as
omitted_trials and treated as missing records (set reading NOT_DECIDABLE_FROM_RECORDS, R6 PROVISIONAL; INFERENCE: the
checker's own rule for a missing record, not a new ruling). --out must not exist and never lies under pilot_r2/ or
pilot_r3/. Exit 0 written, 2 refused, 3 input error.

Usage (WSL, from the main tree root, after PR3 has ended and the checker has run; runbook F4):
  python -B /mnt/c/dev/Rubiknetic_wt_post_pr3/experiments/D58_pr3_rca/apply_rulings.py --pr3-results-exist \
      --readings <pr3_readings.json> --report <D36 report> --out <pr3_readings_ruled.json>
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
CHECKER = HERE / "check_pr3_readings.py"
RULINGS = HERE / "PR3_RULINGS_BEFORE_READING.md"
CHECKER_SHA = "dc57851bd2df168fbc1c3c999b4c2680e7d79b3f0dcfcc521d8cb491f626ee85"     # b5c5f14
WRITTEN = ("written 2026-12-22 after PR3 launched (17:16:02Z) and before any PR3 record was read; rulings of "
           "PR3_RULINGS_BEFORE_READING.md (f526cb5), made after launch and before any record was read")

TURN_KINDS = ("TURN_CORE", "TURN_DRIFT")
ND = "NOT_DECIDABLE"
R7_LABELS = {"UNSCORABLE", "DRIFT_UNSCORABLE", "A2_UNKNOWN", "A2_WIDE_UNKNOWN_POSE", "A2_IN_BAND"}
ND_SET = "NOT_DECIDABLE_FROM_RECORDS"
PR3_DONE = Path("/mnt/c/dev/Rubiknetic/experiments/E9_scored_g4/pilot_r3/logs/PILOT_DONE")       # main tree; fixed
PR3_ENDED = Path("/mnt/c/dev/Rubiknetic/experiments/D36_pilot_report/results/pr3_run_ended.json")  # main tree; fixed
PS_CMD = ["ps", "-eo", "pid,ppid,args"]
PROC = "/proc"            # ruling V8 (added 2026-12-23 after start 2 was killed, before any PR3 record was opened)
V8_NOTE = ("PR3's start 2 was killed at 2026-12-23T00:57:19Z (BrokenProcessPool) and the run was resumed once (start 3). "
           "Ruling V8 (PR3_CRASH_EXCEPTION_BEFORE_READING.md), decided after launch and before any result was seen, "
           "may waive two kill-and-resume items in post_pr3.sh's reading only; it does not change these readings, and "
           "the D36 report's kill-and-resume FAIL stays. Every PR3 report carries the disclosure.")
LIVE_RE = r"(^|[ /])run\.py( |$)|seq_tour|run_pilot\.sh"


class Refused(Exception):
    pass


def _sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load_checker():
    if _sha(CHECKER) != CHECKER_SHA:
        raise Refused(f"{CHECKER} is not the pre-stated checker (sha256 {_sha(CHECKER)[:16]}, expected "
                      f"{CHECKER_SHA[:16]})")
    spec = importlib.util.spec_from_file_location("d58_check_pr3_readings", CHECKER)
    C = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(C)
    return C


def finite(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def klass(reading: str, C) -> str:
    if reading == ND:
        return "not_decidable"
    return "explained" if reading in C.PR2_MECHANISMS else "unexplained"


# ---------------------------------------------------------------- R1, R3, R7: events
def rule_turn(group: list[dict], C) -> dict:
    """R1 (and R7) for the TURN_CORE / TURN_DRIFT events of one turn."""
    e0 = group[0]
    kinds = [e["kind"] for e in group]
    core = e0.get("core_rot_deg")
    detail = next((e.get("detail") for e in group if e.get("detail")), None)
    cf = finite(core)
    rules = []
    if "TURN_CORE" in kinds or (cf and core >= C.DRIFT_CORE_MIN_DEG):
        reading = detail["label"] if (detail and cf) else ND
        rules.append("R1")
    elif cf:
        reading = "DRIFT_WITHOUT_CORE"
    else:
        reading = ND
    if reading == ND:
        rules.append("R7")
    if len(group) > 1:
        rules.append("R1")
    return {"trial": e0.get("trial"), "op": e0.get("op"), "turn": e0.get("turn"), "face": e0.get("face"),
            "side": e0.get("side"), "core_rot_deg": core, "drift_deg": e0.get("drift_deg"), "kinds": kinds,
            "checker_readings": [e["reading"] for e in group], "reading": reading, "class": klass(reading, C),
            "rulings": sorted(set(rules))}


def rule_a2(e: dict, rec: dict | None, C) -> dict:
    """R3 (and R7) for an A2/I1 safe stop."""
    out = {"trial": e.get("trial"), "op": e.get("op"), "kinds": [e["kind"]], "checker_readings": [e["reading"]],
           "reading": e["reading"], "rulings": []}
    fails = [x for x in e.get("a2_attempts") or [] if x.get("ok") is False]
    if fails:
        f = fails[0]
        own = "H1_" + str(f["phase"])[3:]
        used = "H1_" + str(f.get("k"))
        out.update(failing_phase=f["phase"], misB_z_checker_deg=f.get("misB_z_deg"), misB_z_checker_pose=used)
        pose_all = (rec or {}).get("phase_end_core_pose") or {}
        atts = []
        for x in e.get("a2_attempts") or []:                                                       # A1
            h1 = "H1_" + str(x.get("phase"))[3:]
            mz = float(C.residual(np.array(pose_all[h1]["B"]["R"]))[2]) if h1 in pose_all else None
            atts.append({"phase": x.get("phase"), "aperture_mm": x.get("aperture_mm"), "band": x.get("band"),
                         "ok": x.get("ok"), "misB_z_own_deg": mz, "own_pose": h1,
                         "deciding": x is f})
        out["attempts"] = atts
        if own != used:                                                                               # R3
            pose = (rec or {}).get("phase_end_core_pose") or {}
            mz = float(C.residual(np.array(pose[own]["B"]["R"]))[2]) if own in pose else None
            out.update(misB_z_own_deg=mz, misB_z_own_pose=own)
            out["reading"] = C.classify_a2(dict(f, misB_z_deg=mz))
            out["rulings"].append("R3")
    if out["reading"] in R7_LABELS:
        out["reading"] = ND
        out["rulings"].append("R7")
    out["class"] = klass(out["reading"], C)
    return out


def rule_other(e: dict, C) -> dict:
    out = {k: e.get(k) for k in ("trial", "op", "turn", "face", "side")}
    out.update(kinds=[e["kind"]], checker_readings=[e["reading"]], reading=e["reading"], rulings=[])
    if e["reading"] in R7_LABELS:
        out["reading"] = ND
        out["rulings"].append("R7")
    out["class"] = klass(out["reading"], C)
    return out


def rule_events(events: list[dict], recs: dict, C) -> tuple[list[dict], list[dict]]:
    ruled, hand, groups, order = [], [], {}, []
    for e in events:
        if e["kind"] == "FLAG_MISMATCH":                                                               # R2
            hand.append(e)
        elif e["kind"] in TURN_KINDS:
            key = (e.get("trial"), e.get("turn"))
            if key not in groups:
                groups[key] = []
                order.append(("turn", key))
            groups[key].append(e)
        else:
            order.append(("one", e))
    for kind, x in order:
        if kind == "turn":
            ruled.append(rule_turn(groups[x], C))
        elif x["kind"] == "SAFE_STOP_A2I1":
            ruled.append(rule_a2(x, recs.get(x.get("trial")), C))
        else:
            ruled.append(rule_other(x, C))
    return ruled, hand


# ---------------------------------------------------------------- set reading (F6 with R2, R5, R7)
def ruled_set(rd: dict, ruled: list[dict], failing_without: list[str], omitted: list[str] = ()) -> dict:
    sr = rd["set_reading"]
    rules = []
    n_ex = sum(1 for e in ruled if e["class"] == "explained")
    n_un = sum(1 for e in ruled if e["class"] == "unexplained")
    n_nd = sum(1 for e in ruled if e["class"] == "not_decidable")
    if sr.get("missing_records") or sr.get("hold_issues") or omitted:
        reading = ND_SET
    elif n_nd:
        reading, rules = ND_SET, ["R7"]
    elif not ruled:
        reading = "NO_FAILURE_EVENT_IN_RECORDS"
        if rd.get("events"):
            rules = ["R2"]
    elif n_un == 0:
        reading = "EXPLAINED_BY_PR2_MECHANISMS"
    elif n_ex == 0:
        reading = "NOT_EXPLAINED_BY_PR2_MECHANISMS"
    else:
        reading = "PARTLY_EXPLAINED"
    if failing_without:                                                                                # R5
        if reading == "EXPLAINED_BY_PR2_MECHANISMS":
            reading, rules = "PARTLY_EXPLAINED", rules + ["R5"]
        elif reading == "NO_FAILURE_EVENT_IN_RECORDS":
            reading, rules = "NOT_EXPLAINED_BY_PR2_MECHANISMS", rules + ["R5"]
    return {"reading": reading, "n_events": len(ruled), "n_explained": n_ex, "n_unexplained": n_un,
            "n_not_decidable": n_nd, "labels": sorted({e["reading"] for e in ruled}),
            "failing_tours_without_event": failing_without, "missing_records": sr.get("missing_records") or [],
            "omitted_trials": list(omitted),
            "hold_issues": sr.get("hold_issues") or [], "rulings": rules}


# ---------------------------------------------------------------- P1-P7 with R3 (P2 list), R4, R6
def ruled_population(rd: dict, ruled: list[dict], recs: dict, rset: dict, C) -> dict:
    pop = json.loads(json.dumps(rd["population"]))
    out = {}
    for k, v in pop.items():
        out[k] = dict(v, rulings=[])
    nonfinite = []                                                                                    # R4
    for tid, rec in recs.items():
        if rec.get("hold") != "c1":
            continue
        for x in C.a2_rows(rec):
            if x["first_attempt"] and not finite(x["aperture_mm"]):
                nonfinite.append({"trial": tid, "phase": x["phase"], "aperture_mm": repr(x["aperture_mm"])})
    p1 = out.get("P1_c1_closures_le_55p90")
    if p1 is not None and nonfinite:
        p1.update(outcome="UNDECIDABLE", why="R4: a non-finite or absent c1 first-closure aperture",
                  nonfinite_first_closures=nonfinite)
        p1["rulings"].append("R4")
    p2 = out.get("P2_no_A2I1_safe_stop")
    if p2 is not None:
        new = [e["reading"] for e in ruled if e["kinds"] == ["SAFE_STOP_A2I1"]]
        if new != p2.get("readings"):
            p2["readings"] = new
            p2["rulings"].append("R3/R7 (readings list only)")
    provisional = bool(rd["set_reading"].get("missing_records") or rset.get("omitted_trials")) or ND_SET in (rd["set_reading"].get("reading"),
                                                                                 rset["reading"])
    for k, v in out.items():                                                                          # R6
        if provisional and v.get("outcome") in ("HELD", "FALSIFIED"):
            v["on_records_present"] = v["outcome"]
            v["outcome"] = "PROVISIONAL"
            v["rulings"].append("R6")
    return out


# ---------------------------------------------------------------- side by side
def side_by_side(rd: dict, rset: dict, rpop: dict, ruled: list[dict], hand: list[dict]) -> tuple[list, list]:
    rows = [{"item": "F6 set reading", "checker": rd["set_reading"]["reading"], "ruled": rset["reading"],
             "rulings": rset["rulings"]},
            {"item": "F6 events not explained by a PR2 mechanism", "checker": rd["set_reading"].get("n_unexplained"),
             "ruled": rset["n_unexplained"], "rulings": []},
            {"item": "F6 failing tours without an event (R5)", "checker": "not listed",
             "ruled": rset["failing_tours_without_event"] or "none", "rulings": ["R5"]},
            {"item": "flag mismatches for a hand check (R2)", "checker": rd["set_reading"].get("flag_mismatches"),
             "ruled": len(hand), "rulings": []}]
    for k, v in rpop.items():
        rows.append({"item": k, "checker": rd["population"][k].get("outcome"), "ruled": v["outcome"],
                     "rulings": v["rulings"]})
    for e in ruled:
        name = f"event {e.get('trial')} op {e.get('op')}" + (f" {e['turn']}" if e.get("turn") else "") + \
               f" ({'+'.join(e['kinds'])})"
        rows.append({"item": name, "checker": " + ".join(e["checker_readings"]), "ruled": e["reading"],
                     "rulings": e["rulings"]})
    for r in rows:
        r["differs"] = r["checker"] != r["ruled"]
    rows[2]["differs"] = bool(rset["failing_tours_without_event"])
    return rows, [r for r in rows if r["differs"]]


# ---------------------------------------------------------------- driver
def _run_ended():
    sys.path.insert(0, str(HERE / "tools"))
    import run_ended
    return run_ended


def live_runs(ps_cmd=None) -> list[str]:
    """run.py / seq_tour / run_pilot.sh lines of the process list, this process and its ancestors excluded. Refused if
    the list cannot be read (second review, findings 3 and 8)."""
    import os
    import re
    import subprocess
    cmd = list(ps_cmd or PS_CMD)
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError) as e:
        raise Refused(f"refused: the process list could not be read ({' '.join(cmd)}: {e})") from None
    if r.returncode != 0 or not r.stdout.strip():
        raise Refused(f"refused: the process list could not be read ({' '.join(cmd)}: exit {r.returncode})")
    rows = [x for x in r.stdout.splitlines()[1:] if x.split()]
    parent = {x.split()[0]: (x.split() + ["", ""])[1] for x in rows}
    me, p = set(), str(os.getpid())
    while p and p not in me:
        me.add(p)
        p = parent.get(p, "")
    return [x for x in rows if x.split()[0] not in me and re.search(LIVE_RE, x)]


def guard(rd: dict, records: Path, flag: bool, pilot_done: Path | None, C) -> bool:
    is_pr3 = bool(rd.get("is_pr3_set")) or C.path_is_pr3(records) or C.trials_are_pr3(rd.get("trials") or [])
    if is_pr3 and not flag:
        raise Refused("refused: this is the PR3 set; the rulings are applied only after PR3 has ended: re-run with "
                      "--pr3-results-exist (G1)")
    if is_pr3:
        alive = live_runs()
        if alive:
            raise Refused("refused: a run.py / seq_tour / run_pilot.sh process is alive (PR3 or a resume); nothing is "
                          "read while a run is alive:\n" + "\n".join(alive))
        pd = Path(pilot_done) if pilot_done is not None else PR3_DONE
        if str(pd) not in (str(PR3_DONE), str(PR3_ENDED)):
            raise Refused(f"refused: --pilot-done {pd} is neither {PR3_DONE} nor {PR3_ENDED} (second review, "
                          "finding 3: only the two named markers)")
        if str(pd) == str(PR3_DONE):
            if not pd.exists():
                raise Refused(f"refused: {pd} does not exist; PR3 has not ended (G3)")
            ok, why = _run_ended().pilot_ended(pd.parent, PROC)      # ruling V8: PILOT_DONE alone is no proof
            if not ok:
                raise Refused(f"refused: {pd} exists but PR3 has not ended (ruling V8): {why}")
        else:
            RE = _run_ended()
            try:
                d = RE.check(pd, PR3_DONE.parent)
            except RE.NotDeclared as e:
                raise Refused(f"refused: {pd} is not a valid declaration for this run: {e}") from None
            print(RE.describe(d, pd), file=sys.stderr)
    return is_pr3


def failing_tours(report: dict) -> list[str]:
    rows = report["a_verdict_criteria"]["per_trial"]
    return sorted(str(x["id"]).split("/")[-1] for x in rows
                  if isinstance(x, dict) and x.get("present") is not False and x.get("pass_") is not True)


def evaluate(rd: dict, report: dict, *, records: Path, flag: bool, pilot_done: Path, C) -> dict:
    if rd.get("checker_sha256") != CHECKER_SHA:
        raise Refused(f"the readings were not written by the pre-stated checker (checker_sha256 "
                      f"{str(rd.get('checker_sha256'))[:16]})")
    is_pr3 = guard(rd, records, flag, pilot_done, C)
    trials = list(rd.get("trials") or [])
    omitted = [t for t in C.PR3_TRIALS if t not in trials] if is_pr3 else []
    failing = failing_tours(report)
    if not set(failing) <= set(trials) | set(omitted):
        raise Refused(f"the report's failing tours {failing} are not among the readings' trials")
    listed_missing = set(rd["set_reading"].get("missing_records") or [])
    recs = {}
    for tid in trials:
        p = records / f"{tid}.json"
        if not p.exists():
            if tid in listed_missing:
                continue
            raise Refused(f"refused: {p} does not exist but the readings do not list {tid} as missing: the record "
                          f"folder {records} is not the one the checker read (run from the main tree root, or give "
                          f"--records; second review, finding 5)")
        with open(p, "r", encoding="utf-8") as f:
            rec = json.load(f)
        if C.record_is_pr3(rec) and not flag:                                                         # G2
            raise Refused(f"refused: {p.name} is a PR3 record; re-run with --pr3-results-exist (G2)")
        recs[tid] = rec
    ruled, hand = rule_events(rd.get("events") or [], recs, C)
    with_event = {e.get("trial") for e in ruled}
    without = [t for t in failing if t not in with_event and t not in omitted]
    rset = ruled_set(rd, ruled, without, omitted)
    rpop = ruled_population(rd, ruled, recs, rset, C)
    rows, diffs = side_by_side(rd, rset, rpop, ruled, hand)
    return {"label": "UNSCORED; D58 rulings R1-R7 beside the pre-stated readings; " + WRITTEN,
            "apply_rulings_sha256": _sha(Path(__file__)), "rulings_file_sha256": _sha(RULINGS),
            "checker_sha256": CHECKER_SHA, "is_pr3_set": is_pr3, "records_dir": str(records), "trials": trials,
            "failing_tours": failing, "omitted_trials": omitted, "checker": {"set_reading": rd["set_reading"],
                                                  "population": {k: v.get("outcome")
                                                                 for k, v in rd["population"].items()}},
            "ruled": {"set_reading": rset, "population": rpop, "events": ruled, "hand_check": hand},
            "side_by_side": rows, "differences": diffs, "n_differences": len(diffs)}


def jdefault(o):
    if isinstance(o, np.ndarray):
        return [float(x) for x in o]
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, np.bool_):
        return bool(o)
    raise TypeError(type(o))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--readings", required=True, type=Path)
    ap.add_argument("--report", required=True, type=Path)
    ap.add_argument("--records", default=None, help="record folder (default: the readings' records_dir)")
    ap.add_argument("--pr3-results-exist", action="store_true")
    ap.add_argument("--pilot-done", default=None, help=f"{PR3_DONE} (default) or, for a run ended without it, "
                                                       f"{PR3_ENDED}; no other path")
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args(argv)
    try:
        out = a.out
        for p in (out, a.readings, a.report):
            parts = Path(str(Path(p).resolve()).replace("\\", "/")).parts
            if "pilot_r2" in parts or "pilot_r3" in parts:
                raise Refused(f"refused: {p} is under pilot_r2/ or pilot_r3/")
        if out.exists():
            raise Refused(f"refused: output {out} exists")
        C = load_checker()
        rd = json.loads(a.readings.read_text(encoding="utf-8"))
        report = json.loads(a.report.read_text(encoding="utf-8"))
        records = Path(a.records) if a.records else Path(rd["records_dir"])
        pilot_done = Path(a.pilot_done) if a.pilot_done else None
        res = evaluate(rd, report, records=records, flag=a.pr3_results_exist, pilot_done=pilot_done, C=C)
        res["inputs"] = {"readings": str(a.readings), "readings_sha256": _sha(a.readings), "report": str(a.report),
                         "report_sha256": _sha(a.report),
                         "pilot_done": str(pilot_done if pilot_done is not None else PR3_DONE)}
        if res.get("is_pr3_set"):                      # V8 item 8 (V8 review M6): the disclosure in this output too
            res["v8_disclosure"] = V8_NOTE
    except Refused as e:
        print(str(e), file=sys.stderr)
        return 2
    except (ValueError, KeyError, TypeError, json.JSONDecodeError) as e:
        print(f"input error: {e!r}", file=sys.stderr)
        return 3
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(res, indent=1, default=jdefault) + "\n")
    print(f"written {out}: checker {res['checker']['set_reading']['reading']}, ruled "
          f"{res['ruled']['set_reading']['reading']}; {res['n_differences']} difference(s)", file=sys.stderr)
    for d in res["differences"]:
        print(f"  {d['item']}: checker {d['checker']} -> ruled {d['ruled']} ({', '.join(d['rulings']) or '-'})",
              file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
