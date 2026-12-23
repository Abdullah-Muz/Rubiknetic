"""Helpers of tools/post_pr3.sh (after the round-3 pilot PR3; PROPOSAL tooling, never run for real). JSON only: no
MuJoCo, no simulation, no git; every output file is new (opened with mode "x", never overwritten).

Subcommands (exit 0 ok, 2 refused / input problem):
  launch-commit LOGS                   the head of LOGS/HEAD_at_launch.txt (every "head" line must agree)
  selfcheck-key LEDGER                 P-200 (3) rule, kept for round 3 (P-212 (5)): the lowest-seed
                                       trial with a ledger line; prints "ledgered keys: [...]" and "selfcheck key: K"
  rejudge-compare VTXT RC_V DUMP RC_D REPORT OUT
                                       verify_g4.py output vs criteria.py (g4_criteria_dump.py) vs the D36 report's
                                       per-trial pass_ (post_pr2.sh A3b, unchanged rule); writes OUT
  reading REPORT TRIALS REJUDGE OUT --launch-commit SHA [--no-kill-resume] [--run-ended FILE] [--v8-cause FILE]
                                       the mechanical PR3 reading (below); writes OUT
  pilot-ended LOGS PROC                exit 0 iff PR3 has ended with PILOT_DONE present: PILOT_DONE, the highest
                                       start<k>.log has its "start<k> exit N" line, no runner process in PROC
                                       (run_ended.py pilot_ended; ruling V8: PILOT_DONE stays after a manual resume)
  mem-threshold REPORT PR2_REPORT OUT  P-186 (2) rule on max(PR2, PR3) peak RSS (P-212 (5)); writes OUT
  declare-ended LOGS ROW OUT [PROC]    the explicit route for a PR3 run that ended WITHOUT PILOT_DONE (interrupted or
                                       abandoned; experiments/D58_pr3_rca/tools/run_ended.py), or whose highest start
                                       died without its exit line while PILOT_DONE is an earlier start's (a dead
                                       start, V8 review H2; never PASS): refuses if the run ended by itself, a runner
                                       is alive in PROC, or ROW is not a row of docs/DECISION_LOG.md; records the
                                       launch commit and time and the start state; writes the declaration OUT (never a
                                       PILOT_DONE; nothing is written under pilot_r3/)
  recheck REPORT TRIALS REJUDGE CHECK --launch-commit SHA [reading options]
                                       recomputes the reading from the inputs now and refuses unless it equals the
                                       kept CHECK (V8 review H1: a changed, removed or re-committed cause file, report,
                                       log or declaration stops the walk); reading options: --no-kill-resume,
                                       --run-ended FILE, --v8-cause FILE, --logs LOGS, --git-repo REPO
  check-ended FILE LOGS                validates a declaration against LOGS now (exit 0 valid, 2 not): row in the
                                       log, launch commit and time, no start since it was declared
  row-exists ROW LOGS                  exit 0 iff ROW is a row of the decision log of the repository holding LOGS

The PR3 reading (P-200 (1) as carried to round 3 by P-208 (2) "pass rule 10 of 10 (as P-200 (1))"): PASS iff the run
state is COMPLETE, the smoke verdict is PASS, every registered trial (TRIALS: label PR3, hold c1) has exactly one
per-trial row and every row passes, the counts are n_pass == n_tours == len(TRIALS) with no failure and nothing not
evaluated, the kill-and-resume check is PASS and the D8 gate is PASS. A carry RCA trigger
(row 7) is a finding, never a failure. UNDECIDABLE (the user decides outside the script): a section error in a, b or h,
an unreadable rule field, an integrity status (INVALID, RERUN_REQUIRED), a D8 gate NO_HANDOFF / NO_RECORDS, or a
report whose trial ids, label or holds do not match TRIALS. INCOMPLETE: anything else with a run state other than
COMPLETE. FAIL: COMPLETE and a rule row fails. Unlike post_pr2.sh it never assumes a pass: both outcomes have a path.

Rulings V1, V3, V4 (experiments/D58_pr3_rca/PR3_RULINGS_BEFORE_READING.md, f526cb5; implemented 2026-12-22 after PR3
launched at 17:16:02Z and before any PR3 record was read): the reading is UNDECIDABLE unless (V1) the independent
re-judge status is AGREE; (V3) the trial list is exactly s28163-s28172, label PR3, hold c1, once each, and the report
has exactly one per-trial row for each of them; (V4) the manifest run commit is exactly "<launch commit>+smoke", the
launch commit being the head in HEAD_at_launch.txt (exact since the second review, finding 7). V2 is not loosened:
the kill-and-resume check (round2.py) fails after an unplanned interruption and a manual resume, and that fails PR3
(P-212 (2)). Review finding 4/5: report rows with present false (a registered trial without a record) are compared by
nobody and listed as missing_trials; failing_trials names only trials with a record.
Addendum 2 (00780704) and the second review (docs/REVIEW2_AFTER_PR3_TOOLS_2026-12-22.md; implemented 2026-12-22,
still before any PR3 record was read): V5, a run declared ended without PILOT_DONE never reads PASS (UNDECIDABLE
instead; FAIL and INCOMPLETE stay), and field 15_run_ended_by states whether PILOT_DONE was present and names the row;
V6, a COMPLETE run whose kill-and-resume check is neither PASS nor FAIL (round2.py PENDING) is UNDECIDABLE, the
undecided checks named in kill_resume_pending (a check that reads FAIL still fails PR3), when that check is the only
open point; V7 (addendum 3, d5193258): if a tour with a record also fails, the reading is FAIL (P-212 (2) needs every
tour to pass), the pending checks still named (kill_resume_pending, reading_notes); V1, V3, V4 keep priority (checked
first), V5 only blocks PASS; finding 9, kill_resume 0 at
launch is UNDECIDABLE; finding 6, with V1 the tours failing under both scorers are listed (failing_under_both_scorers).
Ruling V8 (PR3_CRASH_EXCEPTION_BEFORE_READING.md; implemented 2026-12-23 after start 2 was killed and before any PR3
record was opened; PROPOSAL until reviewed): when the D36 kill-and-resume check is FAIL, experiments/D58_pr3_rca/tools/
v8.py decides: WAIVED (exactly the two named items, one further start k = 3, start 2 exit 3 with BrokenProcessPool,
start 3 exit 0 at the launch commit, clean frozen paths, the ledger in the runner's own form, every other item
PASS, cause "external confirmed" as v8.py reads the raw kernel lines, written and committed before start 3 ended) reads PASS; the same
with the cause not confirmed (no file, an unusable file, "unconfirmed") reads UNDECIDABLE "V8: cause not
confirmed", settled too late "V8: cause settled after start 3 ended"; an internal cause or any other deviation leaves
V2: FAIL; a dead start (declared) is never PASS. Revised after docs/REVIEW_V8_TOOLS_2026-12-23.md, before any PR3
record was opened: `recheck` stops every later step when the kept reading no longer matches its inputs.
The D36 FAIL stays in field 5_kill_resume_check; 5v8_kill_resume_after_v8 and "v8" give the V8 decision beside it.
"""
from __future__ import annotations

