"""Real executor adapter: D50 tour recording -> render at a check point -> D47 estimate (DRAFT; NEVER RUN on real
renders in this branch; exercised only with injected fakes; D54, 2026-12-19).

Input: a recording made by ``make_tour_gif.py record`` (branch ``g4-tour-gif``): ``model.mjb`` (the stepped model),
``qpos.npy`` (full qpos every 0.07 s simulated) and ``labels.json`` ({"phase": [...], "t": [...]}, the executor phase
of every pose). A check point (``schedule.CheckPoint``) is observed at the LAST recorded pose of its phase (the end of
the phase's settle; the same instant rule as D47 ``real_pose_eval`` R1 for H6_k / R6_k).

Runtime / truth separation (as D47 ``real_pose_eval``, whose functions are reused through the injectable ``rpe``
module): each recorded pose is cut once by ``split_qpos`` into the robot joint state (runtime) and the cube columns
(ground truth). The robot's cube-pose belief comes from gripper FK of the robot joint state (``track_beliefs``); the
FULL pose goes only to the renderer (``World.shooter``: ``mj_forward`` on its own MjData, no physics step); the
estimator gets images, exposures, calibration, the belief pose and the robot joint state (FK occlusion mask). The cube
columns go only to ``RecordedTruth`` (evaluation side), never to ``observe``.

Defaults import ``experiments/D47_g5_perception/real_pose_eval.py`` and MuJoCo lazily; tests inject fakes for the
loader, the renderer world, the pipeline and the estimate so no MuJoCo is imported.
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

from .monitor import Observation

D47 = Path(__file__).resolve().parents[3] / "experiments" / "D47_g5_perception"
RENDERS_PER_CHECK = 8            # 4 fixed cameras x (metering + exposed), D47 R3
DEFAULT_MAX_RENDERS = 60         # D47 R6 per process


def last_pose_of_phase(phases: list[str]) -> dict[str, int]:
    """{phase name: index of its last recorded pose}. A phase name recorded in two separate blocks is ambiguous and
    is left out (the executor's names are unique per tour; a duplicate means the labels are not one clean tour)."""
    last: dict[str, int] = {}
    blocks: dict[str, int] = {}
    prev = None
    for i, ph in enumerate(phases):
        if ph != prev:
            blocks[ph] = blocks.get(ph, 0) + 1
        last[ph] = i
        prev = ph
    return {ph: i for ph, i in last.items() if blocks[ph] == 1}


def _default_rpe():
    sys.path.insert(0, str(D47))
    import real_pose_eval as rpe  # noqa: E402  (lazy: imports mujoco)
    return rpe


class RecordedTourExecutor:
    """``observe(cp)``: render the 4 fixed cameras (metering + exposed) at the last pose of ``cp.phase`` and run the
    D47 estimator; with ``alignment=True`` also ``hypothesis.layer_offsets`` (with the FK occlusion mask) at
    post-turn points. Returns None when the phase is not in the recording or the render budget is exhausted."""

    def __init__(self, run_dir, *, rpe=None, max_renders: int = DEFAULT_MAX_RENDERS, alignment: bool = True,
                 loader=None, world_factory=None, pipeline_factory=None, offsets_fn=None):
        self.rpe = rpe or _default_rpe()
        self.run_dir = Path(run_dir)
        rec = (loader or self._load)(self.run_dir)
        self.model, poses, self.labels = rec["model"], rec["poses"], rec["labels"]
        phases = list(self.labels["phase"])
        if len(phases) != len(poses):
            raise ValueError("recording and labels do not match")
        layout = self.rpe.qpos_layout(self.model)
        cut = [self.rpe.split_qpos(layout, q) for q in poses]
        self._robot = [c[0] for c in cut]                     # runtime: robot joint states
        self._cube_cols = [c[1] for c in cut]                 # truth only (RecordedTruth reads it, observe never does)
        self._poses = poses                                   # renderer only
        gfk = self.rpe.GripperFK(self.model)
        prior_R, prior_t = self.rpe.setup_prior(self.model)
        self._beliefs = self.rpe.track_beliefs([gfk.poses(js) for js in self._robot], phases, prior_R, prior_t)
        self.instant = last_pose_of_phase(phases)
        self.pipe = (pipeline_factory or self.rpe.load_pipeline)(self.model)
        self.world = (world_factory or self.rpe.World)(self.model, self.pipe.cams, max_renders)
        self.alignment = alignment
        self.offsets_fn = offsets_fn
        self.skipped: list[dict] = []

    @staticmethod
    def _load(run_dir: Path) -> dict:
        import json

        import mujoco
        import numpy as np
        return {"model": mujoco.MjModel.from_binary_path(str(run_dir / "model.mjb")),
                "poses": np.load(run_dir / "qpos.npy"), "labels": json.loads((run_dir / "labels.json").read_text())}

    def observe(self, cp) -> Observation | None:
        i = self.instant.get(cp.phase)
        if i is None:
            self.skipped.append({"phase": cp.phase, "why": "phase not (uniquely) in the recording"})
            return None
        belief = self._beliefs[i]
        if belief is None:
            self.skipped.append({"phase": cp.phase, "why": "no robot belief at the instant"})
            return None
        if self.world.max_renders - self.world.n < RENDERS_PER_CHECK:
            self.skipped.append({"phase": cp.phase, "why": "render budget exhausted"})
            return None
        rpe, pipe = self.rpe, self.pipe
        shoot = self.world.shooter(self._poses[i], f"s3_{cp.phase}")
        imgs, exps, xinfo = rpe.observe(shoot, pipe.cams, belief, pipe.design, pipe.model, pipe.ae_cfg, pipe.names)
        ri = rpe.RuntimeInputs(imgs, exps, self._robot[i], belief)
        est = rpe.runtime_estimate(ri, pipe)
        align = None
        if self.alignment and cp.kind == "post_turn":
            align = self._offsets(ri, belief)
        hashes = tuple(hashlib.sha256(imgs[n].tobytes()).hexdigest() for n in pipe.names)
        return Observation(est, align, hashes, {"pose_index": i, "t": self.labels["t"][i], "exposures": exps,
                                                "holder": belief.holder})

    def _offsets(self, ri, belief):
        if self.offsets_fn is not None:
            return self.offsets_fn(ri, belief, self.pipe)
        from rubiknetic.perception.hypothesis import layer_offsets
        pipe = self.pipe
        names = pipe.names
        return layer_offsets([ri.images[n] for n in names], [pipe.cams[n] for n in names], pipe.design, belief.R,
                             belief.t)


class RecordedTruth:
    """EVALUATION SIDE ONLY: the actual facelets at a check point's instant from the recording's cube columns (D47
    ``TruthModel``). Never passed to the monitor."""

    def __init__(self, executor: RecordedTourExecutor, truth_model=None):
        self.ex = executor
        self.tm = truth_model or executor.rpe.TruthModel(executor.model)

    def facelets(self, phase: str) -> str | None:
        i = self.ex.instant.get(phase)
        if i is None:
            return None
        return self.tm.truth_facelets(self.ex._cube_cols[i])["facelets"]
