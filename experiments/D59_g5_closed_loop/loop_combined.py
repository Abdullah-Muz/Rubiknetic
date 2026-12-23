"""D59 W-12: verdict and re-scorer side by side (DEVELOPMENT; UNSCORED; 2026-12-22). The only place where the two meet.

An INVALID verdict stands. Any difference in a tour's class, injection, number of wrong readings, planning result, or in a line that both
judge (H1, H4, H8, H9, record, void) gives DISAGREEMENT, which is no pass. H5 is judged by the verdict only.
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
                           ("record", not a["record"], b["record_ok"])):
            if x != y:
                out.append(f"{i}: {name}: {x} / {y}")
    for k in ("H1", "H4", "H8", "H9", "record", "void"):
        if v["lines"].get(k) != s["lines"].get(k):
            out.append(f"line {k}: {v['lines'].get(k)} / {s['lines'].get(k)}")
    return out


def combined(out, doc: dict, registry, **kw) -> dict:
    v = V.judge(out, doc, registry, **kw)
    if v["status"] == "INVALID":
        return {"status": "INVALID", "verdict": v, "rescore": None, "differences": []}
    try:
        s = S.rescore(out)
    except Exception as e:  # noqa: BLE001
        return {"status": "DISAGREEMENT", "verdict": v, "rescore": None, "differences": [f"re-scorer failed: {type(e).__name__}: {e}"]}
    d = compare(v, s) + [f"{i}: refused by the re-scorer (hidden turns in the runtime part, or another fault than registered)"
                         for i in s.get("refused", [])]
    return {"status": "DISAGREEMENT" if d else v["status"], "verdict": v, "rescore": s, "differences": d}
