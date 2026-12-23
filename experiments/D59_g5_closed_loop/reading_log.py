"""D59 W-11: the logged camera reading, the ONLY input of the planning side (DEVELOPMENT; UNSCORED; revision 3, 2026-12-23).

One file per reading, canonical JSON (sorted keys, no spaces), exactly these fields and no others:

  schema   SCHEMA
  id       "r" + at most 3 digits: the number of the reading in its run. No seed, condition or name of a scored list fits in
  grasp    the grasp in which arm A holds the cube when planning starts, known from the robot's own command: ``START_GRASP`` without a second
           view, ``VIEW2_GRASP`` after the reorientation for view 2 (arm A does not go back)
  view1    a view (below)
  view2    a view, or null if no second view was taken
  fused    a view (the reading of ``perception.fusion.fuse``), or null; only together with view2

A view: ``label`` KNOWN / UNKNOWN; ``reason`` and ``source``, codes from the closed lists below (no free text); ``state`` (54 letters, only if
KNOWN); ``confident`` (54 characters: the letter where the estimator read the facelet confidently, else "?"); ``cameras``: for each of the four
cameras null (no image) or {sha256 of the image, samples: number of stickers it contributed, at most 27}; ``facelet_samples``: for each of the 54
facelets the number of cameras that contributed (0-4). Both counts have the same sum, and a confident letter needs at least one. A fused view has
no images of its own: ``cameras`` is {} and ``facelet_samples`` is [].
Facelet order: ``perception.facelets.SLOTS``.

``parse`` refuses anything else. ``choose`` applies plan section 2.3 (2): view 1 if it is KNOWN, otherwise the fused reading, otherwise UNKNOWN.
Nothing is repaired or skipped over. The whole reading is UNKNOWN if
  * a KNOWN view has no full legal state, a state against its confident letters, more than ``MAX_GAPS`` facelets without a confident
    letter (centres not counted), or fewer than ``MIN_CAMERAS`` live cameras. One camera sees at most three of the six faces;
  * two views contradict each other in a confident letter or a KNOWN state.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass

from rubiknetic.perception.facelets import CENTRE_INDICES, FACES, UNKNOWN
from rubiknetic.perception.g6_adapter import G6StateInput, from_reading

SCHEMA = "d59-g5-logged-reading-v3"
FIELDS = ("schema", "id", "grasp", "view1", "view2", "fused")
VIEW_FIELDS = ("label", "reason", "state", "confident", "source", "cameras", "facelet_samples")
VIEWS = ("view1", "view2", "fused")
KNOWN, UNKNOWN_LABEL = "KNOWN", "UNKNOWN"
CAMERAS = ("rig_az60_el-30", "rig_az270_el15", "rig_az240_el-60", "low_az30_el15")
START_GRASP, VIEW2_GRASP = "COAX-p97:n-x:y+y", "COAX-p97:n+z:y-y"
#: codes of ``perception.contract`` and ``perception.fusion``; anything else is logged as "other"
REASONS = ("all_facelets_read_legal", "completed_by_legality", "single_view_known", "view2_single_instant", "ambiguous", "no_legal_completion",
           "illegal_reading", "centre_mismatch", "colour_count_exceeded", "too_many_unknown", "camera_fault", "view_conflict",
           "fusion_conflict", "fusion_disagreement", "reorient_unverified", "other")
SOURCES = ("estimate", "fused", "view2_only", "none")
MAX_GAPS = 8 + 6                # plan section 8: ``max_unknown`` 8, and ``sat_pair_max_unknown`` 6 with a cap of its own
MIN_CAMERAS = 2
MAX_STICKERS = 27               # one camera sees at most three faces
_ID = re.compile(r"r\d{1,3}")
_HEX = re.compile(r"[0-9a-f]{64}")
_LETTERS = frozenset(FACES) | {UNKNOWN}


class ReadingError(ValueError):
    """The logged reading does not follow the format."""


def canonical(obj) -> bytes:
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False) + "\n").encode()


def sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def view(label: str, reason: str, state: str | None, confident: str, source: str, cameras=None, facelet_samples=None) -> dict:
    """``cameras``: {name: {"sha256", "samples"} or None}; missing names become null."""
    cams = {} if source != "estimate" else {c: (cameras or {}).get(c) for c in CAMERAS}
    return {"label": label, "reason": reason, "state": state, "confident": confident, "source": source, "cameras": cams,
            "facelet_samples": [] if source != "estimate" else [0] * 54 if facelet_samples is None else list(facelet_samples)}


def _code(x) -> str:
    return x if x in REASONS else "other"


def view_from_estimate(est, cameras: dict) -> dict:
    """From ``estimator.Estimate``. ``cameras``: per camera the hash of its image and its accepted samples (``est.per_camera``)."""
    conf = "".join(f if r == "ok" else UNKNOWN for f, r in zip(est.facelets, est.reason))
    return view(est.label, _code(est.reason_code), est.state if est.label == KNOWN else None, conf, "estimate", cameras,
                [int(n) for n in est.n_samples])


def view_from_fused(fr) -> dict:
    """From ``fusion.FusedReading``. Its letters are confident ones and centres; for "view2_only" they are view 2's."""
    return view(fr.label, _code(fr.reason_code), fr.state if fr.label == KNOWN else None, "".join(fr.facelets), fr.source)


