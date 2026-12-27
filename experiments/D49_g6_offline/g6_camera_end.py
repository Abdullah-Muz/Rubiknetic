"""The reading at the END of a camera solve (UNSCORED; PROPOSAL; G6_END_READING_2026-12-26.md): the reading itself, its files, the first check, and its place in the verdict.

After the last operation the tour, still in the same simulation, calls ``session.read_end(shots, moment)`` (``g6_camera_run.Session``). No tour does that yet: it waits for G5. The record then holds
``g6.camera_end``: the hash of ``END.json`` and one of four words.

* The reader is asked in exactly the form of the start, with a new ticket. **It is not told that this is the end,** nor what was read or planned before.
* Whatever goes wrong here becomes the word NOT_READ. The tour is over by then; its record is never lost through this.
* The word says what the cameras saw. **It decides nothing:** whether a solve has passed is decided by the scorers from the simulation's state, as before. The two stand side by side in the verdict (``RULE``).
  How it is to count is a question to the user, who has not answered it.
* A record without ``camera_end`` is one from before this was built: judged as before, as long as no trace of an end reading exists."""
from __future__ import annotations

import json
import re
from pathlib import Path

import g6_camera_run as CR
import g6_camera_start as CS
from rubiknetic.cube_logic import SOLVED

END_SCHEMA, END_READING_SCHEMA = "g6-camera-end-v1", CR.READING_SCHEMA
SEEN_SOLVED, SEEN_NOT_SOLVED, ILLEGAL, NOT_READ = "SEEN_SOLVED", "SEEN_NOT_SOLVED", "ILLEGAL", "NOT_READ"
WORDS = (SEEN_SOLVED, SEEN_NOT_SOLVED, ILLEGAL, NOT_READ)
FIELDS = {"schema", "exp", "tid", "attempt", "ticket", "stand_in", "requests", "pictures", "moments", "reading_sha256", "word", "error"}
BLOCK = {"end_sha256", "word", "reading_sha256", "read_state", "views", "error", "stand_in", "kept"}
COMPARED = ("word", "read_state", "views", "stand_in", "kept")             # with the repeat run: what was seen, not hashes and tickets
RULE = "reported beside the verdict"                                       # variant (a) of the page. Variant (b), "needed for a pass", is not built
OPEN = "how the reading at the end of a solve counts: PROPOSAL (reported beside the verdict); the user has not answered"
NAMES = r"request_[12]\.json|reading\.json|END\.json|picture_[12]_([1-9]|1[0-6])\.(png|txt)"


def folder(out: Path) -> Path:
    """Beside the run folder and beside the folder of the starts: both are checked for unknown files."""
    out = Path(out)
    return out.with_name(out.name + "_camera_end")


def attempt_folder(out: Path, key: tuple, n: int) -> Path:
    return folder(out) / f"{key[0]}__{key[1]}__attempt{n}"


def word_of(reading: dict | None) -> str:
    """From the stored reading alone. Here a solved cube is the good case, so this never uses ``g6_camera_start.nothing_to_solve``."""
    if reading is None:
        return NOT_READ
    s = CR.said(reading)
    if s["label"] != "KNOWN" or s["state"] is None:
        return NOT_READ
    if not s["legal"]:
        return ILLEGAL
    return SEEN_SOLVED if CR.cube_of(s["state"]) == SOLVED else SEEN_NOT_SOLVED


def not_read(why: str, stand_in: bool, views: int = 0) -> dict:
    """The record's block when there is no ``END.json``."""
    return {"end_sha256": None, "word": NOT_READ, "reading_sha256": None, "read_state": None, "views": views, "error": why[:200], "stand_in": stand_in, "kept": False}


def _why(e: Exception) -> str:
    return f"{type(e).__name__}: {e}"[:200]


