"""D59 W-12: registered trial lists of the closed-loop stages S7 and S8b (DEVELOPMENT; UNSCORED; revision 5, 2026-12-24).

Plan sections 3.1 (S7) and 3.4 (S8b):
  S7    4 clean tours and 8 fault tours (CF1-CF8), development conditions, no reserve
  S8b   12 clean tours, 24 fault tours (CF1-CF8, three each) and one reserve tour per fault tour. Each third of the clean tours
        and each repeat of a fault uses one held-out setting

A trial holds its three hidden turns (``hidden``). They are given to the executor's hidden part only. Tour seeds are assigned
after the G4 sign-off (plan section 3.4), so REGISTERED lists are refused here and ``seed`` is null. A registered list also names the pinned form
(``form``: SHA-256 of ``registered_form.json``); a made-up list has no such field.

Every trial also names its conditions (revision 4), so that a scorer can compare them with what was recorded:
  sensor       {level, wb_error [r, g, b], corner_darkening, dark_offset_dn}, all four always written out; null only for made-up data
  calibration  {file, sha256} of the S1 calibration of the rig of this tour; null only for made-up data
  first_plan   {file, sha256} of the compiled plan of the hidden part (2027-01-01, D63 section 2: the judge compares the plan file with the registered list); null only for made-up data
``condition_problems`` holds the plan's rules for registered lists: noise level nominal everywhere; the sensor group inside section 3.3's ranges, red and blue in opposite
directions (decided 2026-12-23), all other tours with the level's own values; one common calibration, and for each rig of the camera-placement group one of its own.
"""
from __future__ import annotations

from rubiknetic.cube_logic import parse, to_string

import offline_list as OL
import reading_log as RL
from frame_store import SENSOR_SETTING, setting_of

LIST_SCHEMA = "d59-g5-loop-list-v3"          # v3: the plan of the hidden part
FAULTS = tuple(f"CF{k}" for k in range(1, 9))
SETTINGS = ("scene_appearance", "camera_placement", "sensor")
SHAPE = {"S7": {"clean": 4, "repeats": 1, "reserve": False}, "S8b": {"clean": 12, "repeats": 3, "reserve": True}}
FIELDS = ("tid", "cell", "fault", "setting", "replaces", "hidden", "seed", "sensor", "calibration", "first_plan")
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


def build(stage: str, data: str, hidden: list[str], conditions: dict | None = None) -> dict:
    """``conditions``: {tid: {"sensor": ..., "calibration": ...}} for made-up lists; what is not named is null."""
    if data == OL.REGISTERED:
        raise PermissionError("tour seeds are assigned after the G4 sign-off; no registered list can be built yet")
    if data != OL.MADE_UP:
        raise ValueError(data)
    base = rows(stage)
    if len(hidden) != len(base):
        raise ValueError(f"{stage} needs {len(base)} hidden sequences, got {len(hidden)}")
    trials = [{**t, "hidden": to_string(parse(h)), "seed": None, "sensor": None, "calibration": None, "first_plan": None, **(conditions or {}).get(t["tid"], {})}
              for t, h in zip(base, hidden)]
    doc = {"schema": LIST_SCHEMA, "stage": stage, "data": data, "config": dict(CONFIG), "trials": trials}
    probs = problems(doc)
    if probs:
        raise ValueError("; ".join(probs))
    return doc


def problems(doc) -> list[str]:
    """Everything that makes a list differ from the plan's shape."""
    if not isinstance(doc, dict) or set(doc) - {"form"} != {"schema", "stage", "data", "config", "trials"} or doc["schema"] != LIST_SCHEMA:
        return ["not a closed-loop trial list"]
    f = doc.get("form")
    if ("form" in doc) != (doc["data"] == OL.REGISTERED) or ("form" in doc and not (isinstance(f, str) and len(f) == 64 and not set(f) - set("0123456789abcdef"))):
        return ["a registered list, and only that, names the SHA-256 of the registered form"]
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
    return out + condition_problems(got, doc["data"] == OL.REGISTERED)


