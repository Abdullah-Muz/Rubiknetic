#!/usr/bin/env python3
"""Read-only: criteria.py's per-record output for a G4 results folder, as JSON on stdout. Writes nothing.

The comparison input of `tools/verify_g4.py --compare FILE` (run in a SEPARATE process, so that verify_g4.py never
imports criteria.py). For each manifest trial with a record it calls `criteria.evaluate_record(rec, draw_seed,
expected_moves, trace)` exactly as `verdict.py` passes them (the trace rows of the ledgered `<tid>.trace.npz` for
fault records; clean records' pass/fail does not use the trace) and prints
`{tid: {"pass", "failures", "first_failing", "reason"}}` (`criteria.first_failing_criterion`, `criteria.failure_reason`).

Read-only guarantees: no bytecode; the write-refusing audit hook of tools/verify_g1.py over the repository and the
results folder. Redirect stdout to a file OUTSIDE the repository.

Usage (WSL, repository root):
    ~/.venvs/rubiknetic/bin/python -B tools/g4_criteria_dump.py [--repo PATH] [--results DIR] > /tmp/crit.json
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_g1 import DEFAULT_REPO, install_write_guard  # noqa: E402

D10_RESULTS = Path("experiments") / "E9_scored_g4" / "pilot_d10" / "run" / "results"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--repo", type=Path, default=DEFAULT_REPO)
    ap.add_argument("--results", type=Path, default=None)
    a = ap.parse_args(argv)
    repo = a.repo.resolve()
    out = (a.results if a.results is not None else repo / D10_RESULTS).resolve()
    install_write_guard(repo, out)
    sys.path.insert(0, str(repo / "src"))
    spec = importlib.util.spec_from_file_location("g4_criteria_ro", repo / "experiments" / "E9_scored_g4" /
                                                  "criteria.py")
    C = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(C)
    aim_file = repo / "experiments" / "E9_scored_g4" / "aim_check.py"      # P-277; absent in older checkouts
    A = None
    if aim_file.is_file():
        spec = importlib.util.spec_from_file_location("g4_aim_check_ro", aim_file)
        A = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(A)
    man = json.loads((out / "MANIFEST.json").read_text(encoding="utf-8"))
    res = {}
    for t in man["trials"]:
        p = out / t["exp"] / f"{t['tid']}.json"
        if not p.is_file():
            continue
        rec = json.loads(p.read_text(encoding="utf-8"))
        trace = None
        if rec.get("fault") is not None:
            import numpy as np
            tp = out / t["exp"] / f"{t['tid']}.trace.npz"
            if tp.is_file():
                with np.load(tp, allow_pickle=False) as z:
                    trace = z["tr"] if "tr" in z.files else None
        kw = {} if A is None else {"aim_angles": A.expected_of_file(repo / t["plan"]) if t.get("plan") else None, "exp": t.get("exp")}
        ev = C.evaluate_record(rec, draw_seed=t.get("draw_seed"), expected_moves=t.get("sequence"), trace=trace, **kw)
        res[t["tid"]] = {"pass": ev["pass"], "failures": ev["failures"],
                         "first_failing": C.first_failing_criterion(ev["failures"]),
                         "reason": C.failure_reason(ev["failures"])}
    json.dump(res, sys.stdout, indent=1)
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
