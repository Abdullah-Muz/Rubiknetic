"""Runtime monitor for S3 (DRAFT PROPOSAL; UNSCORED; D54, 2026-12-19): CONTINUE / RECHECK / SAFE_STOP.

At each check point (``schedule.CheckPoint``) the monitor receives an ``Observation`` -- the estimator's output on the
images taken there (``perception.estimator.Estimate`` or a duck-typed equivalent), the optional layer-offset result
(``perception.hypothesis.layer_offsets``) and the image hashes -- and compares it with the EXPECTED BELIEF the plan
predicts for that instant. Runtime inputs only: camera images (through the estimator), robot joint state / commanded
poses (through the estimator's pose input and the plan). The monitor never receives simulator ground truth; the
evaluation side (``evaluate``) compares its log with the truth afterwards.

Step 1 -- evidence class of one check (``assess``):
  CONFIRM     the check positively supports the expected belief:
                post_turn: ``post_turn_test(pre_turn, commanded)`` = ACCEPT (and, if layer offsets are gating here,
                the turned layer measured and not misaligned);
                other kinds: a KNOWN reading whose 54 letters equal the expected state exactly, or
                ``post_turn_test(expected, "none")`` = ACCEPT.
  CONTRADICT  a confident disagreement: FAULT_DETECTED (another outcome wins with margin and support), a KNOWN
              reading that differs from the expected state, POSE_MISMATCH (confident centre contradiction), or
              MISALIGNED (layer offsets >= 3 deg where gating, PH-20).
  SUSPECT     INCONSISTENT (best hypothesis contradicted by confident facelets, no confident alternative): logged,
              treated as an abstention unless ``suspect_is_contradiction``.
  ABSTAIN     UNDECIDED, CAMERA_FAULT (no accepted samples), NO_BELIEF, no observation, alignment not measured.

Step 2 -- decision rules (PROPOSAL; aimed at the false-alarm budget of S3 note §4, f <= 5e-4 per gating check):
  M1 two-view confirmation: a first CONTRADICT opens a PENDING contradiction (decision RECHECK); SAFE_STOP needs a
     second CONTRADICT at a later check point with DIFFERENT images (renders are deterministic, S3-c: the same scene
     re-rendered is not a second view) and at least one of the two at a gating point. Unless the decision is listed
     in ``stop_immediately_on`` (default: none).
  M2 one re-check: a pending contradiction must be resolved at the next ``max_recheck_points`` (default 1) acted-on
     check point(s): CONFIRM clears it (CONTINUE; logged as an unconfirmed contradiction), CONTRADICT stops (M1),
     anything else -> SAFE_STOP "contradiction unresolved". If the first contradiction named an alternative state
     (FAULT_DETECTED / KNOWN reading), a re-check view that abstains on the expected state but positively supports
     that alternative counts as the second contradicting view (ALTERNATIVE_CONFIRMED; the stop state is then KNOWN).
  M3 abstentions defer (S3-b / D2): an abstention never stops by itself; the belief stays CONFIRMED if it was.
  M4 pre-turn gate (D2): at a pre-turn point (TP), after its own evidence, the belief must be CONFIRMED for every
     turn completed so far and no contradiction may be pending; otherwise SAFE_STOP (state UNKNOWN). The start
     belief counts as confirmed only after O0 (or a later point) confirms it (tier 1: no first turn without B0).
     Exception (S3-a: O1 is evidence only): a contradiction first seen AT this TP, on a belief that was confirmed,
     lets the turn proceed and is resolved at the next point (the post-turn check) under M1/M2, unless
     ``evidence_only_contradiction_blocks_turn``. Trade-off: one turn may run on a wrong belief before the stop.
  M5 a completed turn makes the belief UNCONFIRMED until a check after it confirms the expected post-turn state.
  M6 the final point (HOLD_end) reports the final label (CONFIRMED / UNCONFIRMED); a contradiction still pending
     there is a SAFE_STOP (final state UNKNOWN).
  State at a SAFE_STOP (tier 1): KNOWN only if both contradicting views name the same alternative state, else UNKNOWN.

Every call to ``step`` appends one log record (inputs summary, evidence, rule, decision, belief status, pending).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from rubiknetic.perception.hypothesis import NONE, HypothesisConfig, post_turn_test

CONTINUE, RECHECK, SAFE_STOP = "CONTINUE", "RECHECK", "SAFE_STOP"
CONFIRM, CONTRADICT, SUSPECT, ABSTAIN = "CONFIRM", "CONTRADICT", "SUSPECT", "ABSTAIN"
CONFIRMED, UNCONFIRMED = "CONFIRMED", "UNCONFIRMED"


@dataclass(frozen=True)
class MonitorConfig:
    hyp: HypothesisConfig = HypothesisConfig()
    act_on: str = "o_points"              # "o_points" (S3-a points only) or "all" (extras too, as evidence-only)
    max_recheck_points: int = 1           # M2
    require_confirmed_before_turn: bool = True   # M4
    layer_offset_gating_kinds: tuple = ("post_turn",)    # PH-20: gating at the post-turn point only
    require_turned_layer_measured: bool = True          # an unmeasured turned layer cannot confirm (D47 step 7)
    stop_immediately_on: tuple = ()       # e.g. ("FAULT_DETECTED",): user option, default two-view rule for all
    suspect_is_contradiction: bool = False
    evidence_only_contradiction_blocks_turn: bool = False   # M4: a contradiction first seen at the (evidence-only)
    #                                                         pre-turn point itself does not stop a confirmed belief
    camera_degraded_after: int = 3        # consecutive points with the same camera faulted -> flag in the log


@dataclass
class Observation:
    """Runtime inputs of one check (what the executor returns). ``estimate``: an ``estimator.Estimate`` (or any
    object with label, state, reason_code, facelets, reason, n_samples, loglik, problems, camera_faults)."""
    estimate: object | None
    alignment: dict | None = None
    image_sha256: tuple = ()
    meta: dict = field(default_factory=dict)


@dataclass(frozen=True)
class Evidence:
    cls: str
    test: str                     # decision code of the test that produced it
    detail: str = ""
    alt_state: str | None = None  # the alternative state a CONTRADICT names, if any
    hyp: dict | None = None       # post_turn_test summary


@dataclass(frozen=True)
class Decision:
    action: str
    rule: str
    evidence: Evidence
    belief_status: str


def _est_summary(est) -> dict:
    if est is None:
        return {"present": False}
    fac = "".join(getattr(est, "facelets", []) or [])
    return {"present": True, "label": getattr(est, "label", None), "reason_code": getattr(est, "reason_code", ""),
            "n_unknown": fac.count("?"), "camera_faults": dict(getattr(est, "camera_faults", {}) or {})}


def _turned_face(move: str | None) -> str | None:
    return None if not move or move == NONE else str(move)[0]


def assess(cp, obs: Observation | None, cfg: MonitorConfig = MonitorConfig()) -> Evidence:
    """Evidence class of one check from runtime inputs only (see module docstring)."""
    est = None if obs is None else obs.estimate
    if est is None:
        return Evidence(ABSTAIN, "NO_OBSERVATION")
    n_acc = np.asarray(getattr(est, "n_samples", np.zeros(54)))
    if getattr(est, "loglik", None) is None or n_acc.sum() == 0:
        return Evidence(ABSTAIN, "CAMERA_FAULT", "no accepted samples")
    align = obs.alignment
    gating_align = align is not None and cp.kind in cfg.layer_offset_gating_kinds
    if gating_align and align.get("misaligned"):
        return Evidence(CONTRADICT, "MISALIGNED", f"layers {align.get('misaligned')}")
    if cp.kind == "post_turn":
        tc = post_turn_test(cp.pre_turn, cp.commanded, est, cfg.hyp)
    else:
        tc = post_turn_test(cp.expected, NONE, est, cfg.hyp)
    hs = tc.summary()
    known = getattr(est, "label", None) == "KNOWN" and getattr(est, "state", None) is not None
    if known and est.state != cp.expected and tc.decision != "ACCEPT":
        return Evidence(CONTRADICT, "KNOWN_STATE_DIFFERS", "KNOWN reading differs from the expected state",
                        est.state, hs)
    if tc.decision == "ACCEPT" or (cp.kind != "post_turn" and known and est.state == cp.expected
                                   and tc.decision not in ("FAULT_DETECTED", "POSE_MISMATCH", "INCONSISTENT")):
        if gating_align and cfg.require_turned_layer_measured and cp.kind == "post_turn":
            face = _turned_face(cp.commanded)
            if face is not None and face in (align.get("unmeasured") or []):
                return Evidence(ABSTAIN, "ALIGNMENT_UNMEASURED", f"turned layer {face} not measurable", None, hs)
        return Evidence(CONFIRM, "ACCEPT" if tc.decision == "ACCEPT" else "KNOWN_STATE_EQUAL", "", None, hs)
    if tc.decision == "FAULT_DETECTED":
        return Evidence(CONTRADICT, "FAULT_DETECTED", f"winner {tc.winner}", tc.state, hs)
    if tc.decision == "POSE_MISMATCH":
        return Evidence(CONTRADICT, "POSE_MISMATCH", tc.detail, None, hs)
    if tc.decision == "INCONSISTENT":
        cls = CONTRADICT if cfg.suspect_is_contradiction else SUSPECT
        return Evidence(cls, "INCONSISTENT", tc.detail, None, hs)
    return Evidence(ABSTAIN, tc.decision, tc.detail, None, hs)


def _confirms(state: str, est, cfg: MonitorConfig) -> bool:
    """The observation positively supports ``state`` (KNOWN and equal, or the 'none' hypothesis test ACCEPTs)."""
    if est is None or getattr(est, "loglik", None) is None or np.asarray(est.n_samples).sum() == 0:
        return False
    if getattr(est, "label", None) == "KNOWN" and getattr(est, "state", None) is not None:
        return est.state == state
    return post_turn_test(state, NONE, est, cfg.hyp).decision == "ACCEPT"


class RuntimeMonitor:
    """Stateful decision maker over one tour's check points. ``step(cp, obs)`` -> Decision; ``log`` keeps every
    record. Ground truth is never an argument."""

    def __init__(self, cfg: MonitorConfig = MonitorConfig()):
        self.cfg = cfg
        self.log: list[dict] = []
        self.confirmed_turns = -1                # -1: the start belief is not confirmed yet (needs O0 or later)
        self.pending: dict | None = None
        self.stopped: dict | None = None
        self.final_label: str | None = None
        self.unconfirmed_contradictions: list[dict] = []
        self._cam_streak: dict[str, int] = {}

    def acts_on(self, cp) -> bool:
        return cp.possible and (self.cfg.act_on == "all" or cp.o_point is not None)

    def belief_status(self, cp) -> str:
        return CONFIRMED if self.confirmed_turns >= cp.turns_before else UNCONFIRMED

    def _cameras(self, obs) -> list[str]:
        faults = dict(getattr(getattr(obs, "estimate", None), "camera_faults", {}) or {})
        for name in list(self._cam_streak):
            if name not in faults:
                self._cam_streak[name] = 0
        for name in faults:
            self._cam_streak[name] = self._cam_streak.get(name, 0) + 1
        return [n for n, c in self._cam_streak.items() if c >= self.cfg.camera_degraded_after]

    def step(self, cp, obs: Observation | None) -> Decision:
        cfg = self.cfg
        if self.stopped is not None:
            raise RuntimeError("monitor already stopped the tour")
        ev = assess(cp, obs, cfg)
        degraded = self._cameras(obs)
        hashes = tuple(getattr(obs, "image_sha256", ()) or ())
        status_before = self.belief_status(cp)
        action, rule = CONTINUE, ""
        cls = ev.cls if ev.cls != SUSPECT else ABSTAIN
        if self.pending is not None and cls == ABSTAIN and self.pending["alt_state"] is not None:
            alt = self.pending["alt_state"]                  # M2: the re-check also tests the named alternative
            if obs is not None and _confirms(alt, obs.estimate, cfg):
                ev = Evidence(CONTRADICT, "ALTERNATIVE_CONFIRMED", "re-check view accepts the pending alternative",
                              alt, ev.hyp)
                cls = CONTRADICT
        if self.pending is not None:
            p = self.pending
            independent = not hashes or hashes != p["hashes"]
            if cls == CONTRADICT and independent and (cp.gating or p["gating"]):
                same_alt = ev.alt_state is not None and ev.alt_state == p["alt_state"]
                action, rule = SAFE_STOP, "M1 two-view contradiction"
                self._stop(cp, rule, ev.alt_state if same_alt else None)
            elif cls == CONFIRM:
                self.unconfirmed_contradictions.append({**{k: v for k, v in p.items() if k != "hashes"},
                                                        "cleared_at": cp.phase})
                self.pending = None
                self.confirmed_turns = max(self.confirmed_turns, cp.turns_before)
                action, rule = CONTINUE, "M2 contradiction not confirmed (cleared)"
            else:
                p["points_since"] += 1
                why = "identical images" if (cls == CONTRADICT and not independent) else ev.test
                if p["points_since"] >= cfg.max_recheck_points:
                    action, rule = SAFE_STOP, f"M2 contradiction unresolved ({why})"
                    self._stop(cp, rule, None)
                else:
                    action, rule = RECHECK, f"M2 re-check pending ({why})"
        elif cls == CONTRADICT:
            if ev.test in cfg.stop_immediately_on and cp.gating:
                action, rule = SAFE_STOP, f"immediate stop on {ev.test}"
                self._stop(cp, rule, ev.alt_state)
            else:
                self.pending = {"phase": cp.phase, "index": cp.index, "test": ev.test, "alt_state": ev.alt_state,
                                "gating": cp.gating, "points_since": 0, "hashes": hashes}
                action, rule = RECHECK, "M1 first contradiction"
        elif cls == CONFIRM:
            self.confirmed_turns = max(self.confirmed_turns, cp.turns_before)
            action, rule = CONTINUE, "confirmed"
        else:
            if self.belief_status(cp) == CONFIRMED:
                action, rule = CONTINUE, "M3 abstain, belief confirmed"
            else:
                action, rule = RECHECK, "M3 abstain, belief unconfirmed: defer"
        if action != SAFE_STOP and cp.pre_turn_gate and cfg.require_confirmed_before_turn:
            own = (self.pending is not None and self.pending["phase"] == cp.phase and not self.pending["gating"]
                   and not cfg.evidence_only_contradiction_blocks_turn and self.belief_status(cp) == CONFIRMED)
            if own:
                rule += "; M4 evidence-only contradiction at the pre-turn point: turn proceeds, re-check next"
            elif self.pending is not None:
                action, rule = SAFE_STOP, "M4 pre-turn gate: contradiction pending"
                self._stop(cp, rule, None)
            elif self.belief_status(cp) != CONFIRMED:
                action, rule = SAFE_STOP, "M4 pre-turn gate: belief unconfirmed"
                self._stop(cp, rule, None)
        if action != SAFE_STOP and cp.kind == "final":
            if self.pending is not None:
                action, rule = SAFE_STOP, "M6 contradiction pending at the end"
                self._stop(cp, rule, None)
            else:
                self.final_label = self.belief_status(cp)
                rule = (rule + "; " if rule else "") + f"M6 final label {self.final_label}"
        status = self.belief_status(cp)
        dec = Decision(action, rule, ev, status)
        self.log.append({
            "point": cp.index, "phase": cp.phase, "kind": cp.kind, "o_point": cp.o_point, "gating": cp.gating,
            "turns_before": cp.turns_before, "expected_sha": cp.expected_sha, "commanded": cp.commanded,
            "observation": _est_summary(None if obs is None else obs.estimate),
            "image_sha256": list(hashes), "alignment": None if obs is None or obs.alignment is None else
            {"misaligned": list(obs.alignment.get("misaligned", [])),
             "unmeasured": list(obs.alignment.get("unmeasured", []))},
            "evidence": {"cls": ev.cls, "test": ev.test, "detail": ev.detail, "names_alternative": ev.alt_state
                         is not None, "hyp": ev.hyp and {k: ev.hyp[k] for k in ("decision", "winner", "runner_up",
                                                                                 "margin", "min_support")}},
            "belief_before": status_before, "belief_after": status, "decision": action, "rule": rule,
            "pending": None if self.pending is None else {k: v for k, v in self.pending.items() if k != "hashes"
                                                          and k != "alt_state"},
            "degraded_cameras": degraded})
        return dec

    def _stop(self, cp, rule: str, state: str | None) -> None:
        self.stopped = {"phase": cp.phase, "point": cp.index, "rule": rule,
                        "state_label": "KNOWN" if state is not None else "UNKNOWN", "state": state}
        self.final_label = "UNKNOWN"
