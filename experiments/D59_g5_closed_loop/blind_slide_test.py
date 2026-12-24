"""D59 revision 9: the blind test of the table of the usual slide. Rule and counting: BLIND_TEST_SLIDE.md, fixed before any of these tours exists. No MuJoCo; records are only read.

  PYTHONPATH=src python -B blind_slide_test.py --records DIR --repo CHECKOUT      DIR: s*.json of the first G4 tours after the table was frozen; CHECKOUT: the one that they ran from

Prints JSON. The table is not changed by it. Ends with 0: PASS, 1: FAIL, 2: INCOMPLETE or not a blind test.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.modules["mujoco"] = None
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402

import expected_slide as X  # noqa: E402

FROZEN = "59f55e3d0b9e6ec5d4c8f7363133600883048cf233852d6dc1296aa80208957e"                                       # SHA-256 of results/expected_slide.json (line ends as in git)
TOURS, CARRIES = 10, 40
MOST_MM, MOST_DEG, MOST_UNKNOWN = 0.5, 0.5, 0.05


def judge(rows: list[dict], tours: int, table: X.Table) -> dict:
    """``rows``: carries with kind, mm (3), deg (3)."""
    known = [r for r in rows if r["kind"] in table.rows]
    off = [(float(np.linalg.norm(r["mm"] - table.rows[r["kind"]][0])), float(np.linalg.norm(r["deg"] - table.rows[r["kind"]][1])), r["tour"], r["phase"]) for r in known]
    unknown = 1 - len(known) / len(rows) if rows else 1.0
    out = {"tours": tours, "carries": len(rows), "unknown_share": round(unknown, 3), "most_mm": round(max((x[0] for x in off), default=0.0), 2), "most_deg": round(max((x[1] for x in off), default=0.0), 2),
           "beside_the_line": [(t, p, round(a, 2), round(b, 2)) for a, b, t, p in off if a > MOST_MM or b > MOST_DEG]}
    out["result"] = "INCOMPLETE" if tours < TOURS or len(rows) < CARRIES else "FAIL" if out["beside_the_line"] or unknown > MOST_UNKNOWN else "PASS"
    return out


def main() -> int:
    import carry_slide_study as C
    ap = argparse.ArgumentParser()
    ap.add_argument("--records", type=Path, required=True)
    ap.add_argument("--repo", type=Path, required=True)
    a = ap.parse_args()
    raw = X.TABLE.read_bytes().replace(b"\r\n", b"\n")
    t = json.loads(raw)
    why = ([] if hashlib.sha256(raw).hexdigest() == FROZEN else ["this is not the table that was frozen for the test"]) + X.problems(t, X.settings_now(a.repo))
    tours = {}
    for f in sorted(a.records.glob("s*.json"))[:TOURS]:
        b = f.read_bytes()
        rec = json.loads(b)
        if f.stem in t["records_sha256"] or hashlib.sha256(b).hexdigest() in t["records_sha256"].values():
            why.append(f"{f.stem} made the table")
        tours[rec["trial_id"]] = C.looks(rec, json.loads(Path(rec["plan"]).read_bytes()))
    if why:
        print(json.dumps({"result": "NOT A BLIND TEST", "why": why}, indent=1))
        return 2
    out = judge(C.slides(tours), len(tours), X.Table.load())
    print(json.dumps(out, indent=1))
    return {"PASS": 0, "FAIL": 1}.get(out["result"], 2)


if __name__ == "__main__":
    sys.exit(main())
