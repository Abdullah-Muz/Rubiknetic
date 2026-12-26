"""The reading at the END of a camera solve (UNSCORED; PROPOSAL; NOT CONNECTED; G6_END_READING_2026-12-26.md). First part: the reading itself, its files, its check, and its place in the report.

After the last operation the tour, still in the same simulation, would call
    e = EndSession(out, key, attempt, trial, side);  e.look(pictures, calibration_sha256, robot_joints, robot_belief, moment)  once or twice;  block = e.finish(moment)
and put ``block`` into the record as ``g6.camera_end``.

* The reader is asked in exactly the form of the start, with a new ticket. **It is not told that this is the end,** nor what was read or planned before.
* Whatever goes wrong here becomes the word NOT_READ. The tour is over by then; its record is never lost through this.
* The word says what the cameras saw. **It decides nothing:** whether a solve has passed is decided by the scorers as before. The two are compared only in the report."""
from __future__ import annotations

import json
from pathlib import Path

import g6_camera_run as CR
import g6_camera_start as CS
from rubiknetic.cube_logic import SOLVED

END_SCHEMA, END_READING_SCHEMA = "g6-camera-end-v1", CR.READING_SCHEMA
SEEN_SOLVED, SEEN_NOT_SOLVED, ILLEGAL, NOT_READ = "SEEN_SOLVED", "SEEN_NOT_SOLVED", "ILLEGAL", "NOT_READ"
WORDS = (SEEN_SOLVED, SEEN_NOT_SOLVED, ILLEGAL, NOT_READ)
FIELDS = {"schema", "exp", "tid", "attempt", "ticket", "stand_in", "requests", "pictures", "moments", "reading_sha256", "word", "error"}


def folder(out: Path) -> Path:
    """Beside the run folder and beside the folder of the starts: both are checked for unknown files."""
    out = Path(out)
    return out.with_name(out.name + "_camera_end")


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


class EndSession(CR.Session):
    """The looks of ``g6_camera_run.Session`` (clean pictures, fixed form, leak search, every request and picture kept), in a folder of its own. There is nothing to plan."""

    def __init__(self, out, key: tuple, attempt: int, trial: dict, side):
        super().__init__(out, key, attempt, 0, trial, side)
        self.dir, self.before = folder(out) / f"{key[0]}__{key[1]}__attempt{attempt}", None
        self.error, self.block = None, None

    def look(self, *a, **k) -> bool:
        """True if no further view is needed: also when this view failed, because then there is nothing more to gain."""
        try:
            return super().look(*a, **k)
        except Exception as e:  # noqa: BLE001  (the tour is over; its record must not be lost)
            self.error = self.error or f"{type(e).__name__}: {e}"[:200]
            return True

    def plan(self, moment):
        raise RuntimeError("the end of a solve has no plan")

    def finish(self, moment) -> dict:
        if self.block is not None:
            raise RuntimeError("camera end: read once")
        raw = None
        try:
            if self.error is None:
                if not self.views:
                    raise RuntimeError("no picture was taken")
                got = self.side.finish_reading(list(self.views))
                if set(got["fields"]) != set(CR.FIELDS):
                    raise RuntimeError(f"a reading must have the fields {CR.FIELDS}")
                raw = CR.canon({"schema": END_READING_SCHEMA, "pictures": self.pictures, "fields": got["fields"], "raw": got.get("raw")})
                word_of(json.loads(raw))
                CR.write_new(self.dir / "reading.json", raw)
        except Exception as e:  # noqa: BLE001
            self.error, raw = f"{type(e).__name__}: {e}"[:200], None
        if self.moments:
            self.moments[-1]["state_after"] = moment()["state_sha256"]
        end = {"schema": END_SCHEMA, "exp": self.key[0], "tid": self.key[1], "attempt": self.attempt, "ticket": self.ticket, "stand_in": bool(getattr(self.side, "STAND_IN", True)), "requests": self.requests,
               "pictures": self.pictures, "moments": self.moments, "reading_sha256": raw and CR.sha(raw), "word": word_of(raw and json.loads(raw)), "error": self.error}
        text = CR.canon(end)
        self.block = {"end_sha256": CR.sha(text), "word": end["word"], "reading_sha256": end["reading_sha256"], "views": len(self.requests), "error": self.error, "stand_in": end["stand_in"], "kept": True}
        try:
            CR.write_new(self.dir / "END.json", text)
        except OSError as e:
            self.block.update(kept=False, error=self.error or f"{type(e).__name__}: END.json could not be written")
        return self.block


