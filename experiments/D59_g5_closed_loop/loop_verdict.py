"""D59 W-12: primary verdict of S7 and S8b (DEVELOPMENT; UNSCORED; revision 6, 2026-12-24). Lines and status order: DESIGN_W12_CLOSED_LOOP.md
DESIGN_REVISION_2.md to DESIGN_REVISION_6.md.

``judge(out, doc, registry, isolation=...)`` reads a run folder of ``loop_runner``. Every record is checked against the list, the
ledger and the record format, and since 2027-01-01 with the robot's own record (``robot_check.py``: D63's pausing tour; a tour without a passed check of the angles is not judged good); every plan is computed again from the logged reading (``camera_planner``) and compared.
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
import pushed as P
import reading_log as RL
import registered_form as RF
import robot_check as RC
from injection_rule import CF3_MIN_DEG, finding
from record_rules import audit, slip_unmeasured
from reread import reread
import witness as W

MIN_COMPLETED = 10
CAMERA_FAULTS = ("CF1", "CF2", "CF3", "CF4", "CF5", "CF6")
ISOLATION_TESTS = ("static", "poison", "wrong_declared_start", "positive_control", "dummy_monitors")
SOLVED = OL.facelets_after([])
#: Two conditions that plan section 2.3 (5) does not name for a completed clean tour: every needed slip check was measured, and no harmful slip stayed without a flag.
#: OFF: H8 counts by the plan's wording, and the tours are named beside it. Switching it on needs a new version of the plan and a decision row (DESIGN_REVISION_6.md, section 4).
SLIP_COSTS_COMPLETION = False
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
    if m.get("calibrations") != LT.calibrations(doc):
        probs.append("the manifest names other calibrations than the list")
    if m.get("first_plans") != LT.first_plans(doc):
        probs.append("the manifest names other plans of the hidden parts than the list")
    probs += R.calibration_problems(R.RT.beside(out, "plans"), LT.first_plans(doc), R.PLAN_OF)
    probs += R.calibration_problems(R.calibrations_dir(out), LT.calibrations(doc))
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
        if r.get("kept"):
            probs.append(f"{t['tid']}: a tour that broke, but its record is not void")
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


def hidden_slips(rt: dict, truth: list, whole: list | None = None) -> list[int]:
    """Checks where slip had to be measured, the simulator knows a harmful slip (plan section 2.4) or a cube over the upper line (``whole``, usual slide included), and the camera raised no flag."""
    whole = whole or [None] * len(truth)
    return [k for k, (p, need, s, w) in enumerate(zip(rt["points"], LR.slip_needed(rt), truth, whole))
            if need and s and (s[0] >= LR.HARM_MM or s[1] >= LR.HARM_DEG or LR.X.over_the_line(w)) and p["slip"] != "SLIP"]


def clear_abstentions(rt: dict) -> list[int]:
    """Checks with ABSTAIN although the reading is KNOWN and equals the expected state (review S5): no false pass, but something is wrong with the evidence class."""
    out = []
    for p, d in zip(rt["points"], rt["readings"]):
        v = d["fused"] or d["view1"]
        if p["evidence"] == LR.ABSTAIN and p["expected"] is not None and v is not None and v["label"] == RL.KNOWN and v["state"] == p["expected"]:
            out.append(p["k"])
    return out


def slip_error(rt: dict, truth: list) -> list | None:
    """[mm, degrees]: largest difference between the measured and the true slip."""
    d = [(abs(p["slip_mm"] - s[0]), abs(p["slip_deg"] - s[1])) for p, s in zip(rt["points"], truth) if s and p["slip_mm"] is not None]
    return [round(max(x), 3) for x in zip(*d)] if d else None


def old_pictures(r: dict, stale: list) -> list[str]:
    """"check/camera" of every camera that showed an old clean picture although no frozen camera was injected."""
    i = r["audit"]["injection"] or {"measures": {}, "before_point": 0}
    ice = set(i["measures"].get("cameras") or []) if i["measures"].get("way") == "frozen" else set()
    return [f"{k}/{cam}" for k, s in enumerate(stale) for _, cam in sorted(s) if not (cam in ice and k >= i["before_point"])]


def outcome(t: dict, r: dict, planner, again: dict | None = None, robot: tuple | None = None) -> dict:
    """What happened in one tour. ``again``: the result of ``reread``; ``robot``: that of ``robot_check.look``."""
    res = {"cell": t["cell"], "fault": t["fault"], "setting": t["setting"], "void": r["void"], "wrong_known": [], "class": "void",
           "injected": None, "named": None, "planning": [], "record": [], "angles": [], "monitor": [], "slip_unmeasured": [],
           "hidden_slip": [], "slip_error": None, "old_pictures": [],
           "first_channel": None, "completed_but": []}
    if r["void"]:
        return res
    rt, au = r["runtime"], r["audit"]
    # while a layer stands between two positions the cube has no state, so any KNOWN reading there is wrong
    res["wrong_known"] = [f"{k}/{v}" for k, d in enumerate(rt["readings"]) for v in RL.VIEWS
                          if d[v] is not None and d[v]["label"] == "KNOWN"
                          and (au["layer_off_deg"][k] >= CF3_MIN_DEG or d[v]["state"] != au["states"][k])]
    again = again or {"problems": ["the frames were not read again"], "stale": []}
    record, res["monitor"] = audit(r, again["stale"])
    fits, res["angles"] = robot or (["the robot's record was not looked at"], [RC.NONE])
    res["record"] = [*again["problems"], *record, *fits]
    res["slip_unmeasured"] = slip_unmeasured(rt)
    truth = again.get("truth") or []
    res["hidden_slip"], res["slip_error"], res["old_pictures"] = hidden_slips(rt, truth, again.get("whole")), slip_error(rt, truth), old_pictures(r, again["stale"])
    res["planning"] = planning_problems(rt, planner)
    res["first_channel"] = rt["end"]["channel"]
    if t["cell"] == "clean":
        done = not (res["record"] or res["monitor"] or res["angles"]) and _finished(rt, au)           # the first two end the run as INVALID or FAIL anyway
        doubts = [w for w, x in (("slip not measured", res["slip_unmeasured"]), ("harmful slip without a flag", res["hidden_slip"])) if x]
        res["completed_but"] = doubts if done else []
        res["class"] = "completed" if done and not (doubts and SLIP_COSTS_COMPLETION) else "not_completed"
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
    if res["record"] or res["monitor"] or res["angles"]:
        res["class"], res["named"] = "missed", None                       # none of them proves a catch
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
           "completed_but": {i: r["completed_but"] for i, r in sorted(results.items()) if r["completed_but"]},
           "slip_not_measurable": {i: r["slip_unmeasured"] for i, r in sorted(results.items()) if r["slip_unmeasured"]},
           "harmful_slip_not_flagged": {i: r["hidden_slip"] for i, r in sorted(results.items()) if r["hidden_slip"]},
           "largest_slip_error_mm_deg": {i: r["slip_error"] for i, r in sorted(results.items()) if r["slip_error"] and max(r["slip_error"]) > 0},
           "old_pictures": {i: r["old_pictures"] for i, r in sorted(results.items()) if r["old_pictures"]},
           "record": sorted(f"{i}: {p}" for i, r in results.items() for p in r["record"]),
           "planning": sorted(f"{i}: {p}" for i, r in results.items() for p in r["planning"]),
           "angles": sorted(f"{i}: {p}" for i, r in results.items() for p in r["angles"]),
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


def reader_for(reader, out: Path, t: dict):
    """The reader with the calibration of this tour; None if ``reader`` has one fixed calibration although the list names files."""
    if t["calibration"] is None:
        return reader
    make = getattr(reader, "for_calibration", None)
    return make(R.calibrations_dir(out) / t["calibration"]["file"]) if make else None


def on_the_remote(v: dict, form: dict, registry: Path, attempt: str, there: dict, out: Path, isolation) -> tuple[list[str], list[str]]:
    """(what is not proved, what contradicts): the witness as the remote branch shows it now, compared with the records. The commit is kept in ``v``."""
    where = form["witness"]
    try:
        got = P.Remote(where, P.store_of(registry)).read()
    except P.RemoteError as e:
        return [f"the witness branch cannot be read: {e}"], []
    if got is None:
        return [f"the remote has no branch {where['branch']}"], []
    probs, seen = W.compare(got["bytes"], attempt, there, out)
    v["witness"] = {**seen, "from": "remote", **{k: where[k] for k in ("url", "branch", "file")}, "commit": got["commit"], "commits": len(got["versions"])}
    lack = P.order(got["versions"], attempt)
    if seen["missing"] or seen["late"]:
        lack.append(f"no witness line at the time of the record: {sorted({*seen['missing'], *seen['late']})}")
    if seen["doubtful"]:
        lack.append(f"tours that were stopped after they had been seen to the end, or of which nothing is known: {seen['doubtful']}; what they count is not decided")
    given = IO.sha(Path(isolation).read_bytes()) if isinstance(isolation, (str, Path)) and Path(isolation).is_file() else None
    if {x["isolation_sha256"] for x in W.of(W.parse(got["bytes"], attempt)[0], "start") if not x["late"]} != {given}:
        lack.append("the report of the isolation tests is not the one that was named at the start of the run")
    return lack, probs


def judge(out: Path, doc: dict, registry: Path, *, isolation=None, code: dict | None = None, planner=None, reader=None, outside=None) -> dict:
    """``reader``: see ``frozen_reader``; a list that names calibrations needs ``FrozenReaders``. Without a reader the frames cannot be read again
    and the run is INVALID. Registered data: reader, planner, executor and code must be the pinned ones, and the witness is read from the remote branch
    that the pinned form names. ``outside`` (another copy of the witness file) and ``code`` are for made-up data only."""
    out = Path(out)
    registered, form = (doc or {}).get("data") == OL.REGISTERED, {}
    v = {"status": "INVALID", "stage": (doc or {}).get("stage"), "data": (doc or {}).get("data"), "problems": [], "lines": {}, "counts": {},
         "tours": {}, "note": NOTE, "evidence": "none: not registered data" if (doc or {}).get("data") != OL.REGISTERED else "closed loop"}
    if registered:
        form, v["problems"] = RF.load(doc)
        if not v["problems"]:
            v["problems"] = RF.reader_problems(form, reader) + ([] if planner is None else RF.one("planner", planner, form["planner"], form)) + \
                RF.code_problems(form, R.code_sha256()) + (["registered data: the code hashes are made here, not given by the caller"] if code is not None else [])
            m = out / IO.MANIFEST
            man = json.loads(m.read_bytes()) if m.exists() else {}
            if man and man.get("executor") != form["executor"]["name"]:
                v["problems"].append("registered data: the run was not made with the pinned executor")
            if man:
                v["problems"] += RF.slide_problems(man.get("robot_model"))
        if v["problems"]:
            v["evidence"] = "none: not in the registered form"
            return v
        code = form["code"]
    v["problems"] = integrity(out, doc, registry, code)
    if v["problems"]:
        return v
    recs = {t["tid"]: R.load_record(out, t) for t in doc["trials"]}
    attempt = IO.read_lines(out / IO.STARTS)[0].get("attempt_id")
    there = {t["tid"]: IO.record_path(out, t) for t in doc["trials"] if recs[t["tid"]] is not None}
    probs, seen = W.compare(outside or W.path_of(registry), attempt, there, out)
    v["witness"] = {**seen, "from": "outside" if outside else "beside the registry"}
    no_proof = []
    if registered and not probs:
        no_proof, probs = on_the_remote(v, form, registry, attempt, there, out, isolation)
        if outside is not None:
            no_proof.append("a file given by the caller is no witness for registered data")
    if probs:
        v["problems"] = probs
        return v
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
    row = {t["tid"]: t for t in doc["trials"]}
    if any(t["calibration"] for t in doc["trials"]) and not hasattr(reader, "for_calibration"):
        v["problems"] = ["the list names calibrations, but the reader has one fixed calibration (FrozenReaders is needed)"]
        return v
    again = {i: reread(r, R.frames_path(out, i), reader_for(reader, out, row[i]), row[i]) for i, r in recs.items() if r is not None and not r["void"]}
    v["tours"] = {i: outcome(next(t for t in doc["trials"] if t["tid"] == i), r, planner, again.get(i), RC.look(row[i], r, out, registered) if not r["void"] else None)
                  for i, r in recs.items() if r is not None}
    extra = sorted({p.stem for p in R.frames_dir(out).glob("*.frames")} - set(v["tours"])) if R.frames_dir(out).is_dir() else []
    v["problems"] = [f"{i}: {p}" for i, r in v["tours"].items() for p in r["record"]] + [f"{i}: frames without a record" for i in extra]
    c = v["counts"] = summary(doc, v["tours"])
    c["slip_measured"] = {i: f"{sum(p['slip'] in ('OK', 'SLIP') for p in r['runtime']['points'])} of {len(r['runtime']['points'])}"
                          for i, r in recs.items() if r is not None and not r["void"]}
    c["no_robot"] = sorted(i for i, r in recs.items() if r is not None and not r["void"] and not r.get("robot"))
    c["kept_of_broken_tours"] = {i: r["kept"] for i, r in sorted(recs.items()) if r is not None and r.get("kept")}
    begun = Counter(b.get("tid") for b in IO.read_lines(out / IO.BEGUN))
    c["begun_more_than_once"] = {i: n for i, n in sorted(begun.items()) if n > 1}
    c["suspect_checks"] = {i: k for i, r in recs.items() if r is not None and not r["void"]
                           for k in [[p["k"] for p in r["runtime"]["points"] if p["evidence"] == LR.SUSPECT]] if k}
    c["abstain_beside_a_clear_reading"] = {i: k for i, r in recs.items() if r is not None and not r["void"] if (k := clear_abstentions(r["runtime"]))}
    if v["problems"]:
        return v
    rest = R.todo({i: r for i, r in recs.items() if r is not None}, doc)
    if rest:
        v["status"] = "INCOMPLETE"
        v["problems"] = [f"{len(rest)} tour(s) still to run, next {rest[0]['tid']}"]
        return v
    if no_proof:
        v["status"], v["problems"] = "INCOMPLETE", no_proof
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
