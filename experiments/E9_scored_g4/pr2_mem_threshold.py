"""P-200 (2): the scored `min_free_mem_gb` from a finished pilot's runner records (UNSCORED tool; records only).

Rule (docs/DECISION_LOG.md P-200 (2), the P-186 (2) rule):

    min_free_mem_gb = max(2.0, 1.5 P) rounded up to a multiple of 0.5 GB,
    P = the largest peak_rss_mb / 1024 over the pilot's records.

The tool REFUSES (exit 2, no value printed) unless the run state is COMPLETE, i.e. every MANIFEST trial has a record
and a LEDGER line (the D36 report's definition, P-188 O-2), and it also refuses when a record has no numeric
`peak_rss_mb` or a record file differs from its LEDGER SHA-256 (a value from a subset or an altered record is not the
P-200 value).

Existing code is CALLED, not reimplemented: `experiments/D36_pilot_report/report.py` `discover`, `records`,
`run_state` and `memory_rule` (loaded read-only from its file, bytecode writing disabled). The rule is also computed
independently here (`rule_value`) and the two must agree, or the tool stops (exit 3).

Read-only: the input folder is never opened for writing; the result goes to stdout (JSON) and, with --out, to a file
that must lie outside the pilot folder. No MuJoCo import, no model building.

Usage (WSL, repo root):
    python -B experiments/E9_scored_g4/pr2_mem_threshold.py RESULTS_DIR [--logs DIR] [--out FILE]

RESULTS_DIR is the runner's results folder (MANIFEST.json, LEDGER.txt, <exp>/<tid>.json); the experiment subfolder
(e.g. .../run/results/D10) is accepted too and resolved to its parent. Exit codes: 0 value computed; 2 refused (run
state not COMPLETE, a record without peak_rss_mb, a SHA-256 mismatch); 3 tool error (input missing, D36 helpers
missing, the two rule computations disagree).

After PR2 (P-200 (2)) this is run on experiments/E9_scored_g4/pilot_r2/run/results once logs/PILOT_DONE exists and
the D36 report says COMPLETE; its value must equal the D36 report's c_resources.memory_rule_candidates_gb.a.
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse  # noqa: E402
import hashlib  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
from datetime import datetime, timezone  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
D36_REPORT = REPO / "experiments" / "D36_pilot_report" / "report.py"

FLOOR_GB, FACTOR, STEP_GB = 2.0, 1.5, 0.5          # P-200 (2) = P-186 (2)
EXIT_OK, EXIT_REFUSED, EXIT_ERROR = 0, 2, 3


class Refused(Exception):
    """The value must not be computed from this folder (P-200 (2) preconditions not met)."""


def rule_value(p_gb: float) -> float:
    """max(2.0, 1.5 P) rounded up to a multiple of 0.5 GB (independent of the D36 implementation)."""
    if not (isinstance(p_gb, (int, float)) and not isinstance(p_gb, bool) and math.isfinite(p_gb) and p_gb >= 0):
        raise ValueError(f"P must be a finite non-negative number, got {p_gb!r}")
    steps = math.ceil(round(FACTOR * p_gb / STEP_GB, 9))   # round() absorbs float noise at exact multiples
    return max(FLOOR_GB, steps * STEP_GB)


def load_d36(path: Path = D36_REPORT):
    """The D36 report module, loaded read-only from its file (it imports only the standard library at load time)."""
    if not path.is_file():
        raise FileNotFoundError(f"D36 report not found: {path}")
    spec = importlib.util.spec_from_file_location("d36_report_ro", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    for name in ("discover", "records", "run_state", "memory_rule"):
        if not callable(getattr(m, name, None)):
            raise AttributeError(f"{path} has no {name}()")
    return m


def resolve_results(src: Path) -> Path:
    """Accept the results folder or one experiment subfolder of it."""
    src = Path(src).resolve()
    if not src.is_dir():
        raise FileNotFoundError(f"{src} is not a directory")
    if not (src / "MANIFEST.json").exists() and (src.parent / "MANIFEST.json").exists():
        return src.parent
    return src


def _ledger_sha(results: Path) -> dict:
    out = {}
    p = results / "LEDGER.txt"
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                try:
                    x = json.loads(line)
                except ValueError:
                    continue
                if isinstance(x, dict) and "exp" in x and "tid" in x:
                    out[(x["exp"], x["tid"])] = x.get("sha256")
    return out


def compute(src: Path, logs: Path | None = None, d36=None) -> dict:
    """The P-200 (2) value and its provenance; raises Refused when the preconditions are not met."""
    d36 = d36 or load_d36()
    results = resolve_results(src)
    ctx = d36.discover(results, logs)
    if ctx.get("kind") != "runner":
        raise Refused(f"{results} is not a runner results folder (no MANIFEST.json / LEDGER.txt layout)")
    recs = d36.records(ctx)
    st = {"n_trials": len(ctx["items"]), "n_records": len(recs),
          "n_ledgered": sum(bool(it.get("ledgered")) for it in ctx["items"])}
    rs = d36.run_state(ctx, st)
    base = {"source": str(results), "logs": str(ctx["logs"]) if ctx.get("logs") else None, "run_state": rs, **st}
    if rs.get("state") != "COMPLETE":
        raise Refused(f"run state {rs.get('state')} ({rs.get('why')}): P-200 (2) takes P only from a COMPLETE run")
    sha = _ledger_sha(results)
    per, bad = [], []
    for it in ctx["items"]:
        rec = it["record"]
        v = rec.get("peak_rss_mb")
        ok_num = isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and v > 0
        h = hashlib.sha256(it["rec_path"].read_bytes()).hexdigest()
        ok_sha = sha.get(it["key"]) == h
        per.append({"id": it["id"], "peak_rss_mb": v, "record_sha256_matches_ledger": ok_sha})
        if not ok_num:
            bad.append(f"{it['id']}: peak_rss_mb {v!r} is not a positive number")
        if not ok_sha:
            bad.append(f"{it['id']}: record SHA-256 differs from its LEDGER line")
    if bad:
        raise Refused("; ".join(bad))
    peak = max(r["peak_rss_mb"] for r in per)
    p_gb = peak / 1024.0
    mine = rule_value(p_gb)
    mr = d36.memory_rule(peak)
    if mr.get("a") != mine:
        raise RuntimeError(f"rule disagreement: D36 memory_rule a = {mr.get('a')!r}, independent = {mine!r}")
    arg = max(per, key=lambda r: r["peak_rss_mb"])["id"]
    return {**base, "tool": "experiments/E9_scored_g4/pr2_mem_threshold.py", "unscored": True,
            "rule": "min_free_mem_gb = max(2.0, 1.5 P) rounded up to a multiple of 0.5 GB; P = max peak_rss_mb / 1024",
            "decided_by": "P-200 (2) (rule of P-186 (2))",
            "per_record": per, "peak_rss_mb_max": peak, "peak_record": arg, "P_gb": p_gb, "one_point_five_P_gb": 1.5 * p_gb,
            "min_free_mem_gb": mine, "d36_memory_rule_a": mr.get("a"), "d36_agrees": True,
            "computed_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}


def _guard_out(out: Path, results: Path) -> Path:
    out = Path(out).resolve()
    root = results.parent.parent if results.parent.name == "run" else results
    for forbidden in (results, root):
        if out.is_relative_to(forbidden):
            raise PermissionError(f"refusing to write {out}: inside the input folder {forbidden}")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("results", type=Path, help="runner results folder (or one experiment subfolder of it)")
    ap.add_argument("--logs", type=Path, default=None, help="pilot logs folder (default: <results>/../../logs)")
    ap.add_argument("--out", type=Path, default=None, help="also write the JSON here (outside the pilot folder)")
    a = ap.parse_args(argv)
    try:
        results = resolve_results(a.results)
        out = _guard_out(a.out, results) if a.out else None
        res = compute(results, a.logs)
    except Refused as e:
        print(json.dumps({"refused": True, "why": str(e)}, indent=1))
        print(f"REFUSED: {e}", file=sys.stderr)
        return EXIT_REFUSED
    except (OSError, AttributeError, RuntimeError, ValueError, KeyError) as e:
        print(f"ERROR: {type(e).__name__}: {e}", file=sys.stderr)
        return EXIT_ERROR
    text = json.dumps(res, indent=1)
    print(text)
    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
    print(f"P = {res['P_gb']:.4f} GB (max peak_rss_mb {res['peak_rss_mb_max']:.1f}, {res['peak_record']}); "
          f"min_free_mem_gb = {res['min_free_mem_gb']}", file=sys.stderr)
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
