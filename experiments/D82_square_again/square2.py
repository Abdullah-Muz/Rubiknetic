"""D82: the straightened hand again, on other turns and with repeats (DEVELOPMENT; UNSCORED; approved: P-319).

  python -B square2.py run|dry|load --code CODE [--job s28177 --out DIR]

D78's programs, unchanged (../D78_square_hand: replay_square.py, moves.py, files.py); here stands only what is different:
  - other turns (plan.json), also quarter turns;
  - every turn has six copies instead of two: three that wait (1.3 s, 1.5 s, 1.7 s) and three that square the hand in the first 1.3 s and
    then wait 0, 0.2 or 0.4 s longer. D78 found that waiting alone changes single turns too much; three repeats average that out.
Everything else (bit-for-bit comparison with the record before and after, forks, sealed files, exit codes) is D78's.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
D78 = HERE.parent / "D78_square_hand"
sys.path.insert(0, str(D78))
import replay_square as Q  # noqa: E402
import json  # noqa: E402

PLAN = json.loads((HERE / "plan.json").read_bytes())
WAITS = PLAN["extra_wait_s"]
COPIES = [f"{kind}_{i}" for kind in ("waited", "squared") for i in range(len(WAITS))]


def d78_plan(half_only: bool = False) -> dict:
    """plan.json in the form D78's programs read: job -> turn -> copies."""
    return {"jobs": {j: {"tags": {t: list(COPIES) for t, c in x["tags"].items() if c["half"] or not half_only}} for j, x in PLAN["jobs"].items()}}


class Repeats(Q.Director):
    """Splits "squared_2" into D78's copy "squared" and its extra wait, and keeps the full name for the file."""

    label = None

    def fly(self, original, arm, mv, tag, copy, before):
        self.label = copy
        base, _, n = copy.partition("_")
        more = WAITS[int(n)] if n else 0.0

        def later(a, m):
            if more:
                a.step(a.secs(more))
            return original(a, m)
        return super().fly(later if more else original, arm, mv, tag, base, before)

    def save(self, tag, copy, rec, rows, trace):
        folder, name_of = self.folder, Q.name_of
        rec["label"], rec["extra_wait_s"] = self.label, WAITS[int(self.label.partition("_")[2])] if "_" in self.label else 0.0
        try:
            Q.name_of = lambda t, c: name_of(t, self.label)
            return super().save(tag, copy, rec, rows, trace)
        finally:
            Q.name_of, self.folder = name_of, folder


_inputs = Q.inputs


def inputs(code: Path) -> list:
    """D78's check knows half turns only: it sees those; the quarter turns are checked here."""
    try:
        Q.plan = lambda: d78_plan(half_only=True)
        bad = _inputs(code)
    finally:
        Q.plan = d78_plan
    for job, x in PLAN["jobs"].items():
        r = json.loads((code / Q.ROUND / f"run/results/PR4/{job}.json").read_bytes())
        t = next(y for y in json.loads((code / Q.ROUND / "trials.json").read_bytes())["trials"] if y["tid"] == job)
        c = Q.chosen(json.loads((code / t["plan"]).read_bytes())["ops"], r["turn_logs"])
        bad += [f"{job} {g}: not the turn of plan.json" for g, w in x["tags"].items() if g not in c or (c[g]["side"], c[g]["move"]) != (w["side"], w["move"]) or c[g]["move"] != r["turn_logs"][g]["face"]
                or w["half"] != w["move"].endswith("2") or w["side"] == "+x"]
        if [g for g in r["turn_logs"] if g in x["tags"]] != list(x["tags"]):
            bad.append(f"{job}: order of the turns")
    return bad


_still = Q.still
Q.plan, Q.inputs, Q.Director = d78_plan, inputs, Repeats
Q.still = lambda st, code, job: _still(st, code, next(iter(PLAN["jobs"])))                   # D78 names one of its own tours here
Q.OWN = (*Q.OWN, "experiments/D82_square_again/")

if __name__ == "__main__":
    sys.exit(Q.main())
