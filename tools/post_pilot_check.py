"""Read-only status check for the steps after the G4 D10 pre-freeze pilot (UNSCORED; tool, not a result).

Prints one status table for the pilot folder and the repository, and the next step of
docs/G4_POST_PILOT_RUNBOOK.md. Standard library only: no MuJoCo, no import of the runner or of any experiment module.

Read-only:
  * files: the pilot folder (MANIFEST.json, STARTS.txt, LEDGER.txt, <exp>/<tid>.json, logs/start*.log, logs/PILOT_DONE)
    and the D36 report JSON are opened for reading only; nothing is written anywhere except the optional --out JSON,
    which must not exist and must not lie inside the pilot folder;
  * processes: /proc/<pid>/cmdline and /proc/<pid>/environ are read (WSL/Linux); no process is signalled;
  * git: every call is `git --no-optional-locks -C <repo> ...` with read-only subcommands (rev-parse, diff --name-only,
    status --porcelain -- <paths>, rev-list --count, ls-files), so the index of the tree the pilot runs from is never
    refreshed or rewritten.

Usage (WSL, repo root; the pilot runs in WSL, so /proc is only meaningful there):
  python3 -B tools/post_pilot_check.py [PILOT_DIR] [--report FILE] [--out FILE.json] [--no-status] [--proc DIR]
Exit codes: 0 ready for the next runbook step, 1 waiting (pilot still running), 2 problem (needs the user / a look).
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402
from datetime import datetime, timezone  # noqa: E402
from pathlib import Path  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
PILOT_DEFAULT = "experiments/E9_scored_g4/pilot_d10"
REPORT_DEFAULT = "experiments/D36_pilot_report/results/d10_pilot_final.json"   # D36 README; runbook step 2
RUNNER_ENV = "E9_SCORED_G4_RESULTS"            # run.py's worker marker (run.py RUNNER_ENV, leftover_workers)
RUNNER_SCRIPT = "E9_scored_g4/run.py"
LAUNCHER = "run_pilot.sh"
BRANCHES = ("g4-prereview-fixes", "g4-p188-gate", "g4-verdict-notes")   # P-188 code branches (runbook step 6)
# Controller paths of the zero-diff rule (P-187 #14 a / N-R3-6 a; P-188 R3-79 a: base = pilot commit, src/rubiknetic =
# its FROZEN_PATHS entries). Brief #14 / FRP 10.5 list: seq_tour, D26 handoff/signals/tour, two_arm, layout, fresh_run
# "and its imports"; the imports are taken from the run.py FROZEN_PATHS comments ("imported by fresh_run.py" chain).
# Extended 2026-12-19 (PROPOSAL, user decision; branch g4-launcher-fix): the last 25 entries are the frozen files that
# seq_tour.py can load in the simulation worker through layout.py (D17 hold.py / turn.py, D16 grip_probe.py and its
# load_e7 chain) and that the 16-entry list omitted. Source: tools/sim_import_graph.py (static import graph from
# seq_tour.py; tools/test_sim_import_graph.py fails if a reachable frozen file is missing here). All 25 were unchanged
# between 2276c24 (PR2 launch), e3fa63b, de6b231 and HEAD when added, so the extension refuses nothing today.
CONTROLLER_PATHS = (
    "experiments/D28_g4_planner/seq_tour.py",
    "experiments/D28_g4_planner/aim.py", "experiments/D28_g4_planner/aim_numbers.json",      # P-277
    "experiments/D28_g4_planner/aim_numbers.sha256", "experiments/D28_g4_planner/turn_log.py",
    "experiments/D26_handoff_pilot/handoff.py", "experiments/D26_handoff_pilot/signals.py",
    "experiments/D26_handoff_pilot/tour.py",
    "experiments/D18_two_arm_m7/two_arm.py", "experiments/D18_two_arm_m7/layout.py",
    "experiments/G3_env/diagnostics/squaring/fresh_check_b1c/fresh_run.py",
    "experiments/G3_env/diagnostics/squaring/sq_run.py",
    "experiments/G3_env/diagnostics/squaring/offset_fix/of_run.py",
    "experiments/G3_env/diagnostics/rca_core_physics/rca_run.py",
    "experiments/G3_env/residual/residual_arm.py", "experiments/G3_env/residual/g3_magnets.py",
    "experiments/E8_scored_g2/trials.py",
    "src/rubiknetic/__init__.py", "src/rubiknetic/cube_physics", "src/rubiknetic/cube_logic",
    # simulation-time imports of layout.py (2026-12-19 extension; run.py FROZEN_PATHS order)
    "experiments/D17_real_holder_m7/hold.py", "experiments/D17_real_holder_m7/turn.py",
    "experiments/D16_free_core_m7/grip_probe.py", "experiments/P2_robot_model/build_model.py",
    "experiments/E7_scored_m7/run.py", "experiments/E7_scored_m7/analyze.py",
    "experiments/E5_scored_m5/run.py", "experiments/E5_scored_m5/analyze.py",
    "experiments/E4_scored_m4/run.py", "experiments/E1_scored/run.py",
    "experiments/D8_alignment/d8_1b_stage1.py", "experiments/D8_alignment/magnets.py",
    "experiments/D10_m5_rest_diagnostic/d10_rest.py",
    "experiments/D13_rest_slip_mechanism/d13_run.py", "experiments/D13_rest_slip_mechanism/d13_analyze.py",
    "experiments/D11_rest_slip_count/d11_analyze.py",
    "experiments/ER9_anchored_core_layouts/er9g_run.py", "experiments/ER9_anchored_core_layouts/er9g_layouts.py",
    "experiments/ER9_anchored_core_layouts/er9g_stats.py", "experiments/ER9_anchored_core_layouts/er9g_scan.py",
    "experiments/ER9_anchored_core_layouts/er9g_replay.py", "experiments/ER9_anchored_core_layouts/er9_probe.py",
    "experiments/ER9_anchored_core_layouts/er9_layout.py",
    "experiments/ER7_core_magnet_rehearsal/er7_run.py", "experiments/ER7_core_magnet_rehearsal/er7_analyze.py",
)
EXIT_LINE = re.compile(r"^start(\d+) exit (-?\d+)\s*$")
START_LINE = re.compile(r"^start (\d+): commit (\S+); (\d+) of (\d+) trials to run")
OK, WAIT, PROBLEM = 0, 1, 2


# ---- small readers ---------------------------------------------------------------------------------------------------
def read_json(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8")), None
    except FileNotFoundError:
        return None, "missing"
    except (OSError, ValueError) as e:
        return None, f"unreadable: {type(e).__name__}: {e}"


def read_jsonl(p: Path) -> tuple[list[dict], int]:
    """(parsed lines, number of non-empty lines that do not parse). A missing file is ([], 0)."""
    if not p.exists():
        return [], 0
    good, bad = [], 0
    for x in p.read_text(encoding="utf-8", errors="replace").splitlines():
        if not x.strip():
            continue
        try:
            good.append(json.loads(x))
        except ValueError:
            bad += 1
    return good, bad


def dig(d, *keys):
    for k in keys:
        if not isinstance(d, dict) or k not in d:
            return None
        d = d[k]
    return d


# ---- processes -------------------------------------------------------------------------------------------------------
def scan_processes(proc: Path, results: Path, self_pid: int | None = None) -> dict:
    """Runner parents (`.../E9_scored_g4/run.py smoke ...` whose --smoke-dir is this pilot), the launcher
    (`run_pilot.sh`), and workers (environment RUNNER_ENV=<this results folder>, as run.py leftover_workers).
    Without a /proc folder the state is unknown (`available` False)."""
    out = {"available": proc.is_dir(), "runner": [], "launcher": [], "workers": []}
    if not out["available"]:
        return out
    pilot_rel = results.parent.parent.name             # e.g. pilot_d10 (from .../pilot_d10/run/results)
    mark = f"{RUNNER_ENV}={results}"
    me = self_pid
    for p in sorted(proc.iterdir(), key=lambda q: q.name):
        if not p.name.isdigit() or (me is not None and int(p.name) == me):
            continue
        try:
            argv = [a.decode(errors="replace") for a in (p / "cmdline").read_bytes().split(b"\0") if a]
        except OSError:
            continue
        cmd = " ".join(argv)
        entry = {"pid": int(p.name), "cmdline": cmd[:240]}
        script = next((i for i, a in enumerate(argv) if a.endswith(RUNNER_SCRIPT)), None)
        if script is not None and "smoke" in argv[script + 1:script + 2] and pilot_rel in cmd:
            out["runner"].append(entry)
            continue
        if any(a.endswith(LAUNCHER) for a in argv) and pilot_rel in cmd:
            out["launcher"].append(entry)
            continue
        try:
            env = [e.decode(errors="replace") for e in (p / "environ").read_bytes().split(b"\0")]
        except OSError:
            continue
        if any(e == mark or (e.startswith(RUNNER_ENV + "=") and e.endswith(str(Path(*results.parts[-3:]))))
               for e in env):
            out["workers"].append(entry)
    return out


# ---- pilot folder ----------------------------------------------------------------------------------------------------
def parse_logs(logs: Path) -> list[dict]:
    """One entry per logs/start*.log: k, the runner's 'start k:' line, RECORD / complete / INTERRUPTED / REFUSED lines,
    and run_pilot.sh's 'startN exit X' line (None when absent: still running, or the line was lost)."""
    res = []
    if not logs.is_dir():
        return res
    for f in sorted(logs.glob("start*.log"), key=lambda q: int(re.sub(r"\D", "", q.stem) or 0)):
        text = f.read_text(encoding="utf-8", errors="replace").splitlines()
        e = {"file": f.name, "k": int(re.sub(r"\D", "", f.stem) or 0), "exit": None, "start_line": None,
             "records": 0, "complete": False, "interrupted": False, "refused": False, "traceback": False}
        for x in text:
            m = EXIT_LINE.match(x)
            if m:
                e["exit"] = int(m.group(2))
            m = START_LINE.match(x)
            if m:
                e["start_line"] = {"k": int(m.group(1)), "commit": m.group(2), "todo": int(m.group(3)),
                                   "of": int(m.group(4))}
            e["records"] += x.startswith("RECORD ")
            e["complete"] |= x.startswith("complete:")
            e["interrupted"] |= x.startswith("INTERRUPTED")
            e["refused"] |= x.startswith("REFUSED")
            e["traceback"] |= x.startswith("Traceback")
        res.append(e)
    return res


