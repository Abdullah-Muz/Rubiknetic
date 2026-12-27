"""The start of a camera solve inside the runner: files, order, binding, first check (route 1 of draft v3.1; UNSCORED; PROPOSAL; NOT IN FORCE).

ONE SOLVE. The tour runs in one simulation and pauses for pictures (draft §3.3). During the pause the worker calls ``Session``:
  look    the pictures' hashes and what the robot knows of itself go into ``request_N.json``, then the pictures themselves into ``picture_N_M.png``; only then
          the reader gets the request and exactly these pictures
  plan    ``reading.json`` is written and logged in the attempt registry. Only then the solver and planner get it, its bytes and nothing else:
          ``plan_result.json``, ``plan.json`` (names its reading and its planning result), ``START.json`` (names all of them), logged again.
          Only then the arms may move on
Every file is written once. A second look at the same view, a second plan, an edited file or a changed order is found by ``problems`` and, written again
without shared code, by ``g6_rescore``. The folder ``<run>_camera`` stands beside the run folder, because the frozen G4 file checks accept no other file
inside it. The runner alone writes the attempt registry: the worker puts down a question (``ask_N.json``), the runner logs the hash it finds in the file
itself and answers (``logged_N.json``); until then the clock of the simulation stands still.

WHO SEES WHAT. ``Session`` holds the registered solve only to search each request for leaks (``g6_camera_start.leaks``) before it is handed over. The
scramble goes to the simulation side (paint). ``g6_camera_start.start_outcome`` decides without it. A wrong reading is run like any other; the verdict
finds the cube unsolved. No reading, an impossible state, no solution, no plan: a failed solve with a record, never repeated.

AFTER A RESTART (outside crash, once) the solve reads again. If the state differs from the first reading, the solve has failed: the same simulation must
look the same. The worker decides so, and both checks compare the two readings again. Strict choice; it counts unless the user objects.
A worker that is killed while it writes leaves ``.NAME.tmp`` behind. Exactly these names are allowed, only in an attempt without a record, and reported.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
import uuid
from pathlib import Path

import g6_camera_g5 as G5
import g6_camera_start as CS

from rubiknetic.cube_logic import SOLVED, parse
from rubiknetic.cube_logic.cubie import CubieCube
from rubiknetic.cube_solve.facelets import cubie_to_facelets

READING, STARTED = "camera_reading", "camera_start"     # attempt-registry lines (never counted as run attempts)
KINDS = (READING, STARTED)
FILE_OF = {READING: "reading.json", STARTED: "START.json"}
READING_SCHEMA, PLAN_SCHEMA, START_SCHEMA = "g6-start-reading-v1", "g6-start-plan-v1", "g6-start-v1"
FIELDS = ("schema", "camera_status", "camera_reason", "camera_source", "camera_observed_state", "camera_facelets_g6")     # G5's g6_adapter.record_fields
MAX_VIEWS = 2                                            # the second one after a turn of the whole cube (G5 draft v2.1)
CHANGED = "reading_changed_after_restart"
POLL_S, ANSWER_S = 1.0, 900.0                            # how often the runner looks for a question; how long the worker waits for an answer
ATTEMPT_FIELDS = ("attempt", "start_sha256", "reading_sha256", "pictures")     # differ between a solve and its repeat; compared by content instead
RUN_FIELDS = ("plan_spec", "plan_spec_sha256", "plan", "plan_sha256")
MAX_PICTURES = 16                                         # of one view: four cameras, each with a metering and an exposed picture, and room to spare
FILES = ("request_1.json", "request_2.json", "reading.json", "plan_result.json", "plan.json", "START.json", "ask_1.json", "ask_2.json", "logged_1.json",
         "logged_2.json")


class StartFailed(Exception):
    """The start of this solve has failed: a failed solve, not an error of the program."""


def canon(obj) -> bytes:
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def write_new(path: Path, raw: bytes) -> None:
    """Complete or not there at all; an existing file is never replaced (``FileExistsError``)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp")
    with open(tmp, "wb") as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())
    try:
        os.link(tmp, path)
    finally:
        tmp.unlink()


def folder(out: Path) -> Path:
    out = Path(out)
    return out.with_name(out.name + "_camera")


