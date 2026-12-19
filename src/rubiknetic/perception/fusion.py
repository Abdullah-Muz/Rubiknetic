"""Evidence fusion over a verified, commanded whole-cube reorientation (UNSCORED prototype; D47 step 10, 2026-12-19).

Two observations of the same cube are taken at two commanded whole-cube orientations (view 1, then view 2 after the
robot's planned regrip / rotation). Each is read by the unchanged estimator with ITS OWN commanded pose, so both
readings are in the cube frame: facelet index i names the same physical sticker in both views. Fusion is allowed only
when the reorientation is verified, i.e. the evidence says the cube's facelet state did not change between the views:

  1. Neither view may carry a state-level conflict of its own (``centre_mismatch`` = the cube is not in the commanded
     whole-cube orientation; ``camera_fault``; ``colour_count_exceeded`` / ``illegal_reading`` /
     ``no_legal_completion`` = a confident misread somewhere). Otherwise -> UNKNOWN (``view_conflict``).
  2. Contradiction rule: a facelet read confidently (estimator reason "ok") in both views with different letters makes
     the state UNKNOWN (``fusion_conflict``), whatever either view says on its own.
  3. "Unchanged" must be positively supported: at least ``min_overlap`` non-centre facelets read confidently in both
     views, and every one of the 18 single-layer moves (the outcomes a regrip could cause by twisting a layer) must be
     contradicted by at least ``min_support`` confidently read facelets (view-2 letter differs from the view-1 letter
     the move would have brought there; ``hypothesis.facelet_permutation``). Otherwise the reorientation is UNVERIFIED
     and nothing is carried over: the decision is view 2's own single-instant result (the latest observation).
  4. Verified: the fused reading is the union of the confident letters (centres = their own face, as in the
     estimator), checked by colour counts and decided by the same exact legality completion and cap as the estimator.
     The KNOWN candidates are {the fused completion if unique} plus each view's own KNOWN state; the state is KNOWN
     only if there is at least one candidate, all candidates agree, and the candidate agrees with every confident
     letter of both views. Anything else -> UNKNOWN.

Inputs: two ``estimator.Estimate`` objects (images, calibration, commanded poses, robot joint state, exposure
metadata were their only inputs). Nothing here reads simulator state.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field

import numpy as np

from rubiknetic.cube_logic import ALL_MOVES

from .facelets import CENTRE_INDICES, SLOTS, UNKNOWN, legal_completions, validate
from .hypothesis import facelet_permutation

KNOWN_LABEL, UNKNOWN_LABEL = "KNOWN", "UNKNOWN"
VIEW_CONFLICT_CODES = ("centre_mismatch", "camera_fault", "colour_count_exceeded", "illegal_reading",
                       "no_legal_completion")
_NON_CENTRE = np.array([i not in CENTRE_INDICES for i in range(54)])


@dataclass(frozen=True)
class FusionConfig:
    max_unknown: int = 8          # legality completion cap (the estimator's STEP4..STEP9 value)
    min_overlap: int = 9          # confident non-centre facelets read in both views needed to verify "unchanged"
    min_support: int = 2          # each single-layer move must be contradicted by >= this many such facelets


@dataclass
class FusedReading:
    label: str
    state: str | None
    reason_code: str
    detail: str
    facelets: list[str]
    verification: dict = field(default_factory=dict)
    conflicts: list[int] = field(default_factory=list)
    source: str = "fused"          # "fused", "view2_only" (unverified: nothing carried), "none"

    @property
    def n_unknown(self) -> int:
        return sum(f == UNKNOWN for f in self.facelets)

    def summary(self) -> dict:
        return {"label": self.label, "state": self.state, "reason_code": self.reason_code, "detail": self.detail,
                "n_unknown": self.n_unknown, "verification": self.verification, "conflicts": self.conflicts,
                "source": self.source, "facelets": "".join(self.facelets)}


def confident_letters(est) -> np.ndarray:
    """(54,) object array: the facelet letter where the estimator's reason is "ok", else UNKNOWN."""
    return np.array([f if r == "ok" else UNKNOWN for f, r in zip(est.facelets, est.reason)], dtype=object)


