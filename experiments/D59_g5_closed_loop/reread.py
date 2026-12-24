"""D59 revision 4: the verdict's own reading of the saved frames (verdict side; DEVELOPMENT; UNSCORED; 2026-12-24).

``reread(rec, path, reader, trial)`` opens the frames of one tour, applies the sensor noise again, runs the reader, and compares the result with what
the robot's runtime logged: every view, the fused view, the evidence class and the measured slip. Returns the problems and, per check point, the
cameras whose clean frame had been seen before in this tour (a frozen camera).

With ``trial`` (the row of the registered list) it also compares the conditions: the sensor setting of EVERY frame, also of metering frames; the
noise keys (none used twice, one fixed pattern per camera); the calibration that the runtime loaded; the times of the checks. ``truth``: the
simulator's own slip per check. The re-scorer has its own version of all this.
"""
from __future__ import annotations

import hashlib
import json
import zlib
from pathlib import Path

import numpy as np

import loop_records as LR
import reading_log as RL
from frame_store import deliver, image_sha256, setting_of
from frozen_reader import Picture

TOL_MM, TOL_DEG = 0.01, 0.01


class FrameError(ValueError):
    """The frame file is damaged or not in the format."""


def entries(path: Path):
    """(line, payload) of every entry; checks the hash chain."""
    raw, i, h = Path(path).read_bytes(), 0, hashlib.sha256()
    while i < len(raw):
        j = raw.find(b"\n", i)
        try:
            line = json.loads(raw[i:j] if j > 0 else b"")
            n = int(line["bytes"])
        except (ValueError, KeyError, TypeError) as e:
            raise FrameError("an entry cannot be read") from e
        if line.get("prev") != h.hexdigest() or j + 1 + n > len(raw):
            raise FrameError("the hash chain is broken")
        h.update(raw[i:j + 1 + n])
        yield line, raw[j + 1:j + 1 + n]
        i = j + 1 + n


def load(path: Path) -> list[dict]:
    """Per check point: {"scene", "time", "pictures": {(view, camera): Picture or None}, "clean": {(view, camera): hash},
    "sensors": [(camera, sensor)] of every frame, "truth": the simulator's slip or None}."""
    out: list[dict] = []
    last = -1.0
    for line, payload in entries(path):
        if line["entry"] == "scene":
            if line["k"] != len(out) or line["sim_time"] <= last:
                raise FrameError("check points are not counted up, or time does not go on")
            out.append({"scene": line["data"], "time": line["sim_time"], "pictures": {}, "clean": {}, "sensors": [], "truth": line.get("truth")})
        elif not out or line["k"] != len(out) - 1 or line["sim_time"] < out[-1]["time"]:
            raise FrameError("a frame that belongs to no check point")
        elif line["entry"] == "none":
            out[-1]["pictures"][(line["view"], line["camera"])] = None
        elif line["entry"] == "frame":
            clean = np.frombuffer(zlib.decompress(payload), line["dtype"]).reshape(line["shape"])
            if image_sha256(clean) != line["clean_sha256"]:
                raise FrameError("a frame does not have its hash")
            seen = deliver(clean, line["sensor"])
            if image_sha256(seen) != line["seen_sha256"]:
                raise FrameError("the delivered picture cannot be made again")
            key = (line["view"], line["camera"])
            out[-1]["sensors"].append((line["camera"], line["sensor"]))
            out[-1]["pictures"][key] = Picture(seen, line["seen_sha256"], line["exposure"], line["pixel_format"])
            out[-1]["clean"][key] = line["clean_sha256"]
        else:
            raise FrameError("an unknown entry")
        last = line["sim_time"]
    return out


def read_check(check: dict, reader) -> dict:
    """{"view1", "view2", "fused", "reads", "whole"}: one check point read again. ``whole``: every camera of a view has an entry."""
    reads, whole = {}, True
    for v in (1, 2):
        pics = {cam: check["pictures"][(v, cam)] for cam in RL.CAMERAS if (v, cam) in check["pictures"]}
        if pics:
            whole = whole and set(pics) == set(RL.CAMERAS)
            reads[v] = reader.read({cam: pics.get(cam) for cam in RL.CAMERAS}, check["scene"])
    return {"view1": reads[1].view if 1 in reads else None, "view2": reads[2].view if 2 in reads else None,
            "fused": reader.fused(reads[1], reads[2]) if len(reads) == 2 else None, "reads": reads, "whole": whole}


