"""D59 and D63 together, the runner's side: the robot's part of a G5 tour (PROPOSAL; DEVELOPMENT; UNSCORED; 2027-01-01). No MuJoCo; nothing of the robot's program is imported.

The tour itself is D63's pausing tour (switched off). It runs in a process of its own, ``tour_worker.py``; this file starts it, answers its pauses, and keeps what it leaves. Duties of G5's runner: D63
``REPAIRS_2027-01-01.md`` section 4; which test holds which duty: ``INTEGRATION_2027-01-01.md``.

Folders BESIDE the run folder (inside it a file that is not in the ledger is a foreign file and stops a resume). **All three hold the hidden turns**: reader, solver and planner may not open them (``sealed.py``)
  <run>_plans   the compiled plans of the hidden parts, as the list names them
  <run>_tours   <tid>/: the record that the robot's program wrote, its plan file, trace and signals. Their SHA-256 stand in the tour's record
  <run>_kept    <tid>_<n>/: what a tour that ended in an error had done so far (D63 ``keep.py``). Never a result

``Place``     what the runner gives to the executor for one tour
``fly``       one tour in its own process. Gives {"files": {name: SHA-256}}, or raises ``Broken``
``kept_problems``   the folders in <run>_kept against the witness
``stop_problems``   who stopped the robot, by its own record, against what the tour says
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import signal
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

from sealed import Opened

HERE = Path(__file__).resolve().parent
WORKER = HERE / "tour_worker.py"
WAIT_BEFORE_KILL_S = 30.0                                    # duty 8: packing trace and signals takes about 3 s on a quiet laptop (D63); G4's runner gives 5
RECORD, PLAN = "record.json", "plan.json"
FILES = (RECORD, PLAN, "trace.npz", "signals.npz")
NO_QUESTION = ("NOT_HERE", "TOO_MANY")                       # outcomes of a pause that asked nobody: no witness line
MAYBE = ("FAILED", "TIME_LIMIT", "NOT_STILL")                # the answer may have been on its way


def beside(out: Path, what: str) -> Path:
    return Path(out).with_name(f"{Path(out).name}_{what}")


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def canonical(plan: dict) -> bytes:
    """As D63's pause writes a plan before it takes the hash."""
    return json.dumps(plan, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def no_paths(text: str) -> str:
    """The text with every path cut down to its last name: the witness is published, and a path says where somebody's files lie."""
    for q in "'\"":                                         # Python puts a path with an apostrophe into double quotes
        text = re.sub(rf"{q}(?:[A-Za-z]:)?[/\\\\][^{q}]*{q}", lambda m: q + re.split(r"[/\\\\]", m[0].strip(q))[-1] + q, text)  # noqa: B023
    return re.sub(r"(?:[A-Za-z]:)?(?:[/\\\\]+[^\s'\":;,()\[\]/\\\\]+){2,}/?", lambda m: re.split(r"[/\\\\]+", m[0].rstrip("/"))[-1], text)


def lock(out: Path):
    """Held by the process of a tour as long as it lives (``tour_worker.py``); None if another one holds it. Keep what comes back: closing it lets go."""
    import fcntl
    f = open(beside(out, "tour.lock"), "ab")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return f
    except BlockingIOError:
        f.close()
        return None


def nobody_flies(out: Path, seconds: float | None = None) -> bool:
    """Has every tour of this run ended? After the death of a runner its worker still saves for some seconds what it had done; a start in that time would name half a folder in the witness, and the run would
    be INVALID for ever. Waits for it, but not longer than ``seconds``."""
    until = time.monotonic() + (WAIT_BEFORE_KILL_S if seconds is None else seconds)
    while (f := lock(out)) is None:
        if time.monotonic() > until:
            return False
        time.sleep(0.1)
    f.close()
    return True


def write_new(p: Path, b: bytes) -> None:
    with open(p, "xb") as f:
        f.write(b)
        f.flush()
        os.fsync(f.fileno())


@dataclass
class Place:
    """One tour. ``announce(number, plan_sha256, reading_sha256)`` puts a pause into the witness; it must come back before the tour goes on. ``used``: a place serves one tour only."""
    tid: str
    run: Path
    plan: Path | None
    announce: object
    used: bool = field(default=False)

    @property
    def kept(self) -> Path:
        return beside(self.run, "kept")

    @property
    def tour(self) -> Path:
        return beside(self.run, "tours") / self.tid

    @property
    def hidden(self) -> list[Path]:
        """What reader, solver and planner may never open."""
        return [Path(self.run), *(beside(self.run, x) for x in ("kept", "tours", "plans", "frames"))]


class Broken(Exception):
    """The tour ended without a result. ``interruption``: it may be flown again (no memory, no disk, ended from outside); otherwise it is void. ``kept``: see ``found``, or None."""

    def __init__(self, why: str, interruption: bool, kept: dict | None):
        why = no_paths(why)
        super().__init__(why)
        self.why, self.interruption, self.kept = why, interruption, kept


# ---- who stopped the robot ------------------------------------------------------------------------------------------------------------------------------
CAMERA_STOP = "the camera's monitor"                         # the executor (W-6) writes exactly this as the reason when the monitor ends the tour, and the monitor's word KNOWN / UNKNOWN as the state
#: G4's own rules, word for word as ``seq_tour.py`` writes them (a test reads them there) -> code of ``loop_records.ROBOT_STOPS``. Two rules after one turn stand together ("jam_stop+R2"): the first one counts
SIGNALS = {"A7d: drop suspected": "drop", "A2/I1 failed": "handoff_failed", "A2/I1 failed (A separated)": "handoff_failed", "A2/I1 failed (A empty)": "handoff_failed", "carry loss suspected": "carry_loss",
           "carry/transit start discontinuity": "start_discontinuity", "jam_stop": "jam", "jam_stop+R2": "jam", "R2": "other"}
NO_PLAN_STOP = "no plan after the pause"                     # D63 ``pause.REASON``; the others: the pause itself refused to go on, no camera and no robot's signal
PAUSE_STOPS = ("the plan does not fit the tour", "the work in the pause failed", "the pause took longer than its limit", "too many pauses without an operation between them", "no pause is allowed here")


def who_stopped(reason, camera_said_stop: bool) -> tuple[str | None, str | None]:
    """(channel, code) of a stop in the robot's own record; (None, None) if nobody knows the reason. ``camera_said_stop``: the decision at the tour's last look. If the pause
    gave no plan after that, the camera ended the tour at its start; otherwise a plan was missing for another reason (no time, not compiled), and that was no camera."""
    if reason == CAMERA_STOP:
        return "camera", "monitor"
    if reason in SIGNALS:
        return "robot", SIGNALS[reason]
    head = reason.partition(": ")[0] if isinstance(reason, str) else None
    if head == NO_PLAN_STOP:
        return ("camera", "no plan") if camera_said_stop else ("robot", "other")
    return ("robot", "other") if head in PAUSE_STOPS else (None, None)


def stop_problems(rt: dict, rec: dict) -> list[str]:
    """If the robot stopped: was it the channel that the tour names, for the reason that it names? If both stop at the same look, the robot's own signal counts as the first (plan v3 section 4.2; ``consistency``
    of the verdict): then the robot's record has the robot's reason."""
    s, how = rec["safe_stop"], rt["end"]["how"]
    if s is None:
        return []
    if how != "SAFE_STOP":
        return ["the tour is said to have reached the end of its plan, but the robot stopped"]
    last, other, out = rt["points"][-1], rt["robot_stop"], []
    channel, code = who_stopped(s["reason"], last["decision"] == "SAFE_STOP")
    if channel is None:
        return [f"the robot stopped for a reason that nobody knows: {str(s['reason'])[:80]}"]
    if rt["end"]["channel"] != channel:
        out.append(f"the tour says that the {rt['end']['channel']} stopped it; by the robot's own record it was the {channel} ({str(s['reason'])[:80]})")
    if (other or {}).get("reason") != (code if channel == "robot" else None):
        out.append(f"the robot's own stop is {code if channel == 'robot' else 'none'}, the tour names {(other or {}).get('reason', 'none')}")
    if channel == "camera" and last["decision"] != "SAFE_STOP":
        out.append("the robot was stopped by the camera's monitor, but the last look did not ask for it")
    if code == "monitor" and s["state"] != last["state"]:
        out.append(f"the monitor called the state {last['state']}, the robot's record says {s['state']}")
    return out


# ---- what a broken tour leaves -----------------------------------------------------------------------------------------------------------------------------
def short(kept: dict | None) -> dict | None:
    """D63's ``error.kept`` for record and witness: the folder's name only (a path says where somebody's files lie), files with SHA-256, and what could not be saved."""
    if not kept:
        return None
    return {"folder": Path(kept["folder"]).name if kept.get("folder") else None, "files": dict(kept.get("files") or {}), "not_saved": {n: no_paths(str(x)) for n, x in (kept.get("not_saved") or {}).items()}}


def found(folder: Path) -> dict:
    """The same from the disk alone: nobody was told what the worker kept, because it was ended by a signal."""
    files = {p.name: sha(p.read_bytes()) for p in sorted(Path(folder).iterdir()) if p.is_file()}
    return {"folder": Path(folder).name, "files": {n: h for n, h in files.items() if not n.endswith(".incomplete")},
            "not_saved": {n.removesuffix(".incomplete"): "not finished" for n in files if n.endswith(".incomplete")}}


def folders(out: Path) -> dict[str, Path]:
    d = beside(out, "kept")
    return {p.name: p for p in sorted(d.iterdir())} if d.is_dir() else {}


def tid_of(folder: str) -> str:
    return re.sub(r"_[0-9]+$", "", folder)


def named(rows: list[dict]) -> dict[str, dict]:
    """{folder: entry} of the folders that the witness names."""
    return {x["kept"]["folder"]: x["kept"] for x in rows if x.get("kept") and x["kept"]["folder"]}


def unnamed(out: Path, rows: list[dict], tid: str) -> dict | None:
    """The folder of this tour that no line names yet."""
    new = [p for n, p in folders(out).items() if tid_of(n) == tid and n not in named(rows)]
    return found(new[-1]) if new else None


def kept_problems(out: Path, rows: list[dict], open_: set) -> tuple[list[str], list[str]]:
    """(what contradicts, folders that no line names yet although a tour of that name was begun and has no end: a kill between the two). ``open_``: names of such tours."""
    there, said, probs, waiting = folders(out), named(rows), [], []
    for n, k in sorted(said.items()):
        if n not in there:
            probs.append(f"{n}: the witness names this folder of a broken tour and it is gone")
        elif {f.name: sha(f.read_bytes()) for f in there[n].iterdir() if f.is_file() and not f.name.endswith(".incomplete")} != k["files"]:
            probs.append(f"{n}: the files of this broken tour are not those that the witness names")
    for n in there:
        if n not in said:
            (waiting if tid_of(n) in open_ else probs).append(n if tid_of(n) in open_ else f"{n}: a folder of a broken tour that no witness line names")
    return probs, waiting


# ---- the pauses in the witness --------------------------------------------------------------------------------------------------------------------------------
def pause_problems(tid: str, robot_record: dict | None, lines: list[dict]) -> list[str]:
    """The pauses in the robot's record against the lines that were written before the tour went on."""
    got, want = sorted((x["number"], x["plan_sha256"], x["reading_sha256"]) for x in lines), robot_record
    if want is None:
        return [f"{tid}: the witness knows pauses, the record has no robot's record"] if got else []
    out, have = [], {n: (p, r) for n, p, r in got}
    if len(have) != len(got):
        out.append(f"{tid}: a pause stands in the witness twice")
    entries = {e.get("n"): e for e in want.get("pauses") or []}
    for n, e in entries.items():
        line, how = have.pop(n, None), e.get("outcome")
        if how in NO_QUESTION:
            if line is not None:
                out.append(f"{tid}: pause {n} asked nobody, but the witness has a plan for it")
        elif line is None:
            if how not in MAYBE:
                out.append(f"{tid}: pause {n} went on without a witness line")
        elif how not in MAYBE and line != (e.get("plan_sha256"), e.get("reading_sha256")):
            out.append(f"{tid}: pause {n}: plan or reading in the record is not the one that was witnessed before the tour went on")
    return out + [f"{tid}: the witness knows a pause {n} that the record does not have" for n in sorted(have)]


def robot_record(out: Path, r: dict) -> dict | None:
    """The robot's record of a tour; ValueError if a file is not the one that the tour's record names."""
    if not r.get("robot"):
        return None
    d, files = beside(out, "tours") / r["tid"], r["robot"]["files"]
    if not {RECORD, PLAN} <= set(files):
        raise ValueError("the robot's record or its plan is not named")
    for n, h in files.items():
        if n not in FILES or not (d / n).is_file() or sha((d / n).read_bytes()) != h:
            raise ValueError(f"{n} of the robot's tour is not the file that the record names")
    return json.loads((d / RECORD).read_bytes())


# ---- one tour in its own process ------------------------------------------------------------------------------------------------------------------------------
def clear(place: Place, start: int) -> None:
    """Files of a try that left no record move aside; nothing is overwritten."""
    if place.tour.exists():
        old = place.tour.parent / "_interrupted" / f"k{start}__{place.tid}"
        old.parent.mkdir(exist_ok=True)
        os.replace(place.tour, old)


def end(p: subprocess.Popen) -> int:
    """SIGTERM first: then the worker saves what the tour has done (D63 ``keep.py``) and dies by the signal. Hard only after ``WAIT_BEFORE_KILL_S``, or if the user insists with a second Ctrl-C."""
    if p.poll() is None:
        p.send_signal(signal.SIGTERM)
        try:
            p.wait(WAIT_BEFORE_KILL_S)
        except (subprocess.TimeoutExpired, KeyboardInterrupt):
            p.kill()
    return p.wait()


def reply(place: Place, number: int, x: dict, answer, log=lambda s: None) -> dict:
    """What the worker is told at a pause. The witness hears of it first."""
    if x["ask"] != number:
        raise RuntimeError(f"pause {x['ask']} where {number} was expected")
    got, plan, reading, why = None, None, None, None
    try:
        got = answer(x)
        if got is not None:
            plan, reading = canonical(json.loads(json.dumps(got["plan"]))), got.get("reading")
    except (MemoryError, OSError, Opened):                   # the last one: reader or planner reached for the hidden turns; nothing that they said is trusted, the tour is void
        raise
    except Exception as e:  # noqa: BLE001  (the tour ends in a safe stop with its whole record)
        got, why = None, f"{type(e).__name__}: {e}"[:300]
        log(f"{place.tid}: pause {number}: {why}")
    place.announce(number, None if plan is None else sha(plan), None if reading is None else sha(reading))
    if why:
        return {"ticket": x["ticket"], "error": why}
    return {"ticket": x["ticket"], "none": True} if got is None else {"ticket": x["ticket"], "plan": json.loads(plan), "solver": got.get("solver"), "reading": None if reading is None else reading.decode()}


def fly(place: Place, job: dict, answer, log=lambda s: None) -> dict:
    """``job``: {"world": "module:class", "paths": [folders for imports], "seed", "hold", "seconds": time limit of each pause, ...}. ``answer(question)`` makes pictures, reading and plan (the last two in other
    processes, ``sealed.py``) and gives {"plan": as compile.py writes it, with "reading_sha256", "reading": bytes, "solver": dict}, or None: there is no plan.

    The witness hears of every answer BEFORE the worker does. Whatever ends this function early ends the worker too, and the folder that it leaves is named (``kept`` of the exception)."""
    if place.used:
        raise RuntimeError("every tour needs a new place")
    place.used = True
    if place.plan is None:
        raise RuntimeError("a robot's tour needs the plan of its hidden part")
    plan = Path(place.plan).read_bytes()
    place.tour.mkdir(parents=True)
    write_new(place.tour / PLAN, plan)
    before = set(folders(place.run))
    full = {**job, "tid": place.tid, "run": str(place.run), "kept": str(place.kept), "tour": str(place.tour), "plan_path": str(place.tour / PLAN), "runner": os.getpid()}
    p = subprocess.Popen([sys.executable, "-B", str(WORKER)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, start_new_session=True)      # its own session: Ctrl-C reaches this process only
    told, number = None, 0

    def say(x: dict) -> None:
        try:
            p.stdin.write(json.dumps(x).encode() + b"\n")
            p.stdin.flush()
        except BrokenPipeError:
            pass                                             # what it said before it went is read, and then its exit code

    def left() -> dict | None:
        new = [q for n, q in folders(place.run).items() if n not in before]
        return found(new[-1]) if new else None
    try:
        say(full)
        for raw in iter(p.stdout.readline, b""):
            x = json.loads(raw)
            if "ask" not in x:
                told = x
                break
            number += 1
            say(reply(place, number, x, answer, log))        # if the time of the pause was over meanwhile, the worker may be done and gone: then its last line is still to be read
        code = p.wait(WAIT_BEFORE_KILL_S) if told else p.wait()
    except subprocess.TimeoutExpired:
        code = end(p)
    except BaseException as e:
        end(p)
        e.kept = left()
        raise
    finally:
        if p.poll() is None:
            end(p)
        for f in (p.stdin, p.stdout):
            try:
                f.close()
            except OSError:
                pass
    if told and "broken" in told:
        raise Broken(told["broken"], bool(told["interruption"]), short(told["kept"]))
    if not told or code:
        raise Broken(f"the tour's process ended with code {code} and no word", code in (-signal.SIGTERM, -signal.SIGKILL, -signal.SIGINT), left())
    files = {n: sha((place.tour / n).read_bytes()) for n in FILES if (place.tour / n).is_file()}
    if files != {**told["done"], PLAN: sha(plan)}:
        raise Broken("the files of the tour are not those that its process wrote", False, None)
    return {"files": files}