# ---- the check afterwards ------------------------------------------------------------------------------------------------------------------------------------------------------------
def problems(out: Path, trial: dict, attempt: int, block: dict | None, start_ticket: str | None, last_state: str | None) -> list[str]:
    """Do the files give what the record says? From the files alone. ``last_state``: fingerprint of the last reading of the pose log; the cameras must have looked at exactly this state. None: not checked.
    ``start_ticket``: that of the start."""
    if block is None:
        return ["the record does not say what the cameras saw at the end"]
    d = folder(out) / f"{trial['exp']}__{trial['tid']}__attempt{attempt}"
    have = {f.name for f in d.iterdir()} if d.is_dir() else set()
    if not block.get("kept"):
        return [] if "END.json" not in have and block.get("word") == NOT_READ else ["the record says that END.json was not kept, but it is there, or something was read all the same"]
    if "END.json" not in have:
        return ["END.json is missing"]
    raw = (d / "END.json").read_bytes()
    e = json.loads(raw)
    p = [] if CR.sha(raw) == block.get("end_sha256") else ["END.json is not the file that the record names"]
    if set(e) != FIELDS or e["schema"] != END_SCHEMA:
        return [*p, "END.json has other fields than agreed"]
    if [e["exp"], e["tid"], e["attempt"]] != [trial["exp"], trial["tid"], attempt]:
        p.append("END.json belongs to another solve or attempt")
    p += [f"{k} in the record is not that of END.json" for k in ("word", "reading_sha256", "stand_in") if block.get(k) != e[k]]
    reqs = sorted(f for f in have if f.startswith("request_"))
    asked = [json.loads((d / f).read_bytes()) for f in reqs]
    if [CR.sha((d / f).read_bytes()) for f in reqs] != e["requests"] or len(reqs) > CR.MAX_VIEWS:
        p.append("a request is missing, was added or was changed")
    more, pictures = CR._picture_problems(d, have, asked, e["stand_in"], e["error"] is None)
    p += more + [f"a request has not the fixed form: {x}" for r in asked for x in CS.form_problems(r)] + [f"a request gives the scramble away: {x}" for r in asked for x in CS.leaks(r, trial)]
    if any(r["ticket"] != e["ticket"] for r in asked) or e["ticket"] == start_ticket:
        p.append("the end was asked with the ticket of the start, or with two tickets")
    reading = json.loads((d / "reading.json").read_bytes()) if "reading.json" in have else None
    if (reading is None) != (e["reading_sha256"] is None) or reading is not None and CR.sha((d / "reading.json").read_bytes()) != e["reading_sha256"]:
        p.append("the reading is missing, was added or was changed")
    elif reading is not None and (reading["pictures"] != e["pictures"] or [v["sha256"] for r in asked for v in r["views"]] != e["pictures"] or not e["pictures"]):
        p.append("the reading is not made from the pictures of its requests")
    if e["word"] != word_of(reading) or e["error"] is not None and e["word"] != NOT_READ:
        p.append(f"the word {e['word']} does not follow from the reading")
    if len(e["moments"]) > len(reqs) or e["error"] is None and len(e["moments"]) != len(reqs):
        p.append("a view without its moment in the simulation")
    if any(m["state_before"] != m["state_after"] for m in e["moments"]):
        p.append("the simulated state changed while the camera was read")
    if last_state is not None and e["moments"] and e["moments"][0]["state_before"] != last_state:
        p.append("the cameras did not look at the last state of the tour")
    strange = have - {"END.json", "reading.json", *reqs} - pictures
    return p + ([f"files the procedure does not write: {sorted(strange)}"] if strange else [])


# ---- the report -------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def report(solves: dict) -> dict:
    """``solves``: {tid: {"word": word or None, "solved": is the cube really solved at the end (scorers), "passed": has the solve passed}}. Beside the verdict, never in it."""
    rows = {}
    for tid, s in solves.items():
        w = s["word"] or NOT_READ
        seen = w == SEEN_SOLVED
        rows[tid] = {**s, "word": w, "reading": "not read" if w in (NOT_READ, ILLEGAL) else "right" if seen == s["solved"] else "WRONG"}
    count = lambda f: sum(map(f, rows.values()))  # noqa: E731
    return {"solves": rows, "n": len(rows), "passed": count(lambda r: r["passed"]), "passed_and_seen_solved": count(lambda r: r["passed"] and r["word"] == SEEN_SOLVED), "not_read": count(lambda r: r["reading"] == "not read"),
            "seen_solved_but_not_solved": sorted(t for t, r in rows.items() if r["word"] == SEEN_SOLVED and not r["solved"]), "solved_but_seen_not_solved": sorted(t for t, r in rows.items() if r["word"] == SEEN_NOT_SOLVED and r["solved"]),
            "note": "what the cameras saw at the end is reported beside the verdict and does not change it"}
