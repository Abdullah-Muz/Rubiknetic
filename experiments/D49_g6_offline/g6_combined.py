"""D49 G-22: combined G6 verdict = primary verdict (``g6_exec.run_verdict``) + independent re-score
(``g6_rescore.rescore``), compared field by field (``g6_rescore.compare``); plus, when a re-run folder is given, the
R10 reproducibility comparison (``g6_rerun.compare_runs``, G-24 placeholder rule). UNSCORED; DRAFT PROPOSAL; not in
force.

This file is the only place where the two scorers meet; ``g6_rescore.py`` itself imports no primary code. Any
disagreement makes the combined status RERUN_REQUIRED (G1/G2 precedent); a primary INVALID / RERUN_REQUIRED stands.
R10: a NOT_REPRODUCED re-run with a genuine mismatch makes the combined status INVALID (``g6_rerun.RERUN_MISMATCH_RULE =
"invalid_run"``: G-24 (iii) DECIDED, P-202, 2026-12-19, as the G4 precedent P-188 X-2 b); a no-record case alone makes
it RERUN_REQUIRED, never INVALID (stated in ``rerun_statement``; G-24 (iv) b, P-215, once reviewed replaces a selected
trial without an original record by the next-ranked one of its stage, stated in ``rerun_substitution_statement``);
only a REPRODUCED re-run removes the R10 item from ``unresolved``; INCOMPLETE or no re-run leaves it there (``final``
stays false).
R10 re-attempt (P-204 (4)(b)): the attempt registry, not the caller, decides which re-run folders count; a declared
re-attempt is reported in ``rerun_reattempt`` / ``rerun_reattempt_statement`` (both attempts), and one that was not
allowed is a mismatch, so the run is INVALID.
Review flag (G-28 / G-26 option (c), P-202): a cube-state discontinuity fails its solve and sets ``flagged_for_review``
(both scorers must list the same trials); the flag starts a root-cause analysis and never changes the status.
Every combined verdict carries the G-31 statement (``g6_gate_statement``): this design does not meet G6 as written.

Usage (WSL, worktree root, PYTHONPATH=src):
  python experiments/D49_g6_offline/g6_combined.py --out DIR --trials FILE [--run-stopped compute_cap|abandoned]
         [--rerun-out DIR]
Exit codes: 0 REPORTED (both agree), 1 INCOMPLETE, 4 INVALID / RERUN_REQUIRED.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import g6_pose_rescore as PR  # noqa: E402
import g6_rescore as RS  # noqa: E402

INTEGRITY_KW = ("code", "git", "check_code", "check_artifacts")   # passed on to the re-run folder's integrity check
# Review IR-7: what the re-scorer's agreement does and does not establish, carried in every combined verdict.
RESCORE_INDEPENDENCE = ("code-independent second implementation (no shared code, static test) written by the same "
                        "author team from the same draft; not author-independent (review IR-7)")
UNCOVERED_BY_RESCORE = tuple(RS.OUT_OF_SCOPE) + (
    "per-op attribution and exposure counts", "skipped-draw rule (g6_draws)", "code / artifact / frozen-path hashes",
    "foreign files and _interrupted/", "registered-list pin and run-attempt registry (IR-2)",
    "recolouring three-path status beyond colour-solved")


# Decision of 2026-12-23 (P-214, to be logged after PR3): a re-run solve is started again once after a proven outside crash (the same rule as every
# solve). If it ends without a record for any other reason, the run is final and says "not reproduced".
NOT_REPRODUCED_FINAL = ("R10: NOT REPRODUCED, final. The re-run ended without a record (a crash that is not proven to come from outside, or a second "
                        "one). The count of the run stands; its reproducibility was not shown. No further re-run is allowed, and a long stage "
                        "that needs a reproduced short stage does not start")


def combined_verdict(out, trials, plan_root=None, run_stopped=None, primary=None, rerun_out=None,
                     rerun_attempt_registry=None, **primary_kw) -> dict:
    """``primary``: a precomputed primary verdict (tests); otherwise g6_exec.run_verdict(out, trials, plan_root,
    run_stopped=..., **primary_kw). ``rerun_out``: the R10 re-run folder (g6_rerun.run_rerun), or None;
    ``attempt_registry`` / ``rerun_attempt_registry``: REVIEW2 C2, there is ONE attempt registry of record, used for
    the primary verdict, the stop and the R10 comparison: ``attempt_registry`` if given, else
    ``rerun_attempt_registry``, else the plan root's (review IR-2). Both given as different files: the combined status
    is INVALID under both R10 rules (stated in ``registry_problems``; everything uses ``attempt_registry``)."""
    import g6_exec as X
    from rubiknetic.g6 import recolour as RCL
    reg = json.loads(Path(trials).read_text(encoding="utf-8")) if isinstance(trials, (str, Path)) else trials
    root = plan_root if plan_root is not None else X.REPO
    import g6_integrity as GI
    preg = Path(primary_kw.get("attempt_registry") or rerun_attempt_registry or GI.registry_path(root))
    registry_problems = []
    if rerun_attempt_registry is not None and Path(rerun_attempt_registry).resolve() != preg.resolve():
        registry_problems.append(                     # REVIEW2 C2 (R2-3): one registry of record, refused otherwise
            f"two attempt registries given: the original's {preg} and the re-run's {rerun_attempt_registry}; R10 "
            "attempts are counted in one registry, so a second one could hide an earlier re-run (REVIEW2 C2): INVALID")
    primary_kw = {**primary_kw, "attempt_registry": preg}
    # review F1 part 4 (G-24 (iv) b review): a stop recorded in the attempt registry decides, for both scorers
    run_stopped = X.effective_stop(out, run_stopped, primary_kw.get("attempt_registry"), root)[0]
    if primary is None:
        primary = X.run_verdict(out, reg, root, run_stopped=run_stopped, **primary_kw)
    pose = PR.run_failures(out, reg)                 # N2 (draft v3.1): not solved without a complete, agreeing pose log
    rs = RS.rescore(out, reg, run_stopped=run_stopped, pose=pose, registry=preg, plan_root=root)
    cmp = RS.compare(primary, rs)
    status = "INVALID" if registry_problems else cmp["combined_status"]
    differs = sorted("/".join(k) for k, x in pose.items() if x.startswith("pose log DIFFERS"))
    if differs and status != "INVALID":
        status = "RERUN_REQUIRED"                    # the record's labels and the logged poses contradict each other
    unresolved = list(primary.get("unresolved") or [])
    rerun, rerun_statement, rerun_interruptions = None, None, None
    if rerun_out is not None:
        import g6_rerun as RR
        rr = X.verdict_refusal(Path(rerun_out), None, preg)     # an interrupted re-run without evidence is not opened
        rerun_interruptions = rr.report(X._begun_and_records(Path(rerun_out), X.json.loads((Path(rerun_out) / X.R4.MANIFEST).read_text(
            encoding="utf-8")))[1]) if not isinstance(rr, X._NoRule) else None     # review B7
        over = False                                 # a re-run that ended by a crash the rule does not restart (P-214, 2026-12-23)
        if rerun_interruptions is not None:
            over = rr.ended(X._begun_and_records(Path(rerun_out), X.json.loads((Path(rerun_out) / X.R4.MANIFEST).read_text(
                encoding="utf-8")))[1])
        rerun = RR.compare_runs(out, rerun_out, reg, root, attempt_registry=preg, rerun_stopped="abandoned" if over else None,
                                **{k: v for k, v in primary_kw.items() if k in INTEGRITY_KW})
        if rerun["status"] == "NOT_REPRODUCED":
            if rerun["mismatches"] and RR.RERUN_MISMATCH_RULE == "invalid_run":
                status = "INVALID"
                rerun_statement = (
                    f"R10 not reproduced: {len(rerun['mismatches'])} mismatch(es) between the original and the re-run. "
                    f"Under RERUN_MISMATCH_RULE = {RR.RERUN_MISMATCH_RULE!r} (G-24 (iii), decided P-202, as G4 "
                    "P-188 X-2 b) a non-identical reproducibility re-run makes the run INVALID; no rate is reported.")
            elif over:                               # the count stands; reproducibility was not shown, for good
                rerun_statement = NOT_REPRODUCED_FINAL
                unresolved = [NOT_REPRODUCED_FINAL if u == X.UNRESOLVED_R10 else u for u in unresolved]
            elif status != "INVALID":
                status = "RERUN_REQUIRED"
            if rerun.get("no_record_cases") and not rerun["mismatches"] and not over:   # review IR-10: never INVALID on this alone
                rerun_statement = (
                    f"R10 not reproduced because selected trial(s) left no record: {rerun['no_record_cases']}. Under "
                    f"NO_RECORD_RERUN_RULE = {RR.NO_RECORD_RERUN_RULE!r} this makes the combined verdict "
                    "RERUN_REQUIRED and never INVALID, whatever RERUN_MISMATCH_RULE says, so the run's status does "
                    "not swing between INVALID and REPORTED on whether a selected trial failed without a record; "
                    "this status depends on that outcome and is stated here, not applied silently (G-24 (iv): option "
                    "b, the next trial in the stage's ranking, adopted P-215, active only once reviewed; G-24 (iii), "
                    "decided P-202, makes a genuine mismatch INVALID)")
        if rerun["status"] == "REPRODUCED":
            unresolved = [u for u in unresolved if u != X.UNRESOLVED_R10]
    sd = primary.get("state_discontinuities") or {}
    return {"crashes": primary.get("crashes"),          # first in every report, before any count of passes
            "label": "UNSCORED combined G6 verdict (D49 DRAFT): primary + independent re-score (G-22) + R10 re-run",
            "combined_status": status, "comparison": cmp, "primary": primary, "rescore": rs,
            # G-28 (c), P-202: report-only; starts an RCA, never changes combined_status
            "flagged_for_review": bool(sd.get("flag_for_review") or rs.get("flag_for_review")),
            "review_flags": [x for x in (sd.get("statement"),) if x],
            "g6_gate_statement": RCL.REPORT_WORDING["gate_status"],          # G-31, P-202
            "rerun": rerun, "rerun_status": None if rerun is None else rerun["status"],
            "rerun_statement": rerun_statement, "registry_problems": registry_problems,
            # G-24 (iv) b (P-215): which selected trial(s) without an original record were replaced (None: none)
            "rerun_substitution_statement": None if rerun is None else rerun.get("substitution_statement"),
            # P-204 (4)(b): the one declared R10 re-attempt, both attempts reported (None: no re-attempt declared)
            "rerun_reattempt": None if rerun is None else rerun.get("reattempt"),
            "rerun_reattempt_statement": None if not (rerun or {}).get("reattempt") else rerun["reattempt"]["statement"],
            "rescore_independence": RESCORE_INDEPENDENCE, "uncovered_by_rescore": list(UNCOVERED_BY_RESCORE),
            "stage_r_stop": primary.get("stage_r_stop"),       # draft v3.1 §5.3
            "interruptions": primary.get("interruptions"),     # draft v3.1: every interrupted attempt, never dropped
            "rerun_interruptions": rerun_interruptions,
            "pose_log": {"required": PR.required(reg), "not_solved": {"/".join(k): x for k, x in sorted(pose.items())},
                         "contradictions": differs},
            "unresolved": unresolved, "final": not [u for u in unresolved if u != NOT_REPRODUCED_FINAL]}


def write_verdict(v: dict, path: Path, out: Path, reg: dict, registry: Path) -> str:
    """The whole combined verdict as a file (never overwritten), with the code and settings of the run, and its SHA-256 in the attempt registry.
    Stage R is started with this file (g6_exec.stage_s_from_file)."""
    import g6_exec as X
    import g6_integrity as GI
    man = json.loads((Path(out) / X.R4.MANIFEST).read_text(encoding="utf-8"))
    lst = GI.registered_list_sha256(reg)
    data = json.dumps({"kind": X.COMBINED_KIND, "schema": X.COMBINED_SCHEMA, "registered_list_sha256": lst,
                       "run": {k: man.get(k) for k in ("commit", "g6_code_sha256", "config")}, "verdict": v}, indent=1, default=str).encode()
    with open(path, "xb") as fh:
        fh.write(data)
    sha = hashlib.sha256(data).hexdigest()
    GI._append_registry(Path(registry), {"seq": len(GI.read_registry(Path(registry))) + 1, "kind": X.COMBINED_KIND, "list_sha256": lst,
                                         "of_attempt": X._run_attempt_id(out)[0], "file": Path(path).name, "file_sha256": sha,
                                         "combined_status": v["combined_status"], "final": v["final"], "time": X.R4._now()})
    return sha


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="D49 combined G6 verdict (UNSCORED DRAFT)")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--trials", type=Path, required=True)
    ap.add_argument("--base", type=Path, default=None, help="root of the trial file's relative paths")
    ap.add_argument("--run-stopped", choices=RS.RUN_STOP_REASONS)
    ap.add_argument("--rerun-out", type=Path, default=None, help="R10 re-run folder (g6_rerun.py)")
    import g6_exec as X
    import g6_integrity as GI
    ap.add_argument("--attempt-registry", type=Path, default=GI.registry_path(X.REPO), help=X.REGISTRY_HELP)
    ap.add_argument("--write", type=Path, metavar="FILE", help="write the whole verdict here and log its SHA-256 in the attempt registry; "
                    "needed for stage S, whose verdict opens stage R")
    a = ap.parse_args(argv)
    try:
        v = combined_verdict(a.out, a.trials, a.base, run_stopped=a.run_stopped, rerun_out=a.rerun_out,
                             attempt_registry=a.attempt_registry, rerun_attempt_registry=a.attempt_registry)  # D53 F-4
    except X.Refusal as e:
        print(f"REFUSED: {e}", file=sys.stderr, flush=True)
        return 2
    if a.write:
        try:
            sha = write_verdict(v, a.write, a.out, json.loads(a.trials.read_text(encoding="utf-8")), a.attempt_registry)
        except OSError as e:
            print(f"REFUSED: the verdict was not written ({type(e).__name__}: {e})", file=sys.stderr, flush=True)
            return 2
        print(f"written: {a.write}, SHA-256 {sha}. Commit and push the attempt registry.", file=sys.stderr, flush=True)
    # review F5: the G-31 statement, the G-28 (c) review flag and the R10 statements are printed with the status
    keys = ("crashes", "label", "combined_status", "g6_gate_statement", "flagged_for_review", "review_flags", "comparison",
            "rerun_status", "rerun_statement", "registry_problems", "rerun_substitution_statement", "rerun_reattempt_statement",
            "stage_r_stop", "interruptions", "rerun_interruptions", "pose_log", "unresolved", "final")
    print(json.dumps({k: v.get(k) for k in keys}, indent=1, default=str))
    st = v["combined_status"]
    return 4 if st in ("INVALID", "RERUN_REQUIRED") else 1 if st == "INCOMPLETE" else 0


if __name__ == "__main__":
    sys.exit(main())
