"""D59 revision 3: MADE-UP pictures and a made-up reader for the closed-loop tests (2026-12-23). No picture of a cube is involved.

A made-up picture is a row of bytes that says what the reader will find in it. Every camera shows three faces, every face is shown by two cameras,
so one lost camera loses no face. ``FakeReader`` has the parts of ``frozen_reader.FrozenReader``. It shows that verdict and re-scorer read again and
compare; it says nothing about how well real pictures are read.
"""
from __future__ import annotations

import json

import numpy as np

import reading_log as RL
from frame_store import image_sha256
from frozen_reader import Picture, Read

SEES = dict(zip(RL.CAMERAS, ("URF", "DLB", "ULB", "DRF")))


def _seen(camera: str, conf: str) -> str:
    return "".join(c if "URFDLB"[i // 9] in SEES[camera] else "?" for i, c in enumerate(conf))


def pictures(tag, label: str, reason: str, state: str | None, conf: str, *, slip=(0.0, 0.0), trouble: str | None = None, lost=()) -> dict:
    """{camera: made-up picture}. ``tag`` makes the pictures of one check point unique; ``trouble``: layer_off / wrong_pose; ``lost``: dead cameras."""
    out = {}
    for c in RL.CAMERAS:
        d = {"tag": [*map(str, tag), c], "label": label, "reason": reason, "state": state, "letters": _seen(c, conf), "slip": list(slip),
             "trouble": trouble}
        out[c] = None if c in lost else np.frombuffer(json.dumps(d, sort_keys=True).encode(), np.uint8)
    return out


class FakeReader:
    name = "MADE-UP reader (tests only)"

    def read(self, pics: dict, scene: dict) -> Read:
        d = {c: json.loads(p.image.tobytes()) for c, p in pics.items() if p is not None}
        if not d:
            return Read(RL.view("UNKNOWN", "camera_fault", None, "?" * 54, "estimate"), None, pics, scene)
        first = next(iter(d.values()))
        conf = "".join(next((x["letters"][i] for x in d.values() if x["letters"][i] != "?"), "?") for i in range(54))
        per = [sum(x["letters"][i] != "?" for x in d.values()) for i in range(54)]
        cams = {c: None if p is None else {"sha256": p.sha256, "samples": sum(ch != "?" for ch in d[c]["letters"])} for c, p in pics.items()}
        label, reason, state = first["label"], first["reason"], first["state"]
        if label == "KNOWN" and sum(c == "?" and i % 9 != 4 for i, c in enumerate(conf)) > RL.MAX_GAPS:       # too few cameras left
            label, reason, state = "UNKNOWN", "too_many_unknown", None
        return Read(RL.view(label, reason, state, conf, "estimate", cams, per), first, pics, scene)

    def fused(self, one: Read, two: Read) -> dict:
        a, b = one.view["confident"], two.view["confident"]
        conf = "".join(x if x != "?" else y for x, y in zip(a, b))
        if "?" in conf or one.raw is None or two.raw is None:
            return RL.view("UNKNOWN", "view_conflict", None, "?" * 54, "none")
        return RL.view("KNOWN", "all_facelets_read_legal", conf, conf, "fused")

    def evidence(self, kind, expected, before, commanded, read, fused_view) -> str:
        if read.raw is None or expected is None:
            return "ABSTAIN"
        if read.raw["trouble"]:
            return "CONTRADICT"
        v = fused_view if fused_view is not None else read.view
        if v["label"] != "KNOWN":
            wrong = any(c not in ("?", e) for c, e in zip(v["confident"], expected))
            return "SUSPECT" if wrong else "ABSTAIN"
        return "CONFIRM" if v["state"] == expected else "CONTRADICT"

    def has_pose(self, read: Read) -> bool:
        return read.raw is not None

    usual_mm = 0.0                    # how far the made-up cube slides in every carry; tests set it

    def whole(self, reference: Read, now: Read):
        if reference.raw is None or now.raw is None:
            return None
        return tuple(round(abs(a - b), 3) for a, b in zip(now.raw["slip"], reference.raw["slip"]))

    def slip(self, reference: Read, now: Read, between=()):
        if reference.raw is None or now.raw is None:
            return None
        usual = (self.usual_mm * (now.scene.get("carries", 0) - reference.scene.get("carries", 0)), 0.0)
        return tuple(round(abs(a - b - u), 3) for a, b, u in zip(now.raw["slip"], reference.raw["slip"], usual))


def as_pictures(made: dict) -> dict:
    return {c: None if im is None else Picture(im, image_sha256(im)) for c, im in made.items()}


def view(tag, label, reason, state, conf, **kw) -> dict:
    """The logged view that the made-up reader makes of made-up pictures."""
    return FakeReader().read(as_pictures(pictures(tag, label, reason, state, conf, **kw)), {}).view
