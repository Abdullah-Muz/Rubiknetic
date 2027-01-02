"""D59 W-12: verdict and re-scorer side by side (DEVELOPMENT; UNSCORED; revision 5, 2026-12-24). The only place where the two meet.

An INVALID verdict stands; what the re-scorer says is reported beside it. Any difference in a tour's class, injection, number of wrong readings,
planning result, record or monitor rules, or in a line that both judge (H1, H4, H8, H9, monitor, void) gives DISAGREEMENT, which is no pass. A record
that only the re-scorer refuses is a DISAGREEMENT as well. H5 is judged by the verdict only.
"""
from __future__ import annotations

import loop_rescore as S
import loop_verdict as V


def compare(v: dict, s: dict) -> list[str]:
    out = []
    if set(v["tours"]) != set(s["tours"]):
        out.append("different tours")
    for i in sorted(set(v["tours"]) & set(s["tours"])):
        a, b = v["tours"][i], s["tours"][i]
        for name, x, y in (("class", a["class"], b["class"]), ("injected", a["injected"], b["injected"]),
                           ("wrong KNOWN readings", len(a["wrong_known"]), b["wrong_known"]), ("planning", not a["planning"], b["plan_ok"]),
                           ("record", not a["record"], b["record_ok"]), ("monitor", not a["monitor"], b["rules_ok"]), ("angles of the robot", not a["angles"], b["angles_ok"]),
                           ("harmful slips without a flag", len(a["hidden_slip"]), b["hidden_slip"]),
                           ("completed with a doubt", bool(a["completed_but"]), b["doubtful"]),
                           ("old pictures", len(a["old_pictures"]), b["old_pictures"])):
            if x != y:
                out.append(f"{i}: {name}: {x} / {y}")
    if s.get("form") and v["status"] != "INCOMPLETE":                    # INCOMPLETE: both miss the proof on the remote
        out += [f"the re-scorer refuses the run: {x}" for x in s["form"]]
    for k in ("H1", "H4", "H8", "H9", "monitor", "void"):
        if v["lines"].get(k) != s["lines"].get(k):
            out.append(f"line {k}: {v['lines'].get(k)} / {s['lines'].get(k)}")
    return out + [f"{i}: refused by the re-scorer" for i in s.get("refused", []) if not v["tours"].get(i, {}).get("record")]


def combined(out, doc: dict, registry, *, reader=None, **kw) -> dict:
    v = V.judge(out, doc, registry, reader=reader, **kw)
    if v["status"] == "INVALID" and (not v["tours"] or reader is None):               # refused before the tours were looked at
        return {"status": "INVALID", "verdict": v, "rescore": None, "differences": []}
    try:
        s = S.rescore(out, reader)
        d = compare(v, s)
    except Exception as e:  # noqa: BLE001
        s, d = None, [f"re-scorer failed: {type(e).__name__}: {e}"]
    return {"status": "INVALID" if v["status"] == "INVALID" else "DISAGREEMENT" if d else v["status"], "verdict": v, "rescore": s, "differences": d}