import json
import math
import os
import re
import sys
from pathlib import Path

LABEL = "PR3"
HOLD = "c1"
PR3_TIDS = [f"s{s}" for s in range(28163, 28173)]          # V3; P-212 (1)
ROW_RE = r"P-\d{3,}"
MEM_FLOOR_GB, MEM_FACTOR, MEM_STEP_GB = 2.0, 1.5, 0.5     # P-186 (2)


class Refused(Exception):
    pass


def _write_new(path: str, obj) -> None:
    with open(path, "x", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=1)
        fh.write("\n")


def _load(path: str):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


# ---- launch commit ---------------------------------------------------------------------------------------------------
def launch_commit(logs: str) -> str:
    p = Path(logs) / "HEAD_at_launch.txt"
    if not p.is_file():
        raise Refused(f"{p} is missing (run_pilot.sh writes it at launch)")
    heads = [ln.split()[1] for ln in p.read_text(encoding="utf-8").splitlines() if ln.startswith("head ") and len(ln.split()) == 2]
    if not heads:
        raise Refused(f"no 'head <sha>' line in {p}")
    if len(set(heads)) != 1:
        raise Refused(f"{p} names {len(set(heads))} different launch commits {sorted(set(heads))}: a relaunch at another "
                      "commit; the user decides which is the zero-diff base")
    if not re.fullmatch(r"[0-9a-f]{7,40}", heads[0]):
        raise Refused(f"{p}: head {heads[0]!r} is not a commit id")
    return heads[0]