def picture_names(d: Path, view: int, count: int, stand_in: bool) -> list[str]:
    """The names under which the ``count`` pictures of a view are kept: PNG, or text for the made-up pictures of a stand-in."""
    names = [f"picture_{view}_{i}.png" for i in range(1, count + 1)]
    return [n if not stand_in or (d / n).is_file() else n[:-3] + "txt" for n in names]


def attempt_folder(out: Path, key: tuple, n: int) -> Path:
    return folder(out) / f"{key[0]}__{key[1]}__attempt{n}"


# ---- what a reading says ---------------------------------------------------------------------------------------------------------------
def cube_of(rec) -> CubieCube | None:
    """The cube of a cubie record, or None if there is none or it is impossible."""
    try:
        c = CubieCube(**{k: tuple(int(v) for v in rec[k]) for k in ("cp", "co", "ep", "eo")})
        return None if c.invariant_violations() else c
    except (TypeError, KeyError, ValueError, IndexError):
        return None


def said(reading: dict) -> dict:
    """{"label", "state", "legal"} for ``start_outcome``. Nothing is completed or repaired."""
    f = reading["fields"]
    c = cube_of(f["camera_observed_state"])
    legal = c is not None and f["camera_facelets_g6"] == "".join(cubie_to_facelets(c))
    return {"label": f["camera_status"], "state": f["camera_observed_state"], "legal": legal}


def solves(state: dict, solution: str) -> bool:
    c = cube_of(state)
    try:
        return c is not None and c.apply_all(parse(solution)) == SOLVED
    except (ValueError, IndexError):
        return False


def outcome(reading: dict, result: dict | None, plan: dict | None) -> tuple[str, str | None, str | None]:
    """(outcome, reason, solution) from the files alone. The true scramble is not an argument."""
    r = result["result"] if result else {}
    solution = (r.get("solver") or {}).get("solution") or None
    if result and CS.nothing_to_solve(said(reading)) is None:
        if r.get("action") != "PLAN":                    # the planner's own reason, also when it stopped before the solver was asked
            return "FAILED", CS.planner_stop(r.get("reason")), solution
        if (r.get("plan") or {}).get("hold", CS.HOLD) != CS.HOLD:
            return "FAILED", CS.HOLD_NOT_COVERED, solution
    return (*CS.start_outcome(said(reading), solution, plan, solves), solution)


def detail(result: dict | None, plan: dict | None, reason: str | None) -> str | None:
    """For the report of a failed start: the planner's or the compiler's own words."""
    if reason is None:
        return None
    if plan is not None and plan.get("fail") is not None:
        return ("search limit of the compiler reached; it came as far as: " if (plan.get("g6") or {}).get("search_limit_reached") else "") + json.dumps(plan["fail"], sort_keys=True)[:300]
    if plan is not None and reason == "plan_not_compiled":
        return f"the plan did not go through the check outside the compiler's process: {(plan.get('g6') or {}).get('status')!r}"
    r = (result or {}).get("result") or {}
    return str(r["reason"])[:300] if r.get("action") != "PLAN" and r.get("reason") else None


