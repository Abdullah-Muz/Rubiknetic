"""Offline S3 evaluation harness (DRAFT; UNSCORED; D54, 2026-12-19). No simulation, no rendering.

A tour's check points (``schedule``) are replayed through an injectable EXECUTOR -- "render at the check point's
instant + estimate" -- and the monitor's decisions are scored against the actual cube state afterwards.

Two strictly separated paths:
  RUNTIME     executor.observe(cp) -> Observation -> RuntimeMonitor.step(cp, obs). The executor stands in for the
              renderer + estimator: it may look at the world (a renderer does), the monitor may not.
  EVALUATION  ``score_tour`` compares the monitor's log with ``world`` ({phase: actual state}) and the fault onset.

Executors here are FAKES for testing the rules: ``SyntheticPerception`` (an estimate drawn from the actual state,
the visibility model and per-facelet error rates; NOT a model of the D47 estimator's error process) and
``ReplayExecutor`` (pre-recorded observations by phase). The real adapter is ``recorded.RecordedTourExecutor``.

Belief-side fault injection (the robot's expectation and the world disagree):
  wrong_start      the schedule is built from a start belief one random single-layer move away from the world's
  skipped_turn     turn op j commanded, the world's layer did not move ("none")
  over_rotation    turn op j: the world got a quarter more / less (X <-> X2, X' <-> X2)
  wrong_layer      turn op j: the world turned another face by the same amount
Rates: exact Clopper-Pearson intervals (scipy.stats.beta); checks within a tour are correlated, so the number of
distinct tours is reported next to every per-check count (S3 note §4).
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Protocol

import numpy as np
from scipy.stats import beta

from rubiknetic.cube_logic import ALL_MOVES
from rubiknetic.perception.estimator import Estimate
from rubiknetic.perception.facelets import validate
from rubiknetic.perception.hypothesis import NONE, predict_after

from .monitor import CONTRADICT, SAFE_STOP, MonitorConfig, Observation, RuntimeMonitor
from .schedule import SOLVED, Schedule, build_schedule, world_states

LETTERS = "URFDLB"
FAULTS = ("wrong_start", "skipped_turn", "over_rotation", "wrong_layer")


class CheckPointExecutor(Protocol):
    def observe(self, cp) -> Observation | None: ...


# ------------------------------------------------------------------------------------------------- exact intervals
def clopper_pearson(k: int, n: int, conf: float = 0.95) -> tuple[float, float]:
    """Two-sided exact interval for a binomial proportion k / n."""
    if n <= 0:
        return (0.0, 1.0)
    a = 1.0 - conf
    lo = 0.0 if k == 0 else float(beta.ppf(a / 2, k, n - k + 1))
    hi = 1.0 if k == n else float(beta.ppf(1 - a / 2, k + 1, n - k))
    return lo, hi


def upper_bound(k: int, n: int, conf: float = 0.95) -> float:
    """One-sided exact upper bound (k = 0: 1 - (1 - conf)^(1/n), ~ 3/n at 95 %)."""
    if n <= 0:
        return 1.0
    return 1.0 if k >= n else float(beta.ppf(conf, k + 1, n - k))


def rate(k: int, n: int, conf: float = 0.95) -> dict:
    lo, hi = clopper_pearson(k, n, conf)
    return {"k": k, "n": n, "p": (k / n) if n else None, "ci95": [round(lo, 6), round(hi, 6)],
            "upper95_one_sided": round(upper_bound(k, n, conf), 6)}


# ------------------------------------------------------------------------------------------------------ executors
@dataclass(frozen=True)
class SyntheticErrorModel:
    p_unread: float = 0.15        # visible facelet not read (abstention at the facelet)
    p_misread: float = 0.0        # visible facelet read CONFIDENTLY with a wrong letter
    p_camera_fault: float = 0.0   # whole check without accepted samples
    p_burst: float = 0.0          # per check: a burst of ``burst_size`` confident misreads on one face
    burst_size: int = 3
    margin: float = 20.0          # confident log-likelihood margin (> HypothesisConfig / estimator tau 4)


class SyntheticPerception:
    """FAKE renderer + estimator: an ``estimator.Estimate`` drawn from the actual state at the check point's phase
    (``world``), restricted to the scheduler's visible facelets, with independent per-facelet errors. Deterministic
    per (seed, tour_id, check point)."""

    def __init__(self, world: dict, model: SyntheticErrorModel = SyntheticErrorModel(), seed: int = 0,
                 tour_id: str = ""):
        self.world, self.model, self.seed, self.tour_id = world, model, seed, tour_id
        self.n_calls = 0

    def observe(self, cp) -> Observation:
        self.n_calls += 1
        m = self.model
        key = int(hashlib.sha256(f"{self.seed}|{self.tour_id}|{cp.phase}".encode()).hexdigest()[:12], 16)
        rng = np.random.default_rng(key)
        truth = self.world[cp.phase]
        hashes = (hashlib.sha256(f"img|{self.seed}|{self.tour_id}|{cp.phase}".encode()).hexdigest(),)
        if rng.random() < m.p_camera_fault:
            return Observation(_estimate(["?"] * 54, np.zeros(54, int), m.margin), None, hashes, {"synthetic": True})
        vis = np.array(cp.visible, bool)
        read = vis & (rng.random(54) >= m.p_unread)
        letters = [truth[i] if read[i] else "?" for i in range(54)]
        mis = read & (rng.random(54) < m.p_misread)
        if rng.random() < m.p_burst:
            face = LETTERS[int(rng.integers(6))]
            idx = [i for i in range(54) if read[i] and i // 9 == LETTERS.index(face)]
            for i in list(rng.permutation(idx))[: m.burst_size]:
                mis[i] = True
        for i in np.nonzero(mis)[0]:
            others = [c for c in LETTERS if c != truth[i]]
            letters[i] = others[int(rng.integers(len(others)))]
        return Observation(_estimate(letters, read.astype(int) * 25, m.margin), None, hashes, {"synthetic": True})


def _estimate(letters: list[str], n_samples: np.ndarray, margin: float) -> Estimate:
    L = np.zeros((54, 6))
    reason = []
    for i, c in enumerate(letters):
        if c == "?":
            reason.append("unseen")
            continue
        L[i] = -margin
        L[i, LETTERS.index(c)] = 0.0
        reason.append("ok")
    if "?" in letters:
        label, state, code = "UNKNOWN", None, "too_many_unknown"
    else:
        ok = validate("".join(letters)).legal
        label, state, code = ("KNOWN", "".join(letters), "all_facelets_read_legal") if ok else \
            ("UNKNOWN", None, "illegal_reading")
    marg = np.where(np.asarray(n_samples) > 0, margin, 0.0)
    return Estimate(facelets=list(letters), posterior=np.exp(L), margin=marg, n_samples=np.asarray(n_samples),
                    reason=reason, label=label, state=state, state_reason=code, loglik=L, reason_code=code,
                    class_names=tuple(LETTERS))


class ReplayExecutor:
    """FAKE: returns pre-recorded observations by phase name (None where nothing was recorded)."""

    def __init__(self, by_phase: dict):
        self.by_phase = dict(by_phase)
        self.n_calls = 0

    def observe(self, cp) -> Observation | None:
        self.n_calls += 1
        return self.by_phase.get(cp.phase)


# ------------------------------------------------------------------------------------------------------ run / score
@dataclass
class TourRun:
    log: list
    stopped: dict | None
    final_label: str | None
    n_observed: int
    unconfirmed_contradictions: list = field(default_factory=list)


def run_tour(schedule: Schedule, executor: CheckPointExecutor, cfg: MonitorConfig = MonitorConfig()) -> TourRun:
    """RUNTIME path: acted-on check points in order through executor -> monitor; stops at SAFE_STOP."""
    mon = RuntimeMonitor(cfg)
    n = 0
    for cp in schedule.candidates:
        if not mon.acts_on(cp):
            continue
        obs = executor.observe(cp)
        n += 1
        if mon.step(cp, obs).action == SAFE_STOP:
            break
    return TourRun(mon.log, mon.stopped, mon.final_label, n, mon.unconfirmed_contradictions)


def score_tour(run: TourRun, schedule: Schedule, world: dict, onset_phase_index: int | None) -> dict:
    """EVALUATION path. ``onset_phase_index``: index (in ``schedule.phases``) of the phase at whose end the belief and
    the world first disagree; None for a clean tour."""
    by_phase = {cp.phase: cp for cp in schedule.candidates}
    checks = []
    for rec in run.log:
        cp = by_phase[rec["phase"]]
        clean = world[cp.phase] == cp.expected
        checks.append({"phase": cp.phase, "o_point": cp.o_point or "extra", "kind": cp.kind, "gating": cp.gating,
                       "clean": clean, "evidence": rec["evidence"]["cls"], "test": rec["evidence"]["test"],
                       "decision": rec["decision"]})
    stop = run.stopped
    stop_pi = by_phase[stop["phase"]].phase_index if stop else None
    turn_pis = [p.index for p in schedule.phases if p.family == "TURN"]
    out = {"n_checks": len(checks), "checks": checks, "stopped": stop is not None,
           "stop_rule": stop["rule"] if stop else None, "stop_state_label": stop["state_label"] if stop else None,
           "final_label": run.final_label, "n_unconfirmed_contradictions": len(run.unconfirmed_contradictions)}
    if onset_phase_index is None:
        out.update({"clean_tour": True, "false_stop": stop is not None})
        return out
    acted_after = [c for c, rec in zip(checks, run.log) if by_phase[rec["phase"]].phase_index >= onset_phase_index]
    detected = stop is not None and stop_pi >= onset_phase_index
    latency = None
    if detected:
        latency = next(i for i, c in enumerate(acted_after) if c["phase"] == stop["phase"])
    end_pi = stop_pi if stop is not None else len(schedule.phases)
    out.update({"clean_tour": False, "detected": detected, "false_stop_before_onset": stop is not None and not detected,
                "missed": stop is None, "latency_checks": latency,
                "turns_on_wrong_belief": sum(1 for t in turn_pis if onset_phase_index < t < end_pi),
                "stop_state_correct": (stop is not None and stop["state"] is not None
                                       and stop["state"] == world[stop["phase"]]) if detected else None})
    return out


# ------------------------------------------------------------------------------------------------- fault injection
def turn_ops(plan: dict) -> list[int]:
    return [i for i, o in enumerate(plan["ops"]) if o["op"] == "turn"]


def faulted_move(commanded: str, fault: str, rng: np.random.Generator) -> str:
    face, suffix = commanded[0], commanded[1:]
    if fault == "skipped_turn":
        return NONE
    if fault == "over_rotation":
        return face + ("2" if suffix in ("", "'") else rng.choice(["", "'"]))
    if fault == "wrong_layer":
        return str(rng.choice([f for f in "URFDLB" if f != face])) + suffix
    raise ValueError(fault)


def inject(plan: dict, fault: str | None, rng: np.random.Generator, start: str = SOLVED, turn_k: int | None = None):
    """-> (belief start, world {phase: state}, onset phase index or None, description). The schedule (robot belief)
    is always built from the returned belief start and the COMMANDED moves; the world from ``start`` and the actual
    moves."""
    from .phases import expand
    phases = expand(plan)
    if fault is None:
        return start, world_states(plan, start), None, {"fault": None}
    if fault == "wrong_start":
        m = str(ALL_MOVES[int(rng.integers(len(ALL_MOVES)))])
        return predict_after(start, m), world_states(plan, start), 0, {"fault": fault, "belief_extra_move": m}
    tops = turn_ops(plan)
    j = tops[int(rng.integers(len(tops)))] if turn_k is None else tops[turn_k]
    cmd = plan["ops"][j]["move"]
    actual = faulted_move(cmd, fault, rng)
    world = world_states(plan, start, {j: actual})
    onset = next(p.index for p in phases if p.family == "TURN" and p.op_index == j)
    return start, world, onset, {"fault": fault, "op": j, "commanded": cmd, "actual": actual}


def evaluate_plan(plan: dict, model: SyntheticErrorModel, seeds, faults=(None,) + FAULTS,
                  cfg: MonitorConfig = MonitorConfig(), tour_tag: str = "") -> list[dict]:
    """Synthetic replay of one plan: every (seed, fault) pair -> one scored tour."""
    rows = []
    schedules: dict[str, Schedule] = {}                  # the schedule depends on the plan and the start belief only
    for seed in seeds:
        for fault in faults:
            rng = np.random.default_rng([int(seed), FAULTS.index(fault) + 1 if fault else 0])
            b0, world, onset, desc = inject(plan, fault, rng)
            if b0 not in schedules:
                schedules[b0] = build_schedule(plan, b0)
            sch = schedules[b0]
            ex = SyntheticPerception(world, model, seed, f"{tour_tag}|{fault}")
            run = run_tour(sch, ex, cfg)
            s = score_tour(run, sch, world, onset)
            s.update({"seed": int(seed), "tour": tour_tag, **desc})
            rows.append(s)
    return rows


def aggregate(rows: list[dict]) -> dict:
    """Rates over scored tours: per-check false contradictions by O-point (clean checks only), tour false stops,
    detection / missed / latency per fault type."""
    clean_checks: dict[str, list[int]] = {}
    tours_by_type: dict[str, set] = {}
    false_confirm: dict[str, list[int]] = {}             # CONFIRM on a check whose world state != expected
    for r in rows:
        for c in r["checks"]:
            if not c["clean"]:
                d = false_confirm.setdefault(c["o_point"], [0, 0])
                d[0] += int(c["evidence"] == "CONFIRM")
                d[1] += 1
                continue
            key = c["o_point"]
            d = clean_checks.setdefault(key, [0, 0])
            d[0] += int(c["evidence"] == CONTRADICT)
            d[1] += 1
            tours_by_type.setdefault(key, set()).add((r["tour"], r["seed"], r.get("fault")))
    gating_k = sum(clean_checks[k][0] for k in clean_checks if k in ("O0", "O2", "O3", "O4"))
    gating_n = sum(clean_checks[k][1] for k in clean_checks if k in ("O0", "O2", "O3", "O4"))
    out = {"per_check_false_contradiction": {k: {**rate(*v), "n_tours": len(tours_by_type[k])}
                                             for k, v in sorted(clean_checks.items())},
           "gating_checks_false_contradiction": rate(gating_k, gating_n),
           "per_check_false_confirmation": {k: rate(*v) for k, v in sorted(false_confirm.items())}}
    clean = [r for r in rows if r["clean_tour"]]
    out["clean_tours"] = {"false_stop": rate(sum(r["false_stop"] for r in clean), len(clean)),
                          "final_unconfirmed": sum(r["final_label"] == "UNCONFIRMED" for r in clean),
                          "unconfirmed_contradictions": sum(r["n_unconfirmed_contradictions"] for r in clean),
                          "stop_rules": _count(r["stop_rule"] for r in clean if r["false_stop"])}
    by_fault = {}
    for f in FAULTS:
        fr = [r for r in rows if r.get("fault") == f]
        if not fr:
            continue
        det = [r for r in fr if r["detected"]]
        by_fault[f] = {"detected": rate(len(det), len(fr)), "missed": rate(sum(r["missed"] for r in fr), len(fr)),
                       "missed_final_confirmed": sum(r["missed"] and r["final_label"] == "CONFIRMED" for r in fr),
                       "missed_final_unconfirmed": sum(r["missed"] and r["final_label"] != "CONFIRMED" for r in fr),
                       "false_stop_before_onset": sum(r["false_stop_before_onset"] for r in fr),
                       "latency_checks_mean": round(float(np.mean([r["latency_checks"] for r in det])), 3)
                       if det else None,
                       "turns_on_wrong_belief_max": max(r["turns_on_wrong_belief"] for r in fr),
                       "turns_on_wrong_belief_mean": round(float(np.mean([r["turns_on_wrong_belief"] for r in fr])), 3),
                       "stop_state_known_and_correct": sum(bool(r["stop_state_correct"]) for r in det),
                       "stop_rules": _count(r["stop_rule"] for r in det)}
    out["faults"] = by_fault
    return out


def _count(it) -> dict:
    d: dict = {}
    for x in it:
        d[x] = d.get(x, 0) + 1
    return dict(sorted(d.items(), key=lambda kv: -kv[1]))
