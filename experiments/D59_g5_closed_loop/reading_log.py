"""D59 W-11: the logged camera reading, the ONLY input of the planning side (DEVELOPMENT; UNSCORED; 2026-12-22).

One file per reading, canonical JSON (sorted keys, no spaces), exactly these fields and no others:

  schema   SCHEMA
  id       "r" + digits. A plain number: no seed, condition or file name of a scored list may appear here
  view1    a view (below)
  view2    a view, or null if no second view was taken
  fused    a view (the reading of ``perception.fusion.fuse``), or null; only together with view2

A view: ``label`` KNOWN / UNKNOWN, ``reason`` (the estimator's code), ``state`` (54 letters, only if KNOWN),
``confident`` (54 characters: the letter where the estimator read the facelet confidently, else "?"), ``source``, and
``image_sha256`` (list). Facelet order: ``perception.facelets.SLOTS``.

``parse`` refuses anything else. ``choose`` applies the rule of plan section 2.3 (2): view 1 if it is KNOWN, otherwise the
fused reading, otherwise UNKNOWN. A KNOWN label that breaks the UNKNOWN contract (no full state, illegal state, a state
against a confident letter) is never repaired and never skipped over: the whole reading becomes UNKNOWN.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass

from rubiknetic.perception.facelets import FACES, UNKNOWN
from rubiknetic.perception.g6_adapter import G6StateInput, from_reading

SCHEMA = "d59-g5-logged-reading-v1"
FIELDS = ("schema", "id", "view1", "view2", "fused")
VIEW_FIELDS = ("label", "reason", "state", "confident", "source", "image_sha256")
KNOWN, UNKNOWN_LABEL = "KNOWN", "UNKNOWN"
_ID = re.compile(r"r\d{1,6}")
_HEX = re.compile(r"[0-9a-f]{64}")
_REASON = re.compile(r"[a-z0-9_]{1,40}")
_LETTERS = frozenset(FACES) | {UNKNOWN}


class ReadingError(ValueError):
    """The logged reading does not follow the format."""


def canonical(obj) -> bytes:
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False) + "\n").encode()


def sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def view(label: str, reason: str, state: str | None, confident: str, source: str, image_sha256=()) -> dict:
    return {"label": label, "reason": reason, "state": state, "confident": confident, "source": source,
            "image_sha256": list(image_sha256)}


def view_from_estimate(est, image_sha256=(), source: str = "estimate") -> dict:
    """From ``estimator.Estimate`` (or ``contract.CubeObservation`` fields of the same names)."""
    conf = "".join(f if r == "ok" else UNKNOWN for f, r in zip(est.facelets, est.reason))
    return view(est.label, est.reason_code, est.state if est.label == KNOWN else None, conf, source, image_sha256)


def view_from_fused(fr, image_sha256=()) -> dict:
    """From ``fusion.FusedReading``. Its letters are confident ones and centres; for "view2_only" they are view 2's."""
    return view(fr.label, fr.reason_code, fr.state if fr.label == KNOWN else None, "".join(fr.facelets), fr.source,
                image_sha256)


def make(rid: str, view1: dict, view2: dict | None = None, fused: dict | None = None) -> dict:
    d = {"schema": SCHEMA, "id": rid, "view1": view1, "view2": view2, "fused": fused}
    check(d)
    return d


def _check_view(v, name: str) -> None:
    if not isinstance(v, dict) or set(v) != set(VIEW_FIELDS):
        raise ReadingError(f"{name}: fields must be exactly {VIEW_FIELDS}")
    if v["label"] not in (KNOWN, UNKNOWN_LABEL):
        raise ReadingError(f"{name}: label {v['label']!r}")
    for k in ("reason", "source"):
        if not isinstance(v[k], str) or not _REASON.fullmatch(v[k]):
            raise ReadingError(f"{name}: {k} is not a short code")
    c = v["confident"]
    if not isinstance(c, str) or len(c) != 54 or not set(c) <= _LETTERS:
        raise ReadingError(f"{name}: confident must be 54 characters of URFDLB?")
    if v["state"] is not None and (not isinstance(v["state"], str) or len(v["state"]) > 200):
        raise ReadingError(f"{name}: state must be a string or null")
    if v["label"] == UNKNOWN_LABEL and v["state"] is not None:
        raise ReadingError(f"{name}: UNKNOWN with a state")
    h = v["image_sha256"]
    if not isinstance(h, list) or not all(isinstance(x, str) and _HEX.fullmatch(x) for x in h):
        raise ReadingError(f"{name}: image_sha256 must be a list of SHA-256 values")


def check(d) -> None:
    if not isinstance(d, dict) or set(d) != set(FIELDS):
        raise ReadingError(f"fields must be exactly {FIELDS}")
    if d["schema"] != SCHEMA:
        raise ReadingError("wrong schema")
    if not isinstance(d["id"], str) or not _ID.fullmatch(d["id"]):
        raise ReadingError("id must be 'r' and digits")
    _check_view(d["view1"], "view1")
    for k in ("view2", "fused"):
        if d[k] is not None:
            _check_view(d[k], k)
    if (d["view2"] is None) != (d["fused"] is None):
        raise ReadingError("view2 and fused must come together")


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


def gate(v: dict) -> G6StateInput:
    """Rules U1-U3 of ``g6_adapter`` plus the contract rule: the state must agree with every confident letter."""
    g = from_reading(_Duck(v["label"], v["state"], v["reason"], v["source"]))
    if g.status == KNOWN and any(c != UNKNOWN and c != s for c, s in zip(v["confident"], v["state"])):
        return G6StateInput(UNKNOWN_LABEL, None, None, "known_label_against_confident_letter", v["source"])
    return g


def choose(d: dict) -> Choice:
    for name in ("view1", "fused"):
        v = d[name]
        if v is None:
            continue
        g = gate(v)
        if g.status == KNOWN:
            return Choice(name, v["state"], v["reason"], g)
        if v["label"] == KNOWN:                                   # broken KNOWN reading: stop, do not look further
            return Choice(None, None, f"{name}:{g.reason}", None)
    last = "fused" if d["fused"] is not None else "view1"
    return Choice(None, None, f"{last}:{d[last]['reason']}", None)