# ---- worker side ------------------------------------------------------------------------------------------------------------------------
class Session:
    def __init__(self, out, key: tuple, attempt: int, start: int, trial: dict, side, log=None):
        self.out, self.dir, self.key, self.attempt, self.start = Path(out), attempt_folder(out, key, attempt), key, attempt, start
        self.before = attempt_folder(out, key, attempt - 1) if attempt > 1 else None
        self.trial, self.side, self.log = trial, side, log
        self.ticket, self.views, self.moments, self.pictures, self.requests = uuid.uuid4().hex, [], [], [], []
        self.done, self.failed, self.block, self.asked, self.ended = False, None, {}, 0, None

    def look(self, pictures: list, calibration_sha256: str, robot_joints: list, robot_belief, moment) -> bool:
        """One view, read once. ``pictures``: [{"camera", "data": bytes}]. True if the state is known now (no further view is needed)."""
        n = len(self.requests) + 1
        if self.done or n > MAX_VIEWS or len(self.views) != len(self.requests):
            raise RuntimeError("camera start: every view is read once, before the plan")
        if not 1 <= len(pictures) <= MAX_PICTURES:
            raise RuntimeError(f"camera start: a view has 1 to {MAX_PICTURES} pictures, not {len(pictures)}")
        m = moment()
        clean = [CS.clean_picture(p["data"], bool(getattr(self.side, "STAND_IN", False))) for p in pictures]
        shas = [sha(data) for data, _ in clean]
        req = CS.runtime_request(self.ticket, [{"view": n, "camera": p["camera"], "sha256": h} for p, h in zip(pictures, shas)], calibration_sha256,
                                 robot_joints, robot_belief)
        found = CS.leaks(req, self.trial)
        if found:
            raise RuntimeError(f"camera start: the request would give the scramble away: {found}")
        if CS.form_problems(req):
            raise RuntimeError(f"camera start: the request has not the fixed form: {CS.form_problems(req)}")
        raw = canon(req)
        self.requests.append(sha(raw))
        write_new(self.dir / f"request_{n}.json", raw)
        for i, (data, ending) in enumerate(clean, 1):
            write_new(self.dir / f"picture_{n}_{i}.{ending}", data)
        self.pictures += shas
        v = self.side.read_view(raw, [data for data, _ in clean])
        self.views.append(v)
        self.moments.append({"time": float(m["time"]), "steps": int(m["steps"]), "state_before": m["state_sha256"], "state_after": moment()["state_sha256"]})
        return bool(v["known"])

    def plan(self, moment) -> Path:
        """Reading, solution, plan, all written and logged; the file with the operations. ``StartFailed`` if there is nothing to follow."""
        if self.done or not self.views:
            raise RuntimeError("camera start: one plan, after at least one view")
        self.done = True
        got = self.side.finish_reading(list(self.views))
        if set(got["fields"]) != set(FIELDS):
            raise RuntimeError(f"camera start: a reading must have the fields {FIELDS}")
        reading = json.loads(canon({"schema": READING_SCHEMA, "pictures": self.pictures, "fields": got["fields"], "raw": got.get("raw")}))
        raw = canon(reading)
        write_new(self.dir / "reading.json", raw)
        self._logged(READING)                            # from here on the reading cannot be replaced; nothing has been planned yet
        result = plan = result_raw = plan_raw = None
        t0 = time.perf_counter()
        if CS.nothing_to_solve(said(reading)) is None:
            result = json.loads(canon({"schema": PLAN_SCHEMA, "reading_sha256": sha(raw), "result": self.side.plan_from_reading(raw)}))
            result_raw = canon(result)
            write_new(self.dir / "plan_result.json", result_raw)
        t1 = time.perf_counter()
        if result is not None and result["result"].get("action") == "PLAN":
            plan = json.loads(canon({**self.side.compile_plan(result_raw), "made_from": {"reading_sha256": sha(raw), "plan_result_sha256": sha(result_raw)}}))
            plan_raw = canon(plan)
            write_new(self.dir / "plan.json", plan_raw)
        out, why, solution = outcome(reading, result, plan)
        if out == "RUN" and self._other_than_before(reading):
            out, why = "FAILED", CHANGED
        self.moments[-1]["state_after"] = moment()["state_sha256"]        # the arms have not moved since the last picture
        st = {"schema": START_SCHEMA, "exp": self.key[0], "tid": self.key[1], "attempt": self.attempt, "ticket": self.ticket,
              "stand_in": bool(getattr(self.side, "STAND_IN", True)), "requests": self.requests, "pictures": self.pictures, "moments": self.moments,
              "reading_sha256": sha(raw), "plan_result_sha256": result_raw and sha(result_raw), "plan_sha256": plan_raw and sha(plan_raw),
              "compile": {"fail": plan and plan.get("fail"), "planning_s": round(t1 - t0, 3), "compile_s": round(time.perf_counter() - t1, 3)},
              "outcome": out, "reason": why, "solution": solution}
        write_new(self.dir / "START.json", canon(st))
        self._logged(STARTED)
        self.block = block_of(self.dir, st)
        if out != "RUN":
            self.failed = why
            raise StartFailed(why)
        return self.dir / "plan.json"

    def read_end(self, shots, moment) -> None:
        """After the last operation, arms standing still, in the same simulation (``g6_camera_end.read_at_end``). Never raises an ``Exception`` and says nothing about the result: the tour has nothing to decide with it.
        Read once: a second call changes nothing."""
        import g6_camera_end as CE
        if self.ended is None:
            self.ended = CE.read_at_end(self, shots, moment) if self.block and self.failed is None else CE.not_read("asked for before there was a plan", bool(getattr(self.side, "STAND_IN", True)))

    def _other_than_before(self, reading: dict) -> bool:
        if self.before is None or not (self.before / "reading.json").is_file():
            return False                                 # the first attempt ended before it had read anything
        old = json.loads((self.before / "reading.json").read_bytes())["fields"]
        return any(old[k] != reading["fields"][k] for k in ("camera_status", "camera_observed_state"))

    def _logged(self, kind: str) -> None:
        self.asked += 1
        answer = self.dir / f"logged_{self.asked}.json"
        write_new(self.dir / f"ask_{self.asked}.json", canon({"kind": kind, "exp": self.key[0], "tid": self.key[1], "attempt": self.attempt, "start": self.start}))
        if self.log is not None:
            self.log(self.dir)
        end = time.monotonic() + ANSWER_S
        while not answer.exists():
            if time.monotonic() > end and not answer.exists():      # looked once more: this process may have been halted between the two (review L2)
                raise OSError("camera start: the runner did not log the reading; the arms do not move")
            time.sleep(min(POLL_S, 0.2))


