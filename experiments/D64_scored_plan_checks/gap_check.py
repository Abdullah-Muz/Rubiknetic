"""D64: measures the real gaps along all arm paths of listed, compiled G4 plans (P-239). Static geometry: no simulation step, no render, no planning, no plan changed.

  python -B gap_check.py measure --code CODE --table TABLE.json --work FOLDER --out RESULT.json [--grip-depths both|trial] [--planner-view] [--no-aim] [--minutes M]
  python -B gap_check.py verify  --code CODE --table TABLE.json --result RESULT.json        does the result still belong to the plans and programs that lie there? (loads MuJoCo, measures nothing)
  python -B gap_check.py report  --result RESULT.json --out PAGE.md
  python -B gap_check.py confirm --code CODE --result RESULT.json --list LIST.json [--pin SUM]      does the result cover the finished trial list? (no MuJoCo, measures nothing)
  python -B gap_check.py pin                                                                        the checksum of the measuring programs, for the log (no MuJoCo)
CODE: the checkout with planner and plans. TABLE: the list written by ``plan_table.py``; it is checked first, and every difference is a refusal. The same ``measure`` command goes on after an interruption; finished plans lie in FOLDER.
--minutes: begins no further plan after M minutes. --planner-view: also asks the planner's own check at the same postures (slower; shows that the scene is the planner's).
--no-aim: every receive at the planned pose, as before P-277; only to compare with older results. ``confirm`` refuses such a result.
Exit codes: 0 measured, or in order (whatever the gaps are); 1 ``verify`` or ``confirm`` found something; 2 refused, no result written; 3 not finished, give the same command again.

The robot turns arm A's hand a little at the receive before a half turn (P-277). The gaps are measured at these TURNED targets and on every path after them, with the angles that the robot's own program works out from the plan, and with cube and arm B where
the robot then puts them (gap_measure.py). These are the places the robot is SENT to: what the arms miss them by is in no plan and is not measured. The result names the checksum of the registered numbers and every angle.

Three words, never mixed: "touches" = gap of 0 or less; "below the planner's limit" = no contact, but less than the limit that the planner itself uses on this path; "free" = neither (on many paths the planner has no limit).
A path that could not be measured is called "not measured". A turned target that arm A cannot reach within the robot's own tolerance is called "out of reach": there the tour would break off with an error; it is neither "touches" nor "not measured". Shown besides: gaps below 5 mm without contact, at the grip depth of the trial. B's open fingertip beside the cube after a turn is the same in every plan; it is named once, as long as it has 2.2 mm.
``confirm``: every plan that a trial uses is in the result with the same checksum, measured at the trial's grip depth, and touches nowhere; the planner's files are the measured ones (the scene and the robot's shapes are compared by ``verify``, which needs them); the angles of the result are the ones that a second program (``experiments/E9_scored_g4/aim_check.py``, the judge's) works out from the plan, and no path is missing that the plan's operations must have, at an aimed receive also with the turned hand; every number is finite; every draw listed as "path_touches" is in the result and touches; no other plan touches. It says so or names the exceptions; it changes no list. The program judges no plan: what happens with a plan that touches or lies below a limit is decided by the user (README.md).
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import platform
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import gap_measure as G  # noqa: E402
import plan_table as T  # noqa: E402

KIND = "G4 gap check, version 2"                                               # 2: turned targets (P-277), cube and arm B beside the plan after them
OLD_KIND = "G4 gap check, version 1"                                           # can still be read for a page; ``confirm`` refuses it, because it knows no angle
TOOL = ("gap_check.py", "gap_measure.py", "plan_table.py")
NEAR_MM, OPEN_HAND_MM = 5.0, 2.2                                                # shown besides the three words; the same in every plan (README.md, section 6)
TOUCH, BELOW, FREE, NOT, OUT = "touches", "below the planner's limit", "free", "not measured", "out of reach"
WORDS = (TOUCH, BELOW, FREE, NOT, OUT)
AIM_CHECK = HERE.parents[1] / "experiments/E9_scored_g4/aim_check.py"
Refused = T.Refused


def judges_angles():
    """The judge's own reckoning of the angles (standard library only; reads the plan and the registered numbers)."""
    spec = importlib.util.spec_from_file_location("d64_aim_check", AIM_CHECK)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def canonical(x) -> bytes:
    return json.dumps(x, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()             # a value that is no number stops the program


# ---- what the result depends on ---------------------------------------------------------------------------------------------------------------------------------
class Opened:
    """Every file that Python opens from now on (the planner reads tables and calibration files while it starts)."""

    def __init__(self):
        self.files, self.on = set(), True
        sys.addaudithook(self.hook)

    def hook(self, event, args):
        if self.on and event == "open" and isinstance(args[0], str) and not (isinstance(args[1], str) and set(args[1]) & set("wax+")):
            self.files.add(args[0])


def used_files(code: Path, opened: set) -> list:
    """Paths inside ``code``. A folder that is only linked into the checkout (the robot's shapes) counts as inside."""
    roots, out = {code.resolve(), Path(os.path.abspath(code))}, set()
    for f in {*opened, *(getattr(m, "__file__", None) or "" for m in list(sys.modules.values()))}:
        p = Path(os.path.abspath(f)) if f else None
        if p and p.suffix == ".pyc" and p.parent.name == "__pycache__":                      # Python took its stored translation; what counts is the source
            p = Path(importlib.util.source_from_cache(str(p)))
        root = p and next((r for r in roots if p.is_relative_to(r)), None)
        if root and p.is_file() and p.suffix != ".pyc":
            r = p.relative_to(root).as_posix()
            if not r.startswith(".git/") and "/results/compiled/" not in r:
                out.add(r)
    return sorted(out)


def inputs_of(code: Path, files: list, model: bytes, aim_numbers: str) -> tuple[dict, list]:
    """(checksums of everything the measurement rests on, problems). Files that are not in the repository are counted and summed up, not named."""
    root = code.resolve()
    rc, out = T.git(code, "ls-files", "-z", "--", *files)
    known = set(out.decode().split("\0")) if rc == 0 else set()
    rc2, dirty = T.git(code, "status", "--porcelain", "--", *[f for f in files if f in known])
    bad = [] if rc == 0 and rc2 == 0 else ["git gives no answer about the planner's files"]
    if dirty.strip():
        bad.append("files of the planner differ from the commit: " + "; ".join(x.strip() for x in dirty.decode().splitlines()[:10]))
    own, private = {}, hashlib.sha256()
    for f in files:
        h = T.sha((root / f).read_bytes())
        if f in known:
            own[f] = h
        else:
            private.update(f.encode() + b"\0" + h.encode())
    import mujoco
    import numpy
    import scipy
    return {"planner_files": own, "files_outside_the_repository": {"number": len(files) - len(own), "sha256_of_all": private.hexdigest()}, "scene_sha256": T.sha(model),
            "programs": programs(), "aim_numbers_sha256": aim_numbers,
            "versions": {"python": platform.python_version(), "mujoco": mujoco.__version__, "numpy": numpy.__version__, "scipy": scipy.__version__}}, bad


# ---- words ------------------------------------------------------------------------------------------------------------------------------------------------------
def judge(row: dict) -> dict:
    """The row with its word, its smallest gap and every gap that touches or lies below a limit."""
    if row.get("no_way"):
        return {**row, "word": NOT}
    if row.get("out_of_reach"):
        return {**row, "word": OUT}
    real, lim = row["real_mm"], row["limit_mm"]
    hit = [c for c in G.JUDGED if real[c] <= 0]
    low = [c for c in G.JUDGED if real[c] > 0 and lim.get(c) is not None and real[c] < lim[c]]
    near = min(G.JUDGED, key=lambda c: real[c])

    def one(c):
        return {"gap": c, "mm": real[c], "without_extra_hull_mm": row.get("without_extra_hull_mm", {}).get(c), "limit_mm": lim.get(c), "stored_mm": row["stored_mm"].get(c), **({"planner_view_mm": row["planner_view_mm"].get(c)} if "planner_view_mm" in row else {}), **(row["where"].get(c) or {"parts": None, "at": None})}
    out = {k: v for k, v in row.items() if k != "where"}
    close = [c for c in G.JUDGED if 0 < real[c] < NEAR_MM]
    known = [c for c in close if row.get("path") == G.OPEN_HAND and c == "robot_cube" and real[c] >= OPEN_HAND_MM]                  # this gap only, not the whole path
    return {**out, "word": TOUCH if hit else BELOW if low else FREE, "nearest": one(near), "touching": [one(c) for c in hit], "below_limit": [one(c) for c in low],
            "below_5_mm": [one(c) for c in close if c not in known], "known_open_hand_mm": real["robot_cube"] if known else None}


def summary(plans: dict) -> dict:
    """Per kind of path: how many, how many of each word, the smallest gap; for all grip depths and for the one the trial uses."""
    out = {}
    for which in ("all", "as in the trial"):
        table = {}
        for name, p in plans.items():
            for r in p["paths"]:
                if which != "all" and not r["used_by_trial"]:
                    continue
                t = table.setdefault(r["path"], {"paths": 0, **dict.fromkeys(WORDS, 0), "smallest_mm": None, "smallest": None, "smallest_without_extra_hull_mm": None, "planner_looked": r.get("planner_looked"), "limits_mm": None})
                t["paths"] += 1
                t[r["word"]] += 1
                if r["word"] in (NOT, OUT):
                    continue
                if r["limit_mm"]:
                    t["limits_mm"] = [min([*(t["limits_mm"] or []), *r["limit_mm"].values()]), max([*(t["limits_mm"] or []), *r["limit_mm"].values()])]
                if (bare := r.get("without_extra_hull_mm")):
                    t["smallest_without_extra_hull_mm"] = min([x for x in (t["smallest_without_extra_hull_mm"], *(bare[c] for c in G.JUDGED)) if x is not None])
                if t["smallest_mm"] is None or r["nearest"]["mm"] < t["smallest_mm"]:
                    t["smallest_mm"], t["smallest"] = r["nearest"]["mm"], {"plan": name, "step": r["op"], "grip_depth": r["grip_depth"], "gap": r["nearest"]["gap"], "parts": r["nearest"]["parts"]}
        out[which] = table
    return out


def programs() -> dict:
    return {f: T.sha((HERE / f).read_bytes().replace(b"\r\n", b"\n")) for f in TOOL}


ANGLE_TOL_DEG = 1.5e-4                                                          # both programs round to 4 decimals
LEAVES, B_LEAVES = "A leaves its old grasp", "B leaves after A took the cube"
PATHS = {"carry": ("B goes up before the carry", "carry", "B comes down after the carry"), "b_receive": ("B's line to its grasp", G.HAND_OVER), "+x": ("B's line to the turn", "turn", G.OPEN_HAND),
         "side": ("B leaves its pre-grasp", "B's way to the turn", "B goes in", "B's last 40 mm to the turn", "turn", G.OPEN_HAND)}           # of every operation; "B's hand rolls back" and "carry with B's hand as it is" only where they are needed


def must_have(ops: list, aimed) -> set:
    """{(step, path, where arm A's hand is, or None)}: every path that a complete result has for these operations. ``aimed``: the numbers of the receives with an angle."""
    out, n, after = set(), 0, False                                             # after: arm A holds the cube of an aimed receive
    both = lambda: (G.BACK, G.STILL) if after else (None,)  # noqa: E731
    for i, o in enumerate(ops):
        n += o["op"] in ("a_receive", "b_receive")
        if o["op"] == "a_receive":
            out |= {(i, LEAVES, x) for x in both()} | ({(i, "B centres the cube", G.BACK)} if after else set()) | {(i, "transit", None)}
            after = n in aimed
            out |= {(i, "A goes to its turned grasp" if after else "A goes to its new grasp", G.TURNED if after else None), *((i, w, G.TURNED if after else None) for w in (G.HAND_OVER, B_LEAVES))}
            out |= {(i, "arm A turns back with the cube", G.BACK)} if after else set()
        else:
            out |= {(i, w, x) for w in PATHS["side" if o["op"] == "turn" and o["side"] != "+x" else "+x" if o["op"] == "turn" else o["op"]] for x in both()}
            after = after and o["op"] != "carry"
    return out


def state_at(plan: dict, hold: str, jump: float) -> str:
    """One word for a plan at one grip depth: "touches", "out of reach", "not measured" or "free of contact"."""
    rows = [r for r in plan["paths"] if r["grip_depth"] in (None, hold)]
    if any(r["word"] == TOUCH for r in rows):
        return TOUCH
    if any(r["word"] == OUT for r in rows):
        return OUT
    if not any(r["grip_depth"] == hold for r in rows) or any(r["word"] == NOT or r.get("start_jump_rad", 0) > jump for r in rows):              # a jump: the way to the first posture was not measured
        return NOT
    return "free of contact"


def aim_problems(p: dict, plan: dict, hold: str, reckon=None) -> list:
    """Was this plan measured with its own angles, on all paths that belong to them? ``p``: the plan in the result; ``plan``: the compiled plan."""
    want, got = (reckon or judges_angles().expected)(plan), p.get("aimed_receives")
    if not isinstance(got, dict) or set(got) != set(want) or not all(len(got[k]) == 3 and all(abs(a - b) <= ANGLE_TOL_DEG for a, b in zip(got[k], want[k])) for k in want):
        return [f"was measured with the angles {got}, the plan's own are {want}"]
    rows, out = [r for r in p["paths"] if r["grip_depth"] in (None, hold)], []
    for k in want:
        if any(r["aim"]["hand_deg"] != got[k] for r in rows if (r.get("aim") or {}).get("receive") == int(k)):
            out.append(f"receive {k}: its paths were measured with another angle")
    if any(r["word"] == OUT for r in rows):                                                                 # said by state_at; the paths after it are the planned ones
        return out
    there = {(r.get("op"), r["path"], (r.get("aim") or {}).get("arm_A")) for r in rows}
    if (gone := sorted(must_have(plan["ops"], {int(k) for k in want}) - there, key=str)):
        out.append(f"{len(gone)} paths are missing, the first: " + "; ".join(f"step {i}, {w}" + (f" ({x})" if x else "") for i, w, x in gone[:4]))
    return out


def covers(body: dict, doc: dict, code: Path, pin: str | None = None) -> list:
    """Everything that speaks against "every used plan was measured and touches nowhere, and every replaced one touches"."""
    plans, jump = body["plans"], body["settings"]["jump_named_from_rad"]
    trials, bad, seen = [t for t in doc.get("trials") or [] if isinstance(t, dict)], [], set()
    if not trials:
        return ["the trial list has no trials"]
    if pin and T.sha(canonical(body["inputs"]["programs"])) != pin:
        bad.append("the result was not made by the pinned programs")
    registered = judges_angles().REGISTERED
    if body["settings"].get("aim") is not True or body["inputs"].get("aim_numbers_sha256") != registered:
        return [*bad, "the result was not measured with the robot's turned targets and the registered numbers (P-277)"]
    files = body["inputs"].get("planner_files") or {}
    other = sorted(f for f, h in files.items() if not (code / f).is_file() or T.sha((code / f).read_bytes()) != h)
    if other or not files:
        bad.append("the planner's files that lie there are not the ones measured with: " + (", ".join(other[:5]) or "the result names none"))
    by_draw, hold_of = {v["draw"]: k for k, v in plans.items()}, {t["seed"]: t["hold"] for t in trials}

    def there(p, who):
        seen.add(p)
        if p not in plans:
            bad.append(f"{who}: its plan is not in the result, so nothing is known about it")
            return False
        try:
            same = T.sha((code / p).read_bytes()) == plans[p]["plan_sha256"]
        except OSError:
            same = False
        if not same:
            bad.append(f"{who}: the plan that lies there is not the one that was measured")
        return same
    for t in trials:
        who = f"trial {t.get('exp')}/{t.get('tid')}"
        if there(t.get("plan"), who):
            if (s := state_at(plans[t["plan"]], t["hold"], jump)) == TOUCH:
                bad.append(f"{who}: uses a plan that touches")
            elif s == NOT:
                bad.append(f"{who}: a path of its plan was not measured; the freeze waits, the plan is not replaced for this")
            elif s == OUT:
                bad.append(f"{who}: arm A cannot reach a turned target of its plan; the user decides")
            bad += [f"{who}: {x}" for x in aim_problems(plans[t["plan"]], json.loads((code / t["plan"]).read_bytes()), t["hold"])]
    for k in doc.get("skipped_draws") or []:
        if k.get("reason") != T.TOUCHES:
            continue
        d = k["seed"] + T.DRAW_OFFSET + T.DRAW_STEP * k["r"]
        who = f"replaced draw {d}"
        if k["seed"] not in hold_of:
            bad.append(f"{who}: its seed has no trial")
        elif there(by_draw.get(d), who) and (s := state_at(plans[by_draw[d]], hold_of[k["seed"]], jump)) != TOUCH:
            bad.append(f"{who}: listed as touching, but the result says: {s}")
    others = {d["seed"] + T.DRAW_OFFSET + T.DRAW_STEP * d["r"] for d in doc.get("skipped_draws") or [] if d.get("reason") != T.TOUCHES}
    for p in sorted(set(plans) - seen):
        if plans[p]["draw"] not in others and any(state_at(plans[p], h, jump) == TOUCH for h in set(hold_of.values())):
            bad.append(f"{p}: touches, but the list neither uses it nor names it as replaced")
    return bad


# ---- the run ----------------------------------------------------------------------------------------------------------------------------------------------------
def put(p: Path, text: str) -> None:
    """Whole or not at all."""
    q = p.with_name(p.name + ".part")
    with open(q, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.replace(q, p)


def part_name(row: dict) -> str:
    return f"plan_{row['draw']}_{row['sha256'][:12]}.json"


def read_part(p: Path, row: dict, print_: str) -> dict:
    try:
        d = json.loads(p.read_bytes())
        ok = d["sha256"] == T.sha(canonical(d["body"]))
    except (OSError, ValueError, KeyError, TypeError):
        raise Refused(f"{p.name} in the work folder is damaged; remove it by hand") from None
    if not ok:
        raise Refused(f"{p.name} in the work folder has been changed; remove it by hand")
    if d["body"]["fingerprint"] != print_ or d["body"]["plan_sha256"] != row["sha256"]:
        raise Refused(f"{p.name} in the work folder was measured with other plans, programs or settings; use a new folder")
    return d["body"]


def table_checked(code: Path, path: Path) -> tuple[dict, str]:
    table, data = T.read_json(path, "the plan list")
    if (bad := T.check_table(code, table)):
        raise Refused(["the plan list does not agree with what lies there", *bad])
    return table, T.sha(data)


def begin(code: Path, planner_view: bool, aim: bool = True):
    """The measuring program and the checksums of what it rests on."""
    opened = Opened()
    M = G.Measure(code, planner_view, aim)
    files = used_files(code, opened.files)
    M.further_files = lambda: sorted(set(used_files(code, opened.files)) - set(files))                  # read or loaded only later: they would not be in the checksums
    inputs, bad = inputs_of(code, files, M.model_bytes(), M.aim_numbers_sha256)
    if bad:
        raise Refused(bad)
    return M, files, inputs


def measure(a, make=begin) -> int:
    if a.out.exists():
        raise Refused(f"{a.out.name} exists already; it is not written over")
    table, table_sha = table_checked(a.code, a.table)
    t0 = time.time()
    aim = not a.no_aim
    M, files, inputs = make(a.code, a.planner_view, aim)
    settings = {"grip_depths": a.grip_depths, "planner_view": bool(a.planner_view), "aim": aim, "step_rad": M.step, "turn_every_degrees": G.TURN_DEG, "open_hand_every_degrees": G.OPEN_DEG, "asked_up_to_mm": 1e3 * G.FAR, "limits_mm": {k: round(1e3 * v, 3) for k, v in M.limits.items()}, "jump_named_from_rad": G.JUMP_RAD, "shown_below_mm": NEAR_MM, "open_hand_named_once_from_mm": OPEN_HAND_MM}
    print_ = T.sha(canonical({"kind": KIND, "inputs": inputs, "settings": settings, "table": table_sha}))
    todo = [r for r in table["plans"] if r["use"] not in T.NOT_MEASURED]
    if not todo:
        raise Refused("the list has no plan to measure")
    a.work.mkdir(parents=True, exist_ok=True)
    names = {part_name(r) for r in todo}
    if (other := sorted(p.name for p in a.work.iterdir() if p.name not in names and not p.name.endswith(".part"))):
        raise Refused(f"the work folder holds files of something else ({', '.join(other[:5])}); use a new folder")
    plans = {r["plan"]: read_part(a.work / part_name(r), r, print_) for r in todo if (a.work / part_name(r)).exists()}
    if plans:
        print(f"{len(plans)} of {len(todo)} plans were measured before", flush=True)
    for r in todo:
        if r["plan"] in plans:
            continue
        if a.minutes is not None and time.time() - t0 > 60 * a.minutes:
            print(f"NOT FINISHED: {len(plans)} of {len(todo)} plans measured; the same command goes on")
            return 3
        data = (a.code / r["plan"]).read_bytes()
        if T.sha(data) != r["sha256"]:
            raise Refused(f"{r['plan']} changed during the run")
        depths = list(M.TT.DEPTHS) if a.grip_depths == "both" or r.get("grip_depth") is None else [r["grip_depth"]]
        t1 = time.time()
        try:
            ops = json.loads(data)["ops"]
            aimed, rows = {str(k): v for k, v in M.aimed(ops).items()}, M.plan(ops, depths)
        except (KeyError, TypeError, IndexError, AttributeError, ValueError) as e:
            raise Refused(f"{r['plan']} cannot be followed ({type(e).__name__}: {e})") from None
        rows = [{**judge(x), "used_by_trial": r["use"] != "no trial" and x.get("grip_depth") in (None, r["grip_depth"])} for x in rows]
        body = {"fingerprint": print_, "plan_sha256": r["sha256"], "draw": r["draw"], "trial": r.get("trial"), "turns": r["turns"], "grip_depth_of_the_trial": r.get("grip_depth"), "aimed_receives": aimed, "paths": rows}
        put(a.work / part_name(r), json.dumps({"sha256": T.sha(canonical(body)), "body": body}) + "\n")
        plans[r["plan"]] = json.loads(json.dumps(body))
        n = {w: sum(x["word"] == w for x in rows) for w in WORDS}
        print(f"{r['plan'].split('/')[-2]}/{r['draw']}: {len(rows)} paths, {n}, {time.time() - t1:.0f} s", flush=True)
    # nothing may have changed meanwhile
    if (late := M.further_files()):
        raise Refused(f"the planner read {len(late)} further files during the run, which the checksums do not cover")
    if table_checked(a.code, a.table)[1] != table_sha:
        raise Refused("the plan list changed during the run")
    after, bad = inputs_of(a.code, files, M.model_bytes(), M.aim_numbers_sha256)
    if bad or after != inputs:
        raise Refused(["the planner's files or the programs changed during the run", *bad])
    rc, head = T.git(a.code, "rev-parse", "HEAD")
    plans = {r["plan"]: {k: v for k, v in plans[r["plan"]].items() if k != "fingerprint"} for r in todo}
    body = {"kind": KIND, "what": "static geometry; no simulation step; plans unchanged", "fingerprint": print_, "commit": head.decode().strip(), "table_sha256": table_sha, "settings": settings, "inputs": inputs,
            "not_measured_skipped_draws": [r["plan"] for r in table["plans"] if r["use"] in T.NOT_MEASURED], "summary": summary(plans), "plans": plans}
    lines = json.dumps({"sha256": T.sha(canonical(body)), "body": {k: v for k, v in body.items() if k != "plans"}}, indent=1)[:-4].rstrip()                       # one line per path: readable, and a change shows in git
    lines += ',\n  "plans": {\n' + ",\n".join(f"   {json.dumps(k)}: " + json.dumps({x: y for x, y in v.items() if x != 'paths'})[:-1] + ', "paths": [\n    ' + ",\n    ".join(json.dumps(x) for x in v["paths"]) + "]}" for k, v in plans.items()) + "}\n }\n}\n"
    if json.loads(lines) != json.loads(json.dumps({"sha256": T.sha(canonical(body)), "body": body})):
        raise RuntimeError("the result was not written as measured")
    put(a.out, lines)
    print(words(body))
    return 0


def notes_near(body: dict) -> bool:
    """Results from before 2026-12-26 do not say which gaps lie below 5 mm; that must not read as "none"."""
    return all("below_5_mm" in r for p in body["plans"].values() for r in p["paths"] if r["word"] not in (NOT, OUT))


def words(body: dict) -> str:
    out = []
    for which, t in body["summary"].items():
        n = {w: sum(x.get(w, 0) for x in t.values()) for w in WORDS}
        out.append(f"{len(body['plans'])} plans, {'all paths measured or tried' if which == 'all' else 'only paths with the grip depth of the trial'}: " + ", ".join(f"{v} {k}" for k, v in n.items()))
    if notes_near(body):
        out[-1] += f"; {sum(bool(r.get('below_5_mm')) for p in body['plans'].values() for r in p['paths'] if r['used_by_trial'])} of them with a gap below {NEAR_MM:g} mm and no contact there"
    else:
        out[-1] += f"; gaps below {NEAR_MM:g} mm are NOT NOTED in this older result"
    if body["settings"].get("aim"):
        out.append(f"arm A's hand turned at {sum(len(p['aimed_receives']) for p in body['plans'].values())} receives, by the numbers {body['inputs']['aim_numbers_sha256'][:8]}")
    else:
        out.append("NOT measured at the turned targets of the robot (P-277)")
    return "\n".join(out)


def finite_only(x: str):
    raise Refused(f"the result holds {x}, which is not a number")


def read_result(p: Path) -> dict:
    d, data = T.read_json(p, "the result")
    json.loads(data, parse_constant=finite_only)
    try:
        own = T.sha(canonical(d.get("body", {})))
    except ValueError:                                                          # 1e999 is read as infinity
        finite_only("a value")
    if d.get("body", {}).get("kind") not in (KIND, OLD_KIND) or d.get("sha256") != own:
        raise Refused(f"{p.name} is not an unchanged result of this program")
    return d["body"]


def verify(a, make=begin) -> int:
    body = read_result(a.result)
    _, table_sha = table_checked(a.code, a.table)
    _, _, inputs = make(a.code, body["settings"]["planner_view"], body["settings"].get("aim", False))
    bad = []
    if table_sha != body["table_sha256"]:
        bad.append("the result belongs to another plan list")
    for k in inputs:
        if inputs[k] != body["inputs"].get(k):
            names = sorted(f for f in {*inputs[k], *body["inputs"][k]} if inputs[k].get(f) != body["inputs"][k].get(f)) if isinstance(inputs[k], dict) else []
            bad.append(f"{k} differs" + (": " + ", ".join(names) if names else ""))
    if bad:
        print("DIFFERENT:\n  " + "\n  ".join(bad))
        return 1
    print("The result belongs to these plans, planner files, shapes, programs and settings.\n" + words(body))
    return 0


# ---- the page ---------------------------------------------------------------------------------------------------------------------------------------------------
GAP = {"arm_arm": "arm to arm", "robot_table": "arm to table", "self_A": "arm A to itself", "self_B": "arm B to itself", "robot_cube": "arm to cube", "robot_stand": "arm to stand", "cube_table": "cube to table", "cube_stand": "cube to stand"}


def page(body: dict) -> str:
    f = lambda v: "-" if v is None else "60 or more" if v >= 60 else f"{v:.1f}"  # noqa: E731
    parts = lambda p: ", ".join(p) if p else "-"  # noqa: E731
    L = ["# Real gaps along the paths of the listed plans", "", "Static geometry, measured by `gap_check.py`; no simulation. Millimetres. " + words(body).replace("\n", ". ") + ".",
         f"Commit of planner and plans `{body['commit'][:12]}`, fingerprint of all inputs `{body['fingerprint'][:16]}`, list `{body['table_sha256'][:16]}`.", ""]
    for which, t in body["summary"].items():
        L += [f"## {'All grip depths' if which == 'all' else 'Only the grip depth that the trial uses'}", "", "| Path | Number | Smallest | Without the extra hull | Gap | Plan, step | Planner's limit | Touches | Below the limit | Free | Not measured | Out of reach |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for k, x in sorted(t.items(), key=lambda kv: (kv[1]["smallest_mm"] is None, kv[1]["smallest_mm"])):
            s, lim = x["smallest"], x["limits_mm"]
            L.append(f"| {k}{'' if x['planner_looked'] else ' (planner does not look)'} | {x['paths']} | {f(x['smallest_mm'])} | {f(x['smallest_without_extra_hull_mm'])} | {GAP[s['gap']] if s else '-'} | {s['plan'].split('_')[-1][:-5] + ', ' + str(s['step']) if s else '-'} | "
                     f"{'-' if not lim else f(lim[0]) if lim[0] == lim[1] else f(lim[0]) + ' to ' + f(lim[1])} | {x[TOUCH]} | {x[BELOW]} | {x[FREE]} | {x[NOT]} | {x.get(OUT, 0)} |")
        L.append("")
    for word, key in ((TOUCH, "touching"), (BELOW, "below_limit")):
        R = [(n, r, g) for n, p in body["plans"].items() for r in p["paths"] for g in r.get(key, [])]
        L += [f"## {word.capitalize()}", ""]
        if not R:
            L += ["None.", ""]
            continue
        L += ["| Plan, step | Path | Grip depth | Trial uses it | Gap | Real | Limit | Stored in the plan | Without the extra hull | Parts |", "|---|---|---|---|---|---|---|---|---|---|"]
        L += [f"| {n.split('_')[-1][:-5]}, {r['op']} | {r['path']} | {r['grip_depth'] or '-'} | {'yes' if r['used_by_trial'] else 'no'} | {GAP[g['gap']]} | {f(g['mm'])} | {f(g['limit_mm'])} | {f(g['stored_mm'])} | {f(g['without_extra_hull_mm'])} | {parts(g['parts'])} |" for n, r, g in R] + [""]
    R = [(n, r, g) for n, p in body["plans"].items() for r in p["paths"] for g in r.get("below_5_mm", [])]
    L += [f"## Below {NEAR_MM:g} mm, without contact, at the grip depth of the trial", ""]
    if not notes_near(body):
        L += ["NOT NOTED: this result is older than this section. The plans have to be measured again.", ""]
    elif (now := [x for x in R if x[1]["used_by_trial"]]):
        L += ["| Plan, step | Path | Grip depth | Gap | Real | Without the extra hull | Limit | Parts |", "|---|---|---|---|---|---|---|---|"]
        L += [f"| {n.split('_')[-1][:-5]}, {r['op']} | {r['path']} | {r['grip_depth'] or '-'} | {GAP[g['gap']]} | {f(g['mm'])} | {f(g['without_extra_hull_mm'])} | {f(g['limit_mm'])} | {parts(g['parts'])} |" for n, r, g in now] + [""]
    else:
        L += ["None.", ""]
    if len(R) > (n_now := sum(x[1]["used_by_trial"] for x in R)):
        L += [f"At the other grip depth, or in plans that no trial uses: {len(R) - n_now} more, the smallest {min(g['mm'] for _, r, g in R if not r['used_by_trial']):.1f} mm.", ""]
    if (K := [r["known_open_hand_mm"] for p in body["plans"].values() for r in p["paths"] if r.get("known_open_hand_mm")]):
        L += [f"Named once: after each of the {len(K)} turns B's open fingertip passes the cube's edge, the smallest gap {min(K):.2f} mm. It depends on the hand and the cube, not on the plan (README.md, section 6).", ""]
    N = [(n, r) for n, p in body["plans"].items() for r in p["paths"] if r["word"] == NOT]
    L += ["## Not measured", "", *(["None."] if not N else [f"- {n.split('_')[-1][:-5]}, step {r['op']}, {r['path']}, grip depth {r['grip_depth'] or '-'}: {r['no_way']}" for n, r in N]), ""]
    F = [(n, r) for n, p in body["plans"].items() for r in p["paths"] if r["word"] == OUT]
    L += ["## Out of reach", "", *(["None."] if not F else ["Within the robot's own tolerance arm A cannot reach these places; the tour would break off there with an error. The user decides."] + [f"- {n.split('_')[-1][:-5]}, step {r['op']}, receive {r['aim']['receive']}: {r['out_of_reach']}" for n, r in F]), ""]
    if body["settings"].get("aim"):
        D = [(n, k, a, [r["nearest"]["mm"] for r in p["paths"] if (r.get("aim") or {}).get("receive") == int(k) and r["used_by_trial"] and r["path"] != G.OPEN_HAND and "nearest" in r]) for n, p in body["plans"].items() for k, a in p["aimed_receives"].items()]
        L += ["## Receives with arm A's hand turned", "", "The angle comes from the plan and fixed numbers (P-277). Smallest gap: over the way in, the hand-over and every path until arm A is at a planned posture again; B's open hand rolling back beside the cube is named further up.", "",
              "| Plan, receive | Across the pads, degrees | Pads' normal, degrees | Cube then stands off along x, mm | Paths | Smallest gap |", "|---|---|---|---|---|---|",
              *[f"| {n.split('_')[-1][:-5]}, {k} | {a[0]:+.4f} | {a[1]:+.4f} | {next((r['aim']['cube_x_mm'] for r in body['plans'][n]['paths'] if (r.get('aim') or {}).get('receive') == int(k) and r['aim'].get('cube_x_mm')), 0.0):+.2f} | {len(v)} | {f(min(v)) if v else '-'} |" for n, k, a, v in D], ""]
    J = [(n, r) for n, p in body["plans"].items() for r in p["paths"] if r.get("start_jump_rad", 0) > body["settings"]["jump_named_from_rad"]]
    L += ["## Paths that do not begin where the arm is", "", "None." if not J else "The way from the arm's place to the first posture of the path was not measured:", *[f"- {n.split('_')[-1][:-5]}, step {r['op']}, {r['path']}, grip depth {r['grip_depth'] or '-'}: {r['start_jump_rad']:.2f} rad" for n, r in J], ""]
    L += ["\"(extra hull)\": the hull around a finger that the planner adds; the simulation does not have it. The words count it, as the planner does. \"Without the extra hull\" is the same smallest gap for all other parts; where both numbers are equal, a part that the simulation has comes just as close.", ""]
    return "\n".join(L)


def report(a) -> int:
    T.write_new(a.out, page(read_result(a.result)))
    print(f"written: {a.out}")
    return 0


def confirm(a) -> int:
    body, doc = read_result(a.result), T.read_json(a.list, "the trial list")[0]
    if (bad := covers(body, doc, a.code, a.pin)):
        print("NOT IN ORDER:\n  " + "\n  ".join(bad))
        return 1
    n = sum(k.get("reason") == T.TOUCHES for k in doc.get("skipped_draws") or [])
    print(f"All {len(doc['trials'])} plans in use were measured at the trial's grip depth and touch nowhere, with arm A's hand turned as the robot turns it. {n} draw(s) replaced because a path touches, each named as touching in the result.\n" + words(body))
    print("The programs that made the result are the pinned ones." if a.pin else "NOT checked: whether the pinned programs made this result (--pin).")
    return 0


def pin(_a) -> int:
    p = programs()
    print("\n".join(f"{v}  {k}" for k, v in p.items()) + f"\n{T.sha(canonical(p))}  all three")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["measure", "verify", "report", "confirm", "pin"])
    for x in ("--code", "--table", "--work", "--out", "--result", "--list"):
        ap.add_argument(x, type=Path)
    ap.add_argument("--grip-depths", choices=["both", "trial"], default="both")
    ap.add_argument("--planner-view", action="store_true")
    ap.add_argument("--no-aim", action="store_true", help="every receive at the planned pose: only to compare with results of before P-277")
    ap.add_argument("--minutes", type=float)
    ap.add_argument("--pin", help="confirm: the checksum that ``pin`` printed before the plans were compiled")
    a = ap.parse_args(argv)
    need = {"measure": ("code", "table", "work", "out"), "verify": ("code", "table", "result"), "report": ("result", "out"), "confirm": ("code", "result", "list"), "pin": ()}[a.what]
    if (gone := [f"--{x}" for x in need if getattr(a, x) is None]):
        ap.error(f"{a.what} needs {', '.join(gone)}")
    try:
        return {"measure": measure, "verify": verify, "report": report, "confirm": confirm, "pin": pin}[a.what](a)
    except Refused as e:
        print("REFUSED:\n  " + "\n  ".join(e.problems))
        return 2
    except FileExistsError as e:
        print(f"REFUSED:\n  {Path(e.filename).name} exists already; it is not written over")
        return 2


if __name__ == "__main__":
    sys.exit(main())
