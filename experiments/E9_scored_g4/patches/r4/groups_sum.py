"""Counts of groups_r4.sh: passed, failed, skipped because they would simulate, skipped for any other reason (each named)."""
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

tot = {}
for f in sorted(Path(sys.argv[1]).glob("junit_*.xml")):
    g = re.match(r"junit_([A-Z0-9]+)", f.name).group(1)
    t = tot.setdefault(g, {"tests": 0, "passed": 0, "failed": [], "simulation": 0, "other skips": [], "files": 0})
    t["files"] += 1
    for c in ET.parse(f).getroot().iter("testcase"):
        name, s = f"{c.get('classname')}::{c.get('name')}", c.find("skipped")
        t["tests"] += 1
        if c.find("failure") is not None or c.find("error") is not None:
            t["failed"].append(name)
        elif s is None:
            t["passed"] += 1
        elif "REAL SIMULATION" in (s.get("message") or "") + (s.text or ""):
            t["simulation"] += 1
        else:
            t["other skips"].append(f"{name}: {(s.get('message') or '')[:150]}")
print("| Process | Tests | Passed | Would simulate, not run | Failed | Skipped for another reason |\n|---|---|---|---|---|---|")
for g, t in tot.items():
    print(f"| {g} | {t['tests']} | {t['passed']} | {t['simulation']} | {len(t['failed'])} | {len(t['other skips'])} |")
for g, t in tot.items():
    for k in ("failed", "other skips"):
        for x in t[k]:
            print(f"{g} {k}: {x}")
sys.exit(any(t["failed"] or t["other skips"] for t in tot.values()))