def looked(j: dict) -> bool:
    """A reading was begun in this worker: an error after it is no loading error and is never tried again."""
    s = (j.get("camera") or {}).get("session")
    return bool(s and s.requests)


def run(j: dict, executor, view: dict) -> tuple[dict, dict]:
    """``run_tour`` for a camera solve, in the worker."""
    import g6_camera_end  # noqa: F401  (here, so that a file that cannot be loaded stops the solve before the tour and not after it)
    c = j["camera"]
    s = c["session"] = Session(c["out"], (j["exp"], j["tid"]), c["attempt"], c["start"], {k: j.get(k) for k in ("tid", "seed", "draw_seed", "scramble", "solution")},
                               executor.camera_side, c.get("log"))
    try:
        rec, arr = executor.run_camera_tour({k: view[k] for k in ("exp", "tid", "seed", "hold")}, j.get("guard_seeds"), j["scramble"]["cubie"], s)
    except StartFailed:
        rec, arr = {}, {}
    if s.failed is not None:                              # nothing was turned: the record says why, and holds nothing of a tour
        return {"start_failed": s.failed, "fail_reasons": [f"camera start: {s.failed}"], "seed": j["seed"], "hold": j["hold"]}, {}
    if not s.block:
        raise RuntimeError("camera start: the tour ended without reading the cube and making a plan")
    c["finished"] = True
    return rec, arr


def block_now(j: dict) -> dict:
    s = (j.get("camera") or {}).get("session")
    if s is None:
        return {}
    import g6_camera_end as CE
    return {**s.block, "camera_end": CE.block_for(s, broken=not j["camera"].get("finished"))}


def block_of(d: Path, st: dict) -> dict:
    """The fields of a record's ``g6`` block that follow from ``START.json``. File names are relative to the camera folder."""
    reading = json.loads((d / "reading.json").read_bytes())
    plan = json.loads((d / "plan.json").read_bytes()) if st["plan_sha256"] else None
    return {"solution": st["solution"], "plan_spec": st["plan_result_sha256"] and f"{d.name}/plan_result.json", "plan_spec_sha256": st["plan_result_sha256"],
            "plan": st["plan_sha256"] and f"{d.name}/plan.json", "plan_sha256": st["plan_sha256"],
            "camera": {"attempt": st["attempt"], "start_sha256": sha((d / "START.json").read_bytes()), "reading_sha256": st["reading_sha256"],
                       "pictures": st["pictures"], "read_state": reading["fields"]["camera_observed_state"], "outcome": st["outcome"], "reason": st["reason"],
                       "ops_sha256": plan and sha(canon(plan.get("ops"))), "stand_in": st["stand_in"],
                       "detail": detail(json.loads((d / "plan_result.json").read_bytes()) if st["plan_result_sha256"] else None, plan, st["reason"])}}


# ---- runner side -----------------------------------------------------------------------------------------------------------------------
def list_problems(doc) -> list[str]:
    """What a list as a whole must hold for its route. An unknown route is refused, not read as the older one."""
    if not isinstance(doc, dict) or "start_source" not in doc:
        return []
    if not CS.is_camera(doc):
        return [f"start_source {doc['start_source']!r} is unknown: only {CS.START_SOURCE!r}, or no such field for compiled plans"]
    p = ["compile_summaries is not empty: a camera list has no compiled plans"] if doc.get("compile_summaries") else []
    return p + ([] if (doc.get("config") or {}).get("interruption_rule") else [
        "config: a camera list needs the interruption rule (it orders the reading in the registry)"])


