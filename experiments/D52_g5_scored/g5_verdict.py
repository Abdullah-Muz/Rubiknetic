"""G5 verdict CLIs (DRAFT; NOT IN FORCE): primary verdict, independent re-score, combined verdict.

Usage (WSL, worktree root, PYTHONPATH=src):
  python experiments/D52_g5_scored/g5_verdict.py primary  --trials FILE --out DIR [--registry R] [--run-stopped X]
  python experiments/D52_g5_scored/g5_verdict.py rescore  --out DIR [--run-stopped X]
  python experiments/D52_g5_scored/g5_verdict.py combined --trials FILE --out DIR [--registry R] [--run-stopped X]
  [--json FILE] writes the full result (never inside the run folder: that would be a foreign file).
``--run-stopped compute_cap|abandoned``: the operator states the run has ended (missing trials then count as
failures). Exit codes: 0 REPORTED, 1 INCOMPLETE, 4 INVALID / RERUN_REQUIRED.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from rubiknetic.g5_scoring import attempts as A
from rubiknetic.g5_scoring import combined as CB
from rubiknetic.g5_scoring import rescore as RS
from rubiknetic.g5_scoring import runner as R
from rubiknetic.g5_scoring import verdict as V


def main(argv=None, **kw) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("which", choices=("primary", "rescore", "combined"))
    ap.add_argument("--trials")
    ap.add_argument("--out", required=True)
    ap.add_argument("--registry")
    ap.add_argument("--run-stopped", choices=R.RUN_STOP_REASONS)
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    out = Path(a.out)
    if a.json and Path(a.json).resolve().is_relative_to(out.resolve()):
        print("REFUSED: --json must be outside the run folder")
        return 2
    reg = Path(a.registry) if a.registry else R.REPO / A.DEFAULT_REGISTRY
    if a.which == "rescore":
        res = RS.rescore(out, run_stopped=a.run_stopped)
        status = res["status"]
    else:
        if not a.trials:
            print("REFUSED: --trials is required")
            return 2
        doc = json.loads(Path(a.trials).read_text(encoding="utf-8"))
        if a.which == "primary":
            res = V.verdict(out, doc, reg, run_stopped=a.run_stopped, **kw)
            status = res["status"]
        else:
            res = CB.combined_verdict(out, doc, reg, run_stopped=a.run_stopped, **kw)
            status = res["combined_status"]
    summary = {"status": status, "statement": V.STATEMENT}
    body = res.get("primary", res) if a.which == "combined" else res
    if a.which == "combined":
        summary["disagreements"] = res["disagreements"][:20]
    for k in ("integrity_problems", "contract_problems", "label_problems", "problems"):
        if body.get(k):
            summary[k] = body[k][:20]
    if body.get("cells"):
        summary["cells"] = {c: {"n": v["n"], "identified": v["identified"], "identified_ci": v["identified_ci"],
                                "confident_wrong": v["confident_wrong"], "reported": v["reported"],
                                "h1_upper": v["h1_upper"], "criteria": v["criteria"]} for c, v in body["cells"].items()}
        summary["stage_result"] = body.get("stage_result")
    print(json.dumps(summary, indent=1))
    if a.json:
        Path(a.json).write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return CB.EXIT.get(status, 4)


if __name__ == "__main__":
    sys.exit(main())