class EndSession(CR.Session):
    """The looks of ``g6_camera_run.Session`` (clean pictures, fixed form, leak search, every request and picture kept), in a folder of its own. There is nothing to plan."""

    def __init__(self, out, key: tuple, attempt: int, trial: dict, side):
        super().__init__(out, key, attempt, 0, trial, side)
        self.dir, self.before = attempt_folder(out, key, attempt), None
        self.error, self.block = None, None

    def look(self, *a, **k) -> bool:
        """True if no further view is needed: also when this view failed, because then there is nothing more to gain."""
        try:
            return super().look(*a, **k)
        except Exception as e:  # noqa: BLE001  (the tour is over; its record must not be lost)
            self.error = self.error or _why(e)
            return True

    def plan(self, moment):
        raise RuntimeError("the end of a solve has no plan")

    def read_end(self, *_a):
        raise RuntimeError("the end of a solve has no end of its own")

    def finish(self, moment) -> dict:
        if self.block is not None:
            raise RuntimeError("camera end: read once")
        stand_in, raw, state = bool(getattr(self.side, "STAND_IN", True)), None, None
        try:
            if self.error is None:
                if not self.views:
                    raise RuntimeError("no picture was taken")
                got = self.side.finish_reading(list(self.views))
                if set(got["fields"]) != set(CR.FIELDS):
                    raise RuntimeError(f"a reading must have the fields {CR.FIELDS}")
                raw = CR.canon({"schema": END_READING_SCHEMA, "pictures": self.pictures, "fields": got["fields"], "raw": got.get("raw")})
                word_of(json.loads(raw))
                self.moments[-1]["state_after"] = moment()["state_sha256"]
                CR.write_new(self.dir / "reading.json", raw)
        except Exception as e:  # noqa: BLE001
            self.error, raw = _why(e), None
        try:
            self.requests = [h for n, h in enumerate(self.requests, 1) if (self.dir / f"request_{n}.json").is_file()]           # one that the disk refused was never given to the reader
            reading = raw and json.loads(raw)
            end = {"schema": END_SCHEMA, "exp": self.key[0], "tid": self.key[1], "attempt": self.attempt, "ticket": self.ticket, "stand_in": stand_in, "requests": self.requests, "pictures": self.pictures,
                   "moments": self.moments, "reading_sha256": raw and CR.sha(raw), "word": word_of(reading), "error": self.error}
            text = CR.canon(end)
            state = reading and reading["fields"]["camera_observed_state"]
            CR.write_new(self.dir / "END.json", text)
            self.block = {"end_sha256": CR.sha(text), "word": end["word"], "reading_sha256": end["reading_sha256"], "read_state": state, "views": len(self.requests), "error": self.error, "stand_in": stand_in, "kept": True}
        except Exception as e:  # noqa: BLE001  (nothing that is not kept may say that something was seen)
            self.block = not_read(self.error or f"END.json: {_why(e)}", stand_in, len(self.requests))
        return self.block


def read_at_end(session: CR.Session, shots, moment) -> dict:
    """The block for the record. ``shots(n)`` gives (pictures, calibration_sha256, robot_joints, robot_belief) of view ``n``; it is asked for a second view only if the first was not enough. Never raises an ``Exception``:
    rendering, reader, disk and simulation may all fail, and the record of the tour is still written."""
    stand_in, e = bool(getattr(session.side, "STAND_IN", True)), None
    try:
        e = EndSession(session.out, session.key, session.attempt, session.trial, session.side)
        for n in range(1, CR.MAX_VIEWS + 1):
            try:
                given = shots(n)
                known = e.look(*given, moment)
            except Exception as x:  # noqa: BLE001
                e.error, known = e.error or _why(x), True
            if known:
                break
        return e.finish(moment)
    except Exception as x:  # noqa: BLE001
        return not_read(_why(x), stand_in, len(e.requests) if e else 0)


def block_for(session: CR.Session, broken: bool) -> dict:
    """What stands in every record of a camera solve, whether or not the cameras looked at the end."""
    if session.ended is not None:
        return session.ended
    return not_read("the start of this solve had failed: no tour" if session.failed is not None else "the program broke before the end" if broken else "the tour did not ask for the reading at the end",
                    bool(getattr(session.side, "STAND_IN", True)))