def make(rid: str, view1: dict, view2: dict | None = None, fused: dict | None = None) -> dict:
    d = {"schema": SCHEMA, "id": rid, "grasp": START_GRASP if view2 is None else VIEW2_GRASP, "view1": view1, "view2": view2, "fused": fused}
    check(d)
    return d


def _check_cameras(v: dict, name: str) -> None:
    c = v["cameras"]
    if name == "fused":
        if c != {} or v["facelet_samples"] != [] or v["source"] == "estimate":
            raise ReadingError("fused: it has no images of its own")
        return
    if v["source"] != "estimate" or not isinstance(c, dict) or set(c) != set(CAMERAS):
        raise ReadingError(f"{name}: every one of the four cameras must be named")
    for x in c.values():
        if x is not None and (not isinstance(x, dict) or set(x) != {"sha256", "samples"} or not isinstance(x["sha256"], str)
                              or not _HEX.fullmatch(x["sha256"]) or type(x["samples"]) is not int or not 0 <= x["samples"] <= MAX_STICKERS):
            raise ReadingError(f"{name}: a camera entry is null or a SHA-256 and 0 to {MAX_STICKERS} samples")
    f = v["facelet_samples"]
    if not isinstance(f, list) or len(f) != 54 or any(type(n) is not int or not 0 <= n <= len(CAMERAS) for n in f):
        raise ReadingError(f"{name}: facelet_samples must be 54 numbers from 0 to {len(CAMERAS)}")
    if sum(f) != sum(x["samples"] for x in c.values() if x is not None):
        raise ReadingError(f"{name}: samples per camera and per facelet do not add up")
    if any(ch != UNKNOWN and n == 0 for ch, n in zip(v["confident"], f)):
        raise ReadingError(f"{name}: a confident letter without a sample")


def _check_view(v, name: str) -> None:
    if not isinstance(v, dict) or set(v) != set(VIEW_FIELDS):
        raise ReadingError(f"{name}: fields must be exactly {VIEW_FIELDS}")
    if v["label"] not in (KNOWN, UNKNOWN_LABEL):
        raise ReadingError(f"{name}: label")
    if v["reason"] not in REASONS or v["source"] not in SOURCES:
        raise ReadingError(f"{name}: reason or source is not in the closed list")
    c = v["confident"]
    if not isinstance(c, str) or len(c) != 54 or not set(c) <= _LETTERS:
        raise ReadingError(f"{name}: confident must be 54 characters of URFDLB?")
    s = v["state"]
    if s is not None and (not isinstance(s, str) or len(s) > 54 or not set(s) <= _LETTERS):
        raise ReadingError(f"{name}: state must be letters of URFDLB? or null")
    if v["label"] == UNKNOWN_LABEL and s is not None:
        raise ReadingError(f"{name}: UNKNOWN with a state")
    _check_cameras(v, name)