def record_block(t: dict, schema: str) -> dict:
    """The ``g6`` block before anything was read: draw and scramble for the verdict, null where the reading decides."""
    import g6_pipeline as PIPE
    from rubiknetic.g6.cube import Recolouring
    rule = PIPE.DrawRule(**t["draw_rule"])
    sc = PIPE.make_scramble(rule, t["draw_seed"])
    return {"schema": schema, "label": "UNSCORED DRAFT (D49 runner); scramble shown by colour, read by camera: success = colour-solved",
            "trial_seed": t["seed"], "r": t["r"], "draw_rule": t["draw_rule"], "draw_seed": t["draw_seed"], "scramble": {**sc, **t["scramble"]},
            "solution": None, "recolouring": Recolouring(PIPE.scramble_state(sc), sc.get("moves")).to_record(), "solver": None, **dict.fromkeys(RUN_FIELDS)}


def admit(doc: dict, t: dict, p: dict, est: dict, blocks: dict, schema: str) -> bool:
    """``load_g6_trials``: a camera solve needs no plan. True if it was handled here."""
    if not CS.is_camera(doc):
        return False
    if not p.get("problems"):
        est[t["tid"]], blocks[t["tid"]] = p["estimate"], record_block(t, schema)
    return True


def start_problems(doc: dict, executor) -> list[str]:
    """Asked at every start, also of a repeat run: is there somebody who can read and plan?"""
    if not CS.is_camera(doc):
        return []
    side = getattr(executor, "camera_side", None)
    if side is None or not hasattr(executor, "run_camera_tour"):
        return ["camera list: this executor cannot read a cube. " + "; ".join(G5.missing())]
    if side is not G5.Side and getattr(side, "STAND_IN", False) is not True:
        return ["camera list: reader and planner may be reached only through g6_camera_g5.Side, which runs them in the guarded separate process"]
    if getattr(side, "STAND_IN", True) or getattr(executor, "STAND_IN", False):
        return ["camera list: a registered run never uses a stand-in"] if doc.get("mode") == "scored" else []
    return [f"camera list: {m}" for m in G5.missing()]


def begin(j: dict, doc: dict, out: Path, start: int, append=None) -> None:
    """Before a solve is handed over. ``append(kind, **fields)``: only when the solve runs in the runner's own process (tests); else the runner answers
    from its waiting loop (``serve``)."""
    if not CS.is_camera(doc):
        return
    import g6_integrity as GI
    n = 1 + sum(1 for x in GI.begun_lines(out) if (x.get("exp"), x.get("tid")) == (j["exp"], j["tid"]))
    j["camera"] = {"out": str(Path(out).resolve()), "attempt": n, "start": start, **({"log": lambda d: serve(d, append)} if append else {})}


def serve(d: Path, append) -> None:
    """Answers every open question of the running solve: the registry gets the hash of the file as the RUNNER finds it."""
    d = Path(d)
    for n, kind in enumerate(KINDS, 1):
        ask, answer = d / f"ask_{n}.json", d / f"logged_{n}.json"
        if not ask.exists() or answer.exists():
            continue
        q = json.loads(ask.read_bytes())
        if q["kind"] != kind:
            raise OSError(f"camera start: question {n} is about {q['kind']!r}")
        x = append(kind, exp=q["exp"], tid=q["tid"], attempt=q["attempt"], start=q["start"], file=f"{d.name}/{FILE_OF[kind]}",
                   sha256=sha((d / FILE_OF[kind]).read_bytes()))
        write_new(answer, canon({"seq": x["seq"], "prev_attempt_sha256": x["prev_attempt_sha256"]}))


# ---- first check (g6_integrity) ----------------------------------------------------------------------------------------------------------
def without_plans(manifest: dict) -> dict:
    """For the checks of compiled plans: a camera list has none (its plans are checked by ``problems``)."""
    return {**manifest, "trials": []} if CS.is_camera(manifest) else manifest