def pilot_state(pilot: Path) -> dict:
    res = pilot / "run" / "results"
    man, man_err = read_json(res / "MANIFEST.json")
    trials = (man or {}).get("trials") or []
    if not trials:
        tf, _ = read_json(pilot / "trials.json")
        trials = (tf or {}).get("trials") or []
    keys = [(t.get("exp"), t.get("tid")) for t in trials]
    have = [k for k in keys if (res / str(k[0]) / f"{k[1]}.json").exists()]
    ledger, ledger_bad = read_jsonl(res / "LEDGER.txt")
    led_keys = [(x.get("exp"), x.get("tid")) for x in ledger]
    starts, starts_bad = read_jsonl(res / "STARTS.txt")
    commit = (man or {}).get("commit") or ""
    done = pilot / "logs" / "PILOT_DONE"
    return {
        "pilot": pilot, "results": res, "manifest_error": man_err, "manifest_commit": commit,
        "base": commit.split("+")[0] or None, "frozen_paths": list((man or {}).get("frozen_paths") or []),
        "n_trials": len(keys), "records": have, "n_records": len(have),
        "n_ledger_lines": len(ledger), "ledger_bad": ledger_bad,
        "ledgered": [k for k in keys if k in led_keys],
        "ledger_dupes": sorted({f"{k[0]}/{k[1]}" for k in led_keys if led_keys.count(k) > 1}),
        "ledger_foreign": sorted({f"{k[0]}/{k[1]}" for k in led_keys if k not in keys}),
        "unledgered_records": [f"{k[0]}/{k[1]}" for k in have if k not in led_keys],
        "starts": starts, "starts_bad": starts_bad, "logs": parse_logs(pilot / "logs"),
        "pilot_done": done.exists(),
        "pilot_done_mtime": (datetime.fromtimestamp(done.stat().st_mtime, timezone.utc).isoformat(timespec="seconds")
                             if done.exists() else None),
        "interrupted_dir": sorted(p.name for p in (res / "_interrupted").iterdir())
        if (res / "_interrupted").is_dir() else [],
        "verdict_runs": sorted(p.name for p in (pilot / "run" / "verdict_runs").glob("VERDICT_*.json"))
        if (pilot / "run" / "verdict_runs").is_dir() else [],
    }