def check(d) -> None:
    if not isinstance(d, dict) or set(d) != set(FIELDS):
        raise ReadingError(f"fields must be exactly {FIELDS}")
    if d["schema"] != SCHEMA:
        raise ReadingError("wrong schema")
    if not isinstance(d["id"], str) or not _ID.fullmatch(d["id"]):
        raise ReadingError("id must be 'r' and at most 3 digits")
    _check_view(d["view1"], "view1")
    for k in ("view2", "fused"):
        if d[k] is not None:
            _check_view(d[k], k)
    if (d["view2"] is None) != (d["fused"] is None):
        raise ReadingError("view2 and fused must come together")
    if d["grasp"] != (START_GRASP if d["view2"] is None else VIEW2_GRASP):
        raise ReadingError("the grasp does not fit the views that were taken")


def parse(raw: bytes) -> dict:
    def no_twice(pairs):
        out = dict(pairs)
        if len(out) != len(pairs):
            raise ReadingError("a field appears twice")
        return out

    try:
        d = json.loads(raw, object_pairs_hook=no_twice)
    except ReadingError:
        raise
    except (ValueError, UnicodeDecodeError, RecursionError) as e:
        raise ReadingError(f"not JSON: {type(e).__name__}") from e
    check(d)
    if canonical(d) != raw:
        raise ReadingError("not in canonical form")
    return d


# ------------------------------------------------------------------------------------------------------------- choice
@dataclass
class _Duck:
    label: str
    state: str | None
    reason_code: str
    source: str


@dataclass(frozen=True)
class Choice:
    used: str | None              # "view1", "fused" or None
    state: str | None             # 54 letters, perception order
    reason: str
    gate: G6StateInput | None


def live(v: dict) -> dict[str, str]:
    """{camera: image hash} of the cameras that delivered an image with accepted samples."""
    return {c: x["sha256"] for c, x in v["cameras"].items() if x is not None and x["samples"] > 0}


def gate(v: dict, cameras: int) -> G6StateInput:
    """Rules U1-U3 of ``g6_adapter``, then the evidence rules of the module text. ``cameras``: live cameras behind the view."""
    g = from_reading(_Duck(v["label"], v["state"], v["reason"], v["source"]))
    why = None
    if g.status == KNOWN:
        if any(c != UNKNOWN and c != s for c, s in zip(v["confident"], v["state"])):
            why = "known_label_against_confident_letter"
        elif sum(c == UNKNOWN and i not in CENTRE_INDICES for i, c in enumerate(v["confident"])) > MAX_GAPS:
            why = "known_label_with_too_few_letters"
        elif cameras < MIN_CAMERAS:
            why = "known_label_without_images"
    return g if why is None else G6StateInput(UNKNOWN_LABEL, None, None, why, v["source"])


def contradiction(d: dict) -> bool:
    """Two views of one reading differ in a confident letter or a KNOWN state."""
    rows = [x for k in VIEWS if d[k] is not None for x in (d[k]["confident"], d[k]["state"]) if x is not None and len(x) == 54]
    return any(len({r[i] for r in rows} - {UNKNOWN}) > 1 for i in range(54))


def from_nowhere(d: dict) -> bool:
    """The fused view shows a letter (not a centre) that neither view 1 nor view 2 read confidently."""
    f = d["fused"]
    return f is not None and any(c != UNKNOWN and i not in CENTRE_INDICES and c not in (d["view1"]["confident"][i], d["view2"]["confident"][i])
                                 for i, c in enumerate(f["confident"]))


def choose(d: dict) -> Choice:
    # one view against itself is reported by ``gate`` with its own reason
    for name in ("view1", "fused"):
        v = d[name]
        if v is None:
            continue
        n = len(live(d["view1"])) if name == "view1" else min(len(live(d["view1"])) + len(live(d["view2"])), len(CAMERAS))
        g = gate(v, n)
        if g.status == KNOWN:
            if d["view2"] is not None and contradiction(d):
                return Choice(None, None, "views_contradict_each_other", None)
            if name == "fused" and from_nowhere(d):
                return Choice(None, None, "fused_letter_from_nowhere", None)
            return Choice(name, v["state"], v["reason"], g)
        if v["label"] == KNOWN:                                   # broken KNOWN reading: stop, do not look further
            return Choice(None, None, f"{name}:{g.reason}", None)
    last = "fused" if d["fused"] is not None else "view1"
    return Choice(None, None, f"{last}:{d[last]['reason']}", None)