# ---- the first check (g6_integrity) --------------------------------------------------------------------------------------------------------------------------------------------------
def problems(out: Path, trial: dict, attempt: int, block: dict | None, start_ticket: str | None, last_state: str | None, last_time: float | None = None, start: dict | None = None) -> list[str]:
    """Do the files give what the record says? From the files alone. ``last_state``, ``last_time``: of the last reading of the pose log; the cameras must have looked at exactly this state, not earlier. None: not checked.
    ``start_ticket``, ``start``: of the start of this solve (``START.json``)."""
    if block is None:
        return ["the record does not say what the cameras saw at the end"]
    if not isinstance(block, dict) or set(block) != BLOCK:
        return ["camera_end in the record has other fields than agreed"]
    d = attempt_folder(out, (trial["exp"], trial["tid"]), attempt)
    have = {f.name for f in d.iterdir()} if d.is_dir() else set()
    if not block["kept"]:
        return [text for bad, text in [
            (block["word"] != NOT_READ or any(block[k] is not None for k in ("end_sha256", "reading_sha256", "read_state")), "the record says that END.json was not kept, and yet that something was seen"),
            ("END.json" in have, "the record says that END.json was not kept, but it is there"),
            (not block["views"] and bool(have - {"END.json"}), "there are files of a reading at the end that the record does not name")] if bad]
    if "END.json" not in have:
        return ["END.json is missing"]
    raw = (d / "END.json").read_bytes()
    e = json.loads(raw)
    if set(e) != FIELDS or e["schema"] != END_SCHEMA:
        return ["END.json has other fields than agreed"]
    reqs = sorted(f for f in have if re.fullmatch(r"request_[12]\.json", f))
    asked = [json.loads((d / f).read_bytes()) for f in reqs]
    bad_pictures, pictures = CR._picture_problems(d, have, asked, e["stand_in"], e["error"] is None)
    reading_raw = (d / "reading.json").read_bytes() if "reading.json" in have else None
    reading = reading_raw and json.loads(reading_raw)
    first = e["moments"][0] if e["moments"] else None
    named = [v["sha256"] for r in asked for v in r["views"]]
    return [text for bad, text in [
        (CR.sha(raw) != block["end_sha256"], "END.json is not the file that the record names"),
        ([e["exp"], e["tid"], e["attempt"]] != [trial["exp"], trial["tid"], attempt], "END.json belongs to another solve or attempt"),
        (any(block[k] != e[k] for k in ("word", "reading_sha256", "stand_in", "error")) or block["views"] != len(e["requests"]), "the record and END.json disagree"),
        (block["read_state"] != (reading and reading["fields"]["camera_observed_state"]), "the record names another state than the reading"),
        ([CR.sha((d / f).read_bytes()) for f in reqs] != e["requests"], "a request is missing, was added or was changed"),
        (bool(bad_pictures), "a picture is missing or not the one that was read"),
        (any(CS.form_problems(r) for r in asked), "a request has not the fixed form"),
        (any(CS.leaks(r, trial) for r in asked), "a request gives the scramble away"),
        (any(r.get("ticket") != e["ticket"] for r in asked) or e["ticket"] == start_ticket, "the end was asked with the ticket of the start, or with two tickets"),
        ((reading_raw and CR.sha(reading_raw)) != e["reading_sha256"], "the reading is missing, was added or was changed"),
        (e["error"] is None and (named != e["pictures"] or not named) or reading is not None and reading["pictures"] != e["pictures"], "the reading is not made from the pictures of its requests"),
        (e["word"] != word_of(reading) or e["error"] is not None and reading is not None, "the word does not follow from the reading"),
        (len(e["moments"]) != len(reqs) if e["error"] is None else len(e["moments"]) > len(reqs), "a view without its moment in the simulation"),
        (any(m["state_before"] != m["state_after"] for m in e["moments"]), "the simulated state changed while the camera was read"),
        (last_state is not None and first is not None and first["state_before"] != last_state, "the cameras did not look at the last state of the tour"),
        (last_time is not None and any(m["time"] < last_time for m in e["moments"]), "the cameras looked before the end of the tour"),
        (start is not None and first is not None and bool(named) and named == start["pictures"] and first["state_before"] != start["moments"][0]["state_before"], "the pictures of the start were shown again at the end"),
        (bool(have - {"END.json", "reading.json", *reqs} - pictures), "there is a file that the procedure does not write")] if bad]


