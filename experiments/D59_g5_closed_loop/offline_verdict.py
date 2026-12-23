"""D59 W-11: verdict of the offline planning test (SCORING side; DEVELOPMENT; UNSCORED; 2026-12-22).

Lines (plan section 2.3; numbers as in DESIGN_W11_OFFLINE_PLANNING.md). Every one must be PASS:

  known        at least 37 of 60 states KNOWN by the reading the loop would use
  no_wrong     no KNOWN reading (view 1, view 2, fused) differs from the label
  solves       for every KNOWN state: a PLAN whose turns solve the label state, in both cube models
  exchanged    with another state's reading: exactly that state's plan; its turns solve the other label and not the own one
  damaged      a damaged label file changes no byte of any result
  unknown      an UNKNOWN reading gives SAFE_STOP without solver or planner output
  repeat       a second process gives the same bytes
  recomputed   the verdict's own new run of the planning process on the readings gives the same bytes
  images       every used image occurs once in the run, and every KNOWN reading has the evidence that ``reading_log.gate`` asks for
  reread       every reading is made again from the saved frames by the frozen reader (``reread``). Without frames or without a reader the line is
               NOT_DONE: allowed for made-up and development data only
  void         at most 1 % of the states void (a process error, a malformed reading or a solver time limit)

status:  INVALID (files changed, doubled, missing in part, foreign, or a list / label / guard problem), INCOMPLETE (not the
registered number of states, or a pass did not finish), FAIL, PASS. An undeclared or repeated attempt over the list is INVALID; every attempt
is listed. ``PASS`` is possible for REGISTERED data only; with made-up or
development data the best status is ``LINES_PASS_NOT_A_RESULT``.
"""
from __future__ import annotations

import json
import sys
import tempfile
from collections import Counter
from pathlib import Path

from rubiknetic.cube_logic import SOLVED, GeometricCube, geometric_to_cubie, parse
from rubiknetic.g5_scoring import attempts as A
from rubiknetic.perception.facelets import from_geometric, validate

import offline_list as OL
import offline_run as OR
import reading_log as RL
from reread import FrameError, load, read_check

MIN_KNOWN, MAX_VOID_SHARE = 37, 0.01
RESULT_FIELDS = {"schema", "reading_id", "reading_sha256", "action", "reason", "used", "read_state", "solver", "plan", "compiled"}
VOID_REASONS = ("malformed_reading", "solver_time_limit", "file_name_differs")


def solves(label: str, turns) -> bool:
    """Tables model and geometric model, each from the label."""
    v = validate(label)
    if not v.legal:
        return False
    mv = parse(" ".join(turns))
    g = GeometricCube().apply_all([m.inverse() for m in reversed(mv)])
    return v.state.apply_all(mv) == SOLVED and geometric_to_cubie(g) == v.state and "".join(from_geometric(g)) == label


def _load(b: bytes):
    try:
        return json.loads(b)
    except ValueError:
        return None


def _files(run: Path) -> tuple[list[str], dict]:
    """Integrity: everything matches RUN.json and nothing else is there."""
    probs = []
    allowed_top = {"scoring", "readings", "passes", "work", "RUN.json"}
    for p in run.iterdir():
        if p.name not in allowed_top:
            probs.append(f"foreign file {p.name}")
    info = _load((run / "RUN.json").read_bytes()) if (run / "RUN.json").exists() else None
    if not isinstance(info, dict) or info.get("schema") != OR.RUN_SCHEMA:
        return probs + ["RUN.json missing or damaged"], {}
    groups = [("scoring", run / "scoring", info.get("scoring")), ("readings", run / "readings", info.get("readings"))]
    groups += [(f"passes/{p}", run / "passes" / p, (info.get("passes") or {}).get(p)) for p in OR.PASSES]
    for name, d, want in groups:
        have = {n: RL.sha256(b) for n, b in OR.read_folder(d).items()}
        if have != (want or {}):
            diff = sorted(k for k in set(have) | set(want or {}) if have.get(k) != (want or {}).get(k))
            probs.append(f"{name}: {len(diff)} file(s) changed, added or removed: {diff[:4]}")
    if info.get("code") != OR.code_sha256():
        probs.append("the code differs from the code of the run")
    return probs, info


def image_problems(raw: dict[str, bytes]) -> list[str]:
    seen, out = {}, []
    for name, b in sorted(raw.items()):
        try:
            d = RL.parse(b)
        except RL.ReadingError:
            continue                                                     # counted as void
        n = {}
        for v in ("view1", "view2"):
            pics = RL.live(d[v]) if d[v] else {}
            again = [c for c, h in pics.items() if h in seen]
            if again:
                out.append(f"{name[:-5]}/{v}: {again[0]} shows an image that was already used ({seen[pics[again[0]]]})")
            n[v] = len(pics) - len(again)
            for h in pics.values():
                seen.setdefault(h, f"{name[:-5]}/{v}")
        n["fused"] = min(n["view1"] + n["view2"], len(RL.CAMERAS))
        out += [f"{name[:-5]}/{v}: KNOWN without the evidence for it" for v in RL.VIEWS
                if d[v] and d[v]["label"] == RL.KNOWN and RL.gate(d[v], n[v]).status != RL.KNOWN]
    return out


