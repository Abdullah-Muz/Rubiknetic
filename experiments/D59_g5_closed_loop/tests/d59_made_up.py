"""MADE-UP readings for the D59 tests. Nothing here models the real reader; results on them are not evidence about G5."""
from __future__ import annotations

import hashlib

import fake_frames as FF
import offline_list as OL
import reading_log as RL


def h(*x) -> str:
    return hashlib.sha256("|".join(map(str, x)).encode()).hexdigest()


def known(state: str, tag="", source="estimate", missing=0) -> dict:
    conf, why = "?" * missing + state[missing:], "completed_by_legality" if missing else "all_facelets_read_legal"
    if source != "estimate":
        return RL.view("KNOWN", why, state, conf, source)
    return {**FF.view((state, tag), "KNOWN", why, state, conf), "label": "KNOWN", "reason": why, "state": state}      # KNOWN also with too many gaps


def unknown(state: str, reason="too_many_unknown", tag="", source="estimate", missing=30, other_half=False) -> dict:
    conf = state[:54 - missing] + "?" * missing if other_half else "?" * missing + state[missing:]
    return RL.view("UNKNOWN", reason, None, conf, source) if source != "estimate" else FF.view((state, tag, "u"), "UNKNOWN", reason, None, conf)


def reading(rid: str, state: str, how: str) -> dict:
    """how: v1 (view 1 KNOWN), fused (view 1 UNKNOWN, fused KNOWN), unknown (nothing KNOWN)."""
    if how == "v1":
        return RL.make(rid, known(state))
    if how == "fused":
        return RL.make(rid, unknown(state), unknown(state, tag="2", missing=18, other_half=True), known(state, "f", "fused", missing=3))
    return RL.make(rid, unknown(state), unknown(state, tag="2"), unknown(state, "ambiguous", "f", "fused"))


def full_list(n=60) -> dict:
    return OL.build(OL.MADE_UP, moves=OL.written_sequences(n))


def readings_for(lst: dict, n_unknown=10) -> list[dict]:
    lab = OL.labels(lst)["labels"]
    out = []
    for k, i in enumerate(sorted(lab)):
        how = "unknown" if k < n_unknown else ("fused" if k % 3 else "v1")
        out.append(reading(i, lab[i], how))
    return out