def condition_problems(rec: dict, checks: list[dict], trial: dict) -> list[str]:
    """What was registered for this tour against what the frames and the record show."""
    out, want, used, pattern = [], setting_of(trial["sensor"]), set(), {}
    for k, c in enumerate(checks):
        for cam, s in c["sensors"]:
            if setting_of(s) != want:
                out.append(f"point {k}: {cam} has another sensor setting than the registered one")
                break
            if s is None:
                continue
            frame, fixed = json.dumps(s["frame_key"]), json.dumps(s["pattern_key"])
            if frame in used:
                out.append(f"point {k}: {cam} has the noise of an earlier frame")
            used.add(frame)
            if pattern.setdefault(cam, fixed) != fixed:
                out.append(f"point {k}: {cam} has another fixed pattern than before")
    if len(set(pattern.values())) != len(pattern):
        out.append("two cameras have the same fixed pattern")
    if rec["runtime"].get("calibration") != (trial["calibration"] or {}).get("sha256"):
        out.append("the runtime did not load the calibration registered for this tour")
    pts = rec["runtime"]["points"]
    for k, (c, p) in enumerate(zip(checks, pts)):
        if abs(c["time"] - p["sim_time"]) > 1e-6:
            out.append(f"point {k}: the time of the frames is not the time of the check")
        if p["kind"] == "post_turn" and k and p["sim_time"] - pts[k - 1]["sim_time"] < LR.TURN_S:
            out.append(f"point {k}: a turn in less than {LR.TURN_S:g} s")
        t = c["truth"]
        if not isinstance(t, dict) or not isinstance(t.get("slip"), list) or len(t["slip"]) != 2:
            out.append(f"point {k}: the simulator's own slip is not logged")
    return out


def reread(rec: dict, path: Path, reader, trial: dict | None = None) -> dict:
    out = {"problems": [], "stale": []}
    say = out["problems"].append
    rt, info = rec["runtime"], rec.get("frames")
    pts = rt["points"]
    path = Path(path)
    if not isinstance(info, dict) or not path.exists():
        say("no frames of this tour")
        return out
    if hashlib.sha256(path.read_bytes()).hexdigest() != info.get("sha256"):
        say("the frames are not those of the record")
        return out
    try:
        checks = load(path)
    except (FrameError, zlib.error, ValueError, KeyError) as e:
        say(f"frames: {e}")
        return out
    if len(checks) != len(pts):
        say(f"{len(checks)} check points with frames, {len(pts)} in the record")
        return out
    if trial is not None:
        for p in condition_problems(rec, checks, trial):
            say(p)
        out["truth"] = [(c["truth"] or {}).get("slip") for c in checks]
    where = LR.grasps(rt)
    seen, reference, n_turn = set(), {}, 0
    for k, (c, p, d) in enumerate(zip(checks, pts, rt["readings"])):
        out["stale"].append({(v, cam) for (v, cam), h in c["clean"].items() if (cam, h) in seen})
        seen |= {(cam, h) for (_, cam), h in c["clean"].items()}
        got = read_check(c, reader)
        reads, fused = got["reads"], got["fused"]
        if not got["whole"]:
            say(f"point {k}: not every camera has an entry")
        for v in RL.VIEWS:
            if got[v] != d[v]:
                say(f"point {k}: {v} is not what the frames give")
        if 1 not in reads:
            say(f"point {k}: no frames")
            continue
        post = p["kind"] == "post_turn"
        n_turn += post
        ev = reader.evidence(p["kind"], p["expected"], pts[k - 1]["expected"] if post else None, rt["commanded"][n_turn - 1] if post else None,
                             reads[1], fused)
        if ev != p["evidence"]:
            say(f"point {k}: the evidence class is {ev}, not {p['evidence']}")
        g, now = where[k][0], reads[1]
        change = reader.slip(reference[g], now) if g in reference else None
        if g not in reference and reader.has_pose(now):
            reference[g] = now
        if p["slip"] in ("OK", "SLIP"):
            if change is None or abs(change[0] - p["slip_mm"]) > TOL_MM or abs(change[1] - p["slip_deg"]) > TOL_DEG:
                say(f"point {k}: the frames give another slip")
        elif p["slip"] == "UNKNOWN" and change is not None:
            say(f"point {k}: slip UNKNOWN, but the frames give a measurement")
    return out