def reread_line(run: Path, ids: list[str], raw: dict[str, bytes], reader) -> tuple[str, list[str]]:
    p = run / "scoring/states.frames"
    if reader is None or not p.exists():
        return "NOT_DONE", []
    try:
        checks = load(p)
    except (FrameError, ValueError, KeyError) as e:
        return "FAIL", [f"frames: {e}"]
    if len(checks) != len(ids):
        return "FAIL", [f"{len(checks)} states with frames, {len(ids)} in the list"]
    bad = []
    for i, c in zip(ids, checks):
        try:
            d = RL.parse(raw[f"{i}.json"])
        except RL.ReadingError:
            continue
        got = read_check(c, reader)
        if [got["view1"], got["view2"], got["fused"]] != [d["view1"], d["view2"], d["fused"]]:
            bad.append(i)
    return ("FAIL" if bad else "PASS"), bad


def judge(run_dir: Path, recompute: bool = True, worker: Path = OR.WORKER, reader=None) -> dict:
    run = Path(run_dir)
    out = {"status": None, "data": None, "problems": [], "lines": {}, "counts": {}, "evidence": ""}
    probs, info = _files(run)
    lst, lab = (_load((run / "scoring" / n).read_bytes()) if (run / "scoring" / n).exists() else None
                for n in ("list.json", "labels.json"))
    if not isinstance(lst, dict) or lst.get("schema") != OL.LIST_SCHEMA or not isinstance(lab, dict) or not info:
        return {**out, "status": "INVALID", "problems": probs + ["list, labels or RUN.json missing"]}
    out["data"] = lst.get("data")
    out["evidence"] = "none: not registered data" if lst.get("data") != OL.REGISTERED else "offline planning test only"
    ap, attempts = A.attempt_problems(Path(str(info.get("registry"))), OR.list_sha(run), run,
                                      [{"attempt_id": info.get("attempt_id"), "registry_anchor": info.get("registry_anchor")}])
    probs += ap
    if lst.get("data") == OL.REGISTERED and Path(str(info.get("registry"))) != OR.REGISTRY.resolve():
        probs.append("registered data need the attempt registry of the repository")
    out["attempts"] = attempts
    states = lst.get("states") or []
    if [s.get("id") for s in states] != [f"r{k + 1:03d}" for k in range(len(states))]:
        probs.append("the ids are not the plain numbers 1, 2, 3, ...")
    ids = [s["id"] for s in states]
    if len(set(ids)) != len(ids):
        probs.append("an id appears twice in the list")
    source = [json.dumps([s.get("seed"), s.get("moves")]) for s in states]
    if len(set(source)) != len(source):
        probs.append("a state appears twice in the list")
    truth = {}
    for s in states:
        try:
            truth[s["id"]] = OL.facelets_after(OL.moves_of(s))
        except (ValueError, KeyError, TypeError) as e:
            probs.append(f"{s.get('id')}: {e}")
    if lab.get("labels") != truth:
        bad = [i for i in ids if (lab.get("labels") or {}).get(i) != truth.get(i)]
        probs.append(f"labels differ from the list for {len(bad)} state(s): {bad[:4]}")
    raw = OR.read_folder(run / "readings")
    if set(raw) - {f"{i}.json" for i in ids}:
        probs.append("a reading that is not in the list")
    for p, code in (info.get("exit_codes") or {}).items():
        w = _load(OR.read_folder(run / "passes" / p).get("WORKER.json", b"")) or {}
        if code == 5 or w.get("refused"):
            probs.append(f"pass {p}: the planning process tried to open something it may not")
        elif code == 0 and not w.get("mujoco_blocked"):
            probs.append(f"pass {p}: MuJoCo was not blocked")
    if probs:
        return {**out, "status": "INVALID", "problems": probs}

    # --- completeness
    missing = []
    if len(ids) != OL.N_STATES or any(n != OL.N_PER_CONDITION for n in Counter(s["condition"] for s in states).values()) \
            or {s["condition"] for s in states} != set(OL.CONDITIONS):
        missing.append(f"{len(ids)} states; the test needs {OL.N_STATES}, {OL.N_PER_CONDITION} per condition")
    if len(raw) != len(ids):
        missing.append(f"{len(ids) - len(raw)} reading(s) missing")
    if set(info.get("exit_codes") or {}) != set(OR.PASSES) or any((info.get("exit_codes") or {}).values()):
        missing.append(f"a pass did not finish: {info.get('exit_codes')}")
    res = {p: OR.read_folder(run / "passes" / p) for p in OR.PASSES}
    for p in ("main", "repeat", "damaged_labels"):
        if set(res[p]) - {"WORKER.json"} != set(raw):
            missing.append(f"pass {p}: results and readings do not match")
    want_ex = OR.exchange_map(raw)
    if set(res["exchanged"]) - {"WORKER.json"} != set(want_ex):
        missing.append("pass exchanged: results and readings do not match")
    if missing:
        return {**out, "status": "INCOMPLETE", "problems": missing}

    # --- lines
    known, wrong, not_solved, bad_unknown, void, planned = [], [], [], [], [], {}
    by_cond = Counter()
    cond = {s["id"]: s["condition"] for s in states}
    for i in ids:
        r = _load(res["main"][f"{i}.json"])
        if not isinstance(r, dict) or set(r) != RESULT_FIELDS or r["reading_sha256"] != RL.sha256(raw[f"{i}.json"]):
            void.append(i)
            not_solved.append(i)
            continue
        planned[i] = r
        if r["reason"].startswith(VOID_REASONS):
            void.append(i)
        try:
            d = RL.parse(raw[f"{i}.json"])
        except RL.ReadingError:
            if i not in void:
                void.append(i)
            if r["action"] != "SAFE_STOP" or r["plan"] or r["solver"]:
                bad_unknown.append(i)
            continue
        for v in ("view1", "view2", "fused"):
            if d[v] is not None and d[v]["label"] == "KNOWN" and d[v]["state"] != truth[i]:
                wrong.append(f"{i}/{v}")
        c = RL.choose(d)
        if c.state is None:
            if r["action"] != "SAFE_STOP" or r["plan"] is not None or r["solver"] is not None:
                bad_unknown.append(i)
            continue
        known.append(i)
        by_cond[cond[i]] += 1
        if r["action"] != "PLAN" or not solves(truth[i], r["plan"]["turns"]) or \
                [s["move"] for s in r["plan"]["steps"] if s["kind"] == "turn"] != r["plan"]["turns"]:
            not_solved.append(i)
    bad_ex = []
    for n, m in want_ex.items():
        a, b = _load(res["exchanged"][n]), planned.get(m[:-5])
        same = isinstance(a, dict) and b is not None and all(a.get(k) == b[k] for k in RESULT_FIELDS - {"reading_id", "reading_sha256"})
        if not same or a["action"] != "PLAN" or solves(truth[n[:-5]], a["plan"]["turns"]) or not solves(truth[m[:-5]], a["plan"]["turns"]):
            bad_ex.append(n[:-5])
    pictures = image_problems(raw)
    line = {"known": len(known) >= MIN_KNOWN, "no_wrong": not wrong, "solves": not not_solved,
            "exchanged": bool(want_ex) and len(want_ex) == len(known) and not bad_ex,
            "damaged": all(res["damaged_labels"][n] == res["main"][n] for n in raw), "unknown": not bad_unknown,
            "repeat": all(res["repeat"][n] == res["main"][n] for n in raw),
            "images": not pictures, "void": len(void) <= MAX_VOID_SHARE * len(ids)}
    if recompute:
        with tempfile.TemporaryDirectory() as t:
            code = OR.start_worker(run / "readings", Path(t) / "out", worker)
            line["recomputed"] = code == 0 and OR.read_folder(Path(t) / "out") == res["main"]
    else:
        line["recomputed"] = False
    out["lines"] = {k: "PASS" if v else "FAIL" for k, v in line.items()}
    out["lines"]["reread"], not_reread = reread_line(run, ids, raw, reader)
    out["counts"] = {"states": len(ids), "known": len(known), "known_by_condition": dict(sorted(by_cond.items())),
                     "wrong_known_readings": wrong, "known_not_solved": not_solved, "void": void, "images": pictures, "not_reread": not_reread, "exchanged_wrong": bad_ex,
                     "unknown_with_output": bad_unknown, "exchanged": len(want_ex)}
    ok = all(line.values()) and out["lines"]["reread"] != "FAIL"
    if not ok:
        out["status"] = "FAIL"
    elif lst["data"] == OL.REGISTERED and out["lines"]["reread"] != "PASS":
        out["status"] = "INCOMPLETE"
    elif lst["data"] == OL.REGISTERED and OL.G5_FROZEN:
        out["status"] = "PASS"
    else:
        out["status"] = "LINES_PASS_NOT_A_RESULT"
    return out


if __name__ == "__main__":
    v = judge(Path(sys.argv[1]))
    print(json.dumps(v, indent=1))
    sys.exit(0 if v["status"] == "PASS" else 1)