def report_state(path: Path) -> dict:
    rep, err = read_json(path)
    if rep is None:
        return {"exists": err != "missing", "error": None if err == "missing" else err, "path": path}
    rs = dig(rep, "status", "run_state")
    state = rs.get("state") if isinstance(rs, dict) else rs
    return {
        "exists": True, "error": None, "path": path, "run_state": state,
        "why": rs.get("why") if isinstance(rs, dict) else None,
        "closed": dig(rep, "status", "pilot_closure", "closed"),
        "n_records": dig(rep, "status", "n_records"), "n_trials": dig(rep, "status", "n_trials"),
        "generated_utc": dig(rep, "meta", "generated_utc"),
        "verdict_status": dig(rep, "a_verdict_criteria", "verdict", "status"),
        "d8_gate": dig(rep, "a_verdict_criteria", "d8_judged_summary", "gate"),
        "peak_rss_mb_max": dig(rep, "c_resources", "peak_rss_mb_max"),
        "min_free_mem_gb_a": dig(rep, "c_resources", "memory_rule_candidates_gb", "a"),
        "rank8_stand_contacts": dig(rep, "d_stand_contact", "highlight", "n_robot_stand_contact"),
        "n_rca_required": dig(rep, "e_carry_slip", "summary", "n_rca_required"),
        "sections_with_errors": sorted(k for k, v in rep.items() if isinstance(v, dict) and "error" in v),
    }


