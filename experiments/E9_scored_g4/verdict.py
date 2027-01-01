"""G4 verdict driver (experiments/PHASE_4_G4_PREREGISTRATION_DRAFT.md §5.6, §7.4, §7.6; DRAFT, NOT IN FORCE).
Freeze-readiness proposal item N1: the end-to-end path from a results folder to a kept verdict file.

    integrity.py (run integrity, §5.6 INVALID causes, §7.1-§7.4)  ->  criteria.aggregate (§5, §5.6)  ->  verdict file

Steps (as G2's analyze.py, E8_scored_g2/analyze.py, with G4's split into integrity.py and criteria.py):
  1. integrity.integrity() runs twice; when the two runs disagree the result is RERUN_REQUIRED, never a verdict (§7.4).
  2. One criteria entry per manifest trial: the record integrity parsed (None when it has no record), the manifest's
     draw seed and sequence, the block (scored: the manifest's experiment G4-1..G4-6; smoke: from the record's fault),
     the trace rows ("tr" of <tid>.trace.npz) for TF5 records (§5.5 TF5 latency), and for clean and TF1 records the
     carry values computed from their trace and phase names (criteria.carry_report; P-187 N-R3-2 A, reported only,
     with the pre-registered 0.10 mm post-carry static-drift RCA trigger; the verdict status does not depend on it).
  3. criteria.aggregate(entries, integrity_problems, n_starts, excluded, compile_failures, n_draws): INVALID when
     integrity found any problem; INCOMPLETE / NOT PASSED (after MAX_STARTS starts) when a record is missing; PASS when
     every judged trial passes (zero tolerance); NOT PASSED otherwise. A failing judged scored record while records are
     missing (review 1 NR1) is shown first in the report; its status follows criteria.FAILED_WHILE_INCOMPLETE_RULE
     (None: undecided, INCOMPLETE and listed as unresolved; "not_passed", P-192 NR1 a: NOT PASSED, final only once
     the run has stopped: MAX_STARTS starts used, or --run-stopped abandoned; until then the pending
     input "run_stopped" keeps it PROVISIONAL). F2 (P-202 (2)): a scored INCOMPLETE with no failed
     record becomes NOT PASSED when --run-stopped abandoned is given (stopped_incomplete).
  4. §5.6 / §7.6 (addendum R3-60, review 1 NB3): EVERY selfcheck.py rerun attempt in the registered folder
     RESULTS_DIR/../selfcheck_runs (selfcheck_dir; fixed by the results folder, not chosen by the operator) is read
     for this manifest. A non-identical result, or a folder that does not reconcile with its hash-chained log
     SELFCHECK_RUNS.txt (a deleted, added or edited result, an unlogged file, a broken chain), makes the run INVALID
     and clears the selfcheck input (P-188 X-2 b: INVALID, not pending; final when nothing else is open). A registered
     re-run key without an identical result keeps the input pending (PROVISIONAL). A started attempt without a result
     is reported. Files given with --selfcheck are a cross-check only (matched by SHA-256 against the logged results;
     never a verdict input). Residual (stated, not closed here): deleting the LAST attempt wholesale (its log lines,
     result file and attempt folder) leaves a valid shorter chain; committing SELFCHECK_RUNS.txt after each attempt,
     as STARTS.txt / LEDGER.txt are committed (§7.3), anchors it outside the folder.
  5. (scored) the registered list's rules are checked again (scored_list.py, pre-review B4): a broken rule makes the
     run INVALID; an undecided rule parameter keeps the verdict pending.
  5b. (scored) PASS must be proven (P-300, rules 4 and 6). A scored run is PASS only if all of this holds; what is unknown makes it
     INCOMPLETE ("not yet"), never PASS and never silently NOT PASSED:
     - every start log, every line of STARTS.txt and every re-run ended well (log_end()), or one line in RESULTS_DIR/../scored_logs/
       INTERRUPTIONS.txt says what ended it. The line names the log and its launch time, so that it can never stand for another start.
       "inside" once, "not shown" twice, or a proof in the log that our own program broke off (a signal of its own, a Python error that
       only our own code can raise), whatever the line says: NOT PASSED, final by itself, also over an INVALID;
     - every tour lost in flight has an identical repeat (selfcheck.py rerun);
     - the second judge, tools/verify_g4.py, asked here on the same files (second_judge()), says PASS and agrees on every tour.
     --failed-by-rule states an end by rule 6 that no file shows.
  6. Every unresolved item is reported: criteria.py's TBD constants (criteria.unresolved()) and the inputs this driver
     settles (UNRESOLVED_INPUTS, each cleared only by the condition named in pending_inputs()). A verdict with any
     unresolved item is PROVISIONAL ("final": false); a smoke run is never a G4 verdict. "final" is true only for a
     scored run with run.py FROZEN, nothing unresolved and status PASS, NOT PASSED or INVALID.
  7. Report only (P-188 D-4 a; option b, an integrity finding, was not chosen): what each STARTS line logged as its
     frozen-path git status (integrity.starts_tree_notes: dirty paths, not read, or a runner before D-4), shown as
     "starts_tree_notes" and in the report; it never changes the status, "final" or any other field.

Modes: "scored" judges trials whose manifest entry is scored; "smoke" (the D10 pilot) judges every trial as if scored
(the record's `scored: false` is runner metadata), and its verdict is labelled unscored.

Read-only on the results folder: files are opened for reading only. The verdict is written beside it as
verdict_runs/VERDICT_<UTC %Y%m%dT%H%M%S.%fZ>.md and .json in exclusive-create mode (integrity.keep_verdict_run): an
existing name is never overwritten, and there is no "latest" file that would be.

Usage (WSL, repo root):
  python experiments/E9_scored_g4/verdict.py RESULTS_DIR --mode smoke --trials TRIALS_FILE
  python experiments/E9_scored_g4/verdict.py RESULTS_DIR --mode scored [--trials FILE] [--excluded N
         --compile-failures N] [--selfcheck SELFCHECK.json ...] [--run-stopped abandoned]
         (--excluded/--compile-failures/--selfcheck: cross-checks only)
Exit codes: 0 PASS, 1 NOT PASSED / INCOMPLETE, 4 INVALID / RERUN_REQUIRED.
"""
from __future__ import annotations

import argparse
import ast
import builtins
import hashlib
import importlib
import json
import re
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
# package path (experiments/ is a namespace package), as tests/test_scored_g4_runner.py imports the runner
I = importlib.import_module("experiments.E9_scored_g4.integrity")
C = importlib.import_module("experiments.E9_scored_g4.criteria")
SL = importlib.import_module("experiments.E9_scored_g4.scored_list")
AIM = importlib.import_module("experiments.E9_scored_g4.aim_check")     # P-277: angles worked out again from the plans

SCORED_TRIALS_FILE = HERE / "scored_trials.json"   # run.py's registered scored list (written at the freeze; not yet)
SELFCHECK_KIND = "G4 selfcheck rerun (draft §7.6)"   # selfcheck.py's result "kind"
SELFCHECK_MODE = "full"                             # §7.6: whole arrays bitwise equal (not a prefix)
# §7.6 / addendum R3-60 / review 1 NB3: the registered folder of the re-runs, fixed by the results folder (never chosen
# by the operator), its append-only hash-chained log, and the names selfcheck.py writes there (selfcheck.py imports
# these; this module never imports selfcheck.py or run.py)
SELFCHECK_DIRNAME = "selfcheck_runs"                # RESULTS_DIR/../selfcheck_runs, beside verdict_runs
SELFCHECK_LOG = "SELFCHECK_RUNS.txt"
SELFCHECK_EVENTS = ("start", "result", "end")       # "end": the re-run broke off with a Python error, "error"

