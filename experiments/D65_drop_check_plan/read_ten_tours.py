"""D65: reads the forms of the release check on the ten aiming tours (P-260), by READING_RULE_TEN_TOURS.md and only after the aiming report is committed (UNSCORED; offline; no MuJoCo; 2026-12-26).

  python -B read_ten_tours.py sum                                                            checksum of this program and drop_rules.py
  python -B read_ten_tours.py read --run OUT/aim3 --git-dir REPO/.git --report COMMIT:PATH    prints JSON

``read`` opens nothing but REPORT.json before it has seen that this very report is committed, that it carries a word with open values, and that there is neither a STOP nor a NOT_COMPLETE. Only the main lines are opened, never a copy.
Exit codes: 0 read; 2 not to be read (word NOT TESTED); 7 a file is missing or cannot be read.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import drop_rules as D
import numpy as np

HERE = Path(__file__).resolve().parent
MANY = 0.01                                                                  # a chance above 1 per cent
WAYS = {"way 3, one more look": {"flat": 2}, "way 4, ask the fingers": {"fingers": True}}
OPEN = ("LESS TWIST IN NEW TOURS", "DOES NOT HELP", "NOT DECIDED", "NOT DECIDED: too few large turns", "NOT DECIDED: too few pairs")


def checksum() -> str:
    return hashlib.sha256(b"".join(hashlib.sha256((HERE / f).read_bytes().replace(b"\r\n", b"\n")).digest() for f in ("read_ten_tours.py", "drop_rules.py"))).hexdigest()[:16]


def may_be_read(run: Path, stored: bytes | None) -> str | None:
    """None, or why nothing is opened. ``stored``: the report as it lies in the repository."""
    if (run / "STOP").exists() or (run / "NOT_COMPLETE").exists():
        return "the aiming test ended with STOP or not complete: its values stay closed"
    if not (run / "REPORT.json").is_file():
        return "there is no aiming report"
    mine = (run / "REPORT.json").read_bytes().replace(b"\r\n", b"\n")
    if stored is None or stored.replace(b"\r\n", b"\n") != mine:
        return "this aiming report is not committed"
    if json.loads(mine).get("word") not in OPEN:
        return "the aiming report has no word with open values"
    return None


def one_tour(folder: Path) -> list:
    """All releases of arm A to arm B that the main line made."""
    rec = json.loads((folder / "SEALED_tour.json").read_bytes())
    with np.load(folder / "SEALED_tour.trace.npz") as z:
        tr = z["tr"]
    with np.load(folder / "SEALED_tour.signals.npz") as z:
        s = {k: z[k] for k in z.files if k == "tare" or k.startswith(("H0|t", "H4_"))}
    return releases_of(rec, tr, s, folder.name)


def releases_of(rec: dict, tr: np.ndarray, s: dict, name: str) -> list:
    at = lambda t: np.clip(np.searchsorted(tr[:, 0], np.asarray(t) - 1e-6), 0, len(tr) - 1)  # noqa: E731
    zero, end, names, out = tr[at(s["H0|t"][-60:]), 16].mean(), rec["phase_end_core_pose"], list(rec["phases"]), []
    for ph in [p for p in names if re.fullmatch(r"H4_\d+", p)]:
        i, t = names.index(ph), s[f"{ph}|t"]
        apart = np.flatnonzero(s[f"{ph}|apA"] > (58.5 if s[f"{ph}|padA_z"][0] > 0.7 else 57.0))
        after = end[names[i + 1]]["t"] if i + 1 < len(names) else end[ph]["t"]
        rows = tr[(tr[:, 0] > end[names[i - 1]]["t"] + 1e-9) & (tr[:, 0] <= after + 1e-9)]
        out.append({"tour": name, "k": int(ph[3:]), "t": t, "load": tr[at(t), 16] - zero, "noisy": s[f"{ph}|f"][:, 2] - s["tare"][2], "apB": s[f"{ph}|apB"], "start": int(apart[0]) if len(apart) else None, "held": bool(len(rows) and (rows[:, 5:7] > 0).all())})
    return out


def decision(r: dict, flat=1, fingers=False) -> tuple:
    """("ok" or "stop", number of the look) on the recorded, noisy signal."""
    seen, ws = 0, D.windows(r)
    for i, (a, b) in enumerate(ws):
        y, x = r["noisy"][a:b], r["t"][a:b] - r["t"][a:b].mean()
        m, slope = y.mean(), (x * y).sum() / (x * x).sum()
        if m >= D.LOW:
            return "ok", i + 1
        again = m < -D.LOW or slope > D.SLOPE or (fingers and D.BAND[0] <= r["apB"][b] <= D.BAND[1])
        seen += not again
        if not again and seen >= flat:
            return "stop", i + 1
    return "stop", len(ws)


def read(R: list) -> dict:
    """The words, from the releases alone."""
    chance = lambda r, **form: float((D.W * D.false_stop(r, **form)).sum())  # noqa: E731
    name = lambda r: f"{r['tour']} handoff {r['k']}"  # noqa: E731
    judged, silent = [r for r in R if r["start"] is not None], [name(r) for r in R if r["start"] is None]
    held, lost = [r for r in judged if r["held"]], [r for r in judged if not r["held"]]
    now = {name(r): chance(r) for r in held}
    hard = [k for k, v in now.items() if v > MANY]
    out = {"releases": len(R), "releases without a decision": silent, "held": len(held), "not shown as held": [name(r) for r in lost], "present rule, only reported": {"releases with a chance above 1 per cent": {k: round(now[k], 4) for k in hard}, "low at the first look": sum(bool(r["load"][slice(*D.windows(r)[0])].mean() < 0.216) for r in held if D.windows(r))}, "ways": {}}
    for way, form in WAYS.items():
        bad = {name(r): round(c, 4) for r in held if (c := chance(r, **form)) > MANY}
        late = []
        for r in lost:
            (a, i), (b, j) = decision(r), decision(r, **form)
            if a == "stop" and (b == "ok" or j > i):
                late.append(name(r))
        out["ways"][way] = {"word": "DOES NOT HOLD" if bad or late else "HOLDS ON THESE TOURS" if hard else "NOT TESTED", "releases with a chance above 1 per cent": bad, "a cube not shown as held and reported later or not at all": late}
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["sum", "read"])
    ap.add_argument("--run", type=Path)
    ap.add_argument("--git-dir", type=Path)
    ap.add_argument("--report")
    a = ap.parse_args()
    if a.what == "sum":
        print(checksum())
        return 0
    c = subprocess.run(["git", "--no-optional-locks", f"--git-dir={a.git_dir}", "show", a.report], capture_output=True, stdin=subprocess.DEVNULL)
    why = may_be_read(a.run, c.stdout if c.returncode == 0 else None)
    head = {"rule": "READING_RULE_TEN_TOURS.md", "program": checksum(), "unscored": True, "always_with_it": "These tours are aimed and picked for half turns. No rate for the scored run follows."}
    if why:
        print(json.dumps({**head, "word for every way": "NOT TESTED", "why": why}, indent=1))
        return 2
    try:
        folders = sorted(p for p in a.run.iterdir() if re.fullmatch(r"d\d{6}", p.name) and (a.run / f"{p.name}.ok").is_file())
        told = int(re.search(r"of (\d+) whole tours", json.loads((a.run / "REPORT.json").read_bytes())["whole tours"])[1])
        if len(folders) != told:
            raise ValueError("number of tours")
        res = read([r for f in folders for r in one_tour(f)])
        files = {f"{p.name}/{n}": hashlib.sha256((p / n).read_bytes()).hexdigest() for p in folders for n in ("SEALED_tour.json", "SEALED_tour.trace.npz", "SEALED_tour.signals.npz")}
    except Exception as e:  # noqa: BLE001
        print(f"cannot be read: {type(e).__name__}", file=sys.stderr)
        return 7
    print(json.dumps({**head, "aiming_report": a.report, "tours": len(folders), **res, "files": files}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