# ---- selfcheck key ---------------------------------------------------------------------------------------------------
def _seed_of(key: str) -> int:
    d = re.sub(r"\D", "", key.split("/")[-1])
    return int(d) if d else 10 ** 9


def ledger_keys(ledger: str) -> list[str]:
    keys = set()
    for ln in Path(ledger).read_text(encoding="utf-8").splitlines():
        if ln.strip():
            x = json.loads(ln)
            keys.add(f"{x['exp']}/{x['tid']}")
    return sorted(keys, key=lambda k: (_seed_of(k), k))


def selfcheck_key(ledger: str) -> str | None:
    ks = ledger_keys(ledger)
    return ks[0] if ks else None


# ---- rejudge comparison (post_pr2.sh A3b rule, unchanged) -------------------------------------------------------------
def rejudge_compare(vtxt: str, rc_v: int, dpath: str, rc_d: int, rpath: str) -> dict:
    lines = Path(vtxt).read_text(encoding="utf-8", errors="replace").splitlines()
    why: list[str] = []
    try:
        rows = [x for x in _load(rpath)["a_verdict_criteria"]["per_trial"] if isinstance(x, dict)]
        # review finding 4: a registered trial without a record (present false) is compared by nobody; listed apart
        missing = sorted(str(x["id"]).split("/")[-1] for x in rows if x.get("present") is False)
        rep = {str(x["id"]).split("/")[-1]: x.get("pass_") for x in rows if x.get("present") is not False}
    except Exception as e:  # noqa: BLE001
        rep, missing = None, []
        why.append(f"D36 report per_trial unreadable: {type(e).__name__}: {e}")
    dump = None
    if rc_d != 0:
        why.append(f"g4_criteria_dump.py exit {rc_d}: criteria.py's per-tour output was not produced")
    else:
        try:
            dump = {t: v.get("pass") for t, v in _load(dpath).items()}
        except Exception as e:  # noqa: BLE001
            why.append(f"g4_criteria_dump.py output unreadable: {type(e).__name__}: {e}")
    tids = sorted(set(rep or {}) | set(dump or {}))
    mine, cmp_line, n_ag, n_cmp, dis, inv, final = {}, None, None, None, [], [], None
    for ln in lines:                                   # verify_g4.py main() line formats
        m = re.match(r"^  (\S+): NO RECORD$", ln)
        if m and m.group(1) in tids:
            mine[m.group(1)] = None
            continue
        m = re.match(r"^  (\S+) +\S+ +\S+ +(PASS|FAIL)(;|$)", ln)
        if m and m.group(1) in tids:
            mine[m.group(1)] = m.group(2) == "PASS"
            continue
        m = re.match(r"^comparison with .*: (\d+) of (\d+) tours agree", ln)
        if m:
            cmp_line, n_ag, n_cmp = ln, int(m.group(1)), int(m.group(2))
        elif ln.startswith("  DISAGREE "):
            dis.append(ln.strip())
        elif re.match(r"^\s*INVALID: ", ln):
            inv.append(ln.strip())
        elif ln.startswith("G4 re-judge: "):
            final = ln
    report_only = [ln.strip() for ln in lines if ln.startswith((
        "mode: ", "kill-and-resume evidence: ", "artifacts: ", "  note: ", "re-judged status: ", "frozen-path list: ",
        "git checks", "no-write check", "not re-implemented: "))]
    if not why:
        if rc_v == 2:
            why.append(f"verify_g4.py exit 2: an input is missing ({final})")
        elif rc_v not in (0, 1):
            why.append(f"verify_g4.py exit {rc_v} (an error: see the .txt file)")
        elif cmp_line is None:
            why.append("verify_g4.py printed no comparison line")
    not_compared = bool(why)
    per = {t: {"verify_g4": mine.get(t, "NO LINE"), "criteria_py": (dump or {}).get(t), "d36_report": (rep or {}).get(t)}
           for t in tids}
    if not not_compared:
        if rc_v == 1:
            why.append(f"verify_g4.py exit 1: {final}")
        why += [f"verify_g4.py run level: {x}" for x in inv]
        why += [f"verify_g4.py vs criteria.py: {x}" for x in dis]
        if n_ag != n_cmp or n_cmp != len(tids):
            why.append(f"verify_g4.py vs criteria.py: {n_ag} of {n_cmp} tours agree; {len(tids)} tours in the report/dump")
        for t, v in per.items():
            if v["verify_g4"] == "NO LINE":
                why.append(f"{t}: no per-tour line in verify_g4.py's output")
            elif v["verify_g4"] != v["criteria_py"]:
                why.append(f"{t}: verify_g4.py pass {v['verify_g4']}, criteria.py pass {v['criteria_py']}")
            if v["criteria_py"] != v["d36_report"]:
                why.append(f"{t}: criteria.py dump pass {v['criteria_py']}, D36 report pass_ {v['d36_report']}")
    status = "NOT_COMPARED" if not_compared else ("DISAGREE" if why else "AGREE")
    return {"status": status, "why": why, "n_tours": len(tids), "missing_records": missing, "per_tour": per,
            "verify_g4_exit": rc_v,
            "criteria_dump_exit": rc_d, "comparison_line": cmp_line, "final_line": final, "report_only": report_only,
            "rule": "AGREE iff verify_g4.py exits 0 (run level OK, every tour agrees with criteria.py on pass, reason, "
                    "first failing criterion and criterion-id set) and criteria.py's pass equals the D36 report's "
                    "per-trial pass_ for every tour with a record (report rows with present false are listed in "
                    "missing_records and compared by nobody); anything else stops the walk (never resolved here)",
            "note": "records only, no simulation; --skip-git-check (PR3 records uncommitted until the commit STOP)"}


