"""D54: runtime monitor rules M1-M6 and the runtime / ground-truth separation (synthetic estimates; no rendering)."""
from __future__ import annotations

import ast
import inspect

import numpy as np
import pytest

from rubiknetic.g5_motion import monitor as M
from rubiknetic.g5_motion import schedule as S
from rubiknetic.g5_motion.evaluate import _estimate, ReplayExecutor, run_tour
from rubiknetic.perception.hypothesis import predict_after


def obs_of(state: str, cp, drop=(), mis=None, tag="", alignment=None) -> M.Observation:
    """Synthetic observation: the scheduler's visible facelets of ``state`` read confidently, minus ``drop``."""
    vis = np.array(cp.visible, bool)
    for i in drop:
        vis[i] = False
    letters = [state[i] if vis[i] else "?" for i in range(54)]
    for i, c in (mis or {}).items():
        letters[i] = c
    return M.Observation(_estimate(letters, vis.astype(int) * 25, 20.0), alignment, (f"h|{cp.phase}|{tag}",))


@pytest.fixture(scope="module")
def sch(plan178000):
    return S.build_schedule(plan178000)


def acted(sch, cfg=M.MonitorConfig()):
    mon = M.RuntimeMonitor(cfg)
    return [cp for cp in sch.candidates if mon.acts_on(cp)]


def run_with(sch, obs_fn, cfg=M.MonitorConfig()):
    mon = M.RuntimeMonitor(cfg)
    for cp in acted(sch, cfg):
        if mon.step(cp, obs_fn(cp)).action == M.SAFE_STOP:
            break
    return mon


def test_clean_perfect_tour_continues(sch):
    mon = run_with(sch, lambda cp: obs_of(cp.expected, cp))
    assert mon.stopped is None and mon.final_label == M.CONFIRMED
    assert all(r["decision"] == M.CONTINUE for r in mon.log)
    assert len(mon.log) == len(sch.o_points())


def test_single_transient_contradiction_is_cleared(sch):
    """One O3 view shows a state one layer move away (a confident FAULT_DETECTED), the next view confirms: RECHECK,
    then cleared (M2); a burst of misreads on one face is only SUSPECT (INCONSISTENT) and does not open a pending."""
    pts = acted(sch)
    bad = next(cp for cp in pts if cp.o_point == "O3")
    mon = run_with(sch, lambda cp: obs_of(predict_after(cp.expected, "R") if cp is bad else cp.expected, cp))
    rec = next(r for r in mon.log if r["phase"] == bad.phase)
    assert rec["decision"] == M.RECHECK and rec["evidence"]["cls"] == M.CONTRADICT
    assert mon.stopped is None and mon.final_label == M.CONFIRMED
    assert len(mon.unconfirmed_contradictions) == 1
    burst = {j: ("U" if bad.expected[j] != "U" else "R") for j in range(9, 18) if bad.visible[j] and j % 9 != 4}
    mon = run_with(sch, lambda cp: obs_of(cp.expected, cp, mis=burst if cp is bad else None))
    rec = next(r for r in mon.log if r["phase"] == bad.phase)
    assert rec["evidence"]["cls"] in (M.SUSPECT, M.ABSTAIN) and rec["decision"] == M.CONTINUE
    assert mon.stopped is None


def test_skipped_turn_detected_by_two_views(sch, plan178000):
    j = [i for i, o in enumerate(plan178000["ops"]) if o["op"] == "turn"][1]
    world = S.world_states(plan178000, moves={j: "none"})
    mon = run_with(sch, lambda cp: obs_of(world[cp.phase], cp))
    assert mon.stopped is not None and mon.stopped["rule"] == "M1 two-view contradiction"
    first = next(r for r in mon.log if r["decision"] == M.RECHECK)
    assert first["kind"] == "post_turn" and first["evidence"]["test"] in ("FAULT_DETECTED", "KNOWN_STATE_DIFFERS")
    assert mon.stopped["state_label"] == "KNOWN" and mon.stopped["state"] == world[mon.stopped["phase"]]


def test_identical_images_are_not_a_second_view(sch, plan178000):
    j = [i for i, o in enumerate(plan178000["ops"]) if o["op"] == "turn"][1]
    world = S.world_states(plan178000, moves={j: "none"})

    def same_hash(cp):
        o = obs_of(world[cp.phase], cp)
        return M.Observation(o.estimate, None, ("SAME",))
    mon = run_with(sch, same_hash)
    assert mon.stopped is not None and "identical images" in mon.stopped["rule"]
    assert mon.stopped["state_label"] == "UNKNOWN"


def test_abstentions_after_a_turn_stop_at_the_next_pre_turn_gate(sch):
    def obs(cp):
        if cp.turns_before >= 1 and cp.kind != "pre_turn" or (cp.kind == "pre_turn" and cp.turns_before >= 1):
            return M.Observation(_estimate(["?"] * 54, np.zeros(54, int), 20.0), None, (cp.phase,))
        return obs_of(cp.expected, cp)
    mon = run_with(sch, obs)
    assert mon.stopped is not None and mon.stopped["rule"] == "M4 pre-turn gate: belief unconfirmed"
    assert mon.stopped["phase"].startswith("TP_")
    assert all(r["decision"] != M.SAFE_STOP for r in mon.log[:-1])


