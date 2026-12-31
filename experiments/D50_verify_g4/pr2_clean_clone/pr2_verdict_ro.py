#!/usr/bin/env python3
"""Read-only: the run-level G4 verdict code (experiments/E9_scored_g4/verdict.py `verdict()` and `report()`) on the PR2
records of a clone, without `run_and_keep` (which would write verdict_runs/ beside the results folder).

Writes nothing: no bytecode; verify_g1's write-refusing audit hook over the clone; git read-only
(--no-optional-locks), as the D36 report calls it. Prints verdict.report() text, then one JSON line with the per-tour
pass / first failing criterion / reason, to stdout.

Usage: python -B pr2_verdict_ro.py CLONE [--no-artifacts]
  --no-artifacts: verdict(check_artifacts=False), i.e. the manifest's artifact SHA-256 check is not run (a public clone
  lacks the 35 git-ignored artifacts; with the check, integrity is INVALID there).
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import json  # noqa: E402
import subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_g1 import install_write_guard  # noqa: E402


def main() -> int:
    repo = Path(sys.argv[1]).resolve()
    check_artifacts = "--no-artifacts" not in sys.argv[2:]
    pr2 = repo / "experiments" / "E9_scored_g4" / "pilot_r2"
    out = pr2 / "run" / "results"
    install_write_guard(repo)
    sys.path[:0] = [str(repo), str(repo / "src")]
    from experiments.E9_scored_g4 import verdict as V  # noqa: E402

    def git_ro(*args: str) -> str:
        cmd = ["git", "--no-optional-locks", "-c", "core.filemode=false", "-c", "safe.directory=*", "-C", str(repo),
               *args]
        return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.strip()

    man = json.loads((out / "MANIFEST.json").read_text(encoding="utf-8"))
    res = V.verdict(out, mode=man.get("mode", "smoke"), trials_file=pr2 / "trials.json", git=git_ro,
                    check_artifacts=check_artifacts)
    print(V.report(res))
    recs = res.get("records") or {}                  # per-trial pass from criteria.aggregate (present in every status)
    fr = res.get("failure_reasons")                  # absent when integrity is INVALID
    tours = {}
    for tid, r in sorted(recs.items()):
        f = fr.get(tid) if isinstance(fr, dict) else None
        tours[tid] = {"pass": r["pass"], "n_failures": r["n_failures"], "kind": r["kind"],
                      "reason": f["reason"] if f else None, "first_failing": f.get("first_failing") if f else None,
                      "criteria": f.get("criteria") if f else None}
    summ = {"check_artifacts": check_artifacts, "status": res.get("status"), "final": res.get("final"),
            "integrity": res["integrity"], "failure_reasons_present": isinstance(fr, dict),
            "n_pass": sum(v["pass"] for v in tours.values()), "n_tours": len(tours), "tours": tours,
            "verdict_module": str(Path(V.__file__).resolve())}
    print("\nJSON " + json.dumps(summ, sort_keys=True, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
