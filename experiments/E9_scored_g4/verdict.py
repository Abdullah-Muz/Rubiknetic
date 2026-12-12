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
     every judged trial passes (zero tolerance); NOT PASSED otherwise.
  4. §5.6 / §7.6: a supplied selfcheck result (selfcheck.py rerun output) for this manifest that is not identical
     makes the run INVALID.
  5. (scored) the registered list's rules are checked again (scored_list.py, pre-review B4): a broken rule makes the
     run INVALID; an undecided rule parameter keeps the verdict pending.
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
         --compile-failures N] [--selfcheck SELFCHECK.json ...]
Exit codes: 0 PASS, 1 NOT PASSED / INCOMPLETE, 4 INVALID / RERUN_REQUIRED.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import importlib
import json
import sys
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

SCORED_TRIALS_FILE = HERE / "scored_trials.json"   # run.py's registered scored list (written at the freeze; not yet)
SELFCHECK_KIND = "G4 selfcheck rerun (draft §7.6)"   # selfcheck.py's result "kind"
SELFCHECK_MODE = "full"                             # §7.6: whole arrays bitwise equal (not a prefix)

# Inputs this driver settles; reported as unresolved (never guessed) until the condition in pending_inputs() holds.
# (The stored-pass clause, brief #7, and the failure-reason table, brief #8, are criteria.py constants decided by
# P-187: STORED_PASS_RULE "invalid_if_present", FAILURE_REASON_TABLE = FRP Q2's table.)
UNRESOLVED_INPUTS = {
    "selfcheck": "§7.6 reproducibility re-run: cleared when the registered list names its re-run trials "
                 "(selfcheck_rerun; scored_list R9, brief #12) and an identical full-mode selfcheck result for this "
                 "manifest is supplied (--selfcheck) for every one of them",
    "plan_counts": "§3.3 (3) / P-183 D6: cleared when the D6 counts are derived from the manifest's skipped_draws by "
                   "the registered vocabulary (scored_list D6_COUNT_SOURCE 'manifest', P-187 N-R3-8 a) and, when "
                   "--excluded / --compile-failures are given (a cross-check only), they equal the derived counts",
    "list_rules": "scored list rules (scored_list.py, pre-review B4): cleared when no rule parameter is undecided",
}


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


def entries(out: Path, manifest: dict, recs: dict, mode: str) -> list[dict]:
    """One criteria.aggregate entry per manifest trial (manifest order). Traces: a TF5 record keeps its trace rows
    (§5.5 TF5 latency); a clean or TF1 record gets its carry values (P-187 N-R3-2 A, reported only) computed here
    from its trace and phase names, and the trace is not kept (memory: one trace at a time)."""
    ents = []
    for t in manifest.get("trials", []):
        k = (t["exp"], t["tid"])
        rec = recs.get(k)
        e = {"id": f"{k[0]}/{k[1]}", "record": rec, "draw_seed": t.get("draw_seed"), "moves": t.get("sequence"),
             "scored": bool(t.get("scored")) if mode == "scored" else True}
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