def bound_trial(out: Path, manifest: dict, t: dict, rec: dict, plan_root):
    """(the solve with solution and plan from ITS start file, root of its paths). A paper list: unchanged."""
    if not CS.is_camera(manifest):
        return t, plan_root
    try:
        d = attempt_folder(out, (t["exp"], t["tid"]), int(rec["g6"]["camera"]["attempt"]))
        b = block_of(d, json.loads((d / "START.json").read_bytes()))
        return {**t, **{k: b[k] for k in ("solution", *RUN_FIELDS)}}, folder(out)
    except (OSError, ValueError, KeyError, TypeError):
        return (t if rec.get("harness_exception") else {**t, "plan": ""}), folder(out)       # no usable start file: ``problems`` says so


def _temporary(names) -> set:
    """Of ``names`` those that ``write_new`` uses while it writes one of the procedure's files."""
    return {f for f in names if f[:1] == "." and f[-4:] == ".tmp" and (f[1:-4] in FILES or re.fullmatch(r"picture_[12]_([1-9]|1[0-6])\.(png|txt)", f[1:-4]))}


def _picture_problems(d: Path, have: set, asked: list, stand_in: bool, complete: bool) -> tuple[list[str], set]:
    """(problems, names of the kept pictures): each picture that a request names is there with the hash the request gives."""
    p, names = [], set()
    for k, r in enumerate(asked, 1):
        for f, v in zip(picture_names(d, k, len(r["views"]), stand_in), r["views"]):
            names.add(f)
            if f not in have:
                p += [f"{f} was not kept"] if complete else []       # a crash between the request and its pictures
            elif sha((d / f).read_bytes()) != v["sha256"]:
                p.append(f"{f} is not the picture that was read")
    return p, names


def _file_problems(d: Path, t: dict, n: int, recorded: bool) -> tuple[list[str], dict | None, dict | None]:
    """(problems, START, reading) of one attempt folder; START None if the attempt did not get that far. ``recorded``: this attempt wrote the record."""
    p, have = [], {f.name for f in d.iterdir()} if d.is_dir() else set()

    def load(f):
        return json.loads((d / f).read_bytes()) if f in have else None
    st, reading, result, plan = load("START.json"), load("reading.json"), load("plan_result.json"), load("plan.json")
    reqs = [f for f in FILES[:MAX_VIEWS] if f in have]
    asked = [load(f) for f in reqs]
    more, pictures = _picture_problems(d, have, asked, any(f.endswith(".txt") for f in have) and (st is None or st["stand_in"] is True), st is not None or recorded)
    p += more
    strange = have - set(FILES) - pictures - (set() if recorded else _temporary(have))
    if strange:
        p.append(f"files the procedure does not write: {sorted(strange)}")
    p += [f"a request has not the fixed form: {x}" for r in asked for x in CS.form_problems(r)]
    if st is None:
        return p, None, reading
    if reading is None:
        return p + ["a start without a reading"], st, None
    files = {f: sha((d / f).read_bytes()) for f in have}
    if [st["exp"], st["tid"], st["attempt"]] != [t["exp"], t["tid"], n]:
        p.append("the start belongs to another solve or attempt")
    if st["requests"] != [files[f] for f in reqs] or not reqs:
        p.append("a request is missing, was added or was changed")
    if any(set(r) != set(CS.REQUEST_KEYS) or r["ticket"] != st["ticket"] for r in asked):
        p.append("a request has other fields than allowed or another ticket")
    if [v["sha256"] for r in asked for v in r["views"]] != reading["pictures"] or st["pictures"] != reading["pictures"] or not reading["pictures"]:
        p.append("the reading is not made from the pictures of its requests")
    if len(st["moments"]) != len(reqs):
        p.append("a view without its moment in the simulation")
    p += [f"a request gives the scramble away: {x}" for r in asked for x in CS.leaks(r, t)]
    if st["reading_sha256"] != files["reading.json"]:
        p.append("the reading was changed, or the start was made from another one")
    if st["plan_result_sha256"] != files.get("plan_result.json") or st["plan_sha256"] != files.get("plan.json"):
        p.append("the planning result or the plan was changed, added or removed")
    if result is not None and result["reading_sha256"] != files["reading.json"]:
        p.append("the planning result was made from another reading")
    if plan is not None and plan.get("made_from") != {"reading_sha256": files["reading.json"], "plan_result_sha256": files.get("plan_result.json")}:
        p.append("the plan was made from another reading or planning result")
    got = outcome(reading, result, plan)
    if [st["outcome"], st["reason"], st["solution"]] != list(got) and not (st["reason"] == CHANGED and got[0] == "RUN" and st["solution"] == got[2]):
        p.append(f"the outcome does not follow from the reading and the plan: {[st['outcome'], st['reason']]}, expected {list(got[:2])}")
    return p, st, reading