def reorient_check(est1, est2, cfg: FusionConfig = FusionConfig()) -> dict:
    """Is the facelet state unchanged between the two views? Returns {"decision": VERIFIED | INCONSISTENT |
    UNVERIFIED | VIEW_CONFLICT, ...}. Both estimates must be in the cube frame (each read with its own commanded
    pose)."""
    bad = [f"view{k}:{e.reason_code}" for k, e in ((1, est1), (2, est2)) if e.reason_code in VIEW_CONFLICT_CODES]
    if bad:
        return {"decision": "VIEW_CONFLICT", "detail": ",".join(bad)}
    a, b = confident_letters(est1), confident_letters(est2)
    ka, kb = a != UNKNOWN, b != UNKNOWN
    both = ka & kb & _NON_CENTRE
    conflicts = [int(i) for i in np.nonzero(both & (a != b))[0]]
    out = {"n_overlap": int(both.sum()), "conflicts": conflicts}
    if conflicts:
        return {**out, "decision": "INCONSISTENT", "detail": f"{len(conflicts)} facelet(s) read differently"}
    support = {}
    for m in ALL_MOVES:
        perm = facelet_permutation(m)
        usable = kb & ka[perm]
        support[str(m)] = int((usable & (b != a[perm])).sum())
    out["min_move_support"] = min(support.values())
    out["weakest_move"] = min(support, key=support.get)
    if out["n_overlap"] < cfg.min_overlap:
        return {**out, "decision": "UNVERIFIED", "detail": f"overlap {out['n_overlap']} < {cfg.min_overlap}"}
    if out["min_move_support"] < cfg.min_support:
        return {**out, "decision": "UNVERIFIED",
                "detail": f"move {out['weakest_move']} contradicted by only {out['min_move_support']} facelet(s)"}
    return {**out, "decision": "VERIFIED", "detail": ""}


def _decide(full: list[str], max_unknown: int) -> tuple[str | None, str, str]:
    """State decision from 54 letters (UNKNOWN allowed; centres already filled), as the estimator's final step."""
    counts = Counter(f for f in full if f != UNKNOWN)
    over = {k: v for k, v in counts.items() if v > 9}
    if over:
        return None, "colour_count_exceeded", str(over)
    unk = [i for i in range(54) if full[i] == UNKNOWN]
    if not unk:
        val = validate(full)
        return ("".join(full), "all_facelets_read_legal", "") if val.legal else (None, "illegal_reading",
                                                                                 "; ".join(val.problems[:2]))
    if len(unk) > max_unknown:
        return None, "too_many_unknown", f"{len(unk)} unknown"
    legal = legal_completions(full, limit=2)
    if len(legal) == 1:
        return legal[0], "completed_by_legality", f"{len(unk)} unknown"
    if not legal:
        return None, "no_legal_completion", f"{len(unk)} unknown"
    return None, "ambiguous", f">=2 legal completions, {len(unk)} unknown"


def fuse(est1, est2, cfg: FusionConfig = FusionConfig()) -> FusedReading:
    """Decision after two observations related by a commanded whole-cube reorientation (module docstring)."""
    ver = reorient_check(est1, est2, cfg)
    a, b = confident_letters(est1), confident_letters(est2)
    if ver["decision"] == "VIEW_CONFLICT":
        return FusedReading(UNKNOWN_LABEL, None, "view_conflict", ver["detail"], [UNKNOWN] * 54, ver, [], "none")
    if ver["decision"] == "INCONSISTENT":
        return FusedReading(UNKNOWN_LABEL, None, "fusion_conflict", ver["detail"], [UNKNOWN] * 54, ver,
                            ver["conflicts"], "none")
    if ver["decision"] == "UNVERIFIED":
        lab = est2.label
        return FusedReading(lab, est2.state if lab == KNOWN_LABEL else None,
                            "reorient_unverified" if lab != KNOWN_LABEL else "view2_single_instant",
                            ver["detail"], list(est2.facelets), ver, [], "view2_only")
    full = [SLOTS[i][0] if i in CENTRE_INDICES else (a[i] if a[i] != UNKNOWN else b[i]) for i in range(54)]
    state, code, detail = _decide(full, cfg.max_unknown)
    cands = ([state] if state else []) + [e.state for e in (est1, est2) if e.label == KNOWN_LABEL and e.state]
    if not cands:
        return FusedReading(UNKNOWN_LABEL, None, code, detail, full, ver, [], "fused")
    if len(set(cands)) > 1:
        return FusedReading(UNKNOWN_LABEL, None, "fusion_disagreement",
                            f"{len(set(cands))} different KNOWN candidates", full, ver, [], "fused")
    s = cands[0]
    against = [i for i in range(54) if full[i] != UNKNOWN and full[i] != s[i]]
    if against:
        return FusedReading(UNKNOWN_LABEL, None, "fusion_disagreement",
                            f"candidate contradicts {len(against)} confident letter(s)", full, ver, against, "fused")
    why = code if state else "single_view_known"
    return FusedReading(KNOWN_LABEL, s, why, detail, full, ver, [], "fused")
