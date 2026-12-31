"""Tests of replay_pr2_t2.py without MuJoCo or any replay: the Q3 preset, the pre-stated P3a verdict, the per-layer
means, and the read-only audit extension on a fake D41 module (fake arm data; nothing is simulated). Run (WSL):

  python -B -m pytest -p no:cacheprovider -o addopts="" -q experiments/D51_pr2_rca/test_replay_pr2_t2.py
"""
from __future__ import annotations

import sys
import types
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import replay_pr2 as RP  # noqa: E402
import replay_pr2_t2 as T2  # noqa: E402


def test_preset_q3_window_and_no_clash():
    assert T2.PRESET == {"Q3": {"tid": "s28153", "window_phase": "TA_t2", "stop_phase_end": "TURN_t2"}}
    assert "Q3" not in RP.PRESETS                    # replay_pr2.py has no Q3; Q1, Q1c, Q2, Q2c untouched
    assert set(RP.PRESETS) == {"Q1", "Q1c", "Q2", "Q2c", "Q4"}   # Q4 (s28157 t8) added 2026-12-20 after PR2


def test_p3a_verdict_prestated():
    assert T2.p3a_verdict(0.1, 2.06) == "core re-seat relative to A-held layer"
    assert T2.p3a_verdict(-0.29, -1.5) == "core re-seat relative to A-held layer"
    assert T2.p3a_verdict(1.9, 2.06) == "whole cube rotated in A's grip"
    assert T2.p3a_verdict(0.2, 0.3) == "whole cube rotated in A's grip"   # small both: no re-seat
    assert T2.p3a_verdict(1.0, 2.06) == "mixed"
    assert T2.p3a_verdict(0.1, 1.4) == "mixed"


def test_layer_means():
    rv = np.radians([[1, 2, 9], [3, 4, 9], [5, 6, 9], [7, 8, 9]])
    x, y = T2.layer_means_deg(rv, [-1, -1, 1, 1])
    assert np.allclose(x, [2, np.nan, 6], equal_nan=True) and np.allclose(y, [3, np.nan, 7], equal_nan=True)


def _fake_module():
    def lattice_rotvec(Rrel):                       # small-angle stand-in: the rotation vector of Rrel
        return np.stack([np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / 2 for R in Rrel])

    class Audit:
        def setup(self, arm):
            self.cols = [("t", 1), ("layer_yawA_deg", 3)]
            self.cub_bodies = np.array([1, 2, 3])
            self.rows, self.layers = [], []

        def record(self, arm):
            self.rows.append(np.array([float(arm.d.time), 0.0, 0.0, 0.0]))
            self.layers.append(np.array([-1, 0, 1], dtype=np.int8))
    return types.SimpleNamespace(Audit=Audit, lattice_rotvec=lattice_rotvec)


def _rx(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def test_extend_audit_appends_columns_and_values_read_only():
    R = _fake_module()
    T2.extend_audit(R)
    xmat = np.zeros((4, 9))
    xmat[0] = np.eye(3).ravel()                     # body 0 = A's gripper
    for b, ang in ((1, 0.01), (2, 0.0), (3, -0.02)):
        xmat[b] = _rx(ang).ravel()                  # cubies rotated about A's x
    d = types.SimpleNamespace(time=1.5, xmat=xmat)
    arm = types.SimpleNamespace(d=d, baseA=0)
    before = xmat.copy()
    aud = R.Audit()
    aud.setup(arm)
    aud.record(arm)
    assert aud.cols[-2:] == T2.EXTRA_COLS and len(aud.cols) == 4
    row = aud.rows[-1]
    assert row.shape == (4 + 6,)
    assert np.allclose(row[:4], [1.5, 0, 0, 0])     # D41's own row unchanged
    assert np.allclose(row[4:7], np.degrees([0.01, 0.0, -0.02]), atol=1e-3)   # layer x means
    assert np.allclose(row[7:10], 0.0, atol=1e-9)   # layer y means
    assert np.array_equal(xmat, before)             # nothing written to the (fake) simulator data
