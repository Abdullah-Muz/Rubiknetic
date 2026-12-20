"""Helpers of tools/post_pr3.sh (after the round-3 pilot PR3; PROPOSAL tooling, never run for real). JSON only: no
MuJoCo, no simulation, no git; every output file is new (opened with mode "x", never overwritten).

Subcommands (exit 0 ok, 2 refused / input problem):
  launch-commit LOGS                   the head of LOGS/HEAD_at_launch.txt (every "head" line must agree)
  selfcheck-key LEDGER                 P-200 (3) rule, kept for round 3 (round-3 row P-NEW-P, PROPOSAL): the lowest-seed
                                       trial with a ledger line; prints "ledgered keys: [...]" and "selfcheck key: K"
  rejudge-compare VTXT RC_V DUMP RC_D REPORT OUT
                                       verify_g4.py output vs criteria.py (g4_criteria_dump.py) vs the D36 report's
                                       per-trial pass_ (post_pr2.sh A3b, unchanged rule); writes OUT
  reading REPORT TRIALS REJUDGE OUT [--no-kill-resume]
                                       the mechanical PR3 reading (below); writes OUT
  mem-threshold REPORT PR2_REPORT OUT  P-186 (2) rule on max(PR2, PR3) peak RSS (round-3 row P-NEW-P); writes OUT

The PR3 reading (P-200 (1) as carried to round 3 by P-208 (2) "pass rule 10 of 10 (as P-200 (1))"): PASS iff the run
state is COMPLETE, the smoke verdict is PASS, every registered trial (TRIALS: label PR3, hold c1) has exactly one
per-trial row and every row passes, the counts are n_pass == n_tours == len(TRIALS) with no failure and nothing not
evaluated, the kill-and-resume check is PASS (unless the launcher
log says kill_resume 0: then PASS or n/a) and the D8 gate is PASS. A carry RCA trigger
(row 7) is a finding, never a failure. UNDECIDABLE (the user decides outside the script): a section error in a, b or h,
an unreadable rule field, an integrity status (INVALID, RERUN_REQUIRED), a D8 gate NO_HANDOFF / NO_RECORDS, or a
report whose trial ids, label or holds do not match TRIALS. INCOMPLETE: anything else with a run state other than
COMPLETE. FAIL: COMPLETE and a rule row fails. Unlike post_pr2.sh it never assumes a pass: both outcomes have a path.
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
        rep = {str(x["id"]).split("/")[-1]: x.get("pass_") for x in rows}
    except Exception as e:  # noqa: BLE001
        rep = None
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
    return {"status": status, "why": why, "n_tours": len(tids), "per_tour": per, "verify_g4_exit": rc_v,
            "criteria_dump_exit": rc_d, "comparison_line": cmp_line, "final_line": final, "report_only": report_only,
            "rule": "AGREE iff verify_g4.py exits 0 (run level OK, every tour agrees with criteria.py on pass, reason, "
                    "first failing criterion and criterion-id set) and criteria.py's pass equals the D36 report's "
                    "per-trial pass_ for every tour; anything else stops the walk (never resolved by the script)",
            "note": "records only, no simulation; --skip-git-check (PR3 records uncommitted until the commit STOP)"}


# ---- the PR3 reading -------------------------------------------------------------------------------------------------
def _get(f):
    try:
        return f()
    except Exception as e:  # noqa: BLE001
        return f"UNREADABLE: {type(e).__name__}: {e}"


def _unreadable(v) -> bool:
    return isinstance(v, str) and v.startswith("UNREADABLE")


def reading(report: dict, trials: dict, rejudge_status: str = "NOT RUN", kill_resume: bool = True) -> dict:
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
    if why:
        out = "UNDECIDABLE"
    elif f["1_run_state"] != "COMPLETE":
        out = "INCOMPLETE"
    else:
        c = f["4_counting_all"]
        ids = sorted(str(x.get("id")) for x in rows)
        n = len(ts)
        kr_ok = f["5_kill_resume_check"] == "PASS" if kill_resume else f["5_kill_resume_check"] in ("PASS", "n/a")
        ok = (st == "PASS" and ids == want and all(x.get("pass_") is True for x in rows)
              and c["n_pass"] == c["n_tours"] == n and c["n_fail"] == 0 and c["n_not_evaluated"] == 0
              and kr_ok and f["6_d8_gate"] == "PASS")
        out = "PASS" if ok else "FAIL"
    failing = [] if _unreadable(rows) else [x.get("id") for x in rows if x.get("pass_") is not True]
    unknown = [k for k in ("7_n_rca_required",) if _unreadable(f[k])]
    return {"rule": "P-200 (1) as carried to round 3 by P-208 (2): PASS iff COMPLETE, smoke verdict PASS, every "
                    "registered PR3 trial has one passing row (n of n, n = len(trials)), kill-and-resume PASS, D8 PASS; "
                    "row 7 (carry RCA trigger) is a finding, not a failure",
            "fields": f, "mechanical_outcome": out, "undecidable_why": why, "failing_trials": failing,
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
    return {"rule": "P-186 (2) on max(PR2, PR3) peak RSS (round-3 row P-NEW-P, PROPOSAL; same controller code)",
            "peak_rss_mb": {"PR3": p3, "PR2": p2, "used": peak}, "min_free_mem_gb": mem_rule_gb(peak),
            "pr3_only_gb": mem_rule_gb(p3), "change_from_2_0": mem_rule_gb(peak) != 2.0}


# ---- CLI -------------------------------------------------------------------------------------------------------------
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
        elif cmd == "reading" and len(a) in (4, 5) and a[4:] in ([], ["--no-kill-resume"]):
            rej = _load(a[2])["status"] if os.path.isfile(a[2]) else "NOT RUN"
            _write_new(a[3], reading(_load(a[0]), _load(a[1]), rej, kill_resume=not a[4:]))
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
