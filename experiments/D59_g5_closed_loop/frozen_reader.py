"""D59 revision 3: the frozen reader, used by verdict and re-scorer to read the saved frames again (DEVELOPMENT; UNSCORED; revision 4, 2026-12-24).

A reader has four parts. The tests use a made-up one with the same parts (``fake_frames.FakeReader``):

  read(pictures, scene) -> Read     ``pictures``: {camera: None or Picture}; ``scene``: joint state and the cube pose from the joint encoders
  fused(read1, read2) -> dict       the fused view in the log format
  evidence(kind, expected, before, commanded, read, fused_view) -> str      D54's class (``g5_motion.monitor.assess``)
  whole(reference, now) -> (mm, degrees) or None     the whole change of that pose, usual slide included
  slip(reference, now, between) -> (mm, degrees) or None      change of the cube pose in the holding gripper beyond the usual slide of the carries on the way (``expected_slide.py``).
                                    ``between``: the scenes of the looks between the two, in order. None also if the usual slide of a move is not known
                                    or a look in between has no pose of the gripper

``FrozenReader`` is the plan's estimator with the settings of its section 8 (``reader_settings.json``), a calibration file made by S1, and
``fusion.fuse``. Not frozen yet: which of the two setting tables is used (step-15b final check), the calibration (S1), and the pose reader behind
``slip`` (W-3; here ``edge_pose.fit_pose``). ``parts_of`` turns a joint state into the robot's own geometry for the occlusion mask. That needs
MuJoCo kinematics, so it is given from outside; without it no mask is used.

``FrozenReaders`` gives one reader per calibration file: in the camera-placement group every rig has a calibration of its own (plan section 2.2).
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

import numpy as np

import expected_slide as X
import reading_log as RL

HERE = Path(__file__).resolve().parent
SETTINGS = HERE / "reader_settings.json"
GAIN_LOW = 0.06                                   # D47 ``evaluate_step8.GAIN_LOW``


@dataclass(frozen=True)
class Picture:
    image: np.ndarray
    sha256: str
    exposure: float = 1.0
    pixel_format: str = "RGB8"


@dataclass
class Read:
    view: dict                    # log format of ``reading_log``
    raw: object                   # the estimate
    pictures: dict
    scene: dict


def with_letters(cls: str, confident: str, expected: str | None) -> str:
    """D54's class for the record. D54 also answers ABSTAIN ("undecided") when confident letters speak against the expected state but do not
    single out another one. That may not look like "nothing seen", so it is logged as SUSPECT. The monitor's decision is the same for both."""
    against = expected is not None and any(c != "?" and c != e for c, e in zip(confident, expected))
    return "SUSPECT" if cls == "ABSTAIN" and against else cls


def log_view(est, pictures: dict) -> dict:
    """An ``estimator.Estimate`` in the log format: samples per camera = stickers it contributed; per sticker = cameras that read it."""
    n = {c["camera"]: int(c.get("accepted", 0)) - int(c.get("other", 0)) for c in est.per_camera if "accepted" in c}
    cams = {c: None if p is None else {"sha256": p.sha256, "samples": n.get(c, 0)} for c, p in pictures.items()}
    return RL.view_from_estimate(est, cams)


