"""MADE-UP readings for the D59 tests. Nothing here models the real reader; results on them are not evidence about G5."""
from __future__ import annotations

import hashlib

import offline_list as OL
import reading_log as RL


def h(*x) -> str:
    return hashlib.sha256("|".join(map(str, x)).encode()).hexdigest()


def cams(*what, samples: int = 500) -> dict:
    return {c: {"sha256": h(*what, c), "samples": samples} for c in RL.CAMERAS}


def known(state: str, tag="", source="estimate", missing=0) -> dict:
    conf = "?" * missing + state[missing:]
    return RL.view("KNOWN", "completed_by_legality" if missing else "all_facelets_read_legal", state, conf, source, cams(state, tag))


def unknown(state: str, reason="too_many_unknown", tag="", source="estimate", missing=30) -> dict:
    return RL.view("UNKNOWN", reason, None, "?" * missing + state[missing:], source, cams(state, tag, "u"))


def reading(rid: str, state: str, how: str) -> dict:
    """how: v1 (view 1 KNOWN), fused (view 1 UNKNOWN, fused KNOWN), unknown (nothing KNOWN)."""
    if how == "v1":
        return RL.make(rid, known(state))
    if how == "fused":
        return RL.make(rid, unknown(state), unknown(state, tag="2"), known(state, "f", "fused", missing=3))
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
