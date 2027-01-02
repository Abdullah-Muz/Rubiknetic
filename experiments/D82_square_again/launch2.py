"""D82: starts the five flights one after another (DEVELOPMENT; UNSCORED; approved: P-319). D78's launcher with this folder's plan.

  python -B launch2.py --check       every check, no flight; prints the checksum of programs and rules
  python -B launch2.py --programs SUM      the run; after a break the same command goes on
Exit codes: D78's (../D78_square_hand/RUN_CARD.md).
"""
import argparse
import hashlib
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "D78_square_hand"))
import json  # noqa: E402

import launch as L  # noqa: E402

L.PLAN, L.BRANCH, L.OUT = json.loads((HERE / "plan.json").read_bytes()), "g4-square-run-2", HERE / "out"
OLD = ("moves.py", "files.py", "replay_square.py", "read.py", "launch.py", "py_blobs_pr4.tsv")
NEW = ("plan.json", "square2.py", "read2.py", "launch2.py", "READING_RULES.md")
MARK = Path("/mnt/c/dev/g4_d81_evidence/run_exit.txt")                  # the deliberate drops go first


def programs() -> str:
    h = hashlib.sha256()
    for f in [*(L.HERE / x for x in OLD), *(HERE / x for x in NEW)]:
        h.update(f.name.encode() + b"\0" + hashlib.sha256(f.read_bytes().replace(b"\r\n", b"\n")).digest())
    return h.hexdigest()[:16]


def approved() -> str | None:
    row = [x for x in L.LOG.read_text(encoding="utf-8").splitlines() if x.startswith("| P-319 |")]
    ok = len(row) == 1 and "run a second straightening test" in row[0] and re.search(r"\| APPROVED by the user 20\d\d-\d\d-\d\d \|\s*$", row[0])
    return None if ok else "the decision log has no approved row P-319 for the second straightening test"


class Launch(L.Launch):
    def read(self, why: str) -> int:
        keep, L.HERE = L.HERE, HERE / "reader"                          # D78's read() starts HERE/read.py; reader/read.py is a one-line door to read2.py
        try:
            return super().read(why)
        finally:
            L.HERE = keep


def main() -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--check", action="store_true")
    g.add_argument("--programs")
    a = ap.parse_args()
    L.programs = programs
    run = Launch(out=L.OUT, script=HERE / "square2.py")
    if a.check:
        return L.check(run.script)
    broken = run.out / "BROKEN"
    for why in (L.right_place(), approved(), None if a.programs == programs() else "--programs is not the checksum of the present files", f"stopped with an error: {broken.read_text().strip()}" if broken.exists() else None,
                "it has ended and is read" if (run.out / "REPORT.json").exists() else None, None if MARK.is_file() else "the deliberate drops (D81) have not ended"):
        if why:
            print(f"REFUSED: {why}")
            return 2
    if not (only := L.alone(run.out)):  # noqa: F841
        print("REFUSED: another window is already flying or reading this run")
        return 2
    return run.read("") if (run.out / "ENDED").exists() else run.go(L.not_now)


if __name__ == "__main__":
    sys.exit(main())
