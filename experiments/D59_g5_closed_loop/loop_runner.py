"""D59 W-12: runner shell for S7 / S8b (DEVELOPMENT; UNSCORED; revision 6, 2026-12-24). Never run with a real executor.

Files, hash chains, atomic records and the attempt registry are D52's (``g5_scoring.runio``, ``g5_scoring.attempts``; imported
unchanged). New here: the closed-loop list, the record format, and the replacement rule.

  * one tour after the other in list order; a reserve tour follows at the end, only if the primary's AUDIT shows no injection
    (``loop_verdict.injected``). The detection result is never looked at for this
  * refused before a start is used: wrong list, dirty tree, too little memory, undeclared folder, a changed list or code at a
    resume, more than 6 starts, damaged files
  * frames: one ``frame_store.FrameStore`` per tour, in ``<run>_frames`` beside the run folder. It goes to the executor's SIMULATION side
    (``open_frames``); that it never reaches the runtime part is a duty of the real executor (W-6), nothing here enforces it. The runner writes the store's hash into the record. Frames of a tour that was
    interrupted are moved to ``<run>_frames/_interrupted``
  * calibrations: the files that the list names are compared with their SHA-256 before a start is used, copied to ``<run>_calibrations`` and
    written into the manifest. The executor gets the path of the copy that belongs to the tour; both scorers read the same copy
  * witness: a line at every start, before every tour and before every record, beside the attempt registry (``witness.py``)
  * registered data: executor, code, planner and settings must be the pinned ones (``registered_form.py``), the tree and the memory are looked at by the
    runner itself, and the witness must stand on the remote branch before a tour begins and after its record (``pushed.py``). If the remote cannot
    be reached, the run stops and is resumed later
  * ``MemoryError`` / ``OSError``: no record, resume later. Any other exception, or a body with format problems: a VOID record
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

from rubiknetic.g5_scoring import attempts as A
from rubiknetic.g5_scoring import runio as IO

import loop_records as LR
import loop_trials as LT
import offline_list as OL
import planner_adapter as PA
import pushed as P
import expected_slide as X
import registered_form as RF
import witness as W
from frame_store import FrameStore
from injection_rule import injected

HERE = Path(__file__).resolve().parent
REPO = PA.REPO
MANIFEST_SCHEMA = "d59-g5-loop-manifest-v5"          # v5: the robot model that the executor really loads
CODE = tuple(f"experiments/D59_g5_closed_loop/{f}" for f in (
    "loop_trials.py", "loop_records.py", "loop_runner.py", "loop_verdict.py", "loop_rescore.py", "loop_combined.py", "injection_rule.py",
    "record_rules.py", "reread.py", "frame_store.py", "frozen_reader.py", "camera_planner.py", "planner_adapter.py", "reading_log.py", "offline_list.py",
    "witness.py", "pushed.py", "registered_form.py", "rescore_form.py", "loop_monitor.py", "slip_interface.py", "expected_slide.py", "results/expected_slide.json")) + (
    "src/rubiknetic/g5_scoring/runio.py", "src/rubiknetic/g5_scoring/attempts.py", "src/rubiknetic/cube_solve/solver.py",
    "src/rubiknetic/perception/g6_adapter.py", "src/rubiknetic/perception/facelets.py", "src/rubiknetic/perception/estimator.py", "src/rubiknetic/perception/fusion.py",
    "src/rubiknetic/perception/hypothesis.py", "src/rubiknetic/g5_motion/monitor.py", "experiments/D59_g5_closed_loop/reader_settings.json",
    "experiments/D47_g5_perception/sensor_noise.py") + tuple(          # E6: everything that reader, planner and scorers load; a test follows the imports
    f"src/rubiknetic/perception/{m}.py" for m in ("__init__", "camera", "colour", "cube_model", "edge_pose", "exposure", "occlusion", "slip")) + tuple(
    f"src/rubiknetic/cube_logic/{m}.py" for m in ("__init__", "convert", "cubie", "geometric", "notation", "observe", "scramble", "transitions")) + (
    "src/rubiknetic/g5_motion/__init__.py", "src/rubiknetic/g5_scoring/__init__.py", "src/rubiknetic/g5_motion/phases.py", "src/rubiknetic/g5_motion/schedule.py",
    "src/rubiknetic/g5_motion/visibility.py")


class Refusal(Exception):
    """No start used."""


class Interrupted(Exception):
    """Resume with the same command."""


def code_sha256() -> dict:
    return {f: PA.file_sha256(REPO / f) for f in CODE if (REPO / f).exists()} | {
        p.relative_to(REPO).as_posix(): PA.file_sha256(p) for p in PA.FILES}


def tree_status() -> list[str]:
    """Changed tracked files anywhere; untracked files in ``src`` and this folder."""
    r = subprocess.run(["git", "--no-optional-locks", "-c", "core.filemode=false", "-c", "safe.directory=*", "-C", str(REPO), "status",
                        "--porcelain", "--untracked-files=all"], capture_output=True, text=True, check=True)
    return [x for x in r.stdout.splitlines() if x.strip() and
            (not x.startswith("??") or x[3:].strip('"').startswith(("src/", "experiments/D59_g5_closed_loop/")))]


def free_gb() -> float:
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) / 1024 ** 2
    return 0.0


def frames_dir(out: Path) -> Path:
    return Path(out).with_name(Path(out).name + "_frames")


def frames_path(out: Path, tid: str) -> Path:
    return frames_dir(out) / f"{tid}.frames"


def calibrations_dir(out: Path) -> Path:
    return Path(out).with_name(Path(out).name + "_calibrations")


def calibration_problems(folder: Path | None, named: dict) -> list[str]:
    """``named``: {file: SHA-256} of the list; every file must be in ``folder`` and unchanged."""
    out = []
    for f, h in sorted(named.items()):
        p = Path(folder) / f if folder is not None else None
        if p is None or not p.is_file():
            out.append(f"calibration {f} is missing")
        elif hashlib.sha256(p.read_bytes()).hexdigest() != h:
            out.append(f"calibration {f} is not the registered file")
    return out


def open_store(out: Path, t: dict, start: int) -> FrameStore:
    p = frames_path(out, t["tid"])
    if p.exists():
        old = p.parent / "_interrupted" / f"k{start}__{p.name}"
        old.parent.mkdir(exist_ok=True)
        os.replace(p, old)
    return FrameStore(p, t["sensor"])


def load_record(out: Path, t: dict) -> dict | None:
    p = IO.record_path(out, t)
    return json.loads(p.read_bytes()) if p.exists() else None


def load_all(out: Path, doc: dict) -> dict:
    return {t["tid"]: r for t in doc["trials"] if (r := load_record(out, t)) is not None}


def todo(recs: dict, doc: dict) -> list[dict]:
    """Trials still to run: missing primaries, then reserves whose primary is recorded without an injection."""
    first = [t for t in LT.primary(doc) if t["tid"] not in recs]
    if first:
        return first
    need = []
    for t in LT.primary(doc):
        r, rec = LT.reserve_of(doc, t["tid"]), recs[t["tid"]]
        if r is not None and r["tid"] not in recs and not rec["void"] and not injected(t["fault"], rec):
            need.append(r)
    return need


def execute(out: Path, doc: dict, executor, registry: Path, *, commit: str, calibrations: Path | None = None, tree=None, memory=None, code: dict | None = None,
            isolation: Path | None = None, stop_after: int | None = None, stop_point: str | None = None, kill=None, log=lambda s: None) -> int:
    """Runs or resumes the list. Returns the number of records written by this start. ``calibrations``: folder with the files that the list names.
    ``isolation``: the report of the isolation tests; its hash goes into the witness. ``tree``, ``memory``, ``code``: for tests with made-up data only."""
    out = Path(out)
    probs = LT.problems(doc)
    if probs:
        raise Refusal("trial list: " + "; ".join(probs))
    registered, remote = doc["data"] == OL.REGISTERED, None
    if registered:
        form, probs = RF.load(doc)
        if not probs:
            probs = RF.executor_problems(form, executor) + RF.code_problems(form, code_sha256()) + RF.slide_problems(X.robot_file(getattr(executor, "robot_model", None)))
        if (tree, memory, code) != (None, None, None):
            probs.append("registered data: tree, memory and code are looked at here, not given by the caller")
        if isolation is None or not Path(isolation).is_file():
            probs.append("registered data: the report of the isolation tests is missing")
        if probs:
            raise Refusal("; ".join(probs))
        code, remote = form["code"], P.Remote(form["witness"], P.store_of(registry))
    tree, memory = tree or tree_status, memory or free_gb
    sha = LT.sha256(doc)
    dirty = tree()
    if dirty:
        probs.append(f"dirty tree: {dirty[:5]}")
    if memory() < doc["config"]["min_free_mem_gb"]:
        probs.append("too little free memory")
    named = LT.calibrations(doc)
    probs += calibration_problems(calibrations, named)
    reg: list[str] = []
    decl = A.declaration_for(A.read_registry(registry, reg), sha, out)
    probs += reg + A.heads_problems(registry)
    if len(decl) != 1:
        probs.append(f"{len(decl)} declarations of this list and folder; exactly one is needed")
    if probs:
        raise Refusal("; ".join(probs))
    attempt, w = decl[0]["attempt_id"], W.path_of(registry)

    def publish() -> None:
        """Registered data: nothing goes on before the remote shows every line. A failure is a line in the witness; after the last try the run stops, which costs a start."""
        for n in range(1, P.TRIES + 1) if remote is not None else ():
            try:
                remote.publish(w.read_bytes())
                return
            except P.RemoteError as e:
                W.write(registry, "network", attempt, number=n, reason=str(e)[:200])
                log(f"the witness is not on the remote, try {n} of {P.TRIES}: {e}")
                if n == P.TRIES or isinstance(e, P.Conflict):
                    raise Interrupted(f"the witness is not on the remote: {e}") from e
                P.sleep(P.WAIT_S)
    if remote is not None:
        for n in range(1, P.TRIES + 1):                               # no start is used here, so nothing is written either
            try:
                seen = remote.read()
                break
            except P.RemoteError as e:
                log(f"the witness branch cannot be read, try {n} of {P.TRIES}: {e}")
                if n == P.TRIES or isinstance(e, P.Conflict):
                    raise Refusal(f"the witness branch cannot be read: {e}") from e
                P.sleep(P.WAIT_S)
        if seen is not None and not (w.read_bytes() if w.exists() else b"").startswith(seen["bytes"]):
            raise Refusal("the witness on the remote holds lines that the local file does not have")
    if W.repair(registry, attempt):
        log("half a witness line was cut off")
    if W.read(w, attempt)[1]:
        raise Refusal(W.read(w, attempt)[1][0])
    code = code if code is not None else code_sha256()
    body = {"schema": MANIFEST_SCHEMA, "gate": "G5", "status": "DRAFT; NOT IN FORCE", "list": doc, "registered_list_sha256": sha,
            "commit": commit, "code": code, "executor": executor.name, "calibrations": named,
            "robot_model": X.robot_file(getattr(executor, "robot_model", None))}        # ``robot_model``: path of the file that the executor loads; made-up executors have none
    man = out / IO.MANIFEST
    if not man.exists():
        if out.exists() and any(out.iterdir()):
            raise Refusal("the folder is not empty and has no manifest")
        for f in named:
            calibrations_dir(out).mkdir(parents=True, exist_ok=True)
            shutil.copyfile(Path(calibrations) / f, calibrations_dir(out) / f)
        IO.write_manifest(out, body)
        k, plan = 1, {"orphans": [], "reconciled": [], "problems": []}
    else:
        old = json.loads(man.read_bytes())
        starts = IO.read_lines(out / IO.STARTS)
        k = len(starts) + 1
        if k > doc["config"]["max_starts"]:
            raise Refusal(f"{len(starts)} starts used")
        probs = [f"{f} differs from the manifest" for f in body if f != "commit" and old.get(f) != body[f]]
        for n in (IO.STARTS, IO.BEGUN, IO.LEDGER):
            probs += IO.chain_problems(out / n, man.read_bytes())
        probs += IO.cross_link_problems(out) + IO.ledger_problems(out, doc["trials"])
        probs += [f"foreign file {f}" for f in IO.foreign_files(out, doc["trials"], starts) if not IO.is_inflight_tmp(f, doc["trials"])]
        probs += calibration_problems(calibrations_dir(out), named)
        plan = IO.plan_resume(out, doc["trials"], k)
        probs += plan["problems"]
        probs += W.refusals(registry, attempt, {t["tid"]: IO.record_path(out, t) for t in doc["trials"] if IO.record_path(out, t).exists()})
        if probs:
            raise Refusal("resume: " + "; ".join(probs))
    first = {"attempt_id": decl[0]["attempt_id"], "registry_anchor": A.registry_anchor(registry, decl[0]["attempt_id"])} if k == 1 else {}
    IO.append_chained(out / IO.STARTS, {"k": k, "time": IO.now(), "commit": commit, "pid": os.getpid(), "orphans": plan["orphans"],
                                        "reconciled": plan["reconciled"], "manifest_sha256": IO.sha(man.read_bytes()), **first})
    if k > 1:
        IO.apply_resume(out, plan, k)
    n, recs = 0, load_all(out, doc)
    W.catch_up(registry, attempt, out, {t["tid"]: IO.record_path(out, t) for t in doc["trials"] if t["tid"] in recs}, k)
    W.write(registry, "start", attempt, k=k, manifest_sha256=IO.sha(man.read_bytes()), isolation_sha256=IO.sha(Path(isolation).read_bytes()) if isolation else None)
    publish()
    while True:
        rest = todo(recs, doc)
        if not rest:
            return n
        t = rest[0]
        IO.append_chained(out / IO.BEGUN, {"start": k, "tid": t["tid"], "time": IO.now(), "starts_sha256": IO.sha((out / IO.STARTS).read_bytes())})
        W.write(registry, "begin", attempt, tid=t["tid"], start=k)
        try:
            publish()
        except Interrupted:
            W.stop(registry, attempt, t["tid"], k, "network, before the tour began", None)
            raise
        void, body_t = None, None
        store = open_store(out, t, k)
        try:
            executor.open_frames(store)
            body_t = executor.run_tour({**{f: t[f] for f in ("tid", "fault", "setting", "seed", "sensor")}, "calibration":
                                        str(calibrations_dir(out) / t["calibration"]["file"]) if t["calibration"] else None}, t["hidden"])
            fp = LR.problems(body_t)
            if fp:
                void = "record format: " + "; ".join(fp[:3])
        except (MemoryError, OSError) as e:
            W.stop(registry, attempt, t["tid"], k, type(e).__name__, frames_path(out, t["tid"]))
            raise Interrupted(f"{t['tid']}: {type(e).__name__}") from e
        except Exception as e:  # noqa: BLE001
            void = f"exception: {type(e).__name__}: {e}"[:300]
        finally:
            frames = store.close()
        rec = {"schema": LR.RECORD_SCHEMA, **{f: t[f] for f in LT.FIELDS}, "start": k, "time": IO.now(), "void": void is not None,
               "void_reason": void, "frames": frames, "runtime": None if void else body_t["runtime"], "audit": None if void else body_t["audit"]}
        n += 1
        W.add(registry, attempt, t["tid"], rec, k)
        IO.write_record_files(out, t, rec, {}, k, stop_point if n == stop_after else None, kill)
        publish()
        recs[t["tid"]] = rec
        log(f"{t['tid']} written{' VOID' if void else ''}")
        if n == stop_after and stop_point is None:
            raise Interrupted("stopped for a test")
