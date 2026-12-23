"""D59 W-12: registered trial lists of the closed-loop stages S7 and S8b (DEVELOPMENT; UNSCORED; 2026-12-22).

Plan sections 3.1 (S7) and 3.4 (S8b):
  S7    4 clean tours and 8 fault tours (CF1-CF8), development conditions, no reserve
  S8b   12 clean tours, 24 fault tours (CF1-CF8, three each) and one reserve tour per fault tour. Each third of the clean tours
        and each repeat of a fault uses one held-out setting

A trial holds its three hidden turns (``hidden``). They are given to the executor's hidden part only. Tour seeds are assigned
after the G4 sign-off (plan section 3.4), so REGISTERED lists are refused here and ``seed`` is null.
"""
from __future__ import annotations

from rubiknetic.cube_logic import parse, to_string

import offline_list as OL
import reading_log as RL

LIST_SCHEMA = "d59-g5-loop-list-v1"
FAULTS = tuple(f"CF{k}" for k in range(1, 9))
SETTINGS = ("scene_appearance", "camera_placement", "sensor")
SHAPE = {"S7": {"clean": 4, "repeats": 1, "reserve": False}, "S8b": {"clean": 12, "repeats": 3, "reserve": True}}
FIELDS = ("tid", "cell", "fault", "setting", "replaces", "hidden", "seed")
CONFIG = {"max_starts": 6, "min_free_mem_gb": 4.0}


def rows(stage: str) -> list[dict]:
    """The trials of a stage without their turns."""
    s = SHAPE[stage]
    development = stage == "S7"
    out = [{"tid": f"{stage}-C{i + 1:02d}", "cell": "clean", "fault": None,
            "setting": "development" if development else SETTINGS[i * 3 // s["clean"]], "replaces": None} for i in range(s["clean"])]
    faults = [{"tid": f"{stage}-{f}-{r + 1}", "cell": "fault", "fault": f,
               "setting": "development" if development else SETTINGS[r], "replaces": None}
              for r in range(s["repeats"]) for f in FAULTS]
    out += faults
    if s["reserve"]:
        out += [{**t, "tid": t["tid"] + "R", "cell": "reserve", "replaces": t["tid"]} for t in faults]
    return out


def build(stage: str, data: str, hidden: list[str]) -> dict:
    if data == OL.REGISTERED:
        raise PermissionError("tour seeds are assigned after the G4 sign-off; no registered list can be built yet")
    if data != OL.MADE_UP:
        raise ValueError(data)
    base = rows(stage)
    if len(hidden) != len(base):
        raise ValueError(f"{stage} needs {len(base)} hidden sequences, got {len(hidden)}")
    trials = [{**t, "hidden": to_string(parse(h)), "seed": None} for t, h in zip(base, hidden)]
    doc = {"schema": LIST_SCHEMA, "stage": stage, "data": data, "config": dict(CONFIG), "trials": trials}
    probs = problems(doc)
    if probs:
        raise ValueError("; ".join(probs))
    return doc


def problems(doc) -> list[str]:
    """Everything that makes a list differ from the plan's shape."""
    if not isinstance(doc, dict) or set(doc) != {"schema", "stage", "data", "config", "trials"} or doc["schema"] != LIST_SCHEMA:
        return ["not a closed-loop trial list"]
    if doc["stage"] not in SHAPE:
        return [f"unknown stage {doc['stage']!r}"]
    out = []
    want = rows(doc["stage"])
    got = doc["trials"]
    if not isinstance(got, list) or any(not isinstance(t, dict) or set(t) != set(FIELDS) for t in got):
        return ["a trial has wrong fields"]
    if [{k: t[k] for k in want[0]} for t in got] != want:
        out.append("trials, order, faults or settings differ from the plan")
    if doc["config"] != CONFIG:
        out.append("config differs")
    for t in got:
        try:
            m = parse(t["hidden"])
        except (ValueError, AttributeError):
            m = []
        if len(m) != 3 or RL.UNKNOWN in str(t["hidden"]) or OL.facelets_after(m) == "".join(OL.facelets_after([])):
            out.append(f"{t['tid']}: hidden part is not three turns that change the cube")
        if (t["seed"] is None) != (doc["data"] == OL.MADE_UP):
            out.append(f"{t['tid']}: seed does not fit the kind of data")
    if len({t["hidden"] for t in got}) != len(got):
        out.append("a hidden sequence appears twice")
    return out


def sha256(doc: dict) -> str:
    return RL.sha256(RL.canonical(doc))


def primary(doc: dict) -> list[dict]:
    return [t for t in doc["trials"] if t["cell"] != "reserve"]


def reserve_of(doc: dict, tid: str) -> dict | None:
    return next((t for t in doc["trials"] if t["replaces"] == tid), None)