# ---- git (read-only) -------------------------------------------------------------------------------------------------
def git(repo: Path, *args: str) -> tuple[int, str]:
    try:
        r = subprocess.run(["git", "--no-optional-locks", "-C", str(repo), *args], capture_output=True, text=True,
                           timeout=600)
    except (OSError, subprocess.TimeoutExpired) as e:
        return 99, f"{type(e).__name__}: {e}"
    return r.returncode, (r.stdout if r.returncode == 0 else (r.stderr or r.stdout)).strip()


def git_state(repo: Path, base: str | None, frozen: list[str], pilot: Path, branches=BRANCHES, main="main",
              status: bool = True) -> dict:
    out: dict = {"head": None, "base": base, "frozen_diff": None, "controller_diff": None, "frozen_dirty": None,
                 "branches": {}, "records_tracked": None, "errors": []}
    rc, head = git(repo, "rev-parse", "HEAD")
    if rc:
        out["errors"].append(f"rev-parse HEAD: {head}")
        return out
    out["head"] = head
    if base:
        if frozen:
            rc, s = git(repo, "diff", "--name-only", base, "HEAD", "--", *frozen)
            out["frozen_diff"] = s.splitlines() if rc == 0 else None
            if rc:
                out["errors"].append(f"diff {base[:9]}..HEAD (frozen paths): {s}")
        rc, s = git(repo, "diff", "--name-only", base, "HEAD", "--", *CONTROLLER_PATHS)
        out["controller_diff"] = s.splitlines() if rc == 0 else None
        if rc:
            out["errors"].append(f"diff {base[:9]}..HEAD (controller paths): {s}")
    if status and frozen:
        rc, s = git(repo, "status", "--porcelain", "--", *frozen)
        out["frozen_dirty"] = [x for x in s.splitlines() if x.strip()] if rc == 0 else None
        if rc:
            out["errors"].append(f"status --porcelain (frozen paths): {s}")
    for b in branches:
        rc, _ = git(repo, "rev-parse", "--verify", "--quiet", f"refs/heads/{b}")
        if rc:
            out["branches"][b] = None
            continue
        rc, s = git(repo, "rev-list", "--left-right", "--count", f"{main}...{b}")
        if rc == 0 and len(s.split()) == 2:
            behind, ahead = (int(x) for x in s.split())
            out["branches"][b] = {"ahead": ahead, "behind": behind}
        else:
            out["branches"][b] = {"error": s}
    try:
        rel = (pilot / "run" / "results").resolve().relative_to(repo.resolve()).as_posix()
        rc, s = git(repo, "ls-files", "--", rel)
        out["records_tracked"] = len([x for x in s.splitlines() if x.endswith(".json")
                                      and not x.endswith("MANIFEST.json")]) if rc == 0 else None
    except ValueError:
        out["records_tracked"] = None
    return out