class FrozenReader:
    def __init__(self, calibration: Path, settings: str = "CFG14", parts_of=None):
        from rubiknetic.perception import estimator as EST
        from rubiknetic.perception import exposure as X
        from rubiknetic.perception.camera import load_calibration
        from rubiknetic.perception.colour import ColourModel
        from rubiknetic.perception.cube_model import CubeDesign
        self.EST, self.parts_of = EST, parts_of
        table = json.loads(SETTINGS.read_text())[settings]
        self.cfg = EST.EstimatorConfig(**{k: tuple(map(tuple, v)) if k == "sat_pairs" else tuple(v) if isinstance(v, list) else v
                                          for k, v in table.items()})
        cal = json.loads(Path(calibration).read_text())
        self.cams = {c.name: c for c in load_calibration(calibration)}
        self.design = CubeDesign(**cal["meta"]["design"])
        scheme = cal["meta"]["colour_scheme"]
        self.model = X.extended_gains(ColourModel(tuple(scheme), np.array([scheme[k] for k in scheme], float)), GAIN_LOW)
        self.slides = X.Table.load()
        self.name = f"estimator {settings}; calibration {hashlib.sha256(Path(calibration).read_bytes()).hexdigest()[:12]}"

    def _inputs(self, pictures: dict, scene: dict):
        names = [c for c in RL.CAMERAS if pictures.get(c) is not None]
        R, t = np.array(scene["cube_pose_from_joints"]["R"], float), np.array(scene["cube_pose_from_joints"]["t"], float)
        parts = self.parts_of(scene["joint_state"]) if self.parts_of is not None else None
        return names, [pictures[c].image for c in names], [self.cams[c] for c in names], R, t, parts, [pictures[c].exposure for c in names]

    def read(self, pictures: dict, scene: dict) -> Read:
        names, images, cams, R, t, parts, exposures = self._inputs(pictures, scene)
        formats = {pictures[c].pixel_format for c in names}
        if not names:
            return Read(RL.view("UNKNOWN", "camera_fault", None, "?" * 54, "estimate"), None, pictures, scene)
        if len(formats) != 1:
            raise ValueError("one pixel format per view")
        cfg = self.EST.config_for_pixel_format(self.cfg, formats.pop())
        est = self.EST.estimate(images, cams, self.design, R, t, self.model, cfg, robot_parts=parts, exposures=exposures)
        return Read(log_view(est, pictures), est, pictures, scene)

    def fused(self, one: Read, two: Read) -> dict:
        from rubiknetic.perception.fusion import FusionConfig, fuse
        if one.raw is None or two.raw is None:
            return RL.view("UNKNOWN", "view_conflict", None, "?" * 54, "none")
        return RL.view_from_fused(fuse(one.raw, two.raw, FusionConfig(max_unknown=self.cfg.max_unknown)))

    def evidence(self, kind: str, expected: str | None, before: str | None, commanded: str | None, read: Read, fused_view: dict | None) -> str:
        from rubiknetic.g5_motion import monitor as M
        from rubiknetic.perception.hypothesis import layer_offsets
        if expected is None:
            return M.ABSTAIN
        if fused_view is not None:                                       # only at the start: the belief is this reading
            return M.CONFIRM if fused_view["state"] == expected else M.ABSTAIN
        align = None
        if kind == "post_turn" and read.raw is not None:
            names, images, cams, R, t, parts, exposures = self._inputs(read.pictures, read.scene)
            cfg = self.EST.config_for_pixel_format(self.cfg, read.pictures[names[0]].pixel_format)
            cams, _ = self.EST.align_cameras(images, cams, self.design, R, t, cfg, parts, exposures)
            align = layer_offsets(images, cams, self.design, R, t)
        cp = SimpleNamespace(kind={"start": "acquire"}.get(kind, kind), expected=expected, pre_turn=before, commanded=commanded or "none")
        cls = M.assess(cp, M.Observation(read.raw, align)).cls
        return with_letters(cls, read.view["confident"], expected)

    def _in_gripper(self, read: Read):
        """The pose of the cube in the gripper; worked out once for each reading (about one second)."""
        if not hasattr(read, "in_gripper"):
            read.in_gripper = self._fit(read)
        return read.in_gripper

    def _fit(self, read: Read):
        from rubiknetic.perception import edge_pose as EP
        from rubiknetic.perception import slip as SL
        names, images, cams, R, t, *_ = self._inputs(read.pictures, read.scene)
        g = read.scene.get("gripper_pose_from_joints")
        if not names or g is None:
            return None
        fit = EP.fit_pose(images, cams, self.design, R, t)
        return SL.in_gripper((np.array(g["R"]), np.array(g["t"])), (fit.R, fit.t)) if fit.ok else None

    def whole(self, reference: Read, now: Read):
        """The whole way of the cube in the gripper since the reference; needs no table (V1)."""
        from rubiknetic.perception import slip as SL
        a, b = self._in_gripper(reference), self._in_gripper(now)
        return None if a is None or b is None else tuple(round(x, 3) for x in SL.change(a, b))

    def slip(self, reference: Read, now: Read, between=()):
        from rubiknetic.perception import slip as SL
        held = [s.get("gripper_pose_from_joints") for s in (reference.scene, *between, now.scene)]
        if held[0] is None or held[-1] is None:
            return None
        a, b = self._in_gripper(reference), self._in_gripper(now)
        if a is None or b is None:
            return None
        moved = self.slides.slip(a, b, [None if g is None else (g["R"], g["t"]) for g in held], SL.change)
        return None if moved is None else tuple(round(x, 3) for x in moved)

    def has_pose(self, read: Read) -> bool:
        return self._in_gripper(read) is not None


class FrozenReaders:
    """One ``FrozenReader`` per calibration file; everything else is the same for the whole run."""

    def __init__(self, settings: str = "CFG14", parts_of=None):
        self.settings, self.parts_of, self._made = settings, parts_of, {}
        self.name = f"estimator {settings}; one calibration per rig"

    def for_calibration(self, path: Path) -> FrozenReader:
        key = hashlib.sha256(Path(path).read_bytes()).hexdigest()
        if key not in self._made:
            self._made[key] = FrozenReader(path, self.settings, self.parts_of)
        return self._made[key]
