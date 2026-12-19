"""D49 G-22: combined G6 verdict = primary verdict (``g6_exec.run_verdict``) + independent re-score
(``g6_rescore.rescore``), compared field by field (``g6_rescore.compare``). UNSCORED; DRAFT PROPOSAL; not in force.

This file is the only place where the two scorers meet; ``g6_rescore.py`` itself imports no primary code. Any
disagreement makes the combined status RERUN_REQUIRED (G1/G2 precedent); a primary INVALID / RERUN_REQUIRED stands.

Usage (WSL, worktree root, PYTHONPATH=src):
  python experiments/D49_g6_offline/g6_combined.py --out DIR --trials FILE [--run-stopped compute_cap|abandoned]
Exit codes: 0 REPORTED (both agree), 1 INCOMPLETE, 4 INVALID / RERUN_REQUIRED.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import g6_rescore as RS  # noqa: E402


def combined_verdict(out, trials, plan_root=None, run_stopped=None, primary=None, **primary_kw) -> dict:
    """``primary``: a precomputed primary verdict (tests); otherwise g6_exec.run_verdict(out, trials, plan_root,
    run_stopped=..., **primary_kw)."""
    reg = json.loads(Path(trials).read_text(encoding="utf-8")) if isinstance(trials, (str, Path)) else trials
    if primary is None:
        import g6_exec as X
        primary = X.run_verdict(out, reg, plan_root if plan_root is not None else X.REPO, run_stopped=run_stopped,
                                **primary_kw)
    rs = RS.rescore(out, reg, run_stopped=run_stopped)
    cmp = RS.compare(primary, rs)
    return {"label": "UNSCORED combined G6 verdict (D49 DRAFT): primary + independent re-score (G-22)",
            "combined_status": cmp["combined_status"], "comparison": cmp, "primary": primary, "rescore": rs}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="D49 combined G6 verdict (UNSCORED DRAFT)")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--trials", type=Path, required=True)
    ap.add_argument("--base", type=Path, default=None, help="root of the trial file's relative paths")
    ap.add_argument("--run-stopped", choices=RS.RUN_STOP_REASONS)
    a = ap.parse_args(argv)
    v = combined_verdict(a.out, a.trials, a.base, run_stopped=a.run_stopped)
    print(json.dumps({k: v[k] for k in ("label", "combined_status", "comparison")}, indent=1, default=str))
    st = v["combined_status"]
    return 4 if st in ("INVALID", "RERUN_REQUIRED") else 1 if st == "INCOMPLETE" else 0


if __name__ == "__main__":
    sys.exit(main())