# §7.3, rule 6 of P-300: how every start and every re-run ended. The launcher (run_scored.sh) writes the start logs there
LOGS_DIRNAME = "scored_logs"                        # RESULTS_DIR/../scored_logs, beside selfcheck_runs
INTERRUPTIONS = "INTERRUPTIONS.txt"                 # "start2.log 2027-01-31T12:00:00Z: outside | why, evidence"; written before a resume
CAUSE_RE = re.compile(r"^(start\d+\.log|STARTS \d+|rerun \d+) (no time|\S+): (outside|inside|not shown) \| \S")
LAUNCH_RE = re.compile(r"\Alaunch \d+ (\S+) ")     # the launcher's first line in a start log: number, time, boot id
STARTED_RE = re.compile(r"^start (\d+): commit ", re.M)       # run.py's own line, printed after its line in STARTS.txt
EXIT_RE = re.compile(r"^start\d+ exit (-?\d+)\s*\Z", re.M)    # the launcher's last line
STOP_RE = re.compile(r"^INTERRUPTED after \S+ s: (.*)$", re.M)
MEMWAIT = "low memory before tour "                 # no tour was in flight: a clean end
LOAD_FAILED = "OSError: model load failed"          # run.run_job: three attempts to begin a tour failed; their errors stand behind it
OWN_SIGNALS = {4: "illegal instruction", 5: "trap", 6: "abort", 7: "bus error", 8: "arithmetic error", 11: "segmentation fault", 31: "bad system call"}
EITHER = ("KeyboardInterrupt", "BrokenProcessPool", "CalledProcessError", "TimeoutExpired", "EOFError", "UnpicklingError")      # with every MemoryError and OSError: the name does not tell whose fault it was
NOT_SHOWN_ALLOWED = 1                               # per run, starts and re-runs together

# Inputs this driver settles; reported as unresolved (never guessed) until the condition in pending_inputs() holds.
# (The stored-pass clause, brief #7, and the failure-reason table, brief #8, are criteria.py constants decided by
# P-187: STORED_PASS_RULE "invalid_if_present", FAILURE_REASON_TABLE = FRP Q2's table.)
UNRESOLVED_INPUTS = {
    "selfcheck": "§7.6 reproducibility re-run: cleared when the registered list names its re-run trials "
                 "(selfcheck_rerun; scored_list R9, brief #12) and the registered folder RESULTS_DIR/../selfcheck_runs "
                 "holds an identical full-mode selfcheck result for this manifest for every one of them; also cleared "
                 "when a result there is not identical or the folder does not reconcile (the run is then INVALID, "
                 "P-188 X-2 b)",
    "plan_counts": "§3.3 (3) / P-183 D6: cleared when the D6 counts are derived from the manifest's skipped_draws by "
                   "the registered vocabulary (scored_list D6_COUNT_SOURCE 'manifest', P-187 N-R3-8 a) and, when "
                   "--excluded / --compile-failures are given (a cross-check only), they equal the derived counts",
    "list_rules": "scored list rules (scored_list.py, pre-review B4): cleared when no rule parameter is undecided",
}
# P-192 NR1 a: "a scored run that STOPS (start cap, compute cap or abandonment) after one or more scored records have
# failed is NOT PASSED, final once every other pending input is resolved". criteria.aggregate gives NOT PASSED as soon as
# a judged scored record fails while a trial lacks a record (PASS is no longer reachable); whether the run has stopped is
# not in the results folder unless the start cap is used up. So that NOT PASSED stays non-final (input "run_stopped")
# until MAX_STARTS starts are used or the operator states the stop with --run-stopped (DISCREPANCIES D-4 of the rev3
# candidate). Here only "final" waits for that case; F2 (P-202 (2)) changes the status of a scored
# INCOMPLETE with no failed record to NOT PASSED once --run-stopped is given.
RUN_STOP_REASONS = ("abandoned",)   # stated by the operator; the start cap is read from STARTS.txt
RUN_STOPPED_INPUT = ("run_stopped: P-192 NR1 a: NOT PASSED with judged scored record(s) failing while trial(s) lack a "
                     "record is final only once the run has stopped (start cap, compute cap or abandonment); cleared "
                     "when MAX_STARTS starts are used or --run-stopped abandoned is given after the stop")


