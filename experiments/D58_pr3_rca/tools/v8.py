"""D58: ruling V8 (experiments/D58_pr3_rca/PR3_CRASH_EXCEPTION_BEFORE_READING.md, item 2), the one implementation.

WRITTEN 2026-12-23 AFTER PR3's START 2 WAS KILLED (00:57:19Z) AND BEFORE ANY PR3 RECORD WAS OPENED; PROPOSAL until the
independent review of this change. It loosens a rule after launch (V2) for this one event only, as the user decided
before any result was seen.

Used by this project's own reading layer only (tools/post_pr3_lib.py `reading`, and fill_brief.py's own reading,
which must agree with it); the committed D36 report is never changed and its FAIL of the kill-and-resume check is
shown beside the waiver in every output.

Exactly two items of the D36 kill-and-resume check (round2.py) may be waived, and only when ALL of these hold
(`assess`), read from the D36 report alone (sections b_kill_resume and h_round2):
  W1  the check's overall state is FAIL, the two items WAIVED are its only FAIL items and every other item is PASS
      (none PENDING);
  W2  the start logs are exactly start1.log, start2.log, start3.log, and STARTS.txt has exactly the starts 1, 2, 3
      (exactly one further start, k = 3; a start 4 or any other start ends V8);
  W3  start 2 exited with 3 and an INTERRUPTED line of start2.log names BrokenProcessPool;
  W4  start 1 exited with 3 (the planned stop) and start 3 exited with 0 (INFERENCE: the role of "start 2 ended with
      exit 0" passes to the one resume V8 allows);
  W5  every other item of the reading passes (the caller computes it: COMPLETE, smoke verdict PASS, every tour passes,
      counts, D8 PASS, and nothing that makes the reading UNDECIDABLE);
  W6  the cause file (CAUSE, fixed path in the repository, outside pilot_r2/ and pilot_r3/) exists, is V8's, names its
      evidence, and has status "external confirmed".
Decisions: WAIVED (all hold: the reading may be PASS); CAUSE_NOT_CONFIRMED (W1-W5 hold, W6 does not: status
"unconfirmed", no file or an unusable file; the reading is UNDECIDABLE with "V8: cause not confirmed", never PASS);
INTERNAL_V2 (W1-W5 hold, the file's status is "internal": V8 lapses, V2 applies, FAIL); NOT_APPLICABLE (W1-W5 do not
all hold: V2 applies as before, so the kill-and-resume FAIL fails PR3; a failing tour fails PR3 whatever V8 says, V7).

Cause file (JSON): {"ruling": "V8", "event": "<text naming PR3 start 2, 2026-12-23T00:57:19Z>", "status":
"external confirmed" | "unconfirmed" | "internal", "evidence": ["<source and what it shows>", ...] (non-empty for
"external confirmed" and "internal"), "written_utc": "<time>"}.
"""
from __future__ import annotations

import json
from pathlib import Path

WAIVED = ("one scripted resume only (no start k >= 3)", "start 2 ended with exit 0")
CAUSE_REL = "experiments/D58_pr3_rca/PR3_V8_CAUSE.json"       # committed with the V8 row, after PR3 has ended
STATUSES = ("external confirmed", "unconfirmed", "internal")
EVENT_WORDS = ("start 2", "2026-12-23")
D36_FAIL_NOTE = ("the D36 report's own kill-and-resume check stays FAIL (round2.py, unchanged): "
                 "items waived by V8 only in this reading layer")


def load_cause(path) -> tuple[dict | None, str]:
    """(cause dict, '') if the file is usable, else (None, reason). Never raises."""
    if path is None:
        return None, "no cause file given"
    p = Path(path)
    if "pilot_r2" in p.parts or "pilot_r3" in p.parts:
        return None, f"{p} lies under pilot_r2/ or pilot_r3/"
    if not p.is_file():
        return None, f"no cause file ({p})"
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return None, f"{p} is not readable JSON ({e})"
    if not isinstance(d, dict) or d.get("ruling") != "V8":
        return None, f"{p} is not a V8 cause file (ruling {d.get('ruling') if isinstance(d, dict) else None!r})"
    if d.get("status") not in STATUSES:
        return None, f"{p}: status {d.get('status')!r} is not one of {list(STATUSES)}"
    ev = str(d.get("event") or "")
    if not all(w in ev for w in EVENT_WORDS):
        return None, f"{p}: event {ev!r} does not name {list(EVENT_WORDS)}"
    evid = d.get("evidence")
    if d["status"] != "unconfirmed" and not (isinstance(evid, list) and evid
                                             and all(isinstance(x, str) and x.strip() for x in evid)):
        return None, f"{p}: status {d['status']!r} without named evidence (a non-empty list of texts)"
    return d, ""