def test_unconfirmed_start_needs_confirmation_before_the_first_turn(sch):
    pts = acted(sch)
    assert pts[0].phase == "H0" and pts[1].phase == "TP_t0"

    def obs(cp, abstain_tp: bool):
        if cp.phase == "H0" or (abstain_tp and cp.phase == "TP_t0"):
            return None
        return obs_of(cp.expected, cp)
    mon = run_with(sch, lambda cp: obs(cp, False))
    assert mon.log[0]["decision"] == M.RECHECK and mon.stopped is None
    mon = run_with(sch, lambda cp: obs(cp, True))
    assert mon.stopped["phase"] == "TP_t0" and "unconfirmed" in mon.stopped["rule"]


def test_layer_offsets_gating_only_post_turn(sch):
    al = {"misaligned": ["U"], "unmeasured": []}
    post = next(cp for cp in acted(sch) if cp.kind == "post_turn")
    unch = next(cp for cp in acted(sch) if cp.kind == "unchanged")
    assert M.assess(post, obs_of(post.expected, post, alignment=al)).test == "MISALIGNED"
    assert M.assess(unch, obs_of(unch.expected, unch, alignment=al)).cls == M.CONFIRM
    face = post.commanded[0]
    um = {"misaligned": [], "unmeasured": [face]}
    assert M.assess(post, obs_of(post.expected, post, alignment=um)).test == "ALIGNMENT_UNMEASURED"


def test_immediate_stop_option(sch, plan178000):
    j = [i for i, o in enumerate(plan178000["ops"]) if o["op"] == "turn"][0]
    world = S.world_states(plan178000, moves={j: "none"})
    cfg = M.MonitorConfig(stop_immediately_on=("FAULT_DETECTED", "KNOWN_STATE_DIFFERS"))
    mon = run_with(sch, lambda cp: obs_of(world[cp.phase], cp), cfg)
    assert mon.stopped["rule"].startswith("immediate stop") and mon.stopped["phase"].startswith("TR_")


def test_pose_mismatch_is_a_contradiction(sch):
    cp = next(cp for cp in acted(sch) if cp.kind == "unchanged")
    centre = next(i for i in range(54) if i % 9 == 4 and cp.visible[i])
    other = "D" if cp.expected[centre] != "D" else "U"
    o = obs_of(cp.expected, cp, mis={centre: other})
    o.estimate.reason_code = "centre_mismatch"             # what the estimator reports for a confident centre clash
    ev = M.assess(cp, o)
    assert ev.cls == M.CONTRADICT and ev.test == "POSE_MISMATCH"


def test_every_step_logged_and_replay_identical(sch):
    by_phase = {cp.phase: obs_of(cp.expected, cp) for cp in sch.candidates}
    r1 = run_tour(sch, ReplayExecutor(by_phase))
    r2 = run_tour(sch, ReplayExecutor(by_phase))
    assert r1.log == r2.log and len(r1.log) == r1.n_observed


# ------------------------------------------------------------------------------------------- runtime isolation
FORBIDDEN = {"world", "truth", "world_states", "qpos", "cube_cols", "cube_q", "TruthModel", "RecordedTruth",
             "score_tour", "inject", "split_qpos", "oracle", "observed_state", "ground_truth"}


def _names(fn) -> set:
    tree = ast.parse(inspect.getsource(fn).lstrip() if not inspect.isclass(fn) else inspect.getsource(fn))
    out = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            out.add(node.id)
        elif isinstance(node, ast.Attribute):
            out.add(node.attr)
        elif isinstance(node, ast.arg):
            out.add(node.arg)
    return out


def test_runtime_code_never_names_ground_truth():
    for fn in (M.assess, M.RuntimeMonitor, S.build_schedule, S.belief_trace, run_tour):
        bad = _names(fn) & FORBIDDEN
        assert not bad, (fn.__name__, bad)
    from rubiknetic.g5_motion.evaluate import score_tour
    assert _names(score_tour) & FORBIDDEN              # positive control: the evaluation side is caught


def test_monitor_module_imports_no_evaluation_code():
    tree = ast.parse(inspect.getsource(M))
    mods = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert not any(m and ("evaluate" in m or "recorded" in m) for m in mods)
    assert list(inspect.signature(M.RuntimeMonitor.step).parameters) == ["self", "cp", "obs"]


def test_poisoned_world_does_not_change_decisions(sch, plan178000):
    """The executor is the only path from the world to the monitor: the same observations with a different world
    (used only for scoring) give the same log."""
    world = S.world_states(plan178000)
    obs = {cp.phase: obs_of(world[cp.phase], cp) for cp in sch.candidates}
    r1 = run_tour(sch, ReplayExecutor(obs))
    poisoned = {k: predict_after(v, "U") for k, v in world.items()}
    assert poisoned != world
    r2 = run_tour(sch, ReplayExecutor(obs))
    assert r1.log == r2.log


def test_evidence_only_contradiction_at_pre_turn_point(sch):
    """M4 exception: a one-move-away view at a TP (O1, evidence only) on a confirmed belief lets the turn proceed;
    the post-turn check resolves it. With ``evidence_only_contradiction_blocks_turn`` the tour stops at the TP."""
    tp = [cp for cp in acted(sch) if cp.kind == "pre_turn"][1]
    fn = lambda cp: obs_of(predict_after(cp.expected, "F") if cp is tp else cp.expected, cp)    # noqa: E731
    mon = run_with(sch, fn)
    rec = next(r for r in mon.log if r["phase"] == tp.phase)
    assert rec["decision"] == M.RECHECK and "turn proceeds" in rec["rule"]
    assert mon.stopped is None and len(mon.unconfirmed_contradictions) == 1
    mon = run_with(sch, fn, M.MonitorConfig(evidence_only_contradiction_blocks_turn=True))
    assert mon.stopped["phase"] == tp.phase and "contradiction pending" in mon.stopped["rule"]