def _sensor_ok(s) -> bool:
    if not isinstance(s, dict) or set(s) != {"level", *SENSOR_SETTING}:
        return False
    try:
        return setting_of(s) == s
    except (KeyError, TypeError, ValueError):
        return False


def _held_out(s: dict) -> bool:
    """Plan section 3.3, sensor group: 10-15 % white-balance error, red and blue in opposite directions, green right; 20-30 % darker corners; offset 5 DN."""
    r, g, b = (round(x - 1, 9) for x in s["wb_error"])
    return g == 0 and r * b < 0 and all(0.10 <= abs(x) <= 0.15 for x in (r, b)) and 0.20 <= s["corner_darkening"] <= 0.30 and s["dark_offset_dn"] == 5.0


def _file_ok(c) -> bool:
    return isinstance(c, dict) and set(c) == {"file", "sha256"} and isinstance(c["file"], str) and c["file"] == c["file"].replace("\\", "/").split("/")[-1] and \
        c["file"] not in ("", ".", "..") and isinstance(c["sha256"], str) and len(c["sha256"]) == 64 and not set(c["sha256"]) - set("0123456789abcdef")


def condition_problems(trials: list[dict], registered: bool) -> list[str]:
    out, files, plans = [], {}, {}
    for t in trials:
        s, c, p = t["sensor"], t["calibration"], t["first_plan"]
        if p is None and registered:
            out.append(f"{t['tid']}: no plan of the hidden part")
        elif p is not None and not _file_ok(p):
            out.append(f"{t['tid']}: the plan of the hidden part needs a file name and a SHA-256")
        elif p is not None and (p["file"] in plans or p["sha256"] in plans.values()):
            out.append(f"{t['tid']}: its plan of the hidden part is named for another tour as well")
        elif p is not None:
            plans[p["file"]] = p["sha256"]
        if s is None and registered:
            out.append(f"{t['tid']}: no sensor setting")
        elif s is not None and not _sensor_ok(s):
            out.append(f"{t['tid']}: sensor setting")
        elif registered and s["level"] != "nominal":
            out.append(f"{t['tid']}: the noise level is not nominal")
        elif registered and not (_held_out(s) if t["setting"] == "sensor" else s == setting_of({"level": "nominal"})):
            out.append(f"{t['tid']}: the sensor setting does not fit the group {t['setting']}")
        if c is None:
            if registered:
                out.append(f"{t['tid']}: no calibration")
            continue
        if not _file_ok(c):
            out.append(f"{t['tid']}: calibration needs a file name and a SHA-256")
        elif files.setdefault(c["file"], c["sha256"]) != c["sha256"]:
            out.append(f"{t['tid']}: {c['file']} is named with two different hashes")
    if registered and not out:
        moved = [t["calibration"]["sha256"] for t in trials if t["setting"] == "camera_placement" and t["cell"] != "reserve"]
        rest = {t["calibration"]["sha256"] for t in trials if t["setting"] != "camera_placement"}
        if len(set(moved)) != len(moved) or len(rest) != 1 or rest & {t["calibration"]["sha256"] for t in trials if t["setting"] == "camera_placement"}:
            out.append("one common calibration, and one of its own for each rig of the camera-placement group")
    return out


def calibrations(doc: dict) -> dict:
    """{file: SHA-256} of all calibrations that the list names."""
    return {t["calibration"]["file"]: t["calibration"]["sha256"] for t in doc["trials"] if t["calibration"]}


def first_plans(doc: dict) -> dict:
    """{file: SHA-256} of the plans of the hidden parts that the list names."""
    return {t["first_plan"]["file"]: t["first_plan"]["sha256"] for t in doc["trials"] if t["first_plan"]}


def sha256(doc: dict) -> str:
    return RL.sha256(RL.canonical(doc))


def primary(doc: dict) -> list[dict]:
    return [t for t in doc["trials"] if t["cell"] != "reserve"]


def reserve_of(doc: dict, tid: str) -> dict | None:
    return next((t for t in doc["trials"] if t["replaces"] == tid), None)