def _attempt_problems(out: Path, k: tuple, n: int, t: dict, rec: dict | None, mine: list, pictures: dict) -> list[str]:
    """``mine``: [(place, line)] of this run in the attempt registry. ``rec``: the record, if this attempt wrote it."""
    d = attempt_folder(out, k, n)
    q, st, reading = _file_problems(d, t, n, rec is not None)
    here = [(i, x) for i, x in mine if (x.get("exp"), x.get("tid"), x.get("attempt")) == (*k, n)]
    places = {kind: [i for i, x in here if x.get("kind") == kind] for kind in ("run_begun", READING, STARTED)}
    for kind, there in ((READING, reading), (STARTED, st)):
        lines = [x for _, x in here if x.get("kind") == kind]
        if len(lines) > 1:
            q.append(f"{FILE_OF[kind]} was logged {len(lines)} times: read or started more than once")
        elif bool(lines) != (there is not None) and (lines or rec is not None):      # a crash between file and line leaves the file only
            q.append(f"{FILE_OF[kind]} and its line in the attempt registry do not belong together")
        elif lines and (lines[0]["sha256"] != sha((d / FILE_OF[kind]).read_bytes()) or lines[0]["file"] != f"{d.name}/{FILE_OF[kind]}"):
            q.append(f"{FILE_OF[kind]} is not the file that was logged")
    over = [i for i, x in mine if x.get("kind") in ("run_record", "r10_record") and (x.get("exp"), x.get("tid")) == k] if rec is not None else []
    order = places["run_begun"] + places[READING] + places[STARTED] + over
    if order != sorted(order) or (places[READING] and not places["run_begun"]):
        q.append("wrong order in the attempt registry; it must be: begun, read, planned, record")
    if rec is not None:
        q += _record_problems(rec, d, st, bool(places[READING] and places[STARTED]))
    first = attempt_folder(out, k, n - 1) / "reading.json"
    if n > 1 and reading is not None and st is not None and first.is_file():      # the two readings, compared here again (review M1)
        a, b = json.loads(first.read_bytes())["fields"], reading["fields"]
        same = (a["camera_status"], a["camera_observed_state"]) == (b["camera_status"], b["camera_observed_state"])
        if not same and st["outcome"] == "RUN":
            q.append("another state was read than before the restart, and the solve was run all the same")
        if same and st["reason"] == CHANGED:
            q.append("the start says that the reading changed after the restart, but it did not")
    if reading is not None and pictures.setdefault(tuple(reading["pictures"]), k) != k:
        q.append(f"the same pictures were read for {pictures[tuple(reading['pictures'])][1]}")
    if st is not None:
        moments = _pose_moments(out, k) if rec is not None and not rec.get("start_failed") else None
        if moments is not None:
            q += CS.no_reset_problems(st["moments"], moments)
        elif any(m["state_before"] != m["state_after"] for m in st["moments"]):
            q.append("the simulated state changed while the camera was read")
    return q


def problems(out: Path, manifest: dict, begun: list[dict], recs: dict, lines: list[dict], attempt_id) -> list[str]:
    """Everything that makes a run over a camera list INVALID because of its starts. For a paper list: no trace of a camera start may exist."""
    out, root = Path(out), folder(out)
    mine = [(i, x) for i, x in enumerate(lines) if attempt_id is not None and x.get("of_attempt") == attempt_id]
    events = [(i, x) for i, x in mine if x.get("kind") in KINDS]
    if not CS.is_camera(manifest):
        return ["camera start: a list of compiled plans has camera starts"] if events or root.exists() else []
    by, tries = {(t["exp"], t["tid"]): t for t in manifest["trials"]}, {}
    for x in begun:
        tries[(x.get("exp"), x.get("tid"))] = tries.get((x.get("exp"), x.get("tid")), 0) + 1
    want = {attempt_folder(out, k, n).name: (k, n) for k, m in tries.items() if k in by for n in range(1, m + 1)}
    p = [f"{x.name}: belongs to no solve that was begun" for x in (sorted(root.iterdir()) if root.is_dir() else []) if x.name not in want]
    p += [f"line {i + 1} of the attempt registry: a reading for a solve that was never begun" for i, x in events
          if attempt_folder(out, (x.get("exp"), x.get("tid")), x.get("attempt")).name not in want]
    pictures: dict = {}
    for k, n in want.values():
        try:
            q = _attempt_problems(out, k, n, by[k], recs.get(k) if n == tries[k] else None, mine, pictures)
        except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError) as e:
            q = [f"unreadable ({type(e).__name__}: {e})"]
        p += [f"{k[1]} attempt {n}: {x}" for x in q]
    return [f"camera start: {x}" for x in p]


