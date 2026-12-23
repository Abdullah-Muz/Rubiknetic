"""D59 W-12: is a tour's record complete, and did the monitor keep its rules? (verdict side; revision 3, 2026-12-23)

``audit(rec, stale)`` returns two lists.

record   the record is incomplete or claims what it cannot show. The run is INVALID, and no re-run cures it:
  check points  exactly those that the plan's steps need, in order, up to the last one; the last one is the final check, or the stop
  images        each used image (accepted samples > 0) occurs once in the tour. A camera frozen by an injected CF7, or one whose clean frame is an
                old one (``stale``, from ``reread``), is not live
  KNOWN         passes ``reading_log.gate`` with the live cameras: at most 14 gaps, at least 2 live cameras
  evidence      CONFIRM: a live camera; no confident letter against the expected state; at least 2 against every other outcome
                (``post_turn_test``: 18 other single turns), or a KNOWN reading equal to the expected state. ABSTAIN: no confident letter
                against the expected state
  slip          asked for at every check point where the plan needs it (``loop_records.slip_needed``)
monitor  the robot broke a rule. The line ``monitor`` FAILS:
  D54 M4: no turn unless a CONFIRM came after the last turn. M1 / M2: a CONTRADICT is followed by CONFIRM or a stop; at a pre-turn or
  final point it stops at once. A SLIP is followed by a stop at the next point, or stops at once. An ``extra`` point comes only directly after a
  slip flag. CONFIRMED needs a CONFIRM after the last turn and a live camera at the final check

``slip_unmeasured``: needed slip checks without a measurement (UNKNOWN). Such a clean tour does not count as completed (PROPOSAL).
"""
from __future__ import annotations

from rubiknetic.perception.hypothesis import hypothesis_predictions

import loop_records as LR
import reading_log as RL

MIN_SUPPORT = 2


def supported(letters: str, expected: str, base: str) -> bool:
    """The confident letters pick ``expected`` out of all outcomes of one turn (or none) from ``base``."""
    if any(c != "?" and c != e for c, e in zip(letters, expected)):
        return False
    return all(sum(c != "?" and s != e for c, s, e in zip(letters, other, expected)) >= MIN_SUPPORT
               for other, _ in hypothesis_predictions(base) if other != expected)


def _frozen(rec: dict) -> tuple[set, int]:
    i = rec["audit"]["injection"]
    if i and i["fault"] == "CF7" and i["measures"].get("way") == "frozen":
        return set(i["measures"].get("cameras") or []), i["before_point"]
    return set(), 0


def live_cameras(rec: dict, stale=None) -> tuple[list[dict], list[str]]:
    """Per check point {view: number of live cameras}, and the problems with images used twice."""
    seen, out, probs = set(), [], []
    frozen, k0 = _frozen(rec)
    for k, d in enumerate(rec["runtime"]["readings"]):
        n = {}
        for v in ("view1", "view2"):
            n[v] = 0
            for cam, sha in (RL.live(d[v]) if d[v] else {}).items():
                if (cam in frozen and k >= k0) or (stale and k < len(stale) and (int(v[-1]), cam) in stale[k]):
                    continue
                if sha in seen:
                    probs.append(f"point {k}: {cam} shows an image that was already used")
                    continue
                seen.add(sha)
                n[v] += 1
        n["fused"] = min(n["view1"] + n["view2"], len(RL.CAMERAS))
        out.append(n)
    return out, probs


