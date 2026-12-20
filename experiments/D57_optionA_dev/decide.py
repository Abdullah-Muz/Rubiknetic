"""D57 decision table, section 3, as code (UNSCORED, PROPOSAL; offline, pure; written 2026-12-20 BEFORE any D51 replay
output existed). It turns the pre-stated replay outcomes (which rows fired) into a fixed order of candidates, so
that nothing is left to choose after the results are known (review M3). DECISION_TABLE.md section 3 is the text;
test_d57_decide.py checks that every row there has the same First / Second as ROWS here.

  python -B decide.py --fired R2,R7,S1 [--void C5] [--x6 stable|between|unstable] [--q1-void] [--out FILE]

Rules (in this order; DECISION_TABLE.md section 3.3):
  1. Validity gates. G1 (Q1 void): only rows of C5b, Q4, Q3, Q2, Q2c, X7 are used. G2 (X6 unstable): no X4 row.
     G3 (X6 between): X4 rows are used and the result is flagged "numerically sensitive". G4: a check that is void or
     undecidable (--void) gives no row.
  2. Events. Every row is about one PR2 event (EVENTS). Within an event the row of the higher-priority check
     governs (CHECK_PRIORITY); the other rows of that event are recorded and not used.
  3. No row -> no candidate (review m8): an event whose checks fired no usable row, or whose governing row names no
     candidate (R11, R12, R14, R16), contributes no candidate. An outcome without a row (Q3 "mixed", Q4
     UNDECIDABLE, another P1b reading, the X4 E3 band 0.3-0.5 deg) fires no row.
  4. Candidates are merged per family (A5 edge sets united and mapped to the smallest named variant that contains
     them; A4 x_only + all -> all; A1 B + AB -> AB). Order of the First candidates: the number of events a family is
     First for, descending; ties A5 -> A4 -> A1 -> A2 (cheapest and plan-only first). R17 (Q1c fails) puts A5 before
     A4 whatever the counts.
  5. After every First family has been tried, the governing rows' Second entries not yet tried, ordered the same
     way (counted over the events that name them Second).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

EVENTS = {
    "E18": "s28151 t18: +y half turn (D2), core rotation 2.195 deg",
    "E4": "s28154 t4: -y half turn (R2), core rotation 1.481 deg (the C5 turn)",
    "E8": "s28157 t8 (L2, 2.263 deg) and s28160 t8 (R2, 1.563 deg): the +x half-turn edge",
    "E2": "s28153 t2: +x prime turn (q = 3), core rotation 2.155 deg",
    "K7": "s28153 k7: straddle receive stopped at A2 (cause 2)",
}
# check -> (event, priority within the event; lower governs)
CHECK_PRIORITY = {"X4": ("E18", 0), "Q1": ("E18", 1), "C5": ("E4", 0), "C5b": ("E8", 0), "Q4": ("E8", 1),
                  "Q3": ("E2", 0), "Q2/Q2c": ("K7", 2), "X7": ("K7", 1), "Q2-vs-Q2c": ("K7", 0)}
G1_CHECKS = {"C5b", "Q4", "Q3", "Q2/Q2c", "X7", "Q2-vs-Q2c"}
# row -> (check, First, Second); a candidate is (family, variant or None); None = no candidate from this row
ROWS = {
    "R1": ("X4", ("A1", "sides=AB"), ("A4", "scope=all")),
    "R2": ("X4", ("A5", "y2"), ("A5", "yy2")),
    "R3": ("X4", ("A5", "y2"), ("A1", "sides=AB")),
    "R4": ("C5", ("A5", "ym2"), ("A4", "scope=all")),
    "R5": ("C5", ("A4", "scope=all"), ("A1", "sides=AB")),
    "R6": ("C5", ("A4", "scope=all"), ("A5", "ym2")),
    "R7": ("C5b", ("A4", "scope=x_only"), ("A1", "sides=AB")),
    "R8": ("C5b", ("A4", "scope=x_only"), ("A5", "x2")),
    "R9": ("C5b", ("A5", "x2"), ("A4", "scope=x_only")),
    "R10": ("C5b", ("A4", "scope=x_only"), ("A5", "x2")),
    "R11": ("Q4", None, None),
    "R12": ("Q4", None, None),
    "R13": ("Q3", ("A4", "scope=x_only"), ("A1", "sides=AB")),
    "R14": ("Q3", None, None),
    "R15": ("Q1", ("A5", "y2"), None),
    "R16": ("Q1", None, None),
    "S1": ("Q2/Q2c", ("A1", "sides=B"), ("A2", "mode=ab")),
    "S2": ("Q2/Q2c", ("A1", "sides=B"), None),
    "S3": ("X7", ("A1", "sides=AB"), ("A2", "mode=ab")),
    "S4": ("Q2-vs-Q2c", ("A2", "mode=ab"), None),
}
MODIFIERS = {"R17": "Q1c"}                       # R17: A5 before A4 whatever the counts
ENGINEERING_REVIEW = {"R12": "no prepared candidate targets B's turn grasp or release: engineering review before any "
                             "development test for t8"}
TIE_ORDER = ("A5", "A4", "A1", "A2")
A5_VARIANTS = {"y2": {"y2"}, "ym2": {"ym2"}, "x2": {"x2"}, "yy2": {"y2", "ym2"}, "y2x2": {"y2", "x2"},
               "all2": {"y2", "ym2", "x2"}}
CHECKS_OF = {c for c, _, _ in ROWS.values()} | set(MODIFIERS.values())


class DecisionError(ValueError):
    pass


def merge(family: str, variants: list) -> str | None:
    """One variant per family for a merged candidate."""
    vs = set(variants)
    if family == "A5":
        need = set().union(*(A5_VARIANTS[v] for v in vs))
        return min((k for k, e in A5_VARIANTS.items() if need <= e), key=lambda k: (len(A5_VARIANTS[k]), k))
    if family == "A4":
        return "scope=all" if "scope=all" in vs else "scope=x_only"
    if family == "A1":
        return "sides=AB" if "sides=AB" in vs or {"sides=A", "sides=B"} <= vs else sorted(vs)[0]
    if len(vs) != 1:
        raise DecisionError(f"{family}: cannot merge {sorted(vs)}")
    return next(iter(vs))


def _order(fams: dict, a5_first: bool) -> list:
    """fams: family -> set of events. Count descending, ties TIE_ORDER; R17 puts A5 before A4."""
    order = sorted(fams, key=lambda f: (-len(fams[f]), TIE_ORDER.index(f)))
    if a5_first and "A5" in order and "A4" in order and order.index("A4") < order.index("A5"):
        order.remove("A5")
        order.insert(order.index("A4"), "A5")
    return order


def decide(fired: list, void_checks: set | None = None, x6: str | None = None, q1_void: bool = False) -> dict:
    void_checks = set(void_checks or ())
    unknown = [r for r in fired if r not in ROWS and r not in MODIFIERS]
    if unknown:
        raise DecisionError(f"unknown rows {unknown}")
    bad_void = sorted(void_checks - CHECKS_OF)
    if bad_void:
        raise DecisionError(f"unknown checks {bad_void}")
    if x6 not in (None, "stable", "between", "unstable"):
        raise DecisionError(f"x6 must be stable, between or unstable: {x6!r}")
    per_check: dict = {}
    for r in fired:
        if r in ROWS:
            per_check.setdefault(ROWS[r][0], []).append(r)
    clash = {c: rs for c, rs in per_check.items() if len(rs) > 1}
    if clash:
        raise DecisionError(f"one check fired more than one row (outcomes are exclusive): {clash}")
    dropped, flags = {}, []
    for r in fired:
        c = ROWS[r][0] if r in ROWS else MODIFIERS[r]
        if c in void_checks:
            dropped[r] = f"G4: check {c} void or undecidable"
        elif q1_void and c not in G1_CHECKS:
            dropped[r] = "G1: Q1 void (V1 or V2 failed)"
        elif c == "X4" and x6 == "unstable":
            dropped[r] = "G2: X6 unstable, X4 not interpreted"
    if x6 == "between" and any(ROWS[r][0] == "X4" for r in fired if r in ROWS and r not in dropped):
        flags.append("G3: X6 between 0.1 and 0.3 deg: the X4-based choice is numerically sensitive")
    usable = [r for r in fired if r in ROWS and r not in dropped]
    governing, overruled = {}, {}
    for r in sorted(usable, key=lambda r: CHECK_PRIORITY[ROWS[r][0]][1]):
        ev = CHECK_PRIORITY[ROWS[r][0]][0]
        if ev in governing:
            overruled[r] = f"{ev} is governed by {governing[ev]}"
        else:
            governing[ev] = r
    for ev, r in governing.items():
        if r in ENGINEERING_REVIEW:
            flags.append(f"{r} ({ev}): {ENGINEERING_REVIEW[r]}")
    first_f, second_f = {}, {}
    first_v, second_v = {}, {}
    for ev, r in governing.items():
        _, fst, snd = ROWS[r]
        if fst is not None:
            first_f.setdefault(fst[0], set()).add(ev)
            first_v.setdefault(fst[0], []).append(fst[1])
        if snd is not None:
            second_f.setdefault(snd[0], set()).add(ev)
            second_v.setdefault(snd[0], []).append(snd[1])
    a5_first = "R17" in fired and "R17" not in dropped
    seq = [{"family": f, "variant": merge(f, first_v[f]), "events": sorted(first_f[f]), "as": "first"}
           for f in _order(first_f, a5_first)]
    tried = {f for f in first_f}
    rest = {f: e for f, e in second_f.items() if f not in tried}
    seq += [{"family": f, "variant": merge(f, second_v[f]), "events": sorted(rest[f]), "as": "second"}
            for f in _order(rest, a5_first)]
    no_cand = sorted(ev for ev in EVENTS if ev not in governing or ROWS[governing[ev]][1] is None)
    return {"order": seq, "governing": governing, "overruled": overruled, "dropped": dropped, "flags": flags,
            "events_without_candidate": no_cand,
            "note": "D57 decision table section 3 (PROPOSAL); development seeds only; not evidence for any pilot"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--fired", required=True, help="comma-separated row ids (R1..R17, S1..S4)")
    ap.add_argument("--void", default="", help="comma-separated checks that are void or undecidable (G4)")
    ap.add_argument("--x6", default=None, choices=["stable", "between", "unstable"])
    ap.add_argument("--q1-void", action="store_true")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    fired = [x.strip() for x in a.fired.split(",") if x.strip()]
    void = {x.strip() for x in a.void.split(",") if x.strip()}
    try:
        res = decide(fired, void, a.x6, a.q1_void)
    except DecisionError as e:
        raise SystemExit(f"REFUSED: {e}")
    txt = json.dumps(res, indent=1)
    if a.out:
        Path(a.out).write_text(txt + "\n", encoding="utf-8")
    print(txt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