def run_problems(out: Path, manifest: dict, begun: list[dict], recs: dict) -> list[str]:
    """Everything that makes a run INVALID because of its readings at the end. Nothing for a run from before they were built."""
    out, root = Path(out), folder(out)
    blocks = {k: r["g6"]["camera_end"] for k, r in recs.items() if isinstance(r.get("g6"), dict) and "camera_end" in r["g6"]}
    if not blocks and not root.exists():
        return []
    if not CS.is_camera(manifest):
        return ["camera end: a list of compiled plans has readings at the end"]
    by, tries = {(t["exp"], t["tid"]): t for t in manifest["trials"]}, {}
    for x in begun:
        tries[(x.get("exp"), x.get("tid"))] = tries.get((x.get("exp"), x.get("tid")), 0) + 1
    want = {attempt_folder(out, k, n).name: (k, n) for k, m in tries.items() if k in by for n in range(1, m + 1)}
    p = [f"{x.name}: belongs to no solve that was begun" for x in (sorted(root.iterdir()) if root.is_dir() else []) if x.name not in want]
    used: dict = {}
    for name, (k, n) in want.items():
        for f in (CR.attempt_folder(out, k, n) / "START.json", root / name / "END.json"):
            try:
                t = json.loads(f.read_bytes())["ticket"]
            except (OSError, ValueError, KeyError, TypeError):
                continue                             # missing or spoilt: said where the file is checked
            if t in used:
                p.append(f"{name}: a ticket was used twice (first in {used[t]})")
            used[t] = f"{f.parent.name}/{f.name}"
    for name, (k, n) in want.items():
        rec, d = recs.get(k) if n == tries[k] else None, root / name
        try:
            if rec is None:                          # broken off: only files of the procedure, whole or half written
                q = ["there is a file that the procedure does not write"] if d.is_dir() and any(not re.fullmatch(rf"{NAMES}|\.({NAMES})\.tmp", f.name) for f in d.iterdir()) else []
            elif k not in blocks:
                q = [] if rec.get("harness_exception") and not d.exists() else ["the record does not say what the cameras saw at the end, although this run reads there"]
            else:
                f = CR.attempt_folder(out, k, n) / "START.json"
                start = json.loads(f.read_bytes()) if f.is_file() else None
                m = None if rec.get("harness_exception") else CR._pose_moments(out, k)
                q = problems(out, by[k], n, blocks[k], None, None if m is None else str(m["state_sha256"][-1]), None if m is None else float(m["t"][-1]), start)
        except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError) as e:
            q = [f"unreadable ({_why(e)})"]
        p += [f"{k[1]} attempt {n}: {x}" for x in q]
    return [f"camera end: {x}" for x in p]


# ---- the verdict: beside it, never in it --------------------------------------------------------------------------------------------------------------------------------------------
def report(solves: dict) -> dict:
    """``solves``: {tid: {"word": word or None, "solved": is the cube really solved at the end (scorers), "passed": has the solve passed}}."""
    rows = {}
    for tid, s in solves.items():
        w = s["word"] or NOT_READ
        seen = w == SEEN_SOLVED
        rows[tid] = {**s, "word": w, "reading": "not read" if w in (NOT_READ, ILLEGAL) else "right" if seen == s["solved"] else "WRONG"}
    count = lambda f: sum(map(f, rows.values()))  # noqa: E731
    r = {"solves": rows, "n": len(rows), "passed": count(lambda r: r["passed"]), "passed_and_seen_solved": count(lambda r: r["passed"] and r["word"] == SEEN_SOLVED), "not_read": count(lambda r: r["reading"] == "not read"),
         "seen_solved_but_not_solved": sorted(t for t, r in rows.items() if r["word"] == SEEN_SOLVED and not r["solved"]), "solved_but_seen_not_solved": sorted(t for t, r in rows.items() if r["word"] == SEEN_NOT_SOLVED and r["solved"]),
         "rule": RULE, "note": "what the cameras saw at the end is reported beside the verdict and does not change it"}
    r["statement"] = (f"Cameras at the end ({RULE}; a proposal, the user has not answered how it counts): {r['passed']} of {r['n']} solves passed by the simulation's state; the cameras saw {r['passed_and_seen_solved']} of these solved. "
                      f"Not read: {r['not_read']}. SEEN AS SOLVED BUT NOT SOLVED: {r['seen_solved_but_not_solved'] or 'none'}. Solved but seen as not solved: {r['solved_but_seen_not_solved'] or 'none'}.")
    return r


def verdict_report(recs: dict, per: dict) -> dict | None:
    """Made after everything is decided. ``per``: the verdict's rows. None if no record of this run has a reading at the end. Solves in which our program broke are left out, as in the report of the starts."""
    blocks = {k[1]: r["g6"]["camera_end"] for k, r in recs.items() if isinstance(r.get("g6"), dict) and isinstance(r["g6"].get("camera_end"), dict) and not r.get("harness_exception")}
    if not any(isinstance(r.get("g6"), dict) and "camera_end" in r["g6"] for r in recs.values()):
        return None
    return report({t: {"word": b.get("word"), "solved": bool(per[t].get("colour_solved")), "passed": bool(per[t].get("pass"))} for t, b in blocks.items()})


def comparable(block):
    """For the repeat run. PROPOSAL: the word and the state seen must be the same; hashes, tickets and the wording of an error are not compared."""
    return {k: block.get(k) for k in COMPARED} if isinstance(block, dict) else block
