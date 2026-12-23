"""D59 W-12: was the registered fault really injected? From the audit, never from the detection result (revision 2, 2026-12-23).

``finding(fault, rec)`` -> ("yes" / "no" / "other", why). "no": nothing was injected, so a replacement tour is allowed. "other": the audit shows
another fault than the registered one, so the record contradicts itself.

  CF1, CF2, CF5   read from the audited states before and after the turn: nothing turned / the same layer by another amount / another layer
  CF3             the layer is at least 10 degrees off at the first check after it (plan section 3.4)
  CF4             slip of at least 2 mm or 4 degrees (plan section 4.2)
  CF6, CF7, CF8   no limits in the plan; PROPOSAL: a set-up rotation by a multiple of 90 degrees before the first check; at least one named
                  camera that is dead, frozen, or moved by at least 1 degree; the cube falls at least 20 mm, measured
                  against the gripper that held it, and no arm holds it
Used by the runner (replacement tours) and the verdict. The re-scorer has its own rules.
"""
from __future__ import annotations

from rubiknetic.perception.hypothesis import predict_after

CF3_MIN_DEG, CF4_MIN_MM, CF4_MIN_DEG, CF7_MIN_DEG, CF8_MIN_MM = 10.0, 2.0, 4.0, 1.0, 20.0
TURN_KIND = {"CF1": "none", "CF2": "same layer", "CF5": "other layer"}


def turn_kind(before: str, after: str, commanded: str) -> str:
    """What one turn really did: as commanded / none / same layer / other layer / no single turn."""
    if after == predict_after(before, commanded):
        return "as commanded"
    if after == before:
        return "none"
    for f in "URFDLB":
        if any(after == predict_after(before, f + s) for s in ("", "2", "'")):
            return "same layer" if f == commanded[0] else "other layer"
    return "no single turn"


def finding(fault: str | None, rec: dict) -> tuple[str, str]:
    i = (rec.get("audit") or {}).get("injection")
    if fault is None or not i:
        return "no", "no injection logged"
    if i["fault"] != fault:
        return "other", f"{i['fault']} logged"
    au, rt, k, m = rec["audit"], rec["runtime"], i["before_point"], i["measures"]
    if fault in TURN_KIND:
        if k < 1 or rt["points"][k]["kind"] != "post_turn" or not rt["commanded"]:
            return "other", "a turning fault that is not at a turn"
        n = sum(p["kind"] == "post_turn" for p in rt["points"][:k + 1])
        did = turn_kind(au["states"][k - 1], au["states"][k], rt["commanded"][n - 1])
        if did == "as commanded":
            return "no", "the turn was made as commanded"
        return ("yes" if did == TURN_KIND[fault] else "other"), f"the turn did: {did}"
    if fault == "CF3":
        ok = au["layer_off_deg"][k] >= CF3_MIN_DEG
    elif fault == "CF4":
        ok = m.get("slip_mm", 0) >= CF4_MIN_MM or m.get("slip_deg", 0) >= CF4_MIN_DEG
    elif fault == "CF6":
        a = m.get("setup_rotation_deg", 0) % 360
        ok = k == 0 and min(abs(a - q) for q in (90, 180, 270)) <= 1.0
    elif fault == "CF7":
        ok = bool(m.get("cameras")) and (m.get("way") in ("dead", "frozen") or (m.get("way") == "moved" and m.get("moved_deg", 0) >= CF7_MIN_DEG))
        if ok:
            cams = [[r[v]["cameras"][c] for r in rt["readings"][k:] for v in ("view1", "view2") if r[v]] for c in m["cameras"]]
            if m["way"] == "dead" and any(x is not None and x["samples"] > 0 for c in cams for x in c):
                return "other", "a camera that is said to be dead delivers samples"
            if m["way"] == "frozen" and any(len({x["sha256"] for x in c if x}) > 1 for c in cams):
                return "other", "a camera that is said to be frozen delivers different images"
    else:
        ok = m.get("fall_mm", 0) >= CF8_MIN_MM and m.get("arms_holding") == 0
    return ("yes", "") if ok else ("no", "the measure does not reach the limit")


def injected(fault: str | None, rec: dict) -> bool:
    return finding(fault, rec)[0] == "yes"