# ---- decision --------------------------------------------------------------------------------------------------------
def decide(ps: dict, pr: dict, rp: dict, gs: dict) -> tuple[int, str, list[str]]:
    """(exit code, next step, problems). Step numbers are docs/G4_POST_PILOT_RUNBOOK.md's."""
    probs: list[str] = []
    running = bool(pr["runner"] or pr["launcher"] or pr["workers"])
    complete = ps["n_trials"] > 0 and ps["n_records"] == ps["n_trials"] and len(ps["ledgered"]) == ps["n_trials"]
    closed = rp.get("exists") and rp.get("run_state") == "COMPLETE"
    if ps["manifest_error"]:
        probs.append(f"MANIFEST.json {ps['manifest_error']}")
    if ps["ledger_bad"] or ps["starts_bad"]:
        probs.append(f"unparseable lines: LEDGER {ps['ledger_bad']}, STARTS {ps['starts_bad']}")
    if ps["ledger_dupes"] or ps["ledger_foreign"]:
        probs.append(f"ledger: duplicate keys {ps['ledger_dupes']}, keys not in the manifest {ps['ledger_foreign']}")
    if len(ps["starts"]) > 6:
        probs.append(f"{len(ps['starts'])} starts > MAX_STARTS 6")
    if gs.get("controller_diff"):
        probs.append("controller paths changed since the pilot commit (P-187 N-R3-6 a / P-188 R3-79 a needs an empty "
                     f"diff; else a new pilot): {gs['controller_diff']}")
    if not closed:
        if gs.get("frozen_diff"):
            probs.append(f"frozen paths changed since {str(ps['base'])[:9]} while the pilot is not closed: a resume "
                         f"would be refused (run.py resume check): {gs['frozen_diff']}")
        if gs.get("frozen_dirty"):
            probs.append(f"uncommitted changes in frozen paths while the pilot is not closed: {gs['frozen_dirty']}")
    for e in gs.get("errors", []):
        probs.append(f"git: {e}")

    if running:
        nxt = (f"step 1: wait; pilot running ({ps['n_records']}/{ps['n_trials']} records). Do not commit a frozen "
               "path, do not check out or merge anything in this tree")
        return (PROBLEM if probs else WAIT), nxt, probs
    if not pr["available"] and not ps["pilot_done"]:
        return (PROBLEM if probs else WAIT), ("step 1: process state unknown (no /proc: run this in WSL); "
                                              "PILOT_DONE absent, so assume the pilot is still running"), probs
    if not ps["pilot_done"]:
        probs.append("no pilot process and no logs/PILOT_DONE: the launcher was stopped (reaper, reboot, Ctrl-C?)")
        return PROBLEM, ("step 3 (INCOMPLETE branch): run the D36 report under a new name, then the user chooses a "
                         "manual resume or abandonment (P-188 O-2)"), probs
    if not complete:
        probs.append(f"PILOT_DONE present but {ps['n_records']}/{ps['n_trials']} records, {len(ps['ledgered'])} "
                     "ledgered: PILOT_DONE does not mean 6/6 (P-188 O-2)")
        return PROBLEM, ("step 2 then step 3 (INCOMPLETE branch): D36 report, then the user chooses a manual resume "
                         "(starts left: " + str(6 - len(ps["starts"])) + ") or abandonment"), probs
    if not rp.get("exists"):
        return (PROBLEM if probs else OK), "step 2: run the D36 report --name d10_pilot_final", probs
    if rp.get("error"):
        probs.append(f"D36 report {rp['error']}")
        return PROBLEM, "step 2: re-run the D36 report under a new --name (the JSON does not parse)", probs
    if rp.get("n_records") != ps["n_records"] or rp.get("run_state") != "COMPLETE":
        probs.append(f"D36 report is stale or not COMPLETE (report: {rp.get('run_state')}, {rp.get('n_records')} "
                     f"records; folder: {ps['n_records']} records): re-run it under a new --name")
        return PROBLEM, "step 2: re-run the D36 report (outputs are never overwritten: choose a new --name)", probs
    if rp.get("sections_with_errors"):
        probs.append(f"D36 sections with errors: {rp['sections_with_errors']}")
    if rp.get("d8_gate") in ("FAIL", "NOT_CHECKABLE"):
        probs.append(f"D8 gate {rp['d8_gate']}: P-186 (4) (NOT_CHECKABLE: mechanical fix and pilot rerun; FAIL: "
                     "back to the user)")
    if rp.get("verdict_status") not in (None, "PASS"):
        probs.append(f"pilot smoke verdict {rp['verdict_status']} (draft §8: a failing pilot goes back to the user)")
    if probs:
        return PROBLEM, "step 3: the user reads the D36 report and decides (see problems)", probs
    pf = gs.get("branches", {}).get("g4-prereview-fixes")
    tracked = gs.get("records_tracked")
    if tracked is not None and tracked < ps["n_trials"]:
        return OK, ("steps 3-5: pilot CLOSED (D36 COMPLETE). Record the MEM value and pilot results in DECISION_LOG "
                    "(user approval), then commit the pilot records, logs and report"), probs
    if isinstance(pf, dict) and pf.get("ahead", 0) > 0:
        return OK, "step 6: merge g4-p188-gate (after the gate commit), g4-verdict-notes and g4-prereview-fixes into " \
                   "main; run the tests", probs
    if not ps["verdict_runs"]:
        return OK, "step 7: re-judge the pilot records at the merged code (verdict.py --mode smoke) and record the " \
                   "zero-diff check", probs
    return OK, "step 8 onwards (D-3 fault smoke tours, scored list, revision 3, reviews, freeze): not tracked by " \
               "this checker; follow the runbook", probs


