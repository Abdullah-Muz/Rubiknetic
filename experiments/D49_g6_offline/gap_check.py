"""Real gaps along every arm path of compiled plans, beside the planner's own limits (P-239). One command for G6's long plans and G4's scored plans (UNSCORED; PROPOSAL; 2026-12-24).

  python -B gap_check.py --code CHECKOUT --out NEW_FILE.json PLAN.json [PLAN.json ...]          CHECKOUT: has the robot model and G4's files; only read

It measures nothing in a way of its own: the measuring program is D62's ``clearance_remeasure.py`` and the limits are those of its report, both byte for byte as at 228aa114 and compared with their hashes
before use. Static geometry only: positions and distances, any ``mj_step`` raises an error.

First the check of the check, once per command. Then for every plan one word:
  TOUCHES        a path has a real gap of 0 or less
  NOT_MEASURED   something could not be measured, or was measured on another model than the one the plan was compiled with. **Never "ok".**
  BELOW          a real gap below the planner's own limit: 15 mm transits (10 mm of an arm to itself), 10 mm carries, the stand included; see ``clearance_report.limit``
  OK             every path measured, nothing below a limit
Judged is the grip depth that is flown (``--hold c1``, one layer); what lies below a limit at the other depth only is listed, not judged. Paths that the compiler does not look at have the limit "no contact".

Exit code, the worst first: 2 touches, 3 not measured, 1 below a limit, 0 all ok; 4 refused, nothing measured.
**What a result means for a plan is not decided here:** GAP_RULE_PROPOSAL_2026-12-24.md.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import re
import resource
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
D62 = HERE.parent / "D62_g4_repairs"
TOOLS = {"clearance_remeasure": "e1d1da4d42f648db79c2e1a443663565f2de9adbe40049441bd03d49c29b67fd", "clearance_report": "be5e8fde425b115af624cb0cacc67071f7c33c0697bcf37bf4f8cddd80b930e5"}
MIN_MB, MOST_MB = 5000, 1500
STORED_TOL_MM = 0.01                    # the compiler's own values, worked out again, against those in the plan (228aa114: 0.0005 mm at most)
OK, BELOW, TOUCHES, NOT_MEASURED = "OK", "BELOW", "TOUCHES", "NOT_MEASURED"
CODE = {OK: 0, BELOW: 1, TOUCHES: 2, NOT_MEASURED: 3}
WORST = (TOUCHES, NOT_MEASURED, BELOW, OK)
REFUSED = 4
COARSE = "carry, only the compiler's 37 points"
DEPTHS = ("c1", "straddle")


def tool(name: str):
    """D62's program, unchanged, or an error."""
    f = D62 / f"{name}.py"
    if hashlib.sha256(f.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != TOOLS[name]:
        raise RuntimeError(f"{f.name} is not the version of 228aa114")
    spec = importlib.util.spec_from_file_location(name, f)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---- judging: no MuJoCo ------------------------------------------------------------------------------------------------------------------------------------
def expected(op: dict) -> list[tuple]:
    """(path, depth) of every row that the measuring program must give for this operation."""
    if op["op"] == "a_receive":
        return [(p, k) for k in DEPTHS for p in ("transit", "A leaves its old grasp", "A goes to its new grasp")]
    if op["op"] == "carry":
        return [(p, k) for k in DEPTHS for p in ("carry", COARSE)]
    if op["op"] == "b_receive":
        return [("B's line to its grasp", k) for k in DEPTHS]
    way = ("B's line to the turn",) if op["side"] == "+x" else ("B leaves its pre-grasp", "B's way to the turn", "B goes in", "B's last 40 mm to the turn")
    return [(p, None) for p in (*way, "turn")]


def stored_differences(rows: list, block: tuple) -> list[float]:
    """Millimetres between the compiler's values worked out again and those that the plan holds; as in ``clearance_report.main``."""
    out, both = [], {}
    for r in rows:
        if r["path"] in ("transit", COARSE):                 # stored as the smaller value of both depths
            both.setdefault(r["op"], []).append(r)
        elif r["path"] != "carry":
            out += [abs(r["believed_mm"][c] - 1e3 * r["stored"][c]) for c in block if (r.get("stored") or {}).get(c) is not None]
    return out + [abs(min(x["believed_mm"][c] for x in L) - 1e3 * L[0]["stored"][c]) for L in both.values() for c in block]


def judge(ops: list, rows: list, hold: str, report) -> dict:
    """``rows``: as the measuring program gives them, each with the number of its operation."""
    why, below, touches, other, least = [], [], [], [], None
    for i, op in enumerate(ops):
        have = [(r["path"], r.get("hold")) for r in rows if r["op"] == i]
        why += [f"operation {i} ({op['op']}): {p}{f', {k}' if k else ''} is missing" for p, k in expected(op) if (p, k) not in have]
        if len(have) != len(set(have)):
            why.append(f"operation {i}: a path twice")
    good = []
    for r in rows:
        if r.get("no_ik"):
            why.append(f"operation {r['op']}: {r['path']}: no joints found")
        elif any(not isinstance(v, (int, float)) or not math.isfinite(v) for which in ("believed_mm", "real_mm") for v in (r[which].get(c) for c in (*report.BLOCK, "robot_stand"))):
            why.append(f"operation {r['op']}: {r['path']}: a value is no number")
        else:
            good.append(r)
    for r in good:
        if r["path"] == COARSE:
            continue
        flown = r.get("hold") in (None, hold)
        for c in (*report.BLOCK, *(("robot_stand",) if r["path"] == "carry" else ())):
            v, lim = r["real_mm"][c], report.limit(r["path"], c)
            x = {"operation": r["op"], "path": r["path"], "depth": r.get("hold"), "class": c, "real_mm": v, "believed_mm": r["believed_mm"][c], "limit_mm": lim, "parts": ((r.get("where") or {}).get(c) or {}).get("parts")}
            if flown and (least is None or v < least["real_mm"]):
                least = x
            if v <= 0 or v < lim:
                (other if not flown else touches if v <= 0 else below).append(x)
    try:
        d = stored_differences(good, report.BLOCK)
        if not d:
            why.append("nothing to compare with the compiler's own values")
        elif max(d) > STORED_TOL_MM:
            why.append(f"another model than the plan was compiled with: the compiler's own values differ by up to {max(d):.3f} mm")
    except (KeyError, TypeError) as e:
        d = []
        why.append(f"the plan does not hold the compiler's values ({type(e).__name__}: {e})")
    state = TOUCHES if touches else NOT_MEASURED if why else BELOW if below else OK
    return {"state": state, "touches": touches, "not_measured": why, "below": below, "other_depth": other, "least": least, "paths": sum(r["path"] != COARSE for r in good),
            "compared_with_the_plan": {"values": len(d), "largest_difference_mm": round(max(d), 6) if d else None}}


def plan_problems(p) -> list[str]:
    ops = p.get("ops") if isinstance(p, dict) else None
    if not isinstance(ops, list) or not ops:
        return ["no operations"]
    if p.get("fail") is not None:
        return ["the plan is not completely compiled"]
    odd = sorted({str(o.get("op") if isinstance(o, dict) else o)[:40] for o in ops if not isinstance(o, dict) or o.get("op") not in ("a_receive", "b_receive", "carry", "turn")})
    return [f"operations that cannot be measured: {odd}"] if odd else []


def test_problems(t: dict) -> list[str]:
    """The check of the check (``Measure.test``), against what 228aa114 found and what the shapes give by hand."""
    p, real = [], lambda k: t[k]["real"]  # noqa: E731
    try:
        if abs(real("pads of both arms on one face, 25 mm deep: 56.8 - 30 - 25 mm") - 1.95) > 0.02 or abs(real("the same, 30 mm deep: in each other") + 3.05) > 0.02:
            p.append("two pads do not have the gap that their sizes give")
        a, b = t["arm to table, from the mesh points and asked directly"]
        if abs(a - b) > 0.05:
            p.append("arm to table: the mesh's own points say something else")
        if any(abs(a - b) > 0.001 for a, b in t["with and without leaving pairs out by their spheres"].values()):
            p.append("leaving pairs out by their spheres changes a gap")
        n = t["random postures, class by class: collisions"]
        if n["only the contact list"] or not n["both see it"]:
            p.append("a collision that MuJoCo reports is not seen by the direct question")
    except (KeyError, TypeError, ValueError) as e:
        p.append(f"the check of the check is not complete ({type(e).__name__}: {e})")
    return p


def table(plans: dict) -> str:
    out = [f"{'plan':<28} {'result':<13} {'paths':>5} {'below':>5} {'least mm':>8}  where"]
    for name, r in plans.items():
        m = r.get("least") or {}
        out.append(f"{name[:28]:<28} {r['state']:<13} {r.get('paths', 0):>5} {len(r.get('below', [])):>5} {m.get('real_mm', float('nan')):>8.1f}  " + (
            f"operation {m['operation']}, {m['path']}, {m['class']}, {' - '.join(m['parts'] or [])}" if m else ""))
        out += [f"    {word}: operation {x['operation']}, {x['path']}, {x['class']}: real {x['real_mm']:.1f}, the compiler thought {x['believed_mm']:.1f}, limit {x['limit_mm']:g} ({' - '.join(x['parts'] or [])})"
                for word, L in (("TOUCHES", r.get("touches", [])), ("below", r.get("below", [])), ("other depth, not judged", r.get("other_depth", []))) for x in L]
        out += [f"    not measured: {w}" for w in r.get("not_measured", [])[:5]]
    return "\n".join(out)


def worst(plans: dict) -> str:
    states = {r["state"] for r in plans.values()}
    return next(s for s in WORST if s in states) if states else NOT_MEASURED


# ---- measuring ---------------------------------------------------------------------------------------------------------------------------------------------
def measure_plan(M, p: dict) -> list:
    """As ``clearance_remeasure.measure`` goes through one plan."""
    import numpy as np
    rows, q = [], np.array(M.c.sol["A"]["q"], float)
    for i, o in enumerate(p["ops"]):
        got, q = M.op(o, q)
        rows += [{"op": i, "kind": o["op"], "move": o.get("move"), "side": o.get("side"), **r} for r in got]
    return json.loads(json.dumps(rows))


def available_mb() -> int:
    return int(re.search(r"^MemAvailable:\s*([0-9]+)", Path("/proc/meminfo").read_text(), re.M).group(1)) // 1024


def check(files: list, hold: str, M, report, test: list[str], out: Path, head: dict) -> dict:
    """``M``: the measuring object, or None if ``test`` says that it cannot be trusted. The file is written again after every plan."""
    plans: dict = {}
    for f in files:
        t0, r, rows = time.monotonic(), None, []
        name = f.stem if f.stem not in plans else str(f)
        raw = b""
        try:
            raw = f.read_bytes()
            p = json.loads(raw)
            why = test or plan_problems(p)
            if not why:
                rows = measure_plan(M, p)
                r = judge(p["ops"], rows, hold, report)
        except Exception as e:  # noqa: BLE001  (whatever goes wrong: this plan was not measured)
            why = [f"{type(e).__name__}: {e}"[:300]]
        r = r or {"state": NOT_MEASURED, "not_measured": why}
        plans[name] = {"file": str(f), "sha256": hashlib.sha256(raw).hexdigest() if raw else None, **r, "seconds": round(time.monotonic() - t0, 1), "rows": rows}
        out.write_text(json.dumps({**head, "result": worst(plans), "complete": len(plans) == len(files), "peak_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024), "plans": plans}) + "\n",
                       encoding="utf-8", newline="\n")
        print(f"{name}: {r['state']} ({plans[name]['seconds']} s)", flush=True)
    return plans


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("plans", nargs="+", type=Path)
    ap.add_argument("--code", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--hold", choices=DEPTHS, default="c1")
    a = ap.parse_args(argv)
    try:
        measuring, report = tool("clearance_remeasure"), tool("clearance_report")
    except (OSError, RuntimeError) as e:
        print("REFUSED:", e)
        return REFUSED
    if a.out.exists() or available_mb() < MIN_MB:
        print("REFUSED:", f"{a.out} exists already" if a.out.exists() else f"less than {MIN_MB} MB available")
        return REFUSED
    try:
        M = measuring.Measure(a.code)
        test = M.test()
        why = [f"check of the check: {x}" for x in test_problems(test)]
    except Exception as e:  # noqa: BLE001
        M, test, why = None, {}, [f"the measuring program does not run: {type(e).__name__}: {e}"[:300]]
    head = {"what": "real gaps of compiled plans; static geometry, no step (UNSCORED)", "tools": TOOLS, "code": str(a.code), "hold": a.hold, "check_of_the_check": test}
    plans = check(a.plans, a.hold, M, report, why, a.out, head)
    print(table(plans))
    s, mb = worst(plans), resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    print(f"{s}: {sum(r['state'] == OK for r in plans.values())} of {len(plans)} plans ok; peak memory {mb:.0f} MB" + (f" (more than {MOST_MB})" if mb > MOST_MB else ""))
    return CODE[s]


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.exit(main())