def sha256_file(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def runner_frozen_flag(runner: Path = I.RUNNER) -> bool | None:
    """run.py's FROZEN, read from its source (no import)."""
    for node in ast.parse(Path(runner).read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "FROZEN" for t in node.targets):
            return bool(ast.literal_eval(node.value))
    return None


def load_trace_arrays(path: Path):
    """(trace rows "tr", phase-name list "phases") of a ledgered <tid>.trace.npz, read-only; None for what is absent
    or unreadable."""
    import numpy as np
    try:
        with np.load(path, allow_pickle=False) as z:
            tr = np.array(z["tr"]) if "tr" in z.files else None
            names = [str(x) for x in z["phases"]] if "phases" in z.files else None
            return tr, names
    except (OSError, ValueError, KeyError):
        return None, None


def load_trace(path: Path):
    """The trace rows ("tr") of a ledgered <tid>.trace.npz, read-only; None if absent or unreadable."""
    return load_trace_arrays(path)[0]


def _fault_id(rec) -> str | None:
    f = rec.get("fault") if isinstance(rec, dict) else None
    return f.get("id") if isinstance(f, dict) else None


def entries(out: Path, manifest: dict, recs: dict, mode: str, plan_root: Path = REPO) -> list[dict]:
    """One criteria.aggregate entry per manifest trial (manifest order). Traces: a TF5 record keeps its trace rows
    (§5.5 TF5 latency); a clean or TF1 record gets its carry values (P-187 N-R3-2 A, reported only) computed here
    from its trace and phase names, and the trace is not kept (memory: one trace at a time)."""
    ents = []
    for t in manifest.get("trials", []):
        k = (t["exp"], t["tid"])
        rec = recs.get(k)
        e = {"id": f"{k[0]}/{k[1]}", "exp": t["exp"], "record": rec, "draw_seed": t.get("draw_seed"), "moves": t.get("sequence"),
             "scored": bool(t.get("scored")) if mode == "scored" else True}
        if t.get("plan"):
            e["aim_angles"] = AIM.expected_of_file(Path(plan_root) / t["plan"])
        if mode == "scored":
            e["block"] = t["exp"]
        fid = _fault_id(rec)
        if fid == "TF5":
            e["trace"] = load_trace(I.arr_path(out, k, "trace"))
        elif isinstance(rec, dict) and (rec.get("fault") is None or fid == "TF1"):
            tr, names = load_trace_arrays(I.arr_path(out, k, "trace"))
            e["carries"] = C.carry_report(rec, tr, names)
            del tr
        ents.append(e)
    return ents


def selfcheck_dir(results: Path) -> Path:
    """The registered folder of the §7.6 re-runs of a results folder: RESULTS_DIR/../selfcheck_runs."""
    return Path(results).resolve().parent / SELFCHECK_DIRNAME


def selfcheck_attempt_dir_name(attempt: int) -> str:
    return f"attempt_{attempt:04d}"


def selfcheck_result_name(attempt: int, key: str) -> str:
    exp, _, tid = str(key).partition("/")
    return f"SELFCHECK_{attempt:04d}_{exp}_{tid}.json"


def whole_lines(b: bytes) -> tuple[bytes, bytes]:
    """(the finished lines, a torn last one). A last line that is a whole JSON object lacks nothing but its line end and is finished (run.py
    has the same function; a test compares them)."""
    n = b.rfind(b"\n") + 1
    try:
        return (b + b"\n", b"") if b[n:] and isinstance(json.loads(b[n:]), dict) else (b[:n], b[n:])
    except ValueError:
        return b[:n], b[n:]


def _sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def read_selfcheck_log(d: Path) -> tuple[list[dict], list[str]]:
    """(the log lines, problems) of d/SELFCHECK_RUNS.txt, read-only. Each line must parse, carry n = its line number
    and prev_sha256 = SHA-256 of the file bytes before it (hash chain); "start" lines number the attempts 1, 2, ...;
    a "result" line names an earlier start of the same attempt, key and manifest, at most one per attempt. An absent
    log is an empty one."""
    p = Path(d) / SELFCHECK_LOG
    if not p.is_file():
        return [], []
    data = whole_lines(p.read_bytes())[0]            # a torn last line: broken_off()
    probs, lines, starts, done = [], [], {}, set()
    pos = 0
    for i, raw in enumerate(data.split(b"\n")[:-1]):
        prev, pos = _sha_bytes(data[:pos]), pos + len(raw) + 1
        try:
            x = json.loads(raw)
        except ValueError:
            x = None
        if not isinstance(x, dict):
            probs.append(f"{SELFCHECK_LOG} line {i + 1} does not parse")
            continue
        lines.append(x)
        if x.get("n") != i + 1:
            probs.append(f"{SELFCHECK_LOG} line {i + 1}: n = {x.get('n')!r}")
        if x.get("prev_sha256") != prev:
            probs.append(f"{SELFCHECK_LOG} line {i + 1}: hash chain broken (prev_sha256 differs from the file before "
                         "it)")
        ev, att = x.get("event"), x.get("attempt")
        if ev == "start":
            if att != len(starts) + 1:
                probs.append(f"{SELFCHECK_LOG} line {i + 1}: start of attempt {att!r}, expected {len(starts) + 1}")
            starts[att] = x
        elif ev in ("result", "end"):
            s = starts.get(att)
            if s is None:
                probs.append(f"{SELFCHECK_LOG} line {i + 1}: result of attempt {att!r} that was never started")
            elif (s.get("key"), s.get("manifest_sha256")) != (x.get("key"), x.get("manifest_sha256")):
                probs.append(f"{SELFCHECK_LOG} line {i + 1}: result of attempt {att} names another key or manifest "
                             "than its start")
            if att in done:
                probs.append(f"{SELFCHECK_LOG} line {i + 1}: a second result or end of attempt {att!r}")
            done.add(att)
        else:
            probs.append(f"{SELFCHECK_LOG} line {i + 1}: event {ev!r} not in {SELFCHECK_EVENTS}")
    return lines, probs


def broken_off(d: Path) -> dict:
    """What a power cut can have left in the registered folder, read-only; empty when nothing is to be done: {"log": the last line is torn or
    lacks its line end, "dir": the empty folder of an attempt without a start line, "result": (attempt, its start line, file), the result
    of the last attempt that did not get its line}. selfcheck.py mends it before the next attempt (P-300, rule 6: always resumed)."""
    p, out = Path(d) / SELFCHECK_LOG, {}
    if not Path(d).is_dir():
        return out
    raw = p.read_bytes() if p.is_file() else b""
    if whole_lines(raw)[0] != raw:
        out["log"] = True
    lines, probs = read_selfcheck_log(d)
    if probs:                                        # a finished line is wrong: damage, not a power cut
        return {}
    starts = [x for x in lines if x.get("event") == "start"]
    new = Path(d) / selfcheck_attempt_dir_name(len(starts) + 1)
    if new.is_dir() and not any(new.iterdir()):
        out["dir"] = new
    if starts and isinstance(starts[-1].get("key"), str) and not any(x.get("event") != "start" and x.get("attempt") == len(starts) for x in lines):
        f = Path(d) / selfcheck_result_name(len(starts), starts[-1]["key"])
        if f.is_file():
            out["result"] = (len(starts), starts[-1], f)
    return out


def selfcheck_runs_findings(results: Path, manifest_sha: str | None) -> dict:
    """Every §7.6 attempt in the registered folder (read-only). Returns {"folder", "attempts" (this manifest's
    results: attempt, key, identical, file), "aborted" (this manifest's starts without a result; reported),
    "folder_problems" (the folder does not reconcile with its log: hash chain, a deleted, added or edited result file, a
    file or folder the log does not name, a missing attempt folder), "nonidentical" (this manifest's non-identical
    results), "problems" (both: each makes the run INVALID, §5.6 / §7.6, P-188 X-2 b)}."""
    d = selfcheck_dir(results)
    out = {"folder": str(d), "attempts": [], "aborted": [], "folder_problems": [], "nonidentical": [], "problems": [], "own_errors": [], "broken_off": broken_off(d)}
    if not d.is_dir():
        return out
    lines, probs = read_selfcheck_log(d)
    probs = [f"§7.6 selfcheck folder {d}: {p}" for p in probs]
    cut = out["broken_off"]                          # no damage: selfcheck.py mends it; until then rule6() keeps the verdict open
    allowed, results_of = {SELFCHECK_LOG, *([cut["dir"].name] if "dir" in cut else []), *([cut["result"][2].name] if "result" in cut else [])}, {}
    errors = {x.get("attempt"): x.get("error") for x in lines if x.get("event") == "end"}
    for x in lines:
        att, key = x.get("attempt"), x.get("key")
        if not isinstance(att, int) or isinstance(att, bool):
            continue                                 # read_selfcheck_log reported it
        if x.get("event") == "start":
            allowed.add(selfcheck_attempt_dir_name(att))
            if not (d / selfcheck_attempt_dir_name(att)).is_dir():
                probs.append(f"§7.6 selfcheck folder {d}: attempt folder {selfcheck_attempt_dir_name(att)} missing")
            continue
        if x.get("event") != "result":
            continue
        name = x.get("file")
        if name != selfcheck_result_name(att, key):
            probs.append(f"§7.6 selfcheck folder {d}: attempt {att} names result file {name!r}, expected "
                         f"{selfcheck_result_name(att, key)!r}")
            continue
        allowed.add(name)
        fp = d / name
        if not fp.is_file():
            probs.append(f"§7.6 selfcheck folder {d}: logged result {name} is missing")
            continue
        data = fp.read_bytes()
        if _sha_bytes(data) != x.get("file_sha256"):
            probs.append(f"§7.6 selfcheck folder {d}: result {name} differs from its logged SHA-256")
            continue
        try:                                         # explicit type checks, no assert (python -O strips asserts)
            s = json.loads(data)
        except ValueError:
            s = None
        want = {"kind": SELFCHECK_KIND, "manifest_sha256": x.get("manifest_sha256"), "key": key, "attempt": att,
                "comparison_mode": SELFCHECK_MODE, "identical": x.get("identical")}
        bad = [k for k, v in want.items() if not isinstance(s, dict) or s.get(k) != v]
        if bad or not isinstance(x.get("identical"), bool):
            probs.append(f"§7.6 selfcheck folder {d}: result {name} does not match its log line ({bad})")
            continue
        results_of[att] = {"attempt": att, "key": key, "identical": x["identical"], "file": str(fp),
                           "manifest_sha256": x.get("manifest_sha256"), "own_error": s.get("harness_exception") is True}
    for e in sorted(d.iterdir()):
        if e.name not in allowed:
            probs.append(f"§7.6 selfcheck folder {d}: {e.name} is not named by {SELFCHECK_LOG} (unlogged)")
    for x in lines:
        if x.get("event") != "start" or x.get("manifest_sha256") != manifest_sha or manifest_sha is None:
            continue
        r = results_of.get(x.get("attempt"))
        if r is None:
            if "result" not in cut or cut["result"][0] != x.get("attempt"):
                out["aborted"].append({"attempt": x.get("attempt"), "key": x.get("key"), "time": x.get("time"), "error": errors.get(x.get("attempt"))})
            continue
        out["attempts"].append({k: r[k] for k in ("attempt", "key", "identical", "file")})
        if not r["identical"]:
            msg = f"§7.6 reproducibility re-run of {r['key']} (attempt {r['attempt']}) is not bitwise identical ({r['file']})"
            out["nonidentical"].append(msg)
            if r["own_error"]:                       # not another result, but no result: our own program broke off
                out["own_errors"].append((r["attempt"], x.get("time")))
    out["folder_problems"] = probs
    out["problems"] = probs + out["nonidentical"]
    return out


def selfcheck_cross_check(paths: list[Path], manifest_sha: str | None, runs: dict) -> list[str]:
    """--selfcheck files are a cross-check only (review 1 NB3): reported, never a verdict input. Each is matched by
    SHA-256 against the results logged in the registered folder."""
    logged = {}
    for a in runs.get("attempts", []):
        try:
            logged[_sha_bytes(Path(a["file"]).read_bytes())] = a["attempt"]
        except OSError:
            pass
    notes = []
    for p in paths:
        try:                                     # explicit type check, no assert (python -O strips asserts)
            raw = Path(p).read_bytes()
            s = json.loads(raw)
        except (OSError, ValueError):
            raw, s = None, None
        if not isinstance(s, dict):
            notes.append(f"selfcheck file {p} unreadable: ignored")
        elif s.get("kind") != SELFCHECK_KIND:
            notes.append(f"selfcheck file {p}: not a selfcheck rerun result: ignored")
        elif s.get("manifest_sha256") != manifest_sha:
            notes.append(f"selfcheck file {p}: for another manifest: ignored")
        elif _sha_bytes(raw) in logged:
            notes.append(f"selfcheck file {p}: cross-check agrees, it is logged attempt {logged[_sha_bytes(raw)]} "
                         f"of the registered folder")
        else:
            notes.append(f"selfcheck file {p} (key {s.get('key')}, identical {s.get('identical')}): NOT a result "
                         f"logged in the registered folder {runs.get('folder')}: not used (cross-check only, §7.6 / "
                         "R3-60)")
    return notes


def _registered_doc(trials_file: Path | None, registered) -> dict | None:
    """The registered list document (None when only a trial list was given, or the file does not parse)."""
    if trials_file is not None:
        try:
            doc = I.registered_doc(trials_file)
        except (OSError, ValueError):
            return None
        return doc if isinstance(doc, dict) else None
    return registered if isinstance(registered, dict) else None


def own_error(msg: str) -> str | None:
    """`msg` ("Name: text") if only our own code can raise this error; None if it can come from outside as well, or if no name can be read:
    then the written cause decides. After three failed attempts to begin a tour the errors of the attempts are looked at."""
    if msg.startswith(LOAD_FAILED):
        try:
            tries = ast.literal_eval(msg[msg.index("["):msg.rindex("]") + 1])
        except (ValueError, SyntaxError):
            return None
        return next((e for x in tries if (e := own_error(str(x)))), None)
    m = re.match(r"(?:[A-Za-z_]\w*\.)*([A-Za-z_]\w*)(?=:|$)", msg)
    if not m or m[1] in EITHER or m[1].endswith("MemoryError"):
        return None
    kind = getattr(builtins, m[1], None)
    return None if isinstance(kind, type) and issubclass(kind, OSError) else msg[:200]


def log_end(text: str) -> tuple[bool, str | None]:
    """(this start ended well, the proof that our own program broke it off), from its log. Well: exit 0; exit 3 after waiting for memory in vain;
    exit 2 (refused) before the run's own line. Everything else, also a log that has no last line, needs a written cause."""
    m, begun = EXIT_RE.search(text), bool(STARTED_RE.search(text))
    code, stop = int(m[1]) if m else None, STOP_RE.findall(text)
    if code is not None and code - 128 in OWN_SIGNALS or "Fatal Python error: " in text:
        return False, OWN_SIGNALS.get((code or 0) - 128, "a fatal Python error")
    if stop and code in (3, None):
        return code == 3 and begun and stop[-1].startswith(MEMWAIT), own_error(stop[-1])
    tbs = [m.end() for m in re.finditer(r"^Traceback \(most recent call last\):$", text, re.M) if not re.search(r"^Exception ignored [^\n]*\n\Z", text[:m.start()], re.M)]
    if code in (1, None) and tbs:                    # an error that Python ignored while closing down ended nothing
        last = [x for x in text[tbs[-1]:].splitlines() if x.strip() and not x[0].isspace()]        # the error stands first behind the indented frames
        if last and (code == 1 or not re.search(r"^(RECORD|COMPUTE|REPORT-AND-CONTINUE|MEMWAIT|start \d+:) ", text[tbs[-1]:], re.M)):
            return False, own_error(last[0])                                                     # else the run survived it
    return code == 0 and begun or code == 2 and not begun, None


def rule6(out: Path, starts: list, manifest: dict | None, runs: dict) -> dict:
    """§7.3 (P-300, rule 6), read-only. {"failed": why the run is not passed, "unstated": ends without a written cause, "open": these and what else is
    missing for a PASS, "events", "lost"}. What is not known to have ended well is named; nothing is passed over in silence."""
    logs = Path(out).parent / LOGS_DIRNAME
    f, said, seen, failed, unstated, todo, events, lost = logs / INTERRUPTIONS, {}, set(), [], [], [], [], []
    for i, x in enumerate(f.read_text(encoding="utf-8-sig", errors="replace").splitlines() if f.is_file() else [], 1):
        if m := CAUSE_RE.match(x.strip()):
            said.setdefault((m[1], m[2]), []).append(m[3])
        elif x.strip():
            unstated.append(f"{INTERRUPTIONS} line {i} cannot be read; the form is 'start2.log TIME: outside | why, evidence'")

    def cause(name, when, own=None):
        when = when or "no time"
        c = said.pop((name, when), [])
        got = "inside" if own or "inside" in c else c[0] if len(set(c)) == 1 else None      # inside wins over every other word
        events.append({"what": name, "time": when, "cause": got, "own_error": own})
        if got is None:
            unstated.append(f"{name} ({when}) is not known to have ended well, and {INTERRUPTIONS} " + (f"calls it {' and '.join(sorted(set(c)))}" if c else
                            f"does not say what ended it. The line begins '{name} {when}: outside | ' or '... not shown | ' or '... inside | '; behind it the reason and its evidence"))
        elif got == "inside":
            failed.append(f"{name} ({when}): ended by our own program" + (f" ({own})" if own else ""))
    order = [(t["exp"], t["tid"]) for t in (manifest or {}).get("trials", [])]
    identical = {a["key"] for a in runs["attempts"] if a["identical"]}

    def lost_in(name, i):                                                                      # i: the line of STARTS.txt after this end
        there = {tuple(x) for x in starts[i].get("present", [])} if i < len(starts) else {q for q in order if I.rec_path(Path(out), q).exists()}
        gone = next((q for q in order if q not in there), None)                              # one tour at a time, in this order
        if gone and I.rec_path(Path(out), gone).exists():
            key = f"{gone[0]}/{gone[1]}"
            lost.append({"start": name, "key": key, "repeated": key in identical})
            if key not in identical:
                todo.append(f"{key} was lost in flight ({name}) and has no identical repeat (selfcheck.py rerun)")
    texts = {int(m[1]): p.read_text(encoding="utf-8", errors="replace") for p in (logs.iterdir() if logs.is_dir() else []) if (m := re.fullmatch(r"start(\d+)\.log", p.name))}
    head = logs / "HEAD_at_launch.txt"                                                        # the launcher's own list: a log that is gone is missed here
    known = [int(x) for x in re.findall(r"^start (\d+)$", head.read_text(encoding="utf-8", errors="replace"), re.M)] if head.is_file() else []
    line = {n: int(m[1]) for n, t in texts.items() if (m := STARTED_RE.search(t))}             # log -> its line of STARTS.txt; after a torn line two logs can have the same
    for i, s in enumerate(starts, 1):                                                          # run.py names its launch (run_scored.sh, G4_LAUNCH): a log that lost its end is still paired
        if (m := re.match(r"(\d+) (\S+)\Z", str(s.get("launch") or ""))) and (t := LAUNCH_RE.match(texts.get(int(m[1]), ""))) and t[1] == m[2]:
            line.setdefault(int(m[1]), i)
    for n in range(1, max([*texts, *known], default=0) + 1):
        text, name = texts.get(n, ""), f"start{n}.log"
        when = m[1] if (m := LAUNCH_RE.match(text)) else "no time"
        well, own = log_end(text)
        if well and not own:
            seen.add((name, when))
            continue
        cause(name, when, own)
        if n in line:
            lost_in(name, line[n] if n == max(x for x in line if line[x] == line[n]) else line[n] - 1)
    for k in range(1, len(starts) + 1):
        if k not in line.values():
            cause(f"STARTS {k}", starts[k - 1].get("time"))                                 # started without the launcher, or its log is gone
            lost_in(f"STARTS {k}", k)
    for a in runs["aborted"]:
        cause(f"rerun {a['attempt']}", a["time"], own_error(a["error"]) if a.get("error") else None)
    for n, when in runs["own_errors"]:
        cause(f"rerun {n}", when, "a Python error in the re-run")
    unstated += [f"{INTERRUPTIONS} names {n} {w}, which does not exist or ended well" for (n, w), c in said.items() if (n, w) not in seen or "inside" in c]
    if runs.get("broken_off"):
        todo.append("a power cut broke off the log of the re-runs: give the last selfcheck.py rerun once more, it mends the log and flies nothing twice")
    unknown = [e["what"] for e in events if e["cause"] == "not shown"]
    if len(unknown) > NOT_SHOWN_ALLOWED:
        failed.append(f"{len(unknown)} interruptions without a shown cause ({', '.join(unknown)}); {NOT_SHOWN_ALLOWED} is allowed in a run")
    return {"failed": failed, "unstated": unstated, "open": unstated + todo, "events": events, "lost": lost}


def may_resume(out: Path) -> list[str]:
    """Why the run may not be started again now (run_scored.sh asks before every start that follows another; read-only); [] if it may."""
    out, mp = Path(out), Path(out) / I.MANIFEST
    starts = I._lines(out / I.STARTS, "STARTS.txt", [])
    r6 = rule6(out, starts, json.loads(mp.read_bytes()) if mp.is_file() else None, selfcheck_runs_findings(out, sha256_file(mp) if mp.is_file() else None))
    return [f"{x}. The run is NOT PASSED (§7.3, rule 6 of P-300) and is never resumed: verdict.py" for x in r6["failed"]] + r6["unstated"] + (
        [f"{len(starts)} starts in STARTS.txt: MAX_STARTS = {C.MAX_STARTS} reached"] if len(starts) >= C.MAX_STARTS else [])


def second_judge(out: Path, trials_file: Path, judged: dict, repo: Path = REPO) -> dict:
    """P-300, rule 4: tools/verify_g4.py --compare in a process of its own, on the files this verdict has just judged and against its judgements
    (`judged`: tid -> pass, failures, first failing, reason). {"word", "exit", "differs", "said", "sha256": of every program and record list}."""
    here = repo / "experiments/E9_scored_g4"
    files = [*(here / f"{n}.py" for n in ("verdict", "criteria", "integrity", "scored_list", "aim_check")), repo / "tools/verify_g4.py", repo / "tools/verify_g1.py",
             *(Path(out) / n for n in (I.MANIFEST, I.STARTS, I.LEDGER)), Path(trials_file)]

    def sums():
        return {p.name: sha256_file(p) for p in files}
    before = sums()
    with tempfile.TemporaryDirectory() as t:
        (Path(t) / "criteria.json").write_text(json.dumps(judged), encoding="utf-8")
        r = subprocess.run([sys.executable, "-B", "-X", "utf8", str(repo / "tools/verify_g4.py"), "--repo", str(repo), "--results", str(out), "--trials", str(trials_file),
                            "--compare", str(Path(t) / "criteria.json")], capture_output=True, text=True, encoding="utf-8", errors="replace")
    word = re.search(r"^re-judged status: (PASS|NOT PASSED|INCOMPLETE|INVALID)", r.stdout, re.M)
    end = [x for x in (r.stdout + r.stderr).splitlines() if x.startswith("G4 re-judge: ") or "DISAGREE" in x or "INVALID: " in x] or (r.stdout + r.stderr).splitlines()[-3:]
    same = sums() == before
    return {"word": word[1] if word and same else None, "exit": r.returncode, "differs": same and "disagreement(s) with criteria.py" in r.stdout,
            "said": "; ".join(x.strip() for x in end[-6:])[:900] if same else "a program or a record changed while it was judging", "sha256": before}


def pending_inputs(mode: str, rules: dict, reg_doc: dict | None, manifest: dict | None, sc_ok: list,
                   sc_probs: list, excluded: int | None, compile_failures: int | None) -> tuple[dict, dict]:
    """(the UNRESOLVED_INPUTS still pending, with the reason each is pending; D6 plan counts {"excluded",
    "compile_failures", "source", "note"}). Each input is cleared only by the explicit condition below."""
    pending = dict(UNRESOLVED_INPUTS)
    skipped = (manifest or {}).get("skipped_draws") or []
    # scored list rules: no undecided rule parameter (violations of decided rules are INVALID, in verdict())
    und = SL.undecided(rules)
    if mode == "scored" and reg_doc is not None and not und:
        pending.pop("list_rules")
    elif und:
        pending["list_rules"] = UNRESOLVED_INPUTS["list_rules"] + "; undecided: " + "; ".join(und)
    elif reg_doc is None:
        pending["list_rules"] = UNRESOLVED_INPUTS["list_rules"] + "; the registered list document was not given"
    # §7.6 selfcheck coverage of the registered re-run trials. sc_ok: this manifest's results in the registered folder
    # (selfcheck_runs_findings "attempts"); sc_probs: its non-identical results and folder problems (INVALID).
    keys = SL.rerun_keys(reg_doc)
    identical = {str(x["key"]) for x in sc_ok if x["identical"]}
    if mode == "scored" and keys and rules.get("rerun_seeds") is not None:
        missing = [k for k in keys if k not in identical]
        if sc_probs:                             # P-188 X-2 b: a non-identical result is INVALID, not pending (NB3)
            pending.pop("selfcheck")
        elif not missing:
            pending.pop("selfcheck")
        else:
            pending["selfcheck"] = (f"§7.6: no identical selfcheck result in the registered folder for the registered "
                                    f"re-run trials {missing}")
    elif sc_ok:
        pending["selfcheck"] = (f"§7.6: results logged for {sorted(identical)}, but the re-run trials are not "
                                "registered (selfcheck_rerun / rerun_seeds, brief #12)")
    # D6 plan counts (P-183 D6; P-187 N-R3-8 a: from the manifest, the command line is a cross-check only)
    counts = {"excluded": excluded, "compile_failures": compile_failures, "source": rules.get("d6_count_source")}
    src = rules.get("d6_count_source")
    cli = excluded is not None and compile_failures is not None
    if src == "manifest":
        d = SL.d6_counts(skipped, rules)
        counts.update(excluded=None, compile_failures=None)      # never the typed counts: derived or none
        if d is None:
            pending["plan_counts"] += "; the skipped-draw vocabulary is not registered"
        elif d["unknown_reasons"]:
            pending["plan_counts"] += f"; reasons outside the vocabulary: {d['unknown_reasons']}"
        else:
            counts.update(excluded=d["excluded"], compile_failures=d["compile_failures"], separate=d["separate"],
                          d6_total=d["d6_total"],
                          cross_check=None if not cli else (excluded, compile_failures) == (d["excluded"],
                                                                                           d["compile_failures"]))
            if (excluded is None) != (compile_failures is None):
                counts["note"] = ("cross-check incomplete: give both --excluded and --compile-failures, or neither "
                                  f"(given: excluded {excluded}, compile failures {compile_failures})")
                pending["plan_counts"] += "; " + counts["note"]
            elif cli and not counts["cross_check"]:
                counts["note"] = (f"command line excluded {excluded} / compile failures {compile_failures} != "
                                  f"manifest {d['excluded']} / {d['compile_failures']} (cross-check failed)")
                pending["plan_counts"] += "; " + counts["note"]
            elif mode == "scored":
                pending.pop("plan_counts")
    elif src == "cli":
        if cli and excluded + compile_failures == len(skipped):
            if mode == "scored":
                pending.pop("plan_counts")
        elif cli:
            counts["note"] = (f"excluded {excluded} + compile failures {compile_failures} != {len(skipped)} skipped "
                              "draws listed in the manifest")
            pending["plan_counts"] += "; " + counts["note"]
    elif cli and excluded + compile_failures != len(skipped):
        counts["note"] = (f"excluded {excluded} + compile failures {compile_failures} != {len(skipped)} skipped draws "
                          "listed in the manifest")
    return pending, counts


def verdict(out: Path, mode: str = "scored", *, trials_file: Path | None = None, registered: list | dict | None = None,
            plan_root: Path = REPO, check_artifacts: bool = True, check_code: bool = True,
            frozen_paths: list | None = None, git=I._git, repo: Path = REPO, excluded: int | None = None,
            compile_failures: int | None = None, selfchecks: list[Path] | None = None,
            list_rules: dict | None = None, run_stopped: str | None = None, failed_by_rule: str | None = None, second=None) -> dict:
    """`registered`: the registered list document (dict) or, for tests, its trial list; `list_rules`: scored_list
    rules (default: the registered ones, scored_list.current_rules()); `run_stopped`: the operator's statement that the
    run has stopped and why (RUN_STOP_REASONS; P-192 NR1 a), recorded in the verdict; it makes a NOT PASSED reached
    with records missing final, and (F2, P-202 (2)) turns a scored INCOMPLETE with no failed record
    into NOT PASSED (final once nothing else is pending), the missing records reported. `failed_by_rule`: an event for which §7.3 (P-300, rule 6) says
    "not passed" and which no file shows, stated by the operator in words. That statement, or the same found by rule6(), gives NOT PASSED, final by
    itself and over every other word; the causes of an INVALID stay listed. `second`: asks the second judge (second_judge(); the command line
    always does); without its PASS and its agreement on every tour there is no PASS (P-300, rule 4)."""
    out = Path(out)
    if failed_by_rule is not None and len(failed_by_rule.strip()) < 20:
        raise ValueError("failed_by_rule: say in words what happened and which rule applies")
    if run_stopped is not None and run_stopped not in RUN_STOP_REASONS:
        raise ValueError(f"run_stopped {run_stopped!r} not in {RUN_STOP_REASONS}")
    rules = SL.current_rules() if list_rules is None else list_rules
    missing_list = trials_file is not None and not Path(trials_file).is_file()
    if missing_list:
        trials_file = None                       # integrity reports "no registered trial list given": INVALID
    kw = dict(mode=mode, trials_file=trials_file, registered=registered, plan_root=plan_root,
              check_artifacts=check_artifacts, check_code=check_code, frozen_paths=frozen_paths, git=git, repo=repo)
    s1, p1, manifest, recs = I.integrity(out, **kw)
    s2, p2, _, _ = I.integrity(out, **kw)
    res: dict = {"gate": "G4", "mode": mode, "results": str(out), "integrity": {"status": s1, "problems": p1}}
    if missing_list:
        res["integrity"]["note"] = "the registered trial list file does not exist"
    res["runner_frozen"] = runner_frozen_flag()
    starts = I._lines(out / I.STARTS, "STARTS.txt", [])
    # P-188 D-4 a, REPORT ONLY (option b, an integrity finding, was not chosen): each start's logged frozen-path git
    # status; never read by the status below
    res["starts_tree_notes"] = I.starts_tree_notes(starts)
    res["n_starts"] = len(starts)
    if (s1, p1) != (s2, p2):                                     # §7.4: a file-read INVALID must reproduce
        res.update(status="RERUN_REQUIRED", problems=["integrity checks did not reproduce", p1, p2],
                   unresolved=C.unresolved(), unresolved_inputs=list(UNRESOLVED_INPUTS.values()), final=False)
        return res
    manifest_sha = sha256_file(out / I.MANIFEST) if (out / I.MANIFEST).is_file() else None
    res["manifest_sha256"] = manifest_sha
    n_skipped = len(manifest.get("skipped_draws") or []) if manifest else None
    n_draws = len(manifest.get("trials", [])) + n_skipped if manifest else None
    integ_probs = list(p1) if s1 == "INVALID" else []
    runs = selfcheck_runs_findings(out, manifest_sha)            # §7.6 / R3-60: every attempt in the registered folder
    sc_probs, sc_ok = runs["problems"], runs["attempts"]
    sc_notes = selfcheck_cross_check(list(selfchecks or []), manifest_sha, runs)   # --selfcheck: cross-check only
    reg_doc = _registered_doc(trials_file, registered)
    list_probs = []
    if mode == "scored" and reg_doc is not None:                 # pre-review B4: the rules, again at verdict time
        list_probs = [f"scored list: {p}" for p in SL.list_problems(reg_doc, plan_root, rules)]
    pending, counts = pending_inputs(mode, rules, reg_doc, manifest, sc_ok, sc_probs, excluded, compile_failures)
    r6 = rule6(out, starts, manifest, runs) if mode == "scored" else {"failed": [], "unstated": [], "open": [], "events": [], "lost": []}
    agg = C.aggregate(entries(out, manifest, recs, mode, plan_root) if manifest else [],
                      integrity_problems=integ_probs + list_probs + sc_probs, n_starts=len(starts),
                      excluded=counts["excluded"], compile_failures=counts["compile_failures"], n_draws=n_draws)
    res.update(agg)
    if s1 == "NOT PASSED" and res["status"] == "INCOMPLETE":     # integrity counts starts the same way; keep agreement
        res["status"] = "NOT PASSED"
    res["n_starts"] = len(starts)
    res["plans"].update(skipped_draws_listed=n_skipped, draws_note="draws = trials + skipped draws listed (§3.3 (3))",
                        counts_source=counts["source"])
    if counts.get("note"):
        res["plans"]["count_note"] = counts["note"]
    if counts.get("cross_check") is not None:                   # N-R3-8 a: command-line counts, a cross-check only
        res["plans"]["cli_cross_check"] = "agrees" if counts["cross_check"] else "differs"
    if counts.get("d6_total") is not None:                      # P-187 #13 a: "separate" reasons (no_eligible_fault_op)
        res["plans"]["separate"] = counts["separate"]           # count toward the 5 % total as their own count (X-1
        res["plans"]["d6_total"] = counts["d6_total"]           # decided by P-188 X-1 a, scored_list.py)
        if "path_touches" in counts["separate"]:                # P-278 rule 1: every G4 report says it, 0 included
            res["plans"]["path_touches_note"] = (
                f"{counts['separate']['path_touches']} draw(s) replaced because a path of the compiled plan touches (gap check, "
                "P-278). The planner had accepted each of these plans: a fault of the planner, to be stated beside G4 item 2 "
                "(only feasible, collision-checked actions)")
        if "target_out_of_reach" in counts["separate"]:         # user decision (Y2): said in every report, 0 included
            res["plans"]["target_out_of_reach_note"] = (
                f"{counts['separate']['target_out_of_reach']} draw(s) replaced because arm A cannot reach a turned target (P-277) of the "
                "compiled plan; the planner checks the planned pose only")
        if n_draws:
            fr = counts["d6_total"] / n_draws
            res["plans"].update(fraction=fr, above_stop_fraction=fr > C.EXCLUSION_STOP_FRACTION,
                                fraction_basis="d6_total = excluded + compile failures + separate")
    res["selfcheck"] = {"folder": runs["folder"], "attempts": sc_ok, "aborted": runs["aborted"],
                        "nonidentical": runs["nonidentical"], "folder_problems": runs["folder_problems"],
                        "cross_check": sc_notes, "registered": SL.rerun_keys(reg_doc)}
    res["run_stopped"], res["failed_by_rule"] = run_stopped, failed_by_rule
    if res.get("failed_while_incomplete") and res["status"] == "NOT PASSED":     # P-192 NR1 a: final after a stop
        stopped = "start_cap" if len(starts) >= C.MAX_STARTS else run_stopped
        res["failed_while_incomplete"]["run_stopped"] = stopped
        if stopped is None:
            pending["run_stopped"] = RUN_STOPPED_INPUT
    elif mode == "scored" and res["status"] == "INCOMPLETE" and run_stopped is not None:
        # F2 (self-review 2026-12-18; P-202 (2)): a scored run stated stopped (abandoned;
        # the 120 hours stop nothing, P-300, rule 6) with trials lacking a record and no failed record is NOT PASSED, final once nothing else is
        # pending; it is never reported with a pass rate. The missing trials stay listed in "problems".
        res["status"] = "NOT PASSED"
        res["stopped_incomplete"] = {"run_stopped": run_stopped, "n_starts": len(starts),
                                     "note": "F2: stopped before every trial had a record; NOT PASSED, missing listed"}
    why = r6["failed"] + ([failed_by_rule] if failed_by_rule is not None else [])
    res["rule6"], res["status_by_the_records"], two = r6, res["status"], None
    if mode == "scored" and second is not None and "failed" in res:             # asked whatever the first judge says, so that both readings are reported
        two = second(out, trials_file, {k.split("/", 1)[1]: {"pass": r["pass"], "failures": (v := res["failed"].get(k, [])), "first_failing": C.first_failing_criterion(v),
                                                             "reason": C.failure_reason(v) if C.FAILURE_REASON_TABLE is not None else None} for k, r in res["records"].items()})
    res["second_judge"] = two
    if not why and res["status"] == "PASS" and run_stopped is not None:
        raise ValueError("run_stopped: every trial has a record, so nothing was stopped. If rule 6 of §7.3 ends the run, say so with --failed-by-rule")
    if why or res["status"] == "PASS" and two and (two["differs"] or two["word"] in ("NOT PASSED", "INVALID")):
        res["status"], res["inputs_not_waited_for"], pending = "NOT PASSED", list(pending.values()), {}       # nothing that is still missing could change it
    elif mode == "scored" and res["status"] in ("PASS", "INCOMPLETE"):
        if r6["open"]:
            pending["rule6"] = "§7.3, rule 6 of P-300: " + "; ".join(r6["open"])
        if res["status"] == "PASS" and not (two and two["word"] == "PASS" and two["exit"] == 0):
            pending["second_judge"] = "P-300, rule 4: no result of the second judge (tools/verify_g4.py --compare) that stands: " + (two["said"] if two else "not asked")
    elif res["status"] == "INVALID" and any(whole_lines(p.read_bytes())[1] for p in (out / I.STARTS, out / I.LEDGER) if p.is_file()):
        pending["torn"] = "the last line of STARTS.txt or LEDGER.txt is torn, as a power cut leaves it: resume once (run.py mends it), then judge again"
    if mode == "scored" and res["status"] == "PASS" and (pending or res["unresolved"] or not res["runner_frozen"]):
        res["status"] = "INCOMPLETE"                              # nothing is called PASS that is not proven
    aside = out.parent / "set_aside"
    res["set_aside"] = [{"file": p.name, "bytes": p.stat().st_size, "begins": p.read_bytes()[:160].decode("utf-8", "replace")} for p in sorted(aside.iterdir())] if aside.is_dir() else []
    res["unresolved_inputs"] = list(pending.values())
    res["final"] = bool(mode == "scored" and res["runner_frozen"] and not res["unresolved"]
                        and not res["unresolved_inputs"] and res["status"] in ("PASS", "NOT PASSED", "INVALID"))
    if mode != "scored":
        res["final_note"] = "smoke run: not a G4 verdict (unscored)"
    elif not res["runner_frozen"]:
        res["final_note"] = "run.py FROZEN is False: the pre-registration is not in force"
    return res


def _fmt(v) -> str:
    return "-" if v is None else (f"{v:.4g}" if isinstance(v, float) else str(v))


def report(res: dict) -> str:
    head = res["status"] + ("" if res.get("final") else " (PROVISIONAL)")
    lines = [f"# G4 verdict ({res['mode']}): **{head}**", "",
             f"- results: {res['results']}", f"- manifest SHA-256: {res.get('manifest_sha256')}",
             f"- run.py FROZEN: {res.get('runner_frozen')}; final: {res.get('final')}"
             + (f" ({res['final_note']})" if res.get("final_note") else ""),
             f"- integrity: {res['integrity']['status'] or 'holds (criteria decide)'}; starts: {res.get('n_starts')}"]
    fwi = res.get("failed_while_incomplete")
    if fwi:                                          # review 1 NR1: shown first, whatever the rule says
        lines += ["", f"**FAILED SCORED RECORD(S) WHILE TRIALS LACK A RECORD (review 1 NR1):** {len(fwi['failed'])} "
                      f"judged scored record(s) fail ({', '.join(fwi['failed'][:10])}) while {len(fwi['missing'])} "
                      f"trial(s) have no record; PASS is no longer reachable. {fwi['note']}."]
        if "run_stopped" in fwi:                     # P-192 NR1 a: final only once the run has stopped
            lines += [f"Run stopped: {fwi['run_stopped'] or 'not stated (the verdict stays PROVISIONAL until the start '
                                                            'cap is used or --run-stopped is given)'}."]
    r6 = res.get("rule6") or {"failed": [], "open": [], "events": [], "lost": []}
    if r6["failed"] or res.get("failed_by_rule"):
        lines += ["", f"**NOT PASSED BY A RULE OF THE PRE-REGISTRATION (§7.3), whatever the records say (by the records alone: "
                      f"{res['status_by_the_records']}):** " + "; ".join(r6["failed"] + ([res["failed_by_rule"]] if res.get("failed_by_rule") else []))]
        lines += [f"- not waited for: {x}" for x in res.get("inputs_not_waited_for", [])]
    elif res.get("status_by_the_records") == "PASS" and res["status"] == "INCOMPLETE":
        lines += ["", "**NO PASS YET. The first judge passes every record; still open:** " + "; ".join([*res["unresolved_inputs"], *res["unresolved"], *([] if res["runner_frozen"] else ["run.py is not frozen"])])]
    if two := res.get("second_judge"):
        lines += ["", f"Second judge (tools/verify_g4.py --compare, exit {two['exit']}): **{two['word'] or 'no word'}**, " + ("DISAGREES with the first judge" if two["differs"] else "no disagreement") + f". {two['said']}"]
        lines += [f"- judged: {n} {x}" for n, x in two["sha256"].items()]
    if r6["events"] or r6["lost"]:
        lines += ["", "Interruptions (§7.3):"] + [f"- {e['what']} ({e['time']}): {e['cause'] or 'NOT STATED'}" + (f" ({e['own_error']})" if e["own_error"] else "") for e in r6["events"]]
        lines += [f"- lost in flight: {x['key']} ({x['start']}), repeated identically: {'yes' if x['repeated'] else 'NO'}" for x in r6["lost"]]
    lines += [f"- set aside after a power cut: {x['file']}, {x['bytes']} bytes, begins {x['begins']!r}" for x in res.get("set_aside", [])]
    if res.get("problems"):
        lines += ["", "Problems:"] + [f"- {p}" for p in res["problems"] if isinstance(p, str)]
    sc = res.get("selfcheck")
    if isinstance(sc, dict) and "folder" in sc:
        lines += ["", f"§7.6 re-runs (registered folder {sc['folder']}; every attempt for this manifest is read):"]
        lines += [f"- attempt {a['attempt']}: {a['key']} {'identical' if a['identical'] else '**NOT IDENTICAL**'}"
                  for a in sc.get("attempts", [])] or ["- no result for this manifest"]
        lines += [f"- **attempt {a['attempt']}: {a['key']} started {a.get('time')} and has no result** (aborted; "
                  "reported)" for a in sc.get("aborted", [])]
        lines += [f"- **folder does not reconcile:** {p}" for p in sc.get("folder_problems", [])]
        lines += [f"- --selfcheck (cross-check only): {n}" for n in sc.get("cross_check", [])]
    if "starts_tree_notes" in res:
        lines += ["", "Frozen-path git status per start (P-188 D-4 a; reported only, never changes the status):"]
        lines += ([f"- {n}" for n in res["starts_tree_notes"]]
                  or [f"- clean at every logged start ({res.get('n_starts')} starts)" if res.get("n_starts")
                      else "- no start logged"])
    lines += ["", "Unresolved (TBD in criteria.py; never guessed):"]
    lines += [f"- {u}" for u in res.get("unresolved", [])] or ["- none"]
    lines += ["", "Unresolved inputs (this driver):"]
    lines += [f"- {u}" for u in res.get("unresolved_inputs", [])] or ["- none"]
    if "clean" in res:
        c = res["clean"]
        lines += ["", f"- G4-1 clean tours judged: {c['n']} (registered {c['registered_n']}), failures {c['failures']}, "
                      f"per hold {c['per_hold']}, one-sided 95 % Clopper-Pearson upper bound "
                      f"{_fmt(c['failure_rate_upper95'])}",
                  f"- blocks: {json.dumps(res.get('blocks', {}), sort_keys=True)}",
                  f"- fault blocks: {res.get('fault_blocks_note')}",
                  f"- plans: {json.dumps(res.get('plans', {}), sort_keys=True)}",
                  f"- throughput (G4-7, reported): {json.dumps({k: v for k, v in res.get('throughput (G4-7, reported)', {}).items() if k != 'wall_s'})}",
                  "", "| per-turn maximum (G4-1) | value |", "|---|---|"]
        lines += [f"| {k} | {_fmt(v)} |" for k, v in res.get("per_turn_max (G4-1)", {}).items()]
        ph = res.get("per_handoff (G4-1)", {})
        lines += ["", f"- per handoff (G4-1): {json.dumps(ph, sort_keys=True, default=str)}"]
    cs = res.get("carries (reported, N-R3-2 A)")
    if cs:
        lines += ["", "Carries (reported only; P-187 N-R3-2 A; the verdict status does not depend on them):",
                  f"- {cs['n_carries']} carries in {cs['n_records']} clean/TF1 records; max D31 {_fmt(cs['max_d31_mm'])} "
                  f"mm, max end {_fmt(cs['max_end_mm'])} mm, max rotation {_fmt(cs['max_rotation_deg'])} deg, max "
                  f"segment net {_fmt(cs['max_segment_net_mm'])} mm, max post-carry static drift "
                  f"{_fmt(cs['max_post_carry_static_drift_mm'])} mm (RCA trigger > {cs['rca_trigger_mm']} mm)"]
        lines += [f"- **RCA REQUIRED** (pre-registered trigger; a trace RCA must be reported with the result before "
                  f"any G4 claim): {x['trial']} carry {x['carry']}: post-carry static drift "
                  f"{_fmt(x['post_carry_static_drift_mm'])} mm (window ended by {x['window_ended_by']})"
                  for x in cs["rca_required"]] or ["- RCA trigger: not tripped by any computed carry"]
        lines += [f"- not computable: {x['trial']}" + (f" carry {x['carry']}" if "carry" in x else "") +
                  f": {'; '.join(x['problems'] or [])}" for x in cs["not_computable"]]
    if res.get("failed"):
        lines += ["", "Failed judged trials:"]
        lines += [f"- {k}: {'; '.join(v[:10])}" + (f" (+{len(v) - 10} more)" if len(v) > 10 else "")
                  for k, v in sorted(res["failed"].items())]
        fr = res.get("failure_reasons")
        if isinstance(fr, dict):
            lines += ["", "Failure reasons (report only; first failing criterion, FRP Q2 table):"]
            lines += [f"- {k}: {v['reason']} (first failing: {v.get('first_failing')})" for k, v in sorted(fr.items())]
    return "\n".join(lines)


def run_and_keep(out: Path, now: datetime | None = None, **kw) -> tuple[dict, str, Path, Path]:
    """Computes the verdict and keeps it (exclusive create, beside the results folder)."""
    res = verdict(out, **kw)
    text = report(res)
    md, js = I.keep_verdict_run(out, text, res, now)
    return res, text, md, js


EXIT = {"PASS": 0, "NOT PASSED": 1, "INCOMPLETE": 1, "INVALID": 4, "RERUN_REQUIRED": 4}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("results", type=Path)
    ap.add_argument("--mode", choices=("scored", "smoke"), default="scored")
    ap.add_argument("--trials", type=Path, help="the registered trial list (scored default: scored_trials.json)")
    ap.add_argument("--plan-root", type=Path, default=REPO)
    ap.add_argument("--excluded", type=int, help="cross-check only: the counts come from the manifest (N-R3-8 a)")
    ap.add_argument("--compile-failures", type=int, help="cross-check only (with --excluded; N-R3-8 a)")
    ap.add_argument("--selfcheck", type=Path, nargs="*", default=[],
                    help="cross-check only: selfcheck.py rerun result files, matched against the registered folder "
                         "RESULTS_DIR/../selfcheck_runs, which the verdict reads in full (§7.6, R3-60)")
    ap.add_argument("--run-stopped", choices=RUN_STOP_REASONS,
                    help="the scored run has stopped (P-192 NR1 a): lets a NOT PASSED with missing records be final; "
                         "the start cap is read from STARTS.txt")
    ap.add_argument("--failed-by-rule", metavar="TEXT",
                    help="an event for which §7.3 (P-300, rule 6) says G4 is not passed and which no file shows: what happened and "
                         "which rule. NOT PASSED, final by itself; can only make the verdict worse")
    ap.add_argument("--may-resume", action="store_true", help="only this: may the run be started again (§7.3, rule 6 of P-300)? Exit 0 or 2; writes nothing")
    a = ap.parse_args(argv)
    if a.may_resume:
        why = may_resume(a.results)
        print("\n".join(why) or "may be resumed")
        return 2 if why else 0
    trials = a.trials or (SCORED_TRIALS_FILE if a.mode == "scored" else None)
    if trials is None:
        ap.error("--mode smoke needs --trials (the smoke trial list)")
    try:
        res, text, md, js = run_and_keep(a.results, mode=a.mode, trials_file=trials, plan_root=a.plan_root,
                                         excluded=a.excluded, compile_failures=a.compile_failures,
                                         selfchecks=a.selfcheck, run_stopped=a.run_stopped, failed_by_rule=a.failed_by_rule, second=second_judge)
    except ValueError as e:
        ap.error(str(e))
    print(text)
    print(f"\nkept: {md}\n      {js}")
    return EXIT.get(res["status"], 4)


if __name__ == "__main__":
    sys.exit(main())
