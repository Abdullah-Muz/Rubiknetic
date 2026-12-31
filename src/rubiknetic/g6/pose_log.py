"""Audit-only log of every cube piece's pose at each oracle reading of a G6 tour (UNSCORED; PROPOSAL; NOT IN FORCE).

Review finding N2 of the G6 draft v2: a record keeps only the oracle's state labels, so nobody can recompute the cube
state from saved data. The frozen executor already reads the cube with ``CubeReadout.observe`` at the start (t0), before
and after every turn, after every roll-back and at the end. While a tour runs, ``PoseRecorder`` wraps that one method in
this process: the original is called unchanged, its result is returned unchanged, and then the raw poses are copied.

What it reads (``mjData`` / ``mjModel`` fields only): d.time; d.xpos and d.xmat of the core body; d.geom_xpos of the 26
pieces; d.xmat of their bodies; d.qpos; the 26 body names, the core's name and the qpos address of each piece's
ball joint; a SHA-256 of the whole simulated state (``state_sha256``). World frame, metres, no rounding, no nearest-state step.
It calls no MuJoCo function, writes nothing to the model, the data, the readout or the executor, and draws no random
number. An error inside the copy is counted and logged; it never reaches the tour (the log is then incomplete and the
re-scorer refuses it). No file of the G4 frozen list is changed; this module imports numpy only.

``ASSUMPTION`` until measured once: a tour with the recorder is bit-identical to one without it. The check is one extra,
separately declared preparation run with ``pose_log: false`` (draft v3.1), compared by ``g6_pose_rescore.py --neutral``. The
reproducibility re-run (R10) keeps the log on, because it compares every array.
MuJoCo note: after a step, xpos / xmat belong to the state before that step's integration (0.5 ms older than qpos).
"""
from __future__ import annotations

import hashlib

import numpy as np

PREFIX = "cubepose_"
N_PIECES = 26
BALL = 1                                       # mjtJoint.mjJNT_BALL
STATE_FIELDS = ("qpos", "qvel", "act", "ctrl", "qacc_warmstart", "eq_active", "mocap_pos", "mocap_quat", "xfrc_applied",
                "qfrc_applied")


def state_sha256(d) -> str:
    """SHA-256 over the time and every state array: two equal digests are the same simulated moment, bit for bit."""
    h = hashlib.sha256(np.array(float(d.time)).tobytes())
    for f in STATE_FIELDS:
        a = np.ascontiguousarray(getattr(d, f))
        h.update(f"{f}{a.shape}{a.dtype.str}".encode() + a.tobytes())
    return h.hexdigest()


class PoseRecorder:
    def __init__(self):
        self.t, self.core_p, self.core_R, self.piece_p, self.piece_R, self.qpos = [], [], [], [], [], []
        self.state, self.ball_adr, self.core_name = [], [], ""
        self.names, self.pitch, self.errors = None, None, []
        self._cls = self._original = None

    # ---- hook ------------------------------------------------------------------------------------------------------
    def install(self, readout_cls) -> None:
        if self._cls is not None:
            raise RuntimeError("this recorder is already installed")
        original = readout_cls.__dict__["observe"]
        if getattr(original, "_g6_pose_recorder", False):
            raise RuntimeError("another pose recorder is installed on this class")

        def observe(ro, d, *a, **kw):
            out = original(ro, d, *a, **kw)
            try:
                self._copy(ro, d)
            except Exception as e:  # noqa: BLE001  (never disturbs the tour; the log is then incomplete, see errors)
                self.errors.append(f"reading {len(self.t) + len(self.errors)}: {type(e).__name__}: {e}")
            return out
        observe._g6_pose_recorder = True
        readout_cls.observe = observe
        self._cls, self._original = readout_cls, original

    def uninstall(self) -> None:
        if self._cls is not None:
            self._cls.observe = self._original
            self._cls = self._original = None

    def _copy(self, ro, d) -> None:
        bodies, geoms, core = np.asarray(ro.body_ids), np.asarray(ro.geom_ids), int(ro.core)
        if len(bodies) != N_PIECES or len(geoms) != N_PIECES:
            raise ValueError(f"{len(bodies)} bodies / {len(geoms)} geoms, not {N_PIECES}")
        if self.names is None:
            if [int(ro.m.geom_bodyid[g]) for g in geoms] != [int(b) for b in bodies]:
                raise ValueError("a piece geom does not belong to its body")
            self.names, self.pitch = [str(ro.m.body(int(b)).name) for b in bodies], float(ro.pitch)
            self.core_name = str(ro.m.body(core).name)
            for b in bodies:                               # qpos address of the piece's ball joint (-1: another joint)
                j = int(ro.m.body_jntadr[b])
                one_ball = int(ro.m.body_jntnum[b]) == 1 and int(ro.m.jnt_type[j]) == BALL
                self.ball_adr.append(int(ro.m.jnt_qposadr[j]) if one_ball else -1)
        row = (float(d.time), np.array(d.xpos[core], float), np.array(d.xmat[core], float).reshape(3, 3),
               np.array(d.geom_xpos[geoms], float), np.array(d.xmat[bodies], float).reshape(N_PIECES, 3, 3),
               np.array(d.qpos, float))
        state = state_sha256(d)
        for store, x in zip((self.t, self.core_p, self.core_R, self.piece_p, self.piece_R, self.qpos, self.state),
                            row + (state,)):
            store.append(x)

    # ---- output ----------------------------------------------------------------------------------------------------
    def arrays(self) -> dict:
        """Arrays to be stored inside the tour's ``trace`` file (keys start with ``cubepose_``)."""
        n = len(self.t)
        out = {"t": np.array(self.t, float), "core_p": np.array(self.core_p, float).reshape(n, 3),
               "core_R": np.array(self.core_R, float).reshape(n, 3, 3),
               "piece_p": np.array(self.piece_p, float).reshape(n, N_PIECES, 3),
               "piece_R": np.array(self.piece_R, float).reshape(n, N_PIECES, 3, 3),
               "qpos": np.array(self.qpos, float).reshape(n, -1) if n else np.zeros((0, 0)),
               "names": np.array(self.names or [], dtype="U16"), "pitch": np.array(self.pitch or 0.0, float),
               "errors": np.array(self.errors, dtype="U200"), "core_name": np.array(self.core_name, dtype="U16"),
               "ball_adr": np.array(self.ball_adr, int), "state_sha256": np.array(self.state, dtype="U64")}
        return {PREFIX + k: v for k, v in out.items()}