def selfcheck_findings(paths: list[Path], manifest_sha: str) -> tuple[list[str], list[dict], list[str]]:
    """(problems making the run INVALID, accepted results, notes on ignored files)."""
    probs, ok, notes = [], [], []
    for p in paths:
        try:                                     # explicit type check, no assert (python -O strips asserts)
            s = json.loads(Path(p).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            s = None
        if not isinstance(s, dict):
            notes.append(f"selfcheck file {p} unreadable: ignored")
            continue
        if s.get("kind") != SELFCHECK_KIND:
            notes.append(f"selfcheck file {p}: not a selfcheck rerun result: ignored")
        elif s.get("manifest_sha256") != manifest_sha:
            notes.append(f"selfcheck file {p}: for another manifest: ignored")
        elif s.get("comparison_mode") != SELFCHECK_MODE:
            notes.append(f"selfcheck file {p}: comparison mode {s.get('comparison_mode')!r}, §7.6 needs "
                         f"{SELFCHECK_MODE!r}: ignored")
        else:
            ok.append({"file": str(p), "key": s.get("key"), "identical": s.get("identical") is True})
            if s.get("identical") is not True:
                probs.append(f"§7.6 reproducibility re-run of {s.get('key')} is not bitwise identical ({p})")
    return probs, ok, notes


def _registered_doc(trials_file: Path | None, registered) -> dict | None:
    """The registered list document (None when only a trial list was given, or the file does not parse)."""
    if trials_file is not None:
        try:
            doc = I.registered_doc(trials_file)
        except (OSError, ValueError):
            return None
        return doc if isinstance(doc, dict) else None
    return registered if isinstance(registered, dict) else None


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
    # §7.6 selfcheck coverage of the registered re-run trials
    keys = SL.rerun_keys(reg_doc)
    identical = {str(x["key"]) for x in sc_ok if x["identical"]}
    if mode == "scored" and keys and rules.get("rerun_seeds") is not None:
        missing = [k for k in keys if k not in identical]
        if not missing and not sc_probs:
            pending.pop("selfcheck")
        else:
            pending["selfcheck"] = (f"§7.6: no identical selfcheck result for the registered re-run trials "
                                    f"{missing}" + ("; a supplied result is not identical" if sc_probs else ""))
    elif sc_ok:
        pending["selfcheck"] = (f"§7.6: results supplied for {sorted(identical)}, but the re-run trials are not "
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
            list_rules: dict | None = None) -> dict:
    """`registered`: the registered list document (dict) or, for tests, its trial list; `list_rules`: scored_list
    rules (default: the registered ones, scored_list.current_rules())."""
    out = Path(out)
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
    sc_probs, sc_ok, sc_notes = selfcheck_findings(list(selfchecks or []), manifest_sha)
    reg_doc = _registered_doc(trials_file, registered)
    list_probs = []
    if mode == "scored" and reg_doc is not None:                 # pre-review B4: the rules, again at verdict time
        list_probs = [f"scored list: {p}" for p in SL.list_problems(reg_doc, plan_root, rules)]
    pending, counts = pending_inputs(mode, rules, reg_doc, manifest, sc_ok, sc_probs, excluded, compile_failures)
    agg = C.aggregate(entries(out, manifest, recs, mode) if manifest else [],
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
        res["plans"]["separate"] = counts["separate"]           # count toward the 5 % total as their own count; their
        res["plans"]["d6_total"] = counts["d6_total"]           # D6 sub-count is OPEN (X-1)
        if n_draws:
            fr = counts["d6_total"] / n_draws
            res["plans"].update(fraction=fr, above_stop_fraction=fr > C.EXCLUSION_STOP_FRACTION,
                                fraction_basis="d6_total = excluded + compile failures + separate")
    res["selfcheck"] = {"accepted": sc_ok, "ignored": sc_notes, "registered": SL.rerun_keys(reg_doc)}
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
    if res.get("problems"):
        lines += ["", "Problems:"] + [f"- {p}" for p in res["problems"] if isinstance(p, str)]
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
                  f"- selfcheck (§7.6): {json.dumps(res.get('selfcheck', {}), sort_keys=True)}",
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
    ap.add_argument("--selfcheck", type=Path, nargs="*", default=[], help="selfcheck.py rerun result files (§7.6)")
    a = ap.parse_args(argv)
    trials = a.trials or (SCORED_TRIALS_FILE if a.mode == "scored" else None)
    if trials is None:
        ap.error("--mode smoke needs --trials (the smoke trial list)")
    res, text, md, js = run_and_keep(a.results, mode=a.mode, trials_file=trials, plan_root=a.plan_root,
                                     excluded=a.excluded, compile_failures=a.compile_failures,
                                     selfchecks=a.selfcheck)
    print(text)
    print(f"\nkept: {md}\n      {js}")
    return EXIT.get(res["status"], 4)


if __name__ == "__main__":
    sys.exit(main())
