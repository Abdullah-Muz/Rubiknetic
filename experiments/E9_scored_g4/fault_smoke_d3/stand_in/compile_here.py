"""STAND-IN for compile_batch.py in the dry run: lays down made-up plans and the summary, or behaves as DRY_COMPILE says. No planner.
  ok       five plans | silent   three plans, then its worker is gone and it waits for ever | deaf   the same, and it does not listen to SIGTERM | own_error   one plan broke off with an error of our own; compile_batch.py still ends with 0 | bad_gate   five plans, one with the wrong gate"""
import json
import os
import signal
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fault_records as F  # noqa: E402

a = dict(zip(sys.argv[1::2], sys.argv[2::2], strict=True))
what, draws, keep, recs = os.environ["DRY_COMPILE"], [int(x) for x in a["--seeds"].split(",")], Path(a["--keep"]), []
sys.path.insert(0, str(F.REPO / "experiments/E9_scored_g4"))
import run as R  # noqa: E402

keep.mkdir(parents=True)
for j, (n, tid) in enumerate(zip(draws, ("s28173", "s28174", "s28175", "s28176", "s28177"), strict=True)):
    moves = R.scramble_string(n)
    if what in ("silent", "deaf") and j == 3:
        if what == "deaf":
            signal.signal(signal.SIGTERM, signal.SIG_IGN)
        print("waiting", flush=True)
        time.sleep(90)                                                             # the real one waits for ever
    if what == "own_error" and j == 2:
        recs.append({"j": j, "moves": moves, "fail": {"kind": "harness", "why": "MemoryError()"}, "s": 0.0})
    else:
        p = F.made_up_plan(tid, n, moves, a["--note"])
        p["meta"]["allowed"] = a["--allowed-tag"]
        if what == "bad_gate" and j == 1:
            p["carry_stand_gate_mm"] = 0.0
        (keep / f"seq_{n}.json").write_text(json.dumps(p), encoding="utf-8")
        recs.append({"j": j, "moves": moves, "fail": None, "s": 1.0})
    print(j, moves, "FAIL" if recs[-1]["fail"] else "ok", flush=True)
Path(a["--out"]).write_text(json.dumps({"meta": {"k": int(a["--k"]), "exclude_ranks": [int(x) for x in a["--exclude-ranks"].split(",")], "length": 6, "allowed_tag": a["--allowed-tag"], "note": a["--note"], "seeds": draws}, "records": recs}), encoding="utf-8")
