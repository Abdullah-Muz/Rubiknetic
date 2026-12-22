"""Combined G5 verdict = primary verdict (``verdict.py``) + independent re-score (``rescore.py``), compared field by
field (DRAFT PROPOSAL; NOT IN FORCE). This is the only module where the two scorers meet.

Combined status: a primary INVALID stands (the re-scorer does not check integrity); otherwise any disagreement in a
compared field makes it RERUN_REQUIRED (the G1 / G2 / G6 precedent: two scorers must agree); otherwise the primary
status (REPORTED / INCOMPLETE). Exit codes of the CLI: 0 REPORTED, 1 INCOMPLETE, 4 INVALID / RERUN_REQUIRED.
"""
from __future__ import annotations

from pathlib import Path

from . import rescore as RS
from . import verdict as V

TRIAL_KEYS = ("outcome", "reason", "facelets_read", "facelets_wrong", "unperturbed_faults", "bump")
CELL_COUNT_KEYS = ("n", "identified", "confident_wrong", "unknown", "reported", "void", "no_record", "never_started",
                   "facelets_read", "facelets_wrong", "unperturbed_faults", "bump_n", "bump_caught", "unknown_by_reason")
CELL_FLOAT_KEYS = ("identified_ci", "h1_upper")
FLOAT_TOL = 1e-4
RESCORE_INDEPENDENCE = ("code-independent second implementation (no shared scoring code; static import test) by the "
                        "same author team from the same draft: not author-independent")
UNCOVERED_BY_RESCORE = ("STARTS / BEGUN / LEDGER hash chains", "ledger vs record and array SHA-256s",
                        "code SHA-256s", "foreign files and _interrupted/", "attempt registry, heads and anchor",
                        "trial-list rebuild and skipped-draw rule")


def _close(a, b) -> bool:
    if a is None or b is None:
        return a is b
    if isinstance(a, list):
        return isinstance(b, list) and len(a) == len(b) and all(abs(x - y) <= FLOAT_TOL for x, y in zip(a, b))
    return abs(a - b) <= FLOAT_TOL


def compare(primary: dict, second: dict) -> list[str]:
    diffs = []
    if primary.get("status") != second.get("status"):
        diffs.append(f"status: primary {primary.get('status')} vs re-score {second.get('status')}")
    pt, st = primary.get("trials") or {}, second.get("trials") or {}
    if set(pt) != set(st):
        diffs.append("trial sets differ")
    for tid in sorted(set(pt) & set(st)):
        for k in TRIAL_KEYS:
            if pt[tid].get(k) != st[tid].get(k):
                diffs.append(f"{tid}.{k}: {pt[tid].get(k)!r} vs {st[tid].get(k)!r}")
    if primary.get("status") == "REPORTED" and second.get("status") == "REPORTED":
        pc, sc = primary.get("cells") or {}, second.get("cells") or {}
        if set(pc) != set(sc):
            diffs.append("cell sets differ")
        for c in sorted(set(pc) & set(sc)):
            for k in CELL_COUNT_KEYS:
                if pc[c].get(k) != sc[c].get(k):
                    diffs.append(f"cell {c}.{k}: {pc[c].get(k)!r} vs {sc[c].get(k)!r}")
            for k in CELL_FLOAT_KEYS:
                if not _close(pc[c].get(k), sc[c].get(k)):
                    diffs.append(f"cell {c}.{k}: {pc[c].get(k)!r} vs {sc[c].get(k)!r}")
            if pc[c].get("criteria") != sc[c].get("criteria"):
                diffs.append(f"cell {c}.criteria: {pc[c].get('criteria')} vs {sc[c].get('criteria')}")
        if primary.get("stage_result") != second.get("stage_result"):
            diffs.append(f"stage_result: {primary.get('stage_result')} vs {second.get('stage_result')}")
    return diffs


def combined_verdict(out: Path, doc: dict, registry: Path, *, run_stopped: str | None = None, primary: dict | None = None,
                     **primary_kw) -> dict:
    if primary is None:
        primary = V.verdict(out, doc, registry, run_stopped=run_stopped, **primary_kw)
    second = RS.rescore(out, run_stopped=run_stopped)
    if primary.get("status") == "INVALID":
        diffs, status = [], "INVALID"
    else:
        diffs = compare(primary, second)
        status = "RERUN_REQUIRED" if diffs else primary["status"]
    return {"combined_status": status, "in_force": False, "statement": V.STATEMENT, "primary_status": primary.get("status"),
            "rescore_status": second.get("status"), "disagreements": diffs, "stage_result":
            primary.get("stage_result") if status == "REPORTED" else None,
            "rescore_independence": RESCORE_INDEPENDENCE, "uncovered_by_rescore": list(UNCOVERED_BY_RESCORE),
            "primary": primary, "rescore": second}


EXIT = {"REPORTED": 0, "INCOMPLETE": 1, "INVALID": 4, "RERUN_REQUIRED": 4}