# ---- output ----------------------------------------------------------------------------------------------------------
def _yn(x) -> str:
    return "n/a" if x is None else ("yes" if x else "no")


def table(ps, pr, rp, gs, code, nxt, probs) -> str:
    rows = []

    def row(k, v):
        rows.append((k, str(v)))

    if pr["available"]:
        row("pilot process running", f"{_yn(bool(pr['runner'] or pr['launcher'] or pr['workers']))} (runner "
            f"{[p['pid'] for p in pr['runner']]}, launcher {[p['pid'] for p in pr['launcher']]}, workers "
            f"{[p['pid'] for p in pr['workers']]})")
    else:
        row("pilot process running", "UNKNOWN (no /proc; run in WSL)")
    row("logs/PILOT_DONE", f"{_yn(ps['pilot_done'])}" + (f" ({ps['pilot_done_mtime']})" if ps["pilot_done"] else ""))
    row("records / trials", f"{ps['n_records']} / {ps['n_trials']}")
    row("ledger lines (manifest keys ledgered)", f"{ps['n_ledger_lines']} ({len(ps['ledgered'])})"
        + (f"; records without ledger line: {ps['unledgered_records']}" if ps["unledgered_records"] else ""))
    row("_interrupted/ files", len(ps["interrupted_dir"]))
    last_k = max((s.get("k") or 0 for s in ps["starts"]), default=0)
    running = bool(pr["runner"] or pr["launcher"] or pr["workers"])
    for s in ps["starts"]:
        log = next((x for x in ps["logs"] if x["k"] == s.get("k")), None)
        ex = ("no log" if log is None else f"exit {log['exit']}" if log["exit"] is not None else
              "running" if running and s.get("k") == last_k else "no 'startN exit' line")
        flags = "" if log is None else ", ".join(f for f in ("complete", "interrupted", "refused", "traceback") if log[f])
        row(f"start {s.get('k')}", f"{s.get('time')} head {str(s.get('head'))[:9]} present {len(s.get('present') or [])}"
            f" orphans {len(s.get('orphans') or [])} reconciled {len(s.get('reconciled') or [])} | log: {ex}"
            + (f"; RECORD lines {log['records']}" if log else "") + (f"; {flags}" if flags else ""))
    extra = [x for x in ps["logs"] if x["k"] not in {s.get("k") for s in ps["starts"]}]
    for x in extra:
        row(f"log {x['file']} (no STARTS line)", f"exit {x['exit']}; refused {x['refused']}; traceback {x['traceback']}")
    if rp.get("exists") and not rp.get("error"):
        row("D36 final report", f"{rp['path'].name}: run_state {rp.get('run_state')} ({rp.get('n_records')} records; "
            f"generated {rp.get('generated_utc')})")
        row("  verdict / D8 gate", f"{rp.get('verdict_status')} / {rp.get('d8_gate')}")
        row("  MEM value (c_resources.memory_rule_candidates_gb.a)", f"{rp.get('min_free_mem_gb_a')} GB (peak_rss_mb_max "
            f"{rp.get('peak_rss_mb_max')})")
        row("  rank-8 stand contacts (disclosure) / carries over RCA trigger",
            f"{rp.get('rank8_stand_contacts')} / {rp.get('n_rca_required')}")
    else:
        row("D36 final report", "absent" if not rp.get("exists") else rp.get("error"))
    base = (gs.get("base") or "?")[:9]
    fd = gs.get("frozen_diff")
    row(f"frozen-path diff {base}..HEAD ({str(gs.get('head'))[:9]})",
        "n/a" if fd is None else (f"{len(fd)} files" + (f": {fd[:8]}" if fd else " (empty)")))
    cd = gs.get("controller_diff")
    row("controller-path diff (R3-79)", "n/a" if cd is None else (f"{len(cd)} files" + (f": {cd}" if cd else " (empty)")))
    row("frozen paths dirty", "not read" if gs.get("frozen_dirty") is None else (gs["frozen_dirty"] or "clean"))
    for b, v in (gs.get("branches") or {}).items():
        row(f"branch {b} vs main", "absent" if v is None else
            (v.get("error") if "error" in v else f"ahead {v['ahead']}, behind {v['behind']}"))
    row("pilot record files tracked by git", gs.get("records_tracked"))
    row("verdict_runs/ (re-judge, step 7)", len(ps["verdict_runs"]))
    w = max(len(k) for k, _ in rows)
    lines = [f"post_pilot_check  {datetime.now(timezone.utc).isoformat(timespec='seconds')}  pilot {ps['pilot']}"]
    lines += [f"  {k.ljust(w)}  {v}" for k, v in rows]
    lines += [f"PROBLEM: {p}" for p in probs]
    lines.append(f"NEXT: {nxt}")
    lines.append(f"EXIT {code} ({['ready for the next step', 'waiting', 'problem'][code]})")
    return "\n".join(lines)