def _record_problems(rec: dict, d: Path, st: dict | None, logged: bool) -> list[str]:
    if rec.get("harness_exception") and st is None:
        return []                                        # our program broke before the plan stood: a failed solve without a start
    if st is None or not logged:
        return ["a record without a complete, logged start"]
    g = rec.get("g6") or {}
    p = [f"the record's {f} is not the one of its start" for f, v in block_of(d, st).items() if g.get(f) != v and not rec.get("harness_exception")]
    if not rec.get("harness_exception") and (rec.get("start_failed") or None) != (st["reason"] if st["outcome"] == "FAILED" else None):
        p.append("the record and the start disagree on whether the start failed")
    if rec.get("start_failed") and any(rec.get(f) for f in ("ops", "phases", "turn_logs", "handoff_logs")):
        p.append("a failed start with operations of a tour")
    return p


def _pose_moments(out: Path, k: tuple) -> dict | None:
    f = Path(out) / k[0] / f"{k[1]}.trace.npz"
    if not f.is_file():
        return None
    import numpy as np
    with np.load(f, allow_pickle=False) as z:
        return {q: z[f"cubepose_{q}"] for q in ("t", "state_sha256")} if {"cubepose_t", "cubepose_state_sha256"} <= set(z.files) else None


# ---- reports ----------------------------------------------------------------------------------------------------------------------------
def leftovers(out: Path) -> list[str]:
    root = folder(out)
    return sorted(f"{d.name}/{f}" for d in root.iterdir() if d.is_dir() for f in _temporary({x.name for x in d.iterdir()})) if root.is_dir() else []


def report(reg, recs: dict, out: Path) -> dict | None:
    """Reading apart from execution (draft §3.2). Made after everything is decided; only here the true scramble is compared with the reading."""
    if not CS.is_camera(reg):
        return None
    rows = {}
    for t in reg["trials"]:
        c = ((recs.get((t["exp"], t["tid"])) or {}).get("g6") or {}).get("camera")
        if c and not recs[(t["exp"], t["tid"])].get("harness_exception"):
            rows[t["tid"]] = {"outcome": c["outcome"], "reason": c["reason"], "detail": c.get("detail"), "stand_in": c["stand_in"], "reading": "none" if c["read_state"] is None else
                              "right" if cube_of(c["read_state"]) == cube_of(t["scramble"]["cubie"]) else "wrong"}
    n = [r["reading"] for r in rows.values()]
    guard = {t["tid"]: CS.guard_failure(recs.get((t["exp"], t["tid"]))) for t in reg["trials"]}
    left = leftovers(out)
    return {"solves": rows, "guard_failures": {t: k for t, k in guard.items() if k}, "leftovers": left, "statement": f"Start readings: {n.count('right')} right, {n.count('wrong')} wrong, {n.count('none')} without a state. A wrong or "
                                         "missing reading is a failed solve and stays in N." + (
                                             f" Half-written files of interrupted attempts, ignored: {left}." if left else "")}


def never_final(recs: dict) -> list[str]:
    bad = sorted(k[1] for k, r in recs.items() if isinstance(r, dict) and any(((r.get("g6") or {}).get(f) or {}).get("stand_in") for f in ("camera", "camera_end")))
    return [f"solve(s) {bad} were read or planned by a stand-in of G5: a test, never a result"] if bad else []


def comparable_block(g: dict) -> dict:
    """The repeat run reads and plans again: compared are the state read, the solution, the outcome and every operation, not names and picture hashes."""
    if not isinstance(g.get("camera"), dict):
        return g
    g = {k: v for k, v in g.items() if k != "camera_end"}     # reported beside the comparison (``g6_camera_end.repeat_notes``)
    return {**{k: v for k, v in g.items() if k not in RUN_FIELDS}, "camera": {k: v for k, v in g["camera"].items() if k not in ATTEMPT_FIELDS}}