def audit(rec: dict, stale=None) -> tuple[list[str], list[str]]:
    rt = rec["runtime"]
    pts, end = rt["points"], rt["end"]
    plan = (rt["plan"] or {}).get("plan")
    need = LR.required_points(plan["steps"] if plan else None)
    main = [(p["kind"], p["step"]) for p in pts if p["kind"] != "extra"]
    out = []
    if main != need[:len(main)]:
        k = next((i for i, (a, b) in enumerate(zip(main, need)) if a != b), len(need))
        out.append(f"a needed check point is missing or out of order (check {k})")
    if end["how"] == "PLAN_END" and len(main) != len(need):
        out.append("the tour ended with needed check points missing")
    if len(rt["commanded"]) != sum(p["kind"] == "post_turn" for p in pts):
        out.append("commanded turns and checks after turns differ in number")
    if any(p["decision"] == LR.SAFE_STOP for p in pts[:-1]):
        out.append("check points after a stop of the monitor")
    if rt["robot_stop"] is not None and rt["robot_stop"]["before_point"] != len(pts) - 1:
        out.append("after a stop by the robot signals there must be exactly one more check point")
    n, probs = live_cameras(rec, stale)
    out += probs
    for k, (d, p, slip) in enumerate(zip(rt["readings"], pts, LR.slip_needed(rt))):
        for v in RL.VIEWS:
            if d[v] is not None and d[v]["label"] == RL.KNOWN and RL.gate(d[v], n[k][v]).status != RL.KNOWN:
                out.append(f"point {k}: {v} is KNOWN without the evidence for it")
        if p["evidence"] == LR.CONFIRM and not _confirm_ok(rt, k, n):
            out.append(f"point {k}: CONFIRM without the evidence for it")
        if p["evidence"] == LR.ABSTAIN and p["expected"] is not None and _against(d, p["expected"]):
            out.append(f"point {k}: ABSTAIN, but confident letters speak against the expected state")
        if slip and p["slip"] is None:
            out.append(f"point {k}: slip was not measured where the plan needs it")
    return out, _monitor_rules(rt, n)


def slip_unmeasured(rt: dict) -> list[int]:
    return [k for k, (p, need) in enumerate(zip(rt["points"], LR.slip_needed(rt))) if need and p["slip"] not in ("OK", "SLIP")]


def _against(d: dict, expected: str) -> bool:
    v = d["fused"] if d["fused"] is not None else d["view1"]
    return any(c != "?" and c != e for c, e in zip(v["confident"], expected))


def _confirm_ok(rt: dict, k: int, n: list[dict]) -> bool:
    p, d = rt["points"][k], rt["readings"][k]
    v = "fused" if d["fused"] is not None else "view1"
    if p["expected"] is None or n[k][v] < 1:
        return False
    if d[v]["label"] == RL.KNOWN and d[v]["state"] == p["expected"]:
        return True
    base = rt["points"][k - 1]["expected"] if p["kind"] == "post_turn" else p["expected"]
    return base is not None and supported(d[v]["confident"], p["expected"], base)


def _monitor_rules(rt: dict, n: list[dict]) -> list[str]:
    out, confirmed, contradicted, flagged = [], False, False, False
    pts = rt["points"]
    for k, p in enumerate(pts):
        if p["kind"] == "extra" and not flagged:
            out.append(f"point {k}: an extra check point without a slip flag before it")
        stop, ev, kind = p["decision"] == LR.SAFE_STOP, p["evidence"], p["kind"]
        if kind == "post_turn":
            confirmed = False
        confirmed = confirmed or ev == LR.CONFIRM
        if flagged and not stop:
            out.append(f"point {k}: a slip flag did not end the tour")
        if contradicted and not stop and ev != LR.CONFIRM:
            out.append(f"point {k}: a contradiction was not settled")
        contradicted = ev == LR.CONTRADICT
        if kind in ("pre_turn", "final") and not stop and ev == LR.CONTRADICT:
            out.append(f"point {k}: a contradiction before a turn or at the end did not stop the tour")
        if kind == "pre_turn" and not stop and not confirmed:
            out.append(f"point {k}: a turn on a belief that was not confirmed")
        flagged = p["slip"] == "SLIP"
        if kind == "final" and flagged and not stop:
            out.append(f"point {k}: a slip flag at the last check did not end the tour")
    if rt["end"]["final_label"] == "CONFIRMED" and not (rt["end"]["how"] == "PLAN_END" and pts[-1]["kind"] == "final" and confirmed
                                                        and max(n[-1].values()) >= 1):
        out.append("CONFIRMED without a confirming check after the last turn, or without a live camera at the final check")
    return out
