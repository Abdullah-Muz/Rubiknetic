"""Was every tour lost in flight re-run? (rule 4 of the scored-run crash rules, RW7; PROPOSAL; not a frozen path)

Written 2026-12-23 while PR3's start 3 ran, before any PR3 record was opened, after the independent review
(docs/REVIEW_CRASH_RULES_2026-12-23.md on g4-post-pr3-plan, finding 6): neither verdict.py nor verify_g4.py notices a
missing re-run of a lost tour, because verdict.py holds the verdict pending only for the registered re-run keys. Run
this BEFORE the first verdict after the run has stopped; exit 0 is required. Revised after the review's closure check
(N3: a refused start shifts the log numbers). Tests: tools/test_check_lost_tour_reruns.py (FREEZE_COMMIT_EDITS.md
section 2.10).

Reads only: RESULTS/MANIFEST.json (the trial order and its SHA-256), RESULTS/STARTS.txt (each start's `present`
list), RESULTS/LEDGER.txt (the records at the end), the last line of each LOGS/start<k>.log ("start<k> exit N", by
run_scored.sh) and its "INTERRUPTED after" line, and SELFCHECK/SELFCHECK_RUNS.txt (selfcheck.py's log). No record,
no array, no tour result is opened. Writes nothing.

A tour is lost in flight (RW7 rule 4) when start k ended without exit 0 after the tour had been handed to the worker
and before its record was written: the first trial in the manifest's order without a record when start k ended
(the `present` list of start k+1; for the last start, LEDGER.txt), unless start k ended in a MEMWAIT stop
("INTERRUPTED after … low memory before tour"), which loses no tour. A lost tour that never got a record (an inside
stop at the last start) cannot be re-run and is listed as such, not as missing.

Pairing (closure check N3): run_scored.sh numbers its logs by the logs already there, run.py its STARTS lines by the
lines already there, and a start that run.py refuses (exit 2) writes a log but no STARTS line. The start logs are
therefore taken in their number order, those ending in "exit 2" are left out, and the rest are paired with the
STARTS lines in order; if the two counts differ (for example a start killed before it wrote its STARTS line), the
input is unusable (exit 2) and the pairing must be made by hand from the logs' times.

For each lost tour with a record: OK when SELFCHECK_RUNS.txt holds a "result" line for its key and this manifest with
identical true; NOT IDENTICAL when only non-identical results exist (the verdict reads them as INVALID); MISSING
otherwise (aborted attempts are counted). The hash chain of SELFCHECK_RUNS.txt is verdict.py's to check, not this.

  python -B tools/check_lost_tour_reruns.py --results experiments/E9_scored_g4/results \
      --logs experiments/E9_scored_g4/scored_logs [--selfcheck DIR] [--json]
Exit codes: 0 every lost tour re-run identically (or none lost); 1 something missing or not identical; 2 unusable input.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

EXIT_RE = re.compile(r"^start(\d+) exit (-?\d+)\s*$")
MEMWAIT_STOP = "low memory before tour"


def _lines(p: Path) -> list[dict]:
    if not p.is_file():
        return []
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def start_end(log: Path, k: int) -> dict:
    """{exit: int or None, memwait_stop: bool, log: bool} from a start log (its last exit line and any INTERRUPTED
    line); nothing else is read from it."""
    if not log.is_file():
        return {"exit": None, "memwait_stop": False, "log": False}
    rc, mw = None, False
    for x in log.read_text(encoding="utf-8", errors="replace").splitlines():
        m = EXIT_RE.match(x)
        if m and int(m[1]) == k:
            rc = int(m[2])
        if x.startswith("INTERRUPTED after") and MEMWAIT_STOP in x:
            mw = True
    return {"exit": rc, "memwait_stop": mw, "log": True}


LOG_RE = re.compile(r"^start(\d+)\.log$")


def paired_logs(logs: Path, n_starts: int) -> list[tuple[int, dict]]:
    """[(log number, start_end)] for the starts that wrote a STARTS line, in order (closure check N3)."""
    found = sorted((int(m[1]), p) for p in (logs.iterdir() if logs.is_dir() else []) if (m := LOG_RE.match(p.name)))
    ends = [(n, start_end(p, n)) for n, p in found]
    kept = [(n, e) for n, e in ends if e["exit"] != 2]
    if len(kept) != n_starts:
        raise ValueError(f"{len(kept)} start log(s) not ending in exit 2 ({len(found)} in all) but {n_starts} STARTS "
                         "line(s): the logs cannot be paired with the starts by order; pair them by hand from the "
                         "logs' times")
    return kept


def lost_tours(results: Path, logs: Path) -> tuple[list[dict], str]:
    man_b = (results / "MANIFEST.json").read_bytes()
    order = [(t["exp"], t["tid"]) for t in json.loads(man_b)["trials"]]
    starts = _lines(results / "STARTS.txt")
    if not starts:
        raise ValueError("STARTS.txt is empty or absent")
    at_end = {(x["exp"], x["tid"]) for x in _lines(results / "LEDGER.txt")}
    out = []
    for i, (s, (n, end)) in enumerate(zip(starts, paired_logs(logs, len(starts)))):
        k = s.get("k", i + 1)
        present = ({tuple(x) for x in starts[i + 1]["present"]} if i + 1 < len(starts) else at_end)
        missing = [key for key in order if key not in present]
        if end["exit"] == 0 or end["memwait_stop"] or not missing:
            continue
        key = missing[0]
        out.append({"start": k, "log": f"start{n}.log", "exp": key[0], "tid": key[1], "exit": end["exit"],
                    "has_record": key in at_end})
    return out, hashlib.sha256(man_b).hexdigest()


def reruns(selfcheck: Path, man_sha: str) -> dict:
    res: dict = {}
    started: dict = {}
    for x in _lines(selfcheck / "SELFCHECK_RUNS.txt"):
        if x.get("manifest_sha256") != man_sha:
            continue
        if x.get("event") == "start":
            started[x.get("attempt")] = x.get("key")
        elif x.get("event") == "result":
            res.setdefault(x.get("key"), []).append(bool(x.get("identical") is True))
            started.pop(x.get("attempt"), None)
    aborted: dict = {}
    for key in started.values():
        aborted[key] = aborted.get(key, 0) + 1
    return {"results": res, "aborted": aborted}


def check(results: Path, logs: Path, selfcheck: Path) -> tuple[int, list[dict]]:
    lost, man_sha = lost_tours(results, logs)
    rr = reruns(selfcheck, man_sha)
    rc = 0
    for x in lost:
        key = f"{x['exp']}/{x['tid']}"
        got = rr["results"].get(key, [])
        x["aborted_attempts"] = rr["aborted"].get(key, 0)
        if not x["has_record"]:
            x["status"] = "NO RECORD (inside stop at the last start): not re-run"
        elif any(got):
            x["status"] = "OK"
        elif got:
            x["status"] = "NOT IDENTICAL"
            rc = 1
        else:
            x["status"] = "MISSING"
            rc = 1
    return rc, lost


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--results", required=True)
    ap.add_argument("--logs", required=True, help="scored_logs (start<k>.log)")
    ap.add_argument("--selfcheck", help="default: RESULTS/../selfcheck_runs")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    results = Path(a.results)
    sc = Path(a.selfcheck) if a.selfcheck else results.parent / "selfcheck_runs"
    try:
        rc, lost = check(results, Path(a.logs), sc)
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(f"UNUSABLE: {type(e).__name__}: {e}", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps({"exit": rc, "lost": lost}, indent=1))
    else:
        for x in lost:
            print(f"start {x['start']} ({x['log']}, exit {x['exit']}): lost {x['exp']}/{x['tid']}: {x['status']}"
                  + (f"; {x['aborted_attempts']} aborted attempt(s)" if x["aborted_attempts"] else ""))
        print(f"{len(lost)} lost tour(s); " + ("every one re-run identically or without a record" if rc == 0 else
                                             "NOT complete: re-run before the verdict"))
    return rc


if __name__ == "__main__":
    sys.exit(main())
