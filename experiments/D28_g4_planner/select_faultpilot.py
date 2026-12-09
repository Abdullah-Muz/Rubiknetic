"""G4 step 4 fault pilot (P-181: seeds 28135-28144, 2 tours per fault): deterministic plan selection, recorded before
use. Static (reads compiled plans only). UNSCORED.

Rule (fixed before any pilot run):
- plans from results/compiled/batch (DFS compile, 100/100), excluding the development sequences 178000 and 178046,
  taken in ascending sequence seed; a plan is used for at most one pilot tour;
- the fault operation: b_receive faults (TF1, TF2, TF5) at the first b_receive after the first turn; turn faults (TF3,
  TF4) at the second turn;
- the executed part of the plan (ops up to the fault op, and for TF1 everything up to --stop-after 3 handoffs) contains
  no use of new edge 5 (turn COAX-p97:n-y:y+z / COAX-c1:n+y:y+x, prime): its known thin core-rotation margin
  (EDGE5_CORE_ROTATION_NOTE.md) would confound the fault result. The faulted turn itself may be any edge but edge 5.
- for the two tours of each fault: one c1, one straddle; the two turn faults prefer different turn sides when available.
- stop-after per tour = handoffs before the fault op + 3 (the faulted handoff or turn is always reached; TF1 gets its
  faulted handoff plus two clean ones). (A fixed --stop-after 3, as in development, would end 6 of the 10 tours before
  their fault op; corrected before any pilot run.)
- seeds assigned in order TF1 c1, TF1 straddle, TF2 c1, TF2 straddle, ..., TF5 straddle -> 28135..28144.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
EDGE5 = ["turn", "COAX-p97:n-y:y+z", "COAX-c1:n+y:y+x", 3]
EXTRA_HANDOFFS = 3
FAULTS = ["TF1", "TF2", "TF3", "TF4", "TF5"]
KIND = {"TF1": "b_receive", "TF2": "b_receive", "TF3": "turn", "TF4": "turn", "TF5": "b_receive"}


def is_edge5(step) -> bool:
    e = step.get("edge")
    return e is not None and len(e) == 4 and e[0] == "turn" and [e[0], e[1], e[2], int(e[3])] == EDGE5


def fault_op(ops, kind):
    ti = [i for i, o in enumerate(ops) if o["op"] == "turn"]
    if not ti:
        return None
    if kind == "turn":
        return ti[1] if len(ti) > 1 else None
    b = [i for i in range(ti[0] + 1, len(ops)) if ops[i]["op"] == "b_receive"]
    return b[0] if b else None


def handoffs_before(ops, i):
    return sum(1 for o in ops[:i] if o["op"] in ("b_receive", "a_receive"))


def executed_until(ops, fop, fault, stop_after):
    if fault != "TF1":
        return fop                                    # the run stops at the fault (SAFE_STOP expected)
    k = 0
    for i, o in enumerate(ops):                       # through the op before handoff STOP_AFTER + 1
        if o["op"] in ("b_receive", "a_receive"):
            k += 1
            if k > stop_after:
                return i - 1
    return len(ops) - 1


def main():
    plans = []
    for f in sorted((HERE / "results" / "compiled" / "batch").glob("seq_*.json")):
        p = json.loads(f.read_text(encoding="utf-8"))
        if p.get("fail") or p["meta"]["seed"] in (178000, 178046):
            continue
        assert len(p["steps"]) == len(p["ops"]), f
        plans.append((p["meta"]["seed"], f, p))
    used, out = set(), []
    seed = 28135
    for fault in FAULTS:
        sides_used = []
        for hold in ("c1", "straddle"):
            pick = None
            for prefer_new_side in (True, False):
                for s, f, p in plans:
                    if s in used:
                        continue
                    fop = fault_op(p["ops"], KIND[fault])
                    if fop is None:
                        continue
                    stop_after = handoffs_before(p["ops"], fop) + EXTRA_HANDOFFS
                    end = executed_until(p["ops"], fop, fault, stop_after)
                    if any(is_edge5(p["steps"][i]) for i in range(0, end + 1)):
                        continue
                    side = p["ops"][fop].get("side")
                    if KIND[fault] == "turn" and prefer_new_side and side in sides_used:
                        continue
                    pick = (s, f, p, fop, side, stop_after)
                    break
                if pick:
                    break
            assert pick, (fault, hold)
            s, f, p, fop, side, stop_after = pick
            used.add(s)
            sides_used.append(side)
            out.append({"seed": seed, "fault": fault, "hold": hold, "seq_seed": s, "moves": p["meta"]["moves"],
                        "plan": str(f.relative_to(HERE)).replace("\\", "/"), "fault_op": fop,
                        "fault_op_kind": p["ops"][fop]["op"], "turn_side": side if KIND[fault] == "turn" else None,
                        "stop_after": stop_after})
            seed += 1
    (HERE / "results" / "faults").mkdir(parents=True, exist_ok=True)
    (HERE / "results" / "faults" / "pilot_selection.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    for r in out:
        print(r)


if __name__ == "__main__":
    main()
