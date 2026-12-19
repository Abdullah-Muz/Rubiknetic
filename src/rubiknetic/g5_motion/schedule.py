"""Check-point scheduler for S3 (DRAFT PROPOSAL; UNSCORED; D54, 2026-12-19). Deterministic; no simulation.

``build_schedule(plan)`` lists every phase END of a compiled G4 tour at which a camera check is POSSIBLE:

  still    the phase is not a contact-motion phase (``phases.SPECS``) and ends with a commanded hold >= ``min_settle_s``;
  held     exactly one arm holds the cube at the phase end (both-hold phases are contact phases anyway);
  visible  the pose-based visibility model (``visibility``) leaves >= ``min_visible`` facelets seen by a fixed camera,
           and the check is DECIDABLE from those facelets: every alternative outcome the check must separate
           (post-turn: the other 18 outcomes of the hypothesis set; elsewhere: the 18 single-layer moves away from the
           expected state) differs from the expected state on >= ``min_discriminating`` visible facelets (the
           hypothesis test's ``min_support``, 2).

Each check point carries the EXPECTED BELIEF at that instant: the plan's start belief (default: the solved home
assembly, as every G4 tour starts; FACT D47 step 11) with every commanded turn completed before the instant applied
through ``perception.hypothesis.predict_after`` (the independent oracle ``cube_logic``). Whole-cube reorientations do not
change the cube-frame belief (the estimator reads in the cube frame at the commanded / believed pose).

O-points (PROPOSAL S3-a, S3 note §2; brief D1): O0 = H0 (acquire), O1 = TP_* (pre-turn, evidence only and the D2
pre-turn gate), O2 = TR_* (post-turn), O3 = H6_k / R6_k (unchanged after a handoff), O4 = C2_carry (unchanged after a
carry), O5 = HOLD_end (final, reported). Every other still / held / visible phase end is listed as an EXTRA point
(evidence only; not used by the monitor unless configured).

Only the plan is read. Belief strings are 54 letters in ``perception.facelets.SLOTS`` order.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field

import numpy as np

from rubiknetic.perception.facelets import SOLVED_FACELETS, validate
from rubiknetic.perception.hypothesis import NONE, hypothesis_predictions, predict_after

from . import visibility as V
from .phases import Phase, expand

SOLVED = "".join(SOLVED_FACELETS)
O_POINT = {"H0": "O0", "TP": "O1", "TR": "O2", "H6": "O3", "R6": "O3", "C2": "O4", "HOLD_end": "O5"}
KIND = {"H0": "acquire", "TP": "pre_turn", "TR": "post_turn", "H6": "unchanged", "R6": "unchanged",
        "C2": "unchanged", "HOLD_end": "final"}
GATING = {"O0", "O2", "O3", "O4"}            # S3 note §2: gating points; O1 / O5 / extras are evidence only


@dataclass(frozen=True)
class ScheduleConfig:
    min_settle_s: float = 0.3
    min_visible: int = 27
    min_discriminating: int = 2
    recentre: bool = True
    vis: V.VisibilityConfig = V.VisibilityConfig()


@dataclass(frozen=True)
class CheckPoint:
    index: int                    # position in the schedule's candidate list
    phase: str
    phase_index: int
    family: str
    o_point: str | None           # O0..O5, or None for an extra point
    kind: str                     # acquire / pre_turn / post_turn / unchanged / final
    gating: bool                  # S3-a gating point
    pre_turn_gate: bool           # TP: the D2 rule "no turn without a confirmed belief" applies here
    expected: str                 # expected belief (54 letters) at this instant
    pre_turn: str | None          # post_turn: the belief before the turn
    commanded: str                # post_turn: the commanded move; otherwise "none"
    turns_before: int             # turns completed before this instant
    op_index: int | None
    holder: str | None
    other: str
    settle_s: float
    R: tuple
    grips: tuple                  # (arm, gid, closed)
    n_visible: int
    visible: tuple                # 54 bools
    min_discriminating: int       # min over alternatives of visible differing facelets
    weakest_alternative: str
    possible: bool
    why_not: str = ""
    move: str | None = None

    @property
    def expected_sha(self) -> str:
        return hashlib.sha256(self.expected.encode()).hexdigest()[:16]


@dataclass
class Schedule:
    meta: dict
    phases: list[Phase]
    candidates: list[CheckPoint]                    # every non-contact phase end, possible or not
    points: list[CheckPoint] = field(default_factory=list)   # the possible ones

    def o_points(self) -> list[CheckPoint]:
        return [p for p in self.points if p.o_point is not None]

    def summary(self) -> dict:
        by = {}
        for p in self.candidates:
            key = p.o_point or "extra"
            d = by.setdefault(key, {"candidates": 0, "possible": 0, "why_not": {}})
            d["candidates"] += 1
            d["possible"] += int(p.possible)
            if not p.possible:
                d["why_not"][p.why_not] = d["why_not"].get(p.why_not, 0) + 1
        o = self.o_points()
        return {"n_phases": len(self.phases), "n_candidates": len(self.candidates), "n_possible": len(self.points),
                "n_o_points_possible": len(o), "n_gating_possible": sum(p.gating for p in o), "by_point": by,
                "n_turns": sum(1 for p in self.phases if p.family == "TURN")}

    def to_json(self) -> dict:
        return {"meta": self.meta, "summary": self.summary(),
                "candidates": [_cp_json(p) for p in self.candidates]}

    def digest(self) -> str:
        return hashlib.sha256(json.dumps(self.to_json(), sort_keys=True).encode()).hexdigest()


def _cp_json(p: CheckPoint) -> dict:
    d = asdict(p)
    d["visible"] = "".join("1" if v else "0" for v in p.visible)
    return d


def belief_trace(phases: list[Phase], start: str, moves: dict | None = None) -> list[tuple[str, str | None]]:
    """(belief at the phase end, belief before the most recent turn) per phase. ``moves`` overrides the move a turn
    op actually applies ({op_index: move or "none"}); used by the evaluation side to build the WORLD trace with the
    same code (never by the runtime side)."""
    moves = moves or {}
    b, pre = start, None
    out = []
    for ph in phases:
        if ph.family == "TURN":
            pre = b
            b = predict_after(b, moves.get(ph.op_index, ph.move))
        out.append((b, pre))
    return out


def _alternatives(cp_kind: str, expected: str, pre: str | None, commanded: str) -> list[tuple[str, str]]:
    """(state, name) of the outcomes the check must separate from the expected state."""
    if cp_kind == "post_turn" and pre is not None:
        return [(s, "|".join(hs)) for s, hs in hypothesis_predictions(pre) if s != expected]
    return [(s, "|".join(hs)) for s, hs in hypothesis_predictions(expected) if s != expected]


def build_schedule(plan: dict, start_belief: str = SOLVED, cfg: ScheduleConfig = ScheduleConfig(),
                   cameras: dict | None = None) -> Schedule:
    if not validate(start_belief).legal:
        raise ValueError("start belief is not a legal cube state")
    phases = expand(plan, cfg.recentre)
    trace = belief_trace(phases, start_belief)
    cands: list[CheckPoint] = []
    for ph, (b, pre) in zip(phases, trace):
        if ph.contact_motion:
            continue
        fam = ph.family
        op = O_POINT.get(fam)
        kind = KIND.get(fam, "unchanged")
        commanded = ph.move if kind == "post_turn" else NONE
        vis = V.visible(ph.R, ph.grips, cameras, cfg=cfg.vis)
        mask = vis["visible"]
        alts = _alternatives(kind, b, pre, commanded)
        diffs = [(int(sum(1 for i in range(54) if mask[i] and s[i] != b[i])), name) for s, name in alts]
        md, weak = min(diffs) if diffs else (54, "")
        why = ""
        if ph.settle_s + 1e-9 < cfg.min_settle_s:
            why = f"settle {ph.settle_s} s < {cfg.min_settle_s} s"
        elif ph.holder not in ("A", "B"):
            why = f"holder {ph.holder}"
        elif int(mask.sum()) < cfg.min_visible:
            why = f"visible {int(mask.sum())} < {cfg.min_visible}"
        elif md < cfg.min_discriminating:
            why = f"undecidable: {weak} differs on {md} visible facelet(s)"
        cands.append(CheckPoint(
            index=len(cands), phase=ph.name, phase_index=ph.index, family=fam, o_point=op, kind=kind,
            gating=op in GATING, pre_turn_gate=fam == "TP", expected=b, pre_turn=pre if kind == "post_turn" else None,
            commanded=str(commanded), turns_before=ph.turns_before, op_index=ph.op_index, holder=ph.holder,
            other=ph.other, settle_s=ph.settle_s, R=ph.R, grips=tuple((g.arm, g.gid, g.closed) for g in ph.grips),
            n_visible=int(mask.sum()), visible=tuple(bool(v) for v in mask), min_discriminating=md,
            weakest_alternative=weak, possible=not why, why_not=why, move=ph.move))
    meta = {"schema": "d54-s3-schedule-v1", "plan_meta": plan.get("meta", {}),
            "start_belief_sha": hashlib.sha256(start_belief.encode()).hexdigest()[:16],
            "config": {"min_settle_s": cfg.min_settle_s, "min_visible": cfg.min_visible,
                       "min_discriminating": cfg.min_discriminating, "recentre": cfg.recentre,
                       "cos_min": cfg.vis.cos_min, "min_cameras": cfg.vis.min_cameras,
                       "pad_margin": cfg.vis.pad_margin},
            "cameras": sorted((cameras or V.OPTION_B_CAMERAS).keys())}
    return Schedule(meta, phases, cands, [c for c in cands if c.possible])


def world_states(plan: dict, start_state: str = SOLVED, moves: dict | None = None,
                 recentre: bool = True) -> dict[str, str]:
    """EVALUATION SIDE ONLY: the actual cube state at every phase end of a tour in which turn op i applied
    ``moves[i]`` (default: the commanded move). {phase name: 54 letters}."""
    phases = expand(plan, recentre)
    return {ph.name: b for ph, (b, _) in zip(phases, belief_trace(phases, start_state, moves))}


def rotation_check(R) -> bool:
    R = np.asarray(R, float)
    return bool(np.allclose(R @ R.T, np.eye(3)) and round(float(np.linalg.det(R))) == 1)