# ---- the PR3 reading -------------------------------------------------------------------------------------------------
def _get(f):
    try:
        return f()
    except Exception as e:  # noqa: BLE001
        return f"UNREADABLE: {type(e).__name__}: {e}"


def _unreadable(v) -> bool:
    return isinstance(v, str) and v.startswith("UNREADABLE")


def _kr_pending(h) -> list[str]:
    """The kill-and-resume checks that are not decided (round2.py: PENDING), each with its detail (ruling V6)."""
    try:
        return [f"{c.get('check')}: {c.get('detail')}" for c in h["kill_resume_check"]["checks"]
                if c.get("state") not in ("PASS", "FAIL")]
    except Exception:  # noqa: BLE001
        return []


def _both_fail(rejudge: dict | None) -> list[str]:
    """Tours that fail under both scorers (verify_g4.py and criteria.py; second review, finding 6)."""
    per = (rejudge or {}).get("per_tour") or {}
    return sorted(t for t, v in per.items() if isinstance(v, dict) and v.get("verify_g4") is False
                  and v.get("criteria_py") is False)


def _v8():
    """experiments/D58_pr3_rca/tools/v8.py of THIS tree (ruling V8, the one implementation)."""
    import importlib.util
    p = Path(__file__).resolve().parent.parent / "experiments" / "D58_pr3_rca" / "tools" / "v8.py"
    spec = importlib.util.spec_from_file_location("d58_v8", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def reading(report: dict, trials: dict, rejudge_status: str = "NOT RUN", kill_resume: bool = True,
            launch_commit: str | None = None, ended: dict | None = None, rejudge: dict | None = None,
            v8_cause: str | None = None, logs: str | None = None, git_repo: str | None = None) -> dict:
    errs = sorted(k for k, v in report.items() if isinstance(v, dict) and "error" in v)
    a, h = report.get("a_verdict_criteria", {}), report.get("h_round2", {})
    ts = trials.get("trials") or []
    want = sorted(f"{t.get('exp')}/{t.get('tid')}" for t in ts)
    rows = _get(lambda: [x for x in a["per_trial"] if isinstance(x, dict)])
    f = {
        "1_run_state": _get(lambda: report["status"]["run_state"]["state"]),
        "2_smoke_verdict_status": _get(lambda: (a.get("verdict") or {}).get("status")),
        "3_per_trial_pass": _get(lambda: [[x.get("id"), x.get("pass_")] for x in rows]),
        "4_counting_all": _get(lambda: {k: h["counting"]["all"][k] for k in ("n_tours", "n_pass", "n_fail",
                                                                           "n_not_evaluated")}),
        "5_kill_resume_check": _get(lambda: h["kill_resume_check"]["overall"]),
        "6_d8_gate": _get(lambda: a["d8_judged_summary"]["gate"]),
        "7_n_rca_required": _get(lambda: report["e_carry_slip"]["summary"]["n_rca_required"]),
        "9_peak_rss_mb_max": _get(lambda: report["c_resources"]["peak_rss_mb_max"]),
        "10_section_errors": errs,
        "11_registered_trials": {"n": len(ts), "labels": sorted({t.get("exp") for t in ts}),
                                 "holds": sorted({t.get("hold") for t in ts})},
        "12_independent_rejudge": rejudge_status,
        "13_manifest_commit": _get(lambda: report["pilot"]["run_code_commit"]),
        "14_launch_commit": launch_commit,
        "15_run_ended_by": ({"pilot_done_present": True} if ended is None else
                            {"pilot_done_present": bool(ended.get("pilot_done_present")),
                             "declaration_row": ended.get("row"), "declared_utc": ended.get("declared_utc"),
                             "dead_start": ended.get("dead_start")}),
    }
    why = []
    if [e for e in errs if e[:2] in ("a_", "b_", "h_")]:
        why.append("section error in a, b or h")
    if any(_unreadable(v) for k, v in f.items() if k[0] in "123456"):
        why.append("a rule field is unreadable")
    st = f["2_smoke_verdict_status"]
    if st in ("INVALID", "RERUN_REQUIRED"):
        why.append(f"smoke verdict {st} (integrity; outside the rule)")
    if f["6_d8_gate"] in ("NO_HANDOFF", "NO_RECORDS"):
        why.append(f"D8 gate {f['6_d8_gate']} (outside the rule)")
    if not ts:
        why.append("the trial list has no trials")
    if f["11_registered_trials"]["labels"] != [LABEL] or f["11_registered_trials"]["holds"] != [HOLD]:
        why.append(f"the trial list is not the PR3 list (labels {f['11_registered_trials']['labels']}, holds "
                   f"{f['11_registered_trials']['holds']}; P-208 (2): {LABEL}, {HOLD} only)")
    if not _unreadable(rows):
        ids = [str(x.get("id")) for x in rows]
        if len(ids) != len(set(ids)) or not set(ids) <= set(want):
            why.append(f"report per-trial ids {sorted(ids)} are not a subset of the registered trials (or repeat)")
        elif sorted(ids) != sorted(want):                                          # V3: one row per registered trial
            why.append(f"V3: the report has per-trial rows for {len(ids)} of the {len(want)} registered trials "
                       f"(report.py lists every registered trial, present or not)")
    tids = [t.get("tid") for t in ts]
    if (sorted(tids) != PR3_TIDS or len(tids) != len(set(tids)) or any(t.get("exp") != LABEL for t in ts)
            or any(t.get("hold") != HOLD for t in ts)):                           # V3
        why.append("V3: the trial list is not exactly s28163-s28172, label PR3, hold c1, once each")
    both_fail = _both_fail(rejudge)
    if rejudge_status != "AGREE":                                                 # V1
        why.append(f"V1: the independent re-judge status is {rejudge_status!r}, not AGREE"
                   + (f"; tours failing under BOTH scorers (verify_g4.py and criteria.py): {both_fail}, so P-212 (2) "
                      "leaves no way to PASS (second review, finding 6)" if both_fail else ""))
    mc = f["13_manifest_commit"]
    if launch_commit is None:                                                     # V4
        why.append("V4: no launch commit given (HEAD_at_launch.txt)")
    elif _unreadable(mc) or str(mc) != f"{launch_commit}+smoke":                 # second review, finding 7: exact
        why.append(f"V4: the manifest run commit {mc!r} is not exactly '<launch commit>+smoke' ({launch_commit}+smoke)")
    if not kill_resume:                                                           # second review, finding 9
        why.append("kill_resume 0 in HEAD_at_launch.txt: P-212 (2) repeats the planned stop and resume, so PR3 is "
                   "not read without it (second review, finding 9)")
    pending, notes, v8 = [], [], None
    if why:
        out = "UNDECIDABLE"
    elif f["1_run_state"] != "COMPLETE":
        out = "INCOMPLETE"
    else:
        c = f["4_counting_all"]
        ids = sorted(str(x.get("id")) for x in rows)
        n = len(ts)
        kr = f["5_kill_resume_check"]
        others = (st == "PASS" and ids == want and all(x.get("pass_") is True for x in rows)
                  and c["n_pass"] == c["n_tours"] == n and c["n_fail"] == 0 and c["n_not_evaluated"] == 0
                  and f["6_d8_gate"] == "PASS")
        ok = others and kr == "PASS"
        out = "PASS" if ok else "FAIL"
        if kr == "FAIL":                                                          # ruling V8 (item 2)
            v8 = _v8().assess(report, v8_cause, others, logs=logs, git_repo=git_repo)
            if v8["decision"] == "WAIVED":
                out = "PASS"
                notes.append(v8["text"])
            elif v8["decision"] in ("CAUSE_NOT_CONFIRMED", "CAUSE_LATE"):
                why.append(v8["text"])
                out = "UNDECIDABLE"
            else:                                                                 # V2 stands: FAIL
                notes.append(v8["text"])
        if kr not in ("PASS", "FAIL"):                                            # V6 / V7: neither PASS nor FAIL
            pending = _kr_pending(h)
            failing_present = [x.get("id") for x in rows if x.get("present") is not False
                               and x.get("pass_") is not True]
            open_txt = (f"the kill-and-resume check is {kr!r}, neither PASS nor FAIL; not decided: "
                        f"{pending or 'no check detail in the report'}")
            if failing_present:                                                   # V7 (addendum 3): FAIL
                notes.append(f"V7: {open_txt}; failing tours {failing_present}: P-212 (2) requires every tour to "
                             "pass, so the pending check cannot change the outcome (FAIL)")
                out = "FAIL"
            else:                                                                 # V6: the only open point
                why.append(f"V6: {open_txt}")
                out = "UNDECIDABLE"
        if ended is not None and ended.get("dead_start") is not None:            # review V8 H2: a dead start
            notes.append(f"start {ended['dead_start']} died without its exit line (declared under {ended.get('row')}): "
                         "a second event; V8 does not cover this; back to the user (the records are still reported)")
        if out == "PASS" and ended is not None:                                   # V5
            why.append(f"V5: the run was declared ended without PILOT_DONE (row {ended.get('row')}, "
                       f"{ended.get('declared_utc')}); a declared run never reads PASS")
            out = "UNDECIDABLE"
    failing = [] if _unreadable(rows) else [x.get("id") for x in rows
                                            if x.get("present") is not False and x.get("pass_") is not True]
    missing = [] if _unreadable(rows) else [x.get("id") for x in rows if x.get("present") is False]
    unknown = [k for k in ("7_n_rca_required",) if _unreadable(f[k])]
    return {"rule": "P-200 (1) as carried to round 3 by P-208 (2): PASS iff COMPLETE, smoke verdict PASS, every "
                    "registered PR3 trial has one passing row (n of n, n = len(trials)), kill-and-resume PASS, D8 PASS; "
                    "row 7 (carry RCA trigger) is a finding, not a failure",
            "rulings": "V1, V3, V4 of experiments/D58_pr3_rca/PR3_RULINGS_BEFORE_READING.md (f526cb5); V2: the "
                       "kill-and-resume check is not loosened, so a manual resume after an unplanned interruption "
                       "cannot give PASS; V5 (a declared run never reads PASS) and V6 (a PENDING kill-and-resume "
                       "check is UNDECIDABLE; a FAIL still fails PR3) of addendum 2 (00780704); V7 (a failing tour "
                       "with a PENDING check is FAIL) of addendum 3 (d5193258); V4 exact and "
                       "kill_resume 0 UNDECIDABLE after the second review (findings 7, 9); V8 (PR3_CRASH_EXCEPTION_BEFORE_READING.md item 2, after start 2 was killed; experiments/D58_pr3_rca/tools/v8.py): exactly two kill-and-resume items waived only with a confirmed external cause, the D36 FAIL kept beside it",
            "fields": {**f, "5v8_kill_resume_after_v8": (
                None if v8 is None else
                f"D36 report: {f['5_kill_resume_check']} (unchanged); V8 {v8['decision']}"
                + (f", items waived: {v8['waived']}" if v8["waived"] else ""))},
            "v8": v8, "v8_cause_sha256": _v8().sha256_or_none(v8_cause) if v8_cause else None,
            "mechanical_outcome": out, "undecidable_why": why, "failing_trials": failing,
            "missing_trials": missing, "kill_resume_pending": pending, "reading_notes": notes,
            "failing_under_both_scorers": both_fail,
            "findings_unknown": unknown, "independent_rejudge": rejudge_status,
            "status": "mechanical reading for the user's confirmation; not a decision"}


# ---- memory threshold ------------------------------------------------------------------------------------------------
def mem_rule_gb(peak_mb: float) -> float:
    """P-186 (2): max(2.0, 1.5 P) rounded up to a multiple of 0.5 GB, P = peak RSS in GB (MB / 1024)."""
    v = max(MEM_FLOOR_GB, MEM_FACTOR * peak_mb / 1024.0)
    return math.ceil(v / MEM_STEP_GB - 1e-9) * MEM_STEP_GB


def mem_threshold(report: dict, pr2_report: dict) -> dict:
    p3 = report["c_resources"]["peak_rss_mb_max"]
    p2 = pr2_report["c_resources"]["peak_rss_mb_max"]
    for name, v in (("PR3", p3), ("PR2", p2)):
        if not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v) or v <= 0:
            raise Refused(f"{name} peak_rss_mb_max {v!r} is not a positive number")
    peak = max(p3, p2)
    return {"rule": "P-186 (2) on max(PR2, PR3) peak RSS (P-212 (5); same controller code)",
            "peak_rss_mb": {"PR3": p3, "PR2": p2, "used": peak}, "min_free_mem_gb": mem_rule_gb(peak),
            "pr3_only_gb": mem_rule_gb(p3), "change_from_2_0": mem_rule_gb(peak) != 2.0}


