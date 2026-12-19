"""Build a G5 S2 / S8 trial list (DRAFT; NOT IN FORCE). No render, no simulation.

Usage (WSL, worktree root, PYTHONPATH=src):
  python experiments/D52_g5_scored/build_trials.py --stage S2 --mode smoke --block LO HI --out FILE [--cells JSON]
  python experiments/D52_g5_scored/build_trials.py --stage S2 --mode scored --out FILE     # refused until decided
Prints the registered list SHA-256. Exit 0 built, 2 refused (problems listed).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from rubiknetic.g5_scoring import trials as T


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stage", choices=T.STAGES, required=True)
    ap.add_argument("--mode", choices=("smoke", "scored"), required=True)
    ap.add_argument("--block", type=int, nargs=2, metavar=("LO", "HI"))
    ap.add_argument("--cells", help="JSON cells {name: {n, conditions, bump}} (smoke only)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    block = {"lo": a.block[0], "hi": a.block[1]} if a.block else None
    cells = json.loads(a.cells) if a.cells else None
    fn = T.build_s2 if a.stage == "S2" else T.build_s8
    doc, probs, warns = fn(a.mode, block=block, cells=cells)
    for w in warns:
        print("WARNING:", w)
    if doc is None:
        print("REFUSED:\n  " + "\n  ".join(probs))
        return 2
    out = Path(a.out)
    if out.exists():
        print(f"REFUSED: {out} exists (a trial list is never overwritten)")
        return 2
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out), "stage": doc["stage"], "mode": doc["mode"], "n_trials": len(doc["trials"]),
                      "skipped_draws": len(doc["skipped_draws"]), "registered_list_sha256":
                      doc["registered_list_sha256"], "status": doc["status"]}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