def main(argv: list[str] | None = None, proc: Path | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pilot", nargs="?", default=PILOT_DEFAULT, help="pilot folder (default: %(default)s)")
    ap.add_argument("--repo", type=Path, default=REPO)
    ap.add_argument("--report", default=REPORT_DEFAULT, help="D36 report JSON (default: %(default)s)")
    ap.add_argument("--out", type=Path, help="also write the state as JSON here (new file, outside the pilot folder)")
    ap.add_argument("--no-status", action="store_true", help="skip `git status --porcelain` on the frozen paths")
    ap.add_argument("--proc", type=Path, default=Path("/proc"), help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    repo = a.repo.resolve()
    pilot = Path(a.pilot)
    pilot = (pilot if pilot.is_absolute() else repo / pilot).resolve()
    report = Path(a.report)
    report = report if report.is_absolute() else repo / report
    if a.out is not None:
        o = a.out.resolve()
        if o == pilot or pilot in o.parents:
            print(f"refusing --out {a.out}: inside the pilot folder", file=sys.stderr)
            return PROBLEM
        if o.exists():
            print(f"refusing --out {a.out}: exists (never overwritten)", file=sys.stderr)
            return PROBLEM
    t0 = time.perf_counter()
    ps = pilot_state(pilot)
    pr = scan_processes(proc or a.proc, ps["results"], self_pid=os.getpid())
    rp = report_state(report)
    gs = git_state(repo, ps["base"], ps["frozen_paths"], pilot, status=not a.no_status)
    code, nxt, probs = decide(ps, pr, rp, gs)
    print(table(ps, pr, rp, gs, code, nxt, probs))
    print(f"(read-only; {time.perf_counter() - t0:.1f} s)")
    if a.out is not None:
        state = {"exit": code, "next": nxt, "problems": probs, "pilot": ps, "processes": pr, "report": rp, "git": gs}
        with open(a.out, "x", encoding="utf-8") as f:
            json.dump(state, f, indent=1, default=str)
    return code


if __name__ == "__main__":
    sys.exit(main())
