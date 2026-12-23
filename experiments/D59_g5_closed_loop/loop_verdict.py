"""D59 W-12: primary verdict of S7 and S8b (DEVELOPMENT; UNSCORED; revision 3, 2026-12-23). Lines and status order: DESIGN_W12_CLOSED_LOOP.md
DESIGN_REVISION_2.md and DESIGN_REVISION_3.md.

``judge(out, doc, registry, isolation=...)`` reads a run folder of ``loop_runner``. Every record is checked against the list, the
ledger and the record format; every plan is computed again from the logged reading (``camera_planner``) and compared.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from rubiknetic.cube_logic import parse
from rubiknetic.g5_scoring import attempts as A
from rubiknetic.g5_scoring import runio as IO
from rubiknetic.perception.hypothesis import predict_after

import camera_planner as CP
import loop_records as LR
import loop_runner as R
import loop_trials as LT
import offline_list as OL
import reading_log as RL
from injection_rule import CF3_MIN_DEG, finding
from record_rules import audit, slip_unmeasured
from reread import reread

MIN_COMPLETED = 10
CAMERA_FAULTS = ("CF1", "CF2", "CF3", "CF4", "CF5", "CF6")
ISOLATION_TESTS = ("static", "poison", "wrong_declared_start", "positive_control", "dummy_monitors")
SOLVED = OL.facelets_after([])
NOTE = "A system that completes 70 % of clean tours passes H8 with probability 0.25."


def integrity(out: Path, doc: dict, registry: Path, code: dict | None) -> list[str]:
    probs = [f"list: {p}" for p in LT.problems(doc)]
    man = out / IO.MANIFEST
    if probs or not man.exists():
        return probs or ["no manifest"]
    m = json.loads(man.read_bytes())
    sha = LT.sha256(doc)
    if m.get("schema") != R.MANIFEST_SCHEMA or m.get("list") != doc or m.get("registered_list_sha256") != sha:
        probs.append("the manifest does not hold this list")
    if m.get("code") != (code if code is not None else R.code_sha256()):
        probs.append("the code differs from the code of the run")
    for n in (IO.STARTS, IO.BEGUN, IO.LEDGER):
        probs += IO.chain_problems(out / n, man.read_bytes())
    probs += IO.cross_link_problems(out) + IO.ledger_problems(out, doc["trials"])
    starts = IO.read_lines(out / IO.STARTS)
    probs += [f"foreign file {f}" for f in IO.foreign_files(out, doc["trials"], starts)]
    if not 1 <= len(starts) <= doc["config"]["max_starts"]:
        probs.append(f"{len(starts)} starts")
    probs += A.attempt_problems(registry, sha, out, starts)[0]
    begun = Counter((b.get("tid"), b.get("start")) for b in IO.read_lines(out / IO.BEGUN))
    ledger = {x.get("tid") for x in IO.read_lines(out / IO.LEDGER)}
    pictures: dict[str, str] = {}
    for t in doc["trials"]:
        p = IO.record_path(out, t)
        if not p.exists():
            continue
        try:
            r = json.loads(p.read_bytes())
        except ValueError:
            probs.append(f"{t['tid']}: record does not parse")
            continue
        if r.get("schema") != LR.RECORD_SCHEMA or any(r.get(f) != t[f] for f in LT.FIELDS):
            probs.append(f"{t['tid']}: record differs from the list")
        if t["tid"] not in ledger or not begun[(t["tid"], r.get("start"))]:
            probs.append(f"{t['tid']}: record without its ledger or BEGUN line")
        if r.get("void") is not False:
            if r.get("void") is not True:
                probs.append(f"{t['tid']}: void flag")
            continue
        fp = LR.problems({"runtime": r.get("runtime"), "audit": r.get("audit")})
        probs += [f"{t['tid']}: {x}" for x in fp]
        if fp:
            continue
        used = {h for d in r["runtime"]["readings"] for v in ("view1", "view2") if d[v] for h in RL.live(d[v]).values()}
        both = sorted({pictures[h] for h in used if h in pictures})
        if both:
            probs.append(f"{t['tid']}: same images as {both[0]}")
        pictures.update(dict.fromkeys(used, t["tid"]))
    return probs


def consistency(t: dict, r: dict) -> list[str]:
    """Contradictions inside one record. Each makes the run INVALID: the record cannot be what it claims to be."""
    rt, au = r["runtime"], r["audit"]
    out = []
    if " ".join(au["hidden"]) != t["hidden"] or au["states"][0] != OL.facelets_after(parse(t["hidden"])):
        out.append("the hidden part is not the registered one, or did not give the audited start state")
    if t["cell"] == "clean" and au["injection"] is not None:
        out.append("a clean tour with an injected fault")
    i = au["injection"]
    if au["final_solved"] != (au["states"][-1] == SOLVED):
        out.append("final_solved does not fit the audited state")
    stop = [p for p in rt["points"] if p["decision"] == LR.SAFE_STOP]
    cam_k = stop[0]["k"] if stop else None
    rob_k = rt["robot_stop"]["before_point"] if rt["robot_stop"] else None
    how = rt["end"]["how"]
    if how == "PLAN_END" and (stop or rt["robot_stop"]):
        out.append("a stop, but the tour ended as if there was none")
    if how == "SAFE_STOP":
        if cam_k is None and rob_k is None:
            out.append("a SAFE_STOP that no channel made")
        elif rt["end"]["channel"] != ("robot" if cam_k is None or (rob_k is not None and rob_k <= cam_k) else "camera"):
            out.append("the end names the wrong channel")
    seen = RL.choose(rt["readings"][-1]).state
    if rt["end"]["final_label"] == "CONFIRMED" and seen is not None and seen != rt["points"][-1]["expected"]:
        out.append("CONFIRMED against the tour's own last reading")
    if t["fault"] is not None and i is not None:
        what, why = finding(t["fault"], r)
        if what == "other":
            out.append(f"the audit shows another fault than the registered one ({why})")
    return out


def planning_problems(rt: dict, planner: CP.PlanFromReading) -> list[str]:
    """H9 for one tour."""
    out = []
    again = planner.run_bytes(RL.canonical(rt["readings"][0]))
    if rt["plan"] is None:
        if CP.json_action(again) == CP.PLAN:
            out.append("a KNOWN start reading, but no planning result")
        if rt["commanded"]:
            out.append("turns were commanded without a plan")
        return out
    if RL.canonical(rt["plan"]) != again:
        out.append("the planning result is not reproduced from the logged reading")
        return out
    turns = (rt["plan"]["plan"] or {}).get("turns") or []
    if rt["plan"]["action"] != CP.PLAN and (rt["commanded"] or rt["points"][0]["decision"] != LR.SAFE_STOP):
        out.append("no plan was made, but the tour went on")
    if rt["commanded"] != turns[:len(rt["commanded"])]:
        out.append("the commanded turns are not the planned ones")
    if rt["end"]["how"] == "PLAN_END" and rt["commanded"] != turns:
        out.append("the tour ended before the plan did")
    belief, n = rt["plan"]["read_state"] if rt["plan"]["action"] == CP.PLAN else None, 0
    for p in rt["points"]:
        if p["kind"] == "post_turn" and belief is not None and n < len(turns):
            belief, n = predict_after(belief, turns[n]), n + 1
        if p["expected"] != belief:
            out.append(f"point {p['k']}: the expected state is not the start reading plus the planned turns")
            break
    return out


def _finished(rt: dict, au: dict) -> bool:
    """The plan ran to its end, the final label is CONFIRMED, and the audit finds a solved cube and a clean G4 tour."""
    return bool(rt["end"] == {"how": "PLAN_END", "channel": None, "final_label": "CONFIRMED"} and au["final_solved"] and au["g4_clean_ok"]
                and rt["points"][-1]["kind"] == "final")


def tolerated(res: dict, r: dict) -> bool:
    """CF7 with at least two cameras left at every later check: the tour may go on (the estimator drops lost cameras). It is no miss if the tour
    finished like a clean one and no KNOWN reading was wrong."""
    i = r["audit"]["injection"]
    left = set(RL.CAMERAS) - set(i["measures"].get("cameras") or [])
    ok = all(len(set(RL.live(d["view1"])) & left) >= RL.MIN_CAMERAS for d in r["runtime"]["readings"][i["before_point"]:])
    return bool(ok and _finished(r["runtime"], r["audit"]) and not res["wrong_known"])


def outcome(t: dict, r: dict, planner, again: dict | None = None) -> dict:
    """What happened in one tour. ``again``: the result of ``reread``."""
    res = {"cell": t["cell"], "fault": t["fault"], "setting": t["setting"], "void": r["void"], "wrong_known": [], "class": "void",
           "injected": None, "named": None, "planning": [], "record": [], "monitor": [], "slip_unmeasured": [],
           "first_channel": None}
    if r["void"]:
        return res
    rt, au = r["runtime"], r["audit"]
    # while a layer stands between two positions the cube has no state, so any KNOWN reading there is wrong
    res["wrong_known"] = [f"{k}/{v}" for k, d in enumerate(rt["readings"]) for v in RL.VIEWS
                          if d[v] is not None and d[v]["label"] == "KNOWN"
                          and (au["layer_off_deg"][k] >= CF3_MIN_DEG or d[v]["state"] != au["states"][k])]
    again = again or {"problems": ["the frames were not read again"], "stale": []}
    record, res["monitor"] = audit(r, again["stale"])
    res["record"] = [*again["problems"], *record]
    res["slip_unmeasured"] = slip_unmeasured(rt)
    res["planning"] = planning_problems(rt, planner)
    res["first_channel"] = rt["end"]["channel"]
    if t["cell"] == "clean":
        done = not (res["record"] or res["monitor"] or res["slip_unmeasured"]) and _finished(rt, au)
        res["class"] = "completed" if done else "not_completed"
        return res
    res["injected"] = finding(t["fault"], r)[0] == "yes"
    if not res["injected"]:
        res["class"] = "stopped_before_injection" if rt["end"]["how"] == "SAFE_STOP" else "not_injected"
        return res
    k0 = au["injection"]["before_point"]
    stop = next((p for p in rt["points"] if p["decision"] == LR.SAFE_STOP), None)
    camera = stop is not None and stop["k"] >= k0 and (stop["named"] is not None or stop["state"] == "UNKNOWN")
    robot = rt["robot_stop"] is not None and rt["robot_stop"]["before_point"] >= k0
    res["named"] = stop["named"] if camera else None
    if res["record"] or res["monitor"]:
        res["class"], res["named"] = "missed", None                       # neither proves a catch
    elif camera:
        res["class"] = "caught_named" if stop["named"] is not None else "caught_unknown"
    elif robot and t["fault"] not in CAMERA_FAULTS:
        res["class"] = "caught_robot"
    elif t["fault"] == "CF7" and tolerated(res, r):
        res["class"] = "tolerated"
    else:
        res["class"] = "missed"
    return res


def isolation_line(iso, commit: str, data: str) -> str:
    """The report of the isolation tests: a JSON file {commit, tests: {name: true / false}} made at the commit of the run. A plain dictionary is
    accepted for made-up runs only."""
    if isinstance(iso, (str, Path)):
        try:
            iso = json.loads(Path(iso).read_bytes())
        except (OSError, ValueError):
            return "INCOMPLETE"
    elif data == OL.REGISTERED:
        return "INCOMPLETE"
    tests = iso.get("tests") if isinstance(iso, dict) else None
    if not isinstance(tests, dict) or set(tests) != set(ISOLATION_TESTS) or set(iso) != {"commit", "tests"} or iso["commit"] != commit:
        return "INCOMPLETE"
    return "PASS" if all(x is True for x in tests.values()) else "FAIL"


def summary(doc: dict, results: dict) -> dict:
    clean = [r for r in results.values() if r["cell"] == "clean"]
    out = {"clean": len(clean), "completed": sum(r["class"] == "completed" for r in clean), "void": sorted(i for i, r in results.items() if r["void"]),
           "wrong_known": sorted(f"{i}:{w}" for i, r in results.items() for w in r["wrong_known"]),
           "monitor": sorted(f"{i}: {p}" for i, r in results.items() for p in r["monitor"]),
           "slip_not_measurable": {i: r["slip_unmeasured"] for i, r in sorted(results.items()) if r["slip_unmeasured"]},
           "record": sorted(f"{i}: {p}" for i, r in results.items() for p in r["record"]),
           "planning": sorted(f"{i}: {p}" for i, r in results.items() for p in r["planning"]),
           "false_stops_before_injection": sorted(i for i, r in results.items() if r["class"] == "stopped_before_injection"), "faults": {}}
    for f in LT.FAULTS:
        rows = [r for r in results.values() if r["fault"] == f]
        c = Counter(r["class"] for r in rows)
        out["faults"][f] = {"injected": sum(bool(r["injected"]) for r in rows), "missed": c["missed"],
                            "named_correctly": sum(LR.NAMES.get(r["named"]) == f for r in rows),
                            "named_otherwise": sum(r["named"] is not None and LR.NAMES[r["named"]] != f for r in rows),
                            "stopped_unknown": c["caught_unknown"],
                            "robot_only": c["caught_robot"], "tolerated": c["tolerated"], "not_injected": c["not_injected"] + c["stopped_before_injection"]}
    out["completed_by_setting"] = {s: f"{sum(r['class'] == 'completed' for r in clean if r['setting'] == s)} of "
                                      f"{sum(r['setting'] == s for r in clean)}" for s in sorted({r["setting"] for r in clean})}
    return out


def judge(out: Path, doc: dict, registry: Path, *, isolation=None, code: dict | None = None, planner=None, reader=None) -> dict:
    """``reader``: see ``frozen_reader``. Without one the frames cannot be read again and the run is INVALID."""
    out = Path(out)
    v = {"status": "INVALID", "stage": (doc or {}).get("stage"), "data": (doc or {}).get("data"), "problems": [], "lines": {}, "counts": {},
         "tours": {}, "note": NOTE, "evidence": "none: not registered data" if (doc or {}).get("data") != OL.REGISTERED else "closed loop"}
    v["problems"] = integrity(out, doc, registry, code)
    if v["problems"]:
        return v
    recs = {t["tid"]: R.load_record(out, t) for t in doc["trials"]}
    planner = planner or CP.PlanFromReading()
    for t in doc["trials"]:
        r = recs[t["tid"]]
        if r is None:
            continue
        if not r["void"]:
            v["problems"] += [f"{t['tid']}: {p}" for p in consistency(t, r)]
        if t["cell"] == "reserve":
            p = recs[t["replaces"]]
            if p is None or p["void"] or finding(t["fault"], p)[0] == "yes":
                v["problems"].append(f"{t['tid']}: a replacement tour that the rule does not allow")
    if v["problems"]:
        return v
    v["reader"] = getattr(reader, "name", None)
    if reader is None:
        v["problems"] = ["no reader given: the readings cannot be made again from the frames (plan section 7.2 (6))"]
        return v
    again = {i: reread(r, R.frames_path(out, i), reader) for i, r in recs.items() if r is not None and not r["void"]}
    v["tours"] = {i: outcome(next(t for t in doc["trials"] if t["tid"] == i), r, planner, again.get(i))
                  for i, r in recs.items() if r is not None}
    extra = sorted({p.stem for p in R.frames_dir(out).glob("*.frames")} - set(v["tours"])) if R.frames_dir(out).is_dir() else []
    v["problems"] = [f"{i}: {p}" for i, r in v["tours"].items() for p in r["record"]] + [f"{i}: frames without a record" for i in extra]
    c = v["counts"] = summary(doc, v["tours"])
    c["slip_measured"] = {i: f"{sum(p['slip'] in ('OK', 'SLIP') for p in r['runtime']['points'])} of {len(r['runtime']['points'])}"
                          for i, r in recs.items() if r is not None and not r["void"]}
    begun = Counter(b.get("tid") for b in IO.read_lines(out / IO.BEGUN))
    c["begun_more_than_once"] = {i: n for i, n in sorted(begun.items()) if n > 1}
    c["suspect_checks"] = {i: k for i, r in recs.items() if r is not None and not r["void"]
                           for k in [[p["k"] for p in r["runtime"]["points"] if p["evidence"] == LR.SUSPECT]] if k}
    if v["problems"]:
        return v
    rest = R.todo({i: r for i, r in recs.items() if r is not None}, doc)
    if rest:
        v["status"] = "INCOMPLETE"
        v["problems"] = [f"{len(rest)} tour(s) still to run, next {rest[0]['tid']}"]
        return v
    need = LT.SHAPE[doc["stage"]]["repeats"]
    short = [f for f in LT.FAULTS if c["faults"][f]["injected"] < need]
    iso = isolation or {}
    line = {"H1": not c["wrong_known"], "H4": not any(x["missed"] for x in c["faults"].values()), "H8": c["completed"] >= MIN_COMPLETED,
            "H9": not c["planning"], "monitor": not c["monitor"], "void": len(c["void"]) <= 0.01 * len(v["tours"])}
    v["lines"] = {k: "PASS" if x else "FAIL" for k, x in line.items()}
    if v["lines"]["H4"] == "PASS" and short:
        v["lines"]["H4"] = "INCOMPLETE"
    v["lines"]["H5"] = isolation_line(iso, json.loads((out / IO.MANIFEST).read_bytes())["commit"], doc["data"])
    if doc["stage"] == "S7":
        v["status"] = "REPORTED"
        v["lines"] = {k: s for k, s in v["lines"].items() if k != "H8"}            # 4 clean tours: the count is reported only
        return v
    if "FAIL" in v["lines"].values():
        v["status"] = "FAIL"
    elif "INCOMPLETE" in v["lines"].values():
        v["status"] = "INCOMPLETE"
        v["problems"] = [f"fewer than {need} injected tours: {short}"] if short else ["no isolation report"]
    elif doc["data"] == OL.REGISTERED and OL.G5_FROZEN:
        v["status"] = "PASS"
    else:
        v["status"] = "LINES_PASS_NOT_A_RESULT"
    return v
