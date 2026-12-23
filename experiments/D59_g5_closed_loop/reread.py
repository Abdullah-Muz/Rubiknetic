"""D59 revision 3: the verdict's own reading of the saved frames (verdict side; DEVELOPMENT; UNSCORED; 2026-12-23).

``reread(rec, path, reader)`` opens the frames of one tour, applies the sensor noise again, runs the reader, and compares the result with what
the robot's runtime logged: every view, the fused view, the evidence class and the measured slip. Returns the problems and, per check point, the
cameras whose clean frame had been seen before in this tour (a frozen camera). The re-scorer has its own version of all this.
"""
from __future__ import annotations

import hashlib
import json
import zlib
from pathlib import Path

import numpy as np

import loop_records as LR
import reading_log as RL
from frame_store import deliver, image_sha256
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
    """Per check point: {"scene", "time", "pictures": {(view, camera): Picture or None}, "clean": {(view, camera): hash}}."""
    out: list[dict] = []
    last = -1.0
    for line, payload in entries(path):
        if line["entry"] == "scene":
            if line["k"] != len(out) or line["sim_time"] <= last:
                raise FrameError("check points are not counted up, or time does not go on")
            out.append({"scene": line["data"], "time": line["sim_time"], "pictures": {}, "clean": {}})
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


def reread(rec: dict, path: Path, reader) -> dict:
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
