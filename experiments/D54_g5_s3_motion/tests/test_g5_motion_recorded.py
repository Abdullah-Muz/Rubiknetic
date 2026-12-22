"""D54: the real recording adapter, exercised only with an injected fake ``real_pose_eval`` (no MuJoCo, no render)."""
from __future__ import annotations

import ast
import inspect
from dataclasses import dataclass, field
from types import SimpleNamespace

import numpy as np

from rubiknetic.g5_motion import recorded as RC
from rubiknetic.g5_motion import schedule as S
from rubiknetic.g5_motion.evaluate import _estimate

NQ_ROBOT, NQ_CUBE = 3, 4


@dataclass
class FakeWorld:
    model: object
    cams: dict
    max_renders: int
    n: int = 0
    shot: list = field(default_factory=list)

    def shooter(self, pose, tag):
        def shoot(name, e):
            self.n += 1
            self.shot.append((tag, name, float(e), tuple(np.round(pose, 6))))
            return np.full((4, 4, 3), int(pose[0] * 10) % 255, np.uint8)
        return shoot


def fake_rpe(calls: list):
    def split_qpos(layout, q):
        return {f"j{i}": float(q[i]) for i in range(NQ_ROBOT)}, np.asarray(q[NQ_ROBOT:], float).copy()

    def track_beliefs(gposes, phases, R, t):
        return [SimpleNamespace(R=np.eye(3), t=np.array(g["A"]), holder="A") for g in gposes]

    def observe(shoot, cams, belief, design, model, ae_cfg, names):
        return {n: shoot(n, 1.0) for n in names}, {n: 1.0 for n in names}, {}

    @dataclass
    class RuntimeInputs:
        images: dict
        exposures: dict
        robot_joint_state: dict
        belief: object

    def runtime_estimate(ri, pipe):
        calls.append({"robot": dict(ri.robot_joint_state), "belief_t": tuple(ri.belief.t)})
        return _estimate(["?"] * 54, np.zeros(54, int), 20.0)

    gfk = SimpleNamespace(poses=lambda js: {"A": (js["j0"], js["j1"], js["j2"])})
    return SimpleNamespace(
        qpos_layout=lambda m: None, split_qpos=split_qpos, GripperFK=lambda m: gfk,
        setup_prior=lambda m: (np.eye(3), np.zeros(3)), track_beliefs=track_beliefs,
        load_pipeline=lambda m: SimpleNamespace(cams={"c1": 0, "c2": 0, "c3": 0, "c4": 0},
                                                names=["c1", "c2", "c3", "c4"], design=None, model=None, ae_cfg=None),
        World=FakeWorld, observe=observe, RuntimeInputs=RuntimeInputs, runtime_estimate=runtime_estimate,
        TruthModel=lambda m: SimpleNamespace(truth_facelets=lambda cols: {"facelets": f"cols{cols.sum():.1f}"}))


def recording(phases, cube_value):
    poses = np.array([[0.1 * i, 0.2, 0.3] + [cube_value] * NQ_CUBE for i in range(len(phases))])
    return {"model": "M", "poses": poses, "labels": {"phase": phases, "t": [0.07 * i for i in range(len(phases))]}}


PHASES = ["H0", "H0", "Z_t0", "TP_t0", "TP_t0", "TA_t0", "TURN_t0", "TR_t0", "TR_t0", "TR_t0"]


def cp(phase, kind="unchanged"):
    return SimpleNamespace(phase=phase, kind=kind)


def test_last_pose_of_phase():
    assert RC.last_pose_of_phase(PHASES)["TP_t0"] == 4 and RC.last_pose_of_phase(PHASES)["TR_t0"] == 9
    assert "X" not in RC.last_pose_of_phase(["X", "Y", "X"])            # two blocks: ambiguous, left out


def _executor(cube_value, calls, max_renders=60):
    return RC.RecordedTourExecutor("unused", rpe=fake_rpe(calls), loader=lambda d: recording(PHASES, cube_value),
                                   max_renders=max_renders, offsets_fn=lambda ri, b, p: {"misaligned": [],
                                                                                         "unmeasured": []})


def test_observe_uses_the_last_pose_and_eight_renders():
    calls = []
    ex = _executor(0.5, calls)
    o = ex.observe(cp("TR_t0", "post_turn"))
    assert o.meta["pose_index"] == 9 and o.alignment == {"misaligned": [], "unmeasured": []}
    assert ex.world.n == 4                       # the fake observe shoots one frame per camera
    assert len(o.image_sha256) == 4
    assert ex.observe(cp("TURN_t0+")) is None and ex.skipped[-1]["why"].startswith("phase not")


def test_cube_columns_never_reach_the_estimate():
    """Poison test: garbage in the cube columns leaves every estimator input identical."""
    c1, c2 = [], []
    for value, calls in ((0.5, c1), (1e9, c2)):
        ex = _executor(value, calls)
        for ph in ("H0", "TP_t0", "TR_t0"):
            ex.observe(cp(ph))
    assert c1 == c2 and len(c1) == 3


def test_render_budget_respected():
    calls = []
    ex = _executor(0.5, calls, max_renders=10)
    assert ex.observe(cp("H0")) is not None
    assert ex.observe(cp("TP_t0")) is None and ex.skipped[-1]["why"] == "render budget exhausted"


def test_truth_side_reads_cube_columns_only_there():
    calls = []
    ex = _executor(0.5, calls)
    assert RC.RecordedTruth(ex).facelets("H0") == "cols2.0"
    src = inspect.getsource(RC.RecordedTourExecutor.observe)
    names = {n.attr for n in ast.walk(ast.parse(src.lstrip().replace("def observe", "def observe", 1)))
             if isinstance(n, ast.Attribute)}
    assert "_cube_cols" not in names and "TruthModel" not in names


def test_schedule_phase_names_exist_in_a_real_style_label_list(plan178000):
    """The check points' phase names are the executor's names, so a recording labelled by seq_tour maps them."""
    sch = S.build_schedule(plan178000)
    labels = [p.name for p in sch.phases for _ in range(3)]
    inst = RC.last_pose_of_phase(labels)
    assert all(c.phase in inst for c in sch.points)
