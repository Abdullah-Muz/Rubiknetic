"""D59 W-12: was the registered fault really injected? From the audit measures, never from the detection result.

Plan section 3.4 and 4.2: CF3 counts only if the layer is at least 10 degrees off a quarter-turn position when the check is made; CF4
only with a slip of at least 2 mm or 4 degrees. Used by the runner (replacement tours) and by the verdict. The re-scorer has its own.
"""
from __future__ import annotations

CF3_MIN_DEG, CF4_MIN_MM, CF4_MIN_DEG = 10.0, 2.0, 4.0


def injected(fault: str | None, audit: dict | None) -> bool:
    i = (audit or {}).get("injection")
    if fault is None or not i or i.get("fault") != fault:
        return False
    m = i.get("measures") or {}
    if fault == "CF3":
        off = float(m.get("layer_off_deg", 0.0)) % 90.0
        return min(off, 90.0 - off) >= CF3_MIN_DEG
    if fault == "CF4":
        return float(m.get("slip_mm", 0.0)) >= CF4_MIN_MM or float(m.get("slip_deg", 0.0)) >= CF4_MIN_DEG
    return True
