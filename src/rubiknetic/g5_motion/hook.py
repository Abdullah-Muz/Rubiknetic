"""Phase-end hook object for a camera-gated G4 / G6 tour (DRAFT PROPOSAL; not wired into any executor; D54,
2026-12-19). The executor-side change it needs is a diff in ``experiments/D54_g5_s3_motion/README.md`` (not applied).

The executor calls ``hook(phase_name, ctx)`` at the end of every ``run_phase``. The hook ignores phases that are not
acted-on check points of its schedule; at a check point it calls the injected ``observe(cp, ctx)`` -- which must
render from its OWN MjData copy (``mj_forward`` only; the executor's ``d``, controls and RNG untouched) and run the
estimator on images + robot joint state + the robot's cube-pose belief -- and passes the result to the monitor. It
returns None (go on) or a stop verdict {"action": "SAFE_STOP", "rule", "state_label", "state", "phase"}.

A phase the schedule did not predict (a retry's BACK_k, a second H1_k attempt, a suffixed name) means the tour left
the clean path the expected beliefs were computed for: the hook then stops observing and reports it
(``off_schedule``); robot-signal rules (P-181 R1) keep deciding as before.
"""
from __future__ import annotations

from .monitor import SAFE_STOP, MonitorConfig, RuntimeMonitor


class PhaseEndHook:
    def __init__(self, schedule, observe, cfg: MonitorConfig = MonitorConfig()):
        self.monitor = RuntimeMonitor(cfg)
        self.observe = observe
        self.points = {cp.phase: cp for cp in schedule.candidates if self.monitor.acts_on(cp)}
        self.expected_names = [p.name for p in schedule.phases]
        self.seen: list[str] = []
        self.off_schedule: dict | None = None

    def __call__(self, phase_name: str, ctx=None) -> dict | None:
        if self.off_schedule is not None or self.monitor.stopped is not None:
            return None
        i = len(self.seen)
        self.seen.append(phase_name)
        if i >= len(self.expected_names) or self.expected_names[i] != phase_name:
            self.off_schedule = {"at": phase_name, "position": i,
                                 "expected": self.expected_names[i] if i < len(self.expected_names) else None}
            return None
        cp = self.points.get(phase_name)
        if cp is None:
            return None
        dec = self.monitor.step(cp, self.observe(cp, ctx))
        if dec.action != SAFE_STOP:
            return None
        st = self.monitor.stopped
        return {"action": SAFE_STOP, "rule": st["rule"], "state_label": st["state_label"], "state": st["state"],
                "phase": st["phase"]}