def _file(files, name):
    return next((f for f in files if isinstance(f, dict) and f.get("file") == name), None)


def pattern(report: dict) -> list[str]:
    """W1-W4 from the report; returns the conditions that do NOT hold (empty: the pattern holds)."""
    bad = []
    kr = ((report.get("h_round2") or {}).get("kill_resume_check") or {})
    checks = [c for c in kr.get("checks") or [] if isinstance(c, dict)]
    if kr.get("overall") != "FAIL":
        bad.append(f"W1: the kill-and-resume check is {kr.get('overall')!r}, not FAIL")
    fails = sorted(c.get("check") for c in checks if c.get("state") == "FAIL")
    if fails != sorted(WAIVED):
        bad.append(f"W1: the FAIL items are {fails}, not exactly the two waived items")
    other = [f"{c.get('check')}: {c.get('state')}" for c in checks if c.get("check") not in WAIVED
             and c.get("state") != "PASS"]
    if other:
        bad.append(f"W1: other kill-and-resume items are not PASS: {other}")
    b = report.get("b_kill_resume") or {}
    files = (b.get("logs") or {}).get("files") or []
    names = [f.get("file") for f in files if isinstance(f, dict)]
    if sorted(names) != ["start1.log", "start2.log", "start3.log"]:
        bad.append(f"W2: the start logs are {names}, not exactly start1.log, start2.log, start3.log")
    ks = sorted(s.get("k") for s in b.get("starts") or [] if isinstance(s, dict))
    if ks != [1, 2, 3]:
        bad.append(f"W2: STARTS.txt has the starts {ks}, not exactly 1, 2, 3")
    f1, f2, f3 = (_file(files, f"start{k}.log") for k in (1, 2, 3))
    if not f2 or f2.get("exit") != 3:
        bad.append(f"W3: start 2 exit {f2.get('exit') if f2 else None!r}, not 3")
    if not f2 or not any("BrokenProcessPool" in str(x) for x in f2.get("interrupted") or []):
        bad.append("W3: no INTERRUPTED line of start2.log names BrokenProcessPool")
    if not f1 or f1.get("exit") != 3:
        bad.append(f"W4: start 1 exit {f1.get('exit') if f1 else None!r}, not 3 (the planned stop)")
    if not f3 or f3.get("exit") != 0:
        bad.append(f"W4: start 3 exit {f3.get('exit') if f3 else None!r}, not 0")
    return bad


def assess(report: dict, cause_path, others_pass: bool) -> dict:
    """The V8 decision for a COMPLETE run whose kill-and-resume check is FAIL (see the module text)."""
    bad = pattern(report)
    if not others_pass:
        bad.append("W5: another item of the reading does not pass (a failing tour fails PR3 whatever V8 says, V7)")
    cause, why_c = load_cause(cause_path)
    out = {"ruling": "V8 (PR3_CRASH_EXCEPTION_BEFORE_READING.md item 2)", "waivable_items": list(WAIVED),
           "pattern_fails": bad, "cause_file": None if cause_path is None else str(cause_path),
           "cause_status": cause.get("status") if cause else None, "cause_problem": why_c or None,
           "cause_evidence": cause.get("evidence") if cause else None,
           "d36_kill_resume_overall": ((report.get("h_round2") or {}).get("kill_resume_check") or {}).get("overall"),
           "d36_note": D36_FAIL_NOTE}
    if bad:
        out.update(decision="NOT_APPLICABLE", waived=[],
                   text="V8 does not apply (" + "; ".join(bad) + "); V2: the kill-and-resume FAIL stands")
    elif cause is None or cause["status"] == "unconfirmed":
        out.update(decision="CAUSE_NOT_CONFIRMED", waived=[],
                   text="V8: cause not confirmed (" + (why_c or "status 'unconfirmed'") + "); never PASS")
    elif cause["status"] == "internal":
        out.update(decision="INTERNAL_V2", waived=[],
                   text="V8 lapses: the cause file names an internal cause (V8 item 4); V2 applies, the "
                        "kill-and-resume FAIL stands")
    else:
        out.update(decision="WAIVED", waived=list(WAIVED),
                   text="V8: the two items " + "; ".join(f"'{w}'" for w in WAIVED) + " are waived (cause external, "
                        "confirmed: " + "; ".join(cause["evidence"]) + "); every other item passes. " + D36_FAIL_NOTE)
    return out
