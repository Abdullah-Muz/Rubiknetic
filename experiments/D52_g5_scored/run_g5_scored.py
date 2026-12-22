"""G5 scored runner CLI (DRAFT; NOT IN FORCE; UNTESTED AGAINST REAL RENDERS). See src/rubiknetic/g5_scoring/runner.py.

Usage (WSL, worktree root, PYTHONPATH=src, OMP_NUM_THREADS=1):
  python experiments/D52_g5_scored/run_g5_scored.py declare --trials FILE --out DIR [--registry R] [--note TEXT]
  python experiments/D52_g5_scored/run_g5_scored.py run --trials FILE --out DIR [--registry R] [--pin SHA256]
         [--executor fake|real] [--fake-script JSON]
  python experiments/D52_g5_scored/run_g5_scored.py dry-run --trials FILE
``--executor real`` is refused while ``real_executor.REAL_EXECUTION_ENABLED`` is False; ``--executor fake`` is refused
for a scored list. Exit codes: 0 complete / ok, 2 refused, 3 interrupted (resume with the same command), 4 compute
cap reached (STOP-AND-REPORT).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from rubiknetic.g5_scoring import attempts as A  # noqa: E402
from rubiknetic.g5_scoring import real_executor as RX  # noqa: E402
from rubiknetic.g5_scoring import runio as IO  # noqa: E402
from rubiknetic.g5_scoring import runner as R  # noqa: E402
from rubiknetic.g5_scoring import trials as T  # noqa: E402


def _registry(a) -> Path:
    return Path(a.registry) if a.registry else R.REPO / A.DEFAULT_REGISTRY


def _doc(path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main(argv=None, *, executor=None, **execute_kw) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("declare", "run", "dry-run"):
        p = sub.add_parser(name)
        p.add_argument("--trials", required=True)
        if name != "dry-run":
            p.add_argument("--out", required=True)
            p.add_argument("--registry")
        if name == "declare":
            p.add_argument("--note", default="")
        if name == "run":
            p.add_argument("--pin")
            p.add_argument("--executor", choices=("fake", "real"), default="fake")
            p.add_argument("--fake-script", help="JSON {tid: behaviour} for the fake executor")
    a = ap.parse_args(argv)
    doc = _doc(a.trials)
    probs = T.verify_list(doc)
    if a.cmd == "dry-run":
        print(json.dumps({"problems": probs, "stage": doc.get("stage"), "mode": doc.get("mode"),
                          "n_trials": len(doc.get("trials") or []), "registered_list_sha256":
                          doc.get("registered_list_sha256"), "cells": {c: v.get("n") for c, v in
                                                                      (doc.get("cells") or {}).items()}}, indent=1))
        return 2 if probs else 0
    if probs:
        print("REFUSED: the trial list fails verification:\n  " + "\n  ".join(probs))
        return 2
    reg = _registry(a)
    if a.cmd == "declare":
        try:
            line = A.declare_attempt(reg, doc["registered_list_sha256"], doc["mode"], doc["stage"], Path(a.out),
                                     IO.now(), a.note)
        except ValueError as e:
            print(f"REFUSED: {e}")
            return 2
        print(json.dumps({"declared": line, "registry": str(reg)}, indent=1))
        return 0
    if executor is None:
        if a.executor == "real":
            if not RX.REAL_EXECUTION_ENABLED:
                print("REFUSED: the real executor is disabled (REAL_EXECUTION_ENABLED = False; never run)")
                return 2
            executor = RX.RealRenderEstimateExecutor()
        else:
            if doc["mode"] == "scored":
                print("REFUSED: the fake executor never runs a scored list")
                return 2
            import fake_executor as FX
            executor = FX.FakeExecutor(json.loads(a.fake_script) if a.fake_script else None)
    try:
        n = R.execute(Path(a.out), doc, executor=executor, registry=reg, pin_sha256=a.pin, **execute_kw)
    except R.Refusal as e:
        print(f"REFUSED: {e}")
        return 2
    except R.Interrupted as e:
        print(f"INTERRUPTED: {e} (resume with the same command)")
        return 3
    except R.CapReached as e:
        print(f"STOP-AND-REPORT: {e}")
        return 4
    print(f"COMPLETE: {n} record(s) written by this start")
    return 0


if __name__ == "__main__":
    sys.exit(main())
