"""D54: the phase-end hook object driven by a fake executor phase stream (no MuJoCo)."""
from __future__ import annotations

from rubiknetic.g5_motion import schedule as S
from rubiknetic.g5_motion.evaluate import SyntheticErrorModel, SyntheticPerception
from rubiknetic.g5_motion.hook import PhaseEndHook


def stream(sch, hook):
    out = []
    for name in [p.name for p in sch.phases]:
        v = hook(name, None)
        out.append((name, v))
        if v:
            break
    return out


def test_clean_stream_never_stops(plan178000):
    sch = S.build_schedule(plan178000)
    per = SyntheticPerception(S.world_states(plan178000), SyntheticErrorModel(p_unread=0.0))
    hook = PhaseEndHook(sch, lambda cp, ctx: per.observe(cp))
    out = stream(sch, hook)
    assert all(v is None for _, v in out) and hook.monitor.final_label == "CONFIRMED"
    assert per.n_calls == len(sch.o_points())


def test_faulted_stream_stops_before_the_next_turn_starts(plan178000):
    j = [i for i, o in enumerate(plan178000["ops"]) if o["op"] == "turn"][1]
    sch = S.build_schedule(plan178000)
    per = SyntheticPerception(S.world_states(plan178000, moves={j: "none"}), SyntheticErrorModel(p_unread=0.0))
    hook = PhaseEndHook(sch, lambda cp, ctx: per.observe(cp))
    out = stream(sch, hook)
    name, verdict = out[-1]
    assert verdict["action"] == "SAFE_STOP" and verdict["state_label"] == "KNOWN"
    idx = [p.name for p in sch.phases].index(name)
    later_turns = [p for p in sch.phases[:idx + 1] if p.family == "TURN" and p.op_index > j]
    assert not later_turns


def test_off_schedule_phase_disables_the_hook(plan178000):
    sch = S.build_schedule(plan178000)
    calls = []
    hook = PhaseEndHook(sch, lambda cp, ctx: calls.append(cp.phase))
    assert hook("H0") is None                                # observe returned no observation: abstain, go on
    hook("BACK_1")
    assert hook.off_schedule["at"] == "BACK_1"
    n = len(calls)
    hook("TP_t0")
    assert len(calls) == n