# ---- run ended without PILOT_DONE (review finding 8) -------------------------------------------------------------------
def _run_ended():
    """experiments/D58_pr3_rca/tools/run_ended.py of THIS tree (the one implementation; second review, finding 2)."""
    import importlib.util
    p = Path(__file__).resolve().parent.parent / "experiments" / "D58_pr3_rca" / "tools" / "run_ended.py"
    if not p.is_file():
        raise Refused(f"{p} is absent")
    spec = importlib.util.spec_from_file_location("d58_run_ended", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def declare_ended(logs: str, row: str, now_utc: str, proc: str | None = None) -> dict:
    """The explicit route for an interrupted or abandoned PR3 (run_pilot.sh writes PILOT_DONE only when it ends by
    itself; nobody writes PILOT_DONE by hand). The row must exist in docs/DECISION_LOG.md; the declaration records the
    launch commit and time and the start state, and is invalid once the run moves (run_ended.py)."""
    RE = _run_ended()
    try:
        return RE.declare(logs, row, now_utc, proc)
    except RE.NotDeclared as e:
        raise Refused(str(e)) from None


def check_ended(path: str, logs: str) -> dict:
    RE = _run_ended()
    try:
        return RE.check(path, logs)
    except RE.NotDeclared as e:
        raise Refused(str(e)) from None


# ---- CLI -------------------------------------------------------------------------------------------------------------
def _reading_opts(rest: list[str]) -> dict | None:
    o = {"kill_resume": True, "run_ended": None, "v8_cause": None, "logs": None, "git_repo": None}
    i = 0
    while i < len(rest):
        if rest[i] == "--no-kill-resume" and o["kill_resume"]:
            o["kill_resume"], i = False, i + 1
        elif rest[i] == "--run-ended" and i + 1 < len(rest) and o["run_ended"] is None:
            o["run_ended"], i = rest[i + 1], i + 2
        elif rest[i] == "--v8-cause" and i + 1 < len(rest) and o["v8_cause"] is None:
            o["v8_cause"], i = rest[i + 1], i + 2
        elif rest[i] == "--logs" and i + 1 < len(rest) and o["logs"] is None:
            o["logs"], i = rest[i + 1], i + 2
        elif rest[i] == "--git-repo" and i + 1 < len(rest) and o["git_repo"] is None:
            o["git_repo"], i = rest[i + 1], i + 2
        else:
            return None
    return o


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    cmd, a = argv[0], argv[1:]
    try:
        if cmd == "launch-commit" and len(a) == 1:
            print(launch_commit(a[0]))
        elif cmd == "selfcheck-key" and len(a) == 1:
            if not os.path.isfile(a[0]):
                raise Refused(f"{a[0]} is missing")
            print("ledgered keys:", ledger_keys(a[0]))
            k = selfcheck_key(a[0])
            print("selfcheck key:", k if k else "NONE (no ledger line)")
        elif cmd == "rejudge-compare" and len(a) == 6:
            _write_new(a[5], rejudge_compare(a[0], int(a[1]), a[2], int(a[3]), a[4]))
        elif cmd in ("reading", "recheck") and len(a) >= 6 and a[4] == "--launch-commit" \
                and _reading_opts(a[6:]) is not None:
            o = _reading_opts(a[6:])
            rj = _load(a[2]) if os.path.isfile(a[2]) else None
            ended = _load(o["run_ended"]) if o["run_ended"] else None   # validated by check-ended in post_pr3.sh
            now = reading(_load(a[0]), _load(a[1]), rj["status"] if rj else "NOT RUN",
                          kill_resume=o["kill_resume"], launch_commit=a[5], ended=ended, rejudge=rj,
                          v8_cause=o["v8_cause"], logs=o["logs"], git_repo=o["git_repo"])
            if cmd == "reading":
                _write_new(a[3], now)
            else:                                    # review V8 H1: the kept check file must still be what the
                kept = _load(a[3])                   # inputs give now (cause file, report, logs, re-judge, declaration)
                diff = sorted(k for k in set(kept) | set(now) if kept.get(k) != json.loads(json.dumps(now.get(k))))
                if diff:
                    raise Refused(f"{a[3]} no longer matches its inputs (keys {diff}; e.g. the V8 cause file changed, "
                                  f"was removed or its commit changed: kept v8 "
                                  f"{(kept.get('v8') or {}).get('decision')}, cause sha256 "
                                  f"{str(kept.get('v8_cause_sha256'))[:16]}; now "
                                  f"{(now.get('v8') or {}).get('decision')}, "
                                  f"{str(now.get('v8_cause_sha256'))[:16]}). The walk stops; re-read under a new "
                                  f"--name and tell the user")
                print(f"recheck: {a[3]} matches its inputs (mechanical reading {now['mechanical_outcome']}"
                      + (f", V8 {now['v8']['decision']}" if now.get("v8") else "") + ")")
        elif cmd == "declare-ended" and len(a) in (3, 4):
            import datetime as _dt
            _write_new(a[2], declare_ended(a[0], a[1],
                                           _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                                           a[3] if len(a) == 4 else None))
            print(f"written {a[2]}")
        elif cmd == "pilot-ended" and len(a) == 2:
            ok, why = _run_ended().pilot_ended(a[0], a[1])
            if not ok:
                raise Refused(f"PR3 has not ended: {why}")
            print(f"PR3 ended: {why}")
        elif cmd == "check-ended" and len(a) == 2:
            d = check_ended(a[0], a[1])
            print(f"run ended without PILOT_DONE, declared {d['declared_utc']} under {d['row']}")
        elif cmd == "row-exists" and len(a) == 2:
            if not _run_ended().row_exists(a[0], a[1]):
                raise Refused(f"{a[0]} is not a row of {_run_ended().decision_log(a[1])}")
        elif cmd == "mem-threshold" and len(a) == 3:
            _write_new(a[2], mem_threshold(_load(a[0]), _load(a[1])))
        else:
            print(f"usage error: {' '.join(argv)}\n{__doc__}", file=sys.stderr)
            return 2
    except Refused as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    except FileExistsError as e:
        print(f"REFUSED: {e.filename} exists (outputs are never overwritten)", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
