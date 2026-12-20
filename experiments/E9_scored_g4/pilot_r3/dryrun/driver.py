"""run.py's own main() with only the executor default swapped for the stand-in (REHEARSAL ONLY; PR3 kit dry run).

Every refusal, git check, manifest, STARTS hash chain, spawned worker, ledger, stop point and exit code is run.py's;
only SeqTourExecutor is replaced by standin.StandInExec (in execute() and artifacts()). Called by fakepy.sh for a
`run.py smoke` start (never for --dry-run, which runs the real run.py).
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
E9 = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(E9))

if __name__ == "__main__":
    import run as R  # noqa: E402
    from standin import StandInExec  # noqa: E402
    R.execute.__kwdefaults__["executor"] = StandInExec
    R.artifacts.__defaults__ = (StandInExec, None)
    print("DRY-RUN DRIVER: run.py main() with the stand-in executor (no simulation)", flush=True)
    R.main(sys.argv[1:])
