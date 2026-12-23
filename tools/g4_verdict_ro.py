#!/usr/bin/env python3
"""Read-only run of the G4 run-level verdict code on a committed run folder. Records only, no simulation.

It calls `verdict.verdict()` and `verdict.report()` of experiments/E9_scored_g4/verdict.py. It does not call
`run_and_keep`, which would write verdict_runs/ beside the results. verify_g1's audit hook refuses writes under the
repository, and git is used read-only.

This is the general form of experiments/D50_verify_g4/pr2_clean_clone/pr2_verdict_ro.py, which is kept unchanged as
the record of the 2026-12-20 run. That script needs verify_g1.py copied beside it; this one runs from the clone as is.

Usage (repository root; default folder: the second pre-freeze pilot, PR2, an UNSCORED smoke run):
  python -B tools/g4_verdict_ro.py --no-artifacts        # a public clone: 35 manifest artifacts are not in git
  python -B tools/g4_verdict_ro.py                       # with the artifact SHA-256 check (INVALID on a public clone)
  python -B tools/g4_verdict_ro.py --results DIR --trials FILE [--no-artifacts]
When you report a result made with --no-artifacts, say that the artifact check was not done.
Exit codes: 0 the verdict code ran (whatever the status: read it from the output); 2 an input is missing.
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse  # noqa: E402
import json  # noqa: E402
import subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_g1 import DEFAULT_REPO, EXIT_MISSING, install_write_guard  # noqa: E402

PR2 = "experiments/E9_scored_g4/pilot_r2"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", type=Path, default=DEFAULT_REPO)
    ap.add_argument("--results", type=Path, help=f"run results folder (default {PR2}/run/results)")
    ap.add_argument("--trials", type=Path, help=f"registered trials file (default {PR2}/trials.json)")
    ap.add_argument("--no-artifacts", action="store_true", help="skip the manifest's artifact SHA-256 check")
    a = ap.parse_args()
    repo = a.repo.resolve()
    if (a.results is None) != (a.trials is None):
        ap.error("give --results and --trials together")
    out = (a.results or repo / PR2 / "run" / "results").resolve()
    trials = (a.trials or repo / PR2 / "trials.json").resolve()
    for p in (out / "MANIFEST.json", trials):
        if not p.is_file():
            print(f"INPUT MISSING: {p}")
            return EXIT_MISSING
    install_write_guard(repo)
    sys.path[:0] = [str(repo), str(repo / "src")]
    from experiments.E9_scored_g4 import verdict as V

    def git_ro(*args: str) -> str:
        cmd = ["git", "--no-optional-locks", "-c", "core.filemode=false", "-c", "safe.directory=*", "-C", str(repo),
               *args]
        return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.strip()

    mode = json.loads((out / "MANIFEST.json").read_text(encoding="utf-8")).get("mode", "smoke")
    res = V.verdict(out, mode=mode, trials_file=trials, git=git_ro, check_artifacts=not a.no_artifacts)
    print(V.report(res))
    recs = res.get("records") or {}
    print(f"\nartifact SHA-256 check: {'SKIPPED (--no-artifacts)' if a.no_artifacts else 'done'}")
    print(f"status {res.get('status')}; tours that pass the per-tour criteria: "
          f"{sum(r['pass'] for r in recs.values())} of {len(recs)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
