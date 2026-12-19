"""Confidence / UNKNOWN output contract (G5 design §4.3; UNSCORED prototype, D47 step 4, 2026-12-19).

Every camera observation of the cube is returned as a ``CubeObservation``:

  label        KNOWN or UNKNOWN
  reason       one code from REASONS (KNOWN: all_facelets_read_legal / completed_by_legality; UNKNOWN: ambiguous /
               no_legal_completion / illegal_reading / centre_mismatch / colour_count_exceeded / too_many_unknown /
               camera_fault)
  state        the 54-letter facelet string, present ONLY when KNOWN. Reading it from an UNKNOWN observation raises
               ``UnknownStateError``: downstream code cannot turn an abstention into a guess by accident.
  facelets     per-facelet letter or "?", margins, accepted-sample counts, per-facelet reason
  cameras      per-camera accepted samples, alignment shift / score, fault code (dropped cameras listed)
  image_sha256 one hash per input image (traceability of what the decision saw)
  latency_s    estimator wall time

Invariants checked at construction (a violation is a programming error and raises ``ContractViolation``):
  * KNOWN  -> reason is a KNOWN reason; the state is 54 face letters, judged legal by ``facelets.validate``
              (cube_logic), and agrees with every confidently read facelet;
  * UNKNOWN -> reason is an UNKNOWN reason and there is no state.

The contract does not make the reading correct: legality is not correctness. It makes abstention explicit, typed and
traceable, and it makes the abstention rate countable (``abstention_summary``).
"""
from __future__ import annotations

import hashlib
import time
from collections import Counter
from dataclasses import dataclass, field

import numpy as np

from .estimator import EstimatorConfig, estimate
from .facelets import UNKNOWN, validate

KNOWN, UNKNOWN_LABEL = "KNOWN", "UNKNOWN"
KNOWN_REASONS = ("all_facelets_read_legal", "completed_by_legality")
UNKNOWN_REASONS = ("ambiguous", "no_legal_completion", "illegal_reading", "centre_mismatch", "colour_count_exceeded",
                   "too_many_unknown", "camera_fault")
REASONS = KNOWN_REASONS + UNKNOWN_REASONS


class UnknownStateError(RuntimeError):
    """Raised when code asks an UNKNOWN observation for its state."""


class ContractViolation(AssertionError):
    """An observation that breaks the contract's invariants (a bug, never a runtime outcome)."""


@dataclass(frozen=True)
class CubeObservation:
    label: str
    reason: str
    detail: str
    facelets: str
    margins: tuple
    n_samples: tuple
    facelet_reason: tuple
    cameras: tuple
    camera_faults: dict
    image_sha256: tuple
    latency_s: float
    _state: str | None = None
    problems: tuple = ()
    extra: dict = field(default_factory=dict)

    def __post_init__(self):
        if self.label not in (KNOWN, UNKNOWN_LABEL):
            raise ContractViolation(f"label {self.label!r}")
        if self.reason not in REASONS:
            raise ContractViolation(f"reason {self.reason!r} not in REASONS")
        if len(self.facelets) != 54:
            raise ContractViolation("facelets must have 54 entries")
        if self.label == UNKNOWN_LABEL:
            if self._state is not None or self.reason not in UNKNOWN_REASONS:
                raise ContractViolation("UNKNOWN observation carries a state or a KNOWN reason")
            return
        if self.reason not in KNOWN_REASONS or self._state is None or len(self._state) != 54:
            raise ContractViolation("KNOWN observation without a 54-letter state or with an UNKNOWN reason")
        if not validate(self._state).legal:
            raise ContractViolation("KNOWN state is not legal")
        bad = [i for i in range(54) if self.facelet_reason[i] == "ok" and self.facelets[i] != self._state[i]]
        if bad:
            raise ContractViolation(f"KNOWN state contradicts confident facelets {bad[:5]}")

    @property
    def known(self) -> bool:
        return self.label == KNOWN

    @property
    def state(self) -> str:
        if self.label != KNOWN:
            raise UnknownStateError(f"observation is UNKNOWN ({self.reason}); no state may be used")
        return self._state

    def state_or_none(self) -> str | None:
        return self._state if self.label == KNOWN else None

    def record(self) -> dict:
        """JSON-able record for traces (runtime field; the audit compares it with oracle truth later)."""
        return {"label": self.label, "reason": self.reason, "detail": self.detail, "state": self.state_or_none(),
                "facelets": self.facelets, "n_unknown_facelets": self.facelets.count(UNKNOWN),
                "margins": [round(float(m), 2) for m in self.margins], "n_samples": list(self.n_samples),
                "facelet_reason": list(self.facelet_reason), "cameras": list(self.cameras),
                "camera_faults": dict(self.camera_faults), "image_sha256": list(self.image_sha256),
                "latency_s": round(self.latency_s, 4), "problems": list(self.problems)}


def image_hash(img: np.ndarray) -> str:
    a = np.ascontiguousarray(img)
    return hashlib.sha256(str(a.shape).encode() + a.tobytes()).hexdigest()


def from_estimate(est, images=(), latency_s: float = 0.0) -> CubeObservation:
    reason = est.reason_code if est.reason_code in REASONS else ("camera_fault" if est.label != KNOWN else "")
    return CubeObservation(
        label=est.label, reason=reason, detail=est.state_reason, facelets="".join(est.facelets),
        margins=tuple(float(m) for m in est.margin), n_samples=tuple(int(n) for n in est.n_samples),
        facelet_reason=tuple(est.reason), cameras=tuple(est.per_camera), camera_faults=dict(est.camera_faults),
        image_sha256=tuple(image_hash(i) for i in images), latency_s=float(latency_s),
        _state=est.state if est.label == KNOWN else None, problems=tuple(est.problems))


def observe(images, cams, design, R, t, model, cfg: EstimatorConfig = EstimatorConfig()):
    """Run the estimator and wrap its output in the contract. Returns (CubeObservation, Estimate); the Estimate
    (with per-facelet log-likelihoods) is what ``hypothesis.post_turn_test`` scores."""
    t0 = time.perf_counter()
    est = estimate(images, cams, design, R, t, model, cfg)
    return from_estimate(est, images, time.perf_counter() - t0), est


def abstention_summary(observations) -> dict:
    """Counts by label and reason, and the abstention rate (UNKNOWN / all)."""
    obs = list(observations)
    by = Counter(o.reason for o in obs)
    n_unknown = sum(o.label == UNKNOWN_LABEL for o in obs)
    return {"n": len(obs), "known": len(obs) - n_unknown, "unknown": n_unknown,
            "abstention_rate": (n_unknown / len(obs)) if obs else None, "by_reason": dict(by)}
